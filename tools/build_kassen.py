#!/usr/bin/env python3
"""#107: kassen.json (Action data-osm-pbf, tools/osm_kassen.py) → data/kassen.txt. Eén kas per regel, als verschillen in 1e-4 graad, zoals areadata.
Gebruik: python3 tools/build_kassen.py kassen.json   (git show origin/<databranch>:osm-nl/kassen.json > kassen.json)"""
import json, os, sys
import datablok


def regel(ring):
    o, x, y = [], 0, 0
    for lo, la in ring:
        i, j = round(lo * 1e4), round(la * 1e4)
        if o and (i, j) == (x, y): continue
        o += [i - x, j - y]; x, y = i, j
    return ','.join(map(str, o)) if len(o) >= 6 else ''


if __name__ == '__main__':
    d = json.load(open(sys.argv[1]))
    L = [r for r in map(regel, sorted(d['kassen'], key=lambda r: (round(r[0][1], 1), r[0][0]))) if r]
    datablok.write('kassen', f"# kassen heel NL ({d['bron']}) · rand per kas, verschillen in 1e-4 graad · tools/build_kassen.py\n" + '\n'.join(L) + '\n')
    print(len(L), 'kassen,', os.path.getsize(datablok.path('kassen')), 'bytes')
