"""WorkerExt : worker IA local (spec §5.6), COMP « worker_ia » (parentshortcut Worker).

Lancement : subprocess.Popen du Python du venv (morphing_td/worker/.venv) avec worker.py, sans
attendre, sans tube (stdin/stdout/stderr = DEVNULL), close_fds=False sur macOS (posix_spawn ; le
worker ferme lui-même les descripteurs hérités), sans cwd=. Port libre tiré par TouchDesigner,
jeton aléatoire passé par l'environnement (MP_JETON), jamais par un paramètre ni un DAT.
Le handle du processus est un attribut de cette extension (jamais op.store : il serait sauvegardé).

Canal : WebSocket DAT « canal » (client, 127.0.0.1). Images : JPEG réduit (paramètre Cote) envoyé
en binaire, ≤ Cadence Hz, au plus 2 images en vol. Résultats binaires (repères, blendshapes,
matrice) transmis à reperes_direct, jamais rangés dans un DAT : la table du WebSocket DAT est
limitée à 1 ligne et vidée avant chaque sauvegarde.
Santé : ping chaque seconde ; chien de garde : redémarrage si le processus meurt (Active cochée).
Arrêt : Arrete() (bouton, fermeture du projet par l'Execute DAT de /app, réinitialisation de
l'extension) ; le worker s'arrête aussi seul si TouchDesigner disparaît (surveillance du parent).
"""
import json
import os
import secrets
import socket
import struct
import subprocess
import time

import numpy as np
import TDFunctions as TDF

ENTETE_IMAGE = struct.Struct('<4sIId')
ENTETE_RESULTAT = struct.Struct('<4sIIIfdd')
_WIN = os.name == 'nt'


class WorkerExt:

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self._proc = None
		self._jeton = None
		self.Port = 0
		self.Gen = 0
		self.Pret = False
		self.Blendshapes = []
		self.VisagesMax = 0    # nombre maximal de visages cherchés par le worker en cours (message « ready »)
		self.Sante = {}
		self.EnVol = {}
		self._t_envoi = 0.0
		self._t_ping = 0.0
		self._t_lancement = 0.0
		self._essais = 0
		self._connecte = False
		self._redemarrages = []
		self.Couts = []        # (ms saveByteArray, ms envoi) des dernières images, fil principal
		self.CoutsRecus = []   # ms de traitement d'un résultat, fil principal
		self.Envoyees = 0
		self.Recues = 0
		self.EnSauvegarde = False   # vrai pendant l'enregistrement du .toe (case « Worker actif » à 0)
		self._actif = None
		TDF.createProperty(self, 'Etat', value='arrêté', dependable=True, readOnly=False)

	def onDestroyTD(self):
		# Réinitialisation de l'extension : on n'abandonne jamais un worker sans handle.
		self.Arrete()

	# -- chemins (relatifs au dossier du projet) -----------------------------------------------
	def _chemin(self, par):
		v = par.eval()
		return v if os.path.isabs(v) else os.path.normpath(os.path.join(project.folder, v))

	@staticmethod
	def _port_libre():
		s = socket.socket()
		s.bind(('127.0.0.1', 0))
		port = s.getsockname()[1]
		s.close()
		return port

	# -- cycle de vie ----------------------------------------------------------------------------
	def Vivant(self):
		return self._proc is not None and self._proc.poll() is None

	def Demarre(self):
		if self.Vivant():
			return self.Etat
		p = self.ownerComp.par
		python, script, modele = self._chemin(p.Python), self._chemin(p.Script), self._chemin(p.Modele)
		for chemin in (python, script, modele):
			if not os.path.exists(chemin):
				self.Etat = 'erreur : fichier absent (%s)' % os.path.basename(chemin)
				raise FileNotFoundError(self.Etat)
		self.Port = self._port_libre()
		self._jeton = secrets.token_hex(16)
		self.Gen += 1
		self.Pret = False
		self._connecte = False
		self.EnVol = {}
		cmd = [python, '-I', script, '--port', str(self.Port), '--modele', modele,
			'--sha256', p.Sha256.eval(), '--parent-pid', str(os.getpid()),
			'--visages', str(int(p.Visages.eval()))]    # J8 : 2 visages cherchés (refus de plusieurs visages)
		t0 = time.perf_counter()
		self._proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL, close_fds=_WIN, env=dict(os.environ, MP_JETON=self._jeton))
		self.MsLancement = (time.perf_counter() - t0) * 1000.0
		self._t_lancement = time.perf_counter()
		self._essais = 0
		canal = self.ownerComp.op('canal')
		canal.par.active = False
		canal.par.netaddress = '127.0.0.1'
		canal.par.port = self.Port
		self.Etat = 'démarrage'
		run("args[0]()", self._Connecter, delayFrames=20)
		return self.Etat

	def _Connecter(self):
		if not self.Vivant() or self.Pret:
			return
		self._essais += 1
		canal = self.ownerComp.op('canal')
		if not self._connecte:          # connecté : on attend « ready » sans couper la connexion
			canal.par.active = True
			canal.par.reset.pulse()
		if self._essais < 20:
			run("args[0]()", self._Connecter, delayFrames=30)
		else:
			self.Etat = 'erreur : worker injoignable'

	def Connecte(self):
		"""onConnect du WebSocket DAT : authentification par le jeton."""
		self._connecte = True
		self.ownerComp.op('canal').sendText(json.dumps({'type': 'hello', 'token': self._jeton, 'gen': self.Gen}))

	def Deconnecte(self):
		self._connecte = False
		self.Pret = False
		if self.Etat == 'prêt':
			self.Etat = 'déconnecté'

	def Arrete(self):
		canal = self.ownerComp.op('canal')
		if self.Pret:
			try:
				canal.sendText(json.dumps({'type': 'shutdown'}))
			except Exception:
				pass
		self.Pret = False
		self._connecte = False
		proc, self._proc = self._proc, None
		canal.par.active = False
		canal.par.clear.pulse()
		if proc is not None and proc.poll() is None:
			proc.terminate()            # SIGTERM : le worker s'arrête proprement (< 1,1 s mesuré)
			run("args[0]()", lambda: proc.poll() is None and proc.kill(), delayFrames=120)
		self.Etat = 'arrêté'
		return self.Etat

	def ArreteEtAttend(self, delai=1.5):
		"""Pour la fermeture du projet (onExit) : arrêt puis attente bornée."""
		proc = self._proc
		self.Arrete()
		if proc is not None:
			try:
				proc.wait(timeout=delai)
			except subprocess.TimeoutExpired:
				proc.kill()

	def Redemarre(self):
		self.Arrete()
		return self.Demarre()

	# -- réception ---------------------------------------------------------------------------------
	def RecuTexte(self, texte):
		msg = json.loads(texte)
		genre = msg.get('type')
		if genre == 'ready':
			self.Pret = True
			self.Blendshapes = list(msg.get('blendshapes', []))
			self.VisagesMax = int(msg.get('visages_max', 1))
			self.MsDemarrage = (time.perf_counter() - self._t_lancement) * 1000.0
			self.Etat = 'prêt'
		elif genre == 'pong':
			self.Sante = msg.get('sante', {})
		elif genre == 'error':
			self.Etat = 'erreur : %s' % msg.get('message_fr', msg.get('code'))

	def RecuBinaire(self, contenu):
		t0 = time.perf_counter()
		magic, ident, gen, n, ms_calcul, t_ms, ms_attente = ENTETE_RESULTAT.unpack_from(contenu)
		t_envoi = self.EnVol.pop(ident, None)
		if gen != self.Gen or magic != b'MPR1':
			return
		self.Recues += 1
		latence = (t0 - t_envoi) * 1000.0 if t_envoi is not None else None
		donnees = np.frombuffer(contenu, '<f4', offset=ENTETE_RESULTAT.size).copy() if n else None
		self.ownerComp.parent().op('reperes_direct').Nouveaux(ident, n, donnees, latence, ms_calcul, ms_attente)
		self.CoutsRecus = (self.CoutsRecus + [(time.perf_counter() - t0) * 1000.0])[-600:]

	# -- envoi (appelé à chaque fin de trame par l'Execute DAT « emetteur ») -----------------------
	def FinDeTrame(self):
		p = self.ownerComp.par
		maintenant = time.perf_counter()
		# Chien de garde : processus mort alors qu'il devrait tourner.
		if p.Active.eval() and not self.Vivant() and self.Etat not in ('démarrage',):
			recents = [t for t in self._redemarrages if maintenant - t < 60.0]
			if len(recents) < 3:
				self._redemarrages = recents + [maintenant]
				self.Etat = 'redémarrage'
				self._proc = None
				self.Demarre()
			else:
				self.Etat = 'erreur : le worker s\'arrête sans cesse'
			return
		if not self.Pret:
			return
		canal = self.ownerComp.op('canal')
		if maintenant - self._t_ping > 1.0:
			self._t_ping = maintenant
			canal.sendText(json.dumps({'type': 'ping', 'id': absTime.frame}))
		if not p.Envoi.eval():
			return
		capture = self.ownerComp.parent().op('capture')
		if not capture.ImageDisponible():
			return
		if maintenant - self._t_envoi < 1.0 / max(1.0, float(p.Cadence.eval())) - 0.004:
			return
		# Au plus 2 images en vol ; une image sans réponse depuis 1 s est oubliée.
		self.EnVol = {k: t for k, t in self.EnVol.items() if maintenant - t < 1.0}
		if len(self.EnVol) >= 2:
			return
		t0 = time.perf_counter()
		jpeg = capture.op('envoi').saveByteArray('.jpg', quality=float(p.Qualite.eval()))
		t1 = time.perf_counter()
		ident = int(absTime.frame)
		canal.sendBinary(ENTETE_IMAGE.pack(b'MPF1', ident, self.Gen, ident * 1000.0 / project.cookRate) + bytes(jpeg))
		t2 = time.perf_counter()
		self.EnVol[ident] = t2
		self._t_envoi = maintenant
		self.Envoyees += 1
		self.Couts = (self.Couts + [((t1 - t0) * 1000.0, (t2 - t1) * 1000.0)])[-600:]

	def Reinitialise(self):
		"""Repart d'une détection neuve (changement de source)."""
		if self.Pret:
			self.ownerComp.op('canal').sendText(json.dumps({'type': 'reset', 'id': absTime.frame}))

	def AvantSauvegarde(self):
		self.ownerComp.op('canal').par.clear.pulse()
		# « Worker actif » est enregistré à 0 (vérification du 28/11 : enregistré pendant une séance, il
		# valait 1 dans le .toe et le chien de garde relançait le worker dès l'ouverture). Le worker de
		# la séance n'est pas arrêté : le Parameter Execute DAT « boutons » ignore ce changement.
		self.EnSauvegarde = True
		self._actif = bool(self.ownerComp.par.Active.eval())
		self.ownerComp.par.Active = False

	def ApresSauvegarde(self):
		if self._actif is not None:
			self.ownerComp.par.Active = self._actif
			self._actif = None
		self.EnSauvegarde = False
