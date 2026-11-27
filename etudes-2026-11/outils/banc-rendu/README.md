# Banc de rendu du moteur de morphing

Outil d'étude du 26–27 novembre 2026. Il a servi au [diagnostic du morphing V20](../../01-diagnostic-morphing.md) et
à la comparaison des prototypes ([02 — Prototypes et vérifications](../../02-prototypes-et-verifications.md)).

## L'essentiel

- **Ce que fait le banc** : il ouvre la vraie page de l'application (`v15-multiview.html`) dans Chrome sans
  fenêtre, y charge les portraits publics de `qa/internet-five`, puis enregistre en PNG haute résolution les images
  du **vrai moteur** (Surface 3D « photos » et « argile », Morphing complet 2D) à des positions choisies du trajet A → B.
  Il écrit aussi des planches contact et des mesures objectives.
- **Il ne modifie pas l'application.** Un petit serveur local sert la copie du dépôt en lecture seule. La page
  analysée est une page virtuelle : la vraie page, plus le script `inject.js` ajouté à la fin de son module.
  Rien n'est écrit dans le dépôt, sauf dans `work/`, un dossier ignoré par git.
- **Il sert surtout à comparer** deux versions du moteur sur les mêmes entrées, par exemple V20 et une branche de
  prototype : `compare.py` compare deux dossiers de rendus pixel par pixel.
- **Ordre de grandeur** : la passe complète sur V20 (5 portraits, 10 paires, 3 moteurs, 512 px) a produit 421 images
  en 12,6 s pour l'ensemble de la passe (environ 8 s pour la seule phase de rendu, selon le constructeur d'etape0),
  avec Chrome 158 sur un Mac M3 Pro, sans aucun échec. Une paire (open-laugh → closed-eyes) a
  été refusée par les gardes de l'application pour les trois moteurs : 393 images sont valides et 28 sont des
  rendus « hors garde » de cette paire.
- **Prérequis** : Node.js 22 ou plus récent (testé avec 24.15), Chrome ou Chromium, Python 3 avec `numpy`,
  `opencv-python-headless` et `pillow` (le venv de [`../generatif`](../generatif/README.md) convient), et un accès
  réseau à `cdn.jsdelivr.net` et `storage.googleapis.com` : la page télécharge MediaPipe comme l'application.

## Lancer le banc

Depuis n'importe quel dossier d'une copie du dépôt :

```sh
node etudes-2026-11/outils/banc-rendu/render.mjs            # passe complète → work/rendus/
node etudes-2026-11/outils/banc-rendu/render.mjs --help     # toutes les options
```

Par défaut, `--root` est le dépôt qui contient le banc, trouvé en remontant jusqu'au dossier
`Taquin deux visages interpolés`, et `--out` vaut `<dépôt>/work/rendus`. Chrome est cherché dans `--chrome`, puis
dans la variable `CHROME_PATH`, puis aux emplacements usuels. Le Python des planches et des mesures est `PYTHON`,
sinon `python3`. Le profil Chrome est neuf, créé dans le dossier temporaire du système et supprimé à la fin.

Exemples utiles :

| But | Commande (options à ajouter) |
|---|---|
| Essai rapide sur une paire | `--pairs brow-frown--closed-eyes --positions 0,50,100 --engines full2d --rotation none --native-size none` |
| Rendre une autre version du moteur (branche de prototype) | `git worktree add ../essai feat/morph-sdf-silhouette-20261127` puis `--root ../essai` (sorties dans `../essai/work/rendus`) |
| Préparer seulement les portraits (pour les études génératives) | `--portraits open-laugh,brow-frown,closed-eyes --inputs-only` |
| Couches A ou B seules, déformées par la géométrie du 2D | `--engines full2d,warp-a,warp-b` |
| Résolution native 768 aux positions 25/50/75 | actif par défaut (`--native-size 768`) ; `none` pour l'éviter |

Les études génératives n'utilisent que p03, p04 et p05 (`open-laugh`, `brow-frown`, `closed-eyes`). Les portraits p01
et p02 sont des portraits officiels de personnalités politiques : le banc les utilise seulement pour tester le moteur
de morphing, jamais pour un essai génératif.

## Ce que le banc écrit

| Fichier ou dossier | Contenu |
|---|---|
| `manifest.json` | environnement (Chrome, WebGL, état de MediaPipe), portraits chargés, paires, refus, liste des images avec moteur, sens, position, empreinte SHA-256 et durée ; chemins consignés en relatif |
| `<moteur>/<A--B>/<ab\|ba>/pNNN.png` | une image par position (pourcentage du trajet, sur 3 chiffres) ; `ab` = A→B, `ba` = B→A ; suffixe `_yaw20_pitch10` pour la vue tournée |
| `natif-768/…` | mêmes rendus à la résolution native |
| `hors-garde/…` | rendus de paires **refusées** par les gardes de l'application, construits sans les seuils de qualité pour inspection seulement : **non valides**, à ne jamais présenter comme des résultats (`hors-garde/LISEZMOI.txt`) |
| `inputs/` | portraits préparés (`prepared-<id>.png`, 768² sur fond blanc), recadrages (`crop-<id>.png`) et `landmarks.json` (478 points MediaPipe, blendshapes, contour de tête) |
| `sheets/` | planches contact (`contact_sheets.py`) : grille par moteur, séquences denses, parcours inverse, rotation, comparaison des moteurs à 25/50/75 %, zooms natifs |
| `metrics.json` | mesures objectives (`metrics.py`), décrites ci-dessous |
| `logs/harness.log`, `logs/browser-console.txt` | journal du banc et console de la page |

Toutes ces sorties sont **locales** : elles contiennent des images dérivées des portraits et restent dans `work/`.

## Mesures (`metrics.py`)

Ces indicateurs servent à **comparer** deux versions du moteur sur les mêmes entrées. Ils ne mesurent pas le naturel
d'un visage.

| Mesure | Définition | Lecture |
|---|---|---|
| `coverage` | part des pixels non blancs (un canal < 250) | silhouette présente |
| `sharpness` | variance du laplacien (gris 0–255) à l'intérieur du visage (masque non blanc érodé de 3 %) | baisse = flou |
| `lightGray` | part des pixels gris clairs peu saturés (S < 0,06, V entre 0,55 et 0,93) ; non calculé en argile | indicateur de silhouettes fantômes grises |
| `midSharpnessRatio` | netteté à 50 % / moyenne des nettetés à 0 et 100 % (A→B, taille principale) | < 1 : milieu voilé ou doublé |
| `maxLightGray` | maximum de `lightGray` sur les positions de la grille | double tête grise |
| `jumpRatio` (séquences denses) | écart maximal / écart médian entre images consécutives (0–255) | à-coup si élevé |
| parcours inverse | écart moyen et maximal entre B→A à p et A→B à 100 − p | symétrie du trajet |

Exemple tiré du diagnostic : sur V20, la netteté à 50 % vaut 0,60 de celle des photos en 2D et 0,61 en 3D
(voir [01](../../01-diagnostic-morphing.md)).

## Comparer deux passes (`compare.py`)

```sh
python3 compare.py work/rendus ../essai/work/rendus [--subset] [--include-inputs] [--json rapport.json]
```

Pour chaque PNG présent des deux côtés : identique ou non, écart absolu moyen et maximal (0–255, canaux RGBA) et
nombre de pixels différents. Les pixels décodés sont comparés, pas les octets PNG. Code de sortie 0 si tout est
identique, 1 sinon (fichiers manquants compris). `--subset` limite la comparaison aux fichiers communs.

## Fichiers

| Fichier | Rôle |
|---|---|
| [`render.mjs`](render.mjs) | programme principal : serveur local, Chrome piloté par le protocole DevTools, planification des rendus, `manifest.json` |
| [`inject.js`](inject.js) | code ajouté dans le module de la page : chargement des portraits, choix d'une paire, appel des moteurs (`renderSurface3DMorph`, `renderFullMorph`), moteurs facultatifs `warp-a` / `warp-b` |
| [`contact_sheets.py`](contact_sheets.py) | planches contact (police : variable `BANC_RENDU_POLICE`, sinon polices système usuelles) |
| [`metrics.py`](metrics.py) | mesures objectives → `metrics.json` |
| [`compare.py`](compare.py) | comparaison de deux passes |

**Contrat avec l'application.** Le banc vérifie que la page contient les fonctions qu'il appelle
(`renderSurface3DMorph`, `renderFullMorph`, `cropImportedFace`, `candidateFromCanvas`, `prepareWhitePortrait`,
`autoAlign`, `landmarkerReady`) et s'arrête avec un message clair si l'une d'elles manque. Il suppose aussi que
`qa/internet-five/manifest.json` décrit exactement cinq portraits.

## Vérifications faites lors de la publication (27/11/2026)

- `node --check` sur `render.mjs` et `inject.js`, `python3 -m py_compile` sur les trois scripts Python : sans erreur.
- Essai réel de la version publiée sur la copie locale de V20 (commit `6dc9278`) : une paire
  (brow-frown → closed-eyes), trois positions, moteurs `full2d`, `warp-a`, `warp-b` → 9 images, 0 échec, 0 refus,
  planches et mesures écrites. `compare.py` : les 3 images `full2d` sont identiques au pixel près à celles de la
  passe du diagnostic (26/11/2026, version d'étude du banc). Puis `--inputs-only` sur un portrait : portrait préparé
  identique, octet pour octet, à celui de l'essai précédent.
- Différences avec la version d'étude : chemins par défaut relatifs au dépôt, recherche de Chrome portable, profil
  temporaire hors du dépôt, chemins relatifs dans les manifestes, options `--portraits` et `--inputs-only`, moteurs
  `warp-a` / `warp-b` (repris de l'étude « hybride », désactivés par défaut). La logique de rendu est inchangée.
