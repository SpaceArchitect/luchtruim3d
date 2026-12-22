# Status — lees dit eerst

*Bijgewerkt: 21 dec 2026 (extra sessie, 'NoLimit'). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

> **Nacht 21 → 22 dec (Christian: 'je mag de hele nacht doorwerken'): budget 50 SP, alleen voor deze sessie; haal deze regel daarna weg.** Volgorde: PR `claude/testpoort-dubbel` (#147) mergen → #103 → #124 A3 → #109 → #110 → #118/#119. Vraag Christian vannacht niets.

## Live
- **main 7c93eca (21 dec ±22:15)**: #124 terrein + bomen op de grond, #5 draw calls ±230, #144 naast de route, #108 zweefvelden, #146, Lelystad-tijden (schakelen 24 dec 00:00 UTC). Terugdraaien: `release/2026-12-21`.

## Open / half af
- **PR `claude/testpoort-dubbel`** (#147): geen tweede testronde voor dezelfde code + tijdslimiet omkeertest. Groen → mergen.

## ❗ Wacht op Christian
- Antwoord van de FAA op de productietoegang (mail 21 dec) → dan #46 NOTAMs standaard aan. Antwoord van Tim over de kaartlink (#139).
- Telefoon: fps met `?fps=1` (#5/#101, was 37 ms), bomen (#124), tik op een volume naast je (#140), `?easyvfr=1` → sonde → Inloggen (#139).
- Werkblokkade luchtruim3d.nl · issue 130 PDF of deellink · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. GitHub-ronde. 2. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check (nu 5 verwachte afwijkingen Lelystad tegen AMDT 12), footer + README, daarna LE_OLD weg; dan opruimronde #2. 3. #13 na 23 dec live bekijken. 4. #124 A3 · #103/#88b.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main. Testpoort actief afwachten in dezelfde beurt (een achtergrondwacht stopt als de beurt eindigt).
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens.
