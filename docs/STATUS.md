# Status — lees dit eerst

*Bijgewerkt: 9 dec 2026 ±00:30 (geplande sessie 8 dec 22:47). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`.*

## Live
- `main` **df20d18 (8 dec, PR 66)**: landschap in 3D. Terugdraaien: `release/2026-12-08d`.
- Op develop, nog niet live: Token Monster (PR 73), les-link (PR 69), docs-check (PR 72).

## Open PR's naar develop (testpoort loopt)
- 74 #93 eindmelding · 75 #106 bomen op banen · 76 #15 drie missies · 77 #111 sonde leesbaar (verboden = rood) + d_contrast · 78 #101 meetstand `?fps=lab`.
- `claude/99-menu`: nieuw ⚙-menu standaard (één stijl, Luchtruim Alles · CTR/TMA · Uit, sombrero); PR na Christians ja op de preview.
- `claude/102-stuifzand`: afgekeurd, niet mergen (wacht op #112).

## ❗ Wacht op Christian
1. **#99** ja op het nieuwe menu (preview: raw.githack.com/SpaceArchitect/luchtruim3d/claude/99-menu/index.html).
2. **#101** meten op de A55: preview `claude/101-fps-meetstand/index.html?fps=lab`, één vlucht, screenshot van de tabel.
3. Antwoord Stichting Aviosim (NL2000) in de chat of als issue; PR-overleg zo 13 dec 10:00.

## Eerstvolgende stappen
1. Groene PR's mergen → live-gang (volledige suite): #93, #106, #111, #15, Token Monster, les-link.
2. #99 standaard maken na Christians ja; #105 FAA-vergelijking starten (secrets staan); #11 NOP-spike.
3. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Lokaal één e2e-run tegelijk per poort (`E2E_PORT`). 1 SP ≈ 10 M tokens (ccusage).
