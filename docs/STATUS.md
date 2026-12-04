# Status — lees dit eerst


*Bijgewerkt: 2 dec 2026 (sessie 1–2 dec, budget 10 SP). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. **Elke sessie door tot ±25 SP, ook als je op Christian wacht** (CLAUDE.md).*

## Live
- https://luchtruim3d.nl = `main` **2 dec** (beb77a9; index.html = develop f40d9f5, volledige suite 370/370): kantelfix, stotter/GPU-lek, iPhone-strook, tempo bij missiestart, labels (toestel, luchtruim dichtbij), ballon ≥ 1000 ft boven bebouwing, **camera liggend: spanwijdte = staand** (telefoons), propellerschijf motor hersteld. Terugdraaien: `release/2026-12-02-2` (live 08:51), `release/2026-12-02`, ouder.
- **Christian graag even op de A55 liggend kijken** of het toestel nu even groot voelt als staand.

## In behandeling door Boyd (4 dec) — geplande sessie: niet aan beginnen
Boyd werkt sinds 4 dec mee (op verzoek van Christian). Vandaag, 4 dec, pakt hij met Claude dit pakket op, elk als eigen PR die Christian reviewt en merget:
- **#14** wip/tiles terug bij main: branch `claude/project-thread-cosbsx` (main 2 dec in wip/tiles gemerged, conflicten opgelost).
- **#17** data uit index.html (refactor stap 1): bovenop #14.
- **#53** steekproef AD 2.17, **#51** AIP SUP 03/2022, **#52** labels en fps bij landelijke dichtheid, **#50** generator landelijk (in die volgorde; #50 valt als eerste af als #14 tegenvalt).
- Daarnaast, in andere threads van Boyd vandaag: **#21, #8, #9, #29** (volgende backlogpunten) en **#55 t/m #60** (testpoort, three.js zelf hosten, og.png, sessie-leesstof, hoogteband; #55–#60 staan in PR 7). Elk als eigen PR.
- Eindpunt vandaag: een preview op een branch, **niet live**. Mergen naar develop/main doet alleen Christian.
- **Stand 4 dec 12:20:** PR's #2 (#14), #3 (#17), #16 (#53+#51), #17 (#52), op elkaar gestapeld; in die volgorde mergen. #50 niet gebouwd: keuze voor Christian (A laten / B thuisregio kiezen / C willekeurig landelijk), zie de overdracht van Boyd.

**Voor de geplande sessie (di/vr 22:47):** begin niet aan #8, #9, #14, #17, #21, #29, #50–#53 en #55–#60 en push niet naar `wip/tiles` of de `claude/project-thread-*`-branches van 4 dec. Kijk eerst naar open PR's (`gh api repos/SpaceArchitect/luchtruim3d/pulls`) voor de stand. Zolang #17 open staat: geen wijzigingen in de ingebakken datablokken van index.html (`<script type="text/plain">`: airspace, enr55, osm, areadata …); die verhuizen naar `data/`. Codewijzigingen in index.html houden we klein, dat scheelt merge-conflicten. Goede kandidaten voor vanavond: #18 reliëf zonder fps-verlies, #7 (0d) UI liggend, #5 (0h) zodra de A55-meting er is, of NOTAM als EasyVFR iets van zich liet horen.

## Half af (werkbranches)
- `wip/opwarmen`, `wip/ballon-laag`, `wip/kantel-laad`, `wip/ios-strook` zijn live (mogen weg).
- `wip/relief`: **niet live** (Christian 2 dec: weinig effect, fps merkbaar lager op de A55). Vermoeden: doorzichtige laag over de hele grond zonder dieptetest = extra vulpass per pixel (fill-rate). Volgende: schaduw inbakken in de grondkleur (vertexkleur/texture van de grond zelf, geen extra laag) en fps meten vóór Christian; of direct stap 2 (echte hoogte).
- **`wip/test-split`**: `tools/suite.py` = 64 tests parallel op 4 cores, 14 tijdgevoelige los (idee Christian). Eén keer naast de oude manier draaien, dan standaard.
- `wip/tiles` (heel NL), `wip/vindbaar-28nov` (Christian: privacytekst over.html), `wip/nop-spike` (1a deel 1 klaar, wacht op NOP Office).

## Eerstvolgende stappen
*BACKLOG hernummerd 2 dec: vaste nummers #1–#49 met SP-schatting; oude namen (0h, 0k, U2 …) staan er tussen haakjes achter.*
1. 0d rest: UI liggend ≤ ⅓ (statusregel 2 regels, tijdknop over frequentiechip); reliëf zonder fps-verlies (zie boven); dan U-story/heel NL.
2. Bugs: 0h wacht op A55-meting met gl-tellers (Christian 1 dec: 'redelijk stabiel 30 fps, één uitschieter ±100 ms'); 0e/0f/0i/0j op develop; 0c op develop; 0d varianten wachten op keuze; 0g (WebKit) kan niet in de cloud zonder 'playwright install' → pc-sessie, 0e (iPhone-strook), 0f (Vught ×60: **hele klasse**: elk gevaar, elk tempo, elke start), 0g (vorm se → WebKit), 0d (liggend: camera + UI ≤ ⅓, varianten als screenshot), 0c (ballon laag boven bebouwing).
3. Landschap (Christian 1 dec: volgende grote stap): stap 1 schaduwreliëf op wip/relief; stap 2 terrein als geometrie (grond + vlakken + wegen op hoogte, luchtruim-GND volgt maaiveld), dan procedurele objecten (bos/heide/zand). Fps-test bij elke stap.
4. Heel NL: rode tests wip/tiles → preview + A55-meting (Christian test 11–14 dec); 'Heel NL missies' (De Kooy, Teuge; velden met PJA vallen af als landdoel).
5. NOTAM: route "Inloggen met EasyVFR" gekozen (BACKLOG P3, N1–N4). Wacht op EasyVFR (call 1–4 dec; 1 dec nog niets gehoord) en LVNL GIS (30 nov doorgezet naar een collega); AUP wacht op NOP Office.
6. Dan BACKLOG-volgorde (U5 tempo per toestel bij de UX-story).

## Reset-push (Christian 25 nov)
- Reset geldig t/m 10 dec. 27 nov–4 dec heel NL voorbereiden; 7–10 dec bouwen; Christian test 11–14 dec, vóór Mexico (15 dec).

## Werkwijze
- Suite **nooit 4 processen tegelijk** (kantelen/fps worden rood); twee helften (`--forms desk,p7` / `--forms p7l,se`, eigen `E2E_PORT`, `python3 -u`, time-out 7000 s) of `tools/suite.py`; géén andere browsertests tegelijk. Worktrees: `THREE_DIR=<repo>/.devenv/node_modules/three`. Merge-conflicten: `python tools/merge_resolve.py <label> index.html tools/e2e.py` (det-lijst nakijken).
- Docs via de claude/…-branch, mee bij publicatie. **Eerst de nieuwste BACKLOG/docs van main ophalen vóór je commit** (Christian).
- 1 SP ≈ 11 M tokens (Christian: 21% bij 240 M).
- OSM heel NL verversen: Action **data-osm-pbf** (workflow_dispatch op main, 23 min). Een push die `tools/fetch_osm.py` wijzigt op een wip-branch start óók `data-osm` (wist data/osm): annuleren als dat niet de bedoeling is.
- NOTAM: nog geen NOTAMs in de app; eerst N1 (CORS/app). Homebriefing-data nooit gebruiken (voorwaarden).
