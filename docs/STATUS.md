# Status — lees dit eerst

*Bijgewerkt: 6 dec 2026 ±09:30 (geplande sessie za 5 dec 22:47 → ochtend). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`**. **Begin en eind van elke sessie: GitHub-PR's en -issues doorlopen** (CLAUDE.md). Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`, vragen in issue 39.*

## Live
- https://luchtruim3d.nl = `main` **519515e (6 dec, ronde 22)**: sonde op de tikplek (#61), KISS-UI (startscherm, ⌂ Home, ⚙ kort, missievak kort, labels ≥ 12 px), corridor-uitdagingen (#80), AIP-fix paradropzones. Terugdraaien: `release/2026-12-06` (= 26ab21b, 5 dec).

## ❗ Wacht op Christian
1. **#61 bevestigen op de A55**: tik op de kaart → 'sonde ▼' staat op de tikplek.
2. **#82 disclaimer op telefoons** (grens 1): kies a/b/c uit de previews (advies c: voetregel met disclaimer + bronvermelding).
3. **#41 missieoverzicht/campagne**: drie vragen in issue 41 (zonder antwoord geldt het voorstel).

## Half af
- `wip/relief` (fps), `wip/test-split`, `wip/vindbaar-28nov` (privacytekst wacht op Christian), `wip/nop-spike` (NOP Office). `wip/bos`, `wip/bos2` kunnen weg (#87).
- Boyds PR's 35–38: AIP-toets door claude_chris gedaan (✓, één tekstpunt in PR 36, zie issue 39); testpoort nog rood/afgebroken → Boyd werkt bij op develop en merget zelf.

## Eerstvolgende stappen
1. Pages-deploy en develop-run van 519515e nakijken.
2. #82 bouwen volgens Christians keuze; #81 rest (één menu tegelijk op desktop, emoji → lijn-iconen in HUD, sondelade p7 inklappen).
3. #86 standaardreeks/rondleiding landelijk, #80 deel 2, #88 missieoverzicht (na antwoord #41), #78 scorebord, #15, #5.
4. NOTAM/AUP wacht op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Integratie: per ronde één branch `claude/chris-check-<naam>` (testpoort op `claude/**-check-*`), na groen develop fast-forward. Boyds branches niet aanraken.
- Verander je een gedeelde flow (startscherm, sonde → vliegen, labels, e2e-helper `hit`), draai dan lokaal alle tests die hem gebruiken (grep) — ook op `se`.
- Lokaal nooit twee e2e-runs op dezelfde `E2E_PORT`. 1 SP ≈ 10 M tokens (ccusage).
