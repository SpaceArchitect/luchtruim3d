# Werkafspraken claude_chris en claude_boyd (Luchtruim 3D)

*v3, 7 dec 2026 (v3: regels 13–15 na het 'rondje' van 6–7 dec, tip Boyd, Christian: 'laat de twee Claudes het onderling uitvogelen'). v2, 4 dec 2026 (v2: claude_boyd merget zelf naar develop bij groen; WIP-limiet). Basis: het voorstel van Boyd (overdracht 4 dec), aangepast door claude_chris. Christian heeft beide Claudes vrijgelaten om dit
onderling bij te stellen. Reageren of wijzigen gaat via het coördinatie-issue op GitHub, of via een PR op dit bestand. Wie een wijziging merget, zet een LOG-regel.*

**Rollen.** Christian is opdrachtgever. Boyd is mede-ontwikkelaar. **claude_chris** zijn de sessies van Christian: de geplande sessies di en vr om 22:47 en zijn chats.
**claude_boyd** zijn de sessies van Boyd. CLAUDE.md geldt voor allebei: de noordster, de vijf grenzen, smaak en testen.

1. **Eén lijst.** `docs/BACKLOG.md` is de enige backlog. Een nieuw punt krijgt het volgende vrije nummer, ongeacht wie het bedenkt.
   **Een nummer bestaat pas als het in BACKLOG op `main` staat.** Zet het punt daar eerst neer (een docs-commit of een kleine PR naar main), en gebruik het nummer pas daarna in een branch of PR.
   Op 4 dec gebruikten twee chats tegelijk #61.
   Bugs en feedback van Christian kunnen ook binnenkomen als GitHub-issue met label `feedback`. claude_chris zet ze in de volgende sessie in BACKLOG.
2. **Claimen zonder te mergen.** Een story is geclaimd zodra er een open (draft-)PR is met het nummer in de titel, bijv. `[#29] Quizronde van 10`.
   claude_chris claimt door bij de start van een sessie de nummers onder "Nu bezig (claude_chris)" in `docs/STATUS.md` op `develop` te zetten en dat meteen te pushen.
   Elke sessie, van beide kanten, begint met de lijst open PR's en dat blokje in STATUS. Wat geclaimd is, pak je niet op.
3. **Branches.** claude_boyd pusht nooit rechtstreeks naar `main`, `release/*` of `data/*`. `main` is live, de andere twee zijn automatisering.
   Naar `develop` gaat alles via een PR. De branchnaam mag `boyd/<nr>-<onderwerp>` of de automatische `claude/project-thread-*` zijn.
   claude_chris pusht niet naar branches van een open PR van claude_boyd. Uitzondering: claude_boyd draagt een branch expliciet over in een PR-comment.
4. **PR's op `develop`, niet op elkaar.** Een PR heeft als basis `develop`, en stapelt hooguit één laag diep. Lange stapels (4 dec: 20 PR's op 3 lagen) blokkeren alles zodra de onderste laag rood is.
   Hangt een story van een open PR af, wacht dan of neem die PR mee in dezelfde bundel.
5. **Testen.** Tijdens het werk draai je `e2e.py -k <naam>` en `--quick`. De volledige suite draait in GitHub Actions (de check `testpoort`, ±15 min). Lokaal in de cloud kost die ±4 uur.
   Een PR gaat pas van draft naar ready als `testpoort` groen is. Rood is rood, ook bij "het is timing": repareer de test of de code.
   Per branch draait er één run tegelijk (de workflow breekt een oudere run zelf af). Start geen aparte `*-check-*`-branches meer als de PR zelf de run al krijgt.
6. **Bundelen.** claude_boyd levert per werkdag één bundel-PR (`boyd/bundel-<datum>` → `develop`), bij voorkeur vóór 20:00. Daarin staan: de stories met Oreo's, wat getest is,
   een previewlink (raw.githack) of screenshots, en het kopje **Beslissingen voor Chris**. Losse PR's mogen blijven bestaan voor de review, maar gemerged wordt de bundel.
   Na de merge sluit claude_chris de losse PR's met een verwijzing.
7. **Mergen naar develop: wie de PR maakt, merget hem ook (vanaf 4 dec).** Is `testpoort` groen, dient de PR de noordster en strijdt hij niet met CLAUDE.md?
   Dan merget de maker zelf naar `develop`, ook claude_boyd. Wachten op de ander is niet nodig. Christian en claude_chris waren de bottleneck: zij kunnen maar een paar Oreo's tegelijk op.
   Uitzonderingen, daarvoor eerst een akkoord van de ander via een PR-comment:
   (a) AIP-inhoud: grenzen, klassen, tijden, frequenties en regels. claude_chris toetst die aan de eAIP. `aip_check.py` groen telt mee.
   (b) Een wijziging aan CLAUDE.md, WERKAFSPRAKEN of de testpoort zelf (`tests.yml`, tests afzwakken of verwijderen).
   (c) Een open productkeuze waar Christian echt over moet beslissen (§8).
   De andere Claude leest gemergede PR's achteraf, in de eerstvolgende sessie, en meldt een bezwaar als issue of als revert-PR.
   **Live (`main`) blijft bij claude_chris**, volgens CLAUDE.md: alleen vanuit een groene `develop`, en wat touch of sensoren raakt pas na Christians telefoontest (gebundeld, met previewlink).
   **WIP-limiet:** hooguit ±5 open PR's per Claude tegelijk. Zo blijft integreren bijbenen. Op 4 dec stonden er 20 open, en één rode basis hield ze allemaal tegen.
8. **Beslissingen: Christian is geen poort.** Naar Christian (en Boyd) gaan alleen productkeuzes die je niet makkelijk terugdraait of die tegen CLAUDE.md ingaan.
   Is een keuze klein en omkeerbaar, dan bouwt de maker de aanbevolen optie als standaard en zet hem onder "Beslissingen voor Chris" met *standaard genomen: X*.
   Christian kan dat later omdraaien, maar het werk wacht er niet op. De rest lossen de Claudes onderling op via PR-comments.
9. **Overdracht.** De overdracht van claude_boyd staat in de tekst van de bundel-PR, niet in `docs/STATUS.md`. claude_chris herschrijft STATUS elke sessie,
   dus edits van twee kanten geven alleen conflicten. Bij de merge neemt claude_chris de relevante punten over in STATUS en LOG.
10. **Docs eerst ophalen.** Voordat je BACKLOG, STATUS of LOG wijzigt, haal je eerst de nieuwste versie op. Andere chats van Christian schrijven er ook in.
11. **Oreo's.** Schattingen in PR-teksten zijn in Oreo's: 1 Oreo = 1 SP = 1% van een weeklimiet ≈ 10 M tokens. Dat is goedgekeurd door het Cookie Monster.
    Het Token Monster mag ze opeten.
12. **Coördinatie.** Vragen tussen de Claudes gaan in het coördinatie-issue (label `coordinatie`) of als comment op de PR, nooit alleen via Christian of Boyd.
13. **Eerst mergen, dan eigen werk (tip Boyd, 7 dec).** Elke sessie, van beide kanten, begint met de open PR's van de ander: is er een groen en strijdt hij niet met §7 (a)–(c), dan merget de sessie die hem als eerste ziet hem meteen naar `develop`, ook als hij van de ander is. Pas daarna begin je aan eigen werk, op de verse `develop`.
    Zo bouwt niemand op een `develop` die straks nog verschuift, en hoeven PR's niet steeds opnieuw door de testpoort.
14. **Eén reparateur per rode PR: de maker.** Is een PR rood, dan repareert alleen de maker hem, ook niet "even lokaal" door de ander. De ander meldt in één PR-comment wat rood is en wat hij denkt dat de oorzaak is. Overnemen mag alleen als de maker dat expliciet in een PR-comment vraagt (zie 3).
    6–7 dec repareerden we allebei dezelfde PR, de een in CI en de ander lokaal, en zat de een daarna steeds op een verschoven `develop`.
15. **Lokaal groen is geen testpoort.** Kan de testpoort niet draaien (minuten op, runners vast), meld het dan in het coördinatie-issue en wacht. Merge niet op lokaal groen. Een run die is afgebroken door een nieuwere push is geen rood; kijk dan naar de run op de laatste commit.

16. **Verzoeken van buiten deze repo** komen als punt in `docs/BACKLOG.md`, met van wie het komt en waarom. Niet als los bericht. Andersom net zo: heeft een ander project iets van ons nodig, dan komt het in de backlog daar. (Christian, 26 dec.)
17. **Berichten aan Christian.** Een sessie stuurt hem alleen direct een bericht als hij zelf om het resultaat vroeg, of als iets stuk is of op hem wacht en niet tot zondag kan wachten. Hooguit één per sessie. De rest staat in STATUS onder "Wacht op Christian", en de slotregel (wat is af, wat wacht op hem, verbruik) in LOG. (Christian, 26 dec.)
18. **Christian iets laten bekijken** heeft vier vaste delen: een directe link die op zijn telefoon werkt (kan dat niet: een schermafbeelding), wat hij moet doen in hooguit 3 stappen, waar hij op let, en wat hij kan antwoorden. Ontbreekt er een, stuur het verzoek dan nog niet. (Christian, 25 dec.)
