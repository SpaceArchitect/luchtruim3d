# Status — lees dit eerst

*Bijgewerkt: 19 dec 2026 ±22:00 (sessie vr 18 dec, doorgelopen op 19 dec). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main ec7a9fd (19 dec ±21:50)**: #141 polders droog (nieuwe OSM-tegels), #15 Texel-missie. Terugdraaien: `release/2026-12-19b`.
- Eerder vandaag (81841b3): #138 scherm aan, #140 tik op volume, #142 Donker, #13 EAUP/EUUP (vanzelf aan 23 dec 00:00), #46 NOTAMs (`?notam=1`), #139 EasyVFR (`?easyvfr=1`). `release/2026-12-19` = 12 dec-versie.

## Open / half af
- **#124 A1+A2** (terrein) in commit 7887d46 (werkbranch, tijdelijk teruggedraaid; terughalen = git revert van de terugdraaicommit), preview `raw.githack.com/SpaceArchitect/luchtruim3d/7887d46433a550615f64f874cd78a155f2c2251d/index.html?fps=1` (`&fg=0` = oud) → wacht op Christians A55-meting → PR + live.

## ❗ Wacht op Christian
- Telefoontest live: tik op een volume naast je (#140); `luchtruim3d.nl/?easyvfr=1` → sonde → Inloggen (#139).
- #46 standaard aan: productietoegang NMS (concept `docs/CONCEPT-mail-NMS-productie.md`).
- Werkblokkade luchtruim3d.nl · issue 130 PDF of deellink · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen (sessie di 22 dec)
- **Christian 20 dec**: #46 NOTAMs zien er goed uit → **mogen live (standaard aan)**; check of dat met de NMS-testomgeving kan of op productietoegang moet wachten, en meld het. Verbeterpunt **#146: NOTAMs ook in de verticale doorsnede** (sonde-kolom). #138 vliegtest 5 min op telefoon: werkt → afgesloten. **#124 A55-meting OK** (preview 7887d46: frame 19 ms, na ▶ 24–26 ms, geen stotters) → terughalen (git revert a48e390), PR + live. **Bomen zweven nog** (preview bij Best, vlak land): oorzaak meten + test, dan fixen, dan A3.
0. **Gmail aan (Christian 19 dec)**: als concept klaarzetten (alleen concept): `docs/CONCEPT-mail-EasyVFR.md` (antwoord in de draad van Tim), `docs/CONCEPT-mail-NMS-productie.md`, `docs/CONCEPT-bericht-Maxwell.md` (aan Christian zelf; #141 is live).
1. GitHub-ronde. 2. **#1 AIRAC 24 dec**: eAIP-voorproef `data/eaip-next` (LOG 18 dec: Lelystad-tijden), geometrie pas 24 dec. 3. #13 na 23 dec live bekijken. 4. #124 na de meting: PR + live, dan A3. 5. #144 briefing naast de route · #101/#5 fps.

## Werkwijze
- Weekoverzicht (Christian 19 dec): een wekelijkse sessie vat ❗ Wacht op Christian en de SP-regels in LOG voor hem samen; houd die actueel.
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main. Testpoort actief afwachten in dezelfde beurt (een achtergrondwacht stopt als de beurt eindigt).
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens.
