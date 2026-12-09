# #103 Soorten en volgorde van missies — ontwerpnotitie (9 dec, claude_chris)

*Aanleiding (Christian 8 dec, A55, `docs/screens/103-mijn-missies-8dec.jpg`): vaste missies, gegenereerde ('Uitdaging 1, 2' als nr 9, 10) en 'Uitdaging van vandaag' lopen door elkaar; 'Uitdaging' betekent twee dingen; wat 'Volgende' opent is niet te volgen.*
*Nog niets gebouwd. Werkwijze `docs/UX-TESTEN.md`: eerst bestaand element, varianten in de app, testers, dan Christian.*

## Wat er nu is
| Soort | Waar | Naam nu | Aantal |
|---|---|---|---|
| Vaste missie, één leerdoel | Mijn missies, 1–9 per toestel | titel (bv. 'Verboden terrein') | 8–9 per toestel |
| Gegenereerd, oneindig, oplopend | Mijn missies, ná de vaste (nr 9, 10, …) | 'Uitdaging N' | ∞ (open na 4/5 ⭐) |
| Dagelijks, voor iedereen gelijk | startscherm | '📅 Uitdaging van vandaag' | 1 per dag |

## Voorstel (één naam per soort, één zichtbare volgorde)
1. **Missies** = de vaste reeks met leerdoel (blijft zoals hij is, genummerd 1–9).
2. **Oefenvluchten** = de gegenereerde: eigen kopje ónder de missies in 'Mijn missies' ('Daarna: oefenvluchten, steeds moeilijker'), eigen nummering ('Oefenvlucht 1, 2, …'), pas zichtbaar als alle missies van dat toestel ≥ 4 ⭐ hebben. Geen doorlopend nummer 9, 10 meer.
3. **Dagopdracht** = de dagelijkse; alleen op het startscherm, niet in 'Mijn missies'. Het woord 'Uitdaging' verdwijnt helemaal.
4. **'Volgende'** opent altijd de eerste regel in de lijst die nog geen 4 ⭐ heeft; die regel heeft het blauwe kader (zoals nu) en dezelfde tekst staat op de knop in de eindmelding ('Volgende: <titel>').

## Wat er kan misgaan (testplan)
- Voortgang van spelers met 'gen-…'-sterren: id's blijven gelijk, alleen de naam verandert → geen verlies (test: oude localStorage laden, sterren blijven).
- Volgorde: d_mission_order uitbreiden: 'Volgende' = eerste regel zonder 4 ⭐, ook na een mislukte oefenvlucht.
- Schermvorm: kopje 'Oefenvluchten' past op 320 px; lijst ≤ ⅓ blijft (venster).

## Vragen voor Christian (één keer, ja/nee)
- Namen **Missies · Oefenvluchten · Dagopdracht** goed?
