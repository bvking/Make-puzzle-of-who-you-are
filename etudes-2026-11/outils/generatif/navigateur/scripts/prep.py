"""prep.py — tenseurs d'entrée précalculés + sorties de référence Python (CPU) pour la page navigateur.

Paire : identité source = brow-frown (p04), visage cible = open-laugh (p03), portraits « préparés » 768²
écrits par banc-rendu/render.mjs (dossier ETUDES_ENTREES). Portraits anonymes CC seulement (jamais p01/p02).
Écrit dans NAV_DONNEES (défaut <dépôt>/work/navigateur/data) : <nom>.bin (float32 little-endian, C-order)
+ manifest.json + aperçus PNG (fichiers LOCAUX dérivés de portraits : ne pas les versionner).
Lancer : python -I prep.py   (venv de ../README.md ; modèles dans FACESWAP_MODELS, voir ../../MODELES.md)
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "lib"))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import chemins  # noqa: E402
import faceswap as fs  # noqa: E402

OUT = chemins.NAV_DONNEES
os.makedirs(OUT, exist_ok=True)
SRC_KEY, TGT_KEY = "brow-frown", "open-laugh"   # portraits anonymes CC uniquement

man = {"pair": {"source": SRC_KEY, "target": TGT_KEY}, "tensors": {}, "models": {}}


def save(name, arr):
    arr = np.ascontiguousarray(arr, np.float32)
    arr.tofile(os.path.join(OUT, name + ".bin"))
    man["tensors"][name] = {"file": name + ".bin", "dims": list(arr.shape)}


def to_png(name, chw, mean, std):
    y = np.clip(chw.transpose(1, 2, 0) * std + mean, 0, 1)[:, :, ::-1] * 255.0
    cv2.imwrite(os.path.join(OUT, name + ".png"), np.rint(y).astype(np.uint8))


src = fs.load_image(chemins.portrait_prepare(SRC_KEY))
tgt = fs.load_image(chemins.portrait_prepare(TGT_KEY))
_, sk = fs.largest_face(src, "cpu")
_, tk = fs.largest_face(tgt, "cpu")
man["kps"] = {"source": sk.tolist(), "target": tk.tolist()}

# 1) encodeur d'identité arcface_w600k_r50 : crop 112 (arcface_112_v2), RGB, (x-127.5)/127.5
crop, _ = fs.align(src, sk, 112, "arcface_112_v2")
x = (crop[:, :, ::-1].astype(np.float32) / 127.5 - 1.0).transpose(2, 0, 1)[None]
save("enc_in", x)
sess = fs.session("arcface_w600k_r50", "cpu")
t0 = time.perf_counter()
raw = sess.run(None, {"input": x})[0]
dt = time.perf_counter() - t0
save("enc_out_ref", raw)
e = raw.reshape(-1).astype(np.float64)
e /= np.linalg.norm(e)
man["models"]["arcface_w600k_r50"] = {"file": "arcface_w600k_r50.onnx", "inputs": {"input": "enc_in"},
                                      "outputs": {"output": "enc_out_ref"}, "kind": "embedding",
                                      "py_cpu_ms": round(dt * 1000, 1)}
fs.release("arcface_w600k_r50")

# 2) swappers : mêmes pré-traitements que faceswap.swap (pas de boost)
for model, short in (("hyperswap_1b_256", "hs"), ("inswapper_128_fp16", "in"), ("ghost_1_256", "gh")):
    spec = fs.MODELS[model]
    size, mean, std = spec["size"], spec["mean"], spec["std"]
    crop, M = fs.align(tgt, tk, size, spec["template"])
    cv2.imwrite(os.path.join(OUT, f"{short}_crop.png"), crop)
    xt = ((crop[:, :, ::-1].astype(np.float32) / 255.0 - mean) / std).transpose(2, 0, 1)[None]
    lat = fs.prepare_source(e, model, "cpu")
    save(f"{short}_target", xt)
    save(f"{short}_source", lat)
    s = fs.session(model, "cpu")
    outs = s.run(None, {"target": xt, "source": lat})  # 1er appel (chauffe)
    t0 = time.perf_counter()
    outs = s.run(None, {"target": xt, "source": lat})
    dt = time.perf_counter() - t0
    names = [o.name for o in s.get_outputs()]
    save(f"{short}_out_ref", outs[0])
    outputs = {names[0]: f"{short}_out_ref"}
    if model == "hyperswap_1b_256":
        save("hs_mask_ref", outs[1])
        outputs[names[1]] = "hs_mask_ref"
    # sortie dans [0,1] : inswapper sort directement [0,1] (mean 0, std 1) ; ghost/hyperswap [-1,1]
    pm, ps = (mean, std) if spec["type"] in ("ghost", "hyperswap") else (0.0, 1.0)
    to_png(f"{short}_out_ref", outs[0][0], pm, ps)
    man["models"][model] = {"file": model + ".onnx", "inputs": {"target": f"{short}_target", "source": f"{short}_source"},
                            "outputs": outputs, "main_output": names[0], "kind": "image", "post_mean": pm,
                            "post_std": ps, "py_cpu_ms": round(dt * 1000, 1), "all_output_names": names}
    fs.release()

with open(os.path.join(OUT, "manifest.json"), "w") as fh:
    json.dump(man, fh, indent=1, ensure_ascii=False)
print(json.dumps({k: v.get("py_cpu_ms") for k, v in man["models"].items()}, ensure_ascii=False))
