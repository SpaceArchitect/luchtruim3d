#!/usr/bin/env bash
# 11 dec (#12): test van tools/fetch_aup.js (EAUP/EUUP, alleen EH) + vangnet check_aup.py. Resultaat naar data/probe.
set -u
mkdir -p probe
npm i -s playwright@1.49.1 >/dev/null 2>&1 && npx -y playwright@1.49.1 install --with-deps chromium >/dev/null 2>&1
node tools/fetch_aup.js > probe/aup.txt 2>&1; echo "exit $?" >> probe/aup.txt
python3 tools/check_aup.py aup/*.json >> probe/aup.txt 2>&1; echo "check exit $?" >> probe/aup.txt
cp -r aup probe/ 2>/dev/null || true
