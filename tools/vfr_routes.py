#!/usr/bin/env python3
"""#174: data/vfrroutes.txt tegen de letterlijke AIP-tekst (AD 2, 'Visual departure/approach procedures'). Verandert niets.
    git fetch origin data/eaip && python3 tools/vfr_routes.py
Per route: staat hij in de AIP, staan alle meldpunten er in dezelfde volgorde bij, en klopt de hoogte. Ook andersom: elke route in de tekst van een veld dat wij tonen, moet in het bestand staan."""
import html, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REF = os.environ.get('EAIP_REF', 'origin/data/eaip')
PUNT = r'(?:ALPHA|BRAVO|ECHO|FOXTROT|GOLF|HOTEL|INDIA|MIKE|NOVEMBER|OSCAR|PAPA|ROMEO|SIERRA|TANGO|UNIFORM|VICTOR|WHISKEY|X-RAY|YANKEE|ZULU)'


def aip(ad):
    t = subprocess.run(['git', 'show', f'{REF}:eaip/EH-AD_2_{ad}_1-en-GB.html'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style).*?</\1>', '', t, flags=re.S))))


def stukken(t):
    """{(soort, naam, baan): (stuk tekst van die route, algemene tekst van de paragraaf)}"""
    i = t.find('VFR reporting points positions'); a = re.search(r'4\.\d(?:\.\d)? (?:Visual departure procedures|VFR outbound)', t[i:]); b = re.search(r'4\.\d(?:\.\d)? (?:Visual approach procedures|VFR inbound)', t[i:]); uit = {}
    if not a or not b: return uit
    e = re.search(r'4\.(?:4|3\.2\.2|3\.2 Aircraft with a MTOM >=)', t[i + b.end():]); dep, arr = t[i + a.start():i + b.start()], t[i + b.start():i + b.end() + (e.start() if e else 4000)]
    for s, blk, w in (('D', dep, 'Departure'), ('A', arr, 'Arrival')):
        K = [m for m in re.finditer(rf'({PUNT}) {w}\b(?! or)', blk) if not re.search(r'\(e\.g\.[^)]*$', blk[max(0, m.start() - 60):m.start()])]
        for k, m in enumerate(K):
            rw = re.findall(r'RWY (\d\d) ' + PUNT + ' ' + w, blk[:m.end()]); uit.setdefault((s, m[1], rw[-1] if rw else ''), (blk[m.end():K[k + 1].start() if k + 1 < len(K) else m.end() + 420], blk))  # eerste vermelding = de beschrijving; later '(MIKE Arrival)' tussen haakjes
    return uit


def controleer():
    R = [l.split('|') for l in open(os.path.join(ROOT, 'data', 'vfrroutes.txt'), encoding='utf-8').read().split('\n') if l and l[0] != '#']; fout = []
    for ad in sorted({r[0] for r in R}):
        t = aip(ad); K = stukken(t); van = {(r[1], r[2], r[3]): r for r in R if r[0] == ad}
        for (s, nm, rwy), r in van.items():
            pts, alt, id_ = r[5].split(','), r[4], f'{ad} {s} {nm} {rwy}'.strip()
            H = [v for k, v in K.items() if k[:2] == (s, nm) and (not rwy or k[2] == rwy)]
            if not H and s == 'A' and ad == 'EHEH':  # de tekst noemt alleen het ingangspunt; volgorde = vertrekroute andersom
                blk = t[t.find('4.3 Visual approach'):][:900]
                if nm not in blk or f'Enter the CTR at {alt} FT AMSL' not in blk: fout.append(f'{id_}: ingangspunt of hoogte niet in de AIP')
                d = next((q for q in R if q[:3] == ['EHEH', 'D', nm]), None)
                if not d or d[5].split(',')[::-1] != pts: fout.append(f'{id_}: niet de omgekeerde vertrekroute')
                continue
            if not H: fout.append(f'{id_}: staat niet (meer) in de AIP'); continue
            for seg, blk in H:
                pos, i = [], 0
                for p in pts:
                    j = seg.find(p, i)
                    if j < 0 and p == nm and s == 'A' and p == pts[0]: j = i  # 'MIKE Arrival, …': het ingangspunt is de naam
                    if j < 0: fout.append(f'{id_}: {p} niet (in deze volgorde) in de tekst: …{seg[:140]}'); break
                    i = j
                if f'{alt} FT AMSL' not in seg and f'{alt} FT AMSL' not in blk: fout.append(f'{id_}: hoogte {alt} ft niet in de AIP')
                andere = {q for q in re.findall(r'\b(\d{3,4}) FT AMSL', seg)}
                if andere and alt not in andere: fout.append(f'{id_}: AIP noemt {sorted(andere)} ft, wij {alt}')
        for s, nm, rwy in K:
            if not any(k[:2] == (s, nm) and k[2] in ('', rwy) for k in van): fout.append(f'{ad} {s} {nm} {rwy}: route in de AIP ontbreekt bij ons')
    return fout, len(R)


if __name__ == '__main__':
    f, n = controleer(); print('\n'.join('AFWIJKING   VFR-route ' + x for x in f)); print(n, 'VFR-routes getoetst,', len(f), 'afwijkingen'); sys.exit(1 if f else 0)
