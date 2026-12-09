# Status — lees dit eerst

*Bijgewerkt: 9 dec 2026 ±21:35 (chat: alleen afspraken/backlog, code MIT). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`.*

## Live
- `main` **9880a92 (9 dec ±16:30, PR 94 = develop)**: #99 ⚙-menu (Lezen + Nacht, Luchtruim Alles/CTR-TMA/Uit, Rustig/Rijk, sombrero) bovenop PR 88 (#106 #111 #93 #15 #115 #114 #113 #112, Token Monster, les-link, #101-meetstand, #105 data-nms). Terugdraaien: `release/2026-12-09b` (= PR 88, 3c5191d).

## Open PR's
- Geen. `develop` = `main` (ook de docs). Branch `easyvfr-check` + `data/easyvfr` = #105 (laten staan tot 16 dec).

## ❗ Wacht op Christian
1. Correctiemail NOP Office (concept in Gmail) nakijken/versturen. 2. Antwoord Aviosim (NL2000). 3. BrowserStack-secrets zodra het open-source plan rond is.

## Eerstvolgende stappen (sessie vr 22:47)
1. #123 nachtmodus startscherm (bug) → 2. #124 terrein laag + horizon-zicht + LOD → 3. #121 sonde-lade, #122 Esc → 4. #101/#5 fps (melding-piek, calls ≤ 300, stand-in-tests) → 5. #118 schijven weg, #103 bouwen.
- #105 loopt automatisch 10–16 dec; #11/#12 EAUP vanaf 23 dec; AIRAC-wissel 24 dec (#1).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40–60 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Docs (STATUS, OVERZICHT, LOG, BACKLOG) bijwerken aan het eind van élke sessie, ook een korte klus (Christian 9 dec).
- Lokaal één e2e-run per poort (`E2E_PORT`). 1 SP ≈ 10 M tokens (ccusage).
