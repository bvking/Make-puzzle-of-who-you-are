# J8 — Corrections du mode 2 en direct et préparation du rajeunissement

Jalon du 28/11/2026. Il corrige les limites connues du mode 2 en direct (vérification J7) :

1. âge déclaré (spec §4.3, §4.13) ;
2. plusieurs visages (§4.4) ;
3. visage partiel au bord du cadre ;
4. signe « ″ » de l'étiquette ;
5. « détente » qui soulevait toute la bouche ;
6. comparaison s = 2 depuis A contre R2(R2(A)) (§4.13).

Aucune donnée de visage dans ce document : seulement des écarts, des durées, des rapports et des décisions. Toutes les mesures utilisent la source TEST (portraits publics p03, p04, p05, mouvement synthétique exact) ou des simulations hors de TouchDesigner sur les mêmes portraits. **La caméra n'a jamais été activée** et aucune case de consentement n'a été cochée. Les images produites restent en local, hors du dépôt : `docs/captures/j8/` (ignoré par Git) et le dossier de travail du jalon.

## 1. Âge déclaré

### Construit
- `/app/consentement`, paramètre `Age` (« Âge déclaré ») : entier de 0 à 120, 0 par défaut (0 = non déclaré), placé après « Je confirme être majeur(e) ». C'est la seule source d'âge de l'application : aucun âge n'est estimé.
- Il n'est jamais enregistré :
  - `ConsentExt.AvantSauvegarde()` l'écrit à 0 dans le fichier, sans couper la séance ;
  - `ApresSauvegarde()` le rétablit ;
  - `AppExt.Demarrage()` le remet à 0 à l'ouverture ;
  - « Retirer mon consentement » (`Retire()`) l'efface.
- Règle du mode 2 (`ConsentExt.RegleMode2`, fonction pure) :
  - source TEST : rien n'est exigé (portraits publics) ;
  - source Caméra : consentement de la séance ET âge déclaré ≥ 18.
- Sinon, le mode 2 rend l'image exacte et la deuxième ligne de l'étiquette dit :
  - « âge déclaré requis · image réelle » ;
  - ou « consentement et âge déclaré requis · image réelle » sans consentement de la séance.
- La ligne d'état de `ecran_direct` dit « mode 2 en pause : âge déclaré requis (18 ans ou plus) ».
- `texte_consentement` : le champ, son rôle (seule source d'âge, jamais estimé, jamais enregistré, effacé par le retrait), le comportement sans âge, et la suspension pour plusieurs visages ou un visage au bord du cadre.

### API pour le module FRAN
- `op('/app/consentement').AgeDeclare()` → entier (0 = non déclaré).
- `AutoriseMode2(camera)` → `(autorisé, raison)`, avec raison `''`, `'consentement'` ou `'âge'`.
- `RegleMode2(camera, session, age)` (pure) et `AGE_MIN_MODE2 = 18`.
- Avec la source TEST, le champ sert d'âge de test.
- Règles FRAN de la spec §4.13, à appliquer par son module : refus si l'âge déclaré est < 21, cible ≥ 20 ans, jamais plus de −10 ans.

### Mesures (test de fumée `consentement.age_declare`, `mode2.age_requis_image_exacte`)
- Âge 33, puis enregistrement : 0 dans le fichier, 33 après. Après le retrait : 0. À l'ouverture : 0.
- Règle :

| Cas | Résultat |
|---|---|
| (test, sans séance, 0) | autorisé |
| (caméra, sans séance, 40) | refus « consentement » |
| (caméra, séance, 0) | refus « âge » |
| (caméra, séance, 17) | refus « âge » |
| (caméra, séance, 18) | autorisé |
| (caméra, séance, 65) | autorisé |

- Mode 2 avec autorisation refusée (remplacement temporaire de `AutoriseMode2`, la caméra restant éteinte) : aiguillage sur l'image exacte (actif 0) et étiquette « Image modifiée par IA / âge déclaré requis · image réelle ».
- **Non vérifié avec une vraie caméra** : la caméra n'a jamais été allumée.

## 2. Plusieurs visages

### Construit
- **Worker 1.1** (`worker/worker.py`) :
  - option `--visages` (`num_faces`, 2 par défaut, bornée à 1–4) ;
  - visage principal = le plus grand (largeur 234–454), seul envoyé ;
  - le message `ready` donne `visages_max` ;
  - `PROTOCOLE.md` est à jour.
- **`/app/worker_ia`** : paramètre « Visages cherchés (num_faces) », 2 par défaut. Le worker en cours redémarre quand il change. `WorkerExt.VisagesMax`.
- **`/app/reperes_direct`** : `NbVisages` et `NbVisagesAffiches` (gelés avec les repères affichés). Avec 2 visages ou plus, la garde refuse le résultat (« plusieurs visages »), même si la garde est coupée.
- **Mode 2** : image exacte et étiquette « plusieurs visages · retouche suspendue · image réelle ». Ligne d'état : « plusieurs visages (2) : retouche suspendue ».
- **Source TEST « Deux visages (test) »** (menu Portrait de `/app/capture`) : GLSL TOP `deux_visages` (`scripts/glsl/deux_visages.frag`).
  - p03 et p05 réduits de moitié par la moyenne exacte de 2 × 2 pixels, côte à côte sur blanc. p04 n'est pas utilisé.
  - Le mouvement synthétique s'applique ensuite à toute l'image.
  - `CaptureExt.Verites(trame)` donne les deux vérités. `VeriteReperes` reste pour un seul visage. `ImagePortrait(clé)` sert l'expression de la Select TOP `portrait`.

### Mesures
- **Hors TouchDesigner** (`test_worker.py`, nouveau cas « deux visages ») :
  - n = 2 sur 6/6 images, avec deux visages de même échelle comme avec p05 agrandi ;
  - le visage principal envoyé est bien le plus grand (centre x 0,258 puis 0,662) ;
  - le reste du test est inchangé : jeton refusé, 127.0.0.1 seulement, arrêts 0 / 1,04 s / 0,10 s, aucun fichier écrit.
- **Dans TouchDesigner**, source « Deux visages (test) », 600 trames :
  - 299/299 résultats avec n = 2 ;
  - 600/600 trames avec retouche suspendue (actif 0), raison « plusieurs visages », étiquette et ligne d'état comme ci-dessus ;
  - calcul du worker p50 11,7 ms, p95 12,0 ms (deux passes de repères) ; 29,9 résultats/s ; latence 2 trames.
- **Coût de `num_faces = 2` avec un seul visage** (p04, mouvement ×1, mode 2 animé ; 4 séries de 600 trames alternées 1/2/1/2, machine peu chargée) :

| | num_faces = 1 | num_faces = 2 |
|---|---|---|
| calcul du worker p50 / p95 (ms) | 6,99 / 7,10 et 6,88 / 6,98 | 8,13 / 8,33 et 8,24 / 8,37 |
| débit (résultats/s) | 30,05 et 30,0 | 29,95 et 29,85 |
| latence p50 (ms, trames) | 23,5 (2) et 7,5 (1) | 23,7 (2) et 23,6 (2) |
| latence p95 (ms) | 23,8 | 24,1 |
| trame p50 / p95 / max (ms) | 16,66 / 16,75 / 18,1 et 16,67 / 16,73 / 16,9 | 16,66 / 16,76 / 24,4 et 16,67 / 16,76 / 18,2 |
| calage de la Cache TOP (marqueur de trame) | 599/599 et 599/599 | 599/599 et 599/599 |
| écart lissé calé à la vérité p50 / p95 (px) | 4,30 / 6,03 et 4,41 / 6,18 | 2,91 / 3,48 et 2,85 / 3,46 |

- **Lecture du coût** :
  - +1,2 à 1,4 ms de calcul par image (+17 à 20 %). Avec un visage de moins que `num_faces`, MediaPipe relance son détecteur à chaque image.
  - Le débit et la fluidité ne changent pas (60 i/s, aucune trame au-delà de 33 ms).
  - La latence se stabilise à 2 trames (elle oscillait entre 1 et 2 avec un seul visage cherché).
  - Le calage reste exact.
  - Effet secondaire mesuré : les repères sont plus proches de la vérité (2,9 contre 4,3 px p50). C'est probablement la détection refaite à chaque image ; cela n'a pas été vérifié autrement.
- **Hors TouchDesigner** (`scratchpad/j8/outils/essai_visages.py`, 90 images, sensible à la charge) : 8,0 → 9,3 ms puis 11,1 → 12,7 ms (seconde paire sous charge) ; 2 visages : 17–18 ms.

## 3. Visage partiel au bord du cadre : garde des repères

### Construit
- Module pur `scripts/lib/garde_reperes.py`, Text DAT synchronisé `reperes_direct/garde_reperes`.
- `ReperesExt` l'évalue à chaque résultat et gèle le verdict avec les repères affichés, dans `Fige()` : `FiableAffiche`, `RaisonAffichee`.
- `EtatGarde()` → `{'fiable', 'raison', 'texte', 'nb_visages', 'image', 'present', 'mesures'}`, sans aucune coordonnée.
- Un résultat refusé repart d'un filtre One-Euro neuf : le lissage ne mélange jamais des repères refusés et des repères fiables.
- Le mode 2 ne retouche que si `FiableAffiche` est vrai. Sinon : image exacte, étiquette « <raison> · retouche suspendue · image réelle », ligne d'état « <raison> : retouche suspendue ».
- Règles, dans l'ordre (paramètres de la page Garde de `/app/reperes_direct`) :

| Raison | Règle | Défaut |
|---|---|---|
| plusieurs visages | n ≥ 2 (toujours active) | — |
| visage trop petit | largeur 234–454 < `Gardetaille` | 64 px |
| visage au bord du cadre | l'ovale (36 points) déborde du cadre de plus de `Gardemarge` × W | 0 |
| tête trop inclinée | ligne des coins des yeux 33 → 263 inclinée de plus de `Garderoulis` | 50° |
| repères instables (saut) | médiane des déplacements depuis le résultat précédent / W / trame > `Gardesaut`, ou résidu RMS d'une similitude sur 32 points rigides / W > `Gardedeformation` | 0,08 et 0,04 |
| repères instables (reprise) | après un refus, `Gardestable` résultats cohérents de suite | 2 |
| repères instables (reprise) | pour un NOUVEAU visage (premier résultat, après « aucun visage » ou « plusieurs visages »), `Gardenouveau` résultats cohérents de suite | 15 (≈ 0,5 s) |

- `Garde` décoché : seule la règle « plusieurs visages » reste ; c'est le comportement J7.

### Comment les seuils ont été choisis (mesuré, pas supposé)
- **Simulation exacte de la source TEST hors de TouchDesigner** (`scratchpad/j8/garde/simu_garde.py`) :
  - même portrait préparé, même mouvement synthétique (`warpAffine` bilinéaire, fond blanc), 768 → 384 par moyenne, JPEG 90 ;
  - MediaPipe 1.2.3 VIDEO, même modèle, `num_faces = 2`, même horodatage ;
  - elle reproduit TouchDesigner : sur p04 × 22, 186 résultats avec visage dont 96 > 15 px (max 425 px), contre 200 / 104 / 432 dans TouchDesigner.
- **Scénarios** (p03, p04, p05 chacun) :
  - × 1 (900 résultats) et × 4 (vitesse 4, amplitude 1,5 ; 900 résultats) ;
  - balayage latéral de 640 px, nouveau paramètre `Balayage` de la source TEST, période 20 s, qui fait sortir le visage en entier de chaque côté (1 200 résultats) ;
  - amplitude × 22 de la vérification J7 (1 200 résultats).
- **Résultats bruts faux de plus de 15 px** (écart moyen sur 478 repères) :
  - × 1 : 0 (max 5,2 px) ;
  - × 4 : 0 (max 5,1 px) ;
  - balayage : 3 / 11 / 30 (max 15,4 / 18,9 / 74,0 px) ;
  - × 22 : 105 / 116 / 69 (max 504 / 425 / 257 px).
- **Ce que montre × 22** (dessins regardés, portraits publics) :
  - le visage y est jusqu'à 2,1 fois plus grand que le cadre, et tourné jusqu'à ±132° ;
  - MediaPipe y trouve des faux visages : un « visage » dans un verre des lunettes de p04 quand le vrai visage, énorme et renversé, n'est pas détecté ;
  - ou bien un maillage renversé sur une tête à l'envers.
- **Confirmation par un second détecteur, essayée puis écartée.** BlazeFace, extrait du `face_landmarker.task` officiel : 1,4–1,5 ms par image. Il « voit » aussi le visage dans le verre : 59 des 96 mauvais résultats ont une IoU > 0,3 avec une détection.
- **Rejeu de la règle du module** (`rejouer_module.py`, décisions identiques à celles de TouchDesigner) :

| Scénario | bons résultats refusés | mauvais résultats (> 15 px) | acceptés | dont mauvais |
|---|---|---|---|---|
| × 1 (3 × 900) | 45 (15 par série : la confirmation du démarrage) | 0 | 2 655 | 0 |
| × 4 (3 × 900) | 45 | 0 | 2 655 | 0 |
| balayage (3 × 1 200) | 801 sur 1 258 (677 « bord du cadre ») | 44 | 457 | **0** (écart max accepté 4,2 px) |
| × 22 (3 × 1 200) | 405 sur 405 | 290 | 0 | **0** |

- **Sans la confirmation longue** d'un nouveau visage (`Gardenouveau` = 2) : × 22 laisse passer 11 mauvais résultats (le faux visage dans le verre, stable quelques résultats).
- **Marge de débordement** : 0,02, 0,05 et 0,1 gardent aussi 0 mauvais résultat accepté dans les 4 scénarios. Avec 0,1, le balayage retouche 591 résultats au lieu de 457. 0 reste le défaut, la valeur la plus prudente ; c'est un réglage à revoir avec une vraie caméra.
- **Seuils de saut et de déformation volontairement larges** (× 4 : saut max 0,020 W/trame, déformation max 0,009 W). Le mouvement synthétique est en 2D. Une vraie tête qui tourne (lacet) déforme les repères 2D ; un mouvement latéral rapide réel peut dépasser 0,05 W/trame. Des seuils serrés auraient suspendu la retouche sur de vrais mouvements, ce qui n'est pas mesurable sans caméra.

### Mesures dans TouchDesigner (p04, force s = 1 fixe, worker actif, vérité du mouvement synthétique)
- **Méthode** : `ReperesExt.VerifieGarde(n)`. En fin de trame, l'écart moyen des repères AFFICHÉS (lissés) à la vérité de leur image, le verdict de la garde et l'état du mode 2 (aiguillage actif ou non) ; par résultat, les mesures de la garde. Aucune coordonnée n'est gardée.

| Essai | trames | suivies | suivies > 15 px | retouchées | **retouchées > 15 px** | écart des retouchées p95 / max |
|---|---|---|---|---|---|---|
| × 22, avant (garde coupée = J7) | 1 800 | 398 | 216 (max 432 px) | 398 | **216** | 401,8 / 432,3 px |
| × 22, après | 1 800 | 401 | 186 | 0 | **0** | — |
| balayage 640 px, avant | 2 400 | 883 | 16 (max 20 px) | 879 | **15** | 12,0 / 20,0 px |
| balayage 640 px, après | 2 400 | 944 | 23 | 262 | **0** | 4,3 / 5,5 px |
| × 1, après | 1 800 | 1 800 | 0 | 1 800 | **0** | 3,6 / 4,1 px |
| × 4 (rapide), après | 1 800 | 1 800 | 0 | 1 800 | **0** | 6,9 / 8,9 px |

- **Lecture** :
  - objectif atteint : 0 trame retouchée avec une erreur > 15 px, dans les deux essais de sortie du cadre ;
  - aucun faux positif en × 1 et en × 4 : 1 800/1 800 trames retouchées, aucune suspension après la confirmation du démarrage ;
  - raisons au balayage (trames suivies) : bord du cadre 562, reprise 116 ;
  - raisons en × 22 : bord du cadre 180, tête trop inclinée 99, saut 56, reprise 35, aucun visage 27, plusieurs visages 4.
- **Prix** :
  - la retouche ne reprend que 15 résultats (≈ 0,5 s) après l'apparition d'un visage ;
  - elle est suspendue dès que l'ovale touche le bord du cadre ;
  - en × 22, plus rien n'est retouché.
- **Coût** : `Garde.Evaluer` 0,078 ms par résultat ; la réception d'un résultat sur le fil principal passe de 0,20 ms (J7) à 0,35 ms p50 (0,39 ms p95).
- **Non vérifié** : le comportement sur un vrai visage, de vrais mouvements 3D et un vrai éclairage. Il faudra un essai par l'utilisateur.

## 4. Étiquette : signes ′ ″ ‴

- **Constat aux pixels** dans TouchDesigner (Text TOP `etiquette`, taille 22) :
  - Open Sans dessine ′ exactement comme `'` (0 pixel différent) et ″ presque comme `"` (6 pixels, traits droits à 1,3° et −3,2°) ;
  - Open Sans n'a ni ‴ ni → (glyphes pris ailleurs, vérifié avec fontTools).
- **Polices de macOS vérifiées** (fontTools pour la couverture, pixels pour le rendu) :
  - Lucida Grande (`/System/Library/Fonts`) : ′ 24°, ″ deux traits à 25,8° et 24°, ‴ trois traits séparés, → présent ;
  - Arial (`Supplemental`) : ′ 17,9°, ″ 6,8° et 10,1°, → présent ;
  - Roboto (fournie avec TouchDesigner) : ′ ″ ‴ présents, mais pas →.
- **Choix et repli** (`embellir_direct.POLICES`, `choisir_police`, `adapter_texte`) : Lucida Grande, sinon Arial, sinon Roboto (→ remplacé par ›), sinon la police actuelle avec le texte en ASCII (′ → ', ″ → '', ‴ → ''', → → ->). Jamais de glyphe manquant.
- **Police écrite comme constante** au démarrage de `Mode2Ext` et `EcranDirectExt`, et choisie de nouveau à chaque démarrage. Un menu de police lié par expression peut retomber en silence sur une autre police au rendu.
- **Taille 22 → 18.** Lucida Grande est plus large : à 22, les plus longues deuxièmes lignes dépassaient les 768 px. Taille effective mesurée : 1,32 × la valeur demandée.
  - À 18, la ligne la plus large (« visage au bord du cadre · retouche suspendue · image réelle ») s'arrête à x = 720 sur 768 ; « A″ · retouche légère… » à 642.
  - Rendu vérifié aux pixels : ″ et `"` diffèrent sur 6 235 pixels de la ligne ; ‴ et `'''` sur 4 213 pixels.
- **Même police pour la ligne d'état de `ecran_direct`**, avec des libellés raccourcis (« test p04 »).
- **Planches locales** : `scratchpad/j8/outils/planche_polices.png`, `planche_etiquettes_18.png`.

## 5. Détente : le centre de la bouche ne monte plus

- **Cause.** Les bosses des commissures avaient σ = 0,25 × largeur de bouche dans toutes les directions. Le centre de la bouche est à une demi-largeur de chaque commissure : deux fois exp(−2), soit 27 % de leur levée.
- **Correctif** (`embellir_direct.bosses` et `champ`, shader `embellir_deformation.frag`) :
  - côté intérieur (vers le centre de la bouche), la portée latérale vaut `Detenteinterieur` × la distance de la commissure au milieu des lèvres (13/14), propre à chaque côté (valable de trois quarts) ;
  - le côté intérieur est celui opposé à la poussée latérale de la bosse ; la règle ne dépend pas du sens de l'axe y (vérifié : même champ en y vers le bas et vers le haut) ;
  - le shader lit cette portée dans `uBosses[2i+1].w` ;
  - nouveau paramètre « Portée des commissures vers le centre », page Retouche : 0,35 par défaut, 0 = portée symétrique de la recette.
- **Champ analytique** (repères figés, s = 1, 2, 3 ; rapport = levée du centre / levée des commissures, composante « haut » du visage) :
  - p04 : 13/14 0,260 → 0,036 ; 0/17 0,223 → 0,032 ;
  - p05 : 13/14 0,383 → 0,043 ; 0/17 0,300 → 0,043 ;
  - commissures × 0,9997 (4,96 / 7,17 / 8,15 px sur p04, inchangés) ;
  - pente maximale du champ à s = 3 : 0,20 (p04), 0,27 (p05), donc aucun repli ;
  - interdits à s = 3, sourcils compris : dilatation des yeux 0,002 px, mâchoire 0.
- **Flot DIS** (méthode de la vérification J7) : captures TouchDesigner, source TEST immobile, série « détente seule » (peau, teint, yeux à 0), entrée et rendu de la même trame :

| Portrait | s | levée des commissures (px) avant → après | centre 13/14 / commissures avant → après | 0/17 avant → après |
|---|---|---|---|---|
| p04 | 1 | 5,03 / 5,04 → 5,02 / 5,03 | 0,265 → 0,038 | 0,222 → 0,033 |
| p04 | 2 | 7,25 / 7,27 → 7,23 / 7,23 | 0,268 → 0,037 | 0,234 → 0,032 |
| p04 | 3 | 8,23 / 8,22 → 8,21 / 8,20 | 0,266 → 0,039 | 0,234 → 0,032 |
| p05 | 1 | 4,25 / 4,38 → 4,24 / 4,38 | 0,403 → 0,053 | 0,310 → 0,046 |
| p05 | 2 | 6,12 / 6,26 → 6,12 / 6,26 | 0,402 → 0,059 | 0,310 → 0,050 |
| p05 | 3 | 6,99 / 7,12 → 7,01 / 7,10 | 0,395 → 0,058 | 0,311 → 0,050 |
| p03 (rit) | 1–3 | 0 → 0 (aucun pixel modifié, avant comme après) | — | — |

- Objectif atteint : le centre de la bouche monte de 3,7 à 5,9 % de la levée des commissures (≤ 10 %), sans réduire cette levée (≥ 99,7 %). Aucun effet sur p03.
- Planches locales : `scratchpad/j8/r2/planche-r2r2-*.jpg` (zooms ×3, écarts ×8). Le coin des lèvres se relève, le milieu reste en place.
- **Non validé visuellement** au sens du §8.3 (un seul observateur).

## 6. §4.13 : s = 2 depuis A contre R2(R2(A))

- **Méthode**
  - R2(R2(A)) est fait par la vraie chaîne de TouchDesigner :
    - A′ (s = 1, sortie `rendu`, 8 bits) est enregistré en PNG local (`docs/captures/j8/r2r2/`, ignoré par Git), puis rechargé comme portrait de la source TEST, le temps de la mesure (fichier rétabli ensuite par son expression) ;
    - le worker recalcule les repères sur A′, puis R2 est appliqué à s = 1 ;
    - l'entrée de la seconde passe est égale à A′ au bit près (3/3).
  - Mesures hors produit (`scratchpad/j8/r2/analyse_j8.py`, venv QA) :
    - identité SFace (Apache-2.0, alignement par 5 repères) ;
    - masques et formules de la vérification J7 : peau = recette `embellir.py` ;
    - textures fine (< σ1) et moyenne (σ1–σ2) en rapport à A ;
    - ΔL*, ΔC* moyens dans la peau ; ΔE00 du bas du visage ;
    - flot DIS : déplacement p99,9 dans l'ovale, commissures, septum, monture.

| | A′ (s = 1) | **A″ (s = 2 depuis A)** | R2(R2(A)) | A‴ (s = 3 depuis A), pour comparer |
|---|---|---|---|---|
| SFace cos(·, A) p03 / p04 / p05 | 0,998 / 0,987 / 0,993 | **0,996 / 0,975 / 0,984** | 0,992 / 0,954 / 0,971 | 0,995 / 0,969 / 0,980 |
| texture fine p03 / p04 / p05 | 0,981 / 0,973 / 0,983 | **0,975 / 0,970 / 0,977** | 0,964 / 0,958 / 0,981 | 0,972 / 0,968 / 0,975 |
| texture moyenne p03 / p04 / p05 | 0,940 / 0,979 / 0,928 | **0,919 / 0,972 / 0,905** | 0,890 / 0,964 / 0,871 | 0,911 / 0,970 / 0,897 |
| ΔL* peau p03 / p04 / p05 | −0,08 / −0,12 / −0,30 | **−0,10 / −0,16 / −0,41** | −0,15 / −0,24 / **−0,60** | −0,10 / −0,18 / −0,45 |
| ΔC* peau p03 / p04 / p05 | −0,16 / −0,18 / −0,05 | **−0,15 / −0,19 / −0,06** | −0,32 / −0,33 / −0,09 | −0,14 / −0,19 / −0,06 |
| ΔE00 bas du visage, médiane par pixel p03 / p04 / p05 | 0,61 / 1,04 / 0,58 | **0,77 / 1,23 / 0,76** | 1,19 / 1,55 / 1,03 | 0,85 / 1,33 / 0,83 |
| ΔE00 entre médianes p03 / p04 / p05 | 0,18 / 0,44 / 0,17 | **0,25 / 0,62 / 0,22** | 0,43 / 0,84 / 0,34 | 0,28 / 0,67 / 0,23 |
| déplacement p99,9 (px) p04 / p05 | 5,5 / 4,7 | **7,9 / 6,8** | 11,0 / 9,5 | 9,0 / 7,7 |
| commissures (px) p04 / p05 | 5,0 / 4,3 | **7,3 / 6,3** | 9,9 / 8,7 | 8,3 / 7,1 |
| monture de p04, flot p99 / max (px) | 0,12 / 0,45 | **0,16 / 0,68** | 0,26 / 0,95 | 0,18 / 0,78 |
| septum de p04, flot max (px) | 0,37 | **0,53** | 0,72 | 0,59 |

- **Lecture**
  - « Calculer depuis A » est meilleur sur tous les axes : identité, texture fine et moyenne, couleur, déformation, monture et septum.
  - Même A‴ (s = 3 depuis A, saturé) reste meilleur que R2(R2(A)).
  - R2(R2(A)) dépasse sur p05 la limite |ΔL*| ≤ 0,5 de la spec (−0,60).
  - Une partie de l'écart vient de ce que deux pas entiers se composent : la peau garde (1 − 0,5)² = 25 % de la bande, contre 31 % avec le gain saturant g(2) = 0,69, et la détente fait 2 pas entiers contre 1,44.
- **Artefacts** (zooms ×3, écarts ×8, planches locales) : rien de grotesque ni dans un cas ni dans l'autre. R2(R2(A)) est une version plus forte (commissures plus relevées, contraste de l'iris appliqué deux fois). Monture et septum : déplacements sous le pixel des deux côtés.
- **Décision** : le comportement ne change pas, chaque image clé est calculée depuis A (spec §4.13, « garde le meilleur »).

## Tests et performance

- **Tests de fumée : 50/50** en 556 ms, dont 7 nouveaux tests J8 :
  - `consentement.age_declare` ;
  - `mode2.age_requis_image_exacte` ;
  - `direct.plusieurs_visages` ;
  - `garde.regles` ;
  - `garde.mode2_et_etat` ;
  - `etiquette.police_primes` ;
  - `mode2.detente_centre_bouche`.
- Le test J7 `direct.calage_saut_et_peremption` rétablit maintenant aussi le verdict de la garde qu'il fige.
- **Performance** (590 trames, cycle animé, source TEST en mouvement, worker actif) :
  - 60 i/s ; trames p50 16,1 ms, p95 19,9 ms, max 25,9 ms, aucune au-delà de 33 ms ;
  - GPU du mode 2 p50 3,5 ms, p95 5,9 ms (J7 : 3,1–3,7 / 5,9–6,8) ;
  - Python des Script CHOP : 0,31 ms ;
  - le Text TOP de l'étiquette ne recuit que quand le texte change : environ 3 ms de CPU à chaque changement.
- **Charge** : un autre agent faisait des calculs FRAN en parallèle. Les mesures de coût de `num_faces` ont été faites machine peu chargée (load ≈ 3–4, CPU 70 % libre) et alternées. Le vérificateur final devra les refaire au calme.

## Sauvegarde et confidentialité

- Enregistré par `safe_save` :
  - `MakePuzzle.12.toe`, avec un âge déclaré de 30 pendant la séance : écrit à 0 dans le fichier, 30 après l'enregistrement ;
  - puis `MakePuzzle.13.toe` (108 Ko ; `MakePuzzle.toe` identique), après le nettoyage des valeurs dormantes.
- Relu par `toeexpand` sur une copie (505 fichiers), sans aucune donnée de visage :
  - aucune signature PNG, JPEG ni EXR ;
  - aucune des 2 965 valeurs de repères et d'anneaux des 3 portraits (2 décimales) ;
  - Script CHOP à zéro : `reperes_direct/points` à −1000, `mode2_embellir/points` 478 × 0, `bosses` 12 × 0, `reglages` à 0 ;
  - table du WebSocket DAT réduite à l'en-tête ;
  - `Accepte`, `Majeur`, `Age`, « Activer la caméra » et « Worker actif » absents du fichier (valeur 0) ;
  - `active` de la caméra en expression, constante de repli `off` ;
  - aucune trace du chemin de A′ ;
  - p01/p02, closed-mouth et teeth-smile seulement dans le code qui les refuse.
- État final : worker arrêté, caméra inactive, source TEST, consentement de séance faux, âge 0. Mode 2 en lecture, force 0, A″ ; garde active.
- Images locales du jalon (portraits publics p03–p05 seulement, jamais publiées) :
  - `docs/captures/j8/r2r2/*-A1.png` (ignoré par Git) ;
  - dans `scratchpad/j8/` : `r2/` (captures et planches), `garde/simu/dessins_x22/` (dessins des faux visages) et `outils/` (planches de polices et d'étiquettes, sans visage).

## Problèmes et décisions

- **Garde prudente par défaut** : marge 0, confirmation de 0,5 s pour un nouveau visage. Les seuils de saut et de déformation sont larges, faute de pouvoir mesurer de vrais mouvements 3D. À régler avec l'essai caméra.
- **Retouche qui s'arrête et reprend d'un coup** : la garde bascule entre l'image exacte et l'image retouchée sans fondu. C'est le comportement de J7 pour « aucun visage ». Un fondu court est une amélioration possible (§4.14, raccords).
- **Erreurs passagères pendant le jalon** (journal du textport, aucune erreur d'opérateur restante) :
  - la première écriture de `ReperesExt.py` a été relue par TouchDesigner avant la création de son Text DAT `garde_reperes` : 1 324 erreurs en 10 s ;
  - entre l'écriture de `embellir_direct.py` (bosses à 4 composantes) et celle de `Mode2Ext.py`, le Script CHOP `bosses` a levé 7 erreurs ;
  - puis tout est rentré dans l'ordre. Leçon : créer le DAT, ou adapter l'appelant, avant d'écrire le code qui l'utilise.
- **Valeurs dormantes nettoyées avant l'enregistrement.**
  - Pendant la mesure R2(R2(A)), le paramètre `file` des trois portraits de `donnees` avait reçu une constante temporaire (chemin du PNG A′ local), puis son expression avait été remise. La constante restait en dormance dans le `.toe` (`MakePuzzle.12.toe`).
  - Même chose pour le texte d'essai du Text TOP `etiquette`.
  - Les deux sont remis à vide, expression active ; vérifié dans `MakePuzzle.13.toe`.
- **Hygiène** : viewer coupé sur 6 DAT qui l'avaient encore (règle H1) : `capture/mouvement_test_*`, `worker_ia/canal_callbacks`, `ecran_direct/etat_callbacks`, `reperes_direct/points_callbacks`. `texte_consentement` garde son viewer : c'est un texte à lire.
- **Non fait** : fondu des suspensions ; marquage des exports ; jugement en aveugle (§8.3) ; essai sur un vrai visage.
