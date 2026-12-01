# Status — lees dit eerst


*Bijgewerkt: 1 dec 2026 (sessie 1 dec, budget 10 SP). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. **Elke sessie door tot ±25 SP, ook als je op Christian wacht** (CLAUDE.md).*

## Live
- https://luchtruim3d.nl = `main` **28 nov 09:58 UTC** (5bf56cf): laadscherm, RT per blok, TRA/TSA-uitleg, dagelijkse uitdaging, AIRAC-vangnet. Terugdraaien: `release/2026-11-28-2`, `release/2026-11-28`, ouder.

## Klaar op `develop` (nog niet live)
- Stotterfix (één laadscherm per missie, geen generator tijdens vliegen; meting Christian: desktop 23 ms, A55 staand 32 ms), infovak na kaart → vliegen, waarschuwing vóór CTR op tijd (draaicirkel), knop zonder code, ballon W/↑ = branden, TRA/TSA: hoe weet je of het actief is (Dutch MIL Info 132.350).
- Volledige suite 28 nov 20u: 336/338; rood = 2 kanteltests p7l → **echte bug** (zie hieronder). Niet live tot groen + telefoontest.

## Half af (werkbranches)
- **`wip/opwarmen`** (1 dec, op develop): GPU-lek ballon dicht + meetlat ?fps=1 met WebGL-tellers + opwarmen na 'Missie klaarzetten' (0h, d_no_new_gpu); iPhone-strook (0e, d_view_fills); tempo bij missiestart (0f, d_tempo_start); label over toestel in de kaart (0i); luchtruimlabels dichtbij (0j, d_label_near_air). Alle nieuwe tests faalden eerst. **Christian (bundelen met de kanteltest):** A55 staand, motor, `https://raw.githack.com/SpaceArchitect/luchtruim3d/wip/opwarmen/index.html?fps=1` → ▶, 10 s vliegen, screenshot van het groene vak (traagste frames + 'gl …'-regel wijst de oorzaak aan).
- **`wip/kantel-laad`**: kantelen ging uit na het laadscherm op een trage telefoon (terugval-wekker 2,5 s liep door tijdens zwaar werk). Fix: alleen 'stille' tijd telt. Test d_tilt_long_task (faalde eerst). **Raakt kantelen → Christian test op de A55 vóór live.** Daarna: merge in develop → volledige suite (`tools/suite.py` of twee helften) → live.
- **`wip/ios-strook`**: grijze strook rechts op iPhone (Raquel); canvas herstelt zichzelf. Test d_view_fills; nog niet gedraaid.
- **`wip/test-split`**: `tools/suite.py` = 64 tests parallel op 4 cores, 14 tijdgevoelige los (idee Christian). Eén keer naast de oude manier draaien, dan standaard.
- `wip/tiles` (heel NL), `wip/vindbaar-28nov` (Christian: privacytekst over.html), `wip/nop-spike` (1a deel 1 klaar, wacht op NOP Office).

## Eerstvolgende stappen
1. A55-test kantelen (wip/kantel-laad) → develop → suite → **live** (met release/<datum>).
2. Bugs: 0h wacht op A55-meting met gl-tellers (Christian 1 dec: 'redelijk stabiel 30 fps, één uitschieter ±100 ms'); 0e/0f/0i/0j gebouwd → mee in de volgende suite; dan 0g (WebKit), 0d (liggend), 0c (ballon laag), 0e (iPhone-strook), 0f (Vught ×60: **hele klasse**: elk gevaar, elk tempo, elke start), 0g (vorm se → WebKit), 0d (liggend: camera + UI ≤ ⅓, varianten als screenshot), 0c (ballon laag boven bebouwing).
3. Heel NL: rode tests wip/tiles → preview + A55-meting (Christian test 11–14 dec); 'Heel NL missies' (De Kooy, Teuge; velden met PJA vallen af als landdoel).
4. NOTAM: route "Inloggen met EasyVFR" gekozen (BACKLOG P3, N1–N4). Wacht op EasyVFR (call 1–4 dec; 1 dec nog niets gehoord) en LVNL GIS (30 nov doorgezet naar een collega); AUP wacht op NOP Office.
5. Dan BACKLOG-volgorde (U5 tempo per toestel bij de UX-story).

## Reset-push (Christian 25 nov)
- Reset geldig t/m 10 dec. 27 nov–4 dec heel NL voorbereiden; 7–10 dec bouwen; Christian test 11–14 dec, vóór Mexico (15 dec).

## Werkwijze
- Suite **nooit 4 processen tegelijk** (kantelen/fps worden rood); twee helften (`--forms desk,p7` / `--forms p7l,se`, eigen `E2E_PORT`, `python3 -u`, time-out 7000 s) of `tools/suite.py`; géén andere browsertests tegelijk. Worktrees: `THREE_DIR=<repo>/.devenv/node_modules/three`. Merge-conflicten: `python tools/merge_resolve.py <label> index.html tools/e2e.py` (det-lijst nakijken).
- Docs via de claude/…-branch, mee bij publicatie. **Eerst de nieuwste BACKLOG/docs van main ophalen vóór je commit** (Christian).
- 1 SP ≈ 11 M tokens (Christian: 21% bij 240 M).
- OSM heel NL verversen: Action **data-osm-pbf** (workflow_dispatch op main, 23 min). Een push die `tools/fetch_osm.py` wijzigt op een wip-branch start óók `data-osm` (wist data/osm): annuleren als dat niet de bedoeling is.
- NOTAM: nog geen NOTAMs in de app; eerst N1 (CORS/app). Homebriefing-data nooit gebruiken (voorwaarden).
