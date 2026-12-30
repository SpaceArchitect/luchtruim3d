#!/usr/bin/env python3
"""Welke tests raken deze wijziging? Zet de namen uit de gewijzigde regels (functies, constanten, id's, klassen) naast de tests in tools/e2e.py.

  python tools/raakt.py [basis [tot]]    basis = tak of commit om mee te vergelijken (standaard origin/develop)
  python tools/raakt.py --test           zelftest
  python tools/raakt.py --bestaat        roept een test iets aan dat de app niet (meer) heeft? (30 dec: een test van een andere tak kwam mee en kostte een testpoort)

Geeft per test de namen die hij deelt, met de zeldzaamste eerst, en een kant-en-klare -k regel. Een hulpmiddel, geen bewijs: de testpoort draait altijd alles.
Aanleiding (30 dec 2026): d_aip_lesstof en d_aup_status werden lokaal vergeten en kostten elk een extra testpoort van ruim een uur."""
import os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAAK = 25  # een naam die in meer tests staat dan dit, zegt niets (PLANE, NOTICE …)


def tests(src):
    """naam -> tekst van elke test"""
    return {m[1]: re.sub(r'  # .*', '', m[2]) + m[3] for m in re.finditer(r'^async def (d_\w+)(\([^\n]*\n)(.*?)(?=^\S|\Z)', src, re.S | re.M)}


GEWOON = {'replace', 'join', 'random', 'status', 'length', 'filter', 'textContent', 'innerHTML', 'querySelector', 'classList', 'toggle', 'style', 'Math', 'Object', 'Array', 'JSON', 'undefined'}
CODE = re.compile(r'[A-Za-z_$][\w$]*[A-Z_\d][\w$]*|(?<=[#.])[a-z][\w-]{3,}|(?<=id=")[\w-]+')  # geen gewone woorden uit een zin: wel camelCase, HOOFDLETTERS, #id en .klasse
DEF = re.compile(r'(?:function\*?|const|let|,)\s*([A-Za-z_$][\w$]{2,})\s*(?:=(?![=>])|\()')


def namen(oud, nieuw, ervoor=()):
    """namen waar de wijziging in zit: de functie eromheen (zo nodig op een eerdere regel), en code-namen die erbij kwamen of verdwenen"""
    zonder = lambda s: re.sub(r'/\*.*?\*/', ' ', s)
    N = set(CODE.findall(zonder(oud))) ^ set(CODE.findall(zonder(nieuw)))
    for s, t in ((oud, nieuw), (nieuw, oud)):  # de regels zijn lang: alleen het stuk rond het verschil telt
        i = 0
        while i < min(len(s), len(t)) and s[i] == t[i]: i += 1
        N |= set(DEF.findall(s[max(0, i - 1500):i])[-2:])
    for r in reversed(ervoor):  # de functie die eerder begon
        m = re.match(r'\s{0,2}(?:export )?(?:async )?function\*? ([\w$]+)', r)
        if m: N.add(m[1]); break
    return N - GEWOON


def diff(basis, tot=None):
    uit = subprocess.run(['git', '-C', ROOT, 'diff', '-U0', basis] + ([tot] if tot else []) + ['--', 'index.html', 'js'], capture_output=True, text=True, check=True).stdout
    lees = lambda f: (subprocess.run(['git', '-C', ROOT, 'show', f'{tot}:{f}'], capture_output=True, text=True).stdout if tot else open(os.path.join(ROOT, f), encoding='utf-8').read()).split('\n')
    N, oud, nieuw, ervoor = set(), [], [], []
    def leeg():
        for i in range(max(len(oud), len(nieuw))): N.update(namen(oud[i] if i < len(oud) else '', nieuw[i] if i < len(nieuw) else '', ervoor))
        oud.clear(); nieuw.clear()
    for r in uit.split('\n'):
        if '?v=' in r: continue
        if r.startswith('+++'):
            leeg(); bron = lees(r[6:]) if r[4:] != '/dev/null' else []
        elif r.startswith('---'): leeg()
        elif r.startswith('@@'): leeg(); k = int(re.search(r'\+(\d+)', r)[1]); ervoor = bron[max(0, k - 60):k - 1]
        elif r.startswith('-'): oud.append(r[1:])
        elif r.startswith('+'): nieuw.append(r[1:])
    leeg(); return N


def raakt(N, T):
    in_t = {n: [k for k, s in T.items() if re.search(r'(?<![\w$])' + re.escape(n) + r'(?![\w$])', s)] for n in N}
    uit = {}
    for n, ks in in_t.items():
        if 0 < len(ks) <= VAAK:
            for k in ks: uit.setdefault(k, []).append((len(ks), n))
    return sorted(((sum(1 / c for c, _ in v), k, [n for _, n in sorted(v)]) for k, v in uit.items()), reverse=True)


def bestaat():
    app = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read(); app = app[app.index('window.__vfr={'):]
    test = open(os.path.join(ROOT, 'tools', 'e2e.py'), encoding='utf-8').read()
    uit = []
    for n in sorted(set(re.findall(r'(?<![\w.])v\.([A-Za-z_]\w+)\(', test))):
        if re.search(r'v\.' + n + r'(?:&&|\?)', test): continue  # de test vraagt zelf eerst of het bestaat
        if not re.search(r'(?<![\w$])' + n + r'(?![\w$])', app): uit.append(n)
    return uit


if __name__ == '__main__':
    if '--bestaat' in sys.argv:
        u = bestaat(); print('✗ de tests roepen iets aan dat niet op __vfr staat: ' + ', '.join(u) if u else '✓ alles wat de tests aanroepen, bestaat'); sys.exit(1 if u else 0)
    if '--test' in sys.argv:
        T = tests("async def d_een(a):\n    await a.ev('v.showInfo([f])')\n\nasync def d_twee(a):\n    await a.ev('v.rbShow()')\n\nasync def d_drie(a): await d_een(a)\nX = 1\n")
        assert set(T) == {'d_een', 'd_twee', 'd_drie'}, T.keys()
        N = namen("let q=1;function showInfo(L){return tekst(L);}", "let q=1;function showInfo(L){return kort(L);}")
        N |= namen('  a(b);', '  a(c);', ['function rbShow(){', '  x();'])
        assert 'showInfo' in N and 'rbShow' in N and [k for _, k, _ in raakt(N, T)] == ['d_twee', 'd_een'], N
        print('✓ zelftest'); sys.exit()
    arg = [x for x in sys.argv[1:] if not x.startswith('-')] + ['origin/develop']
    R = raakt(diff(arg[0], arg[1] if len(arg) > 2 else None), tests(open(os.path.join(ROOT, 'tools', 'e2e.py'), encoding='utf-8').read()))
    print('\n'.join(f'{k:32} {", ".join(ns[:6])}' for w, k, ns in R))
    print(f'\n{len(R)} tests\n-k "' + '|'.join('=' + k for _, k, _ in R) + '"')
