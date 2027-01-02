"""#173 (25 dec, Chris: 'de zee ligt over het zuiden van Vlissingen'): Nederlandse kust uit OpenStreetMap in plaats van Natural Earth.
Natural Earth 10m zit er tot ±1 km naast. Van Zwin tot Eems komt de kust nu uit OSM (natural=coastline, tools/osm_kust.py, Action data-osm-pbf);
verderop (België, Duitsland, Engeland) blijft Natural Earth staan (build_sea.py, eerst draaien als die bron wijzigt).
Draai hierna altijd `python tools/build_relief.py --kust`: duin en strand hangen aan de kustlijn (vangnet d_strand).
Gebruik: python tools/build_sea_osm.py <kust.json> [tolerantie in graden]   ·   leest en schrijft data/zee.txt, dus herhalen mag."""
import json, os, sys
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ZEE = os.path.join(ROOT, 'data', 'zee.txt')
TOL = float(sys.argv[2]) if len(sys.argv) > 2 else .001  # ±90 m


def lees(pad):
    P = []
    for l in open(pad, encoding='utf-8'):
        if l[0] == '#' or not l.strip(): continue
        R = [[tuple(map(float, p.split(','))) for p in r.split()] for r in l.split(';')]; P.append(Polygon(R[0], R[1:]).buffer(0))
    return unary_union(P)


def main():
    L = json.load(open(sys.argv[1]))['lijnen']
    vast = max((l for l in L if l[0] != l[-1]), key=len)  # het vasteland, van de Eems naar het Zwin, land links
    assert vast[0][0] > 7 and vast[-1][0] < 3.4 and vast[-1][1] < 51.4, 'kustlijn loopt niet van Eems tot Zwin: bron nakijken'
    # het vak waarbinnen OSM geldt: de kust zelf plus een rand ver op zee; in de Eems over het water
    vak = Polygon(vast + [(3.0, 51.5), (3.0, 53.9), (6.62, 53.9), (6.62, 53.56), (6.85, 53.47), (6.95, 53.36), (7.10, 53.32)]).buffer(0)
    achterland = Polygon(vast + [(3.5, 51.0), (7.3, 51.0)]).buffer(0).difference(box(4.2, 51.2, 4.4, 51.335))  # (de Schelde naar Antwerpen blijft: geen tegel)
    # ook hier telt Natural Earth niet: die zee lag juist over de stad
    eil = unary_union([Polygon(l).buffer(0) for l in L if l[0] == l[-1] and len(l) > 3])
    land = unary_union([achterland, eil]).buffer(-.0005).buffer(.0005)  # strandhoofden en smalle dammen (< ±80 m) weg: onzichtbaar, wel veel punten
    zee = unary_union([lees(ZEE).difference(unary_union([vak, achterland])), vak.difference(land)]).buffer(-.0004).buffer(.0004).simplify(TOL, preserve_topology=True)
    # geultjes < ±60 m (Saeftinghe) weg
    km2 = 7600  # km² per vierkante graad op 52°N
    out = ['# zee: Nederlandse kust uit OpenStreetMap (© OpenStreetMap-bijdragers, ODbL), daarbuiten Natural Earth 10m land (publiek domein) · ringen ; gescheiden · tools/build_sea_osm.py']
    for p in sorted(zee.geoms if zee.geom_type == 'MultiPolygon' else [zee], key=lambda q: -q.area):
        if p.area * km2 < .1: continue
        R = [p.exterior] + [r for r in p.interiors if Polygon(r).area * km2 >= .05]
        out.append(';'.join(' '.join(f'{x:.4f},{y:.4f}' for x, y in r.coords) for r in R))
    open(ZEE, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(len(out) - 1, 'polygonen,', sum(l.count(',') for l in out[1:]), 'punten,', os.path.getsize(ZEE), 'bytes')


if __name__ == '__main__': main()
