# Status — lees dit eerst

*Bijgewerkt: 25 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (25 dec, 19:04 UTC, PR 221)**: AIRAC 13-2026, PR 215 plus Boyds modules (stap 2 en 3) en geen huizen meer op het water. Terug: `release/2026-12-25` = de versie van vóór PR 215.

## Onderweg
- **PR 224 (claude_chris)**: kust uit OSM (#173), vliegteksten (#171), routelegenda (#169). Raakt geen touch. Groen → develop, dan live.
- **develop**: ook stap 4 (vliegsimulatie, PR 222), nog niet live. **PR 223 (claude_boyd)**: stap 5; raakt `index.html`, dus na 224 bijwerken.

## ❗ Wacht op Christian
- **Eén preview: https://luchtruim3d.nl op je telefoon.** Kijk naar: Begin hier → Eerste vlucht · Terlet nog schokkerig? (`?fps=1&missie=terlet`) · op de A55 bomen bij ×30 (#158) en doelcirkel bij Reusel (#159).
- **Keuzes**: zweefvliegtuig een vaste daalsnelheid (#170)? · labels en looping tijdens een missie (#171) · blikvangers Efteling groter (#164; voor/na-beeld gestuurd 25 dec)?
- Antwoord van Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. PR 224 mergen en live. 2. PR 223 van Boyd. 3. Reacties op de Eerste vlucht. 4. #81. 5. #169 rest. 6. #164 en #170 na Christians antwoord.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
