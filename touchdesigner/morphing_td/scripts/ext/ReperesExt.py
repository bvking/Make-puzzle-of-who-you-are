"""ReperesExt : repères en direct, lissés et calés sur l'image, COMP « reperes_direct » (parentshortcut Reperes).

Entrée : Nouveaux(...) appelé par worker_ia à chaque résultat (image n° F de la source).
Sorties (attributs Python, jamais sauvegardés ; rien dans un DAT ni dans un paramètre) :
  Brut        478 × 3 pixels de l'image 768 (y vers le bas, z × 768), image F
  Lisse       idem, filtré dans le temps (filtre « One-Euro », paramètres de la page Lissage)
  Blendshapes dict nom → score (52), Matrice 4 × 4, Image = F, Present
  Affiche     repères retenus pour la trame en cours (Lisse ou Brut), ImageAffichee = leur image F
Calage de latence : à chaque début de trame, Fige() retient le dernier résultat ; la Cache TOP
« memoire » montre alors l'image F exacte (index −(trame courante − F)) : le visage affiché et ses
repères viennent de la même image (spec §5.3 : latence ≥ 3 trames, compensée par un Cache TOP).
Mesures (source TEST seulement, vérité connue) : écart aux repères attendus, brut et lissé, calé
(sur l'image F) et non calé (sur l'image courante), latence en ms et en trames.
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
		self.Purge()

	def Purge(self):
		"""Efface toutes les données de visage en mémoire."""
		self.Brut = self.Lisse = self.Affiche = None
		self.Blendshapes = {}
		self.BlendshapesAffiches = {}
		self.Matrice = None
		self.Image = self.ImageAffichee = -1
		self.Present = False
		# Cache TOP « memoire » : non vidée ici (essai du 28/11 : un reset la laisse vide ~14 trames,
		# calage faux et image noire au changement de portrait) ; avec alwayscook, ses 16 images sont
		# remplacées en 16 trames (0,27 s), en mémoire GPU seulement, et ne sont plus affichées.
		self._filtre = UnEuro()
		self._nouveau = False
		self.Journal = {'latence_ms': [], 'latence_trames': [], 'ms_calcul': [], 'ms_attente': [],
			'ecart_brut': [], 'ecart_lisse': [], 'ecart_non_cale': [], 'ecart_brut_non_cale': [],
			'resultats': [], 'sans_visage': 0}
		self.Version += 1

	def Nouveaux(self, ident, n, donnees, latence_ms, ms_calcul, ms_attente):
		"""Un résultat du worker pour l'image n° ident (numéro de trame absTime.frame)."""
		j = self.Journal
		maintenant = int(absTime.frame)
		j['resultats'] = (j['resultats'] + [time.perf_counter()])[-600:]
		if not n:
			self.Present = False
			j['sans_visage'] += 1
			return
		p = self.ownerComp.par
		pts = donnees[:N * 3].reshape(N, 3).astype(np.float64) * self.COTE
		t = ident / float(project.cookRate)
		lisse = self._filtre(pts, t, float(p.Mincutoff.eval()), float(p.Beta.eval()), float(p.Dcutoff.eval()))
		noms = self.ownerComp.parent().op('worker_ia').ext.WorkerExt.Blendshapes
		self.Brut, self.Lisse = pts, lisse
		self.Blendshapes = dict(zip(noms, donnees[N * 3:N * 3 + NB].tolist()))
		self.Matrice = donnees[N * 3 + NB:N * 3 + NB + 16].reshape(4, 4).astype(np.float64)
		self.Image = ident
		self.Present = True
		self._nouveau = True
		garde = lambda cle, v: j.__setitem__(cle, (j[cle] + [v])[-600:])
		if latence_ms is not None:
			garde('latence_ms', latence_ms)
		garde('latence_trames', maintenant - ident)
		garde('ms_calcul', ms_calcul)
		garde('ms_attente', ms_attente)
		capture = self.ownerComp.parent().op('capture')
		if capture.EstTest():
			# Vérité terrain : repères figés passés par le mouvement synthétique de l'image F.
			vrai = capture.VeriteReperes(ident)
			vrai_maintenant = capture.VeriteReperes(maintenant)
			e = lambda a, b: float(np.linalg.norm(a[:, :2] - b[:, :2], axis=1).mean())
			garde('ecart_brut', e(pts, vrai))
			garde('ecart_lisse', e(lisse, vrai))
			garde('ecart_non_cale', e(lisse, vrai_maintenant))
			garde('ecart_brut_non_cale', e(pts, vrai_maintenant))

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
		if not self._nouveau:
			return
		self._nouveau = False
		self.Affiche = self.Lisse if self.ownerComp.par.Lissage.eval() else self.Brut
		self.ImageAffichee = self.Image
		# Mode 2 (mode2_embellir) : les blendshapes de la même image que les repères affichés.
		self.BlendshapesAffiches = dict(self.Blendshapes)
		self.Version += 1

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
		out = {'resultats_par_s': round(hz, 2) if hz else None, 'sans_visage': j['sans_visage']}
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
			self.Journal[cle] = 0 if cle == 'sans_visage' else []
