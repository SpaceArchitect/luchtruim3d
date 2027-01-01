#!/usr/bin/env python3
"""#189 (Christian 28 dec): hoe oud is de NOTAM-lijst (notam/app.json op branch data/nms)? Ouder dan 3 uur → één open issue, weer vers → issue dicht.
Draait in de Actions data-nms en data-aup, dus ook als een van de twee stilvalt.
Gebruik: python tools/nms_vers.py app.json            → minuten sinds het ophalen (999999 = niet te lezen)
         python tools/nms_vers.py app.json --meld     → issue openen of sluiten via gh (GITHUB_REPOSITORY, GH_TOKEN)
         python tools/nms_vers.py --test"""
import datetime as D, json, os, re, subprocess, sys

GRENS, TITEL = 180, 'NOTAM-lijst is verouderd (automatische melding)'


def minuten(pad, nu=None):
    try:
        t = D.datetime.fromisoformat(json.load(open(pad, encoding='utf-8'))['opgehaald'].replace('Z', '+00:00'))
        return int(((nu or D.datetime.now(D.timezone.utc)) - t).total_seconds() // 60)
    except Exception: return 999999


def besluit(m, open_issue):
    if m > GRENS: return None if open_issue else 'open'
    return 'sluit' if open_issue else None


def gh(*a): return subprocess.run(['gh', 'api', *a], capture_output=True, text=True, check=True).stdout


def meld(m):
    R = f"repos/{os.environ['GITHUB_REPOSITORY']}/issues"
    nr = next((i['number'] for i in json.loads(gh(f'{R}?state=open&creator=github-actions[bot]&per_page=100')) if i['title'] == TITEL), None)
    b = besluit(m, nr)
    if b == 'open':
        oud = 'niet te lezen' if m == 999999 else f'{m // 60} uur en {m % 60} minuten oud'
        gh(R, '-f', f'title={TITEL}', '-f', f'body=De lijst op `data/nms` is {oud}. Na 6 uur zegt de app zelf dat hij niets meer weet. Kijk in Actions → data-nms wat er misgaat (#189 in de backlog). Dit issue sluit vanzelf zodra er weer een verse lijst is.')
    elif b == 'sluit':
        gh(f'{R}/{nr}/comments', '-f', f'body=Weer vers: {m} minuten oud.'); gh('-X', 'PATCH', f'{R}/{nr}', '-f', 'state=closed')
    print(f'lijst {m} min oud · issue {nr or "geen"} · {b or "niets te doen"}')


def test():
    import tempfile
    nu = D.datetime(2026, 12, 28, 22, 46, tzinfo=D.timezone.utc)
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, 'a.json'); open(p, 'w').write('{"opgehaald":"2026-12-28T02:58:46Z"}')
        assert minuten(p, nu) == 1187 and besluit(1187, None) == 'open' and besluit(1187, 7) is None  # de 20 uur van 28 dec: één issue, niet elk uur een nieuw
        open(p, 'w').write('<html>403'); assert minuten(p, nu) == 999999
    assert minuten('bestaat-niet') == 999999 and besluit(999999, None) == 'open' and besluit(20, 7) == 'sluit' and besluit(20, None) is None and besluit(GRENS, None) is None
    import fetch_nms as F
    antw = [(403, b'<html><h1>Forbidden</h1></html>'), (403, b'<html></html>'), (200, b'{"access_token":"x"}')]; n = []
    F.ID = F.SECRET = 'x'; F.call = lambda *a, **k: (n.append(1), antw[len(n) - 1])[1]
    assert F.token(3, 0) == 'x' and len(n) == 3, 'na een 403 opnieuw proberen'
    antw[:] = [(403, b'<html></html>')] * 3; n.clear()
    try: F.token(wacht=0); raise AssertionError('een 403 moet een rode run geven')
    except SystemExit: pass
    assert len(n) == 1, 'op dezelfde machine niet blijven proberen (#205)'
    # #205: een mislukte ronde start zelf een nieuwe, op een andere machine, en dat houdt een keer op. Ook: niet sneller dan de limiet (1 vraag per 3 minuten) en klaar voordat de wachter de volgende ronde start
    y = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.github', 'workflows', 'data-nms.yml'), encoding='utf-8').read(); op = y[y.index('\n  opnieuw:'):]
    g = re.search(r"if: failure\(\) && fromJSON\(inputs\.poging \|\| '0'\) < (\d+)", op); z = re.search(r'sleep (\d+)\n', op)
    assert 'needs: fetch' in op and g and 1 <= int(g[1]) <= 4 and '-f poging=$((POGING + 1))' in op and 'keten' not in op, 'mislukte ronde: hooguit 4 nieuwe pogingen, zonder tweede wachter'
    assert z and 180 < int(z[1]) and int(g[1]) * (2 * 190 + int(z[1])) < 3300, 'nieuwe poging te snel, of nog bezig bij de volgende ronde'
    print('nms_vers: groen')


if __name__ == '__main__':
    if '--test' in sys.argv: test()
    else:
        m = minuten(sys.argv[1])
        meld(m) if '--meld' in sys.argv else print(m)
