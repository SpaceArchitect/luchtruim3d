#!/usr/bin/env python3
"""Hoge obstakels (≥ 328 ft boven de grond) uit de eAIP, ENR 5.4 → data/obstakels.txt (#166).

    git fetch origin data/eaip
    python3 tools/build_obstakels.py --check | --write

Regel: id|plaats|soort|top in ft AMSL|hoogte in ft AGL|lon,lat;lon,lat;…   (windparken: elk hoekpunt of elke molen die de AIP noemt)
Alleen land en binnenwater in het kaartgebied; de windparken op de Noordzee en regels zonder hoogte boven de grond ('466 / -') krijgen de top als hoogte.
"""
import html, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAD = os.path.join(ROOT, 'data', 'obstakels.txt')
REF = os.environ.get('EAIP_REF', 'origin/data/eaip')
NL = {'Tower': 'toren', 'Antenna': 'antenne', 'Pole': 'mast', 'Mast': 'mast', 'Stack': 'schoorsteen', 'Windmill farm': 'windpark', 'Windmill': 'windmolen', 'Building': 'gebouw', 'Crane': 'kraan',
      'Transmission line': 'hoogspanningslijn', 'Bridge': 'brug', 'Rig': 'platform', 'Church': 'kerk'}


def rondom(P):
    """Losse molens van één park → volgorde als omtrek: bolle omhulling, de rest op de plek waar de omweg het kleinst is. Zo tekent en rekent de app met alle molens én het vlak ertussen."""
    if len(P) < 4: return P
    k = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def half(Q):
        H = []
        for q in Q:
            while len(H) > 1 and k(H[-2], H[-1], q) <= 0: H.pop()
            H.append(q)
        return H[:-1]
    S = sorted(P); R = half(S) + half(S[::-1]); d = lambda a, b: (((a[0] - b[0]) * .62) ** 2 + (a[1] - b[1]) ** 2) ** .5
    rest = [p for p in P if p not in R]
    while rest:
        _, p, i = min((d(R[i - 1], p) + d(p, R[i]) - d(R[i - 1], R[i]), p, i) for p in rest for i in range(len(R)))
        R.insert(i, p) if i else R.append(p); rest.remove(p)
    return R


HOOGTE = r'(?:^|\n)(\d+) / (\d+|-)\s*(?=\n|$)'


def aip():
    t = subprocess.run(['git', 'show', f'{REF}:eaip/EH-ENR_5.4-en-GB.html'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    t = re.sub(r'<(script|style).*?</\1>', '', t, flags=re.S); t = re.sub(r'</(tr|p|div|h\d)>', '\n', t)
    L = [re.sub(r'\s+', ' ', x).strip() for x in html.unescape(re.sub(r'<[^>]+>', ' ', t)).split('\n')]
    txt = '\n'.join(x for x in L if x); txt = txt[re.search(r'\n6\n', txt).end():]
    out = []; over = 0; groep = {}; blokken = []
    # 25 dec (losse AIP-toets): een park kan per molen een regel hebben (659WTB1 … 659WTB9, 'Part of 9 wind turbines'). De knip kende alleen drie cijfers: die molens plakten aan de rij erboven,
    # hun plek ging mee, hun hoogte niet (Reusel 587 ft in plaats van 922). Nu: elke rij een blok, molens van één park samen, hoogste top telt.
    for b in re.split(r"\n(?=\d{3}(?:[A-Z][A-Z0-9]{1,5})?\n[A-Z'’][^\n]*\n)", txt):
        l = b.split('\n'); n = len(re.findall(HOOGTE, b))
        if n > 1: raise SystemExit(f'ENR 5.4: {n} hoogtes in één blok, een rij is niet herkend: {l[:3]} … {b[-200:]!r}')
        if len(l[0]) > 3 and len(l) > 2 and re.search(HOOGTE, b):
            g = groep.get((l[0][:3], l[1]))
            if g is None: g = groep[(l[0][:3], l[1])] = [l[0][:3], l[1], l[2], []]; blokken.append(g)
            g[3].append(b)
        else: blokken.append([l[0], l[1] if len(l) > 1 else '', l[2] if len(l) > 2 else '', [b]])
    for *l, B in blokken:
        b = '\n'.join(B); H = re.findall(HOOGTE, b); h = max(H, key=lambda q: int(q[0])) if H else None
        P = [(int(e[:3]) + int(e[3:5]) / 60 + float(e[5:]) / 3600, int(n[:2]) + int(n[2:4]) / 60 + float(n[4:]) / 3600) for n, e in re.findall(r'(\d{6}(?:\.\d+)?)N (\d{7}(?:\.\d+)?)E', b)]
        if not h or not P or l[1].startswith('Noordzee'): over += 1; continue
        if not any(3.3 <= x <= 7.3 and 50.7 <= y <= 53.6 for x, y in P): over += 1; continue
        P = [p for i, p in enumerate(P) if p not in P[:i]]
        if len(B) > 1 and '(line)' not in b: P = rondom(P)
        out.append('|'.join([l[0], l[1], NL.get(l[2], 'obstakel'), h[0], max((q[1] for q in H if q[1] != '-'), key=int, default=h[0]), ';'.join(f'{x:.4f},{y:.4f}' for x, y in P)]))
    return out, over


def verschil():
    a, _ = aip(); b = open(PAD, encoding='utf-8').read().strip().split('\n') if os.path.exists(PAD) else []
    return sorted(set(a) - set(b)), sorted(set(b) - set(a)), len(a)


if __name__ == '__main__':
    a, over = aip()
    if '--write' in sys.argv: open(PAD, 'w', encoding='utf-8', newline='\n').write('\n'.join(a) + '\n')
    n, w, t = verschil(); print(f'ENR 5.4: {t} obstakels ({over} overgeslagen: Noordzee of geen plek) · nieuw of gewijzigd {len(n)} · vervallen {len(w)}'); [print('  ', x[:120]) for x in n[:5] + w[:5]]
    sys.exit(1 if n or w else 0)
