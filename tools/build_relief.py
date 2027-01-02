#!/usr/bin/env python3
"""Hoogteraster heel NL voor het reliëf (#18/#19, epic Procedureel landschap).

Bron: Copernicus DEM GLO-30 (DSM, 30 m), openbaar op AWS (copernicus-dem-30m.s3.amazonaws.com).
Licentie: vrij te gebruiken met bronvermelding ("Copernicus DEM GLO-30 © DLR e.V. 2010-2014 en
© Airbus Defence and Space GmbH 2014-2018, geleverd onder COPERNICUS door de EU en ESA").

    pip install numpy scipy pillow tifffile imagecodecs
    python tools/build_relief.py              # schrijft data/relief.png, data/relief-zl.png en data/relief.json

Uitvoer: 8-bit RGB-PNG: R = hoogte, G = 255 duin, B = 255 strand (#20). Was grijswaarden op het lon/lat-raster van de app (BBOX in index.html; de app projecteert lineair,
dus de PNG ligt 1-op-1 op de grond), noord boven. Waarde = hoogte / STEP meter (0 = zeeniveau of lager).
Een DSM bevat bomen en gebouwen: per blok van ±240 m nemen we het 20e percentiel (benadert het maaiveld) en daarna
in vlak land een lichte vervaging, zodat bosranden en steden geen 'kliffen' worden. Zee en polders onder NAP worden 0 (vereenvoudigd).
"""
import argparse, json, math, os, struct, sys, urllib.request, zlib
import numpy as np
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter, uniform_filter

URL = 'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif'
BBOX = (3.3, 50.7, 7.3, 53.6)  # = BBOX in index.html
FIJN = (5.61, 50.71, 6.13, 51.01)  # = FIJN in js/relief.js: Zuid-Limburg op 90 m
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


def _deel(j):
    from scipy.ndimage import percentile_filter
    return percentile_filter(j[0], j[1], size=j[2])


def schuif(a, q, size, P=20, S=8):
    """percentiel in een schuivend venster, in stroken parallel (± 1 minuut)"""
    from concurrent.futures import ProcessPoolExecutor
    n = -(-len(a) // S); uit = np.zeros_like(a)
    with ProcessPoolExecutor() as e:
        for k, d in enumerate(e.map(_deel, [(a[max(0, i * n - P):(i + 1) * n + P], q, size) for i in range(S)])):
            o = P if k else 0; uit[k * n:(k + 1) * n] = d[o:o + len(uit[k * n:(k + 1) * n])]
    return uit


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
    ap.add_argument('--hoogte', action='store_true', help='alleen de hoogte opnieuw; duin en strand blijven zoals ze in het bestand staan')
    o = ap.parse_args()
    if o.kust:
        from PIL import Image
        a = np.array(Image.open(o.out).convert('RGB'))[:, :, 0]; oud = np.array(Image.open(o.out).convert('RGB')); H, W = a.shape
        coast, strand = coast_class(a.astype(np.float32) * STEP + .25, W, H); write_png(o.out, np.dstack([a, coast, strand]))
        print(f'duin {(oud[:, :, 1] > 0).sum()} naar {(coast > 0).sum()} vakken, strand {(oud[:, :, 2] > 0).sum()} naar {(strand > 0).sum()}', os.path.getsize(o.out), 'bytes'); return
    x0, y0, x1, y1 = BBOX
    dlon = o.cell / (111320 * math.cos(math.radians(52))); dlat = dlon * math.cos(math.radians(52)) * 111320 / 111250
    W = int(round((x1 - x0) / dlon)); H = int(round((y1 - y0) / dlat))
    out = np.zeros((H, W), np.float32); M = np.zeros((4 * 3600, 5 * 2400), np.float32)  # M = 30 m, 50–54 N en 3–8 O
    lons = x0 + (np.arange(W) + .5) * (x1 - x0) / W; lats = y1 - (np.arange(H) + .5) * (y1 - y0) / H
    for la in range(int(math.floor(y0)), int(math.floor(y1)) + 1):
        for lo in range(int(math.floor(x0)), int(math.floor(x1)) + 1):
            t = load_tile(la, lo, o.cache)
            if t is None: continue
            th, tw = t.shape
            r0, c0 = int(round((54 - la - 1) * 3600)), int(round((lo - 3) * 2400))
            M[r0:r0 + 3600, c0:c0 + 2400] = np.maximum(t, 0)
            # vlak land: blokken van ±240 m, 20e percentiel (maaiveld uit een DSM)
            by = max(1, int(round(240 / (111250 / th)))); bx = max(1, int(round(240 / (111320 * math.cos(math.radians(la + .5)) / tw))))
            hb, wb = th // by, tw // bx
            blk = np.percentile(t[:hb * by, :wb * bx].reshape(hb, by, wb, bx).transpose(0, 2, 1, 3).reshape(hb, wb, by * bx), 20, axis=2)
            jj = np.where((lats >= la) & (lats < la + 1))[0]; ii = np.where((lons >= lo) & (lons < lo + 1))[0]
            if not len(jj) or not len(ii): continue
            r = np.clip(((la + 1 - lats[jj]) * hb).astype(int), 0, hb - 1); c = np.clip(((lons[ii] - lo) * wb).astype(int), 0, wb - 1)
            out[np.ix_(jj, ii)] = blk[np.ix_(r, c)]
    # heuvels (#19, Christian 2 jan): het 20e percentiel in een venster dat per 30 m meeschuift, zonder vervaging. De blokken plus vervaging drukten toppen omlaag (Vaalserberg 1016 in plaats van 1046 ft)
    G = schuif(M, 20, (7, 11))
    op = lambda a, la_, lo_: map_coordinates(a, np.meshgrid((54 - la_) * 3600 - .5, (lo_ - 3) * 2400 - .5, indexing='ij'), order=1, mode='nearest')
    k = np.array([1, 4, 6, 4, 1], np.float32); k /= k.sum()  # lichte vervaging (binomiaal 5)
    for ax in (0, 1): out = np.apply_along_axis(lambda m: np.convolve(np.pad(m, 2, mode='edge'), k, 'valid'), ax, out)
    fijn = op(uniform_filter(G, (round(o.cell / 30.9), round(o.cell / 28.6))), lats, lons)
    spr = maximum_filter(out, 5) - minimum_filter(out, 5); w = np.clip((spr - 6) / 10, 0, 1)  # meer dan 16 m verschil binnen 1 km = heuvel; onder 6 m blijft het land zoals het was (rustig beeld)
    out = out * (1 - w) + fijn * w
    a = np.clip(np.round(out / STEP), 0, 255).astype(np.uint8)
    # Zuid-Limburg: eigen raster van 90 m; de rand (10 punten) loopt over in het landelijke raster, zodat er geen naad is
    fx0, fy0, fx1, fy1 = FIJN; fw, fh = round((fx1 - fx0) * 111320 * math.cos(math.radians(50.85)) / 90), round((fy1 - fy0) * 111250 / 90)
    flo, fla = np.linspace(fx0, fx1, fw), np.linspace(fy1, fy0, fh); z = op(uniform_filter(G, 3), fla, flo)
    land = map_coordinates(a * STEP, np.meshgrid((y1 - fla) / (y1 - y0) * H - .5, (flo - x0) / (x1 - x0) * W - .5, indexing='ij'), order=1, mode='nearest')
    rand = lambda n: np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 10); m = np.minimum.outer(rand(fh), rand(fw))
    write_png(os.path.join(os.path.dirname(o.out), 'relief-zl.png'), np.clip(np.round((z * m + land * (1 - m)) / STEP), 0, 255).astype(np.uint8))
    if o.hoogte:
        from PIL import Image
        _, coast, strand = np.moveaxis(np.array(Image.open(o.out).convert('RGB')), 2, 0)
    else: coast, strand = coast_class(out, W, H)
    os.makedirs(os.path.dirname(o.out) or '.', exist_ok=True); write_png(o.out, np.dstack([a, coast, strand]))
    meta = {'bbox': [x0, y0, x1, y1], 'w': W, 'h': H, 'cell_m': o.cell, 'step_m': STEP, 'max_m': round(float(a.max()) * STEP),
            'bron': 'Copernicus DEM GLO-30 (DSM), 20e percentiel per ±240 m, vlak land vervaagd; onder NAP = 0', 'fijn': {'bbox': list(FIJN), 'w': fw, 'h': fh, 'cell_m': 90}}
    json.dump(meta, open(os.path.splitext(o.out)[0] + '.json', 'w'), indent=1); print(meta, os.path.getsize(o.out), 'bytes')


if __name__ == '__main__':
    main()
