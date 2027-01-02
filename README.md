# Luchtruim in 3D

Educatieve webtool die het Nederlandse VFR-luchtruim in 3D laat zien, met een kaartmodus en een vliegmodus.

Gemaakt door Christian (SpaceArchitect) en Boyd (Blender IT).

**⚠ De AIP van LVNL is leidend. Hulpmiddel bij het leren en bij de vluchtvoorbereiding; vereenvoudigd en niet volledig.**

- Luchtruim: LVNL VFR chart (geoservices.lvnl.nl), AIRAC 13-2026 (24 dec 2026), bijgeknipt en vereenvoudigd.
- Kaart: © OpenStreetMap-bijdragers (ODbL).
- Techniek: één statische pagina (`index.html`) met three.js 0.160 via jsDelivr.

## Ontwikkelen
```bash
python tools/setup.py        # three.js + Playwright, eenmalig (Linux én Windows)
python tools/e2e.py --quick  # snelle check; zonder --quick de volledige suite
python tools/e2e.py --breed -k ux  # schermtests met het bredere lettertype van de testpoort
```
- `index.html` is de hele site; `main` staat live op https://luchtruim3d.nl.
- `CLAUDE.md`: werkafspraken; `docs/STATUS.md`: stand van zaken.

## Licentie
De code valt onder de [MIT-licentie](LICENSE.md). Data heeft een eigen licentie: luchtruim LVNL (CC BY 4.0), kaart © OpenStreetMap-bijdragers (ODbL), three.js (MIT).

## Getest met
[![BrowserStack](https://www.browserstack.com/images/layout/browserstack-logo-600x315.png)](https://www.browserstack.com/)

We testen de prestaties op echte Android-telefoons via het open-source programma van [BrowserStack](https://www.browserstack.com/).
