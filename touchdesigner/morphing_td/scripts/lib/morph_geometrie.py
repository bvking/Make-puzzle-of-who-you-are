"""Géométrie du moteur « Morphing complet » 2D (jalon J2, spec §4.9 étape 2).

Port de la V20 web : `full-face-morph.mjs` (cadre des yeux, trajet, bandes et éventails des
ouvertures, contrôle échantillonné du trajet) et des parties « morphing complet » de
`v15-multiview.html` (anneau de tête, anneau extérieur à 55 %, bord fixe du cadre, choix de
l'anneau par `fullFrameGeometry`). MLS désactivée (spec C15).

Module PUR : numpy et math seulement, aucun opérateur TouchDesigner. Il sert à la fois :
  - à l'extension MorphExt (TouchDesigner), qui en tire le maillage et les uniformes du GPU ;
  - au rendu CPU de référence et aux tests, hors de TouchDesigner (même géométrie).

Repère : pixels de l'image préparée 768², x vers la droite, y vers le BAS (convention image).

Trajet (identique à la V20, `unregularizedAt`) : pour 0 < t < 1,
    P(t) = centre(t) + échelle(t) · R(angle(t)) · ((1 − t) · formeA + t · formeB)
avec centre linéaire, échelle géométrique, angle par le chemin court ; formeA/B = repères
ramenés dans le repère des coins des yeux. Les sommets de l'anneau extérieur suivent
mix(P_anneau(t), bord, 0,55) et ceux du bord restent fixes. Aux extrémités exactes, le rendu
utilise directement le portrait préparé (Switch TOP), comme la V20.

Le GPU calcule exactement la même formule dans le vertex shader (GLSL MAT) à partir des
attributs par sommet `formes()` et des uniformes `cadres()`.
"""
import math

import numpy as np

TAILLE = 768
NB_REPERES = 478

MOUTH_UPPER = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]
MOUTH_LOWER = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]
EYE_UPPER = [[33, 246, 161, 160, 159, 158, 157, 173, 133], [362, 398, 384, 385, 386, 387, 388, 466, 263]]
EYE_LOWER = [[33, 7, 163, 144, 145, 153, 154, 155, 133], [362, 382, 381, 380, 374, 373, 390, 249, 263]]

ANNEAU_EXTERIEUR = 0.55          # anneau extérieur : 55 % du chemin de l'anneau de tête vers le bord
ANNEAU_SECOURS = 0.38            # anneau géométrique de secours : 38 % de l'ovale vers le bord
QUANTITES_ANNEAU = (1.0, 0.75, 0.5, 0.25, 0.0)   # part de l'anneau détecté essayée, dans l'ordre
ETAPES_TRAJET = 32               # 33 positions échantillonnées (0, 1/32, …, 1)


def js_round(x):
	"""Math.round de JavaScript (demi vers +∞), différent du round() bancaire de Python."""
	return int(math.floor(x + 0.5))


def aire(a, b, c):
	return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def aires_triangles(points, triangles):
	"""Aires signées (×2) de tous les triangles, vectorisé. points (N, 2), triangles (M, 3)."""
	p = points[triangles]
	return (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])


# -- Cadre des yeux (faceFrame) et trajet --------------------------------------------------

def cadre_visage(points):
	"""(centre (2,), échelle, angle) tirés des milieux des coins des yeux 33/133 et 362/263."""
	gauche = (points[33, :2] + points[133, :2]) * 0.5
	droite = (points[362, :2] + points[263, :2]) * 0.5
	d = droite - gauche
	echelle = math.hypot(d[0], d[1])
	if not math.isfinite(echelle) or echelle < 1e-4:
		raise ValueError('Cadre des yeux dégénéré')
	return ((gauche + droite) * 0.5, echelle, math.atan2(d[1], d[0]))


def normaliser(points, cadre):
	"""Ramène des points (N, ≥2) dans le repère du cadre (normalizeFace)."""
	centre, echelle, angle = cadre
	c, s = math.cos(angle), math.sin(angle)
	x = (points[:, 0] - centre[0]) / echelle
	y = (points[:, 1] - centre[1]) / echelle
	return np.stack([c * x + s * y, -s * x + c * y], axis=1)


def interpoler_cadre(cadre_a, cadre_b, t):
	(ca, sa, aa), (cb, sb, ab) = cadre_a, cadre_b
	diff = ab - aa
	tour = math.atan2(math.sin(diff), math.cos(diff))
	angle = aa + t * tour
	echelle = math.exp((1 - t) * math.log(sa) + t * math.log(sb))
	return (ca + (cb - ca) * t, echelle, angle)


def placer(formes, cadre):
	centre, echelle, angle = cadre
	c, s = math.cos(angle), math.sin(angle)
	x, y = formes[:, 0], formes[:, 1]
	return np.stack([centre[0] + echelle * (c * x - s * y), centre[1] + echelle * (s * x + c * y)], axis=1)


# -- Ouvertures : bandes et éventails (contourStrip, irisFan) ------------------------------

def bande_contours(haut, bas):
	if len(haut) != len(bas) or len(haut) < 2:
		raise ValueError('Contours incompatibles')
	sortie = []
	for i in range(len(haut) - 1):
		for ids in ([haut[i], bas[i], haut[i + 1]], [haut[i + 1], bas[i], bas[i + 1]]):
			if len(set(ids)) == 3:
				sortie.append(ids)
	return sortie


def eventail_iris(points, haut, bas, centre_id):
	"""Éventail centré sur l'iris si le contour est simple et que le centre est dans son noyau."""
	if len(haut) != len(bas) or len(haut) < 3 or haut[0] != bas[0] or haut[-1] != bas[-1]:
		return None
	bord = list(haut) + list(reversed(bas[1:-1]))
	if len(set(bord)) != len(bord) or centre_id in bord:
		return None
	origine, dernier = points[haut[0], :2], points[haut[-1], :2]
	largeur = math.hypot(dernier[0] - origine[0], dernier[1] - origine[1])
	if not math.isfinite(largeur) or largeur <= 0:
		return None
	poly = [(points[i, :2] - origine) / largeur for i in bord]
	centre = (points[centre_id, :2] - origine) / largeur
	eps = 1e-9
	n = len(poly)
	signe = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[i][1] * poly[(i + 1) % n][0] for i in range(n))
	if not math.isfinite(signe) or abs(signe) < 0.02:
		return None
	orientation = 1.0 if signe > 0 else -1.0
	if any(aire(poly[i], poly[(i + 1) % n], centre) * orientation <= eps for i in range(n)):
		return None

	def sur_segment(a, b, p):
		return (min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps and
			min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps)

	def coupe(a, b, c, d):
		ac, ad, ca, cb = aire(a, b, c), aire(a, b, d), aire(c, d, a), aire(c, d, b)
		return ((ac * ad < 0 and ca * cb < 0) or (abs(ac) <= eps and sur_segment(a, b, c)) or
			(abs(ad) <= eps and sur_segment(a, b, d)) or (abs(ca) <= eps and sur_segment(c, d, a)) or
			(abs(cb) <= eps and sur_segment(c, d, b)))

	for i in range(n):
		for j in range(i + 1, n):
			if j == i + 1 or (i == 0 and j == n - 1):
				continue
			if coupe(poly[i], poly[(i + 1) % n], poly[j], poly[(j + 1) % n]):
				return None
	return [[bord[i], centre_id, bord[(i + 1) % n]] for i in range(n)]


# -- Contrôles de topologie (assessSampledMorphPath, assessMorphTopology) ------------------

def controle_trajet(premier, second, triangles, cible_a, etapes=ETAPES_TRAJET):
	"""Replis et effondrements le long du trajet réellement rendu (échantillonné)."""
	tri = np.asarray(triangles, dtype=np.int64)
	debut = aires_triangles(premier, tri)
	fin = aires_triangles(second, tri)
	maximum = np.maximum(np.abs(debut), np.abs(fin))
	poids = np.abs(debut) / 2 + np.abs(fin) / 2
	garde = poids != 0
	tri, debut, fin, maximum, poids = tri[garde], debut[garde], fin[garde], maximum[garde], poids[garde]
	if not len(tri):
		return {'valid': False, 'flipArea': 1.0, 'collapseArea': 1.0, 'triangles': 0, 'samples': 0}
	orientation = np.sign(np.where(np.abs(debut) >= np.abs(fin), debut, fin))
	aire_min = np.minimum(np.abs(debut), np.abs(fin))
	retourne = (debut * orientation < 0) | (fin * orientation < 0)
	for etape in range(etapes + 1):
		valeur = aires_triangles(cible_a(etape / etapes), tri)
		aire_min = np.minimum(aire_min, np.abs(valeur))
		retourne |= valeur * orientation < 0
	p = poids / poids.max()
	total = p.sum()
	replis = p[retourne].sum()
	effondres = p[~retourne & (aire_min / maximum < 0.025)].sum()
	return {'valid': True, 'flipArea': float(replis / total), 'collapseArea': float(effondres / total),
		'triangles': int(len(tri)), 'samples': etapes + 1}


def _racines(q0, q1, q2):
	if abs(q2) < 1e-10:
		return [] if abs(q1) < 1e-10 else [-q0 / q1]
	disc = q1 * q1 - 4 * q2 * q0
	if disc < 0:
		return []
	r = math.sqrt(disc)
	return [(-q1 - r) / (2 * q2), (-q1 + r) / (2 * q2)]


def _integrale_abs(q0, q1, q2):
	prim = lambda t: q0 * t + q1 * t * t / 2 + q2 * t * t * t / 3
	coupes = [0.0] + sorted(r for r in _racines(q0, q1, q2) if 0 < r < 1) + [1.0]
	return sum(abs(prim(coupes[i]) - prim(coupes[i - 1])) for i in range(1, len(coupes)))


def _etirement(a, b):
	ax1, ay1 = a[1][0] - a[0][0], a[1][1] - a[0][1]
	ax2, ay2 = a[2][0] - a[0][0], a[2][1] - a[0][1]
	bx1, by1 = b[1][0] - b[0][0], b[1][1] - b[0][1]
	bx2, by2 = b[2][0] - b[0][0], b[2][1] - b[0][1]
	det = ax1 * ay2 - ax2 * ay1
	if abs(det) < 1e-8:
		return math.inf, math.inf
	m00 = (bx1 * ay2 - bx2 * ay1) / det
	m01 = (-bx1 * ax2 + bx2 * ax1) / det
	m10 = (by1 * ay2 - by2 * ay1) / det
	m11 = (-by1 * ax2 + by2 * ax1) / det
	c00, c01, c11 = m00 * m00 + m10 * m10, m00 * m01 + m10 * m11, m01 * m01 + m11 * m11
	trace = c00 + c11
	disc = math.sqrt(max(0.0, (c00 - c11) ** 2 + 4 * c01 * c01))
	smax = math.sqrt(max(0.0, (trace + disc) / 2))
	smin = math.sqrt(max(0.0, (trace - disc) / 2))
	return max(smax, 1 / max(1e-8, smin)), smax / max(1e-8, smin)


def _quantile_pondere(entrees, part):
	if not entrees:
		return math.inf
	tri = sorted(entrees, key=lambda e: e[0])
	cible = sum(e[1] for e in tri) * part
	somme = 0.0
	for valeur, poids in tri:
		somme += poids
		if somme >= cible:
			return valeur
	return tri[-1][0]


def controle_topologie(premier, second, triangles):
	"""assessMorphTopology (trajet linéaire en pixels) : replis, effondrements, étirements p95/p99."""
	total = replis = effondres = severes = plus_grand = 0.0
	valides = 0
	etirements = []
	for ids in triangles:
		a = [premier[i] for i in ids]
		b = [second[i] for i in ids]
		e1 = (a[1][0] - a[0][0], a[1][1] - a[0][1])
		e2 = (a[2][0] - a[0][0], a[2][1] - a[0][1])
		d1 = ((b[1][0] - b[0][0]) - e1[0], (b[1][1] - b[0][1]) - e1[1])
		d2 = ((b[2][0] - b[0][0]) - e2[0], (b[2][1] - b[0][1]) - e2[1])
		q0 = e1[0] * e2[1] - e1[1] * e2[0]
		q1 = d1[0] * e2[1] - d1[1] * e2[0] + e1[0] * d2[1] - e1[1] * d2[0]
		q2 = d1[0] * d2[1] - d1[1] * d2[0]
		en = lambda t: q0 + q1 * t + q2 * t * t
		aire0, aire1 = abs(q0), abs(en(1))
		poids = _integrale_abs(q0, q1, q2)
		if poids < 1e-5:
			continue
		aire_min = min(aire0, aire1)
		croise = False
		sommet = -q1 / (2 * q2) if abs(q2) > 1e-10 else -1
		if 0 < sommet < 1:
			aire_min = min(aire_min, abs(en(sommet)))
		for r in _racines(q0, q1, q2):
			if 0.001 < r < 0.999:
				gauche, droite = en(max(0, r - 1e-5)), en(min(1, r + 1e-5))
				if gauche * droite < 0:
					croise = True
				aire_min = 0
		effondre = (not croise) and aire_min / max(aire0, aire1, 1e-8) < 0.025
		etirement, condition = _etirement(a, b)
		severe = etirement > 8 or condition > 12
		valides += 1
		total += poids
		if croise:
			replis += poids
		if effondre:
			effondres += poids
		if severe:
			severes += poids
		if croise or effondre or severe:
			plus_grand = max(plus_grand, poids)
		etirements.append((etirement, poids))
	div = max(1e-8, total)
	return {'triangles': valides, 'flipArea': replis / div, 'collapseArea': effondres / div,
		'severeStretchArea': severes / div, 'largestUnstable': plus_grand / div,
		'p95Stretch': _quantile_pondere(etirements, 0.95), 'p99Stretch': _quantile_pondere(etirements, 0.99)}


# -- Cadre complet : anneau de tête, anneau extérieur, bord (v15-multiview.html) -----------

def anneau_bord(n):
	"""frameBoundaryRing : n points sur le bord de l'image, du milieu du haut, sens horaire."""
	S = float(TAILLE)
	reperes = [(0, (S / 2, 0)), (js_round(n / 8), (S, 0)), (js_round(n / 4), (S, S / 2)),
		(js_round(3 * n / 8), (S, S)), (js_round(n / 2), (S / 2, S)), (js_round(5 * n / 8), (0, S)),
		(js_round(3 * n / 4), (0, S / 2)), (js_round(7 * n / 8), (0, 0)), (n, (S / 2, 0))]
	anneau = np.zeros((n, 2))
	for k in range(len(reperes) - 1):
		debut, a = reperes[k]
		fin, b = reperes[k + 1]
		for i in range(debut, fin):
			u = (i - debut) / max(1, fin - debut)
			anneau[i] = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
	return anneau


def relier_anneaux(interieur, exterieur):
	tri = []
	n = len(interieur)
	for i in range(n):
		j = (i + 1) % n
		tri.append([interieur[i], interieur[j], exterieur[i]])
		tri.append([exterieur[i], interieur[j], exterieur[j]])
	return tri


def anneau_secours(points, ovale):
	return points[ovale, :2] + (anneau_bord(len(ovale)) - points[ovale, :2]) * ANNEAU_SECOURS


def etendre_au_cadre(points, anneau, ovale):
	"""extendToFullFrame : repères + anneau de tête + anneau extérieur + bord, et 216 triangles."""
	n = len(ovale)
	bord = anneau_bord(n)
	exterieur = anneau + (bord - anneau) * ANNEAU_EXTERIEUR
	base = len(points)
	ids_int = [base + i for i in range(n)]
	ids_ext = [base + n + i for i in range(n)]
	ids_bord = [base + 2 * n + i for i in range(n)]
	triangles = relier_anneaux(list(ovale), ids_int) + relier_anneaux(ids_int, ids_ext) + relier_anneaux(ids_ext, ids_bord)
	return np.concatenate([points[:, :2], anneau, exterieur, bord]), triangles


# -- Modèle complet d'une paire ------------------------------------------------------------

def construire(reperes_a, reperes_b, anneau_a, anneau_b, triangles_peau, ovale, alignement_iris=True):
	"""Construit le maillage et le trajet de la paire (A → B). MLS désactivée.

	reperes_* : (478, ≥2) pixels ; anneau_* : (36, 2) anneau de tête de la V20 ou None.
	Renvoie un dict (aucune image) : sommets bruts A/B, triangles ordonnés (cadre puis visage),
	formes normalisées, cadres, qualité du trajet, choix de l'anneau.
	"""
	a = np.asarray(reperes_a, dtype=np.float64)[:NB_REPERES, :2]
	b = np.asarray(reperes_b, dtype=np.float64)[:NB_REPERES, :2]
	ovale = [int(i) for i in ovale]
	if a.shape != (NB_REPERES, 2) or b.shape != (NB_REPERES, 2) or not (np.isfinite(a).all() and np.isfinite(b).all()):
		raise ValueError('Repères invalides')
	cadre_a, cadre_b = cadre_visage(a), cadre_visage(b)
	forme_a, forme_b = normaliser(a, cadre_a), normaliser(b, cadre_b)

	def visage_a(t):
		if t == 0:
			return a.copy()
		if t == 1:
			return b.copy()
		return placer(forme_a + (forme_b - forme_a) * t, interpoler_cadre(cadre_a, cadre_b, t))

	# Ouvertures des yeux : éventail d'iris seulement s'il reste valide sur tout le trajet.
	chemin = [visage_a(i / ETAPES_TRAJET) for i in range(ETAPES_TRAJET + 1)] if alignement_iris else None
	eventails = []
	for oeil in range(2):
		centre = 468 + oeil * 5
		if chemin is not None and all(eventail_iris(p, EYE_UPPER[oeil], EYE_LOWER[oeil], centre) for p in chemin):
			eventails.append(eventail_iris(a, EYE_UPPER[oeil], EYE_LOWER[oeil], centre))
		else:
			eventails.append(None)
	peau, vus = [], set()
	for ids in triangles_peau:
		ids = [int(i) for i in ids]
		if len(ids) != 3 or len(set(ids)) != 3 or not all(0 <= i < 468 for i in ids):
			raise ValueError('Triangle de peau invalide')
		cle = tuple(sorted(ids))
		if cle not in vus:
			vus.add(cle)
			peau.append(ids)
	ouvertures = [eventails[i] or bande_contours(EYE_UPPER[i], EYE_LOWER[i]) for i in range(2)]
	ouvertures.append(bande_contours(MOUTH_UPPER, MOUTH_LOWER))
	triangles_visage = peau + [t for o in ouvertures for t in o]
	qualite = controle_trajet(a, b, peau, visage_a)

	# Anneau de tête : la part détectée la plus grande qui garde le cadre sans repli (V20).
	secours_a, secours_b = anneau_secours(a, ovale), anneau_secours(b, ovale)
	voulu_a = np.asarray(anneau_a, dtype=np.float64)[:, :2] if anneau_a is not None and len(anneau_a) == len(ovale) else secours_a
	voulu_b = np.asarray(anneau_b, dtype=np.float64)[:, :2] if anneau_b is not None and len(anneau_b) == len(ovale) else secours_b
	choix = None
	for quantite in QUANTITES_ANNEAU:
		tete_a = secours_a + (voulu_a - secours_a) * quantite
		tete_b = secours_b + (voulu_b - secours_b) * quantite
		premier, tri_cadre = etendre_au_cadre(a, tete_a, ovale)
		second, _ = etendre_au_cadre(b, tete_b, ovale)
		norm_ta, norm_tb = normaliser(tete_a, cadre_a), normaliser(tete_b, cadre_b)

		def cadre_complet(t, tete_a=tete_a, tete_b=tete_b, norm_ta=norm_ta, norm_tb=norm_tb):
			if t == 0:
				tete = tete_a
			elif t == 1:
				tete = tete_b
			else:
				tete = placer(norm_ta + (norm_tb - norm_ta) * t, interpoler_cadre(cadre_a, cadre_b, t))
			return etendre_au_cadre(visage_a(t), tete, ovale)[0]

		metriques = controle_topologie(premier, second, tri_cadre)
		trajet = controle_trajet(premier, second, tri_cadre, cadre_complet)
		if trajet['valid'] and trajet['flipArea'] <= 1e-10 and trajet['collapseArea'] <= 1e-10 and metriques['p99Stretch'] <= 12:
			choix = {'quantite': quantite, 'tete_a': tete_a, 'tete_b': tete_b, 'premier': premier,
				'second': second, 'triangles': tri_cadre, 'metriques': metriques, 'trajet': trajet}
			break
	if choix is None:
		raise ValueError('Aucun anneau de tête ne garde le cadre sans repli')
	return {
		'cadre_a': cadre_a, 'cadre_b': cadre_b,
		'forme_a': forme_a, 'forme_b': forme_b,
		'tete_norm_a': normaliser(choix['tete_a'], cadre_a), 'tete_norm_b': normaliser(choix['tete_b'], cadre_b),
		'bruts_a': choix['premier'], 'bruts_b': choix['second'],
		'triangles': choix['triangles'] + triangles_visage,
		'nb_triangles_cadre': len(choix['triangles']),
		'ouvertures_yeux': ['eventail' if e else 'bande' for e in eventails],
		'qualite': qualite, 'anneau': {'quantite': choix['quantite'], 'metriques': choix['metriques'], 'trajet': choix['trajet']},
		'usable': qualite['valid'] and qualite['flipArea'] <= 0.04 and qualite['collapseArea'] <= 0.08,
		'ovale': ovale,
	}


def sommets_a(modele, t):
	"""Positions (N, 2) en pixels à l'instant t (référence CPU, même formule que le GPU)."""
	n = len(modele['ovale'])
	if t <= 0:
		return modele['bruts_a'].copy()
	if t >= 1:
		return modele['bruts_b'].copy()
	cadre = interpoler_cadre(modele['cadre_a'], modele['cadre_b'], t)
	visage = placer(modele['forme_a'] + (modele['forme_b'] - modele['forme_a']) * t, cadre)
	tete = placer(modele['tete_norm_a'] + (modele['tete_norm_b'] - modele['tete_norm_a']) * t, cadre)
	return etendre_au_cadre(visage, tete, modele['ovale'])[0]


def attributs_gpu(modele):
	"""Attributs par sommet pour le vertex shader (float32) :
	  formes (N, 4) : forme A (x, y) et forme B (x, y) dans le repère des yeux ;
	  bord   (N, 4) : point fixe du bord (x, y), coefficient k vers ce point, 0 ;
	  uv     (N, 4) : uvA (u, v) et uvB (u, v), v = 1 − y/768 (texture TouchDesigner) ;
	  p      (N, 3) : position monde de A (x, 768 − y, 0), pour le viewer de la géométrie.
	P(t) = mix(centre(t) + échelle(t)·R(t)·mix(formeA, formeB, t), bord, k).
	"""
	n = len(modele['ovale'])
	bruts_a, bruts_b = modele['bruts_a'], modele['bruts_b']
	total = len(bruts_a)
	formes = np.zeros((total, 4))
	bord = np.zeros((total, 4))
	formes[:NB_REPERES, :2] = modele['forme_a']
	formes[:NB_REPERES, 2:] = modele['forme_b']
	for k, debut in ((0.0, NB_REPERES), (ANNEAU_EXTERIEUR, NB_REPERES + n)):
		formes[debut:debut + n, :2] = modele['tete_norm_a']
		formes[debut:debut + n, 2:] = modele['tete_norm_b']
		bord[debut:debut + n, 2] = k
	contour = anneau_bord(n)
	bord[NB_REPERES + n:NB_REPERES + 2 * n, :2] = contour
	bord[NB_REPERES + 2 * n:, :2] = contour
	bord[NB_REPERES + 2 * n:, 2] = 1.0
	uv = np.stack([bruts_a[:, 0] / TAILLE, 1 - bruts_a[:, 1] / TAILLE, bruts_b[:, 0] / TAILLE, 1 - bruts_b[:, 1] / TAILLE], axis=1)
	p = np.stack([bruts_a[:, 0], TAILLE - bruts_a[:, 1], np.zeros(total)], axis=1)
	return {'formes': formes.astype(np.float32), 'bord': bord.astype(np.float32), 'uv': uv.astype(np.float32),
		'p': p.astype(np.float32), 'triangles': np.asarray(modele['triangles'], dtype=np.int32)}


def uniformes_cadres(modele):
	"""Deux vec4 pour le GPU : (cx, cy, ln échelle, angle) de A et de B, l'angle de B déroulé
	par le chemin court, pour que mix(A, B, t) reproduise interpoler_cadre."""
	(ca, sa, aa), (cb, sb, ab) = modele['cadre_a'], modele['cadre_b']
	diff = ab - aa
	tour = math.atan2(math.sin(diff), math.cos(diff))
	return ((float(ca[0]), float(ca[1]), math.log(sa), aa), (float(cb[0]), float(cb[1]), math.log(sb), aa + tour))


# -- Animation aller-retour avec pauses (prototype étape 0, ENDPOINT_CYCLE) -----------------

PHASE_PAR_SECONDE = 0.65   # unités de phase par seconde à la vitesse 1 (prototype étape 0)


def lissage(x):
	x = 0.0 if x < 0 else 1.0 if x > 1 else x
	return x * x * (3 - 2 * x)


def cycle_extremites(phase, traversee=2.2, pause=0.45):
	"""endpointCycle : 0 (pause) → 1 (lissé) → 1 (pause) → 0 (lissé). Valeurs exactes 0 et 1."""
	periode = 2 * (traversee + pause)
	u = math.fmod(math.fmod(phase, periode) + periode, periode)
	if u < pause:
		return 0.0
	if u < pause + traversee:
		return lissage((u - pause) / traversee)
	if u < 2 * pause + traversee:
		return 1.0
	return 1.0 - lissage((u - 2 * pause - traversee) / traversee)
