# 07 — Faisabilité (ordinateur, iPhone, serveur), licences et droit

Étude du 27 novembre 2026. Rôles d'étude : navigateur (banc onnxruntime-web), veille (licences et droit), definir-oppose (serveurs gratuits).
Vérification adverse : verif-faisabilite (mesures refaites dans Chrome, premières mesures dans le moteur de Safari, licences ouvertes à la source, textes de loi lus sur EUR-Lex et Légifrance) ; critique-oppose (conditions des serveurs gratuits).

Voir aussi : [04 — Mode 1, changement de visage](04-mode1-changement-de-visage.md) · [05 — Mode 2, embellissement](05-mode2-embellissement.md) · [06 — Visage opposé](06-visage-oppose.md)

**Statut des affirmations.** *Vérifié* : refait ou relu à la source par le vérificateur, avec le même résultat. *Corrigé* : le vérificateur a trouvé autre chose, et c'est sa version qui est donnée. *Non vérifié* : affirmation d'un seul rôle, non refaite. *Rédacteur* : calcul ou déduction ajoutés à la rédaction à partir des chiffres cités, sans vérification par un tiers.

**Ce rapport n'est pas un avis juridique.** Il résume des textes lus le 27/11/2026. Les points marqués « à faire valider » demandent l'avis d'un juriste.

---

## L'essentiel

- **Où calculer.** L'utilisateur a décidé le 27/11/2026 que le calcul peut se faire sur un ordinateur, sur un iPhone ou sur un serveur gratuit. Les mesures permettent de répartir le travail entre les trois.
- **Sur l'iPhone, seules les briques légères tiennent** : les repères MediaPipe, le morph V20, la retouche classique du Mode 2 (R2, encore à porter en shaders) et la lecture d'images clés calculées ailleurs. Aucun modèle génératif testé n'y tient en l'état :
  - dans le moteur de Safari, un swapper ou un encodeur chargé occupe **environ 8 à 10 fois la taille de son fichier**, parfois davantage (section 1.4). Pour hyperswap, cela fait 3,2 à 4,3 Go, alors que la limite relevée sur iPhone 17 Pro est d'**environ 2 Go par onglet** ;
  - FRAN (âge) y monte à 5,4–6,0 Go ;
  - le générateur LivePortrait (expressions) **ne s'y exécute pas du tout**.

  Aucun vrai iPhone n'a été testé : ces conclusions viennent du même moteur, mesuré sur un Mac.
- **Sur un ordinateur, dans Chrome (WebGPU), tout fonctionne.** hyperswap prend 68 ms par image, FRAN 2,55 s et le générateur LivePortrait 9,2 s. Sur le même Mac, le moteur de Safari est 1,6 à 2,5 fois plus lent (*Vérifié*).
- **Serveurs gratuits :**
  - **jamais Google Colab**, dont la FAQ interdit « creating deepfakes » ;
  - **ZeroGPU** (Hugging Face) pour des essais : 2 Spaces gratuits, 5 min de GPU par jour et par visiteur connecté, Gradio et PyTorch seulement ;
  - **Oracle Always Free** pour un petit serveur sur CPU (2 cœurs Arm, 12 Go), dont la vitesse n'a pas été mesurée.

  Avec un serveur, les photos quittent l'appareil : le RGPD s'applique en entier.
- **Architecture recommandée** : le léger sur l'iPhone, le génératif en option explicite, sur un ordinateur ou un serveur. Le génératif ne calcule que quelques images clés, et l'appareil interpole entre elles.
- **Licences, Mode 1 avec swap : bloqué pour tout site public.**
  - Les modèles d'InsightFace (encodeur ArcFace, inswapper, détecteur SCRFD, glintr100) sont réservés à la recherche non commerciale.
  - HyperSwap (« ResearchRAIL ») n'a aucun texte de licence publié.
  - Héberger les poids ailleurs n'y change rien : ces licences limitent l'usage, pas seulement l'hébergement.
- **Licences des briques recommandées** : MediaPipe est sous Apache-2.0, onnxruntime-web sous MIT, LivePortrait sous MIT (à condition de remplacer sa détection InsightFace). Deux modèles posent problème :
  - **FRAN** : code et poids sous MIT, mais un **brevet américain** couvre son principe (US 12,307,616, Disney / ETH Zurich, en vigueur jusqu'en 2043 environ). Ses données d'entraînement viennent en outre de générateurs NVIDIA non commerciaux ;
  - **FairFace** : licence non commerciale, et non CC BY 4.0 comme on l'avait noté (*Corrigé*). Sa sortie « origine » l'exclut aussi de tout produit.
- **Droit européen :**
  - depuis le 2/8/2026, l'AI Act impose un **marquage lisible par machine** des images générées (art. 50(2)) et une **mention visible** pour les « deep fakes » (art. 50(4)) ;
  - l'Omnibus numérique (règlement 2026/1744) est **adopté** (JO du 24/7/2026). Son délai au 2/12/2026 ne vaut que pour les systèmes mis sur le marché avant le 2/8/2026, donc **pas pour une nouvelle fonction** ;
  - à partir du 2/12/2026, les systèmes qui génèrent des images intimes réalistes d'une personne identifiable sans son consentement deviennent une pratique interdite ;
  - déduire l'origine raciale d'une personne à partir de son visage est interdit depuis le 2/2/2025 (art. 5(1)(g)).
- **Droit français :**
  - Code pénal, art. 226-8 : diffuser sans consentement un contenu généré qui représente une personne, sans que son caractère artificiel soit évident ou mentionné, est puni d'1 an et 15 000 € (2 ans et 45 000 € en ligne) ;
  - art. 226-8-1 : pour un contenu à caractère sexuel, la mention ne protège pas, seul le consentement compte ;
  - droit à l'image (art. 9 du Code civil) et RGPD : un gabarit d'identité ArcFace est une donnée biométrique.
- **Garde-fous minimum :**
  - marquage et mention dès le lancement ;
  - consentement de la personne filmée, adultes seulement (âge déclaré) ;
  - portraits seulement, avec un filtre de nudité ;
  - aucun estimateur d'âge ou d'origine dans le produit ;
  - calcul local par défaut.

---

## 1. Où peut tourner chaque brique

### 1.1 Synthèse

Synthèse du rédacteur à partir des mesures des sections 1.3 à 1.5 et des rapports [04](04-mode1-changement-de-visage.md) et [05](05-mode2-embellissement.md). **La colonne « iPhone » est déduite** des mesures faites sur Mac dans le moteur de Safari et des limites publiées : aucun vrai iPhone n'a été testé.

| Brique | Rôle dans l'appli | iPhone (Safari) | Ordinateur, Chrome (WebGPU) | Ordinateur, Safari macOS | Ordinateur, Python |
|---|---|---|---|---|---|
| MediaPipe Face Landmarker (3,7 Mo) | repères 478 points, blendshapes | oui, déjà dans l'appli | oui | oui | oui |
| Morph V20 (WebGL) | morphing actuel | oui, déjà dans l'appli | oui | oui | — |
| Retouche classique R2 | Mode 2 par défaut ([05](05-mode2-embellissement.md)) | attendu : portage en shaders à faire, non mesuré | attendu | attendu | 0,10 s par image |
| Lecture d'images clés (déformation sur 478 points + fondu) | progressions des Modes 1 et 2 | attendu : même machinerie que le morph, non mesuré | oui | oui | — |
| FRAN (131 Mo) | âge : Mode 2, « contraire d'état » ([06](06-visage-oppose.md)) | **non** : 5,4–6,0 Go | 2,55 s par appel | 4,1 s par appel | 10,6 s sur CPU (10 à 13 s refait par verif-embellir, machine partagée) |
| Générateur LivePortrait (222 Mo) | expression contraire (06), « détente » (05), expression de B (04) | **non** : ne s'exécute pas | 9,2 s par image | **non** : ne s'exécute pas | 8,0 s sur CPU pour l'étape LivePortrait complète du Mode 2 (8 à 14 s refait par verif-embellir) |
| hyperswap (403 Mo) + ArcFace (174 Mo, ou 87 Mo en fp16) | swap : Mode 1 avec un vrai B, anti-visage de recherche (06) | **non** : 3,2–4,3 Go | 68 ms par image | 170 ms par image | 0,22 s (CoreML) à 0,31 s (CPU) (*Non vérifié*) |

Sur un serveur à GPU, toutes ces briques tourneraient vite : de l'ordre de 10 ms par swap, moins d'une seconde pour LivePortrait et FRAN. Ce n'est qu'une estimation du rôle navigateur (*Non vérifié*), car aucun serveur n'a été essayé (section 2).

Ce que cela donne pour chaque mode (*Rédacteur*) :

| Mode | Calcul à faire hors de l'iPhone | Ordre de grandeur dans Chrome | Sur l'iPhone |
|---|---|---|---|
| Mode 2 par défaut (R2) | aucun | — | tout |
| Mode 2 en option (FRAN différentiel, A′ et A″ calculés depuis A) | 3 appels FRAN : FRAN(âge → âge), mis en cache, puis un appel par image clé | ≈ 8 s | lecture des 2 images clés, déformation et fondu |
| Mode 1 « visage opposé », couche par défaut (expression contraire) | quelques images clés LivePortrait | ≈ 10 s par image clé (≈ 30 s pour 3) | lecture des images clés |
| Mode 1 avec un vrai B (swap) | 9 à 17 images clés de swap, d'après la veille | ≈ 1 à 3 s en tout (68 ms par swap, un ou deux swaps par clé, plus la création de session) | lecture ; publication bloquée par les licences (section 3) |

### 1.2 Protocole des mesures dans le navigateur

- **Même page de test**, onnxruntime-web 1.31.1 (version épinglée), servie en local sur un Mac Apple M3 Pro (GPU à 14 cœurs).
- **Deux moteurs :**
  - Chrome 158, piloté sans écran, un navigateur neuf à chaque essai ;
  - le **moteur WebKit de Safari 26.6**, piloté dans une WKWebView sous macOS 26.6.2, avec des processus neufs à chaque essai, fenêtre visible ou cachée (temps identiques).
- **Entrées** : recadrages alignés précalculés à partir des portraits anonymes p03 et p04. Les sorties ont été comparées à celles de Python (PSNR, cosinus) ; les temps sont des médianes de 3 à 30 essais. Les images produites par le banc sont **restées dans le dossier de travail local**, et p01 et p02 n'ont servi à aucun essai génératif.
- **Qui a mesuré quoi.**
  - Le rôle navigateur a mesuré Chrome seulement.
  - Le vérificateur a refait Chrome (temps 10 à 15 % plus courts que ceux du rôle, résultats identiques) et mesuré WebKit pour la première fois.
- **Code** : la page, le pilote et les plans du banc sont publiés dans [`outils/generatif/navigateur/`](outils/generatif/navigateur/), sans poids ni données. Le petit programme WKWebView du vérificateur est resté dans le dossier de travail local.

### 1.3 Temps par image : Chrome et moteur de Safari, sur le même Mac

| Modèle (taille du fichier) | Chrome WebGPU, vérificateur (rôle navigateur) | Moteur de Safari, WebGPU | Rapport |
|---|---|---|---|
| hyperswap_1b_256 (402,7 Mo) | 67,9 ms (75–80) | 168–171 ms | ×2,5 |
| ghost_1_256 en fp16 (257,8 Mo) | 52,1 ms (60) | 128 ms | ×2,5 |
| inswapper_128_fp16 (277,7 Mo) | 153 ms (171–179) | 325 ms | ×2,1 |
| arcface_w600k_r50 en fp16 (87,2 Mo) | 16,5 ms (17) | 32 ms | ×1,9 |
| FRAN, entrée 1024² (130,8 Mo) | 2 551 ms (2 731) | 4 096 ms | ×1,6 |
| Générateur LivePortrait (222,3 Mo) | 9 175 ms (10 432) | **échec** | — |
| Extracteur de mouvement LivePortrait (112,6 Mo) | 25 ms | 30 ms | ×1,2 |
| hyperswap sans WebGPU (WASM, 1 fil) | 1 492 ms (1 612) | 1 611 ms | ×1,08 |

Remarques (*Vérifié* sauf mention) :

- **Mêmes résultats qu'en Python** : PSNR de 55 dB pour hyperswap, 49,7 dB pour ghost fp16 et 44,7 dB pour inswapper ; cosinus de 0,9998 pour l'encodeur. Les images ne se distinguent pas à l'œil.
- **Chrome « normal »** : sans le drapeau `--enable-unsafe-webgpu`, hyperswap prend 68,0 ms, et le mode strict (tous les nœuds sur le GPU) est accepté.
- **Le moteur de Safari** expose `shader-f16`, mais pas `subgroups`.
- **Écart Safari / Chrome (*Corrigé*)** : le rôle navigateur supposait un facteur de 0,8 à 2. La mesure donne 1,6 à 2,5.
- **Le générateur LivePortrait échoue dans WebKit** avec les deux moteurs d'exécution d'onnxruntime-web (*Corrigé* : le rôle navigateur le donnait comme fonctionnel « dans le navigateur ») :
  - moteur WebGPU natif : « Failed to create a WebGPU compute pipeline: Failed to compile the shader source, generated metal » ;
  - moteur « JSEP » : « Pooling with kernelShape.length > 2 is not supported for NHWC format ».

  L'extracteur de mouvement passe. En l'état (ce modèle, onnxruntime-web 1.31.1), l'expression contraire ([06](06-visage-oppose.md)) et la « détente » ([05](05-mode2-embellissement.md)) ne peuvent donc pas être calculées dans Safari, ni sur Mac ni sur iPhone.
- **Dans Chrome**, le générateur LivePortrait renvoie une partie du calcul au CPU, à cause d'opérations sur des entiers 64 bits. Contrairement à ce qu'écrivait le rôle embellir, l'opération `ReduceL2` est bien prise en charge en WebGPU par la version 1.31.1 (*Corrigé*).
- **Démarrage** : la création d'une session prend de 0,3 à 1,9 s selon le modèle et le moteur. La première inférence est plus lente, à cause de la compilation des shaders (jusqu'à 1,5 s dans WebKit). Selon le rôle navigateur, le GPU peut aussi être perdu quand Safari passe en arrière-plan (*Non vérifié*).
- **Temps réel** : impossible. Même dans Chrome sur ce Mac, le swapper seul plafonne à une quinzaine d'images par seconde, sans compter la détection et le recollage (*Rédacteur* : 1 000 / 68). Le temps réel demanderait une appli native ou un serveur.

### 1.4 Mémoire : pourquoi l'iPhone bloque

Dans Chrome, la mémoire graphique est comptée dans un processus GPU séparé. **Dans WebKit, elle est imputée au processus de la page (WebContent)**, celui que le gardien de mémoire d'iOS (« jetsam ») arrête quand il dépasse sa limite.

| Modèle | Chrome : page + GPU, après ramasse-miettes | Moteur de Safari : processus de la page | Rapport à la taille du fichier (*Rédacteur*) |
|---|---|---|---|
| hyperswap | 1 263 + 842 Mo | 3,2–4,3 Go (pic 4,3 Go) | ≈ 8 à 11 |
| ghost fp16 | 993 + 687 Mo | 2,7–3,5 Go | ≈ 10 à 14 |
| inswapper fp16 | 849 + 636 Mo | 2,6–2,8 Go | ≈ 9 à 10 |
| arcface fp16 | 390 + 208 Mo | ≈ 0,9 Go | ≈ 10 |
| FRAN (1024²) | 569 + 2 341 Mo | 5,4–6,0 Go | ≈ 41 à 46 (les activations en 1024² dominent) |
| Générateur LivePortrait | 714 + 1 035 Mo | échec (≈ 1,8–2,0 Go au moment de l'erreur) | — |
| hyperswap en WASM | — | ≈ 2,2 Go | — |

- **Surcoût fixe** : onnxruntime-web et WebGPU ajoutent environ 0,2 à 0,3 Go (*Vérifié*).
- **Chiffre de Chrome (*Corrigé*)** : l'empreinte « 1,7 Go dans la page » du rôle navigateur comptait encore le fichier du modèle, pas encore libéré. Après un ramasse-miettes forcé, il reste 1,26 Go. De toute façon, les chiffres de Chrome ne valent pas pour l'iPhone.

**Les limites relevées sur iPhone** (*Vérifié* sur les sources) :

- Apple ne publie **aucune limite par onglet**.
- Forum développeurs d'Apple (avril 2026) : le processus de la page est tué à « ActiveHard 2048 MB » sur un iPhone 17 Pro de 12 Go. Un ingénieur d'Apple confirme que les iPhone ont des limites plus strictes que les iPad.
- Bug WebKit 256703 : arrêt au-delà d'environ 1,4 Go (iPad mini 6, iPhone 13 Pro).
- Bug WebKit 269777 (2024, iOS 17) : environ 1 Go de mémoire WASM allouable à la première visite, 300 à 500 Mo après un rechargement. C'est un doublon des bugs 269937 puis 272171, ce dernier corrigé par un agrandissement de la « Gigacage ».

**Conséquence.** hyperswap dépasse la limite de 1,6 à 2 fois, et FRAN d'environ 3 fois : l'arrêt de l'onglet est « quasi certain » selon le vérificateur. Seuls arcface fp16 (≈ 0,9 Go) et l'extracteur de mouvement LivePortrait (1,2 à 1,5 Go) restent sous 2 Go, et ils ne servent à rien seuls. Le vérificateur conseille de viser des modèles de **moins de 50 à 150 Mo**.

### 1.5 Vitesse estimée sur iPhone

- **Recalcul du vérificateur** (*Corrigé*), à partir de la mesure WebKit (170 ms sur 14 cœurs GPU), en supposant un débit proportionnel au nombre de cœurs et des fréquences voisines :
  - hyperswap ≈ 400 ms par image sur les iPhone Pro (300 à 800 ms selon la chauffe), de 450 ms à plus d'une seconde sur les puces à 4 ou 5 cœurs ;
  - soit ≈ 24 s pour 60 images (18 à 48 s), **si la mémoire tenait, ce qui n'est pas le cas** ;
  - l'estimation du rôle navigateur (≈ 190 ms, 10 à 25 s pour 60 images) était optimiste d'un facteur 2 environ.
- **Faits matériels vérifiés**, avec trois corrections de la table du rôle navigateur :
  - cœurs GPU : 6 sur les iPhone 15 Pro, 16 Pro et 17 Pro ; 5 sur les iPhone 14, 15, 16 et 17 ; 4 sur l'iPhone 13 et le SE 3 ;
  - **corrections** : l'iPhone Air (A19 Pro) a 5 cœurs, les iPhone 16e (A18) et 17e (A19) en ont 4. Les A19 appartiennent à la famille GPU « Apple10 », et non « Apple9 » comme l'A17 Pro et le M3 ;
  - iOS 26 tourne sur l'iPhone 11 et les suivants, ainsi que sur le SE de 2e génération (A13, 3 Go de mémoire).
- **WebGPU** est livré depuis Safari 26.0 (15/09/2025) sur iOS, iPadOS, macOS et visionOS, et le blog WebKit indique qu'ONNX Runtime y fonctionne (*Vérifié*).
- **Sans WebGPU** (iOS 18 ou antérieur), il ne reste que WASM : 1,6 à 4 s par image pour hyperswap, selon le rôle navigateur (*Non vérifié*).

### 1.6 Hébergement des poids et du site

Ces points comptent si l'appli est servie par GitHub Pages (*Vérifié* sur la documentation de GitHub et par lecture des en-têtes HTTP) :

- **Limites de GitHub Pages.** Un site publié fait au plus 1 Go, avec une bande passante « souple » de 100 Go par mois et 10 déploiements par heure. Git refuse les fichiers de plus de 100 Mio (avertissement dès 50 Mio). Pages n'est « not intended for … commercial SaaS ».
- **Les poids ne peuvent donc pas y être commités tels quels.** Mode 1 (hyperswap + arcface fp16) ≈ 490 Mo, Mode 2 (FRAN + LivePortrait) ≈ 470 Mo. À 0,5 Go par première visite, environ 200 visiteurs épuisent le quota mensuel (rôle navigateur).
- **Pas d'isolation entre origines sur Pages** (en-têtes COOP/COEP absents) : WASM reste mono-fil, soit 1,5 à 1,6 s par image pour hyperswap. WebGPU, lui, n'exige aucune isolation : le chemin rapide fonctionne sur Pages.
- **Héberger les poids ailleurs** est possible techniquement : Hugging Face répond avec les en-têtes CORS, jsDelivr avec CORP. Mais cela ne règle pas les licences (section 3).
- **Cache dans Safari.** Pages envoie `cache-control: max-age=600` : il faut ranger les modèles dans la Cache API ou l'OPFS. Les quotas de Safari 17 et suivants :
  - jusqu'à 60 % du disque par origine dans Safari, 15 % dans les autres applis ;
  - éviction « best effort » des données les moins récemment utilisées ;
  - l'ITP efface tout ce qu'un script a stocké après 7 jours d'usage de Safari sans visite du site ; une appli ajoutée à l'écran d'accueil a son propre compteur.

### 1.7 Le test à faire sur un vrai iPhone

- **Recommandation du vérificateur** : avant de décider, ouvrir la page manuelle du banc (`index.html?manual=1`, dans [`outils/generatif/navigateur/page/`](outils/generatif/navigateur/page/)) dans Safari sur un iPhone sous iOS 26, et noter si l'onglet est arrêté. Les poids s'obtiennent par l'annexe A ; les tenseurs d'entrée se régénèrent avec les scripts `prep.py` et `prep_edit.py` du même dossier.
- **Précaution (*Rédacteur*, déduite de la règle des contextes sécurisés, non testée).** WebGPU n'est exposé que dans un contexte sécurisé : HTTPS, ou `localhost` sur l'appareil lui-même. Une page ouverte sur l'iPhone à l'adresse `http://` locale du Mac n'aura donc pas accès à WebGPU. Il faut la servir en HTTPS, avec un certificat auquel l'iPhone fait confiance. La même règle vaut pour la caméra.
- **Serveur à prévoir (*Rédacteur*, d'après le code publié).** Le pilote `drive.mjs --serve-only` n'écoute que sur `127.0.0.1`, en HTTP : l'iPhone ne peut pas l'atteindre. Pour cet essai, il faut un autre serveur, en HTTPS et joignable depuis le réseau local, qui serve les mêmes chemins que le pilote (`/page/`, `/vendor/`, `/data/` et `/models/`). Il n'est pas fourni et n'a pas été essayé.

---

## 2. Options d'architecture

### 2.1 Les huit options étudiées par le vérificateur

| Option | Qualité | Confidentialité | Coût | Licences et droit | Inconnues, verdict |
|---|---|---|---|---|---|
| 1. Mode 1 dans le navigateur de l'appareil : swap précalculé, morph V20 pour les cheveux et le contour | visage intérieur net, identité de B atteinte (glintr100 0,74–0,79) ; expression, cheveux et contour de A jusqu'au morph final | totale | 0 € de calcul ; ≈ 0,5 Go de poids par premier visiteur, hors de Pages | **bloquant** (InsightFace, HyperSwap) | viable sur ordinateur seulement (68 ms dans Chrome, 170 ms dans Safari macOS) ; arrêt probable de l'onglet sur iPhone |
| 2. Mode 1 sur un serveur GPU : chaîne de type FaceFusion, ou éditeur par diffusion pour les cheveux | la meilleure avec des modèles ouverts ; la diffusion change la coiffure, mais l'identité devient « de cousin » et les images ne sont pas déterministes | faible : photos (ou gabarit biométrique) envoyées | estimations non mesurées : de l'ordre du centime par séquence (swap + LivePortrait), 0,02 à 0,1 € (diffusion) ; une machine GPU permanente coûte des centaines d'euros par mois | swappers bloqués ; diffusion sous Apache-2.0 à vérifier composant par composant ; RGPD complet | coût réel, cohérence d'une image à l'autre, acceptation de l'envoi des photos |
| 3. Mode 1 en appli iOS native (CoreML, Metal) | seule voie vers le temps réel caméra en local : Picsi.ai le montre avec inswapper-512-live, dont les poids ne sont pas publiés | totale | 99 $ par an (programme développeur), plus le développement | embarquer les poids, c'est les redistribuer : licence InsightFace indispensable ; règles de l'App Store | effort très élevé ; hyperswap ne passe sous CoreML qu'en mode `CPUOnly` ; LivePortrait non essayé |
| 4. Mode 1 hybride : morph V20 sur l'iPhone, 9 à 17 images clés calculées ailleurs | images clés réalistes ; fantômes limités aux cheveux et au contour | locale si l'ordinateur de l'utilisateur calcule | faible | mêmes licences que le swap ; marquage | non testé ; régularité perçue entre les clés |
| 5. Mode 2 « R2 » sur l'appareil (shaders) | modeste mais propre ; identité 0,97–0,99 | totale | 0 € | aucun poids non commercial ; exception « édition standard » à faire valider | portage en shaders à faire ; rendu sur peau foncée non testé |
| 6. Mode 2 génératif (FRAN + LivePortrait) dans le navigateur | vrai rajeunissement ; lissage visible dès A″ | totale | 0 € de calcul ; ≈ 470 Mo de poids | brevet FRAN, amont NVIDIA ; FairFace exclu | exclu sur iPhone ; 2 images clés possibles dans Chrome sur ordinateur |
| 7. Mode 2 sur un serveur GPU | R3s au mieux, ou éditeur par consigne | photo envoyée, mais aucun gabarit biométrique nécessaire | estimation : une fraction de centime par image clé | brevet FRAN dans les pays couverts ; RGPD | rien côté iPhone, hormis le réseau |
| 8. **Modes 1 et 2, hybride recommandé** : le léger sur l'iPhone, le génératif en option explicite sur ordinateur ou serveur, interpolation locale | R2 et morph par défaut ; en option, images clés génératives interpolées (rapport max/médiane de 1,4 à 1,9, [05](05-mode2-embellissement.md)) | locale par défaut, envoi seulement sur consentement explicite | faible | chemin par défaut sans licence non commerciale ; l'option hérite des contraintes ci-dessus | test réel sur iPhone ; passage du téléphone à l'ordinateur |

### 2.2 Classement du vérificateur

| Rang | Approche | Pourquoi |
|---|---|---|
| 1 | Mode 2 « R2 », retouche classique sur l'appareil | seule voie faisable dès maintenant sur iPhone : aucun modèle en plus, photos locales, aucune licence non commerciale ; qualité modeste |
| 2 | Mode 2 hybride : R2 par défaut, images clés génératives calculées sur ordinateur ou serveur, puis interpolées sur l'appareil | vrai rajeunissement sans dépendre de WebKit ; risques : brevet FRAN et amont NVIDIA, envoi de la photo si un serveur calcule |
| 3 | Mode 1 : morph V20 amélioré et images clés de swap calculées sur ordinateur, pour un usage privé de recherche | démontrable en local, visage net à chaque clé ; cheveux et expression de B non atteints ; publication bloquée par les licences |
| 4 | Serveur GPU avec des modèles sous Apache-2.0 ou MIT (diffusion, LivePortrait) | meilleur réalisme, cheveux compris ; photos envoyées, coût par requête, non-déterminisme |
| 5 | Appli iOS native | seule voie vers le temps réel en local ; effort maximal, revue App Store, licences toujours requises |
| 6 | Génératif dans Safari sur iPhone | **exclu en l'état** : 3,2 à 6,0 Go pour une limite d'environ 2 Go, LivePortrait non exécutable |

**Note du rédacteur.** Ce classement a été établi pour un Mode 1 avec un vrai B. Avec la définition du « visage opposé » recommandée au rapport [06](06-visage-oppose.md), le Mode 1 suit le même schéma que le rang 2 : des images clés LivePortrait (expression contraire), éventuellement complétées par FRAN, calculées sur un ordinateur ou un serveur, puis lues sur l'iPhone. La couche par défaut (expression contraire : LivePortrait et MediaPipe) n'utilise aucun modèle non commercial ; l'option âge hérite des réserves sur FRAN (section 3).

### 2.3 Serveurs gratuits

Ressources et conditions relevées sur les pages officielles le 27/11/2026 par le rôle definir-oppose, puis confirmées par critique-oppose, sauf mention contraire.

| Service | Ce qui est offert | Limites | Conditions pour des visages | Adapté ? |
|---|---|---|---|---|
| Hugging Face Spaces « statique » | hébergement gratuit ; le calcul se fait dans le navigateur du visiteur | aucun calcul côté serveur | politique de contenu sans règle explicite sur les deepfakes, mais interdiction des contenus sexuels non consentis et des atteintes à la vie privée (*Non vérifié*) | oui pour distribuer une appli qui calcule sur l'appareil ; Space privé tant que les poids sont non commerciaux |
| Hugging Face **ZeroGPU** | moitié d'une NVIDIA RTX Pro 6000 (48 Go), ou carte entière (96 Go, quota ×2), allouée à chaque appel ; 2 Spaces ZeroGPU par compte gratuit (compte de plus de 30 jours, e-mail vérifié) | GPU par jour et par visiteur : 2 min sans compte, 5 min avec un compte gratuit, 40 min en PRO ; 60 s par appel ; Gradio seulement, PyTorch 2.8 ou plus, pas de `torch.compile` ; ONNX non documenté | même politique de contenu ; photos envoyées à Hugging Face | oui pour des **essais consentis**, après un portage en PyTorch ; quota trop faible pour un usage public |
| Hugging Face Spaces sur CPU (Gradio, Docker) | 2 vCPU, 16 Go | n'est plus gratuit : plan payant exigé | — | non |
| Google **Colab** | GPU variable, sessions de 12 h au plus | — | la FAQ interdit « creating deepfakes » et « file hosting, media serving, or other web service offerings not related to interactive compute with Colab » | **non, jamais** |
| Kaggle Notebooks | ≈ 30 h de GPU par semaine, sessions de 9 à 12 h, selon des sources secondaires (*Non vérifié*) | usage en carnet, pas comme service web | conditions non lues | au mieux des essais hors ligne sur les portraits du banc |
| **Oracle Always Free** (Ampere A1) | 1 500 heures d'OCPU et 9 000 Go·h par mois, soit 2 cœurs Arm et 12 Go en continu | instance récupérée après 7 jours d'inactivité ; CPU seulement ; vitesse par image non mesurée | politique d'usage non relue | oui pour un petit serveur personnel ONNX sur CPU, si le Mac ou l'iPhone ne suffisent pas |
| Modal (offre Starter) | 30 $ de crédits par mois | crédits, pas une gratuité illimitée ; démarrage à froid | page de politique d'usage introuvable au moment de la lecture | possible pour une démonstration sur GPU |
| Lightning AI (offre Free) | 5 crédits, 25 de plus avec une carte bancaire | redémarrage toutes les 4 h ; numéro de téléphone demandé | non lues | expérimentation seulement |
| Cloudflare Workers AI | 10 000 « neurons » par jour | catalogue de Cloudflare seulement, aucun modèle de visage | non lues | non |

**Remarques du rédacteur.**
- Les implémentations d'origine de LivePortrait et de la réimplémentation publique de FRAN sont écrites en PyTorch. Le portage exigé par ZeroGPU partirait donc de code existant, mais il n'a pas été essayé.
- Sur le Mac, en Python sur CPU, l'étape LivePortrait du Mode 2 prenait 8 s et un appel FRAN 10,6 s, sur une machine chargée. Avec 2 cœurs Arm, Oracle sera vraisemblablement plus lent (non mesuré).

### 2.4 Si un serveur reçoit les photos

D'après le vérificateur :

- L'éditeur de l'appli devient **responsable de traitement**. Il lui faut :
  - un **consentement explicite** (RGPD art. 9(2)(a), par prudence) ;
  - une **analyse d'impact** probable (art. 35) ;
  - un **contrat de sous-traitance** avec l'hébergeur (art. 28) ;
  - un hébergement dans l'UE, ou des garanties de transfert ;
  - une **conservation nulle** : purge immédiate des photos et des résultats.
- **À coder côté serveur** : HTTPS, authentification, limitation de débit, filtre de nudité, journalisation minimale.
- **Ce qui sort de l'appareil** : au minimum le recadrage du visage. Pour un swap, s'y ajoute B ou son gabarit ArcFace de 512 nombres, qui est une donnée biométrique. Les couches recommandées pour le « visage opposé » et l'embellissement (LivePortrait, FRAN, R2) n'ont besoin d'**aucun gabarit d'identité**.

---

## 3. Licences des modèles

### 3.1 Modèle par modèle (vérifié à la source le 27/11/2026)

| Modèle | Utilisé pour | Licence du code | Licence des poids | Pour une appli publique | Statut |
|---|---|---|---|---|---|
| inswapper_128 (fp16) | swap ([04](04-mode1-changement-de-visage.md)) | MIT (InsightFace) | « non-commercial research purposes only » ; licence commerciale à demander à InsightFace (contact indiqué dans la section License de son README) | **exclu sans licence** | *Vérifié* |
| arcface_w600k_r50 (paquet buffalo_l) | encodeur d'identité des trois swappers ; anti-visage ([06](06-visage-oppose.md)) | MIT | non commerciale ; licence « recognition-oss-pack » à demander | **exclu sans licence** | *Vérifié* |
| antelopev2 : glintr100, scrfd_10g, genderage | juge d'identité, détection 5 points, âge (évaluation) | MIT | non commerciale : « ALL models are available for non-commercial research purposes only » (model zoo) | évaluation hors ligne seulement ; détection à remplacer par MediaPipe | *Vérifié* |
| hyperswap_1b_256 | swapper retenu ([04](04-mode1-changement-de-visage.md)) | — | « ResearchRAIL » sur la seule page de FaceFusion, **sans aucun texte publié** ; dépôts Hugging Face sans licence déclarée ; le fichier LICENSE.md de FaceFusion tient en deux lignes sans termes | aucun droit d'usage commercial ni de redistribution démontrable | *Vérifié* |
| ghost_1_256 | swapper | Apache-2.0 | Apache-2.0, mais son script de téléchargement récupère l'ArcFace d'InsightFace, ainsi que glintr100 et scrfd | bloqué par cette dépendance | *Vérifié* |
| crossface_ghost | convertisseur d'identité vers GHOST | — | « OpenRAIL-M » selon la seule page de FaceFusion, sans texte | non vérifiable | *Non vérifié* |
| gfpgan_1.4 | restauration du visage (déconseillée, [04](04-mode1-changement-de-visage.md)) | Apache-2.0, **sauf composants tiers** | code StyleGAN2 sous licence NVIDIA (« non-commercially means for research or evaluation purposes only ») ; DFDNet sous CC BY-NC-SA 4.0 ; entraîné sur FFHQ (CC BY-NC-SA 4.0) | n'entre dans aucune recette recommandée | *Corrigé* (« Apache-2.0 » seul était incomplet) |
| LivePortrait (extracteurs, générateur, stitcher, retargeters) | expressions ([04](04-mode1-changement-de-visage.md), [05](05-mode2-embellissement.md), [06](06-visage-oppose.md)) | MIT | MIT ; le LICENSE demande, pour un usage commercial, de « remove and replace InsightFace's detection models » | utilisable, avec la détection de MediaPipe | *Vérifié* |
| FRAN (`fran.onnx`, réimplémentation publique) | âge ([05](05-mode2-embellissement.md), [06](06-visage-oppose.md)) | MIT | MIT selon FaceFusion. Jeu d'entraînement Kaggle déclaré CC0, mais ses images sont « generated from StyleGAN3 and aged with SAM » : amont NVIDIA non commercial. **Brevet US 12,307,616 B2** (détails ci-dessous) | avis juridique avant toute diffusion publique ; ne pas héberger `fran.onnx` publiquement | *Vérifié* ; le brevet est un constat du vérificateur |
| FairFace (`fairface.onnx`) | âge de départ et contrôles hors ligne ([05](05-mode2-embellissement.md), [06](06-visage-oppose.md)) | aucun fichier LICENSE | FaceFusion le classe « Non-Commercial » ; la mention « CC BY 4.0 » du README porte sur les **données** | **jamais dans le produit** (licence et AI Act art. 5(1)(g)) | *Corrigé* (noté CC BY 4.0 au départ) |
| MediaPipe Face Landmarker et paquet `mediapipe` | repères, blendshapes (l'appli) | Apache-2.0 | Apache-2.0 (carte de modèle Face Mesh V2) | utilisable | *Vérifié* |
| onnxruntime-web 1.31.1 | moteur ONNX dans le navigateur | MIT | — | utilisable | *Vérifié* |
| SFace (OpenCV Zoo) | second juge d'identité (évaluation, [04](04-mode1-changement-de-visage.md)) | Apache-2.0 | Apache-2.0 (mention du dossier OpenCV Zoo) ; données d'entraînement non précisées | évaluation | relevé par verif-qualite, non revu par verif-faisabilite |
| AuraFace | piste d'encodeur d'identité ouvert | Apache-2.0 | Apache-2.0, mais le dépôt embarque des fichiers d'InsightFace (scrfd et genderage, mêmes empreintes SHA-256 que dans antelopev2) ; son glintr100.onnx est un autre modèle | piste possible, sans reprendre les fichiers d'InsightFace ; qualité non testée | *Vérifié* |
| FLUX.2 klein 4B (3,9 G paramètres), Qwen-Image-Edit-2511 (20 G) | éditeurs par diffusion, sur serveur | apache-2.0 selon l'API de Hugging Face | idem | à vérifier composant par composant | *Vérifié* (licence déclarée) ; non testés |
| TrustMark (Adobe) | filigrane invisible pour le marquage | MIT (fichier LICENSE relu par le rédacteur) | MIT aussi pour les modèles, selon la veille | utilisable | modèles *Non vérifié* |

**Le brevet de FRAN** (*Vérifié* par le vérificateur sur Google Patents) :
- **Titulaires et dates** : US 12,307,616 B2, ETH Zurich et Disney ; déposé le 13/09/2021, accordé le 20/05/2025, expiration vers le 16/04/2043.
- **Revendication 1**, résumée par le vérificateur : « image + image d'âge d'entrée + image d'âge cible → modèle → combinaison ». C'est précisément le principe de FRAN.
- **Famille** : GB2612881B, GB2632743B, et des titres au Canada, en Australie et en Nouvelle-Zélande. Aucun brevet européen (EP) n'a été trouvé, à confirmer sur Espacenet.
- **Conséquence** : la licence MIT du code ne couvre ni le brevet ni les données d'amont. Diffuser publiquement dans ces pays présente un risque.

### 3.2 Ce que cela implique, brique par brique

| Brique proposée | Modèles | Bloquant pour un site public ? |
|---|---|---|
| Morph V20, retouche R2, lecture d'images clés | MediaPipe | non |
| Expression contraire, couche par défaut du « visage opposé » ([06](06-visage-oppose.md)) | LivePortrait, avec MediaPipe pour la détection | non pour la licence ; mais calcul impossible dans Safari |
| Option âge : FRAN différentiel ([05](05-mode2-embellissement.md)), contraire d'état ([06](06-visage-oppose.md)) | FRAN | à risque : brevet (États-Unis, Royaume-Uni, Canada, Australie, Nouvelle-Zélande) et amont NVIDIA ; avis juridique |
| Anti-visage contraint, recherche ([06](06-visage-oppose.md)) | ArcFace + hyperswap | **oui** |
| Swap vers un vrai B ([04](04-mode1-changement-de-visage.md)) | SCRFD, ArcFace, hyperswap (ou inswapper, ghost) | **oui** |
| Contrôles d'identité, d'âge et d'origine | glintr100, SFace, FairFace, genderage | hors produit : évaluation hors ligne seulement, et jamais FairFace sur des utilisateurs |

Pour un Mode 1 public **avec swap**, le vérificateur ne voit que trois voies :
1. obtenir une licence d'InsightFace (inswapper et « recognition-oss-pack ») ;
2. passer par un serveur avec un éditeur sous Apache-2.0 (Qwen-Image-Edit-2511, FLUX.2 klein 4B), en acceptant la dérive d'identité et l'envoi des photos ;
3. entraîner un swapper compact sur un encodeur d'identité sous licence ouverte, ce qui est un projet long.

### 3.3 Corrections apportées aux notes de départ

- **FairFace** était noté « CC BY 4.0 » dans le registre des modèles et dans le rapport embellir : c'est faux pour les poids (*Corrigé*). Le vérificateur a corrigé le registre local.
- **FRAN** était noté « MIT » : c'est exact pour le code et les poids, mais incomplet, puisque le brevet et les données d'amont restent à clarifier.
- **HyperSwap** était noté « recherche seulement » : en réalité, aucun texte ne documente même ce droit de recherche.
- **GFPGAN** : sous Apache-2.0, sauf ses composants tiers non commerciaux.
- **Chaîne R3s du Mode 2** : SCRFD, FairFace et genderage n'y servaient pas qu'à l'évaluation. Ils fixaient l'alignement et l'âge de départ (constat de verif-embellir).

---

## 4. Droit

### 4.1 AI Act (règlement (UE) 2024/1689)

Texte lu sur EUR-Lex par le vérificateur (*Vérifié*).

| Article | Ce qu'il dit | Pour l'appli |
|---|---|---|
| 113 | application générale au 2/8/2026 ; les chapitres I et II (dont les interdictions de l'art. 5) s'appliquent depuis le 2/2/2025 | les obligations de transparence s'appliquent déjà |
| 50(2) | le fournisseur d'un système qui génère des images de synthèse veille à ce que les sorties soient « marked in a machine-readable format and detectable as artificially generated or manipulated ». Exception : si le système « perform[s] an assistive function for standard editing or do[es] not substantially alter the input data » | swap, FRAN, LivePortrait : marquage obligatoire. Une retouche R2 légère pourrait relever de l'exception, **à faire valider** |
| 3(60) et 50(4) | un « deep fake » est un contenu généré ou manipulé qui « resembles existing persons » et « would falsely appear to a person to be authentic or truthful ». Le déployeur doit l'indiquer. Pour une œuvre manifestement artistique, créative ou fictionnelle, une mention adaptée, qui ne gêne pas l'œuvre, suffit | A′, A″ et le B « opposé » ressemblent à une personne réelle (A) : mention visible. Le puzzle peut relever du régime « œuvre créative », **à faire valider** |
| 50(5) | information claire, au plus tard à la première exposition, et accessible | mention dès la première image générée |
| 50(3) | le déployeur d'un système de reconnaissance des émotions ou de catégorisation biométrique doit informer les personnes exposées | selon le vérificateur, un estimateur d'âge embarqué en relève, sauf fonction purement accessoire (considérant 16) : d'où l'âge déclaré |
| 5(1)(g) | interdit la catégorisation biométrique de personnes visant à « deduce or infer their race » (ainsi que leurs opinions politiques, leur religion ou leur orientation sexuelle) | aucun classifieur d'« origine » (FairFace) sur les utilisateurs ; amende jusqu'à 35 M€ ou 7 % du chiffre d'affaires mondial (art. 99(3)) |
| 2(8) et 3(11) | la recherche et le développement avant la mise sur le marché ou en service ne sont pas couverts, sauf les essais en conditions réelles. La mise en service n'exige pas d'activité commerciale | les études hors ligne de ce dossier relèvent de cette exclusion ; un site public, même gratuit, n'en relève pas |
| 2(10) | une personne physique qui utilise le système à titre purement personnel n'a pas les obligations du déployeur | selon la veille, l'éditeur qui affiche ou publie les résultats les garde, **à faire valider** |
| 2(12) | une licence libre n'exempte pas des art. 5 et 50 | publier le code en open source ne dispense de rien |
| 99(4) | jusqu'à 15 M€ ou 3 % du chiffre d'affaires mondial pour un manquement à l'art. 50 | — |

Qui est « fournisseur » ou « déployeur » ici ? D'après la lecture de l'étude, l'éditeur de l'appli est le fournisseur pour le marquage (art. 50(2)) et le déployeur pour la mention (art. 50(4)). **À faire valider.**

### 4.2 Omnibus numérique sur l'IA (règlement (UE) 2026/1744) : état vérifié

Le vérificateur a lu le texte publié sur EUR-Lex.

- **Il est adopté, pas seulement proposé** : règlement du 8/7/2026, publié au JO le 24/7/2026, en vigueur depuis le 27/7/2026, troisième jour après sa publication (*Vérifié*).
- **Nouvel art. 111(4)** : les fournisseurs de systèmes mis sur le marché **avant le 2/8/2026** ont jusqu'au 2/12/2026 pour appliquer l'art. 50(2) (*Vérifié*). **Une fonction lancée après le 2/8/2026 n'a droit à aucun délai** : c'est le cas des Modes 1 et 2.
- **Nouvelles interdictions, applicables à partir du 2/12/2026** (*Vérifié* pour la date ; contenu résumé par la veille) :
  - art. 5(1)(ba) : les systèmes qui génèrent des images réalistes des parties intimes d'une personne identifiable, ou de cette personne dans une activité sexuelle explicite, sans son consentement libre, spécifique, éclairé et explicite ;
  - art. 5(1)(bb) : les contenus pédocriminels.
- **Autres changements :**
  - le régime « haut risque » de l'annexe III est reporté au 2/12/2027, ce qui ne concerne pas l'appli ;
  - l'art. 50(7) est réécrit : il porte sur les codes de pratique, et un acte d'exécution n'est prévu que si le code est jugé inadéquat ;
  - l'art. 50(4) n'est ni supprimé ni allégé.
- **Non revérifié** : les dates de la position du Parlement européen (16/06/2026) et du Conseil (29/06/2026).

### 4.3 Code de pratique sur la transparence des contenus générés par IA

- **Statut** : version finale publiée le 10/06/2026 (*Vérifié*). La Commission et le Comité IA l'ont **confirmé** comme « an adequate voluntary tool » (*Corrigé* : la veille disait l'évaluation « en cours »).
- **Icônes de l'UE** : facultatives (« may use »), alors que la veille les présentait comme attendues (*Corrigé*).
- **Marquage** : selon la veille, le code demande « at least two layers of machine-readable marking », c'est-à-dire des métadonnées signées et un filigrane imperceptible. Le nombre de couches n'a pas été revérifié dans le PDF.
- **Mise en œuvre possible**, proposée par la veille et non testée :
  - métadonnées IPTC `DigitalSourceType` = `compositeWithTrainedAlgorithmicMedia` ;
  - un manifeste C2PA ;
  - un filigrane TrustMark.

### 4.4 Code pénal français

| Article | Ce qui est puni | Peines | Statut |
|---|---|---|---|
| 226-8 (modifié par la loi SREN n° 2024-449, art. 15 ; en vigueur depuis le 23/5/2024) | porter à la connaissance du public ou d'un tiers, sans le consentement de la personne, un montage ou « un contenu visuel ou sonore généré par un traitement algorithmique et représentant l'image ou les paroles d'une personne », « s'il n'apparaît pas à l'évidence qu'il s'agit d'un contenu généré algorithmiquement ou s'il n'en est pas expressément fait mention » | 1 an et 15 000 € ; 2 ans et 45 000 € par un service de communication en ligne | *Vérifié* sur Légifrance. *Corrigé* sur la lecture : l'infraction suppose à la fois l'absence de consentement et l'absence d'évidence ou de mention. L'un **ou** l'autre suffit à l'écarter, et cumuler les deux reste la bonne pratique |
| 226-8-1 (créé par la loi SREN, art. 21) | la même diffusion pour un contenu **à caractère sexuel**, qu'il porte une mention ou non | 2 ans et 60 000 € ; 3 ans et 75 000 € en ligne | *Vérifié* |
| 226-4-1 | usurper l'identité d'un tiers, ou utiliser des données permettant de l'identifier, pour troubler sa tranquillité ou porter atteinte à son honneur | 1 an et 15 000 € | *Non vérifié* (cité par la veille) |

### 4.5 Droit à l'image et RGPD

- **Code civil, art. 9** : « Chacun a droit au respect de sa vie privée » (en vigueur depuis le 19/07/1970, *Vérifié*). La jurisprudence en tire un droit exclusif de chacun sur son image : il faut une autorisation pour la fixer et la diffuser, et le juge des référés peut être saisi (résumé de la veille).
- **Loi n° 2024-120 du 19/02/2024** : les parents protègent en commun le droit à l'image de leur enfant (art. 372-1 du Code civil). *Vérifié* sur des sources secondaires ; la version consolidée n'a pas été ouverte.
- **RGPD** (*Vérifié* sur EUR-Lex) :
  - art. 4(14) : une donnée biométrique est le résultat d'un traitement technique spécifique qui permet l'identification unique. **Un gabarit ArcFace en est une** ;
  - art. 9(1) : interdit le traitement de ces données « aux fins d'identifier une personne physique de manière unique », sauf exceptions, dont le consentement explicite (art. 9(2)(a)). Un swap ne vise pas l'identification, mais la veille conseille de traiter ces gabarits comme sensibles, par prudence ;
  - considérant 51 : une photo n'est une donnée biométrique que si elle passe par un tel traitement technique ;
  - art. 2(2)(c) : l'utilisateur qui reste dans un cadre strictement personnel bénéficie de l'exemption domestique ;
  - art. 8(1) : un mineur consent seul à partir de 16 ans par défaut, et chaque État peut abaisser cet âge jusqu'à 13 ans. La France a retenu 15 ans, selon la loi Informatique et Libertés (art. 45), que le vérificateur n'a pas rouvert.
- **CNIL (publication du 10/04/2018 sur la biométrie)** : il faut préférer que la personne garde la « maîtrise exclusive » de son gabarit, « conservé en sa possession (sur son appareil mobile) » (*Vérifié*).
- **En pratique** : si tout est calculé sur l'appareil, l'éditeur ne reçoit rien et n'est en principe pas responsable du traitement de ces images (lecture de la veille, non revérifiée). Dès qu'un serveur reçoit les photos, le RGPD s'applique en entier (section 2.4).

### 4.6 Autres règles

- **App Store** (seulement en cas d'appli native iOS) : règles 1.2, 5.1.2(i) et 5.1.2(vi) (*Vérifié* sur les formulations). La date de mise à jour citée par la veille (16/10/2026) n'apparaît pas sur la page lue.
  - 1.2 : les applis de création par IA doivent prévenir et retirer l'imagerie intime non consentie, « including imagery generated using AI tools » ;
  - 5.1.2(i) : tout partage avec une IA tierce doit être annoncé et autorisé explicitement ;
  - 5.1.2(vi) : les données de « facial mapping » ne servent ni au marketing ni à l'exploration de données.
- **DSA, art. 28** : lignes directrices de la Commission du 14/07/2025 sur la protection des mineurs. Elles visent les plateformes en ligne (*Non vérifié*).
- **Loi n° 2023-451, art. 5** : mentions « Image retouchée » et « Image virtuelle ». Elle ne vise que l'influence commerciale (*Non vérifié*).

### 4.7 Garde-fous qui en découlent

1. **Marquage lisible par machine dès le lancement** (art. 50(2)), sur chaque image générée et chaque export (section 4.3).
2. **Mention visible « Image modifiée par IA »** dès la première image (art. 50(4) et 50(5), art. 226-8), dans le puzzle comme dans les exports. L'icône de l'UE est facultative.
3. **Consentement**, attesté pour chaque photo, de la personne filmée (A). En Mode 1 avec un vrai B, il faut aussi le consentement de B et les droits sur sa photo.
4. **Adultes seulement, sur âge déclaré.** Aucun estimateur d'âge ou d'origine dans le produit (art. 5(1)(g) et 50(3)).
5. **Portraits seulement**, avec un filtre de nudité et sans aucun modèle de corps, pour rester hors de l'art. 5(1)(ba) de l'AI Act et de l'art. 226-8-1 du Code pénal.
6. **Calcul local par défaut**, sans stocker de gabarit d'identité. Un serveur seulement sur consentement explicite, avec les mesures de la section 2.4.
7. **Ni personnalité publique ni galerie de célébrités** (veille). C'est cohérent avec l'exclusion de p01 et p02, portraits officiels de personnalités politiques, de tous les essais génératifs.
8. **Aucun poids non commercial hébergé publiquement**, et pas de FRAN public avant un avis juridique.

---

## 5. Ce qui a été vérifié, et ce qui ne l'a pas été

**Vérifié par verif-faisabilite :**
- les temps et résultats de Chrome, refaits, et les nouvelles mesures dans le moteur de Safari (temps, mémoire, échec de LivePortrait) ;
- les faits matériels sur l'iPhone, les bugs WebKit, le fil du forum d'Apple et WebGPU dans Safari 26 ;
- les limites et en-têtes de GitHub Pages, de Hugging Face et de jsDelivr, ainsi que les quotas de stockage de Safari ;
- chaque licence, ouverte à la source, et le brevet de FRAN ;
- l'AI Act sur EUR-Lex, l'Omnibus 2026/1744 sur EUR-Lex ;
- les art. 226-8 et 226-8-1 sur Légifrance, l'art. 9 du Code civil, le RGPD, la publication de la CNIL et les règles de l'App Store.

**Vérifié par critique-oppose** : les conditions des serveurs gratuits (Hugging Face, ZeroGPU, Colab, Oracle, Modal, Lightning, Cloudflare).

**Corrigé :**
- l'estimation de vitesse sur iPhone (×2) et l'écart Safari / Chrome (×1,6 à ×2,5, et non ×0,8 à ×2) ;
- la mémoire mesurée dans Chrome (0,4 Go de trop) et « LivePortrait fonctionne dans le navigateur » (dans Chrome seulement) ;
- la table matérielle des iPhone (trois modèles) ;
- `ReduceL2` (pris en charge) et « 1 à 3 s par composante » (faux pour le générateur LivePortrait : 9,2 s) ;
- la licence de FairFace, la licence complète de GFPGAN, et la présence de modèles non commerciaux dans la chaîne R3s ;
- l'adéquation du Code de pratique (confirmée), les icônes de l'UE (facultatives) et la lecture de l'art. 226-8 (le consentement **ou** la mention écarte l'infraction).

**Non vérifié :**
- aucune mesure sur un vrai iPhone ni sur un ordinateur autre qu'un Mac M3 Pro ;
- la vitesse sur Oracle A1, et tout coût de serveur (estimations) ;
- les quotas de Kaggle, et les politiques d'usage d'Oracle, Modal, Lightning, Cloudflare et Hugging Face ;
- le nombre de couches de marquage du Code de pratique ;
- les dates du Parlement et du Conseil pour l'Omnibus ; l'absence de brevet européen pour FRAN ;
- l'art. 45 de la loi Informatique et Libertés et la version consolidée de l'art. 372-1 du Code civil ;
- l'art. 226-4-1, le DSA (art. 28) et la loi n° 2023-451 ;
- la licence des modèles TrustMark, et les outils de marquage proposés (IPTC, C2PA, TrustMark), non testés.

---

## 6. Questions ouvertes pour l'utilisateur

1. Accepter que les images clés génératives (âge, expression contraire) soient **calculées sur un ordinateur** (Chrome), puis lues sur l'iPhone ? Sinon, faut-il un serveur, ce qui veut dire envoyer les photos ?
2. L'appli restera-t-elle un **usage privé de recherche** ou deviendra-t-elle un **site public** ? Dans le second cas, il faut renoncer au swap ou obtenir une licence d'InsightFace, et demander un avis juridique sur FRAN.
3. Faire le **test réel sur iPhone** (page du banc servie en HTTPS) avant de choisir l'architecture ?
4. Une **appli iOS native** est-elle envisageable (99 $ par an, revue de l'App Store, développement lourd) ?
5. Où placer la mention « Image modifiée par IA » dans le puzzle, et sous quelle forme ?
6. Est-il acceptable de **demander l'âge** à l'utilisateur, et de refuser les options d'âge s'il ne le donne pas ?

---

## Annexe A — Obtenir les modèles

**Aucun poids, binaire ou bibliothèque tierce n'est publié dans ce dépôt.** Pour refaire les essais :

- télécharger depuis les sources officielles ci-dessous, en ONNX ou au format `.task` de MediaPipe uniquement, sans aucun fichier « pickle » (`.pth`, `.ckpt`, `.pkl`) ni code téléchargé exécuté ;
- contrôler l'empreinte SHA-256 de chaque fichier. Pour les fichiers de FaceFusion, elle est identique à l'empreinte publiée par Hugging Face ; l'archive d'InsightFace n'en publie pas ;
- ranger les poids hors de l'historique git. Le code publié sous [`outils/`](outils/) les cherche par défaut dans `work/modeles/` à la racine du dépôt, un dossier déjà ignoré par le `.gitignore`. La variable `FACESWAP_MODELS` permet de changer cet emplacement.

**Télécharger un modèle ne donne aucun droit d'usage** : la licence de chaque modèle s'applique (section 3). Les modèles d'InsightFace et HyperSwap sont réservés à un usage de recherche non commercial.

| Fichier | Source officielle | Taille (octets) | SHA-256 |
|---|---|---|---|
| `inswapper_128_fp16.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/inswapper_128_fp16.onnx | 277 680 829 | `c4eccca86ad177586c85c28bf1a64a9d9ed237e283a15818d831f7facfd3f420` |
| `hyperswap_1b_256.onnx` | https://huggingface.co/facefusion/models-3.3.0/resolve/main/hyperswap_1b_256.onnx | 402 742 682 | `5124031789c42f71b9558fb71954ef7aedb6da7ed9fac79293e23c61a792a73e` |
| `ghost_1_256.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/ghost_1_256.onnx | 514 902 950 | `4eac28021ae80128e9262080cf0da850e3190e41862650c9e805f9a516b3e924` |
| `crossface_ghost.onnx` | https://huggingface.co/facefusion/models-3.4.0/resolve/main/crossface_ghost.onnx | 22 083 800 | `9ec5862d9ff1f723a7380ea89baf87cddec9c56670d4db766702657939284957` |
| `arcface_w600k_r50.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/arcface_w600k_r50.onnx | 174 388 474 | `f1f79dc3b0b79a69f94799af1fffebff09fbd78fd96a275fd8f0cbbea23270d1` |
| `antelopev2.zip` (archive InsightFace) | https://github.com/deepinsight/insightface/releases/download/v0.7/antelopev2.zip | 360 662 982 | `8e182f14fc6e80b3bfa375b33eb6cff7ee05d8ef7633e738d1c89021dcf0c5c5` |
| ↳ `glintr100.onnx` (extrait) | archive ci-dessus | 260 665 334 | `4ab1d6435d639628a6f3e5008dd4f929edf4c4124b1a7169e1048f9fef534cdf` |
| ↳ `scrfd_10g_bnkps.onnx` (extrait) | archive ci-dessus | 16 923 827 | `5838f7fe053675b1c7a08b633df49e7af5495cee0493c7dcf6697200b85b5b91` |
| ↳ `genderage.onnx` (extrait) | archive ci-dessus | 1 322 532 | `4fde69b1c810857b88c64a335084f1c3fe8f01246c9a191b48c7bb756d6652fb` |
| `gfpgan_1.4.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/gfpgan_1.4.onnx | 340 299 087 | `accc4757b26bdb89b32b4d3500d4f79c9dff97c1dd7c7104bf9dcb95e3311385` |
| `fran.onnx` | https://huggingface.co/facefusion/models-3.6.0/resolve/main/fran.onnx | 130 785 959 | `725bb979bda169e0469de31d35ded1f6fcca3413440564d375c92c863570933b` |
| `live_portrait_feature_extractor.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_feature_extractor.onnx | 3 354 251 | `980d26afc9af6d1b6c946329df08b89a4a8582c9bb668d9475f5254e69434d15` |
| `live_portrait_motion_extractor.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_motion_extractor.onnx | 112 636 642 | `ef4a00ff50d5d864994eeecb226dc3b298e62afacec8fa4fc8b912835ec4b0ab` |
| `live_portrait_generator.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_generator.onnx | 222 263 347 | `db9274114fed504226c5921fc736b9558505e68682e7448631aea7b62cb3048a` |
| `live_portrait_stitcher.onnx` | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_stitcher.onnx | 193 259 | `c6683427edf3e0c3a86e61b1dea1e6dad56c557f5e711fec93966cfb34fd5f87` |
| `live_portrait_eye_retargeter.onnx` (« visage opposé » seulement : ouverture des yeux) | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_eye_retargeter.onnx | 581 421 | `13cf8b06f0a314e6e65b4a47fea5ce270edb79cd54359c4d273f2c139820276b` |
| `live_portrait_lip_retargeter.onnx` (« visage opposé » seulement : ouverture des lèvres) | https://huggingface.co/facefusion/models-3.0.0/resolve/main/live_portrait_lip_retargeter.onnx | 151 022 | `0f5b76344d0bfbb44c8a0b1ec57a4a7c36fd38db530338777a48c4a33a02d71f` |
| `fairface.onnx` (évaluation hors ligne seulement) | https://huggingface.co/facefusion/models-3.0.0/resolve/main/fairface.onnx | 85 170 772 | `b176b1e4b0739496e7943af7ba4ff306271fecf837bca5ec5d9a48201959db37` |
| `face_landmarker.task` (MediaPipe, le modèle de l'appli) | https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task | 3 758 596 | `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` |
| `face_recognition_sface_2021dec.onnx` (OpenCV Zoo) | https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx | 38 696 353 | `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` |
| `onnxruntime-web-1.31.1.tgz` (paquet npm) | https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.31.1.tgz | 34 586 352 | `bdccdb9fbb9ab537247c0c734e9b1d2b1b338b4f2a09faa58f0dc1cfa27c312c` |

**Fichiers dérivés**, produits localement et non téléchargés : `arcface_w600k_r50_fp16.onnx` (87 206 715 octets) et `ghost_1_256_fp16.onnx` (257 782 265 octets). Ils sont obtenus par `onnxruntime.transformers.float16.convert_float_to_float16(keep_io_types=True)`, avec le script `convert.py` de [`outils/generatif/navigateur/scripts/`](outils/generatif/navigateur/scripts/), et héritent de la licence du modèle d'origine. Leurs empreintes de référence :
- `fb5d682290e14283c4165f1177fb87eb85f4f88ce4d0703ee28d32d6f11baa1a` (arcface fp16) ;
- `6fbf7254b88fe8dad63dbc7dcdeec39c597d9e7071e7bf29a604db9b760dcc27` (ghost fp16).

Une autre version d'onnxruntime peut produire un fichier différent.

---

## Sources

Rapports d'étude internes (JSON, restés dans le dossier de travail local) : `navigateur`, `veille`, `definir-oppose`, `verif-faisabilite`, `critique-oppose`, `verif-embellir`, ainsi que le registre des modèles `MODELS.md`.

Sources publiques citées :
- AI Act, règlement (UE) 2024/1689 : https://eur-lex.europa.eu/eli/reg/2024/1689/oj
- Omnibus numérique sur l'IA, règlement (UE) 2026/1744 : https://eur-lex.europa.eu/eli/reg/2026/1744/oj
- Code de pratique sur les contenus générés par IA : https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content
- RGPD, règlement (UE) 2016/679 : https://eur-lex.europa.eu/eli/reg/2016/679/oj
- Loi SREN n° 2024-449 (art. 226-8 et 226-8-1 du Code pénal) : https://www.legifrance.gouv.fr/eli/loi/2024/5/21/2024-449/jo/texte
- Code civil, art. 9 : https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006419288
- App Store Review Guidelines : https://developer.apple.com/app-store/review/guidelines/
- InsightFace (section License) : https://github.com/deepinsight/insightface
- Licences des modèles de FaceFusion : https://docs.facefusion.io/introduction/licenses ; modèles ONNX : https://huggingface.co/facefusion
- LivePortrait : https://huggingface.co/KlingTeam/LivePortrait
- GFPGAN : https://github.com/TencentARC/GFPGAN
- FRAN, réimplémentation : https://github.com/ry-lu/pytorch-face-reaging-network ; jeu d'entraînement : https://www.kaggle.com/datasets/penpentled/aged-synthetic-images ; brevet : https://patents.google.com/patent/US12307616
- FairFace : https://github.com/dchen236/FairFace
- MediaPipe : https://github.com/google-ai-edge/mediapipe ; https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker
- AuraFace : https://huggingface.co/fal/AuraFace-v1
- FLUX.2 klein 4B : https://huggingface.co/black-forest-labs/FLUX.2-klein-4B ; Qwen-Image-Edit-2511 : https://huggingface.co/Qwen/Qwen-Image-Edit-2511
- WebKit, Safari 26.0 et WebGPU : https://webkit.org/blog/17333/webkit-features-in-safari-26-0/ ; stockage : https://webkit.org/blog/14403/updates-to-storage-policy/ et https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/
- Bugs WebKit : https://bugs.webkit.org/show_bug.cgi?id=269777 ; https://bugs.webkit.org/show_bug.cgi?id=256703
- Forum développeurs d'Apple (limite « ActiveHard 2048 MB ») : https://developer.apple.com/forums/thread/823061
- Comparatif des iPhone : https://www.apple.com/iphone/compare/ ; familles GPU Metal : https://developer.apple.com/metal/feature-sets/
- GitHub Pages : https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits ; fichiers volumineux : https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
- Hugging Face Spaces : https://huggingface.co/docs/hub/spaces-overview ; ZeroGPU : https://huggingface.co/docs/hub/spaces-zerogpu ; politique de contenu : https://huggingface.co/content-policy
- Google Colab, FAQ : https://research.google.com/colaboratory/faq.html
- Oracle Cloud Always Free : https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- Modal : https://modal.com/pricing ; Lightning AI : https://lightning.ai/pricing ; Cloudflare Workers AI : https://developers.cloudflare.com/workers-ai/platform/pricing/
