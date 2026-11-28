# Données de test : crédits et licences

Ce dossier contient **uniquement** les trois portraits anonymes autorisés du banc « internet-five » (spécification §8.1) : p03, p04 et p05. Les portraits p01 et p02 (portraits officiels de personnalités politiques) et leurs entrées `closed-mouth` et `teeth-smile` sont exclus : ils ne sont ni copiés, ni chargés, ni référencés.

Sources consultées le 21 octobre 2026 par le banc d'essai de l'application web V20. Ce jeu sert à examiner le morphing entre personnes différentes et plusieurs configurations visibles de la bouche, des paupières et des sourcils. Il n'attribue aucun état psychologique aux personnes photographiées. Aucun soutien au programme, aucune participation au développement et aucune approbation du résultat par les personnes photographiées ou les auteurs n'est suggéré.

| Clé | Banc | Fichier de ce dossier | Titre original et page source | Crédit | Licence de la photographie originale |
| --- | --- | --- | --- | --- | --- |
| `open-laugh` | p03 | `prepared-open-laugh.png` | [Laughing woman.jpg](https://commons.wikimedia.org/wiki/File:Laughing_woman.jpg) | Basile Morin | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `brow-frown` | p04 | `prepared-brow-frown.png` | [Frown.JPG](https://commons.wikimedia.org/wiki/File:Frown.JPG) | Richard Kelly | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `closed-eyes` | p05 | `prepared-closed-eyes.png` | [A woman with a look of disgust.jpg](https://commons.wikimedia.org/wiki/File:A_woman_with_a_look_of_disgust.jpg) | David Shankbone | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |

SHA-256 des fichiers de test d'origine (`p03.jpg`, `p04.jpg`, `p05.jpg` du dépôt) :
- p03 : `9924d9ea98219e9c564e9946818a393894c384412c64fc57415046a6b5562328`
- p04 : `69c9ed9f5380cfbb8420583952f4c88e9432a39d4f9c76f7e9becea3724c8d44`
- p05 : `337e2eb304761c6684ca9a45d3144ae8fd49e3e52e054f31965cbe7a22ff9ae5`

## Transformations

Les images `prepared-*.png` sont des adaptations des photographies originales : redimensionnement (côté maximal 1400), recadrage carré centré sur le visage, mise à 768 × 768, détourage de la tête et des cheveux sur fond blanc par l'import de l'application web V20. Les fichiers de ce dossier sont des copies octet pour octet de ces images préparées (empreintes dans `landmarks.json`).

`landmarks.json` contient les 478 repères MediaPipe détectés par cette même application sur ces images, convertis en pixels de l'image préparée, ainsi que l'anneau de tête (36 points) et les 52 scores de blendshapes de l'import. Ce sont des estimations géométriques, pas des mesures métriques.

## Licences

- Une adaptation d'une source CC BY-SA 4.0 (p03, p04) se diffuse sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), avec ces crédits et l'indication des transformations ci-dessus. L'original de David Shankbone (p05) reste sous [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- Toute image dérivée (rendu de morphing, planche, capture) reproduit ces crédits à l'identique.
- **Par défaut, rien n'est publié.** Ces fichiers et leurs dérivés restent locaux ; toute publication, même dans le dépôt, demande l'accord explicite de l'utilisateur, avec l'étiquette et les crédits.
- La licence de ces images est distincte de la licence du code du programme.

## Topologie MediaPipe

`topology.json` reprend les constantes numériques de tessellation et d'ovale de `@mediapipe/tasks-vision` 0.10.35 (The MediaPipe Authors / Google, [Apache-2.0](mediapipe-LICENSE.txt), https://github.com/google-ai-edge/mediapipe), extraites par le banc V20 sans code exécutable, ainsi que des listes d'indices du moteur V20 et de l'annexe A de la spécification.

## Modèle canonique MediaPipe

`canonical_face.json` contient le modèle canonique du visage de MediaPipe (468 sommets en centimètres, 898 triangles au bobinage cohérent, et la base Procrustes de 33 repères pondérés), extrait sans modification numérique du fichier officiel `face_landmarker.task` (float16/1, SHA-256 `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff`, membre `geometry_pipeline_metadata_landmarks.binarypb`) par `scripts/prep/extraire_modele_canonique.py`. Données du modèle de The MediaPipe Authors / Google, [Apache-2.0](mediapipe-LICENSE.txt). Ce n'est pas une donnée de visage : il ne décrit aucune personne photographiée. Il sert au trajet de pose 3D (Procrustes) et à la garde canonique (bobinage).
