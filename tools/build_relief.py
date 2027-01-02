#!/usr/bin/env python3
"""Hoogteraster heel NL voor het reliëf (#18/#19, epic Procedureel landschap).

Bron: Copernicus DEM GLO-30 (DSM, 30 m), openbaar op AWS (copernicus-dem-30m.s3.amazonaws.com).
Licentie: vrij te gebruiken met bronvermelding ("Copernicus DEM GLO-30 © DLR e.V. 2010-2014 en
© Airbus Defence and Space GmbH 2014-2018, geleverd onder COPERNICUS door de EU en ESA").

    pip install numpy tifffile imagecodecs
    python tools/build_relief.py              # schrijft data/relief.png + data/relief.json

Uitvoer: 8-bit RGB-PNG: R = hoogte, G = 255 duin, B = 255 strand (#20). Was grijswaarden op het lon/lat-raster van de app (BBOX in index.html; de app projecteert lineair,
dus de PNG ligt 1-op-1 op de grond), noord boven. Waarde = hoogte / STEP meter (0 = zeeniveau of lager).
Een DSM bevat bomen en gebouwen: per blok van ±240 m nemen we het 20e percentiel (benadert het maaiveld) en daarna
een lichte vervaging, zodat bosranden en steden geen 'kliffen' worden. Zee en polders onder NAP worden 0 (vereenvoudigd).
"""
import argparse, json, math, os, struct, sys, urllib.request, zlib
import numpy as np

URL = 'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif'
BBOX = (3.3, 50.7, 7.3, 53.6)  # = BBOX in index.html
STEP = 1.25  # m per grijswaarde → 0–319 m (Vaalserberg 322 m wordt 319)


def load_tile(lat, lon, cache):
    n = f'Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM'
    p = os.path.join(cache, n + '.tif')
    if not os.path.exists(p):
        os.makedirs(cache, exist_ok=True); print('ophalen', n, file=sys.stderr)
        try:
            urllib.request.urlretrieve(URL.format(n=n), p)
        except Exception as e:  # zee-tegels bestaan niet
            print('  geen tegel', n, e, file=sys.stderr); return None
    import tifffile  # alleen nodig met downloads
    return tifffile.imread(p).astype(np.float32)  # rij 0 = noordrand (lat+1), kolom 0 = westrand (lon)


def write_png(path, a):
    h, w = a.shape[:2]; ct = 2 if a.ndim == 3 else 0; raw = b''.join(b'\x00' + a[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, ct, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def coast_class(hm, W, H):
    """#20 duinen (Christian 7 dec): kustduinen = hoger dan 4 m binnen 6 km van zee; strand = lager dan 4 m binnen 500 m van zee.
    Zee = data/zee.txt; verandert die kust, draai dan --kust, anders ligt het strand op de oude kustlijn. Vereenvoudigd: geen OSM-klasse, alleen hoogte + afstand tot zee."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = BBOX; im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im)
    px = lambda lo, la: ((lo - x0) / (x1 - x0) * W, (y1 - la) / (y1 - y0) * H)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for l in open(os.path.join(root, 'data', 'zee.txt'), encoding='utf-8'):
        if not l.strip() or l[0] == '#': continue
        rings = [[px(*map(float, p.split(','))) for p in r.strip().split(' ')] for r in l.split(';')]
        dr.polygon(rings[0], fill=1)
        for r in rings[1:]: dr.polygon(r, fill=0)
    sea = np.array(im, bool); near = sea.copy(); d = np.full(sea.shape, 99, np.int16); d[sea] = 0
    for k in range(1, 25):  # 24 × 250 m = 6 km
        n2 = near.copy(); n2[1:] |= near[:-1]; n2[:-1] |= near[1:]; n2[:, 1:] |= near[:, :-1]; n2[:, :-1] |= near[:, 1:]
        d[n2 & ~near] = k; near = n2
    c = np.zeros(sea.shape, np.uint8)
    c[(~sea) & (d <= 24) & (hm >= 4)] = 255
    dune = c == 255; dn = dune.copy()
    for _ in range(4):  # strand alleen vóór de duinen (niet langs dijken en kwelders van Wadden en Delta)
        n2 = dn.copy(); n2[1:] |= dn[:-1]; n2[:-1] |= dn[1:]; n2[:, 1:] |= dn[:, :-1]; n2[:, :-1] |= dn[:, 1:]; dn = n2
    st = np.zeros(sea.shape, np.uint8); st[(~sea) & (d <= 2) & (hm < 4) & dn] = 255
    eerste = (d == 1) & dn; st[eerste] = 255; c[eerste] = 0  # 1 jan: vóór duinen is het eerste vak land altijd strand, ook als het uitgemiddelde vak hoger is dan 4 m
    for _ in range(2):  # twee vakken de zee in (daar ligt water overheen): de app mengt tussen vakken, anders is de waterlijn half strand en half weiland
        for m in (c, st):
            n2 = m.copy()
            for z, t in (((slice(1, None),), (slice(None, -1),)), ((slice(None, -1),), (slice(1, None),)), ((slice(None), slice(1, None)), (slice(None), slice(None, -1))), ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))): n2[z] = np.maximum(n2[z], m[t])
            leeg = sea & (c == 0) & (st == 0); m[leeg] = n2[leeg]
    return c, st


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cell', type=float, default=250, help='m per pixel (oost-west op 52 N)')
    ap.add_argument('--out', default='data/relief.png'); ap.add_argument('--cache', default=os.path.join(os.path.expanduser('~'), '.cache', 'l3d-dem'))
    ap.add_argument('--kust', action='store_true', help='alleen duin en strand opnieuw, op de hoogtes die al in het bestand staan (geen downloads; afgeronde hoogte, dus 3,75 telt als 4 m)')
    o = ap.parse_args()
    if o.kust:
        from PIL import Image
        a = np.array(Image.open(o.out).convert('RGB'))[:, :, 0]; oud = np.array(Image.open(o.out).convert('RGB')); H, W = a.shape
        coast, strand = coast_class(a.astype(np.float32) * STEP + .25, W, H); write_png(o.out, np.dstack([a, coast, strand]))
        print(f'duin {(oud[:, :, 1] > 0).sum()} naar {(coast > 0).sum()} vakken, strand {(oud[:, :, 2] > 0).sum()} naar {(strand > 0).sum()}', os.path.getsize(o.out), 'bytes'); return
    x0, y0, x1, y1 = BBOX
    dlon = o.cell / (111320 * math.cos(math.radians(52))); dlat = dlon * math.cos(math.radians(52)) * 111320 / 111250
    W = int(round((x1 - x0) / dlon)); H = int(round((y1 - y0) / dlat))
    out = np.zeros((H, W), np.float32)
    lons = x0 + (np.arange(W) + .5) * (x1 - x0) / W; lats = y1 - (np.arange(H) + .5) * (y1 - y0) / H
    for la in range(int(math.floor(y0)), int(math.floor(y1)) + 1):
        for lo in range(int(math.floor(x0)), int(math.floor(x1)) + 1):
            t = load_tile(la, lo, o.cache)
            if t is None: continue
            th, tw = t.shape
            # blokken van ±240 m: 20e percentiel (maaiveld uit een DSM)
            by = max(1, int(round(240 / (111250 / th)))); bx = max(1, int(round(240 / (111320 * math.cos(math.radians(la + .5)) / tw))))
            hb, wb = th // by, tw // bx
            blk = np.percentile(t[:hb * by, :wb * bx].reshape(hb, by, wb, bx).transpose(0, 2, 1, 3).reshape(hb, wb, by * bx), 20, axis=2)
            jj = np.where((lats >= la) & (lats < la + 1))[0]; ii = np.where((lons >= lo) & (lons < lo + 1))[0]
            if not len(jj) or not len(ii): continue
            r = np.clip(((la + 1 - lats[jj]) * hb).astype(int), 0, hb - 1); c = np.clip(((lons[ii] - lo) * wb).astype(int), 0, wb - 1)
            out[np.ix_(jj, ii)] = blk[np.ix_(r, c)]
    k = np.array([1, 4, 6, 4, 1], np.float32); k /= k.sum()  # lichte vervaging (binomiaal 5)
    for ax in (0, 1): out = np.apply_along_axis(lambda m: np.convolve(np.pad(m, 2, mode='edge'), k, 'valid'), ax, out)
    a = np.clip(np.round(out / STEP), 0, 255).astype(np.uint8)
    coast, strand = coast_class(out, W, H)
    os.makedirs(os.path.dirname(o.out) or '.', exist_ok=True); write_png(o.out, np.dstack([a, coast, strand]))
    meta = {'bbox': [x0, y0, x1, y1], 'w': W, 'h': H, 'cell_m': o.cell, 'step_m': STEP, 'max_m': round(float(a.max()) * STEP),
            'bron': 'Copernicus DEM GLO-30 (DSM), 20e percentiel per ±240 m + vervaging; onder NAP = 0'}
    json.dump(meta, open(os.path.splitext(o.out)[0] + '.json', 'w'), indent=1); print(meta, os.path.getsize(o.out), 'bytes')


if __name__ == '__main__':
    main()
