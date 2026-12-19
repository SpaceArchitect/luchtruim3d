#!/usr/bin/env python3
"""#141 (19 dec, Maxwell: 'Beemster en andere polders staan onder water'): een multipolygoon met binnenringen (ringvaart rond een polder) moet een
vlak mét gat geven, en de compacte regel moet het gat als 4e veld meenemen. Daarvoor gebruikte polys() alleen de buitenring → de hele polder water.
Gebruik: python tools/test_build_landscape.py (vereist shapely)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_landscape as B

def sq(lo0, la0, d):
    return [{'lon': lo0, 'lat': la0}, {'lon': lo0 + d, 'lat': la0}, {'lon': lo0 + d, 'lat': la0 + d}, {'lon': lo0, 'lat': la0 + d}, {'lon': lo0, 'lat': la0}]

rel = {'type': 'relation', 'tags': {'natural': 'water', 'name': 'Ringvaart'}, 'members': [
    {'role': 'outer', 'geometry': sq(4.85, 52.50, .12)}, {'role': 'inner', 'geometry': sq(4.86, 52.51, .10)}]}
ps = B.polys({'elements': [rel]})
assert len(ps) == 1, ps
g = ps[0][1]
outer = B.Polygon([B.km(p['lon'], p['lat']) for p in sq(4.85, 52.50, .12)]).area
assert g.area < outer * .5, f'gat niet afgetrokken: {g.area:.1f} van {outer:.1f} km²'
assert len(g.interiors) == 1, 'geen binnenring in het vlak'
line = B.ring_lines('Q', g, 'Ringvaart', .4, .05)[0]
parts = line.split('|')
assert len(parts) == 4 and parts[3], f'gat niet in de compacte regel: {line[:80]}'
# 2) de polderrand zelf (lid van de relatie, place=polder, zonder watertag) komt via osmium mee in het waterbestand: geen water
way = {'type': 'way', 'tags': {'name': 'Beemster', 'place': 'polder'}, 'geometry': sq(4.86, 52.51, .10)}
ws = B.polys({'elements': [rel, way]}, B.KEEP['water'])
assert len(ws) == 1 and ws[0][0].get('natural') == 'water', f'polderrand telt als water: {[t for t, _ in ws]}'
print('OK: ringvaart = water met gat; regel heeft', len(parts[3].split(';')), 'gat(en)')
