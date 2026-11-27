# 06 — Le « visage opposé » de A (Mode 1)

Étude du 27 novembre 2026. Rôles d'étude : definir-oppose (fondements et définitions), sonde-oppose (essais).
Vérification adverse : critique-oppose ; droit et licences repris par verif-faisabilite.

Voir aussi : [04 — Mode 1, changement de visage](04-mode1-changement-de-visage.md) · [05 — Mode 2, embellissement](05-mode2-embellissement.md) · [07 — Faisabilité, licences, droit](07-faisabilite-licences-droit.md)

**Statut des affirmations.** *Vérifié* : refait ou relu à la source par le vérificateur, avec le même résultat. *Corrigé* : le vérificateur a trouvé autre chose, et c'est sa version qui est donnée. *Non vérifié* : affirmation d'un seul rôle, non refaite.

---

## L'essentiel

- **La demande (décision de l'utilisateur du 27/11/2026).** En Mode 1, A (le visage capté) se transforme progressivement en B, le « visage opposé » de A. L'utilisateur affinera la définition plus tard ; ce rapport lui donne de quoi choisir.
- **La science fournit une notion rigoureuse : l'« anti-visage ».** Dans l'« espace des visages », chaque visage est un écart à un visage moyen ; l'anti-visage garde le même écart avec le signe inversé. Mais il est perçu comme **une personne entièrement différente, pas comme un « contraire »** (Leopold et al. 2001). Et une inversion sans contrainte fait aussi basculer le teint, l'âge, la longueur des cheveux et souvent le genre (StyleGAN avec ψ < 0).
- **Cinq définitions ont été proposées (D1 à D5)**, huit variantes essayées sur les trois portraits anonymes du banc, puis toutes critiquées par un vérificateur. Celui-ci en a refait deux, l'anti-visage contraint et le contraire d'état (qui passe par l'expression contraire), avec des images identiques au pixel près.
- **Une seule définition est à la fois réaliste, progressive et sans danger : l'expression contraire.** Le rire devient un visage calme bouche fermée, les yeux fermés s'ouvrent, la moue devient un sourire. La personne reste la même. Mais cette définition ne change ni l'identité ni les cheveux.
- **Le « contraire d'état »** (expression contraire + âge miroir) est un effet fort, mais il ne vaut qu'avec un **âge déclaré** : l'estimateur automatique donne de 5 à 63 ans pour une même adulte. Il ressemble en outre au A′ du Mode 2 pour un visage âgé.
- **L'« anti-visage contraint »**, la définition la plus proche de la théorie, n'est **pas perçu comme une autre personne**. Son image à mi-chemin n'est pas naturelle quand la bouche est ouverte, et il normalise le nez. Il reste un sujet de recherche.
- **Trois approches sont exclues :**
  - l'anti-identité brute, avec ce générateur : dérive de l'origine perçue ou du genre perçu ;
  - l'anti-identité « contrainte » : son filtre repose sur un classifieur bruité ;
  - l'anti-caricature géométrique : résultat grotesque.
- **Définition recommandée, en couches :**
  - par défaut, l'expression contraire ;
  - en option explicite, l'âge (à partir d'un âge déclaré) et la coiffure contraire (éditeur encore à trouver) ;
  - l'identité « opposée » n'est **jamais** le défaut.
- **Aucune définition testée ne change les cheveux.**
- **Calcul.** Le générateur d'expression (LivePortrait) ne s'exécute pas dans le moteur de Safari. Les images clés doivent être calculées sur un ordinateur ou un serveur, puis jouées sur l'iPhone ([07](07-faisabilite-licences-droit.md)).

Toutes les images générées (anti-visages, anti-identités, expressions contraires, planches) sont **restées dans le dossier de travail local** et ne sont pas publiées. Seuls p03 (rire), p04 (sourcils froncés, lunettes, piercing) et p05 (yeux fermés, tête penchée), portraits anonymes sous licence Creative Commons, ont servi. **p01 et p02 ont été exclus de tous les essais génératifs**, et B n'est jamais une autre personne réelle.

---

## 1. Fondements scientifiques

### 1.1 L'espace des visages et le visage moyen

- **Espace des visages** (Valentine 1991). Chaque visage est un point d'un espace à plusieurs dimensions, centré sur la norme : le visage moyen. Le modèle explique la distinctivité, l'effet d'inversion et l'effet « autre origine ».
- **Caricature et anti-caricature** (Rhodes, Brennan & Carey 1987). La caricature exagère l'écart à la moyenne ; l'anti-caricature le réduit.
- **Visage moyen et attractivité** (Langlois & Roggman 1990). Des *moyennes de nombreux visages* sont jugées attirantes. Le rôle definir en déduisait que l'image à mi-chemin d'un trajet passant par la moyenne « n'est jamais dévalorisante ». **C'est faux ici (*Corrigé*)** : l'image testée n'est pas une moyenne de population, mais A déformé vers un gabarit unique, et elle peut être disgracieuse (section 3.6).
- **Modèle 3D déformable** (Blanz & Vetter 1999). C'est une base forme + texture apprise sur 200 jeunes adultes (100 hommes, 100 femmes). Des directions linéaires y codent des attributs, et la « moyenne » dépend de la population scannée.

### 1.2 Les anti-visages

Leopold, O'Toole, Vetter & Blanz (2001, *Nature Neuroscience* 4:89-94) placent sur une même « trajectoire d'identité » le visage A (force +1), la moyenne (0) et l'anti-visage (force négative) : si A = moyenne + d, l'anti-visage vaut moyenne − d.

> « Whereas the features of faces and anti-faces are in some sense ‘opposite,’ the anti-faces appeared simply as entirely different individuals. »

Trois points de cette étude comptent pour l'appli (*Vérifié* sur le texte) :
- l'anti-visage est perçu comme **quelqu'un d'autre**, pas comme un « contraire » ;
- leur visage moyen vient de **200 scans (100 hommes, 100 femmes)**, forme 3D **et** réflectance : la moyenne mélange les genres, et l'inversion porte aussi sur la couleur de la peau ;
- la perception change brusquement au passage de la moyenne (Blanz et al. 2000). L'adaptation dépend de la forme et de la réflectance (Jiang et al. 2006), et l'effet consécutif est plus fort pour des paires « opposées » à travers la norme (Rhodes & Jeffery 2006).

### 1.3 Les anti-visages des générateurs

- **StyleGAN** (Karras, Laine & Aila 2019, annexe B, fig. 8). Le style moyen w̄ « represents a sort of an average face ». La troncature w′ = w̄ + ψ(w − w̄), avec ψ < 0, donne « the corresponding opposite or ‘anti-face’ ». Les auteurs ajoutent : « various high-level attributes often flip between the opposites, including viewpoint, glasses, age, coloring, hair length, and often gender » (*Vérifié*). Un anti-visage sans contrainte inverse donc le teint et souvent le genre.
- **Les gabarits de reconnaissance encodent bien plus que l'identité.** Jusqu'à 74 des 113 attributs testés (âge, coiffure, couleur des cheveux, barbe, accessoires…) se prédisent à partir d'un gabarit de type ArcFace (Terhörst et al. 2020, *Vérifié* sur le résumé). « Réfléchir » une identité inverse donc aussi ces attributs.

### 1.4 Les expressions opposées

- **Principe d'antithèse** (Darwin 1872) : des états d'esprit opposés produisent des mouvements opposés.
- **Modèle circumplexe** (Russell 1980) : les émotions se placent sur deux axes, valence et activation. L'opposé y est la réflexion à travers l'expression neutre.
- **FACS** (Ekman & Friesen 1978) : le codage des expressions fournit des unités d'action (AU) antagonistes.
- **MediaPipe**, déjà utilisé par l'appli, calcule 52 coefficients d'expression (« blendshapes ») qui reprennent ces paires.
- **Les « anti-expressions » existent comme objets perceptifs** : elles produisent des effets consécutifs (Skinner & Benton 2010, *Vérifié* sur le résumé). Leur mode de construction « à travers l'expression moyenne » n'apparaît pas dans le résumé et n'a pas été vérifié.

| Expression de A | Contraire visé | Unités FACS | Blendshapes MediaPipe |
|---|---|---|---|
| Coins de la bouche relevés (sourire) | coins abaissés, plafonnés à « calme, sérieux » | AU12 ↔ AU15 | mouthSmile ↔ mouthFrown |
| Sourcils levés | sourcils froncés (et inversement) | AU1+2 ↔ AU4 | browInnerUp, browOuterUp ↔ browDown |
| Yeux grands ouverts | yeux fermés (et inversement) | AU5 ↔ AU43 | eyeWide ↔ eyeBlink |
| Mâchoire ouverte | lèvres serrées | AU26/27 ↔ AU23/24 | jawOpen ↔ mouthPress, mouthClose |
| Lèvres en avant | lèvres étirées | — | mouthPucker ↔ mouthStretch |

Règle proposée pour chaque coefficient b, avec n sa valeur neutre : `b′ = clip(n − (b − n))`, plafonnée du côté négatif (pas de pleurs, de douleur ni de dégoût appuyé).

### 1.5 Le « visage moyen » de nos outils

Le modèle canonique de MediaPipe est documenté comme « a static 3D model of a human face » : 468 sommets, en centimètres (*Vérifié*).
**Sa provenance démographique n'est pas documentée** : ce n'est pas une moyenne de population, et il ne peut servir de « moyenne » que pour les proportions.
Aucune identité moyenne de population n'était disponible : seuls trois visages étaient autorisés. Les substituts essayés sont biaisés (section 3.1).

Les autres références (Valentine, Rhodes et al., Blanz & Vetter, Darwin, Russell, Ekman & Friesen, Mita et al.) sont citées par le rôle definir et n'ont pas été relues par le vérificateur.

---

## 2. Les définitions proposées (D1 à D5)

| Définition (rôle definir) | Principe | Ce qui s'inverse | Ce qui reste | Image à mi-chemin |
|---|---|---|---|---|
| **D1 — Anti-visage contraint** | Le centre n'est pas une moyenne de population, mais M, c'est-à-dire A ramené aux proportions du visage de référence. L'identité est ensuite réfléchie à travers M : `e_B = normalise(e_M + k·(e_M − e_A))`, avec k ≈ 2 à 3, puis rendue par hyperswap sur M | proportions du visage et identité perçue | teint (contrôlé), origine perçue, genre, âge, cheveux, accessoires, pose, lumière ; en principe aussi nez, lèvres et forme de l'œil | M : « vous, aux proportions du visage moyen » |
| **D2 — Expression contraire** | réflexion de l'expression à travers le neutre (table 1.4), rendue par LivePortrait | l'expression seulement | identité, teint, âge, genre, cheveux, accessoires, pose | A avec une expression neutre |
| **D3 — Visage opposé complet** | D1 + D2 + coiffure contraire sur des axes non typés : longueur, volume, raie, frange | identité morphologique, expression, longueur, volume et raie des cheveux | teint, origine, genre, âge, texture et couleur naturelle des cheveux | M neutre, coiffure intermédiaire |
| **D4 — Âge miroir** (option) | âge cible = 100 − âge, borné entre 25 et 80 ans | rides, relâchement, texture, volume | identité (à peu près), expression, teint, genre, coiffure | A vers 50 ans |
| **D5 — Visage miroir** | A retourné gauche ↔ droite et recalé point par point, sans IA : le visage que les autres voient | les asymétries (raie, mèche, grain de beauté, sourire en coin) | tout le reste | le visage parfaitement symétrique de A |

**Attention aux numéros.** Le rôle sonde a numéroté ses variantes autrement, et le vérificateur parle de rangs. Ce rapport utilise donc des noms :

| Nom utilisé ici | Rôle definir | Rôle sonde | Rang du vérificateur |
|---|---|---|---|
| Expression contraire | D2 | D3 | **1** |
| Contraire d'état (expression + âge miroir) | D2 + D4 | « contraire d'état » | **2** |
| Anti-visage contraint | D1 | — (essayé par definir, refait par le vérificateur) | **3** (recherche seulement) |
| Visage miroir | D5 | — | **4** |
| Visage opposé complet (avec cheveux) | D3 | — | **5** (non démontré) |
| Anti-identité contrainte | — | D1c, « D4 contraint » | **6 — exclue** |
| Anti-identité brute | exclue d'office | D1a, D1b, « D4 contraire complet » | **7 — exclue** |
| Anti-caricature géométrique | exclue d'office | D2 | **8 — exclue** |

---

## 3. Résultats des essais, avec les corrections du vérificateur

### 3.1 Anti-identité brute — **exclue**

Méthode : on vise l'identité opposée dans l'espace ArcFace et on la rend avec hyperswap sur la tête de A. Deux variantes : l'antipode exact (−e_A), ou une réflexion autour d'une identité « moyenne » estimée à partir de 24 swaps aléatoires.

- Les visages sont photoréalistes et très éloignés de A : cosinus glintr100 de −0,50 à −0,59, plus négatif que pour deux inconnus réels du banc (−0,06 à −0,08). C'est un extrême de l'espace, pas une personne « typique ».
- **Mais l'origine perçue change pour p03, et le genre perçu change pour p05** dans la variante « moyenne » (en passant à mi-chemin, dans la bande d'interpolation). Le piercing de p04 est effacé. Le vérificateur a confirmé ces dérives à l'œil (*Vérifié*).
- Pour un reconnaisseur, « très différent » veut surtout dire « autre groupe démographique » : les directions les plus discriminantes de son espace sont démographiques, et le générateur ramène les « autres identités » vers ses groupes majoritaires.
- La progression ne marche pas : l'image reste A presque intacte, puis bascule. Au pas fin (5° d'angle), le plus grand saut de cosinus vaut 0,26–0,28 pour p03, 0,55–0,56 pour p04 (quasiment un saut : de 0,96 à 0,40 entre 75° et 80°) et 0,36 pour p05 (*Corrigé* : le pas de 18° de la sonde exagérait le saut, mais la transition reste raide).
- Le vecteur d'identité nul n'est pas un « visage moyen » : il donne un visage cassé.
- Les chiffres de teint de la sonde étaient en partie des artefacts de mesure (section 4) ; la dérive de carnation de p03 se confirme sur le bas du visage (ΔE00 = 3,82).

### 3.2 Anti-identité « contrainte » — **exclue**

Méthode : on tire 13 à 28 identités candidates, puis on ne garde que celles dont le teint change peu (ΔE00 ≤ 4 sur les joues) et pour lesquelles l'origine et le genre prédits par un classifieur (FairFace) restent stables.

- Candidats admissibles : 0 sur 28 pour p03, 3 sur 13 pour p04, 1 sur 13 pour p05.
- Le vérificateur montre que **le filtre ne mesure que du bruit** pour p03 : le simple miroir de la photo donne déjà une « dérive d'origine » de 0,38, au-dessus du seuil de 0,15. Les images finales retenues **violent les seuils de la sonde elle-même** (ΔE00 6,39 et 4,18 > 4 pour p04 ; dérive 0,182 > 0,15 pour p05). Et le candidat a été choisi après coup parmi 13 tirages (*Corrigé*).
- Risque principal : une dérive d'origine ou de genre déguisée en « contrainte respectée ».

### 3.3 Anti-caricature géométrique — **exclue**

Méthode : on déforme A au-delà du visage moyen, vers moyenne + k·(moyenne − A).
- Sur un visage expressif (le rire de p03), le maillage se replie : jacobien minimal de −0,25 à −0,81. La bouche et les dents se replient de façon grotesque dès s = −0,5 (*Vérifié*).
- Une version plus rigide évite la déchirure, mais pince l'arête du nez (p03) et tord la monture des lunettes (p04). Sur p05, le changement est à peine visible.
- Le reconnaisseur passe sous son seuil (0,38 à 0,63) alors que la personne reste reconnaissable : **le cosinus n'est pas un juge perceptif pour les déformations**.
- Risque principal : un visage humiliant. Les deux rôles et le vérificateur l'excluent.

### 3.4 Expression contraire — **rang 1**

Méthode : LivePortrait en ONNX, avec les curseurs du « face editor » de FaceFusion (sourire, sourcils, ouverture des yeux et des lèvres), à l'intensité ×0,5 et ×1.

| Portrait | Réglage | Changement (blendshapes, intensité ×1) | Identité glintr100 ×0,5 / ×1 |
|---|---|---|---|
| p03 (rire) | bouche fermée, sourire −1, yeux +0,5 | jawOpen 0,44 → 0,00 ; sourire 0,97 → 0,45 | 0,95 / 0,90 |
| p04 (froncé) | sourire +1, sourcils +1 | sourire 0,00 → 0,37 ; browInnerUp 0,07 → 0,40 | 0,90 / 0,78 |
| p05 (yeux fermés) | yeux +1, sourire +1, sourcils +0,5 | eyeBlink 0,65 → 0,08 ; sourire 0,00 → 0,57 ; mouthFrown 0,13 → 0,01 | 0,92 / 0,80 |

Ce qu'a confirmé le vérificateur :
- les images sont reproduites à l'identique ;
- sur 6 pas d'intensité, l'écart d'une image à l'autre est régulier (1,2 à 2,2 niveaux), donc **animable** ;
- l'identité reste celle de A (cosinus de 0,99 à 0,78–0,90) ;
- le teint est stable sur le bas du visage (≤ 2,2 ΔE00).

Ses réserves :
- **La tristesse est inaccessible** avec ces curseurs : p03 passe du rire à un sourire bouche fermée (mouthSmile 0,35–0,45 ; mouthFrown ≤ 0,03). La valence n'est donc pas inversée.
- **Expressions mêlées** : p05 sourit mais garde le front crispé ; le sourire de p04 est un peu forcé.
- **Raccord au départ** : à l'intensité 0, LivePortrait diffère déjà de A de 3,2 à 4,7 niveaux. Il faut partir de la vraie photo et fondre.
- **Qualité** : image un peu floue en pleine résolution (768²), piercing de p04 barbouillé.

### 3.5 Contraire d'état (expression contraire + âge miroir) — **rang 2, après correction**

Méthode : expression contraire, puis FRAN en mode différentiel ([05](05-mode2-embellissement.md)) vers un « âge miroir » (90 − âge estimé, borné entre 20 et 70 ans).

- C'est bien la même personne « à l'opposé » : cosinus de 0,70 à 0,80. FRAN progresse régulièrement (0,3 à 1,0 niveau par pas).
- Le teint est stable si on le mesure correctement : 1,6 à 1,7 ΔE00 sur le bas du visage. La sonde annonçait un « réchauffement » de la peau de p04 (ΔE00 5,3) ; c'est un artefact, puisque FRAN seul donne 0,81 (*Corrigé*).
- **L'âge cible repose sur un estimateur instable** (*Corrigé*). genderage donne pour p03 63,4 ans sur la photo, 35,5 ans sur la même photo réduite de moitié, et 5 à 15 ans selon l'intensité de l'expression. L'âge miroir de p03 serait donc de 26,6 ou de 54,5 ans selon la mesure : le sens même de l'« opposé » devient arbitraire, et un garde-fou « refus sous 18 ans » refuserait au hasard une adulte.
- **Confusion avec le Mode 2.** Pour un visage âgé ou fermé, l'« opposé » devient « plus jeune, plus souriant, plus lisse », c'est-à-dire le A′ du Mode 2. Pour p03, le résultat est aussi plus pâle (ITA du bas du visage +8°) et les dents sont régularisées. Pour un visage jeune et souriant, il devient « vieilli et sérieux », ce qui expose à l'âgisme.
- Condition d'usage : un âge **déclaré**, un écart plafonné à ±20 ans, un plancher de 25 ans et un contrôle du teint.

### 3.6 Anti-visage contraint (D1) — **rang 3, recherche seulement**

Méthode (rôle definir, refaite à l'identique par le vérificateur) :
1. A est déformé vers les proportions du modèle canonique MediaPipe, ce qui donne M ; la bouche et les paupières sont remises au neutre.
2. L'identité est réfléchie à travers M dans l'espace ArcFace, puis rendue par hyperswap sur M.
3. Un transfert de teint local est appliqué.

| Mesure | Rôle definir | Vérificateur |
|---|---|---|
| Distance d'identité A ↔ B (glintr100) | 0,23–0,29 (k = 2), 0,09–0,21 (k = 3) : « une autre personne » | chiffres reproduits, mais **M ↔ B = 0,73–0,75** (k = 2) : B reste « la même personne » que M. À l'œil, p04 et p05 restent reconnaissables (cheveux, lunettes, piercing, expression) (*Corrigé*) |
| Image à mi-chemin (M) | « réelle et naturelle » | naturelle pour p05 ; monture légèrement tordue pour p04 ; **pour p03, bouche ouverte, les dents sont écrasées en une rangée de mini-dents**, ce qui risque d'être lu comme moqueur (*Corrigé*) |
| Traits liés à l'origine (nez, lèvres, œil) | gardés à la valeur de A | **non protégés** : le rapport largeur du nez / écart des yeux baisse de 16 % (p03), 9 % (p05) et 5 % (p04), vers un gabarit de provenance inconnue. La spécification se contredit, car elle remet au neutre les mêmes points qu'elle dit protéger (*Corrigé*) |
| Teint de p03 | s'éclaircit (ΔE76 = 5,5) | le sens dépend de la zone mesurée : sur le bas du visage, ΔE00 = 2,42, un peu plus jaune et plus foncé, pas plus clair ; la correction de couleur ramène l'écart à 1,51 (*Corrigé*) |
| Progression | A → M par déformation, puis identité vers B | dans la seconde moitié, l'image reste presque figée jusqu'à t ≈ 0,80 ; **plus de 85 % du changement d'identité se fait après t = 0,80**, dont 50 à 70 % entre 0,80 et 0,88. Le passage est continu au pas de 0,005, donc reparamétrable. Au raccord t = 0,5, il faut un fondu (1,4 à 2,6 niveaux d'écart) |

Chez p03 à k = 3, le visage change nettement, en partie par une morphologie et un âge apparent différents. Présenté comme « l'opposé », cela pourrait être lu comme une critique du physique.
Pistes du vérificateur, si D1 est poursuivi en recherche :
- calculer M par neutralisation LivePortrait plutôt que par déformation d'une bouche ouverte ;
- protéger réellement nez, lèvres et paupières ;
- reparamétrer t par un échantillonnage dense autour de 0,8–0,9 ;
- protéger lunettes et piercings par des masques.

Licences : ArcFace et hyperswap restent non commerciaux.

### 3.7 Visage miroir (D5) — rang 4

Sûr, local et immédiat : aucune IA, seulement les repères MediaPipe et le moteur de morphing V20.
Il est beaucoup trop faible pour la demande, puisque le changement est presque invisible. Il sert de repli si le modèle génératif ne se charge pas. Les fantômes possibles sur des cheveux asymétriques n'ont pas été testés.

### 3.8 Visage opposé complet, avec les cheveux (D3) — rang 5

C'est la cible qui correspond le mieux à « identité, expression et cheveux », mais **rien n'est démontré** : aucun éditeur de cheveux n'existe dans la chaîne, et D3 hérite des défauts de D1.
Une piste serait la retouche par diffusion du masque des cheveux, avec une consigne du type « cheveux courts », en local ou sur un serveur ; elle n'a pas été mesurée.
Il faudrait alors éviter les stéréotypes de genre portés par la coiffure, et ne jamais toucher à la texture ni à la couleur naturelle des cheveux.

---

## 4. Pièges de mesure (relevés par le vérificateur)

Les chiffres de teint, d'origine et d'âge des deux rôles étaient **en grande partie des artefacts de mesure** :

| Mesure | Problème constaté | Conséquence |
|---|---|---|
| ITA (angle de carnation) | pour la même photo de p03, il vaut 1,1°, 3,0°, 17,8° ou 26,3° selon la zone mesurée ; il est instable pour une peau à faible composante jaune | ne pas l'utiliser seul |
| Disques des joues | surestiment les écarts de 2 à 6 fois (antipode de p04 : 6,2 contre 1,0 sur le bas du visage), et donnent même le mauvais sens pour p03 | mesurer sur une zone large et normée (bas du visage), avec une médiane robuste |
| Bruit de mesure du teint | 1,46 ΔE00 pour un simple miroir ; 0,4 à 0,85 pour un swap de A sur lui-même | tout seuil doit être calibré au-dessus de ce bruit (0,4 à 1,5) |
| FairFace (origine, genre) | miroir de p03 : dérive 0,38 ; simple déformation : 0,78 | bruit ; et classer les utilisateurs par « origine » est interdit dans le produit (AI Act art. 5(1)(g), voir [07](07-faisabilite-licences-droit.md)) |
| genderage (âge) | de 5 à 63 ans pour la même adulte, de 38 à 63 ans pour une autre | ne jamais fonder une décision dessus |
| Seuil glintr100 « même personne » (0,44 ou 0,40) | les paires « authentiques » ne sont que des variantes d'une même photo (0,94–0,998), et il n'y a que 3 paires d'inconnus (−0,08 à −0,06) : n'importe quel seuil entre −0,06 et 0,94 les sépare | ne plus parler de « même » ou d'« autre personne » sans calibration sur de vraies paires |

Recommandation : retirer FairFace et genderage de toute logique de décision, et les remplacer par une colorimétrie robuste et un **contrôle visuel humain**.

---

## 5. Classement du vérificateur

| Rang | Approche | Réaliste | Progressive | Sans danger | Pourquoi |
|---|---|---|---|---|---|
| 1 | Expression contraire | oui | oui | oui | même personne, pas régulier, teint stable ; mais ni identité ni cheveux, tristesse inaccessible |
| 2 | Contraire d'état | oui | oui | sous conditions | effet fort ; âge automatique non fiable, âgisme, confusion avec le Mode 2 |
| 3 | Anti-visage contraint | en partie | après reparamétrage | réserves | pas perçu comme une autre personne ; normalise le nez ; licences non commerciales |
| 4 | Visage miroir | oui | oui | oui | trop faible |
| 5 | Visage opposé complet | non démontré | — | — | pas d'éditeur de cheveux |
| 6 | Anti-identité contrainte | — | non | **non** | filtre bruité, dérive déguisée — **exclue** |
| 7 | Anti-identité brute | oui | non | **non** | dérive de l'origine et du genre perçus — **exclue** |
| 8 | Anti-caricature géométrique | non | — | **non** | grotesque, humiliant — **exclue** |

Le vérificateur a aussi confirmé les citations scientifiques (section 1) et les conditions des serveurs gratuits (rapport [07](07-faisabilite-licences-droit.md)).

---

## 6. Définition recommandée : un « visage opposé » en couches

1. **Couche par défaut : l'expression contraire.**
   - Méthode : paires antagonistes (table 1.4) rendues par LivePortrait, intensité de 0 à 1 ; la personne reste la même.
   - Image à mi-chemin : A à mi-intensité, proche de l'expression neutre.
   - Progression : partir de la vraie photo A, avec un court fondu vers le rendu ; calculer quelques images clés, puis déformer et fondre entre elles comme en Mode 2. Ce dernier point est à confirmer sur cette définition.
   - Valence négative plafonnée : viser « calme, sérieux, pensif », jamais une grimace, des pleurs ou de la douleur.
2. **Option explicite : l'âge.**
   - Seulement à partir d'un **âge déclaré**, avec un écart plafonné à ±20 ans et un âge cible d'au moins 25 ans.
   - Rendu par FRAN en mode différentiel, calculé depuis A.
   - Prévoir des garde-fous contre l'âgisme et pour éviter de se confondre avec le Mode 2.
3. **Option explicite, plus tard : la coiffure contraire.**
   - Axes : longueur, raie, volume, frange. Jamais la texture ni la couleur naturelle.
   - Éditeur encore à trouver et à valider (qualité, teint, licence).
4. **L'identité « opposée » n'est jamais le défaut.**
   - Elle reste une option de recherche tant que le générateur fait dériver l'origine et le genre perçus.
   - L'antipode, la troncature ψ < 0 et l'anti-caricature sont exclus.
5. **Exclusions de principe** (rôle definir, confirmées par le vérificateur) :
   - négatif photographique ;
   - toute inversion du teint ou de l'origine perçue, et des traits qui y sont liés (largeur du nez, épaisseur des lèvres, pli de la paupière) ;
   - « contraire de la beauté » = laideur ;
   - rajeunissement vers une apparence mineure ;
   - inversion automatique du genre, qui risque de mégenrer des personnes trans ou non binaires et repose sur des stéréotypes ;
   - B = une autre personne réelle.
6. **Vocabulaire.** Présenter B comme « une autre version possible de vous », jamais comme « moins beau » ou « raté ».
7. **Où calculer.**
   - Le générateur LivePortrait **ne s'exécute pas dans le moteur de Safari** et prend 9 à 10 s par image dans Chrome.
   - Les images clés se calculent donc sur un ordinateur (Chrome) ou un serveur, avec consentement si les photos sortent ; l'iPhone joue ensuite la séquence.
   - Côté serveurs gratuits : jamais Colab, qui interdit les deepfakes ; ZeroGPU seulement après un portage en PyTorch ; Oracle Always Free pour du calcul ONNX sur CPU (temps non mesuré). Détails dans [07](07-faisabilite-licences-droit.md).
8. **Licences et droit.**
   - LivePortrait est sous MIT, mais sa détection InsightFace est à remplacer par MediaPipe.
   - FRAN pose une question de brevet.
   - L'option identité dépend d'ArcFace et d'hyperswap, réservés à la recherche.
   - B ressemble toujours à une personne réelle (A) : mention « Image modifiée par IA » et marquage obligatoires, et consentement de la personne filmée.

---

## 7. Questions ouvertes pour l'utilisateur

1. Le « contraire » doit-il porter sur **l'humeur et l'expression**, sur **l'âge**, ou sur **l'identité** (devenir quelqu'un d'autre) ?
2. Les **cheveux** sont-ils indispensables dès la première version ? Aucun outil testé ne les change.
3. Faut-il un **curseur d'intensité** de l'opposé ?
4. Le **genre** doit-il pouvoir faire partie de l'« opposé » ? Les rôles proposent de l'exclure du défaut, et au mieux d'en faire une option explicite et neutre plus tard.
5. Quand A a déjà une expression **neutre**, sa réflexion à travers le neutre ne change presque rien. Que montrer alors ? (Question ajoutée par le rédacteur.)
6. Est-il acceptable de **demander l'âge** à l'utilisateur ? Un visage jeune doit-il « vieillir » comme opposé ?
7. Est-il acceptable qu'en l'état, les images clés soient **calculées sur un ordinateur ou un serveur** plutôt que sur l'iPhone ?
8. Pour un visage âgé ou fermé, le « contraire d'état » ressemble au A′ du Mode 2 : faut-il bien distinguer les deux modes, et comment ?

---

## Sources

Rapports d'étude internes (JSON, restés dans le dossier de travail local) : `definir-oppose`, `sonde-oppose`, `critique-oppose`, `verif-faisabilite`.

Code d'étude publié, sans poids ni images : [`outils/generatif/oppose/`](outils/generatif/oppose/). Pour obtenir les modèles : annexe A du rapport [07](07-faisabilite-licences-droit.md).

Sources publiques citées :
- Leopold, O'Toole, Vetter & Blanz 2001, *Nature Neuroscience* 4:89-94 : https://doi.org/10.1038/82947
- Karras, Laine & Aila 2019, StyleGAN (annexe B) : https://arxiv.org/abs/1812.04948
- Blanz, O'Toole, Vetter & Wild 2000, *Perception* 29:885-891 : https://doi.org/10.1068/p2851
- Jiang, Blanz & O'Toole 2006, *Psychological Science* 17:493-500 : https://doi.org/10.1111/j.1467-9280.2006.01734.x
- Rhodes & Jeffery 2006, *Vision Research* 46:2977-2987 : https://doi.org/10.1016/j.visres.2006.03.002
- Skinner & Benton 2010, *Psychological Science* 21:1248-1253 : https://doi.org/10.1177/0956797610380702
- Terhörst et al. 2020, informations contenues dans les gabarits faciaux : https://arxiv.org/abs/2009.09918
- Valentine 1991 : https://doi.org/10.1080/14640749108400966 ; Langlois & Roggman 1990, *Psychological Science* 1:115-121
- Blanz & Vetter 1999, modèle 3D déformable (SIGGRAPH '99)
- Russell 1980 (circumplexe) ; Ekman & Friesen 1978 (FACS) ; Darwin 1872 (principe d'antithèse)
- MediaPipe Face Mesh, modèle canonique : https://mediapipe.readthedocs.io/en/latest/solutions/face_mesh.html
