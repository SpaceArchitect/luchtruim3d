#!/usr/bin/env python3
"""Galerij van de hele app: elk scherm op elke vorm, per vorm één blad (docs/UX-TESTEN.md stap 4).

python tools/galerij.py [map] [vorm ...]   bv. python tools/galerij.py /tmp/gal se p7
Draai dit vóór Christian iets ziet, ook na een kleine wijziging, en BEKIJK de bladen. Les 30 dec: het beginscherm
werd lelijk door een wijziging in Vliegen, en een aangetikt gebied had nooit iemand bekeken; hij vond beide in 2 minuten.
"""
import asyncio, os, random, sys
os.environ.setdefault('E2E_PORT', str(random.randint(9000, 29000)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2e
from playwright.async_api import async_playwright

KLIK = "document.querySelector('%s').click()"
VLIEG = "v.setMode('fly','%s')"
STIL = "v.SIM_HOLD=true;v.PAUSED=true;v.GOAL=null;v.MISSION=null;v.TASK='';v.NOTICE='';"
ZET = "{const [x,n]=v.proj(%s,%s);Object.assign(v.PLANE,{x,n,alt:%s,hdg:%s});v.WARNED.clear();v.hudTick()}"
TIK = "v.showInfo([v.LAYERS.find(f=>f.ident==='%s')],[],true)"
# (naam, stappen); elke stap is JavaScript met v = window.__vfr
SCHERMEN = [
    ('begin', []), ('vliegen', ["v.openChooser('mis')"]),
    ('kaart', [KLIK % '#modal [data-ac=map]']),
    ('sonde', ["const [x,n]=v.proj(4.75,52.1);Object.assign(v.PROBE,{x,n,user:true});v.showProbe()"]),
    ('sonde open', ["const m=document.querySelector('#info .more');if(m)m.click()"]),
    ('tijd', ["document.querySelector('#info .close')?.click()", KLIK % '#timeBtn']),
    ('weergave', [KLIK % '#tpX', KLIK % '#btnPanel']),
    ('route', [KLIK % '#btnPanel', "v.RB.alt=1500;v.RB.pts=[[4.776,51.572],[5.36,51.75],[5.9,51.98]].map(q=>v.proj(...q));v.rbShow()"]),
    ('missie', ["v.rbClose()", VLIEG % 'motor']),
    ('CTR vooruit', [STIL + ZET % (5.7, 51.55, 1500, 0)]),
    ('radio', ["const q=document.querySelector('#banner [data-rt^=open]');if(q)q.click()"]),
    ('tik R', [STIL + TIK % 'EHR63']), ('tik CTR', [TIK % 'EHVK']), ('tik TRA', ["v.showInfo([v.LAYERS.find(f=>f.layer==='TRA')],[],true)"]),
    ('paraglider', ["document.querySelector('#info .close').click()", VLIEG % 'para']), ('ulv', [VLIEG % 'ulv']), ('helikopter', [VLIEG % 'heli']),
]

async def vorm(p, naam, url, uit):
    f = e2e.FORMS[naam]; f = dict(p.devices[f]) if isinstance(f, str) else dict(f); f['device_scale_factor'] = 1; f.pop('default_browser_type', None)
    b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    pg = await (await b.new_context(**f)).new_page(); fout = []; pg.on('pageerror', lambda e: fout.append(str(e)))
    await pg.goto(url); await pg.wait_for_function("()=>window.__vfr&&__vfr.LAYERS.length>50&&document.getElementById('loadScr').classList.contains('off')", timeout=90000)
    await pg.evaluate("()=>{const v=__vfr;v.TIMEMODE='custom';v.CUSTOM={dow:3,min:630,hol:false};v.applyTime()}")
    beelden = []
    for nm, stappen in SCHERMEN:
        for s in stappen:
            try: await pg.evaluate("()=>{const v=window.__vfr;" + s + "}")
            except Exception as e: fout.append(f'{nm}: {str(e)[:140]}')
            await pg.wait_for_timeout(120)
        try: await pg.wait_for_function("()=>!(__vfr.GATE&&__vfr.GATE.on)", timeout=30000)
        except Exception: fout.append(f'{nm}: laadscherm blijft staan')
        await pg.evaluate("()=>{if(__vfr.keyCardClose)__vfr.keyCardClose()}")  # sneltoetskaart op de computer: lag over elke foto
        await pg.wait_for_timeout(500); pad = os.path.join(uit, f'{naam}-{len(beelden):02d}.png'); await pg.screenshot(path=pad); beelden.append((nm, pad))
    await b.close(); from PIL import Image, ImageDraw
    ims = [Image.open(q) for _, q in beelden]; w, h = ims[0].size; k = 6 if h > w else 3; per = k * (2 if h > w else 3)
    for d in range(0, len(ims), per):
        deel = ims[d:d + per]; blad = Image.new('RGB', (k * (w + 8), -(-len(deel) // k) * (h + 22)), 'white'); t = ImageDraw.Draw(blad)
        for i, im in enumerate(deel): x, y = i % k * (w + 8), i // k * (h + 22); t.text((x + 4, y + 5), beelden[d + i][0], fill='black'); blad.paste(im, (x, y + 20))
        blad.save(os.path.join(uit, f'blad-{naam}-{d // per + 1}.png'))
    print(naam, len(ims), 'schermen', 'fouten: ' + '; '.join(fout[:6]) if fout else 'zonder fouten')

async def main():
    uit = sys.argv[1] if len(sys.argv) > 1 else '/tmp/galerij'; os.makedirs(uit, exist_ok=True); url = e2e.serve(); V = sys.argv[2:] or list(e2e.FORMS)
    async with async_playwright() as p:
        for i in range(0, len(V), 2): await asyncio.gather(*[vorm(p, x, url, uit) for x in V[i:i + 2]])

if __name__ == '__main__': asyncio.run(main())
