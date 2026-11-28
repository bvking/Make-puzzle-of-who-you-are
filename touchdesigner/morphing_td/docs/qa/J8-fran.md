# J8 — Rajeunissement avancé FRAN en direct (option du mode 2)

Jalon du 28/11/2026. Option « Rajeunissement avancé (ordinateur) » du mode 2 en direct (spec §4.13 point 3, §6.1–6.2, annexes C, E.1, E.3) : A′ = A + FRAN(a → a − 5) − FRAN(a → a), A″ = A + FRAN(a → a − 10) − FRAN(a → a), a = âge **déclaré** (jamais estimé), calculés **une fois** sur une image figée dans un worker local, puis **transportés en direct** par le maillage MediaPipe sur l'image courante, **avant** la retouche R2.

Aucune donnée de visage dans ce document : seulement des écarts, des durées, des tailles et des décisions. Tout a été fait avec la **source TEST** (portraits publics **p03 et p05 seulement** pour FRAN ; p04 exclu, âge incertain) et le mouvement synthétique exact. **La caméra n'a jamais été activée**, aucune case de consentement n'a été cochée ; l'« âge déclaré » utilisé (45, 20, 0) est une **valeur de test arbitraire**. Les images produites restent locales (dossier de travail du jalon, hors du projet), jamais publiées.

## 1. Ce qui est construit

### Worker (`morphing_td/worker/`)
- `fran_worker.py` : processus séparé, lancé à la demande (option + acquittement), arrêté à la désactivation, au retrait de l'acquittement ou du consentement, à la fermeture, ou si TouchDesigner disparaît. WebSocket 127.0.0.1, jeton `FRAN_JETON` (jamais envoyé sur la connexion depuis la revue de code : poignée de main par preuves HMAC, §10), **télémétrie d'onnxruntime coupée** (`ORT_DISABLE_TELEMETRY=1`, voir §5), refus par le worker lui-même (âge < 21 ou > 100, k ∉ {1, 2}, cible < 20 ans, plus de −10 ans, pose tournée, tailles), annulation, purge, santé (empreinte mémoire), sortie immédiate. Protocole : `PROTOCOLE.md` (section « Worker FRAN »).
- `fran_delta.py` : module de la préparation (code original), intégré ; noms d'étapes sans âge ; `calculer_deltas_parallele` (3 sessions) ; Δ dans l'image pour le contrôle de parité.
- `memoire_mac.py` : empreinte mémoire d'un processus (`proc_pid_rusage`, identique à `/usr/bin/footprint`).
- `requirements.in` / `requirements.txt` : + `onnxruntime==1.32.0` et `protobuf==7.36.2`, empreintes relues sur PyPI ; installés dans `.venv` ; `pip check` sans erreur ; le worker de repères est inchangé (`test_worker.py` : mêmes écarts qu'en J7).
- `modeles.json` : entrées `selfie_multiclass` et `fran` (**optionnelle**, texte de l'agent licences) ; `telecharger_modeles.py` ne télécharge une entrée optionnelle que sur `--avec fran`.
- `models/fran.onnx` copié après contrôle du SHA-256 (`725bb979…570933b`, 130 785 959 octets) ; `models/.gitignore` (tout le dossier hors Git).
- Tests : `test_fran_delta.py` (28 ; le 28e compare les appels parallèles aux appels successifs), `test_fran_direct.py` (6 depuis la revue, cohérence TouchDesigner / worker), `test_fran_connexion.py` (9, revue de code : connexions sans modèle), `test_fran_worker.py` (bout en bout, p03 et p05).

### TouchDesigner (`/app/mode2_embellir`)
- **Page « Rajeunissement »** : avertissement de l'agent licences en entier (titre + 5 lignes en lecture seule, et en infobulle), **interrupteur « Rajeunissement avancé (ordinateur) »** (`Franactive`, défaut 0, écrit 0 dans le .toe), **case d'acquittement** (`Franacquitte`, libellé (b) en entier, défaut 0, écrite 0), **« Calculer (regardez la caméra de face) »**, **« Effacer le rajeunissement »**, **« État »** (lecture seule). Text DAT `avertissement_fran` (viewer actif) : avertissement, case, fonctionnement, provenance.
- **Sous-COMP `fran`** (`FranExt`, module pur `fran_direct`, `agents_md`) : `entree` (image calée) → `rendu_delta` (Render TOP 768², rgba32float, fond 0) du `maillage` (Script SOP : topologie MediaPipe 852 triangles, 478 points à l'origine, attribut `Pidx` ; aucune donnée de visage) avec le GLSL MAT `materiau` (`scripts/glsl/fran_transport.vert/.frag` : positions = repères **affichés** de l'image courante, coordonnées de texture = repères de l'image **figée** dans l'espace du Δ, z MediaPipe et test de profondeur, faces arrière non éliminées comme au J3, Δ = w1·Δ1 + w2·Δ2) → `ajout` (GLSL TOP rgba32float, `scripts/glsl/fran_ajout.frag` : entrée + Δ × (1 − bouche), masque de l'intérieur de la bouche recalculé sur les repères **courants**) → `sortie`. Textures `delta1`, `delta2` (Script TOP 512² rgba16float), `uv_fige`, `sommets`, `reglages` (Script CHOP) : vides pendant l'enregistrement.
- **Ordre FRAN puis R2** : Switch TOP `entree_r2` (entrée exacte, ou image + Δ quand FRAN est posé) → `lab` et `retouche` ; l'`aiguillage` du mode 2 reprend toujours l'entrée **exacte** (s = 0, pas de visage, suspension).
- **Poids** (`fran_direct.poids_images_cles`) : s ∈ [0, 1] → s·Δ1 ; [1, 2] → Δ1 → Δ2 ; au-delà (A‴) → Δ2 seul (**jamais plus de −10 ans**). × gain du direct (écart de pose à l'image figée 12° → 25°, vitesse des 5 points 1 → 2,5 px/trame, plancher 0,4 ; lissé τ = 0,2 s).
- **Étiquette** : « Image modifiée par IA » + deuxième ligne « A′ · retouche · rajeunissement avancé −5 ans · non réelle », « A″ · retouche · rajeunissement avancé −10 ans · non réelle », en transition « A′ → A″ · rajeunissement avancé −10 ans · non réelle » (années réelles si la cible bute sur 20 ans : −7 ans pour a = 27). Ligne d'état de `ecran_direct` : « rajeunissement : <état> ».
- **Conditions de « Calculer »** (`fran_direct.regle_calcul`) : option + acquittement ; caméra : consentement de la séance ; source TEST : p03 ou p05 **seulement**, et le fichier lu doit être exactement leur PNG public (SHA-256, revue de code) (p04 : « portrait de test exclu du rajeunissement (âge incertain) » ; « Deux visages » exclu) ; âge déclaré de 21 à 100 ans (0 : « âge déclaré requis (21 ans ou plus) ») ; worker FRAN prêt, worker de repères actif ; un seul visage suivi, fiable (garde J8), de face (|lacet| ≤ 20°, |tangage| ≤ 15°). L'image figée est l'image **exacte** affichée (`entree` = Cache TOP calée) lue en fin de trame avec **ses** repères ; avec le marqueur de la source TEST, le numéro d'image est vérifié.
- **Effacement** des Δ et de l'image figée (mémoire seulement) : retrait du consentement (et acquittement à refaire, worker arrêté), option coupée, acquittement retiré, changement de source ou de portrait, rupture du suivi du visage (résultat « aucun visage », saut, coupure : tout de suite, revue de code), repères seulement périmés pendant 1 s, plusieurs visages, changement d'âge, arrêt ou redémarrage d'un des deux workers, fermeture, « Effacer ». Jamais dans le .toe.

## 2. Choix « fil du worker » ou « processus séparé » (mesuré)

| | fil dans le worker de repères | processus séparé (retenu) |
|---|---|---|
| repères pendant un calcul FRAN (banc hors TD, 30 Hz) | 30,05 résultats/s, calcul p95 12,1 ms | 30,05 résultats/s, calcul p95 11,5 ms |
| mémoire rendue à l'arrêt de l'option | 2 555 → 428 Mo (≈ 0,4 Go restent dans le processus) | tout (le processus se termine) |
| panne native de CoreML | arrête aussi les repères | n'arrête que FRAN |

Les deux tiennent les repères ; le processus séparé est retenu pour la mémoire et l'isolement (`integ/etudes/bench_fil_ou_processus.py`, `memoire_liberation.py`).

## 3. Exécution : GPU ou CPU (mesuré dans TouchDesigner, p05, cycle animé)

| Pendant un calcul A′ + A″ | CoreML GPU (CPUAndGPU) | CoreML ALL | GPU, processus en arrière-plan | CoreML CPU seul, 1 session | **CoreML CPU seul, 3 sessions (défaut)** |
|---|---|---|---|---|---|
| durée A′ + A″ (hors compilation) | 4,5–4,8 s | 4,7 s | 9,4 s | 18,4 s | **12,7–13,3 s** |
| TouchDesigner (i/s ; trames > 33 ms ; max) | 45,4 ; 37 ; 91 ms | 47,5 ; 41 ; 91 ms | 53,6 ; 40 ; 80 ms | 59,9 ; 0 ; 33,1 ms | **59,8 ; 0 ; 32,8 ms** |
| repères (résultats/s) | 25,5 | 26,2 | non mesuré (journal saturé) | 29,9 | **30,0** |
| empreinte du worker FRAN (max) | 2,8–2,9 Go | 2,8 Go | 2,8 Go | 0,73 Go | **1,6–2,2 Go** |

- Sur le GPU, les chutes tombent exactement pendant les 3 appels FRAN (≈ 3,3 s) : CoreML et TouchDesigner partagent le GPU. Le Neural Engine (`CPUAndNeuralEngine`) n'est pas utilisé par CoreML pour ce modèle (5,4 s par appel, sortie identique au CPU). Les options « basse précision » et « FastPrediction » ne changent rien (cache compilé réutilisé).
- CoreML « CPU seul » n'occupe qu'≈ 1 cœur par appel (mesuré : 1,07 cœur) ; 3 sessions en parallèle font les 3 appels en 12 s au lieu de 17 s, sans toucher au GPU. **C'est le seul réglage qui tient les trois critères** (≤ 15 s, TouchDesigner ≥ 55 i/s, repères ≥ 25/s). Marge de temps faible (13 s pour 15 s) ; le GPU reste au menu (« Exécution »).
- Lancement de l'option : prêt en 7,0–8,3 s (3 sessions + contrôle synthétique) ; GPU 2,2 s (compilation la toute première fois ≈ 5 s).
- Annulation : entre deux appels sur le GPU (≈ 1,1 s) ; avec 3 sessions parallèles, seulement à la fin des appels (≤ 12 s, mesuré 11,5 s).

## 4. Stabilité géométrique

### Parité à l'image figée (sortie `ajout` contre A_k = F + Δ_k du worker, dans le visage, bouche exclue)
Méthode : `FranExt.VerifieParite()` (source TEST immobile ; le worker renvoie Δ_k ramené dans l'image, message FRV1) ; lecture GPU après 90 trames, gain du direct 0,9995–1.

| | s = 1 (A′) écart moyen / p99 / max | effet moyen | s = 2 (A″) écart moyen / p99 / max | effet moyen | hors du visage (max) |
|---|---|---|---|---|---|
| p03 | **0,130** / 0,95 / 5,8 | 0,956 | **0,237** / 1,72 / 9,7 | 1,82 | ≤ 0,03 niveau |
| p05 (GPU et CPU seul, identiques) | **0,032** / 0,25 / 1,8 | 0,64 | **0,055** / 0,45 / 3,3 | 1,19 | ≤ 0,06 niveau |

Cible ≤ 0,5 niveau : tenue. L'écart restant vient du stockage 512² (la préparation l'estimait à 0,03–0,10) et de repères qui bougent de 0,03–0,16 px sur une image fixe.

### Transport en mouvement (vérité = Δ figé déplacé par la similitude EXACTE du mouvement synthétique, même gain)
Méthode : `FranExt.VerifieTransport()` (240 trames, lectures GPU à chaque trame), écart moyen par trame dans le visage (ovale courant, bouche exclue).

| | ×1 : A′ écart p50 / p95 / max (effet) | ×1 : A″ | ×4 rapide : A′ (gain p50) | ×4 : A″ | écart des repères à la vérité p50 (×1 / ×4) |
|---|---|---|---|---|---|
| p03 | 0,34 / 0,42 / 0,50 (0,93) | 0,61 / 0,85 / 1,01 (1,77) | 0,26 (0,38 ; gain 0,41) | 0,49 (0,73) | 2,6 / 4,4 px |
| p05 | 0,23 / 0,33 / 0,37 (0,63) | 0,40 / 0,60 / 0,71 (1,16) | 0,19 (0,27 ; gain 0,42) | 0,35 (0,49) | 3,1 / 4,9 px |

- Conforme à la simulation de la préparation (A′ ×1 : 0,37 / 0,28). L'erreur vient des repères MediaPipe en suivi (2,6–4,9 px), pas du rendu (parité ci-dessus).
- En mouvement rapide (4–6 px/trame), le gain tombe à son plancher (0,4) : l'effet est réduit de 60 %, l'erreur absolue aussi.

### Effacement, refus, s = 0 (dans TouchDesigner)
- s = 0 avec l'option active et un Δ chargé : sortie = entrée **au bit près** (aiguillage, FRAN inactif).
- Changement de portrait : « Δ effacé : changement de source » ; visage hors du cadre (balayage) : « Δ effacé : visage perdu » après 1 s (mesure de J8 ; depuis la revue de code, le premier résultat « aucun visage » efface tout de suite : « suivi du visage interrompu », §10) ; retrait du consentement : Δ effacés, acquittement décoché, worker arrêté ; changement d'âge : effacé.
- Refus en direct : p04 → « refusé : portrait de test exclu du rajeunissement (âge incertain) » ; « Deux visages » → refusé ; âge 20 → « refusé : réservé aux adultes de 21 ans ou plus » ; âge 0 → « âge déclaré requis ».

## 5. Confidentialité, disque et réseau

- **Télémétrie d'onnxruntime (découverte, corrigée).** La roue officielle 1.32.0 pour macOS embarque la télémétrie 1DS de Microsoft, active par défaut (`onnxruntime/Privacy.md`) : une base `~/Library/Application Support/Microsoft/DeveloperTools/.onnxruntime/onnxruntime.db` reçoit des événements (« ProcessInfo » : modèle du Mac, version de macOS, Python, version d'ORT, processeur, mémoire, identifiant d'appareil haché ; aucune image, aucun chemin) envoyés en HTTPS à `mobile.events.data.microsoft.com`. Avec `ORT_DISABLE_TELEMETRY=1` (posé par TouchDesigner, par le worker avant tout import, par `fran_delta.py`, par les tests) : aucun fichier, aucune connexion (vérifié : `lsof` pendant le calcul = 127.0.0.1 seulement ; base inchangée). **Incident** : la première version de mon banc `test_fran_worker.py` importait onnxruntime sans la variable ; à 10:38 la base, qui contenait 8 événements en attente (venant des études précédentes et de mes essais), a été vidée : ils ont très probablement été envoyés à Microsoft (métadonnées de la machine seulement). Les études avec le venv du scratchpad (`gen/venv`) doivent aussi poser `ORT_DISABLE_TELEMETRY=1`.
- **Disque** : rien n'est écrit par le worker (dossier courant et TMPDIR vides ; aucun bytecode dans `worker/__pycache__` grâce à `sys.dont_write_bytecode`, ajouté en fin de jalon après avoir trouvé les `.pyc` de `fran_delta` et `memoire_mac` écrits par le worker lancé depuis TouchDesigner ; revérifié par `test_fran_worker.py` et `LancerFran()`), sauf le cache CoreML : `~/Library/Caches/MakePuzzle/coreml/fran-725bb979bda169e0-ort1.32.0` (278 Mo, 0700) et le cache e5rt de macOS `~/Library/Caches/org.python.python/com.apple.e5rt.e5bundlecache/…` (partagé par tous les programmes Python ; aucune nouvelle entrée avec le défaut CPU seul ; ≈ 1 Go à la première compilation GPU d'un nouveau dossier ; 2,3 Go pour « ALL »). Les entrées créées par mes seuls essais (≈ 2,3 Go + 2 × 1 Go) ont été supprimées. Pour tout effacer : supprimer ces deux dossiers.
- **TouchDesigner** : aucune donnée de visage dans un paramètre ou un DAT ; Δ, coordonnées de texture, image figée dans les attributs de `FranExt` ; opérateurs scriptés vides pendant l'enregistrement (test `fran.sauvegarde_sans_visage`) ; table du WebSocket `fran/canal` limitée à 1 ligne et vidée.
- **Fichier enregistré** (`safe_save`, `MakePuzzle.15.toe`, 143 Ko, identique à `MakePuzzle.toe`) relu par `toeexpand` sur une copie (supprimée ensuite) : aucune signature PNG, JPEG ou EXR ; 0 des 2 965 valeurs de repères ; Script CHOP de `fran` (`sommets`, `uv_fige`, `reglages`) à zéro ; Script SOP `topologie` sans géométrie ; Script TOP `delta1` / `delta2` sans données ; `Franactive` et `Franacquitte` absents (valeur 0), `Franetat` « désactivé » ; âge absent (0) ; caméra en expression évaluée à « off » ; seules chaînes hexadécimales : les SHA-256 publics des trois modèles (aucun jeton).

## 6. Qualité visuelle (captures TouchDesigner, source TEST immobile, 768 natif ; locales, non publiées)

Méthode : `integ/outils/qualite_td.py` (venv d'étude, hors produit) : identité SFace (alignement par les 5 points MediaPipe), CIELab flottant sur la peau (ovale moins yeux, sourcils, lèvres), textures fine (L − G1) et rides (G1 − G6) en rapport à A, dents de p03 (lèvres internes érodées de 2 px), pixels modifiés hors de l'ovale dilaté de 3 px. « FRAN seul » = sortie `ajout` arrondie en 8 bits ; « FRAN + R2 » = rendu du mode 2.

| | SFace cos(·, A) | ΔL* peau (|ΔL*|) | ΔC* | texture fine | rides G1–G6 | dents p03 (max) | hors du visage |
|---|---|---|---|---|---|---|---|
| p03 A′ FRAN | 0,996 | −0,09 (0,28) | −0,16 | 0,994 | 0,975 | 0 | 0 px |
| p03 A″ FRAN | 0,986 | −0,17 (0,54) | −0,33 | 0,985 | 0,943 | 0 | 0 px |
| p03 A′ FRAN + R2 | 0,992 | −0,17 (0,65) | −0,34 | 0,985 | 0,930 | 0 | 202 px ≤ 2 niveaux |
| p03 A″ FRAN + R2 | 0,978 | −0,27 (1,00) | −0,49 | 0,973 | 0,886 | 0 | 612 px ≤ 3 niveaux |
| p05 A′ FRAN | 0,998 | −0,05 (0,18) | −0,12 | 0,981 | 0,984 | — | 0 px |
| p05 A″ FRAN | 0,992 | −0,09 (0,38) | −0,25 | 0,955 | 0,955 | — | 0 px |
| p05 A′ FRAN + R2 | 0,991 | −0,36 (0,73) | −0,19 | 0,962 | 0,930 | — | 270 px ≤ 1 niveau |
| p05 A″ FRAN + R2 | 0,979 | **−0,51** (1,04) | −0,32 | 0,934 | 0,888 | — | 806 px ≤ 1 niveau |

- Identité ≥ 0,95 partout (minimum 0,978). Aucun éclaircissement (ΔL* toujours négatif). ΔC* ≥ −1. Dents de p03 intactes. Cheveux et fond intacts avec FRAN seul ; les pixels hors du visage avec R2 sont la queue connue du masque peau de R2 (J7).
- **p05 A″ FRAN + R2 : ΔL* moyen −0,51, juste au-delà de la limite |ΔL*| ≤ 0,5** de la spec (marquée « à vérifier »). C'est un assombrissement (R2 seul : −0,41 en J8 ; FRAN seul : −0,09). À trancher avec l'utilisateur.
- Zooms ×3 regardés (yeux, front, sillons, bouche et dents, menton, joue, lisière, oreille) : rides sous les yeux et plis du nez légèrement adoucis, grain de peau et grains de beauté gardés, aucun bord ni couture au bord du maillage, dents, yeux fermés de p05, boucles d'oreille, cheveux et fond inchangés. L'effet de FRAN reste **discret** (comme mesuré par la préparation : −2,5 % à −5 % d'énergie des rides). **Non validé visuellement** au sens du §8.3 (un seul observateur, sans aveugle).

## 7. Performance de TouchDesigner (option active, hors calcul)

- Cycle animé, source en mouvement, Δ posé 508 trames sur 599 : **60,0 i/s**, trames p50 15,5 ms, p95 19,9 ms, max 23,0 ms, aucune au-delà de 33 ms ; repères 30,0/s.
- GPU du rajeunissement : `rendu_delta` 0,29 ms p50 (0,49 p95), `ajout` 0,40 ms (0,70) ; la passe `retouche` de R2 passe de 1,4 à 3,5–3,8 ms p50 quand le Δ est posé (même en demi-flottant : ce n'est pas le format ; cause non élucidée).
- Fil principal : capture de l'image figée 6,7–10,3 ms et envoi 4,9–5,1 ms (une fois par « Calculer ») ; réception 3 ms par message de 1,5 Mo.
- Mémoire au pic (TouchDesigner + worker de repères + worker FRAN, `proc_pid_rusage`) : **5,0–5,5 Go** avec le défaut (somme des pics : TouchDesigner 3,24 + FRAN 1,62 dans TouchDesigner, 2,19 Go au pire dans `test_fran_worker.py` + repères 0,11) ; 6,2 Go avec le GPU. Budget 8 Go tenu.
- Étiquette (Lucida Grande, taille 18) : la ligne FRAN la plus large s'arrête à x = 702 sur 768 (transition : 640 ; la plus large de J8 : 720) ; le signe « − » (U+2212) est bien dessiné.

## 8. Tests

- `op('/app/tests').Lancer()` : **66/66** depuis la revue de code (59/59 après la vérification adverse, 58/58 au jalon ; détail des 7 tests de la revue au §10). Jalon, 8 nouveaux : `fran.structure`, `fran.fichiers_worker`, `fran.desactive_par_defaut`, `fran.refus`, `fran.poids_et_s0_exact`, `fran.effacement_retrait`, `fran.sauvegarde_sans_visage`, `fran.etiquette`). Les tests J8 `consentement.age_declare` et le nouveau test de sauvegarde rétablissent l'option et l'acquittement (le retrait du consentement coupe FRAN).
- `op('/app/tests').LancerFran()` (asynchrone, ≈ 1 min, vrai worker, p05) : **4/4** (`refus` en direct, `parite` s = 1 et 2, `s0_exact`, `effacement_retrait`). Résultat dans `ResumeFran`.
- Worker : `test_fran_delta.py` 28/28 (+ exécution réelle), `test_fran_direct.py` 6/6, `test_fran_connexion.py` 9/9 (revue de code), `test_fran_worker.py` (GPU et CPU × 3 ; refait en CPU × 3 après la revue) : refus, 127.0.0.1 seulement, aucune autre connexion, aucun fichier, télémétrie inchangée, arrêts ; `test_worker.py` inchangé.

## 9. Limites et décisions

- **Jamais essayé sur un vrai visage** ni avec de vrais mouvements de tête en 3D : la source TEST n'anime que des similitudes 2D. Les seuils de pose du gain (12° → 25°) ne sont pas mesurés. Un visage figé en riant puis redevenu neutre peut montrer des lignes claires (risque signalé par la préparation, non mesuré) : figer un visage au repos.
- **Lunettes non testées** (aucun portrait autorisé pour FRAN n'en porte) ; le masque des accessoires (classe 5 ≥ 0,5) n'a été vu que sur des boucles d'oreille.
- **Le maillage a des trous** à la bouche et aux yeux : une bouche qui s'ouvre après l'image figée ne reçoit pas de Δ (voulu), et le masque de bouche courant protège les dents.
- Défaut CPU : 13 s, proche des 15 s ; sur le GPU, saccades pendant ≈ 3,3 s.
- p05 A″ FRAN + R2 : ΔL* −0,51.
- Brevet, provenance : voir `avertissement_fran` et le texte de l'agent licences ; option désactivée par défaut, usage privé et local.

## 10. Revue de code (28/11/2026, après la vérification adverse)

Revue indépendante en lecture seule (1 constat important, 10 mineurs), puis traitement : chaque constat a été revérifié sur le code **actuel** avant d'être corrigé. **La caméra n'a jamais été activée** ; source TEST seulement ; aucune image produite par ce traitement.

| # | Constat | Classement | Ce qui a été fait (et le test qui le couvre) |
|---|---|---|---|
| 1 | **Important.** Le Δ FRAN d'une personne pouvait être posé sur une autre (B entre moins de 1 s après la sortie de A, ou saut du suivi de A à B sans « aucun visage ») | **corrigé** | Réel (relu dans le code : `rep.Present` redevenu vrai remettait `_t_absent` à zéro ; un « saut » ne relançait pas la confirmation longue). `garde_reperes` : drapeau `Rupture` (premier résultat ou coupure de plus de 15 trames, plusieurs visages, saut, déformation, quelle que soit la raison affichée) et confirmation d'un **nouveau** visage (15 résultats) après toute rupture. `ReperesExt.Piste` : compteur de ruptures (résultat « aucun visage », rupture, purge), `PisteAffichee` pour l'image affichée. `FranExt` : piste retenue à la capture, **Δ effacé dès que la piste change** (« suivi du visage interrompu »), la tolérance de `Perte` (1 s) ne vaut plus que pour des repères périmés sans rupture ; capture refusée si un résultat plus récent a rompu le suivi. Tests `garde.regles` (étendu : saut, coupure, plusieurs visages), `garde.piste_rupture`, `fran.rupture_suivi`. |
| 2 | « Une seule connexion authentifiée » non imposée par le worker FRAN ; connexions non authentifiées sans limite ni délai ; pas de contrôle d'Origin ; jeton comparé par `!=` | **corrigé** | Une nouvelle connexion authentifiée remplace l'ancienne (fermée en 4002, son calcul annulé) ; authentification exigée en 5 s ; 4 connexions non authentifiées au plus (1013 au-delà) ; `origins=[None]` : en-tête Origin refusé (HTTP 403) — **mesuré** : le WebSocket DAT de TouchDesigner n'envoie pas d'Origin (en-têtes : `connection`, `host`, `sec-websocket-key`, `sec-websocket-version`, `upgrade`) ; comparaisons `hmac.compare_digest`. `test_fran_connexion.py` (9/9, sans modèle) et `test_fran_worker.py` en CPU × 3. |
| 3 | Âge sans borne haute dans FRQ1 | **corrigé** | Réel : `direction` = âge / 100 bornée à 1, donc au-delà de 100 ans l'effet n'est plus −5 / −10 ans. Refus au-delà de 100 ans dans `fran_delta.cibles_ages`, `fran_worker.lire_demande` (code `age` ; une `AgeRefuse` n'y est plus jamais perdue) et `fran_direct` (règle et cibles). Tests `fran.refus` (âge 101), `test_fran_delta`, `test_fran_direct`, `test_fran_connexion`, `test_fran_worker` (refus `age_101` par le vrai worker). |
| 4 | Worker vivant mais déconnecté ou figé : aucune reprise ni délai | **corrigé** | Connexion perdue alors que le worker vit : reconnexion (une seule boucle, 40 essais, puis arrêt et erreur) et Δ partiels oubliés ; poignée de main sans réponse en 20 s, chargement de plus de 240 s : arrêt et erreur ; calcul sans réponse en 120 s : arrêt puis relance par le chien de garde ; un « cancelled » n'efface que la demande en cours (course signalée par la vérification). Test `fran.surveillance_worker` (worker, reconnexion et arrêt simulés). Le réglage de reconnexion propre du WebSocket DAT n'a pas été lu : la reprise ne s'appuie plus dessus. |
| 5 | Les tests de fumée retiraient le consentement d'une vraie séance | **corrigé** | `Lancer()` refuse (Résumé « refusé : … ») si la source n'est pas TEST, si la caméra est active, si la séance a un consentement ou si une case (Accepte, Majeur, « Activer la caméra ») est cochée. Règle pure `TestsExt.RegleLancer`, test `tests.refus_seance`. |
| 6 | `PROTOCOLE.md` : en-tête FRD1 écrit `'<4sIIIIII'` | **corrigé** | `'<4sIIIII'` (24 octets), comme le code (`test_fran_direct` compare déjà les formats du code). |
| 7 | Seuil de 18 ans du mode 2 fixé sans la décision de l'utilisateur (§10.A q4) | **reporté (décision de l'utilisateur)** | Code inchangé (`AGE_MIN_MODE2 = 18`, une seule constante) ; la question est écrite dans `ConsentExt` et dans les décisions en attente (PROGRESS.md). |
| 8 | Le jeton était envoyé à qui écoute sur le port choisi | **corrigé** | Poignée de main sans jeton sur la connexion : défi de TouchDesigner, défi du worker + preuve `HMAC-SHA-256(jeton, "worker|…")`, puis preuve de TouchDesigner ; avant la preuve du worker, TouchDesigner ne croit aucun message (un « ready » d'un autre programme ne rend pas prêt) et une preuve fausse arrête tout (« worker FRAN non authentifié »). Le port reste choisi par TouchDesigner : un programme qui le prendrait ne reçoit ni jeton ni image. Tests `fran.poignee_de_main`, `test_fran_connexion`, `test_fran_direct` (même formule des deux côtés). |
| 9 | Priorité « utilitaire » sans effet avec 3 sessions | **corrigé (effet non mesuré)** | Priorité appliquée au fil « fran » dès sa création (avant les sessions) et à chacun des fils « fran-appel » (`initialiser_fil`). Test : les 3 fils « fran-appel » sont initialisés (`test_fran_connexion`). Gain sur la fluidité non mesuré (option non utilisée par défaut). |
| 10 | La garde p04 portait sur la clé du menu, pas sur l'image | **corrigé** | Source TEST : FRAN n'est permis que si le fichier que lit le portrait est exactement le PNG public de p03 ou de p05 (SHA-256, `fran_direct.PORTRAITS_TEST_SHA256`, mêmes valeurs que `landmarks.json`) et que son TOP n'est pas verrouillé ; p04 n'est jamais lu. Tests `fran.portrait_empreinte` (portrait repointé : refusé), `fran.refus`, `test_fran_direct`. |
| 11 | Textes en retard sur le défaut CPU × 3 | **corrigé** | État « chargement du modèle… (≈ 8 s) » selon l'exécution choisie (GPU : « ≈ 2 s ; ≈ 5 s la première fois »), en-têtes de `FranExt` et `fran_worker` (mémoire, durée, annulation avec 3 sessions, droits du cache). Test `fran.message_et_chargement`. |

En plus (relevé par la vérification adverse) : un refus ou une erreur reste affiché 5 s (il ne restait que 0,25 s) ; test `fran.message_et_chargement`.

Mesures :
- `op('/app/tests').Lancer()` : **66/66** (1 523 ms) ; `td_get_errors('/app')` : 0 erreur, 0 avertissement.
- `test_fran_connexion.py` 9/9 (1,3 s), `test_fran_direct.py` 6/6, `test_fran_delta.py` 28/28 (1 sauté : exécution réelle).
- `test_fran_worker.py --rapide --fournisseur coreml:CPUOnly --paralleles 3` (vrai worker, p03 et p05) : mauvaise preuve refusée et connexion fermée ; prêt en 8,1 s ; refus `age_20`, `age_nan`, `age_101`, `k3`, `k_aucun`, `longueur`, `pose_30` ; A′ + A″ en 13,9 s sur p03 et sur p05 (ΔL* −0,05 à −0,18) ; « occupé » ; annulation ; une écoute 127.0.0.1 et une seule connexion ; aucun fichier écrit, cache CoreML et télémétrie inchangés, aucun bytecode ; empreinte maximale du worker 2,28 Go.
- Garde rejouée sur les simulations exactes de J8 (x1, x4, balayage, x22) avec l'ancien et le nouveau module : **mêmes résultats acceptés** (2 655 / 2 655 / 457 / 0) et 0 résultat faux accepté ; la confirmation longue après une rupture ne retire donc rien au mode 2 sur ces séquences.

Non vérifié : le parcours complet TouchDesigner ↔ vrai worker (`LancerFran()`) après ces changements — la timeline de l'instance ouverte était en pause (temps de TouchDesigner arrêté à 950 s depuis la mise en veille du Mac), si bien que les appels différés (`run(delayFrames)`) qui lancent les connexions ne partaient pas ; la poignée de main du côté TouchDesigner n'est donc vérifiée que par le test `fran.poignee_de_main` (canal simulé) et, du côté du worker, par `test_fran_worker.py`. Même risque de port volé non traité pour le worker de repères (J7), qui envoie les images de la caméra : à porter.

> État final de la revue de code : 66/66 mesuré AVANT une dernière petite correction (`FranExt.Deconnecte` ne remet plus le délai de chargement à zéro si le worker n'était pas prêt, vérification ajoutée à `fran.surveillance_worker`) ; cette version n'a pas été relancée dans TouchDesigner (fenêtre figée en arrière-plan, timeline en pause). **Projet NON enregistré** depuis `MakePuzzle.17.toe` : enregistrer avec la timeline en pause risquerait d'écrire la pause dans le fichier. Le code est sur le disque (DAT « Sync to File », relus à l'ouverture).
