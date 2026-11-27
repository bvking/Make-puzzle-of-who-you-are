"""commun.py — outils partagés des études « visage opposé » (Mode 1 : B = opposé de A).

Portraits autorisés : UNIQUEMENT p03 open-laugh, p04 brow-frown, p05 closed-eyes (anonymes, CC).
p01 et p02 (portraits officiels de personnalités politiques) sont exclus de tout essai génératif.
Tout reste local. La bibliothèque ../lib/faceswap.py est importée en lecture seule.

Emplacements (voir ../lib/chemins.py) :
  * portraits préparés 768² et repères : <ETUDES_ENTREES>/prepared-<clé>.png, landmarks.json (banc de rendu) ;
  * modèles : <FACESWAP_MODELS>/edit/face_landmarker.task (SHA-256 vérifié), …/derives/canonical_face_model.json
    (extrait du .task par extraire_visage_canonique.py) ;
  * sorties : <ETUDES_SORTIES>/oppose (images LOCALES, à ne jamais publier).
Volontairement absent : toute estimation d'« origine » ou d'âge automatique (voir edition.py).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import cv2
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "lib"))
import chemins  # noqa: E402
import faceswap as fs  # noqa: E402

KEYS = list(chemins.PORTRAITS_AUTORISES)                   # p03, p04, p05 — JAMAIS p01/p02
CODE = dict(chemins.PORTRAITS_AUTORISES)
LABEL = {"open-laugh": "p03 rire", "brow-frown": "p04 sourcils froncés", "closed-eyes": "p05 yeux fermés"}
OUT = os.path.join(chemins.SORTIES, "oppose")
PREP = os.path.join(chemins.ENTREES, "prepared-{}.png")
LMJSON = os.path.join(chemins.ENTREES, "landmarks.json")
MODELES = fs.MODELS_DIR
CANON = os.path.join(MODELES, "derives", "canonical_face_model.json")
LANDMARKER = os.path.join(MODELES, "edit", "face_landmarker.task")
LANDMARKER_SHA = "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"  # float16/1, modèle de l'appli
SIZE = 768


def assert_key(k):
    return chemins.verifier_portrait(k)


def load_A(k):
    return fs.load_image(chemins.portrait_prepare(k))


def _lm_json():
    if not os.path.exists(LMJSON):
        raise FileNotFoundError(f"{LMJSON} absent : lancer banc-rendu/render.mjs --inputs-only (ou régler ETUDES_ENTREES)")
    with open(LMJSON, encoding="utf-8") as fh:
        return json.load(fh)


def landmarks(k):
    """478 points MediaPipe (x, y, z) en pixels du carré préparé 768² (repères de l'application)."""
    assert_key(k)
    d = _lm_json()["portraits"][k]
    return np.array(d["landmarks"], np.float64) * SIZE


def blendshapes_ref(k):
    assert_key(k)
    d = _lm_json()["portraits"][k]
    return {b["name"]: float(b["score"]) for b in d["blendshapes"]}


# ------------------------------------------------------------------ identité
def kps5(img):
    return fs.largest_face(img)[1]


def emb_w600k(img, kps=None):
    kps = kps5(img) if kps is None else kps
    return fs.embed(img, kps, "arcface_w600k_r50")


def emb_glint(img, kps=None):
    kps = kps5(img) if kps is None else kps
    return fs.embed(img, kps, "glintr100")


def unit(v):
    v = np.asarray(v, np.float64).reshape(-1)
    return v / max(np.linalg.norm(v), 1e-12)


# ------------------------------------------------------------------ couleur
def srgb_to_lab(bgr):
    """BGR uint8 (N×3 ou H×W×3) → CIE L*a*b* (D65) en float64."""
    rgb = np.asarray(bgr, np.float64)[..., ::-1] / 255.0
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = lin @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    L = 116 * f[..., 1] - 16
    a = 500 * (f[..., 0] - f[..., 1])
    b = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], -1)


def delta_e00(lab1, lab2):
    """CIEDE2000 entre deux couleurs Lab (vecteurs 3)."""
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0:
        dh = 0
    elif dh > 180:
        dh -= 360
    elif dh < -180:
        dh += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbp = (h1p + h2p) / 2
    else:
        hbp = (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6)) - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dth = 30 * math.exp(-((hbp - 275) / 25) ** 2)
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dth)) * Rc
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


# Joues : disques autour des points MediaPipe 205 (joue droite du sujet) et 425 (joue gauche).
# Attention : la critique a montré que ces disques exagèrent les écarts de teint de 2 à 6 fois (ombrage, sourire)
# et peuvent en donner le mauvais signe ; préférer teint.py (tout le bas du visage, médiane robuste).
CHEEKS = (205, 425)


def cheek_lab(img, lm, radius_frac=0.035):
    """Couleur moyenne (Lab, médiane robuste) de la peau des deux joues ; lm = 478×(2|3) px."""
    H, W = img.shape[:2]
    r = max(4, int(radius_frac * W))
    yy, xx = np.mgrid[:H, :W]
    labs = []
    for i in CHEEKS:
        cx, cy = lm[i, 0], lm[i, 1]
        m = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
        px = img[m]
        lab = srgb_to_lab(px)
        labs.append(np.median(lab, 0))
    return np.mean(labs, 0), labs


# ------------------------------------------------------------------ MediaPipe (mesure de l'expression)
_LMK = None


def _landmarker():
    global _LMK
    if _LMK is None:
        if not os.path.exists(LANDMARKER):
            raise FileNotFoundError(f"{LANDMARKER} absent (voir MODELES.md)")
        h = hashlib.sha256(open(LANDMARKER, "rb").read()).hexdigest()
        if h != LANDMARKER_SHA:
            raise RuntimeError("face_landmarker.task : SHA-256 inattendu")
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        opts = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=LANDMARKER),
                                            output_face_blendshapes=True, num_faces=1,
                                            running_mode=vision.RunningMode.IMAGE)
        _LMK = (mp, vision.FaceLandmarker.create_from_options(opts))
    return _LMK


def mp_measure(img, pad_frac=0.25):
    """Points (478×3, px de img) + blendshapes MediaPipe d'une image BGR (marge blanche ajoutée)."""
    mp, det = _landmarker()
    H, W = img.shape[:2]
    p = int(pad_frac * max(H, W))
    big = cv2.copyMakeBorder(img, p, p, p, p, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    rgb = np.ascontiguousarray(big[:, :, ::-1])
    res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not res.face_landmarks:
        return None, None
    BH, BW = big.shape[:2]
    pts = np.array([[q.x * BW - p, q.y * BH - p, q.z * BW] for q in res.face_landmarks[0]])
    bs = {c.category_name: float(c.score) for c in res.face_blendshapes[0]}
    return pts, bs


EXPR_KEYS = {
    "bouche ouverte (jawOpen)": ["jawOpen"],
    "sourire (mouthSmile)": ["mouthSmileLeft", "mouthSmileRight"],
    "coins tombants (mouthFrown)": ["mouthFrownLeft", "mouthFrownRight"],
    "yeux fermés (eyeBlink)": ["eyeBlinkLeft", "eyeBlinkRight"],
    "yeux écarquillés (eyeWide)": ["eyeWideLeft", "eyeWideRight"],
    "sourcils froncés (browDown)": ["browDownLeft", "browDownRight"],
    "sourcils relevés (browInnerUp)": ["browInnerUp"],
    "nez plissé (noseSneer)": ["noseSneerLeft", "noseSneerRight"],
}


def expr_summary(bs):
    if bs is None:
        return None
    return {k: round(float(np.mean([bs.get(n, 0.0) for n in v])), 3) for k, v in EXPR_KEYS.items()}


# ------------------------------------------------------------------ planches (locales)
def font(sz=20):
    from PIL import ImageFont
    for f in (os.environ.get("BANC_RENDU_POLICE") or "", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if f and os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def sheet(tiles, labels, path, cols=None, tile=320, title=None, sub=None):
    """Planche : tuiles BGR redimensionnées + légendes (français). Fichier local, à ne pas publier."""
    from PIL import Image, ImageDraw
    n = len(tiles)
    cols = cols or n
    rows = (n + cols - 1) // cols
    lh = 54
    th = 40 if title else 0
    W, H = cols * tile, rows * (tile + lh) + th
    S = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(S)
    f, fs_ = font(17), font(22)
    if title:
        d.text((8, 8), title, fill=(0, 0, 0), font=fs_)
    for i, (t, lab) in enumerate(zip(tiles, labels)):
        r, c = divmod(i, cols)
        im = Image.fromarray(cv2.cvtColor(t, cv2.COLOR_BGR2RGB)).resize((tile, tile), Image.LANCZOS)
        x, y = c * tile, th + r * (tile + lh)
        S.paste(im, (x, y))
        for j, line in enumerate(str(lab).split("\n")[:3]):
            d.text((x + 4, y + tile + 2 + j * 17), line, fill=(0, 0, 0), font=f)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    S.save(path, quality=90)
    return path


def crop_zoom(img, lm, pad=0.12):
    """Recadrage serré sur le visage (boîte des points MediaPipe + marge)."""
    x1, y1 = lm[:, 0].min(), lm[:, 1].min()
    x2, y2 = lm[:, 0].max(), lm[:, 1].max()
    s = max(x2 - x1, y2 - y1) * (1 + 2 * pad)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    a, b = int(max(0, cx - s / 2)), int(max(0, cy - s / 2))
    c_, d = int(min(img.shape[1], cx + s / 2)), int(min(img.shape[0], cy + s / 2))
    return img[b:d, a:c_]


def mae(x, y):
    return round(float(np.abs(x.astype(np.float32) - y.astype(np.float32)).mean()), 3)


def jdump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False, default=lambda o: float(o) if isinstance(o, np.floating) else str(o))
