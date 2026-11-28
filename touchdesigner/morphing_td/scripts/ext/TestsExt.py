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

		# -- Jalon J1 : cartes de préparation (donnees/cartes) ----------------------------
		self._TestsCartes(app, dn, mo, dossier, verifie)

		# -- Jalon J3 (géométrie) : garde canonique, pose 3D, profondeur, anneau, animation --
		self._TestsGeometrieJ3(app, dn, mo, verifie)

		# -- Jalon J7 (direct, partie 1) : capture, consentement, worker, repères en direct --
		self._TestsDirectJ7(app, dn, verifie)

		# -- Jalon J7 (direct, partie 2) : mode 2 A → A′ → A″ en direct, écran de présentation --
		self._TestsMode2J7(app, dn, verifie)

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

	@staticmethod
	def _Sha256(chemin):
		import hashlib
		h = hashlib.sha256()
		with open(chemin, 'rb') as f:
			for bloc in iter(lambda: f.read(1 << 20), b''):
				h.update(bloc)
		return h.hexdigest()
