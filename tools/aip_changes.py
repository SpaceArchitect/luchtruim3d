#!/usr/bin/env python3
"""AIRAC-voorproef: wat wijzigt er écht in een eAIP-editie? De eAIP markeert wijzigingen zelf: <span class="deletedAIRAC"> = vervallen tekst, "changedAIRAC"/"newAIRAC" = nieuw.
Wie de HTML zonder die klassen leest, ziet oud en nieuw naast elkaar (21 dec: Lelystad '0600-2100 MON-FRI 0800-1600' leek een extra regel, was een vervanging).
  python tools/aip_changes.py [ref] [filter]     ref = origin/data/eaip-next (standaard), filter = regex op de bestandsnaam (standaard: alles wat VFR-luchtruim raakt)"""
import html, re, subprocess, sys
from html.parser import HTMLParser
VOID = {'br', 'col', 'img', 'hr', 'input', 'link', 'meta'}
def clean(h):
    """HTML zonder de vervallen (deletedAIRAC …) stukken, ook als een hele rij vervalt; voor elke parser die de geldende tekst wil."""
    out, i = [], 0
    for m in re.finditer(r'<(\w+)[^>]*class="[^"]*\bdeleted\w*[^"]*"[^>]*>', h):
        if m.start() < i: continue
        out.append(h[i:m.start()]); d, j = 1, m.end()
        for t in re.finditer(r'<(/?)%s\b[^>]*?(/?)>' % m.group(1), h[m.end():]):
            if t.group(2): continue
            d += -1 if t.group(1) else 1
            if d == 0: j = m.end() + t.end(); break
        i = j
    out.append(h[i:]); return ''.join(out)
class P(HTMLParser):
    def __init__(s): super().__init__(); s.st = []; s.out = []; s.row = ''; s.rows = []
    def handle_starttag(s, t, a):
        c = dict(a).get('class') or ''; k = '-' if re.search(r'\bdeleted', c) else '+' if re.search(r'\b(added|changed|new|inserted)(AIRAC|AMDT|NOTAM)?\b', c) else ''
        if t in ('tr', 'p', 'li', 'h1', 'h2', 'h3', 'h4'): s.flush()
        if t not in VOID: s.st.append((t, k))
    def handle_endtag(s, t):
        for i in range(len(s.st) - 1, -1, -1):
            if s.st[i][0] == t: del s.st[i:]; break
        if t == 'tr': s.flush()
    def handle_data(s, d):
        d = re.sub(r'\s+', ' ', d)
        if d.strip(): s.out.append((next((k for _, k in reversed(s.st) if k), ''), d.strip()))
    def flush(s):
        if any(k for k, _ in s.out): s.rows.append(s.out)
        s.out = []
def changes(h):
    p = P(); p.feed(h); p.flush(); R = []
    for r in p.rows:
        L = []
        for k, t in r:
            if L and L[-1][0] == k: L[-1][1] += ' ' + t
            else: L.append([k, t])
        R.append(' '.join(t if not k else ('[-' if k == '-' else '[+') + t + ']' for k, t in L))
    return R
def show(ref, f): return subprocess.run(['git', 'show', f'{ref}:{f}'], capture_output=True).stdout.decode('utf8', 'replace')
def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else 'origin/data/eaip-next'; flt = sys.argv[2] if len(sys.argv) > 2 else r'ENR|_1-en'
    n = 0
    for f in subprocess.run(['git', 'ls-tree', '-r', '--name-only', ref], capture_output=True, text=True).stdout.split():
        if not f.endswith('.html') or not re.search(flt, f): continue
        C = changes(show(ref, f))
        if C: print('=====', f); n += len(C)
        for c in C: print('  ', c[:600])
    print(f'{n} gewijzigde regels in {ref}')
def selftest():
    h = '<tr><td><span class="deletedAIRAC"><span>0600-2100</span></span> <span class="changedAIRAC">MON-FRI 0800-1600</span></td></tr><tr class="deletedAIRAC"><td>weg<span>x</span></td></tr><tr><td>blijft</td></tr>'
    c = clean(h); assert '0600-2100' not in c and 'weg' not in c and 'MON-FRI 0800-1600' in c and 'blijft' in c, c
    assert changes(h)[0] == '[-0600-2100] [+MON-FRI 0800-1600]', changes(h); print('aip_changes: zelftest OK')
if __name__ == '__main__': selftest() if '--test' in sys.argv else main()
