"""TestsExt : tests de fumée du projet (développement, spec §5.2 et §8.2).

Lancer() vérifie le socle du jalon J0 et range le résultat dans les attributs
Resultats (liste de (nom, ok, détail)) et Resume ('réussis/total'). Rien n'est stocké
dans l'opérateur ni dans un DAT. Les images lues sont uniquement p03, p04 et p05.
"""
import json
import os
import time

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

	@staticmethod
	def RegleLancer(source, camera_active, session, cases):
		"""Revue J8 : les tests de fumée retirent le consentement, rouvrent le projet à blanc et coupent les
		workers. Ils ne s'exécutent donc jamais pendant une vraie séance : source TEST seulement, caméra
		inactive, aucun consentement de la séance, aucune case cochée (Accepte, Majeur, « Activer la
		caméra »). Fonction pure : (autorisé, raison)."""
		if source != 'test':
			return False, 'source Caméra : repassez en source TEST'
		if camera_active:
			return False, 'caméra active'
		if session:
			return False, 'consentement de la séance donné : retirez-le d\'abord (les tests le retireraient)'
		if cases:
			return False, 'cases de consentement ou « Activer la caméra » cochées : décochez-les d\'abord'
		return True, ''

	def Lancer(self):
		app = self.ownerComp.par.Racine.eval()
		cap, cons = app.op('capture'), app.op('consentement')
		ok, raison = self.RegleLancer(cap.par.Source.eval(), bool(cap.op('camera').par.active.eval()),
			bool(cons.ext.ConsentExt.Session),
			bool(cons.par.Accepte.eval() or cons.par.Majeur.eval() or cap.par.Active.eval()))
		if not ok:
			self.Resultats = []
			self.Resume = 'refusé : ' + raison
			return self.Resume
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

		# -- Jalon J1 : cartes de préparation (donnees/cartes) ----------------------------
		self._TestsCartes(app, dn, mo, dossier, verifie)

		# -- Jalon J3 (géométrie) : garde canonique, pose 3D, profondeur, anneau, animation --
		self._TestsGeometrieJ3(app, dn, mo, verifie)

		# -- Jalon J7 (direct, partie 1) : capture, consentement, worker, repères en direct --
		self._TestsDirectJ7(app, dn, verifie)

		# -- Jalon J7 (direct, partie 2) : mode 2 A → A′ → A″ en direct, écran de présentation --
		self._TestsMode2J7(app, dn, verifie)

		# -- Jalon J8 : âge déclaré, plusieurs visages, garde des repères, étiquette, détente --
		self._TestsJ8(app, dn, verifie)

		# -- Jalon J8 (FRAN) : rajeunissement avancé en direct (logique, sauvegarde, effacement) --
		self._TestsFran(app, dn, verifie)

		self.Resultats = res
		reussis = sum(1 for r in res if r[1])
		self.Resume = '%d/%d' % (reussis, len(res))
		return self.Resume

	MODELE_SHA256 = 'c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0'

	def _TestsCartes(self, app, dn, mo, dossier, verifie):
		"""Cartes du jalon J1 : fichiers et manifestes (3 visages), TOP de la paire courante."""
		prep = os.path.join(project.folder, dn.par.Prep.eval())
		noms = sorted(os.listdir(prep)) if os.path.isdir(prep) else []
		problemes = []
		for cle in AUTORISEES:
			try:
				m = dn.ManifesteCartes(cle)
			except OSError as e:
				problemes.append('%s : %s' % (cle, e))
				continue
			v = m['verification']
			if (m['format'], m['cle'], m['modele']['sha256']) != ('morphing-td-prep-v1', cle, self.MODELE_SHA256):
				problemes.append('%s : en-tête' % cle)
			if v['final']['ecartMax'] != 0 or not v['couleursSurBlancEgalPublie']:
				problemes.append('%s : composition sur blanc ≠ portrait publié' % cle)
			if not v['distance']['exrDemi']['alphaReconstruitEcartMax'] < 0.5:
				problemes.append('%s : distance → alpha' % cle)
			for nom, (fic, _fmt, cote_px) in dn.CARTES.items():
				entree = m['cartes'].get(nom, {})
				chemin = os.path.join(prep, cle, fic)
				if entree.get('fichier') != fic or entree.get('taille') != [cote_px, cote_px]:
					problemes.append('%s/%s : manifeste' % (cle, nom))
				elif not os.path.isfile(chemin) or self._Sha256(chemin) != entree['sha256']:
					problemes.append('%s/%s : fichier absent ou SHA-256 différent' % (cle, nom))
		interdits = [n for n in noms if any(k in n for k in INTERDITES)]
		verifie('cartes.manifestes_3_visages', not problemes and not interdits and set(AUTORISEES) <= set(noms),
			repr(problemes + interdits))

		paire = tuple(mo.Paire())
		verifie('cartes.paire_courante', (dn.CleCote('a'), dn.CleCote('b')) == paire,
			'%r / %r' % ((dn.CleCote('a'), dn.CleCote('b')), paire))

		tops, relus, ecarts = [], {}, []
		for cote in ('a', 'b'):
			cle = dn.CleCote(cote)
			for nom, (fic, fmt, cote_px) in dn.CARTES.items():
				top = dn.Carte(cote, nom)
				ok = (top is not None and (top.width, top.height) == (cote_px, cote_px)
					and top.par.format.eval() == fmt and not top.errors() and not top.warnings())
				tops.append((top.name if top is not None else nom, ok))
				if not ok:
					continue
				arr = np.flipud(top.numpyArray()).astype(np.float64)  # rangée 0 du TOP = bas
				chemin = os.path.join(prep, cle, fic)
				if fic.endswith('.exr'):
					ref = dn.LireExrDemi(chemin).astype(np.float64)
					ecart = float(np.abs(arr[..., 0] - ref).max())
				else:
					im = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
					if im.ndim == 3:
						im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
					echelle = 65535.0 if im.dtype == np.uint16 else 255.0
					val = np.rint(arr * echelle)
					ecart = float(np.abs((val[..., 0] if im.ndim == 2 else val[..., :3]) - im).max())
				ecarts.append((top.name, ecart))
				relus[(cote, nom)] = arr
		verifie('cartes.tops_formats_tailles', len(tops) == 12 and all(t[1] for t in tops),
			repr([t[0] for t in tops if not t[1]]))
		verifie('cartes.relecture_exacte', len(ecarts) == 12 and all(e[1] == 0 for e in ecarts), repr(ecarts))

		decodes = []
		for cote in ('a', 'b'):
			if (cote, 'alpha') not in relus or (cote, 'couleurs') not in relus or (cote, 'distance') not in relus:
				decodes.append((cote, 'manquant'))
				continue
			alpha = relus[(cote, 'alpha')][..., 0]
			alpha8 = np.rint(alpha * 65535.0) / 257.0          # exact : fichier = alpha8 × 257
			coul = np.rint(relus[(cote, 'couleurs')][..., :3] * 255.0)
			opacite = (alpha8 / 255.0 * 255.0) / 255.0            # compositePortraitOnWhite (V20)
			compose = np.clip(np.rint(255.0 + (coul - 255.0) * opacite[..., None]), 0, 255)
			png = cv2.imread(os.path.join(dossier, 'prepared-%s.png' % dn.CleCote(cote)), cv2.IMREAD_UNCHANGED)
			png = cv2.cvtColor(png, cv2.COLOR_BGRA2RGBA)
			e_blanc = int(np.abs(compose - png[..., :3]).max())
			d = relus[(cote, 'distance')][..., 0]
			t = np.clip((1.0 - d) / 2.0, 0.0, 1.0)
			e_alpha = float(np.abs(255.0 * t * t * (3.0 - 2.0 * t) - alpha * 255.0).max())
			decodes.append((cote, e_blanc, round(e_alpha, 4)))
		verifie('cartes.decodage_sur_blanc_et_distance', all(len(x) == 3 and x[1] == 0 and x[2] < 0.5 for x in decodes),
			'(côté, écart sur blanc en niveaux, écart alpha depuis la distance) : %r' % decodes)

		ap = app.op('apercu')
		vue, glsl = ap.op('vue'), ap.op('cartes_vue')
		sources = [t.name for t in glsl.par.tops.eval()]
		verifie('cartes.vue_apercu', not glsl.errors() and 'Compiled Successfully' in ap.op('cartes_vue_info').text
			and sources == ['carte_couleurs', 'carte_alpha', 'carte_distance', 'carte_cheveux', 'carte_accessoires']
			and [[c.owner.name for c in ic.connections] for ic in vue.inputConnectors][:2] == [['legende_c'], ['cartes_legende']]
			and int(vue.par.index.eval()) == ap.par.Vue.menuIndex,
			'sources %r, vue %s' % (sources, ap.par.Vue.eval()))

	# Décisions figées de la garde canonique (spec §4.8), pour les 6 sens p03–p05, avec le
	# trajet de pose 3D, l'anneau de 36 rayons par secteurs (réglages par défaut du J3).
	# Valeurs mesurées dans TouchDesigner, identiques au prototype etape0 (moteur web).
	GARDE_FIGEE = {
		'p03_p04': ('bonne', 99, False, 0.000047156), 'p04_p03': ('bonne', 99, False, 0.000047156),
		'p03_p05': ('adaptée', 97, True, 0.0), 'p05_p03': ('adaptée', 97, True, 0.0),
		'p04_p05': ('adaptée', 96, True, 0.000041710), 'p05_p04': ('adaptée', 96, True, 0.000041710),
	}

	def _TestsGeometrieJ3(self, app, dn, mo, verifie):
		"""Jalon J3, partie géométrie (morph2d) : garde, pose 3D, profondeur, anneau, animation."""
		mg = mo.op('morph_geometrie').module
		ext = mo.ext.MorphExt
		topo = dn.Topology()
		canon = dn.Canon()
		v = canon['verification_annexe_a']
		verifie('canon.modele_officiel', len(canon['sommets']) == 468 and len(canon['triangles']) == 898
			and v['ids_identiques'] and v['ecart_max_poids'] < 1e-6 and canon['source']['sha256'].startswith('64184e22'),
			'33 indices Procrustes identiques à l\'annexe A, écart des poids %.2g' % v['ecart_max_poids'])

		# Garde canonique : décision des 6 sens, calculée comme MorphExt (pose, secteurs, 36 rayons).
		decisions = {}
		for nom, (ka, kb) in ext.Paires.items():
			mod = mg.construire(dn.Landmarks(ka), dn.Landmarks(kb), ext.AnneauTete(ka, 36), ext.AnneauTete(kb, 36),
				topo['triangles'], topo['faceOval'], canon=canon, pose=True, secteurs=True,
				alphas=(dn.Alpha8(ka), dn.Alpha8(kb)))
			d = mg.decision_garde(mod['garde'])
			decisions[nom] = (d['statut'], d['score'], bool(d['avertissement']), round(mod['garde']['canonique']['inversionArea'], 9))
		ok = all(decisions[k][:3] == f[:3] and abs(decisions[k][3] - f[3]) < 1e-8 for k, f in self.GARDE_FIGEE.items())
		verifie('garde.decisions_6_sens', ok, repr(decisions))

		# Paire refusée : morph et animation bloqués, message honnête ; puis rétablie.
		# (seuil d'effondrement abaissé sous la valeur mesurée : toutes les paires ont un peu d'effondrement)
		seuil = mo.par.Gardeeffondrement.eval()
		g0 = ext.Garde()
		mo.par.Gardeeffondrement = g0['effondrement'] / 2
		bloque = ext.Bloquee() and ext.Index(0.5) == 0 and ext.TEffectif(0.0, 0.0) == 0.0 \
			and ext.MessageBlocage in ext.Statut() and 'écraserait' in ext.Garde()['raison']
		mo.par.Gardeeffondrement = seuil
		rouvert = not ext.Bloquee() and ext.Index(0.5) == 1
		verifie('garde.blocage_paire_refusee', g0['effondrement'] > 0 and bloque and rouvert,
			'paire %s, effondrement %.2g : bloquée=%r, rétablie=%r' % (g0['paire'], g0['effondrement'], bloque, rouvert))

		# Trajet de pose 3D : utilisable, extrémités exactes (continuité à 1e-6).
		modele = ext.Modele()
		tp = modele['pose']
		debut = mg.sommets_3d(modele, 1e-6)
		fin = mg.sommets_3d(modele, 1 - 1e-6)
		e0 = float(abs(debut[:, :2] - modele['bruts_a']).max())
		e1 = float(abs(fin[:, :2] - modele['bruts_b']).max())
		verifie('pose.trajet_extremites', mo.par.Pose.eval() and tp is not None and modele['trajet_pose'] == 'procrustes-quaternion'
			and max(tp['A']['residu'], tp['B']['residu']) <= 3 and e0 < 1e-3 and e1 < 1e-3,
			'résidus %.2f / %.2f cm, écarts à 1e-6 : %.2g / %.2g px' % (tp['A']['residu'], tp['B']['residu'], e0, e1) if tp else 'pose absente')

		# Profondeur 2D : le GLSL MAT suit le drapeau ; uOptions transmis au vertex shader.
		mat = mo.op('materiau')
		opt = ext.Options()
		verifie('profondeur.materiau', bool(mat.par.depthtest.eval()) == bool(mo.par.Profondeur.eval())
			and bool(mat.par.depthwriting.eval()) == bool(mo.par.Profondeur.eval())
			and opt[1] == (1.0 if mo.par.Profondeur.eval() else 0.0) and opt[0] == (1.0 if tp is not None else 0.0)
			and 'Compiled Successfully' in mo.op('materiau_info').text and not mat.errors(),
			'depthtest=%r, uOptions=%r' % (mat.par.depthtest.eval(), tuple(round(x, 4) for x in opt)))

		# Anneau de tête : 36 rayons mesurés sur le détourage = anneau exporté par la V20.
		cle_a = ext.Paire()[0]
		ecart = float(abs(ext.AnneauTete(cle_a, 36) - dn.HeadRing(cle_a)).max())
		n = int(mo.par.Rayons.eval())
		sop = mo.op('maillage/maillage_sop')
		verifie('anneau.detourage_et_maillage', ecart < 1e-3 and sop.numPoints == 478 + 3 * n
			and modele['anneau']['rayons'] == n and modele['anneau']['secteurs'] == bool(mo.par.Secteurs.eval()),
			'écart à la V20 %.2g px ; %d points pour %d rayons ; part détectée moyenne %.3f'
			% (ecart, sop.numPoints, n, modele['anneau']['quantite_moyenne']))

		# Animation : la rampe mène exactement à A, puis la pause sur A est exacte.
		vals = [mg.t_anime(0.3, 0.0, 0.0), mg.t_anime(0.3, 0.0, 0.5), mg.t_anime(0.3, 0.0, 1.0),
			mg.t_anime(0.3, 0.44, 1.0), mg.t_anime(0.3, 0.5, 1.0)]
		vitesse = mo.op('phase').par.speed.expr
		verifie('animation.premiere_pause_exacte', vals[0] == 0.3 and 0 < vals[1] < 0.3 and vals[2] == 0.0
			and vals[3] == 0.0 and 0 < vals[4] < 0.01 and "op('rampe')" in vitesse,
			'%r ; la phase attend la fin de la rampe' % [round(x, 4) for x in vals])

	def _TestsDirectJ7(self, app, dn, verifie):
		"""Jalon J7, partie 1 : la caméra n'est jamais testée allumée (aucune image privée)."""
		cap, cons = app.op('capture'), app.op('consentement')
		w, r = app.op('worker_ia'), app.op('reperes_direct')
		cam = cap.op('camera')
		p = cam.par.active
		verifie('direct.camera_inactive_par_defaut', p.mode == ParMode.EXPRESSION and p.val in (False, 0)
			and 'CameraAutorisee' in p.expr and not p.eval() and not cons.Session and not cap.CameraOn
			and cap.par.Active.default in (False, 0) and cons.par.Accepte.default in (False, 0)
			and cons.par.Majeur.default in (False, 0) and cap.par.Source.default == 'test',
			'active=%r (%s), Session=%r, CameraOn=%r' % (p.eval(), p.mode, cons.Session, cap.CameraOn))

		# Barrière : la logique est vérifiée avec la caméra forcée à 0 (constante) pendant le test.
		xc, xs = cap.ext.CaptureExt, cons.ext.ConsentExt
		etat = (xc.CameraOn, xs.Session)
		p.mode = ParMode.CONSTANT
		p.val = False
		try:
			cas = []
			for source, active, session in (('test', True, True), ('camera', False, True),
					('camera', True, False), ('camera', True, True)):
				xc.CameraOn = (source == 'camera' and active)
				xs.Session = session
				cas.append(xc.CameraAutorisee())
			ok = cas == [False, False, False, True] and not cam.par.active.eval()
		finally:
			xc.CameraOn, xs.Session = etat
			p.expr = 'parent.Capture.CameraAutorisee()'
		verifie('direct.barriere_consentement', ok and p.mode == ParMode.EXPRESSION and not p.eval(),
			'cas (test, sans case, sans consentement, tout) : %r' % cas)

		# Worker : fichiers, empreinte du modèle, dépendances figées avec empreintes.
		chemins = [os.path.normpath(os.path.join(project.folder, w.par[n].eval())) for n in ('Python', 'Script', 'Modele')]
		req = os.path.join(os.path.dirname(chemins[1]), 'requirements.txt')
		with open(req, encoding='utf-8') as f:
			lignes = [l for l in f.read().splitlines() if l and not l.startswith('#')]
		paquets = [l for l in lignes if '==' in l]
		verifie('direct.worker_fichiers', all(os.path.exists(c) for c in chemins)
			and self._Sha256(chemins[2]) == w.par.Sha256.eval()
			and len(paquets) >= 4 and sum('--hash=sha256:' in l for l in lignes) == len(paquets)
			and any(l.startswith('mediapipe==1.2.3') for l in paquets),
			'%d paquets figés, SHA-256 du modèle conforme' % len(paquets))

		# Sauvegarde : Script CHOP sans repère, table du WebSocket DAT vide, cases à 0 ; puis rétablies.
		sc = r.op('points')
		cases = (cons.par.Accepte.eval(), cons.par.Majeur.eval(), cap.par.Active.eval(), w.par.Active.eval())
		vivant = w.ext.WorkerExt.Vivant()
		app.AvantSauvegarde()
		pendant = (sc.numSamples, sc['x'][0] if sc.numSamples else None, w.op('canal').numRows,
			cons.par.Accepte.eval(), cons.par.Majeur.eval(), cap.par.Active.eval(), w.par.Active.eval())
		app.ApresSauvegarde()
		verifie('direct.sauvegarde_sans_visage', pendant[0] <= 1 and pendant[1] in (None, -1000.0)
			and pendant[2] <= 1 and not any(pendant[3:])
			and (cons.par.Accepte.eval(), cons.par.Majeur.eval(), cap.par.Active.eval(), w.par.Active.eval()) == cases
			and w.ext.WorkerExt.Vivant() == vivant,
			'pendant : %r ; worker vivant avant/après : %r/%r' % (pendant, vivant, w.ext.WorkerExt.Vivant()))

		# Source TEST : vérité terrain = mouvement exact ; inverse du shader = identité.
		ref = np.asarray(dn.Landmarks('brow-frown'), np.float64)
		vf = cap.VeriteReperes(1234, 'brow-frown')
		tx, ty, th, s = cap.Mouvement(1234)
		c = 384.0
		d = (vf[:, :2] - c - np.array([tx, ty])) / s
		ct, st = np.cos(th), np.sin(th)
		retour = c + np.stack([ct * d[:, 0] + st * d[:, 1], -st * d[:, 0] + ct * d[:, 1]], 1)
		verifie('direct.verite_mouvement', float(np.abs(retour - ref[:, :2]).max()) < 1e-9
			and float(np.abs(vf[:, :2] - ref[:, :2]).max()) > 1.0,
			'inverse du shader : %.1e px' % float(np.abs(retour - ref[:, :2]).max()))

		# Calage : l'index de la Cache TOP dépend explicitement de la trame (sinon il se fige).
		m = r.op('memoire')
		verifie('direct.calage_cache', 'absTime.frame' in m.par.outputindex.expr and bool(m.par.alwayscook.eval())
			and int(m.par.cachesize.eval()) >= 8 and r.Decalage(int(absTime.frame)) <= 0,
			'index = %s, %d images' % (m.par.outputindex.expr, int(m.par.cachesize.eval())))

		# Vérification adverse du 28/11 : calage exact quand TouchDesigner saute une trame, et repères
		# périmés abandonnés (le mode 2 rend alors l'image exacte). État rétabli après le test.
		x = r.ext.ReperesExt
		sauve = (list(x._trames), x.Present, x.Image, x.ImageAffichee, x._nouveau)
		sauve_garde = (x.FiableAffiche, x.RaisonAffichee, x.NbVisagesAffiches)   # J8 : verdict figé par Fige()
		f = int(absTime.frame)
		try:
			x._trames = [f - 6, f - 5, f - 3, f - 2, f - 1, f]      # trame f − 4 sautée
			x.Present, x.ImageAffichee = True, f - 5
			saut = r.Decalage(f)                                      # attendu : −4 (4 images plus récentes)
			x.Image, x._nouveau = f - int(m.par.cachesize.eval()), False
			x._trames = x._trames[:-1]                               # Fige() ajoute la trame courante
			x.Fige()
			perime = (x.Present, r.Decalage(f))
		finally:
			x._trames, x.Present, x.Image, x.ImageAffichee, x._nouveau = sauve
			x.FiableAffiche, x.RaisonAffichee, x.NbVisagesAffiches = sauve_garde
		lim = [r.par[n] for n in ('Mincutoff', 'Dcutoff')]
		verifie('direct.calage_saut_et_peremption', saut == -4 and perime == (False, 0)
			and all(q.clampMin and q.min > 0 for q in lim),
			'saut de trame : %d (attendu -4) ; repères périmés : %r ; coupures bornées' % (saut, perime))

	def _TestsMode2J7(self, app, dn, verifie):
		"""Jalon J7, partie 2 : mode 2 en direct (R2 « sûr » sur le GPU). Aucune image n'est lue ici :
		la logique est vérifiée sur les réglages et, pour la géométrie, sur les repères figés de p04."""
		m = app.op('mode2_embellir')
		e = m.ext.Mode2Ext
		lib = e.Lib()
		glsl = ('masques', 'lab', 'lab_reduit', 'flou_h', 'flou_v', 'iris_moyenne', 'retouche', 'deformation')
		compiles = {n: m.op(n + '_info').text.count('Compiled Successfully') == 2 and not m.op(n).errors() for n in glsl}
		ag = m.op('aiguillage')
		entrees = [[c.owner.name for c in ic.connections] for ic in ag.inputConnectors][:2]
		verifie('mode2.structure', all(compiles.values()) and entrees == [['entree'], ['deformation']]
			and m.op('points').numSamples == 478 and m.op('bosses').numSamples == 12
			and m.op('entree').par.top.eval() == app.op('reperes_direct').op('memoire')
			and m.op('sortie').inputs[0].name == 'avec_etiquette',
			'shaders %r ; aiguillage %r' % ([n for n, ok in compiles.items() if not ok], entrees))

		# s = 0 : l'aiguillage montre l'entrée EXACTE (aucun calcul sur l'image).
		p = m.par
		etat = (p.Lecture.eval(), p.Force.eval())
		try:
			p.Lecture = False
			resultats = []
			for force in (0.0, 1.0):
				p.Force = force
				e._trame = None
				m.op('reglages').cook(force=True)
				resultats.append((force, int(ag.par.index.eval()), e.S))
		finally:
			p.Lecture, p.Force = etat
			e._trame = None
			m.op('reglages').cook(force=True)
		present = e.Present
		ok = resultats[0][1] == 0 and resultats[0][2] == 0.0 and (resultats[1][1] == (1 if present else 0))
		verifie('mode2.passe_exacte_s0', ok, '(force, index, s) : %r ; visage présent : %r' % (resultats, present))

		# Cycle animé et gains saturants (fonctions pures).
		T, P, R = 2.0, 1.5, 2.5
		pauses = [lib.cycle(x, 2, T, P, R) for x in (0.0, 1.4, 3.6, 4.9, 7.1, 8.4)]
		pas = max(abs(lib.cycle(i * 0.002, 3, T, P, R) - lib.cycle((i + 1) * 0.002, 3, T, P, R)) for i in range(7250))
		inv = max(abs(lib.cycle(lib.phase_pour(s, 3, T, P, R), 3, T, P, R) - s) for s in (0.0, 0.3, 1.0, 1.7, 2.0, 2.5, 3.0))
		g = [lib.gain_sature(s, 0.5, 0.8) for s in (0, 0.5, 1, 2, 3, 6)]
		verifie('mode2.cycle_et_saturation', pauses == [0.0, 0.0, 1.0, 1.0, 2.0, 2.0] and pas < 0.01 and inv < 1e-9
			and g[0] == 0.0 and abs(g[2] - 0.5) < 1e-12 and all(a < b for a, b in zip(g, g[1:])) and g[-1] < 0.8,
			'pauses %r, pas max %.4f, inverse %.1e, gains %r' % (pauses, pas, inv, [round(x, 3) for x in g]))

		# Étiquette (spec §4.16) : visible dès que s > 0 et pendant toute l'animation.
		vis = [lib.etiquette_visible(s, lec) for s, lec in ((0.0, False), (0.0, True), (0.4, False), (2.0, False))]
		textes = [lib.etiquette(s, True) for s in (0.0, 1.0, 1.5, 2.0, 3.0)]
		verifie('mode2.etiquette', vis == [False, True, True, True] and all(t.startswith('Image modifiée par IA') for t in textes)
			and 'Visible' in m.op('avec_etiquette').par.index.expr and m.op('etiquette').par.text.expr == 'parent.Embellir.Etiquette'
			and [i.name for i in m.op('etiquetee').inputs] == ['etiquette', 'miroir'],
			'visibilité %r' % vis)

		# Interdits (§4.13, §8.2) : ni agrandissement des yeux, ni amincissement de la mâchoire, à s = 3.
		lm = np.asarray(dn.Landmarks('brow-frown'), np.float64)
		gg = lib.gains(3.0, {'detente': 1.0, 'sourcils': 1.0})
		items = lib.bosses(lm, 0.0, gg['detente'], gg['sourcils'])
		dil, rentre = lib.controle_interdits(lm, items)
		W = lib.largeur(lm)
		loin = min(min(np.linalg.norm(c - lm[i, :2]) for i in (468, 473)) for c, v, s in items) > 0.05 * W
		verifie('mode2.interdits_yeux_machoire', dil <= 0.01 and rentre <= 0.05 and loin and len(items) == lib.NB_BOSSES,
			'dilatation des yeux %.4f px, rentrée de la mâchoire %.4f px (s = 3, sourcils compris)' % (dil, rentre))

		# Sauvegarde : Script CHOP du mode 2 à zéro pendant l'enregistrement, puis rétablis.
		app.AvantSauvegarde()
		pendant = (max(abs(v) for c in m.op('points').chans() for v in c.vals),
			max(abs(c[0]) for c in m.op('reglages').chans()),
			max(abs(v) for c in m.op('bosses').chans() for v in c.vals))
		app.ApresSauvegarde()
		verifie('mode2.sauvegarde_sans_visage', pendant == (0.0, 0.0, 0.0), 'max pendant (points, réglages, bosses) : %r' % (pendant,))

		# Écran de présentation : cible de la vue Perform, sources et vue par défaut.
		ec = app.op('ecran_direct')
		verifie('ecran.perform', ec is not None and op('/perform').par.winop.eval() == ec
			and ec.par.Vue.default == 'direct' and ec.op('source_direct').par.top.eval() == m.op('sortie')
			and ec.op('image').par.top.eval() == ec.op('vue'),
			'winop = %s' % op('/perform').par.winop.val)

	def _TestsJ8(self, app, dn, verifie):
		"""Jalon J8 : âge déclaré (§4.3, §4.13), plusieurs visages (§4.4), garde des repères, police de
		l'étiquette, détente (centre de la bouche). La caméra n'est jamais allumée : la règle « caméra »
		du mode 2 est vérifiée sur sa fonction pure et par un remplacement temporaire de l'autorisation."""
		cons, cap, w = app.op('consentement'), app.op('capture'), app.op('worker_ia')
		r, m = app.op('reperes_direct'), app.op('mode2_embellir')
		xc, xr, xm = cons.ext.ConsentExt, r.ext.ReperesExt, m.ext.Mode2Ext
		lib, gr = xm.Lib(), xr.Lib()

		# 1. Âge déclaré : champ, jamais enregistré, effacé par le retrait, règle du mode 2.
		a = cons.par.Age
		age0 = a.eval()
		# J8 (FRAN) : Retire() et Demarrage() coupent aussi le rajeunissement avancé ; l'option et l'acquittement
		# sont rétablis après le test (le worker FRAN est relancé par son chien de garde, les Δ sont effacés).
		fran0 = (bool(m.par.Franactive.eval()), bool(m.par.Franacquitte.eval()))
		try:
			a.val = 33
			app.AvantSauvegarde()
			pendant = int(a.eval())
			app.ApresSauvegarde()
			apres = int(a.eval())
			xc.Retire()                       # séance déjà fausse : coupe la caméra (déjà coupée), efface
			retrait = int(a.eval())
			a.val = 41
			app.Demarrage()
			ouverture = int(a.eval())
		finally:
			a.val = age0
			m.par.Franactive, m.par.Franacquitte = fran0
		regle = [xc.RegleMode2(c, s, g) for c, s, g in ((False, False, 0), (True, False, 40), (True, True, 0),
			(True, True, 17), (True, True, 18), (True, True, 65))]
		verifie('consentement.age_declare', a.style == 'Int' and a.default == 0 and a.label == 'Âge déclaré'
			and a.clampMin and a.min == 0 and pendant == 0 and apres == 33 and retrait == 0 and ouverture == 0
			and xc.AgeDeclare() == age0 and xc.AutoriseMode2(False) == (True, '')
			and regle == [(True, ''), (False, 'consentement'), (False, 'âge'), (False, 'âge'), (True, ''), (True, '')]
			and 'Âge déclaré' in cons.op('texte_consentement').text,
			'enregistré %d, après %d, retrait %d, ouverture %d ; règle %r' % (pendant, apres, retrait, ouverture, regle))

		# 2. Mode 2 sans autorisation (caméra sans âge) : image exacte et étiquette « âge déclaré requis ».
		p = m.par
		etat = (p.Lecture.eval(), p.Force.eval())
		orig = xc.AutoriseMode2
		try:
			p.Lecture, p.Force = False, 1.0
			xc.AutoriseMode2 = lambda camera: (False, 'âge')
			xm._trame = None
			m.op('reglages').cook(force=True)
			refus = (int(m.op('reglages')['actif'][0]), xm.Etiquette, xm.Suspension)
		finally:
			xc.AutoriseMode2 = orig
			p.Lecture, p.Force = etat
			xm._trame = None
			m.op('reglages').cook(force=True)
		verifie('mode2.age_requis_image_exacte', refus[0] == 0 and refus[2] == 'âge'
			and refus[1] == xm.TexteAffichable('Image modifiée par IA\nâge déclaré requis · image réelle'),
			'actif %d, suspension %r, étiquette %r' % refus)

		# 3. Plusieurs visages : worker à 2 visages, source TEST « Deux visages (test) », vérités placées.
		v2 = cap.Verites(1234, 'deux')
		g = cap.op('deux_visages')
		gauche = v2[0][:, 0].max() < 384.0 + 40 and v2[1][:, 0].min() > 384.0 - 40
		ref = np.asarray(dn.Landmarks('open-laugh'), np.float64)
		tx, ty, th, s = cap.Mouvement(1234)
		c = 384.0
		d = (v2[0][:, :2] - c - np.array([tx, ty])) / s
		ct, st = np.cos(th), np.sin(th)
		retour = c + np.stack([ct * d[:, 0] + st * d[:, 1], -st * d[:, 0] + ct * d[:, 1]], 1)
		place = float(np.abs(retour - (0.5 * ref[:, :2] + np.array([0.0, 192.0]))).max())
		with open(os.path.normpath(os.path.join(project.folder, w.par.Script.eval())), encoding='utf-8') as f:
			code = f.read()
		verifie('direct.plusieurs_visages', 'deux' in cap.par.Portrait.menuNames and cap.ImagePortrait('deux') == g
			and cap.op('deux_visages_info').text.count('Compiled Successfully') == 2 and not g.errors()
			and (g.width, g.height) == (768, 768) and len(v2) == 2 and gauche and place < 1e-9
			and w.par.Visages.default == 2 and "'--visages'" in code and 'largeur_visage' in code
			and lib.etiquette(1.0, True, True, True, 'plusieurs visages').endswith('plusieurs visages · retouche suspendue · image réelle'),
			'vérités : 2, placement %.1e px ; worker : --visages (défaut 2), visage principal = le plus grand' % place)

		# 4. Garde des repères (module pur) : règles et confirmation d'un nouveau visage, sur p04.
		lm = np.asarray(dn.Landmarks('brow-frown'), np.float64)[:, :2]
		G = gr.Garde()
		regl = dict(gr.DEFAUTS)
		suite = [G.Evaluer(lm + [0.5 * k, 0.0], 100 + 2 * k, 1, 768, regl) for k in range(int(regl['nouveau']) + 1)]
		premier_fiable = next((k for k, x in enumerate(suite) if x[0]), None)
		cas = {}
		cas['bord'] = G.Evaluer(lm + [300.0, 0.0], 200, 1, 768, regl)[1]
		cas['saut'] = G.Evaluer(lm + [3.0, 0.0], 202, 1, 768, regl)[1]
		cas['rupture_saut'] = G.Rupture
		# Revue J8 : après un saut, le visage est peut-être un autre (personne, faux visage) : il se confirme
		# comme un nouveau visage (Nouveau résultats cohérents), plus seulement Stable.
		apres = [G.Evaluer(lm + [3.0 + 0.5 * k, 0.0], 204 + 2 * k, 1, 768, regl)[:2] for k in range(int(regl['nouveau']))]
		cas['apres_saut_premier_fiable'] = next((k for k, x in enumerate(apres) if x[0]), None)
		cas['rupture_suite'] = G.Rupture
		cc = lm.mean(0)
		cas['petit'] = G.Evaluer(cc + (lm - cc) * 0.1, 300, 1, 768, regl)[1]
		rot = np.array([[np.cos(1.2), -np.sin(1.2)], [np.sin(1.2), np.cos(1.2)]])
		cas['incline'] = G.Evaluer(cc + 0.6 * (lm - cc) @ rot.T, 302, 1, 768, regl)[1]
		cas['plusieurs'] = G.Evaluer(lm, 304, 2, 768, regl)[1]
		cas['rupture_plusieurs'] = G.Rupture
		Gc = gr.Garde()
		coupee = Gc.Evaluer(lm + [300.0, 0.0], 10, 1, 768, dict(regl, actif=False))[0]
		# Coupure du suivi (plus de ecart_trames trames sans résultat) : rupture, reprise comme un nouveau visage.
		Gg = gr.Garde()
		for k in range(int(regl['nouveau']) + 1):
			Gg.Evaluer(lm + [0.5 * k, 0.0], 400 + 2 * k, 1, 768, regl)
		avant_coupure = (Gg.Fiable, Gg.Rupture)
		cas['coupure'] = Gg.Evaluer(lm + [8.0, 0.0], 400 + 2 * int(regl['nouveau']) + 40, 1, 768, regl)[1]
		cas['coupure_rupture'] = Gg.Rupture
		cas['coupure_puis_2'] = [Gg.Evaluer(lm + [8.0, 0.0], 480 + 2 * k, 1, 768, regl)[0] for k in range(2)]
		ok = (premier_fiable == int(regl['nouveau']) and cas['bord'] == 'bord du cadre' and cas['saut'] == 'saut'
			and cas['rupture_saut'] and cas['apres_saut_premier_fiable'] == int(regl['nouveau']) - 1 and not cas['rupture_suite']
			and cas['petit'] == 'visage trop petit' and cas['incline'] == 'tête trop inclinée' and cas['plusieurs'] == 'plusieurs visages'
			and cas['rupture_plusieurs'] and coupee and avant_coupure == (True, False) and cas['coupure'] == 'reprise'
			and cas['coupure_rupture'] and cas['coupure_puis_2'] == [False, False])
		verifie('garde.regles', ok, 'premier résultat fiable : n° %r (attendu %d) ; %r' % (premier_fiable, int(regl['nouveau']), cas))

		# 4 bis. Piste des repères (revue J8) : un résultat « aucun visage » change la piste (le rajeunissement FRAN
		# efface alors son Δ). Le worker de repères est arrêté pendant les tests : aucun visage n'est affecté.
		piste0 = xr.Piste
		xr.Nouveaux(int(absTime.frame), 0, None, None, 0.0, 0.0)
		piste1 = xr.Piste
		verifie('garde.piste_rupture', piste1 == piste0 + 1 and not xr.Present and xr.PisteAffichee <= xr.Piste,
			'piste %d → %d après « aucun visage »' % (piste0, piste1))

		# 5. Garde dans le mode 2 : un verdict « bord du cadre » suspend la retouche (image exacte).
		sauve = (xr.FiableAffiche, xr.RaisonAffichee, xr.Present, xr.Affiche, xr.ImageAffichee)
		try:
			p.Lecture, p.Force = False, 1.0
			if xr.Affiche is None:
				xr.Affiche, xr.ImageAffichee = np.asarray(dn.Landmarks('brow-frown'), np.float64), int(absTime.frame)
			xr.Present, xr.FiableAffiche, xr.RaisonAffichee = True, False, 'bord du cadre'
			xm._trame = None
			m.op('reglages').cook(force=True)
			bord = (int(m.op('reglages')['actif'][0]), xm.Etiquette, xm.EtatVisage())
		finally:
			xr.FiableAffiche, xr.RaisonAffichee, xr.Present, xr.Affiche, xr.ImageAffichee = sauve
			p.Lecture, p.Force = etat
			xm._trame = None
			m.op('reglages').cook(force=True)
		eg = xr.EtatGarde()
		verifie('garde.mode2_et_etat', bord[0] == 0 and bord[1].endswith('visage au bord du cadre · retouche suspendue · image réelle')
			and 'retouche suspendue' in bord[2] and set(eg) == {'fiable', 'raison', 'texte', 'nb_visages', 'image', 'present', 'mesures'}
			and all(r.par[n] is not None for n in ('Garde', 'Gardemarge', 'Gardetaille', 'Garderoulis', 'Gardesaut',
				'Gardedeformation', 'Gardestable', 'Gardenouveau')),
			'actif %d, étiquette %r ; EtatGarde : %r' % (bord[0], bord[1].split(chr(10))[-1], sorted(eg)))

		# 6. Étiquette : police qui a ′ ″ ‴ (vérifiée aux pixels en J8), repli propre.
		et, ec = m.op('etiquette'), app.op('ecran_direct').op('etat')
		repli = lib.choisir_police([])
		verifie('etiquette.police_primes', xm.Police in [n for n, _ in lib.POLICES] and et.par.font.eval() == xm.Police
			and et.par.font.mode == ParMode.CONSTANT and ec.par.font.eval() == xm.Police
			and repli[1] == lib.REPLI_ASCII and lib.adapter_texte('A″ → A‴', repli[1]) == "A'' -> A'''"
			and lib.choisir_police(['Roboto'])[1] == {'→': '›'} and et.par.fontsizex.eval() <= 18.0,
			'police %s (texte %s), repli %r' % (xm.Police, et.par.font.eval(), repli))

		# 7. Détente : le centre de la bouche monte ≤ 10 % des commissures, commissures inchangées, rien
		#    sur un sourire (champ analytique, repères figés de p04 et p05, s = 1 à 3).
		rapports, coins = [], []
		for cle in ('brow-frown', 'closed-eyes'):
			lm = np.asarray(dn.Landmarks(cle), np.float64)
			up, _ = lib.axes(lm)
			for s in (1.0, 2.0, 3.0):
				gg = lib.gains(s, {'detente': 1.0, 'sourcils': 0.0})
				it = lib.bosses(lm, 0.0, gg['detente'], 0.0)
				lev = lib.champ(it, lm[[61, 291, 13, 14, 0, 17]], up) @ up
				rapports.append(float(max(lev[2:].mean(), lev[2:4].mean()) / lev[:2].mean()))
				sym = [(c0, v0, s0[:3]) for c0, v0, s0 in it]          # sans la portée intérieure (J7)
				coins.append(float(lev[:2].mean() / (lib.champ(sym, lm[[61, 291]], up) @ up).mean()))
		sourit = lib.bosses(np.asarray(dn.Landmarks('brow-frown'), np.float64), 0.8, 1.6, 0.0)
		verifie('mode2.detente_centre_bouche', max(rapports) <= 0.10 and min(coins) >= 0.99
			and all(float(np.abs(v).max()) == 0.0 for c0, v, s0 in sourit[:2]) and len(sourit[0][2]) == 4,
			'centre / commissures max %.3f, commissures × %.4f (min) ; sourire : 0 px' % (max(rapports), min(coins)))

	# -- Jalon J8 : rajeunissement avancé FRAN (synchrone : logique, structure, sauvegarde, effacement) ----------
	@staticmethod
	def _DeltaSynthetique(x, cap, cons):
		"""Injecte dans FranExt un Δ SYNTHÉTIQUE (aucun visage : motif mathématique, coordonnées de texture
		d'une grille) pour tester l'effacement et la sauvegarde sans calcul FRAN."""
		yy, xx = np.mgrid[0:512, 0:512] / 512.0
		d = np.stack([0.01 * np.sin(9 * xx), 0.01 * np.cos(7 * yy), 0.005 * np.sin(5 * (xx + yy))], -1)
		lib = x.Lib()
		x._textures = {1: lib.texture_td(d), 2: lib.texture_td(2 * d)}
		x._uv = np.stack([np.linspace(0.2, 0.8, 478), np.linspace(0.3, 0.7, 478)], 1)
		x._fige = {'source': cap.par.Source.eval(), 'portrait': cap.par.Portrait.eval(), 'age': cons.AgeDeclare(),
			'gen_reperes': -1, 'gen_fran': -1, 'image': 0, 'pose': (0.0, 0.0, 0.0), 'ks': (1, 2), 'ms': 1.0, 'bilans': {},
			'mouvement': None, 'piste': int(x._app().op('reperes_direct').ext.ReperesExt.Piste)}
		x.Version += 1

	def _TestsFran(self, app, dn, verifie):
		m = app.op('mode2_embellir')
		f = m.op('fran')
		x = f.ext.FranExt
		lib = x.Lib()
		cap, cons = app.op('capture'), app.op('consentement')
		xc = cons.ext.ConsentExt

		# 1. Structure : opérateurs, shaders compilés, câblage (FRAN avant R2, aiguillage sur l'entrée exacte).
		ops = ('entree', 'delta1', 'delta2', 'sommets', 'uv_fige', 'reglages', 'maillage', 'materiau', 'camera',
			'rendu_delta', 'ajout', 'sortie', 'canal', 'cycle', 'FranExt', 'fran_direct')
		manquants = [n for n in ops if f.op(n) is None]
		r, a = f.op('rendu_delta'), f.op('ajout')
		topo = f.op('maillage/topologie')
		topo.cook(force=True)
		sw = m.op('entree_r2')
		entrees_sw = [[c.owner.name for c in ic.connections] for ic in sw.inputConnectors][:2]
		compile_ok = (f.op('materiau_info').text.count('Compiled Successfully') == 2 and 'Linked Successfully' in f.op('materiau_info').text
			and a.par.pixeldat.eval() is not None and f.op('ajout_info').text.count('Compiled Successfully') >= 2
			and not f.op('materiau').errors() and not a.errors())
		ok = (not manquants and compile_ok and entrees_sw == [['entree'], ['fran']]
			and [[c.owner.name for c in ic.connections] for ic in f.inputConnectors][:1] == [['entree']]
			and [i.name for i in m.op('lab').inputs] == ['entree_r2'] and m.op('retouche').par.tops.eval()[0].name == 'entree_r2'
			and [[c.owner.name for c in ic.connections] for ic in m.op('aiguillage').inputConnectors][:1] == [['entree']]
			and 'fran/reglages' in sw.par.index.expr
			and r.par.format.eval() == 'rgba32float' and r.par.bgcolora.eval() == 0 and r.par.antialias.eval() == 'aa1'
			and a.par.format.eval() == 'rgba32float' and f.op('delta1').par.format.eval() == 'rgba16float'
			and f.op('materiau').par.depthtest.eval() and f.op('materiau').par.cullface.eval() == 'neither'
			and not f.op('materiau').par.blending.eval()
			and topo.numPoints == 478 and topo.numPrims == 852 and [t.name for t in topo.pointAttribs] == ['Pidx']
			and [c.name for c in f.op('sommets').chans()] == ['x', 'y', 'z'] and [c.name for c in f.op('uv_fige').chans()] == ['u', 'v']
			and f.op('canal').par.maxlines.eval() == 1 and f.op('cycle').par.frameend.eval())
		verifie('fran.structure', ok, 'manquants %r, shaders %r, aiguillage R2 %r, maillage %d/%d' % (
			manquants, compile_ok, entrees_sw, topo.numPoints, topo.numPrims))

		# 2. Fichiers du worker : modèle optionnel vérifié par SHA-256, onnxruntime figé avec empreinte, télémétrie coupée.
		racine = project.folder
		chemin = lambda v: os.path.normpath(os.path.join(racine, v))
		with open(chemin('morphing_td/worker/requirements.txt'), encoding='utf-8') as fi:
			req = fi.read()
		with open(chemin('morphing_td/worker/modeles.json'), encoding='utf-8') as fi:
			import json
			modeles = json.load(fi)
		with open(chemin(f.par.Script.eval()), encoding='utf-8') as fi:
			code = fi.read()
		with open(chemin('morphing_td/worker/telecharger_modeles.py'), encoding='utf-8') as fi:
			telech = fi.read()
		modele = chemin(f.par.Modele.eval())
		sha_ok = os.path.isfile(modele) and self._Sha256(modele) == f.par.Sha256.eval() == modeles['fran']['sha256']
		ok = (sha_ok and modeles['fran'].get('optionnel') is True and 'onnxruntime==1.32.0 \\' in req
			and req.count('--hash=sha256:') == req.count('==') and "os.environ['ORT_DISABLE_TELEMETRY'] = '1'" in code
			and code.index('ORT_DISABLE_TELEMETRY') < code.index('import numpy') and "ORT_DISABLE_TELEMETRY='1'" in x.ownerComp.op('FranExt').text
			and "'--paralleles'" in code and 'optionnel' in telech and '--avec' in telech
			and os.path.isfile(chemin(f.par.Segmenteur.eval())) and f.par.Fournisseur.default == 'coreml:CPUOnly')
		verifie('fran.fichiers_worker', ok, 'fran.onnx SHA-256 %s ; onnxruntime 1.32.0 figé ; télémétrie coupée avant import' % ('conforme' if sha_ok else 'NON conforme'))

		# 3. Désactivé par défaut, toujours enregistré désactivé, remis à 0 à l'ouverture.
		pa, pq, pe = m.par.Franactive, m.par.Franacquitte, m.par.Franetat
		etat = (bool(pa.eval()), bool(pq.eval()))
		age_avant = int(cons.par.Age.eval())     # Demarrage() remet aussi l'âge déclaré à 0 : rétabli ensuite
		x.EnSauvegarde = True          # le Parameter Execute DAT ignore ces changements (séance inchangée)
		try:
			pa.val, pq.val = True, True
			app.AvantSauvegarde()
			pendant = (bool(pa.eval()), bool(pq.eval()), pe.eval())
			app.ApresSauvegarde()
			x.EnSauvegarde = True
			apres = (bool(pa.eval()), bool(pq.eval()))
			app.Demarrage()
			ouverture = (bool(pa.eval()), bool(pq.eval()))
		finally:
			pa.val, pq.val = etat
			cons.par.Age = age_avant
			x.EnSauvegarde = False
		verifie('fran.desactive_par_defaut', pa.default in (False, 0) and pq.default in (False, 0) and pe.readOnly
			and pendant == (False, False, 'désactivé') and apres == (True, True) and ouverture == (False, False)
			and 'Rajeunissement avancé (ordinateur)' == pa.label and pq.label.startswith("J'ai lu l'avertissement")
			and m.op('avertissement_fran') is not None and 'Méthode brevetée' in m.op('avertissement_fran').text
			and all(m.par['Franavert%d' % i] is not None and m.par['Franavert%d' % i].readOnly for i in range(1, 6)),
			'enregistré %r ; après %r ; ouverture %r' % (pendant, apres, ouverture))

		# 4. Refus (règle pure) : acquittement, âge, portraits de test exclus, deux visages, sans visage, pose.
		base = {'active': True, 'acquitte': True, 'pret': True, 'occupe': False, 'camera': False, 'session': False, 'age': 45,
			'portrait': 'closed-eyes', 'portrait_verifie': True, 'worker_reperes': True, 'present': True, 'nb_visages': 1,
			'fiable': True, 'texte_garde': '', 'lacet': 3.0, 'tangage': 4.0}
		cas = {'ok': {}, 'sans_option': {'active': False}, 'sans_acquittement': {'acquitte': False}, 'age_0': {'age': 0},
			'age_20': {'age': 20}, 'age_101': {'age': 101}, 'p04': {'portrait': 'brow-frown'}, 'deux': {'portrait': 'deux'},
			'portrait_non_reconnu': {'portrait_verifie': False},
			'camera_sans_consentement': {'camera': True, 'session': False}, 'camera_ok': {'camera': True, 'session': True, 'portrait': 'brow-frown'},
			'sans_visage': {'present': False}, 'deux_visages': {'nb_visages': 2}, 'garde': {'fiable': False, 'texte_garde': 'visage au bord du cadre'},
			'pose': {'lacet': 25.0}, 'sans_worker': {'worker_reperes': False}}
		codes = {k: lib.regle_calcul(dict(base, **v))[1] for k, v in cas.items()}
		attendus = {'ok': '', 'sans_option': 'desactive', 'sans_acquittement': 'acquittement', 'age_0': 'age_requis', 'age_20': 'age',
			'age_101': 'age', 'p04': 'portrait', 'deux': 'portrait', 'portrait_non_reconnu': 'portrait',
			'camera_sans_consentement': 'consentement', 'camera_ok': '', 'sans_visage': 'visage',
			'deux_visages': 'plusieurs', 'garde': 'garde', 'pose': 'pose', 'sans_worker': 'reperes'}
		cibles = (lib.cibles_ages(45), lib.cibles_ages(21), lib.ans_rajeunis(27, 2), lib.ans_affiches(45, 1.0), lib.ans_affiches(45, 3.0))
		refus_age = []
		for age in (20.99, 0, float('nan'), 101):
			try:
				lib.cibles_ages(age)
			except ValueError:
				refus_age.append(age)
		texte_p04 = lib.regle_calcul(dict(base, portrait='brow-frown'))[2]
		verifie('fran.refus', codes == attendus and cibles[0] == {1: 40.0, 2: 35.0} and cibles[1] == {1: 20.0, 2: 20.0}
			and cibles[2] == 7.0 and cibles[3] == 5.0 and cibles[4] == 10.0 and len(refus_age) == 4 and lib.AGE_MAX == 100
			and texte_p04 == 'refusé : portrait de test exclu du rajeunissement (âge incertain)',
			'codes %r' % {k: v for k, v in codes.items() if v != attendus[k]} if codes != attendus else 'p04 : %s' % texte_p04)

		# 5. Poids selon s (jamais plus de −10 ans) et s = 0 exact avec l'option active (aiguillage, FRAN inactif).
		poids = [lib.poids_images_cles(s) for s in (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)]
		p = m.par
		etat_m2 = (p.Lecture.eval(), p.Force.eval())
		xm = m.ext.Mode2Ext
		sauve = (x._textures, x._uv, x._fige)
		try:
			self._DeltaSynthetique(x, cap, cons)
			p.Lecture, p.Force = False, 0.0
			xm._trame = None
			m.op('reglages').cook(force=True)
			f.op('reglages').cook(force=True)
			s0 = (int(m.op('aiguillage').par.index.eval()), float(f.op('reglages')['actif'][0]), int(sw.par.index.eval()), xm.S)
		finally:
			x._textures, x._uv, x._fige = sauve
			x.Version += 1
			p.Lecture, p.Force = etat_m2
			xm._trame = None
			m.op('reglages').cook(force=True)
		verifie('fran.poids_et_s0_exact', poids == [(0.0, 0.0), (0.5, 0.0), (1.0, 0.0), (0.5, 0.5), (0.0, 1.0), (0.0, 1.0)]
			and s0 == (0, 0.0, 0, 0.0),
			'poids %r ; s = 0 : (aiguillage, FRAN actif, entree_r2, s) = %r' % (poids, s0))

		# 6. Effacement au retrait du consentement (et au changement d'âge), Δ synthétique injecté.
		etat = (bool(pa.eval()), bool(pq.eval()))
		age0 = cons.par.Age.eval()
		raison0 = x.DerniereRaison       # vérification J8 : les tests ne laissent aucun « Δ effacé : … » dans l'état
		try:
			self._DeltaSynthetique(x, cap, cons)
			avant = x.AUnDelta()
			xc.Retire()
			retrait = (x.AUnDelta(), bool(pq.eval()), x.Vivant(), x.UV() is None, x.Texture('delta1') is None)
			self._DeltaSynthetique(x, cap, cons)
			cons.par.Age = int(age0) + 7
			x._VerifierEffacements()
			age_change = x.AUnDelta()
		finally:
			cons.par.Age = age0
			pa.val, pq.val = etat
			x.DerniereRaison = raison0
		d1 = f.op('delta1')
		d1.cook(force=True)
		verifie('fran.effacement_retrait', avant and retrait == (False, False, False, True, True) and not age_change
			and (d1.width, d1.height) == (8, 8) and x.DerniereRaison == raison0,
			'avant %r ; après le retrait (Δ, acquittement, worker, uv vide, texture vide) %r ; changement d\'âge : Δ %r' % (avant, retrait, age_change))

		# 6 bis. Nouvelle activation par la personne : l'état ne rappelle pas un ancien « Δ effacé : … » (vérification
		# J8 : la raison laissée par une séance précédente ou par ces tests s'affichait encore sans aucun Δ calculé).
		sauve_act = (x.DerniereRaison, bool(pa.eval()), bool(pq.eval()))
		x.EnSauvegarde = True              # le Parameter Execute DAT ignore les changements faits ici
		x.Demarre = lambda: x.Etat         # aucun worker lancé par le test
		try:
			pa.val, pq.val = True, True
			x.DerniereRaison = 'changement de source'
			x.EnSauvegarde = False
			x.SuiviParametre('Franactive')
			apres_activation = x.DerniereRaison
		finally:
			del x.Demarre
			x.EnSauvegarde = True
			pa.val, pq.val = sauve_act[1], sauve_act[2]
			x.DerniereRaison = sauve_act[0]
			x.EnSauvegarde = False
			x._ecrire_etat(x._etat_texte(), force=True)     # état affiché rétabli tout de suite
		verifie('fran.etat_nouvelle_activation', apres_activation == '' and x.DerniereRaison == sauve_act[0] and not x.Vivant(),
			'raison après une nouvelle activation %r (attendu vide)' % (apres_activation,))

		# 7. Sauvegarde sans visage : Δ synthétique en mémoire, opérateurs du rajeunissement vides dans le fichier.
		sauve = (x._textures, x._uv, x._fige)
		try:
			self._DeltaSynthetique(x, cap, cons)
			app.AvantSauvegarde()
			for n in ('delta1', 'delta2', 'uv_fige', 'sommets', 'reglages'):
				f.op(n).cook(force=True)
			topo.cook(force=True)
			pendant = ((f.op('delta1').width, f.op('delta2').width), float(np.abs(f.op('delta1').numpyArray()).max()),
				max(abs(v) for c in f.op('uv_fige').chans() for v in c.vals), max(abs(v) for c in f.op('sommets').chans() for v in c.vals),
				max(abs(c[0]) for c in f.op('reglages').chans()), topo.numPoints, f.op('canal').numRows)
			app.ApresSauvegarde()
			apres = x.AUnDelta()
		finally:
			x._textures, x._uv, x._fige = sauve
			x.Version += 1
			for n in ('delta1', 'delta2', 'uv_fige'):
				f.op(n).cook(force=True)
			topo.cook(force=True)
		verifie('fran.sauvegarde_sans_visage', pendant[0] == (8, 8) and pendant[1] == 0.0 and pendant[2] == 0.0 and pendant[3] == 0.0
			and pendant[4] == 0.0 and pendant[5] == 0 and pendant[6] <= 1 and apres and topo.numPoints == 478,
			'pendant (textures, max Δ, uv, repères, réglages, points du maillage, lignes du canal) : %r' % (pendant,))

		# 8. Étiquette : « Image modifiée par IA » + « rajeunissement avancé −N ans » quand il est posé.
		e1 = m.ext.Mode2Ext.Lib().etiquette(1.0, True, True, True, '', 5)
		e2 = m.ext.Mode2Ext.Lib().etiquette(1.4, True, True, True, '', 10)
		e0 = m.ext.Mode2Ext.Lib().etiquette(0.0, True, True, True, '', 5)
		verifie('fran.etiquette', e1 == 'Image modifiée par IA\nA′ · retouche · rajeunissement avancé −5 ans · non réelle'
			and e2.endswith('A′ → A″ · rajeunissement avancé −10 ans · non réelle') and 'rajeunissement' not in e0,
			'%r / %r' % (e1.split('\n')[1], e2.split('\n')[1]))

		# -- Revue de code J8 ------------------------------------------------------------------------------------
		self._TestsRevueJ8(app, m, f, x, lib, cap, cons, pa, pq, verifie)

	def _TestsRevueJ8(self, app, m, f, x, lib, cap, cons, pa, pq, verifie):
		"""Constats de la revue de code J8 : rupture du suivi, poignée de main, surveillance du worker FRAN,
		message de refus gardé, garde p04 sur l'image, tests refusés pendant une séance. Aucun worker n'est lancé :
		workers, canal et arrêt sont simulés le temps du test, puis rétablis."""
		xr = app.op('reperes_direct').ext.ReperesExt
		w = app.op('worker_ia').ext.WorkerExt

		# 9. Rupture du suivi : un Δ figé n'est jamais posé sur un autre visage. Résultat « aucun visage », saut ou
		#    coupure (la piste de reperes_direct change) : Δ effacé tout de suite, même si un visage revient en
		#    moins de Perte s. Δ synthétique, workers simulés vivants.
		sauve = (x._textures, x._uv, x._fige, x.DerniereRaison, xr.Piste)
		x.Vivant = lambda: True
		w.Vivant = lambda: True
		try:
			self._DeltaSynthetique(x, cap, cons)
			x._fige['gen_reperes'], x._fige['gen_fran'] = w.Gen, x.Gen
			x._VerifierEffacements()
			meme_piste = x.AUnDelta()
			xr.Piste += 1                                   # rupture (ex. : résultat « aucun visage » puis autre visage)
			x._VerifierEffacements()
			apres_rupture = (x.AUnDelta(), x.DerniereRaison)
		finally:
			del x.Vivant
			del w.Vivant
			x._textures, x._uv, x._fige = sauve[0], sauve[1], sauve[2]
			x.DerniereRaison = sauve[3]
			xr.Piste = sauve[4]
			x.Version += 1
		verifie('fran.rupture_suivi', meme_piste and apres_rupture == (False, 'suivi du visage interrompu')
			and "rep.Piste != f['piste']" in f.op('FranExt').text and "'piste': int(rep.PisteAffichee)" in f.op('FranExt').text,
			'même piste : Δ gardé %r ; après rupture (Δ, raison) %r' % (meme_piste, apres_rupture))

		# 10. Poignée de main : rien n'est cru avant la preuve du worker ; une preuve fausse arrête tout ; la preuve
		#     de TouchDesigner ne part qu'après celle du worker ; le jeton n'est jamais envoyé. Canal simulé.
		envoyes = []
		sauve = (x._jeton, x._connecte, x._authentifie, x._defi, x.Pret, x.Erreur, x.DerniereRaison)
		x._Envoyer = lambda message: envoyes.append(message)
		try:
			x._jeton, x._connecte, x._authentifie, x.Pret, x.Erreur, x._defi = 'ab' * 16, True, False, False, '', 'cd' * 16
			x.RecuTexte(json.dumps({'type': 'ready', 'fournisseur': 'faux'}))
			pret_avant = x.Pret
			dw = 'ef' * 16
			x.RecuTexte(json.dumps({'type': 'defi', 'defi': dw, 'preuve': lib.preuve(x._jeton, 'worker', x._defi, dw)}))
			bonne = (x._authentifie, envoyes[-1] if envoyes else None)
			attendu = {'type': 'auth', 'gen': x.Gen, 'preuve': lib.preuve(x._jeton, 'td', dw, x._defi)}
			x._connecte, x._authentifie, x._defi = True, False, '12' * 16
			n = len(envoyes)
			x.RecuTexte(json.dumps({'type': 'defi', 'defi': dw, 'preuve': '0' * 64}))
			fausse = (x._authentifie, len(envoyes) == n, x.Erreur)
		finally:
			del x._Envoyer
			x._jeton, x._connecte, x._authentifie, x._defi, x.Pret, x.Erreur, x.DerniereRaison = sauve
		verifie('fran.poignee_de_main', not pret_avant and bonne == (True, attendu) and fausse[0] is False and fausse[1]
			and fausse[2].startswith('worker FRAN non authentifié') and "'token'" not in f.op('FranExt').text,
			'avant la preuve : prêt %r ; bonne preuve : authentifié %r ; fausse : %r' % (pret_avant, bonne[0], fausse))

		# 11. Worker vivant mais déconnecté, muet ou figé : reconnexion, délais maximaux (calcul, poignée de main,
		#     chargement) et « cancelled » d'une autre demande ignoré. Worker, reconnexion et arrêt simulés.
		appels, arrets = [], []
		sauve = (x._connecte, x._authentifie, x.Pret, x.Erreur, x.DerniereRaison, x._t_connexion, x._t_non_pret)
		x.Vivant = lambda: True
		x._LancerConnexion = lambda delai: appels.append(delai)
		x._Envoyer = lambda message: None
		try:
			x._demande = {'id': 5, 't0': time.perf_counter(), 'fraction': 0.0, 'etape': ''}
			x._connecte, x._authentifie, x.Pret, x._t_non_pret = True, True, True, 1.0
			x.Deconnecte()
			reconnexion = (list(appels), x._demande is None, x.DerniereRaison)
			# Délai de chargement : relancé seulement si le worker était prêt (des connexions qui tombent sans
			# jamais aboutir ne le remettent pas à zéro).
			relance_si_pret = x._t_non_pret > 1.0
			x._t_non_pret = 2.0
			x._connecte = True
			x.Deconnecte()
			garde_si_pas_pret = x._t_non_pret == 2.0
			x.Arrete = lambda raison='arrêt': arrets.append(raison)
			t = time.perf_counter()
			x._demande = {'id': 6, 't0': t - x.DELAI_CALCUL - 1.0, 'fraction': 0.0, 'etape': ''}
			x._SurveillerWorker(t)
			x._demande = None
			x._connecte, x._authentifie, x._t_connexion = True, False, t - x.DELAI_POIGNEE - 1.0
			x._SurveillerWorker(t)
			muet = x.Erreur
			x.Erreur = ''
			x._connecte, x._authentifie, x.Pret, x._t_non_pret = False, False, False, t - x.DELAI_CHARGEMENT - 1.0
			x._SurveillerWorker(t)
			charge = x.Erreur
			x.Erreur = ''
			x._authentifie = True
			x._demande = {'id': 7, 't0': t, 'fraction': 0.0, 'etape': ''}
			x.RecuTexte(json.dumps({'type': 'cancelled', 'id': 3, 'gen': x.Gen}))
			autre = x._demande is not None
			x.RecuTexte(json.dumps({'type': 'cancelled', 'id': 7, 'gen': x.Gen}))
			sienne = x._demande is None
		finally:
			for nom in ('Vivant', '_LancerConnexion', '_Envoyer', 'Arrete'):
				if nom in x.__dict__:
					delattr(x, nom)
			x.Purge('', notifier=False)
			x._connecte, x._authentifie, x.Pret, x.Erreur, x.DerniereRaison, x._t_connexion, x._t_non_pret = sauve
			x._message = None
			x._ecrire_etat(x._etat_texte(), force=True)
		verifie('fran.surveillance_worker', reconnexion == ([20], True, 'connexion au worker perdue')
			and relance_si_pret and garde_si_pas_pret
			and arrets == ['délai de calcul dépassé', 'poignée de main sans réponse', 'chargement trop long']
			and muet.startswith('worker FRAN muet') and charge.startswith('chargement du modèle trop long') and autre and sienne,
			'reconnexion %r ; arrêts %r ; « cancelled » d\'une autre demande ignoré %r, de la sienne pris %r' % (
				reconnexion, arrets, autre, sienne))

		# 12. Un refus reste affiché DUREE_MESSAGE s (vérification J8 : il ne restait que 0,25 s). Option simulée
		#     active (le Parameter Execute DAT ignore ces changements), aucun worker lancé.
		sauve = (bool(pa.eval()), bool(pq.eval()), x.Pret)
		x.EnSauvegarde = True
		x.Vivant = lambda: True
		try:
			pa.val, pq.val = True, True
			x.Pret = True
			x._Signaler('refusé : essai du test')
			pendant = x._etat_texte()
			x._message = ('refusé : essai du test', time.perf_counter() - x.DUREE_MESSAGE - 1.0)
			apres = x._etat_texte()
			chargement = (lib.texte_chargement('coreml:CPUOnly', '3'), lib.texte_chargement('coreml:CPUAndGPU', '1'))
		finally:
			del x.Vivant
			pa.val, pq.val = sauve[0], sauve[1]
			x.Pret = sauve[2]
			x._message = None
			x.EnSauvegarde = False
			x._ecrire_etat(x._etat_texte(), force=True)
		verifie('fran.message_et_chargement', pendant == 'refusé : essai du test' and apres != pendant
			and chargement[0].endswith('(≈ 8 s)') and '5 s' in chargement[1] and 'compilation ≈ 5 s)' not in f.op('FranExt').text,
			'pendant %r ; après %d s %r ; chargement %r' % (pendant, int(x.DUREE_MESSAGE), apres, chargement))

		# 13. Garde p04 sur l'IMAGE : FRAN n'est permis sur la source TEST que si le fichier lu est l'un des deux PNG
		#     publics de p03 / p05 (SHA-256). Portrait repointé sur un autre fichier : refusé ; p04 n'est jamais lu.
		chemin_p03 = app.op('donnees').Image('open-laugh').par.file.eval()
		pv = (x.PortraitVerifie('closed-eyes'), x.PortraitVerifie('open-laugh'), x.PortraitVerifie('closed-eyes', chemin=chemin_p03),
			x.PortraitVerifie('brow-frown'), x.PortraitVerifie('deux'))
		verifie('fran.portrait_empreinte', pv == (True, True, False, False, False)
			and set(lib.PORTRAITS_TEST_SHA256) == set(lib.PORTRAITS_TEST) and 'portrait_verifie' in f.op('FranExt').text,
			'p05, p03, p05 repointé sur le fichier de p03, p04, deux visages : %r' % (pv,))

		# 14. Les tests de fumée sont refusés pendant une vraie séance (ils retirent le consentement) : règle pure.
		rl = [self.RegleLancer(*a)[0] for a in (('test', False, False, False), ('camera', False, False, False),
			('test', True, False, False), ('test', False, True, False), ('test', False, False, True))]
		verifie('tests.refus_seance', rl == [True, False, False, False, False], repr(rl))

	# -- Jalon J8 : tests de bout en bout du rajeunissement avancé (asynchrones, ≈ 1 min, source TEST) ------------
	ResultatsFran = []
	ResumeFran = 'non lancé'

	def LancerFran(self):
		"""Tests de bout en bout du rajeunissement avancé, sur plusieurs trames (≈ 1 min) : vrai worker FRAN, vrai
		calcul, source TEST p05 immobile (p03/p05 seulement ; âge 45 = valeur de TEST). Refus en direct (p04,
		« Deux visages », âge 20, âge absent), parité à l'image figée (sortie « ajout » contre A_k = F + Δ_k du
		worker, écart moyen ≤ 0,5 niveau dans le visage, s = 1 et 2), s = 0 exact avec l'option active, effacement au
		retrait du consentement. État rétabli à la fin. Résultat : ResumeFran, ResultatsFran."""
		app = self.ownerComp.par.Racine.eval()
		cap = app.op('capture')
		if cap.par.Source.eval() != 'test' or cap.op('camera').par.active.eval():
			self.ResumeFran = 'refusé : source TEST seulement, caméra inactive'
			return self.ResumeFran
		m, w, cons = app.op('mode2_embellir'), app.op('worker_ia'), app.op('consentement')
		self._lf = {'app': app, 'etape': 'demarrage', 'n': 0, 'res': [],
			'sauve': {'portrait': cap.par.Portrait.eval(), 'mouvement': bool(cap.par.Mouvement.eval()), 'age': int(cons.par.Age.eval()),
				'worker': bool(w.par.Active.eval()), 'active': bool(m.par.Franactive.eval()), 'acquitte': bool(m.par.Franacquitte.eval()),
				'lecture': bool(m.par.Lecture.eval()), 'force': float(m.par.Force.eval())}}
		self.ResultatsFran = []
		self.ResumeFran = 'en cours'
		cap.par.Portrait = 'closed-eyes'
		cap.par.Mouvement = False
		cons.par.Age = 45                       # valeur de TEST arbitraire (portrait public p05), jamais une estimation
		w.par.Active = True
		m.par.Franactive = True
		m.par.Franacquitte = True
		run("args[0]()", self._PasFran, delayFrames=30)
		return self.ResumeFran

	def _PasFran(self):
		v = self._lf
		app = v['app']
		cap, cons, m, w = app.op('capture'), app.op('consentement'), app.op('mode2_embellir'), app.op('worker_ia')
		x = m.op('fran').ext.FranExt
		verifie = lambda nom, ok, detail='': v['res'].append((nom, bool(ok), detail))
		v['n'] += 1
		suite = lambda e, d=10: (v.__setitem__('etape', e), v.__setitem__('n', 0), run("args[0]()", self._PasFran, delayFrames=d))
		if cap.par.Source.eval() != 'test' or cap.op('camera').par.active.eval():
			verifie('fran.bout_en_bout.confidentialite', False, 'source ou caméra changée pendant le test : arrêt')
			return self._FinFran()
		e = v['etape']
		if e == 'demarrage':
			rep = app.op('reperes_direct').ext.ReperesExt
			if x.Pret and x.Vivant() and w.ext.WorkerExt.Pret and rep.Present and rep.FiableAffiche:
				return suite('refus_p04')
			if v['n'] > 90:                  # ≈ 45 s
				verifie('fran.bout_en_bout.demarrage', False, 'worker FRAN %s, repères %s' % (x.Etat, w.ext.WorkerExt.Etat))
				return self._FinFran()
			return run("args[0]()", self._PasFran, delayFrames=30)
		if e == 'refus_p04':
			cap.par.Portrait = 'brow-frown'
			return suite('refus_p04_lire', 60)
		if e == 'refus_p04_lire':
			r1 = x.Calculer()
			v['refus'] = {'p04': (r1[1], x.Etat)}
			cap.par.Portrait = 'deux'
			return suite('refus_deux_lire', 60)
		if e == 'refus_deux_lire':
			v['refus']['deux'] = (x.Calculer()[1], x.Etat)
			cap.par.Portrait = 'closed-eyes'
			cons.par.Age = 20
			return suite('refus_age_lire', 60)
		if e == 'refus_age_lire':
			v['refus']['age_20'] = (x.Calculer()[1], x.Etat)
			cons.par.Age = 0
			v['refus']['age_0'] = (x.Calculer()[1], x.Etat)
			cons.par.Age = 45
			r = v['refus']
			verifie('fran.bout_en_bout.refus', r['p04'][0] == 'portrait' and r['deux'][0] == 'portrait' and r['age_20'][0] == 'age'
				and r['age_0'][0] == 'age_requis' and 'âge incertain' in r['p04'][1] and not x.AUnDelta(),
				repr({k: c for k, (c, t) in r.items()}))
			return suite('parite', 90)
		if e == 'parite':
			r = x.VerifieParite()
			if not r[0]:
				verifie('fran.bout_en_bout.parite', False, 'calcul refusé : %s' % r[2])
				return self._FinFran()
			return suite('parite_attente', 60)
		if e == 'parite_attente':
			if x._verif is not None and v['n'] < 120:
				return run("args[0]()", self._PasFran, delayFrames=10)
			pr = x.ResultatVerif or {}
			ok = all(k in pr and 'moyenne' in pr[k] and pr[k]['moyenne'] <= 0.5 and pr[k]['hors_visage_max'] <= 0.5 for k in (1.0, 2.0))
			calc = x.Mesures['calculs'][-1] if x.Mesures['calculs'] else {}
			verifie('fran.bout_en_bout.parite', ok, 's = 1 : %s ; s = 2 : %s ; calcul %s ms (%s)' % (
				{k: pr.get(1.0, {}).get(k) for k in ('moyenne', 'p99', 'effet_moyen', 'hors_visage_max')},
				{k: pr.get(2.0, {}).get(k) for k in ('moyenne', 'p99', 'effet_moyen', 'hors_visage_max')},
				calc.get('ms'), calc.get('fournisseur')))
			m.par.Lecture = False
			return suite('s0', 2)
		if e == 's0':
			m.par.Force = 0.0
			return suite('s0_lire', 10)
		if e == 's0_lire':
			ent, ren = m.op('entree').numpyArray(), m.op('rendu').numpyArray()
			exact = bool((np.rint(ent * 255) == np.rint(ren * 255)).all())
			verifie('fran.bout_en_bout.s0_exact', exact and x.AUnDelta() and m.op('fran/reglages')['actif'][0] == 0.0,
				'option active, Δ chargé, s = 0 : sortie = entrée au bit près %r' % exact)
			avant = x.AUnDelta()
			cons.ext.ConsentExt.Retire()
			v['retrait'] = (avant, x.AUnDelta(), bool(m.par.Franacquitte.eval()), x.Vivant())
			return suite('retrait_lire', 5)
		if e == 'retrait_lire':
			a, d, q, viv = v['retrait']
			verifie('fran.bout_en_bout.effacement_retrait', a and not d and not q and not viv and m.op('fran/delta1').width == 8,
				'Δ avant %r, après %r ; acquittement %r ; worker FRAN vivant %r' % (a, d, q, viv))
			return self._FinFran()

	def _FinFran(self):
		v = self._lf
		app = v['app']
		cap, cons, m, w = app.op('capture'), app.op('consentement'), app.op('mode2_embellir'), app.op('worker_ia')
		s = v['sauve']
		cap.par.Portrait = s['portrait']
		cap.par.Mouvement = s['mouvement']
		cons.par.Age = s['age']
		m.par.Lecture, m.par.Force = s['lecture'], s['force']
		m.par.Franactive, m.par.Franacquitte = s['active'], s['acquitte']
		w.par.Active = s['worker']
		self.ResultatsFran = list(v['res'])
		self.ResumeFran = '%d/%d' % (sum(1 for r in v['res'] if r[1]), len(v['res']))
		self._lf = None

	@staticmethod
	def _Sha256(chemin):
		import hashlib
		h = hashlib.sha256()
		with open(chemin, 'rb') as f:
			for bloc in iter(lambda: f.read(1 << 20), b''):
				h.update(bloc)
		return h.hexdigest()
