#!/usr/bin/env python3
"""#107: kerken.json (Action data-osm-pbf, tools/osm_kerken.py) → data/kerken.txt. Eén kerk per regel: plek (verschil in 1e-4 graad), lengte, breedte (m), richting (graden vanaf oost),
en alleen als OSM een toren kent: plek van de toren t.o.v. het midden (m), breedte (m) en hoogte (m, 0 = onbekend).
Gebruik: python3 tools/build_kerken.py kerken.json   (git show origin/<databranch>:osm-nl/kerken.json > kerken.json)"""
import json, os, sys
import datablok

MIN_KAAL = 250  # m2: kleinere kerken zonder toren (kapelletjes) zie je vanuit de lucht niet

if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); L = []; x = y = n = 0
    for k in sorted((k for k in d['kerken'] if k['t'] or k['m2'] >= MIN_KAAL), key=lambda k: (round(k['p'][1], 1), k['p'][0])):
        i, j = round(k['p'][0] * 1e4), round(k['p'][1] * 1e4); n += bool(k['t'])
        L.append(','.join(map(str, [i - x, j - y, k['l'], k['b'], k['r']] + ([k['t'][0], k['t'][1], k['t'][2], round(k['t'][3])] if k['t'] else [])))); x, y = i, j
    datablok.write('kerken', f"# kerken heel NL ({d['bron']}) · plek in 1e-4 graad (verschil), lengte, breedte, richting, toren: dx, dy, breedte, hoogte in m (0 = onbekend) · tools/build_kerken.py\n" + '\n'.join(L) + '\n')
    print(len(L), 'kerken, waarvan', n, 'met toren,', os.path.getsize(datablok.path('kerken')), 'bytes')
