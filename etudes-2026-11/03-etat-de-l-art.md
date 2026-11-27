# État de l'art du morphing A → B

Étude documentaire du 26 novembre 2026, mise en forme le 27 novembre 2026. Elle confronte 28 techniques publiées aux causes C1 à C15 du [diagnostic](01-diagnostic-morphing.md). Elle les classe ensuite pour le morphing entre deux photos du taquin.

Documents liés : [01 · Diagnostic](01-diagnostic-morphing.md) · [02 · Prototypes et vérifications](02-prototypes-et-verifications.md). Les modes génératifs décidés le 27 novembre sont traités à part : [04 · Mode 1](04-mode1-changement-de-visage.md), [05 · Mode 2](05-mode2-embellissement.md), [06 · Visage opposé](06-visage-oppose.md), [07 · Faisabilité, licences et droit](07-faisabilite-licences-droit.md).

## L'essentiel

- **28 techniques examinées : 12 « à faire », 11 « à évaluer », 5 « à écarter ».** La littérature confirme le diagnostic.
- **Correspondance.** Le flux optique générique échoue entre deux identités ; c'est déjà une [impasse mesurée](01-diagnostic-morphing.md#impasses). Le levier réaliste sur iPhone consiste à ajouter des contraintes locales, par exemple les bords des sourcils et le pli de la paupière ([T2](#t2)). La seule méthode dense crédible est celle de Liao et al. (2014), à évaluer ([T1](#t1)).
- **Fondu.** Le gain vient de trois éléments : un calendrier propre à chaque bande de détails avec conservation de la variance ([T5](#t5)), une base d'éclairage sans halo ([T7](#t7)) et un mélange en OKLab, qui exige la haute précision `highp` ([T6](#t6)). Depuis, la vérification du prototype fondu a montré que la « lumière commune » de T7 n'harmonise pas l'éclairage.
- **Dents, yeux, lunettes, frange.** Les méthodes de réanimation faciale citées n'étirent jamais l'intérieur d'une bouche fermée. D'où des calques rigides pilotés par des calendriers par région ([T15](#t15) à [T18](#t18)). Les zones jamais observées se remplissent par Telea ou MI-GAN et sont toujours marquées « synthétisées ».
- **Silhouette.** Distances signées, alpha réel affiné par filtre guidé, puis décontamination des couleurs du bord ([T11](#t11), [T12](#t12)).
- **3D.** Exploiter d'abord ce que MediaPipe fournit déjà : modèle canonique, matrice de pose, blendshapes ([T20](#t20)). FLAME 2023 Open est à évaluer, sous réserve de sa licence ([T21](#t21)). Les régresseurs appris (DECA, EMOCA, 3DDFA_V2, SMIRK) sont à écarter pour raison de licence ([T22](#t22)).
- **Génératif (StyleGAN, diffusion) : à écarter pour ce morphing.** Ces méthodes sont infaisables dans Safari sur iPhone, ne rendent pas A et B exactement aux extrémités et synthétisent tous les pixels ([T25](#t25), [T26](#t26)).
  - Ce verdict vaut pour le morphing entre deux photos, avec la règle de l'époque : « tout sur l'appareil ».
  - Le 27 novembre, l'utilisateur a retenu deux modes génératifs et accepté un calcul sur ordinateur, sur iPhone ou sur un serveur gratuit. Ces modes sont étudiés dans [04](04-mode1-changement-de-visage.md) à [06](06-visage-oppose.md) ; leur faisabilité, leurs licences et le droit applicable, dans [07](07-faisabilite-licences-droit.md).
- **Plate-forme.** WebGPU n'existe que dans Safari 26 (iOS 26 et plus). En WebGL2 sur iOS, les textures flottantes filtrables (`OES_texture_float_linear`) ne sont présentes que sur 56 % des appareils recensés.
- **Ce qui est vérifié, ce qui ne l'est pas.**
  - Les sources sont primaires (articles, dépôts officiels, textes de licence), relevées le 26 novembre 2026.
  - Les coûts « mesurés » sont des micro-mesures reproductibles, faites sur des données synthétiques sans portrait (Node 24 et numpy, Apple M3 Pro).
  - Ce document **n'a pas été vérifié indépendamment** : la rédaction n'a pas rouvert les références. Les licences sont à revérifier avant tout usage.
  - Plusieurs fiches ont depuis été mises à l'épreuve par les prototypes : voir [ce qu'ils ont confirmé ou contredit](#retour-prototypes).

## Comment lire les fiches

- **Recommandation**, telle que l'étude l'a donnée :
  - « à faire » : rentable et compatible avec les règles du projet ;
  - « à évaluer » : prometteur, mais le gain, le coût ou la licence restent incertains ; prototyper d'abord ;
  - « à écarter » : bloqué par la licence, infaisable sur iPhone ou contraire aux règles.
- **Règles du projet à la date de l'étude.** Extrémités exactes (0 % = portrait préparé A, 100 % = portrait préparé B). Pixels synthétisés signalés comme tels. Tout le calcul sur l'appareil. Pas de changement brusque de source.
- **Coûts.** « Mesuré » veut dire : mesuré sur Node 24 et Apple M3 Pro. Safari sur iPhone peut être de 1 à 3 fois plus lent ; ces écarts restent des estimations. Les latences publiées sur d'autres plates-formes (Pixel 6, applications natives) ne remplacent pas un essai sur iPhone.
- **Effort** : faible, moyen, élevé ou très élevé.
- **Mise à jour.** Les encadrés « Après les prototypes » ajoutent ce que les prototypes du 26 et 27 novembre ont montré ([02](02-prototypes-et-verifications.md)). Ils ne changent pas la recommandation d'origine, mais la nuancent.

## Les 28 techniques en un tableau

| N° | Technique | Causes | Recommandation | Effort | Prototype lié |
| --- | --- | --- | --- | --- | --- |
| [T1](#t1) | Correspondance dense SSIM « à mi-chemin » (Liao 2014), limitée au visage | C2, C4, C15 | à évaluer | élevé | — |
| [T2](#t2) | Contraintes locales : contours de sourcils et plis appariés | C2, C4, C15 | **à faire** | moyen | — |
| [T3](#t3) | Flux optique générique, descripteurs, patchs | C2 | à écarter | élevé | impasse déjà mesurée |
| [T4](#t4) | Interpolation « aussi rigide que possible » (ARAP) au lieu de la MLS | C10, C15, C1 | à évaluer | moyen | — |
| [T5](#t5) | Fondu multibande, calendrier par bande, variance conservée | C2, C7, C9 | **à faire** | moyen | fondu (vérifié) |
| [T6](#t6) | Mélange en OKLab et pas perçu constant | C7, C2, C11 | **à faire** | faible | fondu (vérifié) |
| [T7](#t7) | Base d'éclairage sans halo, recalée vers une lumière commune | C9, C2, C7 | **à faire** | moyen | fondu (vérifié : n'harmonise pas) |
| [T8](#t8) | Domaine du gradient : Poisson, coordonnées de valeur moyenne | C1, C3, C4, C9 | à évaluer | moyen | — |
| [T9](#t9) | Commutation locale des détails à temps variable | C2, C3, C4 | à évaluer | moyen | — |
| [T10](#t10) | Calendriers par région et par composante | C10, C3, C4, C2, C11 | **à faire** | faible | en partie : fondu, bouche-yeux, accessoires |
| [T11](#t11) | Silhouette par distances signées, alpha conservé | C1, C7, C13 | **à faire** | moyen | silhouette (non vérifié) |
| [T12](#t12) | Détourage affiné par filtre guidé, décontamination du bord | C13, C1, C5, C4 | **à faire** | faible | — |
| [T13](#t13) | Modèles de détourage appris (HairSegmenter, MODNet) | C13, C1, C4 | à évaluer | moyen | — |
| [T14](#t14) | Cheveux en calque séparé ; coque 2,5D en 3D | C1, C4, C5 | à évaluer | élevé | accessoires, calque frange (vérifié : à éteindre) |
| [T15](#t15) | Intérieur de bouche en calques rigides révélés par les lèvres | C3, C8 | **à faire** | moyen | bouche-yeux (vérifié : à retravailler) |
| [T16](#t16) | Œil en calques : iris rond sous une paupière pilotée | C4, C10 | **à faire** | moyen | bouche-yeux (vérifié : à retravailler) |
| [T17](#t17) | Remplissage des zones jamais vues (Telea, MI-GAN) | C4, C5, C1 | à évaluer | moyen | accessoires utilise un push-pull |
| [T18](#t18) | Lunettes et piercings en calque rigide | C4 | **à faire** | moyen | accessoires (vérifié : gain confirmé) |
| [T19](#t19) | Réseaux de suppression de lunettes, parsing facial | C4 | à écarter | moyen | — |
| [T20](#t20) | Modèle canonique, matrice et blendshapes MediaPipe | C6, C10, C14, C5 | **à faire** | faible | etape0 (non vérifié), visibilite-pose (vérifié) |
| [T21](#t21) | Tête complète FLAME 2023 Open ajustée sur MediaPipe | C1, C3, C4, C5, C9, C10 | à évaluer | élevé | — |
| [T22](#t22) | Régresseurs 3D appris (DECA, EMOCA, SMIRK, 3DDFA_V2) | C10, C3, C4 | à écarter | élevé | — |
| [T23](#t23) | Rééclairage par harmoniques sphériques | C9, C2, C5 | à évaluer | moyen | — |
| [T24](#t24) | Textures multivues pondérées (Unstructured Lumigraph) | C5, C1, C10 | à évaluer | élevé | — |
| [T25](#t25) | Interpolation dans l'espace latent d'un StyleGAN | C2, C3, C4, C1 | à écarter | très élevé | — |
| [T26](#t26) | Morphing par diffusion (DiffMorpher, IMPUS, FreeMorph) | C2, C3, C4, C1 | à écarter | très élevé | — |
| [T27](#t27) | Rendu WebGL2 : mipmaps, anisotropie, `highp`, RGBA16F | C14, C7 | **à faire** | faible | etape0, en partie (non vérifié) |
| [T28](#t28) | Métriques perceptives pour le banc (SSIM, arêtes, LPIPS) | C12 | à évaluer | moyen | — |

## Correspondance entre A et B

<a id="t1"></a>
### T1 · Correspondance dense par similarité structurelle « à mi-chemin » (Liao et al. 2014), limitée au visage

**À évaluer** · effort élevé · C2, C4, C15

- **Principe.** Un champ de déplacement est défini à mi-chemin entre A et B : on lit A en p − v et B en p + v, ce qui traite la paire de façon symétrique. L'énergie combine trois termes :
  - un SSIM modifié, sans terme de luminance, pour apparier des arêtes quelle que soit leur couleur ;
  - une énergie de plaque mince ;
  - des points imposés.

  La résolution va du grossier au fin, sans replis. Adaptation proposée : les 478 repères comme points imposés, une grille limitée au visage, un masque d'exclusion pour les cheveux, les cavités et les lunettes.
- **Pourquoi.** C'est la seule méthode publiée conçue pour apparier des objets de formes et de couleurs différentes. Elle pourrait aligner les bords de sourcils et les plis que les repères ne couvrent pas. Limites :
  - rien pour les détails présents d'un seul côté, soit 39 % des arêtes fortes du visage ;
  - elle gère mal les désocclusions de cheveux, de l'aveu des auteurs ;
  - elle risque des tourbillons dans les zones peu texturées ;
  - sans amortissement, son rendu ne reproduit pas les extrémités : il faut un court-circuit exact à 0 et 100 %.

  À prototyper hors ligne sur les sourcils et les paupières, après [T2](#t2), qui coûte moins. Critère proposé : la part des arêtes de sourcils appariées à moins de 6 px ; aujourd'hui, 54 % d'entre elles n'ont aucun correspondant à cette distance.
- **Coût et faisabilité.** L'article donne 1,4 à 6,6 s de calcul sur une carte GTX 680 en CUDA. WebGL2 n'a ni shaders de calcul ni opérations atomiques ; WebGPU n'existe que sur iOS 26 et plus. Une grille de visage de 192 × 192 points est 14 fois plus petite que le plus grand cas publié. Le coût sur iPhone n'est pas mesuré : de l'ordre de la seconde par paire, en arrière-plan (estimation).
- **Licence.** Méthode publiée, sans code officiel : il faudrait la réimplémenter. Aucun brevet identifié (non vérifié).
- **Références.** J. Liao, R. S. Lima, D. Nehab, H. Hoppe, P. V. Sander, J. Yu, *Automating Image Morphing using Structural Similarity on a Halfway Domain*, ACM TOG 33(5), 2014 ([page](https://hhoppe.com/proj/morph/), [PDF](https://www.hhoppe.com/morph.pdf), [DOI](https://doi.org/10.1145/2629494)) · Z. Wang et al., *Image quality assessment: from error visibility to structural similarity*, IEEE TIP 2004 ([DOI](https://doi.org/10.1109/TIP.2003.819861)).

<a id="t2"></a>
### T2 · Contraintes locales : contours de sourcils et plis appariés, ajoutés au maillage

**À faire** · effort moyen · C2, C4, C15

- **Principe.** Dans chaque photo, extraire les structures que MediaPipe ne décrit pas :
  - le masque du sourcil : les pixels sombres dans le polygone élargi de ses 10 repères ;
  - le pli de la paupière ;
  - éventuellement les sillons du nez à la bouche.

  On en tire des courbes appariées entre A et B, dont les points deviennent de nouveaux sommets du maillage. C'est l'idée des lignes caractéristiques de Beier et Neely, mais dans le maillage plutôt qu'en champ global, qui replie et crée des fantômes quand les lignes se croisent. Variante : recaler les distances signées des deux masques de sourcil par une plaque mince locale, un critère indépendant de la couleur et de la lumière. Seibold et al. (2024) montrent qu'un alignement structurel ajouté aux points clés réduit les fantômes.
- **Pourquoi.** Vise directement la mesure « 54 % des arêtes de sourcils sans correspondant à moins de 6 px », pour un coût négligeable. Aucun risque pour les extrémités : chaque nouveau sommet est exact dans sa source. Limite : il faut une détection locale robuste, mise en défaut par des sourcils clairs ou une frange qui les couvre. Dans le doute, ne pas ajouter de contrainte.
- **Coût et faisabilité.** Calcul CPU une fois par paire, sans modèle. Mesuré : distance signée exacte d'une image 768 × 768 en 25 ms ; sur un recadrage de sourcil, moins de 1 ms ; plaque mince à environ 40 points, quelques ms.
- **Licence.** Méthodes publiées, implémentation maison. Le brevet Siemens US 7 200 269 sur le recalage par distances, déposé vers 2003, est vraisemblablement expiré : à vérifier.
- **Références.** T. Beier, S. Neely, *Feature-based image metamorphosis*, SIGGRAPH 1992 ([DOI](https://doi.org/10.1145/142920.134003)) · N. Paragios, M. Rousson, V. Ramesh, *Non-rigid registration using distance functions*, CVIU 2003 ([DOI](https://doi.org/10.1016/S1077-3142(03)00010-9)) · C. Seibold, A. Hilsmann, P. Eisert, *Towards Better Morphed Face Images without Ghosting Artifacts*, VISAPP 2024 ([arXiv](https://arxiv.org/abs/2312.08111)) · G. Wolberg, *Image morphing: a survey*, The Visual Computer 1998 ([DOI](https://doi.org/10.1007/s003710050148)).

<a id="t3"></a>
### T3 · Flux optique générique (DIS) et correspondances par descripteurs ou par patchs

**À écarter** · effort élevé · C2

- **Principe.** Le flux optique, comme DIS, suppose une même scène : luminosité constante et petits déplacements. Entre deux personnes, les poils, rides et grains de peau de A n'ont pas d'homologue dans B, et le flux explique ces différences par des mouvements parasites. Les alternatives remplacent les pixels par des descripteurs (SIFT Flow, Neural Best-Buddies sur le réseau VGG-19) ou synthétisent chaque image avec des patchs des deux sources (morphing régénératif).
- **Pourquoi.** C'est une impasse déjà mesurée par deux analyses du diagnostic : sourcils dégradés de 11,6 à 15,2 px, bouche floutée. Liao et al. (2014) rappellent que ces techniques supposent des images proches, d'une même scène, sous un éclairage semblable. Les descripteurs profonds dépassent le budget d'un iPhone, et la synthèse par patchs contredit la règle « observé contre synthétisé ». Seule variante qui mériterait au plus un essai hors ligne, après [T2](#t2) : le flux de Seibold et al. (2024), sur des images filtrées passe-haut, à petits déplacements et forte régularisation.
- **Coût et faisabilité.** DIS tourne à 300–600 images par seconde sur un cœur : rapide, mais inutile ici. SIFT Flow prend plusieurs secondes en natif. Neural Best-Buddies repose sur VGG-19, environ 144 millions de paramètres et 550 Mo.
- **Licence.** DIS est dans OpenCV (Apache-2.0) : l'obstacle est technique, pas juridique.
- **Références.** T. Kroeger et al., *Fast Optical Flow using Dense Inverse Search*, ECCV 2016 ([arXiv](https://arxiv.org/abs/1603.03590)) · C. Liu, J. Yuen, A. Torralba, *SIFT Flow*, TPAMI 2011 ([page](https://people.csail.mit.edu/celiu/SIFTflow/)) · K. Aberman et al., *Neural Best-Buddies*, ACM TOG 2018 ([arXiv](https://arxiv.org/abs/1805.04140)) · E. Shechtman et al., *Regenerative Morphing*, CVPR 2010 ([page](https://grail.cs.washington.edu/projects/regenmorph/)) · P. Gao, T. W. Sederberg, *A work minimization approach to image morphing*, The Visual Computer 1998 ([DOI](https://doi.org/10.1007/s003710050150)).

<a id="t4"></a>
### T4 · Interpolation « aussi rigide que possible » (ARAP) et trajets quadratiques, à la place de la MLS

**À évaluer** · effort moyen · C10, C15, C1

- **Principe.** Pour chaque triangle, on décompose la transformation de A vers B en une rotation et un étirement, on interpole l'angle et l'étirement, puis on résout les positions des sommets aux moindres carrés. Les extrémités sont exactes par construction. Les trajets quadratiques de Liao évitent les déformations non monotones quand la tête tourne.
- **Pourquoi.** Remplacerait la régularisation MLS, nulle au milieu du trajet ([C15](01-diagnostic-morphing.md#c15)), par une interpolation qui agit vraiment. Le gain attendu sur le visage est modeste, car les trajets 2D et 3D ne diffèrent que de 3,3 à 3,8 px. Il serait plus utile dans la bande des cheveux, sur l'anneau de tête et pour la mâchoire. À engager seulement si des pliures restent visibles une fois la silhouette et le fondu corrigés.
- **Coût et faisabilité.** Mesuré, avec une matrice dense de 1 000 inconnues : factorisation en 171 ms une fois par paire, puis 1 ms par image. Une version creuse serait bien plus rapide. Rien ne change côté GPU.
- **Licence.** Méthodes publiées, implémentation maison.
- **Références.** M. Alexa, D. Cohen-Or, D. Levin, *As-rigid-as-possible shape interpolation*, SIGGRAPH 2000 ([PDF](https://www.tau.ac.il/~levin/arap.pdf)) · W. Baxter, P. Barla, K. Anjyo, *Rigid shape interpolation using normal equations*, NPAR 2008 ([HAL](https://hal.inria.fr/inria-00360532)) · T. Igarashi, T. Moscovich, J. F. Hughes, *As-rigid-as-possible shape manipulation*, ACM TOG 2005 ([page](https://www-ui.is.s.u-tokyo.ac.jp/~takeo/research/rigid/)) · S. Schaefer, T. McPhail, J. Warren, *Image deformation using moving least squares*, ACM TOG 2006 ([DOI](https://doi.org/10.1145/1141911.1141920)).

## Fondu et éclairage

<a id="t5"></a>
### T5 · Fondu multibande, avec un calendrier par bande et une variance conservée

**À faire** · effort moyen · C2, C7, C9

- **Principe.** Chaque source est décomposée une fois, dans son propre espace, en une base et 2 à 3 bandes de détail. Au rendu :
  - la base suit un calendrier perceptif ;
  - chaque bande suit son propre calendrier, d'autant plus raide qu'elle est fine ;
  - les détails sont mélangés « à variance conservée », D = ((1 − w)·D_A + w·D_B) / √((1 − w)² + w²), pour garder leur contraste au lieu de tomber à moitié (opérateur de Heitz et Neyret) ;
  - le gain est borné (environ 1,2) et n'est appliqué que là où les deux sources sont observées.

  L'idée vient de Burt et Adelson, qui règlent la largeur des transitions spatiales selon la bande, transposée ici dans le temps. Tiddeman et al. (2001) montrent que les moyennes de visages perdent rides et barbe ; Shih et al. (2014) apparient l'énergie de chaque bande entre deux visages.
- **Pourquoi.** Traite C2 elle-même : des détails sans correspondance mélangés à demi-contraste. Ce qui distingue cette technique de l'impasse « pyramide aux mêmes poids partout » : un calendrier par bande et la conservation de la variance. Garde-fous :
  - une fenêtre d'au moins 0,3 en t pour la bande la plus fine, contre les changements brusques ;
  - un gain borné ;
  - un jugement à l'œil, car une netteté supérieure à celle des photos peut signaler une sur-accentuation.
- **Coût et faisabilité.** Bandes précalculées dans l'espace source, lues par mipmaps WebGL2 ou stockées dans 2 à 3 textures RGBA16F de 768 × 768 (4,7 Mo chacune). Le coût par image se réduit à quelques lectures de texture. Repli Canvas, mesuré : flou par 3 boîtes en 30 ms pour une image 768 × 768 en couleur, contre 389 ms pour un flou gaussien naïf ; recombinaison de 3 bandes × 2 sources en 3,4 ms par image. Extrémités exactes : 0/255 d'écart, vérifié numériquement.
- **Licence.** Méthodes publiées, implémentation maison.
- **Références.** P. J. Burt, E. H. Adelson, *A Multiresolution Spline with Application to Image Mosaics*, ACM TOG 1983 ([PDF](https://persci.mit.edu/pub_pdfs/spline83.pdf)) · E. Heitz, F. Neyret, *High-Performance By-Example Noise using a Histogram-Preserving Blending Operator*, 2018 ([HAL](https://hal.inria.fr/hal-01824773)) · B. Burley, *On Histogram-Preserving Blending for Randomized Texture Tiling*, JCGT 2019 ([page](https://jcgt.org/published/0008/04/02/)) · B. Tiddeman, M. Burt, D. Perrett, *Prototyping and transforming facial textures for perception research*, IEEE CG&A 2001 ([DOI](https://doi.org/10.1109/38.946630)) · B. Tiddeman, M. Stirrat, D. Perrett, *Towards Realism in Facial Image Transformation*, CGF 2005 ([DOI](https://doi.org/10.1111/j.1467-8659.2005.00870.x)) · Y. Shih et al., *Style Transfer for Headshot Portraits*, ACM TOG 2014 ([page](https://people.csail.mit.edu/yichangshih/portrait_web/)).

> **Après les prototypes.** Le prototype [fondu](02-prototypes-et-verifications.md#fondu), vérifié, applique cette idée avec deux bandes. La version stricte, sans limite de gain, rend le visage aussi net que les photos (netteté 1,03 selon le constructeur), mais durcit les fantômes de frange, de monture et de rides. Avec la limite par défaut, la netteté vérifiée passe de 0,60 à 0,79 en 2D.

<a id="t6"></a>
### T6 · Mélange perceptif en OKLab et pas perçu constant

**À faire** · effort faible · C7, C2, C11

- **Principe.** La base, couleur et luminosité, est mélangée en OKLab : une matrice 3 × 3, une racine cubique, puis une seconde matrice. La lumière linéaire ne sert plus qu'aux bords. En option, une fois par paire, on « reparamètre » le temps :
  1. rendre environ 16 images en basse résolution ;
  2. mesurer l'écart perçu entre images successives ;
  3. en déduire une fonction monotone t′ = g(t), qui vaut 0 en 0 et 1 en 1, et qui égalise les pas.

  C'est l'idée d'IMPUS, avec une mesure qui tourne sur l'appareil.
- **Pourquoi.** Corrige la cause mesurée du rideau gris : en lumière linéaire, les cheveux noirs passent de L* 6 à 29 dès 5 % du trajet, contre 11 avec un fondu sRGB. Le reparamétrage régulariserait une progression perçue de la peau qui varie de 0,34 à 0,76 à mi-parcours selon la paire. Limite : la perception de l'identité est catégorielle (Beale et Keil, 1995). Une bascule perçue subsistera vers le milieu, et il ne faut pas chercher à la supprimer.
- **Coût et faisabilité.** Coût négligeable dans le shader. La haute précision `highp` est en revanche obligatoire. Aller-retour sRGB → OKLab → sRGB, mesuré par émulation : 0/255 d'erreur en 32 bits, jusqu'à 21/255 en 16 bits (`mediump`), avec 41 % des couleurs décalées d'au moins 1/255. Le reparamétrage prendrait moins de 0,1 s par paire (estimation).
- **Licence.** Code OKLab dans le domaine public, aussi proposé sous licence MIT. IMPUS ne fournit que l'idée.
- **Références.** B. Ottosson, *A perceptual color space for image processing (Oklab)*, 2020 ([page](https://bottosson.github.io/posts/oklab/)) · W3C, *CSS Color Module Level 4*, § Oklab ([page](https://www.w3.org/TR/css-color-4/#ok-lab)) · Z. Yang et al., *IMPUS*, ICLR 2024 ([arXiv](https://arxiv.org/abs/2311.06792)) · J. M. Beale, F. C. Keil, *Categorical effects in the perception of faces*, Cognition 1995 ([DOI](https://doi.org/10.1016/0010-0277(95)00669-X)).

> **Après les prototypes.** C'est le gain principal du prototype [fondu](02-prototypes-et-verifications.md#fondu), confirmé par le vérificateur : le rideau gris disparaît et le rythme devient régulier. Le vérificateur trouve, en 16 bits, une erreur de 5 niveaux au 99e centile et de 28 au maximum : `highp` reste obligatoire. Le reparamétrage du temps n'a pas été essayé.

<a id="t7"></a>
### T7 · Base d'éclairage sans halo (filtre guidé), recalée vers une lumière commune F_t

**À faire** · effort moyen · C9, C2, C7

- **Principe.** La clarté de chaque photo est séparée en une base et un détail ; la base vient d'un filtre guidé, qui préserve les arêtes, ou de moindres carrés pondérés. Après déformation, on vise la base F_t = (1 − t)·F_A + t·F_B : chaque source est corrigée de F_t − F_s, ou par le rapport F_t / F_s. La correction est nulle aux extrémités. Une base qui préserve les arêtes évite les halos d'un flou gaussien à la racine des cheveux, autour des lunettes et le long des sourcils (Chen et al., 2011).
- **Pourquoi.** L'ombrage basse fréquence diffère de 11 à 26 L* RMS entre A et B, avec des lumières venant de côtés opposés sur 4 paires, et son contraste tombe à 0,73 au milieu.
- **Coût et faisabilité.** Mesuré : filtre guidé à guide gris sur 768 × 768, rayon 8, en 23 ms sur CPU ; environ 3 fois plus avec un guide en couleur (estimation). Sur GPU, cela revient à six flous de boîte. Le calcul se fait une fois par photo.
- **Licence.** Méthodes publiées, implémentation maison.
- **Références.** X. Chen, M. Chen, X. Jin, Q. Zhao, *Face illumination transfer through edge-preserving filters*, CVPR 2011 ([DOI](https://doi.org/10.1109/CVPR.2011.5995473)) · K. He, J. Sun, X. Tang, *Guided Image Filtering*, TPAMI 2013 ([PDF](https://people.csail.mit.edu/kaiming/publications/pami12guidedfilter.pdf)) · Z. Farbman et al., *Edge-preserving decompositions for multi-scale tone and detail manipulation*, SIGGRAPH 2008 ([page](https://www.cs.huji.ac.il/~danix/epd/)) · Z. Liu, Y. Shan, Z. Zhang, *Expressive expression mapping with ratio images*, SIGGRAPH 2001 ([page](https://www.microsoft.com/en-us/research/publication/expressive-expression-mapping-ratio-images/)).

> **Après les prototypes : à reformuler.** Le vérificateur de [fondu](02-prototypes-et-verifications.md#fondu) a montré que viser F_t = (1 − t)·F_A + t·F_B **n'harmonise pas** l'éclairage. Pour la bande basse, cela revient exactement à un simple fondu : des lumières opposées s'aplatissent toujours au milieu. Le prototype utilisait une base gaussienne. Ce qui reste valable dans cette fiche, c'est la base sans halo. Pour harmoniser vraiment, il faut une autre lumière cible, par exemple par rééclairage ([T23](#t23)).

<a id="t8"></a>
### T8 · Domaine du gradient : équation de Poisson, coordonnées de valeur moyenne, gradients déplacés

**À évaluer** · effort moyen · C1, C3, C4, C9

- **Principe.** On reconstruit une image à partir d'un champ de gradients et de valeurs fixées au bord. Deux usages ici : coller sans couture un calque (intérieur de bouche, peau reconstituée sous une monture ou une frange) et prolonger les couleurs hors du détourage. Les coordonnées de valeur moyenne approchent la solution de Poisson pixel par pixel, sans système linéaire. Comme moteur de fondu principal, cette famille n'enlève pas la double exposition : il reste deux jeux de gradients non appariés.
- **Pourquoi.** Outil de raccord pour les calques et l'extension des couleurs, à évaluer quand ces calques existeront. À écarter comme méthode de fondu principale.
- **Coût et faisabilité.** Coordonnées de valeur moyenne : pour chaque pixel, une somme sur 100 à 300 points du bord, temps réel selon les auteurs. Poisson multigrille en WebGL2 : faisable mais complexe. Pour prolonger les couleurs, le push-pull suffit : 6 ms sur une image 768 × 768 en couleur (mesuré).
- **Licence.** Méthodes publiées, implémentation maison.
- **Références.** P. Pérez, M. Gangnet, A. Blake, *Poisson image editing*, ACM TOG 2003 ([DOI](https://doi.org/10.1145/1201775.882269)) · Z. Farbman et al., *Coordinates for instant image cloning*, ACM TOG 2009 ([page](https://www.cs.huji.ac.il/~danix/mvclone/)) · D. Mahajan et al., *Moving gradients*, ACM TOG 2009 ([PDF](https://cdfg.mit.edu/pdf/journal/2009-mahajan-moving-gradients-a-path-based-method-for-plausible-image.pdf)) · G. Schardong et al., *Neural Implicit Morphing of Face Images*, CVPR 2024 ([arXiv](https://arxiv.org/abs/2308.13888)).

<a id="t9"></a>
### T9 · Commutation locale des détails à temps variable

**À évaluer** · effort moyen · C2, C3, C4

- **Principe.** Au lieu de fondre partout les détails au même instant, chaque pixel passe de A à B autour d'un temps propre τ(x). Wu et Liu calculent ce temps par une coupe de graphe dans le volume espace-temps. Adaptation proposée :
  - ne commuter que les bandes fines ;
  - garder une fenêtre douce, d'au moins 0,15 en t ;
  - utiliser une carte τ(x) lisse, calculée une fois ou imposée par région (dents révélées par les lèvres, monture).
- **Pourquoi.** Évite qu'au milieu tous les détails soient à demi-contraste en même temps : chaque région change à son moment. Risque : un front visible qui balaie le visage, contraire à la règle « pas de changement brusque ». À tester seulement après le fondu multibande ([T5](#t5)), et sur les bandes fines.
- **Coût et faisabilité.** Carte τ par coupe de graphe sur une grille de 192 × 192 en JavaScript : quelques dizaines à quelques centaines de ms (estimation), ou quelques ms par bruit lisse. Une lecture de texture de plus par image.
- **Licence.** Méthode publiée, implémentation maison.
- **Références.** E. Wu, F. Liu, *Robust image metamorphosis immune from ghost and blur*, The Visual Computer 2013 ([DOI](https://doi.org/10.1007/s00371-012-0734-8)) · P. J. Burt, E. H. Adelson, 1983 (voir [T5](#t5)).

<a id="t10"></a>
### T10 · Calendriers par région et par composante

**À faire** · effort faible · C10, C3, C4, C2, C11

- **Principe.** Le t unique est remplacé par plusieurs courbes monotones, chacune égale à 0 au départ et à 1 à l'arrivée : pose, forme, expression de la bouche et des yeux, couleur de base, détails fins, calques (dents, monture). L'expression est pilotée par l'ouverture mesurée sur les repères et par les blendshapes eyeBlink et jawOpen, une fois calibrés. Ces courbes sont transmises comme attributs de sommet ou paramètres de calque. Forme et couleur se manipulent séparément en recherche sur la perception des visages depuis Rowland et Perrett (1995).
- **Pourquoi.** C'est la condition des calques et du fondu multibande. Garde-fous à tester : monotonie de chaque courbe, continuité, extrémités exactes, et aucune région qui « finit » visiblement avant les autres.
- **Coût et faisabilité.** Quelques attributs ou uniformes de plus : coût nul, en WebGL comme en Canvas.
- **Licence.** Sans objet : c'est un principe.
- **Références.** G. Wolberg, 1998 (voir [T2](#t2)) · D. A. Rowland, D. I. Perrett, *Manipulating facial appearance through shape and color*, IEEE CG&A 1995 ([DOI](https://doi.org/10.1109/38.403830)) · J. Liao et al., 2014, fig. 21 (voir [T1](#t1)) · I. Grishchenko et al., *Blendshapes GHUM*, 2023 ([arXiv](https://arxiv.org/abs/2309.05782)).

> **Après les prototypes.** Trois prototypes en appliquent une partie : la bascule des sourcils, des paupières et des lèvres entre 35 et 65 % ([fondu](02-prototypes-et-verifications.md#fondu)), l'ouverture de la bouche ([bouche-yeux](02-prototypes-et-verifications.md#bouche-yeux)) et les fenêtres des calques ([accessoires](02-prototypes-et-verifications.md#accessoires)). Effet mesuré par le vérificateur d'accessoires : quand lunettes, frange et sourcils basculent ensemble, le plus grand pas dans la bande des yeux augmente de 12 à 52 %. C'est exactement le garde-fou « aucune région qui finit avant les autres » à surveiller.

## Silhouette, détourage et cheveux

<a id="t11"></a>
### T11 · Silhouette interpolée par distances signées, alpha conservé jusqu'au rendu, couleurs prolongées

**À faire** · effort moyen · C1, C7, C13

- **Principe.**
  1. Calculer une fois, dans l'espace de chaque photo, la distance signée exacte au contour du détourage, puis la déformer par le même maillage.
  2. Interpoler les deux distances et en tirer la couverture de la tête.
  3. Ajouter une petite correction qui rend l'alpha exact aux extrémités.
  4. Prolonger les couleurs hors du masque par push-pull, pour que le bord n'aspire pas le blanc du fond.
  5. Ne composer sur blanc qu'à la toute fin.

  C'est l'interpolation de formes de Raya et Udupa (1990). Cohen-Or et al. (1998) montrent que distances et déformation guidée par des points se combinent sans faire correspondre les topologies.
- **Pourquoi.** C'est la cause bloquante n° 1. Dans le prototype hors ligne du diagnostic, les zones gris clair passent de 0,7–6,8 % à 0,1–0,6 % de l'image, sans pixel semi-transparent. Le liseré sombre qui reste le long de la mâchoire se traite avec l'alpha réel et la décontamination des couleurs du bord ([T12](#t12)), pas avec un seuil.
- **Coût et faisabilité.** Mesuré, une fois par photo : distance signée exacte sur 768 × 768 en 25 ms, push-pull en 6 ms. Sur GPU, l'algorithme d'inondation par sauts prend une dizaine de passes. Stockage en RG16 ou RG16F, ou encodé sur deux octets pour rester en WebGL1. Au rendu, deux lectures de texture de plus par pixel.
- **Licence.** Méthodes publiques, implémentation maison.
- **Références.** S. P. Raya, J. K. Udupa, *Shape-based interpolation of multidimensional objects*, IEEE TMI 1990 ([DOI](https://doi.org/10.1109/42.52980)) · D. Cohen-Or, D. Levin, A. Solomovici, *Three-dimensional distance field metamorphosis*, ACM TOG 1998 ([page](https://www.math.tau.ac.il/~dcor/Blend/blend.html)) · G. Turk, J. F. O'Brien, *Shape transformation using variational implicit functions*, SIGGRAPH 1999 ([page](https://faculty.cc.gatech.edu/~turk/morph/morph.html)) · P. F. Felzenszwalb, D. P. Huttenlocher, *Distance Transforms of Sampled Functions*, 2012 ([page](https://cs.brown.edu/people/pfelzens/dt/)) · G. Rong, T.-S. Tan, *Jump flooding in GPU*, I3D 2006 ([page](https://www.comp.nus.edu.sg/~tants/jfa.html)) · S. J. Gortler et al., *The Lumigraph* (push-pull), SIGGRAPH 1996 ([DOI](https://doi.org/10.1145/237170.237200)).

> **Après les prototypes.** Le prototype [silhouette](02-prototypes-et-verifications.md#silhouette), dans le vrai moteur, annonce un gris clair ramené de 2,6 à 0,23 % de l'image en médiane, avec des extrémités identiques octet pour octet. Ces chiffres sont **non vérifiés indépendamment**. Il garde l'alpha du détourage actuel ; le raffinement de [T12](#t12) n'est pas fait.

<a id="t12"></a>
### T12 · Détourage affiné sur l'appareil : filtre guidé et décontamination des couleurs du bord

**À faire** · effort faible · C13, C1, C5, C4

- **Principe.**
  1. Agrandir à 768 × 768 les cartes de confiance du segmenteur, calculées en 256 × 256 : cheveux, peau du visage, accessoires.
  2. Les affiner par filtre guidé, avec la photo comme guide. On obtient un alpha doux sur les mèches, au lieu d'un seuil à 0,45 dans une calotte polygonale.
  3. Estimer la vraie couleur du premier plan, pour retirer la teinte du fond (Forte 2021, qui approche Germer 2020 en quelques flous). Cela supprime les liserés clairs ou sombres.
- **Pourquoi.** Complète la silhouette par distances signées. Le diagnostic relève une calotte polygonale qui tranche les cheveux, un adoucissement de 2 px seulement et aucune décontamination. L'alpha réel est la condition pour que le gain de [T11](#t11) tienne. Attention : affiner le détourage change les portraits préparés, donc les extrémités ; c'est une décision produit (voir [02](02-prototypes-et-verifications.md#silhouette)).
- **Coût et faisabilité.** Mesuré : filtre guidé à guide gris sur 768 × 768, rayon 8, en 23 ms ; environ 3 fois plus avec un guide en couleur (estimation). L'estimation de la couleur du premier plan prendrait moins de 0,1 s sur CPU (estimation). Sur GPU, ce sont des flous de boîte, une fois par photo. Le matting en forme close de Levin et al. serait trop lent à cette taille dans un navigateur.
- **Licence.** Méthodes publiées, implémentation maison. Le code Photoroom sert seulement de référence ; sa licence n'a pas été vérifiée.
- **Références.** K. He, J. Sun, X. Tang, *Guided Image Filtering*, TPAMI 2013 (voir [T7](#t7)) · K. He, J. Sun, *Fast Guided Filter*, 2015 ([arXiv](https://arxiv.org/abs/1505.00996)) · T. Germer et al., *Fast Multi-Level Foreground Estimation*, ICPR 2020 ([arXiv](https://arxiv.org/abs/2006.14970)) · M. Forte, *Approximate Fast Foreground Colour Estimation*, ICIP 2021 ([DOI](https://doi.org/10.1109/ICIP42928.2021.9506164), [code](https://github.com/Photoroom/fast-foreground-estimation)) · A. Levin, D. Lischinski, Y. Weiss, *A closed-form solution to natural image matting*, TPAMI 2008 ([DOI](https://doi.org/10.1109/TPAMI.2007.1177)).

<a id="t13"></a>
### T13 · Modèles de détourage appris, exécutés sur l'appareil (HairSegmenter, MODNet)

**À évaluer** · effort moyen · C13, C1, C4

- **Principe.** Le seuil appliqué au masque 256 × 256 est remplacé par un masque de cheveux en 512 × 512 (HairSegmenter de MediaPipe) ou par un alpha appris (MODNet), puis affiné comme en [T12](#t12).
- **Pourquoi.** Gain probable sur les mèches fines, mais au prix d'un téléchargement de 6 à 26 Mo et d'un temps inconnu sur iPhone. À mesurer contre le filtre guidé seul, au banc à 768 px, sur les bords de cheveux.
- **Coût et faisabilité.** Latences publiées par Google sur Pixel 6, CPU puis GPU : HairSegmenter 57,9 et 52,1 ms ; SelfieMulticlass 217,8 et 71,2 ms. MODNet en ONNX pèse environ 26 Mo, 6,6 Mo en version quantifiée. Aucune mesure publiée dans Safari sur iPhone. Une inférence par photo.
- **Licence.** MediaPipe : Apache-2.0. MODNet : Apache-2.0 d'après le dépôt actuel, mais une ancienne version était sous CC BY-NC-SA. Vérifier la licence des poids exacts retenus.
- **Références.** Google, *MediaPipe Image Segmenter* ([page](https://developers.google.com/edge/mediapipe/solutions/vision/image_segmenter)) · Z. Ke et al., *MODNet*, AAAI 2022 ([code](https://github.com/ZHKKKe/MODNet), [ONNX](https://huggingface.co/Xenova/modnet)).

<a id="t14"></a>
### T14 · Cheveux en calque séparé, avec leur silhouette et leur calendrier ; coque 2,5D en 3D

**À évaluer** · effort élevé · C1, C4, C5

- **Principe.** Les cheveux forment un calque à part, avec leur silhouette par distances signées et leur propre calendrier. Dessous, une peau du front reconstituée est marquée « synthétisée ». En 3D, ce calque est plaqué sur une coque : ellipsoïde de crâne, crâne FLAME, ou enveloppe grossière tirée des silhouettes d'un scan multivue. La modélisation fine des mèches (Chai et al., 2012) et Barbershop (fondé sur un GAN) sont écartés.
- **Pourquoi.** Sur deux portraits, les cheveux occupent 50 à 81 % de l'ovale au-dessus des sourcils, et la 3D coupe la frange « au bol ». Le calque 2D est le plus rentable. La coque 3D demande une décision produit, au regard de la règle « pas de photo originale en fond ».
- **Coût et faisabilité.** Calque 2D : une texture et une passe de plus. Enveloppe de 64³ voxels à partir d'environ 6 vues : moins de 50 ms en JavaScript (estimation). Mèches et Barbershop : infaisables sur iPhone.
- **Licence.** Méthodes publiées. Barbershop dépend de StyleGAN2, sous licence NVIDIA non commerciale.
- **Références.** J. Liao et al., 2014, calques et désocclusion des cheveux (voir [T1](#t1)) · M. Chai et al., *Single-view hair modeling for portrait manipulation*, ACM TOG 2012 ([PDF](https://i.cs.hku.hk/~yzyu/publication/SingleViewHairModel-sig2012.pdf)) · P. Zhu et al., *Barbershop*, 2021 ([arXiv](https://arxiv.org/abs/2106.01505)) · A. Laurentini, *The visual hull concept for silhouette-based image understanding*, TPAMI 1994 ([DOI](https://doi.org/10.1109/34.273735)).

> **Après les prototypes.** Le calque frange du prototype [accessoires](02-prototypes-et-verifications.md#accessoires), vérifié, crée une couture nette sur le front et un disque sombre qui flotte sur la joue d'une paire. Il est à éteindre par défaut, puis à réévaluer après la silhouette, avec une aire minimale pour les pixels de cheveux isolés et une lisière progressive.

## Bouche, yeux, accessoires et zones jamais vues

<a id="t15"></a>
### T15 · Intérieur de bouche en calques rigides révélés par les lèvres

**À faire** · effort moyen · C3, C8

- **Principe.** Deux calques rigides : les dents du haut, liées au nez et à la mâchoire supérieure, et les dents du bas, liées au menton. Tous deux sont découpés par le contour intérieur courant des lèvres : les dents sont révélées, pas étirées.
  - Tant que l'ouverture reste sous 6 à 8 px, la cavité reste sombre et neutre.
  - Entre deux bouches ouvertes, on recale le bord des incisives, puis on passe d'une dentition à l'autre sur une fenêtre courte.
  - En 3D : deux arcades rigides derrière les lèvres.

  En réanimation faciale, aucune méthode n'étire l'intérieur d'une bouche fermée. Face2Face récupère une bouche dans la vidéo cible ; *Bringing Portraits to Life* transfère les régions cachées ; Geng et al. (2018) confient la bouche à un réseau ; GaussianAvatars ajoute à FLAME des dents rigides.
- **Pourquoi.** Corrige la « fermeture éclair » de dents miniatures et le fil blanc des dents de A visible jusqu'à 95 %. Le prototype hors ligne du diagnostic garde une échelle isotrope de 0,74 / 0,82 / 0,91, au lieu de 0,24 / 0,48 / 0,74. L'ouverture doit être lue sur les repères : sur teeth-smile, jawOpen ne vaut que 0,083 pour 32 px d'ouverture. La technique corrige aussi le décalage de la cavité 3D (C8), si les UV des arcades viennent des positions projetées aux extrémités.
- **Coût et faisabilité.** Deux quadrilatères texturés et un masque des lèvres : coût négligeable, aucun modèle. Une prothèse 3D de dents (Wu et al., 2016) est inutile : les deux photos fournissent des dents observées.
- **Licence.** Méthodes publiées ; rien à embarquer.
- **Références.** J. Thies et al., *Face2Face*, CVPR 2016 ([PDF](https://openaccess.thecvf.com/content_cvpr_2016/papers/Thies_Face2Face_Real-Time_Face_CVPR_2016_paper.pdf)) · H. Averbuch-Elor et al., *Bringing Portraits to Life*, ACM TOG 2017 ([page](https://hadarelor.github.io/bringingportraitstolife)) · J. Geng et al., *Warp-guided GANs for single-photo facial animation*, ACM TOG 2018 ([page](https://eprints.whiterose.ac.uk/138578/)) · S. Qian et al., *GaussianAvatars*, CVPR 2024 ([arXiv](https://arxiv.org/abs/2312.02069)) · C. Wu et al., *Model-based teeth reconstruction*, ACM TOG 2016 ([page](https://vcai.mpi-inf.mpg.de/projects/MZ/Papers/SGASIA2016_TR/page.html)).

> **Après les prototypes.** Dans le prototype [bouche-yeux](02-prototypes-et-verifications.md#bouche-yeux), vérifié, le seuil d'ouverture fonctionne : plus de dents miniatures ni de fil blanc. En revanche, les rangées y sont accrochées à la lèvre colonne par colonne, et non déplacées d'un bloc. Résultat : des dents déchirées, des rangées croisées et des fissures en escalier. « Rigide » doit vouloir dire une seule similitude par rangée.

<a id="t16"></a>
### T16 · Œil en calques : iris rond ancré aux repères, recouvert par une paupière pilotée

**À faire** · effort moyen · C4, C10

- **Principe.** L'iris est un disque, défini par son centre et 4 points du cercle (repères 468 à 477 de MediaPipe) :
  - sa position est interpolée ;
  - sa texture vient de la photo dont l'œil est ouvert : on ne fond jamais deux iris non alignés ;
  - entre deux yeux ouverts, les disques sont alignés avant le mélange.

  La paupière supérieure est une courbe interpolée qui masque l'iris et le blanc de l'œil. Son ouverture combine le contour et le blendshape eyeBlink calibré, qui ne vaut que 0,51 à 0,66 pour des yeux fermés regardant vers le bas. GazeDirector procède ainsi. En 3D, on utilise une sphère oculaire mise à l'échelle par l'iris.
- **Pourquoi.** Aujourd'hui, l'iris de A reste visible sous la paupière fermée de B jusqu'à 75–90 % du trajet. Le poids de B dans l'œil n'est que de 0,43 et 0,21 à 50 %, parce que l'aire du contour ne se referme pas.
- **Coût et faisabilité.** Un calque et un masque : coût négligeable. Aucun modèle de plus : les repères d'iris font déjà partie des 478 points.
- **Licence.** MediaPipe : Apache-2.0 ; méthodes publiées.
- **Références.** A. Ablavatski et al., *Real-time Pupil Tracking from Monocular Video for Digital Puppetry*, 2020 ([arXiv](https://arxiv.org/abs/2006.11341)) · Google Research, *MediaPipe Iris*, 2020 ([billet](https://research.google/blog/mediapipe-iris-real-time-iris-tracking-depth-estimation/)) · E. Wood et al., *A 3D Morphable Eye Region Model for Gaze Estimation*, ECCV 2016 ([PDF](https://www.cl.cam.ac.uk/~pr10/publications/eccv16.pdf)) · E. Wood et al., *GazeDirector*, CGF 2018 ([arXiv](https://arxiv.org/abs/1704.08763)) · Apple, *ARFaceAnchor.BlendShapeLocation* ([doc](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation)) · Google, *MediaPipe Face Landmarker* ([doc](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker)).

> **Après les prototypes.** Dans [bouche-yeux](02-prototypes-et-verifications.md#bouche-yeux), vérifié, l'iris fantôme disparaît sur un œil, mais un trait de cils déborde sur un œil d'une autre paire. Surtout, les blendshapes ne sont enregistrés ni dans les archives ZIP ni pour la paire de démonstration : sans eux, le calque des yeux est presque inactif. Il faut les archiver, ou n'activer le calque que s'ils sont présents.

<a id="t17"></a>
### T17 · Remplissage des zones jamais observées : petits modèles embarqués (MI-GAN) ou méthodes classiques (Telea, PatchMatch)

**À évaluer** · effort moyen · C4, C5, C1

- **Principe.** Une fois par photo, dans son espace, on remplit ce qui n'est jamais observé : la peau sous une monture et son ombre, le front sous une frange, une joue cachée sans symétrique utilisable. Pour les structures fines : Telea, Navier-Stokes ou PatchMatch. Pour les zones larges : MI-GAN. Chaque pixel rempli est marqué « synthétisé » et n'apparaît jamais à une extrémité où la source est observée.
- **Pourquoi.** Nécessaire aux calques de lunettes et de frange, et aux zones que ni A ni B n'observent. Comparer d'abord Telea, puis MI-GAN, sur la peau sous une monture. Toute sortie générative est un pixel synthétisé et doit être signalée comme telle.
- **Coût et faisabilité.** MI-GAN en 512 × 512, en application native : 539 ms sur iPhone 14 Pro Max, 1 131 ms sur iPhone X (chiffres des auteurs). Le modèle 256 × 256 traite 4 fois moins de pixels. Dans Safari, avec onnxruntime-web en WASM ou WebGPU, aucune mesure n'est publiée : probablement plus lent qu'en natif. LaMa-Big (51 millions de paramètres) est trop lourd. Telea prend quelques ms.
- **Licence.**
  - MI-GAN : code et poids sous licence MIT. Le modèle 256 est toutefois entraîné sur le jeu FFHQ, sous CC BY-NC-SA : risque à évaluer.
  - LaMa : Apache-2.0.
  - Telea : dans OpenCV (Apache-2.0), ou en implémentation maison.
- **Références.** A. Sargsyan et al., *MI-GAN*, ICCV 2023 ([code](https://github.com/Picsart-AI-Research/MI-GAN)) · R. Suvorov et al., *LaMa*, WACV 2022 ([code](https://github.com/advimman/lama)) · A. Telea, *An image inpainting technique based on the fast marching method*, 2004 ([PDF](https://webspace.science.uu.nl/~telea001/uploads/PAPERS/JGT04/paper.pdf)) · C. Barnes et al., *PatchMatch*, SIGGRAPH 2009 ([page](https://gfx.cs.princeton.edu/pubs/Barnes_2009_PAR/)) · OpenCV, tutoriel *inpaint* ([doc](https://docs.opencv.org/4.x/df/d3d/tutorial_py_inpainting.html)).

> **Après les prototypes.** [accessoires](02-prototypes-et-verifications.md#accessoires) remplit la peau sous la monture par un simple push-pull. Le vérificateur trouve une peau plate, sans pores, et un fantôme pâle de la monture, parce que le remplissage est trop clair dans l'ombre des yeux. La comparaison Telea / MI-GAN prévue ici reste à faire.

<a id="t18"></a>
### T18 · Lunettes et piercings en calque rigide, avec une opacité sur fenêtre

**À faire** · effort moyen · C4

- **Principe.** Le masque de la monture est l'intersection de la classe « accessoires » du segmenteur et d'une structure sombre et fine autour des yeux, affinée à 768 × 768 par filtre guidé. La peau dessous est reconstituée ([T17](#t17)) et marquée « synthétisée ». Le calque suit une similitude rigide, ancrée aux coins des yeux et à l'arête du nez, et non le maillage de la peau. Son opacité suit une fenêtre de temps. Si seul A porte des lunettes, l'alpha vaut exactement 0 à 100 %. On ne retire que la monture et son ombre : les verres déforment l'œil par réfraction et restent. Même schéma pour les piercings et les boucles d'oreille.
- **Pourquoi.** Aujourd'hui, la monture est perçue à 0,14 / 0,31 / 0,55 de son contraste à 25 / 50 / 75 %. Elle se plie (8 px RMS), reste translucide de 10 à 90 % et est coupée par l'ovale. La règle « des lunettes portées seulement par A ne survivent pas à 100 % » devient garantie par construction.
- **Coût et faisabilité.** La segmentation est déjà calculée par l'application. Raffinement : moins de 50 ms sur CPU (estimation). Rendu : un quadrilatère et une texture.
- **Licence.** MediaPipe : Apache-2.0 ; implémentation maison.
- **Références.** Google, *MediaPipe Image Segmenter*, modèle SelfieMulticlass (voir [T13](#t13)) · K. He, J. Sun, X. Tang, 2013 (voir [T7](#t7)) · J. Liao et al., 2014, masques et calques (voir [T1](#t1)).

> **Après les prototypes.** Gain confirmé par le vérificateur d'[accessoires](02-prototypes-et-verifications.md#accessoires) : une monture présente seulement dans B est presque invisible jusqu'à 25 %, puis nette et rigide dès 60–75 % (visibilité 0,05 / 0,08 / 0,46 / 0,94 / 0,98 à 10 / 25 / 50 / 75 / 90 %). La Surface 3D n'est pas encore traitée.

<a id="t19"></a>
### T19 · Réseaux dédiés à la suppression des lunettes et parsing facial entraîné sur CelebAMask-HQ

**À écarter** · effort moyen · C4

- **Principe.** Lyu et al. (2022) segmentent la monture et son ombre, puis les suppriment avec un réseau entraîné sur des données 3D synthétiques. Les modèles de parsing facial entraînés sur CelebAMask-HQ (BiSeNet, SegFormer) ont une classe dédiée aux lunettes.
- **Pourquoi.** Les meilleurs résultats publiés sont bloqués par leur licence. La classe « accessoires » de MediaPipe, une fois affinée, suffit pour un calque rigide. À réexaminer seulement si un modèle équivalent paraît sous licence ouverte.
- **Coût et faisabilité.** Taille du modèle de Lyu non publiée. Le BiSeNet de *face-parsing.PyTorch* est un réseau moyen, exécutable en ONNX dans un navigateur (non mesuré).
- **Licence.**
  - Le dépôt de Lyu 2022 n'a aucun fichier de licence : tous droits réservés par défaut, donc inutilisable.
  - CelebAMask-HQ est réservé à la recherche non commerciale, sans redistribution. Servir depuis une page publique des poids entraînés sur ce jeu pose un risque juridique, même si le code BiSeNet est sous MIT.
- **Références.** J. Lyu, Z. Wang, F. Xu, *Portrait Eyeglasses and Shadow Removal by Leveraging 3D Synthetic Data*, CVPR 2022 ([arXiv](https://arxiv.org/abs/2203.10474), [code](https://github.com/StoryMY/take-off-eyeglasses)) · CUHK MMLab, *CelebAMask-HQ* ([page](https://mmlab.ie.cuhk.edu.hk/projects/CelebA/CelebAMask_HQ.html)) · *face-parsing.PyTorch* ([code](https://github.com/zllrunning/face-parsing.PyTorch)).

## 3D, pose, éclairage et vues multiples

<a id="t20"></a>
### T20 · Modèle canonique, matrice de pose et blendshapes MediaPipe

**À faire** · effort faible · C6, C10, C14, C5

- **Principe.**
  - Pose : matrice fournie par MediaPipe, ou Procrustes 3D (Horn) sur les points rigides du modèle canonique. On interpole les formes ramenées de face, puis la rotation, puis on projette.
  - Garde : inversions des normales en repère canonique, plus un avertissement « surface non observée ».
  - Orientation des triangles : selon le modèle canonique.
  - Zones vues par aucune source : complétées par la carte de symétrie exacte du modèle et marquées « synthétisées ».
  - Blendshapes calibrés : utilisés pour les calendriers par région ([T10](#t10)).
- **Pourquoi.** C'est la capacité inexploitée la plus rentable. Résultats annoncés par les constructeurs des prototypes etape0 et visibilite-pose (**non vérifiés indépendamment**, voir l'encadré ci-dessous) :
  - pose à 2,2–3,4° de la matrice MediaPipe, contre 14–16° avec l'ancien repère ;
  - vraies inversions en repère canonique sous 0,015 % ;
  - la paire refusée passe la nouvelle garde, avec au plus 1,25 % de texture non observée.
- **Coût et faisabilité.** Tout est déjà chargé avec le modèle `face_landmarker.task` : moins de 1 ms de calcul, aucun nouveau modèle.
- **Licence.** Apache-2.0.
- **Références.** Y. Kartynnik et al., *Real-time Facial Surface Geometry from Monocular Video on Mobile GPUs*, 2019 ([arXiv](https://arxiv.org/abs/1907.06724)) · Google, *MediaPipe Face Landmarker* (voir [T16](#t16)) · B. K. P. Horn, *Closed-form solution of absolute orientation using unit quaternions*, JOSA A 1987 ([DOI](https://doi.org/10.1364/JOSAA.4.000629)) · I. Grishchenko et al., *Blendshapes GHUM*, 2023 (voir [T10](#t10)).

> **Après les prototypes.** La garde canonique d'[etape0](02-prototypes-et-verifications.md#etape0) accepte les 10 paires, mais elle n'est **pas vérifiée indépendamment**. Dans [visibilite-pose](02-prototypes-et-verifications.md#visibilite-pose), le vérificateur confirme la profondeur 2D et le trajet de pose (plis 2D ramenés à 0). Il trouve trois limites :
> - la pondération par visibilité en 3D crée des taches et une bascule brutale près de 100 % ;
> - la complétion par symétrie n'apporte rien de visible ;
> - le nouveau calcul de pose change les seuils de la capture.
>
> L'écart de 2,2–3,4° à la matrice MediaPipe n'a pas été revérifié.

<a id="t21"></a>
### T21 · Tête complète FLAME 2023 Open, ajustée sur les repères MediaPipe

**À évaluer** · effort élevé · C1, C3, C4, C5, C9, C10

- **Principe.** Un ajustement de Gauss-Newton règle la pose, la mâchoire, une centaine de coefficients de forme et une cinquantaine d'expression. Il s'appuie sur 105 repères MediaPipe déjà mis en correspondance avec le modèle FLAME. Des corrections par sommet rendent les 478 repères exacts aux extrémités. Pendant le morphing, la forme est interpolée dans l'espace de FLAME, l'expression et la pose selon leurs propres calendriers, et la texture reste celle des photos projetées. FLAME apporte un crâne, des oreilles et un cou, des globes oculaires, une mâchoire articulée qui peut porter les arcades dentaires, et des normales cohérentes pour l'éclairage.
- **Pourquoi.** C'est le seul modèle de tête ouvert qui comble, en 3D, l'absence de crâne, d'oreilles, de cou et d'yeux : la surface actuelle ne couvre que 51 à 61 % de la tête. Limites :
  - il ne modélise pas les cheveux ;
  - l'ajustement sur des repères 2D est ambigu en profondeur ;
  - sur le visage seul, il apporte peu face au modèle canonique.

  À évaluer seulement si la Surface 3D reste un mode du produit.
- **Coût et faisabilité.** Mesuré : une itération de 956 résidus pour 160 inconnues coûte 10 ms, soit environ 0,2 s par photo pour 20 itérations ; 0,2 à 0,6 s sur iPhone selon le modèle (estimation). Mémoire : environ 9 Mo en 32 bits (4,5 Mo en 16 bits) avec 100 composantes de forme et 50 d'expression ; les bases complètes de FLAME 2020 pèsent environ 24 Mo.
- **Licence.**
  - FLAME 2023 Open est sous CC-BY-4.0 depuis novembre 2025, avec attribution et citation.
  - Sa licence interdit toutefois les usages pornographiques et la création de contenus « faux, trompeurs ou diffamatoires ». Il faut faire valider qu'un morphing entre deux personnes réelles n'entre pas dans ce cas.
  - Les autres versions de FLAME sont non commerciales et non redistribuables.
  - La correspondance des 105 points fournie par le dépôt SMIRK (MIT) est définie pour FLAME 2020 : sa compatibilité avec la version 2023 Open est à vérifier.
- **Références.** T. Li et al., *Learning a model of facial shape and expression from 4D scans* (FLAME), ACM TOG 2017 ([page](https://flame.is.tue.mpg.de/)) · MPI-IS, licence du modèle FLAME 2023 Open ([page](https://flame.is.tue.mpg.de/modellicense.html)) · G. Retsinas et al., plongement de 105 points MediaPipe sur FLAME, dépôt SMIRK ([code](https://github.com/georgeretsi/smirk/tree/main/assets/mediapipe_landmark_embedding)) · W. Zielonka, T. Bolkart, J. Thies, *Metrical Photometric Tracker*, ECCV 2022 ([code](https://github.com/Zielon/metrical-tracker)) · S. Qian et al., *GaussianAvatars* (voir [T15](#t15)).

<a id="t22"></a>
### T22 · Régresseurs 3D appris (DECA, EMOCA, SMIRK, 3DDFA_V2), exécutés par ONNX Runtime Web

**À écarter** · effort élevé · C10, C3, C4

- **Principe.** Un réseau de neurones prédit la pose, la forme et l'expression (paramètres FLAME ou d'un modèle de type BFM) à partir du recadrage du visage.
- **Pourquoi.** Les 478 repères et les 52 blendshapes fournissent déjà l'essentiel. Une expression plus fine ne justifie ni le risque de licence ni le poids à télécharger. Si un modèle 3D devient nécessaire, préférer l'ajustement de FLAME 2023 Open ([T21](#t21)).
- **Coût et faisabilité.** SMIRK compte 3,6 millions de paramètres, contre 26,8 pour DECA et 51,4 pour EMOCAv2. 3DDFA_V2 : 3,27 millions de paramètres, environ 6,2 ms sur un CPU de bureau. Aucune latence publiée dans Safari sur iPhone ; onnxruntime-web fonctionne en WASM sur tous les iOS récents, en WebGPU seulement sur iOS 26 et plus.
- **Licence.**
  - DECA et EMOCA : licence MPI non commerciale, redistribution interdite, donc incompatibles avec une page publique.
  - SMIRK : code sous MIT, mais il exige le modèle FLAME 2020, non commercial, et ses poids sont entraînés sur des jeux de recherche.
  - 3DDFA_V2 : code sous MIT, mais modèle dérivé du BFM, sous licence non commerciale.
- **Références.** DECA ([code](https://github.com/yfeng95/DECA)) · EMOCA ([code](https://github.com/radekd91/emoca)) · G. Retsinas et al., *SMIRK*, CVPR 2024 ([arXiv](https://arxiv.org/abs/2404.04104), [code](https://github.com/georgeretsi/smirk)) · J. Guo et al., *3DDFA_V2*, ECCV 2020 ([code](https://github.com/cleardusk/3DDFA_V2)) · Université de Bâle, *Basel Face Model* ([page](https://faces.dmi.unibas.ch/bfm/)) · WebKit, *WebKit Features in Safari 26.0* ([billet](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/)) · *ONNX Runtime Web* ([doc](https://onnxruntime.ai/docs/tutorials/web/)).

<a id="t23"></a>
### T23 · Rééclairage par harmoniques sphériques d'ordre 2 et albédo approché par rapport d'images

**À évaluer** · effort moyen · C9, C2, C5

- **Principe.**
  1. Avec les normales du maillage, estimer sur la peau 9 coefficients d'éclairage par canal (harmoniques sphériques), qui décrivent l'éclairage diffus à environ 1 % près.
  2. En déduire l'ombrage de chaque source.
  3. Rééclairer chaque source par le rapport entre l'ombrage visé, interpolé, et le sien (Wen et al., 2003).

  En 3D, l'ombrage visé tourne avec la tête. Les hautes fréquences des photos restent intactes, et le rapport vaut 1 aux extrémités. Variante non paramétrique, plus robuste aux erreurs de géométrie : Shu et al. (2017).
- **Pourquoi.** C'est le levier propre à la 3D : en rotation, l'éclairage figé dans les photos ne suit pas la tête. En 2D, la base guidée de [T7](#t7) coûte moins. Risque : sur une seule photo, ombres portées, reflets et maquillage faussent l'albédo.
- **Coût et faisabilité.** Mesuré : ajustement sur 150 000 pixels en 13 ms. Au rendu, 9 multiplications-additions par pixel. Les normales MediaPipe sont grossières : rester à l'ordre 2 au plus, et sur la peau du visage.
- **Licence.** Méthodes publiées, implémentation maison.
- **Références.** R. Ramamoorthi, P. Hanrahan, *An Efficient Representation for Irradiance Environment Maps*, SIGGRAPH 2001 ([page](https://graphics.stanford.edu/papers/envmap/)) · R. Basri, D. W. Jacobs, *Lambertian reflectance and linear subspaces*, TPAMI 2003 ([DOI](https://doi.org/10.1109/TPAMI.2003.1177153)) · Z. Wen, Z. Liu, T. S. Huang, *Face Relighting with Radiance Environment Maps*, CVPR 2003 ([PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr-2002-111.pdf)) · A. Shashua, T. Riklin-Raviv, *The quotient image*, TPAMI 2001 ([DOI](https://doi.org/10.1109/34.908964)) · Z. Shu et al., *Portrait Lighting Transfer Using a Mass Transport Approach*, ACM TOG 2017 ([page](https://www3.cs.stonybrook.edu/~cvl/content/portrait-relighting/prl.html)).

> **Après les prototypes.** Comme la lumière commune de [T7](#t7) n'harmonise pas l'éclairage, cette fiche est la piste restante pour [C9](01-diagnostic-morphing.md#c9). Elle n'a pas été essayée.

<a id="t24"></a>
### T24 · Textures multivues pondérées par visibilité, angle et résolution (Unstructured Lumigraph)

**À évaluer** · effort élevé · C5, C1, C10

- **Principe.** Pour chaque sommet et chaque vue disponible (A, B, vues du scan), un poids combine trois facteurs : visibilité dans la vue, pénalité d'angle et résolution. Les poids sont normalisés sur les meilleures vues, et une vue où le point est caché est exclue. On mélange d'abord les vues d'une même personne, puis les deux personnes selon t. Les écarts de couleur entre vues sont nivelés, à la manière de Waechter et al. (2014).
- **Pourquoi.** Généralise les poids de visibilité de [C5](01-diagnostic-morphing.md#c5), et texture les zones cachées avec des vues réellement observées plutôt que par symétrie. Mais le chemin de capture multivue n'est pas testé. À engager après la visibilité à deux sources.
- **Coût et faisabilité.** Poids calculés une fois en quelques ms. Au rendu, 2 à 4 vues par personne, dans la limite des 16 unités de texture de tous les iOS recensés. Mémoire : 2,4 Mo par vue 768 × 768.
- **Licence.** Méthodes publiées. Le code *mvs-texturing* est sous BSD-3-Clause, mais son README signale un brevet américain sur l'algorithme principal : ne pas le reprendre tel quel pour un usage commercial.
- **Références.** C. Buehler et al., *Unstructured Lumigraph Rendering*, SIGGRAPH 2001 ([PDF](https://www.eecs.harvard.edu/~sjg/papers/ulr.pdf)) · M. Waechter, N. Moehrle, M. Goesele, *Let There Be Color!*, ECCV 2014 ([DOI](https://doi.org/10.1007/978-3-319-10602-1_54), [code](https://github.com/nmoehrle/mvs-texturing)).

## Approches génératives

Les deux fiches suivantes jugent ces méthodes pour le seul morphing A → B entre deux photos, avec extrémités exactes et calcul sur l'appareil. Les modes génératifs retenus le 27 novembre sont évalués dans [04](04-mode1-changement-de-visage.md), [05](05-mode2-embellissement.md) et [06](06-visage-oppose.md), avec d'autres règles de calcul ; licences et droit dans [07](07-faisabilite-licences-droit.md).

<a id="t25"></a>
### T25 · Interpolation dans l'espace latent d'un StyleGAN (inversion e4e et PTI, morphings de type MIPGAN)

**À écarter** · effort très élevé · C2, C3, C4, C1

- **Principe.** A et B sont projetés dans l'espace latent du générateur : un encodeur (e4e), puis un ajustement du générateur par image (PTI). On interpole les codes et on génère chaque image. Avantage théorique : pas de double exposition, et des dents, des yeux et des cheveux plausibles à chaque instant.
- **Pourquoi.** Incompatible avec les règles de ce morphing :
  - extrémités non exactes, à cause de l'erreur d'inversion et du cadrage imposé par le jeu FFHQ ;
  - tous les pixels synthétisés ;
  - cheveux et fond inventés, identité qui dérive.

  MIPGAN optimise d'ailleurs l'identité pour tromper la reconnaissance faciale : c'est un outil d'attaque biométrique. Enfin, il faudrait un serveur GPU, exclu par la règle du projet à la date de l'étude.
- **Coût et faisabilité.** Générateur StyleGAN2 en 1024 px : 28,27 millions de paramètres et 143,15 milliards de multiplications-additions par image. MobileStyleGAN : 8,01 millions et 15,09 milliards. L'inversion PTI ajuste le générateur par optimisation sur GPU, hors de portée de Safari sur iPhone.
- **Licence.** StyleGAN2 et StyleGAN2-ADA : licence NVIDIA, usage non commercial (recherche ou évaluation). FFHQ : CC BY-NC-SA 4.0.
- **Références.** T. Karras et al., *Analyzing and Improving the Image Quality of StyleGAN*, CVPR 2020 ([arXiv](https://arxiv.org/abs/1912.04958)) · NVIDIA, licence de StyleGAN2-ADA ([code](https://github.com/NVlabs/stylegan2-ada-pytorch)) · O. Tov et al., *e4e*, SIGGRAPH 2021 ([arXiv](https://arxiv.org/abs/2102.02766)) · D. Roich et al., *Pivotal Tuning (PTI)*, ACM TOG 2022 ([arXiv](https://arxiv.org/abs/2106.05744)) · H. Zhang et al., *MIPGAN*, IEEE T-BIOM 2021 ([arXiv](https://arxiv.org/abs/2009.01729)) · S. Belousov, *MobileStyleGAN*, 2021 ([arXiv](https://arxiv.org/abs/2104.04767)).

<a id="t26"></a>
### T26 · Morphing par diffusion (DiffMorpher, IMPUS, FreeMorph)

**À écarter** · effort très élevé · C2, C3, C4, C1

- **Principe.** A et B sont inversés dans l'espace latent d'un modèle de diffusion de type Stable Diffusion :
  - DiffMorpher entraîne une petite adaptation (LoRA) par image ;
  - IMPUS optimise des plongements de texte et des LoRA ;
  - FreeMorph s'en passe.

  On interpole ensuite les latents et l'attention, puis on débruite chaque image intermédiaire. IMPUS choisit les pas pour que les écarts perçus soient constants.
- **Pourquoi.** Rien n'est exécutable sur l'appareil. Les extrémités sont reconstruites, donc pas exactes, et tous les pixels sont synthétisés. Seule l'idée d'IMPUS, des pas perçus constants, est reprise dans [T6](#t6), avec une mesure qui tourne sur l'appareil.
- **Coût et faisabilité.**
  - DiffMorpher : une LoRA entraînée en 200 pas, environ 20 s par image 512 × 512 sur une carte A100, puis des dizaines de pas de débruitage par image intermédiaire.
  - FreeMorph : moins de 30 s sur A100 selon les auteurs, environ 90 s sur RTX 3090 selon une mesure tierce (AlignMorph).
  - Stable Diffusion dans le navigateur : environ 7 Go de mémoire et plusieurs minutes par image sur un Mac de 8 Go.

  Entraîner une LoRA dans Safari est impossible, et un onglet d'iPhone dispose de bien moins de mémoire.
- **Licence.** Modèles de base sous licences de type OpenRAIL ; licences des codes variables. Sans objet, puisque la piste est écartée.
- **Références.** K. Zhang et al., *DiffMorpher*, CVPR 2024 ([arXiv](https://arxiv.org/abs/2312.07409)) · Z. Yang et al., *IMPUS*, ICLR 2024 ([arXiv](https://arxiv.org/abs/2311.06792)) · Y. Cao et al., *FreeMorph*, ICCV 2025 ([arXiv](https://arxiv.org/abs/2507.01953)) · *AlignMorph*, 2026 ([arXiv](https://arxiv.org/abs/2609.24330)) · MLC, *Web Stable Diffusion* ([démo](https://websd.mlc.ai/)).

## Rendu et mesure

<a id="t27"></a>
### T27 · Rendu WebGL2 : mipmaps, filtrage anisotrope, précision `highp`, textures RGBA16F

**À faire** · effort faible · C14, C7

- **Principe.**
  - Créer un contexte WebGL2.
  - Pour les photos : mipmaps trilinéaires et filtrage anisotrope.
  - Coordonnées de texture et calculs de couleur en `highp`.
  - Bandes de fréquence et distances signées en RGBA16F ou RG16F, des formats filtrables.
  - Faire passer les extrémités par le même filtre que les positions intermédiaires, sauf court-circuit exact explicite.
- **Pourquoi.** Évite le crénelage, la perte de netteté juste après 0 % et les coordonnées de texture en 16 bits sur iPhone. C'est aussi la condition du fondu multibande, d'OKLab et des distances signées : en 16 bits, l'aller-retour OKLab atteint 21/255 d'erreur (mesuré).
- **Coût et faisabilité.** WebGL2 est disponible dans Safari depuis iOS 15. Un rendu à 768 px est possible ; cadence et mémoire restent à mesurer sur iPhone.
- **Licence.** Sans objet.
- **Références.** Khronos, *WebGL 2.0 Specification* ([page](https://registry.khronos.org/webgl/specs/latest/2.0/)) · web3dsurvey, statistiques d'extensions WebGL2 sur iOS : `EXT_color_buffer_float` ≈ 100 %, `OES_texture_float_linear` 56 %, `EXT_texture_filter_anisotropic` ≈ 100 % ([page](https://web3dsurvey.com/webgl2/extensions/OES_texture_float_linear)).

> **Après les prototypes.** [etape0](02-prototypes-et-verifications.md#etape0) ajoute les mipmaps (avec un biais de −0,5), la précision `highp` des coordonnées de texture et le repli WebGL1. Le crénelage au milieu du trajet recule (+1,3 dB à 512 px, +3,1 dB à 384 px), mais la chute de netteté juste après 0 % ne change pas : elle vient du rééchantillonnage sous le pixel, pas du filtrage. Ces chiffres sont **non vérifiés indépendamment**.

<a id="t28"></a>
### T28 · Métriques perceptives pour le banc : SSIM par région, coïncidence des arêtes, LPIPS

**À évaluer** · effort moyen · C12

- **Principe.** Compléter les contrôles d'invariants par des mesures de qualité perçue, région par région (yeux, bouche, front, bords) :
  - SSIM entre images successives et avec les extrémités ;
  - part d'arêtes appariées ;
  - régularité des pas ;
  - LPIPS, calculé au banc dans le harnais Chrome grâce à onnxruntime-web.
- **Pourquoi.** [C12](01-diagnostic-morphing.md#c12) : les contrôles actuels vérifient des invariants, pas la qualité perçue. Ces métriques ne remplacent ni le jugement humain (choix forcé sur les 10 paires) ni le protocole Safari/iPhone.
- **Coût et faisabilité.** Hors appareil, au banc. LPIPS-AlexNet est un petit réseau, exécutable en ONNX dans Chrome ; SSIM est trivial en Python.
- **Licence.** LPIPS : BSD-2-Clause.
- **Références.** Z. Wang et al., SSIM, 2004 (voir [T1](#t1)) · R. Zhang et al., *The Unreasonable Effectiveness of Deep Features as a Perceptual Metric (LPIPS)*, CVPR 2018 ([arXiv](https://arxiv.org/abs/1801.03924), [code](https://github.com/richzhang/PerceptualSimilarity)) · Z. Yang et al., *IMPUS*, 2024 (voir [T6](#t6)).

<a id="retour-prototypes"></a>
## Ce que les prototypes ont confirmé ou contredit

Récapitulatif des encadrés « Après les prototypes », au 27 novembre 2026. Détails dans [02](02-prototypes-et-verifications.md).

| Fiche | Prototype | Résultat | Vérifié ? |
| --- | --- | --- | --- |
| [T5](#t5) multibande | fondu | netteté à 50 % : 0,60 → 0,79 avec limite de gain ; la version sans limite durcit les fantômes | oui |
| [T6](#t6) OKLab | fondu | gain principal confirmé (rideau gris supprimé, rythme régulier) ; `highp` obligatoire | oui |
| [T7](#t7) lumière commune | fondu | **contredit** : la cible linéaire F_t n'harmonise pas l'éclairage | oui |
| [T10](#t10) calendriers | fondu, bouche-yeux, accessoires | utiles, mais les bascules simultanées concentrent la transition vers 45–60 % | oui |
| [T11](#t11) distances signées | silhouette | gris clair 2,6 → 0,23 % | **non** |
| [T14](#t14) calque cheveux | accessoires (frange) | couture et disque sombre : à éteindre | oui |
| [T15](#t15) bouche en calques | bouche-yeux | seuil d'ouverture validé ; rangées accrochées colonne par colonne : à refaire | oui |
| [T16](#t16) œil en calques | bouche-yeux | gain sur un œil, cils qui débordent sur un autre ; blendshapes absents des archives | oui |
| [T17](#t17) remplissage | accessoires (push-pull) | peau plate et fantôme pâle de la monture | oui |
| [T18](#t18) lunettes rigides | accessoires | gain confirmé, en Morphing complet seulement | oui |
| [T20](#t20) modèle canonique | etape0, visibilite-pose | garde : 10 paires sur 10 (non vérifié) ; plis 2D ramenés à 0 (vérifié) ; visibilité 3D à éteindre (vérifié) | en partie |
| [T27](#t27) WebGL2 | etape0 | crénelage réduit ; chute de netteté après 0 % inchangée | **non** |

Fiches sans prototype à ce jour : T1, T2, T4, T8, T9, T12, T13, T21, T23, T24 et T28. T3, T19, T22, T25 et T26 sont écartées.

<a id="pieges"></a>
## Pièges à éviter

1. **Flux optique générique.** Ne pas réessayer un flux optique générique (DIS, Farnebäck, Horn-Schunck sur les intensités) entre deux identités. La littérature (Liao 2014) et la mesure de cette campagne (sourcils dégradés de 11,6 à 15,2 px) concordent.
2. **Pyramide aux mêmes poids.** Une pyramide laplacienne avec les mêmes poids à toutes les bandes redonne exactement le fondu linéaire. Seuls un calendrier propre à chaque bande et la conservation de la variance changent le résultat.
3. **Variance conservée.** Le mélange à variance conservée amplifie aussi le bruit, les blocs JPEG et les arêtes déjà alignées. Borner le gain (environ 1,2), le réserver aux zones observées dans les deux sources et aux détails non structurés, et juger à l'œil : une netteté supérieure à celle des photos peut signaler une sur-accentuation.
4. **Précision sur iPhone.** En 16 bits (`mediump`), l'aller-retour sRGB → OKLab → sRGB atteint 21/255 d'erreur (mesuré par émulation), et des coordonnées de texture en 16 bits décalent l'échantillonnage. Utiliser `highp` dans les shaders de fragment, ou court-circuiter exactement les extrémités.
5. **Textures flottantes sur iOS.** `OES_texture_float_linear` n'est présent que sur 56 % des appareils iOS recensés. Stocker bandes, champs et distances en RGBA16F ou RG16F, filtrables en WebGL2, ou en entiers encodés ; jamais en RGBA32F filtré.
6. **WebGPU.** Il n'existe que sur iOS et iPadOS 26 et plus (Safari 26). Toute étape WebGPU doit rester optionnelle, avec un repli WebGL2 ou WASM.
7. **Liao 2014 et les extrémités.** Sans amortissement, son rendu itératif ne reproduit pas les images d'origine aux extrémités (fig. 11 de l'article). Il faut un court-circuit exact à 0 et 100 %, ou un champ résiduel ajouté au maillage MediaPipe.
8. **Liao 2014 et les discontinuités.** La méthode gère mal les correspondances discontinues (désocclusion des cheveux, parallaxe), selon ses auteurs. Les masques d'exclusion et les calques (cheveux, cavités, lunettes) sont indispensables ; sans eux, on risque des tourbillons dans les zones peu texturées.
9. **Licences des poids.** Servir des poids depuis une page publique revient à les redistribuer. Sont bloquants :
   - DECA, EMOCA et FLAME hors version Open : licences MPI non commerciales, sans redistribution ;
   - le BFM : non commercial ;
   - StyleGAN2 : licence NVIDIA non commerciale ;
   - les modèles entraînés sur CelebAMask-HQ ou FFHQ : jeux non commerciaux ;
   - Lyu 2022 : aucune licence.
10. **FLAME 2023 Open.** La licence est CC-BY-4.0, mais elle interdit les contenus « faux, trompeurs ou diffamatoires ». Faire valider l'usage « morphing entre deux personnes réelles » avant de l'embarquer, avec attribution et lien vers la licence.
11. **Pixels synthétisés.** Toute zone remplie, par remplissage, symétrie, Poisson ou génératif, est synthétisée. La tracer dans un canal de provenance, pouvoir l'afficher, et vérifier qu'elle vaut zéro aux extrémités où la source est observée.
12. **Fenêtres de bascule courtes.** Pour les dents, la monture ou les détails fins, la règle « éviter les changements brusques de source » impose une durée minimale, de l'ordre de 0,15 à 0,3 en t. Préférer un mouvement (révélation par les lèvres, glissement) à un fondu sur place.
13. **Blendshapes à calibrer.** Sur teeth-smile, jawOpen vaut 0,083 pour 32 px d'ouverture, et eyeBlink ne vaut que 0,51 à 0,66 pour des yeux fermés regardant vers le bas. Les combiner à l'ouverture mesurée sur les repères, ne jamais les utiliser seuls.
14. **Verres de lunettes.** Ils réfractent l'œil, dont la taille et la position apparentes changent. Retirer la monture et son ombre, sans chercher à effacer les verres ni à retrouver l'œil nu derrière un verre fort.
15. **Albédo sur une seule photo.** Ombres portées, reflets et maquillage faussent l'estimation de l'éclairage. Rester à l'ordre 2 au plus, sur la peau, et corriger par rapport, pour que la correction soit nulle aux extrémités.
16. **Profondeur MediaPipe.** MediaPipe extrapole les repères cachés, et son z n'a pas de vérité terrain au-delà d'environ 25°. Ne pas s'en servir comme profondeur fiable pour la visibilité sans test de face arrière ni limite d'étirement.
17. **Mémoire de l'iPhone.** Une texture 768 × 768 en RGBA16F pèse 4,7 Mo ; deux pyramides complètes, environ 13 Mo. Les modèles ONNX (6 à 26 Mo et plus) et le tas WASM s'y ajoutent : charger à la demande, libérer les sessions, mesurer sur appareil.
18. **Bascule d'identité.** Un pas perçu constant ne supprime pas la bascule perçue de l'identité vers le milieu (Beale et Keil, 1995). Ne pas la combattre en ralentissant excessivement le milieu.
19. **Coûts mesurés ailleurs.** Les coûts de cette étude viennent de Node 24 sur Apple M3 Pro ; Safari sur iPhone peut être 1 à 3 fois plus lent selon le modèle. Les latences publiées sur d'autres plates-formes (Pixel 6, applications natives) ne remplacent pas le protocole Safari/iPhone ([C12](01-diagnostic-morphing.md#c12)).
