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
