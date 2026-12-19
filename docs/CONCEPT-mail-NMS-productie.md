# Concept: productietoegang NMS-API (voor Christian, #46)

*Christian verstuurt zelf (grens 4). Aan: 7-AWA-NAIMES@faa.gov · onder ticket INC0037604. Pas aan wat je wilt. Na verzending: deze file mag weg (LOG-regel).*

---

**Subject:** NMS API – request for production access (ticket INC0037604)

Dear NAIMES team,

Thank you for the staging access to the NMS API that you granted on 8 December 2026 (ticket INC0037604).

We have completed our own validation. From 9 to 16 December we compared the staging NOTAM data for the Amsterdam FIR (EHAA) daily with the official Dutch pre-flight briefing. The API returned 151–178 of the 153–182 Dutch NOTAMs per day. It missed 2–4 per day, and none of those concerned airspace (Q-codes R, W or A). They were aerodrome, obstacle and IFR items only.

Our use case: luchtruim3d.nl is a free, non-commercial educational website that helps Dutch general-aviation student pilots understand the airspace in 3D. We would like to show active airspace and warning NOTAMs (Q-codes R and W) for the Netherlands on the map. We stay within the published limits: one request every few hours from a single server-side job (4 per day, one 100 NM circle), cached, so visitors never call the API directly. Following your Terms of Service, we do not label the data as FAA data, we state that it may be incomplete, and we always point users to the official briefing.

Could you please grant us production credentials? The current staging client can then be retired.

Kind regards,
Christian Niemeijer
luchtruim3d.nl
