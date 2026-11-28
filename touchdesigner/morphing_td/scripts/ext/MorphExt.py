"""MorphExt : moteur « Morphing complet » 2D (spec §4.9, §4.10), jalon J2.

Chaîne GPU de ce COMP (de gauche à droite dans le réseau) :
  sel_a, sel_b      Select TOP : portraits préparés A et B de la paire (fichiers, COMP donnees)
  maillage          Geometry COMP ; maillage_sop (Script SOP) construit le maillage UNE fois par
                    paire : 586 sommets (478 repères + anneau de tête + anneau à 55 % + bord) et
                    ≈ 1 118 triangles (216 de cadre, puis 852 de peau, yeux, bouche), dans l'ordre
  materiau          GLSL MAT : le vertex shader calcule P(t) (cadre des yeux interpolé, même formule
                    que morph_geometrie.sommets_a) ; le pixel shader lit A et B avec leurs propres UV
                    (mipmaps, biais) et mélange en OKLab (ou en lumière linéaire, V20)
  camera_ortho      Camera COMP orthographique, origine en bas à gauche, largeur 768
  rendu             Render TOP 768², fond blanc opaque, sans test de profondeur (ordre de la V20)
  extremites        Switch TOP : t ≤ 0,0001 → A préparé exact, t ≥ 0,9999 → B préparé exact
  sortie            Null TOP : l'image du morph
  phase, rampe      Speed CHOP : horloge de l'animation (unités de phase du prototype étape 0)
  t_effectif        Constant CHOP : t affiché (curseur T, ou animation quand Play est actif)
  suivi_lecture     Parameter Execute DAT : fige la position quand Play s'arrête

Géométrie : module pur morph_geometrie (scripts/lib/morph_geometrie.py), partagé avec le rendu
CPU de référence (scripts/lib/morph_reference.py) et les tests hors de TouchDesigner.

État : attributs Python seulement (jamais op.store ni StorageManager). Les repères et le
maillage ne vivent qu'ici et dans les opérateurs scriptés, vidés pendant l'enregistrement
(parent.App.Sauvegarde) : le .toe ne contient aucune donnée de visage.
"""
import math

import TDFunctions as TDF

# Les six paires orientées du banc (spec §8.1) : nom du menu -> (clé A, clé B).
PAIRES = {
	'p03_p04': ('open-laugh', 'brow-frown'),
	'p04_p03': ('brow-frown', 'open-laugh'),
	'p03_p05': ('open-laugh', 'closed-eyes'),
	'p05_p03': ('closed-eyes', 'open-laugh'),
	'p04_p05': ('brow-frown', 'closed-eyes'),
	'p05_p04': ('closed-eyes', 'brow-frown'),
}
SEUIL_EXTREMITE = 0.0001   # spec §4.9 étape 6 : t ≤ 0,0001 → A exact, t ≥ 0,9999 → B exact


class MorphExt:
	"""Moteur 2D : géométrie par paire, uniformes du GPU, animation, extrémités exactes."""

	Paires = PAIRES

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self._cache = {}          # clé (A, B, version des données) -> (modèle, attributs GPU, uniformes)
		self.DernierT = ownerComp.par.T.eval()   # dernière position animée affichée (pour figer)

	# -- Paire et géométrie -------------------------------------------------------------

	@property
	def T(self):
		"""Position du curseur, 0 = A préparé exact, 1 = B préparé exact."""
		return self.ownerComp.par.T.eval()

	def Paire(self):
		"""(clé A, clé B) de la paire choisie dans le menu Paire."""
		return PAIRES[self.ownerComp.par.Paire.eval()]

	def _module(self):
		return self.ownerComp.op('morph_geometrie').module

	def _entree(self):
		"""Modèle de la paire courante, calculé une fois (≈ 30 ms) puis gardé en mémoire.
		Lit par.Paire et la propriété dépendable Version des données : les expressions et le
		Script SOP qui l'appellent recuisent seuls quand la paire ou les données changent."""
		donnees = self.ownerComp.par.Donnees.eval().ext.DonneesExt
		cle_a, cle_b = self.Paire()
		cle = (cle_a, cle_b, donnees.Version)
		if cle not in self._cache:
			mg = self._module()
			topo = donnees.Topology()
			modele = mg.construire(donnees.Landmarks(cle_a), donnees.Landmarks(cle_b),
				donnees.HeadRing(cle_a), donnees.HeadRing(cle_b), topo['triangles'], topo['faceOval'])
			self._cache = {cle: (modele, mg.attributs_gpu(modele), mg.uniformes_cadres(modele))}
		return self._cache[cle]

	def Modele(self):
		return self._entree()[0]

	def Attributs(self):
		"""Attributs par sommet du maillage (formes, bord, uv, p, triangles), float32."""
		return self._entree()[1]

	def Cadre(self, index):
		"""vec4 (cx, cy, ln échelle, angle) du cadre des yeux de A (0) ou de B (1), pour le GPU."""
		return self._entree()[2][index]

	def Garde(self):
		"""Contrôle du trajet rendu, échantillonné à 33 positions (règle V20 : replis ≤ 4 %,
		effondrement ≤ 8 %). La garde canonique de la spec §4.8 reste à faire."""
		modele = self.Modele()
		q = modele['qualite']
		return {'paire': self.ownerComp.par.Paire.eval(), 'utilisable': modele['usable'],
			'replis': q['flipArea'], 'effondrement': q['collapseArea'],
			'anneau': modele['anneau']['quantite'], 'yeux': tuple(modele['ouvertures_yeux']),
			'triangles': len(modele['triangles'])}

	# -- Animation (prototype étape 0 : ENDPOINT_CYCLE, rampe de 1,2 s) -----------------

	def TEffectif(self, phase, rampe):
		"""t affiché. Sans lecture : le curseur T. En lecture : l'aller-retour 0 → 1 → 0 avec
		pauses exactes sur A et B, rejoint depuis la position du curseur par une rampe lissée."""
		p = self.ownerComp.par
		t = p.T.eval()
		if not p.Play.eval():
			return t
		mg = self._module()
		cycle = mg.cycle_extremites(phase, p.Traversee.eval(), p.Pause.eval())
		k = mg.lissage(rampe)
		valeur = min(1.0, max(0.0, cycle if k >= 1 else t + (cycle - t) * k))
		self.DernierT = valeur
		return valeur

	def Index(self, t):
		"""Entrée du Switch TOP extremites : 0 = A exact, 1 = rendu, 2 = B exact."""
		return 0 if t <= SEUIL_EXTREMITE else (2 if t >= 1 - SEUIL_EXTREMITE else 1)

	def Fige(self):
		"""« Arrêter et figer » : arrête l'animation ; suivi_lecture recopie alors la dernière
		position affichée dans le curseur T (l'image reste celle qui était visible)."""
		self.ownerComp.par.Play = False

	def Demarre(self):
		"""« Démarrer l'animation » : la phase repart de 0 (pause sur A), la rampe de 0."""
		self.ownerComp.par.Play = True

	def SurLecture(self, actif):
		"""Appelé par suivi_lecture quand Play change : à l'arrêt, le curseur T prend la
		dernière position animée affichée (DernierT), donc l'image ne saute pas."""
		if not actif:
			self.ownerComp.par.T = round(self.DernierT, 6)

	def Statut(self):
		"""Statut du mode (spec §4.10)."""
		a, b = self.Paire()
		t = self.ownerComp.op('t_effectif')['t'].eval()
		mode = 'OKLab' if self.ownerComp.par.Oklab.eval() else 'lumière linéaire (V20)'
		garde = self.Garde()
		avis = '' if garde['utilisable'] else ' · garde V20 : replis %.1f %% (garde canonique à faire)' % (garde['replis'] * 100)
		return 'Morphing complet · %s → %s · %d %% · mélange %s%s · qualité visuelle à vérifier' % (a, b, round(t * 100), mode, avis)
