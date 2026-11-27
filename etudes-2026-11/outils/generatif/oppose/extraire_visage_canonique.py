"""extraire_visage_canonique.py — modèle canonique du visage MediaPipe (468 sommets, en cm) lu dans face_landmarker.task.

Le bundle officiel ``face_landmarker.task`` (float16/1, Apache-2.0, le même que celui de l'application) est une
archive zip qui contient ``geometry_pipeline_metadata_landmarks.binarypb`` (protobuf GeometryPipelineMetadata :
maillage canonique + pondérations de Procrustes). Ce script le décode avec un mini-analyseur du format filaire
protobuf (aucune dépendance, aucun code téléchargé exécuté) et écrit un JSON :
``{"vertices": 468×3 (cm), "uvs": 468×2, "triangles": [...], "procrustes": [...], "units", "source"}``.

Provenance : MediaPipe ne documente pas la population dont ce visage « canonique » est tiré ; ce n'est PAS un visage
moyen vérifié (voir ../README.md, « visage opposé »).

Usage : python -I extraire_visage_canonique.py [--task <face_landmarker.task>] [--sortie <json>]
Défauts : <FACESWAP_MODELS>/edit/face_landmarker.task → <FACESWAP_MODELS>/derives/canonical_face_model.json
"""
import argparse
import hashlib
import json
import os
import struct
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from commun import CANON, LANDMARKER, LANDMARKER_SHA  # noqa: E402


def varint(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7f) << s
        s += 7
        if not c & 0x80:
            return r, i


def fields(b):
    i = 0
    while i < len(b):
        key, i = varint(b, i)
        f, w = key >> 3, key & 7
        if w == 0:
            v, i = varint(b, i)
        elif w == 1:
            v = b[i:i + 8]
            i += 8
        elif w == 2:
            n, i = varint(b, i)
            v = b[i:i + n]
            i += n
        elif w == 5:
            v = b[i:i + 4]
            i += 4
        else:
            raise ValueError("type filaire protobuf inattendu : %d" % w)
        yield f, w, v


def extraire(task):
    data = zipfile.ZipFile(task).read("geometry_pipeline_metadata_landmarks.binarypb")
    meta = {"canonical_mesh": None, "procrustes": [], "input_source": None}
    for f, w, v in fields(data):
        if f == 1:
            mesh = {"vertex_type": 0, "primitive_type": 0, "vb": [], "ib": []}
            for g, ww, vv in fields(v):
                if g == 1:
                    mesh["vertex_type"] = vv
                elif g == 2:
                    mesh["primitive_type"] = vv
                elif g == 3:
                    if ww == 2:
                        mesh["vb"] += list(struct.unpack("<%df" % (len(vv) // 4), vv))
                    else:
                        mesh["vb"].append(struct.unpack("<f", vv)[0])
                elif g == 4:
                    if ww == 2:
                        j = 0
                        while j < len(vv):
                            x, j = varint(vv, j)
                            mesh["ib"].append(x)
                    else:
                        mesh["ib"].append(vv)
            meta["canonical_mesh"] = mesh
        elif f == 2:
            ref = {"landmark_id": 0, "weight": 0.0}
            for g, ww, vv in fields(v):
                if g == 1:
                    ref["landmark_id"] = vv
                elif g == 2:
                    ref["weight"] = struct.unpack("<f", vv)[0]
            meta["procrustes"].append(ref)
        elif f == 3:
            meta["input_source"] = v
    m = meta["canonical_mesh"]
    nv = len(m["vb"]) // 5          # sommets : x, y, z (cm) + u, v
    verts = [m["vb"][k * 5:k * 5 + 3] for k in range(nv)]
    uvs = [m["vb"][k * 5 + 3:k * 5 + 5] for k in range(nv)]
    tris = [m["ib"][k:k + 3] for k in range(0, len(m["ib"]), 3)]
    return {"vertices": verts, "uvs": uvs, "triangles": tris, "procrustes": meta["procrustes"],
            "units": "cm (MediaPipe canonical face model)",
            "source": "face_landmarker.task float16/1 geometry_pipeline_metadata_landmarks.binarypb"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--task", default=LANDMARKER)
    ap.add_argument("--sortie", default=CANON)
    a = ap.parse_args()
    with open(a.task, "rb") as fh:
        h = hashlib.sha256(fh.read()).hexdigest()
    if h != LANDMARKER_SHA:
        print(f"attention : SHA-256 {h} différent de celui de l'étude ({LANDMARKER_SHA})", file=sys.stderr)
    out = extraire(a.task)
    os.makedirs(os.path.dirname(os.path.abspath(a.sortie)), exist_ok=True)
    with open(a.sortie, "w") as fh:
        json.dump(out, fh)
    print(f"{len(out['vertices'])} sommets, {len(out['triangles'])} triangles, "
          f"{len(out['procrustes'])} poids de Procrustes → {os.path.relpath(a.sortie)}")
