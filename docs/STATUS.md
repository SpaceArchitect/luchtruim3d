# Status — lees dit eerst

*Bijgewerkt: 8 dec 2026 ±02:30 (geplande sessie ma 7 dec avond). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`** ("De UI staat", WCAG-toets per ronde, testers met een beperking, less is more). **Begin en eind van elke sessie: GitHub-PR's en -issues doorlopen.** Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`. claude_chris mag zelf mergen en naar main pushen (Christian 6 dec).*

## Live
- https://luchtruim3d.nl = `main` **c8ce4ca (8 dec ±01:20)**: #96 eAIP-link Malden (lier i.p.v. modelvliegen), Boyds #47 transitiehoogte/kruisniveaus en #40 makers bij Over. Terugdraaien: `release/2026-12-08`.

## ❗ Wacht op Christian
0. **Landschap in 3D (#18–#20, proef)** op branch `claude/sessie-7dec-avond`: reliëf heel NL (Copernicus), autogen-bos, heide, duinen + strand, lappendeken. Preview (telefoon): https://raw.githack.com/SpaceArchitect/luchtruim3d/claude/sessie-7dec-avond/index.html?fps=1 → Zweef, vlieg over de Veluwe of Zuid-Limburg. Vragen: (a) ≥ 30 fps op de A55 (vergelijk ⚙ 'Landschap in 3D' aan/uit), (b) herkenbaar heuvelachtig, bos/heide/duin? Na zijn ja: develop in de branch mergen, PR → develop → live.
1. **PR-overleg**: https://claude.ai/artifact/Ta6j4viU39UkbMMbwnzrtr (zo 13 dec 10:00 in zijn agenda); daarna `feedback` uitlezen (ArtifactData), fase 0 bouwen bij akkoord.

## Half af
- **PR 58** (#94 generator deterministisch, #86 reeks landelijk, hoogspanning één kleur, UX-TESTEN): testpoort liep 8 dec 02:20; bij groen mergen, dan live met de volgende publicatie.
- **#93**: ontwerp in `docs/ONTWERP-93.md`, nog geen code; eerst screenshots naar Christian.
- Landschap: open punten in BACKLOG #19/#20 (luchtruim-GND/AGL op het maaiveld, loofbomen, heide-struikjes, fps A55). `d_missions_flown` motor is gesplitst (bomen maken SwiftShader trager).
- `wip/relief` (oude proef, vervangen), `wip/test-split`, `wip/vindbaar-28nov`, `wip/nop-spike`.

## Eerstvolgende stappen
1. Sessiestart: open PR's (58; die van Boyd) mergen als ze groen zijn (WERKAFSPRAKEN 13).
2. Na Christians oordeel landschap: bijsturen of live.
3. #98/#99 (knoppen, WCAG) als één UX-ronde; #97 vervaging; #93 screenshots; #92 testpoort zuiniger; #88b campagne (ontwerpnotitie); #80 deel 2; #15.
4. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±35 min, 15 jobs) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Lokaal één e2e-run tegelijk; **e2e gebruikt poort 8766** (eigen screenshot-server op een andere poort). 1 SP ≈ 10 M tokens (ccusage).
