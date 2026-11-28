# Make puzzle of who you are — version TouchDesigner

Application de morphing de visages reconstruite dans TouchDesigner 2025.33230 (macOS, Apple Silicon), d'après le
cahier des charges [`etudes-2026-11/09-prompt-touchdesigner.md`](../etudes-2026-11/09-prompt-touchdesigner.md).
Le journal de bord détaillé est dans [`morphing_td/docs/PROGRESS.md`](morphing_td/docs/PROGRESS.md).

## État au 28 novembre 2026 : jalons J0 et J2

- **J0, socle.** Projet `/app` avec ses sous-COMP `donnees`, `morph2d`, `apercu` et `tests`, chacun avec ses
  paramètres personnalisés et une extension Python. Les données de test sont lues depuis `morphing_td/data/`, et l'écran
  technique montre deux portraits avec leurs repères MediaPipe dessinés par le GPU.
- **J2, moteur « Morphing complet » 2D.** Maillage MediaPipe porté du moteur web V20, déformation et mélange sur le GPU
  (OKLab par défaut, lumière linéaire en option), animation aller-retour avec des pauses sur A et sur B.

Mesures, revérifiées par un contrôle indépendant :

| Mesure | Résultat |
|---|---|
| Extrémités 0 % et 100 % | identiques au portrait préparé, octet pour octet, sur 5 paires orientées |
| Cadence | 60 images par seconde ; rendu 768² en 0,33 ms sur le GPU |
| Écart avec la V20 web (mode lumière linéaire) | 40 à 52 dB selon la paire et la position |
| Tests de fumée dans TouchDesigner | 16 sur 16 (`op('/app/tests').Lancer()` dans le Textport) |
| Données de visage dans le `.toe` | aucune : les images sont lues depuis les fichiers |

Limites connues (jalon J3, à venir) : la double exposition de la V20 est encore là (monture translucide, dents de A à
travers les lèvres de B, zones grises de « tête fantôme »), des plis apparaissent sur la joue tournée de p04 → p05, la
règle des yeux de la V20 et la garde canonique ne sont pas portées, et la pose 3D (Procrustes) manque.

## Ouvrir et tester

1. Ouvrir `MakePuzzle.toe` avec TouchDesigner **2025.33230** (ne pas changer de build).
2. Dans le réseau `/app/morph2d`, le Null `sortie` montre le morph. Clic droit puis « View… » pour l'agrandir.
3. Paramètres du COMP `morph2d`, page Morph : « Lecture », « Mélange T » (0 = A exact, 1 = B exact), « Paire »
   (6 paires orientées entre p03, p04 et p05), « Vitesse ». Page Drapeaux : « Mélange OKLab », « Mipmaps ».

## Données

- `morphing_td/data/` contient uniquement les trois portraits anonymes p03, p04 et p05, déjà publiés par ce dépôt
  (copies identiques de `Taquin deux visages interpolés/qa/internet-five/results/prepared-*.png`), leurs repères, la
  topologie MediaPipe (Apache-2.0, voir `mediapipe-LICENSE.txt`) et leurs crédits (`ATTRIBUTION.md`).
- Les portraits p01 et p02, photos officielles de personnalités politiques, ne sont jamais utilisés.
- Les captures des rendus restent en local (`morphing_td/docs/captures/`, ignoré par Git) : aucun rendu de visage
  n'est publié sans l'accord du propriétaire.
