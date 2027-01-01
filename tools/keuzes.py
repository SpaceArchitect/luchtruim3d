"""Keuzes van Christian (#221: 'opgeloste bugs komen terug'). Elke keuze staat in tools/keuzes.json met de test die hem bewaakt: 'woorden' is een letterlijk citaat uit LOG, CLAUDE.md of een test, 'melding' is samengevat.

Oorzaak van het terugkomen: een latere ronde paste de test aan het nieuwe gedrag aan, en niemand zag dat die test een keuze van Christian was (AIP-link per veld: hersteld op 30 dec, anderhalf uur later weg, test omgedraaid).
Daarom heeft elke test hier een vingerafdruk. Verandert de test, dan is dit rood tot je vastlegt waarom:
  python tools/keuzes.py                                     # controle (ook in de suite: d_keuzes)
  python tools/keuzes.py --vast d_naam "wat en waarom"       # de keuze zelf blijft gelijk, alleen de meting veranderde
  python tools/keuzes.py --vast d_naam "akkoord Christian <datum, waar>: ..."   # de keuze zelf verandert: alleen met zijn akkoord
De reden komt in keuzes.json en is dus zichtbaar in de pull request.
"""
import datetime, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAD = os.path.join(ROOT, 'tools', 'keuzes.json')


def bron():
    """naam → broncode van elke test, zonder witruimte aan de regeleinden"""
    src = open(os.path.join(ROOT, 'tools', 'e2e.py'), encoding='utf-8').read()
    return {m[1]: re.sub(r'[ \t]+$', '', m[0], flags=re.M).strip() for m in re.finditer(r'^async def (d_[a-z0-9_]+).*\n(?:(?:[ \t].*)?\n)*', src, re.M)}


def vinger(code): return hashlib.sha256(code.encode()).hexdigest()[:12]


def lees(): return json.load(open(PAD, encoding='utf-8'))


def schrijf(D):
    rij = lambda o: json.dumps(o, ensure_ascii=False)
    with open(PAD, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n "keuzes": [\n  ' + ',\n  '.join(map(rij, D['keuzes'])) + '\n ],\n "tests": {\n  ' + ',\n  '.join(f'{rij(k)}: {rij(v)}' for k, v in sorted(D['tests'].items())) + '\n }\n}\n')


def fouten(D=None, src=None):
    D, src, uit = D or lees(), src or bron(), []
    sys.path.insert(0, os.path.join(ROOT, 'tools')); import bugregister
    draait, genoemd = bugregister.suite_tests(), {}
    for k in D['keuzes']:
        if not ((k.get('woorden') or k.get('melding')) and k.get('keuze') and k.get('datum') and k.get('tests')): uit.append(f'onvolledige keuze: {k}')
        for t in k.get('tests', []): genoemd.setdefault(t, k)
    for t, k in genoemd.items():
        w = f"bewaakt een keuze van Christian ({k['datum']}: {k.get('woorden') or k['melding']})"
        if t not in draait: uit.append(f'{t} {w}, maar draait niet (meer) in de suite'); continue
        v = D['tests'].get(t, {}).get('vinger')
        if v != vinger(src[t]): uit.append(f'{t} {w} en is veranderd. Blijft de keuze gelijk? python tools/keuzes.py --vast {t} "waarom". Verandert de keuze: eerst zijn akkoord.')
    uit += [f'{t} staat in "tests" maar hoort bij geen keuze' for t in D['tests'] if t not in genoemd]
    return uit


def main():
    D = lees()
    if sys.argv[1:2] == ['--vast']:
        if len(sys.argv) != 4 or len(sys.argv[3]) < 12: print('gebruik: --vast d_naam "reden"'); return 2
        t, src = sys.argv[2], bron()
        if t not in src or not any(t in k['tests'] for k in D['keuzes']): print(f'{t}: geen test bij een keuze'); return 2
        r = D['tests'].setdefault(t, {}); r['vinger'] = vinger(src[t]); r.setdefault('gewijzigd', []).append(f'{datetime.date.today()}: {sys.argv[3]}'); schrijf(D); print(f'✓ {t} vastgelegd'); return 0
    F = fouten(D); print(f"keuzes: {len(D['keuzes'])} van Christian, {len(D['tests'])} tests, {len(F)} fout"); [print('FOUT', f) for f in F]
    return 1 if F else 0


if __name__ == '__main__': sys.exit(main())
