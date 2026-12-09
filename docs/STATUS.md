# Status — lees dit eerst

*Bijgewerkt: 9 dec 2026 ±07:00 (geplande sessie 8 dec 22:47). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Docs-check: `python tools/check_docs.py`.*

## Live
- PR 88 → main (branch `claude/live-9dec`): #106, #111, #93, #15, #115, #114, #113, #112 (Loonse Duinen, akkoord Christian), radio-antwoord niet bedekt, #101-meetstand, #105-data, Token Monster, les-link. Terugdraaien: `release/2026-12-09`. Mergen bij groene testpoort; daarna PR 87 (zelfde branch → develop).

## Open PR's
- **84 #99 ⚙-menu**: Christian 9 dec 'opzet een stuk beter'; zijn punten verwerkt (schuif weg, Contrast, ruimte Leren, Feedback zichtbaar). Wacht op zijn laatste ja (preview met commitcode, githack slikt de schuine streep in de branchnaam niet). Daarna develop erin mergen (LOG) en live.
- Deze docs + #116 (4 shards per vorm) op `claude/sessie-9dec-eind`.
- `claude/102-stuifzand`: opgegaan in #112, mag weg.

## ❗ Wacht op Christian
1. Ja op #99 (preview hierboven). 2. #101: op de A55 `…/index.html?fps=lab`, één vlucht, screenshot van de tabel. 3. Namen #103: Missies · Oefenvluchten · Dagopdracht? 4. Mail NOP Office (`docs/concept-mail-nop.md`). 5. Antwoord Aviosim (NL2000) in de chat of als issue.

## Eerstvolgende stappen
1. #99 live na ja; #105 vergelijkingsweek loopt zodra data-nms op main staat.
2. #112 één bodemlaag per plek, dan #102 duinen opnieuw; #103 na de namen.
3. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40–60 min) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Veel PR's tegelijk die LOG raken: één integratiebranch (LOG 9 dec); codeconflicten met de hand.
- Lokaal één e2e-run per poort (`E2E_PORT`). 1 SP ≈ 10 M tokens (ccusage).
