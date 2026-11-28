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
	Réglages de la trame (un échantillon par canal) : force s, gains saturants de chaque composante,
	portes des yeux, W, σ des flous, boîte du visage. Calculés par Mode2Ext.Reglages (une fois par
	trame). Zéros pendant l'enregistrement du .toe.
	"""
	scriptOp.clear()
	ext = scriptOp.parent().ext.Mode2Ext
	vals = ext.ReglagesNuls() if parent.App.Sauvegarde else ext.Reglages(int(absTime.frame))
	scriptOp.numSamples = 1
	for nom, v in vals.items():
		scriptOp.appendChan(nom).vals = [float(v)]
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
