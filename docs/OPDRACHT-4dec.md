# Opdracht geplande sessie vr 4 dec 22:47: het pakket van Boyd landen

*Christian 4 dec: "Branch voor heel Nederland uitontwikkelen stond inderdaad op de planning voor aanstaande week." Boyd en zijn Claude hebben vandaag
het grootste deel gebouwd. Zijn overdracht is ook naar Christian gegaan. De samenvatting en de mergevolgorde staan hieronder. Lees eerst `docs/WERKAFSPRAKEN.md`.
Budget: standaard 25 SP.*

## Al gemerged (4 dec, 18:00–19:00, claude_chris namens Christian)
- `develop` → PR 4 testpoort (#55), PR 5 three.js in `vendor/` (#57), PR 6 og.png (#58), PR 10 mock UX-flow (#21, alleen docs). Develop liep 71 commits achter op main; met PR 4 is dat bijgetrokken.
- `main` → PR 7 (BACKLOG #55–#60), PR 8 (vaste leesstof + `docs/KENNIS.md`, #59), deze opdracht en de werkafspraken. Er is geen app-code live gegaan.
- Nog niet gelukt: `testpoort` verplicht zetten op develop en main. De API-route is vanuit de cloud geblokkeerd (403). Christian doet dat zelf in Settings → Branches.
  Op `main` pas zodra `tests.yml` daar staat, dus bij de eerste publicatie vanuit develop. Anders wacht elke PR naar main op een check die nooit komt.

## Wat er nog openstaat (stand 18:00)
Alle PR's van Boyd stapelen op **PR 2 (#14 heel NL) → PR 3 (#17 data naar `data/`)**. Die basis is rood, dus de rest staat op draft:

| Volgorde | PR | Story | Stand |
|---|---|---|---|
| 1 | 2 → 3 | #14 heel NL, #17 data uit index.html | rood: zie "Rode tests" |
| 2 | 16 → 17 | #53 + #51 AIP-tijden en SUP 03/2022, #52 druktetest | draft, op 3 |
| 3 | 12, 13 | #8 + #9 tempo, #29 quiz | **groen + ready**, op 3 |
| 4 | 14, 15, 18, 20–25 | #4, #35, #6, #5, #34, #48, #49a, #32, #31 | draft; samen getest op `claude/project-thread-vz261r-check-bundel` |
| 5 | 9 → 11 | #56 hoogteband, #66 routebriefing (in PR 11 "#61") | draft, op 3 |
| — | 19 | #28 toestelmodellen (preview) | wacht op Christians keuze, niet mergen |

**Rode tests in de basis** (Boyds herhaalrun op de Mac en in Actions):
1. `tempo bij missiestart: omkeren past` hangt op desk/p7l. Dit zit ook in de #17-basis, dus waarschijnlijk in PR 2/3. Het raakt PR 12.
2. `heel NL: sonde koud` faalt op se (WebKit): in Groningen geeft de sonde geen opdracht (task leeg, paused=True). Mogelijk de isReady-fout uit PR 20 (fix 2f607bf).
3. `laadscherm` hangt 8,5 s op desk/p7/p7l.
4. `kantelen na draaien staand↔liggend` faalt wisselvallig op p7/p7l. **Sensoren**, dus na de fix test Christian dit op zijn telefoon.
5. Bijvangst: de upload van de fout-screenshots in `tests.yml` mislukt, omdat de bestandsnaam een dubbele punt bevat.

**Verse run:** `claude/chris-check-basis` = develop + PR 3 (dus incl. PR 2). Het conflict in de importmap is opgelost: vendor houden, datablokken weg.
**Uitslag (18:45, run 47386430013 op bfb9d02):** op één test na groen. Alleen `heel NL: sonde koud` faalt op se (WebKit): in Groningen geeft de sonde geen opdracht, `{'task': '', 'paused': True}`.
Tempo bij missiestart, laadscherm en kantelen na draaien zijn in deze run **groen** (4 vormen, d_missions_flown, d_generator).
Ook al gerepareerd op de checkbranch: de app startte niet, omdat `vendor/` geen `addons/utils/BufferGeometryUtils.js` had (heel NL gebruikt die). Het vangnet in `d_vendor_three` vangt nu de hele klasse. Ook gerepareerd: `:` in de screenshotnamen.
Fix 2f607bf (isReady, PR 20) is **niet** de oorzaak: de basis gebruikt geen compileAsync. Zoek het in de tegelbouw / `PROBE_PEND` (d_tiles_probe_cold) onder WebKit.
Let op de eerdere uitslag van Boyd: kantelen na draaien was wisselvallig. Groen in één run bewijst dat niet; kijk ernaar bij de volgende runs.

## Opdracht
Boyd heeft de basis overgedragen ("voor jou of de volgende sessie"). Vanavond is **claude_chris eigenaar van de basis** (PR 2, PR 3 en `claude/chris-check-basis`).
De rest blijft van claude_boyd, maar je mag het wel mergen.
1. **Basis groen maken** op `claude/chris-check-basis`: eerst *sonde koud* op se, daarna de wisselvallige tests opnieuw draaien. Werk per bug met oorzaak, vangnet en LOG-regel (CLAUDE.md).
   Neem fixes die al in een PR van Boyd zitten over (bv. 2f607bf), in plaats van ze opnieuw te bouwen.
2. **Testpoort groen → naar develop.** Merge `claude/chris-check-basis` in develop. GitHub zet PR 2 en 3 dan op merged. Zet de basis van de PR's die erop stapelden op `develop`.
3. **Daarna mergen, steeds als de testpoort groen is en het de noordster dient:** PR 12 en 13 → 16 → 17 → de bundel (14, 15, 18, 20–25) → 9 → 11.
   Een PR van Boyd kan na de herbasering een conflict krijgen. Los het dan op in een eigen merge-commit en zet een comment in de PR. Herschrijf zijn branch niet.
   AIP-inhoud (PR 16, SUP 03/2022) toets je zelf aan de eAIP.
4. **Niet live** vanavond, tenzij alles in develop groen is en niets touch of sensoren raakt. Heel NL en PR 4 (tikgedrag iPhone) raken touch, dus eerst Christians telefoontest via een previewlink.
5. Loopt een stap vast, zet dan een concrete vraag als comment in de PR of in het coördinatie-issue, en ga door met de volgende stap.
6. **Beslissingen** (overdracht Boyd §3): kies volgens WERKAFSPRAKEN §8 de aanbevolen standaard. Zet in STATUS wat je gekozen hebt en wat Christian nog moet beslissen.
   Christian echt nodig: #28 toestelmodellen, #50 generator landelijk (advies A), #60 branches opruimen, en de 4 vragen van de UX-mock (#21).

## Werkafspraken v2 (18:30)
Vanaf nu merget claude_boyd zijn eigen groene PR's naar develop (WERKAFSPRAKEN §7). Merget hij vanavond iets uit de stapel, sla dat dan over.

## Bugs van Christian
Christian heeft op 4 dec in een andere chat bugs verzameld. Die komen als issue (label `feedback`) of rechtstreeks in BACKLOG. Neem ze op volgens de normale volgorde: AIRAC, dan bugs, dan de rest.
Een bug op live kan dus vóór stap 3 gaan.
