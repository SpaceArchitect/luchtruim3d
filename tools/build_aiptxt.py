#!/usr/bin/env python3
"""AIP-verwijzingen voor de briefingvlucht (#66, Christian 6 dec): per luchtruimvolume en ENR 5.5-terrein
de eAIP-pagina van de geldende AIRAC, een anker en een tekstfragment dat echt op die pagina staat
(de link scrolt ernaartoe en markeert het: URL text fragment #:~:text=).

Bron: de eAIP-spiegel op branch data/eaip (tools/fetch_eaip.py). Draai bij elke AIRAC-wissel:
    git fetch origin data/eaip && python3 tools/build_aiptxt.py
Schrijft data/aiptxt.txt:
    #edition|AIRAC AMDT 12-2026_2026_11_26|2026-11-26
    ident|pagina|anker|tekst[|wat er direct op volgt]      (pagina 'SUP 28/2026' = een AIP SUP; het anker is dan zijn map)
    python3 tools/build_aiptxt.py --check   # alleen nalopen: landt elke link in de rij van zijn gebied? (exit 1 als niet)
    python3 tools/build_aiptxt.py --test    # zelftest zonder spiegel (draait in de suite: d_aip_landt)

#211 (Christian 30 dec: CTR Eindhoven opende een alinea over drones): een browser springt naar de EERSTE plek waar de tekst staat, en dat was soms een andere rij of de inleiding. Nu zoeken we eerst de kop van de rij
('EINDHOVEN CTR (EHEH)' of 'EHP25 DRAKENSTEIJN CASTLE') en kiezen dan een tekst waarvan de eerste treffer precies die kop is. Staat de naam eerder op de pagina, dan gaat mee wat er direct op volgt.
Lukt dat voor één gebied niet, dan stopt het script en blijft het oude bestand staan.
Alleen standaardbibliotheek.
"""
import json, os, re, subprocess, sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.environ.get('EAIP_REF', 'origin/data/eaip')  # zelfde als aip_check.py
PAGE = {'CTR': 'ENR 2.1', 'TMA': 'ENR 2.1', 'CTA': 'ENR 2.1', 'ATZ': 'ENR 2.2', 'RMZ': 'ENR 2.2', 'TMZ': 'ENR 2.2',
        'P': 'ENR 5.1', 'R': 'ENR 5.1', 'D': 'ENR 5.1', 'TRA': 'ENR 5.2', 'TSA': 'ENR 5.2', 'UAS': 'ENR 5.2',
        'LFA': 'ENR 5.2', 'PJA': 'ENR 5.5', 'GLD': 'ENR 5.5', 'CLIMB': 'ENR 5.5'}


def show(path):
    try:
        return subprocess.run(['git', 'show', f'{REF}:{path}'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    except subprocess.CalledProcessError:
        return None


RIJ, REGEL = '\x1f', '\x1e'  # grens van een cel, rij of alinea (daar past een tekst niet overheen) en een regeleinde binnen een cel. Chromium vindt een tekst ook niet over een regeleinde heen (nagekeken 1 jan); wat er direct op volgt (na) mag wel op de volgende regel staan
BLOK = ('td', 'th', 'tr', 'p', 'div', 'table', 'li')


class Lezer(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.t, s.stil = [], 0
    def handle_starttag(s, tag, a):
        if tag in ('script', 'style'): s.stil += 1
        if tag == 'br' or tag in BLOK: s.t.append(REGEL if tag == 'br' else RIJ)
    def handle_endtag(s, tag):
        if tag in ('script', 'style'): s.stil -= 1
        if tag in BLOK: s.t.append(RIJ)
    def handle_data(s, d):
        if not s.stil: s.t.append(d)


def lees(raw):
    """HTML -> tekst zoals de browser hem doorzoekt: één spatie, met de grenzen van cellen en regels erin"""
    p = Lezer(); p.feed(raw); t = re.sub(r'[ \t\r\n\xa0]+', ' ', ''.join(p.t))
    return re.sub(r' ?([\x1e\x1f])[\x1e\x1f ]*', lambda m: RIJ if RIJ in m[0] else REGEL, t)


_cache = {}


def text(page):
    if page not in _cache:
        raw = show('eaip/EH-' + page.replace(' ', '_') + '-en-GB.html')
        _cache[page] = None if raw is None else lees(raw)
    return _cache[page]


woord = lambda s: r'(?<![A-Za-z0-9])' + re.escape(s) + r'(?![A-Za-z0-9])'


def treffer(t, tekst, na=''):
    """Waar de browser landt: de eerste plek met deze tekst (hoofdletters maken niet uit, op woordgrenzen) en, als dat erbij staat, direct gevolgd door na. -1 = nergens."""
    m = tekst and re.search(woord(tekst) + (r'[ \x1e\x1f]*(?<![A-Za-z0-9])' + woord(na).split(')', 1)[1] if na else ''), t, re.I)
    return m.start() if m else -1


def kop(t, idents, na=0):
    """(begin, tekst, rest) van de kop van de rij: 'NAAM (IDENT)', 'IDENT NAAM', of een rij met alleen 'IDENT' en coördinaten. None = geen eigen rij."""
    g = '[\x1e\x1f]'
    for i in idents:
        for m in re.finditer(rf'(?<={g})([^\x1e\x1f]+)([ \x1e\x1f])(\({re.escape(i)}\))', t[na:]):
            return na + m.start(1), m[1].strip(), m[3], m[2] == ' '
        for m in re.finditer(rf'(?<={g}){re.escape(i)}(?![A-Za-z0-9])(?! has )([^\x1e\x1f]*)', t[na:]):
            return na + m.start(), m[0].strip(), '', True
    return None


def landt(t, k):
    """(tekst, na) waarvan de eerste treffer de kop k is. Staat de ident in dezelfde regel, dan gaat hij mee: die is uniek, ook als een volgende AIRAC de naam eerder op de pagina zet (en #218 eist per veld zijn eigen ident). Anders alleen de naam, dan met de ident als vervolg in de volgende cel, dan met het eerste woord dat op de kop volgt."""
    begin, naam, rest, cel = k
    kort = naam.split(' ')[0]; v = re.findall(r'\w+', t[begin + len(naam):begin + len(naam) + 30])
    for tekst, na in ([(f'{naam} {rest}', '')] if rest and cel else []) + [(naam, '')] + ([(naam, rest)] if rest and not cel else []) + ([] if rest else [(kort, '')] + ([(naam, v[0])] if v else [])):
        if treffer(t, tekst, na) == begin: return tekst, na
    return None


def namen(ident):
    """EHMCC2DU, EHLE1T, EHMCD2B: delen van een gebied dat in de AIP één rij heeft"""
    o = [ident]
    while len(o) < 4 and len(o[-1]) > 4: o.append(o[-1][:-1])
    return o


def gebied(L, ident, name, ad):
    """-> (pagina, anker, tekst, na) of None"""
    if ident.startswith('EHSUP'):  # tijdelijk gebied: staat in een AIP SUP, niet in ENR 5.1
        d = [f for f in sups() if f.startswith(ident[5:7] + '-')]
        return (f'SUP {d[0][:2]}/{d[0][3:7]}', d[0], '', '') if len(d) == 1 else None
    ic, P = ident[:4], []
    if L in ('CTR', 'ATZ') and ic in ad: P.append((f'AD 2 {ic} 1', 'AD2.17_TITLE', 'AD 2.17 AIR TRAFFIC SERVICES AIRSPACE'))
    P.append(('ENR 5.5' if ident.startswith('EHAASFLA') else 'ENR 2.2' if re.fullmatch(r'EHTSA(1[6-9]|2[0-478])[AB]?', ident) else PAGE.get(L, 'ENR 2.1'), '', ''))  # bij Teuge, Twente en Budel staat de ATZ niet in AD 2.17 (daar NIL of de AFIZ) maar in ENR 2.2
    for page, anker, vanaf in P:
        t = text(page) or ''; na = t.find(vanaf) if vanaf else 0
        t = t[:t.find('AD 2.18 ', na)] if vanaf else t; k = na >= 0 and kop(t, namen(ident), na); p = k and landt(t, k)
        if p: return (page, anker, *p)
    return None


def sups():
    if 'SUP' not in _cache:
        r = subprocess.run(['git', 'ls-tree', '--name-only', REF, 'eaip/'], cwd=ROOT, capture_output=True, check=True).stdout.decode()
        _cache['SUP'] = re.findall(r'eSUP_(\d\d-\d{4}\S*?)__EH-SUP-en', r)
    return _cache['SUP']


def maak():
    """-> (regels, [wat geen eigen rij heeft])"""
    meta = show('eaip/meta.json')
    if not meta: sys.exit('geen eAIP-spiegel: git fetch origin data/eaip')
    meta = json.loads(meta); ad = {m.group(1) for p in meta['pages'] for m in [re.match(r'EH-AD 2 (EH[A-Z]{2}) 1-en-GB\.html$', p)] if m}
    R, mis = [f"#edition|{meta['edition']}|{meta['effective']}"], []
    lijst = lambda n: [l.split('|') for l in open(os.path.join(ROOT, 'data', n), encoding='utf-8').read().strip().split('\n')]
    def erbij(ident, g):
        if g: R.append('|'.join([ident, *g]).rstrip('|') if g[3] else '|'.join([ident, *g[:3]]))
        else: mis.append(ident)
    for f in lijst('airspace.txt'): erbij(f[1], gebied(f[0], f[1], f[2], ad))
    for f in lijst('enr55.txt'):
        pag = 'ENR 5.3' if f[0] == 'gas' else 'ENR 5.5'; t = text(pag) or ''; k = kop(t, [f[2]]); p = k and landt(t, k); erbij(f[2], p and (pag, '', *p))
    # ENR 5.4: de app maakt deze link zelf uit obstakels.txt (nummer, direct gevolgd door de plaats). Hier alleen het nummer als de rij anders heet: een park met een regel per molen (658WTB1)
    t = text('ENR 5.4') or ''
    for f in lijst('obstakels.txt'):
        if len(f) > 6: continue  # tijdelijk: opent zijn eigen SUP
        m = re.search(rf'(?<=\x1f){f[0]}([A-Z]\w*)?\x1f{re.escape(f[1])}(?=[\x1e\x1f])', t)
        if not m or treffer(t, f[0] + (m[1] or ''), f[1]) != m.start(): mis.append('OB' + f[0])
        elif m[1]: R.append(f'OB{f[0]}|ENR 5.4||{f[0]}{m[1]}|{f[1]}')
    return R, mis


def zelftest():
    H = '<p>Within Eindhoven CTR or Gilze CTR contact us.</p><table><tr><td>EINDHOVEN CTR<br>(EHEH)<br> 513853N</td></tr><tr><td>GILZE CTR (EHGR)</td></tr><tr><td>Gilze CTR</td></tr><tr><td>SCHIPHOL TMA 3, 4 and 5 are excluded</td></tr><tr><td>EHP1, EHP25, etc.</td></tr>' \
        '<tr><td>SCHIPHOL TMA 3</td></tr><tr><td>(EHAM3)</td></tr><tr><td><b>EHP25 CASTLE</b><br>Circle</td></tr><tr><td>EHTRA10A has FBZ</td></tr><tr><td>EHTRA10A<br>534000N</td></tr></table>'
    t = lees(H); wil = {'EHEH': ('EINDHOVEN CTR', '(EHEH)'), 'EHGR': ('GILZE CTR (EHGR)', ''), 'EHAM3': ('SCHIPHOL TMA 3', '(EHAM3)'), 'EHP25': ('EHP25 CASTLE', '')}
    for i, w in wil.items(): assert landt(t, kop(t, namen(i))) == w, (i, kop(t, namen(i)), landt(t, kop(t, namen(i))))
    assert treffer(t, 'EINDHOVEN CTR') < t.find('EINDHOVEN CTR'), 'de eerste treffer telt, ook in een andere alinea'
    assert kop(t, ['EHP99']) is None, 'geen eigen rij moet opvallen'; assert landt(t, kop(t, ['EHTRA10A'])) == ('EHTRA10A', '534000N'), 'een verwijzing in een inleiding is geen rij'
    assert treffer(t, 'CTR (EHEH) 513853N SCHIPHOL') == -1, 'een tekst past niet over een celgrens'
    print('zelftest goed')


def verschil():
    """voor aip_check.py: (links, [afwijkingen]): gebieden zonder eigen rij en regels die niet meer kloppen met de AIP"""
    R, mis = maak(); oud = set(open(os.path.join(ROOT, 'data', 'aiptxt.txt'), encoding='utf-8').read().strip().split('\n'))
    return len(R) - 1, [f'{i} heeft geen eigen rij' for i in mis] + [f'nieuw: {l}' for l in R if l not in oud] + [f'vervallen: {l}' for l in oud if l not in R]


def main():
    if '--test' in sys.argv: return zelftest()
    if '--check' in sys.argv:
        n, d = verschil(); print(f'{n} links, {len(d)} afwijkingen' + ''.join('\n  ' + x for x in d[:12])); sys.exit(1 if d else 0)
    R, mis = maak(); pad = os.path.join(ROOT, 'data', 'aiptxt.txt')
    if mis: sys.exit(f'{len(mis)} links landen niet in hun eigen rij: ' + ' '.join(mis[:40]))
    open(pad, 'w', encoding='utf-8', newline='\n').write('\n'.join(R) + '\n'); print(R[0], len(R) - 1, 'links, elk in zijn eigen rij')


if __name__ == '__main__':
    main()
