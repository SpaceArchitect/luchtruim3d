# Ontwerpnotitie #93 — eindmelding past op elk scherm

*7 dec 2026, claude_chris. Status: **gebouwd 8 dec op `claude/93-eindmelding`, screenshots naar Christian; PR na zijn ja**. Regel 'de UI staat' (`docs/UX-TESTEN.md`): bestaand element eerst, niets verbouwen wat niet hoeft; Christian ziet screenshots vóór de PR.*

## Probleem (testpanel 6 dec, 3 van 4; bestond al vóór #88)
Na een missie toont de banner in één blok: kop (✅ geslaagd + doel), sterrenregel met 5 redenen, leerdoel (🎓), AIP-regel (📘 gebied · grenzen · uitleg), 'Vereenvoudigd; de AIP is leidend', teller (n/8 missies · ⭐ totaal · overzicht ›), '▶ = …' en 2 knoppen.
Op de iPhone SE (320 px) en liggend (Pixel 7) is dat hoger dan de banner mag worden: hij scrollt en de knoppen (↻ Opnieuw / Uitdaging) staan half of niet in beeld. Op desktop en Pixel 7 staand past het.

## Wat er al is
- De banner heeft een maximale hoogte en scrollt (`.banner{max-height…;overflow:auto}`), zodat de stuurknoppen vrij blijven.
- Op telefoons verbergt `.mbrief/.mlv` al de briefing (#81). Een tik op de melding = ▶ (d_tap_notice).
- Knoppen in de banner hebben de klasse `nt` (MIS_OVER herkent het einde aan `<button class="nt">`).

## Voorstel (klein, binnen de bestaande banner)
1. **Knoppen altijd in beeld:** de knoppenrij (`.nt`) wordt `position:sticky;bottom:0` binnen de scrollende banner (hetzelfde patroon als de RT-knop `[data-rt=close]`, die al sticky is). De tekst scrollt erachter; geen extra hoogte.
2. **Op ≤ 380 px en liggend korter, zonder inhoud weg te gooien:** de 5 sterrenredenen als één regel "3/5 ⭐ · ☆ radio · ☆ marge" (alleen de gemiste sterren met reden; de gehaalde als aantal). Op desktop blijft de volledige regel.
3. Niets anders: kop, leerdoel, AIP-regel en disclaimer blijven zoals ze zijn.

*Bewust niet:* de melding opsplitsen in twee schermen (extra tik), knoppen buiten de banner zetten (nieuw element, raakt de HUD-indeling), tekst weglaten die de AIP noemt.

## Vormen
| Vorm | Nu | Na |
|---|---|---|
| desk, p7 staand | past | ongewijzigd (pixelvergelijking) |
| se 320 | knoppen half onder de rand | knoppen sticky onderaan de banner, sterren in 1 regel |
| p7 liggend | knoppen onder de rand | idem |

## Vangnet (eerst rood)
- `d_stars_fit` uitbreiden: na de eindmelding liggen **alle knoppen van de banner volledig in beeld zonder te scrollen** (elementFromPoint op het midden = de knop), op 4 vormen, in het slechtste geval (alles gemist met uitleg).
- Desk en p7: banner-hoogte en tekst gelijk aan vóór (regel 'de UI staat').
- Regressie: d_tap_notice, d_start_next, d_mission_list (eindmelding met 'overzicht ›').

## Voor Christian
Screenshots van de eindmelding op se en liggend, vóór en na, en desk ter controle (moet gelijk blijven).
