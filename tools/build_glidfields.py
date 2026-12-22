#!/usr/bin/env python3
"""#108: één 'zweefveld-look'. Zoekt bij elk zweefvliegveld uit FIELDS (index.html) de grasbanen uit OSM (data/rwdata.txt + data/osm-nl/*.json, ODbL) en schrijft data/zweef.txt:
  Z|naam|lon,lat|baan;baan      baan = lon,lat lon,lat (begin en eind)
Zonder grasbaan in OSM: leeg → de app tekent dan alleen de open plek. Opnieuw draaien na nieuwe OSM-tegels."""
import glob, json, math, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = re.search(r"const FIELDS=(\[\[.*?\]\]);", open(f'{ROOT}/index.html', encoding='utf-8').read()).group(1)
FIELDS = [(n, float(lo), float(la)) for ic, n, lo, la, g in re.findall(r"\['(\w+)', '([^']+)', ([\d.]+), ([\d.]+)(, 1)?\]", F) if g or n == 'Terlet']
R = {}
rows = open(f'{ROOT}/data/rwdata.txt', encoding='utf-8').read().split('\n')
for t in glob.glob(f'{ROOT}/data/osm-nl/nl-*.json'):
    if 'meta' not in t: rows += json.load(open(t, encoding='utf-8')).get('rwdata', [])
for l in rows:
    a = l.split('|')
    if a[0] != 'R' or a[2] != 'grass': continue
    P = [tuple(map(float, p.split(','))) for p in a[6].split()]
    R[(P[0], P[-1])] = P
km = lambda a, b: math.hypot((a[0] - b[0]) * 111.32 * math.cos(math.radians(52.1)), (a[1] - b[1]) * 111.32)
out = ['# zweefvliegvelden met hun grasbanen (OSM, ODbL; tools/build_glidfields.py) · Z|naam|lon,lat|banen']
for n, lo, la in FIELDS:
    B = []
    for (a, b), P in R.items():
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if km(m, (lo, la)) > 1.6 or km(a, b) < .25: continue
        if any(min(km(a, c) + km(b, d), km(a, d) + km(b, c)) < .12 for c, d in B): continue  # dubbel (regio én tegel)
        B.append((a, b))
    out.append(f'Z|{n}|{lo},{la}|' + ';'.join(f'{a[0]:.4f},{a[1]:.4f} {b[0]:.4f},{b[1]:.4f}' for a, b in sorted(B)))
    print(n, len(B), [round(km(a, b), 2) for a, b in B])
open(f'{ROOT}/data/zweef.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
