"""ConsentExt : barrière de consentement minimale (spec §4.3), COMP « consentement ».

Deux cases, exactement le texte de la spec §4.3 :
  - « J'accepte que mon visage soit capté et transformé sur cet ordinateur » (Accepte)
  - « Je confirme être majeur(e) » (Majeur)
et le champ « Âge déclaré » (Age, entier, 0 = non déclaré ; jalon J8, spec §4.3 et §4.13) : c'est la
SEULE source d'âge de l'application (aucun âge n'est estimé, spec §1.5 et §7.4).
Le texte complet (traitement local, rien n'est enregistré, étiquette « Image modifiée par IA »,
âge déclaré, effacement) est dans le Text DAT « texte_consentement » de ce COMP.

Règles :
  - Session (propriété dépendable) vaut False au chargement du projet et à chaque réinitialisation,
    QUELLES QUE SOIENT les cases sauvegardées : la caméra ne peut donc jamais s'ouvrir à la
    réouverture du .toe avant un nouveau geste de la personne (spec §4.4).
  - Session passe à True seulement quand les deux cases sont cochées pendant la séance
    (Parameter Execute DAT « suivi_cases »).
  - Mode 2 avec la caméra : consentement de la séance ET âge déclaré ≥ 18 (AutoriseMode2). Avec la
    source TEST (portraits publics), R2 ne l'exige pas ; le champ sert alors d'âge de test (FRAN).
  - Retire() : décoche tout, efface l'âge déclaré, coupe la caméra et efface tout de suite les
    repères en mémoire.
  - Pendant l'enregistrement du .toe, AvantSauvegarde() met les cases et l'âge à 0 dans le fichier
    (sans couper la séance) ; ApresSauvegarde() les rétablit. À l'ouverture, AppExt.Demarrage()
    les remet à 0.
Aucune trace n'est écrite : ni nom, ni date, ni âge sur le disque (la trace locale vit en mémoire).

API pour les autres modules (mode 2, rajeunissement FRAN) :
  AgeDeclare() → int (0 = non déclaré) ; AutoriseMode2(camera) → (bool, raison) ;
  RegleMode2(camera, session, age) → (bool, raison), fonction pure (tests) ; AGE_MIN_MODE2 = 18.
  DÉCISION EN ATTENTE (spec §10.A, question 4, relevée par la revue J8) : la retouche R2 est-elle permise de
  18 à 20 ans, sachant que FRAN est refusé sous 21 ans ? Le code répond « oui » par défaut (18) ; si
  l'utilisateur répond « non », mettre AGE_MIN_MODE2 = 21 (seule constante à changer ; le test
  consentement.age_declare lit la règle avec 17 et 18 et sera à ajuster).
  Rappel spec §4.13 pour FRAN (à faire par son module) : refus si âge déclaré < 21, cible ≥ 20 ans,
  jamais plus de −10 ans.
"""
import datetime

import TDFunctions as TDF

AGE_MIN_MODE2 = 18


class ConsentExt:

	AGE_MIN_MODE2 = AGE_MIN_MODE2

	def __init__(self, ownerComp):
		self.ownerComp = ownerComp
		TDF.createProperty(self, 'Session', value=False, dependable=True, readOnly=False)
		self.Trace = None          # trace locale sans nom, en mémoire seulement (spec §4.3)
		self._sauve = None

	def CasesCochees(self):
		p = self.ownerComp.par
		return bool(p.Accepte.eval()) and bool(p.Majeur.eval())

	def AgeDeclare(self):
		"""Âge déclaré par la personne (entier) ; 0 = non déclaré. Seule source d'âge (spec §4.3)."""
		return int(self.ownerComp.par.Age.eval())

	@staticmethod
	def RegleMode2(camera, session, age):
		"""Règle du mode 2 (fonction pure) : avec la caméra, consentement de la séance ET âge déclaré
		≥ 18 ; avec la source TEST (portraits publics), rien n'est exigé. Renvoie (autorisé, raison)
		avec raison '' , 'consentement' ou 'âge'."""
		if not camera:
			return True, ''
		if not session:
			return False, 'consentement'
		if int(age) < AGE_MIN_MODE2:
			return False, 'âge'
		return True, ''

	def AutoriseMode2(self, camera):
		"""(autorisé, raison) du mode 2 pour la séance en cours ; camera = vrai si la source est la caméra."""
		return self.RegleMode2(bool(camera), bool(self.Session), self.AgeDeclare())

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
		p.Age = 0
		self._sauve = None
		app = self.ownerComp.parent()
		app.op('capture').par.Active = False
		app.op('reperes_direct').Purge()
		# J8 : rajeunissement avancé FRAN effacé, worker FRAN arrêté, acquittement à refaire.
		app.op('mode2_embellir').ext.Mode2Ext.RetraitConsentement()

	def AvantSauvegarde(self):
		p = self.ownerComp.par
		self._sauve = (bool(p.Accepte.eval()), bool(p.Majeur.eval()), int(p.Age.eval()))
		p.Accepte = False
		p.Majeur = False
		p.Age = 0

	def ApresSauvegarde(self):
		if not isinstance(self._sauve, tuple):
			return
		accepte, majeur, age = self._sauve
		p = self.ownerComp.par
		p.Accepte = accepte
		p.Majeur = majeur
		p.Age = age
		self._sauve = None
