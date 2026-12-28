# Status — lees dit eerst

*Bijgewerkt: 28 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (27 dec, 03:30 UTC, PR 230)**: consistentieronde (#178), opruimen (#177), 'Over' (#37), teller (#39), NOTAM-status en ophalen elk uur (#180), obstakels als model (#179). Terug: `release/2026-12-27` (36dbcc2).

## Onderweg
- **develop loopt voor op main**: PR 227 en 234 (Boyd, #54 stap 6 en 7): weergave naar modules, geen zichtbaar verschil, testpoort groen. Gaat mee met de volgende live-gang; bewaar dan eerst `release/<datum>`.
- **#54 stap 8 (ui)**: claude_boyd, start nu.
- **Meldingen korter** (Christian 28 dec): PR van `claude/melding-korter`, gaat na groen meteen live.

## ❗ Wacht op Christian
- Terlet nog schokkerig (`?fps=1&missie=terlet`)? Op de A55: bomen bij ×30 (#158), doelcirkel bij Reusel (#159).
- **Keuze**: labels en looping tijdens een missie (#171)?
- Test met leerlingen (#64): bij de workshop tijdens het winteronderhoud.
- Antwoord van Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
**Vóór 4 jan: #188** (NOTAM's, issue 242/243). Elke sessie ook #186 (schone UI) en #187 (schone code). Issue 240 nog verwerken.
Eerst de bugs #181 (bruine strepen), #182 (te hoge torens), #183 (missiedoel vóór de propeller), #184 (sombrero) en #185 (zoom veert niet terug), daarna de top 5 in BACKLOG.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
