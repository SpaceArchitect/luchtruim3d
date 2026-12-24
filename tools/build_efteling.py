#!/usr/bin/env python3
"""#117: de Efteling zoals je hem van boven ziet. Zet een OSM-uitsnede (Overpass, ODbL) om naar data/efteling.txt.
Gebruik:  python tools/build_efteling.py <overpass.json>
Vraag:    [out:json][timeout:60][bbox:51.644,5.036,51.656,5.058];(nwr[tourism=theme_park];nwr[roller_coaster];nwr[attraction];nwr[natural=water];
          nwr[amenity=parking];nwr[building][name];);out geom;

Formaat, alles in hele meters oost,noord vanaf het punt 'Efteling' in data/osm.txt:
  D|datum van de kaart
  W|naam|ring;gat;gat…       water
  P|naam|ring                parkeerterrein
  B|naam|hoogte|ring         gebouw (hoogte uit OSM; anders 0 = de app kiest een gewone maat)
  S|naam|x,y,h x,y,h …       achtbaanspoor. Ligging uit OSM. Hoogte: het OSM-lagennummer, geschaald naar de hoogte van de baan (vereenvoudigd)
  X|naam|x,y                 attractie zonder eigen gebouwvlak in deze uitsnede
"""
import json, math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LO, LA = next(map(float, l.split('|')[2:4]) for l in open(f'{ROOT}/data/osm.txt', encoding='utf-8') if l.startswith('L|Efteling|'))
KX, KY = 111320 * math.cos(math.radians(LA)), 111320
# hoogte van de banen in m: en.wikipedia (Baron 1898, Joris en de Draak, De Vliegende Hollander) en nl.wikipedia (Python); Max & Moritz: gewone maat, nog te verifiëren
BAAN = {'Python': 29, 'Baron 1898': 30, 'Joris en de Draak': 25, 'De Vliegende Hollander': 22, 'Max & Moritz': 8}
HOOG = {'Vogel Rok': 22}  # parkplanet.nl: buitenkant 22 m
LOS = ('Symbolica', 'Fata Morgana')


def xy(p): return ((p['lon'] - LO) * KX, (p['lat'] - LA) * KY)
def area(P): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))) / 2


def dp(P, tol):
    if len(P) < 3: return P
    (ax, ay), (bx, by) = P[0], P[-1]; L = math.hypot(bx - ax, by - ay)
    d = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / L if L else math.hypot(x - ax, y - ay) for x, y in P]
    i = max(range(len(P)), key=d.__getitem__)
    return [P[0], P[-1]] if d[i] <= tol else dp(P[:i + 1], tol)[:-1] + dp(P[i:], tol)


def ring(P, tol):
    P = P[:-1] if P[0] == P[-1] else P
    k = max(range(len(P)), key=lambda i: math.dist(P[0], P[i]))
    return dp(P[:k + 1], tol)[:-1] + dp(P[k:] + P[:1], tol)[:-1]


def s(P): return ' '.join(','.join(str(round(v)) for v in p) for p in P)


def main(src):
    D = json.load(open(src, encoding='utf-8')); out = {k: [] for k in 'WPBSX'}; tracks = []; nodes = {}
    for e in D['elements']:
        t = e.get('tags', {}); nm = t.get('name', '').replace('|', ' ')
        if e['type'] == 'node':
            if nm in LOS: out['X'].append(f'X|{nm}|{s([xy(e)])}')
            if nm in BAAN: nodes[nm] = xy(e)
            continue
        if e['type'] == 'relation':
            if t.get('natural') == 'water':
                G = sorted(([xy(p) for p in m['geometry']] for m in e['members']), key=area, reverse=True)
                if area(G[0]) > 250: out['W'].append(f'W|{nm}|' + ';'.join(s(ring(g, 1.5)) for g in G if area(g) > 40))
            continue
        P = [xy(p) for p in e['geometry']]
        if t.get('roller_coaster') == 'track': tracks.append((e['id'], int(t.get('layer', 0)), P))
        elif t.get('natural') == 'water':
            if area(P) > 250: out['W'].append(f'W|{nm}|{s(ring(P, 1.5))}')
        elif t.get('amenity') == 'parking':
            if area(P) > 3000 and P[0][1] < 600: out['P'].append(f'P|{nm}|{s(ring(P, 3))}')
        elif 'building' in t and area(P) > 200:
            out['B'].append(f"B|{nm}|{round(float(t.get('height', HOOG.get(nm, 0))))}|{s(ring(P, 1.5))}")
    # sporen: aan elkaar grenzende stukken = één baan; naam = dichtstbijzijnde attractiepunt
    par = list(range(len(tracks)))
    def f(i):
        while par[i] != i: i = par[i]
        return i
    for i, a in enumerate(tracks):
        for j, b in enumerate(tracks[:i]):
            if min(math.dist(p, q) for p in (a[2][0], a[2][-1]) for q in b[2]) < .5 or min(math.dist(p, q) for p in (b[2][0], b[2][-1]) for q in a[2]) < .5: par[f(i)] = f(j)
    G = {}
    for i, t in enumerate(tracks): G.setdefault(f(i), []).append(t)
    for g in G.values():
        pts = [p for t in g for p in t[2]]; L = sum(math.dist(a, b) for t in g for a, b in zip(t[2], t[2][1:]))
        nm = min(nodes, key=lambda n: min(math.dist(nodes[n], p) for p in pts)); d = min(math.dist(nodes[nm], p) for p in pts)
        print(f'  spoor {len(g):3} stukken {L:5.0f} m → {nm} ({d:.0f} m) lagen {sorted({t[1] for t in g})} midden {sum(p[0] for p in pts)/len(pts):.0f},{sum(p[1] for p in pts)/len(pts):.0f}')
        if d > 50: continue  # Vogel Rok: ligt binnen in het gebouw
        top = max(t[1] for t in g) or 1; ends = {}
        for _, l, P in g:
            for p in (P[0], P[-1]): ends.setdefault((round(p[0] * 2), round(p[1] * 2)), []).append(max(l, 0))
        for _, l, P in g:
            if l < 0: continue  # tunnel
            Q = [P[0]]
            for a, b in zip(P, P[1:]):  # lange rechte stukken opdelen, anders kan de baan daar niet stijgen
                n = max(1, math.ceil(math.dist(a, b) / 10)); Q += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
            Q = [q for q in Q[:1]] + [q for i, q in enumerate(Q[1:-1], 1) if math.dist(q, Q[i - 1]) > 1] + Q[-1:]
            w = [0]
            for a, b in zip(Q, Q[1:]): w.append(w[-1] + math.dist(a, b))
            e = [sum(v) / len(v) for v in (ends[round(p[0] * 2), round(p[1] * 2)] for p in (P[0], P[-1]))]
            R = []
            for q, x in zip(Q, w):
                u = min(x, 25) / 25; v = min(w[-1] - x, 25) / 25  # 25 m aanloop tot de hoogte van dit stuk
                lv = l if min(u, v) == 1 else min(e[0] + (l - e[0]) * u, e[1] + (l - e[1]) * v) if l > max(e) else max(e[0] + (l - e[0]) * u, e[1] + (l - e[1]) * v) if l < min(e) else e[0] + (e[1] - e[0]) * x / (w[-1] or 1)
                R.append((*q, max(2, BAAN[nm] * lv / top)))
            if w[-1] > 3: out['S'].append(f'S|{nm}|{s(R)}')
    rows = ['# Efteling van boven (#117): © OpenStreetMap, ODbL; tools/build_efteling.py. Formaat staat in dat script.', f"D|{D['osm3s']['timestamp_osm_base'][:10]}"]
    for k in 'WPBSX': rows += sorted(out[k])
    open(f'{ROOT}/data/efteling.txt', 'w', encoding='utf-8').write('\n'.join(rows) + '\n')
    print({k: len(v) for k, v in out.items()}, os.path.getsize(f'{ROOT}/data/efteling.txt'), 'bytes')


if __name__ == '__main__':
    main(sys.argv[1])
