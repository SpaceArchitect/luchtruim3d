#!/usr/bin/env python3
"""#105: NOTAMs rond Nederland via de FAA NMS-API (testomgeving, OAuth2 client-credentials; CLAUDE.md grens 1, 8 dec).
Eén token + één NOTAM-vraag per run (limiet: 1 request per 3 minuten; volgende pagina's met 190 s pauze).
Bewaart per dag notam/AAAA-MM-DD.json (ruw) + notam/AAAA-MM-DD-samenvatting.json op branch data/nms, zodat we een week kunnen vergelijken
met de officiële briefing (EasyVFR/Homebriefing, handmatig door Christian). Nooit sleutels of token in de uitvoer.
ToS: de data mag door, maar niet 'FAA-data' noemen (KENNIS)."""
import base64, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
H = os.environ.get('NMS_HOST', 'https://api-staging.cgifederal-aim.com')
ID, SECRET = os.environ.get('NMS_CLIENT_ID', ''), os.environ.get('NMS_CLIENT_SECRET', '')
CENTER, RADIUS_NM = (52.25, 5.3), 100  # API: straal ≤ 100 NM; dekt heel NL (Vaals ±93 NM, Delfzijl ±88 NM, Cadzand ±89 NM)

def call(url, data=None, headers=None, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers or {})
            with urllib.request.urlopen(req, timeout=120) as r: return r.status, r.read()
        except urllib.error.HTTPError as e:
            body = e.read()
            if e.code == 429 and k < tries - 1: print(f'HTTP 429 (limiet), wacht 190 s ({k + 1}/{tries})'); time.sleep(190); continue
            return e.code, body
        except Exception as e:
            print('fout', type(e).__name__); time.sleep(30)
    return 0, b''

def token(tries=1, wacht=190):
    """#189: op 21 en 28 dec gaf de server een paar keer HTTP 403 met een webpagina, een uur later weer 200. Dus niet meteen opgeven (limiet: 1 vraag per 3 minuten).
    #205: op dezelfde machine hielp opnieuw proberen in geen van de 6 mislukte rondes (29 dec t/m 1 jan). Nu één poging; data-nms start zelf een nieuwe machine."""
    if not (ID and SECRET): sys.exit('secrets NMS_CLIENT_ID/NMS_CLIENT_SECRET ontbreken')
    auth = base64.b64encode(f'{ID}:{SECRET}'.encode()).decode()
    for k in range(tries):
        code, body = call(H + '/v1/auth/token', data=b'grant_type=client_credentials', headers={'Authorization': 'Basic ' + auth, 'Content-Type': 'application/x-www-form-urlencoded'})
        print('token: HTTP', code, flush=True)
        try: t = json.loads(body or b'{}').get('access_token')
        except (ValueError, AttributeError): t = None  # webpagina in plaats van JSON
        if t: return t
        print(f'geen token ({k + 1}/{tries}): ' + re.sub(r'<[^>]+>|\s+', ' ', body.decode('utf8', 'replace'))[:300], flush=True)  # geen sleutels: dit is het antwoord van de server
        if k < tries - 1: time.sleep(wacht)
    sys.exit('geen token: opgegeven')

def notams_in(d, out):
    """Zoek NOTAM-objecten in een onbekende structuur (GeoJSON/AIXM-achtig): dicts met een tekst- en nummerveld."""
    if isinstance(d, dict):
        keys = set(d)
        if ({'text', 'icaoMessage', 'traditionalMessage'} & keys) and ({'number', 'notamNumber', 'id'} & keys): out.append(d)
        for v in d.values(): notams_in(v, out)
    elif isinstance(d, list):
        for v in d: notams_in(v, out)
    return out

def main():
    t = token(); hdr = {'Authorization': 'Bearer ' + t, 'Accept': 'application/json', 'nmsResponseFormat': 'GEOJSON'}
    pages, page = [], 1
    while True:
        q = urllib.parse.urlencode({'latitude': CENTER[0], 'longitude': CENTER[1], 'radius': RADIUS_NM, 'pageSize': 1000, 'pageNum': page})
        code, body = call(f'{H}/nmsapi/v1/notams?{q}', headers=hdr)
        print(f'notams pagina {page}: HTTP {code} · {len(body)} bytes')
        if code != 200: break
        d = json.loads(body); pages.append(d)
        tot = d.get('totalPages') or d.get('pageCount') or (d.get('data') or {}).get('totalPages') if isinstance(d, dict) else None
        if not tot or page >= int(tot) or page >= 6: break
        page += 1; time.sleep(190)
    day = time.strftime('%Y-%m-%d', time.gmtime()); os.makedirs('notam', exist_ok=True)
    json.dump({'fetched': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'host': H, 'center': CENTER, 'radius_nm': RADIUS_NM, 'pages': pages}, open(f'notam/{day}.json', 'w'))
    ns = notams_in(pages, [])
    def g(n, *k):
        for x in k:
            if n.get(x): return n[x]
        return ''
    rows = [{'nr': g(n, 'number', 'notamNumber', 'id'), 'loc': g(n, 'location', 'icaoLocation', 'facilityDesignator'), 'series': g(n, 'series'),
             'start': g(n, 'effectiveStart', 'startDate'), 'end': g(n, 'effectiveEnd', 'endDate'), 'text': g(n, 'text', 'icaoMessage', 'traditionalMessage')[:400]} for n in ns]
    eh = [r for r in rows if str(r['loc']).startswith('EH') or 'EHAA' in r['text']]
    by = {}
    for r in eh: by[r['loc']] = by.get(r['loc'], 0) + 1
    ser = {}
    for r in eh:
        s = r['series'] or (str(r['nr'])[:1] if re.match(r'^[A-Z]', str(r['nr'])) else '?'); ser[s] = ser.get(s, 0) + 1
    summ = {'fetched': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'pages': len(pages), 'n_all': len(rows), 'n_eh': len(eh), 'per_locatie': dict(sorted(by.items())), 'per_serie': ser, 'eh': eh}
    json.dump(summ, open(f'notam/{day}-samenvatting.json', 'w'), ensure_ascii=False, indent=1)
    print(f'NOTAMs: {len(rows)} totaal, {len(eh)} EH · per locatie {summ["per_locatie"]} · per serie {ser}')
    if not pages: print('eerste antwoord (begin):', body[:300]); sys.exit(1)

if __name__ == '__main__': main()
