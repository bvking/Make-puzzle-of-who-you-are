"""
Script CHOP « reperes » : repères des deux visages de l'écran technique (J0).

Sortie : 6 canaux (ax, ay, ak, bx, by, bk) x 514 échantillons (478 repères + 36 points de
l'anneau de tête), en pixels de l'image préparée 768², y vers le BAS (convention image).
k : 0 repère, 1 point clé, 2 anneau de tête (-1 = masqué), 3 ovale du visage.
Les valeurs viennent de l'extension de donnees ; recalculées, jamais sauvegardées.

me - this DAT
scriptOp - the OP which is cooking
"""

from typing import Any

import numpy as np

# Coins des yeux, centres des iris, commissures, pointe du nez, menton, front.
POINTS_CLES = (33, 133, 362, 263, 468, 473, 61, 291, 1, 152, 10)

# press 'Setup Parameters' in the OP to call this function to re-create the
# parameters.
def onSetupParameters(scriptOp: scriptCHOP):
	"""
	Called to setup custom parameters for the Script CHOP.
	"""
	# Aucun paramètre propre : les réglages sont sur le COMP apercu (Visagea, Visageb, Anneau).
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
	apercu = scriptOp.parent()
	scriptOp.clear()
	# Pendant l'enregistrement du .toe : aucune donnée (un Script CHOP est sauvegardé).
	if apercu.parent.App.ext.AppExt.Sauvegarde:
		return
	ext = apercu.par.Donnees.eval().ext.DonneesExt
	ext.Version  # lecture dépendable : recuit quand les données sont rechargées
	ovale = list(ext.Topology()['faceOval'])
	anneau = apercu.par.Anneau.eval()
	scriptOp.numSamples = 478 + 36
	for prefixe, par in (('a', apercu.par.Visagea), ('b', apercu.par.Visageb)):
		cle = par.eval()
		lm = ext.Landmarks(cle)
		ring = ext.HeadRing(cle)
		k = np.zeros(478 + 36, dtype=np.float32)
		k[ovale] = 3
		k[list(POINTS_CLES)] = 1
		k[478:] = 2 if anneau else -1
		valeurs = (np.concatenate([lm[:, 0], ring[:, 0]]), np.concatenate([lm[:, 1], ring[:, 1]]), k)
		for nom, v in zip('xyk', valeurs):
			scriptOp.appendChan(prefixe + nom).vals = v.tolist()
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
