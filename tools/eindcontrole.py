#!/usr/bin/env python3
"""#137 Eindcontrole als script (Christian 12 dec: 'het middel niet erger dan de kwaal'). Lokaal, geen CI.
Rood = geen eindbericht. Controleert voor de sessie van --datum (standaard vandaag; vóór 12:00 ook gisteren, want sessies starten 22:47):
  1 KLAAR     een nummer dat de LOG van deze sessie 'klaar'/'geschrapt' noemt, staat nog als story in BACKLOG
  2 ISSUES    open GitHub-issue zonder BACKLOG-verwijzing (tools/check_issues.py; overslaan met --offline)
  3 STATUS    'Bijgewerkt:' in STATUS is ouder dan de laatste live-gang in LOG
  4 SP        SP-regel van deze sessie ontbreekt, of 'gemeten ±X' ligt buiten 24–26 (budget 25 ± 1; ander budget: --budget B)
  + DOCS      tools/check_docs.py
Gebruik: python tools/eindcontrole.py [--datum 18-12] [--budget 25] [--offline]"""
import datetime, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MND = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
VAST = {1, 2, 3}  # terugkerende stories, nooit schrappen
lees = lambda p: open(os.path.join(ROOT, p), encoding='utf-8').read()


def datums(arg, nu):
    if arg:
        d, m = arg.split('-'); return {f"{int(d)} {MND[int(m) - 1]}"}
    ds = {f"{nu.day} {MND[nu.month - 1]}"}
    if nu.hour < 12:
        g = nu - datetime.timedelta(days=1); ds.add(f"{g.day} {MND[g.month - 1]}")
    return ds


def sessie_regels(log, ds):
    pat = re.compile(r"^- (\d{1,2})(?:[–-]\d{1,2})? (" + "|".join(MND) + r")\b")
    return [r for r in log.splitlines() if (m := pat.match(r)) and f"{int(m.group(1))} {m.group(2)}" in ds]


def klaar_nummers(regels):
    nrs = set()
    for r in regels:
        for m in re.finditer(r"#(\d+)\b[^.;:]{0,40}?\b(klaar|geschrapt)\b|\b(klaar|geschrapt)\b[^.;:]{0,15}?#(\d+)\b", r):
            nrs.add(int(m.group(1) or m.group(4)))
    return nrs - VAST


def backlog_nummers(back):
    return {int(n) for n in re.findall(r"^- \*\*#(\d+)\*\*", back, re.M)}


def dag(s):
    m = re.search(r"(\d{1,2})(?:[–-]\d{1,2})? (" + "|".join(MND) + r")", s)
    return (MND.index(m.group(2)), int(m.group(1))) if m else None


def main(argv):
    nu = datetime.datetime.now()
    a = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    budget = float(a('--budget', 25)); ds = datums(a('--datum'), nu)
    log, back, status = lees('docs/LOG.md'), lees('docs/BACKLOG.md'), lees('docs/STATUS.md')
    regels, fout = sessie_regels(log, ds), []
    for n in sorted(klaar_nummers(regels) & backlog_nummers(back)):
        fout.append(f"KLAAR: #{n} staat in LOG als klaar/geschrapt maar nog in BACKLOG")
    live = [r for r in log.splitlines() if '**live**' in r and dag(r)]
    bij = re.search(r"Bijgewerkt: ([^*(]+)", status)
    if live and bij and dag(bij.group(1)) and 0 < ((dag(live[-1])[0] - dag(bij.group(1))[0]) * 31 + dag(live[-1])[1] - dag(bij.group(1))[1]) % 372 < 186:  # over de jaarwisseling heen: 2 jan is nieuwer dan 26 dec
        fout.append(f"STATUS: bijgewerkt '{bij.group(1).strip()}' is ouder dan de laatste live-gang ({live[-1][2:20]}…)")
    sp = [r for r in regels if re.match(r"^- [^:]{1,20} SP", r)]
    gem = [float(m.group(1).replace(',', '.')) for r in sp if (m := re.search(r"gemeten ±?(\d+(?:[.,]\d+)?)", r))]
    if not gem:
        fout.append(f"SP: geen SP-regel met 'gemeten ±X' voor {', '.join(sorted(ds))}")
    elif not (budget - 1 <= gem[-1] <= budget + 1):
        fout.append(f"SP: gemeten {gem[-1]:g} SP, buiten {budget - 1:g}–{budget + 1:g} → in het eindbericht zeggen waarom")
    for naam, cmd in [('DOCS', ['tools/check_docs.py'])] + ([] if '--offline' in argv else [('ISSUES', ['tools/check_issues.py'])]):
        p = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True)
        if p.returncode: fout.append(f"{naam}: " + (p.stdout + p.stderr).strip().replace('\n', '\n  '))
    print('\n'.join(fout) or f"EINDCONTROLE groen ({', '.join(sorted(ds))})")
    return 1 if fout else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
