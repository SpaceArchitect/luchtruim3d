# Status — lees dit eerst

*Bijgewerkt: 22 dec 2026 (nachtsessie). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## ▶ EERST DIT (Christian 22 dec)
**#157**: Dutch MIL Info geeft in de app een klaring; het is een informatiedienst. RT-syllabus doornemen, alles nalopen. Zie BACKLOG #157 en `docs/RT-157.md`.

## Live
- **main 9852669 (22 dec)** = PR 179. Vorige versie: `release/2026-12-22`.

## Onderweg (Christian zei ja: live zodra de testpoort groen is)
- **PR 180 `claude/ochtend`**: landschap, missies, EasyVFR. Groen → mergen, `release/<datum>` van main bewaren, PR develop → main. Daarna in LOG de twee regels "bugregel volgt" (d_mission_kinds, d_view_yields) afmaken.
- **`claude/22dec-feedback`** (bouwt op PR 180): NOTAM's aantikbaar, rondere bomen, horizon standaard aan. Raakt tikken: eerst zijn blik op de [preview](https://raw.githack.com/SpaceArchitect/luchtruim3d/claude/22dec-feedback/index.html?fps=1). Daarna PR naar develop.
- Tijdelijke branch `claude/relax-proef` mag weg (verwijderen lukte niet vanuit de cloud).

## ❗ Wacht op Christian
- Preview hierboven: tikken op een NOTAM, bomen, fps.
- #88b: twee vragen in `docs/ONTWERP-88b.md`.
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. **#157**, GitHub-ronde, akkoorden verwerken. 2. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check (nu 5 verwachte afwijkingen Lelystad tegen AMDT 12), build_aiptxt, footer + README, daarna LE_OLD weg; dan opruimronde #2. 3. #13 na 23 dec live bekijken. 4. #88b.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Testpoort actief afwachten in dezelfde beurt.
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
