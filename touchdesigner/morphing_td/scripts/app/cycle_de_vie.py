"""
Execute DAT

me - this DAT

Make sure the corresponding toggle is enabled in the Execute DAT.
"""

def onStart():
	"""
	Called when the project starts.
	Cases de consentement et caméra remises à 0 (spec §4.4).
	"""
	parent.App.Demarrage()
	return

def onCreate():
	"""
	Called when the DAT is created.
	"""
	return

def onExit():
	"""
	Called when the project exits.
	Arrêt du worker et effacement des repères en mémoire (spec §5.6).
	"""
	parent.App.Fermeture()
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
	Vide les opérateurs scriptés : aucune donnée de visage dans le .toe (spec §5.7).
	"""
	parent.App.AvantSauvegarde()
	return

def onProjectPostSave():
	"""
	Called after the project is saved.
	"""
	parent.App.ApresSauvegarde()
	return
