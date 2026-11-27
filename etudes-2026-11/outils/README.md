# Outils des études de novembre 2026

Code source conservé des études du 26–27 novembre 2026 sur le morphing V20 et sur les modes génératifs. Il est
publié pour que le propriétaire du dépôt, ou un développeur ou une IA après lui, puisse **refaire les mesures** des
rapports. Il ne fait pas partie de l'application.

## L'essentiel

| Dossier | À quoi il sert | Prérequis | Point d'entrée |
|---|---|---|---|
| [`banc-rendu/`](banc-rendu/README.md) | rendre en PNG le **vrai moteur de morphing** (Surface 3D, Morphing complet 2D) sur les portraits publics, comparer deux versions du moteur, mesurer netteté, fantômes gris et à-coups | Node.js 22+, Chrome, Python 3 (numpy, OpenCV, Pillow) | `node banc-rendu/render.mjs --help` |
| [`generatif/`](generatif/README.md) | études génératives : changement de visage (Mode 1), embellissement A → A′ → A″ (Mode 2), « visage opposé », bancs de vitesse navigateur et CoreML | venv Python 3.12 (`generatif/requirements.txt`), modèles téléchargés à part, Node.js 22+ et Chrome pour le banc navigateur | [`generatif/README.md`](generatif/README.md) |

- **Rien de lourd ni de personnel n'est publié ici** : aucun poids de modèle, aucune image, aucune bibliothèque tierce,
  aucune sortie. Tout ce que les outils produisent ou téléchargent va dans `work/` à la racine du dépôt, un dossier
  déjà ignoré par le `.gitignore` du dépôt. Le fichier [`.gitignore`](.gitignore) de ce dossier ajoute une seconde
  protection.
- **Chemins** : aucun chemin propre à une machine. Les outils trouvent la racine du dépôt en remontant jusqu'au
  dossier `Taquin deux visages interpolés` ; chaque emplacement se règle par une option ou une variable
  d'environnement (tableaux dans les deux README).
- **Portraits** : les études génératives n'ont utilisé que p03, p04 et p05 (anonymes, licences CC). p01 et p02,
  portraits officiels de personnalités politiques, ont été exclus de tout essai génératif, et les scripts d'étude
  génératifs, qui désignent les portraits par leur nom, refusent de les charger. L'outil générique
  `generatif/lib/faceswap.py` accepte n'importe quel fichier image : la règle reste alors à la charge de l'utilisateur.
- **Licences et droit** : les modèles génératifs sont pour la plupart réservés à la recherche non commerciale, sans
  texte de licence ou visés par un brevet (FRAN). Lire [`generatif/MODELES.md`](generatif/MODELES.md) avant tout
  téléchargement, et le rapport [07](../07-faisabilite-licences-droit.md) avant tout projet de diffusion.
- **Vérifié lors de la publication** : chaque fichier compile (`py_compile`, `node --check`), et les principaux
  scripts ont été relancés sur la copie locale de V20. Ils reproduisent les images et les chiffres de l'étude au pixel
  près (détail : [banc-rendu](banc-rendu/README.md#vérifications-faites-lors-de-la-publication-27112026),
  [generatif](generatif/README.md#ce-qui-a-été-vérifié-lors-de-la-publication-27112026)).

## Rapports liés

- [01 — Diagnostic du morphing V20](../01-diagnostic-morphing.md) : mesures faites avec `banc-rendu/`.
- [02 — Prototypes et vérifications](../02-prototypes-et-verifications.md) : branches de prototypes comparées avec `banc-rendu/`.
- [04 — Mode 1](../04-mode1-changement-de-visage.md), [05 — Mode 2](../05-mode2-embellissement.md),
  [06 — Visage opposé](../06-visage-oppose.md), [07 — Faisabilité, licences, droit](../07-faisabilite-licences-droit.md) :
  études faites avec `generatif/`.
