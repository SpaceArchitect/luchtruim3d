# Status — lees dit eerst

*Bijgewerkt: 8 dec 2026 21:00 (chat Christian). Backlog: **`docs/BACKLOG.md`** (enige lijst). Overzicht voor Christian: **`docs/OVERZICHT.md`**. Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`**.*

## Live
- https://luchtruim3d.nl = `main` **df20d18 (8 dec ±09:15, PR 66)**: **landschap in 3D** (#18–#20: reliëf heel NL, autogen-bos/heide/daken, duinen + strand, AGL op het maaiveld), eerder die ochtend #80 corridor-missies (PR 65), #94/#86/#92 (PR 59), #96 (PR 57). Terugdraaien: `release/2026-12-08d` (vóór landschap), `-08c`, `-08b`, `-08`.

## ❗ Wacht op Christian (gebundeld)
1. **PR-overleg** (zo 13 dec 10:00 in zijn agenda): https://claude.ai/artifact/Ta6j4viU39UkbMMbwnzrtr; daarna `feedback` uitlezen (ArtifactData), fase 0 bij akkoord.

## Chat Christian 8 dec 18:00–18:35 (verwerkt in BACKLOG/LOG/OVERZICHT)
- Gemerged naar develop, **nog niet live**: Token Monster (PR 73), les-link (PR 69). #93 akkoord → PR 74, mergen bij groen.
- **#99 ⚙-menu opschonen** naar top 5 plek 2: elke instelling één keer, dubbele/nutteloze knoppen weg, 'Toon tot' en 'Ik vlieg tot'-keuzelijsten weg (besluit), 'Les maken' vindbaar. Christian ziet vóór/na-screenshots vóór live.
- **#104** eigen lessen terugzien/aanpassen (link blijft de drager; aanpassen = nieuwe link, geen server: akkoord Christian).
- Starthoogte: geen wijziging (LOG 8 dec). Nieuw: `docs/OVERZICHT.md`, elke sessie bijwerken en ook naar main.

## Chat Christian 8 dec 20:35–21:00: live data (verwerkt in CLAUDE.md grens 1, BACKLOG, LOG, KENNIS)
- **Grens 1 verbreed:** NOTAMs mogen uit de FAA NMS-API (mail verstuurd; FAA antwoordde 8 dec 21:50: test-API-key onderweg → Christian zet secrets `NMS_CLIENT_ID`/`NMS_CLIENT_SECRET`) of EasyVFR; EAUP/EUUP uit de publieke NOP (eerst gebruiksvoorwaarden checken). Altijd bron, geldig-tijd en opgehaald-tijd.
- **Nooit 'inactief'/'vrij'.** Wel: kort 'niet in EAUP 06:00 · check zelf', aantikken = volledige zin; volume gedimd, nooit groen (#13).
- **#105 nieuw:** een week FAA ↔ EasyVFR/Homebriefing vergelijken, start zodra FAA-toegang er is. #65 klaar, #11 wacht niet meer op Frank/NOP Office.
- Franks methode (FAA client-credentials, headless browser op de NOP, stoplicht + Action die een issue opent): `docs/KENNIS.md`. Zijn repo heeft geen licentie → alleen ideeën (grens 3).
- Geen prioriteitswijziging: de top 5 hieronder blijft; #11 (spike NOP, 2 SP) mag erbij als er ruimte over is.

## Chat Christian 8 dec 22:25 (verwerkt in BACKLOG/LOG)
- **#106 bug, eerstvolgende sessie:** bomen door het landingskruis van Malden; ook Terlet en alle velden in REGION (oorzaak in BACKLOG, fix ±1 regel + vangnet).
- **#107 nieuwe epic 'Nederland moet op Nederland lijken'** (huizen, bruggen; MSFS 2004-stijl): stijgende lijn, steeds getoetst aan de A55-fps. Na #101. Erbij (22:30): #108 zweefvelden één look, #109 taxibanen/platformen, #110 heide. NL2000 overnemen pas na toestemming van het team (geen open-sourcelicentie gevonden).

## Half af
- Landschap: open in BACKLOG #19/#20 (luchtruim-GND bij hoge terreinen), #100 OSM-percelen (P3). SwiftShader in CI is met het landschap ±25% trager: klokgevoelige tests zijn omgezet naar sim-tijd; motor-uitvliegen en motor-tempo in 2 delen.
- #99 knoppen-inventaris: `docs/KNOPPEN-99.md` (komt mee met PR 74).
- `wip/relief` (oude proef, vervangen; mag weg bij opruimronde #2), `wip/test-split`, `wip/vindbaar-28nov`, `wip/nop-spike`.

## Eerstvolgende stappen
1. Sessiestart: open PR's mergen als ze groen zijn (74, 72; WERKAFSPRAKEN 13).
2. Top 5 uit BACKLOG: **#106 (bug)** · #101 fps · #99 ⚙-menu · #102 duinen · #15 missies heel NL · #103.
3. Live-gang (volledige suite groen): Token Monster + les-link + #93; daarna #99 pas na Christians ja op screenshots.
4. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40 min; alleen docs = overgeslagen, #92) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Lokaal één e2e-run tegelijk; **e2e gebruikt poort 8766** (eigen screenshot-server op een andere poort, bv. 8767). 1 SP ≈ 10 M tokens (ccusage).
