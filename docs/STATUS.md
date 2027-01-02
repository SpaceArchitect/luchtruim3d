# Status — lees dit eerst

*Bijgewerkt: 1 jan 2027. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main: stand van 30 dec** (PR 279, 280 en 281). Terug: `release/2026-12-30c` of `release/2026-12-30b`. Op 1 jan is er niets gepubliceerd.

## Onderweg
- **develop, nog niet live**: missies voor paraglider en ULV (#176), minder haperingen (#198), vlucht bewaard na een ander tabblad (#212), en PR 321 met de bugs van 30 en 31 dec.
- **PR 332** (claude_chris): #202 tijden in UTC en #215 offline. Alle telefoontests gedaan. Testpoort groen? Dan mergen naar develop.
- **claude_boyd**: **325 wacht op onze AIP-toets** (zeven punten plus helikoptermissies; vooral `data/enr55.txt`, laatste kolom). 326 is getoetst. 327 t/m 331, 333 en 334: zijn werk.

## ❗ Wacht op Christian
- Telefoontest gedaan (1 jan, A55): #212, #215 en #207 goed, helikopter 'acceptabel'. **Groene testpoort op develop? Dan mag dit live.** #215 graag vóór 5 jan.
- Niet méér vragen: hij kan het niet bijbenen (1 jan). Hooguit één bericht per dag, drie vragen (issue 26). Percelen: ja, heel Nederland.
- Test met leerlingen (#64) · Tim (#139) · werkblokkade luchtruim3d.nl · BrowserStack feb 2027.

## Eerstvolgende stappen
1. PR 332 en de groene PR's van Boyd mergen. 2. `release/<datum>`, dan develop → main. Daarna **#222** (te veel meldingen), #224 en #223. 3. **AIRAC 21 jan (#1)**: al nagelopen, alleen twee zweefgebieden vervallen (LOG 1 jan). 4. #193 RT-toets, af vóór 1 feb. 5. Opruimronde (#2) na 21 jan: LOG van december naar het archief.
Als NL af is: delen van België en Duitsland (#191, #192). Nu nog niet; meld het moment.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Welke tests raakt je wijziging? `python tools/raakt.py`. Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`.
- Vaste tijd uit de AIP? Alleen in `AIP_TIJD` (js/aip.js), letterlijk in UTC. Nieuw databestand? In `DATA_IDS` of in de lijst van `maakOffline`, anders ontbreekt het offline.
