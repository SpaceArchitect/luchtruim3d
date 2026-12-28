#!/usr/bin/env python3
"""Sterren voor de nachthemel (js/hemel.js): Yale Bright Star Catalogue, 5e editie (Hoffleit & Warren 1991), alles helderder dan magnitude 4,8.
    python tools/build_sterren.py bsc5-short.json   # uit github.com/brettonw/YaleBrightStarCatalog
Eén keer gemaakt; sterren verschuiven in een mensenleven niet zichtbaar. Zes tekens per ster (basis 64): rechte klimming (2), declinatie (2), helderheid, kleur."""
import json, os, re, sys
B = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def g(s): return [float(x) for x in re.findall(r'[\d.]+', s)]
def twee(v): return B[v >> 6] + B[v & 63]
uit = []
for s in json.load(open(sys.argv[1], encoding='utf-8')):
    if not s.get('RA') or not s.get('V') or float(s['V']) > 4.8: continue
    h, m, sec = g(s['RA']); d, dm, ds = g(s['Dec']); ra = (h + m / 60 + sec / 3600) * 15; de = (d + dm / 60 + ds / 3600) * (-1 if s['Dec'][0] == '-' else 1)
    if de < -38.5: continue  # komt in Nederland nooit op
    k = float(s.get('K') or 6500); kl = 0 if k >= 9500 else 1 if k >= 7000 else 2 if k >= 5500 else 3 if k >= 4300 else 4
    uit.append((float(s['V']), twee(round(ra / 360 * 4096) % 4096) + twee(round((de + 90) / 180 * 4095)) + B[max(0, min(63, round((float(s['V']) + 1.5) * 10)))] + B[kl]))
uit.sort()
open(os.path.join(ROOT, 'js', 'sterren.js'), 'w', encoding='utf-8', newline='\n').write(
    '/* Gemaakt door tools/build_sterren.py; niet met de hand wijzigen. Yale Bright Star Catalogue (5e editie), helderder dan magnitude 4,8, zes tekens per ster. */\n'
    "export const STERREN='" + ''.join(x for _, x in uit) + "';\n")
print(len(uit), 'sterren')
