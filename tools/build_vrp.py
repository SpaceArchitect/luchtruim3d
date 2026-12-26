#!/usr/bin/env python3
"""VFR-meldpunten van alle velden uit de eAIP (AD 2, 'VFR reporting points positions') → V-regels in data/areadata.txt.

    git fetch origin data/eaip
    python3 tools/build_vrp.py --check    # vergelijk, verandert niets (ook in aip_check.py)
    python3 tools/build_vrp.py --write

Regel: V|naam|lon|lat|veld. De Kooy, Oostwold en Texel noemen meldpunten alleen op de kaart (VAC), zonder coördinaten in de tekst.
De Kooy (26 dec): afgelezen uit de vectorlijnen van de VAC-kaart (AD 2 EHKD VAC-1, 19 FEB 2026) op de graadverdeling langs de rand; ijkpunten HDR VOR en midden CTR kloppen binnen 60 m. Verandert de kaart, lees ze dan opnieuw af. Oostwold en Texel staan er niet in.
"""
import html, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAD = os.path.join(ROOT, 'data', 'areadata.txt')
REF = os.environ.get('EAIP_REF', 'origin/data/eaip')


KAART = {'EHKD': '19 FEB 2026'}  # veld: datum op de kaart waarvan de punten zijn afgelezen


def aip():
    git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    out = []
    for f in sorted(git('ls-tree', '--name-only', REF, 'eaip/').split()):
        m = re.search(r'EH-AD_2_(EH[A-Z]{2})_1-en-GB\.html$', f)
        if not m: continue
        t = re.sub(r'<(script|style).*?</\1>', '', git('show', f'{REF}:{f}'), flags=re.S)
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
        b = re.search(r'VFR reporting points? positions?:?(.*?)(?= \d\.\d )', t, re.I)
        for nm, n, e in re.findall(r'([A-Z][A-Z-]+) (\d{6})N (\d{7})E', b[1]) if b else []:
            lo, la = int(e[:3]) + int(e[3:5]) / 60 + int(e[5:]) / 3600, int(n[:2]) + int(n[2:4]) / 60 + int(n[4:]) / 3600
            out.append(f'V|{nm}|{lo:.4f}|{la:.4f}|{m[1]}')
    return out


def app():
    return [l for l in open(PAD, encoding='utf-8').read().split('\n') if l.startswith('V|')]


def verschil():
    a, b = set(aip()), {l for l in app() if l.split('|')[4] not in KAART}
    return sorted(a - b), sorted(b - a), len(a)


if __name__ == '__main__':
    if '--write' in sys.argv:
        L = open(PAD, encoding='utf-8').read().split('\n'); i = next(k for k, l in enumerate(L) if l.startswith('V|'))
        kaart = [l for l in L if l.startswith('V|') and l.split('|')[4] in KAART]; L = [l for l in L if not l.startswith('V|')]; L[i:i] = sorted(aip() + kaart, key=lambda l: l.split('|')[4])
        open(PAD, 'w', encoding='utf-8', newline='\n').write('\n'.join(L))
    nieuw, weg, n = verschil()
    print(f'VFR-meldpunten: {n} in de AIP · nieuw of gewijzigd: {nieuw} · vervallen: {weg}')
    sys.exit(1 if nieuw or weg else 0)
