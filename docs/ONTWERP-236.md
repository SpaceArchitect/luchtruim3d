# #236 Besturing: één gevoel voor alle toestellen (Christian 2 jan)
Zijn vraag: een joystick op mobiel voor de helikopter én de vliegtuigen, naast kantelen; op desktop de helikopter ook met de muis ("cyclic door te slepen, collective met het scrollwiel"), ook op een laptop met touchpad. "Test vooral de ideeën uit en vlieg ook zelf. Zo intuïtief mogelijk en volgens WCAG."

## Nu
Mobiel: pijlknoppen of kantelen; de helikopter heeft een hendel links voor de hoogte (collective), **geen** joystick. Desktop: toetsen en muis; scrollen = tempo, Shift/Ctrl + scrollen = zoom.

## Varianten (elk achter een ?stuur=-optie, in de app zelf)
- **Mobiel A:** joystick rechtsonder op de plek van de pijlen, hendel links blijft. **B:** joystick die verschijnt waar je duim landt. Vliegtuig: links/rechts bocht, omhoog/omlaag klimmen. Helikopter: voor/achter snelheid.
- **Desktop A:** slepen = cyclic, scrollen = collective. **B:** muis bewegen zonder knop = cyclic (handig op een touchpad). Scrollen met twee vingers is op een touchpad hetzelfde als een wiel.
- **Haken en ogen:** scrollen is nu het tempo; dat moet voor de helikopter dan ergens anders heen. Slepen mag niet botsen met rondkijken.

## Toegankelijk (WCAG 2.2)
Slepen mag nooit de enige manier zijn (2.5.7): pijlknoppen en toetsen blijven voor alles. Kantelen blijft uit te zetten (2.5.4). Joystick en hendel ≥ 44 px, zichtbaar contrast, naam en waarde voor een schermlezer.

## Kiezen
Zelf alle varianten vliegen, dan testers met `tools/speel.py` (telefoon, desktop, trillende hand): houd koers en hoogte, draai naar een doel, hang stil met de helikopter. Meten: tijd, afwijking, missers. De beste twee op Christians telefoon. Raakt touch: niet live zonder zijn test.
