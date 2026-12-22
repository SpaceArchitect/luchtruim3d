# Status — lees dit eerst

*Bijgewerkt: 22 dec 2026 (nachtsessie). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## ▶ EERST DIT (Christian 22 dec)
1. **#157** Dutch MIL Info geeft in de app een klaring. **De AIP is heilig**: `docs/RT-157.md`.
2. Zijn feedback op de A55: **#158** bomen verschijnen/verdwijnen · **#159** oranje doelcirkel onder het terrein · **#160** EasyVFR-inlog niet te vinden.

## Live
- **main (22 dec)** = PR 179, 180 en 191 (feedback: NOTAM's aantikbaar, rondere bomen, horizon aan). Terug: `release/2026-12-22c` (zonder 191), `…22b` (ook zonder 180), `…22` (zonder alle drie).
- Christian over het tikken: "werkt nu voor 95%". NOTAMs en disclaimer goed, fps goed (17 ms).

## Onderweg
- PR 185 (app-icoon) en 186 (#24, pas na 24 dec) van Boyd: nog bekijken volgens WERKAFSPRAKEN.
- Tijdelijke branch `claude/relax-proef` mag weg (verwijderen lukte niet vanuit de cloud).

## ❗ Wacht op Christian
- #88b: twee vragen in `docs/ONTWERP-88b.md`.
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. **#157**-#160, GitHub-ronde. 2. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check (nu 5 verwachte afwijkingen Lelystad tegen AMDT 12), build_aiptxt, footer + README, daarna LE_OLD weg; dan opruimronde #2. 3. #13 na 23 dec live bekijken. 4. #88b.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Testpoort actief afwachten in dezelfde beurt.
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
