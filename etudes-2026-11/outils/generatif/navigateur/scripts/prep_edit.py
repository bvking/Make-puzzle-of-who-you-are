"""prep_edit.py — entrées + sorties de référence Python (CPU) pour les modèles d'édition de l'étude « embellir »
(FRAN re-vieillissement 1024², LivePortrait générateur / extracteurs), et deux mini-modèles GridSample
(opset 16 en 4D, opset 20 en 5D) pour tester le support WebGPU. Portrait anonyme open-laugh (p03) uniquement.
Écrit <NAV_DONNEES>/manifest-edit.json + <NAV_DONNEES>/edit_*.bin + <FACESWAP_MODELS>/navigateur/gridsample_*.onnx
(fichiers LOCAUX, jamais versionnés).
Lancer : python -I prep_edit.py
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "lib"))
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import onnx  # noqa: E402
import onnxruntime as ort  # noqa: E402
from onnx import helper, TensorProto  # noqa: E402
import chemins  # noqa: E402
import faceswap as fs  # noqa: E402  (seulement pour MODELS_DIR)

EDIT = os.path.join(fs.MODELS_DIR, "edit")
OUTM = os.path.join(fs.MODELS_DIR, "navigateur")
DATA = chemins.NAV_DONNEES
os.makedirs(OUTM, exist_ok=True)
os.makedirs(DATA, exist_ok=True)
PREP = chemins.portrait_prepare("open-laugh")
man = {"tensors": {}, "models": {}}


def save(name, arr):
    arr = np.ascontiguousarray(arr, np.float32)
    arr.tofile(os.path.join(DATA, name + ".bin"))
    man["tensors"][name] = {"file": name + ".bin", "dims": list(arr.shape)}


def sess(path):
    so = ort.SessionOptions()
    so.log_severity_level = 3
    return ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])


img = cv2.imread(PREP, cv2.IMREAD_COLOR)[:, :, ::-1]  # RGB 768²


def chw(size):
    return (cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0).transpose(2, 0, 1)[None]


# LivePortrait : extracteurs puis générateur
x256 = chw(256)
save("edit_lp_in256", x256)
fe = sess(os.path.join(EDIT, "live_portrait_feature_extractor.onnx"))
fv = fe.run(None, {"input": x256})[0]
del fe
me = sess(os.path.join(EDIT, "live_portrait_motion_extractor.onnx"))
mo = me.run(None, {"input": x256})
mnames = [o.name for o in me.get_outputs()]
del me
mp = mo[mnames.index("motion_points")]
ex = mo[mnames.index("expression")]
save("edit_lp_fv", fv)
save("edit_lp_src", mp)
save("edit_lp_tgt", mp + 0.02 * np.sign(ex))
save("edit_lp_fe_ref", fv)
save("edit_lp_me_ref", mp)
man["models"]["live_portrait_feature_extractor"] = {
    "file": "edit/live_portrait_feature_extractor.onnx", "inputs": {"input": "edit_lp_in256"},
    "outputs": {"feature_volume": "edit_lp_fe_ref"}, "main_output": "feature_volume", "kind": "raw"}
man["models"]["live_portrait_motion_extractor"] = {
    "file": "edit/live_portrait_motion_extractor.onnx", "inputs": {"input": "edit_lp_in256"},
    "outputs": {"motion_points": "edit_lp_me_ref"}, "main_output": "motion_points", "kind": "raw"}
ge = sess(os.path.join(EDIT, "live_portrait_generator.onnx"))
feeds = {"feature_volume": fv, "source": mp.astype(np.float32), "target": (mp + 0.02 * np.sign(ex)).astype(np.float32)}
ge.run(None, feeds)
t0 = time.perf_counter()
go = ge.run(None, feeds)[0]
dt = time.perf_counter() - t0
del ge
save("edit_lp_gen_ref", go)
man["models"]["live_portrait_generator"] = {
    "file": "edit/live_portrait_generator.onnx",
    "inputs": {"feature_volume": "edit_lp_fv", "source": "edit_lp_src", "target": "edit_lp_tgt"},
    "outputs": {"output": "edit_lp_gen_ref"}, "main_output": "output", "kind": "image", "post_mean": 0.0,
    "post_std": 1.0, "py_cpu_ms": round(dt * 1000, 1), "out_range": [float(go.min()), float(go.max())]}
# FRAN 1024² (direction = [âge source, âge cible] normalisés ; valeurs plausibles pour la mesure de temps)
x1024 = chw(1024)
save("edit_fran_in", x1024)
d = np.array([0.35, 0.25], np.float32)
save("edit_fran_dir", d)
fr = sess(os.path.join(EDIT, "fran.onnx"))
fr.run(None, {"target": x1024, "direction": d})
t0 = time.perf_counter()
fo = fr.run(None, {"target": x1024, "direction": d})[0]
dt = time.perf_counter() - t0
del fr
save("edit_fran_ref", fo)
man["models"]["fran"] = {"file": "edit/fran.onnx", "inputs": {"target": "edit_fran_in", "direction": "edit_fran_dir"},
                         "outputs": {"output": "edit_fran_ref"}, "main_output": "output", "kind": "raw",
                         "py_cpu_ms": round(dt * 1000, 1), "out_range": [float(fo.min()), float(fo.max())]}


# Mini-modèles GridSample (graphes d'un seul nœud écrits ici, rien de téléchargé)
def gs_model(path, opset, xshape, gshape):
    X = helper.make_tensor_value_info("X", TensorProto.FLOAT, xshape)
    G = helper.make_tensor_value_info("grid", TensorProto.FLOAT, gshape)
    Y = helper.make_tensor_value_info("Y", TensorProto.FLOAT, list(xshape[:2]) + list(gshape[1:-1]))
    node = helper.make_node("GridSample", ["X", "grid"], ["Y"], mode="linear" if opset >= 20 else "bilinear",
                            padding_mode="zeros", align_corners=0)
    g = helper.make_graph([node], "gs", [X, G], [Y])
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", opset)])
    m.ir_version = 9 if opset >= 20 else 8
    onnx.checker.check_model(m)
    onnx.save(m, path)


rng = np.random.default_rng(0)
for key, opset, xs, gsh in (("gridsample_4d_op16", 16, [1, 32, 64, 64], [1, 64, 64, 2]),
                            ("gridsample_5d_op20", 20, [1, 32, 16, 64, 64], [1, 16, 64, 64, 3])):
    p = os.path.join(OUTM, key + ".onnx")
    gs_model(p, opset, xs, gsh)
    X = rng.standard_normal(xs).astype(np.float32)
    Gd = (rng.random(gsh).astype(np.float32) * 2 - 1)
    save(f"{key}_X", X)
    save(f"{key}_grid", Gd)
    try:
        y = sess(p).run(None, {"X": X, "grid": Gd})[0]
        save(f"{key}_ref", y)
        ok = True
    except Exception as e:  # noqa: BLE001
        ok = str(e)[:200]
    man["models"][key] = {"file": "navigateur/" + key + ".onnx", "inputs": {"X": f"{key}_X", "grid": f"{key}_grid"},
                          "outputs": {"Y": f"{key}_ref"}, "main_output": "Y", "kind": "raw", "py_ok": ok}

with open(os.path.join(DATA, "manifest-edit.json"), "w") as fh:
    json.dump(man, fh, indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("py_cpu_ms", "out_range", "py_ok")}
                  for k, v in man["models"].items()}))
