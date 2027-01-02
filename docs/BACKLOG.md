# Backlog — de enige centrale lijst

**Volgorde (Christian 25 nov):** AIRAC-wissel → bugs → de rest, op prioriteit. Refinement door Claude, getoetst aan de noordster.
**Balans (Christian 1 dec):** niet alleen zweefvliegen/vliegmodus; elke sessie ook iets voor de kaart of voor motor/ballon.
**Vorm:** **Epic** = kopje zonder nummer. **Story** = één regel van hooguit 500 tekens: `- **#nr** · SP · **titel** — wat nog open is. Vangnet: … (bron, datum)`. Geschiedenis en wat al gedaan is horen in `docs/LOG.md`, niet hier. Een story past in één sessie (≤ ±10 SP); groter → opsplitsen.
**Klaar = schrappen**, niet afvinken: geen "*live …*" of "*klaar …*" voor een story laten staan; wel één regel in LOG. Deels klaar → alleen het open deel laten staan. `python tools/check_backlog.py` bewaakt dit (Action `docs-check`).
**Nummers** zijn vast en worden niet hergebruikt; nieuw punt = volgend vrij nummer (**nu #235**).
**SP** = schatting in % van de weeklimiet (1 SP = 1%). Nieuwe feedback (chat, app, testers, issues met label `feedback`) komt hier binnen.

## Vaste thema's (Christian 28 dec: 'schone UI, schone code, tevreden opdrachtgever') — nooit schrappen
- **#186** · 2 SP · **Schone UI, elke sessie** — één scherm kiezen (staand én liggend) en nagaan of er iets overbodig is: dubbele informatie, uitleg over knoppen, regels die niets van de vlieger vragen. Alleen weghalen wat echt overbodig is; niets gevonden is ook een goede uitkomst. Vóór/na in het eindbericht. Laatst: liggend, 30 dec. Volgende: de stuurknoppen liggend, en de relaxmodus. (Christian 28 en 30 dec)
- **#187** · 2 SP · **Schone code, elke sessie** — nagaan of er dode code is of iets te refactoren valt dat echt iets oplevert (minder dubbel, sneller, makkelijker te testen). Niet refactoren of verwijderen om het verwijderen. Grootte van `index.html` in LOG als er iets verandert. Vangnet: suite groen. (Christian 28 en 30 dec)

## Top 5 nu
1. **#1** AIRAC 21 jan · 2. **#198** Terlet hapert nog · 3. **#193** RT-toets, af vóór 1 feb · 4. **#176** helikoptermissies en **#201** helikopter · 5. **#206** en **#214** kleuren en korte meldingen (Christian kiest)

## P0 — gaat altijd voor
- **#1** · 3 SP · **AIRAC-wissel (terugkerend, nooit schrappen)** — elke 28 dagen (do). Eerstvolgende **21 jan 2027** (AMDT 01-2027), daarna 18 feb, 18 mrt 2027. Vooraf: Action data-eaip met edition=next → data/eaip-next. Data wisselt om 00:00 UTC: start dan zelf data-lvnl en data-eaip. Voor 21 jan al nagelopen (1 jan): alleen zweefgebieden Hoek van Holland en Valkenburg vervallen (LOG). Stappen: CLAUDE.md (Testen), plus footer en `README.md`. (Christian 25 nov)
- **#2** · 2 SP · **Opruimronde (terugkerend, direct na elke AIRAC-wissel)** — ongebruikte tools en workflows, `?sonde=oud`, `?bediening=oud`, `?v=`-varianten, dode code, oude docs/wip-branches weg; BACKLOG/CLAUDE.md inkorten, LOG per maand archiveren. Suite groen vóór live. (Christian 2 dec)
- **#3** · — · **Kapotte data-actie of live-bug** — altijd eerst. (CLAUDE.md)

## P1 — nu
- **#54** · 6 SP · **Refactor: ES-modules, rest** — `index.html` (670 kB) opsplitsen in `js/`-modules, native `type="module"`, geen bundler. Klaar: rekenwerk, regels, vliegsimulatie, kaartbediening en de hele weergave. *Claim: claude_boyd.* Open: ui (stap 8). Vangnet: suite groen per stap. (Christian 24 dec: naar P1)
- **#193** · 2 SP · **RT-blokken: volledige toets, rest; af vóór 1 feb** — klaar: eenheden, tijden, contact, oversteken en het bericht aan Dutch MIL Info. Open: QNH in klaring en teruglezen, de volgorde bij aankomst (positie, hoogte, vliegregels, ATIS, landen), 'WILCO' en melden bij binnenkomst en verlaten; elke zin naast de RT-syllabus (claude.ai-project). Bij twijfel wint de AIP. Aanpak: `docs/RT-157.md`. Vangnet: d_rt_contact, d_rt_cross. (Christian 29 en 30 dec)
### Bugs
- **#228** · 3 SP · **Offline: alle percelen en straten mee** — besluit Christian: 'Ik wil wél alle percelen en straten!' Na PR 334: 1.273 bestanden, 31 MB, in een eigen kopie (niet opnieuw bij elke versie), rustig op de achtergrond, niet tijdens het vliegen, bij mobiel internet wachten op wifi. Ook: het offline-label noemt ontbrekende kaartdelen. Previews hebben alleen met `?sw=1` een kopie. Vangnet: d_offline met halve kopie, hervatten en ontbrekend blad. (Christian 2 jan)
- **#227** · 2 SP · **Bug: kleur van gebied en melding spreken elkaar tegen** — Marnewaard A: volume rood, melding oranje; Wamel: oranje, olijf en blauw door elkaar. 'Niet duidelijk of ik erin mag.' R alleen rood als het nu verboden is, één betekeniskleur per melding, eerste regel zegt of je erin mag. Ook: groene rand om een balk die blauw om klaring vraagt (rondvlucht 2 jan). Uitgewerkt in PR 334 (claude_boyd). Vangnet: elk gebied op elk tijdstip: volume rood = melding rood. (Christian 2 jan)
- **#225** · 0,5 SP · **EasyVFR: dekking per land** — onze lijst en die van EasyVFR vullen elkaar nu aan. Open: met een echt account zonder Nederland kijken wat de API teruggeeft (alleen nagebootst getest), en per land zeggen of de bron het dekt. Nodig vóór #192. Vangnet: d_easyvfr. (Christian 1 jan)
- **#188** · 1 SP · **NOTAM's: rest** — CTR Eindhoven gaat van 1 feb t/m 30 apr vanzelf om, zolang Z0374/26 in de lijst staat; begin februari nakijken. Open: NOTAM's voor een TMA en QS-codes (openingstijden van verkeersdiensten) komen nog niet door het filter; `APPROX` bij een maat = de Q-cirkel houden. Vangnet: d_notam_ctr, d_notam_vorm. (Christian 28 dec)
- **#206** · 3 SP · **Bug: kleuren van gebieden botsen sinds het stoplicht** — klasse E (Nieuw Milligen) geel lijkt op NOTAM-oranje; model en ULV hebben exact NOTAM-oranje; zweefveld = 'vrij'-groen. Ook dicht bij elkaar: P/R/D, para en missiedoel (roze), ATZ, drones en lier (paars). Eén palet: stoplichtkleuren alleen voor betekenis. Eerst plaatjes, ook kleurenblind, samen met #204. Vangnet: d_kleur_vast slaat volumes en terreinen nu over; onderlinge afstand meten. (Christian 30 dec)
- **#211** · 2 SP · **Bug: AIP-links landen op de verkeerde plek** — alle 909 nagelopen (lijst: LOG 30 dec). Fout: 12 gebieden (o.a. CTR Eindhoven en Volkel, TMA Eelde, P25) en EHSUP28, die naar SUP 28/2026 moet. De 399 obstakels openen bovenaan ENR 5.4. Zoek op naam + ident of op de rij zelf (`found()` in build_aiptxt.py). Vangnet: bij elke link hoort de eerste treffer in de rij van dat gebied, ook na een AIRAC-wissel. (Christian 30 dec)
- **#214** · 2 SP · **Melding: korter, zonder kolom met kopjes** — 'Klaring' en 'Let op' kosten ruim een derde van de breedte. 'Let op: Geen NOTAM bekend' is geen waarschuwing. Voorstel EHTRA14: 'Verboden bij NOTAM · geen bekend (20:36 UTC)' en 'Twijfel? Dutch MIL Info 132.350'. 2000 ft staat er dubbel. Ook in sonde en briefing, nooit 'vrij'. Samen met #209, eerst plaatjes. Vangnet: hooguit twee regels per gebied, staand. (Christian 30 dec)
- **#205** · 1 SP · **NOTAM-ophalen: na een weigering meteen een nieuwe machine** — 30 dec weigerde de FAA (403) om 05:55 en 06:50, om 07:45 lukte het in één keer. Binnen een ronde lukken alle pogingen of geen, dus het ligt waarschijnlijk aan de machine van GitHub. Laat een mislukte ronde na 5 min zelf een nieuwe starten, hooguit 4 keer. Vangnet: nms_vers meldt boven 3 uur. (sessie 30 dec)
- **#198** · 2 SP · **Bug: stottert nog op de A55** — oorzaak: te veel pixels (scherpte 2 = 22–25% trage beelden, 1 = 0%). Gedaan: scherpte past zich aan, bomen in blokken, één kaart per beeld. Open: Christian meet na op de A55. Nog traag? (a) Bos- en bodemkaart op ×30 in stukken. (b) Kleine objecten samenvoegen. (c) Logaritmische diepte eruit, eerst meten. Vangnet: d_scherpte, d_fps_lab, d_kaart_per_beeld. (Christian 31 dec)
- **#124** · 1 SP · **Terrein laag bij de grond: oordeel** — A1–A3 gebouwd; A3 (zichtafstand per soort object) zit in PR 175. Open: Christians blik op de A55. (Christian 19 dec)

### Epic — live status militaire gebieden (TRA/TSA/EHR, evt. PJA)
- **#11** · 1 SP · **Militair plan (EAUP/EUUP): afronden** — staat live sinds 23 dec, het plan van 25 dec was om 07:15 UTC binnen. Open: wijzigingen overdag op tijd (PR 326). Zegt Eurocontrol nee, dan eerst naar Christian; er loopt een verzoek via de CVZ. Vangnet: exit 2 bij lege tabel, `fetch_aup.js --test`, d_aup_status. (Christian 9 dec)
*Christian 28 nov: live status met disclaimer 'de vlieger blijft zelf verantwoordelijk voor NOTAMs en AUP/UUP'. Nooit "inactief" tonen.*

## P2 — daarna
### Epic — UI: less is more
- **#230** · 3 SP · **Planner: rest van de rondgang** — punten verplaatsen, tussenvoegen en wissen na 'Klaar'; 'vlieg deze route' vindbaar; bij een aankomstroute eerder dalen als de aanvlieging in klasse A ligt; een lange naam kapt de tijd af; radio: logischer vertrek en bestemming (Volkel: 'from Eindhoven to Hilversum'). Vangnet: d_rondgang_planner. (testers 2 jan)
- **#233** · 1 SP · **Bug: zwarte grond rond Middelharnis** — paraglider, 1800 ft, ×30, voorbeeld van #334 op Christians telefoon: de stad staat er, maar het land eromheen is zwart met kartelranden; verderop is alles goed. Oorzaak nog onbekend. Eerst naspelen, dan de test. Hoort opgelost vóór #334 live gaat. Vangnet: geen zwarte grond, ook niet als een blad met percelen of straten laat is, ontbreekt of mislukt. (Christian 2 jan)
- **#234** · 2 SP · **Bug: de pagina herlaadt ineens tijdens een missie** — zelfde vlucht als #233 (paraglider, ×30, voorbeeld van #334, Android), zonder de pagina te verlaten. De app herlaadt zichzelf nergens, dus vermoedelijk gooide de telefoon de pagina eruit: te veel geheugen. Claude_boyd vond oude kaartbladen die bleven staan (3,7 GB, nu 1,0 GB); nagaan of Christians voorbeeld van vóór die reparatie was. Vangnet: geheugen over een lange vlucht blijft onder een vaste grens. (Christian 2 jan)
- **#232** · 1 SP · **Bug: sonde zegt 'verboden' en 'niet nodig' tegelijk** — bij Volkel meldt de bovenste regel 'Verboden vanaf de grond, NOTAM Z0154/26 tot 2500 ft', terwijl de lagen daaronder 'Klaring niet nodig, wel eerst oproepen' zeggen. Een NOTAM die nu geldt en verbiedt, hoort ook in de laag te staan. Na #334 (raakt `js/gebied.js`). Vangnet: geen laag 'niet nodig' waar een NOTAM nu verbiedt. (eigen controle 2 jan)
- **#231** · 1 SP · **Kaart en lessen: rest van de rondgang** — ver uitgezoomd en gekanteld houdt de wereld op; een missie op slot aantikken zegt niets; de rondleiding heeft geen 'Vorige' en in stap 6 mist Malden Area zijn label; de PDF noemt in 'Oordeel' geen klaring. Nog niet getest: feedbackformulier (GitHub is hier dicht). Vangnet: volgende rondgang. (testers 2 jan)
- **#200** · 3 SP · **UX-rondes 30 dec: rest** — kleinste iPhone: route-uitslag toont geen aantal gevaren en klaringen, 'Vliegen' is alleen een icoon. Liggend: CTR-waarschuwing van de route buiten beeld, uitgeklapte sonde 78% van de hoogte. Tikvenster tijdens het vliegen is liggend juist te laag (108 px). Knop in de regel vooruit is 26 px en zegt niet 'Vraag klaring'. Sondepin dekt een label af. Vangnet: d_ux_30dec, d_kleur_vast. (UX-rondes 30 dec)
- **#169** · 1 SP · **Routeplanner: rest van de UX-ronde** — open: ✕ gooit je route weg (wel terug via 'Vorige route'). Vangnet: d_route_in_beeld, d_omweg_neem, d_omweg_hoogte. (spelers 24 dec)
- **#174** · 1 SP · **VFR-routes: echte knikken in de lijn** — 48 routes van 9 velden gebouwd; de app tekent tussen meldpunten een rechte lijn, in het echt volg je spoor, weg of kanaal. Eerst kijken of dat voor een leerling uitmaakt. (Christian 26 dec)
- **#176** · 3 SP · **Missies: rest** — paraglider en ULV klaar (PR 309). Open: helikopter (na #201). (Christian 31 dec)
- **#201** · 3 SP · **Helikopter beweegt realistisch** — nu vliegt hij als een motorvliegtuig. Geen Hover-knop (Christian). Voorstel: pijlen of kantelen = stick (neus omlaag is versnellen, neus omhoog is afremmen tot stilhangen; stilstaand draai je om je as, in vaart maak je een bocht), en een schuif links voor de hoogte, zoals de collective. Geleidelijk, met wat uitdrijven. Eerst laten zien; telefoontest door Christian vóór live. Vangnet: nog te schrijven. (Christian 30 dec)
- **#207** · 3 SP · **Zwarte grondkoerslijn weg, camera kijkt waar je heen gaat** — akkoord Christian. `chase()` en kompas volgen `grond().trk`. Kompas met de Garmin-symbolen: ruitje vast in het midden = grondkoers, driehoek = neus en schuift bij wind opzij; zwart, magenta is het doel. Les 'opsturen': kies een punt op de horizon, word je weggezet? Stuur op. Ook alle teksten met 'stippellijn'. Telefoontest vóór live. Vangnet: d_drift_stijl, d_ballon_koers, d_generator_wind. (Christian 30 dec)
- **#204** · 4 SP · **Kleuren: wanden en tekst** — wanden: nu verboden = rood (P altijd, R zolang actief), geen arcering maar effen doorschijnend, dikkere rand en een woord erbij. Tekst: 'let op' is nu bruin (#5a4500, oranje op wit is onleesbaar); zwarte tekst met een gekleurd blokje of vlak, in alle vier de betekenissen en op elk scherm. Samen met #206, eerst plaatjes, ook kleurenblind. Vangnet: d_kleur_vast uitbreiden. (Christian 30 dec)
- **#171** · 1 SP · **Rust en tekst tijdens het vliegen: rest** — open: modelvliegkokers dichtbij soms zonder naam. Herkenningspunten reiken er 8 km: Christians oordeel (de looping is goed, 27 dec). Vangnet: d_vlieg_tekst. (spelers 24 dec)
- **#81** · 1 SP · **Beginbeeld van de kaart is druk** — 2 van 4 spelers noemden het een kluwen of wirwar. Eerst varianten naast elkaar (UX-TESTEN), bv. hoger luchtruim bij de start alleen als omtrek. Vangnet: d_label_budget. (speelronde 26 dec)

### Overig
- **#64** · 1 SP · **Mijlpaal: delen met de RT-groep** — Claude geeft een seintje als de app klaar is: eerste indruk op de telefoon goed, testpoort groen, feedbackweg (#36), disclaimer. Hele club: na heel NL en de rondleiding (#23); informatieavond feb/mrt. (Christian 3 dec) Test met 3–5 leerlingen (papieren kaart vs. app): bij de workshop tijdens het winteronderhoud (Christian 26 dec).
- **#36** · 6 SP · **Feedbackkanaal route A** — Worker → GitHub-issues, e-mail privé, "Vlieg je zelf?", + stappenplan Cloudflare/token voor Christian. (OPDRACHT-23nov §I)
- **#60** · 0,5 SP · **Oude branches opruimen** — akkoord Christian 26 dec. De Action branches-archief tagt en verwijdert. Open: lijst na de droge run nakijken.
- **#91** · 3 SP · **PR-strategie en concepten (outreach)** — concepten klaar voor zijn akkoord; overleg zo 13 dec (`docs/PR-STRATEGIE.md`). Niets gaat weg zonder zijn ja. (issue 43)

## P3 — koers en groter werk
- **#229** · 4 SP · **Realistischere toestelmodellen** — alle zes, passend bij het nieuwe landschap: betere vormen, kleurvlakken, ramen, draaiende propeller en rotor. Licht blijven: één tekenopdracht per toestel, geen grote bestanden; eigen vormen of een vrije licentie. **De ULV wordt een trike** (deltavleugel, motor en twee stoelen eronder), ook op het keuzescherm; regels en missies blijven. Die eerst, als voorbeeld. Vangnet: d_ac_models, d_draw_calls. (Christian 2 jan)
- **#226** · 2 SP · **Installeerbare app** — het besluit 'geen app in de stores' (31 dec) is nu 'later'. Stap 1: installeren vanaf de site zelf (kan met #215); nagaan op Android en iPhone (na lang weg verversen de NOTAMs al meteen). Stap 2, bij vraag: Play Store met dezelfde site. Eerst #225 en een verlopen AIRAC die je niet mist. Vangnet: d_offline, installatietest op de telefoon. (Christian 1 jan)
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
*Start zodra Nederland 'af' is: #188 weg, #176 klaar, en een sessie levert vooral polijstwerk op. Claude meldt dat moment. Alleen delen langs de grens, niet de hele landen.*
- **#191** · 2 SP · **BE/DE: bronnen en regels uitzoeken** — mag eerder, als vulwerk. Per land: officiële AIP-bron (skeyes, DFS), mogen we de data publiceren, in welk formaat, en welke VFR-regels wijken af van NL. openAIP alleen als controle. Uitkomst: ja/nee per land in KENNIS. (Christian 29 dec)
- **#192** · 8 SP · **BE/DE: eerste proefstrook = Niederrhein** — na #191, dus eerst de Duitse bron en regels. Luchtruim rond Niederrhein met landschap, labels en de Duitse regels; let op de TMZ (KENNIS). Disclaimer: voetregel 'De AIP is leidend' (zonder land), © per land in beeld; sonde en briefing noemen de AIP van het land. Start ≤ 2 MB en 30 fps blijven gelden. Vangnet: bronvergelijking zoals aip_check, inNL-tests, d_smooth_flight. (Christian 29 dec)

## Wacht op anderen (geen werk voor ons tot er antwoord is)
- **#133** BrowserStack: pas na 3 maanden → feb 2027 opnieuw (Christian); dan oude Android, oude iPhone, laptop; LOD aan prestaties koppelen (#124/#5). (issue 132)
- **#165** Klasse C of A boven CTR Schiphol en Rotterdam 1500–3000 ft: navragen bij LVNL. Bewust zo: TMA A boven Texel, EHR2 in EHR2A. Vangnet: aip_check, d_aip_toets_25dec.
- EasyVFR server-to-server-partnerverzoek · LVNL GIS (ticket GIS00000777).

## Ideeën (niet gepland, geen SP)
- Nachtvliegen / zonsop- en ondergang simuleren (Maxwell 17 dec): eerst AIP-regels VFR bij nacht (NVFR, ENR 1.2) en UDP; alleen als het leerdoel duidelijk is.
- Hapering na draaien (A55 ±219 ms): alleen als het stoort.
- Hoog contrast in de 3D-scène · IFR-naderingsgebieden · legenda/afkortingen.
- Anonieme terugkeer-gebeurtenissen (na juridische check) · IGC-import lokaal.
- Test met Christians zweefclub: papieren kaart vs. app (#64).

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
