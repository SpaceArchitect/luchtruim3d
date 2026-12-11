#!/usr/bin/env python3
"""#12 vangnet: elke EH-naam uit het EAUP/EUUP gekoppeld aan een volume in data/airspace.txt (anders melden).
Z-varianten (bv. EHTRA10AZ) zijn bufferzones/combinaties uit het AUP; die staan (nog) niet in de AIP-data → apart gemeld, niet fout.
Gebruik: python tools/check_aup.py aup/*.json"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ids = {l.split('|')[1] for l in open(os.path.join(ROOT, 'data', 'airspace.txt'), encoding='utf-8') if '|' in l}
bad = 0
for fn in sys.argv[1:]:
    if fn.endswith('latest.json'): continue
    d = json.load(open(fn, encoding='utf-8')); names = sorted({r['rsa'] for r in d['rsa']})
    known = [n for n in names if n in ids]; zed = [n for n in names if n not in ids and n.endswith('Z') and n[:-1] in ids]
    unk = [n for n in names if n not in ids and n not in zed]
    print(f"{os.path.basename(fn)}: {len(d['rsa'])} regels, {len(names)} gebieden · gekoppeld {len(known)} · Z-buffer {zed} · ONBEKEND {unk}")
    bad += len(unk)
sys.exit(1 if bad else 0)
