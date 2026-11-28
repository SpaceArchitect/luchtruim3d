# Status — lees dit eerst

*Bijgewerkt: 28 nov 2026 21u (sessie 27–28 nov). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. **Elke sessie door tot ±25 SP, ook als je op Christian wacht** (CLAUDE.md).*

## Live
- https://luchtruim3d.nl = `main` **28 nov 21:18 UTC** (550a587, suite 350/350 groen, Christian akkoord kantelen): stotterfix (één laadscherm per missie), infovak na kaart → vliegen, waarschuwing vóór CTR op tijd, knop zonder code, ballon W/↑ = branden, TRA/TSA-status (Dutch MIL Info 132.350), kantelen blijft aan na laadscherm.
- Terugdraaien: **`release/2026-11-28-3`** (= live 09:58), `release/2026-11-28-2`, `release/2026-11-28`, ouder.
- Bekend: stotter ±2 s na ▶ op de A55 (140/62 ms) → 0h.

## Half af (werkbranches)
- **`wip/ios-strook`**: grijze strook rechts op iPhone (Raquel); canvas herstelt zichzelf. Test d_view_fills; nog niet gedraaid.
- **`wip/test-split`**: `tools/suite.py` = 64 tests parallel op 4 cores, 14 tijdgevoelige los (idee Christian). Eén keer naast de oude manier draaien, dan standaard.
- `wip/tiles` (heel NL), `wip/vindbaar-28nov` (Christian: privacytekst over.html), `wip/nop-spike` (1a deel 1 klaar, wacht op NOP Office).

## Eerstvolgende stappen
1. Bugs: **0h stotter mobiel (meten → vangnet → opwarmen; dinsdag eerst)**, 0e (iPhone-strook), 0f (Vught ×60: **hele klasse**: elk gevaar, elk tempo, elke start), 0g (vorm se → WebKit), 0d (liggend: camera + UI ≤ ⅓, varianten als screenshot), 0c (ballon laag boven bebouwing).
2. Heel NL: rode tests wip/tiles → preview + A55-meting (Christian test 11–14 dec); 'Heel NL missies' (De Kooy, Teuge; velden met PJA vallen af als landdoel).
3. NOTAM: route "Inloggen met EasyVFR" gekozen (BACKLOG P3, N1–N4). Wacht op EasyVFR (call 1–4 dec) en LVNL GIS; AUP wacht op NOP Office.
4. Dan BACKLOG-volgorde (U5 tempo per toestel bij de UX-story).

## Reset-push (Christian 25 nov)
- Reset geldig t/m 10 dec. 27 nov–4 dec heel NL voorbereiden; 7–10 dec bouwen; Christian test 11–14 dec, vóór Mexico (15 dec).

## Werkwijze
- Suite **nooit 4 processen tegelijk** (kantelen/fps worden rood); twee helften (`--forms desk,p7` / `--forms p7l,se`, eigen `E2E_PORT`, `python3 -u`, time-out 7000 s) of `tools/suite.py`; géén andere browsertests tegelijk. Worktrees: `THREE_DIR=<repo>/.devenv/node_modules/three`. Merge-conflicten: `python tools/merge_resolve.py <label> index.html tools/e2e.py` (det-lijst nakijken).
- Docs via de claude/…-branch, mee bij publicatie. **Eerst de nieuwste BACKLOG/docs van main ophalen vóór je commit** (Christian).
- 1 SP ≈ 11 M tokens (Christian: 21% bij 240 M).
- OSM heel NL verversen: Action **data-osm-pbf** (workflow_dispatch op main, 23 min). Een push die `tools/fetch_osm.py` wijzigt op een wip-branch start óók `data-osm` (wist data/osm): annuleren als dat niet de bedoeling is.
- NOTAM: nog geen NOTAMs in de app; eerst N1 (CORS/app). Homebriefing-data nooit gebruiken (voorwaarden).
