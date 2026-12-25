#!/usr/bin/env python3
"""Bouwt het ingebakken luchtruimblok (data/airspace.txt, #17) uit de LVNL Geoportaal-data (branch data/lvnl).

    git fetch origin data/lvnl
    python tools/build_airspace.py --check     # vergelijk met data/airspace.txt, verandert niets
    python tools/build_airspace.py --write     # vervang het NL-deel in data/airspace.txt

De bbox staat op één plek (NL_BBOX, heel NL zonder de Noordzee boven 53,55° N). De AIRAC-controle gebruikte
tot 11 dec nog de oude regio-bbox → 177 'verdwenen' volumes (issue 133). Daarom ook de verstandscheck hieronder.

Regelformaat (zie index.html, LAYERS):
    layer|ident|naam|typ|klasse|lo|loUnit|loRef|hi|hiUnit|hiRef|ringen
ringen = ';'-gescheiden, coördinaten ×1e4 en delta-gecodeerd. Buitenlandse volumes (EB*, ED*) staan niet in het
Geoportaal en blijven zoals ze in index.html staan.
"""
import argparse, json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYER = {'CTR': 'CTR', 'TMA': 'TMA', 'CTA': 'CTA', 'ATZ': 'ATZ', 'Prohibited_area': 'P', 'Restricted_area': 'R',
         'Danger_area': 'D', 'TRA': 'TRA', 'TSA': 'TSA', 'Parajump': 'PJA', 'Climb_area': 'CLIMB', 'TMZ_RTMZ': 'TMZ',
         'RMZ': 'RMZ', 'Glider_area': 'GLD', 'Low_Flying_area_': 'LFA'}
NL_BBOX = '3.2,50.7,7.3,53.55'  # = de bbox waarmee data/airspace.txt (heel NL, #15) gebouwd is
IDENT_MAP = {'EHDPD': 'EHDP'}  # oude namen behouden (missies, AIPINFO)


# 24 dec: volumes die wel in de eAIP staan maar niet in het Geoportaal (losse AIP-toets). De app zei daar 'vrij' of 'klasse G'. Met de hand overgenomen uit
# ENR 2.1 en AIP SUP 28/2026; 'GRENS' = langs de Nederlands-Belgische grens (uit de FIR-ring). aip_check.py bewaakt dat ENR 2.1 compleet is en dat dit nog klopt.
G = 'GRENS'
EAIP_EXTRA = [
    ('CTA', 'EHL179', 'AWY L179', 'A', 55, 'FL', 'STD', 195, 'FL', 'STD', ['514245N 0021001E', '512531N 0032419E', '511610N 0040651E', G, '512223N 0032147E', '513000N 0020000E']),
    ('TMA', 'EBLG2', 'LIEGE TMA TWO', 'C', 2000, 'FT', 'MSL', 2500, 'FT', 'MSL', ['504724N 0054146E', '504611N 0054446E', G]),
    ('TMA', 'EBLG1', 'LIEGE TMA ONE', 'C', 2500, 'FT', 'MSL', 55, 'FL', 'STD', ['504724N 0054146E', '504611N 0054446E', G]),
    ('CTA', 'EBEAST4A', 'BRUSSELS CTA EAST FOUR A', 'C', 55, 'FL', 'STD', 95, 'FL', 'STD', ['504724N 0054146E', '504611N 0054446E', G]),
    ('R', 'EHSUP28', 'MEPPEL-ZWOLLE DRONES', '', 0, 'FT', 'SFC', 500, 'FT', 'SFC', ['523032N 0060546E', '522953N 0060958E', '524154N 0061501E', '524228N 0061045E']),
]


def dms(s):
    a, b = s.split()
    return (int(b[:3]) + int(b[3:5]) / 60 + int(b[5:7]) / 3600, int(a[:2]) + int(a[2:4]) / 60 + int(a[4:6]) / 3600)


def extra(src):
    fir = next(f for f in json.load(open(os.path.join(src, 'airspace_0_FIR.geojson')))['features'] if f['properties']['Designator'] == 'EHAA')['geometry']['coordinates'][0][:-1]
    near = lambda q: min(range(len(fir)), key=lambda i: ((fir[i][0] - q[0]) * .63) ** 2 + (fir[i][1] - q[1]) ** 2)
    for layer, ident, name, cls, *lim, pts in EAIP_EXTRA:
        ring = []
        for k, q in enumerate(pts):
            if q != G: ring.append(dms(q)); continue
            i, j, n = near(ring[-1]), near(dms(pts[(k + 1) % len(pts)])), len(fir)
            step = 1 if (j - i) % n <= (i - j) % n else -1  # de korte kant van de ring = langs de grens
            while i != j: ring.append(tuple(fir[i][:2])); i = (i + step) % n
        yield '|'.join(map(str, [layer, ident, name, 'RAS', cls, *lim, enc(simplify(ring + [ring[0]], 0.0004 if ident.startswith('EB') else 0.0008))]))


def load_geojson():
    d = tempfile.mkdtemp()
    subprocess.run(f'git -C "{ROOT}" archive origin/data/lvnl lvnl | tar -x -C "{d}"', shell=True, check=True)
    return os.path.join(d, 'lvnl')


def enc(ring):
    out, px, py = [], 0, 0
    for lo, la in ring:
        x, y = round(lo * 1e4), round(la * 1e4)
        out += [x - px, y - py]; px, py = x, y
    return ','.join(map(str, out))


def simplify(ring, tol=0.0008):  # Douglas-Peucker in graden (~70 m), zoals de oorspronkelijke data
    if len(ring) < 4: return ring
    def rdp(pts):
        a, b = pts[0], pts[-1]; dx, dy = b[0] - a[0], b[1] - a[1]; L = (dx * dx + dy * dy) ** .5 or 1e-12
        i, dm = 0, 0
        for k in range(1, len(pts) - 1):
            d = abs(dy * pts[k][0] - dx * pts[k][1] + b[0] * a[1] - b[1] * a[0]) / L
            if d > dm: i, dm = k, d
        return rdp(pts[:i + 1])[:-1] + rdp(pts[i:]) if dm > tol else [a, b]
    # gesloten ring: begin = eind, dus eerst splitsen op het verste punt (anders klapt hij in tot 2 punten)
    a = ring[0]; k = max(range(len(ring)), key=lambda i: (ring[i][0] - a[0]) ** 2 + (ring[i][1] - a[1]) ** 2)
    return rdp(ring[:k + 1])[:-1] + rdp(ring[k:])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--bbox', default=NL_BBOX)
    ap.add_argument('--check', action='store_true'); ap.add_argument('--write', action='store_true')
    o = ap.parse_args(); x0, y0, x1, y1 = map(float, o.bbox.split(','))
    src = load_geojson(); lines = []; feats = []
    for fn in sorted(os.listdir(src)):
        m = re.match(r'airspace_\d+_(.+)\.geojson$', fn)
        if not m or m.group(1) not in LAYER: continue
        feats += [(m, f) for f in json.load(open(os.path.join(src, fn)))['features']]
    part_names = {f['properties']['Name'] for _, f in feats if f['properties'].get('Type') == 'PART'}
    all_names = {f['properties']['Name'] for _, f in feats if f['properties']['Name']}
    for m, f in feats:
        if True:
            # 'RAS' = het hele gebied; als er delen (PART, eigen grenzen per deel) zijn, tonen we alleen de delen
            N = f['properties']['Name']
            if N and ((f['properties'].get('Type') == 'RAS' and N in part_names) or any(x.startswith(N + ' ') and len(x) == len(N) + 2 and x[-1] in 'ABCDEFGH' for x in all_names)): continue
            g = f['geometry']
            if not g: continue
            polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
            if not any(x0 <= lo <= x1 and y0 <= la <= y1 for p in polys for lo, la in p[0]): continue
            rings = [simplify(p[0]) for p in polys]
            P = f['properties']; ident = IDENT_MAP.get(P['Designator'], P['Designator'])
            lines.append('|'.join(map(str, [LAYER[m.group(1)], ident, P['Name'] or P['Designator'], P.get('Type') or '', P.get('Class') or '',
                         P['LowerLimit'], P['LowerLimitUnit'], P['LowerLimitReference'], P['UpperLimit'], P['UpperLimitUnit'],
                         P['UpperLimitReference'], ';'.join(enc(r) for r in rings)])))
    # LVNL gebruikt soms één ident voor CTR én TMA (EHLE1, EHLE2, EHGG, EHBK2): AIPINFO is per ident → TMA krijgt suffix 'T' (26 nov)
    ctr_ids = {l.split('|')[1] for l in lines if l.startswith('CTR|')}
    lines = [('TMA|' + l.split('|')[1] + 'T|' + l.split('|', 2)[2]) if l.startswith('TMA|') and l.split('|')[1] in ctr_ids else l for l in lines]
    lines += extra(src)
    import datablok  # #17: data/airspace.txt
    cur = datablok.read('airspace').strip().split('\n')
    foreign = [l for l in cur if re.match(r'^[A-Z]+\|(EB|ED)', l) and l.split('|')[1] not in {e[1] for e in EAIP_EXTRA}]
    new_ids = {l.split('|')[1] for l in lines}; cur_ids = {l.split('|')[1] for l in cur}
    print(f'Geoportaal: {len(lines)} volumes in bbox · huidig: {len(cur)} · buitenland behouden: {len(foreign)}')
    print('nieuw:', sorted(new_ids - cur_ids)); print('verdwijnt:', sorted(cur_ids - new_ids - {l.split("|")[1] for l in foreign}))
    # 28 nov (AIRAC-vangnet): ook per volume vergelijken; een gewijzigde grens, klasse of vorm telde eerst niet mee
    curd = {l.split('|')[1]: l for l in cur}; changed = []
    for l in lines:
        c = curd.get(l.split('|')[1])
        if c is None or c == l: continue
        a, b = c.split('|'), l.split('|')
        what = [n for n, i in (('klasse', 4), ('ondergrens', slice(5, 8)), ('bovengrens', slice(8, 11)), ('naam', 2)) if a[i] != b[i]]
        if a[11] != b[11]: what.append('vorm')
        changed.append(f"{b[1]} ({b[2]}): " + ', '.join(what) + (f" · {'|'.join(a[5:11])} → {'|'.join(b[5:11])}" if 'ondergrens' in what or 'bovengrens' in what else ''))
    print('gewijzigd:', len(changed)); [print('  ' + c) for c in changed]
    gone = cur_ids - new_ids - {l.split("|")[1] for l in foreign}
    if len(gone) > max(10, len(cur) // 5):  # een AIRAC schrapt nooit een vijfde van het luchtruim: bbox of ophaalfout
        print(f'LET OP: {len(gone)} van {len(cur)} volumes "verdwijnen" → vermoedelijk een te kleine --bbox (nu {o.bbox}, '
              f'data gebouwd met {NL_BBOX}) of een half gelukte ophaalactie, géén AIRAC-wijziging. Eerst dat nakijken.')
    diff = bool(changed or (new_ids - cur_ids) or (cur_ids - new_ids - {l.split("|")[1] for l in foreign}))
    if o.check and not o.write: sys.exit(1 if diff else 0)
    if o.write:
        datablok.write('airspace', '\n'.join(lines + foreign)); print('data/airspace.txt bijgewerkt')
        import airac_diff; airac_diff.write()  # #24: 'Wat is er veranderd?' (data/wijzigingen.txt)


if __name__ == '__main__':
    main()
