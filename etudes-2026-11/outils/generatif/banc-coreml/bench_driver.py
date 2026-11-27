"""Pilote du banc CPU vs CoreML (macOS) : un sous-processus par modèle (isolation des plantages CoreML,
mémoire rendue entre modèles), délai maximal par modèle, attente si la mémoire est basse.

Usage : python -I bench_driver.py [modèles...]   (après « python -I bench_coreml.py prep »)
Variables : UNITS (défaut « CPUAndGPU,ALL » ; ajouter CPUOnly pour hyperswap_1b_256), TIMEOUT (s, défaut 240),
            NREP, BANC_COREML_SORTIE (défaut <ETUDES_SORTIES>/banc-coreml).
Sortie : <sortie>/timings-coreml.json + stderr-<modèle>.log (partition CoreML relevée dans les journaux).
"""
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import chemins  # noqa: E402

PY = sys.executable                      # même interpréteur (venv) que le pilote
BENCH = os.path.join(HERE, "bench_coreml.py")
OUT = os.path.abspath(os.environ.get("BANC_COREML_SORTIE", os.path.join(chemins.SORTIES, "banc-coreml")))
MODELS = sys.argv[1:] or ["scrfd_10g", "arcface_w600k_r50", "glintr100", "crossface_ghost",
                          "hyperswap_1b_256", "ghost_1_256", "inswapper_128_fp16", "gfpgan_1.4"]
UNITS = os.environ.get("UNITS", "CPUAndGPU,ALL").split(",")
TIMEOUT = int(os.environ.get("TIMEOUT", "240"))


def avail_mb():
    """Mémoire récupérable (vm_stat, macOS) ; l'infini si vm_stat est absent."""
    try:
        s = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
        pg = int(re.search(r"page size of (\d+)", s).group(1))
        get = lambda k: int(re.search(rf"{k}:\s+(\d+)", s).group(1))  # noqa: E731
        return (get("Pages free") + get("Pages inactive") + get("Pages speculative")) * pg / 2**20
    except (OSError, AttributeError):
        return float("inf")


os.makedirs(OUT, exist_ok=True)
res_path = os.path.join(OUT, "timings-coreml.json")
if os.path.exists(res_path):
    with open(res_path) as fh:
        results = json.load(fh)
else:
    results = {"lignes": []}
for m in MODELS:
    for _ in range(20):
        if avail_mb() > 2500:
            break
        print(f"mémoire basse ({avail_mb():.0f} Mo), attente 15 s", flush=True)
        time.sleep(15)
    load = os.getloadavg()
    err_path = os.path.join(OUT, f"stderr-{m}.log")
    log = open(err_path, "w")
    t0 = time.perf_counter()
    try:
        p = subprocess.run([PY, "-I", BENCH, m, *UNITS], stdout=subprocess.PIPE, stderr=log, text=True,
                           timeout=TIMEOUT)
        rc, out = p.returncode, p.stdout
    except subprocess.TimeoutExpired as ex:
        rc, out = "timeout", (ex.stdout or b"").decode() if isinstance(ex.stdout, bytes) else (ex.stdout or "")
    log.close()
    rows = [json.loads(line) for line in out.splitlines() if line.startswith("{")]
    with open(err_path) as fh:
        err = fh.read()
    parts = re.findall(r"number of partitions supported by CoreML: (\d+) number of nodes in the graph: (\d+) "
                       r"number of nodes supported by CoreML: (\d+)", err)
    for r in rows:
        r["charge_1min"] = round(load[0], 2)
    done = {r["config"] for r in rows}
    for u in ["cpu"] + UNITS:
        if u not in done:
            rows.append({"modele": m, "config": u, "erreur": f"processus interrompu (code {rc})"})
    if parts:
        for r in rows:
            if r["config"] != "cpu":
                r["partition_coreml"] = {"partitions": int(parts[0][0]), "noeuds_graphe": int(parts[0][1]),
                                         "noeuds_coreml": int(parts[0][2])}
    results["lignes"] = [x for x in results["lignes"] if x["modele"] != m] + rows
    with open(res_path, "w") as fh:
        json.dump(results, fh, indent=1, ensure_ascii=False)
    print(f"{m}: rc={rc} {time.perf_counter() - t0:.0f} s", flush=True)
    for r in rows:
        print("  ", json.dumps(r, ensure_ascii=False), flush=True)
