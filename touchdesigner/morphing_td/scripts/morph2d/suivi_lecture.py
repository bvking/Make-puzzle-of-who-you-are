"""
Parameter Execute DAT « suivi_lecture » : surveille le paramètre Play de morph2d (spec §4.10).

À l'arrêt de l'animation, le curseur T prend la dernière position affichée : l'image reste
figée là où elle était (« Arrêter et figer »). Au démarrage, phase et rampe repartent de 0
(Speed CHOP phase et rampe, remis à zéro tant que Play est éteint).

me - this DAT

Make sure the corresponding toggle is enabled in the Parameter Execute DAT.
"""

from typing import Any, List

def onValueChange(par: Par, prev: Any):
	"""
	Called when a parameter value changes.
	
	Args:
		par: The Par object that has changed (use par.eval() to get current)
		prev: The previous value
	"""
	parent.Morph.SurLecture(bool(par.eval()))
	return

def onValuesChanged(changes: List[ParChange]):
	"""
	Called at end of frame with complete list of parameter changes.
	
	Args:
		changes: List of ParChange named tuples (Par, previous value)
	"""
	for c in changes:
		# use par.eval() to get current value
		par = c.par
		prev = c.prev
	return

def onPulse(par: Par):
	"""
	Called when a parameter is pulsed.
	
	Args:
		par: The Par object that was pulsed
	"""
	return

def onExpressionChange(par: Par, val: str, prev: str):
	"""
	Called when a parameter expression changes.
	
	Args:
		par: The Par object that changed
		val: The current expression value
		prev: The previous expression value
	"""
	return

def onExportChange(par: Par, val: str, prev: str):
	"""
	Called when a parameter export changes.
	
	Args:
		par: The Par object that changed
		val: The current export value
		prev: The previous export value
	"""
	return

def onEnableChange(par: Par, val: bool, prev: bool):
	"""
	Called when a parameter enable state changes.
	
	Args:
		par: The Par object that changed
		val: The current enable state
		prev: The previous enable state
	"""
	return

def onModeChange(par: Par, val: ParMode, prev: ParMode):
	"""
	Called when a parameter mode changes.
	
	Args:
		par: The Par object that changed
		val: The current ParMode
		prev: The previous ParMode
	"""
	return
