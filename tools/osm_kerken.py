#!/usr/bin/env python3
"""#107 (1 jan 2027): kerken uit OpenStreetMap (building=church/cathedral/chapel, ODbL) met hun toren, als punt met richting en maat.
Toren: man_made=tower of building:part met een klokkentoren erin of tot 25 m ernaast. Zonder gevonden toren staat er 't': null; dan verzinnen we er geen.
Gebruik (Action data-osm-pbf, alleen=kerken): python3 tools/osm_kerken.py nl.osm.pbf kerken.json   ·   vereist osmium-tool en shapely"""
import collections, json, math, os, sys, tempfile
from shapely.strtree import STRtree
from osm_kassen import KX, KY, vlakken


def getal(t, *k):
    for n in k:
        try: return float(t[n].replace('m', '').replace(',', '.').strip())
        except (KeyError, ValueError): pass


def rechthoek(s):  # lengte, breedte (m) en richting van de lange as (graden vanaf oost, 0 tot 180)
    c = list(s.minimum_rotated_rectangle.exterior.coords)[:3]
    a, b = [(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]) for i in (0, 1)]
    if math.hypot(*a) < math.hypot(*b): a, b = b, a
    return round(math.hypot(*a) * 1000), round(math.hypot(*b) * 1000), round(math.degrees(math.atan2(a[1], a[0])) % 180)


if __name__ == '__main__':
    pbf, uit = sys.argv[1:3]
    with tempfile.TemporaryDirectory() as d:
        K = [(t, s) for t, s in vlakken(pbf, ['wr/building=church,cathedral,chapel', 'wr/amenity=place_of_worship'], d)
             if t.get('building') in ('church', 'cathedral', 'chapel') or (t.get('building') and t.get('religion') == 'christian')]
        T = [(t, s) for t, s in vlakken(pbf, ['wr/man_made=tower', 'wr/tower:type=bell_tower', 'wr/building=bell_tower,tower', 'wr/building:part'], d)
             if 'bell' in t.get('tower:type', '') + t.get('building', '') + t.get('building:part', '') + t.get('name', '').lower()
             or t.get('man_made') == 'tower' or t.get('building:part') in ('tower', 'steeple', 'spire') or (t.get('building:part') and t.get('roof:shape') in ('pyramidal', 'spire', 'onion', 'dome'))]
    boom = STRtree([s for _, s in T]); R = []; tel = collections.Counter()
    for t, s in K:
        if s.is_empty or s.area * 1e6 < 120: tel['te klein'] += 1; continue
        L, B, hoek = rechthoek(s); c = s.centroid; best = None; br = []
        for i in boom.query(s.buffer(.025)):
            tt, ts = T[i]; m2 = ts.area * 1e6
            if not 6 <= m2 <= 400 or ts.distance(s) > .025 or m2 > s.area * 6e5: continue
            h = getal(tt, 'height') or 0; br.append((ts.centroid, m2))
            if best is None or (h, m2) > best[:2]: best = (h, m2, ts.centroid, round(math.sqrt(m2)), tt.get('roof:shape', ''))
        toren = None if best is None else [round((best[2].x - c.x) * 1000), round((best[2].y - c.y) * 1000), round(math.sqrt(max(m for p, m in br if p.distance(best[2]) < .008))), best[0], best[4]]  # de breedste laag van die toren, niet de spits
        tel['met toren' if toren else 'zonder toren'] += 1; tel['hoogte toren'] += bool(toren and toren[3]); tel['hoogte kerk'] += getal(t, 'height') is not None
        g = max(s.geoms, key=lambda q: q.area) if s.geom_type == 'MultiPolygon' else s; v = [[round((x - c.x) * 1e4) / 10, round((y - c.y) * 1e4) / 10] for x, y in g.simplify(.0006).exterior.coords[:-1]]
        R.append({'v': v, 'p': [round(c.x / KX, 5), round(c.y / KY, 5)], 'l': L, 'b': B, 'r': hoek, 'm2': round(s.area * 1e6), 'h': getal(t, 'height'), 't': toren, 'n': t.get('name', ''), 'j': t.get('start_date', '')[:12], 's': t.get('building')})
    # losse torens zonder kerk eraan (Oldehove, Christian 1 jan): alleen met een naam of als klokkentoren
    kb = STRtree([s for _, s in K]); los = []
    for t, s in T:
        if t.get('building:part') or s.is_empty or not 16 <= s.area * 1e6 <= 900 or len(kb.query(s.buffer(.002), predicate='intersects')): continue
        if not (t.get('name') or 'bell' in t.get('tower:type', '') + t.get('building', '')) or t.get('tower:type', '') in ('communication', 'cooling', 'observation', 'watchtower', 'lighting'): continue
        L, B, hoek = rechthoek(s); los.append({'p': [round(s.centroid.x / KX, 5), round(s.centroid.y / KY, 5)], 'l': L, 'b': B, 'r': hoek, 'h': getal(t, 'height'), 'n': t.get('name', ''), 'tags': {k: v for k, v in t.items() if k in ('building', 'man_made', 'tower:type', 'historic', 'roof:shape', 'start_date', 'heritage', 'building:levels', 'religion', 'amenity')}})
    json.dump({'los': los, 'bron': '© OpenStreetMap-bijdragers (ODbL), Geofabrik netherlands-latest', 'kerken': R}, open(uit, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('losse torens:', len(los), [q['n'] for q in los][:60]); print('kerken:', len(K), 'gebouwen →', len(R), dict(tel), '· torens:', len(T), '·', os.path.getsize(uit), 'bytes')
