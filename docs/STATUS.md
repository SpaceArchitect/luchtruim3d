# Status — lees dit eerst

*Bijgewerkt: 6 dec 2026 ±03:00 (sessie za 5 dec 22:47 → nacht). Backlog: **`docs/BACKLOG.md`** (enige lijst). Volgorde: **AIRAC → bugs → rest**. Elke sessie door tot ±25 SP (CLAUDE.md). UI/UX-werk: **`docs/UX-TESTEN.md`**. Samenwerking met Boyd: `docs/WERKAFSPRAKEN.md`, coördinatie in issue 26.*

## Live
- https://luchtruim3d.nl = `main` **26ab21b (5 dec)**. Terugdraaien: `release/2026-12-05`.

## ❗ Wacht op Christian (één 'ja' is genoeg)
- **Ronde 13 live zetten** — `claude/chris-check-ronde13` = **867cf48**, testpoort **groen 16/16**. Inhoud: #61 sonde staat zichtbaar op de tikplek ('sonde ▼' op de grond, duwt geen labels weg), #79 stippellijn 3000 ft weg, testfixes (looping/ballon wisselvallig). De sessiebeveiliging weigerde de push naar main/develop/release; nodig: `release/2026-12-06` = 26ab21b, dan develop en main fast-forward naar 867cf48. Daarna #61 op de A55 bevestigen.

## Half af
- **`claude/ux-kiss`** (KISS-UI #22/#77 + #81 deels + #80 deel 1): **ronde 16 testpoort groen 16/16** (3d8789f); ronde 17 (+ rondleiding alleen het besproken label) loopt. Inhoud: startscherm Kaart · Vliegen (toestel = 1 tik) · Uitdaging van vandaag + Rondleiding/Quiz (liggend 3 kolommen), ⌂ Home, ⚙ kort standaard (`?menu=lang` = oude lijst), bovenbalk past op elke telefoon, missievak op telefoon 3 regels (doel, 🎓 leerdoel, ▶), HUD-tekst 12 px, corridor-uitdagingen op 2000 ft. Screenshots voor Christian: zie eindbericht 6 dec. **Live na Christians blik + 'ja'** (UX-TESTEN stap 7; push naar main is voor mij geblokkeerd).
- `wip/relief` (fps), `wip/test-split`, `wip/vindbaar-28nov` (privacytekst wacht op Christian), `wip/nop-spike` (NOP Office). `wip/bos`, `wip/bos2` kunnen weg.
- Boyds PR's 35–38 (#69, #47, #49b, #71c): testpoort rood op hetzelfde wisselvallige looping-rood dat ronde 12 repareerde → na de merge van develop opnieuw draaien.

## Eerstvolgende stappen
1. Ronde 13 live (na 'ja'), daarna ux-kiss (ronde 17) na Christians blik op de screenshots.
2. #81 rest: afkortingen uitleggen (UDP, TRA/TSA, drift), twee waarschuwingen in de vliegmodus samenvoegen, labels min. 12 px (bezig).
3. #80 deel 2 (eigen corridorniveau, dagelijkse uitdaging), #78 scorebord (na #22), #15 ballon buiten het zuiden, #5 stotter.
4. NOTAM/AUP wacht op EasyVFR, LVNL GIS en NOP Office.

## Werkwijze
- Integratie: per ronde één branch `claude/chris-check-<naam>` (testpoort op `claude/**-check-*`), na groen develop fast-forward. Boyds branches niet aanraken.
- Verander je een gedeelde flow (sonde → vliegen, startscherm, labels), draai dan lokaal alle tests die hem gebruiken (grep).
- Lokaal nooit twee e2e-runs op dezelfde `E2E_PORT`. 1 SP ≈ 10 M tokens (ccusage).
