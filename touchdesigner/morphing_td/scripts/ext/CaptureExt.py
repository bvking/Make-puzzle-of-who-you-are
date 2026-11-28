"""CaptureExt : source d'images du direct, COMP « capture » (parentshortcut Capture).

Source (menu) :
  - « test »   : portrait public préparé (p03, p04 ou p05, menu Portrait) animé par un mouvement
                 de tête synthétique (translation, rotation, échelle) ; GLSL TOP « mouvement_test ».
                 Le mouvement est une fonction exacte du numéro de trame : Mouvement(trame). La vérité
                 terrain des repères à la trame F est donc connue (VeriteReperes) : c'est elle qui
                 mesure l'erreur des repères en direct.
  - « camera » : Video Device In TOP « camera » (AVFoundation). Son paramètre active est une
                 EXPRESSION, jamais une constante : vrai seulement si Source = Caméra ET la case
                 « Activer la caméra » (Active) ET le consentement de la séance (consentement.Session).
                 Tout est faux par défaut et au chargement.
Sortie : Null TOP « sortie » (768 × 768, RGBA 8 bits), jamais en miroir (le miroir n'est qu'un
réglage d'affichage). « envoi » : la même image réduite (paramètre Cote du worker) pour l'analyse.
Aucune image n'est écrite sur le disque.
"""
import math

import numpy as np
import TDFunctions as TDF


class CaptureExt:

	COTE = 768

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		# Interrupteur de séance de la caméra : False au chargement, quelle que soit la case sauvegardée.
		# Il suit Source et Active (Parameter Execute DAT « suivi_active »), sauf pendant l'enregistrement.
		TDF.createProperty(self, 'CameraOn', value=False, dependable=True, readOnly=False)
		self._active = None

	def SuiviActive(self):
		if self._active is not None:   # changement fait par AvantSauvegarde : ignoré
			return
		p = self.ownerComp.par
		self.CameraOn = p.Source.eval() == 'camera' and bool(p.Active.eval())

	# -- source TEST : mouvement de tête synthétique, fonction exacte du numéro de trame ----------
	def Mouvement(self, trame):
		"""(tx, ty, theta, s) à la trame donnée. tx, ty en pixels (y vers le bas), theta en radians.
		Image(q) = c + s·R(theta)·(p − c) + t, c = centre de l'image 768."""
		p = self.ownerComp.par
		if not p.Mouvement.eval():
			return (0.0, 0.0, 0.0, 1.0)
		a = float(p.Amplitude.eval())
		v = float(p.Vitesse.eval())
		f = float(trame) / 60.0 * v
		tx = a * 18.0 * math.sin(2 * math.pi * 0.46 * f)
		ty = a * 12.0 * math.sin(2 * math.pi * 0.34 * f + 1.0)
		th = a * math.radians(6.0) * math.sin(2 * math.pi * 0.22 * f + 0.5)
		s = 1.0 + a * 0.05 * math.sin(2 * math.pi * 0.14 * f + 2.0)
		return (tx, ty, th, s)

	def VeriteReperes(self, trame, cle=None):
		"""Repères attendus (478 × 3, pixels de l'image 768, y vers le bas) de la source TEST à la
		trame donnée : repères figés du portrait (data/landmarks.json) passés par Mouvement(trame)."""
		cle = cle or self.ownerComp.par.Portrait.eval()
		ref = np.asarray(self.ownerComp.parent().op('donnees').Landmarks(cle), np.float64)
		tx, ty, th, s = self.Mouvement(trame)
		c = self.COTE / 2.0
		ct, st = math.cos(th), math.sin(th)
		d = ref[:, :2] - c
		out = np.empty_like(ref)
		out[:, 0] = c + s * (ct * d[:, 0] - st * d[:, 1]) + tx
		out[:, 1] = c + s * (st * d[:, 0] + ct * d[:, 1]) + ty
		out[:, 2] = s * ref[:, 2]
		return out

	# -- état ----------------------------------------------------------------------------------
	def EstTest(self):
		return self.ownerComp.par.Source.eval() == 'test'

	def CameraAutorisee(self):
		"""Vrai seulement si Source = Caméra, case Active cochée pendant la séance et consentement
		de la séance. C'est aussi l'expression du paramètre active de la Video Device In TOP."""
		return bool(self.CameraOn) and bool(self.ownerComp.parent().op('consentement').Session)

	def Index(self):
		"""Aiguillage : 0 = test, 1 = caméra autorisée, 2 = caméra coupée (écran neutre)."""
		if self.EstTest():
			return 0
		return 1 if self.CameraAutorisee() else 2

	def ImageDisponible(self):
		"""Vrai si la sortie porte une vraie image (test, ou caméra autorisée)."""
		return self.Index() in (0, 1)

	def AvantSauvegarde(self):
		"""La case Active est enregistrée à 0 dans le .toe, sans couper la caméra de la séance."""
		self._active = bool(self.ownerComp.par.Active.eval())
		self.ownerComp.par.Active = False

	def ApresSauvegarde(self):
		if self._active is not None:
			actif = self._active
			self.ownerComp.par.Active = actif
			self._active = None
