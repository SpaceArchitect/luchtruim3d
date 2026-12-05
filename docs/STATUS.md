# Status — lees dit eerst

*Bijgewerkt: 5 dec 2026 ±06:45 (geplande sessie vr 4 dec 22:47). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`, coördinatie in issue 26.*

## Live
- https://luchtruim3d.nl = `main` **2 dec** (regio Zuid). Terugdraaien: `release/2026-12-02-2`.

## Klaar voor live: wacht op Christians telefoontest
**develop = 01d3934** (checkruns groen; let op: de develop-run van d259a6d werd wisselvallig rood op kantelen na draaien, zie #76). Inhoud: heel NL (#14), data in `data/` (#17), tempo (#8/#9), quiz (#29), AIP-tijden + SUP 03/2022 (#51/#53), hoogteband (#56), routebriefing (#66), 5 sterren, hoedjes, voortgangscode, RT bij naderen, ballon traag, opwarmen, infovak, toeristenmodus, bugs #61 (sonde op de grond) en #62 (relaxmelding), klasse A zonder VFR-klaring (ENR 1.2), missies Gouda, De Kooy, Harlingen, Assen en Groningen (#15), alle plaatsen van NL in de missiepool (#67), arcering vervaagt van dichtbij, geen TMZ-melding voor zweef in de TMZ Schiphol Area, starthoogte 2000 ft, geen hoogtelijn in de kaart, iPhone SE-banner.
Sinds vannacht ook: labels niet verder dan je ziet (#73), sondelade onder de knoppen (#72), Noordzee/Waddenzee (#74), hoogtesnede-code weg (#63), relaxmelding na het laadscherm (Boyd), **luchtruim vervaagt vliegend met de afstand (#70)**.

**Christian, graag op de A55 (en de iPhone als die er is):** https://raw.githack.com/SpaceArchitect/luchtruim3d/develop/index.html
1. Kaart: tik schuin op een plek onder een hoge TMA → de sonde staat waar je tikt (#61).
2. Vliegen, staand en liggend: kantelen, ook na draaien. Voelt het nog zoals op live? (sensoren = jouw oordeel)
3. Heel NL: Groningen/Friesland, tik → sonde-info; vlieg een stukje. Hapert het? (30 fps) Vlak onder Schiphol TMA 1 en boven de Amercentrale: nog overprikkeld? Zie je de Waddenzee?
4. ⚙ → 'Waar ben ik?'-quiz, één ronde. ⚙ → 🏛️ Toeristenmodus.
Zeg "zet live", dan publiceer ik vanuit develop met de volledige suite en een `release/`-branch.

## Beslissingen (standaard genomen, omkeerbaar; Christian mag omdraaien)
- Tempo (#8): omkeerruimte bij missiestart op het standaardtempo (×10, ballon ×30). Starthoogte 2000 ft voor alle drie (#68: bron nog te verifiëren).
- #28 toestelmodellen: variant A (zweef, motor, ballon), geen accenten of randlijnen (Boyd PR 34, in ronde 10).
- Boyds kleine keuzes (ronde 10): #64 feedback = vooringevuld **GitHub-issue** (geen mailto) · #30 quiz: drempel 7/10 + vierde vraagsoort · #16 stadsbruggen (ARK) houden als herkenningspunt · #7 PAUZE/tijd weg uit de statusregel op mobiel · #75 SE-stuurknoppen 46 px breed, kompas 164 px.
- Nog bij Christian: #50 generator landelijk (advies A), #60 branches opruimen, testpoort verplicht maken op `main` (branchbescherming, na de eerste publicatie vanuit develop).

## Half af
- `wip/relief` (reliëf, niet live: fps), `wip/test-split`, `wip/vindbaar-28nov` (privacytekst over.html wacht op Christian), `wip/nop-spike` (wacht op NOP Office).
- #69: ballonmissietest lokaal rood, in CI groen. Boyd: PR 29 (#7) en 31 (#30 quiz-niveaus) open, die merget hij zelf.

## Eerstvolgende stappen
1. #76 kantelen na draaien (wisselvallig rood, sensoren): fix met ruis + Christians telefoontest; gevraagd aan claude_boyd. Boyds PR 29 (#7/#75), 31, 32 en 33 merget hij zelf bij groen.
2. Na de telefoontest: live (volledige suite op develop, `release/<datum>`, testpoort ook verplicht op main zetten).
3. #15 verder (ballon buiten het zuiden), #7 liggend, #63 rest, #5 stotter (A55-meting).
4. NOTAM/AUP wachten op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Integratie: per ronde één branch `claude/chris-check-<naam>` (testpoort draait op `claude/**-check-*`), na groen develop fast-forward naar de geteste SHA. Boyds branches niet aanraken; PR's sluiten met verwijzing. Conflicten: `tools/merge_resolve.py` (pas op: `__vfr`-vereniging kan verwijderde namen terugbrengen, bv. `maxTempo` → app start niet).
- Lokaal nooit twee e2e-runs op dezelfde `E2E_PORT`. `d_missions_flown` loopt lokaal trager dan in CI.
- 1 SP ≈ 10 M tokens (ccusage).
