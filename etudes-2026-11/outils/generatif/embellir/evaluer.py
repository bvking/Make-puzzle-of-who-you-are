"""evaluer.py — mesures et planches pour l'étude « embellir » (Mode 2, A → A′ → A″).

Mesures par image : identité (cosinus glintr100 vers A et vers le pas précédent), âge apparent (FairFace et
genderage, ÉVALUATION HORS LIGNE seulement, estimateurs instables), probabilité « femme » FairFace (dérive de
genre), expression (blendshapes MediaPipe), texture et couleur des joues (énergie haute fréquence, ΔE76 sur deux
disques — la vérification a montré que ces disques exagèrent les écarts : mesurer aussi tout le masque peau),
écart hors du visage (fond, cheveux). La dérive d'« origine » FairFace mesurée pendant l'étude n'est
volontairement plus calculée (pas d'inférence de l'origine, AI Act art. 5(1)(g)).
"""
from __future__ import annotations

import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import embellir as em
import faceswap as fs

BS_KEYS = ["mouthSmileLeft", "mouthSmileRight", "cheekSquintLeft", "cheekSquintRight", "browDownLeft",
           "browDownRight", "browInnerUp", "mouthFrownLeft", "mouthFrownRight", "noseSneerLeft", "noseSneerRight",
           "eyeSquintLeft", "eyeSquintRight", "eyeBlinkLeft", "eyeBlinkRight", "jawOpen"]


def lab_star(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float64)
    lab[:, :, 0] *= 100.0 / 255.0
    lab[:, :, 1:] -= 128.0
    return lab


def cheek_stats(img, lm):
    k = em.face_width(lm) / 400.0
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32)
    fine = L - cv2.GaussianBlur(L, (0, 0), 1.1 * k)
    mid = cv2.GaussianBlur(L, (0, 0), 1.1 * k) - cv2.GaussianBlur(L, (0, 0), 5.5 * k)
    lab = lab_star(img)
    pats = em.cheek_patches(img, lm)
    m = np.zeros(img.shape[:2], bool)
    for p in pats:
        m |= p
    return {"hf_fin": float((fine[m] ** 2).mean()), "hf_moyen": float((mid[m] ** 2).mean()),
            "lab": lab[m].mean(0).tolist()}


def measure(img, ref=None):
    """Mesures d'une image ; ``ref`` = mesures de A (pour les écarts)."""
    a = em.analyse(img, need=("mp", "ff", "ga", "id"))
    bs = a["bs"]
    r = {"age_fairface": a["ff"]["age"], "age_genderage": a["ga"]["age"], "p_femme_fairface": a["ff"]["p_femme"],
         "p_homme_genderage": a["ga"]["p_homme"],
         "bs": {k: bs.get(k, float("nan")) for k in BS_KEYS}}
    r["sourire"] = 0.5 * (bs.get("mouthSmileLeft", 0) + bs.get("mouthSmileRight", 0))
    r["joues"] = 0.5 * (bs.get("cheekSquintLeft", 0) + bs.get("cheekSquintRight", 0))
    r["froncement"] = 0.5 * (bs.get("browDownLeft", 0) + bs.get("browDownRight", 0))
    r["degout"] = 0.5 * (bs.get("noseSneerLeft", 0) + bs.get("noseSneerRight", 0)) + \
        0.5 * (bs.get("mouthFrownLeft", 0) + bs.get("mouthFrownRight", 0))
    # NB (vérification adverse) : lm_use n'est PAS utilisé ; les disques suivent les points de chaque image, comme
    # pendant l'étude. Conservé tel quel pour reproduire les mesures publiées.
    lm_use = ref["_lm"] if ref is not None else a["lm"]  # noqa: F841
    c = cheek_stats(img, a["lm"])
    r.update({"hf_fin": c["hf_fin"], "hf_moyen": c["hf_moyen"], "lab_joues": c["lab"]})
    r["_emb"], r["_lm"], r["_kps"] = a["emb"], a["lm"], a["kps"]
    if ref is not None:
        r["cos_A"] = float(np.dot(a["emb"], ref["_emb"]))
        d = np.array(c["lab"]) - np.array(ref["lab_joues"])
        r["dE76_joues"] = float(np.linalg.norm(d))
        r["dL_joues"] = float(d[0])
        r["ratio_hf_fin"] = c["hf_fin"] / max(ref["hf_fin"], 1e-9)
        r["ratio_hf_moyen"] = c["hf_moyen"] / max(ref["hf_moyen"], 1e-9)
        r["d_age_fairface"] = r["age_fairface"] - ref["age_fairface"]
        r["d_age_genderage"] = r["age_genderage"] - ref["age_genderage"]
        r["d_p_femme"] = r["p_femme_fairface"] - ref["p_femme_fairface"]
        r["d_sourire"] = r["sourire"] - ref["sourire"]
        # dérive du fond / des cheveux : écart moyen hors de l'ovale du visage dilaté
        oval = em.poly_mask(img.shape, [ref["_lm"][em.OVAL]])
        oval = cv2.dilate(oval, None, iterations=int(0.06 * em.face_width(ref["_lm"])))
        outside = oval < 0.5
        r["ecart_hors_visage"] = float(np.abs(img.astype(np.float32) - ref["_img"].astype(np.float32))[outside].mean())
    r["_img"] = img
    return r


def public(r):
    """Copie sérialisable (sans les champs internes)."""
    out = {}
    for k, v in r.items():
        if k.startswith("_"):
            continue
        if isinstance(v, float):
            out[k] = round(v, 4)
        elif isinstance(v, list):
            out[k] = [round(x, 4) if isinstance(x, float) else x for x in v]
        elif isinstance(v, dict):
            out[k] = {kk: round(vv, 4) for kk, vv in v.items()}
        else:
            out[k] = v
    return out


# ----------------------------------------------------------------------------------------------
# Planches
# ----------------------------------------------------------------------------------------------
def _font(size):
    for p in [os.environ.get("BANC_RENDU_POLICE") or "", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def labeled(img, text, h=34, size=20):
    pil = Image.fromarray(img[:, :, ::-1])
    W = pil.width
    canvas = Image.new("RGB", (W, pil.height + h), (255, 255, 255))
    canvas.paste(pil, (0, h))
    d = ImageDraw.Draw(canvas)
    d.text((6, 6), text, fill=(0, 0, 0), font=_font(size))
    return np.array(canvas)[:, :, ::-1]


def hstack(imgs, gap=6):
    H = max(i.shape[0] for i in imgs)
    row = []
    for i, im in enumerate(imgs):
        if im.shape[0] < H:
            im = cv2.copyMakeBorder(im, 0, H - im.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        row.append(im)
        if i < len(imgs) - 1:
            row.append(np.full((H, gap, 3), 255, np.uint8))
    return np.hstack(row)


def vstack(imgs, gap=6):
    W = max(i.shape[1] for i in imgs)
    col = []
    for i, im in enumerate(imgs):
        if im.shape[1] < W:
            im = cv2.copyMakeBorder(im, 0, 0, 0, W - im.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255))
        col.append(im)
        if i < len(imgs) - 1:
            col.append(np.full((gap, W, 3), 255, np.uint8))
    return np.vstack(col)


def crop_box(img, lm, part):
    W = em.face_width(lm)
    if part == "visage":
        idx = em.OVAL
        pad = 0.08
    elif part == "yeux":
        idx = em.EYE_R + em.EYE_L + em.BROW_R + em.BROW_L
        pad = 0.06
    elif part == "bouche":
        idx = em.LIPS + [205, 425]
        pad = 0.06
    else:
        raise ValueError(part)
    pts = lm[idx, :2]
    x1, y1 = pts.min(0) - pad * W
    x2, y2 = pts.max(0) + pad * W
    H, Wd = img.shape[:2]
    x1, y1 = int(max(0, x1)), int(max(0, y1))
    x2, y2 = int(min(Wd, x2)), int(min(H, y2))
    return x1, y1, x2, y2


def zoom(img, box, width):
    x1, y1, x2, y2 = box
    c = img[y1:y2, x1:x2]
    h = int(round(c.shape[0] * width / c.shape[1]))
    return cv2.resize(c, (width, h), interpolation=cv2.INTER_CUBIC if width > c.shape[1] else cv2.INTER_AREA)


def frame_step(a, b, mask=None):
    d = np.abs(a.astype(np.float32) - b.astype(np.float32)).mean(2)
    return float(d[mask].mean()) if mask is not None else float(d.mean())
