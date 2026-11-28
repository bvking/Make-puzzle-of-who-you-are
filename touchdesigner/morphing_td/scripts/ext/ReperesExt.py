"""ReperesExt : repères en direct, lissés et calés sur l'image, COMP « reperes_direct » (parentshortcut Reperes).

Entrée : Nouveaux(...) appelé par worker_ia à chaque résultat (image n° F de la source).
Sorties (attributs Python, jamais sauvegardés ; rien dans un DAT ni dans un paramètre) :
  Brut        478 × 3 pixels de l'image 768 (y vers le bas, z × 768), image F
  Lisse       idem, filtré dans le temps (filtre « One-Euro », paramètres de la page Lissage)
  Blendshapes dict nom → score (52), Matrice 4 × 4, Image = F, Present
  NbVisages   nombre de visages vus par le worker (0, 1 ou 2 : il en cherche 2, spec §4.4)
  Fiable, RaisonGarde, MesuresGarde : verdict de la garde des repères (J8, module garde_reperes)
  Affiche     repères retenus pour la trame en cours (Lisse ou Brut), ImageAffichee = leur image F,
              avec FiableAffiche, RaisonAffichee, NbVisagesAffiches, PisteAffichee (même image)
  Piste       compteur de ruptures du suivi (revue J8 : « aucun visage », plusieurs visages, saut,
              coupure, purge) ; un nombre seulement. FRAN efface son Δ dès qu'il change.
Calage de latence : à chaque début de trame, Fige() retient le dernier résultat ; la Cache TOP
« memoire » montre alors l'image F exacte (index −(trame courante − F)) : le visage affiché et ses
repères viennent de la même image (spec §5.3 : latence ≥ 3 trames, compensée par un Cache TOP).

Garde (J8) : la retouche (mode 2, rajeunissement) ne se pose que si FiableAffiche est vrai. Elle est
suspendue quand le worker voit plusieurs visages, quand le visage est trop petit, quand l'ovale
déborde du cadre (visage partiel au bord : la vérification J7 a mesuré jusqu'à 436 px d'erreur), quand
les repères sautent d'un résultat à l'autre, et pendant la reprise qui suit. EtatGarde() en donne
l'état (aucune coordonnée). Un résultat refusé repart d'un filtre One-Euro neuf : le lissage ne
mélange jamais des repères refusés à des repères fiables.
Mesures (source TEST seulement, vérité connue) : écart aux repères attendus, brut et lissé, calé
(sur l'image F) et non calé (sur l'image courante), latence en ms et en trames ; journal de la garde.
Purge() efface tout (retrait du consentement, changement de source, sauvegarde).
"""
import bisect
import math
import time

import numpy as np
import TDFunctions as TDF

N, NB = 478, 52


class UnEuro:
	"""Filtre One-Euro vectoriel (Casiez et al., 2012), une coupure par coordonnée."""

	def __init__(self):
		self.x = None
		self.dx = None
		self.t = None

	@staticmethod
	def _alpha(dt, fc):
		tau = 1.0 / (2.0 * math.pi * fc)
		return 1.0 / (1.0 + tau / dt)

	def __call__(self, x, t, mincutoff, beta, dcutoff):
		if self.x is None or t <= self.t:
			self.x, self.dx, self.t = x.copy(), np.zeros_like(x), t
			return x.copy()
		dt = t - self.t
		dx = (x - self.x) / dt
		ad = self._alpha(dt, dcutoff)
		dxh = ad * dx + (1.0 - ad) * self.dx
		fc = mincutoff + beta * np.abs(dxh)
		tau = 1.0 / (2.0 * math.pi * fc)
		a = 1.0 / (1.0 + tau / dt)
		xh = a * x + (1.0 - a) * self.x
		self.x, self.dx, self.t = xh, dxh, t
		return xh.copy()


class ReperesExt:

	COTE = 768

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		TDF.createProperty(self, 'Version', value=0, dependable=True, readOnly=False)
		# Trames réellement calculées (une image par trame dans la Cache TOP « memoire », alwayscook) :
		# numéros de trame seulement, aucune donnée de visage. Tenu par Fige(), lu par Decalage().
		self._trames = []
		self._jg = None        # journal de la garde, par résultat (mesures seulement, source TEST)
		self._vg = None        # vérification de la garde, par trame affichée (source TEST)
		# Piste (revue J8) : compteur qui change à chaque rupture du suivi (résultat « aucun visage »,
		# plusieurs visages, saut, coupure, purge). Un nombre seulement, aucune donnée de visage. Le
		# rajeunissement FRAN retient la piste de son image figée et efface son Δ dès qu'elle change.
		self.Piste = 0
		self.Purge()

	def Lib(self):
		"""Module pur de la garde (Text DAT synchronisé garde_reperes)."""
		return self.ownerComp.op('garde_reperes').module

	def Purge(self):
		"""Efface toutes les données de visage en mémoire."""
		self.Brut = self.Lisse = self.Affiche = None
		self.Blendshapes = {}
		self.BlendshapesAffiches = {}
		self.Matrice = None
		self.MatriceAffichee = None   # matrice 4 × 4 de l'image affichée (garde de pose du rajeunissement, J8)
		self.Image = self.ImageAffichee = -1
		self.Present = False
		self.NbVisages = self.NbVisagesAffiches = 0
		self.Fiable = self.FiableAffiche = False
		self.RaisonGarde = self.RaisonAffichee = 'aucun visage'
		self.MesuresGarde = {}
		self.Piste += 1                     # tout est oublié : le prochain visage commence une piste
		self._piste_brut = self.PisteAffichee = self.Piste
		self._garde = self.Lib().Garde()    # dernier résultat brut seulement, en mémoire
		# Cache TOP « memoire » : non vidée ici (essai du 28/11 : un reset la laisse vide ~14 trames,
		# calage faux et image noire au changement de portrait) ; avec alwayscook, ses 16 images sont
		# remplacées en 16 trames (0,27 s), en mémoire GPU seulement, et ne sont plus affichées.
		self._filtre = UnEuro()
		self._nouveau = False
		self.Journal = {'latence_ms': [], 'latence_trames': [], 'ms_calcul': [], 'ms_attente': [],
			'ecart_brut': [], 'ecart_lisse': [], 'ecart_non_cale': [], 'ecart_brut_non_cale': [],
			'resultats': [], 'sans_visage': 0, 'plusieurs_visages': 0}
		self.Version += 1

	def ReglagesGarde(self):
		p = self.ownerComp.par
		return {'actif': bool(p.Garde.eval()), 'marge': float(p.Gardemarge.eval()), 'saut': float(p.Gardesaut.eval()),
			'deformation': float(p.Gardedeformation.eval()), 'taille': float(p.Gardetaille.eval()),
			'roulis': float(p.Garderoulis.eval()), 'stable': int(p.Gardestable.eval()),
			'nouveau': int(p.Gardenouveau.eval()), 'ecart_trames': int(self.ownerComp.op('memoire').par.cachesize.eval())}

	def Nouveaux(self, ident, n, donnees, latence_ms, ms_calcul, ms_attente):
		"""Un résultat du worker pour l'image n° ident (numéro de trame absTime.frame) ; n = nombre de
		visages vus (les données sont celles du visage principal, le plus grand)."""
		j = self.Journal
		maintenant = int(absTime.frame)
		j['resultats'] = (j['resultats'] + [time.perf_counter()])[-600:]
		self.NbVisages = int(n)
		if not n:
			self.Present = False
			self.Fiable, self.RaisonGarde, self.MesuresGarde = False, 'aucun visage', {}
			self._garde.Perdu()
			self.Piste += 1                 # visage perdu : le suivant peut être une autre personne
			self._filtre = UnEuro()
			j['sans_visage'] += 1
			self._JournalGarde(ident, 0, None, None, None)
			return
		if n >= 2:
			j['plusieurs_visages'] += 1
		p = self.ownerComp.par
		pts = donnees[:N * 3].reshape(N, 3).astype(np.float64) * self.COTE
		fiable, raison, mes = self._garde.Evaluer(pts, ident, n, self.COTE, self.ReglagesGarde())
		if self._garde.Rupture:
			self.Piste += 1                 # suivi rompu (coupure, saut, plusieurs visages) : nouvelle piste
		self._piste_brut = self.Piste
		if not fiable:
			# Résultat refusé : le lissage repart de zéro (il ne mélange jamais repères refusés et fiables).
			self._filtre = UnEuro()
		t = ident / float(project.cookRate)
		lisse = self._filtre(pts, t, float(p.Mincutoff.eval()), float(p.Beta.eval()), float(p.Dcutoff.eval()))
		noms = self.ownerComp.parent().op('worker_ia').ext.WorkerExt.Blendshapes
		self.Brut, self.Lisse = pts, lisse
		self.Blendshapes = dict(zip(noms, donnees[N * 3:N * 3 + NB].tolist()))
		self.Matrice = donnees[N * 3 + NB:N * 3 + NB + 16].reshape(4, 4).astype(np.float64)
		self.Image = ident
		self.Present = True
		self.Fiable, self.RaisonGarde, self.MesuresGarde = fiable, raison, mes
		self._nouveau = True
		garde = lambda cle, v: j.__setitem__(cle, (j[cle] + [v])[-600:])
		if latence_ms is not None:
			garde('latence_ms', latence_ms)
		garde('latence_trames', maintenant - ident)
		garde('ms_calcul', ms_calcul)
		garde('ms_attente', ms_attente)
		capture = self.ownerComp.parent().op('capture')
		ecarts = None
		if capture.EstTest():
			# Vérité terrain : repères figés passés par le mouvement synthétique de l'image F (deux
			# visages : le plus proche des deux).
			e = lambda a, b: float(np.linalg.norm(a[:, :2] - b[:, :2], axis=1).mean())
			vrais = capture.Verites(ident)
			vrais_maintenant = capture.Verites(maintenant)
			ecarts = (min(e(pts, v) for v in vrais), min(e(lisse, v) for v in vrais))
			garde('ecart_brut', ecarts[0])
			garde('ecart_lisse', ecarts[1])
			garde('ecart_non_cale', min(e(lisse, v) for v in vrais_maintenant))
			garde('ecart_brut_non_cale', min(e(pts, v) for v in vrais_maintenant))
		self._JournalGarde(ident, n, fiable, raison, mes, ecarts)

	def Fige(self):
		"""Début de trame : retient le dernier résultat pour toute la trame (points + Cache TOP).
		Tient aussi l'historique des trames calculées (calage exact même quand des trames sautent).
		Repères périmés : sans résultat depuis plus de cachesize − 1 trames (worker arrêté, figé ou
		en redémarrage), la Cache TOP ne peut plus montrer l'image des repères ; Present passe à faux
		et le mode 2 rend l'image exacte (vérification 28/11 : sans cette règle, un redémarrage du
		worker laissait 44 trames de repères périmés, à 20,8 px de l'image affichée)."""
		f = int(absTime.frame)
		h = self._trames
		if not h or h[-1] != f:
			h.append(f)
			del h[:-64]
		if self.Present and self.Image >= 0 and f - self.Image > int(self.ownerComp.op('memoire').par.cachesize.eval()) - 1:
			self.Present = False
			self.Version += 1
		if not self.Present:
			self.FiableAffiche, self.RaisonAffichee = False, 'aucun visage'
			self.NbVisagesAffiches = self.NbVisages
		if not self._nouveau:
			return
		self._nouveau = False
		self.Affiche = self.Lisse if self.ownerComp.par.Lissage.eval() else self.Brut
		self.ImageAffichee = self.Image
		# Mode 2 (mode2_embellir) : les blendshapes et le verdict de la garde de la même image.
		self.BlendshapesAffiches = dict(self.Blendshapes)
		self.MatriceAffichee = None if self.Matrice is None else self.Matrice.copy()   # J8 : pose (FRAN)
		self.PisteAffichee = self._piste_brut                                          # piste de cette image
		self.FiableAffiche, self.RaisonAffichee = self.Fiable, self.RaisonGarde
		self.NbVisagesAffiches = self.NbVisages
		self.Version += 1

	def EtatGarde(self):
		"""État de la garde pour l'image affichée (aucune coordonnée de visage) :
		{'fiable', 'raison', 'texte', 'nb_visages', 'image', 'present', 'mesures'}.
		Un module de retouche (mode 2, rajeunissement) ne pose rien si 'fiable' est faux."""
		lib = self.Lib()
		m = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in (self.MesuresGarde or {}).items()}
		return {'fiable': bool(self.Present and self.FiableAffiche), 'raison': self.RaisonAffichee,
			'texte': lib.texte_raison(self.RaisonAffichee), 'nb_visages': int(self.NbVisagesAffiches),
			'image': int(self.ImageAffichee), 'present': bool(self.Present), 'mesures': m}

	def Decalage(self, trame):
		"""Index de la Cache TOP « memoire » : −(trame courante − image affichée), borné.
		La trame est passée par l'expression (absTime.frame) : sans elle, TouchDesigner ne
		réévalue pas l'expression à chaque trame (mesuré : index figé, image en avance de 3–4 trames)."""
		if self.ImageAffichee < 0 or not self.Present or not self.ownerComp.par.Calage.eval():
			return 0                    # aucun visage suivi : image courante, sans retard
		taille = int(self.ownerComp.op('memoire').par.cachesize.eval())
		h = self._trames
		if h and h[-1] == int(trame):
			# Rang de l'image affichée parmi les images réellement mises en cache. Quand TouchDesigner
			# saute une trame, la différence des numéros de trame surestime ce rang (vérification
			# 28/11 : 6 % des trames décalées d'une image avec le mode 2 actif).
			k = len(h) - bisect.bisect_right(h, self.ImageAffichee)
		else:
			k = int(trame) - self.ImageAffichee
		return -min(max(k, 0), taille - 1)

	def Mesures(self):
		"""Résumé p50 / p95 des mesures récentes (aucune coordonnée de visage)."""
		def q(v, p):
			return round(float(np.percentile(v, p)), 3) if len(v) else None
		j = self.Journal
		r = j['resultats']
		hz = (len(r) - 1) / (r[-1] - r[0]) if len(r) > 2 and r[-1] > r[0] else None
		out = {'resultats_par_s': round(hz, 2) if hz else None, 'sans_visage': j['sans_visage'],
			'plusieurs_visages': j['plusieurs_visages']}
		for cle in ('latence_ms', 'latence_trames', 'ms_calcul', 'ms_attente', 'ecart_brut', 'ecart_lisse',
				'ecart_non_cale', 'ecart_brut_non_cale'):
			out[cle] = {'n': len(j[cle]), 'p50': q(j[cle], 50), 'p95': q(j[cle], 95)}
		return out

	# -- vérification du calage (source TEST, marqueur de trame actif) ---------------------------
	def VerifieCalage(self, n=120):
		"""Pendant n trames, lit en fin de trame le numéro inscrit par la source TEST dans l'image que
		montre la Cache TOP, et le compare à ImageAffichee (numéro de l'image des repères affichés)."""
		self._verif = {'reste': int(n), 'lues': 0, 'egales': 0, 'ecarts': {}}

	def FinDeTrame(self):
		self._FinDeTrameGarde()
		v = getattr(self, '_verif', None)
		if not v or v['reste'] <= 0:
			return
		v['reste'] -= 1
		capture = self.ownerComp.parent().op('capture')
		if self.ImageAffichee < 0 or not self.Present or not capture.EstTest() or not capture.par.Marqueur.eval():
			return
		img = self.ownerComp.op('memoire').numpyArray()     # test seulement (image publique)
		ligne = img[img.shape[0] - 4, :, 0]                  # rangée 0 = bas ; marqueur en haut
		lu = sum(1 << i for i in range(24) if ligne[8 * i + 4] < 0.5)
		d = lu - (self.ImageAffichee % 16777216)
		v['lues'] += 1
		v['egales'] += int(d == 0)
		v['ecarts'][d] = v['ecarts'].get(d, 0) + 1

	def ResultatCalage(self):
		return dict(getattr(self, '_verif', {}) or {})

	def RemiseAZeroMesures(self):
		for cle, v in self.Journal.items():
			self.Journal[cle] = 0 if cle in ('sans_visage', 'plusieurs_visages') else []

	# -- vérification de la garde (source TEST : la vérité du mouvement synthétique est connue) ----
	def VerifieGarde(self, n=600):
		"""Pendant n trames : journal par résultat (mesures de la garde, écart brut et lissé à la vérité)
		et, en fin de trame, écart des repères AFFICHÉS à la vérité de leur image, verdict de la garde
		et état du mode 2 (retouche posée ou non). Aucune coordonnée n'est gardée : seulement des écarts
		en pixels, des rapports et des raisons."""
		self._jg = []
		self._vg = {'reste': int(n), 'trames': []}

	def _JournalGarde(self, ident, n, fiable, raison, mes, ecarts=None):
		if self._jg is None or self._vg is None or self._vg['reste'] <= 0:
			return
		d = {'image': int(ident), 'n': int(n), 'fiable': fiable, 'raison': raison}
		for k, v in (mes or {}).items():
			d[k] = round(v, 5) if isinstance(v, float) else v
		if ecarts is not None:
			d['ecart_brut'], d['ecart_lisse'] = round(ecarts[0], 3), round(ecarts[1], 3)
		self._jg.append(d)

	def _FinDeTrameGarde(self):
		v = self._vg
		if not v or v['reste'] <= 0:
			return
		v['reste'] -= 1
		capture = self.ownerComp.parent().op('capture')
		m2 = self.ownerComp.parent().op('mode2_embellir').ext.Mode2Ext
		vals = m2._vals or {}
		t = {'trame': int(absTime.frame), 'present': bool(self.Present), 'image': int(self.ImageAffichee),
			'fiable': bool(self.FiableAffiche), 'raison': self.RaisonAffichee, 'nb': int(self.NbVisagesAffiches),
			'actif': float(vals.get('actif', 0.0)) if m2._trame == int(absTime.frame) else None}
		if self.Present and self.Affiche is not None and self.ImageAffichee >= 0 and capture.EstTest():
			err = [np.linalg.norm(self.Affiche[:, :2] - w[:, :2], axis=1) for w in capture.Verites(self.ImageAffichee)]
			k = int(np.argmin([e.mean() for e in err]))
			t['ecart'] = round(float(err[k].mean()), 3)
			t['ecart_max'] = round(float(err[k].max()), 3)
		v['trames'].append(t)

	def ResultatGarde(self):
		"""(journal par résultat, trames) de la dernière VerifieGarde()."""
		return (list(self._jg or []), list((self._vg or {}).get('trames', [])))
