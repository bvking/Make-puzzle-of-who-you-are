"""teint.py — mesure robuste du teint (reprise de la vérification adverse « critique-oppose »).

Pourquoi : pendant l'étude, les mesures de teint des premiers rôles dépendaient de la zone mesurée (pour le même
portrait p03, l'ITA valait 1,1°, 3,0°, 17,8° ou 26,3° selon la zone) et les deux disques des joues exagéraient les
écarts de 2 à 6 fois, parfois avec le mauvais signe. Le bruit de mesure atteint 1,46 ΔE00 pour un simple miroir.

Méthode : tout le BAS du visage (sous la ligne des yeux, dans l'ovale MediaPipe), sans yeux, sourcils, lèvres ;
pixels trop sombres (narines, monture) ou trop clairs (reflets) exclus par un filtre robuste (MAD) ; médiane Lab,
ΔE00 (CIEDE2000), ITA°, teinte h_ab et chroma C*. Les disques des joues restent donnés pour comparaison.
Seuil conseillé par la critique : un ΔE00 calibré AU-DESSUS du bruit (miroir, swap A→A, LivePortrait à intensité 0 :
0,4 à 1,5), pas d'ITA pour les peaux à b* faible, et toujours un contrôle visuel. Ce n'est pas un classifieur :
aucune catégorie de peau ni d'origine n'est déduite.
"""
import math

import cv2
import numpy as np

from commun import srgb_to_lab, delta_e00

FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148,
             176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
EYE_R = [33, 7, 163, 144, 145, 153, 154, 155, 133, 246, 161, 160, 159, 158, 157, 173]
EYE_L = [263, 249, 390, 373, 374, 380, 381, 382, 362, 466, 388, 387, 386, 385, 384, 398]
BROW_R = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]
BROW_L = [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]
LIPS_OUT = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]


def lower_face_mask(img, lm):
    H, W = img.shape[:2]
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(lm[FACE_OVAL, :2]).astype(np.int32)], 255)
    for poly, dil in ((EYE_R, 15), (EYE_L, 15), (BROW_R, 9), (BROW_L, 9), (LIPS_OUT, 9)):
        h = np.zeros((H, W), np.uint8)
        cv2.fillPoly(h, [cv2.convexHull(np.round(lm[poly, :2]).astype(np.int32))], 255)
        h = cv2.dilate(h, np.ones((dil, dil), np.uint8))
        m[h > 0] = 0
    # bas du visage : sous la ligne des yeux (direction yeux -> menton), pour éviter cheveux/frange/monture
    eye_mid = (lm[EYE_R, :2].mean(0) + lm[EYE_L, :2].mean(0)) / 2
    chin = lm[152, :2]
    down = chin - eye_mid
    Ld = np.linalg.norm(down)
    down = down / Ld
    yy, xx = np.mgrid[:H, :W]
    proj = (xx - eye_mid[0]) * down[0] + (yy - eye_mid[1]) * down[1]
    m[proj < 0.18 * Ld] = 0
    m = cv2.erode(m, np.ones((7, 7), np.uint8))
    return m > 0


def robust_pixels(lab, mask):
    v = lab[mask]
    L = v[:, 0]
    med = np.median(L)
    mad = np.median(np.abs(L - med)) * 1.4826 + 1e-6
    keep = (np.abs(L - med) <= 2.5 * mad) & (L > 20) & (L < 97)
    return v[keep]


def describe(lab_vec):
    L, a, b = [float(x) for x in lab_vec]
    return {"L": round(L, 2), "a": round(a, 2), "b": round(b, 2),
            "ITA_deg": round(math.degrees(math.atan2(L - 50.0, b)), 1),
            "h_ab_deg": round(math.degrees(math.atan2(b, a)), 1), "C": round(math.hypot(a, b), 2)}


def skin_stats(img, lm):
    """Statistiques de teint d'une image BGR, lm = 478 points MediaPipe (px) de CETTE image."""
    lab = srgb_to_lab(img)
    msk = lower_face_mask(img, lm)
    px = robust_pixels(lab, msk)
    med = np.median(px, 0)
    # disques des joues (méthode des premiers rôles) pour comparaison
    H, W = img.shape[:2]
    r = max(4, int(0.035 * W))
    yy, xx = np.mgrid[:H, :W]
    cheeks = []
    for i in (205, 425):
        d = (xx - lm[i, 0]) ** 2 + (yy - lm[i, 1]) ** 2 <= r * r
        cheeks.append(np.median(lab[d], 0))
    ch = np.mean(cheeks, 0)
    return {"bas_visage": describe(med), "n_pixels": int(len(px)), "joues_disques": describe(ch),
            "_lab_bas": med, "_lab_joues": ch}


def compare(sA, sB):
    out = {}
    for key, raw in (("bas_visage", "_lab_bas"), ("joues_disques", "_lab_joues")):
        a, b = sA[raw], sB[raw]
        out[key] = {"dE00": round(delta_e00(a, b), 2),
                    "dL": round(float(b[0] - a[0]), 2), "da": round(float(b[1] - a[1]), 2),
                    "db": round(float(b[2] - a[2]), 2),
                    "ITA_A_B": [sA[key]["ITA_deg"], sB[key]["ITA_deg"]],
                    "dITA": round(sB[key]["ITA_deg"] - sA[key]["ITA_deg"], 1)}
    return out


def strip(s):
    return {k: v for k, v in s.items() if not k.startswith("_")}
