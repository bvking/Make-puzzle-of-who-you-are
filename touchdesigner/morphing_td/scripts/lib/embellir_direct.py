"""embellir_direct.py — fonctions pures du mode 2 en direct (A → A′ → A″, A‴ en option).

Module sans état (numpy seulement), chargé dans TouchDesigner par le Text DAT synchronisé
« mode2_embellir/embellir_direct » et utilisable hors de TouchDesigner (tests, mesures).
Aucune donnée de visage n'est rangée ici : les repères arrivent en argument.

Recette R2 « sûr » (spec §4.13 et annexe E.4, vérification verif-embellir) :
  - force s : s = 0 image exacte, s = 1 → A′, s = 2 → A″, s = 3 → A‴ (option) ;
  - chaque composante a un gain SATURANT g(s) = G·(1 − (1 − k1/G)^s) : g(0) = 0, g(1) = k1 (le pas
    vérifié, k ≤ 0,5 pour la peau), g croissant et borné par G < 1 (jamais de peau cireuse) ;
  - déformation = somme de « bosses » gaussiennes guidées par les repères : commissures (61, 291)
    +1,1 % W vers le haut et +0,5 % W vers l'extérieur (σ = 0,25 × largeur de bouche), pommettes
    (205, 425) +0,6 % W (σ = 0,10 W), têtes de sourcils (55, 65, 107 / 285, 295, 336) +0,8 % W
    vers le haut et +0,5 % W vers l'extérieur (σ = 0,06 W) ; atténuée si le sujet sourit déjà.
    AUCUN agrandissement des yeux, AUCUN amincissement de la mâchoire (interdits, §4.13 et §7.4).
"""
import math

import numpy as np

NOMS = ('A', 'A′', 'A″', 'A‴')
LIGNE1 = 'Image modifiée par IA'

# Gains par défaut d'un pas (k1) et asymptotes (G), pour un réglage de composante = 1.
PAS = {'peau': (0.50, 0.80), 'teint': (0.45, 0.70), 'yeux': (1.00, 1.60),
	'detente': (1.00, 1.80), 'sourcils': (1.00, 1.80)}

OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152,
	148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
JAW = [172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361]
EYE_R = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
EYE_L = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
NB_BOSSES = 6


def gain_sature(s, k1, G):
	"""Gain saturant : 0 en s = 0, k1 en s = 1, croissant, borné par G (G > k1 > 0)."""
	s = float(s)
	if s <= 0.0 or k1 <= 0.0 or G <= 0.0:
		return 0.0
	G = max(G, k1 * 1.0001)
	return G * (1.0 - (1.0 - k1 / G) ** s)


def gains(s, reglages):
	"""Gains de chaque composante pour la force s ; reglages = {nom: facteur 0..1}."""
	out = {}
	for nom, (k1, G) in PAS.items():
		f = float(reglages.get(nom, 1.0))
		out[nom] = gain_sature(s, k1 * f, G * f) if f > 0 else 0.0
	return out


def _lisse(x):
	return x * x * (3.0 - 2.0 * x)


def _lisse_inverse(y):
	y = min(max(float(y), 0.0), 1.0)
	return 0.5 - math.sin(math.asin(1.0 - 2.0 * y) / 3.0)


def periode(etapes, transition, pause, retour):
	return etapes * (pause + transition) + pause + retour


def cycle(phase, etapes, transition, pause, retour):
	"""Force s(phase) du cycle animé A → A′ → … → A^(etapes) → retour à A.
	Pause exacte sur chaque étape (A compris), transitions lissées (smoothstep)."""
	n = int(etapes)
	T, P, R = max(float(transition), 1e-3), max(float(pause), 0.0), max(float(retour), 1e-3)
	u = float(phase) % periode(n, T, P, R)
	for k in range(n):
		if u < P:
			return float(k)
		u -= P
		if u < T:
			return k + _lisse(u / T)
		u -= T
	if u < P:
		return float(n)
	u -= P
	return n * (1.0 - _lisse(min(u / R, 1.0)))


def phase_pour(s, etapes, transition, pause, retour):
	"""Phase de la montée où cycle(phase) = s (reprise de la lecture sans saut)."""
	n = int(etapes)
	T, P = max(float(transition), 1e-3), max(float(pause), 0.0)
	s = min(max(float(s), 0.0), float(n))
	if s >= n:
		return n * (P + T)
	k = int(math.floor(s))
	f = s - k
	if f <= 1e-9:
		return k * (P + T)
	return k * (P + T) + P + T * _lisse_inverse(f)


def montee(phase, etapes, transition, pause, retour):
	"""Vrai si la phase est dans la montée ou sur une étape (faux pendant le retour vers A)."""
	n = int(etapes)
	T, P, R = max(float(transition), 1e-3), max(float(pause), 0.0), max(float(retour), 1e-3)
	u = float(phase) % periode(n, T, P, R)
	return u < n * (P + T) + P


def etape(s, monte=True):
	"""Nom de l'étape affichée : « A », « A′ »…, ou « A → A′ » entre deux étapes."""
	k = int(math.floor(s + 1e-6))
	if abs(s - round(s)) < 1e-4:
		return NOMS[int(round(s))]
	if monte:
		return '%s → %s' % (NOMS[k], NOMS[min(k + 1, 3)])
	return '%s → %s' % (NOMS[min(k + 1, 3)], NOMS[0])


def etiquette(s, lecture, monte=True, present=True):
	"""Étiquette visible (spec §4.16, art. 50) : deux lignes, aucune donnée de la personne.
	Sans visage suivi, l'image n'est pas retouchée : la deuxième ligne le dit."""
	nom = etape(s, monte)
	if not present:
		ligne2 = 'aucun visage suivi · image réelle'
	elif s <= 1e-4:
		ligne2 = 'A · image réelle' + (' (pause du cycle)' if lecture else '')
	elif abs(s - round(s)) < 1e-4:
		ligne2 = '%s · retouche légère (peau, yeux, détente) · non réelle' % nom
	else:
		ligne2 = '%s · retouche en cours · non réelle' % nom
	return LIGNE1 + '\n' + ligne2


def etiquette_visible(s, lecture):
	"""Visible dès que l'image est retouchée, et en permanence pendant l'animation (§4.16)."""
	return bool(lecture) or s > 1e-4


def largeur(lm):
	"""W : largeur du visage (repères 234–454), en pixels."""
	lm = np.asarray(lm, np.float64)
	return float(np.linalg.norm(lm[454, :2] - lm[234, :2]))


def axes(lm):
	"""(haut, droite) unitaires dans le repère de l'image (y vers le bas)."""
	lm = np.asarray(lm, np.float64)
	up = lm[10, :2] - lm[152, :2]
	up = up / max(np.linalg.norm(up), 1e-9)
	right = np.array([-up[1], up[0]])
	if np.dot(right, lm[454, :2] - lm[234, :2]) < 0:
		right = -right
	return up, right


POMMETTE_HAUT = 0.035   # portée vers le haut de la bosse des pommettes (× W) : paupière et monture intactes
SOURCIL_BAS = 0.02      # portée vers le bas de la bosse des sourcils (× W) : la paupière supérieure ne monte
                        # pas (mesuré : 0,06 W ouvrait l'œil de 0,38 px à s = 3, agrandissement interdit)


def bosses(lm, sourire_actuel, g_detente, g_sourcils):
	"""Six bosses (centre xy, vecteur xy, (σ latéral, σ vers le haut, σ vers le bas)) en pixels,
	y vers le BAS (repère des repères). Seules les commissures, les pommettes et les têtes de
	sourcils bougent ; atténuation si le sujet sourit déjà : commissures × max(0, 1 − sourire/0,7),
	sourcils × max(0, 1 − sourire). Écart à la recette : la bosse des pommettes ne porte que de
	0,035 W vers le haut (au lieu de 0,10 W) : mesuré sur p04, la recette cintrait le bas des
	montures de lunettes de 1,5 px à A′ et soulevait la paupière inférieure."""
	lm = np.asarray(lm, np.float64)
	W = largeur(lm)
	up, right = axes(lm)
	mw = float(np.linalg.norm(lm[61, :2] - lm[291, :2]))
	gs = float(g_detente) * max(0.0, 1.0 - float(sourire_actuel) / 0.7)
	gb = float(g_sourcils) * max(0.0, 1.0 - float(sourire_actuel))
	items = []
	for i, cote in ((61, -1.0), (291, 1.0)):
		s = 0.25 * mw
		items.append((lm[i, :2].copy(), up * 0.011 * W * gs + right * cote * 0.005 * W * gs, (s, s, s)))
	for i in (205, 425):
		items.append((lm[i, :2].copy(), up * 0.006 * W * gs, (0.10 * W, POMMETTE_HAUT * W, 0.10 * W)))
	for grp, cote in (([55, 65, 107], -1.0), ([285, 295, 336], 1.0)):
		s = 0.06 * W
		items.append((lm[grp, :2].mean(0), up * 0.008 * W * gb + right * cote * 0.005 * W * gb,
			(s, s, SOURCIL_BAS * W)))
	return items


def bosses_haut(items, cote):
	"""Les bosses dans le repère GLSL (pixels, y vers le HAUT)."""
	out = []
	for c, v, s in items:
		out.append((np.array([c[0], cote - c[1]]), np.array([v[0], -v[1]]), tuple(float(x) for x in s)))
	return out


def haut_glsl(lm):
	"""Axe « haut » du visage dans le repère GLSL (y vers le haut)."""
	up, _ = axes(lm)
	return np.array([up[0], -up[1]])


def champ(items, pts, up=None):
	"""Déplacement d(p) = Σ v·exp(−a²/2σa² − l²/2σl²) aux points pts (même repère que items), où a
	est la composante de p − c le long de l'axe « haut » up (σa = σ haut si a > 0, sinon σ bas) et l
	la composante latérale. Sans up, les bosses sont isotropes (σ latéral)."""
	pts = np.asarray(pts, np.float64)[:, :2]
	d = np.zeros_like(pts)
	for c, v, s in items:
		sl, sh, sb = (s, s, s) if np.isscalar(s) else s
		if sl <= 0:
			continue
		e = pts - c
		if up is None:
			q = (e ** 2).sum(1) / (2.0 * sl * sl)
		else:
			u = np.asarray(up, np.float64)
			a = e @ u
			lat = e @ np.array([-u[1], u[0]])
			sa = np.where(a > 0, sh, sb)
			q = a * a / (2.0 * sa * sa) + lat * lat / (2.0 * sl * sl)
		d += np.exp(-q)[:, None] * np.asarray(v)[None, :]
	return d


def controle_interdits(lm, items):
	"""Garde-fous de la spec §8.2 (R2) : aucun déplacement radial des yeux, aucun amincissement.
	Renvoie (dilatation maximale des yeux en px, rentrée maximale de la mâchoire en px)."""
	lm = np.asarray(lm, np.float64)
	up, right = axes(lm)
	dil = 0.0
	for eye, ic in ((EYE_R, 468), (EYE_L, 473)):
		c = lm[ic, :2]
		pts = lm[eye, :2]
		d = champ(items, pts, up) - champ(items, c[None, :], up)
		rad = pts - c
		rad = rad / np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-9)
		dil = max(dil, float((d * rad).sum(1).max()))
	cx = (lm[234, :2] + lm[454, :2]) / 2.0
	pts = lm[JAW, :2]
	d = champ(items, pts, up)
	cote = np.sign((pts - cx) @ right)
	rentre = -(d @ right) * cote            # > 0 : vers l'axe du visage (amincissement)
	return dil, float(max(0.0, rentre.max()))


def boite(lm, W, cote, marge):
	"""Boîte englobante de l'ovale (pixels, y vers le HAUT), élargie de marge, bornée à l'image."""
	lm = np.asarray(lm, np.float64)
	o = lm[OVAL, :2]
	x0, x1 = o[:, 0].min() - marge, o[:, 0].max() + marge
	y0, y1 = cote - o[:, 1].max() - marge, cote - o[:, 1].min() + marge
	return (max(0.0, x0), max(0.0, y0), min(float(cote), x1), min(float(cote), y1))
