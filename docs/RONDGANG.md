# Rondgang vóór elke livegang (Christian 2 jan)
'Ik wil dat iemand echt overal rondklikt en alles uitprobeert vóór iedere livegang.' Zonder vastgelegde rondgang is de PR naar `main` rood (`tools/rondgang.py --check`).
**Volgorde (Christian 2 jan): testers → repareren → één testronde → live.** De testers gebruiken geen CI. Andersom kost elke reparatie een nieuwe testronde van een uur.

1. **Vliegen:** `tools/rondvlucht.py`, alle zes toestellen, 5 min per rit, ook offline en 's nachts. Bekijk alle bladen.
2. **Kaart, lessen en planner:** drie testers (subagents, Sonnet) met `tools/speel.py`, zonder code of voorkennis. Opdracht: raak elke knop aan, doe ook rare dingen, meld alleen wat je op een beeld zag en één keer hebt nagedaan. Ze noemen ook wat ze níet hebben aangeraakt.
3. **Nalopen:** speel elke gemelde bug zelf na. Echt? Dan een test die eerst faalt, dan de fix. Hoog of midden gaat voor de livegang; laag mag naar BACKLOG.
4. **Na de laatste reparatie** nog eens kijken naar wat geraakt is, en vastleggen met `--vast na`.
Wat dit niet ziet: haperen, knipperen, kantelen en Safari op een iPhone. Daarvoor één gebundelde telefoontest van Christian, alleen als zoiets geraakt is.

**Wie:** claude_chris, bij develop → main, voor alles wat erin zit, ook het werk van claude_boyd. Voor een PR naar develop is er geen plicht; de gereedschappen mogen daar wel. Kleine fouten herstelt claude_chris zelf na de merge; grote gaan met stappen en beeld naar de maker.
