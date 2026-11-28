# Make puzzle of who you are — version TouchDesigner

Application de morphing et de retouche de visages reconstruite dans TouchDesigner 2025.33230 (macOS, Apple Silicon),
d'après le cahier des charges [`etudes-2026-11/09-prompt-touchdesigner.md`](../etudes-2026-11/09-prompt-touchdesigner.md).
Le journal de bord détaillé est dans [`morphing_td/docs/PROGRESS.md`](morphing_td/docs/PROGRESS.md), les contrôles de
chaque jalon dans [`morphing_td/docs/qa/`](morphing_td/docs/qa/).

## État au 28 novembre 2026

- **J0, socle.** Projet `/app` avec ses sous-COMP, chacun avec ses paramètres personnalisés et une extension Python.
  Les données sont lues depuis `morphing_td/data/` ; rien n'est stocké dans le `.toe`.
- **J1, préparation.** Cartes par portrait (alpha, distance signée, couleurs prolongées, cheveux, accessoires, bande
  basse OKLab) calculées hors de TouchDesigner par `scripts/prep/preparer_cartes.py`, puis chargées dans
  `/app/donnees/cartes`. Contrôles : [`docs/qa/J1.md`](morphing_td/docs/qa/J1.md).
- **J2, moteur « Morphing complet » 2D.** Maillage MediaPipe porté du moteur web V20, déformation et mélange sur le
  GPU (OKLab par défaut), animation aller-retour avec des pauses sur A et sur B.
- **J3, géométrie.** Pose 3D par Procrustes pondéré sur le modèle canonique de MediaPipe, test de profondeur, garde
  canonique des paires (remplace la règle V20 des replis). Contrôles : [`docs/qa/J3.md`](morphing_td/docs/qa/J3.md).
- **J7, direct.** Repères MediaPipe en direct, calculés par un worker Python local, et **mode 2 en direct** : le
  visage filmé A est remplacé, sur le GPU et sans modèle génératif, par A′ puis A″ (A‴ en option). A′ est une
  retouche légère de A : peau plus homogène, teint égalisé sans éclaircir, regard plus lumineux, légère détente des
  commissures. A″ applique la même retouche un cran plus fort. Une étiquette « Image modifiée par IA » reste
  visible dès que l'image est retouchée. Contrôles : [`docs/qa/J7-direct.md`](morphing_td/docs/qa/J7-direct.md).
- **J8, corrections et rajeunissement avancé.** Âge déclaré (jamais enregistré, 18 ans minimum avec la caméra),
  retouche suspendue s'il y a deux visages, garde du visage qui sort du cadre, signes ′ ″ ‴ dans l'étiquette.
  Option « Rajeunissement avancé (ordinateur) », **désactivée par défaut** : un worker FRAN local calcule une fois,
  sur une image figée, A′ (−5 ans) et A″ (−10 ans), puis le maillage MediaPipe transporte ce rajeunissement sur le
  visage en mouvement. Contrôles : [`docs/qa/J8-corrections.md`](morphing_td/docs/qa/J8-corrections.md) et
  [`docs/qa/J8-fran.md`](morphing_td/docs/qa/J8-fran.md).

## Mesures

Toutes ces mesures ont été prises sur les portraits publics p03, p04 et p05, animés par un mouvement de tête
synthétique, puis revérifiées par un contrôle indépendant. **Aucune n'a été prise sur un vrai visage filmé.**

| Mesure | Résultat |
|---|---|
| Extrémités du morph (0 % et 100 %) | identiques au portrait préparé, octet pour octet |
| Plis sur la joue tournée (p04→p05, à 25 / 50 / 75 %) | 0 / 0 / 0 pixel (contre 322 / 1 168 / 1 687 au J2) |
| Écart entre le GPU et le rendu de référence sur le processeur (J3) | au plus 1 niveau sur 255 |
| Garde canonique | p03↔p04 « bonne » (99) ; p03↔p05 et p04↔p05 « adaptées » (97 et 96), rendues avec un avertissement |
| Mode 2 à la force s = 0 | image de sortie identique à l'entrée, au bit près |
| Même personne après retouche (SFace) | similarité ≥ 0,982 jusqu'à A‴ |
| Teint | aucun éclaircissement (ΔL* entre −0,06 et −0,45) ; chroma conservée (ΔC* ≥ −0,19) |
| Yeux et mâchoire | ni agrandis ni amincis (0,00 px) |
| Grain de la peau (pores) | 96 à 99 % de l'original |
| Repères en direct | 30 résultats par seconde ; 1 à 2 images de retard (17 à 20 ms) ; image et repères toujours calés (580 sur 580) |
| Cadence avec le mode 2 et le worker | 60 images par seconde ; mode 2 : 3,7 ms de GPU par image (médiane) |
| Tests de fumée dans TouchDesigner | 43 sur 43 (`op('/app/tests').Lancer()` dans le Textport) |
| Données de visage dans le `.toe` | aucune |
| FRAN : calcul de A′ + A″ (J8) | 12,5 s ; mémoire au pic 5,4 Go (TouchDesigner et les deux workers) |
| FRAN : transport sur le visage en mouvement | écart moyen 0,003 niveau à l'image figée, 0,18 à 0,38 en mouvement |
| Tests de fumée J8 | 66 sur 66 ; tests du worker hors TouchDesigner tous verts |

## Installer (une fois)

Depuis le dossier `touchdesigner/morphing_td`, avec Python 3.12 (python.org) :

```
python3.12 -m venv worker/.venv
worker/.venv/bin/python -I -m pip install --require-hashes -r worker/requirements.txt
worker/.venv/bin/python -I worker/telecharger_modeles.py
```

La dernière commande télécharge le modèle officiel `face_landmarker.task` de Google dans `models/` et vérifie son
empreinte SHA-256. Les modèles ne sont jamais publiés dans ce dépôt.

Les cartes du J1 (`data/prep/`) sont générées en local et ne sont pas publiées. Les régénérer demande le modèle
`selfie_multiclass_256x256` (URL et empreinte dans `PROGRESS.md`) et les recadrages 768² de l'import web
(commande dans `docs/qa/J1.md`). Sans elles, le morph et le mode 2 fonctionnent (le morph reprend l'anneau de tête
exporté par la V20, pour les 36 rayons du réglage par défaut), mais les tests « cartes » échouent.

### Rajeunissement avancé FRAN (facultatif)

Le modèle `fran.onnx` (FaceFusion models-3.6.0, réimplémentation MIT de FRAN) n'est jamais publié ici : URL et
empreinte SHA-256 dans `worker/modeles.json`, téléchargement par `telecharger_modeles.py`. **Avant de l'activer :**
la méthode est brevetée aux États-Unis (US 12,307,616 B2, Disney et ETH Zurich) et le modèle a été entraîné sur des
visages issus d'outils NVIDIA à usage non commercial. Usage privé et local uniquement ; avis juridique avant tout
autre usage. Refusé si l'âge déclaré est inférieur à 21 ans.

## Ouvrir et tester

1. Ouvrir `MakePuzzle.toe` avec TouchDesigner **2025.33230** (ne pas changer de build). À l'ouverture, la caméra est
   coupée, le consentement n'est pas donné et le worker est arrêté.
2. **Morph.** Dans `/app/morph2d`, le Null `sortie` montre le morph. Paramètres « Lecture », « Mélange T »,
   « Paire » (6 paires orientées entre p03, p04 et p05) et « Vitesse ».
3. **Mode 2, sans caméra.** Dans `/app/worker_ia`, cocher « Worker actif » (prêt en 1 s environ), puis appuyer sur
   F1 : le portrait de test bouge et passe de A à A′, puis A″, puis revient à A. Échap quitte cette vue.
4. **Mode 2, avec la caméra.**
   1. La personne filmée lit `/app/consentement/texte_consentement`, puis coche elle-même dans `/app/consentement` :
      « J'accepte que mon visage soit capté et transformé sur cet ordinateur » et « Je confirme être majeur(e) ».
   2. Dans `/app/capture` : Source = Caméra, puis cocher « Activer la caméra ».
   3. La première fois, macOS demande l'accès à la caméra : cliquer sur « Autoriser ». En cas de refus, ou si l'image
      reste grise : Réglages Système › Confidentialité et sécurité › Caméra › activer TouchDesigner, puis relancer
      TouchDesigner.
   4. Si TouchDesigner signale une résolution trop grande (limite de 1280 px en licence Non-Commercial), choisir
      1280 × 720 dans « Signal Format » de `/app/capture/camera`.
   5. F1 : le visage s'affiche en miroir et passe en boucle de A à A′, puis A″. La ligne d'état doit indiquer
      « visage suivi ».
5. **Réglage à la main.** Dans `/app/mode2_embellir`, décocher « Lecture », puis régler « Force manuelle s » de 0 à
   2. Pour aller jusqu'à 3, choisir Étapes = « A′, A″ puis A‴ ».
6. **Rajeunissement avancé.** Dans `/app/mode2_embellir`, lire l'avertissement, cocher l'acquittement puis
   « Rajeunissement avancé (ordinateur) », déclarer l'âge (21 ans ou plus), regarder la caméra de face et appuyer
   sur « Calculer » (environ 13 s). L'étiquette indique « rajeunissement avancé −5 ans » puis « −10 ans ».
   « Effacer » supprime le calcul ; il est aussi effacé si le visage est perdu, si la source change ou au retrait.
7. **Arrêt.** « Retirer mon consentement » coupe la caméra et efface les repères. Décocher « Activer la caméra » ou
   « Worker actif », ou fermer TouchDesigner, arrête aussi tout. Rien n'est enregistré.

## Données et confidentialité

- `morphing_td/data/` contient uniquement les trois portraits anonymes p03, p04 et p05, déjà publiés par ce dépôt
  (copies identiques de `Taquin deux visages interpolés/qa/internet-five/results/prepared-*.png`), leurs repères, la
  topologie et le modèle canonique de MediaPipe (Apache-2.0, voir `mediapipe-LICENSE.txt`), et leurs crédits
  (`ATTRIBUTION.md`).
- Les portraits p01 et p02, photos officielles de personnalités politiques, ne sont jamais utilisés : les scripts
  les refusent.
- L'image de la caméra n'est jamais enregistrée. Elle ne sort pas de l'ordinateur : le worker n'écoute que sur
  `127.0.0.1`, avec un jeton tiré à chaque lancement, et n'écrit aucun fichier. La caméra ne peut s'allumer qu'avec
  le consentement donné pendant la séance ; les cases sont toujours enregistrées décochées.
- Les captures des rendus restent en local (`morphing_td/docs/captures/`, ignoré par Git) : aucun rendu de visage
  n'est publié sans l'accord du propriétaire.

## Limites connues

- Le mode 2 n'a pas encore été essayé sur un vrai visage : l'ouverture de la caméra, le suivi et la fluidité restent
  à vérifier en conditions réelles.
- « Plus heureux » reste faible bouche fermée : c'est une détente des commissures, pas un sourire. « Plus jeune »
  ne porte que sur la texture et le teint, pas sur les traits.
- Non validé visuellement au sens du §8.3 : un seul observateur, pas de jugement en aveugle, aucune peau foncée
  dans les portraits autorisés.
- Si deux personnes sont dans le cadre, une seule est retouchée. Sur quelques images isolées, un visage qui sort du
  cadre peut recevoir des repères faux.
- J8 : la dernière petite correction et le test de bout en bout `LancerFran()` n'ont pas été relancés dans
  TouchDesigner (instance figée après une mise en veille) ; à faire à la réouverture. Le worker de repères (J7) n'a
  pas encore la poignée de main renforcée du worker FRAN. L'effet de FRAN reste discret (−2,5 à −5 % de l'énergie des
  rides) et la mesure de fluidité pendant un calcul a été faite sur batterie faible.
- La similarité d'identité a aussi été contrôlée avec glintr100 (InsightFace, licence non commerciale), uniquement
  hors du produit et sur les portraits publics.
- À faire : l'apparence du J3 (double exposition de la V20 : monture translucide, dents de A à travers les lèvres
  de B), et le marquage des exports.
