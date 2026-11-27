# 04 — Mode 1 : changer le visage de A en B (« face swap »)

Étude du 27 novembre 2026. Point de départ : la branche `feat/adaptive-chin-transition-20261014` (morphing V20, commit `6dc9278`).
Rôles d'étude : outils (chaîne locale), veille (état de l'art), qualite (tests avec un vrai B), hybride (morph + swap).
Vérification adverse : verif-qualite.

Voir aussi : [01 — Diagnostic du morphing V20](01-diagnostic-morphing.md) · [02 — Prototypes et vérifications](02-prototypes-et-verifications.md) · [05 — Mode 2, embellissement](05-mode2-embellissement.md) · [06 — Visage opposé](06-visage-oppose.md) · [07 — Faisabilité, licences, droit](07-faisabilite-licences-droit.md)

**Statut des affirmations.** *Vérifié* : refait par le vérificateur avec le même résultat. *Corrigé* : le vérificateur a trouvé autre chose, et c'est sa version qui est donnée ici. *Non vérifié* : affirmation d'un seul rôle, non refaite.

---

## L'essentiel

- **Un « face swap » n'est pas un morphing.** Un réseau résume l'identité de B en 512 nombres, puis un générateur redessine *l'intérieur* du visage de A avec cette identité. La tête, les cheveux, l'expression, la pose et le fond restent ceux de A.
- **La chaîne locale fonctionne.** Elle tourne sur un Mac (Apple M3 Pro) avec ONNX Runtime, sans aucun envoi réseau. Le meilleur swapper testé est `hyperswap_1b_256` : 0,22 s par image (CoreML) à 0,31 s (CPU). Une séquence de 21 images prend environ 5 s (temps du rôle outils, *non vérifiés* par un tiers ; section 2.3).
- **Avec un vrai B, le centre du visage « devient B » pour les deux reconnaisseurs utilisés.** Mais l'expression, la pose, l'ovale, les cheveux et le teint restent ceux de A, et la dernière image n'est jamais la photo de B. Le second reconnaisseur (SFace, d'une autre famille) est plus réservé : 13 swaps sur 72 ressemblent encore à A au-dessus de son seuil (*Corrigé*).
- **Échec net quand B porte des lunettes** et que A a les yeux ouverts. Dès la moitié de la séquence apparaissent une monture fantôme en relief, une tache sombre sur le front, des dents dédoublées et un halo sous le menton (*Corrigé* : le rôle qualite jugeait le génératif réaliste partout).
- **L'interpolation d'identité ne progresse pas, elle bascule.** Selon le sens, de 29 % à 72 % du changement tombe dans un seul pas de 5 %. Le passage reste continu à un pas très fin, donc un reparamétrage est possible, mais il doit être calculé pour chaque couple et chaque sens.
- **Les deux hybrides morph + swap (H1, H2) ne sont pas à intégrer.** Leurs extrémités sont exactes, mais H1 recopie les fantômes du morph et floute le visage, et H2 bascule d'un coup.
- **Verdict du vérificateur : aucune approche testée ne réalise le Mode 1 avec un vrai B.** Il faudrait identité, expression et cheveux de B, une progression régulière et des images réalistes du début à la fin. Le morph « silhouette » reste la meilleure base, mais ce prototype n'a pas été vérifié indépendamment.
- **La nouvelle définition (B = visage opposé de A, décision du 27/11/2026) change le problème.** Il n'y a plus de photo B à rejoindre ; la couche recommandée par défaut (l'expression contraire) n'utilise pas de swapper. Voir la section 7 et le rapport [06](06-visage-oppose.md).
- **La chaîne de swap n'est pas publiable en l'état.** Ses poids sont réservés à la recherche non commerciale (InsightFace) ou n'ont aucun texte de licence (HyperSwap). Voir [07](07-faisabilite-licences-droit.md).

Les images générées pendant ces études (swaps, planches, recadrages) sont **restées dans le dossier de travail local** et ne sont pas publiées. Seuls les trois portraits anonymes sous licence Creative Commons du banc public ont servi : p03 (rire), p04 (sourcils froncés, lunettes, piercing) et p05 (yeux fermés, tête penchée). **p01 et p02**, portraits officiels de personnalités politiques, **ont été exclus de tous les essais génératifs** : aucun swap ni aucun rendu n'a été produit à partir d'eux.

---

## Repères de lecture

| Terme | Sens dans ce rapport |
|---|---|
| A, B, t | A = visage capté, B = visage visé ; t va de 0 (A) à 1 (B). |
| Cosinus d'identité | Un reconnaisseur facial transforme un visage en vecteur ; le cosinus entre deux vecteurs vaut près de 1 pour la même photo et autour de 0 (ou moins) pour deux personnes différentes. |
| glintr100 | Reconnaisseur d'InsightFace (ResNet-100) utilisé comme juge. Il ne guide aucun swap, mais il est de la même famille ArcFace que l'encodeur des swappers : ses scores sont un peu optimistes. |
| SFace | Second juge, d'une autre famille (OpenCV Zoo, MobileFaceNet, licence Apache-2.0), ajouté par le vérificateur. Seuil officiel « même personne » : 0,363. |
| slerp | Interpolation « sphérique » entre deux vecteurs d'identité, qui garde un vecteur de longueur 1. |
| Niveaux | Écarts de pixels sur l'échelle 0–255. |
| PSNR | Ressemblance entre deux images, en dB : au-delà de 40 dB, presque identiques ; vers 30 dB, différences visibles au zoom. |
| Blendshapes | 52 coefficients d'expression (sourire, clignement, mâchoire ouverte…) que MediaPipe, déjà utilisé par l'appli, calcule pour chaque visage. |

Calibration sur le banc (glintr100) : variantes d'une même photo ≥ 0,865 (médiane 0,959) ; personnes différentes ≤ 0,002 (médiane −0,06).
Le seuil « même personne » de 0,40 est une **convention**, pas une calibration : le banc ne contient aucune paire « même personne, autre photo » (*Corrigé*).

---

## 1. Ce qu'est un face swap, et ce qu'il n'est pas

### 1.1 Principe

1. Un détecteur trouve le visage et 5 points (yeux, nez, coins de la bouche).
2. Le visage est recadré et aligné sur un gabarit : un carré de 128 ou 256 px selon le modèle.
3. Un encodeur de reconnaissance (ArcFace) résume l'identité de la photo B en un vecteur de 512 nombres.
4. Un générateur redessine le carré aligné de A avec l'identité de B.
5. Le résultat est recollé dans l'image de A avec un masque « boîte » adouci.

Une seule photo par personne suffit : aucun scan multi-vues n'est nécessaire.
Selon la veille, les outils et applis grand public de « changement de visage » reposent très probablement sur ce principe (Deep-Live-Cam, FaceFusion, Picsi.ai, applis mobiles) ; certains éditeurs en ligne (« Nano Banana » de Gemini, Qwen-Image-Edit, FLUX Kontext) régénèrent au contraire toute l'image par diffusion. Ce panorama n'a pas été revérifié.

### 1.2 Ce que le swap fait et ne fait pas

| Le swap fait | Le swap ne fait pas |
|---|---|
| Change la forme apparente des yeux, du nez, des lèvres et des pommettes, le grain de peau, la couleur des lèvres et l'âge apparent du centre du visage. | Changer l'expression, la pose, l'ovale, la mâchoire, les cheveux, les oreilles, le cou ou le fond. |
| Donne une image nette et cohérente à chaque position (avec réserves, section 3.4). | Interpoler la géométrie comme un morph : la tête reste celle de A. |
| Fonctionne avec une seule photo de B. | Rendre exactement la photo A à t = 0 : `swap(A, identité de A)` resynthétise le visage (PSNR de 30 à 34 dB dans le masque, *Vérifié*). Il faut afficher la vraie photo aux extrémités. |
| Laisse les pixels hors du masque intacts. | Atteindre la photo B à t = 1 : l'image finale est « la tête de A avec les traits de B ». |

### 1.3 Morphing génératif

Des méthodes de morphing par diffusion existent (FreeMorph ICCV 2025, DiffMorpher CVPR 2024, Arc2Face et Arc2Morph).
Elles donnent un excellent rendu, mais demandent un GPU de serveur, n'approchent les extrémités que par inversion et ne tournent ni dans un navigateur ni sur iPhone.
Elles ne servent ici que de référence qualitative (veille, non revérifié).

---

## 2. La chaîne locale testée

### 2.1 Environnement

- Mac Apple M3 Pro (18 Go), Python 3.12, ONNX Runtime 1.32 avec les fournisseurs CPU et CoreML. Le fournisseur `AzureExecutionProvider`, qui calcule à distance, n'a **jamais** été utilisé.
- 7 téléchargements officiels pour la chaîne de swap (2,09 Go au total) : des modèles ONNX uniquement, sans aucun fichier « pickle » ni code téléchargé exécuté. Les empreintes SHA-256 sont identiques à celles publiées par Hugging Face (l'archive d'InsightFace n'en publie pas).
- La bibliothèque d'étude (`faceswap.py` : détection, alignement, encodage, slerp, swap, restauration GFPGAN, score d'identité) passe ses 10 tests. Une copie nettoyée, sans poids ni images, est publiée dans [`outils/generatif/lib/`](outils/generatif/lib/).
- Les poids ne sont pas dans ce dépôt. Les sources officielles et les empreintes figurent dans l'annexe du rapport [07](07-faisabilite-licences-droit.md).

### 2.2 Modèles

| Modèle | Rôle | Entrée | Taille | Licence des poids (vérifiée, voir 07) | CoreML |
|---|---|---|---|---|---|
| `scrfd_10g` | détecteur + 5 points | 640² | 16,9 Mo | non commerciale (InsightFace) | oui |
| `arcface_w600k_r50` | encodeur d'identité des 3 swappers | 112² | 174,4 Mo | non commerciale (InsightFace) | oui |
| `glintr100` | juge d'identité (évaluation seulement) | 112² | 260,7 Mo | non commerciale (InsightFace) | oui |
| `hyperswap_1b_256` | **swapper retenu** (net, garde lunettes et paupières de A) | 256² | 402,7 Mo | « ResearchRAIL », sans texte publié | seulement en `CPUOnly` |
| `inswapper_128_fp16` | swapper de référence (flou) | 128² | 277,7 Mo | non commerciale (InsightFace) | oui |
| `ghost_1_256` | swapper (identité plus faible) | 256² | 514,9 Mo | Apache-2.0, mais dépend d'ArcFace | oui |
| `crossface_ghost` | convertisseur d'identité vers GHOST | 512 | 22,1 Mo | OpenRAIL-M (selon FaceFusion seulement) | oui |
| `gfpgan_1.4` | restauration du visage après swap | 512² | 340,3 Mo | Apache-2.0, sauf composants tiers | oui |
| SFace (verif-qualite) | second juge d'identité | 112² | 38,7 Mo | Apache-2.0 | non testé |

LivePortrait (licence MIT, rapport [05](05-mode2-embellissement.md)) a aussi servi à transférer l'expression de B, et MediaPipe Face Landmarker (Apache-2.0, le modèle de l'appli) à mesurer expression, forme et pose.

### 2.3 Temps mesurés (rôle outils, *non vérifié* par un tiers)

Machine partagée (charge 6 à 8), inférence seule, médiane de 5 appels sur des entrées réelles :

| Modèle | CPU | CoreML `CPUAndGPU` | CoreML `ALL` | Remarque |
|---|---|---|---|---|
| scrfd_10g (1 passe) | 0,117 s | 0,045 s | 0,051 s | scores identiques |
| arcface_w600k_r50 | 0,070 s | 0,014 s | 0,014 s | cosinus 1,000000 |
| glintr100 | 0,154 s | 0,016 s | 0,016 s | cosinus 1,000000 |
| hyperswap_1b_256 | 0,34 à 0,86 s (selon la charge) | **échec** | **échec** | `CPUOnly` : 0,204 s |
| inswapper_128_fp16 | 1,364 s | 0,078 s | 0,068 s | 17 fois plus rapide sous CoreML |
| ghost_1_256 | 0,169 s | 0,058 s | 0,073 s | identique |
| gfpgan_1.4 | 1,602 s | 0,179 s | 0,185 s | identique |

Appels complets (alignement, inférence, recollage) : swap hyperswap 0,31 s en CPU et **0,22 s** en CoreML ; avec GFPGAN, environ 1,7 s en CPU et 0,54 s en CoreML.
Une séquence A → B de 21 images coûte environ 5 s (11 s avec GFPGAN), plus environ 10 s de création des sessions CoreML au premier lancement.
La sortie CoreML est quasi identique à celle du CPU (écart moyen 0,09 niveau, maximum 4) et donne le même cosinus vers B (0,8011).
Les rôles suivants, qui tournaient sur une machine bien plus chargée, ont mesuré des temps jusqu'à trois fois plus longs : ces chiffres sont indicatifs.
Les temps dans un navigateur (Chrome et le moteur de Safari) ont, eux, été mesurés puis vérifiés : voir [07](07-faisabilite-licences-droit.md).

### 2.4 Particularités utiles aux développeurs

1. SCRFD rate les visages qui remplissent l'image (portraits « préparés » de 768 px, visage ≈ 75 % du cadre). La bibliothèque fait donc une seconde passe sur l'image entourée d'une marge noire de 30 %.
2. hyperswap échoue sous CoreML en `CPUAndGPU` et en `ALL` (478 nœuds sur 520 confiés à CoreML) et ne passe qu'en `CPUOnly`. Le commentaire du code d'étude attribuait à tort cet échec à inswapper ; il est corrigé dans la copie publiée.
3. GFPGAN fait dériver l'identité : le cosinus vers B baisse de 0,03 à 0,08 selon les rôles (glintr100), et de 0,03 à 0,04 avec SFace.
4. Plages d'entrée : inswapper attend [0, 1], hyperswap, ghost et GFPGAN [−1, 1]. Toujours alimenter les modèles par le nom de leurs entrées.

---

## 3. Qualité avec un vrai B

### 3.1 Protocole

- 6 paires ordonnées entre p03, p04 et p05 × 3 swappers × avec ou sans GFPGAN × 2 versions d'entrée (portrait préparé 768² ou JPG d'origine) = **72 images**.
- Jugement par glintr100, puis par SFace (vérificateur). Le vérificateur a recalculé les 72 scores glintr100 à 0,0000 près (*Vérifié*).
- Expression, forme et pose mesurées avec MediaPipe ; 22 recadrages à la résolution native examinés par le vérificateur.

### 3.2 Identité selon deux reconnaisseurs

| | glintr100 (rôle qualite) | SFace (vérificateur) |
|---|---|---|
| Famille | ArcFace / InsightFace, comme l'encodeur des swappers | MobileFaceNet, autre famille |
| Calibration sur le banc | variantes d'une photo ≥ 0,865 ; inconnus ≤ 0,002 | variantes ≥ 0,897 ; inconnus ≤ 0,138 ; seuil OpenCV 0,363 |
| Swaps vers B | 0,56–0,89 pour les 72 images ; hyperswap 0,78 en moyenne (0,74–0,84), inswapper 0,85, ghost 0,70 | tous au-dessus du seuil (≥ 0,44) ; moyenne inswapper 0,715, hyperswap 0,629, ghost 0,623 |
| Swaps vers A | ≤ 0,18 pour tous | **13 swaps sur 72 restent ≥ 0,363 vers A** (jusqu'à 0,452 avec GFPGAN) |
| Lecture | tous « deviennent B », sans atteindre la zone « même photo » | B est atteint, mais moins nettement : hyperswap n'est qu'à 0,64 du chemin inconnu → même photo, contre 0,82 pour glintr100 |

Conclusion : le classement inswapper > hyperswap ≥ ghost tient avec les deux juges, mais les scores de glintr100 sont **optimistes** (*Corrigé*).
Un score élevé ne veut pas dire une image réaliste : inswapper obtient le meilleur score en partie parce qu'il recopie des attributs de B, comme ses lunettes, en fantôme.

### 3.3 Ce qui reste de A, ce qui devient B (hyperswap sauf mention)

| Élément | Après le swap | Mesure |
|---|---|---|
| Expression | celle de A (35 cas sur 36) | écart de blendshapes 0,02–0,09 vers A contre 0,06–0,38 vers B ; à t = 1, le swap ne parcourt que −0,03 / 0,17 / 0,07 du chemin d'expression A → B (*Vérifié*) |
| Pose | celle de A | ≤ 5° vers A, jusqu'à 35° vers B |
| Ovale et mâchoire | ceux de A | écart de forme 0,010–0,054 vers A contre 0,029–0,169 vers B |
| Cheveux, frange | ceux de A, régénérés | 9–38 % des pixels de la zone modifiés (inswapper 29–67 %, ghost 36–85 %), jamais les cheveux de B |
| Teint, éclairage | ceux de A | ΔE76 vers A 0,4–4,2 (vers B 9–26) |
| Oreilles, cou, vêtements, fond | intacts | identiques au pixel hors du masque |
| Lunettes de A | gardées (hyperswap), floutées (inswapper), remplacées par une monture fine (ghost) | recadrages (*Vérifié*) |
| Piercing de A | effacé par hyperswap et inswapper, d'un coup vers t ≈ 0,84 | recadrages |
| Grain de beauté, rides | lissés ou effacés | recadrages |
| Centre du visage | **devient B** : yeux, nez, lèvres, pommettes, grain de peau, couleur des lèvres, âge apparent | cosinus de la section 3.2 |
| Lunettes de B | **fuient** : monture fantôme translucide (hyperswap, dès t ≈ 0,55), monture floue (inswapper, même sur des yeux fermés), lunettes fines (ghost) ; GFPGAN les rend nettes et invente donc des lunettes | recadrages (*Vérifié*) |

Défaut de recollage commun : un halo gris sous le menton et le long de la mâchoire, parce que le carré recollé déborde de la silhouette. Correction simple : intersecter le masque avec le masque de tête de l'appli.

### 3.4 L'échec avec des lunettes (*Corrigé*)

Le rôle qualite concluait qu'« à chaque position, le génératif donne une tête nette et cohérente ». Le vérificateur a infirmé cette conclusion.
Elle tient pour certaines paires : A = p04 et B = p05, A = p05 et B = p03, et même A = p05 (yeux fermés) avec B = p04 (lunettes) donnent des visages crédibles, à la peau lissée.
Elle ne tient plus quand **B porte des lunettes et que A a les yeux ouverts**. Avec A = p03 et B = p04, à 768 px, on voit dès t ≈ 0,5 :

- une monture fantôme, en relief ;
- une tache sombre sur le front et la tempe ;
- la marque cutanée de A à demi effacée ;
- des dents inférieures dédoublées ;
- un halo gris sous le menton.

Le swapper déduit des lunettes de l'identité de B : il les dessine sur un visage qui n'en porte pas.
Le banc ne compte qu'un seul porteur de lunettes ; ce défaut peut prendre d'autres formes sur de vrais utilisateurs.

### 3.5 Amener l'expression de B (LivePortrait avant le swap)

LivePortrait (rapport [05](05-mode2-embellissement.md)) déforme le visage de A vers l'expression et la pose de B, puis le swap applique l'identité. C'est l'ordre qui garde le mieux l'identité : 0,77–0,79 vers B, contre 0,63 dans l'ordre inverse.

- Expression : environ la moitié du chemin ou plus. Avec A = p03 et B = p04, le sourire passe de 0,97 à 0,15 (B : 0). Avec A = p04 et B = p05, le clignement passe de 0,03 à 0,36 (B : 0,58). La grimace de p05 n'apparaît jamais.
- Le vérificateur a confirmé ces valeurs, mais la réponse n'est pas linéaire : à t = 1, on parcourt 0,50 à 0,70 du chemin d'expression, et seulement 0,15 à 0,18 à t = 0,5.
- Pose : le lacet suit (−13,5° pour −17,5° chez B), le roulis non (3° pour 26,7°).
- Défauts relevés par le vérificateur : une bande grise rectangulaire au-dessus de la tête et le haut des cheveux coupé à l'horizontale ; la monture fantôme de p04 persiste.
- Cheveux, coupe, frange et contour de tête ne deviennent **jamais** ceux de B ; LivePortrait ne fait que déformer ceux de A.

### 3.6 Classement des swappers

| Swapper | Verdict (*Vérifié*) |
|---|---|
| `hyperswap_1b_256`, sans GFPGAN | Meilleur compromis : image nette, garde les yeux fermés, la bouche ouverte et les lunettes de A. Défauts : monture fantôme de B, halo sous le menton, piercing effacé. |
| `inswapper_128_fp16` | Identité la plus forte, mais image floue, cheveux du haut barbouillés, lunettes fantômes même sur des yeux fermés. À écarter. |
| `ghost_1_256` | Identité la plus faible, rouvre les yeux fermés, change la monture et la frange. À écarter. |
| GFPGAN 1.4 (après n'importe quel swap) | Plus net, mais perte d'identité, peau « plastique » et lunettes inventées. Déconseillé. |

---

## 4. Interpolation d'identité : la bascule et son reparamétrage

### 4.1 Ce qu'on attendait et ce qu'on obtient

Pour aller progressivement de A vers B, on swappe sur A une identité intermédiaire `e(t) = slerp(identité de A, identité de B, t)`.
On espérait une progression régulière. On obtient une image qui reste A, puis **bascule** vers B en un ou deux pas.
La littérature l'annonçait : l'espace d'ArcFace, entraîné à séparer les personnes, n'est pas lisse (Smooth-Swap, CVPR 2022, parle de « discrete jumps »).

Le vérificateur a ajouté les trois sens inverses aux trois sens du rôle qualite, et mesuré les six avec les deux juges. La progression est l'angle de l'image à A divisé par la somme de ses angles à A et à B, ramenée de 0 à 1 ; le pas est de 5 % :

| Sens A → B | Plus grand pas de 5 % (glintr100 / SFace) | Où | t pour 50 % du changement (g / s) | Vers B à t = 1 (g / s) | Vers A à t = 1 (g / s) |
|---|---|---|---|---|---|
| rire → froncé | 0,44 / 0,36 | t 0,40–0,45 | 0,461 / 0,476 | 0,74 / 0,53 | 0,08 / **0,38** |
| froncé → yeux fermés | **0,72** / 0,73 | t 0,80–0,85 | 0,827 / 0,827 | 0,76 / 0,62 | 0,10 / **0,37** |
| rire → yeux fermés | 0,39 / 0,41 | t 0,50–0,55 | 0,550 / 0,552 | 0,79 / 0,71 | 0,09 / 0,18 |
| froncé → rire | **0,68** / 0,82 | t 0,55–0,60 | 0,583 / 0,579 | 0,80 / 0,63 | 0,06 / 0,22 |
| yeux fermés → rire | 0,40 / 0,42 | t 0,60–0,65 | 0,627 / 0,628 | 0,84 / 0,76 | 0,02 / 0,15 |
| yeux fermés → froncé | 0,29 / 0,34 | t 0,30–0,35 | 0,466 / 0,448 | 0,74 / 0,52 | 0,06 / 0,28 |

En gras, à droite, les valeurs SFace au-dessus de son seuil « même personne » (0,363) : même à t = 1, SFace voit encore A.

Le rôle qualite écrivait que « 70 % du changement tombe dans un seul pas de 5 % ». Ce n'est vrai que pour **2 sens sur 6** (*Corrigé*) ; ailleurs, la part va de 29 % à 44 % (glintr100). Le mi-parcours se déplace de t ≈ 0,46 à t ≈ 0,83 selon le couple et le sens.

### 4.2 Le passage est continu : on peut reparamétrer

- Au pas de 0,01, puis de 0,001 dans le saut le plus raide (froncé → yeux fermés, t de 0,830 à 0,840), le cosinus vers A descend sans marche : de 0,74 à 0,45 (glintr100), de 0,81 à 0,63 (SFace). Les images intermédiaires sont crédibles et sans fantôme (*Vérifié*).
- Les deux cosinus sont monotones : aucun aller-retour.
- On peut donc remplacer t par s(t), choisi pour rendre la progression perçue régulière. Le rôle qualite a calculé, pour 25 / 50 / 75 % de progression perçue : t = 0,428 / 0,461 / 0,529 (rire → froncé) ; 0,809 / 0,827 / 0,844 (froncé → yeux fermés) ; 0,518 / 0,550 / 0,645 (rire → yeux fermés).
- Le coût : la fenêtre utile ne fait qu'environ 0,02 de t. Il faut une recherche par dichotomie, propre à chaque couple (A, B) **et** à chaque sens, soit 20 à 40 images d'essai et 2 à 3 fois plus d'inférence.

### 4.3 Alternative peu coûteuse : le fondu dans la même géométrie

Au lieu d'interpoler l'identité, on fond en pixels A et `swap(A, identité de B)`, qui ont la même géométrie.
La progression est régulière : cosinus vers B de 0,04 / 0,34 / 0,67 à 25 / 50 / 75 % (glintr100), confirmée par SFace.
Les fantômes, en revanche, ne sont pas « petits » comme annoncé (*Corrigé*) : marque cutanée de A à demi transparente, rangée de dents doublée, et, quand B porte des lunettes, monture fantôme et tache sur le front. À la fin, l'image est `swap(A, B)`, jamais la photo B.

### 4.4 Extrémités

`swap(A, identité de A)` n'est pas A : cosinus 0,98–0,99, mais PSNR de 30 à 34 dB dans le masque et jusqu'à 140 niveaux d'écart (peau lissée, frange régénérée, rides atténuées).
Il faut une rampe de fondu vers la vraie photo aux deux bouts.

---

## 5. Hybrides morph + swap (H1, H2)

### 5.1 Principe commun

Le morph V20 (ou un prototype) fournit à chaque position t une image M(t), dont la géométrie et les cheveux évoluent bien de A vers B.
On y recolle un visage régénéré, avec un poids g(t) nul à 0 et à 1 : `g(t) = smoothstep(min(t, 1 − t) / w)`, avec une rampe w = 20 % recommandée.
Le masque est intersecté avec la silhouette du morph, ce qui ramène le fond sali de 2 000 à 20 000 pixels par image à 0 à 4 pixels (*Vérifié*, avec des comptes un peu plus élevés que ceux annoncés).

Banc : 3 trajets indépendants à 768 px, 21 positions chacun (pas de 5 %). Le quatrième trajet annoncé, froncé → rire, n'est que le miroir exact du premier, par construction (*Corrigé*).
Le trajet rire → yeux fermés, refusé par la garde de V20, utilise le prototype « etape0 ».

### 5.2 Résultats

| | H1 « swap sur le morph » | H2 « double rendu » |
|---|---|---|
| Principe | swap de chaque image M(t) vers e(t) | les couches A et B, déformées vers la géométrie de M(t), sont swappées vers la **même** identité e(t), puis fondues |
| Extrémités | exactes, 0 niveau (*Vérifié*) | exactes, 0 niveau (*Vérifié*) |
| Identité | suit le morph (croisement A = B vers 0,44–0,53) ; le léger gain au milieu (0,42 contre 0,35) n'est pas confirmé par SFace (écart ≤ 0,02) | **bascule** en un pas : rire → froncé, entre 40 et 45 %, le cosinus vers A passe de 0,74 à 0,32 (SFace : de 0,73 à 0,54) |
| Biais | — | penche vers la personne à lunettes : croisement à 0,43 quand elle est B, à 0,57 quand elle est A (SFace : 0,46 / 0,54) |
| Fantômes | recopiés : lunettes en filigrane, marque de A, double paupière | une seule personne au milieu pour rire → froncé ; mais la monture de A reste translucide à 50 et 75 % pour froncé → yeux fermés (*Corrigé*) |
| Netteté à 50 % | perte réelle, exagérée par la mesure d'origine (÷6 à ÷11) : ÷1,6 à ÷1,8 en bande fine, ÷1,2 en bande moyenne (*Corrigé*) | en général encore plus floue (3 cas sur 4) |
| Coût CPU | 0,76–0,91 s par image (21 images ≈ 20 s) | 1,4–1,8 s par image (deux swaps) |

Verdict partagé par le rôle hybride et le vérificateur : **n'intégrer ni H1 ni H2 tels quels**.
H1 respecte le contrat (extrémités exactes, identité progressive, aucune marche) mais n'apporte presque rien pour son coût. H2 donne de belles images au milieu mais casse la progression.

### 5.3 Comparaison avec le morph

À 25 / 50 / 75 %, pour froncé → yeux fermés, le cosinus glintr100 (vers A / vers B) vaut :

| Méthode | 25 % | 50 % | 75 % | 100 % |
|---|---|---|---|---|
| Morph V20 2D | 0,73 / 0,16 | 0,35 / 0,53 | 0,01 / 0,83 | photo B exacte (0,998) |
| Swap seul (slerp) | 0,98 / −0,05 | 0,98 / −0,04 | 0,97 / −0,01 | « A avec les traits de B » (0,74–0,79) |

Le morph progresse régulièrement en identité et retombe exactement sur la photo B, mais au milieu ses images sont des doubles expositions : lunettes translucides, deux coiffures superposées, plaques grises, dents fantômes (*Vérifié*).
Le swap donne une tête nette à chaque position, sauf dans le cas des lunettes de B, mais c'est toujours la tête de A, et l'identité ne bouge pas avant la bascule.

---

## 6. Verdict du vérificateur et classement

> **Aucune approche testée ne remplit le Mode 1** : transformer progressivement A en B (identité, expression **et** cheveux) avec des images réalistes du début à la fin. Les choix réels sont : (a) le morph, complet mais avec une double exposition au milieu ; (b) un visage génératif crédible sur la tête de A, qui ne devient jamais B ; (c) un hybride encore à construire. — verif-qualite

| Rang | Approche | Pourquoi |
|---|---|---|
| 1 | Morph prototype « silhouette » 2D, avec la garde « etape0 » pour les paires refusées par V20 | Seule approche qui fait toute la transformation (identité, expression, cheveux), avec des extrémités exactes. Double exposition au milieu. Meilleure base, pas une solution. **Ces deux prototypes n'ont pas été vérifiés indépendamment** (limite d'usage) : leurs rendus n'ont servi ici que de comparaison. |
| 2 | Morph V20 2D actuel | Intérieur du visage identique au prototype ; garde le rideau gris et refuse la paire rire → yeux fermés. |
| 3 | H1 (swap sur le morph) | Contrat respecté, mais fantômes recopiés et visage lissé ; aucun gain net. |
| 4 | H2 (double rendu) | Images du milieu les plus « une seule personne », mais bascule d'identité et biais vers les lunettes. |
| 5 | LivePortrait puis swap, sur la tête de A | Visage crédible mais lissé ; expression de B à 50–70 % ; jamais les cheveux de B ; bande grise au recollage. |
| 6 | Swap reparamétré, ou fondu dans la même géométrie | Progression régulière, mais tête, cheveux et expression de A ; jamais la photo B. |
| 7 | Morph V20 « surface 3D » | Sans cheveux ni oreilles, superposition intérieure ; vérifié sur une vignette seulement. |
| 8 | Swap brut avec slerp | Bascule, extrémités inexactes, artefacts liés aux lunettes de B. |
| 9 | inswapper, ghost, toute variante avec GFPGAN | Flou, yeux rouverts, lunettes inventées, peau plastique. |

Les prototypes de morph cités correspondent aux branches `feat/morph-sdf-silhouette-20261127` et `feat/morph-etape0-20261127`, poussées avec cette documentation (détails dans le rapport [02](02-prototypes-et-verifications.md)).

Le seul essai que le vérificateur jugeait encore utile pour un vrai B : H2 avec une identité calibrée par couple et par sens, des accessoires traités explicitement (lunettes retirées ou ajoutées sur une seule couche), le masque ∩ silhouette et un swap en plus haute résolution. Il n'a pas été mené. La chaîne « identité reparamétrée + LivePortrait + morph court vers la photo B » proposée par le rôle qualite n'a jamais été testée de bout en bout (*Non vérifié*).

---

## 7. Ce que change la nouvelle définition (B = visage opposé de A)

Décision de l'utilisateur du 27/11/2026 : en Mode 1, A (le visage capté par la caméra) se transforme progressivement en **B = le « visage opposé » de A**. La définition exacte sera affinée plus tard ; le rapport [06](06-visage-oppose.md) propose une définition en couches.
Conséquences pour les résultats de ce rapport (synthèse du rédacteur, à partir des mesures citées) :

| Question | Avec un vrai B (ce rapport) | Avec B = opposé de A |
|---|---|---|
| Image d'arrivée | la photo B, jamais atteinte par le swap | une image **générée à partir de A** : plus de photo B à rejoindre, mais t = 0 doit rester la photo A exacte (rampe de fondu) |
| Cheveux et contour de B | blocage principal : aucun modèle ne les transfère | plus de coiffure cible à atteindre ; une « coiffure contraire » demanderait un éditeur de cheveux, qui n'existe pas dans la chaîne |
| Fuite des lunettes de B | défaut majeur | disparaît (pas de photo B), mais les générateurs abîment encore les accessoires de A (piercing effacé, monture cintrée) |
| Bascule d'identité | reparamétrage par couple et par sens | **inchangée** pour toute définition qui change l'identité ; de plus, ce générateur fait alors dériver l'origine et le genre perçus (voir 06) |
| Outil principal | swapper + ArcFace (licences non commerciales) | la couche par défaut recommandée (expression contraire) utilise LivePortrait (MIT), **sans swapper ni ArcFace** ; la détection d'InsightFace est à remplacer par MediaPipe |
| Interpolation | morph entre deux personnes : double exposition | images clés de la même personne, puis déformation et fondu, comme en Mode 2 (régulier, sans fantôme visible, rapport [05](05-mode2-embellissement.md)) ; à confirmer pour l'expression contraire |
| Consentement | celui de A **et** de B | celui de A ; B ressemble toujours à une personne réelle (A) : étiquetage « image modifiée par IA » obligatoire |
| Où calculer | swap rapide dans Chrome, impossible en mémoire sur iPhone | le générateur LivePortrait **ne s'exécute pas** dans le moteur de Safari et prend 9 à 10 s par image dans Chrome : images clés calculées sur un ordinateur ou un serveur, lecture sur l'iPhone (rapport [07](07-faisabilite-licences-droit.md)) |

Ce que ce rapport garde comme valeur : la mesure de l'identité (deux juges, pièges de calibration), le comportement de bascule, les règles de recollage (masque ∩ silhouette, rampes aux extrémités) et, si un vrai B revient un jour (par exemple deux personnes présentes et consentantes), l'ensemble des résultats ci-dessus.

---

## 8. Ce qui a été vérifié, et ce qui ne l'a pas été

**Vérifié par verif-qualite** : les 72 scores glintr100 (recalculés à l'identique) ; le fait que le swap ne remplace que l'intérieur du visage ; le classement des swappers ; la bascule (dans les 6 sens, avec deux juges) et sa continuité au pas de 0,001 ; l'écart entre `swap(A, A)` et la photo A ; le transfert partiel d'expression par LivePortrait ; les extrémités exactes de H1 et H2 ; la bascule de H2 ; l'effet du masque ∩ silhouette ; le caractère non réaliste des images intermédiaires du morph.

**Corrigé par verif-qualite** : l'indépendance des scores (glintr100 optimiste, 13 swaps sur 72 encore « A » pour SFace) ; le seuil 0,40 (convention) ; « 70 % en un pas » (2 sens sur 6) ; le réalisme du génératif (échec quand B porte des lunettes) ; les fantômes du fondu ; la netteté de H1 (÷1,6 à ÷1,8 et non ÷6 à ÷11) ; « une seule personne » dans H2 (pas toujours) ; le quatrième cas hybride (miroir du premier).

**Non vérifié** : les temps CPU et CoreML du rôle outils ; la chaîne hybride recommandée par le rôle qualite ; le panorama des outils grand public ; les prototypes de morph « silhouette » et « etape0 » (aucune vérification indépendante, faute de quota d'usage).

**Limites du banc** : 3 identités, une photo chacune, un seul porteur de lunettes, des portraits préparés au lieu d'images de caméra, aucune autre tranche d'âge ni origine ; machine partagée très chargée. Les seuils de bascule et les défauts liés aux accessoires peuvent changer sur de vrais utilisateurs.
Le harnais du rôle hybride a recopié les portraits préparés des cinq portraits du banc, p01 et p02 compris (copies identiques, même empreinte), sans aucun rendu ni swap à partir d'eux.

---

## Sources

Rapports d'étude internes (JSON, restés dans le dossier de travail local) : `outils`, `veille`, `qualite`, `hybride`, `verif-qualite`, ainsi que le registre des modèles `MODELS.md`.

Code d'étude publié, sans poids ni images : [`outils/generatif/lib/`](outils/generatif/lib/) (chaîne de swap) et [`outils/generatif/banc-coreml/`](outils/generatif/banc-coreml/) (mesures CPU et CoreML). Pour obtenir les modèles : annexe A du rapport [07](07-faisabilite-licences-droit.md).

Sources publiques citées :
- Smooth-Swap (CVPR 2022) : https://arxiv.org/abs/2112.05907
- Licences des modèles FaceFusion : https://docs.facefusion.io/introduction/licenses
- InsightFace (section License) : https://github.com/deepinsight/insightface
- Modèles ONNX de FaceFusion : https://huggingface.co/facefusion
- SFace (OpenCV Zoo) : https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface
- LivePortrait : https://arxiv.org/abs/2407.03168
- FreeMorph (ICCV 2025) : https://arxiv.org/abs/2507.01953 ; Arc2Face : https://arxiv.org/abs/2403.11641
