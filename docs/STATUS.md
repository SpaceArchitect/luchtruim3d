# Status — lees dit eerst

*Bijgewerkt: 6 dec 2026 ±03:00 (sessie za 5 dec 22:47 → nacht). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`**. Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`, coördinatie in issue 26.*

## Live
- https://luchtruim3d.nl = `main` **26ab21b (5 dec)**. Terugdraaien: `release/2026-12-05`.

## ❗ Wacht op Christian (één 'ja' is genoeg)
- **Ronde 13 live zetten** — `claude/chris-check-ronde13` = **867cf48**, testpoort **groen 16/16**. Inhoud: #61 sonde staat zichtbaar op de tikplek ('sonde ▼' op de grond, duwt geen labels weg), #79 stippellijn 3000 ft weg, testfixes (looping/ballon wisselvallig). De sessiebeveiliging weigerde de push naar main/develop/release; nodig: `release/2026-12-06` = 26ab21b, dan develop en main fast-forward naar 867cf48. Daarna #61 op de A55 bevestigen.

## Half af
- **`claude/ux-kiss`** (KISS-UI, #22/#77): startscherm Kaart · Vliegen (toestel = 1 tik) · Uitdaging van vandaag + Rondleiding/Quiz, liggend 3 kolommen (Christians keuze), ⌂ Home, ⚙ kort standaard (4/4 testers; `?menu=lang` = oude lijst), bovenbalk past op elke telefoon (d_header_fits), HUD-tekst ≥ 12 px. Na lokaal groen → check-branch `claude/chris-check-ronde14` → testpoort → Christian screenshots → live.
- `wip/relief` (fps), `wip/test-split`, `wip/vindbaar-28nov` (privacytekst wacht op Christian), `wip/nop-spike` (NOP Office). `wip/bos`, `wip/bos2` kunnen weg.
- Boyds PR's 35–38 (#69, #47, #49b, #71c): testpoort rood op hetzelfde wisselvallige looping-rood dat ronde 12 repareerde → na de merge van develop opnieuw draaien.

## Eerstvolgende stappen
1. Ronde 13 live (na 'ja'); ronde 14 (ux-kiss) door de testpoort en laten zien.
2. #81 rest van het testpanel (missievak korter, sonde-knoppen 44 px, labels 12 px, quiz compact, afkortingen uitleggen).
3. #78 scorebord (na #22), #80 corridor-missies (idee Gemini, getoetst), #15 ballon buiten het zuiden, #5 stotter.
4. NOTAM/AUP wacht op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Integratie: per ronde één branch `claude/chris-check-<naam>` (testpoort op `claude/**-check-*`), na groen develop fast-forward. Boyds branches niet aanraken.
- Verander je een gedeelde flow (sonde → vliegen, startscherm, labels), draai dan lokaal alle tests die hem gebruiken (grep).
- Lokaal nooit twee e2e-runs op dezelfde `E2E_PORT`. 1 SP ≈ 10 M tokens (ccusage).
