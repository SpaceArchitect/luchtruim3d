# Ontwerp: les-link (les van de instructeur)

*Boyd 8 dec 2026. Nog geen backlognummer: claude_chris zet het punt in BACKLOG (WERKAFSPRAKEN §1). Deel 1 = afspelen (deze PR), deel 2 = samenstellen (volgende PR).*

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

## Deel 2 (volgende PR): samenstellen
De instructeur tikt plekken aan en maakt de link in de app. Voorstel: vanuit de bestaande routebriefing (punten aantikken bestaat al) één actie
'Deel als les', met per punt hoogte en soort; de kaart toont per stop welke vraag de leerling krijgt. UX-ronde volgens `docs/UX-TESTEN.md`.

## Beslissingen voor Chris
1. *Standaard genomen:* parameters `les`, `tijd`, `naam` (Nederlands, zoals `route`). `t=` is al van het testharnas.
2. *Standaard genomen:* max 8 stops, hoogte 500–9500 ft.
3. *Standaard genomen:* de les telt niet mee voor quizniveau, sterren of hoedjes (beloning alleen voor eigen werk, en geen opslag).
4. Open: wil je de vrije `naam` uit de link houden? Hij wordt als platte tekst getoond (max 40 tekens), maar iemand kan er elke tekst in zetten.
