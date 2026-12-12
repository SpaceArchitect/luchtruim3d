# Status — lees dit eerst

*Bijgewerkt: 12 dec 2026 ±05:30 (sessie vr 11 dec, verlengd na Christians antwoorden). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`. Eindcontrole ook: `python tools/check_issues.py`.*

## Live
- `main` 1c5a24e (12 dec ±03:30, PR 136): bugs issues 129–131, #122 Esc, #125, #127, #129, #132, #15 Twente + Zuid-Limburg, data-aup. Terugdraaien: `release/2026-12-12`.

## Open PR's / branches
- **PR 139** (claude/nifty-hopper-ko7dts → develop): Christians antwoorden 12 dec: #121 sonde kort + #131 routekleur standaard, #130 route niet kwijt (klik/🧭 sluiten niet, ✕/Esc wel, ↺ Vorige route, kaart midden-onder bij de stop), labels vliegend dichtbij meer/ver minder + horizon, labels nooit onder knoppen, #134 sondestip op reliëf, #135 Malden twee gebieden. Na groen: develop → main (geen touch/sensoren).
- **PR 135**: testpoort 4 shards + lege diff + CLAUDE.md-regel. **Wacht op akkoord Boyd** (§7b).

## ❗ Wacht op Christian
- Issue 130: route als PDF nodig, of volstaat de deellink? · NOP-mail · Aviosim · BrowserStack feb 2027.

## Eerstvolgende stappen (sessie di 16 dec)
1. GitHub-ronde + PR 139 live (als nog niet) → 2. #124 terrein (meeschuivend raster + bodemmasker, A55) → 3. #15 Texel (eerst villages in de tegels) → 4. #118 herkenningspunten → 5. #101/#5 fps · #13 tonen vanaf 23 dec · AIRAC 24 dec (#1).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Bundel pushes; nieuwe tests vóór de push lokaal op p7l en se (Chromium). Nooit stoppen onder het budget zolang er backlog of open issues zijn. 1 SP ≈ 10 M tokens.
