#!/usr/bin/env python3
"""#46 deel 1 (go 16 dec, #105): ruwe NMS-uitvoer (notam/AAAA-MM-DD.json van fetch_nms.py) → compact notam/app.json voor de app.
Alleen FIR EHAA, alleen luchtruim (Q-code QR*) en waarschuwingen (QW*): dat zijn de NOTAMs die een volume of een gevaar in de lucht betekenen.
#188: ook wat een CTR verandert: QAC* (de CTR zelf), QFALC (veld gesloten) en QFAAH (andere openingstijden). Die krijgen 'ad' (ICAO-code van het veld) en geen plek: de app koppelt ze aan de CTR en tekent ze nooit als cirkel.
En wat een TMA verandert voor VFR: QAT* (de TMA zelf) en QSC*/QSE* (verkeersleiding of vluchtinformatie), alleen als regel E een TMA noemt. Ook zonder plek: de app koppelt ze op naam.
Weg: NOTAMC (type C), trigger-/vervolgcodes (..TT, ..XX, ..CN, ..CC), verlopen NOTAMs. Van de obstakels (QOB) alleen die met een hoogte in de tekst; volledig is dat niet: #105 vond een gat (B895/25).
Per NOTAM: nummer, Q-code, onder/boven (tekst + ft AMSL bij benadering), geldig van/tot, schema (regel D), regel E, middelpunt + straal (Q-regel),
en de idents van bestaande volumes die regel E noemt (EHTRA83, EHR2A, …): die koppelt de app aan het volume. Een uitzondering ('EHR66 EXCLUDED') staat er ook in; js/notam.js haalt die eruit.
ToS (KENNIS): de bron niet 'FAA' noemen. Gebruik: python tools/build_notam_app.py notam/2026-12-18.json [uit.json] [--nu ISO]"""
import datetime, html, json, re, sys

IDENT = re.compile(r'\bEH(?:TRA|TSA|R|D|P)\d+[A-Z]?\b')
VELD = re.compile(r'^Q(?:AC..|FALC|FAAH)$')  # zelfde als ntVeld in js/notam.js
OBST = re.compile(r'^QOB..$')  # zelfde als ntOb in js/notamvorm.js; de app leest hoogte en plek uit de tekst en houdt alleen de hoge over
DIENST = re.compile(r'^Q(?:AT|SC|SE)..$')  # zelfde als ntDienst in js/notam.js


def ft(lim, fl):
    s = (lim or '').upper().replace(' ', '')
    if s in ('GND', 'SFC'): return 0
    if s == 'UNL': return 99900
    m = re.match(r'^FL(\d+)$', s)
    if m: return int(m.group(1)) * 100
    m = re.match(r'^(\d+)FT(AMSL|AGL)?$', s)
    if m: return int(m.group(1))  # AGL ≈ AMSL in NL (laag land); de tekst blijft erbij staan
    try: return int(fl) * 100
    except (TypeError, ValueError): return None


def latlon(c):
    m = re.match(r'^(\d{2})(\d{2})([NS])(\d{3})(\d{2})([EW])$', c or '')
    if not m: return None
    la = int(m.group(1)) + int(m.group(2)) / 60; lo = int(m.group(4)) + int(m.group(5)) / 60
    return [round(-la if m.group(3) == 'S' else la, 4), round(-lo if m.group(6) == 'W' else lo, 4)]


def build(raw, nu):
    out = []
    for p in raw.get('pages', []):
        for f in (p.get('data') or {}).get('geojson', []):
            n = f['properties']['coreNOTAMData']['notam']; q = n.get('selectionCode') or ''
            if n.get('affectedFir') != 'EHAA' or n.get('type') == 'C' or len(q) != 5 or not (q[1] in 'RW' or VELD.match(q) or DIENST.match(q) or OBST.match(q)) or q[3:] in ('TT', 'XX', 'CN', 'CC'): continue
            end = n.get('effectiveEnd') or ''
            if end and end[:4].isdigit() and end < nu: continue
            e = html.unescape(n.get('text') or '').replace('\r\n', ' ').strip()
            c = latlon(n.get('coordinates')); r = (n.get('radius') or '').strip()
            if DIENST.match(q):
                if not re.search(r'\bTMA', e) or 'V' not in (n.get('traffic') or 'V'): continue  # bv. alleen OAT of IFR: niets voor een VFR-vlieger
                out.append({'nr': n.get('number'), 'q': q, 'lo': '', 'hi': '', 'loFt': None, 'hiFt': None, 'van': n.get('effectiveStart') or '', 'tot': end or 'PERM', 'sched': n.get('schedule') or '', 'e': e, 'c': None, 'rNM': None, 'ids': []})
                continue
            if OBST.match(q) and not re.search(r'\d\s?FT\s+AMSL', e): continue  # geen hoogte in de tekst (boorplatforms op zee)
            if VELD.match(q):
                out.append({'nr': n.get('number'), 'q': q, 'ad': n.get('icaoLocation') or n.get('location') or '', 'lo': '', 'hi': '', 'loFt': None, 'hiFt': None,
                            'van': n.get('effectiveStart') or '', 'tot': end or 'PERM', 'sched': n.get('schedule') or '', 'e': e, 'c': None, 'rNM': None, 'ids': []})
                continue
            out.append({'nr': n.get('number'), 'q': q, 'lo': n.get('lowerLimit') or '', 'hi': n.get('upperLimit') or '',
                        'loFt': ft(n.get('lowerLimit'), n.get('minimumFl')), 'hiFt': ft(n.get('upperLimit'), n.get('maximumFl')),
                        'van': n.get('effectiveStart') or '', 'tot': end or 'PERM', 'sched': n.get('schedule') or '', 'e': e,
                        'c': c, 'rNM': int(r) if r.isdigit() else None, 'ids': sorted(set(IDENT.findall(e)))})
    out.sort(key=lambda x: x['nr'] or '')
    return out


def main(a):
    nu = a[a.index('--nu') + 1] if '--nu' in a else datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    a = [x for i, x in enumerate(a) if x != '--nu' and (i == 0 or a[i - 1] != '--nu')]
    raw = json.load(open(a[0], encoding='utf-8'))
    items = build(raw, nu)
    doc = {'bron': 'Internationale NOTAM-uitwisseling (via de NMS-API)', 'opgehaald': raw.get('fetched'), 'fir': 'EHAA',
           'let_op': 'Alleen voor educatie. Niet volledig: lage obstakels en de meeste vliegveld-NOTAMs ontbreken. LVNL/AIP en de officiële briefing zijn leidend.', 'notams': items}
    uit = a[1] if len(a) > 1 else 'notam/app.json'
    json.dump(doc, open(uit, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{uit}: {len(items)} NOTAMs (R {sum(i["q"][1] == "R" for i in items)}, W {sum(i["q"][1] == "W" for i in items)}, veld/CTR {sum("ad" in i for i in items)}, TMA {sum(bool(DIENST.match(i["q"])) for i in items)}), '
          f'{sum(bool(i["ids"]) for i in items)} gekoppeld aan een volume')
    if not items: sys.exit(2)  # stil breken = rode run


if __name__ == '__main__':
    main(sys.argv[1:])
