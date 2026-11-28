"""
Script CHOP Callbacks — « fran/reglages » (rajeunissement avancé FRAN, jalon J8).

Réglages de la trame (un échantillon par canal) : actif, w1, w2 (poids de Δ1 et Δ2, gain du direct
compris), gain, ans (années annoncées), dil et sigma (masque de bouche courant, px), vitesse (px/trame).
Calculés une fois par trame par Mode2Ext.Reglages → FranExt.Poids. Zéros pendant l'enregistrement.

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
	vals = parent.Embellir.ext.Mode2Ext.ReglagesFran(int(absTime.frame))
	if parent.App.Sauvegarde:
		vals = {k: 0.0 for k in vals}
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
