# Backlog — de enige centrale lijst

**Volgorde (Christian 25 nov):** AIRAC-wissel → bugs → de rest, op prioriteit. Refinement door Claude, getoetst aan de noordster.
**Balans (Christian 1 dec):** niet alleen zweefvliegen/vliegmodus; elke sessie ook iets voor de kaart of voor motor/ballon.
**Vorm:** twee niveaus. **Epic** = kopje (een doel van meerdere sessies, zonder nummer). **Story** = genummerd punt eronder, één regel: `- **#nr** · SP · **titel** — wat en waarom. Vangnet: … (bron, datum)`. Een story past in één sessie (≤ ±10 SP); groter → opsplitsen.
**Nummers** zijn vast en worden niet hergebruikt; nieuw punt = volgend vrij nummer (**nu #61**).
**SP** = schatting in % van de weeklimiet (1 SP = 1%). Klaar = schrappen + één regel in `docs/LOG.md`; terugkerende punten: datum doorschuiven.
Nieuwe feedback (chat, app, testers, issues met label `feedback`) komt hier binnen.

## P0 — gaat altijd voor
- **#1** · 3 SP · **AIRAC-wissel (terugkerend, nooit schrappen)** — elke 28 dagen (do). Eerstvolgende **24 dec 2026** (AMDT 13-2026), daarna 21 jan, 18 feb, 18 mrt 2027. Eerst checken of data/eaip en data/lvnl die dag echt ververst zijn (26 nov sloeg de cron over). Stappen: zie CLAUDE.md (Testen), plus footer en `README.md` bijwerken. (Christian 25 nov, 2 dec)
- **#2** · 2 SP · **Opruimronde (terugkerend, direct na elke AIRAC-wissel)** — wat niets of niemand meer gebruikt → weg: tools, workflows, dode code, verouderde docs, backlogpunten (`release/` laatste ±5; werkbranches ruimt de Action branches-opruimen zelf op). BACKLOG en CLAUDE.md in place inkorten, LOG per kalendermaand archiveren. Suite groen vóór live. Eerstvolgende na 24 dec. (Christian 2 dec)
- **#3** · — · **Kapotte data-actie of live-bug** — altijd eerst. (CLAUDE.md)
- **#4** · 1 SP · **data-osm.yml nog nodig?** — waarschijnlijk vervangen door data-osm-pbf; wist `data/osm` bij een push op `wip/**` die fetch_osm.py raakt. Let op: #20 (bodemsoorten) wil forest.json/heath_sand.json van data/osm gebruiken. Komt er niets meer vandaan → workflow + STATUS-waarschuwing weg.

## P1 — nu
### Bugs
- **#5** · 5 SP · **Stotter na ▶ op de A55** — Christian 28 nov: 140 + 62 ms render ±2 s na ▶; 1 dec: 'redelijk stabiel 30 fps, één uitschieter ±100 ms'. Klaar: meetlat ?fps=1 met gl-tellers, d_no_new_gpu (GPU-lek ballon gedicht), opwarmen na elke missie deels. Open: (1) A55-meting met gl-tellers; (2) ±400 draw calls per frame → samenvoegen/instancing; (3) opwarmen afmaken onder het laadscherm: `compileAsync(scene, camera)` met echte scène en mist, `initTexture()` voor elke textuur (ook canvas-labels/minimap), één render met alles zichtbaar en `frustumCulled=false`; (4) tijdens het vliegen geen materiaalwissels die nieuwe shaders maken; waarschuwingsmateriaal vooraf; eventueel devicePixelRatio ≤ 2. Achtergrond (three.js r160): eerste-keer-haperingen = shader compileren, textuur- en geometrie-upload.
- **#6** · 3 SP · **Vakken overlappen** — Christian 2 dec, A55 liggend, vliegmodus: infovak over kompas en trager/Pauze/sneller, missievak onder het infovak. Fix: infovak open → kompas + tempoknoppen weg of het vak past ertussen; missievak niet breder dan de vrije ruimte. Vangnet (hele klasse): per vorm en toestand (infovak, melding, missievak, tempo, kompas) geen overlap tussen zichtbare UI-vakken en samen ≤ ⅓ (klein staand ≤ 38%).
- **#7** · 3 SP · **UI liggend ≤ ⅓** — Christian + Raquel 28 nov: 'liggend lelijk, te veel tekst, te weinig omgeving'. Camera is klaar (live 2 dec). Open: bovenste ±45% was UI, statusregel loopt over naar 2 regels, tijdknop ligt over de frequentiechip (132.350). Samen met #6.
- **#8** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 3 SP · **Tempo: dynamische begrenzing eruit** — Christian 2 dec, 'less UI, less code'. Weg: maxTempo-begrenzing, chip 'max', dode sneller-knop, tempo verlagen bij missiestart. Vaste schaal: zweef/motor ×1–×30, ballon ×1–×60 (omkeren past dan altijd binnen de waarschuwing van max 20 km; draaien gaat 25°/s in echte tijd). Missies starten ≥ draai-afstand bij het hoogste tempo vóór het eerste gevaar (Vught verplaatsen). Vangnet: d_tempo_start/d_refuse_turn op het hoogste tempo per toestel, elke vaste missie + generator, elk gevaar (P/R/D/CTR/TMA/TRA/TSA). Samen met #9.
- **#9** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 1 SP · **Tempo per toestel** — Christian 28 nov: hij ×20, Raquel ×60. Standaard zweef/motor ×10, ballon ×30; laatste keuze per toestel onthouden (localStorage, geen ID). Vangnet: toestel wisselen → juist tempo; nieuw → standaard.
- **#10** · 3 SP · *(opgelost door #55: `se` draait in WebKit in Actions, gemerged naar develop 4 dec; iPhone-bevestiging volgt bij live)* · **Vangnet-gat: geen WebKit** — alle 4 vormen draaien op Chromium, iPhone-bugs glippen erdoor. Fix (Christian: geen extra tests): vorm `se` omzetten naar Playwright WebKit. Kan op de pc of met `playwright install webkit` in de cloud. Tot dan: iPhone-strook (live 2 dec) door Raquel/Christian op de iPhone laten bevestigen.

### Epic — Fundament: testpoort en lichte site (review Boyd 4 dec; in behandeling: Boyd, elk als eigen PR)
*Uit een onafhankelijke review (4 dec): de app is licht en de data klopt met LVNL, de zwakke plekken zitten om de code heen. Mergen doet Christian.*
- **#55** · *gemerged naar develop 4 dec (claude_chris), nog niet live* · 5 SP · **Testpoort in GitHub Actions** — er draait geen enkele test-workflow; de suite loopt alleen in Claude-sessies (±40 min, nooit parallel) en Boyd + de geplande sessies werken nu tegelijk in dezelfde code. `tests.yml`: 4 vormen × 3 shards + de twee uitvlieg-tests als eigen job, op elke PR/push naar develop en main (±10–15 min). Vorm `se` in **WebKit** (lost #10 op). Eén check `testpoort`; Christian zet die verplicht in de branchbescherming van main, dan gaat niets live zonder groen. Vangnet: de poort zelf; rood is rood.
- **#56** · 4 SP · **Hoogteband "ik vlieg tot …"** — beginners zien nu een volle kaart (labels over elkaar, FL095+ gebieden die er voor hen niet toe doen). De gebruiker kiest een plafond (voorstel per toestel: zweef 4500 ft, motor FL065, ballon 3000 ft); volumes en labels die er helemaal boven liggen dimmen en verliezen hun label, ook in de sonde-lijst. In ⚙ Weergave, standaard per toestel, keuze in localStorage. Helpt ook bij de dichtheid van heel NL (#52). **Na #17** (geen conflicten in index.html). Vangnet: d_ceiling (gebied boven de band: gedimd en geen label; gebied dat de band raakt: normaal), 4 vormen, d_smooth_flight.
- **#57** · *gemerged naar develop 4 dec (claude_chris), nog niet live* · 0,5 SP · **three.js zelf hosten** — kwam van jsdelivr zonder fallback of SRI: valt de CDN uit of wordt hij geblokkeerd (school-/bedrijfsfilter), dan start de app niet. Nu `vendor/three-0.160.0/` (min-versie, 670 kB, kleiner dan de CDN-versie); e2e en setup hebben geen npm meer nodig.
- **#58** · *gemerged naar develop 4 dec (claude_chris), nog niet live* · 0,5 SP · **og.png verkleinen** — linkvoorbeeld was 405 kB, nu 80 kB (128 kleuren, zelfde afmeting).
- **#59** · *gemerged naar main 4 dec (claude_chris)* · 1 SP · **Vaste sessie-leesstof inkorten** — elke sessie leest CLAUDE.md + STATUS + BACKLOG + LOG + OPDRACHT (±86 kB) voordat er iets gebouwd wordt. Voorstel-PR: wat elke sessie echt nodig heeft vs. wat naslag is. Raakt Christians werkwijze: hij beslist.
- **#60** · 0,5 SP · **Oude branches eenmalig opruimen** — ±70 branches. Lijst met voorstel ligt bij Christian (gemerged → Action; release/ laatste 5; oude sessiebranches eerst als tag `archief/…` bewaren). Na zijn ja: eenmalige workflow. Daarna houdt #2 het bij.

### Epic — live status militaire gebieden (TRA/TSA/EHR, evt. PJA)
*Christian 28 nov: live status, met disclaimer 'de vlieger blijft zelf verantwoordelijk voor NOTAMs en AUP/UUP'. Nooit "inactief" tonen (25 nov). NM B2B geparkeerd (certificaat + overeenkomst, voor operationele partijen).*
- **#11** · 2 SP · **Spike publieke NOP** — Eurocontrol Public Portal, portlet European AUP/UUP (Flyk/AIS Finland haalt het daar automatisch). Vragen: staan de EH-TRA/TSA/EHR's (en PJA's, i.v.m. Eelde/Teuge) erin, formaat, koppeling AUP-naam → onze idents, gebruiksvoorwaarden → go/no-go in LOG. Stand 28 nov: portal bereikbaar vanuit Actions (data/probe, wip/nop-spike), lijst EAUP/EUUP zichtbaar, data via GWT-RPC (geen open API → breekbaar). **Wacht op antwoord NOP Office** (mail Christian 28 nov). Daarna de publicatie openen en EH-gebieden met tijden zoeken.
- **#12** · 4 SP · **Action data-aup** — alleen bij go uit #11. `data/aup`: EAUP dagelijks na ±16 UTC, EUUP's daarna, hooguit 1×/uur, alleen EH. Vangnet: elke AUP-naam gekoppeld aan een volume.
- **#13** · 5 SP · **Status in de app** — alleen bij go én als de voorwaarden het toestaan. Alleen positieve info met bron en tijd ("Gepland actief 09–15 UTC · EAUP 28-11 16:02 UTC") + disclaimer; niet in de AUP of data > 24 u oud → huidige tekst "of het nu actief is weet deze app niet". Planner/missies blijven TRA's als altijd actief rekenen. Vangnet: nooit-inactief, verouderde data, 4 vormen.

## P2 — daarna
### Epic — Heel NL (reset-push: 7–10 dec bouwen, 11–14 dec test Christian, vóór Mexico 15 dec)
- **#14** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 8 SP · **wip/tiles groen en meetbaar** — Christian 22 + 25 nov. Gedaan op `wip/tiles` (bevat wip/heelnl): luchtruim landelijk (91 kB, 26 kB gzip → inbakken), grens, velden, AD 2-torens, ENR 5.5, AIPINFO, TMZ-tijden, CTR/RMZ-openingstijden uit de AIP-tekst (d_ctr_hours), unieke idents (d_unique_idents), landschap per tegel (laden binnen 60 km, plakjes van 6 ms, d_tiles), OSM alle 17 tegels via data-osm-pbf. Deze story: rode tests repareren, volledige suite groen, A55-meting (fps), preview voor Christian.
- **#50** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 5 SP · **Generator landelijk** — missies uit de hele landelijke pool, vlucht-check per regio. Na #14.
- **#51** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 3 SP · **AIP SUP 03/2022** — Lelystad TMA 3–5, Nieuw Milligen TMA B/C2/E inbouwen nu de regio ze bevat (CLAUDE.md). Vangnet: aip_check.
- **#52** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 6 SP · **Labels en prestaties bij landelijke dichtheid** — labelbudget en fps met alle gebieden en plaatsen van heel NL; d_label_budget, d_smooth_flight op 4 vormen.
- **#53** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 2 SP · **Steekproef AD 2.17** — Eelde, De Kooy, Lelystad: openingstijden en eenheden in de app tegen de eAIP.
- **#15** · 8 SP · **Missies heel NL** — Christian 28 nov: nu vooral Zuid-Nederland; per regio missies met één leerdoel. Landdoel gebouwd (wip/tiles, missie 'lely'). Bekend: Eelde valt af zolang PJA's altijd verboden zijn (veld in PJA Winde) → wacht op #13; De Kooy CTR ligt > 18 km van Texel → langere aanloop of tussenpunt; Teuge ligt in een paradropzone → doel net buiten de PJA.
- **#16** · 6 SP · **Herkenningspunten heel NL** — Christian 26 nov: bruggen, knooppunten, vliegvelden, hoge bouwwerken, steden en dorpen. Route: QH-queries (fetch_osm 'herkenning') per tegel in data-osm-nl → compact; zelfde regels als nu (d_bridges/d_landmarks), dichtheid per zoomniveau; ook Nelson Mandelabrug en Maasbrug Venlo.
- **#17** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 4 SP · **Refactor stap 1: data uit index.html** — Christian 2 dec akkoord. index.html is 425 kB / 2.735 regels (regels tot 9.000 tekens) → veel tokens per wijziging, merge-conflicten, onleesbare diffs. Blijft statisch zonder build-stap. Luchtruim, OSM en missies → `data/*.json`, samen met heel NL. Vangnet: suite groen, zelfde URL, pagina < 2 MB.
- **#54** · 8 SP · **Refactor stap 2: ES-modules** — `js/`-modules (sim, render, ui, missies, meldingen) met native `<script type="module">`, geen bundler/framework; per module wanneer een story dat deel toch raakt. Vangnet: suite groen per stap.

### Epic — Procedureel landschap (Christian 1 dec: volgende grote stap na de bugs)
- **#18** · 4 SP · **Reliëf zonder fps-verlies** — stap 1 schaduwreliëf op `wip/relief` (`tools/build_relief.py`, Copernicus GLO-30 via AWS; PDOK/AHN geblokkeerd vanuit de cloud; GLO-30 is een DSM → 20e percentiel per 200 m-cel + lichte vervaging) is **niet live**: weinig effect, fps merkbaar lager (Christian 2 dec). Vermoeden: doorzichtige laag = extra vulpass. Volgende: schaduw in de grondkleur zelf bakken en fps meten.
- **#19** · 8 SP · **Terrein als geometrie** — grof raster (±200 m, 8-bit, < 150 kB per regio) als vervormd grondvlak met dezelfde overdrijving als het luchtruim; luchtruim-GND volgt het maaiveld; AGL-grenzen (bv. Malden 2300 ft AGL) en grond raken worden echt. Eerst herkenbare plekken: stuwwal Nijmegen/Berg en Dal, Veluwezoom/Posbank, Loonse en Drunense Duinen, Strabrechtse Heide, Kempen; proef Nijmegen–Berg en Dal–Malden, screenshot aan Christian.
- **#20** · 6 SP · **Bodemsoorten** — OSM `forest.json`/`heath_sand.json` (data/osm, zie #4) → bos donkergroen met instanced boompjes (alleen dichtbij), heide paars-bruin, stuifzand licht beige met duinribbels; gedempt, zodat de luchtruimkleuren winnen. Vangnet landschap: pagina < 2 MB, ≥ 30 fps (d_smooth_flight), fps-meting vóór/na.

### Epic — UX-flow (Christian 21 + 23 nov, OPDRACHT-23nov §C)
*Doel: een nieuwe bezoeker weet binnen 1 min wat hij hier kan en zit binnen 2 tikken in de kaart of de lucht. Nu: geen keuzescherm, geen ingang voor de verkenningsvlucht, geen "Wat is er veranderd?".*
- **#21** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 2 SP · **Mock** — 3 schermen (startrondleiding, keuzescherm, toestelkeuze) statisch op een werkbranch, screenshots desk + p7 naar Christian, gebundeld met andere vragen. Daarna pas #22–#24.
- **#22** · 6 SP · **Keuzescherm** — 4 tegels: Kaart verkennen · Missies (→ toestel) · Verkenningsvlucht (standaard **met** luchtruim, keuze onthouden → toestel; besloten 23 nov) · Dagelijkse uitdaging. Terugkerende bezoeker komt hier direct; menu: "Terug naar start" + rondleidingen, verder alleen wat niet op het keuzescherm staat. Elke tegel ≤ 2 tikken; laadscherm blijft het enige laadmoment. Vangnet: d_chooser (elke tegel → juiste modus + toestel), 4 vormen, d_smooth_flight.
- **#23** · 2 SP · **Startrondleiding** — ±1 min in kaartmodus, "Sla over" altijd zichtbaar, daarna keuzescherm; gezien = localStorage (`l3d_tour`). Vangnet: nieuw → rondleiding, terugkerend → keuzescherm.
- **#24** · 5 SP · **"Wat is er veranderd?"** — `build_airspace.py` schrijft per AIRAC de gewijzigde gebieden (nieuw/weg/grens/hoogte/tijden); bij het eerste bezoek na een nieuwe AIRAC vliegt de camera langs elk gebied met één zin; laatst geziene AIRAC in localStorage; geen wijzigingen → overslaan. Wordt een stap in #1. Vangnet: nep-diff (1 gebied verplaatst) + lege diff.
- **#25** · 5 SP · **Sonde-info anders tonen** — Christian 1 dec: kolomdiagram 'Boven de sonde' (FL/ft-schaal, smalle staven, verticale tekst) is verwarrend. Opties: lijst van boven naar onder (naam · klasse · grenzen, kleurblokje) met één hoogtebalk, of het profiel in de 3D-scène (doorsnede bestaat al). 2–3 varianten als screenshot, Christian kiest.
- **#26** · 4 SP · **Grote letters + hoog contrast standaard?** — Christian 1 dec vond het per ongeluk fijn. Uitzoeken: wat valt weg (minder tekst op labels/banner/sonde, UI ≤ ⅓), WCAG-winst, wordt 'normaal' dan de keuze in ⚙? Varianten staand + liggend.
- **#27** · 10 SP · **Toestel = sonde ('Streetview-mannetje')** — Christian 1 dec: toestel ergens neerzetten en overal in NL om je heen kijken (terrein, herkenningspunten, luchtruim boven je); verkleint het verschil kaart ↔ vliegen. Eerst mock/screenshots, samen met #21/#25.
- **#28** · 8 SP · **Mooiere toestelmodellen** — Christian 1 dec: 'vliegtuigmodel is lelijk' (blokkige motorkist). Zweef, motor, ballon herkenbaarder, laag polycount (procedureel of glTF < ±50 kB, geen textures), zelfde schaal en vlieggedrag. 2–3 varianten als screenshot. Samen met de hangaar (#33).

### Epic — "Waar ben ik?"-quiz (Christian 23 nov, OPDRACHT-23nov §E; dit ís de noordster: begrip toetsen zonder vliegvaardigheid)
- **#29** · *in behandeling: Boyd, 4 dec (zie STATUS)* · 8 SP · **Quizronde van 10** — stilstaan op een plek en hoogte uit de missiepool, luchtruim verborgen, alleen terrein + herkenningspunten. Meerkeuze (3–4): *in welk luchtruim zit je?* / *klaring nodig?* / *hoe hoog mag je hier zonder klaring?* Daarna faden de volumes in met de sonde-uitleg. Antwoorden uit dezelfde sonde-functie (geen tweede waarheid). Score lokaal. Ingang: menu, later tegel op #22. Vangnet: d_quiz (goed antwoord = sonde-uitkomst; 10 vragen zonder dubbele plek), 4 vormen.
- **#30** · 3 SP · **Oplopende moeilijkheid** — ronde 1 CTR/P/R, dan TMA-trappen en klasse, dan TRA/TSA, RMZ/TMZ, PJA; afleiders uit naburige gebieden.

### Epic — beloning en hangaar (ideeën Raquel; Christian 28 nov: plezier mag, het houdt mensen oefenen)
*Grens: beloningen alleen voor goed luchtruimgedrag, nooit voor vliegkunst; geen accounts, alles in localStorage zonder ID's.*
- **#31** · 3 SP · **5 sterren** — gehaald · zonder overtreding · strakke route · alle verplichte meldingen/klaringen gedaan · nergens binnen 200 ft van een grens. Oude scores (`l3d_sterren`, max 3) blijven geldig. Vangnet: d_stars (elke ster apart te halen en te missen), mission_report: 5 sterren haalbaar per vaste missie.
- **#32** · 6 SP · **Hoedentoren** — elke behaalde missie levert een goofy hoedje (sombrero, cowboyhoed, pet, kroon, pylon…), gestapeld op het toestel zoals in ARAM. Lowpoly, procedureel (geen assets/licenties), één mesh, max ±30 zichtbaar, alleen buitencamera; vrije zone voor labels groeit mee; uit te zetten in de hangaar. Vangnet: d_smooth_flight met 30 hoedjes, 4 vormen.
- **#33** · 6 SP · **Hangaar** — toestel + livery kiezen (3–4 kleurstellingen, vlieggedrag identiek), livery's vrijspelen met sterren, hoedjes aan/uit. Na #22.
- **#34** · 3 SP · **Voortgangscode** — missies, sterren, dag, hoedjes, livery als korte tekstcode met controlegetal; plakken op een ander apparaat = overzetten. QR alleen zonder externe bibliotheek. Geen server. Vangnet: export → wissen → import = zelfde stand; foute code → nette melding.

### Overig
- **#35** · 4 SP · **Bugregister** — script dat elke bug-regel in LOG koppelt aan een test in de suite. Eerst kantelen en knipperende lijnen (Christian: komen terug).
- **#36** · 6 SP · **Feedbackkanaal route A** — Worker → GitHub-issues, e-mail privé, "Vlieg je zelf?", + stappenplan Cloudflare/token voor Christian. (Christian 23 nov, OPDRACHT-23nov §I)
- **#37** · 3 SP · **Vindbaarheid 'educatie'** — blok 1 klaar op `wip/vindbaar-28nov` (metadata zonder spel/game, JSON-LD, over.html, robots, sitemap). **Wacht op Christians akkoord over over.html** (privacytekst 'verwerkingsverantwoordelijke'), dan mee live. Rest: favicon, manifest, mailtje IT. (OPDRACHT-23nov §J)
- **#38** · 1 SP · **UX-review door een losse subagent** — na elk zichtbaar blok (toegankelijkheid, beginnersgevoel). (Christian 23 nov, OPDRACHT-23nov §G)
- **#39** · 2 SP · **Cookieloze teller** — opties naast elkaar, Christian kiest; + privacytekst. (Christian 23 nov, OPDRACHT-23nov §F)

## P3 — koers en groter werk
### Epic — generator v2 (v1: docs/MISSIES.md)
*Elke stap: alleen missies die de vlucht-check halen; nooit generatorwerk tijdens het vliegen (d_gen_bg_idle, d_smooth_flight).*
- **#40** · 3 SP · **Leerdoel uit geraakte gebieden** — sonde langs de geplande route i.p.v. het doelgebied + plafond aan het aantal conflicten per niveau. Eerst: #41–#44 leunen erop.
- **#41** · 5 SP · **Smalle gangen** — keerpunt of route door een gang < 3 km tussen twee gebieden. Vangnet: elke gang-missie heeft een route met ≥ 300 m marge.
- **#42** · 2 SP · **RMZ/TMZ-oproep als opdracht** — ster alleen met de melding (koppelt aan #31).
- **#43** · 5 SP · **Tijdsgebonden missies** — CTR open/dicht met de missietijd; zelfde route, ander antwoord = het leerdoel. Na #14.
- **#44** · 10 SP · **Wind voor zweef/motor** — windvector per missie (drift), planner rekent ermee; ballon later. Na #40–#43.

### Epic — NOTAMs live in 3D via "Inloggen met EasyVFR" (besluit Christian 28 nov)
*De gebruiker logt zelf in bij EasyVFR (OAuth + PKCE, public client); zijn browser haalt de data bij de DYNAM public API; data alleen voor die gebruiker, token alleen in het geheugen, niets opslaan. Essential (gratis) = NOTAM-gebieden van vandaag zonder activeringsstatus; Live (betaald) = ook TRA/TSA-activering en andere dagen. Ingang: knop *EasyVFR koppelen* waar de app 'check NOTAMs' zegt.*
- **#45** · 2 SP · **Spike CORS/OAuth** — werkt de public API vanuit de browser op luchtruim3d.nl, welke redirect-URI, app zelf aanmaken of goedkeuring nodig? Inloggen doet Christian. **Wacht op EasyVFR** (Tim Peter, api@notambriefing.com; call voorgesteld 1–4 dec).
- **#46** · 8 SP · **NOTAM-laag bouwen** — één knop, OAuth-flow, NOTAM-gebieden (Q-regel/F-G-grenzen) als 3D-volumes met bron, tijd, verplichte attributie + links van EasyVFR, disclaimer. Series A, B, M én **Z** (sinds 26 nov 2026 NOF EHMC + EHAM samengevoegd; militair tijdelijk serie Z, later weer M; AIC A 04/2026). Vangnet: zonder login is de app identiek; token nooit in storage; `meta.unavailable`/`statusUncertainty` → nooit 'inactief'; 4 vormen.

### Overig
- **#47** · 5 SP · **Transition level uit het actuele weer** — idee Christian 28 nov. ENR 1.7 (AIRAC 12-2026): TA 3000 ft IFR / 3500 ft VFR in de hele Amsterdam FIR; TL op of boven 4000 ft AMSL, elk uur vastgesteld. Nog te verifiëren: tabel QNH → TL en een primaire, loginvrije QNH-bron (METAR via een Action). App: boven TA als FL tonen, TL in de HUD; bij twijfel 'vereenvoudigd'.
- **#48** · 3 SP · **RT bij naderen** — sondepaneel 'Wat doe je' is live (28 nov, d_rt_advice); rest: dezelfde tekst als melding bij naderen in de vliegmodus. (KNVvL RT-syllabus)
- **#49** · 5 SP · **Ballon realistischer** (OPDRACHT-21nov blok 6; 500 ft/min en missie langs een CTR al gedaan) — (a) traagheid: branden/dalen met ±10 s vertraging en uitloop, planner rekent ermee (vangnet: mission_report --fly, alle ballonmissies gehaald); (b) spike: AIP/SERA over ballonvaren en dagdeel (zonsopkomst/-ondergang), alleen opnemen wat in de bron staat.

## Wacht op anderen (geen werk voor ons tot er antwoord is)
- NOP Office (#11) · EasyVFR (#45) · EasyVFR 'server to server'-partnerverzoek (NOTAMs zonder login; waarschijnlijk betaald) · LVNL GIS (ticket GIS00000777, 28 nov: NOTAMs + activering voor een educatieve site? een ja gaat voor als primaire bron) · MyEAD alleen als NOP Office positief reageert (concept-mail aan ead.basic@eurocontrol.int in Christians Gmail; series bijwerken naar A/B/M/Z).
- Afgevallen (28 nov): Homebriefing (voorwaarden), EAD Basic (geen API), EasyVFR4-desktopapp.

## Ideeën (niet gepland, geen SP)
- Hapering na draaien staand↔liggend (A55 ±219 ms, 28 nov): alleen als het storend wordt (Christian). Opties: kort laadscherm of lichtere resize.
- BE/DE: grensstrook heeft geen landschap (Geofabrik-extract = alleen NL) → extracten van BE/DE toevoegen; labels eerst, DFS-AIP.
- LVNL-obstakellaag (masten, windmolens) · hoog contrast in de 3D-scène · IFR-naderingsgebieden (VAC) · doorsnede A→B · legenda/afkortingen.
- Highscorelijst met bijnaam (alleen na akkoord Christian + privacycheck) · anonieme terugkeer-gebeurtenissen (pas na juridische check) · IGC-import als lokale tool voor alleen Christian (niet op de site). (OPDRACHT-23nov §D–F)
- Gebruikerstest met zweefvliegers van Christians club (middag tijdens het winteronderhoud), pas als de site 'af' is: papieren kaart vs. app (Christian 28 nov).

## Nog te verifiëren (AIP)
- TRA/TSA-activering: planner en missies rekenen ze als altijd actief; echte status via AUP/UUP (#11–#13).
- Malden: model- en zweefvliegen nooit tegelijk (Christian, lokale afspraak; ENR 5.5 zegt niets) · Nistelrode: zweef + lier op één terrein, gelijktijdigheid onbekend.
- Ballon boven bebouwing: app rekent SERA.5005(f) (≥ 1000 ft boven het hoogste obstakel binnen 600 m); Nederlandse uitwerking/ontheffingen voor ballonlanding nog na te gaan.
- Niederrhein TMZ squawk/frequentie (DFS-AIP).

## Open vragen aan Christian
- Vught 's avonds onzichtbaar: niet te reproduceren (EHP29 is H24 en altijd actief). Zie je het nog, stuur een screenshot met tijd en modus.
- Verduidelijkingsmails bij feedback: per stuk goedkeuren of een vaste standaardvraag? (#36)
- GitHub Issues als backlog-werkvorm testen (23 nov): nog nodig nu BACKLOG.md de enige lijst is? Zo niet: schrappen.

## Niet doen (besluit Christian)
- 'Les van de week' uit de AIP (28 nov: flutidee).
- Betaalde device-testdienst (BrowserStack e.d.; 28 nov): liever schone code + klasse-tests (d_smooth_flight, #35) + meetlat ?fps=1.
- Voorbeeldcircuit en circuits per zweefveld · thermiek/zweven · MSFS-export · accounts met inloggen · cookiemelding · "spel"/"game" in metadata · IGC op de openbare site · AR-bril (apart project).
