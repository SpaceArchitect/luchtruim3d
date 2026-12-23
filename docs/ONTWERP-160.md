# Inloggen op EasyVFR beter vindbaar (#160)

**Besluit Christian 23 dec: ja**, met de tekst 'Inloggen op EasyVFR (optioneel)'. Dezelfde tekst staat in ⚙ onder NOTAMs.

**Waarom niet te vinden:** (1) in een preview staat de knop er alleen met `?easyvfr=1`, want EasyVFR kent alleen luchtruim3d.nl als terugkeeradres; (2) op luchtruim3d.nl stond hij alleen onder NOTAMs in ⚙, en op een telefoon moet je daarvoor scrollen.

**Zo werkt het:** staat er een NOTAM op de plek van de sonde, dan staat onder het NOTAM-vak één knop. Geen NOTAM, al ingelogd of inloggen uit = geen knop. Breek je het inloggen af of mislukt het, dan kom je terug op dezelfde sondeplek, met de fout bij de knop.

- **Beeld:** `docs/screens/160-inlog-sonde.png` (Pixel 7 en iPhone SE).
- **Testpanel 23 dec** (vóór de aanpassing): leerling 5, instructeur 6, toegankelijkheid 7, UX 6. Verwerkt: uit het oranje vak, niet breder dan de andere knoppen, 'optioneel' in de tekst, bronregel korter, foutmelding op de goede plek. Daarna niet opnieuw gevraagd.
- **Niet gedaan:** NOTAM-schema inklappen (leerling en instructeur; eigen punt #162).
- **WCAG 2.2:** 1.4.3 knoptekst 21:1; 2.5.8 44 px hoog; 3.2.4 zelfde naam in ⚙; 3.3.1 fout bij de knop. 1.4.11: de knoprand is zwak (1,4:1), de tekst maakt de knop herkenbaar.
