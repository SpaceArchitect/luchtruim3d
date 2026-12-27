#!/usr/bin/env python3
"""Spiegel van de relevante eAIP-pagina's (LVNL) per AIRAC → ./eaip/. Draait in GitHub Actions (cloud kan er niet bij).
Kiest de nieuwste editie die vandaag geldt. Alleen standaardbibliotheek."""
import datetime as dt, json, os, re, urllib.parse, urllib.request
ROOT = 'https://eaip.lvnl.nl/'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36 luchtruim3d',
      'Accept-Language': 'nl-NL,nl;q=0.9,en;q=0.8'}
WANT = re.compile(r"^EH-(GEN 0\.\d|GEN 2\.[17]|ENR 1\.\d+|ENR 2\.[12]|ENR 5\.[1-6]|ENR 6\.\d+|AD 2 EH[A-Z]{2} \d+)-en-GB\.html$")  # heel NL (26 nov): alle AD 2-velden, ENR 1.x en ENR 6; GEN 0.x (lijst SUP's, 4 dec); GEN 2.7 = UDP-tijden (#71, 5 dec)
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90) as r: return r.read()
root = get(ROOT).decode('utf-8', 'replace')
eds = sorted(set(re.findall(r'AIRAC AMDT (\d\d)-(\d{4})_(\d{4})_(\d\d)_(\d\d)', root)), key=lambda t: (t[2], t[3], t[4]))
today = dt.date.today().isoformat()
valid = [e for e in eds if f'{e[2]}-{e[3]}-{e[4]}' <= today] or eds
nxt = [e for e in eds if f'{e[2]}-{e[3]}-{e[4]}' > today]
# 18 dec (#1): EAIP_EDITION=next = de eerstvolgende editie (vooraf gepubliceerd) → branch data/eaip-next, zodat de AIRAC-wissel vóór de ingangsdatum kan worden nagelopen
if os.environ.get('EAIP_EDITION') == 'next':
    if not nxt: raise SystemExit('geen volgende editie gepubliceerd')
    valid = nxt[:1]
nr, yr, y, m, d = valid[-1]
print('editie', nr, yr, f'{y}-{m}-{d}')
ed = f'AIRAC AMDT {nr}-{yr}_{y}_{m}_{d}'; base = ROOT + urllib.parse.quote(ed) + '/eAIP/'
menu = get(base + 'menu.html').decode('utf-8', 'replace')
pages = sorted({h for h in re.findall(r"href='([^'#]+)", menu) if WANT.match(h)})
os.makedirs('eaip', exist_ok=True); got, bad = [], []
open(os.path.join('eaip', 'menu.html'), 'w', encoding='utf-8').write(menu)  # #51 (4 dec): menu bewaren, o.a. om de geldende AIP SUP's te vinden
sup = sorted({h for h in re.findall(r"href='([^'#]+)", menu) if re.search(r'SUP', h, re.I)})
pages = sorted(set(pages) | {h for h in sup if h.endswith('.html')})
for p in pages:
    try: open(os.path.join('eaip', p.replace(' ', '_')), 'wb').write(get(base + urllib.parse.quote(p))); got.append(p)
    except Exception as e: bad.append(f'{p}: {e}')
# #51 (4 dec): geldende AIP SUP's (eSUP-menu van dezelfde editie) → eaip/eSUP_*.html
try:
    sb = base.rsplit('eAIP/', 1)[0] + 'eSUP/'; sm = get(sb + 'menu.html').decode('utf-8', 'replace')
    open(os.path.join('eaip', 'eSUP_menu.html'), 'w', encoding='utf-8').write(sm)
    for h in sorted({h for h in re.findall(r"href=['\"]([^'\"#]+\.html)", sm) if 'menu' not in h and not h.startswith('..')}):
        try: open(os.path.join('eaip', 'eSUP_' + h.replace('/', '__').replace(' ', '_')), 'wb').write(get(sb + urllib.parse.quote(h))); got.append('eSUP/' + h)
        except Exception as e: bad.append(f'eSUP/{h}: {e}')
except Exception as e: bad.append(f'eSUP/menu.html: {e}')
# #174 (26 dec, tip Christian): VFR-kaarten per veld (VFR-PROC, VFR-CIR, VAC) → eaip/charts/. De aanvliegroutes van o.a. Maastricht, Eelde en De Kooy staan alleen daarop.
os.makedirs(os.path.join('eaip', 'charts'), exist_ok=True); kaart = set()
for f in os.listdir('eaip'):
    if '-AD_2_' in f: kaart |= set(re.findall(r'href="\.\./(documents/[^"]*(?:VFR|VAC)[^"]*\.pdf)"', open(os.path.join('eaip', f), encoding='utf-8', errors='replace').read()))
for h in sorted(kaart):
    try: open(os.path.join('eaip', 'charts', h.rsplit('/', 1)[1]), 'wb').write(get(base.rsplit('eAIP/', 1)[0] + urllib.parse.quote(h))); got.append(h)
    except Exception as e: bad.append(f'{h}: {e}')
json.dump({'edition': ed, 'effective': f'{y}-{m}-{d}', 'pages': got, 'failed': bad, 'source': base}, open('eaip/meta.json', 'w'), indent=1)
print(ed, len(got), 'pagina\'s', len(bad), 'mislukt')
