# -- Prélude : TouchDesigner lance ce worker avec close_fds=False (posix_spawn, ~0,5 ms au lieu
# -- d'un fork de tout TouchDesigner). On ferme d'abord tout descripteur hérité au-dessus de 2
# -- (ports d'écoute du MCP, WebSocket du proxy...). Rien ne doit précéder ce bloc.
import os
if os.name != 'nt':
	for _fd in [int(f) for f in os.listdir('/dev/fd')]:
		if _fd > 2:
			try:
				os.close(_fd)
			except OSError:
				pass

"""worker.py : repères MediaPipe en direct pour « Make puzzle of who you are » (TouchDesigner).

Processus Python séparé (spec §5.6). Serveur WebSocket sur 127.0.0.1 uniquement, port donné par
TouchDesigner, jeton tiré au lancement (variable d'environnement MP_JETON). Protocole : PROTOCOLE.md.

- MediaPipe FaceLandmarker, modèle officiel face_landmarker.task (float16/1), mode VIDEO
  (horodatages strictement croissants). Il cherche jusqu'à --visages visages (2 par défaut, spec
  §4.4 : plusieurs visages sont repérés pour être refusés) ; le nombre trouvé est renvoyé, avec les
  données du seul visage principal (le plus grand : largeur 234–454). TouchDesigner suspend la
  retouche quand il y en a plusieurs.
- Pour chaque image reçue : nombre de visages, puis 478 repères normalisés, 52 blendshapes,
  matrice 4 × 4 du visage principal, numéro d'image, durée de traitement. « La plus récente
  gagne » : une image arrivée pendant un calcul remplace celle qui attendait (comptée
  « abandonnée »), jamais de file qui grossit.
- Rien n'est écrit sur le disque : ni image, ni repère, ni journal. Les messages d'erreur ne
  contiennent que des codes, des durées et des tailles.
- Arrêt propre : message « shutdown », SIGTERM/SIGINT, ou disparition du processus parent
  (TouchDesigner fermé ou planté : surveillance de getppid() toutes les 0,5 s).
"""
import argparse
import asyncio
import concurrent.futures
import hashlib
import json
import signal
import struct
import sys
import time

VERSION = 'worker-reperes 1.1'
MAGIC_IMAGE = b'MPF1'
MAGIC_RESULTAT = b'MPR1'
ENTETE_IMAGE = struct.Struct('<4sIId')        # magic, id, gen, t_ms (horloge de l'émetteur)
ENTETE_RESULTAT = struct.Struct('<4sIIIfdd')  # magic, id, gen, nb_visages, ms_calcul, t_ms écho, ms_attente
N_REPERES, N_BLEND = 478, 52
TAILLE_MAX = 4 * 1024 * 1024                  # 4 Mo par message (une image 768 JPEG fait < 300 ko)


def journal(*args):
	"""Journal minimal sur stderr (TouchDesigner le jette) : jamais d'image ni de repère."""
	print('[worker]', *args, file=sys.stderr, flush=True)


def sha256(chemin):
	h = hashlib.sha256()
	with open(chemin, 'rb') as f:
		for bloc in iter(lambda: f.read(1 << 20), b''):
			h.update(bloc)
	return h.hexdigest()


def largeur_visage(pts):
	"""Largeur 234–454 d'un visage (coordonnées normalisées d'une image carrée)."""
	a, b = pts[234], pts[454]
	return ((b.x - a.x) ** 2 + (b.y - a.y) ** 2) ** 0.5


class Detecteur:
	"""FaceLandmarker en mode VIDEO ; recréé à chaque nouvelle session (hello / reset)."""

	def __init__(self, modele, nb_visages=2, confiance=0.5):
		self.modele, self.nb_visages, self.confiance = modele, nb_visages, confiance
		self._lm = None
		self._dernier_ts = -1
		self.noms = []

	def ouvrir(self):
		import mediapipe as mp  # import tardif : le démarrage du serveur n'attend pas mediapipe
		from mediapipe.tasks import python as mpt
		from mediapipe.tasks.python import vision
		self._mp = mp
		self.fermer()
		opts = vision.FaceLandmarkerOptions(
			base_options=mpt.BaseOptions(model_asset_path=self.modele),
			running_mode=vision.RunningMode.VIDEO, num_faces=self.nb_visages,
			min_face_detection_confidence=self.confiance, min_face_presence_confidence=self.confiance,
			min_tracking_confidence=self.confiance,
			output_face_blendshapes=True, output_facial_transformation_matrixes=True)
		self._lm = vision.FaceLandmarker.create_from_options(opts)
		self._dernier_ts = -1

	def fermer(self):
		if self._lm is not None:
			self._lm.close()
			self._lm = None

	def analyser(self, jpeg, t_ms):
		"""Décode le JPEG et renvoie (nb_visages, tableau float32 [1434 + 52 + 16] du visage principal
		ou None). Visage principal : le plus grand (le plus proche de la caméra)."""
		import cv2
		import numpy as np
		img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
		if img is None:
			raise ValueError('image illisible')
		rgb = np.ascontiguousarray(img[:, :, ::-1])
		# Mode VIDEO : horodatages strictement croissants, en millisecondes entières.
		ts = max(self._dernier_ts + 1, int(t_ms))
		self._dernier_ts = ts
		res = self._lm.detect_for_video(self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb), ts)
		if not res.face_landmarks:
			return 0, None
		k = max(range(len(res.face_landmarks)), key=lambda i: largeur_visage(res.face_landmarks[i]))
		pts = res.face_landmarks[k]
		out = np.zeros(N_REPERES * 3 + N_BLEND + 16, np.float32)
		lm = np.array([(q.x, q.y, q.z) for q in pts], np.float32)
		out[:lm.size] = lm.ravel()[:N_REPERES * 3]
		if res.face_blendshapes and len(res.face_blendshapes) > k:
			bs = res.face_blendshapes[k]
			if not self.noms:
				self.noms = [c.category_name for c in bs]
			out[N_REPERES * 3:N_REPERES * 3 + len(bs)] = [c.score for c in bs]
		if res.facial_transformation_matrixes and len(res.facial_transformation_matrixes) > k:
			out[N_REPERES * 3 + N_BLEND:] = np.asarray(res.facial_transformation_matrixes[k], np.float32).ravel()[:16]
		return len(res.face_landmarks), out


class Worker:

	def __init__(self, args, jeton):
		self.args, self.jeton = args, jeton
		self.detecteur = Detecteur(args.modele, args.visages, args.confiance)
		self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix='inference')
		self.arret = None  # asyncio.Event, créé dans la boucle
		self.stats = {'recues': 0, 'traitees': 0, 'abandonnees': 0, 'sans_visage': 0, 'erreurs': 0,
			'connexions': 0, 'refus': 0}
		self.durees = []   # ms de calcul des 300 dernières images
		self.debut = time.monotonic()

	# -- statistiques sans donnée de visage ------------------------------------------------
	def sante(self):
		d = sorted(self.durees)
		q = (lambda p: round(d[min(len(d) - 1, int(p * len(d)))], 2)) if d else (lambda p: None)
		return dict(self.stats, ms_p50=q(0.5), ms_p95=q(0.95), pid=os.getpid(),
			uptime_s=round(time.monotonic() - self.debut, 1), version=VERSION)

	# -- une connexion (TouchDesigner) -----------------------------------------------------
	async def connexion(self, ws):
		self.stats['connexions'] += 1
		authentifie, gen = False, 0
		attente = {'image': None}
		signal_image = asyncio.Event()
		boucle = asyncio.get_running_loop()

		async def traiter():
			while True:
				await signal_image.wait()
				signal_image.clear()
				item = attente['image']
				attente['image'] = None
				if item is None:
					continue
				ident, g, t_ms, jpeg, t_recu = item
				t0 = time.perf_counter()
				try:
					n, donnees = await boucle.run_in_executor(self.pool, self.detecteur.analyser, jpeg, t_ms)
				except Exception as e:  # erreur visible côté TouchDesigner, sans donnée
					self.stats['erreurs'] += 1
					await ws.send(json.dumps({'type': 'error', 'id': ident, 'gen': g, 'code': 'analyse',
						'message_fr': 'Analyse impossible : %s' % type(e).__name__}))
					continue
				ms = (time.perf_counter() - t0) * 1000.0
				ms_attente = (t0 - t_recu) * 1000.0
				self.durees = (self.durees + [ms])[-300:]
				self.stats['traitees'] += 1
				if not n:
					self.stats['sans_visage'] += 1
				entete = ENTETE_RESULTAT.pack(MAGIC_RESULTAT, ident, g, n, ms, t_ms, ms_attente)
				await ws.send(entete + (donnees.tobytes() if n else b''))

		tache = None
		try:
			async for message in ws:
				if isinstance(message, (bytes, bytearray)):
					if not authentifie:
						self.stats['refus'] += 1
						await ws.close(4001, 'jeton requis')
						return
					if len(message) < ENTETE_IMAGE.size or message[:4] != MAGIC_IMAGE:
						self.stats['erreurs'] += 1
						continue
					_, ident, g, t_ms = ENTETE_IMAGE.unpack_from(message)
					self.stats['recues'] += 1
					if attente['image'] is not None:
						self.stats['abandonnees'] += 1
					attente['image'] = (ident, g, t_ms, bytes(message[ENTETE_IMAGE.size:]), time.perf_counter())
					signal_image.set()
					continue
				try:
					msg = json.loads(message)
				except ValueError:
					continue
				genre = msg.get('type')
				if genre == 'hello':
					if msg.get('token') != self.jeton:
						self.stats['refus'] += 1
						await ws.send(json.dumps({'type': 'error', 'code': 'jeton', 'message_fr': 'Jeton refusé.'}))
						await ws.close(4001, 'jeton refusé')
						return
					authentifie, gen = True, int(msg.get('gen', 0))
					t0 = time.perf_counter()
					await boucle.run_in_executor(self.pool, self.detecteur.ouvrir)
					if tache is None:
						tache = asyncio.ensure_future(traiter())
					await ws.send(json.dumps({'type': 'ready', 'gen': gen, 'version': VERSION,
						'modele_sha256': self.args.sha256, 'ms_chargement': round((time.perf_counter() - t0) * 1000.0, 1),
						'blendshapes': self._noms_blendshapes(), 'pid': os.getpid(), 'visages_max': self.args.visages}))
				elif not authentifie:
					await ws.close(4001, 'jeton requis')
					return
				elif genre == 'ping':
					await ws.send(json.dumps({'type': 'pong', 'id': msg.get('id'), 'gen': gen, 'sante': self.sante()}))
				elif genre == 'reset':
					attente['image'] = None
					await boucle.run_in_executor(self.pool, self.detecteur.ouvrir)
					await ws.send(json.dumps({'type': 'reset_ok', 'id': msg.get('id'), 'gen': gen}))
				elif genre == 'shutdown':
					await ws.send(json.dumps({'type': 'bye', 'gen': gen}))
					self.arret.set()
					return
		finally:
			if tache is not None:
				tache.cancel()

	def _noms_blendshapes(self):
		# Noms officiels, dans l'ordre de sortie de MediaPipe (index 0 = « _neutral »).
		if self.detecteur.noms:
			return self.detecteur.noms
		return BLENDSHAPES

	async def surveiller_parent(self):
		parent = self.args.parent_pid
		while not self.arret.is_set():
			if parent and os.getppid() != parent:
				journal('parent disparu : arrêt')
				self.arret.set()
				return
			await asyncio.sleep(0.5)

	async def principal(self):
		from websockets.asyncio.server import serve
		self.arret = asyncio.Event()
		boucle = asyncio.get_running_loop()
		for sig in (signal.SIGTERM, signal.SIGINT):
			boucle.add_signal_handler(sig, self.arret.set)
		# close_timeout court : un client muet (TouchDesigner figé) ne retarde pas l'arrêt.
		serveur = await serve(self.connexion, '127.0.0.1', self.args.port, max_size=TAILLE_MAX,
			compression=None, ping_interval=None, close_timeout=1)
		journal('écoute 127.0.0.1:%d' % self.args.port)
		veille = asyncio.ensure_future(self.surveiller_parent())
		await self.arret.wait()
		veille.cancel()
		serveur.close()
		try:
			await asyncio.wait_for(serveur.wait_closed(), 2.0)
		except asyncio.TimeoutError:
			journal('fermeture forcée des connexions')
		self.detecteur.fermer()
		self.pool.shutdown(wait=False, cancel_futures=True)
		journal('arrêt propre')


# Ordre de sortie du modèle face_blendshapes (52), pour le message « ready » avant la 1re image.
BLENDSHAPES = ['_neutral', 'browDownLeft', 'browDownRight', 'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight',
	'cheekPuff', 'cheekSquintLeft', 'cheekSquintRight', 'eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft',
	'eyeLookDownRight', 'eyeLookInLeft', 'eyeLookInRight', 'eyeLookOutLeft', 'eyeLookOutRight', 'eyeLookUpLeft',
	'eyeLookUpRight', 'eyeSquintLeft', 'eyeSquintRight', 'eyeWideLeft', 'eyeWideRight', 'jawForward', 'jawLeft',
	'jawOpen', 'jawRight', 'mouthClose', 'mouthDimpleLeft', 'mouthDimpleRight', 'mouthFrownLeft', 'mouthFrownRight',
	'mouthFunnel', 'mouthLeft', 'mouthLowerDownLeft', 'mouthLowerDownRight', 'mouthPressLeft', 'mouthPressRight',
	'mouthPucker', 'mouthRight', 'mouthRollLower', 'mouthRollUpper', 'mouthShrugLower', 'mouthShrugUpper',
	'mouthSmileLeft', 'mouthSmileRight', 'mouthStretchLeft', 'mouthStretchRight', 'mouthUpperUpLeft',
	'mouthUpperUpRight', 'noseSneerLeft', 'noseSneerRight']


def main():
	p = argparse.ArgumentParser(description='Worker de repères MediaPipe (local, 127.0.0.1).')
	p.add_argument('--port', type=int, required=True)
	p.add_argument('--modele', required=True, help='chemin de face_landmarker.task')
	p.add_argument('--sha256', required=True, help='empreinte attendue du modèle')
	p.add_argument('--parent-pid', type=int, default=0, help='arrêt si ce processus parent disparaît')
	p.add_argument('--confiance', type=float, default=0.5)
	p.add_argument('--visages', type=int, default=2, help='nombre maximal de visages cherchés (num_faces, 1 à 4)')
	args = p.parse_args()
	args.visages = min(max(int(args.visages), 1), 4)
	jeton = os.environ.get('MP_JETON', '')
	if len(jeton) < 16:
		journal('jeton absent')
		return 2
	if not os.path.isfile(args.modele) or sha256(args.modele) != args.sha256:
		journal('modèle absent ou empreinte différente')
		return 3
	asyncio.run(Worker(args, jeton).principal())
	return 0


if __name__ == '__main__':
	sys.exit(main())
