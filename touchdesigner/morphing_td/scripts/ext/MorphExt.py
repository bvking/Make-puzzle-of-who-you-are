"""MorphExt : moteur « Morphing complet » 2D (spec §4.8, §4.9, §4.10), jalons J2 et J3.

Chaîne GPU de ce COMP (de gauche à droite dans le réseau) :
  sel_a, sel_b      Select TOP : portraits préparés A et B de la paire (fichiers, COMP donnees)
  maillage          Geometry COMP ; maillage_sop (Script SOP) construit le maillage UNE fois par
                    paire : 478 repères + 3 anneaux de 36 ou 72 points (tête, extérieur à 55 %,
                    bord), triangles du cadre puis du visage (peau, yeux, bouche)
  materiau          GLSL MAT : le vertex shader calcule P(t) et la profondeur z(t) (trajet de pose
                    3D ou cadre 2D des yeux, mêmes formules que morph_geometrie.sommets_3d) ; le
                    pixel shader lit A et B avec leurs propres UV et mélange en OKLab (ou V20)
  camera_ortho      Camera COMP orthographique, origine en bas à gauche, largeur 768
  rendu             Render TOP 768², fond blanc opaque ; test de profondeur selon le drapeau
                    Profondeur (sinon ordre de la V20)
  extremites        Switch TOP : t ≤ 0,0001 → A préparé exact, t ≥ 0,9999 → B préparé exact ;
                    paire refusée par la garde → A (photo 1), morph bloqué
  sortie            Null TOP : l'image du morph
  phase, rampe      Speed CHOP : horloge de l'animation (unités de phase du prototype étape 0) ;
                    la phase ne compte qu'après la rampe de démarrage
  t_effectif        Constant CHOP : t affiché (curseur T, ou animation quand Play est actif)
  suivi_lecture     Parameter Execute DAT : fige la position quand Play s'arrête

Drapeaux J3 (page Drapeaux, valeurs par défaut de la spécification) :
  Pose            trajet de pose 3D : Procrustes pondéré (quaternion de Horn) + slerp (§4.9.2)
  Profondeur      test de profondeur 2D, anneaux derrière l'ovale (§4.9.6, C5)
  Gardecanonique  garde canonique (§4.8, C6) ; éteint : règle V20 (replis ≤ 4 %)
  Secteurs        anneau de tête relâché secteur par secteur (§4.9.5)
  Rayons          anneau de tête à 36 ou 72 rayons, mesuré sur le détourage (§4.7.2, §10 q14)
Seuils de la garde : page Garde (§4.8 ; « à recalibrer » si le repère change).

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
MESSAGE_BLOCAGE = 'Création bloquée : conserve la photo 1 et reprends uniquement le visage 2.'
ECHELLE_PROFONDEUR = 1.0 / (4 * 768)   # px de profondeur -> unités monde (prototype : 1/(4·768))


class MorphExt:
	"""Moteur 2D : géométrie par paire, garde, uniformes du GPU, animation, extrémités exactes."""

	Paires = PAIRES
	MessageBlocage = MESSAGE_BLOCAGE

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self._cache = {}          # clé (A, B, version des données, drapeaux) -> entrée
		self._anneaux = {}        # (clé visage, rayons, version) -> anneau mesuré sur le détourage
		self._garde = (None, None)   # (clé : modèle, seuils, règle) -> décision (lue à chaque trame)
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

	def _donnees(self):
		return self.ownerComp.par.Donnees.eval().ext.DonneesExt

	def Drapeaux(self):
		"""Drapeaux géométriques J3 (lus par le cache, le Script SOP et les uniformes)."""
		p = self.ownerComp.par
		return {'pose': bool(p.Pose.eval()), 'profondeur': bool(p.Profondeur.eval()),
			'canonique': bool(p.Gardecanonique.eval()), 'secteurs': bool(p.Secteurs.eval()),
			'rayons': int(p.Rayons.eval())}

	def AnneauTete(self, cle, rayons):
		"""Anneau de tête mesuré sur l'alpha du détourage (36 = V20, 72 = dense). Sans la carte
		alpha du J1 (data/prep, non publiée) : anneau exporté par la V20 pour 36 rayons (identique,
		testé), erreur visible pour 72."""
		donnees = self._donnees()
		k = (cle, rayons, donnees.Version)
		if k not in self._anneaux:
			alpha = donnees.Alpha8(cle, obligatoire=(rayons == 72))
			if alpha is None:
				self._anneaux[k] = donnees.HeadRing(cle).astype('float64')
			else:
				anneau, mesure = self._module().anneau_tete_detourage(donnees.Landmarks(cle),
					donnees.Topology()['faceOval'], alpha, dense=(rayons == 72))
				self._anneaux[k] = anneau
		return self._anneaux[k]

	def _entree(self):
		"""Modèle de la paire courante, calculé une fois (≈ 40 à 300 ms) puis gardé en mémoire.
		Lit par.Paire, les drapeaux et la propriété dépendable Version des données : les
		expressions et le Script SOP qui l'appellent recuisent seuls quand l'un d'eux change."""
		donnees = self._donnees()
		cle_a, cle_b = self.Paire()
		d = self.Drapeaux()
		cle = (cle_a, cle_b, donnees.Version, d['pose'], d['secteurs'], d['rayons'])
		if cle not in self._cache:
			mg = self._module()
			topo = donnees.Topology()
			modele = mg.construire(donnees.Landmarks(cle_a), donnees.Landmarks(cle_b),
				self.AnneauTete(cle_a, d['rayons']), self.AnneauTete(cle_b, d['rayons']),
				topo['triangles'], topo['faceOval'], canon=donnees.Canon(), pose=d['pose'],
				secteurs=d['secteurs'], alphas=self._alphas(cle_a, cle_b))
			self._cache = {cle: (modele, mg.attributs_gpu(modele), mg.uniformes_cadres(modele), mg.uniformes_pose(modele))}
		return self._cache[cle]

	def _alphas(self, cle_a, cle_b):
		donnees = self._donnees()
		a, b = donnees.Alpha8(cle_a, obligatoire=False), donnees.Alpha8(cle_b, obligatoire=False)
		return (a, b) if a is not None and b is not None else None

	def Modele(self):
		return self._entree()[0]

	def Attributs(self):
		"""Attributs par sommet du maillage (formes, bord, uv, pose, p, triangles), float32."""
		return self._entree()[1]

	def Cadre(self, index):
		"""vec4 (cx, cy, ln échelle, angle) du cadre des yeux de A (0) ou de B (1), pour le GPU."""
		return self._entree()[2][index]

	def Pose(self, index):
		"""vec4 (cx, cy, cz, ln échelle) du cadre de pose 3D de A (0) ou de B (1)."""
		return self._entree()[3]['poseA' if index == 0 else 'poseB']

	def Quat(self, index):
		"""Quaternion (x, y, z, w) de la pose de A (0) ou de B (1), même hémisphère."""
		return self._entree()[3]['quatA' if index == 0 else 'quatB']

	def Options(self):
		"""vec4 du vertex shader : trajet de pose (1/0), profondeur (1/0), écart des yeux moyen
		en px (décalage des anneaux = niveau × 0,25 × écart), échelle de profondeur vers le monde."""
		modele = self.Modele()
		d = self.Drapeaux()
		return (1.0 if modele['pose'] is not None else 0.0, 1.0 if d['profondeur'] else 0.0,
			float(modele['ecart_yeux']), ECHELLE_PROFONDEUR)

	# -- Garde (spec §4.8) ----------------------------------------------------------------

	def Seuils(self):
		p = self.ownerComp.par
		return {'inversion': p.Gardeinversion.eval(), 'repli': p.Garderepli.eval(),
			'effondrement': p.Gardeeffondrement.eval(), 'texture': p.Gardetexture.eval()}

	def Garde(self):
		"""Décision de compatibilité du Morphing complet sur le trajet rendu (33 positions) :
		statut (bonne, adaptée, refusée), score, raison, avertissement, et les mesures."""
		modele = self.Modele()
		seuils = self.Seuils()
		canonique = bool(self.ownerComp.par.Gardecanonique.eval())
		cle = (id(modele), tuple(sorted(seuils.items())), canonique)
		if self._garde[0] == cle:
			return dict(self._garde[1])
		decision = self._module().decision_garde(modele['garde'], seuils, canonique=canonique)
		g = modele['garde']
		decision.update({'paire': self.ownerComp.par.Paire.eval(),
			'inversions': g['canonique']['inversionArea'], 'replis': g['trajet']['foldArea'],
			'effondrement': g['trajet']['collapseArea'], 'occultation': g['trajet']['occludedArea'],
			'retournee_v20': g['trajet']['flipArea'], 'texture_non_observee': g['canonique']['unobservedPeak'],
			'texture_pic_t': g['canonique']['unobservedPeakAt'],
			'cadres': g['cadres'], 'anneau': modele['anneau']['quantite_moyenne'],
			'rayons': modele['anneau']['rayons'], 'trajet': modele['trajet_pose'],
			'yeux': tuple(modele['ouvertures_yeux']), 'triangles': len(modele['triangles'])})
		self._garde = (cle, decision)
		return dict(decision)

	def Bloquee(self):
		"""Vrai si la garde refuse la paire : le morph et le taquin sont bloqués (spec §4.8)."""
		return not self.Garde()['accepte']

	# -- Animation (prototype étape 0 : ENDPOINT_CYCLE, rampe de 1,2 s) -----------------

	def TEffectif(self, phase, rampe):
		"""t affiché. Sans lecture : le curseur T. En lecture : rampe de démarrage lissée du
		curseur vers A (exactement 0 à la fin), puis l'aller-retour 0 → 1 → 0 avec pauses
		exactes ; la phase ne compte qu'après la rampe (première pause sur A exacte, J3).
		Paire refusée par la garde : 0 (photo 1)."""
		p = self.ownerComp.par
		t = p.T.eval()
		if self.Bloquee():
			return 0.0
		if not p.Play.eval():
			return t
		valeur = self._module().t_anime(t, phase, rampe, p.Traversee.eval(), p.Pause.eval())
		self.DernierT = valeur
		return valeur

	def Index(self, t):
		"""Entrée du Switch TOP extremites : 0 = A exact, 1 = rendu, 2 = B exact.
		Paire refusée : 0 (le morph n'est pas montré)."""
		if self.Bloquee():
			return 0
		return 0 if t <= SEUIL_EXTREMITE else (2 if t >= 1 - SEUIL_EXTREMITE else 1)

	def Fige(self):
		"""« Arrêter et figer » : arrête l'animation ; suivi_lecture recopie alors la dernière
		position affichée dans le curseur T (l'image reste celle qui était visible)."""
		self.ownerComp.par.Play = False

	def Demarre(self):
		"""« Démarrer l'animation » : rampe depuis le curseur vers A, puis la phase repart de 0."""
		self.ownerComp.par.Play = True

	def SurLecture(self, actif):
		"""Appelé par suivi_lecture quand Play change : à l'arrêt, le curseur T prend la
		dernière position animée affichée (DernierT), donc l'image ne saute pas."""
		if not actif:
			self.ownerComp.par.T = round(self.DernierT, 6)

	def Statut(self):
		"""Statut du mode (spec §4.10), avec la décision de la garde (§4.8)."""
		a, b = self.Paire()
		g = self.Garde()
		if not g['accepte']:
			return '%s Raison : %s (score %d/100).' % (MESSAGE_BLOCAGE, g['raison'], g['score'])
		t = self.ownerComp.op('t_effectif')['t'].eval()
		mode = 'OKLab' if self.ownerComp.par.Oklab.eval() else 'lumière linéaire (V20)'
		avis = ' · %s' % g['avertissement'] if g['avertissement'] else ''
		return ('Morphing complet · %s → %s · %d %% · mélange %s · paire %s %d/100%s · '
			'le score vérifie la géométrie, pas le naturel · qualité visuelle à vérifier'
			% (a, b, round(t * 100), mode, g['statut'], g['score'], avis))
