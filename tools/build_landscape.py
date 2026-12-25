#!/usr/bin/env python3
"""Zet ruwe OSM-data (branch data/osm, tools/fetch_osm.py) om naar de compacte landschapsblokken in data/*.txt (#17).

    git fetch origin data/osm
    python tools/build_landscape.py --region arnhem-nijmegen --clip 4.75,51.8,6.15,52.15 [--write]

Alleen geometrie binnen --clip komt erbij (de bestaande regio blijft zoals hij is; naad op 51.8 N).
Formaten (zie index.html):
  osm       R|ref|delta   (snelweg)   W|naam|delta (rivier/kanaal)
  areadata  U||delta (bebouwing)  Q|naam|delta (water)  H||delta (heide)  T||delta (spoor)
  rwdata    R||surface|breedte_m|||lon,lat lon,lat …
  pwdata    P3|dx,dy dx,dy … (380/220 kV)   P1|… (150 kV)
  nl        extra ring (Nederland) ';'-gescheiden;  borders: extra lijn ';'-gescheiden
  plaatsen  CITIES/TOWNS-regels voor de JS-lijsten (alleen getekende bebouwing krijgt een naam)
Vereist: shapely (pip install shapely).
"""
import argparse, json, math, os, re, subprocess, tempfile
from shapely.ops import linemerge as _lm
def linemerge(g):
    if g is None or g.is_empty: return g
    if g.geom_type == 'LineString': return g
    if g.geom_type == 'MultiLineString': return _lm(g)
    ls = [x for x in getattr(g, 'geoms', []) if x.geom_type in ('LineString', 'MultiLineString')]
    return _lm(ls) if ls else g
from shapely.geometry import LineString, Polygon, MultiPolygon, box, Point
from shapely.ops import unary_union, polygonize

RIVERS = {'Waal', 'Nederrijn', 'Lek', 'Boven-Rijn', 'Pannerdensch Kanaal', 'IJssel', 'Maas', 'Maas-Waalkanaal', 'Amsterdam-Rijnkanaal', 'Linge', 'Afgedamde Maas',
          # heel NL (26 nov): grote navigatielijnen elders
          'Noordzeekanaal', 'Nieuwe Waterweg', 'Nieuwe Maas', 'Oude Maas', 'Noord', 'Boven Merwede', 'Beneden Merwede', 'Nieuwe Merwede', 'Hollandsch Diep',
          'Twentekanaal', 'Zuid-Willemsvaart', 'Julianakanaal', 'Wilhelminakanaal', 'Kanaal door Zuid-Beveland', 'Kanaal Gent-Terneuzen', 'Van Starkenborghkanaal',
          'Prinses Margrietkanaal', 'Vecht', 'Zwarte Water', 'Overijsselse Vecht', 'Eemskanaal', 'Hollandse IJssel', 'Gouwe'}  # wat je vanuit de lucht als navigatielijn gebruikt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LAT0 = 5.45, 51.5; KX = 111.32 * math.cos(math.radians(LAT0)); KY = 111.25
km = lambda lo, la: ((lo - LON0) * KX, (la - LAT0) * KY)
ll = lambda x, y: (x / KX + LON0, y / KY + LAT0)


def load(region, src=None):
    if src:  # ruwe tegel direct uit de Action (niet uit git)
        return {f[:-5]: json.load(open(os.path.join(src, f))) for f in os.listdir(src) if f.endswith('.json') and f != 'meta.json'}
    d = tempfile.mkdtemp()
    subprocess.run(f'git -C "{ROOT}" archive origin/data/osm osm/{region} | tar -x -C "{d}"', shell=True, check=True)
    p = os.path.join(d, 'osm', region)
    return {f[:-5]: json.load(open(os.path.join(p, f))) for f in os.listdir(p) if f.endswith('.json') and f != 'meta.json'}


def enc(coords):  # lon/lat → delta ×1e4
    o, px, py = [], 0, 0
    for lo, la in coords:
        x, y = round(lo * 1e4), round(la * 1e4); o += [x - px, y - py]; px, py = x, y
    return ','.join(map(str, o))


def enc_pw(coords):
    o, px, py = [], 0, 0
    for lo, la in coords:
        x, y = round(lo * 1e4), round(la * 1e4); o.append(f'{x - px},{y - py}'); px, py = x, y
    return ' '.join(o)


def way_km(el): return [km(p['lon'], p['lat']) for p in el.get('geometry', []) if p]


KEEP = {  # #141 (19 dec): osmium tags-filter levert ook de ledenwegen van een gevonden relatie mee (zonder de laag-tag). Zo werd de polderrand van de
    # Beemster (place=polder, binnenrand van de ringvaart-multipolygoon) een 'meer'. Alleen wat zelf de laag-tag heeft, telt als vlak.
    'water': lambda t: t.get('natural') == 'water' or 'water' in t,
    'urban': lambda t: t.get('landuse') in ('residential', 'commercial', 'retail', 'industrial'),
    'forest': lambda t: t.get('landuse') == 'forest' or t.get('natural') == 'wood',
    'heath_sand': lambda t: t.get('natural') in ('heath', 'sand'),
    'dune': lambda t: t.get('natural') == 'dune',
    'apron': lambda t: t.get('aeroway') == 'apron',
    'stadium': lambda t: t.get('leisure') == 'stadium',
}


def polys(data, keep=None):
    """ways + multipolygon-relaties → shapely-polygonen in km. keep(tags): alleen elementen die zelf de laag-tag hebben (#141)."""
    out = []
    for el in data.get('elements', []):
        if keep and not keep(el.get('tags', {})): continue
        if el['type'] == 'way':
            c = way_km(el)
            if len(c) >= 4 and c[0] == c[-1]: out.append((el.get('tags', {}), Polygon(c).buffer(0)))
        elif el['type'] == 'relation':
            # #141 (19 dec): ringen via polygonize op de gekoppelde lijnen (unary_union knoopt ze aan elkaar). linemerge + is_ring miste ringen die
            # elkaar raken: het kanaalnet rond Beemster/Purmer/Schermer (relatie 13114229) kreeg zo geen gaten en de polders werden water.
            lines = lambda role: [LineString(way_km(m)) for m in el.get('members', []) if m.get('role') == role and m.get('geometry') and len(m['geometry']) > 1]
            ol, il = lines('outer'), lines('inner')
            if not ol: continue
            pg = unary_union([p.buffer(0) for p in polygonize(unary_union(ol))])
            if il:
                holes = unary_union([p.buffer(0) for p in polygonize(unary_union(il))])
                if not holes.is_empty: pg = pg.difference(holes)
            for q in getattr(pg, 'geoms', [pg]):
                if not q.is_empty and q.geom_type == 'Polygon': out.append((el.get('tags', {}), q))
    return out


def to_ll(geom):
    return [ll(x, y) for x, y in geom.coords]


def ring_lines(tag, geom, name='', min_km2=0.0, simp=0.06):
    res = []
    for g in getattr(geom, 'geoms', [geom]):
        if g.is_empty or g.area < min_km2: continue
        g = g.simplify(simp)
        if g.geom_type != 'Polygon' or len(g.exterior.coords) < 4: continue
        holes = [h for h in g.interiors if Polygon(h).area >= max(.02, min_km2 * .1)]  # #141: gaten als 4e veld, ';'-gescheiden (oude app negeert het veld)
        res.append(f'{tag}|{name}|{enc(to_ll(g.exterior))}' + ('|' + ';'.join(enc(to_ll(h)) for h in holes) if holes else ''))
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--region', required=True); ap.add_argument('--clip', required=True)
    ap.add_argument('--write', action='store_true'); ap.add_argument('--src', help='map met ruwe OSM-json (Action)'); ap.add_argument('--out', help='compact resultaat als json')
    o = ap.parse_args()
    x0, y0, x1, y1 = map(float, o.clip.split(','))
    CL = box(*km(x0, y0), *km(x1, y1)); D = load(o.region, o.src); out = {k: [] for k in ('osm', 'areadata', 'rwdata', 'pwdata', 'nl', 'borders')}
    # snelwegen per wegnummer, rivieren per naam
    roads, rivers = {}, {}
    for k in ('motorways', 'rivers', 'urban', 'water', 'heath_sand', 'aeroways', 'power', 'places', 'junctions', 'bridges', 'towers', 'taxi', 'apron', 'stadium', 'watertower', 'windmill', 'lighthouse', 'chimney', 'cooling', 'hoog'): D.setdefault(k, {'elements': []})
    for el in D['motorways']['elements']:
        t = el.get('tags', {}); ref = (t.get('ref') or '').split(';')[0].replace(' ', '')
        if t.get('highway') == 'motorway' and ref: roads.setdefault(ref, []).append(LineString(way_km(el)))
    for el in D['rivers']['elements']:
        t = el.get('tags', {}); nm = t.get('name')
        if nm in RIVERS: rivers.setdefault(nm, []).append(LineString(way_km(el)))
    for tag, groups, simp in (('R', roads, .25), ('W', rivers, .15)):
        for nm, ls in groups.items():
            g = linemerge(unary_union(ls).intersection(CL)) if ls else None
            for part in (getattr(g, 'geoms', [g]) if g is not None and not g.is_empty else []):
                if part.length < (3.0 if tag == 'R' else 2.0): continue
                p = part.simplify(simp)
                out['osm'].append(f"{tag}|{('A ' + nm[1:]) if tag == 'R' and nm.startswith('A') else nm}|{enc(to_ll(p))}")
    # vlakken
    urban = unary_union([g for _, g in polys(D['urban'], KEEP['urban'])]).buffer(.1).buffer(-.1).intersection(CL)
    out['areadata'] += ring_lines('U', urban, min_km2=1.0)
    for tags, g in polys(D['water'], KEEP['water']):
        g = g.intersection(CL)
        if g.area >= .4: out['areadata'] += ring_lines('Q', g, tags.get('name', '') if g.area > 2 else '', .4, .05)
    heath = unary_union([g for t, g in polys(D['heath_sand'], KEEP['heath_sand']) if t.get('natural') == 'heath']).intersection(CL)
    out['areadata'] += ring_lines('H', heath, min_km2=.5)
    # #20 (5 dec): bos (F) en zand/stuifzand (Z) als gedempte vlakken; alleen grote stukken, vereenvoudigd (licht houden)
    if D.get('forest', {}).get('elements'):
        forest = unary_union([g for _, g in polys(D['forest'], KEEP['forest'])]).buffer(.08).buffer(-.08).intersection(CL)
        out['areadata'] += ring_lines('F', forest, min_km2=1.0, simp=.1)
    sand = unary_union([g for t, g in polys(D['heath_sand'], KEEP['heath_sand']) if t.get('natural') == 'sand']).intersection(CL)
    out['areadata'] += ring_lines('Z', sand, min_km2=.3)
    dune = unary_union([g for t, g in polys(D['heath_sand'], KEEP['dune'])]).intersection(CL)
    out['areadata'] += ring_lines('D', dune, min_km2=.3)  # #20: kustduinen als eigen klasse (de app negeert onbekende letters)
    if 'rail' in D:
        rl = linemerge(unary_union([LineString(way_km(e)) for e in D['rail']['elements'] if len(way_km(e)) > 1]).intersection(CL))
        for part in getattr(rl, 'geoms', [rl]):
            if part.length > 2: out['areadata'].append(f'T||{enc(to_ll(part.simplify(.1)))}')
    # banen
    for el in D['aeroways']['elements']:
        t = el.get('tags', {})
        if el['type'] == 'way' and t.get('aeroway') == 'runway' and LineString(way_km(el)).intersects(CL):
            surf = 'grass' if t.get('surface') in ('grass', 'ground', 'dirt') else 'paved'
            w = re.sub(r'[^0-9.]', '', t.get('width', '')) or ''
            out['rwdata'].append(f"R||{surf}|{w}|||" + ' '.join(f"{p['lon']:.4f},{p['lat']:.4f}" for p in el['geometry']))
    out['twdata'] = taxi(D, CL)
    # hoogspanning
    for el in D['power']['elements']:
        v = t = el.get('tags', {}).get('voltage', ''); hi = any(k in v for k in ('380000', '220000'))
        g = LineString(way_km(el)).intersection(CL)
        for part in getattr(g, 'geoms', [g]):
            if not part.is_empty and part.length > .5: out['pwdata'].append(f"{'P3' if hi else 'P1'}|{enc_pw(to_ll(part.simplify(.05)))}")
    # landsgrens en NL-vlak (noordrand)
    if 'border' in D:
        bl = linemerge(unary_union([LineString(way_km(e)) for e in D['border']['elements'] if len(way_km(e)) > 1]).intersection(CL.buffer(3)))
        for part in getattr(bl, 'geoms', [bl]):
            if part.length > 1: out['borders'].append(enc(to_ll(part.simplify(.1))))
    # plaatsen
    cities, towns, vil = [], [], []
    for el in D['places']['elements']:
        t = el.get('tags', {}); nm = t.get('name'); lo, la = el.get('lon'), el.get('lat')
        if not nm or lo is None or not CL.contains(Point(km(lo, la))): continue
        (cities if t.get('place') == 'city' else vil if t.get('place') == 'village' else towns).append([nm, round(lo, 4), round(la, 4)])
    U = [g for g in getattr(urban, 'geoms', [urban]) if g.area >= 1.0]
    inU = lambda pl: any(g.contains(Point(km(pl[1], pl[2]))) for g in U)
    towns = [t for t in towns + vil if inU(t)]
    # #15 (18 dec): dorpen zonder bebouwingsvlak ≥ 1 km² (bv. De Cocksdorp) vielen weg; apart bewaard als missiedoel (plaatsen.txt 'v'), geen labels in de app
    villages = [v for v in vil if not inU(v)]
    out['places'] = {'cities': cities, 'towns': towns, 'villages': villages}
    out['lm'] = landmarks(D, CL, rivers) + landmarks2(D, CL)
    for k, v in out.items(): print(k, len(v) if not isinstance(v, dict) else {a: len(b) for a, b in v.items()})
    json.dump(out, open(o.out or os.path.join(tempfile.gettempdir(), f'landscape-{o.region}.json'), 'w'), ensure_ascii=False)
    if o.write: write(out)


# #16 herkenningspunten heel NL (Christian 26 nov): bruggen over grote rivieren, knooppunten, hoge bouwwerken. Alleen wat je vanuit de lucht herkent.
BIG = {'Waal', 'Nederrijn', 'Lek', 'Boven-Rijn', 'Pannerdensch Kanaal', 'IJssel', 'Maas', 'Amsterdam-Rijnkanaal', 'Afgedamde Maas', 'Noordzeekanaal',
       'Nieuwe Waterweg', 'Nieuwe Maas', 'Oude Maas', 'Noord', 'Boven Merwede', 'Beneden Merwede', 'Nieuwe Merwede', 'Hollandsch Diep', 'Bergsche Maas', 'Amer'}


def _ctr(el):
    if el.get('type') == 'node': return el['lon'], el['lat']
    g = el.get('geometry') or [p for m in el.get('members', []) for p in m.get('geometry', [])]
    g = [p for p in g if p]
    return (sum(p['lon'] for p in g) / len(g), sum(p['lat'] for p in g) / len(g)) if g else (None, None)


def landmarks(D, CL, rivers):
    """['b', naam, ref, rivier, lon, lat, koers°] · ['k', naam, lon, lat] · ['t', naam, lon, lat, hoogte_m]. Bruggen: alleen echte bruggen (bridge=yes /
    man_made=bridge), nooit tunnels; snelwegbrug = snelwegdeel met bridge=yes dat een grote rivier kruist."""
    out, W = [], [(nm, unary_union(ls)) for nm, ls in rivers.items() if nm in BIG]
    seen = []
    def near(lo, la, d=.012): return any(abs(a - lo) < d and abs(b - la) < d * .65 for a, b in seen)
    for el in D.get('motorways', {}).get('elements', []):
        t = el.get('tags', {})
        if t.get('highway') != 'motorway' or t.get('bridge') in (None, 'no') or t.get('tunnel') not in (None, 'no'): continue
        p = way_km(el)
        if len(p) < 2: continue
        g = LineString(p)
        for nm, rg in W:
            x = g.intersection(rg)
            if x.is_empty: continue
            c = x.centroid if x.geom_type != 'Point' else x
            if not CL.contains(c): continue
            lo, la = ll(c.x, c.y)
            if near(lo, la): continue
            (ax, ay), (bx, by) = p[0], p[-1]
            ref = (t.get('ref') or '').split(';')[0].replace(' ', '')
            bn = t.get('bridge:name') or (t.get('name') if re.search(r'brug', t.get('name', ''), re.I) else '')
            seen.append((lo, la)); out.append(['b', bn or ref, ref, nm, round(lo, 5), round(la, 5), round(math.degrees(math.atan2(bx - ax, by - ay)) % 180)])
    for el in D.get('bridges', {}).get('elements', []):
        t = el.get('tags', {}); nm = t.get('name', '')
        if not re.search(r'brug', nm, re.I): continue
        lo, la = _ctr(el)
        if lo is None or not CL.contains(Point(km(lo, la))) or near(lo, la): continue
        hit = [rn for rn, rg in W if rg.distance(Point(km(lo, la))) < .35]
        if not hit: continue
        g = [km(q['lon'], q['lat']) for q in (el.get('geometry') or [q for m in el.get('members', []) for q in m.get('geometry', [])]) if q]
        a, b = max(((p, q) for p in g for q in g), key=lambda pq: (pq[0][0] - pq[1][0]) ** 2 + (pq[0][1] - pq[1][1]) ** 2) if len(g) > 1 else (g[0], g[0])
        seen.append((lo, la)); out.append(['b', nm, '', hit[0], round(lo, 5), round(la, 5), round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 180)])
    ks = []
    for el in D.get('junctions', {}).get('elements', []):
        nm = re.sub(r'^(Knooppunt|Kp\.?)\s*', '', el.get('tags', {}).get('name', '')).strip(); lo, la = el.get('lon'), el.get('lat')
        if not nm or lo is None or not CL.contains(Point(km(lo, la))): continue
        if any(k[1] == nm and abs(k[2] - lo) < .03 and abs(k[3] - la) < .02 for k in ks): continue  # één per knooppunt (meerdere afritnodes)
        ks.append(['k', nm, round(lo, 4), round(la, 4)])
    out += ks
    for el in D.get('towers', {}).get('elements', []):
        t = el.get('tags', {}); lo, la = _ctr(el)
        m = re.match(r'^\s*([0-9]+(?:[.,][0-9]+)?)', t.get('height', ''))
        h = float(m.group(1).replace(',', '.')) if m else 0
        if lo is None or h < 100 or not CL.contains(Point(km(lo, la))): continue
        if any(o[0] == 't' and abs(o[2] - lo) < .01 and abs(o[3] - la) < .007 for o in out): continue
        out.append(['t', t['name'], round(lo, 4), round(la, 4), round(h)])
    return out


def enc5(coords):  # lon/lat → delta ×1e5 (±1 m): taxibanen zijn te smal voor 1e4 (±10 m)
    o, px, py = [], 0, 0
    for lo, la in coords:
        x, y = round(lo * 1e5), round(la * 1e5); o += [x - px, y - py]; px, py = x, y
    return ','.join(map(str, o))


def taxi(D, CL):
    """#109: 'T|delta5' taxibaan (middenlijn) · 'P|delta5' platform (buitenrand). Taxibanen gekoppeld tot lange lijnen; snippers en opstelplekken vallen weg."""
    out = []
    ls = [LineString(way_km(e)) for e in D['taxi']['elements'] if e.get('tags', {}).get('aeroway') == 'taxiway' and len(way_km(e)) > 1]
    g = linemerge(unary_union(ls).intersection(CL)) if ls else None
    for part in (getattr(g, 'geoms', [g]) if g is not None and not g.is_empty else []):
        if part.length >= .08: out.append('T|' + enc5(to_ll(part.simplify(.004))))
    ap = [g for _, g in polys(D['apron'], KEEP['apron'])]
    a = unary_union(ap).buffer(.004).buffer(-.004).intersection(CL) if ap else None
    for q in (getattr(a, 'geoms', [a]) if a is not None and not a.is_empty else []):
        if q.geom_type != 'Polygon' or q.area < .004: continue
        q = q.simplify(.004)
        if q.geom_type == 'Polygon' and not q.is_empty: out.append('P|' + enc5(to_ll(q.exterior)))
    return out


def _h(t):
    m = re.match(r'^\s*([0-9]+(?:[.,][0-9]+)?)', t.get('height', ''))
    return round(float(m.group(1).replace(',', '.'))) if m else 0


def landmarks2(D, CL):
    """#119: landelijke herkenningspunten. ['S', naam, lon, lat, lengte_m, breedte_m, koers°] stadion · ['H', naam, lon, lat, hoogte_m, kerk 0/1] gebouw/kerk ≥ 60 m ·
    ['W', …, h] watertoren · ['M', naam, lon, lat] molen · ['V', …, h] vuurtoren · ['C', …, h] schoorsteen ≥ 75 m · ['K', …, h] koeltoren. h = 0: niet in OSM."""
    out = []
    def put(k, nm, lo, la, *r, d=.3):
        if lo is None or not CL.contains(Point(km(lo, la))): return
        x, y = km(lo, la)
        if any(o[0] == k and math.hypot(km(o[2], o[3])[0] - x, km(o[2], o[3])[1] - y) < d for o in out): return
        out.append([k, nm, round(lo, 5), round(la, 5), *r])
    for t, g in sorted(polys(D['stadium'], KEEP['stadium']), key=lambda q: -q[1].area):
        if g.area < .012 or not t.get('name'): continue
        if 'De Kuip' in t['name'] and g.centroid.y < km(4.5, 51.8)[1]: continue  # voetbalveld bij Erp: naast Den Bosch leest iedereen 'Rotterdam' (4 van 12 testers, 24 dec)
        r = g.minimum_rotated_rectangle
        if r.geom_type != 'Polygon': continue
        c = list(r.exterior.coords); e = sorted(((math.dist(c[i], c[i + 1]), i) for i in range(2)), reverse=True); (L, i), (W, _) = e
        put('S', t['name'], *ll(r.centroid.x, r.centroid.y), round(L * 1000), round(W * 1000), round(math.degrees(math.atan2(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1])) % 180))
    for el in sorted(D['hoog']['elements'], key=lambda e: -_h(e.get('tags', {}))):
        t = el.get('tags', {}); h = _h(t)
        if re.match(r'^[A-Z]{1,4}\d*[- ]?\d+([- ]\d+)?[a-z]?$', t.get('name', '')): continue  # windmolens die als gebouw getekend zijn ('GW07', 'N33-32'): die staan al in de windmolenlaag
        if 60 <= h <= 250: put('H', t.get('name', ''), *_ctr(el), h, int(t.get('building') in ('church', 'cathedral', 'chapel', 'basilica') or t.get('amenity') == 'place_of_worship'), d=.4)
    for lay, k, d in (('watertower', 'W', 1.0), ('lighthouse', 'V', 1.0), ('chimney', 'C', .5), ('cooling', 'K', .15)):
        for el in D[lay]['elements']:
            t = el.get('tags', {}); put(k, t.get('name', ''), *_ctr(el), _h(t), d=d)
    for el in D['windmill']['elements']: put('M', el.get('tags', {}).get('name', ''), *_ctr(el), d=.12)
    return out


def write(out):
    import datablok  # #17: data/<blok>.txt
    for bid, sep in (('osm', '\n'), ('areadata', '\n'), ('rwdata', '\n'), ('pwdata', '\n'), ('borders', ';')):
        if not out[bid]: continue
        cur = datablok.read(bid).rstrip()
        add = [l for l in out[bid] if l not in cur]
        datablok.write(bid, cur + sep + sep.join(add))
    print('data/*.txt bijgewerkt (landschap)')


if __name__ == '__main__':
    main()
