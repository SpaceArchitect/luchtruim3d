# Status — lees dit eerst

*Bijgewerkt: 29 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (29 dec, 03:16 UTC, PR 247)**: waarschuwingen korter, gebied licht op, boekje met AIP-vindplaats, NOTAM-terugvaltekst na 6 uur (PR 245); dag en nacht (244, Boyd); modules #54 (227, 234, 237–239, 241, Boyd). Terug: `release/2026-12-28` (47e8a81).

## Onderweg
- develop en main hebben dezelfde code. #54: rest van de ui bij claude_boyd.

## ❗ Wacht op Christian
- Terlet nog schokkerig (`?fps=1&missie=terlet`)? Op de A55: bomen bij ×30 (#158), doelcirkel bij Reusel (#159).
- **Keuze**: labels en looping tijdens een missie (#171)?
- Test met leerlingen (#64): bij de workshop tijdens het winteronderhoud.
- Antwoord van Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
**Eerst #189 (P0, Christian): NOTAM's worden niet betrouwbaar opgehaald.** Dan #188 vóór 4 jan (NOTAM's, issue 242/243). Elke sessie ook #186 (schone UI) en #187 (schone code). Issue 240 nog verwerken.
Eerst de bugs #181 (bruine strepen), #182 (te hoge torens), #183 (missiedoel vóór de propeller), #184 (sombrero), #185 (zoom veert niet terug; opnieuw gemeld, nooit gefixt) en #190 (relaxmodus stopt zonder melding), daarna #193 (RT-toets, af vóór 1 feb) en stories uit de top 5 in BACKLOG tot de sessie op 25 SP zit (Christian 28 dec).

**Daarna, als NL af is: delen van België en Duitsland (#191, #192), te beginnen met Niederrhein (Christian 29 dec).** Nu nog niet; meld het moment.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
