# Status — lees dit eerst

*Bijgewerkt: 21 dec 2026 (extra sessie, 'NoLimit'). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main ec7a9fd (19 dec)**: polders, Texel, scherm aan, tik op volume, EAUP/EUUP (vanzelf aan 23 dec 00:00), `?notam=1`, `?easyvfr=1`. Terugdraaien: `release/2026-12-19b`.

## Open / half af
- **PR 21 dec** (`claude/5-draw-calls`, bevat ook PR 165 en 164): #124 terrein + bomen op de grond, #146, #144, #5 draw calls, #108 zweefvelden, #1 Lelystad-tijden. Testpoort → develop → main. **Moet vóór 24 dec live** (Lelystad-tijden schakelen op 24 dec 00:00 UTC).

## ❗ Wacht op Christian
- Drie Gmail-concepten versturen: Tim (EasyVFR), FAA (productietoegang NOTAMs → dan #46 standaard aan), Maxwell (LinkedIn).
- Telefoon, na live: fps met `?fps=1` (#5/#101, was 37 ms), bomen (#124), tik op een volume naast je (#140), `?easyvfr=1` → sonde → Inloggen (#139).
- Werkblokkade luchtruim3d.nl · issue 130 PDF of deellink · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. GitHub-ronde; PR van 21 dec afronden als dat nog niet gebeurd is. 2. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check (nu 5 verwachte afwijkingen Lelystad tegen AMDT 12), footer + README, daarna LE_OLD weg; dan opruimronde #2. 3. #13 na 23 dec live bekijken. 4. #124 A3 · #103/#88b.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main. Testpoort actief afwachten in dezelfde beurt (een achtergrondwacht stopt als de beurt eindigt).
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens.
