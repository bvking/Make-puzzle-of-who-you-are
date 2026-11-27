# Études de novembre 2026 : morphing V20, Mode 1 et Mode 2

Ce dossier rassemble les études des 26 et 27 novembre 2026 sur l'appli de taquin qui fait se transformer un visage en un autre. Point de départ : la **V20**, c'est-à-dire la branche `feat/adaptive-chin-transition-20261014` au commit `6dc9278`.

Il ne modifie pas l'application. Il contient huit rapports, du code d'étude sans poids ni images ([`outils/`](outils/README.md)), et il est publié en même temps que six branches de prototypes ([section 4](#branches)).

Public visé : le propriétaire du dépôt, puis tout développeur ou toute IA qui reprendra le travail.

## L'essentiel

- **Deux demandes successives.**
  - Le 26 novembre : comprendre pourquoi le morphing A → B de la V20 ne donne pas l'impression que « A devient B naturellement », puis proposer et prototyper des corrections.
  - Le 27 novembre, le propriétaire a décidé deux nouveaux modes. **Mode 1** : A, le visage capté par la caméra, se transforme progressivement en **B, le « visage opposé » de A**. **Mode 2** : **A → A′ → A″**, où A′ est un peu plus beau, plus jeune et plus heureux, et A″ est dérivé de A′. Le calcul peut se faire sur un ordinateur, sur un iPhone ou sur un serveur gratuit.
- **Morphing V20** ([01](01-diagnostic-morphing.md), [02](02-prototypes-et-verifications.md), [03](03-etat-de-l-art.md)). La géométrie est saine. Quinze causes expliquent le rendu peu naturel : double tête grise, visage voilé à mi-chemin, dents et lunettes étirées comme de la peau, déchirures sur les joues tournées, garde qui refuse à tort une paire. Six prototypes y répondent, chacun dans sa branche. **Quatre ont été vérifiés indépendamment** (fondu, bouche-yeux, visibilite-pose, accessoires). **etape0 et silhouette ne l'ont pas été**, faute de quota d'usage. Aucun prototype n'a tourné sur Safari ni sur iPhone.
- **Mode 1** ([04](04-mode1-changement-de-visage.md), [06](06-visage-oppose.md)). Avec la photo d'une autre personne B, aucune approche testée ne réussit la transformation complète (identité, expression et cheveux) avec des images réalistes du début à la fin. Pour le « visage opposé », une seule définition est à la fois réaliste, progressive et sans danger sur les trois portraits testés : **l'expression contraire** (le rire devient un visage calme, les yeux fermés s'ouvrent). Elle ne change ni l'identité ni les cheveux. Selon le vérificateur, les changements d'identité essayés ont fait dériver l'origine perçue ou le genre perçu sur au moins un portrait, ou n'ont pas produit une autre personne : ces approches sont exclues, ou réservées à la recherche.
- **Mode 2** ([05](05-mode2-embellissement.md)). Par défaut, une **retouche classique « R2 sûr »**, calculée sur l'appareil. La recette R2 garde l'identité (cosinus de 0,97 à 0,99 à A′, mesuré en Python) ; sa variante « sûre », sans agrandissement des yeux ni amincissement de la mâchoire, reste à écrire, puis à porter en shaders. En option, un vrai rajeunissement par **FRAN en mode différentiel**, calculé sur un ordinateur, après un avis juridique (brevet américain). « Plus heureux » n'est visible sur aucun des trois sujets.
- **Où calculer** ([07](07-faisabilite-licences-droit.md)). L'iPhone ne peut porter que les briques légères : repères MediaPipe, morphing, retouche classique, lecture d'images clés. Dans le moteur de Safari, mesuré sur un Mac, les modèles génératifs testés occupent de 2,6 à 6,0 Go selon le modèle (hyperswap 3,2 à 4,3 Go, FRAN 5,4 à 6,0 Go), alors que la limite relevée sur iPhone est d'environ 2 Go par onglet, et le générateur d'expressions ne s'y exécute pas du tout. **Aucun vrai iPhone n'a été testé.**
- **Droit** ([07](07-faisabilite-licences-droit.md)). Il faut un marquage lisible par machine et une mention visible « Image modifiée par IA » dès le lancement (AI Act, art. 50 : aucun délai pour une fonction nouvelle), le consentement de la personne filmée, des adultes seulement, sur âge déclaré, et aucun estimateur d'âge ni d'origine. Le changement de visage avec les modèles testés n'est pas publiable : leurs licences sont non commerciales ou absentes.
- **La suite est classée dans la [feuille de route (08)](08-feuille-de-route.md)** : d'abord vérifier etape0 et silhouette et faire un essai sur un vrai iPhone, puis fusionner les prototypes dans un ordre donné, avec des réglages précis. Les décisions qui reviennent au propriétaire y sont listées ([section E](08-feuille-de-route.md#e)).
- **Rien de personnel ni de lourd n'est publié** : aucune image générée, aucun rendu, aucun poids de modèle ([section 6](#local)).

## 1. Ce qui a été demandé, fait et décidé

| Date | Étape | Ce qui en est sorti | Rapport |
| --- | --- | --- | --- |
| 26/11 | Diagnostic du morphing V20 sur cinq portraits publics : 421 rendus déterministes dans Chrome sans écran, six analyses | 15 causes racines chiffrées (C1 à C15), impasses à ne pas retenter | [01](01-diagnostic-morphing.md) |
| 26/11 | État de l'art : 28 techniques publiées, confrontées aux causes | 12 « à faire », 11 « à évaluer », 5 « à écarter » | [03](03-etat-de-l-art.md) |
| 26/11 | Six prototypes construits sur la V20, chacun avec ses tests | six branches, de 189 à 211 tests | [02](02-prototypes-et-verifications.md) |
| 27/11 | Vérification indépendante de quatre prototypes ; la limite d'usage a empêché celle d'etape0 et de silhouette | verdicts, défauts nouveaux, réglages conseillés, ordre de fusion | [02](02-prototypes-et-verifications.md) |
| 27/11 | **Décisions du propriétaire** (encadré ci-dessous) | nouvelles études génératives | [04](04-mode1-changement-de-visage.md) à [07](07-faisabilite-licences-droit.md) |
| 27/11 | Études génératives : chaîne locale de changement de visage, qualité avec un vrai B, hybrides morphing + changement de visage, embellissement, « visage opposé », vitesse dans le navigateur, licences et droit ; quatre vérifications indépendantes | verdicts corrigés, recommandations | [04](04-mode1-changement-de-visage.md), [05](05-mode2-embellissement.md), [06](06-visage-oppose.md), [07](07-faisabilite-licences-droit.md) |
| 27/11 | Publication : rédaction des rapports, nettoyage du code, ce dossier | ce fichier, la feuille de route, le dossier `outils/` | [08](08-feuille-de-route.md), [`outils/`](outils/README.md) |

> **Décisions du propriétaire, 27 novembre 2026**
> - **Mode 1** : transformation progressive de A, le visage capté par la caméra, en B, le « visage opposé » de A. Le propriétaire affinera la définition plus tard ; le rapport [06](06-visage-oppose.md) propose une définition en couches.
> - **Mode 2** : A → A′, puis A′ → A″. A′ est un peu plus beau, plus jeune et plus heureux ; A″ est dérivé de A′.
> - **Calcul** : sur un ordinateur, sur un iPhone ou sur un serveur gratuit.

**Méthode commune.** Chaque étude a d'abord été menée par un agent : le « constructeur » d'un prototype, ou un rôle d'étude (outils, veille, qualite, embellir…). Un second agent, distinct, l'a ensuite reprise : le « vérificateur ». Il a refait ses propres mesures, regardé des cas que le premier n'avait pas montrés, et classé chaque affirmation : confirmée, partielle, infirmée ou non vérifiée. Les rapports donnent la version du vérificateur quand elle diffère, et le signalent. N'ont pas eu de vérificateur indépendant : etape0, silhouette, l'état de l'art (03) et les temps CPU et CoreML du rôle outils. Le diagnostic (01) a été recontrôlé en partie par sa propre synthèse.

Toutes les mesures viennent d'un Mac Apple M3 Pro : Chrome 158 sans écran, moteur WebKit de Safari 26.6, Node 24.15, Python 3.12. Aucune n'a été faite sur un iPhone, et aucun humain n'a encore jugé les animations.

## 2. Les documents

| N° | Document | En une ligne | Vérification |
| --- | --- | --- | --- |
| 01 | [Diagnostic du morphing A → B (V20)](01-diagnostic-morphing.md) | pourquoi le morphing ne paraît pas naturel : 15 causes chiffrées et rattachées au code, impasses, capacités inexploitées, plan d'amélioration | 10 causes sur 15 recontrôlées par la synthèse du diagnostic ; C9, C10, C12, C13 et C14 reposent sur les analyses d'origine |
| 02 | [Prototypes de morphing et vérifications](02-prototypes-et-verifications.md) | les six prototypes et leurs branches : gains, défauts, constantes, procédure de test locale, ordre de fusion, conflits entre branches | 4 prototypes sur 6 vérifiés indépendamment ; **etape0 et silhouette non vérifiés indépendamment** |
| 03 | [État de l'art du morphing A → B](03-etat-de-l-art.md) | 28 techniques publiées, classées pour le morphing entre deux photos, et 19 pièges à éviter | non vérifié indépendamment ; références relevées le 26/11, licences à revérifier avant usage |
| 04 | [Mode 1 : changer le visage de A en B](04-mode1-changement-de-visage.md) | « face swap » vers un vrai B : chaîne locale, qualité, bascule d'identité, hybrides ; ce que change la définition « visage opposé » | vérifié et corrigé par verif-qualite ; temps CPU et CoreML non revérifiés |
| 05 | [Mode 2 : embellir A → A′ → A″](05-mode2-embellissement.md) | quatre recettes testées, garde-fous, recommandation corrigée : R2 sûr par défaut, FRAN différentiel en option | vérifié et corrigé par verif-embellir ; R2 en shaders et sur iPhone non mesuré |
| 06 | [Le « visage opposé » de A](06-visage-oppose.md) | fondements scientifiques, cinq définitions, huit variantes essayées, définition recommandée en couches | vérifié et corrigé par critique-oppose |
| 07 | [Faisabilité, licences et droit](07-faisabilite-licences-droit.md) | où peut tourner chaque brique (Chrome, moteur de Safari, iPhone, serveurs gratuits), licence de chaque modèle, AI Act, Code pénal, RGPD ; annexe : obtenir les modèles | vérifié et corrigé par verif-faisabilite ; **n'est pas un avis juridique** |
| 08 | [Feuille de route](08-feuille-de-route.md) | actions classées : morphing existant, Mode 2, Mode 1, plate-forme, décisions du propriétaire | synthèse de la rédaction ; aucune mesure nouvelle |
| 09 | [Prompt TouchDesigner](09-prompt-touchdesigner.md) | cahier des charges complet, à donner à une IA qui redéveloppe toute l'application dans TouchDesigner sur MacBook Pro M3 : fonctions, architecture, modèles, cadre légal, tests, jalons J0 à J9 | relu par un vérificateur ; 14 points « à vérifier » dans une instance TouchDesigner restent ouverts |

**Par où commencer.**
- **Propriétaire du dépôt** : ce fichier, puis l'essentiel de [08](08-feuille-de-route.md) et ses [décisions](08-feuille-de-route.md#e), puis l'essentiel de [05](05-mode2-embellissement.md) et de [06](06-visage-oppose.md).
- **Qui reprend le morphing** : [02, « Tester une branche en local »](02-prototypes-et-verifications.md#tester), puis [08, section A](08-feuille-de-route.md#a), puis [01](01-diagnostic-morphing.md) pour les causes.
- **Qui reprend les modes génératifs** : [07](07-faisabilite-licences-droit.md) d'abord, pour les contraintes, puis [05](05-mode2-embellissement.md) et [06](06-visage-oppose.md), puis [`outils/generatif/`](outils/generatif/README.md).

## 3. Le code publié

| Dossier | Contenu | Prérequis | Vérifié à la publication |
| --- | --- | --- | --- |
| [`outils/banc-rendu/`](outils/banc-rendu/README.md) | banc qui rend le vrai moteur de morphing dans Chrome sans écran, sur les portraits publics, et compare deux versions pixel par pixel | Node.js 22 ou plus, Chrome, Python 3 (numpy, OpenCV, Pillow), accès au CDN de MediaPipe | relancé sur la V20 : 9 rendus, dont 3 identiques au pixel près à ceux du diagnostic du 26/11 |
| [`outils/generatif/`](outils/generatif/README.md) | code des études génératives : changement de visage (`lib/`), embellissement (`embellir/`), « visage opposé » (`oppose/`), bancs de vitesse navigateur et CoreML | Python 3.12, modèles à télécharger à part (environ 2,7 Go, voir [MODELES.md](outils/generatif/MODELES.md)), Node.js 22 ou plus et Chrome pour le banc navigateur | 10 tests sur 10 ; images de l'étude reproduites au pixel près (R3s, expression contraire, anti-visage contraint) ; 28 tenseurs du banc navigateur identiques |

- Aucun poids, aucune image, aucune bibliothèque tierce. Tout ce que les outils téléchargent ou produisent va dans `work/`, à la racine du dépôt.
- `work/` est ignoré par le `.gitignore` racine de la V20 et des branches qui en partent. **`main` n'a pas ce fichier** (constat de la rédaction, 27/11) : sur une copie de `main`, ajouter la ligne `/work/` avant de lancer les outils.
- Le banc de rendu appelle le moteur de la V20. Lancé sur une copie qui ne l'a pas, il s'arrête avec un message ; passer alors `--root` vers un worktree de la V20 ou d'une branche de prototype.
- Les scripts d'étude génératifs, qui désignent les portraits par leur nom, refusent p01 et p02 (essayé le 27/11 avec `run_r3s.py`, `run_batch.py`, `expression_contraire.py` et `anti_visage_contraint.py`). L'outil générique `lib/faceswap.py` accepte en revanche n'importe quel fichier image : la règle reste alors à la charge de l'utilisateur.
- Quelques fonctions du code génératif reprennent des formules et des coefficients de FaceFusion, dont la licence actuelle n'a pas de texte publié. Elles sont listées dans [`outils/generatif/README.md`](outils/generatif/README.md) et sont à faire vérifier avant toute réutilisation hors de l'étude.
- Pour le « visage opposé », seules les définitions classées 1 à 3 par le vérificateur sont publiées. La troisième, l'anti-visage contraint, ne s'exécute qu'avec l'option `--recherche`. Les définitions exclues et la sortie « origine » de FairFace ne sont pas publiées.
- Tout n'a été essayé que sous macOS.

<a id="branches"></a>
## 4. Les branches publiées

Six branches de prototypes, plus la branche de documentation qui contient ce dossier. Les tests des têtes de branche ont été relancés le 27/11 : 0 échec partout.

| Branche | Prototype et causes traitées | Tête · commits · tests | Changement par rapport à la V20 | Vérifié | Réglage conseillé (non appliqué dans la branche) |
| --- | --- | --- | --- | --- | --- |
| `feat/morph-etape0-20261127` | [etape0](02-prototypes-et-verifications.md#etape0) : bug de la cavité buccale 3D (C8), garde fondée sur la vraie géométrie (C6), animation de 0 à 100 % (C11), mipmaps et précision `highp` (C14), régularisation MLS désactivée (C15) | `fa5ef9b` · 6 · 211 | 15 fichiers, +743 / −73 lignes | **non** | tel que livré, après vérification |
| `feat/morph-sdf-silhouette-20261127` | [silhouette](02-prototypes-et-verifications.md#silhouette) : tête interpolée par distances signées, alpha du détourage conservé (C1) ; Morphing complet 2D seulement | `cc10710` · 1 · 189 | 5 fichiers, +491 / −35 | **non** | tel que livré (hybride 3D déjà éteint), après vérification |
| `feat/morph-perceptual-blend-20261127` | [fondu](02-prototypes-et-verifications.md#fondu) : mélange en OKLab (C7), deux bandes de détails (C2) ; trois moteurs | `0af7bd4` · 1 · 205 | 13 fichiers, +622 / −89 | oui | d'abord OKLab seul ; les bandes plus tard, en WebGL seulement |
| `feat/morph-mouth-eye-layers-20261127` | [bouche-yeux](02-prototypes-et-verifications.md#bouche-yeux) : intérieur de bouche révélé, dents rigides, paupières (C3, C4) | `102a562` · 1 · 190 | 5 fichiers, +592 / −11 | oui | variante (a) seule : `FIX_MOUTH_APERTURE` |
| `feat/morph-visibility-pose-20261127` | [visibilite-pose](02-prototypes-et-verifications.md#visibilite-pose) : profondeur et visibilité par source en 2D, trajet de pose (C5, C10) | `00d504b` · 1 · 192 | 11 fichiers, +716 / −41 | oui | partie 2D seulement ; pondération 3D, symétrie et `derivePose` éteints |
| `feat/morph-accessory-layers-20261127` | [accessoires](02-prototypes-et-verifications.md#accessoires) : lunettes et piercings en calque rigide, frange (C4) ; Morphing complet en WebGL seulement | `ac518f0` · 1 · 190 | 3 fichiers, +595 / −4 | oui | lunettes oui, frange non (`FIX_FRINGE_LAYER = false`) |
| branche de documentation | ce dossier `etudes-2026-11/` : rapports 01 à 08 et `outils/` | — | n'ajoute que ce dossier | — | — |

À savoir avant de s'en servir :
- **Toutes partent de la V20** (`6dc9278`, 182 tests). Aucune n'est fusionnée dans `main`.
- **Elles portent l'état livré par chaque constructeur** : tous les correctifs y sont allumés, sauf l'hybride 3D de silhouette. Les réglages conseillés par les vérificateurs n'y sont pas appliqués. Chaque section de [02](02-prototypes-et-verifications.md) dit quoi éteindre, et la [section A de 08](08-feuille-de-route.md#a) donne l'ordre de fusion avec les drapeaux.
- **Elles se chevauchent.** Sur les 15 paires de branches, 3 seulement fusionnent sans conflit textuel : etape0 + accessoires, fondu + bouche-yeux, accessoires + bouche-yeux (219, 213 et 198 tests réussis après fusion) ([détail](02-prototypes-et-verifications.md#conflits)).
- **Aucune n'est mise en ligne.** GitHub Pages ne publie que `main`. Les tests automatiques se lancent sur une pull request, mais pas sur un simple envoi de ces branches, absentes de la liste du workflow. Constat de la rédaction, par lecture des fichiers `.github/workflows/pages.yml` et `test.yml`, qu'aucune branche ne modifie.
- Les diffs des branches n'ajoutent ni accès réseau, ni stockage, ni chemin local, ni fichier binaire (contrôle de la rédaction, [02](02-prototypes-et-verifications.md)).

<a id="tester"></a>
## 5. Tester en local

### L'appli et ses branches

```sh
# à la racine d'un clone du dépôt
git fetch origin
git switch feat/morph-etape0-20261127      # ou une autre branche
python3 -m http.server 8000
```

Ouvrir ensuite <http://localhost:8000/Taquin%20deux%20visages%20interpol%C3%A9s/v15-multiview.html>.

- Il faut servir la **racine** du dépôt, et avoir une connexion Internet : la page charge MediaPipe depuis un CDN.
- Ajouter `?demo=1` à l'adresse charge la paire de démonstration du dépôt, sans caméra.
- Pour comparer avec la V20, créer un worktree git par version et servir chacun sur son port.
- Pour garder les mêmes visages d'une version à l'autre : « Exporter les deux scans (.zip) » dans une version, puis « Réutiliser deux scans depuis un ZIP privé » dans l'autre. **L'archive contient des visages : ne jamais l'ajouter au dépôt.** Elle n'a pas de blendshapes, et la pose y est relue telle quelle.
- Pour éteindre un correctif : passer sa constante (le plus souvent `FIX_…`) à `false` en tête du fichier, puis recharger sans cache. Quelques constantes d'etape0 ont un autre nom ou une valeur numérique (`DEFAULT_MLS_STRENGTH`, `MIPMAP_LOD_BIAS`). La liste des constantes est dans [02](02-prototypes-et-verifications.md).
- Tests : `npm test`. Node 22 dans l'intégration continue, Node 24.15 pendant les études. 182 tests sur la V20, de 189 à 211 sur les branches.
- **iPhone** : la page s'ouvre à l'adresse `http://<IP de l'ordinateur>:8000`, mais la caméra et WebGPU exigent un contexte sécurisé (HTTPS, ou `localhost` sur l'appareil lui-même). Ils seront très probablement refusés ; l'import d'un ZIP ou de photos reste possible. C'est déduit de la règle des navigateurs, pas essayé sur appareil.

Le pas-à-pas complet, worktrees compris, est dans [02, « Tester une branche en local »](02-prototypes-et-verifications.md#tester).

### Mesurer

- **Morphing** : `node etudes-2026-11/outils/banc-rendu/render.mjs` fait la passe complète (sur la V20 : 421 images en 12,6 s pour l'ensemble de la passe, dont environ 8 s de rendu proprement dit selon le constructeur d'etape0). `compare.py` compare deux passes pixel par pixel. Mode d'emploi : [banc de rendu](outils/banc-rendu/README.md).
- **Génératif** : environnement Python 3.12, puis `telecharger_modeles.sh --licences-lues tout` **après lecture de [MODELES.md](outils/generatif/MODELES.md)** (environ 2,7 Go), puis préparation des portraits p03 à p05 par le banc de rendu. Mode d'emploi : [outils génératifs](outils/generatif/README.md).
- **Essai sur un vrai iPhone** : page manuelle du banc navigateur (`index.html?manual=1`, dans [`outils/generatif/navigateur/page/`](outils/generatif/navigateur/page/)), servie en HTTPS par un serveur joignable depuis le réseau local, à mettre en place : le pilote fourni n'écoute que sur `127.0.0.1`. C'est le premier essai recommandé ([07](07-faisabilite-licences-droit.md), section 1.7 ; [08, D.1](08-feuille-de-route.md#d-1)).

<a id="local"></a>
## 6. Ce qui est resté local, et pourquoi

| Non publié | Pourquoi | Comment le retrouver ou le refaire |
| --- | --- | --- |
| Images générées : visages échangés, A′, A″ et A‴, expressions contraires, anti-visages, planches et recadrages | ce sont des visages de personnes réelles modifiés par IA : droit à l'image, marquage et mention obligatoires (AI Act art. 50, Code pénal art. 226-8), risque de réutilisation hors contexte | les régénérer en local avec [`outils/generatif/`](outils/generatif/README.md), sur p03, p04 et p05 seulement ; elles restent dans `work/` |
| Rendus, planches et recadrages du morphing (diagnostic, prototypes, vérifications) | images dérivées de visages ; volume | [`outils/banc-rendu/`](outils/banc-rendu/README.md) les refait. Le banc est déterministe sur un même Chrome et un même GPU : 177 fichiers sur 177 identiques lors d'une relance |
| Poids des modèles (environ 2,7 Go) et fichiers qui en dérivent | la plupart sont réservés à la recherche non commerciale, n'ont aucun texte de licence ou sont visés par un brevet : les publier reviendrait à les redistribuer. Git refuse de toute façon les fichiers de plus de 100 Mio | `telecharger_modeles.sh`, qui contrôle chaque empreinte SHA-256 ; sources officielles et licences dans [MODELES.md](outils/generatif/MODELES.md) et dans l'annexe A de [07](07-faisabilite-licences-droit.md) |
| Bibliothèques tierces : paquet onnxruntime-web 1.31.1, un fichier source de FaceFusion | code de tiers, versions à épingler | téléchargés par le même script, empreintes contrôlées. Le fichier de FaceFusion est pris sur une branche qui évolue : un écart d'empreinte n'y donne qu'un avertissement |
| Rapports internes des rôles et des vérificateurs (JSON), registre de travail des modèles, scripts de mesure des vérificateurs et des rôles qualite et hybride | ils renvoient à des images intermédiaires et à l'organisation de la machine d'étude | leurs conclusions et leurs chiffres sont repris dans 01 à 07, avec leur statut |
| Archives ZIP de scans et jeux de photos privés | données faciales personnelles | jamais dans le dépôt ; les jeux privés n'ont pas été consultés pendant les études |

**Portraits utilisés.** Les cinq portraits du banc de morphing (p01 à p05) viennent de Wikimedia Commons. Ils sont déjà dans la branche V20, sous `Taquin deux visages interpolés/qa/internet-five/`, avec leurs crédits dans `ATTRIBUTION.md`. **p01 et p02 sont des portraits officiels de personnalités politiques** : ils n'ont servi qu'au banc de morphing et **ont été exclus de tous les essais génératifs**. Les études génératives n'ont utilisé que p03, p04 et p05.

## 7. Règles de confidentialité et de droit

À respecter par quiconque reprend ce travail, même en local. Le détail et les références sont dans [07](07-faisabilite-licences-droit.md), section 4.

1. **Aucun visage dans le dépôt** : ni archive ZIP de scans, ni photo privée, ni image générée, ni rendu. Tout reste dans `work/`.
2. **Consentement explicite** de chaque personne photographiée, adulte. Jamais de mineur, jamais de personnalité publique ni de galerie de célébrités. p01 et p02 restent exclus de tout essai génératif.
3. **Aucune inférence d'origine** à partir d'un visage (AI Act, art. 5(1)(g), en vigueur depuis le 2/2/2025), et **aucun âge estimé automatiquement** pour décider d'une transformation : utiliser un âge déclaré.
4. **Chaque image générée porte une mention visible « Image modifiée par IA »** dès la première exposition, et un **marquage lisible par machine** dans tout export (AI Act, art. 50(2), 50(4) et 50(5) ; Code pénal, art. 226-8). L'Omnibus numérique (règlement 2026/1744) n'accorde de délai qu'aux systèmes mis sur le marché avant le 2/8/2026 : pas à une fonction nouvelle.
5. **Portraits seulement**, avec un filtre de nudité. À partir du 2/12/2026, générer sans consentement des images intimes réalistes d'une personne identifiable devient une pratique interdite (AI Act, art. 5(1)(ba)) ; le Code pénal (art. 226-8-1) punit déjà la diffusion d'un tel contenu, mention ou non.
6. **Calcul local par défaut**, sans conserver de gabarit d'identité, qui est une donnée biométrique (RGPD, art. 4(14) et 9). Un serveur seulement avec un consentement explicite, et alors le RGPD complet : analyse d'impact probable, contrat avec l'hébergeur, hébergement dans l'UE, purge immédiate.
7. **Aucun poids non commercial hébergé publiquement**, et pas de FRAN public avant un avis juridique. Télécharger un modèle ne donne aucun droit d'usage.
8. **Rien de tout cela n'est un avis juridique.** Les points à faire valider par un juriste sont signalés dans [07](07-faisabilite-licences-droit.md) : régime « œuvre créative » de l'art. 50(4), exception « édition standard » de l'art. 50(2), qualité de fournisseur ou de déployeur, brevet de FRAN.

## 8. Ce qui a été vérifié, et ce qui ne l'a pas été

| Sujet | Vérifié | Non vérifié |
| --- | --- | --- |
| Diagnostic V20 | 10 causes sur 15 recontrôlées dans le code et sur des recadrages ; déterminisme du banc sur un même Chrome et un même GPU | C9, C10, C12, C13 et C14 ; jugement humain ; Safari et iPhone |
| Prototypes | fondu, bouche-yeux, visibilite-pose et accessoires, mesurés à nouveau par un vérificateur ; tests des sept versions relancés par la rédaction ; fusions deux à deux essayées | **etape0 et silhouette** (chiffres du seul constructeur) ; aucun prototype sur Safari ni sur iPhone |
| État de l'art | — | les 111 références, relevées le 26/11, n'ont pas été rouvertes ; licences à revérifier |
| Mode 1 avec un vrai B | 72 scores d'identité recalculés, second reconnaisseur d'une autre famille, bascule d'identité mesurée dans 6 sens | temps CPU et CoreML du rôle outils ; chaîne hybride proposée par le rôle qualite |
| Mode 2 | reproduction au pixel près ; identité, âge, peau ; progression par images clés | R2 en shaders et sur iPhone ; peau foncée ; jugement de plusieurs observateurs |
| Visage opposé | images reproduites au pixel près ; citations scientifiques ; pièges de mesure | perception par d'autres observateurs ; tout éditeur de cheveux |
| Faisabilité, licences, droit | temps et mémoire dans Chrome et dans le moteur de Safari, sur le même Mac ; limites publiées de l'iPhone ; licences ouvertes à la source ; AI Act, Omnibus, Code pénal et RGPD lus à la source | aucun vrai iPhone ; vitesse et coût d'un serveur ; plusieurs politiques d'usage et textes secondaires (liste dans [07](07-faisabilite-licences-droit.md), section 5) |
| Code publié | compilation de chaque fichier ; 10 tests ; images de l'étude reproduites au pixel près | téléchargement complet des modèles ; Linux ; `run_batch.py` et `run_eval.py` seulement compilés |

**Affirmations de départ infirmées par un vérificateur, ou jugées seulement « partielles »** (exemples ; la liste complète est dans chaque rapport) :

| Affirmation de départ | Ce que le vérificateur a trouvé | Rapport |
| --- | --- | --- |
| fondu : les deux photos sont « ré-éclairées vers une bande basse commune » | l'éclairage change de rythme mais n'est pas harmonisé ; la cause C9 reste ouverte | [02](02-prototypes-et-verifications.md#fondu) |
| bouche-yeux, visibilite-pose, accessoires : « aucun halo, aucune couture » | défauts nouveaux sur des paires non montrées : dents déchirées, taches orange en 3D tournée, couture sur le front | [02](02-prototypes-et-verifications.md) |
| Mode 1 : le reconnaisseur glintr100 est un juge indépendant | jugée « partielle » : le code n'est pas circulaire, mais glintr100 est de la même famille que l'encodeur des swappers ; ses scores sont optimistes, et un second reconnaisseur voit encore A dans 13 changements de visage sur 72 | [04](04-mode1-changement-de-visage.md) |
| Mode 1 : le génératif donne une tête nette et cohérente à chaque position | échec net quand B porte des lunettes et que A a les yeux ouverts | [04](04-mode1-changement-de-visage.md) |
| Mode 2 : un seuil d'identité de 0,50 est prudent | 0,50 équivaut à un morphing de 41 à 48 % vers un inconnu | [05](05-mode2-embellissement.md) |
| Mode 2 : le plancher adulte de 20 ans empêche de rajeunir un visage jeune | FRAN a été appliqué dès A′ (de 24,4 à 20 ans estimés) à un visage que FairFace place à 77 % dans la tranche 10–19 ans | [05](05-mode2-embellissement.md) |
| Visage opposé : l'anti-visage contraint est perçu comme une autre personne | il reste reconnaissable (cosinus de 0,73 à 0,75 entre l'image du milieu et l'arrivée) | [06](06-visage-oppose.md) |
| Navigateur : LivePortrait fonctionne « dans le navigateur » | dans Chrome seulement ; il échoue dans le moteur de Safari | [07](07-faisabilite-licences-droit.md) |
| Navigateur : hyperswap prendrait environ 190 ms par image sur un iPhone récent | environ 400 ms (300 à 800 ms), à supposer que la mémoire tienne, ce qui n'est pas le cas | [07](07-faisabilite-licences-droit.md) |
| Licences : FairFace est sous CC BY 4.0 | ses poids sont non commerciaux ; la mention CC BY 4.0 vise les données | [07](07-faisabilite-licences-droit.md) |

## 9. Petit lexique

| Terme | Sens dans ce dossier |
| --- | --- |
| V20 | version de l'appli étudiée : branche `feat/adaptive-chin-transition-20261014`, commit `6dc9278` |
| A, B, t | visage de départ, visage d'arrivée, et position de la transformation (0 = A, 1 ou 100 % = B) |
| Extrémités | les images à 0 et 100 % ; « exactes » veut dire identiques au pixel près au portrait préparé |
| Morphing complet, Surface 3D | les deux moteurs de la V20 : déformation 2D des portraits entiers, cheveux compris ; ou surface 3D du visage seul, en « Photos projetées » ou en « Argile » |
| Constructeur, vérificateur | l'agent qui a construit un prototype ou mené une étude ; l'agent distinct qui l'a reprise et contrôlée |
| Drapeau `FIX_…` | constante `true` ou `false` du code qui allume ou éteint un correctif |
| Images clés | quelques images calculées par un modèle (A′, A″, étapes de l'expression contraire) ; l'appareil fabrique les images intermédiaires par déformation et fondu |
| Changement de visage (« face swap ») | un réseau redessine l'intérieur du visage de A avec l'identité de B ; la tête, les cheveux et l'expression restent ceux de A |
| Cosinus d'identité | ressemblance entre deux visages selon un reconnaisseur facial : près de 1 pour la même photo, vers 0 pour deux inconnus |
| Moteur de Safari (WebKit) | le moteur de Safari, piloté sur un Mac pour les mesures ; ce n'est pas un iPhone |
| WebGPU, WASM | deux façons d'exécuter un réseau dans le navigateur : sur la carte graphique, ou sur le processeur |
| MediaPipe | bibliothèque de Google, déjà dans l'appli : 478 repères du visage et 52 coefficients d'expression (« blendshapes ») |
| LivePortrait, FRAN | modèles génératifs : LivePortrait change l'expression, FRAN change l'âge apparent |
| R2 « sûr » | retouche classique du Mode 2, sans autre modèle que MediaPipe, privée de ses opérations à risque (agrandissement des yeux, amincissement de la mâchoire) |

Lexiques détaillés : [01](01-diagnostic-morphing.md#lexique) pour le morphing, [04, « Repères de lecture »](04-mode1-changement-de-visage.md#repères-de-lecture) pour le génératif.
