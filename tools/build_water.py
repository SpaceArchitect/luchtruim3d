#!/usr/bin/env python3
"""Groot binnenwater in de basis (2 jan, Christian: 'Water in Zeeland klopt voor geen hol').
Oosterschelde, Grevelingenmeer, Haringvliet, Veerse Meer, IJsselmeer … zijn door de Deltawerken en de Afsluitdijk geen zee (natural=coastline) en zaten
dus alleen in de kaarttegels. Zonder tegel (geen net, nog niet geladen, ver weg) was de hele delta land. Dit script haalt het water van minstens MIN km² uit de tegels en
areadata.txt en zet het, samengevoegd en vereenvoudigd, in data/water.txt: 'tegel|ringen' (ringen zoals in zee.txt). Die laadt bij het starten.
Per kaartvak, want zodra de tegel er is tekent die de precieze oever en gaat de basis van dat vak uit. De oude regio (REGION in js/tegels.js) heeft zijn water al ingebakken.
Draai dit na elke verversing van data/osm-nl (vangnet: d_groot_water). Gebruik: python tools/build_water.py   (nodig: shapely)"""
import glob, json, os
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MIN, TOL, KM2 = 2, .0015, 7600  # km²; ±130 m (de tegels tekenen de precieze oever eroverheen); km² per vierkante graad op 52°N


def decode(s):
    n = [int(q) for q in s.split(',')]; x = y = 0; uit = []
    for i in range(0, len(n), 2): x += n[i]; y += n[i + 1]; uit.append((x / 1e4, y / 1e4))
    return uit


def vlakken():
    regels = [l for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'osm-nl', 'nl-??.json'))) for l in json.load(open(f, encoding='utf-8'))['areadata']]
    regels += open(os.path.join(ROOT, 'data', 'areadata.txt'), encoding='utf-8').read().split('\n')
    for l in regels:
        a = l.strip().split('|')
        if a[0] != 'Q' or len(a) < 3 or not a[2]: continue
        r = decode(a[2])
        if len(r) < 4: continue
        yield Polygon(r, [h for h in (decode(q) for q in (a[3].split(';') if len(a) > 3 and a[3] else [])) if len(h) >= 4]).buffer(0)


def main():
    w = unary_union([p.buffer(.0003) for p in vlakken()]).buffer(-.0003)  # naden tussen tegels dicht
    P = [p for p in (w.geoms if w.geom_type == 'MultiPolygon' else [w]) if p.area * KM2 >= MIN]
    uit = [f'# groot binnenwater (vanaf {MIN} km²) uit OpenStreetMap (© OpenStreetMap-bijdragers, ODbL) · ringen ; gescheiden · tools/build_water.py']
    regio = box(4.75, 51.2, 6.15, 52.15); groot = unary_union(P).simplify(TOL, preserve_topology=True).buffer(0).difference(regio)
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'osm-nl', 'nl-??.json'))):
        tid = os.path.basename(f)[:-5]; x, y = 3.3 + int(tid[4]), 50.7 + .6 * int(tid[3]); v = groot.intersection(box(x, y, x + 1, y + .6))
        for q in sorted((g for g in getattr(v, 'geoms', [v]) if g.geom_type == 'Polygon' and g.area * KM2 > .05), key=lambda g: -g.area):
            R = [q.exterior] + [r for r in q.interiors if Polygon(r).area * KM2 >= .15]
            uit.append(tid + '|' + ';'.join(' '.join(f'{x:.4f},{y:.4f}' for x, y in r.coords) for r in R))
    pad = os.path.join(ROOT, 'data', 'water.txt'); open(pad, 'w', encoding='utf-8').write('\n'.join(uit) + '\n'); print(len(uit) - 1, 'wateren,', os.path.getsize(pad), 'bytes')


if __name__ == '__main__': main()
