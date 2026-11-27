"""run_batch.py — chaînes A → A′ → A″ (→ A‴) pour R1, R2, R3 sur les trois portraits anonymes (p03, p04, p05).

Usage : python -I run_batch.py [--sortie <dossier>] [--entrees <dossier>] [--cles brow-frown,closed-eyes,open-laugh]
Défauts : --sortie = <ETUDES_SORTIES>/embellir, --entrees = <ETUDES_ENTREES> (portraits préparés du banc de rendu).
Sorties : <sortie>/out/<clé>/{A,R1_n,R2_n,R3_n,*_double}.png, <sortie>/comps/<clé>_<recette>_<n>.npz|.json,
          <sortie>/out/batch-log.jsonl
Âge : estimé (FairFace + genderage) comme dans l'étude — non fiable ; la recette conseillée R3s (run_r3s.py)
accepte un âge déclaré.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import cv2  # noqa: E402
import embellir as em  # noqa: E402  (ajoute ../lib au chemin d'import)
import faceswap as fs  # noqa: E402
import chemins  # noqa: E402

ap = argparse.ArgumentParser(description="Chaînes d'embellissement R1/R2/R3 (étude Mode 2)")
ap.add_argument("--sortie", default=os.path.join(chemins.SORTIES, "embellir"))
ap.add_argument("--entrees", default=chemins.ENTREES)
ap.add_argument("--cles", default="brow-frown,closed-eyes,open-laugh")
args = ap.parse_args()
KEYS = [chemins.verifier_portrait(k) for k in args.cles.split(",") if k]
OUT = os.path.join(args.sortie, "out")
COMPS = os.path.join(args.sortie, "comps")
os.makedirs(OUT, exist_ok=True)
os.makedirs(COMPS, exist_ok=True)
LOG = os.path.join(OUT, "batch-log.jsonl")
DEPTH = {"R1": 2, "R2": 4, "R3": 3}


def log(**kw):
    kw["heure"] = time.strftime("%H:%M:%S")
    with open(LOG, "a") as fh:
        fh.write(json.dumps(kw, ensure_ascii=False) + "\n")
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def save_comps(c, path):
    np.savez_compressed(path, age=c["age"].astype(np.float16), gfp=c["gfp"].astype(np.float16),
                        Dx=c["Dx"], Dy=c["Dy"], R=c["R"].astype(np.float16))
    meta = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in c.items()
            if k in ("recette", "p", "journal", "secondes", "age_source", "age_cible", "lp_sourire", "lp_sourcils")}
    meta["bs"] = c["bs"]
    with open(path.replace(".npz", ".json"), "w") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)


for key in KEYS:
    d = os.path.join(OUT, key)
    os.makedirs(d, exist_ok=True)
    A = fs.load_image(chemins.portrait_prepare(key, args.entrees))
    cv2.imwrite(os.path.join(d, "A.png"), A)
    # ---- R2 (classique, rapide) : chaîne jusqu'à A⁗ + double force
    x = A
    for n in range(1, DEPTH["R2"] + 1):
        t = time.perf_counter()
        c = em.components(x, "R2")
        y = em.compose(x, c, 1.0)
        cv2.imwrite(os.path.join(d, f"R2_{n}.png"), y)
        if n == 1:
            cv2.imwrite(os.path.join(d, "R2_double.png"), em.compose(x, c, 2.0))
            save_comps(c, os.path.join(COMPS, f"{key}_R2_0.npz"))
        log(cle=key, recette="R2", pas=n, secondes=round(time.perf_counter() - t, 1))
        x = y
    # ---- R1 / R3 : composantes génératives partagées sur A
    t = time.perf_counter()
    c1 = em.components(A, "R1")
    save_comps(c1, os.path.join(COMPS, f"{key}_R1_0.npz"))
    c3 = dict(c1)
    c3["recette"] = "R3"
    c3["p"] = dict(em.DEFAULTS["R3"])
    c3["gfp"] = np.zeros_like(c1["gfp"])
    c3["journal"] = [j for j in c1["journal"] if not j.startswith("GFPGAN")]
    save_comps(c3, os.path.join(COMPS, f"{key}_R3_0.npz"))
    log(cle=key, etape="composantes A", journal=c1["journal"], secondes=round(time.perf_counter() - t, 1),
        age_source=c1.get("age_source"), age_cible=c1.get("age_cible"))
    for rec, c0 in (("R1", c1), ("R3", c3)):
        y = em.compose(A, c0, 1.0)
        cv2.imwrite(os.path.join(d, f"{rec}_1.png"), y)
        cv2.imwrite(os.path.join(d, f"{rec}_double.png"), em.compose(A, c0, 2.0))
        x = y
        for n in range(2, DEPTH[rec] + 1):
            t = time.perf_counter()
            c = em.components(x, rec)
            save_comps(c, os.path.join(COMPS, f"{key}_{rec}_{n - 1}.npz"))
            y = em.compose(x, c, 1.0)
            cv2.imwrite(os.path.join(d, f"{rec}_{n}.png"), y)
            log(cle=key, recette=rec, pas=n, journal=c["journal"], secondes=round(time.perf_counter() - t, 1),
                age_source=c.get("age_source"), age_cible=c.get("age_cible"))
            x = y
    em.release()
log(fin=True)
