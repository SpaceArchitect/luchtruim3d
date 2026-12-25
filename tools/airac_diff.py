#!/usr/bin/env python3
"""#24 "Wat is er veranderd?": schrijft per AIRAC welk luchtruim anders is (data/wijzigingen.txt). De app vliegt er bij het eerste bezoek langs.

    python tools/airac_diff.py                    # vergelijk data/airspace.txt met de versie van vóór deze AIRAC (build_airspace.py --write doet dit vanzelf)
    python tools/airac_diff.py --datum 2026-12-24 # vooraf klaarzetten: de AIRAC die op die dag geldt (standaard: vandaag)
    python tools/airac_diff.py --basis <commit>   # andere vergelijkingsversie (nodig als de commit in de kop niet meer bestaat)
    python tools/airac_diff.py --test             # zelftest: nep-verschil en leeg verschil

Regels in data/wijzigingen.txt:
    #airac|13-2026|2026-12-24|<commit met het oude airspace.txt>
    <nieuw|weg|anders>|<idents, komma>|<zin>|<bron>|<oud: lo:hi:ringen, met ~ ertussen>
    De zin is kop//regel//regel; schrijf een wijziging als 'oud → nieuw' (de app zet het nieuwe vet).
    hand|<idents>|<zin>|<bron>|            zelf geschreven, voor wat niet in de geometrie zit (openingstijden, frequenties; zie tools/aip_changes.py)
Opnieuw draaien binnen dezelfde AIRAC mag altijd: de basis en de hand-regels blijven staan. Een nieuwe AIRAC begint met een schone lijst."""
import argparse, datetime as dt, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datablok

ANCHOR = dt.date(2026, 12, 24)  # AMDT 13-2026; elke 28 dagen een nieuwe
MIN_KM = .2                     # kleinere verschuivingen zijn afronding of vereenvoudiging (±70 m), geen nieuws
SPREAD_KM = 60                  # verder uit elkaar = aparte stops
ORDER = ['P', 'R', 'D', 'CTR', 'TMA', 'CTA', 'TRA', 'TSA', 'RMZ', 'TMZ', 'ATZ', 'PJA', 'GLD', 'CLIMB', 'LFA']  # gevaren eerst
SOORT = {'P': 'verboden gebied', 'R': 'beperkt gebied', 'D': 'gevaarlijk gebied', 'PJA': 'paradropzone', 'GLD': 'zweefvlieggebied', 'CLIMB': 'klimgebied', 'LFA': 'laagvlieggebied'}
KX, KY = 69.3, 111.25           # km per graad, zoals index.html


def airac(day):
    """(nummer, ingangsdatum) van de AIRAC die op deze dag geldt."""
    eff = ANCHOR + dt.timedelta(days=(day - ANCHOR).days // 28 * 28)
    return f'{(eff.timetuple().tm_yday - 1) // 28 + 1:02d}-{eff.year}', eff


def parse(text):
    out = {}
    for l in text.strip().split('\n'):
        f = l.split('|')
        if len(f) < 12 or f[1][:2] in ('EB', 'ED'): continue  # buitenland staat niet in het Geoportaal
        rings = []
        for s in f[11].split(';'):
            n = list(map(int, s.split(','))); x = y = 0; r = []
            for i in range(0, len(n), 2): x += n[i]; y += n[i + 1]; r.append((x / 1e4 * KX, y / 1e4 * KY))
            rings.append(r)
        out[f[1]] = dict(id=f[1], layer=f[0], name=f[2], cls=f[4], lo=fmt(*f[5:8]), hi=fmt(*f[8:11]), loft=ft(*f[5:8]), hift=ft(*f[8:11]), rings=rings, enc=f[11])
    return out


def ft(v, u, ref): return 0 if ref == 'SFC' else int(float(v)) * (100 if u == 'FL' else 1)
def fmt(v, u, ref):  # = fmt in index.html
    v = int(float(v))
    if ref == 'SFC': return f'{v} ft AGL' if v > 0 else 'de grond'
    return ('onbeperkt' if v >= 999 else f'FL{v:03d}') if u == 'FL' else f'{v} ft'


def _seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return ((p[0] - a[0] - t * dx) ** 2 + (p[1] - a[1] - t * dy) ** 2) ** .5


def shift(A, B):
    """Grootste afstand (km) tussen twee vormen, beide kanten op; hoekpunt tegen rand, dus extra hoekpunten op dezelfde lijn tellen niet mee."""
    d = lambda P, Q: max(min(_seg(p, q[i], q[(i + 1) % len(q)]) for q in Q for i in range(len(q))) for r in P for p in r)
    return max(d(A, B), d(B, A))


def size(R): return sum(abs(sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))) / 2 for r in R)
def box(f): xs = [p[0] for r in f['rings'] for p in r]; ys = [p[1] for r in f['rings'] for p in r]; return min(xs), min(ys), max(xs), max(ys)
def label(f): return f['name'] if not SOORT.get(f['layer']) else f"{f['name']} ({SOORT[f['layer']]})"


def what(a, b):
    """Wat is er aan dit gebied anders, en wat betekent dat voor een VFR-vlieger? Lijst zinsdelen; leeg = geen nieuws."""
    out = []
    if a['cls'] != b['cls']:
        need = lambda c: c in ('B', 'C', 'D')
        out.append(f"Klasse: {a['cls'] or 'onbekend'} → {b['cls'] or 'onbekend'}" + (', VFR mag er niet in' if b['cls'] == 'A' else ', je hebt nu klaring nodig' if need(b['cls']) and a['cls'] == 'E' else ', voor VFR geen klaring meer nodig' if b['cls'] == 'E' and need(a['cls']) else ''))
    if a['lo'] != b['lo']:
        out.append(f"Ondergrens: {a['lo']} → {b['lo']}" + ('' if b['layer'] not in ('TMA', 'CTA') or a['loft'] == b['loft'] else ', minder ruimte eronder' if b['loft'] < a['loft'] else ', meer ruimte eronder'))
    if a['hi'] != b['hi']: out.append(f"Bovengrens: {a['hi']} → {b['hi']}")
    km = shift(a['rings'], b['rings'])
    if km >= MIN_KM:
        k = size(b['rings']) / (size(a['rings']) or 1)
        out.append(('Groter geworden' if k > 1.02 else 'Kleiner geworden' if k < .98 else 'Zijgrens verlegd') + f', tot {km / 1.852:.1f} NM'.replace('.', ','))
    return out


def names(L):
    n = list(dict.fromkeys(L)); return n[0] if len(n) == 1 else ', '.join(n[:-1]) + ' en ' + n[-1]


def diff(old, new):
    gone, add, ch = [old[i] for i in old if i not in new], [new[i] for i in new if i not in old], []
    for g in gone[:]:  # zelfde gebied onder een ander ident: hooguit een nieuwe naam, geen 'vervallen' + 'nieuw'
        m = next((n for n in add if all(n[k] == g[k] for k in ('layer', 'cls', 'lo', 'hi')) and shift(g['rings'], n['rings']) < MIN_KM), None)
        if m: gone.remove(g); add.remove(m); ch.append((g, m, [f"Naam: {g['name']} → {m['name']}"] if g['name'] != m['name'] else []))
    for i in new:
        if i in old:
            w = what(old[i], new[i])
            ch.append((old[i], new[i], w or ([f"Naam: {old[i]['name']} → {new[i]['name']}"] if old[i]['name'] != new[i]['name'] else [])))
    G = {}  # dezelfde verandering bij meerdere gebieden vlak bij elkaar = één stop
    def put(kind, f, txt, o):
        k0, b = (kind, f['layer'], txt), box(f)
        for g in G.setdefault(k0, []):
            u = (min(b[0], g['b'][0]), min(b[1], g['b'][1]), max(b[2], g['b'][2]), max(b[3], g['b'][3]))
            if ((u[2] - u[0]) ** 2 + (u[3] - u[1]) ** 2) ** .5 < SPREAD_KM or b == g['b']: g['b'] = u; g['f'].append(f); g['o'].append(o); return
        G[k0].append({'b': b, 'f': [f], 'o': [o]})
    for o, n, w in ch:
        if w: put('anders', n, '//'.join(w), o)
    for f in add: put('nieuw', f, f"Van {f['lo']} tot {f['hi']}" + (f", klasse {f['cls']}" if f['cls'] else ''), None)
    for f in gone: put('weg', f, '', f)
    rows = []
    for (kind, layer, txt), L in G.items():
        for g in L:
            nm = names([label(f) for f in g['f']]); many = len(set(f['name'] for f in g['f'])) > 1
            z = f'{nm}//{txt}' if kind == 'anders' else f'Nieuw: {nm}//{txt}' if kind == 'nieuw' else f"{nm} {'zijn' if many else 'is'} vervallen"
            ob = '~'.join(f"{o['loft']}:{o['hift']}:{o['enc']}" for o in g['o'] if o)
            rows.append((ORDER.index(layer) if layer in ORDER else 99, -size([r for f in g['f'] for r in f['rings']]), '|'.join([kind, ','.join(f['id'] for f in g['f']), z.replace('|', '/'), 'LVNL Geoportaal', ob])))
    return [r[2] for r in sorted(rows)]


def git(*a): return subprocess.run(['git', '-C', datablok.ROOT, *a], capture_output=True, text=True, encoding='utf-8')


def write(datum=None, basis=None):
    nr, eff = airac(datum or dt.date.today())
    old = datablok.read('wijzigingen').split('\n') if os.path.exists(datablok.path('wijzigingen')) else ['']
    head = old[0].split('|'); same = len(head) > 3 and head[1] == nr
    hand = [l for l in old if l.startswith('hand|')] if same else []
    basis = basis or (head[3] if same else git('log', '-1', '--format=%H', '--', 'data/airspace.txt').stdout.strip())
    r = git('show', f'{basis}:data/airspace.txt')
    if r.returncode: sys.exit(f'airac_diff: commit {basis!r} met het oude luchtruim niet gevonden. Haal de hele geschiedenis op (git fetch --unshallow) of geef --basis <commit>.')
    old_f, new_f = parse(r.stdout), parse(datablok.read('airspace'))
    # 24 dec: volumes die met de hand uit de eAIP zijn aangevuld (build_airspace.EAIP_EXTRA) en in de basis nog ontbraken, zijn een gat bij ons en geen wijziging in de AIP
    from build_airspace import EAIP_EXTRA
    gat = [e[1] for e in EAIP_EXTRA if e[1] in new_f and e[1] not in old_f]
    for i in gat: del new_f[i]
    if gat: print('overgeslagen, was een gat in de app en geen AIRAC-wijziging (zo wel: zet er een hand-regel bij):', ', '.join(gat))
    rows = diff(old_f, new_f)
    datablok.write('wijzigingen', '\n'.join([f'#airac|{nr}|{eff}|{basis}'] + hand + rows) + '\n')
    print(f'data/wijzigingen.txt: AIRAC {nr} ({eff}), {len(rows)} uit de geometrie, {len(hand)} met de hand')
    for l in hand + rows: print('  ' + l.split('|')[2])
    print('Let op: tijden en frequenties zitten niet in de geometrie. Kijk met tools/aip_changes.py en zet ze er als hand-regel bij.')


def selftest():
    sq = lambda x, y, s: ','.join(map(str, [x, y, s, 0, 0, s, -s, 0]))
    L = lambda lay, i, nm, c, lo, hi, r: '|'.join([lay, i, nm, '', c, *lo, *hi, r])
    G, F15, F25, FL55 = ('0', 'FT', 'SFC'), ('1500', 'FT', 'MSL'), ('2500', 'FT', 'MSL'), ('55', 'FL', 'STD')
    a = [L('TMA', 'T1', 'NEP TMA 1', 'E', F25, FL55, sq(50000, 520000, 1000)), L('CTR', 'C1', 'NEP CTR', 'D', G, F25, sq(52000, 520000, 1000)), L('R', 'R1', 'EHR99', '', G, F15, sq(54000, 520000, 1000)),
         L('TMZ', 'Z1', 'NEP TMZ', '', F15, F25, sq(56000, 520000, 1000)), L('TMA', 'T2', 'STIL TMA', 'D', F15, FL55, sq(58000, 520000, 1000)), L('TMA', 'EB1', 'BUITENLAND', 'C', F15, FL55, sq(58000, 510000, 1000))]
    assert diff(parse('\n'.join(a)), parse('\n'.join(a))) == [], 'gelijk = lege lijst'
    b = [L('TMA', 'T1', 'NEP TMA 1', 'D', F15, FL55, sq(50000, 520000, 1000)), L('CTR', 'C1', 'NEP CTR', 'D', G, F25, sq(52000, 520000, 1400)), L('TMZ', 'Z9', 'NEP TMZ', '', F15, F25, sq(56000, 520000, 1000)),
         L('TMA', 'T2', 'STIL TMA', 'D', F15, FL55, sq(58003, 520003, 1000)), L('P', 'P1', 'EHP99', '', G, F15, sq(60000, 520000, 1000))]
    R = diff(parse('\n'.join(a)), parse('\n'.join(b))); Z = [r.split('|')[2] for r in R]
    assert Z == ['Nieuw: EHP99 (verboden gebied)//Van de grond tot 1500 ft', 'EHR99 (beperkt gebied) is vervallen', 'NEP CTR//Groter geworden, tot 2,8 NM',
                 'NEP TMA 1//Klasse: E → D, je hebt nu klaring nodig//Ondergrens: 2500 ft → 1500 ft, minder ruimte eronder'], Z  # ander ident (Z9), 30 m verschil (T2) en buitenland zijn geen nieuws
    two = lambda hi, dx: '\n'.join(L('TMA', f'T{k}', f'TMA {k}', 'D', F15, hi, sq(50000 + k * dx, 520000, 1000)) for k in (1, 2))
    assert [r.split('|')[1] for r in diff(parse(two(F25, 1000)), parse(two(FL55, 1000)))] == ['T1,T2'], 'zelfde verandering ernaast = één stop'
    assert len(diff(parse(two(F25, 15000)), parse(two(FL55, 15000)))) == 2, 'ver uit elkaar = twee stops'
    assert airac(dt.date(2026, 12, 23)) == ('12-2026', dt.date(2026, 11, 26)) and airac(dt.date(2026, 12, 24))[0] == '13-2026' and airac(dt.date(2027, 1, 21))[0] == '01-2027', 'AIRAC-nummer'
    print('airac_diff: zelftest OK')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--datum', type=dt.date.fromisoformat); ap.add_argument('--basis'); ap.add_argument('--test', action='store_true')
    o = ap.parse_args(); selftest() if o.test else write(o.datum, o.basis)
