"""Test unitaire du worker, hors de TouchDesigner, sur les trois portraits publics autorisés.

Lancement (venv du worker) :
    worker/.venv/bin/python -I worker/test_worker.py [--crops DOSSIER] [--sortie fichier.json]

Vérifie : refus d'un mauvais jeton, écoute sur 127.0.0.1 seulement, repères comparés aux repères
figés de data/landmarks.json (écart en pixels à 768), temps de calcul, arrêt par « shutdown »,
arrêt quand le parent disparaît, aucun fichier écrit (dossier courant et TMPDIR vides).
J8 : le worker cherche 2 visages (--visages 2, défaut) ; une image « deux visages » (p03 et p05 réduits
de moitié, côte à côte sur blanc, comme la source TEST de TouchDesigner) doit donner n = 2, et le
visage principal envoyé doit être le plus grand.
N'écrit que des mesures (écarts, durées), jamais de repère ni d'image. Clés autorisées seulement.
"""
import argparse
import asyncio
import json
import os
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
AUTORISEES = ('open-laugh', 'brow-frown', 'closed-eyes')
MODELE = os.path.join(RACINE, 'models', 'face_landmarker.task')
SHA = json.load(open(os.path.join(ICI, 'modeles.json'), encoding='utf-8'))['face_landmarker']['sha256']
ENTETE_IMAGE = struct.Struct('<4sIId')
ENTETE_RESULTAT = struct.Struct('<4sIIIfdd')


def port_libre():
	s = socket.socket()
	s.bind(('127.0.0.1', 0))
	p = s.getsockname()[1]
	s.close()
	return p


def lancer(port, jeton, cwd, tmp, parent_pid=0):
	env = dict(os.environ, MP_JETON=jeton, TMPDIR=tmp)
	cmd = [os.path.join(ICI, '.venv', 'bin', 'python'), '-I', os.path.join(ICI, 'worker.py'),
		'--port', str(port), '--modele', MODELE, '--sha256', SHA, '--parent-pid', str(parent_pid)]
	return subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
		stderr=subprocess.PIPE)


async def connecter(port, essais=100):
	from websockets.asyncio.client import connect
	for _ in range(essais):
		try:
			return await connect('ws://127.0.0.1:%d' % port, max_size=8 << 20, compression=None)
		except OSError:
			await asyncio.sleep(0.05)
	raise RuntimeError('worker injoignable')


def image_sur_blanc(chemin):
	im = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
	if im.ndim == 3 and im.shape[2] == 4:
		a = im[:, :, 3:4].astype(np.float32) / 255.0
		im = np.clip(np.rint(im[:, :, :3] * a + 255.0 * (1 - a)), 0, 255).astype(np.uint8)
	return im


def deux_visages(cote_gauche=384, cote_droite=384):
	"""p03 (à gauche, côté cote_gauche px) et p05 (à droite, cote_droite px) sur blanc 768, centrés en
	hauteur, sans chevauchement (cote_gauche + cote_droite ≤ 768)."""
	can = np.full((768, 768, 3), 255, np.uint8)
	for cle, c, x1 in (('open-laugh', cote_gauche, 0), ('closed-eyes', cote_droite, 768 - cote_droite)):
		im = cv2.resize(image_sur_blanc(os.path.join(RACINE, 'data', 'prepared-%s.png' % cle)), (c, c), interpolation=cv2.INTER_AREA)
		y0 = (768 - c) // 2
		can[y0:y0 + c, x1:x1 + c] = im
	return can


async def envoyer(ws, img_bgr, ident, t_ms, qualite=90, avec_n=False):
	ok, jpeg = cv2.imencode('.jpg', img_bgr, [cv2.IMWRITE_JPEG_QUALITY, qualite])
	t0 = time.perf_counter()
	await ws.send(ENTETE_IMAGE.pack(b'MPF1', ident, 1, t_ms) + jpeg.tobytes())
	while True:
		m = await ws.recv()
		if isinstance(m, bytes):
			_, rid, gen, n, ms, t_echo, ms_att = ENTETE_RESULTAT.unpack_from(m)
			if rid == ident:
				break
	rt = (time.perf_counter() - t0) * 1000.0
	d = np.frombuffer(m, '<f4', offset=ENTETE_RESULTAT.size) if n else None
	if avec_n:
		return d, ms, rt, len(jpeg), n
	return d, ms, rt, len(jpeg)


def ecarts(lm_norm, ref_px):
	p = lm_norm[:478 * 3].reshape(478, 3)[:, :2] * 768.0
	e = np.linalg.norm(p - ref_px[:, :2], axis=1)
	return {'moyenne': round(float(e.mean()), 3), 'p95': round(float(np.percentile(e, 95)), 3),
		'max': round(float(e.max()), 3)}


async def scenario(port, jeton, crops):
	res = {}
	# 1. Mauvais jeton : refus et fermeture.
	ws = await connecter(port)
	await ws.send(json.dumps({'type': 'hello', 'token': 'x' * 32, 'gen': 1}))
	try:
		rep = json.loads(await ws.recv())
		await ws.recv()
		ferme = False
	except Exception:
		ferme = True
	res['mauvais_jeton'] = {'reponse': rep.get('code'), 'connexion_fermee': ferme}
	# 2. Bon jeton.
	ws = await connecter(port)
	t0 = time.perf_counter()
	await ws.send(json.dumps({'type': 'hello', 'token': jeton, 'gen': 1}))
	ready = json.loads(await ws.recv())
	res['ready'] = {'type': ready['type'], 'ms_hello': round((time.perf_counter() - t0) * 1000, 1),
		'ms_chargement': ready['ms_chargement'], 'nb_blendshapes': len(ready['blendshapes']),
		'sha_ok': ready['modele_sha256'] == SHA}
	ref = json.load(open(os.path.join(RACINE, 'data', 'landmarks.json'), encoding='utf-8'))['portraits']
	ident, t_ms = 0, 0.0
	mesures = {}
	for cle in AUTORISEES:
		ref_px = np.asarray(ref[cle]['landmarks'], np.float64)
		sources = {'prepare': os.path.join(RACINE, 'data', 'prepared-%s.png' % cle)}
		if crops and os.path.isfile(os.path.join(crops, 'crop-%s.png' % cle)):
			sources['recadrage'] = os.path.join(crops, 'crop-%s.png' % cle)
		for nom_src, chemin in sources.items():
			img768 = image_sur_blanc(chemin)
			for cote in (768, 512, 384, 256):
				img = img768 if cote == 768 else cv2.resize(img768, (cote, cote), interpolation=cv2.INTER_AREA)
				await ws.send(json.dumps({'type': 'reset', 'id': ident}))
				while json.loads(await ws.recv()).get('type') != 'reset_ok':
					pass
				suite = []
				for k in range(6):   # 1re image = détection ; suivantes = suivi VIDEO
					ident += 1
					t_ms += 33.3
					d, ms, rt, taille = await envoyer(ws, img, ident, t_ms)
					suite.append((d, ms, rt, taille))
				if suite[0][0] is None:
					mesures['%s/%s/%d' % (cle, nom_src, cote)] = {'visage': False}
					continue
				mesures['%s/%s/%d' % (cle, nom_src, cote)] = {
					'visage': True,
					'ecart_px768_detection': ecarts(suite[0][0], ref_px),
					'ecart_px768_suivi_6e': ecarts(suite[-1][0], ref_px) if suite[-1][0] is not None else None,
					'ms_calcul_suivi': round(float(np.median([s[1] for s in suite[1:]])), 2),
					'ms_aller_retour_suivi': round(float(np.median([s[2] for s in suite[1:]])), 2),
					'ms_calcul_detection': round(suite[0][1], 2),
					'octets_jpeg': suite[0][3]}
	res['mesures'] = mesures
	res['ready']['visages_max'] = ready.get('visages_max')
	# 2 bis (J8). Plusieurs visages : n = 2 ; le visage principal envoyé est le plus grand.
	deux = {}
	for nom, img768 in (('egaux', deux_visages(384, 384)), ('p05_plus_grand', deux_visages(280, 480))):
		await ws.send(json.dumps({'type': 'reset', 'id': ident}))
		while json.loads(await ws.recv()).get('type') != 'reset_ok':
			pass
		img = cv2.resize(img768, (384, 384), interpolation=cv2.INTER_AREA)
		ns, centres, durees = [], [], []
		for k in range(6):
			ident += 1
			t_ms += 33.3
			d, ms, rt, taille, n = await envoyer(ws, img, ident, t_ms, avec_n=True)
			ns.append(n)
			durees.append(ms)
			if d is not None:
				centres.append(round(float(d[:478 * 3].reshape(478, 3)[:, 0].mean()), 3))   # fraction de largeur
		deux[nom] = {'n': ns, 'centre_x_visage_principal': centres[-1] if centres else None,
			'ms_calcul_p50': round(float(np.median(durees[1:])), 2)}
	res['deux_visages'] = deux
	# 3. Santé.
	await ws.send(json.dumps({'type': 'ping', 'id': 7}))
	while True:
		m = json.loads(await ws.recv())
		if m.get('type') == 'pong':
			break
	res['sante'] = m['sante']
	# 4. Arrêt propre.
	await ws.send(json.dumps({'type': 'shutdown'}))
	res['bye'] = json.loads(await ws.recv()).get('type')
	return res


def ecoute(pid):
	out = subprocess.run(['/usr/sbin/lsof', '-nP', '-a', '-p', str(pid), '-iTCP', '-sTCP:LISTEN'],
		capture_output=True, text=True).stdout
	return [l.split()[8] for l in out.splitlines()[1:]]


def main():
	ap = argparse.ArgumentParser()
	ap.add_argument('--crops', default='', help='dossier des recadrages 768 crop-<clé>.png (clés autorisées)')
	ap.add_argument('--sortie', default='')
	a = ap.parse_args()
	res = {}
	with tempfile.TemporaryDirectory() as cwd, tempfile.TemporaryDirectory() as tmp:
		jeton = secrets.token_hex(16)
		port = port_libre()
		t0 = time.perf_counter()
		proc = lancer(port, jeton, cwd, tmp)
		r = asyncio.run(scenario(port, jeton, a.crops))
		res.update(r)
		try:
			code = proc.wait(timeout=5)
		except subprocess.TimeoutExpired:
			proc.kill()
			code = 'tué'
		res['arret_shutdown'] = {'code': code, 's': round(time.perf_counter() - t0, 2)}
		res['fichiers_ecrits'] = sorted(os.listdir(cwd)) + sorted(os.listdir(tmp))

		# Écoute : 127.0.0.1 seulement.
		port = port_libre()
		proc = lancer(port, jeton, cwd, tmp)
		asyncio.run(connecter(port))
		res['ecoute'] = ecoute(proc.pid)
		# Arrêt par SIGTERM.
		t1 = time.perf_counter()
		proc.terminate()
		res['arret_sigterm'] = {'code': proc.wait(timeout=5), 's': round(time.perf_counter() - t1, 2)}

		# Parent qui disparaît : un parent intermédiaire lance le worker puis meurt.
		port = port_libre()
		code_parent = (
			'import os,subprocess,sys,time\n'
			'cmd=sys.argv[1:]+["--parent-pid",str(os.getpid())]\n'
			'p=subprocess.Popen(cmd,env=dict(os.environ,MP_JETON=%r),stdin=subprocess.DEVNULL,'
			'stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n'
			'print(p.pid,flush=True)\ntime.sleep(3)\n') % jeton
		parent = subprocess.Popen([sys.executable, '-I', '-c', code_parent,
			os.path.join(ICI, '.venv', 'bin', 'python'), '-I', os.path.join(ICI, 'worker.py'), '--port', str(port),
			'--modele', MODELE, '--sha256', SHA], stdout=subprocess.PIPE, text=True, cwd=cwd)
		pid_worker = int(parent.stdout.readline())
		parent.wait()
		t2 = time.perf_counter()
		vivant = True
		while time.perf_counter() - t2 < 5:
			try:
				os.kill(pid_worker, 0)
			except ProcessLookupError:
				vivant = False
				break
			time.sleep(0.05)
		res['arret_parent_disparu'] = {'arrete': not vivant, 's_apres_parent': round(time.perf_counter() - t2, 2)}
		res['fichiers_ecrits_total'] = sorted(os.listdir(cwd)) + sorted(os.listdir(tmp))
	txt = json.dumps(res, ensure_ascii=False, indent=1)
	if a.sortie:
		with open(a.sortie, 'w', encoding='utf-8') as f:
			f.write(txt)
	print(txt)


if __name__ == '__main__':
	main()
