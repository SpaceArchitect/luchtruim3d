#!/usr/bin/env bash
# 11 dec (#12): headless verkenning van de publieke NOP (EAUP/EUUP). Alleen lezen; resultaat naar data/probe.
set -u
mkdir -p probe
npm i -s playwright@1.49.1 >/dev/null 2>&1 && npx -y playwright@1.49.1 install --with-deps chromium >/dev/null 2>&1
node tools/nop_probe.js || echo "probe faalde: $?" >> probe/nop.txt
ls -la probe >> probe/nop.txt
