# Status — lees dit eerst

*Bijgewerkt: 24 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main 622b898 (24 dec, PR 208)**: AIRAC 13-2026 met alle AIP-correcties (#165): ontbrekend luchtruim, NOTAM-gebieden, lesstof en quiz; hoge obstakels (#166); meldpunten van zeven velden. Terug: `release/2026-12-24b`.

## Onderweg
- **PR 213** (`claude/nifty-hopper-x5yozv` → develop, vervangt PR 211): #24, #25, #44, #88b, #167, #168 en de UX-ronde van 24 dec. **Nog niet live.** Go van Christian staat: groene testpoort → develop → `release/<datum>` → main.
- **Eerst afmaken in PR 213 (#172, laatste commit, half getest):** namen bij torens en molens tijdens het vliegen, en modellen op AIP-hoogte. Lukt dat niet snel: die commit terugdraaien; `d864b9a` is de versie ervoor. Van geen van beide is een volledige testronde klaar.
- **PR 212 (claude_boyd, #54)**: AIP-toets akkoord. Na PR 213 naar `develop` zetten; `js/missies.js` neemt `zelf:1` (tmag, tmam) en de nieuwe `zijvught` over.

## ❗ Wacht op Christian
- **Terlet op de telefoon**: nog schokkerig? Preview met `?fps=1&missie=terlet`.
- **Zweefvliegtuig**: een vaste daalsnelheid of zo laten (#170)? · **labels en looping** tijdens een missie (#171).
- **Efteling**: blikvangers groter of niet (#164) · op de A55: bomen bij ×30 (#158), doelcirkel bij Reusel (#159).
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. #172 afmaken, PR 213 groen en live. 2. PR 212 van Boyd, daarna gebiedsblok, meldingen en kaartbediening (#54). 3. #169 routeplanner. 4. #164. 5. #81. 6. #170 na Christians antwoord.

## Werkwijze
- Concept-PR's draaien geen testpoort: start `tests.yml` handmatig op de branch (workflow_dispatch). Is die groen en verandert er daarna niets, dan telt hij ook bij 'ready for review' (#147).
- Werkbranch → PR naar develop (testpoort ±45 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147).
- AIP-fouten nooit in één PR met iets waar Christian eerst naar moet kijken. Lesstof en 'geldt nu niet': eerst een losse review.
