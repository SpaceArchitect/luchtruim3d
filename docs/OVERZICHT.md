# Overzicht voor Christian

*Eén scherm. Elke sessie werkt dit bij aan het eind. Bijgewerkt: 12 dec 2026, ±00:15 (sessie vr 11 dec).*

## Live (luchtruim3d.nl)
- Nog de versie van 9 dec (nieuw ⚙-menu). De fixes van vannacht staan in **PR 134** en gaan live zodra de volledige testpoort groen is (geen touch/sensoren, dus zonder telefoontest).

## Vannacht gebouwd (PR 134)
- **AIRAC-alarm (issue 133) was vals**: de controle gebruikte een te kleine kaartregio. Data = LVNL, 0 verschillen. Issue dicht.
- **Jouw issues 129–131:** nachtmodus startscherm + missieoverzicht leesbaar · **FL045** i.p.v. 4500 ft · les: **'Geen klaring, wel eerst oproepen (RMZ)'** · routelijnen niet meer scheef (spiegelfout) · **spatie = Verder** · draaipunt toestel op 25% koorde
- **Backlog-bugs:** missies rond militaire CTR's spelen op eigen tijd (di 10:00) · oplichten werkt voor elke soort · minder meldingen bij stijgen (eerst een hint, pauze pas op 2 s) · **Esc** = eerst venster dicht, dan home · 'moetje' weg
- **Twee nieuwe missies:** Langs Twente (ATZ/RMZ, regel uit de AIP) en Over de heuvels (Zuid-Limburg, TMA vanaf 1500 ft boven ±550 ft grond)
- Elke fix heeft een test die eerst faalde (13 nieuwe/verscherpte tests).

## Wacht op jou (graag gebundeld)
1. **Sonde-lade korter (#121)**, kijk op je telefoon: tik in de kaart, klap een regel open. Nieuw: https://raw.githack.com/SpaceArchitect/luchtruim3d/claude/nifty-hopper-ko7dts/index.html?sonde=kort · oud: dezelfde link zonder `?sonde=kort`. Testpanel koos unaniem 'kort'. Ja = standaard.
2. **Issue 130**: 'één klik sluit de routeplanner': tijdens punten kiezen of tijdens de briefing?
3. **Labels vliegend:** max ±40 km (jouw 5 dec) of tot de horizon (9 dec: op FL065 ±170 km)?
4. Correctiemail NOP Office · antwoord Aviosim · BrowserStack in februari opnieuw

## Live data
- **NOTAMs:** vergelijking FAA ↔ EasyVFR loopt tot 16 dec (data-nms-fout van 10 dec hersteld).
- **EAUP/EUUP:** vanaf 23 dec bouwen en tonen. **AIRAC-wissel:** 24 dec.

## Open PR's
- PR 134 (vannacht, wacht op testpoort) · PR 135 (testpoort sneller, wacht op Boyd)
