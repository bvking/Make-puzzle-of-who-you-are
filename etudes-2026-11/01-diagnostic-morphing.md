# Diagnostic du morphing A → B (V20)

Version analysée : branche `feat/adaptive-chin-transition-20261014`, commit `6dc9278`, appelée « V20 » ci-dessous. Analyse du 26 novembre 2026, mise en forme le 27 novembre 2026.

Documents liés : [02 · Prototypes et vérifications](02-prototypes-et-verifications.md) · [03 · État de l'art](03-etat-de-l-art.md) · [lexique](#lexique) en fin de page.

## L'essentiel

- **La géométrie n'est pas le problème principal.** Les repères arrivent exactement sur A et sur B, le trajet ne crée aucun repli et le parcours inverse est symétrique à 1/255 près.
- **Cinq défauts empêchent « A devient B naturellement »**, du plus grave au moins grave :
  1. la tête, hors de l'ovale du visage, n'a pas de représentation propre. En 2D, 2,6 à 7,3 % de l'image n'est couverte que par une seule tête, d'où une double tête grise. En 3D, on voit un masque qui flotte ([C1](#c1)) ;
  2. toutes les textures suivent un seul fondu. Au milieu, le visage est voilé et doublé : sa netteté à 50 % vaut 0,60 de celle des photos en 2D et 0,61 en 3D ([C2](#c2), [C7](#c7)) ;
  3. dents, iris, lunettes et frange sont étirés et fondus comme de la peau. Par exemple, quand la bouche se ferme, les dents de A pèsent encore 0,68 à 95 % ([C3](#c3), [C4](#c4)) ;
  4. aucune source n'est pondérée par sa visibilité : déchirures en 2D, traînées en 3D ([C5](#c5)) ;
  5. la garde « replis » mesure la pose des photos, pas le morphing. Elle a refusé à tort une paire sur dix ([C6](#c6)).
- Dans le visage, les moteurs 2D et 3D produisent presque la même image : l'écart moyen va de 0,6 à 2,2/255 sur les paires de face. La V20 apporte la profondeur et la rotation, pas une meilleure correspondance entre A et B.
- **15 causes racines** (C1 à C15) sont identifiées, chiffrées et rattachées au code. Six prototypes y répondent : voir [02](02-prototypes-et-verifications.md).
- **Limites.** Le banc ne compte que 5 portraits publics. Il n'y a eu aucun essai sur Safari ni sur iPhone, et aucun jugement humain. C9, C10, C12, C13 et C14 n'ont pas été recontrôlés par la synthèse.

<a id="banc"></a>
## Comment ce diagnostic a été établi

**Banc.** Cinq portraits publics, déjà présents dans la branche V20 du dépôt sous `Taquin deux visages interpolés/qa/internet-five/`. Ils viennent de Wikimedia Commons ; crédits et licences sont dans `ATTRIBUTION.md`.

| Fichier | Étiquette du banc | Abréviation | Particularité |
| --- | --- | --- | --- |
| `p01.jpg` | closed-mouth | cm | bouche fermée |
| `p02.jpg` | teeth-smile | ts | sourire avec dents |
| `p03.jpg` | open-laugh | ol | rire bouche ouverte |
| `p04.jpg` | brow-frown | bf | sourcils froncés, lunettes, piercing |
| `p05.jpg` | closed-eyes | ce | paupières fermées, tête tournée d'environ 24° |

p01 et p02 sont des portraits officiels de personnalités politiques. Ils ne servent qu'à ce banc de morphing, publié avec la V20, et ont été exclus de tous les essais génératifs.

Une paire s'écrit A→B ; par exemple, ts→bf va de teeth-smile à brow-frown. Les 5 portraits forment 10 paires. La V20 en accepte 9 et refuse open-laugh → closed-eyes.

**Rendus.**
- Un harnais Chrome sans écran (Chrome 158, WebGL ANGLE Metal, Apple M3 Pro) appelle les vrais points d'entrée de la page. Il a produit 421 rendus déterministes : 393 valides et 28 « hors garde », c'est-à-dire la paire refusée rendue quand même et marquée non valide.
- Positions rendues : 0, 10, 25, 40, 50, 60, 75, 90 et 100 %, plus des séquences denses au pas de 5 %, le sens inverse, une rotation de 20° en lacet et 10° en tangage, et la résolution native de 768 px.
- Trois moteurs : Morphing complet 2D (WebGL), Surface 3D « Photos projetées » et Surface 3D « Argile ».
- Un sous-ensemble relancé a donné 177 fichiers sur 177 identiques au pixel près, avec le même Chrome et le même GPU.

**Analyses.**
- Six analyses ont été fusionnées : géométrie, texture, Surface 3D, historique QA, inspections visuelles 3D et 2D.
- La synthèse a recontrôlé elle-même C1 à C8, C11 et C15 dans le code et sur des recadrages. Les autres causes reposent sur les analyses d'origine.
- Conventions :
  - **Mesuré** : chiffre reproductible ;
  - **Vu** : constat sur les rendus ;
  - **Hypothèse** : non démontré.

**Références de code.** Elles renvoient aux fichiers du dossier `Taquin deux visages interpolés/` au commit `6dc9278`. « html » désigne `v15-multiview.html` et « renderer » `face-surface3d-renderer.mjs`.

**Ce qui n'est pas publié.** Les rendus, planches et recadrages (images de visages) et les scripts de mesure des analyses sont restés dans le dossier de travail local. Le harnais de rendu est publié, sans aucun rendu, dans [`outils/banc-rendu/`](outils/banc-rendu/). Seuls les cinq portraits publics ont servi ; les jeux privés n'ont pas été consultés.

## 1. Verdict

### Ce qui fonctionne déjà

- Les extrémités 2D sont exactes.
- Le trajet ne crée aucun repli : flipArea est identique avec 1, 32 ou 256 échantillons sur les 10 paires (recontrôlé).
- Le parcours inverse est symétrique à 1/255.
- Les séquences denses n'ont pas d'à-coup de mouvement : le rapport entre pas maximal et pas médian va de 1,25 à 1,38 en 3D.

### Ce qui empêche « A devient B naturellement »

Par ordre d'impact :

1. la tête hors de l'ovale n'a pas de représentation : double tête grise en 2D, masque flottant en 3D ([C1](#c1)) ;
2. toutes les textures suivent un seul fondu t, sans correspondance des détails : le visage est voilé et doublé au milieu ([C2](#c2)) ;
3. les dents, iris, lunettes et frange, qui devraient être révélés ou cachés, sont étirés et fondus comme de la peau ([C3](#c3), [C4](#c4)) ;
4. aucune source n'est pondérée par sa visibilité : déchirures en 2D, traînées et taches en 3D ([C5](#c5)) ;
5. la garde de « replis » mesure la pose des photos, pas le morphing ([C6](#c6)).

Dans le visage, le 2D et la 3D produisent presque la même image (écart moyen de 0,6 à 2,2/255 sur les paires de face). La V20 apporte le tampon de profondeur et la rotation, pas une meilleure correspondance.

## 2. Les 15 causes en un tableau

| Cause | Problème | Gravité | Confiance | Chiffre clé | Suite donnée (voir [02](02-prototypes-et-verifications.md)) |
| --- | --- | --- | --- | --- | --- |
| [C1](#c1) | Tête et silhouette sans représentation propre | bloquant | élevée | 2,6–7,3 % de l'image couverte par une seule tête (2D) | prototype silhouette (non vérifié indépendamment) |
| [C2](#c2) | Un seul fondu pour toutes les textures | majeur | élevée | netteté à 50 % : 0,60 (2D), 0,61 (3D) | prototype fondu (vérifié) |
| [C3](#c3) | Intérieur de bouche étiré | majeur | élevée | dents de B à 0,68 dès 5 % ; dents de A encore à 0,68 à 95 % | prototype bouche-yeux (vérifié, à retravailler) |
| [C4](#c4) | Yeux, lunettes, frange traités comme de la peau | majeur | élevée | monture à 0,14/0,31/0,55 de son contraste à 25/50/75 % | prototypes bouche-yeux et accessoires (vérifiés) |
| [C5](#c5) | Aucune visibilité par source, pas de profondeur en 2D | majeur | élevée | 137–280 px de pli à 384 px (paires closed-eyes) | prototype visibilite-pose (vérifié) |
| [C6](#c6) | La garde « replis » mesure la pose des photos | majeur | élevée | 93–100 % de l'aire « retournée » = auto-occultation | prototype etape0 (non vérifié indépendamment) |
| [C7](#c7) | Mélange en lumière linéaire | majeur | élevée | cheveux noirs : L* 6,4 → 29 dès 5 % (11 en sRGB) | prototype fondu (vérifié) |
| [C8](#c8) | Bug : cavité 3D décalée aux extrémités | majeur | élevée | 11,55 px (open-laugh), 5,27 px (teeth-smile) | prototype etape0 (non vérifié indépendamment) |
| [C9](#c9) | Éclairages fondus tels quels | majeur | moyenne | 11–26 L* RMS d'écart ; lumières opposées sur 4 paires | non résolu |
| [C10](#c10) | Pose et expression non modélisées | majeur | moyenne | tangage du repère 13–26° ; « −44° » affiché pour ≈ 24° | prototype visibilite-pose (vérifié) |
| [C11](#c11) | Présentation : on ne voit jamais A ni B | majeur | élevée | animation 5–95 % ; ouverture en argile | prototype etape0 (non vérifié indépendamment) |
| [C12](#c12) | QA aveugle aux défauts dominants | majeur | élevée | aucun essai Safari/iPhone des moteurs V17–V20 | en partie (tests figés dans etape0) |
| [C13](#c13) | Détourage grossier, cadrage serré | mineur | moyenne | 5 portraits sur 5 touchent le haut du cadre | non traité |
| [C14](#c14) | Rendu : mipmaps, précision, orientation | mineur | moyenne | netteté 0,36–0,85 juste après 0 % (768 px) | prototype etape0, en partie (non vérifié indépendamment) |
| [C15](#c15) | Régularisation MLS inopérante | mineur | élevée | intensité réelle 0,00034–0,175 au lieu de 0,35 | prototype etape0 : MLS désactivée (non vérifié indépendamment) |

## 3. Détail des causes

Les « prototypes hors ligne » cités ici ont été faits pendant le diagnostic, hors de la page, sur des rendus 8 bits. Les prototypes intégrés au moteur, mesurés et parfois vérifiés ensuite, sont décrits dans [02](02-prototypes-et-verifications.md). Leurs chiffres diffèrent.

<a id="c1"></a>
### C1 — Tête et silhouette sans représentation propre

Bloquant · confiance élevée · recontrôlé par la synthèse.

- **Mesuré.**
  - En 2D, à 25, 50 et 75 %, 2,6 à 7,3 % de l'image n'est couverte que par une seule tête (médiane 4,9 % à 50 %). Il en résulte 5 à 7 % de gris clair, contre 0,07 à 0,18 % en 3D.
  - Les portraits préparés ont un alpha de 255 partout (recontrôlé) : le poids `a.a` des shaders vaut donc toujours 1.
  - L'anneau de tête détecté n'est jamais appliqué à 100 % : son intensité vaut 0,75 sur 6 paires et 0,5 sur les paires closed-eyes. La sélection exige en effet flipArea ≤ 1e-10.
  - En 3D, la surface ne couvre que 51 à 61 % de la tête détourée.
- **Vu.**
  - En 2D, les cheveux noirs de A forment un rideau gris dès 10 %. Les oreilles et la branche de lunettes de B apparaissent en fantôme. Le halo est encore visible à 90 %, et une bande grise passe sous le menton.
  - En 3D, le masque est coupé net et la frange coupée « au bol ».
- **Cause.**
  - `compositePortraitOnWhite` aplatit le détourage sur un blanc opaque avant le morphing (portrait-matte.mjs:183-195). Là où une seule tête existe, l'autre source fournit du blanc, fondu avec t.
  - Hors de l'ovale, la seule correspondance est un anneau de 36 rayons. Au moindre quadrilatère fautif, il est mélangé globalement avec un anneau générique (html:764-790).
  - La surface 3D ne contient que les repères et la cavité (face-surface3d.mjs:70-96).
- **Prototype hors ligne.** Silhouette interpolée par distances signées : gris clair de 0,1 à 0,6 % de l'image au lieu de 0,7 à 6,8 %, sans pixel semi-transparent. Il reste un liseré sombre irrégulier, dû à l'alpha déduit par seuil. Hypothèse : le gain tiendra avec l'alpha réel.
- **Déjà connu ?** En partie : les liserés et la surface 3D sans cheveux étaient signalés. L'alpha aplati et l'anneau jamais appliqué à 100 % ne l'étaient pas. Le README du banc affirmait au contraire que la silhouette commune évite deux têtes, ce qui n'est vrai que pour le banc 3D.
- **Suite.** Prototype [silhouette](02-prototypes-et-verifications.md#silhouette). Non vérifié indépendamment.

<a id="c2"></a>
### C2 — Un seul fondu global pour toutes les textures

Majeur · confiance élevée · recontrôlé.

- **Mesuré.**
  - Netteté du visage à 50 %, rapportée aux extrémités sur le même masque : 0,60 en 2D et 0,61 en 3D (médianes sur 9 paires). C'est le niveau attendu (≈ 0,5) pour des détails sans correspondance.
  - Corrélation des détails fins entre A et B : de −0,005 à 0,04, c'est-à-dire aucune.
  - 39 % des arêtes fortes du visage et 54 % de celles des sourcils n'ont aucun correspondant à moins de 6 px.
  - Le contraste d'ombrage tombe à 0,73 de celui des extrémités.
- **Vu.** L'arc fin du sourcil de B passe au-dessus du sourcil clair de A, et les rides de A apparaissent sur la peau de B, à l'identique en 2D et en 3D.
- **Cause.**
  - `textureMix:t` s'applique partout (full-face-morph.mjs:245 ; face-surface3d.mjs:144), avec le même poids à toutes les fréquences (html:1150 ; renderer:63-71).
  - La correspondance s'arrête aux 478 repères : poils, plis et rides ne sont pas alignés. Leurs détails décorrélés s'additionnent donc à demi-contraste, avec une variance de (1−t)² + t², soit 0,5 au milieu.
  - La fusion multirésolution prévue au §4 de MORPHING_METHODS.md n'existe pas : le code n'a ni pyramide, ni Poisson, ni flux optique.
- **Prototypes hors ligne.**
  - Fondu à deux bandes : la basse fréquence est ramenée vers une lumière commune, et les détails sont mélangés à variance conservée. Résultat : netteté de 1,0 à 1,22, extrémités à 1/255 près au plus, pas maximal inchangé (1,73 contre 1,67).
  - Flux optique DIS générique : aucun gain, et des sourcils dégradés.
- **Hypothèse.** Un rapport supérieur à 1 peut signaler une accentuation excessive. À juger à l'œil.
- **Suite.** Prototype [fondu](02-prototypes-et-verifications.md#fondu). Vérifié : 0,60 → 0,79 en 2D avec le réglage par défaut.

<a id="c3"></a>
### C3 — Intérieur de bouche étiré au lieu d'être révélé

Majeur · confiance élevée · recontrôlé.

- **Mesuré.**
  - Quand la bouche s'ouvre, la dentition de B pèse 0,29 à 1 %, 0,68 à 5 %, 0,82 à 10 % et 0,93 à 25 %.
  - Quand elle se ferme, les dents de A pèsent encore 0,82 à 90 % et 0,68 à 95 %.
  - Les dents sont écrasées verticalement : environ 0,04 de leur hauteur à 5 %, puis 0,22 à 0,25 à 25 %.
  - Entre deux bouches ouvertes, le mélange suit t. Les deux dentitions ne se recouvrent qu'à 45 % (IoU) et sont décalées de 11,3 px.
- **Vu.** De 5 à 15 %, une « fermeture éclair » de dents miniatures. Puis, jusqu'à 95 %, un fil blanc des dents de A entre les lèvres de B.
- **Cause.**
  - La cavité est une bande `contourStrip` de 20 triangles tendue entre les lèvres internes : la texture suit l'ouverture au lieu d'être découverte (full-face-morph.mjs:44-51, 201 ; face-surface3d.mjs:59-68).
  - `openingTextureMix` donne à une bouche fermée une fiabilité plancher de 0,025, soit une pente ×40 en t = 0 (opening-visibility.mjs:41-52).
- **Prototype hors ligne.** Deux couches rigides : échelle isotrope de 0,74, 0,82 et 0,91, au lieu de 0,24, 0,48 et 0,74.
- **Suite.** Prototype [bouche-yeux](02-prototypes-et-verifications.md#bouche-yeux), à retravailler. Seule la partie « ouverture de la bouche » est recommandée.

<a id="c4"></a>
### C4 — Yeux, lunettes et frange traités comme de la peau

Majeur · confiance élevée · recontrôlé.

- **Mesuré.**
  - Les paupières fermées de closed-eyes gardent une ouverture de contour de 0,071 et 0,037, pour un seuil « fermé » de 0,008. Le poids de B dans l'œil n'est donc que de 0,43 et 0,21 à 50 %, et de 0,70 à 90 % (recontrôlé). Pourtant, eyeBlink vaut 0,66 et 0,51.
  - Une monture présente seulement dans B est perçue à 0,14, 0,31 et 0,55 de son contraste à 25, 50 et 75 %. Elle se plie, avec un écart RMS de 8 px.
  - Dans l'ovale, au-dessus des sourcils, les cheveux occupent 81 % de la surface sur teeth-smile et 50 % sur brow-frown.
- **Vu.**
  - L'iris gris-bleu de A reste sous la paupière fermée de B jusqu'à 75–90 %.
  - Lunettes et piercing sont translucides de 10 à 90 %, et les branches sont coupées à l'ovale.
  - La frange fantôme forme une couture sur le front.
- **Cause.**
  - Un seul calque « peau » est déformé par le maillage facial.
  - L'ouverture des yeux est mesurée par l'aire du contour MediaPipe, qui ne se referme pas pour un œil fermé regardant vers le bas.
  - Les classes cheveux (1) et accessoires (5) du segmenteur sont additionnées au détourage, puis jetées (portrait-matte.mjs:8, 82).
- **Suite.** Prototypes [bouche-yeux](02-prototypes-et-verifications.md#bouche-yeux) pour les yeux et [accessoires](02-prototypes-et-verifications.md#accessoires) pour les lunettes et la frange.

<a id="c5"></a>
### C5 — Aucune visibilité par source, pas de profondeur en 2D

Majeur · confiance élevée · recontrôlé.

- **Mesuré.**
  - Le moteur 2D crée son contexte avec `depth:false` et désactive DEPTH_TEST et CULL_FACE (html:1173, 1202 ; recontrôlé).
  - Pixels de pli dessinés à 384 px : 137 à 280 pour les paires closed-eyes, 0 pour closed-mouth → open-laugh.
  - En 3D, la texture n'est pas fiable sur 0,9 à 3,9 % des pixels de face, et sur 3,8 à 10,4 % à ±25°. On compte jusqu'à 8,8 % de texels cachés et 17,2 % de texels étirés plus de 2 fois.
- **Vu.**
  - En 2D, des lambeaux de peau sur la joue tournée ; en 3D, la même joue est propre.
  - En rotation, des traînées de cheveux, de boucle d'oreille et de blanc, plus une tache blanche.
- **Cause.**
  - Chaque sommet échantillonne chaque photo à son repère, même s'il y est caché ou vu en rasant, avec un poids uniforme t. MediaPipe extrapole en effet les repères cachés.
  - Comme alpha vaut 1, le terme blanc du shader 3D (renderer:71) ne joue jamais, et un texel de fond reste blanc.
- **Prototype hors ligne.** Poids de visibilité par sommet et complétion par symétrie (carte miroir exacte du modèle canonique) : les bandes et les taches disparaissent.
- **Suite.** Prototype [visibilite-pose](02-prototypes-et-verifications.md#visibilite-pose). Le gain 2D est vérifié ; la pondération 3D est à laisser éteinte.

<a id="c6"></a>
### C6 — La garde de « replis » mesure la pose des photos

Majeur · confiance élevée · recontrôlé.

- **Mesuré.**
  - flipArea ne dépend que des extrémités. La garde 3D reproduit la 2D au bit près (recontrôlé).
  - 93 à 100 % de l'aire « retournée » vient de triangles vus de dos dans une photo source : la joue fuyante de closed-eyes, dont le lacet vaut environ 24°.
  - En repère canonique, les vraies inversions restent sous 0,015 %.
  - Le score suit l'écart de lacet entre les deux photos (corrélation de Spearman 0,99).
- **Vu.** La paire refusée (5,12 %) se rend comme les paires closed-eyes acceptées à 3,968 et 3,991 %.
- **Cause.** `flipped: start*orientation<0 || end*orientation<0` est fixé dès la construction (full-face-morph.mjs:129-131). Cette mesure est reprise dans fullMorphGeometry, fullOnlyCompatibility et surface3DModel.
- **Effets.**
  - Le message de refus (« le maillage se replie ») est faux.
  - Le score tombe à son plancher de 50.
  - La garde de la MLS échoue : la régularisation baisse quand flipArea monte ([C15](#c15)).
  - Le vrai risque, les textures non observées ([C5](#c5)), n'est pas mesuré.
- **Suite.** Prototype [etape0](02-prototypes-et-verifications.md#etape0), avec une garde canonique. Non vérifié indépendamment.

<a id="c7"></a>
### C7 — Mélange en lumière linéaire : rythme perçu faussé

Majeur · confiance élevée · recontrôlé.

- **Mesuré.**
  - Les cheveux noirs de A passent de L* 6,4 à 29 dès 5 %, et à 39 à 10 %. Un fondu sRGB donnerait 11 et 16.
  - À 50 %, la progression perçue de la peau va de 0,34 à 0,76 selon la paire, au lieu de 0,5.
  - Sur teeth-smile → brow-frown en 2D, le pas de 0 à 5 % vaut 6,77 hors du visage (médiane 2,27), mais 4,46 dans le visage (médiane 3,90).
- **Cause.** Moyenne pondérée entre toLinear et toSrgb (html:1150, 1117-1126 ; renderer:46-52). La conversion vers L* étant concave, un mélange de sombre et de clair éclaircit très vite le sombre.
- **Suite.** Prototype [fondu](02-prototypes-et-verifications.md#fondu), avec un mélange OKLab. Gain vérifié.

<a id="c8"></a>
### C8 — Bug : cavité buccale 3D décalée aux extrémités

Majeur · confiance élevée · recontrôlé.

- **Mesuré.** À 0 et 100 %, les 21 sommets de la cavité sont à 11,55 px (open-laugh) et 5,27 px (teeth-smile) de leurs UV, alors que les 478 repères sont exacts. La bouche n'atteint qu'un PSNR de 25,3 dB.
- **Vu.** À 100 %, les dents remontent sous la lèvre.
- **Cause.**
  - Le recul de la cavité est ajouté en z canonique, puis tourné par `place()`.
  - `uvInterior` n'en garde que x et y.
  - La substitution exacte des extrémités ne couvre que les indices i < count, c'est-à-dire les repères (face-surface3d.mjs:63-68, 101, 103).
- **Hypothèse.** Le tangage du repère ([C10](#c10)) amplifie le décalage.
- **Suite.** Prototype [etape0](02-prototypes-et-verifications.md#etape0) : écart ramené à 0. Non vérifié indépendamment.

<a id="c9"></a>
### C9 — Éclairages fondus tels quels

Majeur · confiance moyenne · non recontrôlé par la synthèse.

- **Mesuré.** L'ombrage basse fréquence diffère de 11 à 26 L* RMS entre A et B. Sur 4 paires, la lumière vient de côtés opposés.
- **Vu** par les analyses d'origine : double ombrage, nez et volumes aplatis à 50 %, mosaïque de deux teints. En 3D, l'éclairage figé des photos ne suit pas la rotation.
- **Cause.**
  - Les modes complet et 3D rendent `state.photos` sans correction (html:1003, 1052), pour garder des extrémités exactes.
  - L'ancienne harmonisation ne corrige que B, de façon constante, et affiche B corrigé à 100 % dans les anciens modes (html:722-724).
- **Suite.** Non résolu. Le prototype fondu re-cadence l'éclairage mais ne l'harmonise pas (vérifié). Piste : rééclairage par harmoniques sphériques ([03 · T23](03-etat-de-l-art.md#t23)).

<a id="c10"></a>
### C10 — Pose et expression non modélisées

Majeur · confiance moyenne · non recontrôlé.

- **Mesuré.**
  - Le repère « yeux + point 10 » a un tangage de 13 à 26° pour des visages de face.
  - `derivePose` sature et affiche « −44° » pour un lacet réel d'environ 23 à 24°.
  - Les matrices de pose sont stockées mais jamais lues. Les blendshapes ne servent qu'à apparier les vues.
  - Un seul t pilote forme, pose, expression et texture.
  - Les trajets 2D et 3D ne diffèrent que de 3,3 à 3,8 px au milieu. L'aspect de « masque tourné » vient donc surtout de C1, C5 et C9.
- **Suite.** Prototype [visibilite-pose](02-prototypes-et-verifications.md#visibilite-pose) : trajet de pose par Procrustes, vérifié. Son nouveau `derivePose` change la capture : il est à sortir dans une demande de fusion séparée.

<a id="c11"></a>
### C11 — Présentation : on ne voit jamais A ni B

Majeur · confiance élevée · recontrôlé.

- L'animation oscille entre 5 et 95 % (html:1444) : on ne voit jamais A ni B.
- Une paire prête s'ouvre en Surface 3D « Argile » (html:1574, 268), même avec `?demo=1`.
- L'aperçu est plafonné à 384 px avec un DPR ≤ 1,25 (html:1491), soit un agrandissement d'environ ×2,7 sur iPhone.
- **Suite.** Prototype [etape0](02-prototypes-et-verifications.md#etape0) : animation de 0 à 100 % avec pauses, ouverture en « Photos projetées ». Non vérifié indépendamment. Le plafond de 384 px n'est pas traité.

<a id="c12"></a>
### C12 — QA aveugle aux défauts dominants

Majeur · confiance élevée · non recontrôlé.

- Aucun essai sur Safari ou iPhone des moteurs V17 à V20. Il n'existe que des captures iPhone des modes V16.
- Le banc à 5 visages n'exerce que la 3D, en 192 px, et ses PASS ne vérifient que des invariants vrais par construction.
- La V20 a perdu les contrôles de parité Canvas/WebGL, de continuité et de temps de la V19.
- Les acceptations limites (3,968 et 3,991 %) ne sont pas figées dans les tests.
- La capture et l'archive gardent une limite d'écart de lacet de 0,34 que les moteurs n'appliquent plus.
- **Suite.** En partie : etape0 fige les décisions des 10 paires dans les tests, et les prototypes ont été mesurés de 512 à 768 px. Le protocole Safari/iPhone reste à faire ; il bloque toute fusion dans `main`.

<a id="c13"></a>
### C13 — Détourage grossier et cadrage serré

Mineur · confiance moyenne · non recontrôlé.

- Une calotte polygonale tranche les cheveux. Les oreilles sont absentes (closed-mouth, open-laugh) ou coupées (brow-frown).
- Le détourage applique un seuil binaire de 0,45 à un masque 256×256 agrandi. L'adoucissement ne fait que 2 px, vers l'intérieur, sans décontamination des couleurs.
- Les 5 portraits touchent le haut du cadre, et l'ovale repose sur la bande adoucie.
- **Suite.** Non traité. Affiner le détourage modifierait les portraits préparés, donc les extrémités : c'est une décision produit.

<a id="c14"></a>
### C14 — Rendu : mipmaps, précision, orientation des triangles

Mineur · confiance moyenne · non recontrôlé.

- Il n'y a pas de mipmaps : crénelage, et netteté qui change près des extrémités.
- Les UV sont en mediump.
- Les triangles 3D sont orientés par l'aire 2D : 10 à 24 triangles cachés sont retournés, d'où des facettes en argile.
- À 768 px, la netteté chute juste après 0 % et juste avant 100 % (rapport de 0,36 à 0,85).
- **Suite.** Prototype [etape0](02-prototypes-et-verifications.md#etape0) : mipmaps WebGL2, UV en highp, bobinage canonique. La chute de netteté juste après 0 % reste. Non vérifié indépendamment.

<a id="c15"></a>
### C15 — Régularisation MLS inopérante

Mineur · confiance élevée · recontrôlé.

- La MLS de similarité est linéaire en ses cibles, et son gabarit est le milieu de A et B. La correction vaut donc 4t(1−t)(1−2t)·amount·(lissé_A − A) : elle est nulle à t = 0,5.
- `safe()` compare à une aire qui traverse zéro. L'intensité retombe entre 0,00034 et 0,175, contre 0,35 demandé, et le déplacement ne dépasse pas 0,38 px.
- La documentation la présentait comme un acquis.
- **Suite.** Prototype [etape0](02-prototypes-et-verifications.md#etape0) : MLS désactivée, MORPHING_METHODS.md corrigé. Non vérifié indépendamment.

## 4. Contradictions arbitrées

- **Netteté.** Le harnais trouvait 0,84 en 2D et 0,60 en 3D. Mesurées sur le même masque de visage, les valeurs sont 0,60 et 0,61 : le masque « non blanc » du harnais comptait les bords des halos. La 3D n'est pas plus floue.
- **Saut de 0 à 5 %.** Il ne vient pas de l'extrémité exacte. Le pas de 0 à 0,1 % vaut 1,0 à 1,3 fois le taux local, et le saut se concentre dans les cheveux sombres : c'est un effet de la lumière linéaire ([C7](#c7)). Distinct de ce saut : la baisse de netteté juste après l'extrémité en 3D à 768 px ([C14](#c14)).
- **Poids de la cavité.** On lit 0,76/0,91/0,97 d'un côté et 0,93/0,976/0,992 de l'autre. Le premier est une moyenne par pixel qui inclut l'adoucissement du bord, le second la valeur scalaire de la région (recontrôlée).
- **Écarts de définition, pas de fond :** couverture 3D (en % de la tête ou de l'image), signe du lacet, MLS (paire de démonstration ou banc public), contraste des lunettes (avec ou sans niveau de base).
- **Documents contredits par la mesure.**
  - Le README du banc annonçait un « diagnostic 3D indépendant » et « pas de deux têtes ».
  - Le bilan V20 annonçait des « extrémités exactes » : c'est vrai pour les repères, pas pour la cavité.
  - Aucun rapport ne justifiait le refus d'open-laugh → closed-eyes.

<a id="impasses"></a>
## 5. Impasses : ce qu'il ne faut pas retenter

Ces voies ont déjà été essayées et ont échoué, ou sont inopérantes :

1. **Morphing plein cadre avec décor, cou et vêtements** (V15/V16) : contours dédoublés sur le décor. Remplacé par le détourage de la V19. Ne pas chercher à apparier des décors.
2. **Mode Régions et diagnostic sur fond gris neutre** : masque composé sur A et mélange en sRGB, supplantés par la segmentation.
3. **Visage stabilisé** (similitude B→A sur le fond de A figé) : à 100 %, on voit le visage de B dans la scène de A, ce qui est contraire à l'objectif.
4. **Expressions locales composées sur A non déformé**, et leurs rustines (enveloppe A∪B, scellement des lèvres, menton, joues) : A reste visible à 100 %. Ne pas réintroduire de composition sur A, ni de masques transparents comme remède.
5. **Biais de texture régional appliqué à toute la bouche** : gain modeste. La leçon est déjà appliquée depuis la V18 : le biais est limité aux cavités internes.
6. **Triangulation de Delaunay libre des ouvertures et interpolation des rotations en pixels** : connexions parasites et visage qui rétrécit. Elles ont été remplacées par `contourStrip` et un repère commun.
7. **Pyramide laplacienne avec les mêmes poids à tous les niveaux** : par linéarité, elle redonne exactement le même fondu. Seul un calendrier différent selon la bande change quelque chose.
8. **Harmonisation de la lumière appliquée à B seul, constante en t** : incompatible avec des extrémités exactes, puisque B corrigé s'affiche à 100 %.
9. **Régularisation MLS globale**, avec une garde qui divise l'intensité globalement : inopérante ([C15](#c15)). Ne pas la présenter comme un acquis.
10. **Flux optique dense générique (DIS) entre deux identités** : testé hors ligne par deux analyses. Aucun gain d'alignement, sourcils dégradés (écart de 11,6 à 15,2 px), bouche floutée.
11. **Preuves produites hors de la page** (reproduction Python/OpenCV, simulations CPU privées, captures iPhone non reproductibles) : remplacées par des bancs générés depuis la page.
12. **Jamais essayés, mais parfois cités comme alternatives :** clonage de Poisson, poids biharmoniques bornés, modèles génératifs. Ne pas les présenter comme testés. Les approches génératives ont depuis été étudiées à part, pour d'autres modes que le morphing entre deux photos : voir [04 · Mode 1](04-mode1-changement-de-visage.md), [05 · Mode 2](05-mode2-embellissement.md), [06 · Visage opposé](06-visage-oppose.md) et [07 · Faisabilité, licences et droit](07-faisabilite-licences-droit.md).

Les variantes écartées pendant la construction des prototypes sont listées dans [02](02-prototypes-et-verifications.md), prototype par prototype.

## 6. Capacités présentes mais inexploitées par la V20

| Capacité déjà disponible | Usage possible | Reprise par un prototype ? |
| --- | --- | --- |
| Matrices `facialTransformationMatrixes` : demandées (html:316) et stockées (html:594), jamais lues ni archivées | pose, repère 3D, frontalisation | visibilite-pose, seulement comme référence de validation |
| 52 blendshapes MediaPipe, utilisés seulement pour apparier les vues | visibilité des yeux et de la bouche, rythme par région | bouche-yeux (eyeBlink) ; toujours absents des archives |
| Modèle canonique MediaPipe (468 sommets, 898 triangles, symétrie gauche/droite exacte, base Procrustes de 33 points) | garde sans pose, orientation des triangles, complétion par symétrie | etape0 et visibilite-pose, en deux copies à unifier |
| Coordonnée z des repères, tampon de profondeur et faces arrière en 2D | supprimer les plis du moteur 2D | visibilite-pose |
| Alpha du détourage et photos d'origine recadrées | silhouette, prolongement de la peau hors du masque | silhouette (alpha) |
| Plans de confiance du segmenteur : cheveux (1), peau du visage (3), accessoires (5) | calques frange et lunettes, masque de peau | accessoires (classes 1 et 5) |
| Anneaux de tête et sortie du Morphing complet | coque de tête ou composition hybride en 3D | silhouette, hybride 3D en option désactivée |
| Normales de la surface V20 | visibilité par source, rééclairage | visibilite-pose (visibilité) ; rééclairage non fait |
| Sessions multivues (deux vues par orientation) | texturer les zones cachées, trianguler la profondeur | non |
| Repères d'iris 468–477 (iris ≈ 11,7 mm) | échelle métrique, taille du globe oculaire | bouche-yeux (iris ancré) |
| Test exact des racines du polynôme d'aire (`polynomialRoots`) | garde exacte des replis | non |
| `laplacianVariance` | métrique de netteté dans la QA | non intégrée à la QA de l'application |
| WebGL2 (mipmaps, filtrage anisotrope, rendu vers texture) et varyings en highp | qualité du rendu, bandes de fréquence | etape0 (mipmaps, highp) |
| Harmonisation existante (`ensureFaceLighting`, `morphPhoto`), incompatible avec les extrémités | à remplacer par une correction des deux côtés | non ([C9](#c9) reste ouvert) |

## 7. Plan d'amélioration proposé par le diagnostic

La colonne de droite indique le prototype qui a repris chaque point (voir [02](02-prototypes-et-verifications.md)).

| Étape | Mesure proposée | Repris par |
| --- | --- | --- |
| 0 | UV de la cavité calculées depuis les positions projetées aux extrémités. Test : PSNR de la bouche ≥ 50 dB à 0 et 100 % | etape0 |
| 0 | Animation en aller-retour de 0 à 100 % avec pauses ; mode par défaut « Morphing complet » ou 3D « Photos projetées », argile réservée à l'inspection | etape0 |
| 0 | Garde fondée sur les inversions des normales en repère canonique, plus un avertissement « surface non observée » ; message de refus et README corrigés ; 10 paires figées dans les tests | etape0 |
| 0 | Poids de cavité fondé sur l'ouverture absolue (cavité sombre sous 6–8 px) ; ouverture des yeux tirée d'eyeBlink | bouche-yeux |
| 0 | UV en highp ; MLS retirée ou déclarée inactive | etape0 |
| 1 | Alpha conservé jusqu'au rendu, couleurs prolongées hors du masque, silhouette interpolée par distances signées, anneau relâché secteur par secteur | silhouette |
| 1 | Visibilité par source en attribut de sommet, profondeur dans le moteur 2D, complétion symétrique marquée « synthétisée » | visibilite-pose |
| 1 | Fondu à deux bandes en espace perceptif : basse fréquence vers une lumière commune F_t = (1−t)F_A + tF_B, détails à variance conservée, calendrier plus raide pour sourcils, cils et lèvres | fondu |
| 2 | Bouche en deux couches rigides révélées par les lèvres, bascule courte entre deux dentitions | bouche-yeux |
| 2 | Calques œil (iris rond recouvert par la paupière), lunettes et piercings (classe 5, similitude rigide), frange (classe 1) | bouche-yeux, accessoires |
| 3 | Pose par les matrices MediaPipe ou par Procrustes sur le modèle canonique ; orientation des triangles selon le bobinage canonique | visibilite-pose, etape0 |
| 3 | Tête par une coque 2,5D ou par composition hybride, à valider au regard de la règle « pas de photo originale en fond » | silhouette (hybride en option) |
| 3 | Textures multivues, rééclairage par harmoniques sphériques, WebGL2 avec mipmaps | etape0 (mipmaps seulement) |

**En parallèle, et bloquant avant toute fusion dans `main` :**
- un protocole Safari/iPhone ;
- un banc des deux moteurs à 512–768 px, avec recadrages par région et positions 0,1/1/99/99,9 % ;
- des métriques : pixels mono-source, netteté du visage, coïncidence des arêtes, dents, lunettes, PSNR par région, texels non observés.

**Deux tensions à surveiller :**
- les fenêtres de bascule courtes doivent respecter la règle « éviter les changements brusques de source » ;
- toute texture synthétisée doit être signalée comme telle.

**Point mis à jour après la vérification du prototype fondu.** Viser F_t = (1−t)F_A + tF_B ne suffit pas à harmoniser l'éclairage. Pour la bande basse, cela revient à un simple fondu : des lumières opposées s'annulent toujours au milieu ([02 · fondu](02-prototypes-et-verifications.md#fondu)).

## 8. Ce qui reste à vérifier

- **Safari et iPhone** : rendu, précision, temps, mémoire. Jamais exécutés pour les moteurs V17 à V20 ; c'est bloquant avant toute fusion dans `main`.
- **Jugement humain** : aucun à ce jour. Les métriques donnent des tendances sur 5 portraits et 9 paires, pas un score de naturel.
- **Gain des prototypes une fois intégrés** : mesuré pour les 6 et vérifié indépendamment pour 4 d'entre eux ([02](02-prototypes-et-verifications.md)).
- **Paires absentes du banc** : grimace extrême, lunettes des deux côtés, yeux fermés de face, plusieurs photos par personne, selfie pris à 30–40 cm.
- **Chemins non testés** : capture multivue, réimport d'une archive ZIP, repli Canvas 2D sur le banc public, aller-retour JPEG à 0,91.
- **Jeux privés** : non consultés, par confidentialité. On ignore si le décalage de cavité (C8) et les dents écrasées y apparaissent.
- **Profondeur sans vérité terrain** : la fiabilité du z des repères cachés au-delà de 25° est inconnue.
- **Modèle canonique** : il a été extrait d'une copie locale de `face_landmarker.task`. Ce point est clos depuis le 27 novembre : cette copie a le même SHA-256 (`64184e22…0bc9ff`) que le fichier float16/1 officiel que charge l'application.
- **Déterminisme du harnais** : vérifié seulement sur un même Chrome et un même GPU.
- **Questions produit non tranchées** :
  - moteur cible : 2D complet, 3D ou hybride ;
  - tête morphée en 2D derrière l'intérieur 3D, au regard de la règle « pas de photo originale en fond » ;
  - largeur acceptable des fenêtres de bascule ;
  - espace de mélange : lumière linéaire ou perceptif.
- **Licences** : publication des 5 portraits adaptés (CC BY-SA) lors d'une fusion ; FLAME 2023 Open si une tête complète est envisagée ([03 · T21](03-etat-de-l-art.md#t21)).
- L'expérience du menton du 14 octobre n'a aucun verdict consigné.

<a id="lexique"></a>
## Lexique

| Terme | Sens dans ce dossier |
| --- | --- |
| A, B, t | Photo de départ, photo d'arrivée, et position du morphing (0 % = A, 100 % = B). |
| Extrémités | Les images à 0 % et 100 %. « Exactes » veut dire identiques au pixel près au portrait préparé. |
| Portrait préparé | Photo recadrée, détourée et posée sur fond blanc par l'application. |
| Morphing complet (2D) | Moteur qui déforme les deux portraits entiers, cheveux compris, en WebGL (ou en Canvas en repli). |
| Surface 3D | Moteur V20 qui reconstruit la surface du visage, sans cheveux, à partir des 478 repères MediaPipe. Deux aspects : « Photos projetées » et « Argile ». |
| Repères, ovale, anneau de tête | Les 478 points MediaPipe (visage et iris) ; le contour du visage (36 points) ; les points placés autour de l'ovale pour relier le visage au reste de la tête. |
| Garde | Contrôle qui accepte ou refuse une paire de photos. |
| Fondu | Mélange des couleurs de A et de B. |
| Lumière linéaire, sRGB, OKLab, L* | Espaces de couleur. L* est la clarté perçue, de 0 (noir) à 100 (blanc). OKLab est un espace perceptif récent (Ottosson, 2020). |
| Netteté à 50 % | Variance du laplacien du visage à 50 %, divisée par celle des extrémités. 1 = aussi net que les photos ; 0,5 = détails à moitié effacés. |
| PSNR | Ressemblance entre deux images, en dB. ∞ = identiques ; au-delà de 40 dB, la différence est presque invisible. |
| Pas, rapport max/médian | Écart moyen entre deux images successives d'une séquence dense. Un rapport élevé entre le plus grand pas et le pas médian signale un à-coup. |
| Lacet, tangage, roulis | Rotation de la tête de gauche à droite, de haut en bas, et inclinaison sur le côté. |
| Blendshapes | 52 coefficients d'expression fournis par MediaPipe (eyeBlink, jawOpen…). |
| Distance signée | Distance au contour d'une forme, négative à l'intérieur et positive à l'extérieur. Permet d'interpoler deux silhouettes. |
| Push-pull | Remplissage des couleurs manquantes par une pyramide de réductions et d'agrandissements. |
| Mipmaps | Versions réduites d'une texture, qui évitent le crénelage. |
| highp, mediump | Précision des calculs GPU : environ 32 bits ou 16 bits. |
| Drapeau `FIX_…` | Constante `true`/`false` du code qui active un correctif d'un prototype. |
| Harnais, banc | Script qui rend automatiquement les paires dans Chrome sans écran, et jeu de photos utilisé pour les mesures. |
| DIO | Distance interoculaire. |
