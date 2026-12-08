# Ontwerpnotitie #97 — vervaging in vliegen én kaart

*8 dec 2026, claude_chris. Status: **ontwerp, nog geen code**. Volgt `docs/UX-TESTEN.md` (De UI staat, WCAG-toets, testers met een beperking, less is more). Christian 7 dec: 'Willen we een story om vervaging in vliegen en kaartmodus te onderzoeken? Daar komen waarschijnlijk panelrondes aan te pas.'*

## Wat er nu is (code, 8 dec)
| Mechanisme | Waar | Hoe | Modus |
|---|---|---|---|
| Afstandsvervaging (#70, 5 dec) | `fadePatch` op elk luchtruimmateriaal (vangnet d_dist_fade) | alfa × (1 − 0,75 · smoothstep(12, 35 km)) per pixel | alleen vliegen; uit bij hoog contrast |
| Arcering P/R/D en vloeren | `hatchMat` (d_hatch_fade) | < 4 km egale tint, vanaf ±12 km strepen | altijd |
| Mist | `THREE.Fog` | vliegen 160–340 km; kaart: begint op 1,4× en is vol op 2,8× de zoomafstand | altijd |
| Gewicht per klasse | `WEIGHT` | E × 0,35, A × 0,5, gearceerd × 2,4 | altijd |
| Hoogteband (#56) | `aboveBand` | volumes boven je plafond gedimd, zonder label | altijd |

## Vragen (uit Christians vraag en de noordster)
1. **Kaart ver uitgezoomd** is druk (heel NL, 450+ volumes): helpt vervaging met de afstand tot het kijkpunt (niet de camera), zodat het gebied rond de sonde scherp blijft?
2. **Vliegen op een telefoon**: zijn 12/35 km goed? Op 6× overdrijving staat de camera ±5 km achter en boven het toestel; een CTR op 15 km is al half doorzichtig.
3. **Gevaren reiken verder** (CLAUDE.md): P/R/D en TRA/TSA vervagen nu even hard als een klasse E. Moeten gevaren later vervagen?
4. **Kleur = betekenis**: vervaagde kleuren lijken op elkaar (kleurenblind); tekst (label) is het tweede kanaal, maar labels verdwijnen ook op afstand.

## Varianten (achter `?fade=` in de app, standaard ongewijzigd)
- **A (nu):** vliegen 12→35 km, kaart niets.
- **B: gevaren later.** Zoals A, maar P/R/D/TRA/TSA/PJA pas vanaf 20→50 km. Kaart niets.
- **C: kaart rond de sonde.** Zoals B; in de kaart vervaagt luchtruim met de afstand tot het kijkpunt (controls.target): 0–25 km scherp, 25–80 km tot 30%.
- **D: rustig.** Zoals C, en klasse E/G-randen ook in de kaart dunner.
Less is more: geen nieuwe knop; de keuze wordt de standaard, niet een instelling.

## Galerij en testpanel
- Per variant: kaart (heel NL, regio, sonde Eindhoven), vliegen (Veluwe, Schiphol-TMA, Volkel) × 4 vormen.
- Testpanel (Sonnet-rollen, alleen screenshots): leerling-vlieger, instructeur, UX-expert, toegankelijkheid + testers met een beperking (slechtziend, kleurenblind, motorisch, dyslexie).
- WCAG: 1.4.11 contrast niet-tekst ≥ 3:1 voor randen die betekenis dragen (gevaren dichtbij), 1.4.1 kleur niet als enige kanaal (labels/arcering blijven), 2.3.3 beweging (vervaging verandert niet zonder camerabeweging).

## Vangnet (eerst rood)
- d_dist_fade uitbreiden: gevaren hebben in vliegen op 25 km nog ≥ 80% dekking (variant B+).
- Kaart (C+): een volume onder de sonde is scherp (lfK = 0 binnen 25 km van het kijkpunt), een volume op 100 km is gedimd.
- d_hatch_fade, d_label_budget, d_smooth_flight ongewijzigd groen.

## Voor Christian
Eén blad per variant (kaart + vliegen, telefoon staand), met het advies van het panel en één aanbevolen variant.
