# Status — lees dit eerst

*Bijgewerkt: 8 dec 2026 ±05:30 (geplande sessie ma 7 dec avond). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`** ("De UI staat", WCAG-toets per ronde, testers met een beperking, less is more). **Begin en eind van elke sessie: GitHub-PR's en -issues doorlopen.** Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`. claude_chris mag zelf mergen en naar main pushen (Christian 6 dec).*

## Live
- https://luchtruim3d.nl = `main` **1bd731c (8 dec ±03:45)**: #94 generator deterministisch, #86 reeks/dagelijkse uitdaging landelijk, hoogspanning één kleur, #92 testpoort zuiniger; eerder die nacht (c8ce4ca) #96 eAIP-link Malden, Boyds #47 en #40. Terugdraaien: `release/2026-12-08b` (= c8ce4ca), `release/2026-12-08` (= dbd3ebb).

## ❗ Wacht op Christian (gebundeld)
1. **Landschap in 3D (#18–#20, proef)** op `claude/sessie-7dec-avond` (develop is erin gemerged): reliëf heel NL (Copernicus), gemengd autogen-bos, heide met struikjes, duinen + strand, daken in bebouwing, lappendeken; AGL-terreinen op het maaiveld. Preview (telefoon): https://raw.githack.com/SpaceArchitect/luchtruim3d/claude/sessie-7dec-avond/index.html?fps=1 → Zweef, vlieg over de Veluwe of Zuid-Limburg. Vragen: (a) ≥ 30 fps op de A55 (vergelijk ⚙ 'Landschap in 3D' aan/uit), (b) herkenbaar heuvelachtig, bos/heide/duin/stad? Na zijn ja: PR → develop → live.
2. **#93 eindmelding** op `claude/93-eindmelding`: screenshots gestuurd (se + liggend voor/na); na zijn ja PR.
3. **PR-overleg** (zo 13 dec 10:00 in zijn agenda): https://claude.ai/artifact/Ta6j4viU39UkbMMbwnzrtr; daarna `feedback` uitlezen (ArtifactData), fase 0 bij akkoord.

## Half af
- Landschap: open in BACKLOG #19/#20 (luchtruim-GND op het maaiveld bij hoge terreinen, fps A55). `d_missions_flown` motor is op de landschapsbranch gesplitst in 2 delen (bomen maken SwiftShader trager).
- #99 knoppen-inventaris klaar (`docs/KNOPPEN-99.md` op `claude/93-eindmelding`) → één UX-ronde samen met #98 (Aa/hoog contrast) en #97 (vervaging).
- `wip/relief` (oude proef, vervangen), `wip/test-split`, `wip/vindbaar-28nov`, `wip/nop-spike`.

## Eerstvolgende stappen
1. Sessiestart: open PR's mergen als ze groen zijn (WERKAFSPRAKEN 13).
2. Christians oordeel landschap en #93 verwerken; daarna live.
3. UX-ronde #97/#98/#99; #80 deel 2 (corridor-generatorniveau); #88b campagne (ontwerpnotitie); #15.
4. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±40 min; alleen docs = overgeslagen, #92) → zelf mergen bij groen → `release/<datum>` → PR develop→main.
- Lokaal één e2e-run tegelijk; **e2e gebruikt poort 8766** (eigen screenshot-server op een andere poort, bv. 8767). 1 SP ≈ 10 M tokens (ccusage).
