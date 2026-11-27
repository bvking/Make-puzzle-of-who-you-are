# Prompt de développement — « Make puzzle of who you are » dans TouchDesigner (MacBook Pro M3)

Version du 27/11/2026, relue et corrigée le 28/11/2026 (journal en fin de document). Ce document s'adresse à une IA de développement. Il se suffit à lui-même. La langue de travail, de l'interface et des rapports est le français.

---

## 0. Comment utiliser ce document

- Tu y trouves tout ce qu'il faut pour travailler : la mission, l'état des connaissances (mesures vérifiées), la spécification, l'architecture cible, les règles légales et éthiques, la recette, les jalons et les questions ouvertes.
- Le dépôt GitHub public de l'application web, « Make-puzzle-of-who-you-are », a deux rôles. L'utilisateur te donne son lien ou une copie.
  - Il sert de **référence de comportement** pour l'interface.
  - Il fournit les **seules données de test autorisées** (§8.1).
  - Il n'est pas une référence de qualité visuelle : ses défauts sont mesurés au §2.3.
  - Branche de référence : `feat/adaptive-chin-transition-20261014` (V20, commit `6dc9278` du 21/10/2026). C'était la branche la plus récente du dépôt au moment des études ; l'utilisateur peut en indiquer une autre.
  - Les prototypes vérifiés (§2.4) ne sont **pas** dans le dépôt. Leurs formules utiles sont recopiées dans ce document (§4.9 et annexes A, B et E).
- Étiquettes utilisées dans ce document :
  - [EXISTANT] : comportement constaté dans la V20, à conserver ;
  - [À CORRIGER] : défaut mesuré, à ne pas reproduire ;
  - [NOUVEAU] : exigence qui vient des décisions de l'utilisateur ou d'études vérifiées ;
  - [À VÉRIFIER] : information non confirmée. Vérifie-la avant de t'y appuyer, puis rapporte ce que tu as trouvé.
- Force des consignes :
  - « doit » : obligatoire ;
  - « devrait » : recommandé ; tout écart est justifié dans le rapport ;
  - « peut » : à ton choix.
- Les seuils cités viennent du code V20 ou de mesures. Ce sont des points de départ réglables : expose-les comme paramètres, ne les code pas en dur.
- Si une décision produit manque, ne tranche pas seul :
  - applique la valeur par défaut la plus prudente ;
  - place-la derrière un réglage ;
  - note-la dans le journal ;
  - pose la question (§10).
- Ne remplace jamais discrètement l'objectif par un cas plus facile, par exemple des poses ou des expressions presque identiques.

### 0.1 L'essentiel, si ton contexte est limité

1. Lis §1.5 (interdits), §4.9 (moteur), §5 (architecture), §7 (droit), §8.1 (données de test) et §9 (jalons) avant d'écrire du code.
2. Données de test : p03, p04 et p05 seulement. Jamais p01 ni p02.
3. Aucune caméra ni aucun import avant le consentement. Aucun visage hors de l'ordinateur, y compris vers toi-même : pas de capture d'écran, de lecture de fichier ni de sortie de commande qui contienne un visage privé ou ses repères (§5.7).
4. Aucune donnée de visage dans le .toe, les .tox, Git, les journaux ou les rapports.
5. Extrémités exactes (0 % = A préparé, 100 % = B préparé) et fond blanc exact, vérifiés par des tests d'égalité stricte.
6. Une seule équation de mélange, partagée par le rendu GPU et le rendu CPU de référence ; chaque correctif derrière un drapeau.
7. Étiquette « Image modifiée par IA » sur toute image transformée, et marquage des exports.
8. Ni FairFace, ni genderage, ni InsightFace, ni HyperSwap dans le produit ; FRAN seulement en option, après la décision de l'utilisateur (§10.A).
9. Les chiffres « à atteindre » viennent d'un banc qui contenait p01 et p02 : compare-toi aux valeurs par paire autorisée du §8.3.
10. Ne dis jamais « validé visuellement » sans le protocole du §8.3.

---

## 1. Rôle et mission

### 1.1 Ton rôle

Tu redéveloppes **toute** l'application « Make puzzle of who you are » dans **TouchDesigner**. Elle tourne sur le MacBook Pro de l'utilisateur : puce Apple M3 (M3 Pro d'après l'inventaire local), 18 Go de mémoire unifiée, macOS 26.
- Tu conçois, codes, testes et documentes.
- Tu rends compte à chaque jalon (§9).
- Tu travailles en local et ne modifies rien d'autre que ton propre projet.
- Tu ne publies rien sans l'accord explicite de l'utilisateur.
  - Pousser ton code sur la branche convenue avec lui (§9.2, §10 question 17) est attendu : l'utilisateur veut être prévenu dès que c'est poussé. Ce code ne contient aucune donnée de visage ni aucun poids de modèle.
  - Le dépôt est public : publier des images, des rendus, des archives ou des repères, ou fusionner dans `main`, demande toujours son accord explicite (§5.8).

### 1.2 Pour qui

- L'utilisateur, porteur du projet, francophone. C'est lui qui prend les décisions produit.
- Les personnes dont le visage est capté : des adultes qui ont donné leur accord et doivent comprendre ce que l'on fait de leur image.

### 1.3 Ce que l'application doit faire

1. **Deux visages (A → B)** [EXISTANT, à améliorer] :
   - capter deux visages, à la caméra ou par photos importées, avec des contrôles de qualité et de pose ;
   - les détourer sur un fond blanc commun ;
   - calculer une transformation progressive de A (0 %) vers B (100 %) ;
   - l'animer et la diagnostiquer.
2. **Mode 1 · visage contraire** [NOUVEAU] :
   - à partir du seul visage A capté, fabriquer B, une « autre version » de A ;
   - par défaut, B est l'**expression contraire**, avec la même personne ;
   - montrer la transformation progressive A → B.
3. **Mode 2 · A → A′ → A″** [NOUVEAU] :
   - A′ = A un peu embelli, un peu plus jeune et plus détendu ;
   - A″ prolonge A′ dans la même direction, mais est calculé depuis A ;
   - montrer la progression A → A′ → A″.
4. **Taquin** [EXISTANT] : découper l'image choisie en un taquin 4 × 4 à reconstituer.
5. **Consentement, étiquetage, export privé, effacement** [NOUVEAU], dans tous les parcours.

### 1.4 Critères de succès (détail au §8)

- **S1 — Vie privée.**
  - Ni caméra ni import avant le consentement.
  - Tout le calcul se fait en local par défaut.
  - Aucune donnée de visage dans le .toe, le dépôt Git, les journaux ou les rapports publiés.
- **S2 — Contrat des extrémités.**
  - 0 % = portrait A préparé, exactement ; 100 % = portrait B préparé, exactement (écart nul sur les images canoniques).
  - Le fond reste blanc exact à toutes les positions.
- **S3 — Qualité mesurée.**
  - Sur les paires p03 à p05, retrouver au moins les gains vérifiés des prototypes, mesurés sur ces mêmes paires (valeurs par paire au §8.3), sans dégrader les extrémités.
  - Le rendu GPU concorde avec un rendu CPU de référence.
- **S4 — Modes 1 et 2.** Progressifs, sans saut, même personne, étiquetés, avec les garde-fous des §4.12, §4.13 et §7.
- **S5 — Taquin.** Conforme au §4.15 et toujours soluble.
- **S6 — Fluidité.** L'interface n'est jamais bloquée. Les budgets du §5.9 sont tenus, ou les écarts sont mesurés et expliqués.
- **S7 — Projet reproductible.** Composants externalisés sous Git, tests automatiques, installation documentée.
- **S8 — Honnêteté.**
  - Tu présentes séparément la stabilité géométrique et la qualité visuelle.
  - Tu ne déclares jamais une méthode « validée visuellement » sans avoir suivi le protocole du §8.3.

### 1.5 Interdits absolus (détail au §7)

- Aucune inférence d'origine ethnique : ni FairFace, ni autre classifieur d'origine.
- Aucun estimateur automatique d'âge ou de genre dans le produit.
- Aucun portrait de personnalité politique ou publique comme donnée de test : p01 et p02 du banc sont exclus.
- Aucun visage envoyé hors de l'ordinateur sans consentement explicite et sans le cadre RGPD complet.
- Aucune publication d'images, de captures, d'archives ou de repères privés.
- Aucun modèle non commercial dans le produit (InsightFace, HyperSwap…).
- Aucun changement d'identité, d'origine perçue ou de genre.
- Aucune anti-caricature, aucun éclaircissement de la peau, aucune retouche « beauté » stéréotypée.
- Aucun contenu intime ou sexuel : l'application ne traite que des portraits du visage.

---

## 2. Contexte

### 2.1 L'application actuelle (V20)

- **Technique.**
  - Application web statique : HTML et modules JavaScript, publiée par GitHub Pages.
  - MediaPipe Tasks Vision 0.10.35 tourne dans le navigateur.
  - Les 182 tests Node ne vérifient que des invariants.
- **Fichiers.** Le fichier principal est `Taquin deux visages interpolés/v15-multiview.html` (titre « Taquin V20 · Morphing complet entre deux visages »). Les modules `.mjs` voisins contiennent `multiview-core`, `full-face-morph`, `face-surface3d`, `portrait-matte`, `scan-archive`, `opening-visibility`, etc.
- **Trois écrans** : Captation, Morphing, Taquin.
- **Sept moteurs comparables** : Morphing complet (référence entre deux identités), Surface 3D (prototype), Expressions locales, Visage stabilisé, Triangles 2D, Triangles WebGL, Régions (collage artistique).
- **Page d'accueil du dépôt** : un volet artistique distinct en p5.js.
  - Des agents et des attracteurs révèlent une image par densité.
  - On peut capter 10 visages et afficher une mosaïque aléatoire.
  - Un préréglage relie ce volet au taquin.
- **Documents utiles du dépôt.**
  - `MORPHING_OBJECTIVE.md` : mission et critères de validation, toujours valables.
  - `MORPHING_METHODS.md` : méthodes. **Attention** : il décrit encore une régularisation MLS inopérante (C15).
  - `qa/*.md` : bilans V16 à V20. Les mesures contredisent certaines affirmations du README et du bilan V20 (C1, C8).

### 2.2 Pourquoi TouchDesigner

C'est la décision de l'utilisateur.

**Ce que la plateforme apporte :**
- rendu GPU temps réel (Vulkan → MoltenVK → Metal) ;
- composition par nœuds ;
- interface et sortie plein écran ;
- exécution locale sur le Mac ;
- Python embarqué.

**Ce qu'elle coûte :**
- pas d'iPhone : TouchDesigner ne tourne que sous Windows et macOS 13 ou plus. L'iPhone ne peut servir que de caméra, de télécommande ou d'écran ;
- aucune fonction Nvidia sur Mac ;
- une accessibilité probablement limitée : les panneaux ne semblent pas lus par les lecteurs d'écran (à vérifier, §4.18) ;
- des contraintes de licence (§5.1).

### 2.3 Ce que le diagnostic a établi

Banc public : 5 portraits, 10 paires, 421 rendus.

**Verdict.** La géométrie des repères n'est **pas** le problème principal. Les extrémités 2D sont exactes, le trajet ne crée aucun repli, le parcours inverse est symétrique à 1/255 près et le mouvement n'a pas d'à-coup.

Ce qui empêche « A devient B naturellement », par ordre d'impact :
1. la tête hors de l'ovale n'a pas de représentation ;
2. un seul fondu t s'applique à toutes les textures ;
3. dents, iris, lunettes et frange sont étirés et fondus comme de la peau ;
4. aucune source n'est pondérée par sa visibilité ;
5. la garde mesure la pose des photos, pas le morphing.

Les 15 causes racines, à ne pas reproduire :

| Cause | Constat mesuré | À faire |
|---|---|---|
| C1 (bloquant) — tête et silhouette sans représentation | L'alpha est aplati sur blanc avant le morph. À 25/50/75 %, 2,6 à 7,3 % de l'image n'est couverte que par une seule tête. Rideau gris des cheveux dès 10 %, halo jusqu'à 90 %. L'anneau de tête n'est jamais appliqué à 100 %. La 3D ne couvre que 51 à 61 % de la tête. | Garder l'alpha jusqu'au composite final ; distances signées ; anneau par secteurs (§4.9). |
| C2 — un seul fondu pour toutes les fréquences | Netteté du visage à 50 % ≈ 0,60 de celle des extrémités. 39 % des arêtes fortes n'ont pas de correspondant. Le contraste d'ombrage tombe à 0,73. | Fondu perceptif à deux bandes (§4.9). Un flot optique générique n'apporte rien. |
| C3 — bouche étirée au lieu d'être révélée | Les dents de B pèsent 68 % dès 5 % d'ouverture. « Fermeture éclair » de mini-dents entre 5 et 15 %. Fil blanc des dents de A jusqu'à 95 %. | Poids de cavité fondé sur l'ouverture absolue. |
| C4 — yeux, lunettes et frange traités comme de la peau | Poids de B dans un œil fermé : 0,43 et 0,21 à 50 %. Monture translucide de 10 à 90 %. Frange fantôme. | Calque rigide pour lunettes et piercings ; ouverture des yeux tirée d'eyeBlink ; calque frange désactivé. |
| C5 — pas de visibilité par source, pas de profondeur en 2D | 137 à 280 px de plis sur la joue tournée, à 384 px. En 3D, jusqu'à 8,8 % de texels cachés et 17,2 % de texels étirés. | Test de profondeur en 2D ; pondération par visibilité en 2D seulement. |
| C6 — la garde « replis » mesure l'occultation | 93 à 100 % de l'aire « retournée » vient de triangles vus de dos dans une photo. Les vraies inversions restent ≤ 0,015 %. | Garde canonique, plus un avertissement « texture non observée ». |
| C7 — mélange en lumière linéaire | Les cheveux noirs de A passent de L* 6,4 à 29 dès 5 % ; un fondu sRGB donnerait 11. | Rythme perceptif en OKLab. |
| C8 (bug) — cavité 3D décalée aux extrémités | Décalage de 5,3 et 11,5 px ; bouche à 25 dB. | Creuser la cavité le long de l'axe caméra et restituer l'anneau observé aux extrémités. |
| C9 — éclairages fondus tels quels | L'ombrage basse fréquence diffère de 11 à 26 L* RMS. Sur 4 paires, la lumière vient de côtés opposés. | Lumière commune en basse fréquence, sans jamais modifier une extrémité. Le fondu à deux bandes du prototype ne la réalise **pas** : il re-cadence l'éclairage sans l'harmoniser (vérifié). Rééclairage plus tard. |
| C10 — pose et expression non modélisées | Le repère a un tangage parasite de 13 à 26°. L'angle affiché vaut « −44° » pour ≈ 24° réels. Les matrices de pose sont stockées mais jamais lues. | Pose par la matrice MediaPipe ou par Procrustes ; réétalonner les seuils de capture. |
| C11 — présentation | L'animation va de 5 à 95 % : on ne voit jamais A ni B. La paire s'ouvre en argile. L'aperçu est limité à 384 px. | Aller-retour 0 → 100 → 0 avec pauses ; grand aperçu. |
| C12 — recette aveugle aux défauts dominants | Aucun essai sur iPhone des moteurs V17 à V20. Le banc 3D tourne en 192 px. La parité GPU/CPU a été perdue. | Banc complet (§8). |
| C13 — détourage | La calotte polygonale tranche cheveux et oreilles. Les portraits touchent le haut du cadre. | Décision produit : ajouter une marge changerait les extrémités. |
| C14 — rendu | Pas de mipmaps, UV en précision moyenne, facettes visibles en argile. | Mipmaps trilinéaires avec biais −0,5 ; haute précision ; bobinage canonique. |
| C15 — régularisation MLS inopérante | Intensité effective de 0,0003 à 0,175 au lieu de 0,35 ; déplacement ≤ 0,38 px. | Ne pas l'implémenter. |

### 2.4 Ce que les prototypes vérifiés apportent

Six prototypes ont été construits sur une copie du moteur web. Une revue adverse indépendante les a ensuite vérifiés. Tu dois reprendre leurs gains.

| Prototype | Verdict | Gain mesuré | Réserves |
|---|---|---|---|
| Étape 0 (C6, C8, C11, C14, C15) | fait | Garde canonique : 10 paires sur 10 acceptées, dont 3 avec avertissement. Extrémités 3D identiques au portrait préparé (20/20). MLS retirée (−11 ms par paire). Animation aller-retour avec 0,6 s de pause sur chaque extrémité. | La chute de netteté juste après 0 % en 3D n'est pas résolue. |
| Silhouette (C1) | fait | Pixels d'une seule tête : 5,10 → 2,93 %. Gris clair : 2,6 → 0,23 %. Halo : 7,5 → 0,008 %. Bord : 9,9 → 1,1 px. Extrémités identiques à l'octet près. | Pixels synthétisés non signalés ; haut de la tête coupé par le cadre ; paires « yeux fermés » presque pas améliorées (p04→p05 : 6,96 → 6,82 % de pixels d'une seule tête). |
| Visibilité et pose (C5, C10) | à intégrer avec réserves | Plis 2D : 66–564 px → 0. Écart entre les trajets 2D et 3D : 2,7–3,8 px → 0. Tangage du repère : 14–16° → 2–3° d'écart à la matrice MediaPipe selon le constructeur, **non vérifié** par la revue (matrices non recaptées). | En 3D, la pondération par visibilité crée des taches orange et une bascule de source entre 99 et 100 % : à éteindre. La complétion miroir n'apporte rien : à éteindre. La nouvelle mesure de pose change visiblement la capture : à traiter à part ; sa variante en faible perspective (x, y seuls) biaise le tangage de +7 à +17° sur des visages de face : utilise la pose 3D (avec z). |
| Fondu (C2, C7) | à intégrer avec réserves | Netteté à 50 % : 0,60 → 0,79 en 2D, 0,61 → 0,75 en 3D. Rideau gris des cheveux sombres : 9,9 → 3,4 (écart L* à 10 %). Régularité des pas : 1,59 → 1,11. | Les fantômes sombres sans correspondant deviennent plus contrastés. C9 reste non résolu : la bande basse est re-cadencée, pas harmonisée. Le calcul exige une précision haute. |
| Accessoires (C4) | à intégrer avec réserves | Monture absente puis présente (closed-mouth→brow-frown, paire avec p01) : visibilité 0,05/0,08/0,46/0,94/0,98, contre 0,10/0,20/0,40/0,62/0,80 avant. Sur p03→p04 : −0,02/0,06/0,24/0,49/0,73 → 0,00/−0,03/0,48/1,00/0,99. La monture reste rigide. | Calque frange à désactiver (couture sur le front, disques sombres). Il reste un fantôme pâle de monture entre 55 et 70 % (remplissage trop clair sous la monture). |
| Bouche et yeux (C3, C4) | à retravailler | Seule la variante « ouverture absolue » de la **bouche** est retenue. Elle supprime les mini-dents entre 5 et 15 % (closed-mouth→open-laugh, paire avec p01 : 35/78/117 px → 0/0/1) et le fil blanc entre 80 et 95 % (p03→p04 à 85/90/95 % : 117/61/29 px → 0), sans modifier aucune extrémité. | Rangées de dents rigides, bascule des incisives et transfert des paupières : fissures en escalier, dents déchirées, cils débordants. À laisser éteints. |

**Origine des chiffres.** Ils viennent du banc complet de la V20 (9 ou 10 paires), qui contenait des paires avec p01 et p02, désormais interdits. La paire p03↔p05, refusée par la V20, n'a pas été mesurée par les prototypes silhouette, fondu et visibilité. Les valeurs mesurées sur les seules paires autorisées sont reprises au §8.3 : ce sont elles qui servent de cibles.

**Ordre d'intégration.** Les vérifications ne s'accordent pas toutes sur l'ordre de fusion dans le code web : celle du fondu le place en dernier, celle des accessoires veut passer après le fondu et la visibilité. Retiens l'ordre suivant :
1. étape 0 ;
2. visibilité et pose ;
3. silhouette, accessoires et ouverture de bouche ;
4. fondu, qui redéfinit l'équation de mélange utilisant tous les poids.

Dans TouchDesigner, conçois l'équation finale dès le départ. Active chaque correctif derrière son propre drapeau, mesure-le seul, puis combiné aux autres.

### 2.5 Ce que les études génératives ont établi

Ces études n'ont porté que sur les portraits p03, p04 et p05.

- **Changer l'identité est exclu** (« visage opposé » par échange de visage) :
  - tout changement d'identité a fait dériver l'origine perçue ou le genre (p03) ;
  - la bascule est raide : plus de 85 % du changement a lieu après t = 0,80 ;
  - l'« anti-visage » contraint n'est pas perçu comme une autre personne, et il ramène le nez vers un gabarit (−16 % pour p03) ;
  - les échangeurs de visage ne sont pas progressifs : 29 à 72 % du changement perçu tient en un pas de 5 % ;
  - leurs licences sont non commerciales ;
  - l'anti-caricature géométrique est grotesque dès s = −0,5.
- **Expression contraire (LivePortrait) : la seule définition réaliste, progressive et sûre.**
  - Progression régulière : 1,2 à 2,2 niveaux par pas, sur 6 valeurs d'intensité de 0 à 1 (pas de 0,2).
  - La personne reste la même et le teint stable (≤ 2,2 ΔE00 sur le bas du visage). Le score d'identité glintr100 passe pourtant de 0,99 à 0,90 (p03), 0,78 (p04) et 0,80 (p05) à intensité 1 : une expression forte suffit à le faire baisser, d'où un jugement visuel obligatoire.
  - Limites : ni l'identité ni les cheveux ne changent, et la tristesse reste inaccessible.
  - Le visage, régénéré en 512, est flou en 768², et les accessoires sont dégradés.
  - À intensité 0, le rendu diffère déjà de A de 3,2 à 4,7 niveaux.
- **Mode 2.**
  - Retouche classique « sûre » : identité 0,97 à 0,99, texture conservée de 0,82 à 0,97.
  - FRAN en mode différentiel : même rajeunissement que le mode direct, mais la texture est conservée (0,93 à 1,03, contre 0,43 à 0,75 en mode direct).
  - « Plus heureux » n'est pas atteint : aucun sourire perçu (mouthSmile ≤ 0,04) et des dents fantômes apparaissent sur les bouches crispées.
- **Les mesures automatiques d'âge et de teint ne sont pas fiables.**
  - genderage donne de 5 à 63 ans pour la même adulte.
  - L'ITA de p03 varie de 1,1° à 26,3° selon la zone mesurée.
  - Un simple miroir produit déjà 1,46 ΔE00 de bruit de mesure.
- **Faisabilité.**
  - Sur ce M3, dans Chrome WebGPU : LivePortrait prend ≈ 9,2 s par image clé, FRAN ≈ 2,6 s en 1024².
  - Dans le moteur de Safari, le générateur LivePortrait ne s'exécute pas.
  - La mémoire dépasse la limite d'un onglet iPhone (3,2 à 6 Go pour ≈ 2 Go) : aucun calcul génératif sur iPhone.

### 2.6 Ce qui n'est pas atteint — à dire sans détour

- **Entre deux personnes différentes**, le meilleur morph (« silhouette ») fait progresser l'identité, l'expression (0,46 à 0,59 du chemin à 50 %) et les cheveux, avec des extrémités exactes. Il garde pourtant une **double exposition au milieu** : monture translucide, deux coiffures, dents fantômes. C'est la meilleure base, pas une solution.
- **Le Mode 1** ne change ni l'identité ni les cheveux : il ne couvre qu'en partie la demande de « visage opposé ».
- **Le Mode 2** rajeunit surtout la texture, et « plus heureux » n'est pas atteint.
- **Aucun test** sur peau foncée, aucun jugement par plusieurs observateurs.

---

## 3. Périmètre

### 3.1 Obligatoire (version 1)

1. **Socle** :
   - projet TouchDesigner structuré ;
   - worker IA local ;
   - consentement, étiquetage, effacement, export privé.
2. **Parcours « Deux visages »** :
   - capture caméra : scan multivue et photo unique ;
   - import de photos ;
   - import d'archives ZIP v1, pour rester compatible avec la capture iPhone de l'appli web ;
   - choix de la paire et de la perspective ;
   - préparation sur blanc et contrôle de compatibilité ;
   - moteur « Morphing complet » reconstruit selon le §4.9 ;
   - animation, diagnostic 25/50/75 % et taquin.
3. **Surface 3D** au niveau du prototype : inspection en argile et « Photos projetées », avec les corrections C8 et C14.
4. **Mode 1** : couche « expression contraire ». La couche âge est une option, désactivée par défaut.
5. **Mode 2** : retouche « sûre » sur le GPU. Le rajeunissement FRAN différentiel est une option, désactivée par défaut.
6. **Rendu CPU de référence**, hors interface, pour la parité et les tests.
7. **Documentation, tests et rapports de jalon.**

### 3.2 Optionnel (sur décision de l'utilisateur, après la v1)

- Mode « Régions » [EXISTANT] : collage artistique par régions, avec ses préréglages.
- Volet artistique p5 [EXISTANT] : agents et attracteurs, capture de 10 visages, mosaïque aléatoire.
- Suivi en temps réel avec le plugin MediaPipe TouchDesigner, pour un retour visuel et des effets en direct (cadence à mesurer sur le M3 : aucun chiffre Mac n'est publié).
- Hybride 3D : le visage 3D incrusté dans la tête du morph 2D, en vue de face.
- Taquin :
  - grille réglable ;
  - compteur de coups et chronomètre ;
  - choix de l'image parmi les images clés.
- iPhone : télécommande (OSC ou page locale servie par TouchDesigner) et retour d'image vers le téléphone.
- Calques à retravailler : rangées de dents rigides, paupières, frange ; rééclairage (C9).

### 3.3 Hors périmètre ou interdit

- **Modes historiques** remplacés par le moteur unique et le rendu de référence, sauf demande explicite :
  - Expressions locales, Visage stabilisé, Triangles 2D et Triangles WebGL ;
  - « Lumière visage », l'ancienne harmonisation, qui modifie l'extrémité B.
- **Exclus du produit** :
  - échange d'identité (InsightFace, HyperSwap, GHOST) ;
  - « opposé » d'identité, antipode, ψ < 0 et anti-caricature ;
  - complétion miroir.
- **Estimation automatique** d'âge, de genre ou d'origine, dont FairFace et genderage.
- **Éditeurs génératifs de cheveux** par diffusion sur serveur (Qwen-Image-Edit-2511, FLUX.2 klein 4B) : hors v1. Ils relèvent de la recherche, avec consentement et RGPD.
- **Lieu de calcul** : aucun calcul génératif sur iPhone ; aucun serveur par défaut.
- **Pages et outils web** : pas de portage des pages V13, V14 et V15, ni des outils de QA web.

---

## 4. Spécification fonctionnelle

### 4.1 Parcours

| Étape | Deux visages | Mode 1 | Mode 2 |
|---|---|---|---|
| 0. Accueil | choix du parcours, rappel « traitement local », import d'archive privée, « À propos et transparence » | idem | idem |
| 1. Consentement | A puis B (accord de B attesté) | A | A + âge déclaré |
| 2. Capture | A puis B | A | A |
| 3. Préparation sur blanc et contrôle | paire | A | A |
| 4. Transformation | morph A → B | intensité de l'expression contraire, couches | étapes A′/A″, option rajeunissement avancé |
| 5. Diagnostic | 25/50/75 % | idem, sur la séquence | idem |
| 6. Taquin | image affichée | idem | idem (A′ ou A″) |
| 7. Export et effacement | image étiquetée, archive privée, « Effacer mes données » | idem | idem |

Règles communes :
- Un seul écran visible à la fois.
- Interface en français, thème sombre.
- Grand aperçu carré, de 768 px si l'écran le permet (C11).
- Encadré honnête « Limites actuelles », reprenant le §2.6.
- Bouton « Effacer mes données » sur tous les écrans.
- Indicateur permanent : « Traitement local · aucune image envoyée ».

### 4.2 Écrans

- **Accueil** :
  - « Deux visages (A → B) », « Mode 1 · visage contraire », « Mode 2 · A → A′ → A″ » ;
  - « Réutiliser deux scans depuis un ZIP privé » ;
  - « Démo (portraits publics) », qui charge p03 à p05 avec leurs crédits (§8.1) ;
  - « À propos et transparence » : modèles utilisés, calculs locaux, étiquetage ;
  - volet artistique, si l'utilisateur le demande (§3.2).
- **Consentement** : voir §4.3.
- **Captation** : voir §4.4. Contient :
  - l'aperçu, en miroir pour la caméra de l'ordinateur ;
  - le masque guide elliptique, avec deux traits à hauteur des yeux et de la bouche ;
  - le bandeau de consignes ;
  - le panneau de session : « Visage A · première captation » ou « Visage B · seconde captation » ;
  - 7 cases d'angle et le résumé « N/7 angles · M images de référence retenues · vue de face acquise » ;
  - les actions, le statut et les vignettes ;
  - la note « Les images sont analysées uniquement sur cet ordinateur : aucune vidéo n'est enregistrée ni envoyée. »
- **Transformation** (écran 2 de la V20, élargi) :
  - grand aperçu, avec le badge « MORPHING ACTIF · <mode> » pendant l'animation et l'étiquette « Image modifiée par IA » (§4.16) ;
  - statut d'alignement et panneau de compatibilité (vert, ambre ou rouge) ;
  - statut du détourage et vignettes des portraits préparés ;
  - bloc perspective, affiché seulement si plusieurs vues existent ;
  - sélecteur de mode (Morphing complet, Surface 3D, puis Régions si le mode est retenu) et options 3D ;
  - curseur de position, contrôles d'animation et diagnostic repliable ;
  - « Réaligner automatiquement », « Créer le taquin », « Refaire les photos », « Exporter l'image (étiquetée) », « Exporter les deux scans (.zip) » ;
  - contrôles propres au mode (§4.12, §4.13).
- **Taquin** : plateau, message de victoire et boutons (§4.15).

### 4.3 Consentement [NOUVEAU]

- **Avant toute caméra et tout import, pour chaque personne :**
  - case « J'accepte que mon visage soit capté et transformé sur cet ordinateur » ;
  - case « Je confirme être majeur(e) » ;
  - information sur l'étiquette « Image modifiée par IA » et sur l'effacement.
- **Pour B** (parcours « Deux visages ») :
  - si B est présent, il coche lui-même ;
  - pour une photo importée, l'utilisateur atteste « La personne B a donné son accord explicite et est majeure ».
- **Rappels affichés :**
  - « N'importe pas de photo d'une autre personne sans son accord, ni de personnalité publique. » ;
  - droit à l'image et droit d'auteur sur la photo.
- **Le bouton « Continuer »** reste désactivé tant que toutes les cases ne sont pas cochées. La caméra (opérateur inactif) et les imports restent bloqués.
- **Trace locale, sans nom** : date ISO, portée (capture, transformation locale, modes utilisés), attestations, version de l'appli. Elle vit en mémoire et dans l'archive v2 si l'utilisateur l'exporte.
- **Retrait du consentement** : effacement immédiat des données de la personne.
- **Mode 2 et couche âge du Mode 1** : champ « Âge déclaré » obligatoire ; c'est la seule source d'âge.

### 4.4 Capture caméra et scan multivue

Comportement [EXISTANT], adapté au Mac. Les seuils détaillés sont en annexe B.

1. **Caméra.**
   - Video Device In TOP, paramètre `driver` = `avfoundation`. Il reste inactif tant que le consentement n'est pas donné.
   - Son paramètre `active` est une expression liée à l'état du consentement, faux au démarrage. Ce n'est jamais une constante sauvegardée à 1 : sinon la caméra s'ouvrirait dès la réouverture du .toe, avant tout consentement.
   - En licence Non-Commercial, toute image est limitée à 1280 × 1280 : choisis un `signalformat` qui tient dans cette limite (par exemple 1280 × 720).
   - Choix du périphérique : caméra du Mac, ou iPhone par Continuity Camera.
   - Aperçu en miroir pour la caméra de l'ordinateur. Les données enregistrées, elles, ne sont jamais en miroir.
   - « Changer caméra » passe au périphérique suivant.
   - Au premier lancement, macOS demande l'autorisation. En cas de refus : « Autorisation refusée : autorise TouchDesigner dans Réglages Système › Confidentialité et sécurité › Caméra, puis relance. »
   - Autres cas, avec des messages clairs : aucune caméra, caméra occupée, flux interrompu.
2. **Scan.**
   - Durée de 12,5 s, avec la consigne « Regarde de face, puis tourne lentement des deux côtés ».
   - Une analyse au plus toutes les 330 ms, sans chevauchement. L'interface n'attend jamais l'analyse.
   - Image analysée : le carré central de la vidéo, ramené à 768 × 768, puis analysé sur une copie en 512.
   - Refus : aucun visage, plusieurs visages (le détecteur cherche jusqu'à 2 visages pour les repérer), repères incomplets.
3. **Mesures par vue.**
   - Pose : lacet, tangage, roulis.
   - Géométrie : échelle interoculaire, ouverture et courbure de la bouche, ouverture des deux yeux, asymétrie des joues, part de l'ovale dans le cadre, largeur, hauteur.
   - Photométrie, sur la boîte élargie de l'ovale.
   - Netteté : variance du laplacien.
   - Score de qualité de 0 à 100, avertissements et rejets selon l'annexe B.
4. **Rétention.**
   - 7 classes de lacet, au plus 2 vues par classe (les mieux notées).
   - Message « Couverture suffisante… » quand 5 classes sont remplies, dont une vue de face.
   - Chaque vue retenue garde son JPEG 768 (qualité 0,91), ses 478 repères, ses 52 blendshapes et sa matrice 4 × 4.
   - [À CORRIGER C10] Les classes, l'écart de paire maximal et le seuil « de face » ont été réglés sur une mesure de lacet qui sature. Avec une pose issue de la matrice MediaPipe ou de Procrustes, réétalonne-les en degrés réels. Le changement est visible pour l'utilisateur : traite-le dans une évolution séparée, mesurée, avec recalcul de la pose des archives v1 importées.
   - Mesuré par la vérification : avec la pose réelle, la « couverture suffisante » (5 classes sur 7) demande ±17° au lieu de ±11°, les 7 classes ±28° au lieu de ±17°, et l'écart maximal 0,34 vaut ≈ 15,5° réels au lieu de ≈ 10°. Pour le tangage, utilise la pose 3D (Procrustes avec z) : la variante en faible perspective le biaise de +7 à +17° sur des visages de face.
5. **Photo unique** : une seule image de la caméra, avec les mêmes contrôles (« Photo à reprendre : … »).
6. **Fin du visage A** : « Visage A conservé : N angles. Capture maintenant le visage B ; l'échelle et la lumière peuvent être différentes. » Ensuite, scan B, puis choix de la paire (§4.6).
7. **« Reprendre uniquement le visage 2 »** :
   - garde A et efface B ;
   - revient à la captation de B ;
   - affiche les deux premiers conseils du contrôle de compatibilité.

### 4.5 Import et iPhone

- **Photos.**
  - Lot de 1 à 20 fichiers, qui remplace la session du visage courant.
  - Au plus 30 Mo et 36 mégapixels par fichier.
  - Orientation EXIF appliquée.
  - Plus grand côté réduit à 1 400 px.
  - Exactement un visage.
  - Recadrage carré centré sur l'ovale (annexe B), vers 768, puis mêmes analyses et même rétention que la caméra.
  - Bilan : « N photos validées · M ignorées ».
  - Une panne du moteur est annoncée comme telle, jamais comme « aucun visage détecté ».
  - Le décodage se fait dans le worker. Le HEIC n'est pas lu par TouchDesigner : le worker le convertit, par exemple avec `sips`, l'outil intégré à macOS, ou avec une bibliothèque Python [À VÉRIFIER : licence, et respect de l'orientation EXIF].
  - Sélection des fichiers : `ui.chooseFile(load=True, fileTypes=[…], title=…)` ne choisit qu'un fichier, et `ui.chooseFolder(title=…)` un dossier. Aucune sélection multiple n'est documentée : pour un lot, fais choisir un dossier (filtré ensuite) ou répète le choix.
- **Archive ZIP v1** (format en annexe C) :
  - lecture stricte, avec décodage des deux JPEG AVANT de toucher la session ;
  - écart de lacet ≤ 0,34, puis préparation complète : le détourage est toujours refait.
- **iPhone, sans transmission réseau des visages par l'application :**
  - (a) Continuity Camera, qui fait de l'iPhone une caméra du Mac (iOS 16+, macOS 13+, iPhone XR ou plus récent ; [À VÉRIFIER] dans TouchDesigner) ;
  - (b) l'appli web existante sur iPhone, qui exporte un ZIP v1 transféré par AirDrop ou Fichiers, puis importé ;
  - (c) des photos transférées puis importées.
- **Le mode secours de la V20** (champ fichier `capture=user`) n'a pas d'équivalent dans TouchDesigner : (a), (b) et (c) le remplacent.

### 4.6 Choix de la paire et perspective [EXISTANT]

- **Coût d'un couple de vues** : formule en annexe B. Elle combine les écarts de pose et d'échelle, une distance d'expression (ignorée si « Conserver les différences d'expression » est coché, ce qui est le réglage par défaut), la luminance, une cible de perspective et la qualité.
- **Sélection** :
  - écart de lacet maximal 0,34 ;
  - les trois couples les moins coûteux passent le contrôle ;
  - le premier qui n'est pas refusé est retenu.
- **Échecs** :
  - « Aucune perspective commune : l'écart minimal est N°. Reprends une vue du visage B dans le même angle que A. » ;
  - « Aucune perspective commune utilisable. Reprends au moins une vue de face pour chaque visage. »
- **Bloc perspective** :
  - affiché seulement si chaque visage a plusieurs vues et si la plage de lacets commune dépasse 0,055 ;
  - curseur de −100 à 100 ;
  - préréglages Vue gauche (−60), Vue de face (0) et Vue droite (60) ;
  - « Appliquer cette perspective » relance le choix et la préparation, en gardant le mode courant.
  - [À CORRIGER C10] L'angle affiché doit être l'angle réel.

### 4.7 Préparation sur blanc

Comportement [EXISTANT] et compléments [NOUVEAU].

1. **Segmentation `selfie_multiclass_256x256`** dans le worker. Classes : 0 fond, 1 cheveux, 2 peau du corps, 3 peau du visage, 4 vêtements, 5 accessoires.
   - Premier plan : somme des confiances des classes 1, 3 et 5 ≥ 0,45, après rééchantillonnage bilinéaire.
   - Zone limitée à une calotte anatomique autour de l'ovale (formule en annexe B).
   - L'ovale facial reste toujours opaque : yeux, dents, lunettes et bouche ouverte sont protégés.
   - Seuls les pixels connectés au visage sont conservés.
   - La segmentation est acceptée si au moins 35 % de l'ovale est vu en premier plan et si elle couvre moins de 98 % de l'image.
   - Sinon, repli sur l'ovale avec un avertissement visible : « Détourage approximatif : segmentation indisponible / incohérente, contour du visage utilisé. »
   - Adoucissement intérieur de 2 px (réglable de 1 à 3) ; composition sur blanc pur opaque.
2. **Anneau de tête** mesuré sur le détourage : 72 rayons, soit chaque point de l'ovale plus le milieu de chaque arête (36 rayons en V20). Le prototype l'a trouvé meilleur sur 6 paires, mais un peu moins bon que 36 rayons par secteurs sur les paires « yeux fermés » : mesure les deux sur p04↔p05 (question au §10).
3. **Par portrait [NOUVEAU]**, tout est calculé pendant la préparation de la paire, jamais au premier rendu :
   - le **portrait préparé** sur blanc, en 8 bits sRGB : c'est l'image d'extrémité exacte ;
   - le **portrait RGBA** avec son alpha ;
   - les **couleurs prolongées** hors du détourage, par push-pull à partir des seuls pixels où α = 255 ; les pixels où α > 0 gardent leur couleur exacte ;
   - la **distance signée** au contour α = 0,5. Elle inverse l'adoucissement (smoothstep(−f, f, −d) = α) et se stocke en 16 bits (±256 px). Test : l'alpha reconstruit depuis la distance doit tenir à moins de 0,5 niveau ;
   - la **bande basse en OKLab** : flou masqué par l'ovale, σ = 0,09 × distance interoculaire, calculé en 256 px ;
   - le **calque des lunettes et piercings**, comme dans le prototype :
     - cœur : confiance de la classe 5 ≥ 0,35 ; halo : confiance ≥ 0,05, pour les pixels voisins dont la luminance ressemble plus à celle du cœur qu'à la peau autour ;
     - composantes connexes, regroupées en 4 groupes rigides au plus ;
     - sous le calque, la couleur de base est remplie par push-pull. Ces pixels synthétisés ne pèsent que 0,1 face à des pixels observés (règle « observé d'abord », pleine à 12 px dans le trou) ;
     - le masque « classe 5 ≥ 0,5 et luminance < 100/255 » des vérifications sert seulement à **mesurer** la visibilité de la monture ;
   - les **ouvertures** de la bouche et des yeux.
4. **Les recadrages originaux** (avant détourage) restent séparés, pour l'archive. Le segmenteur est libéré après la préparation.
5. [À CORRIGER C13, décision produit] Ajouter une marge en haut changerait les extrémités. Ne le fais pas sans accord (§10).

### 4.8 Contrôle de compatibilité et garde

- **Raisons et conseils** [EXISTANT], affichés à l'utilisateur :
  - échelle relative hors de 0,72–1,4 ;
  - roulis > 14° ;
  - angle de vue différent ;
  - bouche différente ;
  - yeux différents ;
  - hauteur de prise de vue différente.
  - Seuils en annexe B.
- **Le texte doit préciser** que le score vérifie la géométrie, pas le naturel.
- **Garde canonique** [NOUVEAU, remplace C6], évaluée sur le trajet réellement rendu, échantillonné à 33 positions. Seuils du prototype de l'étape 0 (`inversionArea .005`, `foldArea .005`, `collapseArea .08`, `unobservedWarning .005`) :
  - refus si les **vraies inversions de normales** dans le repère canonique dépassent **0,5 %** de l'aire pondérée (mesuré : ≤ 0,015 % sur les 10 paires du banc) ;
  - refus si les **replis de trajectoire 2D** dépassent **0,5 %** ;
  - refus si l'**aire effondrée** (< 2,5 % de l'aire maximale) dépasse **8 %** ;
  - refus si l'ovale de l'un des portraits sort de son cadre d'origine de plus de 4 % ou déborde de plus de 30 px ;
  - la **texture non observée** (pondérée par 1 − t pour A et par t pour B) ne produit qu'un **avertissement**, au-delà de 0,5 % du visage visible ;
  - le seuil de 4 % ne concernait que l'ancienne « aire retournée » des modes historiques : ne l'applique pas au Morphing complet ;
  - ces seuils sont à recalibrer quand le repère passe à Procrustes.
- **Messages** : jamais « le maillage se replie » quand il s'agit d'occultation.
- **Décisions figées dans les tests**, pour les 6 sens des paires p03–p05. Valeurs du prototype de l'étape 0 (moteur web, à remesurer dans TouchDesigner ; le sens inverse donne la même décision) :
  - p03↔p04 : « bonne », score 99, pas d'avertissement (texture non observée ≈ 0,02 %) ;
  - p03↔p05 : refusée par la V20, désormais « adaptée », score 97, avertissement (texture non observée ≈ 1,25 % du visage visible, vers t ≈ 0,44) ;
  - p04↔p05 : « adaptée », score 96, avertissement (≈ 0,72 %).
- **Une paire refusée** bloque le morph et le taquin : « Création bloquée : conserve la photo 1 et reprends uniquement le visage 2. »

### 4.9 Moteur « Morphing complet » : la chaîne unique [NOUVEAU]

**Principe.**
- Une seule géométrie et une seule équation de mélange, définies une fois.
- Elles sont partagées par le rendu GPU (l'affichage) et par le rendu CPU de référence (les tests).
- Espace canonique : 768 × 768, repères normalisés × 768.
- Chaque correctif est un drapeau, sous forme de paramètre personnalisé.

**Étape 1 — Préparation** : voir §4.7.3.

**Étape 2 — Géométrie et trajet.**
1. Repères : 478 points avec z, en pixels, à la même échelle que x.
2. Pose rigide de chaque visage par Procrustes pondéré en 3D (quaternion de Horn, avec z) sur le modèle canonique MediaPipe, avec les 33 repères et poids de la base Procrustes de MediaPipe (liste en annexe A). Refuse la pose si un repère rigide reste à plus de 3 cm (unités du modèle canonique) du visage ajusté. Variante : la matrice 4 × 4 de MediaPipe, après avoir mesuré qu'elle concorde. Le constructeur annonçait 2 à 3° d'écart de tangage avec elle ; la revue n'a pas pu le vérifier.
3. Formes frontalisées dans le repère canonique. À l'instant t :
   - rotation par slerp, par le chemin court ;
   - échelle géométrique ;
   - translation et forme linéaires ;
   - projection orthographique dans le cadre 768.
   - À t = 0 et t = 1, on retrouve exactement les positions observées.
4. Topologie fixe :
   - les **852 triangles de peau** de la tessellation MediaPipe (fichier `qa/internet-five/mediapipe-topology.json` du dépôt, Apache-2.0) ;
   - la **bouche et les yeux** : bandes ordonnées entre les contours supérieur et inférieur (11 + 11 points pour la bouche, 9 + 9 par œil). Variante : un éventail centré sur l'iris (468 ou 473), si le contour est simple et si le centre reste strictement intérieur sur les 33 positions ;
   - le **cadre complet** : ovale → anneau de tête (72 rayons) → anneau extérieur (à 55 % vers le bord) → bord fixe du cadre.
5. L'anneau de tête suit la même trajectoire de pose que le visage. Il est relâché **secteur par secteur** vers un anneau générique, seulement là où un triangle de contexte se replie, s'écrase ou s'étire (rapport > 12) le long du trajet.
   - Deux secteurs voisins restent à un cran au plus l'un de l'autre.
   - Un repli ≤ 0,2 % est toléré hors de la bande du visage, là où les deux portraits sont blancs.
6. Profondeur en 2D : z interpolé et test de profondeur. Les anneaux sont placés derrière l'ovale.
7. Les triangles sont orientés selon le bobinage du modèle canonique, pas selon le signe de l'aire 2D.

**Étape 3 — Poids.**
1. Un poids global t.
2. **Cavité de la bouche** : le poids repose sur l'**ouverture absolue** (variante (a) du prototype, la seule vérifiée).
   - Hauteurs en pixels canoniques, ramenées à une distance de 200 px entre les centres des yeux ; hauteur = aire du contour intérieur / largeur.
   - Fiabilité d'une source : f = smoothstep(1, 6, hauteur de sa bouche). Il n'y a plus de plancher 0,025.
   - L'intérieur d'une source n'apparaît que si la bouche courante est assez ouverte : porte = smoothstep(min(6, h/2), h, hauteur courante), avec h = min(14, hauteur de la bouche de cette source). Une source n'est jamais assombrie dans sa propre ouverture, donc les extrémités restent observées.
   - Poids de B dans la cavité = fB·t/(fA·(1−t) + fB·t). Deux bouches fermées n'ont pas d'intérieur à révéler : le mélange ordinaire reste alors en place.
   - Près de l'extrémité d'une source à bouche fermée, la cavité s'efface sur les 2 premiers pixels d'ouverture, pour rejoindre sa ligne de lèvres sans saut.
   - Là où aucune porte n'est ouverte, on voit un fond sombre synthétisé, signalé au diagnostic.
   - Cette règle remplace la fiabilité V20 : 0,025 + 0,975·lissage((ouverture − 0,008)/(seuil − 0,008)), avec un seuil de 0,11 pour la bouche et 0,10 pour les yeux.
   - Masque strictement intérieur, adouci entre 0,2 et 1,8 % de la largeur de l'ouverture.
   - Carte de poids en 16 bits, commune à tous les rendus.
   - Les lèvres, la peau, les joues et les lunettes restent au poids t.
   - On n'invente aucune dent ni aucun iris absent des deux photos.
   - **Yeux** : l'ouverture tirée d'eyeBlink est une recommandation du diagnostic (C4), pas un résultat vérifié. Le prototype (c), qui la combinait au transfert des paupières, est à laisser éteint (cils débordants, repli inopérant sans blendshapes). Par défaut, garde la règle V20 pour les yeux. Mets l'ouverture par eyeBlink derrière un drapeau éteint, seulement quand les blendshapes existent, sans transfert de paupière, et mesure-la.
3. **Visibilité par source**, en 2D seulement :
   - c = confiance statique (face avant, rampe cos 0 → 0,1 ; non occulté dans le z-buffer de la photo) × étirement des texels (rampe de 2 à 3,5×) × confiance d'identité près des extrémités ;
   - constantes du prototype : un triangle occultant doit être devant de 0,015 à 0,05 × l'écart des yeux ; un texel dessiné à moins de 0,5 à 3 px de sa position photographiée reste exact ; les confiances ne se comparent que si une source voit la zone à plus de 0,1 à 0,5 ; sur la silhouette de la cible (cos de la surface dessinée sous 0,05 à 0,25), on garde t ;
   - wB = t·cB/((1−t)·cA + t·cB), avec repli sur t si les deux confiances sont faibles ;
   - près des extrémités, les poids convergent vers t, par exemple w = mix(wvis, t, smoothstep(0,85 ; 1 ; t) + 1 − smoothstep(0 ; 0,15 ; t)), et valent exactement 0 et 1 aux extrémités ;
   - |Δw| ≤ 0,1 par pas de 1 %, à tester en lacet ±20°, surtout entre 0 et 1 % et entre 99 et 100 % ;
   - les confiances sont lissées dans l'espace ;
   - en 3D, cette pondération est éteinte.
4. **Calque lunettes et piercings** (calque construit au §4.7.3) : similitude rigide calée sur les coins des yeux (33, 133, 362, 263), opacité smoothstep(0,35 ; 0,65 ; t) côté B et son complément côté A, exactement 1 et 0 aux extrémités. Le calque frange est éteint.
5. **Calendrier de structure** (sourcils, bords des paupières, lèvres) : smoothstep sur [0,35 ; 0,65], porté par le masque s de la formule de l'étape 4 (drapeau `FIX_STRUCTURE_SCHEDULE` ; aucun à-coup mesuré, bascule continue vers 46–56 %). C'est une option, à décider avec l'utilisateur : lunettes, frange et sourcils basculent alors ensemble entre 45 et 60 %.

**Étape 4 — Mélange (une seule équation).**
1. Couleur en **OKLab** (rythme perceptif). La lumière linéaire ne sert qu'à la couverture des bords. Le code de référence d'OKLab est dans le domaine public ou sous MIT, et il attend du sRGB linéarisé.
2. **Deux bandes** — formule exacte du prototype (module `texture-bands`, drapeaux `FIX_PERCEPTUAL_PACING`, `FIX_TWO_BAND_BLEND`, `FIX_STRUCTURE_SCHEDULE`, `FIX_DETAIL_KNEE`) :
   - entrées par pixel : couleurs a et b des deux sources déformées (sRGB), leurs bandes basses lowA et lowB, un masque de gain « peau » g ∈ [0, 1] et un masque de structure s ∈ [0, 1] (par sommet), et le masque de cavité c ;
   - bande basse d'une photo : flou gaussien normalisé des valeurs OKLab à l'intérieur de l'ovale (convolution masquée : on divise par le flou du masque), σ = 0,09 × distance interoculaire, calculé une fois par photo en 256 px dans l'espace source, puis transporté par le maillage ; hors de l'ovale, la source elle-même. Stocke-la en 16 bits flottant (le prototype la rangeait en sRGB 8 bits) ;
   - si w ≤ 0, sortie = a ; si w ≥ 1, sortie = b ;
   - en OKLab : la = Lab(a), lb = Lab(b), fa = Lab(lowA), fb = Lab(lowB) ;
   - ouvert = 1 − c ; s′ = s·ouvert ; wd = mix(w, smoothstep(0,35 ; 0,65 ; w), s′) ;
   - g0 = mix(1, 1/√((1 − wd)² + wd²), g·ouvert·(1 − s′)) ;
   - d = (la − fa)·(1 − wd) + (lb − fb)·wd ;
   - gain = 1 + (g0 − 1)/(1 + |d|²/τ²), avec τ = 0,06 (genou doux : le surplus s'éteint sur les détails forts) ;
   - sortie = sRGB(fa·(1 − w) + fb·w + d·gain).
   - Le gain et la structure sont nuls sur le contour de l'ovale et sur les sommets des cavités. La structure couvre les sourcils, les bords des paupières et des lèvres (iris exclus).
   - La bande basse est seulement **fondue** avec w : l'éclairage est re-cadencé, **pas** harmonisé (C9 reste ouvert).
   - τ = 0,10 ne change rien de visible. Valide la formule sur p03 à p05.
3. **Silhouette** : opacité de tête = smoothstep(−f, f, −((1−t)·dA + t·dB)), où dA et dB sont les distances signées transportées par le maillage. Dans la zone où une seule tête existe, la couleur est le fondu (1−t)/t des couleurs prolongées.
4. **Composite sur blanc opaque**, en dernier.
5. Le chemin à deux bandes doit tourner en haute précision (en précision moyenne, le prototype mesurait jusqu'à 28 niveaux d'erreur).

**Étape 5 — Gardes** : voir §4.8.

**Étape 6 — Extrémités.**
- Pour t ≤ 0,0001, sortie = copie bit à bit du portrait A préparé ; pour t ≥ 0,9999, du portrait B préparé.
  - Le plus simple : un Switch TOP qui sélectionne directement le TOP du portrait préparé (même résolution, même format). Sinon, dans le GLSL TOP final, un `texelFetch` d'une entrée 8 bits vers une sortie 8 bits de même résolution, sans filtrage ni conversion de couleur.
  - Le projet reste en mode couleur Pass-Through (§5.5).
  - Un test d'égalité stricte la vérifie, sur l'image affichée et sur l'image exportée.
- Près des extrémités, la continuité est vérifiée : à 0,1 % et 99,9 %, écart moyen ≤ 1 niveau et maximum ≤ 32 niveaux.

**Étape 7 — Diagnostic.** Les pixels synthétisés (cavités, texture non observée) peuvent être affichés en superposition.

**Mesures V20 à battre ou à égaler.** La V20 les a mesurées à 384 px sur la paire de démonstration, que tu ne peux pas utiliser sans l'accord de l'utilisateur (§8.1). Reproduis-les sur p03→p04 et p04→p05 :
- extrémités : écart nul ;
- parité GPU/CPU (WebGL/Canvas dans la V20) : moyenne < 0,09/255, maximum 11 ;
- parcours inverse : ≤ 1/255 ;
- temps : 1,7/2,5 ms (p50/p95).
- Ces valeurs valent pour le mélange simple de la V20. Avec la silhouette, le prototype mesurait une parité Canvas/WebGL de 0,28/255 en moyenne, p99 1 et maximum 67 : les seuils d'acceptation de la chaîne complète sont au §8.2.

### 4.10 Animation, curseur et diagnostic

- **Curseur « Mélange »**, de 0 à 100 % (50 % par défaut) :
  - 0 % = A préparé exact, 100 % = B préparé exact ;
  - aperçu rapide pendant le glissement, rendu exact au relâchement.
- **Animation** [À CORRIGER C11] :
  - aller-retour 0 → 100 → 0, avec 0,6 s de pause sur chaque extrémité exacte ;
  - montée progressive de 1,2 s au démarrage ;
  - vitesse de 0,20 à 1,80× (1,10× par défaut) ; durée de base à régler. Le prototype de l'étape 0 faisait environ 7,4 s par aller-retour à 1,10×, pauses comprises (pauses mesurées de 600 à 650 ms, pas maximal 0,031 à ≈ 20 i/s) ;
  - démarrage automatique à l'arrivée sur l'écran, sauf si « Réduire les animations » est activé ou si l'image a été figée ;
  - boutons « Démarrer l'animation », « Arrêter et figer », « Reprendre doucement » ;
  - l'image figée est celle que le taquin utilise ;
  - l'ancien curseur « Amplitude » n'a plus de sens : question au §10.
- **Mode par défaut** à l'ouverture d'une paire : « Morphing complet ». C'est le seul qui montre le portrait entier, cheveux compris, aux deux bouts. Question au §10.
- **Statut du mode** : par exemple « Morphing complet · visage A → B · N % · intérieur des yeux et de la bouche adapté · qualité visuelle à vérifier ».
- **Diagnostic « Vérifier 25 · 50 · 75 % »** [EXISTANT] :
  - fige l'animation et rend exactement t = 0,25, 0,50 et 0,75 avec le moteur choisi ;
  - affiche une rangée A et une rangée « fond neutre » : même maillage, mais l'extérieur de l'anneau de tête est remplacé par du gris foncé AVANT la déformation ;
  - affiche « Source A déformée », « Source B déformée » et « Rendu réel : même position et même mode » ;
  - rapporte les écarts RGB moyens 25→50 et 50→75, avec une alerte sous 0,05 (« deux positions semblent presque identiques »), et le moteur réellement utilisé ;
  - si la géométrie est invalide : « Aucun résultat fictif ne sera affiché. »
  - En développement seulement : une comparaison GPU / référence CPU.
- **« Réaligner automatiquement »** relance le contrôle et la topologie, puis l'animation.

### 4.11 Surface 3D (prototype d'inspection) [EXISTANT, corrigé]

- **Construction.**
  - Repères XYZ : z relatif, même échelle que x, perspective faible, non métrique.
  - Repère par Procrustes ; rotation par slerp ; échelle géométrique ; forme et profondeur interpolées.
  - Aux extrémités, on restitue les coordonnées observées.
- **Cavité de la bouche.**
  - Anneau intérieur à 78 % vers le centre des lèvres internes, plus ce centre.
  - Elle est creusée le long de l'**axe caméra** de min(0,3 × largeur, max(0, ouverture − 0,025 × largeur) × 0,45) (C8).
  - L'anneau observé est restitué aux extrémités.
  - Test : bouche identique au portrait préparé à 0 et 100 %.
- **Inspection** : « Tourner la tête » ±25°, « Incliner la tête » ±20°, « Revenir de face ». Ces commandes figent l'animation.
- **Rendu.**
  - Vrai tampon de profondeur, normales recalculées, bobinage canonique, mipmaps.
  - Fond blanc opaque.
- **Matériau « Argile »** :
  - gris (0,56 ; 0,60 ; 0,65) ;
  - lumière principale (−0,45 ; 0,65 ; −1) et lumière d'appoint (0,7 ; 0,1 ; −1) ;
  - intensité 0,42 + 0,45·principale + 0,13·appoint ;
  - cavité presque noire.
- **Matériau « Photos projetées »** : A et B projetés depuis leurs repères, avec la même équation de mélange qu'en 2D, sans pondération par visibilité.
- **Validation.**
  - Le mode est validé si la trajectoire projetée passe les gardes et si la profondeur n'est pas plane.
  - Sinon : bouton grisé et message explicite.
  - Aucun repli 2D caché ; ne jamais ajouter les photos d'origine en fond pour masquer un manque.
- **Limite à afficher** : seul le visage est rendu (51 à 61 % de la tête), sans cheveux, oreilles ni crâne.

### 4.12 Mode 1 · visage contraire [NOUVEAU]

**Décision de l'utilisateur** : transformer progressivement A en B, le « visage opposé » de A. L'utilisateur affinera cette définition plus tard (§10). On ne capte qu'un visage ; B est fabriqué. B se définit **par couches**.

**Couche 1 — expression contraire.** Active par défaut ; c'est la seule couche de la première version.
1. **Coefficients de A** : 52 blendshapes, calculés par MediaPipe sur le portrait 768.
2. **Paires antagonistes** (FACS ↔ blendshapes) :

   | Axe | Un pôle | Pôle opposé |
   |---|---|---|
   | sourire ↔ coins abaissés | AU12 (`mouthSmileLeft/Right`) | AU15 (`mouthFrownLeft/Right`) |
   | sourcils levés ↔ froncés | AU1+2 (`browInnerUp`, `browOuterUpLeft/Right`) | AU4 (`browDownLeft/Right`) |
   | paupière relevée ↔ yeux fermés | AU5 (`eyeWideLeft/Right`) | AU43 (`eyeBlinkLeft/Right`) |
   | mâchoire ouverte ↔ lèvres serrées | AU26/27 (`jawOpen`) | AU23/24 (`mouthPressLeft/Right`, `mouthClose`) |
   | moue ↔ étirement | `mouthPucker` | `mouthStretchLeft/Right` |

3. **Réflexion à travers le neutre** : b′ = clip(n − (b − n)), où n est la valeur neutre ; le résultat est plafonné du côté négatif.
   - Proposition : pour chaque axe, s = pôle₁ − pôle₂ et s′ = clamp(2n − s, −cap, +cap), puis pôle₁′ = max(s′, 0) et pôle₂′ = max(−s′, 0).
   - n = 0 par défaut, ou un neutre calibré.
   - Une inversion des seuls repères est impossible, car les lèvres se croisent : il faut un générateur.
4. **Rendu par LivePortrait** (ONNX, MIT), piloté comme un éditeur de visage à curseurs (sourire, sourcils, ouverture des yeux et des lèvres, « grim », « pout », « purse ») à partir des coefficients cibles. Recette en annexe E.
   - La détection InsightFace est remplacée par les repères MediaPipe. Les études ont aligné les 5 points avec SCRFD (InsightFace, non commercial) : ce remplacement n'a pas été testé. Compare tes recadrages à l'œil sur p03 à p05 et mesure l'effet sur le résultat.
   - Le visage est recadré, puis recollé dans une boîte adoucie **intersectée avec le détourage de la tête**. Sans cette intersection, on voit une bande grise et des cheveux coupés à l'horizontale.
   - Lunettes et piercings sont à masquer et le front à détendre : les études l'ont demandé sans le réaliser. C'est à mettre au point et à mesurer.
   - Chaque image clé est ensuite **préparée à nouveau** : repères, segmentation, distance signée.
5. **Progression.**
   - Intensité de 0 à 1 ; le neutre se trouve à mi-course.
   - Images clés précalculées, par exemple à 0 ; 0,25 ; 0,5 ; 0,75 ; 1.
   - Le moteur interpole ensuite les images clés (§4.14). Comme c'est la même personne, il n'y a pas de double exposition.
   - 0 % = A préparé exact. Un fondu court part de la vraie photo, car LivePortrait à intensité 0 diffère déjà de A de 3,2 à 4,7 niveaux.
   - 100 % = B généré, étiqueté.
   - Même curseur, même animation aller-retour, même diagnostic, même taquin que le parcours « Deux visages ».
6. **Exemples mesurés.**
   - Rire de p03 → sourire bouche fermée : jawOpen 0,44 → 0 ; sourire 0,97 → 0,45.
   - Froncement de p04 → léger sourire et sourcils relevés : sourire 0 → 0,37 ; browInnerUp 0,07 → 0,40.
   - Dégoût de p05, yeux fermés → yeux ouverts et sourire : eyeBlink 0,65 → 0,08 ; sourire 0 → 0,57 ; mouthFrown 0,13 → 0,01.
   - L'image à 50 % est A à mi-intensité, proche du neutre.
7. **Limites à afficher.**
   - Ni l'identité ni les cheveux ne changent.
   - La tristesse est inaccessible : p03 reste souriante.
   - Les expressions peuvent être mêlées (front crispé de p05).
   - Le visage régénéré est flou en 768 : taches de rousseur perdues, piercing de p04 barbouillé.

**Couche 2 — âge.** Option explicite, désactivée par défaut.
- Seulement à partir d'un âge **déclaré**, avec un écart plafonné à ±20 ans et un plancher de 25 ans.
- Jamais pour une personne déclarée mineure.
- Moteur : FRAN en mode différentiel (§4.13).
- Risques à expliquer :
  - âgisme, si l'on vieillit un jeune comme « opposé » ;
  - confusion avec A′ du Mode 2 : pour un visage âgé ou fermé, le « contraire d'état » donne un visage plus jeune, plus lisse et plus pâle ;
  - brevet FRAN.
- Aucun estimateur automatique d'âge : on a mesuré de 5 à 63 ans pour la même adulte.

**Couche 3 — coiffure contraire** (longueur, raie, volume) : indisponible. L'interrupteur reste grisé, avec la mention « aucun éditeur validé ».

**Repli sans IA, optionnel** : le visage miroir gauche ↔ droite. Il est sûr mais presque invisible.

**Garde-fous.**
- Vocabulaire neutre : « une autre version possible de vous ». Aucun jugement sur le physique, aucune émotion attribuée à la personne : on parle de mouvements du visage.
- Étiquette « Image modifiée par IA » dès que B est affiché ; marquage des exports.
- Aucune mesure automatique d'origine, de genre ou d'âge.
- Contrôle du teint uniquement colorimétrique (§7.4).
- Identité : contrôlée seulement en QA hors ligne (SFace ; les reconnaisseurs InsightFace seulement en recherche), avec un seuil calibré sur de vraies paires. Ne reprends pas tel quel le budget 0,95 du Mode 2 : une expression forte fait déjà baisser le score (0,78 à 0,90 à intensité 1). Le jugement visuel tranche.
- Enchaînement par étapes (expression, puis âge éventuel), avec un fondu à chaque raccord.
- Les variantes d'identité sont exclues (§3.3).

### 4.13 Mode 2 · A → A′ → A″ [NOUVEAU]

**Décision de l'utilisateur** : A′ = un peu plus beau, plus jeune et plus heureux ; A″ est dérivé de A′.

1. **Préalables.**
   - Consentement et **âge déclaré** obligatoires ; adultes seulement.
   - Sélecteur « A′ seule » ou « A′ puis A″ ».
   - Interrupteur « Rajeunissement avancé (ordinateur) », désactivé par défaut, avec l'affichage des réserves de licence et de brevet.
2. **Recette par défaut — retouche classique « sûre » (R2 sûr).**
   - Sur le GPU, sans modèle supplémentaire. Détail en annexe E.
   - Peau : séparation de fréquences. La bande σ 1,1 → 5,5 px est atténuée ; les pores sous σ 1,1 restent intacts. Seuillage doux avec un plancher de 1,5 niveau, force k ≤ 0,5, et « coring » qui protège montures, mèches et piercings.
   - Teint : écarts réduits autour de la moyenne locale, moyenne conservée. Désaturation limitée : ΔC* ≥ −1.
   - **Jamais d'éclaircissement** de la peau. [À VÉRIFIER] La vérification écrit « ΔL* ≥ 0 » ; garde |ΔL*| moyen ≤ 0,5 dans le masque peau tant que ce point n'est pas éclairci.
   - Yeux : sclère +4 L, rougeur −35 %, contraste de l'iris +12 %. Rien sur un œil fermé.
   - Expression légère par déformation :
     - commissures relevées d'≈ 1,1 % de la largeur du visage vers le haut et de 0,5 % vers l'extérieur, avec σ = 0,25 × largeur de la bouche ;
     - pommettes : +0,6 % ;
     - têtes de sourcils : 0,8 % vers le haut et 0,5 % vers l'extérieur.
   - **INTERDITS** : agrandir les yeux, amincir la mâchoire, « visage en V », lissage cireux, éclaircissement.
   - Calculs Lab en flottant, et seulement dans les masques.
   - A′ correspond à s = 1. A″ correspond à s = 2, **calculé depuis A** : jamais R2(R2(A)). On ne va jamais au-delà de A″.
   - Ce choix suit la vérification (« calculer en un passage depuis A préserve mieux la texture et la couleur »), mais elle ne l'a mesuré que pour R3s. Pour R2, elle a mesuré des pas itérés, utilisables jusqu'à deux. Compare donc s = 2 depuis A à R2(R2(A)) sur p03 à p05, et garde le meilleur.
3. **Option « Rajeunissement avancé »** : FRAN différentiel, dans le worker, sur l'ordinateur.
   - A_k = A + FRAN(a → a − 5k) − FRAN(a → a), où a est l'âge déclaré et FRAN(a → a) est mis en cache.
   - A′ : k = 1, soit −5 ans ; A″ : k = 2, soit −10 ans. Jamais plus de −10 ans.
   - Cible jamais sous 20 ans ; refus si l'âge déclaré est inférieur à 21 ans.
   - Chaque image clé est calculée **depuis A**.
   - Masquer l'intérieur de la bouche (FRAN blanchit et régularise les dents) et les accessoires.
   - Combiner avec R2 sûr.
   - Alignement par les repères MediaPipe.
4. **« Plus heureux » : non atteint.**
   - Par défaut, aucun sourire génératif.
   - Option possible, à décider (§10) : LivePortrait en « détente », avec un gain saturant ≤ 0,35 par image clé, seulement sur une bouche neutre, présenté honnêtement comme « détente » et non comme « sourire ».
   - Ne rien ajouter sur un visage qui rit déjà (p03).
5. **Progression.**
   - Images clés A (photo exacte), A′, A″, interpolées par le moteur (§4.14). Rapport pas maximal / pas médian mesuré : 1,4 à 1,9.
   - Curseur et animation A → A′ → A″ → retour.
   - Aperçu avant/après ; le taquin peut utiliser A′ ou A″.
6. **Garde-fous.**
   - Budget d'identité vérifié **hors ligne**, en QA (§8.3) : chaque image clé doit rester sous l'équivalent d'un morph de 8 à 13 % vers un inconnu (glintr100 : cos ≥ 0,95), et la chaîne entière sous l'équivalent de 13 à 19 % (cos ≥ 0,90). Recalibre ces équivalences avec SFace.
   - Étiquette visible sur A′ et A″, marquage des exports.
   - Vocabulaire : « un peu plus jeune », « plus détendu ». Aucune injonction de beauté.
   - Garder la texture, les grains de beauté et les proportions.
7. **Exclus** :
   - FRAN direct itéré ;
   - âge source tiré de FairFace ou de genderage ;
   - LivePortrait non saturé ;
   - GFPGAN ;
   - R2 itéré au-delà de deux pas ;
   - chaînes au-delà de A″.

### 4.14 Séquences d'images clés (communes aux Modes 1 et 2)

- **Contenu d'une image clé** :
  - portrait 768 sur blanc et portrait RGBA ;
  - repères recalculés, blendshapes, détourage et distance signée ;
  - paramètres : mode, intensité, couches, âge appliqué ;
  - identifiants et SHA-256 des modèles ;
  - drapeau « générée » ;
  - date.
  - Le format est en annexe C.
- **Interpolation** :
  - le moteur du §4.9 interpole chaque segment entre deux images clés consécutives ;
  - le curseur global u ∈ [0, 1] se répartit sur les segments ;
  - si le pas perçu varie trop (pas maximal / pas médian > 1,5), reparamétrer u à partir des mesures.
- **Extrémités** : u = 0 donne la photo A préparée exacte ; u = 1, la dernière image clé exacte.
- **Raccords** : un fondu court quand deux états ne coïncident pas, par exemple A réelle et LivePortrait à intensité 0.
- **Calcul** :
  - dans le worker, avec barre de progression et annulation ;
  - aucun rendu fictif pendant l'attente : afficher A et l'état du calcul.

### 4.15 Taquin [EXISTANT]

- **Déclenchement.**
  - « Créer le taquin » n'est actif que si l'image est utilisable. Sinon : « Création bloquée : … » ou « Création indisponible : capture d'abord deux visages détectés. »
  - L'animation est figée et les contrôles désactivés pendant le rendu (« Création du visage 768 × 768… »).
  - L'image est rendue en 768 × 768, dans l'état exact affiché : l'image figée si elle existe, sinon la dernière image animée, sinon la valeur du curseur.
  - En cas d'erreur : « Création impossible : … », puis l'animation reprend.
- **Grille.**
  - Toujours 4 × 4 : 16 positions, 15 pièces numérotées de 0 à 14 et une case vide (indice 15, en bas à droite dans l'état résolu).
  - Chaque pièce montre la partie correspondante de l'image entière.
  - Bordure fine blanche translucide, coins de 4 px.
  - Déplacement animé en 0,16 s, avec un easing.
- **Mélange.**
  - À la création et à chaque appui sur « Mélanger » : 180 coups légaux aléatoires à partir de l'état courant.
  - À chaque coup, la case vide échange sa place avec une voisine 4-connexe tirée au hasard, en excluant celle qu'elle vient de quitter. Le taquin est donc toujours soluble.
  - Le mélange remet le libellé « Voir la solution » et le fond du plateau en #070707.
- **Coup.**
  - Toucher une pièce voisine de la case vide la fait glisser.
  - Sinon, rien ; et rien non plus pendant l'affichage de la solution.
- **Victoire** : « Visage reconstitué. » en vert ; le message est masqué pendant l'affichage de la solution.
- **« Voir la solution » / « Revenir au jeu »** : bascule entre l'image entière et les pièces.
- **« Modifier le morphing »** : retour à l'écran de transformation. L'animation reprend doucement si elle tournait avant.
- **Pas de** compteur, de chronomètre, de clavier ni de glisser-déposer (options au §3.2).
- **Mélange des visages** : le taquin découpe **une seule image** déjà composée. Le mélange A/B se règle avant, par le curseur.
- **À ne pas confondre** :
  - « Alterné » est un préréglage du mode Régions ;
  - Progressif, Aléatoire, Pulsé et Explosif sont des styles d'animation de Régions ;
  - le « puzzle aléatoire » du volet p5 est un autre objet.
- **[NOUVEAU]** L'étiquette « Image modifiée par IA » reste visible sur le plateau, en superposition, hors des pièces, dès que l'image est transformée.

### 4.16 Étiquetage, export, archive privée, effacement [NOUVEAU]

- **Étiquette visible « Image modifiée par IA ».**
  - Text TOP superposé à toute image générée ou transformée : intermédiaires du morph, B du Mode 1, A′ et A″, images du diagnostic, plateau du taquin.
  - Elle est visible dès la première exposition et en permanence pendant l'animation.
  - Elle ne peut être masquée que sur une extrémité exacte (A ou B réels préparés) affichée à l'arrêt.
- **« Exporter l'image (étiquetée) »** :
  - PNG 768, avec l'étiquette incrustée [À VÉRIFIER avec l'utilisateur, §10] ;
  - marquage lisible par machine : C2PA et métadonnées IPTC/XMP de type de source numérique, écrites par le worker (§7.2) ;
  - nom sans donnée personnelle (par exemple `taquin-visage-AAAA-MM-JJ-hhmmss.png`) ;
  - dossier choisi par l'utilisateur (`ui.chooseFolder` ou `ui.chooseFile(load=False, …)`), jamais dans le projet ;
  - passe toujours un chemin explicite à `TOP.save()` : sans chemin, il écrit un fichier au nom par défaut dans `project.folder`, donc dans le dépôt.
- **« Exporter les deux scans (.zip) »** :
  - archive **v2** (annexe C), « Taquin-scans-prives-AAAA-MM-JJ.zip » ;
  - message : « Archive créée : enregistre-la dans un dossier privé. Pour restaurer ces scans, utilise « Réutiliser deux scans » sur le premier écran. »
  - L'application lit toujours la v1.
- **« Effacer mes données »** et **« Recommencer »** suppriment immédiatement :
  - photos, repères, détourages et images clés ;
  - caches du worker et dossier d'échange ;
  - TOPs et DATs de session.
  - Ils n'effacent pas les archives déjà enregistrées par l'utilisateur.
- **« Refaire les photos »** fait comme « Recommencer », mais garde les réglages d'animation.
- **Paramètres persistés** : seulement des préférences sans donnée de visage (vitesse, « Réduire les animations »).

### 4.17 Contrôles (synthèse)

| Contrôle | Écran | Effet | Composant TouchDesigner suggéré |
|---|---|---|---|
| Choix du parcours (3 boutons) | Accueil | ouvre le consentement du parcours | Button COMP, en radio |
| Cases de consentement, « Âge déclaré » | Consentement | débloquent la caméra et l'import ; l'âge est la seule source d'âge | Button COMP (toggle), Text COMP |
| Activer la caméra / Annuler l'attente | Captation | demande puis active la caméra | Button COMP |
| Démarrer le scan A/B ; Terminer ce scan | Captation | scan de 12,5 s ; validation de la session | Button COMP |
| Photo unique | Captation | une seule vue | Button COMP |
| Importer plusieurs photos ; Réutiliser deux scans depuis un ZIP privé | Captation, Accueil | import local par le worker | Button COMP + `ui.chooseFile()` / `ui.chooseFolder()` (un fichier ou un dossier à la fois, §4.5) |
| Changer caméra | Captation | périphérique suivant | Button COMP ou menu des Widgets |
| Conserver les différences d'expression (coché) | Captation | ignore la distance d'expression | Button COMP (toggle) |
| Recommencer ; Effacer mes données | tous | purge (§4.16) | Button COMP |
| Perspective (−100 à 100), Vue gauche/face/droite, Appliquer | Transformation | perspective commune | Slider COMP, Button COMP |
| Mode : Morphing complet / Surface 3D (/ Régions) | Transformation | moteur | Button COMP, en radio |
| Aspect Argile / Photos projetées ; Tourner ±25° ; Incliner ±20° ; Revenir de face | Transformation (3D) | inspection | Button COMP, Slider COMP |
| Mélange (0 à 100 %) | Transformation | position t | Slider COMP |
| Démarrer / Arrêter et figer / Reprendre doucement ; Vitesse (0,20 à 1,80×) | Transformation | animation | Button COMP, Slider COMP |
| Ouvrir le diagnostic ; Vérifier 25 · 50 · 75 % ; Transition 0/25/50/75/100 ; fond neutre | Transformation | diagnostic exact | Button COMP, menu |
| Réaligner automatiquement ; Créer le taquin ; Refaire les photos | Transformation | voir §4.10, §4.15 | Button COMP |
| Reprendre uniquement le visage 2 | Transformation | reprise de B | Button COMP |
| Exporter l'image (étiquetée) ; Exporter les deux scans (.zip) | Transformation | voir §4.16 | Button COMP |
| Intensité de l'expression contraire (0 à 100 %) ; couches Âge / Coiffure (grisée) ; Calculer les images clés | Mode 1 | voir §4.12 | Slider COMP, Button COMP |
| Étapes A′ seule / A′ puis A″ ; Rajeunissement avancé (ordinateur) | Mode 2 | voir §4.13 | Button COMP |
| Pièces ; Mélanger ; Voir la solution / Revenir au jeu ; Modifier le morphing | Taquin | voir §4.15 | GLSL TOP + clic sur panneau |
| Réduire les animations | réglages | bloque le démarrage automatique et suspend l'animation | Button COMP (toggle) |

### 4.18 Cycle de vie et robustesse

- **Numéro de génération.** Chaque opération asynchrone (analyse, préparation, image clé, export) en porte un. Un résultat périmé est ignoré : une préparation interrompue ne remplace jamais la paire courante par une demi-paire.
- **Caméra.** Elle s'arrête quand on quitte l'écran de captation, sur « Effacer » et à la fermeture.
- **Fermeture et démarrage.** À la fermeture, le worker est arrêté et le dossier d'échange purgé. Au démarrage, les dossiers d'échange laissés par une session interrompue sont purgés.
- **Panne du worker.** Message clair, redémarrage automatique, aucune image fictive.
- **Fenêtre.** Un redimensionnement recalcule la mise en page de l'aperçu et du plateau, sans relancer les calculs. « Réduire les animations » bloque le démarrage automatique et suspend l'animation en cours ; le bouton d'animation reste utilisable.
- **Accessibilité.** [À VÉRIFIER] Les panneaux de TouchDesigner ne semblent pas exposés à VoiceOver (aucune source ne l'affirme ni ne le dément) : teste-le, et signale la limite dans la documentation si elle se confirme. Prévois de grands caractères, un contraste élevé et des messages d'état explicites. Les raccourcis clavier sont optionnels (§10).

---

## 5. Architecture TouchDesigner

### 5.1 Plateforme et contraintes

- **Version.**
  - TouchDesigner **2025.33230** (build officielle du 01/09/2026), arm64 natif, macOS 13 au minimum.
  - Une build Intel 2025.32460 est aussi installée : ne l'utilise pas.
  - Ne change jamais de build en cours de projet : un .toe reste lié à la build qui l'a sauvegardé.
- **Python embarqué : 3.11.15.**
  - Fournis : numpy 2.1.2, OpenCV (cv2), requests, PyYAML, depthai, pip.
  - **Absents : onnxruntime et mediapipe.**
- **Signature de l'application.**
  - Runtime durci, avec les droits `disable-library-validation` et `device.camera`.
  - Des bibliothèques natives tierces peuvent donc se charger.
  - macOS demande l'autorisation pour la caméra.
- **GPU : Vulkan → MoltenVK → Metal.**
  - Pas de geometry shaders ; les compute shaders sont sûrs.
  - Au plus 128 textures d'instance sur macOS.
- **Indisponible sur Mac.**
  - Tout ce qui dépend de CUDA ou de Nvidia : Face Track CHOP/SOP, Video Stream Out TOP (donc aucun flux RTSP, RTMP, SRT ou WebRTC sortant), StreamDiffusionTD.
  - Multi Touch In DAT.
  - Plein écran exclusif.
  - Spout ; à la place, Syphon, limité au RGBA 8 bits.
- **Licences TouchDesigner.** Celle de l'utilisateur est inconnue (§10).
  - **Non-Commercial :**
    - usage non rémunéré ;
    - **images plafonnées à 1280 × 1280**, entrée caméra comprise (sauf les images de 1 ou 2 px de haut) ;
    - pas de Shared Mem ;
    - pas d'export H.264/H.265 ;
    - le TouchPlayer gratuit affiche un panneau et demande confirmation avant la caméra et le réseau.
  - **Commercial ou Pro :** obligatoires dès qu'il y a rémunération ; seule la Pro rend un .toe privé.
  - **Export vidéo :** sur macOS, seul le H.264 est pris en charge, en licence Commercial ou Pro. ProRes, PNG, TIFF et EXR restent disponibles.
- **Conception par défaut** compatible avec la licence Non-Commercial :
  - aucun TOP au-delà de 1280 px (le 768 canonique et le 1024 de FRAN passent) ;
  - pas de Shared Mem ;
  - exports en PNG ou ProRes.

### 5.2 Arborescence du réseau

**Règles de structure :**
- renomme `/project1` en un COMP racine, par exemple `/app` ;
- ne crée rien dans `/`, `/local`, `/sys` ou `/ui` ;
- un sous-COMP par rôle ;
- chaque COMP est un Base COMP (ou un Container COMP pour l'interface) :
  - ses **Custom Parameters** forment son interface publique ;
  - une **extension Python** porte son comportement ;
  - il est externalisé en `.tox` (« Enable External .tox », chemins relatifs au .tox) ;
- références par `parentshortcut` et `parent.<nom>`, jamais par chemins absolus ;
- noms de paramètres personnalisés : majuscule initiale puis minuscules (règle de TouchDesigner).

| COMP | Rôle | Opérateurs principaux | Extension (exemples de membres promus) |
|---|---|---|---|
| `app` (racine, `parentshortcut` App) | machine d'états des parcours, session, génération, purge globale | Execute DAT (démarrage, fermeture, pré-sauvegarde) | `AppExt` : `Go(ecran)`, `Purge()`, `Generation` |
| `consentement_etiquetage` | consentements par personne, trace locale, règles d'étiquetage | Text TOP (étiquette) | `ConsentExt` : `Autorise(personne)`, `Retire(personne)`, `DoitEtiqueter(etat)` |
| `capture` | caméra, cadrage carré 768, échantillonnage ≤ 3 Hz, scan, rétention des vues | Video Device In TOP, Movie File In TOP, GLSL TOP (recadrage, guide) | `CaptureExt` : `Demarrer()`, `Scan(visage)`, `PhotoUnique()` |
| `suivi` (optionnel) | plugin MediaPipe TouchDesigner (temps réel) | MediaPipe.tox (externe), Cache TOP | — |
| `worker_ia` | lancement, santé, file de tâches, échanges | WebSocket DAT, Folder DAT, Movie File In TOP | `WorkerExt` : `Demande(type, données)`, `Annule(id)`, `Arrete()` |
| `reperes` | repères, blendshapes, matrices, pose Procrustes, qualité | Script SOP (affichage de contrôle) | `ReperesExt` (données en attributs Python) |
| `preparation` | portraits préparés, RGBA, couleurs prolongées, distances signées, bandes basses, calques | Movie File In TOP (16 bits), GLSL TOP | `PrepExt` : `PreparePaire()` |
| `morph2d` | géométrie, garde, rendu GPU, extrémités, animation | Script SOP, Geometry COMP, GLSL MAT, Camera COMP (orthographique), Render TOP (plusieurs tampons de couleur), Render Select TOP, GLSL TOP, Timer CHOP | `MorphExt` : `T`, `Garde()`, `Fige()` ; drapeaux en paramètres |
| `surface3d` | maillage 3D, argile, photos projetées, inspection | Script SOP, Geometry COMP, GLSL MAT, Camera COMP, Render TOP | `Surface3DExt` |
| `sequence` | images clés et interpolation des Modes 1 et 2 | (utilise `morph2d`) | `SequenceExt` : `U`, `Segments` |
| `mode1_oppose` | cibles antagonistes, demandes d'images clés | — | `Mode1Ext` |
| `mode2_embellir` | R2 sûr sur le GPU, demandes FRAN | GLSL TOP (plusieurs passes) | `Mode2Ext` |
| `taquin` | modèle du jeu, rendu, interaction | GLSL TOP, Container COMP, Panel Execute DAT, Timer CHOP | `TaquinExt` : `Melanger()`, `Jouer(case)`, `Solution()` |
| `diagnostic` | rendus exacts 25/50/75, rangées, écarts, pixels synthétisés | GLSL TOP, Render TOP | `DiagExt` |
| `export` | PNG étiqueté, demandes de marquage, ZIP v2 | Movie File Out TOP ou TOP.save | `ExportExt` |
| `ui` (Container COMP) | écrans, mise en page, thème | Container COMP, Button COMP, Slider COMP, Text COMP, Widgets, Panel Execute DAT, Window COMP | `UIExt` |
| `tests` (développement) | tests de fumée au démarrage | Execute DAT, Perform CHOP | `TestsExt` |

**Comportement des extensions :**
- les membres en majuscule sont promus ;
- `ext0object` est réglé en constante ;
- `onInitTD` s'exécute en fin d'initialisation, `onDestroyTD` à la réinitialisation ;
- pour les propriétés dont dépendent des expressions : `TDF.createProperty` (TDFunctions) ; tester `extensionsReady` dans les expressions ;
- **jamais StorageManager** (TDStoreTools) pour des données de session : il range ses valeurs dans le stockage de l'opérateur, conservé entre les sauvegardes, donc dans le .toe. La documentation elle-même renvoie à `createProperty` quand on n'a pas besoin de cette persistance.

**État de session** : il vit dans les attributs des extensions, jamais dans `op.store()` ou `fetch()`, qui sont sérialisés dans le .toe.

**Fonctions sans état** : dans des modules `.py` purs, partagés avec les tests et le rendu de référence.

### 5.3 Flux de données

```
[Consentement] ──autorise──▶ [capture] Video Device In TOP ──(≤ 3 Hz, JPEG 768)──▶ [worker_ia]
[Import photos / ZIP v1] ─────────────────────────────────────────────────────────▶ [worker_ia]
      (décodage, EXIF, HEIC, détection MediaPipe IMAGE, recadrage 768, qualité)
[worker_ia] ──repères 478 + blendshapes + matrice + qualité──▶ [reperes] ──▶ session (vues retenues)
session ──paire──▶ [worker_ia] segmentation ──▶ [preparation] alpha, distances, couleurs prolongées,
                                                bandes basses, calques ──▶ portraits préparés (extrémités)
[preparation] + [reperes] ──▶ [morph2d] géométrie + garde + rendu GPU ──▶ image(t)
[mode1] / [mode2] ──▶ [worker_ia] LivePortrait / FRAN (ou R2 en GLSL local) ──▶ images clés
      ──▶ [preparation] ──▶ [sequence] ──▶ [morph2d] ──▶ image(u)
image affichée ──▶ [consentement_etiquetage] étiquette ──▶ [ui] aperçu ──▶ [taquin] / [diagnostic] / [export]
```

**Capture.**
- Par défaut, toutes les analyses qui alimentent des données conservées passent par le worker : mediapipe 1.2.3 (Python), même modèle `face_landmarker` float16 que la V20.
- On garde ainsi un seul détecteur pour la caméra, les imports, les archives et les images clés.
- Le plugin MediaPipe TouchDesigner sert seulement au retour visuel en direct, en option.
- Sur Mac, c'est son Chromium intégré qui ouvre la webcam. Pour qu'il analyse un TOP de TouchDesigner, il faudrait passer par Syphon, OBS et une caméra virtuelle : à éviter.
- Intégration du plugin : en `externaltox`, avec `savebackup=False` et `reloadcustom=False`, et jamais copié avec `copyOPs()`.
- Méthode : faire circuler les repères, vérifier sur le flux réel qu'ils tombent au bon endroit (axes, miroir, ordre), construire le masque, puis ajouter l'effet en dernier.
- Latence d'au moins 3 trames, à compenser par un Cache TOP et le marqueur de trame.
- [À VÉRIFIER, jalon 0] Le Video Device In TOP et le Chromium du plugin peuvent-ils ouvrir la même caméra en même temps ?

### 5.4 Opérateurs et usages

Liste confirmée par la recherche. Vérifie les noms exacts des paramètres avant de construire (§5.10).

- **Capture** :
  - Video Device In TOP : paramètre `driver` = `avfoundation`, puis `device`, `active`, `signalformat` ; `inputpixelformat` ne sert qu'à certaines cartes d'acquisition (Blackmagic) ;
  - Movie File In TOP : `.jpg`, `.png`, `.tif`, `.exr`, pas de HEIC ; il sert aussi à relire les résultats du worker.
- **Échanges** :
  - WebSocket DAT, client vers le worker ;
  - TCP/IP DAT et OSC In DAT, en variantes ;
  - Folder DAT, pour surveiller le dossier d'échange ;
  - Syphon Spout In/Out TOP et NDI In/Out TOP, pour des usages optionnels ;
  - Web Server DAT, seulement pour une option iPhone (TLS, authentification, réseau local).
- **Calcul hors du fil principal** : Thread Manager (TDTask, hooks exécutés sur le fil principal) ; Engine COMP (processus TouchEngine séparé, en variante).
- **Maillage et rendu** :
  - Script SOP, qui construit en Python le maillage triangulé avec ses UV, une fois par paire, jamais à chaque trame (une boucle Python par sommet et par trame ferait chuter la cadence) ;
  - Geometry COMP ;
  - GLSL MAT : vertex shader qui interpole A → B, pixel shader qui mélange ;
  - Constant MAT, pour un placage simple ;
  - Camera COMP : orthographique pour la 2D, perspective ou orthographique pour l'inspection 3D ;
  - Render TOP, avec « # of Color Buffers », et Render Select TOP ;
  - Render Pick DAT, si un rendu par instances est choisi.
- **Images** :
  - GLSL TOP, en mode pixel ou compute, avec Num Passes ;
  - Remap TOP, pour un warp par carte en 16 ou 32 bits ;
  - Cross TOP et Composite TOP (entrée 0 au premier plan, entrée 1 en fond) ;
  - Cache TOP ;
  - Feedback TOP, optionnel ;
  - Text TOP, pour l'étiquette ;
  - Script TOP, qui réinjecte une image numpy avec `copyNumpyArray()` ;
  - Movie File Out TOP.
- **Temps et mesure** : Timer CHOP ; Perform CHOP ; Shuffle CHOP, si des repères passent par des tableaux GLSL.
- **Interface** :
  - Container COMP (Align, Fill, Background TOP) ;
  - Button COMP ;
  - Slider COMP ;
  - Text COMP, car le Field COMP est déprécié ;
  - Widgets (Palette > UI > Basic Widgets), sans modifier leurs réseaux internes ;
  - Panel Execute DAT, Panel CHOP, Replicator COMP ;
  - Window COMP et Perform Mode (`project.performOnStart`, `performWindowPath`).
- **Projet** :
  - Execute DAT et Parameter Execute DAT ;
  - Text DAT en « Sync to File » (`syncfile`) ;
  - Base COMP en `externaltox` ;
  - TDPyEnvManager, seulement en variante, pour un environnement Python dans TouchDesigner.
- **API Python** (vérifiée dans l'aide de la build 2025.33230) :
  - `TOP.numpyArray(delayed=True)` : lecture sans blocage, résultat à l'appel suivant (tester `None`) ; les valeurs sont toujours en flottant ;
  - `TOP.save(path, asynchronous=True, createFolders=False, quality=1.0, metadata=[])` : toujours avec un chemin explicite ;
  - `TOP.saveByteArray('.png' | '.jpg' | '.exr', quality=…, metadata=[…])` ;
  - `ui.chooseFile(load=True, start=None, fileTypes=None, title=None)` et `ui.chooseFolder(title=…, start=None)` ;
  - `project.performOnStart`, `project.performWindowPath`, `project.realTime`.
- **Hors de cette liste** : tout opérateur absent ici (par exemple un sélecteur de TOP, une table DAT ou un filtre de flou) doit être vérifié dans la documentation avant usage, et signalé dans le rapport.

### 5.5 Conventions GPU sur Mac

- **GLSL 4.60**, sans ligne `#version`. Toute couleur écrite passe par `TDOutputSwizzle()`.
- **GLSL TOP.**
  - Variables fournies : `sTD2DInputs[]`, `uTD2DInfos[]`, `uTDOutputInfo`, et `vUV` quand il n'y a pas de vertex shader.
  - En mode compute : écriture par `TDImageStoreOutput()`.
  - Les erreurs de compilation apparaissent dans un Info DAT.
- **GLSL MAT : attributs** (d'après « Write a GLSL Material », aide de la build 2025.33230).
  - Fonctions fournies dans le vertex shader : `TDPos()`, `TDNormal()` et `TDTexCoord(uint couche)` pour chaque couche de coordonnées de texture.
  - Second jeu d'UV (uvB) : une seconde couche d'UV du SOP (uv[1]), lue par `TDTexCoord(1)`.
  - Autres attributs par sommet (zA, zB, distances, confiances…) : à déclarer sur la page **Attributes** du GLSL MAT, puis à lire par `TDAttrib_<nom>()`.
  - Plusieurs tampons de couleur : dans le pixel shader, des sorties `layout(location = 1, 2…) out vec4 …`. Règle `# of Color Buffers` (`numcolorbufs`) sur le Render TOP, puis récupère chaque tampon avec un Render Select TOP (`colorbufindex`). Même principe pour le GLSL TOP.
  - Confirme ces noms avec `td_get_docs` ou `td_get_par_info` avant de construire.
- **Formats de pixel.**
  - Les données échantillonnées (couleurs prolongées, distances, poids, bandes basses) sont en **16 bits float**.
  - Le 32 bits float impose le filtrage Nearest partout : évite-le pour tout ce qui est échantillonné.
  - Fixe le format dès la source, car `useinput` propage le format d'entrée.
  - Un TOP d'entrée non connecté sort du noir en 128 × 128 : vérifie toujours les entrées.
- **Couleur.**
  - TouchDesigner ne convertit rien par défaut (« Pass-Through »). C'est un choix par projet (`project.workingColorSpace`).
  - Garde ce mode et fais les conversions sRGB ↔ linéaire ↔ OKLab explicitement dans les shaders, comme dans le rendu de référence.
  - N'active pas de Working Color Space : les TOPs d'entrée convertiraient les fichiers et la caméra (sRGB supposé), les textures 8 bits seraient stockées avec une courbe sRGB, et les .tox tiers prévus pour le Pass-Through, comme le plugin MediaPipe, pourraient se comporter autrement. L'exactitude des extrémités ne serait plus garantie.
- **Mipmaps.**
  - Filtrage trilinéaire avec un biais LOD de −0,5 ; sans biais, le prototype perdait 5 dB.
  - Dans un TOP : page Common, `Input Smoothness` (`inputfiltertype`) = `Mipmap Pixels`. Dans un MAT : les cartes sont échantillonnées en « Mipmap Linear » par défaut (réglable par le « + » de chaque carte). Dans un shader, passe le biais à l'échantillonnage : `texture(s, uv, -0.5)`.
  - Les mipmaps coûtent 33 % de mémoire GPU en plus par texture.
  - Le prototype n'a testé mipmaps et biais qu'en Surface 3D : en 2D, mesure leur effet (netteté et extrémités) avant de les garder.
- **Performance.**
  - Tout reste sur le GPU.
  - Pas de numpy pixel par pixel dans un Script TOP.
  - Pas de `numpyArray()` à chaque trame.
  - Mesure avec le Perform CHOP.

### 5.6 Worker IA local (processus Python séparé)

**Pourquoi un processus séparé :**
- LivePortrait et FRAN prennent plusieurs secondes et ont de grosses dépendances ;
- mediapipe 1.2.3 amène `opencv-contrib-python` et matplotlib, qui entreraient en conflit avec le cv2 de TouchDesigner ;
- une inférence dans un callback figerait l'interface.

**Environnement.**
- Python 3.12 en venv. Validé sur cette machine : onnxruntime 1.32.0 avec CoreML EP, numpy 2.x, `opencv-python-headless` 5.1, Pillow 13.
- mediapipe 1.2.3 (roue macOS arm64, Apache-2.0) a déjà été installé dans un environnement d'étude avec `cv2` fonctionnel.
- Versions figées dans `requirements.txt`, avec empreintes (`--require-hashes`).
- Si mediapipe et onnxruntime entrent en conflit, sépare deux processus : vision et génératif.
- La roue onnxruntime exige macOS 14 ou plus.

**Lancement depuis TouchDesigner.**
- `subprocess.Popen`, sans attendre la fin, sans tube qui puisse se remplir, dans une session détachée.
- Le handle est gardé dans `WorkerExt`, jamais dans le stockage de l'opérateur.
- Arrêt à la fermeture (Execute DAT).
- Chien de garde : ping et redémarrage.
- Variante : un Engine COMP, si une partie doit rester dans un .tox.

**Canal de communication.**
- WebSocket sur `127.0.0.1` uniquement, port aléatoire et jeton tiré au lancement.
- Messages JSON (annexe C) ; le WebSocket DAT de TouchDesigner est le client.
- Pour les images : fichiers dans un **dossier d'échange privé**.
  - Ce dossier se trouve dans le répertoire temporaire de l'utilisateur, avec des droits 0700 et des noms aléatoires, **hors du projet et du dépôt**.
  - Écriture par `TOP.save(chemin, asynchronous=True)`, toujours avec un chemin explicite dans ce dossier (vérifie `isCompleted()` avant d'annoncer le fichier) ; relecture par un Movie File In TOP, déclenchée par un message ou par le Folder DAT.
  - PNG 8 bits pour les photos, PNG 16 bits pour les distances et les poids. [À VÉRIFIER] Le Movie File In TOP lit-il un PNG 16 bits sans perte de précision ? Sinon, passe par l'EXR (16 ou 32 bits flottant).
  - Pour l'analyse caméra (≤ 3 Hz), préfère envoyer les octets JPEG par le WebSocket (`TOP.saveByteArray('.jpg')`), pour ne rien écrire sur le disque. Le WebSocket DAT envoie des trames binaires avec `sendBinary(contenu)` (et du texte avec `sendText`). À défaut, utilise un fichier temporaire, effacé dès sa lecture.
  - **Le WebSocket DAT garde les messages reçus dans sa table** (100 par défaut ; paramètres `Clamp Output` et `Maximum Lines`). Des repères ou des blendshapes y resteraient, et le contenu d'un DAT peut être sauvegardé avec le projet. Règle `Maximum Lines` au minimum, vide la table après chaque message (`par.clear.pulse()`), ou fais passer les repères par un fichier du dossier d'échange et n'envoie que son identifiant.
- Syphon (8 bits) et NDI ne servent pas au flux principal.

**Fils d'exécution.**
- Les callbacks du WebSocket DAT tournent sur le fil principal : garde-les légers.
- Ne lis et n'écris jamais un OP, un COMP ou un paramètre depuis un autre fil.
- Si du Python lourd doit tourner dans TouchDesigner, passe par le Thread Manager (hooks de fin et d'erreur sur le fil principal). Évite les `threading.Thread` maison, surtout pour les accès réseau, et n'en laisse jamais un toucher aux opérateurs.

**Tâches.** Chaque tâche porte :
- un identifiant et un numéro de génération ;
- une progression (`progress`) ;
- un statut annulable (`cancel`) ;
- des erreurs rédigées en français.

**Journaux.** Aucune image, aucun repère, aucun chemin de fichier de visage dans les journaux : seulement des durées, des tailles et des codes.

**Modèles.**
- Téléchargés une fois, par un script, depuis les URL officielles (§6).
- Empreinte SHA-256 vérifiée à chaque démarrage.
- Rangés hors de Git.
- Sessions ONNX créées à la demande et libérées après usage.

### 5.7 Confidentialité à l'intérieur de TouchDesigner

- **Verrouillage.** Ne verrouille jamais (Lock) un TOP, un CHOP ou un DAT qui contient un visage ou des repères : un opérateur verrouillé est sauvegardé dans le .toe ou le .tox.
- **DATs.** Le contenu d'un DAT est sauvegardé avec le projet. Garde donc les données de visage dans les attributs des extensions, et alimente les opérateurs par des opérateurs scriptés (Script SOP, Script TOP), recalculés et non sauvegardés.
- **Paramètres.** Les valeurs de paramètres sont sauvegardées : n'y range aucune donnée de visage. Les paramètres de fichier qui pointent vers le dossier d'échange (Movie File In TOP…) sont remis à vide avant la sauvegarde.
- **Avant chaque sauvegarde du .toe :**
  - une routine de pré-sauvegarde vide tous les opérateurs de session, dont la table du WebSocket DAT. Le gabarit d'Execute DAT de la build 2025.33230 fournit `onProjectPreSave()` et `onProjectPostSave()`, à activer par le bouton correspondant de l'Execute DAT (nom exact du paramètre à confirmer avec `td_get_par_info`) ;
  - un test rouvre le .toe sauvegardé et vérifie qu'il ne contient aucune donnée de visage.
- **Plantages.** Après un plantage, TouchDesigner peut proposer d'enregistrer un `CrashAutoSave` (.toe) et un fichier `.dmp`. Ils peuvent contenir des données de séance : ne les envoie jamais, exclus-les de Git et supprime-les après usage.
- **Toi, l'IA.** Si tu es servie à distance (le cas le plus courant), tout ce que tu lis passe par ton contexte, donc hors de l'ordinateur. Avec une capture privée, ne prends aucune capture d'écran ni aucune capture de viewer (`td_get_screenshot`, `td_get_screen_screenshot`), ne lis aucune statistique d'image (`stats=true`), aucun fichier d'image, de repères ou de blendshapes, et aucune sortie de commande qui en contienne. Pour une vérification visuelle, utilise p03 à p05 ; avec une capture privée, demande à l'utilisateur de regarder lui-même et de te décrire le résultat.
- **Sauvegarde par le MCP.** Utilise le helper `safe_save`, plutôt qu'un `project.save()` nu, qui peut ouvrir une fenêtre bloquante.
- **Sauvegardes automatiques.** Les dossiers `Backup/` et les copies `.N.toe` sont exclus de Git (§5.8).
- **Rien n'est écrit dans le dossier du projet** pendant une séance : seulement dans le dossier d'échange et dans les dossiers choisis par l'utilisateur pour ses exports.
- **Aucune connexion réseau sortante** pendant une séance, hors téléchargement initial des modèles. Contrôle-le en recette.

### 5.8 Organisation Git

Proposition, à confirmer (§10) : un sous-dossier `touchdesigner/` du dépôt, sur une branche dédiée, ou un dépôt séparé.

```
touchdesigner/
  MakePuzzle.toe            # lanceur mince ; toute la logique dans les .tox
  components/               # un .tox externe par COMP (Enable External .tox, chemins relatifs)
  src/ext/                  # extensions Python (Text DAT en syncfile)
  src/glsl/                 # shaders (.vert, .frag, .glsl partagés : oklab, morph, taquin, r2…)
  src/lib/                  # modules Python purs (géométrie, Procrustes, garde, taquin, archive, OKLab)
  worker/                   # worker.py, protocole, requirements.txt (empreintes), models.json (URL + SHA-256)
  reference/                # rendu CPU de référence (numpy)
  tests/                    # pytest : lib, référence, parité, archive, taquin, règles
  docs/                     # README, ARCHITECTURE, CONFIDENTIALITE, LICENCES-MODELES, qa/Jn.md, PROGRESS.md
  .gitignore                # Backup/, *.[0-9]*.toe, CrashAutoSave*, *.dmp, models/, .venv/, échanges, exports, work/, private-scans/, qa-private/
```

- **Attention, GitHub Pages.** Dans le dépôt actuel, le workflow `.github/workflows/pages.yml` publie **toute la racine du dépôt** (`path: .`) à chaque poussée sur `main` ; il lance aussi les tests Node sur les pull requests vers `main`. Un dossier `touchdesigner/` fusionné dans `main` serait donc publié tel quel, avec ses fichiers. Ne fusionne jamais sans accord (§9.2) et signale ce point à l'utilisateur avant toute fusion (§10, question 17).

- Pour éditer dans VS Code, mets les Text DAT en « Sync to File » ; TDPyEnvManager fournit un exemple de configuration.
- Garde des chemins relatifs à `project.folder`.
- TouchDesigner ne sauvegarde pas tout seul.
- **Ne jamais committer** :
  - poids de modèles, archives, captures et rendus de visages privés ;
  - environnements virtuels.
- **Rendus de p03 à p05** : seulement avec l'accord de l'utilisateur, avec les crédits et la licence (§8.1).

### 5.9 Budgets de performance sur M3

Ce sont des cibles à mesurer, pas des garanties.

| Élément | Cible | Base connue |
|---|---|---|
| Interface et aperçu | 60 i/s, jamais moins de 30 ; aucune trame au-delà de 33 ms | V20 web : 15 à 20 i/s |
| Rendu du morph en 768² (GPU) | ≤ 4 ms par image | V20 WebGL à 384 px : 1,7/2,5 ms (p50/p95) |
| Analyse caméra | ≤ 1 toutes les 330 ms ; latence du worker ≤ 150 ms | V20 : 330 ms |
| Préparation d'une paire | ≤ 2 s (2 segmentations, distances, push-pull, bandes, calques, garde à 33 positions) | garde en JS : +2,3 ms en 2D, +6,7 ms en 3D |
| R2 sûr (Mode 2) | ≤ 50 ms par image clé | numpy : 0,10 s |
| FRAN, option (Mode 2) | ≤ 15 s pour A′ + A″ (3 appels en 1024²) | Chrome WebGPU : 2,6 s par appel ; CPU 4 fils sous charge : 10,6 s |
| LivePortrait (Mode 1) | ≤ 60 s pour 5 images clés, avec progression et annulation | Chrome WebGPU : 9,2 s par appel du générateur |
| Mémoire | TouchDesigner + worker ≤ 8 Go au pic | FRAN dans Chrome : 2,4 Go de mémoire GPU |
| Démarrage | interface prête en ≤ 10 s ; modèles chargés à la demande | — |
| Plugin MediaPipe (option) | `realTimeRatio` ≥ 1 en 720p ; latence mesurée et compensée | ≥ 3 trames de délai |

Mesure les budgets avec le Perform CHOP, ou `td_get_perf` par le MCP, et dans le worker. Rapporte p50 et p95.

### 5.10 Si tu pilotes TouchDesigner par le serveur MCP « twozero »

**Avant toute action dans TouchDesigner, lecture comprise :**
- lis en entier `td_get_hints('bootstrap')` puis `td_get_hints('manual')` ;
- appelle `td_list_instances`.

**Pendant la recherche préalable et la relecture, aucune instance n'était connectée.** Aucun topic de hints n'a donc été lu, et `td_get_par_info` n'a rien confirmé. Une partie des noms a été vérifiée dans l'aide hors ligne officielle de la build 2025.33230, ce qui est indiqué à chaque fois ; confirme quand même les autres.

**Topics à lire selon la tâche :**
- `construction` avant tout montage de plusieurs opérateurs, `connections` avant le câblage, `parameters` avant de toucher des paramètres inconnus ;
- `verify_plan` dès le premier appel qui modifie le projet (boucle voir → construire → relire → annuler) ;
- `tops` et `glsl` pour les shaders ;
- `scripting` et `undo` pour les extensions (le helper `safe_save` est dans `scripting`) ;
- `subprocess` avant tout `subprocess` ;
- `networking` ;
- `ui_building`, `panel_layout`, `panel_values`, `ui_analysis` et `lister` pour l'interface ;
- `3d` et `pop_basics` ;
- `optimization`, `cooking` et `flags` pour les performances ;
- `file_and_instance` et `rudiments` ; `screenshots` pour les captures, dans les limites du §5.7.

**Méthode :**
- ouvre le réseau cible par `td_navigate_to` avant d'y créer des opérateurs, pour que l'utilisateur voie la construction ;
- `viewer` activé sur les opérateurs créés, sauf les DATs ; noms explicites, jamais `base1` ou `chop1`.

**Vérifications :**
- confirme chaque nom de paramètre avec `td_get_par_info` ou `td_get_docs` ;
- vérifie avec `td_get_errors`, `td_get_perf` et `td_audit_panel` avant de déclarer une interface finie.

**Interdits :**
- n'utilise jamais `td_hub_write` ni aucun téléversement ;
- `td_hub` en lecture : tu peux explorer le catalogue, mais tu ne télécharges un composant tiers qu'avec l'accord de l'utilisateur et après avoir vérifié sa licence ;
- ne mets jamais une image de visage dans une requête, un rapport ou un partage ;
- aucune capture d'écran ni lecture de pixels d'une capture privée (§5.7) : cela enverrait un visage hors de l'ordinateur.

---

## 6. Modèles d'IA

### 6.1 Modèles du produit et de la recette

| Modèle | Rôle | Source | Taille ; SHA-256 | Licence | Statut |
|---|---|---|---|---|---|
| MediaPipe `face_landmarker.task` (float16/1) | 478 repères, 52 blendshapes, matrice 4 × 4 | https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task | 3 758 596 o ; `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` (calculée, pas d'empreinte publiée) | Apache-2.0 | produit |
| MediaPipe `selfie_multiclass_256x256` (float32/1) | segmentation en 6 classes | https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/1/selfie_multiclass_256x256.tflite | à calculer | Apache-2.0 [À VÉRIFIER : carte du modèle] | produit |
| Paquet `mediapipe` 1.2.3 (PyPI) | exécution de MediaPipe dans le worker (modes IMAGE et VIDEO) | PyPI | roue de l'étude `py3-none-macosx_11_0_arm64` (indépendante de la version de Python, utilisée sous Python 3.12) : 38 679 054 o ; `077ef409d79ef274b076d47a744018af5f7487c09a1d237e9d2f707d33e39867` | Apache-2.0 | produit |
| Modèle canonique MediaPipe (`canonical_face_model.obj`, `face_model_with_iris.obj`) et métadonnées Procrustes | pose, bobinage, maillage 3D | dépôt `google-ai-edge/mediapipe`, `mediapipe/modules/face_geometry/data`. Les métadonnées Procrustes sont `geometry_pipeline_metadata_landmarks` : version binaire `.binarypb` dans `face_landmarker.task`, d'après le prototype ; [À VÉRIFIER] nom de la version texte dans le dépôt. Les 33 indices et poids sont recopiés en annexe A. | — | Apache-2.0 | produit |
| Topologie MediaPipe 0.10.35 (852 triangles, ovale de 36 points) | maillage 2D | dépôt de l'appli : `qa/internet-five/mediapipe-topology.json` + `mediapipe-LICENSE.txt` | — | Apache-2.0 | produit |
| LivePortrait ONNX : `live_portrait_feature_extractor` | volume d'apparence | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_feature_extractor.onnx | 3 354 251 o ; `980d26afc9af6d1b6c946329df08b89a4a8582c9bb668d9475f5254e69434d15` | MIT (KwaiVGI/LivePortrait) | produit (Mode 1) |
| `live_portrait_motion_extractor` | pose, échelle, translation, expression, points implicites | …/models-3.0.0/resolve/main/live_portrait_motion_extractor.onnx | 112 636 642 o ; `ef4a00ff50d5d864994eeecb226dc3b298e62afacec8fa4fc8b912835ec4b0ab` | MIT | produit |
| `live_portrait_generator` | déformation et décodeur (512²) | …/models-3.0.0/resolve/main/live_portrait_generator.onnx | 222 263 347 o ; `db9274114fed504226c5921fc736b9558505e68682e7448631aea7b62cb3048a` | MIT | produit |
| `live_portrait_stitcher` | recollage des points | …/models-3.0.0/resolve/main/live_portrait_stitcher.onnx | 193 259 o ; `c6683427edf3e0c3a86e61b1dea1e6dad56c557f5e711fec93966cfb34fd5f87` | MIT | produit |
| `live_portrait_eye_retargeter` / `live_portrait_lip_retargeter` | ouverture des yeux et des lèvres | …/models-3.0.0/resolve/main/live_portrait_eye_retargeter.onnx et …_lip_retargeter.onnx | 581 421 o ; `13cf8b06f0a314e6e65b4a47fea5ce270edb79cd54359c4d273f2c139820276b` — 151 022 o ; `0f5b76344d0bfbb44c8a0b1ec57a4a7c36fd38db530338777a48c4a33a02d71f` | MIT | produit |
| FRAN `fran.onnx` | rajeunissement (U-Net, entrée 1024² figée) | https://huggingface.co/facefusion/models-3.6.0/resolve/main/fran.onnx | 130 785 959 o ; `725bb979bda169e0469de31d35ded1f6fcca3413440564d375c92c863570933b` | code MIT (ry-lu, réimplémentation non officielle) ; poids MIT selon FaceFusion ; **brevet US 12,307,616 B2** ; données issues de StyleGAN3 et SAM, non commerciales | **option désactivée par défaut**, en local seulement |
| SFace `face_recognition_sface_2021dec.onnx` | QA hors ligne uniquement : budget d'identité | https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx | 38 696 353 o ; `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` | Apache-2.0 | **jamais dans le produit** |
| Plugin MediaPipe TouchDesigner v0.6.1 | suivi temps réel (option) | github.com/torinmb/mediapipe-touchdesigner (releases) | — | MIT | option |
| onnxruntime 1.32.0 (roue cp311/cp312 macOS arm64, CoreML EP inclus) | inférence | PyPI | — | MIT | worker |

**Remarques.**
- **Dépôts Hugging Face de FaceFusion.** Ils ne déclarent aucune licence. Garde l'attribution MIT de LivePortrait et cite la provenance.
- **Formules du « face editor » de FaceFusion.** Le code de FaceFusion est sous licence OpenRAIL-AS. Avant de reprendre ses formules (curseurs → tenseur d'expression), vérifie cette licence. Sinon, recalibre ta propre correspondance (annexe E).
- **Retargeters officiels de LivePortrait** (MIT) : ils pilotent l'ouverture des yeux et des lèvres.
- **FRAN.**
  - Le brevet US 12,307,616 B2 (ETH Zurich / Disney) a été accordé le 20/05/2025 et expire vers 2043. Sa famille couvre aussi GB, CA, AU et NZ ; aucun brevet européen (EP) n'a été trouvé, à confirmer sur Espacenet.
  - Les données d'entraînement viennent de StyleGAN3 et SAM, non commerciaux.
  - Avis juridique indispensable avant toute diffusion ; ne jamais héberger `fran.onnx` publiquement.
  - Pour un usage privé, l'utilisateur décide après information (§10).

### 6.2 Exécution

**Sessions ONNX Runtime par modèle.**
- Fournisseurs essayés dans l'ordre : `CoreMLExecutionProvider`, puis `CPUExecutionProvider`.
- Options CoreML : `ModelFormat=MLProgram`, `MLComputeUnits` (`CPUAndGPU` d'abord, puis `ALL`, puis `CPUOnly`), `RequireStaticInputShapes=1`, `ModelCacheDirectory` dans un cache privé hors de Git.
- Pour chaque modèle :
  - compare la sortie CoreML à la sortie CPU sur p03 à p05 (cible : écart moyen ≤ 0,25 niveau ; mesuré ≤ 0,22 sur d'autres modèles) ;
  - garde le meilleur fournisseur qui passe ;
  - prévois un repli automatique sur le CPU en cas d'erreur.

**Faits connus.**
- Un échangeur testé ne passait sous CoreML qu'en `CPUOnly` : les partitions CoreML peuvent échouer.
- Dans Chrome WebGPU, le générateur LivePortrait se replie en partie sur le CPU (opérations int64).
- Sous CoreML, LivePortrait et FRAN **n'ont pas été mesurés**.

**Entrées et sorties.** Annexe E. Vérifie-les avec `session.get_inputs()` et `get_outputs()`.

**Mémoire.** Libère les sessions après usage et mesure le pic.

### 6.3 Ce qui ne doit PAS être utilisé

- **FairFace** (`fairface.onnx`) :
  - interdit dans le produit, même pour une décision interne ;
  - il infère l'origine, ce qu'interdit l'AI Act, art. 5(1)(g) ;
  - FaceFusion le classe « non commercial ».
- **genderage** (InsightFace) et tout estimateur automatique d'âge, de genre ou d'origine : non commerciaux et instables.
- **InsightFace** : inswapper_128, buffalo_l/w600k_r50, antelopev2 (glintr100, scrfd_10g, genderage). Réservés à la recherche non commerciale, exclus du produit. glintr100 ne peut servir qu'à une recherche hors produit, si l'utilisateur l'accepte ; préfère SFace.
- **HyperSwap** (« ResearchRAIL », sans texte publié), **GHOST** (dépend d'ArcFace d'InsightFace), crossface : exclus.
- **GFPGAN 1.4** : composants tiers non commerciaux, perte d'identité, peau plastique.
- **styleganex_age** : licence S-Lab, non commerciale.
- **Éditeurs par diffusion** sur serveur : hors v1.
- **Fonctions IA Nvidia de TouchDesigner** (Face Track, StreamDiffusionTD) : indisponibles sur Mac.
- **Portraits de personnalités politiques ou publiques**, comme données ou comme démonstration.

---

## 7. Confidentialité, consentement et cadre légal

Ces points doivent être relus par un juriste avant toute diffusion. Les textes cités ont été vérifiés sur EUR-Lex et Légifrance le 27/11/2026.

### 7.1 Traitement local et RGPD

- **Calcul local par défaut**, sur le Mac de l'utilisateur. L'iPhone ne sert qu'à capter. Aucun serveur sans **consentement explicite** à chaque usage.
- **En cas de serveur**, le cadre RGPD est complet :
  - consentement explicite (art. 9(2)(a)) ;
  - analyse d'impact (art. 35) ;
  - contrat de sous-traitance (art. 28) ;
  - hébergement dans l'UE ou garanties de transfert ;
  - conservation nulle ;
  - minimisation : seulement le recadrage aligné.
- **Pistes de serveur gratuit**, pour une recherche consentie :
  - Oracle A1 (2 OCPU, 12 Go) pour de l'ONNX sur CPU ;
  - ZeroGPU, après portage en PyTorch ;
  - **jamais Colab**, qui interdit les hypertrucages.
  - Hors v1.
- **Vecteur d'identité (embedding).** C'est une donnée biométrique (art. 4(14)). Ne le calcule pas dans le produit. En QA, utilise seulement les données de test autorisées.
- **Minimisation.** Ni enregistrement silencieux ni historique. Effacement sur demande et à la fermeture. Archive seulement à la demande de l'utilisateur, dans le dossier qu'il choisit.
- **IA de développement.** Une IA distante qui lit une image, des repères ou des blendshapes d'une capture privée les fait sortir de l'ordinateur. C'est un transfert, à éviter même en développement (§5.7).

### 7.2 AI Act, art. 50 : étiquetage

- **Art. 50(2) : marquage lisible par machine** de toute sortie générée ou manipulée (image exportée, séquence).
  - Il s'applique dès le lancement.
  - Le report au 2/12/2026 prévu par le règlement (UE) 2026/1744 (art. 111(4)) ne couvre que les systèmes mis sur le marché avant le 2/8/2026. Une application nouvelle n'a **aucun délai de grâce**.
  - Une licence libre n'exempte pas de l'art. 50.
- **Art. 50(4) et 50(5) : mention visible** pour un hypertrucage, au plus tard à la première exposition : l'étiquette « Image modifiée par IA » (§4.16).
- **Exception « édition standard »** pour une retouche légère (R2) : à confirmer par un juriste. En attendant, on étiquette.
- **Mise en œuvre de l'export** (dans le worker ; pistes : la bibliothèque Python `c2pa-python` de la Content Authenticity Initiative pour C2PA, exiftool ou une bibliothèque XMP pour IPTC ; [À VÉRIFIER] versions, licences et lecture par des outils tiers) :
  - **C2PA** :
    - manifeste avec action d'édition ;
    - type de source numérique IPTC adapté (par exemple « trainedAlgorithmicMedia » pour une image clé générée, ou « compositeWithTrainedAlgorithmicMedia » pour un morph ou une retouche) ;
    - choix du vocabulaire à valider par le juriste ;
  - champs **IPTC/XMP** équivalents ;
  - mention textuelle de l'application et du procédé, **sans nom de personne**.
- **Contrôle** : relire les métadonnées de chaque export dans un test.
- **Note** : le paramètre `metadata` de `TOP.save()` et de `TOP.saveByteArray()` est décrit pour tous les formats, mais son seul exemple porte sur l'EXR, et il n'écrit que des paires clé/valeur, sans IPTC structuré ni C2PA. Le marquage du PNG et du JPEG passe donc par le worker.

### 7.3 Interdictions et droit pénal

- **AI Act, art. 5(1)(g)** : interdiction de la catégorisation biométrique qui infère l'origine raciale.
  - Ni FairFace, ni classifieur d'origine.
  - Aucune « contrainte d'origine » dans un générateur.
- **Art. 5(1)(ba) et (bb)**, introduits par le règlement 2026/1744 et applicables au 2/12/2026 : contenus intimes. L'application ne produit que des portraits du visage. Aucune fonction de corps, de nudité ou de contenu intime.
- **Art. 50(3)** : obligation d'informer en cas de reconnaissance des émotions ou de catégorisation.
  - On n'en fait pas : aucune estimation d'âge, et aucune émotion attribuée.
  - Les blendshapes sont des **mouvements du visage**, utilisés comme coefficients géométriques.
  - Le texte du consentement indique que ces mouvements sont mesurés localement. [À VÉRIFIER avec un juriste.]
- **Code pénal, art. 226-8** : montage ou contenu généré diffusé sans consentement ni mention évidente ou expresse. Peines : 1 an et 15 000 €, 2 ans et 45 000 € en ligne. Le consentement OU la mention écarte l'infraction ; **cumule les deux**.
- **Code pénal, art. 226-8-1** : contenu à caractère sexuel ; à rendre impossible.
- **Code civil, art. 9** : vie privée et droit à l'image.
- **Droit d'auteur** sur la photo importée.
- **Mineurs** : refusés (attestation de majorité).

### 7.4 Garde-fous éthiques du produit

- Adultes seulement, et âge **déclaré** : jamais estimé.
- **Aucun changement de teint.**
  - Pas d'éclaircissement ni d'assombrissement ; désaturation limitée.
  - Contrôle seulement colorimétrique : zone large du bas du visage, médiane robuste, ΔE00.
  - Le seuil se calibre au-dessus du bruit, qui va de 0,4 à 1,5 ΔE00.
  - Pas d'ITA pour les peaux à b* faible.
  - Aucune catégorisation.
- **Aucune anti-caricature**, aucune déformation grotesque ou dégradante, aucune normalisation des traits vers un gabarit.
- **Retouches interdites** : agrandissement des yeux, amincissement de la mâchoire, « visage en V », lissage cireux.
- **Vocabulaire neutre** et respectueux. Aucun jugement ni injonction sur le physique.
- **Honnêteté.** Afficher les limites (§2.6). Distinguer les pixels observés des pixels synthétisés. Ne jamais promettre de reconstruire les surfaces invisibles.

---

## 8. Données de test et recette

### 8.1 Données autorisées et interdites

**Autorisées** : dossier `Taquin deux visages interpolés/qa/internet-five/` du dépôt, **uniquement** :
- `p03.jpg` « open-laugh » : rire bouche ouverte, paupières plissées.
  - Original Wikimedia Commons « Laughing woman.jpg », CC BY-SA 4.0.
  - SHA-256 : `9924d9ea98219e9c564e9946818a393894c384412c64fc57415046a6b5562328`.
- `p04.jpg` « brow-frown » : sourcils froncés, lunettes, piercing du septum, frange.
  - Original « Frown.JPG », CC BY-SA 4.0.
  - SHA-256 : `69c9ed9f5380cfbb8420583952f4c88e9432a39d4f9c76f7e9becea3724c8d44`.
- `p05.jpg` « closed-eyes » : paupières fermées, dégoût, lacet ≈ 24°.
  - Original « A woman with a look of disgust.jpg », CC BY 3.0.
  - SHA-256 : `337e2eb304761c6684ca9a45d3144ae8fd49e3e52e054f31965cbe7a22ff9ae5`.
- Dans `detected-landmarks.json` (repères figés, carré canonique 768 normalisé) : uniquement les entrées `open-laugh`, `brow-frown` et `closed-eyes`. Ce fichier ne contient que les 478 repères, ni blendshapes ni matrices : le worker les calcule sur les portraits (J0).
- Dans `results/` : uniquement `prepared-open-laugh.png`, `prepared-brow-frown.png` et `prepared-closed-eyes.png`.
- `mediapipe-topology.json` et `mediapipe-LICENSE.txt`.

**Crédits.**
- Les auteurs, sources et licences sont dans `ATTRIBUTION.md` et `manifest.json` : reproduis-les à l'identique avec toute image dérivée.
- Une adaptation d'une source CC BY-SA 4.0 se publie sous CC BY-SA 4.0, avec l'indication des transformations.
- **Par défaut, rien n'est publié.** Les planches restent locales. Toute publication, même dans le dépôt, demande l'accord de l'utilisateur, avec étiquette et crédits. Les images génératives des Modes 1 et 2 sur ces personnes ne sont jamais publiées sans cet accord.

**Paires du banc** : p03↔p04, p03↔p05, p04↔p05, dans les deux sens (6). Visages seuls (Modes 1 et 2) : p03, p04, p05.

**Interdits :**
- `p01.jpg` et `p02.jpg`, qui sont des portraits officiels de personnalités politiques ;
- `prepared-closed-mouth.png` et `prepared-teeth-smile.png` ;
- les planches, atlas et GIF de `results/` (`clay.png`, `rotation.png`, `texture.png`, `morph-*.gif`), qui contiennent ou peuvent contenir p01 et p02 ;
- les entrées `closed-mouth` et `teeth-smile` de `detected-landmarks.json` et de `results/metrics.json` ;
- le manifeste de test V15 (`qa/v15-internet-test-manifest.json`, `qa/v15-internet-portraits.md`), qui porte sur des personnalités publiques.

**Paire de démonstration de la V20** (`Make puzzle - from Iphone/visage_homme.png` et `visage_femme.png`, repères dans `Taquin deux visages interpolés/qa/portrait-landmarks.json`) : sa provenance n'est pas documentée. Ne l'utilise pas comme donnée de test sans la confirmation de l'utilisateur (§10).

**Cas manquants** : visage neutre bouche fermée, grimace, lunettes des deux côtés, yeux fermés de face, **peaux foncées**.
- Les compléter uniquement avec des captures privées consenties.
- Ces captures restent en local et ne sont jamais committées.
- Elles vont dans des dossiers exclus de Git (`/work/`, `/private-scans/`, `/qa-private/`).

### 8.2 Tests automatiques

**pytest, hors de TouchDesigner :**
- **Taquin** :
  - mélange de 180 coups sans retour immédiat ;
  - solubilité garantie ;
  - détection de la victoire ;
  - aucun coup pendant l'affichage de la solution.
- **Archives** :
  - lecture v1 stricte : refus d'un fichier inattendu, en double, compressé, tronqué ou au CRC faux ; signature JPEG ; tailles ;
  - aller-retour v2 ;
  - fixtures synthétiques, **sans visage réel**.
- **OKLab** : conversions comparées aux valeurs de référence.
- **Géométrie** :
  - Procrustes ;
  - extrémités exactes du trajet ;
  - slerp par le chemin court ;
  - anneau par secteurs.
- **Gardes** : décisions figées pour les 6 sens p03–p05.
- **Préparation** :
  - ovale opaque ;
  - coins blancs ;
  - alpha reconstruit depuis la distance signée à moins de 0,5 niveau ;
  - repli annoncé si la segmentation échoue.
- **Règles** :
  - aucune caméra ni import sans consentement ;
  - étiquette sur 100 % des états non extrêmes ;
  - métadonnées sur 100 % des exports ;
  - âge déclaré obligatoire ;
  - refus de FRAN sous 21 ans ;
  - cible ≥ 20 ans ;
  - −10 ans au plus.
- **R2** :
  - ΔC* ≥ −1 ;
  - pas d'éclaircissement ;
  - aucun déplacement radial des yeux ni de la mâchoire.
- **Mode 1** : calcul des cibles antagonistes.

**Rendu de référence CPU (numpy) :**
- même géométrie et même équation ;
- rastériseur barycentrique avec test de profondeur ;
- il peut être lent, il ne sert qu'aux tests.

**Parité.** TouchDesigner rend p03→p04 et p04→p05 aux positions de §8.3, en EXR ou PNG local non committé.
- Cible : le niveau de la V20 pour le mélange simple (moyenne < 0,09/255, maximum 11 ; §4.9).
- Seuils d'acceptation de départ pour la chaîne complète, à ajuster : écart moyen ≤ 0,5/255 ; p99 ≤ 2 ; maximum ≤ 16. Au-delà, cherche la cause (règles de rastérisation, filtrage, précision) avant d'élargir un seuil, et rapporte-la.

**Dans TouchDesigner (mode développement) :**
- tests de fumée au démarrage, par un Execute DAT :
  - aucune erreur ;
  - temps de trame ;
  - audit des panneaux par le MCP s'il est disponible ;
- rendu de séquences hors temps réel (`project.realTime=False`) pour les bandes denses.

**Worker :**
- empreintes des modèles ;
- entrées et sorties des sessions ;
- parité CPU/CoreML ;
- temps et mémoire.

**Confidentialité :**
- le .toe sauvegardé ne contient aucune donnée de visage ;
- le dossier d'échange est vide après « Effacer » ;
- aucune connexion sortante pendant une séance.

### 8.3 Protocole de QA visuelle

1. **Positions** : 0 ; 0,1 ; 1 ; 5 ; 10 ; 25 ; 50 ; 75 ; 90 ; 95 ; 99 ; 99,9 ; 100 %.
2. **Bandes denses.**
   - Pas de 2 à 5 % pour le morph, soit au moins 21 images.
   - Au moins **41 images** pour les séquences génératives (Modes 1 et 2).
   - Animation complète et **parcours inverse** B → A, symétrique à ≤ 1/255.
3. **Recadrages à 768 natif**, avec un zoom ×2 à ×4 :
   - yeux et lunettes ;
   - bouche et dents ;
   - front et lisière des cheveux ;
   - menton et mâchoire ;
   - joues ;
   - contour et cheveux.
   - Examine chaque région séparément.
4. **Métriques, à comparer à la V20 et aux prototypes.** La colonne « paires autorisées » donne les valeurs mesurées par les prototypes du moteur web sur p03→p04 et p04→p05 (V20 → prototype). Ce sont tes références : les médianes du banc complet incluaient des paires avec p01 et p02. p03→p05 n'a pas de référence pour ces métriques, car la V20 la refusait.

   | Métrique | Cible de départ | Paires autorisées (V20 → prototype) |
   |---|---|---|
   | extrémités | écart nul (copie exacte) | 0 |
   | coins blancs | 4 coins de 12 × 12 px à 255 | — |
   | continuité à 0,1 et 99,9 % | écart moyen ≤ 1 et maximum ≤ 32 niveaux | — |
   | pixels d'une seule tête (10 à 90 %, médiane) | pas pire que le prototype, paire par paire | p03→p04 : 3,00 → 2,04 % ; p04→p05 : 6,96 → 6,82 % (non résolu) |
   | gris clair / halo / largeur du bord (médianes) | ≤ 0,3 % / ≤ 0,1 % / ≤ 1,5 px | p03→p04 : 1,17 → 0,16 % / 11,5 → 0,00 % / 6,6 → 1,1 px ; p04→p05 : 4,45 → 0,12 % / 29,9 → 0,05 % / 12,2 → 1,2 px |
   | netteté du visage à 50 % (par rapport aux extrémités) | ≥ 0,75 en 2D | p03→p04 : 0,69 → 0,84 ; p04→p05 : 0,44 → 0,81 (3D : 0,67 → 0,81 ; 0,41 → 0,79) |
   | régularité des pas (maximum / médiane) | ≤ 1,2 | p03→p04, pas de 2 % : 1,48 → 1,06 en 2D, 1,37 → 1,04 en 3D |
   | plis 2D sur la joue tournée | 0 px | p03→p04 : 16/8/5 px → 0 ; p04→p05 : 74/291/426 px → 0 (à 25/50/75 %) |
   | écart entre les trajets 2D et 3D à mi-parcours | 0 px | paires « yeux fermés » : 2,7 à 3,8 px → 0 |
   | mini-dents entre 5 et 20 % ; fil blanc entre 85 et 95 % | 0 px (le prototype laissait 1 px) | p03→p04, fil blanc à 85/90/95 % : 117/61/29 px → 0 (p04→p03 à 5/10/15 %, symétrique) |
   | monture absente puis présente (10/25/50/75/90 %) | profil en S | p03→p04 : −0,02/0,06/0,24/0,49/0,73 → 0,00/−0,03/0,48/1,00/0,99 ; p04→p05 (monture dans A) : 0,61/0,37/0,14/0,02/−0,07 → 1,03/1,12/0,49/−0,04/0,02 |
   | parité GPU/CPU | §8.2 | — |
   | texels non observés | signalés ; avertissement au-delà de 0,5 % | p03↔p04 : 0,02 % ; p03↔p05 : 1,25 % ; p04↔p05 : 0,72 % |
   | Mode 1 : pas d'intensité | réguliers | 1,2 à 2,2 niveaux par pas de 0,2 d'intensité (p03 à p05) |
   | Modes 1 et 2 : teint du bas du visage | ΔE00 médian sous le seuil calibré (§7.4) | Mode 1 : ≤ 2,2 ΔE00 |
   | Mode 2 : budget d'identité, hors ligne | SFace, recalibré en équivalent morph ≤ 8 à 13 % par image clé et ≤ 13 à 19 % au total | budget recommandé avec glintr100 : cos ≥ 0,95 par image clé, ≥ 0,90 au total ; mesuré : A′ de R2 sûr 0,97 à 0,99, A″ de FRAN différentiel 0,955 à 0,970 (deux sujets) |

   Les valeurs du prototype sont mesurées à 512 px (silhouette, fondu) ou à 384 px (visibilité), avec leurs propres masques : refais-les à 768 px avec des masques identiques avant et après, et compare dans les deux résolutions.

5. **Comparaisons A/B.** Mesure chaque drapeau seul puis combiné, toujours contre la référence. Si une méthode dégrade l'image, garde la référence et documente.
6. **Jugement humain.**
   - Plusieurs personnes consentantes, en aveugle (variantes anonymisées).
   - Tant qu'il manque, écris « non validé visuellement ».
   - Ne présente jamais un score géométrique élevé, des images distinctes à 25/50/75 % ou des tests verts comme la preuve d'un morph naturel.
7. **Rapports.** Ils séparent :
   - tests synthétiques ;
   - portraits publics autorisés ;
   - captures privées, sans aucune image dans le rapport publié ;
   - essais sur appareil réel, y compris la capture par iPhone.

### 8.4 Livrables

- Le projet TouchDesigner : `.toe` mince, `.tox` externes, `src/`.
- Le worker : code, `requirements.txt` avec empreintes, `models.json`, script de téléchargement, mais pas les poids.
- Le rendu de référence et les tests.
- La documentation :
  - `README` (installation, lancement, Perform Mode, TouchPlayer) ;
  - `ARCHITECTURE` ;
  - `CONFIDENTIALITE` ;
  - `LICENCES-MODELES` ;
  - `docs/qa/Jn.md` pour chaque jalon ;
  - `PROGRESS.md` (journal) ;
  - un registre des décisions et des questions.
- Un rapport final : ce qui est fait, ce qui ne l'est pas, les mesures, les risques et les suites.

---

## 9. Jalons

Chaque jalon se termine par une démonstration que l'utilisateur peut voir et par un rapport en français (§9.2). **Obtiens les réponses aux questions bloquantes du §10.A avant les jalons 7 et 8.**

| Jalon | Contenu | Démonstration | Critères de sortie |
|---|---|---|---|
| **J0 — Socle et mesures de base** | arborescence COMP, externalisation, Git ; worker (venv, ping, purge, empreintes) ; consentement minimal ; lecture de p03–p05 et de leurs repères figés ; calcul par le worker de leurs blendshapes et matrices ; essais de fournisseurs ONNX (LivePortrait ; FRAN seulement après la réponse à la question 3 du §10, sinon au J7) ; comparaison des repères du worker et des repères figés ; essai Continuity Camera ; essai d'accès simultané à la caméra (§5.3) | l'appli s'ouvre en Perform Mode sur l'accueil ; un écran technique montre p03 et p04 préparés, repères dessinés ; le worker répond | .toe sans donnée de visage ; tests pytest de base verts ; tableau des temps CoreML/CPU ; écart des repères en px à 768 |
| **J1 — Préparation et archives** | segmentation, règles du détourage, distances signées, push-pull, bande basse, calque lunettes ; ZIP v1 (lecture stricte) et v2 | import d'un ZIP v1 de test → deux portraits préparés | ovale opaque, coins blancs, alpha < 0,5 niveau ; tous les cas de refus testés |
| **J2 — Moteur 2D, étape 0** | géométrie, trajet de pose, topologie, garde canonique, rendu GPU, référence CPU, extrémités exactes, animation aller-retour, mipmaps | morph p03 → p04 animé, avec pauses sur A et B | extrémités exactes ; parité ; parcours inverse ≤ 1/255 ; décisions de garde figées ; ≥ 60 i/s |
| **J3 — Qualité** | silhouette et anneau par secteurs ; profondeur et visibilité 2D ; ouverture de bouche ; calque lunettes ; OKLab à deux bandes ; chaque drapeau seul puis combiné | planches locales avant/après (non publiées) | gains du §2.4 retrouvés, ou écarts expliqués ; aucune régression des extrémités |
| **J4 — Capture et import** | caméra Mac et iPhone, scan multivue, photo unique, import par lots, perspective, choix de paire, reprise du visage 2, cycle de vie | parcours complet avec une capture consentie de l'utilisateur, en local ; c'est lui qui regarde le rendu, sans capture d'écran par toi (§5.7) | consentement bloquant ; messages ; dossier d'échange purgé ; seuils réétalonnés si la pose change (évolution séparée) |
| **J5 — Interface, diagnostic, taquin, export** | tous les écrans ; diagnostic 25/50/75 ; taquin ; étiquette ; export avec marquage ; effacement | parcours « Deux visages » de bout en bout | règles du taquin testées ; étiquette sur 100 % des états non extrêmes ; métadonnées relues ; effacement vérifié |
| **J6 — Surface 3D** | maillage, argile, photos projetées, inspection, C8 et C14 | rotation d'inspection sur p03 → p04 | extrémités 3D identiques au portrait préparé ; message explicite si le modèle n'est pas validé |
| **J7 — Mode 2** | R2 sûr sur GPU ; âge déclaré ; FRAN différentiel en option ; séquence A → A′ → A″ | p03, p04, p05 : A, A′, A″ et l'animation | interdits R2 testés ; budget d'identité hors ligne ; pas réguliers ; étiquette |
| **J8 — Mode 1** | cibles antagonistes, LivePortrait dans le worker, recollage ∩ détourage, images clés, séquence | p03, p04, p05 → expression contraire animée | progression régulière ; teint stable ; raccord à 0 % sans saut visible ; étiquette ; temps mesurés |
| **J9 — Recette finale et livraison** | banc complet, performances, robustesse (panne du worker, annulations), documentation, empaquetage | démonstration complète des trois parcours | budgets du §5.9 ; rapport final ; questions restantes listées |

### 9.2 Rapports de progression

- Tiens `docs/PROGRESS.md` à jour : date, ce qui est fait, mesures, problèmes, décisions, prochaines étapes. N'y mets aucune donnée de visage.
- Fais des commits séparés par évolution logique. Pousse sur la **branche expérimentale convenue avec l'utilisateur** (§10, question 17), jamais sur `main`, et ne fusionne jamais sans demande explicite : une fusion dans `main` publierait le dossier sur GitHub Pages (§5.8).
- Avant chaque poussée, vérifie que rien de privé n'est suivi par Git : aucun visage, repère, archive, capture, rendu privé, poids de modèle, `CrashAutoSave` ni `.dmp`.
- **Dès que c'est poussé, préviens l'utilisateur.** Ton message, en français, donne :
  - la branche et le ou les SHA ;
  - les tests lancés et leurs résultats (nombre réussi sur total) ;
  - les mesures clés ;
  - ce qui est visible et comment le lancer ;
  - les limites honnêtes ;
  - les questions en attente.
- Pour chaque jalon, écris `docs/qa/Jn.md`, qui sépare stabilité géométrique et qualité visuelle. Les images n'y figurent qu'avec l'accord de l'utilisateur, et seulement p03 à p05, avec leurs crédits.
- Si un critère n'est pas atteint, dis-le, mesure l'écart et propose une suite. Ne le contourne jamais en changeant le cas de test.

---

## 10. Questions ouvertes à poser à l'utilisateur

**A. Questions bloquantes, avant J7 et J8.**
1. **« Visage opposé ».** Le contraire porte-t-il sur l'humeur et l'expression, sur l'âge ou sur l'identité ? Les cheveux sont-ils indispensables dès la première version (aucun éditeur validé) ? Quel vocabulaire afficher ? Proposition : « une autre version possible de vous ».
2. **Mode 2 et « plus heureux ».** Ce n'est pas atteint. Accepter « plus détendu » ? Garder une option « détente » par LivePortrait (gain ≤ 0,35) ou la retirer ?
3. **Rajeunissement avancé (FRAN).** Est-il activable pour un usage privé, une fois informé du brevet et de la provenance des données ? Faut-il un avis juridique avant tout autre usage ?
4. **Retouche R2 pour les 18–20 ans.** Est-elle permise, sachant que FRAN est refusé sous 21 ans ?
5. **Usage visé.** Privé, atelier, exposition, installation publique, distribution ? La réponse change les rôles AI Act (fournisseur ou déployeur), le RGPD et les licences.

**B. Produit et interface.**
6. Mode à l'ouverture d'une paire : Morphing complet (recommandé) ou 3D « Photos projetées » ?
7. Curseur « Amplitude » : le supprimer, ou le transformer en « durée des pauses » ?
8. Modes historiques à porter, éventuellement : Régions (et ses préréglages), Expressions locales, Visage stabilisé, Triangles ?
9. Volet artistique p5 (agents, attracteurs, mosaïque, capture de 10 visages) : à porter dans TouchDesigner ?
10. Taquin :
    - grille réglable de 3 × 3 à 6 × 6 ?
    - compteur de coups et chronomètre ?
    - styles de mélange nommés ?
    - image choisie parmi les images clés ?
    - « taquin à deux états », avec des pièces de l'image source et de l'image transformée ?
11. Hybride 3D (visage 3D incrusté dans la tête 2D, vue de face) : oui ou non ?
12. Texture non observée : le seuil d'avertissement de 0,5 % convient-il ? Les paires à forte rotation (≈ 24°) sont-elles acceptées avec un avertissement, ou faut-il reprendre la photo ?
13. Marge en haut du cadre : les portraits touchent le haut, et une marge changerait les extrémités. Faut-il l'ajouter ?
14. Calques à retravailler plus tard (frange, dents, paupières) : priorité ? Anneau de tête : 72 rayons (meilleur sur 6 paires du banc) ou 36 rayons par secteurs (un peu meilleur sur les paires « yeux fermés ») ?
15. Accessibilité : la limite des lecteurs d'écran est-elle acceptable ? Des raccourcis clavier sont-ils souhaités ?

**C. Plateforme, licence, diffusion.**
16. Licence TouchDesigner disponible (Non-Commercial, Educational, Commercial, Pro) ? Elle fixe la limite de 1280 px, l'export H.264, les dialogues du TouchPlayer et la possibilité d'un .toe privé.
17. Dépôt : sous-dossier du dépôt actuel sur une branche dédiée (laquelle ?), ou dépôt séparé ? Dans le dépôt actuel, une fusion dans `main` publie toute la racine sur GitHub Pages : faut-il alors exclure le dossier TouchDesigner du site ?
18. iPhone :
    - capture par l'appli web et ZIP (AirDrop ou Fichiers), par Continuity Camera, ou par une page locale servie par TouchDesigner (TLS, réseau local) ?
    - faut-il un retour d'image vers l'iPhone ?
19. Serveur gratuit : exclu en v1, ou option de recherche consentie ?

**D. Données et étiquetage.**
20. Paire de démonstration de la V20 : d'où viennent les deux PNG ? À défaut, la démo utilise p03 et p04, avec leurs crédits.
21. Archive v2 : faut-il y inclure les images clés générées ?
22. Exports : l'étiquette doit-elle être incrustée dans l'image ? Formulation exacte : « Image modifiée par IA » ?
23. Retouche légère : demander un avis juridique sur l'exception « édition standard » ?

---

## Annexe A — Indices MediaPipe utiles

- **Numérotation.** 478 points : 468 pour le maillage, plus 10 pour les iris (468 à 472 pour un œil, centre 468 ; 473 à 477 pour l'autre, centre 473).
- **Coordonnées.** x et y sont normalisés sur le carré canonique 768 (de 0 à 1, tolérés de −1 à 2 à l'import). z est relatif, à la même échelle que x.
- **Coins des yeux** : 33/133 et 362/263.
- **Paupières** : 159/145, 158/153, 386/374, 387/373.
- **Nez** : arête 168, 6, 197, 195 ; pointe 1.
- **Bouche** : commissures 61/291 ; lèvres internes 13/14 ; lèvre inférieure 17.
- **Autres repères** : menton 152, front 10, joues 234/454.
- **Ovale (36 points ordonnés)** : 10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109.
- **Contour intérieur de la bouche** :
  - supérieur : 78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308 ;
  - inférieur : 78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308.
- **Lèvres externes** : 61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91.
- **Paupières supérieures** :
  - 33, 246, 161, 160, 159, 158, 157, 173, 133 ;
  - 362, 398, 384, 385, 386, 387, 388, 466, 263.
- **Paupières inférieures** :
  - 33, 7, 163, 144, 145, 153, 154, 155, 133 ;
  - 362, 382, 381, 380, 374, 373, 390, 249, 263.
- **Sourcils** :
  - 70, 63, 105, 66, 107, 55, 65, 52, 53, 46 ;
  - 300, 293, 334, 296, 336, 285, 295, 282, 283, 276.
- **Région du nez** : 168, 6, 197, 195, 5, 4, 1, 2, 98, 97, 64, 45, 220, 129, 358, 327, 326, 294, 275, 440.
- **Contrôles des joues** : 50, 101, 205, 206, 207, 187, 123, 280, 330, 425, 426, 427, 411, 352.
- **Blendshapes.** 52 catégories de type ARKit, notées de 0 à 1. On ignore `_neutral`.
- **Convention suivie par les études** (deux scripts indépendants) : coins 33/133 et iris 468 (469 à 472) = œil droit du sujet, associé à `eyeBlinkRight` ; coins 362/263 et iris 473 (474 à 477) = œil gauche du sujet, associé à `eyeBlinkLeft`.
- [À VÉRIFIER] Côté gauche ou droit de l'image pour les iris et pour `eyeBlinkLeft/Right` : dessine-les sur p03 avant de les utiliser, et confirme la convention ci-dessus.
- **Base Procrustes de MediaPipe** (33 repères rigides et leurs poids, tirés de `geometry_pipeline_metadata_landmarks` par le prototype ; données du modèle, Apache-2.0) :
  - indices : 4, 6, 10, 33, 54, 67, 117, 119, 121, 127, 129, 132, 133, 136, 143, 147, 198, 205, 263, 284, 297, 346, 348, 350, 356, 358, 361, 362, 365, 372, 376, 420, 425 ;
  - poids, dans le même ordre : 0.0709099, 0.0321001, 0.00844655, 0.0587242, 0.00766708, 0.00907806, 0.00979194, 0.0145654, 0.0185914, 0.00519799, 0.120625, 0.00556002, 0.0532862, 0.0668905, 0.0148165, 0.0142628, 0.0254622, 0.0472523, 0.0587242, 0.00766708, 0.00907806, 0.00979194, 0.0145654, 0.0185914, 0.00519799, 0.120625, 0.00556002, 0.0532862, 0.0668905, 0.0148165, 0.0142628, 0.0254622, 0.0472523 ;
  - vérifie ces valeurs contre le fichier de métadonnées officiel avant de t'y fier.

## Annexe B — Seuils de référence de la V20

**Détecteur (V20).** `face_landmarker` float16/1 ; `numFaces` = 2, pour refuser plusieurs visages ; `minFaceDetectionConfidence` = 0,55 ; `minFacePresenceConfidence` = 0,55 ; `minTrackingConfidence` = 0,5 ; blendshapes et matrices activés. Mode VIDEO pour la caméra, avec une nouvelle instance pour le visage B (suivi neuf) ; mode IMAGE pour les imports, créé à la demande et libéré après le lot.

**Qualité d'une vue.**
- **Photométrie** sur la boîte de l'ovale élargie : échantillon de 128 × 128, un pixel sur 16.
  - Valeurs relevées : moyenne, médiane, p10, p90, contraste.
  - Part « sombre » : pixels ≤ 0,018 ; part « brûlée » : pixels ≥ 0,982.
- **Score** = 100 × (0,24 cadrage + 0,16 échelle + 0,20 exposition + 0,16 écrêtage + 0,10 contraste + 0,14 netteté).
- **Avertissements** :
  - ovale à moins de 88 % dans le cadre ;
  - visage trop petit : largeur < 0,14 ou hauteur < 0,20 ;
  - visage trop proche : largeur > 0,96 ou hauteur > 1,04 ;
  - trop sombre : médiane < 0,065 ;
  - surexposé : médiane > 0,93 ;
  - ombres bouchées : > 34 % ;
  - hautes lumières brûlées : > 26 % ;
  - contraste < 0,035 ;
  - flou : < 0,00018.
- **Rejet** (« Reprends : … ») :
  - ovale à moins de 76 % dans le cadre ;
  - largeur < 0,10 ou hauteur < 0,15 ;
  - largeur > 1,08 ou hauteur > 1,12 ;
  - part sombre > 58 % ou part brûlée > 48 % ;
  - score < 24.

**Rétention des vues.**
- 7 classes de lacet : −0,72, −0,48, −0,24, 0, 0,24, 0,48, 0,72. L'affichage vaut lacet × 45° ; « face » sous 3°.
- Vue de face : |lacet| ≤ 0,2.
- Vignette représentative : la vue qui minimise |lacet| × 18 − score.
- Toutes ces valeurs sont à réétalonner avec une vraie mesure de pose (C10).

**Recadrage à l'import.**
- Côté du carré = min(largeur, hauteur, max(1,72 × largeur du visage, 1,42 × hauteur du visage)).
- Le centre est remonté de 5,5 % de la hauteur du visage.

**Coût d'un couple de vues.**
- coût = 6,2·|Δlacet| + 1,8·|Δtangage| + 1,2·|Δroulis|/π + 0,22·|ln(échelleA/échelleB)| + 0,8·distance d'expression + 0,08·|Δmédiane de luminance| + terme de cible − 0,9·(scoreA + scoreB)/200.
- Terme de cible : 1,75·(|lacetA − cible| + |lacetB − cible|) si une perspective est demandée, sinon 0,18·(|lacetA| + |lacetB|).
- Distance d'expression = 2,2·|Δouverture de bouche| + 0,7·|Δcourbure| + 0,55·|Δouverture des yeux| + 1,35·moyenne des |Δblendshapes|, hors `_neutral`.
- Écart de lacet maximal : 0,34 (≈ 10° réels).

**Calotte du détourage.**
- Facteur = 1,12 + 0,68·haut^1,4 + 0,18·côté^1,7 − 0,10·bas^1,3, borné de 1,02 à 1,82.
- Il est orienté selon l'axe yeux–menton.

**Contrôle de compatibilité.**
- **Décision pour le Morphing complet** (prototype de l'étape 0) :
  1. l'analyse géométrique héritée ci-dessous fournit les raisons, les conseils et le statut « bonne » ;
  2. si elle juge la paire inutilisable, la paire reste **« adaptée »** dès que les deux cadres d'origine passent (ovale hors cadre ≤ 4 %, débordement ≤ 30 px) et que la garde canonique du §4.8 accepte le trajet. Score = arrondi de 100 − 1 200 × (inversions + replis) − 450 × effondrement, borné de 0 à 99 ;
  3. sinon, la paire est **refusée**.
  - Avec ces règles, p03↔p05 et p04↔p05 sont « adaptées » (scores 97 et 96) et p03↔p04 est « bonne » (99). N'applique jamais le critère hérité « aire retournée > 4 % » pour refuser un Morphing complet : il mesure l'occultation (C6) et refuserait p03↔p05 et p04↔p05.
- Analyse héritée : paire **inutilisable pour les anciens modes** si l'une de ces conditions est vraie :
  - sortie du cadre > 4 % de l'ovale, ou débordement > 30 px ;
  - aire retournée (orientation 2D aux extrémités) > 4 % ou aire effondrée > 8 % ;
  - plus grand triangle instable > 2 % ;
  - étirement sévère (> 8, ou conditionnement > 12) sur plus de 20 % ;
  - p99 > 15 ;
  - risque combiné > 3, ou pénalité > 50.
- Paire **« bonne »** si toutes ces conditions sont réunies (sinon, elle est « adaptée ») :
  - sortie ≤ 0,3 % ;
  - débordement ≤ 3 px ;
  - aire retournée ≤ 0,2 % ;
  - aire effondrée ≤ 0,8 % ;
  - triangle instable ≤ 0,25 % ;
  - étirement sévère ≤ 3,5 % ;
  - p95 ≤ 3,5.
- **Score** = 100 − pénalité, plafonné à 49 si la paire est inutilisable.
- **Raisons signalées** :
  - **angle de vue différent** si :
    - le nez est décalé de plus de 0,14 et l'asymétrie des joues dépasse 0,12 ;
    - ou le nez est décalé de plus de 0,22 ;
    - ou l'asymétrie dépasse 0,28 ;
  - **bouche différente** : ouverture > 0,12 ou courbure > 0,1 ;
  - **yeux différents** : > 0,085.

## Annexe C — Formats

**Archive v1** (« taquin-scans-v1 », en lecture).
- **Structure.**
  - Exactement trois entrées non compressées (méthode STORE, drapeaux 0, CRC32 vérifié) : `scan.json`, `visage-A.jpg`, `visage-B.jpg`.
  - 12 Mo au plus au total ; chaque JPEG ≤ 6 Mo, avec la signature FF D8 FF ; métadonnées ≤ 1 Mo.
- **`scan.json`**, ses champs :
  - `format` ;
  - `createdAt` (ISO) ;
  - `size: 768` ;
  - `landmarkSpace: "normalized-canonical-square"` ;
  - `note` ;
  - `faces` : deux objets, chacun avec `image`, `landmarks` (de 468 à 478 points, {x, y, z facultatif}), `headRing` (de 24 à 128 points, ou null), `pose`, `photometry`, `quality` et `sharpness`.
- **Images.** Les JPEG sont les recadrages 768 AVANT détourage. Ni blendshapes ni matrice.
- **Refus** de tout fichier inattendu, en double, compressé, tronqué, au CRC faux, ou d'un autre format.
- **Archive v1 sans blendshapes** : désactive ce qui en dépend, par exemple l'ouverture des yeux par eyeBlink, et le signale.

**Archive v2** (proposition, en écriture). C'est la v1 plus :
- `format: "taquin-scans-v2"` ;
- `app: {nom, version}` ;
- pour chaque visage : `blendshapes` (52 paires {name, score}) et `matrix` (16 nombres) ;
- `consent: {date, portee: [...], attestations: {majeur: true, accord: true}}`, sans nom ;
- `etiquetage: {...}`.
- Même validation stricte que la v1.

**Image clé** (mémoire et dossier d'échange) :

```json
{"kind": "keyframe", "mode": "mode1", "index": 2, "intensity": 0.5,
 "layers": {"expression": 0.5, "age": 0, "hair": null},
 "age": {"declared": null, "target": null},
 "models": [{"name": "live_portrait_generator", "sha256": "db9274…"}],
 "image": "<fichier aléatoire>.png", "rgba": "<…>.png", "sdf": "<…>.png",
 "landmarks": [[0.52, 0.63, -0.07]], "blendshapes": {"jawOpen": 0.0},
 "generated": true, "createdAt": "2026-11-27T10:00:00Z"}
```

**Protocole du worker** (JSON sur WebSocket local, chaque message porte `token`, `id` et `gen`) :
- **Requêtes** :
  - `hello` ;
  - `analyze {image, source: camera|import|keyframe}` ;
  - `import_photos {fichiers[]}` ;
  - `prepare {image, landmarks}` : segmentation, alpha, distance signée, couleurs prolongées, bande basse, calques ;
  - `mode1_keyframes {portrait, landmarks, blendshapes, intensites[], options}` ;
  - `mode2_fran {portrait, landmarks, age_declare, k[]}` ;
  - `mark_export {image, drapeaux}` ;
  - `cancel {id}` ;
  - `purge` ;
  - `shutdown`.
- **Réponses** :
  - `ready {fournisseurs, modeles_ok}` ;
  - `progress {id, fraction, etape}` ;
  - `result {id, …}` ;
  - `error {id, code, message_fr}` ;
  - `cancelled {id}`.

## Annexe D — Textes d'interface (sélection, à reprendre)

- **Démarrage :**
  - « Chargement du détecteur de visage… » ;
  - « Détecteur prêt. Active la caméra et cadre le visage de face. » ;
  - échec : « Détecteur indisponible : relance l'application puis réessaie. »
- **Scan :**
  - « Cadrez tout le visage » ;
  - « Regarde de face, puis tourne lentement des deux côtés » ;
  - « Vue +N° gardée » ;
  - « Couverture suffisante. Tu peux terminer ce scan, ou continuer pour remplacer les vues moins nettes. » ;
  - « Plusieurs visages sont visibles. Une seule personne doit rester dans le cadre. » ;
  - « Aucun visage net détecté. Regarde l'objectif et augmente la lumière. »
- **Import :**
  - « Photo i/n · recadrage du visage et analyse… » ;
  - « N photos validées · M ignorées » ;
  - « Aucune des n photos n'est exploitable : <raison> » ;
  - « Erreur technique lors de l'analyse de la photo : … »
- **Préparation :**
  - « Préparation des deux portraits, de la tête et des cheveux… » ;
  - « Détourage sur fond blanc 1/2… » ;
  - « Visages et cheveux détourés avant le morphing · fond blanc commun · décor et vêtements retirés. » ;
  - « Fond blanc commun · détourage simplifié pour au moins un visage : le contour du visage est conservé, les cheveux peuvent être coupés. »
- **Compatibilité :**
  - « Contrôle géométrique · N/100 » ;
  - « Photo 2 à reprendre · stabilité N/100 » ;
  - conseils : « Rapproche un peu le visage 2 pour améliorer encore la précision. », « Regarde davantage l'objectif pour limiter les zones cachées du visage. », « Place la caméra à une hauteur plus proche de la photo 1. »
- **Archive :**
  - « Vérification locale de l'archive des scans… » ;
  - « Scans restaurés depuis le ZIP privé : mêmes images, mêmes repères et mêmes contours ; tu peux comparer les moteurs. » ;
  - « Archive non restaurée : … »
- **Taquin :** « Création du visage 768 × 768… », « Visage reconstitué. », « Déplacer la pièce N ».
- **Note de fin d'écran :** « Un seul maillage transforme le visage, la tête, les cheveux et le reste du cadre. Le score vérifie la géométrie, pas le naturel. »

## Annexe E — Recettes détaillées

Ces recettes viennent des prototypes d'étude, en Python. Revérifie les noms d'entrées et de sorties avec onnxruntime.

**E.1 Alignement en 5 points, sans InsightFace.**
- Les études ont pris ces 5 points chez SCRFD (InsightFace, non commercial). Leur calcul à partir de MediaPipe, ci-dessous, n'a pas été testé : vérifie les recadrages sur p03 à p05.
- **Points**, de gauche à droite de l'image :
  - premier œil : centre d'iris (468 ou 473), ou milieu des coins (33/133 ou 362/263) ;
  - second œil : l'autre centre ;
  - pointe du nez (1) ;
  - deux commissures (61 et 291).
  - [À VÉRIFIER] Quel indice tombe à gauche de l'image : dessine les points sur p03.
- **Gabarit « ffhq_512 »** (coordonnées normalisées, celles du gabarit qu'utilise FaceFusion), à multiplier par la taille :
  - (0,37691676 ; 0,46864664) ;
  - (0,62285697 ; 0,46912813) ;
  - (0,50123859 ; 0,61331904) ;
  - (0,39308822 ; 0,72541100) ;
  - (0,61150205 ; 0,72490465).
- **Similitude** estimée sur les 5 points, puis warp.
- **Recollage** : image + (crop′ − image)·masque′, par l'affine inverse. Hors du masque, les pixels de A sont conservés EXACTEMENT.
- **Masque « boîte »** :
  - bord nul de taille·0,5·flou/2, puis flou gaussien de σ = taille·0,5·flou·0,25, avec flou = 0,3 ;
  - en Mode 1, il est intersecté avec le détourage de la tête.

**E.2 LivePortrait, édition d'expression.**
1. Recadrage sur le gabarit ffhq_512, agrandi ×1,5 autour du nez, en 512, puis réduit à 256 (RGB, valeurs de 0 à 1, NCHW).
2. `feature_extractor(input)` donne `feature_volume`.
3. `motion_extractor(input)` donne pitch, yaw, roll, scale, t, exp (21 × 3) et kp.
4. R = Rz(roll)·Ry(yaw)·Rx(pitch), angles fournis en degrés. Points cible = scale·(kp·Rᵀ + exp) + t.
5. On modifie `exp` pour obtenir e′, puis : points source = scale·(kp·Rᵀ + e′) + t.
6. `stitcher(source, target)` donne la source corrigée.
7. `generator(feature_volume, source, target)` donne une image de 512² (RGB, de 0 à 1).
8. **Deux recollages** :
   - « boîte » : on recolle les pixels régénérés ; c'est flou, mais nécessaire pour créer du contenu (ouvrir les yeux) ;
   - « flot » : on calcule un flot optique DIS entre l'édition et la reconstruction (même générateur, exp inchangé), on l'applique à l'image pleine résolution, et on ajoute le résidu d'ombrage basse fréquence. La texture est conservée, et un flot < 0,05 px est mis à 0, donc l'image est exacte à intensité 0.
   - Évalue les deux sur p03 à p05.
9. **Curseurs.** Ce sont de petits décalages de coordonnées de `exp`, bornés par des limites mesurées.
   - Les formules de FaceFusion sont sous licence OpenRAIL-AS : vérifie-la avant de les reprendre.
   - Sinon, calibre une correspondance linéaire : perturbations unitaires de chaque coordonnée, puis blendshapes MediaPipe mesurés sur le résultat.
   - Pour l'ouverture des yeux et des lèvres, utilise les retargeters officiels, comme l'étude du Mode 1 :
     - yeux : entrée = points cible aplatis (63 valeurs) + rapport d'ouverture de chaque œil (distance 160–153 / 133–33, puis 385–373 / 263–362) + consigne (0 pour fermer, 0,6 pour ouvrir) ;
     - lèvres : entrée = points cible aplatis + rapport 13–14 / 291–61 + consigne (0 ou 1) ;
     - la sortie (21 × 3) s'ajoute aux points source, multipliée par |intensité|, avant le stitcher.

**E.3 FRAN différentiel.**
1. Recadrage sur le gabarit ffhq_512, en 1024 : entrée `target` (1 × 3 × 1024 × 1024, RGB de 0 à 1) et `direction` = [âge source, âge cible]/100, borné à [0, 1].
2. Sortie : RGB de 0 à 1.
3. Résultat = crop + (FRAN(a → b) − FRAN(a → a)), avec FRAN(a → a) mis en cache.
4. Masque de l'intérieur de la bouche et des accessoires, puis recollage par la boîte (E.1).
5. a est l'âge **déclaré**, et b = max(20, a − 5k).

**E.4 R2 sûr**, en flottant, dans les masques. W est la largeur du visage ; les flous sont mis à l'échelle de W/400.
- **Peau.**
  - Lab : g1 = flou σ 1,1, g2 = flou σ 5,5, g3 = flou σ 22.
  - Bande = g1 − g2, avec un « coring » exp(−(|bande_L|/10)²) et un seuillage doux (plancher 1,5).
  - Sortie = Lab − k_mid·s·bande·coring·masque peau, avec k_mid ≤ 0,5.
- **Teint.**
  - (g2 − g3) réduit de k_tone·s, autour de la moyenne locale, avec une pondération (L 0,5 ; a 1 ; b 1).
  - Même protection des fortes amplitudes : exp(−(|teint_L|/25)²), et seuillage doux à 0,7 × le plancher.
  - Contrôle : ΔC* ≥ −1 et aucun éclaircissement.
- **Unités des seuils.** Ils sont exprimés dans le Lab 8 bits d'OpenCV (L* × 2,55 ; a* et b* + 128). Convertis-les si tu travailles en Lab flottant.
- **Yeux**, ignorés si eyeBlink > 0,5 :
  - sclère : L + 4·s, sur les pixels déjà clairs seulement ;
  - rougeur a* : −35 % ;
  - iris : contraste local +12 %.
- **Déformation**, par des « bosses » gaussiennes guidées par les repères :
  - commissures (61, 291) : +1,1 % de W vers le haut et +0,5 % vers l'extérieur, σ = 0,25 × largeur de la bouche ;
  - pommettes (205, 425) : +0,6 % de W, σ = 0,10 W ;
  - têtes de sourcils (55, 65, 107 / 285, 295, 336) : +0,8 % vers le haut et +0,5 % vers l'extérieur, σ = 0,06 W ;
  - atténuée si le sujet sourit déjà : gain des commissures × max(0, 1 − sourire/0,7) et gain des sourcils × max(0, 1 − sourire), où sourire = moyenne de `mouthSmileLeft` et `mouthSmileRight`.
  - **Agrandissement des yeux et amincissement de la mâchoire : interdits.**

**E.5 Cibles antagonistes (Mode 1).**
- Pour chaque axe : s = pôle₁ − pôle₂ et s′ = clamp(2n − s, −cap, cap) ; pôle₁′ = max(s′, 0), pôle₂′ = max(−s′, 0).
- Valeurs : n = 0 par défaut ; cap = 0,6 pour commencer [À VÉRIFIER : à régler sur p03 à p05].
- Images clés à 0 ; 0,25 ; 0,5 ; 0,75 ; 1 de l'intensité.
- Après chaque image clé, mesure les blendshapes obtenus et consigne l'écart à la cible.

---

## Journal de relecture (28/11/2026)

Relecture adverse faite contre les résultats vérifiés des études, les modules des prototypes et l'aide hors ligne officielle de TouchDesigner 2025.33230. Aucune instance TouchDesigner n'était connectée : rien n'a été confirmé par `td_get_par_info`. Corrections apportées :

1. **Garde canonique (§4.8, annexe B)** : seuils corrigés (inversions et replis > 0,5 %, effondrement > 8 %, texture non observée en avertissement au-delà de 0,5 %), au lieu de 4 % ; règle de décision du Morphing complet précisée. L'ancien critère hérité (4 %) aurait refusé p03↔p05 et p04↔p05. Décisions et avertissements attendus pour p03 à p05 renseignés.
2. **Fondu (§2.3, §2.4, §4.9)** : la « lumière commune » était présentée comme acquise ; la vérification l'a infirmée (re-cadencée, pas harmonisée). Formule exacte du prototype à deux bandes ajoutée.
3. **Pose (§2.4, §4.4, §4.9)** : tangage « 2–3° » marqué non vérifié ; pose 3D imposée (la faible perspective biaise de +7 à +17°) ; effets mesurés sur la capture ajoutés ; 33 indices et poids Procrustes en annexe A.
4. **Cavités (§4.9)** : règle exacte de la bouche (variante a, seule vérifiée) ; ouverture des yeux par eyeBlink ramenée au rang de recommandation non vérifiée.
5. **Lunettes (§4.7, §4.9)** : le masque « classe 5 ≥ 0,5 et luminance < 100 » était celui de la mesure ; construction réelle du calque et fenêtre d'opacité [0,35 ; 0,65] ajoutées.
6. **Cibles chiffrées (§1.4, §2.4, §8.3)** : elles venaient d'un banc avec p01 et p02 ; valeurs par paire autorisée ajoutées, cible de halo ramenée à ≤ 0,1 % (p04→p05 mesuré à 0,05 %), pas du Mode 1 corrigé (0,2 et non 1/6), parité harmonisée entre §4.9 et §8.2.
7. **Visibilité (§4.9)** : constantes du prototype et convergence vers t aux extrémités.
8. **Confidentialité dans TouchDesigner (§5.2, §5.6, §5.7, §5.8)** : StorageManager interdit (persistance dans le .toe) ; table du WebSocket DAT purgée ; chemin explicite pour `TOP.save` ; paramètres de fichier vidés ; CrashAutoSave et .dmp ; caméra liée au consentement par expression ; règle « aucune capture ni lecture d'un visage privé par l'IA » ; publication de toute la racine par GitHub Pages en cas de fusion dans `main`.
9. **Vérifications TouchDesigner résolues** : `onProjectPreSave` (gabarit de la build), `sendBinary`, `ui.chooseFile` et `ui.chooseFolder`, GLSL MAT (`TDTexCoord`, page Attributes, plusieurs tampons), mipmaps (`inputfiltertype`, biais dans le shader), Working Color Space, paramètre `driver`, plafond Non-Commercial appliqué à la caméra, version de la roue mediapipe.
10. **Mode 1 et Mode 2 (§4.12, §4.13, annexe E)** : alignement SCRFD des études signalé ; masquage des accessoires et détente du front marqués « à mettre au point » ; budget d'identité complété ; choix R2 « s = 2 depuis A » à mesurer ; entrées des retargeters et atténuations de R2 précisées.
11. **Clarté et jalons** : section 0.1 ajoutée ; poussée autorisée sur la branche convenue, sans fusion ni publication d'images ; FRAN retiré du J0 tant que la question 3 n'a pas de réponse ; branche de référence confirmée ; accessibilité VoiceOver et suivi « 30 i/s » requalifiés.

Points restés ouverts : 14 marqueurs « à vérifier » sur 25 au départ (licence de `selfie_multiclass`, PNG 16 bits, accès simultané à la caméra, Continuity Camera dans TouchDesigner, VoiceOver, conversion HEIC, outils C2PA et IPTC, ΔL*, convention gauche/droite, plafond des cibles antagonistes, nom texte des métadonnées Procrustes, étiquette incrustée, point juridique sur le consentement), plus les noms exacts de paramètres à confirmer avec le MCP.
