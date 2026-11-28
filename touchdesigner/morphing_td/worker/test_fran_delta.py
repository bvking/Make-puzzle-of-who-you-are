"""Tests de fran_delta.py (unittest, sans dépendance de test). Aucune image de visage : données
synthétiques seulement. Les tests qui chargent fran.onnx sont sautés si le modèle est absent ;
le test d'exécution réelle (≈ 1 à 12 s selon le fournisseur) ne tourne qu'avec FRAN_TESTS_LENTS=1.

Lancement : worker/.venv/bin/python -I worker/test_fran_delta.py [-v]
Modèle    : variable FRAN_ONNX, sinon morphing_td/models/fran.onnx (hors Git).
"""
import os
os.environ["ORT_DISABLE_TELEMETRY"] = "1"     # avant tout import d'onnxruntime (télémétrie 1DS de Microsoft)
import math
import sys
import unittest

import numpy as np

sys.dont_write_bytecode = True                  # aucun worker/__pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fran_delta as F  # noqa: E402

ICI = os.path.dirname(os.path.abspath(__file__))
MODELE = os.environ.get("FRAN_ONNX", os.path.join(os.path.dirname(ICI), "models", "fran.onnx"))


def reperes_synthetiques(M=None):
	"""478 repères plausibles : les 5 points sur le gabarit (×1024), l'ovale sur une ellipse, la bouche
	et les yeux sur de petites ellipses ; puis passés par l'affine M (recadrage → image) si donnée."""
	lm = np.zeros((478, 3))
	g = F.GABARIT_FFHQ_512 * 1024
	cx, cy = 512.0, 560.0
	for i, k in enumerate(F.OVALE):                       # ellipse de l'ovale, ordre horaire depuis le haut
		a = -math.pi / 2 + 2 * math.pi * i / len(F.OVALE)
		lm[k, :2] = (cx + 300 * math.cos(a), cy + 390 * math.sin(a))
	for k in range(478):                                  # points restants : près du centre
		if not lm[k, :2].any():
			lm[k, :2] = (cx, cy)
	bc, by = 0.5 * (g[3] + g[4]), g[3][1] + 10
	haut, bas = F.BOUCHE_INT_HAUT, F.BOUCHE_INT_BAS
	for i, k in enumerate(haut):
		t = i / (len(haut) - 1)
		lm[k, :2] = (g[3][0] + t * (g[4][0] - g[3][0]), by - 25 * math.sin(math.pi * t))
	for i, k in enumerate(bas):
		t = i / (len(bas) - 1)
		lm[k, :2] = (g[3][0] + t * (g[4][0] - g[3][0]), by + 25 * math.sin(math.pi * t))
	for oeil, c in ((F.OEIL_G_IMAGE, g[0]), (F.OEIL_D_IMAGE, g[1])):
		for i, k in enumerate(oeil):
			a = math.pi + 2 * math.pi * i / len(oeil)
			lm[k, :2] = (c[0] + 45 * math.cos(a), c[1] + 15 * math.sin(a))
	for k, p in zip(F.INDICES_5_POINTS, g):
		lm[k, :2] = p
	lm[473, :2], lm[468, :2] = g[1], g[0]
	if M is not None:
		lm[:, :2] = F.appliquer_affine(M, lm)
	return lm


def similitude_connue(s=0.8, theta=0.3, t=(40.0, -25.0)):
	c, si = math.cos(theta), math.sin(theta)
	return np.array([[s * c, -s * si, t[0]], [s * si, s * c, t[1]]])


class FausseSession:
	"""Remplace onnxruntime : sortie = target + 0,01·(cible − source) (pour tester l'ordre et le cache)."""

	def __init__(self):
		self.appels = []

	def run(self, noms, entrees):
		x, d = entrees["target"], entrees["direction"]
		assert x.shape == (1, 3, 1024, 1024) and x.dtype == np.float32
		assert d.shape == (2,) and d.dtype == np.float32
		self.appels.append(tuple(np.round(d * 100, 4)))
		return [np.clip(x + 0.01 * (d[1] - d[0]) * 10, 0, 1)]


class TestAges(unittest.TestCase):

	def test_cibles(self):
		self.assertEqual(F.cibles_ages(45), {1: 40.0, 2: 35.0})
		self.assertEqual(F.cibles_ages(28, (1, 2)), {1: 23.0, 2: 20.0})
		self.assertEqual(F.cibles_ages(21), {1: 20.0, 2: 20.0})
		for a in (21, 22.5, 30, 64, 99):
			for k, b in F.cibles_ages(a).items():
				self.assertGreaterEqual(b, 20.0)
				self.assertLessEqual(a - b, 10.0)          # jamais plus de −10 ans
				self.assertLessEqual(b, a)

	def test_refus(self):
		for a in (20.99, 17, 0, -3, float("nan"), float("inf"), 100.5, 101, 150, 1e9):   # revue J8 : > 100 refusé
			with self.assertRaises(F.AgeRefuse):
				F.cibles_ages(a)
		self.assertEqual(F.cibles_ages(100), {1: 95.0, 2: 90.0})
		with self.assertRaises(ValueError):
			F.cibles_ages(40, (3,))

	def test_direction(self):
		d = F.direction(45, 40)
		self.assertEqual(d.dtype, np.float32)
		self.assertEqual(d.shape, (2,))
		np.testing.assert_allclose(d, [0.45, 0.40], atol=1e-7)
		np.testing.assert_allclose(F.direction(130, 120), [1.0, 1.0])


class TestAlignement(unittest.TestCase):

	def test_similitude_exacte(self):
		rng = np.random.default_rng(1)
		src = rng.uniform(0, 700, (5, 2))
		M = similitude_connue()
		dst = F.appliquer_affine(M, src)
		np.testing.assert_allclose(F.similitude(src, dst), M, atol=1e-9)

	def test_jamais_de_symetrie(self):
		src = np.array([[0, 0], [10, 0], [0, 10], [7, 3], [2, 9]], float)
		dst = src * np.array([-1, 1])                     # miroir : la meilleure similitude n'est pas un miroir
		M = F.similitude(src, dst)
		self.assertGreater(np.linalg.det(M[:, :2]), 0)

	def test_affine_vers_gabarit(self):
		Mi = similitude_connue(0.7, -0.2, (100.0, 60.0))   # recadrage → image
		lm = reperes_synthetiques(Mi)
		M = F.affine_recadrage(lm)
		np.testing.assert_allclose(F.appliquer_affine(M, F.cinq_points(lm)), F.GABARIT_FFHQ_512 * 1024, atol=1e-6)
		np.testing.assert_allclose(M, F.inverser(Mi), atol=1e-9)

	def test_aligner_convention_demi_pixel(self):
		"""Une tache gaussienne au point p (px, centre en i + 0,5) arrive en M(p) dans le recadrage."""
		Mi = similitude_connue(0.62, 0.15, (90.0, 120.0))
		lm = reperes_synthetiques(Mi)
		p = np.array([371.3, 402.8])
		yy, xx = np.mgrid[0:768, 0:768] + 0.5
		img = np.exp(-((xx - p[0]) ** 2 + (yy - p[1]) ** 2) / (2 * 3.0 ** 2))
		img = np.repeat(img[..., None], 3, 2).astype(np.float32)
		crop, M = F.aligner(img, lm, interpolation="lineaire")
		w = crop[..., 0].astype(np.float64)
		w = np.where(w > 0.05 * w.max(), w, 0)
		ys, xs = np.mgrid[0:1024, 0:1024] + 0.5
		c = np.array([(w * xs).sum() / w.sum(), (w * ys).sum() / w.sum()])
		np.testing.assert_allclose(c, F.appliquer_affine(M, p[None])[0], atol=0.05)

	def test_vers_image_aller_retour(self):
		"""Un champ lisse du recadrage, ramené dans l'image, vaut le champ lu en M(p)."""
		Mi = similitude_connue(0.62, 0.15, (90.0, 120.0))
		lm = reperes_synthetiques(Mi)
		M = F.affine_recadrage(lm)
		ys, xs = np.mgrid[0:1024, 0:1024] + 0.5
		champ = (np.sin(xs / 90.0) * np.cos(ys / 70.0)).astype(np.float32)
		img = F.vers_image(champ, M, 768)
		q = np.array([[300.5, 350.5], [420.5, 280.5], [380.5, 460.5]])
		cp = F.appliquer_affine(M, q)
		attendu = np.sin(cp[:, 0] / 90.0) * np.cos(cp[:, 1] / 70.0)
		lu = img[(q[:, 1] - 0.5).astype(int), (q[:, 0] - 0.5).astype(int)]
		np.testing.assert_allclose(lu, attendu, atol=0.01)

	def test_part_hors_image(self):
		Mi = similitude_connue(0.5, 0.0, (128.0, 128.0))   # recadrage 1024 → carré 512 au centre de l'image 768
		lm = reperes_synthetiques(Mi)
		M = F.affine_recadrage(lm)
		self.assertAlmostEqual(F.part_hors_image(M, 768), 0.0, places=6)
		self.assertGreater(F.part_hors_image(M, 400), 0.3)


class TestMasques(unittest.TestCase):

	def setUp(self):
		self.lm = reperes_synthetiques()

	def test_boite(self):
		m = F.masque_boite(1024, 0.3)
		self.assertEqual(m.shape, (1024, 1024))
		self.assertAlmostEqual(float(m[512, 512]), 1.0, places=4)
		# bord nul de 76 px puis flou σ = 38,4 px (recette E.1) : ≈ Φ(−2) au milieu d'un bord, Φ(−2)² au coin
		self.assertLess(float(m[0, 0]), 1e-3)
		self.assertLess(float(m[512, 0]), 0.03)
		self.assertLess(float(m[512, 10]), 0.05)
		np.testing.assert_allclose(m, m[::-1, ::-1], atol=1e-6)

	def test_bouche_yeux_ovale(self):
		g = F.GABARIT_FFHQ_512 * 1024
		b = F.masque_bouche(self.lm)
		centre_bouche = (0.5 * (g[3] + g[4]) + [0, 10]).astype(int)
		self.assertGreater(b[centre_bouche[1], centre_bouche[0]], 0.95)
		self.assertLess(b[int(g[2][1]), int(g[2][0])], 0.01)         # nez hors de la bouche
		y = F.masque_yeux(self.lm)
		self.assertGreater(y[int(g[0][1]), int(g[0][0])], 0.95)
		o = F.masque_ovale(self.lm, fondu=0.08)
		self.assertGreater(o[int(g[2][1]), int(g[2][0])], 0.99)      # centre du visage
		haut = self.lm[10, :2]
		self.assertLess(o[int(haut[1]), int(haut[0])], 0.05)          # bord du maillage : fondu à 0
		self.assertEqual(float(o[5, 5]), 0.0)

	def test_final_et_accessoires(self):
		conf = np.zeros((1024, 1024), np.float32)
		conf[500:520, 300:700] = 0.9                       # « monture » sombre
		rgb = np.full((1024, 1024, 3), 200, np.uint8)
		rgb[500:520, 300:700] = 30
		acc = F.masque_accessoires(conf, rgb, 0.5, 100.0)
		self.assertGreater(acc[510, 500], 0.99)
		self.assertLess(acc[600, 500], 0.01)
		claire = F.masque_accessoires(conf, np.full_like(rgb, 200), 0.5, 100.0)
		self.assertLess(claire.max(), 1e-6)               # critère de luminance : métal clair NON masqué
		defaut = F.masque_accessoires(conf)               # défaut recommandé : sans critère de luminance
		self.assertGreater(defaut[510, 500], 0.99)
		mq = F.masques(self.lm, accessoires=acc)
		self.assertLess(mq["final"][510, 500], 0.01)
		self.assertTrue(np.all(mq["final"] <= mq["boite"] + 1e-6))
		self.assertTrue(np.all((mq["final"] >= 0) & (mq["final"] <= 1)))


class TestCouleur(unittest.TestCase):

	def test_lab(self):
		np.testing.assert_allclose(F.rgb_vers_lab(np.ones(3)), [100, 0, 0], atol=1e-3)
		self.assertAlmostEqual(float(F.rgb_vers_lab(np.full(3, 0.5))[0]), 53.389, places=2)
		rng = np.random.default_rng(3)
		x = rng.uniform(0, 1, (64, 3))
		np.testing.assert_allclose(F.lab_vers_rgb(F.rgb_vers_lab(x)), x, atol=1e-6)

	def test_corriger_teint(self):
		"""Δ = éclaircissement uniforme (teint) + rides fines : la correction retire le premier, garde les secondes."""
		n = 256
		crop = np.empty((n, n, 3))
		crop[:] = (0.80, 0.62, 0.52)
		yy, xx = np.mgrid[0:n, 0:n]
		rides = 0.012 * np.sin(xx / 2.0)[..., None] * np.ones(3)
		delta = 0.02 + rides
		peau = np.ones((n, n), np.float32)
		avant = F.bilan_teint(crop, np.clip(crop + delta, 0, 1), peau)
		self.assertGreater(avant["dL_moyen"], 1.0)
		dc = F.corriger_teint(crop, delta, peau, sigma=12.0)
		apres = F.bilan_teint(crop, np.clip(crop + dc, 0, 1), peau)
		self.assertLessEqual(apres["dL_moyen"], 0.05)
		self.assertGreaterEqual(apres["dC_moyen"], -1.0)
		c = np.corrcoef(rides[16:-16, 16:-16, 1].ravel(), dc[16:-16, 16:-16, 1].ravel())[0, 1]
		self.assertGreater(c, 0.95)


class TestDeltas(unittest.TestCase):

	def test_ordre_cache_annulation(self):
		s = FausseSession()
		crop = np.full((1024, 1024, 3), 128, np.uint8)
		cache = {}
		etapes = []
		D = F.calculer_deltas(s, crop, 45, (1, 2), cache, progression=lambda f, e: etapes.append((round(f, 3), e)))
		self.assertEqual(s.appels, [(45.0, 45.0), (45.0, 40.0), (45.0, 35.0)])   # [source, cible]
		self.assertTrue(np.all(D[1] < 0) and np.all(D[2] < D[1]))               # rajeunir : signe négatif ici
		self.assertEqual(etapes[-1], (1.0, "terminé"))
		F.calculer_deltas(s, crop, 45, (2,), cache)
		self.assertEqual(len(s.appels), 4)                                       # FRAN(a → a) en cache
		D21 = F.calculer_deltas(FausseSession(), crop, 21, (1, 2))
		self.assertTrue(np.allclose(D21[1], D21[2]))                             # plancher 20 ans
		with self.assertRaises(F.Annule):
			F.calculer_deltas(FausseSession(), crop, 45, (1, 2), annule=lambda: True)
		with self.assertRaises(F.AgeRefuse):
			F.calculer_deltas(FausseSession(), crop, 19, (1,))

	def test_parallele_egal_au_sequentiel(self):
		"""J8 : les 3 appels en parallèle (3 sessions) donnent les mêmes Δ que les appels successifs."""
		crop = np.full((1024, 1024, 3), 120, np.uint8)
		seq = F.calculer_deltas(FausseSession(), crop, 45, (1, 2))
		sessions = [FausseSession() for _ in range(3)]
		etapes = []
		par = F.calculer_deltas_parallele(sessions, crop, 45, (1, 2), progression=lambda f, e: etapes.append(e))
		for k in (1, 2):
			np.testing.assert_array_equal(seq[k], par[k])
		self.assertEqual(sorted(a for s in sessions for a in s.appels), [(45.0, 35.0), (45.0, 40.0), (45.0, 45.0)])
		self.assertEqual(etapes[0], 'identite')
		self.assertEqual(etapes[-1], 'terminé')
		with self.assertRaises(ValueError):
			F.calculer_deltas_parallele(sessions[:2], crop, 45, (1, 2))
		with self.assertRaises(F.Annule):
			F.calculer_deltas_parallele(sessions, crop, 45, (1, 2), annule=lambda: True)


class TestTransport(unittest.TestCase):

	def setUp(self):
		import json
		chemin = os.path.join(os.path.dirname(ICI), "data", "topology.json")
		if os.path.isfile(chemin):
			with open(chemin, encoding="utf-8") as f:
				self.tri = np.asarray(json.load(f)["triangles"])
		else:
			self.skipTest("topology.json absent")
		Mi = similitude_connue(0.55, 0.1, (150.0, 110.0))
		lm = reperes_synthetiques(Mi)
		# sommets de la tessellation : une grille déformée (repères synthétiques insuffisants pour 852 triangles)
		rng = np.random.default_rng(5)
		base = np.zeros((478, 2))
		ang = rng.uniform(0, 2 * np.pi, 478)
		rad = np.sqrt(rng.uniform(0, 1, 478))
		base[:] = np.stack([384 + 150 * rad * np.cos(ang), 400 + 190 * rad * np.sin(ang)], 1)
		self.fige = base
		self.M = F.affine_recadrage(lm)

	def test_exact_pour_une_affine(self):
		"""Si l'image courante est une affine de l'image figée, le transport rend exactement le Δ déplacé."""
		ys, xs = np.mgrid[0:512, 0:512] + 0.5
		tex = np.stack([np.sin(xs / 20.0), np.cos(ys / 25.0), np.sin((xs + ys) / 30.0)], -1).astype(np.float32) * 0.02
		uv = F.coords_texture(self.fige, self.M)
		A = np.array([[0.97, -0.08, 21.0], [0.08, 0.97, -9.0]])
		cour = F.appliquer_affine(A, self.fige)
		img = np.full((768, 768, 3), 0.5)
		out, champ, couv = F.transporter(img, cour, tex, uv, self.tri, "additif")
		self.assertGreater(couv.sum(), 1000)
		# attendu : texture lue en (M ∘ A⁻¹)(q) / 1024 × 512
		G = F.appliquer_affine
		Ai = F.inverser(A)
		q = np.stack(np.nonzero(couv)[::-1], 1) + 0.5
		p = G(self.M, G(Ai, q)) / 1024 * 512
		attendu = F.echantillonner(tex, p[:, 0], p[:, 1])
		np.testing.assert_allclose(champ[couv], attendu, atol=2e-4)

	def test_relatif_exact_sous_gain(self):
		"""Variante relative : exacte pour un gain global en lumière linéaire (sans écrêtage)."""
		crop = np.full((64, 64, 3), 0.45)
		delta = np.full((64, 64, 3), 0.03)
		rho = F.rapport_lineaire(crop, delta, eps=0.0)
		for beta in (0.8, 1.2):
			cour = F.vers_srgb(F.vers_lineaire(crop) * beta)
			out = F.vers_srgb(F.vers_lineaire(cour) * (1 + rho))
			gt = F.vers_srgb(F.vers_lineaire(crop + delta) * beta)
			np.testing.assert_allclose(out, gt, atol=1e-6)

	def test_stockage_et_uv(self):
		d = np.random.default_rng(2).normal(0, 0.01, (1024, 1024, 3)).astype(np.float32)
		s = F.stocker(d, 512)
		self.assertEqual(s.shape, (512, 512, 3))
		self.assertEqual(s.dtype, np.float16)
		self.assertAlmostEqual(float(s.astype(np.float64).mean()), float(d.mean()), places=4)
		uv = F.coords_texture(self.fige, self.M)
		uvb = F.coords_texture(self.fige, self.M, origine_bas=True)
		np.testing.assert_allclose(uvb[:, 1], 1 - uv[:, 1])


class TestDirectEtFige(unittest.TestCase):

	def test_poids_images_cles(self):
		self.assertEqual(F.poids_images_cles(0), (0.0, 0.0))
		self.assertEqual(F.poids_images_cles(1), (1.0, 0.0))
		self.assertEqual(F.poids_images_cles(1.25), (0.75, 0.25))
		self.assertEqual(F.poids_images_cles(2), (0.0, 1.0))
		self.assertEqual(F.poids_images_cles(3), (0.0, 1.0))           # A‴ : jamais plus de −10 ans

	def test_gain_direct_et_garde(self):
		self.assertEqual(F.gain_direct(0, 0, 0.5), 1.0)
		self.assertAlmostEqual(F.gain_direct(0, 0, 5.0), 0.4)
		self.assertEqual(F.gain_direct(30, 0, 0.0), 0.0)
		self.assertTrue(0 < F.gain_direct(18, 0, 0) < 1)
		self.assertTrue(F.garde_pose_figee(-17.3, 8.9))                 # p05 accepté
		self.assertFalse(F.garde_pose_figee(25, 0))

	def test_pose_depuis_matrice(self):
		def Rx(a):
			c, s = math.cos(a), math.sin(a)
			return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

		def Ry(a):
			c, s = math.cos(a), math.sin(a)
			return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

		def Rz(a):
			c, s = math.cos(a), math.sin(a)
			return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
		R = Ry(math.radians(-17)) @ Rx(math.radians(9)) @ Rz(math.radians(26))
		m = np.eye(4)
		m[:3, :3] = 3.2 * R
		np.testing.assert_allclose(F.pose_depuis_matrice(m.ravel()), (-17, 9, 26), atol=1e-6)

	def test_calculer_image_figee_fausse_session(self):
		Mi = similitude_connue(0.55, 0.1, (150.0, 110.0))
		lm = reperes_synthetiques(Mi)
		img = np.full((768, 768, 3), 150, np.uint8)
		r = F.calculer_image_figee(FausseSession(), img, lm, 45, (1, 2), taille_stockage=512)
		self.assertEqual(sorted(r.textures), [1, 2])
		self.assertEqual(r.textures[1].shape, (512, 512, 3))
		self.assertEqual(r.textures[1].dtype, np.float16)
		self.assertEqual(r.uv.shape, (478, 2))
		self.assertEqual(r.ages, {1: 40.0, 2: 35.0})
		self.assertLessEqual(r.bilans[1]["dL_moyen"], 1e-6)              # jamais d'éclaircissement
		with self.assertRaises(F.AgeRefuse):
			F.calculer_image_figee(FausseSession(), img, lm, 20, (1,))


class TestRepli(unittest.TestCase):

	def test_repli_cpu_a_l_execution(self):
		class Panne:
			def run(self, noms, entrees):
				raise RuntimeError("partition CoreML")
		orig = F.creer_session
		try:
			F.creer_session = lambda *a, **k: (FausseSession(), F.InfoSession("CPU", ("CPUExecutionProvider",), 1.0))
			m = F.MoteurFran.__new__(F.MoteurFran)
			m.chemin, m.threads = "x", 4
			m.session, m.info = Panne(), F.InfoSession("CoreML/CPUAndGPU", ("CoreMLExecutionProvider",), 1.0)
			D = F.calculer_deltas(m, np.full((1024, 1024, 3), 100, np.uint8), 45, (1,))
			self.assertEqual(m.info.fournisseur, "CPU (repli)")
			self.assertEqual(m.info.essais[0][0], "CoreML/CPUAndGPU")
			self.assertEqual(D[1].shape, (1024, 1024, 3))
		finally:
			F.creer_session = orig

	def test_dossier_cache(self):
		d = F.dossier_cache_coreml("/tmp/x")
		self.assertTrue(d.startswith("/tmp/x/fran-725bb979bda169e0-ort"))


@unittest.skipUnless(os.path.isfile(MODELE), "fran.onnx absent")
class TestModeleReel(unittest.TestCase):

	def test_contrat(self):
		import onnxruntime as ort
		so = ort.SessionOptions()
		so.log_severity_level = 3
		s = ort.InferenceSession(MODELE, so, providers=["CPUExecutionProvider"])
		e = {i.name: (i.shape, i.type) for i in s.get_inputs()}
		o = {i.name: (i.shape, i.type) for i in s.get_outputs()}
		self.assertEqual(e, {"target": (["batch", 3, 1024, 1024], "tensor(float)"), "direction": ([2], "tensor(float)")})
		self.assertEqual(o, {"output": (["batch", 3, 1024, 1024], "tensor(float)")})

	def test_empreinte(self):
		self.assertTrue(F.verifier_modele(MODELE))

	@unittest.skipUnless(os.environ.get("FRAN_TESTS_LENTS") == "1", "FRAN_TESTS_LENTS=1 pour l'exécution réelle")
	def test_execution_identite_synthetique(self):
		s, info = F.creer_session(MODELE, os.environ.get("FRAN_FOURNISSEUR", "auto"),
			cache_coreml=os.environ.get("FRAN_CACHE_COREML"))
		yy, xx = np.mgrid[0:1024, 0:1024] / 1024.0
		x = np.stack([0.6 + 0.2 * np.sin(5 * xx), 0.5 + 0.2 * np.cos(4 * yy), 0.45 + 0.1 * np.sin(3 * (xx + yy))], -1)
		y = F.executer_fran(s, x, 45, 45)
		self.assertEqual(y.shape, (1024, 1024, 3))
		self.assertLess(float(np.abs(y - x).mean() * 255), 2.0)               # FRAN(a → a) ≈ entrée
		self.assertTrue(np.all((y >= 0) & (y <= 1)))
		self.assertLess(float(np.abs(y[:8, :8] - x[:8, :8]).max()), 1e-6)     # coin : masque interne nul
		self.assertTrue(F.controle_synthetique(s))                             # parité avec la référence CPU


if __name__ == "__main__":
	unittest.main()
