#!/usr/bin/env python3
"""#174: leest de vorm van de VFR-routes uit de vectorlijnen van de VAC-kaart (eAIP AD 2, rood = aankomst, groen = vertrek) en zet die als 8e veld in data/vfrroutes.txt.
    git fetch origin data/eaip && pip install pymupdf && python3 tools/vfr_lijn.py [--write]
IJking: de blauwe driehoeken van de meldpunten op de kaart tegen hun coördinaten uit AD 2 (data/areadata.txt); de grootste fout staat in de uitvoer.
8e veld: 'lon,lat lon,lat …' van de hele lijn. Blijven recht: EHEH en EHAM (geen rode en groene lijnen op de kaart), EHKD en EHSE (de lijnen zijn recht op de kaart)."""
import heapq, math, os, subprocess, sys
import pymupdf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REF = os.environ.get('EAIP_REF', 'origin/data/eaip'); BEST = os.path.join(ROOT, 'data', 'vfrroutes.txt')
VELDEN = ['EHRD', 'EHLE', 'EHBK', 'EHGG']; TOL = .25  # km: zo ver mag de bewaarde lijn van de kaart af liggen; elk punt wordt een routepunt in de planner
VELD = {'EHLE': (5.5139, 52.4532)}  # ARP: alleen nodig waar een vertrekroute maar één meldpunt heeft en de zijde telt
V = {}
for l in open(os.path.join(ROOT, 'data', 'areadata.txt'), encoding='utf-8'):
    a = l.strip().split('|')
    if a[0] == 'V': V.setdefault(a[4], {})[a[1]] = (float(a[2]), float(a[3]))
KM = lambda p, la0: (p[0] * 111.32 * math.cos(math.radians(la0)), p[1] * 111.2)
af = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])


def lijnen(d, M):
    uit, P = [], []
    for it in d['items']:
        if it[0] == 'l': s = [it[1], it[2]]
        elif it[0] == 'c': s = [pymupdf.Point(*[(1 - t) ** 3 * it[1][i] + 3 * (1 - t) ** 2 * t * it[2][i] + 3 * (1 - t) * t * t * it[3][i] + t ** 3 * it[4][i] for i in (0, 1)]) for t in [k / 8 for k in range(9)]]
        else: continue
        if P and abs(P[-1] - s[0]) < .3: P += s[1:]
        else: uit.append(P); P = list(s)
    uit.append(P); return [[tuple(p * M) for p in P] for P in uit if len(P) > 1]


def lsq(X, Y):  # kleinste kwadraten: Y ≈ c0 + c1 x + c2 y
    A = [[1, x, y] for x, y in X]; N = [[sum(r[i] * r[j] for r in A) for j in range(3)] + [sum(r[i] * y for r, y in zip(A, Y))] for i in range(3)]
    for i in range(3):
        p = max(range(i, 3), key=lambda k: abs(N[k][i])); N[i], N[p] = N[p], N[i]
        for k in range(3):
            if k != i: f = N[k][i] / N[i][i]; N[k] = [a - f * b for a, b in zip(N[k], N[i])]
    return [N[i][3] / N[i][i] for i in range(3)]


def kaart(ad):
    pg = pymupdf.open(stream=subprocess.run(['git', 'show', f'{REF}:eaip/charts/{ad}-VFR-PROC.pdf'], cwd=ROOT, capture_output=True, check=True).stdout, filetype='pdf')[0]; M = pg.rotation_matrix; tri, K = [], {'A': [], 'D': []}
    for d in pg.get_drawings():
        r, c, f = d['rect'], d.get('color'), d.get('fill'); g = f or c
        if g and abs(g[2] - .59) < .03 and g[0] < .05 and 3 < r.width < 14 and 3 < r.height < 14 and 2 <= len(d['items']) <= 4 and all(i[0] == 'l' for i in d['items']):
            P = {(round(q.x, 1), round(q.y, 1)) for i in d['items'] for q in ((i[1] * M), (i[2] * M))}
            if len(P) == 3: tri.append((sum(p[0] for p in P) / 3, sum(p[1] for p in P) / 3))
        if c and d['type'] in ('s', 'fs') and 1 < (d['width'] or 0) < 2.5 and not d['dashes'].startswith(('[ 1.42', '[ 2.83')):
            s = 'A' if c[0] > .8 and c[1] < .2 else 'D' if c[0] < .05 and c[1] > .6 and c[2] < .4 else None
            if s: K[s] += lijnen(d, M)
    w = [(x[4], tuple(pymupdf.Point((x[0] + x[2]) / 2, (x[1] + x[3]) / 2) * M)) for x in pg.get_text('words')]
    return tri, K, w


def ijk(ad, tri, w):  # welke driehoek is welk meldpunt: begin met twee punten (elk paar namen), houd de ijking die de meeste driehoeken verklaart
    la0 = sum(p[1] for p in V[ad].values()) / len(V[ad]); W = {n: KM(p, la0) for n, p in V[ad].items()}; best = None; N = list(W)
    for i, n in enumerate(N):
        for m in N[i + 1:]:
            for s in tri:
                for t in tri:
                    L = af(s, t); D = af(W[n], W[m])
                    if s is t or L < 40 or D < 3: continue
                    k = D / L; dx, dy = t[0] - s[0], -(t[1] - s[1]); ex, ey = W[m][0] - W[n][0], W[m][1] - W[n][1]; h = math.atan2(ey, ex) - math.atan2(dy, dx)
                    if abs((h + math.pi) % (2 * math.pi) - math.pi) > .06: continue  # noord is boven
                    F = lambda p: (W[n][0] + k * (math.cos(h) * (p[0] - s[0]) + math.sin(h) * (p[1] - s[1])), W[n][1] + k * (math.sin(h) * (p[0] - s[0]) - math.cos(h) * (p[1] - s[1])))
                    P = {}
                    for q in tri:
                        z = min(N, key=lambda o: af(W[o], F(q)))
                        if af(W[z], F(q)) < .35: P[z] = q
                    if best is None or len(P) > len(best): best = P
    a, b = lsq(list(best.values()), [W[n][0] for n in best]), lsq(list(best.values()), [W[n][1] for n in best]); F = lambda p: (a[0] + a[1] * p[0] + a[2] * p[1], b[0] + b[1] * p[0] + b[2] * p[1])
    return la0, W, F, {n: af(F(q), W[n]) for n, q in best.items()}


def pad(S, a, b):  # kortste weg van a naar b: langs een getekende lijn telt 1, een sprong over een gat 4×
    N = [a, b]; E = {}
    for P in S:
        i0 = len(N); N += P
        for i in range(i0, len(N) - 1): d = af(N[i], N[i + 1]); E.setdefault(i, []).append((i + 1, d)); E.setdefault(i + 1, []).append((i, d))
    D, V_, H = {0: 0}, {}, [(0, 0)]; klaar = set()
    while H:
        d, i = heapq.heappop(H)
        if i in klaar: continue
        klaar.add(i)
        if i == 1: break
        for j, c in E.get(i, []) + [(j, 4 * af(N[i], N[j])) for j in range(len(N)) if j != i]:
            if d + c < D.get(j, 1e9): D[j] = d + c; V_[j] = i; heapq.heappush(H, (d + c, j))
    i, Q = 1, [1]
    while i: i = V_[i]; Q.append(i)
    return [N[i] for i in Q[::-1]]


def dun(P, tol):
    if len(P) < 3: return P
    a, b = P[0], P[-1]; L = af(a, b) or 1e-9
    def ver(p): t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L / L)); return af(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    i = max(range(1, len(P) - 1), key=lambda k: ver(P[k])); return [a, b] if ver(P[i]) < tol else dun(P[:i + 1], tol)[:-1] + dun(P[i:], tol)


def glad(P):  # geen heen-en-weer: een bocht van meer dan 100° ontstaat alleen waar de lijn even een wachtlus of circuitbocht raakt
    i = 1
    while i < len(P) - 1:
        a, b = (math.atan2(P[i][1] - P[i - 1][1], P[i][0] - P[i - 1][0]), math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]))
        if abs((b - a + math.pi) % (2 * math.pi) - math.pi) > math.radians(100): P = P[:i] + P[i + 1:]; i = max(1, i - 1)
        else: i += 1
    return P


def vorm(S, W, pts, veld=None):
    def bij(n):  # de lijn loopt vaak náást het meldpunt ('abeam'); dichterbij dan 350 m = het punt zelf
        p = W[n]; q = min((q for P in S for q in tussen(P)), key=lambda q: af(p, q)); d = af(p, q); return p if d < .35 or d > 1.6 else q
    def tussen(P): return [(a[0] + (b[0] - a[0]) * k / 10, a[1] + (b[1] - a[1]) * k / 10) for a, b in zip(P, P[1:]) for k in range(11)]
    K = [bij(n) for n in pts]; Q = [K[0]]
    for a, b in zip(K, K[1:]): Q += pad(S, a, b)[1:]
    if veld: Q = pad(S, veld, K[0])[1:]  # vertrek met één meldpunt: de lijn begint bij het circuit
    return K, glad(dun(Q, TOL)) if len(Q) > 1 else Q


if __name__ == '__main__':
    R = [l for l in open(BEST, encoding='utf-8').read().split('\n')]; uit = []; C = {}
    for l in R:
        a = l.split('|')
        if l[:1] in ('', '#') or a[0] not in VELDEN: uit.append(l); continue
        if a[0] not in C:
            tri, K, w = kaart(a[0]); la0, W, F, fout = ijk(a[0], tri, w); C[a[0]] = (la0, W, {s: [[F(p) for p in P] for P in K[s]] for s in K}); print(f"{a[0]}: geijkt op {len(fout)} meldpunten, grootste fout {1000 * max(fout.values()):.0f} m ({max(fout, key=fout.get)}); lijnen A {len(K['A'])}, D {len(K['D'])}")
        la0, W, K = C[a[0]]
        if not K[a[1]]: uit.append('|'.join(a[:7])); continue
        k, Q = vorm(K[a[1]], W, a[5].split(','), KM(VELD[a[0]], la0) if a[1] == 'D' and ',' not in a[5] and a[0] in VELD else None); recht = [W[n] for n in a[5].split(',')]
        lon = lambda p: f"{p[0] / 111.32 / math.cos(math.radians(la0)):.4f},{p[1] / 111.2:.4f}"
        af_ = max(min(af(q, (x[0] + (y[0] - x[0]) * t / 20, x[1] + (y[1] - x[1]) * t / 20)) for x, y in zip(recht, recht[1:] or recht) for t in range(21)) for q in Q)
        print('  ', a[1], a[2], a[3], len(Q), 'punten, verste afstand tot de rechte lijn', round(af_, 1), 'km; naast het meldpunt', [round(af(W[n], p), 1) for n, p in zip(a[5].split(','), k)])
        uit.append('|'.join(a[:7] + [' '.join(lon(p) for p in Q)]) if af_ > .35 else '|'.join(a[:7]))
    if '--write' in sys.argv: open(BEST, 'w', encoding='utf-8').write('\n'.join(uit))
