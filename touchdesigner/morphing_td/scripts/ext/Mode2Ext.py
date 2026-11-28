"""Mode2Ext : mode 2 en direct, A → A′ → A″ (→ A‴), COMP « mode2_embellir » (parentshortcut Embellir).

Le visage A filmé (ou la source TEST) est remplacé, en direct, par A′ puis A″ : même personne,
retouche classique R2 « sûr » sur le GPU (spec §4.13, annexe E.4), calculée à chaque image DEPUIS
l'image réelle (jamais R2(R2(A))). Aucun modèle génératif, aucun estimateur d'âge ni d'origine.

Chaîne GPU de ce COMP (de gauche à droite dans le réseau) :
  entree (image calée sur les repères : reperes_direct/memoire)
  → masques (peau, blanc de l'œil, iris, par distances signées aux contours des repères)
  → lab (CIELab flottant) → flou_h / flou_v (σ2 = 5,5 k et σ3 = 22 k, k = W/400)
  → iris_moyenne (2 × 1) → retouche (séparation de fréquences, teint, yeux)
  → deformation (bosses gaussiennes : commissures, pommettes, sourcils en option)
  → aiguillage (s = 0 ou pas de visage : image d'entrée EXACTE) → rendu (sans étiquette)
  → miroir d'affichage (option) → étiquette « Image modifiée par IA » → sortie.

Données de visage : seulement en mémoire (attributs Python de ReperesExt, CHOP scriptés recalculés).
Pendant l'enregistrement du .toe (parent.App.Sauvegarde), les Script CHOP de ce COMP ne produisent
que des zéros. Rien n'est écrit sur le disque.

Force s : s = 0 image exacte, 1 → A′, 2 → A″, 3 → A‴ (si Étapes = A‴). Gains saturants (module
embellir_direct) : A‴ reste borné (jamais de peau cireuse). « Plus heureux » n'est pas atteint par
une retouche bouche fermée (vérifié) : la déformation est présentée honnêtement comme « détente ».
"""
import math

import numpy as np
import TDFunctions as TDF

NB_POINTS = 478


class Mode2Ext:

	COTE = 768

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		TDF.createProperty(self, 'Etiquette', value='', dependable=True, readOnly=False)
		TDF.createProperty(self, 'Etape', value='A', dependable=True, readOnly=False)
		TDF.createProperty(self, 'Visible', value=False, dependable=True, readOnly=False)
		self.Purge()

	def Lib(self):
		return self.ownerComp.op('embellir_direct').module

	def Purge(self):
		"""Oublie l'état (phase, lissages, derniers réglages). Aucune donnée de visage conservée."""
		self._phase = 0.0
		self._t = None
		self._trame = None
		self._vals = None
		self._bosses = None
		self._lisse = {}
		self.S = 0.0
		self.Monte = True
		self.Present = False

	# -- réglages de la trame (appelé par le Script CHOP « reglages », une fois par trame) ---------
	def _nb_etapes(self):
		return int(self.ownerComp.par.Etapes.menuIndex) + 1

	def _durees(self):
		p = self.ownerComp.par
		return float(p.Transition.eval()), float(p.Pause.eval()), float(p.Retour.eval())

	def _lisser(self, cle, cible, dt, tau):
		v = self._lisse.get(cle)
		if v is None or dt <= 0.0 or tau <= 0.0:
			v = cible
		else:
			v = v + (cible - v) * (1.0 - math.exp(-dt / tau))
		self._lisse[cle] = v
		return v

	def Reglages(self, trame):
		"""Réglages de la trame (dict nom → float), calculés une seule fois par trame."""
		if trame == self._trame and self._vals is not None:
			return self._vals
		self._trame = trame
		lib = self.Lib()
		p = self.ownerComp.par
		n = self._nb_etapes()
		T, P, R = self._durees()
		maintenant = float(absTime.seconds)
		dt = 0.0 if self._t is None else min(max(maintenant - self._t, 0.0), 0.25)
		self._t = maintenant
		lecture = bool(p.Lecture.eval())
		if lecture:
			self._phase += dt * float(p.Vitesse.eval())
			s = lib.cycle(self._phase, n, T, P, R)
			self.Monte = lib.montee(self._phase, n, T, P, R)
		else:
			s = min(max(float(p.Force.eval()), 0.0), float(n))
			self.Monte = True
		self.S = s

		rep = self.ownerComp.parent().op('reperes_direct').ext.ReperesExt
		lm = rep.Affiche
		self.Present = bool(rep.Present) and lm is not None and rep.ImageAffichee >= 0
		if not self.Present:
			self._lisse = {}            # visage perdu : un nouveau visage repart sans mémoire
		bs = getattr(rep, 'BlendshapesAffiches', None) or rep.Blendshapes or {}
		tau = float(p.Lissagegains.eval())
		sourire = self._lisser('sourire', 0.5 * (bs.get('mouthSmileLeft', 0.0) + bs.get('mouthSmileRight', 0.0)), dt, tau)
		# Œil image gauche (iris 468) ↔ eyeBlinkRight, comme la recette vérifiée (embellir.py).
		cligne_d = self._lisser('cligne_d', bs.get('eyeBlinkRight', 0.0), dt, 0.5 * tau)
		cligne_g = self._lisser('cligne_g', bs.get('eyeBlinkLeft', 0.0), dt, 0.5 * tau)
		porte = lambda b: float(min(max((0.55 - b) / 0.15, 0.0), 1.0))   # œil fermé (> 0,5) : rien

		g = lib.gains(s, {'peau': p.Peau.eval(), 'teint': p.Teint.eval(), 'yeux': p.Yeux.eval(),
			'detente': p.Detente.eval(), 'sourcils': p.Sourcils.eval()})
		actif = self.Present and s > 1e-4
		vals = {'s': s, 'actif': 1.0 if actif else 0.0, 'present': 1.0 if self.Present else 0.0,
			'g_peau': g['peau'], 'g_teint': g['teint'], 'g_yeux': g['yeux'],
			'g_detente': g['detente'], 'g_sourcils': g['sourcils'],
			'porte_d': porte(cligne_d), 'porte_g': porte(cligne_g), 'sourire': sourire,
			'w': 0.0, 'sigma1': 1.0, 'sigma2': 1.0, 'sigma3': 1.0, 'haut_x': 0.0, 'haut_y': 1.0,
			'xmin': 0.0, 'ymin': 0.0, 'xmax': 0.0, 'ymax': 0.0, 'phase': self._phase}
		items = []
		if self.Present:
			W = lib.largeur(lm)
			k = W / 400.0
			hx, hy = lib.haut_glsl(lm)
			vals.update({'w': W, 'sigma1': 1.1 * k, 'sigma2': 5.5 * k, 'sigma3': 22.0 * k,
				'haut_x': float(hx), 'haut_y': float(hy)})
			x0, y0, x1, y1 = lib.boite(lm, W, self.COTE, 4.0 * 0.02 * W + 3.0)
			vals.update({'xmin': x0, 'ymin': y0, 'xmax': x1, 'ymax': y1})
			if actif:
				items = lib.bosses_haut(lib.bosses(lm, sourire, g['detente'], g['sourcils']), self.COTE)
		self._bosses = items
		self._vals = vals

		visible = lib.etiquette_visible(s, lecture)
		texte = lib.etiquette(s, lecture, self.Monte, self.Present)
		nom = lib.etape(s, self.Monte)
		if texte != self.Etiquette:
			self.Etiquette = texte
		if nom != self.Etape:
			self.Etape = nom
		if visible != self.Visible:
			self.Visible = visible
		return vals

	def ReglagesNuls(self):
		"""Pendant l'enregistrement : aucun repère, aucune boîte, rien d'actif."""
		v = dict(self.Reglages(int(absTime.frame)))
		return {k: 0.0 for k in v}

	def Bosses(self, trame):
		"""12 échantillons (cx, cy, vx, vy) : [2i] = centre et vecteur, [2i+1] = (σ latéral, σ vers
		le haut, σ vers le bas, 0) ; pixels, y vers le haut."""
		self.Reglages(trame)
		out = np.zeros((12, 4), np.float64)
		for i, (c, v, s) in enumerate(self._bosses or []):
			out[2 * i, :2] = c
			out[2 * i, 2:] = v
			out[2 * i + 1, :3] = s
		return out

	def PointsHaut(self):
		"""Repères affichés (478 × 2, pixels, y vers le HAUT) ou None."""
		rep = self.ownerComp.parent().op('reperes_direct').ext.ReperesExt
		lm = rep.Affiche
		if lm is None or not rep.Present:
			return None
		out = np.empty((NB_POINTS, 2), np.float64)
		out[:, 0] = lm[:NB_POINTS, 0]
		out[:, 1] = self.COTE - lm[:NB_POINTS, 1]
		return out

	# -- lecture : reprise sans saut ---------------------------------------------------------------
	def SuiviLecture(self, lecture):
		"""Lecture coupée : la force manuelle prend la valeur affichée. Lecture reprise : la phase
		repart de la montée où s = Force (aucun saut d'image)."""
		p = self.ownerComp.par
		n = self._nb_etapes()
		T, P, R = self._durees()
		if lecture:
			self._phase = self.Lib().phase_pour(float(p.Force.eval()), n, T, P, R)
		else:
			p.Force = round(float(self.S), 4)

	def Statut(self):
		return '%s · s = %.2f' % (self.Etape, self.S)

	# -- mesures (source TEST uniquement) -------------------------------------------------------------
	def ControleInterdits(self):
		"""(dilatation max des yeux, rentrée max de la mâchoire) en px pour les bosses de la trame."""
		rep = self.ownerComp.parent().op('reperes_direct').ext.ReperesExt
		if rep.Affiche is None or not self._bosses:
			return (0.0, 0.0)
		lib = self.Lib()
		lm = np.asarray(rep.Affiche, np.float64).copy()
		lm[:, 1] = self.COTE - lm[:, 1]          # repère y vers le haut, comme les bosses
		return lib.controle_interdits(lm, list(self._bosses))
