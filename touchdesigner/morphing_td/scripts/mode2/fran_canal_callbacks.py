"""
WebSocket DAT Callbacks — « fran/canal » (client du worker FRAN, 127.0.0.1, jalon J8).

Messages texte (JSON, sans donnée de visage : états, durées, codes) → FranExt.RecuTexte ;
messages binaires (Δ demi-flottant FRD1, coordonnées de texture FRM1, contrôle FRV1) → FranExt.RecuBinaire,
JAMAIS rangés dans la table du DAT (limitée à 1 ligne, vidée avant chaque sauvegarde).

me - this DAT

dat - the WebSocket DAT
"""

def onConnect(dat: websocketDAT):
	"""
	Called when a WebSocket connection is established.
	"""
	dat.parent().ext.FranExt.Connecte()
	return

def onDisconnect(dat: websocketDAT):
	"""
	Called when a WebSocket connection is disconnected.
	"""
	dat.parent().ext.FranExt.Deconnecte()
	return

def onReceiveText(dat: websocketDAT, rowIndex: int, message: str):
	"""
	Called when a text frame message is received. Only text frame messages 
	will be handled in this function.
	
	Args:
		dat: The DAT that received a message
		rowIndex: The row number the message was placed into
		message: A unicode representation of the text
	"""
	dat.parent().ext.FranExt.RecuTexte(message)
	return


def onReceiveBinary(dat: websocketDAT, contents: bytes):
	"""
	Called when a binary frame message is received. Only binary frame 
	messages will be handled in this function.
	
	Args:
		dat: The DAT that received a message
		contents: A byte array of the message contents
	"""
	# Δ et coordonnées de texture (données de visage) : jamais rangés dans la table, transmis à FranExt.
	dat.parent().ext.FranExt.RecuBinaire(contents)
	return

def onReceivePing(dat: websocketDAT, contents: bytes):
	"""
	Called when a ping message is received. Only ping messages will be 
	handled in this function.
	
	Args:
		dat: The DAT that received a message
		contents: A byte array of the message contents
	"""
	dat.sendPong(contents) # send a reply with same message
	return

def onReceivePong(dat: websocketDAT, contents: bytes):
	"""
	Called when a pong message is received. Only pong messages will be 
	handled in this function.
	
	Args:
		dat: The DAT that received a message
		contents: A byte array of the message content
	"""
	return

def onMonitorMessage(dat: websocketDAT, message: str):
	"""
	Called to monitor the websocket status messages.
	
	Args:
		dat: The DAT that received a message
		message: A unicode representation of the message
	"""
	return
