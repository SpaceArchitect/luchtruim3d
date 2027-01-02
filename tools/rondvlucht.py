#!/usr/bin/env python3
"""Rondvlucht: zelf vliegen vóór elke livegang (Christian 2 jan: 'Heb je zelf al eens rondgevlogen in de app? Ik durf te wedden dat je dan veel meer bugs zou vangen').

  python tools/rondvlucht.py <map> [rit ...] [--min 5]      ritten: zie RITTEN; zonder naam alle ritten

Vliegt als een gebruiker: volle telefoonresolutie, de echte knoppen, meldingen lezen en doorvliegen, bochten, klimmen, dalen, kaart en terug. De app-klok loopt in stapjes van 40 ms door, hoe traag deze
machine ook tekent; een minuut vliegen is dus echt een minuut. Elke 6 s en bij elke melding een beeld; per rit een blad <map>/<rit>-N.jpg en een verslag.
BEKIJK de bladen en vraag je per beeld af: klopt de grond, klopt de kleur met de tekst, weet ik of ik hier mag vliegen? Wat dit niet laat zien: haperen, knipperen en kantelen. Daarvoor blijft een echte telefoon nodig."""
import argparse, asyncio, os, random, sys
os.environ.setdefault('E2E_PORT', str(random.randint(9000, 29000)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2e
from speel import KLOK
from playwright.async_api import async_playwright
# naam: toestel, lengte, breedte, uur, offline, tempo-stappen omhoog
RITTEN = {'zeeland-offline': ('motor', 4.05, 51.60, 12, True, 0), 'wadden': ('ulv', 5.75, 53.26, 12, False, 0), 'randstad': ('heli', 4.55, 52.02, 15, False, 0),
          'veluwe': ('glider', 5.88, 52.08, 12, False, 0), 'limburg-nacht': ('motor', 5.85, 50.90, 22, False, 0), 'betuwe-ballon': ('balloon', 5.60, 51.90, 9, False, 1),
          'kust-paraglider': ('para', 4.62, 52.62, 14, False, 1)}
assert {r[0] for r in RITTEN.values()} == {'glider', 'motor', 'balloon', 'para', 'ulv', 'heli'}, 'elk toestel minstens één rit'  # 2 jan: de paraglider ontbrak (Christian)
STAND = """()=>{const v=window.__vfr,t=i=>{const e=document.getElementById(i);return e?e.innerText.replace(/\\s+/g,' ').slice(0,170):''};return {p:v.PAUSED,m:t('banner'),l:t('loc'),k:document.getElementById('banner').className}}"""


async def rit(p, map_, naam, minuten, url):
    from PIL import Image
    ac, lo, la, uur, offl, extra = RITTEN[naam]; b = await p.chromium.launch(args=e2e.ARGS, executable_path=os.environ.get('PW_CHROMIUM') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None))
    c = await b.new_context(**p.devices['Pixel 7']); await c.add_init_script(KLOK); g = await c.new_page(); fout, beelden, log = [], [], []; g.on('pageerror', lambda e: fout.append(str(e)[:200]))
    dicht = [False]
    async def net(r): await (r.abort() if dicht[0] else r.fallback())
    await c.route('**/data/osm-nl/**', net); dicht[0] = offl  # offline: wat nog niet geladen was, komt niet meer
    await g.goto(url); await g.wait_for_function('()=>window.__vfr&&!window.__vfr.GATE.on', timeout=120000); await g.wait_for_timeout(1500)
    await g.evaluate("([u])=>{const v=window.__vfr;v.CUSTOM={dow:2,min:u*60,hol:false};v.TIMEMODE='custom';v.applyTime()}", [uur])
    await g.tap('#modal [data-ac=map]'); await g.wait_for_timeout(1500); await g.evaluate("([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PROBE,{x,n,user:true,name:'rondvlucht'});v.showProbe()}", [lo, la]); await g.wait_for_timeout(800)
    await g.evaluate("(a)=>window.__vfr.setMode('fly',a)", ac); await g.wait_for_timeout(6000)
    await g.evaluate("()=>window.__klok.stil()"); loop = lambda ms: g.evaluate('ms=>window.__klok.loop(ms)', ms)
    async def foto(wat): pad = os.path.join(map_, f'_{naam}_{len(beelden):03d}.png'); await g.screenshot(path=pad); beelden.append((pad, wat))
    await foto('start'); t = 0; oud = None
    while t < minuten * 60:
        s = await g.evaluate(STAND)
        if s['p'] or ' kort' in s['k']:
            if s['m'] != oud: oud = s['m']; log.append((t, 'stil' if s['p'] else 'kort', s['m'])); await foto(s['m'])
            if s['p']: await loop(1500); await g.evaluate("()=>document.getElementById('btnPause').click()"); await loop(200)
        k = int(t / 12) % 6  # rechtuit, links, rechtuit, klimmen, rechts, dalen
        await g.evaluate("k=>{const K=window.__vfr.keys;K.arrowleft=k==1;K.arrowright=k==4;K.arrowup=k==3;K.arrowdown=k==5}", k); await loop(2000); t += 2
        if t % 6 == 0: await foto(s['l'])
        if t == 120: await g.evaluate("()=>document.getElementById('btnMode').click()"); await loop(2500); await foto('kaart'); await g.evaluate("()=>document.getElementById('btnMode').click()"); await loop(1500); await foto('terug in de vlucht')
    await b.close(); w = 300; n = 8; rij = 3
    for d in range(0, len(beelden), n * rij):
        I = [Image.open(q).convert('RGB') for q, _ in beelden[d:d + n * rij]]; I = [i.resize((w, int(i.height * w / i.width))) for i in I]; h = I[0].height; o = Image.new('RGB', ((w + 5) * n, (h + 5) * ((len(I) + n - 1) // n)), 'white')
        for j, i in enumerate(I): o.paste(i, ((j % n) * (w + 5), (j // n) * (h + 5)))
        o.save(os.path.join(map_, f'{naam}-{d // (n * rij) + 1}.jpg'), quality=85)
    print(f'## {naam}: {minuten} min, {len(beelden)} beelden, {len(log)} meldingen, fouten: {fout[:3] or "geen"}'); [print(f'  {t:>4} s {w} · {m}') for t, w, m in log]; sys.stdout.flush()


async def main():
    a = argparse.ArgumentParser(); a.add_argument('map'); a.add_argument('rit', nargs='*'); a.add_argument('--min', type=float, default=5); o = a.parse_args(); os.makedirs(o.map, exist_ok=True)
    url = e2e.serve().split('?')[0]  # één server voor alle ritten; per rit een nieuwe gaf 'Address already in use' bij de tweede (2 jan)
    async with async_playwright() as p:
        for r in o.rit or RITTEN: await rit(p, o.map, r, o.min, url)
if __name__ == '__main__': asyncio.run(main())
