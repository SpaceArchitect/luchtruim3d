"""#67 (5 dec): alle steden en dorpen van heel NL uit de OSM-tegels (data/osm-nl/nl-*.json, places) → data/plaatsen.txt.
Doel: de missiepool (MPT) kent elke plaats, ook als die tegel nog niet geladen is. Geen labels: die komen per tegel.
Regel: naam|lon|lat|c (stad) of t (dorp). Namen die vaker voorkomen (bv. twee keer 'Alphen') worden overgeslagen: dubbelzinnig als missiedoel.
Bron: OpenStreetMap (ODbL), zelfde als de tegels.  Gebruik: python tools/build_places.py"""
import glob, json, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'osm-nl', 'nl-*.json'))):
    if f.endswith('.meta.json'): continue
    pl = json.load(open(f, encoding='utf-8')).get('places', {})
    rows += [(n, lo, la, 'c') for n, lo, la, *_ in pl.get('cities', [])] + [(n, lo, la, 't') for n, lo, la, *_ in pl.get('towns', [])] + [(n, lo, la, 'v') for n, lo, la, *_ in pl.get('villages', [])]  # #15: dorpen (alleen vaste missies, niet de generator)
uniq = {}
for n, lo, la, k in rows:  # dezelfde plaats kan in twee tegels staan (rand): < 2 km = dezelfde
    if n in uniq and all(abs(lo - p[0]) < .03 and abs(la - p[1]) < .02 for p in uniq[n]): continue
    if k == 'v': continue  # #15: kleine dorpen pas hieronder, zodat ze een stad met dezelfde naam nooit 'dubbelzinnig' maken
    uniq.setdefault(n, []).append((lo, la, k))
vil = {}
for n, lo, la, k in rows:
    if k != 'v' or n in uniq: continue
    if n in vil and all(abs(lo - p[0]) < .03 and abs(la - p[1]) < .02 for p in vil[n]): continue
    vil.setdefault(n, []).append((lo, la, k))
uniq.update(vil)
out = ['# plaatsen heel NL (OSM, ODbL) · naam|lon|lat|c=stad,t=dorp,v=klein dorp · tools/build_places.py']
skip = [n for n, v in uniq.items() if len(v) > 1]
for n in sorted(uniq):
    if len(uniq[n]) > 1: continue
    lo, la, k = uniq[n][0]; out.append(f'{n}|{lo:.4f}|{la:.4f}|{k}')
open(os.path.join(ROOT, 'data', 'plaatsen.txt'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(len(out) - 1, 'plaatsen;', len(skip), 'dubbelzinnig overgeslagen:', ', '.join(sorted(skip)[:12]))
