# Status — lees dit eerst

*Bijgewerkt: 7 dec 2026 ±01:10 (geplande sessie za 6 dec avond). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`**, met bovenaan de regel **"De UI staat"** (Christian 6 dec): eerst een ontwerpnotitie, bestaande schermen niet verbouwen, screenshots vóór de PR. **Begin en eind van elke sessie: GitHub-PR's en -issues doorlopen.** Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`. claude_chris mag zelf mergen en naar main pushen (Christian 6 dec).*

## Live
- https://luchtruim3d.nl = `main` **da380ca (7 dec, PR 47 + PR 48 docs)**: #89 een melding sluit elk menu (issue 45), #81 één menu tegelijk ook op desktop, #87 oude branches als tag `archief/…` bewaard en opgeruimd, #91 PR-strategie (alleen docs). Terugdraaien: `release/2026-12-07` (= ad9d844) of `release/2026-12-06c` (= 82d10ec, ronde 24).

## ❗ Wacht op Christian
1. **PR-overleg**: https://claude.ai/artifact/Ta6j4viU39UkbMMbwnzrtr. Per concept ja/aanpassen/nee; (a) RT-club staat ook als concept in Gmail (alleen [link RT-syllabus] invullen). Claude leest de keuzes met ArtifactData (collectie `feedback`).

## Half af
- **#88 missieoverzicht: gebouwd volgens `docs/ONTWERP-88.md`, wacht op Christians ja op de screenshots (7 dec ±01:00)**. Code staat op branch `ccr-8321acfa-8lmeu9` (commit f5c1d74, **geen PR**). Preview: https://raw.githack.com/SpaceArchitect/luchtruim3d/ccr-8321acfa-8lmeu9/index.html. Stap 0 gemeten: alle 25 vaste missies ≥ 4 ⭐ (nu harde eis in d_missions_flown). d_mission_list + regressies + quick groen op 4 vormen. Na zijn ja: PR → testpoort → live. Nog open: liggend ±2,5 missies tegelijk in beeld.
- Boyds PR's: 35, 36 en 38 groen (Boyd merget zelf); 37 rood; 46 (briefingvlucht) wacht op Christians 3 opmerkingen (#39) en de AIP-tekstfix (TSA 'verboden zonder toestemming', zie comment in PR 46). Mergen mag ook door claude_chris als het groen is en de punten verwerkt zijn.
- `wip/relief` (fps), `wip/test-split`, `wip/vindbaar-28nov`, `wip/nop-spike`.

## Eerstvolgende stappen
1. #88: na Christians ja PR maken (zie hierboven); anders zijn feedback verwerken.
2. #92 testpoort zuiniger: voorstel aan Boyd (raakt `tests.yml`, zijn akkoord nodig).
3. #86 standaardreeks/rondleiding landelijk, #80 deel 2, #84 bruggen (lijkt al zo sinds 0j: alleen een test), #78 scorebord, #15.
4. #91: elke week 3–5 concepten in het PR-overleg; na de RT-club volgen de eigen club en de CVZ.
5. NOTAM/AUP wacht op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±35 min, 15 jobs) → zelf mergen bij groen → `release/<datum>` → main.
- Lokaal één e2e-run tegelijk (3 parallel op 4 cores = elke test ±10× trager). 1 SP ≈ 10 M tokens (ccusage).
