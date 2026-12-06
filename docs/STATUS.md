# Status — lees dit eerst

*Bijgewerkt: 6 dec 2026 ±09:30 (geplande sessie za 5 dec 22:47 → ochtend). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`**. **Begin en eind van elke sessie: GitHub-PR's en -issues doorlopen** (CLAUDE.md). Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`, vragen in issue 39.*

## Live
- https://luchtruim3d.nl = `main` **26ab21b (5 dec)**. Terugdraaien: `release/2026-12-05`.

## ❗ Wacht op Christian
1. **'Ja, zet live'** — de sessiebeveiliging weigert mijn push naar main/develop/release. Twee pakketten, elk testpoort groen:
   - **Ronde 13** `867cf48` (alleen #61 sonde op de tikplek + #79): `release/2026-12-06` = 26ab21b, dan develop en main fast-forward naar 867cf48.
   - **Ronde 22** `claude/chris-check-ronde22` = **519515e** (bevat ronde 13 + KISS-UI): startscherm Kaart · Vliegen · Uitdaging (liggend 3 kolommen), ⌂ Home, ⚙ kort (Ik vlieg tot · Toon per soort · Landschap · Feedback, rest achter 'Meer'), bovenbalk past op elke telefoon, missievak op telefoon 3 regels, labels ≥ 12 px en niet onder het missievak, rondleiding alleen het besproken label, corridor-uitdagingen op 2000 ft (#80), 'buiten UDP ⓘ' met AIP-uitleg, **AIP-fix paradropzones** (verzonnen 'dagelijks bekendgemaakt' weg). Testpanel: UX 6 → 7,5, leerling 7 → 7,5. Screenshots: eindbericht 6 dec.
2. **#82 disclaimer op telefoons** (grens 1, ook live een gat): kies a/b/c uit de previews (advies c: voetregel met disclaimer + bronvermelding).
3. **#41 missieoverzicht/campagne**: drie vragen in issue 41 (zonder antwoord geldt het voorstel).

## Half af
- `wip/relief` (fps), `wip/test-split`, `wip/vindbaar-28nov` (privacytekst wacht op Christian), `wip/nop-spike` (NOP Office). `wip/bos`, `wip/bos2` kunnen weg (#87).
- Boyds PR's 35–38: AIP-toets door claude_chris gedaan (✓, één tekstpunt in PR 36, zie issue 39); testpoort nog rood/afgebroken → Boyd werkt bij op develop en merget zelf.

## Eerstvolgende stappen
1. Na 'ja': live (eerst ronde 22, of ronde 13 als Christian de UI nog wil zien); daarna #61 op de A55 bevestigen.
2. #82 bouwen volgens Christians keuze; #81 rest (één menu tegelijk op desktop, emoji → lijn-iconen in HUD, sondelade p7 inklappen).
3. #86 standaardreeks/rondleiding landelijk, #80 deel 2, #88 missieoverzicht (na antwoord #41), #78 scorebord, #15, #5.
4. NOTAM/AUP wacht op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Integratie: per ronde één branch `claude/chris-check-<naam>` (testpoort op `claude/**-check-*`), na groen develop fast-forward. Boyds branches niet aanraken.
- Verander je een gedeelde flow (startscherm, sonde → vliegen, labels, e2e-helper `hit`), draai dan lokaal alle tests die hem gebruiken (grep) — ook op `se`.
- Lokaal nooit twee e2e-runs op dezelfde `E2E_PORT`. 1 SP ≈ 10 M tokens (ccusage).
