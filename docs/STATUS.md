# Status — lees dit eerst

*Bijgewerkt: 22 dec 2026 (nachtsessie). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (21 dec ±22:15, app-code 7c93eca)**, ongewijzigd. `release/2026-12-22` = deze live-versie, al bewaard.

## Klaar, wacht op één telefoontest
- **PR develop → main staat open, testpoort groen**: #46 NOTAMs standaard aan (productie-API), #148, #140, #130 PDF, #150, #152, #128, #81-chip, #147. Niet zelf live gezet: #140 (tikken) en #150 (camerahoek) raken touch. Na zijn ja: PR mergen, klaar (geen tweede testronde).

## Open / half af (concept-PR's, wachten op Christians blik; previews via raw.githack)
- **PR 175 `claude/landschap`**: bomen, huizen, masten, taxibanen, herkenningspunten, heide, vervaging, horizon (`?bol=1`). Na akkoord: PR op 'ready', testpoort, merge, live.
- **PR 176 `claude/103-missies`** · **PR 178 `claude/139-easyvfr`**. Alle drie zijn op de nachtbundel gezet.

## ❗ Wacht op Christian
- **Nachtbundel** op de telefoon: tikken op volumes tijdens het vliegen, kaart laag kantelen, NOTAMs → "ja" = live.
- PR 175 op de A55 met `?fps=1` (en `&bol=1`): mooi én soepel? Heide a, b of c? Horizon standaard aan?
- PR 176 (missies) en PR 178 (EasyVFR in ⚙): akkoord?
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. GitHub-ronde + akkoorden verwerken. 2. **#1 AIRAC 24 dec**: geometrie uit data/lvnl, aip_check (nu 5 verwachte afwijkingen Lelystad tegen AMDT 12), build_aiptxt, footer + README, daarna LE_OLD weg; dan opruimronde #2. 3. #13 na 23 dec live bekijken. 4. #88b.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Testpoort actief afwachten in dezelfde beurt.
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
