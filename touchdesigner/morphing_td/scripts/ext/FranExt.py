"""FranExt : rajeunissement avancé FRAN en direct (jalon J8), COMP « mode2_embellir/fran » (parentshortcut Fran).

Option du mode 2, DÉSACTIVÉE par défaut et toujours enregistrée désactivée (spec §4.13 point 3) :
interrupteur « Rajeunissement avancé (ordinateur) », case d'acquittement de l'avertissement (brevet,
provenance des données, usage privé), bouton « Calculer », bouton « Effacer » et état lisible, sur la page
« Rajeunissement » de mode2_embellir (paramètres Franactive, Franacquitte, Francalculer, Franeffacer,
Franetat ; Parameter Execute DAT « suivi_fran »).

Fonctionnement :
  1. Option + acquittement : le worker FRAN (worker/fran_worker.py) est lancé À LA DEMANDE dans un processus
     séparé (Popen sans tube, posix_spawn, jeton FRAN_JETON, ORT_DISABLE_TELEMETRY=1), WebSocket DAT
     « canal » ; sessions ONNX Runtime créées au lancement : défaut CoreML CPU seul × 3 sessions, prêt en
     ≈ 7–8 s (mesuré 7,0–8,3 s), 1,6–2,2 Go ; GPU (CPUAndGPU) ≈ 2 s, ≈ 5 s la première fois (compilation),
     ≈ 2,8 Go. Poignée de main sans jeton sur la connexion : chacun prouve qu'il connaît le jeton (HMAC des
     deux défis, fran_direct.preuve) ; une preuve fausse arrête tout (aucune image envoyée).
     Option coupée, acquittement retiré, retrait du consentement, fermeture : worker arrêté, sessions
     libérées (mémoire rendue au système). Connexion perdue alors que le worker vit : reconnexion (40 essais) ;
     worker muet (poignée de main > 20 s, chargement > 240 s) ou calcul sans réponse (> 120 s) : arrêt, puis
     relance par le chien de garde ou erreur affichée.
  2. « Calculer » : si un seul visage est suivi, fiable (garde des repères), de face (garde de pose), et si
     l'âge déclaré ≥ 21 (caméra : consentement de la séance ; source TEST : p03 ou p05 seulement, l'âge du
     champ « Âge déclaré » est une VALEUR DE TEST arbitraire, jamais une estimation), l'image EXACTE
     affichée (mode2_embellir/entree = Cache TOP calée) et SES repères sont lus en fin de trame et envoyés
     au worker (RGB 8 bits sans perte, repères, matrice, âge, k = 1 et 2).
  3. Le worker rend Δ1 (−5 ans) et Δ2 (−10 ans) masqués, 512² demi-flottant, l'affine du recadrage et les
     coordonnées de texture des 478 repères figés. Ils ne vivent qu'en mémoire (attributs de cette
     extension) et dans des opérateurs scriptés recalculés, vides pendant l'enregistrement du .toe.
  4. En direct : le maillage MediaPipe est rendu sur les repères affichés de l'image courante
     (rendu_delta), Δ = w1·Δ1 + w2·Δ2 avec (w1, w2) = poids de la force s (0 → 1 : Δ1 ; 1 → 2 : Δ1 → Δ2 ;
     au-delà : Δ2, jamais plus de −10 ans) × gain du direct (pose, vitesse, lissé τ ≈ 0,2 s) ; « ajout »
     l'additionne à l'image calée, masque de bouche recalculé sur les repères courants. R2 vient ensuite.
     s = 0, option coupée ou retouche suspendue : image exacte (aiguillage du mode 2).
  5. Effacement (Purge) : retrait du consentement, option coupée, changement de source ou de portrait,
     rupture du suivi du visage (résultat « aucun visage », saut, coupure, plusieurs visages : la piste de
     reperes_direct change, revue J8 — le Δ d'une personne n'est jamais posé sur une autre), repères périmés
     pendant Perte s (1 s, worker de repères en retard), changement d'âge, arrêt ou redémarrage d'un worker,
     connexion perdue pendant un calcul, fermeture, « Effacer ».
Aucune donnée de visage dans un paramètre, un DAT, un journal ou sur le disque.
"""
import json
import os
import secrets
import socket
import subprocess
import time

import numpy as np
import TDFunctions as TDF

_WIN = os.name == 'nt'
COTE = 768


class FranExt:

	# Délais (revue J8 : un worker vivant mais muet, déconnecté ou figé ne doit jamais bloquer l'option).
	ESSAIS_CONNEXION = 40         # essais de connexion, espacés de 20 trames (≈ 13 s)
	DELAI_POIGNEE = 20.0          # s : connecté, mais le worker n'a pas prouvé qu'il connaît le jeton
	DELAI_CHARGEMENT = 240.0      # s : worker vivant, jamais prêt (normal : 7–8 s ; bridé sur batterie : > 75 s)
	DELAI_CALCUL = 120.0          # s : calcul sans réponse (normal : 12–13 s en CPU × 3, 4,7 s sur le GPU)
	DUREE_MESSAGE = 5.0           # s : un refus ou une erreur reste affiché au moins ce temps

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self._proc = None
		self._jeton = None
		self.Port = 0
		self.Gen = 0                 # une génération par lancement du worker FRAN
		self.Pret = False            # session FRAN prête (message « ready »)
		self.InfoSession = {}
		self.Sante = {}
		self.Erreur = ''
		self._connecte = False
		self._authentifie = False    # le worker a prouvé qu'il connaît le jeton (poignée de main)
		self._defi = None            # défi de TouchDesigner pour la connexion en cours
		self._boucle = 0             # numéro de la boucle de connexion en cours (une seule à la fois)
		self._essais = 0
		self._t_lancement = 0.0
		self._t_non_pret = 0.0       # depuis quand le worker vivant n'est pas prêt (chargement, reconnexion)
		self._t_connexion = 0.0
		self._t_ping = 0.0
		self._redemarrages = []
		self._ident = 0
		self._t_etat = 0.0
		self._message = None         # (texte, instant) d'un refus ou d'une erreur à garder affiché
		self._empreintes = {}        # (chemin, taille, date) → SHA-256 des portraits de test (aucune image)
		self.Refus = ''
		self.EnSauvegarde = False
		self.Mesures = {'calculs': [], 'lancements': [], 'captures_ms': [], 'envoi_ms': [], 'reception_ms': []}
		TDF.createProperty(self, 'Version', value=0, dependable=True, readOnly=False)
		TDF.createProperty(self, 'Etat', value='désactivé', dependable=True, readOnly=False)
		self.Purge('initialisation', notifier=False)

	def onDestroyTD(self):
		# Réinitialisation de l'extension : jamais de worker sans handle.
		self.Arrete()

	def Lib(self):
		return self.ownerComp.op('fran_direct').module

	def _m2(self):
		return self.ownerComp.parent()

	def _app(self):
		return self.ownerComp.parent().parent()

	# -- données de visage (mémoire seulement) -------------------------------------------------------
	def Purge(self, raison='', notifier=True):
		"""Oublie Δ, coordonnées de texture, image figée et demande en cours ; le worker oublie aussi."""
		en_cours = getattr(self, '_demande', None)
		avait = bool(getattr(self, '_textures', None)) or getattr(self, '_fige', None) is not None or en_cours is not None
		self._textures = {}          # k → RGBA float32 (512, 512, 4), ligne 0 = bas
		self._uv = None              # (478, 2), v = 1 − y/1024
		self._fige = None            # métadonnées de l'image figée (aucune image) : source, portrait, âge…
		self._demande = None
		self._capture = 0            # trames restantes pour capturer (0 = rien demandé)
		self._controle = {}          # k → Δ dans l'image (contrôle de parité, source TEST seulement)
		self._image_controle = None  # image figée gardée pour la parité (source TEST seulement)
		self._prec = None            # repères bruts du résultat précédent (vitesse), mémoire seulement
		self._vitesse = 0.0
		self._gain = 0.0
		self._controle_demande = False
		self._poids = None
		self._t_trame = None
		self._t_absent = None
		# Raison affichée dans l'état (« Δ effacé : … ») seulement si quelque chose a vraiment été effacé.
		self.DerniereRaison = raison if avait and raison != 'nouveau calcul' else ('' if raison == 'nouveau calcul' else getattr(self, 'DerniereRaison', ''))
		self.Version += 1
		if notifier and en_cours is not None and self._connecte and self._authentifie:
			try:
				self._Envoyer({'type': 'purge'})
			except Exception:
				pass

	def AUnDelta(self):
		return bool(self._textures) and self._uv is not None and self._fige is not None

	def Texture(self, nom):
		"""Script TOP delta1 / delta2 : tableau RGBA float32 (ligne 0 = bas) ou None."""
		k = 1 if nom.endswith('1') else 2
		return self._textures.get(k)

	def UV(self):
		return self._uv

	# -- chemins ---------------------------------------------------------------------------------------
	@staticmethod
	def _chemin(v):
		return v if os.path.isabs(v) else os.path.normpath(os.path.join(project.folder, v))

	@staticmethod
	def _port_libre():
		s = socket.socket()
		s.bind(('127.0.0.1', 0))
		port = s.getsockname()[1]
		s.close()
		return port

	# -- processus du worker FRAN -----------------------------------------------------------------------
	def Vivant(self):
		return self._proc is not None and self._proc.poll() is None

	def Demarre(self):
		if self.Vivant():
			return self.Etat
		p = self.ownerComp.par
		python = self._chemin(self._app().op('worker_ia').par.Python.eval())
		script, modele, seg = self._chemin(p.Script.eval()), self._chemin(p.Modele.eval()), self._chemin(p.Segmenteur.eval())
		for chemin in (python, script, modele, seg):
			if not os.path.exists(chemin):
				self.Erreur = 'fichier absent (%s)' % os.path.basename(chemin)
				self._ecrire_etat('erreur : %s' % self.Erreur, force=True)
				return self.Etat
		self.Port = self._port_libre()
		self._jeton = secrets.token_hex(16)
		self.Gen += 1
		self.Pret = False
		self.Erreur = ''
		self._connecte = False
		cmd = [python, '-I', script, '--port', str(self.Port), '--modele', modele, '--sha256', p.Sha256.eval(),
			'--segmenteur', seg, '--sha256-segmenteur', p.Sha256seg.eval(), '--parent-pid', str(os.getpid()),
			'--fournisseur', p.Fournisseur.eval(), '--stockage', str(int(p.Stockage.eval())), '--priorite', p.Priorite.eval(),
			'--paralleles', p.Paralleles.eval()]
		env = dict(os.environ, FRAN_JETON=self._jeton, ORT_DISABLE_TELEMETRY='1')
		t0 = time.perf_counter()
		self._proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL, close_fds=_WIN, env=env)
		self.Mesures['lancements'] = (self.Mesures['lancements'] + [(time.perf_counter() - t0) * 1000.0])[-20:]
		self._t_lancement = self._t_non_pret = time.perf_counter()
		self._authentifie = False
		canal = self.ownerComp.op('canal')
		canal.par.active = False
		canal.par.netaddress = '127.0.0.1'
		canal.par.port = self.Port
		self._ecrire_etat(self._texte_chargement(), force=True)
		self._LancerConnexion(15)
		return self.Etat

	def _LancerConnexion(self, delai):
		"""(Re)lance la boucle de connexion au worker FRAN : une seule boucle vit à la fois (numéro _boucle)."""
		self._boucle += 1
		self._essais = 0
		run("args[0](args[1])", self._Connecter, self._boucle, delayFrames=delai)

	def _Connecter(self, boucle):
		if boucle != self._boucle or not self.Vivant() or self._connecte:
			return
		self._essais += 1
		canal = self.ownerComp.op('canal')
		canal.par.active = True
		canal.par.reset.pulse()
		if self._essais < self.ESSAIS_CONNEXION:
			run("args[0](args[1])", self._Connecter, boucle, delayFrames=20)
		else:
			# Worker vivant mais injoignable (revue J8) : arrêté (mémoire rendue), erreur affichée, pas de
			# relance automatique (décocher puis recocher l'option pour réessayer).
			self.Arrete('worker FRAN injoignable')
			self.Erreur = 'worker FRAN injoignable'
			self._ecrire_etat(self._etat_texte(), force=True)

	def _Envoyer(self, message):
		"""Message texte (JSON) au worker FRAN."""
		self.ownerComp.op('canal').sendText(json.dumps(message))

	def Connecte(self):
		"""onConnect du WebSocket DAT : poignée de main. Le jeton n'est PAS envoyé : TouchDesigner envoie un
		défi et attend que le worker prouve qu'il connaît le jeton (message « defi », revue J8)."""
		self._connecte = True
		self._authentifie = False
		self._t_connexion = time.perf_counter()
		self._defi = secrets.token_hex(16)
		self._Envoyer({'type': 'hello', 'gen': self.Gen, 'defi': self._defi})

	def _Poignee(self, msg):
		"""Réponse « defi » du worker : vérifie sa preuve, puis envoie celle de TouchDesigner."""
		lib = self.Lib()
		defi_w = msg.get('defi')
		if (self._defi is None or not isinstance(defi_w, str) or len(defi_w) < 16 or self._jeton is None
				or not lib.preuve_valide(lib.preuve(self._jeton, 'worker', self._defi, defi_w), msg.get('preuve'))):
			# Ce n'est pas notre worker (un autre programme a pris le port ?) : rien n'est envoyé, tout s'arrête.
			self.Arrete('worker FRAN non authentifié')
			self.Erreur = 'worker FRAN non authentifié (preuve refusée)'
			self._ecrire_etat(self._etat_texte(), force=True)
			return
		self._authentifie = True
		self._Envoyer({'type': 'auth', 'gen': self.Gen, 'preuve': lib.preuve(self._jeton, 'td', defi_w, self._defi)})

	def Deconnecte(self):
		if self.Pret:
			# Le délai de chargement repart seulement si le worker ÉTAIT prêt : des connexions qui tombent sans
			# jamais aboutir ne le remettent pas à zéro (sinon la boucle de reconnexion n'aurait pas de fin).
			self._t_non_pret = time.perf_counter()
		self._connecte = False
		self._authentifie = False
		self.Pret = False
		if self._demande is not None or self._capture > 0:
			# Calcul interrompu : Δ partiels et image figée oubliés (rien ne reste à moitié reçu).
			self.Purge('connexion au worker perdue', notifier=False)
		if self.Vivant() and not self.EnSauvegarde:
			# Connexion perdue alors que le worker vit (revue J8) : reconnexion, 40 essais au plus.
			self._LancerConnexion(20)

	def Arrete(self, raison='arrêt'):
		"""Arrête le worker FRAN (shutdown, puis SIGTERM, puis SIGKILL après 2 s) et efface tout."""
		canal = self.ownerComp.op('canal')
		if self._connecte and self._authentifie:
			try:
				canal.sendText(json.dumps({'type': 'shutdown'}))
			except Exception:
				pass
		self.Pret = False
		self._connecte = False
		self._authentifie = False
		self._defi = None
		self._boucle += 1             # toute boucle de connexion en attente s'arrête
		self.Erreur = ''
		self.InfoSession = {}
		proc, self._proc = self._proc, None
		canal.par.active = False
		canal.par.clear.pulse()
		if proc is not None and proc.poll() is None:
			proc.terminate()
			run("args[0]()", lambda: proc.poll() is None and proc.kill(), delayFrames=120)
		self.Purge(raison, notifier=False)
		return self.Etat

	def ArreteEtAttend(self, delai=2.0):
		proc = self._proc
		self.Arrete('fermeture')
		if proc is not None:
			try:
				proc.wait(timeout=delai)
			except subprocess.TimeoutExpired:
				proc.kill()

	# -- paramètres de l'interface (Parameter Execute DAT « suivi_fran » de mode2_embellir) ---------------
	def SuiviParametre(self, nom):
		if self.EnSauvegarde:
			return
		p = self._m2().par
		if nom in ('Franactive', 'Franacquitte'):
			if p.Franactive.eval() and p.Franacquitte.eval():
				if not self.Vivant():
					# Nouvelle activation par la personne : aucun Δ n'existe, l'état ne doit pas rappeler un
					# ancien « Δ effacé : … » (vérification J8 : la raison laissée par une séance précédente ou
					# par les tests de fumée s'affichait encore, sans qu'aucun Δ n'ait été calculé).
					self.DerniereRaison = ''
				self.Demarre()
			else:
				self.Arrete('option coupée' if not p.Franactive.eval() else 'acquittement retiré')
			self._ecrire_etat(self._etat_texte(), force=True)
		elif nom == 'Francalculer':
			self.Calculer()
		elif nom == 'Franeffacer':
			self.Effacer()

	def Effacer(self, raison='effacé'):
		self.Purge(raison)
		self._ecrire_etat(self._etat_texte(), force=True)

	# -- règle et calcul ---------------------------------------------------------------------------------
	def EtatRegle(self):
		"""Entrées de fran_direct.regle_calcul pour l'image affichée (aucune coordonnée)."""
		app = self._app()
		p = self._m2().par
		rep = app.op('reperes_direct').ext.ReperesExt
		cap, cons = app.op('capture'), app.op('consentement').ext.ConsentExt
		pose = self.Lib().pose_depuis_matrice(getattr(rep, 'MatriceAffichee', None)) if rep.Present else None
		test = cap.EstTest()
		return {'active': bool(p.Franactive.eval()), 'acquitte': bool(p.Franacquitte.eval()),
			'pret': bool(self.Pret and self.Vivant()), 'occupe': self._demande is not None or self._capture > 0,
			'camera': not test, 'session': bool(cons.Session), 'age': cons.AgeDeclare(),
			'portrait': cap.par.Portrait.eval(), 'portrait_verifie': bool(test and self.PortraitVerifie(cap.par.Portrait.eval())),
			'worker_reperes': bool(app.op('worker_ia').ext.WorkerExt.Pret),
			'present': bool(rep.Present), 'nb_visages': int(rep.NbVisagesAffiches), 'fiable': bool(rep.Present and rep.FiableAffiche),
			'texte_garde': rep.Lib().texte_raison(rep.RaisonAffichee),
			'lacet': pose[0] if pose else None, 'tangage': pose[1] if pose else None}

	def PortraitVerifie(self, cle, chemin=None):
		"""Source TEST (revue J8) : vrai seulement si le fichier que lit le portrait `cle` (Movie File In TOP de
		donnees) est exactement l'un des deux PNG publics autorisés pour FRAN (SHA-256 de
		fran_direct.PORTRAITS_TEST_SHA256). Un portrait repointé vers une autre image est donc refusé.
		Empreinte gardée en cache par (chemin, taille, date) : aucune image, seulement des empreintes.
		chemin : fichier à vérifier à la place de celui du TOP (tests de fumée seulement)."""
		attendu = self.Lib().PORTRAITS_TEST_SHA256.get(cle)
		if attendu is None:
			return False
		if chemin is None:
			top = self._app().op('donnees').Image(cle)
			if top.lock:
				return False
			chemin = str(top.par.file.eval())
		chemin = self._chemin(chemin)
		try:
			st = os.stat(chemin)
		except OSError:
			return False
		cle_cache = (chemin, st.st_size, st.st_mtime_ns)
		if cle_cache not in self._empreintes:
			if len(self._empreintes) >= 4:
				self._empreintes = {}
			self._empreintes[cle_cache] = self.Lib().empreinte_fichier(chemin)
		return self._empreintes[cle_cache] == attendu

	def Regle(self):
		return self.Lib().regle_calcul(self.EtatRegle())

	def Calculer(self, controle=False):
		"""Bouton « Calculer » : vérifie les conditions puis capture l'image affichée en fin de trame.
		controle=True (source TEST seulement) : le worker renvoie aussi Δ dans l'image (parité)."""
		ok, code, texte = self.Regle()
		if not ok:
			self.Refus = texte
			self._Signaler(texte)
			return (ok, code, texte)
		self._message = None
		self.Purge('nouveau calcul')
		self._capture = 10           # essais (trames) pour capturer une image dont le numéro est vérifié
		self._controle_demande = bool(controle) and self._app().op('capture').EstTest()
		self._ecrire_etat('capture de l\'image…', force=True)
		return (ok, code, texte)

	def _Capturer(self):
		"""Fin de trame : image EXACTE affichée (mode2_embellir/entree, Cache TOP calée) et SES repères."""
		self._capture -= 1
		e = self.EtatRegle()
		e['occupe'] = False                # la capture elle-même ne compte pas comme un calcul en cours
		ok, code, texte = self.Lib().regle_calcul(e)
		if not ok:
			self._capture = 0
			self._Signaler(texte)
			return
		app = self._app()
		rep = app.op('reperes_direct').ext.ReperesExt
		cap = app.op('capture')
		if rep.Piste != rep.PisteAffichee:
			# Un résultat plus récent a rompu le suivi (revue J8) : l'image affichée n'est peut-être plus celle
			# de la même personne ; on attend la trame suivante (la garde refusera si le visage a changé).
			if self._capture <= 0:
				self._Signaler('refusé : suivi du visage interrompu, recommencez')
			return
		t0 = time.perf_counter()
		img = self._m2().op('entree').numpyArray()          # (768, 768, 4) float32, ligne 0 = bas
		if img is None or img.shape[0] != COTE or img.shape[1] != COTE:
			self._capture = 0
			self._Signaler('erreur : image affichée indisponible')
			return
		# Source TEST avec marqueur : l'image lue doit être celle des repères affichés (sinon on réessaie).
		if cap.EstTest() and cap.par.Marqueur.eval():
			ligne = img[img.shape[0] - 4, :, 0]
			lu = sum(1 << i for i in range(24) if ligne[8 * i + 4] < 0.5)
			if lu != rep.ImageAffichee % 16777216:
				if self._capture <= 0:
					self._Signaler('erreur : image et repères décalés (calage)')
				return
		rgb = np.ascontiguousarray(np.rint(img[::-1, :, :3] * 255.0).astype(np.uint8))
		lm = np.asarray(rep.Affiche, np.float64)[:, :3].copy()
		mat = np.asarray(rep.MatriceAffichee, np.float64).reshape(16).copy()
		cons = app.op('consentement').ext.ConsentExt
		age = cons.AgeDeclare()
		lib = self.Lib()
		pose = lib.pose_depuis_matrice(mat)
		self._ident += 1
		drap = lib.DRAPEAU_CONTROLE if self._controle_demande else 0
		msg = lib.demande(self._ident, self.Gen, age, (1, 2), rgb, lm, mat, drap)
		t1 = time.perf_counter()
		self.ownerComp.op('canal').sendBinary(msg)
		t2 = time.perf_counter()
		self.Mesures['captures_ms'] = (self.Mesures['captures_ms'] + [(t1 - t0) * 1000.0])[-50:]
		self.Mesures['envoi_ms'] = (self.Mesures['envoi_ms'] + [(t2 - t1) * 1000.0])[-50:]
		self._fige = {'source': cap.par.Source.eval(), 'portrait': cap.par.Portrait.eval(), 'age': age,
			'gen_reperes': app.op('worker_ia').ext.WorkerExt.Gen, 'gen_fran': self.Gen, 'image': int(rep.ImageAffichee),
			'piste': int(rep.PisteAffichee),       # suivi du visage figé (revue J8) : toute rupture efface le Δ
			'pose': pose, 'ks': (1, 2), 'ms': None, 'bilans': {},
			# Source TEST : similitude exacte de l'image figée (vérité du transport, VerifieTransport).
			'mouvement': cap.Mouvement(int(rep.ImageAffichee)) if cap.EstTest() else None}
		self._demande = {'id': self._ident, 't0': time.perf_counter(), 'fraction': 0.0, 'etape': 'envoi'}
		self._image_controle = (rgb, lm) if self._controle_demande else None
		self._capture = 0
		del rgb, msg, img
		self._ecrire_etat('calcul en cours…', force=True)

	# -- réception -------------------------------------------------------------------------------------------
	def RecuTexte(self, texte):
		msg = json.loads(texte)
		genre = msg.get('type')
		if genre == 'defi':
			if self._connecte and not self._authentifie:
				self._Poignee(msg)
			return
		if not self._authentifie:
			# Avant la preuve du worker, rien n'est cru (un « ready » d'un autre programme ne rend pas prêt) ;
			# seul un refus du jeton est traité : il arrête tout.
			if genre == 'error' and msg.get('code') == 'jeton':
				self.Arrete('jeton refusé')
				self.Erreur = 'jeton refusé par le worker FRAN'
				self._ecrire_etat(self._etat_texte(), force=True)
			return
		if genre == 'hello_ok':
			if msg.get('etat') == 'chargement':
				self._ecrire_etat(self._texte_chargement(), force=True)
		elif genre == 'ready':
			self.Pret = True
			self.InfoSession = {k: msg.get(k) for k in ('fournisseur', 'ms_session', 'ms_creation', 'compilation',
				'version_ort', 'essais_refuses', 'pid', 'paralleles')}
			self.InfoSession['ms_pret'] = round((time.perf_counter() - self._t_lancement) * 1000.0, 1)
			self._ecrire_etat(self._etat_texte(), force=True)
		elif genre == 'pong':
			self.Sante = msg.get('sante', {})
		elif genre == 'progress':
			d = self._demande
			if d is not None and msg.get('id') == d['id']:
				d['fraction'], d['etape'] = msg.get('fraction', 0.0), msg.get('etape', '')
		elif genre == 'result':
			d = self._demande
			if d is None or msg.get('id') != d['id'] or msg.get('gen') != self.Gen:
				return
			if self._fige is None or len(self._textures) < 2 or self._uv is None:
				self.Purge('réponse incomplète')
				self._ecrire_etat('erreur : réponse incomplète du worker', force=True)
				return
			ms = (time.perf_counter() - d['t0']) * 1000.0
			self._fige['ms'] = ms
			self._fige['ms_worker'] = msg.get('ms', {})
			self._fige['fournisseur'] = msg.get('fournisseur')
			self._demande = None
			self.Mesures['calculs'] = (self.Mesures['calculs'] + [{'ms': round(ms, 1), 'ms_worker': msg.get('ms', {}),
				'fournisseur': msg.get('fournisseur'), 'empreinte_max_mo': msg.get('empreinte_max_mo')}])[-20:]
			self.Version += 1
			self._ecrire_etat(self._etat_texte(), force=True)
		elif genre == 'error':
			d = self._demande
			code, texte = msg.get('code', ''), msg.get('message_fr', '')
			if d is not None and msg.get('id') not in (None, d['id']):
				return
			if code == 'jeton':
				self.Arrete('jeton refusé')
				self.Erreur = 'jeton refusé par le worker FRAN'
				self._ecrire_etat(self._etat_texte(), force=True)
				return
			if code == 'session':
				self.Erreur = texte
			self.Purge('refus du worker', notifier=False)
			etat = ('refusé : ' if code in ('age', 'k', 'cible', 'pose', 'taille', 'format') else 'erreur : ') + texte
			self._Signaler(etat)
		elif genre == 'cancelled':
			# Seulement la demande en cours (revue J8) : un « cancelled » tardif d'une demande déjà oubliée
			# n'efface pas une nouvelle demande. Les Δ partiels de la demande annulée sont oubliés.
			d = self._demande
			if d is not None and msg.get('id') == d['id'] and msg.get('gen') in (None, self.Gen):
				self.Purge('calcul annulé', notifier=False)

	def RecuBinaire(self, contenu):
		if not self._authentifie:
			return                     # rien n'est cru avant la preuve du worker (poignée de main)
		t0 = time.perf_counter()
		d = self._demande
		magic = bytes(contenu[:4])
		lib = self.Lib()
		if magic in (b'FRD1', b'FRV1'):
			magic, ident, gen, k, delta = lib.lire_delta(contenu)
			if d is None or ident != d['id'] or gen != self.Gen or k not in (1, 2):
				return
			if magic == b'FRD1':
				self._textures[k] = lib.texture_td(delta)
			elif self._image_controle is not None:
				self._controle[k] = delta
		elif magic == b'FRM1':
			ident, gen, M, uv, bilans = lib.lire_meta(contenu)
			if d is None or ident != d['id'] or gen != self.Gen or self._fige is None:
				return
			self._uv = lib.uv_td(uv)
			self._fige['M'] = M
			self._fige['bilans'] = bilans
		self.Mesures['reception_ms'] = (self.Mesures['reception_ms'] + [(time.perf_counter() - t0) * 1000.0])[-50:]

	# -- fin de trame : chien de garde, santé, capture, effacements, état --------------------------------
	def FinDeTrame(self):
		p = self._m2().par
		maintenant = time.perf_counter()
		voulu = bool(p.Franactive.eval() and p.Franacquitte.eval()) and not self.EnSauvegarde
		if voulu and not self.Vivant():
			# Worker mort pendant l'option (ou extension rechargée) : effacement, puis au plus 3 lancements
			# par minute, espacés d'au moins 2 s ; au-delà, erreur affichée (plus de relance automatique).
			if self._proc is not None:
				self._proc = None
				self.Pret = False
				self.Purge('worker FRAN arrêté', notifier=False)
			recents = [t for t in self._redemarrages if maintenant - t < 60.0]
			if not self.Erreur and len(recents) < 3 and (not recents or maintenant - recents[-1] > 2.0):
				self._redemarrages = recents + [maintenant]
				self.Demarre()
			elif len(recents) >= 3 and not self.Erreur:
				self.Erreur = 'le worker FRAN s\'arrête sans cesse'
		elif voulu:
			self._SurveillerWorker(maintenant)
		if self._connecte and self._authentifie and self.Pret and maintenant - self._t_ping > 1.0:
			self._t_ping = maintenant
			self._Envoyer({'type': 'ping', 'id': int(absTime.frame)})
		if self._capture > 0:
			self._Capturer()
		self._VerifierEffacements()
		if self._verif is not None:
			self._PasVerification()
		if self._vt is not None:
			self._PasTransport()
		if self._perf is not None:
			self._PasPerf()
		if maintenant - self._t_etat > 0.25:
			self._ecrire_etat(self._etat_texte())

	def _SurveillerWorker(self, maintenant):
		"""Worker vivant (revue J8) : poignée de main, chargement et calcul ont un délai maximal. Au-delà :
		arrêt (mémoire rendue) ; calcul sans réponse → relance par le chien de garde (Δ effacé) ; worker muet
		ou chargement trop long → erreur affichée, sans relance automatique."""
		if not self.Vivant():
			return
		d = self._demande
		if d is not None and maintenant - d['t0'] > self.DELAI_CALCUL:
			self.Arrete('délai de calcul dépassé')
			self._Signaler('erreur : le worker FRAN ne répond plus (calcul de plus de %d s) ; relancé' % int(self.DELAI_CALCUL))
			return
		if self._connecte and not self._authentifie and maintenant - self._t_connexion > self.DELAI_POIGNEE:
			self.Arrete('poignée de main sans réponse')
			self.Erreur = 'worker FRAN muet (poignée de main sans réponse)'
			self._ecrire_etat(self._etat_texte(), force=True)
			return
		if not self.Pret and not self.Erreur and maintenant - self._t_non_pret > self.DELAI_CHARGEMENT:
			self.Arrete('chargement trop long')
			self.Erreur = 'chargement du modèle trop long (plus de %d s)' % int(self.DELAI_CHARGEMENT)
			self._ecrire_etat(self._etat_texte(), force=True)

	def _VerifierEffacements(self):
		"""Les Δ et l'image figée ne survivent pas à un changement de situation."""
		f = self._fige
		if f is None:
			return
		app = self._app()
		cap, rep = app.op('capture'), app.op('reperes_direct').ext.ReperesExt
		w = app.op('worker_ia').ext.WorkerExt
		cons = app.op('consentement').ext.ConsentExt
		raison = ''
		if cap.par.Source.eval() != f['source'] or cap.par.Portrait.eval() != f['portrait']:
			raison = 'changement de source'
		elif cons.AgeDeclare() != f['age']:
			raison = 'changement d\'âge'
		elif not cap.EstTest() and not cons.Session:
			raison = 'consentement retiré'
		elif w.Gen != f['gen_reperes'] or not w.Vivant():
			raison = 'worker de repères arrêté ou redémarré'
		elif self.Gen != f['gen_fran'] or not self.Vivant():
			raison = 'worker FRAN arrêté ou redémarré'
		elif int(rep.NbVisages) >= 2 or int(rep.NbVisagesAffiches) >= 2:
			raison = 'plusieurs visages'
		elif rep.Piste != f['piste']:
			# Revue J8 : résultat « aucun visage », saut ou coupure du suivi depuis l'image figée. Le visage suivi
			# peut être celui d'une autre personne : le Δ, calculé sur la première, ne lui est jamais posé.
			raison = 'suivi du visage interrompu'
		else:
			# Repères seulement périmés (worker de repères en retard, aucune rupture) : tolérance de Perte s.
			t = time.perf_counter()
			if rep.Present:
				self._t_absent = None
			elif self._t_absent is None:
				self._t_absent = t
			elif t - self._t_absent >= float(self.ownerComp.par.Perte.eval()):
				raison = 'visage perdu'
		if raison:
			self.Purge(raison)
			self._ecrire_etat(self._etat_texte(), force=True)

	# -- poids de la trame (appelé par Mode2Ext.Reglages, une fois par trame) --------------------------------
	def Poids(self, trame, s, actif_r2):
		"""{'actif', 'w1', 'w2', 'gain', 'ans', 'dil', 'sigma'} pour la trame (aucune coordonnée)."""
		if self._t_trame == trame and self._poids is not None:
			return self._poids
		self._t_trame = trame
		lib = self.Lib()
		app = self._app()
		rep = app.op('reperes_direct').ext.ReperesExt
		p, q = self.ownerComp.par, self._m2().par
		maintenant = float(absTime.seconds)
		dt = 0.0 if getattr(self, '_t_gain', None) is None else min(max(maintenant - self._t_gain, 0.0), 0.25)
		self._t_gain = maintenant
		f = self._fige
		actif = bool(self.AUnDelta() and f.get('ms') is not None and actif_r2 and q.Franactive.eval()
			and q.Franacquitte.eval() and rep.Present and rep.Affiche is not None and int(rep.NbVisagesAffiches) <= 1
			and self.Vivant() and not self.EnSauvegarde)
		out = {'actif': 0.0, 'w1': 0.0, 'w2': 0.0, 'gain': 0.0, 'ans': 0.0, 'dil': 0.0, 'sigma': 1.0, 'vitesse': 0.0}
		# Vitesse des 5 points d'alignement entre deux résultats (repères bruts, px par trame à 60 Hz) ; seulement
		# quand un Δ existe (sinon aucune copie des repères n'est gardée ici).
		if rep.Present and rep.Brut is not None and self.AUnDelta():
			if self._prec is None or self._prec[0] != rep.Image:
				if self._prec is not None and rep.Image > self._prec[0]:
					self._vitesse = lib.vitesse_5_points(self._prec[1], rep.Brut, rep.Image - self._prec[0])
				self._prec = (rep.Image, np.asarray(rep.Brut, np.float64).copy())
		else:
			self._prec = None
			self._vitesse = 0.0
		vitesse = float(self._vitesse)
		if actif:
			pose = lib.pose_depuis_matrice(getattr(rep, 'MatriceAffichee', None))
			fp = f.get('pose')
			if pose is not None and fp is not None:
				g = lib.gain_direct(pose[0] - fp[0], pose[1] - fp[1], vitesse,
					pose=(float(p.Poseplein.eval()), float(p.Posenul.eval())),
					vitesse=(float(p.Vitessedebut.eval()), float(p.Vitessefin.eval())),
					plancher_vitesse=float(p.Plancher.eval()))
			else:
				g = 0.0
			tau = float(p.Lissagegain.eval())
			if tau > 0.0 and dt > 0.0:
				self._gain += (g - self._gain) * (1.0 - np.exp(-dt / tau))
			else:
				self._gain = g
			w1, w2 = lib.poids_images_cles(s)
			dil, sigma = lib.echelle_bouche(rep.Affiche)
			out.update({'actif': 1.0, 'w1': w1 * self._gain, 'w2': w2 * self._gain, 'gain': self._gain,
				'ans': lib.ans_affiches(f['age'], s), 'dil': dil, 'sigma': sigma})
		else:
			self._gain = 0.0          # retouche suspendue ou option coupée : la reprise repart en fondu
		out['vitesse'] = vitesse
		self._poids = out
		return out

	def Sommets(self):
		"""Repères affichés (478 × 3 : x, y px y vers le HAUT, z px) pour le rendu, ou None."""
		rep = self._app().op('reperes_direct').ext.ReperesExt
		lm = rep.Affiche
		if lm is None or not rep.Present:
			return None
		out = np.empty((478, 3), np.float64)
		out[:, 0] = lm[:478, 0]
		out[:, 1] = COTE - lm[:478, 1]
		out[:, 2] = lm[:478, 2]
		return out

	# -- état lisible ---------------------------------------------------------------------------------------------
	def _etat_texte(self):
		p = self._m2().par
		if not p.Franactive.eval():
			return 'désactivé'
		if not p.Franacquitte.eval():
			return "acquittement requis : lisez l'avertissement et cochez la case"
		if self.Erreur:
			return 'erreur : %s' % self.Erreur
		if not self.Vivant() or not self.Pret:
			return self._texte_chargement()
		d = self._demande
		if d is not None:
			return 'calcul en cours (%s s)…' % ('%.1f' % (time.perf_counter() - d['t0'])).replace('.', ',')
		if self._capture > 0:
			return "capture de l'image…"
		if self._message is not None and time.perf_counter() - self._message[1] < self.DUREE_MESSAGE:
			return self._message[0]      # refus ou erreur récents : gardés à l'écran (vérification J8 : 0,25 s)
		if self.AUnDelta() and self._fige.get('ms') is not None:
			return self.Lib().texte_pret(self._fige['age'], self._fige['ks'], self._fige['ms'])
		ok, code, texte = self.Regle()
		if self.DerniereRaison and self.DerniereRaison not in ('initialisation', 'arrêt'):
			return '%s (Δ effacé : %s)' % (texte, self.DerniereRaison)
		return texte

	def _texte_chargement(self):
		"""« chargement du modèle… (≈ 8 s) » selon l'exécution choisie (défaut CPU × 3 ; GPU ≈ 2 s)."""
		p = self.ownerComp.par
		return self.Lib().texte_chargement(p.Fournisseur.eval(), p.Paralleles.eval())

	def _Signaler(self, texte):
		"""Refus ou erreur : affiché tout de suite et gardé DUREE_MESSAGE s (sauf calcul ou capture en cours)."""
		self._message = (texte, time.perf_counter())
		self._ecrire_etat(texte, force=True)

	def _ecrire_etat(self, texte, force=False):
		"""Publie l'état (propriété dépendable + paramètre en lecture seule Franetat) au plus 4 fois/s."""
		self._t_etat = time.perf_counter()
		if texte != self.Etat:
			self.Etat = texte
		par = self._m2().par.Franetat
		if par.eval() != texte and not self.EnSauvegarde:
			par.val = texte

	def EtatCourt(self):
		"""Pour la ligne d'état de ecran_direct."""
		t = self.Etat
		return t if len(t) <= 48 else t[:47] + '…'

	# -- sauvegarde (appelé par Mode2Ext.AvantSauvegarde / ApresSauvegarde) --------------------------------
	def AvantSauvegarde(self):
		self.EnSauvegarde = True
		self.ownerComp.op('canal').par.clear.pulse()

	def ApresSauvegarde(self):
		self.EnSauvegarde = False

	# -- vérification de parité (source TEST seulement, p03 / p05 ; asynchrone, plusieurs trames) -----------------
	_verif = None

	def VerifieParite(self, forces=(1.0, 2.0), attente=90):
		"""À l'image figée (source TEST immobile), compare le résultat transporté (sortie « ajout », flottant)
		à A_k = F + Δ_k du worker (Δ ramené dans l'image par le worker, contrôle FRV1). Résultat dans
		ResultatParite() : écart moyen / p99 / max en niveaux dans le visage, pour chaque force.
		Conditions : source TEST, p03 ou p05, option + acquittement, worker FRAN prêt."""
		cap = self._app().op('capture')
		if not cap.EstTest():
			raise RuntimeError('vérification réservée à la source TEST')
		self._verif = {'etape': 'calcul', 'forces': list(forces), 'attente': int(attente), 'resultats': {}, 'n': 0}
		self.ResultatVerif = None
		return self.Calculer(controle=True)

	def _PasVerification(self):
		v = self._verif
		m2 = self._m2()
		if v['etape'] == 'calcul':
			if self._demande is None and self._capture <= 0:
				if not self.AUnDelta() or len(self._controle) < 2 or self._image_controle is None:
					self.ResultatVerif = {'erreur': 'pas de Δ de contrôle (%s)' % self.Etat}
					self._verif = None
					return
				v['sauve'] = (bool(m2.par.Lecture.eval()), float(m2.par.Force.eval()))
				v['etape'] = 'lecture'
				v['i'] = 0
				# Lecture coupée d'abord : le Parameter Execute DAT « suivi_lecture » recopie alors la force
				# affichée dans Force (piège J8) ; la force de mesure n'est posée qu'à la trame suivante.
				m2.par.Lecture = False
			return
		if v['etape'] == 'lecture':
			m2.par.Force = v['forces'][0]
			v['n'] = v['attente']
			v['etape'] = 'force'
			return
		if v['etape'] == 'force':
			v['n'] -= 1
			if v['n'] > 0:
				return
			s = v['forces'][v['i']]
			out = self.ownerComp.op('ajout').numpyArray()                 # (768, 768, 4) float32, ligne 0 = bas
			sortie = out[::-1, :, :3].astype(np.float64)
			rgb, lm = self._image_controle
			F = rgb.astype(np.float64) / 255.0
			w1, w2 = self.Lib().poids_images_cles(s)
			pw = self._poids or {}
			gain = float(pw.get('gain', 0.0))
			A = np.clip(F + gain * (w1 * self._controle[1] + w2 * self._controle[2]), 0.0, 1.0)
			# Visage : intérieur de l'ovale des repères figés, sans la bouche (masquée en direct aussi).
			import cv2
			ov = np.zeros((COTE, COTE), np.uint8)
			ovale = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152,
				148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
			cv2.fillPoly(ov, [np.round((lm[ovale, :2] - 0.5) * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
			b = np.zeros((COTE, COTE), np.uint8)
			cv2.fillPoly(b, [np.round((lm[list(self.Lib().BOUCHE_INTERIEUR), :2] - 0.5) * 16).astype(np.int32)], 1, shift=4)
			dil, sig = self.Lib().echelle_bouche(lm)
			b = cv2.dilate(b, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(dil + 3 * sig) + 1,) * 2))
			visage = (ov > 0) & (b == 0)
			hors = ~(ov > 0)
			hors[:12, :200] = False               # marqueur de trame de la source TEST (change à chaque trame)
			e = np.abs(sortie - A)[visage] * 255.0
			e_hors = np.abs(sortie - F)[hors] * 255.0
			d_ref = np.abs(A - F)[visage] * 255.0
			rep = self._app().op('reperes_direct').ext.ReperesExt
			ecart_reperes = float(np.linalg.norm(np.asarray(rep.Affiche)[:, :2] - lm[:, :2], axis=1).max()) if rep.Affiche is not None else None
			v['resultats'][s] = {'gain': round(gain, 4), 'moyenne': round(float(e.mean()), 4), 'p99': round(float(np.percentile(e, 99)), 3),
				'max': round(float(e.max()), 2), 'effet_moyen': round(float(d_ref.mean()), 4), 'pixels_visage': int(visage.sum()),
				'hors_visage_max': round(float(e_hors.max()), 4) if e_hors.size else None,
				'ecart_reperes_max_px': None if ecart_reperes is None else round(ecart_reperes, 3)}
			v['i'] += 1
			if v['i'] < len(v['forces']):
				m2.par.Force = v['forces'][v['i']]
				v['n'] = v['attente']
				return
			m2.par.Lecture, m2.par.Force = v['sauve']
			self.ResultatVerif = dict(v['resultats'])
			self._verif = None          # Δ de contrôle gardés pour VerifieTransport (effacés par Purge)

	ResultatVerif = None

	# -- erreur de transport en mouvement (source TEST : le mouvement synthétique exact est la vérité) ------------
	_vt = None

	def VerifieTransport(self, n=120, force=1.0):
		"""Après VerifieParite (Δ de contrôle en mémoire), pendant n trames : écart entre la sortie « ajout » et
		la vérité « entrée + Δ figé déplacé par la similitude EXACTE du mouvement synthétique » (même gain que
		le direct), dans le visage (ovale courant, bouche exclue). Lectures GPU à chaque trame : mesure
		seulement (la cadence baisse pendant la mesure). Résultat : ResultatTransport()."""
		if not self._controle or self._image_controle is None or self._fige is None:
			raise RuntimeError('lancer VerifieParite() d\'abord (Δ de contrôle)')
		m2 = self._m2()
		self._vt = {'reste': int(n), 'force': float(force), 'trames': [], 'sauve': (bool(m2.par.Lecture.eval()), float(m2.par.Force.eval())),
			'etape': 'lecture'}
		m2.par.Lecture = False
		return True

	def _PasTransport(self):
		v = self._vt
		m2 = self._m2()
		if v['etape'] == 'lecture':
			m2.par.Force = v['force']
			v['etape'] = 'mesure'
			v['attente'] = 30
			return
		if v['attente'] > 0:
			v['attente'] -= 1
			return
		if not self._controle or self._fige is None:          # Δ effacé pendant la mesure : abandon
			m2.par.Lecture, m2.par.Force = v['sauve']
			self.ResultatTransportBrut = list(v['trames']) + [{'actif': False, 'abandon': self.DerniereRaison}]
			self._vt = None
			return
		import cv2
		app = self._app()
		cap = app.op('capture')
		rep = app.op('reperes_direct').ext.ReperesExt
		pw = self._poids or {}
		if not rep.Present or rep.Affiche is None or pw.get('actif', 0.0) < 0.5:
			v['trames'].append({'actif': False})
		else:
			sortie = self.ownerComp.op('ajout').numpyArray()[::-1, :, :3].astype(np.float64)
			base = self._m2().op('entree').numpyArray()[::-1, :, :3].astype(np.float64)
			f, g = int(self._fige['image']), int(rep.ImageAffichee)

			def M(trame):
				tx, ty, th, s = self._fige['mouvement'] if trame == f else cap.Mouvement(trame)
				c = COTE / 2.0
				R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]]) * s
				return np.hstack([R, (np.array([c, c]) - R @ np.array([c, c]) + np.array([tx, ty]))[:, None]])

			def compose(A, B):          # A ∘ B (affines 2 × 3)
				return np.hstack([A[:, :2] @ B[:, :2], (A[:, :2] @ B[:, 2] + A[:, 2])[:, None]])

			Mg = M(g)
			Mg_inv = cv2.invertAffineTransform(Mg)
			A = compose(M(f), Mg_inv)       # pixels de l'image g → pixels de l'image figée f
			Acv = np.hstack([A[:, :2], (A[:, 2] + A[:, :2] @ np.array([0.5, 0.5]) - 0.5)[:, None]])
			D = {k: cv2.warpAffine(self._controle[k].astype(np.float32), Acv, (COTE, COTE), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
				borderMode=cv2.BORDER_CONSTANT, borderValue=0) for k in (1, 2)}
			w1, w2 = pw['w1'], pw['w2']       # gain compris
			vrai = np.clip(base + w1 * D[1] + w2 * D[2], 0.0, 1.0)
			lm = np.asarray(rep.Affiche, np.float64)
			ovale = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152,
				148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
			ov = np.zeros((COTE, COTE), np.uint8)
			cv2.fillPoly(ov, [np.round((lm[ovale, :2] - 0.5) * 16).astype(np.int32)], 1, shift=4)
			b = np.zeros((COTE, COTE), np.uint8)
			cv2.fillPoly(b, [np.round((lm[list(self.Lib().BOUCHE_INTERIEUR), :2] - 0.5) * 16).astype(np.int32)], 1, shift=4)
			dil, sig = self.Lib().echelle_bouche(lm)
			b = cv2.dilate(b, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(dil + 3 * sig) + 1,) * 2))
			visage = (ov > 0) & (b == 0)
			e = np.abs(sortie - vrai)[visage] * 255.0
			effet = np.abs(vrai - base)[visage] * 255.0
			verites = cap.Verites(g)
			ecart = float(np.linalg.norm(lm[:, :2] - verites[0][:, :2], axis=1).mean())
			v['trames'].append({'actif': True, 'moyenne': float(e.mean()), 'p99': float(np.percentile(e, 99)), 'max': float(e.max()),
				'effet': float(effet.mean()), 'gain': float(pw['gain']), 'vitesse': float(pw.get('vitesse', 0.0)), 'ecart_reperes': ecart})
		v['reste'] -= 1
		if v['reste'] <= 0:
			m2.par.Lecture, m2.par.Force = v['sauve']
			self.ResultatTransportBrut = list(v['trames'])
			self._vt = None

	ResultatTransportBrut = None

	# -- performance (mesure seulement : intervalles de trame, GPU par opérateur, repères par seconde) ------------
	_perf = None
	OPS_PERF = ('fran/rendu_delta', 'fran/ajout', 'fran/delta1', 'fran/delta2', 'fran/sommets', 'fran/reglages',
		'masques', 'lab', 'retouche', 'deformation', 'flou_h', 'flou_v')

	def MesurePerf(self, n=600):
		"""Pendant n trames, en fin de trame : intervalle depuis la trame précédente, calcul FRAN en cours ou non,
		temps GPU et CPU des opérateurs du mode 2 et du rajeunissement, résultats de repères reçus. Aucune image
		lue, aucune coordonnée. Résultat : ResultatPerf()."""
		self._perf = {'reste': int(n), 'trames': [], 't': None}

	def _PasPerf(self):
		v = self._perf
		t = time.perf_counter()
		m2 = self._m2()
		rep = self._app().op('reperes_direct').ext.ReperesExt
		# Résultats de repères reçus depuis la trame précédente (horodatages perf_counter de ReperesExt).
		nouveaux = 0 if v['t'] is None else sum(1 for h in rep.Journal['resultats'][-16:] if h > v['t'])
		d = {'dt': None if v['t'] is None else (t - v['t']) * 1000.0, 'calcul': self._demande is not None,
			'actif': bool(self._poids and self._poids.get('actif', 0.0) > 0.5), 'nouveaux_resultats': nouveaux, 't': t}
		gpu, cpu = {}, {}
		for chemin in self.OPS_PERF:
			o = m2.op(chemin)
			if o is not None and o.cookedThisFrame:
				gpu[chemin] = o.gpuCookTime
				cpu[chemin] = o.cpuCookTime
		d['gpu'], d['cpu'] = gpu, cpu
		v['trames'].append(d)
		v['t'] = t
		v['reste'] -= 1
		if v['reste'] <= 0:
			self.ResultatPerfBrut = v['trames']
			self._perf = None

	ResultatPerfBrut = None

	def ResultatPerf(self, pendant_calcul=None):
		"""Résumé : i/s, intervalles p50/p95/max, trames > 33 ms, GPU par opérateur, résultats de repères par
		seconde (tous, ou seulement pendant / hors d'un calcul FRAN selon pendant_calcul)."""
		tr = [x for x in (self.ResultatPerfBrut or []) if x['dt'] is not None]
		if pendant_calcul is not None:
			tr = [x for x in tr if x['calcul'] == pendant_calcul]
		if len(tr) < 3:
			return {'trames': len(tr)}
		dt = np.array([x['dt'] for x in tr])
		q = lambda a, p: round(float(np.percentile(a, p)), 3)
		duree = sum(dt) / 1000.0
		nb_resultats = sum(x['nouveaux_resultats'] for x in tr)
		gpu = {}
		for chemin in self.OPS_PERF:
			vals = [x['gpu'][chemin] for x in tr if chemin in x['gpu']]
			if vals:
				gpu[chemin] = {'p50': q(vals, 50), 'p95': q(vals, 95), 'n': len(vals)}
		return {'trames': len(tr), 'ips': round(len(tr) / duree, 2), 'dt_p50': q(dt, 50), 'dt_p95': q(dt, 95), 'dt_max': round(float(dt.max()), 2),
			'trames_sup_33ms': int((dt > 33.4).sum()), 'trames_sup_20ms': int((dt > 20.0).sum()), 'fran_actif': sum(x['actif'] for x in tr),
			'resultats_reperes_par_s': round(nb_resultats / max(duree, 1e-6), 2), 'gpu_ms': gpu}

	def ResultatTransport(self):
		t = [x for x in (self.ResultatTransportBrut or []) if x.get('actif')]
		if not t:
			return {'trames': 0}
		q = lambda cle, p: round(float(np.percentile([x[cle] for x in t], p)), 3)
		return {'trames': len(t), 'inactives': len(self.ResultatTransportBrut) - len(t),
			'moyenne_p50': q('moyenne', 50), 'moyenne_p95': q('moyenne', 95), 'moyenne_max': q('moyenne', 100),
			'p99_p50': q('p99', 50), 'max_max': q('max', 100), 'effet_p50': q('effet', 50), 'gain_p50': q('gain', 50),
			'gain_min': q('gain', 0), 'vitesse_p50': q('vitesse', 50), 'vitesse_p95': q('vitesse', 95),
			'ecart_reperes_p50': q('ecart_reperes', 50), 'ecart_reperes_p95': q('ecart_reperes', 95)}
