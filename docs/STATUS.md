# Status — lees dit eerst

*Bijgewerkt: 24 dec 2026 (nacht). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main a569d68 (24 dec)** = PR 198: RMZ-tijden (ENR 2.2) en R-tijden (ENR 5.1), CTR-oproep (#161), NOTAM-schema (#162, #46), oproepmissies (#42), smalle gangen (#41), hoogte boven de grond (#19). Terug: `release/2026-12-23c`.
- EAUP/EUUP staat vanzelf aan; tot het plan van de dag binnen is 'ga uit van actief' (#12).

## Onderweg
- **PR van `claude/nifty-hopper-4ei8ht`** → develop: AIRAC 13-2026 (geen grenzen gewijzigd) en vroegere EAUP-rondes (#12). Daarna develop → main.
- **PR 197 (Boyd, #40)**: groen, AIP-toets akkoord; auto-modus liet een sessie hem niet mergen.
- **PR 199 (Boyd, #117 Efteling)**: draait of klaar; geen AIP-inhoud. Botst op één regel met PR 186.
- **PR 186 (Boyd, #24)**: kan nu. Nachtregel Lelystad toevoegen, dan `tools/airac_diff.py --datum 2026-12-24`.

## ❗ Wacht op Christian
- PR 197 van Boyd mergen.
- **Op de A55 bekijken (live):** bomen bij ×30 (#158) en de doelcirkel bij Reusel (#159).
- #88b: twee vragen in `docs/ONTWERP-88b.md` · antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. **#2 opruimronde.** 2. PR 186 en 199. 3. #163 testpoort bijna aan de tijdslimiet. 4. #156. 5. #88b.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147).
- Bundel pushes. 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
