# #88b Campagne — ontwerpnotitie (22 dec, claude_chris)

*Aanleiding: Christian 6 dec, "campagne: rondleiding → sneltoetsen → oplopend moeilijk per toestel". Nog niets gebouwd. Werkwijze: `docs/UX-TESTEN.md`. Bouwt op #103 (PR 176).*

## Wat er al is (bestaand element eerst)
| Stap | Bestaat als | Wat ontbreekt |
|---|---|---|
| Rondleiding | tegel op het startscherm | niets onthoudt dat je hem deed; nieuwe bezoeker moet hem zelf kiezen (#23) |
| Knoppen leren | toetsenkaart (desktop), regel bij de start | geen oefening; op telefoon alleen tekst |
| Missies per toestel, oplopend | Mijn missies, poort 4 van 5 ⭐ | volgorde klopt op niveau, niet altijd op leerdoel |
| Daarna | Oefenvluchten (#103) | — |

De campagne is dus geen nieuw scherm, maar **twee regels bovenaan Mijn missies**.

## Voorstel
1. **Regel 0a 'Rondleiding'** en **0b 'Eerste vlucht'** bovenaan de lijst, met een vinkje als je ze gedaan hebt. Geen sterren en geen slot: wie al kan vliegen, slaat ze over.
2. **Eerste vlucht** = 60–90 s zonder luchtruimconflict: bocht links, bocht rechts, hoogte houden, pauze, ▶. Eén opdracht tegelijk in het missievak; de volgende komt als de vorige lukt. De tekst volgt het toestel en de besturing (toetsen, knoppen of kantelen).
3. **Nieuwe bezoeker:** de knop op het startscherm heet 'Begin hier' en opent 0a. Na 0a → 0b → missie 1. Daarmee vervalt #23 als aparte story.
4. **Eén nieuw begrip per missie.** Volgorde per toestel: verboden gebied (P/R) → eronder of erboven (TMA, CTR) → klaring → tijden (UDP, RMZ) → meerdere tegelijk.

## Wat er kan misgaan (testplan)
- Bestaande spelers: hun sterren en open missies blijven; wie al een missie haalde, ziet 0a/0b als 'optioneel' en krijgt geen 'Begin hier'.
- Volgorde wijzigen mag geen gehaalde missie op slot zetten (test: oude localStorage, elke combinatie van gehaalde missies).
- Eerste vlucht werkt op alle vier de schermvormen, met toetsen, knoppen en kantelen. Kantelen → Christian test vóór live.
- Weglopen: elke opdracht heeft 'Sla over'.
- 60 s vliegen zonder melding: startplek kiezen buiten elk gebied, gecontroleerd door de test.

## Vragen voor Christian (één keer)
- 'Eerste vlucht' als echte korte vlucht (voorstel), of alleen een kaartje met uitleg?
- Rondleiding voor nieuwe bezoekers als knop 'Begin hier' (voorstel), of automatisch starten (#23)?

## Schatting
±5 SP: 0a/0b en 'Begin hier' 1, Eerste vlucht 2, volgorde 0,5, tests en testers 1,5.
