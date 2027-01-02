#!/usr/bin/env python3
"""#107: kerken.json (Action data-osm-pbf, tools/osm_kerken.py) → data/kerken.txt. Eén kerk per regel: plek (verschil in 1e-4 graad), lengte, breedte (m), richting (graden vanaf oost),
en als er een toren is: plek van de toren t.o.v. het midden (m), breedte (m), hoogte (m, 0 = onbekend) en dak (0 = spits of onbekend, 1 = zadeldak, 2 = plat).
Lengte 0 = een toren zonder kerk eraan (Christian 1 jan: 'ik mis de Oldehove').
De toren komt uit OSM; kent OSM hem niet, dan uit de plattegrond van kerken van vóór 1950 (toren_uit_omtrek).
Gebruik (vereist shapely): python3 tools/build_kerken.py kerken.json   (git show origin/<databranch>:osm-nl/kerken.json > kerken.json)"""
import json, math, os, sys
from shapely.affinity import rotate
from shapely.geometry import LineString, Polygon
import datablok

MIN_KAAL = 250  # m2: kleinere kerken zonder toren (kapelletjes) zie je vanuit de lucht niet

def toren_uit_omtrek(v, hoek):
    """Een vierkante uitbouw aan het westeinde van de lange as, duidelijk smaller dan het schip, is een toren; aan de oostkant is het meestal het koor.
    Geijkt op de 414 torens die OSM wel kent: 90 goed, 11 mis, de rest niet herkend. Geeft [dx, dy, breedte] in m, of None."""
    p = Polygon(v) if len(v) >= 6 else None
    if p is None or (p if p.is_valid else p.buffer(0)).geom_type != 'Polygon': return None
    q = rotate(p if p.is_valid else p.buffer(0), -hoek, origin=(0, 0))
    if q.is_empty or q.bounds[2] - q.bounds[0] < 12: return None
    x0, y0, x1, y1 = q.bounds; beste = None

    def breedte(x):  # breedte en midden van de kerk op afstand x langs de lange as
        b = q.intersection(LineString([(x, y0 - 1), (x, y1 + 1)])).bounds
        return (b[3] - b[1], (b[1] + b[3]) / 2) if b else (0, 0)
    for kant, eind in ((-1, x0), (1, x1)):
        prof = [breedte(eind - kant * (i * .5 + .25)) for i in range(int(min((x1 - x0) * .6, 18) * 2))]
        w0 = prof[2][0]; n = next((i for i, (w, _) in enumerate(prof) if w > w0 * 1.35), None)
        if not 3.4 <= w0 <= 13 or n is None or not .55 * w0 <= n * .5 <= 1.7 * w0: continue
        seg = [w for w, _ in prof[1:max(2, n - 1)]]; na = sorted(w for w, _ in prof[n:n + 8]); W = na[len(na) // 2]
        if min(seg) < .82 * max(seg) or W < 1.45 * w0: continue
        a = math.radians(hoek); cx, cy = eind - kant * w0 / 2, prof[2][1]; X, Y = cx * math.cos(a) - cy * math.sin(a), cx * math.sin(a) + cy * math.cos(a)
        if X < 0 and (beste is None or W / w0 > beste[0]): beste = (W / w0, round(X), round(Y), round(w0))
    return beste and list(beste[1:])


DAK = {'gabled': 1, 'hipped': 1, 'half-hipped': 1, 'saddleback': 1, 'flat': 2}
# de Oldehove staat in OSM niet als losse toren: 39 m, nooit afgebouwd, dus plat (nl.wikipedia.org/wiki/Oldehove_(toren))
ZELF = [{'p': [5.78971, 53.20298], 'l': 14, 'b': 14, 'r': 0, 'h': 39, 'n': 'Oldehove', 'tags': {'tower:type': 'bell_tower', 'roof:shape': 'flat'}}]


def los_ok(o):
    """Alleen kerk- en klokkentorens; een klokkenstoel (tot 4 m breed, hoogte onbekend) is geen toren die je vanuit de lucht ziet."""
    return o['tags'].get('tower:type') in ('bell_tower', 'church') and (o['b'] > 4 or (o['h'] or 0) >= 15) and (o['h'] or 99) >= 12


def jaar(k):
    try: return int(k['j'][:4])
    except ValueError: return 0


if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); L = []; x = y = n = af = 0
    for k in d['kerken']:
        q = None if k['t'] or not 0 < jaar(k) < 1950 else toren_uit_omtrek(k['v'], k['r'])
        if q: k['t'] = q + [0]; af += 1
    dicht = lambda a, b: math.hypot((a[0] - b[0]) * 68e3, (a[1] - b[1]) * 111e3)
    met = [(k['p'][0] + k['t'][0] / 68e3, k['p'][1] + k['t'][1] / 111e3) for k in d['kerken'] if k['t']]; los = 0
    for o in d.get('los', []) + ZELF:
        if los_ok(o) and all(dicht(o['p'], m) > 40 for m in met):
            met.append(tuple(o['p'])); los += 1; d['kerken'].append({'p': o['p'], 'l': 0, 'b': 0, 'r': o['r'], 'm2': 0, 't': [0, 0, round((o['l'] + o['b']) / 2), o['h'] or 0, o['tags'].get('roof:shape', '')]})
    for k in sorted((k for k in d['kerken'] if k['t'] or k['m2'] >= MIN_KAAL), key=lambda k: (round(k['p'][1], 1), k['p'][0])):
        i, j = round(k['p'][0] * 1e4), round(k['p'][1] * 1e4); n += bool(k['t'])
        L.append(','.join(map(str, [i - x, j - y, k['l'], k['b'], k['r']] + ([k['t'][0], k['t'][1], k['t'][2], round(k['t'][3]), DAK.get((k['t'] + [''])[4], 0)] if k['t'] else [])))); x, y = i, j
    datablok.write('kerken', f"# kerken heel NL ({d['bron']}) · plek in 1e-4 graad (verschil), lengte, breedte, richting, toren: dx, dy, breedte, hoogte in m (0 = onbekend), dak; lengte 0 = losse toren · tools/build_kerken.py\n" + '\n'.join(L) + '\n')
    print(len(L), 'kerken, waarvan', n, 'met toren (' + str(af) + ' uit de plattegrond,', los, 'los),', os.path.getsize(datablok.path('kerken')), 'bytes')
