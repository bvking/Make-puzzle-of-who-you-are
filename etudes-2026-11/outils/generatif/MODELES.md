# Modèles des études génératives : où les obtenir, empreintes, licences

Registre établi le 27 novembre 2026. Il reprend le registre de travail des études (resté dans le dossier de travail
local), **corrigé** par la vérification adverse « verif-faisabilite », qui a relu les licences à la source le même jour.
Le détail juridique est dans [07 — Faisabilité, licences, droit](../../07-faisabilite-licences-droit.md)
(section 3 et annexe A).

## L'essentiel

- **Aucun poids n'est dans ce dépôt**, ni aucun fichier dérivé d'un poids. On les télécharge depuis les sources
  officielles avec [`telecharger_modeles.sh`](telecharger_modeles.sh), qui contrôle chaque empreinte SHA-256.
- **Emplacement par défaut : `work/modeles/` à la racine du dépôt.** Ce dossier est déjà ignoré par le `.gitignore`
  du dépôt. La variable `FACESWAP_MODELS` permet d'en choisir un autre.
- **Télécharger un modèle ne donne aucun droit d'usage.** La chaîne de changement de visage (Mode 1) dépend de bout en
  bout de modèles InsightFace réservés à la **recherche non commerciale**. HyperSwap, le meilleur swapper testé, n'a
  **aucun texte de licence publié**. FRAN (rajeunissement, Mode 2) est visé par un **brevet américain**
  (US 12,307,616 B2). FairFace est **non commercial** et prédit l'« origine » : il ne doit jamais être appliqué à
  la photo d'un utilisateur.
- **Ce qui a été vérifié** : pour les fichiers de FaceFusion, l'empreinte SHA-256 calculée localement est identique
  à l'empreinte LFS publiée par Hugging Face. InsightFace ne publie pas d'empreinte pour `antelopev2.zip` : elle a
  seulement été calculée. Les licences ont été relues à la source le 27/11/2026 (pages et fichiers cités plus bas).

## 1. Rangement attendu sous `work/modeles/`

```
work/modeles/
  inswapper_128_fp16.onnx  hyperswap_1b_256.onnx  ghost_1_256.onnx  crossface_ghost.onnx
  arcface_w600k_r50.onnx   gfpgan_1.4.onnx
  insightface-antelopev2-zip/antelopev2.zip       archive officielle (conservée)
  antelopev2/glintr100.onnx  antelopev2/scrfd_10g_bnkps.onnx      extraits de l'archive
  edit/fran.onnx  edit/live_portrait_*.onnx (6)  edit/fairface.onnx  edit/face_landmarker.task
  edit/eval/genderage.onnx                         extrait de l'archive antelopev2
  derives/        fichiers produits localement (section 4)
  navigateur/     variantes fp16 et mini-graphes de test (section 4)
```

Le banc navigateur attend aussi le paquet npm d'ONNX Runtime Web dans
`work/navigateur/vendor/onnxruntime-web-1.31.1/` (variable `NAV_VENDOR` pour le dossier `dist/`), et l'étude
d'embellissement lit un fichier source de FaceFusion dans `work/sources/facefusion/` (variable `FACEFUSION_SRC`).
Le script de téléchargement range tout cela.

## 2. Fichiers téléchargés

Taille en octets. « ✔ LFS » : empreinte identique à celle publiée par Hugging Face.

### 2.1 Changement de visage (Mode 1) et outils communs — `telecharger_modeles.sh swap`

| Fichier | Rôle | Source officielle | Taille | SHA-256 |
|---|---|---|---|---|
| `inswapper_128_fp16.onnx` | swapper 128 px | https://huggingface.co/facefusion/models-3.0.0/resolve/main/inswapper_128_fp16.onnx | 277 680 829 | `c4eccca86ad177586c85c28bf1a64a9d9ed237e283a15818d831f7facfd3f420` ✔ LFS |
| `hyperswap_1b_256.onnx` | swapper 256 px (sortie + masque), le meilleur des trois | https://huggingface.co/facefusion/models-3.3.0/resolve/main/hyperswap_1b_256.onnx | 402 742 682 | `5124031789c42f71b9558fb71954ef7aedb6da7ed9fac79293e23c61a792a73e` ✔ LFS |
| `ghost_1_256.onnx` | swapper 256 px (GHOST, converti par FaceFusion) | https://huggingface.co/facefusion/models-3.0.0/resolve/main/ghost_1_256.onnx | 514 902 950 | `4eac28021ae80128e9262080cf0da850e3190e41862650c9e805f9a516b3e924` ✔ LFS |
| `crossface_ghost.onnx` | convertisseur d'identité w600k → espace GHOST | https://huggingface.co/facefusion/models-3.4.0/resolve/main/crossface_ghost.onnx | 22 083 800 | `9ec5862d9ff1f723a7380ea89baf87cddec9c56670d4db766702657939284957` ✔ LFS |
| `arcface_w600k_r50.onnx` | encodeur d'identité des trois swappers | https://huggingface.co/facefusion/models-3.0.0/resolve/main/arcface_w600k_r50.onnx | 174 388 474 | `f1f79dc3b0b79a69f94799af1fffebff09fbd78fd96a275fd8f0cbbea23270d1` ✔ LFS |
| `insightface-antelopev2-zip/antelopev2.zip` | archive officielle (5 modèles) | https://github.com/deepinsight/insightface/releases/download/v0.7/antelopev2.zip | 360 662 982 | `8e182f14fc6e80b3bfa375b33eb6cff7ee05d8ef7633e738d1c89021dcf0c5c5` (pas d'empreinte publiée) |
| ↳ `antelopev2/glintr100.onnx` | reconnaisseur **indépendant** pour les scores d'identité | extrait de l'archive | 260 665 334 | `4ab1d6435d639628a6f3e5008dd4f929edf4c4124b1a7169e1048f9fef534cdf` |
| ↳ `antelopev2/scrfd_10g_bnkps.onnx` | détecteur de visages + 5 points | extrait de l'archive | 16 923 827 | `5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91` |
| `gfpgan_1.4.onnx` | restauration de visage 512 px | https://huggingface.co/facefusion/models-3.0.0/resolve/main/gfpgan_1.4.onnx | 340 299 087 | `accc4757b26bdb89b32b4d3500d4f79c9dff97c1dd7c7104bf9dcb95e3311385` ✔ LFS |

### 2.2 Édition (Mode 2 et « visage opposé ») — `telecharger_modeles.sh edition`

| Fichier | Rôle | Source officielle | Taille | SHA-256 |
|---|---|---|---|---|
| `edit/fran.onnx` | rajeunissement FRAN (crop 1024², direction = [âge source, âge cible] / 100) | https://huggingface.co/facefusion/models-3.6.0/resolve/main/fran.onnx | 130 785 959 | `725bb979bda169e0469de31d35ded1f6fcca3413440564d375c92c863570933b` ✔ LFS |
| `edit/live_portrait_feature_extractor.onnx` | LivePortrait : volume d'apparence | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_feature_extractor.onnx | 3 354 251 | `980d26afc9af6d1b6c946329df08b89a4a8582c9bb668d9475f5254e69434d15` ✔ LFS |
| `edit/live_portrait_motion_extractor.onnx` | LivePortrait : pose, expression, points implicites | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_motion_extractor.onnx | 112 636 642 | `ef4a00ff50d5d864994eeecb226dc3b298e62afacec8fa4fc8b912835ec4b0ab` ✔ LFS |
| `edit/live_portrait_generator.onnx` | LivePortrait : déformation 3D + décodeur 512² | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_generator.onnx | 222 263 347 | `db9274114fed504226c5921fc736b9558505e68682e7448631aea7b62cb3048a` ✔ LFS |
| `edit/live_portrait_stitcher.onnx` | LivePortrait : recollage des points | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_stitcher.onnx | 193 259 | `c6683427edf3e0c3a86e61b1dea1e6dad56c557f5e711fec93966cfb34fd5f87` ✔ LFS |
| `edit/live_portrait_eye_retargeter.onnx` | LivePortrait : ouverture des yeux (« visage opposé ») | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_eye_retargeter.onnx | 581 421 | `13cf8b06f0a314e6e65b4a47fea5ce270edb79cd54359c4d273f2c139820276b` ✔ LFS |
| `edit/live_portrait_lip_retargeter.onnx` | LivePortrait : ouverture des lèvres (« visage opposé ») | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_lip_retargeter.onnx | 151 022 | `0f5b76344d0bfbb44c8a0b1ec57a4a7c36fd38db530338777a48c4a33a02d71f` ✔ LFS |
| `edit/fairface.onnx` | **évaluation hors ligne seulement** : âge et genre apparents | https://huggingface.co/facefusion/models-3.0.0/resolve/main/fairface.onnx | 85 170 772 | `b176b1e4b0739496e7943af7ba4ff306271fecf837bca5ec5d9a48201959db37` ✔ LFS |
| `edit/face_landmarker.task` | MediaPipe FaceLandmarker float16/1 (478 points + 52 blendshapes), le modèle de l'application | https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task | 3 758 596 | `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` (pas d'empreinte publiée) |
| `edit/eval/genderage.onnx` | **évaluation hors ligne seulement** : âge continu (InsightFace, 96²) | extrait de `antelopev2.zip` | 1 322 532 | `4fde69b1c810857b88c64a335084f1c3fe8f01246c9a191b48c7bb756d6652fb` |
| `work/sources/facefusion/facefusion/processors/live_portrait.py` | fichier source de FaceFusion : seules les bornes `EXPRESSION_MIN` / `EXPRESSION_MAX` y sont lues | https://raw.githubusercontent.com/facefusion/facefusion/master/facefusion/processors/live_portrait.py (lu le 27/11/2026) | — | `4e84dd61d7a44924709fee8f69610ae43a08c21c5688aaa1a04740d6a9369204` à cette date ; la branche évolue, le script prévient si l'empreinte change |

### 2.3 Banc navigateur — `telecharger_modeles.sh navigateur`

| Fichier | Rôle | Source officielle | Taille | SHA-256 |
|---|---|---|---|---|
| `onnxruntime-web-1.31.1.tgz` (paquet npm, extrait dans `work/navigateur/vendor/onnxruntime-web-1.31.1/`) | ONNX Runtime Web : WASM, WebGPU natif, JSEP | https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.31.1.tgz | 34 586 352 | `bdccdb9fbb9ab537247c0c734e9b1d2b1b338b4f2a09faa58f0dc1cfa27c312c` (intégrité npm sha512 vérifiée à l'époque par `npm pack`) |

### 2.4 Utilisé par une vérification seulement (aucun script publié ne le charge)

| Fichier | Rôle | Source officielle | Taille | SHA-256 |
|---|---|---|---|---|
| `face_recognition_sface_2021dec.onnx` (OpenCV Zoo) | second reconnaisseur, d'une autre famille qu'ArcFace, pour tester la circularité des scores d'identité | https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx | 38 696 353 | `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` ✔ LFS |

## 3. Licences (relues à la source le 27/11/2026, version corrigée)

| Modèle | Licence du code | Licence des poids et réserves | Conséquence |
|---|---|---|---|
| inswapper, arcface_w600k_r50 (buffalo_l), antelopev2 (glintr100, scrfd_10g, genderage) | InsightFace : MIT | **recherche non commerciale uniquement** (README et *model zoo* d'InsightFace) ; licence commerciale sur demande auprès d'InsightFace | aucune application publique, même gratuite, sans licence |
| hyperswap_1b_256 | FaceFusion : « OpenRAIL-AS » (le `LICENSE.md` tient en deux lignes, sans termes) | « ResearchRAIL » selon la seule page de licences de FaceFusion, **sans aucun texte publié** ; les dépôts Hugging Face ne déclarent aucune licence | aucun droit commercial ni de redistribution démontrable |
| ghost_1_256 | Apache-2.0 (dépôt GHOST) | Apache-2.0, **mais** dépend d'un encodeur ArcFace d'InsightFace non commercial | hérite de la restriction d'ArcFace |
| crossface_ghost | FaceFusion | « OpenRAIL-M » selon la seule page de FaceFusion, sans texte publié | non vérifiable |
| gfpgan_1.4 | Apache-2.0 « sauf composants tiers » | code StyleGAN2 sous licence NVIDIA non commerciale, DFDNet sous CC BY-NC-SA 4.0 ; entraîné sur FFHQ (CC BY-NC-SA 4.0) | n'entre dans aucune recette recommandée |
| LivePortrait (6 fichiers) | MIT | MIT ; le dépôt demande de **remplacer la détection InsightFace** pour un usage commercial | utilisable, sous réserve de la détection |
| fran.onnx | MIT (réimplémentation non officielle ry-lu du FRAN de Disney Research) | MIT selon FaceFusion ; jeu d'entraînement Kaggle déclaré CC0 mais **généré avec StyleGAN3 et SAM** (amont NVIDIA non commercial) ; **brevet US 12,307,616 B2** (Disney / ETH Zurich, accordé le 20/05/2025, actif jusqu'en 2043 environ ; famille GB, CA, AU, NZ ; aucun brevet européen trouvé) | avis juridique nécessaire avant toute diffusion |
| fairface.onnx | pas de fichier LICENSE | **non commercial** selon FaceFusion ; la mention « CC BY 4.0 » du README de FairFace porte sur les **données**, pas sur les poids (correction du registre de travail, qui indiquait CC BY 4.0) ; prédit l'origine | évaluation hors ligne seulement ; jamais sur un utilisateur (AI Act art. 5(1)(g)) ; la sortie « origine » n'est pas lue par le code publié |
| face_landmarker.task, paquet `mediapipe` | Apache-2.0 | Apache-2.0 (carte de modèle MediaPipe) | déjà utilisé par l'application |
| onnxruntime / onnxruntime-web | MIT | — | — |
| face_recognition_sface_2021dec | Apache-2.0 (OpenCV Zoo) | Apache-2.0 ; données d'entraînement non précisées | — |

Rappels qui valent pour tout usage, même local : traitement sur la machine, consentement explicite de chaque
personne photographiée, jamais de personnalité politique ni de mineur, aucune inférence d'origine, mention
« image modifiée par IA » sur toute image produite. Détail : [07, section 4](../../07-faisabilite-licences-droit.md).

## 4. Fichiers produits localement (jamais versionnés)

| Fichier | Produit par | Remarque |
|---|---|---|
| `inswapper_128_fp16.onnx.emap.npy` | `lib/faceswap.py` (`inswapper_emap`), au premier swap inswapper | dernier *initializer* du graphe : matrice 512×512 float32 (1 048 704 octets), lue avec `allow_pickle=False` |
| `derives/fairface_logits.onnx` | `embellir/embellir.py` (`ensure_fairface_logits`) | copie de `fairface.onnx` dont la sortie Gemm (18 logits) est exposée ; seuls l'âge et le genre sont lus |
| `derives/canonical_face_model.json` | `oppose/extraire_visage_canonique.py` | modèle canonique MediaPipe (468 sommets, cm) lu dans `face_landmarker.task` ; provenance démographique non documentée |
| `navigateur/arcface_w600k_r50_fp16.onnx` | `navigateur/scripts/convert.py` | 87 206 715 octets, `fb5d682290e14283c4165f1177fb87eb85f4f88ce4d0703ee28d32d6f11baa1a` avec onnxruntime 1.32 / onnx 1.23 ; hérite de la licence InsightFace |
| `navigateur/ghost_1_256_fp16.onnx` | `navigateur/scripts/convert.py` | 257 782 265 octets, `6fbf7254b88fe8dad63dbc7dcdeec39c597d9e7071e7bf29a604db9b760dcc27` ; une autre version d'onnx peut donner un autre fichier |
| `navigateur/gridsample_4d_op16.onnx`, `gridsample_5d_op20.onnx` | `navigateur/scripts/prep_edit.py` | graphes d'un seul nœud GridSample (200 et 210 octets) |

`hyperswap_1b_256` et `inswapper_128_fp16` ont déjà leurs poids en fp16 : aucune variante fp16 à produire, et la
quantification dynamique int8 d'onnxruntime échoue sur hyperswap (DynamicQuantizeLinear reçoit du float16).

## 5. Écartés pendant l'étude (non téléchargés)

- `inswapper_128.onnx` fp32 (555 Mo) : budget disque ; CoreML gère la version fp16.
- `alphaface_256` (556 Mo) : poids non commerciaux selon FaceFusion, qualité non évaluée.
- `simswap_256`, `simswap_unofficial_512` : licence non commerciale, qualité réputée inférieure à HyperSwap.
- `gpen_bfr_512` : licence non commerciale ; GFPGAN 1.4 préféré.
- `styleganex_age.onnx` (1,34 Go, licence S-Lab 1.0 non commerciale) : trop lourd, inutilisable dans un navigateur.

## 6. Mesures utiles pour choisir un fournisseur ONNX Runtime

**CoreML (Mac M3 Pro, onnxruntime 1.32, mesuré par le rôle « outils », non revérifié)** : tous les modèles tournent
sous CoreML (format MLProgram) avec une sortie identique ou quasi identique au CPU (écart moyen ≤ 0,22 niveau de
gris), 3 à 17 fois plus vite (inswapper 1,36 → 0,078 s ; GFPGAN 1,60 → 0,18 s ; ArcFace 0,070 → 0,014 s), **sauf
`hyperswap_1b_256`**, qui échoue à l'exécution en `CPUAndGPU` comme en `ALL` et ne passe qu'en `CPUOnly`
(0,20 s contre 0,34 à 0,86 s pour le CPU d'ONNX Runtime, temps bruités par la charge de la machine). Recette par
modèle et banc : [`banc-coreml/`](banc-coreml/).

**Indépendance du reconnaisseur d'évaluation.** `glintr100` diffère de l'encodeur des swappers (`w600k_r50`) par la
profondeur (R100 contre R50) et les données (Glint360K contre WebFace600K), mais appartient à la même famille
(InsightFace, perte de type ArcFace). Des swappers entraînés contre ArcFace peuvent donc aussi le « tromper » : les
cosinus restent un peu optimistes. C'est pourquoi la vérification du Mode 1 a ajouté SFace (section 2.4).
