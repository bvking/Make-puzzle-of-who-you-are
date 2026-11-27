"""convert.py — variantes allégées pour le web (fichiers DÉRIVÉS localement, rien de téléchargé).

* arcface_w600k_r50_fp16.onnx : poids/activations fp16, E/S float32 (keep_io_types)
* ghost_1_256_fp16.onnx       : idem
Écrits dans <FACESWAP_MODELS>/navigateur/ (jamais versionnés ; ils héritent de la licence du modèle d'origine).
Puis qualité Python CPU vs fp32 (PSNR du crop échangé, cosinus de l'embedding), à partir des tenseurs de prep.py.
NB : hyperswap_1b_256 et inswapper_128_fp16 ont DÉJÀ leurs poids en fp16 (201 M et 138 M paramètres) : la
conversion fp16 n'apporte rien (taille identique) et quantize_dynamic échoue (DynamicQuantizeLinear reçoit du float16).
Lancer : python -I convert.py [--skip-existing]   (après prep.py)
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "lib"))
import numpy as np  # noqa: E402
import onnx  # noqa: E402
import onnxruntime as ort  # noqa: E402
from onnxruntime.transformers.float16 import convert_float_to_float16  # noqa: E402
import chemins  # noqa: E402
import faceswap as fs  # noqa: E402  (seulement pour MODELS_DIR)

MODELS = fs.MODELS_DIR
OUTM = os.path.join(MODELS, "navigateur")
DATA = chemins.NAV_DONNEES
os.makedirs(OUTM, exist_ok=True)

skip = "--skip-existing" in sys.argv
with open(os.path.join(DATA, "manifest.json")) as fh:
    man = json.load(fh)


def load_t(name):
    d = man["tensors"][name]
    return np.fromfile(os.path.join(DATA, d["file"]), np.float32).reshape(d["dims"])


def to_u8(chw, mean, std):
    return np.rint(np.clip(chw * std + mean, 0, 1) * 255).astype(np.uint8)


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


res = {}
jobs = [
    ("arcface_w600k_r50", "arcface_w600k_r50_fp16.onnx"),
    ("ghost_1_256", "ghost_1_256_fp16.onnx"),
]
for base, out_name in jobs:
    src = os.path.join(MODELS, base + ".onnx")
    dst = os.path.join(OUTM, out_name)
    t0 = time.perf_counter()
    if not (skip and os.path.exists(dst)):
        m = onnx.load(src)
        m16 = convert_float_to_float16(m, keep_io_types=True)
        onnx.save(m16, dst)
        del m, m16
    conv_s = time.perf_counter() - t0
    spec = man["models"][base]
    so = ort.SessionOptions()
    so.log_severity_level = 3
    s = ort.InferenceSession(dst, so, providers=["CPUExecutionProvider"])
    feeds = {k: load_t(v) for k, v in spec["inputs"].items()}
    s.run(None, feeds)
    t0 = time.perf_counter()
    outs = s.run(None, feeds)
    dt = time.perf_counter() - t0
    ref = load_t(spec["outputs"][s.get_outputs()[0].name])
    r = {"fichier": os.path.relpath(dst, MODELS), "taille_octets": os.path.getsize(dst), "conversion_s": round(conv_s, 1),
         "py_cpu_ms": round(dt * 1000, 1),
         "ops": sorted({n.op_type for n in onnx.load(dst, load_external_data=False).graph.node})}
    if spec["kind"] == "image":
        a = to_u8(outs[0][0], spec["post_mean"], spec["post_std"])
        b = to_u8(ref[0], spec["post_mean"], spec["post_std"])
        r["psnr_vs_fp32_db"] = round(psnr(a, b), 2)
        r["max_abs_u8"] = int(np.abs(a.astype(int) - b.astype(int)).max())
        np.save(os.path.join(DATA, f"py_{out_name}.npy"), outs[0])
    else:
        e1, e2 = outs[0].reshape(-1), ref.reshape(-1)
        r["cos_vs_fp32"] = round(float(e1 @ e2 / np.linalg.norm(e1) / np.linalg.norm(e2)), 6)
    res[out_name] = r
    print(out_name, {k: v for k, v in r.items() if k != "ops"}, flush=True)
    del s

with open(os.path.join(DATA, "convert_results.json"), "w") as fh:
    json.dump(res, fh, indent=1, ensure_ascii=False)
