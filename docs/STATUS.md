# Status — lees dit eerst

*Bijgewerkt: 12 dec 2026 ±00:15 (sessie vr 11 dec). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`.*

## Live
- `main` = PR 94 (9 dec ±16:30). Terugdraaien: `release/2026-12-09b`. Zie OVERZICHT voor de stand van vannacht.

## Open PR's
- **PR 134** (claude/nifty-hopper-ko7dts → develop): bugs 9–10 dec (AIRAC-check bbox, nachtmodus, FL045, RMZ-les, routelijn, spatie, #125 #127 #129 #132 #122), #15 Twente + Zuid-Limburg, #121 als variant `?sonde=kort`. Na groen: mergen → develop → main (geen touch/sensoren).
- **PR 135** (claude/ci-116-11dec): testpoort 4 shards + lege diff; CLAUDE.md-regel. **Wacht op akkoord Boyd** (§7b).

## ❗ Wacht op Christian
1. #121 sonde-lade kort: kijken via `?sonde=kort` (preview in OVERZICHT) → ja = standaard. 2. Issue 130: bedoel je 'één klik sluit de planner' tijdens punten kiezen of tijdens de briefing? 3. Labels vliegend: max 40 km (5 dec) of tot de horizon (9 dec: 171 km op FL065)? 4. Correctiemail NOP Office · Aviosim · BrowserStack feb 2027.

## Eerstvolgende stappen (sessie di 16 dec)
1. PR 134/135 afronden (live) → 2. #124 terrein (zwevende bomen/vlakken: meten op A55) → 3. #130/#131 routeplanner (UX-ronde) → 4. #101/#5 fps → 5. #118 schijven weg, #103.
- #105 loopt tot 16 dec (eindoordeel FAA ↔ EasyVFR); #11/#12 EAUP vanaf 23 dec; AIRAC-wissel 24 dec (#1).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Push zo weinig mogelijk: elke push herstart de testpoort. Lokaal één e2e-run per poort (`E2E_PORT`). 1 SP ≈ 10 M tokens (ccusage).
