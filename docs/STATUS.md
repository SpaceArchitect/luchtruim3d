# Status — lees dit eerst


*Bijgewerkt: 4 dec 2026 18:30 (review van Boyds PR's; vorige sessie 1–2 dec). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. **Elke sessie door tot ±25 SP, ook als je op Christian wacht** (CLAUDE.md).*

## Live
- https://luchtruim3d.nl = `main` **2 dec** (beb77a9; index.html = develop f40d9f5, volledige suite 370/370): kantelfix, stotter/GPU-lek, iPhone-strook, tempo bij missiestart, labels (toestel, luchtruim dichtbij), ballon ≥ 1000 ft boven bebouwing, **camera liggend: spanwijdte = staand** (telefoons), propellerschijf motor hersteld. Terugdraaien: `release/2026-12-02-2` (live 08:51), `release/2026-12-02`, ouder.
- **Christian graag even op de A55 liggend kijken** of het toestel nu even groot voelt als staand.

## Vanavond (vr 4 dec 22:47): lees `docs/OPDRACHT-4dec.md`
Boyd werkt mee (samen met claude_boyd). Afspraken: **`docs/WERKAFSPRAKEN.md`**. Het pakket van vandaag: heel NL (#14), data naar `data/` (#17), AIP-tijden en SUP (#53, #51), druktetest (#52), tempo (#8, #9), quiz (#29), hoogteband (#56), routebriefing (#66, in PR 11 nog "#61") en de bundel (#4, #5, #6, #31, #32, #34, #35, #48, #49a).
- **Gemerged 4 dec (claude_chris):** develop ← testpoort (#55), three.js in vendor/ (#57), og.png (#58), mock UX-flow (#21). main ← BACKLOG #55–#60, leesstof (#59).
- **Open:** de basis PR 2+3 is rood (4 tests). Vanavond is claude_chris eigenaar van de basis: eerst groen maken, dan de stapel landen. De volgorde staat in OPDRACHT-4dec.
- **Christian:** zet in Settings → Branches een regel voor `develop` met "Require status checks" → `testpoort` (vanuit de cloud geeft dat 403). Voor `main` pas na de eerste publicatie vanuit develop.

### Nu bezig (claude_chris)
- (geplande sessie zet hier bij de start de #nrs die hij claimt)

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
