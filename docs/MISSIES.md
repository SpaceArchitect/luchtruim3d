# Missies — reeks, meting en generator

*25 nov 2026. Bron van de volgorde: `python tools/mission_report.py --fly` (elke missie écht uitgevlogen) en `--gen N` (generator).*

## Spelregels (Christian 23 + 25 nov)
- Per toestel **6 vaste missies**, van makkelijk naar pittig (2 · 2 · 2). Elke missie heeft **één leerdoel** (🎓), na afloop uitgelegd.
- Daarna **oneindig gegenereerde uitdagingen**, oplopend moeilijk.
- **Nooit een onmogelijke missie.** Een gegenereerde uitdaging komt pas bij de speler als de 3D-routeplanner een route
  **zónder klaring** vindt: om een gebied heen, eronder (dalen) of eroverheen (stijgen), met ±150 ft marge en 0,3–0,6 km afstand.
  Vaste missies met het doel ín een CTR (Lichtstad, Terlet, Over de Rijn, Langs de Peel) leren juist klaring vragen; daar is
  opnieuw vragen na een weigering altijd raak, dus ook die zijn 100% haalbaar.
- Sterren: ⭐ doel gehaald · ⭐ zonder overtreding · ⭐ strakke route (≤ 1,35× de rechte lijn; ballon 1,6×). Lokaal opgeslagen.

## Gemeten zwaarte (route uitgevlogen, 25 nov, di 10:00)
Score = keerpunten + meldingen + 1,5 × klaring nodig + 1 × hoogtewissel nodig + afstand/15 km.

| # | Zweef | score | Motor | score | Ballon | score |
|---|---|---|---|---|---|---|
| 1 makkelijk | Verboden terrein (P Vught omvliegen) | 2,6 | Hoog over Volkel (om/over CTR) | 4,1 | Over de Waal | 2,6 |
| 2 makkelijk | Onder de TMA door (dalen < 1500 ft) | 3,6 | Laag naar Reusel (dalen onder TMA) | 4,6 | Oostenwind | 2,6 |
| 3 medium | Naar de Veluwe (Terlet, klaring Deelen) | 4,2 | Kerktoren van Breda (Gilze CTR) | 5,9 | Ballon over Vught | 3,6 |
| 4 medium | Langs de vliegbasis (Volkel) | 4,6 | Rondje Lichtstad (klaring + teruglezen) | 6,8 | Naar de Maas | 3,7 |
| 5 pittig | Naar zweefvliegveld Malden (2 keerpunten, TRA) | 5,7 | Over de Rijn (Deelen CTR) | 7,1 | Langs Gilze-Rijen | 4,0 |
| 6 pittig | Drie torens (3 keerpunten) | 7,5 | Langs de Peel (3 keerpunten, 3 CTR's) | 11,7 | Tussen de oefengebieden (TRA) | 4,2 |

## Generator (`genMission(ac, L)`)
- Doelen: plaatsen, herkenningspunten en velden in het kerngebied (tot 51,98° N), buiten CTR's en verboden gebieden, niet in BE/DE.
- Niveau L: keerpunten 1 (L ≤ 2) → 2 (L ≤ 5) → 3; minstens 1 + ⌊(L−1)/2⌋ gebieden op de rechte lijn (max 4; ballon max 2);
  bij oneven L ≥ 3 liefst een route die stijgen/dalen vraagt. Vanaf L 4 noemt de briefing de gebieden niet meer.
- **Leerdoel uit de route (#40, 23 dec):** na het kiezen loopt een sonde langs de route zonder klaring (`genTrack`) en meet per gebied op de
  rechte lijn hoe die route het oplost: eromheen, eronderdoor of eroverheen (`genHow`). Het zwaarste wordt het ene leerdoel (hoogte gaat voor
  omvliegen; daarna P, R, TRA/TSA, PJA/UAS, klaringsgebied, ENR 5.5-terrein), met de grens uit de data: "Onder de TMA 1 Eindhoven (C) door: daal op
  tijd onder 1500 ft". De uitleg na afloop zegt het per gebied ("Route zonder klaring: eromheen"). Klasse A: "alleen voor IFR", nooit "zonder klaring".
  In de missie: `dec` (ident van het leerdoel), `how` (per ident om/onder/over), `conf`, `cap`.
- **Plafond per niveau (#40):** `genNear` telt de gebieden op de rechte lijn plus wat de route zelf raakt (binnen 1 km, of binnen 500 ft erboven of
  eronder). Meer dan het minimum + 2 → de kandidaat is alleen reserve. Gemeten 23 dec: niveau 1–8 raakt 1–5 gebieden.
- Zelfde L = zelfde missie (seed). De volgende wordt na 1,5 s alvast berekend.
- Ballon: start bovenwinds; het hoogteplan rekent met 500 ft/min stijgen/dalen terwijl je meedrijft.

## Oproepmissies (#42)
- Elke zesde oefenvlucht van zweef en motor (`genCall`): 1 doel in een RMZ, vanaf niveau 12 twee. Missietijd zaterdag 14:00 (`t`), RMZ's in `call`.
- RMZ's komen uit de data en moeten op dat moment actief zijn (ENR 2.2). Niet: RMZ's van de buren en Twente.
- Start minstens 4 km vóór de RMZ. Radioster alleen als elke RMZ in `call` is opgeroepen (`misScore`).

## Smalle gangen (#41)
- Niveau 9, 15, 21 … van zweef en motor (`genGang`), missietijd di 10:00. `gangTussen` meet de kortste afstand tussen twee gebieden (1,2–3 km, ondergrens ≤ 500 ft).
- De planner-route gaat door de gang en blijft overal ≥ 300 m van elke grens (`genMarge`). Elk niveau begint bij een ander paar.

## Zijwind (#44)
- Vaste missies `zijvught` (motor) en `zijolde` (zweef) met vaste startplek (`start`) en wind; niveau 10, 16, 22 … uit de generator (`genWind`), missietijd di 10:00.
- `WIND` geldt voor zweef en motor alleen als de missie wind heeft. `grond()` geeft grondkoers en grondsnelheid; `windIn` rekent na dat je zonder opsturen het gebied in drijft.

## Paraglider en ULV (#176)
- `ac:'para'` en `ac:'ulv'`; zes vaste missies elk, daarna oefenvluchten uit dezelfde generator (kortere poten en hooguit twee keerpunten voor de paraglider).
- Rekenen met de regels van het toestel zelf gaat via `metKist(ac, fn)`: snelheid, TMZ-ondergrens (ENR 2.2) en vrijstelling TMZ Schiphol Area (ENR 1.2). `basis(ac)` = zweef of motor.
- Aanname: een paraglider heeft geen transponder. Een TMZ boven zijn eigen ondergrens is dan verboden (`geenXpdr`), ook voor de planner.
- ULV-missies met `udp: N` hebben een klok: vertrek N minuten vóór het einde van de daglichtperiode van die dag (GEN 2.7), en de tijd loopt mee met de vliegtijd (`misKlok`). Te laat = mislukt (ENR 1.2 §3.1a). Ze hebben een vaste startplek, zodat N past bij de afstand.
- Gemeten (di 10:00, route zonder klaring): alle twaalf 5 van de 5 sterren.

## Helikopter (#176)
- `ac:'heli'`, `basis` = motor: dezelfde regels voor klaring, RMZ en TMZ. Zes vaste missies en oefenvluchten; ze werken met beide manieren van sturen (#201).
- Drie missies spelen dinsdag om 23:00 (`t`). Dan is de daglichtperiode het hele jaar voorbij (GEN 2.7). Een helikopter mag dan VFR vliegen, een ULV niet (ENR 1.2 §1.2 en §3.1a).
- De route zonder klaring blijft 's nachts minstens 1000 ft boven het hoogste obstakel binnen 8 km (ENR 1.2 §1.2). De app dwingt dat niet af.
- `hschip`: de CTR van Schiphol wordt dringend ontraden (AD 2 EHAM 2.22 §4.2.1).
- Gemeten: alle zes 5 van de 5 sterren.

## Tests
- `d_scherm_missies`: klokmissies haalbaar bij elk einde van de UDP tussen 16:15 en 22:15, klok, TMZ per toestel, lijst. `d_heli_missies`: nachtmissies echt in het donker, hoog genoeg en met het juiste gebied open of dicht. `d_scherm_oefen`: niveau 1–6 bestaat, 1 en 4 uitgevlogen.
- `d_missions_flown`: alle 18 vaste missies uitgevlogen via de knoppen (zweef/motor: zonder klaring, eerst geweigerd, melding weggetikt; ballon: hoogteplan).
- `d_generator_lesson`: per toestel niveau 1–8 en vier dagen: het leerdoel noemt een gebied op de rechte lijn, de manier (om/onder/over) klopt met een eigen sonde langs de route, de grens komt uit de data.
- `d_generator`: niveau 1–8 per toestel bestaat en loopt op; niveau 1, 4 en 8 echt uitgevlogen zonder klaring.

## Klopt de les? (#216, nagerekend 31 dec)
Alle vaste missies (develop, AMDT 13-2026) nagerekend: ligt het lesgebied op de lijn of in de drift, op de starthoogte, en is het actief op de missietijd?
- `uwitten`, `udonker` (ULV, nog niet live): EHR65 geldt ma–vr 08–17 uur (ENR 5.1). Bij vertrek vlak vóór het einde van de UDP is hij alleen rond de kortste dagen actief (`uwitten` wel op 10 nov en 1 jan, niet op 1 nov en 15 jan). Oplossing: andere tijd, of een gebied dat H24 dicht is.
- Opgelost 1 jan: `assen` (sneed EHR65 over 150 m) en `boost` (wie op 800 ft bleef, haalde het doel). Een start telt nu pas als ook de lijnen 500 m links en rechts het lesgebied raken; daardoor verhuisden ook `kooy`, `texel` en `ukooy`. Veld `kies` bij een ballonmissie: op de starthoogte blijven hangen mag het doel niet halen. Vangnet: d_les_klopt.
- `lichtstad`, `peel`: CTR Eindhoven is van 1 feb t/m 30 apr 2027 opgeschort (Z0374/26). De missies vliegen op een gewone AIP-dag, dus de les werkt, maar in het echt geldt hij dan niet. Overweeg één regel in de briefing.
- Geen bezwaar: `bwaal` (nietsdoen haalt het doel, maar de les is herkenningspunten).
- Niet nagerekend: de missies uit de generator.

## Sterren als een missie wijzigt (#217, vangnet d_sterren_blijven)
Nu: sterren hangen aan het id, de beste score blijft altijd staan. Wijzigt de missie, dan houdt de speler zijn sterren, ook als de les anders is.
1. Behaalde sterren pakken we nooit af.
2. Zelfde les (tekst, start of tijd bijgesteld): zelfde id, sterren blijven.
3. Andere les of ander lesgebied: nieuw id. De missie staat er als nieuw, zonder sterren; de oude verdwijnt uit de lijst.
4. Nog niet live: vrij aanpassen, niemand heeft er sterren voor.

## Open
- Thermiek/zweven staat op "niet doen"; de zweefkist stijgt nu arcade-achtig (W). Grote klimmen (1000 → 3500 ft) bij Volkel/Gilze zijn voor een zweefvlieger onrealistisch → bij de volgende ronde de planner voor zweef max. ±1000 ft laten stijgen.
- TRA/TSA rekent de planner als altijd actief (geen AUP-bron); zodra Eurocontrol AUP/UUP binnenkomt, het echte schema gebruiken.
