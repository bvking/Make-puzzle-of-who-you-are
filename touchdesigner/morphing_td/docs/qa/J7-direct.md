# J7 — Direct : remplacement du visage A (caméra) par A′ puis A″ — partie 1 (repères en direct) et partie 2 (A′, A″, A‴)

Demande de l'utilisateur (28/11/2026) : « un remplacement du visage A (celui qui est devant la caméra de l'ordinateur, l'acteur) par A′ puis A″ » (A‴ en option). La partie 1 livre la chaîne qui fournit, en direct, les repères du visage filmé, calés sur l'image : capture (test ou caméra), consentement, worker MediaPipe local, repères lissés. La retouche R2 « sûr » (A′, A″, A‴) viendra par-dessus (partie 2).

Aucune donnée de visage dans ce document : seulement des durées, des écarts en pixels et des décisions. Toutes les mesures ont été faites avec la source TEST (portraits publics p03, p04, p05). **La caméra n'a jamais été activée.**

## Ce qui est construit

### Worker (`morphing_td/worker/`)
- `worker.py` : serveur WebSocket sur **127.0.0.1 seulement**, port tiré par TouchDesigner, jeton dans l'environnement (`MP_JETON`). MediaPipe FaceLandmarker 1.2.3, modèle officiel `face_landmarker.task` float16/1 (SHA-256 `64184e22…9ff`, vérifié au démarrage et contre l'URL officielle de Google), mode VIDEO (horodatages strictement croissants), un visage. Pour chaque image : 478 repères normalisés, 52 blendshapes, matrice 4 × 4, numéro d'image, durée de calcul. « La plus récente gagne ». Santé par ping, arrêt par `shutdown`, SIGTERM ou disparition du parent. Rien n'est écrit sur le disque.
- `PROTOCOLE.md`, `requirements.in` / `requirements.txt` (21 paquets PyPI figés avec empreintes, `--require-hashes`), `modeles.json`, `telecharger_modeles.py`, `test_worker.py`, `.gitignore` (`.venv/`). Venv Python 3.12 dans `worker/.venv` (ignoré par Git).

### TouchDesigner (`/app`)
- `consentement` (`ConsentExt`) : les deux cases de la spec §4.3 (« J'accepte que mon visage soit capté et transformé sur cet ordinateur », « Je confirme être majeur(e) »), « Retirer mon consentement » (coupe la caméra et efface les repères), texte complet dans `texte_consentement` (traitement local, rien n'est enregistré, étiquette « Image modifiée par IA », effacement). Propriété de séance `Session` : fausse au chargement **quelles que soient les cases sauvegardées**.
- `capture` (`CaptureExt`, raccourci `Capture`) : menu Source (Test | Caméra), Portrait (p03 | p04 | p05), « Activer la caméra » (Active). Source TEST = GLSL TOP `mouvement_test` : portrait préparé animé par un mouvement de tête synthétique **fonction exacte du numéro de trame** (translation ±18/±12 px, rotation ±6°, échelle ±5 %), plus un marqueur de trame (24 bits, coin haut gauche). Caméra = Video Device In TOP `camera` (AVFoundation) dont `active` est une **expression** `parent.Capture.CameraAutorisee()` (vraie seulement si Source = Caméra, Active cochée pendant la séance et consentement de la séance), constante de repli `off`. Carré central, 768², jamais en miroir ; `reduction` → `envoi` (384² par défaut) pour l'analyse.
- `worker_ia` (`WorkerExt`, raccourci `Worker`) : `Demarre()`, `Arrete()`, `Redemarre()`, `Sante`, chien de garde (case « Worker actif »), WebSocket DAT `canal` (client), envoi JPEG ≤ `Cadence` Hz (30), au plus 2 images en vol, réception binaire vers `reperes_direct`.
- `reperes_direct` (`ReperesExt`, raccourci `Reperes`) : repères bruts et lissés (One-Euro, page Lissage), blendshapes, matrice, numéro d'image ; `Fige()` en début de trame ; Cache TOP `memoire` (16 images) qui montre **l'image exacte des repères** (index `Decalage(absTime.frame)`) ; Script CHOP `points` → instances (Geometry COMP, Render TOP) → `vue_technique` (repères verts sur l'image atténuée).
- `AppExt` : `AvantSauvegarde()` / `ApresSauvegarde()` étendus (cases de consentement et « Activer la caméra » enregistrées à 0, table du WebSocket vidée, Script CHOP sans repère) ; `Demarrage()` (onStart : cases à 0) ; `Fermeture()` (onExit : arrêt du worker, effacement).

## Mesures

### Worker hors de TouchDesigner (`test_worker.py`, 144 images)
- Jeton faux : refus (`jeton`) et connexion fermée. Écoute : `127.0.0.1:<port>` seulement (lsof). Fichiers écrits (dossier courant + TMPDIR) : **aucun**.
- Arrêts : `shutdown` → code 0 ; SIGTERM → code 0 en 1,04 s ; parent disparu → arrêt en 0,12 s.
- Chargement du modèle : 509 ms. Calcul (décodage + inférence) : p50 7,8 ms, p95 10,3 ms ; 6,7–9,8 ms selon la taille (256 → 768).
- Écart aux repères figés de `data/landmarks.json` (pixels à 768, moyenne sur 478 points), **première image (détection)** :

| Portrait | Image | 768 | 512 | 384 | 256 |
|---|---|---|---|---|---|
| p03 open-laugh | recadrage d'origine | 2,08 | 0,99 | 1,00 | 1,38 |
| p04 brow-frown | recadrage d'origine | 1,38 | 0,69 | 1,23 | 1,85 |
| p05 closed-eyes | recadrage d'origine | 0,58 | 0,41 | 0,86 | 1,20 |
| p03 | préparé sur blanc | 2,42 | 2,14 | 2,61 | 2,62 |
| p04 | préparé sur blanc | 2,94 | 2,80 | 3,03 | 3,56 |
| p05 | préparé sur blanc | 3,03 | 3,19 | 3,09 | 3,19 |

  Les repères figés viennent du recadrage d'origine (import V20) : sur ce recadrage, l'écart est de 0,4 à 2,1 px (max 1,2 à 5,5 px). Sur le portrait préparé (fond blanc), le détourage change l'entrée et l'écart monte à 2,1–3,6 px. En suivi VIDEO sur une image fixe (6e image), p05 dérive à 3,7–5,1 px (visage tourné de 24°).

### Dans TouchDesigner, source TEST (384 px, 30 Hz)
- Démarrage : `Popen` 2,1–2,4 ms sur le fil principal ; prêt 750–926 ms après le lancement.
- Débit : 30,0 résultats/s ; 0 abandon, 0 erreur sur 4 480 images.
- **Latence de bout en bout** (envoi → résultat reçu) : p50 16,8–19,9 ms, p95 18,0–20,4 ms ; **1 à 2 trames** (p50 1–2, p95 2). Calcul du worker p50 7,2–9,7 ms.
- **Calage** : marqueur de trame lu dans l'image que montre la Cache TOP = numéro d'image des repères affichés sur **240 trames sur 240**. (Premier essai : 0 sur 180, image en avance de 3 à 4 trames, car l'expression de l'index ne dépendait pas visiblement du temps et n'était pas réévaluée ; corrigé en passant `absTime.frame` en argument.)
- **Écart aux repères attendus** (vérité terrain = repères figés passés par le mouvement synthétique de la même image ; px à 768, p50 / p95) :

| Portrait | Immobile, brut | Mouvement, brut (calé) | Mouvement, lissé (calé) | Mouvement, lissé, **non calé** |
|---|---|---|---|---|
| p03 | 2,67 / 2,70 | 2,91 / 3,90 | 3,35 / 4,98 | 4,22 / 5,74 |
| p04 | 3,24 / 3,26 | 3,81 / 4,17 | 4,43 / 4,90 | 4,96 / 5,56 |
| p05 | 5,08 / 5,13 | 5,47 / 6,65 | 5,58 / 7,45 | 5,58 / 8,23 |

  Le calage (Cache TOP) retire 0,5 à 1,3 px (p50) et jusqu'à 1,9 px (p95) par rapport à un dessin sur l'image courante. Le lissage One-Euro (1,5 Hz, β 0,1) **ajoute** 0,1 à 0,6 px sur cette source, car elle n'a aucun bruit (images identiques → repères identiques : p50 ≈ p95 à l'arrêt) ; son bénéfice (moins de tremblement) ne se mesure qu'avec une vraie caméra.
- **Coût sur le fil principal de TouchDesigner** : envoi `saveByteArray('.jpg')` p50 3,3–6,6 ms (synchronisation GPU + JPEG, une trame sur deux à 30 Hz), `sendBinary` 0,11 ms, réception d'un résultat 0,20 ms. Avec 768² au lieu de 384² : 7,7 ms.
- **Cadence** : 60 i/s ; intervalle entre trames sur 300 trames : p50 16,66 ms, p95 16,76 ms, max 17,86 ms ; aucune trame au-delà de 20 ms.
- **Redémarrage** : worker tué (`kill -9`) → relancé par le chien de garde, prêt en 750 ms, nouvelle connexion unique. Rechargement de l'extension : l'ancien worker est arrêté (`onDestroyTD`), aucun processus orphelin.
- **Vue technique** (`/app/reperes_direct/vue_technique`, capture locale `docs/captures/j7-vue-technique-test-p04.jpg`, p04 en mouvement) : les repères tombent sur les yeux derrière la monture, le nez et les narines, le contour des lèvres et l'ovale ; la rotation synthétique se voit au bord de l'image.

### Confidentialité et sauvegarde
- La caméra n'a jamais été ouverte : `active` en expression, évaluée à faux pendant toute la séance ; la Video Device In TOP a été créée dans un COMP dont la cuisson était coupée, avec la constante `off` posée avant l'expression.
- Barrière vérifiée par test, caméra forcée à la constante 0 pendant le test : (Test) → faux ; (Caméra sans case Active) → faux ; (Caméra + Active sans consentement) → faux ; (tout) → vrai.
- `.toe` enregistré (`MakePuzzle.7.toe`, 68 Ko) relu par `toeexpand` : Script CHOP `points` = 1 échantillon à −1000 (aucun repère), table du WebSocket DAT = en-tête seul, cases de consentement et « Activer la caméra » absentes du fichier (valeur 0 par défaut), `active` de la caméra = expression avec constante `off`.
- Tests de fumée : **35/35** (6 nouveaux : caméra inactive par défaut, barrière de consentement, fichiers du worker et empreintes, sauvegarde sans visage, vérité du mouvement, calage de la Cache TOP). `td_get_errors` sur `/app` : 0 erreur, 0 avertissement.

## Problèmes et décisions
- **Expressions qui appellent une méthode** : TouchDesigner ne réévalue une expression que si une dépendance visible change ; `absTime.frame` lu *dans* une méthode d'extension ne suffit pas. Tout index qui doit bouger à chaque trame reçoit la trame en argument.
- **`int(par)` sur un menu** renvoie l'index (1 pour « 384 ») : utiliser `int(par.eval())`. **Une Null TOP ignore la résolution personnalisée** : réduction par une Resolution TOP.
- **`saveByteArray` coûte 3 à 7 ms** sur le fil principal (lecture GPU synchrone). La cadence reste à 60 i/s, mais une lecture différée (`numpyArray(delayed=True)` + encodage) ou un envoi brut est la prochaine optimisation.
- **opencv** : mediapipe 1.2.3 installe aussi `opencv-contrib-python` ; les deux paquets OpenCV sont à la même version (5.1.0.95), comme dans l'environnement d'étude validé.
- **Tableau du WebSocket DAT** : un message binaire y apparaît comme texte coupé au premier octet nul (« MPR1… », 7 caractères, jamais un repère) ; limité à 1 ligne et vidé avant chaque sauvegarde.
- **Worker à la demande** : il n'est pas lancé à l'ouverture du projet (case « Worker actif » enregistrée à 0).
- **Vrai visage** : rien n'a été mesuré sur la caméra (règle §5.7) ; l'utilisateur doit regarder lui-même (protocole dans le rapport).

## Prochaines étapes (partie 2)
1. R2 « sûr » en GLSL sur l'image calée (`memoire`), guidé par `ReperesExt` (repères, `mouthSmile*`, `eyeBlink*`, largeur W) : A′ (s = 1), A″ (s = 2), A‴ en option (s = 3, saturé), étiquette « Image modifiée par IA ».
2. Lecture différée pour l'envoi (moins de 1 ms sur le fil principal).
3. Lissage One-Euro réglé sur une vraie caméra (par l'utilisateur), et seuil de « visage perdu ».


---

# Partie 2 : remplacement de A par A′ puis A″ (A‴ en option)

Recette R2 « sûr » (spec §4.13, annexe E.4, vérification `verif-embellir`) sur le GPU, appliquée en direct à l'image calée sur ses repères (`reperes_direct/memoire`). Aucun modèle génératif, aucun estimateur d'âge ou d'origine. Toutes les mesures : source TEST (p03, p04, p05), captures natives 768 dans `docs/captures/direct/` (locales, non publiées, crédits dans `data/ATTRIBUTION.md`). **La caméra n'a jamais été activée.**

## Ce qui est construit

### `/app/mode2_embellir` (`Mode2Ext`, raccourci `Embellir`)
- Force s : s = 0 image exacte, s = 1 → A′, s = 2 → A″, s = 3 → A‴ (seulement si `Etapes` = A‴). Chaque image clé est calculée **depuis A** (jamais R2(R2(A))).
- Gains saturants g(s) = G·(1 − (1 − k1/G)^s) : g(1) = k1 (le pas vérifié), g borné par G. Peau k1 0,50 / G 0,80 ; teint 0,45 / 0,70 ; yeux 1,0 / 1,6 ; détente 1,0 / 1,8 (sourcils : même loi, éteints par défaut). À A‴ : peau 0,76, teint 0,67, yeux 1,52, détente 1,64.
- Chaîne GPU (shaders dans `scripts/glsl/embellir_*.frag`) :
  - `masques` : distance signée exacte aux contours (ovale, yeux, sourcils, lèvres, narines) puis Φ(d/σ), soit le flou gaussien d'un bord droit : peau = ovale érodé de 0,015 W moins les trous dilatés de 0,025 W, σ = 0,02 W ; sclère et iris (σ 0,004 W + 0,5 et 0,003 W + 0,5) multipliés par la porte de chaque œil (œil fermé : 0) ;
  - `lab` (CIELab flottant D65, comme OpenCV), `lab_reduit` (moyenne 2 × 2), `flou_h` / `flou_v` (σ2 = 5,5 k et σ3 = 22 k, k = W/400, rayon 4σ, bord « reflect 101 », à demi-résolution, limités à la boîte du visage) ;
  - `iris_moyenne` : L* moyen de chaque iris, réduction parallèle 2 × 64 ;
  - `retouche` : bande = g1 − g2 (g1 : σ1 = 1,1 k, rayon 3σ1), coring exp(−(|bande_L|/10)²), seuillage doux au plancher 1,5 ; teint g2 − g3 (L 0,5 ; a 1 ; b 1), coring à 25, plancher × 0,7 ; **plancher de chroma par pixel** (C* ne baisse jamais de plus de 1) ; sclère L + 4 g sur pixels clairs, rougeur a* × (1 − 0,35 g), iris + 12 % g ; sortie = entrée + (Lab→RGB(retouché) − Lab→RGB(Lab)) ;
  - `deformation` : 6 bosses gaussiennes (commissures 61/291 : +1,1 % W en haut, +0,5 % W en dehors, σ = 0,25 × bouche ; pommettes 205/425 : +0,6 % W, σ latéral 0,10 W, **portée vers le haut 0,035 W** ; sourcils en option, portée vers le bas 0,02 W), atténuées si le sujet sourit déjà ; le déplacement s'éteint au bord de l'ovale ; rééchantillonnage Lanczos-3 ;
  - `aiguillage` : s = 0 ou aucun visage → **l'entrée exacte** ; `rendu` (sans étiquette, jamais en miroir) ; `miroir` (affichage, caméra seulement) ; `etiquette` (Text TOP) → `sortie`.
- Script CHOP `points` (478 échantillons, y vers le haut), `reglages` (un échantillon par réglage), `bosses` (12 échantillons) : **zéros pendant l'enregistrement**. Blendshapes lissés (0,25 s) ; portes des yeux progressives (clignement 0,4 → 0,55) : pas de scintillement en direct.
- Cycle animé : pause sur A, A → A′, pause, A′ → A″, pause (→ A‴), retour lissé à A ; `Vitesse`, `Transition` 2 s, `Pause` 1,5 s, `Retour` 2,5 s. `Lecture` coupée : `Force` prend la valeur affichée ; reprise : la phase repart de la montée où s = `Force` (aucun saut).
- Étiquette (§4.16, art. 50) : « Image modifiée par IA » + l'étape (« A′ · retouche légère (peau, yeux, détente) · non réelle », « A → A′ · retouche en cours · non réelle », « A · image réelle (pause du cycle) »). Visible dès que s > 0 **et en permanence pendant l'animation** ; masquée seulement sur l'image exacte à l'arrêt. Sans visage suivi, la deuxième ligne dit « aucun visage suivi · image réelle » (l'image n'est pas retouchée).

### `/app/ecran_direct` (`EcranDirectExt`, raccourci `Ecran`)
Écran de présentation (Container COMP 1280 × 720) : image plein cadre (étiquette incrustée) et ligne d'état « Mode 2 en direct · A″ · visage suivi · 60 i/s · worker : prêt · source : … ». Paramètre `Vue` : Direct (défaut), Repères en direct, Écran technique J0/J1. **Cible de la fenêtre Perform** (F1). `td_audit_panel` : 0 problème.

## Mesures (portraits publics, 768 px)

| | p03 open-laugh | p04 brow-frown | p05 closed-eyes |
|---|---|---|---|
| s = 0 : sortie = entrée | identique au bit près | identique | identique |
| pixels modifiés hors du visage (s = 1, 2, 3) | 0 | 0 | 0 |
| cos glintr100 A′ / A″ / A‴ (contre A) | 0,997 / 0,994 / 0,993 | 0,980 / 0,965 / 0,957 | 0,987 / 0,978 / 0,974 |
| ΔL* peau A′ / A″ / A‴ (retouche seule) | −0,08 / −0,10 / −0,11 | −0,07 / −0,09 / −0,10 | −0,27 / −0,36 / −0,40 |
| ΔC* peau A′ / A‴ | −0,16 / −0,14 | −0,16 / −0,17 | −0,07 / −0,08 |
| énergie fine (pores), peau, A′ / A‴ | 0,98 / 0,97 | 0,99 / 0,98 | 0,98 / 0,97 |
| bande moyenne, joues, A′ / A″ / A‴ | 0,76 / 0,68 / 0,65 | 0,96 / 0,95 / 0,94 | 0,98 / 0,97 / 0,97 |
| énergie fine des joues avec déformation, A′ / A‴ | 0,95 / 0,93 | 0,90 / 0,88 | 1,03 / 1,04 |
| déplacement max A′ / A″ / A‴ (px) | 0 (rit déjà) | 5,4 / 7,9 / 8,9 | 4,7 / 6,8 / 7,8 |
| dilatation des yeux / rentrée de la mâchoire | 0 / 0 | 0,000 / 0,000 | 0,000 / ≤ 0,014 px |

- Budget d'identité (§4.13) : ≥ 0,95 à chaque image clé, tenu (minimum 0,957, p04 à A‴).
- Aucun éclaircissement : ΔL* toujours négatif et |ΔL*| ≤ 0,5 ; ΔC* ≥ −1 (minimum −0,17).
- Monture de p04 (masque accessoires du J1, pixels sombres) : déplacement max 0,62 / 0,89 / 1,01 px, écart au déplacement moyen d'un cercle 0,61 / 0,88 / 1,00 px. Avec la bosse des pommettes de la recette : 1,68 / 2,43 / 2,76 et 1,54 / 2,22 / 2,52 px (monture visiblement cintrée). Paupière inférieure : 0,00 px.
- Interpolation : en bicubique (recette), l'énergie fine des joues de p04 tombait à 0,65 à A′ ; en Lanczos-3, 0,90.
- Teint, texture : séries « retouche seule » (`retouche-*.png`, détente à 0) pour ne pas confondre le teint avec le déplacement de la bouche.
- Captures regardées (planches `planche-*.png`, zooms ×2–×3 `zooms-*.png`, `zoom-monture-p04.png`, cartes d'écart ×8 `ecarts-*.png`, bande du cycle `bande-cycle-p04.png`) : même personne, peau un peu plus homogène, grain et grains de beauté conservés, sclère un peu plus claire, commissures légèrement relevées (p04, p05), rien sur le rire de p03 ni sur les yeux fermés de p05 ; aucune forme grotesque, aucun halo au bord des masques, monture droite à l'œil, fond et silhouette exacts. **Non validé visuellement** au sens du §8.3 (jugement d'un seul observateur, sans aveugle).

### Performance (600 trames : cycle animé, source TEST en mouvement, worker actif)
- 60,0 i/s ; intervalle entre trames p50 16,6 ms, p95 20,3 ms, max 21 ms ; aucune trame au-delà de 33 ms.
- GPU du mode 2 : p50 3,1 ms, p95 5,9 ms (retouche 1,4 / 2,8 ms ; flous 0,5 / 1,5 ms ; le reste < 1 ms). Python (3 Script CHOP) : 0,29 ms.
- Avant la demi-résolution des grands flous et la réduction parallèle des iris : 32 i/s (flous 4,4 + 3,3 ms, iris 2,1 ms en série).
- Worker : 30 résultats/s, latence 2 trames (inchangé).

### Confidentialité et sauvegarde
- Caméra jamais activée ; consentement de séance faux pendant tout le travail ; worker arrêté à la fin.
- `MakePuzzle.8.toe` (92 Ko ; puis `MakePuzzle.9.toe` après une correction de l'étiquette) relu par `toeexpand` : Script CHOP du mode 2 à zéro (478 × 2, 22 × 1, 4 × 12), `reperes_direct/points` à −1000, aucun opérateur verrouillé, aucune image ; `/perform` → `app/ecran_direct`.
- Tests de fumée : **42/42** ; `td_get_errors` sur `/app` : 0 erreur, 0 avertissement.

## Problèmes et décisions (partie 2)
- **Écarts à la recette** (tous mesurés ci-dessus) : masques par distance signée ; grands flous à demi-résolution ; g1 sur 3σ ; gains saturants ; plancher de chroma par pixel ; pommettes à portée courte vers le haut ; sourcils éteints par défaut et à portée courte vers le bas ; déplacement éteint au bord du visage ; Lanczos-3.
- **Sourcils** : le test `mode2.interdits_yeux_machoire` a montré qu'avec la bosse de la recette (σ 0,06 W dans toutes les directions), l'œil s'ouvrait de 0,38 px à s = 3 (agrandissement interdit). Portée vers le bas ramenée à 0,02 W : 0,002 px. L'option reste éteinte par défaut (risque sur les montures, vérification 2026).
- **« Plus heureux »** n'est pas atteint par une retouche bouche fermée (vérification) : la déformation est présentée comme « détente ». **« Plus jeune »** : texture et teint seulement, pas les traits.
- **Non fait** : comparaison s = 2 depuis A contre R2(R2(A)) (§4.13) ; âge déclaré obligatoire du Mode 2 (§4.3, inutile à R2 mais exigé par la spec) ; marquage des exports (pas d'export en direct) ; jugement humain en aveugle ; peau foncée (absente des données autorisées).

## Comment tester avec votre caméra (à faire par vous, sans capture ni partage)
Vous êtes la seule personne à voir l'image de la caméra : ne faites ni capture d'écran, ni enregistrement, ni partage. Tout reste sur ce Mac ; rien n'est écrit sur le disque.
1. Ouvrez `~/Desktop/MakePuzzle.toe` dans TouchDesigner 2025.33230. À l'ouverture, la caméra est coupée, les deux cases de consentement sont décochées et le worker est arrêté (il ne démarre qu'à la demande).
2. **Sans caméra d'abord** : dans `/app/worker_ia`, cochez « Worker actif » (l'état passe à « prêt » en 1 s environ). Appuyez sur F1 (vue Perform) ou ouvrez le viewer de `/app/ecran_direct` : le portrait de test bouge et passe de A à A′ puis A″ et revient à A, avec l'étiquette « Image modifiée par IA » et la ligne d'état. Échap quitte la vue Perform.
3. **Consentement** : la personne filmée lit `/app/consentement/texte_consentement` puis coche elle-même, dans `/app/consentement`, « J'accepte que mon visage soit capté et transformé sur cet ordinateur » et « Je confirme être majeur(e) ». Sans ces deux cases, la caméra ne peut pas s'ouvrir, même si « Activer la caméra » est cochée (écran gris neutre à la place). **Depuis J8**, elle saisit aussi son âge dans « Âge déclaré » (18 ans ou plus) : sans âge, le mode 2 montre l'image réelle avec « âge déclaré requis · image réelle ». L'âge n'est jamais enregistré ni estimé ; « Retirer mon consentement » l'efface.
4. **Caméra** : dans `/app/capture`, Source = Caméra, puis cochez « Activer la caméra ».
   - La première fois, macOS affiche « “TouchDesigner” souhaite accéder à la caméra » : cliquez sur « Autoriser ». Le voyant vert de la caméra s'allume.
   - En cas de refus (ou si l'image reste grise ou noire) : Réglages Système › Confidentialité et sécurité › Caméra, activez TouchDesigner, puis quittez et relancez TouchDesigner (macOS n'applique l'autorisation qu'au redémarrage), et refaites les étapes 2 à 4.
   - Si TouchDesigner signale une résolution trop grande (licence Non-Commercial, 1280 px au plus), choisissez un format 1280 × 720 dans le paramètre « Signal Format » de `/app/capture/camera` (spec §4.4). Ce réglage n'a pas été fait : il dépend de votre caméra, que personne n'a ouverte.
5. Regardez `/app/ecran_direct` (F1) : votre visage, en miroir (affichage seulement), passe de A à A′ puis A″ en boucle. La ligne d'état doit dire « visage suivi ».
6. **Ce que dit l'étiquette** (en bas de l'image, obligatoire, AI Act art. 50 et spec §4.16) : la première ligne, « Image modifiée par IA », signale que l'image montrée est transformée par l'ordinateur. La deuxième ligne dit où l'on en est : « A′ · retouche légère (peau, yeux, détente) · non réelle », « A → A′ · retouche en cours · non réelle », « A · image réelle (pause du cycle) », ou « aucun visage suivi · image réelle » quand aucun visage n'est suivi (l'image n'est alors pas retouchée). Elle reste affichée pendant toute l'animation, y compris sur les pauses à A ; elle ne disparaît qu'à l'arrêt sur l'image exacte (Lecture décochée, force 0).
7. **Réglage à la main** : dans `/app/mode2_embellir`, décochez « Lecture » (la force se fige à la valeur affichée), puis faites glisser « Force manuelle s » de 0 à 2 (Étapes = « A′, A″ puis A‴ » pour aller jusqu'à 3). À 0, l'image est exacte et l'étiquette disparaît.
8. **Ce qu'il faut regarder et me décrire (sans capture)** :
   - la retouche suit le visage pendant les mouvements de tête, sans décalage ni bord visible autour du visage, des yeux et des lèvres ;
   - la peau garde son grain ; elle n'est ni plus claire ni plus terne ;
   - les yeux ne sont pas agrandis ; pendant un clignement, le blanc de l'œil ne clignote pas ;
   - les commissures montent un peu (« détente »), sans grimace ; si vous souriez déjà, rien ne bouge ;
   - avec des lunettes, la monture reste droite ;
   - quand vous sortez du cadre ou qu'une deuxième personne entre : depuis J8, la retouche est suspendue (image réelle) et l'étiquette le dit (« visage au bord du cadre · retouche suspendue · image réelle », « plusieurs visages · retouche suspendue · image réelle ») ; elle reprend environ une demi-seconde après votre retour seul dans le cadre ;
   - fluidité : la ligne d'état indique les i/s (≥ 30 attendu, 60 visé).
9. **Réglages utiles** (page Retouche de `/app/mode2_embellir`) : Peau, Teint, Yeux, Détente (0 à 1), Sourcils (éteint : peut cintrer une monture) ; tremblement : page Lissage de `/app/reperes_direct` (coupure plus basse = moins de tremblement mais plus de retard ; en mouvement rapide, le lissage ajoute 3 à 5 px de retard sur la source TEST).
10. **Arrêt** : « Retirer mon consentement » (page Consentement de `/app/consentement`) coupe la caméra, décoche les cases et efface les repères en mémoire ; décocher « Activer la caméra » coupe aussi la caméra ; décocher « Worker actif » arrête le worker ; fermer TouchDesigner arrête le worker. Rien n'est enregistré : à la sauvegarde du projet, les cases, « Activer la caméra » et « Worker actif » sont écrites à 0.
11. Facultatif, sans caméra : `op('/app/tests').Lancer()` doit rendre 66/66 (depuis la revue de code J8 ; 59/59 après la vérification adverse, 58/58 après J8 FRAN, 50/50 avant, 43/43 en J7). Les tests retirent le consentement : depuis la revue de code, ils sont **refusés** (« refusé : … ») tant que la source est Caméra, que la caméra est active, que le consentement de la séance est donné ou qu'une case est cochée ; retirez d'abord votre consentement et repassez en source TEST. Corrections J8 : `docs/qa/J8-corrections.md`.
12. **Rajeunissement avancé (FRAN, option, désactivée par défaut)** — détail : `docs/qa/J8-fran.md`.
    - Lisez l'avertissement (page « Rajeunissement » de `/app/mode2_embellir`, ou le texte `avertissement_fran`) : méthode brevetée hors de France, modèle appris sur des photos Flickr non commerciales, **usage privé et local uniquement**, rien n'est enregistré.
    - Cochez « Rajeunissement avancé (ordinateur) » puis la case « J'ai lu l'avertissement… ». L'état passe à « chargement du modèle… (≈ 8 s) », puis indique ce qui manque. Votre âge déclaré doit être de **21 à 100 ans** (jamais estimé). Un refus reste affiché 5 s.
    - Regardez la caméra **de face, visage au repos** (sans sourire ni grimace), seul dans le cadre, puis appuyez sur « Calculer (regardez la caméra de face) ». L'image affichée est figée en mémoire ; le calcul dure ≈ 13 s (« calcul en cours… ») pendant que l'image continue en direct. Ensuite : « prêt −5 / −10 ans ». Vous pouvez bouger.
    - Le cycle montre A′ avec « rajeunissement avancé −5 ans » et A″ avec « −10 ans » sur la deuxième ligne de l'étiquette (jamais plus de −10 ans, même à A‴).
    - **À me décrire, sans capture** : un bord visible autour du visage ? des lignes claires ou une peau « collée » quand vous souriez, tournez la tête ou ouvrez la bouche ? la peau plus claire ? la fluidité pendant le calcul ?
    - Effacement : « Effacer le rajeunissement », décocher l'option, « Retirer mon consentement », changer de source, sortir du cadre (dès que le visage n'est plus suivi : « Δ effacé : suivi du visage interrompu », pour qu'il ne soit jamais posé sur une autre personne), une deuxième personne, changer l'âge : tout est effacé. Après un effacement, refigez votre visage (« Calculer »). Rien n'est écrit, sauf le modèle compilé dans `~/Library/Caches/MakePuzzle/coreml` (et le cache CoreML de macOS).
    - Réglage possible (page « Worker FRAN » de `/app/mode2_embellir/fran`) : « Exécution » = « CoreML CPU + GPU » calcule en ≈ 5 s mais l'image saccade pendant ≈ 3 s.
    - Sans caméra : `op('/app/tests').LancerFran()` (≈ 1 min, portrait p05) doit rendre 4/4 dans `ResumeFran`.

---

# Vérification adverse du mode 2 en direct (28/11/2026)

Vérification indépendante dans l'instance ouverte (2025.33230), source TEST seulement (p03, p04, p05 en mouvement), avec mes propres captures (paires `entree` / `rendu` prises dans la même trame), mes propres masques de mesure (polygones de la recette `embellir.py`) et mes propres scripts hors de TouchDesigner. **La caméra n'a jamais été activée**, aucune image ni aucun repère d'un visage privé n'a été lu. Captures locales, non publiées : `scratchpad/j7v/` (hors du dépôt).

## Ce qui tient (mesuré)
- **Caméra et consentement** : `active` de la Video Device In TOP en expression (`parent.Capture.CameraAutorisee()`), constante de repli `off`, évaluée à faux ; `Session` et `CameraOn` faux ; la Switch TOP ne cuit jamais la branche caméra en source TEST. Test de barrière relu : la caméra est forcée à la constante 0 pendant le test, et l'état est rétabli avant l'expression.
- **Worker** : écoute `127.0.0.1` seulement (lsof), une seule connexion, seul fichier ouvert = le modèle ; descripteurs hérités fermés. `test_worker.py` rejoué : mauvais jeton refusé, arrêt par `shutdown` (code 0), SIGTERM (code 0, 1,04 s), parent disparu (0,11 s), aucun fichier écrit. Essais limites (hors TouchDesigner) : image blanche et écran gris « caméra coupée » → 0 visage ; deux visages → 1 visage suivi, toujours le même (3 images) ; JPEG illisible → erreur « Analyse impossible : ValueError », le worker continue ; en-tête tronqué ignoré ; message de 5 Mo → connexion fermée ; aucun fichier dans TMPDIR ni dans le dossier courant. Aucun fichier écrit pendant toute la vérification hors des scripts modifiés et du `.toe`.
- **Worker tué (`kill -9`)** : relancé par le chien de garde, prêt en 0,67 à 0,75 s, un seul processus ensuite.
- **s = 0** : `rendu` = `entree` au bit près, en mouvement, 3 portraits sur 3.
- **Teint (masque peau de la recette, Lab flottant)** : ΔL* de −0,06 à −0,45 (aucun éclaircissement ; p05 à A‴ : −0,45, proche de la limite |ΔL*| ≤ 0,5 de la spec) ; ΔC* de −0,05 à −0,19 ; ΔE00 entre médianes du bas du visage 0,06 à 0,48 (sous le bruit 0,4–1,5 du §7.4).
- **Texture** : énergie fine (pores) 0,96 à 0,99 de A ; bande moyenne 0,87 à 0,98 : pas d'aspect cireux.
- **Déformation (flot optique DIS, série « détente seule »)** : maximum p04 5,2 / 7,6 / 8,6 px, p05 4,8 / 6,9 / 7,9 px (A′ / A″ / A‴), p03 0 (rit déjà) ; commissures relevées de 4,4 à 8,0 px ; dilatation des yeux 0,00 px, ouverture des yeux 0,00 px, rentrée de la mâchoire 0,00 px.
- **Identité** : SFace (Apache-2.0, alignement par 5 repères MediaPipe) cos(A′/A″/A‴, A) : p03 0,998 / 0,996 / 0,995 ; p04 0,989 / 0,982 / 0,984 ; p05 0,991 / 0,987 / 0,985. glintr100 (QA hors produit) : p03 0,995 / 0,995 / 0,992 ; p04 0,979 / 0,958 / 0,954 ; p05 0,988 / 0,974 / 0,969 (budget ≥ 0,95 par image clé : tenu, p04 A‴ à 0,954).
- **Limites des paramètres** (Force 3 avec tout à 1 et sourcils, Plancher 0/4, Coring 0/100, Chroma 0, Rayonmax 0/1, Réduction 1/4, Seuil 0, Lissagegains < 0, cycle le plus rapide) : aucune erreur, aucun NaN, dilatation des yeux ≤ 0,004 px, 60 i/s.
- **Mouvement rapide** (×4, amplitude ×1,5, jusqu'à 9 px/trame) : calage 496/497, écart brut calé p50 5,0 / p95 8,5 px ; retouche lisible sur les recadrages (pas de dédoublement).
- **Performance** : 60 i/s ; intervalle p50 16,7 ms, p95 16,7 à 20,0 ms, max 20,2 à 21,5 ms, aucune trame au-delà de 33 ms ; GPU du mode 2 p50 3,7 ms, p95 6,8 ms ; latence 1 à 2 trames, 30 résultats/s.
- **Sauvegarde** (`MakePuzzle.10.toe`, enregistré worker actif, repères en mémoire) relue par `toeexpand` : Script CHOP à zéro (`points` 478 × 0, `reglages` 0, `bosses` 0, `reperes_direct/points` −1000), table du WebSocket vide, aucune signature PNG/JPEG/EXR, aucun tableau de nombres hors du code, aucun opérateur verrouillé, cases de consentement et « Activer la caméra » absentes (0), `active` = expression avec constante `off`.
- **p01/p02** : absents (seulement dans le code qui les refuse et dans les notes d'exclusion) ; `landmarks.json` ne contient que les 3 clés autorisées.

## Ce qui ne tenait pas, et corrections faites
1. **Calage de la Cache TOP faux d'une image quand TouchDesigner saute une trame.** Avec le mode 2 actif : 224/240 puis 280/298 trames exactes (6 % décalées d'une image ; l'affirmation « 240/240 » datait de la partie 1, sans mode 2). Cause : l'index se calculait avec la différence des numéros de trame, alors que la Cache TOP garde une image par trame réellement calculée. **Correctif** (`ReperesExt.Fige`/`Decalage`) : historique des trames calculées ; index = rang de l'image parmi les images en cache. Après : 580/580, 239/239 après une purge, 496/497 en mouvement rapide.
2. **Repères périmés gardés comme « présents ».** Worker tué : 44 trames de repères périmés, à 20,8 px de l'image affichée, toujours « présents » (la retouche aurait été posée de travers pendant ~0,7 s, indéfiniment si le worker se fige). D'après le code, sans visage l'image restait aussi retardée de 15 trames (0,25 s). **Correctif** : sans résultat depuis plus de `cachesize − 1` trames, `Present` passe à faux (le mode 2 rend l'image exacte, étiquette « aucun visage suivi · image réelle ») et la Cache TOP montre l'image courante. Après : 15 trames au plus sur l'image exacte des repères, puis image exacte.
3. **« Worker actif » enregistré à 1 dans le .toe** quand on enregistre pendant une séance (constaté dans `MakePuzzle.10.toe`) : le chien de garde aurait relancé le worker dès l'ouverture, contrairement à la doc. **Correctif** (`WorkerExt.AvantSauvegarde`/`ApresSauvegarde`, DAT `boutons`) : la case est écrite à 0 sans arrêter le worker de la séance. Vérifié par un vrai enregistrement worker actif (`MakePuzzle.11.toe`, 93 Ko, relu par `toeexpand`) : case à 0, même processus avant et après.
4. **Coupures du filtre One-Euro non bornées** : Mincutoff = Bêta = 0 figeait les repères lissés (écart 24 px p50, 39 px p95, retouche décalée en permanence) ; Dcutoff = 0 levait ZeroDivisionError à chaque résultat. **Correctif** : Mincutoff et Dcutoff ≥ 0,05 Hz, Bêta ≥ 0, Taille des points ≥ 1, Qualité JPEG du worker bornée à [0,1 ; 1].
5. Test de fumée ajouté (`direct.calage_saut_et_peremption`) et test de sauvegarde étendu (« Worker actif » à 0 pendant l'enregistrement, worker vivant avant et après) : **43/43**.

## Défauts visibles (recadrages ×3, cartes d'écart ×8, p03–p05 en mouvement)
- La « détente » soulève toute la bouche (le centre monte d'environ 27 % de la levée des commissures) plutôt que de dessiner un sourire ; l'effet reste faible bouche fermée (attendu).
- Pixels juste hors de l'ovale MediaPipe : 1 600 à 5 000 pixels modifiés de 1 à 4 niveaux, jusqu'à 0,03 W de l'ovale (queue du masque peau) ; rien au-delà. Invisible à l'œil.
- Septum de p04 et bas de la monture : très légers déplacements visibles seulement sur les cartes d'écart ×8.
- Visage qui sort du cadre : sur 122 trames suivies, 26 ont des repères à plus de 15 px de la vérité (jusqu'à 436 px : visage partiel au bord) ; sur ces trames isolées, la retouche peut se poser de travers. Sans visage : image exacte, étiquette correcte.
- Étiquette : « A″ » s'affiche « A" » (police Open Sans sans le signe prime) ; cosmétique.
- Aucun halo, aucune forme grotesque, dents de p03 intactes, yeux fermés de p05 intacts, grain et grains de beauté conservés. **Non validé visuellement** au sens du §8.3 (un seul observateur).

## Reste à faire ou à décider
(Mise à jour J8 : âge déclaré, plusieurs visages, visage au bord du cadre, signe « ″ », détente et comparaison s = 2 / R2(R2(A)) sont traités dans `docs/qa/J8-corrections.md`.)
- Essai sur un vrai visage par l'utilisateur (protocole ci-dessus), dont la question du format de la caméra (1280 × 720 en licence Non-Commercial).
- Âge déclaré obligatoire (§4.3), comparaison s = 2 contre R2(R2(A)) (§4.13), jugement en aveugle (§8.3).
- Deux personnes dans le cadre : une seule est retouchée ; à refuser ou à signaler (§4.4 : le scan refuse plusieurs visages).
- Lissage plus réactif en mouvement rapide (le One-Euro ajoute 3 à 5 px), à régler sur la vraie caméra.
