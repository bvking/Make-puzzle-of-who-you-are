# Journal de progression — « Make puzzle of who you are » dans TouchDesigner

Aucune donnée de visage dans ce journal : seulement des durées, des tailles, des codes et des décisions.

## 28/11/2026 — Jalon J0 (socle, données de test, écran technique)

### Fait
- **Projet.** TouchDesigner 2025.33230 (arm64), mode couleur Pass-Through (vérifié). Le projet ouvert (« NewProject.1.toe ») n'avait jamais été enregistré, et un ancien `NewProject.1.toe` vide de juillet 2025 existait déjà sur le Bureau. Pour ne pas l'écraser, le projet est enregistré sous **`~/Desktop/MakePuzzle.toe`** (nom prévu par la spec §5.8 ; copie numérotée courante `MakePuzzle.2.toe`). Les anciens `NewProject.toe` et `NewProject.1.toe` sont intacts.
- **Arborescence** (spec §5.2, sous-ensemble) : `/project1` renommé `/app` (parentshortcut `App`), le Window COMP `/perform` repointé sur `app`.
  - `app` : paramètres `Version`, `Assets` (= `morphing_td`) ; extension `AppExt` (`Generation`, `Ecran`, `Sauvegarde`, `Go()`, `Purge()`, `AvantSauvegarde()`, `ApresSauvegarde()`) ; Execute DAT `cycle_de_vie` (pré/post-sauvegarde).
  - `donnees` : trois Movie File In TOP (`portrait_open_laugh`, `portrait_brow_frown`, `portrait_closed_eyes`, chemins relatifs), table `credits` ; extension `DonneesExt` (`Cles`, `Landmarks(cle)` → 478 × 3 en pixels, `HeadRing(cle)`, `Blendshapes(cle)`, `Topology()`, `Image(cle)`, `Recharger()`, propriété dépendable `Version`).
  - `morph2d` : coquille ; paramètres `T`, `Play`, `Paire` (6 paires orientées p03–p05), `Vitesse`, `Traversee`, `Pause`, `Donnees`, drapeaux `Oklab` (activé) et `Mls` (désactivé) ; extension `MorphExt` (`T`, `Paire()`, `Fige()`, `Demarre()`, `Geometrie` = None).
  - `apercu` (Container COMP 1280 × 720) : écran technique ; extension `ApercuExt` (`Capture()`).
  - `tests` : extension `TestsExt` (`Lancer()`, `Resultats`, `Resume`).
- **Fichiers** (`morphing_td/`, chemins relatifs au .toe) :
  - `data/` : `prepared-open-laugh.png`, `prepared-brow-frown.png`, `prepared-closed-eyes.png` (copies octet pour octet, SHA-256 vérifiés), `landmarks.json` (3 clés seulement, pixels de l'image 768², y vers le bas, z × 768), `topology.json` (852 triangles, ovale, contours bouche et yeux, iris, sourcils, nez, joues, base Procrustes de l'annexe A), `ATTRIBUTION.md`, `mediapipe-LICENSE.txt`.
  - `scripts/` : `preparer_donnees_test.py` (préparation reproductible, refuse p01/p02), `ext/*.py` (extensions en « Sync to File »), `apercu/reperes_callbacks.py`, `app/cycle_de_vie.py`, `glsl/superposition_reperes.frag`.
  - `docs/captures/j0-ecran-technique-p03-p04.png` (local, non publié).
- **Écran technique** : p03 et p04 préparés côte à côte, repères dessinés par le GPU (GLSL TOP, une boucle sur les 514 points par pixel) ; vert = 478 repères, cyan = ovale, magenta = points clés, jaune = anneau de tête ; crédits en légende. Contrôle visuel : les repères tombent sur les yeux, le nez, la bouche et le contour du visage, pour p03, p04 et p05.

### Mesures
- Tests de fumée `TestsExt.Lancer()` : **12/12** (66 ms).
- Lecture des portraits par Movie File In TOP : **écart 0 niveau** avec les PNG (égalité stricte, 3/3).
- Repères de l'export V20 = repères figés du dépôt : écart **0,000000 px**.
- Bobinage MediaPipe dans le repère image (y vers le bas), sur p04 : 849 triangles d'aire négative, 3 positifs (zones repliées).
- Convention des yeux vérifiée en x : 33/133 et iris 468 à gauche de l'image (œil droit du sujet), 362/263 et 473 à droite.
- Écran technique au repos : **0 cuisson par trame** sur 210 trames, 60 i/s. GLSL `superposition` : ≈ 22 ms GPU par cuisson (boucle 514 points × 819 200 px), seulement quand une entrée change.
- `.toe` enregistré : 13,9 Ko ; relu par `toeexpand` : aucune valeur de repère, aucune clé interdite.

### Problèmes et décisions
- **Un Script CHOP enregistre ses canaux dans le .toe** (mesuré : fichier `reperes.script` de 17 Ko dans le premier enregistrement). Correctif : `AppExt.Sauvegarde` + Execute DAT `cycle_de_vie` ; pendant l'enregistrement, les opérateurs scriptés ne produisent rien (relu : 0 piste). La spec §5.7 supposait ces opérateurs « non sauvegardés » : à revoir pour le Script SOP du maillage (J2) et pour l'export en .tox, que ce crochet ne couvre pas.
- Le premier enregistrement (avant le correctif) est dans `~/Desktop/Backup/MakePuzzle.1.toe` : il contient les repères de p03 et p04 (données de test autorisées). À supprimer par l'utilisateur s'il le souhaite.
- `project.save()` sur un projet jamais enregistré ouvre une fenêtre « Save as » bloquante : annulée, puis enregistrement par chemin explicite.
- Les fichiers synchronisés par TouchDesigner sont écrits en CRLF avec BOM : prévoir un `.gitattributes`.
- Deux avertissements préexistants dans `/local` (système TouchDesigner, non modifié).
- Licence TouchDesigner inconnue : aucun TOP au-delà de 1280 px (vérifié par test).

### Prochaines étapes
1. J2 : géométrie et trajet de pose (Procrustes pondéré, slerp), topologie fixe (peau + bandes bouche/yeux + anneaux), maillage en Script SOP une fois par paire, rendu GLSL MAT, extrémités exactes par Switch TOP, animation aller-retour avec pauses, référence CPU et parité.
2. Externaliser les COMP en .tox (`morphing_td/tox/`) et vérifier qu'aucune donnée n'y est enregistrée.
3. Vérifier les poids Procrustes contre `geometry_pipeline_metadata_landmarks` officiel.
4. Dépôt Git (branche à convenir, §10 question 17), `.gitignore` et `.gitattributes`.

## 28/11/2026 — Jalon J2 (moteur « Morphing complet » 2D, étape 0)

### Fait
- **Géométrie** (port de la V20 : `full-face-morph.mjs` et parties « morphing complet » de `v15-multiview.html`), dans un module pur `scripts/lib/morph_geometrie.py` (numpy seulement), chargé dans TouchDesigner par le Text DAT synchronisé `morph2d/morph_geometrie` et utilisable hors de TouchDesigner :
  - cadre des coins des yeux (33/133, 362/263), formes normalisées, trajet centre linéaire / échelle géométrique / angle par le chemin court / forme linéaire ; MLS désactivée (C15) ;
  - 852 triangles de peau (ordre et bobinage MediaPipe), yeux en éventail d'iris si valide sur les 33 positions du trajet, sinon en bandes 9 + 9 ; bouche en bande 11 + 11 ;
  - cadre complet : ovale → anneau de tête (36 points de la V20, part détectée choisie parmi 1 ; 0,75 ; 0,5 ; 0,25 ; 0 comme la V20) → anneau à 55 % vers le bord → bord fixe : 586 sommets, 216 triangles de cadre dessinés avant le visage ;
  - contrôle du trajet rendu échantillonné à 33 positions (règle V20 : replis ≤ 4 %, effondrement ≤ 8 %).
- **Rendu GPU** dans `/app/morph2d` : Script SOP `maillage/maillage_sop` (maillage construit une fois par paire, attributs `Formeab`, `Bordk`, `Uvab`), GLSL MAT `materiau` (vertex shader = même formule que la référence CPU ; pixel shader : chaque source avec ses UV, mipmaps trilinéaires + biais −0,5, mélange OKLab ou lumière linéaire V20, précision 32 bits), Camera COMP orthographique (origine en bas à gauche, largeur 768), Render TOP 768² fond blanc opaque, sans test de profondeur (ordre de la V20). Shaders synchronisés : `scripts/glsl/morph2d.vert`, `morph2d.frag`.
- **Extrémités exactes** : Switch TOP `extremites` (t ≤ 0,0001 → portrait A préparé, t ≥ 0,9999 → B), puis Null `sortie`.
- **Animation** (prototype étape 0) : Speed CHOP `phase` (0,65 unité/s × Vitesse, boucle sur 2·(Traversée + Pause)) et `rampe` (1,2 s), Constant CHOP `t_effectif` ; aller-retour 0 → 1 → 0 avec pauses exactes ; Parameter Execute DAT `suivi_lecture` : à l'arrêt, le curseur T prend la position affichée (image figée sans saut).
- **Paramètres** de `morph2d` (parentshortcut `Morph`) : page Morph (T, Play, Paire, Vitesse, Traversée, Pause, Données, Rampe), page Drapeaux (Oklab, Mls désactivé, Mipmaps, Biais LOD), page État en lecture seule (Position affichée, Statut).
- **Extension** `MorphExt` : `Modele()`, `Attributs()`, `Cadre(i)`, `Garde()`, `TEffectif()`, `Index()`, `Fige()`, `Demarre()`, `Statut()` ; cache par paire en attributs Python.
- **Rendu CPU de référence** `scripts/lib/morph_reference.py` (rastériseur barycentrique numpy, même équation), hors de TouchDesigner.
- **Tests de fumée** : 4 tests J2 ajoutés à `TestsExt` (6 paires, aiguillage des extrémités, cycle, maillage vide pendant l'enregistrement) ; test « chemins relatifs » corrigé pour ignorer le contenu d'usine de TouchDesigner (icône de caméra lue dans `app.samplesFolder`).
- Captures locales (non publiées, crédits dans `data/ATTRIBUTION.md`) : `docs/captures/j2-p03_p04-t000…t100.png`, `j2-p04_p05-t000…t100.png` (7 positions, 768 natif, lues par `numpyArray()`), planche `j2-planche-p03_p04-p04_p05.png`.

### Mesures (paires p03→p04 et p04→p05)
- Extrémités : T = 0 et T = 1 **identiques au PNG préparé** (écart 0, 2 paires), y compris les fichiers de captures.
- Continuité : à 0,1 % : moyenne 0,025 / max 4 niveaux (p03→p04), 0,42 / 28 (p04→p05) ; à 99,9 % : 0,017 / 5 et 0,17 / 24 (cible : ≤ 1 et ≤ 32).
- Coins blancs 12 × 12 à 255 : vérifié aux 7 positions des 2 paires.
- Parcours inverse (p04→p03, p05→p04 à 25/50/75 %) : écart max 1 niveau, moyenne ≤ 0,0002.
- Parité GPU / référence CPU (sans mipmaps) : moyenne 0,007 à 0,009/255, p99 0 ; max 1 sur p03→p04 ; sur p04→p05, 1 à 4 pixels isolés > 2 (max 75) sur la joue tournée, là où des triangles se recouvrent sans test de profondeur.
- Comparaison avec la V20 web (rendus natifs 768, même paire et même position) : en mode « lumière linéaire » (V20) 40,5 à 44,6 dB (p03→p04) et 49,0 à 51,6 dB (p04→p05), écart moyen 0,03 à 0,19 niveau ; > 99,5 % des pixels qui diffèrent de plus de 8 niveaux sont dans la bouche (poids de cavité V20 non portés au J2). En OKLab (défaut) : 29,3 à 32,5 dB et 24,9 à 27,0 dB, écart voulu (rythme perceptif).
- Mipmaps + biais −0,5 contre Linear : moyenne 0,003 à 0,09 niveau, 0,004 à 0,12 % de pixels > 2.
- Animation mesurée à 60 i/s : pauses de 0,617 s sur A et sur B, aller-retour 7,41 s à 1,10×, pas maximal 0,0104 par trame ; l'aiguillage montre la source exacte pendant les pauses.
- Performance : 60 i/s ; Render TOP 768² : GPU 0,32 ms (p50) / 0,34 ms (p95), CPU 0,24 / 0,29 ms ; 1,6 % du budget de trame. Construction d'une paire : ≈ 30 ms (une fois).
- Tests de fumée : **16/16**. `td_get_errors` sur `/app` : 0 erreur, 0 avertissement.
- `.toe` enregistré (`MakePuzzle.3.toe`, 28 Ko) relu par `toeexpand` : aucune valeur de repère (528 motifs cherchés, 0 trouvé), aucune géométrie du Script SOP, clés interdites seulement dans le code qui les refuse.

### Problèmes et décisions
- **Durées de l'animation** : le prototype exprime Traversée 2,2 et Pause 0,45 en unités de phase (0,65 unité/s × Vitesse), pas en secondes : à 1,10× cela donne 3,08 s de trajet et 0,63 s de pause (mesuré 0,617 s), conforme à la spec §4.10 (0,6 s, 7,4 s l'aller-retour). Les paramètres gardent ces unités ; l'aide des paramètres le précise.
- **Pose** : le trajet reprend la règle V20 (cadre 2D des coins des yeux). Le Procrustes 3D pondéré (quaternion de Horn, spec §4.9 étape 2) n'est pas fait ; il viendra derrière un drapeau.
- **Garde** : seule la règle V20 du trajet est calculée (p03↔p05 : replis 5,1 % → « non utilisable » pour la V20, rendu quand même avec un avertissement dans le Statut). La garde canonique (§4.8) reste à faire.
- **Hors J2** (J3) : poids de cavité de la bouche, deux bandes, silhouette, visibilité et profondeur 2D (les plis de la joue tournée sur p04→p05 sont visibles, comme dans la V20), calque lunettes.
- **Opérateurs d'usine laissés en place** (consigne : ne rien supprimer) : le tore créé avec le Geometry COMP (`maillage/tore_par_defaut`, rendu et affichage éteints, contourné) et l'icône de la caméra (`camera_ortho/file1`). L'utilisateur peut supprimer le tore.
- La vue Perform (F1) montre toujours l'écran technique J0 : le morph se voit dans `/app/morph2d` (Null `sortie`).

### Prochaines étapes
1. Procrustes 3D pondéré et garde canonique (§4.8) derrière des drapeaux ; mesurer contre la règle V20.
2. J3 : test de profondeur 2D et visibilité (plis de la joue tournée), cavité de la bouche, deux bandes OKLab, silhouette.
3. Mettre la référence CPU et les comparaisons en tests pytest (`tests/`), sans visage réel committé.
4. Écran « morph » dans l'aperçu (grand aperçu, statut, crédits), puis externalisation des COMP en .tox et Git.

## 28/11/2026 — Vérification adverse de J0 et J2

Vérification indépendante faite dans l'instance ouverte (2025.33230), avec mes propres relectures (`numpyArray()` du Null `sortie`, comparaison stricte aux PNG de `data/`), mes propres scripts de comparaison hors de TouchDesigner (venv du scratchpad, rien d'installé dans TouchDesigner) et les rendus natifs 768 de la V20 (paires anonymes seulement). Données utilisées : p03, p04, p05 uniquement.

### Ce qui tient (mesuré)
- **Erreurs** : `td_get_errors` récursif : 0 erreur, 0 avertissement sous `/app` ; 2 avertissements de configuration préexistants dans `/local` (système, non modifié). Pied de réponse : 0 err / 0 warn tout au long de la vérification.
- **Extrémités exactes** : T = 0 et T = 1 identiques octet pour octet au PNG préparé (RVB et alpha, écart 0) sur **5 paires orientées** (p03→p04, p04→p05, p04→p03, p05→p04, p03→p05) ; aiguillage 0 / 2 du Switch TOP.
- **Continuité** (moyenne / max en niveaux) : p03→p04 0,025 / 4 à 0,1 % et 0,017 / 5 à 99,9 % ; p04→p05 0,417 / 28 et 0,173 / 24 ; p04→p03 0,017 / 5 et 0,025 / 4 ; p05→p04 0,173 / 24 et 0,417 / 28 ; p03→p05 0,353 / 26 et 0,163 / 21. Tout est sous la cible (≤ 1 / ≤ 32), mais p04↔p05 est à 28 sur 32.
- **Fond blanc** : 4 coins 12 × 12 à 255 et alpha 255 partout, aux 30 positions intermédiaires (5 paires × 25/50/75 % × 2 modes).
- **Parcours inverse** (TouchDesigner contre TouchDesigner) : max 1 niveau, moyenne ≤ 0,0002 (OKLab et lumière linéaire, 25/50/75 %).
- **Parité GPU / référence CPU du projet** (sans mipmaps, refaite avec mon propre banc) : p03→p04 lin. 25 % : moyenne 0,0089, p99 1, max 1 ; p05→p04 OKLab 75 % : 0,0089 / 1 / 1 ; p04→p05 OKLab 50 % : 0,0079 / p99 1 / **max 75** (4 pixels > 2, 3 pixels > 16).
- **Animation** (1 100 trames relevées une à une) : pauses exactes de 0,617 à 0,633 s sur A et sur B (aiguillage 0 / 2), période 7,417 s à 1,10×, pas maximal 0,0081 par trame, aucun écart entre t et l'aiguillage. « Lecture » décochée : T reprend la position affichée (0,63179), l'image ne saute pas. Au démarrage, la rampe part du curseur (0,30 → 0,06 → B) : même comportement que le prototype (`base.a + (cycle − base.a)·k`), donc la première pause sur A après « Lecture » n'est pas exacte.
- **Performance** : 60 i/s ; Render TOP 0,33 ms GPU / 0,38 ms CPU par trame ; 5,3 % du budget de trame au total (MCP compris) ; changement de paire ≈ 31 ms en une fois (modèle 27–28 ms + Script SOP 2,7 ms) ; l'écran technique J0 ne cuit pas au repos.
- **Hygiène et confidentialité** : sous-COMP nommés, paramètres personnalisés sur les COMP, extensions (aucun `storage`), aucun opérateur verrouillé, chemins relatifs (seule exception : l'icône d'usine de la caméra, lue dans `app.samplesFolder`), Pass-Through. p01/p02, closed-mouth et teeth-smile n'apparaissent que dans le code qui les refuse et dans la note d'exclusion de `ATTRIBUTION.md` (projet et fichiers) ; aucune image ni aucun repère de ces portraits. `.toe` enregistré (`MakePuzzle.4.toe`, 28,6 Ko) relu par `toeexpand` : 0 coordonnée de repère sur 2 965 motifs (tous les repères et anneaux des 3 portraits, 2 décimales), aucun PNG, Script CHOP à 0 piste, aucune géométrie de Script SOP. Tests de fumée : 16/16.

### Ce qui ne tient pas, ou pas entièrement
- **Parité au seuil** : max 75 sur p04→p05 (seuil §8.2 : max ≤ 16 ; V20 : 11). Cause : triangles qui se recouvrent sur la joue tournée, sans test de profondeur.
- **Garde** : règle V20 seulement (replis ≤ 4 %). p03↔p05 est « non utilisable » et reste pourtant proposée et rendue (§4.8 : une paire refusée bloque le morph). p04↔p05 passe de justesse (replis 3,99 %). Garde canonique (seuils 0,5 % / 8 %) et décisions figées pour les 6 sens : absentes. Critère de sortie J2 « décisions de garde figées » non atteint.
- **Pose** : cadre 2D des coins des yeux (V20) ; Procrustes 3D pondéré (§4.9 étape 2) absent.
- **Écart avec la V20 en lumière linéaire** : 40,2–44,6 dB (p03→p04) et 47,3–49,7 dB (p04→p05). L'affirmation « > 99,5 % des écarts > 8 niveaux sont dans la bouche » ne vaut que pour p03→p04 (99,4–99,8 %). Sur p04→p05, la bouche en porte 0–0,2 % et la zone des yeux 41–53 % : la règle V20 des yeux (fiabilité de l'ouverture), que la spec garde par défaut, n'est pas portée. Le reste est sur les plis de la joue et sur la rangée de pixels du bord haut.
- **OKLab par défaut contre V20** : 24,9–32,5 dB, 14–26 % des pixels à plus de 8 niveaux. C'est voulu pour le rythme perceptif, mais c'est visible (voir défauts).
- **Non faits au J2** (déjà signalés par le constructeur) : tests pytest, Perform Mode sur l'accueil, écran du morph dans l'aperçu, .tox, Git.

### Défauts visibles (captures 768 natif regardées, recadrages ×2 et ×4)
1. p04↔p05 : coins de « tête fantôme » translucides hors du visage (sous la mâchoire à gauche, à droite de l'oreille), à bords polygonaux droits. En OKLab, ils sont plus sombres et montrent des mèches étirées, nettement plus visibles que dans la V20 ; en lumière linéaire, ils sont proches de la V20. La silhouette est prévue au J3.
2. Monture de lunettes en double exposition : en OKLab, à 50 %, elle paraît presque opaque et plus sombre qu'en lumière linéaire ou dans la V20.
3. Bouche (p03→p04, 50 %) : les dents de p03 apparaissent à travers les lèvres fermées de p04. La V20 garde l'intérieur, grâce aux poids de cavité.
4. Œil fermé (p04→p05, 50 %) : iris délavé, avec des stries verticales (bande de l'œil étirée) ; dans la V20, l'iris reste net.
5. Plis de la joue tournée sur p04→p05 (déjà connus).
- Aucune déchirure ni couture dans le maillage du visage, aucune UV fausse (continuité aux extrémités), aucun trou de couverture (fond et coins à 255).

### Corrections faites pendant la vérification
- Viewer éteint sur 8 DAT (règle H1 : `apercu/reperes_callbacks`, `superposition_info`, `superposition_pixel`, `superposition_compute`, `morph2d/maillage/maillage_sop_callbacks`, `materiau_info`, `materiau_pixel`, `materiau_vertex`). Le rapport J2 disait « viewers activés sauf sur les DAT », ce qui était faux pour ces 8 DAT. Rien n'a été supprimé.
- État d'origine rétabli (Paire p03_p04, T 0,5, OKLab, Mipmaps, Lecture active). Tests 16/16, 0 erreur. Projet enregistré par `safe_save` sous `MakePuzzle.4.toe` (`MakePuzzle.toe` mis à jour ; `MakePuzzle.3.toe` déplacé dans `Backup/` par TouchDesigner).

### Piège de mesure à retenir (pour les futurs tests)
Changer T puis lire `sortie.numpyArray()` dans le même script, même après `cook(force=True)`, peut rendre une image périmée : le Render TOP déjà cuit dans cette trame n'est pas recuit. Mesuré : à 0,99, 0,995, 0,999, 0,9995 et 0,9999, la même image (moyenne 0,699, max 43) a été relue cinq fois. Il faut au moins une trame entre le réglage et la lecture (`run(..., delayFrames=…)` ou `after_frames`). Avec ce décalage, la lecture est identique à une lecture différée (écart 0). Ce piège n'affecte pas l'animation normale.

### Captures de la vérification (locales, non publiées, crédits dans `data/ATTRIBUTION.md`)
`docs/captures/verif/` : `verif-<paire>-<oklab|lineaire>-tNNNN.png` (5 paires, 0 / 0,1 / 25 / 50 / 75 / 99,9 / 100 %), planches `verif-planche-*`, vues d'ensemble avec carte des écarts `verif-ensemble-*`, zooms `verif-zoom-*` et carte `verif-ecarts8-*`.

### Prochaines étapes conseillées
1. Bloquer p03↔p05 (ou demander à l'utilisateur) tant que la garde canonique n'existe pas.
2. Porter la règle V20 des yeux (défaut de la spec), puis la cavité de la bouche, chacune derrière un drapeau ; remesurer contre la V20 en lumière linéaire.
3. Test de profondeur 2D pour ramener la parité p04→p05 sous 16.
4. Silhouette (J3), et décider si la couverture tête/fond se mélange en lumière linéaire (spec §4.9 étape 4.1), pour éviter les zones fantômes sombres en OKLab.
5. Écrire les tests de rendu avec une trame de décalage entre réglage et lecture.

## 28/11/2026 — Jalon J1, partie « préparation » (cartes par portrait)

Périmètre de cette passe : les cartes de la spec §4.7.3 que le jalon J3 consommera (alpha, distance signée, couleurs prolongées, confiances cheveux et accessoires, bande basse OKLab), leur chargement dans TouchDesigner et leurs tests. Hors de cette passe : le calque lunettes construit (groupes rigides), les ouvertures bouche/yeux, les archives ZIP v1/v2.

### Fait
- **Modèle officiel** `selfie_multiclass_256x256` (float32/1, même URL que la V20 : storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/1/…), dans `morphing_td/models/` (ignoré par Git) : **SHA-256 `c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0`**, 16 371 837 octets.
- **Script reproductible** `scripts/prep/preparer_cartes.py` (venv du scratchpad, mediapipe 1.2.3, numpy, opencv ; rien d'installé dans TouchDesigner) :
  - entrées : recadrages 768² de l'import web (`crop-<clé>.png`), repères et topologie de `data/`, portrait préparé publié (`data/prepared-<clé>.png`) ;
  - détourage V20 porté à l'identique (`portrait-matte.mjs` et `prepareWhitePortrait`) : classes 1 + 3 + 5 ≥ 0,45, calotte anatomique orientée yeux–menton, ovale opaque, composantes 8-connexes au visage, validation 35 % / 98 %, adoucissement chamfer 2 px (float32 et arrondis `Uint8ClampedArray` reproduits), composition sur blanc ;
  - distance signée et couleurs prolongées : port exact de `matteSignedDistance` et `extendPortraitColors` du prototype « silhouette » (transformée de distance euclidienne exacte, push-pull à partir des seuls pixels α = 255) ;
  - bande basse : `lowBandPixels` du prototype « fondu » (OKLab, flou gaussien masqué par l'ovale en 3 boîtes, σ = 0,09 × distance interoculaire, à 256 px) ;
  - « réconciliation » de l'alpha avec le portrait publié (drapeau, actif par défaut) : sans objet ici (0 pixel à corriger) ;
  - refuse toute clé autre que open-laugh, brow-frown, closed-eyes (ou p03, p04, p05) ; p01/p02, closed-mouth et teeth-smile ne sont jamais ouverts ;
  - sorties dans `data/prep/<clé>/` (ignoré par Git : `data/prep/.gitignore`) : `alpha.png`, `distance.exr`, `couleurs.png`, `cheveux.png`, `accessoires.png`, `bande_basse.png`, `manifeste.json` (tailles, encodages, SHA-256 des cartes, du modèle et des entrées, mesures), plus l'index `data/prep/manifeste.json`.
- **TouchDesigner** (`/app/donnees`) :
  - page de paramètres « Cartes » : `Prep` (dossier, relatif), `Visagea`, `Visageb` (menus des 3 clés ; par défaut, expression qui suit la paire courante de `morph2d`) ; `parentshortcut` Donnees ;
  - sous-COMP `cartes` : 12 Movie File In TOP (`a_*`, `b_*` × alpha, distance, couleurs, cheveux, accessoires, bande_basse), chemins relatifs par expression, format fixé à la source (`mono16fixed`, `mono16float` pour la distance, `rgba8fixed`, `rgba16fixed`), décodage « best », espace couleur « passthrough », pas de prémultiplication ;
  - `DonneesExt` : `CARTES`, `CleCote(cote)`, `Carte(cote, nom)`, `Cartes(cote)`, `ManifesteCartes(cle)`, `RechargerCartes()`, `LireExrDemi(chemin)`.
- **Aperçu** (`/app/apercu`) : paramètres `Vue` (Repères J0 / Cartes J1, défaut Repères) et `Cotecartes` ; GLSL TOP `cartes_vue` (`scripts/glsl/cartes_vue.frag`) : quatre tuiles alpha | distance signée | cheveux | accessoires ; Switch TOP `vue` avant `ecran`. Capture locale : `docs/captures/j1-cartes-p04-brow-frown.png` (et `j1-bande-basse-p03-p04-p05.png`, contrôle hors TouchDesigner).
- **Tests de fumée** : 6 tests J1 ajoutés (manifestes et SHA-256 des 3 visages, paire courante, formats et tailles des 12 TOP, relecture exacte, décodage sur blanc et distance → alpha, vue de l'aperçu).

### Mesures
- **Portrait publié reproduit au bit près** sur p03, p04, p05 : composition sur blanc de l'alpha recalculé = `prepared-<clé>.png` (0 pixel différent, écart max 0), **avant** toute réconciliation. L'inférence MediaPipe Python (XNNPACK) donne donc ici le même détourage que l'application web.
- Alpha : uniquement les valeurs de l'adoucissement V20 {0, 40, 111, 215, 254, 255} ; ovale à 255 sur 99,32 / 99,82 / 99,59 % de ses pixels (p03 / p04 / p05), 100 % à plus de 2 px de son bord ; coins 12 × 12 blancs et alpha 0.
- Méthode « head-segmentation » pour les 3 ; part de l'ovale en premier plan 0,990 / 0,998 / 0,991 ; couverture 0,511 / 0,544 / 0,483.
- **Distance → alpha** (spec : < 0,5 niveau) : float32 exact ; **demi-flottant (fichier livré) 0,016 niveau**, arrondi exact partout ; encodage 16 bits entier ±256 px du prototype : 0,637 niveau (non retenu).
- Couleurs prolongées composées avec l'alpha sur blanc = portrait publié (exact, 3 visages).
- Bande basse : σ = 6,17 / 6,16 / 4,91 px à 256 (rayon de boîte 6 / 6 / 4).
- Déterminisme : deux passages complets, 22 fichiers identiques (SHA-256). Durée ≈ 2,5 à 3 s par portrait, 8,6 s pour les trois.
- Dans TouchDesigner : relecture des 12 TOP = fichiers (écart 0 en 16 bits, en 8 bits et en demi-flottant) ; composition sur blanc depuis les TOP = PNG publié (écart 0, côtés A et B) ; alpha depuis la distance lue sur le GPU : 0,016 niveau. Vérifié aussi sur la paire p04_p05.
- Changement de paire : rechargement d'un côté ≈ 38 ms CPU (6 cartes). Au repos : 0 cuisson par trame.
- **Tests de fumée : 22/22** (453 ms). `td_get_errors` sur `/app` : 0 erreur, 0 avertissement.
- `.toe` enregistré (`MakePuzzle.5.toe`, 35 Ko) relu par `toeexpand` : aucune signature PNG ni EXR, seuls les chemins relatifs des cartes.

### Problèmes et décisions
- **Distance en demi-flottant (EXR) et non en PNG 16 bits entier.** La spec demande à la fois « 16 bits (±256 px) » et « alpha reconstruit à moins de 0,5 niveau » : en linéaire sur 16 bits entiers, le pas vaut 0,0078 px et l'écart atteint 0,64 niveau sur la pente de l'adoucissement. Le demi-flottant (§5.5 : données échantillonnées en 16 bits float) tient les deux : 0,016 niveau. opencv-python n'ayant pas d'écrivain EXR, le script écrit un EXR minimal (couche R, sans compression, 1,2 Mo), lu sans écart par le Movie File In TOP.
- **Autres cartes en 16 bits fixe** (`mono16fixed`, `rgba16fixed`) plutôt qu'en 16 bits flottant : filtrables, identiques au fichier, plus précises que le demi-flottant pour des valeurs bornées.
- **Masques MediaPipe à 768²** : la tâche de segmentation rééchantillonne elle-même sa sortie 256² à la taille de l'image (comme la V20 web, d'où un échantillonnage au pixel) ; cheveux et accessoires sont donc stockés à 768².
- **Bande basse** : réduction 768 → 256 par moyenne 3 × 3 (le prototype utilisait le rééchantillonnage « high » de Chrome, non reproductible) ; stockée en OKLab 16 bits fixe (le prototype la rangeait en sRGB 8 bits).
- **Paire des cartes** : `donnees` suit `morph2d.par.Paire` par expression (`parent.App.op('morph2d').Paire()[i]`). Provisoire : quand la session portera la paire, les deux COMP s'y lieront.
- **Haut de tête coupé par le cadre (C13)** : visible dans l'alpha et la distance (contour au bord haut, car le bord compte comme fond, comme dans la V20). Non modifié : décision produit (§4.7.5).
- Le script garde la « réconciliation » (choisir, parmi les valeurs V20, l'alpha qui redonne le pixel publié) pour une autre machine ou une autre version de MediaPipe ; elle n'a rien changé ici.

### Prochaines étapes
1. J3 : brancher ces cartes dans `morph2d` derrière des drapeaux (silhouette par distances interpolées et couleurs prolongées, deux bandes OKLab), puis calque lunettes construit à partir de `accessoires` (cœur 0,35, halo 0,05, groupes rigides).
2. Ouvertures bouche et yeux, règle V20 des yeux, garde canonique, pose 3D, test de profondeur (inchangé depuis J2).
3. Archives ZIP v1 (lecture stricte) et v2, avec tous les cas de refus (reste du J1).

## 28/11/2026 — Jalon J3, partie géométrie (profondeur, garde canonique, pose 3D, anneau par secteurs, démarrage)

Périmètre : géométrie du moteur `/app/morph2d`. La partie visuelle du J3 n'est pas dans cette passe : silhouette, deux bandes, cavité de la bouche, règle V20 des yeux, calque lunettes. Détail des mesures : `docs/qa/J3.md`.

### Fait
- **Modèle canonique officiel.**
  - `scripts/prep/extraire_modele_canonique.py` décode `geometry_pipeline_metadata_landmarks.binarypb` du fichier officiel `face_landmarker.task` (copié dans `models/`, ignoré par Git ; SHA-256 `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff`, celui de la spec §6.1).
  - Il écrit `data/canonical_face.json` : 468 sommets, 898 triangles, base Procrustes. Ce sont des données du modèle sous Apache-2.0, pas un visage ; le fichier est crédité dans `ATTRIBUTION.md`.
  - **Annexe A vérifiée** : 33 indices identiques, poids à 2,1e-7 près (float32).
- **Module pur `morph_geometrie.py`**. Chaque correctif est une option, éteinte par défaut dans le module ; les drapeaux de TouchDesigner portent les valeurs de la spec.
  - Pose rigide 3D (Procrustes pondéré, quaternion de Horn), trajet frontalisé avec slerp, profondeur des sommets et des anneaux.
  - Garde canonique (inversions canoniques, replis séparés de l'occultation, effondrements, cadres, texture non observée), décision, score et messages en français.
  - Anneau de tête mesuré sur l'alpha J1 (36 ou 72 rayons) et relâché par secteurs.
  - Rampe de démarrage `t_anime`.
  - La référence CPU `morph_reference.py` reçoit le test de profondeur et les mesures (plis, pixels d'une seule tête).
- **TouchDesigner** (`/app/morph2d`) :
  - page Drapeaux : `Pose`, `Profondeur`, `Gardecanonique`, `Secteurs` (activés), `Rayons` (36) ;
  - nouvelle page Garde : 4 seuils ;
  - GLSL MAT : attributs `Posea`/`Poseb` ; uniformes `uPoseA`/`uPoseB`/`uQuatA`/`uQuatB`/`uOptions` ; `depthtest`/`depthwriting` liés au drapeau ;
  - vertex shader `morph2d.vert` : trajet de pose (slerp dans le shader), profondeur, anneaux derrière l'ovale ;
  - Script SOP : 586 ou 694 points selon `Rayons`.
- **Blocage d'une paire refusée** : l'aiguillage montre la photo 1, t = 0, et le Statut affiche « Création bloquée : conserve la photo 1 et reprends uniquement le visage 2. » avec la raison. Le Statut donne aussi le statut de la paire, son score et l'avertissement de texture non observée.
- **Animation** : la phase ne compte qu'après la rampe ; la rampe mène exactement à A. La première pause sur A après « Lecture » est donc exacte.
- **`DonneesExt`** : `Canon()` et `Alpha8(cle, obligatoire)`. Si la carte J1 manque, l'anneau à 36 rayons reprend l'export de la V20, qui lui est identique.
- **Tests** : 7 tests J3, résultat **29/29**.
  - Modèle canonique officiel.
  - Décisions figées des 6 sens.
  - Blocage d'une paire refusée.
  - Extrémités du trajet de pose.
  - Profondeur du matériau.
  - Anneau mesuré égal à la V20, nombre de points.
  - Première pause exacte.

### Mesures (détail dans `docs/qa/J3.md`)
- **Plis sur la joue tournée** (référence CPU, 768 px, 25/50/75 %) : p04→p05 322/1 168/1 687 → **0/0/0** ; p05→p04 et p03→p05 de même → 0 ; p03→p04 64/33/21 → 0. C'est la profondeur qui les supprime, pas la pose.
- **Parité GPU/CPU** (sans mipmaps) : max **1**, p99 1, moyenne ≤ 0,0088, sur 4 sens × 3 positions. Configuration J2 : max 75. Seuil : 16.
- **Garde** :
  - le port reproduit etape0 à 1e-16 près ;
  - p03↔p04 : bonne, 99, sans avertissement ;
  - p03↔p05 : adaptée, 97, avertissement de texture non observée (1,3 %) ;
  - p04↔p05 : adaptée, 96, avertissement (0,72 %).
  C'est conforme au §4.8, dans les deux sens.
- **Pose** : égale au prototype visibilite-pose à 3,4e-6 px près ; résidus de 0,73 à 1,12 cm ; extrémités exactes.
- **Anneau** : le port à 36 rayons est égal à la V20 (1e-13 px). Pixels d'une seule tête (médiane de 10 à 90 %, mesure géométrique) :

| Paire | 36 d'un bloc (J2) | 36 par secteurs | 72 par secteurs |
| --- | --- | --- | --- |
| p03→p04 | 3,02 % | 2,66 % | 2,05 % |
| p04→p05 | 6,81 % | 6,36 % | 6,66 % |
| p03→p05 | 4,89 % | 4,24 % | 4,90 % |

  Le défaut est donc **36 par secteurs** : meilleur sur 2 paires sur 3, meilleure moyenne et meilleur pire cas.
- **Extrémités et continuité** : extrémités exactes octet pour octet. Continuité à 0,1 % : 0,382 / 25 (p04→p05) et 0,027 / 5 (p03→p04) ; à 99,9 % : 0,161 / 26 et 0,019 / 5.
- **Animation** : pause exacte sur A de 0,617 s juste après « Lecture », pause sur B de 0,650 s, pas maximal 0,0114.
- **Performance** : 60 i/s ; Render TOP 0,28 ms GPU et 0,10 ms CPU. Une fois par paire : construction de 24 à 148 ms, Script SOP 17,8 ms.
- **`.toe`** : 51 Ko, aucune donnée de visage. Deux coïncidences numériques, sans lien avec un visage, sont expliquées dans la QA.

### Problèmes et décisions
- **Statut « bonne »** : il est évalué avec les critères de l'annexe B, appliqués à la géométrie du Morphing complet. TouchDesigner n'a pas les anciens modes ni leur alignement. Même résultat que le prototype sur les 6 sens.
- **Profondeur des anneaux** : le décalage est de 0,25 × l'écart moyen des yeux de A et B, constant par paire (le prototype prenait l'écart courant). Seul l'ordre compte, et la parité CPU/GPU est exacte.
- **Rayons intermédiaires de l'anneau dense** : leur profondeur est la moyenne de leurs deux repères voisins sur l'ovale. C'est un choix : le prototype ne combinait pas 72 rayons et pose 3D.
- **Seuils de la garde non recalibrés** pour le trajet de pose : les décisions des 6 sens sont inchangées (texture non observée de p03→p05 : 1,25 → 1,3 %).
- **Fichiers réécrits par l'agent** (`MorphExt.py`, `DonneesExt.py`, `TestsExt.py`, `morph_geometrie.py`, `morph_reference.py`, shader, callbacks) : ils sont désormais en LF sans BOM. TouchDesigner les a relus sans erreur. `.gitattributes` reste conseillé.
- **Les tests de fumée** prennent 0,7 à 0,8 s, car ils reconstruisent 6 modèles pour figer les décisions.

### Prochaines étapes
1. Partie visuelle du J3, chacune derrière son drapeau :
   - silhouette (distances interpolées, couleurs prolongées, composite sur blanc en dernier), contre les zones de « tête fantôme » encore visibles ;
   - deux bandes OKLab ;
   - cavité de la bouche (variante a) ;
   - règle V20 des yeux ;
   - calque lunettes.
   Remesurer ensuite les pixels d'une seule tête sur images rendues, pour trancher 36 ou 72 rayons avec la silhouette.
2. Visibilité par source en 2D (`FIX_SOURCE_VISIBILITY_2D`), convergente vers t près des extrémités. Elle n'est pas faite.
3. Demander à l'utilisateur (§10 q12 et q14) : avertissement de texture non observée à 0,5 %, 36 ou 72 rayons.

## 28/11/2026 — Jalon J7, partie 1 (direct : repères du visage filmé, calés sur l'image)

Demande de l'utilisateur : remplacer en direct le visage A (la personne devant la caméra du Mac) par A′ puis A″ (A‴ en option). Cette partie livre la chaîne des repères en direct ; la retouche R2 « sûr » viendra par-dessus (partie 2). Détail : `docs/qa/J7-direct.md`. **La caméra n'a jamais été activée** : tout a été développé et mesuré avec la source TEST (p03, p04, p05).

### Fait
- **Worker** `morphing_td/worker/` : `worker.py` (WebSocket 127.0.0.1, jeton par l'environnement, MediaPipe 1.2.3 FaceLandmarker en mode VIDEO, modèle officiel `face_landmarker.task` float16/1 vérifié par SHA-256 au démarrage et contre l'URL de Google, 478 repères + 52 blendshapes + matrice + numéro d'image, « la plus récente gagne », santé, arrêt propre, arrêt si TouchDesigner disparaît, rien sur le disque), `PROTOCOLE.md`, `requirements.txt` (21 paquets figés avec empreintes), `modeles.json`, `telecharger_modeles.py`, `test_worker.py`, venv Python 3.12 `worker/.venv` (ignoré par Git).
- **`/app/consentement`** (`ConsentExt`) : cases de la spec §4.3, retrait, texte complet ; propriété de séance fausse au chargement.
- **`/app/capture`** (`CaptureExt`) : Source Test | Caméra, Portrait, « Activer la caméra » ; source TEST = portrait public animé par un mouvement exact par trame, avec marqueur de trame ; Video Device In TOP `camera` à `active` en expression (Source = Caméra ET Active ET consentement de la séance), constante de repli `off` ; carré 768, réduction 384 pour l'analyse.
- **`/app/worker_ia`** (`WorkerExt`) : lancement `Popen` (posix_spawn), WebSocket DAT client, envoi JPEG ≤ 30 Hz, réception binaire, ping, chien de garde, arrêt à la fermeture et à la réinitialisation de l'extension.
- **`/app/reperes_direct`** (`ReperesExt`) : repères bruts et lissés (One-Euro), blendshapes, matrice ; Cache TOP `memoire` calée sur l'image des repères ; Script CHOP `points` → instances → `vue_technique`.
- **Sauvegarde** : `AppExt.AvantSauvegarde` étendue (cases à 0 dans le fichier, table du WebSocket vidée, Script CHOP sans repère), `Demarrage()` (onStart) et `Fermeture()` (onExit) ; Execute DAT `cycle_de_vie` : start et exit activés.
- **Tests de fumée : 35/35** (6 tests J7). `td_get_errors` sur `/app` : 0 erreur, 0 avertissement.

### Mesures (source TEST, 384 px, 30 Hz)
- Worker seul : calcul p50 7,8 ms / p95 10,3 ms ; écart aux repères figés (première image, 768) 0,4–2,1 px sur le recadrage d'origine, 2,1–3,6 px sur le portrait préparé ; refus du mauvais jeton, écoute 127.0.0.1 seulement, aucun fichier écrit, arrêts en 0,12 à 1,04 s.
- Dans TouchDesigner : 30,0 résultats/s, latence de bout en bout p50 16,8–19,9 ms (**1 à 2 trames**) ; calage Cache TOP exact sur 240/240 trames ; écart à la vérité (brut, calé, en mouvement, p50) 2,9 / 3,8 / 5,5 px (p03 / p04 / p05), non calé + 0,5 à 1,3 px ; 60 i/s, intervalle max 17,9 ms ; envoi `saveByteArray` 3,3–6,6 ms sur le fil principal (une trame sur deux) ; redémarrage par le chien de garde : prêt en 750 ms.
- `.toe` (`MakePuzzle.7.toe`, 68 Ko) relu par `toeexpand` : aucun repère (Script CHOP à 1 point hors champ), table du WebSocket vide, cases à 0, caméra en expression.

### Problèmes et décisions
- Une expression qui appelle une méthode n'est réévaluée que si une dépendance visible change : l'index de la Cache TOP reçoit `absTime.frame` en argument (sans cela, image en avance de 3–4 trames, mesuré).
- `int(par)` sur un menu donne l'index ; une Null TOP ignore la résolution personnalisée (réduction par une Resolution TOP).
- Lissage One-Euro : sur la source TEST, sans bruit, il ajoute 0,1–0,6 px de retard ; son réglage se fera sur une vraie caméra.
- Le worker démarre à la demande (case « Worker actif » ou bouton Démarrer), pas à l'ouverture.

### Prochaines étapes
1. Partie 2 : R2 « sûr » en GLSL sur l'image calée (A′ s = 1, A″ s = 2, A‴ s = 3 saturé), étiquette « Image modifiée par IA ».
2. Envoi par lecture différée (`numpyArray(delayed=True)`) pour descendre sous 1 ms sur le fil principal.
3. Essai par l'utilisateur avec sa caméra (protocole dans `docs/qa/J7-direct.md`), réglage du lissage.

## 28/11/2026 — Jalon J7, partie 2 (direct : remplacement de A par A′ puis A″, A‴ en option)

Demande de l'utilisateur : remplacer en direct le visage A (la personne devant la caméra du Mac) par A′ puis A″ (A‴ en option). Recette R2 « sûr » (spec §4.13, annexe E.4) sur le GPU, appliquée à chaque image calée sur ses repères. Détail : `docs/qa/J7-direct.md` (partie 2). **La caméra n'a jamais été activée** : tout a été développé et mesuré avec la source TEST (p03, p04, p05).

### Fait
- **`/app/mode2_embellir`** (`Mode2Ext`, raccourci `Embellir`) :
  - chaîne GPU de gauche à droite : `entree` (image calée de `reperes_direct/memoire`) → `masques` (peau, blanc de l'œil, iris, par distance signée aux contours des repères puis Φ(d/σ), équivalent du flou gaussien de la recette) → `lab` (CIELab flottant) → `lab_reduit` (moyenne 2 × 2) → `flou_h` / `flou_v` (σ2 = 5,5 k et σ3 = 22 k, k = W/400, à demi-résolution) → `iris_moyenne` (réduction parallèle 2 × 64) → `retouche` (séparation de fréquences à seuillage doux, teint sans éclaircir, plancher de chroma par pixel, sclère et iris) → `deformation` (6 bosses gaussiennes, Lanczos-3) → `aiguillage` (s = 0 ou pas de visage : entrée exacte) → `rendu` (sans étiquette, jamais en miroir) → `miroir` (affichage, caméra seulement) → étiquette → `sortie` ;
  - Script CHOP `points` (478 repères, y vers le haut), `reglages` (force, gains, portes des yeux, W, σ, boîte), `bosses` (12 échantillons) : zéros pendant l'enregistrement ;
  - paramètres : page Mode 2 (`Lecture`, `Force`, `Etapes` A′ / A″ / A‴ défaut A″, `Vitesse`, `Transition`, `Pause`, `Retour`, `Miroir`) ; page Retouche (`Peau`, `Teint`, `Yeux`, `Detente`, `Sourcils` éteint, `Plancher`, `Coring`, `Chroma`, `Lissagegains`, `Seuildeplacement`, `Rayonmax`, `Reduction`) ;
  - cycle animé A → A′ → A″ (→ A‴) → retour à A, pause exacte sur chaque étape, reprise sans saut (`suivi_lecture`) ;
  - étiquette « Image modifiée par IA » + ligne d'étape (« A′ · retouche légère (peau, yeux, détente) · non réelle »), visible dès que s > 0 et en permanence pendant l'animation (§4.16).
- **Module pur** `scripts/lib/embellir_direct.py` (cycle, gains saturants g(s) = G·(1 − (1 − k1/G)^s), bosses, champ, contrôle des interdits, étiquette), partagé par l'extension et les tests.
- **`/app/ecran_direct`** (`EcranDirectExt`, raccourci `Ecran`) : écran de présentation 1280 × 720, image plein cadre et ligne d'état (étape, visage suivi, i/s, worker, source) ; paramètre `Vue` (Direct, Repères en direct, Écran technique J0/J1). Cible de la fenêtre Perform (`/perform` → `app/ecran_direct`).
- `ReperesExt.Fige()` retient aussi les blendshapes de l'image affichée (`BlendshapesAffiches`).
- **Tests de fumée : 42/42** (7 nouveaux : structure du mode 2, s = 0 exact, cycle et saturation, étiquette, interdits yeux/mâchoire à s = 3, sauvegarde sans visage, cible Perform). `td_get_errors` sur `/app` : 0 erreur.
- Projet enregistré par `safe_save` : `MakePuzzle.8.toe` (92 Ko), relu par `toeexpand` : Script CHOP du mode 2 à zéro, aucun verrou, aucune image ; puis `MakePuzzle.9.toe` (étiquette « aucun visage suivi · image réelle » quand aucun visage n'est suivi).

### Mesures (source TEST, captures natives 768, `docs/captures/direct/`, locales)
- **s = 0** : sortie identique à l'entrée au bit près (3 portraits, 2 séries) ; **hors du visage** : 0 pixel modifié, à toutes les forces.
- **Identité** (glintr100, hors produit) cos(A′, A) / cos(A″, A) / cos(A‴, A) : p03 0,997 / 0,994 / 0,993 ; p04 0,980 / 0,965 / 0,957 ; p05 0,987 / 0,978 / 0,974 (budget ≥ 0,95).
- **Teint** (retouche seule, masque peau) : ΔL* de −0,07 à −0,40 (aucun éclaircissement, |ΔL*| ≤ 0,5) ; ΔC* de −0,07 à −0,17 (≥ −1).
- **Texture** (énergie fine < σ1, rapport à A, masque peau) : 0,97 à 0,99 (retouche seule) ; bande moyenne des joues 0,65 à 0,98 (saturante).
- **Déformation** : 5,4 / 7,9 / 8,9 px au plus (p04, A′ / A″ / A‴), 0 sur p03 (rit déjà) ; yeux 0,000 px de dilatation, mâchoire ≤ 0,014 px rentrée ; monture de p04 : 0,62 / 0,89 / 1,01 px (recette d'origine : 1,68 / 2,43 / 2,76).
- **Performance** (600 trames, cycle animé, source en mouvement, worker actif) : 60,0 i/s ; intervalle p50 16,6 ms, p95 20,3 ms, max 21 ms ; GPU du mode 2 p50 3,1 ms, p95 5,9 ms ; Python 0,29 ms.

### Problèmes et décisions
- Écarts à la recette, chacun mesuré : bosse des pommettes à portée courte vers le haut (0,035 W) pour ne pas cintrer une monture ni soulever la paupière ; sourcils en option, éteints par défaut, à portée courte vers le bas (0,02 W) — à 0,06 W ils ouvraient l'œil de 0,38 px à s = 3 (test) ; déplacement éteint au bord de l'ovale (silhouette et fond exacts) ; rééchantillonnage Lanczos-3 (grain des joues 0,90 au lieu de 0,65 en bicubique) ; grands flous à demi-résolution (60 i/s au lieu de 32).
- « Plus heureux » : faible bouche fermée, présenté comme « détente » ; « plus jeune » : texture seulement (R2 ne rajeunit pas les traits). Non validé visuellement par des personnes (§8.3).
- Non fait : comparaison s = 2 depuis A contre R2(R2(A)) (§4.13) ; âge déclaré obligatoire du Mode 2 (§4.3) ; marquage des exports ; essai sur un vrai visage (caméra jamais activée).

### Prochaines étapes
1. Essai par l'utilisateur avec sa caméra (protocole dans `docs/qa/J7-direct.md`).
2. Âge déclaré dans le consentement du Mode 2 ; comparaison s = 2 / R2(R2(A)) ; validation par plusieurs personnes.
3. Envoi au worker par lecture différée ; externaliser `mode2_embellir` et `ecran_direct` en .tox.

## 28/11/2026 — Vérification mode 2 en direct (adverse)

Vérification indépendante de J7 (parties 1 et 2) et rapide de J1/J3, source TEST seulement (p03, p04, p05 en mouvement). **La caméra n'a jamais été activée** ; aucune image ni aucun repère d'un visage privé n'a été lu. Détail et chiffres : `docs/qa/J7-direct.md`, section « Vérification adverse ».

### Ce qui tient (mesuré)
- Confidentialité : caméra en expression liée au consentement de la séance (évaluée à faux), worker sur `127.0.0.1` seulement, aucun fichier écrit (worker, TouchDesigner, TMPDIR), arrêts propres (shutdown, SIGTERM, parent disparu en 0,11 s), `.toe` enregistré worker actif relu par `toeexpand` sans aucune donnée de visage, aucun p01/p02.
- Mode 2 : s = 0 exact au bit près en mouvement (3/3) ; ΔL* peau −0,06 à −0,45 (aucun éclaircissement), ΔC* ≥ −0,19 ; texture fine 0,96–0,99 ; déformation max 8,6 px (p04, A‴), yeux et mâchoire 0,00 px ; identité SFace ≥ 0,982, glintr100 ≥ 0,954 ; aucun NaN ni erreur aux limites des paramètres ; 60 i/s.
- J1/J3 : tests de fumée verts ; extrémités du morph exactes octet pour octet (RGBA) sur p03→p04 et p04→p05 (T = 0 et 1) ; plis p04→p05 (référence CPU, 25/50/75 %) : 322/1 168/1 687 en configuration J2, **0/0/0** avec pose + profondeur (défaut).

### Corrigé pendant la vérification
1. Calage de la Cache TOP faux d'une image quand une trame saute (6 % des trames avec le mode 2) → historique des trames calculées dans `ReperesExt` ; 580/580 ensuite.
2. Repères périmés gardés « présents » pendant un redémarrage du worker (44 trames, 20,8 px d'écart) → au-delà de 15 trames sans résultat, image exacte et étiquette « aucun visage suivi ».
3. « Worker actif » enregistré à 1 si l'on sauvegarde pendant une séance → écrit à 0, sans arrêter le worker.
4. Coupures du filtre One-Euro non bornées (0 figeait les repères ou levait ZeroDivisionError) → bornes ≥ 0,05 Hz ; qualité JPEG bornée.
5. Tests de fumée : **43/43** (1 nouveau, 1 étendu). Doc utilisateur complétée (fenêtre d'autorisation macOS, sens de l'étiquette, format de la caméra, arrêt).
6. Projet enregistré par `safe_save` worker actif : `MakePuzzle.11.toe` (93 Ko), relu par `toeexpand` : « Worker actif », cases de consentement et « Activer la caméra » à 0, Script CHOP à zéro, aucune image ni aucun tableau de nombres hors du code ; le worker a continué pendant l'enregistrement, puis a été arrêté.

### Reste ouvert
- Essai sur un vrai visage (protocole de `docs/qa/J7-direct.md`), format de la caméra (1280 × 720 en Non-Commercial) non réglé.
- Deux personnes dans le cadre : une seule est retouchée. Visage qui sort du cadre : quelques trames isolées aux repères faux (jusqu'à 436 px).
- « A″ » rendu « A" » par la police de l'étiquette ; détente qui soulève toute la bouche ; non validé visuellement (§8.3).
- Âge déclaré (§4.3), comparaison s = 2 / R2(R2(A)), jugement en aveugle : inchangés.
