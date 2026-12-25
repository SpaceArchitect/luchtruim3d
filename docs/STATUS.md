# Status — lees dit eerst

*Bijgewerkt: 25 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (25 dec, PR 215)**: AIRAC 13-2026. Nieuw: Eerste vlucht (#88b), zijwind (#44), sonde als lagen (#25), 'Wat is er veranderd?' (#24), één beeldtaal (#167), kaartbediening (#168), zes modules (#54), twee losse AIP-toetsen (#165). Terug: `release/2026-12-25`.

## Onderweg
- **PR 216 (claude_boyd, #54 stap 2)**: concept bovenop PR 215. Boyd zet hem om naar `develop` en laat de testpoort draaien. Raak `gebied()`, `laagDoe()` en `warnText()` tot die tijd niet aan.

## ❗ Wacht op Christian
- **Eén preview: https://luchtruim3d.nl op je telefoon.** Kijk naar: Begin hier → Eerste vlucht · Terlet nog schokkerig? (`?fps=1&missie=terlet`) · op de A55 bomen bij ×30 (#158) en doelcirkel bij Reusel (#159).
- **Keuzes**: zweefvliegtuig een vaste daalsnelheid (#170)? · labels en looping tijdens een missie (#171) · blikvangers Efteling groter (#164)?
- Antwoord van Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. PR 216 van Boyd. 2. Gebruikersreacties op de Eerste vlucht. 3. #169 rest. 4. #81. 5. #170 en #164 na Christians antwoord.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
