# UI/UX-flow testen — zo doen we het (Christian 6 dec)

Geldt voor elke wijziging die de gebruiker ziet: startscherm, menu's, knoppen, meldingen, flow tussen schermen.
Doel: Christian ziet alleen **presentabele** opties en een gefundeerde keuze, nooit iets dat schots en scheef staat.

## De UI staat (Christian 6 dec)
Bij **elke** wijziging die de gebruiker ziet: eerst twee keer nadenken.
- Iets nieuws past zich aan de bestaande schermen aan, niet andersom. Bestaande schermen (startscherm, bovenbalk, sonde, HUD) verbouw je niet om een nieuwe functie passend te krijgen; dat is een eigen story met een eigen UX-ronde.
- Eerst een korte **ontwerpnotitie** (in de story of `docs/`): waar past het in de flow, welke schermen raakt het (liefst geen), wat gebeurt er op alle 4 vormen, wat valt weg. Pas dan code.
- **Less is more (Christian 7 dec).** Elke ronde telt de knoppen op de geraakte schermen en vraagt: welke kan weg, samen, of achter een bestaand element? Een knop minder is winst, ook als niemand erom vroeg. Een nieuwe knop kost er liefst één elders. Testers krijgen de vraag 'wat kan weg?' altijd mee.

- **Sleutelwoorden eerst (Christian 30 dec).** Bij elke AIP-, NOTAM- of AUP-tekst: wat móét de vlieger weten (wat, mag het, wanneer, van wie)? Dat in sleutelwoorden, elk feit één keer. De hele regel staat achter het boekje.
- **'▾ meer' is de uitzondering (Christian 30 dec).** De meeste meldingen passen zonder, en geen melding neemt meer dan een derde van het scherm. Vangnet: d_meer_nodig.

## Volgorde (niet overslaan)
1. **KISS eerst.** Per knop/vinkje: moet dit er zijn? Wat zelden gebruikt wordt, gaat weg of achter één 'Meer'. Geen dubbele wegen naar hetzelfde.
2. **Varianten bouwen** (2–3), echt in de app (tijdelijk achter een URL-parameter, bv. `?menu=kort`), niet als ruwe mock met tekens als ☐/▭▭●.
3. **Zelf eerst presentabel maken, vóór iemand anders kijkt:**
   - uitlijning: koppen op één lijn, knoppen even breed/hoog, zelfde marges, één icoonstijl (lijn-SVG, geen mix met emoji), geen afgekapte of afbrekende labels;
   - alle 4 vormen: desk 1280×800, Pixel 7 staand, Pixel 7 liggend, kleine iPhone (320–375 px);
   - knoppen ≥ 44 px, UI ≤ ⅓ van het scherm in de app, disclaimer zichtbaar, één menu tegelijk;
   - bovenbalk past (geen horizontale overloop: `innerWidth` = schermbreedte).
4. **Galerij van de héle app**, niet alleen het gewijzigde scherm: start, missie klaar, vliegen, ⌂ Home, kaart + sonde, ⚙, rondleiding, quiz, uitdaging van vandaag, toestel wisselen — × 4 vormen, per vorm één overzichtsblad. **Verplicht vóór Christian iets ziet, ook na een kleine wijziging:** `python tools/galerij.py <map>` (±2 min) en bekijk alle bladen. Vlieg daarna 2 minuten met `tools/speel.py` en tik onderweg 3 gebieden aan.
   **Ook op echte scherpte kijken (Christian 26 en 28 dec).** Ook bij bugs nabootsen en beelden voor Christian: `__vfr.renderer.setPixelRatio(2)`. De testsuite tekent 3D op 0,35× en een overzichtsblad is verkleind: lijndikte zie je zo niet. Bekijk elk geraakt scherm óók los op `deviceScaleFactor` 2, en beantwoord apart: *klopt het?* en *is het mooi?* Kies een haalbare stand.
5. **Testteam (subagents, Sonnet, parallel, elk een vaste rol, zonder code, ontwerp of mijn mening).** Uiterlijk (kleur, tekst, uitlijning): op screenshots. Gebruik (knop, menu, volgorde, uitleg, missie): **ze spelen de app echt**, zie 'Spelen' hieronder. Gevoel (sturen, kantelen, tempo): een mens op een telefoon. Rollen:
   - leerling-vlieger 17 jr, alleen telefoon, ongeduldig, leest weinig;
   - instructeur PPL/zweef, desktop/tablet, let op didactiek en luchtvaarttaal;
   - toegankelijkheid (WCAG 2.2 AA, mobiel, kleurenblind);
   - UX/UI-expert, streng op KISS en visuele consistentie;
   - **testers met een beperking (Christian 7 dec)**, elk als eigen rol: slechtziend (60+, leesbril, vergroting nodig), kleurenblind (deuteranopie), motorische beperking (trillende hand, grote tikdoelen nodig), dyslexie/leesmoeite.
   **WCAG-toets (Christian 7 dec):** elke UX-ronde loopt de geraakte WCAG 2.2 AA-criteria na en noemt ze per stuk in de ontwerpnotitie (bv. 1.4.3 contrast, 1.4.4 tekst vergroten, 1.4.11 contrast niet-tekst, 2.5.8 doelgrootte), met meting waar het kan (contrastverhouding, px). Een toegankelijkheidsfunctie (Aa, hoog contrast) gaat nooit weg of verhuist zonder deze toets en zonder de testers met een beperking.
   Vraag per tester: wat snap je/niet (met schermnaam), wat kan weg, keuze tussen varianten, cijfer 1–10, max. ±300 woorden.
6. **Verwerken:** wat ≥ 2 testers noemen = doen; adviezen over AIP/regels eerst checken tegen de AIP (testers verzinnen soms termen, bv. 'UDP' ≠ drone-regeling). Daarna galerij opnieuw en zelf nakijken.
7. **Christian laten zien** (screenshots via de chat, eerst de uitkomst), dan pas testpoort → live. Hij beslist over smaak; hij vindt iets goed als hij het ziet, niet als hij het leest.

## Spelen (24 dec)
`tools/speel.py`: een tester tikt, sleept en vliegt via schermafbeeldingen; de tijd staat stil terwijl hij nadenkt. `--tril 9` = trillende hand, `--wazig 1.1` = slechtziend.
1. Geef een doel ("haal je eerste missie"), geen uitleg.
2. Elke variant krijgt nieuwe testers, met dezelfde rollen en hetzelfde doel.
3. Leg vóór de eerste tester vast (en commit) wat 'goed' is, bv. 3 van 4 halen het.
4. Wat ze doen telt zwaarder dan wat ze zeggen: meet uit `log.jsonl`, niet uit het verslag.
5. Loopt iemand vast, speel het zelf na: ligt het aan de app of aan de speelbank?
6. Grote verandering: ook een of twee echte mensen.

## Rondgang vóór elke livegang (Christian 2 jan)
'Ik wil dat iemand echt overal rondklikt en alles uitprobeert vóór iedere livegang.' Zonder vastgelegde rondgang is de PR naar `main` rood (`tools/rondgang.py --check`).
1. **Vliegen:** `tools/rondvlucht.py`, alle zes toestellen, 5 min per rit, ook offline en 's nachts. Bekijk alle bladen.
2. **Kaart, lessen en planner:** drie testers (subagents, Sonnet) met `tools/speel.py`, zonder code of voorkennis. Opdracht: raak elke knop aan, doe ook rare dingen, meld alleen wat je op een beeld zag en één keer hebt nagedaan. Ze noemen ook wat ze níet hebben aangeraakt.
3. **Nalopen:** speel elke gemelde bug zelf na. Echt? Dan een test die eerst faalt, dan de fix. Hoog of midden gaat voor de livegang; laag mag naar BACKLOG.
4. **Na de laatste reparatie** nog eens kijken naar wat geraakt is, en vastleggen met `--vast na`.
Wat dit niet ziet: haperen, knipperen, kantelen en Safari op een iPhone. Daarvoor één gebundelde telefoontest van Christian, alleen als zoiets geraakt is.

## Wat we betaald hebben
- 6 dec: de eerste previews waren 'schots en scheef' → testers en Christian beoordeelden lelijkheid in plaats van de flow.
- 6 dec: een nieuwe knop (⌂) maakte de bovenbalk breder dan een telefoon. Altijd de bovenbalk meten op elke vorm.
- 30 dec: Christian vond in 2 minuten wat 250 tests en 5 testers misten: ik keek alleen naar het gewijzigde scherm.
