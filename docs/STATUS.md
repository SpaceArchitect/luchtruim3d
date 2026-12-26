# Status — lees dit eerst

*Bijgewerkt: 26 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (26 dec, 18:00 UTC, PR 229, 36dbcc2)**: PR 226: zoeken (#81), 48 VFR-routes (#174), omweg met hoogtewissel (#169), één betekenis per kleur, fijne grondlijn, sombrero-bug. Terug: `release/2026-12-26b`.

## Onderweg
- **PR 230 (claude_chris)**: consistentieronde (#178), opruimen (#177), pagina 'Over' (#37), teller (#39), NOTAM-status (#180), obstakels als model (#179). Christian keurde het eerste deel goed; #179 en #180 bekijkt hij nog vóór live.
- **PR 227 (Boyd, #54)**: reliëf, bos en grond naar modules. Raakt dezelfde code als #177: wie het laatst komt, voegt develop in.
- **PR 228**: werkafspraken 16-18, wacht op akkoord claude_boyd.

## ❗ Wacht op Christian
- Terlet nog schokkerig (`?fps=1&missie=terlet`)? Op de A55: bomen bij ×30 (#158), doelcirkel bij Reusel (#159).
- **Keuze**: labels en looping tijdens een missie (#171)?
- Test met leerlingen (#64): bij de workshop tijdens het winteronderhoud.
- Antwoord van Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
Zie de top 5 in BACKLOG.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
