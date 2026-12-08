#!/usr/bin/env python3
"""Bewaakt de vorm van docs/BACKLOG.md (Christian 8 dec: 'waarom volg je je eigen regels niet?').

Faalt als:
- een story als klaar gemarkeerd is (*live …*, *klaar …*, *gemerged …*, *opgelost …*, *gebouwd … live*) → schrappen + LOG-regel;
- een story-regel langer is dan MAX tekens → geschiedenis naar LOG, alleen het open deel laten staan;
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
    errs, seen = [], {}
    for i, line in enumerate(lines, 1):
        m = STORY.match(line)
        if not m:
            continue
        nr = m.group(0).split("#")[1].rstrip("*")
        if nr in seen:
            errs.append(f"r{i}: #{nr} komt dubbel voor (ook r{seen[nr]})")
        seen[nr] = i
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
