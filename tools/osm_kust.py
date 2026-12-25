#!/usr/bin/env python3
"""#173 (25 dec): kustlijn uit OpenStreetMap (natural=coastline, ODbL) als lijnen; build_sea.py maakt er de zee van.
OSM-afspraak: land ligt links van de lijn, water rechts. Vereenvoudigd tot ±15 m, richting blijft behouden.
Gebruik (Action data-osm-pbf): python3 tools/osm_kust.py nl.osm.pbf kust.json   ·   vereist osmium-tool en shapely"""
import json, os, subprocess, sys, tempfile
from shapely.geometry import LineString
from shapely.ops import linemerge

pbf, uit = sys.argv[1:3]
with tempfile.TemporaryDirectory() as d:
    p, g = os.path.join(d, 'k.pbf'), os.path.join(d, 'k.geojsonseq')
    subprocess.run(['osmium', 'tags-filter', '-o', p, pbf, 'w/natural=coastline'], check=True)
    subprocess.run(['osmium', 'export', '-f', 'geojsonseq', '--geometry-types=linestring', '-c', '/dev/stdin', '-o', g, p], check=True,
                   input=b'{"linear_tags":true,"area_tags":false}')  # gesloten kustlijn (eiland) blijft een lijn met richting
    lijnen = [json.loads(l.strip().lstrip('\x1e'))['geometry']['coordinates'] for l in open(g, encoding='utf-8') if l.strip()]
m = linemerge([LineString(c) for c in lijnen if len(c) > 1], directed=True)
m = list(m.geoms) if m.geom_type == 'MultiLineString' else [m]
m = [l.simplify(0.0002) for l in m]
json.dump({'bron': '© OpenStreetMap-bijdragers (ODbL), Geofabrik netherlands-latest', 'lijnen': [[[round(x, 5), round(y, 5)] for x, y in l.coords] for l in m]},
          open(uit, 'w'), separators=(',', ':'))
print(len(lijnen), 'ways →', len(m), 'lijnen,', sum(l.is_ring for l in m), 'gesloten,', os.path.getsize(uit), 'bytes')
