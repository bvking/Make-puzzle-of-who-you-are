"""Télécharge les modèles du worker depuis leurs URL officielles et vérifie leur SHA-256.

    worker/.venv/bin/python -I worker/telecharger_modeles.py [--verifier-source]

- Fichier présent avec la bonne empreinte : rien n'est téléchargé.
- Absent ou empreinte différente : téléchargement dans un fichier temporaire du même dossier,
  vérification, puis renommage. Une empreinte fausse arrête tout (code 1).
- --verifier-source : retélécharge en mémoire depuis l'URL officielle et compare à l'empreinte
  attendue (preuve de provenance), sans toucher au fichier.
Les modèles vont dans morphing_td/models/ (ignoré par Git).
"""
import hashlib
import json
import os
import sys
import urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)


def empreinte(donnees_ou_chemin):
	h = hashlib.sha256()
	if isinstance(donnees_ou_chemin, (bytes, bytearray)):
		h.update(donnees_ou_chemin)
	else:
		with open(donnees_ou_chemin, 'rb') as f:
			for bloc in iter(lambda: f.read(1 << 20), b''):
				h.update(bloc)
	return h.hexdigest()


def telecharger(url):
	import ssl
	try:
		import certifi  # installé avec mediapipe ; évite CERTIFICATE_VERIFY_FAILED sur macOS
		ctx = ssl.create_default_context(cafile=certifi.where())
	except ImportError:
		ctx = ssl.create_default_context()
	with urllib.request.urlopen(url, context=ctx, timeout=60) as r:
		return r.read()


def main():
	verifier = '--verifier-source' in sys.argv
	modeles = json.load(open(os.path.join(ICI, 'modeles.json'), encoding='utf-8'))
	ok = True
	for nom, m in modeles.items():
		chemin = os.path.join(RACINE, m['fichier'])
		if os.path.isfile(chemin) and empreinte(chemin) == m['sha256']:
			print('%s : présent, SHA-256 conforme' % nom)
		else:
			os.makedirs(os.path.dirname(chemin), exist_ok=True)
			donnees = telecharger(m['url'])
			if empreinte(donnees) != m['sha256']:
				print('%s : EMPREINTE DIFFÉRENTE après téléchargement, fichier refusé' % nom)
				ok = False
				continue
			tmp = chemin + '.partiel'
			with open(tmp, 'wb') as f:
				f.write(donnees)
			os.replace(tmp, chemin)
			print('%s : téléchargé (%d octets), SHA-256 conforme' % (nom, len(donnees)))
		if verifier:
			donnees = telecharger(m['url'])
			conforme = empreinte(donnees) == m['sha256'] and len(donnees) == m['taille']
			print('%s : source officielle %s (%d octets)' % (nom, 'CONFORME' if conforme else 'DIFFÉRENTE', len(donnees)))
			ok = ok and conforme
	return 0 if ok else 1


if __name__ == '__main__':
	sys.exit(main())
