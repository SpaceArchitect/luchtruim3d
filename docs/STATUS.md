# Status — lees dit eerst

*Bijgewerkt: 26 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (26 dec, 14:31 UTC, PR 225, cd28e6f)**: PR 222, 223 (Boyd, #54) en 224: kust uit OSM (#173), vliegteksten (#171), routelegenda en eindkaart (#169), lijn-iconen tijdens het vliegen (#81), testpoort-herkansing. Terug: `release/2026-12-26`.

## Onderweg
- **Volgende PR (claude_chris)**: zoeken en rustige briefing (#81), omweg met hoogtewissel (#169), VFR-aankomst en -vertrek (#174), één betekenis per kleur, sombrero-bug, grondlijn altijd en zwart. Raakt tikken (sombrero): Christian kijkt op zijn telefoon.

## ❗ Wacht op Christian
- **Eén preview: https://luchtruim3d.nl op je telefoon.** Kijk naar: Begin hier → Eerste vlucht · Terlet nog schokkerig? (`?fps=1&missie=terlet`) · op de A55 bomen bij ×30 (#158) en doelcirkel bij Reusel (#159).
- **Keuze**: labels en looping tijdens een missie (#171)?
- Antwoord van Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
Zie de top 5 in BACKLOG.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
