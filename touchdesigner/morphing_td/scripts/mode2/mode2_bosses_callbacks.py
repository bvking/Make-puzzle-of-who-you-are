"""
Script CHOP Callbacks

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
	page = scriptOp.appendCustomPage('Custom')
	p = page.appendFloat('Valuea', label='Value A')
	p = page.appendFloat('Valueb', label='Value B')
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
	Bosses gaussiennes de la déformation : 12 échantillons, canaux cx, cy, vx, vy (pixels, y vers le
	HAUT). Échantillon 2i = centre et vecteur de la bosse i, échantillon 2i + 1 : cx = σ (uniforme
	uBosses[12] du shader embellir_deformation). Zéros sans visage, à s = 0 et pendant l'enregistrement.
	"""
	scriptOp.clear()
	ext = scriptOp.parent().ext.Mode2Ext
	b = ext.Bosses(int(absTime.frame))
	if parent.App.Sauvegarde:
		b = b * 0.0
	scriptOp.numSamples = 12
	for j, nom in enumerate(('cx', 'cy', 'vx', 'vy')):
		scriptOp.appendChan(nom).vals = b[:, j].tolist()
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

	return CookLevel.ALWAYS
