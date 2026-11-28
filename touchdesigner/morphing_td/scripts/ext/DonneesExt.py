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
  Canon()           modèle canonique MediaPipe (canonical_face.json : pose 3D, garde ; J3)
  Alpha8(cle)       alpha 8 bits du détourage (carte J1), pour l'anneau de tête (J3)

Cartes de préparation (jalon J1, spec §4.7.3), pour la paire courante seulement :
  le sous-COMP « cartes » lit, dans le dossier du paramètre Prep (morphing_td/data/prep, créé par
  scripts/prep/preparer_cartes.py, jamais publié), les cartes des visages des paramètres Visagea
  et Visageb (par défaut : la paire courante de morph2d). Un Movie File In TOP par carte et par
  côté, au format fixé à la source (décodage « best », espace couleur « passthrough »).
  CARTES            nom -> (fichier, format de pixel, côté en pixels)
  CleCote(cote)     clé du visage chargé côté 'a' ou 'b'
  Carte(cote, nom)  Movie File In TOP de la carte (ex. Carte('b', 'distance'))
  Cartes(cote)      dict nom -> TOP pour un côté
  ManifesteCartes(cle)  manifeste JSON écrit par le script (encodages, SHA-256, mesures)
  RechargerCartes() relit les fichiers des cartes (après un nouveau passage du script)
  LireExrDemi(chemin)   lecture du demi-flottant écrit par le script (tests)
Encodages (tous dans l'image 768² du portrait, rangée 0 du fichier = haut) :
  alpha        gris 16 bits fixe : alpha = v (0..1), alpha8 = v × 255 exactement
  distance     demi-flottant : d en pixels, négative dans la tête, bornée à ±256 ;
               alpha = smoothstep(−1, 1, −d)
  couleurs     RVB 8 bits : couleur exacte où alpha > 0, prolongée par push-pull ailleurs
  cheveux      gris 16 bits fixe : confiance de la classe 1 de selfie_multiclass
  accessoires  gris 16 bits fixe : confiance de la classe 5
  bande_basse  RVB 16 bits fixe, 256² : OKLab L = R, a = G − 0,5, b = B − 0,5
"""
import json
import os
import struct

import numpy as np
import TDFunctions as TDF

AUTORISEES = ('open-laugh', 'brow-frown', 'closed-eyes')
INTERDITES = ('closed-mouth', 'teeth-smile')
TAILLE = 768
CARTES = {
	'alpha': ('alpha.png', 'mono16fixed', 768),
	'distance': ('distance.exr', 'mono16float', 768),
	'couleurs': ('couleurs.png', 'rgba8fixed', 768),
	'cheveux': ('cheveux.png', 'mono16fixed', 768),
	'accessoires': ('accessoires.png', 'mono16fixed', 768),
	'bande_basse': ('bande_basse.png', 'rgba16fixed', 256),
}
COTES = ('a', 'b')


class DonneesExt:
	"""Données de test : repères et topologie en attributs, images par fichiers."""

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self._landmarks = {}
		self._rings = {}
		self._blendshapes = {}
		self._topology = {}
		self._canon = None
		self._alphas = {}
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
		self._canon, self._alphas = None, {}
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

	def Canon(self):
		"""Modèle canonique MediaPipe (data/canonical_face.json, Apache-2.0 : 468 sommets en cm,
		898 triangles, base Procrustes officielle), lu une fois. Pas une donnée de visage."""
		if self._canon is None:
			with open(self._chemin('canonical_face.json'), encoding='utf-8') as f:
				self._canon = json.load(f)
		return self._canon

	def Alpha8(self, cle, obligatoire=True):
		"""Alpha 8 bits (768, 768) du détourage de la carte J1 (data/prep/<clé>/alpha.png,
		alpha8 × 257 en 16 bits), lu une fois par clé ; sert à mesurer l'anneau de tête et à
		tolérer les replis de l'anneau là où les deux portraits sont blancs. Fichier absent
		(cartes non générées) : None si obligatoire est faux, sinon erreur visible."""
		cle = self._cle(cle)
		if cle not in self._alphas:
			import cv2
			chemin = os.path.join(project.folder, self.ownerComp.par.Prep.eval(), cle, 'alpha.png')
			if not os.path.exists(chemin):
				if obligatoire:
					raise FileNotFoundError('Carte alpha absente : %s (lancer scripts/prep/preparer_cartes.py)' % chemin)
				return None
			brut = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
			if brut is None or brut.shape != (TAILLE, TAILLE) or brut.dtype != np.uint16:
				raise ValueError('Alpha du détourage illisible : %s' % chemin)
			self._alphas[cle] = (brut.astype(np.uint32) // 257).astype(np.uint8)
		return self._alphas[cle]

	def Blendshapes(self, cle):
		return dict(self._blendshapes[self._cle(cle)])

	def Topology(self):
		return self._topology

	def Image(self, cle):
		return self.ownerComp.op('portrait_' + self._cle(cle).replace('-', '_'))

	# -- Cartes de préparation (J1) ---------------------------------------------------------

	CARTES = CARTES

	def _cote(self, cote):
		if cote not in COTES:
			raise KeyError('Côté inconnu : %r (a ou b)' % (cote,))
		return cote

	def CleCote(self, cote):
		"""Clé du visage dont les cartes sont chargées côté 'a' ou 'b' (paramètres Visagea/Visageb)."""
		par = self.ownerComp.par.Visagea if self._cote(cote) == 'a' else self.ownerComp.par.Visageb
		return self._cle(par.eval())

	def Carte(self, cote, nom):
		"""Movie File In TOP d'une carte : cote 'a' ou 'b', nom dans CARTES."""
		if nom not in CARTES:
			raise KeyError('Carte inconnue : %r (disponibles : %r)' % (nom, tuple(CARTES)))
		return self.ownerComp.op('cartes/%s_%s' % (self._cote(cote), nom))

	def Cartes(self, cote):
		return {nom: self.Carte(cote, nom) for nom in CARTES}

	def ManifesteCartes(self, cle):
		"""Manifeste écrit par scripts/prep/preparer_cartes.py (aucune valeur de pixel)."""
		chemin = os.path.join(project.folder, self.ownerComp.par.Prep.eval(), self._cle(cle), 'manifeste.json')
		with open(chemin, encoding='utf-8') as f:
			return json.load(f)

	def RechargerCartes(self):
		for cote in COTES:
			for top in self.Cartes(cote).values():
				top.par.reloadpulse.pulse()

	@staticmethod
	def LireExrDemi(chemin):
		"""Lit la couche demi-flottante d'un EXR non compressé écrit par le script (tests)."""
		with open(chemin, 'rb') as f:
			data = f.read()
		if struct.unpack_from('<ii', data, 0) != (20000630, 2):
			raise ValueError('EXR inattendu : %s' % chemin)
		i, attributs = 8, {}
		while data[i] != 0:
			j = data.index(b'\0', i)
			k = data.index(b'\0', j + 1)
			n = struct.unpack_from('<i', data, k + 1)[0]
			attributs[data[i:j].decode()] = data[k + 5:k + 5 + n]
			i = k + 5 + n
		x0, y0, x1, y1 = struct.unpack('<iiii', attributs['dataWindow'])
		w, h = x1 - x0 + 1, y1 - y0 + 1
		res = np.empty((h, w), dtype=np.float16)
		for o in struct.unpack_from('<%dQ' % h, data, i + 1):
			y, n = struct.unpack_from('<ii', data, o)
			res[y] = np.frombuffer(data, dtype='<f2', count=w, offset=o + 8)
		return res
