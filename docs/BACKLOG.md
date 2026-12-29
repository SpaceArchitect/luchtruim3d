# Backlog — de enige centrale lijst

**Volgorde (Christian 25 nov):** AIRAC-wissel → bugs → de rest, op prioriteit. Refinement door Claude, getoetst aan de noordster.
**Balans (Christian 1 dec):** niet alleen zweefvliegen/vliegmodus; elke sessie ook iets voor de kaart of voor motor/ballon.
**Vorm:** **Epic** = kopje zonder nummer. **Story** = één regel van hooguit 500 tekens: `- **#nr** · SP · **titel** — wat nog open is. Vangnet: … (bron, datum)`. Geschiedenis en wat al gedaan is horen in `docs/LOG.md`, niet hier. Een story past in één sessie (≤ ±10 SP); groter → opsplitsen.
**Klaar = schrappen**, niet afvinken: geen "*live …*" of "*klaar …*" voor een story laten staan; wel één regel in LOG. Deels klaar → alleen het open deel laten staan. `python tools/check_backlog.py` bewaakt dit (Action `docs-check`).
**Nummers** zijn vast en worden niet hergebruikt; nieuw punt = volgend vrij nummer (**nu #195**).
**SP** = schatting in % van de weeklimiet (1 SP = 1%). Nieuwe feedback (chat, app, testers, issues met label `feedback`) komt hier binnen.

## Vaste thema's (Christian 28 dec: 'schone UI, schone code, tevreden opdrachtgever') — nooit schrappen
- **#186** · 2 SP · **Schone UI, elke sessie** — één scherm kiezen (staand én liggend), tellen wat er staat, en minstens één ding weghalen of samenvoegen: dubbele informatie, uitleg over knoppen, regels die niets van de vlieger vragen. Vóór/na in het eindbericht. Eerst: liggend vliegen, ook in de relaxmodus: een speler vond het lelijk, 'te veel informatie'; luchtruim uit was 'een goed begin'. (Christian 28 dec)
- **#187** · 2 SP · **Schone code, elke sessie** — één stuk refactoren of dode code weg; ook na #54. Grootte van `index.html` in LOG. Vangnet: suite groen. (Christian 28 dec)

## Top 5 nu
1. **Bugs #181–#185, #190** bruine strepen, te hoge torens, missiedoel vóór de propeller, sombrero, zoom veert niet terug, relaxmodus stopt · 2. **#193** RT-toets, af vóór 1 feb · 3. **#176** paramotor, paraglider, delta · 4. **#54** refactor: ui (Boyd) · 5. **#64** test met leerlingen (workshop winteronderhoud)

## P0 — gaat altijd voor
- **#189** · 3 SP · **NOTAM's betrouwbaar ophalen: eerst, sessie 29 dec** — 28 dec twee keer HTTP 403 bij het token en veel overgeslagen uren: één verversing in 20 uur. Oorzaak zoeken (log van fetch_nms.py), ophalen dat niet van GitHubs planning afhangt, en een melding zodra de lijst ouder is dan 3 uur. Al gedaan: na 6 uur zegt de app niet meer 'geen NOTAM gevonden'. Vangnet: versheidscontrole in Actions, d_notam_status. (Christian 28 dec: hoogste prioriteit)
- **#1** · 3 SP · **AIRAC-wissel (terugkerend, nooit schrappen)** — elke 28 dagen (do). Eerstvolgende **21 jan 2027** (AMDT 01-2027), daarna 18 feb, 18 mrt 2027. Eerst checken of data/eaip en data/lvnl ververst zijn; vooraf: Action data-eaip met edition=next → data/eaip-next (18 dec). Data wisselt om 00:00 UTC: start dan zelf data-lvnl en data-eaip. Wijzigingen: `tools/aip_changes.py`. Stappen: CLAUDE.md (Testen), plus footer en `README.md`. (Christian 25 nov)
- **#2** · 2 SP · **Opruimronde (terugkerend, direct na elke AIRAC-wissel)** — ongebruikte tools en workflows, `?sonde=oud`, `?bediening=oud`, `?v=`-varianten, dode code, oude docs/wip-branches weg; BACKLOG/CLAUDE.md inkorten, LOG per maand archiveren. Suite groen vóór live. (Christian 2 dec)
- **#3** · — · **Kapotte data-actie of live-bug** — altijd eerst. (CLAUDE.md)

## P1 — nu
- **#54** · 6 SP · **Refactor: ES-modules, rest** — `index.html` (670 kB) opsplitsen in `js/`-modules, native `type="module"`, geen bundler. Klaar: rekenwerk, regels, vliegsimulatie, kaartbediening en de hele weergave. *Claim: claude_boyd.* Open: ui (stap 8). Vangnet: suite groen per stap. (Christian 24 dec: naar P1)
- **#193** · 5 SP · **RT-blokken: volledige toets, af vóór 1 feb** — voorwaarde voor delen met de RT-groep. Elk gebied en elke RT-tekst (roepnaam, frequentie, tijden, squawk, oproep, klaring, teruglezen) naast de AIP én de RT-syllabus; bij twijfel wint de AIP. Ook nieuw: eerst contact maken, dan pas het hele bericht. Aanpak en grenzen: `docs/RT-157.md`. Vangnet: toetslijst per gebied, d_rt_advice, d_rt_info, d_rt_notice, d_rmz_call, d_vrp. (Christian 29 dec)
### Bugs
- **#188** · 3 SP · **NOTAM-koppeling: verkeerd gebied en gemiste CTR** — issue 242 (vóór 4 jan: EHR66 staat er als 'excluded', het echte gebied ontbreekt) en issue 243 (vóór 1 feb: CTR Eindhoven opgeschort, Q-code QA valt weg). Vangnet: tests op beide NOTAM-teksten. (projectenhub 28 dec)
- **#181** · 2 SP · **Nog steeds bruine strepen in de kaart** — op volle scherpte bij Venlo gezien: Antenne Venlo is een haardunne rood-witte lijn (6× hoogte, ware breedte ×3–9), van ver een bruinige streep, vaak zonder naam in beeld. Tweede, zwakkere verdachte: de staande hoeklijnen van de TMZ. Richting: mast herkenbaar dikker, samen met #182. Vangnet: minimale breedte in pixels op Venlo. (Christian 28 dec: Antenne en Windpark Venlo e.a.)
- **#182** · 2 SP · **Overal wolkenkrabbers** — obstakels staan 6× te hoog, zonder afstandsgrens, en worden van ver zelfs breder. Eerste variant (idee Christian): 6× zo hoog = ook 6× zo dichtbij pas zichtbaar (in het echt ±30 km → ±5 km), zacht in- en uitfaden. Top blijft dan gelijk aan de AIP-hoogte. Obstakel op je pad blijft wel gemeld. Naast de huidige stand leggen (UX-TESTEN). Vangnet: test op zichtafstand, d_obstakels, d_windpark_molens. (Christian 28 dec)
- **#183** · 1 SP · **Missiedoel lijkt vóór de propeller te zitten** — het doel hoort achter het toestel te vallen. Nabootsen in de vliegmodus; verdacht: tekenvolgorde van lichtbundel, punt en ring, en het label (HTML, ligt altijd bovenop). Vangnet: pixeltest met het doel recht achter het toestel, per toestel. (Christian 28 dec)
- **#184** · 0,5 SP · **Sombrero: oude stand wissen** — hij verscheen bij pannen en zoomen, waarschijnlijk in een nog open oude versie; dat is de bug die sinds 27 dec live verholpen is. Rest: een hoed die toen is bewaard (`l3d_sombrero`), komt ook in de nieuwe versie na elke keer laden terug (nagebootst). Eén keer wissen. Vangnet: d_sombrero met een bewaarde oude stand. (Christian 28 dec)
- **#185** · 1 SP · **Camera tijdens het vliegen: zoom veert niet terug, draaien wel** — nooit gefixt; 28 dec opnieuw gemeld. Alleen `camYaw` en `CAM.pitch` veren terug (`index.html`, regel met `REL_T>1500`), `CAM.dist` niet. Let op: `REL_T` wordt alleen bij `pointerup` gezet; zet hem ook bij Shift/Ctrl+scrollen, anders veert het wiel meteen terug. Vangnet: test op beginstand na draaien, kantelen, knijpen én wiel, plus d_zoom_desktop en d_cam_no_jump. (Christian 28 dec)
- **#190** · 1 SP · **Relaxmodus mag nooit stoppen** — nu pauzeert hij zonder dat je ziet waarom: `setRelax` verbergt `#banner`, maar `startLoop` en `loopStep` zetten nog `PAUSED` (te laag, geen ruimte, geen kunstvlucht in CTR/TMA). In relax: looping altijd laten doorgaan, geen enkele automatische pauze; alleen de speler pauzeert. Loop elke `PAUSED=true` na. Vangnet: in relax door CTR, NOTAM, obstakel en zweefveld vliegen met loopings → nooit pauze. (Christian 28 dec)
- **#124** · 1 SP · **Terrein laag bij de grond: oordeel** — A1–A3 gebouwd; A3 (zichtafstand per soort object) zit in PR 175. Open: Christians blik op de A55. (Christian 19 dec)



### Epic — live status militaire gebieden (TRA/TSA/EHR, evt. PJA)
- **#11** · 1 SP · **Militair plan (EAUP/EUUP): afronden** — staat live sinds 23 dec, het plan van 25 dec was om 07:15 UTC binnen. Open: antwoord NOP Office (weigering → eerst naar Christian), Christians blik op de tekst, en op 31 dec nakijken of het plan elke ochtend op tijd was. Vangnet: exit 2 bij lege tabel, `fetch_aup.js --test`, d_aup_status. (Christian 9 dec)
*Christian 28 nov: live status met disclaimer 'de vlieger blijft zelf verantwoordelijk voor NOTAMs en AUP/UUP'. Nooit "inactief" tonen.*

## P2 — daarna
### Epic — UI: less is more
- **#169** · 1 SP · **Routeplanner: rest van de UX-ronde** — open: ✕ gooit je route weg (wel terug via 'Vorige route'). Vangnet: d_route_in_beeld, d_omweg_neem, d_omweg_hoogte. (spelers 24 dec)
- **#174** · 1 SP · **VFR-routes: echte knikken in de lijn** — 48 routes van 9 velden gebouwd; de app tekent tussen meldpunten een rechte lijn, in het echt volg je spoor, weg of kanaal. Eerst kijken of dat voor een leerling uitmaakt. (Christian 26 dec)
- **#176** · 6 SP · **Paramotor, paraglider en deltavlieger als toestel** — eigen snelheid, daalsnelheid en regels: vrijstelling TMZ (ENR 1.2 §4), alleen binnen de UDP, hoogtes en verboden gebieden. Eerst de AIP en de Nederlandse regels per soort (gemotoriseerd of niet) uitzoeken, dan bouwen; missies later. Toestelkeuze blijft in één rij op een telefoon. Vangnet: per regel een test zoals d_tmz_glider_free. (Christian 26 dec)
- **#171** · 1 SP · **Rust en tekst tijdens het vliegen: rest** — open: modelvliegkokers dichtbij soms zonder naam. Looping is weg tijdens missies en herkenningspunten reiken er 8 km: Christians oordeel. Vangnet: d_vlieg_tekst. (spelers 24 dec)
- **#81** · 1 SP · **Beginbeeld van de kaart is druk** — 2 van 4 spelers noemden het een kluwen of wirwar. Eerst varianten naast elkaar (UX-TESTEN), bv. hoger luchtruim bij de start alleen als omtrek. Vangnet: d_label_budget. (speelronde 26 dec)

- **#194** · 3 SP · **Vliegbeeld rustiger** — gemeten 29 dec op desktop, zweefvliegtuig, 2000 ft, net ten noorden van CTR Volkel: 14 labels tegelijk, en fel groen en blauw dat met het luchtruim concurreert. Richting: hooguit ±6 labels, gedempter landschap met meer nevel, luchtruim dat er nu niet toe doet zachter. De kaart houdt het volledige beeld. Varianten volgens UX-TESTEN. Vangnet: d_label_budget, d_smooth_flight. (spelers en Christian 28-29 dec)

### Overig
- **#64** · 1 SP · **Mijlpaal: delen met de RT-groep** — Claude geeft een seintje als de app klaar is: eerste indruk op de telefoon goed, testpoort groen, feedbackweg (#36), disclaimer. Hele club: na heel NL en de rondleiding (#23); informatieavond feb/mrt. (Christian 3 dec) Test met 3–5 leerlingen (papieren kaart vs. app): bij de workshop tijdens het winteronderhoud (Christian 26 dec).
- **#36** · 6 SP · **Feedbackkanaal route A** — Worker → GitHub-issues, e-mail privé, "Vlieg je zelf?", + stappenplan Cloudflare/token voor Christian. (OPDRACHT-23nov §I)
- **#60** · 0,5 SP · **Oude branches opruimen** — akkoord Christian 26 dec. De Action branches-archief bewaart elke branch als tag `archief/…` en verwijdert hem dan; grens op 19 dec gezet. Draait droog op develop en echt op main. Open: lijst na de droge run nakijken.
- **#91** · 3 SP · **PR-strategie en concepten (outreach)** — concepten klaar voor zijn akkoord; overleg zo 13 dec (`docs/PR-STRATEGIE.md`). Niets gaat weg zonder zijn ja. (issue 43)

## P3 — koers en groter werk
- **#107** · 2 SP · **Plan + fps-budget voor herkenbaar NL** — Na #101 meten wat de A55 over heeft; dan kleine stappen met vóór/na: zadeldaken/rijtjes, Waalbrug, torens, kassen/dijken. NL2000 alleen met schriftelijke toestemming; met #16. Vangnet: d_no_new_gpu. (Christian 8 dec)
- **#19** · 2 SP · **Terrein als geometrie: rest** — open: luchtruim-GND op het maaiveld bij hoge terreinen, hoge randen buiten het raster. Vangnet: d_relief, d_ground_ref.
- **#68** · 1 SP · **Bron standaard-kruishoogte 2000 ft** — verifiëren (zweefvliegopleiding.nl via pc, KNVvL/AOPA-lesstof); bij afwijking alleen CRUISE aanpassen. (Christian 5 dec)
- **#143** · 3 SP · **Sturen met de muis (desktop)** — naast de pijltjes: muis = stuur, toetsen voor opties. Eerst varianten (UX-TESTEN). (Maxwell 17 dec)
- **#100** · 4 SP · **Akkers en grasland uit OSM** — lage prio ('biljardbord is prima'): echte percelen (farmland/meadow/orchard) per tegel, gedempt. Eerst grootte meten. Vangnet: d_landcover. (Christian 8 dec)

### Epic — NOTAMs live in 3D (FAA NMS-API of "Inloggen met EasyVFR"; besluit Christian 28 nov, verbreed 8 dec)
*Gebruiker logt zelf in (OAuth + PKCE), token alleen in het geheugen, niets opslaan.*
- **#139** · 1 SP · **EasyVFR: link naar de NOTAMbriefing-kaart** — inloggen zelf is af (⚙ en sonde). Open: deeplink naar de kaart, vraag ligt bij Tim. Vangnet: d_easyvfr.
- **#46** · 1 SP · **NOTAM-laag: rest** — standaard aan sinds 22 dec (productie-API). Open: obstakels (gat #105). Vangnet: d_notam_layer, d_notam_sched, d_route_notams.

### Epic — over de grens: delen van België en Duitsland (Christian 29 dec)
*Start zodra Nederland 'af' is: #188, #189 en de bugs weg, #176 klaar, en een sessie levert vooral polijstwerk op. Claude meldt dat moment. Alleen delen langs de grens, niet de hele landen.*
- **#191** · 2 SP · **BE/DE: bronnen en regels uitzoeken** — mag eerder, als vulwerk. Per land: officiële AIP-bron (skeyes, DFS), mogen we de data publiceren, in welk formaat, en welke VFR-regels wijken af van NL. openAIP alleen als controle. Uitkomst: ja/nee per land in KENNIS. (Christian 29 dec)
- **#192** · 8 SP · **BE/DE: eerste proefstrook = Niederrhein** — na #191, dus eerst de Duitse bron en regels. Luchtruim rond Niederrhein met landschap, labels en de Duitse regels; let op de TMZ (KENNIS, nog te verifiëren). Daarna pas meer stroken inschatten. Pagina < 2 MB en 30 fps blijven gelden. Vangnet: bronvergelijking zoals aip_check, inNL-tests, d_smooth_flight. (Christian 29 dec)

## Wacht op anderen (geen werk voor ons tot er antwoord is)
- **#133** BrowserStack: pas na 3 maanden → feb 2027 opnieuw (Christian); dan oude Android, oude iPhone, laptop; LOD aan prestaties koppelen (#124/#5). (issue 132)
- **#165** Klasse C of A boven CTR Schiphol en Rotterdam 1500–3000 ft: navragen bij LVNL. Bewust zo: TMA A boven Texel, EHR2 in EHR2A. Vangnet: aip_check, d_aip_toets_25dec.
- EasyVFR server-to-server-partnerverzoek · LVNL GIS (ticket GIS00000777) · MyEAD alleen als NOP Office positief reageert.

## Ideeën (niet gepland, geen SP)
- Transition level uit het actuele weer (was #47): spike 25 dec zegt niet bouwen. De AIP geeft geen tabel QNH → TL, alleen dat de TL ≥ 4000 ft ligt; ATC geeft hem. Voor VFR telt het kruisniveau per koers, en dat zit erin.
- Nachtvliegen / zonsop- en ondergang simuleren (Maxwell 17 dec): eerst AIP-regels VFR bij nacht (NVFR, ENR 1.2) en UDP; alleen als het leerdoel duidelijk is.
- Hapering na draaien (A55 ±219 ms): alleen als het stoort.
- Hoog contrast in de 3D-scène · IFR-naderingsgebieden · legenda/afkortingen.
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
- Streetview-mannetje (#27), hangaar (#33) en scorebord (#78): 26 dec geschrapt; alleen terug als gebruikers erom vragen.
- 'Les van de week' uit de AIP · betaalde device-testdienst.
- Efteling-blikvangers groter dan ware grootte (#164, 26 dec).
- Voorbeeldcircuit en circuits per zweefveld · thermiek/zweven, en dus ook geen vanzelf zakkend zweefvliegtuig (#170, 26 dec: wie echt wil zweefvliegen, speelt Condor) · MSFS-export · accounts met inloggen · cookiemelding · "spel"/"game" in metadata · IGC op de openbare site.
