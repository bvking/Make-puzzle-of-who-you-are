"""Banc CPU vs CoreML (macOS), un modèle par appel (lancé par bench_driver.py dans un sous-processus).

Usage : python -I bench_coreml.py prep            -> calcule les entrées réelles (npz) une fois
        python -I bench_coreml.py <modèle> [units...] -> une ligne JSON par configuration
Entrées réelles : portrait anonyme CC « brow-frown » (cible, p04) et identité « open-laugh » (source, p03),
portraits préparés par banc-rendu/render.mjs (ETUDES_ENTREES). Jamais p01 / p02.
Mesure le pur sess.run (pré/post-traitement exclus) : création de session (= compilation CoreML),
1er appel, médiane de NREP appels ; fidélité CoreML vs CPU sur les mêmes entrées.
Sorties : BANC_COREML_SORTIE, défaut <ETUDES_SORTIES>/banc-coreml (local). Jamais d'AzureExecutionProvider.
"""
import gc
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import numpy as np  # noqa: E402
import onnxruntime as ort  # noqa: E402
import chemins  # noqa: E402
import faceswap as fs  # noqa: E402

OUT = os.path.abspath(os.environ.get("BANC_COREML_SORTIE", os.path.join(chemins.SORTIES, "banc-coreml")))
NPZ = os.path.join(OUT, "inputs.npz")
NREP = int(os.environ.get("NREP", "5"))


def prep():
    os.makedirs(OUT, exist_ok=True)
    tgt = fs.load_image(chemins.portrait_prepare("brow-frown"))
    src = fs.load_image(chemins.portrait_prepare("open-laugh"))
    _, tk = fs.largest_face(tgt, "cpu")
    _, sk = fs.largest_face(src, "cpu")
    e = fs.embed(src, sk, fs.SWAP_ENCODER, provider="cpu")
    np.savez(NPZ, tgt=tgt, tk=tk, e=e)
    fs.release()
    print(json.dumps({"prep": os.path.relpath(NPZ)}))


def feeds(model, d):
    tgt, tk, e = d["tgt"], d["tk"], d["e"]
    spec = fs.MODELS[model]
    if model == "scrfd_10g":
        import cv2
        im = cv2.resize(tgt, (640, 640), interpolation=cv2.INTER_AREA)
        x = ((im[:, :, ::-1].astype(np.float32) - 127.5) / 128.0).transpose(2, 0, 1)[None]
        return {"input.1": np.ascontiguousarray(x)}
    if spec["kind"] == "encoder":
        crop, _ = fs.align(tgt, tk, 112, spec["template"])
        x = (crop[:, :, ::-1].astype(np.float32) / 127.5 - 1.0).transpose(2, 0, 1)[None]
        return {("input" if model == "arcface_w600k_r50" else "input.1"): np.ascontiguousarray(x)}
    if model == "crossface_ghost":
        return {"input": (e * fs.GHOST_RAW_NORM).astype(np.float32)[None]}
    if spec["kind"] == "swapper":
        crop, _ = fs.align(tgt, tk, spec["size"], spec["template"])
        x = ((crop[:, :, ::-1].astype(np.float32) / 255.0 - spec["mean"]) / spec["std"]).transpose(2, 0, 1)[None]
        src = fs.prepare_source(e, model, "cpu")  # ghost : convertisseur crossface sur CPU
        fs.release()
        return {"target": np.ascontiguousarray(x, np.float32), "source": src}
    if spec["kind"] == "enhancer":
        crop, _ = fs.align(tgt, tk, 512, spec["template"])
        x = ((crop[:, :, ::-1].astype(np.float32) / 255.0 - 0.5) / 0.5).transpose(2, 0, 1)[None]
        return {"input": np.ascontiguousarray(x, np.float32)}
    raise ValueError(model)


def make_session(model, cfg):
    so = ort.SessionOptions()
    so.log_severity_level = 1 if cfg != "cpu" else 3  # INFO : partition CoreML écrite sur stderr
    if cfg == "cpu":
        prov = ["CPUExecutionProvider"]
    else:  # « CPUAndGPU » / « ALL » / « CPUOnly » = format MLProgram ; préfixe « NN- » = ancien format NeuralNetwork
        fmt, units = ("NeuralNetwork", cfg[3:]) if cfg.startswith("NN-") else ("MLProgram", cfg)
        prov = [("CoreMLExecutionProvider", {"ModelFormat": fmt, "MLComputeUnits": units}),
                "CPUExecutionProvider"]
    return ort.InferenceSession(fs.model_path(model), so, providers=prov)


def fidelity(model, ref, outs):
    r = {}
    a, b = ref[0].astype(np.float64).ravel(), outs[0].astype(np.float64).ravel()
    r["ecart_rel_l2_sortie0"] = round(float(np.linalg.norm(a - b) / (np.linalg.norm(a) + 1e-12)), 5)
    r["ecart_max_abs_sortie0"] = round(float(np.abs(a - b).max()), 5)
    kind = fs.MODELS[model]["kind"]
    if kind == "encoder" or model == "crossface_ghost":
        r["cosinus_cpu_coreml"] = round(float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b))), 6)
    if kind in ("swapper", "enhancer"):
        t = fs.MODELS[model].get("type")
        scale = 255.0 if t == "inswapper" else 127.5  # sorties [0,1] (inswapper) ou [-1,1]
        r["mae_pixels_0_255"] = round(float(np.abs(a - b).mean() * scale), 3)
    if model == "scrfd_10g":
        r["ecart_max_scores"] = round(float(max(np.abs(ref[i] - outs[i]).max() for i in range(3))), 5)
    return r


def run(model, units):
    d = dict(np.load(NPZ))
    f = feeds(model, d)
    ref = None
    for cfg in ["cpu"] + units:
        row = {"modele": model, "config": cfg}
        try:
            t0 = time.perf_counter()
            sess = make_session(model, cfg)
            row["session_s"] = round(time.perf_counter() - t0, 3)
            row["providers"] = sess.get_providers()
            t0 = time.perf_counter()
            outs = sess.run(None, f)
            row["premier_appel_s"] = round(time.perf_counter() - t0, 4)
            ts = []
            for _ in range(NREP):
                t0 = time.perf_counter()
                sess.run(None, f)
                ts.append(time.perf_counter() - t0)
            row["mediane_s"] = round(statistics.median(ts), 4)
            row["min_s"] = round(min(ts), 4)
            if cfg == "cpu":
                ref = [o.copy() for o in outs]
            elif ref is not None:
                row.update(fidelity(model, ref, outs))
            del sess, outs
        except Exception as ex:  # noqa: BLE001 — on consigne l'échec et on continue
            row["erreur"] = (type(ex).__name__ + ": " + str(ex).split("\n")[0])[:400]
        gc.collect()
        print(json.dumps(row, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "prep":
        prep()
    else:
        run(sys.argv[1], sys.argv[2:] or ["CPUAndGPU"])
