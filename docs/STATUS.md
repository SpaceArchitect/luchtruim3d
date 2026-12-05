# Status — lees dit eerst

*Bijgewerkt: 5 dec 2026 ±10:45 (geplande sessie vr 4 dec 22:47). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`, coördinatie in issue 26.*

## Live
- https://luchtruim3d.nl = `main` **04721b8 (5 dec)** = develop 8dfac69 + docs. Terugdraaien: `release/2026-12-05` (= 2 dec-versie).
- Inhoud: heel NL, Noordzee/Waddenzee, labels zo ver als je ziet, arcering en luchtruim vervagen dichtbij, starthoogte 2000 ft, klasse A zonder VFR-klaring, zweef vrij in TMZ Schiphol Area, UDP voor zweef, missies Gouda/De Kooy/Harlingen/Assen/Groningen, quiz, routebriefing, AIP SUP 03/2022, toeristenmodus (standaard aan), hoedjes (standaard uit), kantelfix #76.
- Branchbescherming main: testpoort verplicht, geen force-push/verwijderen (Christian 5 dec). Code naar main alleen als SHA met groene testpoort; docs mogen direct.

## Half af
- **`claude/chris-check-ronde11`** (testpoort loopt): Boyds open PR's 29, 31, 32, 33, 34 (#7, #30 quiz-niveaus, #16, #28 toestelmodellen A, #64 feedback, #75 SE) + #50 generator overal in NL (vanaf de sonde, start 2000 ft) + #20 bos/zand uit de landelijke tegels (data-osm-pbf 5 dec) + d_landcover. Bij groen: develop fast-forward naar die SHA, PR's 29/31–34 sluiten met verwijzing. Ronde 10 vervallen (rood op d_tiles/d_fly_start_alt, opgelost in 11).
- Daarna live: nieuwe check-branch develop + docs van main → groen → `release/<datum>` → main fast-forward.
- `wip/relief` (fps), `wip/test-split`, `wip/vindbaar-28nov` (privacytekst wacht op Christian), `wip/nop-spike` (NOP Office). `wip/bos`, `wip/bos2` kunnen weg (data staat op `data/osm-nl`).

## Eerstvolgende stappen
1. Ronde 11 landen (zie boven), dan live; #28-modellen en #50 laten zien (screenshot).
2. #22 UX-flow: 6 gelijke tegels (rondleiding, kaart, missies, verkenningsvlucht, uitdaging van vandaag = 1 willekeurig toestel per dag, quiz), voortgang op tegels, ⌂ Home, minder knoppen (#77).
3. #78 scorebord (na #22): Cloudflare Worker, nickname + LDNOOBW (nl/en/es/de/fr) + meldknop, geen IP's.
4. #15 ballon buiten het zuiden, #7 liggend, #5 stotter (A55), #68 bron kruishoogte, #69.
5. NOTAM/AUP wacht op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Integratie: per ronde één branch `claude/chris-check-<naam>` (testpoort op `claude/**-check-*`), na groen develop fast-forward. Boyds branches niet aanraken. `tools/merge_resolve.py` kan verwijderde namen terugbrengen (`maxTempo`).
- Verander je een gedeelde flow (sonde → vliegen), draai dan lokaal alle tests die hem gebruiken.
- Lokaal nooit twee e2e-runs op dezelfde `E2E_PORT`. 1 SP ≈ 10 M tokens (ccusage).
