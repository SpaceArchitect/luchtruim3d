# Status — lees dit eerst

*Bijgewerkt: 19 dec 2026 ±00:45 (sessie vr 18 dec, gestopt op verzoek Christian: limiet). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- `main` = 12 dec ±22:00 (og.png). Terugdraaien: `release/2026-12-12c`.
- **PR 156 (develop)**: #13 EAUP/EUUP in de sonde (gaat vanzelf aan op 23 dec 00:00), #46 NOTAMs achter `?notam=1` (sonde, 3D, melding vliegend), #138 scherm aan tijdens vliegen, #137 eindcontrole, tempo-test begrensd. Ook #139 Inloggen met EasyVFR (?easyvfr=1). **Testpoort liep nog bij het stoppen** → volgende sessie: groen? mergen → release/<datum> → main.

## Open PR's
- 156 (claude_chris) → develop. Daarna develop → main.

## ❗ Wacht op Christian
- **#139 testen** na live: luchtruim3d.nl/?easyvfr=1 → sonde → Inloggen met EasyVFR (redirect staat, 19 dec). Mails: dinsdag als Gmail-concept.
- **#138 telefoontest**: vlieg ≥ 5 min zonder het scherm aan te raken (kantelen). Blijft het scherm aan?
- **#46 NOTAMs standaard aan**: daarvoor productietoegang tot de NMS-API (concept: `docs/CONCEPT-mail-NMS-productie.md`). Bekijk eerst: luchtruim3d.nl/?notam=1 (na live).
- Werkblokkade luchtruim3d.nl (herclassificatie 'Education') · issue 130 PDF of deellink · NOP-mail · BrowserStack feb 2027.

## Eerstvolgende stappen (sessie di 22 dec)
- **Zodra #141 (Beemster droog) live is:** `docs/CONCEPT-bericht-Maxwell.md` (polderzin bijwerken) als Gmail-concept aan Christian zelf (Christian 19 dec).
0. **Gmail + Calendar staan sinds 19 dec aan (Christian)**: zet de concepten `docs/CONCEPT-mail-EasyVFR.md` (als antwoord in de draad van Tim/NOTAMbriefing) en `docs/CONCEPT-mail-NMS-productie.md` als Gmail-concept klaar, alleen concept (grens 4), en meld het. Verstuurd? Dan concept-files weg + LOG.
1. GitHub-ronde; PR 156 / develop → main afmaken als dat nog niet gebeurd is.
2. **#1 AIRAC 24 dec**: eAIP-voorproef staat klaar (`data/eaip-next`, LOG 18 dec: alleen Lelystad-tijden + een MILATCC-opmerking). Geometrie pas op 24 dec (data-lvnl) → wissel zelf in de sessie van vr 25 dec of eerder via een handmatige data-lvnl-run.
3. #13 na 23 dec: live bekijken (sonde bij een TRA). 4. #124 A1+A2 klaar als `docs/ONTWERP-124-A1A2.patch` (lokaal groen) → eigen PR + preview → Christian meet op de A55 (?fg=0 = oud). 5. #141/#15: data-osm-pbf opnieuw (gaten + dorpen) → plaatsen.txt + d_polders_dry. #101/#5 fps.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Bundel pushes (elke push herstart de testpoort). 1 SP ≈ 10 M tokens.
