"""Bout en bout via lib/faceswap.py (non modifiée) sous CoreML (macOS), réglage par modèle grâce à la lecture de
FACESWAP_COREML_UNITS au moment de la création de chaque session :
  hyperswap_1b_256 -> CoreML « CPUOnly » (MLProgram GPU/ANE échoue à l'exécution, mesuré sur M3 Pro)
  autres modèles   -> CoreML « CPUAndGPU »
Compare à une référence CPU calculée ici (même chaîne : détection, encodage, swap, puis swap + GFPGAN).
Cible : brow-frown (p04), identité : open-laugh (p03), portraits préparés du banc de rendu. Jamais p01 / p02.
Usage : python -I e2e_coreml.py   → <BANC_COREML_SORTIE>/e2e-coreml.json (+ deux images LOCALES, à ne pas publier)
"""
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import numpy as np  # noqa: E402
import chemins  # noqa: E402
import faceswap as fs  # noqa: E402

OUT = os.path.abspath(os.environ.get("BANC_COREML_SORTIE", os.path.join(chemins.SORTIES, "banc-coreml")))
os.makedirs(OUT, exist_ok=True)


def med(fn, n=4):
    t0 = time.perf_counter()
    r = fn()
    first = time.perf_counter() - t0
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t0)
    return r, round(first, 3), round(statistics.median(ts), 3)


A = fs.load_image(chemins.portrait_prepare("brow-frown"))
B = fs.load_image(chemins.portrait_prepare("open-laugh"))

# 1) référence CPU (même chaîne que le test de fumée de l'étude)
_, kA_cpu = fs.largest_face(A, "cpu")
_, kB_cpu = fs.largest_face(B, "cpu")
eB_cpu = fs.embed(B, kB_cpu, fs.SWAP_ENCODER, provider="cpu")
ref = {"swap": fs.swap(A, kA_cpu, eB_cpu, "hyperswap_1b_256", provider="cpu"),
       "swap+gfpgan": fs.swap(A, kA_cpu, eB_cpu, "hyperswap_1b_256", enhance=True, provider="cpu")}
fs.release()

# 2) CoreML, recette par modèle
os.environ["FACESWAP_COREML_UNITS"] = "CPUOnly"
fs.session("hyperswap_1b_256", "coreml")          # créée et mise en cache avec CPUOnly
os.environ["FACESWAP_COREML_UNITS"] = "CPUAndGPU"  # pour toutes les sessions suivantes
res = {"recette": "hyperswap=CoreML CPUOnly ; scrfd, w600k, gfpgan=CoreML CPUAndGPU"}
(_, kA), f, m = med(lambda: fs.largest_face(A, "coreml"))
res["detect_2_passes"] = {"premier_s": f, "mediane_s": m}
_, kB = fs.largest_face(B, "coreml")
eB, f, m = med(lambda: fs.embed(B, kB, fs.SWAP_ENCODER, provider="coreml"))
res["embed_w600k"] = {"premier_s": f, "mediane_s": m}
out, f, m = med(lambda: fs.swap(A, kA, eB, "hyperswap_1b_256", provider="coreml"))
res["swap_hyperswap"] = {"premier_s": f, "mediane_s": m}
oute, f, m = med(lambda: fs.swap(A, kA, eB, "hyperswap_1b_256", enhance=True, provider="coreml"))
res["swap_hyperswap+gfpgan"] = {"premier_s": f, "mediane_s": m}
for tag, img in (("swap", out), ("swap+gfpgan", oute)):
    d = np.abs(img.astype(np.int16) - ref[tag].astype(np.int16))
    res[f"ecart_vs_cpu_{tag}"] = {"mae_px": round(float(d.mean()), 4), "max_px": int(d.max()),
                                   "pixels_diff_gt2_pct": round(float((d.max(2) > 2).mean() * 100), 3)}
    fs.save_image(os.path.join(OUT, f"e2e-coreml-{tag.replace('+', '-')}.png"), img)
fs.release()
gl = fs.embed(out, fs.largest_face(out, "cpu")[1], "glintr100", provider="cpu")
gB = fs.embed(B, kB_cpu, "glintr100", provider="cpu")
res["cos_glintr100_swap_vs_B"] = round(float(gl @ gB), 4)
fs.release()
with open(os.path.join(OUT, "e2e-coreml.json"), "w") as fh:
    json.dump(res, fh, indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
