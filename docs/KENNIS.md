# Kennis — AIP, licenties (verhuisd uit CLAUDE.md, 4 dec)

*Lees dit bij AIRAC-werk en bij alles wat de AIP, frequenties, tijden of licenties raakt. Inhoud ongewijzigd overgenomen.*

## Vastgelegde kennis (uit de projectdocs 03–09, 23 nov)

**AIP (AIRAC 11-2026; bij elke AIRAC opnieuw toetsen):**
- **eAIP-deeplinks (6 dec):** `https://eaip.lvnl.nl/<editie, bv. AIRAC%20AMDT%2012-2026_2026_11_26>/eAIP/EH-<pagina>-en-GB.html`; AD 2.17 staat op pagina 'AD 2 ICAO 1' (#AD2.17_TITLE). Tekstfragment `#:~:text=<zin>` scrolt naar en markeert de zin (getest in Chromium; Safari ≥ 16.1 en Firefox ≥ 131 ondersteunen het ook, oudere browsers openen gewoon de pagina). `tools/build_aiptxt.py` maakt de tabel per AIRAC opnieuw.
- Eindhoven TMA gaat voor op Nieuw Milligen TMA D (ENR 2.1: overlappende delen uitgesloten). TMA D = E 1500 ft–FL065, B FL065–FL195.
- TMZ D: ondergrens 1200 ft AMSL alleen op werkdagen 09–17 lokaal, anders 2500 ft. Geldt niet in de CTR's De Peel, Eindhoven,
  Gilze-Rijen, Kleine-Brogel, Niederrhein en Volkel, en niet in EHAAGLD087 Malden (2500 ft–FL045). Hang/paraglider: altijd 2500 ft.
- CTR's (klasse D): Eindhoven en De Peel 07–24 lokaal (Eindhoven Tower 131.005); Volkel en Gilze-Rijen ma–vr 08:00–16:45, niet op
  feestdagen; daarbuiten de RMZ. Eindhoven TMA oversteken: Eindhoven Arrival 132.530.
- In een CTR is klaring nodig; uitluisteren is niet genoeg. VFR-transponder 7000 tenzij ATC anders zegt. **Wél frequency monitoring codes (FMC)**
  (ENR 1.2, AIRAC 11-2026): TMZ Schiphol Area (onder Schiphol TMA 1, 500–1500 ft AMSL) verplicht 124.300 uitluisteren + 7020
  (zweef/hang/para/paramotor/model vrijgesteld); in Rotterdam TMA 1+2 bij alleen uitluisteren op 122.990 → 7010; onder Rotterdam TMA 1+2
  sterk aanbevolen 124.300 + 7020. Bij tweeweg-contact geen FMC maar 7000. Valt nu buiten de regio; nodig bij heel NL. **Squawk alleen tonen bij een TMZ** (7000, of 7020 in de TMZ Schiphol Area) (Christian: anders lijkt het alsof je erin mag).
- Feestdagen: AIP GEN 2.1 §6 (11 dagen; Pasen en Pinksteren berekend). AIP SUP 03/2022 (Lelystad TMA 3–5, Nieuw Milligen TMA
  B/C2/E) inbouwen zodra de regio die TMA's bevat.
- **Geverifieerd 28 nov (eAIP AIRAC 12-2026):** EHEH AD 2.17/2.18: CTR Eindhoven (D, GND–3000 ft AMSL) 0600–2300 UTC (zomer 0500–2200) = 07–24 lokaal;
  ATS-eenheid = Eindhoven Tower 131.005 → **de CTR in = eerst Tower**; Eindhoven Arrival 132.530 alleen voor 'VFR traffic crossing Eindhoven TMA';
  Tower: 'Outside OPR HR contact Dutch MIL Info 132.350'. ENR 2.2: RMZ Eindhoven en RMZ De Peel GND–3000 ft AMSL, 2300–0600 UTC (zomer 2200–0500),
  Dutch MIL Info 132.350 → buiten de openingstijden is de CTR niet actief en geldt de RMZ.
- **Nog te verifiëren (uit BACKLOG 9 dec):** TRA/TSA-activering (nu altijd actief gerekend, #11–#13) · Malden: model- en zweefvliegen nooit tegelijk (lokale afspraak) · Nistelrode: zweef + lier, gelijktijdigheid onbekend · ballon boven bebouwing: SERA.5005(f), NL-uitwerking na te gaan.
- **eAIP lezen:** vervallen tekst staat nog in de HTML (`deletedAIRAC`) → altijd `clean()` uit `tools/aip_changes.py` (script = lijst wijzigingen).
- **Tegenstrijdig in de AIP (vanaf AMDT 13-2026, 24 dec):** Lelystad APP sluit 1600 UTC, SUP 03/2022 noemt hem nog voor 1700-2100. App volgt ENR 2.1 (Dutch MIL 128.355). Navragen bij LVNL.
- **Nog te verifiëren:** Niederrhein TMZ (squawk 6101 + Langen Radar 119.110? bron was een AI-overzicht → DFS-AIP, niet in de LVNL-spiegel).

**Licenties:** LVNL Geoportaal CC BY 4.0 · OSM ODbL ("© OpenStreetMap-bijdragers") · three.js MIT · Natural Earth publiek domein · Copernicus DEM GLO-30 (vrij met bronvermelding © DLR/Airbus, COPERNICUS EU/ESA; reliëf, 2 dec).

**Open ideeën en "niet doen":** staan in `docs/BACKLOG.md`.

**Feedback eerste gebruikers (14 nov; geen vliegers):** Fleur (iPhone): tik op een melding = verder; toestel wisselen moeilijk te
vinden; liggend minder overzichtelijk. Boyd: kon het doel van zijn opdracht niet vinden → doel altijd zichtbaar maken. Karen:
"leuke training tool". Feedback van echte vliegers ontbreekt nog → feedbackkanaal (opdracht I).

- **ATZ/RMZ Twente** (AD 2 EHTW 2.22, AIRAC 12-2026, gelezen 11 dec): actief op de openingsuren binnen de UDP; verkeer dat niet naar/van Twente gaat wordt *sterk aangeraden* buiten de ATZ te blijven; anders eerst Twente Radio 119.955 (alleen informatie, geen klaring). Andere ATZ's (Teuge, Seppe, …) nog per AD 2 nalezen.

## Ontwerpregels van Christian (latere besluiten)
- **Toestelmodellen: alleen gladde modellen** (variant A, geen accenten of zwarte randlijnen), ook later in de hangaar (Christian 5 dec, #39 punt 5).
- **UDP in de AIP** = *uniform daylight period* (GEN 2.7: 15 min vóór zon op tot 15 min na zon onder op 52°N 005°E). In ENR 5.5 'Time of ACT: UDP' = mogelijk actief overdag; het betekent niet 'dagelijks bekendgemaakt' (fout gecorrigeerd 6 dec).
- **VFR-transitiehoogte 3500 ft** in de hele Amsterdam FIR (IFR 3000 ft); boven 3500 ft VFR op een FL bij de magnetische koers (ENR 1.7 §1.1, §3.2, §3.4) — gecontroleerd 6 dec bij de AIP-toets van PR 38.

## Hoe vfr3d.nl live data ophaalt (gelezen 8 dec, repo Fuchur777/vfr3d-nl, op uitnodiging van Frank)
*Geen licentiebestand in zijn repo → alles voorbehouden: alleen ideeën, geen code overnemen (grens 3).*
- **NOTAMs:** FAA NMS-API (`api-nms.aim.faa.gov`), OAuth client-credentials (client-id/secret na toegangsverzoek), opvragen per cirkel van max. 100 NM (NL = één cirkel rond 52,2N 5,3E), antwoord direct als GeoJSON. Limiet ±1 verzoek per 3 min → hij haalt 4× per dag op (00, 06, 18, 22 LT), via een Cloudflare Worker met KV-cache; bezoekers raken de FAA nooit direct.
- **Indeling NOTAMs:** op Q-code (QR/QA = TRA/TSA/luchtruim, QW* = activiteiten, QOB/QOL = obstakels) plus trefwoorden in regel E (UAS, CRANE, WIND TURBINE, PARACHUTE…). Trigger-NOTAMs (Q..TT) weglaten: die kondigen alleen een AIP-wijziging aan. Vorm uit regel E ("WI 45M RADIUS CENTRED ON …") gaat voor de Q-regel-straal; landelijke NOTAMs met grote straal niet tekenen. Tijdschema's (regel D) omgezet naar vensters.
- **FUA/EAUP:** de publieke NOP is een GWT-app zonder API; hij opent hem met een headless browser (Cloudflare Browser Rendering) en klikt de actieve EAUP/EUUP aan, ±11× per dag (elk uur 06–10 LT, verder elke 3 u). Bewaart ook het EAUP van morgen. `?debug` toont de ruwe tekst om de parser bij te werken als Eurocontrol het portaal wijzigt.
- **Versheid als stoplicht:** groen/oranje/rood per bron, met reden en ophaaltijd; een GitHub Action draait elk uur en opent een issue zodra iets rood is (= ons vangnet tegen stil breken).
- **Archief:** elke ophaalronde een jaar bewaard per kalenderdag (`?datum=`).
- **Buurlanden:** vormen van TRA/TSA/D/R in BE/LU/DE uit openAIP (CC BY-NC).
- **Verschil met ons:** hij toont 'vrijgegeven luchtruim' (groen) als Q-code én regel E zeggen dat het dicht/gedeactiveerd is. Wij tonen nooit 'inactief' (Christian 8 dec).

## FAA NMS-API: toegang en voorwaarden (8 dec 2026, ticket INC0037604)
- Toegang = eerst **testomgeving** `https://api-staging.cgifederal-aim.com/nmsapi/v1` (OAuth2 client-credentials). Productie pas na eigen validatie: mail 7-AWA-NAIMES@faa.gov.
- **Limiet: 1 request per 3 minuten** (FAQ; daarboven HTTP 429). Dus: één brede vraag per run (cirkel rond NL of initial load), geen lus per veld; token 30 min geldig.
- Sleutels = GitHub-secrets `NMS_CLIENT_ID`/`NMS_CLIENT_SECRET`; nooit in chat, repo of logs.
- **Terms of Service (versie 7 okt 2026):** doorgeven van de data mag, maar **je mag het niet 'FAA-data' noemen**. In de app dus niet 'bron: FAA'; wel bv. 'NOTAMs uit de internationale NOTAM-uitwisseling, opgehaald <tijd> · LVNL/AIP is leidend'. Geen garantie op volledigheid of juistheid; de FAA kan de dienst zonder bericht stoppen → app moet zonder NOTAM-laag blijven werken. Opzeggen/geschillen via 7-AWA-NAIMES@faa.gov.

## RT: wie geeft een klaring (#157, uit te zoeken; Christian 22 dec)
- Bron: KNVvL Praktijksyllabus VFR Radiotelefonie 5.2 (NL-RTF-342/1), in het claude.ai-project als `RT VFR_261126_134403.pdf`, met notities in `claude/bron-rt-syllabus-knvvl.md`. Lezen met de Projects-tool; heeft een sessie die niet, dan eerst zeggen. De AIP blijft leidend.
- Christian: Dutch MIL Info (132.350) geeft alleen informatie, geen klaring. Syllabus §6.2 (blz. 26): FIS in NL = Amsterdam Information 124.300 en Dutch Mil Info 132.350.
- Let op, §9.3 (blz. 45, zweefvliegers in klasse D): daar antwoordt Dutch Mil Info "entry of Lelystad Class D airspace approved up to FL065", en ook "contact Dutch Mil, 128.355" als Info het niet zelf kan of mag. Dus: Info kan een toestemming doorgeven na overleg; de verkeersleider zit op 128.355. Aan Christian voorleggen hoe de app dit zegt; tot dan de klaring altijd via 128.355.
- De app zei ook "cleared to enter controlled airspace, maintain altitude 5400 ft". Nalopen: de frase, en FL in plaats van altitude boven 3500 ft. In klasse E heeft VFR geen klaring nodig; di 18-22 uur is een deel klasse D (SUP 03/2022): klopt het gebied bij dit tijdstip?
- Plekken in de code: `AIPINFO` (unit), `SUP0322_D/E`, de klaringsdialoog ("Lees de klaring terug"), TYPE_TXT van TRA/TSA.
