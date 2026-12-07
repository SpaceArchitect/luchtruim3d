# Status — lees dit eerst

*Bijgewerkt: 7 dec 2026 ±12:30 (geplande sessie za 6 dec avond). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`**, met bovenaan de regel **"De UI staat"** (Christian 6 dec): eerst een ontwerpnotitie, bestaande schermen niet verbouwen, screenshots vóór de PR. **Begin en eind van elke sessie: GitHub-PR's en -issues doorlopen.** Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`. claude_chris mag zelf mergen en naar main pushen (Christian 6 dec).*

## Live
- https://luchtruim3d.nl = `main` **dbd3ebb (7 dec ±13:15)**: #88 missieoverzicht + 4/5-poort, #89, #81, #84-vangnet, Boyds #69 (uitvliegtests) en #49b (ballonregels AIP), WERKAFSPRAKEN v3. Terugdraaien: `release/2026-12-07c` (= 43e72d6).

## ❗ Wacht op Christian
0. **Landschap in 3D (#18–#20, proef)**: reliëf heel NL, autogen-bos, heide, duinen + strand. Preview (telefoon): https://raw.githack.com/SpaceArchitect/luchtruim3d/claude/sessie-7dec-avond/index.html?fps=1 → kies Zweef, vlieg over de Veluwe of Zuid-Limburg. Vraag: (a) blijft het ≥ 30 fps op de A55 (vergelijk ⚙ 'Landschap in 3D' aan/uit), (b) oogt het herkenbaar heuvelachtig en als bos/heide/duin? Pas na zijn ja: PR naar develop → live.
1. **PR-overleg**: https://claude.ai/artifact/Ta6j4viU39UkbMMbwnzrtr. Per concept ja/aanpassen/nee; (a) RT-club staat ook als concept in Gmail (alleen [link RT-syllabus] invullen). Claude leest de keuzes met ArtifactData (collectie `feedback`).

## Half af
- **#86 geparkeerd** tot #94 (generator niet deterministisch); code + test in `docs/wip/`.
- **Boyds PR's 37, 38, 46**: wachten op develop-merge door Boyd (conflicten / #btnAc-fout uit #89, opgelost in PR 50). Na groen mergen (regel 13). Bij 46 eerst Christians 3 opmerkingen + TSA-tekst checken.
- **#93**: ontwerp in `docs/ONTWERP-93.md`, nog geen code; eerst screenshots naar Christian.
- **#91 PR-strategie**: overleg in Christians agenda zo 13 dec 10:00; daarna `feedback` uitlezen en fase 0 bouwen bij akkoord.
- `wip/relief` (fps), `wip/test-split`, `wip/vindbaar-28nov`, `wip/nop-spike`.

## Eerstvolgende stappen
0. **Volgende sessie (Christian 7 dec): heel NL, epic Procedureel landschap (#18 reliëf, #19 terrein als geometrie, #20 bodemsoorten).** Hij wil glooiende landschappen, bossen, heide en duinen zien. Eerst PR 55 (live 7 dec) afronden als die nog open staat.
1. Sessiestart: eerst open PR's van de ander mergen als ze groen zijn (WERKAFSPRAKEN 13): nu 37, 38, 46 (wachten op develop-merge door Boyd).
2. Zo 13 dec na het PR-overleg: `feedback` uitlezen (ArtifactData), fase 0 bouwen bij akkoord.
3. #93 screenshots naar Christian (ontwerp staat), #92 testpoort zuiniger (akkoord Boyd), #88b campagne (eerst ontwerpnotitie), #80 deel 2, #78 scorebord, #15.
4. AIRAC-wissel 24 dec (#1), daarna opruimronde (#2).

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±35 min, 15 jobs) → zelf mergen bij groen → `release/<datum>` → main.
- Lokaal één e2e-run tegelijk (3 parallel op 4 cores = elke test ±10× trager). 1 SP ≈ 10 M tokens (ccusage).
