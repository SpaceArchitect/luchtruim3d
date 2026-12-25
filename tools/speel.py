#!/usr/bin/env python3
"""Speelbank: laat een tester (mens of subagent) de app echt bedienen via schermafbeeldingen, tikken en toetsen. Zie docs/UX-TESTEN.md.

  python tools/speel.py start <map> --vorm desk|p7|p7l|se [--url '?v=kaart'] [--poort N] [--tril PX] [--wazig PX] [--nieuws]     start een nieuwe speler (leeg geheugen) op de achtergrond
  python tools/speel.py <map> kijk                          schermafbeelding
  python tools/speel.py <map> tik X Y                       tik of klik
  python tools/speel.py <map> dubbeltik X Y
  python tools/speel.py <map> sleep X1 Y1 X2 Y2 [rechts]    slepen met een vinger of de muis
  python tools/speel.py <map> knijp X Y FACTOR              twee vingers: 2 = uit elkaar, 0.5 = naar elkaar (telefoon)
  python tools/speel.py <map> draai X Y GRADEN              twee vingers om elkaar heen (telefoon)
  python tools/speel.py <map> kantel X Y DY                 twee vingers samen omhoog of omlaag (telefoon)
  python tools/speel.py <map> wiel X Y N                    muiswiel (desktop), + = van je af
  python tools/speel.py <map> toets KEY [SEC]               toets indrukken of vasthouden (desktop), bv. ArrowLeft 2
  python tools/speel.py <map> houd X Y SEC                  knop op het scherm vasthouden
  python tools/speel.py <map> wacht SEC                     de app laten doorlopen
  python tools/speel.py <map> stop

--tril: elke tik wijkt tot PX af en schuift iets (trillende hand). --wazig: onscherpe schermafbeelding (slechtziend). --nieuws: de echte 'Wat is er veranderd?' in plaats van een lege lijst.

De tijd in de app staat stil tussen twee opdrachten: een tester die nadenkt vliegt dan niet door. Elke opdracht levert <map>/NNN.png en één regel in <map>/log.jsonl
(met de toestand van de app; die krijgt de tester niet te zien)."""
import asyncio, json, math, os, random, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KLOK = r"""(()=>{const rr=window.requestAnimationFrame.bind(window),rn=performance.now.bind(performance);let vt=0,vrij=true,last=rn(),id=1,F=new Map(),T=new Map();
performance.now=()=>vt;window.requestAnimationFrame=f=>{F.set(++id,f);return id};window.cancelAnimationFrame=i=>F.delete(i);
const tm=(f,ms,a,iv)=>{T.set(++id,{f,a,t:vt+Math.max(0,+ms||0),iv:iv?Math.max(10,+ms||0):0});return id};
window.setTimeout=(f,ms,...a)=>tm(f,ms,a,false);window.setInterval=(f,ms,...a)=>tm(f,ms,a,true);window.clearTimeout=window.clearInterval=i=>T.delete(i);
const roep=(f,a)=>{try{typeof f==='function'?f(...a):0}catch(e){console.error(e)}};
function beeld(dt){vt+=dt;for(const [i,q] of [...T].sort((a,b)=>a[1].t-b[1].t))if(T.has(i)&&q.t<=vt){if(q.iv)q.t=vt+q.iv;else T.delete(i);roep(q.f,q.a)}const g=[...F.values()];F.clear();for(const f of g)roep(f,[vt])}
(function pomp(){rr(pomp);const n=rn(),d=n-last;last=n;if(vrij)beeld(Math.min(60,d))})();
window.__klok={stil(){vrij=false},async loop(ms){const n=Math.max(2,Math.round(ms/40)),s=()=>window.__vfr&&window.__vfr.scene;for(let i=0;i<n;i++){const S=s();if(S)S.visible=i>=n-2;beeld(40);await new Promise(r=>rr(r))}}}})();"""
STAND = """()=>{const v=window.__vfr,t=q=>{const e=document.querySelector(q);return e?e.textContent.trim().slice(0,220):''};const c=v.camera.position,g=v.controls.target;return {modus:v.MODE,toestel:v.ACTYPE,pauze:v.PAUSED,ev:v.EV?v.EV.i:null,tour:!document.getElementById('tour').classList.contains('hidden'),
 modal:getComputedStyle(document.getElementById('modal')).display!=='none',missie:v.MISSION&&v.MISSION.id,melding:(v.NOTICE||'').replace(/<[^>]+>/g,' ').slice(0,200),taak:(v.TASK||'').replace(/<[^>]+>/g,' ').slice(0,120),overtreding:[...v.FAILS.keys()],
 gehaald:localStorage.getItem('l3d_missies'),sterren:localStorage.getItem('l3d_sterren'),start:localStorage.getItem('l3d_start'),pos:[v.PLANE.x,v.PLANE.n,v.PLANE.alt,v.PLANE.hdg].map(q=>Math.round(q*10)/10),cam:[c.x,c.y,c.z,g.x,g.z].map(q=>Math.round(q*10)/10)}}"""

async def dienst(map_, vorm, url, poort, tril=0, wazig=0, nieuws=False):
    from playwright.async_api import async_playwright
    import e2e
    e2e.PORT = poort + 1000
    basis = e2e.serve().split('?')[0]
    async with async_playwright() as p:
        try: b = await p.chromium.launch(args=e2e.ARGS)
        except Exception: b = await p.chromium.launch(args=e2e.ARGS, executable_path='/opt/pw-browsers/chromium')  # cloud: andere browserversie
        spec = e2e.FORMS[vorm]; kw = dict(p.devices[spec]) if isinstance(spec, str) else dict(spec); kw['device_scale_factor'] = 1
        ctx = await b.new_context(**kw); await ctx.add_init_script(KLOK)
        await ctx.route('**/data/nms/**', lambda r: r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'opgehaald': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'notams': []})))
        if not nieuws: await ctx.route('**/data/wijzigingen.txt', lambda r: r.fulfill(status=200, content_type='text/plain', body='#airac|00-2000|2000-01-01|\n'))
        pg = await ctx.new_page(); touch = vorm != 'desk'; fouten = []
        pg.on('pageerror', lambda e: fouten.append(str(e)[:200]))
        await pg.goto(basis + '?e2e&t=wkday' + url.replace('?', '&'))
        await pg.wait_for_function("()=>window.__vfr&&(!window.__vfr.GATE||(!window.__vfr.GATE.on&&!window.__vfr.GATE.work))", timeout=120000)
        await pg.wait_for_timeout(2500); await pg.evaluate("()=>window.__klok.stil()"); await pg.evaluate("()=>{const r=window.__vfr.renderer;if(r)r.setPixelRatio(1);return window.__klok.loop(80)}")  # testmodus tekent grof; een speler moet het echt kunnen zien
        cdp = await ctx.new_cdp_session(pg); n = 0; klaar = asyncio.Event(); slot = asyncio.Lock()
        loop = lambda ms: pg.evaluate("ms=>window.__klok.loop(ms)", ms)
        async def vingers(paden, stappen=8):  # paden: functie k(0..1) -> [(x,y),…]
            pt = lambda q: [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(paden(q))]
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': pt(0)})
            for k in range(1, stappen + 1):
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': pt(k / stappen)}); await loop(40)
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await loop(900)
        async def doe(c):
            k, a = c[0], c[1:]; f = lambda i, d=None: float(a[i]) if len(a) > i else d
            if k == 'kijk': return
            if k == 'wacht': return await loop(min(60, f(0, 1)) * 1000)
            if k in ('tik', 'dubbeltik'):
                for _ in range(2 if k == 'dubbeltik' else 1):
                    x, y = (f(i) + random.uniform(-tril, tril) for i in (0, 1)); dx, dy = (random.uniform(-tril, tril) / 3 for _ in 'xy')  # de hand schuift ook iets tijdens de tik
                    if not tril: await (pg.touchscreen.tap(x, y) if touch else pg.mouse.click(x, y))
                    elif touch:
                        for t, q in (('touchStart', [{'x': x, 'y': y}]), ('touchMove', [{'x': x + dx, 'y': y + dy}]), ('touchEnd', [])): await cdp.send('Input.dispatchTouchEvent', {'type': t, 'touchPoints': q})
                    else: await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x + dx, y + dy); await pg.mouse.up()
                return await loop(900)
            if k == 'sleep':
                x, y, x2, y2 = (f(i) for i in range(4))
                if touch: return await vingers(lambda q: [(x + (x2 - x) * q, y + (y2 - y) * q)])
                kn = 'right' if 'rechts' in a else 'left'; await pg.mouse.move(x, y); await pg.mouse.down(button=kn)
                for q in range(1, 9): await pg.mouse.move(x + (x2 - x) * q / 8, y + (y2 - y) * q / 8); await loop(40)
                await pg.mouse.up(button=kn); return await loop(900)
            if k == 'houd':
                await pg.mouse.move(f(0), f(1)) if not touch else None
                if touch:
                    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': f(0), 'y': f(1)}]}); await loop(min(30, f(2, 1)) * 1000)
                    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
                else: await pg.mouse.down(); await loop(min(30, f(2, 1)) * 1000); await pg.mouse.up()
                return await loop(800)  # reactietijd: een mens drukt niet binnen 0,1 s na een melding weer op een knop
            if touch and k in ('knijp', 'draai', 'kantel'):
                x, y, w = f(0), f(1), f(2)
                if k == 'knijp': r0, r1 = (45, 45 * w) if w > 1 else (45 / w, 45); r0, r1 = min(r0, 150), min(r1, 150); return await vingers(lambda q: [(x - (r0 + (r1 - r0) * q), y), (x + (r0 + (r1 - r0) * q), y)])
                if k == 'draai': return await vingers(lambda q: [(x + s * 60 * math.cos(math.radians(w * q)), y + s * 60 * math.sin(math.radians(w * q))) for s in (-1, 1)], 12)
                return await vingers(lambda q: [(x - 40, y + w * q), (x + 40, y + w * q)])
            if not touch and k == 'wiel':
                await pg.mouse.move(f(0), f(1))
                for _ in range(max(1, abs(int(f(2, 1))))): await pg.mouse.wheel(0, -120 if f(2, 1) > 0 else 120); await loop(60)
                return await loop(700)
            if not touch and k == 'toets':
                await pg.keyboard.down(a[0]); await loop(max(60, min(30, f(1, 0)) * 1000)); await pg.keyboard.up(a[0]); return await loop(120)
            return f'{k} kan niet op dit apparaat'
        async def aanvraag(rd, wr):
            nonlocal n
            try:
                c = json.loads((await rd.readline()).decode()); fout = None
                async with slot:
                    if c[0] == 'stop': klaar.set(); uit = 'gestopt'
                    else:
                        try: fout = await doe(c)
                        except Exception as e: fout = str(e)[:200]
                        n += 1; png = os.path.join(map_, f'{n:03d}.png'); await pg.screenshot(path=png)
                        if wazig:
                            from PIL import Image, ImageFilter
                            Image.open(png).convert('RGB').filter(ImageFilter.GaussianBlur(wazig)).save(png)
                        s = await pg.evaluate(STAND)
                        with open(os.path.join(map_, 'log.jsonl'), 'a', encoding='utf-8', errors='replace') as h: h.write(json.dumps({'n': n, 'doe': c, 'fout': fout, 'js': fouten[:], **s}, ensure_ascii=False) + '\n')
                        uit = png + (f'  LET OP: {fout}' if fout else '')
            except Exception as e: uit = f'fout: {e}'
            wr.write((uit + '\n').encode()); await wr.drain(); wr.close()
        srv = await asyncio.start_server(aanvraag, '127.0.0.1', poort)
        with open(os.path.join(map_, 'poort'), 'w') as h: h.write(str(poort))
        try: await asyncio.wait_for(klaar.wait(), 5400)
        except asyncio.TimeoutError: pass
        await asyncio.sleep(.3); srv.close(); await b.close()

def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    if a[0] in ('start', '_dienst'):
        o = {'--vorm': 'desk', '--url': '', '--poort': '', '--tril': '0', '--wazig': '0'}
        for i, q in enumerate(a):
            if q in o: o[q] = a[i + 1]
        m = os.path.abspath(a[1]); os.makedirs(m, exist_ok=True); poort = int(o['--poort'] or 9100 + (hash(m) % 400))
        if a[0] == '_dienst': asyncio.run(dienst(m, o['--vorm'], o['--url'], poort, float(o['--tril']), float(o['--wazig']), '--nieuws' in a)); return
        for q in ('poort', 'log.jsonl'):
            if os.path.exists(os.path.join(m, q)): os.remove(os.path.join(m, q))
        P = subprocess.Popen([sys.executable, os.path.abspath(__file__), '_dienst', m, '--vorm', o['--vorm'], '--url', o['--url'], '--poort', str(poort), '--tril', o['--tril'], '--wazig', o['--wazig']] + (['--nieuws'] if '--nieuws' in a else []), stdout=open(os.path.join(m, 'dienst.txt'), 'w'), stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(180):
            time.sleep(.5)
            if P.poll() is not None: sys.exit('start niet: ' + open(os.path.join(m, 'dienst.txt')).read()[-600:])
            if os.path.exists(os.path.join(m, 'poort')): break
        else: sys.exit('start niet: ' + open(os.path.join(m, 'dienst.txt')).read()[-600:])
        a = [a[1], 'kijk']
    m = os.path.abspath(a[0]); poort = int(open(os.path.join(m, 'poort')).read())
    import socket
    with socket.create_connection(('127.0.0.1', poort), 600) as s:
        s.sendall((json.dumps(a[1:]) + '\n').encode()); print(s.makefile().readline().strip())

if __name__ == '__main__': main()
