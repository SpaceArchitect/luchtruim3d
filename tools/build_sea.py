"""#74 (5 dec): Noordzee, Waddenzee en Westerschelde als water. Christian: 'ik mis de Noordzee en Waddenzee'.
Bron: Natural Earth 10m land (publiek domein, naturalearthdata.com; ne_10m_land.geojson). Zee = rechthoek zo groot als het grondvlak min land,
vereenvoudigd tot ±150 m. Binnenwater (IJsselmeer, meren, rivieren) komt uit de OSM-tegels; hier alleen de zee.
Uitvoer data/zee.txt: één polygoon per regel, ringen gescheiden door ';' (eerste = buitenrand, rest = gaten), punten 'lon,lat' met spatie.
Gebruik: python tools/build_sea.py <pad naar ne_10m_land.geojson>"""
import json, os, sys
from shapely.geometry import shape, box
from shapely.ops import unary_union
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BB = (1.0, 48.7, 10.0, 54.3)  # 5 dec (Christian: 'achter de eilanden ligt de Noordzee'): net zo groot als het grondvlak (±300 km), niet alleen de kaartbox
frame = box(*BB)
land = unary_union([shape(f['geometry']).intersection(frame) for f in json.load(open(sys.argv[1]))['features'] if shape(f['geometry']).intersects(frame)])
sea = frame.difference(land).simplify(0.002, preserve_topology=True)
polys = [sea] if sea.geom_type == 'Polygon' else list(sea.geoms)
out = ['# zee (Natural Earth 10m land, publiek domein) · ringen ; gescheiden · tools/build_sea.py']
for p in polys:
    if p.area < 1e-5: continue
    rings = [p.exterior] + list(p.interiors)
    out.append(';'.join(' '.join(f'{x:.4f},{y:.4f}' for x, y in r.coords) for r in rings))
open(os.path.join(ROOT, 'data', 'zee.txt'), 'w').write('\n'.join(out) + '\n')
print(len(out) - 1, 'polygonen,', os.path.getsize(os.path.join(ROOT, 'data', 'zee.txt')), 'bytes')
