"""Géométrie du moteur « Morphing complet » 2D (jalons J2 et J3, spec §4.8 et §4.9 étape 2).

Port de la V20 web : `full-face-morph.mjs` (cadre des yeux, trajet, bandes et éventails des
ouvertures, contrôle échantillonné du trajet) et des parties « morphing complet » de
`v15-multiview.html` (anneau de tête, anneau extérieur à 55 %, bord fixe du cadre, choix de
l'anneau par `fullFrameGeometry`). MLS désactivée (spec C15).

J3 (chaque correctif est une option, éteinte par défaut dans ce module ; les drapeaux de
TouchDesigner choisissent les valeurs de la spécification) :
  - trajet de pose 3D (prototype « visibilite-pose », FIX_POSE_PATH_2D + FIX_POSE_PROCRUSTES) :
    pose rigide de chaque visage par Procrustes pondéré 3D (quaternion de Horn) sur le modèle
    canonique MediaPipe (33 repères et poids officiels), formes frontalisées interpolées,
    rotation par slerp (chemin court), échelle géométrique, centre linéaire, projection
    orthographique ; extrémités exactes ;
  - profondeur 2D (FIX_DEPTH_2D) : z de chaque sommet le long du même trajet ; les anneaux
    sont placés derrière l'ovale (décalage 0,25 × écart des yeux par anneau) ;
  - garde canonique (prototype « etape0 », C6) : vraies inversions de normales dans le repère
    canonique le long de lerp(A, B, t), replis et effondrements du trajet 2D rendu, cadres
    d'origine ; la texture non observée ne donne qu'un avertissement ;
  - anneau de tête mesuré sur le détourage (36 ou 72 rayons, prototype « silhouette ») et
    relâché secteur par secteur (FIX_HEAD_RING_SECTORS).

Module PUR : numpy et math seulement, aucun opérateur TouchDesigner. Il sert à la fois :
  - à l'extension MorphExt (TouchDesigner), qui en tire le maillage et les uniformes du GPU ;
  - au rendu CPU de référence et aux tests, hors de TouchDesigner (même géométrie).

Repère : pixels de l'image préparée 768², x vers la droite, y vers le BAS (convention image),
z = profondeur MediaPipe × 768 (positive en s'éloignant de la caméra).

Trajet 2D (V20, `unregularizedAt`) : pour 0 < t < 1,
    P(t) = centre(t) + échelle(t) · R(angle(t)) · ((1 − t) · formeA + t · formeB)
Trajet de pose 3D (J3) : pour 0 < t < 1,
    P(t) = c(t) + s(t) · R(slerp(qA, qB, t)) · ((1 − t) · frontaleA + t · frontaleB)
avec frontale = Rᵀ (p − c) / s, c = milieu des quatre coins des yeux, (R, s) de Procrustes.
Les sommets de l'anneau extérieur suivent mix(P_anneau(t), bord, 0,55) et ceux du bord restent
fixes. Aux extrémités exactes, le rendu utilise directement le portrait préparé (Switch TOP).

Le GPU calcule exactement les mêmes formules dans le vertex shader (GLSL MAT) à partir des
attributs par sommet `attributs_gpu()` et des uniformes `uniformes_cadres()`/`uniformes_pose()`.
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
REPLI_TOLERE_ANNEAU = 0.002      # repli toléré hors du visage, là où les deux portraits sont blancs
DECALAGE_ANNEAU = 0.25           # profondeur ajoutée par anneau, en écart des yeux (prototype)
RESIDU_POSE_MAX = 3.0            # cm du modèle canonique (spec §4.9 étape 2)

# Seuils de la garde canonique (prototype étape 0, MORPH_GUARD ; spec §4.8).
GARDE = {'inversion': 0.005, 'repli': 0.005, 'effondrement': 0.08, 'texture': 0.005,
	'cadre_sortie': 0.04, 'cadre_debord': 30.0}
# Critères « bonne » de l'analyse héritée (annexe B), appliqués ici à la géométrie du
# Morphing complet (TouchDesigner n'a pas les anciens modes ni leur alignement).
BONNE = {'sortie': 0.003, 'debord': 3.0, 'retournee': 0.002, 'effondree': 0.008,
	'instable': 0.0025, 'severe': 0.035, 'p95': 3.5}


def js_round(x):
	"""Math.round de JavaScript (demi vers +∞), différent du round() bancaire de Python."""
	return int(math.floor(x + 0.5))


def aire(a, b, c):
	return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def aires_triangles(points, triangles):
	"""Aires signées (×2) de tous les triangles, vectorisé. points (N, 2), triangles (M, 3)."""
	p = points[triangles]
	return (p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])


def lissage(x):
	x = 0.0 if x < 0 else 1.0 if x > 1 else x
	return x * x * (3 - 2 * x)


# -- Cadre des yeux (faceFrame) et trajet 2D ------------------------------------------------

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


# -- Modèle canonique MediaPipe et pose rigide 3D (head-pose.mjs) ---------------------------

def canon_image(canon):
	"""Modèle canonique (dict de data/canonical_face.json) dans le repère image : x droite,
	y bas, z loin de la caméra (x, −y, −z), normales de sommets pour le bobinage."""
	v = np.asarray(canon['sommets'], dtype=np.float64) * np.array([1.0, -1.0, -1.0])
	tri = np.asarray(canon['triangles'], dtype=np.int64)
	normales = np.zeros_like(v)
	croix = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
	for k in range(3):
		np.add.at(normales, tri[:, k], croix)
	return {'v': v, 'tri': tri, 'normales': normales,
		'ids': np.asarray(canon['procrustes']['indices'], dtype=np.int64),
		'poids': np.asarray(canon['procrustes']['poids'], dtype=np.float64)}


def bobinage_canonique(triangles, ci):
	"""canonicalWinding (etape0) vectorisé : +1 si l'ordre des sommets sort de la tête dans le
	modèle canonique, −1 s'il y entre, 0 si indécidable (iris, sommet ajouté, dégénéré)."""
	t = np.asarray(triangles, dtype=np.int64).reshape(-1, 3)
	ok = (t >= 0).all(1) & (t < 468).all(1)
	tt = np.where(ok[:, None], t, 0)
	v, n = ci['v'], ci['normales']
	croix = np.cross(v[tt[:, 1]] - v[tt[:, 0]], v[tt[:, 2]] - v[tt[:, 0]])
	longueur = np.linalg.norm(croix, axis=1)
	dehors = n[tt[:, 0]] + n[tt[:, 1]] + n[tt[:, 2]]
	valeur = (croix * dehors).sum(1)
	signe = np.sign(valeur)
	nul = ~ok | ~(longueur > 1e-6) | (np.abs(valeur) < 1e-9 * longueur * np.linalg.norm(dehors, axis=1))
	signe[nul] = 0
	return signe.astype(np.int64)


def quaternion_vers_rotation(q):
	x, y, z, w = (float(v) for v in q)
	return np.array([
		[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
		[2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
		[2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, t):
	"""slerpQuaternion : interpolation sphérique par le chemin court, quaternions [x, y, z, w]."""
	a = np.asarray(a, dtype=np.float64)
	fin = np.asarray(b, dtype=np.float64)
	cosinus = float(a @ fin)
	if cosinus < 0:
		fin, cosinus = -fin, -cosinus
	if cosinus > 0.9995:
		q = a + (fin - a) * t
		return q / np.linalg.norm(q)
	angle = math.acos(min(1.0, cosinus))
	sinus = math.sin(angle)
	return (a * math.sin((1 - t) * angle) + fin * math.sin(t * angle)) / sinus


def pose_rigide(points, ci, residu_max=RESIDU_POSE_MAX):
	"""rigidHeadPose : Procrustes de similitude pondéré en 3D (solution de Horn par quaternion)
	des 33 repères rigides du modèle canonique vers les repères (x, y, z) de la photo."""
	p = np.asarray(points, dtype=np.float64)[ci['ids'], :3]
	c = ci['v'][ci['ids']]
	w = ci['poids']
	total = w.sum()
	C = c - (w[:, None] * c).sum(0) / total
	P = p - (w[:, None] * p).sum(0) / total
	S = np.einsum('k,ki,kj->ij', w, C, P)
	(xx, xy, xz), (yx, yy, yz), (zx, zy, zz) = S
	N = np.array([
		[xx + yy + zz, yz - zy, zx - xz, xy - yx],
		[yz - zy, xx - yy - zz, xy + yx, zx + xz],
		[zx - xz, xy + yx, -xx + yy - zz, yz + zy],
		[xy - yx, zx + xz, yz + zy, -xx - yy + zz]])
	valeurs, vecteurs = np.linalg.eigh(N)
	e = vecteurs[:, int(np.argmax(valeurs))]
	norme = float(np.linalg.norm(e)) * (-1.0 if e[0] < 0 else 1.0)
	if not math.isfinite(norme) or abs(norme) < 1e-12:
		return None
	q = np.array([e[1], e[2], e[3], e[0]]) / norme
	R = quaternion_vers_rotation(q)
	RC = C @ R.T
	echelle = float((w * (RC * P).sum(1)).sum() / (w * (C * C).sum(1)).sum())
	if not math.isfinite(echelle) or echelle <= 1e-9:
		return None
	residu = float((np.linalg.norm(echelle * RC - P, axis=1) / echelle).max())
	return {'q': q, 'R': R, 'echelle': echelle, 'residu': residu, 'utilisable': residu <= residu_max}


def trajet_pose(reperes_a, reperes_b, ci):
	"""rigidPosePath : cadres de pose de A et B (centre = milieu des quatre coins des yeux,
	en x, y, z ; rotation et échelle de Procrustes). None si une pose n'est pas utilisable."""
	cadres = []
	for points in (reperes_a, reperes_b):
		p = np.asarray(points, dtype=np.float64)[:, :3]
		pose = pose_rigide(p, ci)
		if pose is None or not pose['utilisable']:
			return None
		cadres.append({'c': p[[33, 133, 362, 263]].mean(0), 's': pose['echelle'], 'q': pose['q'],
			'R': pose['R'], 'residu': pose['residu']})
	a, b = cadres
	if float(a['q'] @ b['q']) < 0:          # même hémisphère : le GPU interpole sans retournement
		b['q'] = -b['q']
	return {'A': a, 'B': b}


def frontaliser(points, cadre):
	"""Rᵀ (p − c) / s, points (N, 3)."""
	return ((np.asarray(points, dtype=np.float64) - cadre['c']) / cadre['s']) @ cadre['R']


def cadre_pose(tp, t):
	a, b = tp['A'], tp['B']
	return {'c': a['c'] + (b['c'] - a['c']) * t,
		's': math.exp((1 - t) * math.log(a['s']) + t * math.log(b['s'])),
		'R': quaternion_vers_rotation(slerp(a['q'], b['q'], t))}


def placer_pose(frontales, cadre):
	return cadre['c'] + cadre['s'] * (np.asarray(frontales) @ cadre['R'].T)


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

def controle_trajet(premier, second, triangles, cible_a, etapes=ETAPES_TRAJET, details=False):
	"""Replis et effondrements le long du trajet réellement rendu (échantillonné).
	flipArea se partage en occludedArea (triangle vu de dos dans une des deux photos :
	occultation, pas repli du morph) et foldArea (vrai repli du trajet), comme dans etape0.
	details : triangles en échec (index d'entrée, retourné, part du poids), comme silhouette."""
	tri_tous = np.asarray(triangles, dtype=np.int64)
	index = np.arange(len(tri_tous))
	debut = aires_triangles(premier, tri_tous)
	fin = aires_triangles(second, tri_tous)
	maximum = np.maximum(np.abs(debut), np.abs(fin))
	poids = np.abs(debut) / 2 + np.abs(fin) / 2
	garde = poids != 0
	tri, debut, fin, maximum, poids, index = tri_tous[garde], debut[garde], fin[garde], maximum[garde], poids[garde], index[garde]
	if not len(tri):
		return {'valid': False, 'flipArea': 1.0, 'collapseArea': 1.0, 'occludedArea': 1.0, 'foldArea': 1.0,
			'triangles': 0, 'samples': 0}
	orientation = np.sign(np.where(np.abs(debut) >= np.abs(fin), debut, fin))
	aire_min = np.minimum(np.abs(debut), np.abs(fin))
	retourne = (debut * orientation < 0) | (fin * orientation < 0)
	occulte = debut * fin < 0
	for etape in range(etapes + 1):
		valeur = aires_triangles(cible_a(etape / etapes), tri)
		aire_min = np.minimum(aire_min, np.abs(valeur))
		retourne |= valeur * orientation < 0
	p = poids / poids.max()
	total = p.sum()
	effondre = ~retourne & (aire_min / maximum < 0.025)
	sortie = {'valid': True, 'flipArea': float(p[retourne].sum() / total),
		'collapseArea': float(p[effondre].sum() / total),
		'occludedArea': float(p[retourne & occulte].sum() / total),
		'foldArea': float(p[retourne & ~occulte].sum() / total),
		'triangles': int(len(tri)), 'samples': etapes + 1}
	if details:
		echec = retourne | effondre
		sortie['failed'] = [{'index': int(i), 'flipped': bool(r), 'weight': float(w / total)}
			for i, r, w in zip(index[echec], retourne[echec], p[echec])]
	return sortie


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


def relier_ovale_anneau_dense(ovale, anneau):
	"""connectOvalToDenseRing : deux rayons par arête de l'ovale (anneau de 72 points)."""
	tri = []
	n = len(ovale)
	for i in range(n):
		j = (i + 1) % n
		r0, r1, r2 = anneau[2 * i], anneau[2 * i + 1], anneau[(2 * i + 2) % len(anneau)]
		tri += [[ovale[i], ovale[j], r1], [ovale[i], r1, r0], [ovale[j], r2, r1]]
	return tri


def rayons_ovale(points, ovale, dense):
	"""headRingRays : les points de l'ovale, plus le milieu de chaque arête si dense (72)."""
	ov = np.asarray(points, dtype=np.float64)[ovale, :2]
	if not dense:
		return ov
	sortie = np.zeros((2 * len(ov), 2))
	sortie[0::2] = ov
	sortie[1::2] = (ov + np.roll(ov, -1, axis=0)) * 0.5
	return sortie


def anneau_secours(points, ovale, dense=False):
	"""fallbackHeadRing : rayons de l'ovale à 38 % vers le bord du cadre."""
	rayons = rayons_ovale(points, ovale, dense)
	return rayons + (anneau_bord(len(rayons)) - rayons) * ANNEAU_SECOURS


def etendre_au_cadre(points, anneau, ovale):
	"""extendToFullFrame : repères + anneau de tête + anneau extérieur + bord, et leurs triangles
	(216 avec 36 rayons, 396 avec 72)."""
	n = len(anneau)
	bord = anneau_bord(n)
	exterieur = anneau + (bord - anneau) * ANNEAU_EXTERIEUR
	base = len(points)
	ids_int = [base + i for i in range(n)]
	ids_ext = [base + n + i for i in range(n)]
	ids_bord = [base + 2 * n + i for i in range(n)]
	if n == len(ovale):
		interieur = relier_anneaux(list(ovale), ids_int)
	elif n == 2 * len(ovale):
		interieur = relier_ovale_anneau_dense(list(ovale), ids_int)
	else:
		raise ValueError('Anneau de tête de %d points pour un ovale de %d' % (n, len(ovale)))
	triangles = interieur + relier_anneaux(ids_int, ids_ext) + relier_anneaux(ids_ext, ids_bord)
	return np.concatenate([np.asarray(points)[:, :2], anneau, exterieur, bord]), triangles


# -- Anneau de tête mesuré sur le détourage (headRingFromMaskSampler, V20 et silhouette) ---

def _base_anneau(points, ovale, dense):
	pts = np.asarray(points, dtype=np.float64)
	ov = pts[ovale, :2]
	centre = ov.mean(0)
	yeux = sorted([(pts[33, :2] + pts[133, :2]) * 0.5, (pts[362, :2] + pts[263, :2]) * 0.5], key=lambda p: p[0])
	longueur = max(1.0, math.hypot(*(yeux[1] - yeux[0])))
	horizontal = (yeux[1] - yeux[0]) / longueur
	bas = np.array([-horizontal[1], horizontal[0]])
	menton = pts[152, :2]
	if float((menton - (yeux[0] + yeux[1]) * 0.5) @ bas) < 0:
		bas = -bas
	return {'rayons': rayons_ovale(pts, ovale, dense), 'centre': centre, 'horizontal': horizontal, 'bas': bas}


def _profil_echelle(direction, base):
	horizontalite = abs(float(direction @ base['horizontal']))
	signe_bas = float(direction @ base['bas'])
	haut, bas = max(0.0, -signe_bas), max(0.0, signe_bas)
	maximum = min(max(1.18 + 0.62 * haut ** 1.45 + 0.13 * horizontalite ** 1.7 - 0.13 * bas ** 1.4, 1.012), 1.82)
	secours = min(max(1.08 + 0.5 * haut + 0.12 * horizontalite - 0.08 * bas, 1.012), maximum)
	return secours, maximum


def _lisser_circulaire(valeurs):
	v = np.asarray(valeurs, dtype=np.float64)
	return (np.roll(v, 2) * 1 + np.roll(v, 1) * 2 + v * 4 + np.roll(v, -1) * 2 + np.roll(v, -2) * 1) / 10


def valeur_bilineaire(masque, x, y):
	"""bilinearMaskValue de la V20 (coordonnées en indices de pixel, sans demi-pixel)."""
	h, w = masque.shape
	px = min(max(x, 0.0), w - 1.0)
	py = min(max(y, 0.0), h - 1.0)
	x0, y0 = int(math.floor(px)), int(math.floor(py))
	x1, y1 = min(w - 1, x0 + 1), min(h - 1, y0 + 1)
	fx, fy = px - x0, py - y0
	return ((1 - fy) * ((1 - fx) * masque[y0, x0] + fx * masque[y0, x1]) +
		fy * ((1 - fx) * masque[y1, x0] + fx * masque[y1, x1]))


def anneau_tete_detourage(points, ovale, alpha8, dense=False):
	"""headRingFromMaskSampler sur l'alpha du détourage (8 bits) : échantillon = alpha ≥ 128
	(prepareWhitePortrait de la V20). 36 rayons (V20) ou 72 (dense, prototype silhouette).
	Renvoie (anneau (n, 2), mesuré : bool)."""
	base = _base_anneau(points, ovale, dense)
	alpha8 = np.asarray(alpha8, dtype=np.float64)
	h, w = alpha8.shape
	pas = max(0.6, min(w, h) / 512)
	marge_bord = max(1.0, min(w, h) / 430)
	limite_trou = 4
	echelles, plafonds, valides = [], [], 0
	cx, cy = base['centre']
	for point in base['rayons']:
		radial = point - base['centre']
		rayon_visage = max(1.0, math.hypot(radial[0], radial[1]))
		direction = radial / rayon_visage
		secours, plafond_profil = _profil_echelle(direction, base)
		marge = 2.5
		plafond_cadre = math.inf
		if radial[0] > 1e-8:
			plafond_cadre = min(plafond_cadre, (TAILLE - marge - cx) / radial[0])
		elif radial[0] < -1e-8:
			plafond_cadre = min(plafond_cadre, (marge - cx) / radial[0])
		if radial[1] > 1e-8:
			plafond_cadre = min(plafond_cadre, (TAILLE - marge - cy) / radial[1])
		elif radial[1] < -1e-8:
			plafond_cadre = min(plafond_cadre, (marge - cy) / radial[1])
		maximum = min(plafond_profil, max(1.002, plafond_cadre))
		sx, sy = w / TAILLE, h / TAILLE
		ox, oy = cx * sx, cy * sy
		dx, dy = radial[0] * sx, radial[1] * sy
		longueur = max(1.0, math.hypot(dx, dy))
		ux, uy = dx / longueur, dy / longueur
		dernier, vu, trou = longueur, False, 0
		distance = longueur * 0.86
		while distance <= longueur * maximum:
			if valeur_bilineaire(alpha8, ox + ux * distance, oy + uy * distance) >= 128:
				vu, dernier, trou = True, distance, 0
			elif vu and distance > longueur * 0.98:
				trou += 1
				if trou >= limite_trou:
					break
			distance += pas
		if vu and dernier >= longueur * 0.96:
			valides += 1
		detecte = (dernier + marge_bord) / longueur if vu else min(secours, maximum)
		echelles.append(min(max(detecte, min(1.012, maximum)), maximum))
		plafonds.append(maximum)
	if valides < math.ceil(len(base['rayons']) * 2 / 3):
		return anneau_secours(points, ovale, dense), False
	filtre = _lisser_circulaire(echelles)
	sortie = np.zeros((len(base['rayons']), 2))
	for i, point in enumerate(base['rayons']):
		d = point - base['centre']
		maximum = plafonds[i]
		e = min(max(filtre[i], min(1.012, maximum)), maximum)
		sortie[i] = (min(max(cx + d[0] * e, 2.5), TAILLE - 2.5), min(max(cy + d[1] * e, 2.5), TAILLE - 2.5))
	return sortie, True


def _triangle_blanc(alpha8, pts):
	"""ringTriangleWhite : vrai si aucun pixel de tête (alpha > 0) n'est sous le triangle."""
	if alpha8 is None:
		return False
	a, b, c = pts
	det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
	if abs(det) < 1e-9:
		return all(valeur_bilineaire(alpha8, p[0], p[1]) == 0 for p in pts)
	x0 = max(0, int(math.floor(min(a[0], b[0], c[0]))))
	x1 = min(TAILLE - 1, int(math.ceil(max(a[0], b[0], c[0]))))
	y0 = max(0, int(math.floor(min(a[1], b[1], c[1]))))
	y1 = min(TAILLE - 1, int(math.ceil(max(a[1], b[1], c[1]))))
	if x1 < x0 or y1 < y0:
		return True
	ys, xs = np.mgrid[y0:y1 + 1:2, x0:x1 + 1:2]
	l1 = ((xs - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (ys - a[1])) / det
	l2 = ((b[0] - a[0]) * (ys - a[1]) - (xs - a[0]) * (b[1] - a[1])) / det
	dedans = (l1 >= -0.01) & (l2 >= -0.01) & (l1 + l2 <= 1.01)
	return not bool((alpha8[ys[dedans], xs[dedans]] > 0).any())


# -- Garde canonique (assessCanonicalMorphPath, morphGuardQuality, etape0) ----------------

def _cadre_canonique_3d(points):
	"""frame() d'etape0 : axes des coins des yeux et du front (point 10), en 3D."""
	p = np.asarray(points, dtype=np.float64)[:, :3]
	gauche, droite = (p[33] + p[133]) * 0.5, (p[362] + p[263]) * 0.5
	centre = (gauche + droite) * 0.5
	axe = droite - gauche
	echelle = float(np.linalg.norm(axe))
	if echelle < 1e-5:
		return None
	x = axe / echelle
	bas = centre - p[10]
	y = bas - x * float(bas @ x)
	ny = float(np.linalg.norm(y))
	if ny < 1e-10:
		return None
	y = y / ny
	z = np.cross(x, y)
	nz = float(np.linalg.norm(z))
	if nz < 1e-10:
		return None
	return centre, echelle, np.stack([x, y, z / nz])


def _minimum_sur_unite(c0, c1, c2):
	valeurs = np.stack([c0, c0 + c1 + c2], axis=-1).min(-1)
	sommet = np.where(c2 > 0, -c1 / np.where(c2 > 0, 2 * c2, 1.0), -1.0)
	dedans = (sommet > 0) & (sommet < 1)
	val_sommet = c0 + c1 * sommet + c2 * sommet * sommet
	return np.where(dedans, np.minimum(valeurs, val_sommet), valeurs)


def garde_canonique(reperes_a, reperes_b, triangles, ci, cible_a=None, etapes=ETAPES_TRAJET):
	"""assessCanonicalMorphPath : vraies inversions des normales le long de lerp(formeA, formeB, t)
	dans le repère canonique (test exact : chaque normale est quadratique en t), surfaces vues
	de dos dans chaque photo (bobinage canonique) et texture non observée sur le trajet rendu,
	pondérée par (1 − t) pour A et t pour B, rapportée au visage visible."""
	A = np.asarray(reperes_a, dtype=np.float64)[:, :3]
	B = np.asarray(reperes_b, dtype=np.float64)[:, :3]
	fa, fb = _cadre_canonique_3d(A), _cadre_canonique_3d(B)
	if fa is None or fb is None:
		return {'valid': False, 'inversionArea': 1.0, 'hiddenA': 1.0, 'hiddenB': 1.0, 'unobservedPeak': 1.0,
			'unobservedPeakAt': None, 'triangles': 0}
	ca = ((A - fa[0]) / fa[1]) @ fa[2].T
	cb = ((B - fb[0]) / fb[1]) @ fb[2].T
	tri = np.asarray(triangles, dtype=np.int64)
	e1 = ca[tri[:, 1]] - ca[tri[:, 0]]
	e2 = ca[tri[:, 2]] - ca[tri[:, 0]]
	d1 = cb[tri[:, 1]] - cb[tri[:, 0]] - e1
	d2 = cb[tri[:, 2]] - cb[tri[:, 0]] - e2
	n0 = np.cross(e1, e2)
	n1 = np.cross(e1, d2) + np.cross(d1, e2)
	n2 = np.cross(d1, d2)
	nB = n0 + n1 + n2
	poids = (np.linalg.norm(n0, axis=1) + np.linalg.norm(nB, axis=1)) / 4
	garde = poids != 0
	inverse = np.zeros(len(tri), dtype=bool)
	for ref in (n0, nB):
		inverse |= _minimum_sur_unite((n0 * ref).sum(1), (n1 * ref).sum(1), (n2 * ref).sum(1)) < 0
	bobinage = bobinage_canonique(tri, ci)
	secours = np.where((n0 + nB)[:, 2] > 0, -1, 1)
	bobinage = np.where(bobinage != 0, bobinage, secours)
	cache_a = bobinage * aires_triangles(A[:, :2], tri) > 0
	cache_b = bobinage * aires_triangles(B[:, :2], tri) > 0
	tri, poids, inverse, bobinage, cache_a, cache_b = (tri[garde], poids[garde], inverse[garde],
		bobinage[garde], cache_a[garde], cache_b[garde])
	total = poids.sum()
	part = lambda m: float(poids[m].sum() / total)
	pic, pic_t = 0.0, None
	if cible_a is not None:
		for etape in range(etapes + 1):
			t = etape / etapes
			valeur = bobinage * aires_triangles(np.asarray(cible_a(t))[:, :2], tri)
			vu = valeur < 0
			visible = -valeur[vu].sum()
			non_observe = -(valeur[vu] * (np.where(cache_a[vu], 1 - t, 0) + np.where(cache_b[vu], t, 0))).sum()
			partie = non_observe / visible if visible > 0 else 0.0
			if partie > pic:
				pic, pic_t = float(partie), t
	return {'valid': True, 'inversionArea': part(inverse), 'hiddenA': part(cache_a), 'hiddenB': part(cache_b),
		'unobservedPeak': pic, 'unobservedPeakAt': pic_t, 'triangles': int(len(tri))}


def _aire_polygone(p):
	p = np.asarray(p, dtype=np.float64)
	if len(p) < 3:
		return 0.0
	return abs(float((p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum())) / 2


def _decouper_cadre(poly):
	"""Sutherland–Hodgman : polygone découpé par le carré [0, 768]²."""
	sortie = [tuple(p) for p in poly]
	for axe, limite, garder in ((0, 0.0, lambda v, l: v >= l), (0, TAILLE, lambda v, l: v <= l),
			(1, 0.0, lambda v, l: v >= l), (1, TAILLE, lambda v, l: v <= l)):
		entree, sortie = sortie, []
		if not entree:
			break
		precedent = entree[-1]
		for courant in entree:
			dedans_c, dedans_p = garder(courant[axe], limite), garder(precedent[axe], limite)
			if dedans_c:
				if not dedans_p:
					sortie.append(_intersection(precedent, courant, axe, limite))
				sortie.append(courant)
			elif dedans_p:
				sortie.append(_intersection(precedent, courant, axe, limite))
			precedent = courant
	return sortie


def _intersection(p, q, axe, limite):
	u = (limite - p[axe]) / (q[axe] - p[axe])
	return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)


def cadre_ovale(points, ovale):
	"""faceOvalCrop : part de l'ovale hors de l'image et plus grand débordement (px)."""
	ov = np.asarray(points, dtype=np.float64)[ovale, :2]
	surface = _aire_polygone(ov)
	dedans = _aire_polygone(_decouper_cadre(ov))
	sortie = min(max(1 - dedans / surface, 0.0), 1.0) if surface else 1.0
	debord = float(max(0.0, np.max(np.stack([-ov[:, 0], ov[:, 0] - TAILLE, -ov[:, 1], ov[:, 1] - TAILLE]))))
	return {'outsideArea': float(sortie), 'maxOverflow': debord}


def decision_garde(mesures, seuils=None, canonique=True):
	"""Décision du Morphing complet (spec §4.8, annexe B) à partir des mesures de garde() :
	statut 'bonne' | 'adaptée' | 'refusée', score, raison et avertissement en français.
	canonique=False : règle V20 (replis ≤ 4 %, effondrement ≤ 8 %)."""
	s = dict(GARDE)
	s.update(seuils or {})
	q, can = mesures['trajet'], mesures['canonique']
	cadres = mesures['cadres']
	pct = lambda v: ('%.1f' % (v * 100)).replace('.', ',') + ' %'
	sortie = max(c['outsideArea'] for c in cadres)
	debord = max(c['maxOverflow'] for c in cadres)
	raison = ''
	if not (q['valid'] and can['valid']):
		raison = 'trajectoire du visage non mesurable'
	elif sortie > s['cadre_sortie'] or debord > s['cadre_debord']:
		raison = 'une partie du visage sortirait du cadre (%s de l\'ovale, %.0f px)' % (pct(sortie), debord)
	elif not canonique:
		if q['flipArea'] > 0.04 or q['collapseArea'] > s['effondrement']:
			raison = 'surface retournée %s (mesure V20 : inclut les zones cachées dans une photo)' % pct(q['flipArea'])
	elif can['inversionArea'] > s['inversion']:
		raison = 'le visage se retournerait pendant le morphing sur %s de sa surface' % pct(can['inversionArea'])
	elif q['foldArea'] > s['repli']:
		raison = 'le maillage 2D se replierait sur %s du visage' % pct(q['foldArea'])
	elif q['collapseArea'] > s['effondrement']:
		raison = '%s du visage s\'écraserait pendant le morphing' % pct(q['collapseArea'])
	avertissement = ''
	if canonique and can['valid'] and can['unobservedPeak'] > s['texture']:
		avertissement = ('texture non observée jusqu\'à %s du visage visible (surfaces cachées dans A %s, dans B %s)'
			% (pct(can['unobservedPeak']), pct(can['hiddenA']), pct(can['hiddenB'])))
	instable = (can['inversionArea'] + q['foldArea']) if canonique else q['flipArea']
	score = js_round(min(max(100 - instable * 1200 - q['collapseArea'] * 450, 0 if canonique else 50), 99))
	if raison:
		statut, score = 'refusée', min(score, 49)
	else:
		t = mesures['topologie']
		bonne = (sortie <= BONNE['sortie'] and debord <= BONNE['debord'] and q['flipArea'] <= BONNE['retournee']
			and q['collapseArea'] <= BONNE['effondree'] and t['largestUnstable'] <= BONNE['instable']
			and t['severeStretchArea'] <= BONNE['severe'] and t['p95Stretch'] <= BONNE['p95'])
		statut = 'bonne' if bonne else 'adaptée'
	return {'statut': statut, 'accepte': not raison, 'score': score, 'raison': raison,
		'avertissement': avertissement, 'regle': 'canonique' if canonique else 'V20'}


# -- Modèle complet d'une paire ------------------------------------------------------------

def _niveaux_secteurs(niveau, n):
	"""Deux secteurs voisins restent à un cran au plus l'un de l'autre (cercle)."""
	for _ in range(n):
		for i in range(n):
			niveau[i] = max(niveau[i], niveau[(i + 1) % n] - 1, niveau[(i - 1) % n] - 1)
	return niveau


def construire(reperes_a, reperes_b, anneau_a, anneau_b, triangles_peau, ovale, alignement_iris=True,
		canon=None, pose=False, secteurs=False, alphas=None):
	"""Construit le maillage et le trajet de la paire (A → B). MLS désactivée.

	reperes_* : (478, ≥2) pixels, z en 3e colonne si présent ; anneau_* : anneau de tête voulu
	(36 points de la V20, ou 36/72 mesurés sur le détourage) ou None (anneau de secours).
	canon : modèle canonique (dict de canonical_face.json) pour la pose 3D et la garde.
	pose : trajet de pose 3D (Procrustes + slerp) au lieu du cadre 2D des yeux.
	secteurs : anneau relâché secteur par secteur (sinon d'un bloc, comme la V20).
	alphas : (alphaA8, alphaB8) des détourages, pour tolérer les replis où les deux sont blancs.
	Renvoie un dict (aucune image) : sommets bruts A/B, triangles ordonnés (cadre puis visage),
	formes normalisées, cadres, pose, profondeurs, qualité du trajet, garde, choix de l'anneau.
	"""
	a3 = np.zeros((NB_REPERES, 3))
	b3 = np.zeros((NB_REPERES, 3))
	ra = np.asarray(reperes_a, dtype=np.float64)[:NB_REPERES]
	rb = np.asarray(reperes_b, dtype=np.float64)[:NB_REPERES]
	if ra.shape[0] != NB_REPERES or rb.shape[0] != NB_REPERES:
		raise ValueError('Repères invalides')
	a3[:, :ra.shape[1]] = ra[:, :3]
	b3[:, :rb.shape[1]] = rb[:, :3]
	a, b = a3[:, :2], b3[:, :2]
	ovale = [int(i) for i in ovale]
	if not (np.isfinite(a3).all() and np.isfinite(b3).all()):
		raise ValueError('Repères invalides')
	a_profondeur = ra.shape[1] >= 3 and rb.shape[1] >= 3
	ci = canon_image(canon) if canon is not None else None
	cadre_a, cadre_b = cadre_visage(a), cadre_visage(b)
	forme_a, forme_b = normaliser(a, cadre_a), normaliser(b, cadre_b)
	tp = trajet_pose(a3, b3, ci) if (pose and ci is not None and a_profondeur) else None
	if tp is not None:
		front_a, front_b = frontaliser(a3, tp['A']), frontaliser(b3, tp['B'])

	def visage_3d(t):
		"""Sommets du visage (478, 3) : x, y en pixels, z le long du même trajet."""
		if t == 0:
			return a3.copy()
		if t == 1:
			return b3.copy()
		if tp is not None:
			return placer_pose(front_a + (front_b - front_a) * t, cadre_pose(tp, t))
		cadre = interpoler_cadre(cadre_a, cadre_b, t)
		xy = placer(forme_a + (forme_b - forme_a) * t, cadre)
		z = (a3[:, 2] / cadre_a[1] * (1 - t) + b3[:, 2] / cadre_b[1] * t) * cadre[1]
		return np.concatenate([xy, z[:, None]], axis=1)

	visage_a = lambda t: visage_3d(t)[:, :2]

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

	# Anneau de tête : la part détectée la plus grande qui garde le cadre sans repli.
	n_anneau = len(anneau_a) if anneau_a is not None else len(ovale)
	dense = n_anneau == 2 * len(ovale)
	secours_a, secours_b = anneau_secours(a, ovale, dense), anneau_secours(b, ovale, dense)
	voulu_a = np.asarray(anneau_a, dtype=np.float64)[:, :2] if anneau_a is not None and len(anneau_a) == len(secours_a) else secours_a
	voulu_b = np.asarray(anneau_b, dtype=np.float64)[:, :2] if anneau_b is not None and len(anneau_b) == len(secours_b) else secours_b
	# Profondeur d'ancrage de chaque point de l'anneau : celle de son repère de l'ovale (milieu
	# des deux repères voisins pour les rayons ajoutés de l'anneau dense).
	z_ov_a, z_ov_b = a3[ovale, 2], b3[ovale, 2]
	if dense:
		z_anneau_a = np.stack([z_ov_a, (z_ov_a + np.roll(z_ov_a, -1)) * 0.5], axis=1).reshape(-1)
		z_anneau_b = np.stack([z_ov_b, (z_ov_b + np.roll(z_ov_b, -1)) * 0.5], axis=1).reshape(-1)
	else:
		z_anneau_a, z_anneau_b = z_ov_a.copy(), z_ov_b.copy()

	def chemin_cadre(tete_a, tete_b):
		norm_ta, norm_tb = normaliser(tete_a, cadre_a), normaliser(tete_b, cadre_b)
		if tp is not None:
			fta = frontaliser(np.concatenate([tete_a, z_anneau_a[:, None]], axis=1), tp['A'])
			ftb = frontaliser(np.concatenate([tete_b, z_anneau_b[:, None]], axis=1), tp['B'])
		else:
			fta = ftb = None

		def tete_t(t):
			if t == 0:
				return tete_a
			if t == 1:
				return tete_b
			if tp is not None:
				return placer_pose(fta + (ftb - fta) * t, cadre_pose(tp, t))[:, :2]
			return placer(norm_ta + (norm_tb - norm_ta) * t, interpoler_cadre(cadre_a, cadre_b, t))

		return (lambda t: etendre_au_cadre(visage_a(t), tete_t(t), ovale)[0]), norm_ta, norm_tb, fta, ftb

	def essai(quantites):
		q = np.asarray(quantites, dtype=np.float64).reshape(-1, 1) if np.ndim(quantites) else quantites
		tete_a = secours_a + (voulu_a - secours_a) * q
		tete_b = secours_b + (voulu_b - secours_b) * q
		premier, tri_cadre = etendre_au_cadre(a, tete_a, ovale)
		second, _ = etendre_au_cadre(b, tete_b, ovale)
		cadre_complet, norm_ta, norm_tb, fta, ftb = chemin_cadre(tete_a, tete_b)
		metriques = controle_topologie(premier, second, tri_cadre)
		trajet = controle_trajet(premier, second, tri_cadre, cadre_complet, details=True)
		return {'quantite': quantites, 'tete_a': tete_a, 'tete_b': tete_b, 'premier': premier, 'second': second,
			'triangles': tri_cadre, 'metriques': metriques, 'trajet': trajet, 'norm_ta': norm_ta, 'norm_tb': norm_tb,
			'fta': fta, 'ftb': ftb}

	choix = None
	if secteurs:
		# FIX_HEAD_RING_SECTORS : chaque secteur part de l'anneau détecté ; seuls les secteurs dont
		# un triangle de contexte se replie, s'écrase ou s'étire (> 12) avancent d'un cran.
		niveau = [0] * n_anneau
		base_ids = NB_REPERES
		for _ in range(n_anneau * len(QUANTITES_ANNEAU)):
			e = essai([QUANTITES_ANNEAU[k] for k in niveau])
			chemin_ok = e['trajet']
			if not chemin_ok['valid']:
				break
			sect = lambda ids: [(i - base_ids) % n_anneau for i in ids if i >= base_ids]
			tolere = []
			if alphas is not None:
				for f in chemin_ok['failed']:
					ids = e['triangles'][f['index']]
					if all(i >= base_ids for i in ids) and all(
							_triangle_blanc(alphas[k], [m[i] for i in ids]) for k, m in ((0, e['premier']), (1, e['second']))):
						tolere.append(f)
			poids_tolere = sum(f['weight'] for f in tolere)
			bloquants = [f for f in chemin_ok['failed'] if f not in tolere] if poids_tolere <= REPLI_TOLERE_ANNEAU else chemin_ok['failed']
			if not bloquants and e['metriques']['p99Stretch'] <= 12:
				e['repli_tolere'] = poids_tolere
				choix = e
				break
			etires = [] if bloquants else [ids for ids in e['triangles']
				if _etirement([e['premier'][i] for i in ids], [e['second'][i] for i in ids])[0] > 12]
			touches = set(s for f in bloquants for s in sect(e['triangles'][f['index']])) if bloquants else \
				set(s for ids in etires for s in sect(ids)) if etires else set(range(n_anneau))
			change = False
			for k in touches:
				if niveau[k] < len(QUANTITES_ANNEAU) - 1:
					niveau[k] += 1
					change = True
			if not change:
				break
			niveau = _niveaux_secteurs(niveau, n_anneau)
	if choix is None:
		for quantite in QUANTITES_ANNEAU:
			e = essai(quantite)
			if e['trajet']['valid'] and e['trajet']['flipArea'] <= 1e-10 and e['trajet']['collapseArea'] <= 1e-10 and e['metriques']['p99Stretch'] <= 12:
				choix = e
				break
	if choix is None:
		raise ValueError('Aucun anneau de tête ne garde le cadre sans repli')
	quantite = choix['quantite']
	quantite_moyenne = float(np.mean(quantite)) if np.ndim(quantite) else float(quantite)

	# Garde : règle V20 (usable) et garde canonique (spec §4.8), sur le trajet rendu.
	garde = None
	if ci is not None and a_profondeur:
		garde = {'trajet': qualite, 'canonique': garde_canonique(a3, b3, peau, ci, visage_a),
			'cadres': [cadre_ovale(a, ovale), cadre_ovale(b, ovale)],
			'topologie': controle_topologie(a, b, peau)}
	ecart_yeux = 0.5 * (float(np.hypot(*(a[263] - a[33]))) + float(np.hypot(*(b[263] - b[33]))))
	return {
		'cadre_a': cadre_a, 'cadre_b': cadre_b,
		'forme_a': forme_a, 'forme_b': forme_b,
		'tete_norm_a': choix['norm_ta'], 'tete_norm_b': choix['norm_tb'],
		'bruts_a': choix['premier'], 'bruts_b': choix['second'],
		'triangles': choix['triangles'] + triangles_visage,
		'nb_triangles_cadre': len(choix['triangles']),
		'ouvertures_yeux': ['eventail' if e else 'bande' for e in eventails],
		'qualite': qualite, 'garde': garde,
		'anneau': {'quantite': quantite, 'quantite_moyenne': quantite_moyenne, 'rayons': n_anneau,
			'secteurs': bool(secteurs), 'metriques': choix['metriques'], 'trajet': choix['trajet'],
			'repli_tolere': choix.get('repli_tolere', 0.0)},
		'usable': qualite['valid'] and qualite['flipArea'] <= 0.04 and qualite['collapseArea'] <= 0.08,
		'ovale': ovale,
		# Profondeur et pose (J3).
		'z_a': a3[:, 2].copy(), 'z_b': b3[:, 2].copy(), 'z_anneau_a': z_anneau_a, 'z_anneau_b': z_anneau_b,
		'profondeur': bool(a_profondeur), 'ecart_yeux': ecart_yeux,
		'pose': tp, 'front_a': front_a if tp is not None else None, 'front_b': front_b if tp is not None else None,
		'front_tete_a': choix['fta'], 'front_tete_b': choix['ftb'],
		'trajet_pose': 'procrustes-quaternion' if tp is not None else 'cadre-2d',
	}


def sommets_3d(modele, t):
	"""Positions (N, 3) à l'instant t : x, y en pixels et profondeur z, anneaux décalés
	derrière l'ovale (référence CPU, mêmes formules que le GPU)."""
	n = len(modele['tete_norm_a'])
	base = NB_REPERES
	niveau = np.zeros(base + 3 * n)
	niveau[base:base + n], niveau[base + n:base + 2 * n], niveau[base + 2 * n:] = 1, 2, 3
	decalage = niveau * DECALAGE_ANNEAU * modele['ecart_yeux']
	if t <= 0 or t >= 1:
		bruts = modele['bruts_a'] if t <= 0 else modele['bruts_b']
		z_v = modele['z_a'] if t <= 0 else modele['z_b']
		z_t = modele['z_anneau_a'] if t <= 0 else modele['z_anneau_b']
		z = np.concatenate([z_v, z_t, z_t, z_t])
		return np.concatenate([bruts, (z + decalage)[:, None]], axis=1)
	tp = modele['pose']
	cadre2d = interpoler_cadre(modele['cadre_a'], modele['cadre_b'], t)
	if tp is not None:
		c = cadre_pose(tp, t)
		visage = placer_pose(modele['front_a'] + (modele['front_b'] - modele['front_a']) * t, c)
		tete = placer_pose(modele['front_tete_a'] + (modele['front_tete_b'] - modele['front_tete_a']) * t, c)
		xy_v, z_v, xy_t, z_t = visage[:, :2], visage[:, 2], tete[:, :2], tete[:, 2]
	else:
		xy_v = placer(modele['forme_a'] + (modele['forme_b'] - modele['forme_a']) * t, cadre2d)
		xy_t = placer(modele['tete_norm_a'] + (modele['tete_norm_b'] - modele['tete_norm_a']) * t, cadre2d)
		sa, sb, s = modele['cadre_a'][1], modele['cadre_b'][1], cadre2d[1]
		z_v = (modele['z_a'] / sa * (1 - t) + modele['z_b'] / sb * t) * s
		z_t = (modele['z_anneau_a'] / sa * (1 - t) + modele['z_anneau_b'] / sb * t) * s
	xy = etendre_au_cadre(xy_v, xy_t, modele['ovale'])[0]
	z = np.concatenate([z_v, z_t, z_t, z_t])
	return np.concatenate([xy, (z + decalage)[:, None]], axis=1)


def sommets_a(modele, t):
	"""Positions (N, 2) en pixels à l'instant t (référence CPU, même formule que le GPU)."""
	return sommets_3d(modele, t)[:, :2]


def attributs_gpu(modele):
	"""Attributs par sommet pour le vertex shader (float32) :
	  formes (N, 4) : forme A (x, y) et forme B (x, y) dans le repère 2D des yeux ;
	  bord   (N, 4) : point fixe du bord (x, y), coefficient k vers ce point, niveau de
	                  profondeur de l'anneau × 0,25 (0 visage, 0,25 anneau, 0,5 extérieur, 0,75 bord) ;
	  uv     (N, 4) : uvA (u, v) et uvB (u, v), v = 1 − y/768 (texture TouchDesigner) ;
	  posea, poseb (N, 4) : frontale 3D de A et de B (trajet de pose ; 0 sans pose), et en w la
	                  profondeur normalisée z / échelle du cadre 2D (trajet 2D) ;
	  p      (N, 3) : position monde de A (x, 768 − y, 0), pour le viewer de la géométrie.
	"""
	n = len(modele['tete_norm_a'])
	bruts_a, bruts_b = modele['bruts_a'], modele['bruts_b']
	total = len(bruts_a)
	formes = np.zeros((total, 4))
	bord = np.zeros((total, 4))
	posea = np.zeros((total, 4))
	poseb = np.zeros((total, 4))
	formes[:NB_REPERES, :2] = modele['forme_a']
	formes[:NB_REPERES, 2:] = modele['forme_b']
	sa, sb = modele['cadre_a'][1], modele['cadre_b'][1]
	posea[:NB_REPERES, 3] = modele['z_a'] / sa
	poseb[:NB_REPERES, 3] = modele['z_b'] / sb
	if modele['pose'] is not None:
		posea[:NB_REPERES, :3] = modele['front_a']
		poseb[:NB_REPERES, :3] = modele['front_b']
	contour = anneau_bord(n)
	for niveau, debut in enumerate((NB_REPERES, NB_REPERES + n, NB_REPERES + 2 * n), start=1):
		formes[debut:debut + n, :2] = modele['tete_norm_a']
		formes[debut:debut + n, 2:] = modele['tete_norm_b']
		bord[debut:debut + n, 3] = niveau * DECALAGE_ANNEAU
		posea[debut:debut + n, 3] = modele['z_anneau_a'] / sa
		poseb[debut:debut + n, 3] = modele['z_anneau_b'] / sb
		if modele['pose'] is not None:
			posea[debut:debut + n, :3] = modele['front_tete_a']
			poseb[debut:debut + n, :3] = modele['front_tete_b']
		if niveau >= 2:
			bord[debut:debut + n, :2] = contour
			bord[debut:debut + n, 2] = ANNEAU_EXTERIEUR if niveau == 2 else 1.0
	uv = np.stack([bruts_a[:, 0] / TAILLE, 1 - bruts_a[:, 1] / TAILLE, bruts_b[:, 0] / TAILLE, 1 - bruts_b[:, 1] / TAILLE], axis=1)
	p = np.stack([bruts_a[:, 0], TAILLE - bruts_a[:, 1], np.zeros(total)], axis=1)
	return {'formes': formes.astype(np.float32), 'bord': bord.astype(np.float32), 'uv': uv.astype(np.float32),
		'posea': posea.astype(np.float32), 'poseb': poseb.astype(np.float32),
		'p': p.astype(np.float32), 'triangles': np.asarray(modele['triangles'], dtype=np.int32)}


def uniformes_cadres(modele):
	"""Deux vec4 pour le GPU : (cx, cy, ln échelle, angle) de A et de B, l'angle de B déroulé
	par le chemin court, pour que mix(A, B, t) reproduise interpoler_cadre."""
	(ca, sa, aa), (cb, sb, ab) = modele['cadre_a'], modele['cadre_b']
	diff = ab - aa
	tour = math.atan2(math.sin(diff), math.cos(diff))
	return ((float(ca[0]), float(ca[1]), math.log(sa), aa), (float(cb[0]), float(cb[1]), math.log(sb), aa + tour))


def uniformes_pose(modele):
	"""Uniformes du trajet de pose : (cx, cy, cz, ln s) de A et B, quaternions (x, y, z, w) de A et
	B (B dans le même hémisphère que A). Valeurs neutres sans pose."""
	tp = modele['pose']
	if tp is None:
		neutre = (0.0, 0.0, 0.0, 0.0)
		return {'poseA': neutre, 'poseB': neutre, 'quatA': (0.0, 0.0, 0.0, 1.0), 'quatB': (0.0, 0.0, 0.0, 1.0)}
	a, b = tp['A'], tp['B']
	return {'poseA': (float(a['c'][0]), float(a['c'][1]), float(a['c'][2]), math.log(a['s'])),
		'poseB': (float(b['c'][0]), float(b['c'][1]), float(b['c'][2]), math.log(b['s'])),
		'quatA': tuple(float(v) for v in a['q']), 'quatB': tuple(float(v) for v in b['q'])}


# -- Animation aller-retour avec pauses (prototype étape 0, ENDPOINT_CYCLE) -----------------

PHASE_PAR_SECONDE = 0.65   # unités de phase par seconde à la vitesse 1 (prototype étape 0)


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


def t_anime(t_curseur, phase, rampe, traversee=2.2, pause=0.45):
	"""t affiché en lecture (J3, première pause sur A exacte) : pendant la rampe (rampe < 1),
	glissement lissé du curseur vers A, qui vaut exactement 0 à la fin de la rampe ; ensuite le
	cycle 0 (pause) → 1 → 1 (pause) → 0, la phase ne comptant qu'à partir de la fin de la rampe.
	phase : phase écoulée depuis la fin de la rampe (horloge arrêtée pendant la rampe)."""
	if rampe < 1:
		return min(1.0, max(0.0, t_curseur * (1 - lissage(rampe))))
	return cycle_extremites(phase, traversee, pause)
