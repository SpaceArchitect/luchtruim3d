# Status — lees dit eerst

*Bijgewerkt: 22 dec 2026 (nachtsessie). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (21 dec ±22:15, app-code 7c93eca)**, ongewijzigd. `release/2026-12-22` = deze live-versie, al bewaard.

## Klaar, wacht op één telefoontest
- **PR 179 develop → main, testpoort groen**: #46 NOTAMs standaard aan (productie-API), #148, #140, #130 PDF, #150, #152, #128, #81-chip, #147, #155. Niet zelf live gezet: #140 (tikken) en #150 (camerahoek) raken touch. Na zijn ja: mergen, klaar (#147: geen tweede testronde).

## Half af (wacht op Christians blik)
- **PR 180 `claude/ochtend`** = develop + PR 175 landschap (`?bol=1` horizon, `?heide=a|b|c`) + PR 176 missies + PR 178 EasyVFR. Testpoort: @@180@@. Na akkoord op alles: PR 180 mergen, dan PR 179. Akkoord op een deel: alleen die losse PR op 'ready'.

## ❗ Wacht op Christian
- [Eén preview met alles](https://raw.githack.com/SpaceArchitect/luchtruim3d/claude/ochtend/index.html?fps=1): tikken op volumes tijdens het vliegen, kaart laag kantelen → "ja" = PR 179 live.
- Zelfde link op de A55: landschap mooi én soepel? Heide a, b of c? Horizon standaard aan? Missies en EasyVFR akkoord?
- #88b: twee vragen in `docs/ONTWERP-88b.md`.
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. GitHub-ronde + akkoorden verwerken. 2. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check (nu 5 verwachte afwijkingen Lelystad tegen AMDT 12), build_aiptxt, footer + README, daarna LE_OLD weg; dan opruimronde #2. 3. #13 na 23 dec live bekijken. 4. #88b.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Testpoort actief afwachten in dezelfde beurt.
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
