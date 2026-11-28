"""ConsentExt : barrière de consentement minimale (spec §4.3), COMP « consentement ».

Deux cases, exactement le texte de la spec §4.3 :
  - « J'accepte que mon visage soit capté et transformé sur cet ordinateur » (Accepte)
  - « Je confirme être majeur(e) » (Majeur)
Le texte complet (traitement local, rien n'est enregistré, étiquette « Image modifiée par IA »,
effacement) est dans le Text DAT « texte_consentement » de ce COMP.

Règles :
  - Session (propriété dépendable) vaut False au chargement du projet et à chaque réinitialisation,
    QUELLES QUE SOIENT les cases sauvegardées : la caméra ne peut donc jamais s'ouvrir à la
    réouverture du .toe avant un nouveau geste de la personne (spec §4.4).
  - Session passe à True seulement quand les deux cases sont cochées pendant la séance
    (Parameter Execute DAT « suivi_cases »).
  - Retire() : décoche tout, coupe la caméra et efface tout de suite les repères en mémoire.
  - Pendant l'enregistrement du .toe, AvantSauvegarde() met les cases à 0 dans le fichier
    (sans couper la séance) ; ApresSauvegarde() les rétablit.
Aucune trace n'est écrite : ni nom, ni date sur le disque (la trace locale vit en mémoire).
"""
import datetime

import TDFunctions as TDF


class ConsentExt:

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		TDF.createProperty(self, 'Session', value=False, dependable=True, readOnly=False)
		self.Trace = None          # trace locale sans nom, en mémoire seulement (spec §4.3)
		self._sauve = None

	def CasesCochees(self):
		p = self.ownerComp.par
		return bool(p.Accepte.eval()) and bool(p.Majeur.eval())

	def SuiviCases(self):
		"""Appelé par le Parameter Execute DAT quand une case change."""
		if self._sauve is not None:      # changement fait par AvantSauvegarde : ignoré
			return
		if self.CasesCochees():
			if not self.Session:
				self.Session = True
				self.Trace = {'date': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
					'portee': ['capture', 'transformation locale', 'reperes en direct'],
					'attestations': {'accord': True, 'majeur': True},
					'version': str(self.ownerComp.parent().par.Version.eval())}
		elif self.Session:
			self.Retire()

	def Retire(self):
		"""Retrait du consentement : effacement immédiat (spec §4.3)."""
		self.Session = False
		self.Trace = None
		p = self.ownerComp.par
		self._sauve = 'retrait'
		p.Accepte = False
		p.Majeur = False
		self._sauve = None
		app = self.ownerComp.parent()
		app.op('capture').par.Active = False
		app.op('reperes_direct').Purge()

	def AvantSauvegarde(self):
		p = self.ownerComp.par
		self._sauve = (bool(p.Accepte.eval()), bool(p.Majeur.eval()))
		p.Accepte = False
		p.Majeur = False

	def ApresSauvegarde(self):
		if not isinstance(self._sauve, tuple):
			return
		accepte, majeur = self._sauve
		p = self.ownerComp.par
		p.Accepte = accepte
		p.Majeur = majeur
		self._sauve = None
