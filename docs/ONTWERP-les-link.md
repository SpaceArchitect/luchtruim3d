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
- **Uitslag:** `x van n goed` plus per stop goed/fout met plek en soort; bij fout het goede antwoord. 'Opnieuw', 'Deel uitslag' en 'Klaar'.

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
  'Test de les' start de les zoals de leerling hem krijgt.
- **Bewaren:** elke les bewaart zichzelf, alleen op het eigen apparaat (deel 3, #104).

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
| Eén menu en toestand | ⚙ sluit de maker en haalt stippen en palen weg; tijdmenu mag erbij en ververst het voorbeeld |
| Schermvorm | binnen beeld, geen scroll, hoogte per vorm, tikdoelen ≥ 44 px, gekozen stip zichtbaar naast of boven de maker en boven de labels |
| Vijandige naam | geen opmaak in de DOM, platte tekst in de link |

## Deel 3: eigen lessen terugzien en aanpassen (#104, Christian 8 dec, gebouwd 22 dec)
- **Mijn lessen.** Heb je al een les gemaakt, dan begint de lesmaker met de lijst: tik op de kaart voor een nieuwe les, of open er een. Geen knop 'Bewaar' en geen knop 'Nieuwe les':
  een les bewaart zichzelf bij elke wijziging. 'Wis' is terug te zetten. Vanuit Delen ga je met 'Mijn lessen' terug naar de lijst.
- **Aanpassen.** Op elke les-link, ook die van een ander: naast 'Stop' bij de eerste vraag en in de uitslag. In de uitslag vervangt hij 'Stop', want 'Klaar' deed daar hetzelfde.
  Een les van een ander komt pas in de lijst als je er iets aan verandert, hem test of de link kopieert. Een link van je eigen les opent je eigen les, geen kopie.
- **Bewaard = gedeeld.** localStorage `l3d_lessen` = `[{t, q}]`: `t` is het moment van maken (alleen om lessen uit elkaar te houden), `q` is de link zelf. `lesParse` keurt dus ook een beschadigde opslag.
  Geen account, geen server, geen ID van de gebruiker. Niet in de voortgangscode (#34): een les neem je mee via de link.
- **Een gedeelde link verandert niet mee.** Alles zit in de URL. Na een aanpassing deel je de nieuwe link; dat staat bij Delen.
- **Tijd.** Een les met een vaste tijd zet de klok op die tijd; bij sluiten gaat de klok terug, tenzij je zelf een andere tijd koos.
- **WCAG 2.2 AA:** 2.5.8 tikdoelen ≥ 44 px (test) · 1.4.3 wit op #0b3a6e (11,4:1) · 4.1.2 elke 'Wis' noemt de les · 3.3.4 wissen is terug te zetten · 2.4.3 focus gaat mee naar de les, de lijst of 'Terugzetten'.
- **Testpanel 22 dec (4 rollen, Sonnet, alleen screenshots):** leerling 7 · instructeur 7,5 · toegankelijkheid 7 · UX 7. Verwerkt: liggend viel het vierde antwoord half onder de kaartrand (bestond al:
  de rij van 'Volgende' schoof ook vóór het antwoord 50 px omhoog en kapte de kaart af) → alleen nog na het antwoord, en vier antwoorden naast elkaar; test in `d_les` · 'Aanpassen' was te opvallend → omlijnd · uitleg korter en de zin over de gedeelde link naar Delen.
  Open voor Chris: 'Aanpassen' ook bij de eerste vraag, of alleen in de uitslag (leerling en instructeur: alleen uitslag)? *Standaard genomen: allebei*, anders moet de instructeur eerst de hele les maken.
- **Vangnet:** `d_les_mijn` (maken → herladen → aanpassen → nieuwe link klopt, geen dubbele, klok terug, kapotte/vijandige/geblokkeerde opslag, lange lijst, 4 vormen).

## Beslissingen voor Chris
1. *Standaard genomen:* parameters `les`, `tijd`, `naam` (Nederlands, zoals `route`). `t=` is al van het testharnas.
2. *Standaard genomen:* max 8 stops, hoogte 500–9500 ft.
3. *Standaard genomen:* de les telt niet mee voor quizniveau, sterren of hoedjes (beloning alleen voor eigen werk, en geen opslag).
4. Open: wil je de vrije `naam` uit de link houden? Hij wordt als platte tekst getoond (max 40 tekens), maar iemand kan er elke tekst in zetten.
5. *Standaard genomen (deel 2):* ingang onder ⚙ → Meer instellingen. Liever alleen via een link (bv. `?les=maak`) en geen knop? Zeg het.
6. **Open (deel 2):** jouw blik op de screenshots (UX-TESTEN stap 7). Het testpanel is gedaan, zie hieronder.

## Testpanel 8 dec (4 rollen, Sonnet, alleen screenshots)
Cijfers: leerling 6 · instructeur 6,5 · toegankelijkheid 6,5 · UX 6,5.

**Verwerkt (door ≥ 2 testers genoemd):** '✕' naast '+' was onduidelijk en riskant → knop 'Plek wissen' met tekst, linksonder, weg van de hoogteknoppen ·
hulpteksten te klein → ≥ 13 px en korter ('+ tik op de kaart' naast de chips) · voorbeeld herhaalde plek, hoogte en vraag → alleen plek en goed antwoord ·
tekst bij 'vaste tijd' te lang en te abstract → 'Vaste dag en tijd: di 10:00' met één regel uitleg · alle knoppen even zwaar → één hoofdknop per stap
(Delen, Link kopiëren), de rest omlijnd · leerling: 'tik de gemiste plekken aan' en 'stops overgeslagen' onduidelijk → eerste zin weg, tweede herschreven
en alleen bij een kapotte link.

**Niet verwerkt, voor Chris:**
- Instructeur over termen in de bestaande quizvragen: 'klaring nodig' → 'klaring vereist', 'je hangt hier' → 'je vliegt hier', 'Nee, vrij' → 'geen klaring
  nodig', 'sonde' is geen luchtvaartterm. Dit zijn teksten van de quiz (#29), niet van de les; eerst toetsen aan AIP en eerdere keuzes.
- Leerling en UX: de kopregel 'Les · vraag 1/5 · plek · tijd' en 'Vereenvoudigd; de AIP is leidend' bij elke vraag mogen korter. De disclaimer blijft (grens 1);
  de kopregel is die van de quiz.
- Leerling: de gewone quizkaart scrolt op liggend na het antwoord (knop 'Volgende' onder de vouw, max 46% hoog). Voor de les is dit opgelost (zie ronde 3);
  de gewone quiz is niet aangeraakt en is een punt voor de UX-ronde #97–#99.
- Instructeur mist: een eigen toelichting per plek, de uitslag van de leerling terugzien (kan zonder server alleen als code of screenshot), AIP-verwijzing
  bij een fout antwoord, terug naar een vorige vraag. Ideeën voor een vervolg, niet gebouwd.
- Toegankelijkheid: plekken kiezen kan alleen door op de kaart te tikken (geen toetsenbord, lastig met een trillende hand), zoals bij sonde en routebriefing.

## Testpanel ronde 2 en 3 (8 dec, zelfde 4 rollen)
Cijfers ronde 2: leerling 7 · instructeur 7 · toegankelijkheid 7 · UX 6,5. Ronde 3: leerling 7 · instructeur 6,5 · toegankelijkheid 7 · UX 6,5.
Ronde 4 (na de wijzigingen hieronder): leerling 7,5 · instructeur 6,5 · toegankelijkheid 7 · UX 7. Daarna gestopt: de resterende punten vragen een keuze van Chris.

**Verwerkt na ronde 2:** wissen is terug te zetten ('Plek 3 gewist. Terugzetten') · stippen op de kaart als DOM-pin boven de labels, de gekozen plek groter ·
het voorbeeld zegt 'Goed antwoord op di 10:00' zodat duidelijk is dat het een uitkomst is en geen invoer · de leerling kan zijn uitslag delen
('Deel uitslag': deelmenu van de telefoon of klembord, alleen tekst, geen server) · uitslagknoppen op één rij.

**Verwerkt na ronde 3:**
- **Echte fout (leerling):** op een liggende telefoon viel 'Volgende' in de les na het antwoord onder de vouw. Oorzaak: de kaart is daar maar 276 px hoog en
  antwoorden, uitleg en knop stonden onder elkaar. Nu staan de antwoorden liggend naast elkaar, verdwijnen na het antwoord de niet gekozen foute opties en
  staat 'Volgende' naast de uitleg. Vangnet in `d_les`: na elk antwoord moeten 'Volgende' én de sonde-uitleg volledig in beeld staan (faalde eerst op p7l).
- Uitslag toont bij een fout ook wat de leerling koos ('jij koos: …').
- Kleur alleen (WCAG 1.4.1): het goede en het gekozen foute antwoord krijgen een ✓ of ✗ in de knop; '✓ Goed.' / '✗ Niet goed:' staat vet en groter.
  Dit raakt ook de gewone quiz (alleen opmaak, geen tekst).
- Lesmaker: 'Test de les' staat nu bij Delen, zodat stap 1 één hoofdknop heeft en op de kleine iPhone niets meer wordt afgekort ('Wis plek' voluit) ·
  de tijdregel is één regel ('Vast op di 10:00 · andere tijd: klok linksboven').

**Niet verwerkt, voor Chris (komt in elke ronde terug en houdt het cijfer rond de 7):**
- Instructeur wil zien welke leerling wat deed. Zonder server en zonder accounts (privacyprincipe) kan dat alleen via 'Deel uitslag' van de leerling zelf.
- Termen en lengte van de bestaande quizteksten en de disclaimer per vraag (zie boven).
- Toegankelijkheid: kleine tekst van 13 tot 13,5 px in de bestaande quizkaart en 6 px tussen knoppen (huisstijl van `.xsbtn` en `.tourbtns`); bij 200% zoom
  niet apart getest.
- UX: 'Sluiten', 'Terug', 'Stop' en 'Klaar' zijn vier woorden voor weggaan; 'Stop' en 'Klaar' komen van de quiz.
- Ronde 4, nieuw: zichtbaar label bij de keuzelijst 'soort vraag' en bij het naamveld (nu alleen aria-label) · de niet gekozen plekchips onderscheiden zich
  vooral door vulling · 'tik op de kaart' mag opvallender · de leerling ziet bij een fout wel het goede antwoord en de sonde-uitleg, maar geen reden per fout antwoord ·
  de instructeur mist een overzicht van alle plekken met vraag en antwoord vóór het delen ('Test de les' doet dat nu).
