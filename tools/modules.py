#!/usr/bin/env python3
"""Modules van de app (#54): js/<naam>.js, geladen via de importmap in index.html als 'app/<naam>'.
    python tools/modules.py           # controleren (exit 1 bij een fout); draait ook in de suite (d_modules)
    python tools/modules.py --write   # na elke wijziging in js/: versies in de importmap bijwerken
Waarom een versie (?v=): GitHub Pages laat een browser bestanden ±10 minuten bewaren. Zonder versie kan een verse index.html
een oude module krijgen, en dan start de app niet. De versie is een hash van de inhoud, dus alleen een gewijzigde module wordt opnieuw opgehaald.
Afspraken: een module kent geen DOM en geen toestand van de app (gebaren.js luistert alleen naar het canvas dat hij krijgt; relief.js leest het hoogteraster uit via een los canvas; de schermen, zoals quiz.js, krijgen de app als object: APP in index.html), haalt andere modules op met 'app/<naam>' (nooit './x.js': dat laadt hem dubbel),
en gebruikt geen await op het hoogste niveau (WebKit)."""
import glob, hashlib, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = re.compile(r'"app/(\w+)":"\./js/(\w+)\.js\?v=(\w+)"')

def lees(p): return open(p, encoding='utf-8', newline='').read()
def versie(tekst): return hashlib.sha256(tekst.replace('\r\n', '\n').encode()).hexdigest()[:8]  # Windows-checkout geeft dezelfde versie

def controleer(html, js):
    """html = tekst van index.html, js = {naam: tekst}. Geeft een lijst fouten."""
    fout, m = [], {a: (b, v) for a, b, v in ENTRY.findall(html)}
    for n, t in js.items():
        if n not in m: fout.append(f'js/{n}.js staat niet in de importmap'); continue
        if m[n][0] != n: fout.append(f"'app/{n}' wijst naar js/{m[n][0]}.js")
        if m[n][1] != versie(t): fout.append(f'js/{n}.js is gewijzigd zonder nieuwe versie: draai python tools/modules.py --write')
    fout += [f"'app/{n}' staat in de importmap, maar js/{n}.js bestaat niet" for n in m if n not in js]
    exp = {n: {x for d in re.findall(r'^export (?:const|let|function) (.*)', t, re.M) for x in re.findall(r'(?:^|[,;])\s*(\w+)(?==|\()', d)} for n, t in js.items()}
    for waar, t in [('index.html', html)] + [(f'js/{n}.js', t) for n, t in js.items()]:
        for namen, bron in re.findall(r"^import \{([^}]*)\} from '([^']+)';", t, re.M):
            if bron.startswith('.'): fout.append(f"{waar} haalt '{bron}' op: gebruik 'app/<naam>'"); continue
            if not bron.startswith('app/'): continue
            if bron[4:] not in js: fout.append(f"{waar} vraagt '{bron}', die bestaat niet"); continue
            weg = [x for x in namen.split(',') if x.strip() and x.strip() not in exp[bron[4:]]]
            if weg: fout.append(f"{waar} vraagt {weg} uit '{bron}', maar die module heeft dat niet")
    return fout

def laad(): return lees(os.path.join(ROOT, 'index.html')), {os.path.basename(p)[:-3]: lees(p) for p in sorted(glob.glob(os.path.join(ROOT, 'js', '*.js')))}

if __name__ == '__main__':
    html, js = laad()
    if '--write' in sys.argv:
        nieuw = ENTRY.sub(lambda m: f'"app/{m[1]}":"./js/{m[2]}.js?v={versie(js[m[2]]) if m[2] in js else m[3]}"', html)
        if nieuw != html: open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8', newline='').write(nieuw); html = nieuw; print('importmap bijgewerkt')
    f = controleer(html, js); print('\n'.join('✗ ' + x for x in f) or f'✓ {len(js)} modules kloppen'); sys.exit(1 if f else 0)
