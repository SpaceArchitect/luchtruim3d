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

# UX-ronde 24 dec (PR 211): testers spelen de app echt

**Werkwijze.** Testers (Sonnet-subagents) bedienen de app via `tools/speel.py`: ze zien alleen schermafbeeldingen, en tikken, slepen en houden knoppen vast. Ze krijgen een doel en geen uitleg, en zien code, ontwerp en onze mening niet. De tijd staat stil terwijl ze nadenken. Trillende hand = elke tik wijkt tot 9 px af; slechtziend = onscherp beeld. Elke variant krijgt nieuwe testers.

**Vooraf vastgelegd (vóór de eerste tester):**
| Onderdeel | Varianten | Doel voor de tester | Goed als |
|---|---|---|---|
| #88b vraag 1 | Eerste vlucht vliegen (A) · kaartje met uitleg (B, `?v=kaart`) | haal je eerste missie | 3 van 4 halen hem; anders telt: minste overtredingen en verkeerde tikken |
| #88b vraag 2 | knop 'Begin hier' (A) · rondleiding start vanzelf (C, `?v=auto`) | idem | 3 van 4 zien de rondleiding uit; niemand zoekt hoe hij weg moet |
| #168 kaart | nieuw · oud (`?bediening=oud`) | zes kaartopdrachten | nieuw minstens even veel gehaald als oud, met niet meer handelingen |
| #25, #167 sonde | tijdens de kaartopdrachten | drie vragen met één goed antwoord | 3 van 4 goed per vraag |
| #167 briefing en meldingen, #44 zijwind, #24 nieuws | één versie | missie vliegen, route maken, nieuws lezen | 3 van 4 begrijpen wat ze moeten doen |

Wat testers doen telt zwaarder dan wat ze zeggen. Geen duidelijk verschil = de eenvoudigste variant.

## Uitkomst (42 spelers in vier rondes; ronde 4 staat onderaan)
Rollen per ronde: ongeduldige leerling (17), instructeur, slechtziend, trillende hand. Vormen: telefoon staand en liggend, kleine iPhone, computer.

| Vraag | Wat ze deden | Advies |
|---|---|---|
| 1. Eerste vlucht of kaartje | iedereen haalde missie 1, met én zonder Eerste vlucht (12 van 12). Via 'Begin hier' vlogen 4 van 4 hem helemaal uit | **korte vlucht houden**; het voordeel op missie 1 is niet aangetoond, maar niemand vond hem overbodig |
| 2. Knop of vanzelf starten | 8 van de 12 verlieten de rondleiding na 1 of 2 schermen, ook als hij vanzelf startte, en 1 opende hem niet; daarna misten ze de Eerste vlucht | **knop, en meteen vliegen**; de rondleiding staat in ⚙ en na je eerste vlucht op het startscherm |
| #168 kaart als Google Maps | nieuw: elke opdracht in één gebaar. Oud: schuiven 3 tot 8 pogingen, deels per ongeluk goed | **nieuw** |
| #25, #167 sonde | alle vier de kaarttesters hadden de drie vragen goed, met de juiste frequentie | houden |
| Sturen tijdens een waarschuwing | 'vliegt door' werkte 7 van 9 keer, een knipperende Startknop 0 van 4 | **vliegt door** |
| ⏯ of ▶ | met echte pijlen op de stuurknoppen haalt niemand ▶ nog door elkaar; 3 van 5 vonden ⏯ onduidelijk | **▶ houden** |
| Eindscherm | lange tekst: 5 van 12 klaagden; kort: 1 van 5 | **kort**, rest achter 'Sterren en regels' |
| #44 zijwind | 4 van 4 in één keer gehaald, met de les in eigen woorden | houden, doel verplaatst naar Haarsteeg |
| #24 nieuws | 4 van 4 vertelden de wijziging bij Lelystad goed na | houden |
| Routeplanner | geen van de vier vond Breda op naam, drie van de vier zagen hun route of omweg niet | hersteld, opnieuw getest in ronde 4 |

Missie 1 kostte in ronde 1 mediaan 21 handelingen, in ronde 2 na de eerste reparaties 15 (deels door de varianten); vijf sterren: 4 van 12, daarna 8 van 10.

**Wat onzeker blijft:** het zijn gesimuleerde spelers, die geduldiger zijn dan mensen. Ze zien geen haperingen en voelen niet hoe het stuurt of kantelt. Varianten bekijken: `?v=oud`, `?v=kaart`, `?v=auto`, `?v=pp`.

**Ronde 4 (slotversie, 8 nieuwe spelers).** Missies: 4 van 4 vlogen de Eerste vlucht uit en haalden missie 1, drie met vijf sterren; twee vlogen ook missie 2 onder de TMA door, zonder klaring. Route: de drie spelers met 🧭 in beeld zetten Breda–Nijmegen in één keer goed neer en vonden Gilze-Rijen Tower 125.330. Op de kleine iPhone vond niemand de planner; 🧭 staat daar nu in de balk (nog niet door een nieuwe speler getest). Open punten: BACKLOG #169 tot #171.
