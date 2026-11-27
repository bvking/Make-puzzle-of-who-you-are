#!/usr/bin/env python3
"""Compare deux dossiers de rendus produits par render.mjs (pixels decodes, pas octets PNG).

Usage : python3 compare.py <reference> <candidat> [--json rapport.json] [--include-inputs] [--subset]

Pour chaque fichier PNG du manifest present des deux cotes : identique ou non, ecart
absolu moyen et maximal (0-255, canaux RGBA), nombre de pixels differents. Les entrees
preparees (inputs/) sont comparees avec --include-inputs. Code de sortie 0 si tout est
identique, 1 sinon (fichiers manquants compris).
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.int16)


def files_of(folder, include_inputs):
    with open(os.path.join(folder, 'manifest.json'), encoding='utf-8') as handle:
        manifest = json.load(handle)
    names = {entry['file'] for entry in manifest['files']}
    if include_inputs:
        for portrait in manifest.get('portraits', []):
            for key in ('preparedFile', 'cropFile'):
                if portrait.get(key):
                    names.add(portrait[key])
    return manifest, names


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('reference')
    parser.add_argument('candidate')
    parser.add_argument('--json')
    parser.add_argument('--include-inputs', action='store_true')
    parser.add_argument('--subset', action='store_true', help='le candidat est un sous-ensemble : fichiers absents tolérés')
    args = parser.parse_args()
    ref_manifest, ref_files = files_of(args.reference, args.include_inputs)
    cand_manifest, cand_files = files_of(args.candidate, args.include_inputs)
    common = sorted(ref_files & cand_files)
    # chemins relatifs au dossier courant (rapport partageable sans l'arborescence locale)
    report = {'reference': os.path.relpath(args.reference), 'candidate': os.path.relpath(args.candidate),
              'onlyReference': sorted(ref_files - cand_files), 'onlyCandidate': sorted(cand_files - ref_files),
              'compared': len(common), 'identical': 0, 'different': [], 'environment': {
                  'reference': (ref_manifest.get('environment') or {}).get('webglRenderer'),
                  'candidate': (cand_manifest.get('environment') or {}).get('webglRenderer')}}
    for name in common:
        a, b = load(os.path.join(args.reference, name)), load(os.path.join(args.candidate, name))
        if a.shape != b.shape:
            report['different'].append({'file': name, 'shape': [list(a.shape), list(b.shape)]})
            continue
        diff = np.abs(a - b)
        if not diff.any():
            report['identical'] += 1
            continue
        report['different'].append({'file': name, 'mean': round(float(diff.mean()), 5), 'max': int(diff.max()),
                                    'pixels': int((diff.max(axis=2) > 0).sum()), 'total': int(diff.shape[0] * diff.shape[1])})
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as handle:
            json.dump(report, handle, ensure_ascii=False, indent=1)
    print(f"comparés {report['compared']} · identiques {report['identical']} · différents {len(report['different'])} · "
          f"absents du candidat {len(report['onlyReference'])} · en plus dans le candidat {len(report['onlyCandidate'])}")
    for item in report['different'][:40]:
        print('  ≠', item)
    ok = not report['different'] and (args.subset or not report['onlyReference'])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
