# Status — lees dit eerst

*Bijgewerkt: 24 dec 2026 (ochtend). Backlog: `docs/BACKLOG.md`. Voor Christian: `docs/OVERZICHT.md`. Volgorde: AIRAC → bugs → rest. Elke sessie ±25 SP. UI/UX: `docs/UX-TESTEN.md`. Eindcontrole: `python tools/eindcontrole.py`.*

## Live
- **main 77f089e (24 dec, PR 205)**: Efteling (#117), leerdoel uit de route (#40), AIRAC 13-2026 (#1), EAUP op plandag (#12). Terug: `release/2026-12-24`.

## Onderweg
- **PR van `claude/nifty-hopper-5vsr9e`** → develop: de AIP-verschillen (#165), randen (#98) en opruimronde (#2) uit PR 206, los van de campagne, zodat ze niet hoeven te wachten.
- **PR 206** (`claude/nifty-hopper-4ei8ht`): 'Begin hier' en Eerste vlucht (#88b), zijwindmissies (#44). Wacht op Christians blik en akkoord Boyd (7b: motormissies in LOGIC_ONLY). Daarna `develop` erin mergen.
- **PR 186 (Boyd, #24)**: kan nu; `tools/airac_diff.py --datum 2026-12-24` geeft 0 gewijzigde grenzen.

## ❗ Wacht op Christian
- **Preview PR 206**: Begin hier → Eerste vlucht, en de zijwindmissies.
- **Efteling**: blikvangers groter of niet (#164).
- **Op de A55 (live)**: bomen bij ×30 (#158) en de doelcirkel bij Reusel (#159).
- Antwoord van Tim over de kaartlink (#139) · werkblokkade luchtruim3d.nl · NOP-mail · BrowserStack feb 2027.

## Nu bezig (claude_chris)
- #1 (nacontrole), #165, #156.

## Eerstvolgende stappen
1. PR 206 → live. 2. PR 186. 3. #164. 4. #156. 5. #81.

## Werkwijze
- Werkbranch → PR naar develop (testpoort ±60–90 min) → mergen bij groen → `release/<datum>` → PR develop→main (geen tweede testronde, #147).
- Bundel pushes. 1 SP ≈ 10 M tokens. Alles wat 'geldt nu niet' zegt: eerst een losse review.
