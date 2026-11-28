#!/usr/bin/env python3
"""Prépare les données de test autorisées (p03, p04, p05) pour le projet TouchDesigner.

Usage (hors de TouchDesigner, avec un Python qui a numpy et Pillow) :

    python -I preparer_donnees_test.py \
        --inputs   <dossier contenant prepared-<clé>.png et landmarks.json> \
        --internet <dossier qa/internet-five du dépôt V20> \
        --dest     <projet>/morphing_td/data

Règles appliquées (spec §8.1) :
- seules les clés open-laugh (p03), brow-frown (p04) et closed-eyes (p05) sont copiées ;
  closed-mouth et teeth-smile (p01, p02 : personnalités politiques) sont refusées ;
- chaque PNG est copié octet pour octet et son SHA-256 est vérifié contre la copie ;
- les repères sont convertis en pixels de l'image préparée 768² (voir landmarks.json).

Le script n'écrit que dans --dest. Il n'envoie rien sur le réseau.
"""
import argparse
import hashlib
import json
import os
import shutil

import numpy as np
from PIL import Image

AUTORISEES = {  # clé -> identifiant du banc
    "open-laugh": "p03",
    "brow-frown": "p04",
    "closed-eyes": "p05",
}
INTERDITES = {"closed-mouth", "teeth-smile"}
TAILLE = 768

# Listes d'indices du moteur V20 (full-face-morph.mjs) et de l'annexe A de la spécification.
MOUTH_UPPER = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]
MOUTH_LOWER = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]
EYE_UPPER = [[33, 246, 161, 160, 159, 158, 157, 173, 133], [362, 398, 384, 385, 386, 387, 388, 466, 263]]
EYE_LOWER = [[33, 7, 163, 144, 145, 153, 154, 155, 133], [362, 382, 381, 380, 374, 373, 390, 249, 263]]
OUTER_LIPS = [61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91]
BROWS = [[70, 63, 105, 66, 107, 55, 65, 52, 53, 46], [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]]
NOSE_CONTROLS = [168, 6, 197, 195, 5, 4, 1, 2, 98, 327]
NOSE_REGION = [168, 6, 197, 195, 5, 4, 1, 2, 98, 97, 64, 45, 220, 129, 358, 327, 326, 294, 275, 440]
CHEEKS = [50, 101, 205, 206, 207, 187, 123, 280, 330, 425, 426, 427, 411, 352]
PROCRUSTES_INDICES = [4, 6, 10, 33, 54, 67, 117, 119, 121, 127, 129, 132, 133, 136, 143, 147, 198, 205,
                      263, 284, 297, 346, 348, 350, 356, 358, 361, 362, 365, 372, 376, 420, 425]
PROCRUSTES_WEIGHTS = [0.0709099, 0.0321001, 0.00844655, 0.0587242, 0.00766708, 0.00907806, 0.00979194,
                      0.0145654, 0.0185914, 0.00519799, 0.120625, 0.00556002, 0.0532862, 0.0668905,
                      0.0148165, 0.0142628, 0.0254622, 0.0472523, 0.0587242, 0.00766708, 0.00907806,
                      0.00979194, 0.0145654, 0.0185914, 0.00519799, 0.120625, 0.00556002, 0.0532862,
                      0.0668905, 0.0148165, 0.0142628, 0.0254622, 0.0472523]


def sha256(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--internet", required=True)
    ap.add_argument("--dest", required=True)
    args = ap.parse_args()
    os.makedirs(args.dest, exist_ok=True)

    source = json.load(open(os.path.join(args.inputs, "landmarks.json"), encoding="utf-8"))
    if source.get("coordinateSystem") != "canonical-square-768-normalized":
        raise SystemExit("Système de coordonnées inattendu : %r" % source.get("coordinateSystem"))
    detected = json.load(open(os.path.join(args.internet, "detected-landmarks.json"), encoding="utf-8"))
    manifest = json.load(open(os.path.join(args.internet, "manifest.json"), encoding="utf-8"))
    meta = {e["id"]: e for e in manifest["portraits"] if e["id"] in AUTORISEES}
    frozen = {e["id"]: e for e in detected["portraits"] if e["id"] in AUTORISEES}

    portraits = {}
    rapport = []
    for cle, pid in AUTORISEES.items():
        assert cle not in INTERDITES
        src_png = os.path.join(args.inputs, "prepared-%s.png" % cle)
        dst_png = os.path.join(args.dest, "prepared-%s.png" % cle)
        shutil.copyfile(src_png, dst_png)
        empreinte = sha256(dst_png)
        if empreinte != sha256(src_png):
            raise SystemExit("Copie corrompue : " + cle)
        im = Image.open(dst_png)
        if im.size != (TAILLE, TAILLE):
            raise SystemExit("Taille inattendue pour %s : %r" % (cle, im.size))

        entree = source["portraits"][cle]
        lm = np.asarray(entree["landmarks"], dtype=np.float64)
        if lm.shape != (478, 3):
            raise SystemExit("Repères inattendus pour %s : %r" % (cle, lm.shape))
        # Écart avec les repères figés du dépôt (même détection, même carré canonique).
        fz = np.asarray([[p["x"], p["y"], p.get("z", 0.0)] if isinstance(p, dict) else p
                         for p in frozen[cle]["landmarks"]], dtype=np.float64)
        ecart_px = float(np.abs(fz[:, :2] - lm[:, :2]).max() * TAILLE)
        px = lm * TAILLE  # multiplication exacte : la division par 768 redonne la valeur source
        portraits[cle] = {
            "id": pid,
            "image": os.path.basename(dst_png),
            "imageSha256": empreinte,
            "imageSize": [TAILLE, TAILLE],
            "landmarks": px.tolist(),
            "headRing": entree.get("headRing"),
            "blendshapes": entree.get("blendshapes"),
        }
        oeil_g = px[[33, 133], 0].mean()
        oeil_d = px[[362, 263], 0].mean()
        rapport.append("%s (%s) : sha256 %s…, écart avec repères figés du dépôt %.6f px, "
                       "x(33/133)=%.1f x(362/263)=%.1f x(468)=%.1f x(473)=%.1f"
                       % (cle, pid, empreinte[:12], ecart_px, oeil_g, oeil_d, px[468, 0], px[473, 0]))

    landmarks = {
        "format": "morphing-td-landmarks-v1",
        "coordinateSystem": {
            "name": "prepared-768-pixels",
            "imageSize": [TAILLE, TAILLE],
            "origin": "coin haut-gauche de l'image préparée (bord du pixel)",
            "x": "pixels, vers la droite ; la colonne i couvre [i, i+1), son centre est i + 0,5",
            "y": "pixels, vers le bas (convention image) ; dans une texture TouchDesigner, v = 1 - y/768",
            "z": "profondeur relative MediaPipe × 768 (même échelle que x) ; négatif = vers la caméra",
            "headRing": "anneau de tête de l'application V20 (36 points, pixels, même convention, issu du détourage)",
            "conversion": "x_px = x_norm × 768 exactement ; x_norm = x_px / 768 redonne la valeur source",
        },
        "provenance": {
            "source": "export de l'application web V20 (import photo, détection CPU IMAGE, MediaPipe 0.10.35, "
                      "face_landmarker float16), identique aux repères figés qa/internet-five/detected-landmarks.json",
            "blendshapes": "52 scores issus du même import ; le worker du jalon J0 les recalculera",
            "credits": "voir ATTRIBUTION.md",
        },
        "portraits": portraits,
    }
    with open(os.path.join(args.dest, "landmarks.json"), "w", encoding="utf-8") as f:
        json.dump(landmarks, f, ensure_ascii=False, separators=(",", ":"))

    topo_src = json.load(open(os.path.join(args.internet, "mediapipe-topology.json"), encoding="utf-8"))
    triangles = topo_src["triangles"]
    if len(triangles) != 852 or len(topo_src["faceOval"]) != 36:
        raise SystemExit("Topologie inattendue")
    # Bobinage : signe de l'aire dans le repère image (y vers le bas) sur le portrait le plus frontal (p04).
    p04 = np.asarray(portraits["brow-frown"]["landmarks"])[:, :2]
    tri = np.asarray(triangles)
    a, b, c = p04[tri[:, 0]], p04[tri[:, 1]], p04[tri[:, 2]]
    aire = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    topologie = {
        "format": "morphing-td-topology-v1",
        "numLandmarks": 478,
        "source": {k: topo_src[k] for k in ("package", "packageVersion", "author", "license",
                                            "sourceRepository", "modification")},
        "license": "Apache-2.0 pour les constantes MediaPipe (voir mediapipe-LICENSE.txt)",
        "triangles": triangles,
        "trianglesNote": "852 triangles de peau de la tessellation MediaPipe, bobinage d'origine conservé. "
                         "Sur p04 (repère image, y vers le bas) : %d aires positives, %d négatives."
                         % (int((aire > 0).sum()), int((aire < 0).sum())),
        "faceOval": topo_src["faceOval"],
        "mouthInnerUpper": MOUTH_UPPER,
        "mouthInnerLower": MOUTH_LOWER,
        "outerLips": OUTER_LIPS,
        "eyeUpper": EYE_UPPER,
        "eyeLower": EYE_LOWER,
        "eyeCorners": [[33, 133], [362, 263]],
        "eyelidPairs": [[159, 145], [158, 153], [386, 374], [387, 373]],
        "irisCenters": [468, 473],
        "irisRings": [[469, 470, 471, 472], [474, 475, 476, 477]],
        "brows": BROWS,
        "noseControls": NOSE_CONTROLS,
        "noseRegion": NOSE_REGION,
        "cheeks": CHEEKS,
        "keyPoints": {"noseTip": 1, "chin": 152, "forehead": 10, "cheeks": [234, 454],
                      "mouthCorners": [61, 291], "innerLips": [13, 14], "lowerLip": 17,
                      "noseBridge": [168, 6, 197, 195]},
        "procrustesBase": {
            "indices": PROCRUSTES_INDICES,
            "weights": PROCRUSTES_WEIGHTS,
            "status": "recopié de l'annexe A ; à vérifier contre geometry_pipeline_metadata_landmarks officiel",
        },
        "frame": {
            "size": TAILLE,
            "headRingPoints": 36,
            "outerRingFraction": 0.55,
            "chain": "ovale (36) -> anneau de tête (36) -> anneau extérieur (55 % vers le bord) -> bord fixe du cadre (36)",
        },
        "conventions": {
            "eyeSides": "33/133, paupières EYE_*[0] et iris 468 (469-472) = œil droit du sujet, à GAUCHE de l'image ; "
                        "362/263 et iris 473 (474-477) = œil gauche du sujet, à droite de l'image "
                        "(vérifié en x sur p03, p04 et p05)",
        },
    }
    with open(os.path.join(args.dest, "topology.json"), "w", encoding="utf-8") as f:
        json.dump(topologie, f, ensure_ascii=False, indent=1)
    shutil.copyfile(os.path.join(args.internet, "mediapipe-LICENSE.txt"),
                    os.path.join(args.dest, "mediapipe-LICENSE.txt"))

    for k in INTERDITES:
        for nom in os.listdir(args.dest):
            if k in nom:
                raise SystemExit("Donnée interdite présente : " + nom)
    with open(os.path.join(args.dest, "landmarks.json"), encoding="utf-8") as f:
        texte = f.read()
    for k in INTERDITES:
        if k in texte:
            raise SystemExit("Clé interdite dans landmarks.json : " + k)
    print("\n".join(rapport))
    print("aires positives/négatives p04 :", int((aire > 0).sum()), int((aire < 0).sum()))
    print("OK")


if __name__ == "__main__":
    main()
