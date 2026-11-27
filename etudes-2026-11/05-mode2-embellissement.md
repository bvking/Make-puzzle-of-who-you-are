# 05 — Mode 2 : embellir A → A′ → A″

Étude du 27 novembre 2026. Rôles d'étude : veille-embellir (état de l'art), embellir (prototype).
Vérification adverse : verif-embellir ; mesures navigateur et licences reprises par verif-faisabilite.

Voir aussi : [04 — Mode 1, changement de visage](04-mode1-changement-de-visage.md) · [06 — Visage opposé](06-visage-oppose.md) · [07 — Faisabilité, licences, droit](07-faisabilite-licences-droit.md)

**Statut des affirmations.** *Vérifié* : refait par le vérificateur avec le même résultat. *Corrigé* : le vérificateur a trouvé autre chose, et c'est sa version qui est donnée. *Non vérifié* : affirmation d'un seul rôle, non refaite.

---

## L'essentiel

- **Le but (décision de l'utilisateur du 27/11/2026)** : A′ est la même personne, un peu plus belle, plus jeune et plus heureuse ; A″ est dérivé de A′, un cran plus loin.
- **Quatre recettes ont été testées** sur les trois portraits anonymes du banc. R1 est générative (FRAN pour l'âge, LivePortrait pour le sourire, GFPGAN), R2 est une retouche classique sans réseau en plus de MediaPipe, R3 combine les deux, et R3s est une version « saturée » de R3, conçue pour rester stable quand on itère.
- **L'identité est conservée** : cosinus (A′, A) de 0,955 à 0,99. Mais le seuil de 0,50 du prototype ne garantit rien de visible : il équivaut à un morph de 41 à 48 % vers un inconnu (*Corrigé*). Budget recommandé : cosinus ≥ 0,95 par image clé.
- **Le vérificateur a reproduit le prototype au pixel près, mais a trouvé cinq défauts :**
  1. Le garde-fou d'âge a échoué : un visage que FairFace place à 77 % dans la tranche 10–19 ans a été rajeuni.
  2. FRAN blanchit et régularise les dents.
  3. La peau « plastique » vient du mode direct de FRAN, même sans rajeunissement ; le mode différentiel la supprime.
  4. R2 agrandit les yeux et amincit la mâchoire, deux opérations à retirer.
  5. « Plus heureux » n'est visible sur aucun des trois sujets.
- **Recommandation corrigée :**
  - par défaut, **R2 « sûr »** sur l'appareil, en un pas (deux au plus) ;
  - pour un vrai rajeunissement, **FRAN en mode différentiel, calculé depuis A**, sur un ordinateur ou un serveur ;
  - **âge déclaré par l'utilisateur**, adultes seulement ;
  - **aucun estimateur automatique d'âge ni d'origine** dans le produit.
- **Progression** : images clés A, A′, A″, puis déformation sur les 478 points MediaPipe et fondu. Elle est régulière (rapport max/médiane de 1,41 à 1,93), sans saut et sans fantôme visible, et la première image est la photo A au bit près (*Vérifié*).
- **Limites** : trois sujets à peau claire ou moyenne, aucune peau foncée testée, jugement d'un seul observateur. R2 n'a encore été ni porté en shaders ni mesuré sur iPhone.

Les images générées (A′, A″, A‴, planches et recadrages) sont **restées dans le dossier de travail local** et ne sont pas publiées. Seuls p03 (rire), p04 (sourcils froncés, lunettes, piercing) et p05 (yeux fermés, tête penchée), portraits anonymes sous licence Creative Commons du banc, ont été utilisés. **p01 et p02 ont été exclus de tous les essais génératifs.**

---

## 1. L'opérateur E et la chaîne A → A′ → A″

### 1.1 Ce que E doit faire

E transforme une photo en « la même personne, un peu mieux » : légèrement plus jeune, plus détendue ou souriante, avec une peau plus homogène.
A′ = E(A) ; A″ va un cran plus loin.

**Comment comprendre « A″ dérivé de A′ ».** Réappliquer E à sa propre sortie, A″ = E(A′), cumule les dérives : réencodage, lissage, âge mal réestimé. La veille recommandait donc d'**enchaîner les paramètres, pas les pixels** : A″ = E(A ; 2 crans), calculé à partir de A. Visuellement, A″ reste « A′ poussé d'un cran ». Le vérificateur a nuancé ce principe (*Corrigé*) :

- il est **vrai pour l'âge, la texture et la couleur** : FRAN ne passe qu'une fois ;
- il est **faux pour l'expression** : un grand sourire LivePortrait appliqué d'un coup (force 0,64 à 0,78) déforme la bouche et coûte 0,010 à 0,032 de cosinus. Un gain qui sature d'un cran à l'autre est plus sûr.

### 1.2 Ce que dit l'état de l'art (veille-embellir, non revérifié sauf mention)

- **Âge.** Les éditeurs « à delta », qui corrigent la photo au lieu de la régénérer, gardent le mieux l'identité.
  - FRAN (Disney Research, 2022) prédit un décalage de couleurs à partir de l'image, de l'âge courant et de l'âge cible.
  - La réimplémentation de ry-lu (code MIT, 32,4 M paramètres, 131 Mo) est le modèle « age modifier » par défaut de FaceFusion. Son entrée est figée à 1024², et il rajeunit moins bien qu'il ne vieillit.
  - Les méthodes par inversion de GAN (SAM, LATS) font dériver l'identité sur les photos réelles.
- **Sourire.** LivePortrait (2024, code et poids MIT) déplace des points-clés implicites. FaceFusion en tire un curseur continu de −1 à 1.
- **« Beauté ».** Aucune direction « attractivité » apprise n'est défendable. Les étiquettes et les GAN de beauté encodent jeunesse, féminisation et éclaircissement de la peau :
  - Beholder-GAN constate « darker skin to brighter » ;
  - le filtre « hot » de FaceApp (2017) éclaircissait la peau ;
  - dans CelebA, l'attribut « Attractive » va de pair avec Young, Heavy_Makeup et Wearing_Lipstick.

  La veille propose donc une beauté classique et explicable : peau homogénéisée, sans amincir ni éclaircir.
- **Éditeurs par diffusion** (FLUX.2 klein 4B, Qwen-Image-Edit-2511, sous Apache-2.0) : ils sont réalistes, mais lourds (4 à 20 G paramètres), non déterministes, et dérivent d'un tour d'édition à l'autre. Ils sont réservés au serveur.
- **Réseaux de restauration utilisés comme filtre beauté** (GFPGAN, CodeFormer) : ils lissent et « standardisent » le visage, ce qui fait baisser le cosinus d'identité de 0,04 à 0,08 par passage.
- **Perception.** Un sourire plisse le contour des yeux et fait paraître plus âgé (Ganel 2015). « Plus heureux » peut donc annuler « plus jeune ».

### 1.3 Opérations interdites (garde-fous de la veille)

- Éclaircir la peau, amincir le visage, agrandir les yeux, affiner le nez, gonfler les lèvres.
- Symétriser à plus de 30 %.
- Utiliser une direction « attractive » apprise ou un prédicteur de note de beauté.

S'y ajoutent d'autres règles :
- effet désactivé par défaut, vocabulaire neutre (« Peau lissée », « Âge −5 ans » plutôt que « plus beau ») ;
- original visible à tout moment ;
- son propre visage, ou celui d'un adulte présent et consentant.

Selon la veille, ces règles suivent les choix de Google pour ses appareils photo (2020) et les lignes directrices européennes sur la protection des mineurs (art. 28 du DSA), qui visent les plateformes mais fixent la norme. Ces lignes directrices n'ont pas été revérifiées.

---

## 2. Les recettes testées

| Recette | Composants | Temps CPU (Mac M3 Pro, machine partagée) | Modèles |
|---|---|---|---|
| **R1 génératif** | FRAN (−5 ans, crop 1024², mode direct), puis LivePortrait (sourire et sourcils, transférés par flot optique sur l'image pleine résolution), puis GFPGAN limité à une bande de détail dans le masque peau | ≈ 20 s par pas (FRAN 10,6 s, LivePortrait 8,0 s, GFPGAN 1,35 s) | FRAN 131 Mo, LivePortrait ≈ 339 Mo, GFPGAN 340 Mo, SCRFD (alignement), MediaPipe |
| **R2 classique** | MediaPipe (478 points et blendshapes). Peau : séparation de fréquences (les pores sont gardés, les montures, mèches et piercings protégés). Teint égalisé, blanc de l'œil éclairci, iris contrasté. Déformation douce : coins de la bouche et pommettes relevés, têtes de sourcils relevées, **yeux +2,5 %, mâchoire −0,8 %** de la largeur du visage | 0,10 s par image en Python ; quelques ms attendues en shaders (*Non vérifié*) | MediaPipe seulement (3,7 Mo, déjà dans l'appli) |
| **R3 combiné** | FRAN et LivePortrait comme R1, puis la peau, le teint et les yeux de R2, sans déformation ni GFPGAN | ≈ 19 s par pas | FRAN, LivePortrait, MediaPipe, SCRFD |
| **R3s combiné saturé** (recommandé par le prototype) | R3 avec trois garde-fous de convergence : gain de sourire géométrique qui sature, retouche de peau à seuillage doux, âge « nominal » transporté (âge de A − 5 ans par pas) au lieu d'une réestimation à chaque pas, plancher adulte de 20 ans | ≈ 19 s par pas ; défaut 2 pas, 3 au plus | idem R3 |

R3s a été ajoutée après avoir vu R3 casser en itérant. Les gains de sourire observés convergent bien : 0,35 → 0,29 → 0,13 (p05) et 0,24 → 0,11 → 0,10 (p04) ; le rire de p03 n'est pas touché (gain 0).

---

## 3. Mesures

### 3.1 Identité (glintr100, même personne que A ?)

| Recette | A′ | A″ | A‴ | A⁗ |
|---|---|---|---|---|
| R1 | 0,959–0,990 | 0,882–0,976 | — | — |
| R2 | 0,972–0,987 | 0,913–0,967 | 0,844–0,942 | 0,765–0,913 |
| R3 | 0,955–0,986 | 0,877–0,975 | 0,794–0,962 | — |
| R3s | 0,961–0,989 | 0,908–0,961 | 0,870–0,939 | — |

Ces valeurs sont *vérifiées* : le vérificateur les a recalculées à l'identique, et un second avis (arcface w600k) donne le même ordre.

**Comment les lire (*Corrigé*).** Le prototype jugeait « même personne » au-dessus de 0,50. Le vérificateur a étalonné le cosinus sur des morphs V20 entre deux personnes anonymes :

| Cosinus vers A | Équivaut à un morph de… vers un inconnu |
|---|---|
| 0,95 | 8 à 13 % |
| 0,90 | 13 à 19 % |
| 0,50 | 41 à 48 % |

Équivalents mesurés : R3s A′ 2–11 %, A″ 6–18 %, A‴ 10–22 % ; R2 A⁗ 12–31 %.
Un seuil de vérification entre deux photos n'est pas un budget d'édition. Budget proposé : **cosinus ≥ 0,95 par image clé et ≥ 0,90 au total, arrêt à A″**.
Réserve du prototype lui-même : glintr100 est conçu pour ignorer le maquillage et l'âge ; il juge « même personne » des images que l'œil trouve déjà « filtrées ».

### 3.2 Âge

- FRAN rajeunit de façon crédible les deux sujets que FairFace estime à plus de 40 ans : rides de la patte d'oie et du front atténuées (*Vérifié*).
  - FRAN seul, réglé sur −5 ans, donne −5,1 et −3,2 ans selon FairFace.
  - Le sens est confirmé : réglé sur +5 ans, il donne +5,2 et +1,5 ans.
  - Le rajeunissement subsiste en mode différentiel : −5,2 et −2,4 ans.
- Pour p04, le prototype affirmait que le plancher adulte de 20 ans bloquait FRAN dès A′. **C'est faux (*Corrigé*)**, voir la section 4.2.
- Les estimateurs d'âge sont peu fiables :
  - la retouche classique seule fait « rajeunir » FairFace d'environ 5 ans par pas, car il lit surtout la texture de la peau ;
  - genderage (InsightFace) a été écarté : il passe de 63 à 7 ans après un seul pas sur un même visage.

### 3.3 Expression (« plus heureux »)

- Les coins de la bouche remontent de 4,3 à 6,3 px à A′, et de 8 à 15 px à A‴ (image 768²) (*Vérifié*).
- MediaPipe ne voit aucun sourire (mouthSmile ≤ 0,04 pour R3s). Ce qui se mesure, c'est la **baisse des expressions négatives** : le dégoût de p05 passe de 0,17 à 0,02, et la moue de p04 de 0,52 à 0,36 (A′) puis 0,25 (A‴).
- À l'œil (vérificateur) : **aucun des trois sujets ne paraît plus heureux** (*Corrigé*). p03 rit déjà ; p04 est un peu moins boudeur ; p05 garde une expression de douleur ou de dégoût.

### 3.4 Peau, teint, dents

| Mesure | Prototype | Vérificateur |
|---|---|---|
| Éclaircissement | aucun : ΔL* de −1,8 à +0,6 | confirmé sur tout le masque peau : ΔL* de −1,84 à +0,36 ; ITA sans changement de catégorie (*Vérifié*) |
| Désaturation (teint plus terne) | ΔE jusqu'à 3,9 (R3s A‴) et 6,3 (R2 A⁗), sur deux disques de joue | tendance confirmée, mais les disques l'exagèrent : sur tout le masque, 1,8–2,7 (R3s A‴) et 3,9–4,8 (R2 A⁗). La cause est l'égalisation du teint : R1, qui ne l'applique pas, reste ≤ 0,71. Chroma −0,6 à −2,5 en R3s, jusqu'à −4,3 en R2 A⁗ (*Corrigé*) |
| Micro-texture (pores) | perdue par FRAN répété (énergie fine ×0,09 à A‴ sur p03) | la perte vient du **mode direct** de FRAN, même sans rajeunissement : à Δ = 0, il ne garde que 0,43 à 0,75 de l'énergie fine. Le **mode différentiel** en garde 0,97 à 1,03 avec le même rajeunissement (*Corrigé*) |
| Dents de p03 | « intactes » | **blanchies et régularisées** par FRAN itéré : taches et éclat de l'incisive effacés ; écart dans la bouche 3,7 → 6,5 → 9,1 niveaux de A′ à A‴ (*Corrigé*) |
| Cheveux, cou, fond | 0,8–2,7 niveaux hors visage, sans couture | bord de silhouette adouci, léger halo (≤ 2 niveaux pour 99,9 % des pixels) |

Mode différentiel de FRAN : `A + FRAN(âge → âge − 5k) − FRAN(âge → âge)`. On ne garde que la *différence* due au changement d'âge, ce qui annule le lissage de reconstruction du réseau. Le terme `FRAN(âge → âge)` se calcule une fois et se met en cache.

### 3.5 Dérive des indices démographiques (contrôle hors ligne)

Le prototype a surveillé, hors ligne, les sorties de genre et d'origine d'un classifieur (FairFace).
Sur deux sujets, la distribution d'« origine » prédite dérive jusqu'à 0,33 (distance de variation totale) à A‴, et la probabilité de genre d'un sujet baisse de 0,98 à 0,75 en R3 A‴ (0,91 en R3s).
C'est un **indicateur de classifieur, pas une vérité perceptive**, et ce classifieur est peu fiable : voir les pièges de mesure du rapport [06](06-visage-oppose.md).
Un tel classifieur ne doit **jamais** être embarqué dans le produit : licence non commerciale, et l'AI Act interdit d'inférer l'origine raciale à partir de données biométriques (art. 5(1)(g), voir [07](07-faisabilite-licences-droit.md)).

### 3.6 Où ça casse quand on itère

| Recette | Casse à | Symptômes |
|---|---|---|
| R3 (non saturé) | A‴ | sourire figé, bouche étirée, dents et gencives floues : le sourire s'accumule parce que MediaPipe ne le voit pas |
| R2 | A‴–A⁗ | montures de lunettes et anneau de septum tordus par l'agrandissement des yeux, visage en V, peau cireuse |
| R3s | tient jusqu'à A‴, avec réserves (*Corrigé*) | dents fantômes floues entre les lèvres de p05 dès A′ (faiblement), nettement à A″ ; peau cireuse et dents « refaites » à A‴ sur p03 ; monture de p04 cintrée de 2 px au plus dès A′ |

---

## 4. Ce que la vérification a confirmé ou infirmé

Le vérificateur a ré-exécuté R3s sur une copie du code dont seuls les chemins changent : **9 images sur 9 identiques au pixel**.
Il a ajouté trois variantes : une chaîne calculée en un passage depuis A, FRAN en mode différentiel, et des contrôles de FRAN à Δ = 0, −5 et +5 ans.
Il a aussi examiné plus de 25 recadrages en pleine résolution.

### 4.1 Tableau des affirmations

| Affirmation du prototype | Statut | Ce que le vérificateur a trouvé |
|---|---|---|
| Sorties et mesures reproductibles | confirmée | 9/9 au pixel près ; cosinus, âges et blendshapes identiques |
| Identité 0,955–0,99 à A′ | confirmée | idem avec un second encodeur |
| Seuil « même personne » de 0,50 conservateur | **infirmée** | 0,50 = morph de 41–48 % vers un inconnu |
| FRAN rajeunit les plus de 40 ans | confirmée | sens vérifié par +5 ans |
| Le plancher de 20 ans bloque FRAN pour p04 | **infirmée** | FRAN appliqué dès A′ (24,4 → 20 ans) |
| La perte de texture vient du FRAN répété ; le mode différentiel donne la même perte | **infirmée** | elle vient du mode direct ; le mode différentiel garde la texture |
| Le rire de p03 n'est pas touché, dents intactes | **infirmée** | pas de distorsion, mais dents blanchies et régularisées |
| Pas d'éclaircissement | confirmée | sur tout le masque peau |
| Désaturation jusqu'à ΔE 3,9 et 6,3 | partielle | exagérée par la zone de mesure |
| « Plus joyeux » = baisse des expressions négatives | confirmée | mais rien de visible à l'œil |
| A′ = même personne, plus belle, plus jeune, plus heureuse | partielle | même personne oui ; plus jeune pour p03 (léger pour p05) ; plus belle surtout par la peau lissée (effet « filtre ») ; plus heureuse non |
| R3s tient jusqu'à A‴ | partielle | dents fantômes chez p05 dès A′/A″ |
| A″ itéré ≈ édition double force | partielle | la « double force » du prototype n'était qu'une approximation ; une vraie édition depuis A garde mieux la texture et la couleur |
| Enchaîner les paramètres dérive moins que les pixels | partielle | vrai pour la texture et la couleur, faux pour un grand sourire d'un coup |
| FRAN à Δ = 0 rend presque A (veille) | **infirmée** | 25 à 57 % de l'énergie fine de la peau disparaît |
| Progression (a) et (b) | confirmée | première image = A au bit près ; (b) sans saut |
| Navigateur : FRAN couvert par WebGPU, LivePortrait ralenti par « And » et « ReduceL2 » | partielle | ReduceL2 est bien pris en charge ; le repli CPU vient des opérations int64 ; FRAN refuse le mode strict |
| 1–3 s par composante sur ordinateur | partielle | vrai pour FRAN (2,6–2,7 s), faux pour le générateur LivePortrait (9,2–10,4 s) |
| R2 en temps réel partout, iPhone compris | **non vérifiée** | aucun portage en shaders ni mesure ; plausible |
| Licences : FairFace sous CC BY 4.0 ; SCRFD, FairFace et genderage pour l'évaluation seulement | **infirmée** | FairFace est non commercial pour FaceFusion (la mention CC BY 4.0 vise les données) ; ces trois modèles sont dans la chaîne de calcul de R3s, pas seulement dans l'évaluation |

### 4.2 Le garde-fou d'âge défaillant (bloquant)

L'âge de départ donné à FRAN était la **moyenne** de deux estimateurs : FairFace (16,9 ans pour p04) et genderage (31,9 ans), alors que genderage avait lui-même été jugé inutilisable.
Résultat : un visage que FairFace place à **77 % dans la tranche 10–19 ans** a quand même été rajeuni de 4,4 ans dès A′ (24,4 → 20 ans).
La règle « refus sous 21 ans estimés » proposée par la veille n'avait pas été implémentée.
Sans correction, le produit risquerait de rajeunir une personne qui paraît mineure.

---

## 5. Recommandations corrigées

### 5.1 Par défaut, sur l'appareil : R2 « sûr »

C'est le rang 1 du vérificateur, et la seule option réaliste sur iPhone dans une appli web.
- **Un pas, deux au plus.**
- **Supprimer l'agrandissement des yeux et l'amincissement de la mâchoire** : ce sont des codes des applis beauté, interdits par les garde-fous, qui tordent lunettes et piercings.
- Retouche de peau à seuillage doux, force k ≤ 0,5.
- Égalisation du teint bornée : ΔC* ≥ −1 et ΔL* ≥ 0 sur le masque peau. On ne désature pas, on n'assombrit pas, et on n'éclaircit pas non plus (garde-fou de la veille).
- Blanc des yeux et petit relevé des coins de la bouche.
- Calculs de couleur en flottant, et seulement dans les masques. L'aller-retour en 8 bits explique un tiers du petit saut initial mesuré.
- Résultats attendus (mesurés en Python) : identité 0,97–0,99 à A′, texture conservée (0,82–0,97). Le rajeunissement reste faible et tient surtout à la texture ; le sourire est à peine perceptible.
- Aucun poids en plus de MediaPipe (Apache-2.0), déjà chargé par l'appli.

### 5.2 En option, sur un ordinateur ou un serveur : FRAN en mode différentiel

C'est le rang 2 du vérificateur : le meilleur rapport réalisme/identité pour rajeunir.
- `A + FRAN(âge → âge − 5k) − FRAN(âge → âge)`, toujours **calculé depuis A** (jamais E(E(A))), puis complété par R2 « sûr ».
- **Masquer l'intérieur de la bouche et les accessoires** (lunettes, piercings), pour éviter le blanchiment des dents et les montures cintrées.
- **Rajeunissement total plafonné à 10 ans.**
- Résultats : texture de 0,93 à 1,03, même rajeunissement que le mode direct, cosinus de A″ de 0,955 à 0,970 sur deux sujets.
- Deux images clés précalculées après la capture. Dans Chrome (WebGPU), FRAN prend de 2,55 à 2,7 s par appel et occupe environ 2,4 Go de mémoire graphique. Dans le moteur de Safari, il prend 4,1 s et 5,4 à 6,0 Go : **impossible sur iPhone** ([07](07-faisabilite-licences-droit.md)).
- Alignement par les points MediaPipe au lieu de SCRFD, dont la licence est non commerciale.
- Licence : brevet américain sur le principe de FRAN et provenance des données d'entraînement. Ne pas héberger `fran.onnx` publiquement avant clarification ([07](07-faisabilite-licences-droit.md)).

### 5.3 « Plus heureux »

LivePortrait n'apporte rien de visible et fabrique des dents fantômes sur les bouches crispées.
Le vérificateur recommande de le **retirer**, ou de le garder sous un gain saturant (≤ 0,35 par image clé), seulement sur une bouche neutre. Il faudrait alors l'annoncer honnêtement comme une « détente » et non comme un « sourire ».
Le générateur LivePortrait ne s'exécute pas dans le moteur de Safari et prend 9 à 10 s par appel dans Chrome ; le mode « flot » du prototype demande deux appels et un flot optique absent du navigateur, soit environ 25 s par pas.

### 5.4 Âge : déclaré, jamais estimé

- **Âge de départ = âge déclaré par l'utilisateur. Adultes seulement.**
- **Aucun estimateur automatique d'âge ni d'origine dans le produit**, pour trois raisons :
  - FairFace est non commercial et prédit l'« origine », or l'AI Act interdit d'inférer l'origine raciale à partir de données biométriques (art. 5(1)(g)) ;
  - une estimation d'âge relève de l'obligation d'information de l'art. 50(3), sauf fonction purement accessoire ;
  - les estimateurs testés sont instables : genderage donne de 5 à 63 ans pour une même adulte ([06](06-visage-oppose.md)).
- Le vérificateur du Mode 2 proposait aussi un « refus si l'âge apparent estimé est inférieur à 21 ans ». Le vérificateur des licences et du droit l'a remplacé par « âge déclaré ou curseur, sans estimateur embarqué ». C'est cette version qui est retenue ici.
- Âge cible : la veille fixe un plancher de 25 ans, le vérificateur un plafond de −10 ans. En combinant les deux : cible = max(25 ans, âge déclaré − 10 ans). Cette formule est une synthèse du rédacteur, à valider.

### 5.5 Budget d'identité

Cosinus ≥ 0,95 par image clé (≈ morph ≤ 8–13 % vers un inconnu) et ≥ 0,90 au total ; on s'arrête à A″.
Ce budget sert à **régler la recette hors ligne**, sur un banc d'essai.
Embarquer un reconnaisseur facial dans le produit poserait deux problèmes. glintr100 est non commercial. Surtout, calculer un gabarit d'identité revient à traiter une donnée biométrique (RGPD) ; le prototype lui-même recommandait de n'en utiliser que pour l'évaluation.

### 5.6 Étiquetage

- Mention visible « Image modifiée par IA » sur A′ et A″, et marquage lisible par machine (métadonnées et filigrane) dans tout export.
- Pour une fonction nouvelle, aucun délai de grâce ne s'applique (AI Act art. 50(2), voir [07](07-faisabilite-licences-droit.md)).
- Une retouche classique légère pourrait relever de l'exception « édition standard » de l'art. 50(2) ; à faire confirmer par un juriste.

---

## 6. Méthode de progression : images clés, déformation, fondu

Deux façons de montrer A → A′ → A″ ont été comparées, puis recalculées par le vérificateur.

**(a) Force continue par composantes.** Chaque pas génératif est calculé une fois : décalage d'âge de FRAN, champ de déplacement et résidu de LivePortrait. Il est ensuite appliqué à toute force s, pour environ 0,15 s par image.
Les extrémités sont exactes, mais il reste un petit saut au démarrage (1,0 à 1,1 niveau entre 0 et 5 %, rapport max/médiane de 2,4 à 5,2). Un tiers de ce saut vient de l'aller-retour de couleur en 8 bits appliqué à toute l'image : c'est un artefact d'implémentation, corrigible.

**(b) Images clés + déformation + fondu (recommandé).**
1. Calculer les images clés A′ et A″ (A″ depuis A, section 1.1).
2. Détecter les 478 points MediaPipe sur chaque image clé et ajouter 8 points de bord.
3. Trianguler (Delaunay). Pour chaque position t, interpoler la position des points, déformer les deux images clés voisines vers cette géométrie par une transformation affine par triangle, puis les fondre linéairement.
4. La première image est la photo A elle-même, au bit près.

Résultats (*Vérifié*) :
- pas médian de 0,29 à 0,43 niveau, rapport max/médiane de 1,41 à 1,93, aucun saut ;
- pas de fantôme visible à 50 % : c'est la même personne, dans la même pose ;
- léger adoucissement au milieu du fondu ;
- dans la bouche de p05, les dents fantômes de A″ apparaissent progressivement, sans à-coup.

La méthode (b) réutilise la machinerie de morphing de l'appli et ne demande que les images clés.
C'est elle qui permet de calculer les images clés ailleurs (ordinateur, serveur) et de jouer toute la progression sur l'iPhone.

---

## 7. Ce qui a été vérifié, et ce qui ne l'a pas été

**Vérifié** : reproduction exacte de R3s ; identité ; rajeunissement par FRAN et son sens ; absence d'éclaircissement ; baisse des expressions négatives ; progressions (a) et (b) ; mesures FRAN dans le navigateur (par verif-faisabilite).

**Corrigé** : budget d'identité ; garde-fou d'âge ; origine de la peau plastique (mode direct de FRAN) ; dents ; ampleur de la désaturation ; tenue de R3s ; « plus heureux » ; coût navigateur de LivePortrait ; licence de FairFace et présence de modèles non commerciaux dans la chaîne.

**Non vérifié** : R2 en shaders et sur iPhone ; rendu sur peau foncée (aucun sujet à peau foncée dans le banc autorisé) ; perception par plusieurs personnes (un seul observateur) ; ré-export de FRAN en 512² (non tenté) ; comportement sur des personnes très âgées.

Les temps CPU viennent d'une machine partagée très chargée (charge de 10 à 222) et sont indicatifs.

## 8. Questions ouvertes pour l'utilisateur

1. Longueur de chaîne : A′ seulement, ou A → A′ → A″ (conseillé) ? A‴ dérive déjà de l'équivalent d'un morph de 10 à 22 %.
2. Où calculer : sur le téléphone (R2 : instantané, privé, retouche légère, pas de vrai rajeunissement), ou sur un ordinateur ou un serveur (FRAN différentiel : vrai rajeunissement, deux images clés) ?
3. Quelle « beauté » ? Les codes des applis (peau lisse, grands yeux, visage en V) sont exclus par les garde-fous. La proposition est « plus jeune et plus détendu », en gardant texture, grains de beauté et proportions.
4. « Plus heureux » : accepter le mot « détente », ou abandonner cet axe ?
5. Où afficher la mention « Image modifiée par IA » dans le puzzle ?
6. Âge : accepter un âge déclaré, et ne rien rajeunir si l'âge n'est pas déclaré ?
7. Si la personne sourit déjà (p03), E doit-il seulement rajeunir ?

Avant toute décision, le vérificateur recommande un test sur peau foncée et un test perceptif sur quelques personnes consentantes.

---

## Sources

Rapports d'étude internes (JSON, restés dans le dossier de travail local) : `veille-embellir`, `embellir`, `verif-embellir`, `verif-faisabilite`, registre `MODELS.md`.

Code d'étude publié, sans poids ni images : [`outils/generatif/embellir/`](outils/generatif/embellir/). Pour obtenir les modèles : annexe A du rapport [07](07-faisabilite-licences-droit.md).

Sources publiques citées :
- FRAN (Zoss et al., ACM TOG 2022) : https://studios.disneyresearch.com/2022/11/30/production-ready-face-re-aging-for-visual-effects/
- Réimplémentation de FRAN : https://github.com/ry-lu/pytorch-face-reaging-network
- LivePortrait : https://arxiv.org/abs/2407.03168 ; https://huggingface.co/KlingTeam/LivePortrait
- FaceFusion (age modifier, face editor, licences) : https://docs.facefusion.io
- Beholder-GAN : https://arxiv.org/abs/1902.02593
- Google, contrôles des filtres selfie (2020) : https://blog.google/outreach-initiatives/digital-wellbeing/more-controls-selfie-filters/
- Ganel 2015 (sourire et âge perçu) : https://doi.org/10.3758/s13423-015-0822-7
- MediaPipe Face Landmarker : https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker
