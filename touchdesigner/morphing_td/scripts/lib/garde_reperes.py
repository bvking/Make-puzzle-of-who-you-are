"""garde_reperes.py — garde des repères du direct (jalon J8), module pur (numpy seulement).

Chargé dans TouchDesigner par le Text DAT synchronisé « reperes_direct/garde_reperes » et utilisable
hors de TouchDesigner (tests, simulations). Aucune donnée de visage n'est rangée dans ce module : les
repères arrivent en argument ; l'objet Garde ne garde que le DERNIER résultat brut (en mémoire, pour
mesurer le saut entre deux résultats), jamais sauvegardé.

Rôle : dire, pour chaque résultat du worker, si les repères sont assez fiables pour poser une retouche
(mode 2, et plus tard le rajeunissement). Sinon la retouche est suspendue (image exacte) et la raison
est affichée. Vérification J7 (source TEST, visage qui sort du cadre, amplitude × 22) : 26 trames
suivies sur 122 avaient des repères faux de plus de 15 px (jusqu'à 436 px).

Règles, dans l'ordre (la première qui échoue donne la raison) :
  1. « plusieurs visages » : le worker en voit au moins 2 (spec §4.4 : plusieurs visages sont refusés) ;
  2. « visage trop petit » : largeur 234–454 sous Taille min (px de l'image 768) ;
  3. « bord du cadre » : l'ovale (36 points) déborde du cadre de plus de Marge × W ; les points
     cachés sont alors devinés par le modèle et le maillage peut glisser ;
  4. « tête trop inclinée » : la ligne des coins des yeux (33 → 263) penche de plus de Roulis degrés ;
  5. « saut » : saut brutal depuis le résultat précédent (médiane des déplacements rapportée à W et
     au nombre de trames écoulées) ou déformation non rigide (résidu d'une similitude ajustée sur des
     points rigides du visage, rapporté à W) ;
  6. « reprise » : après un refus il faut Stable résultats cohérents de suite avant de retoucher de
     nouveau ; pour un NOUVEAU visage (au premier résultat, après « aucun visage », « plusieurs
     visages », un saut ou une coupure du suivi), il en faut Nouveau (≈ 0,5 s à 30 résultats/s).
     Mesuré en J8 : un visage qui apparaît peut être un faux visage (MediaPipe a vu un « visage » dans
     un verre de lunettes quand le vrai visage, deux fois plus grand que le cadre et renversé, n'était
     pas détecté) ; il ne reste jamais cohérent 15 résultats de suite.
Rupture du suivi (revue J8) : Rupture est vrai quand le dernier résultat ne prolonge pas sûrement le
précédent (premier résultat ou coupure de plus de ecart_trames trames, plusieurs visages, saut ou
déformation au-delà des seuils), QUELLE QUE SOIT la raison affichée et même garde coupée. Le visage peut
alors être celui d'une autre personne : ReperesExt en tient le compte (Piste) et le rajeunissement FRAN
efface son Δ, calculé sur une personne, dès que ce compte change (jamais posé sur une autre).
Seuils réglables (page Garde de reperes_direct), valeurs par défaut mesurées en J8
(docs/qa/J8-corrections.md) sur des simulations exactes de la source TEST et dans TouchDesigner.
"""
import math

import numpy as np

OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152,
	148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
# Points peu touchés par l'expression (coins des yeux, nez, front, tempes, haut des joues) : la
# similitude ajustée entre deux résultats successifs les explique presque exactement si la tête bouge.
RIGIDES = [33, 133, 362, 263, 1, 4, 5, 6, 168, 195, 197, 2, 98, 327, 10, 151, 9, 8, 107, 336, 109, 338,
	234, 454, 93, 323, 127, 356, 132, 361, 70, 300]

RAISONS = {
	'': 'repères fiables',
	'aucun visage': 'aucun visage suivi',
	'plusieurs visages': 'plusieurs visages',
	'visage trop petit': 'visage trop petit',
	'bord du cadre': 'visage au bord du cadre',
	'tête trop inclinée': 'tête trop inclinée',
	'saut': 'repères instables',
	'reprise': 'repères instables',
}

DEFAUTS = {'actif': True, 'marge': 0.0, 'saut': 0.08, 'deformation': 0.04, 'taille': 64.0, 'roulis': 50.0,
	'stable': 2, 'nouveau': 15, 'ecart_trames': 15}


def largeur(pts):
	"""W : largeur du visage (repères 234–454), en pixels."""
	pts = np.asarray(pts, np.float64)
	return float(np.linalg.norm(pts[454, :2] - pts[234, :2]))


def debordement(pts, cote):
	"""Distance maximale (px) dont l'ovale sort du cadre [0, cote]² (0 s'il est dedans)."""
	o = np.asarray(pts, np.float64)[OVAL, :2]
	return float(max(0.0, (-o).max(), (o - float(cote)).max()))


def roulis(pts):
	"""Inclinaison (degrés) de la ligne des coins des yeux 33 → 263 dans l'image (0 = tête droite)."""
	pts = np.asarray(pts, np.float64)
	d = pts[263, :2] - pts[33, :2]
	return math.degrees(math.atan2(d[1], d[0]))


def similitude(a, b):
	"""Similitude 2D (échelle, rotation, translation ; sans symétrie) qui envoie a sur b au sens des
	moindres carrés (Umeyama). Renvoie (s, R, t)."""
	a = np.asarray(a, np.float64)
	b = np.asarray(b, np.float64)
	ma, mb = a.mean(0), b.mean(0)
	A, B = a - ma, b - mb
	cov = B.T @ A / len(a)
	U, S, Vt = np.linalg.svd(cov)
	d = 1.0 if np.linalg.det(U @ Vt) >= 0 else -1.0
	D = np.array([1.0, d])
	R = U @ np.diag(D) @ Vt
	var = float((A ** 2).sum() / len(a))
	s = float((S * D).sum() / max(var, 1e-12))
	return s, R, mb - s * R @ ma


def caracteristiques(pts, prec, ecart, cote):
	"""Mesures d'un résultat (aucune coordonnée) : W, débordement / W, roulis, et, si un résultat
	précédent existe (prec, ecart = trames écoulées) : saut (médiane des déplacements / W / trame),
	déformation (résidu RMS de la similitude sur les points rigides / W), rapport d'échelle."""
	pts = np.asarray(pts, np.float64)[:, :2]
	W = largeur(pts)
	m = {'W': W, 'debordement': debordement(pts, cote) / max(W, 1e-6), 'roulis': roulis(pts), 'saut': None,
		'deformation': None, 'echelle': None}
	if prec is not None and ecart is not None and ecart > 0:
		q = np.asarray(prec, np.float64)[:, :2]
		Wq = max(largeur(q), 1e-6)
		m['saut'] = float(np.median(np.linalg.norm(pts - q, axis=1))) / max(0.5 * (W + Wq), 1e-6) / float(ecart)
		s, R, t = similitude(q[RIGIDES], pts[RIGIDES])
		r = pts[RIGIDES] - (s * q[RIGIDES] @ R.T + t)
		m['deformation'] = float(np.sqrt((r ** 2).sum(1).mean())) / max(W, 1e-6)
		m['echelle'] = W / Wq
	return m


class Garde:
	"""État de la garde : le dernier résultat brut, le nombre de résultats cohérents de suite et le
	drapeau « nouveau visage » (à confirmer plus longtemps)."""

	def __init__(self):
		self.Reinitialiser()

	def Reinitialiser(self):
		self._prec = None
		self._prec_ident = None
		self._suite = 0
		self._nouveau = True
		self.Fiable = False
		self.Raison = 'aucun visage'
		self.Rupture = True       # aucun résultat suivi : le prochain visage n'est pas forcément le même
		self.Mesures = {}

	@staticmethod
	def EstRupture(m, n, r):
		"""Vrai si le résultat (mesures m, n visages, réglages r) ne prolonge pas sûrement le précédent :
		pas de résultat précédent utilisable (premier résultat, coupure > ecart_trames trames), plusieurs
		visages, saut ou déformation au-delà des seuils. Indépendant de la raison affichée et de r['actif']."""
		if int(n) >= 2 or m.get('saut') is None:
			return True
		if m['saut'] > float(r['saut']):
			return True
		return m.get('deformation') is not None and m['deformation'] > float(r['deformation'])

	def Perdu(self):
		"""Aucun visage dans le dernier résultat : le prochain visage est un nouveau visage."""
		self.Reinitialiser()

	def Decider(self, m, n, reglages=None):
		"""Décision à partir des mesures m d'un résultat (caracteristiques) et du nombre de visages n.
		Met à jour l'état (résultats cohérents de suite, nouveau visage). Renvoie (fiable, raison)."""
		r = dict(DEFAUTS)
		r.update(reglages or {})
		# Rupture du suivi (revue J8) : le visage suivi peut avoir changé (autre personne, faux visage) ;
		# il doit être confirmé comme un nouveau visage (Nouveau résultats, pas seulement Stable).
		self.Rupture = self.EstRupture(m, n, r)
		if self.Rupture:
			self._nouveau = True
		if int(n) >= 2:
			raison = 'plusieurs visages'
		elif not r['actif']:
			raison = ''                         # garde coupée : seule la règle « plusieurs visages » reste
		elif m['W'] < float(r['taille']):
			raison = 'visage trop petit'
		elif m['debordement'] > float(r['marge']):
			raison = 'bord du cadre'
		elif abs(m['roulis']) > float(r['roulis']):
			raison = 'tête trop inclinée'
		elif m['saut'] is None:
			raison = 'reprise'                  # premier résultat (ou après une coupure) : à confirmer
		elif m['saut'] > float(r['saut']) or m['deformation'] > float(r['deformation']):
			raison = 'saut'
		else:
			raison = ''
		self._suite = self._suite + 1 if raison == '' else 0
		if not r['actif']:
			fiable = raison == ''
		else:
			besoin = int(r['nouveau']) if self._nouveau else int(r['stable'])
			fiable = raison == '' and self._suite >= besoin
			if fiable:
				self._nouveau = False
			elif raison == '':
				raison = 'reprise'
		m['suite'] = self._suite
		m['nouveau'] = self._nouveau
		m['rupture'] = self.Rupture
		self.Fiable, self.Raison, self.Mesures = fiable, raison, m
		return fiable, raison

	def Evaluer(self, pts, ident, n, cote, reglages=None):
		"""Évalue un résultat (repères bruts en pixels, y vers le bas ; ident = numéro d'image ;
		n = nombre de visages vus). Renvoie (fiable, raison, mesures)."""
		r = dict(DEFAUTS)
		r.update(reglages or {})
		ecart = None
		if self._prec is not None and self._prec_ident is not None:
			e = int(ident) - int(self._prec_ident)
			if 0 < e <= int(r['ecart_trames']):
				ecart = e
		m = caracteristiques(pts, self._prec if ecart else None, ecart, cote)
		m['n'] = int(n)
		self._prec = np.array(np.asarray(pts, np.float64)[:, :2], copy=True)
		self._prec_ident = int(ident)
		fiable, raison = self.Decider(m, n, r)
		return fiable, raison, m


def texte_raison(raison):
	"""Libellé court d'une raison de la garde (étiquette, ligne d'état)."""
	return RAISONS.get(raison, raison)
