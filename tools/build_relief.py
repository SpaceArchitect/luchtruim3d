#!/usr/bin/env python3
"""Hoogteraster heel NL voor het reliëf (#18/#19, epic Procedureel landschap).

Bron: Copernicus DEM GLO-30 (DSM, 30 m), openbaar op AWS (copernicus-dem-30m.s3.amazonaws.com).
Licentie: vrij te gebruiken met bronvermelding ("Copernicus DEM GLO-30 © DLR e.V. 2010-2014 en
© Airbus Defence and Space GmbH 2014-2018, geleverd onder COPERNICUS door de EU en ESA").

    pip install numpy tifffile imagecodecs
    python tools/build_relief.py              # schrijft data/relief.png + data/relief.json

Uitvoer: 8-bit grijswaarden-PNG op het lon/lat-raster van de app (BBOX in index.html; de app projecteert lineair,
dus de PNG ligt 1-op-1 op de grond), noord boven. Waarde = hoogte / STEP meter (0 = zeeniveau of lager).
Een DSM bevat bomen en gebouwen: per blok van ±240 m nemen we het 20e percentiel (benadert het maaiveld) en daarna
een lichte vervaging, zodat bosranden en steden geen 'kliffen' worden. Zee en polders onder NAP worden 0 (vereenvoudigd).
"""
import argparse, json, math, os, struct, sys, urllib.request, zlib
import numpy as np, tifffile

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
    return tifffile.imread(p).astype(np.float32)  # rij 0 = noordrand (lat+1), kolom 0 = westrand (lon)


def write_png(path, a):
    h, w = a.shape; raw = b''.join(b'\x00' + a[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cell', type=float, default=250, help='m per pixel (oost-west op 52 N)')
    ap.add_argument('--out', default='data/relief.png'); ap.add_argument('--cache', default=os.path.join(os.path.expanduser('~'), '.cache', 'l3d-dem'))
    o = ap.parse_args(); x0, y0, x1, y1 = BBOX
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
    os.makedirs(os.path.dirname(o.out) or '.', exist_ok=True); write_png(o.out, a)
    meta = {'bbox': [x0, y0, x1, y1], 'w': W, 'h': H, 'cell_m': o.cell, 'step_m': STEP, 'max_m': round(float(a.max()) * STEP),
            'bron': 'Copernicus DEM GLO-30 (DSM), 20e percentiel per ±240 m + vervaging; onder NAP = 0'}
    json.dump(meta, open(os.path.splitext(o.out)[0] + '.json', 'w'), indent=1); print(meta, os.path.getsize(o.out), 'bytes')


if __name__ == '__main__':
    main()
