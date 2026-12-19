#!/usr/bin/env bash
# Verkenning in GitHub Actions. 26 nov: spike militaire gebieden (BACKLOG P1-9): zijn AUP/UUP en NOTAM publiek en machineleesbaar, en onder welke voorwaarden?
set -u
mkdir -p probe
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
get(){ curl -sSL -m 60 -A "$UA" -H 'Accept-Language: en;q=0.9' -o "probe/$2" -w "%{http_code} %{size_download} %{url_effective} $1\n" "$1" >> probe/summary.txt 2>>probe/errors.txt || echo "FAIL $1" >> probe/summary.txt; }
# 19 dec (#45): EasyVFR Public API-docs (cloud kan er niet bij) + NOTAMbriefing-kaart (deeplink-formaat)
get "https://docs.dynam.easyvfr.stream/public/quickstart" evfr_quickstart.html
get "https://docs.dynam.easyvfr.stream/public/" evfr_public.html
get "https://docs.dynam.easyvfr.stream/" evfr_root.html
get "https://dynam.easyvfr.stream/api/public/v1/openapi.json" evfr_openapi.json
get "https://dynam.easyvfr.stream/api/public/openapi.json" evfr_openapi2.json
get "https://notambriefing.com/" notambriefing.html
# ook de pagina's waar de docs naar linken (zelfde site), max 40
for u in $(grep -ohE 'href="(/public/[^"#]*|https://docs\.dynam\.easyvfr\.stream/[^"#]*)"' probe/evfr_*.html 2>/dev/null | sed -E 's/^href="//;s/"$//' | sort -u | head -40); do
  case "$u" in /*) u="https://docs.dynam.easyvfr.stream$u";; esac
  get "$u" "evfr_$(echo "$u" | sed -E 's#https?://##;s#[^A-Za-z0-9]+#_#g').html"
done
# JS-bundels van de docs (als het een SPA is staat de inhoud daarin)
for u in $(grep -ohE 'src="[^"]*\.js"' probe/evfr_quickstart.html 2>/dev/null | sed -E 's/^src="//;s/"$//' | head -8); do
  case "$u" in /*) u="https://docs.dynam.easyvfr.stream$u";; esac
  get "$u" "evfrjs_$(basename "$u")"
done
# 19 dec (#141): welke OSM-vlakken bevatten de Beemster/Purmer (52.55,4.91 en 52.52,4.95), met tags? (Overpass is_in)
ov(){ curl -sS -m 90 -A "luchtruim3d-probe/1.0" --data-urlencode "data=$1" -o "probe/$2" -w "%{http_code} %{size_download} overpass $2\n" https://overpass-api.de/api/interpreter >> probe/summary.txt 2>>probe/errors.txt; }  # Overpass weigert browser-UA (406)
ov '[out:json];is_in(52.55,4.91)->.a;area.a;out tags;' osm_isin_beemster.json
ov '[out:json];is_in(52.52,4.95)->.a;area.a;out tags;' osm_isin_purmer.json
# 19 dec: live-controle na publicatie (index + EasyVFR-callback, GitHub Pages serveert /easyvfr/callback → callback.html?)
get "https://luchtruim3d.nl/?nocache=$(date +%s)" live_index.html
get "https://luchtruim3d.nl/easyvfr/callback" live_callback.html
ov '[out:json][timeout:60];(relation(52.49,4.72,52.65,5.02)[natural=water];relation(52.49,4.72,52.65,5.02)[water];);out tags bb;' osm_water_rel_beemster.json
ov '[out:json][timeout:90];relation(13114229);out geom;' osm_rel_13114229.json
# snelle aanwijzingen: links naar AUP/UUP/download in de opgehaalde pagina's
for f in probe/*.html; do echo "== $f" >> probe/hints.txt; grep -oiE '(href|src)="[^"]*(aup|uup|fua|download|xml|json|csv|terms|b2b|notam)[^"]*"' "$f" | sort -u | head -30 >> probe/hints.txt; done
ls -la probe >> probe/summary.txt
