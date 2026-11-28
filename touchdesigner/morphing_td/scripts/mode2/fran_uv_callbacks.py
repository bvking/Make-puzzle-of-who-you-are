"""
Script CHOP Callbacks — « fran/uv_fige » (rajeunissement avancé FRAN, jalon J8).

Coordonnées de texture des 478 repères de l'IMAGE FIGÉE dans la texture du Δ (affine du recadrage FRAN,
u = x/1024, v = 1 − y/1024), calculées par le worker : 478 échantillons, canaux u, v (texture buffer uUV
du GLSL MAT). Zéros sans Δ et pendant l'enregistrement du .toe. Recuit quand FranExt.Version change.

me - this DAT

scriptOp - the OP which is cooking
"""

from typing import Any

# press 'Setup Parameters' in the OP to call this function to re-create the
# parameters.
def onSetupParameters(scriptOp: scriptCHOP):
	"""
	Called to setup custom parameters for the Script CHOP.
	"""
	return

def onPulse(par: Any):
	"""
	Called when a custom pulse parameter is pushed.
	
	Args:
		par: The parameter that was pulsed
	"""
	return

def onCook(scriptOp: scriptCHOP):
	"""
	Called when the Script CHOP needs to cook.
	"""
	scriptOp.clear()
	ext = parent.Fran.ext.FranExt
	ext.Version   # dépendance
	uv = None if parent.App.Sauvegarde else ext.UV()
	scriptOp.numSamples = 478
	for j, nom in enumerate(('u', 'v')):
		scriptOp.appendChan(nom).vals = [0.0] * 478 if uv is None else uv[:, j].tolist()
	return

def onGetCookLevel(scriptOp: scriptCHOP) -> CookLevel:
	"""
	Sets the scriptOp's cook level, the conditions necessary to cause a cook.

	Return one of the following:
		CookLevel.AUTOMATIC - inputs changed and output being used. TD default
							  behavior.
		CookLevel.ON_CHANGE - inputs changed, output used or not.
		CookLevel.WHEN_USED - every frame when output is being used
		CookLevel.ALWAYS - every frame
	"""

	return CookLevel.AUTOMATIC
