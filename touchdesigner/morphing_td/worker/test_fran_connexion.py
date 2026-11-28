"""Connexions du worker FRAN (revue J8), hors de TouchDesigner, SANS modèle ni visage (rapide, ≈ 3 s).

Le serveur du vrai fran_worker.Worker tourne dans ce processus, avec une session factice (aucun modèle chargé,
aucune image). Vérifie : poignée de main sans jeton sur la connexion (défi, preuve du worker, preuve de
TouchDesigner), preuve fausse refusée et connexion fermée, ancien « hello » avec jeton refusé, binaire avant
l'authentification refusé, délai d'authentification, plafond des connexions non authentifiées, une seule
connexion authentifiée (la nouvelle remplace l'ancienne), en-tête Origin refusé, âge > 100 refusé par
lire_demande, priorité appliquée dans chaque fil « fran-appel ».
Lancement : worker/.venv/bin/python -I worker/test_fran_connexion.py
"""
import os
os.environ['ORT_DISABLE_TELEMETRY'] = '1'
import argparse
import asyncio
import json
import secrets
import socket
import sys
import threading
import unittest

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, ICI)
import fran_delta as F  # noqa: E402
import fran_worker as W  # noqa: E402

from websockets.asyncio.client import connect  # noqa: E402
from websockets.exceptions import ConnectionClosed, InvalidStatus  # noqa: E402


def port_libre():
	s = socket.socket()
	s.bind(('127.0.0.1', 0))
	p = s.getsockname()[1]
	s.close()
	return p


class WorkerSansModele(W.Worker):
	"""Le vrai serveur du worker, sans session FRAN : « prêt » tout de suite, aucun calcul possible."""

	async def charger(self):
		self.etat = 'pret'
		self.info_session = {'fournisseur': 'factice', 'paralleles': 1}
		self.session_prete.set()
		if self.ws is not None:
			await self._annoncer(self.ws)


def arguments(port):
	return argparse.Namespace(port=port, parent_pid=0, sha256='0' * 64, priorite='normale', paralleles=1,
		fournisseur='cpu', stockage=512, threads=1, segmenteur='', cache_coreml='')


async def code_fermeture(ws, delai=3.0):
	"""Code de fermeture reçu (None si la connexion reste ouverte pendant `delai`)."""
	try:
		while True:
			await asyncio.wait_for(ws.recv(), delai)
	except ConnectionClosed as e:
		return e.rcvd.code if e.rcvd is not None else -1
	except asyncio.TimeoutError:
		return None


async def poignee(ws, jeton, gen=1, preuve_td=None):
	"""Poignée de main côté TouchDesigner ; renvoie (preuve du worker valide ?, message suivant)."""
	defi = secrets.token_hex(16)
	await ws.send(json.dumps({'type': 'hello', 'gen': gen, 'defi': defi}))
	d = json.loads(await ws.recv())
	ok = d.get('type') == 'defi' and W.preuve_valide(W.preuve(jeton, 'worker', defi, d.get('defi')), d.get('preuve'))
	p = preuve_td if preuve_td is not None else W.preuve(jeton, 'td', d.get('defi'), defi)
	await ws.send(json.dumps({'type': 'auth', 'gen': gen, 'preuve': p}))
	return ok, json.loads(await ws.recv())


class TestConnexions(unittest.IsolatedAsyncioTestCase):

	async def asyncSetUp(self):
		self.port = port_libre()
		self.jeton = secrets.token_hex(16)
		self.worker = WorkerSansModele(arguments(self.port), self.jeton)
		self.tache = asyncio.ensure_future(self.worker.principal())
		self.uri = 'ws://127.0.0.1:%d' % self.port
		for _ in range(100):                      # attendre l'écoute
			try:
				ws = await connect(self.uri)
				await ws.close()
				break
			except OSError:
				await asyncio.sleep(0.02)
		await asyncio.sleep(0.05)

	async def asyncTearDown(self):
		self.worker.arret.set()
		await asyncio.wait_for(self.tache, 5)

	async def test_poignee_de_main(self):
		ws = await connect(self.uri)
		ok, rep = await poignee(ws, self.jeton)
		self.assertTrue(ok)                       # le worker prouve qu'il connaît le jeton
		self.assertEqual(rep['type'], 'hello_ok')
		ready = json.loads(await ws.recv())
		self.assertEqual(ready['type'], 'ready')
		await ws.send(json.dumps({'type': 'ping', 'id': 3}))
		self.assertEqual(json.loads(await ws.recv())['type'], 'pong')
		await ws.close()

	async def test_preuve_fausse_refusee(self):
		ws = await connect(self.uri)
		ok, rep = await poignee(ws, self.jeton, preuve_td='0' * 64)
		self.assertTrue(ok)
		self.assertEqual((rep['type'], rep['code']), ('error', 'jeton'))
		self.assertEqual(await code_fermeture(ws), 4001)
		# Un client qui ne connaît pas le jeton ne peut pas vérifier la preuve du worker non plus.
		ws = await connect(self.uri)
		ok, rep = await poignee(ws, 'f' * 32)
		self.assertFalse(ok)
		self.assertEqual(rep.get('code'), 'jeton')

	async def test_ancien_hello_et_binaire_refuses(self):
		ws = await connect(self.uri)
		await ws.send(json.dumps({'type': 'hello', 'token': self.jeton, 'gen': 1}))   # le jeton n'est plus accepté ainsi
		self.assertEqual(await code_fermeture(ws), 4001)
		ws = await connect(self.uri)
		await ws.send(b'FRQ1' + bytes(40))
		self.assertEqual(await code_fermeture(ws), 4001)
		self.assertGreaterEqual(self.worker.stats['jeton_refuse'], 2)

	async def test_delai_authentification(self):
		ancien = W.DELAI_AUTH
		W.DELAI_AUTH = 0.3
		try:
			ws = await connect(self.uri)
			t0 = asyncio.get_running_loop().time()
			code = await code_fermeture(ws, 3.0)
			duree = asyncio.get_running_loop().time() - t0
		finally:
			W.DELAI_AUTH = ancien
		self.assertEqual(code, 4001)
		self.assertLess(duree, 2.0)
		self.assertEqual(self.worker.stats['auth_absente'], 1)

	async def test_plafond_non_authentifiees(self):
		ouvertes = [await connect(self.uri) for _ in range(W.MAX_NON_AUTHENTIFIEES)]
		await asyncio.sleep(0.1)
		de_trop = await connect(self.uri)
		self.assertEqual(await code_fermeture(de_trop), 1013)
		ok, rep = await poignee(ouvertes[0], self.jeton)    # une connexion en attente peut toujours s'authentifier
		self.assertTrue(ok)
		self.assertEqual(rep['type'], 'hello_ok')
		for ws in ouvertes:
			await ws.close()
		await asyncio.sleep(0.1)
		self.assertEqual(self.worker.non_authentifiees, 0)

	async def test_une_seule_connexion_authentifiee(self):
		a = await connect(self.uri)
		ok_a, rep_a = await poignee(a, self.jeton)
		b = await connect(self.uri)
		ok_b, rep_b = await poignee(b, self.jeton)
		self.assertTrue(ok_a and ok_b)
		self.assertEqual((rep_a['type'], rep_b['type']), ('hello_ok', 'hello_ok'))
		self.assertEqual(await code_fermeture(a), 4002)     # l'ancienne est fermée
		self.assertIs(self.worker.ws is not None, True)
		self.assertEqual(self.worker.stats['remplacees'], 1)
		json.loads(await b.recv())                          # ready
		await b.send(json.dumps({'type': 'ping', 'id': 9}))
		self.assertEqual(json.loads(await b.recv())['type'], 'pong')
		await b.close()

	async def test_origine_refusee(self):
		with self.assertRaises(InvalidStatus) as e:
			await connect(self.uri, origin='http://exemple.invalid')
		self.assertEqual(e.exception.response.status_code, 403)
		ws = await connect(self.uri)                        # sans Origin (comme TouchDesigner) : accepté
		ok, rep = await poignee(ws, self.jeton)
		self.assertTrue(ok and rep['type'] == 'hello_ok')
		await ws.close()


class TestDemandeEtPriorite(unittest.TestCase):

	def _demande(self, age):
		img = np.zeros((768, 768, 3), np.uint8)
		lm = np.zeros((478, 3), np.float32)
		lm[:, 0] = np.linspace(100, 600, 478)
		lm[:, 1] = 384
		return (W.ENTETE_DEMANDE.pack(b'FRQ1', 1, 1, float(age), 3, 768, 478, 0) + img.tobytes()
			+ lm.astype('<f4').tobytes() + np.eye(4, dtype='<f4').tobytes())

	def test_age_borne_haute(self):
		self.assertEqual(W.lire_demande(self._demande(100))[2], 100.0)
		for age in (100.5, 101, 150, 1e9):
			with self.assertRaises(W.Refus) as e:
				W.lire_demande(self._demande(age))
			self.assertEqual(e.exception.code, 'age')
		with self.assertRaises(F.AgeRefuse):
			F.cibles_ages(101)
		self.assertEqual(F.cibles_ages(100), {1: 95.0, 2: 90.0})

	def test_priorite_dans_chaque_fil(self):
		class Session:
			def run(self, noms, entrees):
				return [entrees['target'] + 0.001 * float(entrees['direction'][1])]

		vus = set()
		verrou = threading.Lock()

		def init():
			with verrou:
				vus.add(threading.current_thread().name)

		crop = np.zeros((1024, 1024, 3), np.uint8)
		D = F.calculer_deltas_parallele([Session(), Session(), Session()], crop, 45, (1, 2), initialiser_fil=init)
		self.assertEqual(sorted(D), [1, 2])
		self.assertEqual(len(vus), 3)                      # 3 fils « fran-appel », chacun initialisé
		self.assertTrue(all(n.startswith('fran-appel') for n in vus))


if __name__ == '__main__':
	unittest.main()
