# Ontwerpnotitie #88 — missieoverzicht en 4/5-poort

*6 dec 2026, claude_chris. Status: **ontwerp, nog geen code**. Eerst deze notitie, dan stap 0 (meting), dan bouwen, dan Christian screenshots.*
*Regel (Christian 6 dec, `docs/UX-TESTEN.md`): de UI staat. Iets nieuws past zich aan de bestaande schermen aan, niet andersom.*

## Wat Christian wil (issue 41 + chat 6 dec)
- Overzicht van de missies met de behaalde sterren; elke missie opnieuw vliegen.
- Reeks **per toestel**. Door naar de volgende pas met **≥ 4 van de 5 ⭐** (harde eis).
- 'Doel gehaald' en 'geen overtreding' zijn verplicht (zonder die twee telt een missie nu al niet als gehaald); strakke route, radio en 200 ft marge zijn uitwisselbaar.
- Oude scores (max 3 ⭐, vóór 4 dec) hoeven niet te tellen.
- Op termijn een campagne (rondleiding → sneltoetsen → oplopend). Niet in deze story.

## Wat er al is (niet verbouwen)
| Plek | Nu | Raakt #88? |
|---|---|---|
| Startscherm, kaart Vliegen | regel "Missies met één leerdoel · 3 van 25 gehaald" (liggend verborgen) | alleen de **tekst** van die regel; geen nieuwe knoppen of tegels |
| Eindmelding missie | "✅ Missie geslaagd … 3/5 ⭐ … 7/9 missies met dit toestel · ⭐ 31 · ▶ = volgende opdracht · 🎯 Nieuwe opdracht" | één extra knop in de bestaande knoppenrij |
| ⚙ → Meer instellingen → Voortgang | samenvatting + voortgangscode | één regel "Missies bekijken" bij de samenvatting |
| Startvenster (#modal) | kaart / vliegen / uitdaging / rondleiding / quiz | **niet** aanraken: geen extra tegel, geen herschikking |

## Ingang: drie bestaande plekken, geen nieuwe tegel
1. **Eindmelding (hoofdingang).** Na elke missie, het moment waarop je aan je score denkt: knop **"📋 Overzicht"** naast "🎯 Nieuwe opdracht". Bij < 4 ⭐ wordt ▶ "opnieuw" (zie poort).
2. **Startscherm, regel onder Vliegen.** De bestaande tekst "3 van 25 gehaald" krijgt een › en wordt aantikbaar (tikvlak ≥ 44 px via padding, zelfde letter en plek). Bij 0 gehaald blijft de regel zoals nu (geen ingang nodig: er is nog niets te zien). Liggend is de regel verborgen: daar via 1 of 3.
3. **⚙ Voortgang.** "Missies bekijken ›" naast de samenvatting. Vindbaar voor wie zijn voortgang zoekt; kost geen ruimte in beeld.

*Afgewezen:* derde tegel onderaan (testpanel 6 dec koos die 3–1, maar hij paste alleen door het startscherm te verbouwen: titel weg op 320 px, liggend 4 kolommen) en een knop rechts in de kaart Vliegen (maakte de kop hoger, concurreerde met de toestelknoppen).

## Het overzicht zelf
- **Eigen venster** in dezelfde stijl als het startvenster (zelfde box, rand, schaduw, knoppen), geopend boven de huidige modus. Sluiten met ✕ of Esc → terug waar je was (vliegen blijft gepauzeerd). Eén menu tegelijk: openen sluit ⚙/sonde.
- Kop: "Mijn missies" + ✕. Tabs Zweef / Motor / Ballon (role=tab), standaard het huidige toestel.
- Per regel één regel tekst: nummer · **titel** · niveau, rechts de sterren als "★★★☆☆ 3/5" (smal: "★ 3/5"). Geen afgekapt leerdoel; het leerdoel staat in de aria-label en op desktop als tweede regel (volledig, geen …).
- Status: **gehaald** (sterren), **volgende** (blauwe rand + het woord "Volgende" + "nog 1 ⭐ nodig om door te gaan"), **op slot** (slot-icoon, aria-disabled, label "op slot: eerst de vorige met 4 ⭐"). Geen voetnoot onderaan.
- Tik = die missie vliegen (zelfde laadscherm "Missie klaarzetten…" als nu). Op slot = niets.
- Na de vaste reeks: gegenereerde uitdagingen ("Uitdaging 1, 2 …") die je gehaald hebt + de volgende. Dagelijkse uitdaging niet in het overzicht (eigen tegel).
- De disclaimer blijft in de voetregel (#82); in het venster niet nog eens.

## Poort (logica)
- `misPassed(id)` = gehaald én (geen score bewaard óf score ≥ 4). Volgende missie = eerste in de reeks die niet door is. Gegenereerd: eerste niveau L dat niet door is.
- Eindmelding bij gehaald met < 4 ⭐: "▶ = opnieuw · nog N ⭐ nodig om door te gaan" en knop "↻ Opnieuw"; welke sterren misten staat er al (☆ met reden).
- Tellers (startscherm, eindmelding, ⚙) tellen "door" i.p.v. "gehaald".
- Niet geraakt: dagelijkse uitdaging, vrij vliegen vanaf de sonde (GEN_HERE), relaxmodus.

## Vormen
| Vorm | Ingang | Overzicht |
|---|---|---|
| desk 1280×800 | eindmelding, startregel, ⚙ | 2 regels per missie, ±8 zichtbaar |
| Pixel 7 staand | idem | 1 regel per missie, lijst scrollt, ≥ 6 zichtbaar |
| Pixel 7 liggend | eindmelding, ⚙ (startregel is daar verborgen) | venster over de volle hoogte, ≥ 3 regels zichtbaar |
| iPhone SE 320 | idem staand | "★ 3/5", titel nooit afgekapt (2 regels mag) |

## Stap 0: kan elke missie 4 ⭐ halen?
Anders loopt de reeks vast. Meting met de planner-route (`d_missions_flown`, beste van around/refuse/dismiss, testpoort 6 dec): **alle 25 vaste missies ≥ 4 ⭐**; zweef 8× 5, motor 10× 5, ballon 6× 5 en bvught 4. Nu een harde eis in `d_missions_flown`.

## Testplan (bugklassen → vangnet, eerst rood)
- Poort: 3 ⭐ → zelfde missie, 4 → volgende, geen score → door (d_mission_list).
- Reeks vastgelopen: elke vaste missie ≥ 4 ⭐ met de planner-route (d_missions_flown).
- Modus-overgang: overzicht openen tijdens vliegen → gepauzeerd, sluiten → zelfde toestand; missie kiezen → precies die missie (ook gegenereerd, ook als die nog gemaakt moet worden).
- Eén menu tegelijk / melding wint (d_one_menu, d_menu_notice uitbreiden met het overzicht).
- Schermvorm: venster past op 4 vormen, regels ≥ 44 px, niets afgekapt, startscherm **pixel-gelijk** aan vóór de wijziging behalve de regel onder Vliegen (screenshot-vergelijking).
- Regressie: d_start_next, d_mission_order, d_stars, fly_mission-helper (zet alleen l3d_missies).

## Wat Christian te zien krijgt (vóór een PR)
Galerij van de hele app × 4 vormen met de drie ingangen en het overzicht (gehaald / volgende / op slot), plus de eindmelding met 3 ⭐ en met 5 ⭐.
