"""Tests de faceswap.py (asserts simples) : python -I test_faceswap.py [--rapide]

Vérifie : formes de sortie, pixels hors du masque de recollage inchangés, déterminisme,
extrémités exactes de slerp, inverses du « pixel boost », cohérence des scores d'identité.
Entrées : uniquement deux portraits publics anonymes préparés par le banc de rendu
(prepared-brow-frown.png = p04, prepared-open-laugh.png = p03, dans <dossier de rendus>/inputs)
+ données synthétiques. Dossier : FACESWAP_TEST_INPUTS, sinon ETUDES_ENTREES (voir chemins.py).
Modèles requis : scrfd_10g, arcface_w600k_r50, glintr100, les trois swappers, crossface_ghost, gfpgan_1.4
(--rapide : inswapper seul, sans GFPGAN).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import chemins  # noqa: E402
import faceswap as fs  # noqa: E402

INPUTS = os.environ.get("FACESWAP_TEST_INPUTS", chemins.ENTREES)
RAPIDE = "--rapide" in sys.argv
OK = []


def check(name):
    def deco(fn):
        t0 = time.perf_counter()
        fn()
        OK.append(name)
        print(f"OK  {name}  ({time.perf_counter() - t0:.2f} s)", flush=True)
        return fn
    return deco


A = fs.load_image(os.path.join(INPUTS, "prepared-brow-frown.png"))
B = fs.load_image(os.path.join(INPUTS, "prepared-open-laugh.png"))
boxA, kA = fs.largest_face(A)
boxB, kB = fs.largest_face(B)


@check("feather_mask : bord exactement 0, centre 1, valeurs dans [0,1]")
def _():
    m = fs.feather_mask(128)
    assert m.shape == (128, 128) and m.dtype == np.float32
    assert m[0].max() == 0 and m[-1].max() == 0 and m[:, 0].max() == 0 and m[:, -1].max() == 0
    assert m[64, 64] == 1.0 and m.min() >= 0 and m.max() <= 1


@check("pixel boost : _explode(_implode(x)) == x")
def _():
    rng = np.random.default_rng(0)
    x = rng.integers(0, 255, (512, 512, 3)).astype(np.float32)
    t = fs._implode(x, 4, 128)
    assert t.shape == (16, 128, 128, 3)
    assert np.array_equal(t[1], x[0::4, 1::4])
    assert np.array_equal(fs._explode(t, 4, 128), x)


@check("paste_back synthétique : hors masque inchangé, masque 1 ⇒ crop recopié")
def _():
    rng = np.random.default_rng(1)
    img = rng.integers(0, 256, (300, 400, 3)).astype(np.uint8)
    crop = np.full((100, 100, 3), 77, np.float32)
    M = np.array([[1.0, 0, -50], [0, 1.0, -60]])  # crop = img[60:160, 50:150]
    mask = fs.feather_mask(100)
    out, full = fs.paste_back(img, crop, mask, M, return_mask=True)
    assert out.shape == img.shape and out.dtype == np.uint8 and full.shape == img.shape[:2]
    z = full == 0
    assert z.sum() > 0 and np.array_equal(out[z], img[z])
    assert np.all(out[110, 100] == 77)  # centre du crop, masque = 1


@check("detect : un visage par portrait préparé, formes (N,5) et (N,5,2)")
def _():
    for im in (A, B):
        b, k = fs.detect(im)
        assert b.ndim == 2 and b.shape[1] == 5 and k.shape == (len(b), 5, 2) and len(b) >= 1
        assert b[0, 4] > 0.5
    b2, k2 = fs.detect(A)
    assert np.array_equal(fs.detect(A)[1], k2), "détection non déterministe"


@check("align : forme, points alignés sur le gabarit (< 6 px à 112)")
def _():
    crop, M = fs.align(A, kA, 112, "arcface_112_v2")
    assert crop.shape == (112, 112, 3) and crop.dtype == np.uint8 and M.shape == (2, 3)
    pts = kA @ M[:, :2].T + M[:, 2]
    err = np.abs(pts - fs.TEMPLATES["arcface_112_v2"] * 112).max()
    assert err < 6, err


@check("embed : (512,), norme 1, déterministe ; deux personnes distinctes")
def _():
    e1 = fs.embed(A, kA)
    e2 = fs.embed(A, kA)
    assert e1.shape == (512,) and abs(np.linalg.norm(e1) - 1) < 1e-9
    assert np.array_equal(e1, e2)
    eb = fs.embed(B, kB)
    assert float(e1 @ eb) < 0.5


@check("slerp : extrémités exactes, normes 1, milieu équidistant, monotone")
def _():
    a, b = fs.embed(A, kA), fs.embed(B, kB)
    assert np.array_equal(fs.slerp(a, b, 0), a) and np.array_equal(fs.slerp(a, b, 1), b)
    assert np.array_equal(fs.slerp(a, b, 0.0), a) and np.array_equal(fs.slerp(a, b, 1.0), b)
    m = fs.slerp(a, b, 0.5)
    assert abs(np.linalg.norm(m) - 1) < 1e-9 and abs(m @ a - m @ b) < 1e-9
    cs = [fs.slerp(a, b, t) @ b for t in np.linspace(0, 1, 11)]
    assert all(x < y for x, y in zip(cs, cs[1:]))
    assert np.array_equal(fs.slerp(a, a, 0.3), a) or np.allclose(fs.slerp(a, a, 0.3), a, atol=1e-12)


SW = ["inswapper_128_fp16"] if RAPIDE else ["inswapper_128_fp16", "hyperswap_1b_256", "ghost_1_256"]


@check(f"swap ({', '.join(SW)}) : forme, uint8, hors masque inchangé, déterministe, visage modifié")
def _():
    eB = fs.embed(B, kB)
    for model in SW:
        out, info = fs.swap(A, kA, eB, model, return_info=True)
        out2 = fs.swap(A, kA, eB, model)
        assert out.shape == A.shape and out.dtype == np.uint8, model
        z = info["mask"] == 0
        assert z.sum() > 0 and np.array_equal(out[z], A[z]), model
        assert np.array_equal(out, out2), f"{model} non déterministe"
        inside = info["mask"] > 0.99
        assert np.abs(out[inside].astype(int) - A[inside]).mean() > 3, model
        fs.release(model)


@check("swap + boost 256 (inswapper) et + enhance (GFPGAN) : hors masques inchangé, déterministe")
def _():
    eB = fs.embed(B, kB)
    out, info = fs.swap(A, kA, eB, "inswapper_128_fp16", boost=256, enhance=not RAPIDE, return_info=True)
    assert out.shape == A.shape
    m = info["mask"] + info.get("enhance_mask", 0)
    z = m == 0
    assert np.array_equal(out[z], A[z])
    if not RAPIDE:
        out2 = fs.swap(A, kA, eB, "inswapper_128_fp16", boost=256, enhance=True)
        assert np.array_equal(out, out2)
    fs.release()


@check("identity_score (glintr100) : soi-même ≈ 1, personnes différentes < 0,4, swap plus proche de B")
def _():
    assert fs.identity_score(A, A) > 0.999
    sAB = fs.identity_score(A, B)
    assert sAB < 0.4, sAB
    out = fs.swap(A, kA, fs.embed(B, kB), "inswapper_128_fp16")
    assert fs.identity_score(out, B) > sAB
    fs.release()


print(f"\n{len(OK)} tests réussis{' (mode rapide)' if RAPIDE else ''}.")
