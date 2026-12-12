# Status — lees dit eerst

*Bijgewerkt: 12 dec 2026 ±03:40 (sessie vr 11 dec). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`.*

## Live
- `main` **1c5a24e (12 dec ±03:30, PR 136)**: bugs issues 129–131 (nachtmodus, FL045, RMZ-les, routelijn, spatie), #122 Esc, #125 missie op eigen tijd, #127 oplichten, #129 verticale hint, #132 draaipunt, #15 Twente + Zuid-Limburg, data-aup (EAUP/EUUP ophalen, niet getoond). Terugdraaien: `release/2026-12-12`.

## Open PR's / branches
- **PR 135** (claude/ci-116-11dec): testpoort 4 shards + lege diff + CLAUDE.md-regel. **Wacht op akkoord Boyd** (§7b); desk 2/3 zit op de rand van 60 min.
- `claude/nifty-hopper-ko7dts` = develop + #131 variant `?route=kleur` (nog geen PR; samen met #121 standaard maken na Christians ja). `wip/aup-probe` kan weg (proxy mag niet verwijderen).

## ❗ Wacht op Christian (gebundeld in OVERZICHT)
1. #121 sonde kort (`?sonde=kort`) en #131 routekleur (`?route=kleur`): ja/nee. 2. Issue 130: 'één klik sluit de planner' wanneer? 3. Labels vliegend: 40 km of horizon? 4. NOP-mail · Aviosim · BrowserStack feb 2027.

## Eerstvolgende stappen (sessie di 16 dec)
1. GitHub-ronde (PR 135, issues) → 2. bij ja: #121/#131 standaard → 3. #124 terrein (meeschuivend raster + bodemmasker, A55) → 4. #130 routeplanner UX-ronde → 5. #101/#5 fps · #13 tonen vanaf 23 dec (data/aup loopt) · AIRAC 24 dec (#1).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Bundel pushes (elke push herstart de testpoort); nieuwe tests vóór de push lokaal op p7l en se (Chromium). 1 SP ≈ 10 M tokens (ccusage).
