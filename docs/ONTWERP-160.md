# Inloggen met EasyVFR beter vindbaar (#160, 22 dec)

**Waarom niet te vinden:** (1) in een preview staat de knop er alleen met `?easyvfr=1`, want EasyVFR kent alleen luchtruim3d.nl als terugkeeradres; (2) op luchtruim3d.nl staat hij onder NOTAMs in ⚙, en op een telefoon moet je daarvoor scrollen.

**Voorstel (proef, achter `?inlog=sonde`):** staat er een NOTAM op de plek van de sonde, dan staat onder die NOTAM één knop 'Inloggen met EasyVFR'. Geen NOTAM = geen knop. De regel in ⚙ blijft.
Op 21 dec koos Christian voor 'optioneel extra', daarna stond de knop bewust niet meer in *elke* sonde. Daarom eerst laten zien.

- **Raakt:** alleen de uitgeklapte sonde. Eén knop erbij, geen nieuw scherm.
- **WCAG:** 2.5.8 doelgrootte: 44 px hoog, volle breedte. 1.4.3 contrast: bestaande knopstijl.
- **Beeld:** `docs/screens/160-inlog-sonde.png` (Pixel 7 en iPhone SE).
- **Testpanel:** nog niet gedaan; eerst Christians richting.

**Vraag aan Christian:** knop bij een NOTAM in de sonde aanzetten, ja of nee?
