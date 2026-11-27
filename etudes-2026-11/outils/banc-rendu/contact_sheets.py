#!/usr/bin/env python3
"""Planches contact a partir de <out>/manifest.json (ecrit par render.mjs).

Usage : python3 contact_sheets.py --out <dossier de rendus> [--max-width 2000]

Planches produites dans <out>/sheets/ (largeur <= --max-width) :
  <moteur>.png                 lignes = paires (A->B), colonnes = positions de la grille ;
                               paires refusees : bandeau rouge avec la raison.
  dense-<paire>-<moteur>.png   sequence dense (21 images), 7 colonnes.
  inverse-<paire>.png          B->A a p comparé a A->B a 100-p, plus |difference| x32.
  rotation.png                 Surface 3D photos a 50 % : de face / yaw 20 deg pitch 10 deg.
  hors-garde.png               paires refusees rendues hors garde (NON VALIDE).
  moteurs-25-50-75.png         comparaison des trois moteurs a 25/50/75 % par paire.
  zoom-<paire>.png             rendus natifs (--native-size) recadres sur le visage :
                               lignes = moteurs, colonnes = positions natives.
"""
import argparse, json, os, sys
from PIL import Image, ImageDraw, ImageFont

BG = (24, 32, 43)
FG = (255, 255, 255)
MUTED = (196, 209, 223)
REFUSED = (75, 32, 38)
WARN = (190, 30, 45)
ENGINE_LABELS = {
    'surface3d-texture': 'Surface 3D · Photos projetées',
    'surface3d-clay': 'Surface 3D · Argile',
    'full2d': 'Morphing complet (2D)',
    'warp-a': 'Couche A seule déformée (géométrie full2d)',
    'warp-b': 'Couche B seule déformée (géométrie full2d)',
}
# Police des légendes : variable BANC_RENDU_POLICE (fichier .ttf/.ttc), sinon polices système usuelles
# (macOS, puis Linux), sinon police par défaut de Pillow.
FONT_CANDIDATES = [p for p in [os.environ.get('BANC_RENDU_POLICE')] if p] + [
    '/System/Library/Fonts/Supplemental/Arial.ttf',
    '/System/Library/Fonts/Helvetica.ttc',
    '/Library/Fonts/Arial Unicode.ttf',
    '/System/Library/Fonts/SFNS.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    '/usr/share/fonts/dejavu/DejaVuSans.ttf',
]


def font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def text_fit(draw, xy, text, fnt, max_width, fill=FG):
    """Ecrit sur plusieurs lignes si necessaire, renvoie la hauteur utilisee."""
    words, lines, line = text.split(' '), [], ''
    for word in words:
        trial = (line + ' ' + word).strip()
        if draw.textlength(trial, font=fnt) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    x, y = xy
    height = int(fnt.size * 1.25)
    for i, item in enumerate(lines):
        draw.text((x, y + i * height), item, font=fnt, fill=fill)
    return len(lines) * height


def load_tile(out, rel, size):
    path = os.path.join(out, rel)
    if not os.path.exists(path):
        return None
    image = Image.open(path).convert('RGB')
    if image.size != (size, size):
        image = image.resize((size, size), Image.LANCZOS)
    return image


def footer(draw, width, y, attribution):
    text_fit(draw, (10, y + 6), attribution, font(12), width - 20, MUTED)


def new_sheet(width, height):
    sheet = Image.new('RGB', (width, height), BG)
    return sheet, ImageDraw.Draw(sheet)


class FileIndex(dict):
    """Index (moteur, paire, direction, position, yaw, pitch, hors garde[, taille])."""

    def __init__(self, manifest):
        super().__init__()
        self.size = manifest['size']
        for entry in manifest['files']:
            key = (entry['engine'], entry['pair'], entry['direction'], entry['position'],
                   entry['rotation']['yaw'], entry['rotation']['pitch'], entry['horsGarde'], entry['size'])
            dict.__setitem__(self, key, entry)

    def get(self, key, default=None):
        if len(key) == 7:
            key = key + (self.size,)
        return dict.get(self, key, default)


def index_files(manifest):
    return FileIndex(manifest)


def refusal_for(manifest, pair, engine, direction='A→B'):
    for item in manifest.get('refusals', []):
        if item['pair'] == pair and item['direction'] == direction and (item.get('engine') == engine or engine in item.get('engines', [])):
            return item
    return None


def short_reason(text, limit=150):
    text = (text or '').replace('Paire refusée : ', '')
    return text if len(text) <= limit else text[:limit - 1] + '…'


def engine_sheet(out, manifest, files, engine, max_width):
    positions = manifest['options']['positions']
    pairs = manifest['pairs']
    label_w = 170
    tile = min(manifest['size'], (max_width - label_w) // len(positions))
    head, row_gap, foot = 64, 8, 46
    width = label_w + tile * len(positions)
    height = head + len(pairs) * (tile + row_gap) + foot
    sheet, draw = new_sheet(width, height)
    draw.text((10, 10), f"{ENGINE_LABELS.get(engine, engine)} · A → B · {len(pairs)} paires · rendus {manifest['size']} px réduits à {tile} px", font=font(20), fill=FG)
    for c, p in enumerate(positions):
        draw.text((label_w + c * tile + 8, 40), f'{p:g} %', font=font(16), fill=FG)
    for r, pair in enumerate(pairs):
        y = head + r * (tile + row_gap)
        text_fit(draw, (8, y + 6), f"{pair['A']} → {pair['B']}", font(15), label_w - 14)
        forward = pair.get('forward') or {}
        comp = forward.get('compatibility')
        if comp:
            text_fit(draw, (8, y + 52), f"{comp['status']} {comp['score']}/100" + (' · fullOnly (anciens modes off)' if comp.get('fullOnly') else ''), font(12), label_w - 14, MUTED)
        refusal = refusal_for(manifest, pair['id'], engine)
        drawn = 0
        for c, p in enumerate(positions):
            entry = files.get((engine, pair['id'], 'A→B', p, 0, 0, False))
            if entry:
                image = load_tile(out, entry['file'], tile)
                if image:
                    sheet.paste(image, (label_w + c * tile, y))
                    drawn += 1
        if refusal and not drawn:
            draw.rectangle([label_w, y, width - 1, y + tile - 1], fill=REFUSED)
            used = text_fit(draw, (label_w + 12, y + 14), 'NON ACCEPTÉE : ' + short_reason(refusal.get('reason'), 400), font(16), width - label_w - 24)
            if refusal.get('explication'):
                text_fit(draw, (label_w + 12, y + 22 + used), refusal['explication'], font(13), width - label_w - 24, MUTED)
            if any(f['horsGarde'] and f['pair'] == pair['id'] and f['engine'] == engine for f in manifest['files']):
                draw.text((label_w + 12, y + tile - 30), 'Rendu hors garde (non valide) : sheets/hors-garde.png', font=font(14), fill=MUTED)
    footer(draw, width, height - foot, manifest['attribution'])
    path = os.path.join(out, 'sheets', f'{engine}.png')
    sheet.save(path, optimize=True)
    return path


def dense_sheets(out, manifest, files, max_width):
    made = []
    columns = 7
    for pair_id in manifest['options']['densePairs']:
        pair = next((p for p in manifest['pairs'] if p['id'] == pair_id), None)
        if not pair:
            continue
        for engine in manifest['options']['denseEngines']:
            entries = sorted([f for f in manifest['files'] if f['pair'] == pair_id and f['engine'] == engine and 'dense' in f['sets'] and f['direction'] == 'A→B' and not f['horsGarde']], key=lambda f: f['position'])
            if not entries:
                continue
            tile = min(manifest['size'], max_width // columns)
            rows = (len(entries) + columns - 1) // columns
            head, cap, foot = 44, 24, 46
            width = tile * columns
            height = head + rows * (tile + cap) + foot
            sheet, draw = new_sheet(width, height)
            draw.text((10, 12), f"{ENGINE_LABELS.get(engine, engine)} · {pair['A']} → {pair['B']} · séquence dense ({len(entries)} images)", font=font(20), fill=FG)
            for i, entry in enumerate(entries):
                x, y = (i % columns) * tile, head + (i // columns) * (tile + cap)
                draw.text((x + 6, y + 3), f"{entry['position']:g} %", font=font(15), fill=FG)
                image = load_tile(out, entry['file'], tile)
                if image:
                    sheet.paste(image, (x, y + cap))
            footer(draw, width, height - foot, manifest['attribution'])
            path = os.path.join(out, 'sheets', f'dense-{pair_id}-{engine}.png')
            sheet.save(path, optimize=True)
            made.append(path)
    return made


def inverse_sheets(out, manifest, files, max_width):
    made = []
    try:
        import numpy as np
    except ImportError:
        np = None
    positions = manifest['options']['reversePositions']
    for pair_id in manifest['options']['reversePairs']:
        pair = next((p for p in manifest['pairs'] if p['id'] == pair_id), None)
        if not pair:
            continue
        engines = [e for e in manifest['options']['reverseEngines'] if any(f['pair'] == pair_id and f['engine'] == e and f['direction'] == 'B→A' for f in manifest['files'])]
        if not engines:
            continue
        label_w = 230
        tile = min(manifest['size'], (max_width - label_w) // len(positions), 420)
        head, gap, foot = 64, 6, 46
        rows = []
        for engine in engines:
            rows += [(engine, 'B→A'), (engine, 'A→B'), (engine, 'diff')]
        width = label_w + tile * len(positions)
        height = head + len(rows) * (tile + gap) + foot
        sheet, draw = new_sheet(width, height)
        draw.text((10, 10), f"Parcours inverse · {pair['A']} ↔ {pair['B']}", font=font(20), fill=FG)
        for c, p in enumerate(positions):
            draw.text((label_w + c * tile + 8, 40), f'B→A {p:g} %  ≡  A→B {100 - p:g} %', font=font(15), fill=FG)
        for r, (engine, kind) in enumerate(rows):
            y = head + r * (tile + gap)
            label = {'B→A': f"{ENGINE_LABELS.get(engine, engine)}\nB→A ({pair['B']} → {pair['A']})", 'A→B': f"{ENGINE_LABELS.get(engine, engine)}\nA→B ({pair['A']} → {pair['B']}) à 100 − p", 'diff': f"{ENGINE_LABELS.get(engine, engine)}\n|B→A − A→B| × 32"}[kind]
            for i, line in enumerate(label.split('\n')):
                text_fit(draw, (8, y + 6 + i * 40), line, font(14), label_w - 14, FG if i == 0 else MUTED)
            for c, p in enumerate(positions):
                rev = files.get((engine, pair_id, 'B→A', p, 0, 0, False))
                fwd = files.get((engine, pair_id, 'A→B', 100 - p, 0, 0, False))
                image = None
                if kind == 'B→A' and rev:
                    image = load_tile(out, rev['file'], tile)
                elif kind == 'A→B' and fwd:
                    image = load_tile(out, fwd['file'], tile)
                elif kind == 'diff' and rev and fwd and np is not None:
                    a = np.asarray(Image.open(os.path.join(out, rev['file'])).convert('RGB')).astype(np.int16)
                    b = np.asarray(Image.open(os.path.join(out, fwd['file'])).convert('RGB')).astype(np.int16)
                    d = np.abs(a - b)
                    image = Image.fromarray(np.clip(d * 32, 0, 255).astype(np.uint8)).resize((tile, tile), Image.NEAREST)
                    ImageDraw.Draw(image).text((6, tile - 22), f'moy {d.mean():.2f} · max {int(d.max())}', font=font(14), fill=(255, 255, 0))
                if image:
                    sheet.paste(image, (label_w + c * tile, y))
                else:
                    draw.rectangle([label_w + c * tile, y, label_w + (c + 1) * tile - 1, y + tile - 1], fill=REFUSED)
                    draw.text((label_w + c * tile + 8, y + 8), 'absent / refusé', font=font(14), fill=FG)
        footer(draw, width, height - foot, manifest['attribution'])
        path = os.path.join(out, 'sheets', f'inverse-{pair_id}.png')
        sheet.save(path, optimize=True)
        made.append(path)
    return made


def rotation_sheet(out, manifest, files, max_width):
    rotation = manifest['options'].get('rotation')
    if not rotation:
        return None
    yaw, pitch = rotation
    position = manifest['options']['rotationPosition']
    items = []
    for pair in manifest['pairs']:
        rotated = files.get(('surface3d-texture', pair['id'], 'A→B', position, yaw, pitch, False))
        front = files.get(('surface3d-texture', pair['id'], 'A→B', position, 0, 0, False))
        if rotated:
            items.append((pair, front, rotated))
    if not items:
        return None
    per_row = 3
    tile = min(manifest['size'], max_width // (per_row * 2))
    head, cap, foot = 44, 44, 46
    rows = (len(items) + per_row - 1) // per_row
    width = tile * per_row * 2
    height = head + rows * (tile + cap) + foot
    sheet, draw = new_sheet(width, height)
    draw.text((10, 12), f'Surface 3D · photos projetées · {position:g} % · de face / yaw {yaw:g}° pitch {pitch:g}° · paires acceptées', font=font(20), fill=FG)
    for i, (pair, front, rotated) in enumerate(items):
        x, y = (i % per_row) * tile * 2, head + (i // per_row) * (tile + cap)
        text_fit(draw, (x + 6, y + 2), f"{pair['A']} → {pair['B']}", font(14), tile * 2 - 12)
        draw.text((x + 6, y + 22), 'de face', font=font(12), fill=MUTED)
        draw.text((x + tile + 6, y + 22), f'{yaw:g}° / {pitch:g}°', font=font(12), fill=MUTED)
        for k, entry in enumerate([front, rotated]):
            if entry:
                image = load_tile(out, entry['file'], tile)
                if image:
                    sheet.paste(image, (x + k * tile, y + cap))
    footer(draw, width, height - foot, manifest['attribution'])
    path = os.path.join(out, 'sheets', 'rotation.png')
    sheet.save(path, optimize=True)
    return path


def hors_garde_sheet(out, manifest, files, max_width):
    entries = [f for f in manifest['files'] if f['horsGarde']]
    if not entries:
        return None
    positions = manifest['options']['positions']
    pairs = sorted({f['pair'] for f in entries})
    label_w = 190
    columns = list(positions) + ['rot']
    tile = min(manifest['size'], (max_width - label_w) // len(columns))
    head, gap, foot = 120, 8, 46
    rows = [(pair, engine) for pair in pairs for engine in ENGINE_LABELS if any(f['pair'] == pair and f['engine'] == engine for f in entries)]
    width = label_w + tile * len(columns)
    height = head + len(rows) * (tile + gap) + foot
    sheet, draw = new_sheet(width, height)
    draw.rectangle([0, 0, width, 70], fill=WARN)
    draw.text((12, 10), 'HORS GARDE — NON VALIDE', font=font(28), fill=FG)
    draw.text((12, 44), 'Paire refusée par l’application ; modèles construits sans les seuils de qualité, pour inspection seulement.', font=font(15), fill=FG)
    for c, p in enumerate(columns):
        rot = manifest['options'].get('rotation') or [0, 0]
        draw.text((label_w + c * tile + 8, 92), f'{p:g} %' if p != 'rot' else f"{manifest['options']['rotationPosition']:g} % · {rot[0]:g}°/{rot[1]:g}°", font=font(15), fill=FG)
    for r, (pair, engine) in enumerate(rows):
        y = head + r * (tile + gap)
        text_fit(draw, (8, y + 6), pair.replace('--', ' → '), font(14), label_w - 14)
        text_fit(draw, (8, y + 52), ENGINE_LABELS[engine], font(13), label_w - 14, MUTED)
        for c, p in enumerate(columns):
            if p == 'rot':
                entry = next((f for f in entries if f['pair'] == pair and f['engine'] == engine and (f['rotation']['yaw'] or f['rotation']['pitch'])), None)
            else:
                entry = files.get((engine, pair, 'A→B', p, 0, 0, True))
            if entry:
                image = load_tile(out, entry['file'], tile)
                if image:
                    sheet.paste(image, (label_w + c * tile, y))
        refusal = refusal_for(manifest, pair, engine)
        if refusal:
            draw.text((label_w + 8, y + tile - 22), 'Refus : ' + short_reason(refusal.get('reason'), 120), font=font(12), fill=(255, 210, 0))
    footer(draw, width, height - foot, manifest['attribution'])
    path = os.path.join(out, 'sheets', 'hors-garde.png')
    sheet.save(path, optimize=True)
    return path


def engines_sheet(out, manifest, files, max_width):
    engines = [e for e in ENGINE_LABELS if e in manifest['engines']]
    positions = [p for p in (25, 50, 75) if p in manifest['options']['positions']]
    if len(engines) < 2 or not positions:
        return None
    label_w = 170
    columns = [(e, p) for p in positions for e in engines]
    tile = min(manifest['size'], (max_width - label_w) // len(columns))
    head, gap, foot = 70, 8, 46
    pairs = manifest['pairs']
    width = label_w + tile * len(columns)
    height = head + len(pairs) * (tile + gap) + foot
    sheet, draw = new_sheet(width, height)
    draw.text((10, 8), 'Comparaison des moteurs à 25 / 50 / 75 % (A → B)', font=font(20), fill=FG)
    short = {'surface3d-texture': '3D photos', 'surface3d-clay': '3D argile', 'full2d': '2D complet',
             'warp-a': 'couche A', 'warp-b': 'couche B'}
    for c, (e, p) in enumerate(columns):
        draw.text((label_w + c * tile + 4, 38), f'{p} % · {short[e]}', font=font(13), fill=FG)
    for r, pair in enumerate(pairs):
        y = head + r * (tile + gap)
        text_fit(draw, (8, y + 6), f"{pair['A']} → {pair['B']}", font(14), label_w - 14)
        for c, (e, p) in enumerate(columns):
            entry = files.get((e, pair['id'], 'A→B', p, 0, 0, False))
            if entry:
                image = load_tile(out, entry['file'], tile)
                if image:
                    sheet.paste(image, (label_w + c * tile, y))
            else:
                draw.rectangle([label_w + c * tile, y, label_w + (c + 1) * tile - 1, y + tile - 1], fill=REFUSED)
                draw.text((label_w + c * tile + 6, y + 6), 'refusé', font=font(13), fill=FG)
    footer(draw, width, height - foot, manifest['attribution'])
    path = os.path.join(out, 'sheets', 'moteurs-25-50-75.png')
    sheet.save(path, optimize=True)
    return path


def face_box(out, pair):
    """Boite carree normalisee englobant les repères de A et B (cadre canonique 768)."""
    path = os.path.join(out, 'inputs', 'landmarks.json')
    if not os.path.exists(path):
        return (0.15, 0.1, 0.85, 0.8)
    with open(path, encoding='utf-8') as handle:
        portraits = json.load(handle)['portraits']
    xs, ys = [], []
    for pid in (pair['A'], pair['B']):
        for x, y, _ in portraits.get(pid, {}).get('landmarks', []):
            xs.append(x)
            ys.append(y)
    if not xs:
        return (0.15, 0.1, 0.85, 0.8)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    side = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.18
    return (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2)


def zoom_sheets(out, manifest, files, max_width):
    native = manifest['options'].get('nativeSize')
    if not native:
        return []
    positions = manifest['options']['nativePositions']
    made = []
    for pair in manifest['pairs']:
        engines = [e for e in ENGINE_LABELS if any(f['pair'] == pair['id'] and f['engine'] == e and f['size'] == native and not f['horsGarde'] for f in manifest['files'])]
        if not engines:
            continue
        label_w = 150
        tile = min(640, (max_width - label_w) // len(positions))
        head, gap, foot = 64, 8, 46
        width = label_w + tile * len(positions)
        height = head + len(engines) * (tile + gap) + foot
        sheet, draw = new_sheet(width, height)
        box = face_box(out, pair)
        draw.text((10, 10), f"{pair['A']} → {pair['B']} · rendus natifs {native} px recadrés sur le visage", font=font(20), fill=FG)
        for c, p in enumerate(positions):
            draw.text((label_w + c * tile + 8, 40), f'{p:g} %', font=font(16), fill=FG)
        for r, engine in enumerate(engines):
            y = head + r * (tile + gap)
            text_fit(draw, (8, y + 6), ENGINE_LABELS[engine], font(15), label_w - 14)
            for c, p in enumerate(positions):
                entry = files.get((engine, pair['id'], 'A→B', p, 0, 0, False, native))
                if not entry:
                    continue
                image = Image.open(os.path.join(out, entry['file'])).convert('RGB')
                w, h = image.size
                x0, y0, x1, y1 = round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)
                crop = Image.new('RGB', (x1 - x0, y1 - y0), (255, 255, 255))
                crop.paste(image, (-x0, -y0))
                sheet.paste(crop.resize((tile, tile), Image.LANCZOS), (label_w + c * tile, y))
        footer(draw, width, height - foot, manifest['attribution'])
        path = os.path.join(out, 'sheets', f"zoom-{pair['id']}.png")
        sheet.save(path, optimize=True)
        made.append(path)
    return made


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--max-width', type=int, default=2000)
    args = parser.parse_args()
    out = os.path.abspath(args.out)
    with open(os.path.join(out, 'manifest.json'), encoding='utf-8') as handle:
        manifest = json.load(handle)
    os.makedirs(os.path.join(out, 'sheets'), exist_ok=True)
    files = index_files(manifest)
    made = []
    for engine in [e for e in ENGINE_LABELS if e in manifest['engines']]:
        made.append(engine_sheet(out, manifest, files, engine, args.max_width))
    made += dense_sheets(out, manifest, files, args.max_width)
    made += inverse_sheets(out, manifest, files, args.max_width)
    made.append(rotation_sheet(out, manifest, files, args.max_width))
    made.append(hors_garde_sheet(out, manifest, files, args.max_width))
    made.append(engines_sheet(out, manifest, files, args.max_width))
    made += zoom_sheets(out, manifest, files, args.max_width)
    made = [m for m in made if m]
    manifest['sheets'] = []
    for path in made:
        with Image.open(path) as image:
            manifest['sheets'].append({'file': os.path.relpath(path, out), 'width': image.size[0], 'height': image.size[1]})
            assert image.size[0] <= args.max_width, (path, image.size)
    with open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8') as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1)
    for item in manifest['sheets']:
        print(f"planche {item['file']} {item['width']}x{item['height']}")


if __name__ == '__main__':
    sys.exit(main())
