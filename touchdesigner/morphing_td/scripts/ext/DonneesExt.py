"""DonneesExt : données de test du projet (p03, p04, p05 seulement, spec §8.1).

Lit, dans le dossier du paramètre Dossier (relatif au projet, par défaut morphing_td/data) :
  landmarks.json  repères en pixels de l'image préparée 768² (voir son bloc coordinateSystem)
  topology.json   tessellation MediaPipe (852 triangles) et listes d'indices du moteur

Les repères restent dans les attributs Python de cette extension : jamais dans un DAT,
un paramètre, un opérateur verrouillé ou le stockage d'un opérateur (donc jamais dans le .toe).
Les images sont lues par les Movie File In TOP de ce COMP, à partir des fichiers.

Interface publique (membres promus sur le COMP) :
  Cles              tuple des clés chargées ('open-laugh', 'brow-frown', 'closed-eyes')
  Landmarks(cle)    numpy float32 (478, 3) : x vers la droite, y vers le BAS (origine en haut à
                    gauche de l'image), z = profondeur relative × 768 ; unité : pixel de l'image 768²
  HeadRing(cle)     numpy float32 (36, 2), mêmes pixels
  Blendshapes(cle)  dict nom -> score (import de l'application V20)
  Topology()        dict (triangles, faceOval, contours de la bouche et des yeux, Procrustes…)
  Image(cle)        Movie File In TOP du portrait préparé
  Recharger()       relit les deux fichiers et incrémente Version (propriété dépendable)
"""
import json
import os

import numpy as np
import TDFunctions as TDF

AUTORISEES = ('open-laugh', 'brow-frown', 'closed-eyes')
INTERDITES = ('closed-mouth', 'teeth-smile')
TAILLE = 768


class DonneesExt:
	"""Données de test : repères et topologie en attributs, images par fichiers."""

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self._landmarks = {}
		self._rings = {}
		self._blendshapes = {}
		self._topology = {}
		self.Cles = ()
		# Incrémentée à chaque rechargement : un Script CHOP qui la lit recuit alors.
		TDF.createProperty(self, 'Version', value=0, dependable=True, readOnly=False)
		self.Recharger()

	def _chemin(self, nom):
		return os.path.join(project.folder, self.ownerComp.par.Dossier.eval(), nom)

	def Recharger(self):
		"""Relit landmarks.json et topology.json. Une erreur reste visible (pas de repli muet)."""
		with open(self._chemin('landmarks.json'), encoding='utf-8') as f:
			donnees = json.load(f)
		systeme = donnees['coordinateSystem']['name']
		if systeme != 'prepared-768-pixels':
			raise ValueError('Système de coordonnées inattendu : %r' % systeme)
		cles = tuple(donnees['portraits'].keys())
		interdites = [c for c in cles if c in INTERDITES]
		if interdites:
			raise ValueError('Données interdites dans landmarks.json : %r' % interdites)
		inconnues = [c for c in cles if c not in AUTORISEES]
		if inconnues:
			raise ValueError('Clés non autorisées : %r' % inconnues)
		landmarks, rings, blend = {}, {}, {}
		for cle in AUTORISEES:
			entree = donnees['portraits'][cle]
			lm = np.asarray(entree['landmarks'], dtype=np.float32)
			if lm.shape != (478, 3) or not np.isfinite(lm).all():
				raise ValueError('Repères invalides pour %s : %r' % (cle, lm.shape))
			landmarks[cle] = lm
			rings[cle] = np.asarray(entree['headRing'], dtype=np.float32)
			blend[cle] = {b['name']: float(b['score']) for b in entree.get('blendshapes') or []}
		with open(self._chemin('topology.json'), encoding='utf-8') as f:
			topologie = json.load(f)
		if len(topologie['triangles']) != 852 or len(topologie['faceOval']) != 36:
			raise ValueError('Topologie inattendue')
		self._landmarks, self._rings, self._blendshapes = landmarks, rings, blend
		self._topology = topologie
		self.Cles = AUTORISEES
		self.Version += 1
		return self.Cles

	def _cle(self, cle):
		if cle not in self._landmarks:
			raise KeyError('Clé inconnue : %r (disponibles : %r)' % (cle, self.Cles))
		return cle

	def Landmarks(self, cle):
		"""Copie (478, 3) float32 en pixels de l'image préparée 768², y vers le bas."""
		return self._landmarks[self._cle(cle)].copy()

	def HeadRing(self, cle):
		return self._rings[self._cle(cle)].copy()

	def Blendshapes(self, cle):
		return dict(self._blendshapes[self._cle(cle)])

	def Topology(self):
		return self._topology

	def Image(self, cle):
		return self.ownerComp.op('portrait_' + self._cle(cle).replace('-', '_'))
