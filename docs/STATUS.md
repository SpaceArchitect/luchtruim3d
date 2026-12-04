# Status — lees dit eerst

*Bijgewerkt: 5 dec 2026 ±00:30 (geplande sessie vr 4 dec 22:47). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`, coördinatie in issue 26.*

## Live
- https://luchtruim3d.nl = `main` **2 dec** (regio Zuid). Terugdraaien: `release/2026-12-02-2`.

## Klaar voor live: wacht op Christians telefoontest
**develop** (225a073, testpoort groen op 4 vormen incl. WebKit): heel NL (#14), data in `data/` (#17), tempo (#8/#9), quiz (#29), AIP-tijden + SUP 03/2022 (#51/#53), hoogteband (#56), routebriefing (#66), 5 sterren, hoedjes, voortgangscode, RT bij naderen, ballon traag, opwarmen, infovak, en de bugs #61 (sonde op de grond) en #62 (relaxmelding).
**Ronde 4** (`claude/chris-check-ronde4`, testpoort loopt; groen → develop): toeristenmodus (Christian: merge), klasse A = geen VFR-klaring (AIP ENR 1.2), missies Gouda en De Kooy (#15), starthoogte vanaf de sonde 2000 ft, iPhone SE-banner (PR 28).

**Ronde 5** (`claude/chris-check-ronde5` = ronde 4 + meer, testpoort loopt; preview: https://raw.githack.com/SpaceArchitect/luchtruim3d/claude/chris-check-ronde5/index.html): alle plaatsen van NL in de missiepool (#67), missies Harlingen, Assen en Groningen (#15), rust in beeld (arcering vervaagt van dichtbij, geen TMZ-melding voor zweef bij Schiphol), vrije vlucht op 2000 ft, geen hoogtelijn in de kaart, missievolgorde hersteld. Ronde 4 zelf wordt niet apart gemerged.

**Christian, graag op de A55 (en de iPhone als die er is):** https://raw.githack.com/SpaceArchitect/luchtruim3d/develop/index.html
1. Kaart: tik schuin op een plek onder een hoge TMA → de sonde staat waar je tikt (#61).
2. Vliegen, staand en liggend: kantelen, ook na draaien. Voelt het nog zoals op live? (sensoren = jouw oordeel)
3. Heel NL: zoom naar Groningen/Friesland, tik → sonde-info; vlieg een stukje. Hapert het? (30 fps)
4. ⚙ → 'Waar ben ik?'-quiz, één ronde. ⚙ → 🏛️ Toeristenmodus (na ronde 4).
Zeg "zet live", dan publiceer ik vanuit develop met de volledige suite en een `release/`-branch.

## Beslissingen (standaard genomen, omkeerbaar)
- Tempo (#8): omkeerruimte bij missiestart op het **standaardtempo** (×10, ballon ×30), niet op het hoogste (missies worden anders erg lang). *Standaard genomen.*
- Starthoogte vanaf de sonde: **2000 ft** voor alle drie (Christian 5 dec). Bron nog te verifiëren (#68).
- #28 modellen: zweef A + motor A, richting herkenbare types; ballon gladder (Christian). Boyd bouwt.
- Nog bij Christian: #50 generator landelijk (advies A), #60 branches opruimen, de 4 vragen van de UX-mock (#21).

## Half af
- `wip/relief` (reliëf, niet live: fps), `wip/test-split`, `wip/vindbaar-28nov` (privacytekst over.html wacht op Christian), `wip/nop-spike` (wacht op NOP Office).
- #63 rest: dode hoogtesnede-code (SLICE) weg. #69: ballonmissietest lokaal rood, in CI groen.

## Eerstvolgende stappen
1. Ronde 5 groen → develop (fast-forward naar de geteste commit). Rood: repareren, niet mergen.
2. Na de telefoontest: live (volledige suite op develop, `release/<datum>`, testpoort ook verplicht op main zetten).
3. #15 verder (ballon buiten het zuiden), #7 liggend, #63 rest, #5 stotter (A55-meting).
4. NOTAM/AUP wachten op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Integratie: per ronde één branch `claude/chris-check-<naam>` (testpoort draait op `claude/**-check-*`), na groen develop fast-forward naar de geteste SHA. Boyds branches niet aanraken; PR's sluiten met verwijzing. Conflicten: `tools/merge_resolve.py` (pas op: `__vfr`-vereniging kan verwijderde namen terugbrengen, bv. `maxTempo` → app start niet).
- Lokaal nooit twee e2e-runs op dezelfde `E2E_PORT`. `d_missions_flown` loopt lokaal trager dan in CI.
- 1 SP ≈ 10 M tokens (ccusage).
