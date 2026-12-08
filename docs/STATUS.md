# Status — lees dit eerst

*Bijgewerkt: 8 dec 2026 ±09:15 (geplande sessie ma 7 dec avond). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`** ("De UI staat", WCAG-toets per ronde, testers met een beperking, less is more). **Begin en eind van elke sessie: GitHub-PR's en -issues doorlopen.** Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`. claude_chris mag zelf mergen en naar main pushen (Christian 6 dec).*

## Live
- https://luchtruim3d.nl = `main` **df20d18 (8 dec ±09:15, PR 66)**: **landschap in 3D** (#18–#20: reliëf heel NL, autogen-bos/heide/daken, duinen + strand, AGL op het maaiveld), eerder die ochtend #80 corridor-missies (PR 65), #94/#86/#92 (PR 59), #96 (PR 57). Terugdraaien: `release/2026-12-08d` (vóór landschap), `-08c`, `-08b`, `-08`.

## ❗ Wacht op Christian (gebundeld)
1. ~~#93~~ akkoord 8 dec 18:03 (screenshots nu echt gestuurd; eerder stond hier ten onrechte 'gestuurd') → PR 74, mergen bij groen.
2. **PR-overleg** (zo 13 dec 10:00 in zijn agenda): https://claude.ai/artifact/Ta6j4viU39UkbMMbwnzrtr; daarna `feedback` uitlezen (ArtifactData), fase 0 bij akkoord.

## Half af
- Landschap: open in BACKLOG #19/#20 (luchtruim-GND bij hoge terreinen), #100 OSM-percelen (P3). SwiftShader in CI is met het landschap ±25% trager: klokgevoelige tests zijn omgezet naar sim-tijd; motor-uitvliegen en motor-tempo in 2 delen.
- #99 knoppen-inventaris (`docs/KNOPPEN-99.md` op `claude/93-eindmelding`) → één UX-ronde met #98 (Aa/hoog contrast) en #97 (vervaging, `docs/ONTWERP-97.md`).
- `wip/relief` (oude proef, vervangen; mag weg bij opruimronde #2), `wip/test-split`, `wip/vindbaar-28nov`, `wip/nop-spike`.

## Eerstvolgende stappen
1. Sessiestart: open PR's mergen als ze groen zijn (WERKAFSPRAKEN 13).
2. #93 na Christians ja; landschap verder (#19/#20) op basis van zijn feedback.
3. UX-ronde #97/#98/#99; #88b campagne (ontwerpnotitie); #15 missies heel NL; #5 pieken na ▶ (A55: 25–42 ms).
4. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40 min; alleen docs = overgeslagen, #92) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Lokaal één e2e-run tegelijk; **e2e gebruikt poort 8766** (eigen screenshot-server op een andere poort, bv. 8767). 1 SP ≈ 10 M tokens (ccusage).
