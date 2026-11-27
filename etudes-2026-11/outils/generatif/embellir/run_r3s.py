"""run_r3s.py — recette R3s (R3 « saturée » : gain de sourire géométrique + retouche peau à seuillage doux),
chaîne A → A′ → A″ → A‴ avec l'âge NOMINAL transporté (âge source − 5 ans par pas, sans ré-estimation).

Usage : python -I run_r3s.py [--sortie <dossier>] [--entrees <dossier>] [--cles brow-frown,closed-eyes,open-laugh]
                             [--age-declare open-laugh=45 --age-declare closed-eyes=41 ...]
                             [--fran-mode direct|differentiel]
Âge source de A :
  * --age-declare <clé>=<ans> (recommandé par la vérification : âge DÉCLARÉ par la personne) ;
  * sinon, comme dans l'étude : Δ FRAN repris du lot R3 (comps/<clé>_R3_0.npz de run_batch.py, même entrée, même
    âge estimé) s'il existe, ou recalculé ici avec l'âge estimé (FairFace + genderage, non fiable).
--fran-mode : « direct » (défaut, = l'étude, images reproductibles au pixel près) ou « differentiel »
  (A + FRAN(a→b) − FRAN(a→a) : la vérification a montré qu'il garde la texture de la peau — 1,03 / 0,99 / 0,97 de
  l'énergie fine contre 0,43 / 0,47 / 0,75 pour FRAN(a→a) en direct — pour le même rajeunissement).
Ce script garde la chaîne itérée de l'étude (A″ calculé depuis A′) ; la vérification conseille plutôt de calculer
chaque image clé depuis A, de s'arrêter à A″ et de ne pas dépasser −10 ans (voir ../README.md).
Sorties : <sortie>/out/<clé>/R3s_{1,2,3,double}.png, <sortie>/comps/<clé>_R3s_<n>.npz|.json, batch-log.jsonl.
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
import faceswap as fs  # noqa: E402
import chemins  # noqa: E402

ap = argparse.ArgumentParser(description="Recette R3s (étude Mode 2)")
ap.add_argument("--sortie", default=os.path.join(chemins.SORTIES, "embellir"))
ap.add_argument("--entrees", default=chemins.ENTREES)
ap.add_argument("--cles", default="brow-frown,closed-eyes,open-laugh")
ap.add_argument("--age-declare", action="append", default=[], metavar="CLE=ANS",
                help="âge déclaré de la personne du portrait <CLE> (répéter l'option par portrait)")
ap.add_argument("--fran-mode", choices=("direct", "differentiel"), default="direct",
                help="mode de FRAN : direct (étude) ou differentiel (conseillé par la vérification)")
args = ap.parse_args()
KEYS = [chemins.verifier_portrait(k) for k in args.cles.split(",") if k]
DECLARE = {}
for item in args.age_declare:
    k, _, v = item.partition("=")
    DECLARE[chemins.verifier_portrait(k)] = float(v)
    if DECLARE[k] < 21:
        raise SystemExit(f"refus : âge déclaré {DECLARE[k]:g} < 21 ans pour {k} (pas de rajeunissement de mineurs "
                         "ni de jeunes adultes)")
OUT = os.path.join(args.sortie, "out")
COMPS = os.path.join(args.sortie, "comps")
os.makedirs(COMPS, exist_ok=True)
LOG = os.path.join(OUT, "batch-log.jsonl")


def log(**kw):
    kw["heure"] = time.strftime("%H:%M:%S")
    os.makedirs(OUT, exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(json.dumps(kw, ensure_ascii=False) + "\n")
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def save(c, path):
    np.savez_compressed(path, age=c["age"].astype(np.float16), gfp=c["gfp"].astype(np.float16), Dx=c["Dx"],
                        Dy=c["Dy"], R=c["R"].astype(np.float16))
    meta = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in c.items()
            if k in ("recette", "p", "journal", "secondes", "age_source", "age_cible", "lp_sourire", "lp_sourcils",
                     "releve_commissures", "gain_sourire_geo")}
    meta["bs"] = c["bs"]
    with open(path.replace(".npz", ".json"), "w") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)


for key in KEYS:
    d = os.path.join(OUT, key)
    os.makedirs(d, exist_ok=True)
    pA = os.path.join(d, "A.png")
    A = cv2.imread(pA) if os.path.exists(pA) else fs.load_image(chemins.portrait_prepare(key, args.entrees))
    cv2.imwrite(pA, A)
    t = time.perf_counter()
    r3 = os.path.join(COMPS, f"{key}_R3_0.npz")
    if key not in DECLARE and args.fran_mode == "direct" and os.path.exists(r3):
        # comportement de l'étude : Δ FRAN repris du lot R3 (identique : même entrée, même âge estimé, mode direct)
        c = em.components(A, "R3s", params={"annees": 0})
        z = np.load(r3)
        with open(r3.replace(".npz", ".json")) as fh:
            m0 = json.load(fh)
        c["age"] = z["age"].astype(np.float32)
        c["p"]["annees"] = 5.0
        c["journal"] = [j for j in m0["journal"] if j.startswith("FRAN")] + ["(Δ FRAN repris du lot R3)"] + c["journal"]
        c["age_source"], c["age_cible"] = m0.get("age_source"), m0.get("age_cible")
    else:
        p1 = {"fran_mode": args.fran_mode}
        if key in DECLARE:
            p1["age_source_force"] = DECLARE[key]
        c = em.components(A, "R3s", params=p1)
        # l'étude stockait Δ FRAN en float16 (npz) avant de le réappliquer : même arrondi, mêmes pixels
        c["age"] = c["age"].astype(np.float16).astype(np.float32)
    age_source = c.get("age_source")
    save(c, os.path.join(COMPS, f"{key}_R3s_0.npz"))
    log(cle=key, recette="R3s", pas=1, journal=c["journal"], age_declare=DECLARE.get(key),
        releve=c.get("releve_commissures"), gain_geo=c.get("gain_sourire_geo"), secondes=round(time.perf_counter() - t, 1))
    y = em.compose(A, c, 1.0)
    cv2.imwrite(os.path.join(d, "R3s_1.png"), y)
    cv2.imwrite(os.path.join(d, "R3s_double.png"), em.compose(A, c, 2.0))
    x = y
    for n in (2, 3):
        t = time.perf_counter()
        age_nom = float(age_source) - 5.0 * (n - 1)  # âge nominal transporté (pas de ré-estimation instable)
        c = em.components(x, "R3s", params={"age_source_force": age_nom, "fran_mode": args.fran_mode})
        save(c, os.path.join(COMPS, f"{key}_R3s_{n - 1}.npz"))
        y = em.compose(x, c, 1.0)
        cv2.imwrite(os.path.join(d, f"R3s_{n}.png"), y)
        log(cle=key, recette="R3s", pas=n, journal=c["journal"], releve=c.get("releve_commissures"),
            gain_geo=c.get("gain_sourire_geo"), age_source=c.get("age_source"), age_cible=c.get("age_cible"),
            secondes=round(time.perf_counter() - t, 1))
        x = y
    em.release()
log(fin_r3s=True)
