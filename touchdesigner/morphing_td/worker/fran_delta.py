"""fran_delta.py — rajeunissement avancé FRAN « différentiel » pour le mode 2 en direct.

Code original (numpy, OpenCV, onnxruntime). Ne dépend ni de FaceFusion ni de TouchDesigner.
Il sert au worker (calcul au moment de l'image figée) et aux tests (rendu CPU de référence du
transport par le maillage, identique à ce que doit faire le GPU).

Chaîne (spec §4.13 point 3, annexe E.1 et E.3) :
  1. image figée (RGB 8 bits, carré 768) + ses 478 repères MediaPipe (pixels, y vers le bas) ;
  2. aligner()        : similitude par moindres carrés de 5 points (iris 468/473, nez 1,
                        commissures 61/291) vers le gabarit ffhq_512 × 1024 → recadrage 1024² ;
  3. calculer_deltas(): Δ_k = FRAN(a → b_k) − FRAN(a → a), b_k = max(20, a − 5k), k ∈ {1, 2},
                        FRAN(a → a) calculé une fois et mis en cache ; refus si a < 21 ;
  4. masques()        : boîte E.1 × fondu de l'ovale (bord du maillage) × bouche × yeux × accessoires ;
  5. corriger_teint() : jamais d'éclaircissement du teint (basse fréquence de ΔL* ≤ 0), rides gardées ;
  6. stocker()        : Δ masqué réduit (512² par défaut), float16 ;
  7. en direct (GPU)  : rendu des triangles du maillage, positions = repères de l'image courante,
                        coordonnées de texture = repères de l'image figée passés par l'affine du
                        recadrage (coords_texture()) ; sortie = image courante + Δ transporté (additif),
                        AVANT la retouche R2. Référence CPU : transporter().

Conventions de coordonnées
  - « px » (repères, affines publiques) : x vers la droite, y vers le bas, le pixel i couvre [i, i+1),
    son centre est en i + 0,5 (comme data/landmarks.json et le worker : x_px = x_norm × côté).
  - OpenCV (warpAffine, remap) compte le centre du pixel i en i : conversion interne seulement.
  - Images : RGB (pas BGR), uint8 0..255 ou float 0..1 (sRGB). Δ : float, unité = niveau sRGB / 255.

Intégration J8 (worker/fran_worker.py, processus séparé lancé à la demande par TouchDesigner) :
  - les noms d'étapes de la progression ne contiennent aucun âge (« identite », « k1 », « k2 ») ;
  - calculer_image_figee(..., deltas_image=True) rend aussi Δ_k ramené dans l'image figée (contrôle de
    parité de la source TEST seulement : TouchDesigner compare A_k = F + Δ_k au rendu transporté).

Modèle fran.onnx (FaceFusion models-3.6.0, SHA-256 ci-dessous ; poids identiques octet pour octet à
best_unet_model.pth de T.J.T. Roelofs, timroelofs123/face_re-aging, MIT 2024 : FaceFusion l'attribue à
tort à ry-lu ; méthode brevetée US 12,307,616 B2, option désactivée par défaut, usage privé et local) :
  entrées  target    float32 [batch, 3, 1024, 1024], RGB 0..1 ;
           direction float32 [2] = [âge source, âge cible] / 100, borné à [0, 1] ;
  sortie   output    float32 [batch, 3, 1024, 1024] = clip(target + masque_interne · δ, 0, 1)
           (image COMPLÈTE ; δ est calculé par 9 tuiles 512² au pas de 256, moyennées) ;
  batch symbolique : le fixer à 1 (add_free_dimension_override_by_name) pour des formes statiques.
"""
from __future__ import annotations

import hashlib
import math
import os
import time

# Télémétrie d'onnxruntime (SDK 1DS de Microsoft, active par défaut dans la roue officielle macOS 1.32.0 :
# événements écrits dans ~/Library/Application Support/Microsoft/DeveloperTools/.onnxruntime et envoyés en
# HTTPS à mobile.events.data.microsoft.com, mesuré le 28/11/2026) : coupée pour tout processus qui importe
# ce module, AVANT l'import d'onnxruntime (lui-même tardif, dans les fonctions de session). Un processus qui
# a déjà importé onnxruntime sans cette variable garde la télémétrie : la poser aussi dans l'environnement.
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, Optional, Sequence, Tuple

import cv2
import numpy as np

# ---------------------------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------------------------
SHA256_FRAN = "725bb979bda169e0469de31d35ded1f6fcca3413440564d375c92c863570933b"
TAILLE_FRAN = 1024
AGE_DECLARE_MIN = 21          # refus en dessous (adultes seulement, et b ≥ 20 doit rester < a)
AGE_DECLARE_MAX = 100         # refus au-delà : « direction » = âge / 100 bornée à 1 (au-delà, Δ réduit ou nul)
AGE_CIBLE_MIN = 20            # jamais de cible sous 20 ans
PAS_ANS = 5                   # A′ : −5 ans, A″ : −10 ans
K_MAX = 2                     # jamais au-delà de −10 ans

# Gabarit « ffhq_512 » (coordonnées normalisées, spec annexe E.1), ordre de GAUCHE à DROITE de l'image :
# œil gauche de l'image, œil droit de l'image, pointe du nez, commissure gauche, commissure droite.
GABARIT_FFHQ_512 = np.array([
	[0.37691676, 0.46864664],
	[0.62285697, 0.46912813],
	[0.50123859, 0.61331904],
	[0.39308822, 0.72541100],
	[0.61150205, 0.72490465]], np.float64)
# Indices MediaPipe dans le même ordre (vérifié sur p03 et p05 : 468 et 61 tombent à gauche de l'image).
INDICES_5_POINTS = (468, 473, 1, 61, 291)

# Contours MediaPipe (spec annexe A).
OVALE = (10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152,
	148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109)
BOUCHE_INT_HAUT = (78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308)
BOUCHE_INT_BAS = (78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308)
LEVRES_EXT = (61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91)
OEIL_G_IMAGE = (33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7)
OEIL_D_IMAGE = (362, 398, 384, 385, 386, 387, 388, 466, 263, 249, 390, 373, 374, 380, 381, 382)
SOURCILS = ((70, 63, 105, 66, 107, 55, 65, 52, 53, 46), (300, 293, 334, 296, 336, 285, 295, 282, 283, 276))


class AgeRefuse(ValueError):
	"""Âge déclaré hors du domaine autorisé (adultes, a ≥ 21)."""


class Annule(RuntimeError):
	"""Calcul annulé par l'appelant (message « cancel » du worker)."""


# ---------------------------------------------------------------------------------------------
# Âges
# ---------------------------------------------------------------------------------------------
def cibles_ages(age_declare: float, ks: Iterable[int] = (1, 2)) -> Dict[int, float]:
	"""Âges cibles b_k = max(20, a − 5k) pour k ∈ ks (1 → A′, 2 → A″).
	Refus (AgeRefuse) si a < 21, si a > 100 (FRAN code l'âge sur [0, 100] : au-delà, l'effet annoncé
	−5 / −10 ans serait faux), si a n'est pas un nombre fini ; ValueError si k ∉ {1, 2}."""
	a = float(age_declare)
	if not math.isfinite(a) or a < AGE_DECLARE_MIN:
		raise AgeRefuse("âge déclaré %r : le rajeunissement avancé est réservé aux adultes de %d ans ou plus"
			% (age_declare, AGE_DECLARE_MIN))
	if a > AGE_DECLARE_MAX:
		raise AgeRefuse("âge déclaré %r : au-delà de %d ans, hors du domaine du modèle" % (age_declare, AGE_DECLARE_MAX))
	out = {}
	for k in ks:
		k = int(k)
		if k < 1 or k > K_MAX:
			raise ValueError("k = %d : seuls A′ (k = 1) et A″ (k = 2) existent (jamais plus de −10 ans)" % k)
		out[k] = max(float(AGE_CIBLE_MIN), a - PAS_ANS * k)
	return out


def direction(age_source: float, age_cible: float) -> np.ndarray:
	"""Entrée « direction » de FRAN : [âge source, âge cible] / 100, bornée à [0, 1] (float32, forme [2])."""
	return np.clip(np.array([age_source, age_cible], np.float32) / np.float32(100.0), 0.0, 1.0).astype(np.float32)


# ---------------------------------------------------------------------------------------------
# Modèle et session
# ---------------------------------------------------------------------------------------------
def sha256_fichier(chemin: str) -> str:
	h = hashlib.sha256()
	with open(chemin, "rb") as f:
		for bloc in iter(lambda: f.read(1 << 20), b""):
			h.update(bloc)
	return h.hexdigest()


def verifier_modele(chemin: str, attendu: str = SHA256_FRAN) -> bool:
	return os.path.isfile(chemin) and sha256_fichier(chemin) == attendu


@dataclass
class InfoSession:
	fournisseur: str                       # « CoreML/CPUAndGPU », « CoreML/ALL », « CoreML/CPUOnly » ou « CPU »
	fournisseurs_onnx: Tuple[str, ...]
	ms_creation: float
	essais: list = field(default_factory=list)   # [(fournisseur, erreur)] des essais refusés


def options_coreml(unites: str, cache: Optional[str]) -> dict:
	"""Options du fournisseur CoreML (onnxruntime ≥ 1.20, spec §6.2)."""
	o = {"ModelFormat": "MLProgram", "MLComputeUnits": unites, "RequireStaticInputShapes": "1",
		"EnableOnSubgraphs": "0"}
	if cache:
		o["ModelCacheDirectory"] = cache
	return o


def creer_session(chemin: str, fournisseur: str = "auto", cache_coreml: Optional[str] = None,
		threads: int = 4, unites: Sequence[str] = ("CPUAndGPU", "ALL", "CPUOnly"),
		verifier: bool = True, controle: Optional[Callable[[object], bool]] = None):
	"""Crée la session FRAN. Renvoie (session, InfoSession).

	fournisseur : « auto » (CoreML dans l'ordre de `unites`, puis CPU), « coreml:<unités> » ou « cpu ».
	threads     : intra_op_num_threads du CPU (4 : laisse des cœurs à TouchDesigner).
	cache_coreml: dossier privé, hors Git, pour les modèles CoreML compilés (créé en 0700).
	controle    : fonction optionnelle (session) → bool exécutée après création (ex. un appel sur une
	              entrée fixe comparée au CPU) ; si elle échoue, on passe au fournisseur suivant.
	Lève FileNotFoundError / ValueError si le modèle est absent ou a une autre empreinte."""
	import onnxruntime as ort
	if not os.path.isfile(chemin):
		raise FileNotFoundError("modèle FRAN absent")
	if verifier and sha256_fichier(chemin) != SHA256_FRAN:
		raise ValueError("empreinte de fran.onnx inattendue")
	if cache_coreml:
		os.makedirs(cache_coreml, mode=0o700, exist_ok=True)

	def opts():
		so = ort.SessionOptions()
		so.log_severity_level = 3
		so.intra_op_num_threads = int(threads)
		so.inter_op_num_threads = 1
		so.add_free_dimension_override_by_name("batch", 1)   # formes statiques (CoreML, constantes)
		return so

	essais = []
	if fournisseur == "cpu":
		candidats = []
	elif fournisseur.startswith("coreml:"):
		candidats = [fournisseur.split(":", 1)[1]]
	else:
		candidats = list(unites) if "CoreMLExecutionProvider" in ort.get_available_providers() else []
	for u in candidats:
		t0 = time.perf_counter()
		try:
			s = ort.InferenceSession(chemin, opts(), providers=[("CoreMLExecutionProvider", options_coreml(u, cache_coreml)),
				"CPUExecutionProvider"])
			if controle is not None and not controle(s):
				raise RuntimeError("contrôle de parité refusé")
			return s, InfoSession("CoreML/" + u, tuple(s.get_providers()), (time.perf_counter() - t0) * 1000.0, essais)
		except Exception as e:   # partition refusée, compilation impossible, parité hors tolérance
			essais.append(("CoreML/" + u, "%s: %s" % (type(e).__name__, str(e)[:200])))
	t0 = time.perf_counter()
	s = ort.InferenceSession(chemin, opts(), providers=["CPUExecutionProvider"])
	return s, InfoSession("CPU", tuple(s.get_providers()), (time.perf_counter() - t0) * 1000.0, essais)


def executer_fran(session, crop, age_source: float, age_cible: float) -> np.ndarray:
	"""Un appel FRAN. crop : (1024, 1024, 3) RGB uint8 ou float 0..1. Renvoie float32 (1024, 1024, 3) 0..1."""
	x = np.asarray(crop)
	x = x.astype(np.float32) / np.float32(255.0) if x.dtype == np.uint8 else x.astype(np.float32)
	if x.shape != (TAILLE_FRAN, TAILLE_FRAN, 3):
		raise ValueError("recadrage attendu (1024, 1024, 3), reçu %r" % (x.shape,))
	entree = np.ascontiguousarray(x.transpose(2, 0, 1)[None])
	y = session.run(["output"], {"target": entree, "direction": direction(age_source, age_cible)})[0]
	return np.ascontiguousarray(y[0].transpose(1, 2, 0), dtype=np.float32)


def calculer_deltas(session, crop, age_declare: float, ks: Iterable[int] = (1, 2),
		cache: Optional[dict] = None, progression: Optional[Callable[[float, str], None]] = None,
		annule: Optional[Callable[[], bool]] = None) -> Dict[int, np.ndarray]:
	"""Δ_k = FRAN(a → b_k) − FRAN(a → a) dans l'espace du recadrage (float32, (1024, 1024, 3), unité 0..1).

	cache : dict de l'appelant ; FRAN(a → a) y est rangé sous la clé ('identite', a) et réutilisé
	        (une nouvelle image figée doit utiliser un NOUVEAU dict).
	progression(fraction, etape) et annule() : appelés entre deux appels FRAN (worker : progress / cancel).
	Lève AgeRefuse si a < 21, Annule si annule() devient vrai."""
	cibles = cibles_ages(age_declare, ks)
	a = float(age_declare)
	cache = {} if cache is None else cache
	cle = ("identite", a)
	n = len(cibles) + (0 if cle in cache else 1)
	fait = 0

	def etape(nom):
		if annule is not None and annule():
			raise Annule(nom)
		if progression is not None:
			progression(fait / max(n, 1), nom)

	if cle not in cache:
		etape("identite")                     # FRAN(a → a) ; jamais d'âge dans un nom d'étape
		cache[cle] = executer_fran(session, crop, a, a)
		fait += 1
	ident = cache[cle]
	out = {}
	for k, b in cibles.items():
		etape("k%d" % k)                      # FRAN(a → b_k)
		if b == a:
			out[k] = np.zeros_like(ident)
		else:
			out[k] = executer_fran(session, crop, a, b) - ident
		fait += 1
	if progression is not None:
		progression(1.0, "terminé")
	return out


def calculer_deltas_parallele(sessions, crop, age_declare: float, ks: Iterable[int] = (1, 2),
		progression: Optional[Callable[[float, str], None]] = None,
		annule: Optional[Callable[[], bool]] = None,
		initialiser_fil: Optional[Callable[[], object]] = None) -> Dict[int, np.ndarray]:
	"""Comme calculer_deltas, mais les appels FRAN(a → a) et FRAN(a → b_k) tournent EN MÊME TEMPS, un par
	session (J8 : CoreML « CPUOnly » n'occupe qu'≈ 1 cœur par appel ; 3 appels parallèles prennent 12 s au
	lieu de 17 s sur M3 Pro, sans toucher au GPU de TouchDesigner). Il faut au moins 1 + len(ks) sessions.
	L'annulation n'est vérifiée qu'avant le lancement et à la fin (un appel en cours ne s'interrompt pas).
	initialiser_fil : appelé au début de chaque fil « fran-appel » (revue J8 : la priorité « utilitaire » du
	worker doit valoir pour les fils qui font vraiment les appels, pas seulement pour le fil « fran »)."""
	import concurrent.futures
	cibles = cibles_ages(age_declare, ks)
	a = float(age_declare)
	travaux = [("identite", a)] + [("k%d" % k, b) for k, b in cibles.items()]
	if len(sessions) < len(travaux):
		raise ValueError("%d sessions pour %d appels" % (len(sessions), len(travaux)))
	if annule is not None and annule():
		raise Annule("identite")
	if progression is not None:
		progression(0.0, "identite")
	sorties, fait = {}, 0
	with concurrent.futures.ThreadPoolExecutor(len(travaux), thread_name_prefix="fran-appel",
			initializer=initialiser_fil) as pool:
		futurs = {pool.submit(executer_fran, s, crop, a, b): nom for s, (nom, b) in zip(sessions, travaux)}
		for f in concurrent.futures.as_completed(futurs):
			sorties[futurs[f]] = f.result()
			fait += 1
			if progression is not None and fait < len(travaux):
				progression(fait / len(travaux), "k%d" % min(fait, K_MAX))
	if annule is not None and annule():
		raise Annule("fin")
	ident = sorties["identite"]
	out = {k: (np.zeros_like(ident) if b == a else sorties["k%d" % k] - ident) for k, b in cibles.items()}
	if progression is not None:
		progression(1.0, "terminé")
	return out


# ---------------------------------------------------------------------------------------------
# Alignement (annexe E.1)
# ---------------------------------------------------------------------------------------------
def cinq_points(reperes) -> np.ndarray:
	"""Les 5 points (px) dans l'ordre du gabarit : iris 468, iris 473, nez 1, commissures 61, 291."""
	lm = np.asarray(reperes, np.float64)
	return lm[list(INDICES_5_POINTS), :2].copy()


def similitude(src, dst) -> np.ndarray:
	"""Similitude (rotation, échelle uniforme, translation ; jamais de symétrie) qui minimise
	Σ‖s·R·src_i + t − dst_i‖² (solution fermée d'Umeyama). Renvoie la matrice 2 × 3."""
	X = np.asarray(src, np.float64)
	Y = np.asarray(dst, np.float64)
	mx, my = X.mean(0), Y.mean(0)
	Xc, Yc = X - mx, Y - my
	var = (Xc ** 2).sum() / len(X)
	if var <= 1e-12:
		raise ValueError("points sources confondus")
	cov = Yc.T @ Xc / len(X)
	U, S, Vt = np.linalg.svd(cov)
	d = np.sign(np.linalg.det(U @ Vt)) or 1.0
	D = np.diag([1.0, d])
	R = U @ D @ Vt
	s = float(np.trace(np.diag(S) @ D) / var)
	t = my - s * R @ mx
	return np.hstack([s * R, t[:, None]])


def affine_recadrage(reperes, taille: int = TAILLE_FRAN) -> np.ndarray:
	"""Affine 2 × 3 (px image → px recadrage) qui amène les 5 points sur le gabarit ffhq_512 × taille."""
	return similitude(cinq_points(reperes), GABARIT_FFHQ_512 * float(taille))


def _vers_opencv(M_px: np.ndarray) -> np.ndarray:
	"""Affine en convention px (centre en i + 0,5) → convention OpenCV (centre en i)."""
	A = M_px[:, :2]
	b = M_px[:, 2] + A @ np.array([0.5, 0.5]) - 0.5
	return np.hstack([A, b[:, None]])


def inverser(M: np.ndarray) -> np.ndarray:
	return cv2.invertAffineTransform(np.asarray(M, np.float64))


def appliquer_affine(M: np.ndarray, pts) -> np.ndarray:
	p = np.asarray(pts, np.float64)[..., :2]
	return p @ M[:, :2].T + M[:, 2]


INTERPOLATIONS = {"lineaire": cv2.INTER_LINEAR, "cubique": cv2.INTER_CUBIC, "lanczos": cv2.INTER_LANCZOS4}


def aligner(image, reperes, taille: int = TAILLE_FRAN, interpolation: str = "cubique",
		bord: str = "replique") -> Tuple[np.ndarray, np.ndarray]:
	"""Recadrage FRAN de l'image figée. Renvoie (crop (taille, taille, 3) du même type que l'image,
	affine M 2 × 3 px image → px recadrage).
	interpolation « cubique » par défaut : le visage est agrandi ≈ ×2 (768 → 1024) ; la bilinéaire
	adoucit les pores que FRAN doit voir, Lanczos-4 sonne davantage pour un gain nul.
	bord « replique » : hors de l'image, la dernière rangée est prolongée (pas de bord artificiel que
	le U-Net prendrait pour un contour) ; « blanc » pour les portraits préparés sur fond blanc."""
	M = affine_recadrage(reperes, taille)
	img = np.asarray(image)
	mode = cv2.BORDER_REPLICATE if bord == "replique" else cv2.BORDER_CONSTANT
	val = (255, 255, 255) if img.dtype == np.uint8 else (1.0, 1.0, 1.0)
	crop = cv2.warpAffine(img, _vers_opencv(M), (taille, taille), flags=INTERPOLATIONS[interpolation],
		borderMode=mode, borderValue=val)
	if crop.dtype != np.uint8:
		crop = np.clip(crop, 0.0, 1.0)
	return crop, M


def part_hors_image(M: np.ndarray, cote_image: int, taille: int = TAILLE_FRAN) -> float:
	"""Part du recadrage qui tombe hors de l'image source (pixels prolongés par le bord)."""
	Mi = inverser(M)
	ys, xs = np.mgrid[0:taille:8, 0:taille:8] + 0.5 * 8
	p = appliquer_affine(Mi, np.stack([xs.ravel(), ys.ravel()], 1))
	dehors = (p[:, 0] < 0) | (p[:, 1] < 0) | (p[:, 0] > cote_image) | (p[:, 1] > cote_image)
	return float(dehors.mean())


def vers_image(delta_crop, M: np.ndarray, cote_image: int) -> np.ndarray:
	"""Ramène un champ du recadrage (Δ, masque) dans l'image (px), par l'affine inverse.
	Pré-filtre anti-repliement quand le recadrage est plus fin que l'image (échelle s > 1)."""
	d = np.asarray(delta_crop, np.float32)
	s = math.sqrt(abs(np.linalg.det(M[:, :2])))        # px du recadrage par px de l'image
	if s > 1.25:
		d = cv2.GaussianBlur(d, (0, 0), 0.5 * math.sqrt(s * s - 1.0))
	# WARP_INVERSE_MAP : chaque pixel p de l'image lit le recadrage en M(p).
	return cv2.warpAffine(d, _vers_opencv(M), (cote_image, cote_image),
		flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


# ---------------------------------------------------------------------------------------------
# Masques (espace du recadrage)
# ---------------------------------------------------------------------------------------------
def masque_boite(taille: int = TAILLE_FRAN, flou: float = 0.3) -> np.ndarray:
	"""Masque « boîte » de l'annexe E.1 : bord nul de taille·0,5·flou/2 px, puis flou gaussien
	σ = taille·0,5·flou·0,25. float32 (taille, taille), 1 au centre."""
	largeur = taille * 0.5 * flou
	bord = max(int(largeur // 2), 1)
	m = np.zeros((taille, taille), np.float32)
	m[bord:taille - bord, bord:taille - bord] = 1.0
	if largeur > 0:
		m = cv2.GaussianBlur(m, (0, 0), largeur * 0.25, borderType=cv2.BORDER_CONSTANT)
	return m


def _remplir(points_px, taille: int) -> np.ndarray:
	"""Polygone rempli (float32 0/1), sommets en px (centre du pixel en i + 0,5), précision 1/16 px."""
	m = np.zeros((taille, taille), np.uint8)
	p = np.round((np.asarray(points_px, np.float64)[:, :2] - 0.5) * 16).astype(np.int32)
	cv2.fillPoly(m, [p], 1, lineType=cv2.LINE_AA, shift=4)
	return m.astype(np.float32)


def _adoucir(m: np.ndarray, dilatation: float, sigma: float) -> np.ndarray:
	"""Dilatation (px, par distance) puis flou gaussien σ."""
	m = np.asarray(m, np.float32)
	if dilatation > 0:
		d = cv2.distanceTransform((m < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
		m = np.maximum(m, (d <= dilatation).astype(np.float32))
	if sigma > 0:
		m = cv2.GaussianBlur(m, (0, 0), sigma)
	return np.clip(m, 0.0, 1.0)


def echelle_visage(reperes_crop) -> float:
	"""Distance inter-iris dans l'espace considéré (≈ 252 px dans le recadrage 1024)."""
	lm = np.asarray(reperes_crop, np.float64)
	return float(np.linalg.norm(lm[473, :2] - lm[468, :2]))


def polygone_bouche(reperes) -> np.ndarray:
	lm = np.asarray(reperes, np.float64)
	return np.vstack([lm[list(BOUCHE_INT_HAUT), :2], lm[list(BOUCHE_INT_BAS[::-1][1:-1]), :2]])


def masque_bouche(reperes_crop, taille: int = TAILLE_FRAN, dilatation: float = 0.025,
		sigma: float = 0.012) -> np.ndarray:
	"""Intérieur de la bouche (lèvres internes), dilaté et adouci ; dilatation et σ en fraction de la
	distance inter-iris. 1 dans la bouche (à EXCLURE du Δ)."""
	e = echelle_visage(reperes_crop)
	return _adoucir(_remplir(polygone_bouche(reperes_crop), taille), dilatation * e, sigma * e)


def masque_yeux(reperes_crop, taille: int = TAILLE_FRAN, dilatation: float = 0.02,
		sigma: float = 0.012) -> np.ndarray:
	"""Fentes des deux yeux (paupières), dilatées et adoucies. 1 dans l'œil (sclère, iris)."""
	lm = np.asarray(reperes_crop, np.float64)
	e = echelle_visage(lm)
	m = np.maximum(_remplir(lm[list(OEIL_G_IMAGE), :2], taille), _remplir(lm[list(OEIL_D_IMAGE), :2], taille))
	return _adoucir(m, dilatation * e, sigma * e)


def masque_ovale(reperes_crop, taille: int = TAILLE_FRAN, fondu: float = 0.08) -> np.ndarray:
	"""Intérieur de l'ovale du visage avec un fondu vers 0 SUR le bord (bord du maillage) :
	m = lissé(distance intérieure / (fondu × distance inter-iris)). 0 sur l'ovale et dehors."""
	lm = np.asarray(reperes_crop, np.float64)
	e = echelle_visage(lm)
	dedans = _remplir(lm[list(OVALE), :2], taille)
	d = cv2.distanceTransform((dedans > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
	x = np.clip(d / max(fondu * e, 1e-6), 0.0, 1.0)
	return (x * x * (3.0 - 2.0 * x)).astype(np.float32)


def masque_peau(reperes_crop, taille: int = TAILLE_FRAN) -> np.ndarray:
	"""Peau du visage (contrôles colorimétriques, correction du teint) : ovale érodé (fondu 0,08)
	moins les yeux, les sourcils et les lèvres (externes), dilatés. float32 0..1."""
	lm = np.asarray(reperes_crop, np.float64)
	e = echelle_visage(lm)
	trous = np.maximum(masque_yeux(lm, taille, 0.08, 0.02), _adoucir(_remplir(lm[list(LEVRES_EXT), :2], taille), 0.06 * e, 0.02 * e))
	for s in SOURCILS:
		trous = np.maximum(trous, _adoucir(_remplir(_ruban(lm[list(s), :2], 0.05 * e), taille), 0.02 * e, 0.02 * e))
	return (masque_ovale(lm, taille, 0.08) * (1.0 - trous)).astype(np.float32)


def _ruban(points, demi_largeur):
	"""Polygone fermé autour d'une polyligne (ruban de demi-largeur donnée)."""
	p = np.asarray(points, np.float64)
	t = np.gradient(p, axis=0)
	n = np.stack([-t[:, 1], t[:, 0]], 1)
	n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
	return np.vstack([p + n * demi_largeur, (p - n * demi_largeur)[::-1]])


def masque_accessoires(confiance_classe5, rgb=None, seuil: float = 0.5, luminance_max: Optional[float] = None,
		dilatation_px: float = 4.0, sigma_px: float = 3.0) -> np.ndarray:
	"""Accessoires à protéger : confiance de la classe 5 (« autres / accessoires ») du segmenteur
	selfie_multiclass_256x256 ≥ seuil, puis dilatation et adoucissement (px de l'espace donné).
	luminance_max (0..255, Rec. 601) : critère optionnel « montures sombres » de la spec (< 100) ;
	par défaut AUCUN critère de luminance, car il laisserait passer le métal clair (boucle d'oreille de
	p05 : luminance médiane 113, 60 % de ses pixels ≥ 100). 1 = à exclure du Δ."""
	c = np.asarray(confiance_classe5, np.float32)
	m = c >= seuil
	if luminance_max is not None:
		x = np.asarray(rgb)
		x = x.astype(np.float32) if x.dtype == np.uint8 else x.astype(np.float32) * 255.0
		m &= (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]) < luminance_max
	return _adoucir(m.astype(np.float32), dilatation_px, sigma_px)


def segmenter_classe5(rgb_uint8, modele: str) -> np.ndarray:
	"""Confiance de la classe 5 du segmenteur MediaPipe selfie_multiclass_256x256 (même taille que
	l'image). Import tardif de mediapipe (présent dans le worker)."""
	import mediapipe as mp
	from mediapipe.tasks import python as mpt
	from mediapipe.tasks.python import vision
	opts = vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path=modele),
		running_mode=vision.RunningMode.IMAGE, output_category_mask=False, output_confidence_masks=True)
	with vision.ImageSegmenter.create_from_options(opts) as seg:
		r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb_uint8)))
		return np.array(r.confidence_masks[5].numpy_view(), np.float32).reshape(rgb_uint8.shape[:2])


def masques(reperes_crop, taille: int = TAILLE_FRAN, accessoires: Optional[np.ndarray] = None,
		yeux: bool = True, fondu_ovale: float = 0.08, flou_boite: float = 0.3) -> Dict[str, np.ndarray]:
	"""Tous les masques du Δ dans l'espace du recadrage. « final » = boîte × ovale × (1 − bouche)
	× (1 − yeux) × (1 − accessoires) : c'est lui qui multiplie Δ avant stockage."""
	out = {"boite": masque_boite(taille, flou_boite), "ovale": masque_ovale(reperes_crop, taille, fondu_ovale),
		"bouche": masque_bouche(reperes_crop, taille)}
	out["yeux"] = masque_yeux(reperes_crop, taille) if yeux else np.zeros((taille, taille), np.float32)
	out["accessoires"] = (np.zeros((taille, taille), np.float32) if accessoires is None
		else np.asarray(accessoires, np.float32))
	out["final"] = np.clip(out["boite"] * out["ovale"] * (1.0 - out["bouche"]) * (1.0 - out["yeux"])
		* (1.0 - out["accessoires"]), 0.0, 1.0).astype(np.float32)
	return out


# ---------------------------------------------------------------------------------------------
# Couleur (sRGB ↔ linéaire ↔ CIELab D65, en flottant)
# ---------------------------------------------------------------------------------------------
_M_XYZ = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
	[0.0193339, 0.1191920, 0.9503041]])
_BLANC = np.array([0.95047, 1.0, 1.08883])


def vers_lineaire(c):
	c = np.asarray(c, np.float64)
	return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def vers_srgb(l):
	l = np.clip(np.asarray(l, np.float64), 0.0, None)
	return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(l, 1 / 2.4) - 0.055)


def rgb_vers_lab(rgb01):
	xyz = vers_lineaire(rgb01) @ _M_XYZ.T / _BLANC
	f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
	return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_vers_rgb(lab):
	lab = np.asarray(lab, np.float64)
	fy = (lab[..., 0] + 16) / 116
	f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
	xyz = np.where(f > 6 / 29, f ** 3, 3 * (6 / 29) ** 2 * (f - 4 / 29)) * _BLANC
	return vers_srgb(xyz @ np.linalg.inv(_M_XYZ).T)


def flou_normalise(x, poids, sigma):
	"""Moyenne locale de x pondérée par poids (convolution normalisée), même forme que x (2D)."""
	num = cv2.GaussianBlur((x * poids).astype(np.float32), (0, 0), sigma)
	den = cv2.GaussianBlur(poids.astype(np.float32), (0, 0), sigma)
	return num / np.maximum(den, 1e-4)


def bilan_teint(avant01, apres01, masque_peau) -> Dict[str, float]:
	"""ΔL*, |ΔL*|, ΔC* moyens sur le masque peau (poids), et part des pixels éclaircis de plus de 1."""
	w = np.asarray(masque_peau, np.float64)
	s = max(w.sum(), 1e-9)
	l0, l1 = rgb_vers_lab(avant01), rgb_vers_lab(apres01)
	dL = l1[..., 0] - l0[..., 0]
	dC = np.hypot(l1[..., 1], l1[..., 2]) - np.hypot(l0[..., 1], l0[..., 2])
	return {"dL_moyen": float((dL * w).sum() / s), "abs_dL_moyen": float((np.abs(dL) * w).sum() / s),
		"dC_moyen": float((dC * w).sum() / s), "part_eclaircie_1": float(((dL > 1.0) * w).sum() / s)}


def corriger_teint(crop01, delta, masque_peau, sigma: float = 12.0, chroma_min: float = -1.0):
	"""Retire l'éclaircissement BASSE FRÉQUENCE de Δ (le teint), garde sa partie fine (les rides) :
	ΔL*′ = ΔL* − max(G_σ(ΔL*), 0), G_σ moyenne locale normalisée sur la peau (σ en px du recadrage) ;
	la chroma moyenne locale ne baisse pas de plus de |chroma_min| (a*, b* remis à l'échelle).
	Renvoie le Δ corrigé (float32, même forme). Hors peau, Δ est inchangé."""
	x0 = np.asarray(crop01, np.float64)
	x1 = np.clip(x0 + np.asarray(delta, np.float64), 0.0, 1.0)
	l0, l1 = rgb_vers_lab(x0), rgb_vers_lab(x1)
	w = np.clip(np.asarray(masque_peau, np.float64), 0.0, 1.0)
	dL = l1[..., 0] - l0[..., 0]
	bas = flou_normalise(dL.astype(np.float32), w.astype(np.float32), sigma).astype(np.float64)
	l2 = l1.copy()
	l2[..., 0] = l1[..., 0] - np.maximum(bas, 0.0) * w
	c0 = np.hypot(l0[..., 1], l0[..., 2])
	c1 = np.hypot(l1[..., 1], l1[..., 2])
	dc_bas = flou_normalise((c1 - c0).astype(np.float32), w.astype(np.float32), sigma).astype(np.float64)
	manque = np.minimum(dc_bas - chroma_min, 0.0) * w          # < 0 là où la chroma baisse trop
	gain = np.where(c1 > 1e-3, (c1 - manque) / np.maximum(c1, 1e-3), 1.0)
	l2[..., 1] *= gain
	l2[..., 2] *= gain
	x2 = lab_vers_rgb(l2)
	return (x2 - x0).astype(np.float32) * (w[..., None] > 0) + np.asarray(delta, np.float32) * (w[..., None] <= 0)


# ---------------------------------------------------------------------------------------------
# Stockage du Δ et transport par le maillage (référence CPU du rendu GPU)
# ---------------------------------------------------------------------------------------------
def stocker(delta_masque, taille: int = 512, dtype=np.float16) -> np.ndarray:
	"""Δ masqué (1024², 3) → texture (taille², 3) par moyenne de zone, en float16 par défaut."""
	d = np.asarray(delta_masque, np.float32)
	if d.shape[0] != taille:
		d = cv2.resize(d, (taille, taille), interpolation=cv2.INTER_AREA)
	return d.astype(dtype)


def rapport_lineaire(crop01, delta, eps: float = 2e-3, bornes=(0.25, 4.0)) -> np.ndarray:
	"""Variante RELATIVE : ρ = lin(crop + Δ) / lin(crop) − 1 (lumière linéaire), bornée.
	En direct : sortie = srgb(lin(courante) · (1 + ρ transporté))."""
	l0 = vers_lineaire(np.clip(crop01, 0, 1))
	l1 = vers_lineaire(np.clip(np.asarray(crop01, np.float64) + delta, 0, 1))
	r = (l1 + eps) / (l0 + eps)
	return (np.clip(r, *bornes) - 1.0).astype(np.float32)


def coords_texture(reperes_fige, M: np.ndarray, taille_recadrage: int = TAILLE_FRAN,
		origine_bas: bool = False) -> np.ndarray:
	"""Coordonnées de texture (u, v) ∈ [0, 1] des 478 repères de l'image FIGÉE dans la texture du Δ
	(qui couvre tout le recadrage, quelle que soit sa résolution de stockage).
	origine_bas=True : v = 1 − y/taille (convention des textures TouchDesigner)."""
	p = appliquer_affine(M, reperes_fige) / float(taille_recadrage)
	if origine_bas:
		p[:, 1] = 1.0 - p[:, 1]
	return p


def echantillonner(tex, x_px, y_px):
	"""Échantillonnage bilinéaire comme le GPU : x, y en px de la texture (centre du texel i en
	i + 0,5), bord tenu (clamp). tex (H, W, C)."""
	t = np.asarray(tex, np.float32)
	h, w = t.shape[:2]
	fx = np.clip(np.asarray(x_px, np.float64) - 0.5, 0, w - 1)
	fy = np.clip(np.asarray(y_px, np.float64) - 0.5, 0, h - 1)
	x0 = np.floor(fx).astype(np.int64)
	y0 = np.floor(fy).astype(np.int64)
	x1 = np.minimum(x0 + 1, w - 1)
	y1 = np.minimum(y0 + 1, h - 1)
	ax = (fx - x0)[..., None]
	ay = (fy - y0)[..., None]
	return ((t[y0, x0] * (1 - ax) + t[y0, x1] * ax) * (1 - ay) + (t[y1, x0] * (1 - ax) + t[y1, x1] * ax) * ay)


def rasteriser(positions_px, uv, triangles, cote: int):
	"""Rastérise les triangles (positions en px de la sortie, centres des pixels en i + 0,5) et
	interpole uv (N, 2) par barycentres. Renvoie (uv_par_pixel (cote, cote, 2), couvert (cote, cote))."""
	P = np.asarray(positions_px, np.float64)[:, :2]
	U = np.asarray(uv, np.float64)[:, :2]
	out = np.zeros((cote, cote, 2), np.float64)
	couvert = np.zeros((cote, cote), bool)
	for i0, i1, i2 in np.asarray(triangles, np.int64):
		p0, p1, p2 = P[i0], P[i1], P[i2]
		det = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1])
		if abs(det) < 1e-12:
			continue
		x0 = max(0, int(math.floor(min(p0[0], p1[0], p2[0]))))
		x1 = min(cote - 1, int(math.ceil(max(p0[0], p1[0], p2[0]))))
		y0 = max(0, int(math.floor(min(p0[1], p1[1], p2[1]))))
		y1 = min(cote - 1, int(math.ceil(max(p0[1], p1[1], p2[1]))))
		if x1 < x0 or y1 < y0:
			continue
		ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
		px, py = xs + 0.5, ys + 0.5
		b1 = ((px - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (py - p0[1])) / det
		b2 = ((p1[0] - p0[0]) * (py - p0[1]) - (px - p0[0]) * (p1[1] - p0[1])) / det
		b0 = 1.0 - b1 - b2
		d = (b0 >= -1e-9) & (b1 >= -1e-9) & (b2 >= -1e-9)
		if not d.any():
			continue
		yy, xx = ys[d], xs[d]
		out[yy, xx] = b0[d, None] * U[i0] + b1[d, None] * U[i1] + b2[d, None] * U[i2]
		couvert[yy, xx] = True
	return out, couvert


def transporter(image01, reperes_courants, texture, uv_fige, triangles, mode: str = "additif", raster=None):
	"""Rendu de référence du direct : Δ (ou ρ) stocké en texture, transporté par le maillage.
	image01 : image courante float 0..1 (cote, cote, 3) ; reperes_courants : 478 × ≥2 px ;
	texture : (S, S, 3) Δ (additif) ou ρ (relatif) ; uv_fige : coords_texture() de l'image figée.
	raster  : (uv normalisés par pixel, couvert) déjà calculés par rasteriser(reperes, uv_fige, …)
	          pour réutiliser la rastérisation entre plusieurs textures.
	Renvoie (sortie float 0..1, champ transporté, couvert)."""
	cote = image01.shape[0]
	S = texture.shape[0]
	if raster is None:
		raster = rasteriser(reperes_courants, uv_fige, triangles, cote)
	uvn, couvert = raster
	champ = echantillonner(texture, uvn[..., 0] * S, uvn[..., 1] * S) * couvert[..., None]
	if mode == "additif":
		sortie = np.clip(image01 + champ, 0.0, 1.0)
	elif mode == "relatif":
		sortie = np.clip(vers_srgb(vers_lineaire(image01) * (1.0 + champ)), 0.0, 1.0)
	else:
		raise ValueError(mode)
	return sortie, champ, couvert


# ---------------------------------------------------------------------------------------------
# Image figée : calcul complet (worker) et réglages du direct
# ---------------------------------------------------------------------------------------------
@dataclass
class ResultatFige:
	"""Tout ce que TouchDesigner doit recevoir pour l'image figée (aucune image du visage) :
	textures Δ_k (float16), coordonnées de texture des 478 repères figés, pose et contrôles."""
	M: np.ndarray                         # affine 2 × 3, px image figée → px recadrage 1024
	uv: np.ndarray                        # (478, 2) coords de texture, origine en HAUT à gauche
	textures: Dict[int, np.ndarray]       # k → (S, S, 3) float16 : Δ_k masqué (et corrigé), unité 0..1
	bilans: Dict[int, dict]               # k → teint sur la peau (ΔL*, |ΔL*|, ΔC*) après correction
	ms: Dict[str, float]                  # durées par étape
	ages: Dict[int, float]                # k → âge cible
	part_hors_image: float                # part du recadrage hors de l'image figée
	deltas_image: Dict[int, np.ndarray] = field(default_factory=dict)   # k → Δ_k dans l'image (contrôle)


def calculer_image_figee(session, image, reperes, age_declare: float, ks: Iterable[int] = (1, 2),
		classe5: Optional[np.ndarray] = None, segmenteur: Optional[str] = None, taille_stockage: int = 512,
		corriger: bool = True, progression: Optional[Callable[[float, str], None]] = None,
		annule: Optional[Callable[[], bool]] = None, deltas_image: bool = False,
		sessions_paralleles: Optional[Sequence[object]] = None,
		initialiser_fil: Optional[Callable[[], object]] = None) -> ResultatFige:
	"""Calcul du worker au moment de l'image figée (image RGB uint8 768², repères 478 × ≥2 px de CETTE
	image, issus du même suivi que le direct). classe5 : confiance de la classe 5 déjà calculée DANS LE
	RECADRAGE ; sinon, si `segmenteur` (chemin du .tflite) est donné, elle est calculée ici (≈ 0,12 s).
	deltas_image : rend aussi Δ_k (masqué, corrigé, pleine résolution du recadrage) ramené dans l'image
	figée par vers_image() — contrôle de parité seulement (source TEST), jamais dans le flux normal.
	Lève AgeRefuse (a < 21) ou Annule."""
	ms = {}
	t = time.perf_counter()
	cibles = cibles_ages(age_declare, ks)               # refus avant tout calcul
	crop, M = aligner(image, reperes)
	lmc = appliquer_affine(M, reperes)
	ms["recadrage"] = (time.perf_counter() - t) * 1000.0
	t = time.perf_counter()
	if classe5 is None and segmenteur:
		classe5 = segmenter_classe5(crop if crop.dtype == np.uint8 else np.rint(crop * 255).astype(np.uint8), segmenteur)
	acc = None if classe5 is None else masque_accessoires(classe5)    # l'ovale borne déjà le Δ
	ms["segmentation"] = (time.perf_counter() - t) * 1000.0
	t = time.perf_counter()
	if sessions_paralleles and len(sessions_paralleles) >= 1 + len(cibles):
		D = calculer_deltas_parallele(sessions_paralleles, crop, age_declare, ks, progression, annule, initialiser_fil)
	else:
		D = calculer_deltas(session, crop, age_declare, ks, {}, progression, annule)
	ms["fran"] = (time.perf_counter() - t) * 1000.0
	t = time.perf_counter()
	mq = masques(lmc, accessoires=acc)
	peau = masque_peau(lmc)
	x0 = crop.astype(np.float32) / 255.0 if crop.dtype == np.uint8 else crop.astype(np.float32)
	textures, bilans, dimg = {}, {}, {}
	for k, d in D.items():
		if annule is not None and annule():
			raise Annule("masques")
		dm = d * mq["final"][..., None]
		if corriger:
			dm = corriger_teint(x0, dm, peau)
		bilans[k] = bilan_teint(x0, np.clip(x0 + dm, 0, 1), peau)
		textures[k] = stocker(dm, taille_stockage)
		if deltas_image:
			dimg[k] = vers_image(dm, M, image.shape[0])
	ms["masques_correction_stockage"] = (time.perf_counter() - t) * 1000.0
	return ResultatFige(M, coords_texture(reperes, M), textures, bilans, ms, cibles, part_hors_image(M, image.shape[0]),
		dimg)


def pose_depuis_matrice(matrice) -> Tuple[float, float, float]:
	"""(lacet, tangage, roulis) en degrés depuis la matrice 4 × 4 de MediaPipe (16 valeurs, ligne par
	ligne, comme le message MPR1 du worker). Décomposition R = Ry(lacet)·Rx(tangage)·Rz(roulis).
	Mesuré : p03 (2,4 ; 5,5 ; 1,6), p05 (−17,3 ; 8,9 ; 26,7)."""
	R = np.asarray(matrice, np.float64).reshape(4, 4)[:3, :3]
	R = R / max(np.linalg.norm(R[:, 0]), 1e-9)
	lacet = math.degrees(math.atan2(R[0, 2], R[2, 2]))
	tangage = math.degrees(math.asin(-max(-1.0, min(1.0, R[1, 2]))))
	roulis = math.degrees(math.atan2(R[1, 0], R[1, 1]))
	return lacet, tangage, roulis


LACET_MAX_FIGE = 20.0      # garde de l'image figée (degrés) ; le roulis est corrigé par l'alignement
TANGAGE_MAX_FIGE = 15.0


def garde_pose_figee(lacet: float, tangage: float, lacet_max: float = LACET_MAX_FIGE,
		tangage_max: float = TANGAGE_MAX_FIGE) -> bool:
	"""Vrai si l'image peut être figée pour FRAN (visage assez de face). Sinon : « Regardez l'objectif »."""
	return abs(lacet) <= lacet_max and abs(tangage) <= tangage_max


def _descente(x, debut, fin):
	"""1 jusqu'à `debut`, 0 à partir de `fin`, raccord lissé (smoothstep)."""
	if fin <= debut:
		return 1.0 if x <= debut else 0.0
	u = min(max((x - debut) / (fin - debut), 0.0), 1.0)
	return 1.0 - u * u * (3.0 - 2.0 * u)


def gain_direct(d_lacet: float, d_tangage: float, vitesse_px: float,
		pose=(12.0, 25.0), vitesse=(1.0, 2.5), plancher_vitesse: float = 0.4) -> float:
	"""Gain du Δ transporté pour la trame courante (à lisser dans le temps, τ ≈ 0,2 s) :
	- écart de pose à l'image figée (degrés) : 1 jusqu'à 12°, 0 à 25° (le maillage 2D ne gère pas les
	  occultations ; seuils NON mesurés, la source TEST n'a que des similitudes) ;
	- vitesse des repères (px par trame à 60 Hz dans l'image 768, moyenne des 5 points d'alignement) :
	  mesuré, l'écart des repères MediaPipe VIDEO passe de ≈ 2 px (< 1 px/trame) à 4,6–6,5 px (≥ 1 px/trame)
	  et la corrélation des rides transportées de 0,8 à 0,2–0,5 ; gain 1 → plancher entre 1 et 2,5 px/trame."""
	g_pose = _descente(max(abs(d_lacet), abs(d_tangage)), *pose)
	g_vit = plancher_vitesse + (1.0 - plancher_vitesse) * _descente(vitesse_px, *vitesse)
	return g_pose * g_vit


def poids_images_cles(s: float) -> Tuple[float, float]:
	"""Poids (w1, w2) de Δ_1 et Δ_2 pour la force s du mode 2 : s ∈ [0, 1] → s·Δ_1 ; s ∈ [1, 2] →
	interpolation Δ_1 → Δ_2 ; s ≥ 2 (A‴ en option) → Δ_2 seul (jamais plus de −10 ans).
	Δ_2 n'est PAS 2·Δ_1 (mesuré : écart relatif 29–34 %, rapport des normes 1,82–1,91)."""
	s = max(0.0, float(s))
	if s <= 1.0:
		return s, 0.0
	if s <= 2.0:
		return 2.0 - s, s - 1.0
	return 0.0, 1.0


# ---------------------------------------------------------------------------------------------
# Cache CoreML, contrôle de démarrage et repli CPU à l'exécution
# ---------------------------------------------------------------------------------------------
def dossier_cache_coreml(racine: Optional[str] = None, sha256: str = SHA256_FRAN) -> str:
	"""Dossier de cache CoreML recommandé, HORS Git et hors du projet : par défaut
	~/Library/Caches/MakePuzzle/coreml/fran-<sha[:16]>-ort<version>. onnxruntime indexe son cache par le
	CHEMIN du modèle (fichier model.txt) : un autre fichier au même chemin réutiliserait un modèle compilé
	périmé ; d'où l'empreinte et la version d'onnxruntime dans le nom du dossier."""
	import onnxruntime as ort
	racine = racine or os.path.join(os.path.expanduser("~"), "Library", "Caches", "MakePuzzle", "coreml")
	return os.path.join(racine, "fran-%s-ort%s" % (sha256[:16], ort.__version__))


def _entree_synthetique() -> np.ndarray:
	yy, xx = np.mgrid[0:TAILLE_FRAN, 0:TAILLE_FRAN] / float(TAILLE_FRAN)
	return np.stack([0.5 + 0.3 * np.sin(6.3 * xx + 1.1 * yy), 0.45 + 0.25 * np.cos(4.1 * yy),
		0.4 + 0.2 * np.sin(3.3 * (xx + yy))], -1).astype(np.float32)


# Référence CPU (onnxruntime 1.32.0, M3 Pro) de FRAN(45 → 40) sur l'entrée synthétique : moyennes de
# (sortie − entrée) × 255 sur 4 × 4 blocs de 256², par canal RGB, et écarts types par canal.
# CoreML/CPUAndGPU et CoreML/CPUOnly : écart ≤ 1e-6 niveau (mesuré).
_REF_BLOCS = np.array([
	[[-0.0053, 0.0177, 0.0128], [-0.0211, 0.0210, 0.1152], [0.4625, -0.3302, -0.4830], [0.0840, -0.0499, -0.0960]],
	[[-0.0735, -0.6781, -0.2213], [-0.1065, -0.6741, 0.0745], [0.5857, -0.5653, -0.3109], [0.0246, -0.3530, -0.2677]],
	[[-0.1451, -1.0928, -0.8380], [-0.0137, -1.0412, -0.0866], [-0.1700, -0.4301, -0.3755], [-0.0204, -0.1735, -0.2170]],
	[[0.1119, -0.3372, -0.2511], [0.0705, -0.3369, -0.2494], [-0.2818, -0.2968, -0.3430], [0.0439, -0.1535, 0.0151]]])
_REF_ECARTS_TYPES = np.array([0.3070, 0.4607, 0.3413])


def controle_synthetique(session, tolerance: float = 0.02) -> bool:
	"""Contrôle de démarrage sans visage (≈ 1,1 s sous CoreML) : FRAN(45 → 40) sur une entrée synthétique
	fixe comparé à la référence CPU embarquée (tolérance en niveaux sur 255). À passer comme `controle`
	à creer_session() : un fournisseur qui dérive (calcul en demi-précision, partition cassée) est écarté."""
	x = _entree_synthetique()
	d = (executer_fran(session, x, 45.0, 40.0) - x) * 255.0
	blocs = d.reshape(4, 256, 4, 256, 3).mean((1, 3))
	return bool(np.abs(blocs - _REF_BLOCS).max() <= tolerance and np.abs(d.std((0, 1)) - _REF_ECARTS_TYPES).max() <= tolerance)


class MoteurFran:
	"""Session FRAN avec repli automatique sur le CPU si un appel CoreML échoue (spec §6.2).
	Même interface run() qu'une session onnxruntime : utilisable par calculer_deltas()."""

	def __init__(self, chemin: str, fournisseur: str = "auto", cache_coreml: Optional[str] = None,
			threads: int = 4, controle: Optional[Callable[[object], bool]] = controle_synthetique):
		self.chemin, self.threads = chemin, threads
		self.session, self.info = creer_session(chemin, fournisseur, cache_coreml, threads, controle=controle)

	def run(self, noms, entrees):
		try:
			return self.session.run(noms, entrees)
		except Exception as e:
			if self.info.fournisseur.startswith("CPU"):
				raise
			essais = self.info.essais + [(self.info.fournisseur, "exécution : %s" % type(e).__name__)]
			self.session, info = creer_session(self.chemin, "cpu", threads=self.threads, verifier=False)
			self.info = InfoSession("CPU (repli)", info.fournisseurs_onnx, info.ms_creation, essais)
			return self.session.run(noms, entrees)

	def fermer(self):
		"""Libère la session (la mémoire ne revient au système qu'à la fin du processus)."""
		self.session = None
		import gc
		gc.collect()
