# Over de grens: bronnen en regels BE/DE (#191, uitgezocht 1 jan 2027)
**Duitsland: ja, onder voorbehoud.** De DFS biedt de luchtruimdata zelf aan op `aip.dfs.de/datasets`. Volgens een mail van de DFS, aangehaald in
  [XCSoar-issue 555](https://github.com/XCSoar/xcsoar-data-content/issues/555) (nov 2026), valt de eigen data (luchtruim, obstakels, frequenties) onder CC BY 4.0 en vliegvelddata onder
  CC BY-NC 4.0; de AIP VFR zelf valt erbuiten. Dat is informatie uit de tweede hand: op het portaal nalezen of vragen via data@dfs.de, vóór #192 begint. Het portaal weigert automatische lezers.
  Terugval: [BKG](https://sg.geodatenzentrum.de/public/gdz/dokumentation/deu/luftraumdfs.pdf), shapefile, twee keer per jaar, alleen voor gerechtigde gebruikers en 'for planning purposes only'.
  Vrije zweefsectoren zijn in de DFS-set niet compleet (zelfde issue).
**België: nog niet.** Grenzen, klassen en hoogten staan als tekst in de [eAIP van skeyes](https://ops.skeyes.be/html/belgocontrol_static/eaip/eAIP_Main/html/eAIP/EB-ENR-2.1-en-GB.html)
  (ENR 2.1, 5.1), dus technisch leesbaar. Een licentie voor hergebruik is niet gevonden; lezen en ernaar linken kan, inbakken pas na schriftelijk ja van skeyes.
**Regels die afwijken of anders heten** (uitgangspunt is SERA, net als hier; per punt nalezen in de AIP vóór het in de app komt):
- DE: klasse E is het gewone luchtruim boven G, zonder klaring en zonder luisterplicht. Transponder met mode S en 7000 verplicht in C en D (niet CTR), in een TMZ, 's nachts, en voor motorvliegtuigen boven 5000 ft MSL
  of 3500 ft AGL (de hoogste telt: nog te verifiëren). In een TMZ: gepubliceerde code en frequentie instellen en meeluisteren, niet zelf roepen. RMZ: wel zelf melden, ook bij het verlaten.
  Bron: [DFS, Sicherer Sichtflug](https://dfs.de/homepage/de/medien/publikationen/sicherer-sichtflug.pdf?cid=ic0).
- BE: 's nachts VFR mag, niet voor zweefvliegtuigen, ULM en DPM; vliegplan zodra je de omgeving van het veld verlaat. Minimumhoogte 500 ft, boven bebouwing 1000 ft boven het hoogste obstakel binnen 600 m.
  Bron: [ENR 1.2](https://ops.skeyes.be/html/belgocontrol_static/eaip/eAIP_Main/html/eAIP/EB-ENR-1.2-en-GB.html).
- Niederrhein TMZ: dat er een gepubliceerde code en luisterfrequentie bij horen is bevestigd ([DSV](https://www.segelflug.ch/wp-content/uploads/2019/05/DSV_Awareness_TMZ_Niederrhein.pdf), 2019); de waarden niet (squawk 6101 en Langen Radar 119.110 kwamen uit een AI-overzicht, nog te verifiëren in de DFS-AIP).
