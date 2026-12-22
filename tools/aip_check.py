#!/usr/bin/env python3
"""Controleert de AIP-gegevens in index.html (AIPINFO: frequenties) tegen de eAIP-spiegel (branch data/eaip).
    git fetch origin data/eaip && python tools/aip_check.py
    EAIP_REF=origin/data/eaip-next python tools/aip_check.py   (18 dec: vooraf tegen de eerstvolgende AIRAC)
Per ident: staat de frequentie in het blok van dat luchtruim in ENR 2.1/2.2? Uitvoer: OK / AFWIJKING / NIET GEVONDEN."""
import html, os, re, subprocess, sys, tempfile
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
src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
info = re.findall(r"(EH[A-Z0-9]+):\{unit:'([^']*)',freq:'([^']*)'", src)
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
        adf = [x for x in os.listdir(os.path.join(d, 'eaip')) if x.startswith('EH-AD_2_' + ident[:4] + '_')]
        adt = ''.join(rd(x) for x in adf)
        ok = bool(adt) and freq in adt and unit.split()[0] in adt
    if not ok and not m: print(f'NIET GEVONDEN  {ident} ({unit} {freq})'); continue
    print(('OK          ' if ok else 'AFWIJKING   ') + f'{ident:9} {unit} {freq}' + ('' if ok else f'  | AIP: {blk[:220]}'))
    bad += 0 if ok else 1
# #53 (4 dec): ook de openingstijden (hrsTxt 'AIP: …') letterlijk tegen de eAIP: AD 2.17/2.18 van het veld of ENR 2.1/2.2.
# Vangt de hele klasse 'tijden overgetypt of verouderd na een AIRAC', niet alleen de steekproef Eelde/De Kooy/Lelystad.
hrs = re.findall(r"(EH[A-Z0-9]+):\{unit:'[^']*',freq:'[^']*',hrsTxt:'AIP: ([^']*)'", src)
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
print(re.search(r'"edition": "([^"]+)"', meta).group(1), '·', len(info), 'frequenties en', nh, 'tijden gecontroleerd,', bad, 'afwijkingen')
sys.exit(1 if bad else 0)
