"""
Execute DAT « fran/cycle » (rajeunissement avancé FRAN, jalon J8).

Fin de trame : chien de garde et santé du worker FRAN, capture de l'image figée (image EXACTE affichée et
ses repères, après la cuisson de la trame), effacements automatiques (visage perdu, source, âge, plusieurs
visages, workers), vérification de parité (source TEST), état lisible.

me - this DAT

Make sure the corresponding toggle is enabled in the Execute DAT.
"""

def onStart():
	"""
	Called when the project starts.
	"""
	return

def onCreate():
	"""
	Called when the DAT is created.
	"""
	return

def onExit():
	"""
	Called when the project exits.
	"""
	return

def onFrameStart(frame: int):
	"""
	Called at the start of each frame.
	
	Args:
		frame: The current frame number
	"""
	return

def onFrameEnd(frame: int):
	"""
	Called at the end of each frame.
	
	Args:
		frame: The current frame number
	"""
	me.parent().ext.FranExt.FinDeTrame()
	return

def onPlayStateChange(state: bool):
	"""
	Called when the play state changes.
	
	Args:
		state: False if the timeline was just paused
	"""
	return

def onDeviceChange():
	"""
	Called when a device change occurs.
	"""
	return

def onProjectPreSave():
	"""
	Called before the project is saved.
	"""
	return

def onProjectPostSave():
	"""
	Called after the project is saved.
	"""
	return
