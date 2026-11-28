"""Cohérence entre scripts/lib/fran_direct.py (TouchDesigner) et worker/fran_delta.py (worker FRAN).

Les deux modules portent les mêmes règles (âges, pose, gain du direct, poids des images clés, masque de la
bouche, protocole binaire) ; ce test vérifie qu'ils ne divergent pas. Données synthétiques seulement.
Lancement : worker/.venv/bin/python -I worker/test_fran_direct.py
"""
import os
os.environ['ORT_DISABLE_TELEMETRY'] = '1'
import importlib.util
import math
import struct
import sys
import unittest

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True          # aucun worker/__pycache__ (le worker n'écrit rien sur le disque)
sys.path.insert(0, ICI)
import fran_delta as F  # noqa: E402

_spec = importlib.util.spec_from_file_location('fran_direct', os.path.join(os.path.dirname(ICI), 'scripts', 'lib', 'fran_direct.py'))
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)


def secrets_hex(n):
	import secrets
	return secrets.token_hex(n)


class TestCoherence(unittest.TestCase):

	def test_ages(self):
		for a in (21, 22.5, 27, 30, 45, 64, 99, 100):
			self.assertEqual(D.cibles_ages(a), F.cibles_ages(a))
		for a in (20.99, 0, -3, float('nan'), 100.5, 101, 150, 1e9):      # revue J8 : borne haute à 100 ans
			with self.assertRaises(ValueError):
				D.cibles_ages(a)
			with self.assertRaises(ValueError):
				F.cibles_ages(a)
		self.assertEqual((D.AGE_MIN, D.AGE_MAX, D.AGE_CIBLE_MIN, D.PAS_ANS, D.K_MAX),
			(F.AGE_DECLARE_MIN, F.AGE_DECLARE_MAX, F.AGE_CIBLE_MIN, F.PAS_ANS, F.K_MAX))
		# Au-delà de 100 ans, « direction » (âge / 100 bornée à 1) ne rajeunirait plus de 5 / 10 ans.
		self.assertLess(float(F.direction(105, 100)[0] - F.direction(105, 100)[1]), 0.05)

	def test_regle_portrait_et_age(self):
		base = {'active': True, 'acquitte': True, 'pret': True, 'occupe': False, 'camera': False, 'session': False,
			'age': 45, 'portrait': 'closed-eyes', 'portrait_verifie': True, 'worker_reperes': True, 'present': True,
			'nb_visages': 1, 'fiable': True, 'texte_garde': '', 'lacet': 3.0, 'tangage': 4.0}
		code = lambda **v: D.regle_calcul(dict(base, **v))[1]
		self.assertEqual(code(), '')
		self.assertEqual(code(portrait_verifie=False), 'portrait')            # image repointée : refus
		self.assertEqual(code(camera=True, session=True, portrait_verifie=False), '')   # caméra : sans objet
		self.assertEqual(code(age=101), 'age')
		self.assertEqual(code(age=100), '')
		# Empreintes autorisées = PNG publics préparés de p03 et p05 (et data/landmarks.json) ; p04 jamais.
		import json
		racine = os.path.dirname(ICI)
		with open(os.path.join(racine, 'data', 'landmarks.json'), encoding='utf-8') as f:
			portraits = json.load(f)['portraits']
		self.assertEqual(sorted(D.PORTRAITS_TEST_SHA256), sorted(D.PORTRAITS_TEST))
		for cle, attendu in D.PORTRAITS_TEST_SHA256.items():
			self.assertEqual(D.empreinte_fichier(os.path.join(racine, 'data', 'prepared-%s.png' % cle)), attendu)
			self.assertEqual(portraits[cle]['imageSha256'], attendu)
		self.assertNotIn('brow-frown', D.PORTRAITS_TEST_SHA256)

	def test_poignee_et_textes(self):
		import fran_worker as W
		j, a, b = secrets_hex(16), secrets_hex(16), secrets_hex(16)
		for role in ('worker', 'td'):
			self.assertEqual(D.preuve(j, role, a, b), W.preuve(j, role, a, b))
		self.assertNotEqual(D.preuve(j, 'worker', a, b), D.preuve(j, 'td', a, b))
		self.assertNotEqual(D.preuve(j, 'worker', a, b), D.preuve(secrets_hex(16), 'worker', a, b))
		self.assertTrue(D.preuve_valide(D.preuve(j, 'td', a, b), W.preuve(j, 'td', a, b)))
		self.assertFalse(D.preuve_valide(D.preuve(j, 'td', a, b), None))
		self.assertIn('8 s', D.texte_chargement('coreml:CPUOnly', '3'))
		self.assertIn('5 s', D.texte_chargement('coreml:CPUAndGPU', 1))
		self.assertNotIn('≈', D.texte_chargement('cpu', 1))

	def test_pose_gain_poids(self):
		rng = np.random.default_rng(4)
		for _ in range(20):
			m = np.eye(4)
			q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
			if np.linalg.det(q) < 0:
				q[:, 0] *= -1
			m[:3, :3] = 2.5 * q
			np.testing.assert_allclose(D.pose_depuis_matrice(m.ravel()), F.pose_depuis_matrice(m.ravel()), atol=1e-9)
		for dl, dt, v in ((0, 0, 0), (13, 0, 0.5), (30, 2, 3.0), (5, 18, 1.7)):
			self.assertAlmostEqual(D.gain_direct(dl, dt, v), F.gain_direct(dl, dt, v), places=12)
		for s in (0, 0.3, 1, 1.5, 2, 2.7, 3):
			self.assertEqual(D.poids_images_cles(s), F.poids_images_cles(s))
		self.assertEqual((D.LACET_MAX_FIGE, D.TANGAGE_MAX_FIGE), (F.LACET_MAX_FIGE, F.TANGAGE_MAX_FIGE))
		self.assertIsNone(D.pose_depuis_matrice(np.zeros(16)))

	def test_bouche_et_points(self):
		lm = np.zeros((478, 3))
		self.assertEqual(list(D.BOUCHE_INTERIEUR), [int(i) for i in [*F.BOUCHE_INT_HAUT, *F.BOUCHE_INT_BAS[::-1][1:-1]]])
		self.assertEqual(D.CINQ_POINTS, F.INDICES_5_POINTS)
		lm[468, :2], lm[473, :2] = (300, 400), (420, 400)
		dil, sig = D.echelle_bouche(lm)
		self.assertAlmostEqual(dil, 0.025 * 120)
		self.assertAlmostEqual(sig, 0.012 * 120)

	def test_protocole(self):
		import fran_worker as W
		self.assertEqual(D.ENTETE_DEMANDE.format, W.ENTETE_DEMANDE.format)
		self.assertEqual(D.ENTETE_DELTA.format, W.ENTETE_DELTA.format)
		self.assertEqual(D.ENTETE_META.format, W.ENTETE_META.format)
		self.assertEqual(D.DRAPEAU_CONTROLE, W.DRAPEAU_CONTROLE)
		img = np.zeros((768, 768, 3), np.uint8)
		lm = np.zeros((478, 3))
		lm[:, 0] = np.linspace(100, 600, 478)
		lm[:, 1] = 384
		msg = D.demande(7, 3, 45, (1, 2), img, lm, np.eye(4).ravel(), D.DRAPEAU_CONTROLE)
		ident, gen, age, ks, drap, image, rep, mat = W.lire_demande(msg)
		self.assertEqual((ident, gen, age, ks, drap), (7, 3, 45.0, (1, 2), 1))
		self.assertEqual(image.shape, (768, 768, 3))
		np.testing.assert_allclose(rep[:, :2], lm[:, :2], atol=1e-3)
		for age_refuse in (20.0, float('nan'), 101.0, 1e9):
			with self.assertRaises(W.Refus):
				W.lire_demande(D.demande(1, 1, age_refuse, (1,), img, lm, np.eye(4).ravel()))
		with self.assertRaises(W.Refus):           # k = 3 (masque 0b100) : jamais au-delà de −10 ans
			W.lire_demande(D.ENTETE_DEMANDE.pack(b'FRQ1', 1, 1, 45.0, 4, 768, 478, 0) + msg[D.ENTETE_DEMANDE.size:])
		t = (np.arange(512 * 512 * 3, dtype=np.float32).reshape(512, 512, 3) % 7 - 3) / 255.0
		m = D.ENTETE_DELTA.pack(b'FRD1', 7, 3, 2, 512, 3) + t.astype('<f2').tobytes()
		magic, i, g, k, d = D.lire_delta(m)
		self.assertEqual((magic, i, g, k), (b'FRD1', 7, 3, 2))
		np.testing.assert_allclose(d, t, atol=1e-3)
		tex = D.texture_td(d)
		self.assertTrue(tex.flags['C_CONTIGUOUS'])
		np.testing.assert_allclose(tex[0, :, :3], d[-1])          # ligne 0 = BAS (copyNumpyArray)
		uv = D.uv_td(np.array([[0.25, 0.1]]))
		np.testing.assert_allclose(uv, [[0.25, 0.9]])


if __name__ == '__main__':
	unittest.main()
