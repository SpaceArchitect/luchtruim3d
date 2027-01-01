#!/usr/bin/env python3
"""#107 (1 jan 2027): kassen uit OpenStreetMap (building=greenhouse en landuse=greenhouse_horticulture, ODbL) als vlakken.
Kassen die minder dan 30 m uit elkaar staan worden één vlak; vlakken onder 1,5 ha vallen weg; vereenvoudigd tot ±15 m.
Telt meteen hoe groot akkers en grasland zouden worden (#100, 'eerst grootte meten').
Gebruik (Action data-osm-pbf): python3 tools/osm_kassen.py nl.osm.pbf kassen.json   ·   vereist osmium-tool en shapely"""
import json, os, subprocess, sys, tempfile
from shapely.affinity import scale
from shapely.geometry import shape
from shapely.ops import unary_union

KX, KY = 68.4, 111.2  # km per graad op 52 N


def vlakken(pbf, filters, d):
    p, g = os.path.join(d, 'f.pbf'), os.path.join(d, 'f.geojsonseq')
    subprocess.run(['osmium', 'tags-filter', '--overwrite', '-o', p, pbf, *filters], check=True)
    subprocess.run(['osmium', 'export', '--overwrite', '-f', 'geojsonseq', '--geometry-types=polygon', '-o', g, p], check=True)
    for l in open(g, encoding='utf-8'):
        if not l.strip(): continue
        f = json.loads(l.strip().lstrip('\x1e'))
        s = scale(shape(f['geometry']), KX, KY, origin=(0, 0))  # in km
        yield f['properties'], s if s.is_valid else s.buffer(0)


if __name__ == '__main__':
    pbf, uit = sys.argv[1:3]
    with tempfile.TemporaryDirectory() as d:
        alle = [s for t, s in vlakken(pbf, ['wr/building=greenhouse', 'wr/landuse=greenhouse_horticulture'], d) if t.get('building') == 'greenhouse']
        u = unary_union([s.buffer(.015, join_style=2) for s in alle]).buffer(-.015, join_style=2)
        V = [p.simplify(.015) for p in (u.geoms if u.geom_type == 'MultiPolygon' else [u])]
        V = [p for p in V if p.area >= .015 and not p.is_empty]
        R = [[[round(x / KX, 5), round(y / KY, 5)] for x, y in p.exterior.coords[:-1]] for p in V]
        json.dump({'bron': '© OpenStreetMap-bijdragers (ODbL), Geofabrik netherlands-latest', 'kassen': R}, open(uit, 'w'), separators=(',', ':'))
        print('kassen:', len(alle), 'gebouwen →', len(V), 'vlakken,', round(sum(p.area for p in V), 1), 'km2,', sum(map(len, R)), 'punten,', os.path.getsize(uit), 'bytes')
        n, pt, km = {}, {}, {}
        for t, s in vlakken(pbf, ['wr/landuse=farmland,meadow,orchard'], d):
            k = t.get('landuse'); q = s.simplify(.015)
            n[k] = n.get(k, 0) + 1; km[k] = km.get(k, 0) + s.area; pt[k] = pt.get(k, 0) + sum(len(g.exterior.coords) for g in (q.geoms if q.geom_type == 'MultiPolygon' else [q]) if not g.is_empty)
        print('percelen (#100):', {k: (n[k], round(km[k]), pt[k]) for k in n}, '= (aantal, km2, punten na vereenvoudigen)')
