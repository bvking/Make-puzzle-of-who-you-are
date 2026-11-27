# Outils génératifs : changement de visage, embellissement, « visage opposé », bancs de vitesse

Code d'étude du 27 novembre 2026, nettoyé pour publication. Il accompagne les rapports
[04 — Mode 1](../../04-mode1-changement-de-visage.md), [05 — Mode 2](../../05-mode2-embellissement.md),
[06 — Visage opposé](../../06-visage-oppose.md) et [07 — Faisabilité, licences, droit](../../07-faisabilite-licences-droit.md).

## L'essentiel

- **C'est du code de recherche, pas une fonction de l'application.** Tout tourne en local (ONNX Runtime sur CPU ou
  CoreML, MediaPipe, Chrome pour le banc navigateur), sans aucune requête réseau pendant les calculs. Le réseau ne
  sert qu'à télécharger les modèles, et au banc de rendu, qui charge MediaPipe depuis un CDN comme l'application
  quand il prépare les portraits.
- **Rien de lourd ni de personnel n'est publié** : aucun poids, aucune image, aucune sortie. Les modèles se
  téléchargent avec [`telecharger_modeles.sh`](telecharger_modeles.sh) (empreintes contrôlées, voir
  [MODELES.md](MODELES.md)). Les images produites pendant l'étude (visages échangés, A′ et A″, visages « opposés »)
  sont **restées dans le dossier de travail local** et ne sont pas publiées.
- **Portraits autorisés : p03, p04, p05 seulement** (anonymes, licences CC). p01 et p02 sont des portraits officiels de
  personnalités politiques : ils ont été **exclus de tous les essais génératifs**, et les scripts d'étude, qui
  désignent les portraits par leur nom, refusent de les charger (`lib/chemins.py`, fonction `verifier_portrait`).
  Les sous-commandes de `lib/faceswap.py` prennent en revanche des chemins d'images quelconques et ne font pas ce
  contrôle : c'est alors à l'utilisateur de respecter la règle.
- **Licences : usage d'étude seulement.** Toute la chaîne de changement de visage dépend de modèles InsightFace
  réservés à la recherche non commerciale. HyperSwap n'a aucun texte de licence publié. FRAN est visé par le brevet
  américain US 12,307,616 B2. FairFace est non commercial et prédit l'origine : il ne sert qu'à l'évaluation hors
  ligne, et le code publié **ne lit jamais sa sortie « origine »**.
- **Code repris de FaceFusion.** Quelques fonctions transcrivent des formules et des coefficients du code de
  FaceFusion : `edit_expression`, `ratios` et `liveportrait` dans `oppose/edition.py`, `lp_expression_edit`,
  `box_mask`, `fran` et `liveportrait` dans `embellir/embellir.py`, et les gabarits d'alignement ainsi que le
  « pixel boost » de `lib/faceswap.py`. La licence actuelle de FaceFusion (« OpenRAIL-AS ») n'a pas de texte publié
  (voir [MODELES.md](MODELES.md), section 3). Ces fonctions sont à faire vérifier avant toute réutilisation hors de
  l'étude. Les bornes d'expression, elles, ne sont pas recopiées : elles sont lues dans un fichier téléchargé à part.
  **Ces trois fichiers (`lib/faceswap.py`, `embellir/embellir.py`, `oppose/edition.py`) ne sont pas publiés dans cette
  version** : ils restent dans le dossier de travail local du propriétaire, en attendant sa décision sur la licence de
  FaceFusion. Les scripts qui les importent ne s'exécutent donc pas tels quels depuis le dépôt.
- **Résultats, en une ligne par sujet** (détails et chiffres dans les rapports) :

| Sujet | Résultat principal | Statut |
|---|---|---|
| Mode 1, changement de visage | aucune approche testée ne transforme progressivement A en B (identité, expression **et** cheveux) avec des images réalistes du début à la fin ; le swap ne remplace que l'intérieur du visage | vérifié par verif-qualite |
| Mode 2, embellissement | la recette R3s se reproduit au pixel près, mais le vérificateur conseille de **ne pas la retenir telle quelle** : aucun visage n'y paraît visiblement plus joyeux, FRAN lisse la peau, le garde-fou d'âge est défaillant | vérifié et corrigé par verif-embellir |
| Visage opposé | seule l'« expression contraire » (LivePortrait) est réaliste, progressive et sans danger sur les trois portraits ; tout changement d'identité a fait dériver l'origine perçue ou le genre sur au moins un portrait | vérifié et corrigé par critique-oppose |
| Navigateur / iPhone | hyperswap en WebGPU : 68 ms par image dans Chrome sur Mac, 168–171 ms dans le moteur de Safari, avec 3,2 à 4,3 Go de mémoire pour une limite d'environ 2 Go sur iPhone : **pas faisable sur iPhone en l'état** | vérifié par verif-faisabilite |

## Règles d'usage (à respecter même en local)

1. Traiter les photos **sur la machine** ; ne rien envoyer à un service tiers.
2. N'utiliser que des photos de **personnes adultes qui ont donné leur consentement explicite** ; jamais de mineur, ni
   de personnalité politique.
3. **Aucune inférence d'origine** à partir d'un visage (AI Act, art. 5(1)(g)) ; pas d'âge estimé automatiquement pour
   décider d'une transformation : utiliser un âge déclaré.
4. Toute image produite porte la mention **« image modifiée par IA »** et ne quitte pas le dossier de travail sans
   l'accord de la personne. Le cadre juridique (AI Act art. 50, code pénal art. 226-8, droit à l'image, RGPD) est
   résumé dans [07, section 4](../../07-faisabilite-licences-droit.md).

## Installation

```sh
# depuis la racine du dépôt ; work/ est ignoré par git
python3.12 -m venv work/venv-etudes
work/venv-etudes/bin/pip install -r etudes-2026-11/outils/generatif/requirements.txt
etudes-2026-11/outils/generatif/telecharger_modeles.sh --licences-lues tout   # ≈ 2,7 Go, après lecture de MODELES.md
# portraits préparés 768² + repères MediaPipe (p03, p04, p05 seulement) → work/rendus/inputs/
node etudes-2026-11/outils/banc-rendu/render.mjs --portraits open-laugh,brow-frown,closed-eyes --inputs-only
```

Il faut aussi Node.js 22 ou plus récent et Chrome ou Chromium (variable `CHROME_PATH` si Chrome n'est pas à son
emplacement habituel). Lancer Python avec `-I` (mode isolé), comme pendant l'étude. Environnement d'étude :
Python 3.12.10, macOS sur Mac M3 Pro (18 Go), versions exactes dans [requirements.txt](requirements.txt). Le banc
CoreML ne fonctionne que sous macOS ; le reste n'a été essayé que sous macOS.

### Emplacements (variables d'environnement)

Tous les défauts sont sous `<dépôt>/work/`, détecté en remontant jusqu'au dossier `Taquin deux visages interpolés`.

| Variable | Défaut | Contenu |
|---|---|---|
| `ETUDES_DEPOT` | dépôt détecté | racine du dépôt |
| `ETUDES_TRAVAIL` | `<dépôt>/work` | dossier de travail local |
| `FACESWAP_MODELS` | `<travail>/modeles` | poids ONNX et `.task` ([MODELES.md](MODELES.md)) |
| `ETUDES_ENTREES` | `<travail>/rendus/inputs` | `prepared-<id>.png` et `landmarks.json` du banc de rendu |
| `ETUDES_SORTIES` | `<travail>/generatif` | images et mesures produites |
| `FACEFUSION_SRC` | `<travail>/sources/facefusion` | fichier source FaceFusion lu pour les bornes d'expression LivePortrait |
| `NAV_DONNEES` | `<travail>/navigateur/data` | tenseurs précalculés du banc navigateur |
| `NAV_VENDOR` | `<travail>/navigateur/vendor/onnxruntime-web-1.31.1/dist` | ONNX Runtime Web servi à la page |
| `FACESWAP_PROVIDER` | `cpu` | `cpu` ou `coreml` |
| `FACESWAP_COREML_UNITS` | `CPUAndGPU` | unités CoreML, lues à la création de chaque session (`CPUOnly` pour hyperswap) |
| `FACESWAP_THREADS`, `EMB_THREADS` | 4 à 6 | fils d'ONNX Runtime |

## Contenu

| Dossier | Fichiers | Rôle |
|---|---|---|
| [`lib/`](lib/) | `faceswap.py`, `test_faceswap.py`, `chemins.py` | bibliothèque commune : détection SCRFD, alignement, encodage ArcFace, slerp d'identité, swap (hyperswap, inswapper, ghost), GFPGAN, score d'identité indépendant (glintr100) ; tests ; emplacements et liste des portraits autorisés |
| [`embellir/`](embellir/) | `embellir.py`, `run_batch.py`, `run_r3s.py`, `run_eval.py`, `evaluer.py` | Mode 2 : opérateur E (A → A′), recettes R1, R2, R3, R3s ; chaînes A → A′ → A″ → A‴ ; mesures et planches |
| [`oppose/`](oppose/) | `expression_contraire.py`, `anti_visage_contraint.py`, `edition.py`, `teint.py`, `commun.py`, `extraire_visage_canonique.py` | « visage opposé » : les trois définitions retenues par la vérification adverse |
| [`navigateur/`](navigateur/) | `page/index.html`, `page/bench.mjs`, `scripts/drive.mjs`, `scripts/prep.py`, `scripts/prep_edit.py`, `scripts/convert.py`, `plans/p0–p4.json` | banc ONNX Runtime Web (WASM, WebGPU) piloté dans Chrome, ou ouvert à la main dans Safari |
| [`banc-coreml/`](banc-coreml/) | `bench_coreml.py`, `bench_driver.py`, `e2e_coreml.py` | banc CPU contre CoreML (macOS), modèle par modèle puis de bout en bout |

## Mode 1 : changement de visage (`lib/`)

```sh
cd etudes-2026-11/outils/generatif/lib
python -I test_faceswap.py                     # 10 tests (≈ 25 s ; --rapide : inswapper seul, sans GFPGAN)
python -I faceswap.py swap --target A.png --source B.png --out S.png --model hyperswap_1b_256
python -I faceswap.py interpolate --target A.png --a A.png --b B.png --t 0:1:0.05 --outdir sequence/
python -I faceswap.py score --ref B.png S.png  # cosinus glintr100
```

Ce que l'étude a établi (rapport [04](../../04-mode1-changement-de-visage.md)) :
- le swap ne remplace que **l'intérieur du visage** : la pose, l'expression, l'ovale, les cheveux, l'éclairage et les
  lunettes restent ceux de la cible, et `swap(A, e_A)` n'est pas exactement la photo A ;
- `hyperswap_1b_256` est le meilleur compromis des trois swappers (rôle qualite) ; le vérificateur ajoute que le
  réalisme échoue nettement à 768 px quand B porte des lunettes, et que les scores glintr100 sont optimistes (même
  famille ArcFace que l'encodeur des swappers) : un second reconnaisseur (SFace) voit moins de B, et encore du A, dans
  13 swaps sur 72 ;
- GFPGAN fait perdre 0,03 à 0,06 de cosinus d'identité : déconseillé ;
- la slerp d'identité ne donne pas de progression régulière : l'identité bascule (la part du changement concentrée
  en un seul pas varie selon le sens ; le chiffre « 70 % en un pas » ne vaut que pour 2 sens sur 6).

## Mode 2 : embellissement A → A′ → A″ (`embellir/`)

```sh
cd etudes-2026-11/outils/generatif/embellir
python -I run_r3s.py --cles brow-frown,closed-eyes,open-laugh                  # reproduit l'étude (âge estimé)
python -I run_r3s.py --cles closed-eyes --age-declare closed-eyes=41 --fran-mode differentiel
python -I run_batch.py                                                          # R1, R2, R3 (âge estimé)
python -I run_eval.py --etapes mesures,progression,planches                     # mesures et planches LOCALES
```

Ce que la vérification adverse (verif-embellir) a établi, rapport [05](../../05-mode2-embellissement.md) :
- **reproductible** : R3s A′, A″ et A‴ refaits au pixel près (9 images sur 9), mesures identiques ;
- **même personne** : cosinus glintr100 (A′, A) de 0,961 à 0,989, soit l'équivalent d'un morph de 2 à 11 % vers un
  inconnu ; A″ de 0,908 à 0,961 (6 à 18 %) ; A‴ de 0,870 à 0,939 (10 à 22 %) ;
- **plus jeune** pour les deux sujets de plus de 40 ans (FRAN seul à −5 ans : −5,1 et −3,2 ans estimés) ; **pas
  visiblement plus joyeux** (MediaPipe ne voit aucun sourire, mouthSmile ≤ 0,04) ;
- **peau** : FRAN lisse déjà la peau à Δ âge = 0 (il ne garde que 0,43 / 0,47 / 0,75 de l'énergie fine) ; le mode
  **différentiel** la conserve (1,03 / 0,99 / 0,97) pour le même rajeunissement : d'où l'option `--fran-mode
  differentiel` ajoutée à `run_r3s.py` (le défaut reste le mode direct de l'étude) ;
- **garde-fou d'âge défaillant** : l'âge source est la moyenne de deux estimateurs instables, et FRAN 24,4 → 20 ans a
  été appliqué dès A′ à un visage que FairFace place à 77 % dans la tranche 10–19 ans. D'où l'option `--age-declare`
  (âge déclaré, refus sous 21 ans) ; sans elle, le script reproduit l'étude, avec ce défaut ;
- **conseils non implémentés ici** : calculer chaque image clé depuis A (jamais E(E(A))), s'arrêter à A″, ne pas
  dépasser −10 ans, masquer l'intérieur de la bouche ; le classement du vérificateur met en tête une retouche
  classique « R2 sûre » (sans agrandissement des yeux ni amincissement de la mâchoire), qui n'existe pas encore comme
  réglage prêt à l'emploi.

## Visage opposé (`oppose/`)

```sh
cd etudes-2026-11/outils/generatif/oppose
python -I extraire_visage_canonique.py                       # une fois : modèle canonique MediaPipe → work/modeles/derives/
python -I expression_contraire.py                            # rang 1 : expression contraire, intensité 0 → 1
python -I expression_contraire.py --cles brow-frown --age-declare brow-frown=30   # rang 2 : + âge miroir (âge déclaré)
python -I anti_visage_contraint.py --recherche --k 1,2,3     # rang 3 : recherche seulement
```

Classement de la vérification adverse (critique-oppose), rapport [06](../../06-visage-oppose.md) :

| Rang | Définition | Publié ici | Ce qu'il faut savoir |
|---|---|---|---|
| 1 | expression contraire (paires antagonistes par LivePortrait) | `expression_contraire.py` | même personne (glintr100 0,78 à 0,90), 1,2 à 2,2 niveaux d'écart par pas, teint stable (≤ 2,2 ΔE00) ; ne change ni l'identité ni les cheveux ; tristesse inaccessible pour p03 |
| 2 | contraire d'état : expression contraire + âge miroir (FRAN) | `expression_contraire.py --age-declare` | même personne (0,70 à 0,80) ; **âge déclaré seulement** (l'estimateur genderage donnait de 5 à 63 ans pour la même femme adulte) ; cible bornée à [25 ; 70] ans et à ±20 ans ; question d'âgisme ; se confond avec A′ du Mode 2 pour un visage âgé |
| 3 | anti-visage contraint (M = A aux proportions du visage canonique, réflexion d'identité, hyperswap) | `anti_visage_contraint.py --recherche` | pas perçu comme une autre personne (glintr100 M↔B 0,57 à 0,75) ; bouche ouverte mal rendue ; nez normalisé vers un gabarit de provenance non documentée (−16 % pour p03) ; changement d'identité concentré entre t = 0,80 et 0,88 |
| 4 | visage miroir gauche ↔ droite | non (aucune IA) | sûr mais presque invisible |
| 5 | visage opposé complet (+ coiffure contraire) | non | aucun éditeur de cheveux dans la chaîne : non démontré |
| 6 à 8 | anti-identité filtrée par un classifieur d'origine, anti-identité brute (antipode), anti-caricature de forme | **non, exclus** | les essais ont montré une dérive de l'origine perçue ou du genre, ou des visages déformés ; un classifieur d'origine ne doit pas servir de garde-fou |

`teint.py` reprend la mesure robuste du teint de la vérification (tout le bas du visage, médiane robuste, ΔE00) :
les disques des joues des premiers essais exagéraient les écarts de 2 à 6 fois. Aucun estimateur d'origine ni d'âge
automatique n'est publié.

## Banc navigateur (`navigateur/`)

```sh
cd etudes-2026-11/outils/generatif/navigateur/scripts
python -I prep.py && python -I prep_edit.py && python -I convert.py   # tenseurs de référence + variantes fp16
node drive.mjs --plan ../plans/p1.json --name p1      # swappers et encodeur : WASM, WebGPU natif, JSEP
node drive.mjs --serve-only                           # page manuelle : http://127.0.0.1:8811/page/index.html?manual=1
```

Le pilote sert la page sur deux ports locaux : 8811 sans COOP/COEP (comme GitHub Pages, donc WASM à un seul fil) et
8812 avec COOP/COEP (WASM multi-fil). Chaque essai lance un Chrome neuf, mesure création de session, première
inférence, régime établi, PSNR ou cosinus contre Python, et mémoire (RSS ; empreinte `footprint` sous macOS). Plans :
`p0` sondes + encodeur, `p1` swappers, `p2` modèles d'édition et GridSample, `p3` mode strict (sans repli CPU),
`p4` recontrôle d'hyperswap. Le mode manuel est prévu pour le test sur un vrai iPhone, qui reste à faire
(voir [07, section 1.7](../../07-faisabilite-licences-droit.md)). Attention : le pilote n'écoute que sur
`127.0.0.1`, en HTTP. Un iPhone ne peut donc pas l'atteindre, et WebGPU exige de toute façon HTTPS. Pour ce test, il
faut un autre serveur, en HTTPS et joignable depuis le réseau local, qui serve les mêmes chemins (`/page/`,
`/vendor/`, `/data/`, `/models/`). Ce serveur n'est pas fourni.

## Banc CoreML (`banc-coreml/`, macOS)

```sh
cd etudes-2026-11/outils/generatif/banc-coreml
python -I bench_coreml.py prep
UNITS=CPUAndGPU,ALL,CPUOnly python -I bench_driver.py     # modèle par modèle, un sous-processus chacun
python -I e2e_coreml.py                                    # bout en bout : hyperswap en CPUOnly, le reste en CPUAndGPU
```

Mesuré par le rôle « outils » (non revérifié par un tiers) : sous CoreML, sortie identique ou quasi identique au CPU
et calcul 3 à 17 fois plus rapide, sauf hyperswap, qui ne s'exécute qu'en `CPUOnly`.

## Ce qui a été vérifié lors de la publication (27/11/2026)

En plus des vérifications adverses de l'étude, le code **publié** a été relancé sur la copie locale de V20 avec les
modèles officiels :

| Essai | Résultat |
|---|---|
| `python3 -m py_compile` (tous les `.py`), `node --check` (tous les `.mjs` et `.js`) | sans erreur |
| `lib/test_faceswap.py` | 10 tests sur 10 |
| `embellir/run_r3s.py` sur p04 (mode de l'étude) | R3s_1, R3s_2, R3s_3 identiques au pixel près aux images de l'étude (écart maximal 0) |
| `embellir/run_r3s.py --fran-mode differentiel --age-declare` sur p05 ; refus d'un âge déclaré de 19 ans et du portrait p01 | fonctionne ; refus attendus |
| `oppose/expression_contraire.py` et `anti_visage_contraint.py` sur p04 | expression contraire (intensité 1), M et B (k = 3) identiques au pixel près aux images de l'étude ; glintr100 A↔B 0,087 et M↔B 0,646, comme dans l'étude |
| `oppose/extraire_visage_canonique.py` | modèle canonique identique à celui de l'étude |
| `navigateur/scripts/prep.py`, `prep_edit.py`, puis `convert.py --skip-existing` | 28 tenseurs identiques, octet pour octet, à ceux de l'étude ; variantes fp16 de l'étude réévaluées (pas reconverties) : arcface fp16 cosinus 1,0, ghost fp16 PSNR 64 dB |
| `navigateur/scripts/drive.mjs`, plan `p0` (Chrome 158) | arcface en WebGPU 18,9 ms, en WASM 1 fil 297 ms (étude : 20 et 316 ms) |
| `banc-coreml/e2e_coreml.py` | écarts CoreML / CPU identiques à ceux de l'étude (moyen 0,0914, max 4 niveaux ; avec GFPGAN 0,1069 et 5) ; cosinus glintr100 swap → B 0,8011 |
| `telecharger_modeles.sh`, sans réseau, sur des fichiers déjà présents (bash 3.2 de macOS) | 21 fichiers contrôlés, empreintes conformes ; extractions de l'archive et du paquet npm conformes ; refus sans `--licences-lues` |

Le script de téléchargement n'a pas été essayé avec un vrai téléchargement complet (2,7 Go) lors de la publication.

## Ce qui n'est pas publié

- Les poids, les images, les planches, les journaux et les sorties de mesure : ils restent dans le dossier de travail local.
- Les scripts propres aux rôles « qualite », « hybride » et aux vérifications adverses : ils dépendent d'images
  intermédiaires de l'étude. Leurs conclusions sont dans les rapports 04 à 07.
- Le code des définitions exclues du « visage opposé » (antipode, ψ < 0, anti-caricature, filtrage par classifieur
  d'origine) et la sortie « origine » de FairFace.
