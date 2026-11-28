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
	Repères affichés (reperes_direct, calés sur l'image « entree ») : 478 échantillons, canaux x et y
	en pixels de l'image 768, y vers le HAUT (repère GLSL). Toujours 478 échantillons (zéros sans
	visage) : le texture buffer uPts des shaders a toujours la bonne taille.
	Zéros pendant l'enregistrement du .toe (aucune donnée de visage dans le fichier).
	"""
	scriptOp.clear()
	ext = scriptOp.parent().ext.Mode2Ext
	scriptOp.parent().parent().op('reperes_direct').ext.ReperesExt.Version   # dépendance : nouveau résultat
	pts = None if parent.App.Sauvegarde else ext.PointsHaut()
	scriptOp.numSamples = 478
	x = scriptOp.appendChan('x')
	y = scriptOp.appendChan('y')
	if pts is None:
		x.vals = [0.0] * 478
		y.vals = [0.0] * 478
		return
	x.vals = pts[:, 0].tolist()
	y.vals = pts[:, 1].tolist()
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
