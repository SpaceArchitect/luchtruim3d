# Status — lees dit eerst

*Bijgewerkt: 2 jan 2027. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

**Extra sessie za 2 of zo 3 jan: volg eerst `docs/OPDRACHT-3jan.md`** (Christian vliegt 5 jan, offline).

## Live
- **main: stand van 30 dec** (PR 279, 280 en 281). Terug: `release/2026-12-30c`. Op 1 jan is er niets gepubliceerd.

## Onderweg
- **PR 337** (claude_chris) bevat alles van 1 en 2 jan: rustiger meldingen, ver luchtruim weg, water offline, tikken op hoogte, rondgang. Groen? Dan naar develop, nog één keer kijken, `tools/rondgang.py --vast na`, `release/<datum>`, PR develop → main. Staat hij nog open: doe dit eerst. **#215 (offline) graag live vóór 5 jan.**
- **PR 334** (claude_boyd, percelen, straten, kleuren): niet live vóór **#233** (zwarte grond) en **#234** (pagina herlaadt) weg zijn. Daarna bouwen wij #228.
- **PR 336** (claude_boyd, AGL): AIP-toets akkoord, met een verzoek om 100 ft marge. **PR 331**: opruimen, als laatste.

## ❗ Wacht op Christian
- Niets. Hij testte op 2 jan het tikken ('stukken beter'). Hooguit één bericht per dag, drie vragen (issue 26).
- Test met leerlingen (#64) · Tim (#139) · werkblokkade luchtruim3d.nl · BrowserStack feb 2027.

## Eerstvolgende stappen
1. PR 337 live (zie boven). 2. Bugs #232, #233, #234. 3. **Plaatje van de ULV als trike (#229)** en van landen op Eindhoven (#235). 4. Besturing (#236). 5. **AIRAC 21 jan (#1)**: nagelopen, alleen twee zweefgebieden vervallen. 6. #193 RT-toets, af vóór 1 feb. 7. Na 21 jan: LOG van december naar het archief (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60 min) → mergen bij groen → rondgang (`docs/RONDGANG.md`) → `release/<datum>` → PR develop → main. Elke push breekt de lopende testronde af: verzamel, push één keer.
- Welke tests raakt je wijziging? `python tools/raakt.py`. Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`, hooguit vier tegelijk.
- Vaste tijd uit de AIP? Alleen in `AIP_TIJD` (js/aip.js), in UTC. Nieuw databestand? In `DATA_IDS` of `maakOffline`, anders ontbreekt het offline.
