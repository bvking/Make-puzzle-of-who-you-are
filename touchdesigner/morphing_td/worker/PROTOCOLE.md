# Worker de repères en direct : protocole

Processus Python séparé, lancé par TouchDesigner (`/app/worker_ia`, extension `WorkerExt`). Spec §5.6 et annexe C.

## Installation

```
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12 -m venv worker/.venv
worker/.venv/bin/python -I -m pip install --require-hashes -r worker/requirements.txt
worker/.venv/bin/python -I worker/telecharger_modeles.py            # modèle officiel + SHA-256
worker/.venv/bin/python -I worker/test_worker.py                    # test hors de TouchDesigner
```

- `requirements.in` : dépendances directes (mediapipe 1.2.3, numpy 2.5.5, opencv-python-headless 5.1.0.95, websockets) ; `requirements.txt` : les 21 paquets résolus, figés, avec empreintes SHA-256 (PyPI uniquement). mediapipe 1.2.3 tire aussi `opencv-contrib-python` 5.1.0.95 (même version que `opencv-python-headless`).
- `modeles.json` : URL officielle et SHA-256 de `face_landmarker.task` (float16/1). Le modèle va dans `models/` (hors de Git). `telecharger_modeles.py --verifier-source` retélécharge en mémoire et compare l'empreinte.
- `.venv/` est ignoré par Git (`worker/.gitignore`).

## Lancement (par TouchDesigner)

```
<venv>/bin/python -I worker.py --port <port libre> --modele <models/face_landmarker.task> --sha256 <empreinte> --parent-pid <pid de TouchDesigner>
```

- Jeton : variable d'environnement `MP_JETON` (32 caractères hexadécimaux tirés à chaque lancement), jamais dans un paramètre ni un DAT.
- `subprocess.Popen` sans tube (stdin/stdout/stderr = `DEVNULL`), `close_fds=False` sur macOS (posix_spawn, 2 ms mesurés au lieu d'un fork de TouchDesigner), sans `cwd=`. Le worker ferme d'abord tous les descripteurs hérités au-dessus de 2.
- Le worker vérifie l'empreinte du modèle au démarrage (code de sortie 3 sinon), écoute **127.0.0.1 seulement** et n'écrit rien sur le disque.
- Arrêt : message `shutdown`, SIGTERM/SIGINT, ou disparition du processus parent (`getppid()` surveillé toutes les 0,5 s).

## Messages

WebSocket local. Texte = JSON ; images et résultats = binaire, petit-boutiste.

| Sens | Message | Contenu |
|---|---|---|
| TD → worker | `{"type":"hello","token":…,"gen":g}` | authentifie la connexion ; recrée le détecteur (mode VIDEO) |
| worker → TD | `{"type":"ready","gen","version","modele_sha256","ms_chargement","blendshapes":[52 noms],"pid"}` | prêt |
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

`struct '<4sIIIfdd'` (36 octets) : `b'MPR1'`, numéro d'image (écho), génération, nombre de visages (0 ou 1), durée de calcul (ms, décodage + inférence), horodatage écho (ms), attente avant calcul (ms). Si un visage : 1 502 `float32` = 478 × (x, y, z) normalisés (x, y dans [0, 1] de l'image, y vers le bas, z relatif × largeur), puis 52 scores de blendshapes (ordre du message `ready`), puis la matrice de transformation 4 × 4 (16 valeurs, ordre ligne par ligne de MediaPipe).

## Règles

- Mode VIDEO de MediaPipe : horodatages strictement croissants (`max(dernier + 1, t_ms)`), un seul visage, seuils de confiance 0,5.
- « La plus récente gagne » : une image qui arrive pendant un calcul remplace celle qui attendait (comptée « abandonnée ») ; TouchDesigner n'envoie pas plus de 2 images en vol, ni plus de `Cadence` images par seconde.
- Rien n'est écrit sur le disque (vérifié par `test_worker.py` : dossier courant et `TMPDIR` vides) ; le journal (stderr, jeté par TouchDesigner) ne contient que des codes et des durées.
- Côté TouchDesigner, les résultats binaires ne sont jamais rangés : la table du WebSocket DAT est limitée à une ligne (qui ne garde que l'en-tête coupé au premier octet nul, « MPR1… ») et elle est vidée avant chaque sauvegarde.
