"""run_eval.py — mesures, planches, progressions (a) force continue et (b) images clés + warp/fondu.

Usage : python -I run_eval.py [--sortie <dossier>] [--etapes mesures,progression,planches]
Lit les sorties de run_batch.py et run_r3s.py dans <sortie>/out et <sortie>/comps (défaut :
<ETUDES_SORTIES>/embellir) ; écrit <sortie>/mesures.json, <sortie>/progression.json, <sortie>/planches/*.jpg
(planches LOCALES : ne pas les publier) et <sortie>/cache/.
Calibration d'identité : variantes de nuisance de A (miroir, JPEG, flou…), paires de personnes différentes et
photo d'origine (qa/internet-five/p03–p05.jpg du dépôt) contre photo préparée.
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
import embellir as em  # noqa: E402  (ajoute ../lib au chemin d'import)
import evaluer as ev  # noqa: E402
import faceswap as fs  # noqa: E402
import chemins  # noqa: E402

_ap = argparse.ArgumentParser(description="Évaluation de l'étude « embellir »")
_ap.add_argument("--sortie", default=os.path.join(chemins.SORTIES, "embellir"))
_ap.add_argument("--etapes", default="mesures,progression,planches")
_args = _ap.parse_args()
SORTIE = _args.sortie
STEPS = _args.etapes.split(",")
KEYS = ["open-laugh", "brow-frown", "closed-eyes"]   # p03, p04, p05 — JAMAIS p01/p02
OUT = os.path.join(SORTIE, "out")
SHEETS = os.path.join(SORTIE, "planches")
CACHE = os.path.join(SORTIE, "cache")
os.makedirs(SHEETS, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)
CHAINS = {"R1": ["A", "R1_1", "R1_2"], "R2": ["A", "R2_1", "R2_2", "R2_3", "R2_4"], "R3": ["A", "R3_1", "R3_2", "R3_3"],
          "R3s": ["A", "R3s_1", "R3s_2", "R3s_3"]}
PRIME = ["A", "A′", "A″", "A‴", "A⁗"]


def load(key, name):
    p = os.path.join(OUT, key, name + ".png")
    return cv2.imread(p) if os.path.exists(p) else None


def jdump(obj, path):
    with open(path, "w") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------------------------------------
# 1. Mesures
# ------------------------------------------------------------------------------------------------
def mesures():
    res = {"calibration": {}, "sujets": {}}
    refs = {}
    for key in KEYS:
        A = load(key, "A")
        refs[key] = ev.measure(A)
    # calibration identité : variations de nuisance de A (même photo) et paires de personnes différentes
    cal = {"nuisance": {}, "imposteurs": {}, "photo_originale_vs_preparee": {}}
    pmap = {"open-laugh": "p03.jpg", "brow-frown": "p04.jpg", "closed-eyes": "p05.jpg"}
    for key in KEYS:
        A = load(key, "A")
        e0 = refs[key]["_emb"]
        H, W = A.shape[:2]
        variants = {
            "miroir": cv2.flip(A, 1),
            "jpeg_q50": cv2.imdecode(cv2.imencode(".jpg", A, [cv2.IMWRITE_JPEG_QUALITY, 50])[1], 1),
            "flou_1.5px": cv2.GaussianBlur(A, (0, 0), 1.5),
            "demi_resolution": cv2.resize(cv2.resize(A, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (W, H)),
            "lumiere_+12%": np.clip(A.astype(np.float32) * 1.12, 0, 255).astype(np.uint8),
            "rotation_6deg": cv2.warpAffine(A, cv2.getRotationMatrix2D((W / 2, H / 2), 6, 1.0), (W, H),
                                            borderValue=(255, 255, 255)),
        }
        cal["nuisance"][key] = {}
        for n, im in variants.items():
            _, k = fs.largest_face(im)
            cal["nuisance"][key][n] = round(float(np.dot(fs.embed(im, k, "glintr100"), e0)), 4)
        orig = fs.load_image(os.path.join(chemins.QA_INTERNET_FIVE, pmap[key]))
        _, k = fs.largest_face(orig)
        cal["photo_originale_vs_preparee"][key] = round(float(np.dot(fs.embed(orig, k, "glintr100"), e0)), 4)
    for i, a in enumerate(KEYS):
        for b in KEYS[i + 1:]:
            cal["imposteurs"][f"{a}|{b}"] = round(float(np.dot(refs[a]["_emb"], refs[b]["_emb"])), 4)
    nu = [v for d in cal["nuisance"].values() for v in d.values()]
    cal["resume"] = {"nuisance_min": min(nu), "nuisance_mediane": float(np.median(nu)),
                     "imposteurs_max": max(cal["imposteurs"].values()),
                     "seuil_meme_personne_retenu": 0.5,
                     "commentaire": ("Seuil conservateur 0,50 : au-dessus, même personne sans ambiguïté pour un R100 "
                                     "Glint360K (seuils de décision usuels ≈ 0,30–0,40 à FAR 1e-4–1e-5) ; "
                                     "les variations de nuisance de la même photo donnent la borne haute.")}
    res["calibration"] = cal
    for key in KEYS:
        ref = refs[key]
        sj = {"A": ev.public(ref)}
        prev = {"R1": ref, "R2": ref, "R3": ref, "R3s": ref}
        for rec, names in CHAINS.items():
            for n in names[1:] + [f"{rec}_double"]:
                im = load(key, n)
                if im is None:
                    continue
                try:
                    m = ev.measure(im, ref)
                except Exception as exc:  # visage perdu
                    sj[n] = {"erreur": str(exc)}
                    continue
                if not n.endswith("double"):
                    m["cos_pas_precedent"] = float(np.dot(m["_emb"], prev[rec]["_emb"]))
                    prev[rec] = m
                sj[n] = ev.public(m)
            # A″ = E(E(A)) contre une seule édition de force double
            a2, dbl = load(key, names[2]) if len(names) > 2 else None, load(key, f"{rec}_double")
            if a2 is not None and dbl is not None:
                msk = em.poly_mask(a2.shape, [ref["_lm"][em.OVAL]]) > 0.5
                sj[f"{rec}_iteration_vs_double"] = {
                    "ecart_pixels_visage": round(ev.frame_step(a2, dbl, msk), 3),
                    "cos_A2": sj.get(names[2], {}).get("cos_A"), "cos_double": sj.get(f"{rec}_double", {}).get("cos_A")}
        res["sujets"][key] = sj
        print(key, "mesures OK", flush=True)
    jdump(res, os.path.join(SORTIE, "mesures.json"))
    return res


# ------------------------------------------------------------------------------------------------
# 2. Progressions
# ------------------------------------------------------------------------------------------------
def load_comps(key, rec, n, img):
    z = np.load(os.path.join(SORTIE, "comps", f"{key}_{rec}_{n}.npz"))
    meta = json.load(open(os.path.join(SORTIE, "comps", f"{key}_{rec}_{n}.json")))
    lm, bs = em.mediapipe(img)
    return {"recette": rec, "p": meta["p"], "lm": lm, "bs": meta["bs"], "age": z["age"].astype(np.float32),
            "gfp": z["gfp"].astype(np.float32), "Dx": z["Dx"], "Dy": z["Dy"], "R": z["R"].astype(np.float32)}


def r2_comps(img):
    lm, bs = em.mediapipe(img)
    H, W = img.shape[:2]
    z3, z2 = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    return {"recette": "R2", "p": dict(em.DEFAULTS["R2"]), "lm": lm, "bs": bs, "age": z3, "gfp": z3, "Dx": z2,
            "Dy": z2, "R": z3}


def _tri_indices(D, tris):
    idx = []
    for t in tris:
        ii = [int(np.argmin(((D - v) ** 2).sum(1))) for v in t]
        idx.append(ii)
    return np.array(idx)


def piecewise_map(shape, tri_idx, D_all, S_all):
    H, W = shape[:2]
    lab = np.zeros((H, W), np.int32)
    Ms = []
    for k, (i, j, l) in enumerate(tri_idx):
        dst = np.float32([D_all[i], D_all[j], D_all[l]])
        src = np.float32([S_all[i], S_all[j], S_all[l]])
        cv2.fillConvexPoly(lab, np.round(dst).astype(np.int32), k + 1)
        Ms.append(cv2.getAffineTransform(dst, src))
    Ms = np.concatenate([np.array([[[1, 0, 0], [0, 1, 0]]], np.float64), np.array(Ms)], 0)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    M = Ms[lab]
    mx = (M[..., 0, 0] * xs + M[..., 0, 1] * ys + M[..., 0, 2]).astype(np.float32)
    my = (M[..., 1, 0] * xs + M[..., 1, 1] * ys + M[..., 1, 2]).astype(np.float32)
    return mx, my


def keyframe_morph(K0, K1, P0, P1, t, tri_idx, border):
    if t <= 0:
        return K0.copy()
    if t >= 1:
        return K1.copy()
    D0 = np.vstack([P0, border]); D1 = np.vstack([P1, border])
    Pt = (1 - t) * D0 + t * D1
    m0x, m0y = piecewise_map(K0.shape, tri_idx, Pt, D0)
    m1x, m1y = piecewise_map(K1.shape, tri_idx, Pt, D1)
    w0 = cv2.remap(K0, m0x, m0y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    w1 = cv2.remap(K1, m1x, m1y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    return np.clip(np.rint((1 - t) * w0 + t * w1), 0, 255).astype(np.uint8)


def strip(frames, labels, box, width=150, per_row=21):
    thumbs = [ev.labeled(ev.zoom(f, box, width), l, h=22, size=14) for f, l in zip(frames, labels)]
    rows = [ev.hstack(thumbs[i:i + per_row], gap=2) for i in range(0, len(thumbs), per_row)]
    return ev.vstack(rows, gap=4)


def stats_steps(frames, mask):
    st = [ev.frame_step(frames[i], frames[i + 1], mask) for i in range(len(frames) - 1)]
    med = float(np.median(st))
    return {"pas": [round(x, 3) for x in st], "max": round(max(st), 3), "mediane": round(med, 3),
            "max_sur_mediane": round(max(st) / max(med, 1e-6), 2),
            "sauts": [i for i, x in enumerate(st) if x > 2.5 * med]}


def progression():
    res = {}
    ss = [round(0.05 * i, 2) for i in range(41)]  # 0 → 2 (A → A′ → A″), pas de 5 %
    for key in KEYS:
        A = load(key, "A")
        lmA, _ = em.mediapipe(A)
        box = ev.crop_box(A, lmA, "visage")
        mask = em.poly_mask(A.shape, [lmA[em.OVAL]]) > 0.5
        res[key] = {}
        for rec in ("R3s", "R3", "R2"):
            t0 = time.perf_counter()
            A1 = load(key, f"{rec}_1")
            if rec == "R2":
                c0, c1 = r2_comps(A), r2_comps(A1)
            else:
                c0, c1 = load_comps(key, rec, 0, A), load_comps(key, rec, 1, A1)
            frames = []
            for s in ss:
                frames.append(em.compose(A, c0, s) if s <= 1 else em.compose(A1, c1, s - 1))
            exact0 = int(np.abs(frames[0].astype(int) - A.astype(int)).max())
            exact1 = int(np.abs(frames[20].astype(int) - A1.astype(int)).max())
            A2 = load(key, f"{rec}_2")
            exact2 = int(np.abs(frames[40].astype(int) - A2.astype(int)).max()) if A2 is not None else None
            st = stats_steps(frames, mask)
            res[key][f"a_force_continue_{rec}"] = {"ecart_max_s0_vs_A": exact0, "ecart_max_s1_vs_A1": exact1,
                                                   "ecart_max_s2_vs_A2": exact2, **st,
                                                   "secondes": round(time.perf_counter() - t0, 1)}
            cv2.imwrite(os.path.join(SHEETS, f"bande-a-{rec}-{key}.jpg"),
                        strip(frames, [f"{int(s * 100)}%" for s in ss], box, width=120),
                        [cv2.IMWRITE_JPEG_QUALITY, 88])
            if rec == "R3s":
                np.save(os.path.join(CACHE, f"prog_a_{key}.npy"), np.stack(frames[::4]))
            print(key, rec, "progression a", st["max"], st["mediane"], flush=True)
        # (b) images clés A, A′, A″ (R3) + warp piecewise-affine (478 points) + fondu enchaîné
        t0 = time.perf_counter()
        K = [A, load(key, "R3s_1"), load(key, "R3s_2")]
        P = [em.mediapipe(k)[0][:, :2] for k in K]
        H, W = A.shape[:2]
        border = np.array([[0, 0], [W / 2, 0], [W - 1, 0], [W - 1, H / 2], [W - 1, H - 1], [W / 2, H - 1],
                           [0, H - 1], [0, H / 2]], np.float64)
        Dm = np.vstack([P[0], border])
        sub = cv2.Subdiv2D((0, 0, W, H))
        for p in Dm:
            sub.insert((float(np.clip(p[0], 0, W - 1)), float(np.clip(p[1], 0, H - 1))))
        tris = sub.getTriangleList().reshape(-1, 3, 2)
        tri_idx = _tri_indices(Dm, tris)
        frames = []
        for s in ss:
            if s <= 1:
                frames.append(keyframe_morph(K[0], K[1], P[0], P[1], s, tri_idx, border))
            else:
                frames.append(keyframe_morph(K[1], K[2], P[1], P[2], s - 1, tri_idx, border))
        st = stats_steps(frames, mask)
        res[key]["b_images_cles_R3s"] = {**st, "secondes": round(time.perf_counter() - t0, 1)}
        cv2.imwrite(os.path.join(SHEETS, f"bande-b-R3s-{key}.jpg"),
                    strip(frames, [f"{int(s * 100)}%" for s in ss], box, width=120), [cv2.IMWRITE_JPEG_QUALITY, 88])
        # fondu à mi-chemin, zoom (fantômes ?)
        mid_a = em.compose(A, load_comps(key, "R3s", 0, A), 0.5)
        mid_b = frames[10]
        for part in ("yeux", "bouche"):
            bx = ev.crop_box(A, lmA, part)
            cv2.imwrite(os.path.join(SHEETS, f"zoom-mi-chemin-{key}-{part}.jpg"),
                        ev.hstack([ev.labeled(ev.zoom(A, bx, 420), "A"),
                                   ev.labeled(ev.zoom(mid_a, bx, 420), "(a) force 50 %"),
                                   ev.labeled(ev.zoom(mid_b, bx, 420), "(b) clés + fondu 50 %"),
                                   ev.labeled(ev.zoom(K[1], bx, 420), "A′ (R3s)")]),
                        [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(key, "progression b", st["max"], st["mediane"], flush=True)
    jdump(res, os.path.join(SORTIE, "progression.json"))
    return res


# ------------------------------------------------------------------------------------------------
# 3. Planches
# ------------------------------------------------------------------------------------------------
def planches():
    mes = json.load(open(os.path.join(SORTIE, "mesures.json")))
    for key in KEYS:
        A = load(key, "A")
        lmA = em.mediapipe(A)[0]
        box = ev.crop_box(A, lmA, "visage")
        rows = []
        for rec, names in CHAINS.items():
            tiles = []
            for i, n in enumerate(names):
                im = load(key, n)
                if im is None:
                    continue
                m = mes["sujets"][key].get(n, {}) if n != "A" else mes["sujets"][key]["A"]
                if n == "A":
                    lab = f"{rec} A  âge {m['age_fairface']:.0f}/{m['age_genderage']:.0f} sourire {m['sourire']:.2f}"
                else:
                    lab = (f"{PRIME[i]} cos {m.get('cos_A', float('nan')):.2f} Δâge {m.get('d_age_fairface', 0):+.1f}/"
                           f"{m.get('d_age_genderage', 0):+.1f} sourire {m.get('sourire', 0):.2f} ΔE {m.get('dE76_joues', 0):.1f}")
                tiles.append(ev.labeled(ev.zoom(im, box, 380), lab, size=13, h=26))
            dbl = load(key, f"{rec}_double")
            if dbl is not None:
                m = mes["sujets"][key].get(f"{rec}_double", {})
                tiles.append(ev.labeled(ev.zoom(dbl, box, 380), f"double force cos {m.get('cos_A', float('nan')):.2f}",
                                        size=13, h=26))
            rows.append(ev.hstack(tiles))
        cv2.imwrite(os.path.join(SHEETS, f"planche-{key}.jpg"), ev.vstack(rows, gap=10), [cv2.IMWRITE_JPEG_QUALITY, 88])
        # zooms : A | A′ | A″ par recette (yeux, bouche)
        for part in ("yeux", "bouche"):
            bx = ev.crop_box(A, lmA, part)
            rows = []
            for rec, names in CHAINS.items():
                rows.append(ev.hstack([ev.labeled(ev.zoom(load(key, n), bx, 330), f"{rec} {PRIME[i]}", size=14, h=22)
                                       for i, n in enumerate(names[:4]) if load(key, n) is not None]))
            cv2.imwrite(os.path.join(SHEETS, f"zoom-{key}-{part}.jpg"), ev.vstack(rows, gap=8),
                        [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(key, "planches OK", flush=True)


if __name__ == "__main__":
    if "mesures" in STEPS:
        mesures()
    if "progression" in STEPS:
        progression()
    if "planches" in STEPS:
        planches()
