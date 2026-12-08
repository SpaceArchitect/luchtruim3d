# Ontwerp: les-link (les van de instructeur)

*Boyd 8 dec 2026. Nog geen backlognummer: claude_chris zet het punt in BACKLOG (WERKAFSPRAKEN §1). Deel 1 = afspelen, deel 2 = les maken in de app.*

## Waarom
De app heeft kaart, vliegen, quiz en routebriefing, maar alle inhoud komt van ons. Een leerling moet vooral het luchtruim rond zijn **eigen veld** snappen,
met de lokale instinkers die zijn instructeur kent. `docs/PR-STRATEGIE.md` zegt: "oefenmiddel naast instructie, gebruikt dóór instructeurs". Met een les-link
zet een instructeur de app naar zijn eigen les: 1–8 stops, elk een plek, een hoogte en een soort vraag. Noordster: de leerling ziet het conflict op de plek
waar hij zelf gaat vliegen.

## Wat het is (deel 1)
Een link opent de bestaande quizkaart ("Waar ben ik?") met de stops uit de link in plaats van 10 willekeurige plekken.

`?les=lon,lat,hoogte_ft,soort;…&tijd=<dag>-<uumm>[h]&naam=<titel>`

| Deel | Betekenis |
|---|---|
| `soort` | `w` welk luchtruim · `k` klaring nodig · `p` hoe hoog zonder klaring · `r` wat regelen (RMZ/TMZ/TRA) |
| `hoogte_ft` | 500–9500 ft, op 100 ft afgerond; ontbreekt → 2000 ft |
| `tijd` | optioneel; dag 0 (zo) – 6 (za), lokale tijd, `h` = feestdag. Bv. `2-1000` = di 10:00. Zonder `tijd`: nu |
| `naam` | optioneel, max 40 tekens, alleen platte tekst |

Voorbeeld: `?les=5.7069,51.6564,1500,k;5.3914,51.4501,1500,w&tijd=6-1400&naam=Volkel%20in%20het%20weekend`

- **Geen tweede waarheid.** De link bevat alleen plekken en soorten, nooit antwoorden. Vraag, afleiders en goed antwoord komen uit `qzAsk`, dezelfde code
  als de quiz, en dus uit de sondefuncties (`featsAt`/`applies`/`governing`/`freeStop`). Een instructeur kan geen fout antwoord in een link zetten.
- **Tijd is leerstof.** Dezelfde plek geeft di 10:00 een ander antwoord dan za 14:00 (CTR dicht → RMZ). De tijd uit de link geldt alleen tijdens de les.
- **Geen server, niets opgeslagen.** Alles zit in de URL; de les schrijft niets in localStorage en raakt quizniveau en -score niet.
- **Soort hier niet te stellen** (bv. te weinig afleiders, of 'wat regelen' waar klaring nodig is) → 'klaring nodig?', dat kan overal.
- **Uitslag:** `x van n goed` plus per stop goed/fout met plek en soort; bij fout het goede antwoord. 'Nog een keer' en 'Klaar'.

## Waar past het in de flow, welke schermen raakt het
- Ingang = de link. **Geen nieuwe knop** op start, bovenbalk, ⚙ of sonde (less is more, #99). Koude start loopt zoals de routebriefing-link:
  laadscherm → kaart → les.
- Hergebruikt de quizkaart ongewijzigd; alleen de titel ("Les: …"), de kopregel ("Les · vraag 2/5 · …") en de uitslag verschillen.
- Eén menu tegelijk: een ander menu openen stopt de les en zet tijd, titel en luchtruim terug.
- 4 vormen: zelfde kaart als de quiz (≤ 46% hoog tijdens de vragen, zoals nu); de uitslag mag tot 70% (eindkaart, scrollt vanaf 6+ stops op liggend).
- WCAG: 1.4.1 goed/fout ook als tekst (✓ goed / ✗ fout), 2.5.8 knoppen ≥ 44 px (test), 4.1.2 dialoog heet 'Les' zolang de les loopt.

## Testplan (klassen bugs → `d_les` in tools/e2e.py)
| Klasse | Vangnet |
|---|---|
| Tweede waarheid: les zegt iets anders dan de sonde | per stop eigen berekening in de test (niet via de lescode) vs. het goede antwoord |
| Kapotte of vijandige link (buitenland, onzin, > 8 stops, HTML/script in de naam, onleesbare tijd) | nette melding of overslaan; geen element uit de link in de DOM; geen JS-fout |
| Toestand lekt (tijd, verborgen luchtruim, titel, quizscore, 3D-stip) | na stoppen/menu alles zoals ervoor; localStorage ongewijzigd; één stip in de scène; gewone quiz daarna gewoon |
| Modus-overgang: koude start via de link | test opent de link als nieuwe pagina (laadscherm + welkom) |
| Schermvorm | kaart binnen beeld, knoppen ≥ 44 px, stip tussen bovenbalk en kaart, op 4 vormen |
| Niet reproduceerbaar tussen leerlingen | zelfde link → zelfde antwoordvolgorde |
| Tijd uit de link werkt niet | Volkel CTR 1500 ft: di 10:00 'klaring', za 14:00 'vrij' |

## Deel 2: les maken in de app
De instructeur maakt de les zonder zelf een link te typen.

- **Ingang:** ⚙ → Meer instellingen → "Les maken (voor instructeurs)", onder de quiz. Geen knop op start, bovenbalk of sonde. Eén knop erbij in een
  zelden geopend deel van het menu; een leerling komt er niet langs.
- **Stap 1, plekken:** tik op de kaart (max 8). Elke plek krijgt een genummerde stip. Per plek: soort vraag (keuzelijst) en hoogte (− / +, 500–9500 ft;
  niet bij 'hoe hoog'). Een nieuwe plek neemt hoogte en soort van de vorige over.
- **Voorbeeld:** de lesmaker toont per plek wat de leerling te zien krijgt en wat het goede antwoord is op het gekozen tijdstip, uit dezelfde `qzAsk`.
  De instructeur ziet dus vooraf wat de sonde zegt, en ook wanneer een vraag op die plek niet kan (dan staat erbij welke vraag de leerling krijgt).
- **Stap 2, delen:** naam (mag leeg), vinkje 'vaste tijd' (de tijd van de klok linksboven; het tijdmenu mag open naast de lesmaker), 'Link kopiëren'.
  'Proberen' start de les zoals de leerling hem krijgt.
- **Niets opgeslagen:** de les staat alleen in het geheugen tot de pagina sluit; opnieuw 'Les maken' openen toont hem weer.

### Schermvormen
- Desktop en staande telefoon: kaart onderaan, ≤ 36% van de hoogte; twee stappen (plekken / delen) in plaats van één lange kaart.
- Kleine iPhone (568 px hoog): tot 60% van de hoogte; alle knoppen zonder scrollen bereikbaar.
- Liggende telefoon: lesmaker links (≤ 47% breed), de rechterhelft van de kaart blijft vrij om te tikken; de camera zet de gekozen plek in dat vrije deel.
- Stippen zijn DOM-chips boven de luchtruimlabels: een stip in WebGL verdween achter de labels, juist op de drukke plekken waar een les over gaat.

### WCAG 2.2 AA (geraakte criteria)
1.4.1 gekozen plek = kleur + groter + witte rand + cijfer, chips met `aria-pressed` · 1.4.3 wit op #0b3a6e (11,4:1), #1c2024 op #f0b400 (8,8:1),
wit op #d55e00 (3,9:1; cijfer 19 px vet = grote tekst, eis 3:1) · 2.5.8 alle tikdoelen ≥ 44 px (test) · 3.3.2 velden hebben een label
(`aria-label`) · 4.1.2 dialoog 'Les maken', meldingen `role=status` · 2.1.1 alles behalve het aantikken van de kaart werkt met het toetsenbord
(**bekende beperking:** een plek kiezen kan alleen met muis of vinger, zoals bij de sonde en de routebriefing).

### Testplan deel 2 (`d_les_maken`)
| Klasse | Vangnet |
|---|---|
| Maker toont iets anders dan de leerling krijgt | link → `lesParse` geeft dezelfde plekken, hoogtes, soorten, tijd en naam; voorbeeld = eigen sondeberekening = antwoord in de les |
| Grenzen | max 8 plekken met melding, buiten Nederland geweigerd, hoogteknoppen stoppen op 500 en 9500 ft |
| Eén menu en toestand | ⚙ sluit de maker en haalt stippen en palen weg; tijdmenu mag erbij en ververst het voorbeeld; geen localStorage |
| Schermvorm | binnen beeld, geen scroll, hoogte per vorm, tikdoelen ≥ 44 px, gekozen stip zichtbaar naast of boven de maker en boven de labels |
| Vijandige naam | geen opmaak in de DOM, platte tekst in de link |

## Beslissingen voor Chris
1. *Standaard genomen:* parameters `les`, `tijd`, `naam` (Nederlands, zoals `route`). `t=` is al van het testharnas.
2. *Standaard genomen:* max 8 stops, hoogte 500–9500 ft.
3. *Standaard genomen:* de les telt niet mee voor quizniveau, sterren of hoedjes (beloning alleen voor eigen werk, en geen opslag).
4. Open: wil je de vrije `naam` uit de link houden? Hij wordt als platte tekst getoond (max 40 tekens), maar iemand kan er elke tekst in zetten.
5. *Standaard genomen (deel 2):* ingang onder ⚙ → Meer instellingen. Liever alleen via een link (bv. `?les=maak`) en geen knop? Zeg het.
6. **Open (deel 2):** UX-ronde volgens `docs/UX-TESTEN.md` met testpanel is nog niet gedaan; screenshots op 4 vormen staan in de PR-thread bij Boyd.
