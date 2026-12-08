#!/usr/bin/env python3
"""Test voor tools/check_backlog.py: elke foutsoort moet vallen, een nette backlog moet slagen.
Gebruik: python tools/test_check_backlog.py  (draait ook in de Action backlog-check)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_backlog  # noqa: E402

KOP = "# Backlog\n**Nummers**: nieuw punt = volgend vrij nummer (**nu #4**).\n\n## P1\n"
GOED = "- **#1** · 2 SP · **Titel** — wat open is. (Christian 8 dec)\n- **#2** · 1 SP · **Ander punt** — open.\n"


def run(tekst):
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(tekst)
    try:
        return check_backlog.main(f.name)
    finally:
        os.unlink(f.name)


GEVALLEN = [
    ("nette backlog", KOP + GOED, 0),
    ("klaar-markering live", KOP + GOED + "- **#3** · *live 5 dec* · 1 SP · **X** — y\n", 1),
    ("klaar-markering klaar", KOP + GOED + "- **#3** · *klaar 5 dec: z* · 1 SP · **X** — y\n", 1),
    ("klaar-markering gemerged", KOP + GOED + "- **#3** · *gemerged naar develop* · 1 SP · **X** — y\n", 1),
    ("klaar-markering (opgelost", KOP + GOED + "- **#3** · *(opgelost door #2)* · 1 SP · **X** — y\n", 1),
    ("open-markering mag", KOP + GOED + "- **#3** · *in behandeling: Boyd* · 1 SP · **X** — y\n", 0),
    ("te lange regel", KOP + GOED + "- **#3** · 1 SP · **X** — " + "a" * 520 + "\n", 1),
    ("vervolgregel onder story", KOP + GOED + "  Acceptatie: nog meer tekst\n", 1),
    ("dubbel nummer", KOP + GOED + "- **#2** · 1 SP · **Nog eens** — y\n", 1),
    ("nu #N te laag", KOP.replace("nu #4", "nu #2") + GOED, 1),
    ("nu #N ontbreekt", "# Backlog\n\n" + GOED, 1),
    ("subnummer 88b telt mee", KOP + GOED + "- **#88b** · 1 SP · **X** — y\n", 1),  # 88 ≥ nu #4
]


def main():
    fout = 0
    for naam, tekst, verwacht in GEVALLEN:
        kreeg = run(tekst)
        ok = kreeg == verwacht
        fout += not ok
        print(f"{'ok ' if ok else 'FOUT'} {naam}: verwacht {verwacht}, kreeg {kreeg}")
    echt = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "BACKLOG.md")
    if run(open(echt, encoding="utf-8").read()) != 0:
        print("FOUT docs/BACKLOG.md zelf voldoet niet")
        fout += 1
    print(f"{len(GEVALLEN) + 1 - fout}/{len(GEVALLEN) + 1} geslaagd")
    return 1 if fout else 0


if __name__ == "__main__":
    sys.exit(main())
