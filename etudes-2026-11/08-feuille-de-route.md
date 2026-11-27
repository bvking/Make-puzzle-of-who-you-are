# 08 — Feuille de route

Synthèse du 27 novembre 2026, établie à partir des rapports [01](01-diagnostic-morphing.md) à [07](07-faisabilite-licences-droit.md). **Elle n'apporte aucune mesure nouvelle** : chaque chiffre vient d'un rapport, avec son statut de vérification. Les efforts sont des **estimations de la rédaction** (faible, moyen, élevé, très élevé), sauf quand un rapport en donne une, ce qui est alors signalé.

Voir aussi : [README du dossier](README.md) · [02 — Prototypes et vérifications](02-prototypes-et-verifications.md) · [05 — Mode 2](05-mode2-embellissement.md) · [06 — Visage opposé](06-visage-oppose.md) · [07 — Faisabilité, licences, droit](07-faisabilite-licences-droit.md)

**Statuts.** *Vérifié* : mesuré à nouveau par un vérificateur indépendant. *Corrigé* : version du vérificateur, différente de celle annoncée au départ. *Non vérifié indépendamment* : chiffre du seul constructeur (etape0, silhouette). *Estimé* : extrapolation d'un rapport, sans mesure. *Rédaction* : déduction propre à ce document.

**Numérotation.** A.1, B.2, C.3… désignent les actions de cette feuille de route, et E.1, E.2… les décisions. C1 à C15, sans point, restent les causes du [diagnostic](01-diagnostic-morphing.md).

**Paires.** cm, ts, ol, bf et ce désignent les cinq portraits du banc de morphing ([01](01-diagnostic-morphing.md#banc)) ; « ts→bf » va de ts à bf. p01 (cm) et p02 (ts), portraits officiels de personnalités politiques, n'ont servi qu'à ce banc et ont été exclus de tous les essais génératifs.

## L'essentiel

- **Trois préalables décisifs, à lancer tout de suite :**
  1. vérifier indépendamment etape0 et silhouette, avec la même méthode que les quatre autres prototypes ;
  2. faire un essai sur un vrai iPhone : protocole Safari/iPhone pour les moteurs de morphing, et page du banc génératif servie en HTTPS. Aucune mesure n'a encore été faite sur un appareil ;
  3. faire juger les animations par des humains, à vitesse réelle.
- **Morphing existant ([A](#a)).** Fusionner dans l'ordre etape0 → visibilite-pose (2D) → fondu (OKLab seul) → accessoires (lunettes) → bouche-yeux (variante a) → silhouette → bandes de fondu (WebGL). Chaque étape a ses drapeaux à allumer et à éteindre : les branches publiées ont tout allumé.
- **Mode 2 ([B](#b)).** Commencer par la retouche classique « R2 sûr » sur l'appareil, avec âge déclaré, mention et marquage. FRAN en mode différentiel ne vient qu'en option, calculé sur un ordinateur, après un avis juridique.
- **Mode 1 ([C](#c)).** Commencer par la couche « expression contraire », calculée en quelques images clés sur un ordinateur, puis jouée sur l'iPhone. Les options qui changent l'identité restent de la recherche.
- **Plate-forme ([D](#d)).** Le léger sur l'iPhone ; le génératif en option explicite, sur un ordinateur, dans Chrome. Un serveur gratuit seulement si nécessaire : jamais Colab, et avec le RGPD complet.
- **Décisions ([E](#e)).** Deux d'entre elles conditionnent tout le reste : « usage privé de recherche ou site public » (E.1) et « où calculer le génératif » (E.2).

### Ordre global proposé

| Rang | Action | Gain attendu (statut) | Effort | Condition |
| --- | --- | --- | --- | --- |
| 1 | [A.0](#a-0) Vérifier etape0 et silhouette | lève la réserve sur deux branches, dont celle qui traite la cause bloquante C1 | moyen | — |
| 2 | [D.1](#d-1) Essai sur un vrai iPhone | première mesure sur appareil ; tranche la faisabilité de chaque option | faible à moyen | un iPhone sous iOS 26 et un certificat HTTPS |
| 3 | [A.1](#a-1) etape0, puis [A.2](#a-2) visibilite-pose 2D | extrémités 3D exactes, 10 paires acceptées sur 10 (non vérifié indépendamment) ; plis 2D de 66–564 px à 0 (vérifié) | moyen (conflits à résoudre) | rang 1 pour etape0 |
| 4 | [A.3](#a-3) fondu, OKLab seul | plus de rideau gris sur les cheveux sombres, rythme régulier (vérifié, mesuré avec les quatre drapeaux) | faible à moyen (conflits avec visibilite-pose) | rang 3 |
| 5 | [B.1](#b-1) Mode 2 « R2 sûr » sur l'appareil, avec les garde-fous [B.2](#b-2) | même personne : cosinus 0,97–0,99 à A′ pour la recette R2 (Python, vérifié) ; seule voie faisable sur iPhone | faible à moyen (estimation du vérificateur) | décisions E.3, E.6, E.7 |
| 6 | [A.4](#a-4) accessoires, [A.5](#a-5) bouche-yeux (a), [A.6](#a-6) silhouette | monture nette et rigide (vérifié) ; plus de dents miniatures ni de fil blanc (vérifié) ; gris clair de 2,6 à 0,23 % de l'image (non vérifié indépendamment) | moyen | rangs 1 et 3 |
| 7 | [C.1](#c-1) Mode 1 : expression contraire en images clés | même personne (cosinus 0,78–0,90), pas réguliers de 1,2 à 2,2 niveaux (vérifié) | moyen | décisions E.1, E.2, E.5 |
| 8 | [A.7](#a-7) Bandes de fondu, en WebGL seulement | netteté du visage à 50 % : 0,60 → 0,79 en 2D (vérifié) | moyen | rang 6 |
| 9 | [B.3](#b-3) et [C.2](#c-2) Option âge : FRAN différentiel | rajeunissement crédible chez les plus de 40 ans, texture conservée (vérifié) | moyen, plus un avis juridique | décisions E.2, E.6, E.16 |
| 10 | Recherche : éclairage et détourage ([A.8](#a-8)), coiffure contraire ([C.3](#c-3)), anti-visage ([C.4](#c-4)) | rien de démontré | élevé | — |

<a id="a"></a>
## A. Court terme : le morphing existant

Les corrections du morphing sont construites, mesurées et, pour quatre d'entre elles, vérifiées : c'est le travail le plus mûr. *Rédaction* : les Modes 1 et 2 prévoient de jouer leurs images clés avec la machinerie de morphing de l'appli ([05](05-mode2-embellissement.md), section 6). Ces corrections devraient donc aussi leur servir, mais rien n'a été mesuré dans l'appli.

### Ordre de fusion et drapeaux

Ordre proposé dans [02](02-prototypes-et-verifications.md#ordre), qui respecte les contraintes des quatre vérificateurs. Ceux-ci ne sont pas d'accord sur la place de fondu et de silhouette ; le vérificateur d'accessoires voulait bouche-yeux avant accessoires.

| Étape | Branche | Allumer | Éteindre | À faire avant la fusion |
| --- | --- | --- | --- | --- |
| [A.1](#a-1) | etape0 | tout, tel que livré : `CAVITY_RECESS_ALONG_CAMERA`, `CANONICAL_MORPH_GUARD`, `ORIENT_FROM_CANONICAL`, `FIX_UV_HIGHP`, `FIX_TEXTURE_MIPMAPS` (avec `MIPMAP_LOD_BIAS = -.5`), `FIX_ENDPOINT_ANIMATION` ; `DEFAULT_MLS_STRENGTH = 0` | — | vérification indépendante ([A.0](#a-0)) |
| [A.2](#a-2) | visibilite-pose | `FIX_DEPTH_2D`, `FIX_POSE_PATH_2D`, `FIX_POSE_PROCRUSTES`, `FIX_SOURCE_VISIBILITY_2D` | `FIX_SOURCE_VISIBILITY` (3D), `FIX_MIRROR_COMPLETION`, `FIX_MIRROR_COMPLETION_2D`, `FIX_DERIVE_POSE_PROCRUSTES` | un seul module de modèle canonique, commun avec etape0 ; garde C6 revalidée avec le repère Procrustes |
| [A.3](#a-3) | fondu | `FIX_PERCEPTUAL_PACING` | pour l'instant `FIX_TWO_BAND_BLEND`, `FIX_DETAIL_KNEE`, `FIX_STRUCTURE_SCHEDULE` | OKLab coupé quand le GPU n'offre pas `highp` |
| [A.4](#a-4) | accessoires | `FIX_ACCESSORY_LAYER` | `FIX_FRINGE_LAYER` | programme WebGL de repli sans calques, ou `MAX_LAYER_GROUPS = 2` |
| [A.5](#a-5) | bouche-yeux | `FIX_MOUTH_APERTURE` (variante a) | `FIX_RIGID_TEETH`, `FIX_INCISOR_SWITCH`, `FIX_EYE_LIDS` | rebasage à la main (conflits avec etape0 et visibilite-pose) |
| [A.6](#a-6) | silhouette | `FIX_MATTE_ALPHA_SOURCES`, `FIX_SDF_SILHOUETTE`, `FIX_HEAD_RING_SECTORS`, `FIX_HEAD_RING_DENSE` | `FIX_SURFACE3D_HYBRID_HEAD` (déjà éteint) | vérification indépendante ([A.0](#a-0)) ; analyse des conflits de fond, jamais faite |
| [A.7](#a-7) | fondu, suite | `FIX_TWO_BAND_BLEND`, `FIX_DETAIL_KNEE`, `FIX_STRUCTURE_SCHEDULE`, en WebGL seulement | les bandes dans le chemin Canvas | `blendIdentity` rebasé sur les poids finaux : visibilité, alpha de silhouette, cavités, calques |

Après chaque étape : `npm test`, banc complet à 512 et 768 px, contrôle des extrémités exactes ([banc de rendu](outils/banc-rendu/README.md)).

*Rédaction.* Les branches publiées ont tous leurs drapeaux allumés. Les réglages ci-dessus sont à appliquer au moment de la fusion, ou par un petit commit « réglages sûrs » sur chaque branche (décision [E.17](#e)). Les constantes et leurs fichiers sont décrits dans [02](02-prototypes-et-verifications.md), section par section.

<a id="a-0"></a>
### A.0 Préalables, bloquants avant `main`

- **Vérifier etape0 et silhouette** avec la méthode des quatre autres : patch réappliqué sur une V20 neuve, tests relancés, mesures propres, paires et sens non montrés par le constructeur. Priorité à silhouette, qui traite la cause bloquante [C1](01-diagnostic-morphing.md#c1), et à etape0, premier de l'ordre de fusion. Les analyses de conflits des vérificateurs portaient sur des états intermédiaires de ces deux branches : les refaire sur leurs têtes (`fa5ef9b` et `cc10710`).
- **Protocole Safari/iPhone** ([C12](01-diagnostic-morphing.md#c12)) : rendu, précision, temps par image et par paire, mémoire, compilation des shaders, chemin WebGL2 avec mipmaps. Jamais exécuté pour les moteurs V17 à V20, ni pour les prototypes.
- **Jugement humain**, à vitesse réelle : fenêtres de bascule (dents, lunettes, sourcils), fantômes sombres de fondu, plaques pâles.
- **Gain** : aucun en soi, mais sans ces trois préalables aucun chiffre ne vaut pour l'iPhone ni pour l'œil. **Effort** : moyen. **Risque** : faible. **Licence et droit** : portraits publics seulement ; aucune image produite n'est publiée.

<a id="a-1"></a>
### A.1 etape0 — corrections immédiates

[Détail dans 02](02-prototypes-et-verifications.md#etape0). Causes C6, C8, C11, C14 et C15.

- **Gain** (*non vérifié indépendamment*) : écart de la cavité buccale 3D à ses coordonnées de texture aux extrémités, de 5,27 et 11,55 px à 0 ; extrémités 3D à 768 px identiques au portrait préparé dans 20 cas sur 20 (11 sur 18 avant) ; 10 paires acceptées sur 10 au lieu de 9, dont 3 avec l'avertissement « texture non observée » ; construction du morphing 2D de 14,3 à 3,3 ms ; animation de 0 à 100 %, avec des pauses de 600 à 650 ms sur chaque portrait.
- **Coût** : +1,6 Mo de mémoire vidéo ; environ −2 ms par paire sur M3 Pro ; rien par image. Garde 3D *estimée* à 20–40 ms par paire sur iPhone.
- **Risque** : à 512 et 384 px, les extrémités 3D ne sont plus identiques au pixel à celles de la V20 (mipmaps) ; la chute de netteté juste après 0 % n'est pas corrigée ; le curseur « Amplitude » ne règle plus l'animation ; pour les paires très tournées, le risque passe du score à un simple avertissement.
- **Effort** : faible une fois la vérification faite. Fusionnée en premier, la branche s'applique telle quelle sur la V20 ; ce sont les suivantes qui devront être rebasées, car etape0 est en conflit textuel avec quatre des cinq autres branches (toutes sauf accessoires).
- **Licence et droit** : nouveau fichier `canonical-face-template.mjs`, modèle canonique MediaPipe sous Apache-2.0.
- **Reste à faire, selon le constructeur** : la chute de netteté après 0 % ; des mipmaps pour le moteur 2D ; un partage des échantillons entre les deux gardes (−6,7 ms par paire) ; l'essai du chemin WebGL2 sur iPhone. Décisions [E.10 à E.12](#e).

<a id="a-2"></a>
### A.2 visibilite-pose — partie 2D

[Détail dans 02](02-prototypes-et-verifications.md#visibilite-pose). Causes C5 et C10.

- **Gain** (*vérifié*) : pixels de pli dessinés en 2D sur les paires à tête tournée, de 66–564 à 0 en WebGL (0 à 2 en Canvas) ; sur les paires de face, de 0–92 à 0 ; trajets 2D et 3D confondus au milieu (écart de 2,71–3,84 px ramené à 0,00) ; plus de lambeaux de peau sur la joue tournée ; extrémités 2D identiques (18 sur 18).
- **Coût** (*vérifié*, Node, M3 Pro) : par paire, 18 → 27 ms en 2D ; par image, 0,02 → 0,68 ms en médiane, avec des pics de 2,5 à 3,6 ms ; tampon de profondeur d'environ 9,4 Mo à 768 px (calculé, non mesuré). Sur iPhone, *estimé* : 50 à 120 ms par paire, +2 à 3,5 ms par image.
- **Risque** : la parité WebGL/Canvas est perdue, car le repli Canvas ne fait que trier les triangles ; le contour de la tête se déplace de quelques pixels (jusqu'à 9,5), sans artefact.
- **Corrections avant fusion** : un seul module de modèle canonique, commun avec etape0 ; garde C6 revalidée avec le repère Procrustes ; `bindAttribLocation(0)` dans le moteur 3D, qui utilise 8 attributs, le minimum garanti par WebGL1 ; pas de calcul des poids en argile ; poids de visibilité ajoutés au repli Canvas, ou différence documentée.
- **Avant de rallumer la pondération 3D** : faire converger le poids de visibilité vers t près des extrémités et lisser les confiances. Sans cela, tête tournée de −20°, des taches orange apparaissent de 50 à 99 %, puis le poids de B saute d'un coup entre 99 et 100 % sur 3,21 % de l'aire. Test proposé : variation du poids de B d'au plus 0,1 par pas de 1 %.
- **`derivePose`** : dans une demande de fusion séparée. Il change la capture (couverture suffisante à ±17° de rotation au lieu de ±11°, tangage biaisé de +7 à +17° sur des visages de face) et la pose enregistrée dans les archives, sans changement de version du format. Réétalonner les seuils de capture et recalculer la pose à l'import.
- **Effort** : moyen : 5 blocs en conflit avec etape0, deux copies du modèle canonique à unifier, une garde à revalider. La branche est en conflit avec les cinq autres. **Licence et droit** : `canonical-face.mjs`, Apache-2.0 ; la pose archivée est une donnée biométrique, d'où l'intérêt d'une version de format explicite.

<a id="a-3"></a>
### A.3 fondu — OKLab seul

[Détail dans 02](02-prototypes-et-verifications.md#fondu). Cause C7.

- **Gain** (*vérifié*, mais mesuré avec les quatre drapeaux allumés ; le vérificateur voit dans OKLab le gain principal, sans l'avoir mesuré seul) : rideau gris des cheveux sombres, écart médian à la progression idéale de la clarté sur 7 paires, à 10 / 25 / 50 / 75 % : 9,9 / 18,9 / 20,5 / 14,6 → 3,4 / 3,5 / 6,9 / 8,8 ; progression perçue de la peau à 50 % : 0,611 → 0,515, pour un idéal de 0,5 ; régularité des pas (rapport pas maximal / pas médian) : 1,59 → 1,11 en 2D.
- **Coût** : en WebGL, +0,1 à +0,2 ms par image pour OKLab seul, selon le constructeur (*non vérifié*). Dans le chemin Canvas (repli, et mode « Triangles 2D »), le mélange d'une image 512 × 512 passe de 11,6 à 26,5 ms sans les bandes (*vérifié*), contre 51 ms avec elles.
- **Risque** : les fantômes sombres sans correspondant (mèches, monture) sont plus contrastés de 25 à 75 %, surtout à cause du rythme OKLab lui-même ; sur les GPU sans `highp` (ce n'est pas le cas de l'iPhone), l'erreur atteint 5 niveaux au 99e centile ; l'éclairage n'est toujours pas harmonisé (C9).
- **Corrections** : couper OKLab quand `highp` manque ; corriger la documentation sur C9 et sur `mediump` ; décrire le nouveau mélange dans `MORPHING_METHODS.md`.
- **Effort** : faible à moyen. Le réglage est simple, mais la fusion avec visibilite-pose est la plus conflictuelle de toutes les paires (18 blocs, dans les deux shaders), plus 2 blocs avec etape0. Le vérificateur de fondu estime que le rebasage ne demande que quelques lignes par shader. **Licence et droit** : constantes OKLab publiées (Ottosson, 2020) ; rien de nouveau.

<a id="a-4"></a>
### A.4 accessoires — lunettes seulement

[Détail dans 02](02-prototypes-et-verifications.md#accessoires). Cause C4 (lunettes).

- **Gain** (*vérifié*) : visibilité d'une monture présente seulement dans B, à 10 / 25 / 50 / 75 / 90 % (1 = aussi contrastée qu'à l'extrémité qui la porte) : 0,10 / 0,20 / 0,40 / 0,62 / 0,80 dans la V20, 0,04 / 0,12 / 0,44 / 0,83 / 0,97 avec la frange éteinte ; monture rigide (écart de clarté à la monture source de 7,9–28,5 ramené à 0,75–0,92) ; extrémités exactes ; Surface 3D et repli Canvas inchangés.
- **Coût** (*vérifié*) : rien par image (+0 à +0,4 ms) ; préparation de 56 à 143 ms par portrait sur M3 Pro (229 à 507 ms avec le processeur ralenti ×4), sur le fil principal ; +9,4 Mo de mémoire vidéo, environ 19 Mo de JavaScript retenus, pic de 42 à 61 Mo par portrait. Sur iPhone, *estimé* : 0,5 à 1 s de gel au démarrage.
- **Risque** : fantôme pâle de la monture quand A porte les lunettes (55–70 %) ; transition plus concentrée dans la bande des yeux (+12 à +52 % sur le plus grand pas) ; 7 unités de texture sur les 8 garanties par WebGL1, et 20 à 22 vec4 d'uniformes pour 16 garantis. Le gain n'existe qu'en Morphing complet, alors qu'une paire prête s'ouvre en Surface 3D (en « Argile » dans la V20, en « Photos projetées » avec etape0) : décision [E.10](#e).
- **Corrections** : fantôme pâle (tenir compte de l'ombrage local sous la monture) ; préparation dans `prepareWhitePortrait` ou dans un worker, plans de segmentation libérés ensuite ; programme de repli sans calques ; unités de texture et uniforme `uShowSynthesized` réattribués à la fusion ; chemin `categoryMask` corrigé ; vrais tests de rendu au lieu d'expressions régulières.
- **Effort** : moyen. **Licence et droit** : rien de nouveau (classes du segmenteur MediaPipe déjà chargé).

<a id="a-5"></a>
### A.5 bouche-yeux — variante (a) seule

[Détail dans 02](02-prototypes-et-verifications.md#bouche-yeux). Cause C3 (ouverture de la bouche).

- **Gain** (*vérifié*) : pixels de dents de B pendant l'ouverture de la bouche (cm→ol à 5 / 10 / 15 %) : 35 / 78 / 117 → 0 / 0 / 1 ; fil blanc des dents de A pendant la fermeture (ts→bf à 80 / 85 / 90 / 95 %) : 216 / 158 / 92 / 25 → 0. Avec la variante (a) seule, rendue par le vérificateur : aucune extrémité changée, en 2D comme en 3D ; deux bouches ouvertes (ts→ol) identiques à la V20 ; 185 tests réussis, 5 sautés.
- **Coût** (*vérifié*) : environ +1,7 ms par image (3,0 → 4,7 ms en 2D) ; première image 3D d'une paire jusqu'à 43–48 ms. La variante (a) seule coûte autant que le patch complet.
- **Risque** : le fond sombre de la bouche est synthétisé sans être signalé ; voile gris sur les dents entre 6 et 14 px d'ouverture.
- **Effort** : faible à moyen (rebasage manuel). **Licence et droit** : rien de nouveau.

<a id="a-6"></a>
### A.6 silhouette — tête et contour

[Détail dans 02](02-prototypes-et-verifications.md#silhouette). Cause C1, la plus grave.

- **Gain** (*non vérifié indépendamment* ; 9 paires, de 10 à 90 %) : gris clair de 2,60 à 0,23 % de l'image ; halo gris hors de la silhouette de 7,5 % à 0,008 % ; largeur de la transition au bord de 9,9 à 1,1 px ; pixels couverts par une seule tête de 5,10 à 2,93 % ; extrémités identiques octet pour octet. Les paires « yeux fermés », à tête tournée, ne gagnent presque rien.
- **Coût** (constructeur) : +69 ms de préparation par portrait, une seule fois ; +0,4 ms par image en WebGL, +14 ms en repli Canvas ; environ 14 Mo par paire. Sur iPhone, *estimé* : 150 à 300 ms de préparation par portrait.
- **Risque** : les couleurs de la tête absente sont synthétisées sans signalement ; le liseré sombre est plus marqué vers 90 % (2,21 % contre 0,96 %) ; l'hybride 3D (69 ms par image) n'est pas animable sur iPhone : il reste éteint.
- **Corrections** : signaler les couleurs synthétisées, au moins dans le diagnostic ; choisir entre 36 et 72 rayons pour l'anneau de tête (décision [E.15](#e)).
- **Effort** : moyen : la vérification, puis des conflits avec les cinq autres branches (un seul bloc avec bouche-yeux). **Licence et droit** : rien de nouveau.

<a id="a-7"></a>
### A.7 fondu — bandes de détails, en WebGL seulement

[Détail dans 02](02-prototypes-et-verifications.md#fondu). Cause C2.

- **Gain** (*vérifié*) : netteté du visage à 50 %, rapportée aux extrémités, de 0,60 à 0,79 en 2D et de 0,61 à 0,75 en 3D. Le visage est moins voilé, et le regard plus net, « d'une seule personne ».
- **Coût** (*vérifié*) : par image, +1,6 à +1,7 ms (2D : 2,65 → 4,35 ms) ; +41 ms à la première image d'une paire. À proscrire dans le chemin Canvas : le mélange y passe de 11,6 à 51 ms, et l'animation saccade en « Triangles 2D ».
- **Risque** : fantômes sombres plus marqués. Le seuil τ du « genou » n'y change presque rien ; le vrai levier est le calque d'accessoires, avec un masque de peau.
- **Corrections** : bandes basses calculées hors du premier affichage (pendant la préparation de la paire, ou dans un worker), et curseur « Lumière visage » retiré de la clé de cache ; `blendIdentity` rebasé sur les poids finaux ; unités de texture renumérotées ; budget d'attributs 3D contrôlé (9 avec visibilite-pose, pour 8 garantis par WebGL1).
- **Effort** : moyen. **Licence et droit** : rien de nouveau.

**Budget GPU une fois tout fusionné** ([02](02-prototypes-et-verifications.md#conflits)) : 11 unités de texture (8 garanties par WebGL1, 16 sur iPhone), 9 attributs de sommet en 3D (8 garantis), 20 à 22 vec4 d'uniformes de fragment (16 garantis). À contrôler sur iPhone.

<a id="a-8"></a>
### A.8 Après les fusions : ce qui reste ouvert

| Sujet | État | Piste | Effort |
| --- | --- | --- | --- |
| bouche-yeux (b) et (c) : dents rigides, bascule des incisives, paupières | à retravailler (*vérifié*) : fissures, mosaïque, dents déchirées, cils qui débordent | coupe anticrénelée et similitude par rangée de dents ; aucune fissure aux petits t ; cils limités à la paupière réelle ; calque des yeux seulement s'il y a des blendshapes, ou blendshapes archivés dans `scan-archive.mjs` ; zones synthétisées signalées ; tests de non-régression | moyen |
| Calque frange | à éteindre (*vérifié*) : couture sur le front, disque sombre isolé | le réévaluer après silhouette, avec une aire minimale pour les pixels de cheveux isolés et une lisière progressive | moyen |
| `derivePose` | à sortir (*vérifié*) | demande de fusion séparée, seuils de capture réétalonnés, pose recalculée à l'import | faible à moyen |
| Éclairage ([C9](01-diagnostic-morphing.md#c9)) | non résolu ; la « lumière commune » est contredite | rééclairage par harmoniques sphériques ([T23](03-etat-de-l-art.md#t23), jamais essayé ; ajustement mesuré à 13 ms sur des données synthétiques) | moyen |
| Détourage et cadrage ([C13](01-diagnostic-morphing.md#c13)) | non traité | filtre guidé et décontamination du bord ([T12](03-etat-de-l-art.md#t12), « à faire », effort faible selon l'état de l'art) ; mais cela change les portraits préparés, donc les extrémités (décision [E.14](#e)) | faible |
| Aperçu plafonné à 384 px ([C11](01-diagnostic-morphing.md#c11)) | non traité | il implique un agrandissement d'environ ×2,7 sur iPhone | faible à moyen |
| Correspondance des détails ([C2](01-diagnostic-morphing.md#c2)) | sans prototype | contraintes locales sur les bords des sourcils et le pli de la paupière ([T2](03-etat-de-l-art.md#t2), « à faire ») | moyen |
| Banc et contrôle qualité ([C12](01-diagnostic-morphing.md#c12)) | en partie : décisions des 10 paires figées par etape0 | banc des deux moteurs à 512–768 px, recadrages par région, métriques perceptives ([T28](03-etat-de-l-art.md#t28)) | moyen |
| Netteté juste après 0 % en 3D | non corrigée par etape0 (rapport de 0,48 à 0,85 à 768 px, *non vérifié indépendamment*) | même filtre aux extrémités, ou transition d'extrémité | moyen |

<a id="b"></a>
## B. Mode 2 : A → A′ → A″

Principe retenu ([05](05-mode2-embellissement.md)) : calculer quelques images clés, A′ puis A″, **toujours à partir de A**, puis montrer la progression par déformation sur les 478 repères MediaPipe et fondu. Cette méthode est régulière (rapport pas maximal / pas médian de 1,41 à 1,93), sans saut ni fantôme visible, et la première image est la photo A au bit près (*vérifié*). Elle permet de calculer les images clés ailleurs et de jouer la progression sur l'iPhone.

<a id="b-1"></a>
### B.1 Par défaut, sur l'appareil : R2 « sûr »

Rang 1 du vérificateur. Ce qu'il faut construire :
- partir de la recette R2 : retouche de peau par séparation de fréquences (pores gardés ; montures, mèches et piercings protégés), blanc des yeux éclairci, petit relevé des coins de la bouche ;
- **retirer l'agrandissement des yeux (+2,5 % de la largeur du visage) et l'amincissement de la mâchoire (−0,8 %)** : ce sont des codes des applis beauté, interdits par les garde-fous, et ils tordent lunettes et piercings ;
- retouche de peau à seuillage doux, d'une force k ≤ 0,5 ; égalisation du teint bornée (ΔC* ≥ −1 et ΔL* ≥ 0 sur le masque de peau) : ni désaturer, ni assombrir, ni éclaircir ;
- calculs de couleur en flottant, et seulement dans les masques ;
- un pas, deux au plus ;
- portage en shaders, sur le moteur de déformation existant.

Mesures et contraintes :
- **Gain** (*vérifié*, sur la recette R2 calculée en Python ; la variante « sûre » n'existe pas encore comme réglage prêt à l'emploi) : même personne, cosinus de 0,97 à 0,99 à A′ ; texture conservée (0,82 à 0,97). Le rajeunissement reste faible et tient surtout à la texture ; le sourire est à peine perceptible.
- **Effort** : faible à moyen, selon le vérificateur : portage en shaders WebGL de quatre filtres et du relevé des coins de la bouche.
- **Coût** : aucun modèle en plus de MediaPipe, déjà dans l'appli ; 0,10 s par image en Python ; quelques millisecondes attendues en shaders (*non mesuré*).
- **Risque** : effet modeste, donc possible déception ; au-delà de deux pas, la recette casse (montures tordues, visage en V, peau cireuse) ; aucun essai sur peau foncée.
- **Licence et droit** : MediaPipe, sous Apache-2.0. Mention visible « Image modifiée par IA » sur A′ et A″. Une retouche légère pourrait échapper à l'obligation de marquage au titre de l'exception « édition standard » de l'art. 50(2) : à faire valider (décision [E.16](#e)).

<a id="b-2"></a>
### B.2 Garde-fous et interface, communs aux deux modes

- âge **déclaré** par l'utilisateur ; adultes seulement ; sans âge déclaré, aucune option d'âge ;
- **aucun estimateur automatique d'âge ni d'origine** dans le produit ;
- effet désactivé par défaut, vocabulaire neutre (« Peau lissée », « Âge −5 ans » plutôt que « plus beau »), original visible à tout moment ;
- son propre visage, ou celui d'un adulte présent et consentant ;
- mention visible dès la première image générée, et marquage lisible par machine dans tout export. Mise en œuvre proposée par la veille, **non testée** : métadonnées IPTC `DigitalSourceType`, manifeste C2PA, filigrane TrustMark ;
- portraits seulement, avec un filtre de nudité. Aucun filtre de ce type n'a été étudié.

Mesures et contraintes :
- **Gain** : la conformité, rien de visible.
- **Effort** : moyen (*Rédaction*) : marquage et filtre de nudité sont entièrement à construire.
- **Risque** : sans eux, une infraction est possible dès la première image (AI Act, art. 50, sans délai pour une fonction nouvelle ; Code pénal, art. 226-8).
- **Licence et droit** : TrustMark, code sous MIT (fichier de licence relu) ; licence de ses modèles non vérifiée.

<a id="b-3"></a>
### B.3 En option, sur un ordinateur : FRAN en mode différentiel

Rang 2 du vérificateur. Recette : `A + FRAN(âge → âge − 5k) − FRAN(âge → âge)`, toujours calculée à partir de A, puis complétée par R2 sûr. Intérieur de la bouche et accessoires masqués ; rajeunissement total plafonné à 10 ans ; alignement par MediaPipe au lieu de SCRFD, dont la licence est non commerciale.

- **Gain** (*vérifié*) : la texture de la peau est conservée (0,93 à 1,03, contre 0,43 à 0,75 pour le mode direct, même sans rajeunissement) ; le rajeunissement subsiste (−5,2 et −2,4 ans estimés sur les deux sujets de plus de 40 ans) ; cosinus de A″ de 0,955 à 0,970 sur deux sujets.
- **Coût** (*vérifié*) : dans Chrome (WebGPU), 2,55 à 2,7 s par appel et environ 2,4 Go de mémoire graphique ; trois appels, soit environ 8 s pour A′ et A″ (*Rédaction*) ; 131 Mo à télécharger. Dans le moteur de Safari : 4,1 s et 5,4 à 6,0 Go, donc **impossible sur iPhone**.
- **Effort** : moyen, selon le vérificateur : ONNX Runtime Web, alignement MediaPipe, masques de la bouche et des lunettes, cache de `FRAN(âge → âge)`, âge déclaré.
- **Risque** : dents blanchies et régularisées si la bouche n'est pas masquée ; montures cintrées ; FRAN rajeunit moins bien qu'il ne vieillit ; ni peau foncée ni personne très âgée testées.
- **Licence et droit** : code et poids sous MIT, **mais** brevet américain US 12,307,616 B2 (Disney et ETH Zurich, accordé le 20/05/2025, en vigueur jusqu'en 2043 environ ; famille au Royaume-Uni, au Canada, en Australie et en Nouvelle-Zélande ; aucun brevet européen trouvé, point à confirmer). Les données d'entraînement viennent de générateurs NVIDIA non commerciaux. **Ne pas héberger `fran.onnx` publiquement avant un avis juridique** (décision [E.16](#e)). Marquage et mention obligatoires.
- **Condition** : décision [E.2](#e) (où calculer), et un moyen de faire passer la photo de l'iPhone à l'ordinateur ([D.2](#d-2)).

<a id="b-4"></a>
### B.4 « Plus heureux » : retirer, ou devenir « détente »

- **Gain** (*corrigé*) : rien de visible sur les trois sujets. Ce qui se mesure, c'est la baisse des expressions négatives : dégoût de 0,17 à 0,02 chez un sujet, moue de 0,52 à 0,36 chez un autre.
- **Coût** : le générateur LivePortrait prend 9 à 10 s par appel dans Chrome et ne s'exécute pas dans le moteur de Safari ; le mode « flot » du prototype coûte environ 25 s par pas.
- **Risque** : dents fantômes sur les bouches crispées ; un sourire fait paraître plus âgé (Ganel, 2015), ce qui contredit « plus jeune ».
- **Recommandation du vérificateur** : retirer LivePortrait du Mode 2, ou le garder sous un gain saturant (≤ 0,35 par image clé), sur une bouche neutre seulement, en l'annonçant comme une « détente » et non comme un « sourire » (décision [E.4](#e)).
- **Effort** : faible s'il est retiré. **Licence et droit** : LivePortrait sous MIT, à condition de remplacer sa détection InsightFace par celle de MediaPipe.

<a id="b-5"></a>
### B.5 À ne pas faire

- R3s tel que prototypé : garde-fou d'âge contourné, modèles non commerciaux dans la chaîne (SCRFD, FairFace, genderage), peau « plastique ».
- R1 avec GFPGAN (perte d'identité, peau plastique), R3 non saturé, R2 itéré au-delà de deux pas.
- Réappliquer E à sa propre sortie, E(E(A)) ; aller au-delà de A″. A‴ équivaut déjà à un morphing de 10 à 22 % vers un inconnu.
- Éclaircir la peau, amincir le visage, agrandir les yeux, affiner le nez, gonfler les lèvres, symétriser à plus de 30 %, utiliser une direction « attractivité » apprise.
- Embarquer un reconnaisseur facial pour contrôler l'identité : glintr100 est non commercial, et un gabarit d'identité est une donnée biométrique. Le budget d'identité (cosinus ≥ 0,95 par image clé et ≥ 0,90 au total) sert à **régler les recettes hors ligne**, sur un banc d'essai.

<a id="b-6"></a>
### B.6 Avant toute décision définitive

Le vérificateur demande deux essais qui n'ont pas été faits : un **essai sur peau foncée**, car le banc autorisé n'en compte aucune, et un **test perceptif** sur quelques personnes consentantes, car un seul observateur a jugé jusqu'ici. Effort : faible à moyen. Consentement explicite obligatoire ; images gardées en local.

<a id="c"></a>
## C. Mode 1 : A → son « visage opposé »

Définition recommandée par le vérificateur ([06](06-visage-oppose.md), section 6), à valider par le propriétaire (décision [E.5](#e)) : un « visage opposé » **en couches**. L'expression contraire par défaut ; l'âge et la coiffure en options explicites ; l'identité « opposée » jamais par défaut.

Rappel (*vérifié*, [04](04-mode1-changement-de-visage.md)) : avec la photo d'une autre personne, aucune approche testée ne réalise la transformation complète. La nouvelle définition supprime la photo B à rejoindre ; la première image doit toujours être la photo A exacte.

<a id="c-1"></a>
### C.1 Couche par défaut : l'expression contraire

Principe : chaque coefficient d'expression est réfléchi à travers l'expression neutre (`b′ = clip(n − (b − n))`), sur des paires antagonistes : sourire ↔ coins abaissés, plafonnés à « calme, sérieux » ; sourcils levés ↔ froncés ; yeux ouverts ↔ fermés ; mâchoire ouverte ↔ lèvres serrées. Le résultat est rendu par LivePortrait, d'une intensité de 0 à 1. La personne reste la même.

- **Gain** (*vérifié* par critique-oppose) : identité conservée (cosinus de 0,90 à 0,95 à mi-intensité, de 0,78 à 0,90 à pleine intensité) ; sur six pas d'intensité, l'écart d'une image à l'autre reste régulier (1,2 à 2,2 niveaux), donc la séquence est animable ; teint stable (au plus 2,2 ΔE00 sur le bas du visage) ; images reproductibles au pixel près.
- **Limites** (*vérifié*) : la tristesse est inaccessible avec ces curseurs (le rire devient un sourire bouche fermée : la valence n'est pas inversée) ; expressions mêlées (un sourire avec un front crispé) ; image un peu floue à 768 px ; piercing barbouillé. À intensité 0, LivePortrait diffère déjà de A de 3,2 à 4,7 niveaux : il faut partir de la vraie photo et fondre. Pour un visage déjà neutre, presque rien ne change (décision [E.5](#e)).
- **Coût** (*vérifié*) : environ 9,2 s par image clé dans Chrome (WebGPU), soit environ 30 s pour trois images clés (*Rédaction*). Le générateur **ne s'exécute pas** dans le moteur de Safari, avec une erreur différente selon le moteur d'exécution d'onnxruntime-web : calcul sur un ordinateur ou un serveur, lecture sur l'iPhone.
- **Effort** (*Rédaction*) : moyen. Images clés dans Chrome (le banc navigateur fait déjà tourner ces modèles), détection MediaPipe au lieu d'InsightFace, correspondance entre les blendshapes et les curseurs, lecture par déformation et fondu (méthode du Mode 2, à confirmer sur cette définition), mention et marquage.
- **Risque** : un « contraire » mal dosé peut être lu comme moqueur. Plafonner la valence négative (jamais de grimace, de pleurs ni de douleur) et présenter B comme « une autre version possible de vous ».
- **Licence et droit** : LivePortrait sous MIT ; pour un usage commercial, son fichier de licence demande de remplacer la détection InsightFace. Le code d'étude lit les bornes des curseurs dans un fichier source de FaceFusion, dont la licence (« OpenRAIL-AS ») n'a pas de texte publié ([MODELES.md](outils/generatif/MODELES.md)) : pour un produit, redéfinir ces bornes sans ce fichier (*Rédaction*). B ressemble à une personne réelle, A : mention, marquage et consentement de la personne filmée.

<a id="c-2"></a>
### C.2 Option explicite : l'âge (« contraire d'état »)

Expression contraire, puis FRAN en mode différentiel vers un âge « miroir ».

- **Gain** (*vérifié*) : effet fort ; même personne (cosinus de 0,70 à 0,80) ; FRAN progresse régulièrement (0,3 à 1,0 niveau par pas) ; teint stable avec une mesure robuste (1,6 à 1,7 ΔE00).
- **Conditions** : âge **déclaré**, car l'estimateur testé donne de 5 à 63 ans pour une même adulte ; écart plafonné à ±20 ans ; âge cible d'au moins 25 ans ; contrôle du teint.
- **Risque** : âgisme, si un visage jeune « vieillit » au nom de l'opposé ; confusion avec le A′ du Mode 2 pour un visage âgé ou fermé (décision [E.8](#e)) ; sur un sujet, résultat plus pâle et dents régularisées.
- **Effort** : faible une fois [B.3](#b-3) construit (*Rédaction*).
- **Licence et droit** : ceux de FRAN ([B.3](#b-3)) : brevet, données d'amont, avis juridique.

<a id="c-3"></a>
### C.3 Option plus tard : la coiffure contraire

- **État** : rien n'est démontré. Aucun éditeur de cheveux n'existe dans la chaîne testée, et **aucune définition testée ne change les cheveux**.
- **Piste** (non mesurée) : retouche par diffusion du masque des cheveux, avec une consigne du type « cheveux courts », en local ou sur un serveur. Éditeurs candidats, non testés : FLUX.2 klein 4B (3,9 milliards de paramètres) et Qwen-Image-Edit-2511 (20 milliards), sous licence Apache-2.0 déclarée, à vérifier composant par composant.
- **Axes admis** : longueur, raie, volume, frange ; jamais la texture ni la couleur naturelle des cheveux. Éviter les stéréotypes de genre portés par la coiffure.
- **Effort** : élevé. **Risque** : réalisme d'un « deep fake » complet, images non déterministes, envoi des photos si un serveur calcule.

<a id="c-4"></a>
### C.4 Recherche seulement : l'anti-visage contraint

A est ramené aux proportions du modèle canonique MediaPipe (image M), puis son identité est réfléchie à travers M et rendue par un changement de visage.

- **Mesuré** (*corrigé*) : B n'est pas perçu comme une autre personne (cosinus M ↔ B de 0,73 à 0,75 pour k = 2) ; l'image du milieu n'est pas naturelle quand la bouche est ouverte ; le rapport entre la largeur du nez et l'écart des yeux baisse de 5 à 16 %, vers un gabarit de provenance non documentée ; plus de 85 % du changement d'identité se fait après t = 0,80.
- **Pistes du vérificateur** : M par neutralisation LivePortrait plutôt que par déformation ; protection réelle du nez, des lèvres et des paupières ; échantillonnage dense de t autour de 0,8–0,9 ; masques pour les lunettes et les piercings.
- **Licence et droit** : encodeur ArcFace (non commercial) et HyperSwap (aucun texte de licence) : **jamais dans un produit public**. Le code est publié derrière l'option `--recherche` (décision [E.18](#e)).
- **Effort** : élevé. **Risque** : normalisation des traits vers un gabarit unique ; lecture comme une critique du physique.

<a id="c-5"></a>
### C.5 Repli sans IA : le visage miroir

A retourné gauche ↔ droite et recalé point par point par le moteur de morphing. Sûr, local et immédiat, mais le changement est presque invisible. Utile comme repli si le modèle génératif ne se charge pas. Effort : faible. Fantômes possibles sur des cheveux asymétriques, non testés.

<a id="c-6"></a>
### C.6 Exclu

- **Anti-identité brute**, c'est-à-dire l'identité opposée rendue par un changement de visage : les visages sont réalistes, mais l'origine perçue dérive sur un portrait et le genre perçu sur un autre, un piercing est effacé, et l'identité bascule d'un coup au lieu de progresser (*vérifié*).
- **Anti-identité « contrainte »** par un classifieur d'origine : le filtre ne mesure que du bruit (le simple miroir d'une photo dépasse déjà son seuil), et les images retenues sortent des propres seuils de l'essai (*corrigé*). Risque : une dérive déguisée en contrainte respectée.
- **Anti-caricature géométrique** : visage grotesque dès la moitié de l'intensité (*vérifié*).
- **Par principe** : négatif photographique ; inversion du teint ou de l'origine perçue, et des traits qui y sont liés ; « contraire de la beauté » ; rajeunissement vers une apparence mineure ; inversion automatique du genre ; B = une autre personne réelle.

<a id="c-7"></a>
### C.7 Hors périmètre : un vrai B

Si deux personnes présentes et consentantes voulaient un jour se transformer l'une en l'autre, les résultats de [04](04-mode1-changement-de-visage.md) s'appliqueraient. Le meilleur point de départ reste le morphing (prototype silhouette, avec la garde d'etape0). Le seul essai encore jugé utile par le vérificateur, non mené, est un hybride « double rendu » avec une identité calibrée par couple et par sens, et les accessoires traités à part. Licences : usage privé de recherche seulement (InsightFace, HyperSwap).

<a id="d"></a>
## D. Plate-forme : ordinateur, iPhone ou serveur gratuit

Synthèse de [07](07-faisabilite-licences-droit.md), sections 1 et 2. La colonne iPhone est **déduite** de mesures faites sur un Mac dans le moteur de Safari et des limites publiées : aucun iPhone n'a été testé.

| Brique | iPhone (Safari) | Ordinateur, Chrome (WebGPU) | Serveur gratuit |
| --- | --- | --- | --- |
| MediaPipe, morphing, R2, lecture d'images clés | oui (R2 à porter en shaders ; lecture non mesurée) | oui | inutile |
| FRAN (âge, 131 Mo) | non : 5,4 à 6,0 Go, pour une limite d'environ 2 Go par onglet | 2,55 s par appel | ZeroGPU après un portage en PyTorch ; Oracle sur CPU, vitesse non mesurée |
| Générateur LivePortrait (expression, 222 Mo) | non : ne s'exécute pas | 9,2 s par image | comme FRAN : les deux existent en PyTorch ; portage non essayé |
| Changement de visage (hyperswap et ArcFace) | non : 3,2 à 4,3 Go | 68 ms par image | licences bloquantes pour un service public |

Coût par mode (*Rédaction*, d'après 07) :

| Mode | Calcul hors de l'iPhone | Ordre de grandeur dans Chrome | Sur l'iPhone |
| --- | --- | --- | --- |
| Mode 2 par défaut (R2 sûr) | aucun | — | tout |
| Mode 2, option âge (FRAN différentiel) | 3 appels FRAN | environ 8 s | lecture des 2 images clés |
| Mode 1, couche par défaut (expression contraire) | quelques images clés LivePortrait | environ 10 s par image clé | lecture des images clés |

<a id="d-1"></a>
### D.1 D'abord : l'essai sur un vrai iPhone

- **Quoi** : ouvrir la page manuelle du banc navigateur (`index.html?manual=1`, dans [`outils/generatif/navigateur/page/`](outils/generatif/navigateur/page/)) dans Safari, sur un iPhone sous iOS 26, et noter si l'onglet est arrêté. Les poids s'obtiennent par l'annexe A de [07](07-faisabilite-licences-droit.md), et les tenseurs d'entrée par les scripts `prep.py` et `prep_edit.py`. Faire en même temps le protocole Safari/iPhone des moteurs de morphing ([A.0](#a-0)).
- **Précaution** (*déduite, non testée*) : WebGPU et la caméra n'existent que dans un contexte sécurisé. Une page ouverte sur l'iPhone à l'adresse `http://` locale du Mac n'y aura pas accès : il faut la servir en HTTPS, avec un certificat auquel l'iPhone fait confiance.
- **Gain** : remplacer des déductions par une mesure, et trancher entre les architectures.
- **Effort** : faible à moyen. La page et ses scripts sont prêts ; restent à mettre en place un serveur HTTPS joignable par l'iPhone, qui serve les mêmes chemins que le pilote, et son certificat. Le pilote `drive.mjs` n'écoute en effet que sur `127.0.0.1`, en HTTP. **Risque** : nul pour les utilisateurs ; n'utiliser que les tenseurs tirés des portraits du banc.

<a id="d-2"></a>
### D.2 Architecture par défaut : le léger sur l'iPhone, le génératif en option

C'est l'option « hybride recommandée » du vérificateur ([07](07-faisabilite-licences-droit.md), section 2).
- **Sur l'iPhone** : MediaPipe, morphing, R2 sûr, lecture des images clés. Photos locales, aucune licence non commerciale.
- **Sur un ordinateur, dans Chrome** : les images clés génératives, en option explicite.
- **Gain** : la seule architecture faisable dès maintenant sur iPhone, avec un chemin par défaut sans licence non commerciale.
- **Inconnue** : le passage de l'iPhone à l'ordinateur, puis le retour. *Piste de la rédaction, non étudiée* : l'appli sait déjà exporter et réimporter deux scans dans une archive ZIP privée, créée et lue localement ; une nouvelle version de ce format pourrait transporter la photo vers l'ordinateur, puis les images clés vers l'iPhone.
- **Licence et droit** : ceux de chaque modèle appelé. Si tout reste sur les appareils de l'utilisateur, l'éditeur ne reçoit pas les photos et n'est en principe pas responsable de leur traitement (lecture de la veille, non revérifiée).

<a id="d-3"></a>
### D.3 Un serveur gratuit, seulement si nécessaire

| Service | Verdict | Pourquoi |
| --- | --- | --- |
| Google Colab | **jamais** | sa FAQ interdit « creating deepfakes » et l'usage comme service web |
| Hugging Face ZeroGPU | essais consentis seulement | 2 Spaces par compte gratuit ; 5 min de GPU par jour et par visiteur connecté (2 min sans compte) ; 60 s par appel ; Gradio et PyTorch seulement, donc un portage depuis ONNX |
| Oracle Always Free (Ampere A1) | petit serveur personnel sur CPU | 2 cœurs Arm et 12 Go en continu ; instance récupérée après 7 jours d'inactivité ; vitesse non mesurée |
| Spaces Hugging Face sur CPU, Kaggle, Modal, Lightning AI, Cloudflare Workers AI | non, ou démonstration ponctuelle | plus gratuits, usage en carnet seulement, crédits limités, ou aucun modèle de visage |

- **Dès qu'un serveur reçoit les photos** : consentement explicite, analyse d'impact probable, contrat avec l'hébergeur, hébergement dans l'UE ou garanties de transfert, purge immédiate des photos et des résultats. Côté serveur : HTTPS, authentification, limitation de débit, filtre de nudité, journalisation minimale ([07](07-faisabilite-licences-droit.md), section 2.4). Les couches recommandées (LivePortrait, FRAN, R2) n'ont besoin d'aucun gabarit d'identité.
- **Effort** : moyen à élevé (*Rédaction*). **Risque** : juridique (RGPD complet) ; quotas trop faibles pour un usage public.

<a id="d-4"></a>
### D.4 Hébergement des poids et du site

- GitHub Pages : un site de 1 Go au plus, une bande passante « souple » de 100 Go par mois, et git refuse les fichiers de plus de 100 Mio. À environ 0,5 Go de poids par première visite, quelque 200 visiteurs épuiseraient le quota mensuel.
- Pas d'isolation entre origines sur Pages : WASM reste sur un seul fil (1,5 à 1,6 s par image pour hyperswap), mais WebGPU fonctionne.
- Héberger les poids ailleurs (Hugging Face, jsDelivr) est possible techniquement, mais ne règle pas les licences.
- Dans Safari, ranger les modèles dans la Cache API ou l'OPFS. Safari efface ce qu'un site a stocké après 7 jours d'usage sans visite de ce site.
- *Rédaction* : tant que le génératif reste sur l'ordinateur de l'utilisateur, il faut lui faire télécharger les modèles autorisés hors du dépôt : LivePortrait, et FRAN seulement après l'avis juridique.

<a id="d-5"></a>
### D.5 À plus long terme : une appli iOS native

C'est la seule voie vers le temps réel sur l'appareil. Coût : 99 $ par an (programme développeur), un développement lourd, la revue de l'App Store (règles 1.2, 5.1.2(i) et 5.1.2(vi)). Embarquer des poids revient à les redistribuer : les licences restent nécessaires. hyperswap ne passe sous CoreML qu'en mode `CPUOnly`, et LivePortrait n'a pas été essayé sous CoreML. Effort : très élevé, selon le vérificateur (décision [E.19](#e)).

<a id="d-6"></a>
### D.6 Viser des modèles plus petits

Dans le moteur de Safari, un modèle chargé occupe environ 8 à 10 fois la taille de son fichier. Pour tout génératif sur iPhone, le vérificateur conseille de viser des modèles de moins de 50 à 150 Mo. Piste non tentée : réexporter FRAN en 512 × 512, alors que son entrée est aujourd'hui figée à 1024 × 1024.

<a id="e"></a>
## E. Décisions à prendre par le propriétaire

Les études ne tranchent pas ces questions : elles relèvent du produit, du droit ou du budget. Pour chacune : les options, ce qu'en disent les rapports, et les actions qui en dépendent.

### Avant de développer les Modes 1 et 2

| N° | Question | Options | Ce qu'en disent les rapports | Actions concernées |
| --- | --- | --- | --- | --- |
| E.1 | L'appli reste-t-elle un **usage privé de recherche**, ou devient-elle un **site public**, même gratuit ? | privé ; public | selon la lecture de 07, un site public, même gratuit, ne relève plus de l'exclusion « recherche et développement » de l'AI Act. Il faut alors renoncer au changement de visage, sauf licence d'InsightFace, et demander un avis juridique sur FRAN ([07](07-faisabilite-licences-droit.md)) | B.3, C.1 à C.4, D.4 |
| E.2 | **Où calculer** les images clés génératives ? | ordinateur de l'utilisateur (Chrome) ; serveur, donc photos envoyées ; aucun génératif (R2 et morphing seulement) | calcul local d'abord ; serveur seulement sur consentement explicite ; faire l'essai sur iPhone (D.1) avant de choisir | B.3, C.1, C.2, D.2, D.3 |
| E.3 | Mode 2 : **quelle « beauté »**, et quelle longueur de chaîne ? | A′ seul ; A → A′ → A″ ; au-delà | « plus jeune et plus détendu », en gardant texture, grains de beauté et proportions, sans les codes des applis beauté ; A → A′ → A″, arrêt à A″ ([05](05-mode2-embellissement.md)) | B.1 |
| E.4 | Mode 2 : que faire de **« plus heureux »** ? Et si la personne sourit déjà ? | « détente » ; abandon ; seulement rajeunir | rien de visible aujourd'hui : retirer, ou garder une « détente » à gain saturant | B.4 |
| E.5 | Mode 1 : **sur quoi porte le « contraire »** ? Les cheveux sont-ils indispensables dès la première version ? Faut-il un curseur d'intensité ? Le genre peut-il en faire partie ? Que montrer quand A a déjà une expression neutre ? | expression ; + âge ; + coiffure ; identité | expression par défaut ; âge et coiffure en options explicites ; identité jamais par défaut ; genre exclu du défaut ; aucun outil testé ne change les cheveux ([06](06-visage-oppose.md)) | C.1 à C.4 |
| E.6 | **Âge** : accepte-t-on de demander l'âge, et de refuser les options d'âge sans réponse ? Un visage jeune peut-il « vieillir » comme opposé ? | âge déclaré ; curseur ; pas d'option d'âge | âge déclaré ou curseur, jamais d'estimateur ; adultes seulement ; âge cible d'au moins 25 ans ; écart plafonné | B.2, B.3, C.2 |
| E.7 | Où et sous quelle forme afficher la **mention « Image modifiée par IA »** dans le puzzle ? | — | visible dès la première image générée, dans le puzzle comme dans les exports ; icône de l'UE facultative | B.2 |
| E.8 | Comment **distinguer le Mode 1 du Mode 2**, quand le « contraire d'état » ressemble à A′ (visage âgé ou fermé) ? | — | vocabulaire neutre (« une autre version possible de vous ») et plafonds | C.2 |
| E.9 | Le **morphing entre deux personnes** de la V20 reste-t-il un mode de l'appli, à côté des Modes 1 et 2, ou devient-il seulement le lecteur des images clés ? (*question de la rédaction*) | les deux | — | priorité de la section A |

### Pour le morphing

| N° | Question | Options | Ce qu'en disent les rapports | Actions concernées |
| --- | --- | --- | --- | --- |
| E.10 | **Mode d'ouverture et moteur cible** | 3D « Photos projetées » (choix d'etape0) ; « Morphing complet » 2D ; hybride | seul le Morphing complet montre le portrait entier, cheveux compris, aux deux bouts. *Rédaction* : silhouette et accessoires n'agissent qu'en Morphing complet ; si la 3D reste le mode d'ouverture, leurs gains ne se voient pas par défaut | A.1, A.4, A.6 |
| E.11 | Rôle du curseur **« Amplitude »**, qui ne règle plus l'animation avec etape0 | le masquer ; le renommer ; lui faire régler la durée des pauses | — | A.1 |
| E.12 | **Paires très tournées** (environ 24°) | accepter avec un avertissement (etape0 : seuil à 0,5 % du visage visible, 3 paires sur 10 signalées) ; exiger une nouvelle photo | — | A.1 |
| E.13 | **Pixels synthétisés** (complétions, fond de bouche, couleurs prolongées) | les signaler en diagnostic ; les montrer dans l'interface | ne pas montrer la vue « synthétisé » dans l'interface sans décision ; les signaler au moins en diagnostic | A.2, A.5, A.6 |
| E.14 | **Cadrage et détourage** : marge haute, détourage affiné | accepter que les portraits préparés, donc les extrémités, changent ; ne rien changer | les cinq portraits du banc touchent le haut du cadre ; c'est une décision produit | A.8 |
| E.15 | **Autres réglages** : 36 ou 72 rayons pour l'anneau de tête ; hybride 3D au regard de la règle « pas de photo originale en fond » ; largeur des fenêtres de bascule ; espace de mélange | — | 72 rayons : meilleur sur 6 paires, un peu moins bon sur les 3 paires tournées ; OKLab recommandé (vérifié) ; fenêtres de bascule d'au moins 0,15 à 0,3 en t, selon l'état de l'art | A.3, A.6 |

### Publication, droit et long terme

| N° | Question | Options | Ce qu'en disent les rapports | Actions concernées |
| --- | --- | --- | --- | --- |
| E.16 | **Quel avis juridique demander**, et quand ? | — | avant tout site public : brevet de FRAN et données d'amont ; régime « œuvre créative » de l'art. 50(4) ; exception « édition standard » de l'art. 50(2) pour R2 ; qualité de fournisseur ou de déployeur ; portée de l'exemption « usage personnel » (art. 2(10)) ([07](07-faisabilite-licences-droit.md)) | B.1, B.3, C.2 |
| E.17 | **Réglages des branches publiées** : ajouter sur chacune un commit « réglages sûrs » (drapeaux des vérificateurs), ou appliquer les réglages au moment de la fusion ? | commit par branche ; à la fusion | les branches portent aujourd'hui l'état du constructeur, tout allumé ([02](02-prototypes-et-verifications.md)) | A.1 à A.7 |
| E.18 | **Code de recherche publié** : garder `anti_visage_contraint.py` (changement d'identité, derrière l'option `--recherche`) ou le retirer ? | garder ; retirer | pour le retirer, il suffit de supprimer le fichier et sa ligne dans [`outils/generatif/README.md`](outils/generatif/README.md) | C.4 |
| E.19 | Une **appli iOS native** est-elle envisageable ? | oui ; non | seule voie vers le temps réel sur l'appareil ; 99 $ par an, effort très élevé, licences toujours nécessaires | D.5 |

## Ce que cette feuille de route ne dit pas

- Elle n'apporte aucune mesure. Ses chiffres viennent de 01 à 07, obtenus sur un Mac, avec 3 à 5 portraits, et avec un seul observateur pour les jugements visuels.
- Les efforts sont des ordres de grandeur, pas des devis.
- L'ordre proposé suppose que les décisions E.1 et E.2 ne ferment aucune voie. Si l'une le fait (par exemple, aucun calcul génératif), les actions B.3, C.1 à C.4 et D.3 tombent, et le Mode 1 se réduit au visage miroir ([C.5](#c-5)) en attendant mieux.
- Le volet juridique n'est pas un avis juridique.
