# Status — lees dit eerst

> ⛽ **Budget vanavond (sessie di 1 dec 2026, 22:47): max ±10 SP (10% van de weeklimiet).** Christian 1 dec: dit **vervangt voor deze sessie** de normale ±25 SP-eis uit CLAUDE.md en de geplande taak ('niet stoppen onder het doel' geldt vanavond dus bij 10). Stop ruim op tijd, werk STATUS/LOG bij. Vanaf de volgende sessie weer ±25 SP, tenzij Christian anders zegt. Haal deze regel aan het eind van de sessie weg.

*Bijgewerkt: 28 nov 2026 21u (sessie 27–28 nov). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. **Elke sessie door tot ±25 SP, ook als je op Christian wacht** (CLAUDE.md).*

## Live
- https://luchtruim3d.nl = `main` **28 nov 09:58 UTC** (5bf56cf): laadscherm, RT per blok, TRA/TSA-uitleg, dagelijkse uitdaging, AIRAC-vangnet. Terugdraaien: `release/2026-11-28-2`, `release/2026-11-28`, ouder.

## Klaar op `develop` (nog niet live)
- Stotterfix (één laadscherm per missie, geen generator tijdens vliegen; meting Christian: desktop 23 ms, A55 staand 32 ms), infovak na kaart → vliegen, waarschuwing vóór CTR op tijd (draaicirkel), knop zonder code, ballon W/↑ = branden, TRA/TSA: hoe weet je of het actief is (Dutch MIL Info 132.350).
- Volledige suite 28 nov 20u: 336/338; rood = 2 kanteltests p7l → **echte bug** (zie hieronder). Niet live tot groen + telefoontest.

## Half af (werkbranches)
- **`wip/kantel-laad`**: kantelen ging uit na het laadscherm op een trage telefoon (terugval-wekker 2,5 s liep door tijdens zwaar werk). Fix: alleen 'stille' tijd telt. Test d_tilt_long_task (faalde eerst). **Raakt kantelen → Christian test op de A55 vóór live.** Daarna: merge in develop → volledige suite (`tools/suite.py` of twee helften) → live.
- **`wip/ios-strook`**: grijze strook rechts op iPhone (Raquel); canvas herstelt zichzelf. Test d_view_fills; nog niet gedraaid.
- **`wip/test-split`**: `tools/suite.py` = 64 tests parallel op 4 cores, 14 tijdgevoelige los (idee Christian). Eén keer naast de oude manier draaien, dan standaard.
- `wip/tiles` (heel NL), `wip/vindbaar-28nov` (Christian: privacytekst over.html), `wip/nop-spike` (1a deel 1 klaar, wacht op NOP Office).

## Eerstvolgende stappen
1. A55-test kantelen (wip/kantel-laad) → develop → suite → **live** (met release/<datum>).
2. Bugs: **0h stotter mobiel (meten → vangnet → opwarmen; dinsdag eerst)**, 0e (iPhone-strook), 0f (Vught ×60: **hele klasse**: elk gevaar, elk tempo, elke start), 0g (vorm se → WebKit), 0d (liggend: camera + UI ≤ ⅓, varianten als screenshot), 0c (ballon laag boven bebouwing).
3. Heel NL: rode tests wip/tiles → preview + A55-meting (Christian test 11–14 dec); 'Heel NL missies' (De Kooy, Teuge; velden met PJA vallen af als landdoel).
4. NOTAM: route "Inloggen met EasyVFR" gekozen (BACKLOG P3, N1–N4). Wacht op EasyVFR (call 1–4 dec) en LVNL GIS; AUP wacht op NOP Office.
5. Dan BACKLOG-volgorde (U5 tempo per toestel bij de UX-story).

## Reset-push (Christian 25 nov)
- Reset geldig t/m 10 dec. 27 nov–4 dec heel NL voorbereiden; 7–10 dec bouwen; Christian test 11–14 dec, vóór Mexico (15 dec).

## Werkwijze
- Suite **nooit 4 processen tegelijk** (kantelen/fps worden rood); twee helften (`--forms desk,p7` / `--forms p7l,se`, eigen `E2E_PORT`, `python3 -u`, time-out 7000 s) of `tools/suite.py`; géén andere browsertests tegelijk. Worktrees: `THREE_DIR=<repo>/.devenv/node_modules/three`. Merge-conflicten: `python tools/merge_resolve.py <label> index.html tools/e2e.py` (det-lijst nakijken).
- Docs via de claude/…-branch, mee bij publicatie. **Eerst de nieuwste BACKLOG/docs van main ophalen vóór je commit** (Christian).
- 1 SP ≈ 11 M tokens (Christian: 21% bij 240 M).
- OSM heel NL verversen: Action **data-osm-pbf** (workflow_dispatch op main, 23 min). Een push die `tools/fetch_osm.py` wijzigt op een wip-branch start óók `data-osm` (wist data/osm): annuleren als dat niet de bedoeling is.
- NOTAM: nog geen NOTAMs in de app; eerst N1 (CORS/app). Homebriefing-data nooit gebruiken (voorwaarden).
