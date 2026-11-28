#!/usr/bin/env python3
"""Cartes de préparation par portrait (spec §4.7.3), pour p03, p04 et p05 seulement.

Usage (hors de TouchDesigner, avec le venv qui a numpy, opencv, Pillow et mediapipe) :

    python -I preparer_cartes.py \
        --crops  <dossier contenant crop-<clé>.png, recadrages 768² de l'import web V20> \
        --data   <projet>/morphing_td/data \
        --modele <projet>/morphing_td/models/selfie_multiclass_256x256.tflite \
        [--cles open-laugh brow-frown closed-eyes] [--sans-reconciliation]

Sortie : <data>/prep/<clé>/ (dossier ignoré par Git : ces cartes viennent de visages) :
    alpha.png        768², gris 16 bits, valeur = alpha8 × 257 (alpha8 = détourage V20, 0..255)
    distance.exr     768², OpenEXR demi-flottant (16 bits, couche R) : distance signée au contour
                     alpha = 0,5, en pixels, négative dans la tête, bornée à ±256 (spec §4.7.3 et §5.5).
                     L'encodage 16 bits entier du prototype « silhouette » (±256 px linéaire dans un
                     PNG) est mesuré mais pas écrit : son pas de 0,0078 px donne jusqu'à 0,64 niveau
                     d'écart sur l'alpha reconstruit (> 0,5 demandé) ; le demi-flottant donne 0,016.
    couleurs.png     768², RVB 8 bits : couleur exacte du recadrage là où alpha > 0, couleur
                     prolongée par push-pull ailleurs (à partir des seuls pixels alpha = 255)
    cheveux.png      768², gris 16 bits, confiance de la classe 1 (cheveux) × 65535
    accessoires.png  768², gris 16 bits, confiance de la classe 5 (accessoires) × 65535
    bande_basse.png  256², RVB 16 bits, bande basse OKLab du prototype « fondu » (flou gaussien
                     masqué par l'ovale, sigma = 0,09 × distance interoculaire, calculé à 256 px),
                     R = L × 65535, V = (a + 0,5) × 65535, B = (b + 0,5) × 65535
    manifeste.json   tailles, encodages, SHA-256 des fichiers, du modèle et des entrées, mesures
et <data>/prep/manifeste.json (index des clés et du modèle).

Règles de détourage : celles de la V20 (portrait-matte.mjs, prepareWhitePortrait de
v15-multiview.html), portées à l'identique : classes 1 + 3 + 5 ≥ 0,45, calotte anatomique
orientée selon l'axe yeux–menton, ovale toujours opaque, composantes connexes au visage,
validation 35 % / 98 %, adoucissement intérieur chamfer de 2 px, composition sur blanc.

Vérification : la composition sur blanc doit redonner le portrait préparé publié
(data/prepared-<clé>.png), qui est l'image d'extrémité exacte. Rien ne garantit que l'inférence
MediaPipe native (Python, XNNPACK) reproduise au bit près celle du navigateur (WASM) ; mesuré le
28/11/2026 avec mediapipe 1.2.3 : 0 pixel différent sur p03, p04 et p05. Si des pixels du bord
diffèrent (autre machine, autre version), ils sont « réconciliés » par défaut : on y choisit,
parmi les valeurs que l'adoucissement V20 peut produire, l'alpha qui redonne exactement le pixel
publié, au plus près de l'alpha recalculé. Les deux mesures (avant et après) vont au manifeste.

Le script refuse toute autre clé que open-laugh (p03), brow-frown (p04) et closed-eyes (p05) :
closed-mouth et teeth-smile (p01, p02) ne sont jamais ouverts. Il n'écrit que dans <data>/prep
et n'envoie rien sur le réseau. Le résultat est déterministe (aucune date dans les fichiers).
"""
import argparse
import hashlib
import json
import math
import os
import struct
import sys
import time

import cv2
import numpy as np

AUTORISEES = {"open-laugh": "p03", "brow-frown": "p04", "closed-eyes": "p05"}
IDS = {v: k for k, v in AUTORISEES.items()}
INTERDITES = {"closed-mouth", "teeth-smile", "p01", "p02"}
TAILLE = 768
RAYON_ADOUCI = 2               # featherPx de la V20 (réglable de 1 à 3, 2 par défaut)
SEUIL_PREMIER_PLAN = 0.45      # somme des confiances des classes 1, 3 et 5
CLASSES_TETE = (1, 3, 5)
PLAGE_DISTANCE = 256.0         # SILHOUETTE_DISTANCE_RANGE du prototype « silhouette »
TAILLE_BANDE = 256             # LOW_BAND_SIZE du prototype « fondu »
SIGMA_IOD = 0.09               # BAND_SIGMA_IOD
DECALAGE_AB = 0.5              # a et b OKLab stockés + 0,5
MODELE_URL = ("https://storage.googleapis.com/mediapipe-models/image_segmenter/"
              "selfie_multiclass_256x256/float32/1/selfie_multiclass_256x256.tflite")


# -- Utilitaires ----------------------------------------------------------------------------

def sha256_fichier(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def uint8_clamped(x):
    """Conversion Uint8ClampedArray de JavaScript : arrondi au pair le plus proche, borné."""
    x = np.asarray(x, dtype=np.float64)
    return np.clip(np.rint(np.nan_to_num(x, nan=0.0)), 0, 255).astype(np.uint8)


def math_round(x):
    """Math.round de JavaScript : au plus proche, les demis vers +infini."""
    x = np.asarray(x, dtype=np.float64)
    f = np.floor(x)
    return f + (x - f >= 0.5)


def lire_png(chemin):
    im = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit("Lecture impossible : " + chemin)
    if im.ndim == 3 and im.shape[2] == 4:
        return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    if im.ndim == 3 and im.shape[2] == 3:
        return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    return im


def ecrire_png(chemin, tableau):
    a = np.ascontiguousarray(tableau)
    if a.ndim == 3 and a.shape[2] == 3:
        a = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
    if not cv2.imwrite(chemin, a, [cv2.IMWRITE_PNG_COMPRESSION, 9]):
        raise SystemExit("Écriture impossible : " + chemin)


def _attribut_exr(nom, type_, valeur):
    return nom.encode() + b"\0" + type_.encode() + b"\0" + struct.pack("<i", len(valeur)) + valeur


def ecrire_exr_demi(chemin, tableau):
    """OpenEXR minimal : une couche « R » en demi-flottant, sans compression, lignes de haut en bas.

    (opencv-python n'a pas d'écrivain EXR ; ce format est lu par le Movie File In TOP.)"""
    a = np.ascontiguousarray(tableau, dtype="<f2")
    h, w = a.shape
    canaux = b"R\0" + struct.pack("<iB3xii", 1, 0, 1, 1) + b"\0"      # HALF, non linéaire, 1:1
    fenetre = struct.pack("<iiii", 0, 0, w - 1, h - 1)
    entete = (struct.pack("<ii", 20000630, 2)
              + _attribut_exr("channels", "chlist", canaux)
              + _attribut_exr("compression", "compression", b"\0")
              + _attribut_exr("dataWindow", "box2i", fenetre)
              + _attribut_exr("displayWindow", "box2i", fenetre)
              + _attribut_exr("lineOrder", "lineOrder", b"\0")
              + _attribut_exr("pixelAspectRatio", "float", struct.pack("<f", 1.0))
              + _attribut_exr("screenWindowCenter", "v2f", struct.pack("<ff", 0.0, 0.0))
              + _attribut_exr("screenWindowWidth", "float", struct.pack("<f", 1.0))
              + b"\0")
    taille_ligne = w * 2
    debut = len(entete) + 8 * h
    offsets = struct.pack("<%dQ" % h, *[debut + y * (8 + taille_ligne) for y in range(h)])
    with open(chemin, "wb") as f:
        f.write(entete + offsets)
        for y in range(h):
            f.write(struct.pack("<ii", y, taille_ligne) + a[y].tobytes())


def lire_exr_demi(chemin):
    """Relit un fichier écrit par ecrire_exr_demi (vérification)."""
    with open(chemin, "rb") as f:
        data = f.read()
    if struct.unpack_from("<ii", data, 0) != (20000630, 2):
        raise SystemExit("EXR inattendu : " + chemin)
    i = 8
    attributs = {}
    while data[i] != 0:
        j = data.index(b"\0", i)
        nom = data[i:j].decode()
        k = data.index(b"\0", j + 1)
        n = struct.unpack_from("<i", data, k + 1)[0]
        attributs[nom] = data[k + 5:k + 5 + n]
        i = k + 5 + n
    x0, y0, x1, y1 = struct.unpack("<iiii", attributs["dataWindow"])
    w, h = x1 - x0 + 1, y1 - y0 + 1
    offsets = struct.unpack_from("<%dQ" % h, data, i + 1)
    res = np.empty((h, w), dtype=np.float16)
    for y, o in enumerate(offsets):
        yy, n = struct.unpack_from("<ii", data, o)
        res[yy] = np.frombuffer(data, dtype="<f2", count=w, offset=o + 8)
    return res


# -- Détourage V20 (portrait-matte.mjs) -------------------------------------------------------

def masque_polygone_matte(points, largeur, hauteur):
    """polygonMask de portrait-matte.mjs : centres de pixels, fin de segment exclue (ceil)."""
    res = np.zeros((hauteur, largeur), dtype=np.uint8)
    ys = [p[1] for p in points]
    y0 = min(max(math.floor(min(ys)), 0), hauteur)
    y1 = min(max(math.ceil(max(ys)), 0), hauteur)
    n = len(points)
    for y in range(y0, y1):
        sy = y + 0.5
        croisements = []
        for i in range(n):
            px, py = points[i]
            qx, qy = points[(i + 1) % n]
            if (py > sy) != (qy > sy):
                croisements.append(px + (sy - py) * (qx - px) / (qy - py))
        croisements.sort()
        for i in range(0, len(croisements) - 1, 2):
            xa = min(max(math.ceil(croisements[i] - 0.5), 0), largeur)
            xb = min(max(math.ceil(croisements[i + 1] - 0.5), 0), largeur)
            res[y, xa:xb] = 1
    return res


def masque_polygone_bandes(points, largeur, hauteur):
    """polygonMask de texture-bands.mjs : centres de pixels, bornes incluses (floor)."""
    res = np.zeros((hauteur, largeur), dtype=np.float32)
    n = len(points)
    for y in range(hauteur):
        py_ = y + 0.5
        croisements = []
        j = n - 1
        for i in range(n):
            ax, ay = points[j]
            bx, by = points[i]
            if (ay > py_) != (by > py_):
                croisements.append(ax + (py_ - ay) * (bx - ax) / (by - ay))
            j = i
        croisements.sort()
        for k in range(0, len(croisements) - 1, 2):
            xa = max(0, math.ceil(croisements[k] - 0.5))
            xb = min(largeur - 1, math.floor(croisements[k + 1] - 0.5))
            if xb >= xa:
                res[y, xa:xb + 1] = 1
    return res


def axe_bas(pts):
    """headRingBasis de la V20 : axe vers le bas, perpendiculaire à la ligne des yeux, côté menton."""
    def moyenne(ids):
        sx = sy = 0.0
        for i in ids:
            sx = sx + pts[i][0] / len(ids)
            sy = sy + pts[i][1] / len(ids)
        return (sx, sy)
    yeux = sorted([moyenne([33, 133]), moyenne([362, 263])], key=lambda p: p[0])
    longueur = max(1.0, math.hypot(yeux[1][0] - yeux[0][0], yeux[1][1] - yeux[0][1]))
    hx, hy = (yeux[1][0] - yeux[0][0]) / longueur, (yeux[1][1] - yeux[0][1]) / longueur
    bx, by = -hy, hx
    menton = pts[152]
    mx, my = (yeux[0][0] + yeux[1][0]) / 2, (yeux[0][1] + yeux[1][1]) / 2
    if (menton[0] - mx) * bx + (menton[1] - my) * by < 0:
        bx, by = -bx, -by
    return (bx, by)


def calotte_anatomique(ovale, bas):
    """anatomicalHeadCap : facteur 1,12 + 0,68·haut^1,4 + 0,18·côté^1,7 − 0,10·bas^1,3 (1,02–1,82)."""
    longueur = math.hypot(bas[0], bas[1])
    dx_, dy_ = bas[0] / longueur, bas[1] / longueur
    cx = cy = 0.0
    for p in ovale:
        cx = cx + p[0] / len(ovale)
        cy = cy + p[1] / len(ovale)
    res = []
    for p in ovale:
        dx, dy = p[0] - cx, p[1] - cy
        rayon = max(1e-6, math.hypot(dx, dy))
        signe = (dx * dx_ + dy * dy_) / rayon
        haut, dessous = max(0.0, -signe), max(0.0, signe)
        cote = math.sqrt(max(0.0, 1 - signe * signe))
        echelle = min(max(1.12 + .68 * haut ** 1.4 + .18 * cote ** 1.7 - .10 * dessous ** 1.3, 1.02), 1.82)
        res.append((cx + dx * echelle, cy + dy * echelle))
    return res


def chamfer_plafonne(masque, rayon):
    """Distance chamfer (1, √2) de featherInward, plafonnée à rayon + 1, en float32 comme la V20.

    Bord de l'image = fond à distance 1 (équivalent d'une marge d'un pixel de fond). Les deux
    passes de la V20 donnent la distance chamfer exacte ; on l'obtient ici par relaxation."""
    plafond = np.float32(rayon + 1)
    diag = np.float32(math.sqrt(2.0))
    m = np.pad(masque.astype(bool), 1, constant_values=False)
    d = np.where(m, plafond, np.float32(0)).astype(np.float32)
    voisins = [(-1, 0, np.float32(1)), (1, 0, np.float32(1)), (0, -1, np.float32(1)), (0, 1, np.float32(1)),
               (-1, -1, diag), (-1, 1, diag), (1, -1, diag), (1, 1, diag)]
    for _ in range(int(rayon) + 2):
        nouveau = d.copy()
        for dy, dx, w in voisins:
            decale = np.full_like(d, np.inf)
            ys = slice(max(dy, 0), d.shape[0] + min(dy, 0))
            xs = slice(max(dx, 0), d.shape[1] + min(dx, 0))
            yd = slice(max(-dy, 0), d.shape[0] + min(-dy, 0))
            xd = slice(max(-dx, 0), d.shape[1] + min(-dx, 0))
            decale[yd, xd] = d[ys, xs]
            cand = (decale.astype(np.float64) + np.float64(w)).astype(np.float32)
            nouveau = np.where(m, np.minimum(nouveau, cand), nouveau)
        if np.array_equal(nouveau, d):
            break
        d = nouveau
    return d[1:-1, 1:-1]


def alpha_adouci(masque, rayon):
    """featherInward : alpha = 255·smoothstep((d − 0,5)/rayon), conversion Uint8ClampedArray."""
    d = chamfer_plafonne(masque, rayon).astype(np.float64)
    t = np.where(masque > 0, np.clip((d - .5) / rayon, 0, 1), 0.0)
    return uint8_clamped(255 * t * t * (3 - 2 * t))


def valeurs_alpha_possibles(rayon):
    """Valeurs que featherInward peut produire (chamfer < rayon + 0,5 : 1, √2, 2, 1 + √2…)."""
    diag = np.float32(math.sqrt(2.0))
    d = {np.float32(1), diag, np.float32(2), np.float32(np.float64(diag) + 1), np.float32(3)}
    d |= {np.float32(np.float64(diag) + np.float64(diag)), np.float32(np.float64(diag) + 2)}
    vals = {0, 255}
    for v in d:
        t = min(max((float(v) - .5) / rayon, 0), 1)
        vals.add(int(uint8_clamped(255 * t * t * (3 - 2 * t))))
    return sorted(vals)


def composer_sur_blanc(rgba, alpha):
    """compositePortraitOnWhite : 255 + (c − 255)·(alpha/255·A/255), Uint8ClampedArray."""
    op = (alpha.astype(np.float64) / 255) * rgba[..., 3].astype(np.float64) / 255
    rgb = 255 + (rgba[..., :3].astype(np.float64) - 255) * op[..., None]
    sortie = np.empty_like(rgba)
    sortie[..., :3] = uint8_clamped(rgb)
    sortie[..., 3] = 255
    return sortie


def detourage_v20(rgba, pts, ovale_ids, confiances):
    """createPortraitMatte (avec segmentation) : alpha 8 bits, méthode, mesures."""
    ovale = [tuple(pts[i][:2]) for i in ovale_ids]
    visage = masque_polygone_matte(ovale, TAILLE, TAILLE)
    n_visage = int(visage.sum())
    calotte = masque_polygone_matte(calotte_anatomique(ovale, axe_bas(pts)), TAILLE, TAILLE)
    # Échantillonneur V20 : masques à la taille de l'image (768), donc valeur au pixel.
    tete = np.zeros((TAILLE, TAILLE), dtype=np.float64)
    for c in CLASSES_TETE:
        tete = tete + confiances[c].astype(np.float64)
    tete = np.clip(tete, 0, 1)
    premier_plan = tete >= SEUIL_PREMIER_PLAN
    candidat = ((visage > 0) | ((calotte > 0) & premier_plan)).astype(np.uint8)
    votes_visage = int((premier_plan & (visage > 0)).sum())
    votes_image = int(premier_plan.sum())
    mesures = {"partOvaleEnPremierPlan": round(votes_visage / n_visage, 6),
               "partImageEnPremierPlan": round(votes_image / visage.size, 6)}
    if votes_visage / n_visage >= .35 and votes_image / visage.size < .98:
        # faceConnected : composantes 8-connexes du candidat qui touchent l'ovale.
        n, etiquettes = cv2.connectedComponents(candidat, connectivity=8)
        gardees = np.unique(etiquettes[visage > 0])
        masque = np.isin(etiquettes, gardees[gardees > 0]).astype(np.uint8)
        methode, avertissement = "head-segmentation", ""
    else:
        masque = visage
        methode = "face-oval-fallback"
        avertissement = "Détourage approximatif : segmentation incohérente, contour du visage utilisé."
    alpha = alpha_adouci(masque, RAYON_ADOUCI)
    mesures["couverture"] = round(float(masque.sum()) / masque.size, 6)
    return alpha, methode, avertissement, mesures


def reconcilier(rgba, alpha, publie, rayon):
    """Là où la composition diffère du portrait publié, cherche l'alpha que la V20 peut produire
    et qui redonne le pixel publié, au plus près de l'alpha recalculé (sinon : n'importe quel alpha)."""
    compose = composer_sur_blanc(rgba, alpha)
    faux = np.argwhere((compose[..., :3] != publie[..., :3]).any(-1))
    alpha2 = alpha.copy()
    permises = np.array(valeurs_alpha_possibles(rayon), dtype=np.float64)
    toutes = np.arange(256, dtype=np.float64)
    restants = 0
    for y, x in faux:
        c = rgba[y, x, :3].astype(np.float64)
        a = float(rgba[y, x, 3])
        cible = publie[y, x, :3]
        trouve = None
        for jeu in (permises, toutes):
            op = (jeu / 255) * a / 255
            rgb = uint8_clamped(255 + (c[None, :] - 255) * op[:, None])
            ok = (rgb == cible[None, :]).all(-1)
            if ok.any():
                cand = jeu[ok]
                trouve = int(cand[np.argmin(np.abs(cand - float(alpha[y, x])))])
                break
        if trouve is None:
            restants += 1
        else:
            alpha2[y, x] = trouve
    return alpha2, len(faux), restants


# -- Distance signée (prototype « silhouette », matteSignedDistance) --------------------------

def distance_carree_exacte(traits):
    """Carré exact de la distance euclidienne de chaque centre de pixel au trait le plus proche."""
    h, w = traits.shape
    loin = 10 ** 6
    g = np.full((h, w), loin, dtype=np.int64)
    g[0] = np.where(traits[0], 0, loin)
    for y in range(1, h):
        g[y] = np.where(traits[y], 0, np.minimum(g[y - 1] + 1, loin))
    for y in range(h - 2, -1, -1):
        g[y] = np.minimum(g[y], g[y + 1] + 1)
    g2 = g * g
    xs = np.arange(w, dtype=np.int64)
    dx2 = (xs[:, None] - xs[None, :]) ** 2           # [x, x']
    res = np.empty((h, w), dtype=np.int64)
    pas = 16
    for y0 in range(0, h, pas):
        bloc = g2[y0:y0 + pas]                        # [b, x']
        res[y0:y0 + pas] = (dx2[None, :, :] + bloc[:, None, :]).min(axis=2)
    return res


def distance_signee(alpha, rayon):
    """Distance au contour alpha = 0,5 (négative dedans) ; inverse l'adoucissement de la V20."""
    h, w = alpha.shape
    demi = rayon / 2
    tete = alpha > 0
    fond = np.ones((h + 2, w + 2), dtype=bool)
    fond[1:-1, 1:-1] = ~tete
    dedans = distance_carree_exacte(fond)[1:-1, 1:-1].astype(np.float64)
    dehors = distance_carree_exacte(tete).astype(np.float64)
    a = alpha.astype(np.float64)
    d = np.where(a == 0, demi - .5 + np.sqrt(dehors),
                 np.where(a < 255, rayon * np.sin(np.arcsin(np.clip(1 - 2 * a / 255, -1, 1)) / 3),
                          np.minimum(-demi, demi + .5 - np.sqrt(dedans))))
    return d.astype(np.float32)


def encoder_distance(d):
    v = math_round(np.clip((d.astype(np.float64) / PLAGE_DISTANCE + 1) / 2, 0, 1) * 65535)
    return v.astype(np.uint16)


def decoder_distance(v):
    return (v.astype(np.float64) / 65535 * 2 - 1) * PLAGE_DISTANCE


def alpha_depuis_distance(d, rayon):
    demi = rayon / 2
    t = np.clip((-d + demi) / (2 * demi), 0, 1)
    return 255 * t * t * (3 - 2 * t)


# -- Couleurs prolongées (prototype « silhouette », extendPortraitColors) ---------------------

def couleurs_prolongees(rgba, alpha):
    h, w = alpha.shape
    connu = ((alpha == 255) & (rgba[..., 3] == 255)).astype(np.float32)
    couleur = (rgba[..., :3].astype(np.float64) * connu[..., None]).astype(np.float32)
    niveaux = [(connu, couleur)]
    poids, coul = connu, couleur
    while poids.shape[0] > 1 or poids.shape[1] > 1:
        hh, ww = poids.shape
        nh, nw = (hh + 1) // 2, (ww + 1) // 2
        pp = np.zeros((nh * 2, nw * 2), dtype=np.float64)
        cc = np.zeros((nh * 2, nw * 2, 3), dtype=np.float64)
        pp[:hh, :ww] = poids
        cc[:hh, :ww] = coul
        s = ((pp[0::2, 0::2] + pp[0::2, 1::2]) + pp[1::2, 0::2]) + pp[1::2, 1::2]
        r = ((cc[0::2, 0::2] + cc[0::2, 1::2]) + cc[1::2, 0::2]) + cc[1::2, 1::2]
        sat = np.minimum(1.0, s)
        echelle = np.where(s > 0, sat / np.where(s > 0, s, 1), 0.0)
        poids = sat.astype(np.float32)
        coul = (r * echelle[..., None]).astype(np.float32)
        niveaux.append((poids, coul))
    p_haut, c_haut = niveaux[-1]
    if p_haut[0, 0] > 0:
        rempli = (c_haut.astype(np.float64) / np.float64(p_haut[0, 0])).astype(np.float32)
    else:
        rempli = np.full((1, 1, 3), 255, dtype=np.float32)
    for l in range(len(niveaux) - 2, -1, -1):
        p_l, c_l = niveaux[l]
        hh, ww = p_l.shape
        uh, uw = rempli.shape[:2]
        uy = np.clip((np.arange(hh) + .5) / 2 - .5, 0, uh - 1)
        y0 = np.floor(uy).astype(np.int64)
        y1 = np.minimum(uh - 1, y0 + 1)
        fy = (uy - y0)[:, None, None]
        ux = np.clip((np.arange(ww) + .5) / 2 - .5, 0, uw - 1)
        x0 = np.floor(ux).astype(np.int64)
        x1 = np.minimum(uw - 1, x0 + 1)
        fx = (ux - x0)[None, :, None]
        f = rempli.astype(np.float64)
        f00, f01 = f[y0][:, x0], f[y0][:, x1]
        f10, f11 = f[y1][:, x0], f[y1][:, x1]
        echant = (1 - fy) * ((1 - fx) * f00 + fx * f01) + fy * ((1 - fx) * f10 + fx * f11)
        manque = (1 - p_l.astype(np.float64))[..., None]
        rempli = (c_l.astype(np.float64) + manque * echant).astype(np.float32)
    sortie = np.where((alpha > 0)[..., None], rgba[..., :3], uint8_clamped(rempli))
    return sortie.astype(np.uint8)


# -- Bande basse OKLab (prototype « fondu », lowBandPixels) -----------------------------------

def vers_lineaire(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb_vers_oklab(rgb):
    lr, lg, lb = (vers_lineaire(rgb[..., i]) for i in range(3))
    l_ = np.cbrt(.4122214708 * lr + .5363325363 * lg + .0514459929 * lb)
    m_ = np.cbrt(.2119034982 * lr + .6806995451 * lg + .1073969566 * lb)
    s_ = np.cbrt(.0883024619 * lr + .2817188376 * lg + .6299787005 * lb)
    return np.stack([.2104542553 * l_ + .7936177850 * m_ - .0040720468 * s_,
                     1.9779984951 * l_ - 2.4285922050 * m_ + .4505937099 * s_,
                     .0259040371 * l_ + .7827717662 * m_ - .8086757660 * s_], axis=-1)


def flou_boite(source, rayon):
    """boxBlur de texture-bands.mjs : sommes glissantes en double, stockage float32, bords bornés."""
    h, w = source.shape
    diam = rayon * 2 + 1
    src = source.astype(np.float32)
    inter = np.empty_like(src)
    s = np.zeros(h, dtype=np.float64)
    for x in range(-rayon, rayon + 1):
        s = s + src[:, min(w - 1, max(0, x))].astype(np.float64)
    for x in range(w):
        inter[:, x] = (s / diam).astype(np.float32)
        s = s + (src[:, min(w - 1, x + rayon + 1)].astype(np.float64) - src[:, max(0, x - rayon)].astype(np.float64))
    sortie = np.empty_like(src)
    s = np.zeros(w, dtype=np.float64)
    for y in range(-rayon, rayon + 1):
        s = s + inter[min(h - 1, max(0, y))].astype(np.float64)
    for y in range(h):
        sortie[y] = (s / diam).astype(np.float32)
        s = s + (inter[min(h - 1, y + rayon + 1)].astype(np.float64) - inter[max(0, y - rayon)].astype(np.float64))
    return sortie


def bande_basse_oklab(prepare_rgba, pts, ovale_ids):
    """Bande basse d'une photo : flou gaussien masqué (3 boîtes) de l'OKLab dans l'ovale, à 256 px."""
    n = TAILLE_BANDE
    # Réduction 768 → 256 : moyenne exacte des blocs 3 × 3 (le prototype utilisait le
    # rééchantillonnage « high » du navigateur, non reproductible hors de Chrome).
    rgb = prepare_rgba[..., :3].astype(np.float64).reshape(n, 3, n, 3, 3).mean(axis=(1, 3))
    rgb8 = uint8_clamped(rgb)
    lab = srgb_vers_oklab(rgb8.astype(np.float64) / 255)
    propre = lab.astype(np.float32)
    p = [(pts[i][0] / TAILLE * n, pts[i][1] / TAILLE * n) for i in range(len(pts))]
    masque = masque_polygone_bandes([p[i] for i in ovale_ids], n, n)

    def centre(i, j):
        return ((p[i][0] + p[j][0]) / 2, (p[i][1] + p[j][1]) / 2)
    g, d = centre(33, 133), centre(362, 263)
    iod = math.hypot(d[0] - g[0], d[1] - g[1])
    sigma = SIGMA_IOD * iod
    rayon = max(1, round((math.sqrt(4 * sigma * sigma + 1) - 1) / 2))
    canaux = [(lab[..., c] * masque).astype(np.float32) for c in range(3)] + [masque.astype(np.float32)]
    for i in range(4):
        for _ in range(3):
            canaux[i] = flou_boite(canaux[i], rayon)
    poids = canaux[3].astype(np.float64)
    dedans = (masque > 0) & (poids > 1e-3)
    sortie = np.empty((n, n, 3), dtype=np.float64)
    for c in range(3):
        sortie[..., c] = np.where(dedans, canaux[c].astype(np.float64) / np.where(dedans, poids, 1),
                                  propre[..., c].astype(np.float64))
    enc = np.empty((n, n, 3), dtype=np.uint16)
    enc[..., 0] = math_round(np.clip(sortie[..., 0], 0, 1) * 65535)
    enc[..., 1] = math_round(np.clip(sortie[..., 1] + DECALAGE_AB, 0, 1) * 65535)
    enc[..., 2] = math_round(np.clip(sortie[..., 2] + DECALAGE_AB, 0, 1) * 65535)
    info = {"iodPx256": round(iod, 6), "sigmaPx256": round(sigma, 6), "rayonBoite": int(rayon),
            "passes": 3, "pixelsOvale": int(masque.sum())}
    return enc, info


# -- Segmentation MediaPipe -------------------------------------------------------------------

def segmenter(modele, rgb):
    import mediapipe as mp
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import vision
    opts = vision.ImageSegmenterOptions(
        base_options=mpp.BaseOptions(model_asset_path=modele),
        running_mode=vision.RunningMode.IMAGE,
        output_category_mask=False, output_confidence_masks=True)
    with vision.ImageSegmenter.create_from_options(opts) as seg:
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
        masques = [np.array(m.numpy_view()[..., 0], dtype=np.float32, copy=True) for m in r.confidence_masks]
    if len(masques) != 6 or any(m.shape != (TAILLE, TAILLE) for m in masques):
        raise SystemExit("Sortie du segmenteur inattendue : %r" % [m.shape for m in masques])
    return masques, mp.__version__


# -- Programme --------------------------------------------------------------------------------

def psnr(a, b):
    """PSNR en dB sur 8 bits, arrondi ; « inf » (texte, JSON valide) si les images sont identiques."""
    mse = float(((a.astype(np.float64) - b.astype(np.float64)) ** 2).mean())
    return "inf" if mse == 0 else round(10 * math.log10(255 * 255 / mse), 3)


def cle_autorisee(c):
    c = c.strip()
    if c in INTERDITES:
        raise SystemExit("Clé refusée (personnalité politique, spec §8.1) : %r" % c)
    if c in IDS:
        c = IDS[c]
    if c not in AUTORISEES:
        raise SystemExit("Clé inconnue ou non autorisée : %r (autorisées : %s)" % (c, ", ".join(AUTORISEES)))
    return c


def preparer(cle, args, topo, reperes, modele_sha, rapport):
    t0 = time.time()
    crop_chemin = os.path.join(args.crops, "crop-%s.png" % cle)
    publie_chemin = os.path.join(args.data, "prepared-%s.png" % cle)
    rgba = lire_png(crop_chemin)
    publie = lire_png(publie_chemin)
    if rgba.shape != (TAILLE, TAILLE, 4) or publie.shape != (TAILLE, TAILLE, 4):
        raise SystemExit("Tailles inattendues pour %s : %r %r" % (cle, rgba.shape, publie.shape))
    pts = [tuple(p) for p in reperes["portraits"][cle]["landmarks"]]
    ovale_ids = topo["faceOval"]
    masques, version_mp = segmenter(args.modele, rgba[..., :3])
    t_seg = time.time() - t0

    alpha_brut, methode, avert, mesures_matte = detourage_v20(rgba, pts, ovale_ids, masques)
    compose_brut = composer_sur_blanc(rgba, alpha_brut)
    diff_brut = np.abs(compose_brut[..., :3].astype(np.int16) - publie[..., :3].astype(np.int16))
    verif = {
        "brut": {"psnrDb": psnr(compose_brut[..., :3], publie[..., :3]),
                 "ecartMax": int(diff_brut.max()),
                 "pixelsDifferents": int((diff_brut.max(-1) > 0).sum())},
    }
    alpha = alpha_brut
    if not args.sans_reconciliation:
        alpha, n_faux, n_restants = reconcilier(rgba, alpha_brut, publie, RAYON_ADOUCI)
        verif["reconciliation"] = {"pixelsExamines": int(n_faux), "alphaModifies": int((alpha != alpha_brut).sum()),
                                   "irreconciliables": int(n_restants)}
    compose = composer_sur_blanc(rgba, alpha)
    diff = np.abs(compose[..., :3].astype(np.int16) - publie[..., :3].astype(np.int16))
    verif["final"] = {"psnrDb": psnr(compose[..., :3], publie[..., :3]),
                      "ecartMax": int(diff.max()), "pixelsDifferents": int((diff.max(-1) > 0).sum())}
    hors_jeu = sorted(set(np.unique(alpha).tolist()) - set(valeurs_alpha_possibles(RAYON_ADOUCI)))
    verif["alphaHorsValeursV20"] = int(np.isin(alpha, hors_jeu).sum()) if hors_jeu else 0

    d = distance_signee(alpha, RAYON_ADOUCI)
    d_enc = encoder_distance(d)
    d_demi = np.clip(d, -PLAGE_DISTANCE, PLAGE_DISTANCE).astype(np.float16)
    verif["distance"] = {"distanceMinPx": round(float(d.min()), 3), "distanceMaxPx": round(float(d.max()), 3)}
    for nom, dec in (("float32", d.astype(np.float64)), ("png16", decoder_distance(d_enc)),
                     ("exrDemi", d_demi.astype(np.float64))):
        a_rec = alpha_depuis_distance(dec, RAYON_ADOUCI)
        verif["distance"][nom] = {"alphaReconstruitEcartMax": round(float(np.abs(a_rec - alpha).max()), 4),
                                  "alphaReconstruitArrondiExact": bool((uint8_clamped(a_rec) == alpha).all())}

    ext = couleurs_prolongees(rgba, alpha)
    rgba_ext = np.concatenate([ext, np.full((TAILLE, TAILLE, 1), 255, np.uint8)], axis=-1)
    recompose = composer_sur_blanc(rgba_ext, alpha)
    verif["couleursSurBlancEgalPublie"] = bool((recompose[..., :3] == publie[..., :3]).all())

    bande, info_bande = bande_basse_oklab(publie, pts, ovale_ids)

    def q16(c):
        return math_round(np.clip(c.astype(np.float64), 0, 1) * 65535).astype(np.uint16)

    dossier = os.path.join(args.dest, cle)
    os.makedirs(dossier, exist_ok=True)
    fichiers = {
        "alpha": ("alpha.png", (alpha.astype(np.uint16) * 257), [TAILLE, TAILLE], "gris16",
                  "alpha8 = v / 257 (exact) ; alpha = v / 65535"),
        "couleurs": ("couleurs.png", ext, [TAILLE, TAILLE], "rvb8",
                     "sRGB 8 bits ; exact là où alpha > 0, push-pull ailleurs"),
        "cheveux": ("cheveux.png", q16(masques[1]), [TAILLE, TAILLE], "gris16",
                    "confiance classe 1 = v / 65535 (sortie MediaPipe à 768²)"),
        "accessoires": ("accessoires.png", q16(masques[5]), [TAILLE, TAILLE], "gris16",
                        "confiance classe 5 = v / 65535 (sortie MediaPipe à 768²)"),
        "bande_basse": ("bande_basse.png", bande, [TAILLE_BANDE, TAILLE_BANDE], "rvb16",
                        "OKLab : L = R / 65535 ; a = V / 65535 − 0,5 ; b = B / 65535 − 0,5"),
    }
    fichiers["distance"] = ("distance.exr", d_demi, [TAILLE, TAILLE], "demi16",
                            "OpenEXR, couche R en demi-flottant : d en pixels directement, bornée à ±256 ; "
                            "négative dans la tête ; contour alpha = 0,5 à d = 0 ; alpha = smoothstep(−1, 1, −d) "
                            "(adoucissement 2 px)")
    sortie = {}
    for nom, (fic, tab, taille, fmt, enc) in fichiers.items():
        chemin = os.path.join(dossier, fic)
        if fic.endswith(".exr"):
            ecrire_exr_demi(chemin, tab)
            relu = lire_exr_demi(chemin)
        else:
            ecrire_png(chemin, tab)
            relu = lire_png(chemin)
        if relu.dtype != tab.dtype or relu.shape != tab.shape or not np.array_equal(relu, tab):
            raise SystemExit("Relecture différente pour %s/%s" % (cle, fic))
        sortie[nom] = {"fichier": fic, "taille": taille, "format": fmt, "encodage": enc,
                       "sha256": sha256_fichier(chemin)}

    manifeste = {
        "format": "morphing-td-prep-v1",
        "cle": cle, "id": AUTORISEES[cle],
        "espace": "image 768² du portrait préparé ; rangée 0 du PNG = HAUT de l'image (y vers le bas) ; "
                  "dans une texture TouchDesigner, rangée 0 = bas (v = 1 − y/768)",
        "entrees": {
            "recadrage": {"fichier": os.path.basename(crop_chemin), "sha256": sha256_fichier(crop_chemin)},
            "portraitPublie": {"fichier": os.path.basename(publie_chemin), "sha256": sha256_fichier(publie_chemin)},
            "reperes": {"fichier": "landmarks.json", "sha256": sha256_fichier(os.path.join(args.data, "landmarks.json"))},
            "topologie": {"fichier": "topology.json", "sha256": sha256_fichier(os.path.join(args.data, "topology.json"))},
        },
        "modele": {"nom": "selfie_multiclass_256x256 (float32/1)", "url": MODELE_URL, "sha256": modele_sha,
                   "execution": "mediapipe %s (Python, CPU, mode IMAGE, masques de confiance)" % version_mp},
        "detourage": {"regles": "V20 portrait-matte.mjs : classes 1+3+5 ≥ 0,45, calotte anatomique, ovale opaque, "
                                "8-connexité au visage, validation 35 % / 98 %, adoucissement chamfer 2 px",
                      "methode": methode, "avertissement": avert, "adoucissementPx": RAYON_ADOUCI,
                      "reconciliation": not args.sans_reconciliation, **mesures_matte},
        "verification": verif,
        "bandeBasse": {"source": "portrait préparé publié, réduit à 256² par moyenne 3 × 3", "sigmaIod": SIGMA_IOD,
                       **info_bande},
        "cartes": sortie,
    }
    with open(os.path.join(dossier, "manifeste.json"), "w", encoding="utf-8") as f:
        json.dump(manifeste, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    rapport.append("%s (%s) : %s ; brut %s dB, max %d, %d px ≠ ; réconcilié %s ; final max %d ; "
                   "distance → alpha max %.3f ; couleurs sur blanc = publié : %s ; σ bande %.2f px (boîte %d) ; "
                   "segmentation %.1f s, total %.1f s"
                   % (cle, AUTORISEES[cle], methode, verif["brut"]["psnrDb"], verif["brut"]["ecartMax"],
                      verif["brut"]["pixelsDifferents"], verif.get("reconciliation"), verif["final"]["ecartMax"],
                      verif["distance"]["exrDemi"]["alphaReconstruitEcartMax"], verif["couleursSurBlancEgalPublie"],
                      info_bande["sigmaPx256"], info_bande["rayonBoite"], t_seg, time.time() - t0))
    return manifeste


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--crops", required=True, help="dossier des recadrages crop-<clé>.png (768², import V20)")
    ap.add_argument("--data", required=True, help="morphing_td/data (portraits publiés, repères, topologie)")
    ap.add_argument("--modele", required=True, help="selfie_multiclass_256x256.tflite officiel")
    ap.add_argument("--dest", default=None, help="dossier de sortie (défaut : <data>/prep)")
    ap.add_argument("--cles", nargs="+", default=list(AUTORISEES), help="open-laugh brow-frown closed-eyes (ou p03 p04 p05)")
    ap.add_argument("--sans-reconciliation", action="store_true", help="garder l'alpha recalculé tel quel")
    args = ap.parse_args()
    cles = [cle_autorisee(c) for c in args.cles]
    args.dest = args.dest or os.path.join(args.data, "prep")
    modele_sha = sha256_fichier(args.modele)

    with open(os.path.join(args.data, "landmarks.json"), encoding="utf-8") as f:
        texte = f.read()
    reperes = json.loads(texte)
    if reperes.get("coordinateSystem", {}).get("name") != "prepared-768-pixels":
        raise SystemExit("landmarks.json : système de coordonnées inattendu")
    presentes = set(reperes["portraits"]) & INTERDITES
    if presentes or any(k in texte for k in ("closed-mouth", "teeth-smile")):
        raise SystemExit("landmarks.json contient une clé interdite")
    with open(os.path.join(args.data, "topology.json"), encoding="utf-8") as f:
        topo = json.load(f)
    if len(topo["faceOval"]) != 36:
        raise SystemExit("topology.json : ovale inattendu")

    os.makedirs(args.dest, exist_ok=True)
    rapport, index = [], {}
    for cle in cles:
        m = preparer(cle, args, topo, reperes, modele_sha, rapport)
        index[cle] = {"id": m["id"], "manifeste": cle + "/manifeste.json",
                      "sha256": sha256_fichier(os.path.join(args.dest, cle, "manifeste.json"))}
    chemin_index = os.path.join(args.dest, "manifeste.json")
    ancien = {}
    if os.path.exists(chemin_index):
        with open(chemin_index, encoding="utf-8") as f:
            ancien = json.load(f).get("portraits", {})
    ancien.update(index)
    ancien = {k: v for k, v in ancien.items() if k in AUTORISEES}
    with open(chemin_index, "w", encoding="utf-8") as f:
        json.dump({"format": "morphing-td-prep-index-v1", "script": "scripts/prep/preparer_cartes.py",
                   "modele": {"url": MODELE_URL, "sha256": modele_sha}, "portraits": dict(sorted(ancien.items()))},
                  f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    for nom in os.listdir(args.dest):
        if any(k in nom for k in INTERDITES):
            raise SystemExit("Donnée interdite présente dans %s : %s" % (args.dest, nom))
    print("\n".join(rapport))
    print("OK")


if __name__ == "__main__":
    sys.exit(main())
