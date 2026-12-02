#!/usr/bin/env python3
"""Hoogteraster voor het reliëf (BACKLOG P2 'Procedureel landschap', stap 1: schaduwreliëf).

Bron: Copernicus DEM GLO-30 (DSM, 30 m), openbaar op AWS (copernicus-dem-30m.s3.amazonaws.com).
Licentie: vrij te gebruiken met bronvermelding ("Copernicus DEM GLO-30 © DLR e.V. 2010-2014 en
© Airbus Defence and Space GmbH 2014-2018, geleverd onder COPERNICUS door de EU en ESA").

    pip install numpy tifffile imagecodecs
    python tools/build_relief.py --bbox 4.75,51.2,6.15,52.15 --cell 200 --out data/relief.png

Uitvoer: 8-bit grijswaarden-PNG, 1 px = --cell meter (noord boven), waarde = hoogte in meter (0–255, geklemd),
en <out>.json met bbox/maat. Een DSM bevat bomen en gebouwen: per cel nemen we het 20e percentiel
(benadert het maaiveld) en daarna een lichte vervaging, zodat bosranden geen 'kliffen' worden.
"""
import argparse, json, math, os, struct, sys, urllib.request, zlib
import numpy as np, tifffile

URL = 'https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif'

def tile_name(lat, lon):
    return f'Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM'

def load_tile(lat, lon, cache):
    n = tile_name(lat, lon); p = os.path.join(cache, n + '.tif')
    if not os.path.exists(p):
        os.makedirs(cache, exist_ok=True); print('ophalen', n, file=sys.stderr)
        urllib.request.urlretrieve(URL.format(n=n), p)
    return tifffile.imread(p).astype(np.float32)  # rij 0 = noordrand (lat+1), kolom 0 = westrand (lon)

def write_png(path, a):
    h, w = a.shape; raw = b''.join(b'\x00' + a[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--bbox', default='4.75,51.2,6.15,52.15'); ap.add_argument('--cell', type=float, default=200)
    ap.add_argument('--out', default='data/relief.png'); ap.add_argument('--blur', type=int, default=1, help='0 = geen vervaging'); ap.add_argument('--cache', default=os.path.join(os.path.expanduser('~'), '.cache', 'l3d-dem'))
    o = ap.parse_args(); x0, y0, x1, y1 = map(float, o.bbox.split(','))
    lat0 = (y0 + y1) / 2; kx = 111320 * math.cos(math.radians(lat0)); ky = 111250
    W = int(round((x1 - x0) * kx / o.cell)); H = int(round((y1 - y0) * ky / o.cell))
    out = np.zeros((H, W), np.float32); tiles = {}
    for j in range(H):
        lat = y1 - (j + .5) * (y1 - y0) / H
        for i in range(W):
            lon = x0 + (i + .5) * (x1 - x0) / W
            la, lo = int(math.floor(lat)), int(math.floor(lon))
            if (la, lo) not in tiles: tiles[(la, lo)] = load_tile(la, lo, o.cache)
            t = tiles[(la, lo)]; th, tw = t.shape
            r = (la + 1 - lat) * th; c = (lon - lo) * tw
            dr = (y1 - y0) / H * th / 2; dc = (x1 - x0) / W * tw / 2
            blk = t[max(0, int(r - dr)):min(th, int(r + dr) + 1), max(0, int(c - dc)):min(tw, int(c + dc) + 1)]
            out[j, i] = np.percentile(blk, 20) if blk.size else 0
    k = np.array([1, 4, 6, 4, 1], np.float32); k /= k.sum()  # lichte vervaging (binomiaal 5)
    for ax in ((0, 1) if o.blur else ()): out = np.apply_along_axis(lambda m: np.convolve(np.pad(m, 2, mode='edge'), k, 'valid'), ax, out)
    a = np.clip(np.round(out), 0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(o.out) or '.', exist_ok=True); write_png(o.out, a)
    meta = {'bbox': [x0, y0, x1, y1], 'w': W, 'h': H, 'cell_m': o.cell, 'min_m': int(a.min()), 'max_m': int(a.max()),
            'bron': 'Copernicus DEM GLO-30 (DSM), 20e percentiel per cel + vervaging'}
    json.dump(meta, open(o.out + '.json', 'w'), indent=1); print(meta, os.path.getsize(o.out), 'bytes')

if __name__ == '__main__': main()
