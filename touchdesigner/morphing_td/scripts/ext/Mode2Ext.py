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

Retouche posée seulement si (J8) :
  - autorisation (consentement.AutoriseMode2) : source TEST, ou caméra avec consentement de la séance
    et âge déclaré ≥ 18 ; sinon « âge déclaré requis · image réelle » ;
  - garde des repères (reperes_direct, module garde_reperes) : un seul visage, pas au bord du cadre,
    assez grand, repères cohérents ; sinon « plusieurs visages · retouche suspendue · image réelle »,
    « visage au bord du cadre · retouche suspendue · image réelle »… ;
  - un visage suivi et s > 0.
Suspension (attribut) : '' ou la raison (clé de embellir_direct.SUSPENSIONS). Police (propriété
dépendable) : police de l'étiquette choisie parmi celles qui ont ′ ″ ‴ (repli : Roboto, puis ASCII).

Rajeunissement avancé FRAN (J8, option désactivée par défaut, sous-COMP « fran », FranExt) : ordre FRAN
puis R2. Le Δ figé est transporté sur l'image calée (fran/sortie), et c'est cette image qui entre dans la
retouche R2 (Switch TOP « entree_r2 ») ; l'aiguillage (s = 0, pas de visage, suspension) reprend toujours
l'entrée EXACTE. Reglages() demande à FranExt.Poids les poids de la trame (w1, w2 selon s, gain du direct)
et ajoute « rajeunissement avancé −N ans » à la deuxième ligne de l'étiquette quand il est posé. La page
« Rajeunissement » (Franactive, Franacquitte, Francalculer, Franeffacer, Franetat) est écrite désactivée
dans le .toe (AvantSauvegarde / ApresSauvegarde, appelés par AppExt).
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
		# Police de l'étiquette (et de la ligne d'état de ecran_direct) : première police disponible qui
		# a les signes ′ ″ ‴ (vérifié aux pixels, J8) ; sinon repli ASCII du texte.
		# La police est écrite comme constante (un menu de police lié par expression peut retomber en
		# silence sur une autre police au rendu) ; elle est choisie de nouveau à chaque démarrage.
		et = self.ownerComp.op('etiquette')
		police, subst = self.Lib().choisir_police(list(et.par.font.menuNames), et.par.font.eval())
		TDF.createProperty(self, 'Police', value=police, dependable=True, readOnly=False)
		self.Substitutions = subst
		if et.par.font.eval() != police or et.par.font.mode != ParMode.CONSTANT:
			et.par.font = police
		self.Purge()

	def Lib(self):
		return self.ownerComp.op('embellir_direct').module

	def TexteAffichable(self, texte):
		"""Texte avec les signes que la police choisie n'a pas remplacés (repli propre)."""
		return self.Lib().adapter_texte(texte, self.Substitutions)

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
		self.Suspension = ''      # raison de l'image exacte malgré s > 0 (autorisation ou garde), '' sinon
		self.NbVisages = 0
		self._fran = None         # poids FRAN de la trame (FranExt.Poids), aucune coordonnée
		self._sauve_fran = None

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

		app = self.ownerComp.parent()
		rep = app.op('reperes_direct').ext.ReperesExt
		lm = rep.Affiche
		self.Present = bool(rep.Present) and lm is not None and rep.ImageAffichee >= 0
		self.NbVisages = int(rep.NbVisagesAffiches) if self.Present else 0
		# Autorisation (J8) : caméra → consentement de la séance et âge déclaré ≥ 18 ; source TEST : libre.
		autorise, raison_aut = app.op('consentement').ext.ConsentExt.AutoriseMode2(not app.op('capture').EstTest())
		# Garde des repères (J8) : verdict de la garde pour l'image affichée.
		fiable = bool(rep.FiableAffiche)
		if not autorise:
			self.Suspension = raison_aut
		elif self.Present and not fiable:
			self.Suspension = rep.RaisonAffichee
		else:
			self.Suspension = ''
		if not self.Present or not fiable:
			self._lisse = {}            # visage perdu ou refusé : un visage repris repart sans mémoire
		bs = getattr(rep, 'BlendshapesAffiches', None) or rep.Blendshapes or {}
		tau = float(p.Lissagegains.eval())
		sourire = self._lisser('sourire', 0.5 * (bs.get('mouthSmileLeft', 0.0) + bs.get('mouthSmileRight', 0.0)), dt, tau)
		# Œil image gauche (iris 468) ↔ eyeBlinkRight, comme la recette vérifiée (embellir.py).
		cligne_d = self._lisser('cligne_d', bs.get('eyeBlinkRight', 0.0), dt, 0.5 * tau)
		cligne_g = self._lisser('cligne_g', bs.get('eyeBlinkLeft', 0.0), dt, 0.5 * tau)
		porte = lambda b: float(min(max((0.55 - b) / 0.15, 0.0), 1.0))   # œil fermé (> 0,5) : rien

		g = lib.gains(s, {'peau': p.Peau.eval(), 'teint': p.Teint.eval(), 'yeux': p.Yeux.eval(),
			'detente': p.Detente.eval(), 'sourcils': p.Sourcils.eval()})
		actif = self.Present and autorise and fiable and s > 1e-4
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
				items = lib.bosses_haut(lib.bosses(lm, sourire, g['detente'], g['sourcils'],
					float(p.Detenteinterieur.eval())), self.COTE)
		self._bosses = items
		self._vals = vals
		# Rajeunissement avancé FRAN (J8) : posé seulement si la retouche l'est (actif) et si FranExt a un Δ.
		self._fran = self.ownerComp.op('fran').ext.FranExt.Poids(trame, s, actif)
		ans = self._fran['ans'] if self._fran['actif'] > 0.5 else None

		visible = lib.etiquette_visible(s, lecture)
		texte = self.TexteAffichable(lib.etiquette(s, lecture, self.Monte, self.Present, self.Suspension, ans))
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

	def ReglagesFran(self, trame):
		"""Poids FRAN de la trame (Script CHOP fran/reglages) : calculés avec ceux de la retouche."""
		self.Reglages(trame)
		return dict(self._fran)

	# -- rajeunissement avancé : effacement et sauvegarde (J8) ------------------------------------------
	def EffacerRajeunissement(self, raison='effacé'):
		"""Efface tout de suite les Δ FRAN et l'image figée (changement de source, etc.)."""
		self.ownerComp.op('fran').ext.FranExt.Effacer(raison)

	def RetraitConsentement(self):
		"""Retrait du consentement : Δ effacés, worker FRAN arrêté, acquittement à refaire."""
		fran = self.ownerComp.op('fran').ext.FranExt
		fran.Arrete('retrait du consentement')
		self.ownerComp.par.Franacquitte = False

	def AvantSauvegarde(self):
		"""L'option et l'acquittement sont enregistrés à 0, l'état « désactivé » ; la séance continue."""
		p = self.ownerComp.par
		fran = self.ownerComp.op('fran').ext.FranExt
		fran.AvantSauvegarde()
		self._sauve_fran = (bool(p.Franactive.eval()), bool(p.Franacquitte.eval()), p.Franetat.eval())
		p.Franactive = False
		p.Franacquitte = False
		p.Franetat = 'désactivé'

	def ApresSauvegarde(self):
		p = self.ownerComp.par
		if self._sauve_fran is not None:
			p.Franactive, p.Franacquitte, p.Franetat = self._sauve_fran
			self._sauve_fran = None
		self.ownerComp.op('fran').ext.FranExt.ApresSauvegarde()

	def Bosses(self, trame):
		"""12 échantillons (cx, cy, vx, vy) : [2i] = centre et vecteur, [2i+1] = (σ latéral, σ vers
		le haut, σ vers le bas, σ latéral côté intérieur ou 0) ; pixels, y vers le haut."""
		self.Reglages(trame)
		out = np.zeros((12, 4), np.float64)
		for i, (c, v, s) in enumerate(self._bosses or []):
			out[2 * i, :2] = c
			out[2 * i, 2:] = v
			s = np.atleast_1d(np.asarray(s, np.float64))[:4]
			out[2 * i + 1, :len(s)] = s
		return out

	def EtatVisage(self):
		"""Court texte d'état pour la ligne d'état de ecran_direct (aucune donnée de la personne)."""
		lib = self.Lib()
		if self.Suspension in lib.AUTORISATION:
			return 'mode 2 en pause : %s' % ('consentement et âge déclaré requis'
				if self.Suspension == 'consentement' else 'âge déclaré requis (18 ans ou plus)')
		if not self.Present:
			return 'aucun visage'
		if self.Suspension == 'plusieurs visages':
			return 'plusieurs visages (%d) : retouche suspendue' % max(self.NbVisages, 2)
		if self.Suspension:
			return '%s : retouche suspendue' % lib.SUSPENSIONS.get(self.Suspension, self.Suspension).split(' · ')[0]
		if self._fran and self._fran.get('actif', 0.0) > 0.5:
			return 'visage suivi · rajeunissement −%d ans' % int(round(self._fran['ans']))
		return 'visage suivi'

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
		return self.TexteAffichable('%s · s = %.2f' % (self.Etape, self.S))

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
