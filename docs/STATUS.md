# Status — lees dit eerst

*Bijgewerkt: 19 dec 2026 ±15:30 (sessie vr 18 dec, doorgelopen op 19 dec). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main 81841b3 (19 dec ±15:20)**: #138 scherm aan, #140 tik op volume, #142 Donker, #13 EAUP/EUUP (vanzelf aan 23 dec 00:00), #46 NOTAMs (`?notam=1`), #139 EasyVFR (`?easyvfr=1`), #141-gaten in de app. Terugdraaien: `release/2026-12-19`.

## Open / half af
- **#141 Beemster droog**: oorzaak gevonden (osmium-ledenwegen), fix op de werkbranch; data-osm-pbf → `data/osm-nl-dorpen` loopt. Daarna tegels + `plaatsen.txt` (#15 dorpen) in de repo, app-test droogmakerijen aan, PR.
- **#124 A1+A2** (terrein): `docs/ONTWERP-124-A1A2.patch`, lokaal groen → na #141 op de werkbranch voor een preview → A55-meting Christian (`?fg=0` = oud).

## ❗ Wacht op Christian
- Telefoontest live: ±5 min vliegen zonder aanraken (scherm aan, #138); tik op een volume naast je (#140); `luchtruim3d.nl/?easyvfr=1` → sonde → Inloggen met EasyVFR (#139).
- #46 standaard aan: productietoegang NMS (concept `docs/CONCEPT-mail-NMS-productie.md`).
- Werkblokkade luchtruim3d.nl · issue 130 PDF of deellink · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen (sessie di 22 dec)
0. **Gmail aan (Christian 19 dec)**: concepten klaarzetten (alleen concept): `docs/CONCEPT-mail-EasyVFR.md` (antwoord in de draad van Tim), `docs/CONCEPT-mail-NMS-productie.md`; zodra #141 live is ook `docs/CONCEPT-bericht-Maxwell.md` (polderzin bijwerken) aan Christian zelf.
1. GitHub-ronde; #141/#15 afmaken als dat nog niet gebeurd is. 2. **#1 AIRAC 24 dec**: eAIP-voorproef `data/eaip-next` (LOG 18 dec: Lelystad-tijden), geometrie pas 24 dec. 3. #13 na 23 dec live bekijken. 4. #124 preview + meting. 5. #144 briefing naast de route · #101/#5 fps.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main. Testpoort actief afwachten in dezelfde beurt (een achtergrondwacht stopt als de beurt eindigt).
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens.
