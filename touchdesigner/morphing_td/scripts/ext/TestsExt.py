"""TestsExt : tests de fumée du projet (développement, spec §5.2 et §8.2).

Lancer() vérifie le socle du jalon J0 et range le résultat dans les attributs
Resultats (liste de (nom, ok, détail)) et Resume ('réussis/total'). Rien n'est stocké
dans l'opérateur ni dans un DAT. Les images lues sont uniquement p03, p04 et p05.
"""
import os

import cv2
import numpy as np

AUTORISEES = ('open-laugh', 'brow-frown', 'closed-eyes')
INTERDITES = ('closed-mouth', 'teeth-smile')


class TestsExt:
	"""Tests de fumée ; état = derniers résultats."""

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		self.Resultats = []
		self.Resume = 'non lancé'

	def Lancer(self):
		app = self.ownerComp.par.Racine.eval()
		dn = app.op('donnees')
		res = []

		def verifie(nom, ok, detail=''):
			res.append((nom, bool(ok), detail))

		verifie('donnees.cles', tuple(dn.Cles) == AUTORISEES, repr(dn.Cles))
		dossier = os.path.join(project.folder, dn.par.Dossier.eval())
		noms = sorted(os.listdir(dossier))
		with open(os.path.join(dossier, 'landmarks.json'), encoding='utf-8') as f:
			texte = f.read()
		mauvais = [n for n in noms if any(k in n for k in INTERDITES)] + \
			[k for k in INTERDITES if k in texte] + [n for n in noms if n.lower() in ('p01.jpg', 'p02.jpg')]
		verifie('donnees.aucune_interdite', not mauvais, repr(mauvais))

		formes = []
		for cle in AUTORISEES:
			lm = dn.Landmarks(cle)
			formes.append(lm.shape == (478, 3) and np.isfinite(lm).all()
				and lm[:, :2].min() >= 0 and lm[:, :2].max() <= 768)
		verifie('reperes.forme_pixels', all(formes), repr(formes))

		topo = dn.Topology()
		tri = np.asarray(topo['triangles'])
		verifie('topologie.triangles', tri.shape == (852, 3) and tri.max() < 468 and tri.min() >= 0,
			'%r max %d' % (tri.shape, tri.max()))
		verifie('topologie.ovale', len(set(topo['faceOval'])) == 36, '')

		ecarts = []
		for cle in AUTORISEES:
			top = dn.Image(cle)
			ok_res = (top.width, top.height) == (768, 768) and not top.errors()
			png = cv2.imread(os.path.join(dossier, 'prepared-%s.png' % cle), cv2.IMREAD_UNCHANGED)
			png = cv2.cvtColor(png, cv2.COLOR_BGRA2RGBA)
			arr = np.flipud(top.numpyArray())  # rangée 0 du TOP = bas de l'image
			niveaux = np.rint(arr * 255.0).astype(np.int16)
			ecart = int(np.abs(niveaux - png.astype(np.int16)).max())
			ecarts.append((cle, ok_res, ecart))
		verifie('images.768', all(e[1] for e in ecarts), repr(ecarts))
		verifie('images.bit_a_bit', all(e[2] == 0 for e in ecarts), 'écart max en niveaux : %r' % [e[2] for e in ecarts])

		absolus, verrous, stockages, grands = [], [], [], []
		# Contenu d'usine de TouchDesigner (ex. l'icône d'un Camera COMP, fileinPOP qui lit
		# app.samplesFolder + '/Geo/defcam.tog') : chemin du logiciel, pas une donnée du projet.
		usine = td.app.samplesFolder
		for o in [app] + app.findChildren():
			for p in o.pars():
				if p.style in ('File', 'Folder'):
					v = p.eval()  # valeur résolue, constante ou expression
					if (isinstance(v, str) and (v.startswith('/') or (len(v) > 1 and v[1] == ':'))
							and not v.startswith(usine)):
						absolus.append(p.owner.path + ':' + p.name)
			if getattr(o, 'lock', False):
				verrous.append(o.path)
			if o.storage:
				stockages.append(o.path)
			if o.family == 'TOP' and (o.width > 1280 or o.height > 1280):
				grands.append(o.path)
		verifie('chemins.relatifs', not absolus, repr(absolus))
		verifie('aucun.verrou', not verrous, repr(verrous))
		verifie('aucun.stockage', not stockages, repr(stockages))
		verifie('tops.max_1280', not grands, repr(grands))
		verifie('couleur.pass_through', 'PASS_THROUGH' in str(project.workingColorSpace),
			str(project.workingColorSpace))

		# -- Jalon J2 : moteur « Morphing complet » 2D (morph2d) ------------------------
		mo = app.op('morph2d')
		mg = mo.op('morph_geometrie').module
		topo = dn.Topology()
		decisions = {}
		for nom_paire, (ka, kb) in mo.ext.MorphExt.Paires.items():
			mod = mg.construire(dn.Landmarks(ka), dn.Landmarks(kb), dn.HeadRing(ka), dn.HeadRing(kb),
				topo['triangles'], topo['faceOval'])
			decisions[nom_paire] = (mod['usable'], len(mod['triangles']), len(mod['bruts_a']))
		symetrie = all(decisions[p] == decisions['_'.join(reversed(p.split('_')))] for p in decisions)
		attendues = {'p03_p04': True, 'p03_p05': False, 'p04_p05': True}   # garde V20 (replis ≤ 4 %)
		verifie('morph.geometrie_6_paires', symetrie and all(decisions[p][0] == v for p, v in attendues.items())
			and all(d[2] == 586 for d in decisions.values()), repr(decisions))
		verifie('morph.extremites_switch', mo.Index(0.0) == 0 and mo.Index(0.0001) == 0 and mo.Index(0.5) == 1
			and mo.Index(0.9999) == 2 and mo.Index(1.0) == 2
			and [[c.owner.name for c in ic.connections] for ic in mo.op('extremites').inputConnectors][:3] == [['sel_a'], ['rendu'], ['sel_b']],
			'index 0/1/2 et entrées sel_a, rendu, sel_b')
		cyc = [mg.cycle_extremites(x) for x in (0.0, 0.3, 2.65, 3.0, 5.29, 5.3 + 0.2)]
		verifie('morph.cycle_pauses', cyc[0] == 0.0 and cyc[1] == 0.0 and cyc[2] == 1.0 and cyc[3] == 1.0
			and 0 < cyc[4] < 0.01 and cyc[5] == 0.0, repr([round(c, 4) for c in cyc]))
		sop = mo.op('maillage/maillage_sop')
		appext = app.ext.AppExt
		appext.Sauvegarde = True
		sop.cook(force=True)
		vide = sop.numPoints == 0 and sop.numPrims == 0
		appext.Sauvegarde = False
		sop.cook(force=True)
		verifie('morph.maillage_vide_a_la_sauvegarde', vide and sop.numPoints == 586, 'pendant : vide=%r ; après : %d points' % (vide, sop.numPoints))

		self.Resultats = res
		reussis = sum(1 for r in res if r[1])
		self.Resume = '%d/%d' % (reussis, len(res))
		return self.Resume
