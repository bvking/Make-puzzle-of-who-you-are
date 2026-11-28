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
	Repères affichés (x, y en pixels de l'image 768, y vers le HAUT pour le rendu), 478 échantillons.
	Vide pendant l'enregistrement du .toe (aucune donnée de visage dans le fichier) et sans visage.
	"""
	scriptOp.clear()
	ext = scriptOp.parent().ext.ReperesExt
	ext.Version   # dépendance : recuit à chaque nouveau résultat retenu
	if parent.App.Sauvegarde or not ext.Present or ext.Affiche is None:
		# Aucun repère : un seul point hors champ (les canaux x et y existent toujours).
		scriptOp.numSamples = 1
		scriptOp.appendChan('x').vals = [-1000.0]
		scriptOp.appendChan('y').vals = [-1000.0]
		return
	pts = ext.Affiche
	scriptOp.numSamples = pts.shape[0]
	scriptOp.appendChan('x').vals = pts[:, 0].tolist()
	scriptOp.appendChan('y').vals = (ext.COTE - pts[:, 1]).tolist()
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
