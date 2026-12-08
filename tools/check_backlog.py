#!/usr/bin/env python3
"""Bewaakt de vorm van docs/BACKLOG.md (Christian 8 dec: 'waarom volg je je eigen regels niet?').

Faalt als:
- een story als klaar gemarkeerd is (*live …*, *klaar …*, *gemerged …*, *opgelost …*, *gebouwd … live*) → schrappen + LOG-regel;
- een story-regel langer is dan MAX tekens → geschiedenis naar LOG, alleen het open deel laten staan;
- een story meer dan één regel heeft (ingesprongen vervolgregel) → alles op één regel, rest naar LOG;
- een nummer dubbel voorkomt;
- 'nu #N' in de kop niet groter is dan het hoogste gebruikte nummer.
Gebruik: python tools/check_backlog.py [pad]
"""
import re
import sys

MAX = 500
DONE = re.compile(r"^\s*-\s*\*\*#[0-9a-z]+\*\*\s*·\s*\*\(?\s*(live|klaar|gemerged|opgelost)\b", re.I)
STORY = re.compile(r"^\s*-\s*\*\*#(\d+)[a-z]?\*\*")


def main(path="docs/BACKLOG.md"):
    lines = open(path, encoding="utf-8").read().splitlines()
    errs, seen, prev = [], {}, None
    for i, line in enumerate(lines, 1):
        m = STORY.match(line)
        if not m:
            if prev and line.strip() and line[:1] in (" ", "\t"):
                errs.append(f"r{i}: #{prev} loopt door op een volgende regel → één regel per story, rest naar LOG")
            elif not line.strip() or line.startswith("#"):
                prev = None
            continue
        nr = m.group(0).split("#")[1].rstrip("*")
        if nr in seen:
            errs.append(f"r{i}: #{nr} komt dubbel voor (ook r{seen[nr]})")
        seen[nr] = i
        prev = nr
        if DONE.match(line):
            errs.append(f"r{i}: #{nr} is als klaar gemarkeerd → schrappen + regel in docs/LOG.md")
        if len(line) > MAX:
            errs.append(f"r{i}: #{nr} is {len(line)} tekens (max {MAX}) → geschiedenis naar LOG, alleen het open deel laten staan")
    nu = re.search(r"nu #(\d+)", "\n".join(lines[:15]))
    hoogste = max((int(re.match(r"\d+", n).group()) for n in seen), default=0)
    if not nu:
        errs.append("kop: 'nu #N' (volgend vrij nummer) ontbreekt")
    elif int(nu.group(1)) <= hoogste:
        errs.append(f"kop: 'nu #{nu.group(1)}' maar #{hoogste} bestaat al → nu #{hoogste + 1}")
    for e in errs:
        print("BACKLOG:", e)
    print(f"BACKLOG: {len(seen)} stories, {len(errs)} fout(en)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
