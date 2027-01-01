# Status — lees dit eerst

*Bijgewerkt: 31 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (30 dec, PR 279 en 280)**: paraglider, ULV en helikopter (#176), bruggen (#196), meldingen en tikvenster zonder overbodige tekst (#186, #199), menu's (#200), één kleurcode per betekenis, verboden NOTAM rood, minder haperingen (#198). Daarna PR 281: NOTAM in de vorm uit de tekst (#188). Eerder vandaag PR 276: NOTAM's elk uur, bugs #181–#185, #190. Terug: `release/2026-12-30c` (vóór 281) of `release/2026-12-30b`.

## Onderweg
- **develop, nog niet live**: missies voor paraglider en ULV (#176, PR 309; eerst `uwitten`/`udonker` goedzetten, maar #215 wacht daar niet op: haal ze er anders tijdelijk uit) en minder haperingen (#198, PR 308). PR 321 is open: #203, #208, #209, #210, #213.

## ❗ Wacht op Christian
- **Keuze**: labels en looping tijdens een missie (#171)?
- Test met leerlingen (#64) · Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
**Eerst: bug #202, alle tijden rekenen in UTC en tonen in Nederlandse tijd. Moet de eerstvolgende sessie af (Christian 30 dec).**
**Direct daarna, dezelfde sessie (1 jan), vóór de andere bugs: #215 offline te gebruiken.** Liefst live vóór 5 jan (Christian 31 dec), maar alleen met een groene suite. Alle kaarttegels mee bewaren, ook die nog niet bekeken zijn. Meld of het gelukt is.
**Dan de bugs van 31 dec: #220, #218, #196, #219, #221. Twee waren al eens opgelost; Christian is er klaar mee.**
1. NOTAM's: de keten start elke 55 min, maar de FAA weigerde op 30 dec twee van de vier rondes (#205). Bugs #198 (Terlet hapert nog), #205 en #206 (kleuren van gebieden botsen, samen met #204).
2. **#193 rest (RT-toets), af vóór 1 feb.** 3. **Missies voor alle zes toestellen (#176) en de helikopter realistisch laten bewegen (#201)**, Christian 30 dec. 4. **Grondkoerslijn weg, camera volgt de grondkoers (#207)**, akkoord Christian. 5. Rest van #200, #186 en #187. Dan de top 5 in BACKLOG.
Als NL af is: delen van België en Duitsland (#191, #192), te beginnen met Niederrhein. Nu nog niet; meld het moment.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Welke tests raakt je wijziging? `python tools/raakt.py`. Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
