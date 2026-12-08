#!/usr/bin/env python3
"""Test voor tools/check_docs.py: elke regel moet rood worden op een kapot voorbeeld en groen op een net voorbeeld.
Gebruik: python tools/test_check_docs.py  (draait ook in de Action backlog-check)."""
import datetime
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_docs  # noqa: E402

D = datetime.date(2026, 12, 8)
KORT = "# Log\n\n## November 2026 in het kort (volledig: archief)\n- Bronnen: LVNL.\n\n"
DEC = "## December 2026\n- 1 dec: a\n- 2 dec: b\n- 2 dec SP: c\n- 6–7 dec: d\n- 7 dec: e\n- 7–8 dec SP: f\n- 8 dec: g\n"
NOV_ARCH = "# Log november 2026\n- 2026-11-09 a\n- 30 nov: b\n"


def log(tekst, vandaag=D):
    return len(check_docs.check_log(tekst, vandaag))


def archief(tekst, logtekst=KORT + DEC, naam="LOG-2026-11.md"):
    d = tempfile.mkdtemp()
    try:
        p = os.path.join(d, naam)
        open(p, "w", encoding="utf-8").write(tekst)
        return len(check_docs.check_archief(p, logtekst))
    finally:
        shutil.rmtree(d)


def omvang(bestanden):
    d = tempfile.mkdtemp()
    try:
        for f, inhoud in bestanden.items():
            os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
            open(os.path.join(d, f), "w", encoding="utf-8").write(inhoud)
        return len(check_docs.check_omvang(d))
    finally:
        shutil.rmtree(d)


GEVALLEN = [
    # (naam, uitkomst, verwacht: 0 = groen, > 0 = rood)
    ("LOG net", lambda: log(KORT + DEC), 0),
    ("LOG-VOLGORDE dag terug", lambda: log(KORT + DEC + "- 5 dec: te laat\n"), 1),
    ("LOG-VOLGORDE bereik te vroeg", lambda: log(KORT + DEC + "- 3–4 dec: x\n"), 1),
    ("LOG-DATUM zonder datum", lambda: log(KORT + DEC + "- losse regel\n"), 1),
    ("LOG-DATUM verkeerde maand", lambda: log(KORT + DEC + "- 9 nov: x\n"), 1),
    ("LOG-REGEL vervolgregel", lambda: log(KORT + DEC + "  vervolg van g\n"), 1),
    ("LOG-REGEL te lang", lambda: log(KORT + DEC + "- 8 dec: " + "a" * 1300 + "\n"), 1),
    ("LOG-MAAND vorige maand vóór de 28e", lambda: log(KORT + "## November 2026\n- 30 nov: x\n" + DEC), 0),
    ("LOG-MAAND vorige maand na de 28e", lambda: log("## November 2026\n- 30 nov: x\n" + DEC, datetime.date(2026, 12, 29)), 1),
    ("LOG-MAAND twee maanden oud", lambda: log("## Oktober 2026\n- 30 okt: x\n" + DEC), 1),
    ("LOG-MAAND jaarwissel", lambda: log("## December 2026\n- 30 dec: x\n## Januari 2027\n- 2 jan: y\n", datetime.date(2027, 1, 5)), 0),
    ("ARCHIEF net", lambda: archief(NOV_ARCH), 0),
    ("ARCHIEF regel van andere maand", lambda: archief(NOV_ARCH + "- 1 dec: x\n"), 1),
    ("ARCHIEF iso andere maand", lambda: archief(NOV_ARCH + "- 2026-10-31 x\n"), 1),
    ("ARCHIEF zonder in-het-kort", lambda: archief(NOV_ARCH, logtekst=DEC), 1),
    ("OMVANG net", lambda: omvang({"CLAUDE.md": "x" * 100, "docs/STATUS.md": "a\n" * 10}), 0),
    ("OMVANG CLAUDE bloemkool", lambda: omvang({"CLAUDE.md": "x" * 20001}), 1),
    ("OMVANG STATUS te veel regels", lambda: omvang({"docs/STATUS.md": "a\n" * 31}), 1),
    ("OMVANG STATUS te groot", lambda: omvang({"docs/STATUS.md": "x" * 3001}), 1),
]


def main():
    fout = 0
    for naam, f, verwacht in GEVALLEN:
        n = f()
        ok = (n == 0) if verwacht == 0 else (n >= 1)
        fout += not ok
        print(f"{'ok ' if ok else 'FOUT'} {naam}: {n} fout(en)")
    if check_docs.main() != 0:
        print("FOUT de echte docs voldoen niet")
        fout += 1
    print(f"{len(GEVALLEN) + 1 - fout}/{len(GEVALLEN) + 1} geslaagd")
    return 1 if fout else 0


if __name__ == "__main__":
    sys.exit(main())
