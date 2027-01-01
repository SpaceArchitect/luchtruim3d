"""ENR 5.5 (eAIP LVNL) → datablok data/enr55.txt (#17).

Activiteiten met een cirkel: schermvliegen/deltavliegen (lier), zweefvliegen (lierstart),
modelvliegen (UAS) en ULV. Per terrein: positie, straal, bovengrens (GND–top) en operator.

Gebruik:
  git fetch origin data/eaip
  python tools/build_enr55.py [--bbox 3.2,50.7,7.3,53.55] [--check]

Bron: AIP ENR 5.5 (eAIP-spiegel op branch data/eaip). De AIP is leidend.
"""
import math, argparse, html, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOP = {'NIL', 'UDP', 'UAS', 'ULM', 'TWR.', 'HOL', 'SUN', 'SAT', 'FRI', 'PPR.', 'INFO', 'OPR', 'HR'}


def text_of(src):
    s = re.sub(r'<[^>]+>', ' ', src)
    return html.unescape(re.sub(r'\s+', ' ', s))


def dms(v, deg):
    return int(v[:deg]) + int(v[deg:deg + 2]) / 60 + int(v[deg + 2:deg + 4]) / 3600


DAG = {'MON': 'ma', 'TUE': 'di', 'WED': 'wo', 'THU': 'do', 'FRI': 'vr', 'SAT': 'za', 'SUN': 'zo', 'HOL': 'feestdagen'}
MND = {'JAN': 'jan', 'FEB': 'feb', 'MAR': 'mrt', 'APR': 'apr', 'MAY': 'mei', 'JUN': 'jun', 'JUL': 'jul', 'AUG': 'aug', 'SEP': 'sep', 'OCT': 'okt', 'NOV': 'nov', 'DEC': 'dec'}


def uren(rest):
    """kolom 'activity time' van ENR 5.5 in gewone taal en lokale tijd; '' = gewoon UDP. De AIP geeft wintertijd (zomertijd) in UTC: lokaal is dat twee keer dezelfde klok. Onbekende woorden → fout, zodat een nieuwe vorm opvalt."""
    d = r'(?:MON|TUE|WED|THU|FRI|SAT|SUN|HOL)'; m = re.search(rf'(?:^| )((?:(?:\d\d )?(?:{"|".join(MND)})-|{d}[ -]|\d{{4}}-|UDP).*?)(?= (?:Gliding|Paragliding|Hanggliding|UAS|ULM)\b)', rest)
    if not m: return 'tijden staan niet in de AIP'
    s = m[1]
    if s == 'UDP': return ''
    lok = lambda t, u: f'{(int(t[:2]) + u) % 24:02d}:{t[2:]}'
    klok = lambda q, u: [lok(t, u) for t in re.findall(r'\d{4}', q)]
    for w, z in re.findall(r'([^()]*?)\(([^)]*)\)', s):  # wintertijd en zomertijd moeten lokaal dezelfde klok zijn; anders mag de app niet één tijd noemen
        a, b = klok(w, 1), klok(z, 2)
        if a and b and a[-len(b):] != b: raise SystemExit(f'ENR 5.5, zomer en winter verschillen lokaal: {m[1]!r}')
    s = re.sub(r' - \(([^)]*)\)', lambda q: ' ' + re.sub(r'\d{4}', lambda t: lok(t[0], 2), q[1]), s)  # alleen in de zomer
    s = re.sub(r' ?\([^)]*\)', '', s); s = re.sub(r'\b\d{4}\b', lambda t: lok(t[0], 1), s)
    for a, b in (('outside AD OPR HR', 'buiten de openingstijden van het vliegveld'), ('during UDP', 'bij daglicht'), ('Start UDP', 'begin daglicht'), ('end UDP', 'einde daglicht'), ('UDP', 'overdag'), ('H24', 'dag en nacht')): s = s.replace(a, b)
    s = re.sub(r'\b([A-Z]{3})\b', lambda q: {**DAG, **MND}.get(q[1], q[1]), s); s = re.sub(r'(?<=[a-z0-9])-(?=[a-z0-9])', '–', s); s = re.sub(r'(?<!:)\b0(\d) (?=[a-z]{3}\b)', r'\1 ', s)
    dg = r'(?:ma|di|wo|do|vr|za|zo|feestdagen)'
    s = re.sub(rf'(overdag|daglicht|:\d\d) (?=(?:{dg}|\d\d? [a-z]{{3}}–)\b)', r'\1; ', s); s = re.sub(rf'\b{dg}(?: {dg})+\b', lambda q: ', '.join(q[0].split()[:-1]) + ' en ' + q[0].split()[-1], s)
    s = s.replace('.', '').replace('overdag, buiten', 'overdag buiten').strip(' ,')
    if re.search(r'[A-Z]{2}|\(|\d{4}', s): raise SystemExit(f'ENR 5.5, onbekende tijden: {m[1]!r} → {s!r}')
    return s


def parse(t):
    ids = list(re.finditer(r'\((EH[A-Z0-9]+)\)', t))
    out = []
    for i, m in enumerate(ids):
        body = t[m.end():ids[i + 1].start() if i + 1 < len(ids) else len(t)]
        c = re.match(r' Circle, radius ([\d.]+) (M|NM), centre (\d{6})N (\d{7})E\*?\. (\d+) FT (AMSL|AGL) GND (.*)', body)
        if not c:
            # polygonen: zweef- en klimgebieden (bv. TERLET 1, MALDEN AREA) zitten al als luchtruim in de app. Modelvliegen niet (24 dec: Westpoort, Spaarnwoude en
            # Vlaardingen ontbraken) → omsluitende cirkel, vereenvoudigd
            g = re.match(r' ((?:\d{6}N \d{7}E\*?[ .-]*){4,})(\d+) FT (AMSL|AGL) GND (.*)', body)
            if not g or not m.group(1).startswith('EHAAUAV'): continue
            P = [(dms(b, 3), dms(a, 2)) for a, b in re.findall(r'(\d{6})N (\d{7})E', g.group(1))]
            x, y = (min(q[0] for q in P) + max(q[0] for q in P)) / 2, (min(q[1] for q in P) + max(q[1] for q in P)) / 2
            hms = lambda v, w: f'{int(v):0{w}d}{int(v * 60) % 60:02d}{int(v * 3600) % 60:02d}'
            rad = max(math.hypot((q[0] - x) * 69.3, (q[1] - y) * 111.2) for q in P)
            c = re.match(r' Circle, radius ([\d.]+) (M|NM), centre (\d{6})N (\d{7})E\*?\. (\d+) FT (AMSL|AGL) GND (.*)',
                         f' Circle, radius {round(rad * 1000)} M, centre {hms(y, 2)}N {hms(x, 3)}E. {g.group(2)} FT {g.group(3)} GND {g.group(4)}')
        # naam = de hoofdletterwoorden vlak vóór "(EH…)", zonder staartwoorden van de vorige regel
        toks = t[max(0, m.start() - 80):m.start()].split()
        name = []
        for tok in reversed(toks):
            if tok in STOP or not re.fullmatch(r"[A-ZÀ-ÖØ-Þ0-9'\-/().]+", tok) or re.fullmatch(r'[\d.:]+', tok) or tok.endswith('.') and tok != 'ST.':
                break
            name.insert(0, tok)
        rest = c.group(7)
        # de rest loopt door tot de naam van het volgende terrein: die eraf halen
        nxt = ' '.join(t[ids[i + 1].start() - 80:ids[i + 1].start()].split()[-len(name) or -1:]) if i + 1 < len(ids) else ''
        typ = ('gas' if m.group(1).startswith('EHVGAS') else 'hg' if re.search(r'Paragliding|Hanggliding', rest) else
               'gld' if re.search(r'\bGliding\b', rest) else
               'uas' if re.search(r'\bUAS\b', rest) else
               'ulm' if re.search(r'\bULM\b', rest) else None)
        if not typ:
            continue
        r = float(c.group(1)) * (1.852 if c.group(2) == 'NM' else 0.001)
        op = re.split(r' \+31| UDP| \d\d (?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)| MON| WED| FRI| SAT| APR-| 0[0-9]{3}-', rest)[0].strip()
        if op in ('', 'UDP') or re.match(r'^(MON|TUE|WED|THU|FRI|SAT|SUN|UDP|ULM|UAS|Paragliding)\b|^\d', op):
            op = ''
        if typ == 'gas': op = ''
        com = re.search(r'COM CH: (\d{3}\.\d+(?:, ?\d{3}\.\d+)*)', rest)
        out.append(dict(typ=typ, name=' '.join(name).title().replace("'S-", "'s-"), ident=m.group(1),
                        lon=round(dms(c.group(4), 3), 5), lat=round(dms(c.group(3), 2), 5), r=round(r, 3),
                        top=int(c.group(5)), ref=c.group(6), op=op[:60], com=com.group(1) if com else '',
                        nowinch='No winch' in rest, uren='' if typ == 'gas' else uren(rest)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bbox', default='3.2,50.7,7.3,53.55')
    ap.add_argument('--src', default=None, help='pad naar EH-ENR_5.5-en-GB.html (standaard: branch data/eaip)')
    ap.add_argument('--check', action='store_true', help='alleen tonen, data/enr55.txt niet aanpassen')
    a = ap.parse_args()
    x0, y0, x1, y1 = map(float, a.bbox.split(','))
    src = open(a.src, encoding='utf-8').read() if a.src else subprocess.run(
        ['git', 'show', 'origin/data/eaip:eaip/EH-ENR_5.5-en-GB.html'], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    # 25 dec: gasafblaasstations (ENR 5.3 §1.1), zelfde vorm; de andere lijsten van ENR 5.3 (landbouw, helikopters, weerballonnen) niet: te weinig gevolg voor VFR
    gas = [] if a.src else [e for e in parse(text_of(subprocess.run(['git', 'show', 'origin/data/eaip:eaip/EH-ENR_5.3-en-GB.html'], cwd=ROOT, capture_output=True, text=True, check=True).stdout)) if e['typ'] == 'gas']
    rows = [e for e in parse(text_of(src)) + gas if x0 <= e['lon'] <= x1 and y0 <= e['lat'] <= y1]
    rows.sort(key=lambda e: (e['typ'], e['name'], e['ident']))
    lines = ['|'.join(str(e[k]) for k in ('typ', 'name', 'ident', 'lon', 'lat', 'r', 'top', 'ref', 'op', 'com')) + ('|nowinch' if e['nowinch'] else '|' if e['uren'] else '') + ('|' + e['uren'] if e['uren'] else '') for e in rows]
    from collections import Counter
    print(Counter(e['typ'] for e in rows), file=sys.stderr)
    if a.check:
        print('\n'.join(lines)); return
    import datablok  # #17: data/enr55.txt
    datablok.write('enr55', '\n' + '\n'.join(lines) + '\n')
    print(f'{len(rows)} terreinen → data/enr55.txt', file=sys.stderr)


if __name__ == '__main__':
    main()
