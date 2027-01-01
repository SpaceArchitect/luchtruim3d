#!/usr/bin/env python3
"""Controleert de AIP-gegevens in js/aip.js (AIPINFO: frequenties) tegen de eAIP-spiegel (branch data/eaip).
    git fetch origin data/eaip && python tools/aip_check.py
    EAIP_REF=origin/data/eaip-next python tools/aip_check.py   (18 dec: vooraf tegen de eerstvolgende AIRAC)
Per ident: staat de frequentie in het blok van dat luchtruim in ENR 2.1/2.2? Uitvoer: OK / AFWIJKING / NIET GEVONDEN."""
import glob, html, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aip_changes import clean  # vervallen tekst (deletedAIRAC) telt niet mee: 18 dec 'klopte' Lelystad APP tegen de geschrapte tijden
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = tempfile.mkdtemp(); subprocess.run(f'git -C "{ROOT}" archive {os.environ.get('EAIP_REF', 'origin/data/eaip')} eaip | tar -x -C "{d}"', shell=True, check=True)
_C = {}
def rd(f):
    if f not in _C: _C[f] = clean(open(os.path.join(d, 'eaip', f), encoding='utf-8', errors='replace').read())
    return _C[f]
txt = ''
for f in ['EH-ENR_2.1-en-GB.html', 'EH-ENR_2.2-en-GB.html'] + sorted(x for x in os.listdir(os.path.join(d, 'eaip')) if x.startswith('EH-AD_2_EHEH')):
    t = rd(f)
    txt += re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
meta = open(os.path.join(d, 'eaip', 'meta.json')).read()
src = '\n'.join(open(p, encoding='utf-8').read() for p in [os.path.join(ROOT, 'index.html')] + sorted(glob.glob(os.path.join(ROOT, 'js', '*.js'))))  # #54: AIPINFO staat in js/aip.js
info = re.findall(r"(E[HBD][A-Z0-9]+):\{unit:'([^']*)',freq:'([^']*)'", src)
bad = 0
for ident, unit, freq in info:
    if not freq: continue  # geen frequentie (TMZ/ATZ, of 'nog te verifiëren'): niets te toetsen
    if ident == 'EHAMTMZ': txt_ok = '124.300' in open(os.path.join(d, 'eaip', 'EH-ENR_1.2-en-GB.html'), encoding='utf-8', errors='replace').read(); print(('OK          ' if txt_ok else 'AFWIJKING   ') + f'{ident:9} {unit} {freq} (ENR 1.2 FMC)'); bad += 0 if txt_ok else 1; continue
    base = re.sub(r'(\d[A-Z]?)$', '', ident) if re.match(r'EHEH\d', ident) else ident  # Eindhoven TMA 1–4 staan samen
    if re.fullmatch(r'EHMC[A-Z]\d?[ABDE]', ident): base = ident[:-1]  # #53: Nieuw Milligen TMA per klasse gesplitst (EHMCBE = TMA B, deel klasse E)
    m = re.search(r'\(%s\)' % re.escape(base), txt) or (re.search(r'\(%s\)' % re.escape(ident[:4] + 'TMA'), txt) if ident.startswith('EHMC') else None)
    if ident.startswith('EHMCD'): m = re.search(r'NIEUW MILLIGEN TMA D \(EHMC', txt)
    if ident.startswith('EHEH') and ident[4:].isdigit(): m = re.search(r'EINDHOVEN TMA', txt)
    if not m and ident == 'EHEH': m = re.search(r'Eindhoven CTR|EINDHOVEN CTR|CTR Eindhoven', txt)
    blk = txt[m.start():m.start() + 1600] if m else ''  # #53: geen eigen ENR 2.1-blok (CTR alleen in AD 2.17) → AD 2.18 van het veld hieronder
    nxt = blk and re.search(r'[A-Z][A-Z ]+ \((EH[A-Z0-9]{2,})\)', blk[80:])
    blk = blk[:80 + nxt.start()] if nxt else blk
    ok = freq.replace('.', r'\.') and re.search(re.escape(freq), blk)
    if not ok:  # CTR-frequentie staat soms alleen in AD 2.18 van het veld (bv. Lelystad Tower): zoek in die pagina's
        adf = [x for x in os.listdir(os.path.join(d, 'eaip')) if x.startswith('EH-AD_2_' + {'EHSV': 'EHBK'}.get(ident[:4], ident[:4]) + '_')]  # ATZ Schinveld ligt in Maastricht CTR
        adt = ''.join(rd(x) for x in adf)
        ok = bool(adt) and freq in adt and unit.split()[0] in adt
    if not ok and not m: print(f'NIET GEVONDEN  {ident} ({unit} {freq})'); continue
    print(('OK          ' if ok else 'AFWIJKING   ') + f'{ident:9} {unit} {freq}' + ('' if ok else f'  | AIP: {blk[:220]}'))
    bad += 0 if ok else 1
# #53 (4 dec): ook de openingstijden (hrsTxt 'AIP: …') letterlijk tegen de eAIP: AD 2.17/2.18 van het veld of ENR 2.1/2.2.
# Vangt de hele klasse 'tijden overgetypt of verouderd na een AIRAC', niet alleen de steekproef Eelde/De Kooy/Lelystad.
hrs = re.findall(r"(EH[A-Z0-9]+):\{unit:'[^']*',freq:'[^']*',hrsTxt:'AIP: ([^']*)'", src)
if len(info) < 50 or len(hrs) < 20: sys.exit(f'AIPINFO niet gevonden ({len(info)} frequenties, {len(hrs)} tijden): is de tabel verplaatst? Niets getoetst is geen groen.')  # #54: na het verplaatsen meldde deze toets '0 afwijkingen' over 0 regels
ad = {}
nh = 0
for ident, h in hrs:
    if h.strip() == 'H24': continue
    k = ident[:4]
    if k not in ad:
        adf = [x for x in os.listdir(os.path.join(d, 'eaip')) if x.startswith('EH-AD_2_' + k + '_')]
        ad[k] = ''.join(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', rd(x)))) for x in adf)
    hay = ad[k] + ' ' + txt
    fq = dict((i, f) for i, _, f in info).get(ident)  # eigen regel eerst: de tijden moeten vlak vóór déze frequentie staan (Tower en Arrival van één veld verschillen)
    near = [hay[max(0, m.start() - 160):m.start() + 90] for m in re.finditer(re.escape(fq), hay)] if fq else []
    near = [w for w in near if re.search(r'\d{4}-\d{4}|H24', w)]
    parts = [re.sub(r' UTC$', '', p.strip()) for p in h.split('; ')]
    parts = [p for p in parts if p and not re.search(r'[a-z]', p.replace('excluding', ''))]  # alleen letterlijke AIP-tijdtabellen; omschrijvingen (TMZ D) overslaan
    miss = [p for p in parts if p not in hay or (near and re.match(r'EHLE', ident) and not any(p in w for w in near))]
    nh += 1
    if miss:
        bad += 1; print(f'AFWIJKING   {ident:9} tijden niet in de eAIP: {miss}')
# 24 dec (losse AIP-toets): AWY L179 (klasse A) en drie Belgische volumes boven Eijsden ontbraken, want het Geoportaal heeft ze niet en we vergeleken alleen daarmee.
# (1) elk luchtruim dat ENR 2.1 met een ident noemt, staat in data/airspace.txt; (2) de met de hand overgenomen volumes staan nog zo in de AIP; (3) NOTAM-only klopt per TRA/TSA.
from build_airspace import EAIP_EXTRA, G
plat = lambda f: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', rd(f))))
air = {l.split('|')[1]: l.split('|') for l in open(os.path.join(ROOT, 'data', 'airspace.txt'), encoding='utf-8').read().strip().split('\n')}
e21, e52 = plat('EH-ENR_2.1-en-GB.html'), plat('EH-ENR_5.2-en-GB.html')
want = set(re.findall(r'\((E[HBD][A-Z0-9]{2,8})\)(?= (?:\d{6}N|Circle|Lateral|Part|See))', e21)) - {'EHAA'}  # EHAA = de FIR
gap = sorted(i for i in want if i not in air and not any(re.fullmatch(re.escape(i) + r'[A-E]', a) for a in air))
if len(want) < 40: bad += 1; print(f'AFWIJKING   ENR 2.1: maar {len(want)} idents gelezen (opmaak veranderd?)')
for i in gap: bad += 1; print(f'AFWIJKING   {i:9} staat in ENR 2.1, maar niet in de app')
sup = [f for f in os.listdir(os.path.join(d, 'eaip')) if f.startswith('eSUP_28-2026')]
for layer, ident, name, cls, *lim, pts in EAIP_EXTRA:
    if ident == 'EHSUP28': blk = plat(sup[0]) if sup else ''
    else: k = e21.find(f'({ident})'); blk = e21[k:k + 900] if k > 0 else ''
    fl = lambda v, u: f'FL {v:03d}' if u == 'FL' else f'{v} FT'
    mis = [q for q in pts if q != G and q not in blk] + [w for w in ([fl(*lim[3:5])] + ([fl(*lim[:2])] if lim[0] else [])) if w not in blk] + ([f'class: {cls}'] if cls and f'class: {cls}' not in blk else [])
    if mis: bad += 1; print(f'AFWIJKING   {ident:9} {name}: niet (meer) zo in de AIP: {mis}')
aup = re.compile(re.search(r'const AUP_ID=/(.*?)/,', src).group(1)); nt = 0
for i in sorted(a for a in air if re.match(r'EHT(RA|SA)', a)):
    m = re.search(re.escape(i) + r'\b((?:(?!\bEHT(?:RA|SA)\d).)*?)Activated by ([^.]*)\.', e52)
    if not m: continue  # herdenkingsgebieden: ENR 2.2
    nt += 1
    if ('AUP' in m.group(2)) != bool(aup.search(i)): bad += 1; print(f'AFWIJKING   {i:9} AIP: Activated by {m.group(2)}')
if nt < 30: bad += 1; print(f'AFWIJKING   ENR 5.2: maar {nt} TRA/TSA gelezen (opmaak veranderd?)')
# #199: wie geeft toestemming in een TRA of TSA (ENR 5.2, 'unless permission from ...')
wie, cur = {}, None
for q in re.finditer(r"\b(EHT(?:RA|SA)\d+[A-Z]*)\b|unless permission from (?:the )?(.*?)\.", re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', rd('EH-ENR_5.2-en-GB.html'))))):
    if q.group(1): cur = q.group(1)
    elif cur and cur not in wie: wie[cur] = {'MILATCC Schiphol': '', 'military ATS provider': 'militaire verkeersleiding', 'MILATCC Schiphol or Gilze-Rijen TWR': 'Dutch MIL Info of Gilze-Rijen Tower'}.get(q.group(2), '? ' + q.group(2))
app_wie = dict(re.findall(r"(EH[A-Z0-9]+):'([^']+)'", re.search(r'TRA_WIE=\{(.*?)\}', src).group(1)))
for i in sorted(set(wie) | set(app_wie)):
    if i in air and wie.get(i, '') != app_wie.get(i, ''): bad += 1; print(f'AFWIJKING   {i:9} toestemming: AIP {wie.get(i)}, app {app_wie.get(i)}')
print(len(wie), "TRA's en TSA's getoetst op wie toestemming geeft")
# #176: eigen ondergrens van de TMZ's voor schermen zonder motor: getal en 'alleen op werkdagen' per TMZ, en geen TMZ gemist
para = {}
for bk, w, wk in [(q.group(1), q.group(2), q.group(3)) for q in re.finditer(r"\((EH[A-Z]*TMZ[A-Z0-9]*)\)(?:(?!\(EH[A-Z]*(?:TMZ|ATZ)).)*?Lower limit for non-motorised hanggliders and paragliders(?: for EHAATMZD1 and EHAATMZD2 is)? (FL 045|\d+ FT)([^.]*MON-FRI)?", txt)]:
    for q in {'EHAATMZD': ['EHTMZD1', 'EHTMZD2'], 'EHBKTMZ': ['EHBKTMZ1']}.get(bk, [bk]): para[q] = (4500 if w == 'FL 045' else int(w[:-3]), bool(wk))
app_para = {q[0]: (int(q[1]), bool(q[2])) for q in re.findall(r"(EH[A-Z0-9]+):\[(\d+)(,1)?\]", re.search(r'TMZ_PARA=\{(.*?)\}', src).group(1))}
for i in sorted(set(para) | set(app_para)):
    if para.get(i) != app_para.get(i): bad += 1; print(f'AFWIJKING   {i:9} ondergrens schermen: AIP {para.get(i)}, app {app_para.get(i)}')
print(len(para), 'TMZ-ondergrenzen voor schermen getoetst')
# 30 dec (Christian: 'reken in UTC'; 'skeptisch'): R_AIP, TRA/TSA en TMZ staan in Nederlandse tijd. Dat mag alleen zolang winter (UTC+1) en zomer (tussen haakjes, UTC+2) dezelfde Nederlandse tijd geven (GEN 2.1).
wn = 0; twente = 0
for pg in ('EH-ENR_5.1-en-GB.html', 'EH-ENR_5.2-en-GB.html', 'EH-ENR_2.2-en-GB.html'):
    for x in re.finditer(r'(\d{4})\s*-\s*(\d{4})\s*\((?:[A-Z, \-]*?)(\d{4})\s*-\s*(\d{4})\)', plat(pg)):
        wn += 1; w1, w2, z1, z2 = [int(q[:2]) * 60 + int(q[2:]) for q in x.groups()]
        if ((w1 + 60) % 1440, (w2 + 60) % 1440) == ((z1 + 120) % 1440, (z2 + 120) % 1440): continue
        if '2.2' in pg and 'TWENTE' in plat(pg)[max(0, x.start() - 420):x.start()]: twente += 1; continue  # Twente: hrsSched() in js/tijd.js rekent met UTC, winter en zomer apart
        bad += 1; print(f'AFWIJKING   {pg[3:10]} {x[0]}: winter en zomer geven een andere Nederlandse tijd → de app moet hier per seizoen rekenen')
if wn < 80: bad += 1; print(f'AFWIJKING   maar {wn} UTC-tijden gevonden: is de opmaak van ENR 5.1/5.2/2.2 veranderd?')
print(wn, 'UTC-tijden: winter en zomer zijn dezelfde Nederlandse tijd,', twente, 'uitzonderingen bij Twente (rekent per seizoen)')
from build_vrp import verschil  # 24 dec: VFR-meldpunten van alle velden (AD 2)
vn, vw, vt = verschil()
if vn or vw or vt < 40: bad += 1; print(f'AFWIJKING   VFR-meldpunten: {vt} in de AIP, nieuw of gewijzigd {vn}, vervallen {vw}')
from vfr_routes import controleer as vfr_controle  # #174: VFR-aankomst- en vertrekroutes: punten, volgorde en hoogte
vf, vn2 = vfr_controle()
for x in vf: bad += 1; print('AFWIJKING   VFR-route ' + x)
print(vn2, 'VFR-routes getoetst')
wz = open(os.path.join(ROOT, 'data', 'wijzigingen.txt'), encoding='utf-8').read().split('|')[1]  # #24: 'Wat is er veranderd?' hoort bij de AIRAC die nu geldt
if wz not in meta: bad += 1; print(f'AFWIJKING   data/wijzigingen.txt is van AIRAC {wz} → tools/airac_diff.py, en tijden/frequenties als hand-regel (tools/aip_changes.py)')
import build_obstakels  # #166: hoge obstakels (ENR 5.4)
on, ow, ot = build_obstakels.verschil()
if on or ow or ot < 350: bad += 1; print(f'AFWIJKING   obstakels ENR 5.4: {ot} in de AIP, nieuw of gewijzigd {len(on)}, vervallen {len(ow)} → tools/build_obstakels.py --write')
from build_aiptxt import verschil as aip_links  # #211: elke AIP-link landt in de rij van zijn eigen gebied
ln, lf = aip_links()
for x in lf: bad += 1; print('AFWIJKING   AIP-link ' + x + ' → tools/build_aiptxt.py')
print(ln, 'AIP-links nagelopen')
print(f'ENR 2.1: {len(want)} volumes, {len(gap)} ontbreken · {len(EAIP_EXTRA)} met de hand overgenomen · {nt} TRA/TSA op activering')
print(re.search(r'"edition": "([^"]+)"', meta).group(1), '·', len(info), 'frequenties en', nh, 'tijden gecontroleerd,', bad, 'afwijkingen')
sys.exit(1 if bad else 0)
