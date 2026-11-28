"""EcranDirectExt : écran de présentation du direct, COMP « ecran_direct » (parentshortcut Ecran).

Fenêtre de la vue Perform (F1) : l'image de sortie plein cadre (vue « Direct » : mode 2, avec
l'étiquette « Image modifiée par IA » incrustée dans l'image) et une ligne d'état (étape, état du
visage, i/s, worker, source). Les vues techniques restent accessibles par le paramètre Vue (repères en
direct, écran technique J0/J1). Aucune donnée de visage : seulement des noms d'état et des compteurs.
J8 : la ligne d'état dit pourquoi la retouche est suspendue (âge déclaré requis, plusieurs visages,
visage au bord du cadre…) ; sa police est choisie comme celle de l'étiquette (signes ′ ″ ‴, repli).
"""


class EcranDirectExt:

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		# Police de la ligne d'état : même choix que l'étiquette du mode 2 (module embellir_direct),
		# écrite comme constante à chaque démarrage (un menu de police lié par expression peut retomber
		# en silence sur une autre police au rendu d'un Text COMP).
		etat = self.ownerComp.op('etat')
		lib = self.ownerComp.parent().op('mode2_embellir').op('embellir_direct').module
		police, self.Substitutions = lib.choisir_police(list(etat.par.font.menuNames), etat.par.font.eval())
		if etat.par.font.eval() != police or etat.par.font.mode != ParMode.CONSTANT:
			etat.par.font = police
		self.Police = police

	def Statut(self, tic=0):
		"""Ligne d'état. tic (trame / 15) : dépendance visible, réévaluée 4 fois par seconde."""
		app = self.ownerComp.parent()
		m2, w, cap = app.op('mode2_embellir'), app.op('worker_ia'), app.op('capture')
		x2 = m2.ext.Mode2Ext
		fps = self.ownerComp.op('perf')['fps']
		portrait = {'open-laugh': 'p03', 'brow-frown': 'p04', 'closed-eyes': 'p05', 'deux': 'p03 + p05'}
		source = 'test %s' % portrait.get(cap.par.Portrait.eval(), cap.par.Portrait.eval()) if cap.EstTest() else (
			'caméra' if cap.CameraAutorisee() else 'caméra coupée')
		vue = self.ownerComp.par.Vue.eval()
		if vue != 'direct':
			texte = 'Vue technique : %s · %d i/s · worker : %s · %s' % (
				self.ownerComp.par.Vue.menuLabels[self.ownerComp.par.Vue.menuIndex], round(fps[0]) if fps is not None else 0,
				w.Etat, source)
		else:
			texte = 'Mode 2 en direct · %s · %s · %d i/s · worker : %s · %s' % (
				x2.Etape, x2.EtatVisage(), round(fps[0]) if fps is not None else 0, w.Etat, source)
			if m2.par.Franactive.eval():      # J8 : état du rajeunissement avancé (aucune donnée de la personne)
				texte += ' · rajeunissement : %s' % m2.op('fran').ext.FranExt.EtatCourt()
		for a, b in self.Substitutions.items():
			texte = texte.replace(a, b)
		return texte
