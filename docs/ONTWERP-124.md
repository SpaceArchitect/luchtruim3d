# Ontwerp #124 — terrein laag bij de grond (18 dec 2026, claude_chris)

*Voor Christian: kies één optie (of "eerst A1 en dan kijken"). Niets hiervan is gebouwd.*

## Wat er nu misgaat (oorzaak 11 dec, LOG)
- Het reliëf (Copernicus, 250 m per pixel) zit al in de GPU: elk grondmateriaal schuift in de vertex shader omhoog met `terrH`.
- Maar een vlak schuift alleen op zijn **eigen hoekpunten** mee. Het grondraster heeft cellen van 1,6 km en bos, heide en zand hebben vaak hoekpunten op kilometers afstand.
  Daartussen loopt het vlak als een rechte koorde door de heuvel: het verdwijnt erin of zweeft erboven.
- Bomen staan wél precies op `terrH`, dus ze lijken te zweven of weg te zakken ten opzichte van die koorde.
- Op 500 ft boven Zuid-Limburg zie je dat meteen. Op 3000 ft boven de polder valt het niet op.

## Opties

| | Wat | Lost op | Kosten op de A55 (schatting) | Bouwen |
|---|---|---|---|---|
| **A** | **Meeschuivend grondraster + bodemmasker.** Eén fijn raster rond het toestel (bijv. 128×128 cellen van 125 m = 16 km), vastgeklikt op de rasterstap zodat het niet "zwemt". Daaromheen een grof raster tot de horizon. De bodemsoort komt niet meer uit losse vlakken maar uit een **maskertextuur** per tegel (bos/heide/zand/water/bebouwing, 25–50 m per pixel), één keer gemaakt onder het laadscherm. De fragment shader kleurt met het masker plus het detail dat er al is (#20). | Alles: grond volgt het reliëf op 125 m, bomen en grond liggen op dezelfde `terrH` | **Minder** draw calls (honderden vlakken → 2–3 rasters; helpt #5). Wel ±33k driehoeken en een textuuropvraag per hoekpunt; WebGL2 op een Mali-G52 kan dat. Maskers: ±1–4 MB GPU-geheugen. | 8–10 SP, in 3 stappen |
| B | **Vlakken verfijnen.** Elk landgebruikvlak bij het bouwen van de tegel opdelen tot hoekpunten om de 250 m. | Koorden (grotendeels) | **Meer** hoekpunten overal (×5–10), draw calls blijven; meer werk bij het tegelbouwen → stotterrisico (harde eis) | 3–4 SP |
| C | **Pleister.** Reliëf onder vlakken afvlakken + diepte-offset. | Alleen het doorschijnen | Gratis | 1 SP, maar het landschap wordt weer plat waar het mooi was |

## Aanbeveling: A, in stappen (na elke stap meet Christian op de A55)
1. **A1 (3 SP): alleen het meeschuivende raster.** De huidige vlakken blijven, maar het grondvlak zelf volgt het reliëf fijn. Je ziet meteen of de A55 het raster trekt (fps).
2. **A2 (4 SP): het bodemmasker.** Bos/heide/zand/water uit het masker in plaats van uit vlakken (dichtbij). Ver weg blijven de vlakken staan (LOD).
3. **A3 (2 SP): LOD voor objecten** (bomen, huizen, herkenningspunten minder ver weg), zoals Christian op 9 dec vroeg. Helpt ook #5.

**Vangnet:**
- `d_ground_follows`: op 200 willekeurige plekken rond het toestel ligt de getekende grond (raycast op het raster) binnen 5 m van `terrM`. Vandaag faalt die test, en dat moet ook.
- `d_no_new_gpu`: het raster schuift alleen via een uniform, dus er komt niets nieuws naar de GPU.
- `d_smooth_flight`, en fps op de A55 (Christian, ?fps=1).
- Zicht/horizon (deel 3) is al gedaan op 12 dec (labels tot 3,83·√h km).

## Wat ik van Christian nodig heb
- **Keuze: A (aanbevolen), B of C.** Bij A bouw ik A1 en vraag ik daarna een A55-meting (5 min vliegen laag boven Zuid-Limburg met ?fps=1).
