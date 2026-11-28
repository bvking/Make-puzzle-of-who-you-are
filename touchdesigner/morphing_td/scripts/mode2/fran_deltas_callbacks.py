"""
Script TOP Callbacks — « fran/delta1 » et « fran/delta2 » (rajeunissement avancé FRAN, jalon J8).

Δ1 (A′, −5 ans) ou Δ2 (A″, −10 ans) calculé par le worker FRAN sur l'image figée : 512² RGB demi-flottant
(signé), ligne 0 = bas (copyNumpyArray), gardé en mémoire par FranExt (jamais dans un DAT ni un fichier).
Sans Δ, et PENDANT L'ENREGISTREMENT DU .TOE (parent.App.Sauvegarde) : une texture 8 × 8 nulle.
Le nom de l'opérateur choisit k (delta1 → 1, delta2 → 2). Recuit quand FranExt.Version change.

me - this DAT

scriptOp - the OP which is cooking
"""

import numpy

_VIDE = numpy.zeros((8, 8, 4), numpy.float32)

# press 'Setup Parameters' in the OP to call this function to re-create 
# the parameters.
def onSetupParameters(scriptOp: scriptTOP):
	"""
	Called to setup custom parameters for the Script TOP.
	"""
	return

def onPulse(par: Par):
	"""
	Called when a custom pulse parameter is pushed.
	
	Args:
		par: The parameter that was pulsed
	"""
	return


def onCook(scriptOp: scriptTOP):
	"""
	Called when the Script TOP needs to cook.
	"""
	ext = parent.Fran.ext.FranExt
	ext.Version   # dépendance : recuit à chaque nouveau Δ ou effacement
	a = None if parent.App.Sauvegarde else ext.Texture(scriptOp.name)
	scriptOp.copyNumpyArray(_VIDE if a is None else a)   # tableau C-contigu (jamais une vue np.flipud)
	return

def onGetCookLevel(scriptOp: scriptTOP) -> CookLevel:
	"""
	Sets the scriptOp's cook level, the conditions necessary to cause a cook.

	Return one of the following:
		CookLevel.AUTOMATIC - inputs changed and output being used. 
							 TD default behavior.
		CookLevel.ON_CHANGE - inputs changed, output used or not.
		CookLevel.WHEN_USED - every frame when output is being used
		CookLevel.ALWAYS - every frame
	"""

	return CookLevel.AUTOMATIC
