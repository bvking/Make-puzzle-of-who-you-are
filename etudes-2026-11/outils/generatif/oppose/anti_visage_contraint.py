"""anti_visage_contraint.py — RECHERCHE SEULEMENT : « anti-visage contraint » (définition D1, rang 3 sur 8 de la
vérification adverse ; jamais un comportement par défaut, refuse de tourner sans --recherche).

1) M = A déformé (TPS) vers les proportions du visage canonique MediaPipe. Trajectoire L(s) = C + s·d, avec C le
   visage canonique aligné (Umeyama) et d l'écart de A ; s ∈ [0 ; 1] SEULEMENT (s = 1 : A, s = 0 : M). Les valeurs
   s < 0 (« anti-caricature ») sont exclues : visages jugés grotesques et dégradants par les deux vérifications.
2) Dans l'espace ArcFace w600k : e_B(k) = normalise(e_M + k·(e_M − e_A)), 0 < k ≤ 3 (réflexion de e_A à travers
   e_M, comme l'anti-visage de Leopold et al. 2001 à travers le visage moyen).
3) B = hyperswap(M, e_B) : l'expression calme, la peau, les cheveux et la lumière de M (donc de A) sont conservés.
Séquence (--pas N) : t ∈ [0 ; 0,5] déformation A → M, t ∈ ]0,5 ; 1] swap(M, slerp(e_M, e_B, 2t − 1)).

Constats de la vérification adverse (p03, p04, p05) — à lire avant toute utilisation :
  * B n'est pas perçu comme une autre personne : glintr100 A↔B de 0,09 à 0,29 mais M↔B de 0,57 à 0,75, et p04 / p05
    restent reconnaissables (cheveux, lunettes, piercing, expression) ;
  * M n'est pas naturel sur une bouche ouverte (dents écrasées en une rangée de mini-dents sur p03) et normalise le
    nez vers un gabarit de provenance démographique non documentée (rapport nez / yeux −16 % pour p03, −9 % p05,
    −5 % p04) : les traits « protégés » ne le sont pas ;
  * plus de 85 % du changement d'identité se produit après t = 0,80 (dont 50 à 70 % entre 0,80 et 0,88) : il faut
    reparamétrer t ; raccord visible à t = 0,5 (M réel puis swap(M, e_M)) ;
  * avec ce générateur, tout changement d'identité a fait dériver l'origine perçue ou le genre sur au moins un
    portrait (p03) : contrôle visuel humain obligatoire, aucun classifieur d'origine ;
  * licences non commerciales (ArcFace / SCRFD InsightFace) ou sans texte (HyperSwap « ResearchRAIL »).
Mesures (JSON) : cosinus w600k et glintr100, teint robuste du bas du visage (teint.py), rapport nez / yeux.
Portraits : p03, p04, p05 seulement ; p01 / p02 refusés. Images de sortie LOCALES, à ne jamais publier.
Prérequis : python -I extraire_visage_canonique.py (modèle canonique) ; portraits préparés du banc de rendu.
Usage : python -I anti_visage_contraint.py --recherche [--cles open-laugh,brow-frown,closed-eyes] [--k 1,2,3]
                                           [--pas 0] [--sortie <dossier>]
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from commun import (fs, chemins, CODE, OUT, CANON, SIZE, load_A, landmarks, kps5, mp_measure, jdump)  # noqa: E402
from teint import skin_stats, compare  # noqa: E402


# ------------------------------------------------------------------ géométrie (Umeyama 3D + TPS 2D)
def umeyama(src, dst):
    """Similitude 3D (s, R, t) qui envoie src sur dst au sens des moindres carrés."""
    ms, md = src.mean(0), dst.mean(0)
    xs, xd = src - ms, dst - md
    U, D, Vt = np.linalg.svd(xd.T @ xs / len(src))
    E = np.eye(3)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        E[2, 2] = -1
    R = U @ E @ Vt
    s = np.trace(np.diag(D) @ E) / xs.var(0).sum()
    t = md - s * R @ ms
    return s, R, t


def tps_fit(src, dst, lam=1e-3):
    """TPS 2D : f(src_i) = dst_i (valeurs vectorielles)."""
    n = len(src)
    r2 = ((src[:, None, :] - src[None, :, :]) ** 2).sum(-1)
    K = np.where(r2 > 0, r2 * np.log(r2 + 1e-12), 0.0) * 0.5
    P = np.hstack([np.ones((n, 1)), src])
    A = np.zeros((n + 3, n + 3))
    A[:n, :n] = K + lam * np.eye(n)
    A[:n, n:] = P
    A[n:, :n] = P.T
    b = np.zeros((n + 3, 2))
    b[:n] = dst
    return src, np.linalg.solve(A, b)


def tps_eval(model, pts):
    src, w = model
    n = len(src)
    out = np.empty((len(pts), 2))
    for i in range(0, len(pts), 8192):
        q = pts[i:i + 8192]
        r2 = ((q[:, None, :] - src[None, :, :]) ** 2).sum(-1)
        K = np.where(r2 > 0, r2 * np.log(r2 + 1e-12), 0.0) * 0.5
        out[i:i + 8192] = K @ w[:n] + w[n] + q @ w[n + 1:]
    return out


def warp_to(img, src2, dst2):
    """Déformation arrière : pour chaque pixel de sortie, où lire dans img (bords fixes : le fond ne bouge pas)."""
    h, w = img.shape[:2]
    border = []
    for v in np.linspace(0, w - 1, 9):
        border += [[v, 0], [v, h - 1], [0, v], [w - 1, v]]
    border = np.array(border)
    sel = np.arange(0, 468, 2)  # sous-échantillon des points (assez pour un champ lisse)
    T = np.vstack([dst2[sel], border])
    Sx = np.vstack([src2[sel], border])
    model = tps_fit(T / w, Sx / w, lam=1e-4)
    g = 192
    ys, xs = np.mgrid[0:g, 0:g]
    grid = np.stack([xs.ravel(), ys.ravel()], 1) * (w - 1) / (g - 1)
    mp = tps_eval(model, grid / w) * w
    mapx = cv2.resize(mp[:, 0].reshape(g, g).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    mapy = cv2.resize(mp[:, 1].reshape(g, g).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    return cv2.remap(img, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


class Trajectoire:
    """L(s) = C + s·d dans le repère du visage canonique ; image de A déformée vers L(s), s ∈ [0 ; 1]."""

    def __init__(self, key, C):
        self.Lpx = landmarks(key)[:468]                       # px du carré préparé 768², z en px relatifs
        O = np.stack([self.Lpx[:, 0], -self.Lpx[:, 1], -self.Lpx[:, 2]], 1)   # y vers le haut, z vers la caméra
        self.s, self.R, self.t = umeyama(C, O)                # canonique → observé
        self.C = C
        self.d = (O - self.t) @ self.R / self.s - C           # écart de A dans le repère canonique (cm)

    def points(self, sv):
        if not 0.0 <= sv <= 1.0:
            raise ValueError("s doit rester dans [0 ; 1] (s < 0 = anti-caricature, exclue)")
        tgt3 = (self.s * (self.C + sv * self.d) @ self.R.T) + self.t
        return np.stack([tgt3[:, 0], -tgt3[:, 1]], 1)

    def image(self, A, sv):
        return A.copy() if sv == 1.0 else warp_to(A, self.Lpx[:, :2], self.points(sv))


def rapport_nez_yeux(lm):
    """Largeur du nez (points 98–327) / écart des coins internes des yeux (133–362)."""
    return float(np.linalg.norm(lm[98, :2] - lm[327, :2]) / max(np.linalg.norm(lm[133, :2] - lm[362, :2]), 1e-6))


def unit(v):
    v = np.asarray(v, np.float64).reshape(-1)
    return v / max(np.linalg.norm(v), 1e-12)


def main():
    ap = argparse.ArgumentParser(description="Anti-visage contraint (RECHERCHE SEULEMENT)")
    ap.add_argument("--recherche", action="store_true", help="confirme un usage de recherche locale (obligatoire)")
    ap.add_argument("--cles", default="open-laugh,brow-frown,closed-eyes")
    ap.add_argument("--k", default="1,2,3", help="forces de réflexion, 0 < k ≤ 3")
    ap.add_argument("--pas", type=int, default=0, help="nombre d'intervalles de la séquence A → M → B (0 : aucune)")
    ap.add_argument("--sortie", default=os.path.join(OUT, "anti_visage_contraint"))
    a = ap.parse_args()
    if not a.recherche:
        raise SystemExit("Usage de recherche seulement (voir l'en-tête du fichier et ../README.md) : relancer avec "
                         "--recherche. Ce n'est pas un comportement à proposer par défaut.")
    ks = [float(x) for x in a.k.split(",") if x]
    if any(not 0 < k <= 3 for k in ks):
        raise SystemExit("--k : valeurs attendues dans ]0 ; 3]")
    cles = [chemins.verifier_portrait(k) for k in a.cles.split(",") if k]
    if not os.path.exists(CANON):
        raise SystemExit(f"{os.path.relpath(CANON)} absent : lancer d'abord extraire_visage_canonique.py")
    with open(CANON) as fh:
        C = np.array(json.load(fh)["vertices"], np.float64)
    t0 = time.time()
    res = {"definition": "M = A aux proportions du visage canonique (s = 0) ; e_B(k) = normalise(e_M + k (e_M − e_A)) ;"
                         " B = hyperswap(M, e_B)", "k": ks}
    for key in cles:
        c = CODE[key]
        d = os.path.join(a.sortie, f"{c}_{key}")
        os.makedirs(d, exist_ok=True)
        A = load_A(key)
        traj = Trajectoire(key, C)
        M = traj.image(A, 0.0)
        fs.save_image(os.path.join(d, "M_s0.png"), M)
        _, kA = fs.largest_face(A)
        _, kM = fs.largest_face(M)
        eA, eM = fs.embed(A, kA), fs.embed(M, kM)
        lmA = mp_measure(A)[0]
        lmA = landmarks(key) if lmA is None else lmA
        lmM = mp_measure(M)[0]
        sA = skin_stats(A, lmA)
        r = {"cos_w600k_A_M": round(float(eA @ eM), 3), "glintr100_A_M": round(float(fs.identity_score(M, A)), 3),
             "rapport_nez_yeux_A": round(rapport_nez_yeux(lmA), 3),
             "rapport_nez_yeux_M": round(rapport_nez_yeux(lmM), 3) if lmM is not None else None,
             "teint_A_M": compare(sA, skin_stats(M, lmM if lmM is not None else lmA)), "B": {}}
        eBs = {}
        for k in ks:
            eB = unit(eM + k * (eM - eA))
            eBs[k] = eB
            B = fs.swap(M, kM, eB, "hyperswap_1b_256")
            fs.save_image(os.path.join(d, f"B_k{k:g}.png"), B)
            lmB = mp_measure(B)[0]
            r["B"][f"k={k:g}"] = {"cos_w600k_A_eB": round(float(eA @ eB), 3),
                                  "glintr100_A_B": round(float(fs.identity_score(B, A)), 3),
                                  "glintr100_M_B": round(float(fs.identity_score(B, M)), 3),
                                  "teint_A_B": compare(sA, skin_stats(B, lmB if lmB is not None else lmA))}
            print(c, key, f"k={k:g}", r["B"][f"k={k:g}"]["glintr100_A_B"], r["B"][f"k={k:g}"]["glintr100_M_B"], flush=True)
        if a.pas > 0:
            kmax = max(ks)
            seq = []
            for i in range(a.pas + 1):
                t = i / a.pas
                if t <= 0.5:
                    X = traj.image(A, 1.0 - 2.0 * t)
                else:
                    X = fs.swap(M, kM, fs.slerp(eM, eBs[kmax], 2.0 * t - 1.0), "hyperswap_1b_256")
                fs.save_image(os.path.join(d, f"sequence_t{t:.3f}.png"), X)
                seq.append({"t": round(t, 4), "glintr100_A": round(float(fs.identity_score(X, A)), 4)})
            r["sequence_k_max"] = seq
        res[f"{c} {key}"] = r
        jdump(res, os.path.join(a.sortie, "mesures.json"))
        fs.release()
    res["secondes"] = round(time.time() - t0, 1)
    jdump(res, os.path.join(a.sortie, "mesures.json"))
    print("FIN", res["secondes"], "s →", os.path.relpath(os.path.join(a.sortie, "mesures.json")))


if __name__ == "__main__":
    main()
