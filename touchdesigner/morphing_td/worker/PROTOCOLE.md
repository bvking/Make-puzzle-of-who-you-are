# Worker de repères en direct : protocole

Processus Python séparé, lancé par TouchDesigner (`/app/worker_ia`, extension `WorkerExt`). Spec §5.6 et annexe C.

## Installation

```
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12 -m venv worker/.venv
worker/.venv/bin/python -I -m pip install --require-hashes -r worker/requirements.txt
worker/.venv/bin/python -I worker/telecharger_modeles.py            # modèle officiel + SHA-256
worker/.venv/bin/python -I worker/test_worker.py                    # test hors de TouchDesigner
```

- `requirements.in` : dépendances directes (mediapipe 1.2.3, numpy 2.5.5, opencv-python-headless 5.1.0.95, websockets ; J8 : onnxruntime 1.32.0 pour le worker FRAN) ; `requirements.txt` : les 23 paquets résolus (21 + onnxruntime et protobuf, J8), figés, avec empreintes SHA-256 (PyPI uniquement). mediapipe 1.2.3 tire aussi `opencv-contrib-python` 5.1.0.95 (même version que `opencv-python-headless`).
- `modeles.json` : URL officielle et SHA-256 de `face_landmarker.task` (float16/1), du segmenteur `selfie_multiclass_256x256` et, entrée OPTIONNELLE (J8), de `fran.onnx`. Le modèle va dans `models/` (hors de Git). `telecharger_modeles.py --verifier-source` retélécharge en mémoire et compare l'empreinte.
- `.venv/` est ignoré par Git (`worker/.gitignore`).

## Lancement (par TouchDesigner)

```
<venv>/bin/python -I worker.py --port <port libre> --modele <models/face_landmarker.task> --sha256 <empreinte> --parent-pid <pid de TouchDesigner> --visages 2
```

- `--visages` (J8, défaut 2, borné à 1–4) : nombre maximal de visages cherchés par MediaPipe (`num_faces`). La spec §4.4 demande de chercher 2 visages pour repérer et refuser plusieurs visages ; TouchDesigner suspend alors la retouche. Paramètre « Visages cherchés » de `/app/worker_ia` (le worker en cours redémarre quand il change).

- Jeton : variable d'environnement `MP_JETON` (32 caractères hexadécimaux tirés à chaque lancement), jamais dans un paramètre ni un DAT.
- `subprocess.Popen` sans tube (stdin/stdout/stderr = `DEVNULL`), `close_fds=False` sur macOS (posix_spawn, 2 ms mesurés au lieu d'un fork de TouchDesigner), sans `cwd=`. Le worker ferme d'abord tous les descripteurs hérités au-dessus de 2.
- Le worker vérifie l'empreinte du modèle au démarrage (code de sortie 3 sinon), écoute **127.0.0.1 seulement** et n'écrit rien sur le disque.
- Arrêt : message `shutdown`, SIGTERM/SIGINT, ou disparition du processus parent (`getppid()` surveillé toutes les 0,5 s).

## Messages

WebSocket local. Texte = JSON ; images et résultats = binaire, petit-boutiste.

| Sens | Message | Contenu |
|---|---|---|
| TD → worker | `{"type":"hello","token":…,"gen":g}` | authentifie la connexion ; recrée le détecteur (mode VIDEO) |
| worker → TD | `{"type":"ready","gen","version","modele_sha256","ms_chargement","blendshapes":[52 noms],"pid","visages_max"}` | prêt (`visages_max` : valeur de `--visages`, J8) |
| worker → TD | `{"type":"error","code":"jeton","message_fr":"Jeton refusé."}` puis fermeture (4001) | mauvais jeton ; toute image avant `hello` ferme aussi la connexion |
| TD → worker | binaire `MPF1` | image à analyser (voir ci-dessous) |
| worker → TD | binaire `MPR1` | résultat (voir ci-dessous) |
| TD → worker | `{"type":"ping","id"}` → `{"type":"pong","id","sante":{…}}` | santé : compteurs (reçues, traitées, abandonnées, sans visage, erreurs, connexions, refus), durées p50/p95, pid, durée de vie ; **aucune donnée de visage** |
| TD → worker | `{"type":"reset","id"}` → `{"type":"reset_ok"}` | repart d'une détection neuve (changement de source) |
| TD → worker | `{"type":"shutdown"}` → `{"type":"bye"}` | arrêt propre |
| worker → TD | `{"type":"error","id","code":"analyse","message_fr"}` | analyse impossible (type d'exception seulement) |

### Image `MPF1` (TD → worker)

`struct '<4sIId'` (20 octets) : `b'MPF1'`, numéro d'image (= `absTime.frame` de TouchDesigner), génération, horodatage en ms ; puis les octets JPEG (image carrée réduite, 384 px par défaut).

### Résultat `MPR1` (worker → TD)

`struct '<4sIIIfdd'` (36 octets) : `b'MPR1'`, numéro d'image (écho), génération, nombre de visages trouvés (0 à `--visages`), durée de calcul (ms, décodage + inférence), horodatage écho (ms), attente avant calcul (ms). Si au moins un visage : 1 502 `float32` du **visage principal** = 478 × (x, y, z) normalisés (x, y dans [0, 1] de l'image, y vers le bas, z relatif × largeur), puis 52 scores de blendshapes (ordre du message `ready`), puis la matrice de transformation 4 × 4 (16 valeurs, ordre ligne par ligne de MediaPipe). Visage principal (J8) : le plus grand (largeur 234–454), donc en général le plus proche de la caméra ; les données des autres visages ne sont jamais envoyées.

## Règles

- Mode VIDEO de MediaPipe : horodatages strictement croissants (`max(dernier + 1, t_ms)`), jusqu'à `--visages` visages (2 par défaut depuis J8), seuils de confiance 0,5. Avec `num_faces = 2` et un seul visage, MediaPipe relance son détecteur à chaque image (il cherche le second visage) : coût mesuré en J8 dans `docs/qa/J8-corrections.md`.
- Plusieurs visages (n ≥ 2) : TouchDesigner suspend la retouche (image exacte, étiquette « plusieurs visages · retouche suspendue · image réelle ») ; la garde des repères (`scripts/lib/garde_reperes.py`) traite aussi le visage au bord du cadre, trop petit, trop incliné et les sauts.
- « La plus récente gagne » : une image qui arrive pendant un calcul remplace celle qui attendait (comptée « abandonnée ») ; TouchDesigner n'envoie pas plus de 2 images en vol, ni plus de `Cadence` images par seconde.
- Rien n'est écrit sur le disque (vérifié par `test_worker.py` : dossier courant et `TMPDIR` vides) ; le journal (stderr, jeté par TouchDesigner) ne contient que des codes et des durées.
- Côté TouchDesigner, les résultats binaires ne sont jamais rangés : la table du WebSocket DAT est limitée à une ligne (qui ne garde que l'en-tête coupé au premier octet nul, « MPR1… ») et elle est vidée avant chaque sauvegarde.

---

# Worker FRAN (rajeunissement avancé, option du mode 2) : protocole

Processus Python séparé `worker/fran_worker.py` (jalon J8), lancé **à la demande** par TouchDesigner (`/app/mode2_embellir/fran`, extension `FranExt`) quand l'option « Rajeunissement avancé (ordinateur) » est cochée **et** l'avertissement acquitté ; arrêté quand l'une des deux cases est décochée, au retrait du consentement, à la fermeture du projet, ou si TouchDesigner disparaît. Spec §4.13 point 3, §5.6, §6.1–6.2, annexes C, E.1, E.3. Résultats et mesures : `docs/qa/J8-fran.md`.

## Installation

- `requirements.in` ajoute `onnxruntime==1.32.0` (MIT ; roue cp312 macOS 14 arm64, CoreML EP inclus) ; `requirements.txt` le fige avec sa dépendance `protobuf==7.36.2` (BSD-3), empreintes SHA-256 relues sur l'API JSON de PyPI. `.venv/bin/python -I -m pip install --require-hashes -r requirements.txt`.
- Modèle **optionnel** : `telecharger_modeles.py` ne télécharge `fran.onnx` que sur demande explicite (`--avec fran`), après lecture de l'avertissement ; sinon il le saute (et vérifie seulement l'empreinte s'il est déjà là). `models/fran.onnx` : 130 785 959 octets, SHA-256 `725bb979…570933b` (vérifié au démarrage du worker, code de sortie 3 sinon). Jamais dans Git (`models/.gitignore`).
- Le segmenteur `models/selfie_multiclass_256x256.tflite` (classe 5 : accessoires masqués) est aussi vérifié par SHA-256.
- Tests (hors TouchDesigner, p03 et p05 seulement) : `test_fran_delta.py` (28 tests ; `FRAN_TESTS_LENTS=1` pour l'exécution réelle), `test_fran_direct.py` (cohérence TouchDesigner / worker, 4 tests), `test_fran_worker.py [--fournisseur coreml:CPUOnly --paralleles 3]` (bout en bout).

## Lancement (par TouchDesigner)

```
<venv>/bin/python -I worker/fran_worker.py --port <port libre> --modele models/fran.onnx --sha256 <empreinte>
    --segmenteur models/selfie_multiclass_256x256.tflite --sha256-segmenteur <empreinte> --parent-pid <pid TD>
    --fournisseur coreml:CPUOnly --paralleles 3 --stockage 512 --priorite normale
```

- Environnement : `FRAN_JETON` (32 caractères hexadécimaux, tiré à chaque lancement) et **`ORT_DISABLE_TELEMETRY=1`**. Le worker pose aussi cette variable lui-même avant tout import : la roue officielle d'onnxruntime 1.32.0 pour macOS embarque la télémétrie 1DS de Microsoft, **active par défaut** (événements écrits dans `~/Library/Application Support/Microsoft/DeveloperTools/.onnxruntime` et envoyés en HTTPS à `mobile.events.data.microsoft.com` ; mesuré le 28/11/2026). Avec la variable : aucun fichier, aucune connexion (vérifié par `test_fran_worker.py`, `lsof`).
- `Popen` sans tube, `close_fds=False` (posix_spawn), sans `cwd=` ; le worker ferme d'abord les descripteurs hérités au-dessus de 2.
- `--fournisseur` : `auto` (CoreML CPUAndGPU, puis ALL, puis CPUOnly, puis CPU), `coreml:CPUAndGPU`, `coreml:ALL`, `coreml:CPUOnly`, `cpu`. **Défaut de TouchDesigner : `coreml:CPUOnly` avec `--paralleles 3`** (3 sessions, les 3 appels FRAN d'une image figée en même temps) : A′ + A″ ≈ 13 s, TouchDesigner à 60 i/s et repères à 30/s pendant le calcul. Le GPU (CPUAndGPU) calcule en ≈ 4,7 s mais fait tomber TouchDesigner à ≈ 46 i/s pendant les 3 appels (GPU partagé, mesuré).
- `--priorite` : `normale` (défaut), `utilitaire` (QoS de chaque fil de calcul : le fil « fran » dès sa création, avant les sessions, et chacun des 3 fils « fran-appel » des appels parallèles, revue J8 ; effet sur la fluidité non mesuré), `arriere-plan` (processus en « Darwin background » : mesuré, ne règle pas le partage du GPU et ralentit le calcul à 9,4 s).
- Session(s) ONNX Runtime créée(s) au lancement : `add_free_dimension_override_by_name('batch', 1)`, options CoreML `MLProgram`, `RequireStaticInputShapes=1`, `ModelCacheDirectory` ; contrôle synthétique sans visage (FRAN(45 → 40) comparé à une référence CPU, tolérance 0,02 niveau) ; repli CPU si un appel CoreML échoue.
- Écoute **127.0.0.1 seulement**. **Poignée de main sans jeton sur la connexion** (revue J8, détail ci-dessous) ; **une seule connexion authentifiée** à la fois : une nouvelle connexion authentifiée remplace l'ancienne, fermée tout de suite (code 4002) avec annulation de son calcul ; authentification exigée en **5 s** (sinon fermeture 4001) ; **4 connexions non authentifiées** au plus (au-delà : fermeture 1013) ; **en-tête `Origin` refusé** (HTTP 403 : seules les connexions sans `Origin` sont acceptées ; le WebSocket DAT de TouchDesigner n'en envoie pas, mesuré le 28/11/2026 : `connection`, `host`, `sec-websocket-key`, `sec-websocket-version`, `upgrade` seulement ; un navigateur en envoie toujours un) ; preuves comparées à temps constant (`hmac.compare_digest`). Arrêt : `shutdown`, SIGTERM/SIGINT, parent disparu (`getppid()` toutes les 0,5 s) ; sortie immédiate (`os._exit`) même pendant une création de session.

## Messages

Texte = JSON (jamais d'âge, d'image ni de repère : états, codes, durées) ; données = binaire petit-boutiste.

| Sens | Message | Contenu |
|---|---|---|
| TD → worker | `{"type":"hello","gen","defi"}` | ouvre la poignée de main (défi de TouchDesigner, 32 caractères hexadécimaux ; **aucun jeton**) |
| worker → TD | `{"type":"defi","gen","defi","preuve"}` | défi du worker et preuve qu'il connaît le jeton : `HMAC-SHA-256(jeton, "worker|<défi TD>|<défi worker>")` ; TouchDesigner la vérifie, sinon il arrête tout (« worker FRAN non authentifié », rien n'est envoyé) |
| TD → worker | `{"type":"auth","gen","preuve"}` | preuve de TouchDesigner : `HMAC-SHA-256(jeton, "td|<défi worker>|<défi TD>")` ; fausse : `error {code: "jeton"}` puis fermeture ; juste : réponse `hello_ok {gen, version, etat, pid}` puis, session prête, `ready {fournisseur, fournisseurs_onnx, ms_session, ms_creation, compilation, essais_refuses, paralleles, version_ort, modele_sha256, pid}` (ou `error {code: "session"}`) |
| TD → worker | binaire `FRQ1` | demande (ci-dessous) |
| worker → TD | `{"type":"progress","id","gen","fraction","etape"}` | étapes `segmentation`, `FRAN 1/3`…`3/3`, `masques`, `envoi` (sans âge) |
| worker → TD | binaire `FRD1` (k = 1 puis 2) | Δ_k masqué et corrigé |
| worker → TD | binaire `FRM1` | affine, coordonnées de texture, bilans de teint |
| worker → TD | binaire `FRV1` (k = 1, 2 ; drapeau de contrôle seulement) | Δ_k ramené dans l'image figée (parité, source TEST) |
| worker → TD | `{"type":"result","id","gen","ks","ms":{…},"fournisseur","stockage","part_hors_image","empreinte_max_mo"}` | fin du calcul ; tout est oublié côté worker |
| worker → TD | `{"type":"error","id","gen","code","message_fr"}` | `age` (< 21, > 100 ou non fini), `k` (k ∉ {1, 2}), `cible` (< 20 ans ou plus de −10 ans), `pose` (lacet > 20° ou tangage > 15°), `taille`, `format`, `occupe` (un calcul en cours), `session`, `calcul` (type d'exception seulement), `jeton` |
| TD → worker | `{"type":"cancel","id"}` → `cancelled {id, gen}` | annulation entre deux appels FRAN (≈ 1,1 s sur le GPU) ; avec `--paralleles 3`, seulement à la fin des 3 appels (≤ 12 s). TouchDesigner n'applique un `cancelled` qu'à la demande en cours (même id) et oublie alors les Δ partiels |
| TD → worker | `{"type":"purge"}` → `purge_ok` | annule et oublie |
| TD → worker | `{"type":"ping","id"}` → `pong {sante}` | compteurs (demandes, calculs, annulés, refus, erreurs), état, durées, empreinte mémoire (Mo, `proc_pid_rusage`) ; **aucune donnée de visage** |
| TD → worker | `{"type":"shutdown"}` → `bye` | arrêt |

### Demande `FRQ1` (TD → worker)

`struct '<4sIIfIIII'` (32 octets) : `b'FRQ1'`, id, génération, âge déclaré (float32), masque des k (bit 0 : k = 1, bit 1 : k = 2), côté (768), nombre de repères (478), drapeaux (bit 0 : contrôle FRV1). Puis : l'image figée **sans perte**, RGB 8 bits, ligne 0 = haut (768 × 768 × 3 octets ; c'est l'image EXACTE affichée, lue dans la Cache TOP calée) ; ses 478 repères float32 (x, y en px de l'image 768, centre du pixel i en i + 0,5, y vers le bas, z × 768 ; repères AFFICHÉS de cette image, même suivi VIDEO que le direct) ; la matrice 4 × 4 de MediaPipe (16 float32, ligne par ligne). Longueur exacte exigée (1 775 304 octets) ; au plus 3 Mo par message reçu.

### Réponses binaires

- `FRD1` : `struct '<4sIIIII'` (24 octets) : `b'FRD1'`, id, génération, k, taille (512), canaux (3) ; puis taille × taille × 3 `float16` (Δ_k, unité = niveau sRGB / 255, signé, ligne 0 = haut du recadrage FRAN 1024 → 512 par moyenne de zone). 1,5 Mo.
- `FRM1` : `struct '<4sIIII'` (20 octets) : `b'FRM1'`, id, génération, n (478), nombre de k ; puis l'affine M (6 float64, px image figée → px recadrage 1024), les coordonnées de texture des 478 repères figés (n × 2 float32, u = x/1024, v = y/1024, origine en HAUT : TouchDesigner fait v ← 1 − v), puis par k : (k, ΔL* moyen, |ΔL*| moyen, ΔC* moyen) en float32 sur la peau.
- `FRV1` : même en-tête que `FRD1` ; 768 × 768 × 3 `float16` (3,5 Mo).

## Règles

- **Refus par le worker lui-même** (défense en profondeur ; TouchDesigner refuse avant) : âge < 21, > 100 (FRAN code l'âge par âge / 100 borné à 1 : au-delà, l'effet annoncé −5 / −10 ans serait faux) ou non fini, k ∉ {1, 2}, cible < 20 ans ou plus de −10 ans, pose trop tournée, longueur ou tailles inattendues, repères non finis.
- **Rien n'est écrit sur le disque**, sauf le **cache CoreML** (modèle compilé, aucune donnée personnelle) : `~/Library/Caches/MakePuzzle/coreml/fran-725bb979bda169e0-ort1.32.0` (≈ 278 Mo ; chaque niveau créé par le worker en 0700, le contenu écrit par CoreML garde ses propres droits sous ces parents 0700 ; hors du projet et de Git), et, géré par macOS, le cache e5rt de CoreML partagé par tous les programmes Python : `~/Library/Caches/org.python.python/com.apple.e5rt.e5bundlecache/<build>/…` (mesuré le 28/11/2026 : aucune nouvelle entrée avec le défaut CoreML CPUOnly ; ≈ 1 Go à la première compilation GPU d'un nouveau dossier de cache ; 2,3 Go pour « ALL »). Pour tout effacer : supprimer ces deux dossiers (ils se recréent à la prochaine activation, compilation ≈ 5 s). Aucun bytecode non plus (`sys.dont_write_bytecode` avant l'import de `fran_delta` et `memoire_mac` : sans cela, le premier lancement écrivait `worker/__pycache__`). Vérifié par `test_fran_worker.py` : dossier courant, `TMPDIR` et `worker/__pycache__` inchangés.
- **Oubli** : l'image, les repères, l'âge, le recadrage et les Δ ne vivent que pendant une demande (FRAN(a → a) mis en cache le temps de la demande seulement) ; `gc.collect()` après chaque réponse.
- **Journal** (stderr, jeté par TouchDesigner) : codes et durées seulement.
- Côté TouchDesigner : la table du WebSocket DAT `fran/canal` est limitée à une ligne et vidée avant chaque sauvegarde ; les Δ et coordonnées de texture ne vivent que dans les attributs de `FranExt` et dans des opérateurs scriptés vides pendant l'enregistrement.
- **Côté TouchDesigner, délais et reprise** (`FranExt`, revue J8) : avant la preuve du worker, aucun message n'est cru (un « ready » d'un autre programme ne rend pas prêt) ; connexion perdue alors que le worker vit : reconnexion (40 essais espacés de 20 trames, puis arrêt et erreur) ; poignée de main sans réponse en 20 s ou chargement de plus de 240 s : arrêt et erreur affichée ; calcul sans réponse en 120 s : arrêt puis relance par le chien de garde (Δ effacé) ; connexion perdue pendant un calcul : Δ partiels oubliés.
