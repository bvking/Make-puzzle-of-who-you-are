# Prototypes de morphing et vérifications

Six prototypes construits le 26 novembre 2026 sur la V20 (branche `feat/adaptive-chin-transition-20261014`, commit `6dc9278`). Quatre ont été vérifiés le 27 novembre par un vérificateur indépendant. Chacun est rangé dans sa propre branche, publiée avec ce dossier.

Documents liés : [01 · Diagnostic](01-diagnostic-morphing.md) (causes C1 à C15 et [lexique](01-diagnostic-morphing.md#lexique)) · [03 · État de l'art](03-etat-de-l-art.md).

## L'essentiel

- **Six prototypes, six branches.** Chaque prototype répond à une famille de causes du [diagnostic](01-diagnostic-morphing.md). Chaque branche part de la V20 et sa suite de tests passe. Relancées le 27 novembre : 182 tests sur la V20, de 189 à 211 sur les branches, 0 échec.
- **Quatre prototypes vérifiés, deux non.** fondu, bouche-yeux, visibilite-pose et accessoires ont été revus par un vérificateur indépendant. Il a refait ses propres mesures et trouvé des défauts que le constructeur n'avait pas vus. **etape0 et silhouette n'ont pas été vérifiés indépendamment**, la limite d'usage ayant été atteinte pendant la campagne : leurs chiffres sont ceux du constructeur.
- **Verdicts :**

| Prototype | Causes | Verdict | En bref |
| --- | --- | --- | --- |
| [etape0](#etape0) | C6, C8, C11, C14, C15 | intégrer avec réserves (proposé par la rédaction, **non vérifié indépendamment**) | bug de la cavité 3D corrigé, garde fondée sur la vraie géométrie, animation de 0 à 100 % |
| [silhouette](#silhouette) | C1 | intégrer avec réserves (proposé par la rédaction, **non vérifié indépendamment**) | la double tête grise recule : le gris clair passe de 2,6 à 0,23 % de l'image |
| [fondu](#fondu) | C2, C7 (C9 visé) | intégrer avec réserves | visage moins voilé à 50 % (netteté 0,60 → 0,79), plus de rideau gris ; fantômes sombres plus marqués, éclairage non harmonisé |
| [bouche-yeux](#bouche-yeux) | C3, C4 (yeux) | à retravailler ; la variante (a) seule peut être intégrée avec réserves | plus de dents miniatures ni de fil blanc ; mais des dents déchirées et des fissures nouvelles |
| [visibilite-pose](#visibilite-pose) | C5, C10 | intégrer avec réserves (partie 2D) | plis 2D supprimés (66–564 px → 0) ; pondération 3D et nouveau `derivePose` à laisser éteints |
| [accessoires](#accessoires) | C4 (lunettes, frange) | intégrer avec réserves (lunettes seulement) | monture nette et rigide qui apparaît puis disparaît ; calque frange à éteindre |

- **Les branches contiennent l'état livré par chaque constructeur.** Tous les correctifs y sont allumés, sauf l'hybride 3D de silhouette. Les réglages conseillés par les vérificateurs n'y sont pas appliqués, par exemple `FIX_FRINGE_LAYER = false` : chaque section dit quoi éteindre.
- **Les branches se chevauchent.** Sur les 15 paires de branches, 3 seulement fusionnent sans conflit textuel. Ordre proposé : etape0 → visibilite-pose (2D) → fondu (OKLab seul) → accessoires (lunettes) → bouche-yeux (variante a) → silhouette, puis activation des bandes de fondu. Les vérificateurs ne sont pas d'accord sur la place de fondu et de silhouette ([détail](#ordre)).
- **Aucun de ces prototypes n'a tourné sur Safari ni sur iPhone, et aucun humain n'a encore jugé les animations.** Tous les temps iPhone sont des estimations. C'est bloquant avant toute fusion dans `main`.

## Comment ces résultats ont été obtenus

- **Constructeur, puis vérificateur.** Pour chaque prototype, un agent « constructeur » a modifié une copie du moteur, ajouté des tests et mesuré sur le vrai moteur, rendu dans Chrome sans écran par le harnais du diagnostic. Un agent « vérificateur », distinct, a ensuite réappliqué le patch sur une copie neuve de la V20, relancé les tests, refait ses propres mesures avec ses propres masques et examiné ses propres planches. Il a aussi regardé des paires et des sens que le constructeur n'avait pas montrés. Il classe chaque affirmation du constructeur : confirmée, partielle, infirmée ou non vérifiée.
- **Banc.** Les 5 portraits publics et les 10 paires du [diagnostic](01-diagnostic-morphing.md#banc) : cm (closed-mouth, p01), ts (teeth-smile, p02), ol (open-laugh, p03), bf (brow-frown, p04, avec lunettes), ce (closed-eyes, p05, tête tournée d'environ 24°). « ts→bf » va de teeth-smile à brow-frown. Les positions sont en % du trajet et les images font 512 px, sauf mention contraire. p01 et p02 sont des portraits officiels de personnalités politiques : ils ne servent qu'à ce banc de morphing et ont été exclus de tous les essais génératifs.
- **Machine.** Apple M3 Pro, Chrome 158 sans écran (WebGL par ANGLE Metal), Node 24.15. « CPU ×4 » désigne un ralentissement volontaire du processeur dans Chrome, pour approcher un téléphone.
- **Ce qui n'est pas publié.** Les rendus, planches et recadrages (des images de visages), les mesures détaillées et les scripts de mesure des constructeurs et des vérificateurs sont restés dans le dossier de travail local. Le harnais de rendu est publié, sans aucun rendu, dans [`outils/banc-rendu/`](outils/banc-rendu/README.md).
- **Ce que la rédaction a vérifié elle-même, le 27 novembre :**
  - les suites de tests de la V20 et des six branches, relancées ;
  - les constantes présentes dans chaque branche, lues dans le code ;
  - les fusions deux à deux, essayées dans un clone jetable, et les tests après les trois fusions sans conflit ;
  - les diffs des branches : aucun ajout réseau ni stockage (fetch, localStorage, IndexedDB, import dynamique, URL), aucun chemin local, aucun fichier binaire ;
  - le format d'archive ZIP : `scan-archive.mjs` est identique dans les six branches ;
  - le service local : page, modules `.mjs` et image de démonstration servis correctement par `python3 -m http.server` (branche etape0).

## Les branches

Toutes partent de la V20 (`6dc9278`, 182 tests). Les nombres de tests des commits intermédiaires d'etape0 viennent de la construction des branches. Ceux des têtes de branche ont été relancés par la rédaction : 0 échec partout.

| Branche | Prototype | Commits : SHA court · tests · sujet |
| --- | --- | --- |
| `feat/morph-etape0-20261127` | etape0 | `b5eaf7b` · 192 · fix: keep the 3D mouth cavity on its observed UVs at both endpoints<br>`b914467` · 193 · refactor: disable the inoperative MLS regularisation<br>`094e7df` · 205 · feat: guard morphs on canonical normal inversions instead of photo self-occlusion<br>`aa6499e` · 209 · feat: orient 3D triangles canonically and sample photos with mipmaps and highp UVs<br>`6ca2c6d` · 211 · feat: animate full and 3D morphs from 0 to 100 % with endpoint pauses<br>`fa5ef9b` · 211 · fix: bias the mipmap level of detail to keep endpoint sharpness |
| `feat/morph-sdf-silhouette-20261127` | silhouette | `cc10710` · 189 · feat: interpolate head silhouettes with signed distances and keep matte alpha |
| `feat/morph-perceptual-blend-20261127` | fondu | `0af7bd4` · 205 · feat: blend identities with perceptual OKLab pacing and two detail bands |
| `feat/morph-mouth-eye-layers-20261127` | bouche-yeux | `102a562` · 190 · feat: render mouth and eye interiors as rigid teeth rows and eyelid layers |
| `feat/morph-visibility-pose-20261127` | visibilite-pose | `00d504b` · 192 · feat: weight sources by visibility and follow a Procrustes pose path |
| `feat/morph-accessory-layers-20261127` | accessoires | `ac518f0` · 190 · feat: move glasses and fringe into rigid layers from multiclass segmentation |

Les six commits d'etape0 sont cumulatifs : chacun ajoute un sous-correctif aux précédents.

<a id="tester"></a>
## Tester une branche en local

### Servir une branche

```sh
# à la racine de votre clone du dépôt
git fetch origin
git switch feat/morph-etape0-20261127      # ou une autre branche
python3 -m http.server 8000
```

Ouvrir ensuite <http://localhost:8000/Taquin%20deux%20visages%20interpol%C3%A9s/v15-multiview.html>.

- Il faut servir la **racine** du dépôt : la page charge aussi des fichiers voisins, dont la paire de démonstration.
- La page charge MediaPipe depuis un CDN : il faut une connexion Internet.
- La caméra exige un contexte sécurisé ; `localhost` convient sur l'ordinateur. Depuis un iPhone, l'adresse `http://<IP de l'ordinateur>:8000` affiche la page, mais la caméra sera très probablement refusée. L'import d'un ZIP ou de photos reste possible. Ce point est déduit de la règle des navigateurs, pas essayé sur appareil.
- Après un changement de branche ou de constante, recharger la page sans cache (Cmd+Maj+R sur Mac).

### Comparer deux versions côte à côte

Un « worktree » git donne un dossier par version, que l'on sert sur un port différent :

```sh
git worktree add --detach ../taquin-v20 origin/feat/adaptive-chin-transition-20261014
git worktree add ../taquin-fondu feat/morph-perceptual-blend-20261127
```

Puis, dans deux terminaux :

```sh
cd ../taquin-v20   && python3 -m http.server 8001
cd ../taquin-fondu && python3 -m http.server 8002
```

La V20 s'ouvre alors sur le port 8001 et fondu sur le port 8002, avec le même chemin de page. Pour supprimer un dossier : `git worktree remove ../taquin-fondu`.

Pour mesurer plutôt que regarder, le [banc de rendu](outils/banc-rendu/README.md) rend deux versions sur les portraits publics, dans Chrome sans écran, et compare les deux séries d'images pixel par pixel. Les constructeurs et les vérificateurs ont mesuré avec ce banc ou avec des copies adaptées.

### Mêmes visages dans toutes les versions

1. Dans une version, faire les deux scans avec la caméra, ou importer des photos, jusqu'à obtenir une paire prête.
2. Cliquer « Exporter les deux scans (.zip) ». L'archive contient les deux images recadrées, les repères MediaPipe et les contours de tête.
3. Dans chaque autre version, sur le premier écran, choisir « Réutiliser deux scans depuis un ZIP privé », puis l'archive. La page confirme : « Scans restaurés depuis le ZIP privé : mêmes images, mêmes repères et mêmes contours ; tu peux comparer les moteurs. »
4. Régler pareil les deux versions :
   - le même mode : « Morphing complet · nouveau » ou « Surface 3D · prototype », avec l'aspect « Photos projetées » ou « Argile » ;
   - la même position du curseur « Mélange » ;
   - en 3D, la même rotation (« Tourner la tête », « Incliner la tête »).

   Le panneau « Ouvrir le diagnostic 25 / 50 / 75 % » montre aussi des positions fixes.

Précautions :

- L'archive contient des visages et des repères faciaux. La garder privée et **ne jamais l'ajouter au dépôt**, qui est public.
- Le format d'archive est le même dans les six branches : une seule archive sert partout.
- L'archive ne contient pas les blendshapes MediaPipe. Le calque des yeux de [bouche-yeux](#bouche-yeux) se rabat alors sur le contour seul et reste presque inactif. Pour l'essayer, faire un scan en direct dans cette branche.
- La pose enregistrée dans l'archive est relue telle quelle. Le nouveau `derivePose` de [visibilite-pose](#visibilite-pose) ne s'applique donc qu'aux captures faites dans cette branche.
- Sans caméra : ajouter `?demo=1` à l'adresse charge la paire de démonstration du dépôt, la même dans toutes les branches. Elle n'a pas de blendshapes non plus.

### Éteindre ou rallumer un correctif

Chaque correctif est une constante `true` ou `false` en tête d'un fichier du dossier `Taquin deux visages interpolés/` ; les tableaux « Ce qui change » ci-dessous donnent le fichier. Il suffit de changer la valeur, d'enregistrer et de recharger la page sans cache. Exemple, dans `accessory-layers.mjs` :

```js
export const FIX_FRINGE_LAYER=false;   // au lieu de true
```

Relancer ensuite les tests avec `npm test`. Les essais ont été faits avec Node 24.15. Certains tests dépendent des constantes et peuvent alors être sautés.

<a id="etape0"></a>
## 1. etape0 — corrections immédiates

> Branche `feat/morph-etape0-20261127` · 6 commits · 211 tests · **non vérifié indépendamment** · verdict proposé par la rédaction : **intégrer avec réserves**

**Causes traitées.** [C8](01-diagnostic-morphing.md#c8) (bug de la cavité 3D), [C6](01-diagnostic-morphing.md#c6) (garde des « replis »), [C11](01-diagnostic-morphing.md#c11) (présentation), [C14](01-diagnostic-morphing.md#c14) (rendu) et [C15](01-diagnostic-morphing.md#c15) (MLS).

### Ce qui change

| Constante (fichier) | Effet | Dans la branche |
| --- | --- | --- |
| `CAVITY_RECESS_ALONG_CAMERA` (`face-surface3d.mjs`) | C8 : la cavité buccale 3D est creusée le long de l'axe de la caméra, et son anneau observé est reposé exactement à 0 et 100 % | `true` |
| `DEFAULT_MLS_STRENGTH` (`full-face-morph.mjs`) | C15 : régularisation MLS désactivée ; `MORPHING_METHODS.md` corrigé | `0` |
| `CANONICAL_MORPH_GUARD` (`face-surface3d.mjs`) | C6 : la garde refuse sur les vraies inversions de normales en repère canonique, sur les replis 2D du trajet et sur les effondrements. La texture non observée ne donne qu'un avertissement. Les messages de refus sont corrigés | `true` |
| `ORIENT_FROM_CANONICAL` (`face-surface3d.mjs`) | C14 : triangles 3D orientés selon le modèle canonique MediaPipe (nouveau fichier `canonical-face-template.mjs`, Apache-2.0) | `true` |
| `FIX_UV_HIGHP`, `FIX_TEXTURE_MIPMAPS`, `MIPMAP_LOD_BIAS` (`face-surface3d-renderer.mjs`) | C14 : UV en haute précision ; mipmaps trilinéaires en WebGL2 avec un biais de −0,5 ; en WebGL1, photos réduites à la taille de sortie | `true`, `true`, `-.5` |
| `FIX_ENDPOINT_ANIMATION` (`v15-multiview.html`) | C11 : en modes complet et 3D, l'animation va de 0 à 100 % et revient, avec une pause d'environ 0,6 s sur chaque portrait. Une paire prête s'ouvre en 3D « Photos projetées », plus en « Argile » | `true` |

Les décisions de la garde sur les 10 paires publiques sont figées dans `tests/public-pairs-guard.test.mjs`, et un erratum est ajouté au README du banc. Selon le constructeur, 29 tests sont nouveaux et 6 tests existants ont été adaptés, sans affaiblir aucun test d'extrémité.

### Gains mesurés par le constructeur (non vérifiés indépendamment)

| Mesure | V20 | etape0 |
| --- | --- | --- |
| C8 : écart entre la cavité et ses UV aux extrémités (ts / ol) | 5,27 / 11,55 px | 0 px |
| C8 : extrémités 3D à 768 px identiques au pixel au portrait préparé | 11 sur 18 | 20 sur 20 |
| C8 : PSNR de la bouche 3D à 768 px, au plus bas | 17,6 dB (ol), 26,6 dB (ts) | infini (identique) |
| C6 : paires acceptées | 9 sur 10 (ol→ce refusée : « le maillage se replie ») | 10 sur 10, dont 3 avec l'avertissement « texture non observée » |
| C6 : part de l'ancienne « aire retournée » due à l'occultation dans une photo | — | 100 % ; les vraies inversions restent sous 0,015 % |
| C6 : score des paires « paupières fermées » | 50 à 78 | 96 à 99 |
| C15 : construction du morphing 2D (`createFullFaceMorph`, médiane) | 14,3 ms | 3,3 ms |
| C15 : effet de la MLS sur le rendu | au plus 0,38 px, nul à 50 % | rendus à 0, 50 et 100 % identiques au pixel ; ailleurs, écart moyen ≤ 0,062/255 |
| C14 : énergie des facettes de l'argile (haute fréquence) | 751 | 224 |
| C14 : crénelage à 50 %, aperçu de 384 px (PSNR contre un rendu 768 réduit) | 46,7 dB | 49,8 dB |
| C11 : positions montrées par l'animation | 5 à 95 % | 0 à 100 %, pauses de 600 à 650 ms |

Vu par le constructeur :

- aux extrémités 3D, dents et lèvres retrouvent leur place ;
- la bande sombre de l'argile le long de la mâchoire disparaît ;
- à 384 px, monture et sourcils ne sont plus en escalier ;
- la paire ol→ce, désormais acceptée, ne montre ni pli ni déchirure à 25, 50 et 75 %. Elle a seulement les défauts des autres paires « paupières fermées ».

### Défauts et régressions (constructeur)

- Les extrémités 3D à 512 et 384 px ne sont plus identiques au pixel à la V20, à cause des mipmaps. À 512 px, elles sont plus proches du portrait réduit (+0,5 dB). À 384 px, elles s'en éloignent (−2,6 dB). À 768 px, elles restent exactes.
- La chute de netteté juste après 0 % et juste avant 100 % en 3D (rapport de 0,48 à 0,85 à 768 px) n'est pas corrigée.
- Le curseur « Amplitude » ne règle plus l'étendue de l'animation en modes complet et 3D. Seule la valeur 0 l'arrête encore.
- Le score des paires « paupières fermées » passe de 50–78 à 96–99. Le risque est désormais porté par l'avertissement, plus par le score.
- La garde 3D coûte +6,7 ms par paire.
- La paire ol→ce, autrefois refusée, est rendue avec les défauts connus : dents encore visibles dans la fente à 75 %, voile gris des cheveux en 2D.

### Verdict

**Intégrer avec réserves.** C'est un verdict proposé par la rédaction : etape0 n'a pas été vérifié indépendamment. Les corrections sont ciblées et chacune a sa constante. Les quatre vérificateurs des autres prototypes le placent en tête de l'ordre de fusion, notamment parce qu'il rétablit les extrémités exactes (C8) et une garde juste (C6). Réserves :

1. faire d'abord une vérification indépendante, comme pour les quatre autres prototypes ;
2. trancher les questions produit :
   - le mode d'ouverture : 3D « Photos projetées », ou « Morphing complet », seul à montrer le portrait entier, cheveux compris, aux deux bouts ;
   - le rôle du curseur « Amplitude » ;
   - le seuil d'avertissement : 0,5 % du visage visible, soit 3 paires signalées sur 10 ;
   - l'acceptation des paires très tournées (environ 24°) avec un simple avertissement ;
3. essayer sur iPhone le chemin WebGL2 (iOS 15 et plus), les mipmaps et leur biais.

### Coût

- **GPU** : aucune passe ajoutée. `generateMipmap` est appelé une fois par photo. Chaque texture photo pèse 33 % de plus (768 × 768 : 2,36 → 3,15 Mo), soit +1,6 Mo de mémoire vidéo.
- **CPU, une fois par paire** : −11 ms (MLS retirée), +2,3 ms (garde 2D) ou +6,7 ms (garde 3D). Bilan : environ −2 ms sur M3 Pro. Par image, rien ne change (`sample()` 3D : 0,13 ms).
- **WebGL** : WebGL2 est demandé d'abord. Le repli WebGL1, sans mipmaps et avec des photos réduites, n'a été essayé que sur une maquette.
- **iPhone** (estimé) : garde 3D de 20 à 40 ms par paire. Rien n'a été mesuré sur appareil.

### Tester

- « Surface 3D · prototype », aspect « Photos projetées », avec une paire dont une photo a la bouche ouverte. À « Mélange » 0 % et 100 %, les dents doivent être à leur place ; dans la V20, elles remontent sous la lèvre.
- Aspect « Argile » : la bande sombre le long de la mâchoire a disparu.
- « Animer doucement » : l'animation atteint 0 et 100 % et y marque une pause. Une paire prête s'ouvre en « Photos projetées ».
- Une paire avec une tête nettement tournée, que la V20 refusait, doit être acceptée avec un avertissement « texture non observée ».
- Sur un petit aperçu (téléphone, 384 px), les contours de la monture et des sourcils sont moins en escalier.

<a id="silhouette"></a>
## 2. silhouette — tête et contour

> Branche `feat/morph-sdf-silhouette-20261127` · 1 commit · 189 tests · **non vérifié indépendamment** · verdict proposé par la rédaction : **intégrer avec réserves**

**Cause traitée.** [C1](01-diagnostic-morphing.md#c1) : la tête hors de l'ovale n'a pas de représentation propre. Le prototype ne touche pas au détourage ni au cadrage ([C13](01-diagnostic-morphing.md#c13)). Il agit sur le « Morphing complet » 2D seulement (WebGL et repli Canvas) ; la Surface 3D est inchangée.

### Ce qui change

| Constante (`v15-multiview.html`) | Effet | Dans la branche |
| --- | --- | --- |
| `FIX_MATTE_ALPHA_SOURCES` | chaque portrait préparé garde son détourage : ses couleurs sont prolongées hors du contour par push-pull, pour que le bord ne tire plus de blanc, et la distance signée de sa silhouette est calculée (fonctions ajoutées à `portrait-matte.mjs`) | `true` |
| `FIX_SDF_SILHOUETTE` | l'opacité de la tête vient de l'interpolation des deux distances signées ; la couleur est un fondu simple des couleurs prolongées ; le blanc du fond n'est ajouté qu'à la toute fin | `true` |
| `FIX_HEAD_RING_SECTORS` | l'anneau de tête n'est plus relâché d'un bloc mais secteur par secteur, seulement là où un triangle se replie, s'écrase ou s'étire trop | `true` |
| `FIX_HEAD_RING_DENSE` | l'anneau passe de 36 à 72 rayons | `true` |
| `FIX_SURFACE3D_HYBRID_HEAD` | option : visage 3D incrusté dans la tête du morphing 2D, de face seulement. Laissée éteinte en attendant une décision produit | `false` |

Les portraits préparés, donc les extrémités, ne changent pas. Selon le constructeur, 7 tests sont ajoutés et 1 est adapté, sans affaiblir les tests d'extrémités.

### Gains mesurés par le constructeur (non vérifiés indépendamment)

Mesures sur 9 paires, de 10 à 90 %, avec des masques identiques avant et après.

| Mesure | V20 | silhouette |
| --- | --- | --- |
| Pixels couverts par une seule tête (médiane, % de l'image) | 5,10 % | 2,93 % |
| Gris clair (médiane, % de l'image) | 2,60 % | 0,23 % |
| Halo gris hors de la silhouette (médiane) | 7,5 % | 0,008 % |
| Largeur de la transition au bord | 9,9 px | 1,1 px |
| Pixels semi-transparents au bord | 5,7 % | 0,58 % |
| Plus grand saut d'une séquence dense (ts→bf, pas de 5 %) | 6,02 | 4,89 |
| Netteté du visage à 50 % | 0,44 à 1,01 | inchangée (3 décimales) |
| Extrémités 0 et 100 % | portraits préparés | identiques octet pour octet |
| Parité Canvas/WebGL (99e centile) | 1 niveau | 1 niveau |

Les paires closed-eyes ne gagnent presque rien, car le haut de leur tête retombe sur l'anneau générique. Pixels d'une seule tête à 50 % pour ts→ce : 6,68 → 6,72 %.

Vu par le constructeur : le rideau gris et les doubles contours semi-transparents disparaissent sur toutes les paires, de 10 à 90 %, et le contour est net. Restent les fantômes internes : oreilles de B dans les cheveux de A à 25–50 %, lunettes de A encore visibles à 75 %. Restent aussi le haut de la tête coupé par le cadre (C13) et des dents de scie sur une joue (cm→ce à 75 %), déjà présentes dans la V20.

### Défauts et régressions (constructeur)

- Dans la zone couverte par une seule tête, la couleur de la tête absente est synthétisée par push-pull, avec un poids égal à sa part (1 − t ou t). Ces pixels ne sont pas signalés comme synthétisés.
- Saut de 0 à 5 % sur ts→bf : 4,89, contre 3,94 pour une version antérieure du prototype. La V20 était à 6,02.
- Liseré sombre maximal : 2,21 % contre 0,96 % pour la V20, à 90 % vers open-laugh, dont l'extrémité vaut déjà 0,88 %.
- L'anneau à 72 rayons est un peu moins bon que l'anneau à 36 rayons par secteurs sur les 3 paires closed-eyes (ts→ce à 50 % : 5,74 → 6,72 %), et meilleur sur les 6 autres.
- Repli Canvas : +14 ms par image en médiane.

### Verdict

**Intégrer avec réserves.** C'est un verdict proposé par la rédaction : silhouette n'a pas été vérifié indépendamment. Il répond à la cause la plus grave (C1), et les gains annoncés sont nets. Réserves :

1. **le vérifier indépendamment avant toute fusion**, en priorité, puisqu'il porte sur la cause bloquante ;
2. signaler les couleurs synthétisées, au moins dans le diagnostic ;
3. décisions produit :
   - une marge haute ou un détourage affiné changeraient les portraits préparés, donc les extrémités ;
   - garder 36 ou 72 rayons ;
   - l'hybride 3D respecte-t-il la règle « pas de photo originale en fond » ?

### Coût

- **GPU** : toujours un seul tracé ; 2 lectures de texture de plus par pixel ; 2 textures 768 × 768 de plus (4,7 Mo).
- **CPU** : préparation de +69 ms par portrait, une seule fois (push-pull 24 ms, distance signée 39 ms, encodage 5 ms, sur M3 Pro). Par image : +0,4 ms en WebGL (médiane 2,9 → 3,3 ms à 512 px) et +14 ms en repli Canvas (18,3 → 32,2 ms). Environ 14 Mo de mémoire par paire.
- **WebGL** : WebGL1 suffit ; les distances tiennent sur 16 bits dans une texture RGBA8.
- **iPhone** (estimé) : préparation de 150 à 300 ms par portrait. La précision des distances en demi-précision est d'environ 0,13 px, non vérifiée sur appareil. L'hybride 3D (69 ms par image) n'est pas animable sur iPhone en l'état.

### Tester

- « Morphing complet · nouveau », avec une paire où A a des cheveux sombres et B une tête plus petite, de 10 à 50 % : plus de rideau gris ni de double contour autour de la tête.
- Vers 75–90 %, le long de la mâchoire : chercher au zoom un liseré plus sombre.
- Une paire avec une tête tournée : peu de changement attendu.
- La Surface 3D doit être identique à la V20.

<a id="fondu"></a>
## 3. fondu — mélange des textures

> Branche `feat/morph-perceptual-blend-20261127` · 1 commit · 205 tests · **vérifié** · verdict du vérificateur : **intégrer avec réserves**

**Causes traitées.** [C7](01-diagnostic-morphing.md#c7) (mélange en lumière linéaire) et [C2](01-diagnostic-morphing.md#c2) (un seul fondu pour toutes les textures). [C9](01-diagnostic-morphing.md#c9) (éclairages) était visé mais n'est pas résolu. Le prototype agit dans les trois moteurs : Morphing complet en WebGL, Surface 3D et chemin Canvas.

### Ce qui change

| Constante (`texture-bands.mjs`, nouveau) | Effet | Dans la branche |
| --- | --- | --- |
| `FIX_PERCEPTUAL_PACING` | C7 : les couleurs sont mélangées en OKLab, un espace de couleur perceptif. La lumière linéaire ne sert plus qu'aux bords | `true` |
| `FIX_TWO_BAND_BLEND` | C2 : chaque photo est séparée une fois en une bande basse (teint, éclairage) et des détails. Les bandes basses sont mélangées ; les détails le sont « à variance conservée », pour garder leur contraste au lieu de tomber à moitié. Les cavités et le contour sont exclus | `true` |
| `FIX_STRUCTURE_SCHEDULE` | sourcils, bords de paupières et lèvres basculent surtout entre 35 et 65 % du trajet, au lieu de suivre t | `true` |
| `FIX_DETAIL_KNEE` | limite le gain sur les détails forts (seuil τ = 0,06), pour ne pas durcir les fantômes | `true` |

Tous drapeaux éteints, la branche reproduit la V20 : 431 rendus sur 431 selon le constructeur, et 109 sur 109 sur le sous-ensemble refait par le vérificateur.

### Gains mesurés (vérifiés)

| Mesure | V20 | fondu | Statut |
| --- | --- | --- | --- |
| Netteté du visage à 50 %, rapportée aux extrémités (2D / 3D) | 0,60 / 0,61 | 0,79 / 0,75 | confirmée |
| Rideau gris des cheveux sombres : écart médian à la progression idéale de la clarté L*, sur 7 paires, à 10 / 25 / 50 / 75 % | 9,9 / 18,9 / 20,5 / 14,6 | 3,4 / 3,5 / 6,9 / 8,8 | confirmée |
| Progression perçue de la peau à 50 %, idéal 0,5 (2D / 3D) | 0,611 / 0,638 | 0,515 / 0,514 | confirmée |
| Régularité des pas, rapport pas maximal / pas médian (2D / 3D) | 1,59 / 1,37 | 1,11 / 1,13 | confirmée, 10 séquences sur 10 améliorées |
| Contraste d'ombrage à 50 % (2D) | 0,72 | 0,79 | partielle : le constructeur annonçait 0,73 → 0,83 |
| Extrémités 0 et 100 % (2D, 3D, argile, hors garde) | — | 60 sur 60 identiques à l'octet | confirmée |
| Aller et retour | — | symétrie parfaite | confirmée |

Le vérificateur a regardé 5 paires, dont 3 non montrées par le constructeur, aussi en rotation et en séquences denses. Le voile et les fantômes clairs de 50 à 75 % reculent, et le regard est plus net, d'une seule personne, à 50 %. Il n'a vu ni couture ni halo. La bascule des sourcils reste continue, vers 46–56 %.

### Défauts et régressions trouvés par le vérificateur

- **Majeur, non signalé par le constructeur.** Le surcoût du chemin Canvas touche aussi le mode « Triangles 2D », que l'on peut choisir dans la page, et pas seulement le repli quand WebGL manque. Le mélange d'une image 512 × 512 passe de 11,6 à 51 ms : l'animation n'y est plus fluide.
- **Mineur.** Les fantômes sombres sans correspondant (mèches de frange, monture, trait d'eye-liner) sont plus contrastés de 25 à 75 %. La cause principale est le rythme OKLab lui-même ; τ = 0,06 et τ = 0,10 donnent un résultat indiscernable. En échange, les fantômes clairs reculent.
- **Affirmation infirmée.** Le commentaire du module dit que les deux sources sont « ré-éclairées vers une bande basse commune ». En réalité, la bande basse du résultat est le simple fondu des deux bandes basses : l'éclairage change de rythme, mais il n'est pas harmonisé. Des lumières venant de côtés opposés s'aplatissent toujours au milieu, et C9 reste ouvert.
- **Affirmation infirmée.** En précision moyenne (`mediump`), sur les appareils sans `highp` (ce n'est pas le cas de l'iPhone), l'erreur OKLab n'est pas de 0,3/255. Elle atteint 5 niveaux au 99e centile et 28 au maximum. Dès le début du trajet, 56 % des pixels peuvent bouger d'au moins un niveau.
- **Mineur.** Un à-coup d'environ 41 ms à la première image d'une paire, pendant le calcul des bandes basses sur le fil principal. Ce calcul est refait à chaque changement du curseur « Lumière visage », à cause d'une clé de cache trop large.
- **Mineur.** Le coût par image est plus élevé qu'annoncé : +1,6 à +1,7 ms au lieu de +1 ms.

### Verdict

**Intégrer avec réserves.** Le gain principal, confirmé, vient du mélange OKLab : plus de rideau gris, un rythme régulier, un visage moins voilé. Réglages conseillés par le vérificateur :

- `FIX_PERCEPTUAL_PACING` allumé ;
- `FIX_TWO_BAND_BLEND` et `FIX_DETAIL_KNEE` allumés en WebGL seulement. Dans le chemin Canvas (repli et « Triangles 2D »), garder le mélange OKLab sans bandes, ou l'ancien chemin. Cela demande une petite modification du code, car les drapeaux valent pour tous les moteurs ;
- `FIX_STRUCTURE_SCHEDULE` peut rester allumé : aucun saut visible. C'est à confirmer à vitesse réelle sur iPhone ;
- couper OKLab quand le GPU n'offre pas `highp`.

Corrections demandées par le vérificateur :

- calculer les bandes basses hors du premier affichage (pendant la préparation de la paire, ou dans un worker) et retirer « Lumière visage » de la clé de cache ;
- corriger la documentation sur C9 et sur `mediump` ;
- à la fusion, renuméroter les unités de texture et vérifier le budget d'attributs ([conflits](#conflits)) ;
- décider du sort des fantômes sombres. Le seuil τ n'y change presque rien ; le vrai levier est le calque d'[accessoires](#accessoires), avec un masque de peau tiré de la segmentation ;
- documenter le nouveau mélange dans `MORPHING_METHODS.md`.

### Coût (vérifié, M3 Pro, 512 px)

- **Par image, en WebGL** : 3D 2,4 → 4,0 ms ; 2D 2,65 → 4,35 ms.
- **Première image d'une paire** : +41 ms, dont 16,5 ms par photo pour la bande basse.
- **Chemin Canvas** : le mélange passe de 11,6 à 51 ms par image. Le constructeur mesure 19,8 → 112,6 ms pour l'image complète ; ce chiffre n'a pas été refait.
- **Mémoire** : 2 textures 256 × 256 de plus par moteur, environ 1 Mo en tout. En Canvas, 2 canevas 768 × 768 en cache (4,7 Mo).
- **WebGL** : WebGL1 suffit d'après le code. Le vérificateur n'a pas forcé un contexte WebGL1 strict.
- **iPhone** (estimé) : `highp` existe sur iPhone, donc pas de dérive OKLab. À-coup de 80 à 160 ms à la première image ; 3 à 9 images par seconde en « Triangles 2D ».

### Tester

- « Morphing complet » et « Surface 3D » en « Photos projetées », à 5–10 %, avec une paire où A a des cheveux sombres : plus de voile gris.
- À 50 % : des yeux plus nets. Comparer avec la V20 sur la même archive ZIP.
- De 25 à 75 % : regarder le front et les montures, où les fantômes sombres sont plus marqués.
- Mode « Triangles 2D » avec « Animer doucement » : l'animation saccade.

<a id="bouche-yeux"></a>
## 4. bouche-yeux — intérieur de la bouche et des yeux

> Branche `feat/morph-mouth-eye-layers-20261127` · 1 commit · 190 tests · **vérifié** · verdict du vérificateur : **à retravailler** ; la variante (a) seule peut être intégrée avec réserves

**Causes traitées.** [C3](01-diagnostic-morphing.md#c3) (intérieur de la bouche étiré) et la partie « yeux » de [C4](01-diagnostic-morphing.md#c4). Une couche est peinte par-dessus le visage, dans les contours courants des lèvres et des paupières. Elle existe en Morphing complet (WebGL et Canvas) et en Surface 3D « Photos projetées ».

### Ce qui change

| Constante (`cavity-layers.mjs`, nouveau) | Effet | Dans la branche |
| --- | --- | --- |
| `FIX_MOUTH_APERTURE`, variante (a) | une bouche fermée ne prête plus d'intérieur. Sous 6 px d'ouverture (pour 200 px entre les yeux), la fente reste sombre ; l'intérieur apparaît entre 6 et 14 px. Le plancher de 0,025 disparaît | `true` |
| `FIX_RIGID_TEETH`, variante (b) | chaque photo fournit ses propres rangées de dents, jamais écrasées : celle du haut pend de la lèvre supérieure, celle du bas repose sur la lèvre inférieure | `true` |
| `FIX_INCISOR_SWITCH`, variante (b) | entre deux bouches ouvertes, les bords des incisives sont alignés, puis on passe d'une dentition à l'autre entre 40 et 60 % | `true` |
| `FIX_EYE_LIDS`, variante (c) | l'ouverture de l'œil combine le contour et le blendshape eyeBlink ; l'iris reste rond et rigide, recouvert par la paupière | `true` |

### Gains mesurés (vérifiés)

| Mesure | V20 | bouche-yeux | Statut |
| --- | --- | --- | --- |
| Pixels de dents de B pendant l'ouverture (cm→ol à 5 / 10 / 15 %) | 35 / 78 / 117 | 0 / 0 / 1 | confirmée |
| Même mesure sur cm→ts | 47 / 95 / 155 | 0 | confirmée |
| Fil blanc des dents de A pendant la fermeture (ts→bf à 80 / 85 / 90 / 95 %) | 216 / 158 / 92 / 25 | 0 | confirmée |
| Même mesure sur ol→bf à 85 / 90 / 95 % | 117 / 61 / 29 | 0 | confirmée |
| Dents à taille réelle vers 20–40 % | non, écrasées | oui | partielle : les rangées suivent la lèvre colonne par colonne et se déchirent plus loin |
| Deux bouches ouvertes (ts→ol), pixels de dents à 50 / 75 % | 2 402 / 1 963 | 1 732 / 1 613 | partielle : une seule dentition, mais une bande en mosaïque pendant la bascule |
| Iris fantôme sous la paupière fermée (un œil de cm→ce, 50–65 %) | visible | disparu | partielle : défaut nouveau sur un œil d'une autre paire (voir plus bas) |
| Extrémités 2D (18) et argile (18) | — | identiques au bit | confirmée |

### Défauts et régressions trouvés par le vérificateur

Majeurs, et non signalés par le constructeur sauf mention :

- une fissure sombre en escalier entre les rangées de dents, près des extrémités : ts→ol à 5–10 % en 2D, ol→ts à 95 % en 3D. La V20 est propre à ces positions ;
- une bande en mosaïque, aux bords en blocs, entre les rangées de ts→ol à 25–50 %. Le constructeur l'avait signalée comme une « bande plate » ;
- des dents déchirées par des coutures verticales, et des rangées haute et basse qui se croisent, à 50–75 % dès qu'open-laugh est en jeu (cm→ol, ol→bf, bf→ol). C'est net à 768 px ;
- avec blendshapes, sur un œil de ts→ce à 40–75 % : un trait de cils déborde du coin interne, avec un croissant de blanc de l'œil.

Mineurs :

- en Surface 3D, un liseré clair sous la lèvre supérieure, présent jusqu'aux extrémités 0 et 100 % ;
- sans blendshapes (paire de démonstration, archives ZIP), le correctif des yeux est presque inactif, et l'extrémité 3D des yeux fermés perd 3,2 dB ;
- des marches d'escalier au bord inférieur des dents ; un voile gris sur les dents entre 6 et 14 px d'ouverture ;
- un surcoût de +1,7 ms par image, le double de l'annonce, et environ 6 Mo d'allocations éphémères par image ;
- le fond sombre de la bouche et l'ombre de la fente de l'œil sont synthétisés, sans signalement.

En 3D, des pixels du portrait sont posés dans le contour des lèvres aux extrémités. Selon le vérificateur, cela masque le bug C8 au lieu de le corriger, contre l'esprit de la règle « ne pas ajouter les photos pour masquer une reconstruction manquante ». C8 doit être corrigé dans la surface, comme le fait [etape0](#etape0).

**Affirmation infirmée** : « aucun halo, aucune couture, aucune sur-accentuation ».

### Verdict

**À retravailler pour le patch complet.** Le vérificateur a rendu lui-même la **variante (a) seule** (`FIX_MOUTH_APERTURE`) :

- aucune extrémité ne change, ni en 2D ni en 3D ;
- ts→ol reste identique à la V20 ;
- les gains à 5–20 % et à 85–95 % sont gardés ;
- 185 tests réussis, 5 sautés.

Elle peut être **intégrée avec réserves**, avec `FIX_RIGID_TEETH`, `FIX_INCISOR_SWITCH` et `FIX_EYE_LIDS` à `false`.

Corrections demandées avant de rallumer (b) et (c) :

- anticréneler la coupe des rangées et rendre les rangées vraiment rigides, avec une similitude par rangée ;
- aucune fissure aux petits t entre deux bouches ouvertes ;
- fusionner d'abord la correction C8 d'etape0, puis retirer la superposition de pixels aux extrémités 3D ;
- limiter le transfert des cils à la paupière réelle ;
- n'activer le calque des yeux que si des blendshapes existent, ou les archiver dans `scan-archive.mjs` ;
- supprimer les allocations par pixel ;
- signaler les zones synthétisées ;
- ajouter des tests de non-régression : continuité des rangées, fissure, repli sans blendshapes.

### Coût (vérifié, bureau M3 Pro)

- **GPU** : rien ne change. La couche est calculée en JavaScript sur les boîtes de la bouche et des yeux, puis posée sur l'image.
- **Par image** : 3,0 → 4,7 ms en 2D et 2,9 → 4,7 ms en 3D (médianes). La première image 3D d'une paire monte jusqu'à 43–48 ms, contre 13–19 ms avant. Avec le CPU ralenti ×4 : 90e centile de 16 à 25 ms, première image 3D à 168 ms. La variante (a) seule coûte autant.
- **Mémoire** : +4,7 Mo (deux copies des portraits), plus un canevas de la taille du rendu.
- **iPhone** (estimé) : l'aperçu fait au plus 384 px et les modes complet et 3D animent à 8 images par seconde. Un surcoût de 2 à 10 ms par image est donc probablement absorbable, avec un à-coup de 50 à 170 ms au changement de paire.

### Tester

- « Morphing complet », une paire bouche fermée → bouche ouverte, de 5 à 20 % : une fente sombre au lieu d'une rangée de dents miniatures.
- Une paire bouche ouverte → bouche fermée, de 85 à 95 % : plus de fil blanc.
- Deux bouches ouvertes, de 5 à 75 %, avec un zoom : chercher la fissure, la mosaïque et les dents déchirées.
- Les yeux : seulement avec un scan fait en direct dans cette branche, car l'archive ZIP et la paire de démonstration n'ont pas de blendshapes.
- Pour la variante (a) seule, mettre les trois autres constantes à `false`.

<a id="visibilite-pose"></a>
## 5. visibilite-pose — visibilité par source et trajet de pose

> Branche `feat/morph-visibility-pose-20261127` · 1 commit · 192 tests · **vérifié** · verdict du vérificateur : **intégrer avec réserves** (partie 2D)

**Causes traitées.** [C5](01-diagnostic-morphing.md#c5) (aucune visibilité par source, pas de profondeur en 2D) et [C10](01-diagnostic-morphing.md#c10) (pose non modélisée). Le constructeur déclare ce prototype « partiel ».

### Ce qui change

| Constante (fichier) | Effet | Dans la branche |
| --- | --- | --- |
| `FIX_DEPTH_2D` (`full-face-morph.mjs`) | le moteur 2D reçoit la profondeur des repères et un test de profondeur. Le repli Canvas trie les triangles du fond vers l'avant | `true` |
| `FIX_SOURCE_VISIBILITY_2D` (`full-face-morph.mjs`) | chaque sommet pèse les deux photos selon ce qu'elles en voient vraiment : face avant, non caché, peu étiré | `true` |
| `FIX_MIRROR_COMPLETION_2D` (`full-face-morph.mjs`) | une zone que ni A ni B n'a vue est complétée par symétrie et signalée « synthétisée » | `true` |
| `FIX_POSE_PATH_2D` (`full-face-morph.mjs`) | les formes sont ramenées de face, interpolées, puis la rotation de la tête est interpolée : même trajet qu'en 3D | `true` |
| `FIX_POSE_PROCRUSTES` (`face-surface3d.mjs`) | le repère de la tête est calculé par Procrustes sur le modèle canonique MediaPipe, sans biais de tangage | `true` |
| `FIX_SOURCE_VISIBILITY` (`face-surface3d.mjs`) | la même pondération par visibilité, en Surface 3D | `true` |
| `FIX_MIRROR_COMPLETION` (`face-surface3d.mjs`) | la complétion par symétrie, en Surface 3D | `true` |
| `FIX_DERIVE_POSE_PROCRUSTES` (`multiview-core.mjs`) | `derivePose`, utilisé par la capture et l'appariement des vues, mesure de vrais angles au lieu d'une heuristique qui saturait | `true` |

Nouveaux modules : `canonical-face.mjs` (modèle canonique MediaPipe, Apache-2.0), `head-pose.mjs` et `source-visibility.mjs`. Ajouter `?synthese` à l'adresse de la page superpose en magenta la texture synthétisée.

### Gains mesurés (vérifiés)

| Mesure | V20 | visibilite-pose | Statut |
| --- | --- | --- | --- |
| Pixels de pli dessinés en 2D, paires closed-eyes (384 px ; 25, 50 et 75 % ; deux sens) | 66 à 564 | 0 en WebGL, 0 à 2 en Canvas | confirmée |
| Même mesure, paires de face | 0 à 92 | 0 | confirmée |
| Écart entre les trajets 2D et 3D à 50 % (paires closed-eyes) | 2,71 à 3,84 px | 0,00 px | confirmée |
| `derivePose` pour la tête tournée d'environ 24° | −44° (saturé) | −25° | confirmée ; décisions des 10 paires inchangées |
| Texels non fiables en 3D, de face (définition du vérificateur) | 2,03 à 5,14 % | 1,93 à 4,32 % | partielle : même tendance que le constructeur, valeurs non comparables |
| Même mesure, tête tournée de −25° (paires closed-eyes) | 8,37 à 9,12 % | 3,88 à 4,63 % | partielle |
| Extrémités 2D | — | 18 sur 18 identiques | confirmée |
| Erreur du repère de pose contre la matrice MediaPipe | 14 à 16° | 2,2 à 3,4° | **non vérifiée** : matrices non recaptées |

Vu par le vérificateur, sur des paires que le constructeur n'avait pas montrées (ts→ce, ce→bf) : les lambeaux de peau en dents de scie sur la joue tournée disparaissent. Le contour de la tête se déplace de quelques pixels (jusqu'à 9,5), sans artefact. Les paires de face sont identiques à moins d'un pixel près.

### Défauts et régressions trouvés par le vérificateur

- **Majeur, non signalé.** En Surface 3D, tête tournée vers le côté qu'une photo n'a pas vu (lacet −20°), la pondération fait apparaître des taches orange vif (peau de A) sur l'aile du nez et la joue, de 50 à 99 %. Elles disparaissent d'un coup à 100 % : entre 99 et 100 %, le poids de B passe d'un coup de 0 à 1 sur 3,21 % de l'aire. À +20°, entre 0 et 1 %, il fait un saut d'une amplitude de 0,42 à 0,67 sur 1,3 à 2,6 % de l'aire. Cela viole la règle « pas de bascule de source brutale ». De face, aucun saut.
- **Majeur, en partie signalé.** `derivePose` change le comportement de la capture :
  - la « couverture suffisante » (5 angles sur 7) demande de tourner la tête de ±17° au lieu de ±11°, et 7 sur 7 demande ±28° au lieu de ±17° ;
  - la limite d'écart entre vues (0,34) accepte environ 15,5° au lieu de 10° ;
  - le tangage est biaisé de +7 à +17° sur des visages de face ;
  - la pose est enregistrée dans les archives sans changement de version : risque de mélanger deux échelles.
- **Mineur.** Les extrémités 3D changent pour les portraits à bouche ouverte. Elles se rapprochent du portrait préparé sans être exactes : PSNR de la bouche 16,06 → 19,84 dB et 24,73 → 33,63 dB. En argile, d'autres extrémités changent aussi dans ces paires (41 à 280 px).
- **Mineur.** En rotation, la complétion par symétrie donne une bande striée sans gain visible.
- **Mineur.** La parité WebGL/Canvas est perdue, car le repli Canvas trie seulement les triangles. Le test qui la garantissait a été réécrit.
- **Mineur.** Le coût CPU par image est multiplié par 4 à 30, tout en restant sous la milliseconde en médiane. Les poids sont calculés inutilement en argile.

**Affirmation infirmée** : « aucun halo ni couture nouvelle ». **Partielle** : « pas d'à-coup ajouté », vrai de face mais faux en 3D tournée.

### Verdict

**Intégrer avec réserves, pour la partie 2D.** Les constantes séparent proprement chaque comportement. Réglages conseillés par le vérificateur :

- à allumer : `FIX_DEPTH_2D`, `FIX_POSE_PATH_2D`, `FIX_POSE_PROCRUSTES` (à revalider avec la garde d'etape0) et `FIX_SOURCE_VISIBILITY_2D` ;
- à éteindre : `FIX_SOURCE_VISIBILITY` (3D), `FIX_MIRROR_COMPLETION`, `FIX_MIRROR_COMPLETION_2D` et `FIX_DERIVE_POSE_PROCRUSTES` ;
- `derivePose` est à sortir dans une demande de fusion séparée, avec des seuils de capture réétalonnés et une pose recalculée à l'import d'une archive ;
- ne pas montrer la vue « synthétisé » dans l'interface sans décision produit.

Corrections demandées par le vérificateur :

- faire converger le poids de visibilité vers t près des extrémités et lisser les confiances, pour supprimer les taches et la bascule ;
- ajouter les poids de visibilité au repli Canvas, ou documenter la différence ;
- ne pas calculer les poids en argile ;
- ajouter `bindAttribLocation(0)` dans le moteur 3D, qui utilise 8 attributs, le minimum garanti par WebGL1 ;
- n'avoir qu'un seul module de modèle canonique, commun avec etape0 ;
- essayer sur iPhone.

### Coût

- **GPU** : aucune passe ajoutée ; 2 lectures de texture de plus par pixel, toujours exécutées ; environ 20 Ko d'attributs envoyés par image.
- **Mémoire** : le tampon de profondeur du moteur 2D pèse environ 9,4 Mo à 768 px avec l'anticrénelage ×4 (calculé, non mesuré).
- **CPU** (vérifié, Node, M3 Pro) : par paire, 2D 18 → 27 ms et 3D 1,8 → 11 ms. Par image, en médiane, 2D 0,02 → 0,68 ms et 3D 0,13 → 0,57 ms, avec des pics de 2,5 à 3,6 ms. Temps de rendu du harnais selon le constructeur : 2D 2,9 → 4,0 ms, 3D 2,6 → 3,5 ms.
- **iPhone** (estimé, ×3 à ×5) : 50 à 120 ms par paire et +2 à 3,5 ms par image.

### Tester

- « Morphing complet », une paire avec une tête nettement tournée, à 25, 50 et 75 % : le bord de la joue est continu, sans lambeaux.
- « Surface 3D », « Photos projetées », « Tourner la tête » à −20°, de 50 à 100 % : chercher les taches orange et leur disparition brutale à 100 %. Le drapeau 3D est allumé dans la branche.
- `?synthese` dans l'adresse : les zones synthétisées apparaissent en magenta.
- Capture en direct : avec le nouveau `derivePose`, il faut tourner davantage la tête pour obtenir la couverture.

<a id="accessoires"></a>
## 6. accessoires — lunettes, piercings et frange

> Branche `feat/morph-accessory-layers-20261127` · 1 commit · 190 tests · **vérifié** · verdict du vérificateur : **intégrer avec réserves** (lunettes oui, frange non)

**Cause traitée.** La partie « lunettes et frange » de [C4](01-diagnostic-morphing.md#c4). Le prototype n'agit que sur le Morphing complet en WebGL ; le repli Canvas et la Surface 3D ne sont pas touchés. Le constructeur le déclare « partiel ».

### Ce qui change

| Constante (`accessory-layers.mjs`, nouveau) | Effet | Dans la branche |
| --- | --- | --- |
| `FIX_ACCESSORY_LAYER` | lunettes et piercings forment un calque rigide, tiré de la classe « accessoires » du segmenteur MediaPipe, jusqu'ici jetée. Le calque est placé par les coins des yeux et a sa propre fenêtre d'opacité, entre 35 et 65 % du trajet : exactement 1 du côté qui porte l'objet, 0 de l'autre. La peau dessous est reconstituée et marquée « synthétisée » | `true` |
| `FIX_FRINGE_LAYER` | la frange, tirée de la classe « cheveux », forme un autre calque, avec sa fenêtre entre 30 et 70 %. Le front est complété dessous | `true` |

Autres réglages du même fichier : `ACCESSORY_WINDOW`, `FRINGE_WINDOW` et `MAX_LAYER_GROUPS = 4`.

### Gains mesurés (vérifiés)

La visibilité de la monture vaut 0 quand elle est invisible et 1 quand elle est aussi contrastée qu'à l'extrémité qui la porte.

| Mesure | V20 | accessoires | Statut |
| --- | --- | --- | --- |
| Monture présente seulement dans B (cm→bf), à 10 / 25 / 50 / 75 / 90 % | 0,10 / 0,20 / 0,40 / 0,62 / 0,80 | 0,05 / 0,08 / 0,46 / 0,94 / 0,98 | confirmée |
| Même mesure sur ts→bf | 0,19 / 0,30 / 0,48 / 0,64 / 0,78 | 0,10 / 0,14 / 0,62 / 1,11 / 1,05 | confirmée |
| Monture présente seulement dans A (bf→ce) | 0,61 / 0,37 / 0,14 / 0,02 / −0,07 | 1,03 / 1,12 / 0,49 / −0,04 / 0,02 | confirmée ; un fantôme pâle reste (voir plus bas) |
| Rigidité : écart de clarté entre la monture rendue et la monture source déplacée rigidement | 7,9 à 28,5 | 0,75 à 0,92 | confirmée |
| Fantôme translucide du front à 40 / 60 % (cm→ts) | 1,00 / 1,00 | 0,21 / 0,10 | confirmée ; ts→ce : 1,00 / 0,94 → 0,10 / 0,21 |
| Extrémités ; aller et retour | — | 0/255 ; au plus 1/255 | confirmée |
| Surface 3D et repli Canvas | — | identiques à la V20 | confirmée |

Avec `FIX_FRINGE_LAYER = false`, les gains des lunettes restent (cm→bf : 0,04 / 0,12 / 0,44 / 0,83 / 0,97) et le front redevient exactement celui de la V20.

Vu par le vérificateur : de 6 à 40 %, plus de monture laiteuse ; à partir de 60 %, une monture noire, nette et rigide, qui coïncide avec les yeux. Il parle d'un « gain net et évident ».

### Défauts et régressions trouvés par le vérificateur

- **Majeur.** Le calque frange crée une couture nette et courbe en haut du front de ce→cm, de 56 à 76 %, visible à taille réelle. Cette paire n'avait pas été montrée par le constructeur.
- **Majeur, non signalé.** Le calque frange crée aussi un disque sombre isolé qui flotte sur la joue de 50 à 95 %. Il vient d'un pixel de cheveux de confiance 0,15–0,16, rendu opaque trop tôt.
- **Mineur.** Un fantôme pâle de la monture : la peau reconstituée sous les lunettes est trop claire. Il apparaît à 55–70 % quand A porte les lunettes, avec un double contour à 55 % en 768 px. Il reste moins visible que la monture laiteuse de la V20.
- **Mineur.** La transition se concentre : le plus grand pas dans la bande des yeux augmente de 12 à 52 % (ts→bf : 2,83 → 4,31). Le vérificateur y voit un fondu rapide plutôt qu'un saut ; c'est à juger en animation.
- **Mineur.** Une plaque pâle à bords nets : un sourcil clair de A apparaît dans une trouée de la frange de B devenue opaque (62–80 %).
- **Mineur.** La préparation des calques est synchrone, sur le fil principal, au premier rendu de chaque portrait : à-coup au démarrage.
- **Mineur, non signalé.** La mémoire retenue est sous-estimée : environ 19 Mo de JavaScript pour la paire au lieu de 9,4, et un pic transitoire de 42 à 61 Mo par portrait.
- Le gain ne se voit qu'en Morphing complet. La Surface 3D, mode par défaut quand elle est disponible, garde la monture laiteuse.

**Affirmation infirmée** : « ni nouveau halo ni sur-accentuation ».

### Verdict

**Intégrer avec réserves**, avec `FIX_ACCESSORY_LAYER` allumé et `FIX_FRINGE_LAYER` éteint ; il est allumé dans la branche. Réévaluer la frange après [silhouette](#silhouette), avec une aire minimale pour les pixels de cheveux isolés et une lisière progressive.

Corrections demandées par le vérificateur :

- corriger le fantôme pâle, en tenant compte de l'ombrage local sous la monture ;
- déplacer la préparation dans `prepareWhitePortrait`, déjà asynchrone, ou dans un worker, puis libérer les plans de segmentation ;
- dire explicitement que la Surface 3D n'est pas couverte ;
- prévoir un programme WebGL sans calques, ou `MAX_LAYER_GROUPS = 2`, pour qu'un échec de compilation du shader ne fasse pas tomber tout le rendu sur Canvas ;
- à la fusion, réattribuer les unités de texture et renommer `uShowSynthesized` ([conflits](#conflits)) ;
- corriger le chemin `categoryMask`, qui n'est pas atteint avec le modèle actuel mais est faux ;
- remplacer les tests fondés sur des expressions régulières par de vrais tests de rendu.

### Coût (vérifié)

- **Par image** : inchangé à la mesure près (+0 à +0,4 ms).
- **Préparation** : 56 à 143 ms par portrait sur M3 Pro, 229 à 507 ms avec le CPU ralenti ×4. Une fois par portrait, sur le fil principal.
- **Mémoire** : +9,4 Mo de GPU (4 textures 768 × 768), environ 19 Mo de JavaScript retenus, pic de 42 à 61 Mo par portrait.
- **WebGL1** : 7 unités de texture sur les 8 garanties. Environ 20 à 22 vec4 d'uniformes, au-dessus du minimum garanti (16) ; l'iPhone en offre bien plus, mais rien n'a été vérifié sur appareil.
- **iPhone** (estimé) : 0,5 à 1 s de gel au démarrage du morphing.

### Tester

- « Morphing complet », une paire où une seule personne porte des lunettes : de 10 à 40 %, pas de monture laiteuse ; de 60 à 90 %, une monture noire, nette et rigide.
- Le front de 56 à 76 % et la joue de 50 à 95 %, frange allumée comme dans la branche : chercher la couture et le disque sombre. Mettre `FIX_FRINGE_LAYER` à `false` pour comparer.
- La Surface 3D doit rester identique à la V20.

## 7. Tableau récapitulatif

| Prototype | Tête de branche | Causes | Vérifié | Verdict | Réglage conseillé | Surcoût principal (M3 Pro) |
| --- | --- | --- | --- | --- | --- | --- |
| etape0 | `fa5ef9b` | C6, C8, C11, C14, C15 | non | intégrer avec réserves (proposé) | tel que livré | ≈ 0 par image ; +1,6 Mo de mémoire vidéo |
| silhouette | `cc10710` | C1 | non | intégrer avec réserves (proposé) | tel que livré, hybride éteint | +0,4 ms par image ; +69 ms par portrait ; Canvas +14 ms |
| fondu | `0af7bd4` | C2, C7 (C9 non résolu) | oui | intégrer avec réserves | OKLab oui ; bandes et genou en WebGL seulement | +1,6 à 1,7 ms par image ; +41 ms à la première image ; mélange Canvas ×4,4 |
| bouche-yeux | `102a562` | C3, C4 (yeux) | oui | à retravailler ; (a) seule avec réserves | `FIX_MOUTH_APERTURE` seul | +1,7 ms par image |
| visibilite-pose | `00d504b` | C5, C10 | oui | intégrer avec réserves (2D) | 2D oui ; 3D, symétrie et `derivePose` non | +0,5 à 0,7 ms de CPU par image ; ≈ 9,4 Mo de profondeur |
| accessoires | `ac518f0` | C4 (lunettes, frange) | oui | intégrer avec réserves | lunettes oui, frange non | ≈ 0 par image ; 56 à 143 ms par portrait ; ≈ 19 Mo de JavaScript |

Causes encore ouvertes après ces six prototypes :

- C9, l'éclairage ;
- C12 en partie : le protocole Safari/iPhone ;
- C13, le détourage et le cadrage.

C3 et la partie « yeux » de C4 attendent la reprise de bouche-yeux.

<a id="ordre"></a>
## 8. Ordre de fusion

### Ce que proposent les vérificateurs

| Vérificateur de | Ordre proposé |
| --- | --- |
| fondu | etape0, visibilite-pose, silhouette, bouche-yeux et accessoires d'abord, **fondu en dernier** : il change l'équation de mélange, les autres changent ses entrées, et le rebaser ne demande que quelques lignes par shader. Variante : fusionner tôt le module avec seulement `FIX_PERCEPTUAL_PACING` allumé |
| bouche-yeux | etape0 → visibilite-pose → **fondu** → bouche-yeux, réduit à la variante (a) et rebasé à la main ; silhouette et accessoires sont indépendants et peuvent passer avant |
| visibilite-pose | etape0 → visibilite-pose en trois parties : (a) profondeur 2D, tri Canvas et trajet de pose ; (b) pondération, 3D éteinte ; (c) `derivePose` dans une demande séparée. Puis fondu et accessoires, puis bouche-yeux et silhouette |
| accessoires | etape0, bouche-yeux (recouvrement limité aux imports), **fondu** et visibilite-pose d'abord ; puis accessoires, frange éteinte, **avant silhouette**, qui « possède » les cheveux ; frange réévaluée après silhouette |

Points d'accord :

- etape0 en premier, puis visibilite-pose ;
- `derivePose` à part ;
- bouche-yeux réduit à la variante (a) ;
- la frange éteinte ;
- les bandes de fondu absentes du chemin Canvas.

Désaccords :

- la place de fondu : en dernier pour son vérificateur, avant accessoires et bouche-yeux pour les leurs ;
- la place de silhouette.

Les analyses de conflits des vérificateurs portant sur etape0 et silhouette ont été faites sur des états intermédiaires : leur patch final n'existait pas encore.

### Proposition de la rédaction

1. **etape0**, après une vérification indépendante.
2. **visibilite-pose, partie 2D** : `FIX_DEPTH_2D`, `FIX_POSE_PATH_2D`, `FIX_POSE_PROCRUSTES` et `FIX_SOURCE_VISIBILITY_2D` allumés ; pondération 3D, symétrie et `derivePose` éteints. Avant cela, unifier le modèle canonique avec celui d'etape0 et revalider la garde avec le repère Procrustes. `derivePose` passe dans une demande séparée.
3. **fondu, OKLab seul** (`FIX_PERCEPTUAL_PACING`) : c'est le gain principal et confirmé, et la livraison précoce que propose son propre vérificateur.
4. **accessoires**, lunettes seulement (`FIX_FRINGE_LAYER = false`).
5. **bouche-yeux**, variante (a) seule.
6. **silhouette**, après une vérification indépendante. Ensuite, réévaluer le calque frange.
7. **Bandes de fondu** (`FIX_TWO_BAND_BLEND`, `FIX_DETAIL_KNEE`, `FIX_STRUCTURE_SCHEDULE`), en WebGL seulement, une fois `blendIdentity` rebasé sur les poids finaux : visibilité, alpha de silhouette, cavités et calques.

Cet ordre respecte les contraintes des quatre vérificateurs, en reprenant la variante « fondu tôt avec OKLab seul » de celui de fondu. La seule entorse : le vérificateur d'accessoires voulait bouche-yeux avant accessoires, mais pour un recouvrement limité aux imports. Silhouette vient tard parce qu'elle n'est pas vérifiée ; comme elle traite la cause bloquante C1, sa vérification devrait être lancée tout de suite.

Après chaque étape : `npm test`, banc complet à 512 et 768 px, contrôle des extrémités exactes. Avant `main` : protocole Safari/iPhone et jugement humain en animation.

<a id="conflits"></a>
## 9. Conflits connus entre branches

La colonne « fusion textuelle » vient d'un essai de la rédaction : fusion deux à deux des têtes de branches dans un clone jetable, nombre de blocs en conflit entre parenthèses. Une fusion sans conflit textuel peut quand même cacher un conflit de fond. Les fichiers sont dans `Taquin deux visages interpolés/`, sauf les tests.

| Paire | Fusion textuelle | Conflit de fond signalé |
| --- | --- | --- |
| etape0 + fondu | conflit : `face-surface3d-renderer.mjs` (1), `face-surface3d.mjs` (1) | en-tête et vertex shader du moteur 3D, `render()`, test d'intégration 3D : recouvrement modéré (vérificateur de fondu) |
| etape0 + silhouette | conflit : `full-face-morph.mjs` (4), `v15-multiview.html` (2) | non analysé par un vérificateur. Constat de la rédaction : les deux modifient `assessSampledMorphPath`, au cœur de la garde |
| etape0 + accessoires | **aucun** ; 219 tests sur 219 après fusion | la similitude des coins des yeux dépend de la géométrie cible, qu'etape0 modifie : revérifier le placement des lunettes (vérificateur d'accessoires) |
| etape0 + visibilite-pose | conflit : `face-surface3d-renderer.mjs` (1), `face-surface3d.mjs` (1), `v15-multiview.html` (3) | deux copies du modèle canonique à unifier (`canonical-face-template.mjs` et `canonical-face.mjs`) ; garde C6 à revalider avec le repère Procrustes ; la correction C8 rend sans objet le changement d'extrémité de la bouche ; la MLS d'etape0 contre le `safe()` modifié ; attributs du shader 3D (vérificateur de visibilite-pose) |
| etape0 + bouche-yeux | conflit : `v15-multiview.html` (3), 2 tests d'adaptateur | C8 corrigé : la couche 3D de bouche-yeux, qui masquait la cavité décalée, est à re-mesurer ; la MLS désactivée change les contours où les rangées de dents sont accrochées (vérificateur de bouche-yeux) |
| fondu + silhouette | conflit : `v15-multiview.html` (6) | mêmes fonctions de mélange et même shader 2D ; la couverture alpha de fondu doit accueillir l'alpha issu des distances signées (vérificateur de fondu) |
| fondu + accessoires | conflit : `v15-multiview.html` (5) | les deux prennent les unités de texture 3 et 4 ; la pondération « observé d'abord » des calques est à réécrire dans l'équation de fondu (vérificateurs de fondu et d'accessoires) |
| fondu + visibilite-pose | conflit : `face-surface3d-renderer.mjs` (9), `face-surface3d.mjs` (2), `v15-multiview.html` (6), `tests/morph-rendering.test.mjs` (1) | les deux réécrivent l'équation de mélange des deux shaders ; le poids de fondu doit venir des poids de visibilité ; la 3D passerait à 9 attributs (vérificateurs de fondu et de visibilite-pose) |
| fondu + bouche-yeux | **aucun** ; 213 tests sur 213 après fusion | le canal bleu « masque de cavité » de fondu doit refléter les couches de bouche-yeux, et le mélange sous la couche est à réconcilier avec les bandes (vérificateurs de fondu et de bouche-yeux) |
| silhouette + accessoires | conflit : `v15-multiview.html` (5) | même retour de `prepareWhitePortrait`, même chaîne de shader, unités 3 et 4 prises des deux côtés ; sur le fond, la frange est synthétisée là où silhouette déforme le contour des cheveux (vérificateur d'accessoires) |
| silhouette + visibilite-pose | conflit : `v15-multiview.html` (6) | recouvrement probable sur `createFullFaceMorph` et les anneaux de tête, auxquels visibilite-pose donne une profondeur ; à vérifier (vérificateur de visibilite-pose, sur un état intermédiaire de silhouette) |
| silhouette + bouche-yeux | conflit : `v15-multiview.html` (1) | seulement la fin de `renderFullMorph`, où la couche est appelée ; pas de conflit de fond notable (vérificateur de bouche-yeux) |
| accessoires + visibilite-pose | conflit : `v15-multiview.html` (4) | même chaîne de shader et mêmes ressources ; les deux ajoutent un uniforme `uShowSynthesized`, peut-être avec des sens différents (vérificateur d'accessoires) |
| accessoires + bouche-yeux | **aucun** ; 198 tests sur 198 après fusion | faible : la couche des yeux recopie les pixels de A dans l'œil, reflets des verres compris (vérificateur de bouche-yeux) |
| visibilite-pose + bouche-yeux | conflit : `v15-multiview.html` (2) | la couche 2D de bouche-yeux, posée sans profondeur, s'oppose au rendu 3D trié en profondeur de visibilite-pose ; `landmarkPoints` est redéfini (vérificateur de bouche-yeux) |

Budget de ressources GPU une fois tout fusionné, à surveiller :

- **Unités de texture** : 7 pour accessoires, +2 pour silhouette, +2 pour fondu, soit 11. C'est au-delà des 8 garanties par WebGL1, mais l'iPhone en offre 16.
- **Attributs de sommet en 3D** : 8 avec visibilite-pose, soit le minimum garanti, et 9 avec fondu.
- **Uniformes de fragment** : environ 20 à 22 vec4 pour accessoires, au-delà des 16 garantis.

## 10. Ce qui reste à faire avant `main`

- Vérifier indépendamment **etape0** et **silhouette**, avec la même méthode que les quatre autres.
- Le protocole Safari/iPhone, jamais exécuté pour les moteurs V17 à V20 ([C12](01-diagnostic-morphing.md#c12)) : rendu, précision, temps par image et par paire, mémoire, compilation des shaders. Il est bloquant.
- Un jugement humain en animation, à vitesse réelle : fenêtres de bascule (dents, lunettes, sourcils), fantômes sombres de fondu, plaques pâles.
- Les décisions produit listées dans chaque section : mode d'ouverture, curseur « Amplitude », pixels synthétisés montrés ou non, marge haute du cadrage, hybride 3D.
- Le banc complet après chaque fusion, à 512 et 768 px, extrémités comprises.
