# Status — lees dit eerst

*Bijgewerkt: 24 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## ⛔ Eerst UX-testen, dan alles live (Christian 24 dec)
- Niets publiceren tot de sessie van 13:30 klaar is met de UX-testen op PR 211 (concept tot dan).
- Daarna mag **alles in PR 211 gelijk live**, zonder nieuwe vraag aan Christian: bevindingen verwerken → 'ready for review' → testpoort groen → `release/<datum>` → main. Ook #168: hij hoeft niet eerst zelf op zijn telefoon te testen.
- **#168 is een echte keuze in de UX-test:** laat testers dezelfde opdrachten doen met de nieuwe bediening en met `?bediening=oud`. Vinden ze de nieuwe niets, dan terugdraaien (`MAPS` in index.html, plus d_maps_gebaren). Doel: zo intuïtief mogelijk.

## Live
- **main 622b898 (24 dec, PR 208)**: AIRAC 13-2026 met alle AIP-correcties (#165): ontbrekend luchtruim, NOTAM-gebieden, lesstof en quiz; hoge obstakels (#166); meldpunten van zeven velden. Terug: `release/2026-12-24b`.

## Onderweg
- **PR 211** (`claude/nifty-hopper-5vsr9e` → develop), alles samen: 'Begin hier' en Eerste vlucht (#88b), zijwindmissies (#44), sonde als lagen standaard (#25, ja van Christian), 'Wat is er veranderd?' (#24, overgenomen van Boyd). Eén beeldtaal (#167, opzet akkoord) en de kaart bedienen zoals Google Maps (#168). Laatste volledige ronde (24 dec): alleen d_winch_xpdr rood, daarna hersteld en los groen op alle telefoonvormen. Nog nodig: de UX-testen en daarna één volledige groene ronde; Christians ja is er voor alles.

- **PR 212 (claude_boyd, #54)**: eerste zes modules, gestapeld op PR 211 en zonder conflicten (24 dec). Volgorde: 211 live → 212 naar develop. Gebiedsblok, meldingen en kaartbediening zijn de stap daarna.

## ❗ Wacht op Christian
- **Efteling**: blikvangers groter of niet (#164) · op de A55: bomen bij ×30 (#158), doelcirkel bij Reusel (#159).
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
1. UX-testen op PR 211, mét #167 en #168. 2. Bevindingen verwerken, dan live. 3. PR 212 van Boyd (#54), daarna gebiedsblok + meldingen en kaartbediening. 4. #164. 5. #81. 6. #165.

## Werkwijze
- Concept-PR's draaien geen testpoort: start `tests.yml` handmatig op de branch (workflow_dispatch). Is die groen en verandert er daarna niets, dan telt hij ook bij 'ready for review' (#147).
- Werkbranch → PR naar develop (testpoort ±45 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147).
- AIP-fouten nooit in één PR met iets waar Christian eerst naar moet kijken. Lesstof en 'geldt nu niet': eerst een losse review.
