# Status — lees dit eerst

*Bijgewerkt: 24 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main 622b898 (24 dec, PR 208)**: AIRAC 13-2026 met alle AIP-correcties (#165): ontbrekend luchtruim, NOTAM-gebieden, lesstof en quiz; hoge obstakels (#166); meldpunten van zeven velden. Terug: `release/2026-12-24b`.

## Onderweg
- **PR van `claude/nifty-hopper-5vsr9e`** (vervangt PR 206): 'Begin hier' en Eerste vlucht (#88b), zijwindmissies (#44), met `develop` erin. Wacht alleen nog op Christians blik; de testwijziging (7b) mag van hem zonder Boyd.
- **PR 186 (Boyd, #24)**: kan nu. De vijf volumes uit PR 207 overslaan in `wijzigingen.txt`: die ontbraken bij ons en zijn niet nieuw in de AIP.

## ❗ Wacht op Christian
- **Sonde als lagen (#25)**: `luchtruim3d.nl/?sonde=lagen`, dan Kaart en een plek aantikken. Ja = standaard aan.
- **Preview van de campagne-PR** (link in `docs/OVERZICHT.md`): Begin hier → Eerste vlucht, en de zijwindmissies.
- **Efteling**: blikvangers groter of niet (#164) · op de A55: bomen bij ×30 (#158), doelcirkel bij Reusel (#159).
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. Campagne-PR → live. 2. PR 186. 3. #25 na zijn ja. 4. #164. 5. #81.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±45 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147).
- AIP-fouten nooit in één PR met iets waar Christian eerst naar moet kijken. Lesstof en 'geldt nu niet': eerst een losse review.
