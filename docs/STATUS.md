# Status — lees dit eerst

*Bijgewerkt: 9 dec 2026 (geplande sessie). Backlog: `docs/BACKLOG.md` (enige lijst). Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`.*

## Live
- `main` **df20d18 (8 dec, PR 66)**: landschap in 3D (#18–#20), #80 corridor-missies, #94/#86/#92, #96. Terugdraaien: `release/2026-12-08d` (vóór landschap).
- Op develop, nog niet live: Token Monster (PR 73), les-link (PR 69).

## ❗ Wacht op Christian
1. **PR-overleg** zo 13 dec 10:00: https://claude.ai/artifact/Ta6j4viU39UkbMMbwnzrtr; daarna `feedback` uitlezen (ArtifactData).
2. **#99** vóór/na-screenshots ⚙-menu (zodra gebouwd).
3. NL2000-toestemming (mail 8 dec) — tot dan alleen inspiratie.

## Live data (8 dec, zie CLAUDE.md grens 1 en KENNIS)
- NOTAMs via FAA NMS-API (secrets staan, max 1 request/3 min) → #105 een week vergelijken, pas daarna live. EAUP/EUUP via publieke NOP → #11 spike. Nooit 'inactief'/'vrij', nooit groen.

## Half af
- #101 fps-daling sinds landschap (meten op de A55). #19/#20 GND bij hoge terreinen, #100 OSM-percelen (P3).
- `wip/relief` (mag weg bij opruimronde #2), `wip/test-split`, `wip/vindbaar-28nov`, `wip/nop-spike`, `wip/nms-check`.

## Eerstvolgende stappen
1. Top 5 uit BACKLOG: #106 bomen op banen · #101 fps · #99 ⚙-menu · #102 duinen · #15 missies heel NL · #103.
2. Live-gang (volledige suite groen): Token Monster + les-link + #93.
3. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40 min; alleen docs = overgeslagen) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Lokaal één e2e-run tegelijk; e2e gebruikt poort 8766. 1 SP ≈ 10 M tokens (ccusage).
