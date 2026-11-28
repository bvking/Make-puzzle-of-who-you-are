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

	def AvantSauvegarde(self):
		self.Sauvegarde = True
		for o in self._OperateursScriptes():
			o.cook(force=True)

	def ApresSauvegarde(self):
		self.Sauvegarde = False
		for o in self._OperateursScriptes():
			o.cook(force=True)
