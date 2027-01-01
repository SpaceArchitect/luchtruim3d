#!/usr/bin/env python3
"""#100 (proef, 1 jan 2027): echte percelen uit OpenStreetMap (landuse=farmland/meadow/orchard, ODbL) als kaartbladen van 0,12 x 0,075 graad (±8,2 x 8,3 km), 1024 x 1024 beeldpunten (±8 m).
Elk perceel krijgt één tint; de rand is een sloot van één beeldpunt. Doorzichtig = geen perceel bekend, daar blijft de berekende verkaveling staan. Een plaatje in plaats van vlakken:
de browser pakt het uit buiten de hoofdlus en er komen geen driehoeken bij.
Gebruik (Action data-osm-pbf, alleen=percelen): python3 tools/osm_percelen.py nl.osm.pbf <map>   ·   vereist osmium-tool, shapely en pillow"""
import collections, math, os, sys, tempfile, zlib
from PIL import Image, ImageDraw
from osm_kassen import KX, KY, vlakken

DX, DY, PX = .12, .075, 1024
# 0 = leeg, 1-4 gras, 5-8 akker, 9 boomgaard, 10 sloot; kleuren zijn een factor op de grondkleur (128 = 1)
KLEUR = [(0, 0, 0), (104, 114, 95), (112, 121, 100), (119, 126, 108), (125, 129, 114), (133, 122, 98), (113, 102, 88), (124, 129, 83), (140, 132, 110), (88, 104, 78), (78, 88, 72)]

if __name__ == '__main__':
    pbf, uit = sys.argv[1:3]; os.makedirs(uit, exist_ok=True); blad = collections.defaultdict(list); n = collections.Counter()
    with tempfile.TemporaryDirectory() as d:
        for t, s in vlakken(pbf, ['wr/landuse=farmland,meadow,orchard'], d):
            k = t.get('landuse')
            if s.is_empty or s.area < .0005 or k not in ('farmland', 'meadow', 'orchard'): continue
            n[k] += 1
            for g in (s.geoms if s.geom_type == 'MultiPolygon' else [s]):
                if g.geom_type != 'Polygon': continue
                r = [[(x / KX, y / KY) for x, y in q.coords] for q in (g.exterior, *g.interiors)]; h = zlib.crc32(('%.4f %.4f' % r[0][0]).encode())
                kl = 9 if k == 'orchard' else (1 if k == 'meadow' else 5) + h % 4; xs = [p[0] for p in r[0]]; ys = [p[1] for p in r[0]]
                for i in range(math.floor(min(xs) / DX), math.floor(max(xs) / DX) + 1):
                    for j in range(math.floor(min(ys) / DY), math.floor(max(ys) / DY) + 1): blad[i, j].append((s.area, kl, r))
    pal = [c for k in KLEUR for c in k] + [0] * (768 - 3 * len(KLEUR)); tot = []
    for (i, j), L in sorted(blad.items()):
        im = Image.new('P', (PX, PX), 0); im.putpalette(pal); D = ImageDraw.Draw(im); naar = lambda R: [((x / DX - i) * PX, (1 - (y / DY - j)) * PX) for x, y in R]
        for _, kl, r in sorted(L, key=lambda q: -q[0]):  # groot eerst: een klein perceel in een groot blijft zichtbaar
            D.polygon(naar(r[0]), fill=kl)
            for q in r[1:]: D.polygon(naar(q), fill=0)
            for q in r: D.line(naar(q) + naar(q[:1]), fill=10, width=1)
        f = os.path.join(uit, f'{i}_{j}.png'); im.save(f, optimize=True, transparency=0, bits=4); tot.append(os.path.getsize(f))
    open(os.path.join(uit, 'bladen.txt'), 'w').write(' '.join(sorted(f[:-4] for f in os.listdir(uit) if f.endswith('.png'))) + '\n')  # wat er is, zodat de app niet naar lege bladen vraagt
    print('percelen:', dict(n), '·', len(tot), 'bladen,', round(sum(tot) / 1e6, 1), 'MB, gemiddeld', sum(tot) // max(1, len(tot)) // 1000, 'kB, grootste', max(tot) // 1000, 'kB')
