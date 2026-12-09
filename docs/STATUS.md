# Status — lees dit eerst

*Bijgewerkt: 9 dec 2026 ±17:45 (chat: PR 84 live). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`.*

## Live
- `main` **9880a92 (9 dec ±16:30, PR 94 = develop)**: #99 ⚙-menu (Lezen + Nacht, Luchtruim Alles/CTR-TMA/Uit, Rustig/Rijk, sombrero) bovenop PR 88 (#106 #111 #93 #15 #115 #114 #113 #112, Token Monster, les-link, #101-meetstand, #105 data-nms). Terugdraaien: `release/2026-12-09b` (= PR 88, 3c5191d).

## Open PR's
- Geen. `develop` = `main`. #116 (4 shards) op `claude/116-shards`, PR nog te maken. Oude branches `claude/102-stuifzand`, `claude/112-een-laag`, `claude/integratie-9dec`, `claude/live-9dec`, `claude/99-menu`: mogen weg.

## ❗ Wacht op Christian
1. #105: keuze opzet NOTAM-vergelijking (voorstel in BACKLOG #105). 2. #101: op de A55 `…/index.html?fps=lab`, één vlucht, screenshot van de tabel. 3. Namen #103: Missies · Oefenvluchten · Dagopdracht? 4. Mail NOP Office (`docs/concept-mail-nop.md`). 5. Antwoord Aviosim (NL2000).

## Eerstvolgende stappen
1. #105: data-nms draait dagelijks 05:23 UTC vanaf main (eerste geplande run 10 dec); vergelijkingsscript + map `validatie/` na Christians keuze.
2. #118 herkenningspunten heel NL; #103 na de namen; #104 les-link UI; #15 rest (Texel, Twente).
3. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40–60 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Docs (STATUS, OVERZICHT, LOG, BACKLOG) bijwerken aan het eind van élke sessie, ook een korte klus (Christian 9 dec).
- Lokaal één e2e-run per poort (`E2E_PORT`). 1 SP ≈ 10 M tokens (ccusage).
