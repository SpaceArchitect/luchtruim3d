# Backlog — de enige centrale lijst

**Volgorde (Christian 25 nov):** AIRAC-wissel → bugs → de rest, op prioriteit. Refinement door Claude, getoetst aan de noordster.
**Balans (Christian 1 dec):** niet alleen zweefvliegen/vliegmodus; elke sessie ook iets voor de kaart of voor motor/ballon.
**Vorm:** **Epic** = kopje zonder nummer. **Story** = één regel van hooguit 500 tekens: `- **#nr** · SP · **titel** — wat nog open is. Vangnet: … (bron, datum)`. Geschiedenis en wat al gedaan is horen in `docs/LOG.md`, niet hier. Een story past in één sessie (≤ ±10 SP); groter → opsplitsen.
**Klaar = schrappen**, niet afvinken: geen "*live …*" of "*klaar …*" voor een story laten staan; wel één regel in LOG. Deels klaar → alleen het open deel laten staan. `python tools/check_backlog.py` bewaakt dit (Action `docs-check`).
**Nummers** zijn vast en worden niet hergebruikt; nieuw punt = volgend vrij nummer (**nu #117**).
**SP** = schatting in % van de weeklimiet (1 SP = 1%). Nieuwe feedback (chat, app, testers, issues met label `feedback`) komt hier binnen.

## Top 5 nu
1. **#101** fps-daling sinds landschap · 2. **#99** ⚙-menu opschonen: dubbele en nutteloze knoppen weg (Christian 8 dec) · 3. **#102** Loonse en Drunense Duinen · 4. **#15** missies heel NL (vóór Mexico 15 dec) · 5. **#103** volgorde/soorten missies · daarna #97/#98
1. **#99** ⚙-menu: standaard maken (na Christians ja) · 2. **#101** fps meten op de A55 · 3. **#15** missies heel NL (vóór 15 dec) · 4. **#103** soorten missies · 5. **#112** één bodemlaag, dan #102

## P0 — gaat altijd voor
- **#1** · 3 SP · **AIRAC-wissel (terugkerend, nooit schrappen)** — elke 28 dagen (do). Eerstvolgende **24 dec 2026** (AMDT 13-2026), daarna 21 jan, 18 feb, 18 mrt 2027. Eerst checken of data/eaip en data/lvnl die dag echt ververst zijn. Stappen: CLAUDE.md (Testen), plus footer en `README.md`. (Christian 25 nov, 2 dec)
- **#2** · 2 SP · **Opruimronde (terugkerend, direct na elke AIRAC-wissel)** — ongebruikte tools, workflows (o.a. `data-osm.yml`, vervangen door data-osm-pbf), dode code, verouderde docs en wip-branches weg; BACKLOG/CLAUDE.md inkorten, LOG per maand archiveren. Suite groen vóór live. Eerstvolgende na 24 dec. (Christian 2 dec)
- **#3** · — · **Kapotte data-actie of live-bug** — altijd eerst. (CLAUDE.md)

## P1 — nu
### Bugs
- **#101** · 3 SP · **Kleine fps-daling sinds live-gang landschap** — 'merkbaar, niet heel storend' (PR 66). Meten op de A55 met ?fps=1, landschap aan/uit en per onderdeel (reliëf, boom-instanties, boskaart-render target, bodemshader); grootste post goedkoper. Doel: niveau van vóór 8 dec, stabiel 30 fps. Vangnet: d_smooth_flight, d_no_new_gpu, evt. frametijd-budget per onderdeel. (Christian 8 dec)
- **#101** · 2 SP · **Kleine fps-daling sinds live-gang landschap** — meetstand `?fps=lab` (PR 78): Christian meet op de A55 per onderdeel (bomen, reliëf, DPR); daarna het zwaarste onderdeel lichter. Doel: stabiel 30 fps. Vangnet: d_fps_lab, d_smooth_flight, d_no_new_gpu. (Christian 8 dec)
- **#5** · 4 SP · **Pieken na ▶ (A55: 25–42 ms)** — open: (1) ±400 draw calls per frame → samenvoegen/instancing; (2) opwarmen onder het laadscherm afmaken (`compileAsync` met echte scène en mist, `initTexture()` voor elke textuur, één render met `frustumCulled=false`); (3) geen materiaalwissels tijdens het vliegen; evt. DPR ≤ 2. Samen met #101. (Christian 28 nov, 8 dec)
- **#115** · 2 SP · **Ballonplanner kent de RMZ niet** — 9 dec (#15): ballon naar Twello dreef de RMZ Teuge in (app: 'zonder oproep'), planner keurde het plan goed. Planner moet RMZ meenemen (of de ballon roept op). Vangnet: mission_report --fly --ac balloon.
- **#116** · 2 SP · **Testpoort: shards tegen de 60 min** — 9 dec: p7l 2/3 (PR 75) en desk 2/3 (PR 74) afgebroken op de tijdslimiet zonder rode test. Vier shards per vorm of zware tests eigen job. Vangnet: duur per shard in de log.
- **#7** · 3 SP · **UI liggend ≤ ⅓** — Christian + Raquel 28 nov: 'te veel tekst, te weinig omgeving'. Open: statusregel loopt over naar 2 regels, tijdknop over de frequentiechip. Vangnet: t_overlap/d_ui_states liggend.
- **#103** · 3 SP · **Volgorde en soorten missies onduidelijk** — ontwerp `docs/ONTWERP-103.md`: Missies · Oefenvluchten (eigen kopje, eigen nummers) · Dagopdracht (alleen startscherm); 'Uitdaging' verdwijnt. Wacht op Christians ja op de namen, dan varianten + UX-ronde. Samen met #88b. (Christian 8 dec)
- **#93** · 2 SP · **Eindmelding past niet op de kleine iPhone en liggend** — gebouwd op `claude/93-eindmelding` (ontwerp `docs/ONTWERP-93.md`, d_stars_fit); PR na Christians ja.

### Epic — Heel NL (vóór Mexico 15 dec: 11–14 dec test Christian)
- **#15** · 5 SP · **Missies heel NL** — open: Texel (CTR > 18 km), Zuid-Limburg (TMA laag + hoog terrein + bebouwing: nog geen startpunt), Twente (ATZ-regel eerst uit de AIP), Eelde/PJA (wacht op #13). Eén leerdoel per missie. Vangnet: mission_report --fly --ids.
- **#16** · 6 SP · **Herkenningspunten heel NL** — bruggen, knooppunten, velden, hoge bouwwerken, steden/dorpen per tegel (data-osm-nl), dichtheid per zoomniveau; ook Nelson Mandelabrug en Maasbrug Venlo. Vangnet: d_bridges/d_landmarks. (Christian 26 nov)

### Epic — live status militaire gebieden (TRA/TSA/EHR, evt. PJA)
*Christian 28 nov: live status met disclaimer 'de vlieger blijft zelf verantwoordelijk voor NOTAMs en AUP/UUP'. Nooit "inactief" tonen.*
- **#11** · 1 SP · **Spike publieke NOP** — stap 1 (9 dec): voorwaarden verbieden verspreiden zonder schriftelijke toestemming → no-go tot toestemming. Wacht op Christian: mail `docs/concept-mail-nop.md` versturen. Daarna: techniek (GWT-RPC of NM B2B) en vangnet tegen stil breken.
- **#12** · 4 SP · **Action data-aup** — alleen bij go uit #11: EAUP dagelijks na ±16 UTC, EUUP's hooguit 1×/uur, alleen EH. Vangnet: elke AUP-naam gekoppeld aan een volume.
- **#13** · 5 SP · **Status in de app** — alleen bij go: bron, geldig-tijd, opgehaald-tijd + disclaimer 'LVNL is leidend'. Nooit 'inactief'/'vrij'; kort op label/chip ('niet in EAUP 06:00 · check zelf'), aantikken = volledige zin ('lijkt vrij, kan alsnog actief worden: check zelf vóór vertrek'); volume gedimd, nooit groen; ontbreekt of > 24 u oud → zeggen. Planner rekent TRA's als actief. Vangnet: nooit-inactief, oude data, 4 vormen. (Christian 8 dec)

## P2 — daarna
### Epic — Procedureel landschap
- **#102** · 3 SP · **Loonse en Drunense Duinen** — poging 1 (duinveld in de shader, bolletjes weg; branch `claude/102-stuifzand`) afgekeurd 9 dec: 'lagen op lagen, nét niet'. Oorzaak: zand, heide en bos zijn losse platte lagen over elkaar. Eerst één bodemlaag per plek (#112), dan opnieuw. Varianten naar Christian. (Christian 8 + 9 dec)
- **#19** · 4 SP · **Terrein als geometrie: rest** — open: luchtruim-GND op het maaiveld bij hoge terreinen, ballonplanner 1000 ft boven bebouwing t.o.v. maaiveld, hoge randen buiten het raster. Vangnet: d_relief.
- **#20** · 3 SP · **Bodemsoorten: rest** — open: kustduinen als eigen OSM-klasse (natural=dune) i.p.v. alleen uit het hoogteraster. Vangnet: d_relief, d_smooth_flight.

### Epic — Nederland moet op Nederland lijken ('MSFS 2004-stijl', Christian 8 dec)
*Stijgende lijn, niet alles tegelijk. Grens = de Samsung A55: elke stap meten met ?fps=1 en alleen houden als het binnen het fps-budget past (#101). Doel blijft begrip: herkenbare landmarks helpen de vlieger zich te oriënteren.*
- **#107** · 2 SP · **Plan + fps-budget voor herkenbaar NL** — 'huizen lijken niet op huizen, bruggen niet op bruggen'. Na #101 meten wat de A55 over heeft; dan kleine stappen met vóór/na-screenshot: huizen met zadeldak/rijtjes, echte rivierbruggen (Waalbrug), torens als herkenningspunt, kassen/dijken. NL2000 alleen na schriftelijke toestemming (mail 8 dec). Samen met #16. Vangnet: d_no_new_gpu. (Christian 8 dec)
- **#108** · 3 SP · **Zweefvliegvelden zien er hetzelfde uit** — Terlet en Malden zien er heel anders uit: één 'zweefveld-look' (gras, kruis/strip, lierbaan, open plek, label), los van REGION of tegel. Vangnet: screenshot Malden/Terlet/tegelveld. (Christian 8 dec)
- **#109** · 4 SP · **Taxibanen en platformen** — OSM aeroway=taxiway/apron per tegel, gedempt grijs, onder de baan. Vangnet: d_relief, d_no_new_gpu. (Christian 8 dec)
- **#110** · 3 SP · **Heide moet op heide lijken** — Christian 8 dec. Paars-bruine plekkerige ondergrond met graspollen, losse berkjes/jeneverbes, overgang naar bos; Veluwe/Strabrechtse Heide/Malden als ijkpunt. Samen met #102 (stuifzand). Varianten naar Christian. Vangnet: d_relief, fps A55. (Christian 8 dec)
- **#112** · 3 SP · **Laag en horizontaal kijken oogt onecht** — Christian 9 dec (camera op 0°, 150 ft bij Terlet): bomen 6× overdreven hoog, platte bodemlagen op elkaar. Bomen dichtbij minder overdrijven; één bodemlaag per plek. Vangnet: screenshot laag + d_no_zfight.
- **#113** · 1 SP · **Bomen in de verte** — onder/naast het toestel opgelost (PR 83, d_trees_around). Open: goedkope verre bomen (stippels) voorbij ±8 km. Grens: fps A55 (#101). (Christian 9 dec)
- **#114** · 3 SP · **ASML en PSV-stadion herkenbaar als bijzonder gebouw** — Christian 9 dec: 'hoezo zijn ASML en het PSV-stadion geen bijzondere gebouwen?' Ze staan er als 3D-herkenningspunt, maar zijn niet herkenbaar. Model verbeteren (stadion met dak, ASML-campus en -toren), daarna per regio meer. Vangnet d_lm_size, d_no_new_gpu.
### Epic — Rust in beeld (Christian 5 dec: 'alle luchtruimen zichtbaar zonder te overprikkelen')
*Principe: alles bestaat, de nadruk volgt relevantie. Dichtbij en op jouw hoogte scherp; ver weg alleen omtrek; meldingen alleen voor wat jij moet doen.*
- **#97** · 4 SP · **Vervaging in vliegen én kaart** — ontwerp `docs/ONTWERP-97.md` (4 varianten). Vragen: ook in de kaart, 12/35 km goed op een telefoon, botst het met 'gevaren reiken verder'? Volgens `docs/UX-TESTEN.md`, samen met #98/#99. Vangnet: d_dist_fade, d_hatch_fade. (Christian 7 dec)
- **#70** · 1 SP · **Afstandsvervaging: oordeel Christian** — vliegend vervagen randen en vullingen 12 → 35 km (d_dist_fade). Open: zijn oordeel op de telefoon; evt. drukte meten per scherm. Gaat op in #97.
- **#71** · 2 SP · **Vrijstellingen per toestel uit de AIP: rest** — open: lierstart-tip (transponder pas aan na loskoppelen, ENR 1.6), paraglider/paramotor-vrijstelling TMZ (ENR 1.2 §4) zodra die toestellen komen. Vangnet: per regel een test zoals d_tmz_glider_free.

### Epic — UI: less is more
- **#99** · 2 SP · **⚙-menu opschonen** — op `claude/99-menu` standaard (`?menu=kort` = vorige): Lezen bovenaan (Aa weg), Luchtruim Alles · CTR/TMA · Uit (Uit = was Relaxmodus) + per soort, Landschap Rustig/Rijk, alles als knoppen (één stijl), Leren zichtbaar, sombrero-easter egg i.p.v. hoedjes. Open: Christians ja op de preview, dan PR + live. Vangnet d_menu_schoon, d_sombrero.
- **#98** · 1 SP · **Grote letters en hoog contrast** — besluit 9 dec: in ⚙ bovenaan op elk toestel, Aa weg (#99). Meting d_contrast (PR 77): alle UI-tekst ≥ 4,5:1. Open: randen vinkjes/segmenten ≥ 3:1 (1.4.11) meten.
- **#81** · 3 SP · **Testpanel 6 dec: rest** — open: emoji in HUD/missievak → lijn-iconen, sondelade op p7 standaard ingeklapt, ✕ bij toestel wisselen op 320 px, labels aan de schermrand afgekapt, jargon in de sonde; daarna testpanel opnieuw.
- **#77** · 2 SP · **Minder knoppen: rest** — lagen per soort als één balk, hoedjes/relax heroverwegen. Gaat op in #99.
- **#75** · 4 SP · **UI ≤ 33% ook op klein staand** — uitzondering 38% (< 360 px) vervalt (Christian 5 dec). Eerst meten wat op de SE het meest kost, dan kleiner, dan grens in t_overlap/d_ui_states naar 0.33 in dezelfde PR.
- **#83** · 3 SP · **Routebriefing-lade ≤ ⅓ + 'Vlieg mee' met het echte toestel** — lade inklappen tot titel + hoogteprofiel, gladdere lijnen. *Claim: claude_boyd.* Vangnet: lade ≤ ⅓ per vorm, d_route_briefing. (Christian 5 dec)

### Epic — UX-flow en spel
- **#104** · 3 SP · **Les-link: eigen lessen terugzien en aanpassen** — 'Mijn lessen' in de lesmaker (localStorage, alleen dit toestel, geen ID's, geen server); op elke les-link 'Aanpassen' = lesmaker met die plekken (ook voor een collega-instructeur). De link blijft de enige drager. Samen met #99. Vangnet: maken → herladen → terugzien → aanpassen → nieuwe link = zelfde les + wijziging. (Christian 8 dec)
- **#88b** · 3 SP · **Campagne** — rondleiding → sneltoetsen → oplopend moeilijk per toestel; overzicht en 4/5-poort zijn live. Eerst ontwerpnotitie (bestaand element eerst). (Christian 6 dec)
- **#23** · 2 SP · **Rondleiding bij het eerste bezoek** — de rondleiding staat als tegel; open: nieuw bezoek → automatisch, 'Sla over' altijd zichtbaar, gezien in localStorage. Vangnet: nieuw → rondleiding, terugkerend → keuzescherm.
- **#24** · 5 SP · **"Wat is er veranderd?"** — `build_airspace.py` schrijft per AIRAC de gewijzigde gebieden; eerste bezoek na een nieuwe AIRAC: camera langs elk gebied met één zin. Wordt een stap in #1. Vangnet: nep-diff + lege diff.
- **#25** · 5 SP · **Sonde-info anders tonen** — kolomdiagram 'Boven de sonde' is verwarrend (Christian 1 dec). Varianten: lijst boven→onder met één hoogtebalk, of profiel in de 3D-scène. Christian kiest.
- **#27** · 10 SP · **Toestel = sonde ('Streetview-mannetje')** — toestel neerzetten en overal om je heen kijken; eerst mock/screenshots. (Christian 1 dec)
- **#28** · 8 SP · **Mooiere toestelmodellen** — keuze Christian 5 dec: zweef A (Arcus/Nimbus/Duo Discus-achtig), motor A (Cessna/Pipistrel-achtig), ballon gladder. *In behandeling: Boyd (PR 19).* Vangnet: zelfde schaal en vlieggedrag.
- **#30** · 3 SP · **Quiz: oplopende moeilijkheid** — CTR/P/R → TMA-trappen en klasse → TRA/TSA, RMZ/TMZ, PJA; afleiders uit naburige gebieden.
- **#33** · 6 SP · **Hangaar** — toestel + livery kiezen (vlieggedrag identiek), livery's vrijspelen met sterren, hoedjes aan/uit.
- **#85** · 1 SP · **Hoedjes alleen op 1 april** — op 1 april aan, elke dag zonder hoed beginnen, eerste hoed na de eerste gehaalde missie, max 5–6. Vangnet: d_hats met gesimuleerde datum. (Christian 5 dec)
- **#78** · 6 SP · **Scorebord uitdaging van vandaag** — nickname per inzending, geen IP's bewaren, woordenlijst LDNOOBW in de Worker + meldknop, missie van de dag vastleggen bij eerste opvraag. Via de Worker van #36. (Christian 5 dec)

### Overig
- **#64** · 1 SP · **Mijlpaal: delen met de RT-groep** — Claude geeft een seintje als de app klaar is: eerste indruk op de telefoon goed (#7), testpoort groen, feedbackweg (#36), disclaimer. Hele club: na heel NL en de rondleiding (#23); informatieavond feb/mrt. (Christian 3 dec)
- **#36** · 6 SP · **Feedbackkanaal route A** — Worker → GitHub-issues, e-mail privé, "Vlieg je zelf?", + stappenplan Cloudflare/token voor Christian. (OPDRACHT-23nov §I)
- **#37** · 3 SP · **Vindbaarheid 'educatie'** — klaar op `wip/vindbaar-28nov` (over.html, robots, sitemap, JSON-LD). **Wacht op Christians akkoord over over.html** (privacytekst). Rest: favicon, manifest. (OPDRACHT-23nov §J)
- **#39** · 2 SP · **Cookieloze teller** — opties naast elkaar, Christian kiest; + privacytekst. (OPDRACHT-23nov §F)
- **#60** · 0,5 SP · **Oude branches eenmalig opruimen** — voorstel ligt bij Christian (sessiebranches eerst als tag `archief/…`); na zijn ja een eenmalige workflow, daarna houdt #2 het bij.
- **#91** · 3 SP · **PR-strategie en concepten (outreach)** — concepten klaar voor zijn akkoord; overleg zo 13 dec (`docs/PR-STRATEGIE.md`). Niets gaat weg zonder zijn ja. (issue 43)
- **#68** · 1 SP · **Bron standaard-kruishoogte 2000 ft** — verifiëren (zweefvliegopleiding.nl via pc, KNVvL/AOPA-lesstof); bij afwijking alleen CRUISE aanpassen. (Christian 5 dec)
- **#69** · 2 SP · **d_missions_flown ballon lokaal rood (bvught)** — in CI groen, lokaal rood; test mag niet van machinesnelheid afhangen. (5 dec)
- **#38** · 1 SP · **UX-review door een losse subagent** — na elk zichtbaar blok. (OPDRACHT-23nov §G)

## P3 — koers en groter werk
- **#54** · 8 SP · **Refactor stap 2: ES-modules** — `js/`-modules (sim, render, ui, missies, meldingen), native `type="module"`, geen bundler; per module wanneer een story dat deel raakt. Vangnet: suite groen per stap.
- **#100** · 4 SP · **Akkers en grasland uit OSM** — lage prio ('biljardbord is prima'): echte percelen (farmland/meadow/orchard) per tegel, gedempt. Eerst grootte meten. Vangnet: d_landcover. (Christian 8 dec)
- **#47** · 5 SP · **Transition level uit het actuele weer** — TA 3500 ft VFR, TL ≥ 4000 ft elk uur (ENR 1.7). Te verifiëren: tabel QNH → TL en een loginvrije QNH-bron. (Christian 28 nov)
- **#49** · 5 SP · **Ballon realistischer** — traagheid (±10 s vertraging), planner rekent ermee; spike AIP/SERA over ballonvaren en dagdeel. Vangnet: alle ballonmissies gehaald.

### Epic — generator v2 (v1: docs/MISSIES.md)
*Alleen missies die de vlucht-check halen; nooit generatorwerk tijdens het vliegen.*
- **#40** · 3 SP · **Leerdoel uit geraakte gebieden** — sonde langs de geplande route + plafond aan het aantal conflicten per niveau. Basis voor #41–#44.
- **#41** · 5 SP · **Smalle gangen** — route door een gang < 3 km tussen twee gebieden. Vangnet: ≥ 300 m marge.
- **#42** · 2 SP · **RMZ/TMZ-oproep als opdracht** — ster alleen met de melding.
- **#43** · 5 SP · **Tijdsgebonden missies** — CTR open/dicht met de missietijd: zelfde route, ander antwoord.
- **#44** · 10 SP · **Wind voor zweef/motor** — windvector per missie, planner rekent ermee. Na #40–#43.

### Epic — NOTAMs live in 3D (FAA NMS-API of "Inloggen met EasyVFR"; besluit Christian 28 nov, verbreed 8 dec)
*Gebruiker logt zelf in (OAuth + PKCE), token alleen in het geheugen, niets opslaan.*
- **#45** · 2 SP · **Spike CORS/OAuth** — werkt de public API vanuit de browser, welke redirect-URI? **Wacht op EasyVFR** (Tim Peter).
- **#105** · 3 SP · **Vergelijking FAA ↔ officiële NOTAMs (EH)** — Action haalt een week dagelijks de FAA-NOTAMs voor EHAA en EH-velden op (NMS-testomgeving, secrets `NMS_CLIENT_ID`/`NMS_CLIENT_SECRET`, max 1 request/3 min; zie KENNIS). Christian legt er een paar keer EasyVFR/Homebriefing naast (handmatig, nooit automatisch). Uitkomst in LOG: welke series/soorten ontbreken → go/no-go FAA als bron voor #46. (Christian 8 dec)
- **#46** · 8 SP · **NOTAM-laag bouwen** — NOTAM-gebieden als 3D-volumes met bron, tijd, attributie, disclaimer; series A, B, M en Z. Vangnet: zonder bron/login identiek; token nooit in storage; nooit 'inactief'; geldig-tijd en opgehaald-tijd zichtbaar.

## Wacht op anderen (geen werk voor ons tot er antwoord is)
- FAA test-key (#105, toegezegd 8 dec) · EasyVFR (#45) · EasyVFR server-to-server-partnerverzoek · LVNL GIS (ticket GIS00000777) · MyEAD alleen als NOP Office positief reageert.
- Afgevallen (28 nov): Homebriefing, EAD Basic, EasyVFR4-desktopapp.

## Ideeën (niet gepland, geen SP)
- Hapering na draaien staand↔liggend (A55 ±219 ms): alleen als het storend wordt.
- BE/DE: grensstrook zonder landschap → extracten van BE/DE; labels eerst, DFS-AIP.
- LVNL-obstakellaag · hoog contrast in de 3D-scène · IFR-naderingsgebieden · legenda/afkortingen.
- Voortgang op meerdere apparaten zonder account (was #90; overzetcode volstaat).
- Anonieme terugkeer-gebeurtenissen (na juridische check) · IGC-import lokaal.
- Gebruikerstest met Christians zweefclub: papieren kaart vs. app (#64).

## Nog te verifiëren (AIP)
- TRA/TSA-activering: nu altijd actief gerekend (#11–#13).
- Malden: model- en zweefvliegen nooit tegelijk (lokale afspraak) · Nistelrode: zweef + lier, gelijktijdigheid onbekend.
- Ballon boven bebouwing: SERA.5005(f); Nederlandse uitwerking nog na te gaan.
- Niederrhein TMZ squawk/frequentie (DFS-AIP).

## Open vragen aan Christian
- Vught 's avonds onzichtbaar: niet te reproduceren. Zie je het nog, stuur een screenshot met tijd en modus.
- Verduidelijkingsmails bij feedback: per stuk goedkeuren of een vaste standaardvraag? (#36)
- GitHub Issues als backlog-werkvorm (23 nov): nog nodig nu BACKLOG.md de enige lijst is? Zo niet: schrappen.

## Niet doen (besluit Christian)
- 'Les van de week' uit de AIP · betaalde device-testdienst.
- Voorbeeldcircuit en circuits per zweefveld · thermiek/zweven · MSFS-export · accounts met inloggen · cookiemelding · "spel"/"game" in metadata · IGC op de openbare site · AR-bril (apart project).
