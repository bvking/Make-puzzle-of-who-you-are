"""Télécharge les modèles du worker depuis leurs URL officielles et vérifie leur SHA-256.

    worker/.venv/bin/python -I worker/telecharger_modeles.py [--avec fran] [--verifier-source] [--liste]

- Fichier présent avec la bonne empreinte : rien n'est téléchargé.
- Absent ou empreinte différente : téléchargement dans un fichier temporaire du même dossier,
  vérification, puis renommage. Une empreinte fausse arrête tout (code 1).
- Entrées « optionnel » (J8 : « fran », rajeunissement avancé, brevet US 12,307,616 B2, données
  d'entraînement non commerciales) : JAMAIS téléchargées par défaut. Seulement sur demande explicite
  (--avec fran), après lecture de l'avertissement et acquittement dans TouchDesigner. Un fichier
  optionnel déjà présent est vérifié (empreinte) mais jamais retéléchargé sans --avec.
- --verifier-source : retélécharge en mémoire depuis l'URL officielle et compare à l'empreinte
  attendue (preuve de provenance), sans toucher au fichier ; seulement pour les entrées retenues.
- --liste : affiche les entrées, leur statut (optionnelle ou non) et leur présence, sans réseau.
Les modèles vont dans morphing_td/models/ (ignoré par Git : models/.gitignore).
"""
import argparse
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
	with urllib.request.urlopen(url, context=ctx, timeout=120) as r:
		return r.read()


def retenues(modeles, avec):
	"""Entrées à traiter : toutes les obligatoires, et les optionnelles nommées par --avec."""
	inconnues = [n for n in avec if n not in modeles]
	if inconnues:
		raise SystemExit('entrée inconnue : %s' % ', '.join(inconnues))
	return [(nom, m) for nom, m in modeles.items() if not m.get('optionnel') or nom in avec]


def main(argv=None):
	ap = argparse.ArgumentParser(description='Modèles du worker (URL officielles, SHA-256).')
	ap.add_argument('--avec', action='append', default=[], help='entrée optionnelle à inclure (ex. fran)')
	ap.add_argument('--verifier-source', action='store_true')
	ap.add_argument('--liste', action='store_true')
	a = ap.parse_args(argv)
	modeles = json.load(open(os.path.join(ICI, 'modeles.json'), encoding='utf-8'))
	if a.liste:
		for nom, m in modeles.items():
			chemin = os.path.join(RACINE, m['fichier'])
			print('%-18s %-12s %s' % (nom, 'optionnelle' if m.get('optionnel') else 'obligatoire',
				'présent' if os.path.isfile(chemin) else 'absent'))
		return 0
	ok = True
	choix = retenues(modeles, a.avec)
	for nom, m in modeles.items():
		if m.get('optionnel') and nom not in a.avec:
			chemin = os.path.join(RACINE, m['fichier'])
			if os.path.isfile(chemin):
				conforme = empreinte(chemin) == m['sha256']
				print('%s : optionnelle, présente, SHA-256 %s (non retéléchargée)' % (nom, 'conforme' if conforme else 'DIFFÉRENTE'))
				ok = ok and conforme
			else:
				print('%s : optionnelle, non téléchargée (--avec %s après acquittement de l\'avertissement)' % (nom, nom))
	for nom, m in choix:
		chemin = os.path.join(RACINE, m['fichier'])
		if os.path.isfile(chemin) and empreinte(chemin) == m['sha256']:
			print('%s : présent, SHA-256 conforme' % nom)
		else:
			os.makedirs(os.path.dirname(chemin), exist_ok=True)
			donnees = telecharger(m['url'])
			if empreinte(donnees) != m['sha256'] or len(donnees) != m['taille']:
				print('%s : EMPREINTE OU TAILLE DIFFÉRENTE après téléchargement, fichier refusé' % nom)
				ok = False
				continue
			tmp = chemin + '.partiel'
			with open(tmp, 'wb') as f:
				f.write(donnees)
			os.replace(tmp, chemin)
			print('%s : téléchargé (%d octets), SHA-256 conforme' % (nom, len(donnees)))
		if a.verifier_source:
			donnees = telecharger(m['url'])
			conforme = empreinte(donnees) == m['sha256'] and len(donnees) == m['taille']
			print('%s : source officielle %s (%d octets)' % (nom, 'CONFORME' if conforme else 'DIFFÉRENTE', len(donnees)))
			ok = ok and conforme
	return 0 if ok else 1


if __name__ == '__main__':
	sys.exit(main())
