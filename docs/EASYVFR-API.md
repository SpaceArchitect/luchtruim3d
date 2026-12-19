# EasyVFR DYNAM Public API (v1, preview) — wat wij ervan nodig hebben

*Gelezen 19 dec 2026 via data-probe (docs.dynam.easyvfr.stream/public/…, cloud kan er niet direct bij). Voor #45/#139. Bij twijfel: de docs zijn leidend, niet dit briefje.*

## Inloggen (browser = public client, PKCE, geen secret)
- App aanmaken: NOTAMbriefing.com → API & apps (max 3 per account; eerste keer developer terms accepteren). Redirect-URI exact registreren: `https://luchtruim3d.nl/easyvfr/callback`.
- Authorize (als navigatie, niet fetch): `https://auth.easyvfr.app/oauth/authorize?response_type=code&client_id=…&redirect_uri=…&scope=static%20dynam%20offline_access&state=…&code_challenge=…&code_challenge_method=S256`. Altijd `static` vragen; `dynam` alleen voor activeringsstatus (Live-licentie).
- Token: `POST https://auth.easyvfr.app/oauth/token`, **form-encoded** (JSON = 400), `credentials:'omit'`, vanaf een pagina op de origin van de redirect-URI (CORS werkt ±2 min na het aanmaken van de app). Velden: grant_type=authorization_code, client_id, redirect_uri, code, code_verifier.
- Access token ≤ 60 min (`expires_in`), refresh token roteert (oude nog 60 s geldig; daarna gebruiken = hele sign-in ingetrokken). 429/503 = wachten (Retry-After), andere fout = opnieuw inloggen. Terms: gebruiker niet elk uur opnieuw laten inloggen → refresh in het geheugen (wij: nooit in storage, Christian 28 nov; na herladen opnieuw inloggen).
- Eigen User-Agent meesturen (Python-urllib krijgt 403 van Cloudflare).

## NOTAMs ophalen
- `POST https://dynam.easyvfr.stream/api/public/v1/features/query`, Bearer-token, JSON: `{"area":{"type":"circle","center":{"lat":52.25,"lon":5.3},"radiusNm":100},"includeGeometry":true,"limit":100}`; pagina's via `page.nextCursor` → `"cursor"`. Ook `bbox`/`polygon`/`route`; `POST /briefings` geeft een leesbare briefing (JSON of markdown).
- Record (NOTAM): `_id`, `easyvfr.kind`='notam', `easyvfr.notam.number` (A0123/26), `.nof`, `.qCode`, `.locations`, `.itemD` (schema), `.itemE` (+ `itemEReadable`), `easyvfr.fir`, `easyvfr.validFrom`/`validUntil`/`permanent`/`estimated`, `lowerLimit`/`upperLimit` = `{value,unit,referenceDatum}` + `easyvfr.lowerLimitText`/`upperLimitText`, `easyvfr.bbox` of `easyvfr.position`, met includeGeometry een GeoJSON `geometry` + `geometrySource`, `easyvfr.topics` (obstacle, uas, military, trigger, ifr-only …), `easyvfr.format` (area/point/airport/airspace), `easyvfr.links.map` (= deeplink naar de NOTAMbriefing-kaart!).
- NOTAMR/C zijn al verwerkt: alleen geldende of komende NOTAMs.
- **Essential (gratis): alleen vandaag (UTC), geen activeringsstatus. Live (betaald/proef): `easyvfr.dynamicAirspaceMapping` = status + activeringen per luchtruim tot 24:00 UTC (ook TRA/TSA!), andere dagen.** Wat getoond mag worden: uit `meta.scope` en `meta.unavailable` van elk antwoord, nooit uit de token.

## Voorwaarden (developer terms, PocketFMS B.V.)
- Data **alleen tonen aan de ingelogde gebruiker** voor wie hij is opgehaald; niet doorgeven, publiceren, opslaan voor anderen of er een database van maken. Cache per `_id` voor dezelfde gebruiker mag.
- Attributie altijd zichtbaar, uit `meta.attribution.text` + `.url` (nu: "© EasyVFR · NOTAMbriefing.com · DYNAM Data API · data from EUROCONTROL EAD and NM B2B" → notambriefing.com).
- Niet presenteren als officiële briefing; betekenis niet veranderen. Fair-use-limiet per gebruiker (429 + Retry-After).
- Support: team@easyvfr4.aero met client_id (nooit een token).

## Gevolgen voor ons
- Past bij grens 1 en de privacyregels: inloggen is de keuze van de gebruiker, token alleen in het geheugen, niets bewaren.
- Niet-ingelogd: link via `easyvfr.links.map`-formaat of de kaart van NOTAMbriefing.com (formaat gevraagd aan Tim).
- Met Live kan de TRA/TSA-status direct uit EasyVFR komen (beter dan alleen EAUP); toon dan bron + tijd zoals in #13.
