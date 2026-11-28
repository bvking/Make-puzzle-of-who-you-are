"""ApercuExt : écran technique du jalon J0 (spec §9, J0).

Deux portraits préparés côte à côte, repères MediaPipe dessinés par le GPU (GLSL TOP),
légende avec les crédits des photographies. Les repères viennent de l'extension de donnees
par le Script CHOP « reperes », recalculé et jamais sauvegardé.

Capture(chemin) : outil de développement ; enregistre l'image de l'écran dans un fichier PNG
local (par défaut morphing_td/docs/captures/). À n'utiliser qu'avec p03 à p05.
"""
import os
import time


class ApercuExt:
	"""Écran technique : état = dernière capture enregistrée."""

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self.DerniereCapture = ''

	def Capture(self, chemin=''):
		if not chemin:
			nom = 'ecran-technique-%s.png' % time.strftime('%Y%m%d-%H%M%S')
			chemin = os.path.join(project.folder, 'morphing_td', 'docs', 'captures', nom)
		self.ownerComp.op('ecran').save(chemin, asynchronous=False)
		self.DerniereCapture = chemin
		return chemin
