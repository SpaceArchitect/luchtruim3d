#!/usr/bin/env python3
"""#107: kerken.json (Action data-osm-pbf, tools/osm_kerken.py) → data/kerken.txt. Eén kerk per regel: plek (verschil in 1e-4 graad), lengte, breedte (m), richting (graden vanaf oost),
en als er een toren is: plek van de toren t.o.v. het midden (m), breedte (m) en hoogte (m, 0 = onbekend).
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


def jaar(k):
    try: return int(k['j'][:4])
    except ValueError: return 0


if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); L = []; x = y = n = af = 0
    for k in d['kerken']:
        q = None if k['t'] or not 0 < jaar(k) < 1950 else toren_uit_omtrek(k['v'], k['r'])
        if q: k['t'] = q + [0]; af += 1
    for k in sorted((k for k in d['kerken'] if k['t'] or k['m2'] >= MIN_KAAL), key=lambda k: (round(k['p'][1], 1), k['p'][0])):
        i, j = round(k['p'][0] * 1e4), round(k['p'][1] * 1e4); n += bool(k['t'])
        L.append(','.join(map(str, [i - x, j - y, k['l'], k['b'], k['r']] + ([k['t'][0], k['t'][1], k['t'][2], round(k['t'][3])] if k['t'] else [])))); x, y = i, j
    datablok.write('kerken', f"# kerken heel NL ({d['bron']}) · plek in 1e-4 graad (verschil), lengte, breedte, richting, toren: dx, dy, breedte, hoogte in m (0 = onbekend) · tools/build_kerken.py\n" + '\n'.join(L) + '\n')
    print(len(L), 'kerken, waarvan', n, 'met toren (' + str(af) + ' uit de plattegrond),', os.path.getsize(datablok.path('kerken')), 'bytes')
