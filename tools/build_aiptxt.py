#!/usr/bin/env python3
"""AIP-verwijzingen voor de briefingvlucht (#66, Christian 6 dec): per luchtruimvolume en ENR 5.5-terrein
de eAIP-pagina van de geldende AIRAC, een anker en een tekstfragment dat echt op die pagina staat
(de link scrolt ernaartoe en markeert het: URL text fragment #:~:text=).

Bron: de eAIP-spiegel op branch data/eaip (tools/fetch_eaip.py). Draai bij elke AIRAC-wissel:
    git fetch origin data/eaip && python3 tools/build_aiptxt.py
Schrijft data/aiptxt.txt:
    #edition|AIRAC AMDT 12-2026_2026_11_26|2026-11-26
    ident|pagina|anker|tekst      (tekst leeg = niet op de pagina gevonden: link zonder markering)
Alleen standaardbibliotheek.
"""
import html, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = 'origin/data/eaip'
PAGE = {'CTR': 'ENR 2.1', 'TMA': 'ENR 2.1', 'CTA': 'ENR 2.1', 'ATZ': 'ENR 2.2', 'RMZ': 'ENR 2.2', 'TMZ': 'ENR 2.2',
        'P': 'ENR 5.1', 'R': 'ENR 5.1', 'D': 'ENR 5.1', 'TRA': 'ENR 5.2', 'TSA': 'ENR 5.2', 'UAS': 'ENR 5.2',
        'LFA': 'ENR 5.2', 'PJA': 'ENR 5.5', 'GLD': 'ENR 5.5', 'CLIMB': 'ENR 5.5'}


def show(path):
    try:
        return subprocess.run(['git', 'show', f'{REF}:{path}'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    except subprocess.CalledProcessError:
        return None


_cache = {}


def text(page):
    if page not in _cache:
        raw = show('eaip/EH-' + page.replace(' ', '_') + '-en-GB.html')
        if raw is None:
            _cache[page] = None
        else:
            t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', raw, flags=re.S)
            _cache[page] = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
    return _cache[page]


def found(t, phrase):  # zoals de browser: hoofdletterongevoelig, op woordgrenzen
    return bool(re.search(r'(?<![A-Za-z0-9])' + re.escape(phrase) + r'(?![A-Za-z0-9])', t, re.I))


def main():
    meta = show('eaip/meta.json')
    if not meta:
        sys.exit('geen eAIP-spiegel: git fetch origin data/eaip')
    meta = json.loads(meta)
    ad = sorted({m.group(1) for p in meta['pages'] for m in [re.match(r'EH-AD 2 (EH[A-Z]{2}) 1-en-GB\.html$', p)] if m})
    out = [f"#edition|{meta['edition']}|{meta['effective']}"]
    miss = []
    air = [l.split('|') for l in open(os.path.join(ROOT, 'data', 'airspace.txt'), encoding='utf-8').read().strip().split('\n')]
    for f in air:
        L, ident, name = f[0], f[1], f[2]
        ic = ident[:4]
        if L in ('CTR', 'ATZ') and ic in ad:
            page, anchor = f'AD 2 {ic} 1', 'AD2.17_TITLE'
        else:
            page, anchor = 'ENR 5.5' if ident.startswith('EHAASFLA') else 'ENR 2.2' if re.fullmatch(r'EHTSA(1[6-9]|2[0-478])[AB]?', ident) else PAGE.get(L, 'ENR 2.1'), ''
        t = text(page) or ''
        if ident == 'EHSUP28': out.append(f'{ident}|ENR 5.1||'); continue  # tijdelijk gebied: staat in AIP SUP 28/2026, niet in ENR 5.1
        nm = re.sub(r'\s+\d+[A-Z]?$', '', name).strip()
        base = re.sub(r'^(RMZ|TMZ|ATZ)\s+', '', nm)
        if L in ('CTR', 'TMA', 'CTA', 'RMZ', 'TMZ', 'ATZ'):  # naam eerst: de ICAO-code staat overal op de pagina (eerste treffer = bovenaan)
            cands = [name, f'{base} {L}', f'{L} {base}', nm, nm.replace(' sector', ''), base] + ([ident] if len(ident) > 4 else [])  # #152: RMZ Budel A/B staan er alleen als ident
            if L == 'RMZ' and re.match(r'^RMZ \S+ [AB]$', name): cands.insert(0, ident)
        else:
            cands = [ident, name, nm, nm.replace(' sector', '')]
        ph = next((c for c in cands if c and len(c) > 3 and found(t, c)), '')
        if not ph:
            miss.append(ident)
        out.append(f'{ident}|{page}|{anchor}|{ph}')
    t55, t53 = text('ENR 5.5') or '', text('ENR 5.3') or ''
    for l in open(os.path.join(ROOT, 'data', 'enr55.txt'), encoding='utf-8').read().strip().split('\n'):
        f = l.split('|')
        nm, ident = f[1], f[2]
        pag, t = ('ENR 5.3', t53) if f[0] == 'gas' else ('ENR 5.5', t55)
        parts = [nm] + [p.strip() for p in reversed(nm.split('/'))]
        # #96: dezelfde naam staat vaak meerdere keren op ENR 5.5 (Malden lier én modelvliegen) en het tekstfragment pakt
        # de eerste treffer → eerst 'NAAM (IDENT)', zoals de eAIP elk terrein kopt; daarna pas de kale naam of de ident.
        parts = [f'{p} ({ident})' for p in parts] + [ident] + parts
        ph = next((c for c in parts if c and len(c) > 3 and found(t, c)), '')
        if not ph:
            miss.append(ident)
        out.append(f'{ident}|{pag}||{ph}')
    open(os.path.join(ROOT, 'data', 'aiptxt.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
    print(meta['edition'], len(out) - 1, 'verwijzingen,', len(miss), 'zonder tekst:', ' '.join(miss[:30]))


if __name__ == '__main__':
    main()
