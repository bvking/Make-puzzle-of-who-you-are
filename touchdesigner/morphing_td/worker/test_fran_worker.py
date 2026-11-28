"""Test du worker FRAN (fran_worker.py), hors de TouchDesigner, sur p03 et p05 SEULEMENT.

Lancement (venv du worker ; ≈ 30 à 60 s, la première fois + compilation CoreML ≈ 5 s) :
    worker/.venv/bin/python -I worker/test_fran_worker.py [--sortie mesures.json] [--rapide]

p04 est EXCLU de tout ce qui touche FRAN (âge incertain) ; p01/p02 sont interdits partout.
Vérifie : mauvais jeton refusé, écoute sur 127.0.0.1 seulement, aucune autre connexion réseau, refus du
worker lui-même (âge < 21, k ∉ {1, 2}, longueur, pose tournée), calcul réel de A′ + A″ (durée, fournisseur,
formats des réponses, teint jamais éclairci), contrôle FRV1, annulation, « occupé », santé sans donnée de
visage, arrêt par shutdown / SIGTERM / parent disparu, aucun fichier écrit (dossier courant, TMPDIR),
télémétrie d'onnxruntime coupée (dossier Microsoft inchangé), cache CoreML seulement dans son dossier privé.
N'écrit que des mesures (durées, tailles, écarts), jamais d'image, de repère ni d'âge réel.
--rapide : saute les essais d'arrêt (SIGTERM, parent disparu). --fournisseur coreml:CPUOnly --paralleles 3 :
réglages par défaut de TouchDesigner (J8).
"""
import os
# Ce processus de test n'importe pas onnxruntime (version lue dans les métadonnées du paquet) ; par
# précaution, la télémétrie est coupée ici aussi. Elle est RETIRÉE de l'environnement du worker lancé :
# le worker doit la couper lui-même (vérifié en fin de test).
os.environ['ORT_DISABLE_TELEMETRY'] = '1'
import argparse
import asyncio
import importlib.metadata
import json
import math
import secrets
import socket
import struct
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
# Ni ce test ni le worker n'écrivent de bytecode dans worker/ : le test vérifie que worker/__pycache__
# ne reçoit rien pendant la vie du worker.
sys.dont_write_bytecode = True
sys.path.insert(0, ICI)
import fran_delta as F  # noqa: E402
import memoire_mac  # noqa: E402

FRAN_AUTORISES = ('open-laugh', 'closed-eyes')          # p03, p05 seulement
MODELES = json.load(open(os.path.join(ICI, 'modeles.json'), encoding='utf-8'))
MODELE = os.path.join(RACINE, MODELES['fran']['fichier'])
SEGMENTEUR = os.path.join(RACINE, MODELES['selfie_multiclass']['fichier'])
LANDMARKER = os.path.join(RACINE, MODELES['face_landmarker']['fichier'])
ENTETE_DEMANDE = struct.Struct('<4sIIfIIII')
ENTETE_DELTA = struct.Struct('<4sIIIII')
ENTETE_META = struct.Struct('<4sIIII')
TELEMETRIE = os.path.expanduser('~/Library/Application Support/Microsoft/DeveloperTools/.onnxruntime')
E5RT = os.path.expanduser('~/Library/Caches/org.python.python/com.apple.e5rt.e5bundlecache')
PYCACHE = os.path.join(ICI, '__pycache__')


def port_libre():
	s = socket.socket()
	s.bind(('127.0.0.1', 0))
	p = s.getsockname()[1]
	s.close()
	return p


REGLAGES = []      # options du worker (--fournisseur, --paralleles), depuis la ligne de commande du test


def commande(port, parent_pid=0):
	return [os.path.join(ICI, '.venv', 'bin', 'python'), '-I', os.path.join(ICI, 'fran_worker.py'),
		'--port', str(port), '--modele', MODELE, '--sha256', MODELES['fran']['sha256'],
		'--segmenteur', SEGMENTEUR, '--sha256-segmenteur', MODELES['selfie_multiclass']['sha256']] + REGLAGES + [
		'--parent-pid', str(parent_pid)]


def lancer(port, jeton, cwd, tmp, parent_pid=0):
	# Pas d'ORT_DISABLE_TELEMETRY ici : le worker doit couper la télémétrie lui-même (vérifié plus bas).
	env = {k: v for k, v in os.environ.items() if k != 'ORT_DISABLE_TELEMETRY'}
	env.update(FRAN_JETON=jeton, TMPDIR=tmp)
	return subprocess.Popen(commande(port, parent_pid), cwd=cwd, env=env, stdin=subprocess.DEVNULL,
		stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


async def connecter(port, essais=200):
	from websockets.asyncio.client import connect
	for _ in range(essais):
		try:
			return await connect('ws://127.0.0.1:%d' % port, max_size=16 << 20, compression=None)
		except OSError:
			await asyncio.sleep(0.05)
	raise RuntimeError('worker injoignable')


def image_sur_blanc(chemin):
	im = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
	if im.ndim == 3 and im.shape[2] == 4:
		a = im[:, :, 3:4].astype(np.float32) / 255.0
		im = np.clip(np.rint(im[:, :, :3] * a + 255.0 * (1 - a)), 0, 255).astype(np.uint8)
	return np.ascontiguousarray(im[:, :, ::-1])      # RGB


def reperes_mediapipe(rgb):
	"""478 repères (px, y vers le bas, z × 768) et matrice 4 × 4 par MediaPipe IMAGE (portrait public)."""
	import mediapipe as mp
	from mediapipe.tasks import python as mpt
	from mediapipe.tasks.python import vision
	opts = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=LANDMARKER),
		running_mode=vision.RunningMode.IMAGE, num_faces=1, output_facial_transformation_matrixes=True)
	with vision.FaceLandmarker.create_from_options(opts) as lm:
		r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
	pts = np.array([(q.x, q.y, q.z) for q in r.face_landmarks[0]], np.float64) * rgb.shape[0]
	return pts, np.asarray(r.facial_transformation_matrixes[0], np.float64).ravel()


def matrice_tournee(lacet_deg):
	a = math.radians(lacet_deg)
	m = np.eye(4)
	m[:3, :3] = 3.0 * np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
	return m.ravel()


def demande(ident, age, masque, image, reperes, matrice, drapeaux=0, gen=1):
	return (ENTETE_DEMANDE.pack(b'FRQ1', ident, gen, float(age), masque, image.shape[0], reperes.shape[0], drapeaux)
		+ np.ascontiguousarray(image, np.uint8).tobytes() + np.asarray(reperes, '<f4').tobytes()
		+ np.asarray(matrice, '<f4').tobytes())


async def authentifier(ws, jeton, gen=1):
	"""Poignée de main (revue J8) : défi de TouchDesigner, preuve du worker vérifiée, preuve de TouchDesigner.
	Le jeton ne passe jamais sur la connexion. Renvoie le message « defi » du worker."""
	import fran_worker as W
	defi = secrets.token_hex(16)
	await ws.send(json.dumps({'type': 'hello', 'gen': gen, 'defi': defi}))
	d = json.loads(await ws.recv())
	if d.get('type') != 'defi' or not W.preuve_valide(W.preuve(jeton, 'worker', defi, d.get('defi')), d.get('preuve')):
		raise RuntimeError('preuve du worker refusée : %r' % (d.get('type'),))
	await ws.send(json.dumps({'type': 'auth', 'gen': gen, 'preuve': W.preuve(jeton, 'td', d['defi'], defi)}))
	return d


async def recevoir_jusqua(ws, types, ident=None, delai=60.0):
	"""Messages jusqu'au premier texte dont le type est dans types (et l'id = ident). Renvoie (textes,
	binaires, dernier)."""
	textes, binaires = [], []
	fin = time.perf_counter() + delai
	while True:
		m = await asyncio.wait_for(ws.recv(), max(0.1, fin - time.perf_counter()))
		if isinstance(m, bytes):
			binaires.append(m)
			continue
		d = json.loads(m)
		textes.append(d)
		if d.get('type') in types and (ident is None or d.get('id') in (ident, None)):
			return textes, binaires, d


def contenu_dossier(d):
	out = {}
	for racine, _, fichiers in os.walk(d):
		for f in fichiers:
			p = os.path.join(racine, f)
			try:
				out[os.path.relpath(p, d)] = os.stat(p).st_mtime
			except OSError:
				pass
	return out


def reseau(pid):
	out = subprocess.run(['/usr/sbin/lsof', '-nP', '-a', '-p', str(pid), '-i'], capture_output=True, text=True).stdout
	return sorted({' '.join(l.split()[7:]) for l in out.splitlines()[1:]})


async def scenario(port, jeton, proc, portraits):
	res = {'reseau': []}
	# 1. Mauvais jeton : preuve de « TouchDesigner » fausse (poignée de main, revue J8).
	ws = await connecter(port)
	rep = {}
	try:
		await authentifier(ws, 'x' * 32)
		ferme = False
	except RuntimeError:                       # la preuve du worker ne vaut rien pour un autre jeton
		await ws.send(json.dumps({'type': 'auth', 'gen': 1, 'preuve': '0' * 64}))
		try:
			rep = json.loads(await ws.recv())
			await ws.recv()
			ferme = False
		except Exception:
			ferme = True
	res['mauvais_jeton'] = {'code': rep.get('code'), 'connexion_fermee': ferme}
	# 2. Bon jeton : hello_ok puis ready (session créée au lancement).
	t0 = time.perf_counter()
	ws = await connecter(port)
	await authentifier(ws, jeton)
	textes, _, ready = await recevoir_jusqua(ws, ('ready', 'error'), delai=120)
	res['hello'] = textes[0]
	res['ready'] = dict(ready, ms_attente_hello=round((time.perf_counter() - t0) * 1000, 1))
	res['reseau'].append(('apres_ready', reseau(proc.pid)))
	# 3. Refus du worker lui-même (défense en profondeur), sur une image synthétique sans visage.
	img0 = np.full((768, 768, 3), 128, np.uint8)
	lm0, mat0 = portraits['open-laugh'][1], portraits['open-laugh'][2]
	refus = {}
	for nom, msg in (('age_20', demande(11, 20, 3, img0, lm0, mat0)), ('age_nan', demande(12, float('nan'), 3, img0, lm0, mat0)),
			('age_101', demande(17, 101, 3, img0, lm0, mat0)),
			('k3', demande(13, 45, 4, img0, lm0, mat0)), ('k_aucun', demande(14, 45, 0, img0, lm0, mat0)),
			('longueur', demande(15, 45, 3, img0, lm0, mat0)[:-10]), ('pose_30', demande(16, 45, 3, img0, lm0, matrice_tournee(30)))):
		await ws.send(msg)
		_, _, r = await recevoir_jusqua(ws, ('error', 'result', 'cancelled'), delai=30)
		refus[nom] = (r.get('type'), r.get('code'))
	res['refus'] = refus
	# 4. Calcul réel, p03 et p05 (A′ et A″), avec contrôle FRV1 sur p03.
	calculs = {}
	ident = 100
	for cle in FRAN_AUTORISES:
		rgb, lm, mat = portraits[cle]
		ident += 1
		drap = 1 if cle == 'open-laugh' else 0
		t = time.perf_counter()
		await ws.send(demande(ident, 45, 3, rgb, lm, mat, drapeaux=drap))
		textes, binaires, fin = await recevoir_jusqua(ws, ('result', 'error', 'cancelled'), ident, delai=120)
		ms_tour = (time.perf_counter() - t) * 1000.0
		res['reseau'].append(('pendant_' + cle, reseau(proc.pid)))
		deltas, controle, meta = {}, {}, None
		for b in binaires:
			magic = b[:4]
			if magic in (b'FRD1', b'FRV1'):
				_, i, g, k, taille, can = ENTETE_DELTA.unpack_from(b)
				t16 = np.frombuffer(b, '<f2', offset=ENTETE_DELTA.size).reshape(taille, taille, can)
				(deltas if magic == b'FRD1' else controle)[k] = t16
			elif magic == b'FRM1':
				_, i, g, n, nk = ENTETE_META.unpack_from(b)
				o = ENTETE_META.size
				M = np.frombuffer(b, '<f8', 6, o).reshape(2, 3)
				o += 48
				uv = np.frombuffer(b, '<f4', n * 2, o).reshape(n, 2)
				o += n * 8
				bil = np.frombuffer(b, '<f4', nk * 4, o).reshape(nk, 4)
				meta = {'n': n, 'M_ok': bool(np.isfinite(M).all()), 'uv_dans_01': float(((uv >= 0) & (uv <= 1)).mean()),
					'bilans': {int(r[0]): {'dL': round(float(r[1]), 3), 'absdL': round(float(r[2]), 3), 'dC': round(float(r[3]), 3)} for r in bil}}
		progres = [(d['etape'], d['fraction']) for d in textes if d.get('type') == 'progress']
		calculs[cle] = {'fin': fin.get('type'), 'ms': fin.get('ms'), 'fournisseur': fin.get('fournisseur'),
			'ms_aller_retour': round(ms_tour, 1), 'etapes': progres,
			'deltas': {k: [list(v.shape), str(v.dtype), round(float(np.abs(v.astype(np.float32)).mean() * 255), 3),
				round(float(np.abs(v.astype(np.float32)).max() * 255), 2)] for k, v in deltas.items()},
			'controle': {k: [list(v.shape), round(float(np.abs(v.astype(np.float32)).mean() * 255), 3)] for k, v in controle.items()},
			'meta': meta, 'octets_binaires': sum(len(b) for b in binaires),
			'aucun_age_dans_les_textes': all('45' not in json.dumps(d) and '40' not in json.dumps(d) and '35' not in json.dumps(d)
				for d in textes if d.get('type') in ('progress',))}
	res['calculs'] = calculs
	# 5. Occupé puis annulation pendant un calcul (p05).
	rgb, lm, mat = portraits['closed-eyes']
	await ws.send(demande(201, 45, 3, rgb, lm, mat))
	await asyncio.sleep(0.3)
	await ws.send(demande(202, 45, 3, rgb, lm, mat))
	_, _, occ = await recevoir_jusqua(ws, ('error',), 202, delai=30)
	t = time.perf_counter()
	await ws.send(json.dumps({'type': 'cancel', 'id': 201}))
	_, _, ann = await recevoir_jusqua(ws, ('cancelled', 'result', 'error'), 201, delai=60)
	res['occupe'] = occ.get('code')
	res['annulation'] = {'type': ann.get('type'), 'ms_apres_cancel': round((time.perf_counter() - t) * 1000, 1)}
	# 6. Santé : aucune donnée de visage, mémoire.
	await ws.send(json.dumps({'type': 'ping', 'id': 7}))
	_, _, pong = await recevoir_jusqua(ws, ('pong',))
	res['sante'] = pong['sante']
	res['memoire_worker'] = memoire_mac.empreinte(proc.pid)
	# 7. Arrêt propre.
	await ws.send(json.dumps({'type': 'shutdown'}))
	_, _, bye = await recevoir_jusqua(ws, ('bye',))
	res['bye'] = bye.get('type')
	return res


def ecoute(pid):
	out = subprocess.run(['/usr/sbin/lsof', '-nP', '-a', '-p', str(pid), '-iTCP', '-sTCP:LISTEN'],
		capture_output=True, text=True).stdout
	return [l.split()[8] for l in out.splitlines()[1:]]


def main():
	ap = argparse.ArgumentParser()
	ap.add_argument('--sortie', default='')
	ap.add_argument('--rapide', action='store_true')
	ap.add_argument('--fournisseur', default='', help='ex. coreml:CPUOnly (défaut du worker : auto)')
	ap.add_argument('--paralleles', default='', help='1 ou 3')
	a = ap.parse_args()
	if a.fournisseur:
		REGLAGES.extend(['--fournisseur', a.fournisseur])
	if a.paralleles:
		REGLAGES.extend(['--paralleles', a.paralleles])
	res = {}
	portraits = {}
	for cle in FRAN_AUTORISES:
		rgb = image_sur_blanc(os.path.join(RACINE, 'data', 'prepared-%s.png' % cle))
		lm, mat = reperes_mediapipe(rgb)
		portraits[cle] = (rgb, lm, mat)
	# Même dossier que fran_delta.dossier_cache_coreml(), sans importer onnxruntime dans ce processus.
	cache = os.path.join(os.path.expanduser('~'), 'Library', 'Caches', 'MakePuzzle', 'coreml',
		'fran-%s-ort%s' % (F.SHA256_FRAN[:16], importlib.metadata.version('onnxruntime')))
	avant_cache = contenu_dossier(cache) if os.path.isdir(cache) else {}
	avant_tele = contenu_dossier(TELEMETRIE) if os.path.isdir(TELEMETRIE) else {}
	avant_e5 = set(os.listdir(os.path.join(E5RT, os.listdir(E5RT)[0]))) if os.path.isdir(E5RT) and os.listdir(E5RT) else set()
	avant_pyc = contenu_dossier(PYCACHE) if os.path.isdir(PYCACHE) else {}
	with tempfile.TemporaryDirectory() as cwd, tempfile.TemporaryDirectory() as tmp:
		jeton = secrets.token_hex(16)
		port = port_libre()
		t0 = time.perf_counter()
		proc = lancer(port, jeton, cwd, tmp)
		res['ecoute'] = None
		r = asyncio.run(scenario(port, jeton, proc, portraits))
		res.update(r)
		try:
			code = proc.wait(timeout=10)
		except subprocess.TimeoutExpired:
			proc.kill()
			code = 'tué'
		res['arret_shutdown'] = {'code': code, 's': round(time.perf_counter() - t0, 2)}
		res['fichiers_ecrits_cwd_tmp'] = sorted(contenu_dossier(cwd)) + sorted(contenu_dossier(tmp))
		if not a.rapide:
			port = port_libre()
			proc = lancer(port, jeton, cwd, tmp)
			asyncio.run(connecter(port))
			res['ecoute'] = ecoute(proc.pid)
			t1 = time.perf_counter()
			proc.terminate()
			res['arret_sigterm'] = {'code': proc.wait(timeout=10), 's': round(time.perf_counter() - t1, 2)}
			port = port_libre()
			code_parent = (
				'import os,subprocess,sys,time\n'
				'cmd=sys.argv[1:]+["--parent-pid",str(os.getpid())]\n'
				'p=subprocess.Popen(cmd,env=dict(os.environ,FRAN_JETON=%r),stdin=subprocess.DEVNULL,'
				'stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n'
				'print(p.pid,flush=True)\ntime.sleep(4)\n') % jeton
			cmd = commande(port)[:-2]
			parent = subprocess.Popen([sys.executable, '-I', '-c', code_parent] + cmd, stdout=subprocess.PIPE, text=True, cwd=cwd)
			pid_worker = int(parent.stdout.readline())
			parent.wait()
			t2 = time.perf_counter()
			vivant = True
			while time.perf_counter() - t2 < 8:
				try:
					os.kill(pid_worker, 0)
				except ProcessLookupError:
					vivant = False
					break
				time.sleep(0.05)
			res['arret_parent_disparu'] = {'arrete': not vivant, 's_apres_parent': round(time.perf_counter() - t2, 2)}
		res['fichiers_ecrits_total_cwd_tmp'] = sorted(contenu_dossier(cwd)) + sorted(contenu_dossier(tmp))
	apres_cache = contenu_dossier(cache) if os.path.isdir(cache) else {}
	apres_tele = contenu_dossier(TELEMETRIE) if os.path.isdir(TELEMETRIE) else {}
	apres_e5 = set(os.listdir(os.path.join(E5RT, os.listdir(E5RT)[0]))) if os.path.isdir(E5RT) and os.listdir(E5RT) else set()
	res['cache_coreml'] = {'dossier': cache.replace(os.path.expanduser('~'), '~'), 'fichiers_avant': len(avant_cache),
		'fichiers_apres': len(apres_cache), 'nouveaux': len(set(apres_cache) - set(avant_cache)),
		'mode_dossier': oct(os.stat(cache).st_mode & 0o777) if os.path.isdir(cache) else None}
	res['telemetrie_onnxruntime'] = {'inchangee': avant_tele == apres_tele, 'fichiers': len(apres_tele)}
	res['e5rt_nouvelles_entrees'] = len(apres_e5 - avant_e5)
	apres_pyc = contenu_dossier(PYCACHE) if os.path.isdir(PYCACHE) else {}
	res['bytecode_worker_nouveau'] = sorted(set(apres_pyc) - set(avant_pyc)) + sorted(
		k for k in set(apres_pyc) & set(avant_pyc) if apres_pyc[k] != avant_pyc[k])
	txt = json.dumps(res, ensure_ascii=False, indent=1, default=str)
	if a.sortie:
		with open(a.sortie, 'w', encoding='utf-8') as f:
			f.write(txt)
	print(txt)


if __name__ == '__main__':
	main()
