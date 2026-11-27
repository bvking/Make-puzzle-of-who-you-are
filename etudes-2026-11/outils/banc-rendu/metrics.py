#!/usr/bin/env python3
"""Mesures objectives simples sur un dossier de rendus (manifest.json de render.mjs).

Usage : python3 metrics.py --out <dossier de rendus>   -> <dossier>/metrics.json

Ces indicateurs servent a COMPARER deux versions du moteur sur les memes entrees ;
ils ne mesurent pas le naturel d'un visage.
  par fichier :
    coverage     part des pixels non blancs (un canal < 250)
    sharpness    variance du laplacien (niveaux de gris 0-255) dans l'interieur du
                 visage (masque non blanc erode de 3 % de la taille) ; baisse = flou
    lightGray    part des pixels gris clairs peu satures (S < 0,06, V 0,55-0,93),
                 indicateur de silhouettes fantomes grises ; non calcule en argile
  par paire et moteur (A->B, taille principale) :
    midSharpnessRatio   nettete a 50 % / moyenne des nettetes a 0 et 100 %
    maxLightGray        maximum de lightGray sur les positions de la grille
  sequences denses : ecart moyen absolu entre images consecutives (0-255),
    jumpRatio = ecart maximal / ecart median (saut ou a-coup si eleve)
  parcours inverse : ecart moyen / maximal entre B->A a p et A->B a 100-p
"""
import argparse, json, os, sys
import numpy as np
import cv2


def load_rgb(path):
    image = cv2.imread(path, cv2.IMREAD_COLOR)
    if image is None:
        raise RuntimeError('image illisible : ' + path)
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def file_metrics(rgb, engine):
    size = rgb.shape[0]
    nonwhite = (rgb < 250).any(axis=2)
    coverage = float(nonwhite.mean())
    radius = max(1, int(size * 0.03))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
    interior = cv2.erode(nonwhite.astype(np.uint8), kernel) > 0
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    lap = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
    sharpness = float(lap[interior].var()) if interior.any() else 0.0
    result = {'coverage': round(coverage, 5), 'sharpness': round(sharpness, 3)}
    if engine != 'surface3d-clay':
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
        s, v = hsv[..., 1] / 255.0, hsv[..., 2] / 255.0
        light_gray = (s < 0.06) & (v >= 0.55) & (v <= 0.93)
        result['lightGray'] = round(float(light_gray.mean()), 5)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    out = os.path.abspath(args.out)
    with open(os.path.join(out, 'manifest.json'), encoding='utf-8') as handle:
        manifest = json.load(handle)
    size = manifest['size']
    per_file, cache = {}, {}
    for entry in manifest['files']:
        rgb = load_rgb(os.path.join(out, entry['file']))
        cache[entry['file']] = rgb
        per_file[entry['file']] = file_metrics(rgb, entry['engine'])

    def find(engine, pair, direction, position, yaw=0, pitch=0, hors=False, wanted=size):
        for entry in manifest['files']:
            if (entry['engine'], entry['pair'], entry['direction'], entry['position'], entry['rotation']['yaw'],
                    entry['rotation']['pitch'], entry['horsGarde'], entry['size']) == (engine, pair, direction, position, yaw, pitch, hors, wanted):
                return entry
        return None

    pair_engine = {}
    for pair in manifest['pairs']:
        for engine in manifest['engines']:
            entries = [e for e in manifest['files'] if e['pair'] == pair['id'] and e['engine'] == engine and e['direction'] == 'A→B'
                       and e['size'] == size and not e['horsGarde'] and e['rotation']['yaw'] == 0 and e['rotation']['pitch'] == 0
                       and 'grille' in e['sets']]
            if not entries:
                continue
            record = {}
            ends = [find(engine, pair['id'], 'A→B', p) for p in (0, 100)]
            mid = find(engine, pair['id'], 'A→B', 50)
            if all(ends) and mid:
                base = (per_file[ends[0]['file']]['sharpness'] + per_file[ends[1]['file']]['sharpness']) / 2
                record['midSharpnessRatio'] = round(per_file[mid['file']]['sharpness'] / base, 4) if base else None
            grays = [per_file[e['file']].get('lightGray') for e in entries if per_file[e['file']].get('lightGray') is not None]
            if grays:
                record['maxLightGray'] = round(max(grays), 5)
            pair_engine[pair['id'] + '|' + engine] = record

    dense = {}
    for pair_id in manifest['options'].get('densePairs', []):
        for engine in manifest['options'].get('denseEngines', []):
            entries = sorted([e for e in manifest['files'] if e['pair'] == pair_id and e['engine'] == engine and 'dense' in e['sets']
                              and e['direction'] == 'A→B' and not e['horsGarde'] and e['size'] == size], key=lambda e: e['position'])
            if len(entries) < 3:
                continue
            steps = [float(np.abs(cache[b['file']].astype(np.int16) - cache[a['file']].astype(np.int16)).mean()) for a, b in zip(entries, entries[1:])]
            median = float(np.median(steps))
            dense[pair_id + '|' + engine] = {'positions': [e['position'] for e in entries], 'steps': [round(x, 4) for x in steps],
                                             'jumpRatio': round(max(steps) / median, 4) if median else None,
                                             'maxStepBetween': [entries[int(np.argmax(steps))]['position'], entries[int(np.argmax(steps)) + 1]['position']]}

    reverse = {}
    for entry in manifest['files']:
        if entry['direction'] != 'B→A' or entry['horsGarde']:
            continue
        forward = find(entry['engine'], entry['pair'], 'A→B', 100 - entry['position'], wanted=entry['size'])
        if forward:
            diff = np.abs(cache[entry['file']].astype(np.int16) - cache[forward['file']].astype(np.int16))
            reverse[entry['file']] = {'against': forward['file'], 'mean': round(float(diff.mean()), 5), 'max': int(diff.max())}

    # chemin relatif au dossier courant : metrics.json partagé ne révèle pas l'arborescence locale
    result = {'source': os.path.relpath(out), 'size': size, 'definitions': __doc__, 'perFile': per_file, 'perPairEngine': pair_engine, 'dense': dense, 'reverse': reverse}
    with open(os.path.join(out, 'metrics.json'), 'w', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=1)
    print(f'mesures : {len(per_file)} fichiers · {len(pair_engine)} paires×moteurs · {len(dense)} séquences denses · {len(reverse)} inverses -> metrics.json')
    for key, record in sorted(pair_engine.items()):
        print(f"  {key:52s} netteté 50 %/extrémités {record.get('midSharpnessRatio')}  gris clair max {record.get('maxLightGray')}")
    for key, record in dense.items():
        print(f"  dense {key:46s} saut max/médian {record['jumpRatio']} entre {record['maxStepBetween']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
