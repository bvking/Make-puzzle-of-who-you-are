"""fran_direct.py — fonctions pures du rajeunissement avancé FRAN en direct (jalon J8), côté TouchDesigner.

Module sans état (numpy, math, struct), chargé par le Text DAT synchronisé « mode2_embellir/fran/fran_direct »
et utilisable hors de TouchDesigner (tests). Aucune donnée de visage n'est rangée ici : repères, matrices et
âges arrivent en argument. Le calcul FRAN lui-même vit dans le worker (worker/fran_worker.py, fran_delta.py).

Spec §4.13 point 3, annexes E.1 et E.3 : A_k = A + FRAN(a → a − 5k) − FRAN(a → a), a = âge DÉCLARÉ (jamais
estimé), k = 1 (A′, −5 ans) ou 2 (A″, −10 ans), cible jamais sous 20 ans, refus sous 21 ans, jamais plus de
−10 ans, chaque image clé calculée depuis A. En direct, Δ_k est calculé UNE fois sur une image figée puis
transporté par le maillage MediaPipe sur l'image courante, AVANT la retouche R2.
"""
import hashlib
import hmac
import math
import struct

import numpy as np

AGE_MIN = 21            # refus en dessous (âge déclaré)
AGE_MAX = 100           # refus au-delà : FRAN code l'âge par âge / 100 borné à 1 (au-delà, effet réduit ou nul)
AGE_CIBLE_MIN = 20      # jamais de cible sous 20 ans
PAS_ANS = 5             # A′ : −5 ans, A″ : −10 ans
K_MAX = 2               # jamais au-delà de −10 ans (A‴ reste à −10 ans)

# Source TEST : seuls p03 (open-laugh) et p05 (closed-eyes) sont autorisés pour FRAN (génératif) ; p04 est
# exclu (âge incertain, possiblement mineur) ; « Deux visages (test) » est exclu (plusieurs visages).
PORTRAITS_TEST = ('open-laugh', 'closed-eyes')
EXCLUS_TEST = {
	'brow-frown': 'portrait de test exclu du rajeunissement (âge incertain)',
	'deux': 'source « Deux visages » exclue du rajeunissement (un seul visage)',
}
# Revue J8 : la garde porte aussi sur l'IMAGE, pas seulement sur la clé du menu. FRAN n'est permis sur la
# source TEST que si le fichier que lit le portrait est exactement l'un de ces deux PNG publics préparés
# (SHA-256, mêmes valeurs que data/landmarks.json) : un portrait repointé vers une autre image est refusé.
PORTRAITS_TEST_SHA256 = {
	'open-laugh': 'c966cebfe4e732ffefde600e33184029eeb43bea2a92a40ece75675287e193ad',
	'closed-eyes': '7091382f6b21ad7e7ccc6411a437976bb46c02781a2e81a7b8b8ea0db1585771',
}

# Protocole du worker FRAN (worker/PROTOCOLE.md, section « Worker FRAN »).
ENTETE_DEMANDE = struct.Struct('<4sIIfIIII')   # magic, id, gen, âge, masque des k, côté, nb repères, drapeaux
ENTETE_DELTA = struct.Struct('<4sIIIII')       # magic, id, gen, k, taille, canaux ; float16 petit-boutiste
ENTETE_META = struct.Struct('<4sIIII')         # magic, id, gen, nb repères, nb k ; M, uv, bilans
DRAPEAU_CONTROLE = 1

# Polygone de l'intérieur de la bouche (lèvres internes, même ordre que fran_delta.polygone_bouche) :
# masque recalculé sur les repères COURANTS dans le shader fran_ajout (la bouche peut s'ouvrir).
BOUCHE_INTERIEUR = (78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95)
CINQ_POINTS = (468, 473, 1, 61, 291)


# -- âges -------------------------------------------------------------------------------------------
def cibles_ages(age, ks=(1, 2)):
	"""{k: âge cible} = max(20, a − 5k). ValueError si a < 21 (ou non fini), a > 100 ou k ∉ {1, 2}."""
	a = float(age)
	if not math.isfinite(a) or a < AGE_MIN:
		raise ValueError('âge déclaré < %d' % AGE_MIN)
	if a > AGE_MAX:
		raise ValueError('âge déclaré > %d' % AGE_MAX)
	out = {}
	for k in ks:
		if int(k) not in (1, 2):
			raise ValueError('k = %r : seuls A′ et A″ existent' % (k,))
		out[int(k)] = max(float(AGE_CIBLE_MIN), a - PAS_ANS * int(k))
	return out


def ans_rajeunis(age, k):
	"""Années effectivement retirées pour l'image clé k (≤ 5k ; moins si la cible bute sur 20 ans)."""
	return float(age) - cibles_ages(age, (k,))[k]


def masque_ks(ks):
	return sum(1 << (int(k) - 1) for k in ks)


# -- règle « peut-on calculer ? » -------------------------------------------------------------------------
def regle_calcul(e):
	"""Conditions pour calculer Δ sur l'image affichée (fonction pure). e : dict avec active, acquitte,
	pret (worker FRAN prêt), occupe, camera (source Caméra), session (consentement de la séance), age
	(entier déclaré), portrait (clé de la source TEST), portrait_verifie (source TEST : le fichier lu est bien
	ce portrait public, PORTRAITS_TEST_SHA256), worker_reperes (worker de repères prêt), present, nb_visages,
	fiable (garde des repères), texte_garde, lacet, tangage (degrés, image affichée ou None).
	Renvoie (ok, code, texte) ; texte = suite de « refusé : … » ou consigne, sans donnée de la personne."""
	if not e.get('active'):
		return False, 'desactive', 'désactivé'
	if not e.get('acquitte'):
		return False, 'acquittement', "acquittement requis : lisez l'avertissement et cochez la case"
	if e.get('camera'):
		if not e.get('session'):
			return False, 'consentement', 'refusé : consentement de la séance requis'
	else:
		p = e.get('portrait')
		if p in EXCLUS_TEST:
			return False, 'portrait', 'refusé : ' + EXCLUS_TEST[p]
		if p not in PORTRAITS_TEST:
			return False, 'portrait', 'refusé : portrait de test non autorisé'
		if not e.get('portrait_verifie'):
			return False, 'portrait', 'refusé : image du portrait de test non reconnue (empreinte différente)'
	age = int(e.get('age') or 0)
	if age <= 0:
		return False, 'age_requis', 'âge déclaré requis (%d ans ou plus)' % AGE_MIN
	if age < AGE_MIN:
		return False, 'age', 'refusé : réservé aux adultes de %d ans ou plus (âge déclaré)' % AGE_MIN
	if age > AGE_MAX:
		return False, 'age', 'refusé : âge déclaré au-delà de %d ans (hors du domaine du modèle)' % AGE_MAX
	if not e.get('pret'):
		return False, 'chargement', 'chargement du modèle…'
	if e.get('occupe'):
		return False, 'occupe', 'calcul déjà en cours'
	if not e.get('worker_reperes'):
		return False, 'reperes', 'refusé : worker de repères arrêté (cochez « Worker actif »)'
	if not e.get('present'):
		return False, 'visage', 'refusé : aucun visage suivi'
	if int(e.get('nb_visages') or 0) >= 2:
		return False, 'plusieurs', 'refusé : plusieurs visages'
	if not e.get('fiable'):
		return False, 'garde', 'refusé : %s' % (e.get('texte_garde') or 'repères instables')
	lacet, tangage = e.get('lacet'), e.get('tangage')
	if lacet is None or tangage is None:
		return False, 'pose', 'refusé : pose du visage inconnue'
	if not garde_pose_figee(lacet, tangage):
		return False, 'pose', 'refusé : regardez la caméra de face (visage trop tourné)'
	return True, '', 'prêt à calculer : regardez la caméra de face, puis « Calculer »'


# -- pose, gains, poids (mêmes formules que worker/fran_delta.py) ---------------------------------------
LACET_MAX_FIGE = 20.0
TANGAGE_MAX_FIGE = 15.0


def pose_depuis_matrice(matrice):
	"""(lacet, tangage, roulis) en degrés depuis la matrice 4 × 4 de MediaPipe (16 valeurs ligne par ligne).
	Décomposition R = Ry(lacet)·Rx(tangage)·Rz(roulis). None si la matrice est absente ou dégénérée."""
	if matrice is None:
		return None
	m = np.asarray(matrice, np.float64).reshape(-1)
	if m.size != 16 or not np.isfinite(m).all():
		return None
	R = m.reshape(4, 4)[:3, :3]
	n = np.linalg.norm(R[:, 0])
	if n < 1e-9:
		return None
	R = R / n
	lacet = math.degrees(math.atan2(R[0, 2], R[2, 2]))
	tangage = math.degrees(math.asin(-max(-1.0, min(1.0, R[1, 2]))))
	roulis = math.degrees(math.atan2(R[1, 0], R[1, 1]))
	return lacet, tangage, roulis


def garde_pose_figee(lacet, tangage, lacet_max=LACET_MAX_FIGE, tangage_max=TANGAGE_MAX_FIGE):
	return abs(float(lacet)) <= lacet_max and abs(float(tangage)) <= tangage_max


def _descente(x, debut, fin):
	"""1 jusqu'à debut, 0 à partir de fin, raccord smoothstep."""
	if fin <= debut:
		return 1.0 if x <= debut else 0.0
	u = min(max((x - debut) / (fin - debut), 0.0), 1.0)
	return 1.0 - u * u * (3.0 - 2.0 * u)


def gain_direct(d_lacet, d_tangage, vitesse_px, pose=(12.0, 25.0), vitesse=(1.0, 2.5), plancher_vitesse=0.4):
	"""Gain du Δ transporté pour la trame (à lisser, τ ≈ 0,2 s) : écart de pose à l'image figée (degrés ;
	1 jusqu'à 12°, 0 à 25°, seuils NON mesurés) et vitesse des 5 points d'alignement (px par trame à 60 Hz
	dans l'image 768 ; mesuré par la préparation : au-delà de 1 px/trame les repères VIDEO retardent de
	4,6–6,5 px ; gain 1 → plancher entre 1 et 2,5 px/trame)."""
	g_pose = _descente(max(abs(float(d_lacet)), abs(float(d_tangage))), *pose)
	g_vit = plancher_vitesse + (1.0 - plancher_vitesse) * _descente(float(vitesse_px), *vitesse)
	return g_pose * g_vit


def poids_images_cles(s):
	"""(w1, w2) de Δ1 et Δ2 pour la force s : [0, 1] → s·Δ1 ; [1, 2] → Δ1 → Δ2 ; s > 2 (A‴) → Δ2 seul
	(jamais plus de −10 ans). Δ2 n'est PAS 2·Δ1 (préparation : écart 29–34 %)."""
	s = max(0.0, float(s))
	if s <= 1.0:
		return s, 0.0
	if s <= 2.0:
		return 2.0 - s, s - 1.0
	return 0.0, 1.0


def ans_affiches(age, s):
	"""Années annoncées par l'étiquette pour la force s (k = 1 jusqu'à s = 1, k = 2 au-delà)."""
	return ans_rajeunis(age, 1 if s <= 1.0 + 1e-6 else 2)


def vitesse_5_points(prec, cour, ecart_trames):
	"""Déplacement moyen des 5 points d'alignement entre deux résultats, en px par trame (60 Hz)."""
	if prec is None or cour is None or ecart_trames <= 0:
		return 0.0
	a = np.asarray(prec, np.float64)[list(CINQ_POINTS), :2]
	b = np.asarray(cour, np.float64)[list(CINQ_POINTS), :2]
	return float(np.linalg.norm(b - a, axis=1).mean() / float(ecart_trames))


def echelle_bouche(reperes):
	"""(dilatation, σ) du masque de bouche courant en px : 0,025 et 0,012 × distance inter-iris (comme
	fran_delta.masque_bouche, mais dans l'image courante)."""
	lm = np.asarray(reperes, np.float64)
	e = float(np.linalg.norm(lm[473, :2] - lm[468, :2]))
	return 0.025 * e, max(0.012 * e, 0.5)


def texte_pret(age, ks, ms):
	"""« prêt −5 / −10 ans (calcul 4,6 s) » (années réelles si la cible bute sur 20 ans)."""
	ans = ' / '.join('−%d' % round(ans_rajeunis(age, k)) for k in sorted(ks))
	return 'prêt %s ans (calcul %s s)' % (ans, ('%.1f' % (ms / 1000.0)).replace('.', ','))


def etiquette_fran(ans):
	return 'rajeunissement avancé −%d ans' % int(round(ans))


def texte_chargement(fournisseur, paralleles):
	"""État pendant le chargement du modèle, d'après l'exécution choisie (mesures J8 : CoreML CPU seul × 3
	sessions, le défaut, prêt en 7,0–8,3 s sans compilation ; GPU ≈ 2 s, ≈ 5 s la première fois)."""
	f = str(fournisseur)
	try:
		n = int(float(paralleles))
	except (TypeError, ValueError):
		n = 1
	if f == 'coreml:CPUOnly':
		return 'chargement du modèle… (≈ 8 s)' if n >= 3 else 'chargement du modèle… (quelques secondes)'
	if f in ('auto', 'coreml:CPUAndGPU', 'coreml:ALL'):
		return 'chargement du modèle… (≈ 2 s ; ≈ 5 s la première fois : compilation)'
	return 'chargement du modèle… (quelques secondes)'


def empreinte_fichier(chemin):
	"""SHA-256 (hexadécimal) d'un fichier, lu par blocs."""
	h = hashlib.sha256()
	with open(chemin, 'rb') as f:
		for bloc in iter(lambda: f.read(1 << 20), b''):
			h.update(bloc)
	return h.hexdigest()


# -- poignée de main avec le worker FRAN (revue J8) ------------------------------------------------------
# Le jeton n'est jamais envoyé sur la connexion : chaque côté prouve qu'il le connaît (HMAC-SHA-256 sur les
# deux défis). Un autre programme qui aurait pris le port du worker ne reçoit ni jeton ni image : il ne
# peut pas produire la preuve du worker, et TouchDesigner arrête tout (worker/PROTOCOLE.md, « Poignée de main »).
def preuve(jeton, role, defi_a, defi_b):
	"""Preuve de connaissance du jeton : HMAC-SHA-256(jeton, « role|defi_a|defi_b »), hexadécimal.
	role = 'worker' (preuve du worker : défi de TouchDesigner puis le sien) ou 'td' (l'inverse)."""
	msg = ('%s|%s|%s' % (role, defi_a, defi_b)).encode('utf-8')
	return hmac.new(str(jeton).encode('utf-8'), msg, hashlib.sha256).hexdigest()


def preuve_valide(attendue, recue):
	"""Comparaison à temps constant (hmac.compare_digest) ; faux si la preuve reçue n'est pas une chaîne."""
	return isinstance(recue, str) and hmac.compare_digest(str(attendue).encode('utf-8'), recue.encode('utf-8'))


# -- messages binaires --------------------------------------------------------------------------------------
def demande(ident, gen, age, ks, image_rgb, reperes, matrice, drapeaux=0):
	"""Message FRQ1 : en-tête + image RGB uint8 (ligne 0 = haut) + repères float32 (px) + matrice float32."""
	img = np.ascontiguousarray(image_rgb, np.uint8)
	lm = np.ascontiguousarray(np.asarray(reperes, np.float64)[:, :3], '<f4')
	mat = np.ascontiguousarray(np.asarray(matrice, np.float64).reshape(16), '<f4')
	return (ENTETE_DEMANDE.pack(b'FRQ1', int(ident), int(gen), float(age), masque_ks(ks), img.shape[0], lm.shape[0],
		int(drapeaux)) + img.tobytes() + lm.tobytes() + mat.tobytes())


def lire_delta(contenu):
	"""FRD1 / FRV1 → (magic, id, gen, k, tableau float32 (taille, taille, canaux), ligne 0 = haut)."""
	magic, ident, gen, k, taille, can = ENTETE_DELTA.unpack_from(contenu)
	t = np.frombuffer(contenu, '<f2', taille * taille * can, ENTETE_DELTA.size).reshape(taille, taille, can)
	return magic, ident, gen, k, t.astype(np.float32)


def lire_meta(contenu):
	"""FRM1 → (id, gen, M (2 × 3), uv (n × 2, origine en haut), bilans {k: (ΔL*, |ΔL*|, ΔC*)})."""
	magic, ident, gen, n, nk = ENTETE_META.unpack_from(contenu)
	o = ENTETE_META.size
	M = np.frombuffer(contenu, '<f8', 6, o).reshape(2, 3).copy()
	o += 48
	uv = np.frombuffer(contenu, '<f4', n * 2, o).reshape(n, 2).astype(np.float64)
	o += n * 8
	b = np.frombuffer(contenu, '<f4', nk * 4, o).reshape(nk, 4)
	return ident, gen, M, uv, {int(r[0]): (float(r[1]), float(r[2]), float(r[3])) for r in b}


def texture_td(delta_haut):
	"""Δ (ligne 0 = haut, RGB float) → tableau RGBA float32 C-contigu, ligne 0 = BAS (copyNumpyArray)."""
	d = np.asarray(delta_haut, np.float32)
	out = np.zeros((d.shape[0], d.shape[1], 4), np.float32)
	out[..., :3] = d[::-1]
	out[..., 3] = 1.0
	return np.ascontiguousarray(out)


def uv_td(uv_haut):
	"""Coordonnées de texture (origine en haut) → convention des textures TouchDesigner (v = 1 − y)."""
	uv = np.asarray(uv_haut, np.float64).copy()
	uv[:, 1] = 1.0 - uv[:, 1]
	return uv
