"""expression_contraire.py — « visage opposé » : expression contraire de A (rang 1 de la vérification adverse) et,
en option, « contraire d'état » = expression contraire + âge miroir (rang 2), la personne restant la même.

Expression contraire : paires antagonistes (FACS) appliquées par LivePortrait, intensité 0 → 1 (progression) :
  rire (p03)            → bouche fermée + coins tombants + yeux un peu plus ouverts
  sourcils froncés (p04) → sourire + sourcils relevés
  yeux fermés (p05)     → yeux ouverts + sourire + sourcils un peu relevés
(paramètres choisis à la main pendant l'étude, un jeu par portrait ; --parametres permet d'en essayer d'autres).
Contraire d'état (--age-declare <clé>=<ans>) : puis FRAN différentiel vers l'« âge miroir » autour de 45 ans,
calculé UNIQUEMENT depuis l'âge DÉCLARÉ (aucune estimation automatique) : cible = 90 − âge, bornée à [25 ; 70] ans
et à ±20 ans de l'âge déclaré ; refus sous 18 ans (adultes seulement).

Mesures (JSON) : cosinus glintr100 vers A, teint robuste du bas du visage (teint.py), expression (blendshapes
MediaPipe), écart moyen entre pas successifs (progressivité) et raccord à t = 0 (A réel vs intensité 0).
Résultats de l'étude (p03, p04, p05) : identité gardée (glintr100 0,78 à 0,90), 1,2 à 2,2 niveaux d'écart par pas,
teint stable (≤ 2,2 ΔE00 sur le bas du visage). Limites relevées : tristesse inaccessible (p03 reste souriant),
expressions mêlées, flou et accessoires dégradés en 768², raccord à t = 0 à fondre ; ni l'identité ni les cheveux ne
changent. Contraire d'état : effet fort, même personne (cos 0,70 à 0,80), mais vieillir quelqu'un comme « opposé »
pose une question d'âgisme et se confond avec A′ du Mode 2 pour un visage déjà âgé.

Portraits : p03, p04, p05 seulement (anonymes, licences CC) ; p01 / p02 refusés. Images de sortie LOCALES.
Usage : python -I expression_contraire.py [--cles open-laugh,brow-frown,closed-eyes]
          [--intensites 0,0.2,0.4,0.6,0.8,1] [--age-declare open-laugh=45 ...]
          [--parametres '{"brow-frown": {"smile": 1.0, "brow": 1.0}}'] [--sortie <dossier>]
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
from commun import (fs, chemins, CODE, OUT, load_A, landmarks, kps5, emb_glint, mp_measure, expr_summary,  # noqa: E402
                    mae, jdump)
import edition as ed  # noqa: E402
from teint import skin_stats, compare  # noqa: E402

PARAMS = {
    "open-laugh": dict(lip_open=-1.0, smile=-1.0, eye_open=0.5),
    "brow-frown": dict(smile=1.0, brow=1.0),
    "closed-eyes": dict(eye_open=1.0, smile=1.0, brow=0.5),
}
CLES_LP = {"smile", "brow", "eye_open", "lip_open", "pout", "grim"}
AGE_MIN, AGE_PLANCHER, AGE_PLAFOND, ECART_MAX = 18.0, 25.0, 70.0, 20.0


def age_miroir(age):
    """Âge cible du « contraire d'état » à partir de l'âge DÉCLARÉ (règles de la vérification adverse)."""
    if age < AGE_MIN:
        raise SystemExit(f"refus : âge déclaré {age:g} < {AGE_MIN:g} ans (adultes seulement)")
    cible = float(np.clip(90.0 - age, AGE_PLANCHER, AGE_PLAFOND))
    return float(np.clip(cible, age - ECART_MAX, age + ECART_MAX))


def main():
    ap = argparse.ArgumentParser(description="Expression contraire / contraire d'état (étude « visage opposé »)")
    ap.add_argument("--cles", default="open-laugh,brow-frown,closed-eyes")
    ap.add_argument("--intensites", default="0,0.2,0.4,0.6,0.8,1")
    ap.add_argument("--age-declare", action="append", default=[], metavar="CLE=ANS")
    ap.add_argument("--parametres", default=None, help="JSON {clé: {smile, brow, eye_open, lip_open, pout, grim}}")
    ap.add_argument("--sortie", default=os.path.join(OUT, "expression_contraire"))
    a = ap.parse_args()
    cles = [chemins.verifier_portrait(k) for k in a.cles.split(",") if k]
    params = {k: dict(v) for k, v in PARAMS.items()}
    if a.parametres:
        for k, v in json.loads(a.parametres).items():
            chemins.verifier_portrait(k)
            inconnus = set(v) - CLES_LP
            if inconnus:
                raise SystemExit(f"paramètres inconnus pour {k} : {sorted(inconnus)} (attendus : {sorted(CLES_LP)})")
            params[k] = {kk: float(vv) for kk, vv in v.items()}
    ages = {}
    for item in a.age_declare:
        k, _, v = item.partition("=")
        ages[chemins.verifier_portrait(k)] = float(v)
    intens = [float(x) for x in a.intensites.split(",")]
    t0 = time.time()
    res = {"parametres": {k: params[k] for k in cles}, "intensites": intens,
           "regle_age": "cible = 90 − âge déclaré, bornée à [25 ; 70] et à ±20 ans ; refus < 18 ans"}
    for k in cles:
        c = CODE[k]
        d = os.path.join(a.sortie, f"{c}_{k}")
        os.makedirs(d, exist_ok=True)
        A = load_A(k)
        kA = kps5(A)
        L = landmarks(k)
        gA = emb_glint(A, kA)
        lmA, bsA = mp_measure(A)
        lmA = L if lmA is None else lmA
        sA = skin_stats(A, lmA)
        r = {"expression_A": expr_summary(bsA), "progression": []}

        def mesure(X, nom):
            lmX, bsX = mp_measure(X)
            out = {"cos_glintr100_A": round(float(emb_glint(X) @ gA), 4),
                   "teint": compare(sA, skin_stats(X, lmX if lmX is not None else lmA)),
                   "expression": expr_summary(bsX)}
            fs.save_image(os.path.join(d, nom + ".png"), X)
            return out

        prev, X1 = None, None
        for s in intens:
            X = ed.liveportrait(A, kA, L, **{kk: v * s for kk, v in params[k].items()})
            m = mesure(X, f"expression_s{s:.2f}")
            m["intensite"] = s
            if prev is None:
                m["ecart_moyen_A_vs_premier_pas"] = mae(X, A)   # raccord à t = 0 (fondu conseillé)
            else:
                m["ecart_moyen_pas"] = mae(X, prev)
            r["progression"].append(m)
            prev = X
            if abs(s - 1.0) < 1e-9:
                X1 = X
            print(c, k, "intensité", s, "cos", m["cos_glintr100_A"], "ΔE00 bas visage",
                  m["teint"]["bas_visage"]["dE00"], flush=True)
        if k in ages:
            if X1 is None:
                X1 = ed.liveportrait(A, kA, L, **params[k])
            age = ages[k]
            cible = age_miroir(age)
            bx, kx = fs.largest_face(X1)
            r["contraire_etat"] = {"age_declare": age, "age_cible": round(cible, 1), "progression_age": []}
            for j, ag in enumerate(np.linspace(age, cible, 5)[1:], 1):
                Y = ed.fran(X1, kx, age, float(ag))
                m = mesure(Y, f"contraire_etat_{j}")
                m["age_demande"] = round(float(ag), 1)
                r["contraire_etat"]["progression_age"].append(m)
            print(c, k, "contraire d'état", age, "→", round(cible, 1), "cos",
                  r["contraire_etat"]["progression_age"][-1]["cos_glintr100_A"], flush=True)
        res[f"{c} {k}"] = r
        jdump(res, os.path.join(a.sortie, "mesures.json"))
    ed.release()
    fs.release()
    res["secondes"] = round(time.time() - t0, 1)
    jdump(res, os.path.join(a.sortie, "mesures.json"))
    print("FIN", res["secondes"], "s →", os.path.relpath(os.path.join(a.sortie, "mesures.json")))


if __name__ == "__main__":
    main()
