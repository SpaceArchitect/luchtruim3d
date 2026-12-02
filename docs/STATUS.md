# Status — lees dit eerst


*Bijgewerkt: 2 dec 2026 ochtend (sessie 1–2 dec, budget 10 SP, gebruikt ±4,5). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. **Elke sessie door tot ±25 SP, ook als je op Christian wacht** (CLAUDE.md).*

## Live
- https://luchtruim3d.nl = `main` **2 dec 08:51 UTC** (e03a19d; index.html = develop d0faf0d, volledige suite 372/372): kantelfix (Christian A55: 'voelt een stuk natuurlijker'), stotter/GPU-lek, iPhone-strook, tempo bij missiestart, labels (toestel, luchtruim dichtbij), ballon ≥ 1000 ft boven bebouwing. Camera liggend = A (ongewijzigd). Terugdraaien: `release/2026-12-02`, `release/2026-11-28-2`, ouder.

## Half af (werkbranches)
- `wip/opwarmen`, `wip/ballon-laag`, `wip/kantel-laad`, `wip/ios-strook` zijn live (mogen weg).
- `wip/liggend`: varianten B–D afgewezen (Christian 2 dec: 'te ver uitgezoomd'; voorkeur A). Volgende: A bijstellen zodat liggend zo veel mogelijk als staand voelt (zelfde toestelgrootte/blik, niet verder uitzoomen) → screenshot staand vs liggend, dan Christian.
- `wip/relief`: **niet live** (Christian 2 dec: weinig effect, fps merkbaar lager op de A55). Vermoeden: doorzichtige laag over de hele grond zonder dieptetest = extra vulpass per pixel (fill-rate). Volgende: schaduw inbakken in de grondkleur (vertexkleur/texture van de grond zelf, geen extra laag) en fps meten vóór Christian; of direct stap 2 (echte hoogte).
- **`wip/test-split`**: `tools/suite.py` = 64 tests parallel op 4 cores, 14 tijdgevoelige los (idee Christian). Eén keer naast de oude manier draaien, dan standaard.
- `wip/tiles` (heel NL), `wip/vindbaar-28nov` (Christian: privacytekst over.html), `wip/nop-spike` (1a deel 1 klaar, wacht op NOP Office).

## Eerstvolgende stappen
1. Liggend: camera A laten voelen als staand (0d); reliëf zonder fps-verlies (zie boven).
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
