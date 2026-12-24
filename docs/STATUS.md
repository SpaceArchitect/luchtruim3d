# Status — lees dit eerst

*Bijgewerkt: 24 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main 622b898 (24 dec, PR 208)**: AIRAC 13-2026 met alle AIP-correcties (#165): ontbrekend luchtruim, NOTAM-gebieden, lesstof en quiz; hoge obstakels (#166); meldpunten van zeven velden. Terug: `release/2026-12-24b`.

## Onderweg
- **PR 211** (`claude/nifty-hopper-5vsr9e` → develop), alles samen: 'Begin hier' en Eerste vlucht (#88b), zijwindmissies (#44), sonde als lagen standaard (#25, ja van Christian), 'Wat is er veranderd?' (#24, overgenomen van Boyd). Wacht op Christians ja voor #88b en #44, en een groene testpoort.

## ❗ Wacht op Christian
- **Eerste vlucht en zijwindmissies**: mogen ze live? (links in `docs/OVERZICHT.md`)
- **Efteling**: blikvangers groter of niet (#164) · op de A55: bomen bij ×30 (#158), doelcirkel bij Reusel (#159).
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. PR 211 → live. 2. #164. 3. #81. 4. #165.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±45 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147).
- AIP-fouten nooit in één PR met iets waar Christian eerst naar moet kijken. Lesstof en 'geldt nu niet': eerst een losse review.
