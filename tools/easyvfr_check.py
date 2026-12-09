#!/usr/bin/env python3
"""#105: dagelijkse vergelijking FAA-NOTAMs (data/nms) ↔ EasyVFR (de referentie, Christian 9 dec). Draait in Actions.

Christian logt één keer in via tools/easyvfr-check.html; die pagina versleutelt zijn refresh token met de publieke sleutel
uit data/easyvfr/pubkey.jwk. Deze run ontsleutelt, ververst (refresh tokens roteren), versleutelt het nieuwe token meteen
weer en vergelijkt. De privésleutel wordt afgeleid van het bestaande secret NMS_CLIENT_SECRET (geen nieuw secret nodig).
Uitvoer in werkmap easyvfr/: pubkey.jwk, token.enc, <dag>.json (alleen tellingen en NOTAM-nummers). Nooit tokens loggen.
"""
import base64, json, os, sys, time, urllib.error, urllib.request
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

CLIENT = 'oauth_client_556deb3b861242868eaf94ed59772dd4'
AUTH, API = 'https://auth.easyvfr.app/oauth', 'https://dynam.easyvfr.stream/api/public/v1'
D = 'easyvfr'
INFO = b'luchtruim3d-easyvfr-v1'
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b'=').decode()
unb64 = lambda s: base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def hkdf(x, info): return HKDF(hashes.SHA256(), 32, None, info).derive(x)


def server_key():
    s = os.environ.get('NMS_CLIENT_SECRET', '')
    if not s: sys.exit('secret NMS_CLIENT_SECRET ontbreekt')
    n = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
    return ec.derive_private_key(int.from_bytes(hkdf(s.encode(), INFO + b'-key'), 'big') % (n - 1) + 1, ec.SECP256R1())


def jwk(pub):
    n = pub.public_numbers()
    return {'kty': 'EC', 'crv': 'P-256', 'x': b64(n.x.to_bytes(32, 'big')), 'y': b64(n.y.to_bytes(32, 'big'))}


def from_jwk(j):
    return ec.EllipticCurvePublicNumbers(int.from_bytes(unb64(j['x']), 'big'), int.from_bytes(unb64(j['y']), 'big'), ec.SECP256R1()).public_key()


def encrypt(srv, text):  # zelfde schema als de pagina: ECDH-ES (P-256) → HKDF-SHA256 → AES-GCM
    eph = ec.generate_private_key(ec.SECP256R1())
    k = hkdf(eph.exchange(ec.ECDH(), srv.public_key()), INFO); iv = os.urandom(12)
    return {'epk': jwk(eph.public_key()), 'iv': b64(iv), 'ct': b64(AESGCM(k).encrypt(iv, text.encode(), None))}


def decrypt(srv, e):
    k = hkdf(srv.exchange(ec.ECDH(), from_jwk(e['epk'])), INFO)
    return AESGCM(k).decrypt(unb64(e['iv']), unb64(e['ct']), None).decode()


def post(url, data, headers):
    for _ in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=60) as r:
                return r.status, json.loads(r.read() or b'{}')
        except urllib.error.HTTPError as e:
            try: body = json.loads(e.read() or b'{}')
            except Exception: body = {}
            if e.code in (429, 503): time.sleep(int(e.headers.get('Retry-After', '30'))); continue
            return e.code, body
    return 0, {}


def nr(n):  # 'A0123/26' → 'A123/26'
    n = str(n or '').strip().upper()
    if len(n) > 2 and n[0].isalpha() and '/' in n and n[1:].split('/')[0].isdigit():
        a, b = n[1:].split('/', 1); return f'{n[0]}{int(a)}/{b}'
    return n


def save(name, obj):
    with open(os.path.join(D, name), 'w') as f: json.dump(obj, f, ensure_ascii=False, indent=1)


def main():
    os.makedirs(D, exist_ok=True)
    srv = server_key(); save('pubkey.jwk', jwk(srv.public_key()))
    tf = os.path.join(D, 'token.enc')
    if not os.path.exists(tf): print('nog geen token: Christian moet één keer inloggen via easyvfr-check.html'); return
    code, t = post(AUTH + '/token', f'grant_type=refresh_token&client_id={CLIENT}&refresh_token={decrypt(srv, json.load(open(tf)))}'.encode(),
                   {'Content-Type': 'application/x-www-form-urlencoded'})
    if code != 200 or 'access_token' not in t:
        os.remove(tf); print(f'refresh mislukt (HTTP {code} {t.get("error", "")}): opnieuw inloggen nodig'); sys.exit(2)
    if t.get('refresh_token'): save('token.enc', encrypt(srv, t['refresh_token']))  # meteen bewaren (rotatie)
    day = time.strftime('%Y-%m-%d', time.gmtime())
    faa = json.load(open(os.environ.get('FAA_FILE', f'nms/notam/{day}-samenvatting.json')))
    today0 = day + 'T00:00:00Z'
    t0 = max(faa['fetched'], today0); t1 = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() + 60))
    hdr = {'Authorization': 'Bearer ' + t['access_token'], 'Content-Type': 'application/json'}
    body = {'area': {'type': 'circle', 'center': {'lat': 52.25, 'lon': 5.3}, 'radiusNm': 100}, 'time': {'from': t0, 'to': t1}, 'limit': 100}
    recs, meta = [], {}
    for _ in range(60):
        code, d = post(API + '/features/query', json.dumps(body).encode(), hdr)
        if code != 200: sys.exit(f'features/query: HTTP {code} {d.get("error", "")}')
        meta = d.get('meta') or meta; recs += d.get('data', [])
        nxt = (d.get('page') or {}).get('nextCursor') or d.get('nextCursor')
        if not nxt: break
        body['cursor'] = nxt
    ev = {}
    for r in recs:
        e = r.get('easyvfr') or {}; n = e.get('notam') or {}
        if e.get('kind') == 'notam' and (e.get('fir') == 'EHAA' or str(n.get('nof', '')).startswith('EH') or r.get('country') == 'NL'):
            ev[nr(n.get('number') or r.get('_id'))] = {'nof': n.get('nof', ''), 'q': n.get('qCode', ''), 'pub': e.get('publishedAt', '')}
    fa = {nr(x['nr']): x['loc'] for x in faa['eh'] if (x['start'] or '') < t1 and (not x['end'] or x['end'] > t0)}
    gaps = sorted(k for k in ev if k not in fa and ev[k]['pub'] and ev[k]['pub'] < t0)
    res = {'dag': day, 'faa_run': faa['fetched'], 'venster': [t0, t1], 'easyvfr_eh': len(ev), 'faa_eh_geldig': len(fa),
           'gemeenschappelijk': len(set(ev) & set(fa)),
           'gaten_faa_mist': [{'nr': k, **ev[k]} for k in gaps],
           'alleen_easyvfr_na_faa_run': sorted(k for k in ev if k not in fa and k not in gaps),
           'alleen_faa': sorted(k for k in fa if k not in ev), 'easyvfr_records': len(recs),
           'licentie': {'scope': meta.get('scope'), 'unavailable': meta.get('unavailable')},
           'oordeel': 'GATEN' if gaps else 'GEEN GATEN'}
    save(f'{day}.json', res)
    print(json.dumps({k: v for k, v in res.items() if not isinstance(v, list)}, ensure_ascii=False))
    print(f"gaten {len(gaps)} · alleen EasyVFR na FAA-run {len(res['alleen_easyvfr_na_faa_run'])} · alleen FAA {len(res['alleen_faa'])}")


if __name__ == '__main__':
    main()
