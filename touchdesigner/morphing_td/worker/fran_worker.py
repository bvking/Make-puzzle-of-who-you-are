# -- Prélude : TouchDesigner lance ce worker avec close_fds=False (posix_spawn, ~0,5 ms au lieu
# -- d'un fork de tout TouchDesigner). On ferme d'abord tout descripteur hérité au-dessus de 2
# -- (ports d'écoute du MCP, WebSocket du proxy...). Rien ne doit précéder ce bloc. Seulement quand le
# -- fichier est lancé comme programme (pas quand un test l'importe).
import os
if os.name != 'nt' and __name__ == '__main__':
	for _fd in [int(f) for f in os.listdir('/dev/fd')]:
		if _fd > 2:
			try:
				os.close(_fd)
			except OSError:
				pass
# -- Télémétrie d'onnxruntime coupée AVANT tout import (mesuré le 28/11/2026 : la roue officielle 1.32.0
# -- pour macOS embarque le SDK 1DS de Microsoft, actif par défaut ; il écrit des événements dans
# -- ~/Library/Application Support/Microsoft/DeveloperTools/.onnxruntime et les envoie en HTTPS à
# -- mobile.events.data.microsoft.com). ORT_DISABLE_TELEMETRY=1 empêche l'émetteur, les événements et
# -- l'identifiant d'appareil pour toute la vie du processus (onnxruntime/Privacy.md). TouchDesigner le
# -- passe aussi dans l'environnement : double barrière.
os.environ['ORT_DISABLE_TELEMETRY'] = '1'

"""fran_worker.py : rajeunissement avancé FRAN différentiel (option du mode 2), processus séparé.

Lancé À LA DEMANDE par TouchDesigner (mode2_embellir/fran, extension FranExt) quand l'option
« Rajeunissement avancé (ordinateur) » est activée et acquittée ; arrêté quand elle est coupée, au retrait
du consentement, à la fermeture du projet, ou si TouchDesigner disparaît. Spec §4.13 point 3, §5.6,
§6.1–6.2, annexes C, E.1 et E.3. Protocole : PROTOCOLE.md (section « Worker FRAN »).

Pourquoi un processus séparé (mesures dans docs/qa/J8-fran.md) : les sessions FRAN tiennent 1,6–2,2 Go
avec le défaut (CoreML CPU seul × 3 sessions, prêt en ≈ 7–8 s) et ≈ 2,8 Go sur le GPU, rendus au système à
l'arrêt du processus ; une panne CoreML ou un calcul ne gêne jamais les repères à 30 Hz du worker de
repères ; le numpy des masques ne partage pas son GIL.

- Serveur WebSocket sur 127.0.0.1 uniquement, port donné par TouchDesigner, jeton dans l'environnement
  (FRAN_JETON). Poignée de main SANS jeton sur la connexion (revue J8) : TouchDesigner envoie un défi, le
  worker répond par le sien et la preuve HMAC qu'il connaît le jeton, TouchDesigner répond par sa preuve ;
  un autre programme qui aurait pris le port n'apprend donc pas le jeton et TouchDesigner ne lui envoie
  rien. Une seule connexion authentifiée à la fois (une nouvelle remplace et ferme l'ancienne, dont le calcul
  est annulé) ; authentification exigée en 5 s ; 4 connexions non authentifiées au plus ; en-tête Origin
  refusé (une page web ne peut pas ouvrir de connexion) ; preuves comparées à temps constant.
- Session onnxruntime créée au lancement (fran_delta.MoteurFran) : CoreML (CPUAndGPU, puis ALL, puis
  CPUOnly), contrôle synthétique sans visage, repli CPU ; batch fixé à 1. Libérée à l'arrêt.
- Demande « FRQ1 » (binaire) : image figée RGB 8 bits sans perte (côté 768), ses 478 repères (px), la
  matrice 4 × 4 de MediaPipe, l'âge déclaré, les images clés k demandées. Le worker REFUSE lui-même un
  âge < 21 ou > 100, k ∉ {1, 2}, une cible < 20 ans ou plus de −10 ans, une pose trop tournée (défense en
  profondeur : TouchDesigner refuse avant).
- Réponses : « progress » (texte, sans âge), puis par k un message binaire « FRD1 » (Δ_k masqué, corrigé,
  512² float16), puis « FRM1 » (affine, coordonnées de texture des 478 repères figés, bilans de teint),
  puis « result » (texte : durées et fournisseur seulement). Contrôle (source TEST, drapeau 1) : « FRV1 »
  par k, Δ_k ramené dans l'image figée, pour la parité dans TouchDesigner.
- Annulation (« cancel », « purge ») : avec 1 session, entre deux appels FRAN (≈ 1,1 s chacun sur le GPU) ;
  avec 3 sessions en parallèle (défaut), seulement avant et après les 3 appels (≤ 12 s), puis pendant les
  masques.
- Rien n'est écrit sur le disque, sauf le cache CoreML d'onnxruntime (modèle compilé seulement, hors du
  projet : ~/Library/Caches/MakePuzzle/coreml/fran-<sha16>-ort<version>, chaque niveau créé en 0700 par le
  worker ; ce que CoreML écrit dedans garde ses propres droits, protégé par ces parents 0700) et, géré
  par macOS, le cache e5rt de CoreML (~/Library/Caches/org.python.python/com.apple.e5rt.e5bundlecache,
  ≈ 1 Go, écrit une fois à la première compilation). Aucune image, aucun repère, aucun âge dans un
  journal : seulement des codes, des tailles et des durées.
- Après chaque réponse, toutes les données de la demande sont oubliées (rien en cache entre deux
  demandes ; FRAN(a → a) n'est mis en cache que pendant une demande).
"""
import argparse
import asyncio
import concurrent.futures
import gc
import hashlib
import hmac
import json
import math
import resource
import secrets
import signal
import struct
import sys
import threading
import time

import numpy as np
from websockets.exceptions import ConnectionClosed

# Lancé avec « python -I » (le dossier du script n'est PAS ajouté à sys.path) : on ajoute explicitement
# le dossier worker/ (notre code), jamais le dossier courant. Aucun bytecode écrit à côté du code
# (worker/__pycache__) : ce worker n'écrit rien sur le disque, hors cache CoreML (mesuré le 28/11/2026 :
# sans cette ligne, le premier lancement écrivait fran_delta et memoire_mac .pyc dans worker/).
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fran_delta as F  # noqa: E402
import memoire_mac  # noqa: E402

VERSION = 'worker-fran 1.0'
MAGIC_DEMANDE = b'FRQ1'
MAGIC_DELTA = b'FRD1'
MAGIC_META = b'FRM1'
MAGIC_CONTROLE = b'FRV1'
# magic, id, gen, âge déclaré, masque des k (bit 0 : k = 1, bit 1 : k = 2), côté, nb repères, drapeaux
ENTETE_DEMANDE = struct.Struct('<4sIIfIIII')
# magic, id, gen, k, taille, canaux ; puis taille × taille × canaux float16 petit-boutiste (ligne 0 = haut)
ENTETE_DELTA = struct.Struct('<4sIIIII')
# magic, id, gen, nb repères, nb k ; puis M (6 float64), uv (n × 2 float32, origine en haut à gauche),
# puis par k : k (float32), ΔL* moyen, |ΔL*| moyen, ΔC* moyen (float32) sur la peau
ENTETE_META = struct.Struct('<4sIIII')
DRAPEAU_CONTROLE = 1          # renvoyer aussi Δ_k dans l'image figée (FRV1), source TEST seulement
COTE = 768
N_REPERES = 478
TAILLE_MAX = 3 * 1024 * 1024  # 3 Mo par message reçu (une demande 768² fait 1,78 Mo)
ETAPES = {'identite': 'FRAN 1/3', 'k1': 'FRAN 2/3', 'k2': 'FRAN 3/3', 'terminé': 'masques'}
DELAI_AUTH = 5.0              # s : une connexion qui ne s'est pas authentifiée à temps est fermée (revue J8)
MAX_NON_AUTHENTIFIEES = 4     # connexions non authentifiées simultanées au plus (TouchDesigner n'en ouvre qu'une)


# -- poignée de main (revue J8) : le jeton ne passe jamais sur la connexion ------------------------------------
# TD → worker  {"type":"hello","gen","defi": d_td}
# worker → TD  {"type":"defi","gen","defi": d_w,"preuve": preuve(jeton, "worker", d_td, d_w)}
# TD → worker  {"type":"auth","gen","preuve": preuve(jeton, "td", d_w, d_td)}  → hello_ok (puis ready)
# Même formule que scripts/lib/fran_direct.py (test_fran_direct.py vérifie l'égalité).
def preuve(jeton, role, defi_a, defi_b):
	"""HMAC-SHA-256(jeton, « role|defi_a|defi_b »), hexadécimal."""
	msg = ('%s|%s|%s' % (role, defi_a, defi_b)).encode('utf-8')
	return hmac.new(str(jeton).encode('utf-8'), msg, hashlib.sha256).hexdigest()


def preuve_valide(attendue, recue):
	"""Comparaison à temps constant ; faux si la preuve reçue n'est pas une chaîne."""
	return isinstance(recue, str) and hmac.compare_digest(str(attendue).encode('utf-8'), recue.encode('utf-8'))


def defi_valide(d):
	return isinstance(d, str) and 16 <= len(d) <= 128 and all(c in '0123456789abcdef' for c in d)


def journal(*args):
	"""Journal minimal sur stderr (TouchDesigner le jette) : jamais d'image, de repère ni d'âge."""
	print('[fran]', *args, file=sys.stderr, flush=True)


def sha256(chemin):
	h = hashlib.sha256()
	with open(chemin, 'rb') as f:
		for bloc in iter(lambda: f.read(1 << 20), b''):
			h.update(bloc)
	return h.hexdigest()


class Refus(Exception):
	"""Demande refusée : code court et message en français, sans donnée de la personne."""

	def __init__(self, code, message_fr):
		super().__init__(code)
		self.code, self.message_fr = code, message_fr


def lire_demande(message):
	"""Décode et valide une demande FRQ1. Renvoie (id, gen, âge, ks, drapeaux, image, repères, matrice).
	Lève Refus (format, taille, âge, k, cible) : défense en profondeur, TouchDesigner refuse avant."""
	if len(message) < ENTETE_DEMANDE.size:
		raise Refus('format', 'Demande tronquée.')
	magic, ident, gen, age, masque, cote, n, drapeaux = ENTETE_DEMANDE.unpack_from(message)
	if magic != MAGIC_DEMANDE:
		raise Refus('format', 'Demande inconnue.')
	if cote != COTE or n != N_REPERES:
		raise Refus('taille', 'Image ou repères de taille inattendue.')
	attendu = ENTETE_DEMANDE.size + cote * cote * 3 + n * 3 * 4 + 16 * 4
	if len(message) != attendu:
		raise Refus('taille', 'Demande de longueur inattendue.')
	ks = tuple(k for k in (1, 2) if masque & (1 << (k - 1)))
	if not ks or masque & ~0b11:
		raise Refus('k', 'Seules les images clés A′ (k = 1) et A″ (k = 2) existent : jamais plus de −10 ans.')
	if not math.isfinite(age) or age < F.AGE_DECLARE_MIN:
		raise Refus('age', 'Rajeunissement avancé réservé aux adultes de %d ans ou plus (âge déclaré).' % F.AGE_DECLARE_MIN)
	if age > F.AGE_DECLARE_MAX:
		raise Refus('age', 'Âge déclaré au-delà de %d ans : hors du domaine du modèle.' % F.AGE_DECLARE_MAX)
	try:
		cibles = F.cibles_ages(age, ks)
	except (F.AgeRefuse, ValueError) as e:        # jamais d'exception non rattrapée : TouchDesigner attendrait
		raise Refus('age', 'Âge déclaré hors des limites du rajeunissement avancé.') from e
	if any(b < F.AGE_CIBLE_MIN or age - b > F.PAS_ANS * F.K_MAX + 1e-6 for b in cibles.values()):
		raise Refus('cible', 'Âge cible hors des limites (20 ans au moins, −10 ans au plus).')
	o = ENTETE_DEMANDE.size
	image = np.frombuffer(message, np.uint8, cote * cote * 3, o).reshape(cote, cote, 3)
	o += cote * cote * 3
	reperes = np.frombuffer(message, '<f4', n * 3, o).reshape(n, 3).astype(np.float64)
	o += n * 3 * 4
	matrice = np.frombuffer(message, '<f4', 16, o).astype(np.float64)
	if not (np.isfinite(reperes).all() and np.isfinite(matrice).all()):
		raise Refus('format', 'Repères ou matrice non finis.')
	if np.abs(reperes[:, :2]).max() > 4 * cote:
		raise Refus('format', 'Repères hors de l\'image.')
	return ident, gen, float(age), ks, int(drapeaux), image, reperes, matrice


QOS = {'interactive': 0x21, 'initiee': 0x19, 'defaut': 0x15, 'utilitaire': 0x11, 'arriere-plan': 0x09}


def appliquer_priorite(mode, fil=False):
	"""Priorité du calcul FRAN face à TouchDesigner (GPU partagé, mesuré en J8 : CoreML sur le GPU fait tomber
	TouchDesigner à ≈ 45 i/s pendant les 3 appels). « normale » : rien ; « arriere-plan » : processus entier en
	« Darwin background » (setpriority PRIO_DARWIN_BG : CPU, E/S et, selon macOS, GPU au plus bas) ;
	« utilitaire » : QoS du fil de calcul (pthread_set_qos_class_self_np). Renvoie le mode appliqué."""
	if mode == 'arriere-plan' and not fil and hasattr(os, 'PRIO_DARWIN_PROCESS'):
		os.setpriority(os.PRIO_DARWIN_PROCESS, 0, os.PRIO_DARWIN_BG)
		return mode
	if mode == 'utilitaire' and fil:
		import ctypes
		libc = ctypes.CDLL('/usr/lib/libSystem.B.dylib')
		libc.pthread_set_qos_class_self_np(ctypes.c_uint(QOS['utilitaire']), ctypes.c_int(0))
		return mode
	return 'normale'


def verifier_pose(matrice):
	"""Garde de l'image figée (visage assez de face) depuis la matrice 4 × 4 de MediaPipe."""
	if not np.isfinite(matrice).all() or np.linalg.norm(matrice.reshape(4, 4)[:3, :3]) < 1e-6:
		raise Refus('pose', 'Pose du visage inconnue : regardez la caméra de face, puis recommencez.')
	lacet, tangage, roulis = F.pose_depuis_matrice(matrice)
	if not F.garde_pose_figee(lacet, tangage):
		raise Refus('pose', 'Visage trop tourné : regardez la caméra de face, puis recommencez.')
	return lacet, tangage, roulis


class Worker:

	def __init__(self, args, jeton):
		self.args, self.jeton = args, jeton
		# Priorité du fil « fran » posée dès sa création (avant les sessions) ; les fils « fran-appel » des appels
		# parallèles la reçoivent aussi (initialiser_fil, revue J8).
		self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix='fran',
			initializer=self.initialiser_fil)
		self.arret = None            # asyncio.Event, créé dans la boucle
		self.moteur = None           # fran_delta.MoteurFran
		self.moteurs = []            # sessions (1, ou 3 pour les appels en parallèle)
		self.etat = 'chargement'     # chargement | pret | erreur
		self.info_session = {}
		self.erreur_session = ''
		self.session_prete = None    # asyncio.Event
		self.tache = None            # {'id', 'gen', 'annule': threading.Event}
		self.ws = None               # connexion authentifiée en cours (une seule à la fois)
		self.gen = 0
		self.non_authentifiees = 0   # connexions ouvertes pas encore authentifiées
		self.priorites_fils = {}     # nom du fil → priorité appliquée (santé, tests ; aucun visage)
		self.stats = {'demandes': 0, 'calculs': 0, 'annules': 0, 'refus': 0, 'erreurs': 0, 'connexions': 0,
			'jeton_refuse': 0, 'connexions_refusees': 0, 'auth_absente': 0, 'remplacees': 0}
		self.durees = []             # durées des derniers calculs complets (ms)
		self.debut = time.monotonic()

	def initialiser_fil(self):
		"""Début de chaque fil de calcul (« fran » et « fran-appel ») : priorité demandée (--priorite)."""
		self.priorites_fils[threading.current_thread().name] = appliquer_priorite(self.args.priorite, fil=True)

	# -- session FRAN -------------------------------------------------------------------------------
	def _creer_session(self):
		t0 = time.perf_counter()
		if self.args.cache_coreml:
			cache = self.args.cache_coreml               # dossier donné (tests) : lui seul, en 0700
			os.makedirs(cache, mode=0o700, exist_ok=True)
		else:
			# ~/Library/Caches/MakePuzzle/coreml/fran-<sha16>-ort<version> : chaque niveau créé en 0700.
			cache = F.dossier_cache_coreml()
			for d in (os.path.dirname(os.path.dirname(cache)), os.path.dirname(cache), cache):
				os.makedirs(d, mode=0o700, exist_ok=True)
				os.chmod(d, 0o700)
		with os.scandir(cache) as it:
			compile_neuf = not any(it)
		self.moteur = F.MoteurFran(self.args.modele, self.args.fournisseur, cache, self.args.threads)
		info = self.moteur.info
		self.moteurs = [self.moteur]
		# Sessions supplémentaires (même fournisseur, sans nouveau contrôle) : les 3 appels FRAN d'une image
		# figée tournent alors en parallèle (utile avec CoreML CPUOnly, ≈ 1 cœur par appel ; inutile sur le GPU).
		reel = ('coreml:' + info.fournisseur.split('/')[1].split(' ')[0]) if info.fournisseur.startswith('CoreML/') else 'cpu'
		for _ in range(1, self.args.paralleles):
			self.moteurs.append(F.MoteurFran(self.args.modele, reel, cache, self.args.threads, controle=None))
		self.info_session = {'fournisseur': info.fournisseur, 'fournisseurs_onnx': list(info.fournisseurs_onnx),
			'ms_session': round((time.perf_counter() - t0) * 1000.0, 1), 'ms_creation': round(info.ms_creation, 1),
			'compilation': compile_neuf, 'essais_refuses': [e[0] for e in info.essais], 'paralleles': len(self.moteurs),
			'version_ort': __import__('onnxruntime').__version__}
		return self.info_session

	async def charger(self):
		boucle = asyncio.get_running_loop()
		try:
			await boucle.run_in_executor(self.pool, self._creer_session)
			self.etat = 'pret'
		except Exception as e:      # modèle absent, empreinte, aucun fournisseur : message sans donnée
			self.etat = 'erreur'
			self.erreur_session = '%s: %s' % (type(e).__name__, str(e)[:160])
			journal('session impossible :', type(e).__name__)
		self.session_prete.set()
		if self.ws is not None:
			await self._annoncer(self.ws)

	async def _annoncer(self, ws):
		if self.etat == 'pret':
			await ws.send(json.dumps(dict(self.info_session, type='ready', gen=self.gen, version=VERSION,
				modele_sha256=self.args.sha256, pid=os.getpid())))
		elif self.etat == 'erreur':
			await ws.send(json.dumps({'type': 'error', 'gen': self.gen, 'code': 'session',
				'message_fr': 'Rajeunissement avancé indisponible : modèle non chargé (%s).' % self.erreur_session.split(':')[0]}))

	# -- santé (aucune donnée de visage) ------------------------------------------------------------
	def sante(self):
		d = sorted(self.durees)
		mem = memoire_mac.empreinte() or {}
		return dict(self.stats, etat=self.etat, occupe=self.tache is not None, pid=os.getpid(), version=VERSION,
			uptime_s=round(time.monotonic() - self.debut, 1), ms_dernier=round(d[-1], 1) if d else None,
			ms_p50=round(d[len(d) // 2], 1) if d else None, empreinte_mo=mem.get('actuelle'),
			empreinte_max_mo=mem.get('max'), rss_max_mo=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576.0, 1),
			fournisseur=self.info_session.get('fournisseur'))

	# -- calcul (fil « fran ») ---------------------------------------------------------------------------
	def _calculer(self, demande, envoyer_progress, annule):
		ident, gen, age, ks, drapeaux, image, reperes, matrice = demande
		t0 = time.perf_counter()
		pose = verifier_pose(matrice)

		def progression(fraction, etape):
			envoyer_progress(0.05 + 0.85 * float(fraction), ETAPES.get(etape, 'FRAN'))

		envoyer_progress(0.0, 'segmentation')
		r = F.calculer_image_figee(self.moteur, np.ascontiguousarray(image), reperes, age, ks,
			segmenteur=self.args.segmenteur, taille_stockage=self.args.stockage, progression=progression,
			annule=annule, deltas_image=bool(drapeaux & DRAPEAU_CONTROLE),
			sessions_paralleles=self.moteurs if len(self.moteurs) > 1 else None,
			initialiser_fil=self.initialiser_fil)
		envoyer_progress(0.95, 'envoi')
		r.ms['total'] = (time.perf_counter() - t0) * 1000.0
		return r, pose

	async def traiter(self, ws, message):
		boucle = asyncio.get_running_loop()
		self.stats['demandes'] += 1
		try:
			demande = lire_demande(message)
		except Exception as e:      # Refus, ou toute autre erreur de lecture : TouchDesigner reçoit toujours une réponse
			self.stats['refus'] += 1
			ident, gen = (struct.unpack_from('<II', message, 4) if len(message) >= 12 else (0, 0))
			code, texte = (e.code, e.message_fr) if isinstance(e, Refus) else ('format', 'Demande illisible.')
			await ws.send(json.dumps({'type': 'error', 'id': ident, 'gen': gen, 'code': code, 'message_fr': texte}))
			return
		ident, gen = demande[0], demande[1]
		if self.tache is not None:
			self.stats['refus'] += 1
			await ws.send(json.dumps({'type': 'error', 'id': ident, 'gen': gen, 'code': 'occupe',
				'message_fr': 'Un calcul est déjà en cours.'}))
			return
		if self.etat != 'pret':
			await self.session_prete.wait()
			if self.etat != 'pret':
				await ws.send(json.dumps({'type': 'error', 'id': ident, 'gen': gen, 'code': 'session',
					'message_fr': 'Rajeunissement avancé indisponible : modèle non chargé.'}))
				return
		annule = threading.Event()
		self.tache = {'id': ident, 'gen': gen, 'annule': annule}

		def envoyer_progress(fraction, etape):
			msg = json.dumps({'type': 'progress', 'id': ident, 'gen': gen, 'fraction': round(fraction, 3), 'etape': etape})
			boucle.call_soon_threadsafe(lambda: asyncio.ensure_future(ws.send(msg)))

		r = None
		try:
			r, pose = await boucle.run_in_executor(self.pool, self._calculer, demande, envoyer_progress, annule.is_set)
			del demande
			for k in sorted(r.textures):
				t = np.ascontiguousarray(r.textures[k], '<f2')
				await ws.send(ENTETE_DELTA.pack(MAGIC_DELTA, ident, gen, k, t.shape[0], t.shape[2]) + t.tobytes())
			meta = [np.asarray(r.M, '<f8').ravel().tobytes(), np.asarray(r.uv, '<f4').tobytes()]
			for k in sorted(r.bilans):
				b = r.bilans[k]
				meta.append(np.array([k, b['dL_moyen'], b['abs_dL_moyen'], b['dC_moyen']], '<f4').tobytes())
			await ws.send(ENTETE_META.pack(MAGIC_META, ident, gen, len(r.uv), len(r.bilans)) + b''.join(meta))
			for k in sorted(r.deltas_image):
				t = np.ascontiguousarray(r.deltas_image[k], '<f2')
				await ws.send(ENTETE_DELTA.pack(MAGIC_CONTROLE, ident, gen, k, t.shape[0], t.shape[2]) + t.tobytes())
			self.stats['calculs'] += 1
			self.durees = (self.durees + [r.ms['total']])[-50:]
			mem = memoire_mac.empreinte() or {}
			await ws.send(json.dumps({'type': 'result', 'id': ident, 'gen': gen, 'ks': sorted(r.textures),
				'ms': {k: round(v, 1) for k, v in r.ms.items()}, 'fournisseur': self.moteur.info.fournisseur,
				'stockage': self.args.stockage, 'part_hors_image': round(r.part_hors_image, 4),
				'pose_ok': True, 'empreinte_max_mo': mem.get('max')}))
		except F.Annule:
			self.stats['annules'] += 1
			await ws.send(json.dumps({'type': 'cancelled', 'id': ident, 'gen': gen}))
		except Refus as e:
			self.stats['refus'] += 1
			await ws.send(json.dumps({'type': 'error', 'id': ident, 'gen': gen, 'code': e.code, 'message_fr': e.message_fr}))
		except F.AgeRefuse:
			self.stats['refus'] += 1
			await ws.send(json.dumps({'type': 'error', 'id': ident, 'gen': gen, 'code': 'age',
				'message_fr': 'Rajeunissement avancé réservé aux adultes de %d ans ou plus.' % F.AGE_DECLARE_MIN}))
		except Exception as e:      # erreur visible côté TouchDesigner, sans donnée
			self.stats['erreurs'] += 1
			journal('calcul impossible :', type(e).__name__)
			await ws.send(json.dumps({'type': 'error', 'id': ident, 'gen': gen, 'code': 'calcul',
				'message_fr': 'Calcul impossible : %s.' % type(e).__name__}))
		finally:
			# Oubli immédiat : image, repères, Δ, recadrage (rien n'est gardé entre deux demandes).
			r = None
			self.tache = None
			gc.collect()

	# -- une connexion (TouchDesigner) ------------------------------------------------------------------
	async def _authentifier(self, ws, etat, msg):
		"""Poignée de main (revue J8). Renvoie False si la connexion doit être fermée."""
		genre = msg.get('type')
		if genre == 'hello' and etat['defi'] is None and defi_valide(msg.get('defi')):
			etat['defi_td'], etat['defi'] = msg['defi'], secrets.token_hex(16)
			try:
				etat['gen'] = int(msg.get('gen', 0))
			except (TypeError, ValueError):
				etat['gen'] = 0
			await ws.send(json.dumps({'type': 'defi', 'gen': etat['gen'], 'defi': etat['defi'],
				'preuve': preuve(self.jeton, 'worker', etat['defi_td'], etat['defi'])}))
			return True
		if genre == 'auth' and etat['defi'] is not None:
			if not preuve_valide(preuve(self.jeton, 'td', etat['defi'], etat['defi_td']), msg.get('preuve')):
				self.stats['jeton_refuse'] += 1
				await ws.send(json.dumps({'type': 'error', 'code': 'jeton', 'message_fr': 'Jeton refusé.'}))
				return False
			etat['auth'] = True
			etat['minuteur'].cancel()
			self.non_authentifiees -= 1
			etat['compte'] = False
			ancienne, self.gen, self.ws = self.ws, etat['gen'], ws
			if ancienne is not None and ancienne is not ws:
				# Une seule connexion authentifiée à la fois : la nouvelle remplace l'ancienne, fermée tout de
				# suite ; un calcul en cours pour elle est annulé (ses réponses n'iraient à personne).
				self.stats['remplacees'] += 1
				if self.tache is not None:
					self.tache['annule'].set()
				asyncio.ensure_future(ancienne.close(4002, 'connexion remplacée'))
			await ws.send(json.dumps({'type': 'hello_ok', 'gen': self.gen, 'version': VERSION, 'etat': self.etat,
				'pid': os.getpid()}))
			if self.etat != 'chargement':
				await self._annoncer(ws)
			return True
		# Tout autre message avant l'authentification (ancien « hello » avec jeton compris) : fermeture.
		self.stats['jeton_refuse'] += 1
		return False

	async def connexion(self, ws):
		self.stats['connexions'] += 1
		if self.non_authentifiees >= MAX_NON_AUTHENTIFIEES:
			self.stats['connexions_refusees'] += 1
			await ws.close(1013, 'trop de connexions')
			return
		self.non_authentifiees += 1
		etat = {'auth': False, 'compte': True, 'defi': None, 'defi_td': None, 'gen': 0}

		def delai_depasse():
			if not etat['auth']:
				self.stats['auth_absente'] += 1
				asyncio.ensure_future(ws.close(4001, 'authentification attendue'))

		etat['minuteur'] = asyncio.get_running_loop().call_later(DELAI_AUTH, delai_depasse)
		calcul = None
		try:
			async for message in ws:
				if etat['auth'] and self.ws is not ws:
					return                           # connexion remplacée par une plus récente : plus rien n'est traité
				if isinstance(message, (bytes, bytearray)):
					if not etat['auth']:
						self.stats['jeton_refuse'] += 1
						await ws.close(4001, 'jeton requis')
						return
					if calcul is not None and not calcul.done():
						ident = struct.unpack_from('<I', message, 4)[0] if len(message) >= 8 else 0
						await ws.send(json.dumps({'type': 'error', 'id': ident, 'code': 'occupe',
							'message_fr': 'Un calcul est déjà en cours.'}))
						continue
					calcul = asyncio.ensure_future(self.traiter(ws, bytes(message)))
					continue
				try:
					msg = json.loads(message)
				except ValueError:
					msg = {}
				if not isinstance(msg, dict):
					msg = {}
				genre = msg.get('type')
				if not etat['auth']:
					if not await self._authentifier(ws, etat, msg):
						await ws.close(4001, 'jeton refusé')
						return
				elif genre == 'ping':
					await ws.send(json.dumps({'type': 'pong', 'id': msg.get('id'), 'gen': self.gen, 'sante': self.sante()}))
				elif genre in ('cancel', 'purge'):
					t = self.tache
					if t is not None and (genre == 'purge' or msg.get('id') in (None, t['id'])):
						t['annule'].set()
					if genre == 'purge':
						gc.collect()
						await ws.send(json.dumps({'type': 'purge_ok', 'gen': self.gen}))
				elif genre == 'shutdown':
					if self.tache is not None:
						self.tache['annule'].set()
					await ws.send(json.dumps({'type': 'bye', 'gen': self.gen}))
					self.arret.set()
					return
		except ConnectionClosed:
			pass                                     # fermeture (remplacée, refusée, TouchDesigner parti) : fin normale
		finally:
			etat['minuteur'].cancel()
			if etat['compte']:
				self.non_authentifiees -= 1
			if self.ws is ws:
				self.ws = None
				if self.tache is not None:          # TouchDesigner parti : le calcul en cours est abandonné
					self.tache['annule'].set()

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
		self.session_prete = asyncio.Event()
		boucle = asyncio.get_running_loop()
		for sig in (signal.SIGTERM, signal.SIGINT):
			boucle.add_signal_handler(sig, self.arret.set)
		# origins=[None] : seules les connexions SANS en-tête Origin sont acceptées (TouchDesigner n'en envoie pas,
		# vérifié en J8) ; un navigateur en envoie toujours un, donc une page web ne peut pas ouvrir de connexion.
		serveur = await serve(self.connexion, '127.0.0.1', self.args.port, max_size=TAILLE_MAX,
			compression=None, ping_interval=None, close_timeout=1, origins=[None])
		journal('écoute 127.0.0.1:%d' % self.args.port)
		chargement = asyncio.ensure_future(self.charger())
		veille = asyncio.ensure_future(self.surveiller_parent())
		await self.arret.wait()
		veille.cancel()
		if self.tache is not None:
			self.tache['annule'].set()
		serveur.close()
		try:
			await asyncio.wait_for(serveur.wait_closed(), 2.0)
		except asyncio.TimeoutError:
			journal('fermeture forcée des connexions')
		if not chargement.done():
			chargement.cancel()
		for m in getattr(self, 'moteurs', None) or ([self.moteur] if self.moteur is not None else []):
			m.fermer()
		self.pool.shutdown(wait=False, cancel_futures=True)
		journal('arrêt propre')


def main():
	p = argparse.ArgumentParser(description='Worker FRAN (rajeunissement avancé, local, 127.0.0.1).')
	p.add_argument('--port', type=int, required=True)
	p.add_argument('--modele', required=True, help='chemin de fran.onnx')
	p.add_argument('--sha256', required=True, help='empreinte attendue de fran.onnx')
	p.add_argument('--segmenteur', required=True, help='chemin de selfie_multiclass_256x256.tflite (accessoires)')
	p.add_argument('--sha256-segmenteur', required=True)
	p.add_argument('--parent-pid', type=int, default=0, help='arrêt si ce processus parent disparaît')
	p.add_argument('--fournisseur', default='auto', help='auto | coreml:CPUAndGPU | coreml:ALL | coreml:CPUOnly | cpu')
	p.add_argument('--cache-coreml', default='', help='dossier privé du cache CoreML (défaut : ~/Library/Caches/MakePuzzle/coreml/…)')
	p.add_argument('--threads', type=int, default=4)
	p.add_argument('--stockage', type=int, default=512, help='côté des textures Δ (256 à 1024)')
	p.add_argument('--priorite', default='normale', choices=('normale', 'utilitaire', 'arriere-plan'),
		help='priorité du calcul face à TouchDesigner (GPU partagé)')
	p.add_argument('--paralleles', type=int, default=1, help='sessions FRAN (1 ; 3 = les 3 appels en parallèle)')
	args = p.parse_args()
	args.paralleles = 3 if int(args.paralleles) >= 3 else 1
	args.stockage = min(max(int(args.stockage), 256), 1024)
	args.threads = min(max(int(args.threads), 1), 8)
	if args.fournisseur not in ('auto', 'cpu', 'coreml:CPUAndGPU', 'coreml:ALL', 'coreml:CPUOnly'):
		journal('fournisseur inconnu')
		return 2
	jeton = os.environ.get('FRAN_JETON', '')
	if len(jeton) < 16:
		journal('jeton absent')
		return 2
	if args.sha256 != F.SHA256_FRAN or not os.path.isfile(args.modele) or sha256(args.modele) != args.sha256:
		journal('modèle FRAN absent ou empreinte différente')
		return 3
	if not os.path.isfile(args.segmenteur) or sha256(args.segmenteur) != args.sha256_segmenteur:
		journal('segmenteur absent ou empreinte différente')
		return 3
	appliquer_priorite(args.priorite)          # « arriere-plan » : tout le processus, dès le lancement
	asyncio.run(Worker(args, jeton).principal())
	# Sortie immédiate : un fil de calcul ou de création de session encore en cours (≈ 7 s pour 3 sessions
	# CPUOnly, mesuré en J8) ne retarde pas l'arrêt ; rien à écrire, la mémoire revient au système.
	sys.stderr.flush()
	os._exit(0)


if __name__ == '__main__':
	sys.exit(main())
