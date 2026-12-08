#!/usr/bin/env python3
"""Bewaakt de vaste afspraken over de documentatie (Christian 8 dec: 'Claude houdt zich niet altijd aan zijn eigen afspraken').

Regels (elk met een eigen code, zodat een fout precies zegt wat er mis is):
  LOG-DATUM    elke regel onder '## <Maand jjjj>' begint met een datum van die maand ('- 8 dec', '- 7–8 dec')
  LOG-VOLGORDE datums lopen op (nieuwste onderaan); een bereik '7–8 dec' mag tussen regels van dag 7 en 8 staan
  LOG-MAAND    alleen de lopende maand in LOG; de vorige maand mag tot de 28e blijven staan (opruimronde #2 na de AIRAC),
               oudere maanden horen in docs/archief/LOG-<jjjj-mm>.md met een '<Maand> in het kort'-blok in LOG
  LOG-REGEL    één regel per stuk: geen ingesprongen vervolgregels, hooguit LOG_MAX tekens
  ARCHIEF      docs/archief/LOG-<jjjj-mm>.md bevat alleen regels van die maand, en LOG heeft er een '<Maand jjjj> in het kort'-blok bij
  OMVANG       CLAUDE.md, STATUS en de andere vaste docs blijven onder hun plafond (geen bloemkool)
  BACKLOG      tools/check_backlog.py (klaar = schrappen, één korte regel per story, unieke nummers)
Bug-regels in LOG met een test: tools/bugregister.py (apart, draait in dezelfde Action).
Gebruik: python tools/check_docs.py [repo-root] [--vandaag jjjj-mm-dd]
"""
import datetime
import glob
import os
import re
import sys

MAANDEN = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
VOLUIT = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"]
LOG_MAX = 1200
# Plafonds in bytes (8 dec: CLAUDE 19,0 kB, STATUS 2,4 kB / 25 regels). Verhogen mag alleen met een LOG-regel waarom.
OMVANG = {"CLAUDE.md": 20000, "docs/STATUS.md": 3000, "docs/WERKAFSPRAKEN.md": 8000,
          "docs/KENNIS.md": 8000, "docs/UX-TESTEN.md": 6000, "docs/BACKLOG.md": 20000}
STATUS_REGELS = 30
DATUM = re.compile(r"^- (\d{1,2})(?:[–-](\d{1,2}))? (" + "|".join(MAANDEN) + r")\b")
ISO = re.compile(r"^- (\d{4})-(\d{2})-(\d{2})\b")
KOP = re.compile(r"^## (" + "|".join(v.capitalize() for v in VOLUIT) + r") (\d{4})\s*$")


def check_log(tekst, vandaag, naam="docs/LOG.md"):
    errs, sectie, max_dag = [], None, 0
    for i, r in enumerate(tekst.splitlines(), 1):
        if r.startswith("## "):
            m = KOP.match(r)
            sectie = (int(m.group(2)), VOLUIT.index(m.group(1).lower()) + 1) if m else None
            max_dag = 0
            if sectie:
                jaar, mnd = sectie
                vorige = (vandaag.year, vandaag.month - 1) if vandaag.month > 1 else (vandaag.year - 1, 12)
                if sectie == (vandaag.year, vandaag.month):
                    pass
                elif sectie == vorige and vandaag.day <= 28:
                    pass
                else:
                    errs.append(f"LOG-MAAND {naam}:{i}: '{r[3:]}' hoort in docs/archief/LOG-{jaar}-{mnd:02d}.md (+ 'in het kort'-blok)")
            continue
        if sectie is None:
            continue
        if r[:1] in (" ", "\t") and r.strip():
            errs.append(f"LOG-REGEL {naam}:{i}: ingesprongen vervolgregel → één regel per stuk")
            continue
        if not r.startswith("- "):
            continue
        if len(r) > LOG_MAX:
            errs.append(f"LOG-REGEL {naam}:{i}: {len(r)} tekens (max {LOG_MAX})")
        m = DATUM.match(r)
        if not m or MAANDEN.index(m.group(3)) + 1 != sectie[1]:
            errs.append(f"LOG-DATUM {naam}:{i}: begint niet met een datum van deze maand: {r[:40]!r}")
            continue
        a, b = int(m.group(1)), int(m.group(2) or 0)
        if b:  # bereik: het einde mag niet vóór wat er al stond liggen
            if b < max_dag:
                errs.append(f"LOG-VOLGORDE {naam}:{i}: {a}–{b} na dag {max_dag}")
        elif a < max_dag:
            errs.append(f"LOG-VOLGORDE {naam}:{i}: dag {a} na dag {max_dag} (nieuwste onderaan)")
        else:
            max_dag = a
    return errs


def check_archief(pad, logtekst=""):
    errs = []
    m = re.search(r"LOG-(\d{4})-(\d{2})\.md$", pad)
    if not m:
        return errs
    mnd = int(m.group(2))
    kort = f"## {VOLUIT[mnd - 1].capitalize()} {m.group(1)} in het kort"
    if kort not in logtekst:
        errs.append(f"ARCHIEF {os.path.basename(pad)}: LOG mist het blok '{kort[3:]}' (wat nog geldt)")
    for i, r in enumerate(open(pad, encoding="utf-8"), 1):
        d, iso = DATUM.match(r), ISO.match(r)
        if d and MAANDEN.index(d.group(3)) + 1 != mnd:
            errs.append(f"ARCHIEF {os.path.basename(pad)}:{i}: regel van {d.group(3)} in het archief van maand {mnd:02d}")
        if iso and (iso.group(1), iso.group(2)) != (m.group(1), m.group(2)):
            errs.append(f"ARCHIEF {os.path.basename(pad)}:{i}: regel van {iso.group(1)}-{iso.group(2)} in het verkeerde archief")
    return errs


def check_omvang(root):
    errs = []
    for f, maxb in OMVANG.items():
        p = os.path.join(root, f)
        if os.path.exists(p):
            n = os.path.getsize(p)
            if n > maxb:
                errs.append(f"OMVANG {f}: {n} bytes (max {maxb}) → inkorten; naslag naar KENNIS/archief")
    p = os.path.join(root, "docs", "STATUS.md")
    if os.path.exists(p):
        n = sum(1 for _ in open(p, encoding="utf-8"))
        if n > STATUS_REGELS:
            errs.append(f"OMVANG docs/STATUS.md: {n} regels (max {STATUS_REGELS}, ≤ 1 scherm)")
    return errs


def main(root=None, vandaag=None):
    root = root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    vandaag = vandaag or datetime.date.today()
    log = open(os.path.join(root, "docs", "LOG.md"), encoding="utf-8").read()
    errs = check_log(log, vandaag)
    for p in sorted(glob.glob(os.path.join(root, "docs", "archief", "LOG-*.md"))):
        errs += check_archief(p, log)
    errs += check_omvang(root)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import check_backlog
    bl = os.path.join(root, "docs", "BACKLOG.md")
    if os.path.exists(bl) and check_backlog.main(bl):
        errs.append("BACKLOG: zie de regels hierboven")
    for e in errs:
        print("DOCS:", e)
    print(f"DOCS: {len(errs)} fout(en)")
    return 1 if errs else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    v = None
    if "--vandaag" in args:
        k = args.index("--vandaag")
        v = datetime.date.fromisoformat(args[k + 1])
        del args[k:k + 2]
    sys.exit(main(args[0] if args else None, v))
