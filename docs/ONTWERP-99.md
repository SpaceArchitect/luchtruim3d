# #99 ⚙-menu opschonen — ontwerpnotitie (9 dec, claude_chris)

*Opdracht (Christian 7 + 8 dec): elke instelling één keer, dubbele en nutteloze knoppen weg, 'Toon tot' en 'Ik vlieg tot'-keuzelijsten weg (besluit), 'Les maken' vindbaar. Christian ziet vóór/na-screenshots vóór live.*
*Inventaris: `docs/KNOPPEN-99.md`. Werkwijze: `docs/UX-TESTEN.md`. Variant achter `?menu=schoon`; zonder parameter verandert er niets.*

## Wat er verandert (alleen het ⚙-paneel; geen ander scherm)
| Nu | Schoon | Waarom |
|---|---|---|
| 'Toon' (Alles · CTR/TMA · Gevaren · RMZ/TMZ) bovenin **en** 10 Lagen-vinkjes onderaan Meer | één kop **Luchtruim**: de snelle keuze, met daaronder 'Per soort aan/uit' (uitklap) | zelfde instelling op één plek; CLAUDE.md: elke groep kan uit |
| Landschap Rustig/Rijk **en** vinkjes Landschap 3D, Herkenningspunten, Toeristenmodus, Hoogspanning | kop **Landschap** met alleen de 4 vinkjes | Rustig/Rijk zette 2 van die vinkjes: dubbel |
| 'Ik vlieg tot' als knoppen bovenin **en** als keuzelijst onderin | alleen de knoppen | besluit Christian 8 dec |
| 'Toon tot' (FL065/FL100/FL195) | weg, vaste standaard FL100 | besluit Christian 8 dec |
| 💬 Feedback bovenin **en** onderin | één keer, onder 'Over' | dubbel |
| 'Ander toestel kiezen' in ⚙ | weg | ⌂ Home en het toesteltje in de HUD doen hetzelfde |
| Grote letters + Hoog contrast (Hulpmiddelen) **en** 'Grote letters en hoog contrast' (telefoon) **en** Aa | breed: alleen Aa · smal (geen Aa): kop **Lezen** met de 2 vinkjes | per scherm één weg. **Besluit Christian 9 dec: Aa blijft zoals het is.** |
| Rondleiding, Waar ben ik?, Les maken als lange knoppen onderaan Meer | kop **Leren**: drie knoppen naast elkaar, zichtbaar zonder uitklappen | 'Les maken' was niet te vinden |

Blijft onder 'Meer instellingen': camera (Schuin/Boven/Zij: alternatief voor slepen, WCAG 2.5.7), overdrijving, Hoogteband, Minikaartje, Hoedjes, Relaxmodus, Voortgang, Over.

## Wat kan misgaan (testplan)
- **Toestand lekt** (verborgen keuzelijst blijft de bron voor 'Ik vlieg tot'): knoppen zetten de lijst, herladen → zelfde stand. Vangnet: bestaande d_band/d_show_segment draaien ook met `?menu=schoon`.
- **Schermvorm**: kop 'Lezen' alleen waar Aa ontbreekt (≤ 480 px); knoppen ≥ 44 px; drie leerknoppen passen op 320 px zonder afbreken van woorden. Vangnet: galerij 4 vormen + d_menu_schoon (telt bedieningselementen: mag niet stijgen t.o.v. het huidige menu).
- **Één menu tegelijk / UI ≤ ⅓**: het paneel blijft hetzelfde element, zelfde maten.

## WCAG 2.2 AA (geraakte criteria)
- 1.4.4 / 1.4.10 tekst vergroten en herschikken: Grote letters blijft bereikbaar (Aa breed, vinkje smal). 1.4.3 contrast: geen nieuwe kleuren.
- 2.5.7 slepen: camera-knoppen blijven (onder Meer). 2.5.8 doelgrootte: alle knoppen ≥ 44 px (zelfde stijl als nu).
- 3.2.3 consistente navigatie: zelfde ⚙-knop, zelfde volgorde in kaart en vliegen (Vliegen-blok alleen tijdens het vliegen, zoals nu).

## Meting contrast (#98, 9 dec)
Automatisch (Playwright, desk + Pixel 7; start, kaart, ⚙, vliegen): geen tekst onder 4,5:1 (groot ≥ 3:1) gevonden. Achtergrond = eerste ondoorzichtige ouder; tekst direct over het 3D-beeld (labels) is zo niet te meten.
