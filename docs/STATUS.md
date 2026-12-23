# Status — lees dit eerst

*Bijgewerkt: 23 dec 2026 (avondsessie). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (23 dec)** = PR 196: #157–#160, #13, #43 deel 1, plus PR 182 en 185 van Boyd. Terug: `release/2026-12-23b` (zonder #160).
- EAUP/EUUP staat vanzelf aan; het eerste plan van de dag komt vaak pas rond 13:00 UTC, tot dan 'ga uit van actief' (#12).

## Nu bezig (claude_chris)
- **PR 198** → develop: RMZ-tijden volgens ENR 2.2, tijden van R-gebieden (ENR 5.1), CTR-oproep (#161), NOTAM-schema (#162, #46), oproepmissies (#42), smalle gangen (#41), hoogte boven de grond (#19).

## Onderweg
- **PR 197 (Boyd, #40)**: testpoort groen, AIP-toets gedaan en akkoord. Een sessie mocht hem niet zelf mergen (auto-modus); wacht op Christian. Voegt zonder conflict samen met PR 198.
- **PR 186 (Boyd, #24)**: pas na de AIRAC-wissel. Nachtregel Lelystad toevoegen, dan `tools/airac_diff.py --datum 2026-12-24`.

## ❗ Wacht op Christian
- PR 197 en 198 mergen als de testpoort groen is.
- **Op de A55 bekijken (live):** bomen bij ×30 (#158) en de doelcirkel bij Reusel (#159).
- #88b: twee vragen in `docs/ONTWERP-88b.md` · antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check, build_aiptxt, footer + README, LE_OLD weg; dan #2. 2. PR 186. 3. #163 testpoort bijna aan de tijdslimiet. 4. #156. 5. #88b.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147).
- Bundel pushes. 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
