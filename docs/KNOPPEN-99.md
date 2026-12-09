# #99 Knoppen-inventaris (8 dec, claude_chris) — "less is more"

*Invoer voor één UX-ronde (`docs/UX-TESTEN.md`: UX-expert, testers met een beperking, WCAG-toets), daarna beslist Christian. Niets hiervan is besloten; het zijn kandidaten.*
Geteld met Playwright (zichtbare knoppen, links, invoervelden, segmentknoppen; headless, dus zonder kantelsensor: op een telefoon met kantelen vallen ▲◀▶▼ weg).

| Scherm | desk | Pixel 7 | P7 liggend | iPhone SE |
|---|---|---|---|---|
| Start | 9 | 9 | 8 | 9 |
| Kaart + sonde | 10 | 7 | 8 | 6 |
| ⚙ Weergave open | 21 | 17 | 14 | 13 |
| Vliegen (zonder kantelen) | 10 | 14 | 15 | 14 |

## Wat er staat
- **Start:** tijd · Kaart · Mijn missies · Zweef · Motor · Ballon · Uitdaging van vandaag · Rondleiding · Waar ben ik?
- **Bovenbalk (kaart):** tijd · ⌂ Home · → Vliegen · 🧭 Route · Aa (alleen breed) · ⚙
- **Sonde:** ✕ · 📏 Doorsnede vanaf hier · 🧭 Route vanaf hier · 💬 Klopt dit niet? (telefoon: ▾ meer)
- **⚙ Weergave:** hoogteband (3000 ft · 4500 ft · FL065 · Alles) · toon (Alles · CTR/TMA · Gevaren · RMZ/TMZ) · Rustig/Rijk · camera (Schuin · Boven · Zij) · overdrijving-schuif · 💬 Feedback (+ vinkjes, deels verborgen)
- **Vliegen:** tijd · ⌂ · → Kaart · Aa (breed) · ⚙ · toestelwissel · 'buiten UDP ⓘ' · ⏪ · ▶/❚❚ · ⏩ · (telefoon zonder kantelen: ▲ ◀ ▶ ▼ · Looping)

## Kandidaten om te schrappen of samen te voegen (eerst bestaand element, les #88)
1. **🧭 Route in de bovenbalk** — de sonde heeft al '🧭 Route vanaf hier'. Eén ingang is genoeg (de sonde), bovenbalk −1. Risico: route zonder sonde-tik minder vindbaar → testers.
2. **Aa** (#98) — als de standaard AA haalt: weg uit de bovenbalk, grote letters als één regel in ⚙ (of het vergrootglas-variant). Bovenbalk −1 op breed.
3. **Tijd op het startscherm** — kies je pas als je kaart of vliegen in gaat; op het startscherm −1.
4. **Rondleiding + Waar ben ik?** — samen één tegel 'Leren' met twee keuzes erin; start −1.
5. **Camera Schuin/Boven/Zij** in ⚙ — slepen en knijpen doen hetzelfde; ⚙ −3 (behalve als testers met een motorische beperking ze nodig hebben: WCAG 2.5.7 slepen moet een alternatief hebben → dan houden).
6. **Rustig/Rijk** naast 'toon' en relaxmodus — drie manieren om minder te zien; samenvoegen tot één keuze; ⚙ −2.
7. **Looping-knop** (telefoon) — speels, maar elke knop moet zich bewijzen; achter lang drukken op ▲ of alleen via Shift+S/kantel-looping; vliegen −1.
8. **Toestelwissel in de HUD** — ook via ⌂ Home; houden als testers hem gebruiken.

Let op WCAG bij elke schrap: 2.5.7 (slepen heeft een alternatief), 2.5.8 (doelgrootte), 3.2.3 (consistente navigatie). Vangnet na de ronde: aantal zichtbare knoppen per scherm vastleggen in de suite (mag dalen, niet stilletjes stijgen).
