"""AppExt : extension du COMP racine « app » (parentshortcut App).

Rôle (spec §5.2) : machine d'états des parcours, session, génération, purge globale.
Jalon J0 : seul l'écran technique existe ; Go() et Purge() sont les points d'entrée minimaux.

État de session : attributs Python de cette extension uniquement.
Jamais op.store()/fetch() ni StorageManager (ils seraient sauvegardés dans le .toe).
"""
import TDFunctions as TDF


class AppExt:
	"""Machine d'états de l'application (minimale au jalon J0)."""

	ECRANS = ('technique',)

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		# Numéro de génération : chaque tâche le porte ; Purge() l'incrémente.
		TDF.createProperty(self, 'Generation', value=0, dependable=True, readOnly=False)
		# Écran courant (dépendable : une expression peut le lire).
		TDF.createProperty(self, 'Ecran', value='technique', dependable=True, readOnly=False)
		# Vrai pendant l'enregistrement du .toe : les opérateurs scriptés se vident.
		TDF.createProperty(self, 'Sauvegarde', value=False, dependable=True, readOnly=False)

	def Go(self, ecran):
		"""Change d'écran. Lève une erreur visible si l'écran n'existe pas."""
		if ecran not in self.ECRANS:
			raise ValueError('Écran inconnu : %r' % (ecran,))
		self.Ecran = ecran

	def Purge(self):
		"""Oublie l'état de session. Au J0, aucune donnée privée n'existe encore."""
		self.Generation += 1

	# -- Sauvegarde sans donnée de visage (spec §5.7) ------------------------------
	# Mesuré au J0 (build 2025.33230) : un Script CHOP enregistre ses canaux dans le .toe.
	# Contrat : tout opérateur scripté qui produit des données de visage lit la propriété
	# dépendable parent.App.Sauvegarde et ne produit RIEN quand elle vaut True.
	# L'Execute DAT « cycle_de_vie » appelle AvantSauvegarde() puis ApresSauvegarde().

	def _OperateursScriptes(self):
		return [o for o in self.ownerComp.findChildren()
			if o.OPType in ('scriptCHOP', 'scriptSOP', 'scriptDAT', 'scriptTOP', 'scriptPOP')]

	# Jalon J7 (direct) : composants qui ont leur propre routine de sauvegarde.
	#   consentement : cases enregistrées à 0 (la séance garde son consentement) ;
	#   capture      : case « Activer la caméra » enregistrée à 0 ;
	#   worker_ia    : table du WebSocket DAT vidée.
	# Les repères vivent dans les attributs de ReperesExt (jamais sauvegardés) ; le Script CHOP
	# reperes_direct/points ne produit rien pendant l'enregistrement (contrat ci-dessus).
	# J8 : mode2_embellir écrit l'option « Rajeunissement avancé » et son acquittement à 0 (état « désactivé ») ;
	# ses Script TOP/CHOP/SOP du rajeunissement (Δ, coordonnées de texture, repères) ne produisent rien.
	COMPOSANTS_SAUVEGARDE = ('consentement', 'capture', 'worker_ia', 'mode2_embellir')

	def _Composants(self):
		return [c for c in (self.ownerComp.op(n) for n in self.COMPOSANTS_SAUVEGARDE) if c is not None]

	def AvantSauvegarde(self):
		self.Sauvegarde = True
		for c in self._Composants():
			c.AvantSauvegarde()
		for o in self._OperateursScriptes():
			o.cook(force=True)

	def ApresSauvegarde(self):
		self.Sauvegarde = False
		for c in self._Composants():
			c.ApresSauvegarde()
		for o in self._OperateursScriptes():
			o.cook(force=True)

	def Demarrage(self):
		"""Ouverture du projet : aucune caméra sans un nouveau geste de la personne (spec §4.4)."""
		cons, cap = self.ownerComp.op('consentement'), self.ownerComp.op('capture')
		if cons is not None:
			cons.par.Accepte = False
			cons.par.Majeur = False
			cons.par.Age = 0          # âge déclaré (J8) : jamais repris d'un fichier
		if cap is not None:
			cap.par.Active = False
		m2 = self.ownerComp.op('mode2_embellir')
		if m2 is not None and m2.par['Franactive'] is not None:
			m2.par.Franactive = False    # rajeunissement avancé (J8) : jamais actif à l'ouverture
			m2.par.Franacquitte = False

	def Fermeture(self):
		"""Fermeture du projet : arrêt des workers (attente bornée), effacement des repères et des Δ FRAN."""
		w, r = self.ownerComp.op('worker_ia'), self.ownerComp.op('reperes_direct')
		m2 = self.ownerComp.op('mode2_embellir')
		if m2 is not None and m2.op('fran') is not None:
			m2.op('fran').ext.FranExt.ArreteEtAttend()
		if w is not None:
			w.ArreteEtAttend()
		if r is not None:
			r.Purge()
