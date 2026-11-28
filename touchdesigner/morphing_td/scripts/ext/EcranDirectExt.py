"""EcranDirectExt : écran de présentation du direct, COMP « ecran_direct » (parentshortcut Ecran).

Fenêtre de la vue Perform (F1) : l'image de sortie plein cadre (vue « Direct » : mode 2, avec
l'étiquette « Image modifiée par IA » incrustée dans l'image) et une ligne d'état (étape, i/s,
worker, source). Les vues techniques restent accessibles par le paramètre Vue (repères en direct,
écran technique J0/J1). Aucune donnée de visage : seulement des noms d'état et des compteurs.
"""


class EcranDirectExt:

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp

	def Statut(self, tic=0):
		"""Ligne d'état. tic (trame / 15) : dépendance visible, réévaluée 4 fois par seconde."""
		app = self.ownerComp.parent()
		m2, w, cap = app.op('mode2_embellir'), app.op('worker_ia'), app.op('capture')
		fps = self.ownerComp.op('perf')['fps']
		source = 'test (%s)' % cap.par.Portrait.eval() if cap.EstTest() else (
			'caméra' if cap.CameraAutorisee() else 'caméra coupée')
		visage = 'visage suivi' if m2.ext.Mode2Ext.Present else 'aucun visage'
		vue = self.ownerComp.par.Vue.eval()
		if vue != 'direct':
			return 'Vue technique : %s · %d i/s · worker : %s · source : %s' % (
				self.ownerComp.par.Vue.menuLabels[self.ownerComp.par.Vue.menuIndex], round(fps[0]) if fps is not None else 0,
				w.Etat, source)
		return 'Mode 2 en direct · %s · %s · %d i/s · worker : %s · source : %s' % (
			m2.ext.Mode2Ext.Etape, visage, round(fps[0]) if fps is not None else 0, w.Etat, source)
