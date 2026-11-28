"""CaptureExt : source d'images du direct, COMP « capture » (parentshortcut Capture).

Source (menu) :
  - « test »   : portrait public préparé (p03, p04 ou p05, menu Portrait) animé par un mouvement
                 de tête synthétique (translation, rotation, échelle) ; GLSL TOP « mouvement_test ».
                 Le mouvement est une fonction exacte du numéro de trame : Mouvement(trame). La vérité
                 terrain des repères à la trame F est donc connue (Verites, VeriteReperes) : c'est elle
                 qui mesure l'erreur des repères en direct. « Deux visages (test) » (J8) : p03 et p05
                 réduits de moitié, côte à côte (GLSL TOP « deux_visages ») ; deux vérités.
                 Balayage (J8) : translation latérale lente qui fait sortir le visage du cadre.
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
	# « Deux visages (test) » : (clé, décalage x en px) ; échelle 0,5, décalage y + 192 (deux_visages.frag).
	DEUX = (('open-laugh', 0.0), ('closed-eyes', 384.0))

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
		# Balayage latéral (test de sortie du cadre, J8) : période 20 s à vitesse 1.
		tx += float(p.Balayage.eval()) * math.sin(2 * math.pi * 0.05 * f)
		return (tx, ty, th, s)

	def ImagePortrait(self, cle):
		"""TOP de la source TEST pour la clé du menu Portrait (expression de la Select TOP portrait)."""
		if cle == 'deux':
			return self.ownerComp.op('deux_visages')
		return self.ownerComp.parent().op('donnees').Image(cle)

	def Verites(self, trame, cle=None):
		"""Repères attendus de chaque visage de la source TEST à la trame donnée (liste de 478 × 3,
		pixels de l'image 768, y vers le bas) : un visage, ou deux pour « Deux visages (test) »."""
		cle = cle or self.ownerComp.par.Portrait.eval()
		dn = self.ownerComp.parent().op('donnees')
		if cle == 'deux':
			refs = []
			for k, x0 in self.DEUX:
				r = np.asarray(dn.Landmarks(k), np.float64).copy()
				r[:, 0] = 0.5 * r[:, 0] + x0
				r[:, 1] = 0.5 * r[:, 1] + 192.0
				r[:, 2] = 0.5 * r[:, 2]
				refs.append(r)
		else:
			refs = [np.asarray(dn.Landmarks(cle), np.float64)]
		return [self._Transforme(r, trame) for r in refs]

	def VeriteReperes(self, trame, cle=None):
		"""Repères attendus (478 × 3, pixels de l'image 768, y vers le bas) de la source TEST à la
		trame donnée : repères figés du portrait (data/landmarks.json) passés par Mouvement(trame).
		Un seul visage : pour « Deux visages (test) », utiliser Verites()."""
		v = self.Verites(trame, cle)
		if len(v) != 1:
			raise ValueError('Deux visages : utiliser Verites()')
		return v[0]

	def _Transforme(self, ref, trame):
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
