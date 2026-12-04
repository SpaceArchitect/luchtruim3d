"""Bugregister (#35, CLAUDE.md 'Bugregister: elke bug in LOG heeft een vaste regressietest in de suite').

Leest docs/LOG.md + docs/archief/LOG-*.md, vindt elke bug-regel en koppelt die aan tests in tools/e2e.py:
  1. tests die de regel zelf noemt (d_naam, ook d_naam_* als familie), of
  2. een koppeling in tools/bugregister.json (voor oude regels zonder testnaam; sleutel = stukje tekst uit de regel).
Faalt (exit 1) als een bug-regel geen test heeft, of een genoemde test niet (meer) in de suite staat.
Bekende gaten staan in bugregister.json onder "gaten" met een reden; die tellen niet als fout, maar worden wel getoond.

  python tools/bugregister.py          # controle (snel, geen browser)
  python tools/bugregister.py --md     # register als markdown-tabel op stdout
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUG = re.compile(r'(\*\*|\b)(kantel-)?bug\b', re.I)
NOT_BUG = re.compile(r'werkwijze|per bug|bugregister|bugjager|te veel bugs', re.I)
CAUSE = re.compile(r'\bOorzaak\b')  # bugs met een code (**0f …) noemen het woord 'bug' niet, wel de oorzaak
TEST = re.compile(r'\bd_[a-z0-9]+(?:_[a-z0-9*]+)*\*?')


def log_lines():
    files = sorted(glob.glob(os.path.join(ROOT, 'docs', 'archief', 'LOG-*.md'))) + [os.path.join(ROOT, 'docs', 'LOG.md')]
    for f in files:
        for i, ln in enumerate(open(f, encoding='utf-8'), 1):
            if ln.startswith('- ') and (BUG.search(ln[:90]) or CAUSE.search(ln)) and not NOT_BUG.search(ln[:120]):
                yield os.path.relpath(f, ROOT), i, ln.strip()


def suite_tests():
    """Alleen tests die gedefinieerd zijn én in de det-lijst van main() staan (een losse functie draait nooit mee)."""
    src = open(os.path.join(ROOT, 'tools', 'e2e.py'), encoding='utf-8').read()
    defined = set(re.findall(r'^async def (d_[a-z0-9_]+)', src, re.M))
    det = ''.join(re.findall(r'^\s+det = \[.*$', src, re.M)) + ''.join(re.findall(r'^EXTRA_DET\.append\(.*$', src, re.M))
    return defined & set(re.findall(r'\b(d_[a-z0-9_]+)\)', det))


def resolve(name, tests):
    """d_tilt_* of d_tilt* = familie; anders exacte naam."""
    if name.endswith('*'):
        pre = name.rstrip('*')
        return sorted(t for t in tests if t.startswith(pre))
    return [name] if name in tests else []


def main():
    cfg = json.load(open(os.path.join(ROOT, 'tools', 'bugregister.json'), encoding='utf-8'))
    tests, rows, errors = suite_tests(), [], []
    for f, i, ln in log_lines():
        named = sorted(set(TEST.findall(ln)))
        mapped = [t for key, ts in cfg['koppeling'].items() if key in ln for t in ts]
        gap = next((why for key, why in cfg['gaten'].items() if key in ln), None)
        found, missing = [], []
        for n in named + mapped:
            r = resolve(n, tests)
            (found.extend(r) if r else missing.append(n))
        # een genoemde test die niet bestaat is alleen fout als er verder niets dekt (LOG noemt soms ook hulpfuncties/oude namen)
        status = 'ok' if found else ('gat' if gap else 'FOUT')
        rows.append((f, i, ln, sorted(set(found)), missing, status, gap))
        if status == 'FOUT':
            errors.append(f'{f}:{i}: geen test gevonden{" (genoemd maar niet in de suite: " + ", ".join(missing) + ")" if missing else ""}\n    {ln[:160]}')
    if '--md' in sys.argv:
        print('| Waar | Bug | Test(s) |\n|---|---|---|')
        for f, i, ln, found, missing, status, gap in rows:
            print(f'| {os.path.basename(f)}:{i} | {ln[2:110].replace("|", "/")}… | {", ".join(found) or ("gat: " + gap if gap else "**geen**")} |')
        return 0
    ok = sum(r[5] == 'ok' for r in rows); gaps = [r for r in rows if r[5] == 'gat']
    print(f'bugregister: {len(rows)} bug-regels, {ok} met test, {len(gaps)} bekend gat, {len(errors)} fout')
    for f, i, ln, *_rest, gap in gaps:
        print(f'  gat {os.path.basename(f)}:{i}: {gap}')
    for e in errors: print('FOUT', e)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
