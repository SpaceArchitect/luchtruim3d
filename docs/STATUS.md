# Status — lees dit eerst

*Bijgewerkt: 30 dec 2026. Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main (30 dec, PR 276)**: NOTAM's elk uur en bij het juiste gebied (#188, #189), CTR Eindhoven opgeschort 1 feb t/m 30 apr volgens NOTAM, vier bugs van 28 dec (#181–#185), relaxmodus (#190), eerst contact in de RT (#193 deel 1), rustiger labels (#194, #195), hoogte/AIRAC/andere dag (#197). Terug: `release/2026-12-30`.

## Onderweg
- **Tweede pakket** (PR naar develop, branch `claude/nifty-hopper-pkp4l1`): bruggen (#196), paraglider, ULV en helikopter (#176), kortere meldingen en rustiger liggend (#186, #199), tijdmenu en Weergave (#200), één kleurcode per betekenis, magenta doel. Live na een groene testpoort én Christians ja.

## ❗ Wacht op Christian
- **Tweede pakket bekijken** via de previewlink in de PR: vooral de bruggen en de paraglider, ULV en helikopter.
- Terlet nog schokkerig (`?fps=1&missie=terlet`)? **Keuze**: labels en looping tijdens een missie (#171)?
- Test met leerlingen (#64) · Tim (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen
**Eerst: bug #202, alle tijden rekenen in UTC en tonen in Nederlandse tijd. Moet deze sessie af (Christian 30 dec).**
1. NOTAM's: de keten start elke 55 min, maar de FAA weigerde op 30 dec twee van de vier rondes (#205). Bugs #203 en #205.
2. **#193 rest (RT-toets), af vóór 1 feb.** 3. **Missies voor alle zes toestellen (#176) en de helikopter realistisch laten bewegen (#201)**, Christian 30 dec. 4. Terlet (#198). 5. Rest van #200, #186 en #187. Dan de top 5 in BACKLOG.
Als NL af is: delen van België en Duitsland (#191, #192), te beginnen met Niederrhein. Nu nog niet; meld het moment.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±50 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147). Concept-PR's draaien geen testpoort.
- Welke tests raakt je wijziging? `python tools/raakt.py`. Lokaal eerst: `e2e.py -k "=d_naam|=d_naam2"`. Tekst gewijzigd? Probeer hem met `letter-spacing:.35px`: dat bootst de bredere letters van GitHub en de iPhone na.
- Bij elke AIRAC twee losse AIP-toetsen: getallen (met een eigen parser) en regels. Regel gewijzigd? Zoek welke tests die regel zelf narekenen.
