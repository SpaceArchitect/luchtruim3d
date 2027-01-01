#!/usr/bin/env python3
"""#107 (1 jan 2027, Christian: 'is het mogelijk om de straten van OSM te halen?'): echte straten uit OpenStreetMap (highway, ODbL) als lijnen, per kaartblad van 0,12 x 0,075 graad.
Alleen in en vlak langs bebouwd gebied. Vereenvoudigd tot ±3 m. Bestand <i>_<j>.bin: per lijn [soort, aantal punten, x, y, dx, dy, ...] als zigzag-varint, in stappen van 1/4096 blad (±2 m), y vanaf het noorden.
soort 0 = woonstraat, 1 = doorgaande straat (tertiary), 2 = hoofdweg (secondary, primary).
Gebruik (Action data-osm-pbf, alleen=straten): python3 tools/osm_straten.py nl.osm.pbf <map>   ·   vereist osmium-tool en shapely"""
import collections, json, math, os, subprocess, sys, tempfile
from shapely.geometry import LineString, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from osm_kassen import KX, KY, vlakken

DX, DY, Q = .12, .075, 4096
SOORT = {**dict.fromkeys(('residential', 'living_street', 'unclassified', 'pedestrian'), 0), 'tertiary': 1, 'secondary': 2, 'primary': 2}
M = .05  # km over de rand van het blad: straten net ernaast tellen mee voor de afstand


def varint(v, uit):
    v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: uit.append(v & 127 | 128); v >>= 7
    uit.append(v)


def lijnen(pbf, d):
    p, g = os.path.join(d, 'w.pbf'), os.path.join(d, 'w.geojsonseq')
    subprocess.run(['osmium', 'tags-filter', '--overwrite', '-o', p, pbf, 'w/highway=' + ','.join(SOORT)], check=True)
    subprocess.run(['osmium', 'export', '--overwrite', '-f', 'geojsonseq', '--geometry-types=linestring', '-o', g, p], check=True)
    for l in open(g, encoding='utf-8'):
        if not l.strip(): continue
        f = json.loads(l.strip().lstrip('\x1e')); t = f['properties']
        if t.get('highway') not in SOORT or t.get('tunnel') not in (None, 'no') or t.get('area') == 'yes': continue
        yield SOORT[t['highway']], LineString([(x * KX, y * KY) for x, y in f['geometry']['coordinates']])


if __name__ == '__main__':
    pbf, uit = sys.argv[1:3]; os.makedirs(uit, exist_ok=True); blad = collections.defaultdict(list); n = collections.Counter()
    with tempfile.TemporaryDirectory() as d:
        W = [s.buffer(.06, 2) for _, s in vlakken(pbf, ['wr/landuse=residential,commercial,retail,industrial'], d) if s.area > .004]; T = STRtree(W); print('bebouwd:', len(W), 'vlakken', flush=True)
        for k, s in lijnen(pbf, d):
            q = T.query(s, predicate='intersects')
            if not len(q): n['buiten'] += 1; continue
            if not any(W[i].contains(s) for i in q): s = s.intersection(unary_union([W[i] for i in q]))
            s = s.simplify(.003)
            for g in getattr(s, 'geoms', [s]):
                if g.geom_type != 'LineString' or g.length < .015: continue
                n[k] += 1; a, b, c, e = g.bounds
                for i in range(math.floor((a - M) / KX / DX), math.floor((c + M) / KX / DX) + 1):
                    for j in range(math.floor((b - M) / KY / DY), math.floor((e + M) / KY / DY) + 1):
                        r = g.intersection(box(i * DX * KX - M, j * DY * KY - M, (i + 1) * DX * KX + M, (j + 1) * DY * KY + M))
                        for h in getattr(r, 'geoms', [r]):
                            if h.geom_type == 'LineString' and h.length > .004: blad[i, j].append((k, [(round((x / KX / DX - i) * Q), round((1 - (y / KY / DY - j)) * Q)) for x, y in h.coords]))
    tot = pt = 0; gr = []
    for (i, j), L in sorted(blad.items()):
        o = bytearray()
        for k, P in sorted(L):
            varint(k, o); varint(len(P), o); px = py = 0
            for x, y in P: varint(x - px, o); varint(y - py, o); px, py = x, y
            pt += len(P)
        open(os.path.join(uit, f'{i}_{j}.bin'), 'wb').write(o); gr.append(len(o)); tot += sum(len(P) - 1 for _, P in L)
    open(os.path.join(uit, 'bladen.txt'), 'w').write(' '.join(sorted(f[:-4] for f in os.listdir(uit) if f.endswith('.bin'))) + '\n')
    print('straten:', dict(n), '·', len(gr), 'bladen,', pt, 'punten,', round(sum(gr) / 1e6, 2), 'MB, grootste', max(gr) // 1000, 'kB; lijnstukken per blad hooguit', max(sum(len(P) - 1 for _, P in L) for L in blad.values()))
