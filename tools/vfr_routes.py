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


# Velden waar de volgorde (deels) alleen op de VAC-kaart staat: (veld, soort, naam) → zinnen die letterlijk in de AD 2-tekst moeten staan. De hoogte en de lijst met routes komen uit de tekst van de kaart.
KD = lambda s, n, via: [f'{n} {"arrival" if s == "A" else "departure"}: {via}']
BEWIJS = {
    ('EHBK', 'A', 'BRAVO'): ['Enter the CTR at 1800 FT AMSL', '(BRAVO, UNIFORM or ZULU)', 'hold over the points SIERRA, HOTEL or INDIA', 'past the compulsory reporting point GOLF'],
    ('EHBK', 'A', 'ZULU'): ['Enter the CTR at 1800 FT AMSL', '(BRAVO, UNIFORM or ZULU)', 'hold over the points SIERRA, HOTEL or INDIA', 'past the compulsory reporting point GOLF'],
    ('EHBK', 'A', 'UNIFORM'): ['Enter the CTR at 1800 FT AMSL', '(BRAVO, UNIFORM or ZULU)', 'hold over the points SIERRA, HOTEL or INDIA', 'past compulsory reporting point ROMEO'],
    ('EHGG', 'A', 'YANKEE'): ['enter the CTR at 1500 FT AMSL', 'Via YANKEE Arrival', 'reporting point NOVEMBER'],
    ('EHGG', 'A', 'ROMEO'): ['enter the CTR at 1500 FT AMSL', 'Via ROMEO Arrival', 'reporting point TANGO'],
    ('EHGG', 'D', 'X-RAY'): ['Cross PAPA or VICTOR at 1000 FT AMSL', 'X-RAY Departure'],
    ('EHGG', 'D', 'UNIFORM'): ['Cross PAPA or VICTOR at 1000 FT AMSL', 'UNIFORM Departure', 'railway Groningen/Assen via Haren, Glimmen and Tynaarlo shall not be crossed'],
    **{('EHKD', 'A', n): KD('A', n, v) + ['reporting points (see visual approach chart) at 1500 FT AMSL and maintain'] for n, v in (('ECHO', 'proceed via ECHO to BRAVO'), ('OSCAR', 'proceed via OSCAR to HOTEL'), ('WHISKEY', 'proceed via WHISKEY to HOTEL'), ('ZULU', 'proceed via ZULU to ROMEO'), ('FOXTROT', 'at CTR boundary proceed to FOXTROT'), ('MIKE', 'at CTR boundary proceed via MIKE to HOTEL'))},
    **{('EHKD', 'D', n): KD('D', n, v) + ['climb after take-off to 1000 FT AMSL'] for n, v in (('ECHO', 'proceed via BRAVO to ECHO'), ('OSCAR', 'proceed via HOTEL to OSCAR'), ('WHISKEY', 'proceed via HOTEL to WHISKEY'), ('ZULU', 'proceed via ROMEO to ZULU'), ('FOXTROT', 'proceed via FOXTROT to the CTR boundary'), ('MIKE', 'proceed via HOTEL and MIKE to the CTR boundary'))},
    ('EHSE', 'A', 'ZULU'): ['Approach altitude at ZULU shall be 730 FT AMSL', 'From ZULU maintain track 340° MAG until joining downwind'],
    ('EHSE', 'D', 'ECHO'): ['RWY 06 Leave the circuit area via ECHO.'],
    ('EHSE', 'D', 'WHISKEY'): ['follow the highway and climb to 730 FT AMSL. Leave the circuit area via WHISKEY', 'parachute dropping zone'],
}
KAARTDATUM = {'EHBK': '19 MAR 2026', 'EHGG': '19 MAR 2026', 'EHKD': '19 FEB 2026', 'EHSE': '26 NOV 2026'}  # nieuwe kaart: volgorde en (De Kooy) punten opnieuw aflezen
LIJNDATUM = {'EHRD': '19 MAR 2026', 'EHLE': '11 JUN 2026', 'EHBK': '19 MAR 2026', 'EHGG': '19 MAR 2026'}  # nieuwe kaart: tools/vfr_lijn.py --write opnieuw draaien en naast de kaart leggen
VOLGORDE = {('EHBK', 'A', 'BRAVO'): 'BRAVO,SIERRA,GOLF', ('EHBK', 'A', 'ZULU'): 'ZULU,PAPA,VICTOR,INDIA,GOLF', ('EHBK', 'A', 'UNIFORM'): 'UNIFORM,HOTEL,ROMEO', ('EHGG', 'A', 'YANKEE'): 'YANKEE,NOVEMBER', ('EHGG', 'A', 'ROMEO'): 'ROMEO,TANGO', ('EHGG', 'D', 'X-RAY'): 'PAPA,X-RAY', ('EHGG', 'D', 'UNIFORM'): 'VICTOR,UNIFORM'}  # met de hand van de kaart gelezen, 26 dec


def kaart(ad):
    """tekst van de VAC-kaart, of None als pdftotext of de kaart er niet is"""
    try:
        b = subprocess.run(['git', 'show', f'{REF}:eaip/charts/{ad}-VFR-PROC.pdf'], cwd=ROOT, capture_output=True, check=True).stdout
        return re.sub(r'\s+', ' ', subprocess.run(['pdftotext', '-', '-'], input=b, capture_output=True, check=True).stdout.decode('utf-8', 'replace'))
    except (OSError, subprocess.CalledProcessError): return None


def controleer_bewijs(R):
    fout = []
    for ad in sorted({k[0] for k in BEWIJS}):
        t, k = aip(ad), kaart(ad); mijn = {(r[1], r[2]): r for r in R if r[0] == ad and (ad, r[1], r[2]) in BEWIJS}
        for (a, s, nm), zinnen in BEWIJS.items():
            if a != ad: continue
            r = mijn.get((s, nm)); id_ = f'{ad} {s} {nm}'
            if not r: fout.append(f'{id_}: route in de AIP ontbreekt bij ons'); continue
            for z in zinnen:
                if z not in t: fout.append(f"{id_}: AIP-tekst gewijzigd, '{z}' staat er niet meer")
            pts, blok = r[5].split(','), ' '.join(zinnen)
            if ad in ('EHKD', 'EHSE'):
                via = [p for p in re.findall(PUNT, zinnen[0].split(':', 1)[-1])]
                if via != pts: fout.append(f'{id_}: AIP noemt {via}, wij {pts}')
            elif ','.join(pts) != VOLGORDE[(ad, s, nm)]: fout.append(f'{id_}: volgorde wijkt af van de kaart')
            m = re.search(r'(\d{3,4}) FT AMSL', blok)
            if (m[1] if m else '') != r[4]: fout.append(f'{id_}: AIP noemt {m and m[1]} ft, wij {r[4]}')
        if k is None: print(f'LET OP      {ad}: VAC-kaart niet gecontroleerd (geen pdftotext of kaart)'); continue
        if KAARTDATUM[ad] not in k: fout.append(f'{ad}: nieuwe VAC-kaart (wij lazen die van {KAARTDATUM[ad]}): volgorde opnieuw aflezen')
        for nm, w, alt in re.findall(rf'({PUNT}) (ARR|DEP) (\d{{3,4}}) AMSL', k):
            r = next((r for r in R if r[:3] == [ad, w[0], nm]), None)
            if not r or r[4] != alt: fout.append(f'{ad} {w} {nm}: kaart zegt {alt} ft, wij {r and r[4]}')
    return fout


def controleer():
    R = [l.split('|') for l in open(os.path.join(ROOT, 'data', 'vfrroutes.txt'), encoding='utf-8').read().split('\n') if l and l[0] != '#']; fout = []
    fout += controleer_bewijs(R); T = [r for r in R if tuple(r[:3]) not in BEWIJS]
    for ad in sorted({r[0] for r in T}):
        t = aip(ad); K = stukken(t); van = {(r[1], r[2], r[3]): r for r in T if r[0] == ad}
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
    for ad, dat in LIJNDATUM.items():
        k = kaart(ad)
        if k is None: print(f'LET OP      {ad}: lijn van de VAC-kaart niet gecontroleerd (geen pdftotext of kaart)')
        elif dat not in k: fout.append(f'{ad}: nieuwe VAC-kaart (lijn gelezen van die van {dat}): tools/vfr_lijn.py --write')
    return fout, len(R)


if __name__ == '__main__':
    f, n = controleer(); print('\n'.join('AFWIJKING   VFR-route ' + x for x in f)); print(n, 'VFR-routes getoetst,', len(f), 'afwijkingen'); sys.exit(1 if f else 0)
