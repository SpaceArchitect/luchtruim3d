# Status — lees dit eerst

*Bijgewerkt: 23 dec 2026 (nachtsessie). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (23 dec)** = PR 193: radioteksten volgens de AIP (#157), rustige bomen (#158), doelcirkel op het reliëf (#159), verlopen EAUP = 'ga uit van actief' (#13), missie 'Harlingen op zaterdag' (#43). Plus van Boyd: PR 182 (eigen lessen, #104) en PR 185 (app-icoon A, smalle balk, #37). En #160: inlogknop EasyVFR bij een NOTAM in de sonde. Terug: `release/2026-12-23b` (zonder #160), `release/2026-12-23` (ook zonder PR 193).
- EAUP/EUUP staat sinds 23 dec 00:00 vanzelf aan. Het eerste plan van de dag komt vaak pas rond 13:00 UTC; tot dan 'ga uit van actief' (#12).

## Onderweg
- Van Boyd: PR 186 (#24) pas na 24 dec. AIP-toets gedaan (nachtregel Lelystad toevoegen), dan `tools/airac_diff.py --datum 2026-12-24`.
- Tijdelijke branch `claude/relax-proef` mag weg (verwijderen lukte niet vanuit de cloud).

## ❗ Wacht op Christian
- **Op de A55 bekijken (live):** bomen bij ×30 (#158) en de doelcirkel bij Reusel (#159).
- #88b: twee vragen in `docs/ONTWERP-88b.md` · antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check (nu 5 verwachte afwijkingen Lelystad tegen AMDT 12), build_aiptxt, footer + README, daarna LE_OLD weg; dan opruimronde #2. 2. PR 186. 3. #13 overdag live bekijken. 4. #161, #156, #43 rest. 5. #88b.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Testpoort actief afwachten in dezelfde beurt.
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
