"""Extrait le modèle canonique du visage MediaPipe de face_landmarker.task (jalon J3).

Le fichier officiel face_landmarker.task (float16/1, Apache-2.0, spec §6.1) contient
geometry_pipeline_metadata_landmarks.binarypb : le maillage canonique (468 sommets en cm,
898 triangles au bobinage cohérent) et la base Procrustes (33 repères rigides et leurs poids).
Ce script le décode (protobuf minimal, sans dépendance) et écrit data/canonical_face.json.

Ce sont des données du modèle, pas d'un visage : le fichier peut être publié (Apache-2.0,
voir data/mediapipe-LICENSE.txt). Il sert :
  - au trajet de pose 3D (Procrustes pondéré, quaternion de Horn, spec §4.9 étape 2) ;
  - à la garde canonique (bobinage canonique : surfaces vues de dos dans une photo, §4.8).

Repère du fichier (celui de MediaPipe) : x vers la droite d'un visage de face, y vers le
haut, z vers la caméra, en centimètres.

Usage (venv du scratchpad, hors de TouchDesigner) :
  python -I scripts/prep/extraire_modele_canonique.py --task models/face_landmarker.task \
      --sortie data/canonical_face.json
Le script refuse un .task dont le SHA-256 n'est pas celui de la spécification.
"""
import argparse
import hashlib
import json
import struct
import sys
import zipfile

SHA256_ATTENDU = '64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff'
URL = 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'
MEMBRE = 'geometry_pipeline_metadata_landmarks.binarypb'
# Annexe A de la spécification : 33 indices et poids, à vérifier contre le fichier officiel.
ANNEXE_A_IDS = [4, 6, 10, 33, 54, 67, 117, 119, 121, 127, 129, 132, 133, 136, 143, 147, 198, 205,
	263, 284, 297, 346, 348, 350, 356, 358, 361, 362, 365, 372, 376, 420, 425]
ANNEXE_A_POIDS = [0.0709099, 0.0321001, 0.00844655, 0.0587242, 0.00766708, 0.00907806, 0.00979194,
	0.0145654, 0.0185914, 0.00519799, 0.120625, 0.00556002, 0.0532862, 0.0668905, 0.0148165,
	0.0142628, 0.0254622, 0.0472523, 0.0587242, 0.00766708, 0.00907806, 0.00979194, 0.0145654,
	0.0185914, 0.00519799, 0.120625, 0.00556002, 0.0532862, 0.0668905, 0.0148165, 0.0142628,
	0.0254622, 0.0472523]


def _varint(b, i):
	r = s = 0
	while True:
		c = b[i]
		i += 1
		r |= (c & 0x7F) << s
		s += 7
		if c < 0x80:
			return r, i


def _champs(b):
	"""Liste (numéro, type, valeur) d'un message protobuf (types 0, 1, 2, 5)."""
	i, sortie = 0, []
	while i < len(b):
		cle, i = _varint(b, i)
		numero, type_ = cle >> 3, cle & 7
		if type_ == 0:
			v, i = _varint(b, i)
		elif type_ == 1:
			v, i = b[i:i + 8], i + 8
		elif type_ == 2:
			n, i = _varint(b, i)
			v, i = b[i:i + n], i + n
		elif type_ == 5:
			v, i = b[i:i + 4], i + 4
		else:
			raise ValueError('Type protobuf inattendu : %d' % type_)
		sortie.append((numero, type_, v))
	return sortie


def _flottants(champs, numero):
	vals = []
	for n, t, v in champs:
		if n != numero:
			continue
		if t == 5:
			vals.append(struct.unpack('<f', v)[0])
		elif t == 2:   # forme « packed »
			vals.extend(struct.unpack('<%df' % (len(v) // 4), v))
	return vals


def _entiers(champs, numero):
	vals = []
	for n, t, v in champs:
		if n != numero:
			continue
		if t == 0:
			vals.append(v)
		elif t == 2:
			i = 0
			while i < len(v):
				x, i = _varint(v, i)
				vals.append(x)
	return vals


def extraire(chemin_task):
	with open(chemin_task, 'rb') as f:
		brut = f.read()
	sha = hashlib.sha256(brut).hexdigest()
	if sha != SHA256_ATTENDU:
		raise SystemExit('SHA-256 inattendu pour %s : %s' % (chemin_task, sha))
	with zipfile.ZipFile(chemin_task) as z:
		data = z.read(MEMBRE)
	# GeometryPipelineMetadata : 1 = canonical_mesh (Mesh3d), 2 = procrustes_landmark_basis
	# (WeightedLandmarkRef : 1 = landmark_id, 2 = weight), 3 = input_source.
	haut = _champs(data)
	maillage = [v for n, t, v in haut if n == 1 and t == 2]
	if len(maillage) != 1:
		raise SystemExit('Maillage canonique introuvable')
	mesh = _champs(maillage[0])
	sommets = _flottants(mesh, 3)        # VERTEX_PT : x, y, z, u, v par sommet
	indices = _entiers(mesh, 4)
	if len(sommets) != 468 * 5 or len(indices) != 898 * 3:
		raise SystemExit('Tailles inattendues : %d flottants, %d indices' % (len(sommets), len(indices)))
	base = []
	for n, t, v in haut:
		if n == 2 and t == 2:
			c = _champs(v)
			ident = _entiers(c, 1)
			poids = _flottants(c, 2)
			base.append((ident[0] if ident else 0, poids[0] if poids else 0.0))
	if len(base) != 33:
		raise SystemExit('Base Procrustes inattendue : %d repères' % len(base))
	xyz = [[round(sommets[5 * i + k], 6) for k in range(3)] for i in range(468)]
	uv = [[round(sommets[5 * i + 3 + k], 6) for k in range(2)] for i in range(468)]
	triangles = [indices[3 * i:3 * i + 3] for i in range(898)]
	ids = [b[0] for b in base]
	poids = [b[1] for b in base]
	# Vérification de l'annexe A (spec : « vérifie ces valeurs contre le fichier officiel »).
	ecart_poids = max(abs(a - b) for a, b in zip(poids, ANNEXE_A_POIDS))
	verif = {'ids_identiques': ids == ANNEXE_A_IDS, 'ecart_max_poids': ecart_poids,
		'poids_identiques_a_1e-6': ecart_poids < 1e-6}
	return {
		'format': 'morphing-td-canonical-face-v1',
		'source': {'fichier': 'face_landmarker.task', 'membre': MEMBRE, 'url': URL, 'sha256': sha,
			'auteur': 'The MediaPipe Authors / Google', 'licence': 'Apache-2.0 (voir mediapipe-LICENSE.txt)'},
		'repere': 'x vers la droite d\'un visage de face, y vers le haut, z vers la caméra ; centimètres',
		'sommets': xyz, 'uv': uv, 'triangles': triangles,
		'procrustes': {'indices': ids, 'poids': poids},
		'verification_annexe_a': verif,
	}


def main(argv=None):
	ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
	ap.add_argument('--task', required=True)
	ap.add_argument('--sortie', required=True)
	args = ap.parse_args(argv)
	modele = extraire(args.task)
	texte = json.dumps(modele, ensure_ascii=False, separators=(',', ':'))
	with open(args.sortie, 'w', encoding='utf-8', newline='\n') as f:
		f.write(texte + '\n')
	v = modele['verification_annexe_a']
	print('OK : %d sommets, %d triangles, base Procrustes %d ; annexe A : indices %s, écart max des poids %.3g'
		% (len(modele['sommets']), len(modele['triangles']), len(modele['procrustes']['indices']),
			'identiques' if v['ids_identiques'] else 'DIFFÉRENTS', v['ecart_max_poids']))
	print('SHA-256 de la sortie :', hashlib.sha256((texte + '\n').encode('utf-8')).hexdigest())
	return 0


if __name__ == '__main__':
	sys.exit(main())
