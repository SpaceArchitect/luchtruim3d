#!/usr/bin/env python3
"""Rondgang: vóór elke livegang is overal geklikt (Christian 2 jan: 'ik wil dat iemand echt overal rondklikt en alles uitprobeert vóór iedere livegang, zodat ik niet steeds de aangewezen persoon ben om alle bugs te vinden').
Een afspraak alleen hielp niet: 'speel de app vóór livegang' stond al sinds 30 dec in UX-TESTEN en werd overgeslagen. Daarom een slot: docs-check op een PR naar main draait --check.

  python tools/rondgang.py --vast <gebied> "wat is gedaan, hoeveel gevonden, wat is hersteld"     legt vast tegen de app zoals hij nu is
  python tools/rondgang.py --check                                                                 rood als een gebied ontbreekt, te oud is, of de app daarna nog is veranderd zonder nakijken
  python tools/rondgang.py --test                                                                  zelftest

Gebieden en opdrachten voor de testers: docs/UX-TESTEN.md, 'Rondgang'. 'na' = na de laatste reparatie zelf nog eens gekeken; die hoort bij de app die live gaat."""
import datetime, hashlib, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PAD = os.path.join(ROOT, 'docs', 'rondgang.json'); DAGEN = 4
GEBIED = {'vliegen': 'tools/rondvlucht.py, alle ritten, bladen bekeken', 'kaart': 'tester: kaart, sonde, zoeken, tijd, Weergave', 'lessen': 'tester: missies, radio, quiz, rondleiding, lessen maken', 'planner': 'tester: route, omweg, briefing, PDF', 'na': 'na de laatste reparatie: wat geraakt is opnieuw bekeken'}


def app():  # alles wat de gebruiker krijgt, behalve wat vanzelf ververst
    h = hashlib.sha256(); F = [f for f in ('index.html', 'sw.js', 'over.html', 'manifest.webmanifest') if os.path.exists(os.path.join(ROOT, f))]
    for d in ('js', 'data'): F += sorted(os.path.relpath(os.path.join(p, f), ROOT) for p, _, N in os.walk(os.path.join(ROOT, d)) for f in N)
    for f in F: h.update(f.replace(os.sep, '/').encode()); h.update(open(os.path.join(ROOT, f), 'rb').read().replace(b'\r\n', b'\n'))
    return h.hexdigest()[:12]


def keur(d, nu, versie):
    fout = [f'{g}: niet gedaan ({w})' for g, w in GEBIED.items() if g not in d]
    fout += [f"{g}: {d[g]['datum']} is ouder dan {DAGEN} dagen" for g in GEBIED if g in d and (nu - datetime.date.fromisoformat(d[g]['datum'])).days > DAGEN]
    fout += [f'{g}: verslag ontbreekt' for g in GEBIED if g in d and len(d[g].get('verslag', '')) < 25]
    if 'na' in d and d['na']['app'] != versie: fout.append('de app is veranderd na de rondgang: bekijk wat geraakt is opnieuw en leg het vast met --vast na')
    return fout


def main(a):
    nu = datetime.date.today()
    if '--test' in a:
        goed = {g: {'datum': '2027-01-02', 'app': 'x', 'verslag': 'dertig tekens of meer verslag hier'} for g in GEBIED}; dag = datetime.date(2027, 1, 3); assert not keur(goed, dag, 'x')
        assert keur({k: v for k, v in goed.items() if k != 'planner'}, dag, 'x') and keur(goed, dag, 'y') and keur(goed, datetime.date(2027, 1, 9), 'x') and keur({**goed, 'kaart': {**goed['kaart'], 'verslag': 'ok'}}, dag, 'x'); print('✓ zelftest rondgang'); return 0
    d = json.load(open(PAD, encoding='utf-8')) if os.path.exists(PAD) else {}
    if '--vast' in a:
        g, v = a[a.index('--vast') + 1:][:2]; assert g in GEBIED and len(v) >= 25, f'gebied uit {list(GEBIED)}, met een echt verslag'; d[g] = {'datum': nu.isoformat(), 'app': app(), 'verslag': v}
        open(PAD, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n'); print(f'✓ {g} vastgelegd op {app()}'); return 0
    f = keur(d, nu, app()); print('\n'.join('RONDGANG: ' + x for x in f) or '✓ overal rondgeklikt, op de app die live gaat'); return 1 if f else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
