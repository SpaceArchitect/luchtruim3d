# Status — lees dit eerst

*Bijgewerkt: 12 dec 2026 ±14:15 (sessie vr 11 dec, verlengd). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`. Eindcontrole ook: `python tools/check_issues.py`.*

## Live
- **12 dec ±22:00 (PR 151/152): nieuw linkvoorbeeld og.png** (zweefvliegtuig nieuw model + nieuwe UI, Nijmegen → Deelen). Terugdraaien: `release/2026-12-12c`.
- Daarvoor `main` **41036a1 (12 dec ±14:15, PR 140)**: sonde kort + AIP-links, routekleur, route niet kwijt (✕/Esc, ↺ Vorige route, kaart midden-onder), labels dichtbij meer/ver minder + horizon + niet onder UI, #134, #135; daarvoor (03:30) issues 129–131, Esc, #125, #127, #129, #132, Twente/Zuid-Limburg, data-aup. Terugdraaien: `release/2026-12-12b`.

## Open PR's
- Geen. PR 135 (4 shards) gemerged in develop 12 dec; gaat mee met de volgende live-gang.

## ❗ Wacht op Christian
- luchtruim3d.nl is op zijn werk (ASML) geblokkeerd (nieuw domein, waarschijnlijk geen filtercategorie): hij vraagt herclassificatie 'Education' aan bij de filterleverancier of IT.
- Issue 130: route als PDF nodig, of volstaat de deellink? · NOP-mail · Aviosim · BrowserStack feb 2027.

## Eerstvolgende stappen (sessie di 16 dec)
- **#105 klaar (16 dec 07:30): go voor #46 FAA-NOTAMs live.** 10–16 dec: EasyVFR 153–182 EH-NOTAMs/dag, FAA mist er 2–4/dag, 0 met Q-code R/W/A; alle gaten vliegveld/obstakel/IFR. **#46 is de volgende stap** na AIRAC/bugs.
0. **#137 eindcontrole-script eerst** (klein, lokaal) → 1. GitHub-ronde → 2. #124 terrein: eerst ontwerpnotitie (meeschuivend raster + bodemmasker, kosten A55), Christian kiest → 3. #15 Texel (eerst villages in de tegels) → 4. #118 herkenningspunten → 5. #101/#5 fps · #13 tonen vanaf 23 dec · AIRAC 24 dec (#1).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Bundel pushes; nieuwe tests vóór de push lokaal op p7l en se (Chromium). Nooit stoppen onder het budget zolang er backlog of open issues zijn. 1 SP ≈ 10 M tokens.
