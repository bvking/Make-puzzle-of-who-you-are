"""
Script CHOP Callbacks — « fran/sommets » (rajeunissement avancé FRAN, jalon J8).

Repères AFFICHÉS de l'image courante (reperes_direct, calés sur la Cache TOP) : 478 échantillons, canaux
x, y (pixels de l'image 768, y vers le HAUT) et z (profondeur MediaPipe × 768, négatif = plus près).
Positions du maillage du transport (texture buffer uPos du GLSL MAT) et du masque de bouche courant (uPts
du shader fran_ajout). Toujours 478 échantillons (zéros sans visage) ; zéros pendant l'enregistrement.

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
	parent.App.op('reperes_direct').ext.ReperesExt.Version   # dépendance : nouveau résultat retenu
	pts = None if parent.App.Sauvegarde else ext.Sommets()
	scriptOp.numSamples = 478
	for j, nom in enumerate(('x', 'y', 'z')):
		scriptOp.appendChan(nom).vals = [0.0] * 478 if pts is None else pts[:, j].tolist()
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
