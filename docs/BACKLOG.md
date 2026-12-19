# Backlog — de enige centrale lijst

**Volgorde (Christian 25 nov):** AIRAC-wissel → bugs → de rest, op prioriteit. Refinement door Claude, getoetst aan de noordster.
**Balans (Christian 1 dec):** niet alleen zweefvliegen/vliegmodus; elke sessie ook iets voor de kaart of voor motor/ballon.
**Vorm:** **Epic** = kopje zonder nummer. **Story** = één regel van hooguit 500 tekens: `- **#nr** · SP · **titel** — wat nog open is. Vangnet: … (bron, datum)`. Geschiedenis en wat al gedaan is horen in `docs/LOG.md`, niet hier. Een story past in één sessie (≤ ±10 SP); groter → opsplitsen.
**Klaar = schrappen**, niet afvinken: geen "*live …*" of "*klaar …*" voor een story laten staan; wel één regel in LOG. Deels klaar → alleen het open deel laten staan. `python tools/check_backlog.py` bewaakt dit (Action `docs-check`).
**Nummers** zijn vast en worden niet hergebruikt; nieuw punt = volgend vrij nummer (**nu #145**).
**SP** = schatting in % van de weeklimiet (1 SP = 1%). Nieuwe feedback (chat, app, testers, issues met label `feedback`) komt hier binnen.

## Top 5 nu
1. **#1** AIRAC-wissel 24 dec (voorproef data/eaip-next) · 2. **#124** terrein: keuze Christian (`docs/ONTWERP-124.md`) · 3. **#46** NOTAMs: productietoegang + waarschuwing vliegend · 4. **#101/#5** fps A55 · 5. **#15** Texel (villages)

## P0 — gaat altijd voor
- **#1** · 3 SP · **AIRAC-wissel (terugkerend, nooit schrappen)** — elke 28 dagen (do). Eerstvolgende **24 dec 2026** (AMDT 13-2026), daarna 21 jan, 18 feb, 18 mrt 2027. Eerst checken of data/eaip en data/lvnl ververst zijn; vooraf: Action data-eaip met edition=next → data/eaip-next (18 dec). **24 dec:** Lelystad-tijden (hrsTxt EHLE*), LOG 18 dec. Stappen: CLAUDE.md (Testen), plus footer en `README.md`. (Christian 25 nov)
- **#2** · 2 SP · **Opruimronde (terugkerend, direct na elke AIRAC-wissel)** — ongebruikte tools, workflows (o.a. `data-osm.yml`), dode code, oude docs/wip-branches weg; BACKLOG/CLAUDE.md inkorten, LOG per maand archiveren. Suite groen vóór live. (Christian 2 dec)
- **#3** · — · **Kapotte data-actie of live-bug** — altijd eerst. (CLAUDE.md)

## P1 — nu
### Bugs
- **#140** · 1 SP · **Tik op een volume toont het verkeerde volume (vliegend)** — gebouwd 19 dec (PR 156, d_tap_volume): aangetikt = eerste zichtbare treffer bovenaan. Open: Christians test op mobiel na live. (Christian 19 dec)
- **#141** · 2 SP · **Polders (Beemster) onder water** — gaten-fix in de pijplijn klaar (PR 156; 401 vlakken met gaten), maar níet de oorzaak: nieuwe tegels (data/osm-nl-dorpen) hebben nog een watervlak 'Beemster' + een naamloos vlak over Beemster/Schermer/Purmer zonder gaten. Filter = alles met `water=*` (osm_pbf_tiles). Volgende: tags opvragen via data-probe (Overpass is_in 52.55,4.91), dan filter aanscherpen + test droogmakerijen (patch). (Maxwell 17 dec)
- **#138** · 1 SP · **Scherm gaat slapen tijdens vliegen (issue 150)** — Wake Lock gebouwd 18 dec (develop). Open: Christian test op zijn telefoon (≥ 5 min vliegen zonder aanraken). Vangnet d_wake_lock.
- **#101** · 2 SP · **fps A55** — meting 9 dec in LOG. Melding + ▶ 141–216 ms zonder nieuwe shaders → vermoedelijk Vulkan-pipeline (gemarkeerde staat): mee-opwarmen. Vangnet: test 'geen nieuwe tekenstaat na ▶' (shader+blend+diepte bij laden vastleggen).
- **#5** · 4 SP · **Pieken na ▶ (A55: 25–42 ms)** — open: (1) ±750 draw calls (doel ≤ 300, test in CI) → samenvoegen/instancing; (2) opwarmen afmaken (compileAsync scène+mist, initTexture, render zonder culling); (3) geen materiaalwissels tijdens het vliegen. (Christian 28 nov)
- **#124** · 5 SP · **Terrein laag bij de grond onecht** — **keuze A** (Christian 19 dec, `docs/ONTWERP-124.md`): A1 meeschuivend grondraster + A2 bodemmasker klaar als `docs/ONTWERP-124-A1A2.patch` (lokaal groen, incl. d_ground_follows) → eigen PR + preview → A55-meting (?fg=0 = oud) → A3 LOD objecten (2 SP). Vangnet: d_ground_follows (grond = terrM), d_no_new_gpu, fps A55. (Christian 9 dec)
- **#103** · 3 SP · **Volgorde en soorten missies onduidelijk** — ontwerp `docs/ONTWERP-103.md` (akkoord Christian 9 dec) → varianten + UX-ronde. Samen met #88b. (Christian 8 dec)
- **#130** · 1 SP · **Routeplanner: route opslaan/delen als PDF** — melding midden-onder, klikbeveiliging en 'Vorige route' klaar 12 dec; deellink bestaat al; PDF? Eerst vragen of de link volstaat. (issue 130)

### Epic — Heel NL
- **#15** · 3 SP · **Missies heel NL** — open: Texel (12 dec onderzocht: vanaf het noorden te dicht op de PJA, andere kanten kruisen hem niet → doel ten noorden van de PJA nodig, bv. De Cocksdorp; dorpen (OSM village) staan niet in de tegels/plaatsen.txt → eerst osm_pbf_tiles + data-osm-nl uitbreiden met villages; starten boven water: opt-in water:true ±12 km van land), Eelde/PJA (wacht op #13). Vangnet: mission_report --fly --ids.
- **#16** · 6 SP · **Herkenningspunten heel NL** — bruggen, knooppunten, velden, hoge bouwwerken, steden/dorpen per tegel (data-osm-nl), dichtheid per zoomniveau; ook Nelson Mandelabrug en Maasbrug Venlo. Vangnet: d_bridges/d_landmarks. (Christian 26 nov)

### Epic — live status militaire gebieden (TRA/TSA/EHR, evt. PJA)
*Christian 28 nov: live status met disclaimer 'de vlieger blijft zelf verantwoordelijk voor NOTAMs en AUP/UUP'. Nooit "inactief" tonen.*
- **#11** · 1 SP · **NOP: toestemming** — techniek opgelost (#12, headless, 12 dec). Open: voorwaarden verbieden verspreiden zonder schriftelijke toestemming; mail NOP Office 9 dec. Christian: vanaf 23 dec tonen, ook zonder antwoord; weigering → eerst naar hem.
- **#12** · 1 SP · **Action data-aup** — live 12 dec (data-aup elk uur 06–20 UTC → data/aup). Open: EAUP van morgen staat niet in de publieke lijst (draft-dienst?), EUUP vervangt of vult aan → nalezen (ATFCM Users Manual). Vangnet: exit 2 bij lege tabel, onbekende namen gemeld.
- **#13** · 1 SP · **EAUP/EUUP in de app: live-gang** — gebouwd 18 dec (PR 156, d_aup_status): sonde toont gepland/niet gepland met bron, uitgifte- en ophaaltijd; niet gepland = gedimd; oud/fout = 'ga uit van actief'. Gaat vanzelf aan op 23 dec 00:00 lokaal (eerder: `?aup=1`). Open: live zetten, Christians blik op de tekst. (Christian 8 dec)

## P2 — daarna
### Epic — Procedureel landschap
- **#19** · 4 SP · **Terrein als geometrie: rest** — open: luchtruim-GND op het maaiveld bij hoge terreinen, ballonplanner 1000 ft boven bebouwing t.o.v. maaiveld, hoge randen buiten het raster. Vangnet: d_relief.
- **#20** · 3 SP · **Bodemsoorten: rest** — open: kustduinen als eigen OSM-klasse (natural=dune) i.p.v. alleen uit het hoogteraster. Vangnet: d_relief, d_smooth_flight.

### Epic — Nederland moet op Nederland lijken ('MSFS 2004-stijl', Christian 8 dec)
*Stijgende lijn, niet alles tegelijk. Grens = de Samsung A55: elke stap meten met ?fps=1 en alleen houden als het binnen het fps-budget past (#101). Doel blijft begrip: herkenbare landmarks helpen de vlieger zich te oriënteren.*
- **#107** · 2 SP · **Plan + fps-budget voor herkenbaar NL** — Na #101 meten wat de A55 over heeft; dan kleine stappen met vóór/na: zadeldaken/rijtjes, Waalbrug, torens, kassen/dijken. NL2000 alleen met schriftelijke toestemming; met #16. Vangnet: d_no_new_gpu. (Christian 8 dec)
- **#108** · 3 SP · **Zweefvliegvelden zien er hetzelfde uit** — Terlet en Malden zien er heel anders uit: één 'zweefveld-look' (gras, kruis/strip, lierbaan, open plek, label), los van REGION of tegel. Vangnet: screenshot Malden/Terlet/tegelveld. (Christian 8 dec)
- **#109** · 4 SP · **Taxibanen en platformen** — OSM aeroway=taxiway/apron per tegel, gedempt grijs, onder de baan. Vangnet: d_relief, d_no_new_gpu. (Christian 8 dec)
- **#110** · 3 SP · **Heide moet op heide lijken** — Paars-bruin plekkerig met graspollen, berkjes/jeneverbes, overgang naar bos; ijkpunt Veluwe/Malden. Samen met #102 (stuifzand). Varianten naar Christian. Vangnet: d_relief, fps A55. (Christian 8 dec)
- **#113** · 1 SP · **Bomen in de verte** — onder/naast het toestel opgelost (PR 83, d_trees_around). Open: goedkope verre bomen (stippels) voorbij ±8 km. Grens: fps A55 (#101). (Christian 9 dec)
- **#117** · 3 SP · **Efteling herkenbaar** — nu generiek kasteeltje op een schijf. Vanuit de lucht: Vonderplas + Pagode, achtbanen, Symbolica, parkeerterreinen; parkvlak uit OSM, geen bomen op paden. Lowpoly. Vangnet d_lm_size, d_no_new_gpu.
- **#118** · 4 SP · **Herkenningspunten: één systeem voor heel NL** — één datalijst + één vormenbibliotheek (REGION-LM, TOER); kunstmatige schijven weg (Christian 9 dec); Efteling/Malden: OSM-vorm. Vangnet: d_landmarks, d_lm_size, fps A55.
- **#119** · 5 SP · **Herkenningspunten landelijk uit OSM** — na #118: per tegel stadions, torens > 60 m, watertorens, molens, centrales uit data-osm-nl; dichtheid per zoomniveau. Samen met #16. Vangnet: d_tiles_landmarks, d_label_budget.
### Epic — Rust in beeld (Christian 5 dec: 'alle luchtruimen zichtbaar zonder te overprikkelen')
*Principe: alles bestaat, de nadruk volgt relevantie. Dichtbij en op jouw hoogte scherp; ver weg alleen omtrek; meldingen alleen voor wat jij moet doen.*
- **#97** · 4 SP · **Vervaging in vliegen én kaart** — ontwerp `docs/ONTWERP-97.md` (4 varianten). Vragen: ook in de kaart, 12/35 km op een telefoon, 'gevaren reiken verder'? Volgens UX-TESTEN, met #98/#99. Vangnet: d_dist_fade, d_hatch_fade. (Christian 7 dec)
- **#70** · 1 SP · **Afstandsvervaging: oordeel Christian** — vliegend vervagen randen en vullingen 12 → 35 km (d_dist_fade). Open: zijn oordeel op de telefoon; evt. drukte meten per scherm. Gaat op in #97.
- **#71** · 2 SP · **Vrijstellingen per toestel uit de AIP: rest** — open: lierstart-tip (transponder pas aan na loskoppelen, ENR 1.6), paraglider/paramotor-vrijstelling TMZ (ENR 1.2 §4) zodra die toestellen komen. Vangnet: per regel een test zoals d_tmz_glider_free.

### Epic — UI: less is more
- **#98** · 1 SP · **Grote letters en hoog contrast** — besluit 9 dec: in ⚙ bovenaan op elk toestel, Aa weg (#99). Meting d_contrast (PR 77): alle UI-tekst ≥ 4,5:1. Open: randen vinkjes/segmenten ≥ 3:1 (1.4.11) meten.
- **#81** · 3 SP · **Testpanel 6 dec: rest** — open: emoji in HUD/missievak → lijn-iconen, sondelade op p7 standaard ingeklapt, ✕ bij toestel wisselen op 320 px, labels aan de schermrand afgekapt, jargon in de sonde; daarna testpanel opnieuw.
- **#75** · 4 SP · **UI ≤ 33% ook op klein staand** (issue 39) — uitzondering 38% (< 360 px) vervalt (Christian 5 dec). Eerst meten wat op de SE het meest kost, dan kleiner, dan grens in t_overlap/d_ui_states naar 0.33 in dezelfde PR.
- **#83** · 3 SP · **Routebriefing-lade ≤ ⅓ + 'Vlieg mee' met het echte toestel** — lade inklappen tot titel + hoogteprofiel, gladdere lijnen. *Claim: claude_boyd.* Vangnet: lade ≤ ⅓ per vorm, d_route_briefing. (Christian 5 dec)

### Epic — UX-flow en spel
- **#144** · 3 SP · **Briefing: luchtruim naast de route** — VFR vliegt niet in een rechte lijn: ook volumes binnen een marge (bv. 1 km/500 ft) naast de route noemen, met kant en plek ('TRA actief 250 m links van de route ter hoogte van X'), gevaren eerst; marge per toestel? Vangnet: d_route_briefing met een volume vlak naast de lijn. (Christian 19 dec)
- **#128** · 4 SP · **Alle instellingen bewaren** — lokaal: ⚙-weergave, grote letters, contrast, nacht, sombrero (tot weer 5× tik; Raquel); én in de voortgangscode (#34) als nieuwe tag; oude codes blijven geldig. Vangnet: herladen/code = zelfde; oude code → voortgang heel. (9 dec)
- **#104** · 3 SP · **Les-link: eigen lessen terugzien en aanpassen** — 'Mijn lessen' in de lesmaker (localStorage); op elke les-link 'Aanpassen' = lesmaker met die plekken. Vangnet: maken → herladen → aanpassen → nieuwe link klopt. (Christian 8 dec)
- **#88b** · 3 SP · **Campagne** — rondleiding → sneltoetsen → oplopend moeilijk per toestel; overzicht en 4/5-poort zijn live. Eerst ontwerpnotitie (bestaand element eerst). (Christian 6 dec)
- **#23** · 2 SP · **Rondleiding bij het eerste bezoek** — de rondleiding staat als tegel; open: nieuw bezoek → automatisch, 'Sla over' altijd zichtbaar, gezien in localStorage. Vangnet: nieuw → rondleiding, terugkerend → keuzescherm.
- **#24** · 5 SP · **"Wat is er veranderd?"** — `build_airspace.py` schrijft per AIRAC de gewijzigde gebieden; eerste bezoek na een nieuwe AIRAC: camera langs elk gebied met één zin. Wordt een stap in #1. Vangnet: nep-diff + lege diff.
- **#25** · 5 SP · **Sonde-info anders tonen** — kolomdiagram 'Boven de sonde' is verwarrend (Christian 1 dec). Varianten: lijst boven→onder met één hoogtebalk, of profiel in de 3D-scène. Christian kiest.
- **#27** · 10 SP · **Toestel = sonde ('Streetview-mannetje')** — toestel neerzetten en overal om je heen kijken; eerst mock/screenshots. (Christian 1 dec)
- **#28** · 8 SP · **Mooiere toestelmodellen** (issue 39) — keuze Christian 5 dec: zweef A (Arcus/Nimbus/Duo Discus-achtig), motor A (Cessna/Pipistrel-achtig), ballon gladder. *In behandeling: Boyd (PR 19).* Vangnet: zelfde schaal en vlieggedrag.
- **#30** · 3 SP · **Quiz: oplopende moeilijkheid** — CTR/P/R → TMA-trappen en klasse → TRA/TSA, RMZ/TMZ, PJA; afleiders uit naburige gebieden.
- **#33** · 6 SP · **Hangaar** — toestel + livery kiezen (vlieggedrag identiek), livery's vrijspelen met sterren, hoedjes aan/uit.
- **#85** · 1 SP · **Hoedjes alleen op 1 april** — op 1 april aan, elke dag zonder hoed beginnen, eerste hoed na de eerste gehaalde missie, max 5–6. Vangnet: d_hats met gesimuleerde datum. (Christian 5 dec)
- **#78** · 6 SP · **Scorebord uitdaging van vandaag** — nickname per inzending, geen IP's bewaren, woordenlijst LDNOOBW in de Worker + meldknop, missie van de dag vastleggen bij eerste opvraag. Via de Worker van #36. (Christian 5 dec)

### Overig
- **#64** · 1 SP · **Mijlpaal: delen met de RT-groep** — Claude geeft een seintje als de app klaar is: eerste indruk op de telefoon goed, testpoort groen, feedbackweg (#36), disclaimer. Hele club: na heel NL en de rondleiding (#23); informatieavond feb/mrt. (Christian 3 dec)
- **#36** · 6 SP · **Feedbackkanaal route A** — Worker → GitHub-issues, e-mail privé, "Vlieg je zelf?", + stappenplan Cloudflare/token voor Christian. (OPDRACHT-23nov §I)
- **#37** · 3 SP · **Vindbaarheid 'educatie'** — klaar op `wip/vindbaar-28nov` (over.html, robots, sitemap, JSON-LD). **Wacht op Christians akkoord over over.html** (privacytekst). Rest: favicon, manifest. (OPDRACHT-23nov §J)
- **#39** · 2 SP · **Cookieloze teller** — opties naast elkaar, Christian kiest; + privacytekst. (OPDRACHT-23nov §F)
- **#60** · 0,5 SP · **Oude branches eenmalig opruimen** — voorstel ligt bij Christian (sessiebranches eerst als tag `archief/…`); na zijn ja een eenmalige workflow, daarna houdt #2 het bij.
- **#91** · 3 SP · **PR-strategie en concepten (outreach)** — concepten klaar voor zijn akkoord; overleg zo 13 dec (`docs/PR-STRATEGIE.md`). Niets gaat weg zonder zijn ja. (issue 43)
- **#68** · 1 SP · **Bron standaard-kruishoogte 2000 ft** — verifiëren (zweefvliegopleiding.nl via pc, KNVvL/AOPA-lesstof); bij afwijking alleen CRUISE aanpassen. (Christian 5 dec)
- **#38** · 1 SP · **UX-review door een losse subagent** — na elk zichtbaar blok. (OPDRACHT-23nov §G)

## P3 — koers en groter werk
- **#143** · 3 SP · **Sturen met de muis (desktop)** — naast de pijltjes: muis = stuur, toetsen voor opties. Eerst varianten (UX-TESTEN). (Maxwell 17 dec)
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
- **#139** · 2 SP · **Inloggen met EasyVFR: rest** — gebouwd 19 dec achter `?easyvfr=1` (PR 156, d_easyvfr; API `docs/EASYVFR-API.md`), redirect staat (Christian). Open: Christians test op luchtruim3d.nl/?easyvfr=1 (inloggen vanuit de sonde, NOTAMs, uitloggen); daarna standaard tonen (UX-TESTEN); deeplink NOTAMbriefing-kaart (vraag aan Tim); met Live de TRA/TSA-status uit EasyVFR.
- **#46** · 3 SP · **NOTAM-laag: rest** — deel 1–3 gebouwd 18 dec achter `?notam=1` (PR 156, d_notam_layer): app.json op data/nms (4×/dag), sonde per volume en per plek, cirkels als 3D-volume, melding + pauze vliegend. Open: (1) productietoegang NMS (mail Christian aan 7-AWA-NAIMES@faa.gov, nu testomgeving) → dan standaard aan; (2) schema (regel D) in 3D en in de waarschuwing; (3) obstakels (gat #105). Vangnet: d_notam_layer.

## Wacht op anderen (geen werk voor ons tot er antwoord is)
- **#133** BrowserStack: pas na 3 maanden → feb 2027 opnieuw (Christian); dan oude Android, oude iPhone, laptop; LOD aan prestaties koppelen (#124/#5). (issue 132)
- EasyVFR server-to-server-partnerverzoek · LVNL GIS (ticket GIS00000777) · MyEAD alleen als NOP Office positief reageert.

## Ideeën (niet gepland, geen SP)
- Nachtvliegen / zonsop- en ondergang simuleren (Maxwell 17 dec): eerst AIP-regels VFR bij nacht (NVFR, ENR 1.2) en UDP; alleen als het leerdoel duidelijk is.
- Hapering na draaien (A55 ±219 ms): alleen als het stoort.
- BE/DE: grensstrook zonder landschap → extracten van BE/DE; labels eerst, DFS-AIP.
- LVNL-obstakellaag · hoog contrast in de 3D-scène · IFR-naderingsgebieden · legenda/afkortingen.
- Anonieme terugkeer-gebeurtenissen (na juridische check) · IGC-import lokaal.
- Test met Christians zweefclub: papieren kaart vs. app (#64).
- Dag/nachtcyclus met zon, maan en sterren, op de klok (Christian 9 dec).

## Nog te verifiëren (AIP)
Zie `docs/KENNIS.md` (regel 'Nog te verifiëren').

## Open vragen aan Christian
- Vught 's avonds onzichtbaar: niet te reproduceren. Nog gezien? Screenshot met tijd en modus.
- Verduidelijkingsmails bij feedback: per stuk goedkeuren of een vaste standaardvraag? (#36)
- GitHub Issues als werkvorm nog nodig naast BACKLOG.md? Zo niet: schrappen. (23 nov)

## Niet doen (besluit Christian)
- 'Les van de week' uit de AIP · betaalde device-testdienst.
- Voorbeeldcircuit en circuits per zweefveld · thermiek/zweven · MSFS-export · accounts met inloggen · cookiemelding · "spel"/"game" in metadata · IGC op de openbare site · AR-bril (apart project).
