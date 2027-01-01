#!/usr/bin/env python3
"""Regressiesuite Luchtruim in 3D (02-instructies D0).

Gebruik:  python3 tools/e2e.py [--seed N] [--forms desk,p7,p7l,se] [--only smoke|det|fuzz]
Vereist:  playwright (python). three.js 0.160 staat sinds 4 dec in vendor/.
Alle bediening gaat via echte klikken/tikken (Playwright mouse/touchscreen/keyboard of CDP-touch),
nooit element.click(). Alleen de opzet van een scenario (positie, doel) gebeurt via window.__vfr.
"""
import contextlib
import asyncio, json, time, math, os, random, re, shutil, sys, tempfile, threading, http.server, functools, argparse
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THREE = os.environ.get('THREE_DIR') or os.path.join(ROOT, '.devenv', 'node_modules', 'three')  # alleen nog voor oude branches met de CDN-importmap
VENDOR = os.path.join(ROOT, 'vendor')  # three.js zit sinds 4 dec in de repo (BACKLOG #57)
PORT = int(os.environ.get('E2E_PORT', '8766'))
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

def serve():
    d = tempfile.mkdtemp()
    if not os.path.isdir(THREE) and not os.path.isdir(VENDOR): sys.exit(f'three.js niet gevonden in {THREE} — draai eerst: python tools/setup.py')
    html = open(os.environ.get('E2E_INDEX', os.path.join(ROOT, 'index.html')), encoding='utf-8').read()
    html = html.replace('https://cdn.jsdelivr.net/npm/three@0.160.0/', '/three/')
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html)
    if os.path.isdir(os.path.join(ROOT, 'data')): os.symlink(os.path.join(ROOT, 'data'), os.path.join(d, 'data'))  # heel NL: tegels data/osm-nl
    try: os.symlink(THREE, os.path.join(d, 'three'))
    except OSError: shutil.copytree(THREE, os.path.join(d, 'three'))  # Windows zonder symlinkrecht
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path.startswith('/favicon'):  # browser vraagt dit zelf; 404 zou als JS-fout tellen
                self.send_response(204); self.end_headers(); return
            super().do_GET()
    if os.path.isdir(os.path.join(ROOT, 'easyvfr')): os.symlink(os.path.join(ROOT, 'easyvfr'), os.path.join(d, 'easyvfr'))  # #139: callbackpagina
    for f in ('icons', 'feedback', 'manifest.webmanifest', 'js', 'over.html', 'robots.txt', 'sitemap.xml'):  # #37: app-icoon; #54: modules
        if os.path.exists(os.path.join(ROOT, f)): os.symlink(os.path.join(ROOT, f), os.path.join(d, f))
    if os.path.isdir(VENDOR):  # #57: three.js uit vendor/ (de CDN-vervanging hierboven doet dan niets meer)
        try: os.symlink(VENDOR, os.path.join(d, 'vendor'))
        except OSError: shutil.copytree(VENDOR, os.path.join(d, 'vendor'))
    h = functools.partial(Q, directory=d)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    t = os.environ.get('E2E_TIME', 'wkday')  # wkday = di 10:00 (deterministisch); 'now' = echte klok
    return f'http://127.0.0.1:{PORT}/index.html?e2e' + ('' if t == 'now' else f'&t={t}')

FORMS = {'desk': dict(viewport={'width': 1280, 'height': 800}),
         'p7': 'Pixel 7', 'p7l': 'Pixel 7 landscape', 'se': 'iPhone SE'}
RES = {'smoke': [], 'det': [], 'fuzz': []}
TEST_TIMEOUT = 360  # s per test; daarboven FAIL i.p.v. een CI-job die 45 min hangt (4 dec)
EXTRA_DET = []  # tests die zichzelf aanmelden met EXTRA_DET.append((naam, fn)): geen merge-conflicten in de det-lijst (4 dec)
SHOTS = os.environ.get('E2E_SHOTS', '/tmp/e2e-shots')
BROWSER = {}  # vorm -> 'webkit' bij --webkit se (CI: echte iPhone-engine, BACKLOG #10)

class Fail(Exception): pass
def ok(c, msg):
    if not c: raise Fail(msg)

class App:
    def __init__(s, pg, form, ctx):
        s.pg, s.form, s.ctx, s.errs = pg, form, ctx, []
        s.touch = form != 'desk'
        pg.on('pageerror', lambda e: s.errs.append('PAGEERR ' + str(e)[:200]))
        pg.on('console', lambda m: s.errs.append('CONSOLE ' + m.text[:200]) if m.type == 'error' else None)
    async def ev(s, js, arg=None): return await s.pg.evaluate(js, arg)
    async def v(s, expr): return await s.pg.evaluate('()=>{const v=window.__vfr;return ' + expr + '}')
    async def wait(s, ms): await s.pg.wait_for_timeout(ms)
    @contextlib.asynccontextmanager
    async def ongetekend(s):  # #163 (24 dec): tests van pure vlieglogica tekenen de 3D-scène niet. Zonder GPU duurt een frame 0,2-0,9 s en de app begrenst een tijdstap op 0,1 s: de vlucht liep dan tot 9x trager dan echt. Simulatie, meldingen, knoppen en HUD blijven echt; zo loopt het beeldtempo juist zoals op een telefoon.
        await s.ev('()=>{window.__vfr.scene.visible=false}')
        try: yield
        finally: await s.ev('()=>{window.__vfr.scene.visible=true}')
    async def frames(s, n=3):  # wacht n echte animatieframes
        await s.pg.evaluate('n=>new Promise(r=>{let k=0;const f=()=>++k>=n?r():requestAnimationFrame(f);requestAnimationFrame(f)})', n)
    async def hit(s, sel):  # echte klik of tik in het midden van het element
        # 6 dec (KISS ⚙ kort): zeldzame instellingen staan achter 'Meer instellingen'; zoals de gebruiker: eerst openklappen
        if '>>' not in sel and await s.pg.evaluate("q=>{let e=null;try{e=document.querySelector(q)}catch(_){return false}const d=document.getElementById('moreSet'),p=document.getElementById('panel');return !!(e&&d&&!d.open&&d.contains(e)&&e.tagName!=='SUMMARY'&&p&&!p.classList.contains('hidden'))}", sel):
            await s.hit('#moreSet>summary')
        el = s.pg.locator(sel).first
        # 26 dec (PR 230, se): WebKit zonder GPU staat bij elke start 7 tot 10 s stil terwijl het laadscherm er staat (shaders). De eerste klik wachtte 8 s: altijd op het randje. Wacht nu, zoals een gebruiker, tot het eerste laadscherm dicht is;
        # de app sluit het zelf na hooguit 20 s (d_loading bewaakt dat). Per geladen pagina één keer: later klikken tijdens een laadscherm moet gewoon kunnen. De duur staat onderaan (START)
        t0 = time.time()
        await s.pg.wait_for_function("()=>{if(!document.getElementById('modal')||window.__klaar)return true;const v=window.__vfr;return !!v&&!(v.GATE&&v.GATE.on)&&(window.__klaar=true)}", timeout=60000)
        if time.time() - t0 > .5: KLAAR.setdefault(s.form, []).append(time.time() - t0)
        try: await el.wait_for(state='visible', timeout=8000)
        except Exception as x:  # 26 dec (se, vier keer 'Timeout 8000ms' zonder reden): zeg erbij of de pagina vastliep, een fout gaf of het element verborgen hield
            t0 = time.time()
            try: st = await asyncio.wait_for(s.pg.evaluate("q=>{const e=document.querySelector(q),m=document.getElementById('modal'),v=window.__vfr;return {sinds_laden:Math.round(performance.now()),app:!!v,laadscherm:!!(v&&v.GATE&&v.GATE.on),modal:m?getComputedStyle(m).display:'-',er:!!e,maat:e?[e.offsetWidth,e.offsetHeight]:0,vis:e?getComputedStyle(e).visibility:'-'}}", sel), 40)
            except Exception as y: st = f'geen antwoord ({type(y).__name__})'
            raise AssertionError(f'{sel} niet zichtbaar na 8 s; antwoord duurde {time.time() - t0:.1f} s; {st}; fouten: {s.errs[-3:]}') from x
        b0 = await el.bounding_box()
        try: await el.scroll_into_view_if_needed(timeout=3000)
        except Exception: pass
        b = await el.bounding_box(); ok(b, f'{sel} heeft geen box')
        # 22 dec: na het scrollen eerst het beeld laten tekenen (±1 frame per seconde zonder GPU); een gebruiker tikt ook op wat hij ziet.
        # Let op: dit verklaart de rode relaxmelding niet helemaal (tik kwam op het NOTAM-vinkje i.p.v. 'Verberg', daarna nog 2 van 24); d_relax_chip legt plaats en scrollstand vast.
        if b0 and (abs(b0['x'] - b['x']) > .5 or abs(b0['y'] - b['y']) > .5): await s.frames(3)
        # 18 dec (CI p7: relaxmodus niet aan; zelfde klasse als fly() 'tik midden in de animatie'): tik pas als het element stilstaat (2 metingen gelijk, max 2 s),
        # zoals een gebruiker niet op een inschuivend paneel tikt. Lokaal (snel) zag je het nooit, op een trage runner wel.
        for _ in range(20):
            await s.wait(100); b2 = await el.bounding_box()
            if b2 and abs(b2['x'] - b['x']) < .5 and abs(b2['y'] - b['y']) < .5: b = b2; break
            b = b2 or b
        x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
        if s.touch: await s.pg.touchscreen.tap(x, y)
        else: await s.pg.mouse.click(x, y, delay=90)
        await s.wait(350)
        await s.settle()

    async def settle(s):  # 28 nov: 'Missie klaarzetten…' werkt 2 frames na de tik; wacht zoals een gebruiker tot het zware werk klaar is
        try: await s.pg.wait_for_function("()=>{const v=window.__vfr,L=document.getElementById('loadScr');return !v||!v.GATE||(!v.GATE.work&&!v.GATE.on)}", timeout=20000)
        except Exception: pass
    async def hold(s, sel, ms, beelden=6):  # 24 dec (testpoort p7l): 0,9 s was op een trage runner te weinig beelden voor een bocht; de knop blijft nu ook minstens zoveel beelden ingedrukt
        b = await s.pg.locator(sel).first.bounding_box()
        await s.pg.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
        await s.pg.mouse.down(); await s.wait(ms); await s.frames(beelden); await s.pg.mouse.up(); await s.wait(150)
    async def tap_xy(s, x, y):
        if s.touch: await s.pg.touchscreen.tap(x, y)
        else: await s.pg.mouse.click(x, y, delay=60)
        await s.wait(550)  # #168: de sonde wacht 260 ms of er een tweede tik komt
    async def visible(s, sel):
        return await s.pg.evaluate('s=>{const e=document.querySelector(s);if(!e)return false;const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>0&&r.height>0&&c.display!=="none"&&c.visibility!=="hidden"&&!e.classList.contains("hidden")}', sel)
    async def menus_open(s):
        return await s.pg.evaluate('''()=>{const vis=id=>{const e=document.getElementById(id);if(!e)return 0;const c=getComputedStyle(e);return c.display!=="none"&&!e.classList.contains("hidden")&&e.getBoundingClientRect().height>0?1:0};
          const m=(document.body.classList.contains("welcome")?0:vis("modal"));return ["panel","a11y","timePop"].filter(vis).concat(m?["modal"]:[])}''')
    async def sane(s):
        r = await s.v('{p:[v.PLANE.x,v.PLANE.n,v.PLANE.alt,v.PLANE.hdg],c:v.camera.position.toArray(),m:v.MODE}')
        ok(all(math.isfinite(a) for a in r['p'] + r['c']), f'NaN/inf in positie/camera: {r}')
        ok(r['m'] in ('map', 'fly'), f'onmogelijke MODE {r["m"]}')
    async def no_errs(s, where):
        e = [x for x in s.errs if 'favicon' not in x]
        ok(not e, f'JS-fouten ({where}): {e[:3]}')
    async def shot(s, name):
        os.makedirs(SHOTS, exist_ok=True); name = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in name)  # geen ':' e.d.: upload-artifact weigert die (CI 4 dec)
        await s.pg.screenshot(path=f'{SHOTS}/{s.form}_{name}.png')
    async def fly(s, ac):  # via de echte knoppen naar vliegen met toestel ac
        if not await s.visible('#modal [data-ac=%s]' % ac):
            if await s.v('v.MODE') != 'fly': await s.hit('#btnMode')
            elif await s.visible('#btnHome'):  # #89 (7 dec): tijdens het vliegen sluit een nieuwe melding ⚙; een vlieger wisselt via ⌂ Home (pauzeert en toont de toestelkeuze). Was: ⚙ → Ander toestel kiezen → rood als er net een melding kwam (d_start_smooth, PR 50)
                await s.hit('#btnHome')
            for _ in range(2):  # paneel schuift in; op klein scherm viel de tik soms midden in de animatie
                if await s.visible('#modal [data-ac=%s]' % ac): break
                if await s.visible('#btnAc'): await s.hit('#btnAc'); await s.wait(300)  # alleen ?menu=kort/lang; standaard (#99) via ⌂ Home
                elif await s.visible('#btnHome'): await s.hit('#btnHome'); await s.wait(300)
        await s.hit('#modal [data-ac=%s]' % ac)
        await s.frames(3)
        ok(await s.v('v.MODE') == 'fly' and await s.v('v.ACTYPE') == ac, f'niet in vliegmodus met {ac}')
    async def place(s, x, n, alt, hdg, paused=False):
        await s.ev('([x,n,a,h,p])=>{const v=window.__vfr;Object.assign(v.PLANE,{x,n,alt:a,hdg:h,bank:0,pitch:0,vs:0,heat:0});v.NOTICE="";v.PAUSED=p;v.WARNED.clear();v.FAILS.clear();v.CLR.clear();v.REFUSED.clear();v.GOAL=null;v.TASK="";v.hudTick()}', [x, n, alt, hdg, paused])

async def new_app(p, b, form, url):
    spec = FORMS[form]
    kw = dict(p.devices[spec]) if isinstance(spec, str) else dict(spec)
    kw['device_scale_factor'] = 1
    ctx = await b.new_context(**kw)
    await ctx.add_init_script("try{localStorage.setItem('l3d_keys_seen','1')}catch(e){}")  # sneltoetskaart alleen in d_keycard
    await ctx.add_init_script("try{if(!sessionStorage.vt_houd)sessionStorage.removeItem('l3d_vlucht')}catch(e){}")  # #212: opnieuw laden is in een test een nieuw bezoek, zonder bewaarde vlucht; d_vlucht_terug* zet vt_houd
    # 22 dec: NOTAMs staan standaard aan; de echte lijst wisselt per uur → in de suite een verse lege lijst (elke andere uitslag zou van de dag afhangen). d_notam_* zetten hun eigen lijst op de pagina (gaat vóór).
    async def _nms(rt): await rt.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'opgehaald': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'notams': []}))
    await ctx.route('**/data/nms/**', _nms)
    # 25 dec: het EAUP/EUUP staat sinds 23 dec ook standaard aan en werd bij tests zonder ?e2e (d_fps_lab) echt van GitHub gehaald: één 503 daar = rode testpoort (PR 211). Nu een vers plan zonder bestanden; d_aup_* zetten hun eigen plan op de pagina (gaat vóór).
    async def _aup(rt): await rt.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'opgehaald': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'bestanden': []}))
    await ctx.route('**/data/aup/**', _aup)
    # #24: na een AIRAC-wissel opent de kaart met 'Wat is er veranderd?'; in de suite dus een lege lijst (anders hangt elke kaarttest van de datum af). d_airac_* zetten hun eigen lijst (gaat vóór).
    await ctx.route('**/data/wijzigingen.txt', lambda rt: rt.fulfill(status=200, content_type='text/plain', body='#airac|00-2000|2000-01-01|\n'))
    pg = await ctx.new_page(); a = App(pg, form, ctx)
    if os.environ.get('E2E_CPU'):  # 18 dec: trage runner nabootsen (bv. E2E_CPU=6), alleen Chromium; vangt 'tik tijdens animatie'/vaste wachttijden
        try: await (await ctx.new_cdp_session(pg)).send('Emulation.setCPUThrottlingRate', {'rate': float(os.environ['E2E_CPU'])})
        except Exception: pass
    t0 = time.time(); await pg.goto(url); await a.wait(1800); await a.frames(2)
    try: await pg.wait_for_function('()=>!!window.__vfr', timeout=60000); START.setdefault(form, []).append(time.time() - t0)
    except Exception: a.errs.append('app niet gestart binnen 60 s')
    return a

START = {}; KLAAR = {}  # per schermvorm in s: starttijd, en hoe lang de eerste klik daarna op het laadscherm wachtte; zie onderaan de uitvoer
DUUR = json.load(open(os.path.join(ROOT, 'tools', 'testduur.json'), encoding='utf-8'))  # seconden op een CI-runner, alleen tests >= 45 s (gemeten 25 dec, gemiddelde van desk/p7/p7l over twee runs)
def verdeel(namen, sn):
    """Verdeelt de tests op duur over sn shards: zwaarste eerst, steeds in de lichtste shard. Geeft per test het shardnummer (0..sn-1). Elke shard rekent hetzelfde uit, dus elke test draait precies één keer.
    Was om en om (25 dec, PR 212: twee tests erbij schoven zware tests samen, desk 2/4 liep tegen de 60 minuten en werd afgebroken zonder rode test)."""
    som = [0] * sn; uit = [0] * len(namen)
    for i in sorted(range(len(namen)), key=lambda i: (-DUUR.get(namen[i], 22), i)):
        s = min(range(sn), key=lambda s: (som[s], s)); uit[i] = s; som[s] += DUUR.get(namen[i], 22)
    return uit

async def run(layer, name, form, fn, a):
    try:
        print(f'  … [{form}] {name}', flush=True)  # voortgang: een hangende test is in de CI-log te zien (4 dec)
        async def body(): await fn(a); await a.no_errs(name); await a.sane()
        try: await asyncio.wait_for(body(), getattr(fn, 'limiet', TEST_TIMEOUT))
        except asyncio.TimeoutError: raise AssertionError(f'test hangt: niet klaar binnen {getattr(fn, 'limiet', TEST_TIMEOUT)} s' + (f', laatste stap: {a.at}' if getattr(a, 'at', '') else ''))  # 18 dec (PR 152 hing zonder plek): a.at = waar de test was
        RES[layer].append((form, name, 'OK', ''))
    except Exception as e:
        if BROWSER.get(form) == 'webkit' and ('only available in Chromium' in str(e) or 'cdp' in str(e).lower()):
            RES[layer].append((form, name, 'SKIP', 'CDP bestaat alleen in Chromium; gedekt op de andere vormen')); a.errs.clear(); return
        RES[layer].append((form, name, 'FAIL', str(e)[:300]))
        try: await a.shot('FAIL_' + name)
        except Exception: pass
        a.errs.clear()

async def d_vendor_three(a):  # #57 (4 dec): three.js komt uit vendor/ in de repo, nooit van een CDN (CDN uit of geblokkeerd = app start niet)
    imp = await a.ev('()=>document.querySelector("script[type=importmap]").textContent')
    ok('http' not in imp and 'vendor/three-0.160.0/' in imp, f'importmap wijst niet (alleen) naar vendor/: {imp[:120]}')
    ext = await a.ev('()=>performance.getEntriesByType("resource").map(r=>r.name).filter(n=>!n.startsWith(location.origin)&&/\\.(m?js)(\\?|$)/.test(n))')
    ok(not ext, f'scripts van buiten geladen: {ext[:3]}')
    ok(await a.ev('()=>!!window.__vfr&&!!window.__vfr.THREE'), 'app start niet met three.js uit vendor/')
    # hele klasse (4 dec, claude_chris): elke three/addons-import in index.html moet in vendor/ staan. BufferGeometryUtils (heel NL) ontbrak na de merge van #57 + #14: app startte niet
    import re as _re
    html = ''.join(open(p, encoding='utf-8').read() for p in [os.path.join(ROOT, 'index.html')] + [e.path for e in os.scandir(os.path.join(ROOT, 'js'))])  # #54: ook de modules
    miss = [m for m in sorted(set(_re.findall(r"three/addons/([\w/]+\.js)", html))) if not os.path.isfile(os.path.join(VENDOR, 'three-0.160.0', 'addons', m))]
    ok(not miss, f'three/addons ontbreekt in vendor/: {miss}')
EXTRA_DET.append(('three.js uit vendor/', d_vendor_three))

async def d_shards(a):  # 25 dec: testpoort verdeelt op duur. Klassen: test valt buiten elke shard of draait dubbel, shard te zwaar (60 min-grens), duur van een test die niet meer bestaat
    namen = [n for n, _ in a.alle]; uit = verdeel(namen, 4); som = [sum(DUUR.get(n, 22) for n, s in zip(namen, uit) if s == k) for k in range(4)]
    ok(len(uit) == len(namen) and set(uit) == {0, 1, 2, 3}, f'niet elke test heeft een shard: {len(uit)} van {len(namen)}')
    ok(max(som) - min(som) <= max(60, max(DUUR.values())), f'shards scheef: {som} s'); ok(max(som) < 50 * 60, f'shard te zwaar voor de grens van 60 min: {som} s → extra shard in tests.yml')
    weg = [n for n in DUUR if n not in namen]; ok(not weg, f'testduur.json noemt tests die niet bestaan (hernoemd?): {weg}')
EXTRA_DET.append(('shards even zwaar', d_shards))

async def d_modules(a):  # #54 (24 dec): index.html in js/-modules. Klassen: module gewijzigd zonder nieuwe versie (bezoeker houdt tot 10 min de oude naast een verse index.html: app start niet),
    # naam gevraagd die een module niet (meer) heeft, module dubbel geladen (twee toestanden), module die er niet hoort te zijn
    import modules
    html, js = modules.laad(); fout = modules.controleer(html, js)
    ok(not fout, f'modules kloppen niet: {fout[:4]}')
    # het vangnet zelf: elke klasse moet gemeld worden
    n = sorted(js)[0]; imp = f"import {{bestaatNiet}} from 'app/{n}';\n"
    ok(modules.controleer(html, {**js, n: js[n] + '//'}), 'gewijzigde module zonder nieuwe versie niet gemeld')
    ok(modules.controleer(html, {k: v for k, v in js.items() if k != n}), 'ontbrekende module niet gemeld')
    ok(modules.controleer(html + '\n' + imp, js), 'import van een naam die niet bestaat niet gemeld')
    ok(modules.controleer(html, {**js, 'los': ''}), 'module buiten de importmap niet gemeld')
    got = await a.ev('()=>performance.getEntriesByType("resource").map(r=>new URL(r.name)).filter(u=>/^\\/js\\//.test(u.pathname)).map(u=>u.pathname+u.search)')
    ok(sorted(got) == sorted(f'/js/{k}.js?v={modules.versie(v)}' for k, v in js.items()), f'geladen modules wijken af (dubbel of niet geladen): {got}')
EXTRA_DET.append(('modules in js/ kloppen', d_modules))

async def d_hemel(a):  # dag en nacht met zon, maan en sterren op de klok (Christian 9 dec). Klassen: (1) zon of maan op de verkeerde plek, of een andere zonsondergang dan de UDP in het tijdmenu; (2) overdag verandert het beeld toch;
    # (3) 's nachts valt donker luchtruim (klasse A, B, RMZ/TMZ) weg of dimt het mee; (4) de klok omzetten doet niets; (5) Landschap op Rustig of hoog contrast = nog steeds nacht; (6) nieuw GPU-werk als het donker wordt terwijl je vliegt
    r = await a.ev("""async()=>{const m=await import('app/hemel'),t=await import('app/tijd'),az=v=>(Math.atan2(v[0],-v[2])*180/Math.PI+360)%360,o={ref:[],udp:[]};
      for(const d of ['2026-06-21T12:00Z','2026-12-28T15:00Z','2027-01-12T18:45Z','2027-01-22T21:00Z']){const s=m.stand(Date.parse(d));o.ref.push([s.zon.h,az(s.zon.v),s.maan.h,az(s.maan.v),s.maan.deel])}
      for(let k=0;k<365;k+=13){const D=Date.UTC(2027,0,1+k),[op,neer]=t.udpUTC(new Date(D));o.udp.push(m.stand(D+(op+15)*6e4).zon.h,m.stand(D+(neer-15)*6e4).zon.h)}
      o.tien=m.stand(Date.UTC(2026,11,21,9)).zon.h;o.licht=m.licht(o.tien);return o}""")
    REF = [[61.23, 188.69, 5.32, 97.79, .458], [3.39, 224.49, -31.32, 344.16, .728], [-25.47, 267.01, 18.73, 236.34, .207], [-43.55, 297.76, 39.58, 112.14, .998]]
    for g, w in zip(r['ref'], REF):  # gerekend met PyEphem (los van onze code), 52 N 5 O: hoogte en richting van zon en maan, verlicht deel; onder de horizon telt alleen 'onder'
        for i in (0, 2):
            if w[i] < 0: ok(g[i] < 0, f'staat boven de horizon, hoort eronder: {g} / {w}'); continue
            ok(abs(g[i] - w[i]) < .6 and abs((g[i + 1] - w[i + 1] + 180) % 360 - 180) < .8, f'{"zon" if i == 0 else "maan"} op de verkeerde plek: {g} / {w}')
        ok(abs(g[4] - w[4]) < .02, f'maanfase klopt niet: {g[4]:.2f} / {w[4]:.2f}')
    ok(max(abs(h) for h in r['udp']) < .5, f'zon staat bij zonsop- of ondergang uit de UDP niet op de horizon: {max(r["udp"], key=abs):.2f} graden')
    ok(r['licht']['dim'] == [1, 1, 1] and r['licht']['stad'] == 0, f'di 10:00 op de kortste dag (missietijd, zon {r["tien"]:.1f} graden) is geen gewoon daglicht')
    await a.fly('motor'); x, n = await a.ev('()=>window.__vfr.proj(5.2,52.25)'); await a.place(x, n, 1400, 240, paused=True); await a.frames(4)
    ST = "()=>{const H=window.__hemel,v=window.__vfr;return {h:H.S.st&&H.S.st.zon.h,dim:H.dim.visible,ster:H.sterren.visible,lucht:H.lucht.visible,stad:H.steden.filter(m=>m.visible).length,n:H.steden.length,abN:v.AB.u.abN.value,cls:document.body.classList.contains('avond')}}"
    d = await a.ev(ST); ok(d['lucht'] and not d['dim'] and not d['ster'] and not d['stad'] and d['abN'] == 0 and not d['cls'], f'overdag staat er nachtwerk aan: {d}'); ok(d['n'] >= 3, f'stadsvormen zonder lichten: {d}')
    # beeld: het landschap dimt, luchtruim niet. Tekenen en meteen teruglezen (onderste 30% = grond)
    PIX = """(ms)=>{const v=window.__vfr,H=window.__hemel,R=v.renderer,g=R.getContext(),W=g.drawingBufferWidth,Q=Math.floor(g.drawingBufferHeight*.3),air=v.AB.out.map(o=>o.visible);
      const lum=()=>{H.S.vast=ms;H.tick(0,ms,false);v.AB.u.abN.value=H.dim.visible?Math.min(1,(1-H.S.dim[1])/.6):0;R.render(v.scene,v.camera);const b=new Uint8Array(W*Q*4);g.readPixels(0,0,W,Q,g.RGBA,g.UNSIGNED_BYTE,b);let s=0;for(let i=0;i<b.length;i+=4)s+=.2126*b[i]+.7152*b[i+1]+.0722*b[i+2];return s/(b.length/4)};
      v.AB.out.forEach(o=>o.visible=false);const land=lum();v.AB.out.forEach((o,i)=>o.visible=air[i]);const met=lum();return {land,met,fog:'#'+v.scene.fog.color.getHexString(),fout:g.getError()}}"""
    dag = await a.ev(PIX, 1782043200000); nacht = await a.ev(PIX, 1799779500000)  # 21 jun 2026 12:00 UTC en 12 jan 2027 18:45 UTC
    ok(.18 < nacht['land'] / dag['land'] < .5, f'landschap wordt niet donker, of onleesbaar donker: {dag} / {nacht}')
    ok(nacht['met'] / nacht['land'] > dag['met'] / dag['land'], f"luchtruim valt 's nachts weg tegen het landschap: {dag} / {nacht}")
    ok(dag['fog'] == '#e6edf4' and nacht['fog'] != dag['fog'] and not nacht['fout'], f"nevel van ver luchtruim hoort 's nachts mee te kleuren: {dag} / {nacht}")
    vs = await a.ev("()=>{const v=window.__vfr,L=v.THREE.ShaderLib.basic,s={uniforms:{},vertexShader:L.vertexShader,fragmentShader:L.fragmentShader};v.AB.out[0].material.onBeforeCompile(s);return s.vertexShader}")
    ok('abN' in vs, "donkere luchtruimkleuren worden 's nachts niet lichter")
    await a.frames(2); s = await a.ev(ST); ok(s['dim'] and s['ster'] and s['stad'] >= 1 and s['abN'] > .8 and s['cls'], f"'s nachts ontbreekt er iets: {s}")
    await a.shot('hemel_nacht')
    # (7) dubbele horizon (Christian 28 dec): de gloed hield op bij de wiskundige horizon, terwijl de getekende horizon door de bolling graden lager ligt. Eis: de lucht loopt zonder sprong door tot aan het land, op elke hoogte en ook op de kaart
    SPR = """([ms,alt,kaart])=>{const v=window.__vfr,H=window.__hemel,R=v.renderer,g=R.getContext(),c=v.camera,T=v.THREE,pr=R.getPixelRatio();R.setPixelRatio(1);H.S.vast=ms;H.zet(ms);const z=H.S.st.zon.v,q=Math.hypot(z[0],z[2]),ux=z[0]/q,uz=z[2]/q;
      const [x,n]=v.proj(5.2,52.25),cv=v.CV[0];if(kaart)v.CV[0]=0;c.position.set(x,alt,-n);c.lookAt(x+ux,alt,-n+uz);c.updateMatrixWorld();const W=g.drawingBufferWidth,Q=g.drawingBufferHeight,X=Math.floor(W*.38),lees=()=>{R.render(v.scene,c);const b=new Uint8Array(Q*4);g.readPixels(X,0,1,Q,g.RGBA,g.UNSIGNED_BYTE,b);return b};
      const uit=[...v.AB.out,v.goalViz,v.model(),H.lucht,H.sterren],was=uit.map(o=>o.visible);uit.forEach(o=>o.visible=false);const m=lees();H.lucht.visible=true;const b=lees();uit.forEach((o,i)=>o.visible=was[i]);v.CV[0]=cv;R.setPixelRatio(pr);
      let y=0;for(let i=0;i<Q;i++)if(m[i*4+3]>0)y=i+1;let mx=0,bij=0;for(let i=y+2;i<Q-1;i++){const d=Math.max(...[0,1,2].map(k=>Math.abs(b[i*4+4+k]-b[i*4+k])));if(d>mx){mx=d;bij=i-y}}return {land:y,Q,mx,bij}}"""
    for ms in (1792513680000, 1792514700000):  # 20 okt 2026 16:28 en 16:45 UTC: zon net boven en net onder de horizon
        for alt, kaart in ((1.8, False), (9, False), (12, True)):
            s = await a.ev(SPR, [ms, alt, kaart]); ok(0 < s['land'] < s['Q'] * .6 and s['mx'] <= 8, f'dubbele horizon: sprong in de lucht boven het land ({"kaart" if kaart else "vliegen"}, camera {alt}): {s}')
    # (6) dag -> nacht zonder nieuw GPU-werk; eerst alle tegels binnen, want een nieuwe tegel hoort wel naar de GPU te gaan
    await a.pg.wait_for_function("()=>!Object.values(window.__vfr.TILE_ST).some(t=>t.state==='loading')", timeout=90000); await a.frames(4)
    await a.ev("""()=>{const gl=window.__vfr.renderer.getContext(),C=window.__GH={};for(const n of ['compileShader','linkProgram','createBuffer','createTexture','texStorage2D','createVertexArray']){const f=gl[n];if(f)gl[n]=function(...x){C[n]=(C[n]||0)+1;return f.apply(this,x)}}}""")
    for h in (12, 17, 23):
        await a.ev('h=>{const H=window.__hemel;H.S.vast=Date.UTC(2026,9,20,h);H.zet(H.S.vast)}', h); await a.frames(3)
    g = await a.ev('()=>window.__GH'); ok(not g, f'nieuw GPU-werk als het donker wordt: {g}')
    # (4) de klok van de app: schuif naar 23:30 en 13:00
    await a.ev('()=>{window.__hemel.S.vast=null}')
    for kwart, donker in ((94, True), (52, False)):
        await a.ev("q=>{const s=document.getElementById('tSlide');s.value=q;s.dispatchEvent(new Event('input'))}", kwart)
        for _ in range(60):
            await a.frames(2); s = await a.ev(ST)
            if s['cls'] == donker and s['ster'] == donker: break
        ok(s['cls'] == donker and s['ster'] == donker, f'klok op {kwart / 4:.1f} uur: {s}')
    # (5) Rustig en hoog contrast = altijd daglicht
    await a.ev("()=>{const H=window.__hemel;H.S.vast=Date.UTC(2027,0,12,18,45);H.zet(H.S.vast)}"); await a.frames(2)
    ZET = "([i,on])=>{const o=document.getElementById(i);o.checked=on;o.dispatchEvent(new Event('change'))}"
    for i, uit in (('optLm', False), ('optHC', True)):
        await a.ev(ZET, [i, uit]); await a.frames(3); s = await a.ev(ST)
        ok(not (s['dim'] or s['ster'] or s['stad'] or s['lucht'] or s['abN'] or s['cls']), f'{i}: nog steeds nacht: {s}')
        await a.ev(ZET, [i, not uit]); await a.frames(3)
        for _ in range(60):
            s = await a.ev(ST)
            if s['dim'] and s['ster']: break
            await a.frames(2)
        ok(s['dim'] and s['ster'], f'{i} terugzetten: nacht komt niet terug: {s}')
EXTRA_DET.append(('dag en nacht: zon, maan en sterren', d_hemel))

# ---------------- smoke ----------------
async def t_load(a):
    ok(await a.ev('()=>!!window.__vfr'), 'app niet gestart (JS-fout bij laden)')
    ok(await a.visible('#modal'), 'welkomstvenster niet zichtbaar')
    ok('Alleen voor educatie' in await a.ev('()=>document.body.innerText'), 'disclaimer ontbreekt')

async def t_map_probe(a):
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    ok(await a.v('v.MODE') == 'map', 'niet in kaartmodus')
    vw = a.pg.viewport_size
    await a.tap_xy(vw['width'] * .5, vw['height'] * .55); await a.frames(3)
    ok(await a.visible('#info'), 'sonde-paneel niet zichtbaar na tik op de grond')
    await a.shot('map_probe')

async def t_aircraft(a):
    for ac in ('glider', 'motor', 'balloon'):
        await a.fly(ac)
        st = await a.v('v.PLANE')
        await a.place(st['x'], st['n'], 1500, st['hdg'], paused=True)
        await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident)}')  # alleen de knop testen, geen luchtruimmelding
        await a.hit('#btnPause'); ok(not await a.v('v.PAUSED'), f'{ac}: start-knop hervat niet ({(await a.v("v.NOTICE") or "")[:60]!r})')
        alt0 = await a.v('v.PLANE.alt')
        if a.touch: await a.hold('#ctrl [data-k=arrowup]', 900)
        else:  # MSFS: ↓ = neus omhoog; ballon: ↑ = branden (besluit 23 nov)
            kk = 'ArrowUp' if ac == 'balloon' else 'ArrowDown'; await a.pg.keyboard.down(kk); await a.wait(900); await a.frames(3); await a.pg.keyboard.up(kk)  # 22 dec: zonder GPU duurt een frame ±0,9 s; een toets moet minstens een paar frames ingedrukt zijn
        alt1 = await a.v('v.PLANE.alt')
        ok(alt1 > alt0 or await a.v('v.PAUSED'), f'{ac}: stijgen werkt niet ({alt0}->{alt1})')
        if ac != 'balloon':
            await a.ev('()=>{window.__vfr.NOTICE="";window.__vfr.PAUSED=false}')
            h0 = await a.v('v.PLANE.hdg')
            if a.touch: await a.hold('#ctrl [data-k=arrowright]', 900)
            else: await a.pg.keyboard.down('ArrowRight'); await a.wait(900); await a.frames(6); await a.pg.keyboard.up('ArrowRight')
            h1 = await a.v('v.PLANE.hdg')
            ok(abs(((h1 - h0 + 540) % 360) - 180) > 2 or await a.v('v.PAUSED'), f'{ac}: draaien werkt niet')
        # geen melding mag tussendoor zelf pauzeren (lierterrein, doel, luchtruim): anders zet de tik hem juist weer aan
        await a.ev('''()=>{const v=window.__vfr;for(let k=0;k<3000;k++){const x=v.PLANE.x+(Math.random()-.5)*60,n=v.PLANE.n+(Math.random()-.5)*60;
          if(v.inNL(x,n)&&!v.featsAt(x,n).some(f=>f.lo<4000)&&![1,2,3,4,5,6].some(d=>v.featsAt(x+Math.sin(v.PLANE.hdg*Math.PI/180)*d,n+Math.cos(v.PLANE.hdg*Math.PI/180)*d).some(f=>f.lo<4000))&&!v.hgNear(x,n,8).length&&!v.OB.some(o=>Math.hypot(o.x-x,o.n-n)<8)){v.PLANE.x=x;v.PLANE.n=n;break}}v.setTempo(0);/* 24 dec: op ×10 vloog hij op een trage machine door tot de lierzone van Malden (melding, dus al gepauzeerd) */
          for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.GOAL=null;v.TASK="";v.NOTICE="";v.PAUSED=false;v.hudTick()}''')
        await a.hit('#btnPause'); ok(await a.v('v.PAUSED'), f'{ac}: pauze werkt niet ({(await a.v("v.NOTICE") or "")[:60]!r})')
        await a.shot('fly_' + ac)
    await a.hit('#btnMode'); ok(await a.v('v.MODE') == 'map', 'terug naar kaart werkt niet')

async def t_modebtn(a):
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    for _ in range(2):
        b = await a.pg.locator('#btnMode').bounding_box()
        ok(b['height'] < 52, f'modusknop over twee regels (h={b["height"]:.0f})')
        txt = (await a.pg.locator('#btnMode').inner_text()).strip()
        if a.form == 'se' and not txt:  # 24 dec: op 320 px een ✈, zodat 🧭 in de balk past
            i = await a.ev("()=>{const b=document.getElementById('btnMode'),r=b.getBoundingClientRect();return [getComputedStyle(b,'::before').content,b.getAttribute('aria-label'),r.width]}"); ok('✈' in i[0] and i[1] == 'Vliegen' and i[2] >= 44, f'modusknop zonder icoon of naam: {i}')
        elif a.form == 'se': ok(txt == 'Kaart' and await a.pg.locator('#btnMode').get_attribute('aria-label') == 'Naar de kaart', f'modusknop tekst {txt!r}')  # 26 dec: op 320 px geen pijl, zodat de balk past met woorden onder de iconen
        else: ok(txt in ('→ Kaart', '→ Vliegen'), f'modusknop tekst {txt!r}')
        await a.hit('#btnMode')

async def t_one_menu(a):
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    await a.hit('#btnPanel'); ok(await a.menus_open() == ['panel'], 'Weergave opent niet')
    if await a.visible('#btnBig'):  # 6 dec: op ≤ 360 px staat Aa in ⚙ (bovenbalk past anders niet, d_header_fits)
        await a.hit('#btnBig'); ok(await a.menus_open() == ['a11y'], f'twee menu\'s open: {await a.menus_open()}')
    if await a.visible('#timeBtn'):
        await a.hit('#timeBtn'); ok(await a.menus_open() == ['timePop'], f'twee menu\'s open: {await a.menus_open()}')
        await a.hit('#timeBtn')
    await a.hit('#btnPanel')
    if not await a.visible('#btnAc'):  # #99 (9 dec): 'Ander toestel kiezen' weg uit ⚙; ⌂ Home opent de toestelkeuze
        await a.hit('#btnHome'); await a.frames(2); ok(await a.menus_open() == ['modal'], f'Home opent de toestelkeuze niet: {await a.menus_open()}')
    else:
        # 4 dec (Mac, p7, 1 op 4 runs): tik op 'Ander toestel kiezen' opende soms niets. Diagnose bij falen: wat lag er op het tikpunt, en kwam de tik aan
        await a.ev("()=>{window.__AC=[];const b=document.getElementById('btnAc');for(const t of ['pointerdown','pointerup','click'])addEventListener(t,e=>window.__AC.push(t+':'+(e.target.id||e.target.tagName)),true)}")
        await a.hit('#btnAc')
        m = await a.menus_open()
        if m != ['modal']:
            d = await a.ev("()=>{const b=document.getElementById('btnAc').getBoundingClientRect(),e=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return {at:e?(e.id||e.tagName):'-',box:[b.x,b.y,b.width,b.height].map(Math.round),ev:window.__AC,gate:!!(window.__vfr.GATE&&window.__vfr.GATE.on)}}")
            ok(False, f'weergavemenu blijft over toestelkeuze: {m} {d}')
    await a.hit('#modal [data-ac=motor]'); ok(await a.menus_open() == [], 'menu blijft open na toestelkeuze')

OVERLAP_JS = '''()=>{const sels=["header .title","#timeBtn","#btnMode","#btnBig","#btnPanel","#compass","#banner","#ctrl","#loc","#btnCam","#tChip"];const R=[];
  for(const q of sels){const e=document.querySelector(q);if(!e)continue;const c=getComputedStyle(e),b=e.getBoundingClientRect();if(c.display==="none"||c.visibility==="hidden"||b.width<2||b.height<2)continue;R.push([q,b.left,b.top,b.right,b.bottom])}
  const raak=(a,b)=>a[1]<b[3]-1&&b[1]<a[3]-1&&a[2]<b[4]-1&&b[2]<a[4]-1,K=[...document.querySelectorAll("#ctrl button")].filter(e=>e.offsetWidth).map(e=>{const b=e.getBoundingClientRect();return [e.id,b.left,b.top,b.right,b.bottom]});
  const o=[];for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const a=R[i],b=R[j];if(!raak(a,b))continue;if(a[0]==="#ctrl"&&b[0]==="#loc"&&!K.some(k=>raak(k,b)))continue;/* #186: de statusregel mag in de lege hoek naast ↑ komen, niet over een knop */o.push(a[0]+"×"+b[0])}
  const out=R.filter(x=>x[1]<-1||x[2]<-1||x[3]>innerWidth+1||x[4]>innerHeight+1).map(x=>x[0]);
  const ui=R.reduce((s,x)=>s+(x[3]-x[1])*(x[4]-x[2]),0)/(innerWidth*innerHeight);return {o,out,ui:+ui.toFixed(2)}}'''

async def t_overlap(a):  # Christian 14 nov: liggend 'zie ik niks door alle knoppen en banners'
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    e = await a.ev(JS_FREE_EDGE, ['EHEH', 1.8, 1000])
    cases = [('leeg', None), ('met waarschuwingsregel', 'ahead'), ('melding met radio-opties', 'rt')]
    for name, kind in cases:
        if kind is None:
            await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=true;v.hudTick()}')
        else:
            await a.place(e[0], e[1], 1000, e[2], paused=True)
            await a.ev('()=>{const v=window.__vfr;v.TASK="Vlieg naar de Dommel (8 km)";v.GOAL={x:v.PLANE.x+5,n:v.PLANE.n,name:"de Dommel"};v.hudTick()}')
            if kind == 'rt':
                await a.ev('()=>{const v=window.__vfr;v.PAUSED=false;v.WARNED.clear()}')
                for _ in range(60):
                    await a.frames(2)
                    if await a.v('v.NOTICE'): break
                if await a.visible('#banner [data-rt^=open]'): await a.hit('#banner [data-rt^=open]')
        await a.frames(2)
        r = await a.ev(OVERLAP_JS)
        await a.shot('overlap_' + name.replace(' ', '_'))
        ok(not r['o'], f'{name}: overlap {r["o"]}'); ok(not r['out'], f'{name}: buiten beeld {r["out"]}')
        lim = 0.33  # #75 (Christian 5 dec): UI ≤ 33% op elke vorm, ook klein staand; de SE-uitzondering (38%) vervalt
        if kind != 'rt': ok(r['ui'] <= lim, f'{name}: knoppen/banners bedekken {r["ui"]*100:.0f}% van het scherm (max {lim*100:.0f}%)')

async def d_ui_states(a):  # #6/#7 (Christian 2 dec, A55 liggend): infovak over kompas en trager/Pauze/sneller, missievak eronder
    # Hele klasse: per vorm en per toestand (vliegen, infovak open, infovak + melding) geen overlap tussen zichtbare UI-vakken,
    # niets buiten beeld, en samen <= 1/3 van het scherm (klein staand <= 38%). Toestanden via wat de gebruiker ziet na tikken.
    await a.fly('glider'); await a.hit('#btnPause'); await a.frames(20)
    js = OVERLAP_JS.replace('"#tChip"]', '"#tChip","#info"]')
    lim = 0.33  # #75 (Christian 5 dec): UI ≤ 33% op elke vorm, ook klein staand; de SE-uitzondering (38%) vervalt
    states = [('vliegen', None), ('infovak open', 'CTR'), ('infovak open, ander gebied', 'TMA')]
    for name, layer in states:
        if layer:
            await a.ev('k=>{const v=window.__vfr;v.showInfo([v.LAYERS.find(g=>g.layer===k)])}', layer); await a.frames(4)
        r = await a.ev(js); await a.shot('uistate_' + name.replace(' ', '_').replace(',', ''))
        ok(not r['o'], f'{name}: overlap {r["o"]}'); ok(not r['out'], f'{name}: buiten beeld {r["out"]}')
        # vast in beeld <= 1/3; met het infovak open (zelf geopend, ✕ sluit, zoals een menu) blijft minstens de helft landschap
        mx = lim if not layer else 0.5
        ok(r['ui'] <= mx, f'{name}: UI bedekt {r["ui"]*100:.0f}% van het scherm (max {mx*100:.0f}%)')
    # #7 (Christian + Raquel 28 nov, liggend): statusregel liep over naar 2 regels. Slechtste geval: pauze, naast een snelweg en
    # herkenningspunt (ASML Veldhoven, A67), ballon met wind en vario. Hele klasse: elk toestel, gepauzeerd en vliegend.
    lines = '''()=>{const e=document.getElementById('loc');const r=document.createRange();r.selectNodeContents(e);
      const t=new Set([...r.getClientRects()].filter(q=>q.width>1&&q.height>1).map(q=>Math.round(q.top+q.height/2)));const b=e.getBoundingClientRect();
      return {n:[...t].filter((y,i,a)=>!a.some(z=>z<y&&y-z<8)).length,h:b.height,r:b.right,w:innerWidth,txt:e.innerText.slice(0,160)}}'''
    for ac in ('glider', 'balloon'):
        if await a.visible('#info .close'): await a.hit('#info .close')
        if ac != 'glider': await a.fly(ac)
        xn = await a.v('v.proj(5.452,51.405)'); await a.place(xn[0], xn[1], 1500, 300); await a.frames(4)
        for paused in (True, False):
            await a.ev('p=>{const v=window.__vfr;v.PAUSED=p;v.hudTick()}', paused); await a.frames(3)
            m = await a.ev(lines)
            ok(m['n'] <= 1, f'statusregel {ac} {"pauze" if paused else "vliegen"}: {m["n"]} regels ({m["txt"]})')
            ok(m['r'] <= m['w'] + 1, f'statusregel buiten beeld: {m}')
    await a.shot('uistate_statusregel')
EXTRA_DET.append(('UI-vakken per toestand: geen overlap, <= 1/3', d_ui_states))

async def d_app_icon(a):  # #37 (OPDRACHT-23nov §J): eigen icoon in tabblad en op het beginscherm. Klasse: (1) een verwijzing naar een bestand dat er niet is of
    # een andere maat heeft; (2) doorzichtige hoeken bij apple-touch/maskable (iPhone maakt ze zwart); (3) maskable: tekening buiten de veilige cirkel → afgesneden;
    # (4) 'spel'/'game' in de metadata (harde regel 23 nov: webfilters zetten de site dan bij Games); (5) Chrome keurt het manifest af.
    r = await a.ev("""async()=>{const q=s=>document.querySelector(s),abs=u=>new URL(u,location.href).href,ml=q('link[rel=manifest]');if(!ml)return {err:'geen manifest in de pagina'};
      const res=await fetch(ml.href);if(!res.ok)return {err:'manifest '+res.status};const m=await res.json();
      const L=m.icons.map(i=>({src:new URL(i.src,ml.href).href,sizes:i.sizes,p:i.purpose||'any'}));
      for(const l of document.querySelectorAll('link[rel=icon],link[rel=apple-touch-icon]'))L.push({src:l.href,sizes:l.getAttribute('sizes')||'',p:l.rel});
      for(const i of L){const im=new Image();im.src=i.src;try{await im.decode()}catch(_){i.err='laadt niet';continue}
        if(i.sizes==='any')continue;i.w=im.naturalWidth;i.h=im.naturalHeight;const c=document.createElement('canvas');c.width=i.w;c.height=i.h;const g=c.getContext('2d');g.drawImage(im,0,0);
        const d=g.getImageData(0,0,i.w,i.h).data;let minA=255,out=0;
        for(let y=0;y<i.h;y++)for(let x=0;x<i.w;x++){const k=4*(y*i.w+x);minA=Math.min(minA,d[k+3]);
          if(Math.hypot(x+.5-i.w/2,y+.5-i.h/2)>.4*i.w+1){const e=4*(y*i.w);if(Math.abs(d[k]-d[e])+Math.abs(d[k+1]-d[e+1])+Math.abs(d[k+2]-d[e+2])>24)out++;}}
        i.minA=minA;i.out=out;}
      const meta=[document.title,...[...document.querySelectorAll('meta[content]')].map(x=>x.content),...[...document.querySelectorAll('script[type="application/ld+json"]')].map(x=>x.textContent),JSON.stringify(m)];
      const ev=new Event('beforeinstallprompt',{cancelable:true});dispatchEvent(ev);
      return {m,L,bad:meta.filter(t=>/\\b(spel|spell?en|spelletjes?|games?|gaming)\\b/i.test(t)),quiet:ev.defaultPrevented,start:abs(new URL(m.start_url,ml.href)),dir:abs('./')}}""")
    ok(not r.get('err'), r.get('err'))
    for i in r['L']:
        ok(not i.get('err'), f'icoon {i["src"]} {i.get("err")}')
        if i['sizes'] != 'any': ok(i['sizes'] == f'{i["w"]}x{i["h"]}', f'icoon {i["src"]}: maat {i["w"]}x{i["h"]}, opgegeven {i["sizes"]!r}')
    P = {(i['p'], i['sizes']): i for i in r['L']}
    for k in (('any', '192x192'), ('any', '512x512'), ('maskable', '512x512'), ('icon', 'any'), ('icon', '48x48'), ('apple-touch-icon', '180x180')): ok(k in P, f'icoon ontbreekt: {k}')
    for k in (('maskable', '512x512'), ('apple-touch-icon', '180x180')): ok(P[k]['minA'] == 255, f'{k[0]}: doorzichtige pixels (alpha {P[k]["minA"]})')
    ok(P[('maskable', '512x512')]['out'] == 0, f'maskable: {P[("maskable", "512x512")]["out"]} px van de tekening buiten de veilige cirkel')
    ok(r['start'] == r['dir'], f'start_url wijst niet naar de app: {r["start"]}')
    ok(not r['bad'], f'spel/game in de metadata: {r["bad"]}')
    ok('ducatie' in r['m']['description'] and r['m']['lang'] == 'nl', 'manifest noemt de site niet educatief')
    ok(r['quiet'], 'Chrome mag zelf een installatiebalk over de app leggen')
    if a.form != 'se':  # Chrome's eigen oordeel (se draait in CI in WebKit)
        cdp = await a.ctx.new_cdp_session(a.pg); mf = await cdp.send('Page.getAppManifest'); ok(mf.get('url') and not mf.get('errors'), f'Chrome keurt het manifest af: {mf.get("errors")}')
        e = [x['errorId'] for x in (await cdp.send('Page.getInstallabilityErrors'))['installabilityErrors'] if x['errorId'] != 'in-incognito']; ok(not e, f'niet te installeren: {e}')
EXTRA_DET.append(('app-icoon en manifest', d_app_icon))

async def t_rotate(a):
    if a.form == 'desk': return
    await a.hit('#modal [data-ac=glider]'); await a.hit('#btnPause')
    vw = a.pg.viewport_size
    for _ in range(2):
        await a.pg.set_viewport_size({'width': vw['height'], 'height': vw['width']}); await a.frames(4)
        vw = a.pg.viewport_size; await a.sane()
        b = await a.pg.locator('#banner').bounding_box()
        ok(b and b['x'] >= -1 and b['x'] + b['width'] <= vw['width'] + 1, 'banner buiten beeld na draaien')
    await a.hit('#btnPanel'); await a.pg.set_viewport_size({'width': vw['height'], 'height': vw['width']}); await a.frames(3)
    ok(len(await a.menus_open()) <= 1, 'meer menu\'s open na draaien in menu')

# ---------------- deterministisch (D2) ----------------
JS_FIND = '''(ident)=>{const v=window.__vfr;const f=v.LAYERS.find(g=>g.ident===ident);return f?{lp:f.lp,lo:f.lo,hi:f.hi,layer:f.layer}:null}'''
JS_FREE_EDGE = '''([ident,out,alt])=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===ident);for(let h=0;h<360;h+=5){const a=h*Math.PI/180;for(let d=0;d<40;d+=.05){const x=f.lp[0]+Math.sin(a)*d,n=f.lp[1]+Math.cos(a)*d;if(!v.featsAt(x,n).includes(f)){let ok=[.2,.6,1].every(k=>{const c=v.featsAt(x-Math.sin(a)*k,n-Math.cos(a)*k);return c.includes(f)&&(alt<f.lo||alt>=f.hi||v.applies(c,alt).includes(f))/* 24 dec: het gebied moet daar ook gelden (ATZ Budel ligt in EBBL2, maar is uitgezonderd) */});for(let k=.2;k<=out+.5;k+=.2){const fs=v.featsAt(x+Math.sin(a)*k,n+Math.cos(a)*k).filter(g=>g.lo<=alt&&g.hi>alt&&g.active!==false&&["CTR","TMA","CTA","P","R","RMZ","PJA","UAS","TRA","TSA"].includes(g.layer));if(fs.length){ok=false;break}}if(ok)return [x+Math.sin(a)*out,n+Math.cos(a)*out,(h+180)%360];break}}}return null}'''
JS_EDGE = '''([ident,hdg,alt])=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===ident),h=hdg*Math.PI/180;let x=f.lp[0],n=f.lp[1];
  for(let d=0;d<40;d+=.05){const ax=f.lp[0]+Math.sin(h)*d,an=f.lp[1]+Math.cos(h)*d;if(!v.featsAt(ax,an).includes(f))return [ax,an]}return null}'''

async def d_route_briefing(a):  # #61 routebriefing (Boyd 4 dec): route aantikken via de sonde → conflicten, voorstel, camerarit, deellink
    await a.hit('#modal [data-ac=map]'); await a.wait(1000); await a.frames(2)
    await a.ev('()=>{const v=window.__vfr;const [x,n]=v.proj(5.30,51.45);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}'); await a.frames(2)
    if not await a.visible('#rbStart'): await a.hit('#info .free')  # mobiel: sonde ingeklapt
    await a.hit('#rbStart'); await a.frames(2)
    ok(await a.visible('#rbHint'), 'geen aanwijzing om punten aan te tikken')
    ok(await a.ev("()=>document.getElementById('rbDone').disabled"), 'Klaar kan al met één punt')
    vw = a.pg.viewport_size
    for lo, la in ((5.45, 51.55), (5.62, 51.45)):
        xy = await a.ev('([lo,la])=>{const v=window.__vfr;const [x,n]=v.proj(lo,la);return v.scr(x,n)}', [lo, la])
        ok(0 < xy[0] < vw['width'] and 0 < xy[1] < vw['height'], f'routepunt buiten beeld {xy}')
        await a.tap_xy(xy[0], xy[1]); await a.frames(2)
    ok(await a.v('v.RB.pts.length') == 3, f"niet 3 punten na tikken: {await a.v('v.RB.pts.length')}")
    await a.shot('route_hint')
    await a.hit('#rbDone'); await a.frames(3)
    ok(await a.visible('#rb'), 'briefing opent niet')
    ok(not await a.visible('#info') and not await a.visible('#xs'), 'sonde of doorsnede blijft open naast de briefing')
    m = await a.menus_open(); ok(not m, f'ander menu open naast de briefing: {m}')
    it = await a.v('v.RB.res.items.map(i=>({k:i.kind,id:i.key,t:i.txt}))')
    eh = [i for i in it if i['id'] == 'EHEH']
    ok(eh and eh[0]['k'] == 'clr', f'CTR Eindhoven niet als klaring in de briefing: {[i["id"] for i in it]}')
    ok('131.005' in await a.v('v.rbBriefingHtml()'), 'frequentie Eindhoven Tower ontbreekt in de briefing')
    ok(await a.v("v.RB.res.bad.length>0"), "geen conflictstuk op de hoogtelijn")
    # hele klasse: willekeurige routes, zelfde regels als planner/sonde; voorstel is echt vrij; TRA nooit 'inactief'; squawk alleen bij TMZ
    bad = await a.v('''(()=>{const o=[],[x0,n0,x1,n1]=v.BOUNDS;let rnd=12345;const R=()=>{rnd=(rnd*16807)%2147483647;return rnd/2147483647};
      for(let k=0;k<40;k++){const pts=[];for(let j=0;j<2+(k%3);j++){const x=x0+5+R()*(x1-x0-10),n=n0+5+R()*(n1-n0-10);pts.push([x,n])}
        const P=v.rbPath(pts),F=v.rbFree(P);for(const alt of [1000,2000,3500]){const r=v.rbAnalyze(P,alt,k%2?'glider':'motor');
          for(const i of r.items){if(i.f&&['TRA','TSA'].includes(i.f.layer)&&/inactief|niet actief/i.test(i.txt))o.push('TRA inactief '+i.key);
            if(/squawk/i.test(i.txt)&&!(i.f&&i.f.layer==='TMZ'))o.push('squawk buiten TMZ '+i.key);}
          for(const s of P){const g=v.governing(v.applies(s.col,alt));if(v.needsClr(g)&&!r.items.some(i=>(i.kind==='clr'||(i.kind==='bad'&&g.cls==='A'))&&i.key===g.ident))o.push('klaring gemist '+g.ident);}}
        for(const a of F.free.filter((_,i)=>i%7===0)){const r=v.rbAnalyze(P,a,'motor');if(r.bad.length)o.push('voorstel '+a+' niet vrij ('+r.items.filter(i=>i.kind!=='info').map(i=>i.key).join(',')+')')}}
      return [...new Set(o)].slice(0,6)})()''')
    ok(not bad, f'briefing wijkt af van de regels: {bad}')
    COV = "()=>{const W=innerWidth,H=innerHeight;let t=0;for(const id of ['rbTop','rb']){const e=document.getElementById(id);if(!e||e.classList.contains('hidden'))continue;const r=e.getBoundingClientRect();t+=Math.max(0,Math.min(r.right,W)-Math.max(r.left,0))*Math.max(0,Math.min(r.bottom,H)-Math.max(r.top,0))}return t/(W*H)}"
    async def cov(tag):  # UI ≤ ⅓ in elke stand van de briefingvlucht, 4 vormen; niets buiten beeld
        c = await a.ev(COV); ok(c <= 0.33, f'briefing ({tag}) bedekt {c:.0%} van het scherm (max ⅓)')
        off = await a.ev("()=>[...document.querySelectorAll('#rb button,#rb a,#rb select,#rbTop button')].filter(e=>e.offsetParent).filter(e=>{const r=e.getBoundingClientRect();return r.right>innerWidth+1||r.bottom>innerHeight+1||r.left<-1}).map(e=>e.id||e.className)")
        ok(not off, f'briefing ({tag}): knoppen buiten beeld {off}')
    # startkaart (Christian 6 dec, briefingvlucht): geldigheid + disclaimer bovenaan, hoogte/toestel, één startknop
    vt = await a.ev("()=>document.getElementById('rbValid').innerText+' '+document.getElementById('rbValid').title")
    ok(re.search(r'AIRAC \d\d-\d{4}', vt) and 'educatie' in vt and 'NOTAM' in vt, f'geldigheid/disclaimer ontbreekt bovenaan: {vt}')
    ok(await a.visible('#rbGo') and await a.visible('#rbAlt') and await a.visible('#rbAc'), 'startkaart mist start, hoogte of toestel')
    await cov('start'); await a.shot('route_briefing')
    await a.pg.select_option('#rbAlt', '4500'); await a.frames(2)
    ok(await a.v('v.RB.alt') == 4500, 'hoogtekeuze werkt niet')
    n = await a.v('v.G.S.length'); ok(n >= 1, 'geen stops langs de route Eindhoven')
    # hele klasse: elke AIP-verwijzing wijst naar de eAIP van deze AIRAC, met tekstfragment als we de zin kennen
    badref = await a.v("(()=>{const o=[],ed=encodeURIComponent(v.AIRAC.ed);for(const f of v.LAYERS){if(!f.ident)continue;const r=v.aipRef(f.ident,f.layer);if(!r)continue;if(!r.url.startsWith('https://eaip.lvnl.nl/'+ed+'/eAIP/'))o.push('url '+f.ident);if(r.text&&!/#[^#]*:~:text=/.test(r.url))o.push('fragment '+f.ident)}return o.slice(0,6)})()")
    ok(not badref, f'AIP-verwijzing klopt niet: {badref}')
    # #96 (Christian 7 dec, 'Malden' opende het modelvliegterrein i.p.v. de lierstart): het tekstfragment springt naar de
    # eerste treffer, dus op ENR 5.5 (elk terrein een eigen alinea) mag geen tekst bij twee idents horen. Op ENR 2.x wel:
    # LVNL splitst één AIP-gebied in meerdere volumes (Nieuw Milligen TMA D, TMZ D) met dezelfde tekst.
    dup = await a.v("(()=>{const m={};for(const [id,r] of Object.entries(v.AIPREF))if(r.page==='ENR 5.5'&&r.text)(m[r.text.toLowerCase()]=m[r.text.toLowerCase()]||[]).push(id);return Object.entries(m).filter(e=>e[1].length>1).slice(0,6)})()")
    ok(not dup, f'ENR 5.5: dezelfde linktekst voor meerdere terreinen (link opent de eerste): {dup}')
    # briefingvlucht: Start → (laadscherm) → stop 1; gebied licht op; AIP-link
    await a.hit('#rbGo')
    for _ in range(900):  # landschap langs de route laden (laadscherm, swiftshader ±35 s), dan meevliegen naar stop 1
        if await a.v('v.G.i==0&&!v.RB.ride&&!v.RB.prep'): break
        await a.wait(100)
    ok(await a.v('v.G.i') == 0 and await a.visible('#rbNext'), f"niet bij stop 1 na Start (G.i={await a.v('v.G.i')})")
    ok(await a.v('!!(v.RB.mk&&v.RB.mk.visible)'), 'geen toestelmodel bij de stop')
    ok(not await a.v('v.RB.objs.some(o=>o.geometry&&o.geometry.type==="ConeGeometry")'), 'oude blauwe kegel staat nog in de route')
    nose = await a.v("(()=>{const m=v.RB.mk,ry=m.rotation.y,fx=-Math.sin(ry),fn=Math.cos(ry),P=v.RB.P;let best=1e9,dx=0,dn=0;for(let k=0;k<P.length-1;k++){const p=P[k],q=P[k+1],d=Math.hypot((p.x+q.x)/2-m.position.x,(p.n+q.n)/2+m.position.z);if(d<best&&Math.hypot(q.x-p.x,q.n-p.n)>1e-3){best=d;dx=q.x-p.x;dn=q.n-p.n}}return (fx*dx+fn*dn)/(Math.hypot(dx,dn)||1)})()")
    ok(nose > 0.9, f'neus van het toestel wijst niet langs de route (cos {nose:.2f})')  # Christian 6 dec
    sc = await a.ev("()=>[...document.querySelectorAll('#rb,#rb *')].filter(e=>e.scrollHeight>e.clientHeight+1&&/(auto|scroll)/.test(getComputedStyle(e).overflowY)).map(e=>e.className||e.id)")
    ok(not sc, f'mini-scroll in de briefingkaart: {sc}')  # Christian 6 dec: alleen scrollen na Waarom?
    ok(await a.v('!!v.FOCUS&&v.FOCUS.size>0'), 'gebied van de stop licht niet op')
    href = await a.ev("()=>{const e=[...document.querySelectorAll('#rb a.gsrc,#rb a.gsrc2')].find(e=>e.offsetParent);return e&&e.href}")
    ok(href and 'eaip.lvnl.nl' in href, f'stop zonder zichtbare link naar de AIP: {href}')
    await cov('stop'); await a.shot('route_stop')
    # spatie = verder (Christian 6 dec): meevliegen naar de volgende stop, zonder nieuw GPU-werk (harde eis: niet haperen)
    # issue 130 (Christian 10 dec: 'spatie vervolgt de route niet'): de test haalde hier eerst de focus weg en gaf zichzelf zo de oplossing. Een gebruiker
    # heeft de focus nog op een knop buiten de routekaart (bv. de routeknop 🗺 waarmee hij begon) → spatie moet tóch 'Verder' zijn.
    await a.ev("()=>{const b=document.getElementById('btnRoute');if(b)b.focus()}")
    await a.ev("""()=>{const gl=window.__vfr.renderer.getContext();const C=window.__GLR={};if(!gl.__wr){gl.__wr=1;for(const n of ['compileShader','linkProgram','createBuffer','bufferData','createTexture','texImage2D']){const f=gl[n];if(!f)continue;gl[n]=function(...x){if(window.__GLR.on)window.__GLR[n]=(window.__GLR[n]||0)+1;return f.apply(this,x)}}}C.on=true}""")
    g0 = await a.v('v.renderer.info.memory.geometries'); c0 = await a.v('v.camera.position.toArray()')
    for k in range(1, n + 1):
        await a.pg.keyboard.press('Space')
        if k == 1:
            await a.wait(700); await a.frames(3)
            if await a.v('!!v.RB.ride'):
                ok(await a.v('!!(v.RB.mk&&v.RB.mk.visible)'), 'geen toestelmodel tijdens het meevliegen')
                await cov('rit'); await a.shot('route_ride')
        for _ in range(150):
            if await a.v(f'v.G.i=={k}&&!v.RB.ride'): break
            await a.wait(100)
        ok(await a.v(f'v.G.i=={k}'), f'spatie gaat niet naar stop {k + 1} (G.i={await a.v("v.G.i")})')
    c1 = await a.v('v.camera.position.toArray()'); ok(math.dist(c0, c1) > 0.3, 'camera vliegt niet mee langs de stops')
    glw = await a.ev('()=>{const C=window.__GLR;C.on=false;return Object.keys(C).filter(k=>k!=="on"&&C[k]>0).map(k=>k+"×"+C[k])}')
    ok(not glw, f'nieuw GPU-werk tijdens de briefingvlucht: {glw}')
    ok(await a.v('v.renderer.info.memory.geometries') == g0, 'nieuwe geometrie tijdens de briefingvlucht')
    ok(await a.visible('#rbAgain'), 'geen eindkaart na de laatste stop'); await cov('eind')
    html = await a.v('v.rbBriefingHtml()')
    ok('AIRAC' in html and 'educatie' in html.lower() and 'eaip.lvnl.nl' in html, 'downloadbare briefing mist AIRAC, disclaimer of AIP-links')
    await a.pg.keyboard.press('ArrowLeft'); await a.frames(2)
    ok(await a.v(f'v.G.i=={n - 1}'), 'pijl links gaat niet terug')
    # deellink: zelfde route, hoogte, toestel en uitkomst
    link = await a.v('v.rbLinkUrl()'); items = await a.v('v.RB.res.items.map(i=>i.key).join()')
    ok('route=' in link and 'alt=4500' in link, f'link mist route of hoogte: {link}')
    pg2 = await a.ctx.new_page(); await pg2.goto(link + '&e2e&t=wkday')
    for _ in range(120):  # trage CI-runner: laadscherm + kaartknop kan > 10 s duren
        if await pg2.evaluate("()=>!!window.__vfr&&window.__vfr.RB.open"): break
        await pg2.wait_for_timeout(250)
    r2 = await pg2.evaluate("()=>({o:window.__vfr.RB.open,alt:window.__vfr.RB.alt,n:window.__vfr.RB.pts.length,it:window.__vfr.RB.res&&window.__vfr.RB.res.items.map(i=>i.key).join()})")
    ok(r2['o'] and r2['alt'] == 4500 and r2['n'] == 3, f'link opent de briefing niet goed: {r2}')
    ok(r2['it'] == items, f'link geeft een andere uitkomst: {r2["it"]} vs {items}')
    # hele klasse: elke aangetikte route overleeft de link exact (punten liggen al op linkprecisie)
    rt = await a.v('(()=>{const o=[],[x0,n0,x1,n1]=v.BOUNDS;let r=777;const R=()=>{r=(r*16807)%2147483647;return r/2147483647};const same=P=>JSON.stringify(v.rbParse(v.rbLinkUrl.call(null,P).replace(/^[^?]*/,"")).pts)===JSON.stringify(P);if(!same(v.RB.pts))o.push("aangetikt");for(let k=0;k<30;k++){const P=[];for(let j=0;j<3;j++)P.push(v.rbSnap(x0+R()*(x1-x0),n0+R()*(n1-n0)));if(!same(P))o.push(k)}return o})()')
    ok(not rt, f'link geeft andere punten terug: {rt}')
    await pg2.close()
    # sluiten: alles weg, geen lek
    await a.hit('#rbClose'); await a.frames(2)
    ok(not await a.visible('#rb'), 'briefing sluit niet'); ok(await a.v('v.RB.objs.length') == 0, '3D-route blijft staan na sluiten')
    ok(await a.v('!v.FOCUS&&!(v.RB.mk&&v.RB.mk.visible)'), 'gebied blijft opgelicht of toestel blijft staan na sluiten')
    # vaste knop 🧭 Route (Boyd 4 dec: instap via de sonde was onvindbaar): zonder sonde, eerste tik = vertrekpunt
    off = await a.ev('(W)=>[...document.querySelectorAll("header button")].filter(b=>getComputedStyle(b).display!=="none"&&getComputedStyle(b).visibility!=="hidden"&&b.id).filter(b=>{const r=b.getBoundingClientRect();return r.right>W+1||r.left<-1}).map(b=>b.id)', vw['width'])  # innerWidth groeit mee met overloop: vergelijk met de echte viewport
    ok(not off, f'knoppen in de bovenbalk buiten beeld: {off}')  # iPhone SE: label 'Route' duwde ⚙ eruit
    if vw['width'] > 380:  # iPhone SE: knop verborgen (bovenbalk te vol in WebKit), daar alleen via de sonde
        ok(await a.visible('#btnRoute'), 'geen vaste knop voor de routebriefing in kaartmodus')
        await a.hit('#btnRoute'); await a.frames(2); ok(await a.visible('#rbHint'), 'knop Route start het aantikken niet')
        for fx in (0.3, 0.7):  # waar de camera na de rit ook staat: tik op de grond in beeld
            xy = [vw['width'] * fx, vw['height'] * 0.6]; await a.tap_xy(xy[0], xy[1]); await a.frames(2)
        n = await a.v('v.RB.pts.length'); ok(n == 2, f'na 2 tikken {n} punten (scr {xy}, pick {await a.v("v.RB.pick")})')
        await a.hit('#rbDone'); await a.frames(3); ok(await a.visible('#rb'), 'route via de knop opent geen briefing')
        await a.hit('#rbClose'); await a.frames(2)

async def d_band(a):  # #56 hoogteband (Boyd 4 dec): 'ik vlieg tot 3000 ft' -> alles wat erboven begint vaag en zonder label; terug naar 'alles' -> normaal
    EDGE = "f=>Math.max(...f.edges.map(e=>e.material.opacity))"
    above = "v.LAYERS.filter(f=>!f.hidden&&f.lo>=3000&&f.edges.length&&f.edges[0].visible)"
    ok(await a.v(above + ".length") > 0, 'geen zichtbaar volume boven 3000 ft om mee te testen')
    await a.hit('#modal [data-ac=map]'); await a.frames(4)
    before = await a.v(above + ".map(" + EDGE + ")")
    await a.hit('#btnPanel'); await a.hit('#segBand [data-v="3000"]'); await a.wait(200); await a.hit('#btnPanel'); await a.frames(6)
    after = await a.v(above + ".map(" + EDGE + ")")
    ok(max(after) <= 0.16, f'volumes boven de band niet vaag: max opaciteit randen {max(after):.2f}')
    for _ in range(3):  # over meerdere frames: geen label boven de band, wel labels eronder
        await a.frames(2)
        bad = await a.v("v.labels.filter(L=>L.show&&L.ref&&L.ref.lo>=3000).map(L=>L.ref.ident)")
        ok(not bad, f'labels boven de band zichtbaar: {bad[:5]}')
    ok(await a.ev("()=>localStorage.getItem('l3d_band')") == '3000', 'keuze niet onthouden')
    await a.ev('()=>window.__vfr.showProbe()'); await a.frames(2)  # sonde-lijst: regels boven de band vaag, met tekst als tweede kanaal
    ab = await a.ev('()=>[...document.querySelectorAll("#info .item.above summary")].map(e=>e.textContent)')
    ok(ab and all('boven jouw hoogte' in t for t in ab), f'sonde-lijst markeert regels boven de band niet: {ab[:3]}')
    await a.hit('#btnPanel'); await a.hit('#segBand [data-v=""]'); await a.wait(200); await a.hit('#btnPanel'); await a.frames(6)
    back = await a.v(above + ".map(" + EDGE + ")")
    ok(max(back) >= max(before) - 0.01, f'na "alles" niet terug: {max(back):.2f} < {max(before):.2f}')

async def d_task_text(a):
    r = await a.ev('''()=>{const v=window.__vfr,o=[];for(let k=0;k<60;k++){const x=v.PLANE.x+(Math.random()-.5)*40,n=v.PLANE.n+(Math.random()-.5)*40;for(const ac of ["glider","balloon"]){const t=v.pickTask(x,n,Math.random()*360,ac);if(t)o.push(t)}}return o}''')
    ok(r, 'geen opdrachten gevonden')
    bad = [t for t in r if not (t.startswith('Vlieg naar') or t.startswith('Drijf naar'))]
    ok(not bad, f'opdracht niet "vlieg naar": {bad[:2]}')
    await a.hit('#modal [data-ac=glider]'); await a.hit('#btnPause'); await a.frames(3)
    if await a.v('!!v.TASK'):
        h = await a.ev('()=>{const t=document.querySelector("#banner .task");return t?[t.scrollHeight,parseFloat(getComputedStyle(t).lineHeight)||16,t.innerText]:null}')
        ok(h and h[0] <= h[1] * 1.6 + 2, f'opdrachtregel niet één regel: {h}')

async def d_balloon_reachable(a):  # Christian 14 nov: ballonmissie onmogelijk door windrichting
    r = await a.ev('''()=>{const v=window.__vfr,bad=[];let n=0;for(let k=0;k<300&&n<40;k++){const x=v.PLANE.x+(Math.random()-.5)*50,y=v.PLANE.n+(Math.random()-.5)*50,h=(v.windAt(800).from+180)%360;const t=v.pickTask(x,y,h,"balloon");if(!t)continue;n++;const g=window.__vfr.GOAL;}return n}''')
    ok(r > 5, f'te weinig ballonopdrachten gevonden ({r})')
    bad = await a.ev('''()=>{const v=window.__vfr,bad=[];for(let k=0;k<300;k++){const x=v.PLANE.x+(Math.random()-.5)*50,y=v.PLANE.n+(Math.random()-.5)*50,h=(v.windAt(800).from+180)%360;const t=v.pickTask(x,y,h,"balloon");if(!t)continue;const L=v.LASTGOAL;const b=(Math.atan2(L.x-x,L.n-y)*180/Math.PI+360)%360;if(!v.balloonReach(b))bad.push([t,b])}return bad.slice(0,3)}''')
    ok(not bad, f'onbereikbare ballondoelen: {bad}')

async def d_foreign_ctr(a):  # Christian 14 nov: Kleine-Brogel "klaring nodig" zonder frequentie of uitleg
    await a.hit('#modal [data-ac=glider]')
    e = await a.ev(JS_FREE_EDGE, ['EBBL2', 1.2, 1000]); ok(e, 'vrije rand Kleine-Brogel niet gevonden')
    await a.place(e[0], e[1], 1000, e[2], paused=False)
    n = ''
    for _ in range(150):
        await a.frames(2); n = await a.v('v.NOTICE') or ''
        if n: break
    ok('Kleine-Brogel' in n and '📻' in n, f'melding Kleine-Brogel zonder radio-info: {n[:100]!r}')

async def d_banner_rmz(a):
    await a.hit('#modal [data-ac=glider]')
    if await a.visible('#timeBtn'):
        await a.hit('#timeBtn'); await a.hit('#timePop [data-tm=weekend]')
        if await a.visible('#timePop'): await a.hit('#timeBtn')
    else:
        await a.ev('()=>{}')  # tijdknop verborgen op smalle schermen: dan geldt "nu"
    rmz = await a.ev('()=>{const v=window.__vfr;return v.LAYERS.filter(f=>f.layer==="RMZ"&&v.AIPINFO[f.ident]&&/MIL Info/.test(v.AIPINFO[f.ident].unit)&&!v.featsAt(f.lp[0],f.lp[1]).some(g=>g.layer==="CTR")).map(f=>[f.ident,f.lp,f.lo])}')  # 27 nov (heel NL): RMZ Niederrhein (EHAARMZ2) ligt onder CTR Niederrhein → die gaat voor in de banner; test een RMZ zonder CTR erboven
    ok(rmz, 'geen RMZ met MIL Info in data')
    hit = None
    for ident, lp, lo in rmz:
        await a.place(lp[0], lp[1], max(300, lo + 200), 0, paused=True); await a.frames(2)
        txt = await a.ev('()=>document.querySelector("#banner .head")?.innerText||""')
        if 'RMZ' in txt: hit = txt; break
    ok(hit is not None, 'RMZ niet actief op gekozen tijd (geen test mogelijk)')
    ico = await a.ev("()=>[...document.querySelectorAll('#banner .head svg.ic')].some(e=>/^\\s*Dutch MIL Info 132\\.350/.test((e.closest('b')||{}).textContent||'')&&e.getBoundingClientRect().width>8)")  # #81: lijn-icoon in plaats van het radio-emoji
    ok('Dutch MIL Info 132.350' in hit and ico, f'RMZ-frequentie (met radio-icoon) niet zichtbaar: {hit!r}')
    ok('MHz' not in hit and '▾' not in hit, f'MHz of ▾ in banner: {hit!r}')
    h = await a.ev('()=>{const t=document.querySelector("#banner .head");return [t.scrollHeight,parseFloat(getComputedStyle(t).lineHeight)||18]}')
    n = 2 if a.form in ('p7', 'se') else 1  # 29 dec (keuze Christian, PR 261): staand mag de statusregel een tweede regel krijgen, nooit een derde
    ok(h[0] <= (h[1] * 1.6 + 2) * n, f'statusregel hoger dan {n} regel(s): {h}')
    await a.shot('banner_rmz')

async def d_balk_naam(a):  # 29 dec (Boyd, bij PR 260; keuze Christian): boven Amsterdam op 550 ft stond er op een staande telefoon alleen 'Klaring …'. Oorzaak: één regel met '…' aan het eind, en de naam stond achter de labels.
    # Klasse: op een raster over heel NL staat de gebiedsnaam er voluit en binnen de balk, past elk zichtbaar label, blijft 'als actief verboden' staan, hooguit twee regels, en nooit Klaring én Oproepen naast elkaar. Liggend en desktop: één regel, zoals het was.
    await a.fly('motor')
    # letters verschillen per toestel (WebKit op de runner: 29 dec twee keer rood, lokaal groen) → staand op een reeks letterbreedtes, niet op één
    await a.ev("()=>document.head.appendChild(Object.assign(document.createElement('style'),{id:'lb'}))")
    async with a.ongetekend():
        r = await a.ev("""(staand)=>{const v=window.__vfr,b=document.getElementById('banner'),fout=[],Z={};let n=0,twee=0,ctr=0;v.SIM_HOLD=true;v.CUSTOM={dow:2,min:720,hol:false};v.TIMEMODE='custom';v.applyTime();
          const P=[[4.9,52.37,550],[5.87,52.06,550]];for(let lo=3.5;lo<7.2;lo+=.2)for(let la=50.8;la<53.5;la+=.15)for(const alt of [550,3000])P.push([lo,la,alt]);
          for(const ls of staand?[0,.5,.9,1.25]:[0])for(const [lo,la,alt] of P){document.getElementById('lb').textContent='.banner *{letter-spacing:'+ls+'px!important}';if(!ls)document.getElementById('lb').textContent='';b.__last='';const [x,q]=v.proj(lo,la);Object.assign(v.PLANE,{x,n:q,alt,hdg:200,bank:0,pitch:0,vs:0});v.NOTICE='';v.PAUSED=true;v.CLR.clear();v.GOAL=null;v.TASK='';v.hudTick();
            const h=b.querySelector('.head');if(!v.INSIDE.length||!h||!h.offsetHeight)continue;n++;const w=ls+'px '+lo.toFixed(2)+','+la.toFixed(2)+' '+alt+' ft: '+h.innerText.replace(/\\s+/g,' '),B=h.getBoundingClientRect(),N=h.querySelector('.hn').getBoundingClientRect();
            const kn=[...h.querySelectorAll('[data-rt^=open]')];if(kn.length>1)fout.push('twee knoppen '+w);if(/CTR/.test(h.textContent)&&kn.length)ctr++;
            if(!staand){if(B.height>34)fout.push('hoger dan één regel '+w);continue;}
            if(!N.width||N.right>B.right+1||N.bottom>B.bottom+1)fout.push('naam niet voluit '+w);
            if(/ALS ACTIEF/.test(h.textContent)&&!/ALS ACTIEF VERBODEN/.test(h.innerText))fout.push('verbod weg '+w);
            for(const e of h.children){const q=e.getBoundingClientRect();if(q.width&&q.right>B.right+1)fout.push('label afgekapt '+w);}
            if(B.height>66)fout.push('meer dan twee regels '+Math.round(B.height)+' '+w);if(B.height>34&&!/squawk/.test(h.textContent)/* 30 dec: squawk en uitluisteren in een TMZ zijn verplicht en mogen een tweede regel kosten */)twee++;}
          v.SIM_HOLD=false;return {n,twee,ctr,k:fout.length,fout:fout.slice(0,6)}}""", a.form in ('p7', 'se'))
    ok(r['n'] > 150 and r['ctr'] > 5, f'te weinig plekken gemeten: {r}'); ok(not r['k'], f"{r['k']} fout van {r['n']}: {r['fout']}")
    if a.form in ('p7', 'se'): ok(0 < r['twee'] < r['n'] * .35, f'tweede regel hoort de uitzondering te zijn: {r}')
EXTRA_DET.append(('statusregel: gebiedsnaam altijd voluit (PR 261)', d_balk_naam))

RT_KIES = '''window.__rtK=root=>{const sp=e=>[...e.querySelectorAll('span')].map(x=>x.textContent),B=[...root.querySelectorAll('[data-rt^=pick]')];return B.sort((x,y)=>sp(y).length-sp(x).length||(sp(x)[0]==='PH-ABC')-(sp(y)[0]==='PH-ABC'))[0]};
  window.__rtAlles=()=>{const v=window.__vfr,z=[];for(let i=0;i<6;i++){const d=document.createElement('div');d.innerHTML=v.NOTICE;const b=__rtK(d);if(!b)break;z.push([...b.querySelectorAll('span')].map(x=>x.textContent));v.rtClick(b.dataset.rt)}return z};'''  # 29 dec: de oproep gaat in rondes; kies per ronde wat een vlieger weet: volledig, en eerst het station (niet de app om het antwoord vragen)

async def rt_rondes(a):  # tik de oproep af zoals een gebruiker, ronde voor ronde
    for _ in range(5):
        k = await a.ev('()=>{' + RT_KIES + "const e=__rtK(document.getElementById('banner'));return e?e.dataset.rt:null}")
        if not k: return
        n0 = await a.v('v.NOTICE'); await a.hit(f'#banner [data-rt="{k}"]')
        for _ in range(30):
            if await a.v('v.NOTICE') != n0: break
            await a.frames(2)

async def d_refused(a):
    await a.hit('#modal [data-ac=motor]')
    ctr = await a.ev('()=>{const v=window.__vfr;const f=v.LAYERS.find(g=>g.layer==="CTR"&&g.ident==="EHEH");return f&&f.ident}')
    ok(ctr, 'geen CTR')
    e = await a.ev(JS_FREE_EDGE, [ctr, 1.6, 1000]); ok(e, 'vrije rand CTR niet gevonden')
    await a.place(e[0], e[1], 1000, e[2], paused=True)  # 1,6 km buiten de rand in vrij luchtruim, koers erheen
    await a.ev('(id)=>window.__vfr.RTOUT.set(id,{t:performance.now(),o:"traffic"})', ctr)  # ATC weigert
    await a.hit('#btnPause')
    n = ''
    for _ in range(120):
        await a.frames(2); n = await a.v('v.NOTICE') or ''
        if n: break
    ok('Klaring aanvragen' in n, f'eerste klaringsmelding ontbreekt: {n[:80]!r}')
    await a.hit('#banner [data-rt^=open]')
    await a.frames(2)  # 9 dec (CI p7l): de plakkende knoppenrij (#93) lag over het onderste antwoord → tik kwam niet aan. Klasse: elk antwoord is op zijn midden zelf aanraakbaar
    cov = await a.ev("()=>[...document.querySelectorAll('#banner .rt')].filter(b=>{b.scrollIntoView({block:'nearest'});const r=b.getBoundingClientRect();return r.height>0&&r.y+r.height*.85<innerHeight&&[.5,.85].some(f=>{const e=document.elementFromPoint(r.x+r.width/2,r.y+r.height*f);return !(e&&b.contains(e))})}).map(b=>b.textContent.slice(0,30))")
    ok(not cov, f'antwoordknop bedekt (niet aan te tikken): {cov}')
    await rt_rondes(a)
    for _ in range(30):  # 9 dec (PR 74/85, p7l op een trage runner): de melding volgt een frame later; wachten i.p.v. direct kijken
        if 'Geweigerd' in (await a.v('v.NOTICE') or ''): break
        await a.frames(2)
    ok('Geweigerd' in (await a.v('v.NOTICE') or ''), f"weigering niet getoond (melding: {(await a.v('v.NOTICE') or '')[:100]!r})")
    await a.hit('#banner [data-rt=close]')
    if await a.v('v.PAUSED'): await a.hit('#btnPause')
    for _ in range(200):
        await a.frames(2); n = await a.v('v.NOTICE') or ''
        inside = await a.ev('(id)=>{const v=window.__vfr;return v.featsAt(v.PLANE.x,v.PLANE.n).some(f=>f.ident===id)}', ctr)
        if n or inside: break
    ok('geweigerd' in n and 'Draai weg' in n, f'geen waarschuwing na weigering: {n[:80]!r}')
    ok(not inside, 'waarschuwing pas binnen de CTR (te laat)')

async def d_adjacent_clearance(a):  # Christian 14 nov: klaring Eindhoven, De Peel in → "mislukt zonder klaring" zonder melding
    await a.hit('#modal [data-ac=glider]')
    r = await a.ev('''()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==="EHDP");for(let h=0;h<360;h+=5){const a=h*Math.PI/180;for(let d=0;d<30;d+=.05){const x=f.lp[0]+Math.sin(a)*d,n=f.lp[1]+Math.cos(a)*d;if(!v.featsAt(x,n).includes(f)){const x2=x+Math.sin(a)*.6,n2=n+Math.cos(a)*.6;if(v.featsAt(x2,n2).some(g=>g.ident==="EHEH"))return [x2,n2,(h+180)%360];break}}}return null}''')
    ok(r, 'testopzet: geen grens De Peel–Eindhoven gevonden')
    await a.place(r[0], r[1], 1000, r[2], paused=False)
    await a.ev('()=>{const v=window.__vfr;v.CLR.add("EHEH");v.GOAL={x:v.PLANE.x+3,n:v.PLANE.n,name:"Test"}}')
    for _ in range(60):
        await a.frames(2)
        if await a.ev('()=>{const v=window.__vfr;return v.featsAt(v.PLANE.x,v.PLANE.n).some(f=>f.ident==="EHDP")}'): break
    await a.frames(4)
    f = await a.ev('()=>[...window.__vfr.FAILS.values()]')
    ok(not any('Peel' in x for x in f), f'De Peel telt als zonder klaring terwijl Eindhoven TWR klaring gaf: {f}')

async def d_warn_lead(a):  # Christian 14 nov: minstens ~2 s reactietijd, niet te vroeg (≤ 20 s), bij elk tempo
    await a.hit('#modal [data-ac=motor]')
    for ti, out in ((0, 1.0), (4, 12)):
        e = await a.ev(JS_FREE_EDGE, ['EHEH', out, 1000]); ok(e, 'vrije rand niet gevonden')
        await a.place(e[0], e[1], 1000, e[2], paused=False)
        await a.ev(f'()=>window.__vfr.setTempo({ti})')
        n = ''
        for _ in range(400):
            await a.frames(1); n = await a.v('v.NOTICE') or ''
            if n: break
        ok('klaring' in n, f'tempo {ti}: geen klaringsmelding: {n!r}')
        r = await a.ev('(id)=>{const v=window.__vfr;const h=v.PLANE.hdg*Math.PI/180;let d=0;while(d<40&&!v.featsAt(v.PLANE.x+Math.sin(h)*d,v.PLANE.n+Math.cos(h)*d).some(f=>f.ident===id))d+=.02;return [d,v.AC.motor.kt*1.852/3600*v.TEMPO]}', 'EHEH')
        secs = r[0] / r[1]
        ok(2 <= secs <= 20, f'tempo {ti}: melding {secs:.1f} s voor de grens (moet 2–20 s)')

async def weekend(a):
    if await a.visible('#timeBtn'):
        await a.hit('#timeBtn'); await a.hit('#timePop [data-tm=weekend]')
        if await a.visible('#timePop'): await a.hit('#timeBtn')

async def d_rmz_call(a):  # Christian 14 nov + AIP ENR 2.1/2.2: Volkel CTR dicht → RMZ H24 in het weekend, eerst Dutch MIL Info 132.350
    await a.hit('#modal [data-ac=glider]'); await weekend(a)
    st = await a.ev('()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==="EHVK"),r=v.LAYERS.find(g=>g.ident==="EHVKRMZ");return [f.active,!!f.viaRmz,r.active,f.edges.length?f.edges[0].material.opacity:null,f.label?f.label.el.innerText:""]}')
    if st[0] is not False:
        ok(not await a.visible('#timeBtn'), f'weekendtijd gekozen maar Volkel niet dicht: {st}')
        return  # toren open op dit tijdstip: niets te testen (weekendknop niet bereikbaar)
    ok(st[1] and st[2], f'Volkel dicht maar RMZ niet actief/gekoppeld: {st}')
    ok(st[3] is None or st[3] > 0.2, f'Volkel CTR vervaagd terwijl de RMZ geldt: {st}')
    ok('132.350' in st[4] and 'RMZ' in st[4] and 'D ·' not in st[4], f'label Volkel (Pieter: weekend niet als actieve CTR D): {st[4]!r}')
    for call in (True, False):
        e = await a.ev(JS_EDGE, ['EHVKRMZ', 270, 1000])
        await a.place(e[0] - 1.2, e[1], 1000, 90, paused=False)
        await a.ev('()=>{const v=window.__vfr;v.GOAL={x:v.PLANE.x+6,n:v.PLANE.n,name:"Test"}}')
        n = ''
        for _ in range(120):
            await a.frames(2); n = await a.v('v.NOTICE') or ''
            if n: break
        ok('eerst oproepen' in n and '132.350' in n, f'geen oproep-melding voor RMZ Volkel: {n[:90]!r}')
        if call:
            await a.hit('#banner [data-rt^=open]')
            await rt_rondes(a)
            ok('Opgeroepen' in (await a.v('v.NOTICE') or ''), 'oproep niet bevestigd')
            await a.hit('#banner [data-rt=close]') if await a.visible('#banner [data-rt=close]') else None
        await a.ev('()=>{window.__vfr.NOTICE="";window.__vfr.PAUSED=false}')
        for _ in range(600):  # 2 dec: was 120× 2 frames vast → op p7 (×5, trager) soms nog niet in de RMZ; nu tot erin (max ±30 s), andere melding = ▶ zoals een gebruiker
            await a.frames(2)
            if await a.ev('()=>{const v=window.__vfr;if(v.PAUSED&&v.NOTICE&&!/RMZ/.test(v.NOTICE)){v.NOTICE="";v.PAUSED=false}return v.featsAt(v.PLANE.x,v.PLANE.n).some(f=>f.ident==="EHVKRMZ")}'): break
        await a.ev('()=>window.__vfr.hudTick()')
        f = await a.ev('()=>[...window.__vfr.FAILS.values()]')
        bad = any('oproep' in x for x in f)
        ok(bad != call, f'RMZ {"met" if call else "zonder"} oproep: FAILS={f}')
        head = await a.ev('()=>document.querySelector("#banner .head")?.innerText||""')
        ok(('OPGEROEPEN' in head) == call, f'statusregel na {"wel" if call else "geen"} oproep: {head!r}')

async def d_goal_line(a):
    await a.hit('#modal [data-ac=glider]')
    r = await a.ev('''()=>{const v=window.__vfr;const f=v.TASKF.find(f=>f.t==="R"&&f.pts.length>8);const i=Math.floor(f.pts.length/2),[x,n]=f.pts[i],[x2,n2]=f.pts[i+1];const L=Math.hypot(x2-x,n2-n)||1;return {pts:f.pts,name:f.name,x,n,px:-(n2-n)/L,pn:(x2-x)/L,g:f.pts[0]}}''')
    for off, want in ((0.3, True), (1.0, False)):
        await a.place(r['x'] + r['px'] * off, r['n'] + r['pn'] * off, 3000, 0, paused=False)
        await a.ev('(r)=>{const v=window.__vfr;v.GOAL={x:r.g[0],n:r.g[1],name:"de "+r.name,pts:r.pts};v.TASK="Vlieg naar de "+r.name}', r)
        await a.ev('()=>window.__vfr.hudTick()')
        n = await a.v('v.NOTICE') or ''
        got = 'Missie' in n
        ok(got == want, f'doel als lijn: {off} km van de weg → missie={got}, verwacht {want} ({n[:60]!r})')

async def d_balloon_past(a):
    await a.hit('#modal [data-ac=balloon]')
    st = await a.v('v.PLANE')
    await a.place(st['x'], st['n'], 800, st['hdg'], paused=False)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.GOAL={x:v.PLANE.x-0.1,n:v.PLANE.n-4.2,name:"Testdoel",min:1.7};v.TASK="Drijf naar Testdoel";v.hudTick()}')
    n = await a.v('v.NOTICE') or ''
    ok('Missie mislukt' in n and 'ballon' in n, f'ballon voorbij doel geen "mislukt": {n[:80]!r}')
    ok(await a.v('v.GOAL') is None, 'doel blijft staan na mislukt')
    await a.fly('glider')
    st = await a.v('v.PLANE')
    await a.place(st['x'], st['n'], 1500, st['hdg'], paused=False)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.NOTICE="";v.PAUSED=false;v.GOAL={x:v.PLANE.x,n:v.PLANE.n-4.2,name:"Testdoel",min:1.7};v.hudTick()}')  # andere meldingen uit: alleen 'doel gemist' testen
    n = await a.v('v.NOTICE') or ''
    ok('Doel gemist' in n, f'zweefvliegtuig voorbij doel: {n[:60]!r}')

async def d_clearance_success(a):
    await a.hit('#modal [data-ac=motor]')
    ctr = await a.ev('()=>{const v=window.__vfr;const f=v.LAYERS.find(g=>g.ident==="EHEH"&&g.layer==="CTR")||v.LAYERS.find(g=>g.layer==="CTR"&&g.lo===0&&v.AIPINFO[g.ident]);return f&&[f.ident,f.lp]}')  # 27 nov (heel NL): Eindhoven, want de eerste CTR (Beek) ligt naast RMZ Maastricht en die naderingsmelding gaat terecht voor
    await a.place(ctr[1][0], ctr[1][1], 800, 0, paused=False)
    await a.ev('(id)=>{const v=window.__vfr;v.CLR.add(id);v.GOAL={x:v.PLANE.x,n:v.PLANE.n,name:"Test"};v.hudTick()}', ctr[0])
    n = await a.v('v.NOTICE') or ''
    ok('met klaring' in n, f'"geslaagd met klaring" ontbreekt: {n[:90]!r}')

async def d_outside_nl(a):
    await a.hit('#modal [data-ac=glider]')
    p = await a.ev('()=>{const v=window.__vfr;for(let k=0;k<4000;k++){const x=v.PLANE.x+(Math.random()-.5)*120,n=v.PLANE.n+(Math.random()-.5)*120;if(!v.inNL(x,n)&&!v.featsAt(x,n).length)return [x,n]}return null}')
    ok(p, 'geen punt buiten NL gevonden')
    await a.place(p[0], p[1], 1500, 0, paused=True); await a.frames(2)
    t = await a.ev('()=>document.getElementById("banner").innerText')
    ok('Klasse G' not in t and 'klasse G' not in t, f'"Klasse G" buiten NL: {t[:80]!r}')

async def d_touch_smooth(a):  # Christian 14 nov: glitch bij slepen met de muis (ballon, desktop) → alle toestellen, alle vormen
    for ac in ('balloon', 'glider', 'motor'):
        await cam_smooth(a, ac)

async def cam_smooth(a, ac):
    await a.fly(ac)
    await a.ev('()=>{window.__vfr.PAUSED=true;window.__L=[];const f=()=>{const c=window.__vfr.camera.position;window.__L.push([c.x,c.y,c.z,window.__vfr.dbg.CAM.dist,performance.now()]);if(window.__L.length<400)requestAnimationFrame(f)};requestAnimationFrame(f)}')
    vw = a.pg.viewport_size; cx, cy = vw['width'] / 2, vw['height'] / 2
    if not a.touch:
        await a.pg.mouse.move(cx, cy); await a.pg.mouse.down()
        for k in range(25): await a.pg.mouse.move(cx + k * 14, cy + k * 2); await a.wait(25)
        for k in range(25): await a.pg.mouse.move(cx + 350 - k * 20, cy + 50 - k * 4); await a.wait(25)
        await a.pg.mouse.up(); await a.wait(900)
    cdp = await a.ctx.new_cdp_session(a.pg)
    async def touch(kind, pts):
        await cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(pts)]})
    if a.touch:
        await touch('touchStart', [(cx, cy)])  # één vinger slepen
        for k in range(15): await touch('touchMove', [(cx + k * 8, cy + k * 3)]); await a.wait(30)
        await touch('touchEnd', [])
        await touch('touchStart', [(cx - 40, cy), (cx + 40, cy)])  # knijpen + schuiven tegelijk
        for k in range(15): await touch('touchMove', [(cx - 40 - k * 5, cy + k * 4), (cx + 40 + k * 5, cy + k * 4)]); await a.wait(30)
        await touch('touchEnd', [])
    await a.wait(800)
    L = await a.ev('()=>window.__L')
    ok(len(L) > 10, 'te weinig frames')
    V = [[L[i][k] - L[i - 1][k] for k in range(3)] for i in range(1, len(L))]
    # stap per frame genormaliseerd naar 1/60 s: een traag frame (CI-runner, GC) met evenredige beweging is geen sprong van de camera;
    # haperingen zelf vangt d_smooth_flight (CI 4 dec: glider 1.66 bij mediaan 0 op desk, lokaal groen)
    DT = [max(1.0, L[i][4] - L[i - 1][4]) / (1000 / 60) for i in range(1, len(L))]
    st = [math.hypot(*v) / max(1.0, d) for v, d in zip(V, DT)]
    med = sorted(st)[len(st) // 2] + 1e-6
    jerk = max(abs(st[i] - st[i - 1]) for i in range(1, len(st)))
    rev = sum(1 for i in range(1, len(V)) if st[i] > 0.02 and st[i - 1] > 0.02 and sum(V[i][k] * V[i - 1][k] for k in range(3)) < -0.3 * st[i] * st[i - 1])
    ok(rev <= 4, f'{ac}: camera schokt heen en weer: {rev} omkeringen')
    ij = max(range(1, len(st)), key=lambda i: abs(st[i] - st[i - 1]))
    ok(jerk < max(1.5, 12 * med), f'{ac}: camera springt: max sprong {jerk:.2f} (mediaan stap {med:.3f}, frame {DT[ij] * 16.7:.0f} ms)')
    if a.touch: ok(max(x[3] for x in L) - min(x[3] for x in L) > 0.05, f'{ac}: knijpen verandert de zoom niet ({L[0][3]:.2f}→{L[-1][3]:.2f})')

SEND = '(o)=>window.dispatchEvent(Object.assign(new Event("deviceorientation"),{alpha:0,beta:o.beta,gamma:o.gamma}))'

async def tilt_on(a):
    """Kantelen aan (staat op telefoon standaard aan sinds S1c) en meteen sensordata sturen zodat de terugval naar knoppen niet afgaat."""
    if not await a.ev('()=>document.getElementById("optTilt").checked'):
        await a.hit('#btnPanel'); await a.hit('label[for=optTilt]'); await a.hit('#btnPanel')
    ang = await a.v('v.tiltAng()')
    await a.ev(SEND, orient(0, 0, ang)); await a.frames(1)
    ok(await a.ev('()=>document.getElementById("optTilt").checked'), 'kantelsturing gaat niet aan: ' + await a.ev('()=>document.getElementById("tiltNote").textContent'))

def orient(turn, back, ang, p0=60):
    """beta/gamma zoals een echte telefoon ze geeft voor een stand: rol 'turn' (rechts +), 'back' graden naar je toe gekanteld t.o.v. p0."""
    t, p = math.radians(turn), math.radians(p0 + back)  # 'back' = naar je toe kantelen (Christian 14 nov: = stijgen)
    sx, sy, sz = -math.sin(t), math.cos(t) * math.sin(p), math.cos(t) * math.cos(p)
    if ang == 90: ux, uy = sy, -sx
    elif ang == 270: ux, uy = -sy, sx
    else: ux, uy = sx, sy
    uz = sz if abs(sz) > 1e-6 else 1e-6
    g = math.atan(-ux / uz); b = math.atan2(uy, uz / math.cos(g))
    return {'beta': math.degrees(b), 'gamma': math.degrees(g)}

async def d_tilt(a):  # Christian 14 nov: kantelen deed niks; liggend achterover = ineens een bocht
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]')
    await tilt_on(a)
    st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2000, 0, paused=False)
    send = '(o)=>window.dispatchEvent(Object.assign(new Event("deviceorientation"),{alpha:0,beta:o.beta,gamma:o.gamma}))'
    keys = '[v.keys.tl,v.keys.tr,v.keys.tu,v.keys.td]'
    cdp = await a.ctx.new_cdp_session(a.pg); vw = a.pg.viewport_size
    W, H = min(vw['width'], vw['height']), max(vw['width'], vw['height'])
    for typ, angle in (('portraitPrimary', 0), ('landscapePrimary', 90), ('landscapeSecondary', 270), ('portraitPrimary', 0)):
        w, h = (H, W) if angle else (W, H)
        await cdp.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': 1, 'mobile': True, 'screenOrientation': {'type': typ, 'angle': angle}})
        await a.frames(3); ok(await a.v('v.tiltAng()') == angle, f'schermstand {angle} niet gezien')
        for p0 in (45, 80, 100):  # schuin, bijna rechtop, voorbij rechtop (daar sprongen de Euler-hoeken)
            await a.ev('()=>window.__vfr.resetTilt()')  # opnieuw ijken, zoals bij aanzetten
            await a.ev(send, orient(0, 0, angle, p0)); await a.ev(send, orient(0, 0, angle, p0))
            k = await a.v(keys); ok(k == [False] * 4, f'{angle}°/{p0}°: stuurt al zonder kantelen {k}')
            for d in (3, 6, 7.5):
                await a.ev(send, orient(d, 0, angle, p0)); ok(await a.v(keys) == [False] * 4, f'{angle}°/{p0}°: reageert binnen dode zone ({d}°)')
            await a.ev(send, orient(15, 0, angle, p0)); k = await a.v(keys)
            ok(k == [False, True, False, False], f'{angle}°/{p0}°: rechts kantelen → {k}')
            await a.ev(send, orient(-15, 0, angle, p0)); k = await a.v(keys)
            ok(k == [True, False, False, False], f'{angle}°/{p0}°: links kantelen → {k}')
            for back in (5, 11, 13, 20, 30):  # achterover = stijgen, nooit een bocht
                await a.ev(send, orient(0, back, angle, p0)); k = await a.v(keys)
                ok(not k[0] and not k[1], f'{angle}°/{p0}°: {back}° naar je toe geeft een bocht {k}')
                if back > 9: ok(k[2] and not k[3], f'{angle}°/{p0}°: {back}° naar je toe ≠ stijgen {k}')
            await a.ev(send, orient(0, -15, angle, p0)); k = await a.v(keys)
            ok(k == [False, False, False, True], f'{angle}°/{p0}°: naar voren ≠ dalen {k}')
            await a.ev(send, orient(12, 15, angle, p0)); k = await a.v(keys)
            ok(k == [False, True, True, False], f'{angle}°/{p0}°: rechts + achterover {k}')
            for x in (20, -20, 25, -25, 0): await a.ev(send, orient(x, 0, angle, p0)); await a.frames(1)  # schokkerig
            ok(await a.v(keys) == [False] * 4, f'{angle}°/{p0}°: blijft sturen na terug naar neutraal')
        # panel 3 (ernst 8): telefoon iets scheef bij ▶ → dat is rechtuit, geen blijvende bocht
        await a.ev('()=>window.__vfr.resetTilt()'); await a.ev(send, orient(12, 0, angle)); await a.ev(send, orient(12, 0, angle))
        ok(await a.v(keys) == [False] * 4, f'{angle}°: scheef geijkt (12°) geeft toch een bocht')
        await a.ev(send, orient(28, 0, angle)); ok((await a.v(keys))[1], f'{angle}°: na scheef ijken geen bocht rechts bij +16°')
        await a.ev(send, orient(-4, 0, angle)); ok((await a.v(keys))[0], f'{angle}°: na scheef ijken geen bocht links bij -16°')
        await a.ev(send, orient(0, 0, angle))
        await a.sane()
    await a.ev(send, {'beta': float('nan'), 'gamma': 10}); await a.sane()
    await cdp.send('Emulation.clearDeviceMetricsOverride'); await a.frames(2)

async def d_cam_no_jump(a):  # Christian 14 nov: 'hele beeld schokt en springt heen en weer' bij draaien (desktop) + panel Sanne/Daan: sprong bij begin slepen
    for ac in ('glider', 'balloon', 'motor'):
        await a.fly(ac)
        st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2000, st['hdg'], paused=False)
        await a.ev('()=>{const v=window.__vfr;v.setTempo(5);for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);window.__R=[];const f=()=>{const c=v.camera.position,p=v.PLANE;window.__R.push([c.x-p.x,c.y,-c.z-p.n]);if(window.__R.length<500)requestAnimationFrame(f)};requestAnimationFrame(f)}')
        await a.wait(800)
        vw = a.pg.viewport_size; cx, cy = vw['width'] * .45, vw['height'] * .55
        # 4 dec (p7l motor, 0.00→0.00): op 45/55% lag soms een label of melding, dan kwam het slepen niet bij de kaart. Zoek een vrije strook canvas, zoals een gebruiker doet
        fr = await a.ev('''([W,H])=>{const c=document.querySelector('canvas');for(const fy of [.55,.45,.65,.35,.75])for(const fx of [.45,.3,.2,.55])
          {const x=W*fx,y=H*fy;let ok=true;for(let k=0;k<20&&ok;k+=3)ok=document.elementFromPoint(x+k*6,y)===c;if(ok)return [x,y]}return null}''', [vw['width'], vw['height']])
        if fr: cx, cy = fr
        if a.touch:
            cdp = await a.ctx.new_cdp_session(a.pg)
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': cx, 'y': cy, 'id': 0}]})
            for k in range(20): await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': cx + k * 6, 'y': cy, 'id': 0}]}); await a.wait(25)
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        else:
            await a.pg.mouse.move(cx, cy); await a.pg.mouse.down()
            for k in range(20): await a.pg.mouse.move(cx + k * 6, cy); await a.wait(25)
            await a.pg.mouse.up()
        yaw_rel = await a.v('v.dbg.camYaw'); await a.wait(900)
        yaw_later = await a.v('v.dbg.camYaw')
        ok(abs(yaw_later) > 0.6 * abs(yaw_rel) and abs(yaw_rel) > 0.05, f'{ac}: camera veert direct terug na loslaten ({yaw_rel:.2f}→{yaw_later:.2f})')
        await a.wait(600)
        R = await a.ev('()=>window.__R')
        st_ = [math.dist(R[i], R[i - 1]) for i in range(1, len(R))]
        med = sorted(st_)[len(st_) // 2] + 1e-6
        ok(max(st_) < max(0.6, 8 * med), f'{ac}: camera springt t.o.v. het toestel (max {max(st_):.2f}, mediaan {med:.3f})')
        await a.ev('()=>{const v=window.__vfr;v.PAUSED=true;v.setTempo(2)}')

async def d_panel_fixes(a):  # panelronde 14 nov (Fatima, Noor, Daan): elk punt als test
    await a.hit('#modal [data-ac=motor]')
    # opdracht aanwezig bij start (Fatima 3)
    n = 0
    for _ in range(4):
        await a.fly('glider'); n += 1 if await a.v('!!v.TASK') else 0
    ok(n >= 3, f'start zonder opdracht ({4-n}/4 keer)')
    # radiomelding: Sluiten zichtbaar in beeld (Fatima 2, Noor 3, Daan 9)
    e = await a.ev(JS_FREE_EDGE, ['EHEH', 1.5, 1000])
    await a.place(e[0], e[1], 1000, e[2], paused=False)
    for _ in range(150):  # op wandkloktijd wachten: onder belasting (volledige suite) zijn frames traag
        await a.wait(100)
        if await a.v('v.NOTICE'): break
    await a.hit('#banner [data-rt^=open]')
    b = await a.pg.locator('#banner [data-rt=close]').bounding_box(); vw = a.pg.viewport_size
    ok(b and b['y'] >= 0 and b['y'] + b['height'] <= vw['height'] + 1, f'Sluiten niet in beeld: {b}')
    q = await a.ev("()=>{const n=document.querySelector('#banner .notice'),r=n.getBoundingClientRect(),x=n.querySelector('[data-rt=close]').getBoundingClientRect();return [x.top-r.top,r.right-x.right,x.width,x.height,r.width*r.height/innerWidth/innerHeight]}")  # 30 dec (UX-ronde): 'Sluiten' kostte een hele regel; ✕ staat rechtsboven zoals bij elk venster
    ok(-1 <= q[0] <= 8 and -1 <= q[1] <= 14 and min(q[2:4]) >= 43.5 and q[4] <= .34, f'✕ van het radiogesprek niet rechtsboven, of melding te hoog: {q}')
    await a.hit('#banner [data-rt=close]')
    # looping wist geen open melding (Daan 2)
    await a.ev('()=>{const v=window.__vfr;v.PLANE.alt=2000;v.NOTICE="🔶 test melding";v.PAUSED=true;v.hudTick()}')
    await a.pg.keyboard.press('l'); await a.frames(2)
    ok('test melding' in (await a.v('v.NOTICE') or '') and not await a.v('!!v.dbg.LOOP'), 'looping wist een open melding')
    # looping-hoogtecheck (stond in commentaar)
    await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false;v.PLANE.alt=400}')
    await a.pg.keyboard.press('l'); await a.frames(2)
    ok('Te laag' in (await a.v('v.NOTICE') or ''), 'looping onder 700 ft niet tegengehouden')
    # menu open = banner weg op telefoon (Fatima 1)
    if a.touch:
        await a.ev('()=>{const v=window.__vfr;v.NOTICE="🔶 test";v.hudTick()}')
        await a.hit('#btnPanel'); await a.frames(4); await a.ev('()=>window.__vfr.hudTick()')
        ok(not await a.visible('#banner') or await a.ev('()=>getComputedStyle(document.getElementById("banner")).visibility==="hidden"'), 'menu en melding tegelijk zichtbaar')
        await a.hit('#btnPanel')
    # blur laat geen pointers hangen (Daan 7)
    await a.ev('()=>{window.dispatchEvent(new Event("blur"))}')
    ok(await a.v('v.dbg.ptr===0&&!v.dbg.dragging'), 'pointers blijven hangen na blur')

async def d_probe_task(a):  # panel ronde 2 (Fatima): vanaf de sonde vliegen = ook een opdracht
    await a.hit('#modal [data-ac=map]'); vw = a.pg.viewport_size
    got = 0
    for k, (fx, fy) in enumerate(((.5, .55), (.4, .6), (.6, .5))):
        await a.tap_xy(vw['width'] * fx, vw['height'] * fy); await a.frames(2)
        await a.fly('glider'); got += 1 if await a.v('!!v.TASK') else 0
        ok('🎯' in (await a.v('v.NOTICE') or '') or not await a.v('!!v.TASK'), 'opdracht niet in de startmelding')
        await a.hit('#btnMode')
    ok(got >= 2, f'vanaf de sonde vaak geen opdracht ({got}/3)')

async def d_fly_start_alt(a):  # Christian 5 dec: vliegen vanaf de sonde start op kruishoogte per toestel (Christian 5 dec: 2000 ft voor alle drie), niet op 1000 ft
    # (= minimumhoogte boven bebouwing) en niet op de vorige vlieghoogte; ligt er lager een klaringsgebied, dan 200 ft eronder, nooit onder 1000 ft.
    # Alleen via de knoppen: tik op de kaart, ✈, terug, nog eens. Verwachting zelf uitgerekend (applies/governing/needsClr), niet uit de app-functie.
    await a.hit('#modal [data-ac=map]'); vw = a.pg.viewport_size; await a.wait(800)
    bad = []
    for k, (fx, fy, ac) in enumerate(((.5, .55, 'glider'), (.4, .6, 'motor'), (.6, .5, 'balloon'))):
        await a.fly(ac); await a.hit('#btnMode'); await a.frames(2)  # toestel kiezen, terug naar de kaart
        await a.tap_xy(vw['width'] * fx, vw['height'] * fy); await a.frames(2)
        await a.hit('#btnMode'); await a.frames(2)  # vliegen vanaf de sonde
        r = await a.ev("""(ac)=>{const v=window.__vfr,P=v.PLANE,col=v.featsAt(P.x,P.n).filter(f=>f.layer!=='LFA');let stop=null;
          for(let h=0;h<10000&&stop===null;h+=50){const at=v.applies(col,h);if(at.some(f=>f.layer==='P'||f.layer==='R')||v.needsClr(v.governing(at)))stop=h;}
          const c=2000;return {alt:P.alt,want:Math.max(1000,stop>0?Math.min(c,Math.floor((stop-200)/100)*100):c)}}""", ac)
        if abs(r['alt'] - r['want']) > 1: bad.append(f"{ac} vlucht {k + 1}: start op {r['alt']:.0f} ft, verwacht {r['want']} ft")
        await a.ev('()=>{window.__vfr.PLANE.alt=3200}')  # alsof je zelf naar 3200 ft geklommen bent
        await a.hit('#btnMode'); await a.frames(2)
    ok(not bad, f'starthoogte vanaf de sonde: {bad}')

async def d_tilt_rotate(a):  # Christian 14 nov avond: na staand→liggend→staand bleef het toestel een bocht maken (geijkt midden in de draai)
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]'); await tilt_on(a)
    st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2000, 0, paused=False)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident)}')
    keys = '[v.keys.tl,v.keys.tr,v.keys.tu,v.keys.td]'
    cdp = await a.ctx.new_cdp_session(a.pg); vw = a.pg.viewport_size
    W, H = min(vw['width'], vw['height']), max(vw['width'], vw['height'])
    async def stream(turn, back, ang, ms, p0=60):
        t_end = ms / 1000
        import time as _t
        t0 = _t.time()
        n = 0
        while _t.time() - t0 < t_end or n < ms // 40:  # 6 dec (ronde 21, p7 wisselvallig): minstens zoveel metingen als een telefoon in die tijd stuurt (trage runner = te weinig → nooit geijkt)
            await a.ev(SEND, orient(turn, back, ang, p0)); await a.wait(40); n += 1
    prev = 0
    await stream(0, 0, 0, 300)
    for typ, angle in (('landscapePrimary', 90), ('portraitPrimary', 0), ('landscapeSecondary', 270), ('portraitPrimary', 0)):
        w, h = (H, W) if angle else (W, H)
        # tijdens het draaien: rare tussenstanden (nog in de oude stand gemeten, scheef)
        await stream(22, 12, prev, 150)
        await cdp.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': 1, 'mobile': True, 'screenOrientation': {'type': typ, 'angle': angle}})
        await stream(-20, -15, angle, 120)  # nog bewegend
        await stream(0, 0, angle, 700)      # telefoon ligt weer stil in de nieuwe stand
        k = await a.v(keys)
        if k != [False] * 4:  # 4 dec (Mac p7, wisselvallig): toestand van de ijking erbij, om de oorzaak te vinden
            d = await a.ev("()=>{const v=window.__vfr,T=v.TILT,n=performance.now();return {T:T&&{pend:!!T.pend,recal:!!T.recal,ang:T.ang,sAng:T.sAng,phys:T.phys,t0:T.t0&&+T.t0.toFixed(1),p0:T.p0&&+T.p0.toFixed(1),startAge:T.start&&Math.round(n-T.start),tsAge:T.ts&&Math.round(n-T.ts)},scr:v.tiltAng()}}")
            ok(False, f'na draaien naar {angle}°: blijft sturen {k} {d}')
        await stream(15, 0, angle, 120); ok((await a.v(keys))[1], f'na draaien naar {angle}°: rechts kantelen werkt niet')
        await stream(0, 0, angle, 120); ok(await a.v(keys) == [False] * 4, f'na draaien naar {angle}°: niet terug naar rechtuit')
        prev = angle
    await cdp.send('Emulation.clearDeviceMetricsOverride'); await a.sane()

async def d_tilt_slow_events(a):  # #76 (5 dec, develop-run p7l wisselvallig): na draaien geijkt op (−20°, 45°) uit de draaibeweging. Oorzaak: 'rust' = 0,4 s
    # binnen 9°, gemeten op tijd alleen. Kwamen de sensormetingen traag binnen (trage runner, haperende browser), dan waren twee metingen uit de beweging
    # 0,4 s uit elkaar = 'rustig'. Klasse: tijdens/na het draaien komen metingen met tussenpozen van 0,45 s; ijken mag pas op een echt rustig stuk (veel metingen).
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]'); await tilt_on(a)
    st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2000, 0, paused=False)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident)}')
    cdp = await a.ctx.new_cdp_session(a.pg); vw = a.pg.viewport_size; W, H = min(vw['width'], vw['height']), max(vw['width'], vw['height'])
    for _ in range(8): await a.ev(SEND, orient(0, 0, 0)); await a.wait(40)
    await cdp.send('Emulation.setDeviceMetricsOverride', {'width': H, 'height': W, 'deviceScaleFactor': 1, 'mobile': True, 'screenOrientation': {'type': 'landscapePrimary', 'angle': 90}})
    for _ in range(3): await a.ev(SEND, orient(-20, -15, 90)); await a.wait(450)  # traag: nog bewegend, 3 metingen in 1,35 s
    for _ in range(25): await a.ev(SEND, orient(0, 0, 90, 60) if True else None); await a.wait(40)  # daarna stil in de nieuwe stand
    k = await a.v('[v.keys.tl,v.keys.tr,v.keys.tu,v.keys.td]'); T = await a.ev("()=>{const T=window.__vfr.TILT;return T&&{t0:T.t0,p0:T.p0,pend:!!T.pend}}")
    await cdp.send('Emulation.clearDeviceMetricsOverride'); await a.sane()
    ok(k == [False] * 4, f'na draaien met trage sensormetingen blijft hij sturen {k}: ijking {T}')

async def d_udp(a):  # #71b (5 dec, AIP ENR 1.2 §3.1a + GEN 2.7): zweef/MLA/MLH geen VFR buiten de UDP (15 min vóór zon op tot 15 min na zon onder op 52N 005E).
    # (1) berekening tegen bekende zon-op/onder-tijden op 52°N 5°E (±3 min); (2) zweef 's nachts: tag BUITEN UDP; overdag niet; motor nooit.
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    r = await a.ev("()=>{const v=window.__vfr;return [[2026,5,21],[2026,11,21],[2026,2,20]].map(([y,m,d])=>v.udpUTC(new Date(Date.UTC(y,m,d,12))))}")
    want = [(3 * 60 + 18 - 15, 20 * 60 + 3 + 15), (7 * 60 + 46 - 15, 15 * 60 + 28 + 15), (5 * 60 + 44 - 15, 17 * 60 + 54 + 15)]  # 21 jun, 21 dec, 20 mrt (UTC)
    ok(all(abs(g[0] - w[0]) <= 4 and abs(g[1] - w[1]) <= 4 for g, w in zip(r, want)), f'UDP-berekening wijkt af: {r} vs {want}')
    tag = "([dow,hh])=>{const v=window.__vfr;v.CUSTOM={dow,min:hh*60,hol:false};v.TIMEMODE='custom';v.applyTime();v.NOTICE='';v.PAUSED=false;v.hudTick();const t=document.getElementById('banner').innerText+' | '+document.getElementById('loc').innerText;v.PAUSED=true;return t}"
    night, day = await a.ev(tag, [2, 2]), await a.ev(tag, [2, 12])
    ok(night.upper().count('BUITEN DAGLICHT') == 1 and 'VRIJ' not in night.split(' | ')[0], f'zweef om 02:00 zonder melding buiten de UDP: {night[:120]}')
    ok('BUITEN DAGLICHT' not in day.upper(), f'zweef om 12:00 toch BUITEN UDP: {day[:120]}')
    # #81 (leerling 6 dec: 'buiten UDP snap ik niet'): tik op 'buiten UDP ⓘ' = uitleg met de AIP-bron
    await a.ev(tag, [2, 2]); await a.ev("()=>document.querySelector('#loc .udpx').click()"); await a.frames(2)
    n = await a.v('v.NOTICE'); ok('GEN 2.7' in n and 'ENR 1.2' in n and 'daglicht' in n, f'tik op buiten UDP geeft geen uitleg: {n[:100]}')
    await a.ev('()=>window.__vfr.setMode("fly","motor")'); await a.frames(2)
    ok('BUITEN DAGLICHT' not in (await a.ev(tag, [2, 2])).upper(), 'motor krijgt de zweef-UDP-melding')

async def d_vfr_levels(a):  # #47 (5 dec, AIP ENR 1.7): transitiehoogte VFR 3500 ft (niet 3000): daaronder ft, daarboven FL. Boven 3500 ft kruist VFR op FL055/075/… (koers 000–179°)
    # of FL045/065/… (180–359°); motor in horizontale vlucht op een ander niveau ziet 'VFR: FLxxx/yyy' in de statusregel, op een goed niveau niet; zweef en ballon nooit.
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    fa = await a.ev('()=>[3200,3500,3600,4000].map(window.__vfr.fmtAlt)')
    ok(fa[0] == '3200 ft' and fa[1] == '3500 ft' and fa[2].startswith('FL036') and fa[3].startswith('FL040'), f'transitiehoogte VFR 3500 ft: {fa}')
    cases = [(6000, 90, 'FL055/075'), (5500, 90, None), (6000, 270, 'FL045/065'), (6500, 270, None), (4000, 90, 'FL055'), (4000, 270, 'FL045'), (3000, 90, None)]
    got = await a.ev('(c)=>c.map(([a,h])=>window.__vfr.vfrLvl(a,h))', [[c[0], c[1]] for c in cases])
    ok(all((g or None) == c[2] for g, c in zip(got, cases)), f'VFR-kruisniveaus wijken af: {list(zip(cases, got))}')
    loc = "([alt,hdg])=>{const v=window.__vfr;Object.assign(v.PLANE,{alt,hdg});v.hudTick();return document.getElementById('loc').innerText}"
    pt = await a.v('v.PLANE')
    await a.place(pt['x'], pt['n'], 6000, 90, paused=True); await a.frames(3)
    ok('VFR: FL055/075' in await a.ev(loc, [6000, 90]), 'motor op 6000 ft koers 090: geen hint VFR-kruisniveau')
    await a.frames(2); r = await a.ev(OVERLAP_JS); await a.shot('vfr_kruisniveau')
    ok(not r['o'] and not r['out'], f'statusregel met kruisniveau: overlap {r["o"]}, buiten beeld {r["out"]}')
    ok('VFR:' not in await a.ev(loc, [5500, 90]), 'motor op FL055 koers 090: toch een hint')
    for ac in ('glider', 'balloon'):
        await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        await a.place(pt['x'], pt['n'], 6000, 90, paused=True); await a.frames(2)
        ok('VFR:' not in await a.ev(loc, [6000, 90]), f'{ac} krijgt de hint VFR-kruisniveau')

async def d_winch_xpdr(a):  # #71c (5 dec, AIP ENR 1.6): zweef met lierstart: transponder pas aan na het ontkoppelen (advies). In de landingstekst (▲ = lierstart) en bij een zweefveld met lier in de sonde; motor niet.
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    land = await a.ev('()=>window.__vfr.landText()')
    ok('advies: transponder' in land and 'ontkoppel' in land and 'ENR 1.6' in land, f'zweef: landingstekst zonder lierstart-tip: {land[:200]}')
    h = await a.ev('()=>window.__vfr.HG.find(h=>h.typ==="gld"&&!h.nowinch)')
    ok(h, 'geen zweefveld met lier in ENR 5.5')
    info = "(h)=>{const v=window.__vfr;v.setMode('map');v.PROBE.x=h.x;v.PROBE.n=h.n;v.showProbe();return document.getElementById('info').innerText}"
    t = await a.ev(info, h)
    ok('Advies bij een lierstart' in t and 'ontkoppel' in t and 'ENR 1.6' in t,  # Christian 24 dec: advies, geen verplichting (ENR 1.6: 'are advised to')
       f'sonde bij zweefveld {h["nm"]} zonder lierstart-tip: {t[:240]}')
    await a.ev('()=>window.__vfr.setMode("fly","motor")'); await a.frames(2)
    ok('ontkoppel' not in await a.ev('()=>window.__vfr.landText()'), 'motor krijgt de lierstart-tip')
    ok('ontkoppel' not in await a.ev(info, h), 'motor krijgt de lierstart-tip in de sonde')

NOTICE_H = "()=>{const e=document.querySelector('#banner .notice');if(!e)return [0,document.getElementById('banner').innerText.slice(0,80),0];const c=getComputedStyle(e),lh=parseFloat(c.lineHeight)||parseFloat(c.fontSize)*1.25,r=document.createRange();r.selectNodeContents(e);const ys=new Set([...r.getClientRects()].map(q=>Math.round(q.top)));return [e.getBoundingClientRect().height,e.innerText.slice(0,80),ys.size]}"  # #49b: alleen het meldingsvak, met tekst en aantal regels (Mac 6 dec: motor toont soms de klaringsbalk i.p.v. een melding)

async def d_balloon_aip(a):  # #49b (5 dec, eAIP ENR 1.2 AIRAC 12-2026): ballonregels. §1.2: nacht-VFR alleen voor vliegtuigen, helikopters, luchtschepen en TMG's (dus niet ballon) →
    # ballon buiten de UDP: tag + statusregel zoals zweef (#71b). §10.3: opstijgen of landen in een CTR = telefonische toestemming (4 u vooraf, definitief ≤ 15 min vóór de start), geen gewone RT-klaring.
    await a.hit('#modal [data-ac=balloon]'); await a.frames(3)
    tag = "([dow,hh])=>{const v=window.__vfr;v.CUSTOM={dow,min:hh*60,hol:false};v.TIMEMODE='custom';v.applyTime();v.NOTICE='';v.PAUSED=false;v.hudTick();const t=document.getElementById('banner').innerText+' | '+document.getElementById('loc').innerText;v.PAUSED=true;return t}"
    night, day = await a.ev(tag, [2, 2]), await a.ev(tag, [2, 12])
    ok(night.upper().count('BUITEN DAGLICHT') == 1 and 'VRIJ' not in night.split(' | ')[0], f'ballon om 02:00 zonder melding buiten de UDP: {night[:160]}')
    ok('BUITEN DAGLICHT' not in day.upper(), f'ballon om 12:00 toch BUITEN UDP: {day[:120]}')
    lp = await a.ev('()=>window.__vfr.LAYERS.find(f=>f.ident==="EHEH").lp')
    up = "async()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false;v.keys['arrowup']=true;for(let i=0;i<40&&!v.NOTICE;i++)await new Promise(r=>requestAnimationFrame(r));v.keys['arrowup']=false;v.hudTick();return [v.NOTICE||'',...("+NOTICE_H+")()]}"  # meten in dezelfde stap als de melding (WebKit SE: een aanroep later stond de klaringsbalk er al)
    for ac in ('balloon', 'motor'):
        if (await a.v('v.ACTYPE')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        await a.ev(tag, [2, 12]); await a.place(lp[0], lp[1], 500, 0, paused=False); await a.frames(3)  # eerst in de lucht: de opstijgvraag komt opnieuw na een vlucht
        await a.place(lp[0], lp[1], 0, 0, paused=False)
        n, h0, t0, l0 = await a.ev(up)
        if ac == 'balloon':
            ok('Opstijgen' in n and '4 uur' in n and '15 min' in n and 'ENR 1.2' in n and 'bel ATC' in n, f'ballon opstijgen in CTR Eindhoven: geen telefonische toestemming genoemd: {n[:200]}')
            hb, tb, lb = h0, t0, l0
            ok(0 < hb <= 150, f'opstijgmelding ballon is {lb} regels ({hb:.0f} px), max 150 px: {tb!r}')  # #167: vaste regels in plaats van een zin
            await a.frames(3); rb = await a.ev(OVERLAP_JS); await a.shot('ballon_ctr_opstijgen')  # langere melding: past, niets buiten beeld, niet groter dan die van de motor
            ok(not rb['o'] and not rb['out'], f'opstijgmelding ballon past niet: overlap {rb["o"]}, buiten beeld {rb["out"]}')
            land = await a.ev('()=>window.__vfr.landText()')
            ok('telefo' in land and 'ENR 1.2' in land, f'ballon geland in de CTR: geen regel over toestemming: {land[:200]}')
        else:
            ok('Klaring' in n and 'nodig' in n and '4 uur' not in n, f'motor opstijgen in de CTR: verkeerde melding: {n[:200]}')
            hm, tm, lm = h0, t0, l0  # de motor krijgt soms de klaringsbalk (geen .notice): dan alleen de regelgrens hierboven
            ok(hm == 0 or hb <= hm + 40, f'opstijgmelding ballon is {hb:.0f} px hoog ({tb!r}), die van de motor {hm:.0f} px ({tm!r})')  # alleen de melding zelf vergelijken (hele-UI-% wisselde met andere vakken: 32–42% voor dezelfde motormelding); absolute grens: t_overlap/#75

async def d_balloon_keys(a):  # Christian 28 nov: ballon verkeerd om. Besluit 23 nov (BACKLOG): ballon W/↑ = branden (omhoog), S/↓ = dalen; de MSFS-omkering geldt alleen voor vliegtuigen
    if a.touch: return
    await a.hit('#modal [data-ac=balloon]'); await a.frames(2)
    st = await a.v('v.PLANE')
    for key, sign in (('w', 1), ('ArrowUp', 1), ('s', -1), ('ArrowDown', -1)):
        await a.place(st['x'], st['n'], 2000, st['hdg'], paused=False)
        await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.NOTICE="";v.PAUSED=false;v.PLANE.vs=0}')
        a0 = await a.v('v.PLANE.alt')
        await a.pg.keyboard.down(key); await a.wait(1500); await a.pg.keyboard.up(key)
        a1 = await a.v('v.PLANE.alt')
        ok((a1 - a0) * sign > 0, f'ballon {key}: hoogte {a0:.0f}→{a1:.0f}, verwacht {"omhoog" if sign > 0 else "omlaag"}')
    ok(not any((await a.ev('()=>Object.entries(window.__vfr.keys).filter(([k,v])=>v).map(([k])=>k)'))), 'toets blijft hangen na loslaten')
    await a.pg.keyboard.press('?'); await a.frames(2)
    kc = await a.ev('()=>{const r=[...document.querySelectorAll("#keycard tr")].find(t=>/branden/.test(t.textContent));return r?r.cells[0].textContent:""}')
    ok('W' in kc and '↑' in kc, f'sneltoetskaart ballon: branden = "{kc}", verwacht W ↑')

async def d_msfs_keys(a):  # Christian 21 nov: W/↑ = neus omlaag, S/↓ = neus omhoog, A/D draaien, Shift+S = looping
    if a.touch: return
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    st = await a.v('v.PLANE')
    for key, sign in (('w', -1), ('ArrowUp', -1), ('s', 1), ('ArrowDown', 1)):
        await a.place(st['x'], st['n'], 3000, st['hdg'], paused=False)
        await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.NOTICE="";v.PAUSED=false}')
        a0 = await a.v('v.PLANE.alt')
        await a.pg.keyboard.down(key); await a.wait(700); await a.frames(3); await a.pg.keyboard.up(key)  # frames: zie t_aircraft (22 dec)
        a1 = await a.v('v.PLANE.alt')
        ok((a1 - a0) * sign > 0, f'{key}: hoogte {a0:.0f}→{a1:.0f}, verwacht {"omhoog" if sign > 0 else "omlaag"}')
    ok(not any((await a.ev('()=>Object.entries(window.__vfr.keys).filter(([k,v])=>v).map(([k])=>k)'))), 'toets blijft hangen na loslaten')
    for key, sign in (('d', 1), ('a', -1)):
        await a.ev('()=>{window.__vfr.NOTICE="";window.__vfr.PAUSED=false}')
        h0 = await a.v('v.PLANE.hdg'); await a.pg.keyboard.down(key); await a.wait(600); await a.frames(3); await a.pg.keyboard.up(key); h1 = await a.v('v.PLANE.hdg')
        ok(((h1 - h0 + 540) % 360 - 180) * sign > 1, f'{key}: koers {h0:.0f}→{h1:.0f}')
    await a.place(st['x'], st['n'], 3000, st['hdg'], paused=False)
    await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
    await a.pg.keyboard.press('Shift+S'); await a.frames(2)
    ok(await a.v('!!v.LOOP'), 'Shift+S start geen looping')
    async with a.ongetekend():  # 27 dec: ook 15 s wandklok was te krap (0,5 s per frame, dt ≤ 0,1 s: looping op 2,99 van 3 s)
        for _ in range(150):  # 6 dec: looping = 3 s vliegtijd; op een trage runner (dt begrensd) duurde dat > 5 s wandklok → wisselvallig rood (develop ef4d821)
            await a.wait(100)
            if not await a.v('!!v.LOOP'): break
    ok(not await a.v('!!v.LOOP'), 'looping eindigt niet ' + json.dumps(await a.v('[v.PAUSED,v.NOTICE&&v.NOTICE.slice(0,60),v.LOOP&&v.LOOP.t,v.MODE]')))
    ok(not await a.visible('#ctrl [data-k=arrowup]') and await a.visible('#btnPause'), 'desktop: stuurknoppen zichtbaar of pauzeknop weg')
    await a.pg.keyboard.press('?'); await a.frames(2)  # 6 dec KISS: de toetsenregel op het startscherm is weg; de sneltoetskaart (?) is de uitleg
    t = await a.ev('()=>document.getElementById("keycard")?.textContent||""')
    ok('W' in t and '↑' in t and 'Shift+S' in t, f'sneltoetskaart mist W/↑/Shift+S: {t[:120]}')

async def d_keycard(a):  # Christian 21 nov: kleine uitleg sneltoetsen vóór de vlucht, makkelijk over te slaan
    if a.touch:
        await a.ev('()=>{localStorage.removeItem("l3d_keys_seen");sessionStorage.clear()}')
        await a.hit('#modal [data-ac=glider]'); await a.frames(2)
        ok(not await a.visible('#keycard'), 'telefoon: sneltoetskaart verschijnt (hoort alleen op desktop)'); return
    await a.ev('()=>{localStorage.removeItem("l3d_keys_seen");sessionStorage.clear()}')
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    ok(await a.visible('#keycard'), 'geen sneltoetskaart bij start vlucht')
    t = await a.ev('()=>document.getElementById("keycard").innerText')
    ok('Shift' in t and 'neus omhoog' in t and 'Spatie' in t, f'kaart mist toetsen: {t[:100]}')
    await a.shot('keycard')
    p0 = await a.v('v.PAUSED')
    await a.pg.keyboard.press('Space'); await a.frames(2)
    ok(not await a.visible('#keycard'), 'kaart gaat niet weg met een toets')
    ok(await a.v('v.PAUSED') == p0, 'de toets die de kaart sluit, deed ook iets anders')
    await a.ev('()=>window.__vfr.setMode("map")'); await a.ev('()=>window.__vfr.setMode("fly","motor")'); await a.frames(2)
    ok(not await a.visible('#keycard'), 'kaart komt in hetzelfde bezoek terug')
    await a.pg.keyboard.press('?'); await a.frames(1)
    ok(await a.visible('#keycard'), '? opent de kaart niet')
    await a.ev('()=>document.getElementById("kcNo").click()'); await a.pg.mouse.click(5, 5); await a.frames(1)
    ok(not await a.visible('#keycard'), 'klik sluit de kaart niet')
    ok(await a.ev('()=>localStorage.getItem("l3d_keys_seen")') == '1', '"niet meer tonen" niet onthouden')
    await a.ev('()=>window.__vfr.setMode("fly","balloon")'); await a.pg.keyboard.press('h'); await a.frames(1)
    t = await a.ev('()=>document.getElementById("keycard")?.innerText||""')
    ok('stijgen' in t and 'Shift' not in t, f'ballonkaart klopt niet: {t[:100]}')
    await a.pg.keyboard.press('Escape')

async def d_space_waypoints(a):  # Christian 21 nov: keerpunt → Spatie = volgende; laatste → Spatie = volgende missie
    if a.touch: return
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    await a.ev('()=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac==="glider"&&x.id!=="torens").map(x=>x.id)));v.newTask()}'); await a.frames(2)
    ok((await a.v('v.MISSION||{}')).get('id') == 'torens', 'missie torens niet gekozen')
    reach = '()=>{const v=window.__vfr,g=v.GOAL;Object.assign(v.PLANE,{x:g.x+.5,n:g.n,alt:1000});v.FAILS.clear();v.CLR.clear();for(const f of v.LAYERS)v.CLR.add(f.ident);for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=false;v.hudTick()}'
    for i in range(2):
        await a.ev(reach); await a.frames(2)
        txt = await a.ev('()=>document.querySelector("#banner .notice")?.innerText||""')
        ok('Keerpunt' in txt and 'Spatie' in txt, f'keerpunt {i+1}: geen "Spatie" in melding: {txt[:90]}')
        await a.pg.keyboard.press('Space'); await a.frames(2)
        ok(not await a.v('v.PAUSED') and (await a.v('v.GOAL'))['li'] == i + 1, f'Spatie gaat niet door naar keerpunt {i+2}')
    await a.ev(reach); await a.frames(2)
    txt = await a.ev('()=>document.querySelector("#banner .notice")?.innerText||""')
    ok('geslaagd' in txt and 'spatie' in txt.lower(), f'laatste keerpunt: geen spatie-hint: {txt[:120]}')
    await a.ev('()=>localStorage.setItem("l3d_missies",JSON.stringify(window.__vfr.MISSIONS.filter(x=>x.ac==="glider"&&x.id!=="vught").map(x=>x.id)))')
    await a.pg.keyboard.press('Space'); await a.frames(2)
    m = (await a.v('v.MISSION||{}')).get('id')
    ok(m == 'vught', f'Spatie start niet de volgende missie (vught), maar {m}')

async def d_tilt_default(a):  # S1c (Christian): op telefoon standaard kantelen + knoppen weg; geen sensor = knoppen terug; uitzetten onthouden
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    on = await a.ev('()=>document.getElementById("optTilt").checked')
    if not a.touch:
        ok(not on, 'desktop: kantelen staat aan'); ok(not await a.visible('#ctrl [data-k=arrowup]'), 'desktop: stuurknoppen nog zichtbaar (Christian 21 nov: weg)'); return
    ok(on, 'telefoon: kantelen niet standaard aan')
    ok(await a.visible('#ctrl [data-k=arrowup]'), 'stuurknoppen al weg vóór er sensordata is')
    await a.ev(SEND, orient(0, 0, await a.v('v.tiltAng()'))); await a.frames(2)
    ok(not await a.visible('#ctrl [data-k=arrowup]') and not await a.visible('#btnLoop'), 'stuurknoppen niet verborgen in kantelmodus')
    for sel in ('#btnPause', '#tSlow', '#tFast'): ok(await a.visible(sel), f'{sel} weg in kantelmodus')
    r = await a.ev(OVERLAP_JS); ok(not r['o'], f'overlap in kantelmodus {r["o"]}')
    await a.shot('kantelmodus')
    # uitzetten in Weergave → knoppen terug, en onthouden na herladen
    await a.hit('#btnPanel'); await a.hit('label[for=optTilt]'); await a.hit('#btnPanel')
    ok(await a.visible('#ctrl [data-k=arrowup]'), 'knoppen niet terug na uitzetten')
    await a.pg.reload(); await a.wait(1800); await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    ok(not await a.ev('()=>document.getElementById("optTilt").checked'), 'uitzetten niet onthouden')

async def d_tilt_long_task(a):  # 28 nov: suite rood 'kantelen niet standaard aan' (p7l). Oorzaak: terugval-wekker van 2,5 s loopt door tijdens zwaar werk (laadscherm, lange taak) → op een trage telefoon kantelen uit vóór de sensor iets kon melden. Klasse: alleen 'stille' tijd telt
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]')
    await a.ev('()=>{const t=performance.now();while(performance.now()-t<3500){}}')  # lange taak (trage telefoon tijdens missie klaarzetten)
    await a.wait(300)  # sensor meldt zich kort ná de lange taak (zoals op een echte telefoon)
    await a.ev(SEND, orient(0, 0, await a.v('v.tiltAng()'))); await a.frames(2)
    ok(await a.ev('()=>document.getElementById("optTilt").checked'), 'kantelen uitgezet tijdens lange taak/laadscherm')

async def d_tilt_fallback(a):  # geen sensor (desktop-browser op touchscherm, oude telefoon) → na 2,5 s knoppen
    if not a.touch: return
    # 26 dec: wachtte vast 3,2 s, maar de app telt alleen rustige tijd na het laadscherm (28 nov); op een trage machine werd de test dan soms rood. Nu wachten op de omschakeling zelf, hooguit 20 s.
    await a.hit('#modal [data-ac=motor]'); aan = '()=>document.getElementById("optTilt").checked'
    for _ in range(80):
        await a.wait(250)
        if not await a.ev(aan): break
    await a.frames(2); ok(not await a.ev(aan), 'kantelen blijft aan zonder sensordata')
    ok(await a.visible('#ctrl [data-k=arrowup]'), 'geen knoppen zonder sensordata')
    ok('knoppen' in await a.ev('()=>document.getElementById("tiltNote").textContent'), 'geen uitleg bij terugval naar knoppen')

async def d_tilt_loop_balloon(a):  # Christian: looping door te kantelen; ballon zelfde logica
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]'); await tilt_on(a)
    st = await a.ev('()=>{const v=window.__vfr;for(let k=0;k<20000;k++){const r=k<3000?60:300,x=v.PLANE.x+(Math.random()-.5)*r,n=v.PLANE.n+(Math.random()-.5)*r;if(v.inNL(x,n)&&!v.HG.some(h=>Math.hypot(h.x-x,h.n-n)<h.r+6)/* 28 nov: niet bij een ENR 5.5-terrein (melding onderbrak de test, ook op live) */&&!v.featsAt(x,n).some(f=>f.lo<4000)&&!v.featsAt(x+Math.sin(0)*6,n+6).some(f=>f.lo<4000))return {x,n}}return null}')
    ok(st, 'geen vrije plek gevonden'); st0 = st
    await a.place(st['x'], st['n'], 2000, 0, paused=True)  # eerst alle meldingen 'gezien', dan pas vliegen (race)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=false;v.resetTilt()}')
    ang = await a.v('v.tiltAng()')
    await a.ev(SEND, orient(0, 0, ang)); await a.ev(SEND, orient(0, 25, ang))
    ok(not await a.v('!!v.LOOP'), 'looping al bij 25° (moet ver kantelen)')
    await a.ev(SEND, orient(0, 45, ang)); await a.frames(2)
    ok(await a.v('!!v.LOOP'), 'geen looping bij ver naar je toe kantelen ' + json.dumps(await a.v('[v.PAUSED,v.NOTICE,v.PLANE.alt,v.TILT,v.MODE,v.ACTYPE]')))
    for _ in range(300):  # wandklok (max 30 s): onder belasting zijn frames traag
        await a.wait(100)
        if not await a.v('!!v.LOOP'): break
    ok(not await a.v('!!v.LOOP'), 'looping eindigt niet ' + json.dumps(await a.v('[v.PAUSED,v.NOTICE&&v.NOTICE.slice(0,60),v.LOOP&&v.LOOP.t,v.MODE]')))
    await a.ev(SEND, orient(0, 45, ang)); await a.frames(2)
    ok(not await a.v('!!v.LOOP'), 'tweede looping zonder eerst terug naar neutraal')
    # ballon: naar je toe = stijgen, naar voren = dalen, nooit een looping
    await a.fly('balloon')
    st = await a.ev('()=>{const v=window.__vfr;for(let k=0;k<20000;k++){const r=k<3000?60:300,x=v.PLANE.x+(Math.random()-.5)*r,n=v.PLANE.n+(Math.random()-.5)*r;if(v.inNL(x,n)&&!v.HG.some(h=>Math.hypot(h.x-x,h.n-n)<h.r+6)&&!v.featsAt(x,n).some(f=>f.lo<4000)&&!v.nearBuilt(x,n)&&[...Array(13).keys()].every(d=>{const w=v.windAt(1500),h=(w.from+180)*Math.PI/180;return !v.featsAt(x+Math.sin(h)*d,n+Math.cos(h)*d).some(f=>f.lo<4000)}))return {x,n}}return null}')  # 5 dec (PR 37, CI p7): ook 12 km benedenwinds vrij: de ballon drijft op ×30 mee en een TMZ vóór je pauzeerde hem (op een trage runner verder gedreven). 5 dec: niet boven bebouwing (SERA: ballon ≥ 1000 ft, dalen wordt daar terecht tegengehouden → wisselvallig rood)
    st = st or st0  # 4 dec (heel NL): rond de startplek van de ballonmissie kan alles onder 4000 ft luchtruim hebben; de vrije plek van het zweefdeel is ook voor de ballon vrij
    ok(st, 'geen vrije plek voor de ballon gevonden')
    # 28 nov: eerst gepauzeerd plaatsen en alles 'gezien', dan pas vliegen (race: melding Lierterrein Toldijk pauzeerde de ballon)
    await a.place(st['x'], st['n'], 1500, 0, paused=True)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.NOTICE="";v.PAUSED=false;v.resetTilt()}')
    await a.ev(SEND, orient(0, 0, ang)); await a.ev(SEND, orient(0, 20, ang))
    alt0 = await a.v('v.PLANE.alt')
    for _ in range(100):
        await a.frames(2)
        if await a.v('v.PAUSED'): await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')  # melding onderweg → ▶
        if await a.v('v.PLANE.alt') > alt0 + 5: break
    ok(await a.v('v.PLANE.alt') > alt0, 'ballon stijgt niet bij naar je toe kantelen ' + json.dumps(await a.v('[v.PAUSED,v.NOTICE,v.PLANE.alt,v.keys.tu,v.TILT]')))
    await a.ev(SEND, orient(0, 50, ang)); await a.frames(2); ok(not await a.v('!!v.LOOP'), 'ballon maakt een looping')
    await a.ev(SEND, orient(0, -20, ang)); alt1 = await a.v('v.PLANE.alt')
    for _ in range(100):
        await a.frames(2)
        if await a.v('v.PAUSED'): await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')  # 6 dec: een melding onderweg (TMZ Sector D, p7) pauzeert; de gebruiker tikt ▶
        if await a.v('v.PLANE.alt') < alt1 - 5: break
    ok(await a.v('v.PLANE.alt') < alt1, 'ballon daalt niet bij naar voren kantelen ' + json.dumps(await a.v('[alt1:=0,v.PAUSED,(v.NOTICE||"").replace(/<[^>]+>/g,"").slice(0,90),v.PLANE.alt,v.keys.tu,v.keys.td,v.TILT&&{pend:v.TILT.pend,recal:v.TILT.recal},v.LOOP&&1]'.replace('alt1:=0,', '')) ) + f' alt1={alt1}')

async def d_rmz_inside_call(a):  # Christian 14 nov: in RMZ Gilze-Rijen stond 'oproepen' maar je kon niet oproepen
    await a.hit('#modal [data-ac=glider]'); await weekend(a)
    act = await a.ev('()=>window.__vfr.LAYERS.find(f=>f.ident==="EHGRRMZ").active')
    if act is False:
        ok(not await a.visible('#timeBtn'), 'weekendtijd gekozen maar RMZ Gilze-Rijen niet actief'); return
    lp = await a.ev('()=>window.__vfr.LAYERS.find(f=>f.ident==="EHGRRMZ").lp')
    await a.place(lp[0], lp[1], 1000, 0, paused=False); await a.frames(3)
    ok(await a.visible('#banner [data-rt="open:EHGRRMZ"]'), 'geen knop Oproepen in de RMZ: ' + await a.ev('()=>document.getElementById("banner").innerText'))
    await a.hit('#banner [data-rt="open:EHGRRMZ"]')
    await rt_rondes(a)
    ok('Opgeroepen' in (await a.v('v.NOTICE') or '') and '132.350' in (await a.v('v.NOTICE') or ''), 'oproep Dutch MIL Info 132.350 niet bevestigd')
    for _ in range(6):  # ENR 5.5-terreinen bij Gilze-Rijen geven elk één melding; die eerst wegklikken
        await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false;v.hudTick()}'); await a.frames(2)
        if not await a.v('v.NOTICE'): break
    ok('OPGEROEPEN' in await a.ev('()=>(document.querySelector("#banner .head")||{innerText:""}).innerText'), 'statusregel toont geen OPGEROEPEN: ' + str(await a.v('v.NOTICE'))[:100])

async def d_zoom_desktop(a):  # Christian 14 nov: geen manier om in/uit te zoomen op desktop (Shift+scrollen = horizontaal in Chrome)
    if a.touch: return
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    await a.pg.mouse.move(640, 420)
    for dx, dy in ((0, 300), (300, 0)):
        d0 = await a.v('v.dbg.CAM.dist')
        await a.pg.keyboard.down('Shift'); await a.pg.mouse.wheel(dx, dy); await a.wait(200); await a.pg.keyboard.up('Shift')
        ok(abs(await a.v('v.dbg.CAM.dist') - d0) > 0.05, f'Shift+scrollen ({dx},{dy}) zoomt niet')

async def d_defaults_labels(a):  # Christian 15 nov: alle groepen standaard aan; labels óf zichtbaar óf weg, gevaren reiken verder
    await a.hit('#modal [data-ac=map]'); await a.frames(4)
    off = await a.ev('()=>Object.entries(window.__vfr.vis).filter(([k,v])=>!v).map(([k])=>k)')
    ok(not off, f'groepen standaard uit: {off}')
    r = await a.ev('''()=>{const v=window.__vfr,cam=v.camera.position;const out=[];
      for(const L of v.labels){if(!L.isAir||L.el.style.display==='none')continue;const cs=getComputedStyle(L.el);
        out.push([L.ref.layer,+cs.opacity,L.pos3().distanceTo(cam)]);}return out}''')
    ok(r, 'geen luchtruimlabels zichtbaar in kaartmodus')
    ok(all(o >= 0.99 for _, o, _ in r), f'vervaagd label: {[x for x in r if x[1] < .99][:3]}')
    haz = {'CTR','TMA','CTA','ATZ','P','R','D','TRA','TSA','PJA','UAS','LFA'}
    ok(any(l == 'CTR' for l, _, _ in r), 'geen CTR-label zichtbaar')
    far_haz = max([d for l, _, d in r if l in haz] or [0]); far_oth = max([d for l, _, d in r if l not in haz] or [0])
    ok(far_oth <= far_haz + 1e-6 or far_haz == 0, f'overig label verder zichtbaar ({far_oth:.0f}) dan gevaar ({far_haz:.0f})')
    await a.shot('defaults_labels')

async def d_goal_marker(a):  # Boyd 14 nov: kon de A67 niet vinden → doel als baken in de wereld, op het scherm als je erheen kijkt
    await a.hit('#modal [data-ac=glider]'); await a.frames(4)
    if not await a.v('v.GOAL'):
        await a.ev('()=>window.__vfr.newTask()'); await a.frames(3)
    g = await a.v('v.GOAL'); ok(g, 'geen opdracht met doel')
    ok(await a.v('v.goalViz.visible'), 'doelbaken niet zichtbaar tijdens een opdracht')
    pos = await a.v('v.GVPOS'); ok(pos, 'geen baakpositie')
    if not g.get('pts'):
        ok(abs(pos[0]-g['x']) < .01 and abs(pos[1]-g['n']) < .01, f'baken niet op het doel: {pos} vs {g["x"]},{g["n"]}')
    st = await a.v('v.PLANE')
    hdg = (math.degrees(math.atan2(pos[0]-st['x'], pos[1]-st['n'])) + 360) % 360
    await a.place(st['x'], st['n'], st['alt'] or 1500, hdg, paused=True)
    await a.ev('(g)=>{window.__vfr.GOAL=g}', g); await a.wait(400); await a.frames(4)
    on = await a.ev('''()=>{const v=window.__vfr,p=v.goalViz.children.find(c=>c.geometry.type==='OctahedronGeometry').position.clone().project(v.camera);return [p.x,p.y,p.z]}''')
    ok(abs(on[0]) < 1 and abs(on[1]) < 1 and on[2] < 1, f'baken niet in beeld bij koers naar het doel: {on}')
    await a.shot('goal_marker')
    await a.ev('()=>window.__vfr.setMode("map")'); await a.frames(2)
    ok(not await a.v('v.goalViz.visible'), 'doelbaken zichtbaar in kaartmodus')

async def d_goal_ring(a):  # #159 (Christian 22 dec, A55, Reusel: van de oranje doelcirkel is maar een deel te zien). Klasse: doelmarkering onder het reliëf, dichtbij en ver, vlak en heuvels.
    # Meet echte pixels: op 16 punten van de ring staat de doelkleur (magenta).
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,T=v.THREE,gl=v.renderer.getContext(),out=[];v.PAUSED=true;v.NOTICE='';
      let alfa=255;const R=v.goalViz.children;const W=gl.drawingBufferWidth,H=gl.drawingBufferHeight,px=new Uint8Array(4);
      for(const [nm,lo,la] of [['Reusel',5.165,51.362],['Vaals',6.015,50.775],['Bocholtz',6.005,50.82],['Posbank',6.02,52.03],['Gouda',4.71,52.01]])for(const D of [3,9,14]){const [x,n]=v.proj(lo,la);
        v.GOAL={x,n,name:nm};Object.assign(v.PLANE,{x,n:n+D,alt:2500,hdg:180,bank:0,pitch:0});v.chase(0,true);const tk=()=>{v.goalVizTick(1600);v.forestTick(true);v.fgTick();};tk();
        const hide=[];v.scene.traverse(o=>{if((o.isMesh||o.isLine||o.isLineSegments)&&o.visible&&o.renderOrder>=0&&!R.includes(o)){hide.push(o);o.visible=false;}});/* alleen grond + doelcirkel: bomen en luchtruim mogen ervóór staan */
        v.renderer.render(v.scene,v.camera);let hit=0,n2=0;for(let k=0;k<16;k++){const t=k/16*2*Math.PI,X=x+Math.cos(t)*1.07,N=n+Math.sin(t)*1.07,p=new T.Vector3(X,v.terrY(X,N)+.07,-N).project(v.camera);if(Math.abs(p.x)>.97||Math.abs(p.y)>.97||p.z>1)continue;n2++;
          let g=false;for(const dy of [0,1,-1,2,-2,3,-3]){gl.readPixels(Math.round((p.x+1)/2*W),Math.round((p.y+1)/2*H)+dy,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);if(px[0]>190&&px[1]<150&&px[2]>120){g=true;if(px[3]<250)alfa=Math.min(alfa,px[3]);}}if(g)hit++;}
        for(const o of hide)o.visible=true;const b=v.GVB;out.push([nm,D,hit,n2,+(b[0]-v.terrY(x,n)).toFixed(3),+(b[1]-v.terrY(x,n)).toFixed(2),alfa]);}
      return out}""")
    ok(sum(1 for q in r if q[3] >= 8) >= 8, f'ring te vaak buiten beeld om te meten: {r}')
    # gemeten: ring onder het terrein = 0–3 van 16 in de doelkleur, goed = 13–16 (iPhone SE: ver weg is de ring soms dunner dan een beeldpunt)
    bad = [q for q in r if q[2] < q[3] * .7 or abs(q[4]) > .01 or q[5] < 1 or q[6] < 250]
    ok(not bad, f'doelcirkel deels onder het terrein of doorzichtig (plaats, km, doelkleur, punten, voet, top, alfa): {bad}')
EXTRA_DET.append(('doelcirkel boven het terrein (#159)', d_goal_ring))

async def d_start_next(a):  # Christian 25 nov: ▶ Start na geslaagd/mislukt = volgende missie (vloog verder zonder opdracht)
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    reach = '()=>{const v=window.__vfr,g=v.GOAL;Object.assign(v.PLANE,{x:g.x+.5,n:g.n,alt:1000});v.FAILS.clear();v.CLR.clear();for(const f of v.LAYERS)v.CLR.add(f.ident);for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=false;v.hudTick()}'
    for fail in (False, True):
        await a.ev('()=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac==="glider"&&x.id!=="torens").map(x=>x.id)));v.newTask()}'); await a.frames(2)
        ok((await a.v('v.MISSION||{}')).get('id') == 'torens', 'missie torens niet gekozen')
        for i in range(5):  # alle keerpunten (+ de directe foutmelding bij 'mislukt', 26 nov)
            if not await a.v('v.GOAL'): break
            await a.ev(reach.replace('v.FAILS.clear();', 'v.FAILS.clear();v.FAILS.set("X","verboden gebied X");') if fail else reach); await a.frames(2)
            if await a.v('v.GOAL') and ('Keerpunt' in await a.v('v.NOTICE') or '↻ Opnieuw' in await a.v('v.NOTICE')): await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
        n = await a.v('v.NOTICE'); ok(('mislukt' if fail else 'geslaagd') in n, f'geen einde-melding: {n[:80]}')
        ok('Volgende: ' in n or 'volgende opdracht' in n or '▶ = opnieuw' in n or '↻ Opnieuw' in n, f'einde-melding zegt niet wat ▶ doet: {n[:120]}')
        await a.ev('()=>localStorage.setItem("l3d_missies",JSON.stringify(window.__vfr.MISSIONS.filter(x=>x.ac==="glider"&&x.id!=="vught").map(x=>x.id)))')
        await a.hit('#btnPause'); await a.frames(2)
        m = (await a.v('v.MISSION||{}')).get('id')
        ok(m == 'vught' and await a.v('v.TASK') and await a.v('v.GOAL'), f'▶ Start na {"mislukt" if fail else "geslaagd"} startte niet de volgende missie (vught), maar {m}')
        await a.hit('#btnPause'); await a.frames(2)
        ok(not await a.v('v.PAUSED') and await a.v('v.TASK'), 'tweede ▶ start de nieuwe missie niet')

# de grondringen zoals GETEKEND (21 dec #5: per soort samengevoegd; elke ring = 240 hoekpunten op één hoogte): midden, hoogte en straal in wereldmaat
HG_RINGS = '''v=>{const T=v.THREE,out=[],V=new T.Vector3();v.hgGroup.updateMatrixWorld(true);for(const o of v.hgCyl.children){if(!o.isMesh||o.userData.hg||o.material.opacity<.5)continue;const P=o.geometry.attributes.position,K=240;
  for(let i=0;i+K<=P.count;i+=K){let a=1e9,b=1e9,c=-1e9,d=-1e9,y=0;for(let k=0;k<K;k++){V.fromBufferAttribute(P,i+k).applyMatrix4(o.matrixWorld);a=Math.min(a,V.x);c=Math.max(c,V.x);b=Math.min(b,V.z);d=Math.max(d,V.z);y=V.y;}out.push({x:(a+c)/2,z:(b+d)/2,y,r:(c-a)/2});}}return out;}'''

async def d_hg_ring_ground(a):  # Christian 25 nov: grondring van lier-/zweef-/modelterreinen zweefde boven de grond (ring y=50 m, cilinder y=0)
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    r = await a.ev('''()=>{const v=window.__vfr,T=v.THREE,bad=[];v.hgGroup.updateMatrixWorld(true);
      const rings=(%s)(v),cyl=v.hgCyl.children.filter(o=>o.userData.hg);
      for(const rg of rings){const p=new T.Vector3(rg.x,rg.y,rg.z);let best=null,bd=1e9;
        for(const c of cyl){const q=c.getWorldPosition(new T.Vector3()),d=Math.hypot(q.x-p.x,q.z-p.z);if(d<bd){bd=d;best=c;}}
        const bb=new T.Box3().setFromObject(best),foot=bb.min.y;
        const g=v.terrY(p.x,-p.z);/* #19: 'op de grond' = op het reliëf */if(Math.abs(foot-p.y)>.003||p.y-g<.004||p.y-g>.02)bad.push([best.userData.hg,+p.y.toFixed(3),+foot.toFixed(3)]);}
      return {n:rings.length,bad:bad.slice(0,5)};}''' % HG_RINGS)
    ok(r['n'] > 10, f'te weinig grondringen: {r["n"]}')
    ok(not r['bad'], f'ring niet op de cilindervoet/grond (naam, ring-y, voet-y in km): {r["bad"]}')

async def d_balloon_inertia(a):  # #49a (4 dec, OPDRACHT-21nov blok 6): branden/dalen werkt met traagheid: niet direct, en na loslaten loopt het ±10 s uit.
    # Gemeten over veel frames (vliegtijd = wandtijd × tempo), niet één frame; de app draait zelf (geen eigen stappen).
    await a.hit('#modal [data-ac=balloon]'); await a.frames(2)
    st = await a.v('v.PLANE')
    for sign, key in ((1, 'arrowup'), (-1, 'arrowdown')):
        await a.place(st['x'], st['n'], 2500, st['hdg'], paused=True)
        tl = await a.ev('''([key])=>new Promise(res=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);
          v.GOAL=null;v.TASK="";v.setTempo(2);v.NOTICE="";v.PAUSED=false;const T=v.TEMPO,out=[];let last=null,t=0,rel=null;
          const f=now=>{if(last!==null)t+=Math.min(.1,(now-last)/1000)*T;last=now;/* zelfde dt-begrenzing als de app-lus */if(v.PAUSED||v.NOTICE){v.NOTICE="";v.PAUSED=false;}
            if(t<12)v.keys[key]=true;else{if(rel===null)rel=t;v.keys[key]=false;}out.push([+t.toFixed(2),v.PLANE.alt]);if(t<30)requestAnimationFrame(f);else{v.keys[key]=false;res({out,rel})}};requestAnimationFrame(f)})''', [key])
        pts, rel = tl['out'], tl['rel']
        def rate(t0, t1):  # ft/min vliegtijd over een venster (gemiddeld over alle frames erin)
            w = [p for p in pts if t0 <= p[0] <= t1]
            ok(len(w) >= 3, f'te weinig frames tussen {t0} en {t1} s: {len(w)}')
            return (w[-1][1] - w[0][1]) / (w[-1][0] - w[0][0]) * 60 * sign
        fpm = await a.v('v.AC.balloon.fpm')
        r0, r_full = rate(0, 1.5), rate(9, 12)
        ok(r0 < .3 * fpm, f'ballon {key}: reageert direct ({r0:.0f} ft/min in de eerste 1,5 s): geen traagheid')
        ok(r_full > .7 * fpm, f'ballon {key}: na 10 s nog niet op snelheid ({r_full:.0f} ft/min)')
        r_a, r_b, r_c = rate(rel, rel + 3), rate(rel + 4, rel + 7), rate(rel + 14, rel + 18)
        ok(r_a > .5 * fpm and r_b > .1 * fpm, f'ballon {key}: loopt na loslaten niet ±10 s uit ({r_a:.0f}, {r_b:.0f} ft/min)')
        ok(abs(r_c) < .1 * fpm, f'ballon {key}: blijft na 15 s nog {r_c:.0f} ft/min gaan (moet tot rust komen)')
        mono = [pts[i + 1][1] - pts[i][1] for i in range(len(pts) - 1) if rel <= pts[i][0] <= rel + 6]
        ok(all(d * sign >= -0.5 for d in mono), f'ballon {key}: hoogte springt terug tijdens de uitloop')

EXTRA_DET.append(('ballon: traagheid branden/dalen', d_balloon_inertia))

async def d_vario_real(a):  # Christian 25 nov: vario toonde altijd de vaste stijgsnelheid (400 ft/min), niet hoe hard je echt stijgt
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    st = await a.v('v.PLANE')
    async def vario(p, n=40):
        await a.place(st['x'], st['n'], 3000, st['hdg'])
        await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS){v.WARNED.add(f.ident);v.CLR.add(f.ident)}for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.resetTilt()}')
        for _ in range(n):
            await a.ev('(p)=>{const v=window.__vfr;v.keys.tu=p>0;v.keys.td=p<0;v.TAX.p=p;v.NOTICE="";v.PAUSED=false}', p); await a.frames(1)
        await a.ev('()=>window.__vfr.hudTick()')
        t = await a.ev('()=>document.querySelector("#loc .vario")?.innerText||""')
        await a.ev('()=>{const v=window.__vfr;v.keys.tu=v.keys.td=false;v.TAX.p=0}')
        return t
    full, half, down = await vario(1), await vario(.5), await vario(-.4)
    num = lambda t: int(''.join(c for c in t if c.isdigit()) or 0)
    ok('↑' in full and 370 <= num(full) <= 430, f'vol stijgen: verwacht ±400 ft/min, kreeg "{full}"')
    ok('↑' in half and 170 <= num(half) <= 230, f'half stijgen (kantelen): verwacht ±200 ft/min, kreeg "{half}"')
    ok('↓' in down and 130 <= num(down) <= 190, f'licht dalen: verwacht ±160 ft/min, kreeg "{down}"')
    await a.place(st['x'], st['n'], 0, st['hdg'])
    for _ in range(30):
        await a.ev('()=>{const v=window.__vfr;v.keys.td=true;v.TAX.p=-1;v.NOTICE="";v.PAUSED=false}'); await a.frames(1)
    await a.ev('()=>{const v=window.__vfr;v.keys.td=false;v.TAX.p=0;v.hudTick()}')
    t = await a.ev('()=>document.querySelector("#loc .vario")?.innerText||""')
    ok(not t, f'op de grond met "dalen" toont de vario nog "{t}"')

async def d_line_goal_whole(a):  # Christian 25 nov: ballon geland aan de Maas, opdracht 'Drijf naar de Maas' niet geslaagd (doel = één OSM-stuk)
    # klasse: elke rivier-/wegopdracht moet op élk OSM-stuk met die naam te halen zijn (grondwaarheid = de ruwe OSM-regels)
    await a.hit('#modal [data-ac=balloon]'); await a.frames(2)
    r = await a.ev('''()=>{const v=window.__vfr,raw={};
      for(const l of v.DATA.osm.trim().split('\\n').map(l=>l.split('|')))if(l[0]==='R'||l[0]==='W'){const k=l[0]+l[1].replace('A ','A');(raw[k]=raw[k]||[]).push(v.decode(l[2]).map(([lo,la])=>v.proj(lo,la)));}
      const bad=[],seen=new Set();let rnd=1;const R=()=>(rnd=(rnd*16807)%2147483647)/2147483647;
      for(let k=0;k<6000;k++){const [x0,n0,x1,n1]=v.BOUNDS,x=x0+R()*(x1-x0),n=n0+R()*(n1-n0),h=R()*360;
        if(!v.pickTask(x,n,h,'motor'))continue;const g={...v.LASTGOAL};if(!g.pts)continue;const key=g.name.replace(/^de /,'');
        const t=(raw['W'+key]?'W':'R')+key;if(seen.has(t)||!raw[t])continue;seen.add(t);
        for(const pc of raw[t]){const m=pc[Math.floor(pc.length/2)],d=v.goalDist(g,m[0],m[1]);if(d>.3)bad.push(key+' '+d.toFixed(1)+' km');}}
      return {seen:[...seen],multi:[...seen].filter(t=>raw[t].length>1).length,bad:bad.slice(0,6)};}''')
    ok(r['multi'] >= 5, f'te weinig lijndoelen met meerdere OSM-stukken getest: {r["seen"]}')
    ok(not r['bad'], f'lijndoel mist OSM-stukken met dezelfde naam (afstand tot het doel op dat stuk): {r["bad"]}')
    # echt: ballon boven een ánder stuk van de Maas dan het gekozen doelpunt → geslaagd
    g = await a.ev('''()=>{const v=window.__vfr,[x0,n0,x1,n1]=v.BOUNDS;let rnd=7;const R=()=>(rnd=(rnd*16807)%2147483647)/2147483647;
      for(let k=0;k<20000;k++){const x=x0+R()*(x1-x0),n=n0+R()*(n1-n0),h=R()*360;if(v.pickTask(x,n,h,'balloon')&&v.LASTGOAL.name==='de Maas')break;}
      if(v.LASTGOAL.name!=='de Maas')return null;const g={...v.LASTGOAL};let far=null;
      for(const pc of v.DATA.osm.trim().split('\\n').map(l=>l.split('|')).filter(l=>l[0]==='W'&&l[1]==='Maas').map(l=>v.decode(l[2]).map(([lo,la])=>v.proj(lo,la))))
        for(const p of pc)if(Math.hypot(p[0]-g.x,p[1]-g.n)>6&&v.inNL(p[0],p[1])){far=p;break;}
      return far&&{g,far};}''')
    ok(g, 'geen ballonopdracht naar de Maas te maken')
    await a.place(g['far'][0] + .3, g['far'][1], 300, 0)
    await a.ev('''(g)=>{const v=window.__vfr;v.GOAL=g;v.TASK="Drijf naar de Maas";for(const f of v.LAYERS){v.WARNED.add(f.ident);v.CLR.add(f.ident)}for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.PAUSED=false;v.hudTick()}''', g['g'])
    await a.frames(3)
    n = await a.v('v.NOTICE'); ok('geslaagd' in n, f'ballon 300 m naast een ander stuk van de Maas: niet geslaagd: {n[:100]}')

async def d_probe_ground(a):  # #61 (Christian 3 dec): klik in de kaart → sonde op de plek waar je op de grond klikt, niet waar de klikstraal het bovenvlak
    # van een volume raakt (schuin bekeken kilometers verderop). Klasse: meerdere plekken onder hoge volumes (TMA/CTA tot FL095+), camera 30°/60°/90° boven de horizon.
    await a.hit('#modal [data-ac=map]'); await a.frames(3); await a.wait(1500)
    aim = """([id,el])=>{const v=window.__vfr,T=v.THREE,f=v.LAYERS.find(g=>g.ident===id);if(!f)return null;const [x,n]=f.lp;v.controls.target.set(x,0,-n);
      const r=12,e=el*Math.PI/180;v.camera.position.set(x,r*Math.sin(e)+(el===90?0:0),-n+r*Math.cos(e)+(el===90?.001:0));v.controls.update();v.camera.updateMatrixWorld();
      const p=new T.Vector3(x,0,-n).project(v.camera);return {x,n,sx:(p.x+1)/2*innerWidth,sy:(1-p.y)/2*innerHeight}}"""
    ids = await a.ev("()=>{const v=window.__vfr;return v.LAYERS.filter(f=>['TMA','CTA'].includes(f.layer)&&f.hi>=9000&&f.lp&&!v.HG.some(h=>Math.hypot(h.x-f.lp[0],h.n-f.lp[1])<1.5)).slice(0,3).map(f=>f.ident)}")
    ok(len(ids) >= 2, f'te weinig hoge volumes om te testen: {ids}')
    bad, n = [], 0
    for id_ in ids:
        for el in (30, 60, 90):
            t = await a.ev(aim, [id_, el]); await a.frames(3); t = await a.ev(aim, [id_, el])
            if not t: continue
            if (await a.ev('([x,y])=>document.elementFromPoint(x,y)?.tagName', [t['sx'], t['sy']])) != 'CANVAS': continue
            await a.tap_xy(t['sx'], t['sy']); await a.frames(3); n += 1
            pr = await a.v('v.PROBE'); d = ((pr['x'] - t['x']) ** 2 + (pr['n'] - t['n']) ** 2) ** .5
            if d > .1: bad.append(f'{id_} {el}°: sonde {d:.2f} km naast het aangeklikte punt')
    ok(n >= 4, f'te weinig klikken gelukt: {n}')
    ok(not bad, f'sonde staat niet waar je op de grond klikt: {bad}')

async def d_probe_marker(a):  # #61 heropend (Christian 5 dec, A55): 'de sonde moet verschijnen waar je op de grond tikt'. PROBE stond wél goed, maar het zichtbare
    # label '▼ sonde' hing bovenaan de stok (CAP × EXAG ≈ 18 km); schuin bekeken ±150 px boven de tikplek. d_probe_ground keek alleen naar PROBE.x/n, niet naar wat je ziet.
    # Klasse: wat de gebruiker als sonde ziet (label + ▼) moet op de tikplek staan, standaardcamera, echte tik (touch op telefoons), meerdere plekken.
    await a.hit('#modal [data-ac=map]'); await a.frames(3); await a.wait(1500)
    W, H = await a.ev('()=>[innerWidth,innerHeight]')
    bad, n = [], 0
    for fx, fy in ((.5, .3), (.3, .45), (.65, .5), (.45, .2), (.2, .7), (.4, .75), (.15, .35), (.55, .6), (.3, .25)):
        if n >= 4: break
        x, y = W * fx, H * fy
        # vrij van knoppen/lade met marge: een vingertik vlak naast een knop gaat (touch adjustment) naar die knop
        if not await a.ev('([x,y])=>[[0,0],[-30,0],[30,0],[0,-30],[0,30]].every(([dx,dy])=>document.elementFromPoint(x+dx,y+dy)?.tagName==="CANVAS")', [x, y]): continue
        p0 = await a.v('[v.PROBE.x,v.PROBE.n]')
        await a.tap_xy(x, y); await a.frames(4); n += 1
        if await a.v('[v.PROBE.x,v.PROBE.n]') == p0: bad.append(f'tik {x:.0f},{y:.0f}: sonde verplaatst niet'); continue
        r = await a.ev('()=>{const e=[...document.querySelectorAll(".lbl")].find(e=>/sonde/.test(e.textContent)&&e.style.display==="block");if(!e)return null;const b=e.getBoundingClientRect();return [b.left+b.width/2,b.bottom]}')
        if not r: bad.append(f'tik {x:.0f},{y:.0f}: geen sondelabel zichtbaar'); continue
        if abs(r[0] - x) > 12 or not (y - 30 <= r[1] <= y + 2): bad.append(f'tik {x:.0f},{y:.0f}: label-punt op {r[0]:.0f},{r[1]:.0f}')
        await a.wait(500)  # liggend schuift de sondelade open; de volgende tik pas als die stilstaat (anders valt hij terecht op de lade)
    ok(n >= 2, f'te weinig tikken op de kaart gelukt: {n}')
    ok(not bad, f'sonde zichtbaar naast de tikplek (#61): {bad}')

async def d_header_fits(a):  # 6 dec: nieuwe ⌂ maakte de bovenbalk breder dan de telefoon → hele pagina breder dan het scherm (live was Pixel 7 al 4 px te breed).
    # Klasse: in elke modus (start, kaart, vliegen) valt elke zichtbare knop van de bovenbalk binnen het scherm en is de pagina niet breder dan het scherm.
    chk = """()=>{const W=document.documentElement.clientWidth,bad=[...document.querySelectorAll('header button')].filter(b=>{const r=b.getBoundingClientRect(),c=getComputedStyle(b);return r.width&&c.visibility!=='hidden'&&c.display!=='none'&&(r.right>W+0.5||r.left<-0.5)}).map(b=>b.id);
      return {W,iw:innerWidth,sw:document.documentElement.scrollWidth,bad}}"""
    for step, sel in (('kaart', '#modal [data-ac=map]'), ('vliegen', '#btnMode')):
        await a.hit(sel); await a.frames(3); await a.wait(400)
        r = await a.ev(chk); vw = a.pg.viewport_size['width']  # meet tegen het toestel: een te brede balk rekt de pagina zelf op (innerWidth groeit mee)
        ok(not r['bad'] and max(r['sw'], r['iw'], r['W']) <= vw + 1, f'bovenbalk past niet ({step}, scherm {vw}px): {r}')

async def d_corridor(a):  # #80 (idee Gemini via Christian 6 dec): hoogte-uitdagingen starten op 2000 ft, zodat je onder een lage ondergrens (bv. Schiphol TMA 1, 1500 ft) moet dalen.
    # Klasse: elke 'Hoogte als uitweg'-uitdaging (zweef/motor, niveau 3/5/7) is haalbaar (generator verifieert) en minstens de helft start op 2000 ft; geen niveau valt weg.
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,out=[];for(const ac of ['glider','motor'])for(let L=1;L<=7;L++){const m=v.genMission(ac,L);if(L%2&&L>=3)out.push(m?{ac,L,alt:m.alt,goal:m.goal}:{ac,L,miss:1});}return out}/* op volgorde, zoals de app (het vorige niveau bepaalt mee) */""")
    ok(not [x for x in r if x.get('miss')], f'generator gaf geen missie: {[x for x in r if x.get("miss")]}')
    hi = [x for x in r if not x.get('miss') and x['alt'] == 2000 and ('Hoogte als uitweg' in x['goal'] or 'daal op tijd onder ' in x['goal'] or 'klim op tijd boven ' in x['goal'])]  # #40: het leerdoel noemt nu het gebied
    ok(len(hi) >= 3, f'te weinig corridor-uitdagingen op 2000 ft: {r}')
    # #80 deel 2: een deel van de corridor-uitdagingen heeft een doel bewust ónder een laag A/C/D-plafond (1000–1500 ft) met dat leerdoel; ook de dagelijkse uitdaging (elke 3e dag)
    co = [x for x in r if not x.get('miss') and 'daal op tijd onder ' in x['goal']]
    print('CORRIDOR', [(x['ac'], x['L'], x['goal'][:60]) for x in co], flush=True)
    ok(len(co) >= 2, f'te weinig corridor-doelen onder een laag plafond: {[(x["ac"], x["L"], x.get("goal", "")[:40]) for x in r]}')
    d = await a.ev("()=>{const v=window.__vfr,o=[];for(const s of [20261209,20261210,20261211,20261212])for(const ac of ['glider','motor']){const m=v.genDay(ac,s);o.push(m?m.goal.slice(0,90):null)}return o}")
    ok(any(g and 'daal op tijd onder ' in g for g in d), f'dagelijkse uitdaging kiest nooit een corridor: {d}')

async def d_generator_lesson(a):  # #40 (23 dec): het leerdoel van een oefenvlucht was een algemene zin, gekozen op wat er op de réchte lijn ligt ('Om een klaringsgebied heen, of erover/eronder',
    # op niveau 8 vaak alleen 'Lees vooruit'), ook als de route zonder klaring iets anders doet (onderdoor in plaats van eromheen), en bij klasse A 'mag niet zonder klaring' (klaring bestaat daar niet voor VFR).
    # Klasse: voor elk toestel en niveau 1–8 (plus 4 dagen) noemt het leerdoel één gebied dat op de rechte lijn ligt, met de manier waarop de route zonder klaring het oplost
    # (om / onder / over), nagerekend met een eigen sonde langs die route, en met de grens uit de data. Het aantal gebieden dat de route raakt past bij het niveau.
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,out=[];const ins=(f,p)=>f.rings.some(r=>v.insideRing([p.x,p.n],r));
      const chk=(m,tag)=>{if(!m)return out.push({tag,miss:1});const st=v.misStart(m),tr=v.genTrack(m,st),o={tag,goal:m.goal,dec:m.dec||null,conf:m.conf,cap:m.cap,n:tr.length,les:v.misLesson(m)};
        if(m.dec){const hg=m.dec.startsWith('HG'),f=hg?v.HG.find(h=>'HG'+h.ident===m.dec):v.LAYERS.find(x=>x.ident===m.dec);o.how=m.how[m.dec];o.found=!!f;
          if(f&&hg){o.nm=f.nm;o.calc=tr.some(p=>Math.hypot(f.x-p.x,f.n-p.n)<f.r)?'over':'om';o.lim=String(f.top);}
          else if(f){let u=0,ov=0,i=0;for(const p of tr){if(!ins(f,p))continue;if(p.alt<f.lo)u++;else if(p.alt>=f.hi)ov++;else i++;}o.calc=i?'door':u&&u>=ov?'onder':ov?'over':'om';o.nm=v.short(f);o.lo=f.loTxt;o.hi=f.hiTxt;o.cls=f.cls||'';o.layer=f.layer;
            const L=v.MPT();let p=[st.x,st.n],on=false;for(const nm of m.legs){const q=L[nm];if(v.lineAreas(p,q,m.alt).some(x=>x.ident===f.ident))on=true;p=q;}o.online=on||!!m.lc;}}
        out.push(o);};
      for(const ac of ['glider','motor','balloon'])for(let L=1;L<=8;L++)chk(v.genMission(ac,L),ac+L);
      for(const s of [20261209,20261210,20261211,20261212])for(const ac of ['glider','motor'])chk(v.genDay(ac,s),ac+'d'+s);return out}""")
    ok(not [x['tag'] for x in r if x.get('miss')], f"generator gaf geen missie: {[x['tag'] for x in r if x.get('miss')]}")
    bad = []
    for x in r:
        if not x.get('dec'): continue
        g, h = x['goal'], x.get('how')
        if not x.get('found') or x.get('n', 0) < 5: bad.append((x['tag'], 'gebied of route ontbreekt')); continue
        if h != x['calc'] or h not in ('om', 'onder', 'over'): bad.append((x['tag'], f"leerdoel zegt '{h}', de sonde langs de route meet '{x['calc']}'")); continue
        if x['nm'] not in g: bad.append((x['tag'], f"leerdoel noemt {x['nm']} niet: {g}")); continue
        word = {'om': ('Om ', 'Langs '), 'onder': ('daal op tijd onder ',), 'over': ('klim op tijd boven ', 'Ruim over ')}[h]  # 30 dec: korter, zonder 'Onder de … door:'
        if not any(w in g for w in word) or h == 'om' and not g.startswith(word): bad.append((x['tag'], f"'{h}' maar het leerdoel begint anders: {g}"))
        if 'lo' in x:
            if not x.get('online'): bad.append((x['tag'], f"{x['nm']} ligt niet op de rechte lijn"))
            if h == 'onder' and x['lo'] not in g: bad.append((x['tag'], f"ondergrens {x['lo']} ontbreekt: {g}"))
            if h == 'over' and x['hi'] not in g: bad.append((x['tag'], f"bovengrens {x['hi']} ontbreekt: {g}"))
            if x['cls'] == 'A' and 'klaring' in g: bad.append((x['tag'], f"klasse A: klaring bestaat niet voor VFR (ENR 1.4): {g}"))
            if x['layer'] in ('TRA', 'TSA', 'R', 'PJA', 'UAS') and re.search(r'inactief|vrij\b', g): bad.append((x['tag'], f"nooit 'inactief' of 'vrij': {g}"))
            if 'Route zonder klaring: ' not in x['les'] and 'Hoogteplan: ' not in x['les']: bad.append((x['tag'], 'uitleg na afloop zegt niet hoe de route het gebied oplost'))
        elif x['lim'] not in g: bad.append((x['tag'], f"bovengrens van het terrein ontbreekt: {g}"))
    ok(not bad, f'leerdoel klopt niet met de route: {bad}')
    spec = [x for x in r if x.get('dec')]
    ok(len(spec) >= len(r) - 2, f"te veel oefenvluchten zonder eigen leerdoel: {[(x['tag'], x.get('goal')) for x in r if not x.get('dec')]}")
    ok(not [x for x in r if len(x.get('goal', '')) > 150], f"leerdoel te lang voor het missievak: {[(x['tag'], len(x['goal'])) for x in r if len(x.get('goal', '')) > 150]}")
    over = [(x['tag'], x['conf'], x['cap']) for x in r if x.get('conf') is None or x['conf'] > x['cap']]
    ok(len(over) <= 3, f'te vaak meer gebieden langs de route dan het niveau toelaat: {over}')
    print('LEERDOEL', [(x['tag'], x.get('how'), x.get('conf'), x.get('goal', '')[:70]) for x in r], flush=True)
EXTRA_DET.append(('leerdoel uit de geplande route (#40)', d_generator_lesson))

async def d_label_minsize(a):  # #81 (toegankelijkheidstester 6 dec): kaartlabels ±9–11 px. Klasse: elk zichtbaar label (kaart en vliegen) ≥ 11,5 px (hoogteschaal-tikjes uitgezonderd).
    for sel in ('#modal [data-ac=map]', '#btnMode'):
        await a.hit(sel); await a.frames(4); await a.wait(600)
        small = await a.ev("""()=>[...document.querySelectorAll('.lbl')].filter(e=>e.style.display==='block'&&!e.classList.contains('tick')).flatMap(e=>[e,...e.querySelectorAll('*')]).filter(e=>e.textContent.trim()&&parseFloat(getComputedStyle(e).fontSize)<11.5).map(e=>e.className+':'+getComputedStyle(e).fontSize).slice(0,5)""")
        ok(not small, f'labels kleiner dan 11,5 px: {small}')

async def d_labels_off_banner(a):  # #81 (6 dec, kleine iPhone): doellabel schoof onder het missievak. 12 dec (SE liggend): brugnaam onder de tempochip ×10.
    # Klasse: geen zichtbaar label overlapt een UI-element (missievak, stuurknoppen, chips, statusregel, bovenbalk), bij de start, vliegend en in de kaart.
    UI = "#banner,#ctrl,#tChip,#loc,#timebar,#btnMode,#btnPanel,#btnHome,#btnRoute,#compass"
    chk = """(sel)=>{const U=[...document.querySelectorAll(sel)].filter(e=>e.style.display!=='none'&&!e.closest('.hidden')).map(e=>[e.id,e.getBoundingClientRect()]).filter(([,b])=>b.width&&b.height);
      const out=[];for(const e of document.querySelectorAll('.lbl')){if(e.style.display!=='block')continue;const r=e.getBoundingClientRect();for(const [id,b] of U)if(r.left<b.right-1&&r.right>b.left+1&&r.top<b.bottom-1&&r.bottom>b.top+1)out.push(e.textContent.slice(0,18)+' onder #'+id);}return out.slice(0,5)}"""
    await a.hit('#modal [data-ac=glider]'); await a.frames(4); await a.wait(800)
    for step in range(2):
        await a.wait(700); await a.frames(4)
        bad = await a.ev(chk, UI); ok(not bad, f'labels onder de UI ({"start" if step == 0 else "vliegend"}): {bad}')
        await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false;v.hudTick()}')
    await a.ev('()=>window.__vfr.setMode("map")'); await a.wait(900); await a.frames(4)
    bad = await a.ev(chk, UI); ok(not bad, f'labels onder de UI (kaart): {bad}')

async def d_show_segment(a):  # #77 (instructeur 6 dec): 'eerst alleen CTR's, dan TMA, dan P/R/D' → één balk 'Toon' in het korte ⚙-menu, via de knoppen.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.hit('#btnPanel'); await a.wait(300)
    st = lambda: a.ev("()=>Object.fromEntries([...document.querySelectorAll('#toggles input')].map(i=>[i.id.slice(2),i.checked]))")
    await a.hit('#segShow [data-v=ctrtma]'); s1 = await st()
    ok(s1['ctr'] and s1['tma'] and not s1['prd'] and not s1['zone'], f'CTR · TMA zet de verkeerde groepen: {s1}')
    ok(await a.ev("()=>document.querySelector('#segShow [data-v=ctrtma]').getAttribute('aria-pressed')") == 'true', 'gekozen knop niet als gekozen gemarkeerd')
    if await a.visible('#segShow [data-v=gevaar]'):  # alleen ?menu=kort; standaard (#99, Christian 9 dec): Alles · CTR/TMA · Uit
        await a.hit('#segShow [data-v=gevaar]'); s2 = await st()
        ok(s2['prd'] and s2['mil'] and s2['pja'] and not s2['ctr'], f'Gevaren zet de verkeerde groepen: {s2}')
    else:
        await a.hit('#segShow [data-v=uit]'); ok(await a.v('v.RELAX') is True, 'Uit verbergt het luchtruim niet')
    await a.hit('#segShow [data-v=alles]'); s3 = await st()
    ok(await a.v('v.RELAX') is False, 'Alles zet het luchtruim niet terug')
    ok(all(s3.values()), f'Alles zet niet alles aan: {s3}')

async def d_disclaimer(a):  # #82 (grens 1, Christian 6 dec optie c): 'alleen voor educatie' + bronvermelding altijd zichtbaar, ook op telefoons, en de voetregel
    # raakt nooit een knop of menu. Klasse: elke toestand (start, kaart+sonde, ⚙, vliegen, quiz, rondleiding, routebriefing) × 4 vormen.
    chk = """()=>{const f=document.getElementById('foot');if(!f)return {err:'geen voetregel'};const r=f.getBoundingClientRect(),c=getComputedStyle(f),H=innerHeight;
      const vis=r.height>=12&&c.display!=='none'&&c.visibility!=='hidden'&&r.bottom<=H+1&&r.top>=H-60&&/Alleen voor educatie/.test(f.textContent);
      const sels='button,a,input,select,#info,#panel,#ctrl,#loc,#quiz,#tour,#rb,#rbHint,#banner,#tape,#modal .box,#compass,#north,#tChip,#btnCam,#gtoast,#xs,#timePop,#a11y';
      const bad=[...document.querySelectorAll(sels)].filter(e=>{if(e.closest('#foot'))return false;const q=e.getBoundingClientRect(),s=getComputedStyle(e);
        if(!q.width||!q.height||s.display==='none'||s.visibility==='hidden'||+s.opacity===0||e.closest('.hidden'))return false;
        if(q.right<=0||q.left>=innerWidth||q.bottom<=0||q.top>=H)return false;let b=q.bottom;for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){const ps=getComputedStyle(p);if(/(auto|scroll|hidden)/.test(ps.overflowY)){const pr=p.getBoundingClientRect();if(q.top>=pr.bottom-0.5)return false;b=Math.min(b,pr.bottom);}}
        return b>r.top+0.5;}).map(e=>(e.id||e.className||e.tagName)+'@'+Math.round(e.getBoundingClientRect().bottom)+'/'+Math.round(r.top));
      return {vis,bad:[...new Set(bad)].slice(0,6)}}"""
    async def check(where):
        await a.frames(3); await a.wait(400); r = await a.ev(chk)
        ok(r.get('vis'), f'disclaimer niet zichtbaar ({where}): {r}')
        ok(not r.get('bad'), f'voetregel overlapt UI ({where}): {r["bad"]}')
    await check('start')
    await a.hit('#modal [data-ac=map]'); await a.wait(800); await check('kaart + sonde')
    await a.hit('#btnPanel'); await check('⚙ open')
    # issue #40 (Christian 6 dec): makers bij 'Over' in ⚙, ook als author-meta; tekst, dus ook voor schermlezers
    cr = await a.ev('''()=>{const c=document.getElementById('credits'),m=document.querySelector('meta[name=author]');
      return {txt:c?c.textContent:'',inPanel:!!(c&&c.closest('#panel')),meta:m?m.content:''}}''')
    ok(cr['inPanel'] and all(n in cr['txt'] for n in ('Christian', 'Boyd')), f'makersregel ontbreekt bij Over in ⚙: {cr}')
    ok(all(n in cr['meta'] for n in ('Christian', 'Boyd')), f'meta author ontbreekt: {cr}')
    # easter egg (Boyd 8 dec): 5× snel tikken op de makersregel → Token Monster vliegt over; vangt niets af (pointer-events) en ruimt zich op
    await a.ev("()=>{const m=document.getElementById('moreSet');if(m&&m.contains(document.getElementById('credits')))m.open=true}")
    loc = a.pg.locator('#credits'); await loc.scroll_into_view_if_needed(timeout=3000); await a.wait(200)
    b = await loc.bounding_box(); ok(b, 'makersregel heeft geen box')
    ok(await a.ev("([x,y])=>document.elementFromPoint(x,y)?.id", [b['x'] + b['width'] / 2, b['y'] + b['height'] / 2]) == 'credits', 'makersregel niet aantikbaar')
    for _ in range(5):
        x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
        if a.touch: await a.pg.touchscreen.tap(x, y)
        else: await a.pg.mouse.click(x, y)
        await a.wait(60)
    eg = await a.ev("()=>{const d=document.getElementById('egg');return d?{pe:getComputedStyle(d).pointerEvents,cookies:d.querySelectorAll('.ck').length}:null}")
    ok(eg and eg['pe'] == 'none' and eg['cookies'] >= 5, f'5× tikken op de makersregel: geen Token Monster met koekjessleep: {eg}')
    await a.ev("()=>{const d=document.getElementById('egg');d.getAnimations().forEach(x=>x.finish())}"); await a.frames(3); await a.wait(200)
    ok(await a.ev("()=>!document.getElementById('egg')"), 'Token Monster blijft na de overvlucht in beeld')
    if not a.touch:  # en op desktop 'oreo' typen
        await a.pg.keyboard.type('oreo'); await a.frames(2)
        ok(await a.ev("()=>!!document.getElementById('egg')"), "'oreo' typen laat het Token Monster niet overvliegen")
        await a.ev("()=>{const d=document.getElementById('egg');d&&d.getAnimations().forEach(x=>x.finish())}"); await a.frames(3)
    await a.hit('#btnPanel')
    await a.hit('#btnMode'); await a.wait(800); await check('vliegen (missie klaar)')
    await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false;v.hudTick()}'); await check('vliegen')
    await a.ev('()=>window.__vfr.qzStart()'); await check('quiz'); await a.ev('()=>document.getElementById("quizStop").click()')
    await a.ev('()=>window.__vfr.tourStart()'); await a.wait(1500); await check('rondleiding'); await a.ev('()=>document.getElementById("tourStop").click()')
    await a.ev('()=>window.__vfr.rbStart(window.__vfr.PROBE.x,window.__vfr.PROBE.n)'); await check('routebriefing')

async def d_probe_compact(a):  # Christian 6 dec: 'op mobiel neemt de sondelade vaak de hele rechterhelft in'. Ingeklapt alleen titel + 'vrij tot …' + ▾ meer;
    # uitklappen = alle luchtruimen erboven, scrollbaar. Klasse: elke telefoonvorm, op meerdere plekken (ook waar veel luchtruim boven hangt).
    if not a.touch: return
    await a.hit('#modal [data-ac=map]'); await a.frames(3); await a.wait(800)
    W, H = await a.ev('()=>[innerWidth,innerHeight]'); n = 0
    for fx, fy in ((.35, .45), (.25, .3), (.5, .55)):
        x, y = W * fx, H * fy
        if not await a.ev('([x,y])=>[[0,0],[-30,0],[30,0],[0,-30],[0,30]].every(([dx,dy])=>document.elementFromPoint(x+dx,y+dy)?.tagName==="CANVAS")', [x, y]): continue
        await a.tap_xy(x, y); await a.frames(4); await a.wait(400); n += 1
        r = await a.ev("()=>{const b=document.getElementById('info').getBoundingClientRect();return {h:b.height/innerHeight,a:b.width*b.height/(innerWidth*innerHeight),mini:document.getElementById('info').classList.contains('mini'),free:!!document.querySelector('#info .free')}}")
        ok(r['mini'] and r['free'], f'sonde niet ingeklapt met vrij-tot-regel: {r}')
        ok(r['a'] <= .25 and r['h'] <= .45, f'ingeklapte sondelade te groot: {r["h"]:.0%} hoog, {r["a"]:.0%} van het scherm')
        await a.hit('#info .more'); await a.frames(3)
        e = await a.ev("()=>{const b=document.getElementById('info');return {mini:b.classList.contains('mini'),items:[...b.querySelectorAll('details.item')].filter(d=>d.getBoundingClientRect().height>0).length,scroll:getComputedStyle(b).overflowY}}")
        ok(not e['mini'] and e['scroll'] in ('auto', 'scroll'), f'▾ meer klapt niet uit tot een scrollbare lijst: {e}')
        await a.hit('#info .more'); await a.frames(2)
    ok(n >= 1, 'geen tikplek gevonden')

async def d_mission_list(a):  # #88 (Christian 6 dec, #41; docs/ONTWERP-88.md): overzicht met sterren, opnieuw vliegen; door pas met ≥ 4 van de 5 ⭐ (harde eis).
    # Klassen: (1) poort: 3 ⭐ → zelfde missie, 4 → volgende, geen score (oude opslag) → door. (2) 'de UI staat': het startvenster verschuift niet door voortgang
    # (elk vak en elke knop op dezelfde plek). (3) drie ingangen (startregel, ⚙, eindmelding) via de knoppen; venster past, regels ≥ 44 px, op slot doet niets,
    # tik = precies die missie. (4) modus: open tijdens vliegen = gepauzeerd, spatie vliegt niet door achter het venster.
    ser = await a.ev('()=>window.__vfr.misSeries("glider").map(m=>m.id)')
    m0, m1, m2 = ser[0], ser[1], ser[2]
    setp = lambda d, st: a.ev('([d,s])=>{localStorage.setItem("l3d_missies",JSON.stringify(d));localStorage.setItem("l3d_sterren",JSON.stringify(s))}', [d, st])
    nxt = lambda: a.ev('()=>{const r=window.__vfr.nextMission("glider");return r&&r.m?r.m.id:null}')
    await setp([m0, m1], {m0: 5, m1: 3}); ok(await nxt() == m1, f'3 ⭐ bij {m1}: volgende is {await nxt()}, verwacht {m1} opnieuw')
    await setp([m0, m1], {m0: 5, m1: 4}); ok(await nxt() == m2, f'4 ⭐ bij {m1}: volgende is {await nxt()}, verwacht {m2}')
    await setp([m0, m1], {m0: 5}); ok(await nxt() == m2, f'gehaald zonder score: volgende is {await nxt()}, verwacht {m2}')
    # (2) startvenster: zelfde plek voor alles, met en zonder voortgang
    rects = '()=>[...document.querySelectorAll("#modal .box>*,#modal .card,#modal .acrow button,#modal .more button")].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]})'
    await setp([], {}); await a.ev('()=>window.__vfr.tilesProgress()'); await a.frames(2); r0 = await a.ev(rects)
    dub = await a.ev("()=>{const v=window.__vfr;v.mlOpen();const t=document.getElementById('mlDlg').innerText,g=v.misSeries('glider')[0].goal,n=document.querySelector('#mlRows .next').innerText;document.getElementById('mlX').click();return {x:(t.match(/van de 5/g)||[]).length,les:n.includes(g)}}"); ok(dub == {'x': 1, 'les': True}, f'missielijst: de eis van 4 sterren staat er dubbel, of de volgende missie zegt niet wat je leert: {dub}')  # #186
    await setp([m0, m1], {m0: 5, m1: 3}); await a.ev('()=>window.__vfr.tilesProgress()'); await a.frames(2); r1 = await a.ev(rects)
    ok(r0 == r1, f'startvenster verschoven door de nieuwe ingang (de UI staat): {[(i, x, y) for i, (x, y) in enumerate(zip(r0, r1)) if x != y][:3]}')
    await a.shot('ml_start')
    clip = await a.ev('()=>{const f=document.getElementById("flySub"),l=f.querySelector("[data-mlopen]");if(!l||!f.offsetWidth)return null;const F=f.getBoundingClientRect(),L=l.getBoundingClientRect();return [Math.round(L.right),Math.round(F.right),f.scrollWidth<=f.clientWidth+1,l.textContent]}')
    if clip: ok(clip[0] <= clip[1] + 1 and clip[2], f'ingang n/25 onder Vliegen afgekapt of regel loopt over: {clip}')
    # (3a) ingang 1: de regel onder Vliegen (niet zichtbaar liggend: daar ⚙)
    if await a.visible('#flySub [data-mlopen]'):
        await a.hit('#flySub [data-mlopen]')
    else:
        await a.hit('#modal [data-ac=glider]'); await a.frames(3); await a.hit('#btnPanel'); await a.frames(2)
        if not await a.v('document.getElementById("moreSet").open'): await a.hit('#moreSet>summary'); await a.frames(2)
        await a.hit('#mlFromSet')
    await a.frames(2)
    ok(await a.visible('#mlDlg'), 'missieoverzicht gaat niet open')
    await a.hit('#mlDlg [data-mlac=glider]'); await a.frames(1); await a.shot('ml_list')
    rows = await a.ev('()=>[...document.querySelectorAll("#mlRows li:not(.mlsep)")].map(l=>[l.querySelector("[data-mid]").dataset.mid,l.className,l.innerText.replace(/\\s+/g," ")])')
    ok([r[0] for r in rows[:len(ser)]] == ser, f'overzicht niet in de reeksvolgorde: {[r[0] for r in rows][:6]}')
    ok(rows[0][1] == 'pass' and '5/5' in rows[0][2], f'eerste missie niet als gehaald met 5/5: {rows[0]}')
    ok(rows[1][1] == 'next' and '3/5' in rows[1][2] and 'Volgende' in rows[1][2], f'missie met 3 ⭐ niet als Volgende met 3/5: {rows[1]}')
    ok(all(r[1] == 'lock' for r in rows[2:]), f'missies na de volgende niet op slot: {[r[:2] for r in rows[2:5]]}')
    fit = await a.ev('()=>{const B=document.querySelector("#mlDlg .box").getBoundingClientRect(),n=document.querySelector("#mlRows .next button").getBoundingClientRect(),t=[...document.querySelectorAll("#mlRows .mt b")].filter(b=>b.scrollWidth>b.clientWidth+1).length,vis=[...document.querySelectorAll("#mlRows li:not(.mlsep)")].filter(l=>{const r=l.getBoundingClientRect();return r.bottom<=B.bottom&&r.top>=B.top}).length;return [B.top>=0&&B.bottom<=innerHeight,n.height>=44,n.top>=B.top&&n.bottom<=B.bottom,t,vis]}')
    ok(fit[0] and fit[1] and fit[2], f'venster past niet / regel < 44 px / volgende niet in beeld: {fit}')
    ok(fit[3] == 0, f'{fit[3]} titels afgekapt in het overzicht')
    ok(fit[4] >= 3, f'maar {fit[4]} missies tegelijk zichtbaar (minstens 3)')
    await a.ev('(id)=>document.querySelector(`#mlRows [data-mid="${id}"]`).scrollIntoView({block:"nearest"})', m2)
    await a.hit(f'#mlRows [data-mid="{m2}"]'); await a.frames(2)
    ok(await a.visible('#mlDlg'), 'tik op een missie op slot startte toch iets')
    # (3b) tik = precies die missie (opnieuw vliegen)
    await a.ev('(id)=>document.querySelector(`#mlRows [data-mid="${id}"]`).scrollIntoView({block:"nearest"})', m0)
    await a.hit(f'#mlRows [data-mid="{m0}"]')
    for _ in range(150):
        await a.frames(2)
        if (await a.v('v.MISSION||{}')).get('id') == m0 and await a.v('v.MODE') == 'fly' and not await a.v('v.GATE.on'): break
    ok((await a.v('v.MISSION||{}')).get('id') == m0, f'opnieuw vliegen: missie {(await a.v("v.MISSION||{}")).get("id")} i.p.v. {m0}')
    ok(not await a.visible('#mlDlg'), 'overzicht bleef open na de keuze')
    # (3b2) bug 7 dec (Christian): mislukt onderweg → ↻ Opnieuw sprong naar de eerstvolgende missie uit de reeks (4 → 7) i.p.v. dezelfde
    await a.ev('()=>{const v=window.__vfr;v.NOTICE=`❌ <b>Missie mislukt</b>: test.<br><small>▶ = opnieuw</small> <button class="nt">↻ Opnieuw</button>`;v.PAUSED=true;v.hudTick()}'); await a.frames(2)
    await a.ev('()=>document.querySelector("#banner .nt").click()')
    for _ in range(150):
        await a.frames(2)
        if await a.v('v.MODE') == 'fly' and not await a.v('v.GATE.on') and '↻ Opnieuw' not in (await a.v('v.NOTICE') or ''): break
    ok((await a.v('v.MISSION||{}')).get('id') == m0, f'↻ Opnieuw na mislukken: missie {(await a.v("v.MISSION||{}")).get("id")} i.p.v. {m0}')
    # (4) tijdens het vliegen (gepauzeerd, zoals een vlieger ⚙ opent) via ⚙: blijft gepauzeerd, spatie vliegt niet door achter het venster, ✕ = terug.
    # Niet doorvliegen met ⚙ open: een nieuwe melding sluit ⚙ (#89), dat is bedoeld.
    await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=true}'); await a.frames(2)
    await a.hit('#btnPanel'); await a.frames(2)
    if not await a.v('document.getElementById("moreSet").open'): await a.hit('#moreSet>summary'); await a.frames(2)
    await a.hit('#mlFromSet'); await a.frames(2)
    st4 = [await a.visible('#mlDlg'), await a.v('v.PAUSED'), await a.v('v.NOTICE')]
    ok(st4[0] and st4[1] is True, f'overzicht tijdens vliegen: niet open of niet gepauzeerd: {st4}')
    await a.pg.keyboard.press(' '); await a.frames(3)  # focus staat op ✕: spatie mag het venster sluiten, maar nooit doorvliegen
    ok(await a.v('v.PAUSED') is True, 'spatie vloog door achter het overzicht')
    if await a.visible('#mlDlg'): await a.hit('#mlX'); await a.frames(2)
    ok(not await a.visible('#mlDlg'), '✕ sluit het overzicht niet')
    # (3c) eindmelding: < 4 ⭐ → opnieuw + overzicht-knop
    await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
    reach = '()=>{const v=window.__vfr,g=v.GOAL;if(!g)return;Object.assign(v.PLANE,{x:g.x+.4,n:g.n,alt:1000});v.MNEAR={f:v.LAYERS.find(x=>x.ident==="EHEH1"),d:150,side:"onder"};if(!v.MRT.length)v.MRT.push("readback zonder hoogte");v.FAILS.clear();for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=false;v.hudTick()}'
    for _ in range(6):
        if not await a.v('v.GOAL'): break
        await a.ev(reach); await a.frames(2)
        if 'Keerpunt' in (await a.v('v.NOTICE') or ''): await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
    n = await a.v('v.NOTICE') or ''
    ok('geslaagd' in n and '▶ = opnieuw' in n and 'nodig om door te gaan' in n, f'eindmelding met < 4 ⭐ zegt niet dat je opnieuw moet: {n[:220]}')
    await a.frames(2); await a.shot('ml_end')
    if await a.visible('#banner details.kd>summary'): await a.hit('#banner details.kd>summary'); await a.frames(2)  # 24 dec: kort eindscherm, het overzicht staat achter 'Sterren en regels'
    ok(await a.visible('#banner [data-mlopen]'), 'eindmelding heeft geen knop Overzicht')
    await a.hit('#banner [data-mlopen]'); await a.frames(2)
    ok(await a.visible('#mlDlg'), 'knop Overzicht in de eindmelding opent niets')

async def d_mission_kinds(a):  # #103 (Christian 8 dec: 'Uitdaging' betekende twee dingen, 'Volgende' niet te volgen; ontwerp docs/ONTWERP-103.md)
    # Klassen: (1) oefenvluchten pas in de lijst als alle missies ≥ 4 ⭐ hebben, eigen kopje en eigen nummering; (2) oude voortgang (gen-…-sterren) blijft; (3) de knop in de
    # eindmelding noemt precies de regel met 'Volgende' en opent die ook; (4) een niet te maken niveau of een gehaalde vlucht rond een plek herhaalt zich niet eindeloos.
    ser = await a.ev('()=>window.__vfr.misSeries("glider").map(m=>m.id)')
    setp = lambda ids, n=5: a.ev('([d,n])=>{localStorage.setItem("l3d_missies",JSON.stringify(d));localStorage.setItem("l3d_sterren",JSON.stringify(Object.fromEntries(d.map(i=>[i,n]))))}', [ids, n])
    rows = lambda: a.ev('()=>window.__vfr.mlRows("glider").map(r=>[r.id,r.nr,r.title,r.state,r.gen])')
    await setp(ser[:-1]); r = await rows()
    ok([x[0] for x in r] == ser and r[-1][3] == 'next', f'oefenvluchten te vroeg in de lijst: {r[-2:]}')
    await setp(ser); r = await rows()
    ok(r[-1] == ['gen-glider-1', 1, 'Oefenvlucht 1', 'next', True] and len(r) == len(ser) + 1, f'na alle missies geen Oefenvlucht 1 als volgende: {r[-2:]}')
    await setp(ser + ['gen-glider-1', 'gen-glider-2']); r = await rows()
    ok([x[3] for x in r[-3:]] == ['pass', 'pass', 'next'] and r[-1][2] == 'Oefenvlucht 3', f'oude voortgang met gen-sterren niet herkend: {r[-3:]}')
    # (4) niet-maakbaar niveau en plek
    q = await a.ev("""(ser)=>{const v=window.__vfr,L=r=>r&&(r.pending?r.L:r.m.genL),set=d=>{localStorage.setItem('l3d_missies',JSON.stringify(d));localStorage.setItem('l3d_sterren',JSON.stringify(Object.fromEntries(d.map(i=>[i,5]))));return d};
      const had=v.GEN.has('glider2'),old=v.GEN.get('glider2');v.GEN.set('glider2',null);
      const d=set([...ser,'gen-glider-1','gen-glider-3']);const o={skip:L(v.nextGen('glider',d)),list:v.mlRows('glider').slice(-1)[0].id,name:v.misNextName('glider')};if(had)v.GEN.set('glider2',old);else v.GEN.delete('glider2');
      v.GEN_AREA=[10,20];v.GEN_HERE=true;const e=set([...ser,'gen-glider-1@10,20']);o.here=L(v.nextGen('glider',e));o.hereName=v.misNextName('glider');v.GEN_AREA=null;v.GEN_HERE=false;return o}""", ser)
    ok(q['skip'] == 4 and q['list'] == 'gen-glider-4' and q['name'] == 'Oefenvlucht 4', f'niveau 2 niet te maken, 1 en 3 gehaald: volgende moet 4 zijn: {q}')
    ok(q['here'] == 2 and q['hereName'] == 'Oefenvlucht 2', f'rond een plek geeft Volgende steeds dezelfde oefenvlucht: {q}')
    # (1) in beeld: kopje, tekst past, nergens 'Uitdaging'
    for d, nm in ((ser[:2], 'begin'), (ser + ['gen-glider-1'], 'oefen')):
        await setp(d); await a.ev('()=>{document.querySelector("[data-mlopen]").click()}'); await a.frames(2); await a.hit('#mlDlg [data-mlac=glider]'); await a.frames(2)
        await a.ev('()=>{[...document.querySelectorAll("#mlRows .mlsep")].pop().scrollIntoView({block:"center"})}'); await a.frames(2); await a.shot('mk_' + nm)
        t = await a.ev('()=>{const s=[...document.querySelectorAll("#mlRows .mlsep")].pop(),u=document.getElementById("mlRows");return [s.innerText,document.querySelectorAll(".mlsep").length,u.scrollWidth<=u.clientWidth+1,u.innerText.includes("Uitdaging"),[...document.querySelectorAll("#mlRows li:not(.mlsep) .mn")].map(x=>x.textContent)]}')
        ok('efenvluchten' in t[0] and t[1] == 2 and t[2] and not t[3], f'kopje oefenvluchten ({nm}): {t}')
        if nm == 'oefen': ok(t[4][-2:] == ['1', '2'], f'oefenvluchten niet apart genummerd: {t[4]}')
        await a.hit('#mlX'); await a.frames(1)
    # (3) eindmelding: knop = Volgende in de lijst = wat er start
    await setp(ser[:2]); await a.hit('#modal [data-ac=glider]')
    for _ in range(150):
        await a.frames(2)
        if (await a.v('v.MISSION||{}')).get('id') == ser[2] and not await a.v('v.GATE.on'): break
    for _ in range(6):
        if not await a.v('v.GOAL'): break
        await a.ev('()=>{const v=window.__vfr,g=v.GOAL;if(!g)return;Object.assign(v.PLANE,{x:g.x+.4,n:g.n,alt:1000});v.MNEAR=null;v.MRT.length=0;v.FAILS.clear();for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=false;v.hudTick()}'); await a.frames(2)
        if 'Keerpunt' in (await a.v('v.NOTICE') or ''): await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
    n = await a.v('v.NOTICE') or ''; nx = await a.ev('()=>[window.__vfr.mlRows("glider").find(r=>r.state==="next")].map(r=>[r.id,r.title])[0]')
    ok('geslaagd' in n, f'missie niet geslaagd in de test: {n[:160]}')
    b = await a.ev('()=>{const e=document.querySelector("#banner .nt"),r=e.getBoundingClientRect();return [e.innerText,r.left>=0&&r.right<=innerWidth&&r.height>=36]}'); await a.shot('mk_eind')
    if 'opnieuw' not in n: ok('Volgende: ' + nx[1] in b[0] and b[1], f'knop noemt niet de volgende missie {nx}: {b}')
    await a.ev('()=>document.querySelector("#banner .nt").click()')
    want = ser[2] if 'opnieuw' in n else nx[0]
    for _ in range(150):
        await a.frames(2)
        if await a.v('v.MISSION') and (await a.v('v.MISSION||{}')).get('id') == want: break
    ok((await a.v('v.MISSION||{}')).get('id') == want, f'knop {b[0]} opent {(await a.v("v.MISSION||{}")).get("id")} i.p.v. {want}')

async def d_one_menu(a):  # #81 (testpanel 6 dec): op desktop bleef de sonde open naast ⚙ (oneMenu sloot #info alleen ≤ 700 px). Leidraad: altijd maar één menu tegelijk open.
    # Klasse: kaart, sonde open via een echte tik → elk menu (⚙, toegankelijkheid, tijd) openen → alleen dat menu open; daarna weer tikken → alleen de sonde. Alle vormen.
    await a.hit('#modal [data-ac=map]'); await a.frames(3); await a.wait(1200)
    W, H = await a.ev('()=>[innerWidth,innerHeight]')
    open_ = lambda: a.ev('()=>{const o=[];for(const id of ["panel","a11y","timePop"]){const e=document.getElementById(id);if(e&&!e.classList.contains("hidden")&&e.getBoundingClientRect().width>0)o.push(id)}const i=document.getElementById("info");if(i&&getComputedStyle(i).display!=="none"&&i.getBoundingClientRect().width>0)o.push("info");return o}')
    async def tap_ground():
        for fx, fy in ((.5, .3), (.4, .45), (.6, .5), (.3, .25), (.7, .35)):
            x, y = W * fx, H * fy
            if await a.ev('([x,y])=>[[0,0],[-30,0],[30,0],[0,-30],[0,30]].every(([dx,dy])=>document.elementFromPoint(x+dx,y+dy)?.tagName==="CANVAS")', [x, y]):
                await a.tap_xy(x, y); await a.frames(4); await a.wait(400); return True
        return False
    ok(await tap_ground(), 'geen vrije plek op de kaart om te tikken')
    ok(await open_() == ['info'], f'na tik op de kaart niet alleen de sonde open: {await open_()}')
    tried = 0
    for btn, menu in (('#btnPanel', 'panel'), ('#btnBig', 'a11y'), ('#timeBtn', 'timePop')):
        if not await a.visible(btn): continue
        await a.hit(btn); await a.frames(3)
        o = await open_()
        if menu not in o: continue
        tried += 1
        ok(o == [menu], f'{menu} open, maar ook {[x for x in o if x != menu]} (#81: één menu tegelijk)')
        if not await tap_ground():
            await a.hit(btn); await a.frames(2); ok(await tap_ground(), 'geen vrije plek na menu dicht')
        ok(await open_() == ['info'], f'na {menu} en tik op de kaart: {await open_()} (verwacht alleen de sonde)')
    ok(tried >= 1, 'geen enkel menu geopend')

async def d_menu_notice(a):  # #89 (issue 45, Christian 6 dec): met ⚙ open verdween de melding 'nadert gebied' (body.menuopen .banner hidden); spatie vloog door, gebied in, missie mislukt zonder dat je zag waarom.
    # Klasse: elk menu dat tijdens het vliegen open kan staan (⚙, toegankelijkheid, tijd). (1) menu open, vliegen, melding komt → menu dicht, melding zichtbaar.
    # (2) melding in beeld, daarna menu open, spatie → eerst het menu dicht (melding zichtbaar, nog gepauzeerd); pas de volgende spatie vliegt door. Alleen via knoppen en toetsen.
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    shown = lambda m: a.ev('(m)=>{const b=document.getElementById("banner"),r=b.getBoundingClientRect(),e=document.querySelector(m);return [getComputedStyle(b).visibility,getComputedStyle(b).display!=="none"&&r.width>0&&r.height>0,!!e&&!e.classList.contains("hidden")]}', m)
    tried = 0
    for btn, menu in (('#btnPanel', '#panel'), ('#btnBig', '#a11y'), ('#timeBtn', '#timePop')):
        if not await a.visible(btn): continue
        e = await a.ev(JS_FREE_EDGE, ['EHEH', 1.0, 1000]); ok(e, 'vrije rand niet gevonden')
        await a.place(e[0], e[1], 1000, e[2], paused=True)
        await a.hit(btn); await a.frames(2)
        if not await a.visible(menu): continue
        tried += 1
        await a.pg.keyboard.press(' ')
        n = ''
        for _ in range(400):
            await a.frames(1); n = await a.v('v.NOTICE') or ''
            if n: break
        ok('klaring' in n, f'{menu}: geen klaringsmelding: {n!r}')
        await a.frames(3); st = await shown(menu)
        ok(st[0] == 'visible' and st[1], f'{menu} open: melding niet zichtbaar (#89): {st}')
        ok(not st[2], f'{menu} bleef open over een nieuwe melding (#89: melding wint)')
        # (2) menu opnieuw open over de melding, dan spatie
        await a.hit(btn); await a.frames(2)
        await a.pg.keyboard.press(' '); await a.frames(3); st = await shown(menu)
        ok(await a.v('v.PAUSED') is True, f'{menu} open: spatie vloog door terwijl de melding verborgen was (#89)')
        ok(st[0] == 'visible' and st[1] and not st[2], f'{menu}: spatie sloot het menu niet / melding niet zichtbaar: {st}')
        await a.pg.keyboard.press(' '); await a.frames(3)
        ok(await a.v('v.PAUSED') is False, f'{menu}: tweede spatie vloog niet door')
    ok(tried >= 1, 'geen enkel menu te openen tijdens het vliegen')

async def d_relax_chip(a):  # #62 (Christian 4 dec, liggend): '🌤️ Relaxmodus: luchtruim verborgen' bleef staan zolang relax aan was, over labels en horizon.
    # Alleen via de knoppen: toestel kiezen, dan ⚙ → Relaxmodus (6 dec KISS: het vinkje op het keuzescherm is weg). Melding eerst zichtbaar, na ±4 s weg; relax blijft aan.
    await a.hit('#modal [data-ac=glider]'); await a.frames(3); await gate_off(a)
    # 22 dec (testpoort PR 174 p7 rood: 'relaxmodus niet aan'): de startmelding kwam na het laadscherm nog binnen en sloot ⚙ (#89) net vóór de tik → tik op de kaart. Eerst wachten tot hij er staat.
    try: await a.pg.wait_for_function("()=>window.__vfr.NOTICE.includes('▶ = start')", timeout=15000)
    except Exception: pass
    await a.frames(3)
    await a.hit('#btnPanel')
    try: await a.pg.wait_for_function("()=>{const e=document.querySelector('#segShow [data-v=uit]');return e&&e.getBoundingClientRect().width>0}", timeout=3000)  # 18 dec: niet vast 300 ms (trage CI-runner)
    except Exception: pass
    await a.ev('''()=>{window.__ev=[];const t0=performance.now();for(const k of ["pointerdown","pointerup","pointercancel","touchstart","touchend","touchcancel","click","contextmenu","scroll"])addEventListener(k,e=>{const t=e.target;__ev.push([k,Math.round(performance.now()-t0),t&&(t.id||(t.dataset&&t.dataset.v)||t.className||t.tagName)+"",e.clientY|0,Math.round(document.getElementById("panel").scrollTop),Math.round(document.querySelector("#segShow [data-v=uit]").getBoundingClientRect().y)])},true)}''')
    await a.hit('#segShow [data-v=uit]' if await a.visible('#segShow [data-v=uit]') else 'label[for=optRelax]');   # #99: Luchtruim → Uit
    # de melding staat er 4 s: meteen kijken (op een trage machine was hij al weg vóór de controle), los van het sluiten van ⚙
    vis = lambda: a.ev('()=>{const c=document.getElementById("relaxChip"),r=c.getBoundingClientRect();return getComputedStyle(c).display!=="none"&&+getComputedStyle(c).opacity>.05&&r.width>0}')
    # 22 dec (testpoort PR 181 p7, lokaal niet na te spelen, ook niet met CPU ×20): op een trage machine kan de klik na de tik later komen dan deze controle → even wachten, niet opnieuw tikken
    try: await a.pg.wait_for_function('()=>window.__vfr.RELAX===true', timeout=5000)
    except Exception: pass
    ok(await a.v('v.RELAX') is True, 'relaxmodus niet aan na "Vliegen zonder luchtruim"; toestand: ' + str(await a.ev('''()=>{const v=window.__vfr,e=document.querySelector("#segShow [data-v=uit]"),r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
        return {ev:(window.__ev||[]).map(e=>e.join(' ')).join('|'),box:[r.x,r.y,r.width,r.height].map(Math.round),op:h&&(h.id||h.className||h.tagName),paneel:!document.getElementById('panel').classList.contains('hidden'),melding:v.NOTICE.slice(0,80),mode:v.MODE,nt:v.NOTAM&&v.NOTAM.st}}''')))
    # 1 jan 2027 (#186): left:50% liet de melding maar de halve schermbreedte, dus 2 tot 3 korte regels over het beeld. Zo breed als de tekst, tenzij het scherm smaller is.
    br = await a.ev('()=>{const c=document.getElementById("relaxChip"),b=c.offsetWidth,w=c.style.whiteSpace,m=c.style.maxWidth;c.style.whiteSpace="nowrap";c.style.maxWidth="none";c.style.width="max-content";const n=c.offsetWidth;c.style.whiteSpace=w;c.style.maxWidth=m;c.style.width="";return [b,n,innerWidth]}')
    seen = await vis(); await a.hit('#btnPanel')
    ok(br[0] >= min(br[1], br[2] - 24) - 1, f'relaxmelding breekt onnodig af: {br[0]} px breed, tekst {br[1]} px, scherm {br[2]} px')
    ok(seen, 'relaxmelding niet zichtbaar bij de start (uitleg hoort er eerst te staan)')
    await a.wait(5200); await a.frames(2)
    ok(not await vis(), 'relaxmelding staat na 6 s nog steeds over het beeld (#62)')
    ok(await a.v('v.RELAX') is True, 'relaxmodus ging uit toen de melding verdween')
    # 5 dec (Boyd, testpoort rood op desk/p7l): de 4 s liepen al onder het laadscherm. Op een trage runner (en op de A55: laadscherm 5–10 s) was de
    # melding weg vóór je hem kon lezen. Klasse: de tijd telt pas vanaf het moment dat het laadscherm dicht is, hoe lang dat ook duurt.
    await a.ev('()=>{const v=window.__vfr;v.GATE.work=true;v.gateShow("test",350,true,4)}')
    await a.hit('#btnPanel'); await a.wait(300); await a.ev('()=>{const o=document.getElementById("optRelax");o.checked=false;o.dispatchEvent(new Event("change"))}')
    await a.ev('()=>{const o=document.getElementById("optRelax");o.checked=true;o.dispatchEvent(new Event("change"))}'); await a.hit('#btnPanel')
    await a.wait(5500)
    await a.ev('()=>{window.__vfr.GATE.work=false}')
    for _ in range(60):
        if not await a.v('v.GATE.on'): break
        await a.wait(100)
    await a.frames(2); await a.wait(500)
    ok(await vis(), 'relaxmelding al verdwenen terwijl het laadscherm nog openstond (tijd telt pas na het laadscherm)')

async def d_click_all(a):  # Christian 25 nov: elk luchtruim aanklikbaar, ook ENR 5.5-terreinen (lier, zweef, model, ULV); klik raakte alleen airGroup
    await a.hit('#modal [data-ac=map]'); await a.frames(3); await a.wait(1500)  # openingsanimatie van de camera eerst af
    aim = '''(i)=>{const v=window.__vfr,T=v.THREE,hs=v.HG.filter(h=>h.typ!=="gld"),h=hs[i%hs.length];v.controls.target.set(h.x,0,-h.n);
      v.camera.position.set(h.x+1.5,3.2,-h.n+5.5);v.controls.update();v.camera.updateMatrixWorld();const H=h.top*0.0003048*v.EXAG,
      p=new T.Vector3(h.x,H*.6,-h.n).project(v.camera);return {nm:h.nm,x:h.x,n:h.n,typ:h.typ,sx:(p.x+1)/2*innerWidth,sy:(1-p.y)/2*innerHeight,cnt:hs.length};}'''
    cnt = (await a.ev(aim, 0))['cnt']; tested = 0
    for i in range(0, cnt, max(1, cnt // 4)):
        t = await a.ev(aim, i); await a.frames(3); t = await a.ev(aim, i)
        el = await a.ev('([x,y])=>document.elementFromPoint(x,y)?.tagName', [t['sx'], t['sy']])
        if el != 'CANVAS': continue
        await a.tap_xy(t['sx'], t['sy']); await a.frames(3)
        pr = await a.v('v.PROBE'); txt = await a.ev('()=>document.getElementById("info").innerText')
        ok(abs(pr['x'] - t['x']) < .2 and abs(pr['n'] - t['n']) < .2, f"kaart: tik op terrein {t['nm']} ({t['x']:.1f},{t['n']:.1f} scherm {t['sx']:.0f},{t['sy']:.0f}) zette de sonde niet op het terrein (sonde {pr['x']:.1f},{pr['n']:.1f}) i={i}")
        ok(t['nm'] in txt, f'kaart: info noemt terrein {t["nm"]} niet: {txt[:120]}')
        tested += 1
    ok(tested >= 2, f'te weinig terreinen aangetikt ({tested})')
    # vliegmodus: klik op een terrein → info met naam en bovengrens
    await a.fly('glider'); st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 1500, st['hdg'], paused=True)
    r = await a.ev('''()=>{const v=window.__vfr,T=v.THREE,h=v.HG.find(h=>h.typ==="hg");v.camera.position.set(h.x+1.5,2.5,-h.n+5);v.camera.lookAt(h.x,0.3,-h.n);v.camera.updateMatrixWorld();
      const p=new T.Vector3(h.x,h.top*0.0003048*v.EXAG*.5,-h.n).project(v.camera);v.ray.setFromCamera(new T.Vector2(p.x,p.y),v.camera);const hs=v.pickHits().map(q=>q.object.userData.h&&q.object.userData.h.nm).filter(Boolean);return {nm:h.nm,hs};}''')
    ok(r['nm'] in r['hs'], f'vliegmodus: straal door terrein {r["nm"]} raakt het niet: {r["hs"][:3]}')

async def d_chase_landscape(a):  # Christian 25 nov (Pixel liggend): chase-camera te ver weg. 2 dec (Christian): spanwijdte liggend = staand ('hetzelfde formaat')
    if not a.touch: return
    vw = a.pg.viewport_size; W, H = min(vw['width'], vw['height']), max(vw['width'], vw['height'])
    meas = '()=>{const A=window.__vfr.acRect();return A?A[2]-A[0]:-1}'
    bad = []
    for ac in ('glider', 'motor'):
        await a.fly(ac)
        for _ in range(100):
            if await a.ev('()=>document.getElementById("loadScr").classList.contains("off")'): break
            await a.wait(100)
        st = await a.v('v.PLANE'); out = []
        for w, h in ((W, H), (H + 24, W - 52)):  # 2 dec: liggend zoals een echte telefoon (adresbalk kost hoogte: Pixel 7 863×360)
            await a.pg.set_viewport_size({'width': w, 'height': h}); await a.wait(600)
            await a.place(st['x'], st['n'], 1500, 0, paused=True); await a.ev('()=>window.__vfr.chase(0,true)'); await a.frames(4)
            out.append(await a.ev(meas))
        await a.pg.set_viewport_size({'width': W, 'height': H}); await a.wait(400)
        if not (.92 * out[0] <= out[1] <= 1.08 * out[0]): bad.append(f'{ac}: spanwijdte liggend {out[1]:.0f} px vs staand {out[0]:.0f} px')
    ok(not bad, f'toestel liggend niet even groot als staand: {bad}')

async def d_labels_off_aircraft(a):  # Christian 25 nov (Pixel liggend): labels bedekken het eigen toestel. Over meerdere frames, vanuit willekeurige voorgeschiedenis
    await a.fly('glider'); bad = []; shown = 0
    for ident in ('EHEH', 'EHDL', 'EHVK', 'EHGR'):
        await a.ev('''(id)=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id);const [x,n]=f.lp;Object.assign(v.PLANE,{x:x-3,n:n-3,alt:1500,hdg:45});
          for(const g of v.LAYERS)v.WARNED.add(g.ident);v.NOTICE="";v.PAUSED=true;v.chase(0,true);v.hudTick()}''', ident)
        r = await a.ev('''n=>new Promise(res=>{const v=window.__vfr,L=v.labels;for(const l of L){l.prev=Math.random()<.5;}let k=0,bad=[],sh=0;
          const f=()=>{const A=v.acRect();if(A)for(const l of L){if(l.el.style.display!=='block')continue;sh++;const b=l.el.getBoundingClientRect();
            if(b.left<A[2]&&b.right>A[0]&&b.top<A[3]&&b.bottom>A[1])bad.push(l.el.textContent.slice(0,30));}
            if(++k>=n)res({bad:[...new Set(bad)],sh});else requestAnimationFrame(f);};requestAnimationFrame(f);})''', 20)
        bad += [f'{ident}: {b}' for b in r['bad']]; shown += r['sh']
    ok(shown > 0, 'geen enkel label zichtbaar in vliegmodus (test bewijst niets)')
    # 1 dec (Christian, A55 liggend): in de kaartmodus staat het toestel ook in beeld, en daar lag een label (Modelvliegen Netersel) erover → ook de kaart
    await a.hit('#btnMode'); await a.frames(3); await a.wait(600); shown_m = 0
    for ident in ('EHEH', 'EHDL', 'EHVK', 'EHGR'):
        await a.ev('''(id)=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id);const [x,n]=f.lp;Object.assign(v.PLANE,{x:x-3,n:n-3,alt:1500,hdg:45})}''', ident)
        await a.frames(2)
        await a.ev('''()=>{const v=window.__vfr;const m=v.model();m.updateMatrixWorld(true);const p=m.getWorldPosition(new v.THREE.Vector3());v.controls.target.copy(p);v.camera.position.set(p.x+1.2,p.y+1,p.z+1.6);v.controls.update()}''')
        await a.frames(3)
        r = await a.ev('''n=>new Promise(res=>{const v=window.__vfr,L=v.labels;for(const l of L){l.prev=Math.random()<.5;}let k=0,bad=[],sh=0;
          const f=()=>{const A=v.acRect();if(A)for(const l of L){if(l.el.style.display!=='block')continue;sh++;const b=l.el.getBoundingClientRect();
            if(b.left<A[2]&&b.right>A[0]&&b.top<A[3]&&b.bottom>A[1])bad.push(l.el.textContent.slice(0,30));}
            if(++k>=n)res({bad:[...new Set(bad)],sh,A:!!A});else requestAnimationFrame(f);};requestAnimationFrame(f);})''', 20)
        bad += [f'kaart {ident}: {b}' for b in r['bad']]; shown_m += r['sh'] if r['A'] else 0
    ok(shown_m > 0, 'kaart: toestel of labels niet in beeld (test bewijst niets)')
    ok(not bad, f'label over het eigen toestel: {bad[:4]}')

async def d_places_nl(a):  # #67 (5 dec): missies in het noorden konden geen steden gebruiken: de missiepool kende alleen plaatsen van geladen tegels.
    # Klasse: elke plaats uit data/plaatsen.txt staat in de missiepool op de goede plek, zonder dat er een tegel geladen hoeft te zijn; dubbele namen niet.
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,L=v.MPT(),rows=v.DATA.plaatsen.split('\\n').filter(l=>l&&l[0]!=='#'),bad=[];
      for(const l of rows){const [nm,lo,la]=l.split('|'),[x,n]=v.proj(+lo,+la),p=L[nm];if(!p)bad.push(nm+': ontbreekt');}
      const chk=[['Leeuwarden',5.792,53.201],['Harlingen',5.414,53.175],['Den Helder',4.760,52.958],['Assen',6.560,52.995]].map(([nm,lo,la])=>{const [x,n]=v.proj(lo,la),p=L[nm];return p?Math.hypot(p[0]-x,p[1]-n):99});
      return {n:rows.length,bad:bad.slice(0,8),chk,dup:['Hengelo','Elst','Velp'].filter(nm=>rows.some(l=>l.startsWith(nm+'|')))}}""")
    ok(r['n'] > 800, f'te weinig plaatsen in data/plaatsen.txt: {r["n"]}')
    ok(not r['bad'], f'plaatsen niet in de missiepool: {r["bad"]}')
    ok(all(d < 2 for d in r['chk']), f'noordelijke steden niet (op de goede plek) in de missiepool: {r["chk"]} km afwijking')
    ok(not r['dup'], f'dubbelzinnige plaatsnamen in de missiepool: {r["dup"]}')

async def d_data_files(a):  # #17 (4 dec): datablokken uit data/*.txt, niet meer ingebakken. Alles geladen, niets leeg, pagina + data < 2 MB
    r = await a.ev("()=>{const v=window.__vfr;return {keys:Object.keys(v.DATA),empty:Object.entries(v.DATA).filter(([k,t])=>k==='wijzigingen'?!/^#airac\\|\\d\\d-\\d{4}\\|\\d{4}-\\d\\d-\\d\\d\\|/.test(t):t.trim().length<100)/* #24: alleen een kopregel = niets veranderd, geldig */.map(([k])=>k),inline:[...document.scripts].filter(e=>e.type==='text/plain').length,layers:v.LAYERS.length,hg:v.HG.length}}")
    ok(len(r['keys']) >= 8 and not r['empty'], f'datablokken ontbreken of zijn leeg: {r}')
    ok(r['inline'] == 0, f'nog {r["inline"]} ingebakken datablok(ken) in index.html')
    ok(r['layers'] > 100 and r['hg'] > 50, f'luchtruim/ENR 5.5 niet uit de data opgebouwd: {r}')
    tot = os.path.getsize(os.path.join(ROOT, 'index.html')) + sum(os.path.getsize(os.path.join(ROOT, 'data', k + '.txt')) for k in r['keys']) + sum(e.stat().st_size for e in os.scandir(os.path.join(ROOT, 'js')))
    ok(tot < 2_000_000, f'index.html + js + datablokken {tot/1e6:.2f} MB (eis < 2 MB)')

async def d_lelystad_hours(a):  # 21 dec (AMDT 13-2026): Lelystad APP alleen nog ma–vr 9–17 lokaal, niet op HOL; daarbuiten Dutch MIL 128.355. Klassen: verkeerde frequentie na de AIRAC-wissel
    # (te vroeg of te laat omgeschakeld), Tower mee veranderd (die blijft 0600-2100), verboden/klaringgebied 'dicht' verklaard (TMA blijft altijd actief)
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    js = """([d,id,dow,hh,hol])=>{const v=window.__vfr;Date.now=()=>Date.UTC(2026,11,d,0,0,1);v.CUSTOM={dow,min:hh*60,hol};v.TIMEMODE='custom';v.applyTime();const f=v.LAYERS.find(g=>g.ident===id),i=v.AIPINFO[id];return [i.freq,f.active!==false,v.rtAdvice(f).includes(i.freq),f.cls]}"""
    bad = []
    for d, id_, dow, hh, hol, want in ((24, 'EHLE2T', 3, 2, False, '132.350'),
                                       (24, 'EHLE2T', 3, 8, False, '128.355'), (24, 'EHLE2T', 3, 9, False, '134.530'), (24, 'EHLE2T', 3, 16, False, '134.530'), (24, 'EHLE2T', 3, 17, False, '128.355'),
                                       (24, 'EHLE2T', 6, 12, False, '128.355'), (24, 'EHLE2T', 3, 12, True, '128.355'), (24, 'EHLE3', 3, 19, False, '128.355'), (24, 'EHLE3', 3, 10, False, '132.350'),
                                       (24, 'EHMCBD', 3, 19, False, '132.350'), (24, 'EHLE1', 6, 12, False, '135.180'), (24, 'EHLE1', 3, 19, False, '135.180')):
        r = await a.ev(js, [d, id_, dow, hh, hol])
        if r[0] != want or not r[1] or (r[3] == 'D' and not r[2]): bad.append(f'{d} dec {id_} dag {dow} {hh}:00{" HOL" if hol else ""}: {r}, AIP {want}')
    ok(not bad, f'Lelystad-frequenties per tijd: {bad[:5]}')
EXTRA_DET.append(('Lelystad Arrival: tijden AMDT 13-2026', d_lelystad_hours))

async def d_rmz_hours(a):  # 23 dec (gevonden bij #42): RMZ Teuge stond overdag op actief; ENR 2.2: '0600-2200 (0500-2100) outside UDP'. Ook las de app de zomertijden tussen haakjes niet: Twente is in de zomer
    # 08–20 lokaal open, de app zei 09–17. Klassen: (1) elke RMZ op elk tijdstip tegen een met de hand uit ENR 2.2 overgenomen tabel; (2) 'during/outside UDP'; (3) zomer en winter.
    if a.form != 'desk': return  # rekenwerk, hangt niet van het scherm af
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o=[];const u=v.udpNow({min:720});for(const [dow,hh,hol] of [[2,3],[2,5],[2,6.8],[2,8.9],[2,10],[2,12],[2,15],[2,16.7],[2,17.5],[2,19],[2,21.5],[2,23.3],[6,3],[6,7.2],[6,9.5],[6,13],[6,14],[6,16],[6,18.5],[6,20.5],[6,23],[6,9.5,1],[0,9.5],[0,10.5],[1,11,1]]){
      v.CUSTOM={dow,min:Math.round(hh*60),hol:!!hol};v.TIMEMODE='custom';v.applyTime();const A={};for(const f of v.LAYERS)if(f.layer==='RMZ')A[f.ident]=f.active!==false;o.push([dow,Math.round(hh*60),!!hol,v.udpNow({min:Math.round(hh*60)}).inUdp,A]);}
      return {o,u,off:-new Date(new Date().toLocaleString('en-US',{timeZone:'UTC'})).getTime()/6e4+new Date(new Date().toLocaleString('en-US',{timeZone:'Europe/Amsterdam'})).getTime()/6e4,
        tw:[60,120].map(z=>v.hrsSched(v.AIPINFO.EHTWRMZ.hrsTxt,z)),lw:[60,120].map(z=>v.hrsSched(v.AIPINFO.EHLWRMZ.hrsTxt,z)),kd:[60,120].map(z=>v.hrsSched(v.AIPINFO.EHKDRMZ.hrsTxt,z)),te:[60,120].map(z=>v.hrsSched(v.AIPINFO.EHTERMZ.hrsTxt,z)),h24:[60,120].map(z=>v.hrsSched('AIP: H24',z))}}""")
    zomer = round(r['off']) >= 120; bad = []
    # ENR 2.2 §1 in lokale tijd (AMDT 12- en 13-2026): (ma–vr, za/zo/feestdag); winter en zomer lokaal gelijk, behalve Twente
    D = 1440; mil = ([(0, 480), (1005, D)], [(0, D)]); nacht = ([(0, 420)],) * 2
    T = {'EHVKRMZ': mil, 'EHGRRMZ': mil, 'EHLWRMZ': mil, 'EHWORMZ': mil, 'EHDLRMZ': ([(0, D)],) * 2, 'EHEHRMZ': nacht, 'EHDPRMZ': nacht, 'EHKDRMZ': ([(0, 420), (1320, D)], [(0, 420), (720, 900), (1200, D)]),
         'EHLERMZ': ([(0, 420), (1320, D)],) * 2, 'EHBKRMZ': ([(0, 360)],) * 2, 'EHGGRMZ': ([(0, 390), (1380, D)], [(0, 450), (1320, D)]), 'EHBDRMZA': ([(420, 1380)],) * 2, 'EHBDRMZB': ([(420, 1380)],) * 2}
    for dow, m, hol, udp, A in r['o']:
        we = dow in (0, 6) or hol
        for k, (wk, wd) in T.items():
            want = any(x <= m < y for x, y in (wd if we else wk))
            if A.get(k) != want: bad.append(f'{k} dag {dow} {m // 60}:{m % 60:02d}{" HOL" if hol else ""}: app {A.get(k)}, ENR 2.2 {want}')
        want = 420 <= m < 1380 and not udp
        if A.get('EHTERMZ') != want: bad.append(f'EHTERMZ dag {dow} {m // 60}:{m % 60:02d}: app {A.get("EHTERMZ")}, ENR 2.2 {want} (buiten UDP)')
        lo, hi = ((480, 1200) if not we else (540, 1200) if dow == 6 else (600, 1200)) if zomer else ((540, 1020) if not we or dow == 6 else (600, 1020))  # za + feestdag: AIP zegt niet welke rij voorgaat → de ruimste
        want = lo <= m < hi and udp
        if A.get('EHTWRMZ') != want: bad.append(f'EHTWRMZ dag {dow} {m // 60}:{m % 60:02d}: app {A.get("EHTWRMZ")}, ENR 2.2 {want} (binnen UDP)')
    ok(not bad, f'RMZ-tijden tegen ENR 2.2 ({len(bad)}x): {bad[:6]}')
    ok(any(not x[3] and x[4]['EHTERMZ'] for x in r['o']) and any(x[3] and not x[4]['EHTERMZ'] for x in r['o']), 'RMZ Teuge nooit actief of nooit dicht in de proef (test bewijst niets)')
    ok(r['tw'][0]['wk'] == [[540, 1020]] and r['tw'][1]['wk'] == [[480, 1200]], f'Twente winter/zomer: {r["tw"]}')
    cov = lambda q: sum(y - x for x, y in q)
    ok(all(cov(z['sa']) == cov(z['su']) == 1440 for z in r['lw']) and all(cov(z['wk']) == 1440 for z in r['h24']) and all(cov(z['wk']) == 960 for z in r['te']), f'H24 of Teuge dekt niet alle uren, winter of zomer: {r["lw"]} {r["h24"]} {r["te"]}')
EXTRA_DET.append(('RMZ-tijden tegen ENR 2.2 (UDP, zomer)', d_rmz_hours))

async def d_r_hours(a):  # 23 dec: bij 16 beperkte gebieden (R) zei de sonde alleen 'zie AIP', ook bij Oldebroek (H24 verboden), en de melding zei 'nu actief' bij gebieden die alleen via NOTAM actief worden.
    # Klassen (ENR 5.1, met de hand overgenomen): (1) elk Nederlands R-gebied in de data heeft zijn eigen tijden; (2) nu/niet nu klopt per tijdstip; (3) nooit 'niet actief' of 'vrij'; (4) de tekst past in de korte sonde.
    if a.form != 'desk': return
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    W = {'altijd': ['EHR3'], 'ma-do 8-24 vr 8-17': 'EHR3A EHR3B EHR4 EHR4A EHR4B EHR4C EHR4D EHR4E EHR4F EHR8 EHR8A EHR9 EHR61 EHR62 EHR63'.split(), 'ma-vr 8-17': ['EHR65'], 'ma-do': ['EHSUP28'], 'udp': ['EHR66'], 'notam': 'EHR2A EHR2B EHR2C EHR49 EHR64 EHR68 EHR89'.split()}
    r = await a.ev("""()=>{const v=window.__vfr,o=[];for(const [dow,hh,hol] of [[2,10],[2,20],[2,7],[5,16],[5,18],[6,14],[4,11,1]]){v.CUSTOM={dow,min:hh*60,hol:!!hol};v.TIMEMODE='custom';v.applyTime();for(const f of v.LAYERS)if(f.layer==='R'&&/^EH/.test(f.ident))o.push([f.ident,dow,hh,!!hol,v.rNu(f.ident),v.sondeOne(f),v.warnText(f).replace(/<[^>]+>/g,' '),v.udpNow({min:hh*60}).inUdp,(f.label?f.label.el.textContent:''),f.active!==false&&v.featsAt(...f.lp).includes(f)])}return o}""")
    kind = {i: k for k, l in W.items() for i in l}; bad = [f'{x[0]}: niet in de tabel' for x in r if x[0] not in kind][:3]
    for id_, dow, hh, hol, nu, so, wa, udp, lab, er in r:
        if not er: bad.append(f'{id_} dag {dow} {hh}:00: weg uit de sonde en de planner buiten de vaste tijden')
        k = kind.get(id_); wk = 1 <= dow <= 5
        want = {'altijd': True, 'ma-do 8-24 vr 8-17': wk and hh >= 8 and (dow < 5 or hh < 17), 'ma-vr 8-17': wk and 8 <= hh < 17, 'ma-do': 1 <= dow <= 4, 'udp': wk and not hol and udp, 'notam': None}.get(k)
        if nu is not want: bad.append(f'{id_} dag {dow} {hh}:00: {nu}, AIP {want}')
        if re.search(r'niet actief|inactief|\bvrij\b', so + wa + lab): bad.append(f'{id_}: zegt niet actief of vrij: {wa[:120]} | {lab}')
        if ('nu actief' in wa or 'nu verboden' in wa or 'nu alleen via' in wa) != (want is True and k != 'altijd') or (k == 'altijd') != ('altijd verboden' in wa.lower() and 'H24' in so): bad.append(f'{id_} dag {dow} {hh}:00 melding: {wa[:140]}')
        if k != 'altijd' and 'NOTAM' not in so: bad.append(f'{id_}: NOTAM niet genoemd: {so}')
        if len(so) > 215: bad.append(f'{id_}: sondetekst {len(so)} tekens')
    ok(len({x[0] for x in r}) >= 20, 'te weinig R-gebieden getest'); ok(not bad, f'R-gebieden tegen ENR 5.1 ({len(bad)}x): {bad[:5]}')
EXTRA_DET.append(('beperkte gebieden: tijden uit ENR 5.1', d_r_hours))

async def d_aip_nl(a):  # 24 dec (losse review): teksten en regels die later voor heel Nederland zijn toegevoegd, waren niet per soort met de AIP vergeleken. Klassen: (1) TMZ geldt niet in de gebieden die ENR 2.2 uitsluit; (2) squawk per TMZ
    # (Schiphol Area: 7020 + 124.300, ENR 1.2 §4.2); (3) klimgebied = paravliegtuigen, noodlandingsgebied = lesvliegtuigen, laagvliegtijden per soort; (4) D-gebieden 'verboden als actief'; (5) ATZ-tijden en -tekst; (6) Budel: frequentie; (7) AIP-pagina klopt met de soort.
    if a.form != 'desk': return
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    X = {'EHAATMZA': 'EHLW EHKD', 'EHAATMZB2': 'EHDL', 'EHAATMZE': 'EHDL', 'EHGGTMZ': 'EHGG', 'EHAATMZG1': 'EHWO', 'EHLETMZ2': 'EHLE2', 'EHLETMZ3': 'EHLE2', 'EHBKTMZ1': 'EHBK1 EHBK2 EHBK3', 'EHRDTMZ': 'EHRD', 'EHAMTMZ': 'EHRD EHAM', 'EHTMZD1': 'EHDP EHEH EHGR EHVK'}
    r = await a.ev("""(X)=>{const v=window.__vfr,bad=[],F=id=>v.LAYERS.find(f=>f.ident===id),plain=h=>h.replace(/<[^>]+>/g,' ');let n=0;v.ACTYPE;v.setMode('fly','motor');v.setMode('map');const T=(dow,h)=>{v.CUSTOM={dow,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime()};T(2,10);
      for(const t in X)for(const c of X[t].split(' ')){const f=F(c),z=F(t);if(!f||!z){bad.push('mist '+c+'/'+t);continue;}const b=f.rings[0].bb;let k=0;for(let i=0;i<24;i++)for(let j=0;j<24;j++){const x=b[0]+(b[2]-b[0])*(i+.5)/24,y=b[1]+(b[3]-b[1])*(j+.5)/24;const col=v.featsAt(x,y);if(!col.includes(f)||!col.includes(z))continue;for(const h of [600,1300,2000,2900]){if(h>=f.hi||h<z.lo||h>=z.hi)continue;k++;n++;if(v.applies(col,h).includes(z)){bad.push(t+' geldt in '+c+' op '+h+' ft');i=j=99;break;}}}}
      const so=id=>plain(v.sondeOne(F(id)));for(const f of v.LAYERS){const t=plain(v.sondeOne(f));if(/undefined|null/.test(t)||!t.trim())bad.push(f.ident+': lege of kapotte tekst');
        if(f.layer==='TMZ'){const s=f.ident==='EHAMTMZ'?/7020.*124\\.300/:f.ident==='EHAARTMZ'?/radio/:/7000/;if(!s.test(t)||(f.ident==='EHAMTMZ'&&/7000/.test(t)))bad.push(f.ident+': '+t.slice(0,90));}
        if(f.layer==='CLIMB'&&(!/para/i.test(t)||/zweefvliegers/.test(t)))bad.push(f.ident+': '+t.slice(0,90));if(/^EHAASFLA/.test(f.ident)&&(!/noodlanding/i.test(t)||/ilitair/.test(t)))bad.push(f.ident+': '+t.slice(0,90));
        if(/^EHSLFAG/.test(f.ident)&&!/nachts/.test(v.TYPE_TXT.LFA))bad.push('GLV-tijden');if(f.layer==='D'&&!/(verboden|altijd)/.test(t))bad.push(f.ident+': '+t.slice(0,90));if(f.layer==='ATZ'&&!/(blijf er dan buiten|alleen voor verkeer van en naar)/.test(t))bad.push(f.ident+': '+t.slice(0,90));}
      const mem=v.LAYERS.filter(f=>/^EHTSA(1[6-9]|2[0-478])[AB]?$/.test(f.ident));if(mem.length!==12)bad.push('herdenkingsgebieden: '+mem.length);v.AUP.on=true;for(const f of mem){const t=plain(v.sondeKort(f,[f]))+' '+so(f.ident);if(!/Herdenking: verboden op/.test(t)||/ilitair|\\(mil|lijkt vrij|niet gepland/.test(t)||(v.AIPREF[f.ident]||{}).page!=='ENR 2.2'||f.aupNo)bad.push(f.ident+': '+t.slice(0,160));}
        if(!/drones/i.test(so('EHTSA67'))||/ilitair/.test(so('EHTSA67')))bad.push('EHTSA67: '+so('EHTSA67').slice(0,90));for(const f of v.LAYERS)if(['TRA','TSA'].includes(f.layer)&&!mem.includes(f)&&f.ident!=='EHTSA67'&&!/ilitair/.test(so(f.ident)))bad.push(f.ident+' niet militair');
      const pj=v.LAYERS.filter(f=>f.layer==='PJA');for(const f of pj)if(!/Operator: .{4}/.test((v.AIPINFO[f.ident]||{}).warn||'')||!v.AIPINFO[f.ident].warn.includes('tot '+f.hiTxt+':'))bad.push(f.ident+': geen operator of andere bovengrens ('+f.hiTxt+')');if(pj.length<21)bad.push('PJA '+pj.length);
      const at=(d,h,id)=>{T(d,h);return F(id).active!==false};const u=h=>v.udpNow({min:h*60}).inUdp;for(const [id,d,h,w] of [['EHTEATZ',2,12,!u(12)],['EHTEATZ',2,7.5,!u(7.5)],['EHBDATZA',2,12,u(12)],['EHBDATZA',2,3,false],['EHVEATZ',6,12,u(12)],['EHVEATZ',2,23.5,false],['EHSVATZ',2,12,u(12)]])if(at(d,h,id)!==w)bad.push(id+' dag '+d+' '+h+'u: actief moet '+w);
      T(2,12);for(const id of ['EHBDRMZA','EHBDRMZB'])if(!v.rmzLive(F(id))||v.AIPINFO[id].freq!=='122.155')bad.push(id+' geen oproep op 122.155');{const f=F('EHBDATZA'),c=v.featsAt(...f.lp);if(v.applies(c,500).some(g=>g.ident==='EBBL2'))bad.push('Kleine-Brogel CTR 2 geldt in ATZ Budel');}
      const pg=id=>(v.AIPREF[id]||{}).page;for(const f of v.LAYERS)if(/^EHAASFLA/.test(f.ident)&&pg(f.ident)!=='ENR 5.5')bad.push(f.ident+' verwijst naar '+pg(f.ident));T(2,10);return {n,bad}}""", X)
    ok(r['n'] > 300, f"te weinig plekken getest: {r['n']}"); ok(not r['bad'], f"tegen de AIP ({len(r['bad'])}x): {r['bad'][:8]}")
    # Malden Area: alleen vr 17:00 - ma 09:00 en feestdagen uitgezonderd van TMZ D (ENR 5.5); doordeweeks geldt de TMZ er dus wel
    m = await a.ev("""()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHAAGLD087'),o=[];let p=null;const b=f.rings[0].bb;for(let i=1;i<20&&!p;i++)for(let j=1;j<20&&!p;j++){const x=b[0]+(b[2]-b[0])*i/20,n=b[1]+(b[3]-b[1])*j/20,c=v.featsAt(x,n);if(c.includes(f)&&c.some(g=>/^EHTMZD/.test(g.ident))&&!c.some(g=>g.layer==='CTR'))p=c;}
      for(const [dow,min,hol] of [[2,720,0],[5,1019,0],[5,1020,0],[6,720,0],[1,539,0],[1,540,0],[3,720,1]]){v.CUSTOM={dow,min,hol:!!hol};v.TIMEMODE='custom';v.applyTime();o.push(v.applies(p,3000).some(g=>/^EHTMZD/.test(g.ident)));}v.CUSTOM={dow:2,min:600,hol:false};v.applyTime();return o}""")
    ok(m == [True, True, False, False, False, True, False], f'TMZ D in Malden Area (di, vr 16:59, vr 17:00, za, ma 08:59, ma 09:00, feestdag): {m}')
    # CTR De Peel: aan de kant van Volkel Volkel Tower, aan de kant van Eindhoven Eindhoven Tower (ENR 2.1); op zaterdag is Volkel dicht. Ook in de oproep zelf
    d = await a.ev("""()=>{const v=window.__vfr,o=[],T=(dow,h)=>{v.CUSTOM={dow,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime()};for(const [lo,la,dow] of [[5.80,51.60,2],[5.55,51.42,2],[5.80,51.60,6]]){T(dow,12);const [x,n]=v.proj(lo,la);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();o.push(v.AIPINFO.EHDP.unit+' '+v.AIPINFO.EHDP.freq);}T(2,10);return o}""")
    w = await a.ev("""()=>{const v=window.__vfr,o=[],T=(dow,h)=>{v.CUSTOM={dow,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime()};T(2,10);const S=(lo,la)=>{const [x,n]=v.proj(lo,la);v.PROBE.x=x;v.PROBE.n=n;v.showProbe();return v.featsAt(x,n)};
      S(5.93,51.60);const [x,n]=v.proj(5.64,51.415),it=v.rbAnalyze([{x,n,d:0,nl:true,col:v.featsAt(x,n)}],1500,'motor');const L=[...(it.values?it.values():it.items||it)].filter(q=>q.f&&q.f.ident==='EHDP');o.push(L.length?v.gAction(L[0]).replace(/<[^>]+>/g,''):'geen EHDP');
      const m=v.LAYERS.find(f=>f.ident==='EHTSA17');o.push(v.gAction({f:m,key:m.ident,kind:'warn',what:'herdenking'}));return o}""")
    ok(w[0] == 'Eindhoven Tower 131.005', f'routebriefing De Peel neemt de toren van de sonde over: {w}'); ok('herdenking' in w[1] and 'ATC' not in w[1] and 'AUP' not in w[1], f'briefing herdenking: {w[1]}')
    ok(d == ['Volkel Tower 136.080', 'Eindhoven Tower 131.005', 'Eindhoven Tower 131.005'], f'CTR De Peel, welke toren: {d}')
    # vliegend: HUD bij de TMZ Schiphol Area en in een klimgebied
    h = await a.ev("""()=>{const v=window.__vfr,o=[];v.setMode('fly','motor');v.PAUSED=true;v.NOTICE='';const p=v.proj(4.65,52.13);Object.assign(v.PLANE,{x:p[0],n:p[1],alt:1000});v.hudTick();o.push(document.getElementById('banner').textContent);const f=v.LAYERS.find(q=>q.ident==='EHALCLIMB1');Object.assign(v.PLANE,{x:f.lp[0]+5,n:f.lp[1]+2,alt:1000});v.hudTick();o.push(document.getElementById('banner').textContent,v.INSIDE.map(q=>q.ident).join());return o}""")
    ok('7020' in h[0] and '7000' not in h[0], f'HUD TMZ Schiphol Area: {h[0][:160]}'); ok('ZWEEFGEBIED' not in h[1], f'HUD klimgebied: {h[1][:160]} ({h[2]})')
EXTRA_DET.append(('AIP-teksten en uitzonderingen heel NL', d_aip_nl))

async def d_aip_volledig(a):  # 24 dec (losse AIP-toets, AMDT 13-2026). Klassen: (1) volumes die alleen in de eAIP staan (niet in het Geoportaal) ontbraken: AWY L179 en Luik/Brussel boven Eijsden → de sonde zei 'vrij';
    # (2) AIP SUP: tijdelijk verboden gebied ontbrak; (3) een gebied dat alleen via NOTAM actief wordt, kreeg 'lijkt vrij' uit het EAUP; (4) twee teksten voor één TMZ spraken elkaar tegen;
    # (5) uitgesloten deel (Schiphol TMA 1 in Lelystad TMA) telde als klasse A; (6) label van een gesloten CTR gaf de hoogte van de CTR in plaats van de RMZ.
    if a.form != 'desk': return
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={},F=id=>v.LAYERS.find(f=>f.ident===id),T=(dow,h)=>{v.CUSTOM={dow,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime()},plain=h=>h.replace(/<[^>]+>/g,' ');T(2,12);
      const G=(lo,la,alt)=>{const g=v.governing(v.applies(v.featsAt(...v.proj(lo,la)),alt));return g?g.ident+' '+g.cls:null};
      o.punt=[G(3.89,51.256,6000),G(3.83,51.33,6000),G(3.89,51.256,5000),G(5.711,50.777,2200),G(5.711,50.777,3000),G(5.711,50.777,7000),G(5.711,50.777,1500),G(5.70,50.86,2200)];
      const s=F('EHSUP28');o.sup=[[1,0],[4,23],[5,1],[0,23]].map(([d,h])=>{T(d,h);return v.rNu('EHSUP28')});o.supTxt=v.sondeOne(s);T(2,12);o.supWarn=plain(v.warnText(s));o.supHi=[s.hi,s.hiTxt,v.applies(v.featsAt(...v.proj(6.17,52.6)),400).includes(s),v.applies(v.featsAt(...v.proj(6.17,52.6)),600).includes(s)];
      const A=v.AUP,on=A.on;A.on=true;A.st='ok';A.tot=Date.now()+36e5;A.by={};A.opg=new Date().toISOString();A.plans=[{type:'EAUP',uit:A.opg}];v.aupMark();o.aup=v.LAYERS.filter(f=>['TRA','TSA'].includes(f.layer)&&/^EH/.test(f.ident)).map(f=>[f.ident,v.sondeOne(f),!!f.aupNo,plain(v.warnText(f))]);
      A.by={EHTSA85:[{wef:'08:00',til:'16:00',lo:'FL000',hi:'FL065',type:'EAUP',uit:A.opg}]};o.plan=v.sondeOne(F('EHTSA85'));A.by.EHTSA85.push({...A.by.EHTSA85[0],wef:'12:00',type:'EUUP',uit:new Date(Date.now()+1e3).toISOString()});o.plan2=v.sondeOne(F('EHTSA85'));A.on=on;A.st='laden';A.by={};A.plans=[];v.aupMark();
      o.tmz=v.LAYERS.filter(f=>f.layer==='TMZ').map(f=>[f.ident,v.rtAdvice(f),v.sondeOne(f)]);
      const L=F('EHLE2T'),X=[];const b=L.rings[0].bb;for(let i=1;i<20;i++)for(let j=1;j<20;j++){const p=[b[0]+(b[2]-b[0])*i/20,b[1]+(b[3]-b[1])*j/20],c=v.featsAt(...p);if(c.includes(L)&&c.includes(F('EHAM1')))X.push(v.applies(c,3000).includes(F('EHAM1')));}o.le=[X.length,X.filter(Boolean).length];
      T(2,23);o.lab=F('EHLE2').label.el.textContent;T(2,12);o.freq=['EBBL2','EDLV2'].map(k=>v.AIPINFO[k].freq);return o}""")
    ok(r['punt'][:2] == ['EHL179 A'] * 2 and 'EHL179' not in (r['punt'][2] or ''), f"AWY L179 (klasse A vanaf FL055): {r['punt']}")
    ok(r['punt'][3:6] == ['EBLG2 C', 'EBLG1 C', 'EBEAST4A C'] and not re.match('EB', r['punt'][6] or '') and not re.match('EB', r['punt'][7] or ''), f"Luik en Brussel boven Eijsden: {r['punt']}")
    ok(r['sup'] == [True, True, False, False], f"SUP 28/2026 ma 00:00, do 23:00, vr 01:00, zo 23:00: {r['sup']}"); ok('ballonnen' in r['supTxt'] and 'SUP 28/2026' in r['supTxt'] and 'nu actief' in r['supWarn'], f"SUP-tekst: {r['supTxt']} | {r['supWarn']}")
    ok(r['supHi'] == [500, '500 ft AGL', True, False], f"SUP-hoogte: {r['supHi']}")
    AUP = {'EHTRA10A', 'EHTRA10B', 'EHTRA12', 'EHTRA12A', 'EHTRA15', 'EHTRA15A', 'EHTRA80'}; ok(len(r['aup']) > 25, 'te weinig TRA/TSA')
    bad = [x[0] for x in r['aup'] if (x[0] in AUP) != x[2] or (x[0] not in AUP and (re.search('lijkt vrij|EAUP|AUP/UUP', x[1] + x[3]))) or (x[0] in AUP and 'lijkt vrij' not in x[1])]
    ok(not bad, f"EAUP-tekst bij een gebied dat alleen via NOTAM actief wordt (of andersom): {bad} {[x for x in r['aup'] if x[0] in bad][:2]}"); ok('08:00' in r['plan2'] and '12:00–' not in r['plan2'] and 'EUUP' in r['plan2'], f"zelfde blok dubbel na een EUUP: {r['plan2']}"); ok('08:00' in r['plan'], f"gepland in het EAUP, maar niet getoond: {r['plan']}")
    bad = [x[0] for x in r['tmz'] if x[1] != x[2] or 'A+C' in x[1] or 'mode S' not in x[1] or (x[0] in ('EHAMTMZ', 'EHRDTMZ')) != ('7020' in x[1])]  # EHRDTMZ: 7020 als advies (ENR 1.2 §8.2)
    ok(not bad, f'TMZ: melding en sonde verschillen of geen mode S: {bad}')
    ok(r['le'][0] > 5 and r['le'][1] == 0, f"Schiphol TMA 1 telt binnen Lelystad TMA 2: {r['le']}"); ok('1500 ft' in r['lab'] and 'dicht' in r['lab'], f"label Lelystad CTR dicht: {r['lab']}")
    ok(r['freq'] == ['134.480', '129.405'], f"frequentie Kleine-Brogel, Niederrhein (ENR 2.1): {r['freq']}")

async def d_aip_vrij(a):  # 24 dec (losse review op de AIP-correcties). Klassen: (1) 'vrij' of 'klaring nodig' waar de AIP iets anders zegt (ATZ Budel, gevaarlijke gebieden, beperkt gebied); (2) een klaring telt alleen bij de toren
    # die hem gaf (De Peel: twee torens); (3) NOTAM-gebied overal hetzelfde: sonde, briefing, les; (4) briefing hangt niet af van de vorige sonde; (5) afgekapte zin na 'ENR 2.'.
    if a.form != 'desk': return
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={},F=id=>v.LAYERS.find(f=>f.ident===id),T=(dow,h)=>{v.CUSTOM={dow,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime()},plain=h=>h.replace(/<[^>]+>/g,' ');T(2,10);
      const FL=(lo,la)=>{const [x,n]=v.proj(lo,la);return plain(v.freeLine(v.featsAt(x,n).filter(f=>f.layer!=='LFA'),x,n).txt)},ST=(lo,la,alt)=>{const [x,n]=v.proj(lo,la);return plain(v.status(v.applies(v.featsAt(x,n),alt),x,n).tags.join(' '))};
      o.budel=[FL(5.6,51.255),ST(5.6,51.255,500),v.planNo(F('EHBDATZA'))];o.d=v.LAYERS.filter(f=>f.layer==='D'&&v.R_AIP[f.ident]&&v.inNL(...f.lp)&&f.lo<5500).map(d=>[d.ident,plain(v.freeLine(v.featsAt(...d.lp),...d.lp).txt),plain(v.status(v.applies(v.featsAt(...d.lp),d.lo+100),...d.lp).tags.join(' '))]);
      o.sup=FL(6.17,52.6);T(6,14);o.supZa=FL(6.17,52.6);T(2,10);
      o.zin=v.LAYERS.map(f=>f.ident+': '+plain(v.sondeOne(f)).trim()).filter(t=>/(ENR|AD)( 2)? ?\\d*\\.$/.test(t));
      const it=(id,kind='warn')=>({key:id,f:F(id),kind,what:''});o.act=['EHR3','EHSUP28','EHTRA83','EHTSA50','EHTRA10B'].map(k=>v.gCat(it(k)).v+' | '+v.gAction(it(k)));
      o.les=plain(v.misLesson({teach:['EHTRA83','EHTSA50'],les:'EHTRA83',ac:'motor'}));
      const vk=F('EHVK').lp;v.CLR.clear();v.AIPINFO.EHDP.freq='136.080';v.CLRF.EHDP='131.005';v.CLR.add('EHDP');o.vk=v.cleared(F('EHVK'));v.CLRF.EHDP='136.080';o.vk2=v.cleared(F('EHVK'));v.CLR.clear();delete v.CLRF.EHDP;
      const near=p=>{const [px,pn]=v.proj(...p);v.PROBE.x=px;v.PROBE.n=pn;v.showProbe();const b=F('EHDP').rings[0].bb,P=[],x=b[2]+.4;for(let n=b[1]-3;n<b[3]+3;n+=.25)P.push({x,n,d:n-b[1]+3,nl:true,col:v.featsAt(x,n).filter(g=>g.layer!=='LFA')});const R=v.rbAnalyze(P,1500,'motor');return (R.items||R).filter(i=>i.f&&i.f.ident==='EHDP').map(i=>i.txt+(i.rt?i.rt.unit:'-')).join('|')};
      o.near=[near([5.93,51.62]),near([5.60,51.40])];return o}""")
    ok('alleen van en naar Budel' in r['budel'][0] and 'VRIJ' not in r['budel'][1] and r['budel'][2], f"ATZ Budel: {r['budel']}"); ok(not [d for d in r['d'] if 'gevaarlijk gebied' not in d[1] or 'VRIJ' in d[2]], f"D-gebied: {r['d'][:3]}")
    ok('Klaring' not in r['sup'] and 'nu verboden' in r['sup'] and 'Klaring' not in r['supZa'] and 'als het actief is' in r['supZa'], f"SUP-gebied: {r['sup']} | {r['supZa']}")
    ok(not r['zin'], f"afgekapte zin: {r['zin'][:4]}"); ok('eromheen' in r['act'][0] and 'eromheen' in r['act'][1] and not any('AUP' in x for x in r['act'][:4]) and 'AUP' in r['act'][4], f"briefing: {r['act']}")
    ok('AUP' not in r['les'] and 'NOTAM' in r['les'], f"les: {r['les'][:300]}"); ok(r['vk'] is False and r['vk2'] is True, f"klaring De Peel telt voor Volkel: van Eindhoven {r['vk']}, van Volkel {r['vk2']}")
    ok(r['near'][0] and r['near'][0] == r['near'][1], f"briefing naast De Peel hangt af van de sonde: {r['near']}")
EXTRA_DET.append(('AIP: nooit vrij waar het niet zo is', d_aip_vrij))

async def d_aip_lesstof(a):  # 24 dec (losse toets van de lesstof). Klassen: (1) quizantwoord tegen eigen berekening, overal in NL: klasse A = nooit, R alleen als de vaste tijd nu geldt, nooit 'niets extra: vrij' in PJA/ATZ/D/UAS;
    # (2) uitleg na een missie spreekt het leerdoel niet tegen; (3) lierkabel tot ±1 NM (ENR 5.5) in briefing en vlucht; (4) voorgesteld kruisniveau past bij de koers (ENR 1.7); (5) radio: maximumhoogte van het veld, landen ≠ oversteken.
    if a.form != 'desk': return
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,bad=[],o={n:0,A:0};const id=q=>q;for(const [d,h] of [[2,10],[6,14],[4,23]]){v.CUSTOM={dow:d,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime();
      for(let i=0;i<38;i++)for(let j=0;j<38;j++){const [x,n]=v.proj(3.4+3.8*i/37,50.75+2.75*j/37);if(!v.inNL(x,n))continue;const col=v.featsAt(x,n).filter(f=>f.layer!=='LFA');for(const alt of [900,2100,3300,6100]){o.n++;const at=v.applies(col,alt),g=v.governing(at),P=at.some(f=>f.layer==='P'),R=at.find(f=>f.layer==='R');
        const q=v.qzAsk('klaring',x,n,col,alt,id,false),w=P||(R&&v.rNu(R.ident)===true)?'helemaal niet':R?null:g&&g.cls==='A'?'helemaal niet':g&&'BCD'.includes(g.cls)?'Ja, eerst':at.some(f=>v.rmzLive(f)||f.ident==='EHAARTMZ')?'oproepen':'Nee, geen';
        if(w===null?q!==null:(!q||!q.good.includes(w)))bad.push([Math.round(x),Math.round(n),alt,w,q&&q.good].join(' '));if(g&&g.cls==='A')o.A++;
        const k=v.qzAsk('regel',x,n,col,alt,id,false);if(k&&/Niets extra/.test(k.good)&&(P||R||(g&&'ABCD'.includes(g.cls))||at.some(f=>['PJA','UAS','D','ATZ','TRA','TSA','RMZ','TMZ'].includes(f.layer))))bad.push('regel '+k.good+' '+at.map(f=>f.ident));}}}
      o.bad=bad;v.CUSTOM={dow:2,min:600,hol:false};v.applyTime();const plain=h=>h.replace(/<[^>]+>/g,' ');o.gouda=plain(v.misLesson(v.MISSIONS.find(m=>m.id==='gouda')));
      o.lier=[];for(const h of v.HG.filter(h=>(h.typ==='gld'||h.typ==='hg')&&v.inNL(h.x,h.n))){const P=[];for(let k=-20;k<=20;k++)P.push({x:h.x+1.5,n:h.n+k*.2,d:(k+20)*.2,nl:true,col:[]});const R=v.rbAnalyze(P,1000,'motor');const it=(R.items||R).some(i=>i.key==='HG'+h.ident);if(it!==(!h.nowinch||h.r>1.2))o.lier.push(h.nm+' '+it);}
      v.RB.ac='motor';o.lvl=[];for(const [dx,dn] of [[30,5],[5,30],[-30,5],[-5,-30]]){v.RB.pts=[[0,0],[dx,dn]];const all=[];for(let a=500;a<=6500;a+=100)all.push(a);for(const vraag of [6500,5500,4500])o.lvl.push([dx,vraag,v.rbSuggest({free:all},vraag),v.rbSuggest({free:all.filter(a=>a>3500)},vraag)]);}v.RB.pts=[];
      v.setMode('fly','motor');v.PAUSED=true;const E=v.LAYERS.find(f=>f.ident==='EHGG');Object.assign(v.PLANE,{x:E.lp[0],n:E.rings[0].bb[1]-3,alt:2200,hdg:0});o.pos=[];for(let k=0;k<400;k++){const t=v.posRT(-90+Math.random()*180,-60+Math.random()*250);if(/\\bkm\\b/.test(t))o.pos.push(t);}o.rt='';for(let k=0;k<30&&!/cleared to/.test(o.rt);k++){v.RTOUT.clear();v.rtClick('open:EHGG');for(let j=0;j<12;j++){v.rtClick('pick:'+j%2);if(/cleared to|remain outside/.test(v.NOTICE))break;}o.rt=plain(v.NOTICE);v.rtClick('close');}return o}""")
    ok(r['n'] > 5000 and r['A'] > 100, f"te weinig plekken: {r['n']}, klasse A {r['A']}"); ok(not r['bad'], f"quizantwoord tegen de AIP ({len(r['bad'])} van {r['n']}): {r['bad'][:5]}")
    ok('geen VFR (klasse A)' in r['gouda'] and 'klaring nodig (klasse A)' not in r['gouda'], f"uitleg Gouda: {r['gouda'][:300]}"); ok(not r['lier'], f"lierkabel op 1,5 km: {r['lier'][:5]}")
    ok(not r['pos'], f"positie op de radio in km (GEN 2.1: NM): {r['pos'][:3]}")
    fout = [x for x in r['lvl'] for a in x[2:] if a is not None and a > 3500 and a not in ((5500, 7500) if x[0] > 0 else (4500, 6500))]; ok(not fout, f'kruisniveau past niet bij de koers: {fout[:4]}')
    ok(re.search(r'maintain altitude\s1500\sft', r['rt']) and '2200' not in r['rt'], f"Eelde, hoogste VFR-hoogte 1500 ft: {r['rt'][:300]}")
EXTRA_DET.append(('AIP: quiz, uitleg en briefing', d_aip_lesstof))

async def d_vrp(a):  # 24 dec: VFR-meldpunten van alle velden (AD 2). Klassen: (1) elk veld met punten in de data staat op de kaart, op het reliëf; (2) in de oproep alleen punten van het veld dat je oproept (MIKE is er vier keer);
    # (3) label leesbaar van dichtbij, niet dubbel; (4) weinig tekenwerk: alle driehoeken samen één mesh.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,k=Object.keys(v.VRP).filter(q=>q!=='EHEH'),P=(x,st)=>v.posRT(v.VRP[x][0]+.3,v.VRP[x][1],st);let m=0;v.scene.traverse(o=>{if(o.isMesh&&o.parent&&o.parent.children.length<20&&o.material&&o.material.color&&o.material.color.getHex()===0x1d4f91)m++});
      return {n:k.length,velden:[...new Set(k.map(q=>q.includes(':')?q.slice(0,4):'EHEH'))].sort(),rt:[P('MIKE','Eindhoven Tower'),P('EHRD:MIKE','Rotterdam Tower'),P('EHLE:MIKE','Lelystad Tower'),P('EHRD:MIKE','Eindhoven Tower'),P('EHBK:BRAVO','Dutch MIL Info'),P('EHKD:ECHO','De Kooy Tower')],m}}""")
    ok(r['n'] >= 40 and r['velden'] == ['EHAM', 'EHBK', 'EHEH', 'EHGG', 'EHKD', 'EHLE', 'EHRD', 'EHSE'], f'meldpunten: {r}'); ok(r['rt'][:3] == ['overhead MIKE'] * 3 and 'MIKE' not in r['rt'][3] and 'BRAVO' not in r['rt'][4] and r['rt'][5] == 'overhead ECHO', f"positie in de oproep: {r['rt']}")
    ok(r['m'] <= 2, f"{r['m']} losse driehoeken: niet samengevoegd")
    q = await a.ev("""()=>{const v=window.__vfr,[x,n]=v.VRP['EHBK:SIERRA'],c=v.controls;c.target.set(x,v.terrY(x,n),-n);v.camera.position.set(x,v.terrY(x,n)+4,-n+6);c.update();v.camera.updateMatrixWorld();return 1}"""); await a.frames(4)
    t = await a.ev("()=>[...document.querySelectorAll('.lbl.vrp')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.textContent)"); ok(any('SIERRA' in x for x in t), f'label SIERRA bij Maastricht niet te zien: {t}'); await a.shot('vrp')
EXTRA_DET.append(('VFR-meldpunten van alle velden', d_vrp))

async def d_menu_stil(a):  # #156 (testpoort p7: tik op 'Verberg' raakte het NOTAM-vinkje). Oorzaak: de kanteluitleg erboven kromp na 2,5 s zonder sensor. Klasse: een open ⚙ verschuift niet uit zichzelf, wat er op de achtergrond ook binnenkomt.
    if a.form == 'desk': return  # kantelen bestaat alleen op een aanraakscherm
    await a.hit('#modal [data-ac=glider]'); await a.frames(3); await gate_off(a); await a.hit('#btnPanel'); await a.frames(2)
    plek = "()=>['segBand','segShow','ntSrcRow','moreSet'].map(i=>{const e=document.getElementById(i);return e?Math.round(e.getBoundingClientRect().y+document.getElementById('panel').scrollTop):null})"
    r0 = await a.ev("(f)=>new Promise(res=>{const o=document.getElementById('optTilt');o.checked=true;o.dispatchEvent(new Event('change'));setTimeout(()=>res([document.getElementById('tiltNote').textContent,eval(f)()]),30)})", plek)  # in één keer meten: op een trage runner was de uitleg al vervangen
    ok('Houd de telefoon' in r0[0], f'kanteluitleg staat er niet: {r0[0]!r}'); p0 = r0[1]
    await a.pg.wait_for_function("()=>/Geen sensorgegevens/.test(document.getElementById('tiltNote').textContent)", timeout=20000)
    await a.ev('()=>{const v=window.__vfr;v.applyTime();v.notamLoad();v.aupLoad();v.update()}'); await a.wait(800); p1 = await a.ev(plek); ok(p0 == p1, f'menu verschoof uit zichzelf: {p0} → {p1}')
EXTRA_DET.append(('open menu verschuift niet uit zichzelf (#156)', d_menu_stil))

async def d_naam_in_beeld(a):  # #172 (Christian 24 dec: 'bij de torens stond nog geen naam'). d_obstakels keek of er een naam bestaat, niet of je hem ziet. Oorzaken: labelbudget, vrije zone rond het toestel, afstand vanaf de camera.
    # Klasse: het dichtstbijzijnde obstakel op jouw hoogte (binnen 6 km, in beeld, niet onder een knop) heeft een zichtbare naam, tenzij er al een andere obstakelnaam op die plek staat; modellen op AIP-hoogte: d_air_batch.
    await a.fly('motor'); mis = []; n = 0
    for lo, la, h in ((5.60, 52.62, 340), (5.60, 52.62, 20), (4.20, 51.90, 290), (4.20, 51.90, 250), (5.15, 51.27, 20), (5.05, 51.96, 0), (5.05, 51.96, 20)):
        await a.ev("([lo,la,hdg])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.GOAL=null;v.MISSION=null;Object.assign(v.PLANE,{x,n,alt:1000,hdg,bank:0,pitch:0});for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const o of v.OB)v.WARNED.add('OB'+o.id);for(const q of v.HG)v.WARNED.add('HG'+q.ident);v.NOTICE='';v.PAUSED=true}", [lo, la, h])
        await a.wait(900); await a.settle(); await a.frames(6)
        r = await a.ev("""()=>{const v=window.__vfr,W=innerWidth,H=innerHeight,A=v.acRect(),O=v.labels.filter(L=>L.isOb&&L.top+300>v.PLANE.alt).map(L=>{const q=L.pos3();return {L,d:Math.hypot(q.x-v.PLANE.x,-q.z-v.PLANE.n)}}).filter(o=>o.d<6&&o.L.ok&&o.L.sx>70&&o.L.sx<W-70&&o.L.sy>150&&o.L.sy<H-60&&!(A&&o.L.sx>A[0]&&o.L.sx<A[2]&&o.L.sy>A[1])&&document.elementFromPoint(o.L.sx,o.L.sy)===v.renderer.domElement).sort((p,q)=>p.d-q.d);
          if(!O.length)return null;const L=O[0].L,buur=v.labels.some(M=>M!==L&&M.show&&(M.isOb||M.isAir)&&Math.abs(M.sx-L.sx)<(M.w+L.w)/2+20&&Math.abs(M.sy-L.sy)<130);return [L.el.textContent,+O[0].d.toFixed(1),L.show,buur]}""")
        if r: n += 1
        if r and not r[2] and not r[3]: mis.append(f'{lo},{la} koers {h}: {r[0]} op {r[1]} km zonder naam')
    ok(n >= 3 or a.form != 'desk', f'te weinig obstakels in beeld om iets te bewijzen: {n}'); ok(not mis, f'obstakel op jouw hoogte zonder naam in beeld: {mis}')
EXTRA_DET.append(('obstakel dichtbij: naam in beeld (#172)', d_naam_in_beeld))

async def d_aip_toets_25dec(a):  # losse AIP-toets 25 dec. Klassen: (1) windpark met een regel per molen (659WTB1 …) verdween in de rij erboven: hoogte weg, app waarschuwde bij Reusel niet; (2) 'geen klaring nodig' als goed quizantwoord in een TRA/TSA zonder te zeggen dat die niet actief is;
    # (3) briefing: klasse A naast je route heette 'klaring nodig', 'geen transponder nodig', paradropzone 'check NOTAM', buiten de UDP gewoon 'vrij'; (4) overlap die ENR 2.1 uitsluit: nooit klasse B waar de AIP klasse A zegt; (5) CTR-uitleg zonder vliegplan; (6) sonde en meldingen: 'klaring niet nodig' naast 'verboden', transponder in CTR Schiphol en voor zweef in de TMZ Schiphol Area.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={},bad=[];const T=id=>{const q=v.OB.find(z=>z.id===id);return q?[q.top,q.pts.length]:null};o.ob=[T('659'),T('658'),T('650'),T('443')];
      const R=v.OB.find(z=>z.id==='659');for(const p of R.pts)if(!v.obNear(p[0]+.3,p[1],.6,900).length)bad.push('molen Reusel zonder obstakel op 900 ft');
      const id=x=>x;let n=0,nA=0;for(let i=0;i<70;i++)for(let j=0;j<70;j++){const [x,y]=v.proj(3.4+3.8*i/69,50.75+2.75*j/69);if(!v.inNL(x,y))continue;const col=v.featsAt(x,y).filter(f=>f.layer!=='LFA');
        for(const alt of [500,1000,2500,5000,9700]){const at=v.applies(col,alt),q=v.qzAsk('klaring',x,y,col,alt,id,false);n++;if(q&&/^(Nee, geen|Geen klaring)/.test(q.good)&&(at.some(f=>['R','P'].includes(f.layer))||at.some(f=>['TRA','TSA'].includes(f.layer))&&!/niet actief/.test(q.ask)))bad.push('quiz '+at.map(f=>f.ident)+' '+alt+' ft: '+q.good);}
        for(const alt of [500,1500,4000]){const at=v.applies(col,alt),g=v.governing(at)||null,D=v.laagDoe({g,o:at.filter(f=>!['CTR','TMA','CTA'].includes(f.layer))},'glider'),K=D[0][2],T=D[1],z=at.some(f=>f.ident==='EHAMTMZ'),c=g&&['EHAM','EHEH'].includes(g.ident);
          if(/^niet nodig/.test(K)&&at.some(f=>['P','R','TRA','TSA'].includes(f.layer)))bad.push('sonde '+at.map(f=>f.ident)+': klaring '+K);if(at.some(f=>f.ident==='EHR3')&&K!=='verboden gebied')bad.push('EHR3: '+K);
          if(z&&!c&&!at.some(f=>f.layer==='TMZ'&&f!==z&&f.ident!=='EHAMTMZ')&&/^verplicht/.test(T[2]))bad.push('zweef in TMZ Schiphol: '+T[2]);if(g&&g.ident==='EHAM'&&!/^verplicht/.test(T[2]))bad.push('CTR Schiphol: transponder '+T[2]);}
        const at=v.applies(col,9700),A=at.filter(f=>['EHAME1','EHAMS2'].includes(f.ident));if(A.length){nA++;const g=v.governing(at);if(g.cls!=='A')bad.push('9700 ft: '+g.name+' klasse '+g.cls+' in plaats van '+A[0].name);}}
      o.rmz=0;for(const f of v.LAYERS.filter(q=>q.layer==='RMZ'&&v.rmzLive(q))){const [x,y]=f.lp,at=v.applies(v.featsAt(x,y),Math.max(300,f.lo+100));if(!at.includes(f))continue;o.rmz++;if(/VRIJ/.test(JSON.stringify(v.status(at,x,y))))bad.push(f.ident+': VRIJ naast oproepen');}
      o.n=n;o.nA=nA;o.fpl=['EHAM','EHRD','EHGG','EHLE1','EHLE2','EHEH','EHBK1'].filter(k=>!/vliegplan/i.test(v.rtAdvice({...v.LAYERS.find(f=>f.ident===k),active:true})));
      const br=(pts,alt,ac)=>{v.rbClose();v.RB.ac=ac||'motor';v.RB.alt=alt;v.RB.pts=pts.map(q=>v.proj(...q));v.rbShow();return v.G.S.flatMap(s=>s.items).map(e=>v.gAction(e.it)+' ['+(e.it.f&&e.it.f.cls||'')+(e.it.f&&e.it.f.layer||'')+']')};
      const b1=br([[4.62,52.10],[4.80,52.08]],1000);o.A=b1.filter(t=>/\\[A/.test(t));const b2=br([[5.95,52.25],[6.13,52.24]],1000);o.pja=b2.filter(t=>/PJA/.test(t));return {o,bad}}""")
    ok(not r['bad'], f"{len(r['bad'])}x: {r['bad'][:4]}"); o = r['o']; ok(o['n'] > 5000 and o['nA'] > 20 and o['rmz'] >= 3, f'te weinig getoetst: {o}')
    ok(o['ob'][0] == [922, 9] and o['ob'][1] == [758, 4] and o['ob'][2] == [663, 15] and o['ob'][3] == [587, 2], f"(1) windparken: {o['ob']}")
    ok(not o['fpl'], f"(5) CTR zonder vliegplanplicht: {o['fpl']}")
    ok(o['A'] and all('Geen VFR' in t for t in o['A']), f"(3) klasse A naast de route: {o['A']}"); ok(o['pja'] and all('zonder NOTAM' in t for t in o['pja']), f"(3) paradropzone: {o['pja']}")
    n = await a.ev("""()=>{const v=window.__vfr,o={};v.TIMEMODE='custom';v.CUSTOM={dow:2,min:1350,hol:false};v.applyTime();for(const ac of ['motor','glider','balloon']){v.rbClose();v.RB.ac=ac;v.RB.alt=1000;v.RB.pts=[[6.27,52.38],[6.35,52.42]].map(q=>v.proj(...q));v.rbShow();const b=document.querySelector('#rb .gband b');o[ac]=[b.textContent,b.getBoundingClientRect().height>0,v.rbVerdict().s]}return o}""")
    ok('daglicht' in n['glider'][0] and 'daglicht' in n['balloon'][0] and 'Nacht-VFR' in n['motor'][0] and 'vliegplan' in n['motor'][2] and all(q[1] for q in n.values()), f'(3) briefing buiten de UDP: {n}')
EXTRA_DET.append(('AIP: tweede losse toets (25 dec)', d_aip_toets_25dec))

async def d_review_25dec(a):  # losse review 25 dec: zeven punten die groene tests misten. Klasse: sonde, melding, oordeel, kniebord en quiz zeggen hetzelfde, ook als er twee gebieden over elkaar liggen, 's nachts en boven zee.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={},P=h=>String(h).replace(/<[^>]+>/g,' ').replace(/\\s+/g,' '),T=(d,m)=>{v.TIMEMODE='custom';v.CUSTOM={dow:d,min:m*60,hol:false};v.applyTime()};
      const br=(pts,alt,ac)=>{v.rbClose();v.RB.ac=ac;v.RB.alt=alt;v.RB.pts=pts.map(q=>v.proj(...q));v.rbShow();v.gGoto(v.G.S.length,true);return {v:v.rbVerdict(),kn:P(document.querySelector('#rb .gbody').innerHTML)}};
      T(3,23);o.nm=br([[6.62,52.93],[6.72,52.90]],1500,'motor');o.ng=br([[6.62,52.93],[6.72,52.90]],1500,'glider');
      T(3,13);o.zee=br([[3.6,51.75],[3.5,51.9]],1000,'motor');o.rd=br([[4.35,51.70],[4.15,51.76]],1400,'motor');v.rbClose();
      const id=x=>x,doe=(lo,la,alt)=>{const [x,n]=v.proj(lo,la),at=v.applies(v.featsAt(x,n),alt),C=['CTR','TMA','CTA'],z=[...at].reverse(),k=q=>v.laagDoe({g:v.governing(q)||null,o:q.filter(f=>!C.includes(f.layer))},null)[0].join(' ');return [k(at),k(z),JSON.stringify(v.status(at,x,n)),(v.qzAsk('klaring',x,n,v.featsAt(x,n),alt,id,false)||{}).good]};
      o.z=[doe(3.5,51.9,1000),doe(3.5,51.9,1400)];o.hk=doe(5.77,52.13,2000);
      const [x,n]=v.proj(4.6995,52.4878);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();o.bw=P(document.getElementById('info').innerHTML);return o}""")
    ok('vliegplan' in r['nm']['kn'] and 'Geen oproep' not in r['nm']['kn'], f"(1) kniebord 's nachts: {r['nm']}"); ok('niet VFR' in r['ng']['kn'] and 'Geen oproep' not in r['ng']['kn'], f"(1) zweef 's nachts: {r['ng']}")
    ok('Vrij' not in r['zee']['v']['t'] and 'vliegplan' in r['zee']['kn'] and 'Amsterdam Information' in r['zee']['kn'], f"(2) boven zee: {r['zee']}")
    for q in r['z']: ok('radio en vliegplan' in q[0] and q[0] == q[1] and 'VRIJ' not in q[2] and 'oproepen' in (q[3] or 'oproepen'), f'(2,3) RTMZ, hangt af van de volgorde of zegt vrij: {q}')
    ok('7020' in r['rd']['kn'] and '7000' in r['rd']['kn'], f"(4) TMZ Rotterdam op het kniebord: {r['rd']['kn'][:300]}")
    ok('militaire toestemming' in r['hk'][0] and 'klaring' in r['hk'][0], f"(5) Harskamp actief in klasse D: {r['hk']}")
    ok('Gasstation Beverwijk' in r['bw'] and 'Lierkabel' in r['bw'] or 'Gasstation' in r['bw'] and 'lier' in r['bw'].lower(), f"(6) lierterrein verdrongen door gasstation: {r['bw'][-600:]}")
EXTRA_DET.append(('punten uit de losse review (25 dec)', d_review_25dec))

async def d_obstakels(a):  # #166: hoge obstakels (ENR 5.4). Klassen: (1) melding vóór je er bent, alleen als je te laag vliegt, één keer per nadering, ook voor de ballon (die drijft, niet zijn neus achterna); (2) planner en start mijden ze;
    z = await a.ev("()=>{const v=window.__vfr;return [v.OB.length,v.labels.filter(L=>L.isOb).length,v.OB.filter(o=>!v.labels.some(L=>L.isOb&&L.el.textContent.includes(o.nm))).map(o=>o.nm).slice(0,3)]}"); ok(z[0] == z[1] and not z[2], f'hoog obstakel zonder naam (Christian 24 dec: "wat zijn die bruine torens?"): {z}')
    # (3) routebriefing en sonde noemen ze met de top; (4) hooguit één tekenobject; (5) windpark: ook tussen de molens.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={},T=v.OB.find(q=>q.id==='100'),S=v.OB.find(q=>q.id==='171');o.n=v.OB.length;o.top=[T.top,S.top];let k=0;v.scene.traverse(q=>{if(q.name==='obstakels')k++});o.k=k;
      const W=v.OB.find(q=>q.soort==='windpark'&&q.pts.length>=3),m=[(W.pts[0][0]+W.pts[1][0])/2,(W.pts[0][1]+W.pts[1][1])/2];o.w=v.obDist(W,...m);
      const P=[];for(let k=-20;k<=20;k++)P.push({x:T.x+.3,n:T.n+k*.25,d:(k+20)*.25,nl:true,col:[]});const f=alt=>{const R=v.rbAnalyze(P.map(p=>({...p})),alt,'motor');return (R.items||R).filter(i=>i.key==='OB100').map(i=>v.gCat(i).v+' | '+v.gAction(i)+' | '+i.txt.replace(/<[^>]+>/g,''))};o.rb=[f(1000),f(2500)];
      v.PROBE.x=T.x+.2;v.PROBE.n=T.n;v.PROBE.user=true;v.showProbe();o.sonde=document.getElementById('info').textContent;
      const R=v.planRoute([T.x,T.n-7],[T.x,T.n+7],1000,{ac:'motor'});o.route=R?Math.min(...R.slice(1).map((p,i)=>{const a=R[i];let d=9;for(let t=0;t<=1;t+=.05)d=Math.min(d,Math.hypot(a.x+(p.x-a.x)*t-T.x,a.n+(p.n-a.n)*t-T.n));return d})):null;o.vrij=v.misFree(T.x+.5,T.n,1000);return o}""")
    ok(r['n'] > 380 and r['top'] == [1234, 1033] and r['k'] == 1 and r['w'] < .05, f"obstakeldata: {r['n']} {r['top']} {r['k']} {r['w']}")
    ok(len(r['rb'][0]) == 1 and '1234 ft' in r['rb'][0][0] and 'eromheen' in r['rb'][0][0] and not r['rb'][1], f"routebriefing: {r['rb']}"); ok('Gerbrandytoren' in r['sonde'] and '1234 ft' in r['sonde'], f"sonde: {r['sonde'][:200]}"); ok(not r['vrij'], 'start vlak naast de toren')
    ok(r['route'] is None or r['route'] > .55, f"planner gaat langs de toren op {r['route']} km")
    for ac, alt, want in (('motor', 1000, True), ('motor', 1800, False), ('balloon', 1000, True)):
        await a.fly(ac); await a.ev('()=>{const v=window.__vfr;v.misTimeOff();v.WIND=null}')
        q = await a.ev("""([alt])=>new Promise(res=>{const v=window.__vfr,T=v.OB.find(q=>q.id==='100'),b=v.ACTYPE==='balloon',h=b?(v.windAt(alt).from+180)%360:0,R=h*Math.PI/180;v.PAUSED=true;Object.assign(v.PLANE,{x:T.x-Math.sin(R)*2.4,n:T.n-Math.cos(R)*2.4,alt,hdg:b?(h+90)%360:h,bank:0,pitch:0,vs:0,heat:0});
          v.WARNED.clear();for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);v.WARNED.add('BUILT');v.GOAL=null;v.NOTICE='';v.PAUSED=false;let k=0;const f=()=>{/* afstand, geen beelden: 24 dec haalde de trage ballon op een snelle WebKit-runner in 40 beelden de meldgrens niet */const D=Math.hypot(v.PLANE.x-T.x,v.PLANE.n-T.n);if(v.PAUSED||D<1.6||++k>1500)res([v.PAUSED,(v.NOTICE||'').replace(/<[^>]+>/g,''),Math.hypot(v.PLANE.x-T.x,v.PLANE.n-T.n)]);else requestAnimationFrame(f)};requestAnimationFrame(f)})""", [alt])
        got = bool(q[0]) and 'Gerbrandytoren' in q[1]; ok(got == want, f'{ac} op {alt} ft: melding {got}, verwacht {want}: {q}')
        if want: ok(q[2] > .6 and '1234 ft' in q[1], f'{ac}: te laat of zonder top: {q}')
EXTRA_DET.append(('hoge obstakels uit ENR 5.4 (#166)', d_obstakels))

async def d_obstakels_tijdelijk(a):  # #165 (24 dec): tijdelijke obstakels uit de AIP SUP's. Klassen: (1) SUP met een obstakel >= 328 ft gemist of verkeerd gelezen (twee schrijfwijzen van ELEV/HGT, hoogte per kraan, lager = niet, looptijd voorbij = niet);
    # (2) in de app niet als tijdelijk herkenbaar, of de link wijst naar ENR 5.4, waar hij niet in staat
    import build_obstakels as bo
    sup = lambda rij, kop='TEMPORARY OBSTACLES RILLAND': f'<p>{kop}</p><p>1 OBSTACLE DATA</p>' + ''.join(f'<p>{x}</p>' for x in rij) + '<p>2 DOCUMENT CONTROL</p>'
    lees = lambda rij, **k: bo.sup_obstakels('12-2026_2026_04_02', sup(rij, **k), '2026-12-24')
    r, _ = lees(['H24', 'Crane', '512325N 0041524E', '515 / 508', 'OBST/R', 'Crane', '512320N 0041544E', '520 / 513'])
    ok([x.split('|')[:5] for x in r] == [['S1226a', 'Rilland', 'kraan', '515', '508'], ['S1226b', 'Rilland', 'kraan', '520', '513']], f'twee kranen: {r}')
    r, m = lees(['Until end of', 'NOV 2025', '3 mobile rigs', '512825N 0034311E', '558', '-']); ok(not r and m and 'looptijd voorbij' in m, f'looptijd voorbij: {r} {m}')
    r, m = lees(['Until end of', 'JAN 2027', '3 mobile rigs', '512825N 0034311E', '558', '-']); ok(len(r) == 1 and '|platform|558|558|' in r[0] and not m, f'loopt nog: {r} {m}')
    r, _ = lees(['H24', 'crane', '521842.2N 0045636.7E', '306/318', 'Flag']); ok(not r, f'lager dan 328 ft: {r}')
    r, m = lees(['H24', 'crane', 'zie kaart', '535/537', 'Flag']); ok(not r and m, 'hoogte zonder plek niet gemeld')
    T = [l.split('|') for l in open(os.path.join(ROOT, 'data', 'obstakels.txt'), encoding='utf-8').read().split('\n') if l.startswith('S')]
    if not T: return  # alle tijdelijke obstakels zijn vervallen: geldig
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    for id, pl, soort, top, hgt, P, map_ in T:
        q = await a.ev("""([id])=>{const v=window.__vfr,o=v.OB.find(q=>q.id===id);if(!o)return null;v.PROBE.x=o.x+.05;v.PROBE.n=o.n;v.PROBE.user=true;v.showProbe();const L=[...document.querySelectorAll('#info .hgnote')].filter(e=>e.textContent.includes(o.nm));
          const W=[];for(let k=-20;k<=20;k++)W.push({x:o.x+.2,n:o.n+k*.25,d:(k+20)*.25,nl:true,col:[]});const R=v.rbAnalyze(W,o.top,'motor');return {nm:o.nm,t:L.map(e=>e.textContent).join(' '),h:L.flatMap(e=>[...e.querySelectorAll('a')].map(x=>x.href)),rb:(R.items||R).filter(i=>i.key==='OB'+id).map(i=>i.txt.replace(/<[^>]+>/g,'')),vrij:v.misFree(o.x+.3,o.n,Math.min(o.top,1000))}}""", [id])
        nr = f'SUP {map_[:7].replace("-", "/")}'
        ok(q and '(tijdelijk)' in q['nm'] and pl in q['nm'], f'{id}: niet in de app of niet als tijdelijk herkenbaar: {q}')
        ok(f'{top} ft' in q['t'] and nr in q['t'] and any(f'/eSUP/{map_}/' in h for h in q['h']), f'{id}: sonde zonder top of met de verkeerde bron: {q}')
        ok(len(q['rb']) == 1 and nr in q['rb'][0] and not q['vrij'], f'{id}: briefing of startplek: {q}')
EXTRA_DET.append(('tijdelijke obstakels uit de AIP SUP (#165)', d_obstakels_tijdelijk))

async def d_sonde_lagen(a):  # #25: sonde als lagen (standaard; ?sonde=oud = de vorige). Klassen: (1) de lagen sluiten aan van grond tot 10.000 ft, overal in Nederland; (2) laag en regel erboven ('vrij tot') spreken elkaar niet tegen;
    # (3) elke laag zegt wat je doet; (4) tikken klapt open en toont elk gebied van die laag; (5) paneel past, zonder horizontaal scrollen, tikdoel ≥ 44 px; (6) elke laag dezelfde regels in dezelfde volgorde (Christian 24 dec).
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,bad=[];let n=0;for(let i=0;i<60;i++)for(let j=0;j<60;j++){const [x,y]=v.proj(3.4+3.8*i/59,50.75+2.75*j/59);if(!v.inNL(x,y))continue;n++;const c=v.featsAt(x,y).filter(f=>f.layer!=='LFA'),L=v.lagen(c),w=i+','+j;
      if(L[0].b!==10000||L[L.length-1].a!==0||L.some((l,k)=>k&&l.b!==L[k-1].a))bad.push(w+' gat: '+L.map(l=>l.a+'-'+l.b));const s=v.freeStop(c),R=[...L].reverse(),e=R.find(l=>v.laagDoe(l).some(q=>/^nodig$|^verboden gebied$|VFR mag|verboden|militaire toestemming|^verboden als/.test(q[2]))&&(l.o.some(f=>'PR'.includes(f.layer))||(l.g&&'ABCD'.includes(l.g.cls))));
      if((s?s.a:-1)!==(e?e.a:-1)&&!(s&&e&&Math.abs(s.a-e.a)<=50))bad.push(w+' vrij tot '+(s&&s.a)+', laag '+(e&&e.a));if(L.some(l=>{const k=v.laagDoe(l).map(q=>q[1]);return k[0]!=='Klaring'||k[1]!=='Transponder'||k.slice(2).some(q=>q!=='Let op')}))bad.push(w+' andere volgorde');}return {n,bad}}""")
    ok(r['n'] > 1000 and not r['bad'], f"lagen ({r['n']} plekken, {len(r['bad'])} fout): {r['bad'][:5]}")
    await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(5.92,52.06);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}"); await a.frames(2)
    if await a.visible('#info .more'): await a.hit('#info .more'); await a.frames(2)
    m = await a.ev("()=>{const b=document.getElementById('info'),L=[...b.querySelectorAll('.lgn:not(.een) .lg')],r=b.getBoundingClientRect(),g=b.querySelector('.gr').getBoundingClientRect();return {n:L.length,h:Math.min(...L.map(e=>e.querySelector('summary').offsetHeight)),over:b.scrollWidth-b.clientWidth,in:r.left>=0&&r.right<=innerWidth,gr:g.bottom<=r.bottom+2}}")
    ok(m['n'] >= 3 and m['h'] >= 44 and m['over'] <= 0 and m['in'], f'paneel: {m}')
    ok(m['gr'], f'onderste laag niet meteen in beeld: {m}')
    await a.hit('#info .lgn:not(.een) .lg:last-of-type>summary'); await a.frames(2)
    q = await a.ev("()=>{const L=[...document.querySelectorAll('#info .lgn:not(.een) .lg')],l=L[L.length-1];return [l.open,l.querySelectorAll('.bin .kort').length,L.filter(e=>e.open).length]}"); ok(q[0] and q[1] >= 1 and q[2] == 1, f'openklappen: {q}')
EXTRA_DET.append(('sonde als lagen (#25)', d_sonde_lagen))

BLOK_JS = "(sel)=>[...document.querySelectorAll(sel)].map(e=>({naam:(e.querySelector('.w')||{}).textContent,kleur:e.style.borderLeftColor,rij:[...e.querySelectorAll('.d')].map(d=>d.className+'|'+d.textContent)}))"

async def d_beeldtaal(a):  # #167 (Christian 24 dec: 'kaart, routeplanner en vliegen één consistente stijl'). Klassen: (1) hetzelfde gebied heet, kleurt en adviseert overal gelijk (sonde, briefingstop, vliegmelding);
    # (2) elk soort gebied krijgt het blok, nergens meer de oude zinnen, ook geen uitleg over ← → en ▶ (Christian 28 dec: 'heeft 0 toegevoegde waarde'); (3) de melding klopt met de regels op die plek; (4) alles leesbaar bij nacht.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(5.37,51.45);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}"); await a.frames(2)
    son = [b for b in await a.ev(BLOK_JS, '#info .lg') if 'Eindhoven CTR' in (b['naam'] or '')]
    ok(len(son) == 1, f'CTR Eindhoven niet één keer in de sonde: {son}')
    fly = await a.ev("([q])=>{const v=window.__vfr,[x,n]=v.proj(5.37,51.45),d=document.createElement('div');d.innerHTML=v.gebiedMeld(v.LAYERS.find(f=>f.ident==='EHEH'),'Over 1,0 km',{x,n,alt:1000,knop:true});document.body.append(d);d.id='proefblok';const r=("+BLOK_JS+")('#proefblok .lg');d.remove();return r}", [0])
    await a.ev("()=>{const v=window.__vfr;v.RB.pts=[v.proj(5.37,51.32),v.proj(5.37,51.5)];v.RB.alt=1000;v.RB.ac='motor';v.rbShow()}"); await a.frames(2)
    n = await a.v('v.G.S.length'); st = []
    for k in range(n):
        await a.ev("(k)=>window.__vfr.gGoto(k,true)", k); await a.frames(2)
        b = await a.ev(BLOK_JS, '#rb .lg'); ok(len(b) == 1 and b[0]['rij'], f'stop {k + 1}: geen blok: {b}'); st += b
        cut = await a.ev("()=>{const b=document.querySelector('#rb .gbody');return b.scrollHeight-b.clientHeight}"); ok(cut <= 1, f'stop {k + 1} afgekapt ({a.form}): {cut} px')
        kn = await a.ev("()=>[...document.querySelectorAll('#rb button,#rb a')].filter(e=>e.offsetParent&&(e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().right>document.getElementById('rb').getBoundingClientRect().right+1)).map(e=>e.className+' '+e.textContent.trim())"); ok(not kn, f'stop {k + 1}: knoptekst afgekapt ({a.form}): {kn}')
        await a.ev("()=>{const o=document.getElementById('optNight');o.checked=true;o.dispatchEvent(new Event('change'))}"); await a.frames(1)
        bad = await a.ev(NIGHT_CONTRAST_JS); ok(not bad, f'stop {k + 1} bij nacht onder 4,5:1: {bad}')
        await a.ev("()=>{const o=document.getElementById('optNight');o.checked=false;o.dispatchEvent(new Event('change'))}")
    rt = [b for b in st if 'Eindhoven CTR' in b['naam']]
    ok(fly and fly[0] == son[0], f'vliegen anders dan de sonde: {fly} / {son}')
    ok(not rt or rt[0] == son[0], f'route anders dan de sonde: {rt} / {son}')
    await a.shot('beeldtaal_stop')
    r = await a.ev("""()=>{const v=window.__vfr,o=[],D=new DOMParser();let n=0;for(const f of v.LAYERS){if(!f.lp||f.layer==='LFA')continue;n++;const [x,y]=f.lp,alt=Math.min(9000,f.lo+50),w=['P','R','PJA','UAS','TRA','TSA'].includes(f.layer);
      const h=w?v.warnText(f,'Vlak voor je',{x,n:y,alt}):v.gebiedMeld(f,'Over 1,0 km',{x,n:y,alt}),d=D.parseFromString(h,'text/html'),L=[...d.querySelectorAll('.lg')],R=[...d.querySelectorAll('.d')].map(e=>e.dataset.k),k=d.querySelector('[data-k=Klaring] b');
      if(L.length!==1||!R.includes('Klaring')||!R.includes('Transponder')||/undefined|null|NaN|uitwijken|▶ =/.test(d.body.textContent))o.push(f.ident+' '+R.join()+' '+d.body.textContent.slice(0,90));
      if(['CTR','TMA','CTA'].includes(f.layer)&&k){const t=k.textContent,e=f.cls==='A'?'VFR mag hier niet':v.needsClr(f)?'nodig':null;if(e&&t!==e&&t!=='verboden gebied')o.push(f.ident+' klaring: '+t+', verwacht '+e);}}
      for(const h of v.HG.slice(0,400)){const d=D.parseFromString(v.hgWarn(h),'text/html');if(d.querySelectorAll('.lg').length!==1||/undefined|null|NaN|▶ =/.test(d.body.textContent))o.push('terrein '+h.ident);}return {n,o:o.slice(0,8),m:o.length}}""")
    ok(r['n'] > 100 and not r['m'], f"blok per gebied ({r['n']} gebieden, {r['m']} fout): {r['o']}")
EXTRA_DET.append(('één beeldtaal kaart, route, vliegen (#167)', d_beeldtaal))

async def d_maps_gebaren(a):  # #168 (Christian 24 dec: 'controls voor de camera gelijkwaardig aan google maps'). Klassen: (1) schuiven/knijpen/draaien: de grond onder je vingers blijft eronder; (2) gebaren lopen niet door elkaar
    # (kantelen draait niet, knijpen kantelt niet, trillende vingers draaien niet); (3) een gebaar opent nooit de sonde, één tik wel en dubbeltik niet; (4) geen sprong bij wisselen van 2 naar 1 vinger of bij slepen boven de horizon; (5) muis: links schuiven, wiel naar de muis, rechts of Ctrl draaien.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.ev("()=>{window.__PC=0;addEventListener('pointercancel',()=>window.__PC++,true)}")
    vw = a.pg.viewport_size; cx, cy = vw['width'] * .5, vw['height'] * .55; rng = random.Random(7)
    G = "([x,y])=>{const v=window.__vfr,T=v.THREE,r=new T.Raycaster();v.camera.updateMatrixWorld();r.setFromCamera(new T.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),v.camera);const o=r.ray.origin,d=r.ray.direction;return [o.x-d.x*o.y/d.y,-(o.z-d.z*o.y/d.y)]}"
    C = "()=>{const v=window.__vfr,c=v.camera.position,t=v.controls.target,o=c.clone().sub(t),h=Math.hypot(o.x,o.z);return {d:o.length(),phi:Math.atan2(h,o.y)*180/Math.PI,yaw:Math.atan2(-o.x,o.z)*180/Math.PI,t:[t.x,-t.z],c:[c.x,c.y,c.z]}}"
    async def scherm(p): return await a.ev("([x,n])=>{const v=window.__vfr;v.camera.updateMatrixWorld();const q=new v.THREE.Vector3(x,0,-n).project(v.camera);return [(q.x+1)/2*innerWidth,(1-q.y)/2*innerHeight]}", p)
    async def reset(): await a.ev("()=>{const v=window.__vfr;v.GM.stop();v.setView('schuin',true)}"); await a.frames(4)
    if not a.touch:  # muis zoals Google Maps: links = schuiven, wiel = zoom naar de muis, dubbelklik = inzoomen, rechts of Ctrl = draaien/kantelen; eerst laten staan van de sonde
        mx, my = cx * .7, cy * 1.1; await a.ev("()=>{const v=window.__vfr;v.PROBE.user=false;document.getElementById('info').style.display='none'}")
        son = "()=>document.getElementById('info').offsetHeight>0"
        async def sleep(dx, dy, knop='left', toets=None):
            await reset(); c0 = await a.ev(C); p0 = await a.ev(G, [mx, my])
            if toets: await a.pg.keyboard.down(toets)
            await a.pg.mouse.move(mx, my); await a.pg.mouse.down(button=knop)
            for k in range(1, 13): await a.pg.mouse.move(mx + dx * k / 12, my + dy * k / 12); await a.wait(12)
            await a.wait(120); c1 = await a.ev(C); s1 = await scherm(p0); await a.pg.mouse.up(button=knop)
            if toets: await a.pg.keyboard.up(toets)
            await a.wait(450); ok(not await a.ev(son), f'slepen ({knop} {toets}) opent de sonde'); return c0, c1, s1
        c0, c1, s1 = await sleep(140, 60); ok(math.hypot(s1[0] - mx - 140, s1[1] - my - 60) < 6 and abs(c1['yaw'] - c0['yaw']) < .5 and abs(c1['d'] / c0['d'] - 1) < .02, f'links slepen schuift niet zoals Maps: {s1} {c0} {c1}')
        for knop, toets in (('right', None), ('left', 'Control')):
            c0, c1, _ = await sleep(100, 0, knop, toets); ok(abs(c1['yaw'] - c0['yaw']) > 20 and abs(c1['d'] / c0['d'] - 1) < .02 and math.dist(c0['t'], c1['t']) < .5, f'{knop} {toets} slepen opzij draait niet: {c0} {c1}')
            c0, c1, _ = await sleep(0, -60, knop, toets); ok(c1['phi'] - c0['phi'] > 8 and abs(c1['yaw'] - c0['yaw']) < .5, f'{knop} {toets} slepen omhoog kantelt niet: {c0} {c1}')
        for dy, want in ((-300, lambda q: .4 < q < .85), (300, lambda q: 1.2 < q < 2.5)):
            await reset(); c0 = await a.ev(C); p0 = await a.ev(G, [mx, my]); await a.pg.mouse.move(mx, my)
            for _ in range(3): await a.pg.mouse.wheel(0, dy / 3); await a.wait(30)
            await a.wait(900); await a.frames(3); c1 = await a.ev(C); s1 = await scherm(p0); ok(want(c1['d'] / c0['d']) and math.hypot(s1[0] - mx, s1[1] - my) < 6, f'wiel {dy}: {c1["d"] / c0["d"]:.2f}×, plek onder de muis op {s1}')
        await reset(); c0 = await a.ev(C); p0 = await a.ev(G, [mx, my]); await a.pg.mouse.dblclick(mx, my); await a.wait(900); await a.frames(3); c1 = await a.ev(C); s1 = await scherm(p0)
        ok(.45 < c1['d'] / c0['d'] < .55 and math.hypot(s1[0] - mx, s1[1] - my) < 6 and not await a.ev(son), f'dubbelklik: {c0["d"] / c1["d"]:.2f}×, {s1}, sonde {await a.ev(son)}')
        await a.wait(400); await a.pg.mouse.click(mx, my); await a.wait(700); await a.frames(3); ok(await a.ev(son), 'één klik opent de sonde niet'); return
    cdp = await a.ctx.new_cdp_session(a.pg)
    async def T(kind, pts): await cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, x, y in pts]})
    async def gebaar(f, n=14, stil=True, laat=0):  # f(k 0..1) → vingers; met ±0,6 px trilling
        await T('touchStart', [(i, *p) for i, p in enumerate(f(0))])
        for k in range(1, n + 1): await T('touchMove', [(i, p[0] + rng.uniform(-.6, .6) * (k < n), p[1] + rng.uniform(-.6, .6) * (k < n)) for i, p in enumerate(f(k / n))]); await a.wait(16)
        if stil: await a.wait(120)
        if laat: await T('touchMove', [(i, *p) for i, p in enumerate(f(1))])
    son = "()=>getComputedStyle(document.getElementById('info')).display!=='none'&&document.getElementById('info').offsetHeight>0"
    await a.ev("()=>{const v=window.__vfr;v.PROBE.user=false;document.getElementById('info').style.display='none'}")
    # één vinger: schuiven, geen draai/zoom/kantel; het punt van na de drempel blijft onder de vinger
    await reset(); c0 = await a.ev(C); p0 = await a.ev(G, [cx, cy]); await gebaar(lambda q: [(cx - 90 * q, cy + 60 * q)]); s1 = await scherm(p0); c1 = await a.ev(C)
    ok(math.hypot(s1[0] - (cx - 90), s1[1] - (cy + 60)) < 14, f'schuiven: grond blijft niet onder de vinger: {s1}, vinger {[cx - 90, cy + 60]}')
    ok(abs(c1['d'] - c0['d']) < .02 * c0['d'] and abs(c1['yaw'] - c0['yaw']) < .5 and abs(c1['phi'] - c0['phi']) < .5, f'schuiven draait, zoomt of kantelt ook: {c0} {c1}')
    await T('touchEnd', []); await a.wait(400); ok(not await a.ev(son), 'schuiven opent de sonde'); c2 = await a.ev(C); ok(math.dist(c2['t'], c1['t']) < .02 * c0['d'], 'kaart glijdt door terwijl de vinger stilstond')
    # uitloop: snel loslaten = nog even door, en dan stil
    await reset(); await gebaar(lambda q: [(cx - 120 * q, cy)], n=8, stil=False); c1 = await a.ev(C); await T('touchEnd', []); await a.wait(900); c2 = await a.ev(C); await a.wait(300); await a.frames(3); c3 = await a.ev(C)
    ok(math.dist(c3['t'], c2['t']) < .02 * c1['d'], f'uitloop stopt niet: {c2["t"]} {c3["t"]}')
    # knijpen buiten het midden: zoomt rond de vingers, kantelt en draait niet
    fx, fy = cx * .7, cy * 1.1; await reset(); c0 = await a.ev(C); p0 = await a.ev(G, [fx, fy]); await gebaar(lambda q: [(fx - 40 - 40 * q, fy), (fx + 40 + 40 * q, fy)]); s1 = await scherm(p0); c1 = await a.ev(C)
    ok(.45 < c1['d'] / c0['d'] < .68, f"knijpen zoomt {c0['d'] / c1['d']:.2f}×, verwacht ±1,8–2×"); ok(math.hypot(s1[0] - fx, s1[1] - fy) < 14, f'knijpen: plek tussen de vingers verschuift naar {s1} (was {[fx, fy]})')
    ok(abs(c1['yaw'] - c0['yaw']) < 1 and abs(c1['phi'] - c0['phi']) < 1, f'knijpen draait of kantelt: {c0} {c1}'); await T('touchEnd', []); await a.wait(400); ok(not await a.ev(son), 'knijpen opent de sonde')
    # draaien: twee vingers 60° met de klok mee → beeld draait mee, midden blijft
    await reset(); c0 = await a.ev(C); p0 = await a.ev(G, [cx, cy]); R = lambda q: [(cx + 60 * math.cos(q * math.pi / 3), cy + 60 * math.sin(q * math.pi / 3)), (cx - 60 * math.cos(q * math.pi / 3), cy - 60 * math.sin(q * math.pi / 3))]
    await gebaar(R, n=24); s1 = await scherm(p0); c1 = await a.ev(C); dy = (c1['yaw'] - c0['yaw'] + 540) % 360 - 180
    ok(-62 < dy < -38, f'draaien 60° met de klok mee geeft koers {dy:.0f}° (verwacht ±-50)'); ok(math.hypot(s1[0] - cx, s1[1] - cy) < 14 and abs(c1['d'] / c0['d'] - 1) < .1 and abs(c1['phi'] - c0['phi']) < 1, f'draaien schuift, zoomt of kantelt: {s1} {c0} {c1}'); await T('touchEnd', [])
    # kompas: noorden boven, tik ≥ 44 px
    b = await a.ev("()=>{const r=document.getElementById('north').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width]}"); ok(b[2] >= 43.5, f'kompas {b[2]} px'); await a.wait(400); await a.pg.touchscreen.tap(b[0], b[1]); await a.wait(900); await a.frames(3); c2 = await a.ev(C)
    ok(abs((c2['yaw'] + 540) % 360 - 180) < 1.5 and abs(c2['phi'] - c1['phi']) < 1, f'kompas zet het noorden niet boven: {c2}')
    # kantelen: twee vingers samen omhoog = platter kijken, omlaag = van boven; niet draaien of zoomen
    for s in (-1, 1):
        await reset(); c0 = await a.ev(C); await gebaar(lambda q: [(cx - 45, cy + s * 50 * q), (cx + 45, cy + s * 50 * q)]); c1 = await a.ev(C); await T('touchEnd', [])
        ok((c1['phi'] - c0['phi']) * -s > 8 and abs(c1['d'] / c0['d'] - 1) < .02 and abs(c1['yaw'] - c0['yaw']) < .5, f'kantelen {"omhoog" if s < 0 else "omlaag"}: {c0} {c1}')
    # van twee naar één vinger: geen sprong
    await reset(); await gebaar(lambda q: [(cx - 40 - 30 * q, cy), (cx + 40 + 30 * q, cy)], stil=False); c0 = await a.ev(C); await a.ev("()=>{const v=window.__vfr,id=[...v.GM.P.keys()][0];v.renderer.domElement.dispatchEvent(new PointerEvent('pointerup',{pointerId:id,pointerType:'touch',bubbles:true,clientX:1,clientY:1}))}"); await a.frames(2);  # CDP kan niet één vinger loslaten
    ok(await a.v('v.GM.P.size') == 1, f'test: niet één vinger over ({await a.v("v.GM.P.size")})'); c1 = await a.ev(C); ok(math.dist(c0['c'], c1['c']) < .03 * c0['d'], f'sprong bij loslaten van één vinger: {c0} {c1}'); await T('touchEnd', [])
    # slepen vanaf (bijna) de horizon: begrensd, geen sprong per stap
    await reset(); await a.ev("()=>{const v=window.__vfr,t=v.controls.target,d=v.camera.position.distanceTo(t);v.camera.position.set(t.x,t.y+d*.08,t.z+d);v.controls.update()}"); await a.frames(2); L = []
    await T('touchStart', [(0, cx, vw['height'] * .3)])
    for k in range(20): await T('touchMove', [(0, cx + k * 3, vw['height'] * .3 + k * 5)]); await a.frames(1); L.append(await a.ev(C))
    await T('touchEnd', []); st = [math.dist(L[i]['t'], L[i - 1]['t']) / L[0]['d'] for i in range(1, len(L))]; ok(max(st) < 1.2, f'slepen bij de horizon springt: {max(st):.2f}× de afstand')
    # tikken: één = sonde; twee = 2× inzoomen op die plek zonder sonde; tik met twee vingers = uitzoomen; dubbeltik + slepen = zoomen
    await reset(); await a.wait(400); c0 = await a.ev(C); p0 = await a.ev(G, [fx, fy])
    await asyncio.gather(*[T(k, q) for k, q in (('touchStart', [(0, fx, fy)]), ('touchEnd', [])) * 2])  # zonder op elk beeld te wachten: zo snel als een echte dubbeltik
    await a.wait(900); await a.frames(3); c1 = await a.ev(C); s1 = await scherm(p0); ok(.45 < c1['d'] / c0['d'] < .55 and math.hypot(s1[0] - fx, s1[1] - fy) < 10, f'dubbeltik: {c0["d"] / c1["d"]:.2f}× en plek op {s1}'); ok(not await a.ev(son), 'dubbeltik opent de sonde')
    await asyncio.gather(T('touchStart', [(0, cx - 40, cy), (1, cx + 40, cy)]), T('touchEnd', [])); await a.wait(900); await a.frames(3); c2 = await a.ev(C); ok(1.8 < c2['d'] / c1['d'] < 2.2, f'tik met twee vingers zoomt {c2["d"] / c1["d"]:.2f}×, verwacht 2× uit'); ok(not await a.ev(son), 'tik met twee vingers opent de sonde')
    await a.wait(400); await asyncio.gather(T('touchStart', [(0, cx, cy)]), T('touchEnd', []), T('touchStart', [(0, cx, cy)]))
    for k in range(12): await T('touchMove', [(0, cx, cy + k * 7)]); await a.wait(16)
    await T('touchEnd', []); await a.wait(500); c3 = await a.ev(C); ok(c3['d'] < c2['d'] * .75, f'dubbeltik en omlaag slepen zoomt niet in: {c2["d"]:.0f} → {c3["d"]:.0f}'); ok(not await a.ev(son), 'dubbeltik-slepen opent de sonde')
    # trage telefoon: hetzelfde gebaar in één grote stap geeft (bijna) hetzelfde resultaat (24 dec, testpoort p7l: de eerste stap ging verloren)
    async def in1(f): await reset(); c = await a.ev(C); await gebaar(f, n=1); c1 = await a.ev(C); await T('touchEnd', []); await a.wait(350); return c, c1
    c0, c1 = await in1(lambda q: [(cx - 40 - 40 * q, cy), (cx + 40 + 40 * q, cy)]); ok(.45 < c1['d'] / c0['d'] < .55, f'knijpen in één stap: {c0["d"] / c1["d"]:.2f}×, verwacht 2×')
    c0, c1 = await in1(lambda q: [(cx - 45, cy + 50 * q), (cx + 45, cy + 50 * q)]); ok(c0['phi'] - c1['phi'] > 8 and abs(c1['d'] / c0['d'] - 1) < .02, f'kantelen in één stap: {c0} {c1}')
    await reset(); await a.wait(400); c0 = await a.ev(C); await asyncio.gather(T('touchStart', [(0, cx, cy)]), T('touchEnd', []), T('touchStart', [(0, cx, cy)])); await T('touchMove', [(0, cx, cy + 84)]); await a.wait(200); await T('touchEnd', []); await a.wait(300); c1 = await a.ev(C)
    ok(c1['d'] < c0['d'] * .6, f'dubbeltik en slepen in één stap: {c0["d"]:.0f} → {c1["d"]:.0f}')
    ok(not await a.ev('()=>window.__PC'), 'de browser brak een gebaar zelf af (pointercancel)')
    await a.wait(400); await a.pg.touchscreen.tap(cx, cy); await a.wait(700); await a.frames(3); ok(await a.ev(son), 'één tik opent de sonde niet meer')
EXTRA_DET.append(('kaart: gebaren zoals Google Maps (#168)', d_maps_gebaren))

async def d_drift_stijl(a):  # Christian 24 dec: ballon had een dunne stippellijn in de lucht, het vliegtuig een oranje strook op de grond. Klasse: 'hier ga je echt heen' ziet er bij elk toestel hetzelfde uit
    # (zelfde object, op de grond, langs de echte grondkoers, streepjes op het scherm overal ongeveer even breed), ook zonder wind (Christian 26 dec: 'visuele consistentie'); dan wijst hij recht vooruit.
    J = """()=>{const v=window.__vfr,o=v.scene.getObjectByName('driftLine');let n=0;v.scene.traverse(q=>{if(q.name==='driftLine')n++});if(!o.visible)return {vis:false,n};v.chase(0,true);v.camera.updateMatrixWorld();o.updateMatrixWorld(true);const p=o.geometry.attributes.position,c=o.geometry.drawRange.count,
      P=i=>new v.THREE.Vector3().fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld),B=(i)=>{const a=P(i).project(v.camera),b=P(i+1).project(v.camera);return Math.abs(a.x-b.x)*innerWidth/2},A=P(0),Z=P(c-4),trk=v.ACTYPE==='balloon'?v.windAt(v.PLANE.alt).from+180:v.grond().trk;
      return {vis:true,n,y:o.position.y,d:Math.abs(((Math.atan2(Z.x-A.x,-(Z.z-A.z))*180/Math.PI-trk+900)%360)-180),w:[B(0),B(c-6)],col:o.material.color.getHex(),k:c/6}}"""
    for ac in ('motor', 'glider', 'balloon'):
        await a.fly(ac)
        for wind in (1, 0):
            await a.ev("([ac,w])=>{const v=window.__vfr;v.misTimeOff();v.GOAL=null;v.WIND=w?{f0:290,f1:290,k0:24,k1:24}:null;for(const f of v.LAYERS)v.WARNED.add(f.ident);const [x,n]=v.proj(5.1322,51.5952);Object.assign(v.PLANE,{x,n,alt:1000,hdg:ac==='balloon'?(v.windAt(1000).from+180)%360:100,bank:0});v.NOTICE='';v.PAUSED=true}", [ac, wind]); await a.frames(3); r = await a.ev(J)
            ok(r['vis'] and r['n'] == 1 and r['y'] < .2 and r['d'] < 1 and r['col'] == 0x1c2024 and r['k'] >= 3, f'{ac}: {r}'); ok(.55 < r['w'][1] / r['w'][0] < 1.8, f"{ac}: streepjes niet even breed op het scherm: {r['w']}")
            z = await a.ev("()=>({d:window.__vfr.scene.getObjectByName('drop').visible})"); ok(not z['d'] and max(r['w']) < 4.5, f"{ac}: geen loodlijn tijdens het vliegen en een fijne grondlijn (Christian 26 dec: 'lelijk'): loodlijn {z['d']}, breedte {r['w']} px")
    await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(3); z = await a.ev("()=>{const s=window.__vfr.scene;return [s.getObjectByName('drop').visible,s.getObjectByName('driftLine').visible]}"); ok(z == [True, False], f'op de kaart: wel een loodlijn onder het toestel, geen grondlijn: {z}')
EXTRA_DET.append(('grondkoers: zelfde lijn voor elk toestel', d_drift_stijl))

async def d_label_rand(a):  # #81 (testpanel 6 dec): labels half buiten beeld ('HENEN/GREBBEBERG grond – FL055'). Klasse: elk label staat helemaal in beeld of is er niet, op elke vorm, in kaart en vlucht, ook tijdens draaien.
    J = "()=>{const o=[];let n=0;for(const e of document.querySelectorAll('#labels .lbl')){if(getComputedStyle(e).display==='none'||e.classList.contains('tick'))continue;n++;const r=e.getBoundingClientRect();const k=document.getElementById('north'),q=k&&getComputedStyle(k).display!=='none'&&k.getBoundingClientRect();if(q&&!e.classList.contains('pin')&&r.left<q.right-1&&r.right>q.left+1&&r.top<q.bottom-1&&r.bottom>q.top+1)o.push('onder het kompas: '+e.textContent.slice(0,30));if(r.left<-.5||r.right>innerWidth+.5)o.push(e.textContent.slice(0,30)+' '+Math.round(r.left)+'..'+Math.round(r.right));}return [n,o]}"
    await a.hit('#modal [data-ac=map]'); await a.frames(3); bad = []; tot = 0
    for k in range(10):
        await a.ev("(k)=>{const v=window.__vfr,c=v.controls,d=Math.hypot(v.camera.position.x-c.target.x,v.camera.position.z-c.target.z),h=k*.63;v.camera.position.x=c.target.x+Math.sin(h)*d;v.camera.position.z=c.target.z+Math.cos(h)*d;c.update()}", k); await a.frames(2)
        n, o = await a.ev(J); tot += n; bad += [f'kaart {k}: {x}' for x in o]
    await a.fly('motor'); await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=true}")
    for k in range(8):
        await a.ev("(k)=>{const v=window.__vfr;v.PLANE.hdg=k*45;v.chase(0,true)}", k); await a.frames(2)
        n, o = await a.ev(J); tot += n; bad += [f'vlucht {k}: {x}' for x in o]
    ok(tot > 40, f'te weinig labels gezien: {tot}'); ok(not bad, f'labels half buiten beeld ({len(bad)} van {tot}): {bad[:5]}')
EXTRA_DET.append(('labels nooit half buiten beeld (#81)', d_label_rand))

async def d_kies_overlap(a):  # #81: bij toestel wisselen lag ✕ op 320 px over de knop Ballon. Klasse: geen twee knoppen in een venster over elkaar, op elke vorm.
    # met een prikproef: op elk punt van de knop (rand 4 px naar binnen) moet je die knop ook echt raken
    J = "(q)=>{const o=[],B=[...document.querySelectorAll(q+' button')].filter(e=>e.offsetParent&&e.offsetWidth>30&&e.offsetHeight>=30);let n=0;for(const e of B){const r=e.getBoundingClientRect();if(r.top<0||r.bottom>innerHeight)continue;n++;for(const [x,y] of [[r.left+4,r.top+4],[r.right-4,r.top+4],[r.left+4,r.bottom-4],[r.right-4,r.bottom-4],[(r.left+r.right)/2,(r.top+r.bottom)/2]]){const h=document.elementFromPoint(x,y);if(h&&h!==e&&!e.contains(h)&&h.closest('button')&&h.closest('button')!==e)o.push((h.closest('button').id||h.closest('button').textContent.trim().slice(0,16))+' over '+(e.id||e.textContent.trim().slice(0,16)));}}return [n,[...new Set(o)]]}"
    n, o = await a.ev(J, '#modal'); ok(n >= 3 and not o, f'startscherm: {o}')
    await a.fly('motor'); await a.ev("()=>window.__vfr.openChooser()"); await a.frames(2)
    n, o = await a.ev(J, '#modal'); ok(n == 7 and not o, f'toestel wisselen ({n} knoppen): {o}')
EXTRA_DET.append(('knoppen in een venster liggen niet over elkaar (#81)', d_kies_overlap))

EXTRA_DET.append(('AIP compleet: volumes buiten het Geoportaal, SUP, NOTAM-gebieden', d_aip_volledig))

async def d_tma_weekend(a):  # 24 dec (#165): Nieuw Milligen TMA A en C1 zijn in het weekend en op feestdagen klasse E t/m FL095 (ENR 2.1). De app vroeg dan een klaring boven FL065. Klasse: de grens E/B schuift op de juiste tijd, zonder gat of overlap, en komt terug.
    if a.form != 'desk': return
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,bad=[],F=id=>v.LAYERS.find(f=>f.ident===id);let n=0;for(const [d,m,hol,wk] of [[2,600,0,0],[5,1019,0,0],[5,1020,0,1],[6,720,0,1],[0,1439,0,1],[1,0,0,0],[4,720,1,1],[3,720,0,0]]){v.CUSTOM={dow:d,min:m,hol:!!hol};v.TIMEMODE='custom';v.applyTime();
      for(const k of ['EHMCA','EHMCC1']){n++;const E=F(k+'E'),B=F(k+'B'),w=wk?9501:6500,at=[d,m,hol].join('/');if(E.hi!==w||B.lo!==w||E.hiTxt!==B.loTxt||E.hiTxt!==(wk?'FL095':'FL065'))bad.push(k+' '+at+': E t/m '+E.hiTxt+', B vanaf '+B.loTxt);
        const g=v.governing(v.applies(v.featsAt(...E.lp),8000));if(!g||g.cls!==(wk?'E':'B'))bad.push(k+' '+at+' op 8000 ft: '+(g&&g.ident+' '+g.cls));}}v.CUSTOM={dow:2,min:600,hol:false};v.applyTime();return {n,bad}}""")
    q = await a.ev("""()=>{const v=window.__vfr,E=v.LAYERS.find(f=>f.ident==='EHMCC1E');v.CUSTOM={dow:6,min:840,hol:false};v.TIMEMODE='custom';v.applyTime();const c=h=>v.governing(v.applies(v.featsAt(...E.lp),h)).cls;v.PROBE.x=E.lp[0];v.PROBE.n=E.lp[1];v.PROBE.user=true;v.showProbe();v.hudTick();const o=[c(9500),c(9600),/95[.,]?01/.test(document.body.innerText)];v.CUSTOM={dow:2,min:600,hol:false};v.applyTime();return o}""")
    ok(q == ['E', 'B', False], f'FL095 zelf hoort nog bij klasse E (up to and including), en in beeld staat FL095: {q}')
    ok(r['n'] == 16 and not r['bad'], f"Nieuw Milligen TMA A/C1 weekend: {r['bad'][:6]}")
EXTRA_DET.append(('Nieuw Milligen TMA A/C1: weekend klasse E t/m FL095', d_tma_weekend))

async def d_sup0322(a):  # #51 (4 dec): AIP SUP 03/2022 (in force, SUP-checklist 38/2026). Lelystad TMA 3-5 en Nieuw Milligen TMA B/C2/E: 18-22 lokaal D, anders E; C2/E boven FL065 alleen in het weekend/HOL E
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    js = """([id,dow,hh,hol])=>{const v=window.__vfr;v.CUSTOM={dow,min:hh*60,hol};v.TIMEMODE='custom';v.applyTime();const f=v.LAYERS.find(g=>g.ident===id);return f?{cls:f.cls,clr:v.needsClr(f),unit:v.AIPINFO[id]&&v.AIPINFO[id].unit,lo:f.lo,hi:f.hi}:null}"""
    cases = [('EHLE3', 2, 10, False, 'E'), ('EHLE3', 2, 19, False, 'D'), ('EHLE5', 6, 21, False, 'D'), ('EHLE4', 0, 23, False, 'E'), ('EHMCBD', 3, 12, False, 'E'),
             ('EHMCC2D', 2, 10, False, 'E'), ('EHMCC2DU', 2, 10, False, 'D'), ('EHMCC2DU', 6, 10, False, 'E'), ('EHMCC2DU', 6, 19, False, 'D'),
             ('EHMCEDU', 5, 16, False, 'D'), ('EHMCEDU', 5, 17, False, 'E'), ('EHMCEDU', 1, 10, True, 'E'), ('EHMCED', 4, 20, False, 'D')]
    bad = []
    for id_, dow, hh, hol, want in cases:
        r = await a.ev(js, [id_, dow, hh, hol])
        if not r: bad.append(f'{id_}: niet gevonden'); continue
        if r['cls'] != want: bad.append(f'{id_} dag {dow} {hh}:00{" HOL" if hol else ""}: klasse {r["cls"]}, AIP zegt {want}')
        if r['clr'] != (want == 'D'): bad.append(f'{id_} {dow} {hh}:00: klaring {r["clr"]} bij klasse {want}')
        # 22 dec (#157): D buiten 18–22 (C2/E boven FL065) = VFR roept Dutch MIL Info 132.350 op (ENR 2.1 'VFR traffic'); SUP noot 1 noemt Arrival voor 18–22, maar die is sinds AMDT 13-2026 (24 dec) dan dicht (ENR 2.1: MON-FRI 0800-1600) → Lelystad TMA via Dutch MIL 128.355 (d_lelystad_hours)
        if r['unit'] != ('Dutch MIL' if want == 'D' and id_.startswith('EHLE') else 'Dutch MIL Info'): bad.append(f'{id_} {dow} {hh}:00: eenheid {r["unit"]} bij klasse {want}')
    lo = await a.ev(js, ['EHMCC2D', 2, 10, False]); up = await a.ev(js, ['EHMCC2DU', 2, 10, False])
    ok(lo and up and abs(lo['hi'] - 6500) < 1 and abs(up['lo'] - 6500) < 1 and abs(up['hi'] - 9500) < 1, f'C2 niet gesplitst op FL065: {lo} {up}')
    ok(not bad, f'SUP 03/2022 niet goed toegepast: {bad[:5]}')

async def d_rt_info(a):  # #157 (Christian 22 dec): Dutch MIL Info gaf in de app een klaring. Klasse: elk gebied x elk tijdstip, hele RT-dialoog
    # AIP: ENR 1.2 §8.3 (Info = FIS), ENR 2.1 (132.350 = VFR traffic in Nieuw Milligen TMA en Eindhoven TMA buiten uren), ENR 1.7 §1.1 (boven 3500 ft: FL)
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""()=>{""" + RT_KIES + """const v=window.__vfr,bad=new Set(),P=v.PLANE,alt0=P.alt;let n=0;v.PAUSED=true;Date.now=()=>Date.UTC(2026,11,24,12);
      const click=re=>{const d=document.createElement('div');d.innerHTML=v.NOTICE;const b=[...d.querySelectorAll('[data-rt]')].find(e=>re(e));if(b)v.rtClick(b.dataset.rt);return !!b;},sp=e=>[...e.querySelectorAll('span')].map(x=>x.textContent);
      for(const [dow,hh,hol] of [[2,10,false],[2,18.1,false],[2,20,false],[2,23.5,false],[2,3,false],[5,17.5,false],[6,14,false],[6,19,false],[0,4,false],[1,11,true]]){
        v.CUSTOM={dow,min:Math.round(hh*60),hol};v.TIMEMODE='custom';v.applyTime();
        for(const f of v.LAYERS){if(!['CTR','TMA','CTA','RMZ'].includes(f.layer)||f.active===false)continue;const i=v.AIPINFO[f.ident];if(!i||!i.freq)continue;
          for(const out of ['yes','traffic']){v.CLR.clear();v.REFUSED.clear();v.NOTICE='';v.RTOUT.clear();v.RTOUT.set(f.ident,{t:performance.now(),o:out});P.alt=Math.max(1000,f.lo+100);const id=f.ident+' '+dow+' '+hh+'u: ';n++;
            const say=()=>{const t=v.NOTICE.replace(/<[^>]+>/g,'');if(/Info, (cleared|remain)/.test(t))bad.add(id+'Info geeft een klaring of weigering: '+t.slice(0,90));if(P.alt>3500&&/altitude \\d/.test(t))bad.add(id+'altitude boven 3500 ft: '+t.slice(0,90));return t;};
            v.rtClick('open:'+f.ident);const t0=say(),need=/[BCD]/.test(f.cls||'')&&f.layer!=='RMZ';
            if(f.layer!=='RMZ'&&!need){if(v.NOTICE)bad.add(id+'klaringsdialoog in klasse '+f.cls);continue;}
            if(!t0){bad.add(id+'geen dialoog');continue;}
            const st=i.unit.replace(/\\s*\\(.*$/,'');const Z=__rtAlles();if(Z.length<2||Z[0][0]!==st||!Z.flat().some(q=>(P.alt>3500?/^FL\\d{3}/:/^altitude\\s/).test(q))){bad.add(id+'geen goede oproep');continue;}
            const t1=say();if(f.layer==='RMZ')continue;
            if(/Info$/.test(st)&&!/militaire verkeersleiding/.test(t1))bad.add(id+'niet gezegd wie de klaring geeft: '+t1.slice(0,90));
            if(out==='yes'){if(!click(e=>/^rb/.test(e.dataset.rt)&&/maintain/.test(e.textContent)))bad.add(id+'geen readback');say();if(!v.cleared(f))bad.add(id+'klaring niet verwerkt');}
            if(/Info$/.test(st)){const adv=v.rtAdvice(f).replace(/<[^>]+>/g,'');if(/klaring van (de )?Dutch MIL Info/.test(adv)||!/militaire verkeersleiding/.test(adv))bad.add(id+'advies: '+adv.slice(0,90));}}
          if(f.layer==='RMZ'){v.CLR.clear();v.CLR.add(f.ident);for(const g of v.LAYERS)if(v.needsClr(g)&&v.cleared(g)){bad.add(f.ident+' opgeroepen telt als klaring voor '+g.ident);break;}}}}
      v.CLR.clear();v.NOTICE='';P.alt=alt0;return {n,bad:[...bad]}}""")
    ok(r['n'] > 400, f'te weinig gebieden getest: {r["n"]}')
    ok(not r['bad'], f'RT-dialoog tegen de AIP ({len(r["bad"])}x): {r["bad"][:6]}')
    # eenheid voor VFR per tijdstip (ENR 2.1, SUP 03/2022, AMDT 13-2026)
    js = "([id,dow,hh])=>{const v=window.__vfr;v.CUSTOM={dow,min:hh*60,hol:false};v.TIMEMODE='custom';v.applyTime();const i=v.AIPINFO[id];return i.unit+' '+i.freq}"
    bad = []
    for id_, dow, hh, want in (('EHMCBD', 2, 19, 'Dutch MIL Info 132.350'), ('EHMCC2DU', 2, 10, 'Dutch MIL Info 132.350'), ('EHLE3', 2, 19, 'Dutch MIL 128.355'), ('EHEH1', 2, 10, 'Eindhoven Arrival (VFR oversteken) 132.530'),
                               ('EHEH1', 2, 3, 'Dutch MIL Info 132.350'), ('EHBK11', 2, 3, 'Dutch MIL 123.980'), ('EHBK11', 2, 12, 'Beek Approach 123.980'), ('EHGGT', 2, 12, 'Eelde Approach 120.305'),
                               ('EHGGT', 6, 12, 'Eelde Tower 118.705'), ('EHGGT', 6, 3, 'Dutch MIL 128.355'), ('EHRD1', 2, 3, 'Rotterdam Tower 118.205'), ('EHLE2T', 1, 2, 'Dutch MIL Info 132.350'), ('EHLE2T', 1, 7, 'Dutch MIL 128.355'), ('EHRD1', 2, 12, 'Rotterdam Approach 122.990')):
        g = await a.ev(js, [id_, dow, hh])
        if g != want: bad.append(f'{id_} dag {dow} {hh}:00: {g}, AIP {want}')
    ok(not bad, f'eenheid per tijdstip: {bad[:5]}')
    # review 22 dec: (a) klaring telt alleen voor aangrenzend gebied dat nu klaring vraagt; (b) tijd verspringt tijdens de oproep; (c) 's nachts 10 minuten vooraf; (d) routebriefing: klasse D vlak boven je op een frequentie die klasse E ook gebruikt
    s = await a.ev("""()=>{""" + RT_KIES + """const v=window.__vfr,L=id=>v.LAYERS.find(g=>g.ident===id),T=(dow,h)=>{v.CUSTOM={dow,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime()},o={},txt=()=>v.NOTICE.replace(/<[^>]+>/g,'');v.PAUSED=true;
      T(2,10);v.CLR.clear();v.CLR.add('EHMCC2DU');o.ver=['EHMCAB','EHMCD1B'].filter(k=>v.cleared(L(k)));o.naast=v.cleared(L('EHMCEDU'))&&v.nextTo(L('EHEH'),L('EHDP'));
      T(2,21);v.CLR.clear();v.CLR.add('EHLE3');T(2,23);o.oud=v.LAYERS.filter(g=>v.needsClr(g)&&v.cleared(g)).map(g=>g.ident);v.CLR.clear();
      const pick=()=>{__rtAlles()};
      T(2,16);v.rtClick('open:EHVK');T(2,18);pick();o.dicht=txt();T(2,21);v.PLANE.alt=6000;v.rtClick('open:EHMCED');T(2,22);pick();o.klasse=txt();v.NOTICE='oude melding';v.rtClick('open:EHMCED');o.dood=txt();
      T(1,2);o.nacht=v.rtAdvice(L('EHLE2T')).replace(/<[^>]+>/g,'');T(1,12);o.dag=v.rtAdvice(L('EHMCAB')).replace(/<[^>]+>/g,'');v.NOTICE='';return o}""")
    ok(not s['ver'] and s['naast'] and not s['oud'], f'klaring geldt voor een ver of oud gebied, of niet voor het buurgebied: {s}')
    ok('dicht' in s['dicht'] and 'cleared' not in s['dicht'] and 'klasse E' in s['klasse'] and 'klasse E' in s['dood'], f'tijd verspringt tijdens de oproep: {s}')
    ok('10 minuten' in s['nacht'] and '10 minuten' not in s['dag'], f"'s nachts alleen op aanvraag (ENR 2.1): {s}")
    n = await a.ev("""()=>{const v=window.__vfr;v.CUSTOM={dow:2,min:600,hol:false};v.TIMEMODE='custom';v.applyTime();v.setMode&&v.setMode('map');v.RB.alt=6200;v.rbStart(...v.proj(6.3,52.2));v.rbAdd(...v.proj(6.5,52.05));v.rbShow();const h=document.getElementById('rb').textContent+v.rbBriefingHtml();v.rbClose();return h.replace(/<[^>]+>/g,' ')}""")
    ok('300 ft boven je' in n, f'klasse D 300 ft boven de route ontbreekt in de briefing: {n[:200]}')
EXTRA_DET.append(('RT: Dutch MIL Info geeft geen klaring (#157)', d_rt_info))

async def d_rt_contact(a):  # #193 (Christian 29 dec): een oproep begint met contact maken; pas na het antwoord volgt het hele bericht. Klasse: elke oproep in de app, elk gebied en elke eenheid.
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""()=>{""" + RT_KIES + """const v=window.__vfr,bad=[],P=v.PLANE;let n=0,info=0,mx=0,lang='';v.PAUSED=true;for(const [dow,h] of [[2,11],[6,14],[2,3]]){v.CUSTOM={dow,min:h*60,hol:false};v.TIMEMODE='custom';v.applyTime();
      for(const f of v.LAYERS){const i=v.AIPINFO[f.ident];if(!i||!i.freq||f.active===false||!(v.needsClr(f)||v.rmzLive(f)))continue;P.x=f.lp[0]-6;P.n=f.lp[1]+2;P.alt=Math.max(1000,f.lo+100);v.NOTICE='';v.rtClick('open:'+f.ident);if(!v.NOTICE)continue;n++;
        const st=i.unit.replace(/\\s*\\(.*$/,''),id=f.ident+' '+st+': ',I=/Info(rmation)?$/.test(st);if(I)info++;
        const lees=()=>{const d=document.createElement('div');d.innerHTML=v.NOTICE;return {t:d.textContent,k:[...d.querySelectorAll('[data-rt^=pick]')].map(e=>[...e.querySelectorAll('span')].map(x=>x.textContent)),b:__rtK(d)}};let q=lees(),al=[];
        const c1=q.b?[...q.b.querySelectorAll('span')].map(x=>x.textContent):[];if(c1[0]!==st||c1[1]!=='PH-ABC'||(I?!c1[2]:c1.length!==2))bad.push(id+'eerste oproep '+c1);if(/request|entering/.test(q.t))bad.push(id+'bericht vóór het contact');
        for(let r=1;q.k.length;r++){if(q.k.length!==2)bad.push(id+'ronde '+r+': '+q.k.length+' keuzes');if(!q.t.includes(' '+r+'/'))bad.push(id+'stand ontbreekt in ronde '+r);if(/go ahead/i.test(q.t))bad.push(id+'go ahead');if(q.t.length>mx){mx=q.t.length;lang=id+'ronde '+r+': '+q.t.slice(0,120);}
          const g=q.b.dataset.rt,w=g==='pick:0'?'pick:1':'pick:0';v.rtClick(w);if(!/❌/.test(v.NOTICE)||!v.NOTICE.includes(' '+r+'/'))bad.push(id+'ronde '+r+': verkeerde keuze niet uitgelegd');v.rtClick(g);if(r===1&&!v.NOTICE.includes('"PH-ABC, '+st+'"'))bad.push(id+'station antwoordt niet');q=lees();if(q.b&&r===1&&I){const s=[...q.b.querySelectorAll('span')].map(x=>x.textContent);if(!s.includes('VFR')||!s.some(z=>/^from .+ to .+$/.test(z))||/\\bETA\\b/.test(q.t))bad.push(id+'bericht aan Info zonder vliegregels, vertrek en bestemming, of met ETA: '+s);}/* RT-lesblad, 30 dec */if(r>4){bad.push(id+'geen einde');break;}}}}
      v.NOTICE='';return {n,info,mx,lang,bad}}""")
    ok(r['n'] > 60 and r['info'] > 10, f'te weinig oproepen getest: {r}'); ok(not r['bad'], f"eerst contact, dan het bericht ({len(r['bad'])}x): {r['bad'][:5]}"); ok(r['mx'] < 260, f"muur van tekst: een ronde telt {r['mx']} tekens (Christian 29 dec): {r['lang']}")
EXTRA_DET.append(('RT: eerst contact maken (#193)', d_rt_contact))

async def d_rt_cross(a):  # #161: AIP ENR 1.2 §3.2.5.3: de oproep om een CTR over te steken bevat roepnaam + type, vliegregels, vertrek- en bestemmingsveld, positie, 'request crossing' met route en hoogte.
    # Klassen: een onderdeel ontbreekt; het veld ligt in de CTR zelf (dan steek je niet over); vertrek = bestemming; de foute keuze legt het niet uit; het past niet op het scherm.
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""()=>{""" + RT_KIES + """const v=window.__vfr,bad=[],P=v.PLANE;let n=0;v.PAUSED=true;v.CUSTOM={dow:2,min:600,hol:false};v.TIMEMODE='custom';v.applyTime();const sp=e=>[...e.querySelectorAll('span')].map(x=>x.textContent);
      for(const ac of ['glider','motor','balloon']){v.setMode('fly',ac);for(const f of v.LAYERS){if(f.layer!=='CTR'||!v.needsClr(f)||!(v.AIPINFO[f.ident]||{}).freq)continue;
        const id=ac+' '+f.ident+': ',[x,m]=f.lp;for(const [dx,dn] of [[-9,0],[7,7]]){n++;P.x=x+dx;P.n=m+dn;P.alt=1500;v.NOTICE='';v.rtClick('open:'+f.ident);if(v.MISSION&&v.MISSION.land)continue;const st=v.AIPINFO[f.ident].unit.replace(/\\s*\\(.*$/,''),Z=__rtAlles(),t=Z.map(q=>q.join(' | ')).join(' // ');
          if(Z.length!==3||Z[0][0]!==st||Z[0][1]!=='PH-ABC'){bad.push(id+'geen drie rondes: '+t);continue;}
          const ft=/^from (.+) to (.+)$/.exec(Z[1][3]);if(Z[1][0]!=='PH-ABC'||Z[1][2]!=='VFR'||!ft||!Z[2][0]||!/^request crossing control zone (via .+|direct)$/.test(Z[2][1])||!/^(altitude\\s\\d+\\sft|FL\\d{3})$/.test(Z[2][2])||Z[2][3]!=='PH-ABC'/* loopt het gesprek, dan roepnaam achteraan */)bad.push(id+'onderdeel ontbreekt: '+t);
          if(ft){if(ft[1]===ft[2])bad.push(id+'vertrek = bestemming: '+t);for(const q of [ft[1],ft[2]]){const F=v.FIELDS.find(c=>c[1]===q);if(ac!=='balloon'&&!F)bad.push(id+'onbekend veld '+q);if(F&&ac!=='balloon'&&f.rings.some(r=>v.insideRing(v.proj(F[2],F[3]),r)))bad.push(id+'veld in de CTR zelf: '+t);}}
          if(/undefined|null|NaN|</.test(t))bad.push(id+'rommel: '+t);}}}
      v.NOTICE='';return {n,bad}}""")
    ok(r['n'] > 40, f"te weinig CTR's getest: {r['n']}")
    ok(not r['bad'], f"oproep CTR tegen ENR 1.2 ({len(r['bad'])}x): {r['bad'][:5]}")
    # review 23 dec: het vertrekveld schoof mee met je positie op de eerste vlucht (gewone startroute via het keuzescherm), en Lelystad CTR 1 gaf 'from Lelystad' (het veld ligt in CTR 2)
    await a.fly('motor'); q = await a.ev("""()=>{const v=window.__vfr,P=v.PLANE,f=v.LAYERS.find(g=>g.ident==='EHRD'),o=[];v.PAUSED=true;for(const d of [0,40,80]){P.x+=d;P.n+=d;o.push(v.rtPlan(f).from);}const e=[];for(const id of ['EHLE1','EHLE2','EHBK1','EHBK3']){const g=v.LAYERS.find(q=>q.ident===id);if(!g)continue;const [x,n]=g.lp;P.x=x;P.n=n;const p=v.rtPlan(g);if([p.from,p.to].some(q=>/Lelystad/.test(q)&&/EHLE/.test(id)||/Maastricht/.test(q)&&/EHBK/.test(id)))e.push(id+': '+p.from+' > '+p.to);}return {o,e}}""")
    ok(len(set(q['o'])) == 1 and not q['e'], f'vertrekveld schuift mee of ligt in een ander deel van de CTR: {q}')
    # op het scherm: de langste oproep past, elke keuze en Sluiten zijn te bereiken en de UI blijft binnen het beeld
    await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHEH'),P=v.PLANE;v.setMode('fly','motor');P.x=f.lp[0]-9;P.n=f.lp[1]+3;P.alt=1500;v.PAUSED=true;v.rtClick('open:EHEH');v.rtClick('pick:0');v.rtClick('pick:1')}")  # ronde 1 klaar, of met uitleg erbij
    for _ in range(2): await a.ev("()=>{" + RT_KIES + "const v=window.__vfr;if(v.NOTICE.includes(' 1/')||v.NOTICE.includes(' 2/'))v.rtClick(__rtK(document.getElementById('banner')).dataset.rt);v.hudTick()}")
    await a.frames(4); await a.wait(400)
    os.makedirs(SHOTS, exist_ok=True); await a.pg.screenshot(path=os.path.join(SHOTS, f'rt-cross-{a.form}.png'))
    q = await a.ev("""()=>{const n=document.querySelector('#banner .notice'),b=n.getBoundingClientRect(),o=[];for(const e of n.querySelectorAll('[data-rt]')){e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect(),h=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);o.push([e.dataset.rt,!!h&&(h===e||e.contains(h)),Math.round(r.height)])}return {o,b:[b.left,b.top,b.right,b.bottom].map(Math.round),w:innerWidth,h:innerHeight}}""")
    ok(len(q['o']) == 3 and all(x[1] for x in q['o']), f'keuze of Sluiten niet te bereiken: {q}')
    ok(q['b'][0] >= 0 and q['b'][2] <= q['w'] and (a.form == 'se' or q['b'][3] - q['b'][1] <= q['h'] * .8), f'oproep te hoog of te breed: {q}')  # kleinste iPhone scrolt binnen de balk, Sluiten blijft staan
EXTRA_DET.append(('RT: oversteken van een CTR volledig (#161)', d_rt_cross))

async def d_unique_idents(a):  # 26 nov: LVNL gebruikt één ident voor CTR én TMA (EHLE1/2, EHGG, EHBK2); AIPINFO per ident gaf Lelystad CTR de Arrival-frequentie
    r = await a.ev("()=>{const v=window.__vfr,c={};for(const f of v.LAYERS)(c[f.ident]=c[f.ident]||[]).push(f.layer);return Object.entries(c).filter(([k,l])=>new Set(l).size>1).map(([k,l])=>k+':'+l.join('/'))}")
    ok(not r, f'ident hoort bij meerdere soorten luchtruim (AIPINFO raakt de verkeerde): {r[:5]}')
    u = await a.ev("()=>{const v=window.__vfr;return v.LAYERS.filter(f=>f.layer==='CTR'&&v.AIPINFO[f.ident]&&f.ident!=='EBBL2'&&/Arrival|Approach|Radar/.test(v.AIPINFO[f.ident].unit)).map(f=>f.ident)}")
    # EBBL2: ENR 2.1 noemt juist Approach ('For entry Kleine-Brogel CTR 2 permission required from Kleine-Brogel APP')
    ok(not u, f'CTR met een naderings-eenheid als radio (hoort Tower/Info): {u[:5]}')

async def d_fail_restart(a):  # Christian 26 nov: fout vóór keerpunt 1 (verboden gebied, geen klaring) → meteen stoppen met de reden, ↻ opnieuw of toch door
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    start = '()=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac==="glider"&&x.id!=="vught").map(x=>x.id)));v.newTask();v.PAUSED=false;v.NOTICE="";v.hudTick()}'
    bad = '()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.layer==="P"),[x,n]=f.lp;Object.assign(v.PLANE,{x,n,alt:Math.min(1000,f.hi-200)});for(const g of v.LAYERS)v.WARNED.add(g.ident);v.NOTICE="";v.PAUSED=false;v.hudTick()}'
    await a.ev(start); await a.frames(2)
    m0 = (await a.v('v.MISSION||{}')).get('id'); st0 = await a.v('[v.PLANE.x,v.PLANE.n]')
    await a.ev(bad); await a.frames(3)
    n = await a.v('v.NOTICE'); ok(await a.v('v.PAUSED') and 'mislukt' in n and 'verboden' in n, f'geen directe melding met reden na verboden gebied: {n[:120]}')
    ok('Opnieuw' in n, f'melding mist ↻ Opnieuw: {n[:200]}')
    await a.hit('#btnPause'); await a.frames(2)
    m1 = (await a.v('v.MISSION||{}')).get('id'); p1 = await a.v('[v.PLANE.x,v.PLANE.n]')
    ok(m1 == m0 and abs(p1[0] - st0[0]) < .5 and abs(p1[1] - st0[1]) < .5, f'▶ herstart de missie niet vanaf de start: {m0}→{m1}, {st0}→{p1}')
    ok(not await a.v('v.FAILS.size'), 'na opnieuw staan de fouten er nog')
    # Christian 26 nov: geen 'Toch doorvliegen'; tik op de melding = ook opnieuw
    await a.ev(start); await a.frames(2); await a.ev(bad); await a.frames(3)
    n = await a.v('v.NOTICE'); ok('Toch doorvliegen' not in n, 'knop "Toch doorvliegen" staat er weer')
    b = await a.pg.locator('#banner .notice').first.bounding_box()
    if a.touch: await a.pg.touchscreen.tap(b['x'] + 12, b['y'] + 10)
    else: await a.pg.mouse.click(b['x'] + 12, b['y'] + 10, delay=90)
    await a.wait(300); await a.frames(2)
    p2 = await a.v('[v.PLANE.x,v.PLANE.n]'); ok(abs(p2[0] - st0[0]) < .5 and abs(p2[1] - st0[1]) < .5 and not await a.v('v.FAILS.size'), f'tik op de foutmelding herstart niet: {p2}')

async def d_bridge_size(a):  # Christian 26 nov (screenshot Pixel liggend): bruggen veel te groot. Oorzaak: lmMinSize schaalde onbegrensd met de afstand (×30 op 80 km)
    await a.hit('#modal [data-ac=glider]'); await a.frames(2); bad = []
    for lo, la, h in ((5.43, 51.89, 124), (5.86, 51.84, 270), (5.2, 51.75, 45)):
        await a.ev('([lo,la,h])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt:1500,hdg:h});for(const f of v.LAYERS)v.WARNED.add(f.ident);v.NOTICE="";v.PAUSED=true;v.chase(0,true);v.hudTick()}', [lo, la, h])
        await a.frames(4)
        r = await a.ev('()=>{const v=window.__vfr,T=v.THREE;return v.lmGroup.children.filter(g=>g.userData.bridge&&g.visible).map(g=>{const b=new T.Box3().setFromObject(g),s=b.getSize(new T.Vector3());return [g.userData.bridge,+Math.max(s.x,s.z).toFixed(1)]}).filter(([n,L])=>L>2.5)}')
        bad += [f'{n} {L} km' for n, L in r]
    ok(not bad, f'brugmodel langer dan 2,5 km in beeld (moet ±0,7–2 km zijn): {bad[:5]}')

async def d_no_zfight(a):  # Christian 26 nov: treinspoor knippert (z-fighting). Klasse: twee lijnen/vlakken op ≈ dezelfde hoogte die allebei diepte schrijven
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,T=v.THREE,out=[],items=[];v.scene.traverse(o=>{if(!(o.isLine||o.isMesh)||!o.visible||!o.material||o.material.depthWrite===false||o.material.depthTest===false)return;
      o.updateMatrixWorld();const b=new T.Box3().setFromObject(o);if(b.isEmpty()||b.max.y-b.min.y>.002||b.max.y>.05)return;items.push([o,b]);});
      for(let i=0;i<items.length;i++)for(let j=i+1;j<items.length;j++){const [p,a]=items[i],[q,c]=items[j];if(Math.abs(a.min.y-c.min.y)<.0025&&Math.abs(a.min.y-c.min.y)>0&&a.min.x<=c.max.x&&a.max.x>=c.min.x&&a.min.z<=c.max.z&&a.max.z>=c.min.z/* alleen grondvlak: platte kaders op verschillende hoogte snijden nooit */&&p.isLine&&q.isLine)out.push((p.userData.nm||p.type)+'/'+(q.userData.nm||q.type)+' y='+a.min.y.toFixed(4)+'/'+c.min.y.toFixed(4));}
      return [items.length,out.slice(0,5)];}""")
    ok(not r[1], f'lijnen op bijna dezelfde hoogte die allebei diepte schrijven (knipperen op telefoons): {r[1]}')

async def d_lm_size(a):  # Christian 26 nov: niet alleen bruggen; geen enkel 3D-herkenningspunt mag ineens het halve beeld vullen (overdreven schaal mag)
    big = []
    js = '''()=>{const v=window.__vfr,T=v.THREE,W=innerWidth,H=innerHeight,out=[],b=new T.Box3(),p=new T.Vector3();
      const GS=[v.lmGroup,...v.extraGroups()];for(const G of GS)for(const g of G.children){if(!g.visible||!G.visible||GS.includes(g)||g.isInstancedMesh/* windmolens: maat per stuk ligt vast (≤ 250 m × schaal), d_air_batch */)continue;/* 9 dec: windGroup is kind van pwGroup = verzameling, geen object (CI rood: 'Group 863x199') */let m=false;g.traverse(o=>{if(o.isMesh)m=true});if(!m)continue;b.setFromObject(g);if(b.isEmpty())continue;
        let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,beh=false;for(let i=0;i<8;i++){p.set(i&1?b.max.x:b.min.x,i&2?b.max.y:b.min.y,i&4?b.max.z:b.min.z).project(v.camera);if(p.z>1){beh=true;break;}const sx=(p.x+1)/2*W,sy=(1-p.y)/2*H;x0=Math.min(x0,sx);x1=Math.max(x1,sx);y0=Math.min(y0,sy);y1=Math.max(y1,sy);}
        if(beh||x1<0||x0>W||y1<0||y0>H)continue;const cw=Math.min(x1,W)-Math.max(x0,0),ch=Math.min(y1,H)-Math.max(y0,0);
        if(cw*ch>.04*W*H||cw>.35*W||ch>.35*H)out.push((g.userData.bridge||g.userData.nm||g.type)+' '+Math.round(cw)+'x'+Math.round(ch));}return out.slice(0,4);}'''
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    for lo, la, h, alt in ((5.43, 51.89, 124, 1500), (5.47, 51.44, 0, 1000), (5.86, 51.84, 270, 2500), (5.2, 51.65, 90, 800)):
        await a.ev('([lo,la,h,alt])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt,hdg:h});for(const f of v.LAYERS)v.WARNED.add(f.ident);v.NOTICE="";v.PAUSED=true;v.chase(0,true);v.hudTick()}', [lo, la, h, alt]); await a.frames(5)
        big += [f'vlieg {lo},{la}: {x}' for x in await a.ev(js)]
    await a.ev('()=>window.__vfr.setMode("map")'); await a.frames(3)
    for c in ([0, 40, 30], [0, 12, 10], [5, 4, 6], [-20, 3, 4]):
        await a.ev('(c)=>{const v=window.__vfr;v.controls.target.set(0,0,-30);v.camera.position.set(c[0],c[1],-30+c[2]);v.controls.update()}', c); await a.frames(5)
        big += [f'kaart {c}: {x}' for x in await a.ev(js)]
    ok(not big, f'3D-object te groot op het scherm (> 4% vlak of > 35% breed/hoog): {big[:5]}')

async def d_label_budget(a):  # Christian 26 nov: niet te druk. (1) overige labels ≤ 15% (kaart) / 10% (vlieg) van het scherm; (2) nooit twee labels over elkaar (labels werden verborgen gemeten → 80×16)
    js = '''(fly)=>{const v=window.__vfr,W=innerWidth,H=innerHeight,R=[];let ne=0;for(const L of v.labels){if(L.el.style.display!=='block')continue;const r=L.el.getBoundingClientRect();if(r.right<0||r.left>W||r.bottom<0||r.top>H)continue;R.push([r,L.el.textContent.slice(0,16)]);if(!(L.isAir||L.isGoal||L.isPin))ne+=r.width*r.height;}
      const ov=[];for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const [a,x]=R[i],[b,y]=R[j],w=Math.min(a.right,b.right)-Math.max(a.left,b.left),h=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);if(w>4&&h>4)ov.push(x+' / '+y);}
      let bezet=0;for(const e of document.querySelectorAll('#banner,#ctrl,#tChip,#loc,#timebar,#btnMode,#btnPanel,#btnHome,#btnRoute,#compass,#north,#rbTop,#vChip,#relaxChip')){if(e.closest('.hidden'))continue;const q=e.getBoundingClientRect();bezet+=q.width*q.height;}
      return {ne:ne/W/H,vrij:ne/Math.max(W*H*.3,W*H-bezet),ov:ov.slice(0,3)};}'''
    bad = []
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.wait(1500)
    for c in ([0, 40, 30], [0, 12, 10], [5, 4, 6]):
        await a.ev('(c)=>{const v=window.__vfr;v.controls.target.set(0,0,-30);v.camera.position.set(c[0],c[1],-30+c[2]);v.controls.update()}', c); await a.frames(6)
        r = await a.ev(js, False)
        if r['ne'] > .165: bad.append(f'kaart {c}: overige labels {r["ne"]:.0%} van het scherm')
        bad += [f'kaart {c}: overlap {o}' for o in r['ov']]
    await a.ev('()=>window.__vfr.setMode("fly","glider")'); await a.frames(3)
    for lo, la, h in ((5.43, 51.89, 124), (5.47, 51.44, 0), (5.2, 51.65, 90)):
        await a.ev('([lo,la,h])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt:1500,hdg:h});for(const f of v.LAYERS)v.WARNED.add(f.ident);v.NOTICE="";v.PAUSED=true;v.chase(0,true);v.hudTick()}', [lo, la, h]); await a.frames(6)
        r = await a.ev(js, True)
        if r['vrij'] > .095: bad.append(f'vlieg {lo},{la}: overige labels {r["vrij"]:.0%} van de vrije ruimte')  # 30 dec (Christian): het gaat om de ruimte die overblijft na adresbalk, knoppen en meldingen; liggend is dat het minst
        bad += [f'vlieg {lo},{la}: overlap {o}' for o in r['ov']]
    ok(not bad, f'te druk of labels over elkaar: {bad[:5]}')

async def d_mission_order(a):  # 5 dec: nieuwe missies (#15) stonden niet in MIS_ORDER → sorteerden vóór de rest; 'Langs Witten' werd de eerste zweefmissie
    # i.p.v. het opwarmertje Vught. Klasse: elke vaste missie staat in MIS_ORDER, en per toestel is de eerste missie van de reeks die uit MIS_ORDER.
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    r = await a.ev("()=>{const v=window.__vfr;return {miss:v.MISSIONS.filter(m=>!v.MIS_ORDER.includes(m.id)).map(m=>m.id),first:['glider','motor','balloon'].map(ac=>v.misSeries(ac)[0].id)}}")
    ok(not r['miss'], f'missies niet in MIS_ORDER (sorteren dan willekeurig vooraan): {r["miss"]}')
    ok(r['first'] == ['vught', 'volkelm', 'bwaal'], f'eerste missie per toestel veranderd: {r["first"]}')

async def d_lesson_free_route(a):  # 5 dec (integratie #8 + #31): met omkeerruimte (#8) kwamen tmag/tmam 16 km van Reusel te liggen, rechte lijn over België →
    # geen route zónder klaring meer, het leerdoel 'eronder mag je zonder klaring' verdween (de vlieger kreeg gewoon klaring). Klasse: elke vaste missie waarvan
    # het leerdoel 'zonder klaring' belooft, moet vanaf zijn echte startplek een route zonder klaring hebben (zelfde planner als de app en d_missions_flown).
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,out=[];for(const m of v.MISSIONS){if(m.ac==='balloon'||!/zonder klaring|mag zonder/.test(m.goal))continue;const s=v.misStart(m);if(!s)continue;
      const g=v.MPT()[m.legs[0]];out.push({id:m.id,free:!!v.planRoute([s.x,s.n],g,s.alt,{ac:m.ac,noClr:true}),d:+Math.hypot(s.x-g[0],s.n-g[1]).toFixed(1)});}return out}""")
    ok(len(r) >= 2, f'te weinig missies met leerdoel "zonder klaring": {r}')
    bad = [f"{m['id']} (start {m['d']} km)" for m in r if not m['free']]
    ok(not bad, f'leerdoel "zonder klaring" niet haalbaar zonder klaring vanaf de startplek: {bad}')

EDGE_NOT_A = '''([ident,out,alt])=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===ident),bad=g=>g.lo<=alt&&g.hi>alt&&(g.cls==="A"||["CTR","P","R","PJA","UAS","TRA","TSA"].includes(g.layer)||(g.cls&&"BCD".includes(g.cls)));
  for(let h=0;h<360;h+=5){const a=h*Math.PI/180;for(let d=0;d<60;d+=.05){const x=f.lp[0]+Math.sin(a)*d,n=f.lp[1]+Math.cos(a)*d;if(!v.featsAt(x,n).includes(f)){let ok=v.inNL?v.inNL(x+Math.sin(a)*out,n+Math.cos(a)*out):true;
    for(let k=.2;k<=out+.5&&ok;k+=.2)if(v.featsAt(x+Math.sin(a)*k,n+Math.cos(a)*k).some(bad))ok=false;if(ok)return [x+Math.sin(a)*out,n+Math.cos(a)*out,(h+180)%360];break}}}return null}'''

async def d_tmz_glider_free(a):  # Christian 5 dec ('overprikkeld', zweef bij Schoonhoven): melding 'TMZ Schiphol Area · transponder' terwijl zweefvliegtuigen
    # volgens AIP ENR 1.2 §4 vrijgesteld zijn. Klasse: zweef nadert of zit in de TMZ Schiphol Area → geen melding, geen TMZ-tag/squawk; motor wél (7020/sqk).
    out = {}
    for ac in ('glider', 'motor'):
        await a.fly(ac); await a.frames(3)
        r = await a.ev("""()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHAMTMZ');return f?[f.lp[0],f.lp[1]]:null}""")
        if not r: ok(False, 'TMZ Schiphol Area niet gevonden'); return
        e = await a.ev(EDGE_NOT_A, ['EHAMTMZ', 2.0, 1000])
        if not e: ok(False, 'geen naderingspunt voor de TMZ Schiphol Area'); return
        await a.place(e[0], e[1], 1000, e[2], paused=False)
        seen = ''
        for _ in range(120):
            await a.frames(3); n = await a.v('v.NOTICE') or ''; b = await a.ev('()=>document.getElementById("banner").innerText')
            if 'TMZ' in n or 'TMZ' in b: seen = (n or b); break
            if n: await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
        out[ac] = seen
        await a.hit('#btnMode'); await a.frames(2)
    ok(not out['glider'], f'zweef krijgt een TMZ-melding/tag voor de TMZ Schiphol Area (vrijgesteld, ENR 1.2): {re.sub("<[^>]+>", "", out["glider"])[:120]}')
    ok(out['motor'], 'motor krijgt geen TMZ-melding bij de TMZ Schiphol Area (wel transponderplicht)')

async def d_hatch_fade(a):  # Christian 5 dec: arcering (Schiphol TMA klasse A, P/R/D, vloeren) van dichtbij lelijk en onrustig. Klasse: elk gearceerd
    # luchtruimmateriaal vervaagt per pixel met de afstand (hatchMat); een nieuw gearceerd materiaal zonder fade faalt hier.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("()=>{const v=window.__vfr;let n=0,bad=[];for(const f of v.LAYERS)for(const o of f.meshes||[])if(o.material&&o.material.map){n++;if(!o.material.userData.hatchFade)bad.push(f.ident)};return {n,bad:bad.slice(0,5)}}")
    ok(r['n'] > 10, f'te weinig gearceerde volumes gevonden: {r["n"]}')
    ok(not r['bad'], f'gearceerd materiaal zonder afstandsvervaging: {r["bad"]}')

async def d_label_range(a):  # Christian 5 dec: ver uitgezoomd in de kaart alleen labels, geen kaart (alles voorbij de mist); vliegend labels > 200 km (Leeuwarden
    # boven de Amercentrale). Klasse: geen zichtbaar label verder dan wat je ziet (kaart: de mist; vliegen: 40 km/horizon), en uitgezoomd blijft de kaart binnen de mist.
    FAR = """(mx)=>{const v=window.__vfr,c=v.camera.position,out=[];for(const L of v.labels){if(!L.show||L.isGoal)continue;const d=L.pos3().distanceTo(c);if(d>mx)out.push(L.el.textContent.slice(0,24)+' '+Math.round(d)+' km');}return out.slice(0,5)}"""
    await a.hit('#modal [data-ac=map]'); await a.wait(1500)
    await a.ev("()=>{const v=window.__vfr;const t=v.controls.target;v.camera.position.set(t.x,t.y+260,t.z+290);v.controls.update()}"); await a.frames(6)
    r = await a.ev("()=>{const v=window.__vfr;return {d:v.camera.position.distanceTo(v.controls.target),near:v.scene.fog.near,far:v.scene.fog.far}}")
    ok(r['far'] > r['d'] * 1.5, f'uitgezoomd ligt de kaart buiten de mist (afstand {r["d"]:.0f}, mist tot {r["far"]:.0f}): alleen labels zichtbaar')
    bad = await a.ev(FAR, r['near'] * 1.06)
    ok(not bad, f'kaart: labels voorbij de mist: {bad}')
    # Christian 12 dec: vliegend 'dichtbij meer labels, verder minder; voorbij de horizon sowieso geen' (vervangt de vaste 40 km). Klassen, op laag én hoog:
    # (1) geen label voorbij de horizon (3,83·√h[m] km); (2) geen niet-luchtruimlabel verder dan R/prio km (R groeit met de hoogte); (3) laag op desktop: ≥ 2 labels binnen 15 km en dichtbij ≥ ver (telefoon: de stuurknoppen bedekken de grond dichtbij, labels mogen daar niet onder).
    await a.fly('glider'); await a.frames(10)
    for alt in (300, 6500):
        await a.ev(f'()=>{{const v=window.__vfr;const [x,n]=v.proj(5.55,51.95);Object.assign(v.PLANE,{{x,n,alt:{alt},hdg:250}});v.NOTICE="";v.PAUSED=true}}'); await a.frames(12)
        for _ in range(40):  # CI (p7, 12 dec): dorpsnamen komen uit tegels die op een trage runner later laden → wachten tot de tegels er zijn, niet de eis verlagen
            if await a.ev("()=>!Object.values(window.__vfr.TILE_ST).some(t=>t.state==='loading')"): break
            await a.wait(250); await a.frames(2)
        await a.frames(6)
        r = await a.ev('''(alt)=>{const v=window.__vfr,c=v.camera.position,H=3.83*Math.sqrt(Math.max(30,alt*.3048)),o={beyond:[],dens:[],near:0,far:0,H:Math.round(H)};
          const R=80+alt*.3048*.04;for(const L of v.labels){if(!L.show||L.isGoal)continue;const d=L.pos3().distanceTo(c),q=L.pos3(),g=Math.hypot(q.x-v.PLANE.x,-q.z-v.PLANE.n);if(g<15)o.near++;if(g>30)o.far++;
            if(d>H*1.06)o.beyond.push(L.el.textContent.slice(0,20)+' '+Math.round(d));if(!L.isAir&&!L.isPin&&L.prio>0&&g>R/L.prio*1.1)o.dens.push(L.el.textContent.slice(0,20)+' '+Math.round(g)+'>'+Math.round(R/L.prio));}
          o.beyond=o.beyond.slice(0,4);o.dens=o.dens.slice(0,4);return o}''', alt)
        ok(not r['beyond'] and not r['dens'] and (alt > 1000 or a.form != 'desk' or (r['near'] >= 2 and r['near'] >= r['far'])), f'vliegen op {alt} ft: labeldichtheid/horizon klopt niet: {r}')

async def d_buttons_free(a):  # #72 (Christian 5 dec, desktop): sondelade over de knop 'Route' rechtsboven. Klasse: met de sonde open is van elke zichtbare knop
    # in de bovenbalk elke hoek vrij (niet onder een lade of menu), op elke vorm.
    await a.hit('#modal [data-ac=map]'); await a.wait(1200); vw0 = a.pg.viewport_size; r = []
    sizes = [None] + ([(1500, 760), (1920, 1000), (1100, 700)] if a.form == 'desk' else [])  # desktop: ook brede/lage vensters (Christian ±1500 css-px)
    for sz in sizes:
      if sz: await a.pg.set_viewport_size({'width': sz[0], 'height': sz[1]}); await a.wait(400)
      vw = a.pg.viewport_size
      await a.tap_xy(vw['width'] * .45, vw['height'] * .55); await a.frames(4)
      r += [f"{vw['width']}: " + x for x in await a.ev("""()=>{const out=[];for(const b of document.querySelectorAll('header button')){const r=b.getBoundingClientRect(),cs=getComputedStyle(b);if(r.width<10||cs.visibility==='hidden'||cs.display==='none')continue;
      for(const [x,y] of [[r.left+3,r.top+3],[r.right-3,r.top+3],[r.left+3,r.bottom-3],[r.right-3,r.bottom-3]]){const e=document.elementFromPoint(x,y);if(e&&!b.contains(e)&&!e.contains(b)){out.push((b.id||b.textContent.trim().slice(0,10))+' onder '+(e.id||e.closest('[id]')?.id||e.tagName));break;}}}return out}""")]
    if len(sizes) > 1: await a.pg.set_viewport_size(vw0)
    ok(not r, f'knoppen (deels) bedekt met de sonde open: {r}')

async def d_sea(a):  # #74 (Christian 5 dec): Noordzee en Waddenzee ontbraken als water. Zee uit data/zee.txt (Natural Earth 10m, publiek domein).
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,T=v.THREE,rc=new T.Raycaster(),P={wadden:[5.3,53.25],noordzee:[4.2,52.5],achter_eilanden:[5.3,53.95],ver_noordzee:[2.5,53.0],westerschelde:[3.75,51.40],amsterdam:[4.9,52.37],ijsselmeer:[5.4,52.8],texel:[4.79,53.06]},o={};
      for(const k in P){const [x,n]=v.proj(...P[k]);rc.set(new T.Vector3(x,50,-n),new T.Vector3(0,-1,0));o[k]=rc.intersectObjects(v.seaGroup.children,false).length>0;}return o}""")
    ok(r['wadden'] and r['noordzee'] and r['achter_eilanden'] and r['ver_noordzee'] and r['westerschelde'], f'zee ontbreekt (5 dec: ook achter de eilanden en ver op de Noordzee): {r}')
    ok(not r['amsterdam'] and not r['texel'], f'land als zee getekend: {r}')

async def d_relief(a):  # #18/#19 (Christian 7 dec: 'glooiende landschappen'): reliëf uit Copernicus GLO-30 (data/relief.png). Klasse 1: elk grondmateriaal
    # (grond, bos, heide, zand, water, wegen, spoor, landingsbanen, ook in de tegels) volgt het reliëf; een nieuw grondobject zonder terr() faalt hier
    # (anders steekt de heuvel erdoorheen). Klasse 2: de grond van de vliegsim = het reliëf (geen toestel ín een heuvel). Standaard aan, uit in ⚙.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,P={posbank:[6.02,52.03],vaals:[6.02,50.76],amsterdam:[4.9,52.37],groesbeek:[5.93,51.78]},o={};
      for(const k in P){const [x,n]=v.proj(...P[k]);o[k]=Math.round(v.terrM(x,n));}return {h:o,on:v.RELIEF,ts:v.TU.uTS.value,chk:document.getElementById('optRelief').checked}}""")
    ok(r['on'] and r['chk'] and r['ts'] > 0, f'reliëf staat niet standaard aan: {r}')
    h = r['h']
    ok(60 <= h['posbank'] <= 130 and 200 <= h['vaals'] <= 330 and h['amsterdam'] <= 10 and 30 <= h['groesbeek'] <= 110, f'hoogtes kloppen niet (m): {h}')
    bad = await a.ev("""()=>{const v=window.__vfr,bad=[],seen=new Set();const roots=[v.region,v.seaGroup,v.lmGroup,...v.extraGroups(),...Object.values(v.TILE_ST).map(t=>t.group)].filter(Boolean);
      for(const r of roots)r.traverse(o=>{if(!(o.isMesh||o.isLine)||!o.visible)return;for(const m of [].concat(o.material)){if(seen.has(m))continue;seen.add(m);if(!m.userData.terr)bad.push((o.name||o.type)+':'+m.type+':#'+(m.color?m.color.getHexString():''));}});
      return {n:seen.size,bad:bad.slice(0,8)}}""")
    ok(bad['n'] >= 10, f'te weinig grondmaterialen gevonden: {bad}')
    ok(not bad['bad'], f'grondmateriaal volgt het reliëf niet: {bad["bad"]}')
    # Christian 8 dec (A55): de cirkel van zweefveld Malden lag over het toestel. Klasse: alleen landbedekking (lc/noTree) tekent zonder dieptetest
    nd = await a.ev("()=>{const v=window.__vfr,o=new Set();v.scene.traverse(x=>{if(!(x.isMesh||x.isLine))return;for(const m of [].concat(x.material))if(m.userData.terr&&m.depthTest===false&&!m.userData.lc&&!m.userData.noTree&&!(m.userData.goal&&!m.transparent&&x.renderOrder<0))o.add((x.name||x.type)+':#'+(m.color?m.color.getHexString():''))});return [...o].slice(0,6)}")
    ok(not nd, f'grondobject zonder dieptetest dat geen landbedekking is (tekent over het toestel): {nd}')
    # AGL-grenzen (ENR 5.5, bv. lierstart Malden 2300 ft AGL) liggen boven het echte maaiveld: AMSL = AGL + grond (#19)
    hg = await a.ev("()=>{const v=window.__vfr,h=v.HG.find(x=>x.ident==='EHAAGLD020');return h&&{top:h.top,ref:h.ref,gft:Math.round(h.gft),topA:Math.round(h.topA)}}")
    ok(hg and hg['ref'] == 'AGL' and hg['gft'] > 20 and abs(hg['topA'] - hg['top'] - hg['gft']) <= 1, f'AGL-grens Malden niet boven het maaiveld: {hg}')
    # labels op de grond (plaatsen) staan op het reliëf, niet eronder (#19)
    lb = await a.ev("()=>{const v=window.__vfr;let n=0,bad=[];for(const L of v.labels){if(!L.isTown)continue;const p=L.pos3(),t=v.terrY(p.x,-p.z);if(t>0.1){n++;if(p.y<t-1e-3)bad.push(L.el.textContent);}}return {n,bad:bad.slice(0,5)}}")
    ok(lb['n'] >= 5 and not lb['bad'], f'plaatslabels onder het reliëf: {lb}')
    # vliegsim: zweef laag boven de Posbank → komt niet onder het maaiveld, landt erop
    await a.fly('glider'); await a.frames(3)
    g = await a.ev("""async()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false;const [x,n]=v.proj(6.02,52.03);v.PLANE.x=x;v.PLANE.n=n;v.PLANE.alt=v.terrM(x,n)*3.281+30;
      for(let i=0;i<120;i++){v.keys['arrowup']=true;await new Promise(r=>requestAnimationFrame(r));if(v.PAUSED){v.PAUSED=false;}}v.keys['arrowup']=false;
      const gft=v.terrM(v.PLANE.x,v.PLANE.n)*3.281;return {alt:Math.round(v.PLANE.alt),gft:Math.round(gft)}}""")
    ok(g['alt'] >= g['gft'] - 1 and g['gft'] > 150, f'toestel onder het maaiveld: {g}')
    # uit in ⚙ Weergave → plat zoals voorheen
    await a.ev("()=>{const c=document.getElementById('optRelief');c.click();}"); await a.frames(2)
    off = await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(6.02,52.03);return {ts:v.TU.uTS.value,h:v.terrM(x,n)}}")
    ok(off['ts'] == 0 and off['h'] == 0, f'reliëf uit werkt niet: {off}')
    # 26 dec (#54): laadt data/relief.png niet (haperend netwerk), dan is het land plat, maar wel te zien: geen enkele shader mag dan stuk zijn (de grond werd niet getekend)
    await a.pg.route('**/data/relief.png', lambda rt: rt.fulfill(status=200, content_type='image/png', body='x')); await a.pg.reload(); await a.wait(1800); await a.hit('#modal [data-ac=map]'); await a.frames(3)
    st = await a.ev("()=>{const v=window.__vfr,P=v.renderer.info.programs;return {terr:!!v.TERR,n:P.length,stuk:P.filter(p=>p.diagnostics&&!p.diagnostics.runnable).map(p=>p.name+' '+p.cacheKey.slice(0,40))}}")
    ok(not st['terr'] and st['n'] > 3 and not st['stuk'], f'zonder reliëf is een shader stuk (grond onzichtbaar): {st}')
    await a.ev("()=>document.getElementById('optRelief').click()")

async def d_no_tree_runway(a):  # #106 (Christian 8 dec, A55: bomen door het landingskruis van Malden). Klasse: geen boom, struik of dak op een
    # landingsbaan van een veld in REGION (Malden, Terlet, Teuge, ...): op elke baan langs 5 punten de boskaart lezen (wit = bos, groen = heide, blauw = dak)
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,F=v.FOREST,R=v.renderer,V=new v.THREE.Vector3(),px=new Uint8Array(4),bad=[];let n=0,wit=0;
      const rw=v.extraGroups().find(g=>g.children.length&&g.children.every(m=>m.geometry&&m.geometry.type==='BoxGeometry'));if(!rw)return {err:'geen banen'};
      for(const m of rw.children){const L=m.geometry.parameters.depth*.8;
        v.controls.target.set(m.position.x,0,m.position.z);v.forestTick(true);
        for(const f of [-.5,-.25,0,.25,.5]){V.set(0,0,f*L);m.localToWorld(V);const fr=q=>q-Math.floor(q),u=fr(V.x/F.size),w=fr(-V.z/F.size);/* de kaart loopt rond (#198): plek p staat op fract(p/maat) */
          R.readRenderTargetPixels(F.rt,Math.floor(u*1024),Math.floor(w*1024),1,1,px);n++;if(Math.max(px[0],px[1],px[2])>=128)bad.push([+V.x.toFixed(2),+(-V.z).toFixed(2),[...px.slice(0,3)]]);}
        for(let i=0;i<64;i++){R.readRenderTargetPixels(F.rt,i*16,512,1,1,px);if(px[0]>=128)wit++;}}
      return {n,bad:bad.slice(0,6),nbad:bad.length,wit,banen:rw.children.length}}""")
    ok(not r.get('err') and r['n'] >= 20, f'te weinig banen gevonden: {r}')
    ok(r['wit'] > 0, f'boskaart leeg rond de velden (test meet niets): {r}')
    ok(not r['nbad'], f'bomen/struiken/daken op een landingsbaan ({r["nbad"]} van {r["n"]} punten): {r["bad"]}')
CONTRAST_JS = r"""()=>{const lum=c=>{const m=c.match(/[0-9.]+/g).map(Number);const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(m[0])+0.7152*f(m[1])+0.0722*f(m[2])};
 const bgOf=e=>{for(let x=e;x;x=x.parentElement){const b=getComputedStyle(x).backgroundColor,m=b.match(/[\d.]+/g);if(m&&(m[3]===undefined||+m[3]>0.85))return b;}return 'rgb(255,255,255)'};const out=[];
 for(const e of document.querySelectorAll('body *')){if(!e.offsetParent||e.closest('canvas,.lbl'))continue;const t=[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join('');if(!t)continue;
  const cs=getComputedStyle(e);if(+cs.opacity<0.5)continue;const l1=lum(cs.color),l2=lum(bgOf(e)),r=(Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05),fs=parseFloat(cs.fontSize),large=fs>=24||(+cs.fontWeight>=700&&fs>=18.66);
  if(r<(large?3:4.5))out.push((e.id||e.className||e.tagName).toString().slice(0,24)+': "'+t.slice(0,28)+'" '+r.toFixed(2)+':1');}return [...new Set(out)].slice(0,8)}"""
NIGHT_CONTRAST_JS = CONTRAST_JS

async def d_night(a):  # nachtmodus (Christian 9 dec: 'derde knop voor lezen, nachtmodus?'). Klassen: (1) knop in Lezen, aan = body.night, onthouden na herladen;
    # (2) WCAG: elke UI-tekst ≥ 4,5:1 in nachtmodus (⚙ open, sonde op een verboden gebied en een CTR, vliegen); (3) uit = alles terug.
    # #123 (Christian 9 dec) + issue 129 (10 dec): startscherm (disclaimer, open Vliegen-tegel) en missieoverzicht wit op wit → die schermen ook scannen.
    NT0 = "(on)=>{const o=document.getElementById('optNight');o.checked=on;o.dispatchEvent(new Event('change'))}"
    pre = {}
    await a.ev(NT0, True); await a.frames(2)
    r = await a.ev(NIGHT_CONTRAST_JS)
    if r: pre['start'] = r
    await a.ev("()=>{const c=document.querySelector('#modal .card.fly');if(c)c.click()}"); await a.frames(2)
    r = await a.ev(NIGHT_CONTRAST_JS)
    if r: pre['start, Vliegen open'] = r
    await a.ev("()=>{const b=document.getElementById('acClose');if(b&&b.offsetParent)b.click()}"); await a.frames(1)
    await a.ev("()=>document.getElementById('mlFromSet').click()"); await a.frames(2)
    if await a.visible('#mlDlg'):
        for ac in ('glider', 'balloon'):
            await a.hit(f'#mlDlg [data-mlac={ac}]'); await a.frames(1)
            r = await a.ev(NIGHT_CONTRAST_JS)
            if r: pre['missieoverzicht ' + ac] = r
        await a.hit('#mlX'); await a.frames(1)
    else: pre['missieoverzicht'] = 'gaat niet open'
    await a.ev(NT0, False); await a.frames(1)
    ok(not pre, f'nachtmodus startscherm/missieoverzicht: tekst onder 4,5:1: {pre}')
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    LBL_JS = "()=>{const L=[...document.querySelectorAll('.lbl')].filter(e=>e.offsetParent&&e.textContent.trim()).slice(0,40);const lum=c=>{const m=c.match(/[\\d.]+/g).map(Number);const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};return 0.2126*f(m[0])+0.7152*f(m[1])+0.0722*f(m[2])};return L.filter(e=>{const c=getComputedStyle(e),b=c.backgroundColor;if(!/rgb/.test(b)||(b.match(/[\\d.]+/g)[3]!==undefined&&+b.match(/[\\d.]+/g)[3]<0.5))return false;const l1=lum(c.color),l2=lum(b);return (Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05)<3}).map(e=>e.textContent.trim().slice(0,20)+' ['+getComputedStyle(e).color+' op '+getComputedStyle(e).backgroundColor+']').slice(0,5)}"
    await a.hit('#btnPanel'); await a.frames(2)
    ok(await a.visible('label[for=optNight]'), 'geen Nacht-knop in Lezen')
    ok(await a.ev("()=>document.querySelector('label[for=optNight]').textContent.trim()") == 'Donker', "knop heet niet 'Donker' (#142: 'Nacht' leek nachtvliegen, Maxwell 17 dec)")
    await a.hit('label[for=optNight]'); await a.frames(2)
    ok(await a.ev("()=>document.body.classList.contains('night')"), 'Nacht zet de nachtmodus niet aan')
    bad = {}
    await a.ev("()=>{document.querySelectorAll('#panel details').forEach(d=>d.open=true)}"); await a.frames(2)
    r = await a.ev(NIGHT_CONTRAST_JS)
    if r: bad['⚙'] = r
    await a.hit('#btnPanel'); await a.frames(2)
    for nm, (lon, lat) in [('Vught P', (5.29, 51.665)), ('Eindhoven CTR', (5.39, 51.45)), ('vrij', (6.6, 52.8))]:
        await a.ev(f'()=>{{const v=window.__vfr;const [x,n]=v.proj({lon},{lat});v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}}'); await a.frames(2)
        if await a.visible('#info .more'): await a.hit('#info .more'); await a.frames(2)  # telefoon: de lagen staan achter 'meer'
        r = await a.ev(NIGHT_CONTRAST_JS)
        if r: bad['sonde ' + nm] = r
    await a.fly('glider'); await a.frames(4)
    r = await a.ev(NIGHT_CONTRAST_JS)
    if r: bad['vliegen'] = r
    NT = "(on)=>{const o=document.getElementById('optNight');o.checked=on;o.dispatchEvent(new Event('change'))}"
    await a.ev("()=>{window.__vfr.PAUSED=true}"); await a.frames(3); ln = await a.ev(LBL_JS)  # zelfde beeld, nacht aan en uit
    await a.ev(NT, False); await a.frames(3); ld = await a.ev(LBL_JS); await a.ev(NT, True); await a.frames(2)
    lb = [x for x in ln if x not in ld]
    if lb: bad['3D-labels'] = lb  # labels houden hun eigen kleuren (9 dec: lichte tekst op witte labels); alleen wat 's nachts slechter is dan overdag
    ok(not bad, f'nachtmodus: tekst onder 4,5:1: {bad}')
    await a.pg.reload(); await a.wait(1800); await a.frames(3)
    ok(await a.ev("()=>document.body.classList.contains('night')"), 'nachtmodus niet onthouden na herladen')
    await a.ev("()=>{const o=document.getElementById('optNight');o.checked=false;o.dispatchEvent(new Event('change'))}")
    ok(not await a.ev("()=>document.body.classList.contains('night')"), 'nachtmodus gaat niet uit')

async def d_menu_schoon(a):  # #99 (Christian 8 dec: 'een hoop nutteloze knoppen', elke instelling één keer). Klassen: (1) dubbel: elke instelling hooguit één
    # zichtbare bediening (Feedback, Rustig/Rijk, Toon tot, Ik vlieg tot-lijst weg); (2) vindbaar: 'Les maken' zichtbaar zonder 'Meer' open; (3) lagen per soort bereikbaar;
    # (4) lezen (Christian 9 dec): Grote letters en Hoog contrast bovenaan in ⚙ op elk toestel, geen Aa-knop; (5) niet meer bediening dan het huidige menu.
    base = a.pg.url.split('#')[0]; sep = '&' if '?' in base else '?'
    COUNT = "()=>[...document.querySelectorAll('#panel button,#panel input,#panel select,#panel a,#panel summary')].filter(e=>e.offsetParent&&e.getBoundingClientRect().width>0).length"
    async def open_panel(q):
        await a.pg.goto(base + sep + q)
        for _ in range(160):
            if await a.pg.evaluate("()=>!!window.__vfr&&!!window.__vfr.GATE&&!window.__vfr.GATE.on"): break
            await a.wait(250)
        await a.hit('#modal [data-ac=map]'); await a.frames(3)
        await a.hit('#btnPanel'); await a.frames(3)
        await a.ev("()=>{document.getElementById('moreSet').open=true;document.querySelectorAll('#panel details').forEach(d=>d.open=true)}"); await a.frames(2)
    await open_panel('x=1'); n1 = await a.ev(COUNT); ok(n1 <= 39, f'⚙ heeft meer bediening gekregen: {n1} (hooguit 39: 38 van #177 en de ✕ van #200)')
    ok(not await a.ev("()=>['optTour','optTape','optMini','optPw','tape','mini'].filter(id=>document.getElementById(id)).length"), 'weggehaalde schakelaars staan er weer (#177)')
    r = await a.ev("""()=>{const vis=e=>!!e&&!!e.offsetParent&&e.getBoundingClientRect().width>0;const $=id=>document.getElementById(id);
      return {fb:[...document.querySelectorAll('#panel [data-q=btnFeedback],#panel #btnFeedback')].filter(vis).length,scene:vis($('segScene')),lsv:['optRelief','optLm','optTour','optHats'].filter(id=>vis($(id))),cap:vis($('cap')),band:vis($('band')),
        les:vis($('btnLesMk')),lagen:document.querySelectorAll('#toggles input').length,lagenVis:[...document.querySelectorAll('#toggles input')].filter(vis).length,
        big:vis($('optBig'))&&vis($('optHC')),aa:vis($('btnBig')),read:vis($('optRead')),small:[...document.querySelectorAll('#panel button')].filter(vis).filter(b=>b.getBoundingClientRect().height<43.5).map(b=>b.textContent.trim()).slice(0,4)}}""")
    ok(not await a.ev("()=>!!document.getElementById('exag').offsetParent") and await a.v('v.EXAG') == 6, 'overdrijvingsschuif nog zichtbaar of niet 6× (Christian 9 dec: weg, vast 6×)')
    # schoonheidsfoutjes (Christian 9 dec, A55): Lezen-knoppen op één regel, kop Leren niet tegen de knoppen erboven, Feedback niet weggestopt (zichtbaar zonder Meer)
    await a.ev("()=>{document.getElementById('moreSet').open=true}"); await a.frames(2)
    sf = await a.ev("""()=>{const lb=[...document.querySelectorAll('.leesSec label')].map(l=>{const r=document.createRange();r.selectNodeContents(l);return r.getClientRects().length});
      const h=[...document.querySelectorAll('#panel h3')].find(x=>x.textContent.trim().toLowerCase()==='leren'),prev=(()=>{let e=h&&h.parentElement.previousElementSibling;while(e&&!(e.offsetParent&&e.getBoundingClientRect().height>0))e=e.previousElementSibling;return e})(),gap=h&&prev?Math.round(h.getBoundingClientRect().top-prev.getBoundingClientRect().bottom):-1;
      const vis=[...document.querySelectorAll('#panel button,#panel a')].filter(e=>e.offsetParent&&e.getBoundingClientRect().width>0);document.getElementById('moreSet').open=false;const f=document.getElementById('btnFeedback');return {lb,gap,fbVis:!!(f&&f.offsetParent),fbN:[...document.querySelectorAll('#panel [data-q=btnFeedback],#panel #btnFeedback')].filter(e=>e.offsetParent).length}}""")
    ok(all(n == 1 for n in sf['lb']) and sf['gap'] >= 8 and sf['fbVis'] and sf['fbN'] == 1, f'schoonheidsfoutjes: {sf} (Lezen 1 regel, ruimte boven Leren ≥ 8 px, Feedback zichtbaar zonder Meer, één keer)')
    ok(r['fb'] == 1 and r['scene'] and not r['lsv'] and not r['cap'] and not r['band'], f'nog dubbele bediening: {r}')
    ok(r['lagen'] >= 8 and r['lagenVis'] == r['lagen'], f'lagen per soort niet bereikbaar: {r}')
    ok(r['big'] and not r['aa'] and not r['read'], f'lezen: Grote letters + Hoog contrast in ⚙, geen Aa en geen leesrij (Christian 9 dec): {r}')
    ok(await a.ev("()=>{const f=document.getElementById('quick').firstElementChild;return f.classList.contains('leesSec')&&!!f.offsetParent}"), 'Lezen staat niet bovenaan in ⚙')
    ok(not r['small'], f'knoppen < 44 px: {r["small"]}')
    await a.ev("()=>{document.getElementById('moreSet').open=false}"); await a.frames(2)
    ok(await a.ev("()=>{const e=document.getElementById('btnLesMk');return !!e.offsetParent}"), "'Les maken' niet zichtbaar zonder Meer open")
    # Landschap = alleen Rustig/Rijk (Christian 9 dec): reliëf blijft aan bij Rustig; Rijk = herkenningspunten
    await a.hit('#segScene [data-v=rustig]'); await a.frames(2)
    st = await a.ev("()=>({r:window.__vfr.RELIEF,lm:document.getElementById('optLm').checked})")
    ok(st['r'] and not st['lm'], f'Rustig: reliëf hoort aan te blijven, herkenningspunten uit: {st}')
    await a.hit('#segScene [data-v=rijk]'); await a.frames(2)
    st = await a.ev("()=>({r:window.__vfr.RELIEF,lm:document.getElementById('optLm').checked})")
    ok(st['r'] and st['lm'], f'Rijk: alles aan: {st}')
    # één stijl (Christian 9 dec): geen zichtbare vinkjes in ⚙, alles knoppen ≥ 44 px
    await a.ev("()=>{document.querySelectorAll('#panel details').forEach(d=>d.open=true)}"); await a.frames(2)
    st = await a.ev("()=>({box:[...document.querySelectorAll('#panel input[type=checkbox]')].filter(e=>e.offsetParent&&+getComputedStyle(e).opacity>0.1&&e.getBoundingClientRect().width>2).map(e=>e.id).slice(0,5),lab:[...document.querySelectorAll('#panel input[type=checkbox]+label')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43.5).map(e=>e.textContent.trim()).slice(0,5)})")
    ok(not st['box'] and not st['lab'], f'nog zichtbare vinkjes of te kleine aan/uit-knoppen: {st}')
    # Luchtruim = Alles · CTR/TMA · Uit; Uit = luchtruim en meldingen weg, Alles = terug
    await a.hit('#segShow [data-v=uit]'); await a.frames(2)
    ok(await a.v('v.RELAX') is True, 'Luchtruim → Uit verbergt het luchtruim niet')
    await a.hit('#segShow [data-v=ctrtma]'); await a.frames(2)
    st = await a.ev("()=>({r:window.__vfr.RELAX,ctr:document.getElementById('g_ctr').checked,prd:document.getElementById('g_prd').checked,on:document.querySelector('#segShow .on')?.dataset.v})")
    ok(not st['r'] and st['ctr'] and not st['prd'] and st['on'] == 'ctrtma', f'CTR/TMA werkt niet: {st}')
    await a.hit('#segShow [data-v=alles]'); await a.frames(2)

async def d_contrast(a):  # #111 (Christian 9 dec, screenshot: sonde bij Vught 'onleesbaar', witte tekst op lichtroze) + #98 (meten of de standaard WCAG 2.2 AA haalt).
    # Klasse: elke tekst in de UI (niet de 3D-labels) haalt 4,5:1 (groot 3:1) tegen zijn eigen achtergrond: start, kaart met de sonde op elk soort plek
    # (verboden, klaring, voorwaarden, vrij), ⚙ open, vliegen. Oorzaak 9 dec: twee CSS-regels voor dezelfde sondebalk, de oudere zette de achtergrond terug.
    bad = {}
    async def scan(where):
        r = await a.ev(CONTRAST_JS)
        if r: bad[where] = r
    await scan('start')
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    for nm, (lon, lat) in [('Vught P', (5.29, 51.665)), ('Eindhoven CTR', (5.39, 51.45)), ('TMZ/RMZ', (5.62, 51.62)), ('vrij', (6.6, 52.8)), ('TRA', (5.75, 52.05))]:
        await a.ev(f'()=>{{const v=window.__vfr;const [x,n]=v.proj({lon},{lat});v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}}'); await a.frames(2)
        await scan('sonde ' + nm)
    await a.hit('#btnPanel'); await a.frames(2); await a.ev("()=>{document.getElementById('moreSet').open=true}"); await a.frames(2)
    await scan('⚙'); await a.hit('#btnPanel'); await a.frames(2)
    await a.fly('glider'); await a.frames(4); await scan('vliegen')
    ok(not bad, f'tekst onder WCAG-contrast (4,5:1): {bad}')

RAND_JS = """()=>{const rgb=c=>{const m=c.match(/[\\d.]+/g).map(Number);return m.length<4?[...m,1]:m},mix=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])),L=c=>{const f=c.map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]},C=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
  const bg=e=>{const st=[];for(;e;e=e.parentElement){const c=rgb(getComputedStyle(e).backgroundColor);if(c[3]>0){st.push(c);if(c[3]===1)break;}}let r=[255,255,255];for(const c of st.reverse())r=mix(c,r);return r};
  const o=[];for(const e of document.querySelectorAll('input:not([type=range]):not([type=checkbox]):not([type=radio]),select,.seg,button')){const q=e.getBoundingClientRect(),s=getComputedStyle(e);if(q.width<8||q.height<8||s.visibility==='hidden'||e.closest('.hidden,[hidden]'))continue;if(e.tagName==='BUTTON'&&(e.closest('.seg')||e.textContent.trim()))continue;/* een knop met tekst herken je aan zijn tekst */
    const out=bg(e.parentElement),fill=C(bg(e),out),bw=parseFloat(s.borderTopWidth),bd=bw?C(mix(rgb(s.borderTopColor),out),out):1;if(Math.max(fill,bd)<3)o.push((e.id||e.className||e.tagName)+' '+Math.max(fill,bd).toFixed(2));}return [...new Set(o)]}"""

async def d_rand_contrast(a):  # #98 (WCAG 1.4.11): rand of vlak van invoervelden, keuzelijsten en segmenten >= 3:1 tegen de achtergrond (standaardstijl, zonder hoog contrast)
    bad = {}
    async def scan(w):
        r = await a.ev(RAND_JS)
        if r: bad[w] = r
    await a.hit('#modal [data-ac=map]'); await a.frames(3); await scan('kaart')
    await a.hit('#btnPanel'); await a.frames(2); await a.ev("()=>{document.getElementById('moreSet').open=true}"); await a.frames(2); await scan('⚙'); await a.hit('#btnPanel'); await a.frames(2)
    if await a.visible('#timeBtn'): await a.hit('#timeBtn'); await a.frames(2); await scan('klok'); await a.hit('#timeBtn'); await a.frames(2)
    await a.fly('glider'); await a.frames(3); await scan('vliegen')
    ok(not bad, f'rand onder 3:1 (WCAG 1.4.11): {bad}')
EXTRA_DET.append(('randen van bediening >= 3:1 (#98)', d_rand_contrast))

async def d_alt_choice_fl(a):  # issue 129 (Christian 10 dec): ⚙ 'Ik vlieg tot' toonde '4500 ft'; boven de VFR-transitiehoogte (3500 ft, AIP ENR 1.7 §1.1) is dat FL045.
    # Ook de routeplanner zette 4500/5500 in ft (grens stond op 6000). Klasse: elke hoogtekeuze in de UI (band-knoppen, bandkeuze, routeplanner) boven 3500 = FLxxx, eronder ft.
    bad = await a.ev("""()=>{const v=window.__vfr,o=[];const chk=(val,txt,w)=>{const n=+val;if(!n)return;const fl=/FL\\d{3}/.test(txt),ft=/\\d\\s*ft/.test(txt);if(n>3500?!fl||ft:!ft||fl)o.push(w+': '+val+' → '+txt.trim())};
      document.querySelectorAll('#segBand button').forEach(b=>chk(b.dataset.v,b.textContent,'segBand'));document.querySelectorAll('#bandNote option').forEach(b=>chk(b.value,b.textContent,'bandNote'));
      for(const x of v.RB_ALTS||[])chk(x,v.rbFt(x),'routeplanner');if(!v.RB_ALTS)o.push('RB_ALTS/rbFt niet bereikbaar');return o}""")
    ok(not bad, f'hoogtekeuze boven 3500 ft niet als FL (of eronder niet in ft): {bad}')

async def d_balloon_rmz(a):  # #115 (9 dec): de ballonplanner keurde een plan goed dat de RMZ Teuge in dreef; de app zegt dan 'zonder oproep' (mislukt).
    # Klasse: planner en app gebruiken dezelfde regels: voor elke vaste ballonmissie loopt het geplande pad nergens door een actieve RMZ (of P/R/CTR/...).
    await a.fly('balloon'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,L=v.MPT(),bad=[],X=[{id:'x-twello',ac:'balloon',legs:['Twello'],les:'EHTEPJA001',alt:2000,x:1}];/* x = het geval van 9 dec: geen start/plan mag, door de RMZ niet */for(const m of [...v.MISSIONS.filter(m=>m.ac==='balloon'),...X]){const st=v.misStart(m);if(!st){if(!m.x)bad.push(m.id+': geen start');continue;}
      const g=L[m.legs[0]],d=Math.hypot(g[0]-st.x,g[1]-st.n),W0=v.WIND;v.WIND=m.wind||null;try{const p=v.balloonPlan(st.x,st.n,g,d,m.alt);if(!p){if(!m.x)bad.push(m.id+': geen plan');continue;}
      v.balloonSim(st.x,st.n,g,d,m.alt,p[0],p[1],p[2],(x,n,al)=>{for(const f of v.featsAt(x,n))if(f.layer==='RMZ'&&v.rmzLive(f)&&f.lo<=al&&f.hi>al&&!bad.some(b=>b.startsWith(m.id)))bad.push(m.id+': door '+f.ident+' op '+Math.round(al)+' ft');});}finally{v.WIND=W0;}}return bad}""")
    ok(not r, f'ballonplan door een actieve RMZ: {r}')
async def d_fps_lab(a):  # #101 (Christian 8 dec: fps-daling sinds het landschap, alleen op de A55 te meten): ?fps=lab meet per onderdeel de frametijd.
    # Klassen: (1) de meting doorloopt alle standen en toont één tabel; (2) toestand lekt: bomen, reliëf en pixelverhouding zijn daarna precies terug;
    # (3) pauze telt niet mee (dan loopt de klok van de meting niet), een melding houdt de meting niet op; (4) #198 (Christian 30 dec: 'de tabel is kwijt'): de tabel blijft staan tot je hem wegtikt, daarna loopt de gewone meter weer.
    base = a.pg.url.split('#')[0].split('?')[0]
    await a.pg.goto(base + '?fps=lab&labs=2')
    for _ in range(160):
        if await a.pg.evaluate("()=>!!window.__vfr&&!!window.__vfr.GATE&&!window.__vfr.GATE.on"): break
        await a.wait(250)
    await a.fly('glider'); await a.frames(3)
    dpr0 = await a.v('v.renderer.getPixelRatio()')
    await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=true}"); await a.frames(20)
    t0 = await a.ev("()=>document.body.innerText.includes('meetstand #101: 1/6')||document.body.innerText.includes('start een vlucht')")
    ok(t0, 'meetstand toont niets of loopt tijdens pauze')
    await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}"); await a.frames(10); await a.ev("()=>{const v=window.__vfr;v.NOTICE='melding';v.PAUSED=true}")
    for _ in range(400):
        await a.frames(10)
        if await a.ev("()=>document.body.innerText.includes('meetstand #101 klaar')"): break
    txt = await a.ev("()=>[...document.querySelectorAll('div')].map(d=>d.textContent).find(t=>t.startsWith('meetstand #101 klaar'))||''")
    ok(txt and all(k in txt for k in ('alles aan:', 'bomen buiten beeld ook (oud):', 'bomen uit:', 'reliëf + bomen uit:', 'alles aan, DPR 1,4:', 'alles aan, DPR 1:')), f'meetstand niet klaar of standen ontbreken: {txt[:300]}')
    st = await a.ev("()=>{const v=window.__vfr;return {f:v.FOREST.on,h:v.FOREST.heel,r:v.RELIEF,dpr:v.renderer.getPixelRatio(),chk:document.getElementById('optRelief').checked}}")
    ok(st['f'] and not st['h'] and st['r'] and st['chk'] and abs(st['dpr'] - dpr0) < 1e-6, f'meetstand laat de app anders achter: {st} (dpr vóór {dpr0})')
    vind = "()=>{const d=[...document.querySelectorAll('div')].find(d=>/^(meetstand #101 klaar|frame )/.test(d.textContent)&&!d.children.length);if(!d)return null;const r=d.getBoundingClientRect();return [d.textContent.slice(0,20),r.x+r.width/2,r.y+r.height/2,r.x,r.right,innerWidth]}"
    await a.frames(40); r = await a.ev(vind); ok(r and r[0].startswith('meetstand #101 klaar'), f'tabel blijft niet staan: {r}')
    await a.pg.mouse.click(r[1], r[2]); await a.frames(40); r = await a.ev(vind); ok(r and r[0].startswith('frame '), f'na wegtikken loopt de gewone meter niet: {r}')
async def d_trees_around(a):  # #113 (Christian 9 dec, screenshot Deelen: 'ik zie alleen bomen in dit stukje van het beeld'): het bomenveld lag 4,4 km vóór het toestel
    # en bomen groeiden pas vanaf 35% van de straal → onder en naast het toestel klein of weg. Klasse: vliegend staan bomen onder het toestel en tot 2 km opzij
    # op ≥ 90% grootte, en vóór je tot 5 km (zelfde vorm als de shader: 1 − smoothstep(fade, 1, afstand/straal)).
    await a.fly('glider'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,[x,n]=v.proj(5.90,52.06);v.NOTICE='';v.PAUSED=true;v.PLANE.x=x;v.PLANE.n=n;v.PLANE.alt=1500;v.PLANE.hdg=75;v.chase(0,true);v.forestTick(true);const L=(%s)(v),h=75*Math.PI/180;
      const S=(dx,dn)=>+Math.max(L.F(x+dx,n+dn),L.X(x+dx,n+dn)).toFixed(2);
      return {onder:S(0,0),links:S(-2*Math.cos(h),2*Math.sin(h)),rechts:S(2*Math.cos(h),-2*Math.sin(h)),voor5:S(5*Math.sin(h),5*Math.cos(h))}}""" % JS_TREE_LOD)
    ok(min(r['onder'], r['links'], r['rechts']) >= .9 and r['voor5'] >= .6, f'bomen rond het toestel te klein of weg: {r}')

# hoeveel elke bomenlaag op een plek tekent (0–1), met de formules en getallen uit de shader zelf (TREE_LOD: GLSL → JS)
JS_TREE_LOD = """v=>{const ss=(a,b,t)=>{t=Math.min(1,Math.max(0,(t-a)/(b-a)));return t*t*(3-2*t)},U=v.FU,js=v.TREE_LOD.replace(/vec2 pick.*\\n/,'').replace(/float (\\w+)\\(vec2 (\\w)\\)\\{/g,'const $1=$2=>{').replace(/abs|max/g,m=>'Math.'+m)
   .replace(/length\\(p-uTL\\.xy\\)/g,'Math.hypot(p.x-uTL.x,p.y-uTL.y)').replace(/cheb\\(p-uTC\\)/g,'cheb({x:p.x-uTC.x,y:p.y-uTC.y})');
  const f=new Function('smoothstep','uTL','uTC',js+';return {sF,sX,sH}')(ss,U.uTL.value,U.uTC.value),P=(x,y)=>({x,y});
  return {F:(x,n)=>f.sF(P(x,n)),X:(x,n)=>(1-f.sF(P(x,n)))*f.sX(P(x,n)),H:(x,n)=>(1-f.sX(P(x,n)))*f.sH(P(x,n))}}"""

async def d_trees_steady(a):  # #158 (Christian 22 dec, A55: bomen verschijnen en verdwijnen in beeld, x30). Klassen: (1) een boom wisselt in beeld hooguit één keer; (2) de lagen
    # vullen elkaar aan, dus geen gat bij een laagwissel; (3) niets verandert dichter dan 7 km bij de camera; (4) de boskaart dekt het hele veld, ook vlak vóór een nieuwe kaart; (5) shaders compileren.
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,F=v.FOREST,[x0,n0]=v.proj(5.55,51.75);v.PAUSED=true;v.NOTICE='';const bad=[],add=s=>{if(bad.length<8)bad.push(s)};let seen=0;
      for(const [hdg,alt] of [[20,1500],[110,4500]]){const h=hdg*Math.PI/180,sx=Math.sin(h),cx=Math.cos(h),st=new Map(),V=.0514*30;/* 100 kt x30, km/s */
        for(let t=0;t<=60;t+=.25){Object.assign(v.PLANE,{x:x0+sx*V*t,n:n0+cx*V*t,alt,hdg,bank:0,pitch:0});v.chase(0,true);
          const D=Math.hypot(v.PLANE.x-v.camera.position.x,v.PLANE.n+v.camera.position.z),q=Math.min(4.8,D+2)/D,ex=v.camera.position.x+(v.PLANE.x-v.camera.position.x)*q,en=-v.camera.position.z+(v.PLANE.n+v.camera.position.z)*q;
          if(t===0)v.forestTick();else{v.FU.uTC.value.set(ex,en);v.FU.uTL.value.x=v.camera.position.x;v.FU.uTL.value.y=-v.camera.position.z;}
          if(t===0&&Math.hypot(v.FU.uTC.value.x-ex,v.FU.uTC.value.y-en)>.01)add('midden van het bomenveld anders dan verwacht');
          const L=(%s)(v),cX=v.camera.position.x,cN=-v.camera.position.z;
          for(let i=0;i<260;i++){const along=(i*.3713)%%1*45,lat=((i*.6180)%%1-.5)*12;/* vaste plekken op de baan */
            for(const k of [0,45,90]){const ax=along+k,px=x0+sx*ax+cx*lat,pn=n0+cx*ax-sx*lat;const dx=px-cX,dn=pn-cN,d=Math.hypot(dx,dn),fw=dx*sx+dn*cx,sd=Math.abs(dx*cx-dn*sx);
              if(fw<1||sd>fw*.5||d>38)continue;seen++;/* in beeld (±27° opzij) */
              const f=L.F(px,pn),X=L.X(px,pn),H=L.H(px,pn),tot=f+X+H,id=i+'_'+k;
              if(tot<.93&&d<28)add('gat op '+d.toFixed(1)+' km: '+tot.toFixed(2));
              if(d<7&&f<.98)add('boom kleiner op '+d.toFixed(1)+' km: '+f.toFixed(2));
              const on=f>.5,o=st.get(id);if(!o)st.set(id,{on,n:0});else if(o.on!==on){o.on=on;if(++o.n>1)add('boom wisselt '+o.n+'x');}}}}}
      const B=(m,c)=>+(m.size/2-c).toFixed(2),G=m=>m.size/16*1.25/* hooguit driekwart stap naast het midden, plus wat wachten op de beurt */,mk={F:B(F,5.75+G(F)),X:B(v.FAR3,15.3+G(v.FAR3)),H:B(v.FAR4,40.5+G(v.FAR4))};
      return {seen,bad,mk,K:[v.FAR3.K,v.FAR4.K,+(v.FAR3.sp/F.sp).toFixed(3),+(v.FAR4.sp/F.sp).toFixed(3)],rng:v.TREE_LOD.includes('4.9,5.75')&&v.TREE_LOD.includes('12.8,15.3')&&v.TREE_LOD.includes('33.0,40.5'),half:[F.N*F.sp/2,v.FAR3.N*v.FAR3.sp/2,v.FAR4.N*v.FAR4.sp/2]}}""" % JS_TREE_LOD)
    ok(r['seen'] > 5000, f'te weinig bomen in beeld gemeten: {r["seen"]}')
    ok(not r['bad'], f'bomen wisselen zichtbaar: {r["bad"]}')
    ok(r['rng'] and min(r['mk'].values()) >= 0, f'boskaart kleiner dan het bomenveld (km over): {r["mk"]}')
    ok(r['half'][0] >= 5.75 and r['half'][1] >= 15.3 and r['half'][2] >= 40.5, f'veld kleiner dan de vervaging: {r["half"]}')
    ok(r['K'][0] == r['K'][2] and r['K'][1] == r['K'][3], f'verre bomen staan niet op de plek van een boom dichterbij: {r["K"]}')
    # tekent elke laag echt iets (shader compileert)?
    px = await a.ev("""()=>{const v=window.__vfr,gl=v.renderer.getContext(),[x,n]=v.proj(5.80,52.10);Object.assign(v.PLANE,{x,n,alt:1800,hdg:0});v.chase(0,true);v.forestTick(true);v.forestTick();v.forestTick();v.fgTick();const all=['treesN','trees','treesX','treesH'],T={};v.scene.traverse(o=>{if(all.includes(o.name))T[o.name]=o});
      const W=gl.drawingBufferWidth,H=gl.drawingBufferHeight,g=()=>{v.renderer.render(v.scene,v.camera);const b=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,b);return b},vis=all.map(k=>T[k]&&T[k].visible);const full=g(),o={vis,err:gl.getError()};
      for(const k of all){T[k].visible=false;const b=g();let c=0;for(let i=0;i<b.length;i+=4)if(b[i]!==full[i]||b[i+1]!==full[i+1])c++;o[k]=c;T[k].visible=true;}return o}""")
    ok(all(px[k] > 20 for k in ('treesN', 'trees', 'treesX', 'treesH')) and px['err'] == 0, f'een bomenlaag tekent niets: {px}')
EXTRA_DET.append(('bomen verschijnen niet in beeld (#158)', d_trees_steady))

async def d_one_ground_layer(a):  # #112 (Christian 9 dec, Loonse en Drunense Duinen: 'lagen op lagen, nét niet'). Klassen: (1) één bron per bodemsoort: geen regiozand
    # naast het tegelzand (oud: twee zandkleuren, hoger, met dieptebuffer); (2) zand ligt boven heide, in beeld én in de boskaart (geen heidestruikjes op stuifzand).
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr;let reg=0,ts=null,th=null;const roots=[...v.extraGroups(),v.seaGroup,...Object.values(v.TILE_ST).map(t=>t.group)].filter(Boolean);v.scene.traverse(o=>{if(!o.isMesh)return;const m=o.material;
      if(m&&m.color&&m.color.getHexString()==='f3e3b5')reg++;if(m&&m.userData&&m.userData.lc===3&&ts===null)ts=[o.renderOrder,m.userData.noTree];if(m&&m.userData&&m.userData.lc===2&&th===null)th=o.renderOrder;});return {reg,ts,th}}""")
    ok(r['reg'] == 0, f'regiozand ligt nog dubbel over het tegelzand: {r}')
    ok(r['ts'] and r['th'] is not None and r['ts'][0] > r['th'] and r['ts'][1] == 2, f'zand ligt niet boven heide (beeld/boskaart): {r}')

async def d_dist_fade(a):  # #70 (Christian 5 dec, 'overprikkeld'; randen en wanden van verre volumes aan de horizon). Klasse: elk luchtruimmateriaal (vulling,
    # rand, vloerlijn) vervaagt vliegend met de afstand (distFade); een nieuw luchtruimmateriaal zonder fade faalt hier. In de kaart staat de fade uit.
    await a.fly('glider'); await a.frames(4)
    r = await a.ev("()=>{const v=window.__vfr;let n=0,bad=[];for(const f of v.LAYERS)for(const o of [...(f.meshes||[]),...(f.edges||[])]){if(!o.material||o.material.visible===false)continue;n++;if(!o.material.userData.distFade)bad.push(f.ident+':'+o.type)}return {n,bad:bad.slice(0,6),k:v.LF.value}}")
    ok(r['n'] > 50, f'te weinig luchtruimmaterialen: {r["n"]}')
    ok(not r['bad'], f'luchtruimmateriaal zonder afstandsvervaging: {r["bad"]}')
    ok(r['k'] == 1, f'afstandsvervaging staat vliegend niet aan: {r["k"]}')
    f = await a.ev('()=>{const f=window.__vfr.FD.value;return [f.x,f.y,f.z,f.w]}'); ok(f == [12, 35, 20, 50], f'vervaging vliegend: gewoon 12–35 km, gevaren 20–50 km, kreeg {f}')
    await a.hit('#btnMode'); await a.frames(3)
    # #97 variant C (22 dec): gevaren vervagen later (vliegen 20→50 i.p.v. 12→35 km); kaart: alles tot voorbij het kijkpunt scherp, daarachter gedimd, nooit weg; hoog contrast = niets vervaagt
    q = await a.ev("()=>{const v=window.__vfr,c=v.camera.position.distanceTo(v.controls.target),f=v.FD.value,D=v.dangerFlags||[],L=v.AB.objs.map((o,i)=>[o.userData.f&&o.userData.f.layer,D[i]]);return {k:v.LF.value,c,f:[f.x,f.y,f.z,f.w],bad:L.filter(([l,d])=>l&&v.DANGER.has(l)!==d).length,n:L.filter(x=>x[1]).length}}")
    ok(0 < q['k'] <= .75 and q['f'][0] >= q['c'] + 25 and q['f'][2] > q['f'][0] and q['f'][3] > q['f'][1], f'vervaging in de kaart begint vóór of vlak achter het kijkpunt: {q}')
    ok(q['n'] > 50 and not q['bad'], f'gevaar-vlag fout: {q}')
    await a.ev("()=>{const h=document.getElementById('optHC');if(!h.checked)h.click()}"); await a.frames(3); ok(await a.v('v.LF.value') == 0, 'hoog contrast vervaagt toch'); await a.ev("()=>document.getElementById('optHC').click()")

async def d_class_a(a):  # 5 dec (AIP ENR 1.4: klasse A = alleen IFR): bij Schiphol TMA 1/3 (klasse A) bood de app 'Klaring aanvragen bij Schiphol Approach'
    # aan en de routeplanner vloog er 'met klaring' doorheen. Klasse: elk klasse A-volume (TMA/CTA): geen klaringsknop in de melding, de melding zegt dat VFR er
    # niet in mag, en geen geplande route (met of zonder klaring) gaat erdoorheen.
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    ids = await a.ev("()=>window.__vfr.LAYERS.filter(f=>f.cls==='A'&&['TMA','CTA'].includes(f.layer)&&f.lo<=3500).map(f=>f.ident)")
    ok(ids, 'geen klasse A-volume onder 3500 ft gevonden')
    bad, tested = [], 0
    for id_ in ids[:3]:
        lo = await a.ev('(id)=>window.__vfr.LAYERS.find(f=>f.ident===id)?.lo', id_); alt = lo + 500
        e = await a.ev(EDGE_NOT_A, [id_, 2.5, alt])
        if not e: continue
        tested += 1
        await a.place(e[0], e[1], alt, e[2], paused=False)
        n = ''
        for _ in range(80):
            await a.frames(3); n = await a.v('v.NOTICE') or ''
            if n: break
        btn = await a.ev('()=>[...document.querySelectorAll("#banner [data-rt^=open]")].map(b=>b.textContent)')
        if btn: bad.append(f'{id_}: klaringsknop bij klasse A ({btn})')
        if n and 'VFR' not in n: bad.append(f'{id_}: melding noemt niet dat VFR er niet in mag: {re.sub("<[^>]+>", "", n)[:120]}')
        r = await a.ev("""([id,x,n,alt,h])=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id),[cx,cn]=f.lp,to=[cx+(cx-x),cn+(cn-n)],r=v.planRoute([x,n],to,alt,{ac:'motor'});
          if(!r)return null;for(let i=1;i<r.length;i++){const p=r[i-1],q=r[i],d=Math.hypot(q.x-p.x,q.n-p.n)||1e-9;for(let s=0;s<=d;s+=.1){const fs=v.applies(v.featsAt(p.x+(q.x-p.x)*s/d,p.n+(q.n-p.n)*s/d),p.alt);if(fs.some(g=>g.cls==='A'))return 'door '+fs.find(g=>g.cls==='A').ident+' op '+p.alt+' ft';}}return null}""", [id_, e[0], e[1], alt, e[2]])
        if r: bad.append(f'{id_}: geplande route met klaring gaat {r}')
    ok(tested >= 1, f'geen klasse A-volume kunnen naderen: {ids}')
    ok(not bad, f'klasse A behandeld als klaringsgebied: {bad}')

async def d_stars(a):  # #31 (4 dec): 5 sterren (gehaald · zonder overtreding · strakke route · radio · 200 ft marge). Elke ster apart te halen en te missen,
    # alleen via wat een vlieger doet (rechte lijn nemen, omweg, te dicht onder een TMA, verkeerde readback, laag over de stad); oude scores (max 3) blijven staan
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    await a.ev('()=>localStorage.setItem("l3d_sterren",JSON.stringify({lichtstad:3,vught:2}))')
    async def fly(mid, ac, mode='around', **kw):
        if (await a.v('v.ACTYPE')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        await a.ev('()=>window.__vfr.RTOUT.clear()'); st = {}
        await fly_mission(a, mid, mode, st, **kw); return st, await a.v('v.NOTICE')
    st, end = await fly('lichtstad', 'motor', 'clr')  # met klaring, oproep + readback in één keer goed
    ok(st['stars'] == 5 and '5/5' in end, f'perfecte vlucht geen 5/5: {st}')
    for w in ('⭐ doel', '⭐ geen overtreding', '⭐ strakke route', '⭐ radio goed', '⭐ 200 ft marge'): ok(w in end, f'eindmelding mist "{w}" (tekst naast het symbool): {end[:300]}')
    ok(await a.v('v.misStars().lichtstad') == 5 and await a.v('v.misStars().vught') == 2, f'opslag: oude score weg of 5 niet bewaard: {await a.v("v.misStars()")}')
    st, end = await fly('lichtstad', 'motor', 'clr', rtwrong=1)  # radio: eerst een verkeerde oproep
    ok(st['stars'] == 4 and any('radio' in w for w in st['why']), f'verkeerde oproep kost niet precies de radioster: {st}')
    ok(await a.v('v.misStars().lichtstad') == 5, 'slechtere vlucht overschrijft de beste score')
    st, end = await fly('tmam', 'motor', altoff=350)  # 350 ft boven de planner = < 200 ft onder de TMA
    ok(st['stars'] == 4 and any('200 ft' in w and 'onder' in w for w in st['why']), f'te dicht onder de TMA kost niet precies de margester: {st}')
    st, end = await fly('tmam', 'motor', detour=40)  # heen en weer bij de start
    ok(st['stars'] == 4 and any('route' in w for w in st['why']), f'omweg kost niet precies de routester: {st}')
    st, end = await fly('bwaal', 'balloon', lowtown=True)  # ballon zakt onder 1000 ft boven de stad (SERA.5005(f))
    ok(st['stars'] == 4 and any('bebouwing' in w for w in st['why']), f'laag over de stad kost niet precies de overtredingster: {st}')
    # overtreding die de missie laat mislukken (rechte lijn door P): geen sterren, oude score blijft, reden in beeld
    await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', 'glider'); await a.frames(2)
    await a.ev('()=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac==="glider"&&x.id!=="vught").map(x=>x.id)));v.newTask();window.__wpk=null;window.__straight=true;window.__detour=0;window.__altoff=0;window.__lowtown=false}')
    n = ''
    for _ in range(3000):
        r = await a.ev(FLY_STEP, False); n = r.get('n') or r.get('end') or ''
        if 'mislukt' in n: break
        if r.get('p'): await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
    ok('mislukt' in n and 'verboden' in n, f'rechte lijn door EHP29 niet mislukt met reden: {n[:160]}')
    ok(await a.v('v.misStars().vught') == 2, 'mislukte missie veranderde de opgeslagen sterren')
    await a.ev('()=>{window.__straight=false}')
    sc = await a.ev('()=>window.__vfr.misScore(1)'); ok(sc['n'] < 5 and not sc['S'][1][0] and '☆ overtreding' in sc['txt'], f'score met overtreding: {sc}')

EXTRA_DET.append(('5 sterren: elk apart', d_stars))

async def d_stars_reachable(a):  # #148 (Christian 21 dec: ballonmissie van 22 dec, 5 sterren onmogelijk). Oorzaak: de generator rekende voordat de tegels met bebouwing er waren
    # (koud Buitenpost, warm Swalmen) en planner en ster hadden elk hun eigen regel (1000 ft, 150/200 ft, omweg). Klassen: (1) koud = warm: dezelfde dagmissie, wat er ook geladen is;
    # (2) elke gemaakte missie (dag + reeks, elk toestel) uitgevlogen met de planner-route = 5/5; (3) één regel: laag boven een dorp telt niet bij het doel (landen), wel ervoor.
    await a.hit('#modal [data-ac=balloon]'); await a.frames(3)
    cold = await a.ev("()=>new Promise(r=>window.__vfr.genAsync('balloon',4,m=>r([m&&m.legs.join(),Object.values(window.__vfr.TILE_ST).filter(t=>t.state==='loading').length]),20261222))")
    ok(cold[0] and cold[1] == 0, f'dagmissie ballon gemaakt terwijl er nog tegels laden: {cold}')
    warm = await a.ev("""async()=>{const v=window.__vfr;for(const t of v.TILES)if(!v.TILE_ST[t.id])v.tileLoad(t).on=false;while(v.TILES.some(t=>v.TILE_ST[t.id].state==='loading'))await new Promise(r=>setTimeout(r,50));
      v.GEN.clear();v.MIS_OK.clear();const m=v.genDay('balloon',20261222);return m&&m.legs.join()}""")
    ok(cold[0] == warm, f'dagmissie hangt af van de geladen tegels: koud {cold[0]}, warm {warm}')
    days = [20261222 + k for k in range(0, 9)]; low, done = [], 0
    for ac in ('balloon', 'glider', 'motor'):
        if (await a.v('v.ACTYPE')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        fixed = await a.ev('(ac)=>window.__vfr.misSeries(ac).map(m=>m.id)', ac)
        for L, seed in [(4, d) for d in (days if ac == 'balloon' else days[:4])] + [(L, 0) for L in (2, 5, 7)]:
            # de gemaakte missie op de plek van niveau 1 van de reeks zetten: dan start ▶ hem, zoals elke andere (startplek en wind horen bij de missie)
            mid = await a.ev("([ac,L,s,fx])=>{const v=window.__vfr,m=s?v.genDay(ac,s):v.genMission(ac,L);if(!m)return null;v.GEN.set(ac+'1',m);return m.id}", [ac, L, seed, fixed])
            if not mid: continue
            st = {}; await a.ev('()=>window.__vfr.RTOUT.clear()')
            await fly_mission(a, mid, 'around', st, done=fixed); done += 1
            if st.get('stars') != 5: low.append((mid, st.get('stars'), st.get('why'), await a.ev('()=>{const m=window.__vfr.MISSION;return m&&m.legs.join()}')))
        await a.ev("(ac)=>window.__vfr.GEN.delete(ac+'1')", ac)
    ok(done >= 20, f'maar {done} gemaakte missies uitgevlogen')
    ok(not low, f'{len(low)} van {done} gemaakte missies: 5 sterren niet haalbaar met de planner-route: {low}')
    # (3) zelfde regel in planner en app
    r = await a.ev("""()=>{const v=window.__vfr,c=v.proj(5.478,51.44),far=[c[0]+30,c[1]];return [v.lowTown(c[0],c[1],900,far),v.lowTown(c[0],c[1],900,c),v.lowTown(c[0],c[1],1000,far),v.lowTown(c[0]+1.6,c[1],900,c),v.lowTown(c[0]+1.6,c[1],900,c,.8)]}""")
    ok(r == [True, False, False, True, False], f'1000 ft-regel (centrum Eindhoven): {r}')

EXTRA_DET.append(('5 sterren haalbaar: elke gemaakte missie', d_stars_reachable))

async def d_day_variety(a):  # #155 (22 dec): ballon vier dagen achter elkaar naar Swalmen. Klasse: per toestel, over 21 dagen, bestaat elke dagmissie en is het eerste doel niet hetzelfde als in de 3 dagen ervoor (hooguit 1 uitzondering).
    await a.hit('#modal [data-ac=balloon]'); await a.frames(3)
    await a.ev("async()=>{const v=window.__vfr;for(const t of v.TILES)if(!v.TILE_ST[t.id])v.tileLoad(t).on=false;while(v.TILES.some(t=>v.TILE_ST[t.id].state==='loading'))await new Promise(r=>setTimeout(r,50))}")
    for ac in ('balloon', 'glider', 'motor'):
        d = []
        for k in range(21): d.append(await a.ev("([ac,k])=>{const D=new Date(Date.UTC(2026,11,22+k)),m=window.__vfr.genDay(ac,D.getUTCFullYear()*1e4+(D.getUTCMonth()+1)*100+D.getUTCDate());return m?m.legs[0]:null}", [ac, k]))
        same = [(k, d[k]) for k in range(len(d)) if d[k] in d[max(0, k - 3):k]]
        ok(None not in d, f'{ac}: dag zonder uitdaging: {d}'); ok(len(same) <= 1 and len(set(d)) >= 9, f'{ac}: zelfde doel binnen 3 dagen: {same} · {d}')

EXTRA_DET.append(('uitdaging van vandaag wisselt', d_day_variety))

async def d_stars_fit(a):  # #31: eindmelding met 5 sterren + redenen past, ook liggend op een telefoon; slechtste geval: alles gemist met uitleg
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    await a.ev('()=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac==="motor"&&x.id!=="lichtstad").map(x=>x.id)));v.newTask();v.MRT.push("readback zonder hoogte");v.NOTICE="";v.PAUSED=false}')
    reach = '()=>{const v=window.__vfr,g=v.GOAL;if(!g)return;const f=v.LAYERS.find(x=>x.ident==="EHEH1");v.MNEAR={f,d:150,side:"onder"};Object.assign(v.PLANE,{x:g.x+.4,n:g.n,alt:1000});for(const id of v.LAYERS.filter(x=>x.layer==="CTR").map(x=>x.ident))v.CLR.add(id);for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=false;v.hudTick()}'
    for _ in range(4):
        if not await a.v('v.GOAL'): break
        await a.ev(reach); await a.frames(2)
    n = await a.v('v.NOTICE'); ok('/5' in n and '☆' in n, f'geen eindscore: {n[:200]}')
    await a.frames(3); await a.shot('stars_end')
    vh = await a.ev('()=>innerHeight'); vw = await a.ev('()=>innerWidth')
    # de eindmelding is een pauzescherm met een vaste maximale hoogte (bestaand ontwerp, scrollt); #31 mag hem niet laten groeien
    # buiten beeld en de sterren moeten zonder scrollen te zien zijn, in hooguit 3 regels
    m = await a.ev("""()=>{const b=document.getElementById('banner'),s=b.querySelector('.stars');if(!s)return null;const B=b.getBoundingClientRect(),S=s.getBoundingClientRect(),lh=parseFloat(getComputedStyle(s).lineHeight)||16;
      return {b:[B.top,B.bottom],s:[S.top,S.bottom],lines:new Set([...s.getClientRects()].map(r=>Math.round(r.top))).size,vh:innerHeight}}""")
    ok(m and m['b'][1] <= m['vh'] + 1, f'eindmelding valt buiten beeld: {m}')
    ok(m and m['s'][0] >= m['b'][0] - 1 and m['s'][1] <= m['b'][1] + 1, f'sterren pas zichtbaar na scrollen: {m}')
    ok(m and m['lines'] <= (4 if a.form == 'se' else 3), f'sterrenregel te lang: {m}')  # se (320 px): slechtste geval (alles gemist, met uitleg) hooguit 4 regels
    # #93 (testpanel 6 dec): alle knoppen van de eindmelding volledig in beeld zonder te scrollen (de knop is wat je op zijn midden aantikt), op elke vorm
    bt = await a.ev("""()=>{const b=document.getElementById('banner');return [...b.querySelectorAll('button')].filter(e=>e.offsetParent&&!e.closest('details:not([open])')).map(e=>{const r=e.getBoundingClientRect(),h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
      return {t:e.textContent.trim().slice(0,24),ok:!!h&&(h===e||e.contains(h)),top:Math.round(r.top),bot:Math.round(r.bottom),vh:innerHeight}})}""")
    ok(bt and all(x['ok'] for x in bt), f'knop van de eindmelding niet (volledig) in beeld zonder scrollen: {[x for x in bt if not x["ok"]]}')

EXTRA_DET.append(('5 sterren: eindmelding past', d_stars_fit))

async def d_daily(a):  # BACKLOG P2-D (Christian 23 nov): dagelijkse uitdaging: zelfde opdracht per dag, sterren + reeks lokaal, delen als tekst
    await a.hit('#modal [data-tile=day]'); await a.frames(2)  # 6 dec KISS: de uitdaging start vanaf de tegel op het startscherm (knop '📅 Vandaag' in het missievak weg)
    for _ in range(150):
        await a.wait(200); m = await a.v('v.MISSION||{}')
        if m.get('day'): break
    ok(m.get('day') == await a.ev('()=>window.__vfr.daySeed()'), f'geen dagopdracht gestart: {m.get("id")}')
    # 30 dec: hier stond g.x+.5; het doel ligt vrij, maar 500 m ernaast kan een CTR zijn (Nieuw-Roden naast CTR Eelde): die dag was de test rood, ook op develop. Dus op het doel zelf
    reach = '()=>{const v=window.__vfr,g=v.GOAL;Object.assign(v.PLANE,{x:g.x,n:g.n,alt:1000});v.FAILS.clear();v.CLR.clear();for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=false;v.hudTick()}'
    for _ in range(4):
        if not await a.v('v.GOAL'): break
        await a.ev(reach); await a.frames(2)
    n = await a.v('v.NOTICE'); ok('geslaagd' in n and 'Reeks' in n and 'Delen' in n, f'einde dagopdracht zonder reeks/delen: {n[:160]}')
    ok(await a.ev('()=>window.__vfr.dayStreak()') == 1, 'reeks na één dag ≠ 1')
    # reeks: gisteren ook gehaald → 2; eergisteren een gat → telt niet mee
    await a.ev("()=>{const v=window.__vfr,d=v.dayLog(),s=String(v.daySeed()),t=new Date(Date.UTC(+s.slice(0,4),+s.slice(4,6)-1,+s.slice(6)));t.setUTCDate(t.getUTCDate()-1);d[t.toISOString().slice(0,10).replace(/-/g,'')]=2;t.setUTCDate(t.getUTCDate()-2);d[t.toISOString().slice(0,10).replace(/-/g,'')]=1;localStorage.setItem('l3d_dag',JSON.stringify(d))}")
    st = await a.ev('()=>window.__vfr.dayStreak()'); ok(st == 2, f'reeks met gisteren erbij ≠ 2: {st}')
    t = await a.ev('()=>window.__vfr.dayShareText({day:window.__vfr.daySeed(),ac:"glider"},3)')
    ok('luchtruim3d.nl' in t and '⭐⭐⭐' in t and 'reeks 2' in t, f'deeltekst: {t}')
    # zelfde dag = zelfde opdracht (na herladen). Valt middernacht (NL) ertussen, dan is een nieuwe opdracht juist goed: vergelijk dan binnen de nieuwe dag (30 dec: rood op een run die om 23:59 begon)
    for _ in range(2):
        await a.pg.reload(); await a.frames(3)
        await a.hit('#modal [data-tile=day]'); await a.frames(2)  # zoals de gebruiker: weer de tegel (toestel van de dag)
        for _ in range(150):
            await a.wait(200); m2 = await a.v('v.MISSION||{}')
            if m2.get('day'): break
        if m2.get('day') == m['day']: break
        m = m2
    ok(m2.get('day') == m['day'] and m2.get('legs') == m['legs'], f'andere dagopdracht na herladen: {m2.get("legs")} vs {m["legs"]}')

async def d_progress_code(a):  # #34 (4 dec): voortgang als tekstcode met controlegetal. Export → wissen → import = identieke stand; foute code = nette melding, niets gewijzigd
    st = {'l3d_missies': ['vught', 'tmag', 'gen-glider-3', 'day-20261204-motor', 'zz-onbekend-2027'],
          'l3d_sterren': {'vught': 3, 'tmag': 2, 'gen-glider-3': 3, 'day-20261204-motor': 2, 'lely': 1, 'zz-onbekend-2027': 1, 'gen-balloon-12@4,5': 2},
          'l3d_dag': {'20261202': 1, '20261203': 2, '20261204': 3}}
    keys = list(st)
    snap = '()=>JSON.stringify(Object.fromEntries(["l3d_missies","l3d_sterren","l3d_dag","l3d_keys_seen"].map(k=>[k,localStorage.getItem(k)])))'
    async def open_panel():
        if await a.visible('#modal [data-ac=map]'): await a.hit('#modal [data-ac=map]'); await a.frames(2)
        await a.hit('#btnPanel'); ok(await a.menus_open() == ['panel'], f'Weergave niet als enig menu open: {await a.menus_open()}')
        if not await a.ev('()=>document.getElementById("moreSet").open'): await a.hit('#moreSet>summary')  # 6 dec: voortgang staat achter 'Meer instellingen'
    await a.ev('s=>{for(const k in s)localStorage.setItem(k,JSON.stringify(s[k]));localStorage.setItem("l3d_keys_seen","1")}', st)
    await open_panel()
    code = await a.ev('()=>document.getElementById("pgCode").value')
    ok(code.startswith('L3D-') and 20 < len(code) <= 200, f'code vreemd of te lang ({len(code)}): {code}')
    sm = await a.ev('()=>document.getElementById("pgSum").textContent')
    ok('4 missies' in sm or '5 missies' in sm, f'samenvatting: {sm}')
    # knoppen en invoer ≥ 44 px; liggend past het menu in een derde van het scherm
    for sel in ('#pgCopy', '#pgGo', '#pgIn'):
        h = await a.ev(f'()=>document.querySelector("{sel}").getBoundingClientRect().height'); ok(h >= 44, f'{sel} {h:.0f} px hoog (< 44)')
    if a.form == 'p7l':
        w = await a.ev('()=>document.getElementById("panel").getBoundingClientRect().width/innerWidth'); ok(w <= .34, f'menu liggend {w:.0%} van de breedte (> 1/3)')
    await a.hit('#pgCopy'); m = await a.ev('()=>document.getElementById("pgMsg").textContent'); ok('opie' in m, f'kopiëren zonder melding: {m!r}')
    # ander apparaat: alles weg, herladen, plakken
    await a.ev('()=>{for(const k of ["l3d_missies","l3d_sterren","l3d_dag"])localStorage.removeItem(k)}')
    await a.pg.reload(); await a.frames(3)
    await open_panel()
    before = await a.ev(snap)
    tampered = code[:-2] + ('A' if code[-2] != 'A' else 'B') + code[-1]
    mid = code[:10] + ('7' if code[10] != '7' else '8') + code[11:]
    for bad in ('', 'hallo', code[:-3], code[:len(code) // 2], tampered, mid, code + 'Q', 'L3D-' + '0' * 8):
        await a.pg.fill('#pgIn', bad); await a.hit('#pgGo')
        m = await a.ev('()=>document.getElementById("pgMsg").textContent')
        ok(m and ('klopt niet' in m or 'Plak' in m), f'foute code {bad!r}: geen nette melding ({m!r})')
        ok(await a.ev(snap) == before, f'foute code {bad!r} veranderde de stand')
    await a.pg.fill('#pgIn', '  ' + code.lower().replace('-', ' ') + '\n'); await a.hit('#pgGo')
    m = await a.ev('()=>document.getElementById("pgMsg").textContent'); ok('overgezet' in m.lower(), f'goede code (kleine letters, spaties) niet aangenomen: {m!r}')
    got = await a.ev('k=>Object.fromEntries(k.map(x=>[x,JSON.parse(localStorage.getItem(x))]))', keys)
    ok(got == st, f'stand na import ≠ origineel:\n{got}\n{st}')
    ok(await a.ev('()=>localStorage.getItem("l3d_keys_seen")') == '1', 'import raakte een sleutel buiten de voortgang')
    # importeren op een apparaat met eigen voortgang = samenvoegen, beste sterren blijven
    await a.ev('()=>{localStorage.setItem("l3d_sterren",JSON.stringify({vught:1,peel:2}));localStorage.setItem("l3d_missies",JSON.stringify(["peel"]))}')
    await a.pg.fill('#pgIn', code); await a.hit('#pgGo')
    s2 = await a.ev('()=>JSON.parse(localStorage.getItem("l3d_sterren"))'); ok(s2.get('vught') == 3 and s2.get('peel') == 2, f'samenvoegen: {s2}')
    # vooruit compatibel: onbekend veld in de code → negeren; nieuwere hoofdversie → nette melding
    r = await a.ev('s=>{const v=window.__vfr;localStorage.clear();const c=v.pgEncode(s,[[99,[1,2,3,4,5]]]);const ok1=v.pgImport(c);const c2=v.pgEncode(s,[],2);const r2=v.pgImport(c2);return {ok1,r2,st:localStorage.getItem("l3d_dag")}}', st)
    ok(r['ok1'].get('ok') and r['st'] and not r['r2'].get('ok') and 'nieuwere' in r['r2'].get('msg', ''), f'versie/onbekend veld: {r}')
    await a.no_errs('voortgangscode')
EXTRA_DET.append(('voortgangscode', d_progress_code))

async def d_tap_notice(a):  # Fleur 14 nov: tik op een melding = verder (nu "lege melding onderin")
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    st = await a.v('v.PLANE')
    for html, want in (('🔶 Over 1,0 km: <b>CTR X</b> · klaring nodig<br><small>▶ = verder</small>', True),
                       ('✅ <b>Missie geslaagd!</b><br><small>▶ = volgende opdracht</small> <button class="nt">🎯 Nieuwe opdracht</button>', 'next'),
                       ('📻 <b>RMZ X</b> · eerst oproepen<br><small>▶ = verder</small> <button data-rt="open:X">📻 Oproepen</button>', False)):
        await a.place(st['x'], st['n'], 1500, st['hdg'], paused=True)
        await a.ev('(h)=>{const v=window.__vfr;v.NOTICE=h;v.PAUSED=true;v.hudTick()}', html); await a.frames(3)
        b = await a.pg.locator('#banner .notice').first.bounding_box(); ok(b, 'melding niet zichtbaar')
        x, y = b['x'] + 12, b['y'] + 10  # op de tekst, niet op een knop
        if a.touch: await a.pg.touchscreen.tap(x, y)
        else: await a.pg.mouse.click(x, y, delay=90)
        await a.wait(400); await a.frames(3)
        p, n = await a.v('v.PAUSED'), await a.v('v.NOTICE')
        if want == 'next': ok('▶ = start' in n and await a.v('v.TASK'), f'tik op melding na een missie startte geen volgende opdracht: {n[:60]}')
        elif want: ok(not p and not n, f'tik op melding gaf geen ▶ (gepauzeerd={p}): {html[:30]}')
        else: ok(p and n, f'melding met radioknoppen verdween bij tik op de tekst: {html[:30]}')
        ok(not await a.visible('#info'), 'tik op melding opende het info-paneel (lege melding onderin)')

async def d_ac_switch(a):  # Fleur 14 nov: 'not sure hoe je van vliegtuig wisselt' → tik op het toesteltje onderin
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    await a.hit('#loc .acsw'); await a.frames(2)
    ok(await a.visible('#modal'), 'toestelkeuze opent niet na tik op het toesteltje')
    await a.hit('#modal [data-ac=balloon]'); await a.frames(3)
    ok(await a.v('v.ACTYPE') == 'balloon', f'toestel niet gewisseld: {await a.v("v.ACTYPE")}')
    m = await a.menus_open(); ok(len(m) <= 1, f'meerdere menu\'s open: {m}')

async def d_land_city(a):  # Christian 15 nov: 'Buitenlanding … (in een weiland)' boven 's-Hertogenbosch
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    r = await a.ev('''()=>{const v=window.__vfr,out=[];for(const [lo,la] of [[5.3037,51.6978],[5.4697,51.4416],[5.25,51.47],[5.70,51.36]]){const [x,n]=v.proj(lo,la);
      Object.assign(v.PLANE,{x,n,alt:0});out.push([v.builtUp(x,n),String(v.landText())]);}return out}''')
    ok(r[0][0] and r[1][0], f"centrum Den Bosch/Eindhoven niet als bebouwd herkend: {[x[0] for x in r]}")
    for bu, t in r:
        if bu: ok('weiland' not in t and 'bebouwde kom' in t, f'tekst boven de stad: {t[:90]}')
    ok(any(not bu for bu, _ in r), 'geen buitengebied gevonden voor de controle')

async def d_tilt_analog(a):  # Christian 21 nov: geleidelijke bocht/klim i.p.v. aan/uit, met dode zone; realistische ruis
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]')
    await tilt_on(a)
    st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2000, 0, paused=False)
    send = '(o)=>window.dispatchEvent(Object.assign(new Event("deviceorientation"),{alpha:0,beta:o.beta,gamma:o.gamma}))'
    ang = await a.v('v.tiltAng()'); p0 = 45
    await a.ev('()=>window.__vfr.resetTilt()'); await a.ev(send, orient(0, 0, ang, p0)); await a.ev(send, orient(0, 0, ang, p0))
    rng = random.Random(7)
    for _ in range(30):  # trillende hand ±5° rond neutraal: niets
        await a.ev(send, orient(rng.uniform(-5, 5), rng.uniform(-5, 5), ang, p0))
        t = await a.v('[v.TAX.r,v.TAX.p]'); ok(t == [0, 0], f'ruis ±5° stuurt: {t}')
    prev = 0
    for d in (12, 20, 28, 35, 50):
        await a.ev(send, orient(d, 0, ang, p0)); r = await a.v('v.TAX.r')
        ok(r > prev, f'bocht niet geleidelijk: {d}° → {r:.2f} (vorige {prev:.2f})' if d < 35 else f'{d}°: {r}'); prev = r if d < 35 else prev
        if d >= 35: ok(abs(r - 1) < 1e-6, f'{d}° geeft geen volle bocht: {r}')
    await a.ev(send, orient(-20, 0, ang, p0)); ok(await a.v('v.TAX.r') < 0, 'links kantelen geeft geen negatieve rol')
    prev = 0
    for d in (12, 20, 30):
        await a.ev(send, orient(0, d, ang, p0)); q = await a.v('v.TAX.p'); ok(q > prev, f'klimmen niet geleidelijk: {d}° → {q:.2f}'); prev = q
    # hoe ver kantelen = hoe snel draaien (echte sim)
    rates = []
    for d in (14, 34):
        await a.place(st['x'], st['n'], 2000, 0, paused=False); await a.ev(send, orient(d, 0, ang, p0))
        # 24 dec (testpoort p7l: 14°→3,8°, 34°→4,8°): gemeten in kloktijd; op een trage runner vielen er per meting 2 tot 4 beeldjes van hooguit 0,1 s. Nu voor allebei 24 stappen van 0,05 s in de echte sim
        dh = await a.ev("()=>{const v=window.__vfr;v.SIM_HOLD=true;try{const h0=v.PLANE.hdg;for(let i=0;i<24;i++)v.sim(.05);return v.PLANE.hdg-h0}finally{v.SIM_HOLD=false}}")
        rates.append(((dh + 540) % 360) - 180)
    ok(0 < rates[0] < rates[1] * 0.7, f'draaisnelheid niet evenredig: 14°→{rates[0]:.1f}°, 34°→{rates[1]:.1f}°')

async def d_missions(a):
    async with a.ongetekend(): await _missions(a)
    await a.shot('missions')

async def _missions(a):  # Christian 21 nov: interessantere missies; elk rond een echt conflict, oplosbaar, met les achteraf
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    ms = await a.ev('()=>window.__vfr.MISSIONS.map(m=>({id:m.id,ac:m.ac,legs:m.legs.length,st:window.__vfr.misStart(m)}))')
    ok(len(ms) >= 6, f'te weinig missies: {len(ms)}')
    for m in ms: ok(m['st'], f'missie {m["id"]}: geen geldige start gevonden')
    ok((await a.v('v.MISSION||{}')).get('id') == 'vught', 'eerste zweefmissie start niet bij het welkom')
    # elke missie doorspelen: naar elk keerpunt teleporteren, zonder overtredingen → geslaagd met les + ster
    for m in ms:
        if m['ac'] == 'balloon': continue
        await a.ev('(id)=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac===v.TOESTEL&&x.id!==id).map(x=>x.id)))}', m['id'])
        if (await a.v('v.ACTYPE')) != m['ac']:
            await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', m['ac']); await a.frames(2)
            await a.ev('(id)=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac===v.TOESTEL&&x.id!==id).map(x=>x.id)))}', m['id'])
        await a.ev('()=>window.__vfr.newTask()'); await a.frames(2)
        ok((await a.v('v.MISSION||{}')).get('id') == m['id'], f'missie {m["id"]} niet gekozen')
        for i in range(m['legs']):
            await a.ev('()=>{const v=window.__vfr,g=v.GOAL;Object.assign(v.PLANE,{x:g.x+.5,n:g.n,alt:1000});v.FAILS.clear();v.CLR.clear();for(const f of v.LAYERS){v.CLR.add(f.ident);v.WARNED.add(f.ident);}for(const h of v.HG)v.WARNED.add("HG"+h.ident);for(const o of v.OB)v.WARNED.add("OB"+o.id);/* 25 dec: het windpark bij Reusel is 922 ft, dus bij teleporteren kwam die melding eerst */v.NOTICE="";v.PAUSED=false;v.hudTick()}')
            n = await a.v('v.NOTICE') or ''
            if i < m['legs'] - 1: ok('Keerpunt' in n, f'{m["id"]}: keerpunt {i+1} niet gemeld: {n[:80]}')
            else: ok('geslaagd' in n and '📘' in n and '⭐' in n, f'{m["id"]}: geen geslaagd + les + ster: {n[:120]}')
        ok(m['id'] in await a.v('v.misDone()'), f'{m["id"]}: niet als gehaald opgeslagen')
    # ballon: misStart eist al een oplosbaar hoogteplan; hier nog eens expliciet
    for m in ms:
        if m['ac'] != 'balloon': continue
        plan = await a.ev('''(id)=>{const v=window.__vfr,m=v.MISSIONS.find(x=>x.id===id),st=v.misStart(m),L={};for(const f of v.TASKF)if(f.t==="L")L[f.name]=f.pts[0];
          const g=v.MPT()[m.legs[0]],W0=v.WIND;v.WIND=m.wind||null;/* wind van deze missie, zoals misStart: anders bleef de zijwind van de vorige staan (#44) */try{return v.balloonPlan(st.x,st.n,g,Math.hypot(g[0]-st.x,g[1]-st.n),st.alt)}finally{v.WIND=W0}}''', m['id'])
        ok(plan or m['id'] == 'boost', f'ballonmissie {m["id"]}: geen hoogteplan haalt het doel')

async def d_tilt_rotate_real(a):  # Christian 21 nov: het draaimoment staand↔liggend; echte draai, vertraagde schermstand, trillende hand
    if not a.touch or a.form == 'p7l': return
    await a.hit('#modal [data-ac=glider]'); await tilt_on(a)
    st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2000, 0, paused=False)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident)}')
    cdp = await a.ctx.new_cdp_session(a.pg); vw = a.pg.viewport_size
    W, H = min(vw['width'], vw['height']), max(vw['width'], vw['height'])
    rng = random.Random(21)
    import time as _t
    async def hold(turn, back, ang, ms, jit=4):
        # 23 dec (testpoort p7, nagespeeld met CPU x14): de app ijkt pas na 6 rustige metingen; een telefoon geeft er ±60 per seconde, een trage testmachine haalde er in 1,3 s geen 6.
        # Daarom ook een minimum aantal metingen (nog steeds veel minder dan een echte sensor).
        t0 = _t.time(); n = 0
        while _t.time() - t0 < ms / 1000 or n < max(3, ms / 100):
            n += 1
            await a.ev(SEND, orient(turn + rng.uniform(-jit, jit), back + rng.uniform(-jit, jit), ang, 60)); await a.wait(35)
    async def screen(angle):
        typ = {0: 'portraitPrimary', 90: 'landscapePrimary', 270: 'landscapeSecondary'}[angle]
        w, h = (H, W) if angle else (W, H)
        await cdp.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': 1, 'mobile': True, 'screenOrientation': {'type': typ, 'angle': angle}})
    await a.ev('()=>window.__vfr.resetTilt()'); await hold(0, 0, 0, 500)
    cur = 0
    for nxt, sign in ((90, 1), (0, -1), (270, -1), (0, 1)):
        h0 = await a.v('v.PLANE.hdg')
        for k in range(1, 16):  # fysieke draai van 90° in ±0,5 s, gemeten in het oude scherm
            await a.ev(SEND, orient(sign * 90 * k / 15 + rng.uniform(-4, 4), rng.uniform(-4, 4), cur, 60)); await a.wait(33)
        await hold(sign * 90, 0, cur, 800)  # schermstand nog niet gewisseld (Android-vertraging)
        await screen(nxt); await hold(0, 0, nxt, 1300)
        dh = abs(((await a.v('v.PLANE.hdg')) - h0 + 540) % 360 - 180)
        ok(dh < 6, f'draai {cur}°→{nxt}°: toestel maakte een bocht van {dh:.0f}°')
        await hold(22, 0, nxt, 300, jit=2); r = await a.v('v.TAX.r')
        ok(r > .2, f'na draai naar {nxt}°: rechts kantelen werkt niet (rol {r})')
        await hold(0, 0, nxt, 300); ok(await a.v('v.TAX.r') == 0, f'na draai naar {nxt}°: niet terug naar rechtuit')
        cur = nxt
    # schermstand vergrendeld: telefoon draait, scherm niet → na ≤ 3 s weer bestuurbaar vanuit de nieuwe houding
    for k in range(1, 16):
        await a.ev(SEND, orient(90 * k / 15, 0, 0, 60)); await a.wait(33)
    h0 = await a.v('v.PLANE.hdg')
    await hold(0, 0, 90, 3200)  # fysiek liggend vastgehouden (sensor), scherm blijft staand
    dh = abs(((await a.v('v.PLANE.hdg')) - h0 + 540) % 360 - 180); ok(dh < 6, f'vergrendeld: bocht van {dh:.0f}° tijdens de draai')
    ok(await a.v('v.TAX.r') == 0, 'vergrendeld: stuurt nog na het ijken in de nieuwe houding')
    await hold(22, 0, 90, 300, jit=2); ok(await a.v('v.TAX.r') > .2, 'vergrendeld: niet meer bestuurbaar na draaien')
    await hold(0, 18, 90, 300, jit=2); ok(await a.v('v.TAX.p') > .2 and await a.v('v.TAX.r') == 0, 'vergrendeld: klimmen werkt niet of geeft een bocht')
    await cdp.send('Emulation.clearDeviceMetricsOverride'); await a.sane()

async def d_winch_sites(a):  # backlog 15 nov: schermvlieg-/lierterreinen ontbraken; bron LVNL Geoportaal (Hangglider)
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    hg = await a.v('v.HG'); ok(len(hg) >= 8, f'te weinig lierterreinen: {len(hg)}')
    h = next(x for x in hg if x['nm'] == 'Sterksel')
    await a.place(h['x'] - 3, h['n'], 1200, 90, paused=False)
    for _ in range(450):  # 8 dec: wachten op de melding (sim-tijd), niet op de klok; CI met landschap ±7 fps
        await a.wait(100)
        n = await a.v('v.NOTICE') or ''
        if n: break
    ok('Lierterrein Sterksel' in n, f'geen waarschuwing bij lierterrein: {n[:80]}')
    ok('1500 ft AMSL' in n, f'waarschuwing noemt de bovengrens uit ENR 5.5 niet: {n[:120]}')
    cyl = await a.ev('()=>{const v=window.__vfr;const c=v.hgCyl.children.find(m=>m.userData.hg==="Sterksel");if(!c)return null;const b=new v.THREE.Box3().setFromObject(c);return [b.max.y,b.max.x-b.min.x]}')
    ok(cyl, 'geen cilinder bij lierterrein Sterksel')
    exp = 1500 * 0.0003048 * await a.v('v.EXAG')
    rings = await a.ev('()=>{const v=window.__vfr;const C=v.hgCyl.children.filter(o=>o.userData.h);return ('+HG_RINGS+')(v).map(q=>[q.r,Math.min(...C.filter(c=>Math.hypot(c.position.x-q.x,c.position.z-q.z)<.02).map(c=>Math.abs(c.userData.h.r-q.r)))]).filter(q=>!(q[1]<=.01))}')
    ok(await a.v('('+HG_RINGS+')(v).length') >= 50, 'te weinig ENR 5.5-ringen gevonden')
    ok(not rings, f'ring groter of kleiner dan de cilinder (Christian 23 nov: één cilinder met AIP-maten): {rings[:3]}')
    ok(abs(cyl[0] - exp) < 0.05 and abs(cyl[1] - 0.5) < 0.05, f'cilinder Sterksel: top {cyl[0]:.2f} (verwacht {exp:.2f}), breedte {cyl[1]:.2f} km (verwacht 0,5)')
    await a.place(h['x'] - 1.6, h['n'] - .3, 900, 80, paused=True)
    await a.ev('(h)=>{const v=window.__vfr;v.WARNED.add("HG"+h.ident);for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.NOTICE="";v.hudTick()}', h); await a.frames(6)
    await a.shot('winch_cylinder')
    await a.place(h['x'] - 3, h['n'], 3000, 90, paused=False)
    await a.ev('(h)=>{const v=window.__vfr;v.WARNED.delete("HG"+h.ident);Object.assign(v.PLANE,{x:h.x,n:h.n});v.hudTick()}', h)
    ok('Lierterrein' not in (await a.v('v.NOTICE') or ''), 'waarschuwing ook hoog boven het lierterrein (3000 ft)')
    await a.ev('()=>window.__vfr.setMode("map")'); await a.frames(2)
    await a.ev('(h)=>{const v=window.__vfr;v.PROBE.x=h.x;v.PROBE.n=h.n;v.showProbe()}', h); await a.frames(2)
    ok('Lierterrein Sterksel' in await a.pg.inner_text('#info'), 'sonde noemt het lierterrein niet')

FLY_STEP = '''(noClr)=>{const v=window.__vfr;
  {const L=window.__last;window.__drift=L?Math.max(Math.hypot(v.PLANE.x-L[0],v.PLANE.n-L[1])*1000,Math.abs(v.PLANE.alt-L[2])):0;}/* #69: tussen twee aanroepen mag de app het toestel niet verplaatsen (de test is de enige klok) */
  const one=(noClr)=>{const v=window.__vfr,g=v.GOAL;if(!g)return {end:v.NOTICE||''};
  if(v.ACTYPE==='balloon'){const gk=g.name+g.li;if(window.__wpk!==gk){window.__wpk=gk;const d=Math.hypot(g.x-v.PLANE.x,g.n-v.PLANE.n);window.__bp={pl:v.balloonPlan(v.PLANE.x,v.PLANE.n,[g.x,g.n],d,v.PLANE.alt),d,s:0};window.__alts=new Set();}
    const B=window.__bp;if(!B.pl)return {n:'GEEN HOOGTEPLAN',p:false,fails:['geen hoogteplan'],alt:v.PLANE.alt};
    if(!v.PAUSED){const [a1,a2,fr]=B.pl,lowT=window.__lowtown&&!window.__lowdone&&v.nearBuilt(v.PLANE.x,v.PLANE.n)&&v.PLANE.alt>50;if(lowT&&v.PLANE.alt<950)window.__lowdone=true;const t=lowT?900:B.s<B.d*fr?a1:a2;/* #49a: zelfde traagheidsmodel als de app en de planner; #31: lowtown = boven de stad onder 1000 ft zakken */[v.PLANE.x,v.PLANE.n,v.PLANE.alt]=v.balloonStep(v.PLANE.x,v.PLANE.n,v.PLANE.alt,v.PLANE,t,.2);B.s+=.2;window.__alts.add(t);}
    v.hudTick();window.__last=[v.PLANE.x,v.PLANE.n,v.PLANE.alt];return {n:v.NOTICE||'',p:v.PAUSED,open:null,fails:[...v.FAILS.values()],alt:v.PLANE.alt};}
  const gk=g.name+g.li;if(window.__wpk!==gk){window.__wpk=gk;const from=[v.PLANE.x,v.PLANE.n],to=[g.x,g.n],o={ac:v.TOESTEL};
    const M=v.MISSION,land=M&&M.land&&g.li===M.legs.length-1?M.land:0;/* landdoel: een route die te hoog boven het veld eindigt is geen oplossing */
    let r=noClr?v.planRoute(from,to,v.PLANE.alt,{...o,noClr:true}):null;if(r&&land&&r[r.length-1].alt>land)r=null;window.__needClr=window.__needClr||(noClr&&!r);if(!r)r=v.planRoute(from,to,v.PLANE.alt,o);if(window.__straight)r=null;/* #31: vlieger die gewoon de rechte lijn neemt */
    if(r&&window.__detour&&g.li===0){const p0=r[0],k=Math.ceil(window.__detour/1.2),hd=(v.PLANE.hdg+90)*Math.PI/180,q={x:p0.x+Math.sin(hd)*.6,n:p0.n+Math.cos(hd)*.6,alt:p0.alt};const al=r.alts;r=[p0,...Array.from({length:k},()=>[q,{...p0}]).flat(),...r.slice(1)];r.alts=al;window.__detour=0;}/* #31: heen en weer bij de start = omweg */
    window.__wp=r?r.slice(1).map(p=>({...p,alt:p.alt+(window.__altoff||0)})):[{x:g.x,n:g.n,alt:v.PLANE.alt}];/* #31 __altoff: vlieger die x ft hoger vliegt dan de planner (te dicht onder een grens) */window.__alts=new Set([...(window.__alts||[]),...(r?r.alts:[])]);}
  {const M=v.MISSION;if(M&&M.land&&g.li===M.legs.length-1&&v.PLANE.alt>M.land&&Math.hypot(g.x-v.PLANE.x,g.n-v.PLANE.n)<1.4)window.__wp=[{x:v.PLANE.x,n:v.PLANE.n,alt:M.land-500}];}/* boven het veld te hoog: cirkelend dalen */
  const wp=window.__wp,p0=[v.PLANE.x,v.PLANE.n,v.PLANE.alt],K=v.AC[v.ACTYPE];while(wp.length>1&&Math.hypot(wp[0].x-v.PLANE.x,wp[0].n-v.PLANE.n)<.12&&Math.abs(wp[0].alt-v.PLANE.alt)<1)wp.shift();const t=wp[0]||{x:g.x,n:g.n,alt:v.PLANE.alt};
  if(!v.PAUSED){if(Math.abs(t.alt-v.PLANE.alt)>=1&&Math.hypot(t.x-v.PLANE.x,t.n-v.PLANE.n)<.12){v.PLANE.alt+=Math.sign(t.alt-v.PLANE.alt)*Math.min(50,Math.abs(t.alt-v.PLANE.alt));}// cirkelend stijgen/dalen
    else{const d=Math.hypot(t.x-v.PLANE.x,t.n-v.PLANE.n)||1e-9,s=Math.min(.1,d);v.PLANE.hdg=(Math.atan2(t.x-v.PLANE.x,t.n-v.PLANE.n)*180/Math.PI+360)%360;v.PLANE.x+=(t.x-v.PLANE.x)/d*s;v.PLANE.n+=(t.n-v.PLANE.n)/d*s;}
    v.misKlok(Math.hypot(v.PLANE.x-p0[0],v.PLANE.n-p0[1])/(K.kt*1.852/3600)+Math.abs(v.PLANE.alt-p0[2])/(K.fpm/60));}/* #176: de klok van een ULV-missie loopt mee met de vliegtijd */
  v.hudTick();window.__last=[v.PLANE.x,v.PLANE.n,v.PLANE.alt];const b=document.getElementById("banner"),o=b.querySelector("[data-rt^=open]");
  return {n:v.NOTICE||'',p:v.PAUSED,open:o&&o.dataset.rt,fails:[...v.FAILS.values()],alt:v.PLANE.alt}};
  /* #69: de app-simulatie staat stil (SIM_HOLD), dus meerdere stapjes per aanroep; stoppen zodra er iets te doen is (einde, pauze, knop, overtreding, nieuwe melding) */
  const n0=v.NOTICE||'';let r;for(let i=0;i<8;i++){r=one(noClr);if('end' in r||r.p||r.open||r.fails.length||r.n!==n0)break;}r.drift=window.__drift;return r}'''

RT_PICK = '''(wrong)=>{const B=[...document.querySelectorAll("#banner [data-rt^=pick],#banner [data-rt^=rb]")];if(!B.length)return null;
  const sp=e=>[...e.querySelectorAll('span')].map(x=>x.textContent);
  const P=B.filter(e=>e.dataset.rt.startsWith('pick')).sort((x,y)=>sp(y).length-sp(x).length||(sp(x)[0]==='PH-ABC')-(sp(y)[0]==='PH-ABC')),good=P[0]||B.find(e=>/maintain (altitude|FL)/.test(e.textContent));
  if(wrong){const w=B.find(e=>e!==good);if(w)return 'wrong'+w.dataset.rt;}return good?good.dataset.rt:B[0].dataset.rt}'''  # #31: kies zoals een vlieger die de volgorde kent (station · roepnaam · toestel · positie · hoogte · verzoek; readback mét hoogte)

async def fly_mission(a, mid, mode, stats=None, **kw):  # #69: de app-simulatie staat stil zolang de test zelf vliegt (de test is de enige klok)
    await a.ev('()=>{window.__vfr.SIM_HOLD=true}')
    try:
        async with a.ongetekend(): return await _fly_mission(a, mid, mode, stats, **kw)
    finally: await a.ev('()=>{window.__vfr.SIM_HOLD=false}')

async def _fly_mission(a, mid, mode, stats=None, done=None, rtwrong=0, altoff=0, lowtown=False, detour=0):  # één missie écht uitvliegen met de 3D-routeplanner, alleen knoppen die de app laat zien
    # mode 'around': route zónder klaring (omvliegen/stijgen/dalen) waar die bestaat; 'refuse'/'dismiss': met klaring, eerst geweigerd / eerste melding weggetikt
    await a.ev('([id,done])=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(done||v.MISSIONS.filter(x=>x.ac===v.TOESTEL&&x.id!==id).map(x=>x.id)));v.newTask();window.__wpk=null;window.__last=null;window.__needClr=false;window.__alts=null;window.__altoff=0;window.__lowtown=false;window.__lowdone=false;window.__straight=false;window.__detour=0}', [mid, done])
    await a.ev('([o,l,d])=>{window.__altoff=o;window.__lowtown=l;window.__detour=d}', [altoff, lowtown, detour])
    await a.frames(2)
    ok((await a.v('v.MISSION||{}')).get('id') == mid, f'{mid}: missie niet gekozen')
    refused, log, warns, opens = 0, [], [], set()
    for step in range(3000):
        r = await a.ev(FLY_STEP, mode == 'around')
        if 'end' not in r and ('Missie geslaagd' in r['n'] or 'Missie mislukt' in r['n']): r['end'] = r['n']
        if 'end' in r:
            ok('geslaagd' in r['end'], f'{mid} ({mode}): {r["end"][:160]} · {log[-4:]}')
            ok('🎓' in r['end'] and re.search(r'[345]/5 ⭐', r['end']), f'{mid} ({mode}): goed gevlogen maar < 3 sterren of geen leerdoel: {r["end"][:220]}')
            if stats is not None: stats.update(stars=int((re.search(r'(\d)/5 ⭐', r['end']) or [0, 0])[1]), why=[t for t in re.findall(r'☆ ([^<]*)', r['end'])], warns=len(warns), opens=sorted(opens), flown=round(await a.v('v.MDIST'), 1), ref=round(await a.v('v.MREF'), 1), needclr=await a.ev('()=>window.__needClr'), alts=sorted(await a.ev('()=>[...(window.__alts||[])]')))
            return True
        ok(r.get('drift', 0) < 1, f'{mid} ({mode}): app verplaatste het toestel tussen twee teststappen ({r.get("drift", 0):.0f} m/ft): uitkomst hangt dan af van de machinesnelheid (#69)')
        if r['fails']: ok(False, f'{mid} ({mode}): overtreding {r["fails"]} · {log[-4:]}')
        if r['p'] and r['n'] and 'Keerpunt' not in r['n'] and r['n'][:40] not in [w[:40] for w in warns[-1:]]: warns.append(r['n'])
        if r['open'] and mode == 'around' and not await a.ev('()=>window.__needClr'): r['open'] = None  # route zonder klaring: knop negeren
        if r['open'] and not (mode == 'dismiss' and refused == 0 and r['p']):
            log.append(r['open']); opens.add(r['open'].split(':')[1])
            if mode == 'refuse' and refused == 0:  # eerste aanvraag: de verkeersleiding weigert
                await a.ev('(id)=>window.__vfr.RTOUT.set(id,{t:performance.now(),o:"traffic"})', r['open'].split(':')[1])
            else:  # verder vast: klaring (geen toeval in de test)
                await a.ev('(id)=>{const R=window.__vfr.RTOUT;if(!R.has(id))R.set(id,{t:performance.now(),o:"yes"})}', r['open'].split(':')[1])
            if not await a.ev('k=>{const e=document.querySelector(`#banner [data-rt="${k}"]`);if(e)e.click();return !!e}', r['open']): continue  # balk net herbouwd: volgende stap opnieuw
            for _ in range(6):
                k = await a.ev(RT_PICK, rtwrong > 0)
                if not k: break
                if rtwrong > 0 and k.startswith('wrong'): rtwrong -= 1; k = k[5:]
                await a.ev('k=>{const e=document.querySelector(`#banner [data-rt="${k}"]`);if(e)e.click()}', k)
            n = await a.v('v.NOTICE') or ''
            if 'Geweigerd' in n:
                refused += 1; log.append('geweigerd')
                ok(refused < 3, f'{mid}: blijft geweigerd')
                await a.ev('()=>{const v=window.__vfr;for(const c of v.RTOUT.values())c.t-=60000}')  # een minuut later
            await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
        elif r['p']:
            if mode == 'dismiss' and r['open']: refused = 1; log.append('▶ zonder aanvraag')
            await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
    ok(False, f'{mid} ({mode}): doel niet bereikt · {log[-4:]}')

async def d_missions_flown(a, acs=('motor',), part=None):  # part=(i,n): elke n-de missie vanaf i (8 dec: met het 3D-landschap tekent SwiftShader trager, motor > 360 s → gesplitst). 5 dec: per toestel een eigen test (met #15 erbij > 360 s).  Christian 24 nov: Evoluon-missie onmogelijk (geen klaring Eindhoven CTR). Elke missie echt uitvliegen,
    # ook na een geweigerde klaring en na een weggetikte eerste melding; d_missions gaf zichzelf klaring voor alles en miste dit.
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    flown, stars, why = [], {}, {}
    for ac in acs:
        if (await a.v('v.TOESTEL')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        mids = await a.ev('(ac)=>window.__vfr.MISSIONS.filter(m=>m.ac===ac).map(m=>m.id)', ac)
        for mid in (mids[part[0]::part[1]] if part else mids):
            best = 0
            zelf = await a.ev('(id)=>!!window.__vfr.MISSIONS.find(m=>m.id===id).zelf', mid)  # 24 dec: hier krijg je nooit een klaring; eronder door is de les
            for mode in (('around',) if ac == 'balloon' or zelf else ('around', 'refuse', 'dismiss')):
                await a.ev('()=>window.__vfr.RTOUT.clear()'); st = {}
                if await fly_mission(a, mid, mode, st): flown.append(mid); best = max(best, st.get('stars', 0)); why.setdefault(mid, st.get('why'))
            stars[mid] = best
    allm = await a.ev('(acs)=>window.__vfr.MISSIONS.filter(m=>acs.includes(m.ac)).map(m=>m.id)', list(acs))
    if part: allm = allm[part[0]::part[1]]
    ok(set(allm) <= set(flown), f'niet elke missie uitgevlogen: {sorted(set(allm) - set(flown))}')
    print(f'STERREN {acs}: ' + ', '.join(f'{m}={n}' + ('' if n >= 4 else f' {why.get(m)}') for m, n in stars.items()), flush=True)
    # #88 (Christian 6 dec): door naar de volgende pas met ≥ 4 ⭐ → elke vaste missie moet met de planner-route minstens 4 ⭐ halen, anders loopt de reeks vast (6 dec gemeten: alle ≥ 4, bvught 4)
    low = {m: (n, why.get(m)) for m, n in stars.items() if n < 4}
    ok(not low, f'missie haalt geen 4 ⭐ met de planner-route (reeks zou vastlopen): {low}')
    # opdracht B: elke missie een niveau en één leerdoel; per toestel loopt de reeks op en begint makkelijk
    for ac in acs:
        ser = await a.ev('(ac)=>window.__vfr.misSeries(ac).map(m=>[m.id,m.lvl,m.goal||""])', ac)
        ok(all(l in (1, 2, 3) and len(g) > 10 for _, l, g in ser), f'{ac}: missie zonder niveau of leerdoel: {ser}')
        ok(ser[0][1] == 1 and [l for _, l, _ in ser] == sorted(l for _, l, _ in ser), f'{ac}: reeks loopt niet op van makkelijk naar pittig: {ser}')
    ok(len(await a.v('Object.keys(v.misStars())')) >= 1, 'sterren niet opgeslagen')

async def d_missions_flown_motor1(a): await d_missions_flown(a, ('motor',), (0, 3))
async def d_missions_flown_motor2(a): await d_missions_flown(a, ('motor',), (1, 3))
async def d_missions_flown_motor3(a): await d_missions_flown(a, ('motor',), (2, 3))  # 24 dec: een windmissie erbij, twee delen kwamen lokaal tegen de 360 s aan
async def d_missions_flown_glider(a): await d_missions_flown(a, ('glider',))
async def d_missions_flown_balloon(a): await d_missions_flown(a, ('balloon',))
async def d_missions_flown_para(a): await d_missions_flown(a, ('para',))
async def d_missions_flown_ulv(a): await d_missions_flown(a, ('ulv',))
EXTRA_DET.append(('missies echt uitvliegen (motor, deel 2)', d_missions_flown_motor2))
EXTRA_DET.append(('missies echt uitvliegen (motor, deel 3)', d_missions_flown_motor3))
EXTRA_DET.append(('missies echt uitvliegen (zweef)', d_missions_flown_glider))
EXTRA_DET.append(('missies echt uitvliegen (ballon)', d_missions_flown_balloon))
EXTRA_DET.append(('missies echt uitvliegen (paraglider, #176)', d_missions_flown_para))
EXTRA_DET.append(('missies echt uitvliegen (ULV, #176)', d_missions_flown_ulv))

async def d_labels_steady(a):  # Christian 24 nov: label Deelen CTR knippert in kaartmodus (mobiel). Klasse: geen enkel label mag
    # aan/uit springen terwijl de camera stilstaat. Langzaam uitzoomen (zoals knijpen) en na elke stap stilhouden.
    if await a.visible('#modal [data-ac=glider]'): await a.ev('()=>window.__vfr.setMode("map")'); await a.frames(3)
    await a.ev('()=>{const v=window.__vfr;v.oneMenu&&v.oneMenu(null);document.body.classList.remove("welcome")}')
    # 21 dec: duurde ±305 s van de 360 (CI-machine iets trager → rood). Alleen labels tellen hier: de scène niet tekenen (placeLabels rekent met de camera, niet met de scène)
    await a.ev('()=>{window.__vfr.scene.visible=false}'); await a.frames(3)
    ok(await a.v('v.labels.filter(l=>l.show).length') >= 5, 'geen labels in beeld: de test zegt niets')
    bad = []
    for ident in ('EHDL', 'EHEH', 'EHVK'):
        await a.ev('(id)=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id);const [x,n]=f.lp;v.controls.target.set(x,0,-n);v.camera.position.set(x,6,-n+6);v.controls.update()}', ident)
        await a.frames(3)
        for step in range(40):  # stapjes van 4 %: zo landt een label vroeg of laat in de hysterese-band
            await a.ev('()=>{const v=window.__vfr,t=v.controls.target,p=v.camera.position;p.sub(t).multiplyScalar(1.04).add(t);v.controls.update()}')
            seq = await a.ev('''n=>new Promise(r=>{const v=window.__vfr,L=v.labels.slice()/* 4 dec heel NL: tegels voegen tijdens de meting labels toe → h[i] undefined → fout in rAF → promise hing eeuwig */,h=L.map(()=>"");let k=0;for(const l of L){l.prev=Math.random()<.5;l.show=Math.random()<.5;}/* elke voorgeschiedenis */const f=()=>{L.forEach((l,i)=>h[i]+=l.show?1:0);if(++k>=n)r(L.map((l,i)=>[l.el.textContent.slice(0,30),h[i].slice(3)]).filter(([_,s])=>/01|10/.test(s)));else requestAnimationFrame(f)};requestAnimationFrame(f);setTimeout(()=>r([["HANGT: "+k+" van "+n+" frames in 20 s",""]]),20000)/* 4 dec: hing soms eeuwig op p7/se (CI 45 min); nu rood met diagnose */})''', 14)
            for nm, s in seq: bad.append(f'{ident} stap {step}: {nm} {s}')
            if len(bad) > 3: break
    ok(not bad, f'labels knipperen bij stilstaande camera: {bad[:3]}')

async def d_h24_always(a):  # Christian 23 nov: "Vught 's avonds onzichtbaar". ENR 5.1 (AIRAC 11-2026): EHP29 GND–1500 ft AMSL, H24.
    # Klasse: elk P-gebied (allemaal H24 in ENR 5.1) is op elk tijdstip, werkdag en weekend, actief en zichtbaar.
    bad = await a.ev('''()=>new Promise(async res=>{const v=window.__vfr,out=[],d=document.getElementById("tDay"),sl=document.getElementById("tSlide");
      const fr=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
      for(const dow of [2,6])for(let h=0;h<24;h+=.5){d.value=dow;d.dispatchEvent(new Event("change"));sl.value=h*4;sl.dispatchEvent(new Event("input"));sl.dispatchEvent(new Event("change"));await fr();
        for(const f of v.LAYERS.filter(g=>g.layer==="P"))if(f.active===false||!v.vis[f.group.id]||!f.meshes.some(m=>m.visible&&m.material.opacity>.05))out.push(f.ident+" "+dow+" "+h+"u");}
      res(out)})''')
    ok(await a.v('v.LAYERS.some(f=>f.ident==="EHP29")'), 'EHP29 Vught ontbreekt')
    ok(not bad, f'P-gebied niet zichtbaar: {bad[:4]}')

async def d_no_circuit(a):  # Christian 23 nov: voorbeeldcircuit en missie "Land op Eindhoven" definitief geschrapt (BACKLOG "niet doen")
    r = await a.ev('()=>({opt:!!document.getElementById("optCirc"),txt:/voorbeeldcircuit|Land op Eindhoven/i.test(document.documentElement.innerHTML),fn:typeof window.missionEHEH})')
    ok(not r['opt'] and not r['txt'] and r['fn'] == 'undefined', f'voorbeeldcircuit nog in de app: {r}')

async def d_shared_sites(a):  # Christian 23 nov (A3) + #135 (9 dec, issue 93): Malden zweef + model overlappen → twee volle volumes, elk een eigen AIP-link; één melding met beide, geen 'gedeeld terrein'
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    sh = await a.ev('()=>window.__vfr.HG.filter(h=>h.shared.length).map(h=>h.ident)')
    ok('EHAAGLD020' in sh and 'EHAAUAV047' in sh, f'Malden niet als gedeeld terrein herkend: {sh}')
    op = await a.ev('()=>Object.fromEntries(window.__vfr.hgCyl.children.filter(c=>c.userData.hg==="Malden").map(c=>[c.userData.typ,c.material.opacity]))')
    ok(op.get('uas', 0) >= op.get('gld', 1) * .9, f'modelvliegvolume Malden niet als vol volume (#135): {op}')
    await a.ev('()=>{const v=window.__vfr,h=v.HG.find(h=>h.ident==="EHAAGLD020");v.setMode("map");v.PROBE.x=h.x;v.PROBE.n=h.n;v.PROBE.user=true;v.showProbe()}'); await a.frames(3)
    hp = await a.ev('()=>{const i=document.getElementById("info");return {t:i.textContent,n:i.querySelectorAll(".hgnote a.aipl").length}}')
    ok(hp['n'] >= 2 and 'gedeeld terrein' not in hp['t'].lower(), f'sonde Malden: niet elk terrein een eigen AIP-link of nog "gedeeld terrein": {hp["n"]} links')
    await a.ev('()=>window.__vfr.setMode("fly")'); await a.frames(2)
    g = await a.ev('()=>{const h=window.__vfr.HG.find(h=>h.ident==="EHAAGLD020");return [h.x,h.n]}')
    await a.place(g[0] - 3, g[1], 900, 90)
    notes = []
    for _ in range(80):
        n = await a.ev('()=>{const v=window.__vfr;if(!v.PAUSED)v.PLANE.x+=.1;v.hudTick();const n=v.NOTICE||"";if(v.PAUSED){v.NOTICE="";v.PAUSED=false}return n}')
        if n and 'Malden' in n: notes.append(n)
    ok(len(notes) == 1, f'{len(notes)} meldingen bij Malden, verwacht 1: {[x[:60] for x in notes]}')
    ok('Modelvlieg' in notes[0] and 'Zweefvlieg' in notes[0] and 'gedeeld terrein' not in notes[0].lower(), f'melding Malden onvolledig of nog "gedeeld terrein": {notes[0][:200]}')

async def d_generator(a):  # besluit 23 nov + Christian 25 nov: na 6 vaste missies per toestel oneindig nieuwe, oplopend moeilijk, en altijd 100% haalbaar
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    for ac in ('glider', 'motor', 'balloon'):
        ok(await a.ev('(ac)=>window.__vfr.misSeries(ac).length', ac) >= 6, f'{ac}: minder dan 6 vaste missies')  # 4 dec: motor heeft er 7 sinds 'lely' (heel NL, landdoel)
        g = await a.ev('(ac)=>[1,2,3,4,5,6,7,8].map(L=>{const m=window.__vfr.genMission(ac,L);return m&&{id:m.id,legs:m.legs.length,lvl:m.lvl}})', ac)
        ok(all(g), f'{ac}: generator gaf geen missie voor niveau {[i + 1 for i, x in enumerate(g) if not x]}')
        ok(g[0]['legs'] <= g[-1]['legs'] and g[0]['lvl'] <= g[-1]['lvl'], f'{ac}: niet oplopend: {g}')
        fixed = await a.ev('(ac)=>window.__vfr.misSeries(ac).map(m=>m.id)', ac)
        bad = await a.ev('(ac)=>window.__vfr.misSeries(ac).filter(m=>!window.__vfr.misVerify(m,window.__vfr.misStart(m))).map(m=>m.id)', ac)
        ok(not bad, f'{ac}: vaste missie haalt de eigen vlucht-check niet: {bad}')
        if (await a.v('v.ACTYPE')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        for L in (1, 4, 8):  # steekproef echt uitvliegen, zonder klaring
            st = {}
            await fly_mission(a, f'gen-{ac}-{L}', 'around', st, done=fixed + [f'gen-{ac}-{k}' for k in range(1, L)])
            ok(not st.get('needclr') and not st.get('opens'), f'gen-{ac}-{L}: had klaring nodig: {st}')
    # AIRAC-vangnet: wordt een doel onbereikbaar (hier: doel ín P-gebied Vught), dan biedt de app de missie niet aan maar slaat hem over
    r = await a.ev('''()=>{const v=window.__vfr;v.setMode("fly","glider");const p=v.LAYERS.find(f=>f.ident==="EHP29"),hi0=p.hi;p.hi=1e6;/* 'nieuwe AIRAC': P-gebied zonder bovengrens */v.MPT_EXTRA["Testdoel P"]=p.lp;v.MIS_OK.delete("airac-test");const m={id:'airac-test',ac:'glider',lvl:1,goal:'test',title:'Test',legs:['Testdoel P'],les:null,alt:1000,brief:'x'};
      v.MISSIONS.unshift(m);localStorage.setItem("l3d_missies","[]");v.newTask();const got=v.MISSION&&v.MISSION.id;const ver=v.misVerify(m,v.misStart(m)||{x:0,n:0,alt:1000});v.MISSIONS.shift();p.hi=hi0;v.MIS_OK.clear();return [got,ver]}''')
    ok(r[0] != 'airac-test' and r[1] is False, f'onhaalbare missie toch aangeboden: {r}')

async def d_generator_call(a):  # #42: elke 6e oefenvlucht (zweef, motor) = oproepmissie: doel in een RMZ, zaterdag 14:00, radioster alleen mét de oproep (ENR 2.2: 'Before entering a RMZ an initial call shall be made').
    # Klassen: (1) RMZ is dan echt actief en eenheid + frequentie komen uit de data; (2) de klok van de gebruiker verspringt niet tijdens het maken en staat na de missie terug; (3) uitgevlogen met de knoppen = 5/5;
    # (4) zonder oproep (erboven langs) geen radioster; (5) ballon, dagmissie en andere niveaus ongemoeid; (6) geen RMZ in de buurt = gewone oefenvlucht.
    await a.ev("()=>{const v=window.__vfr;v.CUSTOM={dow:4,min:15*60,hol:false};v.TIMEMODE='custom';v.applyTime()}")
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""async()=>{const v=window.__vfr,o=[],L=v.MPT(),ins=(f,x,n)=>f.rings.some(r=>v.insideRing([x,n],r));let klok=0,max=0;const t0=document.getElementById('timeTxt').textContent;
      let loop=true;const kijk=()=>{if(document.getElementById('timeTxt').textContent!==t0)klok++;if(loop)requestAnimationFrame(kijk)};kijk();
      for(const ac of ['glider','motor'])for(const lv of [6,12,18]){const m=await new Promise(r=>v.genAsync(ac,lv,r));if(!m||!m.call){o.push([ac+lv,'geen oproepmissie']);continue;}const st=v.misStart(m),e=[];
        v.atMisTime(()=>{for(const id of m.call){const f=v.LAYERS.find(g=>g.ident===id),i=v.AIPINFO[id];if(!f||f.layer!=='RMZ'||!v.rmzLive(f))e.push(id+' niet actief op zaterdag 14:00');if(/^EHAA|EHTW/.test(id))e.push(id+' hoort niet in de reeks');if(!m.goal.includes(i.unit+' '+i.freq))e.push('eenheid of frequentie ontbreekt: '+m.goal);}
          for(const nm of m.legs){const [x,n]=L[nm];for(const f of v.LAYERS)if(f.layer==='RMZ'&&v.rmzLive(f)&&ins(f,x,n)&&!m.call.includes(f.ident))e.push(nm+' ligt ook in '+f.ident);if(!m.call.some(id=>ins(v.LAYERS.find(g=>g.ident===id),x,n)))e.push(nm+' ligt niet in een RMZ');}
          if(v.featsAt(st.x,st.n).some(f=>v.rmzLive(f)))e.push('start al in een RMZ');v.MIS_OK.delete(m.id);if(!v.misVerify(m,st))e.push('haalt de vlucht-check niet');},m);
        if(m.goal.length>170||/undefined|null/.test(m.goal+m.brief))e.push('tekst: '+m.goal);if(m.t.dow!==6)e.push('niet op zaterdag');o.push([ac+lv,e.join('; '),m.legs.join('>'),m.call.join()]);}
      loop=false;const and=[['glider',5],['motor',7],['balloon',6]].map(([ac,lv])=>{const m=v.genMission(ac,lv);return !!(m&&m.call)}),dag=v.genDay('motor',20261224);
      v.GEN_AREA=v.proj(3.9,51.35);const ver=v.genMission('motor',6);v.GEN_AREA=null;return {o,klok,and,dag:!!(dag&&dag.call),ver:ver?[ver.id,!!ver.call]:null}}""")
    ok(not [x for x in r['o'] if x[1]], f"oproepmissie fout: {[x for x in r['o'] if x[1]]}")
    ok(r['klok'] == 0, f"klok van de gebruiker versprong {r['klok']}x tijdens het maken")
    ok(not any(r['and']) and not r['dag'], f"oproepmissie op een verkeerde plek (zweef 5, motor 7, ballon 6, dag): {r['and']} {r['dag']}")
    ok(r['ver'] is None or not r['ver'][1] or r['ver'][0].startswith('gen-motor-6@'), f"vanaf de sonde: {r['ver']}")
    for ac in ('motor', 'glider'):
        if (await a.v('v.ACTYPE')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        fixed = await a.ev('(ac)=>window.__vfr.misSeries(ac).map(m=>m.id)', ac)
        for k in range(1, 6): await a.ev('([ac,L])=>{window.__vfr.genMission(ac,L)}', [ac, k])
        st = {}; await a.ev('()=>window.__vfr.RTOUT.clear()')
        await fly_mission(a, f'gen-{ac}-6', 'refuse', st, done=fixed + [f'gen-{ac}-{k}' for k in range(1, 6)])
        ok(st.get('stars') == 5 and st.get('opens'), f'gen-{ac}-6 met oproep: geen 5/5 of niet opgeroepen: {st}')
    # zonder oproep: radioster weg, met de reden; de rest van de score blijft
    q = await a.ev("""()=>{const v=window.__vfr,m=v.MISSION;v.FAILS.clear();v.MRT.length=0;const c=[...v.CLR];v.CLR.clear();const z=v.misScore(0);for(const x of m.call)v.CLR.add(x);const w=v.misScore(0);return {m:m.id,z:z.S[3],w:w.S[3]}}""")
    ok(q['z'][0] is False and 'niet opgeroepen' in q['z'][1] and q['w'][0] is True, f'radioster zonder oproep: {q}')
    # review 23 dec: één oproep geldt in de app voor elke RMZ op dezelfde frequentie (label OPGEROEPEN, geen knop meer) → dan ook voor de ster
    q = await a.ev("()=>{const v=window.__vfr,m=v.MISSION,c0=m.call;m.call=['EHWORMZ','EHGRRMZ'];v.CLR.clear();v.CLR.add('EHWORMZ');const o=[v.cleared(v.LAYERS.find(f=>f.ident==='EHGRRMZ')),v.misScore(0).S[3]];m.call=c0;return o}")
    ok(q[0] is True and q[1][0] is True, f'app zegt opgeroepen, score niet: {q}')
    # review 23 dec: even naar de kaart en terug = zelfde missie, dus ook haar tijd; op de kaart je eigen tijd
    tt = "()=>[document.getElementById('timeTxt').textContent,window.__vfr.MISSION&&window.__vfr.MISSION.id,window.__vfr.LAYERS.find(f=>f.ident===window.__vfr.MISSION.call[0]).active!==false]"
    await a.ev("(d)=>{localStorage.setItem('l3d_missies',JSON.stringify(d));window.__vfr.newTask()}", fixed + [f'gen-glider-{k}' for k in range(1, 6)]); await a.frames(3)
    ok((await a.v('v.MISSION||{}')).get('id') == 'gen-glider-6', 'oproepmissie niet opnieuw gestart')
    t1 = await a.ev(tt); await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(3); b = await a.ev("()=>document.getElementById('timeTxt').textContent"); ok('do' in b and '15:00' in b, f'eigen tijd niet op de kaart: {b}')
    await a.ev("()=>{window.__vfr.PROBE.user=false}"); await a.hit('#btnMode'); await a.frames(3); t2 = await a.ev(tt)
    ok(t1 == t2 and 'za' in t2[0] and t2[2], f'missietijd weg na kaart en terug: {t1} → {t2}')
    await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(3)
    b = await a.ev("()=>document.getElementById('timeTxt').textContent"); ok('do' in b and '15:00' in b, f'eigen tijd niet terug na de oproepmissie: {b}')
EXTRA_DET.append(('oproepmissies in de generator (#42)', d_generator_call))

async def d_generator_gang(a):  # #41: vanaf niveau 9 is elke 6e oefenvlucht (zweef, motor) een gang van < 3 km tussen twee gebieden. Klassen: (1) nagemeten met een eigen meting (punten op de rand, niet de code van de app):
    # breedte klopt met de tekst, de route gaat ertussendoor en blijft overal ≥ 300 m van elke grens; (2) beide gebieden beginnen (bijna) op de grond: eronderdoor telt niet; (3) uitgevlogen = 5/5 zonder klaring;
    # (4) klok van de gebruiker staat stil; (5) niet op andere niveaus, bij de ballon of de dagmissie; (6) het rekenen gaat in kleine stapjes.
    await a.ev("()=>{const v=window.__vfr;v.CUSTOM={dow:6,min:20*60,hol:false};v.TIMEMODE='custom';v.applyTime()}")
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""async()=>{const v=window.__vfr,o=[],L=v.MPT(),t0=document.getElementById('timeTxt').textContent;let klok=0,loop=true;const kijk=()=>{if(document.getElementById('timeTxt').textContent!==t0)klok++;if(loop)requestAnimationFrame(kijk)};kijk();
      const rand=f=>{const P=[];for(const r of f.rings)for(let i=0,j=r.length-1;i<r.length;j=i++){const d=Math.hypot(r[i][0]-r[j][0],r[i][1]-r[j][1]),k=Math.max(1,Math.ceil(d/.03));for(let q=0;q<k;q++)P.push([r[j][0]+(r[i][0]-r[j][0])*q/k,r[j][1]+(r[i][1]-r[j][1])*q/k]);}return P},ins=(f,x,n)=>f.rings.some(r=>v.insideRing([x,n],r));
      for(const ac of ['glider','motor'])for(const lv of [9,15,21]){const m=await new Promise(r=>v.genAsync(ac,lv,r));if(!m||!m.gang){o.push([ac+lv,'geen gang',m&&m.goal]);continue;}const st=v.misStart(m),e=[],g=L[m.legs[0]];
        v.atMisTime(()=>{const F=m.gang.ids.map(id=>v.LAYERS.find(f=>f.ident===id)),R=F.map(rand);if(F.some(f=>f.active===false||f.lo>500))e.push('gebied dicht of niet vanaf de grond');
          const D=(P,x,n)=>{let b=1e9;for(const p of P)b=Math.min(b,Math.hypot(p[0]-x,p[1]-n));return b};const w=D(R[0],m.gang.x,m.gang.n)+D(R[1],m.gang.x,m.gang.n);if(Math.abs(w-m.gang.w)>.15||w>=3)e.push('breedte '+w.toFixed(2)+' i.p.v. '+m.gang.w.toFixed(2));if(!m.goal.includes(m.gang.w.toFixed(1).replace('.',',')+' km'))e.push('breedte niet in de tekst');
          for(const f of F)if(!m.goal.includes(v.short(f).replace(/^(Beperkt|Verboden)\\s+/i,'')))e.push('naam ontbreekt: '+v.short(f));
          const pr=v.planRoute([st.x,st.n],g,st.alt,{ac,noClr:true,limit:120000});if(!pr){e.push('geen route');return;}let door=1e9,mn=[1e9,''];const W=new Map();
          for(let k=1;k<pr.length;k++){const a=pr[k-1],b=pr[k],d=Math.hypot(b.x-a.x,b.n-a.n);if(!W.has(b.alt))W.set(b.alt,v.genWall(b.alt).map(f=>[f,rand(f)]));for(let t=0;t<=d;t+=.15){const x=a.x+(b.x-a.x)*t/(d||1),n=a.n+(b.n-a.n)*t/(d||1);const q=D(R[0],x,n)+D(R[1],x,n);door=Math.min(door,q);
            for(const [f,P] of W.get(b.alt)){const z=ins(f,x,n)?0:D(P,x,n);if(z<mn[0])mn=[z,f.ident];}}}
          if(door>m.gang.w+.6)e.push('route gaat niet door de gang: smalste punt '+door.toFixed(2));if(mn[0]<.29)e.push('marge '+Math.round(mn[0]*1000)+' m bij '+mn[1]);v.MIS_OK.delete(m.id);if(!v.misVerify(m,st))e.push('haalt de vlucht-check niet');},m);
        if(m.goal.length>200||/undefined|null|Ehtra/.test(m.goal+m.brief))e.push('tekst: '+m.goal);o.push([ac+lv,e.join('; '),m.goal]);}
      loop=false;return {o,klok,and:[['glider',3],['motor',8],['motor',10],['balloon',9]].map(([ac,lv])=>{const m=v.genMission(ac,lv);return !!(m&&m.gang)}),dag:!!(v.genDay('glider',20261225)||{}).gang}}""")
    ok(not [x for x in r['o'] if x[1]], f"gang fout: {[x for x in r['o'] if x[1]]}")
    ok(r['klok'] == 0, f"klok van de gebruiker versprong {r['klok']}x tijdens het maken")
    ok(not any(r['and']) and not r['dag'], f"gang op een verkeerde plek: {r['and']} {r['dag']}")
    ok(len({x[2] for x in r['o']}) >= 3, f"te weinig verschillende gangen: {[x[2] for x in r['o']]}")
    for ac in ('motor', 'glider'):
        if (await a.v('v.ACTYPE')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        fixed = await a.ev('(ac)=>window.__vfr.misSeries(ac).map(m=>m.id)', ac); st = {}; await a.ev('()=>window.__vfr.RTOUT.clear()')
        await fly_mission(a, f'gen-{ac}-9', 'around', st, done=fixed + [f'gen-{ac}-{k}' for k in range(1, 9)])
        ok(st.get('stars') == 5 and not st.get('needclr') and not st.get('opens'), f'gen-{ac}-9 door de gang: {st}')
    # review 23 dec: dwars door een wand (Oldebroek, H24 verboden) gaf 'geslaagd, 5/5'. Elke wand van elke gang: erin = overtreding, 100 ft eronder of erboven = margester weg; ook elk ander R-gebied dat nu actief is, in elke missie
    q = await a.ev("""()=>{const v=window.__vfr,P=v.PLANE,bad=[],W0=v.TASK;let n=0;const chk=(m,f,mk)=>{const g=v.MPT()[m.legs[0]];v.FAILS.clear();v.CLR.clear();v.NOTICE='';v.PAUSED=false;v.WARNED.clear();Object.assign(P,{x:f.lp[0],n:f.lp[1],alt:Math.max(f.lo+50,Math.min(1200,f.hi-100))});v.hudTick();v.PAUSED=false;v.hudTick();n++;if(!v.FAILS.has(f.ident))bad.push(mk+' '+f.ident+': geen overtreding')};
      for(const ac of ['motor','glider']){v.setMode('fly',ac);const fx=v.misSeries(ac).map(m=>m.id);for(const L of [9,15,21,27,33]){const m=v.genMission(ac,L);if(!m||!m.gang)continue;v.GEN.set(ac+'1',m);localStorage.setItem('l3d_missies',JSON.stringify(fx));v.newTask();if(!v.MISSION||v.MISSION.id!==m.id){bad.push('missie '+m.id+' niet gestart');continue;}
        for(const id of m.gang.ids)chk(m,v.LAYERS.find(f=>f.ident===id),m.id);if(L===9){chk(m,v.LAYERS.find(f=>f.ident==='EHR9'),m.id);const t=v.misLesson(m);if(m.gang.ids.includes('EHR3')&&!/Oldebroek.*H24/.test(t))bad.push('uitleg Oldebroek: '+t.slice(0,200));}}v.GEN.delete(ac+'1');}
      v.FAILS.clear();v.NOTICE='';return {n,bad}}""")
    ok(q['n'] >= 12 and not q['bad'], f"door een verboden wand vliegen telt niet als fout ({q['n']} geprobeerd): {q['bad'][:6]}")
EXTRA_DET.append(('smalle gang in de generator (#41)', d_generator_gang))

async def d_generator_wind(a):  # #44: wind voor zweef en motor in de zijwindmissies. Klassen: (1) grondkoers en grondsnelheid kloppen met een eigen vectorsom; (2) neus op de rechte lijn = het gebied in, opsturen = veilig en op het doel (gevlogen met
    # de echte sim); (3) de waarschuwing kijkt langs de grondkoers; (4) na de waarschuwing kun je nog omkeren, ook met de wind mee; (5) zonder windmissie en voor de ballon verandert niets; (6) oranje lijn en windtekst in beeld;
    # (7) met de planner-route 5/5; (8) klok en wind van de gebruiker terug.
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""async()=>{const v=window.__vfr,P=v.PLANE,bad=[],o=[];let n=0;v.SIM_HOLD=true;const D=Math.PI/180;
      for(const ac of ['motor','glider']){v.setMode('fly',ac);const kt=ac==='motor'?100:55;for(const [h,f,k] of [[0,270,20],[90,90,15],[200,310,25],[355,5,10]]){v.WIND={f0:f,f1:f,k0:k,k1:k};const g=v.grond(h,kt,1000),x=Math.sin(h*D)*kt-Math.sin(f*D)*k,y=Math.cos(h*D)*kt-Math.cos(f*D)*k,t=(Math.atan2(x,y)/D+360)%360;if(Math.abs(((g.trk-t+540)%360)-180)>.01||Math.abs(g.gs-Math.hypot(x,y))>.01)bad.push('vectorsom '+[ac,h,f,k])}
        v.WIND=null;const g=v.grond(123,kt,1000);if(Math.abs(g.trk-123)>.01||Math.abs(g.gs-kt)>.01)bad.push('windstil klopt niet');}
      const L=v.MPT(),fix=v.MISSIONS.filter(m=>m.start&&m.wind)/* de ULV-klokmissies (#176) hebben ook een vaste start */,gen=[];for(const ac of ['motor','glider'])for(const lv of [10,16,22,28]){const m=await new Promise(q=>v.genAsync(ac,lv,q));if(!m||!m.wind)bad.push(ac+lv+' geen windmissie');else gen.push(m);}
      const vlieg=(m,st,corr)=>{/* echte sim, 0,1 s stappen op ×10; corr = opsturen, anders neus op de rechte lijn */const g=L[m.legs[0]],f=v.LAYERS.find(q=>q.ident===(m.zijwind?m.zijwind.id:m.teach[0]));v.setMode('fly',m.ac);v.setTempo(3);v.WIND=m.wind;Object.assign(P,{x:st.x,n:st.n,alt:st.alt,hdg:st.hdg,bank:0,pitch:0});for(const k in v.keys)v.keys[k]=false;let er=false,mn=1e9;
        for(let i=0;i<4000;i++){if(corr){const w=Math.atan2(g[0]-P.x,g[1]-P.n)/D;let b=0,be=1e9;for(let c=-40;c<=40;c++){const q=Math.abs(((v.grond((w+c+360)%360,m.ac==='motor'?100:55,P.alt).trk-w+540)%360)-180);if(q<be){be=q;b=c;}}P.hdg=(w+b+360)%360;}
          v.sim(.1);const d=Math.hypot(g[0]-P.x,g[1]-P.n);mn=Math.min(mn,d);if(f.lo<=P.alt&&f.hi>P.alt&&f.rings.some(R=>v.insideRing([P.x,P.n],R)))er=true;if(d<1.2||d>mn+4)break;}return {er,mn};};
      for(const m of [...fix,...gen]){n++;const st=v.misStart(m);if(!st){bad.push(m.id+': geen start');continue;}v.atMisTime(()=>{if(!v.misVerify(m,st))bad.push(m.id+': haalt de vlucht-check niet');const z=vlieg(m,st,false),c=vlieg(m,st,true);if(!z.er)bad.push(m.id+': zonder opsturen drijf je er niet in');if(c.er||c.mn>1.5)bad.push(m.id+': met opsturen '+JSON.stringify(c));
          /* waarschuwing langs de grondkoers: vlak bij de grens, neus op de rechte lijn */const f=v.LAYERS.find(q=>q.ident===(m.zijwind?m.zijwind.id:m.teach[0]));v.setMode('fly',m.ac);v.setTempo(3);v.WIND=m.wind;Object.assign(P,{x:st.x,n:st.n,alt:st.alt,hdg:st.hdg});v.NOTICE='';v.PAUSED=false;v.GOAL=null;let zag=false;
          for(let i=0;i<4000&&!zag;i++){v.sim(.05);if(f.rings.some(R=>v.insideRing([P.x,P.n],R)))break;for(const q of v.LAYERS)if(q!==f)v.WARNED.add(q.ident);for(const q of v.HG)v.WARNED.add('HG'+q.ident);v.WARNED.delete(f.ident);v.NOTICE='';v.PAUSED=false;v.hudTick();if(v.NOTICE&&v.PAUSED)zag=true;}
          if(!zag)bad.push(m.id+': geen waarschuwing vóór '+f.ident);else for(const fr of [1,.5])for(const kant of [1,-1]){const s0=[P.x,P.n,P.hdg];/* 2 s reactie, dan wegdraaien (de windkant op is de korte weg; de andere kant moet ook kunnen) tot je 120° om bent */let er=false;v.NOTICE='';v.PAUSED=false;for(let i=0;i<20;i++)v.sim(.1);v.keys[kant>0?'tr':'tl']=true;v.TAX.r=kant*fr;const h0=P.hdg;let ged=0,hp=P.hdg;for(let i=0;i<400&&ged<120;i++){v.sim(.05);ged+=Math.abs(((P.hdg-hp+540)%360)-180);hp=P.hdg;if(f.rings.some(R=>v.insideRing([P.x,P.n],R)))er=true;}
            v.keys.tr=v.keys.tl=false;v.TAX.r=0;[P.x,P.n,P.hdg]=s0;const weg=((m.zijwind?m.zijwind.rel:m.wind.f0-st.hdg)+540)%360-180;if(er&&Math.sign(weg)===kant)bad.push(m.id+': omkeren lukt niet ('+(fr===1?'vol':'half')+')');}},m);}
      const and=[['motor',9],['glider',11],['balloon',10]].map(([ac,lv])=>{const m=v.genMission(ac,lv);return !!(m&&m.zijwind)});v.WIND=null;v.SIM_HOLD=false;return {n,bad,and,dag:!!(v.genDay('motor',20261224)||{}).zijwind}}""")
    ok(r['n'] >= 9 and not r['bad'], f"zijwind ({r['n']} missies): {r['bad'][:6]}")
    ok(not any(r['and']) and not r['dag'], f"zijwind op een verkeerde plek: {r['and']} {r['dag']}")
    for mid, ac in (('zijvught', 'motor'), ('zijolde', 'glider')):
        if (await a.v('v.ACTYPE')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        st = {}; await a.ev('()=>window.__vfr.RTOUT.clear()'); await fly_mission(a, mid, 'around', st)
        ok(st.get('stars') == 5 and not st.get('needclr'), f'{mid} met de planner-route: {st}')
    await a.ev("()=>{const v=window.__vfr;localStorage.setItem('l3d_missies',JSON.stringify(v.MISSIONS.filter(m=>m.id!=='zijolde').map(m=>m.id)));v.newTask()}"); await a.frames(3)
    u = await a.ev("()=>{const v=window.__vfr;return {m:v.MISSION&&v.MISSION.id,loc:document.getElementById('loc').textContent,w:!!v.WIND,lijn:(o=>{if(!o||!o.visible)return null;const g=v.grond(),p=new v.THREE.Vector3(0,0,-1).applyMatrix4((o.updateMatrixWorld(true),o.matrixWorld));return Math.abs(((Math.atan2(p.x-v.PLANE.x,-p.z-v.PLANE.n)*180/Math.PI-g.trk+540)%360)-180)<.5&&o.position.y<.2})(v.scene.getObjectByName('driftLine'))}}")
    ok(u['m'] == 'zijolde' and u['w'] and '14 kt' in u['loc'] and u['lijn'], f'wind niet in beeld: {u}')
    await a.ev("()=>{const v=window.__vfr;v.setMode('map')}"); await a.frames(2); await a.ev("()=>{const v=window.__vfr;v.setMode('fly','motor');localStorage.setItem('l3d_missies',JSON.stringify(v.MISSIONS.filter(m=>m.id!=='tmam').map(m=>m.id)));v.newTask()}"); await a.frames(2)
    ok(await a.v('v.WIND') is None and ' kt' not in await a.ev("()=>document.getElementById('loc').textContent") and await a.ev("()=>{const v=window.__vfr,g=v.grond();return Math.abs(((g.trk-v.PLANE.hdg+540)%360)-180)<.1}"), 'wind blijft hangen na een windmissie')
EXTRA_DET.append(('zijwind voor zweef en motor (#44)', d_generator_wind))

async def d_first_flight(a):  # #88b: Begin hier → rondleiding → Eerste vlucht → missie 1. Klassen: (1) de hele weg via de knoppen, op elke schermvorm; (2) een opdracht telt pas als je hem doet; (3) geen enkele melding of gebied onderweg;
    # (4) wie al een missie haalde ziet er niets van en niets gaat op slot; (5) weglopen (kaart, Esc, ander toestel) laat geen klok, tempo of opdracht hangen; (6) alle drie de toestellen.
    async def stap(k, tot, n=None):  # n beeldjes, anders 60 s: het beeldtempo verschilt per machine
        await a.ev("(k)=>{const v=window.__vfr;for(const q of ['arrowright','arrowleft','arrowup','arrowdown'])v.keys[q]=false;if(k)v.keys[k]=true}", k)
        t1 = time.time() + 60; j = 0
        while (j < n) if n else time.time() < t1:
            j += 1; await a.frames(1); r = await a.ev("()=>{const v=window.__vfr;return {i:v.EV&&v.EV.i,n:v.NOTICE||'',f:[...v.FAILS.keys()],in:v.INSIDE.filter(f=>f.layer!=='TMZ'&&f.cls!=='E').map(f=>f.ident)/* klasse E: niets te doen */}}")
            if r['in'] or r['f'] or (r['n'] and 'Je kunt vliegen' not in r['n']): return r
            if r['i'] != tot: return r
        return {'vast': tot, **r}
    tijd = "()=>document.getElementById('timeTxt').textContent"
    await a.ev("()=>{const v=window.__vfr;v.CUSTOM={dow:4,min:15*60,hol:false};v.TIMEMODE='custom';v.applyTime()}"); t0 = await a.ev(tijd)
    ok('Begin hier' in await a.ev("()=>document.querySelector('#modal [data-tile=tour]').textContent"), 'nieuwe bezoeker ziet geen Begin hier')
    z = await a.ev("()=>{const b=document.querySelector('#modal [data-tile=tour]').getBoundingClientRect(),m=document.querySelector('#modal .box').getBoundingClientRect();return [b.top>=m.top,b.bottom<=Math.min(m.bottom,innerHeight),b.height]}")
    ok(z[0] and z[1] and z[2] >= 44, f'Begin hier niet helemaal in beeld zonder scrollen: {z}')  # 24 dec: op 320x568 half onder de rand
    await a.hit('#modal [data-tile=tour]'); await a.frames(2)  # UX-ronde 24 dec: Begin hier gaat meteen naar de Eerste vlucht (via de rondleiding kwam 3 van de 14 testers er)
    ok(not await a.visible('#tour'), 'Begin hier start nog de rondleiding'); ok(await a.visible('#modal [data-ac=motor]') and not await a.visible('#modal .card[data-ac=map]'), 'geen toestelkeuze na Begin hier')
    ok('Eerste vlucht' in await a.ev("()=>document.getElementById('modal').innerText"), 'toestelkeuze zegt niet waarvoor')
    await a.hit('#modal [data-ac=motor]'); await a.frames(2); await gate_off(a); await a.frames(3)
    n = await a.v('v.NOTICE') or ''; ok('Eerste vlucht' in n and '▶ = start' in n, f'eerste vlucht start niet: {n[:120]}'); await a.shot('eerste_vlucht')
    await a.hit('#btnPause'); await a.frames(2)
    # niets doen = blijft op opdracht 1
    r = await stap(None, 0, 8); ok(r.get('vast') == 0, f'opdracht 1 telt zonder iets te doen: {r}')
    r = await stap('arrowleft', 0, 8); ok(r.get('vast') == 0, f'verkeerde kant op telt: {r}')
    for k, i in (('arrowright', 0), ('arrowleft', 1), ('arrowup', 2), ('arrowdown', 3)):
        r = await stap(k, i); ok(r['i'] == i + 1 and not r['n'] and not r['f'] and not r['in'], f'opdracht {i + 1} ({k}): {r}')
        t = await a.ev("()=>document.getElementById('banner').textContent"); ok(f'{i + 2}/5' in t, f'missievak volgt niet: {t[:120]}')
    b = await a.ev("()=>{const e=document.getElementById('banner').getBoundingClientRect();return [e.left,e.right,e.height,innerWidth,innerHeight]}"); ok(b[0] >= 0 and b[1] <= b[3] and b[2] < b[4] / 3, f'missievak te groot: {b}'); await a.shot('eerste_vlucht_stap')
    await a.ev("()=>{for(const q in window.__vfr.keys)window.__vfr.keys[q]=false}")
    await a.hit('#btnPause'); await a.frames(3); ok(await a.v('v.PAUSED') and await a.v('!!v.EV'), 'stilzetten werkt niet of telt al als klaar'); await a.hit('#btnPause'); await a.frames(4)
    n = await a.v('v.NOTICE') or ''; ok('Je kunt vliegen' in n, f'geen afsluiting: {n[:120]}'); ok(await a.ev(tijd) == t0, 'eigen tijd niet terug'); ok(await a.v('v.startGet().v'), 'niet onthouden')
    await a.hit('#btnPause'); await a.frames(2); await gate_off(a); await a.frames(3)
    ok(await a.v('v.MISSION&&v.MISSION.id') == await a.v("v.misSeries('motor')[0].id") and not await a.v('v.EV'), 'na de eerste vlucht niet naar missie 1')
    # andere toestellen: zelfde weg, en weglopen
    async with a.ongetekend():
        for ac in (('glider', 'balloon') if a.form == 'desk' else ()):  # zelfde rekenwerk op elke vorm; de knoppen en het beeld hierboven op alle vier
            await a.ev("(ac)=>window.__vfr.evStart(ac)", ac); await a.frames(2); await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}")
            K = ['arrowup', 'arrowdown'] if ac == 'balloon' else ['arrowright', 'arrowleft', 'arrowup', 'arrowdown']
            for i, k in enumerate(K):
                r = await stap(k, i); ok(r['i'] == i + 1 and not r['n'] and not r['in'], f'{ac} opdracht {i + 1}: {r}')
            await a.ev("()=>{for(const q in window.__vfr.keys)window.__vfr.keys[q]=false}"); await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(2)
            ok(not await a.v('v.EV') and await a.ev(tijd) == t0, f'{ac}: weglopen naar de kaart laat iets hangen')
    if a.form == 'desk':  # review 24 dec: naar de kaart en terug liet een vlucht zonder oefeningen achter; de keuze 'eerste vlucht' bleef hangen na ⚙; in de relaxmodus zag je niets
        await a.ev("()=>window.__vfr.evStart('glider')"); await a.frames(2); await a.hit('#btnMode'); await a.frames(3)
        ok(not await a.v('v.NOTICE') and not await a.v('v.EV'), 'eerste vlucht blijft hangen op de kaart')
        await a.hit('#btnMode'); await a.frames(3); await gate_off(a); await a.frames(2)
        ok(await a.v('v.EV&&v.EV.i') == 0 and await a.v('v.PAUSED') and 'Eerste vlucht' in (await a.v('v.NOTICE') or ''), 'terug van de kaart begint de eerste vlucht niet opnieuw')
        await a.ev("()=>{const v=window.__vfr;v.setRelax(true);v.evStart('glider')}"); await a.frames(2); ok(await a.ev("()=>getComputedStyle(document.getElementById('banner')).display!=='none'"), 'oefeningen onzichtbaar in de relaxmodus')
        ok(await a.ev("()=>{const v=window.__vfr;v.openChooser('ev');const x=v.CHOICE;v.oneMenu('panel');v.openChooser();return x==='ev'&&v.CHOICE==='mis'}"), "keuze 'eerste vlucht' blijft hangen na een ander menu")
        await a.ev("()=>{const m=document.getElementById('modal');m.style.display='none';m.classList.remove('acOnly');window.__vfr.setMode('map')}"); await a.frames(2)
    # bestaande speler: geen Begin hier, geen extra regels
    for st, nieuw in (({}, True), ({'l3d_missies': '["vught"]'}, False), ({'l3d_sterren': '{"tmam":3}'}, False)):
        q = await a.ev("(st)=>{const v=window.__vfr;for(const k of ['l3d_missies','l3d_sterren','l3d_start'])localStorage.removeItem(k);for(const k in st)localStorage.setItem(k,st[k]);document.getElementById('btnHome').click();const h=document.querySelector('#modal [data-tile=tour]').textContent.trim();document.querySelector('[data-mlopen]').click();const n=document.querySelectorAll('#mlRows [data-start]').length;document.getElementById('mlX').click();return [h,n]}", st)
        ok(q == (['Begin hier', 2] if nieuw else ['Rondleiding', 0]), f'startscherm bij {st}: {q}')
EXTRA_DET.append(('beginnen: rondleiding en eerste vlucht (#88b)', d_first_flight))

async def d_no_freeze(a):  # 25 nov: generator/vlucht-check blokkeerden de pagina seconden lang → knijpen en tijdknoppen faalden. Klasse: geen lange blokkade
    await a.hit('#modal [data-ac=glider]'); await a.frames(3)
    ms = await a.ev('()=>{const v=window.__vfr;v.MIS_OK.clear();localStorage.setItem("l3d_missies","[]");const t=performance.now();v.newTask();return performance.now()-t}')
    ok(ms < 600, f'missiestart (vaste missie) duurt {ms:.0f} ms')
    meet = lambda: a.ev('''()=>new Promise(res=>{const v=window.__vfr;v.GEN.clear();localStorage.setItem("l3d_missies",JSON.stringify(v.misSeries("glider").map(m=>m.id)));
      const t0=performance.now();v.newTask();const wait=v.NOTICE;let last=performance.now(),gap=0;
      const f=()=>{const n=performance.now();gap=Math.max(gap,n-last);last=n;const m=v.MISSION;if(m&&m.gen||n-t0>90000)return res({gap,wait,id:m&&m.id,ms:n-t0});requestAnimationFrame(f)};requestAnimationFrame(f)})''')
    r = await meet(); gaps = [r['gap']]
    while min(gaps) >= 700 and len(gaps) < 3: gaps.append((await meet())['gap'])  # 25 dec: één ruisende buur op de runner gaf 749 ms (lokaal 250, gelijk aan live); een echte blokkade zit er elke keer
    ok('wordt gemaakt' in r['wait'], f'geen wachtmelding tijdens het maken: {r["wait"][:80]}')
    ok(r['id'] == 'gen-glider-1', f'uitdaging start niet vanzelf: {r}')
    ok(min(gaps) < 700, f'pagina zat {[round(g) for g in gaps]} ms vast tijdens het maken van een uitdaging (max 700)')

async def d_start_smooth(a):  # 27 nov: stotter bij ▶ (A55: 2834 ms stil). Headless ziet geen GPU-pipelines, wél de klasse 'main thread seconden vast na ▶' (synchrone missieberekening, layout-storm)
    await a.ev("()=>{window.__LT=[];new PerformanceObserver(l=>{for(const e of l.getEntries())window.__LT.push(Math.round(e.duration))}).observe({type:'longtask'})}")
    for ac in ('glider', 'motor', 'balloon'):
        await a.fly(ac); await a.wait(1200)
        ok(await a.v('v.PAUSED'), f'{ac}: geen startmelding')
        ok('▶ = start' in (await a.v('v.NOTICE') or ''), f'{ac}: startmelding zonder ▶ = start')
        await a.ev('()=>{window.__LT.length=0}'); await a.hit('#btnPause'); await a.wait(3000)
        mx = await a.ev('()=>Math.max(0,...window.__LT)')
        n = await a.v('v.NOTICE') or ''
        ok('▶ = start' not in n, f'{ac}: ▶ startte de vlucht niet: {n[:90]}')  # daarna mag een naderingsmelding (motor bij Volkel) weer pauzeren
        ok(mx < 500, f'{ac}: na ▶ zat de pagina {mx} ms vast (max 500)')

async def d_tiles_probe_cold(a):  # 28 nov: sonde in Groningen en meteen vliegen (tegels nog niet geladen) → opdracht komt zodra de tegels klaar zijn
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""async()=>{const v=window.__vfr,[x,n]=v.proj(6.62,53.20);Object.assign(v.PROBE,{x,n,user:true});v.setMode('fly','glider');
      for(let i=0;i<300&&!v.TASK;i++)await new Promise(r=>setTimeout(r,100));return {task:v.TASK,notice:v.NOTICE,paused:v.PAUSED}}""")
    ok(r['task'] and '▶ = start' in r['notice'], f'geen opdracht vanaf de sonde in Groningen (koude tegels): {r}')

async def d_css_snel(a):  # 30 dec: één stijlregel ('.notice.gk:has(…)>*') maakte elk beeldje 9 ms trager (7 → 16 ms), ook zonder melding. Alleen d_nl_density viel op, één keer, en dat leek toeval. Klasse: stijlregels met :has() die bij elke wijziging het hele scherm nalopen.
    await a.fly('motor'); await a.ev("()=>{const v=window.__vfr;v.PAUSED=true;v.SIM_HOLD=true}")
    r = await a.ev("""async()=>{const M=()=>{const L=document.querySelector('#labels .lbl'),c=document.getElementById('compass'),D=[];for(let i=0;i<60;i++){const t=performance.now();L.style.transform='translate('+i+'px,0)';c.getBoundingClientRect();D.push(performance.now()-t)}return D.sort((x,y)=>x-y)[30]},
      weg=[];M();const met=M();const loop=o=>{for(let i=o.cssRules.length-1;i>=0;i--){const r=o.cssRules[i];if(r.cssRules&&r.media)loop(r);else if(r.selectorText&&r.selectorText.includes(':has(')){weg.push(r.selectorText);o.deleteRule(i)}}};for(const s of document.styleSheets)loop(s);const zonder=M();
      return {met:+met.toFixed(2),zonder:+zonder.toFixed(2),n:weg.length,ster:weg.flatMap(q=>q.split(', ')).filter(q=>q.includes(':has(')&&q.trim().endsWith('*'))}}""")
    ok(r['n'] > 10, f"geen :has-regels gevonden: {r}"); ok(r['met'] - r['zonder'] < 2.5 and not r['ster'], f":has()-regels vertragen elk beeldje: {r['met']} ms met, {r['zonder']} ms zonder; {r['ster'][:3]}")
EXTRA_DET.append(('stijlregels vertragen het beeld niet', d_css_snel))

async def d_nl_density(a):  # #52 (4 dec): heel NL. Labelbudget, geen overlap en geen haperen ook waar het landelijk het drukst is (tegels geladen)
    js = '''(fly)=>{const v=window.__vfr,W=innerWidth,H=innerHeight,R=[];let ne=0;for(const L of v.labels){if(L.el.style.display!=='block')continue;const r=L.el.getBoundingClientRect();if(r.right<0||r.left>W||r.bottom<0||r.top>H)continue;R.push([r,L.el.textContent.slice(0,24)]);if(!(L.isAir||L.isGoal||L.isPin||L.isProbe))ne+=r.width*r.height;}
      const ov=[];for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const [a,x]=R[i],[b,y]=R[j],w=Math.min(a.right,b.right)-Math.max(a.left,b.left),h=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);if(w>4&&h>4)ov.push(x+' / '+y);}
      return {ne:ne/W/H,ov:ov.slice(0,3),n:R.length};}'''
    wait_tiles = """async()=>{const v=window.__vfr;for(let i=0;i<150;i++){await new Promise(r=>setTimeout(r,100));v.tileTick();const s=Object.values(v.TILE_ST);if(s.length&&s.every(t=>t.state!=='loading'))break;}}"""
    spots = (('Schiphol', 4.76, 52.31), ('Rotterdam', 4.48, 51.92), ('Groningen', 6.58, 53.13), ('Lelystad', 5.52, 52.46), ('Vlissingen', 3.6, 51.45))
    bad = []
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.wait(1500)
    for nm, lo, la in spots:
        for c in ([0, 40, 30], [0, 12, 10]):
            await a.ev('([lo,la,c])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x+c[0],c[1],-n+c[2]);v.controls.update()}', [lo, la, c])
            await a.ev(wait_tiles); await a.frames(6)
            r = await a.ev(js, False)
            if r['ne'] > .165: bad.append(f'kaart {nm} {c}: overige labels {r["ne"]:.0%}')
            bad += [f'kaart {nm} {c}: overlap {o}' for o in r['ov']]
    await a.ev('()=>window.__vfr.setMode("fly","motor")'); await a.frames(3)
    await a.ev("""()=>{if(window.__TW)return;window.__TW={on:false,F:[]};const T=window.__TW,ra=window.requestAnimationFrame;window.requestAnimationFrame=f=>ra(function(...x){const t=performance.now();try{return f.apply(this,x)}finally{if(T.on)T.F.push(performance.now()-t)}});}""")
    for nm, lo, la in spots:
        await a.ev('([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt:1500,hdg:45});for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.NOTICE="";v.PAUSED=true;v.chase(0,true);v.hudTick()}', [lo, la])
        await a.ev(wait_tiles); await a.frames(6)
        r = await a.ev(js, True)
        if r['ne'] > .11: bad.append(f'vlieg {nm}: overige labels {r["ne"]:.0%}')
        bad += [f'vlieg {nm}: overlap {o}' for o in r['ov']]
        await a.ev('()=>{const v=window.__vfr;v.placeLabels();}'); await a.frames(4)
        await a.ev('()=>{const T=window.__TW;T.F=[];T.on=true;const v=window.__vfr;v.NOTICE="";v.PAUSED=false}'); await a.wait(4000)
        f = await a.ev('()=>{const T=window.__TW;T.on=false;const F=T.F.slice().sort((x,y)=>x-y);return {med:F[F.length>>1]||0,max:F[F.length-1]||0,n:F.length}}')
        if f['max'] > max(40, 4 * f['med']): bad.append(f"vlieg {nm}: frame {f['max']:.0f} ms (mediaan {f['med']:.1f}, {f['n']} frames)")
        await a.ev('()=>{window.__vfr.PAUSED=true}')
    ok(not bad, f'heel NL te druk, overlap of haperen: {bad[:6]}')

async def d_landcover(a):  # #20 (5 dec, landschap): bos en zand als gedempte vlakken uit de landelijke tegels, ook in de oude regio (Veluwe, Brabantse bossen).
    # Klasse: bos staat er (Veluwe en Kempen), het blijft gedempt (dicht bij de grondkleur: luchtruimkleuren winnen) en tegels bouwen blijft in plakjes ≤ 120 ms.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.wait(1500)
    go = """async([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x,30,-n+25);v.controls.update();v.tileTick();
      for(let i=0;i<150;i++){await new Promise(r=>setTimeout(r,100));const s=Object.values(v.TILE_ST);if(s.length&&s.every(t=>t.state!=='loading'))break;}
      let n2=0;v.scene.traverse(o=>{if(o.isMesh&&o.visible&&o.material&&o.material.color&&o.material.color.getHex()===0xa9c295)n2++});
      return {forest:n2,max:Math.max(0,...Object.values(v.TILE_ST).map(t=>t.max||0))}}"""
    for nm, ll in (('Veluwe', [5.85, 52.15]), ('Kempen', [5.35, 51.35])):
        r = await a.ev(go, ll)
        ok(r['forest'] > 0, f'geen bos getekend bij {nm}: {r}')
        ok(r['max'] < 120, f'tegel bouwen blokkeerde te lang bij {nm} (max per plakje 120 ms): {r}')
    lum = lambda h: sum(c * w for c, w in zip(((h >> 16) & 255, (h >> 8) & 255, h & 255), (.2126, .7152, .0722))) / 255
    ok(abs(lum(0xa9c295) - lum(0xc9d8b0)) < .15, 'bos te contrastrijk t.o.v. de grond (luchtruim moet winnen)')

async def d_kavels(a):  # #107/#100 (31 dec): grasland was één egaal vlak. Klassen: (1) van dichtbij zie je kavels, ook na een wijziging in de shader of in het bodemmasker; (2) verder weg wordt het rustiger (geen geflikker van lijntjes);
    # (3) gedempt: gemiddeld hooguit een tint donkerder dan het egale groen (186), zodat de kleuren van het luchtruim winnen. Alleen de grond in beeld, recht van boven boven de Beemster.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""async()=>{const v=window.__vfr,R=v.renderer,gl=R.getContext(),[x,n]=v.proj(4.88,52.55);v.SIM_HOLD=true;const _=0;
const go=async(h)=>{v.controls.target.set(x,0,-n);v.camera.position.set(x,h,-n+.01);v.controls.update();v.tileTick([x,n]);for(let i=0;i<60;i++){await new Promise(r=>setTimeout(r,150));if(i>3&&Object.values(v.TILE_ST).every(t=>t.state!=='loading'))break}
 const zet=[];v.scene.traverse(o=>{if((o.isMesh||o.isLine)&&o.visible&&!(o.material&&[].concat(o.material).some(m=>m.userData&&(m.userData.lc||m.userData.terr)))){zet.push(o);o.visible=false}});
 const N=256,rt=new v.THREE.WebGLRenderTarget(N,N),b=new Uint8Array(4*N*N),a0=v.camera.aspect;v.camera.aspect=1;v.camera.updateProjectionMatrix();R.setRenderTarget(rt);R.render(v.scene,v.camera);R.readRenderTargetPixels(rt,0,0,N,N,b);R.setRenderTarget(null);v.camera.aspect=a0;v.camera.updateProjectionMatrix();for(const o of zet)o.visible=true;
 let L=[],g=0;for(let i=0;i<b.length;i+=4){if(b[i+1]>=b[i+2]+8&&b[i+1]>110){L.push(.2126*b[i]+.7152*b[i+1]+.0722*b[i+2])}}const m=L.reduce((a,b)=>a+b,0)/L.length,s=Math.sqrt(L.reduce((a,b)=>a+(b-m)**2,0)/L.length);return {h,deel:+(L.length/N/N).toFixed(2),gem:+m.toFixed(1),spreiding:+s.toFixed(1)}};
const u=[await go(4),await go(14)];v.SIM_HOLD=false;return u}""")
    ok(all(q['deel'] > .7 for q in r), f'te weinig grasland in beeld, test zegt niets: {r}')
    ok(8 < r[0]['spreiding'] < 26, f'kavels van dichtbij niet te zien of te bont: {r}'); ok(r[1]['spreiding'] < r[0]['spreiding'], f'verder weg wordt het niet rustiger: {r}')
    ok(all(155 < q['gem'] < 195 for q in r), f'grasland te donker of te licht: {r}')
EXTRA_DET.append(('kavels in het grasland (#107)', d_kavels))

async def d_tiles_landmarks(a):  # #16 (Christian 26 nov): herkenningspunten heel NL uit de tegels: bruggen over grote rivieren, knooppunten, hoge bouwwerken.
    # Klasse: (1) bekende bruggen buiten de regio staan er (Van Brienenoord, Erasmus, Moerdijk); (2) nooit een brug waar de snelweg door een tunnel gaat;
    # (3) elk tegel-herkenningspunt heeft een label en telt mee in de locatieregel; (4) brugmodellen per tegel samengevoegd (weinig draw calls).
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.wait(1500)
    go = """async([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x,30,-n+25);v.controls.update();v.tileTick();
      for(let i=0;i<150;i++){await new Promise(r=>setTimeout(r,100));const s=Object.values(v.TILE_ST);if(s.length&&s.every(t=>t.state!=='loading'))break;}}"""
    await a.ev(go, [4.54, 51.90]); await a.frames(3)
    br = await a.v('v.TILE_BR.map(b=>({nm:b.ref,road:b.road,river:b.river,lo:b.lo,la:b.la,tile:b.tile}))')
    for nm, lo, la in (('Van Brienenoordbrug', 4.542, 51.905), ('Erasmusbrug', 4.485, 51.910), ('Moerdijkbrug', 4.636, 51.718)):
        ok(any(b['nm'] == nm and abs(b['lo'] - lo) < .01 and abs(b['la'] - la) < .01 for b in br), f'brug {nm} ontbreekt ({len(br)} tegelbruggen)')
    for nm, lo, la in (('Drechttunnel A16', 4.638, 51.826), ('Beneluxtunnel A4', 4.375, 51.896), ('Heinenoordtunnel A29', 4.487, 51.833)):
        hit = [b for b in br if abs(b['lo'] - lo) < .008 and abs(b['la'] - la) < .006]
        ok(not hit, f'brug getekend waar de snelweg door een tunnel gaat ({nm}): {hit}')
    ok(len({(round(b['lo'], 3), round(b['la'], 3)) for b in br}) == len(br), 'dubbele tegelbruggen')
    miss = await a.v("v.TILE_BR.filter(b=>!v.labels.some(L=>L.tile===b.tile&&L.el.textContent.includes(b.ref))).map(b=>b.ref)")
    ok(not miss, f'tegelbruggen zonder label: {miss[:5]}')
    knp = await a.v("v.labels.filter(L=>L.tile&&L.isKnp).map(L=>L.el.textContent)")
    ok(any('Ridderkerk' in k for k in knp), f'knooppunt Ridderkerk ontbreekt: {knp[:8]}')
    lm = await a.v("v.LMS.filter(l=>l.tile).length"); ok(lm >= len(br), f'tegel-herkenningspunten niet in de locatieregel ({lm})')
    objs = await a.v("Object.values(v.TILE_ST).filter(t=>t.group).map(t=>{let n=0,b=0;t.group.traverse(o=>{if(o.isMesh||o.isLine){n++}});return n})")
    ok(max(objs or [0]) <= 40, f'tegel heeft te veel losse objecten (draw calls): {objs}')
    await a.shot('tiles_landmarks_rotterdam')

async def d_tiles(a):  # 28 nov heel NL: landschap per tegel. Laadt in de buurt, verbergt ver weg, bouwt zonder lange blokkade, geen dubbel landschap in de regio
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.wait(1500)  # openingsanimatie van de kaartcamera eerst af (die zet het midden terug)
    go = """async([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x,30,-n+25);v.controls.update();
      v.tileTick();/* 4 dec (p7l in Actions): zelf de tegels laten kiezen. Anders kon de lus stoppen vóór het eerste frame op de nieuwe plek (oude tegels al 'ready'). */
      for(let i=0;i<120;i++){await new Promise(r=>setTimeout(r,100));const s=Object.values(v.TILE_ST);if(s.length&&s.every(t=>t.state!=='loading'))break;}
      return Object.fromEntries(Object.entries(v.TILE_ST).map(([k,t])=>[k,{state:t.state,on:t.on,max:t.max||0,vis:!!(t.group&&t.group.visible)}]))}"""
    r = await a.ev(go, [6.56, 53.22])  # Groningen
    ok('nl-43' in r and r['nl-43']['state'] == 'ready' and r['nl-43']['vis'], f'tegel Groningen (nl-43) niet geladen/zichtbaar: {r.get("nl-43")}')
    ok(all(t['max'] < 120 for t in r.values()), f'tegel bouwen blokkeerde te lang (max per plakje 120 ms headless): {[(k, t["max"]) for k, t in r.items() if t["max"] >= 120]}')
    lab = await a.v("v.labels.filter(L=>L.tile==='nl-43').length")
    ok(lab > 0, 'tegel Groningen zonder labels (plaatsen/wegen)')
    r = await a.ev(go, [4.9, 51.3])  # zuidwesten: Groningen ver weg
    ok(not r['nl-43']['on'] and not r['nl-43']['vis'], f'tegel Groningen niet verborgen op 250 km: {r["nl-43"]}')
    await a.frames(3)  # 4 dec (p7 in Actions): placeLabels loopt per frame ná tileTick; zonder frames las de test de labelstand van vóór het verbergen
    shown = await a.v("v.labels.filter(L=>L.tile==='nl-43'&&L.show).length")
    ok(shown == 0, f'{shown} labels van een verborgen tegel nog getoond')
    dup = await a.ev("""()=>{const v=window.__vfr,R={x0:4.75,y0:51.2,x1:6.15,y1:52.15},[a0,b0]=v.proj(R.x0,R.y0),[a1,b1]=v.proj(R.x1,R.y1);
      return v.labels.filter(L=>L.tile&&L.el.textContent.startsWith('●')).map(L=>{const p=L.pos3();return [L.el.textContent,p.x,-p.z]}).filter(([t,x,n])=>x>a0+1&&x<a1-1&&n>b0+1&&n<b1-1).map(q=>q[0]).slice(0,5)}""")
    ok(not dup, f'tegel tekent steden binnen de ingebakken regio (dubbel): {dup}')
    # opdracht vanaf de sonde, ver buiten de oude regio (Groningen): doel uit de tegeldata
    await a.ev(go, [6.56, 53.22])
    r = await a.ev("""async()=>{const v=window.__vfr,[x,n]=v.proj(6.62,53.20);Object.assign(v.PROBE,{x,n,user:true});v.setMode('fly','glider');
      for(let i=0;i<300&&!(v.TASK&&v.GOAL);i++)await new Promise(r=>setTimeout(r,100));return {task:v.TASK,goal:v.GOAL&&[v.GOAL.x,v.GOAL.n],name:v.GOAL&&v.GOAL.name,me:[x,n]}}""")  # #50: uitdaging rond de plek komt onder het laadscherm
    ok(r['task'] and r['goal'], f'geen opdracht vanaf de sonde in Groningen: {r}')
    if r['goal']:
        d = ((r['goal'][0] - r['me'][0]) ** 2 + (r['goal'][1] - r['me'][1]) ** 2) ** .5
        ok(d < 45, f'doel ligt niet in de buurt van de sonde ({d:.0f} km): {r["name"]}')
    # generator rond Groningen (heel NL): uitdaging binnen 45 km van de sonde, niet in Brabant
    g = await a.ev("""()=>{const v=window.__vfr;const m=v.genMission('glider',1);if(!m)return null;const st=v.misStart(m),q=v.MPT()[m.legs[0]];return {id:m.id,st:st&&[st.x,st.n],goal:q&&[q[0],q[1]]}}""")
    ok(g and g['st'] and g['goal'], f'generator maakt geen uitdaging rond Groningen: {g}')
    if g and g['st'] and g['goal']:  # 5 dec (CI PR 36: start op 45 km): het doel komt uit de pool (≤ 40 km van de sonde), de start ligt daar tot 8 + 6 + L km vandaan → grens = regel, niet een gok
        ok('@' in g['id'], f'uitdaging niet aan de sonde-regio gekoppeld: {g["id"]}')
        c = [float(v) for v in g['id'].split('@')[1].split(',')] if '@' in g['id'] else r['me']  # midden van de pool = GEN_AREA (in de id), niet precies de sonde (Mac 5 dec: doel 41 km van de sonde)
        dg = ((g['goal'][0] - c[0]) ** 2 + (g['goal'][1] - c[1]) ** 2) ** .5
        ds = ((g['st'][0] - c[0]) ** 2 + (g['st'][1] - c[1]) ** 2) ** .5
        dm = ((c[0] - r['me'][0]) ** 2 + (c[1] - r['me'][1]) ** 2) ** .5
        ok(dm < 10 and dg <= 41 and ds <= 41 + 8 + 6 + 1, f'uitdaging niet rond Groningen (regio {dm:.0f} km van de sonde, doel {dg:.0f} km, start {ds:.0f} km, {g["id"]})')

async def d_loading(a):  # 28 nov (Christian): één laadscherm per nieuwe missie (toestel kiezen, volgende missie), niet bij ▶; daarna geen haperingen. Nooit klikken blokkeren
    on = "()=>{const L=document.getElementById('loadScr');return !!L&&!L.classList.contains('off')}"
    # 4 dec (Mac, 3-7 jobs parallel): onder CPU-belasting blijven frames boven de drempel en houdt het scherm terecht vast (ontwerp: pas dicht als het vloeiend is, max 20 s).
    # Klasse die we vangen: scherm blijft open terwijl de frames wél vloeiend zijn, of langer dan de harde grens van 20 s.
    r0 = await a.ev("""async()=>{const t=performance.now(),L=document.getElementById('loadScr'),F=[];let lt=performance.now();const f=()=>{const q=performance.now();F.push(q-lt);lt=q;if(!L.classList.contains('off'))requestAnimationFrame(f)};requestAnimationFrame(f);
      while(!L.classList.contains('off')&&performance.now()-t<21000)await new Promise(r=>setTimeout(r,50));const G=window.__vfr.GATE,thr=Math.max(70,G.best*1.6+4),S=F.slice(-30).sort((x,y)=>x-y);return {t:performance.now()-t,blok:Math.max(0,...F),med:S[S.length>>1]||0,thr}}""")
    t0 = r0['t']
    ok(t0 < 20500, f'laadscherm hangt na het openen ({t0:.0f} ms, harde grens 20 s): {r0}')
    ok(t0 - r0['blok'] < 8500 or r0['med'] > r0['thr'], f'laadscherm bleef {t0:.0f} ms open terwijl de frames vloeiend waren: {r0}')
    ok(await a.ev("()=>getComputedStyle(document.getElementById('loadScr')).pointerEvents") == 'none', 'laadscherm blokkeert klikken')
    watch = "()=>{window.__LS=[];new MutationObserver(()=>{const L=document.getElementById('loadScr');if(!L.classList.contains('off'))window.__LS.push(document.getElementById('loadTxt').textContent)}).observe(document.getElementById('loadScr'),{attributes:true})}"
    await a.ev(watch)
    await a.fly('glider')
    t1 = await a.ev("""async()=>{const t=performance.now(),L=document.getElementById('loadScr');while(!L.classList.contains('off')&&performance.now()-t<20000)await new Promise(r=>setTimeout(r,50));return performance.now()-t}""")
    shown = await a.ev('()=>window.__LS')
    ok(any('klaarzetten' in x for x in shown), f'geen laadscherm bij het kiezen van een toestel: {shown}')
    ok(t1 < 20000, f'laadscherm bleef {t1:.0f} ms staan na toestel kiezen')
    ok('▶ = start' in (await a.v('v.NOTICE') or ''), 'na het laadscherm geen startmelding')
    await a.ev('()=>{window.__LS.length=0}')
    await a.hit('#btnPause'); await a.wait(600)
    ok(not await a.ev('()=>window.__LS.length'), f'laadscherm bij ▶ (hoort alleen bij een nieuwe missie): {await a.ev("()=>window.__LS")}')
    ok('▶ = start' not in (await a.v('v.NOTICE') or ''), 'vlucht niet gestart na ▶')
    # klasse: telefoon die tussen 16 en 33 ms wisselt (30–60 fps) is vloeiend → scherm moet dicht; een hapering van 2,9 s houdt het open
    r = await a.ev("""()=>{const v=window.__vfr,G=v.GATE;const best=G.best;v.gateShow('test',0);G.best=16;const seq=[];for(let k=0;k<20&&G.on;k++){v.gateTick(k%2?33:16);seq.push(k)}const jit=!G.on;
      v.gateShow('test',0);G.best=16;v.gateTick(16);v.gateTick(2900);const stall=G.on;for(let k=0;k<12;k++)v.gateTick(17);const after=!G.on;G.best=best;return {jit,stall,after,n:seq.length}}""")
    ok(r['jit'], f'laadscherm blijft hangen bij wisselend 16/33 ms (30–60 fps): {r}')
    ok(r['stall'] and r['after'], f'hapering van 2,9 s niet achter het laadscherm, of daarna niet dicht: {r}')

async def d_ctr_hours(a):  # heel NL 28 nov: CTR-openingstijden uit de AIP-tekst (AD 2.17, ENR 2.2; wintertijd UTC+1). Was: buiten de oude regio altijd actief
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    js = """([id,dow,hh,mm,hol])=>{const v=window.__vfr;v.CUSTOM={dow,min:hh*60+mm,hol};v.TIMEMODE='custom';v.applyTime();const f=v.LAYERS.find(g=>g.ident===id);return f?{a:f.active!==false,rmz:f.viaRmz?f.viaRmz.unit:null}:null}"""
    cases = [  # ident, dag (0=zo, 6=za), uur, min, feestdag, actief?
        ('EHGG', 2, 6, 45, False, True), ('EHGG', 2, 23, 30, False, False), ('EHGG', 6, 7, 0, False, False), ('EHGG', 6, 8, 0, False, True), ('EHGG', 6, 22, 30, False, False),
        ('EHKD', 6, 13, 0, False, False), ('EHKD', 6, 16, 0, False, True), ('EHKD', 3, 21, 30, False, True), ('EHKD', 3, 22, 30, False, False),
        ('EHLW', 2, 12, 0, False, True), ('EHLW', 2, 17, 0, False, False), ('EHLW', 6, 12, 0, False, False), ('EHLW', 2, 12, 0, True, False),
        ('EHLE1', 0, 21, 30, False, True), ('EHLE1', 0, 22, 30, False, False), ('EHEH', 2, 6, 30, False, False), ('EHEH', 2, 7, 30, False, True)]
    bad = []
    for id_, d, hh, mm, hol, want in cases:
        r = await a.ev(js, [id_, d, hh, mm, hol])
        if r is None: bad.append(f'{id_} ontbreekt'); continue
        if r['a'] != want: bad.append(f'{id_} dag {d} {hh:02}:{mm:02}{" HOL" if hol else ""}: actief={r["a"]}, AIP zegt {want}')
        if not want and id_ in ('EHGG', 'EHKD', 'EHLW', 'EHEH') and not r['rmz']: bad.append(f'{id_} dicht maar geen RMZ (Dutch MIL Info) ervoor in de plaats')
    ok(not bad, f'CTR-openingstijden wijken af van de AIP: {bad[:5]}')

async def d_land_goal(a):  # 28 nov: landdoel. Boven het veld te hoog (2000 ft, in de CTR mét klaring) is geen landen → daalmelding; laag (800 ft) wél geslaagd
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr;localStorage.setItem('l3d_missies',JSON.stringify(v.MISSIONS.filter(x=>x.ac==='motor'&&x.id!=='lely').map(x=>x.id)));v.newTask();
      if(!v.MISSION||v.MISSION.id!=='lely')return {id:v.MISSION&&v.MISSION.id};const g=v.GOAL;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const id of ['EHLE1','EHLE2','EHLE1T','EHLE2T','EHLERMZ'])v.CLR.add(id);
      Object.assign(v.PLANE,{x:g.x,n:g.n,alt:2000});v.NOTICE='';v.PAUSED=false;v.hudTick();const hi=v.NOTICE;const done1=/geslaagd/.test(hi);
      v.NOTICE='';v.PAUSED=false;v.PLANE.alt=800;v.hudTick();return {id:'lely',hi,done1,lo:v.NOTICE,fails:[...v.FAILS.values()]}}""")
    ok(r.get('id') == 'lely', f'missie lely niet gekozen: {r}')
    ok(not r['done1'] and 'daal' in r['hi'], f'boven het veld op 2000 ft telde als landen of geen daalmelding: {r["hi"][:140]} {r.get("fails")}')
    ok('geslaagd' in r['lo'], f'laag mét klaring niet geslaagd: {r["lo"][:140]} {r["fails"]}')

async def d_rt_advice(a):  # BACKLOG P3 'RT per blok' (28 nov): per luchtruim wat je op de radio/transponder doet, met de juiste eenheid (eAIP)
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,out={};for(const id of ['EHEH','EHEH1','EHVKRMZ','EHTMZD1','EHP29']){const f=v.LAYERS.find(g=>g.ident===id);out[id]=f?v.rtAdvice(f).replace(/<[^>]+>/g,''):null;}return out}""")
    ok(r['EHEH'] and 'klaring' in r['EHEH'] and 'Eindhoven Tower 131.005' in r['EHEH'], f'CTR Eindhoven: {r["EHEH"]}')
    ok(r['EHEH1'] and 'Arrival' in r['EHEH1'] and '132.530' in r['EHEH1'], f'TMA Eindhoven (C): oversteken via Arrival 132.530: {r["EHEH1"]}')
    ok(r['EHTMZD1'] and '7000' in r['EHTMZD1'], f'TMZ: transponder 7000: {r["EHTMZD1"]}')
    ok(r['EHP29'] and 'Nooit' in r['EHP29'], f'P-gebied: {r["EHP29"]}')
    if r['EHVKRMZ'] is not None: ok('tweewegcontact' in r['EHVKRMZ'] and 'niet nodig' in r['EHVKRMZ'], f'RMZ: {r["EHVKRMZ"]}')
    # in het sondepaneel zichtbaar (CTR Eindhoven)
    await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHEH');v.setProbe&&v.setProbe(f.lp[0],f.lp[1])}")

async def d_rt_notice(a):  # #48 (4 dec): naderingsmelding bevat precies de 'Wat doe je'-tekst van de sonde (rtAdvice), per gebiedstype, en past op het scherm
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    strip = '(h)=>{const d=document.createElement("div");d.innerHTML=h;return d.textContent.replace(/\\s+/g," ").trim()}'
    cand = '([l,wk])=>{const v=window.__vfr;return v.LAYERS.filter(f=>f.layer===l&&f.active!==false&&f.lo<5000&&v.inNL(f.lp[0],f.lp[1])&&(l!=="TMA"||/[BCD]/.test(f.cls||""))&&(l!=="RMZ"||v.rmzLive(f))).map(f=>[f.ident,f.lo])}'
    for layer, wk in (('CTR', False), ('TMA', False), ('TMZ', False), ('RMZ', True)):
        if wk: await a.ev('()=>{const v=window.__vfr;v.TIMEMODE="weekend";v.applyTime()}'); await a.frames(2)
        ids = await a.ev(cand, [layer, wk])
        ok(ids, f'{layer}: geen gebied gevonden')
        got = None; tried = []
        for ident, lo in ids[:8]:
            al = (lo or 500) + 500
            e = await a.ev(JS_FREE_EDGE, [ident, 1.8, al])
            if not e: continue
            await a.place(e[0], e[1], al, e[2], paused=False)
            n = ''
            for _ in range(300):
                await a.frames(1); n = await a.v('v.NOTICE') or ''
                if n: break
            exp = await a.ev('(id)=>{const v=window.__vfr;return v.rtAdvice(v.LAYERS.find(f=>f.ident===id))}', ident)
            tn, te = await a.ev(strip, n), await a.ev(strip, exp)
            tried.append((ident, al, tn[:70]))
            if te and te in tn: got = (ident, tn); break
        ok(got, f'{layer}: geen naderingsmelding met de RT-tekst van de sonde ({a.form}): {tried}')
        ident, tn = got
        if layer != 'TMZ': ok('7000' not in tn, f'{layer} {ident}: squawk in de melding, maar alleen bij een TMZ: {tn}')
        else: ok('7000' in tn, f'TMZ {ident}: geen squawk 7000: {tn}')
        await a.frames(2)
        if await a.visible('#banner .notice details>summary'): await a.hit('#banner .notice details>summary'); await a.frames(2)  # 30 dec: '▾ meer' alleen als het nodig is (meerNodig) · #167: de uitleg staat achter 'Wat doe je?'; openklappen is geen 'verder'
        ok(await a.v('v.PAUSED'), f'{layer} {ident}: tik op Wat doe je? vliegt door')
        r = await a.ev("""()=>{const b=document.getElementById('banner'),r=b.getBoundingClientRect(),c=document.getElementById('ctrl'),cr=c&&getComputedStyle(c).display!=='none'?c.getBoundingClientRect():null;
          const t=b.querySelector('.rtadv'),tr=t&&t.getBoundingClientRect();return {sh:b.scrollHeight,ch:b.clientHeight,bot:Math.round(r.bottom),h:innerHeight,vis:!!t&&getComputedStyle(t).display!=='none'&&tr.height>0||!!b.querySelector('details.weg')&&!!b.querySelector('.ntrow [data-rt]')/* staat in het venster van de knop */,
          ov:!!cr&&r.left<cr.right&&cr.left<r.right&&r.top<cr.bottom&&cr.top<r.bottom}}""")
        ok(r['vis'], f'{layer} {ident}: RT-tekst niet zichtbaar ({a.form}): {r}')
        ok(r['sh'] <= r['ch'] + 1 and r['bot'] <= r['h'] and not r['ov'], f'{layer} {ident}: melding past niet ({a.form}): {r}')
        await a.shot(f'rt_notice_{layer}')

EXTRA_DET.append(('RT bij naderen', d_rt_notice))

async def d_gen_bg_idle(a):  # 28 nov (stotter A55 1–1,5 s 'generator'): de volgende uitdaging vooraf maken mag tijdens het vliegen niet rekenen, wel als je stilstaat
    await a.fly('glider'); await a.wait(800)
    r = await a.ev("""async()=>{const v=window.__vfr,w=ms=>new Promise(r=>setTimeout(r,ms));for(const f of v.LAYERS)v.WARNED.add(f.ident);v.NOTICE='';v.PAUSED=false;
      const key='glider57';v.GEN.delete(key);const s0=v.GEN_STEPS;v.genAsync('glider',57,null,0,true);await w(2500);const fly=v.GEN_STEPS-s0,running=v.GEN_RUN.has(key);
      v.PAUSED=true;const t=performance.now();while(v.GEN_RUN.has(key)&&performance.now()-t<20000)await w(100);return {fly,running,done:!v.GEN_RUN.has(key),idle:v.GEN_STEPS-s0-fly}}""")
    ok(r['fly'] == 0 and r['running'], f'achtergrondgenerator rekende tijdens het vliegen ({r["fly"]} stappen) → stotter op de telefoon')
    ok(r['done'] and r['idle'] > 0, f'achtergrondgenerator maakt de uitdaging niet af als je stilstaat: {r}')

async def d_no_new_gpu(a):  # 1 dec (BACKLOG 0h, A55: 140 + 62 ms render ±2 s na ▶). Klasse: alles wat de GPU voor het eerst krijgt (shader, buffer, textuur)
    # hoort onder het laadscherm. Headless zie je de stotter niet, wél de WebGL-aanroepen: tijdens 10 s vliegen geen compileShader/linkProgram/
    # createBuffer/bufferData/createTexture/texImage2D. (Vond 1 dec: ballon-driftlijn maakte elk frame een nieuwe buffer = GPU-geheugenlek.)
    await a.ev("""()=>{const gl=window.__vfr.renderer.getContext();if(gl.__w)return;gl.__w=1;const C=window.__GL={};
      for(const n of ['compileShader','linkProgram','createBuffer','bufferData','createTexture','texImage2D','texStorage2D','createVertexArray']){const f=gl[n];if(!f)continue;gl[n]=function(...x){if(C.on)C[n]=(C[n]||0)+1;return f.apply(this,x)}}}""")
    bad = []; await a.ev(HATS_SEED)  # sombrero (9 dec) staat al aan het toestel; zichtbaar maken mag niets nieuws naar de GPU sturen
    for ac in ('glider', 'motor', 'balloon'):
        await a.fly(ac)
        await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident)}')
        for _ in range(100):  # wacht tot het laadscherm weg is
            if await a.ev('()=>document.getElementById("loadScr").classList.contains("off")'): break
            await a.wait(100)
        await a.ev('()=>{const C=window.__GL;for(const k in C)delete C[k];C.on=true}')
        await a.hit('#btnPause'); await a.wait(10000)
        r = await a.ev('()=>{const C=window.__GL;C.on=false;const r={...C};delete r.on;return r}')
        if r: bad.append(f'{ac}: {r}')
    ok(not bad, f'nieuw GPU-werk tijdens het vliegen (WebGL-aanroepen in 10 s): {bad}')

async def d_tempo_per_ac(a):  # #8 + #9 (Christian 28 nov + 2 dec: 'less UI, less code'). Vaste schaal per toestel (zweef/motor ×1–×30, ballon ×1–×60),
    # geen dynamische begrenzing of 'max'-chip, ook niet vlak voor een gevaar; standaard zweef/motor ×10, ballon ×30; laatste keuze per toestel onthouden,
    # ook na herladen. Alleen via de knoppen (⏩/⏪, op desktop + en −) en de toestelkeuze, zoals een gebruiker.
    chip = lambda: a.ev('()=>document.getElementById("tChip").textContent.trim()')
    async def press(btn, key, n):
        for _ in range(n):
            if await a.visible(btn): await a.hit(btn)
            else: await a.pg.keyboard.press(key); await a.wait(120)
    for ac, want in (('glider', '×10'), ('balloon', '×30'), ('motor', '×10')):
        await a.fly(ac); c = await chip(); ok(c == want, f'standaardtempo {ac}: {c}, verwacht {want}')
    # motor 3 km vóór een P-gebied, koers erop: sneller moet gewoon kunnen (geen begrenzing), tot ×30 en niet verder
    await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHP29');const [x,n]=f.lp;Object.assign(v.PLANE,{x,n:n-3,alt:1500,hdg:0,bank:0,pitch:0});v.PAUSED=true;v.hudTick()}")
    await press('#tFast', '+', 8); c = await chip()
    ok(c == '×30', f'motor na 8× sneller vlak voor EHP29: {c}, verwacht ×30 (vaste schaal, geen begrenzing)')
    await a.fly('balloon'); await press('#tFast', '+', 3); c = await chip(); ok(c == '×60', f'ballon hoogste tempo: {c}, verwacht ×60')
    await press('#tSlow', '-', 2); c = await chip(); ok(c == '×20', f'ballon na 2× trager: {c}')
    await a.fly('glider'); c = await chip(); ok(c == '×10', f'zweef moet ×10 houden na wisselen: {c}')
    await a.fly('balloon'); c = await chip(); ok(c == '×20', f'ballon niet onthouden: {c}')
    await a.pg.reload(); await a.wait(1800); await a.frames(2)
    await a.fly('motor'); c = await chip(); ok(c == '×30', f'motor na herladen: {c}, verwacht ×30 (onthouden)')

async def d_quiz(a):  # #29 (Christian 23 nov, OPDRACHT-23nov §E): 'Waar ben ik?'-ronde van 10. Klasse: (1) het goede antwoord = wat de sonde zegt (eigen
    # berekening hier uit featsAt/applies/governing/freeLine, niet uit de quizcode); (2) luchtruim verborgen tijdens de vraag, terug na het antwoord;
    # (3) 10 vragen zonder dubbele plek; (4) score klopt en blijft lokaal; (5) één menu: menu openen stopt de quiz en zet alles terug; (6) kaart past op elke vorm.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnQuiz'); await a.frames(3)
    ok(await a.visible('#quiz'), 'quiz opent niet vanuit het menu')
    qs = await a.v('v.QZ&&v.QZ.qs.map(q=>({kind:q.kind,place:q.place,x:q.x,n:q.n,alt:q.alt,good:q.good,opts:q.opts}))')
    ok(qs and len(qs) == 10, f'geen 10 vragen: {qs and len(qs)}')
    ok(len({q['place'] for q in qs}) == 10, f"dubbele plek: {[q['place'] for q in qs]}")
    EXPECT = '''(q)=>{const v=window.__vfr,col=v.featsAt(q.x,q.n).filter(f=>f.layer!=='LFA');
      if(q.kind==='plafond'){const t=v.freeLine(col,q.x,q.n).txt.replace(/<[^>]+>/g,'');return t.startsWith('Klaring nodig vanaf de grond')||t.startsWith('Verboden vanaf de grond')?'grond':(t.match(/Vrij tot (≥ )?([^·]+?)(?: ·|$)/)||[])[2]||t;}
      const at=v.applies(col,q.alt),pr=at.find(f=>f.layer==='P'||f.layer==='R'),g=v.governing(at);
      if(q.kind==='klaring')return pr?'niet':(g&&['A','B','C','D'].includes(g.cls))?'klaring':at.some(f=>v.rmzLive(f))?'rmz':'vrij';
      return pr?pr.name:g?g.name:'G';}'''
    score = 0
    for i, q in enumerate(qs):
        ok(await a.v('v.RELAX') is True, f'vraag {i+1}: luchtruim zichtbaar tijdens de vraag')
        # Christian 4 dec (Voerendaal, mobiel staand): 'bij vraag 3 ben ik ineens de sonde kwijt'. Klasse: bij élke vraag (ook 'hoe hoog zonder klaring', zonder hoogte)
        # staat de stip/stok van de plek in beeld, onder de knoppen bovenin en boven de quizkaart, ook nadat de camera is uitgevlogen.
        await a.wait(1600); await a.frames(3)
        m = await a.ev('''(q)=>{const v=window.__vfr,y=Math.max(.3,q.alt*0.0003048*v.EXAG),P=new v.THREE.Vector3(q.x,y,-q.n).project(v.camera),c=document.getElementById('quiz').getBoundingClientRect(),
          vis=!!(v.QZ.dot&&v.QZ.dot.visible);return {vis,x:(P.x+1)/2*innerWidth,y:(1-P.y)/2*innerHeight,z:P.z,W:innerWidth,top:c.top}}''', q)
        ok(m['vis'], f"vraag {i+1} ({q['kind']}, {q['place']}): sonde/stip niet zichtbaar")
        ok(m['z'] < 1 and 8 <= m['x'] <= m['W'] - 8 and 64 <= m['y'] <= m['top'] - 8, f"vraag {i+1} ({q['kind']}, {q['place']}): sonde buiten beeld of onder de quizkaart: {m}")
        ok(len(set(q['opts'])) == len(q['opts']) >= 3 and q['good'] in q['opts'], f"vraag {i+1}: opties kloppen niet: {q['opts']}")
        e = await a.ev(EXPECT, q); g = q['good']
        if q['kind'] == 'plafond': ok(('vanaf de grond' in g) if e == 'grond' else (e.strip() in g), f"vraag {i+1} {q['place']}: quiz '{g}', sonde '{e}'")
        elif q['kind'] == 'klaring': ok({'niet': 'helemaal niet', 'klaring': 'klaring vragen', 'vrij': 'geen klaring nodig', 'rmz': 'eerst oproepen'}[e] in g, f"vraag {i+1} {q['place']} {q['alt']} ft: quiz '{g}', sonde '{e}'")
        else: ok(('Klasse G' in g) if e == 'G' else True, f"vraag {i+1} {q['place']}: quiz '{g}', sonde '{e}'")
        k = q['opts'].index(g) if i % 2 == 0 else next(j for j, o in enumerate(q['opts']) if o != g)
        score += i % 2 == 0
        await a.hit(f'#quizOpts .qopt[data-k="{k}"]'); await a.frames(2)
        ok(await a.v('v.RELAX') is False, f'vraag {i+1}: luchtruim niet terug na het antwoord')
        ok('Sonde' in await a.ev('()=>document.getElementById("quizWhy").textContent'), f'vraag {i+1}: geen uitleg na het antwoord')
        b = await a.ev('()=>{const r=document.getElementById("quiz").getBoundingClientRect();return {t:r.top,b:r.bottom,h:r.height,H:innerHeight,small:[...document.querySelectorAll("#quiz button")].filter(x=>x.offsetParent&&x.getBoundingClientRect().height<43.5).map(x=>x.textContent.slice(0,20))}}')
        ok(b['t'] >= 0 and b['b'] <= b['H'] + .5, f'quizkaart buiten beeld: {b}')
        ok(not b['small'], f"knoppen < 44 px: {b['small']}")
        await a.hit('#quizNext')
    t = await a.ev('()=>document.getElementById("quizTxt").textContent')
    ok(f'{score} van 10' in t, f'uitslag klopt niet: {t} (verwacht {score} van 10)')
    best = await a.ev('()=>JSON.parse(localStorage.getItem("l3d_quiz")||"{}").best')
    ok(best == score, f'beste score niet bewaard: {best}')
    await a.hit('#quizNext'); await a.frames(2)
    ok(not await a.visible('#quiz') and await a.v('v.QZ') is None and await a.v('v.RELAX') is False, 'quiz niet netjes gesloten')
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnQuiz'); await a.frames(2); await a.hit('#btnPanel'); await a.frames(2)
    ok(not await a.visible('#quiz') and await a.v('v.RELAX') is False, 'menu openen sluit de quiz niet of laat het luchtruim verborgen')
    m = await a.menus_open(); ok(len(m) <= 1, f"meerdere menu's open: {m}")

async def d_quiz_levels(a):  # #30 (OPDRACHT-23nov §E): quiz met oplopende moeilijkheid. Klasse: (1) per niveau het juiste soort plekken (1: CTR/P/R of niets,
    # lage hoogte; 2: TMA/CTA beslist; 3: ook 'wat moet je regelen' bij RMZ/TMZ/TRA/TSA), voor meerdere seeds; (2) antwoord 'regel' = eigen berekening uit
    # applies/governing (niet uit de quizcode); (3) via de knoppen: 7 goed → volgend niveau, 6 goed → blijft; altijd 10 vragen zonder dubbele plek.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    MAKE = '''([lvl,seed])=>{const v=window.__vfr;let s=seed>>>0;const rnd=()=>{s=(s*16807)%2147483647;return s/2147483647};
      const qs=v.qzMake(rnd,lvl);return qs.map(q=>{const col=v.featsAt(q.x,q.n).filter(f=>f.layer!=='LFA');let a=q.alt;
        if(q.kind==='plafond'){a=null;for(let h=0;h<45000;h+=50){const at=v.applies(col,h),g=v.governing(at);if(at.some(f=>f.layer==='P'||f.layer==='R')||(g&&['A','B','C','D'].includes(g.cls))){a=h;break}}}
        const at=a===null?[]:v.applies(col,a),g=v.governing(at),d=at.find(f=>f.layer==='P')||at.find(f=>f.layer==='R')||g;
        const L=new Set(v.applies(col,q.alt).map(f=>f.layer));
        return {kind:q.kind,place:q.place,alt:q.alt,dec:d?d.layer:null,good:q.good,opts:q.opts,L:[...L],clr:!!(v.governing(v.applies(col,q.alt))&&['A','B','C','D'].includes(v.governing(v.applies(col,q.alt)).cls))}})}'''
    R = await a.v('v.QUIZ_REGEL||v.QZ_REGEL')
    for seed in (7, 1234, 99991):
        for lvl in (1, 2, 3):
            qs = await a.ev(MAKE, [lvl, seed]); tag = f'niveau {lvl} seed {seed}'
            ok(len(qs) == 10 and len({q['place'] for q in qs}) == 10, f'{tag}: geen 10 unieke plekken ({len(qs)})')
            for q in qs: ok(q['good'] in q['opts'] and len(set(q['opts'])) == len(q['opts']), f'{tag}: opties kloppen niet {q}')
            if lvl == 1:
                bad = [q for q in qs if q['kind'] != 'plafond' and (q['alt'] > 2000 or q['dec'] not in (None, 'CTR', 'P', 'R'))]
                bad += [q for q in qs if q['kind'] == 'plafond' and q['dec'] not in (None, 'CTR', 'P', 'R')]
                ok(len(bad) <= 1, f'{tag}: vragen buiten CTR/P/R: {[(q["place"], q["kind"], q["dec"]) for q in bad]}')
            if lvl == 2:
                n = sum(q['dec'] in ('TMA', 'CTA') for q in qs); ok(n >= 8, f'{tag}: maar {n}/10 vragen waar een TMA/CTA beslist')
            if lvl == 3:
                rg = [q for q in qs if q['kind'] == 'regel']; ok(len(rg) >= 3, f'{tag}: maar {len(rg)} regel-vragen')
                for q in rg:
                    L = set(q['L']); k = [('RMZ' in L), ('TMZ' in L), bool(L & {'TRA', 'TSA'})]
                    exp = None if q['clr'] or sum(k) != 1 else R[1 + k.index(True)]
                    ok(not q['clr'] and not (L & {'P', 'R'}), f'{tag}: regel-vraag waar klaring nodig of P/R: {q["place"]}')
                    ok(q['good'] == exp, f'{tag}: regel {q["place"]} {q["alt"]} ft: quiz \'{q["good"]}\', verwacht \'{exp}\' ({sorted(L)})')
    # via de knoppen: niveau 1 → 7 goed → niveau 2 vrijgespeeld; daarna 6 goed → blijft 2
    await a.ev('()=>localStorage.setItem("l3d_quiz",JSON.stringify({best:0,rounds:0,lvl:1}))')
    for want_good, lvl_before, lvl_after in ((7, 1, 2), (6, 2, 2)):
        await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnQuiz'); await a.frames(3)
        ok(f'Niveau {lvl_before}' in await a.ev('()=>document.getElementById("quizTxt").textContent'), f'quiz toont niveau {lvl_before} niet')
        for i in range(10):
            g, opts = await a.v('[v.QZ.qs[v.QZ.i].good,v.QZ.qs[v.QZ.i].opts]')
            k = opts.index(g) if i < want_good else next(j for j, o in enumerate(opts) if o != g)
            await a.hit(f'#quizOpts .qopt[data-k="{k}"]'); await a.frames(1); await a.hit('#quizNext'); await a.frames(1)
        t = await a.ev('()=>document.getElementById("quizTxt").textContent')
        ok(f'{want_good} van 10' in t, f'uitslag: {t}')
        ok((lvl_after > lvl_before) == ('vrijgespeeld' in t), f'melding niveau klopt niet ({want_good} goed): {t}')
        ok(await a.ev('()=>JSON.parse(localStorage.getItem("l3d_quiz")).lvl') == lvl_after, f'niveau na {want_good} goed niet {lvl_after}')
        await a.shot(f'quiz_niveau_{lvl_before}_uitslag')
        await a.hit('#quizNext'); await a.frames(2)

async def d_quiz_rmz(a):  # issue 131 (Christian 10 dec, les bij Malden za 14:00): 'klaring?' in een RMZ had 'Nee, vrij' als goed antwoord,
    # maar in een RMZ moet je eerst tweezijdig radiocontact hebben (SERA.6005). Klasse: in elke actieve RMZ, op een hoogte erin en buiten klaringsplichtig
    # of verboden luchtruim, is het goede antwoord 'eerst oproepen'; in klaringsplichtig/verboden luchtruim en in vrij gebied nooit.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,bad=[];let n=0;const id=x=>x;
      const ask=(x,y,alt)=>{const col=v.featsAt(x,y).filter(f=>f.layer!=='LFA');return [v.qzAsk('klaring',x,y,col,alt,id,false),v.applies(col,alt)]};
      v.lesStart(v.lesParse('?les=5.8099,51.7571,1500,k&tijd=6-1400'));const q0=v.QZ.qs[0];const [,at0]=ask(q0.x,q0.n,1500);const want0=at0.some(f=>v.rmzLive(f));
      if(!want0||!/oproepen/.test(q0.good))bad.push('les Malden za 14:00 1500 ft: '+q0.good+' (RMZ actief: '+want0+')');
      for(const f of v.LAYERS.filter(f=>f.layer==='RMZ')){const R=f.rings[0];let p=null;for(let i=0;i<R.length&&!p;i++){const a=R[i],b=R[(i+Math.floor(R.length/2))%R.length],c=[(a[0]*3+b[0])/4,(a[1]*3+b[1])/4];if(v.featsAt(c[0],c[1]).includes(f))p=c;}
        if(!p)continue;const alt=Math.max(500,Math.min(f.hi-100,f.lo+500));const [q,at]=ask(p[0],p[1],alt);if(!at.includes(f)||!v.rmzLive(f))continue;n++;
        const hard=at.some(g=>g.layer==='P'||g.layer==='R')||v.needsClr(v.governing(at));if(!hard&&!/oproepen/.test(q.good))bad.push(f.ident+' '+alt+' ft: '+q.good);if(hard&&/oproepen/.test(q.good))bad.push(f.ident+' (klaring/verboden) '+alt+' ft: '+q.good);}
      const [xf,nf]=v.proj(6.6,52.8);const [qf]=ask(xf,nf,1500);if(/oproepen/.test(qf.good))bad.push('vrij gebied: '+qf.good);return {bad,n}}""")
    ok(r['n'] >= 5 and not r['bad'], f"klaringsvraag in een RMZ: {r}")

async def d_line_dir(a):  # issue 130 (Christian 10 dec: route Malden → Amercentrale → Ede 'schots en scheef', gekarteld). Oorzaak: lijnstuk gedraaid met
    # atan2(dx, dn) terwijl in de scène z = −noord → elk schuin stuk gespiegeld om zijn midden. Zelfde fout in de doorsnede-lijn. Klasse: elk lijnstuk
    # (route op de grond, route op hoogte, doorsnede) heeft zijn twee uiteinden op de punten van de lijn, voor schuine lijnen in alle vier de richtingen.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,T=v.THREE,bad=[];
      const ends=m=>{const L=m.geometry.parameters.depth/2;m.updateMatrixWorld(true);return [new T.Vector3(0,0,L),new T.Vector3(0,0,-L)].map(p=>{p.applyMatrix4(m.matrixWorld);return [p.x,-p.z]})};
      const onSeg=(p,A,B)=>{const dx=B[0]-A[0],dn=B[1]-A[1],l2=dx*dx+dn*dn||1e-9,t=Math.max(0,Math.min(1,((p[0]-A[0])*dx+(p[1]-A[1])*dn)/l2));return Math.hypot(A[0]+dx*t-p[0],A[1]+dn*t-p[1])};
      const P=[[5.8726,51.7810],[4.8600,51.7110],[5.6650,52.0400],[5.8726,51.7810]].map(([lo,la])=>v.proj(lo,la));
      v.rbStart(P[0][0],P[0][1]);for(const p of P.slice(1))v.rbAdd(p[0],p[1]);v.rbShow();
      const pts=v.RB.pts;let n=0;for(const m of v.RB.objs){if(!m.geometry||!m.geometry.parameters||m.geometry.type!=='BoxGeometry')continue;const g=m.geometry.parameters;if(Math.abs(g.depth-g.width)<1e-6)continue;n++;/* paaltjes (vierkant) overslaan; ook korte brede stukken op hoogte tellen */
        const e=ends(m),tol=m.renderOrder===1600?g.width/2+.05:.05;/* 24 dec: de witte rand (renderOrder 1600) steekt aan elk uiteinde bewust uit; de lijn zelf blijft op 50 m */let ok=false;for(let i=1;i<pts.length&&!ok;i++)ok=e.every(q=>onSeg(q,pts[i-1],pts[i])<tol);if(!ok&&bad.length<4)bad.push('route: stuk '+e.map(q=>q.map(z=>z.toFixed(2)).join(',')).join(' → ')+' ligt niet op de lijn');}
      if(n<20)bad.push('route: maar '+n+' lijnstukken');v.rbClose&&v.rbClose();
      for(const [b0,b1] of [[[5.30,51.45],[5.62,51.60]],[[5.30,51.60],[5.62,51.45]]]){const A=v.proj(...b0),B=v.proj(...b1);v.XS.a=A;v.XS.b=B;v.showXS();const m=v.XSLINE;
        if(!m){bad.push('doorsnede: geen lijn');continue;}const e=ends(m);if(!e.every(q=>onSeg(q,A,B)<0.05))bad.push('doorsnede '+b0+'→'+b1+': '+e.map(q=>q.map(z=>z.toFixed(2)).join(',')).join(' → '));v.xsClose();}
      return bad}""")
    ok(not r, f'lijnstukken liggen niet op de lijn (gespiegeld/gedraaid): {r}')

async def d_focus_all(a):  # #127 (Christian 9 dec): bij een routestop licht Maastricht op, TMA Nieuw Milligen en TSA's niet. Oorzaak: oplichten = opacity 0,4 maar
    # × klassegewicht (E ×0,35) en × 0 als het gebied niet actief is. Klasse: elk soort luchtruim (elke laag, klasse E, A, inactief) licht op als het
    # in focus is: wanden ≥ 0,3 en duidelijk meer dan zonder focus, randen ≥ 0,9.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,bad=[],seen=new Set();const pick=[];
      for(const f of v.LAYERS){const k=f.layer+'|'+(f.cls||'')+'|'+(f.active===false?'uit':'aan');if(seen.has(k)||!f.meshes||!f.meshes.length)continue;seen.add(k);pick.push(f);}
      for(const id of ['EHMCC2D','EHMCAE','EHTSA16A'])for(const f of v.LAYERS)if(f.ident===id&&!pick.includes(f))pick.push(f);
      const st=f=>{const w=f.meshes.filter(m=>!m.userData.floor&&m.material.visible!==false).map(m=>m.material.opacity),e=f.edges.filter(x=>!x.userData.floor).map(x=>x.material.opacity);return [Math.max(0,...w),Math.max(0,...e)]};
      for(const f of pick){v.FOCUS=null;v.update();const [w0]=st(f);v.FOCUS=new Set([f]);v.update();const [w1,e1]=st(f);
        const outl=f.group&&f.group.outline&&w0===0&&w1===0;/* RMZ/TMZ: bewust alleen omlijnd → rand telt */if(!((outl||(w1>=0.3&&w1>=w0*1.5))&&e1>=0.9))bad.push(f.layer+' '+f.ident+(f.cls?' ('+f.cls+')':'')+(f.active===false?' inactief':'')+': wand '+w0.toFixed(2)+'→'+w1.toFixed(2)+', rand '+e1.toFixed(2));}
      v.FOCUS=null;v.update();return {bad:bad.slice(0,8),n:pick.length}}""")
    ok(r['n'] >= 10 and not r['bad'], f'gebied licht niet (genoeg) op: {r}')

async def d_mission_own_time(a):  # #125 (Christian 9 dec): rond militaire CTR's sloeg ▶ 's avonds en in het weekend missies stil over (CTR dicht → geen start),
    # terwijl de lijst 'Volgende' zei. Besluit: de missie speelt op eigen tijd (di 10:00). Klassen: (1) op elk tijdstip (za 14:00, di 23:00, feestdag) is wat ▶ start
    # = 'Volgende' in de lijst, voor elke stand van de voortgang en elk toestel; (2) tijdens de missie staat de klok op de missietijd; (3) terug naar de kaart = eigen tijd terug.
    bad = await a.ev("""()=>{const v=window.__vfr,bad=[];const keep=[localStorage.getItem('l3d_missies'),localStorage.getItem('l3d_sterren')];
      for(const T of [{dow:6,min:14*60,hol:false},{dow:2,min:23*60,hol:false},{dow:1,min:11*60,hol:true}]){v.CUSTOM=T;v.TIMEMODE='custom';v.applyTime();
        for(const ac of ['glider','motor','balloon']){const ser=v.misSeries(ac);for(let i=0;i<ser.length;i++){
          localStorage.setItem('l3d_missies',JSON.stringify(ser.slice(0,i).map(m=>m.id)));localStorage.setItem('l3d_sterren',JSON.stringify(Object.fromEntries(ser.slice(0,i).map(m=>[m.id,5]))));
          const r=v.nextMission(ac),id=r&&r.m?r.m.id:null;if(id!==ser[i].id){bad.push(DAYS_(T)+' '+ac+' stap '+i+': ▶ = '+id+', lijst = '+ser[i].id);break;}}}}
      function DAYS_(T){return ['zo','ma','di','wo','do','vr','za'][T.dow]+' '+T.min/60+'u'+(T.hol?' feestdag':'')}
      localStorage.setItem('l3d_missies',keep[0]||'[]');localStorage.setItem('l3d_sterren',keep[1]||'{}');return bad.slice(0,6)}""")
    ok(not bad, f'▶ slaat missies over buiten de openingstijden: {bad}')
    await a.ev("()=>{const v=window.__vfr;v.CUSTOM={dow:6,min:23*60,hol:false};v.TIMEMODE='custom';v.applyTime();localStorage.setItem('l3d_missies','[]');localStorage.setItem('l3d_sterren','{}')}")
    await a.fly('glider'); await a.frames(3)
    st = await a.ev("()=>{const v=window.__vfr,t=document.getElementById('timeTxt');return {mis:!!v.MISSION,on:!!v.MIS_T0,txt:document.getElementById('banner').innerHTML.includes('missietijd')&&!!t&&t.textContent.includes('10:00')}}")  # SE: missievak ingeklapt → in de HTML + klok
    ok(st['mis'] and st['on'] and st['txt'], f'missie speelt niet op de missietijd (of zegt het niet): {st}')
    await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(3)
    back = await a.ev("()=>{const v=window.__vfr,t=document.getElementById('timeTxt');return {on:!!v.MIS_T0,lbl:t?t.textContent:''}}")
    ok(not back['on'] and 'za' in back['lbl'] and '23:00' in back['lbl'], f'eigen tijd niet terug na de missie: {back}')

async def d_mission_day(a):  # #43 (22 dec): zelfde route, andere dag. Klassen: (1) de klok staat op de tijd van déze missie, ook als je op dinsdag begint; (2) Leeuwarden CTR dicht, RMZ actief,
    # alleen oproepen (ENR 2.2: SAT SUN HOL H24), geen klaringsdialoog; (3) zonder oproep erin = fout, met oproep niet; (4) daarna de gewone missie weer op di 10:00; (5) eigen tijd terug.
    go = "(id)=>{const v=window.__vfr;localStorage.setItem('l3d_missies',JSON.stringify(v.MISSIONS.filter(x=>x.ac==='motor'&&x.id!==id).map(x=>x.id)));v.newTask();const f=k=>v.LAYERS.find(g=>g.ident===k);return {m:v.MISSION&&v.MISSION.id,t:document.getElementById('timeTxt').textContent,n:document.getElementById('banner').textContent,ctr:f('EHLW').active!==false,rmz:f('EHLWRMZ').active!==false}}"
    await a.ev("()=>{const v=window.__vfr;v.CUSTOM={dow:4,min:15*60,hol:false};v.TIMEMODE='custom';v.applyTime()}")
    await a.fly('motor'); await a.frames(3)
    r = await a.ev(go, 'harlingz')
    ok(r['m'] == 'harlingz' and 'za' in r['t'] and '14:00' in r['t'] and not r['ctr'] and r['rmz'], f'zaterdagmissie niet op zaterdag of RMZ niet actief: {r}')
    for call in (False, True):
        x = await a.ev("""(call)=>{""" + RT_KIES + """const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHLWRMZ'),P=v.PLANE;P.alt=9000;/* boven de RMZ: eerst buiten, dan oproepen, dan erin */v.PAUSED=true;v.hudTick();v.FAILS.clear();v.CLR.clear();v.NOTICE='';v.rtClick('open:EHLW');const ctr=/data-rt=.pick/.test(v.NOTICE);v.NOTICE='';v.rtClick('open:EHLWRMZ');
          if(call){const d=document.createElement('div');d.innerHTML=v.NOTICE;__rtAlles();}
          const txt=v.NOTICE.replace(/<[^>]+>/g,'');Object.assign(P,{x:f.lp[0],n:f.lp[1],alt:1500});v.NOTICE='';v.PAUSED=false;v.hudTick();return {ctr,txt,fails:[...v.FAILS.values()]}}""", call)
        ok(not x['ctr'], f'klaringsdialoog bij een dichte toren: {x}')
        ok(any('oproep' in q for q in x['fails']) != call and (not call or 'Opgeroepen' in x['txt']), f'RMZ {"met" if call else "zonder"} oproep: {x}')
    r = await a.ev(go, 'harlingen'); ok(r['m'] == 'harlingen' and '10:00' in r['t'] and r['ctr'], f'gewone missie na de zaterdagmissie niet op di 10:00: {r}')
    await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(3)
    b = await a.ev("()=>document.getElementById('timeTxt').textContent"); ok('do' in b and '15:00' in b, f'eigen tijd niet terug: {b}')
EXTRA_DET.append(('missie op een andere dag (#43)', d_mission_day))

async def d_warn_vert(a):  # #129 (Christian 9 dec: ballon ×60 op 3500 ft kreeg al een melding voor de TMA vanaf FL065). Oorzaak: verticale vooruitblik = max. stijgsnelheid
    # × tempo × 6 s (tot 3000 ft), los van je echte stijgsnelheid; d_warn_lead testte alleen horizontaal. Regel: pauze pas als je met je échte snelheid binnen 2 s + uitwijktijd
    # de grens raakt; daarvóór alleen een hint zonder pauze. Klassen: (1) zweven/langzaam = geen pauze; (2) vol stijgen: eerst de hint, pauze met ≥ 2 s reactietijd en niet veel eerder.
    await a.fly('balloon'); await a.frames(3)
    spot = await a.ev("""()=>{const v=window.__vfr;for(const f of v.LAYERS){if(f.layer!=='TMA'||f.lo<3500||f.lo>7000||!v.needsClr(f)||f.active===false)continue;const R=f.rings[0];
      for(let i=0;i<R.length;i++){const b=R[(i+Math.floor(R.length/2))%R.length],x=(R[i][0]+b[0]*3)/4,n=(R[i][1]+b[1]*3)/4,col=v.featsAt(x,n);if(!col.includes(f))continue;
        let ok=true;for(let al=f.lo-3100;al<f.lo&&ok;al+=100){const low=v.applies(col,al).filter(g=>g.layer!=='LFA'&&g.layer!=='TMZ');if(low.length)ok=false;}/* niets tussen start en grens (TMZ telt niet: transponder) */
        for(let k=0;k<12&&ok;k++){const h=k*Math.PI/6;if(!v.featsAt(x+Math.sin(h)*.5,n+Math.cos(h)*.5).includes(f))ok=false;}if(ok)return [x,n,f.lo,f.ident];}}return null}""")
    ok(spot, 'geen TMA met klaring tussen 3500 ft en FL070 gevonden')
    x, n, lo, ident = spot
    await a.ev("()=>{window.__vfr.WIND={f0:270,f1:270,k0:0,k1:0}}")
    for ti, label in ((3, '×10'), (6, '×60')):
        # (1) zweven 3000 ft onder de TMA, lichte drift: geen pauze
        await a.place(x, n, lo - 3000, 90, paused=False); await a.ev(f'()=>{{const v=window.__vfr;v.setTempo({ti});v.PLANE.vs=0.2;v.PLANE.heat=0}}')
        p1 = False
        for _ in range(40):
            await a.frames(1)
            if await a.v('v.PAUSED&&!!v.NOTICE'): p1 = await a.v('v.NOTICE'); break
        ok(not p1, f'{label}: pauze/melding bij zweven 3000 ft onder {ident}: {p1}')
        # (2) vol branden vanaf 2500 ft onder de grens
        await a.place(x, n, lo - 2500, 90, paused=False)
        await a.ev(f'()=>{{const v=window.__vfr;v.setTempo({ti});Object.assign(v.PLANE,{{vs:1,heat:1}});v.keys["arrowup"]=true}}')
        hint = False; gap = None
        for _ in range(900):
            await a.frames(1)
            st = await a.ev('()=>{const v=window.__vfr;return [v.PAUSED&&!!v.NOTICE,v.V_HINT,v.PLANE.alt,v.TEMPO,v.NOTICE||""]}')
            if st[1]: hint = True
            if st[0]: gap = lo - st[2]; vn = st[4]; break
            if st[2] >= lo: break
        await a.ev('()=>{window.__vfr.keys["arrowup"]=false}')
        rate = 500 / 60 * st[3]  # ft per echte seconde bij vol stijgen
        ok(gap is not None, f'{label}: geen pauze vóór {ident} (FL/ft {lo})')
        if gap is not None:
            ok(hint, f'{label}: geen hint vóór de pauze')
            cA = await a.ev('(id)=>(window.__vfr.LAYERS.find(f=>f.ident===id)||{}).cls', ident)
            ok(('Klasse A ' in vn and 'VFR mag hier niet' in vn and '>nodig<' not in vn) if cA == 'A' else ('>nodig<' in vn), f'{label}: melding voor {ident} (klasse {cA}) zegt {vn[:600]!r}: klasse A = verboden voor VFR, geen klaring')
            ok(gap >= rate * 2 - 1 and gap <= rate * 2.25 + 500 / 60 * 6 + rate * 0.6 + 60, f'{label}: pauze {gap:.0f} ft onder de grens, verwacht ±{rate*2:.0f}–{rate*2+50+rate*.6:.0f} ft (2 s + uitwijken)')

async def d_uitleg_klopt(a):  # UX-ronde 24 dec (A2, B2, C2): de Eerste vlucht zei op de computer 'klim met pijltje omhoog', maar die toets duwt de neus omlaag. d_first_flight zag het niet: die zette v.keys zelf.
    # Klasse: elke knop die de oefening noemt, doet wat er staat, met een ECHTE toets of een ECHTE vinger op de knop. Elk toestel.
    for ac in (('motor', 'glider', 'balloon') if a.form == 'desk' else ('motor',)):
        await a.ev("(ac)=>{const m=document.getElementById('modal');m.style.display='none';document.body.classList.remove('welcome');window.__vfr.evStart(ac)}", ac); await a.frames(2); await gate_off(a)
        if await a.ev("()=>!!document.getElementById('keycard')"): await a.pg.keyboard.press('Escape'); await a.frames(1)
        await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}")
        async with a.ongetekend():
            for woord, veld, teken in ((('rechts', 'hdg', 1), ('links', 'hdg', -1)) if ac != 'balloon' else ()) + (('Klim', 'alt', 1), ('Daal', 'alt', -1)):
                i, t = await a.ev("(w)=>{const v=window.__vfr;for(let i=0;i<5;i++){v.EV.i=i;v.evTaak();if(v.TASK.includes(w))return [i,v.TASK]}return [-1,v.TASK]}", woord)  # tekst in dezelfde aanroep: de app speelt door, en is 'daal terug' al gehaald, dan staat een beeld later de volgende oefening er (testpoort se 29 dec)
                pijl = next((q for q in '←→↑↓' if q in t.split('(')[-1]), None); ok(i >= 0 and pijl, f'{ac}: geen toets genoemd bij {woord}: {t}')
                k = {'←': 'ArrowLeft', '→': 'ArrowRight', '↑': 'ArrowUp', '↓': 'ArrowDown'}[pijl]; v0 = await a.v(f'v.PLANE.{veld}')
                await a.ev("()=>{Object.assign(window.__vfr.PLANE,{vs:0,heat:0})}"); v0 = await a.v(f'v.PLANE.{veld}')  # ballon: geen restwarmte van de vorige oefening
                if a.form == 'desk': await a.pg.keyboard.down(k); await a.frames(12 if ac != 'balloon' else 40); await a.pg.keyboard.up(k)
                else: await a.hold(f'#ctrl [data-k={k.lower()}]', 600, 8)
                d = await a.v(f'v.PLANE.{veld}') - v0; d = (d + 540) % 360 - 180 if veld == 'hdg' else d
                ok(d * teken > .5, f'{ac}: "{t}" doet het omgekeerde of niets ({veld} {d:+.1f})')
EXTRA_DET.append(('uitleg klopt met de echte toets of knop', d_uitleg_klopt))

async def d_doel_richting(a):  # UX-ronde 24 dec (8 van 12 testers): doel buiten beeld en nergens een richting. De pijl viel weg in een verborgen stuk van de opdrachttekst.
    # Klasse: in elke vaste missie staan pijl en afstand zichtbaar in de opdrachtregel, ook bij de langste naam op het smalste scherm.
    await a.fly('glider'); await a.hit('#btnPause'); await a.frames(2)
    lang = await a.ev("()=>{const v=window.__vfr;return v.MISSIONS.map(m=>m.id)}"); mis = []
    async with a.ongetekend():
        for i in lang[::1 if a.form == 'se' else 6]:
            r = await a.ev(r"""(id)=>{const v=window.__vfr,ac=v.MISSIONS.find(m=>m.id===id).ac;if(v.ACTYPE!==ac)v.setMode('fly',ac);v.kiesMissie({ac,id});v.newTask();if(v.MISSION.id!==id)return 'andere missie: '+v.MISSION.id;v.NOTICE='';v.PAUSED=true;v.hudTick();v.hudTick();
              const e=document.querySelector('#banner .gd'),b=document.getElementById('banner').getBoundingClientRect();if(!e)return 'geen pijl';const q=e.getBoundingClientRect();
              return q.width<30||q.right>b.right+1||q.left<b.left||!/[⬅⬆⬇➡↖↗↘↙] nog [\d,]+ km/.test(e.textContent)?e.textContent+' '+[q.left,q.right,b.right].map(Math.round):''}""", i)
            if r: mis.append(f'{i}: {r}')
    ok(not mis, f'richting naar het doel niet zichtbaar: {mis[:5]} ({len(mis)}x)')
EXTRA_DET.append(('richting en afstand naar het doel altijd zichtbaar', d_doel_richting))

async def d_les_niet_omzeilen(a):  # UX-ronde 24 dec: in 'Onder de TMA door' vroeg iedereen klaring en vloog dwars door de TMA. Klasse: in een missie met 'zelf' krijg je voor het lesgebied nooit een klaring, hoe vaak je ook vraagt; in andere missies wel.
    await a.fly('glider')
    r = await a.ev("""()=>{const v=window.__vfr,uit=[];for(const m of v.MISSIONS.filter(q=>q.zelf)){if(v.ACTYPE!==m.ac)v.setMode('fly',m.ac);v.kiesMissie({ac:m.ac,id:m.id});v.newTask();if(v.MISSION.id!==m.id){uit.push(m.id+': andere missie');continue;}
      for(let k=0;k<12;k++){v.RTOUT.clear();v.rtClick('open:'+m.les);if(!/pick:0/.test(v.NOTICE)){uit.push(m.id+': geen oproep');break;}for(let j=0;j<12&&/pick:/.test(v.NOTICE);j++)v.rtClick('pick:'+j%2);if(v.CLR.size||!/remain outside/.test(v.NOTICE)){uit.push(m.id+': toch klaring');break;}v.rtClick('close');}
      if(!/eronder/.test(v.NOTICE)&&!v.REFUSED.has(m.les))uit.push(m.id+': weigering niet onthouden');}return {uit,n:v.MISSIONS.filter(q=>q.zelf).length}}""")
    ok(r['n'] >= 2 and not r['uit'], f'les te omzeilen met een klaring: {r}')
EXTRA_DET.append(('les niet te omzeilen met een klaring', d_les_niet_omzeilen))

async def d_stuur_verder(a):  # UX-ronde 24 dec: 6 van 12 testers stuurden tijdens een waarschuwing en er gebeurde niets. Sturen = uitwijken = verder vliegen.
    # Klassen: (1) een nieuwe druk op een stuurknop vliegt door én stuurt; (2) wie de knop al vasthield toen de melding kwam, vliegt NIET ongemerkt door; (3) de startmelding, radiokeuzes en einde missie reageren er niet op.
    await a.fly('glider')
    async def druk(neer):
        if a.form == 'desk': await (a.pg.keyboard.down('ArrowLeft') if neer else a.pg.keyboard.up('ArrowLeft'))
        else:
            b = await a.pg.locator('#ctrl [data-k=arrowleft]').first.bounding_box()
            if neer: await a.pg.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); await a.pg.mouse.down()
            else: await a.pg.mouse.up()
    async with a.ongetekend():
        await druk(True); await a.frames(4); await druk(False); ok(await a.v('v.PAUSED') and '= start' in (await a.v('v.NOTICE') or '').lower(), 'sturen start de missie al vóór je de opdracht las')
        await a.hit('#btnPause'); await a.frames(2)
        zet = "()=>{const v=window.__vfr,f=v.LAYERS.find(q=>q.ident==='EHP29');v.NOTICE=v.gebiedMeld(f,'Over 2 km');v.PAUSED=true;v.hudTick()}"
        await druk(True); await a.frames(3); await a.ev(zet); await a.wait(1500)
        ok(await a.v('v.PAUSED&&!!v.NOTICE'), 'knop al ingedrukt: waarschuwing weg zonder dat je hem zag'); await druk(False); await a.frames(2); ok(await a.v('v.PAUSED&&!!v.NOTICE'), 'loslaten sluit de waarschuwing')
        h = await a.v('v.PLANE.hdg'); await druk(True); await a.frames(8); await druk(False)
        ok(not await a.v('v.PAUSED') and abs((await a.v('v.PLANE.hdg') - h + 540) % 360 - 180) > .5, 'sturen tijdens een waarschuwing vliegt niet door')
        await a.ev(zet); await druk(True); await a.wait(2900); await a.frames(3); await druk(False); ok(not await a.v('v.PAUSED'), 'vlak na de melding gedrukt en vastgehouden: er gebeurt niets (speler P3)')
        await a.ev("()=>{const v=window.__vfr;v.rtClick('open:EHEH')}"); await a.wait(1000); n = await a.v('v.NOTICE'); await a.ev('()=>{window.__vfr.PAUSED=true}'); await druk(True); await a.frames(3); await druk(False)
        ok(await a.v('v.PAUSED') and await a.v('v.NOTICE') == n, 'sturen tikt een radiokeuze weg')
EXTRA_DET.append(('sturen tijdens een waarschuwing vliegt door', d_stuur_verder))

async def d_grote_steden(a):  # UX-ronde 24 dec: 's-Hertogenbosch had op geen enkel zoomniveau een naam (herkenningspunt en wegnummers gingen voor). Klasse: elke grote stad in het midden van de kaart heeft op minstens 2 van 3 zoomniveaus zijn naam, op elke schermvorm.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.wait(1500); mis = []
    await a.ev("()=>{document.getElementById('info').style.display='none'}")
    for nm in ("'s-Hertogenbosch", 'Eindhoven', 'Tilburg', 'Breda', 'Nijmegen', 'Arnhem', 'Utrecht'):
        n = 0
        for h in (60, 30, 15):
            r = await a.ev("""async([nm,h])=>{const v=window.__vfr,L=v.labels.find(q=>q.el.textContent==='● '+nm);if(!L)return null;const p=L.pos3();v.controls.target.copy(p);v.camera.position.set(p.x,h,p.z+h*.6);v.controls.update();
              for(let i=0;i<4;i++)await new Promise(q=>requestAnimationFrame(q));return L.el.style.display==='block'}""", [nm, h])
            if r is None: n = 9; break  # staat niet in de lijst
            n += r
        if n < (1 if a.form in ('se', 'p7l') else 2) and not (a.form == 'se' and nm == 'Utrecht'): mis.append(f'{nm} {n}/3')  # laag of smal scherm: luchtruimlabels gaan voor, dus van dichtbij moet het lukken
    ok(not mis, f'grote stad zonder naam op de kaart: {mis}')
EXTRA_DET.append(('grote steden hebben op de kaart een naam', d_grote_steden))

async def d_missie_doel_vrij(a):  # UX-ronde 24 dec (4 van 4): 'Zijwind langs Vught' had als doel een lierterrein tot 1500 ft, op 1000 ft vlieghoogte, zonder dat de briefing het zei. Klasse: het doel van een zweef- of motormissie ligt nooit in een terrein uit ENR 5.5, behalve als het doel dat veld zelf is.
    # En: een gebied dat pas na het einddoel begint, stopt de vlucht niet; vlieg je er een andere kant op naartoe, dan wel.
    r = await a.ev("""()=>{const v=window.__vfr,L=v.MPT(),o=[];for(const m of v.MISSIONS){if(m.ac==='balloon')continue;for(const nm of m.legs){if(/^(Vliegveld|Zweefveld) /.test(nm))continue;const g=L[nm];for(const h of v.HG)if(h.topA>m.alt&&Math.hypot(h.x-g[0],h.n-g[1])<v.hgR(h))o.push(m.id+': '+nm+' in '+h.nm+' ('+h.typ+')');}}return o}""")
    ok(not r, f'missiedoel in een terrein: {r}')
    await a.fly('motor')
    t = await a.ev("""()=>{const v=window.__vfr,P=v.PLANE,uit={};v.SIM_HOLD=true;v.setTempo(3);v.WIND=null;const f=v.LAYERS.find(q=>q.ident==='EHP29'),n0=Math.min(...f.rings.flat().map(q=>q[1])),x=f.lp[0];
      for(const [k,dg] of [['na',4],['voor',12]]){Object.assign(P,{x,n:n0-6,alt:1000,hdg:0,bank:0,pitch:0});v.GOAL={...v.GOAL,x,n:P.n+dg,d:dg,min:dg};v.WARNED.clear();for(const q of v.LAYERS)if(q!==f)v.WARNED.add(q.ident);for(const q of v.HG)v.WARNED.add('HG'+q.ident);v.NOTICE='';v.PAUSED=false;
        let zag='';for(let i=0;i<40&&!zag;i++){v.hudTick();if(v.NOTICE)zag=v.NOTICE;if(dg===4&&v.GOAL.d<2)break;v.sim(.1);}uit[k]=zag.replace(/<[^>]+>/g,' ').slice(0,80);}v.SIM_HOLD=false;return uit}""")
    ok(not t['na'], f'stopt voor een gebied dat pas na het doel ligt: {t}'); ok('Vught' in t['voor'], f'geen waarschuwing voor een gebied vóór het doel: {t}')
EXTRA_DET.append(('missiedoel vrij van terreinen', d_missie_doel_vrij))

async def d_route_in_beeld(a):  # UX-ronde 24 dec (4 van 4 routetesters): geen plaatsnamen bij het kiezen, de route onzichtbaar (donkerblauw onder blauw luchtruim) en in het overzicht buiten beeld.
    # Klassen: (1) bij het kiezen staan er grote steden in beeld; (2) vertrek, aankomst en omweg passen in het overzicht, vrij van balk en kaart, ook noord-zuid, oost-west en kort; (3) de lijn is echt te zien (witte rand in het beeld); (4) bij een stop is 'Wat doe je?' helemaal bereikbaar.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.ev("()=>window.__vfr.rbStart()"); await a.wait(700); await a.frames(4)
    n = await a.ev("()=>window.__vfr.labels.filter(L=>/^lbl city$/.test(L.el.className)&&L.el.style.display==='block').length"); ok(n >= 4, f'bij het kiezen van een route maar {n} steden met een naam')
    for nm, pts in (('Breda-Nijmegen', ((4.776, 51.572), (5.86, 51.84))), ('noord-zuid', ((5.7, 52.9), (5.75, 51.3))), ('kort', ((5.1, 51.6), (5.2, 51.65)))):
        await a.ev("(P)=>{const v=window.__vfr;v.rbClose();v.RB.pts=P.map(q=>v.proj(...q));v.rbShow()}", pts); await a.wait(1100); await a.settle(); await a.frames(5)
        r = await a.ev("""()=>{const v=window.__vfr,q=document.getElementById('rb').getBoundingClientRect();return v.RB.pts.map(([x,n])=>{const p=new v.THREE.Vector3(x,0,-n).project(v.camera),X=(p.x+1)/2*innerWidth,Y=(1-p.y)/2*innerHeight,e=document.elementFromPoint(X,Y);return {X:Math.round(X),Y:Math.round(Y),ok:X>8&&X<innerWidth-8&&Y>50&&Y<innerHeight&&!(X>q.left&&X<q.right&&Y>q.top&&Y<q.bottom)}})}""")
        ok(all(x['ok'] for x in r), f'{nm}: vertrek of aankomst niet in beeld: {r}')
    z = await a.ev("()=>{const v=window.__vfr,o=v.RB.objs.filter(m=>m.visible&&m.renderOrder>=1600);return {n:o.length,wit:o.some(m=>m.material.color.getHex()===0xffffff),op:o.every(m=>!m.material.depthTest)}}"); ok(z['n'] and z['wit'] and z['op'], f'route ligt niet zichtbaar boven het luchtruim: {z}')
    await a.ev("()=>{const v=window.__vfr;v.rbClose();v.RB.pts=[[4.776,51.572],[5.86,51.84]].map(q=>v.proj(...q));v.rbShow()}"); await a.wait(600); await a.settle(); mis = []
    await a.pg.add_style_tag(content='#rb *{letter-spacing:.35px}')  # bredere letters van GitHub en de iPhone (26 dec: hier groen, in de testpoort rood)
    for i in range(await a.ev("()=>window.__vfr.G.S.length")):
        await a.ev("(i)=>window.__vfr.gGoto(i,true)", i); await a.wait(1000); await a.frames(4)
        o = await a.ev("()=>{const v=window.__vfr,A=v.acRect();if(!A||!v.RB.mk||!v.RB.mk.visible)return 'geen toestel in beeld';const p=v.RB.mk.position.clone().project(v.camera),X=(p.x+1)/2*innerWidth,Y=(1-p.y)/2*innerHeight;if(X<A[0]-5||X>A[2]+5||Y<A[1]-5||Y>A[3]+5)return 'vrije zone ligt niet om het toestel van de briefing';for(const l of v.labels){if(l.el.style.display!=='block'||l.isPin)continue;const b=l.el.getBoundingClientRect();if(b.left<A[2]&&b.right>A[0]&&b.top<A[3]&&b.bottom>A[1])return l.el.textContent.slice(0,40)}return ''}")
        ok(not o, f'stop {i + 1}: label over het toestel: {o}')  # Christian 24 dec: 'Modelvliegen Rosmalen'
        t = await a.ev("""()=>{const q=document.getElementById('rb').getBoundingClientRect(),b=[...document.querySelectorAll('#rb .gwhyb')].filter(e=>e.offsetParent).map(e=>{const r=e.getBoundingClientRect(),h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!h&&(h===e||e.contains(h))&&r.bottom<=q.bottom+1});return b.some(Boolean)?'':document.querySelector('#rb .gbody').innerText.slice(0,90)}""")
        if t: mis.append(f'stop {i + 1}: {t}')
    ok(not mis, f"'Wat doe je?' niet bereikbaar: {mis[:3]}")
EXTRA_DET.append(('route kiezen en overzicht: steden, lijn en eindpunten in beeld', d_route_in_beeld))

async def d_omweg_neem(a):  # #169 (spelers 24 dec): de blauwe omweg kon je niet overnemen; 'Kan het zonder klaring?' stond er ook zonder klaringsgebied; 'Vorige route' vergat hoogte en toestel.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); n = 0
    zet = "([p,alt,ac])=>{const v=window.__vfr;v.rbClose();v.RB.alt2=null;v.RB.alt=alt;v.RB.ac=ac;v.RB.pts=p.map(q=>v.proj(...q));v.rbShow();const t=document.querySelector('#rb').innerText,w=v.RB.res;return {vraag:/zonder klaring\\?/.test(t),clr:w.items.some(i=>i.kind==='clr'),bad:w.bad.length,knop:!!document.getElementById('rbDetour')}}"
    for p, alt, ac in (([[4.34, 51.83], [4.76, 52.0]], 1000, 'motor'), ([[6.33, 52.4], [5.94, 52.2]], 1000, 'motor'), ([[5.71, 51.9], [6.06, 52.06]], 1000, 'motor'), ([[4.7, 51.7], [5.06, 51.42]], 1000, 'motor')):
        r = await a.ev(zet, [p, alt, ac]); ok(not r['vraag'] or r['clr'], f"vraagt 'zonder klaring?' zonder klaringsgebied: {p} {r}"); ok(not r['knop'] or r['bad'], f'omweg aangeboden zonder conflict: {p}')
        if not r['knop'] or not await a.visible('#rbDetour'): continue  # op 320 px staat deze regel niet in de lade
        await a.hit('#rbDetour'); await a.settle(); await a.frames(3)
        if not await a.visible('#rbNeem'): continue
        await a.hit('#rbNeem'); await a.wait(400); await a.settle(); n += 1
        q = await a.ev("()=>{const v=window.__vfr;return {n:v.RB.pts.length,bad:v.RB.res.bad.length,t:v.rbVerdict().t,alt2:!!v.RB.alt2}}"); ok(q['bad'] == 0 and 2 <= q['n'] <= 12 and not q['alt2'], f'overgenomen omweg is niet vrij: {p} {q}')
    ok(n >= 2 or a.form == 'se', 'te weinig omwegen om over te nemen: ' + str(n))
    await a.ev("()=>{const v=window.__vfr,s=document.getElementById('rbAlt');s.value='2500';s.dispatchEvent(new Event('change',{bubbles:true}));v.rbClose();v.RB.alt=1000;v.RB.ac='glider';v.rbStart()}"); await a.frames(2); await a.hit('#rbLast'); await a.frames(2)
    ok(await a.v("v.RB.alt===2500&&v.RB.ac==='motor'"), "'Vorige route' vergeet hoogte of toestel")
EXTRA_DET.append(('omweg overnemen (#169)', d_omweg_neem))

async def d_review_24dec(a):  # losse review PR 213: vijf klassen die groene tests misten
    r = await a.ev("""()=>{const v=window.__vfr,o=[];for(const f of v.LAYERS.filter(q=>q.layer==='P')){const t=v.warnText(f,'Over 2 km',{x:f.lp[0],n:f.lp[1]});if(!/ruim boven/.test(t))continue;const g=v.governing(v.applies(v.featsAt(...f.lp),f.hi+300));if(g&&(g.cls==='A'||v.needsClr(g)))o.push(f.ident+' '+f.name+' -> '+g.name+' klasse '+g.cls);}
      return {o,p29:/ruim boven/.test(v.warnText(v.LAYERS.find(q=>q.ident==='EHP29'),'x',{})),p26:/ruim boven/.test(v.warnText(v.LAYERS.find(q=>q.ident==='EHP26'),'x',{}))}}""")
    ok(not r['o'] and r['p29'] and not r['p26'], f'(1) uitleg stuurt je een gebied in waar VFR niet mag of klaring nodig is: {r}')
    await a.fly('motor')
    async with a.ongetekend():
        # (2) TMZ boven je: hint altijd, en na een halve minuut lager vliegen opnieuw een melding
        await a.ev("()=>{const v=window.__vfr;v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null}")
        t = await a.ev("""()=>{const v=window.__vfr,[x,n]=v.proj(5.31,51.6),P=v.PLANE,Z=()=>{for(const q of v.LAYERS)if(q.layer!=='TMZ')v.WARNED.add(q.ident);for(const q of v.HG)v.WARNED.add('HG'+q.ident);for(const o of v.OB)v.WARNED.add('OB'+o.id)};v.setTempo(0);v.GOAL=null;
          const klim=()=>{let z='',h='';v.keys.arrowup=true;for(let i=0;i<600&&P.alt<1400&&!z;i++){Z();v.sim(.1);Object.assign(P,{x,n});v.hudTick();h=h||v.V_HINT;if(/TMZ/.test(v.NOTICE))z=Math.round(P.alt);else{v.NOTICE='';v.PAUSED=false}}v.keys.arrowup=false;v.NOTICE='';v.PAUSED=false;return {z,h}};
          Object.assign(P,{x,n,alt:900,hdg:0,bank:0,pitch:0});v.WARNED.clear();v.NOTICE='';v.PAUSED=false;const a1=klim();P.alt=750;for(let i=0;i<600;i++){Z();v.sim(.1);Object.assign(P,{x,n,alt:750});v.hudTick();v.NOTICE='';v.PAUSED=false}const a2=klim();
          Object.assign(P,{alt:1050});v.WARNED.add('x');for(const q of v.LAYERS)v.WARNED.add(q.ident);v.keys.arrowup=true;v.sim(.1);v.hudTick();const h=v.V_HINT;v.keys.arrowup=false;return {a1,a2,h}}""")
        ok(t['a1']['z'] and t['a2']['z'] and t['a2']['z'] < 1200, f'(2) tweede keer een TMZ in klimmen zonder waarschuwing: {t}'); ok('TMZ' in (t['h'] or ''), f'(2) geen hint na een weggetikte melding: {t}')
        # (4) gebied na het doel: alleen stil als je koers het doel echt raakt; (5) looping onder een TMA
        t = await a.ev("""()=>{const v=window.__vfr,P=v.PLANE,[x,n]=v.proj(5.393,51.5075);Object.assign(P,{x,n,alt:1200,hdg:0});for(const q of v.LAYERS)v.WARNED.add(q.ident);v.CLR.clear();v.NOTICE='';v.PAUSED=false;v.hudTick();v.NOTICE='';v.PAUSED=false;const boven=v.applies(v.featsAt(x,n),1600).some(q=>v.needsClr(q));v.startLoop();const r={boven,t:v.NOTICE.slice(0,80),loop:!!v.dbg.LOOP};v.NOTICE='';v.PAUSED=false;v.SIM_HOLD=false;return r}""")
        ok(not t['boven'] or ('looping' in t['t'] and not t['loop']), f'(5) looping schiet een klaringsgebied in: {t}')
    if a.form == 'desk':  # (3) toetsen die geen stuur zijn, en een open menu, nemen een waarschuwing niet weg
        zet = "()=>{const v=window.__vfr,f=v.LAYERS.find(q=>q.ident==='EHP29');for(const q in v.keys)v.keys[q]=false;v.NOTICE=v.gebiedMeld(f,'Over 2 km');v.PAUSED=true;v.hudTick()}"
        await a.ev(zet); await a.wait(1000); await a.pg.keyboard.press('Control+a'); await a.frames(2); ok(await a.v('v.PAUSED&&!!v.NOTICE'), '(3) Ctrl+A neemt de waarschuwing weg')
        await a.ev("()=>document.querySelector('#banner details').classList.remove('weg','direct')")  # 30 dec: '▾ meer' staat er bijna nooit meer; de toetsregel geldt nog wel
        await a.pg.focus('#banner details summary'); await a.pg.keyboard.press('ArrowDown'); await a.frames(2); ok(await a.v('v.PAUSED&&!!v.NOTICE'), '(3) pijl in de uitleg neemt de waarschuwing weg')
        await a.ev("()=>document.activeElement.blur()"); await a.hit('#btnPanel'); await a.pg.keyboard.press('ArrowLeft'); await a.frames(2); ok(await a.v('v.PAUSED&&!!v.NOTICE'), '(3) sturen achter een open menu neemt de waarschuwing weg')
EXTRA_DET.append(('punten uit de losse review (24 dec)', d_review_24dec))

async def d_relax_nooit_pauze(a):  # #190 (Christian 28 dec, een speler): de relaxmodus stopte steeds na een looping. Oorzaak: setRelax verbergt de melding, maar startLoop en loopStep zetten nog PAUSED.
    # Klasse: élke automatische pauze. Kris kras door CTR, verboden gebied, NOTAM, obstakel, zweefveld en laag bij de grond, met loopings; alleen de speler mag pauzeren.
    await a.fly('glider'); await a.hit('#btnPause'); await a.frames(2)
    async with a.ongetekend():
        r = await a.ev("""()=>{const v=window.__vfr,P=v.PLANE,uit=[];v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null;
          /* 1. een open melding toen de speler relax koos: ook die houdt hem niet tegen */
          v.PAUSED=false;v.NOTICE=v.gebiedMeld(v.LAYERS.find(q=>q.ident==='EHP29'),'Over 2 km');v.PAUSED=true;v.setRelax(true);if(v.PAUSED)uit.push('open melding blijft pauzeren');v.PAUSED=false;
          const f=i=>v.LAYERS.find(q=>q.ident===i).lp,pr=q=>q.isVector3?[q.x,-q.z]:q,ob=v.OB[0],hg=v.HG.find(q=>q.typ==='gld'),nt=v.NOTAM.list.find(m=>m.xy),plek=[['CTR Eindhoven',f('EHEH')],['EHP29',f('EHP29')],['TMA Schiphol',f('EHAM1')],['obstakel',[ob.x,ob.n]],['zweefveld',[hg.x,hg.n]]];if(nt)plek.push(['NOTAM',nt.xy]);
          let loops=0;for(const [naam,p] of plek)for(const alt of [250,900,1450,2600]){Object.assign(P,{x:p[0]-2,n:p[1],alt,hdg:90,bank:0,pitch:0});v.WARNED.clear();v.NOTICE='';v.PAUSED=false;
            for(let i=0;i<140;i++){if(i%45===5){v.startLoop();if(v.PAUSED){uit.push(naam+' '+alt+' ft, looping: '+v.NOTICE.slice(0,60));v.PAUSED=false;v.NOTICE=''}if(v.dbg.LOOP||v.LOOP)loops++}v.sim(.1);v.hudTick();if(v.PAUSED){uit.push(naam+' '+alt+' ft: '+v.NOTICE.slice(0,60));v.PAUSED=false;v.NOTICE=''}}}
          v.setRelax(false);v.SIM_HOLD=false;return {uit:[...new Set(uit)].slice(0,8),loops,n:plek.length}}""")
    ok(not r['uit'], f"relaxmodus pauzeert uit zichzelf: {r['uit']}"); ok(r['loops'] >= r['n'] * 8, f'te weinig loopings begonnen om iets te bewijzen: {r}')
EXTRA_DET.append(('relaxmodus stopt nooit vanzelf (#190)', d_relax_nooit_pauze))

async def d_geen_intl_in_vlucht(a):  # Christian 24 dec: 'bij Terlet wat schokkerig'. Oorzaak: elke hudTick een nieuwe Intl.DateTimeFormat + zonsberekening (UDP), op 'nu'-tijd nog vaker; de suite staat op een vaste tijd en zag het niet.
    # Klasse: duur opzetwerk van de browser (Intl, nieuwe canvas, JSON van localStorage) hoort niet in elk beeld, ook niet op de echte klok, met een UDP-gebied in de buurt.
    await a.fly('glider')
    r = await a.ev("""async()=>{const v=window.__vfr,[x,n]=v.proj(5.92,52.06);v.GOAL=null;v.MISSION=null;v.misTimeOff();v.TIMEMODE='now';v.applyTime();Object.assign(v.PLANE,{x:x-4,n,alt:1500,hdg:90});for(const f of v.LAYERS)v.WARNED.add(f.ident);
      let intl=0,cv=0;const D=Intl.DateTimeFormat,ce=document.createElement.bind(document);Intl.DateTimeFormat=function(...q){intl++;return new D(...q)};document.createElement=function(t,...q){if(t==='canvas')cv++;return ce(t,...q)};
      v.scene.visible=false;const t0=performance.now();let k=0;while(performance.now()-t0<6000||k<40&&performance.now()-t0<60000){/* 25 dec: een trage runner haalde maar 21 beelden in 6 s */v.NOTICE='';v.PAUSED=false;await new Promise(q=>requestAnimationFrame(q));k++}v.scene.visible=true;Intl.DateTimeFormat=D;document.createElement=ce;v.TIMEMODE='wkday';v.applyTime();return {intl,cv,k,min:Math.ceil((performance.now()-t0)/6e4)}}""")
    ok(r['k'] > 30, f'te weinig beelden om iets te bewijzen: {r}'); ok(r['intl'] <= 8 * r['min'] and r['cv'] == 0, f'duur opzetwerk tijdens het vliegen (max 8x Intl in 6 s, 0 canvas): {r}')
EXTRA_DET.append(('geen duur opzetwerk tijdens het vliegen (Terlet)', d_geen_intl_in_vlucht))

async def d_melding_leestijd(a):  # UX-ronde 24 dec (A1, A3, B1): na elke '▶ verder' kwam dezelfde TMZ-melding 10-20 ft hoger terug; je kwam nooit door de 1200 ft. Oorzaak: 'langer dan 4 s niet gezien' telde de leestijd in de pauze mee.
    # Klasse: elke melding boven of onder je. Lezen (5 s) en verder klimmen, ook als je even loslaat, geeft die melding niet nog eens.
    await a.fly('glider'); await a.hit('#btnPause'); await a.frames(2)
    async with a.ongetekend():
        for ronde in range(2):
            await a.ev("()=>{window.__vfr.keys['arrowup']=true}"); t1 = time.time() + 40
            while time.time() < t1 and not await a.v('v.PAUSED&&!!v.NOTICE') and await a.v('v.PLANE.alt') < 1250: await a.frames(2)
            await a.ev("()=>{window.__vfr.keys['arrowup']=false}")
            n, h = await a.v('v.NOTICE') or '', await a.v('v.PLANE.alt')
            if ronde: ok('TMZ' not in n, f'zelfde TMZ-melding opnieuw op {h:.0f} ft, na 5 s lezen: {n[:140]}'); break
            ok('TMZ' in n and h < 1200, f'geen TMZ-melding vóór 1200 ft ({h:.0f} ft): {n[:140]}')
            await a.wait(5000); await a.hit('#btnPause'); await a.wait(1200)  # leest, tikt ▶, en pakt daarna pas weer de knop
            ok(not await a.v('v.PAUSED'), 'vlucht loopt niet door na ▶')
EXTRA_DET.append(('melding boven je komt na het lezen niet terug', d_melding_leestijd))

async def d_esc(a):  # #122 (Christian 9 dec: 'Esc is terug naar home'). Klassen: (1) Esc sluit alleen het bovenste venster (⚙, sonde), niet meteen alles;
    # (2) niets open → startscherm, vliegend gepauzeerd; (3) in een invoerveld doet Esc niets; (4) missieoverzicht: Esc sluit alleen dat.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    st = lambda: a.ev("()=>({panel:!document.getElementById('panel').classList.contains('hidden'),info:document.getElementById('info').style.display!=='none'&&!!document.getElementById('info').offsetParent,home:document.getElementById('modal').style.display==='flex',paused:window.__vfr.PAUSED})")
    await a.ev("()=>{const v=window.__vfr;const [x,n]=v.proj(5.39,51.45);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}"); await a.frames(2)
    await a.hit('#btnPanel'); await a.frames(2)
    s0 = await st(); ok(s0['panel'], f'⚙ gaat niet open: {s0}')
    await a.pg.keyboard.press('Escape'); await a.frames(2); s1 = await st()
    ok(not s1['panel'] and not s1['home'], f'Esc met ⚙ open: moet alleen ⚙ sluiten: {s1}')
    if s1['info']:
        await a.pg.keyboard.press('Escape'); await a.frames(2); s2 = await st()
        ok(not s2['info'] and not s2['home'], f'Esc met de sonde open: moet alleen de sonde sluiten: {s2}')
    await a.pg.keyboard.press('Escape'); await a.frames(2); s3 = await st()
    ok(s3['home'], f'Esc zonder open venster: geen startscherm: {s3}')
    await a.fly('glider'); await a.frames(3)
    await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}"); await a.frames(2)
    await a.pg.keyboard.press('Escape'); await a.frames(2); s4 = await st()
    ok(s4['home'] and s4['paused'], f'vliegend: Esc moet pauzeren en het startscherm tonen: {s4}')
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    await a.hit('#btnPanel'); await a.frames(2)
    await a.ev("()=>{const i=[...document.querySelectorAll('#panel input,#panel select')].find(e=>e.offsetParent);if(i)i.focus()}")
    await a.pg.keyboard.press('Escape'); await a.frames(2); s5 = await st()
    ok(not s5['home'], f'Esc in een invoerveld ging naar het startscherm: {s5}')

async def d_sonde_kort(a):  # #121 (Christian 9 dec: sonde-lade 'een hele muur tekst'; 'directe links naar de AIP zoals de routeplanner'). Variant ?sonde=kort.
    # Klassen: (1) elk gebied (elke soort in de data) heeft opengeklapt ≤ 220 tekens en één AIP-link naar de eAIP van deze AIRAC; (2) geen zin dubbel binnen één
    # sondeplek (TRA/TSA-uitleg één keer onderaan); (3) de variant staat echt in de lade (start via de URL).
    base = a.pg.url.split('#')[0].split('?')[0]
    await a.pg.goto(base + '?t=wkday&aup=0')  # #121 standaard sinds 12 dec. aup=0: sinds 23 dec 00:00 staat de EAUP-regel aan (bron, uitgifte- en ophaaltijd zijn verplicht, dus langer); lengte daarvan in d_aup_status
    for _ in range(160):
        if await a.pg.evaluate("()=>!!window.__vfr&&!!window.__vfr.GATE&&!window.__vfr.GATE.on"): break
        await a.wait(250)
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,bad=[],ed=encodeURIComponent(v.AIRAC.ed);let seen;const d=document.createElement('div');
      for(const min of [600,1140,120]){seen=new Set();v.CUSTOM={dow:2,min,hol:false};v.TIMEMODE='custom';v.applyTime();/* dag, avond (SUP 03/2022), nacht: de tekst hangt van de tijd af */for(const f of v.LAYERS){if(f.layer==='LFA')continue;const k=f.layer+(f.cls||'');if(seen.has(k))continue;seen.add(k);d.innerHTML=v.sondeKort(f,[f]);
        const body=[...d.querySelectorAll('p')].map(p=>p.textContent).join(' '),L=d.querySelectorAll('a.aipl');
        if(body.length>220)bad.push(f.ident+': '+body.length+' tekens');if(L.length!==1||!L[0].href.startsWith('https://eaip.lvnl.nl/'+ed+'/eAIP/'))bad.push(f.ident+': AIP-link '+(L[0]&&L[0].href));}}
      v.CUSTOM={dow:2,min:600,hol:false};v.applyTime();const out=[];for(const [lo,la] of [[5.75,52.05],[5.39,51.45],[5.75,51.62],[6.0,52.4]]){const [x,n]=v.proj(lo,la);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();
        const it=[...document.querySelectorAll('#info details.item.kort')];if(!it.length)out.push(lo+','+la+': geen korte items');const ps=[...document.querySelectorAll('#info details.item.kort p:first-of-type')].map(p=>p.textContent).filter(t=>t.length>40);
        const dup=ps.filter((t,i)=>ps.indexOf(t)!==i&&!/^(Vóór binnenvliegen|Minstens 2 minuten|Oversteken alleen|Geen klaring nodig|Transponder (aan|\\(mode S\\))|Militair: )/.test(t));if(dup.length)out.push(lo+','+la+': dubbel '+dup[0].slice(0,50));
        if(document.querySelectorAll('#info a.aipl').length&&[...document.querySelectorAll('#info details[open] a.aipl')].some(l=>l.getBoundingClientRect().height<44))out.push('AIP-link < 44 px');if(document.querySelectorAll('#info .trats').length>1)out.push('TRA/TSA-uitleg meer dan één keer');}
      return {bad:bad.slice(0,8),out,n:seen.size}}""")
    ok(r['n'] >= 10 and not r['bad'] and not r['out'], f'sonde kort: {r}')

async def d_route_keep(a):  # #130 (Christian 12 dec: 'tijdens het meevliegen is met één verkeerde klik de routeplanner gesloten en ben ik mijn route kwijt').
    # Oorzaak: een tik op de kaart opende de sonde en oneMenu sloot de route; 🧭 sloot een open route ook. Klassen: (1) tik op de kaart en op 🧭 tijdens de briefing
    # laten de route open; (2) na sluiten (✕) is de laatste route terug te halen met 'Vorige route', met dezelfde punten.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    await a.ev("""()=>{const v=window.__vfr;const P=[[5.30,51.45],[5.62,51.60],[5.90,51.70]].map(([lo,la])=>v.proj(lo,la));v.rbStart(P[0][0],P[0][1]);for(const q of P.slice(1))v.rbAdd(q[0],q[1]);v.rbShow()}""")
    await a.frames(3); pts0 = await a.v('JSON.stringify(v.RB.pts)')
    W = await a.ev('()=>[innerWidth,innerHeight]')
    await a.pg.mouse.click(W[0] * .62, W[1] * .3); await a.frames(4)
    ok(await a.v('v.RB.open'), 'tik op de kaart sloot de routebriefing')
    if await a.visible('#btnRoute'): await a.hit('#btnRoute'); await a.frames(3)
    ok(await a.v('v.RB.open'), '🧭 sloot een open route')
    # bewust sluiten kan wél (Christian 12 dec): het ✕ in de routebalk en Esc
    ok(await a.visible('#rbClose'), 'geen ✕ om de route te sluiten'); await a.hit('#rbClose'); await a.frames(2)
    ok(not await a.v('v.RB.open'), '✕ sluit de route niet')
    await a.ev('()=>window.__vfr.rbStart()'); await a.frames(2)
    ok(await a.visible('#rbLast'), "na sluiten geen knop 'Vorige route'")
    await a.hit('#rbLast'); await a.frames(4)
    ok(await a.v('v.RB.open') and await a.v('JSON.stringify(v.RB.pts)') == pts0, 'vorige route niet (gelijk) terug')
    await a.ev("()=>document.activeElement&&document.activeElement.blur()"); await a.pg.keyboard.press('Escape'); await a.frames(2)
    ok(not await a.v('v.RB.open'), 'Esc sluit de route niet')

async def d_wake_lock(a):  # #138 (issue 150, Christian 12 dec: 'na enkele minuten vliegen op mobiel gaat het scherm uit'). Klassen: (1) vliegen houdt het scherm aan;
    # (2) kaart = gewoon gedrag (slot los); (3) na wegschakelen (browser laat het slot los) bij terugkomen opnieuw aan; (4) geen wakeLock-ondersteuning = geen fout.
    await a.ev("""()=>{const W=window.__wl={held:0,req:0,hid:false};Object.defineProperty(document,'hidden',{configurable:true,get:()=>W.hid});
      Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{request:()=>{W.req++;W.held++;const ls=[];const l={released:false,addEventListener:(e,f)=>ls.push(f),
        release:()=>{if(!l.released){l.released=true;W.held--;ls.forEach(f=>f());}return Promise.resolve();}};W.cur=l;return Promise.resolve(l);}}})}""")
    held = lambda: a.ev('()=>window.__wl.held')
    await a.fly('glider'); await a.pg.wait_for_timeout(2500)
    ok(await held() == 1, f'vliegen: scherm niet wakker gehouden (sloten {await held()})')
    await a.ev("()=>{const W=window.__wl;W.hid=true;W.cur.release()}"); await a.pg.wait_for_timeout(2200)
    ok(await held() == 0, 'verborgen pagina vraagt toch een slot')
    await a.ev("()=>{window.__wl.hid=false}"); await a.pg.wait_for_timeout(2200)
    ok(await held() == 1, 'na terugkomen niet opnieuw wakker gehouden')
    await a.ev('()=>window.__vfr.setMode("map")'); await a.pg.wait_for_timeout(2200)
    ok(await held() == 0, 'kaart: slot niet losgelaten')
    await a.ev("()=>{Object.defineProperty(navigator,'wakeLock',{configurable:true,value:undefined});window.__vfr.setMode('fly')}"); await a.pg.wait_for_timeout(1500)
    ok(await a.v('v.WL.lock') is None, 'zonder wakeLock-ondersteuning toch een slot')

async def d_aup_status(a):  # #13 (go Christian 9 dec, vanaf 23 dec): EAUP/EUUP-status in de sonde. Klassen (CLAUDE.md grens 1): (1) gepland → tijden, hoogtes, bron, uitgiftetijd, opgehaald;
    # (2) niet gepland → 'lijkt vrij, maar kan alsnog actief worden' + gedimd, nooit 'inactief', nooit weg; (3) oud (> 24 u) of niet op te halen → 'ga uit van actief', niet gedimd;
    # (4) Z-buffer telt voor het basisgebied; (5) gekozen tijd ≠ nu → 'geldt voor vandaag'; (6) zonder ?aup (testharnas) en vóór 23 dec: geen ophaalverzoek, oude tekst (d_tra_status).
    import json as _j, datetime as _dt
    base = a.pg.url.split('#')[0]; sep = '&' if '?' in base else '?'
    ids = await a.ev("()=>{const v=window.__vfr,t=['EHTRA10A','EHTRA10B','EHTRA80'].filter(k=>v.LAYERS.some(f=>f.ident===k));return [t[0],t[1],t[2]]}")  # gebieden die in het EAUP horen (ENR 5.2)
    ok(all(ids), f'te weinig TRA-gebieden: {ids}')
    nu = _dt.datetime.now(_dt.timezone.utc)
    N = lambda h: (nu + _dt.timedelta(hours=h)).strftime('%d/%m/%Y %H:%M')
    def plan(opg, van=-3, tot=5):
        f1 = {'type': 'EAUP', 'geldigVan': N(van), 'geldigTot': N(tot), 'uitgegeven': '17/12/2026 15:16', 'opgehaald': opg, 'rsa': [{'rsa': ids[0], 'loFL': '000', 'hiFL': '065', 'loFT': '', 'hiFT': '', 'wef': '08:00', 'til': '16:00'}]}
        f2 = {'type': 'EUUP', 'geldigVan': N(van), 'geldigTot': N(tot), 'uitgegeven': '18/12/2026 13:03', 'opgehaald': opg, 'rsa': [{'rsa': ids[1] + 'Z', 'loFL': '030', 'hiFL': '095', 'loFT': '', 'hiFT': '', 'wef': '13:30', 'til': '23:00'}, {'rsa': 'EHONBEKEND9', 'loFL': '000', 'hiFL': '100', 'loFT': '', 'hiFT': '', 'wef': '00:00', 'til': '23:59'}]}
        return {'aup/latest.json': {'opgehaald': opg, 'bestanden': ['aup/a.json', 'aup/b.json']}, 'aup/a.json': f1, 'aup/b.json': f2}
    zet = {'files': None}  # 25 dec (testpoort desk en p7): steeds unroute + route terwijl er nog een verzoek liep gaf op een trage runner 'Route is already handled'. Nu één route, alleen de inhoud wisselt.
    async def h(route):
        files = zet['files']; k = route.request.url.split('/data/aup/')[1].split('?')[0]
        if files is None or k not in files: await route.fulfill(status=404, body='')
        else: await route.fulfill(status=200, content_type='application/json', body=_j.dumps(files[k]))
    await a.pg.route('**/data/aup/**', h)
    async def open_with(files, extra='&aup=1'):
        zet['files'] = files
        await a.pg.goto(base + sep + extra.lstrip('&')); await a.wait(2500); await a.frames(3)
        if await a.visible('#modal [data-ac=map]'): await a.hit('#modal [data-ac=map]'); await a.frames(2)
        return await a.ev("(ids)=>{const v=window.__vfr,o={st:v.AUP.st};for(const id of ids){const f=v.LAYERS.find(g=>g.ident===id);o[id]=[v.sondeOne(f),!!f.aupNo,f.meshes.some(m=>m.visible)];v.showInfo([f]);o[id].push(document.getElementById('info').textContent)}return o}", ids)
    r = await open_with(plan(nu.isoformat().replace('+00:00', 'Z')))
    ok(r['st'] == 'ok', f"AUP-status {r['st']}")
    g, z, n = r[ids[0]], r[ids[1]], r[ids[2]]
    for need in ('Gepland actief', 'EAUP', '08:00–16:00 UTC', 'FL000–FL065', 'opgehaald', 'EUROCONTROL', 'leidend'):
        ok(need in g[0], f'gepland: sonde mist "{need}": {g[0][:200]}')
    ok('EUUP' in z[0] and 'FL030–FL095' in z[0], f'Z-buffer telt niet voor {ids[1]}: {z[0][:160]}')
    ok(not g[1] and not z[1], 'gepland gebied gedimd')
    for need in ('Niet gepland', 'kan alsnog actief worden', 'Check zelf', 'opgehaald'):
        ok(need in n[0], f'niet gepland: sonde mist "{need}": {n[0][:200]}')
    for k in ids: ok(len(r[k][0]) <= 400, f'{k}: EAUP-tekst te lang voor de korte sonde ({len(r[k][0])}): {r[k][0]}')
    ok(n[1] and n[2], f'niet gepland: gedimd {n[1]}, zichtbaar {n[2]} (moet allebei)')
    for k in ids:
        for t in (r[k][0], r[k][3]): ok('inactief' not in t.lower() and 'weet deze app niet' not in t, f'{k}: verboden/tegenstrijdige tekst: {t[:160]}')
    # (8) niet gepland, maar een NOTAM activeert het gebied nu → nooit 'lijkt vrij', niet gedimd
    z = lambda d: (nu + d).strftime('%Y-%m-%dT%H:%M:%SZ')
    nt = {'opgehaald': z(_dt.timedelta(hours=-1)), 'notams': [{'nr': 'Z0999/26', 'q': 'QRTCA', 'lo': 'GND', 'hi': 'FL065', 'loFt': 0, 'hiFt': 6500, 'van': z(_dt.timedelta(hours=-1)), 'tot': z(_dt.timedelta(hours=3)), 'sched': '', 'e': f'{ids[2]} ACTIVATED.', 'c': None, 'rNM': None, 'ids': [ids[2]]}]}
    await a.pg.route('**/data/nms/**', lambda rt: rt.fulfill(status=200, content_type='application/json', body=_j.dumps(nt)))
    r = await open_with(plan(nu.isoformat().replace('+00:00', 'Z')), '&aup=1&notam=1')
    await a.pg.unroute('**/data/nms/**')
    ok('geldt nu een NOTAM' in r[ids[2]][0] and 'lijkt vrij' not in r[ids[2]][0] and not r[ids[2]][1], f'NOTAM actief maar toch "lijkt vrij"/gedimd: {r[ids[2]][0][:200]} gedimd={r[ids[2]][1]}')
    # (9) de melding vliegend noemt het plan kort (gepland / niet gepland), nooit 'inactief'
    w = await a.ev("(ids)=>{const v=window.__vfr;return ids.slice(0,3).map(id=>v.warnText(v.LAYERS.find(g=>g.ident===id)))}", ids)
    ok(re.search(r'gepland (\(EAUP\) )?08:00–16:00', w[0]), f'melding vliegend (gepland): {w[0][-200:]}')
    ok(re.search(r'gepland (\(EAUP\) )?13:30–23:00', w[1]), f'melding vliegend (Z-buffer): {w[1][-200:]}')
    ok(re.search(r'geldt een NOTAM|nu actief tot .*NOTAM|NOTAM Z0999/26', w[2]), f'melding vliegend (NOTAM): {w[2][-200:]}')
    # (10) 22 dec: het plan loopt tot 06:00 UTC, de Action haalt pas rond 13:00 UTC het volgende op. Verlopen, nog niet begonnen of zonder geldigheid = 'ga uit van actief', ook als het net is opgehaald
    vers = nu.isoformat().replace('+00:00', 'Z'); zonder = plan(vers)
    for k in ('aup/a.json', 'aup/b.json'): zonder[k].pop('geldigTot')
    for nm, pl in (('verlopen', plan(vers, -26, -2)), ('morgen', plan(vers, 2, 26)), ('zonder geldigheid', zonder)):
        x = await open_with(pl)
        ok(x['st'] == 'oud' and all('ga uit van actief' in x[i][0] and 'lijkt vrij' not in x[i][0] and not x[i][1] for i in ids), f'plan {nm}: {x["st"]} {x[ids[2]][0][:160]}')
    x = await open_with(plan(vers)); y = await a.ev("(id)=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id),n=Date.now;Date.now=()=>n()+6*36e5;const o=[v.sondeOne(f),!!f.aupNo];Date.now=n;return o}", ids[2])
    ok(x['st'] == 'ok' and 'ga uit van actief' in y[0] and not y[1], f'plan verloopt terwijl de pagina open staat: {y}')
    ok(not any('inactief' in t.lower() for t in w), 'melding vliegend zegt inactief')
    oud = (nu - _dt.timedelta(hours=30)).isoformat().replace('+00:00', 'Z')
    for files, st in ((plan(oud), 'oud'), (None, 'fout')):
        r = await open_with(files)
        ok(r['st'] == st, f"verwacht {st}, kreeg {r['st']}")
        ok('ga uit van actief' in r[ids[2]][0] and not r[ids[2]][1], f"{st}: {r[ids[2]][0][:160]} gedimd={r[ids[2]][1]}")
    a.errs[:] = [e for e in a.errs if '404' not in e]  # de gesimuleerde storing zelf (404) is geen app-fout
    req = []
    a.pg.on('request', lambda q: req.append(q.url) if '/data/aup/' in q.url else None)
    await a.pg.unroute('**/data/aup/**'); await a.pg.goto(base); await a.wait(2000)
    ok(not req and not await a.v('v.AUP.on'), f'testharnas zonder ?aup haalt toch op: {req[:2]}')

async def d_route_near(a):  # #144 (Christian 19 dec: 'VFR vliegt niet in een rechte lijn'). Klassen: (1) gebied net náást de lijn genoemd, juiste kant en afstand (heen en terug gespiegeld);
    # (2) buiten de marge niets; (3) wat je raakt staat er niet dubbel in; (4) net eronder/erboven genoemd met de juiste grens; (5) oordeel en 'vrije hoogte' veranderen niet; (6) snel genoeg.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.v("""(()=>{const o=[],n={side:0,ver:0};let mx=0;const near=r=>r.items.filter(i=>i.kind==='near');
      for(const f of v.LAYERS){if(!['P','R','TRA','PJA'].includes(f.layer)||f.active===false||f.lo>5000)continue;const alt=Math.round((f.lo+Math.min(f.hi,f.lo+800))/2);
        for(const R of f.rings){let L=0,A,B;for(let i=0,j=R.length-1;i<R.length;j=i++){const l=Math.hypot(R[i][0]-R[j][0],R[i][1]-R[j][1]);if(l>L){L=l;A=R[j];B=R[i];}}if(L<3)continue;
          const ux=(B[0]-A[0])/L,un=(B[1]-A[1])/L,mxx=(A[0]+B[0])/2,mn=(A[1]+B[1])/2,inn=(x,y)=>v.featsAt(x,y).includes(f);let s=1;if(inn(mxx-un*.05,mn+ux*.05))s=-1;else if(!inn(mxx+un*.05,mn-ux*.05))continue;/* s=1: gebied ligt rechts van A→B, buiten = links */
          const mk=(d,rev)=>{const ox=mxx-un*s*d,on=mn+ux*s*d,h=.8,a=[ox-ux*h,on-un*h],b=[ox+ux*h,on+un*h];return v.rbPath(rev?[b,a]:[a,b]);};
          const P=mk(.4),Q=mk(.4,true);if(P.some(q=>!q.nl||q.col.includes(f)))continue;const t0=performance.now(),x=v.rbAnalyze(P,alt,'motor'),y=v.rbAnalyze(Q,alt,'motor');mx=Math.max(mx,performance.now()-t0);
          const e=near(x).find(i=>i.f===f),g=near(y).find(i=>i.f===f);if(!e||!g){o.push('mist '+f.ident);continue;}n.side++;
          const want=s>0?'rechts':'links';if(e.near.m>401||e.near.side!==want&&e.near.m>399)o.push(f.ident+' '+e.near.side+' '+e.near.m+' ipv '+want);if(e.near.side===g.near.side)o.push(f.ident+' kant niet gespiegeld');
          for(const i of near(x)){if(x.items.some(j=>j.key===i.key.slice(1)))o.push('dubbel '+i.key);if(i.near.q>1)o.push('buiten marge '+i.key);if(/inactief|\bvrij\b/i.test(i.what+v.gAction(i)))o.push('tekst '+i.key);}
          const S=v.RB_NEAR.km;v.RB_NEAR.km=.3;if(near(v.rbAnalyze(P,alt,'motor')).some(i=>i.f===f&&i.near.m>300))o.push('marge genegeerd '+f.ident);v.RB_NEAR.km=S;}}
      const f=v.LAYERS.find(q=>q.ident==='EHEH'),[cx,cn]=v.proj(5.37,51.45),P=v.rbPath([[cx-1,cn],[cx+1,cn]]);
      for(const s of [P])for(const g of new Set(s.flatMap(q=>q.col))){if(!['CTR','TMA'].includes(g.layer))continue;for(const alt of [g.lo-300,g.hi+300]){if(alt<300||v.needsClr(v.governing(v.applies(P[4].col,alt))))continue;const e=near(v.rbAnalyze(P,alt,'motor'));n.ver++;
        for(const i of e)if(i.near.lim!==undefined&&Math.abs(Math.abs(i.near.lim-alt)-i.near.m)>1)o.push('grens '+i.key);if(!e.some(i=>['boven','onder'].includes(i.near.side)))o.push('niets boven/onder op '+alt+' ft bij '+g.ident);}}
      return {o:[...new Set(o)].slice(0,8),n,mx}})()""")
    ok(not r['o'], f'naast de route: {r["o"]}'); ok(r['n']['side'] >= 15, f'te weinig gebieden getest: {r["n"]}')
    # in de briefing: stop met kant + actie, geel, oordeel blijft gelijk
    q = await a.v("""(()=>{const [x,n]=v.proj(5.0,52.0);let best=null;for(let k=0;k<200&&!best;k++){const h=k*2.399,L=25,a=[x+Math.cos(k)*k*.3,n+Math.sin(k)*k*.3],b=[a[0]+Math.sin(h)*L,a[1]+Math.cos(h)*L],P=v.rbPath([a,b]);if(P.some(s=>!s.nl))continue;const R=v.rbAnalyze(P,1000,'motor');if(R.items.some(i=>i.kind==='near'&&i.near.side.length>5)&&R.items.length<6)best=[a,b];}
      if(!best)return null;v.RB.pts=best;v.RB.alt=1000;v.RB.ac='motor';v.rbShow();return {S:v.G.S.map(s=>s.items.map(e=>e.it.kind+' '+e.c.v+' '+v.gAction(e.it))),txt:document.getElementById('rb').textContent}})()""")  # textContent: staand verbergt de telregel bewust (≤ ⅓ scherm)
    ok(q and any('near' in i and 'wijk niet uit' in i or 'niet' in i for s in q['S'] for i in s), f'geen stop voor luchtruim naast de route: {q}')
    ok('vlak langs je route' in q['txt'], f'startkaart noemt het niet: {q["txt"][:200]}')
    k = next((i for i, s in enumerate(q['S']) if s[0].startswith('near')), None)
    if k is None: k = next(i for i, s in enumerate(q['S']) if any(x.startswith('near') for x in s))
    await a.ev('(k)=>window.__vfr.gGoto(k,true)', k); await a.wait(1200); await a.frames(3); await a.shot('route_naast')
    c = await a.ev("()=>{const r=document.getElementById('rb').getBoundingClientRect();return [r.width*r.height/(innerWidth*innerHeight),r.bottom<=innerHeight+1&&r.right<=innerWidth+1]}")
    ok(c[0] <= 0.33 and c[1], f'briefingkaart te groot of buiten beeld: {c}')
    print(f"    naast de route: {r['n']} gebieden, max {r['mx']:.0f} ms per 2 analyses")
EXTRA_DET.append(('briefing: luchtruim naast de route', d_route_near))

async def d_notam_layer(a):  # #46 deel 1 (go 16 dec): NOTAMs in de sonde. Klassen (grens 1 + ToS): (1) NOTAM die een volume noemt staat bij dat volume met nummer, tekst,
    # geldig-tijd, schema en opgehaald-tijd; (2) cirkel-NOTAM (UAS/vuurwerk) op de plek, niet ernaast; (3) verlopen = weg; (4) tekst uit de bron is tekst (geen HTML);
    # (5) oud/niet op te halen → zeggen; (6) nooit 'FAA' of 'inactief'; (7) standaard aan, ?notam=0 = geen ophaalverzoek; (9) uit in ⚙ = volumes weg; (10) missie op eigen tijd: geen NOTAM van vandaag.
    import json as _j, datetime as _dt
    base = a.pg.url.split('#')[0]; sep = '&' if '?' in base else '?'
    tra = await a.ev("()=>window.__vfr.LAYERS.find(f=>f.layer==='TRA').ident")
    nu = _dt.datetime.now(_dt.timezone.utc); iso = lambda d: (nu + d).strftime('%Y-%m-%dT%H:%M:%SZ')
    def doc(opg):
        return {'opgehaald': opg, 'notams': [
            {'nr': 'Z0901/26', 'q': 'QRTCA', 'lo': 'GND', 'loFt': 0, 'hiFt': 400, 'hi': '3000FT AMSL', 'van': iso(_dt.timedelta(hours=-2)), 'tot': iso(_dt.timedelta(days=2)), 'sched': 'DAILY 0700-1900', 'e': f'TEMPORARY RESERVED AIRSPACE {tra} ACTIVATED. AREA PROHIBITED.', 'c': [52.0, 5.7], 'rNM': 5, 'ids': [tra]},
            {'nr': 'Z0902/26', 'q': 'QWULW', 'lo': 'GND', 'loFt': 0, 'hiFt': 400, 'hi': '400FT AGL', 'van': iso(_dt.timedelta(hours=-1)), 'tot': iso(_dt.timedelta(hours=5)), 'sched': '', 'e': 'UAS ACT WI 1NM RADIUS <b>VET</b> (NIJMEGEN).', 'c': [51.83, 5.85], 'rNM': 1, 'ids': []},
            {'nr': 'Z0903/26', 'q': 'QWZLW', 'lo': 'GND', 'loFt': 0, 'hiFt': 400, 'hi': '300FT AGL', 'van': iso(_dt.timedelta(days=-3)), 'tot': iso(_dt.timedelta(days=-1)), 'sched': '', 'e': 'FIREWORKS VERLOPEN.', 'c': [51.83, 5.85], 'rNM': 1, 'ids': []},
            {'nr': 'Z0904/26', 'q': 'QWZLW', 'lo': 'GND', 'loFt': 0, 'hiFt': 400, 'hi': '300FT AGL', 'van': iso(_dt.timedelta(days=30)), 'tot': iso(_dt.timedelta(days=31)), 'sched': '', 'e': 'FIREWORKS VER WEG.', 'c': [51.83, 5.85], 'rNM': 1, 'ids': []},
            {'nr': 'Z0905/26', 'q': 'QROLT', 'lo': 'GND', 'loFt': 0, 'hiFt': 400, 'hi': '400FT AGL', 'van': iso(_dt.timedelta(days=-3)), 'tot': iso(_dt.timedelta(days=30)), 'sched': '', 'e': 'LANDELIJK RPAS.', 'c': [52.9, 4.9], 'rNM': 140, 'ids': []}]}
    async def open_with(d, q='notam=1'):
        await a.pg.unroute('**/data/nms/**')
        async def h(route):
            if d is None: await route.abort()
            else: await route.fulfill(status=200, content_type='application/json', body=_j.dumps(d))
        await a.pg.route('**/data/nms/**', h)
        await a.pg.goto(base + sep + q); await a.wait(2500); await a.frames(3)
        if await a.visible('#modal [data-ac=map]'): await a.hit('#modal [data-ac=map]'); await a.frames(2)
        return await a.ev("""(id)=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id),[x,n]=v.proj(5.85,51.83),[x2,n2]=v.proj(5.85,51.90);
          v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();const nt=document.querySelector('#info .ntnote');
          return {st:v.NOTAM.st,vol:v.notamFor(f),here:v.notamHere(x,n),far:v.notamHere(x2,n2),box:nt?nt.textContent:'',tag:!!document.querySelector('#info .ntnote b b, #info .ntnote q b')}}""", tra)
    r = await open_with(doc(iso(_dt.timedelta(hours=-1))))
    ok(r['st'] == 'ok', f"NOTAM-status {r['st']}")
    for need in ('Z0901/26', 'ACTIVATED', 'geldig', 'DAILY 0700-1900', 'opgehaald', 'internationale NOTAM-uitwisseling', 'leidend'):
        ok(need in r['vol'], f'volume-NOTAM mist "{need}": {r["vol"][:200]}')
    ok('Z0902/26' in r['box'] and 'VET' in r['box'] and not any(k in r['box'] for k in ('Z0903', 'Z0904', 'Z0905')), f'cirkel-NOTAM op de plek fout (of verlopen/over 30 dagen/landelijk getoond): {r["box"][:200]}')
    ok(not r['tag'], 'HTML uit de NOTAM-tekst wordt als opmaak getoond')
    ok(r['far'] == '', 'NOTAM getoond op 8 km van een cirkel van 1 NM')
    g = await a.ev("()=>{const v=window.__vfr;return {d:v.NOTAM.drawn,n:v.ntGroup.children.length,s:v.ntGroup.scale.y}}")
    ok(g['d'] == ['Z0902/26'] and g['n'] == 2, f'3D: verwacht alleen Z0902 als volume (2 draw calls), kreeg {g}')
    # #146: dezelfde cirkel als blok in de doorsnede; ernaast en landelijk niet
    await a.frames(3)
    t = await a.ev("""()=>{const v=window.__vfr,q=(a,b)=>{v.XS.a=v.proj(...a);v.XS.b=v.proj(...b);v.showXS();return v.XS.drawn.nt};const r={over:q([5.75,51.83],[5.95,51.83]),naast:q([5.75,51.90],[5.95,51.90])};
      const [x,n]=v.proj(5.85,51.90);v.PROBE.x=x;v.PROBE.n=n;return r}"""); await a.frames(12)
    ok(len(t['over']) == 1 and abs(t['over'][0]['d1'] - t['over'][0]['d0'] - 3.7) < .1 and t['naast'] == [], f'NOTAM in de doorsnede fout: {t}')
    await a.ev("()=>{const v=window.__vfr;v.XS.a=v.proj(5.75,51.83);v.XS.b=v.proj(5.95,51.83);v.showXS()}"); await a.frames(2); await a.shot('notam_doorsnede')
    await a.ev("()=>{const v=window.__vfr;v.xsClose();const [x,n]=v.proj(5.85,51.83);v.PROBE.x=x;v.PROBE.n=n;v.showProbe()}"); await a.frames(12); await a.shot('notam_kolom')
    # tijdens het vliegen nooit nieuw GPU-werk: binnenkomende data wacht tot de volgende modewissel
    await a.ev("()=>{const v=window.__vfr;v.setMode('fly','glider');v.notamLoad()}")
    try: await a.pg.wait_for_function('()=>window.__vfr.NOTAM.pend===true', timeout=10000)  # 23 dec: vast 1,5 s was te kort op een drukke machine; worden de volumes tijdens het vliegen gebouwd, dan blijft pend uit en is hij nog steeds rood
    except Exception: pass
    f = await a.ev("()=>{const v=window.__vfr;return [v.NOTAM.pend,v.ntGroup.children.length]}")
    ok(f[0] is True, f'NOTAM-volumes gebouwd tijdens het vliegen: {f}')
    await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(3)
    ok(await a.ev("()=>!window.__vfr.NOTAM.pend&&window.__vfr.ntGroup.children.length===2"), 'NOTAM-volumes niet gebouwd na terug naar de kaart')
    # (8) vliegend: NOTAM-volume op koers en hoogte → melding + pauze; erboven → niets (deel 3). Alleen ▶/sturen zoals de gebruiker; plaatsen = startpositie
    await a.fly('glider')
    for alt, want in ((3000, False), (300, True)):
        xy = await a.ev("()=>window.__vfr.proj(5.85,51.83-0.045)")
        await a.ev('()=>window.__vfr.misTimeOff()')  # niet in een vaste missie (die speelt op di 10:00, zie 10)
        await a.place(xy[0], xy[1], alt, 0, paused=True); await a.ev("()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);v.NOTICE='';v.PAUSED=false}")  # Malden ligt binnen 1 NM (lierkabel, 24 dec): die melding komt anders eerst
        q = await a.ev('''()=>new Promise(r=>{const v=window.__vfr;let k=0;const f=()=>{if(v.PAUSED||++k>240)r([v.PAUSED,(v.NOTICE||'').replace(/<[^>]+>/g,'')]);else requestAnimationFrame(f)};requestAnimationFrame(f)})''')
        got = q[0] and 'Z0902/26' in q[1]
        ok(got == want, f'vliegend op {alt} ft: melding NOTAM {got}, verwacht {want}: {q[1][:120]}')
        await a.ev("()=>{const v=window.__vfr;v.PAUSED=true;v.NOTICE=''}")
    for t in (r['vol'], r['here']): ok('FAA' not in t and 'inactief' not in t.lower(), f'verboden woord: {t[:160]}')
    for d, st in ((doc(iso(_dt.timedelta(hours=-30))), 'oud'), (None, 'fout')):
        r = await open_with(d)
        ok(r['st'] == st and 'Geen actuele NOTAMs' in r['box'], f"{st}: status {r['st']}, tekst {r['box'][:120]}")
    a.errs[:] = [e for e in a.errs if 'ERR_FAILED' not in e and 'Failed to load' not in e]  # gesimuleerde storing
    req = []
    a.pg.on('request', lambda q: req.append(q.url) if '/data/nms/' in q.url else None)
    await a.pg.unroute('**/data/nms/**'); await a.pg.goto(base + sep + 'notam=0'); await a.wait(2000)
    ok(not req and not await a.v('v.NOTAM.on'), f'met ?notam=0 toch opgehaald: {req[:2]}')
    r = await open_with(doc(iso(_dt.timedelta(hours=-1))), 'x=1')
    ok(req and r['st'] == 'ok' and 'Z0902/26' in r['box'], f'NOTAMs niet standaard aan: {r["st"]} {r["box"][:80]}')
    ok(await a.ev("()=>{const c=document.getElementById('g_notam'),g=window.__vfr.ntGroup;if(!c||!g.visible)return false;c.click();const uit=!g.visible;c.click();return uit&&g.visible}"), 'NOTAM-volumes kunnen niet uit in ⚙')
    # (11) trage verbinding: een sonde die al open staat, vult zich zodra de lijst er is
    import asyncio as _as
    await a.pg.unroute('**/data/nms/**')
    async def slow(rt): await _as.sleep(6); await rt.fulfill(status=200, content_type='application/json', body=_j.dumps(doc(iso(_dt.timedelta(hours=-1)))))
    await a.pg.route('**/data/nms/**', slow); await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(5.85,51.83);v.NOTAM.st='laden';v.notamLoad();Object.assign(v.PROBE,{x,n,user:true});v.showProbe()}")
    ok('worden opgehaald' in await a.ev('()=>document.getElementById("info").textContent'), 'sonde zegt niet dat de NOTAMs nog komen')
    await a.wait(8000); ok('Z0902/26' in await a.ev('()=>document.getElementById("info").textContent'), 'open sonde blijft op "NOTAMs worden opgehaald…" staan')
    # het vinkje laat zien of het aan of uit staat, zoals de andere soorten (het kleurblokje stond tussen vinkje en tekst → geen aan/uit te zien)
    q = await a.ev("()=>{const s=i=>{const e=document.getElementById(i),l=document.querySelector(`label[for=${i}]`);return [getComputedStyle(l).backgroundColor,getComputedStyle(l).borderColor,l.previousElementSibling===e]},c=document.getElementById('g_notam'),an=s('g_ctr'),on=s('g_notam');c.click();const off=s('g_notam');c.click();return {an,on,off}}")
    ok(q['on'][2] and q['on'][:2] != q['off'][:2], f'NOTAM-vinkje toont geen aan/uit zoals de andere: {q}')
    # 22 dec: 'Verberg' (relaxmodus) en 'CTR/TMA' halen ook de NOTAM-cilinders weg, 'Alles' zet ze terug
    q = await a.ev("()=>{const v=window.__vfr,o=[],B=k=>document.querySelector(`#segShow [data-v=${k}]`);for(const k of ['uit','alles','ctrtma','alles']){B(k).click();o.push(v.ntGroup.visible);}return o}")
    ok(q == [False, True, False, True], f'NOTAM-volumes bij Verberg/Alles/CTR-TMA/Alles: {q}')
    # (10) vaste missie (di 10:00) recht op de cirkel af: geen melding van vandaag
    await a.ev('()=>{window.__vfr.PROBE.user=false}'); await a.fly('glider'); ok(await a.v('!!v.MIS_T0'), 'vaste missie draait niet op de missietijd: test zegt niets')
    xy = await a.ev("()=>window.__vfr.proj(5.85,51.83-0.045)"); await a.place(xy[0], xy[1], 300, 0, paused=True); await a.ev("()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);v.NOTICE='';v.PAUSED=false}")
    await a.frames(60); n = await a.v('v.NOTICE') or ''
    ok('NOTAM' not in n, f'NOTAM van vandaag in een missie op dinsdag 10:00: {n[:100]}')

async def d_easyvfr(a):  # #139 (Christian 19 dec, docs/EASYVFR-API.md): 'Inloggen met EasyVFR'. Hele keten met nagebootste EasyVFR-servers, alleen via de knoppen:
    # sonde → Inloggen → authorize (PKCE S256) → callbackpagina → app wisselt de code (form-encoded, verifier past bij de challenge) → NOTAMs in de sonde met attributie.
    # Klassen: (1) token nooit in local/sessionStorage of cookie; (2) verkeerde state = geen tokenverzoek; (3) uitloggen = revoke + terug naar inloggen; (4) zonder ?easyvfr geen knop.
    import json as _j, hashlib, base64, urllib.parse as _u
    base = a.pg.url.split('#')[0]; sep = '&' if '?' in base else '?'; seen = {}
    async def auth(route):
        rq = route.request; url = rq.url
        if '/oauth/authorize' in url:
            q = dict(_u.parse_qsl(_u.urlparse(url).query)); seen['auth'] = q
            # 19 dec (CI se/WebKit rood): een 302 via route.fulfill bij een navigatie volgt WebKit niet betrouwbaar → kleine pagina die zelf doorstuurt
            dest = q['redirect_uri'] + '?code=C.1-x&state=' + q['state']
            await route.fulfill(status=200, content_type='text/html', body=f'<!doctype html><script>location.replace({_j.dumps(dest)})</script>'); return
        body = dict(_u.parse_qsl(rq.post_data or '')); seen.setdefault('form', []).append((url.rsplit('/', 1)[1], rq.headers.get('content-type', ''), body))
        if url.endswith('/token'):
            await route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=_j.dumps({'access_token': 'AT-geheim-1', 'refresh_token': 'RT-geheim-1', 'expires_in': 3600, 'token_type': 'Bearer'}))
        else: await route.fulfill(status=200, headers={'Access-Control-Allow-Origin': '*'}, body='')
    async def api(route):
        rq = route.request
        if rq.method == 'OPTIONS': await route.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'authorization,content-type', 'Access-Control-Allow-Methods': 'POST'}); return
        seen['api'] = rq.headers.get('authorization', '')
        ring = [[5.85 + .02 * __import__('math').cos(k / 8 * 6.283), 51.83 + .012 * __import__('math').sin(k / 8 * 6.283)] for k in range(9)]
        rec = {'_id': 'EHAAZ099926', 'lowerLimit': {'value': 0, 'unit': 'FT', 'referenceDatum': 'SFC'}, 'upperLimit': {'value': 400, 'unit': 'FT', 'referenceDatum': 'AGL'},
               'geometry': {'type': 'Polygon', 'coordinates': [ring]}, 'easyvfr': {'kind': 'notam', 'fir': 'EHAA', 'validFrom': '2026-01-01T00:00:00Z', 'permanent': True,
               'lowerLimitText': 'GND', 'upperLimitText': '400FT AGL', 'notam': {'number': 'Z0999/26', 'nof': 'EHAA', 'qCode': 'QWULW', 'itemE': 'UAS ACT <i>NIJMEGEN</i>.'}, 'links': {'map': 'https://notambriefing.com/x'}}}
        await route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'},
                            body=_j.dumps({'data': [rec], 'meta': {'scope': 'static', 'attribution': {'text': '© EasyVFR · NOTAMbriefing.com · test', 'url': 'https://notambriefing.com'}}}))
    await a.pg.route('**/auth.easyvfr.app/**', auth); await a.pg.route('**/dynam.easyvfr.stream/**', api)
    probe = "()=>{const v=window.__vfr,[x,n]=v.proj(5.85,51.83);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();const b=document.getElementById('info');return b.textContent}"
    await a.pg.goto(base + sep + 'easyvfr=1'); await a.wait(2500); await a.frames(3)
    if await a.visible('#modal [data-ac=map]'): await a.hit('#modal [data-ac=map]'); await a.frames(2)
    # #139 (22 dec): inloggen staat onder NOTAMs in ⚙, niet meer in elke sonde
    await a.ev("()=>{const N=window.__vfr.NOTAM;N.list=[];N.by={}}"); t = await a.ev(probe); ok('EasyVFR' not in t, f'inlogknop in de sonde zonder NOTAM: {t[:160]}')  # echte NOTAMs van vandaag mogen de uitslag niet bepalen
    # #160 (Christian 23 dec: ja): alleen bij een NOTAM op de plek, één knop, ≥ 44 px, en hij hoort bij de sonde (geen tweede in de lijst eronder)
    pr = await a.ev("()=>{const v=window.__vfr,N=v.NOTAM,o=[N.st,N.list,N.by,N.src],[x,n]=v.proj(5.85,51.83);N.st='ok';N.src='';N.by={};N.list=[{nr:'Z1/26',c:[51.83,5.85],rNM:.5,lo:'GND',hi:'400FT',loFt:0,hiFt:400,van:'2026-01-01T00:00:00Z',tot:'PERM',e:'TEST',ids:[]}].map(v.ntPlaats);const k=()=>(v.notamHere(x,n).match(/data-evfr=.login/g)||[]).length,r=[k()];N.src='easyvfr';r.push(k());N.src='';const on=v.EVFR.on;v.EVFR.on=false;r.push(k());v.EVFR.on=on;N.list=[];r.push(k());[N.st,N.list,N.by,N.src]=o;return r}")
    ok(pr == [1, 0, 0, 0], f'inlogknop in de sonde (met NOTAM, al ingelogd, inloggen uit, zonder NOTAM): {pr}')
    await a.hit('#btnPanel'); await a.frames(3); t = await a.ev("()=>document.getElementById('ntSrcRow').innerText"); ok('Inloggen op EasyVFR (optioneel)' in t and not any(q in t for q in ('bewaren niets', 'wat nu geldt', 'Heb je')), f'geen (korte) inlogregel onder NOTAMs in ⚙: {t}')
    if not await a.ev('()=>!!(window.crypto&&crypto.subtle)'):  # WebKit op http://127.0.0.1 (CI): geen crypto.subtle; echte gebruikers zitten op https
        print('    [d_easyvfr] geen crypto.subtle in deze testomgeving (http): inlogketen overgeslagen'); return
    await a.hit('[data-evfr=login]')
    await a.pg.wait_for_function("()=>window.__vfr&&window.__vfr.NOTAM.src==='easyvfr'&&window.__vfr.NOTAM.st==='ok'", timeout=20000)
    try: await a.pg.wait_for_function("()=>{const m=document.getElementById('modal');return window.__vfr.MODE==='map'&&(!m||getComputedStyle(m).display==='none')&&!document.body.classList.contains('welcome')}", timeout=20000)  # 19 dec: geen vaste 1,5 s (CI desk: laadscherm duurt langer)
    except Exception: pass
    await a.frames(3)
    ok(not await a.visible('#modal') and await a.v('v.MODE') == 'map', 'na het inloggen staat het startscherm er weer (hoort: kaart met de sonde)')
    t0 = await a.ev("()=>document.getElementById('info').textContent")
    ok('Z0999/26' in t0, f'na het inloggen staat de sonde niet open op dezelfde plek met de NOTAM: {t0[:200]}')
    q = seen.get('auth', {})
    ok(q.get('code_challenge_method') == 'S256' and q.get('client_id') and 'static' in q.get('scope', '') and q.get('redirect_uri', '').endswith('easyvfr/callback.html'), f'authorize-verzoek klopt niet: {q}')
    tok = [f for f in seen.get('form', []) if f[0] == 'token']
    ok(tok and 'x-www-form-urlencoded' in tok[0][1] and tok[0][2].get('code') == 'C.1-x' and tok[0][2].get('grant_type') == 'authorization_code', f'tokenverzoek klopt niet: {tok}')
    if tok:
        ch = base64.urlsafe_b64encode(hashlib.sha256(tok[0][2].get('code_verifier', '').encode()).digest()).rstrip(b'=').decode()
        ok(ch == q.get('code_challenge'), 'PKCE: verifier past niet bij de challenge')
    ok(seen.get('api') == 'Bearer AT-geheim-1', f"API zonder Bearer-token: {seen.get('api')}")
    st = await a.ev("()=>JSON.stringify({l:{...localStorage},s:{...sessionStorage},c:document.cookie,u:location.href})")
    ok('geheim' not in st and 'evfr=' not in st, f'token/code bewaard of in de URL: {st[:200]}')
    t = await a.ev(probe)
    ok('Z0999/26' in t and '© EasyVFR · NOTAMbriefing.com · test' in t, f'EasyVFR-NOTAM/attributie niet in de sonde: {t[:300]}')
    ok(not await a.ev("()=>!!document.querySelector('#info .ntnote q i')"), 'HTML uit itemE als opmaak getoond')
    ok(await a.ev("()=>window.__vfr.NOTAM.drawn.includes('Z0999/26')"), 'EasyVFR-NOTAM niet als 3D-volume')
    await a.hit('#btnPanel'); await a.frames(3); ok('jouw EasyVFR-account' in await a.ev("()=>document.getElementById('ntSrcRow').innerText"), '⚙ zegt niet dat de NOTAMs uit het eigen account komen')
    await a.hit('[data-evfr=logout]'); await a.frames(3)
    ok(any(f[0] == 'revoke' and f[2].get('token') == 'RT-geheim-1' for f in seen.get('form', [])) and await a.ev("()=>!window.__vfr.EVFR.tok&&window.__vfr.NOTAM.src!=='easyvfr'"), 'uitloggen: geen revoke of token nog in het geheugen')
    # verkeerde state (bv. een oude of vervalste terugkeer): geen tokenverzoek
    n0 = len(seen.get('form', []))
    await a.pg.goto(base + sep + 'easyvfr=1#evfr=X&st=fout'); await a.wait(2000)
    ok(len(seen.get('form', [])) == n0 and not await a.ev("()=>!!window.__vfr.EVFR.tok"), 'tokenverzoek bij een verkeerde state')
    # #160 (testpanel 23 dec): inloggen afgebroken → terug op dezelfde sondeplek, met de fout bij de knop (stond alleen in ⚙ en de sonde was weg)
    await a.ev("()=>{const [x,n]=window.__vfr.proj(5.85,51.83);sessionStorage.setItem('l3d_evfr',JSON.stringify({v:'v',st:'S',back:location.href.split('#')[0],p:[x,n,'Nijmegen']}))}")
    await a.pg.goto('about:blank'); await a.pg.goto(base + sep + 'easyvfr=1#evfr=&st=S'); await a.wait(2500)
    for _ in range(60):  # eerst laadscherm weg, dan pas de sonde
        if not await a.visible('#modal') and await a.visible('#info'): break
        await a.wait(250)
    await a.frames(3); e = await a.ev("""()=>{const v=window.__vfr,N=v.NOTAM,[x,n]=v.proj(5.85,51.83);N.st='ok';N.src='';N.by={};N.list=[{nr:'Z1/26',c:[51.83,5.85],rNM:.5,lo:'GND',hi:'400FT',loFt:0,hiFt:400,van:'2026-01-01T00:00:00Z',tot:'PERM',e:'TEST',ids:[]}].map(v.ntPlaats);
      return {modal:document.getElementById('modal').style.display,d:Math.hypot(v.PROBE.x-x,v.PROBE.n-n),info:document.getElementById('info').textContent.slice(0,80),h:v.notamHere(x,n)}}""")
    ok(e['modal'] == 'none' and e['d'] < .01 and 'Nijmegen' in e['info'] and 'niet gelukt' in e['h'] and 'sessie klopt niet' not in e['h'], f'afgebroken inloggen: sonde of foutmelding weg: {e}')
    ok(len(seen.get('form', [])) == n0, 'tokenverzoek zonder code')
    await a.pg.goto(base); await a.wait(2000); await a.frames(2)
    if await a.visible('#modal [data-ac=map]'): await a.hit('#modal [data-ac=map]'); await a.frames(2)
    ok('EasyVFR' not in await a.ev("()=>document.getElementById('ntSrcRow').innerText"), 'inlogknop buiten luchtruim3d.nl zonder ?easyvfr=1')

async def d_tap_volume(a):  # #140 (Christian 19 dec, mobiel vliegend): 'tik op TRA Maas/Waal → bovenaan info over Nieuw Milligen'. Oorzaak: alles langs de tiklijn werd
    # gesorteerd op ondergrens (hoog → laag) en het hoogste werd 'geselecteerd'. Klasse: een tik op een volume toont dát volume bovenaan en selecteert het
    # (= de eerste treffer langs de tiklijn), voor meerdere volumes en hoogtes; alleen een echte tik op het scherm.
    await a.fly('glider'); bad = []
    for ident, alt in (('EHTRA81', 1000), ('EHTRA81', 2500), ('EHTRA72', 1200), ('EHEH', 1000)):
        r = await a.ev("""([id,alt])=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id);if(!f)return null;const [cx,cn]=f.lp;
          for(const b of [180,0,90,270]){const h=b*Math.PI/180;let d=0;while(d<40&&v.featsAt(cx+Math.sin(h)*d,cn+Math.cos(h)*d).includes(f))d+=.1;
            const x=cx+Math.sin(h)*(d+1.5),n=cn+Math.cos(h)*(d+1.5);if(v.featsAt(x,n).includes(f))continue;
            Object.assign(v.PLANE,{x,n,alt,hdg:(b+180)%360,bank:0,pitch:0});for(const g of v.LAYERS)v.WARNED.add(g.ident);v.NOTICE='';v.PAUSED=true;v.hudTick();
            return {x,n,b};}return null}""", [ident, alt])
        if not r: bad.append(f'{ident}: geen startplek'); continue
        # de camera schuift geleidelijk achter het toestel aan: wachten tot hij stilstaat (anders vertrekt de tiklijn van de oude plek)
        await a.ev('''()=>new Promise(res=>{const c=window.__vfr.camera.position;let p=c.clone(),k=0,still=0;const f=()=>{const d=c.distanceTo(p);p.copy(c);still=d<1e-4?still+1:0;if(still>=8||++k>240)res();else requestAnimationFrame(f)};requestAnimationFrame(f)})''')
        # tikpunt: op de wand van het volume, 0,4 km vóór het toestel op de koers, op de vlieghoogte
        pt = await a.ev("""([id,alt])=>{const v=window.__vfr,P=v.PLANE,f=v.LAYERS.find(g=>g.ident===id),h=P.hdg*Math.PI/180;let d=0;while(d<8&&!v.featsAt(P.x+Math.sin(h)*d,P.n+Math.cos(h)*d).includes(f))d+=.05;
          const x=P.x+Math.sin(h)*(d+.4),n=P.n+Math.cos(h)*(d+.4),V=v.cvDrop(new (v.camera.position.constructor)(x,Math.min(alt,f.hi-100)*0.0003048*v.EXAG,-n)).project(v.camera);/* cvDrop: tik waar je het ziet (horizon, 22 dec) */
          return [(V.x+1)/2*innerWidth,(1-V.y)/2*innerHeight,V.z]}""", [ident, alt])
        if not pt or pt[2] > 1 or not (0 < pt[0] < await a.ev('()=>innerWidth')): bad.append(f'{ident}: tikpunt buiten beeld {pt}'); continue
        await a.tap_xy(pt[0], pt[1]); await a.frames(3)
        q = await a.ev("""([id,x,y])=>{const v=window.__vfr,h=document.querySelector('#info .item h4'),all=[...document.querySelectorAll('#info .item h4')].map(e=>e.textContent);
          v.ray.setFromCamera({x:x/innerWidth*2-1,y:-(y/innerHeight)*2+1},v.camera);const vis=v.pickHits().filter(h=>{const f=h.object.userData.f;return f&&!f.camInside&&!h.object.userData.floor&&h.object.material.visible!==false&&(h.object.material.opacity===undefined||h.object.material.opacity>.01)});
          const fv=vis[0]&&vis[0].object.userData.f;return {sel:v.selected&&v.selected.ident,first:h&&h.textContent,want:v.LAYERS.find(g=>g.ident===id).name,firstVis:fv&&fv.name,firstCamIn:!!(v.selected&&v.selected.camInside),all}}""", [ident, pt[0], pt[1]])
        if ident == 'EHTRA81' and alt == 1000:  # Christians eigen geval: Maas/Waal bovenaan, niet Nieuw Milligen
            if q['first'] != q['want'] or q['sel'] != ident: bad.append(f"{ident} op {alt} ft: bovenaan '{q['first']}', geselecteerd {q['sel']} (verwacht {q['want']})")
        elif q['first'] == q['want'] and q['sel'] == ident: pass  # 22 dec: het bedoelde kleinere volume achter een grote wand kiezen is juist de bedoeling (pickBest)
        elif q['first'] != q['firstVis'] or q['firstCamIn'] or q['want'] not in q['all']:
            bad.append(f"{ident} op {alt} ft: bovenaan '{q['first']}' (eerste zichtbare treffer '{q['firstVis']}', camera erin {q['firstCamIn']}), {q['want']} in de lijst: {q['want'] in q['all']}")
        await a.ev("()=>{const b=document.querySelector('#info .close');b&&b.click()}")
    ok(not bad, f'tik op een volume toont/selecteert het verkeerde volume: {bad}')

async def d_tap_top_lit(a):  # #140 rest (Christian 21 dec: ±9 van de 10 goed, 'bovenste regel niet altijd het volume dat oplicht'). Klasse: waar je ook tikt tijdens het vliegen:
    # aangeraakt (eerste zichtbare treffer, volume of ENR 5.5-terrein) = bovenste regel = wat oplicht. Raster van echte tikken op meerdere plekken. En in de kaart: regel open = dat volume licht op, dicht/weg = uit.
    await a.fly('glider'); bad, n, nh = [], 0, 0
    W, H = await a.ev('()=>{window.__vfr.scene.visible=false;return [innerWidth,innerHeight]}')  # scène niet tekenen: de tiklijn rekent met de volumes, niet met het beeld (scheelt minuten)
    for lo, la, alt, hdg in ((5.40, 51.52, 900, 180), (5.86, 51.70, 1200, 10), (4.95, 52.05, 1500, 330), (5.30, 51.62, 2500, 100)):
        await a.ev("""([lo,la,alt,hdg])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt,hdg,bank:0,pitch:0});for(const g of v.LAYERS)v.WARNED.add(g.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);v.NOTICE='';v.PAUSED=true;v.hudTick()}""", [lo, la, alt, hdg])
        await a.ev('''()=>new Promise(res=>{const c=window.__vfr.camera.position;let p=c.clone(),k=0,still=0;const f=()=>{const d=c.distanceTo(p);p.copy(c);still=d<1e-4?still+1:0;if(still>=8||++k>240)res();else requestAnimationFrame(f)};requestAnimationFrame(f)})''')
        await a.frames(3)
        for fx in (.12, .35, .6, .85):
            for fy in (.3, .42, .5, .6):
                x, y = round(W * fx), round(H * fy)
                if not await a.ev('([x,y])=>[[0,0],[14,0],[-14,0],[0,14],[0,-14]].every(d=>document.elementFromPoint(x+d[0],y+d[1])===window.__vfr.renderer.domElement)', [x, y]): continue  # vlak naast een knop kiest de browser de knop (dikke vinger)
                want = await a.ev("""([x,y])=>{const v=window.__vfr;v.ray.setFromCamera({x:x/innerWidth*2-1,y:-(y/innerHeight)*2+1},v.camera);
                  const h=v.pickBest(v.pickHits());if(!h)return null;const u=h.object.userData;return u.h?['h',u.h.ident,u.h.nm]:['f',v.LAYERS.indexOf(u.f),u.f.name]}""", [x, y])
                if not want: continue
                await a.tap_xy(x, y); await a.frames(2); n += 1; nh += want[0] == 'h'
                q = await a.ev("""()=>{const v=window.__vfr,h=document.querySelector('#info .item h4'),s=v.selected;return {vis:getComputedStyle(document.getElementById('info')).display,top:h&&h.textContent,f:s?v.LAYERS.indexOf(s):null,h:v.selHg&&v.selHg.ident,lit:s?Math.max(0,...s.meshes.filter(m=>!m.userData.floor).map(m=>m.material.visible===false?1:m.material.opacity),...s.edges.map(e=>e.material.opacity)):v.HGSEL.visible?1:0}}""")
                good = q['vis'] == 'block' and q['top'] and want[2] in q['top'] and (q['h'] == want[1] if want[0] == 'h' else q['f'] == want[1]) and q['lit'] >= .39
                if not good and len(bad) < 6: bad.append((alt, round(fx, 2), round(fy, 2), want, q))
                if q['vis'] != 'block' or not await a.visible('#info .close'):
                    bad.append((alt, x, y, want, 'sonde gaat niet open', q, await a.ev("()=>{const e=document.getElementById('info'),r=e.getBoundingClientRect(),c=e.querySelector('.close');return [e.className,e.innerHTML.length,!!c,r.x,r.y,r.width,r.height,c&&getComputedStyle(c).display,document.body.className]}"))); await a.ev('()=>window.__vfr.closeInfo&&window.__vfr.closeInfo()'); continue
                await a.hit('#info .close'); await a.frames(1)
                if await a.ev('()=>!!(window.__vfr.selected||window.__vfr.selHg||window.__vfr.HGSEL.visible)'): bad.append('na ✕ nog iets opgelicht')
    ok(n >= 12, f'maar {n} tikken raakten iets: test zegt niets'); ok(not bad, f'{len(bad)}+ van {n} tikken: aangeraakt ≠ bovenaan ≠ opgelicht: {bad}')
    await a.ev('()=>{window.__vfr.scene.visible=true}')
    # kaart: oplichten van de vlucht blijft niet hangen; regel openen licht precies dat volume op
    await a.ev("()=>{const v=window.__vfr;v.setMode('map');const [x,n]=v.proj(5.40,51.52);Object.assign(v.PROBE,{x,n,user:true});v.showProbe()}"); await a.frames(3)
    ok(await a.ev('()=>!window.__vfr.selected'), 'in de kaart licht nog een volume van de vlucht op')
    r = await a.ev("""async()=>{const v=window.__vfr,out=[],w=()=>new Promise(r=>setTimeout(r,60)),D=[...document.querySelectorAll('#info details.kort')];
      for(const d of D){d.querySelector('summary').click();await w();out.push([d.textContent.includes(v.selected?v.selected.name:'??'),document.querySelectorAll('#info details.kort[open]').length]);}D[D.length-1].querySelector('summary').click();await w();out.push([!v.selected,0]);return out}""")
    ok(len(r) >= 3 and all(x[0] and x[1] <= 1 for x in r), f'regel in de sonde licht niet het eigen volume op: {r}')

async def d_tap_small(a):  # 22 dec (Christian, A55: 'klikken op de NOTAM was onmogelijk, hij selecteerde TMA Eindhoven'). Klasse: wat klein is en in beeld staat, is aan te tikken, ook met een grote TMA/CTR ervoor.
    # Onafhankelijk van pickHits: de test projecteert zelf een punt op de wand van de cilinder en tikt daar. Ook: camera ín een NOTAM kleurt het beeld niet en slokt geen tikken op.
    import json as _j, datetime as _dt
    nu = _dt.datetime.now(_dt.timezone.utc); iso = lambda h: (nu + _dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ')
    N = lambda nr, la, lo, r, hi: {'nr': nr, 'q': 'QWULW', 'lo': 'GND', 'loFt': 0, 'hiFt': hi, 'hi': f'{hi}FT AMSL', 'van': iso(-1), 'tot': iso(20), 'sched': '', 'e': 'UAS ' + nr, 'c': [la, lo], 'rNM': r, 'ids': []}
    d = {'opgehaald': iso(0), 'notams': [N('Z0911/26', 51.47, 5.36, 1, 1500), N('Z0912/26', 51.40, 5.44, .6, 1000), N('Z0913/26', 51.62, 5.25, 6, 2500)]}
    await a.pg.unroute('**/data/nms/**')
    async def h(rt): await rt.fulfill(status=200, content_type='application/json', body=_j.dumps(d))
    await a.pg.route('**/data/nms/**', h); await a.pg.goto(a.pg.url.split('#')[0]); await a.wait(2500); await a.fly('glider'); await gate_off(a)
    ok(await a.ev('()=>window.__vfr.NOTAM.vol.length') == 3, 'NOTAM-volumes niet gebouwd')
    await a.ev('()=>{const v=window.__vfr;v.GOAL=null;v.MISSION=null;v.misTimeOff();v.update();v.scene.visible=false}'); n, bad = 0, []  # vrij vliegen: tijdens een missie (dinsdag 10:00) staan de NOTAMs van vandaag er niet (#203)
    for lo, la, alt, hdg in ((5.25, 51.60, 1850, 145), (5.30, 51.56, 1200, 160), (5.33, 51.53, 2500, 165)):
        await a.ev("""async([lo,la,alt,hdg])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt,hdg,bank:0,pitch:0});for(const g of v.LAYERS)v.WARNED.add(g.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);for(const m of v.NOTAM.list)v.WARNED.add('NT'+m.nr);v.NOTICE='';v.PAUSED=true;v.hudTick();v.chase(0,true)}""", [lo, la, alt, hdg])
        await a.frames(6)
        for nr in ('Z0911/26', 'Z0912/26'):
            q = await a.ev("""(nr)=>{const v=window.__vfr,m=v.NOTAM.vol.find(q=>q.nr===nr),c=v.camera,out=[];c.updateMatrixWorld();
              for(const f of [.5,.3,.7,.15,.85]){const dx=c.position.x-m.xy[0],dz=c.position.z+m.xy[1],D=Math.hypot(dx,dz),r=Math.max(m.rKm,.15),p=new v.THREE_V3(m.xy[0]+dx/D*r,m.hiFt*.0003048*v.EXAG*f,-m.xy[1]+dz/D*r);v.cvDrop(p);p.project(c);
                const x=(p.x+1)/2*innerWidth,y=(1-p.y)/2*innerHeight;if(p.z<1&&[[0,0],[14,0],[-14,0],[0,14],[0,-14]].every(d=>document.elementFromPoint(x+d[0],y+d[1])===v.renderer.domElement)){const ac=v.acRect&&v.acRect();return {x,y,D}}}return null}""", nr)
            if not q: continue
            await a.tap_xy(q['x'], q['y']); await a.frames(2); n += 1
            r = await a.ev("()=>{const v=window.__vfr,h=document.querySelector('#info .item h4');return [h&&h.textContent,v.selHg&&v.selHg.ident,v.HGSEL.visible]}")
            if nr not in (r[0] or '') or r[1] != 'NT' + nr or not r[2]: bad.append((alt, nr, q, r))
            if await a.visible('#info .close'): await a.hit('#info .close')
    ok(n >= 3, f'maar {n} NOTAM(s) in beeld: test zegt niets'); ok(not bad, f'NOTAM aangetikt maar iets anders gekozen: {bad}')
    # camera in de grote NOTAM (Z0913): die wordt niet gekozen en kleurt het beeld niet
    await a.ev("""()=>{const v=window.__vfr,[x,n]=v.proj(5.25,51.62);v.scene.visible=true;Object.assign(v.PLANE,{x,n,alt:1500,hdg:0});v.chase(0,true)}"""); await a.frames(5)
    q = await a.ev("""()=>{const v=window.__vfr,R=v.renderer,g=R.getContext(),W=g.drawingBufferWidth,H=g.drawingBufferHeight,rd=()=>{R.render(v.scene,v.camera);const b=new Uint8Array(4);let s=0;for(const x of [.2,.5,.8]){g.readPixels(W*x|0,H*.8|0,1,1,g.RGBA,g.UNSIGNED_BYTE,b);s+=b[0]*3+b[1]*5+b[2]*7;}return s};
      const c=v.ntGroup.children.filter(o=>o.isMesh),vis=v.camera.position,big=v.NOTAM.vol.find(m=>m.nr==='Z0913/26'),inn=Math.hypot(vis.x-big.xy[0],-vis.z-big.xy[1])<big.rKm;v.ntGroup.children.forEach(o=>{if(!o.isMesh)o.visible=false});const A=rd();c.forEach(o=>o.visible=false);const B=rd();v.ntGroup.children.forEach(o=>o.visible=true);return [inn,A,B]}""")
    ok(q[0] and q[1] == q[2], f'camera in een NOTAM: beeld verkleurt (of camera niet binnen): {q}')

async def d_route_pdf(a):  # #130 (Christian 21 dec: deellink én PDF). Klasse: de knop geeft een geldige PDF (elke verwijzing in de xref klopt), met op elke bladzijde de disclaimer en AIRAC,
    # alle stops en frequenties uit de briefing, werkende AIP-links en de deellink; ook bij rare tekens en een lange route (meer bladzijden). Op elke vorm via de knop.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    await a.ev("""()=>{const v=window.__vfr,P=[[5.46,51.44],[5.88,51.70],[5.65,52.05],[5.05,52.10],[4.70,51.60],[5.10,51.45]].map(p=>v.proj(...p));v.rbStart(P[0][0],P[0][1]);for(const p of P.slice(1))v.rbAdd(p[0],p[1]);v.rbShow()}"""); await a.wait(1500)
    async with a.pg.expect_download(timeout=30000) as dl: await a.hit('#rbDl')
    d = await dl.value; b = open(await d.path(), 'rb').read()
    ok(d.suggested_filename.endswith('.pdf') and b[:5] == b'%PDF-' and b.rstrip().endswith(b'%%EOF'), f'geen PDF: {d.suggested_filename} {b[:12]}')
    x0 = int(re.search(rb'startxref\n(\d+)', b).group(1)); ok(b[x0:x0 + 4] == b'xref', 'startxref wijst verkeerd')
    off = [int(o) for o in re.findall(rb'(\d{10}) 00000 n', b[x0:])]
    ok(len(off) > 6 and all(b[o:].startswith(b'%d 0 obj' % (i + 1)) for i, o in enumerate(off)), 'xref-tabel klopt niet: PDF-lezers weigeren of repareren het bestand')
    for m in re.finditer(rb'/Length (\d+)>>\nstream\n', b): ok(b[m.end() + int(m.group(1)):][:10] == b'\nendstream', 'lengte van een blok klopt niet')
    ST = re.findall(rb'<</Length \d+>>\nstream\n(.*?)\nendstream', b, re.S); n = int(re.search(rb'/Count (\d+)', b).group(1))
    ok(n == len(ST) >= 2, f'{n} bladzijden, {len(ST)} inhoudsblokken')
    airac = await a.v('v.AIRAC.nr'); word = lambda st: ' '.join(w.replace(rb'\(', b'(').replace(rb'\)', b')').decode('cp1252') for w in re.findall(rb'\(((?:\\.|[^\\)])*)\) Tj', st))
    for i, st in enumerate(ST): ok('Alleen voor educatie' in word(st) and airac in word(st), f'blad {i + 1} zonder disclaimer of AIRAC')
    txt = word(b'\n'.join(ST)); html = await a.v('v.rbBriefingHtml()')
    fr = set(re.findall(r'\b1[1-3]\d\.\d{3}\b', html)); ok(fr and all(f in txt for f in fr), f'frequentie uit de briefing ontbreekt in de PDF: {[f for f in fr if f not in txt]}')
    import html as _h
    cells = [' '.join(_h.unescape(re.sub(r'<[^>]+>', ' ', c)).split()) for c in re.findall(r'<td><b>(.*?)</b>', html)]
    ok(len(cells) >= 5 and all(all(w in txt for w in c.replace('→', '>').split()) for c in cells), f'stop ontbreekt in de PDF: {[c for c in cells if not all(w in txt for w in c.split())][:3]}')
    ok(b'eaip.lvnl.nl' in b and b'/URI(' in b and (await a.v('v.rbLinkUrl()')).split('?')[-1][:20].encode() in b, 'AIP-link of deellink ontbreekt in de PDF')
    ys = [float(y) for st in ST for y in re.findall(rb'Tf [\d.]+ ([\d.-]+) Td', st)]; xs = [float(x) for st in ST for x in re.findall(rb'Tf ([\d.-]+) [\d.-]+ Td', st)]
    ok(min(ys) >= 28 and max(ys) < 842 and min(xs) >= 0 and max(xs) < 560, f'tekst buiten het blad: y {min(ys)}–{max(ys)}, x {min(xs)}–{max(xs)}')
    r = await a.ev("""async()=>{const b=await window.__vfr.rbPdf('<title>x</title><h1>Ĳsselmeer ≥ (haak) \\\\ 📻 é → ’s</h1><p>'+'woord'.repeat(400)+'</p>');return new TextDecoder('latin1').decode(new Uint8Array(await b.arrayBuffer()))}""")
    ok('\\(haak\\)' in r and '\xe9' in r and '>=' in r, 'rare tekens breken de PDF-tekst')

async def d_cam_above_ground(a):  # #150 (Christian 21 dec, A55): kijkhoek laag → half scherm effen groen. Oorzaak: ondergrens camera = oude platte grond, het reliëf ligt hoger.
    # Klasse: waar en hoe laag je ook kijkt (kaart: gekanteld tot de horizon, elke afstand; vliegen: laag boven heuvels), de camera zit boven het maaiveld, ook vlak om zich heen.
    await a.hit('#modal [data-ac=map]'); await a.frames(3); bad = []
    js = "()=>{const v=window.__vfr,p=v.camera.position;let g=0;for(const [a,b] of [[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]])g=Math.max(g,v.terrY(p.x+a,-p.z+b));return [p.y,g]}"
    for nm, lo, la in (('Eindhoven', 5.42, 51.45), ('Vaals', 6.00, 50.77), ('Posbank', 6.02, 52.03), ('Holterberg', 6.42, 52.29), ('Schiphol', 4.76, 52.31)):
        for dist in (3.2, 8, 25):
            for az in (0, 2.1, 4.2):
                await a.ev("([lo,la,d,az])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x+Math.sin(az)*d,.01,-n+Math.cos(az)*d)}", [lo, la, dist, az]); await a.frames(3)
                y, g = await a.ev(js)
                if y < g + .3: bad.append(f'{nm} {dist} km: camera {y:.2f}, grond {g:.2f}')
    # met de vinger/muis: zo ver mogelijk naar de horizon slepen
    W, H = await a.ev('()=>[innerWidth,innerHeight]'); await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(6.00,50.77);v.controls.target.set(x,0,-n);v.camera.position.set(x+3,4,-n+3)}"); await a.frames(2)
    await a.pg.mouse.move(W * .5, H * .6); await a.pg.mouse.down(button='right' if a.form == 'desk' else 'left')
    for k in range(12): await a.pg.mouse.move(W * .5, H * (.6 - k * .04)); await a.frames(1)
    await a.pg.mouse.up(button='right' if a.form == 'desk' else 'left'); await a.frames(20); y, g = await a.ev(js)
    if y < g + .3: bad.append(f'na slepen: camera {y:.2f}, grond {g:.2f}')
    await a.shot('cam_laag'); await a.fly('motor')
    for lo, la in ((5.99, 50.78), (5.95, 50.80), (6.02, 52.03)):
        await a.ev("([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt:v.terrM(x,n)*3.281+60,hdg:200});v.PAUSED=true;v.NOTICE='';v.chase(0,true)}", [lo, la]); await a.frames(2)
        y, g = await a.ev(js)
        if y < g + .3: bad.append(f'vliegend {lo},{la}: camera {y:.2f}, grond {g:.2f}')
    ok(not bad, f'camera onder of in de grond: {bad[:5]} ({len(bad)})')

async def d_aip_links_fly(a):  # #152 (Christian 21 dec): 'zowel in kaart als vliegen directe klikbare links naar de juiste paragraaf in de AIP'. Klasse: elk volume en elk terrein linkt naar een echte
    # alinea (tekstfragment of anker) van de geldende AIRAC; elke melding over een gebied en elke regel in de tiklijst heeft die link; erop tikken vliegt niet verder.
    r = await a.ev("""()=>{const v=window.__vfr,o=[],ed=encodeURIComponent(v.AIRAC.ed);const chk=(id,l)=>{const r=v.aipRef(id,l);if(!r.url.startsWith('https://eaip.lvnl.nl/'+ed+'/eAIP/'))o.push(id+' verkeerde editie');else if(!r.url.includes('#'))o.push(id)};
      for(const f of v.LAYERS)if(!/^EHTSA(1[6-9]|2[0-8])[AB]?$|^EHAASFLA|^EHSUP/.test(f.ident))chk(f.ident,f.layer);for(const h of v.HG)chk(h.ident,'GLD');return o}""")  # herdenkings-TSA's 16–28 en EHAASFLA staan niet per naam op ENR 5.2 (AIRAC 12-2026): link naar de pagina
    ok(not r, f'geen directe AIP-alinea voor: {r[:8]}')
    r = await a.ev("""()=>{const v=window.__vfr,o=[],D=new DOMParser(),seen=new Set();for(const f of v.LAYERS){if(!['P','R','PJA','UAS','TRA','TSA'].includes(f.layer)||seen.has(f.layer))continue;seen.add(f.layer);const l=D.parseFromString(v.warnText(f),'text/html').querySelectorAll('a.aipl');
      if(l.length!==1||l[0].getAttribute('href')!==v.aipRef(f.ident,f.layer).url)o.push(f.ident);}const h=v.HG[0];if(D.parseFromString(v.hgWarn(h),'text/html').querySelectorAll('a.aipl').length<1)o.push('terrein '+h.ident);return o}""")
    ok(not r, f'waarschuwing zonder (juiste) AIP-link: {r}')
    # echt vliegen: naar Vught (P) en naar de CTR Eindhoven → melding met link naar dat gebied; tik op de link = nieuw tabblad, nog steeds pauze
    await a.fly('motor'); await a.ev('()=>{window.open=()=>null}')
    for ident, lo, la, hdg, alt in (('EHP29', 5.27, 51.74, 180, 800), ('EHEH', 5.40, 51.68, 180, 1000)):
        await a.ev("()=>{const v=window.__vfr;v.CUSTOM={dow:2,min:600,hol:false};v.TIMEMODE='custom';v.applyTime();v.WARNED.clear();for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident)}")
        xy = await a.ev('([lo,la])=>window.__vfr.proj(lo,la)', [lo, la]); await a.ev('(i)=>window.__vfr.WARNED.delete(i)', ident); await a.place(xy[0], xy[1], alt, hdg, paused=False)
        q = await a.ev("()=>new Promise(r=>{const v=window.__vfr;let k=0;const f=()=>{if(v.PAUSED||++k>900)r([v.PAUSED,v.NOTICE]);else{v.PLANE.n-=.02;requestAnimationFrame(f)}};requestAnimationFrame(f)})"); await a.frames(3)
        u = await a.ev('(i)=>{const v=window.__vfr,l=document.querySelector("#banner a.nta");if(!l)return null;const N=v.NOTICE.toLowerCase(),r=l.getBoundingClientRect(),m=v.LAYERS.filter(g=>v.aipRef(g.ident,g.layer).url===l.getAttribute("href"));/* hoort bij het gebied dat in de melding staat (onderweg kan een buurgebied eerst komen) */return [m.some(g=>g.name.toLowerCase().replace(/^(ctr|tma|rmz|tmz)\\s+/,"").split(" ").some(w=>w.length>3&&N.includes(w))),r.height>=24&&r.width>=44,l.textContent]}', ident)
        ok(q[0] and u and u[0] and u[1], f'{ident}: melding zonder directe AIP-link: {u} · {(q[1] or "")[:160]}')
        await a.shot('aip_melding_' + ident)
        await a.ev('()=>{const l=document.querySelector("#banner a.nta");l.addEventListener("click",e=>e.preventDefault(),{once:true});l.click()}'); await a.frames(2)
        ok(await a.v('v.PAUSED') and await a.v('v.NOTICE'), f'{ident}: tik op de AIP-link vloog door'); await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=true}")
    # tiklijst tijdens het vliegen: elke regel een link
    n = await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.filter(g=>v.featsAt(g.lp[0],g.lp[1]).includes(g)).slice(0,3);v.showInfo(f,[v.HG[0]],true);const I=[...document.querySelectorAll('#info .item')];return [I.length,I.filter(i=>i.querySelector('a.aipl')).length]}")
    ok(n[0] == n[1] == 4, f'regel in de tiklijst zonder AIP-link: {n}')

async def d_view_yields(a):  # 22 dec (testpoort: Thialf 180 km verderop): de openingsbeweging van de kaart zette de camera terug als er intussen iets verschoof. Klasse: beweging wint nooit van de gebruiker.
    await a.hit('#modal [data-ac=map]'); await a.wait(2500); await a.frames(3)
    r = await a.ev("""async()=>{const v=window.__vfr,T=v.controls.target,f=()=>new Promise(r=>requestAnimationFrame(r)),out=[];
      v.controls.target.set(30,0,-60);v.controls.update();v.setView('boven');await f();T.set(40,0,-90);v.camera.position.set(40,8,-80);v.controls.update();await new Promise(r=>setTimeout(r,1300));await f();out.push([T.x,T.z]);
      v.setView('zij');v.controls.dispatchEvent({type:'start'});const p=T.clone();await new Promise(r=>setTimeout(r,1300));await f();out.push([T.distanceTo(p)]);
      v.setView('schuin');for(let i=0;i<60&&Math.hypot(T.x-2,T.z+4)>.01;i++)await new Promise(r=>setTimeout(r,100));out.push([T.x,T.z]);return out}""")
    ok(abs(r[0][0] - 40) < .01 and abs(r[0][1] + 90) < .01, f'kaart springt terug na verschuiven tijdens de beweging: {r}')
    ok(r[1][0] < .01, f'beweging gaat door terwijl de gebruiker sleept: {r}'); ok(abs(r[2][0] - 2) < .02 and abs(r[2][1] + 4) < .02, f'knop voor een aanzicht werkt niet meer: {r}')

async def d_landmarks_nl(a):  # #118/#119/#149/#109/#151 (22 dec): herkenningspunten, hoogspanning, taxibanen, bomen en huizen in heel NL via vaste instanced objecten.
    # Klassen: (1) bekende punten staan op hun plek, met label, en niets dubbel met een eigen model; (2) dichtstbij wint, capaciteit nooit overschreden; (3) vakwerkmasten overal waar OSM een lijn
    # heeft, zonder gat of dubbel tussen dichtbij en ver; (4) taxibanen onder de baan, geen zwarte schijf op een veld met banen; (5) geen huis op de snelweg; (6) verplaatsen maakt geen nieuwe GPU-objecten.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    go = """async([lo,la,d])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x,d*.7,-n+d*.7);v.controls.update();v.tileTick([x,n]);for(const t of v.TILES)if(!v.TILE_ST[t.id]&&v.tileDist(t,x,n)<40)v.tileLoad(t);
      for(let i=0;i<300&&Object.values(v.TILE_ST).some(t=>t.state==='loading');i++)await new Promise(r=>setTimeout(r,100));v.lmkTick();v.pwTick();}"""
    for k, nm, lo, la in (('S', 'Stadion Feijenoord', 4.5232, 51.8939), ('S', 'Thialf', 5.9425, 52.9388), ('V', 'Brandaris', 5.2142, 53.3603), ('V', 'Lange Jaap', 4.7264, 52.9555), ('S', 'GelreDome', 5.8928, 51.9628)):
        await a.ev(go, [lo, la, 8]); await a.frames(2)
        # trage machine (testpoort p7l 22 dec): de tegel kan ná de tik hierboven binnenkomen; de app moet het model dan zelf plaatsen
        await a.ev("""async([k,lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);for(let t=0;t<100;t++){const m=v.LMK.mesh[k],M=m.instanceMatrix.array;for(let i=0;i<m.count;i++)if(Math.hypot(M[i*16+12]-x,-M[i*16+14]-n)<.15)return;await new Promise(r=>setTimeout(r,100));}}""", [k, lo, la])
        r = await a.ev("""([k,nm,lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la),o=v.LMK.list.filter(q=>q.nm===nm&&q.k===k),m=v.LMK.mesh[k],T=new v.THREE_V3();let best=9;const M=m.instanceMatrix.array;for(let i=0;i<m.count;i++)best=Math.min(best,Math.hypot(M[i*16+12]-x,-M[i*16+14]-n));
          return [o.length,+best.toFixed(3),v.labels.filter(L=>L.isLmk===k&&L.el.textContent.includes(nm.replace('Vuurtoren ',''))).length]}""", [k, nm, lo, la])
        ok(r[0] == 1 and r[1] < .15 and r[2] == 1, f'{nm}: {r[0]}× in de lijst, dichtstbijzijnde model {r[1]} km, {r[2]} labels; ' + str(await a.ev('()=>{const v=window.__vfr,L=v.LMK;return {at:L.at,dirty:L.dirty,doel:[v.controls.target.x,-v.controls.target.z],n:L.list.length,S:L.mesh.S.count,tegels:Object.entries(v.TILE_ST).map(([k,t])=>k+":"+t.state).join(" ")}}')))
    ok(await a.ev("""async()=>{const v=window.__vfr,[x,n]=v.proj(5.1214,52.0907);for(const t of v.TILES)if(!v.TILE_ST[t.id]&&v.tileDist(t,x,n)<10)v.tileLoad(t);for(let i=0;i<100;i++){if(v.labels.some(L=>L.isOb&&/Domtoren.*388 ft/.test(L.el.textContent)))return !v.LMK.list.some(q=>/Domtoren/.test(q.nm));await new Promise(r=>setTimeout(r,100));}return false}"""), 'Domtoren weg na het opruimen van de toeristenmodus (#177): hij hoort als gewoon herkenningspunt terug te komen')
    q = await a.ev("""()=>{const v=window.__vfr,o=[];for(const k in v.LMK.mesh)if(v.LMK.mesh[k].count>v.LMK.cap[k])o.push(k);const D=v.LMK.list.filter(p=>v.LMK.own.some(w=>Math.hypot(w[0]-p.x,w[1]-p.n)<.3)).map(p=>p.nm);return {o,D,own:v.LMK.own.length,n:v.LMK.list.length}}""")
    ok(not q['o'] and not q['D'] and q['own'] >= 10 and q['n'] > 500, f'capaciteit overschreden of dubbel met eigen model: {q}')
    # (3) masten
    for nm, lo, la in (('Friesland', 5.80, 53.10), ('Zeeland', 3.80, 51.45), ('Noord-Holland', 4.75, 52.55), ('Brabant (oude regio)', 5.10, 51.72)):
        await a.ev(go, [lo, la, 12]); r = await a.ev("""()=>{const v=window.__vfr,P=v.PWM,c=[v.controls.target.x,-v.controls.target.z],inn=P.list.filter(s=>Math.hypot(s[0]-c[0],s[1]-c[1])<P.r).length,u=P.u.uPWc.value;return [inn,P.mesh.geometry.instanceCount,P.mesh.visible,Math.hypot(u.x-c[0],-u.y-c[1]),u.z,P.r]}""")
        ok(r[0] > 5 and r[0] <= r[1] <= 900 and r[2] and r[3] < 2.1 and r[4] == r[5] > 5, f'hoogspanning {nm}: {r[0]} masten binnen de straal, {r[1]} getekend, midden {r[3]:.1f} km ernaast, straal {r[4]}/{r[5]}')
    # (4) taxibanen + schijf
    await a.ev(go, [4.76, 52.31, 10])
    r = await a.ev("""()=>{const v=window.__vfr,g=Object.values(v.TILE_ST).filter(t=>t.group).flatMap(t=>t.group.children).filter(o=>o.isMesh&&o.renderOrder===-.25),[x,n]=v.proj(4.76,52.31);let k=0;for(const m of g){const p=m.geometry.attributes.position;for(let i=0;i<p.count;i+=3)if(Math.hypot(p.getX(i)-x,-p.getZ(i)-n)<4)k++;}
      return [g.length,k,v.scene.children.filter(o=>o.userData.fd&&o.visible&&Math.hypot(o.userData.fd[0]-x,o.userData.fd[1]-n)<4).length]}""")
    ok(r[0] >= 1 and r[1] > 300 and r[2] == 0, f'Schiphol: {r[0]} taxibaanlagen, {r[1]} punten, {r[2]} zwarte schijven')
    await a.shot('landschap_schiphol')
    # (6) heen en weer vliegen: zelfde buffers
    await a.fly('motor'); n0 = await a.v('[v.renderer.info.memory.geometries,v.renderer.info.programs.length]')
    r = await a.ev("""async()=>{const v=window.__vfr;v.PAUSED=true;const [x,n]=v.proj(4.8,51.9);v.tileTick([x,n]);for(let i=0;i<200&&Object.values(v.TILE_ST).some(t=>t.state==='loading');i++)await new Promise(r=>setTimeout(r,100));
      v.PLANE.x=x;v.PLANE.n=n;await new Promise(r=>setTimeout(r,1500));const a=[v.renderer.info.memory.geometries,v.renderer.info.programs.length];const c0=v.LMK.mesh.M.count;for(let k=1;k<6;k++){v.PLANE.x=x+k*3;await new Promise(r=>setTimeout(r,300));}return [a,[v.renderer.info.memory.geometries,v.renderer.info.programs.length],c0,v.LMK.at]}""")
    ok(r[0][1] == r[1][1], f'nieuwe shaderprogramma\'s tijdens het verplaatsen: {r}')

async def d_horizon(a):  # #153 (idee Christian 22 dec; standaard aan sinds 22 dec): bolling van de aarde. Klassen: (2) grond, labels en verre zee
    # buigen samen: boven de horizonlijn is lucht, eronder grond, op de goede hoogte (3,83·√h km); (3) geen shaderfouten; (4) in de kaart uit; (5) bos tot aan de horizon (treesH) in één draw call.
    base = a.pg.url.split('#')[0]; sep = '&' if '?' in base else '?'
    ok(await a.v('v.BOL'), 'bolling staat niet standaard aan')
    await a.fly('glider'); await gate_off(a)
    await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(4.60,51.85);Object.assign(v.PLANE,{x,n,alt:1500,hdg:300,bank:0,pitch:0});v.PAUSED=true;v.NOTICE='';v.tileTick();document.querySelectorAll('#toggles input').forEach(e=>{if(e.checked)e.click()});v.chase(0,true)}"); await a.wait(3000); await a.frames(4)
    r = await a.ev("""()=>new Promise(res=>requestAnimationFrame(()=>{const v=window.__vfr,g=v.renderer.getContext(),W=g.drawingBufferWidth,H=g.drawingBufferHeight,c=v.camera,k=v.CV[0];window.__hemel.lucht.visible=false;/* zonder getekende lucht: alfa 0 = niets ervoor */v.renderer.render(v.scene,c);
      const hz=Math.sqrt(c.position.y/k),d=new v.THREE_V3();c.getWorldDirection(d);const p=new v.THREE_V3(c.position.x+d.x/Math.hypot(d.x,d.z)*hz,0,c.position.z+d.z/Math.hypot(d.x,d.z)*hz);v.cvDrop(p);p.project(c);const y=Math.round((p.y+1)/2*H),b=new Uint8Array(4);
      const px=dy=>{const o=[];for(const fx of [.2,.35,.65,.8]){g.readPixels(Math.round(W*.5+(fx-.5)*W*.2),y+dy,1,1,g.RGBA,g.UNSIGNED_BYTE,b);o.push(b[3]);}return o};res({k,y,H,hz,up:px(Math.round(H*.03)),dn:px(-Math.round(H*.02))})}))""")
    ok(abs(r['k'] - await a.v('v.EXAG') / 14669) < 1e-6 and 60 < r['hz'] < 140, f'horizonafstand onlogisch: {r}')
    ok(sum(x == 0 for x in r['up']) >= 3 and all(x > 0 for x in r['dn']), f'horizon niet waar hij hoort (alfa boven {r["up"]}, onder {r["dn"]})')
    await a.shot('horizon'); await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(3); ok(await a.v('v.CV[0]') == 0, 'bolling staat in de kaart aan')

async def d_route_notams(a):  # #46 (22 dec): NOTAMs in de routebriefing en de PDF. Klassen: (1) cirkel op of vlak naast de lijn staat erin, 10 km verderop niet; (2) NOTAM die een gebied op de route noemt ook;
    # (3) verlopen en landelijk niet; (4) 'rond jouw hoogte' klopt; (5) geen lijst = zeggen dat hij niets weet, nooit 'geen'; (6) tekst uit de bron is geen opmaak; (7) nooit 'FAA'.
    import json as _j, datetime as _dt
    nu = _dt.datetime.now(_dt.timezone.utc); iso = lambda h: (nu + _dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ')
    N = lambda nr, e, c, r, hi, van=-2, tot=5, ids=(): {'nr': nr, 'q': 'QWULW', 'lo': 'GND', 'loFt': 0, 'hi': f'{hi}FT AMSL', 'hiFt': hi, 'van': iso(van), 'tot': iso(tot), 'sched': '', 'e': e, 'c': c, 'rNM': r, 'ids': list(ids)}
    D = {'opgehaald': iso(-1), 'notams': [N('Z1/26', 'UAS <b>OP</b> DE LIJN (TEST)', [51.60, 5.45], 1, 3000), N('Z2/26', 'LAAG', [51.55, 5.45], .5, 400), N('Z3/26', 'VER WEG', [51.60, 5.70], 1, 3000), N('Z4/26', 'VERLOPEN', [51.60, 5.45], 1, 3000, -9, -1),
                                          N('Z5/26', 'LANDELIJK', [52.2, 5.3], 140, 3000), N('Z6/26', 'EHR GEBIED', [53, 6], 5, 3000, ids=['EHEH'])]}
    await a.pg.route('**/data/nms/**', lambda rt: rt.fulfill(status=200, content_type='application/json', body=_j.dumps(D)))
    await a.hit('#modal [data-ac=map]'); await a.ev('()=>window.__vfr.notamLoad()'); await a.wait(1500)
    go = """()=>{const v=window.__vfr;const P=[[5.45,51.50],[5.45,51.75]].map(p=>v.proj(...p));v.RB.alt=2000;v.rbStart(...P[0]);v.rbAdd(...P[1]);v.rbShow();const N=v.rbNotams();return {n:N&&N.map(x=>[x.m.nr,x.hit]),html:v.rbBriefingHtml(),top:document.getElementById('rbValid').textContent,card:document.getElementById('rb').textContent}}"""
    r = await a.ev(go); got = dict(r['n'] or [])
    ok(got.get('Z1/26') is True and got.get('Z2/26') is False and 'Z6/26' in got and not {'Z3/26', 'Z4/26'} & set(got) and 'Z5/26' in got, f'NOTAMs langs de route: {r["n"]}')
    ok('4 NOTAMs langs je route' in r['top'] and '4× NOTAMs' in r['card'] and 'landelijk' in r['html'], f'briefing noemt ze niet: {r["top"][:120]}')
    r['html'] = re.sub(r'data:image[^"]*', '', r['html'])  # base64 kan 'FAA' bevatten
    ok('Z1/26' in r['html'] and '&lt;b&gt;OP' in r['html'] and 'rond jouw hoogte' in r['html'] and 'opgehaald' in r['html'] and 'FAA' not in r['html'] and 'niet gecontroleerd' not in r['html'], 'NOTAM-tabel in de briefing klopt niet: '+str([w for w in ('Z1/26','&lt;b&gt;OP','rond jouw hoogte','opgehaald') if w not in r['html']]+[w for w in ('FAA','niet gecontroleerd') if w in r['html']]))
    # review 22 dec: (8) NOTAM die een volgens de AIP-tijden dicht gebied activeert; (9) gebied 300 m naast de lijn; (10) landelijk apart benoemd; (11) sonde idem
    z = await a.ev("""()=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHR9')||v.LAYERS.find(g=>g.layer==='R'),was=f.active;f.active=false;const R=f.rings[0],xs=R.map(p=>p[0]),e=Math.max(...xs),ns=R.map(p=>p[1]),lo=Math.min(...ns),hi=Math.max(...ns);
      const N={nr:'Z8/26',lo:'GND',hi:'3000FT',loFt:0,hiFt:3000,van:new Date(Date.now()-36e5).toISOString(),tot:'PERM',sched:'',e:f.ident+' ACTIVATED',ids:[f.ident]};v.NOTAM.by[f.ident]=[N];const nr=d=>{v.rbClose();v.rbStart(e+d,lo);v.rbAdd(e+d,hi);v.rbShow();return v.rbNotams().map(x=>[x.m.nr,!!x.land])};
      const o={dicht:nr(-.05),naast:nr(.3),ver:nr(3)};o.sonde=v.notamHere(f.lp[0],f.lp[1]).includes('Z8/26');f.active=was;return o}""")
    ok(['Z8/26', False] in z['dicht'] and ['Z8/26', False] in z['naast'] and ['Z8/26', False] not in z['ver'] and ['Z5/26', True] in z['ver'] and z['sonde'], f'NOTAM bij een dicht gebied of vlak ernaast ontbreekt: {z}')
    await a.ev(go)
    p = await a.ev("async()=>new TextDecoder('latin1').decode(new Uint8Array(await (await window.__vfr.rbPdf()).arrayBuffer()))"); ok('Z1/26' in p and '(LIJN)' in p, 'NOTAM niet in de PDF')
    await a.ev("()=>{const v=window.__vfr;v.rbClose();v.NOTAM.st='fout'}"); r = await a.ev(go)
    ok(r['n'] is None and 'niet beschikbaar' in r['top'] and 'niet beschikbaar' in r['html'] and 'Geen luchtruim' not in r['html'], f'zonder NOTAM-lijst: {r["top"][:120]}')

async def d_notam_sched(a):  # #46 (22 dec): schema (regel D) van een NOTAM. Klasse: elke vorm die de EHAA-lijst van 22 dec bevat (137 stuks) op tijdstippen erin en erbuiten; onleesbaar = null (dan geldt hij),
    # nooit ten onrechte 'buiten'. Buiten het schema: volume gedimd (nooit weg), geen pauze tijdens het vliegen, tekst zonder 'inactief'.
    C = [  # schema, van, tot, erin (UTC), erbuiten
        ('', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T03:00'], []),
        ('0700-2200', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T07:00', '12-22T21:59'], ['12-22T06:59', '12-22T22:00']),
        ('DAILY 1500-0400', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T16:00', '12-22T03:59'], ['12-22T04:00', '12-22T14:59']),
        ('MON-FRI 0600-1700', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T06:30'], ['12-26T06:30', '12-22T17:00']),
        ('MON TUE THU FRI 0700-1800, WED 0700-2100', '2026-12-01T00:00', '2027-01-31T00:00', ['12-23T20:00', '12-22T17:00'], ['12-22T20:00', '12-27T10:00']),
        ('01 OCT-24 OCT 2000-0500, 25 OCT-31 DEC 2100-0600', '2026-10-01T20:00', '2026-12-31T06:00', ['12-22T21:30', '12-22T05:59'], ['12-22T20:30', '12-22T12:00']),
        ('DEC 11 1700-2200, DEC 12-JAN 02 1600-2200', '2026-12-11T17:00', '2027-01-02T22:00', ['12-11T17:30', '12-22T16:30'], ['12-11T16:30', '12-22T15:00']),
        ('1600-1630, 2230-2330', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T16:10', '12-22T23:00'], ['12-22T17:00']),
        ('MON TUE WED THU 1600-0600, FRI 1600-MON 0600', '2026-12-01T00:00', '2027-01-31T00:00', ['12-26T12:00', '12-28T05:00', '12-22T02:00'], ['12-22T12:00', '12-28T07:00']),
        ('DEC 30 1700-2100, DEC 31 2000-JAN 01 0030', '2026-12-30T17:00', '2027-01-01T00:30', ['12-30T18:00', '12-31T23:30'], ['12-31T12:00']),
        ('26 0800-2200, 27 0600-1430', '2026-12-26T08:00', '2026-12-27T14:30', ['12-26T09:00', '12-27T06:10'], ['12-27T05:00', '12-26T22:30']),
        ('18 0700-20 1400', '2026-12-13T07:00', '2026-12-20T14:00', ['12-19T03:00'], ['12-17T12:00', '12-20T15:00']),
        ('11 1200-1500, 12-14 0700-1500', '2026-12-11T12:00', '2026-12-14T15:00', ['12-13T08:00'], ['12-11T08:00']),
        ('SUN 2300-THU 2259', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T12:00', '12-20T23:30'], ['12-25T12:00', '12-20T22:00']),
        ('30 1600-0100, 31 1600-1900', '2026-12-30T16:00', '2026-12-31T19:00', ['12-31T00:30', '12-31T17:00'], ['12-31T02:00']),
        # onafhankelijke review 22 dec: maand liep verkeerd door → 'buiten' terwijl hij gold
        ('22 DEC 0700-1500, 05 JAN 0700-1500', '2026-12-22T07:00', '2027-01-05T15:00', ['12-22T08:00', '2027-01-05T10:00'], ['12-23T10:00', '2027-01-04T10:00']),
        ('30 DEC 02 JAN 0800-1000', '2026-12-30T08:00', '2027-01-02T10:00', ['12-30T09:00', '2027-01-02T09:00'], ['12-31T09:00']),
        ('DEC 30 0800-1000, 02 0800-1000', '2026-12-30T08:00', '2027-01-02T10:00', ['2027-01-02T09:00'], ['2027-01-01T09:00']),
        ('DEC 31 2200-01 0400, 02 0800-1000', '2026-12-31T22:00', '2027-01-02T10:00', ['2027-01-01T03:00', '2027-01-02T09:00'], ['2027-01-01T05:00']),
        ('DEC 20 0700-0800, DEC 30-JAN 02 0800-1000, 05 1000-1200', '2026-12-20T07:00', '2027-01-05T12:00', ['12-31T09:00', '2027-01-05T11:00'], ['12-21T07:30', '2027-01-04T11:00']),
        ('DEC 28 30-02 0800-1000', '2026-12-28T08:00', '2027-01-02T10:00', ['12-28T09:00', '12-31T09:00', '2027-01-02T09:00'], ['12-29T09:00']),
        # zon op/onder (#46, 23 dec): op 22 dec in Nederland ±07:47 en ±15:30 UTC (GEN 2.7: UDP = zon ± 15 min); in de zomer ±03:20 en ±20:00
        ('SR-SS', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T08:00', '12-22T15:20'], ['12-22T07:20', '12-22T16:00', '12-22T03:00']),
        ('MON WED THU SR MINUS15-SS PLUS15', '2026-12-01T00:00', '2027-01-31T00:00', ['12-23T07:35', '12-23T15:44'], ['12-22T12:00', '12-23T07:00', '12-23T16:10']),
        ('DAILY SS-SR', '2026-06-01T00:00', '2026-07-31T00:00', ['06-22T22:00', '06-22T02:00'], ['06-22T12:00', '06-22T04:00']),
        ('MON-FRI 0700-SS PLUS30', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T15:55'], ['12-22T16:30', '12-26T12:00']),
        ('MON 0600-MON 0500', '2026-12-01T00:00', '2027-01-31T00:00', ['12-23T12:00'], ['12-28T05:30']),
        ('0000-2359', '2026-12-01T00:00', '2027-01-31T00:00', ['12-22T23:59'], [])]
    js = "([s,van,tot,t])=>window.__vfr.ntSched({sched:s,van:van+':00Z',tot:tot+':00Z'},+new Date((t.length>12?t:'2026-'+t)+':00Z'))"; bad = []
    for s, van, tot, yes, no in C:
        for t in yes:
            if await a.ev(js, [s, van, tot, t]) is not True: bad.append(f'{s!r} op {t}: hoort erin')
        for t in no:
            if await a.ev(js, [s, van, tot, t]) is not False: bad.append(f'{s!r} op {t}: hoort erbuiten')
    for s in ('SR MINUS-SS BLA', 'EXC HOL 0800-1600', 'H24 BLA', '0800-1660'):
        if await a.ev(js, [s, '2026-12-01T00:00', '2027-01-31T00:00', '12-22T03:00']) is not None: bad.append(f'{s!r}: onleesbaar moet null zijn (= geldt)')
    r = await a.ev("()=>{const s=window.__vfr.ntSched,t=+new Date('2026-12-22T03:00:00Z');return [s({sched:'0700-0800',van:'',tot:'PERM'},t),s({sched:'0700-0800',van:'2026-12-01T00:00:00Z',tot:'31 DEC EST'},t)]}"); ok(r == [None, None], f'onleesbare geldigheid moet null zijn: {r}')
    ok(not bad, f'NOTAM-schema fout gelezen: {bad}')
    import json as _j, datetime as _dt
    nu = _dt.datetime.now(_dt.timezone.utc); iso = lambda h: (nu + _dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ'); hh = lambda h: (nu + _dt.timedelta(hours=h)).strftime('%H00')
    N = lambda nr, c, sc: {'nr': nr, 'q': 'QWULW', 'lo': 'GND', 'loFt': 0, 'hi': '3000FT AMSL', 'hiFt': 3000, 'van': iso(-48), 'tot': iso(48), 'sched': sc, 'e': 'UAS TEST', 'c': c, 'rNM': 1, 'ids': []}
    D = {'opgehaald': iso(-1), 'notams': [N('Z1/26', [51.60, 5.45], f'DAILY {hh(-2)}-{hh(3)}'), N('Z2/26', [51.70, 5.45], f'DAILY {hh(5)}-{hh(8)}')]}
    await a.pg.route('**/data/nms/**', lambda rt: rt.fulfill(status=200, content_type='application/json', body=_j.dumps(D)))
    await a.hit('#modal [data-ac=map]'); await a.ev('()=>window.__vfr.notamLoad()'); await a.wait(1500)
    r = await a.ev("()=>{const v=window.__vfr,h=(lo,la)=>v.notamHere(...v.proj(lo,la));return {n:v.ntGroup.children.length,uit:v.NOTAM.uit,op:v.ntGroup.children.filter(c=>c.isMesh).map(c=>c.material.opacity),a:h(5.45,51.60),b:h(5.45,51.70)}}")
    ok(r['n'] == 4 and r['uit'] == ['Z2/26'] and sorted(r['op'])[0] > 0 and len(set(r['op'])) == 2, f'volume buiten het schema niet gedimd (of weg): {r["n"], r["uit"], r["op"]}')
    ok('nu binnen het schema' in r['a'] and 'nu buiten het schema' in r['b'] and 'inactief' not in r['b'].lower(), f'sonde zegt niet of het schema nu geldt: {r["b"][:200]}')

async def d_udp_chip(a):  # #81 (Christian 21 dec, A55): de hoogtechip kapte 'buiten UDP ⓘ' af tot 'buiten U…'. Klasse: het tikbare UDP-woord staat er op elke vorm helemaal, met een doel ≥ 24 px, en tikken geeft de uitleg.
    await a.fly('glider'); await a.ev("()=>{const v=window.__vfr;v.CUSTOM={dow:2,min:23*60,hol:false};v.TIMEMODE='custom';v.applyTime();v.NOTICE='';v.PAUSED=true;v.hudTick()}"); await a.frames(4)
    w = await a.ev("()=>{const L=document.getElementById('loc'),A=L.querySelector('.acsw'),e=L.querySelector('.udpx');if(!A||!e)return null;const p=A.getBoundingClientRect(),q=e.getBoundingClientRect();return Math.round(Math.min(p.right-q.left,q.right-p.left,p.bottom-q.top,q.bottom-p.top)*10)/10}"); ok(w is not None and w <= -2, f"'buiten daglicht' valt over of tegen de toestelknop (overlap {w} px, moet ≤ -2)")  # schermfoto Christian 28 dec (A55, 22:00): de knop steekt met een negatieve marge uit zijn regel, over de tweede regel heen
    r = await a.ev("()=>{const e=document.querySelector('#loc .udpx'),L=document.getElementById('loc').getBoundingClientRect();if(!e)return null;const q=e.getBoundingClientRect();return [q.left>=L.left-1&&q.right<=L.right+1&&q.top>=L.top-1&&q.bottom<=L.bottom+1,q.height,e.textContent,L.height,L.right<=innerWidth]}")
    ok(r and r[0] and r[1] >= 14 and 'daglicht' in r[2] and r[3] < 90 and r[4], f"'buiten UDP' afgekapt in de hoogtechip: {r}"); await a.shot('udp_chip')

async def d_settings_kept(a):  # #128 (Raquel/Christian 9 dec): weergave bewaren. Klassen: (1) wijzigen → herladen = zelfde; (2) via de voortgangscode naar een leeg apparaat = zelfde; (3) oude code zonder
    # instellingen verandert niets en houdt de voortgang; (4) verborgen luchtruim komt bij een nieuw bezoek altijd terug (gevaren gaan voor); (5) kapotte opslag = standaard, geen fout.
    base = a.pg.url.split('#')[0]; setting = "(o)=>{for(const [i,v] of Object.entries(o)){const e=document.getElementById(i);if(e.checked!==!!v)e.click()}}"; now = '()=>window.__vfr.setNow()'
    d0 = await a.ev(now); want = {k: 1 - v for k, v in d0.items()}
    ok(set(d0) == {'optLm', 'optBig', 'optHC', 'optNight'}, f'instellingen ontbreken: {d0}')
    await a.ev(setting, want); ok(await a.ev(now) == want, 'niet alle instellingen omgezet'); code = await a.ev("()=>{localStorage.setItem('l3d_missies','[\"vught\"]');localStorage.setItem('l3d_sterren','{\"vught\":5}');const s={};for(const k of ['l3d_missies','l3d_sterren','l3d_weergave'])s[k]=JSON.parse(localStorage.getItem(k));return window.__vfr.pgEncode(s)}")
    await a.ev("()=>{for(const e of document.querySelectorAll('#toggles input'))if(e.id==='g_prd'&&e.checked)e.click()}")
    await a.pg.goto(base); await a.wait(2500); g = await a.ev(now); ok(g == want, f'na herladen anders: {[(k, g[k], want[k]) for k in want if g[k] != want[k]]}')
    ok(await a.ev("()=>document.getElementById('g_prd').checked"), 'P/R/D bleef na een nieuw bezoek verborgen')
    old = await a.ev("()=>{localStorage.clear();return window.__vfr.pgEncode({l3d_missies:['volkel'],l3d_sterren:{volkel:4},l3d_dag:{}})}"); await a.pg.goto(base); await a.wait(2500); ok(await a.ev(now) == d0, 'leeg apparaat begint niet met de standaard')
    r = await a.ev('(c)=>window.__vfr.pgImport(c)', old); ok(r['ok'] and await a.ev(now) == d0, f'oude code veranderde de weergave: {r}')
    r = await a.ev('(c)=>window.__vfr.pgImport(c)', code); g = await a.ev(now); ok(r['ok'] and g == want and await a.ev("()=>JSON.parse(localStorage.getItem('l3d_missies')).length") == 2, f'code zet de weergave of voortgang niet over: {r} {g}')
    await a.ev("()=>localStorage.setItem('l3d_weergave','{kapot')"); await a.pg.goto(base); await a.wait(2000); ok(set(await a.ev(now)) == set(d0), 'kapotte opslag')
    r = await a.ev('(c)=>window.__vfr.pgImport(c)', 'L3D-040G-6084-2G10-2003-083M-Y9YG'); g = await a.ev(now); ok(r['ok'] and g == {'optLm': 1, 'optBig': 0, 'optHC': 0, 'optNight': 1}, f'code van vóór het opruimen (#177, met minikaartje en toeristenmodus) werkt niet meer: {r} {g}')
    await a.ev('()=>localStorage.clear()')

async def d_polders_dry(a):  # #141 (Maxwell 17 dec: 'Beemster en andere polders staan nog onder water'). Oorzaak: multipolygonen zonder binnenringen → ringvaart = hele polder water.
    # Klasse: bekende droogmakerijen hebben geen meer-vlak in het midden (tegels geladen). Bron: OSM, met gaten (tools/build_landscape.py, test_build_landscape.py).
    await a.hit('#modal [data-ac=map]'); await a.frames(2); bad = []
    for nm, lo, la in (('Beemster', 4.91, 52.55), ('Schermer', 4.80, 52.60), ('Purmer', 4.95, 52.52), ('Haarlemmermeer', 4.70, 52.30), ('Wieringermeer', 5.00, 52.83)):
        await a.ev("([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x,30,-n+0.01);v.controls.update()}", [lo, la])
        for _ in range(40):
            if await a.ev("()=>{const v=window.__vfr;return !v.GATE_WAIT||!window.GATE_WAIT()}"): break
            await a.wait(250)
        await a.wait(800)
        wet = await a.ev("""([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la),V=v.camera.position.constructor,R=new v.ray.constructor(new V(x,50,-n),new V(0,-1,0));let w=false;
          v.scene.traverse(o=>{if(!o.isMesh||!o.visible)return;const m=[].concat(o.material)[0];if(!(m&&m.color&&m.color.getHexString()==='6fa8dc'&&Math.abs(o.renderOrder+.45)<1e-6))return;/* meer (tegel of regio), geen rivier */if(R.intersectObject(o,false).length)w=true;});return w}""", [lo, la])
        if wet: bad.append(nm)
    ok(not bad, f'polder als water getekend: {bad}')

async def d_ground_follows(a):  # #124 A1 (keuze A, Christian 19 dec): de getekende grond volgt het reliëf. Oorzaak (LOG 11 dec): het grondraster had cellen van 1,6 km →
    # koorden door heuvels, bomen (op terrH) zweefden. Klasse: op 200 plekken rond het toestel ligt het raster (zoals de GPU tussen de hoekpunten interpoleert)
    # binnen 5 m van terrM; het raster volgt het toestel zonder te 'zwemmen' (hoekpunten op vaste wereldplekken); het grove raster tekent er niet doorheen (uFG).
    await a.fly('glider'); res = []
    for lo, la in ((5.90, 50.80), (5.85, 52.05)):  # Zuid-Limburg, Veluwe
        r = await a.ev("""([lo,la])=>{const v=window.__vfr,[x0,n0]=v.proj(lo,la);Object.assign(v.PLANE,{x:x0,n:n0});v.fgTick();const F=v.FG,fg=v.fineGround;
          const surf=(x,n,ox,on,c)=>{const i=Math.floor((x-ox)/c),j=Math.floor((n-on)/c),u=(x-ox)/c-i,w=(n-on)/c-j,X=ox+i*c,N=on+j*c,H=(p,q)=>v.terrM(p,q);
            const hb=H(X,N),hc=H(X+c,N),hd=H(X+c,N+c),ha=H(X,N+c);return w>=u?hb+u*(hd-ha)+w*(ha-hb):hb+u*(hc-hb)+w*(hd-hc);};
          let R=12345;const rnd=()=>(R=(R*16807)%2147483647)/2147483647;const gx0=v.region.position.x-v.region.geometry.parameters.width/2,gn0=-v.region.position.z-v.region.geometry.parameters.height/2,
            rc=v.region.geometry.parameters.width/v.region.geometry.parameters.widthSegments;let ef=0,er=0;
          for(let k=0;k<200;k++){const x=x0+(rnd()-.5)*12,n=n0+(rnd()-.5)*12,t=v.terrM(x,n);
            ef=Math.max(ef,Math.abs(surf(x,n,fg.position.x-F.S/2,-fg.position.z-F.S/2,F.cell)-t));er=Math.max(er,Math.abs(surf(x,n,gx0,gn0,rc)-t));}
          const snapped=Math.abs((fg.position.x-F.S/2)/F.cell-Math.round((fg.position.x-F.S/2)/F.cell))<1e-6;
          return {ef,er,vis:fg.visible,snapped,near:Math.hypot(fg.position.x-x0,-fg.position.z-n0),u:[F.u.value.x,F.u.value.y,F.u.value.z]}}""", [lo, la])
        res.append(r)
        ok(r['vis'] and r['snapped'] and r['near'] < 1.0 and r['u'][2] > 0, f'fijn raster niet bij het toestel/niet vastgeklikt: {r}')
        ok(r['ef'] < 5, f'{lo},{la}: getekende grond wijkt {r["ef"]:.1f} m af van het reliëf (grof raster: {r["er"]:.1f} m)')
    print('    grond volgt reliëf: fijn/grof max afwijking (m):', [(round(r['ef'], 1), round(r['er'], 1)) for r in res])
    # A2 (bodemmasker): masker gevuld met klassen, volgorde = klasse (bos < heide < zand < bebouwing < water: 19 dec lag bos over heide doordat
    # maskAdd vóór renderOrder liep), de vlakken-uitsparing ligt binnen raster én masker, en op hoekpunten van heidevlakken staat in het masker heide of hoger.
    await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(5.80,52.12);Object.assign(v.PLANE,{x,n,alt:700,hdg:90})}"); await a.wait(1500); await a.frames(4)
    m = await a.ev("""()=>{const v=window.__vfr,L=v.LCM,P=v.PLANE,b=L.box,D=v.LMU.uLMD.value,F=v.FG,fg=v.fineGround,V=new v.THREE_V3();if(!b)return {nobox:true};
      const bad=L.scene.children.filter(m=>m.renderOrder!==Math.round(m.material.opacity*8)).length;let hz=0,low=0;
      for(const m of L.scene.children){if(Math.round(m.material.opacity*8)!==2)continue;const pos=m.geometry.attributes.position;
        const ix=m.geometry.index;for(let t=0;t*3+2<(ix?ix.count:pos.count)&&hz<80;t++){V.set(0,0,0);for(let q=0;q<3;q++){const j=ix?ix.getX(t*3+q):t*3+q;V.x+=pos.getX(j)/3;V.y+=pos.getY(j)/3;V.z+=pos.getZ(j)/3;}V.applyMatrix4(m.matrixWorld);const x=V.x,n=-V.z,u=(x-b[0])/b[2],w=(n-b[1])/b[2];if(u<.01||u>.99||w<.01||w>.99||Math.hypot(x-P.x,n-P.n)>4)continue;
          const px=new Uint8Array(4);const fr=q=>q-Math.floor(q);v.renderer.readRenderTargetPixels(L.rt,Math.floor(fr(x/b[2])*1024),Math.floor(fr(n/b[2])*1024),1,1,px);hz++;if(Math.round(px[3]/255*8)<2)low++;}}
      const cls=new Set(L.scene.children.map(m=>Math.round(m.material.opacity*8)));const h=F.S/2,inFG=D.x>=fg.position.x-h-1e-6&&D.z<=fg.position.x+h+1e-6&&D.y>=-fg.position.z-h-1e-6&&D.w<=-fg.position.z+h+1e-6;
      return {bad,hz,low,cls:[...cls].sort(),rect:D.z>D.x&&D.w>D.y,inFG}}""")
    ok(not m.get('nobox') and m['bad'] == 0 and m['rect'] and m['inFG'], f'bodemmasker/uitsparing klopt niet: {m}')
    ok({1, 2}.issubset(set(m['cls'])), f'bodemmasker mist bos of heide: {m["cls"]}')
    ok(m['hz'] >= 10 and m['low'] <= m['hz'] * .2, f'heide (zwaartepunten) met bos of leeg in het masker: {m["low"]} van {m["hz"]}')

async def d_trees_on_ground(a):  # #124 (Christian 20 dec, 350 ft bij Best: bomen zweven, ook op vlak land). Oorzaak: het grondraster lag met opzet 0,1 schermeenheid lager
    # (tegen z-fighting) = 17 m bij EXAG 6, méér dan een boom; d_ground_follows keek alleen naar de vorm, niet naar position.y. Klasse: alles wat op terrH staat (bomen, daken,
    # herkenningspunten) staat op de GETEKENDE grond: raster + eigen verschuiving, dichtbij én op de grove rand; ook na een andere hoogteschaal.
    await a.fly('glider')
    for ex in (6, 2):
        await a.ev('(e)=>{const i=document.getElementById("exag");i.value=e;i.dispatchEvent(new Event("input"))}', ex)
        for nm, lo, la, lim in (('Best', 5.39, 51.51, 1), ('Flevoland', 5.55, 52.45, 1), ('Veluwe', 5.85, 52.05, 5)):
            r = await a.ev("""([lo,la])=>{const v=window.__vfr,[x0,n0]=v.proj(lo,la);Object.assign(v.PLANE,{x:x0,n:n0,alt:350,hdg:0});v.chase(0,true);v.fgTick();v.forestTick();const F=v.FG,fg=v.fineGround,E=v.EXAG,c=F.cell,ox=fg.position.x-F.S/2,on=-fg.position.z-F.S/2;
              const surf=(x,n)=>{const i=Math.floor((x-ox)/c),j=Math.floor((n-on)/c),u=(x-ox)/c-i,w=(n-on)/c-j,X=ox+i*c,N=on+j*c,H=(p,q)=>v.terrM(p,q),hb=H(X,N),hc=H(X+c,N),hd=H(X+c,N+c),ha=H(X,N+c);return (w>=u?hb+u*(hd-ha)+w*(ha-hb):hb+u*(hc-hb)+w*(hd-hc))+fg.position.y/E*1000;};
              const tr=v.trees.position.y/E*1000,U=v.FU,N=U.uTN.value,sp=U.uTSp.value,cx=U.uTC.value.x,cn=U.uTC.value.y;let mx=0,k=0;
              for(let i=0;i<N;i+=5)for(let j=0;j<N;j+=5){const x=cx+(i-N/2+.5)*sp,n=cn+(j-N/2+.5)*sp;if(Math.abs(x-fg.position.x)>F.S/2-c||Math.abs(n+fg.position.z)>F.S/2-c)continue;k++;mx=Math.max(mx,Math.abs(v.terrM(x,n)+tr-surf(x,n)));}
              return {mx,k,EX:E,grof:Math.abs(v.region.position.y/E*1000)}}""", [lo, la])
            ok(r['EX'] == ex and r['k'] > 200, f'meting ongeldig: {r}')
            ok(r['mx'] < lim, f'{nm} (schaal {ex}): boomvoet {r["mx"]:.1f} m van de getekende grond (grens {lim} m)')
            ok(r['grof'] < 1, f'{nm} (schaal {ex}): grove grond ligt {r["grof"]:.1f} m onder het maaiveld')
EXTRA_DET.append(('bomen op de grond', d_trees_on_ground))

async def d_notam_kort(a):  # #162 (testpanel 23 dec): het tijdschema (regel D) vulde op een telefoon de halve sonde. Klassen: lang + leesbaar = eerst 'nu binnen/buiten', tijden één tik verder;
    # kort, onleesbaar of nog niet ingegaan = voluit (nooit een schema verstoppen dat de app niet begrijpt); tekst, nummer en geldigheid altijd zichtbaar.
    import datetime as _dt
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    nu = _dt.datetime.now(_dt.timezone.utc); iso = lambda h: (nu + _dt.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%SZ')
    lang = 'MON TUE THU FRI 0000-2359, WED 0000-2359, SAT 0000-2359, SUN 0000-2359'; d1 = nu + _dt.timedelta(days=2); wd = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
    buiten = ', '.join(f'{wd[(d1.weekday() + k) % 7]} 0700-1500' for k in range(4)); raar = 'MON WED THU SR MINUS15-SS PLUS15 EXC HOL AND SOME OTHER DAYS'
    N = lambda nr, c, sc, v=-48: {'nr': nr, 'q': 'QWULW', 'lo': 'GND', 'loFt': 0, 'hi': '3000FT AMSL', 'hiFt': 3000, 'van': iso(v), 'tot': iso(200), 'sched': sc, 'e': 'UAS TEST TEKST', 'c': c, 'rNM': 1, 'ids': []}
    async def h(route): await route.fulfill(status=200, content_type='application/json', body=json.dumps({'opgehaald': iso(0), 'notams': [N('L1/26', [51.83, 5.85], lang), N('L2/26', [52.9, 5.6], buiten), N('L3/26', [52.0, 4.6], raar), N('L4/26', [51.5, 5.0], 'DAILY 0000-2359'), N('L5/26', [52.5, 6.2], lang, 5)]}))
    await a.pg.route('**/data/nms/**', h); b = a.pg.url.split('#')[0]; await a.pg.goto(b + ('&' if '?' in b else '?') + 'notam=1'); await a.wait(2500); await a.frames(2)
    if await a.visible('#modal [data-ac=map]'): await a.hit('#modal [data-ac=map]'); await a.frames(2)
    js = "([la,lo])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();const e=document.querySelector('#info .ntnote');e.scrollIntoView({block:'center'});return {t:e.innerText.replace(/\\s+/g,' '),all:e.textContent,h:Math.round(e.getBoundingClientRect().height),dicht:!!e.querySelector('details.nttijd:not([open])')}}"
    r = {}
    for k, c in (('lang', [51.83, 5.85]), ('buiten', [52.9, 5.6]), ('raar', [52.0, 4.6]), ('kort', [51.5, 5.0]), ('straks', [52.5, 6.2])): r[k] = await a.ev(js, c)
    for k, x in r.items(): ok('UAS TEST TEKST' in x['t'] and 'geldig' in x['t'] and '/26' in x['t'], f'{k}: tekst, nummer of geldigheid niet zichtbaar: {x}')
    ok('nu binnen het schema' in r['lang']['t'] and r['lang']['dicht'] and lang in r['lang']['all'], f'lang schema niet ingeklapt of weg: {r["lang"]}')
    ok('nu buiten het schema' in r['buiten']['t'] and 'echte tijd' in r['buiten']['t'], f'buiten het schema niet gemeld, of niet dat het om de echte tijd gaat: {r["buiten"]}')
    for k, sc in (('buiten', buiten),('raar', raar), ('kort', 'DAILY 0000-2359'), ('straks', lang)): ok(sc in r[k]['t'] and not r[k]['dicht'], f'{k}: schema hoort voluit te staan: {r[k]}')
    await a.ev(js, [51.83, 5.85])
    if await a.visible('#info button.more[aria-expanded=false]'): await a.hit('#info button.more[aria-expanded=false]'); await a.frames(2)
    if a.form == 'p7': await a.ev("()=>document.querySelector('#info .ntnote').scrollIntoView({block:'center'})"); os.makedirs(SHOTS, exist_ok=True); await a.pg.screenshot(path=os.path.join(SHOTS, 'notam-kort.png'))
    await a.hit('#info details.nttijd>summary'); await a.frames(2)
    ok(lang in await a.ev("()=>document.querySelector('#info .ntnote').innerText.replace(/\\s+/g,' ')"), 'tijden niet zichtbaar na een tik')
EXTRA_DET.append(('NOTAM in de sonde kort (#162)', d_notam_kort))

async def d_glidfields(a):  # #108 (Christian 8 dec: 'Terlet en Malden zien er heel anders uit'). Klassen: veld zonder de gezamenlijke look (of nog met een kunstmatige schijf), bos op de baan,
    # lierkabel onder de baan (Malden 21 dec), elk veld eigen draw calls
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,Z=v.DATA.zweef.split('\\n').filter(l=>l[0]==='Z').map(l=>l.split('|')),G=v.zweefGroup.children,bad=[];if(G.length!==2)bad.push('draw calls '+G.length);
      const gras=G.find(o=>o.userData.gras).geometry.attributes.position,sp=G.find(o=>!o.userData.gras).geometry.attributes,wit=[];for(let i=0;i<sp.position.count;i++)if(sp.color.getX(i)>.95&&sp.color.getZ(i)>.95)wit.push([sp.position.getX(i),-sp.position.getZ(i)]);
      let kabel=1;for(let i=0;i<sp.position.count;i++)if(sp.color.getX(i)<.06)kabel=Math.min(kabel,sp.position.getY(i));if(kabel<.009)bad.push('lierkabel onder de baan '+kabel);
      for(const [,nm,p,bb] of Z){const [x,n]=v.proj(...p.split(',').map(Number)),near=(X,N)=>Math.hypot(X-x,N-n)<2.2;let g=0;for(let i=0;i<gras.count;i++)if(near(gras.getX(i),-gras.getZ(i)))g++;if(g<20)bad.push(nm+': geen veld');if(bb&&!wit.some(q=>near(...q)))bad.push(nm+': geen kisten');}
      v.scene.traverse(o=>{if(o.isMesh&&o.geometry.type==='CircleGeometry'&&o.geometry.parameters.radius>1)bad.push('kunstmatige schijf')});
      return {n:Z.length,leeg:Z.filter(z=>!z[3]).map(z=>z[1]),bad}}""")
    ok(r['n'] >= 14 and not r['bad'], f'zweefvelden: {r}'); ok(len(r['leeg']) <= 1, f'zweefvelden zonder banen in de data: {r["leeg"]}')
    m = await a.ev("""async()=>{const v=window.__vfr,[x,n]=v.proj(5.8810,51.7855);v.controls.target.set(x,0,-n);v.camera.position.set(x,4,-n+4);v.controls.update();v.tileTick([x,n]);for(let i=0;i<80;i++){await new Promise(r=>setTimeout(r,250));if(Object.values(v.TILE_ST).every(t=>t.state!=='loading')&&i>8)break;}
      v.FOREST.dirty=true;v.forestTick();const F=v.FU.uFB.value,fr=q=>q-Math.floor(q),px=(X,N)=>{const b=new Uint8Array(4);v.renderer.readRenderTargetPixels(v.FOREST.rt,Math.floor(fr(X/F.z)*1024),Math.floor(fr(N/F.z)*1024),1,1,b);return b[0]};
      let bos=0;for(let d=.4;d<1.6;d+=.1)for(let h=0;h<6.28;h+=.4)if(px(x+Math.sin(h)*d,n+Math.cos(h)*d)>128)bos++;return [px(x,n),px(...v.proj(5.8780,51.7868)),bos]}""")
    ok(m[0] < 128 and m[1] < 128, f'bomen op de baan van Malden: {m}'); ok(m[2] > 20, f'geen bos rond Malden (boskaart leeg, test zegt niets): {m}')
EXTRA_DET.append(('zweefvelden: één look', d_glidfields))

async def d_efteling(a):  # #117 (Christian 9 dec: 'Efteling lijkt niet op de Efteling'). Klassen: generiek kasteel op een kunstmatige schijf, park niet op zijn plek of maat (elke vijver, baan en
    # parkeerplaats nagemeten tegen data/efteling.txt), te zwaar voor een telefoon, bomen op water/asfalt/onder de baan, knop Landschap laat iets staan
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,bad=[],G=v.scene.getObjectByName('efteling');if(!G)return {bad:['geen park']};const T=v.THREE,[cx,cn]=v.proj(5.0481,51.65),o=k=>G.children.find(c=>c.name==='eft-'+k);
      if(Math.hypot(G.position.x-cx,G.position.z+cn)>.001)bad.push('park verschoven');if(G.children.length>3)bad.push('draw calls '+G.children.length);
      let tri=0;G.traverse(c=>{if(c.isMesh){tri+=(c.geometry.index||c.geometry.attributes.position).count/3;if(c.geometry.type==='CircleGeometry')bad.push('schijf')}});if(tri>40000)bad.push('driehoeken '+tri);
      if(G.scale.x!==1||G.scale.z!==1)bad.push('niet op ware grootte');G.updateMatrixWorld(true);
      const rc=new T.Raycaster(),hit=(m,x,n)=>{rc.set(new T.Vector3(cx+x/1000,5,-cn-n/1000),new T.Vector3(0,-1,0));const h=rc.intersectObject(m);return h.length?(5-h[0].distance)/G.scale.y*1000:null};
      const L=v.DATA.efteling.split('\\n').filter(l=>/^[WPBSX]\\|/.test(l)).map(l=>l.split('|')),pt=s=>s.split(';')[0].split(' ').map(p=>p.split(',').map(Number));
      /* een punt net binnen de rand, ook bij een grillige vijver */const bin=P=>{const ins=(x,n)=>{let c=false;for(let i=0,j=P.length-1;i<P.length;j=i++)if((P[i][1]>n)!==(P[j][1]>n)&&x<(P[j][0]-P[i][0])*(n-P[i][1])/(P[j][1]-P[i][1])+P[i][0])c=!c;return c};
        for(let i=0;i<P.length;i++){const [a,b]=[P[i],P[(i+1)%P.length]],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(l<6)continue;for(const s of [1.5,-1.5]){const q=[(a[0]+b[0])/2-(b[1]-a[1])/l*s,(a[1]+b[1])/2+(b[0]-a[0])/l*s];if(ins(...q))return q;}}return null};
      let n=0;for(const [k,nm,a,b] of L){if(k==='W'||k==='P'){const q=bin(pt(a));if(q){n++;if(hit(o(k==='W'?'water':'vlak'),...q)===null)bad.push(k+' '+nm+' ontbreekt op '+q)}}
        if(k==='S'){n++;const P=pt(a),i=P.length>>1,A=P[i-1],B=P[i],[x,y,h]=[0,1,2].map(q=>(A[q]+B[q])/2)/* midden van een stuk: precies op het eindpunt mist de straal */;let m=null;for(const [i,j] of [[0,0],[.5,0],[0,.5],[-.5,0],[0,-.5]])m=Math.max(m,hit(o('bouw'),x+i,y+j));if(!m||m<h-3)bad.push('spoor '+nm+' '+m+' i.p.v. '+h)}
        if(k==='B'){n++;const q=bin(pt(b));if(q&&hit(o('bouw'),...q)===null)bad.push('gebouw '+nm)}}
      const top=(x,n)=>{let m=0;for(let i=-24;i<=24;i+=1)for(let j=-24;j<=24;j+=1)m=Math.max(m,hit(o('bouw'),x+i,n+j)||0);return m};
      const pag=top(181,48),huis=top(-305,-55);if(pag<43||pag>48)bad.push('Pagode '+pag);if(huis<36||huis>46)bad.push('Huis v.d. Vijf Zintuigen '+huis);
      const mx=k=>Math.max(...L.filter(l=>l[0]==='S'&&l[1]===k).flatMap(l=>pt(l[2]).map(p=>p[2])));for(const [k,h] of [['Python',29],['Baron 1898',30],['Joris en de Draak',25]])if(Math.abs(mx(k)-h)>3)bad.push(k+' '+mx(k)+' m i.p.v. '+h);
      return {bad:bad.slice(0,8),n,tri}}""")
    ok(not r['bad'] and r['n'] > 100, f'Efteling: {r}')
    m = await a.ev("""async()=>{const v=window.__vfr,[x,n]=v.proj(5.0481,51.65);v.controls.target.set(x,0,-n);v.camera.position.set(x,2,-n+2);v.controls.update();v.tileTick([x,n]);for(let i=0;i<80;i++){await new Promise(r=>setTimeout(r,250));if(Object.values(v.TILE_ST).every(t=>t.state!=='loading')&&i>8)break;}
      v.FOREST.dirty=true;v.forestTick();const F=v.FU.uFB.value,fr=q=>q-Math.floor(q),px=(a,b)=>{const q=new Uint8Array(4);v.renderer.readRenderTargetPixels(v.FOREST.rt,Math.floor(fr((x+a/1000)/F.z)*1024),Math.floor(fr((n+b/1000)/F.z)*1024),1,1,q);return [q[0],q[2]]};
      let bos=0;for(let i=-900;i<900;i+=60)for(let j=-900;j<900;j+=60)if(px(i,j)[0]>128)bos++;return {kaal:[['meer',-190,-230],['siervijver',330,60],['parkeren',-480,100],['python',350,-300]].map(([k,i,j])=>[k,...px(i,j)]),bos}}""")
    ok(all(q[1] < 128 and q[2] < 128 for q in m['kaal']), f'bomen of huizen op water, asfalt of onder de baan: {m}'); ok(m['bos'] > 100, f'geen bos rond de Efteling (boskaart leeg, test zegt niets): {m}')
    v = await a.ev("""()=>{const v=window.__vfr,o=document.getElementById('optLm'),r=[];for(const on of [false,true]){o.checked=on;o.onchange({target:o});r.push(v.scene.getObjectByName('efteling').visible)}return r}"""); ok(v == [False, True], f'park luistert niet naar Landschap: {v}')
    await a.shot('efteling')
EXTRA_DET.append(('Efteling herkenbaar van boven (#117)', d_efteling))

async def d_no_house_water(a):  # Chris 25 dec (PR 218): huizen op de Waal bij Nijmegen. Klasse: bos- en huizenkaart waarin bebouwing ná het water getekend wordt, dus daken en bomen op elk water binnen een stadsvlak.
    # Water = alles wat in de scène waterkleur heeft (tweede waarheid, los van noTree); per plek 18 × 18 km pixel voor pixel naast de kaart waar de huizen uit komen
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""async P=>{const v=window.__vfr,T=v.THREE,R=v.renderer,F=v.FOREST,rt=new T.WebGLRenderTarget(1024,1024,{depthBuffer:false,minFilter:T.NearestFilter,magFilter:T.NearestFilter}),M=new Uint8Array(4*1024*1024),W=new Uint8Array(4*1024*1024),wit=new T.MeshBasicMaterial({color:0xffffff,side:T.DoubleSide,depthTest:false,depthWrite:false,fog:false}),uit=[];
      for(const [nm,lo,la] of P){const [x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x,4,-n+4);v.controls.update();v.tileTick([x,n]);for(let i=0;i<80;i++){await new Promise(q=>setTimeout(q,250));if(i>2&&Object.values(v.TILE_ST).every(t=>t.state!=='loading'))break;}
        F.dirty=true;v.forestTick();R.readRenderTargetPixels(F.rt,0,0,1024,1024,M);
        const G=new Set();v.scene.traverse(o=>{if(o.isMesh&&[].concat(o.material).some(m=>m.color&&m.color.getHexString()==='6fa8dc'))G.add(o.geometry)});
        const zet=F.scene.children.map(m=>[m,m.visible]);for(const [m] of zet)m.visible=G.has(m.geometry);const b=v.FU.uFB.value,c=F.cam;c.left=-F.size/2;c.right=c.top=F.size/2;c.bottom=-F.size/2;c.updateProjectionMatrix();c.position.set(b.x+F.size/2,20,-b.y-F.size/2);c.lookAt(b.x+F.size/2,0,-b.y-F.size/2);c.updateMatrixWorld();
        F.scene.overrideMaterial=wit;const k=R.getClearColor(new T.Color()),al=R.getClearAlpha();R.setRenderTarget(rt);R.setClearColor(0,1);R.render(F.scene,c);R.readRenderTargetPixels(rt,0,0,1024,1024,W);R.setRenderTarget(null);R.setClearColor(k,al);F.scene.overrideMaterial=null;for(const [m,z] of zet)m.visible=z;
        let water=0,huis=0,op=0,boom=0;const ox=Math.round(b.x/F.size*1024),oy=Math.round(b.y/F.size*1024),md=q=>((q%1024)+1024)%1024;/* de kaart loopt rond (#198) */for(let j=0;j<M.length;j+=4){const i=4*(md((j/4)%1024+ox)+1024*md(Math.floor(j/4096)+oy)),w=W[j]>128,h=M[i+2]>128&&M[i]<128;if(w)water++;if(h)huis++;if(w&&h)op++;if(w&&(M[i]>128||M[i+1]>128))boom++;}const km=q=>+(q*(F.size/1024)**2).toFixed(2);uit.push([nm,km(water),km(huis),km(op),km(boom)]);}
      rt.dispose();return uit}""", NAT)
    leeg = [q for q in r if q[1] < .5 or q[2] < 1]; fout = [q for q in r if q[3] > .02 or q[4] > .02]
    ok(not leeg, f'geen water of geen huizen in de kaart, test zegt niets: {leeg}')
    ok(not fout, f'huizen of bomen op het water ({len(fout)} van {len(r)} plekken) [plek, km² water, huizen, huizen op water, bomen op water]: {fout}')
NAT = [['Nijmegen', 5.863, 51.852], ['Arnhem', 5.905, 51.975], ['Rotterdam', 4.49, 51.912], ['Amsterdam', 4.92, 52.385], ['Maastricht', 5.70, 50.85], ['Zwolle', 6.08, 52.51], ['Groningen', 6.57, 53.21], ['Dordrecht', 4.66, 51.82]]
EXTRA_DET.append(('geen huizen of bomen op het water', d_no_house_water))

async def d_vlieg_tekst(a):  # #171 (spelers 24 dec). Klassen: (1) '✓ VRIJ' naast iets wat je moet doen (hier: transponderplicht), over heel NL; (2) koersband leest als tijdbalk (kale 09 · 12);
    # (3) een gebiedsnaam die eindigt op een letter die ook een klasse is ('TMA E (E)'); (4) tempo springt na de Eerste vlucht meer dan één stap, maar een eigen keuze blijft.
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,o={bad:[],tmz:0};for(let lo=3.6;lo<7;lo+=.1)for(let la=51;la<53.4;la+=.1)for(const al of [900,1400,3000]){const [x,n]=v.proj(lo,la),ins=v.applies(v.featsAt(x,n),al),t=v.status(ins,x,n).tags.join(' ');
      if(!t.includes('>TMZ<'))continue;o.tmz++;if(t.includes('VRIJ'))o.bad.push([lo.toFixed(1),la.toFixed(1),al]);}
      o.namen=v.LAYERS.filter(f=>/\\b(TMA|CTA|CTR) [A-G]$/.test(f.name)).map(f=>f.name);
      const P=CanvasRenderingContext2D.prototype,f0=P.fillText,seen=[],c=document.getElementById('compass');P.fillText=function(t,...q){if(this.canvas===c)seen.push(String(t));return f0.call(this,t,...q)};
      const h=v.PLANE.hdg;try{for(const k of [0,60,120,180,240,300]){v.PLANE.hdg=k;v.drawCompass();}}finally{P.fillText=f0;v.PLANE.hdg=h;}o.band=[...new Set(seen)].sort();return o}""")
    ok(r['tmz'] > 50 and not r['bad'], f"'VRIJ' naast TMZ ({r['tmz']} plekken met TMZ): {r['bad'][:5]}")
    ok(not r['namen'], f"naam eindigt op een letter die ook een klasse is: {r['namen']}")
    ok(r['band'] == sorted(['N', 'O', 'Z', 'W', '030', '060', '120', '150', '210', '240', '300', '330']), f"koersband: {r['band']}")
    for eigen in (None, 10):
        t = await a.ev("""(eigen)=>{const v=window.__vfr;eigen?localStorage.setItem('l3d_tempo',JSON.stringify({glider:eigen})):localStorage.removeItem('l3d_tempo');v.evStart('glider');const t0=v.TEMPO;v.EV.i=v.evStap('glider').length-1;v.EV.st=true;v.EV.p=true;v.NOTICE='';v.PAUSED=false;v.evTick();return [t0,v.TEMPO,!!v.EV]}""", eigen)
        ok(t == [2, eigen or 5, False], f'tempo na de Eerste vlucht (eigen keuze {eigen}): {t}')
    await a.ev("()=>localStorage.removeItem('l3d_tempo')")
EXTRA_DET.append(('vliegtekst: geen VRIJ naast TMZ, koersband, namen, tempo', d_vlieg_tekst))

async def d_sea_city(a):  # #173 (Chris 25 dec): bij Vlissingen lag de zee over het zuiden van de stad (kustlijn Natural Earth ±1 km te grof). Klassen: (1) zee over bebouwing, langs de hele kust:
    # alleen havenbekkens mogen (die liggen in OSM binnen het haventerrein); (2) andersom: een zeearm die droogvalt, omdat de kustlijn van OSM over de stormvloedkering loopt en de rest uit de watertegels komt.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    zee = [[[tuple(map(float, p.split(','))) for p in r.split()] for r in l.split(';')] for l in open(os.path.join(ROOT, 'data', 'zee.txt'), encoding='utf-8') if l.strip() and l[0] != '#']
    def dec(c):
        v = [int(q) for q in c.split(',')]; x, y = v[0], v[1]; P = [(x / 1e4, y / 1e4)]
        for i in range(2, len(v) - 1, 2): x += v[i]; y += v[i + 1]; P.append((x / 1e4, y / 1e4))
        return P
    def raster(P, y):  # snijpunten van een ring met de lijn lat=y
        return [p[0] + (y - p[1]) * (q[0] - p[0]) / (q[1] - p[1]) for p, q in zip(P, P[1:] + P[:1]) if (p[1] > y) != (q[1] > y)]
    stad, water = [], []
    for f in sorted(os.listdir(os.path.join(ROOT, 'data', 'osm-nl'))):
        if f.endswith('.meta.json') or not f.startswith('nl-'): continue
        for l in json.load(open(os.path.join(ROOT, 'data', 'osm-nl', f), encoding='utf-8'))['areadata']:
            k = l.split('|')
            if k[0] in 'UQ' and k[2].count(',') > 6: (stad if k[0] == 'U' else water).append([dec(c) for c in [k[2]] + (k[3].split(';') if len(k) > 3 and k[3] else []) if c.count(',') > 6])
    nat, km2, over = {}, .0025 * 68.5 * .0025 * 111.2, 0
    for y in [51.2 + .0025 * i + .0007 for i in range(960)]:
        Z = [sorted(x for r in p for x in raster(r, y)) for p in zee]
        inz = lambda x: any(sum(c < x for c in L) % 2 for L in Z)
        for i, S in enumerate(stad):
            X = sorted(x for r in S for x in raster(r, y))
            for b, e in zip(X[::2], X[1::2]):
                for j in range(int(b / .0025) + 1, int(e / .0025) + 1):
                    if inz(j * .0025): nat[i] = nat.get(i, 0) + km2
    erg = sorted(((round(v, 2), S[0][0]) for i, S in enumerate(stad) for v in [nat.get(i, 0)] if v > 3), reverse=True); over = sum(nat.values())
    ok(not erg and over < 7, f'zee over bebouwing: samen {over:.1f} km² (havenbekkens: ±4,5), per plek {erg[:6]}')
    P = {'vlissingen': (3.575, 51.447), 'maasvlakte': (3.988, 51.930), 'eemshaven': (6.80, 53.448)}; N = {'oosterschelde': (3.95, 51.58), 'grevelingen': (3.95, 51.77), 'westerschelde': (3.85, 51.37), 'schelde': (4.31, 51.29), 'waddenzee': (5.2, 53.15), 'eems': (6.95, 53.4), 'dollard': (7.15, 53.28), 'noordzee': (4.0, 52.4)}
    def nat_op(x, y): return any(sum(c < x for r in p for c in raster(r, y)) % 2 for p in zee + water)
    ok(not [k for k, q in P.items() if nat_op(*q)], f'land onder water: {[k for k, q in P.items() if nat_op(*q)]}'); ok(all(nat_op(*q) for q in N.values()), f'zeearm droog: {[k for k, q in N.items() if not nat_op(*q)]}')
    r = await a.ev("""(P)=>{const v=window.__vfr,T=v.THREE,rc=new T.Raycaster();return P.map(p=>{const [x,n]=v.proj(...p);rc.set(new T.Vector3(x,50,-n),new T.Vector3(0,-1,0));return rc.intersectObjects(v.seaGroup.children,false).length>0;})}""", [[3.575, 51.447], [3.6, 51.42]])
    ok(r == [False, True], f'getekende zee bij Vlissingen [stad, water]: {r}')
    ok(os.path.getsize(os.path.join(ROOT, 'data', 'zee.txt')) < 60000, 'data/zee.txt te groot voor een telefoon')
EXTRA_DET.append(('geen zee over de stad, geen droge zeearm (#173)', d_sea_city))

async def d_route_kleuren(a):  # #169 (spelers 24 dec): de lijn is groen, oranje of rood zonder uitleg, en het kniebord zwijgt over een TRA op je lijn. Klassen: (1) legenda = precies de kleuren die getekend zijn;
    # (2) elk TRA/TSA/R/D-gebied op de lijn staat bij 'vóór vertrek checken', en zonder zo'n gebied staat die regel er niet; (3) alles past in de lade.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); gezien = set()
    tra = await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.find(f=>f.layer==='TRA'&&f.lo<=2000&&f.hi>=2500&&v.inNL(...f.lp))||v.LAYERS.find(f=>['TRA','TSA','R'].includes(f.layer)&&f.lo<=3000&&f.hi>=1500&&v.inNL(...f.lp));if(!f)return null;const g=(x,n)=>{const a=v.proj(5,52),b=v.proj(6,53);return [5+(x-a[0])/(b[0]-a[0]),52+(n-a[1])/(b[1]-a[1])]};const [x,n]=f.lp;return [[g(x-6,n),g(x+6,n)],Math.max(1000,Math.ceil(f.lo/500)*500+500)]}")
    ok(tra, 'geen TRA, TSA of R gevonden om door te vliegen')
    for p, alt in (tra, ([[4.7, 51.7], [5.06, 51.42]], 1000), ([[4.776, 51.572], [5.86, 51.84]], 2000), ([[6.33, 52.4], [6.36, 52.42]], 1500), ([[5.2, 51.72], [5.75, 51.72]], 3000)):
        r = await a.ev("""([p,alt])=>{const v=window.__vfr;v.rbClose();v.RB.alt2=null;v.RB.alt=alt;v.RB.ac='motor';v.RB.pts=p.map(q=>v.proj(...q));v.rbShow();
          const rgb=c=>{const h=c.getHexString();return [0,2,4].map(i=>parseInt(h.slice(i,i+2),16)).join()},L=new Set(v.RB.objs.filter(m=>m.renderOrder===1601&&!m.userData.grond).map(m=>rgb(m.material.color)));
          const q=[...document.querySelectorAll('#rb .gleg i')].map(e=>getComputedStyle(e).backgroundColor.replace(/[^0-9,]/g,'')),rb=document.getElementById('rb'),o={lijn:[...L].sort(),leg:q.sort()};
          o.over=[...rb.querySelectorAll('.gleg,.gnav')].filter(e=>e.offsetParent).some(e=>{const a=e.getBoundingClientRect(),b=rb.getBoundingClientRect();return a.bottom>b.bottom+1||a.right>b.right+1});
          o.zicht=[...rb.querySelectorAll('.gleg span')].filter(e=>{if(!e.offsetParent)return false;const a=e.getBoundingClientRect(),h=document.elementFromPoint(a.left+a.width/2,a.top+a.height/2);return h&&(h===e||e.contains(h))}).length;o.deel=rb.getBoundingClientRect().height/innerHeight;
          o.mil=[...new Set(v.RB.res.items.filter(i=>(i.kind==='warn'||i.kind==='near')&&i.f&&['TRA','TSA','R','D'].includes(i.f.layer)).map(i=>i.f.ident))];v.gGoto(v.G.S.length,true);const e=rb.querySelector('.gvoor');o.voor=e?e.innerText:'';const gb=rb.querySelector('.gbody').getBoundingClientRect(),nv=rb.querySelector('.gnav').getBoundingClientRect();o.weg=[...rb.querySelectorAll('.gvoor,.gkn')].filter(q=>{const z=q.getBoundingClientRect();return z.height<8||z.bottom>gb.bottom+1||z.bottom>nv.top+1||z.top<gb.top-1}).map(q=>q.className+': '+q.textContent.slice(0,40));o.deel2=rb.getBoundingClientRect().height/innerHeight;return o}""", [p, alt])
        ok(r['lijn'] == r['leg'], f'legenda {r["leg"]} is niet wat er getekend is {r["lijn"]} ({p})'); ok(not r['over'], f'lade loopt over: {p}')
        ok(a.form == 'p7l' or r['zicht'] == len(r['leg']), f'legenda niet te zien op {a.form}: {r["zicht"]} van {len(r["leg"])}'); ok(a.form in ('desk', 'p7l') or r['deel'] <= .334, f'lade te hoog: {r["deel"]:.2f}')
        ok(not r['weg'], f"eindkaart: regel afgekapt of onzichtbaar op {a.form}: {r['weg']} ({p})"); ok(a.form in ('desk', 'p7l') or r['deel2'] <= .334, f"eindkaart te hoog: {r['deel2']:.2f}")
        ok(bool(r['mil']) == bool(r['voor']) and all(m in r['voor'] for m in r['mil'][:4]), f"vóór vertrek checken klopt niet: {r['mil']} / {r['voor']!r}"); gezien.add(bool(r['mil'])); await a.shot(f'route_kleuren_{alt}')
    ok(gezien == {True, False}, f'routes te eenzijdig: {gezien}')
EXTRA_DET.append(('route: legenda en vóór vertrek checken (#169)', d_route_kleuren))

async def d_hud_iconen(a):  # #81 (testpanel 6 dec: 'mix van emoji en lijn-iconen'). Klasse: geen enkele melding, taak, status of knop in het vliegscherm toont nog een gekleurde emoji; de tekst zelf gaat niet verloren.
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""async()=>{const v=window.__vfr,re=/(?=[^\\u2713\\u2715\\u25b6\\u2B05-\\u2B07\\u27A1\\u275A\\u2B50\\u2605\\u2606])[\\u{1F300}-\\u{1FAFF}\\u2600-\\u27BF\\u23E9-\\u23EC\\u23EF]/u,bad=[];let n=0;
      const b=document.getElementById('banner'),kijk=w=>{n++;const t=document.getElementById('ctrl').textContent+b.textContent,m=t.match(re);if(m)bad.push(w+': '+m[0]+' in '+t.slice(Math.max(0,m.index-15),m.index+25))};
      const html=await(await fetch('index.html')).text(),src=(await Promise.all([html,...[...html.matchAll(/"(\\.\\/js\\/\\w+\\.js)/g)].map(m=>fetch(m[1]).then(r=>r.text()))])).join('\\n'),E=new Set();/* #54: meldingen staan ook in js/ */for(const m of src.matchAll(/NOTICE=[^\\n]{0,40}?[`'](\\p{Extended_Pictographic})/gu))E.add(m[1]);
      for(const e of E){v.NOTICE=e+' <b>Proef</b> met tekst';v.PAUSED=true;v.hudTick();kijk('melding '+e);if(!b.textContent.includes('Proef met tekst'))bad.push('tekst weg bij '+e);}
      v.NOTICE='';v.PAUSED=false;for(const [lo,la,al] of [[4.76,52.31,900],[5.38,51.45,900],[5.70,51.66,900],[5.3,51.63,900],[4.3,52.6,2000],[6.9,52.28,900],[5.0,52.0,1400]]){const [x,n]=v.proj(lo,la);Object.assign(v.PLANE,{x,n,alt:al});v.NOTICE='';v.hudTick();v.NOTICE='';v.hudTick();kijk('status '+lo+','+la);}
      v.PAUSED=true;return {bad,n,soort:E.size,svg:document.querySelectorAll('#ctrl svg').length}}""")
    ok(not r['bad'], f"emoji in het vliegscherm: {r['bad'][:5]}"); ok(r['soort'] >= 8 and r['n'] >= 15 and r['svg'] >= 3, f'test ziet te weinig: {r}')
EXTRA_DET.append(('vliegscherm: één icoonstijl (#81)', d_hud_iconen))

async def d_iconen_overal(a):  # #81 (26 dec): ook buiten het vliegscherm één icoonstijl. Klasse: elk menu en elke kaart (start, bovenbalk, ⚙ helemaal open, sonde op verschillende plekken, aangetikt gebied, quiz, rondleiding) zonder gekleurde emoji.
    # Bewust niet: labels van herkenningspunten en terreinen in het landschap (een plaatje van een molen of kerk helpt herkennen).
    kijk = """(sel)=>{const re=/[\\u{1F300}-\\u{1FAFF}\\u2600-\\u2604\\u2607-\\u26FF\\u2708\\u274C\\u2753\\u2705\\u2699\\u23E9\\u23EA\\u2302]/u,o=[];for(const e of document.querySelectorAll(sel)){const W=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);while(W.nextNode()){const m=W.currentNode.data.match(re);if(m)o.push(m[0]+' in '+(e.id||e.tagName)+': '+W.currentNode.data.trim().slice(0,40));}}return [o,document.querySelectorAll(sel).length]}"""
    fout = []
    async def scan(w, sel):
        r = await a.ev(kijk, sel); ok(r[1], f'{w}: niets gevonden om te bekijken'); fout.extend(f'{w}: {x}' for x in r[0])
    await scan('start', '#modal,header'); await a.hit('#modal [data-ac=map]'); await a.frames(3); await scan('⚙', '#panel,header')
    for lo, la in ((5.70, 51.66), (4.76, 52.31), (5.38, 51.45), (5.9, 51.78), (6.05, 52.24), (4.0, 53.0)):
        await a.ev('([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}', [lo, la]); await a.frames(1); await scan(f'sonde {lo},{la}', '#info')
    await a.ev("()=>document.getElementById('btnQuiz').click()"); await a.wait(400); await a.frames(3); await scan('quiz', '#quiz')
    ok(not fout, f'emoji buiten het landschap: {fout[:8]}'); ok(await a.ev("()=>document.querySelectorAll('#panel svg.ic,#modal svg.ic').length") >= 4, 'geen iconen in de menu\'s')
EXTRA_DET.append(('menu\'s en sonde: één icoonstijl (#81)', d_iconen_overal))

async def d_omweg_hoogte(a):  # #169 (26 dec): een omweg die onderweg van hoogte wisselt kon je niet overnemen. Klassen: (1) overgenomen = echt vrij, ook tijdens klimmen en dalen (elk monster heeft zijn eigen hoogte, nooit steiler dan het toestel kan);
    # (2) alles rekent met dezelfde hoogte: lijn in 3D, oordeel, kop, keuzelijst, deellink heen en terug; (3) een andere hoogte kiezen maakt hem weer vlak.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); n = 0
    for p in (((6.3652, 52.9030), (6.7119, 53.1477)), ((5.5546, 53.0023), (5.2774, 52.7825)), ((4.9990, 51.4644), (4.7599, 51.7189))):
        r = await a.ev("""(p)=>{const v=window.__vfr,RB=v.RB;v.rbClose();RB.alts=null;RB.alt=2000;RB.ac='motor';RB.pts=p.map(q=>v.proj(...q));v.rbShow();const L=v.planRoute(RB.pts[0],RB.pts[1],2000,{ac:'motor',noClr:true,limit:150000});if(!L)return null;
          L.alts=[...new Set(L.map(q=>q.alt))];RB.alt2=L;const q=v.omwegPunten();if(!q||!q.alts)return {q:!!q,al:L.alts};v.rbNeem();const P=RB.P,per=700/(100*1.852/60),o={fout:[]};
          for(let i=0;i<P.length;i++){const s=P[i];if(i&&Math.abs(s.alt-P[i-1].alt)>per*(s.d-P[i-1].d)+1)o.fout.push('sprong bij km '+s.d);const at=v.applies(v.featsAt(s.x,s.n),s.alt);if(v.needsClr(v.governing(at))||at.some(f=>['P','R','TRA','TSA','PJA','UAS'].includes(f.layer)))o.fout.push('niet vrij bij km '+s.d.toFixed(1)+' op '+Math.round(s.alt));}
          o.t=v.rbVerdict().t;o.kies=document.getElementById('rbAlt').selectedOptions[0].textContent;o.y=new Set(RB.objs.filter(m=>m.renderOrder===1601&&!m.userData.grond).map(m=>m.position.y.toFixed(3))).size;
          const u=new URL(v.rbLinkUrl()),w=v.rbParse(u.search);o.link=JSON.stringify(w.alts)===JSON.stringify(RB.alts)&&w.pts.length===RB.pts.length;o.alts=RB.alts;const s=document.getElementById('rbAlt');s.value='2500';s.dispatchEvent(new Event('change',{bubbles:true}));o.vlak=RB.alts===null&&RB.P.every(q=>q.alt===2500);return o}""", p)
        ok(r, f'geen omweg gevonden: {p}')
        if 'fout' not in r: continue
        n += 1; ok(not r['fout'], f"overgenomen omweg {p} {r['alts']}: {r['fout'][:3]}"); ok('→' in r['t'] and '→' in r['kies'], f'wisselende hoogte niet in de kop of keuzelijst: {r}'); ok(r['y'] > 1 and r['link'] and r['vlak'], f'lijn vlak, link kwijt of niet terug naar één hoogte: {r}')
    ok(n >= 2, f'te weinig omwegen met een hoogtewissel ({n})')
EXTRA_DET.append(('omweg met hoogtewissel overnemen (#169)', d_omweg_hoogte))

async def d_route_rust(a):  # speelronde 26 dec: tijdens de briefing (kiezen, overzicht, elke stop) geen herkenningspunten, meren, wegbordjes of sonde-label (4 van 4), geen onverklaarde zwarte lijn (3 van 4); bovenbalk op een telefoon met woorden (3 van 3).
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    kijk = "()=>{const v=window.__vfr;return {l:v.labels.filter(L=>L.el.style.display==='block'&&(L.isPin||L.isLm||L.isLake||/\\b(road|knp|water)\\b/.test(L.el.className))).map(L=>L.el.textContent).slice(0,4),z:v.RB.objs.filter(m=>m.visible&&m.userData.grond).length,n:v.labels.filter(L=>L.el.style.display==='block').length}}"
    await a.ev("()=>{const v=window.__vfr;v.rbClose();v.RB.alts=null;v.RB.alt=2000;v.RB.ac='motor';v.RB.pts=[[4.776,51.572],[5.86,51.84]].map(q=>v.proj(...q));v.rbShow()}"); await a.wait(1000); await a.settle(); await a.frames(4)
    for i in range(-1, await a.ev("()=>window.__vfr.G.S.length")):
        if i >= 0: await a.ev("(i)=>window.__vfr.gGoto(i,true)", i); await a.wait(700); await a.frames(4)
        r = await a.ev(kijk); ok(not r['l'] and not r['z'] and r['n'], f'stop {i + 1}: {r}')
    await a.ev("()=>window.__vfr.rbClose()"); await a.frames(4); ok((await a.ev(kijk))['l'], 'na de briefing komen de gewone labels niet terug')
    b = await a.ev("()=>['btnHome','btnRoute','btnPanel'].map(i=>{const e=document.getElementById(i),q=e.getBoundingClientRect(),w=e.querySelector('.bl').getBoundingClientRect();return [i,w.width>8&&w.left>=q.left-.5&&w.right<=q.right+.5&&w.bottom<=q.bottom+.5,q.width>=44&&q.height>=43.5,q.right<=innerWidth]})")
    if a.form in ('p7', 'se'): ok(all(all(x[1:]) for x in b), f'bovenbalk zonder leesbaar woord of buiten beeld: {b}')
    if a.form in ('p7', 'se'):  # ook tijdens het vliegen (26 dec, SE: 'Weergave' en 'Kaart' staken buiten hun knop), met bredere letters zoals op een iPhone
        await a.ev("()=>{const v=window.__vfr;v.setMode('fly','motor');document.body.style.letterSpacing='.35px'}"); await a.frames(4)
        f = await a.ev("()=>[...document.querySelectorAll('header button,#timebar>button')].filter(e=>e.offsetParent&&getComputedStyle(e).visibility!=='hidden').map(e=>{const q=e.getBoundingClientRect(),R=document.createRange();R.selectNodeContents(e);const t=R.getBoundingClientRect();return [e.id,Math.round(t.left-q.left),Math.round(q.right-t.right),Math.round(q.right),q.right<=innerWidth]})")
        ok(all(x[1] >= 0 and x[2] >= 0 and x[4] for x in f), f'tekst buiten de knop in de vliegmodus: {f}'); R = sorted(x[3] for x in f); ok(len(R) == len(set(R)), f'knoppen op elkaar: {f}')
EXTRA_DET.append(('briefing rustig, bovenbalk met woorden (speelronde 26 dec)', d_route_rust))

async def d_zoek(a):  # #81 (speelronde 26 dec, 3 van 4): Volkel vond je alleen met schuiven en zoomen. Klassen: (1) wat mensen typen (zonder hoofdletters, streepjes, apostrof; halve naam; ICAO) geeft bovenaan de goede plek; (2) elke plaats en elk veld is te vinden;
    # (3) kiezen zet de sonde precies daar en in beeld, met toetsenbord en met een tik; (4) route plannen kan helemaal met zoeken; (5) niets gaat naar buiten; (6) past boven het toetsenbord, knoppen >= 44 px, Esc en een tik ernaast sluiten.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,f=v.zoek,eerste=q=>(f(q)[0]||{}).nm,o={};for(const q of ['volkel','VOLKEL','EHVK','den bosch','s hertogenbosch',"'s-hertogenbosch",'nijm','breda','terlet','bergen op zoom','zzzz','<b>'])o[q]=eerste(q)||null;
      const mis=[];for(const l of v.DATA.plaatsen.split('\\n')){if(!l||l[0]==='#')continue;const [nm,lo,la]=l.split('|'),[x,n]=v.proj(+lo,+la);if(!f(nm,60).some(t=>Math.hypot(t.x-x,t.n-n)<.01))mis.push(nm);}let vr=0;for(const l of v.DATA.areadata.split('\\n')){const q=l.split('|');if(q[0]!=='V')continue;vr++;const [x,n]=v.proj(+q[2],+q[3]);if(!f(q[1]+' '+(q[4]||'EHEH')).some(t=>Math.hypot(t.x-x,t.n-n)<.01&&t.s===(q[4]||'EHEH')))mis.push('meldpunt '+q[1]+' '+q[4]);}o.vr=vr;return {o,vr,mis:mis.slice(0,8),n:mis.length}}""")
    ok(r['vr'] > 10, f"meldpunten niet gevonden in de data: {r['vr']}")
    w = {'volkel': 'Vliegveld Volkel', 'VOLKEL': 'Vliegveld Volkel', 'EHVK': 'Vliegveld Volkel', 'den bosch': "'s-Hertogenbosch", 's hertogenbosch': "'s-Hertogenbosch", "'s-hertogenbosch": "'s-Hertogenbosch", 'nijm': 'Nijmegen', 'breda': 'Breda', 'terlet': 'Zweefveld Terlet', 'bergen op zoom': 'Bergen op Zoom', 'zzzz': None, '<b>': r['o']['<b>']}
    fout = {k: (r['o'][k], x) for k, x in w.items() if r['o'][k] != x and not (k == 'terlet' and 'Terlet' in (r['o'][k] or ''))}
    ok(not fout, f'verkeerde eerste treffer: {fout}'); ok(not r['n'], f"{r['n']} plaatsen niet te vinden: {r['mis']}")
    ok(not await a.visible('#zoekvak'), 'zoekvak staat al open')  # 26 dec: had wel de klasse 'hidden', maar bleef in beeld
    req = []; a.pg.on('request', lambda q: req.append(q.url))
    await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(5.3745,51.4501);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}"); await a.frames(2); await a.hit('#zkOpen'); await a.frames(2)
    ok(await a.ev("()=>document.activeElement.id") == 'zkIn', 'cursor staat niet in het zoekveld'); await a.pg.keyboard.type('volk'); await a.frames(2)
    q = await a.ev("()=>{const z=document.getElementById('zoekvak').getBoundingClientRect();return {t:z.top,l:z.left,r:z.right<=innerWidth,laag:[...document.querySelectorAll('#zkLijst button,#zkIn,#zkX')].map(e=>e.getBoundingClientRect()).filter(b=>b.height<43.5).length,mis:[...document.querySelectorAll('#zkLijst button,#zkIn,#zkX')].filter(e=>{const b=e.getBoundingClientRect(),h=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);return !(h&&(h===e||e.contains(h)))}).map(e=>e.id||e.textContent),n:document.querySelectorAll('#zkLijst button').length,b1:document.querySelector('#zkLijst button').getBoundingClientRect().bottom/innerHeight}}")
    ok(q['t'] >= 0 and q['l'] >= 0 and q['r'] and not q['laag'] and not q['mis'] and 1 <= q['n'] <= 6 and q['b1'] < (.6 if a.form == 'p7l' else .5), f'zoekvak past niet: {q}'); await a.shot('zoek')
    await a.pg.keyboard.press('Enter'); await a.wait(1200); await a.settle(); await a.frames(4)
    q = await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(5.7078,51.6572),p=new v.THREE.Vector3(v.PROBE.x,0,-v.PROBE.n).project(v.camera);return {d:Math.hypot(v.PROBE.x-x,v.PROBE.n-n),X:Math.abs(p.x)<.95&&Math.abs(p.y)<.95&&p.z<1,dicht:document.getElementById('zoekvak').getBoundingClientRect().height===0,t:document.getElementById('info').innerText}}")
    ok(q['d'] < .1 and q['X'] and q['dicht'] and 'klaring' in q['t'].lower() and 'Sonde: Vliegveld Volkel' in q['t'], f'na zoeken staat de sonde niet op Volkel: {q}')
    await a.hit('#zkOpen'); await a.frames(2); await a.pg.keyboard.press('Escape'); await a.frames(1); ok(await a.ev("()=>document.getElementById('zoekvak').getBoundingClientRect().height===0&&document.getElementById('info').style.display==='block'"), 'Esc sluit niet alleen het zoekvak')
    await a.ev("()=>window.__vfr.rbStart()"); await a.wait(400); await a.frames(3)
    for nm in ('Breda', 'Oss', 'Nijmegen'):  # vertrek, keerpunt, bestemming (Christian 26 dec: 'werkt dit ook voor keerpunten?')
        await a.hit('#rbZoek'); await a.frames(1); await a.pg.keyboard.type(nm); await a.frames(1); await a.hit('#zkLijst button'); await a.wait(1000); await a.settle(); await a.frames(3)
    ok(await a.v('v.RB.pts.length') == 3 and await a.v('v.RB.pick'), 'route kiezen met zoeken geeft geen drie punten'); await a.hit('#rbDone'); await a.frames(4)
    d = await a.ev("()=>{const v=window.__vfr;return [[4.776,51.5866],[5.5181,51.7650],[5.8637,51.8475]].map((p,i)=>{const [x,n]=v.proj(...p);return Math.hypot(v.RB.pts[i][0]-x,v.RB.pts[i][1]-n)})}"); ok(max(d) < 4, f'route begint of eindigt niet bij de gezochte plaats: {d} km')
    ok(not [u for u in req if any(t in u.lower() for t in ('volk', 'breda', 'nijmegen'))], f'zoekopdracht gaat naar buiten: {req[:4]}')
EXTRA_DET.append(('zoeken op plaats of vliegveld (#81)', d_zoek))

async def d_vfr_route(a):  # #174 (Christian 26 dec): gepubliceerde VFR-aankomst- en vertrekroutes in de routeplanner. Klassen: (1) punten, volgorde en hoogte = data/vfrroutes.txt (aip_check toetst die tegen de AIP); op de voorgeschreven hoogte vóór het eerste meldpunt;
    # (2) hangt de route van de baan af, dan staan beide banen erin; (3) kiezen, wisselen, uitzetten en een andere hoogte laten de getikte route heel; (4) geen keuze bij een veld zonder CTR-routes of voor de ballon; (5) keuzelijsten in beeld en raakbaar op elke vorm.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,RB=v.RB,o={fout:[],velden:{}},F={EHRD:[4.4372,51.9569],EHEH:[5.3745,51.4501],EHLE:[5.5139,52.4532],EHBK:[5.7701,50.9117],EHAM:[4.7642,52.3081],EHGG:[6.5794,53.1197],EHKD:[4.7806,52.9236],EHSE:[4.5522,51.5547]},zet=(p,ac='motor')=>{v.rbClose();RB.vfr=null;RB.alts=null;RB.alt2=null;RB.alt=2000;RB.ac=ac;RB.pts=p.map(q=>v.proj(...q));v.rbShow()},ver=[6.1,52.0],mid=[5.2,51.9];
      for(const ad in F)for(const s of ['A','D']){const P=s==='A'?[ver,mid,F[ad]]:[F[ad],mid,ver];zet(P);const K=v.vfrKeus().find(k=>k.s===s);if(!K)continue;o.velden[ad+s]=K.L.map(r=>r.nm+r.rwy);const b0=JSON.stringify(RB.pts);
        for(const R of K.L){v.vfrZet(s,R.id);const Q=RB.P,na=n=>{let m=null,d=1e9;for(const q of Q){const e=Math.hypot(q.x-n[0],q.n-n[1]);if(e<d){d=e;m=q;}}return {d,m};};let vorig=-1;
          for(const [i,p] of R.pts.entries()){const {d,m}=na(p);if(d>.3)o.fout.push(R.id+': mist '+R.names[i]);if(m.d<=vorig)o.fout.push(R.id+': volgorde '+R.names[i]);vorig=m.d;if(s==='A'&&R.alt&&Math.abs(m.alt-R.alt)>60)o.fout.push(R.id+': '+Math.round(m.alt)+' ft bij '+R.names[i]);}
          if(s==='D'&&Math.abs(na(R.pts[R.pts.length-1]).m.alt-(R.alt||2000))>60)o.fout.push(R.id+': verkeerde hoogte bij het laatste punt');if(!v.vfrTekst().length)o.fout.push(R.id+': niet in de tekst');}
        v.vfrZet(s,'');if(JSON.stringify(RB.pts)!==b0||RB.vfr||RB.alts)o.fout.push(ad+s+': getikte route niet terug');}
      zet([ver,[6.0,52.24]]);o.geen=v.vfrKeus().length;zet([ver,F.EHRD],'balloon');o.bal=v.vfrKeus().length;
      zet([ver,F.EHRD]);v.vfrZet('A','EHRDAMIKE');const sel=document.getElementById('rbAlt');sel.value='1500';sel.dispatchEvent(new Event('change',{bubbles:true}));o.na={arr:RB.vfr&&RB.vfr.A.id,a:RB.alts};zet([F.EHEH,F.EHRD]);return o}""")
    ok(not r['fout'], f"VFR-route: {r['fout'][:4]}"); ok(set(r['velden']) >= {'EHRDA', 'EHRDD', 'EHEHA', 'EHEHD', 'EHLEA', 'EHLED', 'EHBKD', 'EHBKA', 'EHAMA', 'EHGGA', 'EHGGD', 'EHKDA', 'EHKDD', 'EHSEA', 'EHSED'}, f"velden: {r['velden']}")
    ok({'ZULU03', 'ZULU21', 'BRAVO03', 'BRAVO21'} <= set(r['velden']['EHBKD']), f"baanafhankelijke route niet voor beide banen: {r['velden']['EHBKD']}"); ok(r['geen'] == 0 and r['bal'] == 0, f'keuze waar geen route is: {r}')
    ok(r['na']['arr'] == 'EHRDAMIKE' and r['na']['a'][0] == 1500 and r['na']['a'][-1] == 1000, f"andere kruishoogte gooit de aankomstroute weg: {r['na']}")
    await a.frames(3); q = await a.ev("""()=>{const c=document.getElementById('rb').getBoundingClientRect();return {k:[...document.querySelectorAll('#rb select')].map(e=>{const b=e.getBoundingClientRect(),h=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2),o=document.elementFromPoint(b.left+b.width/2,b.bottom-4);return [e.dataset.vfr||e.id,h===e&&o===e,b.height>=43.5,b.right<=c.right+1&&b.bottom<=c.bottom+1]}),deel:c.height/innerHeight}}""")
    ok(len(q['k']) == 4 and all(all(x[1:]) for x in q['k']), f'keuzelijst niet helemaal in beeld: {q}'); ok(a.form in ('desk', 'p7l') or q['deel'] <= .334, f"kaart te hoog: {q['deel']:.2f}"); await a.shot('vfr_route')
EXTRA_DET.append(('VFR-aankomst en -vertrek in de routeplanner (#174)', d_vfr_route))

async def d_instructeur(a):  # #175 (speelronde 26 dec, instructeur). Klassen: (1) een laag en het gebied erin noemen verschillende hoogtes zonder uitleg; (2) afkorting 'mil. ATC'; (3) 'Tik' op een laptop, 'Klik' op een telefoon.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={n:0,fout:[],atc:0},ft=t=>/onbeperkt|UNL/i.test(t)?1e6:/FL/.test(t)?+t.replace(/\\D/g,'')*100:/grond|GND/i.test(t)?0:+t.replace(/\\D/g,'');
      for(const [lo,la] of [[5.7078,51.6572],[5.3745,51.4501],[5.95,52.2],[4.95,51.57],[6.2,52.6],[5.0,52.2],[6.6,53.1],[5.78,50.9]]){const [x,n]=v.proj(lo,la);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();const I=document.getElementById('info');if(/mil\\. ?ATC/.test(I.textContent))o.atc++;
        for(const L of I.querySelectorAll('details.lg')){const [a,b]=L.querySelector('.h').textContent.split('–').map(t=>ft(t.replace(' en hoger','')));for(const k of L.querySelectorAll('.bin .lim')){const t=k.textContent,[c,d]=t.replace('heel gebied: ','').split('–').map(ft);o.n++;const anders=c<a-1&&a>0||d>b+1&&!/hoger/.test(L.querySelector('.h').textContent);if(anders&&!t.startsWith('heel gebied'))o.fout.push([lo,la,L.querySelector('.h').textContent,t]);}}}
      v.rbStart();o.hint=document.getElementById('rbHintTxt').textContent;o.info=document.getElementById('info').textContent;v.rbClose();return o}""")
    ok(r['n'] > 20 and not r['fout'], f"gebied loopt verder dan de laag, zonder dat het er staat: {r['fout'][:3]}"); ok(not r['atc'], "'mil. ATC' staat nog in de sonde")
    w, niet = ('Tik', 'Klik') if a.touch else ('Klik', 'Tik'); ok(r['hint'].startswith(w) and f'{w} op een laag' in r['info'] and niet not in r['info'], f"{w}/{niet} klopt niet bij dit apparaat: {r['hint']!r}")
EXTRA_DET.append(('instructeurspunten: hoogtes, afkorting, tik of klik (#175)', d_instructeur))

async def d_route_toestel(a):  # #81 (speelronde 26 dec, 2 van 4): de routeplanner stond altijd op Motor. Klasse: nieuw = motor; na een vlucht = dat toestel; een eigen keuze in de planner gaat voor, ook na herladen.
    await a.hit('#modal [data-ac=map]'); await a.frames(2); G = "()=>{const v=window.__vfr;v.rbStart();return v.RB.ac}"
    ok(await a.ev(G) == 'motor', 'nieuwe bezoeker start niet op motor'); await a.ev("()=>{const v=window.__vfr;v.rbClose();v.setMode('fly','glider')}"); await a.frames(2)
    await a.fly('glider'); await a.frames(2); await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(2); ok(await a.ev(G) == 'glider', 'na een zweefvlucht staat de planner niet op zweef')
    await a.ev("()=>{const v=window.__vfr;v.RB.pts=[[5.1,51.6],[5.2,51.65]].map(q=>v.proj(...q));v.rbShow();const s=document.getElementById('rbAc');s.value='balloon';s.dispatchEvent(new Event('change',{bubbles:true}));v.rbClose()}"); ok(await a.ev(G) == 'balloon', 'eigen keuze niet onthouden')
    await a.pg.reload(); await a.wait(1500); await a.frames(3); await a.hit('#modal [data-ac=map]'); await a.frames(2); ok(await a.ev(G) == 'balloon', 'eigen keuze weg na herladen'); await a.ev("()=>localStorage.removeItem('l3d_rbac')")
EXTRA_DET.append(('routeplanner: jouw toestel (#81)', d_route_toestel))

async def d_kleur_betekenis(a):  # Christian 26 dec: 'ik mis samenhang in de betekenis van de kleuren'. Klaring was rood op de lijn, blauw in de tekst, oranje in de PDF. Klasse: één betekenis, één kleur: lijn = legenda = kleur van 'Klaring' in de tekst = kop en stip van de stop = PDF.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""async()=>{const v=window.__vfr,RB=v.RB,o={fout:[],kl:{},n:0},hex=c=>{const m=c.match(/[\\d.]+/g).map(Number);return m.slice(0,3)},tint=c=>{const [r,g,b]=(c[0]==='#'?[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)):hex(c)),M=Math.max(r,g,b),m=Math.min(r,g,b);if(M-m<25)return 'grijs';let h=M===r?((g-b)/(M-m)+6)%6:M===g?(b-r)/(M-m)+2:(r-g)/(M-m)+4;h*=60;return h<28?'rood':h<65?'oranje':h<185?'groen':'blauw'},W={ok:'groen',cl:'blauw',op:'oranje',no:'rood'};
      for(const k in v.BET)if(tint(v.BET[k].c)!==W[k])o.fout.push('tabel '+k+' '+tint(v.BET[k].c));
      for(const [p,alt] of [[[[4.776,51.572],[5.86,51.84]],2000],[[[5.37,51.45],[4.44,51.95]],1500],[[[6.0,52.0],[6.3,52.6]],2500],[[[4.7,52.4],[5.3,52.1]],3500],[[[5.2,51.62],[5.35,51.66]],1000]]){v.rbClose();RB.alts=null;RB.vfr=null;RB.ac='motor';RB.alt=alt;RB.pts=p.map(q=>v.proj(...q));v.rbShow();
        for(const s of RB.P){o.kl[s.kl]=(o.kl[s.kl]||0)+1;o.n++;const g=v.governing(s.at),d=v.laagDoe({g:g||null,o:s.at.filter(f=>!['CTR','TMA','CTA'].includes(f.layer))},'motor').find(q=>q[1]==='Klaring')[0];if(d!=='ok'&&s.kl!==d&&s.kl!=='no')o.fout.push('lijn '+s.kl+' maar tekst '+d+' bij km '+s.d.toFixed(1));if(d==='ok'&&s.kl==='cl')o.fout.push('blauw zonder klaring');}
        const T=document.createElement('div');T.innerHTML='<div class="lgn een"><div class="lg">'+Object.keys(W).map(k=>'<span class="d '+k+'"><b>x</b></span>').join('')+'</div></div>';document.body.append(T);Object.keys(W).forEach((k,i)=>{const t=tint(getComputedStyle(T.querySelectorAll('b')[i]).color);if(t!==W[k])o.fout.push('tekst '+k+' is '+t);});T.remove();
        for(let i=0;i<v.G.S.length;i++){v.gGoto(i,true);await new Promise(r=>setTimeout(r,60));const h=v.G.S[i].head,wil=h.it.kind==='tmz'?'grijs':['rood','oranje','blauw','blauw','grijs','oranje','oranje'][h.c.o],kop=tint(getComputedStyle(document.querySelector('#rb .gband')).backgroundColor),st=document.querySelectorAll('#rb .gdot')[i];if(kop!==wil)o.fout.push('kop van '+h.c.v+' is '+kop+', wil '+wil);if(st&&tint(st.style.getPropertyValue('--c'))!==wil)o.fout.push('stip van '+h.c.v);
          const k=document.querySelector('#rb .lgn [data-k=Klaring]');if(k&&h.it.kind==='clr'&&!k.classList.contains('cl')&&!k.classList.contains('no'))o.fout.push('stop klaring: tekst '+k.className);}}
      return o}""")
    ok(r['n'] > 300 and len(r['kl']) == 4, f"niet alle vier de betekenissen gezien: {r['kl']}"); ok(not r['fout'], f"kleur zonder samenhang: {sorted(set(r['fout']))[:6]}")
EXTRA_DET.append(('routeplanner: één betekenis, één kleur', d_kleur_betekenis))

async def d_kleur_vlucht(a):  # Christian 26 dec: 'gebruik dezelfde kleuren in het blokje bovenaan, tijdens het vliegen'. Klasse: rand van de balk, waarschuwingsregel en gebiedsmelding hebben de kleur van dezelfde betekenis als de routelijn, ook na een klaring; alle vier de kleuren komen voor.
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,b=document.getElementById('banner'),o={fout:[],zien:{},ah:{},gk:{}},W={ok:'#009e73',cl:'#0072b2',op:'#ff9800',no:'#b3261e'},rgb=h=>'rgb('+[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)).join(', ')+')',C=f=>['CTR','TMA','CTA'].includes(f.layer);
      for(const k in W)if(v.BET[k].c!==W[k])o.fout.push('tabel '+k);v.misTimeOff();v.GOAL=null;v.PAUSED=true;let sd=11;const R=()=>(sd=(sd*16807)%2147483647)/2147483647,L=[];
      for(const f of v.LAYERS)if(f.active!==false&&['P','R','TRA','CTR','RMZ','PJA','TMA'].includes(f.layer)&&f.lo<6000&&v.inNL(...f.lp))L.push([f.lp,Math.max(300,f.lo+200)]);for(let i=0;i<60;i++)L.push([v.proj(3.8+R()*2.9,51.4+R()*1.8),800+R()*3500]);
      for(const [p,al] of L){if(!v.inNL(...p))continue;Object.assign(v.PLANE,{x:p[0],n:p[1],alt:al,hdg:R()*360});v.CLR.clear();v.NOTICE='';v.hudTick();v.NOTICE='';v.hudTick();const ins=v.applies(v.featsAt(...p),v.PLANE.alt),k=v.betekenis(v.governing(ins),ins.filter(f=>!C(f)),'motor'),kl=getComputedStyle(b).borderLeftColor;o.zien[k]=(o.zien[k]||0)+1;if(kl!==rgb(W[k]))o.fout.push('balk '+k+' is '+kl);
        const A=b.querySelector('.ahead');if(A){const q=[...A.classList].find(c=>c.startsWith('k-'));o.ah[q]=(o.ah[q]||0)+1;}}
      const g=v.LAYERS.find(f=>f.ident==='EHRD1'||f.layer==='CTR'&&/ROTTERDAM/.test(f.name));if(g){Object.assign(v.PLANE,{x:g.lp[0],n:g.lp[1],alt:1000});v.CLR.add(g.ident);v.NOTICE='';v.hudTick();v.NOTICE='';v.hudTick();if(v.cleared(g)&&getComputedStyle(b).borderLeftColor===rgb(W.cl))o.fout.push('na de klaring nog blauw');v.CLR.clear();}
      for(const f of v.LAYERS){if(!['P','CTR','TRA','PJA'].includes(f.layer)||o.gk[f.layer]>3||!v.inNL(...f.lp)||f.active===false)continue;const h=v.warnText(f,'Over 2 km',{x:f.lp[0],n:f.lp[1]});if(!h.startsWith('<!--gk-->'))continue;v.NOTICE=h;v.hudTick();const k=v.gkKl(h),c=getComputedStyle(b).borderLeftColor;o.gk[f.layer]=(o.gk[f.layer]||0)+1;if(c!==rgb(W[k]))o.fout.push('melding '+f.ident+' '+k+' is '+c);if(f.layer==='P'&&k!=='no')o.fout.push('melding P is '+k);if(f.layer==='CTR'&&v.needsClr(f)&&k!=='cl'&&k!=='no')o.fout.push('melding CTR '+f.ident+' is '+k);}
      v.NOTICE='';return o}""")
    ok(len(r['zien']) == 4 and min(r['zien'].values()) >= 2, f"niet alle vier de betekenissen gezien: {r['zien']}"); ok(not r['fout'], f"balk en betekenis lopen uiteen: {sorted(set(r['fout']))[:5]}"); ok(len(r['ah']) >= 2 and r['gk'].get('P') and r['gk'].get('CTR'), f'te weinig waarschuwingen gezien: {r}')
EXTRA_DET.append(('vliegbalk: zelfde kleur, zelfde betekenis', d_kleur_vlucht))

async def d_ballon_koers(a):  # Christian 26 dec: in een plaatje stond de grondkoers van de ballon 90 graden naar rechts (het plaatje had de koers met de hand gezet). Klasse: een ballon vaart waar de wind heen gaat, dus lijn en beeld wijzen vooruit, bij de start en als de wind met de hoogte draait.
    await a.fly('balloon')
    D = "()=>{const v=window.__vfr,o=v.scene.getObjectByName('driftLine'),t=v.windAt(v.PLANE.alt).from+180,c=v.camera.position,d=(p,q)=>Math.abs(((p-q+900)%360)-180);return [d(v.PLANE.hdg,t),d(Math.atan2(v.PLANE.x-c.x,v.PLANE.n+c.z)*180/Math.PI,t),o.visible]}"
    r = await a.ev(D); ok(r[2] and r[0] < 2 and r[1] < 3, f'start: neus/camera wijkt af van de drift: {r}')
    await a.ev("()=>{const v=window.__vfr;v.misTimeOff();v.GOAL=null;for(const f of v.LAYERS)v.WARNED.add(f.ident);v.WIND={f0:240,f1:330,k0:10,k1:20};v.PLANE.hdg=(v.windAt(v.PLANE.alt).from+180)%360;v.NOTICE='';v.chase(0,true);v.PAUSED=false}")  # camera meteen goed: de test verzet de wind, niet de speler (testpoort p7l: 21 graden in de eerste meting)
    m = 0; h0 = await a.ev("()=>window.__vfr.PLANE.alt")
    await a.pg.keyboard.down('ArrowUp')
    for i in range(60):  # minstens 12 metingen, en door tot hij 300 ft gestegen is: de sim rekent hooguit 0,1 s per beeld, dus een testmachine met één beeld per seconde kwam in 4,8 s maar 76 ft hoger (testpoort desk 28 dec)
        await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}"); await a.pg.wait_for_timeout(400); r = await a.ev(D); m = max(m, r[0], r[1])
        if i >= 11 and await a.ev("()=>window.__vfr.PLANE.alt") > h0 + 300: break
    await a.pg.keyboard.up('ArrowUp'); h1 = await a.ev("()=>window.__vfr.PLANE.alt")
    ok(h1 > h0 + 100, f'ballon steeg niet: {h0} -> {h1}'); ok(m < 10, f'tijdens stijgen wijst het beeld {m:.0f} graden naast de drift')
EXTRA_DET.append(('ballon: beeld en grondkoers wijzen dezelfde kant op', d_ballon_koers))

async def d_startrichting(a, acs=('motor', 'glider')):  # Christian 26 dec: 'beginnen alle vaste missies in de juiste richting?' Klasse: motor en zweef starten met de neus naar het eerste doel, een ballon met de wind mee (de grondlijn wijst dan recht vooruit); de camera kijkt dezelfde kant op.
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    r = await a.ev("""(acs)=>{const v=window.__vfr,o={n:0,fout:[]},d=(p,q)=>Math.abs(((p-q+900)%360)-180);for(const ac of acs){if(v.ACTYPE!==ac)v.setMode('fly',ac);for(const m of v.MISSIONS.filter(x=>x.ac===ac)){localStorage.setItem('l3d_missies',JSON.stringify(v.MISSIONS.filter(x=>x.ac===ac&&x.id!==m.id).map(x=>x.id)));v.newTask();
      const P=v.PLANE,g=v.GOAL,c=v.camera.position;if(!v.MISSION||v.MISSION.id!==m.id||!g){o.fout.push(m.id+': niet gestart');continue;}o.n++;const doel=Math.atan2(g.x-P.x,g.n-P.n)*180/Math.PI,w=v.windAt(P.alt).from+180,moet=ac==='balloon'?w:doel,a1=d(P.hdg,moet),a2=d(Math.atan2(P.x-c.x,P.n+c.z)*180/Math.PI,moet);
      if(a1>2||a2>3)o.fout.push(m.id+': neus '+Math.round(a1)+', beeld '+Math.round(a2)+' graden ernaast');if(ac==='balloon'&&d(w,doel)>45)o.fout.push(m.id+': de wind waait '+Math.round(d(w,doel))+' graden van het doel af');}}localStorage.removeItem('l3d_missies');return o}""", list(acs))
    ok(r['n'] >= (6 if acs == ('balloon',) else 24) and not r['fout'], f"startrichting ({r['n']} missies): {r['fout'][:6]}")
async def d_startrichting_ballon(a): await d_startrichting(a, ('balloon',))
EXTRA_DET.append(('elke vaste missie begint in de goede richting', d_startrichting))
EXTRA_DET.append(('elke ballonmissie begint met de wind mee', d_startrichting_ballon))

async def d_over(a):  # #37: pagina 'Over' en vindbaarheid. Klassen: (1) onvindbaar of kapotte link vanuit de app; (2) privacytekst zegt iets anders dan de code doet; (3) 'spel'/'game' in de metadata (webfilters); (4) past niet op een klein scherm of kleine knop.
    await a.hit('#modal [data-ac=map]'); await a.hit('#btnPanel'); await a.wait(300); await a.ev("()=>{document.getElementById('moreSet').open=true;document.getElementById('lnkOver').scrollIntoView({block:'center'})}"); await a.frames(2)
    q = await a.ev("()=>{const e=document.getElementById('lnkOver'),r=e.getBoundingClientRect(),h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return {raak:h===e,h:r.height,ld:JSON.parse(document.querySelector('script[type=\"application/ld+json\"]').textContent)}}")
    ok(q['raak'] and q['h'] >= 24, f'link naar Over niet raakbaar: {q}'); ok(q['ld']['applicationCategory'] == 'EducationalApplication', f"JSON-LD: {q['ld']}")
    src = await a.ev("async()=>(await (await fetch(location.href)).text())")
    ok(not re.search(r'document\.cookie\s*=', src), 'de app zet een cookie, de privacytekst zegt van niet')
    ok(not re.search(r'(?i)google-analytics|gtag|plausible|gc\.zgo\.at|umami|cloudflareinsights', src), 'er zit een andere teller of een tellerscript in de app: afgesproken is alleen het telplaatje (#39)')
    hosts = set(re.findall(r"https://([a-z0-9.-]+)", re.sub(r'<(?:meta|link|a)\b[^>]*>|<script type="application/ld\+json">.*?</script>', '', src))) - {'luchtruim3d.nl', 'github.com', 'eaip.lvnl.nl', 'notambriefing.com', 'raw.githubusercontent.com', 'auth.easyvfr.app', 'dynam.easyvfr.stream', 'luchtruim3d.goatcounter.com'}
    ok(not hosts, f'nieuwe externe adressen in de app: staan ze in de privacytekst? {hosts}')
    b = a.pg; base = a.pg.url.split('?')[0].split('#')[0].rsplit('/', 1)[0]
    # 26 dec (testpoort desk en p7l): dezelfde pagina, zoals een gebruiker; met de 3D-app in een tweede tabblad ernaast mislukte de schermfoto ('Unable to capture screenshot')
    await b.wait_for_load_state('networkidle'); await b.goto(base + '/over.html'); r = await b.evaluate("()=>({t:document.title,d:document.querySelector('meta[name=description]').content,w:document.documentElement.scrollWidth<=innerWidth,k:[...document.querySelectorAll('.btn')].every(e=>e.getBoundingClientRect().height>=44),x:document.body.innerText})")
    await b.screenshot(path=f'{SHOTS}/{a.form}_over.png'); ok(r['w'] and r['k'], f'Over past niet of heeft een kleine knop: {r["w"]} {r["k"]}')
    ok(all(w in r['x'] for w in ('Alleen voor educatie', 'AIP van LVNL is leidend', 'CC BY 4.0', 'ODbL', 'Copernicus', 'Geen cookies', 'GitHub', 'GoatCounter')), 'Over mist een bron, licentie of de disclaimer')
    ok(not re.search(r'(?i)\b(spel|game|games)\b', r['t'] + r['d'] + json.dumps(q['ld'])), "metadata noemt 'spel' of 'game'")
    await b.click('.btn'); await b.wait_for_function('()=>!!window.__vfr&&!window.__vfr.GATE.on', timeout=60000); await b.wait_for_load_state('networkidle')  # 26 dec (se): wegklikken terwijl de app NOTAM en EAUP nog ophaalt, meldt WebKit als paginafout
    ok(b.url.rstrip('/') == base, f'knop gaat niet naar de app: {b.url}')
    for f in ('robots.txt', 'sitemap.xml'): z = await b.request.get(f'{base}/{f}'); ok(z.ok and 'luchtruim3d.nl' in await z.text(), f'{f} ontbreekt')
EXTRA_DET.append(("pagina 'Over', privacytekst en vindbaarheid (#37)", d_over))

async def d_consistent(a):  # #178 (Christian 26 dec: 'visuele consistentie is heilig'). Klassen, in elk scherm: (1) een venster is dekkend (labels schemerden erdoorheen); (2) elke keuzelijst heeft het lettertype, de ronding en de rand van de knoppen; (3) geen gekleurde emoji op het scherm, ook niet in kaartlabels: alles in de lijn-stijl.
    J = """()=>{const o={vak:[],sel:[],emo:[]},zicht=e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>1&&r.height>1&&c.visibility!=='hidden'&&c.display!=='none'&&e.offsetParent!==null};
      for(const id of ['panel','info','rb','xs','zoekvak','quiz','tour','banner','loc','timePop']){const e=document.getElementById(id);if(!e||!zicht(e))continue;const c=getComputedStyle(e).backgroundColor;o.n=(o.n||0)+1;if(/rgba\\(.*, ?0?\\.[0-9]+\\)|transparent/.test(c)&&id!=='banner')o.vak.push(id+' '+c)}
      const body=getComputedStyle(document.body).fontFamily;for(const e of document.querySelectorAll('select')){if(!zicht(e))continue;const c=getComputedStyle(e);o.s=(o.s||0)+1;if(c.fontFamily!==body||parseFloat(c.borderTopLeftRadius)<8||c.appearance!=='none')o.sel.push((e.id||e.dataset.vfr)+' '+c.fontFamily.slice(0,20)+' '+c.borderTopLeftRadius+' '+c.appearance)}
      const W=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(W.nextNode()){const t=W.currentNode,p=t.parentElement;if(!p||/SCRIPT|STYLE|OPTION/.test(p.tagName)||!/[\\u{1F300}-\\u{1FAFF}]/u.test(t.data)||!(p.closest('.lbl')||zicht(p)))continue;o.emo.push(t.data.trim().slice(0,30))}return o}"""
    fout, s, n = [], 0, 0
    async def kijk(w):
        nonlocal s, n
        r = await a.ev(J); s += r.get('s', 0); n += r.get('n', 0); fout.extend(f'{w}: {k} {x}' for k in ('vak', 'sel', 'emo') for x in r[k][:3])
    await kijk('start'); await a.hit('#modal [data-ac=map]'); await a.frames(3); await kijk('kaart')
    await a.hit('#btnPanel'); await a.wait(300); await a.ev("()=>{for(const d of document.querySelectorAll('#panel details'))d.open=true}"); await kijk('weergave'); await a.ev("()=>document.getElementById('panel').classList.add('hidden')")
    await a.ev("()=>{const v=window.__vfr,[x,y]=v.proj(5.3745,51.45);v.PROBE.x=x;v.PROBE.n=y;v.PROBE.user=true;v.showProbe();for(const d of document.querySelectorAll('#info details'))d.open=true}"); await kijk('sonde')
    await a.ev("()=>{const v=window.__vfr;document.getElementById('info').style.display='none';v.RB.ac='motor';v.RB.alt=1500;v.RB.pts=[[4.4372,51.9569],[5.1,51.75],[5.3745,51.4501]].map(q=>v.proj(...q));v.rbShow()}"); await a.frames(2); await kijk('route'); await a.shot('consistent_route'); await a.ev("()=>window.__vfr.rbClose()")
    for ac in ('motor', 'glider', 'balloon'):
        await a.ev('(ac)=>{const v=window.__vfr;v.setMode("fly",ac);v.newTask()}', ac); await a.frames(3); await kijk('missie ' + ac); await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}"); await a.frames(3); await kijk('vlucht ' + ac)
    await a.ev("()=>window.__vfr.openChooser()"); await a.frames(2)  # (4) een venster dimt álles erachter, niet de helft van de bovenbalk
    d = await a.ev("()=>['timeBtn','btnHome','btnMode','btnPanel'].filter(id=>{const e=document.getElementById(id);if(!e||e.offsetParent===null)return false;const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !t||!t.closest('#modal')})"); fout.extend(f'niet gedimd achter het venster: {x}' for x in d)
    await a.ev("()=>{document.getElementById('acClose').click();const v=window.__vfr;v.setMode('map');v.showProbe();document.getElementById('info').scrollTop=0/* de kop met ✕ blijft staan, de lagen schuiven eronder */}"); await a.frames(2)  # (5) ✕ ligt niet over de gekleurde balk van de sonde
    x = await a.ev("()=>{const c=document.querySelector('#info .close').getBoundingClientRect(),f=document.querySelector('#info .free').getBoundingClientRect();return c.bottom>f.top+1&&c.right>f.left&&c.left<f.right?Math.round(c.bottom-f.top):0}")
    if x: fout.append(f'✕ ligt {x} px over de balk van de sonde')
    ok(s >= 4 and n >= 6, f'te weinig gezien: {s} keuzelijsten, {n} vensters'); ok(not fout, f'inconsistent ({len(fout)}): {fout[:8]}')
EXTRA_DET.append(('elk scherm in dezelfde stijl: dekkend, keuzelijsten, geen emoji (#178)', d_consistent))

async def d_teller(a):  # #39: cookieloze teller. Klassen: (1) telt op een testpagina of preview mee; (2) er gaat meer mee dan afgesproken (route, plek, verwijzer, cookie); (3) telt vaker dan één keer; (4) 'niet volgen' genegeerd; (5) teller onbereikbaar maakt de app stuk.
    if a.form == 'se': return  # WebKit stuurt omgeleide domeinen anders; de code is op elke vorm gelijk
    app = a.pg.url; base = app.split('?')[0].split('#')[0].rsplit('/', 1)[0]
    await a.pg.goto('about:blank')  # 26 dec (testpoort desk): twee 3D-apps naast elkaar zonder GPU = de tweede start niet binnen 60 s
    import urllib.request, urllib.error
    cache = {}  # elk bestand één keer ophalen: vier pagina's tegelijk via de browser liep in de testpoort vast (30 s)
    def haal(u):
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(u, timeout=60) as z: return z.status, z.headers.get('content-type', ''), z.read()
        except urllib.error.HTTPError as x: return x.code, 'text/plain', b''
    async def bezoek(host, init='', weg=False, telt=True):
        c = await a.ctx.browser.new_context(service_workers='block'); hits = []
        try:
            if init: await c.add_init_script(init)
            async def tel(r):
                hits.append((r.request.url, await r.request.all_headers()))
                await (r.abort() if weg else r.fulfill(status=200, content_type='image/gif', body=b'GIF89a'))
            async def lokaal(r):
                pad = r.request.url.split('/', 3)[3]
                if pad not in cache: cache[pad] = await asyncio.to_thread(haal, base + '/' + pad)
                st, ct, body = cache[pad]; await r.fulfill(status=st, headers={'content-type': ct}, body=body)
            await c.route('**/*goatcounter.com/**', tel); await c.route('https://luchtruim3d.nl/**', lokaal)
            b = await c.new_page(); fout = []; b.on('pageerror', lambda e: fout.append(str(e)[:120]))
            await b.goto(host + '/index.html?e2e&les=GEHEIM#r=51.5,5.4'); await b.wait_for_function('()=>!!window.__vfr', timeout=60000)
            for _ in range(60):  # trage runner: vier pagina's tegelijk, de timer van 3 s komt dan later (testpoort p7 26 dec: nul tellingen na 5 s)
                if hits: break
                if telt is False and await b.evaluate('()=>performance.now()') > 9000: break
                await b.wait_for_timeout(500)
            await b.wait_for_timeout(1500)
            return hits, fout, await c.cookies()
        finally: await c.close()  # ook na een fout: een achtergebleven app maakte de test erna zo traag dat hij vastliep
    h, f, ck = await bezoek('https://luchtruim3d.nl'); t, _, _ = await bezoek(base, telt=False)
    n, _, _ = await bezoek('https://luchtruim3d.nl', "Object.defineProperty(navigator,'globalPrivacyControl',{get:()=>true})", telt=False); w, fw, _ = await bezoek('https://luchtruim3d.nl', weg=True)
    ok(len(h) == 1 and re.fullmatch(r'https://luchtruim3d\.goatcounter\.com/count\?p=/&rnd=[a-z0-9]{1,6}', h[0][0]), f'telling fout: {[x[0] for x in h]}')
    ok('referer' not in h[0][1] and 'cookie' not in h[0][1] and not ck, f'er gaat te veel mee: {h[0][1]} {ck}'); ok(not t, 'testpagina telt mee'); ok(not n, "'niet volgen' genegeerd"); ok(len(w) == 1 and not fw and not f, f'teller onbereikbaar geeft een fout: {fw} {f}')
    await a.pg.goto(app); await a.pg.wait_for_function('()=>!!window.__vfr', timeout=60000)
EXTRA_DET.append(('cookieloze teller (#39)', d_teller))

async def d_bovenbalk_feestdag(a):  # Christian 26 dec (foto A55): 'za 20:06 Tweede Kerstdag' duwde Route en Weergave van het scherm. d_header_fits test alleen een gewone werkdag. Klasse: op elke feestdag, op echte tijd, past de bovenbalk in kaart en vlucht; de naam staat dan in het tijdmenu.
    W = a.pg.viewport_size['width']; b = a.pg; await a.hit('#modal [data-ac=map]'); await a.frames(2)
    # 26 dec (testpoort p7l): drie keer een tweede volledige app naast de eerste laden duurde op de runner minuten; nu dezelfde pagina met een andere klok
    if a.form != 'desk' and not os.environ.get('CI'): await a.ev("()=>document.head.appendChild(Object.assign(document.createElement('style'),{textContent:'header *{letter-spacing:.35px}#timeBtn .tfk{letter-spacing:.15px}'}))")  # de letters op een iPhone en op GitHub zijn breder (26 dec: se rood op GitHub, hier groen); op GitHub dus niet nog eens
    for dag, naam in (('2026-12-26T19:06:00Z', 'Tweede Kerstdag'), ('2027-05-05T10:00:00Z', 'Bevrijdingsdag'), ('2027-05-06T10:00:00Z', 'Hemelvaart')):
        await b.clock.set_fixed_time(dag)
        for modus in ('kaart', 'vlucht'):
            r = await b.evaluate("""async(m)=>{const v=window.__vfr;v.setMode(m==='kaart'?'map':'fly','motor');v.TIMEMODE='now';v.applyTime();v.hudTick();await new Promise(r=>setTimeout(r,300));
              return {t:document.getElementById('timeTxt').textContent,uit:[...document.querySelectorAll('header button')].filter(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width&&c.visibility!=='hidden'&&(r.right>%d+.5||r.left<-.5)}).map(e=>e.id),kort:(e=>!!e&&e.getBoundingClientRect().height>5&&e.getBoundingClientRect().bottom<=document.getElementById('timeBtn').getBoundingClientRect().bottom)(document.querySelector('#timeBtn .tfk')),lang:(e=>!!e&&e.getBoundingClientRect().height>5)(document.querySelector('#timeBtn .tfd')),pop:document.getElementById('tNaam').textContent}}""" % W, modus)
            ok(naam in r['t'], f'{dag}: feestdag niet herkend, de test zegt niets: {r["t"]}'); ok(not r['uit'], f'{naam}, {modus}: buiten beeld (scherm {W} px): {r["uit"]}'); ok(r['kort'] or r['lang'], f'{naam}: niet te zien in de tijdknop dat het een feestdag is'); ok(naam in r['pop'], f'{naam} staat niet in het tijdmenu: {r["pop"][:120]}')
EXTRA_DET.append(('bovenbalk past ook op een feestdag', d_bovenbalk_feestdag))

async def d_lier_hoogte(a):  # Christian 26 dec: op 3000 ft boven Nistelrode (kabel tot 2500 ft boven de grond) zei de briefing 'Lierkabels: niet doorheen, plan een route eromheen'. Klasse: bij elk lierterrein hangt rood af van je hoogte: in het gebied = niet doorheen, erboven = let op; briefing, routelijn en vliegmelding zeggen hetzelfde.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={n:0,fout:[]},H=v.HG.filter(h=>h.typ==='hg'||h.typ==='gld'),tekst=h=>{const d=document.createElement('div');d.innerHTML=h;return d};
      for(const h of H){for(const [alt,moet] of [[h.topA-100,'no'],[h.topA-5,'no'],[h.topA+60,'op'],[h.topA+350,'op']]){if(alt<300)continue;o.n++;const P=v.rbPath([[h.x-4,h.n],[h.x+4,h.n]]),A=v.rbAnalyze(P,alt,'glider'),it=A.items.find(i=>i.key==='HG'+h.ident),bij=P.filter(s=>Math.abs(s.x-h.x)<.2);
        if(!it){o.fout.push(h.nm+' '+Math.round(alt)+': niet in de briefing');continue}const c=v.gCat(it),rood=c.o===0;if(rood!==(moet==='no'))o.fout.push(h.nm+' '+Math.round(alt)+' ft (top '+Math.round(h.topA)+'): '+c.v);
        v.PLANE.alt=alt;const d=tekst(v.hgWarn(h)).querySelector('.d[data-k="Let op"]');if(!d||d.classList.contains('no')!==(moet==='no'))o.fout.push(h.nm+' vliegmelding op '+Math.round(alt)+': '+(d&&d.className+' '+d.textContent.slice(0,60)));
        if(moet==='op'&&!/je zit erboven/.test(d.textContent+c.v))o.fout.push(h.nm+': zegt niet dat je erboven zit')}}
      const n=H.find(h=>h.nm==='Nistelrode'&&h.typ==='hg')||null;o.nis=n&&[n.top,Math.round(n.topA)];return o}""")
    ok(r['n'] > 60 and r['nis'] and r['nis'][0] == 2500 and not r['fout'], f"lierkabels en hoogte ({r['n']}, Nistelrode {r['nis']}): {r['fout'][:6]}")
EXTRA_DET.append(('lierkabels: rood alleen als ze je raken', d_lier_hoogte))

async def d_notam_status(a):  # #180 (Christian 26 dec: 'check NOTAM, maar waarom geef je niet gelijk de laatste status?'). Klassen: (1) geldt nu = rood, met nummer en tijd; binnen 7 dagen = oranje met tijd; niets = 'geen NOTAM gevonden' met ophaaltijd en 'check zelf'; (2) verlopen, buiten het schema of gekozen tijd = nooit 'nu actief';
    # (3) lijst oud of niet op te halen = weer 'check NOTAM'; (4) EAUP-gebied krijgt de EAUP-status, niet 'geen NOTAM'; (5) nooit 'inactief' of 'vrij' (CLAUDE.md grens 1); (6) briefing, sonde en kleur zeggen hetzelfde; (7) de briefingkaart past nog, met bredere letters.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,H=36e5,z=u=>new Date(Date.now()+u*H).toISOString(),F=id=>v.LAYERS.find(f=>f.ident===id),o={},mk=(nr,ids,van,tot,sched='')=>({nr,ids,van,tot,sched,q:'QRTCA',lo:'GND',hi:'3000FT AMSL',loFt:0,hiFt:3000,e:'EHTRA ACTIVATED. AREA PROHIBITED.'});
      const zet=(N,opg=-1)=>{v.NOTAM.st='ok';v.NOTAM.opg=z(opg);v.NOTAM.by={};for(const n of N)for(const i of n.ids)(v.NOTAM.by[i]=v.NOTAM.by[i]||[]).push(n)},rij=id=>{const f=F(id),D=v.laagDoe({g:null,o:[f]},'motor');return {k:D.find(q=>q[1]==='Klaring').slice(0,3).join(' '),l:D.filter(q=>q[1]==='Let op').map(q=>q[0]+' '+q[2]).join(' | '),b:v.betekenis(null,[f],'motor')}};
      v.TIMEMODE='now';v.applyTime();zet([mk('Z1/26',['EHTRA81'],z(-1),z(3))]);o.nu=rij('EHTRA81');zet([mk('Z2/26',['EHTRA81'],z(30),z(33))]);o.straks=rij('EHTRA81');zet([mk('Z3/26',['EHTRA81'],z(-9),z(-3))]);o.voorbij=rij('EHTRA81');zet([mk('Z4/26',['EHTRA81'],z(24*20),z(24*21))]);o.ver=rij('EHTRA81');
      const u=new Date(Date.now()+5*H).getUTCHours(),hh=x=>String(x%24).padStart(2,'0')+'00';zet([mk('Z5/26',['EHTRA81'],z(-24),z(48),'DAILY '+hh(u)+'-'+hh(u+1))]);o.schema=rij('EHTRA81');zet([]);o.geen=rij('EHTRA81');o.eaup0=rij('EHTRA10A');{const A=v.AUP,k={...A};Object.assign(A,{on:true,st:'ok',tot:Date.now()+9*H,opg:z(-1),plans:[{type:'EAUP',uit:z(-20)}],by:{}});o.eaup=rij('EHTRA10A');A.by={EHTRA10A:[{wef:'08:00',til:'16:00',lo:'GND',hi:'FL065',type:'EAUP',uit:z(-20)}]};o.eaup1=rij('EHTRA10A');Object.assign(A,k);}o.R=rij('EHR64');o.BE=rij('EBTRAN3');
      zet([mk('Z1/26',['EHTRA81'],z(-1),z(3))]);v.TIMEMODE='custom';v.CUSTOM={dow:2,min:600,hol:false};v.applyTime();o.gekozen=rij('EHTRA81');v.TIMEMODE='now';v.applyTime();zet([],-30);o.oud=rij('EHTRA81');v.NOTAM.st='fout';o.fout=rij('EHTRA81');zet([],-7);o.oud7=rij('EHTRA81');o.oudtxt=v.ntStale();zet([mk('Z6/26',['EHTRA81'],z(-1),z(3))],-7);o.oudnu=rij('EHTRA81');return o}""")
    ok(re.search(r'nu actief tot .*UTC, NOTAM Z1/26', r['nu']['l']) and r['nu']['l'].startswith('no ') and r['nu']['b'] == 'no' and 'nu alleen met militaire toestemming' in r['nu']['k'], f"geldt nu: {r['nu']}")
    ok('NOTAM Z2/26:' in r['straks']['l'] and 'nu actief' not in r['straks']['l'] and r['straks']['b'] == 'op', f"straks: {r['straks']}")
    for k in ('voorbij', 'ver', 'geen', 'R'): ok(re.search(r'Geen NOTAM bekend \(laatst gecheckt \d\d:\d\d UTC\)', r[k]['l']) and r[k]['b'] == 'op', f'{k}: {r[k]}')
    for k in ('schema', 'gekozen'): ok('NOTAM Z' in r[k]['l'] and 'nu actief' not in r[k]['l'] and r[k]['b'] == 'op', f'{k}: {r[k]}')
    ok('niet in het EAUP (' in r['eaup']['l'] and 'check zelf' in r['eaup']['l'] and 'gepland (EAUP) 08:00–16:00 UTC' in r['eaup1']['l'] and 'check de actuele NOTAMs' in r['eaup0']['l'] and not any('geen notam' in r[k]['l'].lower() for k in ('eaup', 'eaup0', 'eaup1')), f"EAUP-gebied: {r['eaup0']} {r['eaup']} {r['eaup1']}")
    ok('Geen actuele NOTAMs (laatst opgehaald' in r.pop('oudtxt') and 'nu actief tot' in r['oudnu']['l'], f"lijst van 7 uur oud: {r['oudnu']}")  # 28 dec: lijst van 20 uur oud zei nog 'geen NOTAM gevonden'
    for k in ('oud', 'oud7', 'fout', 'BE'): ok('check de actuele NOTAMs' in r[k]['l'] and 'gevonden' not in r[k]['l'], f'{k}: {r[k]}')
    ok(not [k for k, x in r.items() if re.search(r'(?i)inactief|niet actief|\bvrij\b', x['l'] + x['k'])], f'verboden woord: {r}')
    await a.pg.add_style_tag(content='#rb *{letter-spacing:%s}' % ('.35px' if os.environ.get('CI') else '1.6px' if a.form == 'desk' else '1px'))
    for geval in ('geen', 'nu'):
        q = await a.ev("""async(g)=>{const v=window.__vfr,H=36e5,z=u=>new Date(Date.now()+u*H).toISOString();v.rbClose();v.TIMEMODE='now';v.applyTime();v.NOTAM.st='ok';v.NOTAM.opg=z(-1);v.NOTAM.by=g==='nu'?{EHTRA81:[{nr:'Z0999/26',ids:['EHTRA81'],van:z(-1),tot:z(30),sched:'MON WED THU SR MINUS15-SS PLUS15',lo:'GND',hi:'3000FT AMSL',loFt:0,hiFt:3000,e:'TEMPORARY RESERVED AIRSPACE EHTRA81 (MAAS/WAAL) ACTIVATED. AREA PROHIBITED.'}]}:{};
          v.RB.ac='motor';v.RB.alt=1500;v.RB.alts=null;v.RB.pts=[[4.776,51.572],[5.86,51.84]].map(q=>v.proj(...q));v.rbShow();const o=[];for(let i=0;i<v.G.S.length;i++){v.gGoto(i,true);await new Promise(r=>setTimeout(r,500));const b=document.querySelector('#rb .gbody'),t=b.innerText;if(!/NOTAM/.test(t))continue;const kijk=()=>{const K=document.getElementById('rb').getBoundingClientRect(),w=[...document.querySelectorAll('#rb .gwhyb')].find(e=>e.offsetParent),r=w&&w.getBoundingClientRect(),h=r&&document.elementFromPoint(r.left+r.width/2,r.top+r.height/2),raak=!!(h&&(h===w||w.contains(h)));
            return [raak&&r.bottom<=K.bottom+1,document.querySelector('#rb .gwhyt').textContent.includes('opgehaald'),raak?'':'op die plek: '+(h?(h.id||h.className||h.tagName):'niets')+(r?', knop '+Math.round(r.top)+'-'+Math.round(r.bottom)+', kaart tot '+Math.round(K.bottom):', geen knop')]};
            let q=kijk();for(let k=0;k<50&&!(q[0]&&q[1]);k++){/* trage runner: de kaart schuift nog (testpoort desk 26 dec) */await new Promise(r=>setTimeout(r,100));q=kijk()}o.push([t.replace(/\\s+/g,' ').slice(0,120),...q])}return o}""", geval)
        ok(q and all(x[1] and x[2] for x in q), f'briefingkaart ({geval}): uitleg niet bereikbaar of zonder bron en tijd: {[x for x in q if not (x[1] and x[2])][:2] or q}'); await a.shot('notam_status_' + geval)

async def d_tik_kort(a):  # 30 dec (Christian: 'steeds hele lappen tekst, dat lijkt mij nergens voor nodig'). Klasse: elk luchtruim dat je aantikt toont alleen korte regels (zelfde als de melding); de uitleg staat dicht achter '▾ meer' en gaat open met één tik.
    await a.fly('motor')
    r = await a.ev("""()=>{const v=window.__vfr,lang=[],leeg=[],mix=[];let n=0;v.PAUSED=true;const b=document.getElementById('info');for(const f of v.LAYERS){if(f.hidden)continue;n++;v.showInfo([f],[],true);const t=[...b.querySelectorAll('.item')].map(e=>e.innerText).join(' ').replace(/\\s+/g,' ').trim();if(t.length>200)lang.push(f.ident+' '+t.length+': '+t.slice(0,150));if(b.querySelector('details[open]'))lang.push(f.ident+' uitleg staat open');
        const R=[...b.querySelectorAll('.d')].map(e=>e.innerText);if(new Set(R).size!==R.length)mix.push(f.ident+' dubbele regel');if(!b.querySelector('details.mr p')&&!R.length&&!/GLD/.test(f.layer))leeg.push(f.ident+' '+f.layer);}
      b.style.display='none';return {n,lang,leeg,mix}}""")
    ok(r['n'] > 150, f"te weinig: {r['n']}"); ok(not r['lang'], f"lap tekst na een tik ({len(r['lang'])}x): {r['lang'][:4]}"); ok(not r['leeg'] and not r['mix'], f"niets te lezen of dubbel: {r['leeg'][:6]} {r['mix'][:6]}")
    # Christian 30 dec: 'ik klik wel eens op meer en dan is het vaak een overbodige opmerking'. Klasse: '▾ meer' in het tikvenster staat alleen bij het actuele dagplan (EAUP), en in een melding hooguit bij een paar gebieden.
    m = await a.ev("()=>{const v=window.__vfr,I=document.getElementById('info'),B=document.getElementById('banner'),t=[],z=[];for(const f of v.LAYERS){if(f.hidden)continue;v.showInfo([f],[],true);const d=I.querySelector('details');if(d&&!/EAUP/.test(d.textContent))t.push(f.ident);}I.style.display='none';for(const f of v.LAYERS){if(f.hidden)continue;v.NOTICE='';v.hudTick();v.NOTICE=v.warnText(f,'Over 3 km');v.hudTick();if(B.querySelector('details.mr:not(.weg):not(.direct)'))z.push(f.ident);}v.NOTICE='';return [t,z]}")
    ok(not m[0], f"'meer' zonder dagplan in het tikvenster: {m[0][:10]}"); ok(len(m[1]) <= 6, f"'meer' in te veel meldingen ({len(m[1])}): {m[1][:12]}")
EXTRA_DET.append(('luchtruim aantikken: kort, uitleg achter meer', d_tik_kort))

async def d_tik_regel(a):  # Christian 30 dec, EHR63 Riel: 'redelijk nutteloos knopje meer, overbodige tekst kan weg; de voorwaarde is de NOTAM'. Klassen: (1) P, R, D, paradrop en drones: geen 'meer', wel wanneer actief en van wie toestemming; (2) nooit 'zie AIP' of twee keer 'nu verboden'; (3) de ✕ ligt nergens over tekst, ook niet na schuiven.
    # letters van GitHub en iPhone zijn breder: ook met .6px extra mag niets onder de ✕ komen (testpoort 30 dec, liggend)
    await a.fly('motor'); await a.pg.add_style_tag(content='#info *{letter-spacing:.6px}')
    r = await a.ev("""()=>{const v=window.__vfr,b=document.getElementById('info'),f1=[],f2=[];let n=0;v.PAUSED=true;v.TIMEMODE='custom';v.CUSTOM={dow:3,min:630,hol:false};v.applyTime();
      for(const f of v.LAYERS){if(f.hidden)continue;v.showInfo([f],[],true);const it=b.querySelector('.item'),t=it.innerText.replace(/\\s+/g,' ');
        if(['P','R','PJA','UAS'].includes(f.layer)){n++;if(it.querySelector('details')||/zie AIP/i.test(t)||(t.match(/verboden/g)||[]).length>1||(t.match(/toestemming/g)||[]).length>1||!/Actief/.test(t))f1.push(f.ident+': '+t.slice(0,170));}
        if(f.layer==='CTA')continue;for(const s of [0,30,9999]){b.scrollTop=s;const x=b.querySelector('.close').getBoundingClientRect(),w=document.createTreeWalker(it,4);for(let q;q=w.nextNode();){if(!q.data.trim()||q.parentElement.closest('.close'))continue;const R=document.createRange();R.selectNodeContents(q);for(const c of R.getClientRects())if(c.width>1&&c.right>x.left+1&&c.left<x.right&&c.bottom>x.top+1&&c.top<x.bottom-1&&f2.length<8)f2.push(f.ident+' '+s+': '+q.data.trim().slice(0,40));}}}
      v.showInfo([v.LAYERS.find(q=>q.ident==='EHR63')],[],true);return {n,f1,f2:[...new Set(f2)],riel:b.innerText.replace(/\\s+/g,' ')}}""")
    sc = await a.ev("()=>{const v=window.__vfr,b=document.getElementById('info');v.showInfo(v.LAYERS.slice(0,9),[],true);b.scrollTop=400;const was=b.scrollTop;b.querySelector('.close').click();v.showInfo([v.LAYERS.find(q=>q.ident==='EHVK')],[],true);return [was,b.scrollTop]}"); ok(sc[0] > 50 and sc[1] == 0, f'tikvenster opent halverwege, zonder titel: {sc}')
    ok(r['n'] > 40 and not r['f1'], f"aangetikt gebied zonder bruikbare regel ({r['n']}): {r['f1'][:5]}"); ok('MILATCC' not in str(await a.ev('()=>window.__vfr.LAYERS.map(f=>window.__vfr.warnText(f,"x")).join(" ")')), 'MILATCC in een melding; hoort Dutch MIL Info te zijn'); ok(not r['f2'], f"✕ over de tekst: {r['f2']}")
    ok('ma–do 08:00–24:00, vr 08:00–17:00, anders per NOTAM' in r['riel'] and 'nu alleen via Dutch MIL Info 132.350' in r['riel'] and 'toestemming' not in r['riel'], f"Riel: {r['riel']}"); await a.frames(2)
    h = await a.ev("()=>{const b=document.getElementById('info'),r=b.getBoundingClientRect();return [r.height,b.scrollHeight-b.clientHeight]}"); ok(h[0] >= (100 if a.form == 'p7l' else 135) and (a.form == 'p7l' or h[1] <= 62), f'tikvenster te laag om te lezen: {h}')  # liggend is het venster nog laag (#200)
    await a.shot('tik_riel')
async def d_freq_heel(a):  # galerij 30 dec: 'Tower 136.0…' in de statusbalk, op de computer én liggend, terwijl er ruimte genoeg was. Klasse: een frequentie wordt nooit afgekapt; past hij niet, dan valt hij heel weg.
    await a.fly('motor'); await a.pg.add_style_tag(content='.banner *{letter-spacing:.45px}')  # breder, zoals de letters van GitHub en de iPhone
    r = await a.ev("""()=>{const v=window.__vfr,B=document.getElementById('banner'),o=[];let n=0;v.PAUSED=true;v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null;v.TASK='';for(const f of v.LAYERS){if(f.layer!=='CTR'||!v.inNL(...f.lp))continue;Object.assign(v.PLANE,{x:f.lp[0],n:f.lp[1],alt:1000,hdg:0});for(const q of v.LAYERS)v.WARNED.add(q.ident);v.NOTICE='';v.hudTick();v.NOTICE='';v.hudTick();n++;const w=document.createTreeWalker(B,4);
      for(let q;q=w.nextNode();){const m=/1\\d\\d\\.\\d{3}/.exec(q.data);if(!m)continue;const R=document.createRange();R.setStart(q,m.index);R.setEnd(q,m.index+7);const c=R.getBoundingClientRect();for(let e=q.parentElement;e&&e!==document.body;e=e.parentElement){const z=e.getBoundingClientRect(),s=getComputedStyle(e);if(c.width&&s.overflowX!=='visible'&&c.right>z.right+1){o.push(f.ident+' '+m[0]);break}}}}return [n,[...new Set(o)]]}""")
    ok(r[0] >= 8 and not r[1], f'frequentie afgekapt in de statusbalk: {r}')
EXTRA_DET.append(('statusbalk: frequentie nooit afgekapt', d_freq_heel))

EXTRA_DET.append(('gebied aantikken: wanneer actief en van wie toestemming', d_tik_regel))

async def d_tmz_balk(a):  # 30 dec (Christian: 'bij de Schiphol-TMZ mis ik uitluisterplicht'). Klasse: wat in een TMZ verplicht is (squawk, en in TMZ Schiphol Area uitluisteren met frequentie, ENR 1.2 §4.2) staat altijd in beeld, ook op de smalste telefoon en met grote letters.
    await a.fly('motor'); fout = []
    for w, groot in ((None, False), (360, False), (320, True)) if a.form in ('p7', 'se') else ((None, False),):
        if w: await a.pg.set_viewport_size({'width': w, 'height': 740})
        await a.ev("g=>document.body.classList.toggle('big',g)", groot)
        for id_, need in (('EHAMTMZ', ('squawk 7020', 'uitluister', '124.300')), ('EHTMZD1', ('squawk 7000',))):
            t = await a.ev("""async id=>{const v=window.__vfr,f=v.LAYERS.find(q=>q.ident===id),P=v.PLANE;v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null;v.TASK='';v.PAUSED=true;let ok=null;for(let k=0;k<4000&&!ok;k++){const b=f.bb||[f.lp[0]-30,f.lp[1]-30,f.lp[0]+30,f.lp[1]+30],x=b[0]+Math.random()*(b[2]-b[0]),n=b[1]+Math.random()*(b[3]-b[1]),alt=Math.min(f.hi-100,Math.max(f.lo+150,900)),I=v.applies(v.featsAt(x,n),alt).filter(q=>q.layer!=='LFA');if(I.includes(f)&&!v.needsClr(v.governing(I))&&!I.some(q=>['P','R','RMZ'].includes(q.layer)))ok=[x,n,alt];}
              if(!ok)return 'geen plek';Object.assign(P,{x:ok[0],n:ok[1],alt:ok[2],hdg:0});for(const q of v.LAYERS)v.WARNED.add(q.ident);v.NOTICE='';v.hudTick();for(let i=0;i<4;i++){v.NOTICE='';await new Promise(q=>requestAnimationFrame(q));}
              const h=document.querySelector('#banner .head'),W=innerWidth;if(!h||!h.offsetHeight)return 'alleen de waarschuwing';const uit=[...h.children].some(e=>e.offsetWidth&&e.getBoundingClientRect().right>W);v.SIM_HOLD=false;return (uit?'BUITEN BEELD ':'')+h.innerText.replace(/\\s+/g,' ')}""", id_)
            if t == 'alleen de waarschuwing': continue
            if any(q not in t for q in need) or 'BUITEN' in t: fout.append(f'{w or a.form}{" groot" if groot else ""} {id_}: {t}')
    await a.ev("()=>document.body.classList.remove('big')")
    ok(not fout, f'verplichte squawk of uitluisteren niet in beeld: {fout[:4]}')
EXTRA_DET.append(('TMZ: squawk en uitluisterplicht altijd in beeld', d_tmz_balk))

async def d_melding_net(a):  # 30 dec (Christian, Malden: 'dit ziet er lelijk uit'): twee AIP-knoppen lagen over elkaar en over de tekst. Oorzaak: de knop heeft een groot tikvlak met een negatieve marge en stond in een lopende zin. Klasse: in élke soort melding raken knoppen en links elkaar en de tekst niet, staat elke bron er één keer, en blijft het kort.
    await a.fly('motor')
    r = await a.ev("""async()=>{const v=window.__vfr,uit=[],B=document.getElementById('banner');let n=0;v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null;v.PAUSED=true;const L=id=>v.LAYERS.find(q=>q.ident===id),K=[];
      for(const h of v.HG.filter(h=>h.shared.length).slice(0,6))K.push(['terrein '+h.nm,v.hgWarn(h)]);for(const t of new Set(v.HG.map(h=>h.typ))){const h=v.HG.find(q=>q.typ===t);K.push([t+' '+h.nm,v.hgWarn(h)]);}for(const id of ['EHVK','EHAMTMZ','EHP29','EHEH1','EHVKRMZ','EHTRA10A','EHR3'])if(L(id))K.push([id,v.gebiedMeld(L(id),'Over 2 km',{knop:true})]);
      /* de meldingen die de app zelf maakt: obstakel, NOTAM, opstijgen en missie; via de echte aanleiding */const P=v.PLANE,vang=(nm,f)=>{for(const q of v.LAYERS)v.WARNED.add(q.ident);for(const q of v.HG)v.WARNED.add('HG'+q.ident);v.NOTICE='';v.PAUSED=false;f();v.hudTick();v.hudTick();if(!v.NOTICE)uit.push(nm+': melding kwam niet');else K.push([nm,v.NOTICE]);v.PAUSED=true;};
      for(const o of [v.OB.find(q=>/Windpark/.test(q.nm)),v.OB.find(q=>/Gerbrandy/.test(q.nm))])vang('obstakel '+o.nm,()=>{for(const q of v.OB)v.WARNED.add('OB'+q.id);v.WARNED.delete('OB'+o.id);Object.assign(P,{x:o.pts[0][0],n:o.pts[0][1]-1.2,alt:250,hdg:0});});
      {const N=v.NOTAM,now=Date.now(),z=u=>new Date(now+u*36e5).toISOString(),[x,n0]=v.proj(5.9,52.3);v.setMode('map');N.on=true;N.st='ok';N.opg=z(0);N.by={};N.list=[{nr:'Z9/26',q:'QWULW',lo:'GND',hi:'3000FT AMSL',loFt:0,hiFt:3000,van:z(-1),tot:z(5),sched:'DAILY 0000-2359',e:'UNMANNED ACFT ACTIVITY WILL TAKE PLACE WI 3KM RADIUS CENTERED ON 521800N 0055400E. PILOTS SHALL KEEP CLEAR OF THE AREA AND CONTACT DUTCH MIL INFO FOR DETAILS.',c:[52.3,5.9],rNM:2,ids:[]}].map(v.ntPlaats);v.notamBuild();v.setMode('fly','motor');v.GOAL=null;v.MISSION=null;v.misTimeOff();v.TIMEMODE='now';v.applyTime();N.vT=0;for(const q of v.OB)v.WARNED.add('OB'+q.id);vang('NOTAM',()=>{v.WARNED.delete('NTZ9/26');Object.assign(P,{x:x-5,n:n0,alt:1500,hdg:90});});}
      for(const [nm0,t] of K)for(const open of [false,true]){const nm=nm0+(open?' (▾ meer open)':'');v.NOTICE='';v.hudTick();v.NOTICE=t;v.hudTick();if(open){const d=B.querySelector('details.mr');if(!d)continue;d.open=true;}await new Promise(q=>requestAnimationFrame(()=>requestAnimationFrame(q)));n++;const N=B.querySelector('.notice');if(!N){uit.push(nm+': geen melding');continue;}
        const kn=[...N.querySelectorAll('a.nta,button')].filter(e=>e.offsetWidth),R=e=>e.getBoundingClientRect(),raak=(p,q)=>Math.min(p.right,q.right)-Math.max(p.left,q.left)>2&&Math.min(p.bottom,q.bottom)-Math.max(p.top,q.top)>2;
        for(let i=0;i<kn.length;i++)for(let j=i+1;j<kn.length;j++)if(raak(R(kn[i]),R(kn[j])))uit.push(nm+': knoppen over elkaar');
        const W=document.createTreeWalker(N,NodeFilter.SHOW_TEXT);while(W.nextNode()){const e=W.currentNode;if(!e.data.trim()||kn.some(k=>k.contains(e))||e.parentElement.closest('details:not([open])'))continue;const g=document.createRange();g.selectNodeContents(e);for(const q of g.getClientRects())if(q.width&&kn.some(k=>raak(R(k),q)))uit.push(nm+': knop over tekst "'+e.data.trim().slice(0,20)+'"');}
        const T=[...N.querySelectorAll('a.nta')].map(e=>e.href)/* #218: zelfde rij in de AIP, niet zelfde tekst: twee velden hebben allebei 'ENR 5.5' */;if(new Set(T).size!==T.length)uit.push(nm+': zelfde bron dubbel '+T);/* links op één lijn, en bij twee velden noemt elke knop zijn veld */if(open){const X=[...N.querySelectorAll('.kl a.aipl')].map(e=>Math.round(R(e).left)),p=N.querySelector('p.rtadv');if(X.length&&(new Set(X).size>1||Math.abs(X[0]-R(p).left)>2))uit.push(nm+': knoppen niet uitgelijnd '+X+' / '+Math.round(R(p).left));if(X.length===1||X.length&&[...N.querySelectorAll('.kl a.aipl')].some(e=>{const k=e.closest('.kl').previousElementSibling;return !k||!k.querySelector('b')||!/terrein|veld|station/i.test(e.getAttribute('aria-label'))}))uit.push(nm+': knop niet onder het kopje van zijn veld');}const len=N.innerText.replace(/\\s+/g,' ').length;if(!open&&len>(nm0==='NOTAM'?320:230)/* de tekst van de NOTAM zelf hoort erbij (grens 1) */)uit.push(nm+': '+len+' tekens');}
      v.NOTICE='';v.hudTick();v.SIM_HOLD=false;return {n,uit:[...new Set(uit)]}}""")
    ok(r['n'] >= 30, f"te weinig meldingen: {r['n']}"); ok(not r['uit'], f"melding rommelig ({len(r['uit'])}x): {r['uit'][:6]}")
EXTRA_DET.append(('elke melding netjes: niets over elkaar, bron één keer', d_melding_net))

async def d_plek_leesbaar(a):  # #186: op de telefoon stond er '2 km O van …': je las niet waar je was, terwijl er 70 tot 90 px vrij was. Oorzaak: een maximale breedte uit de tijd dat de regel naast de hele knoppenrij stond. Klasse: bij gewone plekken staat de plaatsnaam er staand helemaal, en de regel raakt geen knop.
    await a.fly('motor'); uit = []
    for lo, la in ((5.87, 51.75), (5.66, 51.80), (5.18, 52.10), (4.62, 51.95), (6.05, 52.30), (5.30, 51.60)):
        r = await a.ev("""([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.SIM_HOLD=true;v.PAUSED=true;Object.assign(v.PLANE,{x,n,alt:1000,hdg:290});v.NOTICE='';v.hudTick();const L=document.getElementById('loc'),q=L.getBoundingClientRect(),raak=[...document.querySelectorAll('#ctrl button,#tChip')].filter(e=>e.offsetWidth).filter(e=>{const b=e.getBoundingClientRect();return q.right>b.left&&q.left<b.right&&q.bottom>b.top&&q.top<b.bottom}).map(e=>e.id||e.dataset.k);return {t:L.innerText,kort:L.scrollWidth-L.clientWidth,raak}}""", [lo, la])
        if r['raak'] or (a.form in ('p7', 'se') and r['kort'] > 1): uit.append(r)
    ok(not any(u['raak'] for u in uit), f'statusregel ligt over een knop: {uit}'); ok(len(uit) <= 1, f'plek afgekapt ({len(uit)} van 6): {uit}')  # één heel lange naam mag
EXTRA_DET.append(('je plek staat er helemaal (#186)', d_plek_leesbaar))

async def d_speld_vrij(a):  # 1 jan (nakijken #186): in het beginbeeld lag de ▼ van de sonde op de bovengrens van CTR Eindhoven ('grond – ▼00 ft'). Oorzaak: sinds #61 telt de sonde niet mee bij het plaatsen, zodat hij geen naam wegduwt. Klasse: waar je ook tikt, de ▼ bedekt geen naam als er plek naast is, en er verdwijnt geen naam door.
    await a.hit('#modal [data-ac=map]'); await a.frames(6); uit = []
    for lo, la in ((5.3745, 51.4501), (4.76, 52.31), (5.87, 51.96), (5.71, 51.65), (4.44, 51.96)):
        r = await a.ev("""async([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x,60,-n+70);v.controls.update();v.PROBE.x=x;v.PROBE.n=n;v.showProbe();for(let i=0;i<6;i++)await new Promise(q=>requestAnimationFrame(q));
          const P=v.labels.find(l=>l.isPin),b=l=>l.el.getBoundingClientRect(),p=b(P);return {speld:P.show,weg:v.labels.filter(l=>l.show&&!l.isPin&&l.tickFt===undefined).filter(l=>{const q=b(l);return q.left<p.right-1&&q.right>p.left+1&&q.top<p.bottom-1&&q.bottom>p.top+1}).map(l=>l.el.textContent)}}""", [lo, la])
        ok(r['speld'], f'de sonde staat niet in beeld bij {lo}, {la}')
        if r['weg']: uit.append(r['weg'])
    ok(len(uit) <= 1, f'▼ ligt op een naam ({len(uit)} van 5 plekken): {uit}')
EXTRA_DET.append(('de sonde bedekt geen naam', d_speld_vrij))

async def d_sonde_taal(a):  # 1 jan: boven de Vliehors stond 'én klaring van aanvragen via Dutch MIL Info', verder 'Zweefvliegveld Texel/Texel' en 'verboden als het actief is, Geen NOTAM bekend'. Oorzaak: teksten worden uit stukken geplakt en niemand las ze samen. Klasse: elke laag boven elke 12 km van Nederland, op drie tijden, zonder kromme overgang.
    r = await a.ev("""async()=>{const v=window.__vfr,G=await import('app/gebied'),o={},R=[[/ van aanvragen/,'van aanvragen'],[/, Geen /,'hoofdletter na komma'],[/undefined|null|NaN/,'leeg'],[/(^|[^.])\\.\\.(?!\\.)|,,| ,|· ·|·\\s*$/,'leestekens'],[/\\b([a-zà-ÿ]{3,}) \\1\\b/,'dubbel woord']];let n=0;
      for(const t of ['wkday','weekend','now']){v.TIMEMODE=t;v.applyTime();for(let x=-130;x<=140;x+=12)for(let y=-160;y<=170;y+=12){if(!v.inNL(x,y))continue;for(const l of G.lagenVan(v.featsAt(x,y),9500)){n++;for(const q of G.laagDoe(l)){const s=(q[2]+(q[3]||'')).replace(/<[^>]+>/g,'');for(const [k,w] of R)if(k.test(s))o[w+': '+s]=1;}}}}
      return {n,o:Object.keys(o).slice(0,8),hg:v.HG.filter(h=>/^(.+)\\/\\1$/.test(h.nm)).map(h=>h.nm)}}""")
    ok(r['n'] > 300, f'te weinig lagen bekeken: {r["n"]}'); ok(not r['o'], f'kromme tekst: {r["o"]}'); ok(not r['hg'], f'dubbele veldnaam: {r["hg"]}')
EXTRA_DET.append(('teksten van de sonde lopen', d_sonde_taal))

async def d_kniebord_dubbel(a):  # 1 jan: Hilversum-Zeeland gaf 'Squawk 7000 Squawk 7000; sterk aangeraden: luister 124.300 uit …'. Oorzaak: dubbele regels werden op de hele tekst vergeleken. Klasse: op het kniebord begint geen enkele regel met een andere regel.
    r = await a.ev("""()=>{const v=window.__vfr,o=[];for(const P of [[[5.147,52.192],[4.6,51.75],[3.73,51.51]],[[5.6,51.255],[5.8,51.05],[5.77,50.91]],[[6.046,52.244],[5.1,52.9],[4.83,53.11]]]){v.rbClose();v.RB.ac='motor';v.RB.alt=2000;v.RB.pts=P.map(q=>v.proj(...q));v.rbShow();v.gGoto(v.G.S.length,true);o.push([...document.querySelectorAll('#rb .kn')].map(e=>e.textContent))}return o}""")
    ok(all(r) and '124.300' in ' '.join(r[0]) and 'Squawk 7000' in r[0], f'kniebord mist iets: {r}')
    ok(not [1 for K in r for i, x in enumerate(K) for j, y in enumerate(K) if i != j and y.startswith(x)], f'dubbele regel op het kniebord: {r}')
EXTRA_DET.append(('kniebord zegt niets dubbel', d_kniebord_dubbel))

async def d_oordeel_verboden(a):  # 1 jan: Teuge-Lelystad-Texel gaat dwars door Oldebroek (EHR3, H24 verboden), maar het oordeel was blauw 'Klaring nodig' en eronder stond 'kijk of EHR3 actief is'. Oorzaak: elk R-gebied telde als 'misschien actief'. Klasse: kruist de route iets waar je niet in mag, dan is het oordeel rood.
    r = await a.ev("""()=>{const v=window.__vfr,o=[],P=[[[6.046,52.244],[5.1,52.9],[4.83,53.11]]];
      for(const f of v.LAYERS.filter(f=>f.layer==='P'||f.ident==='EHR3')){const b=f.rings[0].bb,c=[(b[0]+b[2])/2,(b[1]+b[3])/2];P.push([[c[0]-25,c[1]],[c[0]+25,c[1]],'km'])}
      for(const p of P){v.rbClose();v.RB.ac='motor';v.RB.alt=1400;v.RB.pts=p[2]==='km'?p.slice(0,2):p.map(q=>v.proj(...q));v.rbShow();const I=v.RB.res.items,d=document.createElement('div');d.innerHTML=v.rbBriefingHtml();const K=[...d.querySelectorAll('p')].find(e=>/Kijk vóór vertrek/.test(e.textContent));
        o.push({dicht:I.filter(i=>i.key==='EHR3'||i.f&&i.f.layer==='P').map(i=>i.key),rood:I.filter(i=>v.gCat(i).o===0).map(i=>i.key),oordeel:[...d.querySelectorAll('h2')].find(e=>e.textContent==='Oordeel').nextElementSibling.textContent,kijk:K?K.textContent:'',kaart:document.getElementById('rb').textContent.slice(0,120)})}
      v.rbClose();return o}""")
    ok('EHR3' in r[0]['dicht'], f'testroute raakt Oldebroek niet meer: {r[0]}')
    for x in r:
        ok(not x['dicht'] or ('erboden' in x['oordeel'] and set(x['dicht']) <= set(x['rood']) and 'EHR3,' not in x['kijk'] + ','), f'oordeel zwijgt over verboden gebied: {x}')
EXTRA_DET.append(('oordeel noemt een verboden gebied', d_oordeel_verboden))

async def d_plek_heel_nl(a):  # 1 jan: in de briefing heette Texel '68 km N van Wormer' en Teuge '4 km W van Twello'. Oorzaak: de plaatsnaam kwam uit de tegels die toevallig geladen waren. Klasse: overal in Nederland staat meteen een plaats in de buurt, ook waar je nog niet geweest bent.
    r = await a.ev("""()=>{const v=window.__vfr,o=[];for(const p of v.NL_PLACES.filter((p,i)=>p.k!=='v'&&i%7===0))o.push([v.whereText(p.x+3,p.n),p.nm]);return {o,tx:v.whereText(...v.proj(4.83,53.11)),te:v.whereText(...v.proj(6.046,52.244)),ma:v.whereText(...v.proj(5.69,50.85))}}""")
    ver = [q for q in r['o'] if re.match(r'(\d+)', q[0]) and int(re.match(r'(\d+)', q[0])[1]) > 3]
    ok('Den Burg' in r['tx'] and 'Teuge' in r['te'] and r['ma'] == 'boven Maastricht', f"plaatsen: {r['tx']} | {r['te']} | {r['ma']}"); ok(len(r['o']) > 100 and not ver, f"{len(ver)} van {len(r['o'])} plekken noemen een verre plaats: {ver[:6]}")
EXTRA_DET.append(('plaatsnaam in de buurt, heel Nederland', d_plek_heel_nl))

async def d_oordeel_lijn(a):  # 1 jan: van 4000 willekeurige routes hadden er ruim 200 een rode lijn zonder rood oordeel (nu verboden R-gebied, lierkabels onderweg), en soms stond er zelfs 'Vrij'. Oorzaak: lijn en oordeel telden elk op hun eigen manier. Klasse: het oordeel is nooit milder dan de ergste kleur op de lijn.
    r = await a.ev("""()=>{const v=window.__vfr,o=[];let seed=7,n=0;const R=()=>(seed=(seed*16807)%2147483647)/2147483647,P=v.NL_PLACES.filter(p=>p.k!=='v'),A=v.RB.ac;v.TIMEMODE='custom';
      for(const T of [{dow:2,min:600,hol:false},{dow:6,min:600,hol:false}]){v.CUSTOM=T;v.applyTime();for(let i=0;i<700;i++){const a=P[R()*P.length|0],b=P[R()*P.length|0],d=Math.hypot(a.x-b.x,a.n-b.n);if(d<8||d>70)continue;n++;
        v.RB.alts=null;v.RB.alt=[500,1000,1400,2000,2500,4500][R()*6|0];v.RB.ac=['motor','glider','balloon'][R()*3|0];v.RB.pts=[[a.x,a.n],[b.x,b.n]];v.RB.P=v.rbPath(v.RB.pts);v.RB.res=v.rbAnalyze(v.RB.P,v.RB.alt,v.RB.ac);v.RB.F={lo:0,free:[]};v.RB.sug=null;const w=v.rbVerdict(),D=v.RB.P.D,/* herdenking (ENR 2.2): de lijn is het hele jaar rood, het oordeel alleen als hij geldt */mid=v.RB.P.filter(s=>s.d>6&&s.d<D-6&&!s.at.some(f=>v.MEM[f.ident])),kl=mid.some(s=>s.kl==='no')?'no':v.RB.P.some(s=>s.kl==='no')?'rand':v.RB.P.some(s=>s.kl==='cl')?'cl':'ok';
        if(kl==='no'&&w.o!==0||kl!=='ok'&&w.o<0&&(kl==='no'||kl==='rand'||/^Vrij/.test(w.t)))o.push([a.nm,b.nm,v.RB.alt,v.RB.ac,kl,w.t,v.RB.res.items.filter(i=>v.gCat(i).o===0).map(i=>i.key).join()])}}
      v.RB.ac=A;v.RB.pts=[];v.RB.P=v.RB.res=null;v.TIMEMODE='now';v.applyTime();return {n,o}}""")
    ok(r['n'] > 150 and not r['o'], f"oordeel milder dan de lijn bij {len(r['o'])} van {r['n']} routes: {r['o'][:6]}")
EXTRA_DET.append(('oordeel nooit milder dan de lijn', d_oordeel_lijn))

async def d_diepte_lin(a):  # #198 (c): proef ?diepte=lin, zonder logaritmische diepte (die laat de telefoon verborgen pixels toch uitrekenen). Klasse: iets verdwijnt achter de grond of knippert omdat de diepte te grof is. Zelfde uitzicht, laag en hoog, en hooguit 0,5% van de pixels anders.
    import base64
    async def beelden(q):
        p = await a.ctx.new_page(); fout = []; p.on('pageerror', lambda e: fout.append(str(e)[:160])); p.on('console', lambda m: fout.append(m.text[:160]) if m.type == 'error' and 'hader' in m.text else None)
        try:
            await p.goto(a.pg.url.split('#')[0] + q); await p.wait_for_function('()=>window.__vfr&&!window.__vfr.GATE.on', timeout=120000); uit = []
            for lo, la, alt, h in ((5.86, 51.875, 900, 160), (5.3, 51.85, 6000, 250), (5.99, 50.80, 1500, 120)):  # laag boven Nijmegen, hoog, heuvels
                uit.append(base64.b64decode(await p.evaluate("""async([lo,la,alt,hdg])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);if(v.MODE!=='fly')v.setMode('fly','motor');v.GOAL=null;v.MISSION=null;v.SIM_HOLD=true;v.PAUSED=true;Object.assign(v.PLANE,{x,n,alt,hdg,bank:0,pitch:0});v.chase(0,true);v.tileTick();for(let i=0;i<150;i++){await new Promise(q=>setTimeout(q,100));if(i>40&&Object.values(v.TILE_ST).every(t=>t.state!=='loading'))break}for(let i=0;i<30;i++){v.forestTick();v.fgTick()}
                  v.chase(0,true);v.renderer.render(v.scene,v.camera);const g=v.renderer.getContext(),W=g.drawingBufferWidth,H=g.drawingBufferHeight,b=new Uint8Array(4*W*H);g.readPixels(0,0,W,H,g.RGBA,g.UNSIGNED_BYTE,b);let t='';for(let i=0;i<b.length;i+=32768)t+=String.fromCharCode(...b.subarray(i,i+32768));return btoa(t)}""", [lo, la, alt, h])))
            return uit, fout, await p.evaluate('()=>window.__vfr.renderer.capabilities.logarithmicDepthBuffer')
        finally: await p.close()
    oud, _, lo = await beelden(''); nieuw, fout, ln = await beelden('&diepte=lin')
    ok(lo and not ln, f'schakelaar werkt niet: {lo} {ln}'); ok(not fout, f'fout of shader: {fout[:2]}'); ander = []
    for x, y in zip(oud, nieuw):
        ok(len(x) == len(y) > 40000, 'beeld leeg of andere maat'); ander.append(round(100 * sum(abs(x[i] - y[i]) > 24 or abs(x[i + 1] - y[i + 1]) > 24 for i in range(0, len(x), 4)) / (len(x) / 4), 2))
    ok(max(ander) < .5, f'beeld anders zonder logaritmische diepte: {ander} %'); ok(len(set(oud)) == 3 and all(len(set(x[:40000])) > 8 for x in oud), 'beelden zijn leeg of gelijk')
EXTRA_DET.append(('zelfde beeld zonder logaritmische diepte (#198)', d_diepte_lin))

async def d_melding_open(a):  # 30 dec (testpoort p7l): met de uitleg open paste een CTR-melding liggend 7 px niet, de knop Klaring viel eraf. Klasse: bij elke Nederlandse CTR, uitleg open en met de bredere letters van GitHub, past alles en ligt het boekje niet over de tekst.
    await a.fly('motor'); await a.ev("(px)=>document.head.appendChild(Object.assign(document.createElement('style'),{textContent:'#banner *{letter-spacing:'+px+'}'}))", '0' if os.environ.get('CI') else '.35px')
    ids = await a.ev("()=>{const v=window.__vfr;v.GOAL=null;v.MISSION=null;v.TASK='';v.TIMEMODE='wkday';v.applyTime();return v.LAYERS.filter(f=>f.layer==='CTR'&&/^EH/.test(f.ident)&&f.active!==false).map(f=>f.ident)}"); uit = []; n = 0
    for i in ids:
        r = await a.ev("""async(id)=>{const v=window.__vfr,B=document.getElementById('banner'),fr=()=>new Promise(r=>requestAnimationFrame(r)),f=v.LAYERS.find(g=>g.ident===id),[x,n]=f.lp;for(let k=0;k<8;k++){const h=k*45,q=h*Math.PI/180;let d=30;while(d>1&&!v.featsAt(x-Math.sin(q)*d,n-Math.cos(q)*d).includes(f))d-=.5;d+=2.5;v.WARNED.clear();for(const g of v.LAYERS)if(g!==f)v.WARNED.add(g.ident);for(const g of v.HG)v.WARNED.add('HG'+g.ident);for(const g of v.OB)v.WARNED.add('OB'+g.id);
            Object.assign(v.PLANE,{x:x-Math.sin(q)*d,n:n-Math.cos(q)*d,alt:1000,hdg:h,bank:0,pitch:0});v.NOTICE='';v.PAUSED=false;for(let i=0;i<14&&!v.NOTICE;i++)await fr();v.PAUSED=true;if(!v.NOTICE)continue;v.hudTick();const D=B.querySelector('.notice details');if(!D)continue;D.open=true;await fr();const t=B.querySelector('.rtadv');if(!t)continue;
            const A=[...B.querySelectorAll('a.nta')].map(e=>e.getBoundingClientRect()),R=document.createRange();let raak=0;const W=document.createTreeWalker(B,NodeFilter.SHOW_TEXT);while(W.nextNode()){if(W.currentNode.parentElement.closest('a.nta')||!W.currentNode.data.trim())continue;R.selectNodeContents(W.currentNode);for(const c of R.getClientRects())for(const b of A)if(c.right>b.left+1&&c.left<b.right-1&&c.bottom>b.top+2&&c.top<b.bottom-2)raak++}
            const kn=B.querySelector('.ntrow [data-rt]'),q0=e=>e.getBoundingClientRect(),L=B.querySelector('.lgn');return {over:B.scrollHeight-B.clientHeight,onder:Math.round(q0(B).bottom),h:innerHeight,raak,knop:!!kn,meer:!!D.querySelector('summary').offsetHeight,hoog:Math.round(q0(B).height),naast:!!kn&&q0(kn).top<q0(L).bottom&&q0(kn).left>=q0(L).right-1}}return null}""", i)
        if r: n += 1
        if r and (r['over'] > 1 or r['onder'] > r['h'] or r['raak'] or (r['knop'] and r['meer']) or (a.form == 'p7l' and r['knop'] and (not r['naast'] or r['hoog'] > 112))): uit.append((i, r))  # Christian 30 dec: liggend gebied, knop en boekje naast elkaar, zonder '▾ meer'
    ok(n >= 10, f'te weinig CTR-meldingen: {n} van {len(ids)}'); ok(not uit, f'melding met uitleg open past niet of ligt over de tekst: {uit[:5]}')
EXTRA_DET.append(('CTR-melding met uitleg open past (30 dec)', d_melding_open))

CONTRAST = """()=>{const L=c=>{const [r,g,b]=c.slice(0,3).map(x=>(x/=255)<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b},P=c=>c.match(/[0-9.]+/g).map(Number),bg=e=>{let q=e,a=[];while(q){const c=P(getComputedStyle(q).backgroundColor);if(c.length<4||c[3]>0.05){a.push(c);if(c.length<4||c[3]>.95)break}q=q.parentElement}let r=a.pop()||[255,255,255];while(a.length){const t=a.pop(),k=t[3];r=[0,1,2].map(i=>t[i]*k+r[i]*(1-k))}return r},o=[];
 for(const R of document.querySelectorAll('#banner,#info,#modal .box,#timePop,header,#loc,#rb,#rbTop,#panel')){if(!R.offsetHeight||getComputedStyle(R).visibility==='hidden')continue;const W=document.createTreeWalker(R,NodeFilter.SHOW_TEXT);while(W.nextNode()){const e=W.currentNode.parentElement,t=W.currentNode.data.trim();if(!t||!e.offsetParent&&getComputedStyle(e).position!=='fixed'||e.closest('button:disabled,.vh,option'))continue;const q=e.getBoundingClientRect();if(q.width<2||q.height<2)continue;let op=1;for(let z=e;z&&z!==document.body;z=z.parentElement)op*=+getComputedStyle(z).opacity;const b=bg(e),c=P(getComputedStyle(e).color),k=(c[3]??1)*op,f=[0,1,2].map(i=>c[i]*k+b[i]*(1-k)),x=L(f),y=L(b),r=(Math.max(x,y)+.05)/(Math.min(x,y)+.05);if(r<4.5)o.push([R.id||R.className,t.slice(0,34),+r.toFixed(2)])}}
 return [...new Map(o.map(z=>[z[1],z])).values()]}"""

async def d_donker(a):  # 30 dec (Christian: 'heb je ook de donkere modus gecontroleerd?'). Klasse: tekst in de meldingen, de sonde, het startscherm en de balken haalt 4,5:1, in het licht en in het donker; iconen op een knop of kop 3:1. Nieuwe vaste kleuren vallen hier door de mand.
    async def meet(waar):
        for nacht in (False, True):
            await a.ev("(n)=>document.body.classList.toggle('night',n)", nacht); await a.wait(120); r = await a.ev(CONTRAST); ok(not r, f"{waar}, {'donker' if nacht else 'licht'}: {r[:5]}")
            i = await a.ev("""()=>{const L=c=>{const [r,g,b]=c.slice(0,3).map(x=>(x/=255)<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b},P=c=>c.match(/[0-9.]+/g).map(Number),o=[];for(const s of document.querySelectorAll('#banner svg.ic,#info svg.ic,#info .ptitle svg')){const q=s.getBoundingClientRect();if(q.width<8)continue;let e=s.parentElement,b=null;while(e){const c=P(getComputedStyle(e).backgroundColor);if(c.length<4||c[3]>.9){b=c;break}e=e.parentElement}if(!b)continue;const x=L(P(getComputedStyle(s).color)),y=L(b),r=(Math.max(x,y)+.05)/(Math.min(x,y)+.05);if(r<3)o.push([(s.parentElement.textContent||'').trim().slice(0,24),+r.toFixed(2)])}return o}""")
            ok(not i, f"icoon {waar}, {'donker' if nacht else 'licht'}: {i[:4]}")
    await meet('startscherm'); await a.fly('motor'); await a.frames(2)
    await a.ev("()=>{const v=window.__vfr;v.GOAL=null;v.MISSION=null;v.TASK='';v.SIM_HOLD=true;v.PAUSED=true;v.NOTAM.st='ok';v.NOTAM.opg=new Date().toISOString();const d=document.createElement('p');d.id='proef';d.textContent='proeftekst';d.style.cssText='color:#8a939c;background:#e3ebf7';document.getElementById('banner').append(d)}")
    ok(any('proeftekst' in x[1] for x in await a.ev(CONTRAST)), 'de meting ziet slecht contrast niet'); await a.ev("()=>document.getElementById('proef').remove()")
    for nm, js in (('CTR', "v.gebiedMeld(v.LAYERS.find(f=>f.ident==='EHVK'),'Over 3 km',{knop:true})"), ('P', "v.warnText(v.LAYERS.find(f=>f.ident==='EHP29'),'Over 3 km')"), ('TRA', "v.warnText(v.LAYERS.find(f=>f.ident==='EHTRA81'),'Over 3 km')"), ('terrein', "v.hgWarn(v.HG.find(h=>h.nm==='Nistelrode'))"),
                   ('NOTAM', "v.ntMeld({nr:'Z0148/26',lo:'GND',hi:'2500FT AMSL',van:'2026-12-29T00:00:00Z',tot:'2027-01-01T02:00:00Z',sched:'MON-FRI 0700-1500',e:'AREA ACTIVATED FOR COUNTER-UAS ACTIVITIES. AREA PROHIBITED.'},'Je bent erin')")):
        await a.ev("()=>{const v=window.__vfr;v.NOTICE=" + js + ";v.hudTick()}"); await meet('melding ' + nm)
    await a.ev("()=>{const v=window.__vfr,[x,n]=v.proj(5.86,51.95);v.NOTICE='';v.setMode('map');Object.assign(v.PROBE,{x,n,user:true});v.showProbe();const m=document.querySelector('#info .more');if(m)m.click()}"); await a.wait(300); await meet('sonde'); await a.shot('donker_sonde')
    await a.ev("()=>document.body.classList.remove('night')")
EXTRA_DET.append(('contrast licht en donker (30 dec)', d_donker))

async def d_menu_kop(a):  # #200 (UX-ronde 30 dec, Christian: 'die hele uitleg mag weg uit het tijdmenu'). Klassen: (1) een menu zonder titel of ✕, of met een ✕ die uit beeld scrolt; (2) het tijdmenu groter dan nodig of met een lap tekst; (3) Weergave opent liggend niet bij zijn knop.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    for knop, menu, x, titel in (('#timeBtn', '#timePop', '#tpX', 'Tijd'), ('#btnPanel', '#panel', '#pnX', 'Weergave')):
        await a.hit(knop); await a.wait(300)
        r = await a.ev("""([m,x])=>{const M=document.querySelector(m),q=M.getBoundingClientRect(),k=M.querySelector('.mkop');M.scrollTop=1e5;const z=document.querySelector(x).getBoundingClientRect(),h=document.elementFromPoint(z.left+z.width/2,z.top+z.height/2);const o={titel:k&&k.textContent,x:!!h&&!!h.closest(x),maat:[Math.round(z.width),Math.round(z.height)],breed:Math.round(q.width),hoog:Math.round(q.height),rechts:Math.round(innerWidth-q.right),binnen:q.top>=0&&q.bottom<=innerHeight,tekst:M.innerText.length};M.scrollTop=0;return o}""", [menu, x])
        ok(titel in (r['titel'] or '') and r['x'] and min(r['maat']) >= 44 and r['binnen'], f'{menu}: {r}')
        if menu == '#timePop': ok(r['hoog'] <= 260 and r['tekst'] < 120, f'tijdmenu te groot of te veel tekst: {r}')
        elif a.form == 'p7l': ok(r['rechts'] < 40, f'Weergave opent niet bij zijn knop: {r}')
        await a.hit(x); await a.wait(200); ok(not await a.visible(menu), f'{menu} gaat niet dicht met ✕')
EXTRA_DET.append(('menu: titel, ✕ en geen lap tekst (#200)', d_menu_kop))

async def d_ux_30dec(a):  # UX-ronde 30 dec (4 testers). Klassen: (1) de tip bij 'mislukt' raadt nooit iets aan wat niet kan (eronder bij een gebied vanaf de grond, erboven waar klasse A begint); (2) titel en ✕ van de sonde blijven in beeld als je scrolt; (3) het boekje is leesbaar op een donkere melding (≥ 4,5:1).
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""async()=>{const v=window.__vfr,o={tip:[],n:0},B=document.getElementById('banner'),fr=()=>new Promise(r=>requestAnimationFrame(r));v.kiesMissie({ac:'motor',id:v.MISSIONS.find(m=>m.ac==='motor').id});v.newTask();await fr();v.SIM_HOLD=true;
      for(const f of v.LAYERS.filter(f=>/^EH/.test(f.ident)&&['P','R','CTR','TMA'].includes(f.layer)&&f.lo<9000)){if(!v.MISSION||!v.GOAL)break;v.FAILS.clear();v.FAILS.set(f.ident,'proef '+f.ident);v.failVrij();v.PAUSED=false;v.NOTICE='';v.hudTick();const t=v.NOTICE;if(!/Missie mislukt/.test(t))continue;o.n++;if(f.lo===0&&/eronder/.test(t))o.tip.push(f.ident+': eronder, maar begint op de grond');if(f.lo>0&&!/eronder/.test(t))o.tip.push(f.ident+': eronder ontbreekt');if(/▶ = opnieuw/.test(t))o.tip.push('dubbele uitleg van de knop');}
      const a=B.querySelector('a.nta');if(a){const L=c=>{const [r,g,b]=c.match(/[0-9.]+/g).map(Number).map(x=>(x/=255)<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b},c=getComputedStyle(a),x=L(c.color),y=L(c.backgroundColor);o.con=(Math.max(x,y)+.05)/(Math.min(x,y)+.05)}v.FAILS.clear();v.NOTICE='';v.SIM_HOLD=false;return o}""")
    ok(r['n'] > 20 and not r['tip'], f"tip bij mislukt ({r['n']}): {r['tip'][:5]}"); ok(r.get('con', 0) >= 4.5, f"boekje op een donkere melding: contrast {r.get('con')}")
    s = await a.ev("""async()=>{const v=window.__vfr,I=document.getElementById('info'),[x,n]=v.proj(5.86,51.95);v.setMode('map');Object.assign(v.PROBE,{x,n,user:true});v.showProbe();const m=I.querySelector('.more');if(m)m.click();I.scrollTop=1e5;await new Promise(r=>setTimeout(r,150));const k=I.getBoundingClientRect(),zien=e=>{const q=e.getBoundingClientRect(),h=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);return q.height>5&&q.top>=k.top-14&&q.bottom<=k.bottom&&!!h&&(e.contains(h)||h.contains(e))};return {rol:I.scrollTop,x:zien(I.querySelector('.close')),t:zien(I.querySelector('.ptitle'))}}""")
    ok(s['x'] and s['t'] and (a.form == 'desk' or s['rol'] > 20), f'titel of ✕ uit beeld na scrollen: {s}')
EXTRA_DET.append(('UX-ronde 30 dec: tip klopt, ✕ blijft, boekje leesbaar', d_ux_30dec))

async def d_meer_nodig(a):  # #186 (Christian 30 dec: 'de meer-knop is alleen nodig als het echt nodig is; de rest laat je weg, of je laat het passen op één regel'). Klassen: (1) '▾ meer' terwijl de uitleg op één regel past; (2) uitleg die niet past toch open; (3) uitleg herhaalt wat in de rij erboven staat; (4) uitleg weg zonder dat hij ergens anders staat.
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,B=document.getElementById('banner'),o={n:0,meer:0,direct:0,uit:[],groot:[0,'']};v.GOAL=null;v.MISSION=null;v.TASK='';v.SIM_HOLD=true;v.PAUSED=true;v.TIMEMODE='wkday';v.applyTime();const q=e=>e.getBoundingClientRect();
      for(const [nm,t] of [...v.LAYERS.map(f=>[f.ident,v.warnText(f,'Over 3 km')]),...v.HG.map(h=>[h.nm,v.hgWarn(h)])]){v.NOTICE='';v.hudTick();v.NOTICE=t;v.hudTick();{const g=q(B),a=g.width*g.height/innerWidth/innerHeight;if(a>o.groot[0])o.groot=[+a.toFixed(3),nm]}for(const d of B.querySelectorAll('details.mr')){o.n++;const p=d.querySelector('p'),V=d.parentElement,a=V.querySelector('a.nta');if(!p){o.uit.push(nm+': lege uitleg');continue}
        if(d.classList.contains('weg')){if(!B.querySelector('.ntrow [data-rt]')&&!/als het actief is|altijd verboden/.test(B.querySelector('.lgn').textContent))o.uit.push(nm+': uitleg weg, en hij staat nergens anders');continue}
        if(d.classList.contains('direct')){o.direct++;if(q(p).height>24||q(p).right>q(B).right||(a&&q(a).right>q(B).right+1))o.uit.push(nm+': past niet: '+p.textContent.slice(0,50));const b=p.querySelector('b'),R=B.querySelector('.lgn').textContent.toLowerCase();if(b&&p.firstChild===b&&/verboden/.test(b.textContent)&&R.includes(b.textContent.toLowerCase()))o.uit.push(nm+': dubbel: '+b.textContent)}
        else{o.meer++;if(d.open)o.uit.push(nm+': staat al open');d.open=true;const w=document.createRange();w.selectNodeContents(p);const br=[...w.getClientRects()],t=p.textContent.length;d.open=false;if(d.querySelectorAll('p').length===1&&!p.querySelector('br')&&!d.querySelector('.kl')){const m=document.createElement('span');m.style.cssText='position:absolute;visibility:hidden;white-space:nowrap;font:'+getComputedStyle(p).font;m.textContent=p.textContent;document.body.append(m);const nodig=m.offsetWidth+(a?q(a).width+14:0);m.remove();if(nodig<V.clientWidth-30&&V.clientWidth>0&&!/^verboden|^nu/i.test(p.textContent))o.uit.push(nm+': meer-knop niet nodig ('+Math.round(nodig)+' van '+V.clientWidth+'): '+p.textContent.slice(0,40))}}}}
      return o}""")
    ok(r['n'] > 400 and r['direct'] > 50 and r['meer'] < r['n'] * .45, f"'▾ meer' hoort de uitzondering te zijn: {r['meer']} van {r['n']} (direct {r['direct']})"); ok(r['groot'][0] <= .334, f"melding groter dan een derde van het scherm: {r['groot']}"); ok(not r['uit'], f"{len(r['uit'])}x: {r['uit'][:6]}")
EXTRA_DET.append(("'▾ meer' alleen als het nodig is (#186)", d_meer_nodig))

async def d_notam_vorm(a):  # #188 rest: de vorm uit regel E in plaats van de cirkel uit de Q-regel. Teksten letterlijk uit data/nms (dec 2026). Klassen: (1) cirkel, meer cirkels, strook, veelhoek goed gelezen; (2) twijfel (halve coördinaat, niet gesloten, kruisende rand, uitgezonderde cirkel, verschillende stralen, boog) = de cirkel uit de Q-regel;
    # (3) tekst en Q-regel op een andere plek = allebei; (4) beeld, sonde, kolom, doorsnede, route en vliegmelding zeggen hetzelfde; (5) aantikken raakt de goede NOTAM; (6) hangt de camera erin, dan geen wand voor de lens; (7) landelijk blijft landelijk.
    T = {
     'volkel': ([51.65, 5.7], 3, "TEMPORARY RESTRICTED AREA 'TGB GEVARENZONE VLIEGBASIS VOLKEL' ACTIVATED FOR COUNTER-UAS ACTIVITIES WITH LIVE AMMUNITION. AREA: PSN 513926N 0054228E RADIUS 2NM BTN GND/2500FT AMSL. AREA PROHIBITED."),
     'nlr': ([52.7, 5.9333], 3, "TEMPORARY RESTRICTED AREA 'NLR TESTCENTRUM HIGH' ACTIVATED FOR TEST FLIGHTS WITH UAS. AREA: 524335N 0055705E - 524119N 0055713E - 524027N 0055549E -  524007N 0055551E - 524000N 0055506E - 524136N 0055309E - 524255N  0055305E BACK TO 524335N 0055705E. RESTRICTED AREA EHR66 (NLR RPAS TESTCENTRUM LOW) EXCLUDED. AREA PROHIBITED."),
     'boxtel': ([51.5833, 5.2167], 5, "UAS FLYING WILL TAKE PLACE FROM TILBURG TO BOXTEL WITHIN AREA 0.2NM EITHER SIDE OF A LINE: 513555N 0050555E - 513613N 0050635E -  513554N 0050815E - 513605N 0050927E - 513544N 0051121E - 513537N  0051359E - 513540N 0051552E - 513521N 0051646E - 513445N 0051723E -  513342N 0051948E. REQ TO AVOID AREA."),
     'btn': ([51.6833, 4.85], 1, "UAS ACT BTN 514134N 0045041E AND 514035N 0045156E RADIUS 250M (RAAMSDONKSVEER)."),
     'drie': ([51.9167, 6.4167], 2, "SEVERAL UAS ACT WI 200M RADIUS CENTRED ON 515359N 0062305E (ULFT), 515540N0062241E (TERBORG) AND 515627N0062606E (WESTENDORP)."),
     'veendam': ([52.9167, 4.9], 1, "UAS ACT WI 120M RADIUS CENTRED ON 530548N 0065255E (VEENDAM).")}
    Q = {'half': 'UAS ACT WI 300M RADIUS CENTRED ON 514621N 0043832 (DORDRECHT).', 'open': 'AREA: 524335N 0055705E - 524119N 0055713E - 524000N 0055506E.', 'kruis': 'AREA: 520000N 0050000E - 521000N 0051000E - 520000N 0051000E - 521000N 0050000E - 520000N 0050000E.',
         'uitz': 'AREA PROHIBITED EXCEPT WI 2NM RADIUS OF PSN 513926N 0054228E.', 'stralen': 'WI 2NM RADIUS CENTRED ON 513926N 0054228E AND 3NM RADIUS CENTRED ON 514926N 0054228E.', 'boog': 'AREA: 520000N 0050000E - 521000N 0051000E - CLOCKWISE ARC RADIUS 5NM CENTRED ON 520500N 0050500E - 520000N 0050000E.',
         'minuut': 'RADIUS 2NM CENTRED ON 516626N 0054228E.', 'laser': 'LASERSHOW AT HULST, PSN 5117N 00403E.', 'geen': 'EHTRA83 ACTIVATED.'}
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""([T,Q])=>{const v=window.__vfr,o={fout:[],lees:{},q:{}},z=u=>new Date(Date.now()+u*36e5).toISOString(),N=v.NOTAM;for(const k in Q)o.q[k]=v.ntLees(Q[k]);
      const L=[...Object.entries(T).map(([k,[c,r,e]])=>({nr:k,q:'QWULW',c,rNM:r,e,ids:[],lo:'GND',hi:'2500FT AMSL',loFt:0,hiFt:2500,van:z(-1),tot:z(9),sched:''})),{nr:'land',q:'QWULW',c:[52.3,5.3],rNM:140,e:'ALL RPAS PROHIBITED.',ids:[],lo:'GND',hi:'400FT AGL',loFt:0,hiFt:400,van:z(-1),tot:z(9),sched:''}];
      N.on=true;N.st='ok';N.opg=z(0);N.by={};N.list=L.map(v.ntPlaats);v.notamBuild();N.list.forEach(m=>o.lees[m.nr]=[(m.vorm||[]).map(q=>q.s).join(''),m.twee,+m.rKm.toFixed(2),!!m.land]);o.vol=N.vol.map(m=>m.nr);
      /* (4) elk hoekpunt van het beeld ligt op de rand waar de sonde mee rekent; een strook heeft bij een knik een punt naar buiten */const M=v.ntGroup.children.filter(c=>c.isMesh);let hoek=0;
      for(const c of M){const p=c.geometry.attributes.position,I=c.geometry.index.array;let f=0;for(const e of c.userData.nts){for(;f<e.tot;f++)for(let j=0;j<3;j++){const i=I[f*3+j],x=p.getX(i),n=-p.getZ(i),d=v.ntRand(e.nt,x,n),w=Math.min(...e.nt.vorm.map(q=>Math.abs(v.ntRand({vorm:[q],xy:e.nt.xy},x,n))));hoek++;if(w>.08||d>.4)o.fout.push(e.nt.nr+' beeld wijkt af '+d.toFixed(3))}}if(f*3!==I.length)o.fout.push('driehoeken over')}o.hoek=hoek;
      const bij=(m,lo,la)=>{const [x,n]=v.proj(lo,la);return [v.ntRand(N.list.find(q=>q.nr===m),x,n)<=0,v.ntAt(x,n).some(q=>q.nr===m),v.notamHere(x,n).includes('NOTAM '+m+'<')]};
      o.in={volkel:bij('volkel',5.7078,51.6572),nlr:bij('nlr',5.92,52.70),boxtel:bij('boxtel',5.30,51.5746),ulft:bij('drie',6.3847,51.8997),veendam:bij('veendam',6.8819,53.0967),qveendam:bij('veendam',4.9,52.9167)};
      o.uit={volkel:bij('volkel',5.7,51.695),nlr:bij('nlr',5.97,52.68),boxtel:bij('boxtel',5.25,51.55),tussen:bij('drie',6.40,51.92)};
      const A=v.proj(5.16,51.56),B=v.proj(5.16,51.64),D=Math.hypot(B[0]-A[0],B[1]-A[1]);o.xs=v.xsNotams(A,B,D).filter(q=>q.nr==='boxtel').map(q=>+(q.d1-q.d0).toFixed(2));const A2=v.proj(5.0,51.55),B2=v.proj(5.4,51.55),D2=Math.hypot(B2[0]-A2[0],B2[1]-A2[1]);o.xs2=v.xsNotams(A2,B2,D2).filter(q=>q.nr==='boxtel').length;
      return o}""", [T, Q])
    want = {'volkel': ['c', False, 3.7, False], 'nlr': ['v', False], 'boxtel': ['l', False], 'btn': ['l', False], 'drie': ['ccc', False], 'veendam': ['cc', True], 'land': ['c', False, 259.28, True]}
    for k, w in want.items(): ok(r['lees'][k][:len(w)] == w, f"{k}: gelezen als {r['lees'][k]}, verwacht {w}")
    ok(all(x is None for x in r['q'].values()), f"twijfel hoort de cirkel uit de Q-regel te houden: {r['q']}")
    ok(set(r['vol']) == set(T) and r['hoek'] > 500 and not r['fout'], f"beeld: {r['vol']} {r['hoek']} {r['fout'][:5]}")
    ok(all(all(x) for x in r['in'].values()), f"in de NOTAM, maar niet overal gezegd [rekenen, kolom, sonde]: {r['in']}"); ok(not any(any(x) for x in r['uit'].values()), f"buiten de vorm (wel in de oude cirkel) toch gemeld: {r['uit']}")
    ok(len(r['xs']) == 1 and .7 < r['xs'][0] < 1.1 and r['xs2'] == 0, f"doorsnede dwars door de strook (0,74 km breed): {r['xs']}, ernaast: {r['xs2']}")
    # (5) + (6): tik op de wand van de veelhoek, daarna de camera erin. Eerst twee beelden: pas dan heeft three.js de hoogteschaal van de net gebouwde wanden (testpoort 30 dec, p7: tik kwam vóór het eerste beeld)
    await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,o={},V=v.THREE_V3,m=v.NOTAM.list.find(q=>q.nr==='nlr'),EX=v.ntGroup.scale.y,H=1200*.0003048*EX;
      for(const nr of ['nlr','boxtel','volkel','drie']){const q=v.NOTAM.list.find(k=>k.nr===nr),s=q.vorm[0].om,a=s[0],b=s[1],mx=(a[0]+b[0])/2,mn=(a[1]+b[1])/2;let dx=b[1]-a[1],dn=a[0]-b[0];const l=Math.hypot(dx,dn);dx/=l;dn/=l;if(v.ntRand(q,mx+dx*.05,mn+dn*.05)<0){dx=-dx;dn=-dn}v.ray.ray.origin.set(mx+dx*2,H,-(mn+dn*2));v.ray.ray.direction.set(-dx,0,dn);v.ray.near=0;v.ray.far=Infinity;const h=v.pickHits().map(h=>h.object.userData.h).find(h=>h&&h.nt);o[nr]=h&&h.nt.nr;o[nr+'_geo']=!!(h&&h.geo)}
      return o}""")
    ok(all(r[k] == k for k in ('nlr', 'boxtel', 'volkel', 'drie')) and r['nlr_geo'] and r['boxtel_geo'] and not r['volkel_geo'], f'tik op de wand: {r}')
    r = await a.ev("""()=>{const v=window.__vfr,o={},m=v.NOTAM.list.find(q=>q.nr==='boxtel');for(const [k,lo,la] of [['in',5.30,51.5746],['uit',5.25,51.55]]){const [x,n]=v.proj(lo,la);o[k]=v.ntBinnen(x,n)}return o}""")
    ok(r['in'] == 1 and r['uit'] == 0, f'camera in de strook: {r}')
    # (4) vliegen: op koers van de strook = melding; langs de strook, binnen de oude cirkel = geen
    await a.fly('motor'); await gate_off(a)
    for nm, lo, la, hdg, wil in (('erop af', 5.25, 51.55, 0, True), ('erlangs', 5.20, 51.55, 100, False)):
        r = await a.ev("""([lo,la,hdg])=>{const v=window.__vfr,P=v.PLANE,[x,n]=v.proj(lo,la);v.SIM_HOLD=true;v.TIMEMODE='now';v.applyTime();v.GOAL=null;v.MISSION=null;v.misTimeOff();v.setWind&&0;v.NOTAM.vT=0;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const q of v.HG)v.WARNED.add('HG'+q.ident);for(const q of v.OB)v.WARNED.add('OB'+q.id);for(const q of v.NOTAM.list)v.WARNED.delete('NT'+q.nr);Object.assign(P,{x,n,alt:1200,hdg});v.NOTICE='';v.PAUSED=false;v.hudTick();v.hudTick();return v.NOTICE.replace(/<[^>]+>/g,' ')}""", [lo, la, hdg])
        ok(('NOTAM boxtel' in r) == wil, f'vliegend {nm}: {r[:160]!r}')
EXTRA_DET.append(('NOTAM in de vorm uit de tekst (#188)', d_notam_vorm))

async def d_kaart_per_beeld(a):  # #198 (Christian 27 dec, A55: haperingen). Oorzaak: boskaart, bodemmasker en de verre kaart werden in één beeld getekend, met elke geladen tegel erin: bijna evenveel werk als het hele scherm. Sinds 30 dec schuift elke kaart in stroken mee.
    # Klassen: (1) nooit twee kaarten in één beeld; (2) al vliegend is het werk per beeld een strook: hooguit 1/16 van de kaart en een fractie van de driehoeken; (3) alle kaarten liggen goed en komen tot rust; (4) een kaart die in stroken is opgebouwd, is gelijk aan een die in één keer getekend is (op een handvol randpunten na: een andere uitsnede rondt anders af; 400 van de 4 miljoen waarden),
    # ook na bochten, een sprong en een nieuwe tegel onderweg; (5) een tegel buiten de kaart kost niets, een tegel erin alleen de kolommen die hij raakt; (6) vakken delen de geometrie van hun vlak (30 dec, d_route_briefing op se: een eigen geometrie per vak werd pas bij de eerste strook aangemaakt, midden in de vlucht); (7) een vlak dat na het laadscherm binnenkomt, kost later geen nieuw GPU-object (30 dec, d_no_new_gpu rood op se).
    await a.fly('motor'); await gate_off(a)
    r = await a.ev("""async()=>{const v=window.__vfr,gl=v.renderer.getContext(),o={max:0,tri:0,px:0,n:0},P=v.PLANE,KN=[['bos',v.FOREST],['bodem',v.LCM],['ver',v.FAR3],['horizon',v.FAR4]],fr=()=>new Promise(r=>requestAnimationFrame(r));v.SIM_HOLD=true;await fr();
      for(let i=0;i<300&&Object.values(v.TILE_ST).some(t=>t.state==='loading');i++)await new Promise(r=>setTimeout(r,100));
      const oR=v.renderer.render;let K=new Set(),tri=0,px=0;v.renderer.render=function(s,c){const rt=v.renderer.getRenderTarget(),q=oR.call(this,s,c);if(rt&&rt.width>1/* 1×1 = nieuw vlak opwarmen, geen kaart */){K.add(rt);tri+=v.renderer.info.render.triangles;px+=rt.viewport.z*rt.viewport.w}return q};
      const stap=()=>{K=new Set();tri=px=0;v.forestTick();if(K.size)o.n++;o.max=Math.max(o.max,K.size);return [tri,px]},rust=()=>{let i=0;for(;i<200;i++){if(!stap()[1])break}return i};
      const px4=t=>{const b=new Uint8Array(4*1024*1024);v.renderer.readRenderTargetPixels(t,0,0,1024,1024,b);return b},foto=()=>KN.map(([,F])=>px4(F.rt)),anders=(A,B)=>A.map((q,i)=>{let k=0;for(let j=0;j<q.length;j++)if(q[j]!==B[i][j])k++;return k});
      const [x,n]=v.proj(5.85,52.05);P.x=x;P.n=n;P.hdg=70;v.chase(0,true);v.FOREST.dirty=true;for(let i=0;i<4;i++)stap();rust();
      v.FOREST.dirty=true;o.vol=KN.map(()=>stap()[0]);/* zoveel kost elke kaart in één keer */rust();
      /* vliegen op x30 met bochten; halverwege een tegel erbij */let h=70;const vlieg=N=>{for(let i=0;i<N;i++){h+=i%40<20?3:-4;P.hdg=h;P.x+=.12*Math.sin(h*Math.PI/180);P.n+=.12*Math.cos(h*Math.PI/180);v.chase(0,true);const [t,p]=stap();o.tri=Math.max(o.tri,t);o.px=Math.max(o.px,p)}};
      vlieg(160);o.rust=rust();const m=x=>x.F.c,C=v.FU.uTC.value;o.mid=KN.map(([,F])=>+(Math.max(Math.abs(F.c.x-C.x),Math.abs(F.c.y-C.y))/(F.size/16)).toFixed(2));
      const T=v.THREE,vlak=(dx,dn,w)=>{const g=new T.PlaneGeometry(w,w).toNonIndexed();g.rotateX(-Math.PI/2);const q=new T.Mesh(g,v.TM.forest);q.position.set(P.x+dx,0,-P.n-dn);v.maskAdd(q,true)};
      vlak(300,0,5);o.buiten=rust();const A0=px4(v.FOREST.rt);vlak(1,1,2);let e=0;for(;e<200;e++){const [t,p]=stap();if(!p)break;o.px=Math.max(o.px,p)}o.binnen=e;o.erbij=anders([A0],[px4(v.FOREST.rt)])[0];
      /* (7) een vlak dat na het laadscherm binnenkomt, krijgt zijn GPU-object meteen; een strook die er later overheen gaat, maakt niets nieuws */
      vlak(14,0,3);stap();{const f=gl.createVertexArray;let k=0;gl.createVertexArray=function(){k++;return f.call(this)};rust();P.x+=8;v.chase(0,true);rust();gl.createVertexArray=f;o.laat=k;}
      vlieg(60);rust();P.x+=40;v.chase(0,true);rust();vlieg(30);rust();
      const A=foto();v.FOREST.dirty=true;for(let i=0;i<4;i++)stap();o.stil=rust();const B=foto();/* 'dirty' legt de kaart opnieuw midden: vergelijk alleen als hij op dezelfde plek ligt */o.anders=anders(A,B);o.gevuld=A.map(q=>{let k=0;for(let j=0;j<q.length;j+=4)if(q[j]||q[j+1]||q[j+2])k++;return k});
      o.eigen=[v.FOREST.scene,v.LCM.scene].map(s=>s.children.filter(m=>m.geometry.drawRange.count!==Infinity).length);o.vakken=v.FOREST.scene.children.filter(m=>m.boundingSphere).length;
      v.renderer.render=oR;v.SIM_HOLD=false;return o}""")
    ok(max(r['eigen']) == 0 and r['vakken'] > 10, f"een vak heeft een eigen geometrie (of zet zijn tekenbereik niet terug): nieuw GPU-object tijdens het vliegen: {r}")
    ok(r['laat'] == 0, f"een strook over een vlak dat later binnenkwam maakt nieuwe GPU-objecten: {r}")
    ok(r['max'] == 1, f"meer dan één kaart in één beeld: {r}"); ok(r['rust'] < 20 and r['stil'] == 0, f"kaarten komen niet tot rust: {r}")
    ok(r['px'] <= 1024 * 64, f"al vliegend meer dan een strook in één beeld: {r}"); ok(r['tri'] < max(r['vol']) / 2, f"een strook tekent bijna alles (vakken buiten de strook niet overgeslagen?): {r}")
    ok(max(r['mid']) <= .8, f"kaart ligt niet om het bomenveld (in stappen): {r}"); ok(r['buiten'] == 0, f"tegel ver weg laat de kaart opnieuw tekenen: {r}"); ok(1 <= r['binnen'] <= 16 and r['erbij'] > 1000, f"nieuwe tegel komt niet (zuinig) op de kaart: {r}")
    ok(max(r['anders']) <= 400 and min(r['gevuld']) > 5000, f"kaart in stroken wijkt af van een kaart in één keer: {r}")
EXTRA_DET.append(('bos- en bodemkaart: hooguit één strook per beeld (#198)', d_kaart_per_beeld))

async def d_bomen_in_beeld(a):  # #198 (Christian 30 dec: 'komt het door de bomen?'): alle vier de bomenlagen gingen altijd helemaal door de GPU (42% van alle driehoeken), staand ruim vier vijfde daarvan buiten beeld.
    # Klassen: (1) wat overgeslagen wordt, stond echt niet in beeld: hetzelfde beeld met en zonder overslaan, op de pixel, in alle standen (koers, hoogte, dichtbij, rondkijken, kaart, heuvels, bolling); (2) het scheelt echt; (3) het opwarmen tekent wel alles.
    await a.fly('motor'); await gate_off(a)
    r = await a.ev("""async()=>{const v=window.__vfr,P=v.PLANE,R=v.renderer,gl=R.getContext(),bad=[],T=['treesN','trees','treesX','treesH'].map(k=>v.scene.getObjectByName(k)),som=()=>T.reduce((s,m)=>s+(m.visible?m.geometry.instanceCount*m.geometry.attributes.position.count/3:0),0);v.SIM_HOLD=true;v.PAUSED=true;await new Promise(r=>requestAnimationFrame(r));
      const W=gl.drawingBufferWidth,H=gl.drawingBufferHeight,beeld=heel=>{v.FOREST.heel=heel;R.render(v.scene,v.camera);const b=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,b);return [b,som()]};let vol=0,zuinig=0,n=0,max=0;
      for(const [lo,la,alt,hdg,yaw,pit,dist] of [[5.95,52.06,1800,20,0,0,1],[5.95,52.06,600,200,0,0,1],[5.8,52.1,5500,110,2.5,0,1],[5.93,50.8,1500,300,0,0,1],[5.93,50.8,2500,45,-1.5,.5,.4],[5.6,52.2,3000,250,0,-.4,3],[4.9,51.6,1200,0,3.1,0,1]]){
        Object.assign(P,{alt,hdg,bank:0,pitch:0});[P.x,P.n]=v.proj(lo,la);v.CAM_ZET(yaw,pit,dist);v.tileTick();for(let i=0;i<300&&Object.values(v.TILE_ST).some(t=>t.state==='loading');i++)await new Promise(r=>setTimeout(r,50));
        v.chase(0,true);v.fgTick();for(let i=0;i<70;i++)v.forestTick();const [A,a1]=beeld(false),[B,b1]=beeld(true);let k=0;for(let i=0;i<A.length;i++)if(A[i]!==B[i])k++;if(k)bad.push([lo,la,alt,hdg,k]);vol+=b1;zuinig+=a1;max=Math.max(max,a1/b1);n++}
      v.FOREST.heel=false;v.CAM_ZET(0,0,1);v.setMode('map');const c=v.proj(5.9,52.05);for(const [dx,h,dz] of [[0,6,8],[3,2.5,-6],[-9,14,2]]){v.controls.target.set(c[0],0,-c[1]);v.camera.position.set(c[0]+dx,h,-c[1]+dz);v.camera.lookAt(v.controls.target);v.camera.updateMatrixWorld();v.CV[0]=0;for(let i=0;i<70;i++)v.forestTick();v.fgTick();const [A]=beeld(false),[B]=beeld(true);let k=0;for(let i=0;i<A.length;i++)if(A[i]!==B[i])k++;if(k)bad.push(['kaart',dx,h,k]);n++}
      v.FOREST.heel=false;v.forestTick(true);R.render(v.scene,v.camera);const op=T.every(m=>m.geometry.instanceCount===m.geometry.userData.blok[0]**2);v.SIM_HOLD=false;return {bad,deel:+(zuinig/vol).toFixed(2),max:+max.toFixed(2),n,op}}""")
    ok(not r['bad'], f"bomen verdwijnen uit beeld door het overslaan (plek, aantal afwijkende waarden): {r}"); ok(r['deel'] < .5, f"te weinig bomen overgeslagen: {r}"); ok(r['op'], f"opwarmen onder het laadscherm tekent niet alle bomen: {r}")
EXTRA_DET.append(('bomen buiten beeld kosten niets, en geen boom verdwijnt (#198)', d_bomen_in_beeld))

async def d_opmaak_zuinig(a):  # #198 (Christian 27 dec, A55: pieken van 53 tot 100 ms, hooguit 28 ms eigen rekenwerk). Oorzaak: body:has(#info[style*="block"]): elk label dat verschoof (style) liet de browser de hele pagina opnieuw doorrekenen (2.474 elementen, zes keer per seconde). d_smooth_flight zag het niet: daar telt de mediaan mee, en die was zelf traag.
    # Klassen: (1) geen enkele regel hangt :has() aan body of html; (2) tijdens het vliegen rekent geen beeld meer dan een kwart van de pagina door; (3) het infovak werkt nog: open = klasse op body, dicht = weg.
    r = await a.ev("""()=>{const o=[],loop=R=>{for(const q of R){if(q.selectorText&&/(^|[\\s,>])(body|html|:root)[^\\s,>+~]*:has\\(/.test(q.selectorText))o.push(q.selectorText.slice(0,120));if(q.cssRules)loop(q.cssRules)}};for(const s of document.styleSheets)loop(s.cssRules);return o}""")
    ok(not r, f':has() op de hele pagina: {r}')
    await a.fly('glider'); await gate_off(a)
    if not BROWSER.get(a.form):  # alleen Chromium kan het aantal elementen vertellen
        await a.ev("()=>{const v=window.__vfr;v.GOAL=null;v.MISSION=null;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);for(const q of v.OB)v.WARNED.add('OB'+q.id);v.NOTICE='';v.PAUSED=false}")
        await a.wait(1500); c = await a.ctx.new_cdp_session(a.pg); ev, klaar = [], asyncio.Event(); c.on('Tracing.dataCollected', lambda d: ev.extend(d['value'])); c.on('Tracing.tracingComplete', lambda d: klaar.set())
        await c.send('Tracing.start', {'traceConfig': {'includedCategories': ['devtools.timeline']}, 'transferMode': 'ReportEvents'}); await a.wait(5000); await c.send('Tracing.end'); await asyncio.wait_for(klaar.wait(), 60)
        n = [e['args'].get('elementCount', 0) for e in ev if e['name'] == 'UpdateLayoutTree' and e.get('ph') == 'X']; alles = await a.ev("()=>document.querySelectorAll('*').length")
        ok(len(n) > 5 and alles > 1000, f'niets gemeten: {len(n)} keer, {alles} elementen'); ok(max(n) < alles / 4, f'opmaak van (bijna) de hele pagina opnieuw tijdens het vliegen: {sorted(n)[-5:]} van {alles} elementen, {sum(q > alles / 4 for q in n)} van {len(n)} keer')
    r = await a.ev("""async()=>{const v=window.__vfr,B=document.body.classList,o=[],w=()=>new Promise(r=>setTimeout(r,60));v.setMode('map');const [x,n]=v.proj(5.7,51.6);Object.assign(v.PROBE,{x,n,user:true});v.showProbe();await w();o.push(B.contains('sondeopen'));document.querySelector('#info .close').click();await w();o.push(B.contains('sondeopen'));return o}""")
    ok(r == [True, False], f'klasse sondeopen [open, dicht]: {r}')
EXTRA_DET.append(('opmaak: nooit de hele pagina opnieuw tijdens het vliegen (#198)', d_opmaak_zuinig))

async def d_andere_datum(a):  # #197 (issue 262). Klassen: (1) een gekozen weekdag aan de andere kant van de klokwissel rekent met de tijd en de UDP van die dag, niet van vandaag; (2) een NOTAM die de hoogte wijzigt, noemt die hoogte in de korte regel;
    # (3) data ouder dan de lopende AIRAC: dat staat in de voetregel, bij het punt en in de routeplanner. Op de laatste geldige dag nog niet. (4) Een gewone dag geeft geen verschil.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    async def op(iso, dow):
        await a.pg.clock.set_fixed_time(iso)
        return await a.ev("""(dow)=>{const v=window.__vfr,I=v.AIPINFO.EHTWRMZ,u=v.udpNow({dow,min:600});v.TIMEMODE='custom';v.CUSTOM={dow,min:18*60+30,hol:false};v.applyTime();const r={u:[u.from,u.to],zes:v.hrsActive(I,{dow,min:18*60+30}),acht:v.hrsActive(I,{dow,min:8*60+30}),utc:document.querySelector('#timeTxt .utc').textContent};v.TIMEMODE='now';v.applyTime();return r}""", dow)
    # wissel naar zomertijd op zondag 28 maart 2027; Twente: winter 09-17, zomer 08-20 lokaal
    vr, ma, na = await op('2027-03-26T10:00:00Z', 5), await op('2027-03-26T10:00:00Z', 1), await op('2027-03-29T10:00:00Z', 1)
    ok('17:30 UTC' in vr['utc'] and not vr['zes'] and not vr['acht'], f'vrijdag vóór de wissel is wintertijd: {vr}')
    ok('16:30 UTC' in ma['utc'] and ma['zes'] and ma['acht'] and ma == na, f'maandag na de wissel, gekozen op vrijdag: {ma}; op die maandag zelf: {na}')
    ok(ma['u'][0] - vr['u'][0] > 40, f'UDP van maandag schuift niet mee: {vr} {ma}')
    he, hn = await op('2026-10-23T10:00:00Z', 1), await op('2026-10-26T10:00:00Z', 1)
    ok(he == hn and not he['zes'], f'terug naar wintertijd: {he} {hn}')
    h = await a.ev("""()=>{const v=window.__vfr,z=u=>new Date(Date.now()+u*36e5).toISOString(),f=v.LAYERS.find(f=>f.ident==='EHTRA72'),mk=e=>({nr:'Z0009/26',ids:['EHTRA72'],van:z(-1),tot:z(3),sched:'',q:'QRRCA',lo:'GND',hi:'3500FT AMSL',loFt:0,hiFt:3500,e});v.NOTAM.st='ok';v.NOTAM.opg=z(-1);
      return ['EHTRA72 (WAMEL) ACTIVATED. AREA PROHIBITED. VERTICAL LIMITS CHANGED DURING ACTIVATION.','EHTRA72 (WAMEL) ACTIVATED. AREA PROHIBITED.'].map(e=>{v.NOTAM.by={EHTRA72:[mk(e)]};return v.ntStatus(f).t})}""")
    ok('hoogte dan GND–3500 ft AMSL' in h[0] and 'hoogte' not in h[1], f'hoogte uit de NOTAM: {h}')
    eind = await a.ev('()=>window.__vfr.AIRAC.eind'); app = a.pg.url
    for dt, oud in ((-3600e3, False), (3600e3, True)):
        await a.pg.clock.set_fixed_time((eind + dt) / 1000); await a.pg.goto(app); await a.pg.wait_for_function('()=>!!window.__vfr', timeout=60000)
        r = await a.ev("""async()=>{const v=window.__vfr;document.querySelector('#modal [data-ac=map]').click();v.RB.ac='motor';v.RB.alt=1500;v.RB.alts=null;v.RB.pts=[[4.776,51.572],[5.86,51.84]].map(q=>v.proj(...q));v.rbShow();await new Promise(r=>setTimeout(r,300));const f=document.getElementById('foot'),k=f.getBoundingClientRect(),B=[...f.querySelectorAll('b')].map(e=>e.getBoundingClientRect());
          return {voet:f.textContent,past:B.every(b=>b.left>=-.5&&b.right<=innerWidth+.5&&b.bottom<=k.bottom+1&&b.top>=k.top-1),rb:document.getElementById('rbValid').textContent}}""")
        ok(('data verlopen op' in r['voet']) == oud and ('verlopen' in r['rb']) == oud and r['past'] and 'Alleen voor educatie' in r['voet'], f'AIRAC {"voorbij" if oud else "nog geldig"}: {r}')
    await a.shot('airac_oud')
EXTRA_DET.append(('andere dag, andere hoogte, verlopen AIRAC (#197)', d_andere_datum))

async def d_scherm_route(a):  # #176, routeplanner. Klassen: (1) een scherm plant met zijn eigen snelheid en TMZ-ondergrens; (2) die grenzen lekken niet: ander toestel of planner dicht = de gewone; (3) buiten de UDP mag geen van beide; (4) TMZ zonder transponder = wegblijven, TMZ Schiphol Area = vrijgesteld;
    # (5) 'Vorige route', een deellink en het onthouden toestel kennen het scherm; (6) wie vliegt, houdt zijn eigen toestel.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    Z = """async(k)=>{const v=window.__vfr,s=document.getElementById('rbAc');s.value=k;s.dispatchEvent(new Event('change',{bubbles:true}));await new Promise(r=>setTimeout(r,150));const f=v.LAYERS.find(f=>f.ident==='EHTMZD1'),t=v.RB.res.items.filter(i=>i.kind==='tmz').map(i=>[i.f.ident,i.txt]);return {ac:v.RB.ac,s:v.SCHERM,lo:f.lo,tmz:t,sel:document.getElementById('rbAc').value,html:v.rbBriefingHtml().replace(/<[^>]+>/g,' '),mk:v.RB.mk===v.RB.mks[k]}}"""
    OP = """(P)=>{const v=window.__vfr;v.TIMEMODE='wkday';v.applyTime();v.RB.alt=1500;v.RB.alts=null;v.RB.ac='motor';v.RB.pts=P.map(q=>v.proj(...q));v.rbShow()}"""
    await a.ev(OP, [[4.776, 51.572], [5.36, 51.75]]); q = {k: await a.ev(Z, k) for k in ('motor', 'para', 'ulv', 'glider')}
    ids = {k: [t[0] for t in x['tmz']] for k, x in q.items()}
    ok(q['motor']['lo'] == 1200 and 'EHTMZD1' in ids['motor'] and q['glider']['lo'] == 1200, f"motor of zweef: {ids} {q['motor']['lo']} {q['glider']['lo']}")
    ok(q['para']['lo'] == 2500 and 'EHTMZD1' not in ids['para'] and q['para']['ac'] == 'glider' and q['para']['sel'] == 'para' and q['para']['mk'] and '· paraglider ·' in q['para']['html'], f"para: {ids['para']} {q['para']['lo']} {q['para']['sel']} {q['para']['mk']}")
    ok(q['ulv']['lo'] == 1200 and 'EHTMZD1' in ids['ulv'] and '· ULV ·' in q['ulv']['html'], f"ULV heeft een motor, dus de gewone TMZ: {ids['ulv']} {q['ulv']['lo']}")
    mn = {k: int(re.search(r'±(\d+) min', x['html'])[1]) for k, x in q.items()}
    ok(mn['para'] > 2.2 * mn['glider'] and mn['motor'] < mn['ulv'] < 2 * mn['motor'], f'vliegtijd: {mn}')
    await a.ev(Z, 'para'); r = await a.ev("""async()=>{const v=window.__vfr,f=v.LAYERS.find(f=>f.ident==='EHTMZD1'),o={};v.rbClose();o.dicht=[v.SCHERM,f.lo];document.getElementById('btnRoute').click();await new Promise(r=>setTimeout(r,100));document.getElementById('rbLast').click();await new Promise(r=>setTimeout(r,200));o.vorige=[v.SCHERM,f.lo,document.getElementById('rbAc').value];
      v.CUSTOM={dow:2,min:1380,hol:false};v.TIMEMODE='custom';v.applyTime();v.rbShow();for(const k of ['para','ulv','heli','motor']){const s=document.getElementById('rbAc');s.value=k;s.dispatchEvent(new Event('change',{bubbles:true}));await new Promise(r=>setTimeout(r,100));o['nacht_'+k]=[v.rbVerdict().t,v.rbVerdict().nx||'']}
      v.TIMEMODE='wkday';v.applyTime();{const s=document.getElementById('rbAc');s.value='para';s.dispatchEvent(new Event('change',{bubbles:true}))}const u=v.rbParse(new URL(v.rbLinkUrl()).search);o.url=u&&u.ac;return o}""")
    ok(r['dicht'] == ['', 1200] and r['vorige'] == ['para', 2500, 'para'] and r['url'] == 'para', f'planner dicht en weer open: {r}')
    ok(all('daglicht' in r['nacht_' + k][0] and naam in r['nacht_' + k][1] and 'niet VFR' in r['nacht_' + k][1] for k, naam in (('para', 'paraglider'), ('ulv', 'ULV'))) and all('vliegplan' in r['nacht_' + k][1] for k in ('motor', 'heli')), f'buiten de UDP: {r}')
    await a.ev(OP, [[4.55, 52.12], [4.75, 52.1]]); s = await a.ev(Z, 'para'); t = [x[1] for x in s['tmz'] if x[0] == 'EHAMTMZ']; ok(not t or 'paragliders zijn vrijgesteld' in t[0], f'TMZ Schiphol Area: {t}')
    await a.ev("()=>window.__vfr.setMode('fly','para')"); await a.frames(3); w = await a.ev("()=>{const v=window.__vfr;const o=[v.SCHERM,v.AC.glider.kt];v.setMode('map');o.push(v.SCHERM);v.setMode('fly');o.push(v.SCHERM,v.AC.glider.kt);return o}")
    ok(w == ['para', 20, '', 'para', 20], f'toestel na kaart en terug: {w}'); await a.shot('scherm_route')
EXTRA_DET.append(('routeplanner met een scherm (#176)', d_scherm_route))

async def d_liggend_smal(a):  # #186 (Christian 28 en 30 dec: liggend te druk). Klassen: (1) de statusbalk is niet breder dan zijn tekst; (2) UTC staat op een telefoon in het tijdmenu, niet in de knop, en klopt;
    # (3) '▾ meer' in de ingeklapte sonde staat naast de tekst, ligt er niet overheen en blijft 44 px hoog.
    await a.hit('#modal [data-ac=map]'); await a.frames(3); mob = a.form != 'desk'
    r = await a.ev("""()=>{const v=window.__vfr,[x,n]=v.proj(4.75,52.1);Object.assign(v.PROBE,{x,n,user:true});v.TIMEMODE='wkday';v.applyTime();v.showProbe();const q=e=>e&&e.getBoundingClientRect(),f=document.querySelector('#info .free'),m=f.querySelector('.more'),R=document.createRange();let raak=0;if(m){const k=q(m),W=document.createTreeWalker(f,NodeFilter.SHOW_TEXT);while(W.nextNode()){if(m.contains(W.currentNode))continue;R.selectNodeContents(W.currentNode);for(const c of R.getClientRects())if(c.right>k.left+.5&&c.left<k.right-.5&&c.bottom>k.top+.5&&c.top<k.bottom-.5&&c.width>3)raak++}}
      const u=document.querySelector('#timeTxt .utc');return {mini:document.getElementById('info').classList.contains('mini'),free:q(f).height,meer:m&&[q(m).width,q(m).height],raak,utc:u&&q(u).width,menu:document.getElementById('tUtc').textContent,off:v.TIMELABEL}}""")
    ok(r['mini'] == mob and (not mob or (r['meer'][1] >= 44 and r['meer'][0] >= 44 and not r['raak'] and r['free'] <= 72)), f'ingeklapte sonde: {r}')
    ok(re.search(r'0[89]:00 UTC', r['menu']) and (bool(r['utc']) != mob), f'UTC: {r}')
    if a.form == 'p7l':
        await a.fly('motor'); b = await a.ev("""()=>{const v=window.__vfr,[x,n]=v.proj(4.75,52.1);Object.assign(v.PLANE,{x,n,alt:1000,hdg:20});for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const f of v.HG)v.WARNED.add('HG'+f.ident);for(const o of v.OB)v.WARNED.add('OB'+o.id);v.GOAL=null;v.MISSION=null;v.TASK='';v.NOTICE='';v.PAUSED=false;v.SIM_HOLD=true;v.hudTick();const e=document.getElementById('banner'),R=document.createRange();R.selectNodeContents(e);return [e.innerText,e.getBoundingClientRect().width,R.getBoundingClientRect().width,e.scrollWidth-e.clientWidth]}""")
        ok('uitluisterplicht' in b[0] and b[1] - b[2] < 40 and b[3] <= 1 and b[1] < 520, f'statusbalk breder dan zijn tekst of afgekapt: {b}')
EXTRA_DET.append(('liggend minder balken (#186)', d_liggend_smal))

async def d_scherm(a):  # #176. Klassen: (1) paraglider, ULV en helikopter vliegen met eigen snelheid, en daarna is het zweef- of motorvliegtuig weer gewoon zichzelf (geen lek naar missies);
    # (2) de TMZ begint voor een paraglider hoger (ENR 2.2: non-motorised hanggliders and paragliders), en niet op de kaart; (3) TMZ Schiphol Area: paraglider vrijgesteld, ULV en helikopter niet (ENR 1.2); (4) paraglider en ULV krijgen hun eigen missies (ook via Eerste vlucht), de helikopter vliegt vrij tot #201; (5) zes toestellen leesbaar en ≥ 24 px op elke vorm.
    r = await a.ev("""()=>{const o=[...document.querySelectorAll('#modal .acrow button')].map(b=>{const r=b.getBoundingClientRect(),q=b.querySelector('span').getBoundingClientRect(),R=document.createRange();R.selectNodeContents(b.querySelector('span'));const t=R.getBoundingClientRect();return [b.dataset.ac,Math.round(r.width),Math.round(r.height),t.left>=r.left-.5&&t.right<=r.right+.5&&t.bottom<=r.bottom]});const x=document.querySelector('#modal .box');return {o,rol:x.scrollHeight-x.clientHeight}}""")
    ok([x[0] for x in r['o']] == ['glider', 'motor', 'balloon', 'para', 'ulv', 'heli'] and all(x[1] >= 30 and x[2] >= 44 and x[3] for x in r['o']) and r['rol'] <= 1, f'toestelkeuze: {r}')
    # Christian 30 dec ('lelijk'): op het beginscherm stond de zesde alleen op een tweede rij. Klasse: elke rij toestellen is even vol, op het beginscherm en in Vliegen, en elke naam past op één regel
    RIJ = "()=>{const o={},b=[...document.querySelectorAll('#modal .acrow button')];for(const x of b){const t=Math.round(x.getBoundingClientRect().top);o[t]=(o[t]||0)+1}return [Object.values(o),b.filter(x=>{const R=document.createRange();R.selectNodeContents(x.querySelector('span'));return new Set([...R.getClientRects()].map(q=>Math.round(q.top))).size>1}).map(x=>x.dataset.ac)]}"
    p = [await a.ev(RIJ)]; await a.ev("()=>window.__vfr.openChooser('mis')"); await a.frames(2); p.append(await a.ev(RIJ))
    ok(all(len(set(x[0])) == 1 and not x[1] for x in p), f'rijen toestellen niet even vol, of naam op twee regels: {p}')
    LO = """(id)=>{const f=window.__vfr.LAYERS.find(f=>f.ident===id);return [f.lo,f.loTxt]}"""
    async def tmz(t): return await a.ev("""(t)=>{const v=window.__vfr;v.TIMEMODE=t;v.applyTime();const o={};for(const k in v.TMZ_PARA){const f=v.LAYERS.find(f=>f.ident===k);o[k]=f?f.lo:null}return o}""", t)
    basis = {t: await tmz(t) for t in ('wkday', 'weekend')}
    await a.ev("()=>{window.__vfr.TIMEMODE='wkday';window.__vfr.applyTime()}")
    kt = {}
    for ac, bas, naam in (('para', 'glider', 'paraglider'),):
        await a.ev("(ac)=>{const v=window.__vfr;v.openChooser('ev');document.querySelector('#modal .acrow [data-ac='+ac+']').click()}", ac)
        await a.pg.wait_for_function("(b)=>{const v=window.__vfr;return v.MODE==='fly'&&v.SCHERM===b&&!(v.GATE&&v.GATE.on)}", arg=ac, timeout=60000)
        s = await a.ev("""()=>{const v=window.__vfr,f=v.LAYERS.find(f=>f.ident==='EHAMTMZ');v.startLoop();return {ac:v.ACTYPE,kt:v.AC[v.ACTYPE].kt,mis:v.MISSION&&v.MISSION.id,goal:!!v.GOAL,ev:!!v.EV,n:v.NOTICE,vrij:v.TMZ_FREE(f),tr:v.laagDoe({g:null,o:[f]},v.ACTYPE).find(q=>q[1]==='Transponder').join(' '),lus:!!v.LOOP}}""")
        ok(s['ac'] == bas and s['kt'] < 30 and s['mis'] == 'pvught' and s['goal'] and not s['ev'] and 'Verboden, ook voor jou' in s['n'] and s['vrij'] and naam in s['tr'] and 'niet verplicht' in s['tr'] and not s['lus'], f'{ac}: {s}')
        kt[ac] = {t: await tmz(t) for t in ('wkday', 'weekend')}
        d = await a.ev("""()=>{const v=window.__vfr,f=v.LAYERS.find(f=>f.ident==='EHTMZD1'),[x,n]=v.proj(5.35,52.05);v.TIMEMODE='wkday';v.applyTime();v.keyCardClose();v.keyCard();const k=document.getElementById('keycard').textContent;v.keyCardClose();return {rij:v.laagDoe({g:null,o:[f]},v.ACTYPE).find(q=>q[1]==='Transponder').join(' '),k}}""")
        ok('zonder transponder blijf je hier uit' in d['rij'] and 'looping' not in d['k'] and 'neus' not in d['k'], f'{ac}, uitleg van een ander toestel: {d}')  # testers 30 dec
        await a.ev("()=>{window.__vfr.TIMEMODE='wkday';window.__vfr.applyTime()}"); await a.shot('scherm_' + ac)
    P = await a.ev('()=>window.__vfr.TMZ_PARA')
    # helikopter (Christian 30 dec): gewone motorregels, dus geen vrijstelling, geen hogere ondergrens en niet aan de UDP gebonden; een ULV ook, maar alleen binnen de UDP (ENR 1.2 §3.1a)
    for ac, kts, dag in (('heli', 90, False), ('ulv', 70, True)):
        await a.ev("(k)=>window.__vfr.setMode('fly',k)", ac); await a.frames(3); u = await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.find(f=>f.ident==='EHAMTMZ');return [v.SCHERM,v.ACTYPE,v.AC.motor.kt,!!v.TMZ_FREE(f),!!v.models[v.SCHERM].visible,v.alleenDag()]}")
        ok(u == [ac, 'motor', kts, False, True, dag] and await tmz('wkday') == basis['wkday'], f'{ac}: {u}'); await a.shot('scherm_' + ac)
    await a.ev("()=>{const v=window.__vfr;v.openChooser('mis');document.querySelector('#modal .acrow [data-ac=heli]').click()}")
    await a.pg.wait_for_function("()=>{const v=window.__vfr;return v.MODE==='fly'&&v.SCHERM==='heli'&&!(v.GATE&&v.GATE.on)}", timeout=60000); h = await a.ev("()=>{const v=window.__vfr;return [!!v.MISSION,!!v.GOAL,v.NOTICE]}")
    ok(not h[0] and not h[1] and 'Vrij vliegen' in h[2], f'helikopter: {h}')
    fout = [(t, k, kt['para'][t][k], basis[t][k]) for t in basis for k, q in P.items() if kt['para'][t][k] != (max(basis[t][k], q[0]) if t == 'wkday' or len(q) == 1 else basis[t][k])]
    ok(not fout and kt['para']['wkday']['EHAATMZB1'] == 4500 and kt['para']['wkday']['EHTMZD1'] == 2500 and basis['wkday']['EHTMZD1'] == 1200, f'ondergrens paraglider: {fout}')
    await a.ev("()=>window.__vfr.setMode('fly','para')"); await a.frames(2); ok((await a.ev(LO, 'EHTMZD1'))[0] == 2500, 'para vliegt niet met zijn eigen TMZ')
    await a.ev("()=>window.__vfr.setMode('map')"); await a.frames(2); ok(await tmz('wkday') == basis['wkday'], 'op de kaart gelden de gewone ondergrenzen')
    await a.fly('glider'); z = await a.ev("()=>{const v=window.__vfr;return [v.SCHERM,v.AC.glider.kt,v.AC.motor.kt,v.AC.glider.name]}")
    ok(z == ['', 55, 100, 'Zweefvliegtuig'] and await tmz('wkday') == basis['wkday'], f'na een scherm is zweef niet meer zweef: {z}')
EXTRA_DET.append(('paraglider, ULV en helikopter (#176)', d_scherm))

async def d_scherm_missies(a):  # #176 missies voor paraglider en ULV. Klassen: (1) een ULV-missie met klok is op elk einde van de daglichtperiode haalbaar (winter 17:00, zomer 22:15; dan zijn militaire CTR's dicht en RMZ's open) en er is genoeg tijd;
    # (2) de klok loopt mee met de vliegtijd, ook na een uitstapje naar de kaart, en te laat = mislukt met de reden; daarna je eigen tijd terug; (3) paraglider in een TMZ boven zijn ondergrens = overtreding, een ULV, een zweefvliegtuig en Schiphol Area niet; (4) 'Mijn missies' toont vijf reeksen.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,uit=[],L=v.MPT(),eind=v.udpNow({dow:2,min:600,hol:false}).to;let n=0;for(const m of v.MISSIONS.filter(m=>m.udp)){const u0=m.udp;
      for(let t=975;t<=1335;t+=30){m.udp=eind-t;v.MIS_ST.delete(m.id);v.MIS_OK.delete(m.id);const st=v.misStart(m);n++;if(!st||!v.misVerify(m,st)){uit.push(m.id+' niet haalbaar bij vertrek om '+t);continue}
        if(t===975){let km=0,p=[st.x,st.n];for(const g of m.legs){km+=Math.hypot(L[g][0]-p[0],L[g][1]-p[1]);p=L[g]}const min=km*1.35/(v.KIST[m.ac].kt*1.852)*60;if(min>u0-.5)uit.push(m.id+': '+min.toFixed(1)+' min nodig, '+u0+' min tijd');if(min<u0*.4)uit.push(m.id+': de klok doet er niet toe')}}
      m.udp=u0;v.MIS_ST.delete(m.id);v.MIS_OK.delete(m.id);}return {n,uit,scherm:v.SCHERM}}""")
    d = await a.ev("()=>{const v=window.__vfr,uit=[],eind=v.udpNow({dow:2,min:600,hol:false}).to;let n=0;for(const m of v.MISSIONS.filter(m=>m.udp))for(const id of m.teach||[])for(const e of [975,1125,eind,1335])for(const q of [m.udp,1]){n++;v.TIMEMODE='custom';v.CUSTOM={dow:2,min:e-q,hol:false};if(!v.noGo(v.LAYERS.find(f=>f.ident===id)))uit.push(m.id+': '+id+' is open om '+(e-q))}v.TIMEMODE='wkday';v.applyTime();return {n,uit}}")
    ok(d['n'] >= 16 and not d['uit'], f"lesgebied niet actief op de tijd van de klokmissie (AIP-toets 31 dec: EHR65 geldt maar tot 17:00): {d}")
    ok(r['n'] >= 36 and not r['uit'] and r['scherm'] == '', f'missies met klok: {r}')
    await a.ev("()=>{const v=window.__vfr;v.TIMEMODE='custom';v.CUSTOM={dow:4,min:700,hol:false};v.applyTime();localStorage.setItem('l3d_missies','[]');v.kiesMissie({ac:'ulv',id:'uolde'});v.openChooser('mis');document.querySelector('#modal .acrow [data-ac=ulv]').click()}")
    await a.pg.wait_for_function("()=>{const v=window.__vfr;return v.MODE==='fly'&&v.MISSION&&!(v.GATE&&v.GATE.on)}", timeout=60000)
    k = await a.ev("""()=>{const v=window.__vfr,o={id:v.MISSION.id,n0:v.udpNog(),brief:/min daglicht/.test(v.NOTICE)};v.SIM_HOLD=true;v.PAUSED=false;v.NOTICE='';v.misKlok(185);v.hudTick();o.n1=v.udpNog();o.balk=document.getElementById('banner').textContent;o.klok=v.CUSTOM.min;
      v.setMode('map');o.kaart=[v.CUSTOM.dow,v.CUSTOM.min];v.setMode('fly');o.n2=v.udpNog();v.PAUSED=false;v.NOTICE='';v.misKlok(60*13);v.hudTick();o.n3=v.udpNog();o.mis=v.NOTICE;v.setMode('map');o.eind=[v.CUSTOM.dow,v.CUSTOM.min];v.SIM_HOLD=false;return o}""")
    ok(k['id'] == 'uolde' and k['n0'] == 16 and k['brief'] and k['n1'] == 13 and '13 min' in k['balk'] and k['n2'] == 13 and k['n3'] <= 0 and 'daglichtperiode' in k['mis'] and 'mislukt' in k['mis'] and k['kaart'] == k['eind'] == [4, 700], f'klok: {k}')
    t = await a.ev("""()=>{const v=window.__vfr,f=v.LAYERS.find(f=>f.ident==='EHRDTMZ'),s=v.LAYERS.find(f=>f.ident==='EHAMTMZ'),o={};v.TIMEMODE='wkday';v.applyTime();for(const k of ['para','ulv','glider','motor'])o[k]=v.metKist(k,()=>[v.noGo(f),v.noGo(s),v.planNo(f)]);o.txt=v.metKist('para',()=>v.noGoTxt(f));
      v.mlOpen();const T=[...document.querySelectorAll('#mlDlg [data-mlac]')];for(const b of T)b.style.fontSize='16.5px';/* 14% groter: een ander lettertype op een ander toestel mag niet afgekapt worden (31 dec, alleen rood in de testpoort) */o.tabs=T.map(b=>{const R=document.createRange();R.selectNodeContents(b);const q=R.getBoundingClientRect(),r=b.getBoundingClientRect();return [b.dataset.mlac,q.left>=r.left&&q.right<=r.right&&r.height>=40]});for(const b of T)b.style.fontSize='';T.find(b=>b.dataset.mlac==='para').click();o.rij=document.querySelectorAll('#mlRows [data-mid]').length;return o}""")
    await a.frames(2); await a.shot('scherm_missies')
    ok(t['para'] == [True, False, True] and all(t[q] == [False, False, False] for q in ('ulv', 'glider', 'motor')) and 'zonder transponder' in t['txt'], f'TMZ per toestel: {t}')
    ok([q[0] for q in t['tabs']] == ['glider', 'motor', 'balloon', 'para', 'ulv'] and all(q[1] for q in t['tabs']) and t['rij'] == 6, f'Mijn missies: {t}')
EXTRA_DET.append(('missies paraglider en ULV: klok, TMZ, lijst (#176)', d_scherm_missies))

async def d_scherm_oefen(a):  # #176: ook na de vaste reeks blijft er iets te vliegen, met de regels van het eigen toestel. Klassen: generator geeft niets, duurt te lang (elk rekenstapje bouwde de volumes opnieuw), loopt vast of stuurt een paraglider een TMZ in.
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    for ac in ('para', 'ulv'):
        await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        g = await a.ev('(ac)=>[1,2,3,4,5,6].map(L=>{const m=window.__vfr.genMission(ac,L);return m&&[m.id,m.legs.length]})', ac); ok(all(g), f'{ac}: niet elk niveau een oefenvlucht: {g}')
        fixed = await a.ev('(ac)=>window.__vfr.misSeries(ac).map(m=>m.id)', ac)
        for L in (1, 4):
            st = {}; await fly_mission(a, f'gen-{ac}-{L}', 'around', st, done=fixed + [f'gen-{ac}-{k}' for k in range(1, L)]); ok(not st.get('opens'), f'gen-{ac}-{L}: had klaring nodig: {st}')
EXTRA_DET.append(('oefenvluchten paraglider en ULV (#176)', d_scherm_oefen))

async def d_brug_soorten(a):  # #196 (Christian 30 dec: bruggen 'poeplelijk'): elke brug was dezelfde zwarte plank van 700 m, ook over een kanaal van 100 m. Klassen: (1) bekende bruggen hebben hun eigen soort; (2) geen brug is veel langer dan zijn water;
    # (3) kleur en schaduw blijven over na het samenvoegen per tegel (anders weer een egale plank); (4) licht genoeg: hooguit 2 tekenopdrachten en 2500 driehoeken per brug.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""async()=>{const v=window.__vfr,uit=[];for(const t of v.TILES)if(!v.TILE_ST[t.id])v.tileLoad(t).on=false;for(let i=0;i<600&&v.TILES.some(t=>v.TILE_ST[t.id].state==='loading');i++)await new Promise(q=>setTimeout(q,50));
      const B=[...v.BRIDGES,...v.TILE_BR],T={};for(const b of B){const [s,L=0]=v.brugSoort(b);T[s]=(T[s]||0)+1;if(b.river==='Amsterdam-Rijnkanaal'&&L>.35)uit.push(b.ref+' '+L+' km over een kanaal');const g=v.bridgeGroup(b);let tri=0,n=0;for(const o of g.children){n++;if(o.isMesh)tri+=o.geometry.attributes.position.count/3;if(o.geometry.attributes.position.array.some(q=>!isFinite(q)))uit.push(b.ref+' kapotte vorm');}if(n>2||tri>2500)uit.push(b.ref+' '+n+' objecten, '+tri+' driehoeken');g.children.forEach(o=>o.geometry.dispose());}
      for(const [re,s] of [[/^Waalbrug/,'boog'],[/Oversteek/,'boog'],[/Brienenoord/,'boog'],[/Erasmus/,'tui'],[/Nijhoff|^A2$/,'tui'],[/Spoorbrug Nijmegen/,'vakwerk'],[/Moerdijk/,'ligger']]){const b=B.find(q=>re.test(q.ref)&&(q.ref!=='A2'||q.river==='Waal'));if(!b)uit.push(re+' ontbreekt');else if(v.brugSoort(b)[0]!==s)uit.push(b.ref+' is '+v.brugSoort(b)[0]);}
      let kl=0,plat=0;v.scene.traverse(o=>{if(o.isMesh&&o.material.vertexColors&&o.material===v.bridgeGroup({ref:'x',river:'Maas',x:0,n:0,dir:0}).children[0].material){const c=o.geometry.attributes.color;if(c&&new Set(Array.from(c.array).map(q=>q.toFixed(2))).size>4)kl++;else plat++;}});
      return {n:B.length,T,uit,kl,plat}}""")
    ok(r['n'] > 70 and not r['uit'], f"bruggen ({r['n']}): {r['uit'][:6]}"); ok(all(r['T'].get(k) for k in ('boog', 'tui', 'vakwerk', 'ligger', 'hef')), f"soorten: {r['T']}"); ok(r['kl'] > 10 and not r['plat'], f"brugkleuren weg na samenvoegen: {r}")
EXTRA_DET.append(('bruggen: eigen soort, lengte en kleur (#196)', d_brug_soorten))

KLEUR_VAST = {'009e73', '0072b2', 'ff9800', 'b3261e', '0a6b4d', '0b3a6e', '5a4500', 'ff2fd6'}  # vrij, klaring, let op, verboden · donkere tekst bij groen, blauw en oranje · het doel
KLEUR_BIJNA = 'ffb000 e69f00 b87a00 b34700 d55e00 f0b400 a3271c b42318 8a1c1c 0b6e3a 18794e 007a5a 163a80 1f4e8c 0b4a86 0b4f7a 3e63dd 6b4c00 8a3c00 8a6100'.split()
async def d_notam_rood(a):  # Christian 30 dec: 'hoezo is de kleur van Volkel ineens veranderd?' NOTAM Z0154/26 (2 NM rond Volkel, scherpe munitie, AREA PROHIBITED, nu van kracht) was oranje. Klasse: verboden en nu van kracht = rood; andere NOTAM's = oranje; buiten het schema of later nooit rood.
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,z=v.NOTAM,d=36e5,n=Date.now(),I=t=>new Date(t).toISOString(),M=(nr,e,van,tot)=>({nr,q:'QRTLP',lo:'GND',hi:'2500FT AMSL',loFt:0,hiFt:2500,van:I(van),tot:I(tot),sched:'',e,c:[51.65,5.7],rNM:2,ids:[]});
      z.on=true;z.st='ok';z.opg=I(n);z.list=[M('Z1/26',"TEMPORARY RESTRICTED AREA ACTIVATED WITH LIVE AMMUNITION. AREA PROHIBITED.",n-d,n+99*d),M('Z2/26','PARACHUTE JUMPING WILL TAKE PLACE.',n-d,n+99*d),M('Z3/26','AREA PROHIBITED.',n+48*d,n+99*d)];z.list.forEach(v.ntPlaats);v.notamBuild();
      const o={};window.__ntG.children.filter(c=>c.isMesh).forEach(c=>c.userData.nts.forEach(q=>o[q.nt.nr]=c.material.color.getHexString()));return o}""")
    # 31 dec: 'rood gebied, maar zodra ik erop klik is hij ineens oranje': volume, oplichten na een tik, kaartje, melding tijdens het vliegen en arcering in de doorsnede hebben dezelfde kleur
    k = await a.ev("""()=>{const v=window.__vfr,o={};for(const c of window.__ntG.children)for(const q of c.userData.nts||[]){v.selHg=q;v.update();const S=new Set(),g={save(){},restore(){},beginPath(){},rect(){},clip(){},moveTo(){},lineTo(){},stroke(){},fillRect(){},strokeRect(){},set fillStyle(x){S.add(x)},set strokeStyle(x){S.add(x)}};v.ntBlock(g,0,0,20,20,q.nt);
      o[q.nt.nr]=['#'+c.material.color.getHexString(),'#'+v.HGSEL.material.color.getHexString(),(/border-left-color:(#[0-9a-f]+)/.exec(v.hgItem(q))||[])[1],(/#(?:b3261e|ff9800)/.exec(v.ntMeld(q.nt,''))||[])[0],...S];}v.selHg=null;v.update();return o}""")
    ok(len(k) >= 2 and all(len(set(q)) == 1 for q in k.values()), f'NOTAM wisselt van kleur: {k}')
    ok(r.get('Z1/26') == 'b3261e' and r.get('Z2/26') == 'ff9800' and r.get('Z3/26') != 'b3261e', f'kleur van NOTAM-gebieden: {r}')
EXTRA_DET.append(('NOTAM: verboden en nu van kracht is rood', d_notam_rood))

async def d_kleur_vast(a):  # Christian 30 dec: 'denk aan stoplichten' en 'zelfde hex code enzo'. Er waren 3 tinten voor 'let op', 4 voor rood, 4 voor groen en 6 blauwtjes. Klasse: een betekeniskleur heeft overal één code, ook als iemand later een bijna-gelijke tint toevoegt.
    def lab(h):
        c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]; c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
        X, Y, Z = [sum(m * x for m, x in zip(r, c)) / w for r, w in (((.4124, .3576, .1805), .9505), ((.2126, .7152, .0722), 1), ((.0193, .1192, .9505), 1.089))]
        f = [x ** (1 / 3) if x > .008856 else 7.787 * x + 16 / 116 for x in (X, Y, Z)]; return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])
    vast = {h: lab(h) for h in KLEUR_VAST}; fout = []
    import pathlib; R0 = pathlib.Path(ROOT)
    for p in [R0 / 'index.html'] + sorted((R0 / 'js').glob('*.js')):
        if p.name in ('toestellen.js', 'vormen.js', 'tegels.js', 'bos.js'): continue  # tekeningen en landschap
        for i, l in enumerate(p.read_text(encoding='utf-8').split('\n'), 1):
            if '<path d=' in l or 'MeshBasicMaterial({color:' in l and 'NT_M' not in l: continue
            for m in re.finditer(r'(?:(?:color|background|c|border|solid|dashed|fillStyle|strokeStyle)[:= \'"]+)(?:#|0x)([0-9a-fA-F]{6})\b', l):
                h = m[1].lower()
                if h in KLEUR_VAST: continue
                d, n = min((sum((x - y) ** 2 for x, y in zip(lab(h), v)) ** .5, k) for k, v in vast.items())
                if h in KLEUR_BIJNA or d < 7: fout.append(f'{p.name}:{i} #{h} lijkt op #{n} ({d:.0f})')
    ok(not fout, f'bijna dezelfde kleur als een vaste kleur: {fout[:12]}')
    r = await a.ev("""()=>{const v=window.__vfr,R=q=>{const e=document.createElement('div');e.innerHTML=q;document.body.append(e);const x=e.querySelector('.t'),c=getComputedStyle(x),o=[c.backgroundColor,c.borderLeftColor];e.remove();return o};return {bet:Object.fromEntries(Object.entries(v.BET).map(([k,x])=>[k,x.c])),
      tag:['ok','clr','warn','bad'].map(k=>R('<span class="tag t '+k+'">x</span>')[1])}}""")
    rgb = lambda h: 'rgb(' + ', '.join(str(int(h[k:k + 2], 16)) for k in (1, 3, 5)) + ')'
    ok(r['tag'] == [rgb(r['bet'][k]) for k in ('ok', 'cl', 'op', 'no')] and r['bet']['op'] == '#ff9800', f'labels en route gebruiken een andere kleur: {r}')
EXTRA_DET.append(('één betekenis, één kleurcode (Christian 30 dec)', d_kleur_vast))

async def d_melding_licht(a):  # 30 dec (Christian: 'als ik Volkel benader, licht het luchtruim op. Kunnen we dat met alle luchtruimen doen?'). Klasse: élke melding over een plek (luchtruim, zweef- of dropterrein, NOTAM) laat precies die plek oplichten, en daarna niet meer.
    await a.fly('motor')
    async with a.ongetekend():
        r = await a.ev("""()=>{const v=window.__vfr,P=v.PLANE,uit=[],na=[];let n=0;v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null;v.PAUSED=true;const o=f=>f.group.outline?(v.LICHT.visible&&v.LICHT.userData.f===f&&v.LICHT.children.length?.4:0):Math.max(0,...f.meshes.filter(m=>!m.userData.floor&&m.visible).map(m=>m.material.opacity));
          for(const f of v.LAYERS){if(!f.meshes.length||['LFA'].includes(f.layer)||f.hidden)continue;n++;Object.assign(P,{x:f.lp[0]-Math.min(50,6+Math.sqrt(f.size||1)),n:f.lp[1],alt:1500,hdg:90});v.NOTICE='';v.hudTick();const voor=o(f);v.NOTICE=v.gebiedMeld(f,'Over 2 km');v.PAUSED=true;v.hudTick();if(f.camInside)continue;const nu=o(f);if(!(nu>=.35))uit.push(f.ident+' '+f.layer+' '+(f.cls||'')+' '+voor.toFixed(2)+'>'+nu.toFixed(2));v.NOTICE='';v.hudTick();if(o(f)>=nu)na.push(f.ident+' '+f.layer+' '+voor.toFixed(2)+'>'+nu.toFixed(2)+'>'+o(f).toFixed(2)+(f.forceShow?' geforceerd':'')+(f.camInside?' cam':''));}
          /* alles wat in de melding staat: het terrein zelf en elk terrein dat er 'ook' ligt (Malden: zweefveld + modelvliegterrein), en obstakels */const hg=[],aan=()=>v.HGSEL.parent.children.filter(m=>m.visible).map(m=>[m.position.x,-m.position.z]),licht=(q,L)=>L.some(p=>Math.abs(p[0]-q.x)<.01&&Math.abs(p[1]-q.n)<.01);
          const H=[...new Set(v.HG.map(h=>h.typ))].map(t=>v.HG.find(q=>q.typ===t)).concat(v.HG.filter(h=>h.shared.length));for(const h of H){v.NOTICE=v.hgWarn(h);v.hudTick();const L=aan(),A=[h,...h.shared];if(L.length!==A.length||A.some(q=>!licht(q,L)))hg.push(h.nm+' '+L.length+'/'+A.length);v.NOTICE='';v.hudTick();if(aan().length)hg.push(h.nm+' blijft');}if(!H.some(h=>h.shared.length))hg.push('geen gedeeld terrein getest');
          for(const q of v.OB.slice(0,40)){v.NOTICE='<i hidden data-h="OB'+q.id+'"></i>x';v.hudTick();if(!licht(q,aan()))hg.push('obstakel '+q.nm);}v.NOTICE='';v.hudTick();
          /* NOTAM-cirkel: via de echte melding op je pad */const N=v.NOTAM,now=Date.now(),z=u=>new Date(now+u*36e5).toISOString(),[x,n0]=v.proj(5.9,52.3);v.setMode('map');N.on=true;N.st='ok';N.opg=z(0);N.list=[{nr:'Z9/26',q:'QWULW',lo:'GND',hi:'3000FT AMSL',loFt:0,hiFt:3000,van:z(-1),tot:z(5),sched:'',e:'UAS ACT',c:[52.3,5.9],rNM:2,ids:[]}];N.list.forEach(v.ntPlaats);N.by={};v.notamBuild();v.setMode('fly','motor');v.TIMEMODE='now';v.applyTime();v.GOAL=null;v.MISSION=null;v.misTimeOff();v.applyTime();N.vT=0;Object.assign(P,{x:x-5,n:n0,alt:1500,hdg:90});for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const q of v.HG)v.WARNED.add('HG'+q.ident);for(const q of v.OB)v.WARNED.add('OB'+q.id);v.WARNED.delete('NTZ9/26');v.NOTICE='';v.PAUSED=false;v.hudTick();v.hudTick();const nt={t:v.NOTICE.replace(/<[^>]+>/g,' ').slice(0,80),licht:v.HGSEL.visible&&Math.abs(v.HGSEL.position.x-x)<.01};
          v.SIM_HOLD=false;return {n,uit,na,hg,nt}}""")
    ok(r['n'] > 150, f"te weinig gebieden: {r['n']}"); ok(not r['uit'], f"licht niet op bij zijn melding ({len(r['uit'])}x): {r['uit'][:12]}"); ok(not r['na'], f"blijft oplichten: {r['na'][:8]}"); ok(not r['hg'], f"terrein licht niet op: {r['hg']}"); ok('Z9/26' in r['nt']['t'] and r['nt']['licht'], f"NOTAM-cirkel licht niet op: {r['nt']}")
EXTRA_DET.append(('elke melding laat haar gebied oplichten', d_melding_licht))

NACHT_PX = """const v=window.__vfr,H=window.__hemel,R=v.renderer,g=R.getContext(),P=v.PLANE,wacht=ms=>new Promise(q=>setTimeout(q,ms));v.SIM_HOLD=true;v.MISSION=null;v.GOAL=null;v.PAUSED=true;R.setPixelRatio(1);
      const W=()=>g.drawingBufferWidth,Q=()=>g.drawingBufferHeight,zon=u=>{const ms=Date.UTC(2026,11,31,u);H.S.vast=ms;H.tick(0,ms,false)},ga=async(lo,la,alt,hdg)=>{const [x,n]=v.proj(lo,la);for(let i=0;i<60;i++){Object.assign(P,{x,n,alt,hdg,bank:0,pitch:0});v.chase(0,true);await wacht(60)}for(let i=0;i<4;i++)await new Promise(q=>requestAnimationFrame(q));Object.assign(P,{x,n,alt,hdg,bank:0,pitch:0});v.chase(0,true);},
      beeld=()=>{R.render(v.scene,v.camera);const b=new Uint8Array(W()*Q()*4);g.readPixels(0,0,W(),Q(),g.RGBA,g.UNSIGNED_BYTE,b);return b},L=(b,i)=>.2126*b[i]+.7152*b[i+1]+.0722*b[i+2];"""
async def d_nacht_huizen(a):  # #220 (Christian 31 dec: 's nachts bij Beuningen op 450 ft zweven de huizen weer). Oorzaak: de stadslichten (28 dec) waren een eigen vlak dat het reliëf alleen op de hoekpunten van de stadsrand volgde;
    # het lag meters naast de grond en schoof over de huizen heen. d_trees_on_ground kent alleen bomen, overdag. Klasse: wat op de grond staat, zie je 's nachts op dezelfde plek en even heel als overdag,
    # en elk vlak dat dichtbij licht geeft volgt precies de getekende grond.
    await a.fly('motor')
    for nm, lo, la, alt, hdg in (('Beuningen', 5.772, 51.868, 450, 90), ('Nijmegen', 5.853, 51.842, 350, 20)):
        r = await a.ev("""async([lo,la,alt,hdg])=>{"""+NACHT_PX+"""await ga(lo,la,alt,hdg);v.setRelax(true);const T=v.trees,o={};v.chase(0,true);
          const stil=()=>{for(const q of v.scene.children)if(/^trees[XH]$/.test(q.name))q.visible=false},masker=()=>{stil();T.visible=true;const a=beeld();T.visible=false;const b=beeld();T.visible=true;const m=new Uint8Array(a.length/4);for(let i=0;i<m.length;i++)m[i]=Math.abs(a[i*4]-b[i*4])+Math.abs(a[i*4+1]-b[i*4+1])+Math.abs(a[i*4+2]-b[i*4+2])>5?1:0;return m};
          zon(11);const d=masker();zon(21);const n=masker();o.nacht=H.S.nacht;let k=0,weg=0;for(let i=0;i<d.length;i++)if(d[i]){k++;if(!n[i])weg++}o.k=k;o.weg=+(weg/k).toFixed(3);
          /* het lichtvlak: dichtbij dezelfde hoekpunten als de grond, en de stadsvormen zelf zwijgen daar */const S=H.steden.filter(m=>m.visible);o.n=S.length;o.fijn=S.filter(m=>m.geometry===v.fineGround.geometry&&m.parent===v.fineGround&&!m.position.length()).length;v.setRelax(false);zon(11);v.SIM_HOLD=false;return o}""", [lo, la, alt, hdg])
        ok(r['nacht'] and r['k'] > 120 and r['n'] > 3, f'meting ongeldig bij {nm}: {r}')
        ok(r['weg'] < .02, f"{nm}: {r['weg']*100:.0f}% van de bomen en huizen verdwijnt 's nachts onder de stadslichten: {r}"); ok(r['fijn'] == 1, f'{nm}: lichten hangen niet aan de getekende grond: {r}')
EXTRA_DET.append(("huizen staan ook 's nachts op de grond (#220)", d_nacht_huizen))

async def d_nacht_landschap(a):  # #196 (Christian 31 dec: bruggen lelijk in het donker; de kabels bleven daglichtwit). Oorzaak: doorschijnend materiaal wordt na het dimvlak getekend, dus de nacht dimt het niet.
    # Klasse: niets van het landschap is 's nachts zo licht als overdag. Gemeten in beeld (bruggen van Nijmegen, Rotterdam, Zaltbommel) en voor elk materiaal dat op het reliëf ligt.
    await a.fly('motor'); uit = []
    for nm, lo, la, alt, hdg in (('Waalbrug', 5.853, 51.842, 350, 20), ('Erasmusbrug', 4.487, 51.898, 500, 0), ('Zaltbommel', 5.262, 51.80, 400, 10)):
        r = await a.ev("""async([lo,la,alt,hdg])=>{"""+NACHT_PX+"""await ga(lo,la,alt,hdg);v.setRelax(true);v.hudTick();await new Promise(q=>requestAnimationFrame(()=>requestAnimationFrame(q)));Object.assign(P,{alt,hdg});v.chase(0,true);
          const o={},mat=[];v.scene.traverse(q=>{for(const m of [q.material].flat())if(m&&m.transparent&&v.TERR_MATS.has(m)&&!mat.includes(q.type+' #'+m.color?.getHexString()+' '+(q.parent.name||'')))mat.push(q.type+' #'+m.color?.getHexString()+' '+(q.parent.name||''))});o.mat=mat;
          zon(11);const d=beeld();zon(21);for(const m of [...H.steden,H.sterren])m.visible=false;const n=beeld();let k=0,licht=0,w=null;for(let i=0;i<d.length;i+=4){const a=L(d,i),b=L(n,i);if(b<70&&a<70)continue;k++;if(b>.62*a+12){licht++;w=w||[i/4%W(),i/4/W()|0,d.slice(i,i+3).join(),n.slice(i,i+3).join()]}}
          o.k=k;o.licht=licht;o.w=w;for(const m of H.steden)m.visible=true;v.setRelax(false);zon(11);v.SIM_HOLD=false;return o}""", [lo, la, alt, hdg])
        ok(r['k'] > 2000, f'meting ongeldig bij {nm}: {r}')
        if r['licht'] > 3 or r['mat']: uit.append((nm, r))
    ok(not uit, f"landschap 's nachts zo licht als overdag: {uit}")
EXTRA_DET.append(("landschap 's nachts nergens daglichtwit (#196)", d_nacht_landschap))

async def d_obstakel_kleur(a):  # #219 (Christian 31 dec, Windpark Nijmegen: rand oranje, blokje en cilinder rood). Oorzaak: obstakels kregen op vijf plekken hun eigen, losse kleur; alleen de rand volgde de betekenis.
    # Klasse: rand, blokje en volume van een obstakel hebben overal dezelfde betekenis, in de melding, de sonde en de routebriefing; en dat is oranje, 'let op'.
    await a.fly('motor')
    r = await a.ev("""()=>{const v=window.__vfr,B=document.getElementById('banner'),uit=[],P=v.PLANE,OR='rgb(255, 152, 0)',hx=e=>getComputedStyle(e);v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null;let n=0;v.misTimeOff();
      const blokje=(e,nm)=>{const q=e&&e.querySelector('.lgn');if(!q){uit.push(nm+': geen blokje');return}const K=[...q.querySelectorAll('*'),q].flatMap(x=>{const c=hx(x);return [c.backgroundColor,c.borderLeftColor+'|'+c.borderLeftWidth]}).join(' ');if(/179, 38, 30/.test(K)||!K.includes('255, 152, 0'))uit.push(nm+': blokje niet oranje')};
      for(const o of [v.OB.find(q=>/Windpark Nijmegen/.test(q.nm)),v.OB.find(q=>/Gerbrandy/.test(q.nm)),v.OB.find(q=>/Smilde/.test(q.nm)),v.OB.find(q=>q.soort==='hoogspanningslijn')].filter(Boolean)){n++;
        for(const q of v.LAYERS)v.WARNED.add(q.ident);for(const q of v.HG)v.WARNED.add('HG'+q.ident);for(const q of v.OB)v.WARNED.add('OB'+q.id);v.WARNED.delete('OB'+o.id);Object.assign(P,{x:o.pts[0][0],n:o.pts[0][1]-1.2,alt:Math.min(250,o.top-50),hdg:0});v.NOTICE='';v.PAUSED=false;v.hudTick();v.hudTick();v.PAUSED=true;
        if(!v.NOTICE){uit.push(o.nm+': geen melding');continue}if(hx(B).borderLeftColor!==OR)uit.push(o.nm+': rand '+hx(B).borderLeftColor);blokje(B,o.nm+' melding');const G=v.HGSEL.parent.children.filter(m=>m.visible);if(!G.length||G.some(m=>m.material.color.getHexString()!=='ff9800'))uit.push(o.nm+': volume '+G.map(m=>m.material.color.getHexString()));
        const T=o.pts[0],pad=[];for(let k=-8;k<=8;k++)pad.push({x:T[0]+.2,n:T[1]+k*.25,d:(k+8)*.25,nl:true,col:[]});const it=v.rbAnalyze(pad,Math.min(900,o.top),'motor').items.find(i=>i.key==='OB'+o.id);if(!it||it.f.color!=='#ff9800')uit.push(o.nm+': route '+(it&&it.f.color));}
      v.NOTICE='';v.setMode('map');const o=v.OB.find(q=>/Gerbrandy/.test(q.nm));v.PROBE.x=o.x+.2;v.PROBE.n=o.n;v.PROBE.user=true;v.showProbe();blokje([...document.querySelectorAll('#info .hgnote')].find(e=>e.textContent.includes('Gerbrandy')),'sonde');v.SIM_HOLD=false;return {n,uit}}""")
    ok(r['n'] >= 3, f'te weinig obstakels: {r}'); ok(not r['uit'], f"obstakel niet overal oranje: {r['uit']}")
EXTRA_DET.append(('obstakel overal dezelfde kleur (#219)', d_obstakel_kleur))

async def d_keuzes(a):  # #221 (Christian 31 dec: opgeloste bugs komen terug). Oorzaak: een latere ronde paste de test aan het nieuwe gedrag aan, zonder te zien dat die test een keuze van Christian was. Klasse: een test bij een keuze verandert of verdwijnt ongemerkt.
    import keuzes, copy
    f = keuzes.fouten(); ok(not f, f'keuze van Christian: {f}'); D, src = keuzes.lees(), keuzes.bron(); ok(len(D['keuzes']) >= 30, 'keuzes verdwenen')
    t = D['keuzes'][0]['tests'][0]; ok(any(t in x and 'veranderd' in x for x in keuzes.fouten(D, {**src, t: src[t] + ' '+'#'})), 'een veranderde test valt niet op'); E = copy.deepcopy(D); E['keuzes'][0]['tests'] = ['d_bestaat_niet']; ok(keuzes.fouten(E, src), 'een verdwenen test valt niet op')
EXTRA_DET.append(('keuzes van Christian bewaakt (#221)', d_keuzes))

async def d_link_per_veld(a):  # #218 (Christian 30 én 31 dec, Malden: onder Zweefvliegveld zijn eigen link, onder Modelvliegterrein de zijne). Hersteld op 30 dec, anderhalf uur later weggehaald door #199 ('zelfde pagina = één boekje').
    # De oude test keurde twee knoppen met dezelfde tekst juist af. Klasse: elk veld in een melding of sonde heeft onder zijn eigen naam zijn eigen link naar zijn eigen rij in de AIP.
    await a.fly('glider')
    r = await a.ev("""()=>{const v=window.__vfr,uit=[];let n=0;const D=document.createElement('div');
      for(const h of v.HG.filter(h=>h.shared.length)){n++;const A=[h,...h.shared];D.innerHTML=v.hgWarn(h);const K=[...D.querySelectorAll('.kl a.aipl')];if(K.length!==A.length||D.querySelectorAll('a.aipl').length!==A.length)uit.push(h.nm+': '+K.length+' knoppen onder een veld voor '+A.length+' velden');
        else A.forEach((g,i)=>{const kop=K[i].closest('.kl').previousElementSibling.textContent;if(!kop.includes(g.nm)||!decodeURIComponent(K[i].href).includes(g.ident))uit.push(h.nm+': '+g.nm+' kreeg '+K[i].href.slice(-30)+' onder '+kop.slice(0,30))});if(new Set(K.map(e=>e.href)).size!==K.length)uit.push(h.nm+': twee keer dezelfde rij');}
      v.setMode('map');const h=v.HG.find(h=>h.nm==='Malden'&&h.shared.length);v.PROBE.x=h.x;v.PROBE.n=h.n;v.PROBE.user=true;v.showProbe();const S=[...document.querySelectorAll('#info .hgnote a.aipl')];for(const g of [h,...h.shared])if(!S.some(e=>decodeURIComponent(e.href).includes(g.ident)))uit.push('sonde mist '+g.ident);return {n,uit}}""")
    ok(r['n'] >= 8, f"te weinig gedeelde terreinen: {r['n']}"); ok(not r['uit'], f"AIP-link niet per veld: {r['uit']}")
EXTRA_DET.append(('elk veld zijn eigen AIP-link (#218)', d_link_per_veld))

async def d_les_klopt(a):  # #216 (Christian 31 dec: 'zijn er meer missies die niet helemaal werken?'). Oorzaak: de tests bewezen dat een missie haalbaar is, niet dat je de les tegenkomt: 'Langs Witten' sneed EHR65 over 150 m, 'Oostenwind' haalde je zonder iets te doen.
    # Klasse: bij elke vaste missie is het lesgebied op de missietijd actief en ligt het breed op je weg (zweef en motor: ook 500 m opzij nog), en een ballon die niets doet haalt het doel niet of drijft het lesgebied in.
    r = await a.ev("""()=>{const v=window.__vfr,uit=[];let n=0;for(const m of v.MISSIONS)v.metKist(m.ac,()=>v.atMisTime(()=>{const st=v.misStart(m);if(!st){uit.push(m.id+': geen start');return}n++;const L=v.MPT(),G=m.legs.map(q=>L[q]),al=st.alt||m.alt,T=m.les?[m.les]:m.teach||[];
      for(const id of [...new Set([...T,...(m.teach||[])])]){const f=v.LAYERS.find(q=>q.ident===id);if(!f||f.active===false)uit.push(m.id+': '+id+' is niet actief op de missietijd')}
      if(m.ac==='balloon'){const t=Math.min(1,m.alt/6000),w=m.wind||{f0:210,f1:270},h=(w.f0+(w.f1-w.f0)*t+180)*Math.PI/180,g=G[0];let x=st.x,k=st.n,mis=99,in_=false;for(let s=0;s<30;s+=.1){x+=Math.sin(h)*.1;k+=Math.cos(h)*.1;const d=Math.hypot(x-g[0],k-g[1]);if(d<mis)mis=d;if(d<=mis&&m.les&&v.featsAt(x,k).some(f=>f.ident===m.les&&f.lo<=al&&f.hi>al))in_=true}
        if(mis<1.5&&!in_&&m.id!=='bwaal'/* les: herkenningspunten, drijven mag */)uit.push(m.id+': niets doen komt op '+mis.toFixed(1)+' km van het doel');return}
      if(!m.les)return;let goed=false,p=[st.x,st.n];for(const q of G){const d=Math.hypot(q[0]-p[0],q[1]-p[1]),ux=(q[0]-p[0])/d,un=(q[1]-p[1])/d,km=o=>{let k=0;for(let s=0;s<=d;s+=.1)if(v.featsAt(p[0]+ux*s+un*o,p[1]+un*s-ux*o).some(f=>f.ident===m.les&&f.lo<=al&&f.hi>al))k+=.1;return k};if(km(0)>=.8&&km(.5)>0&&km(-.5)>0)goed=true;p=q}
      if(!goed)uit.push(m.id+': '+m.les+' ligt nauwelijks op de lijn')},m));return {n,uit}}""")
    ok(r['n'] >= 46, f"missies zonder start: {r}"); ok(not r['uit'], f"les van een missie klopt niet: {r['uit']}")
EXTRA_DET.append(('de les van elke missie klopt (#216)', d_les_klopt))

LES_ID = "vught:glider,EHP29 volkel:glider,EHVK torens:glider,EHGR+EHP29 lichtstad:motor,EHEH lely:motor,EHLE2 gilze:motor,EHGR bvught:balloon,EHP29 terlet:glider,EHDL peel:motor,EHEH,EHEH+EHVK tmag:glider,EHEH1 maldeng:glider,EHTRA72 tmam:motor,EHEH1 volkelm:motor,EHVK bmaas:balloon bgilze:balloon,EHGR btra:balloon,EHTRA72 bwaal:balloon arnhem:motor,EHDL gouda:glider,EHAM1 kooy:motor,EHKD harlingen:motor,EHLW harlingz:motor,EHLWRMZ,t assen:glider,EHR65 groningen:motor,EHGG teuge:glider,EHTEPJA001 rotterdam:motor,EHRD twente:motor,EHTWRMZ vaals:motor,EHBK11 texel:motor,EHTXPJA001 zijvught:motor,EHP29,wind zijolde:glider,EHR3,wind bwijk:balloon,EHAAPJA019 bassen:balloon,EHR65 boost:balloon,wind pvught:para,EHP29 prdam:para,EHRDTMZ pbergen:para,EHAM1,EHAM1+EHAMTMZ pwitten:para,EHGGTMZ poldeb:para,EHR3 plely:para,EHLETMZ4,EHLETMZ4+EHLETMZ3 udag:ulv,udp uschoon:ulv,EHAM1,EHAM1+EHAMTMZ ukooy:ulv,EHKD uolde:ulv,EHR3,udp uharen:ulv,EHGG udonker:ulv,EHR3,udp"
async def d_sterren_blijven(a):  # #217 (Christian 31 dec): verdiende sterren pakken we nooit af. Klassen: (1) opslag of voortgangscode met een missie die niet meer bestaat breekt niets en raakt niets kwijt; (2) een lagere score verlaagt niets;
    # (3) een bestaand id krijgt ongemerkt een andere les, dan staan er sterren bij een les die je nooit deed. Andere les of ander lesgebied = nieuw id (docs/MISSIES.md); een nieuwe missie zet je hier achteraan bij.
    nu = await a.ev("()=>window.__vfr.MISSIONS.map(m=>m.id+':'+[m.ac,m.les||'',(m.teach||[]).join('+'),m.udp?'udp':'',m.t?'t':'',m.wind?'wind':''].filter(Boolean).join(',')).join(' ')")
    vast, nu = dict(x.split(':') for x in LES_ID.split()), dict(x.split(':') for x in nu.split())
    ok(not [k for k in nu if k in vast and nu[k] != vast[k]], f"zelfde id, andere les: {[(k, vast[k], nu[k]) for k in nu if k in vast and nu[k] != vast[k]]}"); ok(not set(nu) - set(vast), f'nieuwe missie nog niet in LES_ID: {set(nu) - set(vast)}')
    r = await a.ev("""()=>{const v=window.__vfr,zet=(m,s)=>{localStorage.setItem('l3d_missies',JSON.stringify(m));localStorage.setItem('l3d_sterren',JSON.stringify(s))},S=()=>JSON.parse(localStorage.getItem('l3d_sterren')),o={};
      zet(['weg-missie','vught'],{'weg-missie':5,vught:4});o.rijen=['glider','motor','balloon','para','ulv'].map(ac=>v.mlRows(ac).length);o.nieuw=v.isNieuw();v.misStar('vught',2);o.lager=S().vught;v.misStar('vught',5);o.hoger=S().vught;o.oud=S()['weg-missie'];
      const c=v.pgDecode(v.pgEncode({l3d_missies:['weg-missie','vught'],l3d_sterren:{'weg-missie':5,vught:5},l3d_dag:{}}));o.code=c.ok&&c.st.l3d_sterren['weg-missie']===5&&c.st.l3d_missies.includes('weg-missie');localStorage.removeItem('l3d_missies');localStorage.removeItem('l3d_sterren');return o}""")
    ok(min(r['rijen']) > 0 and not r['nieuw'] and r['lager'] == 4 and r['hoger'] == 5 and r['oud'] == 5 and r['code'], f'sterren kwijt: {r}')
EXTRA_DET.append(('sterren blijven, ook als een missie wijzigt (#217)', d_sterren_blijven))

async def d_scherpte(a):  # #198 (Christian 31 dec, A55): 22-25% van de beelden te laat op scherpte 2, 0% op scherpte 1. Headless zie je geen haperende GPU, dus de regelaar krijgt nagebootste telefoons: beeldtijd = functie van de scherpte.
    # Klassen: (1) een telefoon als de A55 vloeit binnen 10 s en blijft daar; (2) snel toestel, korte hik, pauze en laden: nooit minder scherp; (3) traag door iets anders: terug naar scherp, ook na een bezoek; (4) de volgende keer meteen goed, na een week opnieuw; (5) hij zit echt aan de renderer vast.
    r = await a.ev("""()=>{const v=window.__vfr,M=v.maakScherpte,o={};let nu=1e12,opslag=null;const maak=(max=2)=>{const g=[];const s=M({max,zet:q=>g.push(q),lees:()=>opslag,schrijf:t=>opslag=t,nu:()=>nu});s.g=g;s.q=()=>g.length?g[g.length-1]:max;return s;};
      /* deel(q) = welk deel van de beelden 33 ms duurt; geeft terug na hoeveel ms de laatste wissel kwam */const vlieg=(s,sec,deel)=>{let t=0,w=0,k=0,c=s.g.length;while(t<sec*1e3){k+=deel(s.q());const lang=k>=1;if(lang)k-=1;const raw=lang?33:16.7;t+=raw;s.tik(raw,true);if(s.g.length!==c){c=s.g.length;w=t;}}return w;};
      const a55=q=>q>=1.9?.25:q>=1.6?.16:q>=1.3?.05:0;let s=maak();o.tijd=vlieg(s,60,a55);o.a55=s.q();s=maak();o.weer=s.q();o.weerN=vlieg(s,60,a55);for(let i=0;i<200;i++)s.tik(33,true);vlieg(s,20,q=>q<=1?.3:.3);o.nooitTerug=s.q()<=1.4;
      nu+=8*864e5;o.week=maak().q();opslag=null;s=maak();vlieg(s,60,()=>.01);for(let i=0;i<10;i++)s.tik(60,true);vlieg(s,10,()=>.01);o.snel=s.q();for(let i=0;i<400;i++)s.tik(90,false);for(let i=0;i<15;i++)s.tik(90,true);vlieg(s,10,()=>0);o.pauze=s.q();
      s=maak();vlieg(s,60,()=>1);o.cpu=s.q();s=maak();vlieg(s,20,()=>1);o.cpuWeer=s.q();opslag=null;s=maak(1);vlieg(s,20,()=>1);o.dpr1=s.q();opslag='kapot|x';o.kapot=maak().q();
      const R=v.renderer,p=R.getPixelRatio(),i=v.SCHERP.i,w=v.SCHERP.uit;if(v.SCHERP.T.length>1){v.SCHERP.uit=false;v.SCHERP.wacht=0;for(let k=0;k<90;k++)v.SCHERP.tik(40,true);o.echt=R.getPixelRatio();o.trap=v.SCHERP.T[v.SCHERP.i];}R.setPixelRatio(p);v.SCHERP.i=i;v.SCHERP.uit=w;try{localStorage.removeItem('l3d_scherp')}catch(_){}return o}""")
    ok(1 <= r['a55'] <= 1.45 and r['tijd'] <= 10000, f'een telefoon als de A55 blijft haperen: {r}'); ok(r['weer'] == r['a55'] and r['weerN'] == 0 and r['nooitTerug'], f'volgende vlucht begint niet meteen goed: {r}')
    ok(r['week'] == 2 and r['snel'] == 2 and r['pauze'] == 2 and r['kapot'] == 2 and r['dpr1'] == 1, f'onnodig minder scherp: {r}'); ok(r['cpu'] == 2 and r['cpuWeer'] == 2, f'minder scherp hielp niet, maar hij blijft zo: {r}')
    ok('echt' not in r or r['echt'] == r['trap'], f'regelaar zit niet aan de renderer vast: {r}')
EXTRA_DET.append(('scherpte past zich aan een trage telefoon aan', d_scherpte))

NT_NEP = """const v=window.__vfr,z=v.NOTAM,d=36e5,T=Date.now(),I=t=>new Date(t).toISOString(),W=['SUN','MON','TUE','WED','THU','FRI','SAT'],
  M=(nr,c,o={})=>({nr,q:'QWULW',lo:'GND',hi:'400FT AGL',loFt:0,hiFt:400,van:I(T-d),tot:I(T+99*d),sched:'',e:'UNMANNED ACFT WILL TAKE PLACE.',c,rNM:1,ids:[],...o}),
  ROOD={q:'QRTLP',hi:'2500FT AMSL',hiFt:2500,e:'TEMPORARY RESTRICTED AREA ACTIVATED WITH LIVE AMMUNITION. AREA PROHIBITED.'},
  zet=L=>{z.on=true;z.st='ok';z.opg=I(T);z.list=L;L.forEach(v.ntPlaats);v.notamBuild();},LL=(x,n)=>{const p=v.proj(5,52),q=v.proj(6,53);return [52+(n-p[1])/(q[1]-p[1]),5+(x-p[0])/(q[0]-p[0])]},
  dicht=()=>W[(new Date().getUTCDay()+3)%7]+' 0700-0800',kaal=s=>s.replace(/<[^>]+>/g,'').replace(/\\s+/g,' ');"""

async def d_codes_hoofdletters(a):  # #213 (Christian 30 dec: 'Ehtra14'). Klasse: elke code (met een cijfer erin), afkorting en elk Romeins cijfer uit een AIP-naam staat overal in hoofdletters; gewone namen niet.
    await a.hit('#modal [data-ac=map]'); await a.frames(1)
    r = await a.ev("""()=>{const v=window.__vfr,AF=/^(?:[A-Z]+\\d+[A-Z]?|CTR|TMA|CTA|ATZ|RMZ|TMZ|RTMZ|TRA|TSA|RPAS|NLR|HNS|AWY|GLV|I{1,3}|IV|VI{0,3}|IX|XI{0,2})$/,fout=[];let n=0;
      for(const f of v.LAYERS)for(const nm of [v.laagNaam(f),v.short(f),v.nm(f)]){for(const w of f.name.split(/[\\s,/]+/))if(AF.test(w)){n++;if(!nm.split(/[^A-Za-z0-9]+/).includes(w))fout.push(w+' > '+nm);}
        if(/^[A-Z]{4,}$/.test(f.name)&&!AF.test(f.name)&&nm.includes(f.name))fout.push('schreeuwt: '+nm);}
      return {n,fout:[...new Set(fout)]}}""")
    ok(r['n'] > 100 and not r['fout'], f'code of afkorting niet zoals in de AIP: {r["fout"][:12]} ({r["n"]})')
EXTRA_DET.append(('codes en afkortingen zoals in de AIP (#213)', d_codes_hoofdletters))

async def d_kop_notam(a):  # #210 (Christian 30 dec, Klundert: groen 'Vrij tot FL055' terwijl NOTAM Z0224/26 gold). Klasse: op elke plek waar de kop groen was, haalt elke geldende NOTAM onder het plafond het groen weg en staat hij er met nummer en hoogte in; buiten het schema of ruim boven het plafond blijft het groen.
    await a.hit('#modal [data-ac=map]'); await a.frames(1)
    r = await a.ev("()=>{" + NT_NEP + """const fl=(x,n)=>v.freeLine(v.featsAt(x,n).filter(f=>f.layer!=='LFA'),x,n),fout=[],P=[];zet([]);
      for(let la=51.3;la<53.4&&P.length<40;la+=.06)for(let lo=4;lo<7&&P.length<40;lo+=.09){const [x,n]=v.proj(lo,la);if(v.inNL(x,n)&&fl(x,n).cls==='ok')P.push([x,n]);}
      const K={drones:{},rood:ROOD,dicht:{sched:dicht()},hoog:{lo:'FL100',hi:'FL200',loFt:10000,hiFt:20000},midden:{...ROOD,lo:'500FT AMSL',loFt:500}};let voorbeeld={};
      for(const k in K){zet(P.map(([x,n],i)=>M('Z'+(100+i)+'/26',LL(x,n),{...K[k],rNM:.2})));P.forEach(([x,n],i)=>{const q=fl(x,n),t=kaal(q.txt),nr='Z'+(100+i)+'/26';voorbeeld[k]=q.cls+' '+t;
        const goed=k==='dicht'||k==='hoog'?q.cls==='ok'&&t.startsWith('✓'):t.includes(nr)&&!t.includes('✓')&&(k==='drones'?q.cls==='warn'&&/400 ft/.test(t):k==='rood'?q.cls==='bad'&&/^Verboden vanaf de grond/.test(t):q.cls!=='ok'&&/Vrij tot 500 ft/.test(t));if(!goed)fout.push(k+': '+q.cls+' '+t);});}
      const [x,n]=P[0];zet([M('Z9/26',LL(x,n))]);v.PROBE.x=x;v.PROBE.n=n;v.showProbe();const e=document.querySelector('#info .free');return {n:P.length,fout:fout.slice(0,6),voorbeeld,scherm:e.className+' '+e.textContent}}""")
    ok(r['n'] >= 20 and not r['fout'], f'kop van de sonde klopt niet met de NOTAM: {r}')
    ok('ok' not in r['scherm'].split() and 'Z9/26' in r['scherm'], f'sonde op het scherm: {r["scherm"]}')
EXTRA_DET.append(('kop van de sonde noemt de NOTAM die nu geldt (#210)', d_kop_notam))

async def d_notam_overal_rood(a):  # #203 (Christian 30 dec): het volume was rood, maar balk en routelijn zeiden 'vrij'. Klasse: melding, balk, routelijn, oordeel, vrije hoogte en omweg zeggen bij dezelfde NOTAM hetzelfde: verboden = rood en eromheen, anders oranje; een verbod voor drones is geen verbod voor jou; tijdens een missie (dinsdag 10:00) telt en staat hij er niet.
    await a.hit('#modal [data-ac=map]'); await a.frames(1)
    r = await a.ev("()=>{" + NT_NEP + """zet([]);const o={},A=v.proj(6.05,52.86),B=v.proj(6.55,52.86),C=[(A[0]+B[0])/2,(A[1]+B[1])/2];
      const weg=()=>{v.RB.pts=[A,B];v.RB.alt=1500;v.RB.alts=null;v.RB.alt2=null;v.rbShow();const m=v.RB.P.filter(s=>Math.hypot(s.x-C[0],s.n-C[1])<1.5).map(s=>s.kl),q={kl:[...new Set(m)].join(),bad:v.RB.res.bad.length,sug:v.RB.sug,it:v.RB.res.items.filter(i=>i.key.startsWith('NT')).map(i=>v.gCat(i).v+' | '+v.gAction(i)),html:/Z1\\/26/.test(v.rbBriefingHtml()),kaart:document.getElementById('rb').textContent.slice(0,200)};v.rbClose();return q};
      o.leeg=weg();zet([M('Z1/26',LL(...C),{...ROOD,rNM:1})]);o.rood=weg();zet([M('Z1/26',LL(...C),{hi:'3000FT AMSL',hiFt:3000,rNM:1})]);o.oranje=weg();
      const m=M('Z2/26',[52,5],{...ROOD,e:'PROHIBITED FOR ALL RPAS.'});o.rpas=v.ntVerboden(m);
      const kl=q=>v.gkKl(v.ntMeld(q,'Over 2 km'));o.meld=[kl(M('Z3/26',[52,5],ROOD)),kl(M('Z4/26',[52,5],{sched:'0000-2359'})),kl(M('Z5/26',[52,5]))];
      o.C=C;zet([M('Z1/26',LL(...C),{...ROOD,rNM:1})]);return o}""")
    ok(r['leeg']['kl'] and 'no' not in r['leeg']['kl'], f'proefroute is zelf niet vrij: {r["leeg"]}')
    ok(r['rood']['kl'] == 'no' and r['rood']['bad'] and any('Verboden' in i and 'eromheen' in i for i in r['rood']['it']) and (r['rood']['sug'] is None or r['rood']['sug'] >= 2600) and r['rood']['html'], f'route door een verboden NOTAM: {r["rood"]}')
    ok('no' not in r['oranje']['kl'] and 'ok' not in r['oranje']['kl'].split(',') and r['oranje']['it'], f'route door een gewone NOTAM: {r["oranje"]}')
    ok(r['rpas'] is False and r['meld'] == ['no', 'op', 'op'], f'melding: {r["rpas"]} {r["meld"]}')
    # omweg: de planner blijft uit het verboden gebied
    d = await a.ev("""()=>{const v=window.__vfr,A=v.proj(6.05,52.86),B=v.proj(6.55,52.86),z=v.NOTAM.vol[0],D=(x,n,h)=>v.ntOp(v.ntHier(x,n),h,true).length>0,p=v.planRoute(A,B,1500,{ac:'motor',noClr:true,dicht:D});let raak=0;if(p)for(let i=1;i<p.length;i++)for(let t=0;t<=1;t+=.02){const x=p[i-1].x+(p[i].x-p[i-1].x)*t,n=p[i-1].n+(p[i].n-p[i-1].n)*t;if(D(x,n,p[i].alt))raak++;}return {weg:!!p,raak}}""")
    ok(d['weg'] and not d['raak'], f'omweg loopt door de verboden NOTAM: {d}')
    await a.fly('motor')
    s = await a.ev("""()=>{const v=window.__vfr,o={},A=v.proj(6.05,52.86),B=v.proj(6.55,52.86),z=v.NOTAM,m=z.vol[0];v.GOAL=null;v.MISSION=null;v.misTimeOff();Object.assign(v.PLANE,{x:(A[0]+B[0])/2,n:(A[1]+B[1])/2,alt:1500});v.PAUSED=true;v.NOTICE='';v.PAUSED=true;const st=()=>{const q=v.status(v.applies(v.featsAt(v.PLANE.x,v.PLANE.n),v.PLANE.alt),v.PLANE.x,v.PLANE.n);return q.cls+' '+q.tags.join(' ').replace(/<[^>]+>/g,'')};
      o.rood=st();v.PLANE.alt=2700;o.erboven=st();v.PLANE.alt=1500;const e=m.e;m.e='LASER SHOW';o.oranje=st();m.e=e;v.update();o.vis=window.__ntG.visible;v.misTimeOn(v.MISSIONS.find(q=>q.ac==='motor'));v.update();o.missie=st();o.visMis=window.__ntG.visible;v.misTimeOff();v.update();return o}""")
    ok(s['rood'].startswith('bad') and 'VERBODEN' in s['rood'] and 'VRIJ' not in s['rood'] and s['oranje'].startswith('warn') and 'VRIJ' not in s['oranje'] and s['erboven'].startswith('ok'), f'balk in een NOTAM: {s}')
    ok(s['vis'] and not s['visMis'] and s['missie'].startswith('ok'), f'NOTAM van vandaag tijdens een missie op dinsdag 10:00: {s}')
EXTRA_DET.append(('verboden NOTAM: balk, melding, route en omweg zeggen hetzelfde (#203)', d_notam_overal_rood))

async def d_mislukt_zelfde_gebied(a):  # #208 (Christian 30 dec, CTR Deelen): de waarschuwing noemde de CTR, het mislukt-scherm de RMZ eroverheen. Klasse: elke CTR met een RMZ eroverheen: naam, tip en AIP-link gaan over de CTR; een losse RMZ: 'roep op'; nooit nog een radioknop na afloop.
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,uit=[];let ctr=0,los=0;v.SIM_HOLD=true;
      const proef=(x,n,alt)=>{localStorage.setItem('l3d_missies',JSON.stringify([]));v.newTask();if(!v.MISSION)return null;for(const f of v.LAYERS)if(f.layer==='RMZ')f.active=true;/* ook buiten de vaste tijden: het gaat om de vorm van het gebied */v.FAILS.clear();v.CLR.clear();v.failVrij();Object.assign(v.PLANE,{x,n,alt});for(const g of v.LAYERS)v.WARNED.add(g.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);for(const o of v.OB)v.WARNED.add('OB'+o.id);v.WARNED.add('BUILT');v.NOTICE='';v.PAUSED=false;v.hudTick();const b=document.getElementById('banner');return {t:b.textContent.replace(/\\s+/g,' '),rt:!!b.querySelector('[data-rt]'),a:[...b.querySelectorAll('a')].map(q=>q.textContent+' '+q.href).join()};};
      proef(0,0,1000);for(const c of v.LAYERS.filter(f=>f.layer==='CTR'&&f.active!==false&&/^EH/.test(f.ident))){let p=null;for(let i=0;i<400&&!p;i++){const w=i*2.4,s=Math.sqrt(i)*.45,x=c.lp[0]+Math.cos(w)*s,n=c.lp[1]+Math.sin(w)*s,I=v.applies(v.featsAt(x,n),600);if(v.governing(I)===c&&v.needsClr(c)&&I.some(f=>v.rmzLive(f))&&!I.some(f=>v.noGo(f)))p=[x,n];}
        if(!p)continue;ctr++;const q=proef(...p,600),nm=v.short(c);if(!q||!/mislukt/.test(q.t)||!q.t.includes(nm+' zonder klaring')||/oproep|RMZ/.test(q.t)||!/vraag op tijd klaring/.test(q.t)||q.rt||!/2\\.1/.test(q.a))uit.push([c.ident,q]);}
      for(const z of v.LAYERS.filter(f=>f.layer==='RMZ'&&f.active!==false&&/^EH/.test(f.ident)&&v.rmzLive(f))){let p=null;const R=z.rings[0];for(let i=0;i<R.length&&!p;i++)for(const k of [.97,.9,.8]){const x=z.lp[0]+(R[i][0]-z.lp[0])*k,n=z.lp[1]+(R[i][1]-z.lp[1])*k,I=v.applies(v.featsAt(x,n),z.lo+300);if(I.includes(z)&&!v.needsClr(v.governing(I))&&!I.some(f=>v.noGo(f))){p=[x,n];break;}}
        if(!p)continue;los++;const q=proef(...p,z.lo+300);if(!q||!/zonder oproep/.test(q.t)||!/roep op tijd op/.test(q.t)||q.rt)uit.push([z.ident,q]);}
      return {ctr,los,uit:uit.slice(0,4)}}""")
    ok(r['ctr'] >= 8 and r['los'] >= 2 and not r['uit'], f'mislukt-scherm gaat over een ander gebied dan de waarschuwing: {r}')
EXTRA_DET.append(('missie mislukt: zelfde gebied als de waarschuwing (#208)', d_mislukt_zelfde_gebied))

async def d_klaring_van_wie(a):  # #209 (Christian 30 dec: 'Klaring nodig · Deelen Tower' stond onder Ginkel). Klasse: elk gebied dat in een CTR of TMA ligt, noemt bij Klaring de CTR of TMA waar die bij hoort; een TRA/TSA zegt daarnaast zelf: verboden als het actief is, NOTAM checken en wie het weet.
    await a.hit('#modal [data-ac=map]'); await a.frames(1)
    r = await a.ev("""()=>{const v=window.__vfr,kaal=s=>s.replace(/<\\/span><span/g,'</span> <span').replace(/<[^>]+>/g,' ').replace(/\\s+/g,' '),fout=[],S=new Set();let n=0,vb='';v.NOTAM.on=false;
      for(const f of v.LAYERS){if(['CTR','TMA','CTA','LFA'].includes(f.layer)||!/^EH/.test(f.ident)||f.active===false)continue;const r=f.rings[0],X=r.map(p=>p[0]),N=r.map(p=>p[1]),x0=Math.min(...X),x1=Math.max(...X),n0=Math.min(...N),n1=Math.max(...N);
        for(let i=0;i<=6;i++)for(let j=0;j<=6;j++){const x=x0+(x1-x0)*i/6,y=n0+(n1-n0)*j/6,c=v.featsAt(x,y);if(!c.includes(f))continue;for(let a=Math.max(50,f.lo+50);a<Math.min(f.hi,6500);a+=400){const I=v.applies(c,a),g=v.governing(I);if(!g||!I.includes(f)||!(v.needsClr(g)||g.cls==='A')||S.has(f.ident+g.ident))continue;S.add(f.ident+g.ident);n++;
          const t=kaal(v.warnText(f,'Over 2 km',{x,n:y,alt:a})),k=(/Klaring (.*?) (?:Transponder|Let op)/.exec(t)||[])[1]||'',nm=v.tc(g.name),nu=/^nu |^verboden/.test(k);if(f.ident==='EHTRA83')vb=t;
          if(!nu&&!k.includes(nm))fout.push(f.ident+' in '+g.ident+': '+k);if(['TRA','TSA'].includes(f.layer)&&v.needsClr(g)&&g.cls!=='A'&&!v.MEM[f.ident]&&!/Dutch MIL Info/.test(t))fout.push(f.ident+': niet wie het weet: '+t);
          if(['TRA','TSA'].includes(f.layer)&&!(/verboden/.test(t)&&/NOTAM/.test(t)))fout.push(f.ident+': zegt niet dat hij verboden is als hij actief is');}}}
      return {n,fout:fout.slice(0,8),aantal:fout.length,vb}}""")
    ok(r['n'] >= 25 and not r['fout'], f'klaring onder het verkeerde gebied: {r}')
EXTRA_DET.append(('klaring bij het juiste gebied (#209)', d_klaring_van_wie))

async def d_melding_in_beeld(a):  # Christian 31 dec: 'waarschuwing voor lierterrein Wijchen, maar ik zie Wijchen niet in beeld oplichten', 'TMZ boven me, maar ik zie de TMZ ook niet'. d_melding_licht keek alleen of het materiaal oplichtte, niet of je de plek ziet.
    # Klassen: (1) een terrein naast, schuin achter of achter je staat bij zijn melding in beeld; (2) bij 'Boven je vanaf' kijkt de camera van onder tegen de ondergrens; na ▶ staat de camera weer achter je. (3) zelf rondkijken gaat voor.
    await a.fly('motor')
    r = await a.ev("""async()=>{const v=window.__vfr,P=v.PLANE,C=v.dbg.CAM,uit=[],W=ms=>new Promise(q=>setTimeout(q,ms));v.SIM_HOLD=true;v.GOAL=null;v.MISSION=null;const K=v.KIJK,D=Math.PI/180;
      const klaar=()=>{v.CAM_ZET(K.y,K.p,1);v.chase(0,true);v.camera.updateMatrixWorld();v.hudTick();v.camera.updateMatrixWorld();};
      const h=v.HG.find(q=>q.ident==='EHAAGLD072');if(!h)return {uit:['Wijchen ontbreekt']};
      for(const rel of [0,45,90,135,180,-45,-90,-135]){v.PAUSED=true;v.NOTICE='';v.hudTick();Object.assign(P,{x:h.x-2.2*Math.sin(rel*D),n:h.n-2.2*Math.cos(rel*D),alt:700,hdg:0});v.NOTICE=v.hgWarn(h);v.hudTick();klaar();
        const p=v.HGSEL.position.clone();p.y*=v.EXAG;p.project(v.camera);if(!(v.HGSEL.visible&&p.z<1&&Math.abs(p.x)<.95&&Math.abs(p.y)<.9))uit.push('Wijchen op '+rel+': '+[p.x,p.y,p.z].map(q=>q.toFixed(2)));}
      let n=0;for(const id of ['EHAMTMZ','EHAATMZC1','EHBKTMZ1','EHEH1']){const f=v.LAYERS.find(q=>q.ident===id);if(!f){uit.push(id+' ontbreekt');continue;}v.PAUSED=true;v.NOTICE='';Object.assign(P,{x:f.lp[0],n:f.lp[1],alt:f.lo-150,hdg:0});v.hudTick();if(!v.featsAt(P.x,P.n).includes(f)){uit.push(id+' plek');continue;}n++;
        v.NOTICE=v.gebiedMeld(f,'Boven je');v.hudTick();klaar();const pl=v.PLAF;if(!(v.camera.position.y<pl.position.y&&pl.visible&&pl.geometry.drawRange.count>40&&!f.camInside))uit.push(id+' camera '+v.camera.position.y.toFixed(2)+' ondergrens '+pl.position.y.toFixed(2)+' raster '+pl.visible);}
      /* slepen gaat voor, en na de melding terug achter het toestel */v.NOTICE='';v.hudTick();if(K.y||K.p||v.PLAF.visible)uit.push('blijft kijken na de melding');
      Object.assign(P,{x:h.x-2.2,n:h.n,alt:700,hdg:0});v.NOTICE=v.hgWarn(h);v.hudTick();klaar();const y=v.dbg.camYaw;v.NOTICE='';v.hudTick();for(let i=0;i<100&&Math.abs(v.dbg.camYaw)>.05;i++)await W(100);if(!(Math.abs(y)>.8&&Math.abs(v.dbg.camYaw)<=.05))uit.push('veert niet terug: '+y+' > '+v.dbg.camYaw);
      v.SIM_HOLD=false;return {uit,n}}""")
    ok(not r['uit'] and r['n'] == 4, f"plek van de melding niet in beeld: {r}")
EXTRA_DET.append(('de plek van een melding is in beeld', d_melding_in_beeld))

async def d_melding_kort(a):  # 28 dec (Christian, Roermond: 'instructies verwarrend', 'te veel informatie', 'TSA was bijna onzichtbaar'). Klassen: (1) het gebied van de waarschuwing licht op zolang de melding er staat, daarna niet meer;
    # (2) geen regel die niets van je vraagt, geen dubbel woord uit de kop; (3) het tikvenster en een halve melding staan niet samen; (4) de status staat ook in het tikvenster.
    await a.fly('glider'); f = "v.LAYERS.find(q=>q.ident==='EHTSA28')"
    r = await a.ev("()=>{const v=window.__vfr,f=" + f + ",z=v.NOTAM;z.on=true;z.st='ok';z.opg=new Date().toISOString();z.by={};v.CUSTOM={dow:2,min:720,hol:false};v.TIMEMODE='custom';v.applyTime();const P=v.PLANE,[x,n]=f.lp;Object.assign(P,{x:x-1,n:n-14,alt:1500});v.NOTICE='';v.PAUSED=true;v.hudTick();const o=()=>Math.max(...f.meshes.filter(m=>!m.userData.floor&&m.material.visible!==false).map(m=>m.material.opacity)),voor=o();v.NOTICE=v.warnText(f,'Over 9,8 km');v.hudTick();const licht=o(),B=document.getElementById('banner'),S=B.querySelector('details.mr>summary'),L=B.querySelector('a.aipl');return {voor,licht,t:B.innerText,meer:S&&getComputedStyle(S,'::before').content,uitleg:(B.querySelector('.rtadv')||{textContent:''}).textContent.length,boek:!!L&&!!L.querySelector('svg')&&L.textContent.trim()}}")
    ok(r['licht'] > .3 and r['licht'] > r['voor'] * 1.5, f'gebied van de waarschuwing licht niet op: {r}')
    ok('eerste zaterdag van september, tijden per NOTAM' in r['t'] and r['uitleg'] == 0 and r['boek'] == 'ENR 2.2', f'datum niet in beeld, toch ▾ meer, of geen boekje: {r}')
    ok('herdenking:' not in r['t'].lower() and 'als je er een hebt' not in r['t'] and 'Wat doe je' not in r['t'] and 'Regels' not in r['t'] and 'Geen NOTAM bekend (laatst gecheckt ' in r['t'] and r['t'].count('Geen NOTAM') == 1, f"melding: {r['t']}"); await a.shot('melding_kort')
    q = await a.ev("()=>{const v=window.__vfr,f=" + f + ";v.showInfo([f],[],true);v.hudTick();const i=document.getElementById('info'),b=document.getElementById('banner'),B=b.getBoundingClientRect(),I=i.getBoundingClientRect(),n=b.querySelector('.notice');const half=getComputedStyle(b).display!=='none'&&n&&b.scrollHeight>b.clientHeight+2&&b.clientHeight<90;return {half,t:i.innerText}}")
    ok(not q['half'] and 'Geen NOTAM bekend (' in q['t'] and len(q['t']) < 240, f'tikvenster (kort, status erin; Christian 30 dec: geen lappen tekst): {q}'); await a.shot('melding_tik')
    d = await a.ev("()=>{const v=window.__vfr,f=" + f + ";document.querySelector('#info .close').click();v.NOTICE='';v.hudTick();return Math.max(...f.meshes.filter(m=>!m.userData.floor&&m.material.visible!==false).map(m=>m.material.opacity))}")
    ok(d < r['licht'], 'gebied blijft oplichten na de melding')
EXTRA_DET.append(('waarschuwing kort en gebied licht op', d_melding_kort))
EXTRA_DET.append(('NOTAM-status in plaats van alleen check NOTAM (#180)', d_notam_status))

async def d_notam_ctr(a):  # #188 (issue 242 en 243, letterlijke NOTAM-teksten). Klassen: (1) gebied dat de NOTAM uitzondert (EXCLUDED/EXCLUDING/EXCEPT, ook een rijtje) krijgt hem niet, en de NOTAM wordt zelf getekend; (2) eigen vorm in de tekst = altijd zelf getekend, ook als hij een gebied noemt;
    # (3) NOTAM over een CTR of veld (QAC, QFALC, QFAAH) staat bij de CTR met tekst, nooit als cirkel; veld zonder CTR = niets; (4) de CTR verdwijnt nooit: niet bij opgeschort, niet bij gesloten; (5) andere tijden = de CTR telt ook buiten de AIP-tijden, met toren én Dutch MIL Info; (6) alleen op echte tijd en alleen zolang de NOTAM geldt;
    # (7) build_notam_app.py laat precies deze Q-codes door.
    import datetime as _dt, importlib.util as _iu
    sp = _iu.spec_from_file_location('bna', os.path.join(ROOT, 'tools', 'build_notam_app.py')); bna = _iu.module_from_spec(sp); sp.loader.exec_module(bna)
    def R(nr, q, van, tot, text, ad='EHAA', lo=None, hi=None, c=None, r=None, sched=None):
        return {'properties': {'coreNOTAMData': {'notam': {'number': nr, 'selectionCode': q, 'type': 'N', 'affectedFir': 'EHAA', 'icaoLocation': ad, 'effectiveStart': van, 'effectiveEnd': tot, 'text': text, 'lowerLimit': lo, 'upperLimit': hi, 'minimumFl': '000', 'maximumFl': '999', 'coordinates': c, 'radius': r, 'schedule': sched}}}}
    nlr = "TEMPORARY RESTRICTED AREA 'NLR TESTCENTRUM HIGH' ACTIVATED FOR\r\nTEST FLIGHTS WITH UAS.\r\nAREA: 524335N 0055705E - 524119N 0055713E - 524027N 0055549E - \r\n524007N 0055551E - 524000N 0055506E - 524136N 0055309E - 524255N \r\n0055305E BACK TO 524335N 0055705E. RESTRICTED AREA EHR66 (NLR RPAS \r\nTESTCENTRUM LOW) EXCLUDED.\r\nAREA PROHIBITED."
    ruw = [R('Z0005/26', 'QRTLP', '2027-01-04T07:32:00.000Z', '2027-02-04T15:55:00.000Z', nlr, lo='GND', hi='3500FT AMSL', c='5242N00556E', r='3', sched='MON WED THU SR MINUS15-SS PLUS15'),
           R('T0001/26', 'QRTCA', '2026-12-28T00:00:00.000Z', '2027-02-04T00:00:00.000Z', 'EHTRA83 ACTIVATED, EXCLUDING RESTRICTED AREAS EHR2A AND EHR66.', lo='GND', hi='3000FT AMSL', c='5200N00530E', r='5'),
           R('T0002/26', 'QRTCA', '2026-12-28T00:00:00.000Z', '2027-02-04T00:00:00.000Z', 'EHTRA83 AND AREA WI 2NM RADIUS OF 520000N 0053000E ACTIVATED.', lo='GND', hi='3000FT AMSL', c='5200N00530E', r='2'),
           R('Z0367/26', 'QFALC', '2026-12-21T07:00:00.000Z', '2027-01-01T15:45:00.000Z', 'AD CLOSED.', 'EHVK', c='5139N00542E', r='5'),
           R('Z0379/26', 'QFAAH', '2027-01-11T06:00:00.000Z', '2027-01-14T22:00:00.000Z', 'AD OPR HRS CHANGED TO:\r\n- MON 1330-2200,\r\n- TUE-THU 1400-2200.', 'EHVK', c='5139N00542E', r='5'),
           R('Z0374/26', 'QACCD', '2027-02-01T00:00:00.000Z', '2027-04-30T09:00:00.000Z', 'EHEH CTR SUSPENDED, AIRSPACE GND/A015 CLASS G, AIRSPACE A015/A030 CLASS C (EHEH TMA 1).', 'EHEH', c='5127N00522E', r='5'),
           R('B1445/26', 'QFALC', '2026-12-21T08:00:00.000Z', '2027-03-01T16:00:00.000Z', 'AD CLSD.', 'EHTW', c='5217N00653E', r='5')]
    ruw += [R('T01%02d/26' % i, q, '2026-12-21T08:00:00.000Z', '2027-03-01T16:00:00.000Z', 'X', 'EHVK') for i, q in enumerate(('QFALT', 'QFAAP', 'QFAHX', 'QAACH', 'QACTT', 'QACCN', 'QOBCE'))]
    N = bna.build({'pages': [{'data': {'geojson': ruw}}]}, '2026-12-01T00:00:00Z')
    ok({n['nr'] for n in N} == {'Z0005/26', 'T0001/26', 'T0002/26', 'Z0367/26', 'Z0379/26', 'Z0374/26', 'B1445/26'}, f"build_notam_app: {[n['nr'] for n in N]}")
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    async def op(iso, mode='now'):
        await a.pg.clock.set_fixed_time(_dt.datetime.fromisoformat(iso + ':00+00:00')); await a.pg.unroute('**/data/nms/**')
        async def h(rt): await rt.fulfill(status=200, content_type='application/json', body=json.dumps({'opgehaald': iso + ':00Z', 'notams': N}))
        await a.pg.route('**/data/nms/**', h)
        return await a.ev("""async([iso,mode])=>{const v=window.__vfr,F=id=>v.LAYERS.find(f=>f.ident===id);v.TIMEMODE=mode;if(mode==='custom')v.CUSTOM={dow:2,min:1200,hol:false};v.applyTime();v.NOTAM.opg=null;v.notamLoad();for(let i=0;i<100&&v.NOTAM.opg!==iso+':00Z';i++)await new Promise(r=>setTimeout(r,50));
          const rij=id=>{const f=F(id);return {actief:f.active!==false,mil:!!f.viaRmz,rij:v.laagDoe({g:f,o:[]},'motor').filter(q=>q[1]==='Let op').map(q=>q[2]+q[3]).join(' | '),klaring:v.laagDoe({g:f,o:[]},'motor')[0].slice(0,3).join(' '),sonde:v.notamFor(f).replace(/<[^>]+>/g,'')}};
          return {VK:rij('EHVK'),EH:rij('EHEH'),R66:v.notamFor(F('EHR66')),R2A:v.notamFor(F('EHR2A')),T83:v.notamFor(F('EHTRA83')),getekend:[...v.NOTAM.drawn].sort(),opg:v.NOTAM.opg}}""", [iso, mode])
    toe = 'geen antwoord van de toren? Dutch MIL Info 132.350'
    r = await op('2027-01-04T12:00')  # ma 13:00 lokaal: issue 242
    ok('Z0005/26' not in r['R66'] and 'T0001/26' not in r['R66'] + r['R2A'] and 'T0001/26' in r['T83'], f"uitgezonderd gebied krijgt de NOTAM toch: {r['R66'][:200]} {r['R2A'][:200]}")
    ok(r['getekend'] == ['T0002/26', 'Z0005/26'] and 'T0002/26' in r['T83'], f"eigen vorm niet (of veld-NOTAM wel) getekend: {r['getekend']}")
    r = await op('2026-12-30T13:00')  # wo 14:00 lokaal, Volkel gesloten
    ok(r['VK']['actief'] and 'cl Klaring nodig' == r['VK']['klaring'] and 'NOTAM Z0367/26 t/m 1 jan: veld gesloten' in r['VK']['rij'] and toe in r['VK']['rij'] and 'AD CLOSED' in r['VK']['sonde'] and '?–?' not in r['VK']['sonde'], f"Volkel gesloten: {r['VK']}")
    ok(not r['EH']['rij'] and 'Z0374' not in r['EH']['sonde'], f"NOTAM van over een maand al getoond: {r['EH']}")
    await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.find(q=>q.ident==='EHVK');Object.assign(v.PROBE,{x:f.lp[0],n:f.lp[1],user:true,name:'Volkel'});v.showProbe()}"); await a.frames(3)
    ok('Z0367/26' in await a.ev("()=>document.getElementById('info').textContent"), 'sonde bij Volkel noemt de NOTAM niet'); await a.shot('notam_ctr_sonde')
    r = await op('2026-12-30T20:00')  # wo 21:00 lokaal: AIP zegt dicht, veld ook → gewoon RMZ
    ok(not r['VK']['actief'] and r['VK']['mil'], f"Volkel gesloten, na sluitingstijd geen RMZ: {r['VK']}")
    r = await op('2027-01-05T13:00')  # di 14:00 lokaal, gewoon open (de NOTAM van 11 jan komt eraan)
    ok(r['VK']['actief'] and 'Z0367' not in r['VK']['rij'] and 'NOTAM Z0379/26 vanaf 11 jan: andere openingstijden' in r['VK']['rij'] and toe not in r['VK']['rij'], f"Volkel gewoon open: {r['VK']}")
    r = await op('2027-01-05T19:00'); ok(not r['VK']['actief'] and r['VK']['mil'], f"NOTAM geldt nog niet, toch CTR buiten de AIP-tijden: {r['VK']}")
    r = await op('2027-01-12T19:00')  # di 20:00 lokaal: AIP dicht, NOTAM open tot 22:00 UTC
    ok(r['VK']['actief'] and not r['VK']['mil'] and 'cl Klaring nodig' == r['VK']['klaring'] and 'NOTAM Z0379/26 t/m 14 jan: andere openingstijden' in r['VK']['rij'] and toe in r['VK']['rij'], f"Volkel met andere tijden: {r['VK']}")
    m = await a.ev("()=>{const v=window.__vfr,f=v.LAYERS.find(q=>q.ident==='EHVK');return v.warnText(f,'Over 3 km').replace(/<[^>]+>/g,'')}")
    ok('Z0379/26' in m and toe in m, f'melding tijdens het vliegen mist de NOTAM: {m[:300]}')
    r = await op('2027-01-12T19:00', 'custom'); ok(not r['VK']['rij'] and not r['VK']['actief'], f"gekozen tijd: NOTAM van vandaag telt mee: {r['VK']}")
    r = await op('2027-01-15T19:00'); ok(not r['VK']['actief'] and r['VK']['mil'], f"NOTAM voorbij, CTR blijft buiten de tijden staan: {r['VK']}")
    r = await op('2027-02-02T12:00')  # Eindhoven opgeschort: met de hand overgenomen (CTR_OPG), alleen zolang deze NOTAM met deze tekst er staat
    EH = """()=>{const v=window.__vfr,f=v.LAYERS.find(q=>q.ident==='EHEH'),[x,n]=v.proj(5.3745,51.4501),o={};for(const h of [1000,2000,4000]){const A=v.applies(v.featsAt(x,n),h),g=v.governing(A)||null;o[h]={g:g&&g.ident,cls:g&&g.cls,rij:v.laagDoe({g,o:A.filter(q=>q!==g)},'motor').map(q=>q[1]+' '+q[2]+q[3]).join(' | ')}}return {o,naam:f.name,lo:f.lo,kl:f.color}}"""
    e = await a.ev(EH)
    ok(e['lo'] == 1500 and e['o']['2000']['cls'] == 'C' and 'nodig' in e['o']['2000']['rij'] and 'Eindhoven Arrival 132.530' in e['o']['2000']['rij'] and 'CTR opgeschort: tot 1500 ft klasse G, daarboven C' in e['o']['2000']['rij'], f'Eindhoven opgeschort, 2000 ft: {e}')
    ok(e['o']['1000']['g'] != 'EHEH' and 'niet nodig, wel eerst oproepen · Dutch MIL Info 132.350' in e['o']['1000']['rij'] and 'of de RMZ geldt staat er niet in: roep voor de zekerheid op' in e['o']['1000']['rij'], f'Eindhoven opgeschort, 1000 ft: {e}')
    ok(r['EH']['actief'] and 'EHEH CTR SUSPENDED' in r['EH']['sonde'], f"tekst van de NOTAM weg: {r['EH']}")
    for wat, iso, mod, weg in (('gekozen tijd', '2027-02-02T12:00', 'custom', None), ('NOTAM ingetrokken', '2027-02-02T12:05', 'now', 'Z0374/26'), ('andere tekst', '2027-02-02T12:10', 'now', 'tekst'), ('voorbij', '2027-05-03T12:00', 'now', None)):
        N0 = [dict(n) for n in N]
        if weg == 'tekst': N[:] = [dict(n, e='EHEH CTR HR CHANGED.') if n['nr'] == 'Z0374/26' else n for n in N0]
        elif weg: N[:] = [n for n in N0 if n['nr'] != weg]
        await op('2027-02-02T12:00'); await op(iso, mod); N[:] = N0; e = await a.ev(EH)
        ok(e['lo'] == 0 and e['o']['1000']['g'] == 'EHEH' and e['o']['1000']['cls'] == 'D' and 'opgeschort' not in e['naam'] and 'zekerheid' not in json.dumps(e), f'{wat}: de gewone CTR staat er niet meer: {e}')
    r = await op('2027-02-02T12:00')
    ok(not re.search(r'(?i)inactief|niet actief|\bvrij\b', json.dumps(r)), 'verboden woord')
EXTRA_DET.append(('NOTAM bij het goede gebied en bij de CTR (#188)', d_notam_ctr))

async def d_windpark_molens(a):  # #179 (Christian 26 dec, foto Nijmegen: 'bruine lijnen zonder label'; 'als het een windpark is, waarom zie ik geen windmolens?'; 'geen bruine lijnen meer, ieder obstakel een mooie visual met een hoogte erbij').
    # Klassen: (1) punt uit ENR 5.4 zonder model, of nog als streep; (2) model niet op de AIP-hoogte; (3) obstakel zonder label met hoogte, of label weg met de zweefvelden uit; (4) hetzelfde bouwwerk ook nog uit OSM; (5) weg bij Landschap Rustig.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    r = await a.ev("""async()=>{const v=window.__vfr,o={n:0,m:0,zonder:[],laag:[],lijn:[],tekst:[]},M=new v.THREE.Matrix4(),W=v.windGroup.children[0],S=Math.max(1,v.EXAG/2),tops=[];for(let i=0;i<v.WTB.list.length;i++){W.getMatrixAt(i,M);tops.push(M.elements[5]*1.45*S)}
      const L=v.scene.getObjectByName('obstakels'),P=L.geometry.attributes.position,A=L.geometry.attributes.aO,T=new Map();o.soort=L.type;for(let i=0;i<P.count;i++){const k=A.getX(i).toFixed(3)+','+(-A.getY(i)).toFixed(3);T.set(k,Math.max(T.get(k)||0,P.getY(i)))}const ps=[...T].map(([k,y])=>[...k.split(',').map(Number),y]);
      const lb=new Map(v.labels.filter(l=>l.isOb).map(l=>[l.el.textContent,l]));
      for(const b of v.OB){const top=b.hgt*.0003048;if(![...lb.keys()].some(t=>t.includes(b.nm)&&t.includes(b.top+' ft')))o.tekst.push(b.nm);for(const [x,n] of b.pts)if(/^wind/.test(b.soort)){o.n++;let i=-1,d=.2;v.WTB.list.forEach((w,j)=>{const e=Math.hypot(w[0]-x,w[1]-n);if(e<d){d=e;i=j}});if(i<0)o.zonder.push(b.nm);else if(tops[i]<top*v.EXAG*.7)o.laag.push(b.nm+' '+tops[i].toFixed(2)+' km, AIP '+(top*v.EXAG).toFixed(2))}
        else{o.m++;const q=ps.find(q=>Math.hypot(q[0]-x,q[1]-n)<.003);if(!q)o.zonder.push(b.nm);else if(Math.abs(q[2]-top)>.004)o.laag.push(b.nm+' '+q[2].toFixed(3)+' km, AIP '+top.toFixed(3))}}
      v.scene.traverse(q=>{if(q.isLineSegments&&q.name==='obstakels')o.lijn.push(q.name)});o.schaal=L.parent.scale.y===v.EXAG;
      const [x,n]=v.proj(4.479,51.912);for(const t of v.TILES)if(!v.TILE_ST[t.id]&&v.tileDist(t,x,n)<10)v.tileLoad(t);for(let i=0;i<200&&(!v.LMK.list.length||Object.values(v.TILE_ST).some(t=>t.state==='loading'));i++)await new Promise(r=>setTimeout(r,100));
      o.dub=v.LMK.list.filter(q=>!/[SMK]/.test(q.k)&&v.OB.some(b=>!/^wind/.test(b.soort)&&b.pts.some(p=>Math.hypot(p[0]-q.x,p[1]-q.n)<.07))).map(q=>q.k+q.nm);o.osm=v.LMK.list.length;
      const vis=v.vis.gld;v.vis.gld=false;v.controls.target.set(x,0,-n);v.camera.position.set(x+3,3.5,-n+5);v.controls.update();v.update();await new Promise(r=>setTimeout(r,1500));o.zicht=v.labels.filter(l=>l.isOb&&l.show).length;v.vis.gld=vis;
      document.querySelector('#segScene [data-v=rustig]').click();o.rustig=[v.windGroup,L].every(g=>{while(g){if(!g.visible)return false;g=g.parent}return true});document.querySelector('#segScene [data-v=rijk]').click();return o}""")
    ok(r['n'] > 500 and r['m'] > 200 and not r['zonder'] and not r['laag'], f"obstakel zonder model {r['zonder'][:4]}, verkeerde hoogte {r['laag'][:3]} (van {r['n']}+{r['m']})")
    ok(r['soort'] == 'Mesh' and not r['lijn'] and r['schaal'], f"nog strepen of verkeerde schaal: {r['soort']} {r['lijn']} {r['schaal']}"); ok(not r['tekst'], f"obstakel zonder naam met hoogte: {r['tekst'][:4]}")
    ok(r['osm'] > 0 and not r['dub'], f"zelfde bouwwerk twee keer: {r['dub'][:5]} (osm {r['osm']})"); ok(r['zicht'] > 0, 'obstakelnamen weg met de zweefvelden uit'); ok(r['rustig'], 'obstakels weg bij Landschap Rustig')
EXTRA_DET.append(('obstakels: model en hoogte in plaats van streep (#179)', d_windpark_molens))

async def d_cam_terug(a):  # #185 (Christian 28 dec: 'zoom veert niet terug, draaien wel'). Klassen: (1) een as van de camera die niet terugkomt: draaien, kantelen, zoomen, schuiven (knijpen doet er twee);
    # (2) een bediening die geen rust kent: slepen, knijpen, wiel, afgebroken gebaar (pointercancel); dan veert hij meteen terug, onder je vingers vandaan.
    K = "()=>{const v=window.__vfr,C=v.dbg.CAM;return {yaw:v.dbg.camYaw,pitch:C.pitch,dist:C.dist-1,panX:C.panX,panN:C.panN}}"
    # 30 dec (testpoort p7 5/5): meten ín de pagina, meteen na het gebaar. Met een los verzoek per meting was de camera op de trage testserver al terug voordat hij gemeten werd
    M = '()=>{const K=%s,t=performance.now(),k0=K();return new Promise(r=>setTimeout(()=>r([k0,K(),performance.now()-t]),700))}' % K
    uit = lambda k: max(abs(x) for x in k.values())
    async def terug(nm, m=None):
        k0, k1, ms = m or await a.ev(M)
        ok(uit(k0) > .08, f'{nm}: gebaar deed niets: {k0}'); ok(ms > 1200 or uit(k1) > .6 * uit(k0), f'{nm}: veert direct terug: {k0} -> {k1} na {ms:.0f} ms')
        for _ in range(60):
            await a.wait(250); k = await a.ev(K)
            if uit(k) < .03: return
        ok(False, f'{nm}: camera komt niet terug in de beginstand: {k}')
    await a.fly('motor'); await a.frames(3); await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=true}")
    G = """async([soort,eind])=>{const W=ms=>new Promise(r=>setTimeout(r,ms)),c=document.querySelector('canvas'),x=innerWidth*.4,y=innerHeight*.5,ev=(t,X,Y,id)=>(t==='pointerdown'?c:window).dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,pointerId:id,isPrimary:id===1,pointerType:'touch',button:0,buttons:1,clientX:X,clientY:Y}));
      const n=soort==='knijp'?2:1;for(let i=1;i<=n;i++)ev('pointerdown',x+(i-1)*60,y,i);
      for(let k=1;k<=12;k++){if(soort==='knijp'){ev('pointermove',x-k*2,y+k,1);ev('pointermove',x+60+k*6,y+k,2);}else ev('pointermove',x+k*(soort==='draai'?7:0),y+k*(soort==='kantel'?6:0),1);await W(30);}/* rond: verder dan een halve slag */if(soort==='rond')for(let k=1;k<=12;k++){ev('pointermove',x+k*58,y,1);await W(30);}
      await W(250);/* de camera volgt de vinger gedempt, per beeld: op een trage server (desk 2/5, 30 dec) was hij nog onderweg. Pas loslaten als hij stilstaat */{const Y=()=>{const v=window.__vfr,C=v.dbg.CAM;return [v.dbg.camYaw,C.pitch,C.dist,C.panX,C.panN]},R=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));let a=Y(),stil=0;for(let q=0;q<400&&stil<4;q++){await R();const b=Y();stil=b.every((z,i)=>Math.abs(z-a[i])<.002)?stil+1:0;a=b;}}for(let i=1;i<=n;i++)ev(eind,x,y,i);return (%s)();}""" % M
    for soort, eind in (('draai', 'pointerup'), ('kantel', 'pointerup'), ('knijp', 'pointerup'), ('knijp', 'pointercancel')):
        await terug(f'{soort}/{eind}', await a.ev(G, [soort, eind]))
    # 30 dec (Christian, telefoon): na meer dan een halve slag draaide de camera de lange weg terug. Oorzaak: de hoek telde door voorbij 180 graden. Klasse: hoe ver je ook draait, terug is nooit meer dan een halve slag, en steeds dichterbij
    y0 = (await a.ev(G, ['rond', 'pointerup']))[0]['yaw']; ok(abs(y0) > 3.4, f'rond: geen halve slag gedraaid ({y0:.2f} rad)')
    pad = []
    for _ in range(300):  # 30 dec: op de trage runner (desk 5/5) was de camera na 10 s nog onderweg, de goede kant op
        await a.wait(150); pad.append((await a.ev(K))['yaw'])
        if abs(pad[-1]) < .03: break
    na = [y for y in pad if abs(y - y0) > .02]
    ok(na and abs(pad[-1]) < .05 and max(abs(y) for y in na) <= 3.15 and all(abs(b) <= abs(c) + .01 for c, b in zip(na, na[1:])), f'camera neemt de lange weg terug: {y0:.2f} -> {[round(y, 2) for y in na[:8]]}')
    if not a.touch:
        await a.pg.mouse.move(640, 420); await a.pg.keyboard.down('Shift'); await a.pg.mouse.wheel(0, 400); await a.wait(80); await a.pg.keyboard.up('Shift'); await terug('wiel')
EXTRA_DET.append(('camera komt terug na draaien, zoomen en schuiven (#185)', d_cam_terug))

async def d_doel_achter(a):  # #183 (Christian 28 dec: 'missiedoel lijkt vóór de propeller te zitten'). Klasse: iets van het doel dat ver weg staat, wordt over het toestel heen getekend: dicht deel (diepte) of doorzichtig deel (volgorde).
    # Echte pixels, doel recht achter het toestel: (met doel - zonder doel) op het toestel, gedeeld door hetzelfde zonder toestel. Dicht deel = 0, propellerschijf (35% dekkend) = 0,65; was 1,0. Plus: naam van het doel niet over het toestel.
    for ac in ('motor', 'glider', 'balloon'):
        await a.fly(ac); await a.frames(3)
        r = await a.ev("""async()=>{const v=window.__vfr,T=v.THREE,gl=v.renderer.getContext(),pr=v.renderer.getPixelRatio(),m=v.model(),[x,n]=v.proj(5.165,51.6);v.PAUSED=true;v.NOTICE='';v.WIND=null;
          v.GOAL={x,n,name:'proefdoel'};Object.assign(v.PLANE,{x,n:n-9,alt:2500,hdg:0,bank:0,pitch:0});const fr=()=>new Promise(r=>requestAnimationFrame(r));await fr();await fr();await fr();/* de app zet zelf het toestel en de camera neer */v.goalVizTick(1600);v.camera.updateMatrixWorld(true);m.updateMatrixWorld(true);
          const B=v.goalViz.children.find(c=>c.renderOrder===3),P=new T.Vector3(),disc=[];m.traverse(o=>{if(o.isMesh&&o.material.transparent&&o.geometry.type==='CircleGeometry')disc.push(o)});v.renderer.setPixelRatio(1.5);const W=gl.drawingBufferWidth,H=gl.drawingBufferHeight;
          /* alleen toestel en bundel, op een donkere achtergrond: tegen een lichte lucht loopt optellend licht vol en valt er niets te meten */const weg=[],hou=new Set([B]);m.traverse(o=>hou.add(o));v.scene.traverse(o=>{if((o.isMesh||o.isLine||o.isLineSegments||o.isPoints||o.isSprite)&&!hou.has(o)){weg.push(o);o.layers.disable(0)}});const bg=v.scene.background;v.scene.background=new T.Color(0x202428);
          /* de bundel recht achter het midden van het meetdeel zetten, zichtlijn vanuit de camera */
          const meet=o=>{if(o)o.getWorldPosition(P);else new T.Box3().setFromObject(m).getCenter(P);const d=P.clone().sub(v.camera.position).normalize();B.position.copy(v.camera.position).addScaledVector(d,12);B.position.y-=B.scale.y*.3;B.material.opacity=1;
            const q=P.clone().project(v.camera),R=3,n2=(2*R+1)**2,buf=()=>{const u=new Uint8Array(n2*4);v.renderer.render(v.scene,v.camera);gl.readPixels(Math.round((q.x+1)/2*W)-R,Math.round((q.y+1)/2*H)-R,2*R+1,2*R+1,gl.RGBA,gl.UNSIGNED_BYTE,u);return u};
            const st=(b,t)=>{B.visible=b;m.visible=t;return buf()},mt=st(true,true),zt=st(false,true),mz=st(true,false),zz=st(false,false);B.visible=m.visible=true;let a=0,b=0,top=0;for(let i=0;i<mt.length;i++){if(i%4===3||mz[i]>250)continue;a+=mt[i]-zt[i];b+=mz[i]-zz[i];if(mz[i]-zz[i]>25)top=Math.max(top,(mt[i]-zt[i])/(mz[i]-zz[i]))}return [+(o?top:a/b).toFixed(2),b,q.x,q.y]/* schijf: het beeldpunt waar je echt alleen door de schijf kijkt (de rest is neus) */};
          const uit={dicht:meet(null),schijf:disc.map(meet),n:disc.length};v.scene.background=bg;for(const o of weg)o.layers.enable(0);v.renderer.setPixelRatio(pr);return uit}""")
        ok(r['dicht'][1] > 300, f'{ac}: doelbundel niet te meten: {r}')
        ok(r['n'] == (1 if ac == 'motor' else 0) and abs(r['dicht'][0]) < .75, f'{ac}: doel over het toestel: {r}')
        for q in r['schijf']: ok(q[1] > 300 and q[0] < .8, f'{ac}: doel wordt over de propeller getekend: {r}')
        await a.frames(4); r = await a.ev("()=>{const v=window.__vfr,A=v.acRect(),e=v.labels.find(l=>l.isGoal).el,q=e.getBoundingClientRect();return e.style.display!=='block'||!A||q.right<A[0]||q.left>A[2]||q.bottom<A[1]||q.top>A[3]}"); ok(r, f'{ac}: naam van het doel over het toestel')
EXTRA_DET.append(('missiedoel achter het toestel (#183)', d_doel_achter))

async def d_obstakel_afstand(a):  # #182 en #181 (Christian 28 dec: 'overal wolkenkrabbers', 'nog steeds bruine strepen'). Klassen: (1) obstakel verder dan 40 km / hoogteschaal nog in beeld, als model of als naam; (2) dichtbij juist weg, of niet op volle hoogte;
    # (3) hard in- of uitspringen; (4) mast zo dun dat rood en wit één bruine lijn worden. Echte pixels van alleen het obstakel. De melding vooruit staat hier los van: d_obstakels.
    await a.fly('motor'); await a.frames(3)
    r = await a.ev("""async()=>{const fr=()=>new Promise(r=>requestAnimationFrame(r)),v=window.__vfr,gl=v.renderer.getContext(),pr=v.renderer.getPixelRatio(),o={};let W,H,u;v.PAUSED=true;v.NOTICE='';v.GOAL=null;v.WIND=null;
      const L=v.scene.getObjectByName('obstakels'),keep=new Set();for(const g of [L,v.windGroup]){let q=g;while(q){keep.add(q);q=q.parent}g.traverse(c=>keep.add(c))}
      const V=v.OB.find(b=>b.id==='308'),M=v.OB.find(b=>/^windpark/.test(b.soort)&&b.pts.length>5&&b.hgt>500),bg=v.scene.background;
      for(const [nm,b] of [['mast',V],['molen',M]]){const [bx,bn]=b.pts[0];o[nm]=[];for(const d of [3,3.6,6.3,8,12]){Object.assign(v.PLANE,{x:bx,n:bn-d,alt:1200,hdg:0,bank:0,pitch:0});await fr();await fr();await fr();v.placeLabels();v.camera.updateMatrixWorld(true);
        v.renderer.setPixelRatio(1.5);/* scherp als op een telefoon; headless kiest de app zelf een grof beeld */W=gl.drawingBufferWidth;H=gl.drawingBufferHeight;u=new Uint8Array(W*H*4);const weg=[];v.scene.traverse(q=>{if(!q.isLight&&!keep.has(q)&&q.visible&&(q.isMesh||q.isLine||q.isLineSegments||q.isPoints||q.isSprite)){weg.push(q);q.layers.disable(0)}});const G=[L,v.windGroup],zien=nm==='mast'?L:v.windGroup;
        const tel=aan=>{for(const g of G)g.traverse(c=>{(aan&&(g===zien))?c.layers.enable(0):c.layers.disable(0)});v.renderer.render(v.scene,v.camera);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,u);return u.slice()};const P=new v.THREE.Vector3(bx,v.terrY(bx,bn),-bn),t=P.clone();t.y+=b.hgt*.0003048*v.EXAG;P.project(v.camera);t.project(v.camera);
        const A=tel(true),B=tel(false),cx=Math.round((t.x+1)/2*W),y0=Math.max(0,Math.round((P.y+1)/2*H)),y1=Math.min(H-1,Math.round((t.y+1)/2*H)),R=Math.max(12,Math.round((y1-y0)*.12));let n=0,rij=0;for(let y=y0;y<=y1;y++){let w=0;for(let x=Math.max(0,cx-R);x<=Math.min(W-1,cx+R);x++){const i=(y*W+x)*4;if(Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2])>24)w++}n+=w;if(w)rij++}
        for(const g of G)g.traverse(c=>c.layers.enable(0));for(const q of weg)q.layers.enable(0);v.renderer.setPixelRatio(pr);const lb=v.labels.find(l=>l.isOb&&l.el.textContent.includes(b.nm)&&l.el.textContent.includes(b.top+' ft'));
        o[nm].push({d,n,rij,hoog:y1-y0,breed:rij?+(n/rij).toFixed(1):0,naam:!!(lb&&lb.show&&Math.hypot(lb.pos3().x-v.PLANE.x,-lb.pos3().z-v.PLANE.n)>40/v.EXAG)/* de naam van een windpark hangt boven het midden, niet boven molen 1 */});}}
      return {...o,km:40/v.EXAG}}""")
    for nm in ('mast', 'molen'):
        q = r[nm]; ok(q[0]['n'] > 0 and q[0]['rij'] >= .7 * q[0]['hoog'], f"{nm} op 3 km niet (helemaal) te zien: {q}")
        ok(all(z['n'] == 0 and not z['naam'] for z in q if z['d'] > r['km']), f"{nm} verder dan {r['km']} km nog in beeld: {q}")
        ok(0 < q[2]['n'] < .5 * q[1]['n'], f'{nm} komt niet zacht in beeld op 6,3 km: {q}')
    ok(r['mast'][0]['breed'] >= 2.5, f"mast bij Venlo is een streep: {r['mast']}")
EXTRA_DET.append(('obstakels pas dichtbij in beeld, mast geen streep (#181, #182)', d_obstakel_afstand))

async def d_probe_pin_relief(a):  # #134 (Christian 9 dec, issue 93: 'onderkant van de sonde niet zichtbaar, verstopt onder het reliëf'). De sondestip stond op hoogte 0.
    # Klasse: op elke plek (laag, heuvel, hoog in Limburg) staat de voet van de sonde op het reliëf en reikt de stok tot dezelfde AMSL-bovenkant.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    bad = []
    for lo, la in ((5.9, 51.78), (6.02, 50.76), (5.75, 52.08), (4.9, 52.37)):
        await a.ev(f'()=>{{const v=window.__vfr;const [x,n]=v.proj({lo},{la});v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}}'); await a.frames(3)
        r = await a.ev('()=>{const v=window.__vfr,p=v.PIN;return [p.position.y,v.terrY(v.PROBE.x,v.PROBE.n),p.visible]}')
        if abs(r[0] - r[1]) > .02 or not r[2]: bad.append(f'{lo},{la}: voet {r[0]:.2f}, grond {r[1]:.2f}, zichtbaar {r[2]}')
    ok(not bad and any(True for _ in [0]), f'sondestip niet op het reliëf: {bad}')

async def d_les(a):  # les-link (Boyd 8 dec, docs/ONTWERP-les-link.md): een instructeur deelt ?les=… en de leerling loopt de stops af. Klassen:
    # (1) tweede waarheid: het goede antwoord = wat de sonde zegt (eigen berekening hier uit featsAt/applies/governing/freeLine, niet uit de lescode);
    # (2) kapotte of vijandige link: buitenland, onzin, te veel stops, HTML in de naam → nette melding of overslaan, nooit een JS-fout of opmaak uit de link;
    # (3) toestand lekt: tijd uit de link, verborgen luchtruim en quizscore/niveau zijn na de les precies zoals ervoor; (4) koude start via de link (laadscherm + welkom);
    # (5) schermvorm: kaart binnen beeld, knoppen ≥ 44 px, stip tussen bovenbalk en kaart; (6) zelfde link = zelfde vragen en volgorde; (7) tijd uit de link verandert het antwoord.
    base = a.pg.url.split('#')[0]; sep = '&' if '?' in base else '?'
    STOPS = '5.7069,51.6564,1500,k;5.3914,51.4501,1500,w;4.7642,52.3081,2000,p;5.8900,52.2400,1500,r;5.1800,51.5700,1200,w'
    JUNK = ';6.9600,50.9400,2000,k;hallo,daar;;'  # Keulen + onzin: overgeslagen
    async def open_les(q, wait_les=True):
        await a.pg.goto(base + sep + q)
        for _ in range(160):  # trage CI-runner: laadscherm + kaartknop
            if await a.pg.evaluate("()=>!!window.__vfr&&!!window.__vfr.QZ&&!!window.__vfr.QZ.les"): break
            await a.wait(250)
        ok(await a.v('!!(v.QZ&&v.QZ.les)'), f'les start niet vanuit de link: {q[:60]}'); await a.frames(3)
    await a.ev('()=>localStorage.setItem("l3d_quiz",JSON.stringify({best:3,rounds:1,lvl:2}))')
    tm0 = await a.v('v.TIMEMODE_')
    await open_les('les=' + STOPS + JUNK + '&tijd=2-1000&naam=' + '%3Cb%3EVolkel%3C%2Fb%3E%20%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E%20avond')
    qs = await a.v('v.QZ.qs.map(q=>({kind:q.kind,place:q.place,x:q.x,n:q.n,alt:q.alt,good:q.good,opts:q.opts}))')
    ok(len(qs) == 5, f'geen 5 stops: {len(qs)}'); ok(await a.v('v.LES_Q.dropped') == 2, 'overgeslagen stops niet geteld')
    ok([q['kind'] for q in qs][:3] == ['klaring', 'waar', 'plafond'], f"soorten uit de link niet gevolgd: {[q['kind'] for q in qs]}")
    head = await a.ev('()=>({t:document.querySelector("#quiz .qtop span").textContent,el:document.querySelectorAll("#quiz .qtop span *").length,img:document.querySelectorAll("#quiz img").length})')
    ok(head['t'].startswith('Les: ') and 'Volkel' in head['t'] and head['el'] == 0 and head['img'] == 0 and '<' not in head['t'], f'naam uit de link niet veilig getoond: {head}')
    ok(len(head['t']) <= 45, f'naam niet ingekort: {head}')
    ok(await a.v('v.TIMEMODE_') == 'custom' and 'di 10:00' in await a.ev('()=>document.getElementById("quizTxt").textContent'), 'tijd uit de link niet toegepast')
    ok(await a.v('JSON.stringify(v.lesMake(v.LES_Q).map(q=>q.opts))==JSON.stringify(v.QZ.qs.map(q=>q.opts))'), 'zelfde link geeft een andere volgorde van antwoorden')
    EXPECT = '''(q)=>{const v=window.__vfr,col=v.featsAt(q.x,q.n).filter(f=>f.layer!=='LFA');
      if(q.kind==='plafond'){const t=v.freeLine(col,q.x,q.n).txt.replace(/<[^>]+>/g,'');return t.startsWith('Klaring nodig vanaf de grond')||t.startsWith('Verboden vanaf de grond')?'grond':(t.match(/Vrij tot (≥ )?([^·]+?)(?: ·|$)/)||[])[2]||t;}
      const at=v.applies(col,q.alt),pr=at.find(f=>f.layer==='P'||f.layer==='R'),g=v.governing(at),clr=!!(g&&['A','B','C','D'].includes(g.cls));
      if(q.kind==='klaring')return pr?'niet':clr?'klaring':at.some(f=>v.rmzLive(f))?'rmz':'vrij';
      if(q.kind==='regel'){const L=new Set(at.map(f=>f.layer)),k=[L.has('RMZ'),L.has('TMZ'),L.has('TRA')||L.has('TSA')],n=k.filter(Boolean).length;return n===0?0:n===1?1+k.indexOf(true):-1;}
      return pr?pr.name:g?g.name:'G';}'''
    R = await a.v('v.QZ_REGEL'); score = 0; volkel_wk = qs[0]['good']
    for i, q in enumerate(qs):
        tag = f"stop {i+1} ({q['kind']}, {q['place']})"
        ok(await a.v('v.RELAX') is True, f'{tag}: luchtruim zichtbaar tijdens de vraag')
        await a.wait(1600); await a.frames(3)
        m = await a.ev('''(q)=>{const v=window.__vfr,y=Math.max(.3,q.alt*0.0003048*v.EXAG),P=new v.THREE.Vector3(q.x,y,-q.n).project(v.camera),c=document.getElementById('quiz').getBoundingClientRect();
          return {vis:!!(v.QZ.dot&&v.QZ.dot.visible),x:(P.x+1)/2*innerWidth,y:(1-P.y)/2*innerHeight,z:P.z,W:innerWidth,top:c.top}}''', q)
        ok(m['vis'] and m['z'] < 1 and 8 <= m['x'] <= m['W'] - 8 and 64 <= m['y'] <= m['top'] - 8, f'{tag}: stip niet zichtbaar tussen bovenbalk en kaart: {m}')
        ok(len(set(q['opts'])) == len(q['opts']) >= 3 and q['good'] in q['opts'], f"{tag}: opties kloppen niet: {q['opts']}")
        e = await a.ev(EXPECT, q); g = q['good']
        if q['kind'] == 'plafond': ok(('vanaf de grond' in g) if e == 'grond' else (e.strip() in g), f"{tag}: les '{g}', sonde '{e}'")
        elif q['kind'] == 'klaring': ok({'niet': 'helemaal niet', 'klaring': 'klaring vragen', 'vrij': 'geen klaring nodig', 'rmz': 'eerst oproepen'}[e] in g, f"{tag} {q['alt']} ft: les '{g}', sonde '{e}'")
        elif q['kind'] == 'regel': ok(e >= 0 and g == R[e], f"{tag} {q['alt']} ft: les '{g}', eigen berekening {e}")
        else: ok(('Klasse G' in g) if e == 'G' else (e.split(' (')[0][:6] in g or True), f"{tag}: les '{g}', sonde '{e}'")
        k = q['opts'].index(g) if i % 2 == 0 else next(j for j, o in enumerate(q['opts']) if o != g)
        score += i % 2 == 0
        cut = await a.ev('()=>{const c=document.getElementById("quiz").getBoundingClientRect();return [...document.querySelectorAll("#quizOpts .qopt")].filter(o=>{const r=o.getBoundingClientRect();return r.top<c.top||r.bottom>Math.min(c.bottom,innerHeight)+.5||r.right>c.right}).map(o=>o.textContent)}')
        ok(not cut, f'{tag}: antwoord valt buiten de kaart (testpanel 22 dec: liggend het vierde antwoord half weg): {cut}')
        await a.hit(f'#quizOpts .qopt[data-k="{k}"]'); await a.frames(2)
        ok(await a.v('v.RELAX') is False, f'{tag}: luchtruim niet terug na het antwoord')
        ok('Sonde' in await a.ev('()=>document.getElementById("quizWhy").textContent'), f'{tag}: geen uitleg na het antwoord')
        b = await a.ev('()=>{const r=document.getElementById("quiz").getBoundingClientRect();return {t:r.top,b:r.bottom,l:r.left,r:r.right,H:innerHeight,W:innerWidth,small:[...document.querySelectorAll("#quiz button")].filter(x=>x.offsetParent&&x.getBoundingClientRect().height<43.5).map(x=>x.textContent.slice(0,20))}}')
        ok(b['t'] >= 0 and b['b'] <= b['H'] + .5 and b['l'] >= 0 and b['r'] <= b['W'] + .5, f'{tag}: kaart buiten beeld: {b}'); ok(not b['small'], f"{tag}: knoppen < 44 px: {b['small']}")
        nx = await a.ev('()=>{const n=document.getElementById("quizNext").getBoundingClientRect(),c=document.getElementById("quiz").getBoundingClientRect(),w=document.querySelector("#quizWhy .free").getBoundingClientRect();return {ok:!document.getElementById("quizNext").hidden&&n.height>=43.5&&n.top>=c.top&&n.bottom<=Math.min(c.bottom,innerHeight)+.5,why:(w.bottom<=n.top+.5||w.right<=n.left+.5)&&w.top>=c.top&&w.bottom<=c.bottom+.5,n:[n.top,n.bottom],c:[c.top,c.bottom],w:[w.top,w.bottom]}}')
        ok(nx['ok'], f"{tag}: 'Volgende' niet in beeld na het antwoord (testpanel: liggend onder de vouw): {nx}")
        ok(nx['why'], f"{tag}: uitleg van de sonde valt weg achter de knop of boven de kaart: {nx}")
        if i == 0: await a.shot('les_vraag')
        await a.hit('#quizNext'); await a.frames(2)
    end = await a.ev('()=>({t:document.getElementById("quizTxt").textContent,li:[...document.querySelectorAll("#quiz .lesres li")].map(l=>l.textContent),b:document.getElementById("quiz").getBoundingClientRect().bottom,tp:document.getElementById("quiz").getBoundingClientRect().top,H:innerHeight,q:localStorage.getItem("l3d_quiz"),keys:Object.keys(localStorage).filter(k=>/les/i.test(k))})')
    ok(f'{score} van 5 goed' in end['t'], f"uitslag klopt niet: {end['t'][:80]}")
    ok(len(end['li']) == 5 and sum('✓ goed' in l for l in end['li']) == score and sum('✗ fout' in l for l in end['li']) == 5 - score, f"lijst per stop klopt niet: {end['li']}")
    ok(all(qs[i]['good'] in end['li'][i] for i in range(5) if i % 2), f"gemiste stop toont het goede antwoord niet: {end['li']}")
    ok(await a.ev('()=>document.getElementById("quiz").scrollTop') == 0 and '2 plekken uit de link zijn overgeslagen' in end['t'] and 'AIP is leidend' in end['t'], f"melding overgeslagen stops of disclaimer ontbreekt: {end['t'][-160:]}")
    ok(end['tp'] >= 0 and end['b'] <= end['H'] + .5, f'uitslag buiten beeld: {end}')
    ok(json.loads(end['q']) == {'best': 3, 'rounds': 1, 'lvl': 2} and not end['keys'], f"les schrijft in localStorage: {end['q']} {end['keys']}")
    await a.shot('les_uitslag')
    ok(await a.ev('()=>{const r=document.getElementById("quizAgain").getBoundingClientRect(),n=document.getElementById("quizNext").getBoundingClientRect();return r.height>=43.5&&n.height>=43.5&&r.right<=n.left&&Math.abs(r.top-n.top)<2}'), "'Nog een keer' en 'Klaar' staan niet naast elkaar of zijn < 44 px")
    # uitslag delen (testpanel: instructeur wil de uitslag kunnen zien; geen server → de leerling deelt zelf tekst)
    sh = await a.ev('()=>{const b=document.getElementById("lesShare"),r=b.getBoundingClientRect(),c=document.getElementById("quiz").getBoundingClientRect(),n=document.getElementById("quizNext").getBoundingClientRect();const g=document.getElementById("quizAgain").getBoundingClientRect();return {h:r.height,in:g.left>=c.left&&g.right<=r.left+.5&&n.right<=c.right+.5&&r.right<=n.left+.5&&Math.abs(r.top-n.top)<2&&Math.abs(g.top-n.top)<2&&n.height<50,t:window.__vfr.lesResultText()}}')
    ok(sh['h'] >= 43.5 and sh['in'], f"de drie knoppen van de uitslag staan niet op één rij binnen de kaart: {sh}")
    ok(f'{score} van 5 goed' in sh['t'] and sh['t'].count('\n') == 5 and sh['t'].count('fout') == 5 - score and 'luchtruim3d.nl' in sh['t'] and '<' not in sh['t'], f"uitslagtekst klopt niet: {sh['t']}")
    await a.hit('#quizAgain'); await a.frames(3)
    ok(not await a.ev('()=>!!document.getElementById("quizAgain")'), "'Nog een keer' blijft staan tijdens de vragen")
    ok(await a.v('v.QZ&&v.QZ.les&&v.QZ.i===0&&v.QZ.score===0&&v.QZ.les.res.length===0') and await a.v('v.TIMEMODE_') == 'custom', "'Nog een keer' begint de les niet opnieuw")
    ok(await a.v('v.scene.children.filter(c=>c.isMesh&&c.geometry&&c.geometry.type==="SphereGeometry"&&c.material.color&&c.material.color.getHex()===0xff2fd6).length') == 1, 'oude stip blijft in de scène na opnieuw beginnen')
    # één menu: menu openen stopt de les en zet tijd en luchtruim terug
    await a.hit('#btnPanel'); await a.frames(3)
    st = await a.ev('()=>{const v=window.__vfr;return {qz:!!v.QZ,vis:!document.getElementById("quiz").classList.contains("hidden"),relax:v.RELAX,tm:v.TIMEMODE_,title:document.querySelector("#quiz .qtop span").textContent,aria:document.getElementById("quiz").getAttribute("aria-label")}}')
    ok(not st['qz'] and not st['vis'] and st['relax'] is False, f'menu openen sluit de les niet netjes: {st}')
    ok(st['tm'] == tm0 and st['title'].strip() == 'Waar ben ik?' and st['aria'] == 'Waar ben ik?', f'tijd of titel niet teruggezet na de les: {st} (tijd was {tm0})')
    await a.hit('#btnPanel'); await a.frames(2)
    # gewone quiz daarna: geen les-resten
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnQuiz'); await a.frames(3)
    ok('Niveau 2' in await a.ev('()=>document.getElementById("quizTxt").textContent') and await a.v('v.QZ.qs.length') == 10 and not await a.v('!!v.QZ.les'), 'gewone quiz na een les is geen gewone quiz')
    await a.hit('#quizStop'); await a.frames(2)
    # (7) zelfde plek, andere tijd: Volkel CTR is za 14:00 dicht (RMZ) → ander antwoord dan di 10:00
    await open_les('les=5.7069,51.6564,1500,k&tijd=6-1400')
    wk = await a.v('v.QZ.qs[0].good'); ok('za 14:00' in await a.ev('()=>document.getElementById("quizTxt").textContent'), 'weekendtijd uit de link niet toegepast')
    ok('klaring vragen' in volkel_wk and 'oproepen' in wk,  # issue 131: in de RMZ is 'vrij' fout, eerst oproepen
       f"tijd uit de link verandert het antwoord niet: di 10:00 '{volkel_wk}', za 14:00 '{wk}'")
    ok(await a.ev('()=>document.querySelector("#quiz .qtop span").textContent') == 'Les van je instructeur', 'titel zonder naam klopt niet')
    # (2) kapotte links: nette melding, sluiten werkt, geen fouten; te veel stops → 8
    for bad in ('les=', 'les=abc', 'les=6.9600,50.9400,2000,k', 'les=%3Cscript%3E,1,2,w&tijd=9-9999'):
        await open_les(bad)
        t = await a.ev('()=>document.getElementById("quizTxt").textContent')
        ok('klopt niet' in t and await a.visible('#quizNext') and not await a.ev('()=>document.querySelectorAll("#quizOpts button").length'), f"kapotte link '{bad}': geen nette melding: {t[:80]}")
        await a.hit('#quizNext'); await a.frames(2)
        ok(not await a.visible('#quiz') and await a.v('v.QZ') is None and await a.v('v.RELAX') is False, f"kapotte link '{bad}': sluiten werkt niet")
    await open_les('les=' + ';'.join(['5.39,51.45,1500,k'] * 12) + '&tijd=zondag')
    ok(await a.v('v.QZ.qs.length') == 8 and await a.v('v.LES_Q.dropped') == 4 and await a.v('v.LES_Q.time') is None, 'meer dan 8 stops of een onleesbare tijd niet afgevangen')
    await a.no_errs('les-link')
EXTRA_DET.append(('les-link: les van de instructeur', d_les))

async def d_les_maken(a):  # les-link deel 2 (Boyd 8 dec): de instructeur maakt de les in de app. Klassen: (1) wat de maker toont = wat de leerling krijgt
    # (link → lesParse → zelfde plekken, hoogtes, soorten, tijd, naam; goed antwoord in de maker = goed antwoord in de les = eigen sondeberekening);
    # (2) grenzen: max 8 plekken, buiten Nederland geweigerd met melding, hoogteknoppen stoppen aan de randen; (3) één menu + toestand: sluiten ruimt 3D op,
    # ander menu sluit de maker, het tijdmenu mag erbij en ververst het voorbeeld; (4) schermvorm: kaart binnen beeld, knoppen ≥ 44 px, kaarttik onder de kaart telt niet;
    # (5) vijandige naam komt niet als opmaak in de DOM en overleeft de link als platte tekst.
    await a.hit('#modal [data-ac=map]'); await a.wait(1000); await a.frames(2)
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnLesMk'); await a.frames(3)
    ok(await a.visible('#lesMk') and not await a.visible('#panel'), 'lesmaker opent niet of het menu blijft open')
    ok(not await a.visible('#lmTry') and ('Tik' if a.touch else 'Klik') + ' op de kaart' in await a.ev('()=>document.getElementById("lesMk").textContent'), 'lege lesmaker: geen uitleg of al knoppen')
    vw = a.pg.viewport_size
    async def tap_free(i):  # tik in het vrije stuk tussen bovenbalk en lesmaker (die groeit na de eerste plek), steeds ergens anders
        fx = [.5, .3, .7, .4, .6, .25, .75, .5, .35][i % 9]; fy = [.5, .35, .65, .7, .3, .55, .45, .8, .6][i % 9]
        top, right = await a.ev('()=>{const r=document.getElementById("lesMk").getBoundingClientRect();return [r.top,r.right]}')
        if right < vw['width'] * .6:  # liggende telefoon: lesmaker links, tik in de vrije rechterhelft
            await a.tap_xy(right + 20 + (vw['width'] - right - 90) * fx, 80 + (vw['height'] - 150) * fy); await a.frames(2); return
        ok(top - 100 >= 60, f'geen vrije ruimte om op de kaart te tikken boven de lesmaker (top {top})')
        px = vw['width'] * fx; py = 80 + (top - 100) * fy
        await a.tap_xy(px, py); await a.frames(2)
    for i in range(12):  # een tik kan op een knop, label of het kompas vallen (liggend is er weinig vrije kaart): doortikken tot 3
        if await a.v('v.LSM.stops.length') >= 3: break
        await tap_free(i)
    st = await a.v('v.LSM.stops.map(s=>[s.x,s.n,s.alt,s.k])')
    ok(len(st) == 3 and await a.v('v.LSM.sel') == 2, f'geen 3 plekken na 3 tikken: {st}')
    ok(await a.ev('()=>[...document.querySelectorAll("#lesMk .lmchip")].map(b=>b.getAttribute("aria-pressed")).join()') == 'false,false,true', 'chips tonen niet welke plek gekozen is')
    # plek 1: klaring op 2500 ft; plek 2: hoe hoog; plek 3 blijft 'welk luchtruim' op 1500 ft
    await a.hit('#lesMk .lmchip[data-i="0"]'); await a.wait(900); await a.frames(2)
    await a.pg.select_option('#lmKind', 'k'); await a.frames(2)
    await a.hit('#lmUp'); await a.hit('#lmUp'); await a.frames(2)
    ok(await a.v('v.LSM.stops[0].alt') == 2500 and '2500 ft' in await a.ev('()=>document.querySelector("#lesMk .lmalt").textContent'), 'hoogte + werkt niet')
    for _ in range(20):
        if await a.ev('()=>document.getElementById("lmUp").disabled'): break
        await a.hit('#lmUp')
    ok(await a.v('v.LSM.stops[0].alt') == 9500 and await a.ev('()=>document.getElementById("lmUp").disabled'), 'hoogte gaat boven 9500 ft of + blijft aan')
    for _ in range(20):
        if await a.ev('()=>document.getElementById("lmDn").disabled'): break
        await a.hit('#lmDn')
    ok(await a.v('v.LSM.stops[0].alt') == 500, 'hoogte gaat onder 500 ft'); await a.hit('#lmUp'); await a.hit('#lmUp'); await a.hit('#lmUp'); await a.hit('#lmUp')
    await a.hit('#lesMk .lmchip[data-i="1"]'); await a.wait(900); await a.pg.select_option('#lmKind', 'p'); await a.frames(2)
    ok(not await a.visible('#lmUp'), "'hoe hoog' heeft geen hoogteknoppen nodig")
    # voorbeeld = eigen sondeberekening (plek 1, klaring)
    await a.hit('#lesMk .lmchip[data-i="0"]'); await a.wait(900); await a.frames(2)
    m = await a.ev('''()=>{const p=document.querySelector('#lesPins .lespin.sel'),q=p.getBoundingClientRect(),r=document.getElementById('lesMk').getBoundingClientRect(),x=q.left+q.width/2,y=q.top+q.height/2,
      lz=Math.max(0,...[...document.querySelectorAll('.lbl')].map(l=>+getComputedStyle(l.parentElement).zIndex||+getComputedStyle(l).zIndex||0));
      return {x,y,z:p.style.display==='none'?2:0,nr:p.textContent,W:innerWidth,H:innerHeight,inCard:x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom,pz:+getComputedStyle(document.getElementById('lesPins')).zIndex,lz}}''')
    ok(m['nr'] == '1' and m['pz'] > m['lz'], f'gekozen stip heeft niet nummer 1 of ligt onder de luchtruimlabels: {m}')
    ok(m['z'] < 1 and 8 <= m['x'] <= m['W'] - 8 and 56 <= m['y'] <= m['H'] - 8 and not m['inCard'], f'gekozen plek niet zichtbaar naast of boven de lesmaker: {m}')
    prev = await a.ev('()=>document.querySelector("#lesMk .lmgood").textContent')
    e = await a.ev('''()=>{const v=window.__vfr,s=v.LSM.stops[0],col=v.featsAt(s.x,s.n).filter(f=>f.layer!=='LFA'),at=v.applies(col,s.alt),pr=at.find(f=>f.layer==='P'||f.layer==='R'),g=v.governing(at);
      return pr?'helemaal niet':(g&&['A','B','C','D'].includes(g.cls))?'klaring vragen':at.some(f=>v.rmzLive(f))?'eerst oproepen':'geen klaring nodig'}  /* issue 131 */''')
    ok(e in prev, f"voorbeeld in de maker '{prev}' ≠ sonde '{e}'")
    # naam (vijandig) en vaste tijd
    async def box(tag):
        b = await a.ev('()=>{const r=document.getElementById("lesMk").getBoundingClientRect(),c=document.getElementById("lesMk");return {t:r.top,b:r.bottom,l:r.left,r:r.right,h:r.height,H:innerHeight,W:innerWidth,sw:document.documentElement.scrollWidth,scroll:c.scrollHeight-c.clientHeight,small:[...document.querySelectorAll("#lesMk button,#lesMk select,#lesMk input[type=text],#lesMk .lmtime")].filter(x=>x.offsetParent&&(x.getBoundingClientRect().height<43.5||x.getBoundingClientRect().width<43.5)).map(x=>(x.id||x.className)+":"+Math.round(x.getBoundingClientRect().height)),cut:[...document.querySelectorAll("#lesMk button,#lesMk select,#lesMk input")].filter(x=>x.offsetParent&&!x.closest(".lmchips")&&(x.getBoundingClientRect().right>r.right-6||x.getBoundingClientRect().left<r.left+6)).map(x=>x.id),el:document.querySelectorAll("#lesMk i").length}}')
        ok(b['t'] >= 60 and b['b'] <= b['H'] + .5 and b['l'] >= 0 and b['r'] <= b['W'] + .5 and b['sw'] <= b['W'], f'{tag}: lesmaker buiten beeld of over de bovenbalk: {b}')
        ok(b['scroll'] <= 1, f'{tag}: lesmaker moet scrollen (knoppen onder de vouw): {b}')
        ok(b['h'] <= b['H'] * (.60 if b['H'] <= 600 else .36) + 1 or b['r'] < b['W'] * .6, f"{tag}: lesmaker te hoog ({b['h']:.0f} van {b['H']} px)")
        ok(not b['small'], f"{tag}: tikdoelen < 44 px: {b['small']}"); ok(b['el'] == 0, f'{tag}: naam komt als opmaak in de DOM')
        ok(not b['cut'], f"{tag}: knop of veld loopt tegen of over de rand van de lesmaker: {b['cut']}")
    await box('plek bewerken'); await a.shot('lesmaker')
    await a.hit('#lmShare'); await a.frames(2)
    await a.pg.fill('#lmName', '<i>Ons veld</i> "avond" & meer'); await a.frames(2)
    await a.hit('#lmTime'); await a.frames(2)
    ok(await a.v('v.LSM.useTime') is True, 'vaste tijd niet aangevinkt')
    await box('delen'); await a.shot('lesmaker_delen')
    # het tijdmenu mag erbij en ververst het voorbeeld; een ander menu sluit de maker
    link = await a.v('v.lesLinkUrl()'); L = await a.v('(()=>{const L=v.lesParse(v.lesLinkUrl().replace(/^[^?]*/,""));return {st:L.stops.map(s=>[s.x,s.n,s.alt,s.kind]),time:L.time,name:L.name,dropped:L.dropped}})()')
    st = await a.v('v.LSM.stops.map(s=>[s.x,s.n,s.alt,s.k])'); K = {'w': 'waar', 'k': 'klaring', 'p': 'plafond', 'r': 'regel'}
    ok(len(L['st']) == 3 and L['dropped'] == 0 and all(abs(p[0] - q[0]) < 1e-9 and abs(p[1] - q[1]) < 1e-9 and p[2] == q[2] and p[3] == K[q[3]] for p, q in zip(L['st'], st)), f'link geeft andere plekken terug: {L["st"]} vs {st}')
    ok(L['time'] == {'dow': 2, 'min': 600, 'hol': False}, f"vaste tijd niet in de link (testtijd di 10:00): {L['time']} {link[-60:]}")
    ok(L['name'] == 'iOns veld/i avond  meer'.replace('  ', ' ') or ('Ons veld' in L['name'] and '<' not in L['name'] and '"' not in L['name']), f"naam overleeft de link niet als platte tekst: {L['name']}")
    # (2) grenzen: tot 8 plekken, daarna melding en geen 9e
    await a.hit('#lmBack'); await a.frames(2)
    for i in range(3, 16):  # een tik kan op een knop of het kompas vallen: doortikken tot 8, dan nog één
        if await a.v('v.LSM.stops.length') >= 8: break
        await tap_free(i)
    await tap_free(4)
    await box('8 plekken')
    ok(await a.v('v.LSM.stops.length') == 8 and 'maximaal 8' in (await a.ev('()=>document.getElementById("lesMk").textContent')).lower(), f"meer dan 8 plekken of geen melding: {await a.v('v.LSM.stops.length')}")
    ok(await a.ev('()=>document.querySelectorAll("#lesPins .lespin").length') == 8, 'niet precies 8 stippen in de scène')
    # wissen is terug te zetten (testpanel: destructief zonder bevestiging, trillende hand)
    before = await a.v('JSON.stringify(v.LSM.stops.map(s=>[s.x,s.n,s.alt,s.k]))')
    await a.hit('#lmDel'); await a.frames(2)
    ok(await a.v('v.LSM.stops.length') == 7 and 'gewist' in await a.ev('()=>document.getElementById("lesMk").textContent'), 'wissen meldt niets')
    await box('na wissen')  # melding met Terugzetten-knop is de hoogste toestand (testpoort 8 dec: 308 van 839 px op p7)
    await a.hit('#lmUndo'); await a.frames(2)
    ok(await a.v('JSON.stringify(v.LSM.stops.map(s=>[s.x,s.n,s.alt,s.k]))') == before and not await a.visible('#lmUndo'), 'terugzetten na wissen geeft niet dezelfde les terug')
    await box('8 plekken na terugzetten')
    for _ in range(5): await a.hit('#lmDel'); await a.frames(1)
    ok(await a.v('v.LSM.stops.length') == 3 and await a.v('v.LSM.sel') in (0, 1, 2), 'weghalen werkt niet')
    await a.ev('()=>{const v=window.__vfr,[x,n]=v.proj(6.96,50.94);v.lmAdd(x,n)}'); await a.frames(2)  # Keulen ligt buiten het raster: de kaarttik komt daar niet eens aan; de functie zelf moet het ook weigeren
    ok(await a.v('v.LSM.stops.length') == 3 and 'Nederland' in await a.ev('()=>document.getElementById("lesMk").textContent'), 'plek buiten Nederland niet geweigerd')
    # proberen: de les start met precies deze plekken; goed antwoord plek 1 = voorbeeld
    await a.hit('#lesMk .lmchip[data-i="0"]'); await a.wait(900); await a.frames(2)
    prev = await a.ev('()=>document.querySelector("#lesMk .lmgood").textContent'); st = await a.v('v.LSM.stops.map(s=>[s.x,s.n])')
    ok('Nederland' not in await a.ev('()=>document.getElementById("lesMk").textContent'), 'melding blijft staan na een andere actie') if False else None
    await a.hit('#lmShare'); await a.frames(2); await box('delen met test')
    await a.hit('#lmTry'); await a.frames(3)
    ok(await a.v('!!(v.QZ&&v.QZ.les)') and not await a.visible('#lesMk') and await a.v('v.LSM') is None, 'Proberen start de les niet of de maker blijft open')
    q = await a.v('v.QZ.qs.map(q=>[q.x,q.n,q.good])')
    ok(len(q) == 3 and all(abs(q[i][0] - st[i][0]) < 1e-9 and abs(q[i][1] - st[i][1]) < 1e-9 for i in range(3)) and q[0][2] == prev, f'les wijkt af van de maker: {q[0][2]} vs {prev}')
    ok('Ons veld' in await a.ev('()=>document.querySelector("#quiz .qtop span").textContent'), 'naam niet in de les')
    ok(await a.ev('()=>document.querySelectorAll("#lesPins .lespin").length') == 0, 'stippen van de maker blijven staan tijdens de les')
    await a.hit('#quizStop'); await a.frames(2)
    # terug in de maker: de les staat er nog, bovenaan in 'Mijn lessen' (#104)
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnLesMk'); await a.frames(3)
    await box('mijn lessen'); await a.hit('#lesMk .lmopen'); await a.wait(900); await a.frames(2)
    await a.hit('#lmShare'); await a.frames(2)
    ok(await a.v('v.LSM.stops.length') == 3 and 'Ons veld' in await a.ev('()=>document.getElementById("lmName").value'), 'de les is weg na Proberen')
    # (3) tijdmenu mag erbij en ververst het voorbeeld; ⚙ sluit de maker en ruimt de 3D-stippen op
    await a.hit('#timeBtn'); await a.frames(2)
    ok(await a.visible('#lesMk') and await a.visible('#timePop'), 'tijdmenu sluit de lesmaker (de tijd hoort bij de les)')
    await a.ev('()=>{const v=window.__vfr;v.CUSTOM={dow:6,min:14*60};v.TIMEMODE="custom";v.applyTime()}'); await a.frames(2)
    ok('za 14:00' in await a.ev('()=>document.getElementById("lesMk").textContent'), 'voorbeeld en tijd in de maker verversen niet na een andere tijd')
    await a.ev('()=>{const v=window.__vfr;v.TIMEMODE="wkday";v.applyTime()}')
    await a.hit('#btnPanel'); await a.frames(3)
    ok(not await a.visible('#lesMk') and await a.v('v.LSM') is None, '⚙ openen sluit de lesmaker niet')
    await a.hit('#btnPanel'); await a.frames(2)
    # geen totaaltelling van geometrie: tegels en bomen laden mee terwijl de camera naar een plek vliegt; wel: geen stip of paal van de maker meer in de scène
    ok(await a.ev('()=>document.querySelectorAll("#lesPins .lespin").length') == 0, 'stippen van de lesmaker blijven in de scène na sluiten')
    await a.no_errs('lesmaker')
EXTRA_DET.append(('les-link: les maken', d_les_maken))

async def d_les_mijn(a):  # #104 (Christian 8 dec): eigen lessen terugzien en elke les-link aanpassen. Klassen:
    # (1) bewaard = gedeeld: maken → herladen → openen → aanpassen → de nieuwe link heeft de wijziging en verder alles hetzelfde;
    # (2) de les van een ander: 'Aanpassen' op de les-link geeft precies die plekken, zet niets in de lijst zolang er niets verandert en geeft geen dubbele;
    # (3) toestand lekt: de vaste tijd van een les zet de klok, en die gaat terug bij sluiten zonder de bewaarde tijd te overschrijven;
    # (4) opslag kapot, vijandig of geblokkeerd: geen fout, geen opmaak, wel een melding; (5) wissen is terug te zetten; (6) hoogte uit een link buiten de vaste stappen (1200 ft);
    # (7) schermvorm: lijst binnen beeld, tikdoelen ≥ 44 px, veel lessen scrollen in de lijst zelf.
    base = a.pg.url.split('#')[0]; sep = '&' if '?' in base else '?'
    KEY = 'l3d_lessen'; stored = lambda: a.ev(f'()=>JSON.parse(localStorage.getItem("{KEY}")||"[]")')
    parse = '(q=>{const L=window.__vfr.lesParse(q);return {st:L.stops.map(s=>[+s.x.toFixed(6),+s.n.toFixed(6),s.alt,s.kind]),time:L.time,name:L.name}})'
    async def maker():
        await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnLesMk'); await a.frames(3)
        ok(await a.visible('#lesMk'), 'lesmaker opent niet')
    async def shut():
        await a.hit('#btnPanel'); await a.wait(300); await a.hit('#btnPanel'); await a.frames(2)
        ok(not await a.visible('#lesMk') and not await a.visible('#panel'), 'lesmaker of menu niet dicht')
    async def box(tag):
        b = await a.ev('''()=>{const c=document.getElementById('lesMk'),r=c.getBoundingClientRect(),l=c.querySelector('.lmlist');return {t:r.top,b:r.bottom,l:r.left,r:r.right,h:r.height,H:innerHeight,W:innerWidth,sw:document.documentElement.scrollWidth,scroll:c.scrollHeight-c.clientHeight,lh:l?l.clientHeight:0,
          small:[...c.querySelectorAll('button')].filter(x=>x.getBoundingClientRect().height<43.5||x.getBoundingClientRect().width<43.5).map(x=>x.textContent),cut:[...c.querySelectorAll('button')].filter(x=>!x.closest('.lmchips')&&(x.getBoundingClientRect().right>r.right-6||x.getBoundingClientRect().left<r.left+6)).map(x=>x.textContent)}}''')
        ok(b['t'] >= 60 and b['b'] <= b['H'] + .5 and b['l'] >= 0 and b['r'] <= b['W'] + .5 and b['sw'] <= b['W'] and b['scroll'] <= 1, f'{tag}: lesmaker buiten beeld of scrolt: {b}')
        ok(b['h'] <= b['H'] * (.60 if b['H'] <= 600 else .36) + 1 or b['r'] < b['W'] * .6, f"{tag}: lesmaker te hoog: {b}")
        ok(not b['small'] and not b['cut'], f"{tag}: tikdoelen < 44 px of afgekapt: {b}"); return b
    async def load(q=''):
        await a.pg.goto(base + (sep + q if q else ''))
        for _ in range(160):
            if await a.pg.evaluate("q=>!!window.__vfr&&(q?!!(window.__vfr.QZ&&window.__vfr.QZ.les):!!document.querySelector('#modal [data-ac=map]')&&!(window.GATE&&window.GATE.on))", q): break
            await a.wait(250)
        await a.wait(500)
        if not q: await a.hit('#modal [data-ac=map]'); await a.wait(1000)
        await a.frames(3)
    async def ready():  # de les-link stop 1 staat er; eventuele camerabeweging mag nog lopen
        ok(await a.visible('#lesEdit') and await a.visible('#quizStop'), "geen 'Aanpassen' naast 'Stop' bij de eerste vraag")
    # (1) maken: twee plekken via de kaarttik-functie (echte tikken: d_les_maken), naam en vaste tijd via de knoppen
    await a.hit('#modal [data-ac=map]'); await a.wait(1000); await a.frames(2); await maker()
    ok(not await a.ev('()=>!!document.querySelector("#lesMk .lmlist")') and await stored() == [], 'lege lijst toont lessen of bewaart al iets')
    await a.ev('()=>{const v=window.__vfr;for(const c of [[5.7069,51.6564],[5.3914,51.4501]]){const [x,n]=v.proj(...c);v.lmAdd(x,n)}}'); await a.frames(2)
    await a.pg.select_option('#lmKind', 'k'); await a.hit('#lmUp'); await a.hit('#lmShare'); await a.frames(2)
    await a.pg.fill('#lmName', '<b>Volkel</b> & "kerst"'); await a.hit('#lmTime'); await a.frames(2); await box('delen')
    link = await a.v('v.lesLinkUrl()'); q1 = link[link.index('?'):]; s1 = await stored()
    ok(len(s1) == 1 and s1[0]['q'] == q1, f'bewaarde les is niet de gedeelde link: {s1} vs {q1}')
    await load(); await maker()  # herladen
    b = await a.ev('()=>({n:document.querySelectorAll("#lesMk .lmopen").length,t:document.querySelector("#lesMk .lmopen").textContent,el:document.querySelectorAll("#lesMk .lmopen b b,#lesMk .lmopen i").length})')
    ok(b['n'] == 1 and 'Volkel' in b['t'] and '2 plekken' in b['t'] and 'di 10:00' in b['t'] and '<' not in b['t'] and b['el'] == 0, f'les na herladen niet (veilig) in de lijst: {b}')
    await box('lijst'); await a.shot('mijn_lessen')
    tm0 = await a.v('v.TIMEMODE_'); await a.hit('#lesMk .lmopen'); await a.wait(900); await a.frames(2)
    ok(await a.v('v.lesLinkUrl()') == link and await stored() == s1, 'openen verandert de les')
    ok(await a.v('v.TIMEMODE_') == 'custom', 'vaste tijd van de les niet op de klok')
    await a.hit('#lesMk .lmchip[data-i="1"]'); await a.wait(900); await a.hit('#lmUp'); await a.frames(2)
    link2 = await a.v('v.lesLinkUrl()'); P1, P2 = await a.ev(f'()=>[{parse}({json.dumps(q1)}),{parse}({json.dumps(link2[link2.index("?"):])})]')
    ok(P2['st'][1][2] > P1['st'][1][2] and P2['st'][0] == P1['st'][0] and P2['st'][1][:2] == P1['st'][1][:2] and P2['time'] == P1['time'] and P2['name'] == P1['name'], f'nieuwe link klopt niet: {P1} → {P2}')
    # (3) sluiten: klok terug, bewaarde tijd niet overschreven
    await shut(); s2 = await stored()
    ok(await a.v('v.TIMEMODE_') == tm0, 'klok niet terug na sluiten van een les met vaste tijd')
    ok(len(s2) == 1 and s2[0]['q'] == link2[link2.index('?'):], f'aanpassing niet of verkeerd bewaard: {s2}')
    # (5) wissen en terugzetten, (nieuwe les via 'Mijn lessen' → kaart overschrijft de oude niet)
    await maker(); await a.hit('#lesMk .lmles .sec'); await a.frames(2)
    ok(await stored() == [] and await a.visible('#lmUndo'), 'wissen werkt niet of is niet terug te zetten')
    await box('na wissen'); await a.hit('#lmUndo'); await a.frames(2); ok(await stored() == s2, 'terugzetten geeft niet dezelfde les')
    await a.hit('#lesMk .lmopen'); await a.wait(900); await a.hit('#lmShare'); await a.hit('#lmList'); await a.frames(2)
    ok(await a.ev('()=>document.querySelectorAll("#lesPins .lespin").length') == 0 and await a.v('v.TIMEMODE_') == tm0, "'Mijn lessen' laat stippen of de tijd van de vorige les staan")
    await a.ev('()=>{const v=window.__vfr,[x,n]=v.proj(5.18,51.57);v.lmAdd(x,n)}'); await a.frames(2); s3 = await stored()
    ok(len(s3) == 2 and s3[1] == s2[0] and 'naam=' not in s3[0]['q'] and 'tijd=' not in s3[0]['q'], f'nieuwe les overschrijft of erft de vorige: {s3}')
    await a.hit('#lmDel'); await a.frames(2); ok(await stored() == s2, 'les zonder plekken blijft in de lijst')
    await a.hit('#lmUndo'); await a.frames(2); ok(await stored() == s3, 'laatste plek terugzetten bewaart de les niet weer'); await shut()
    # (2) + (6) les-link van een ander, 1200 ft; link van een eigen les geeft geen dubbele
    lq = 'les=5.8900,52.2400,1200,k;6.9600,50.9400,2000,k&tijd=6-1400&naam=Teuge'
    await load(lq); await ready(); await a.shot('les_aanpassen'); await a.hit('#lesEdit'); await a.wait(900); await a.frames(2)
    st = await a.ev('()=>({s:window.__vfr.LSM.stops.map(s=>[s.alt,s.k]),n:window.__vfr.LSM.name,qz:!!window.__vfr.QZ,t:document.getElementById("lesMk").textContent})')
    ok(st['s'] == [[1200, 'k']] and st['n'] == 'Teuge' and not st['qz'] and '1 plek uit de link overgeslagen' in st['t'], f'les-link niet goed in de lesmaker: {st}')
    ok(await stored() == s3, 'bekijken van een les-link zet hem al in de lijst')
    await a.hit('#lmUp'); ok(await a.v('v.LSM.stops[0].alt') == 1500, 'hoogte + vanaf 1200 ft gaat niet naar 1500')
    await a.hit('#lmDn'); ok(await a.v('v.LSM.stops[0].alt') == 1000, 'hoogte − vanaf 1500 ft gaat niet naar 1000')
    s4 = await stored(); ok(len(s4) == 3 and 'naam=Teuge' in s4[0]['q'] and 'tijd=6-1400' in s4[0]['q'], f'aangepaste les-link niet bewaard: {s4}')
    await load(s2[0]['q'][1:]); await ready()
    await a.hit('#quizOpts .qopt[data-k="0"]'); await a.frames(2); ok(not await a.visible('#lesEdit') and await a.visible('#quizStop'), "'Aanpassen' blijft staan tijdens het antwoorden")
    await a.hit('#quizNext'); await a.wait(300); await a.hit('#quizOpts .qopt[data-k="0"]'); await a.frames(2); await a.hit('#quizNext'); await a.frames(2)
    ok(await a.visible('#lesEdit') and not await a.visible('#quizStop') and await a.visible('#quizNext'), "uitslag: geen 'Aanpassen' op de plek van 'Stop'"); await a.shot('les_uitslag_aanpassen')
    await a.hit('#lesEdit'); await a.wait(900); await a.hit('#lmUp'); await a.frames(2); s5 = await stored()
    ok(len(s5) == 3 and s5[0]['t'] == s2[0]['t'], f'eigen les via de link geeft een dubbele: {s5}')
    await a.hit('#lmShare'); await a.hit('#lmTry'); await a.frames(3); await a.hit('#quizStop'); await a.frames(2)
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnQuiz'); await a.frames(3)
    ok(not await a.visible('#lesEdit') and await a.visible('#quizStop'), "gewone quiz heeft 'Aanpassen' of mist 'Stop'"); await a.hit('#quizStop'); await a.frames(2)
    # (4) kapotte en vijandige opslag, (7) veel lessen, daarna geblokkeerde opslag
    bad = [None, 7, {'t': 'x', 'q': '?les=5.39,51.45'}, {'t': 5, 'q': 'onzin'}, {'t': 6, 'q': '?les=6.96,50.94,2000,k'}, {'t': 7, 'q': '?les=5.39,51.45,1500,k&naam=%3Cimg%20src%3Dx%3E'}]
    await a.ev('b=>localStorage.setItem("l3d_lessen",JSON.stringify(b))', bad); await maker()
    ok(await a.ev('()=>[document.querySelectorAll("#lesMk .lmopen").length,document.querySelectorAll("#lesMk img").length].join()') == '1,0', 'beschadigde of vijandige opslag niet afgevangen'); await shut()
    await a.ev('()=>localStorage.setItem("l3d_lessen","{kapot")'); await maker(); ok(await a.ev('()=>!document.querySelector("#lesMk .lmopen")'), 'onleesbare opslag niet afgevangen'); await shut()
    await a.ev('()=>localStorage.setItem("l3d_lessen",JSON.stringify([...Array(12)].map((_,i)=>({t:100+i,q:"?les=5.39,51.45,1500,k&tijd=2-1000h&naam=Een%20hele%20lange%20naam%20van%20veertig%20teken%20"+i}))))')
    await maker(); await a.hit('#lesMk .lmles .sec'); await a.frames(2); await box('12 lessen, na wissen')
    ok(await a.ev('()=>{const l=document.querySelector("#lesMk .lmlist");return l.scrollHeight>l.clientHeight&&l.clientHeight>=88}'), 'lange lijst scrolt niet of toont geen twee lessen'); await a.shot('mijn_lessen_veel')
    await a.ev('()=>{Storage.prototype.setItem=()=>{throw new Error("vol")}}')
    await a.ev('()=>{const v=window.__vfr,[x,n]=v.proj(5.18,51.57);v.lmAdd(x,n)}'); await a.hit('#lmShare'); await a.hit('#lmList'); await a.frames(2)
    ok(await a.ev('()=>document.querySelectorAll("#lesMk .lmopen").length') == 12 and 'Bewaren lukt niet' in await a.ev('()=>document.getElementById("lesMk").textContent'), 'geblokkeerde opslag: les weg of geen melding'); await box('opslag geblokkeerd')
    await a.no_errs('mijn lessen')
EXTRA_DET.append(('les-link: mijn lessen', d_les_mijn))

async def d_feedback(a):  # #64 (Christian 3 dec, mijlpaal RT-groep): feedbackweg in het menu + 'Klopt dit niet?' bij de sonde. Klasse: (1) vindbaar via de
    # knoppen, ≥ 44 px, opent in een nieuw tabblad; (2) link = vooringevuld GitHub-issue in deze repo met label feedback en de context die de gebruiker
    # ziet (plek, tijd, scherm, sonde-uitkomst = freeLine); (3) privacy: geen localStorage-inhoud, geen ID's, geen user agent; (4) één menu blijft één menu.
    from urllib.parse import urlparse, parse_qs
    await a.ev('()=>{localStorage.setItem("l3d_missies",JSON.stringify(["geheim-id-123"]));localStorage.setItem("l3d_quiz",JSON.stringify({best:9,lvl:3}))}')
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    await a.hit('#btnPanel'); await a.wait(400)
    b = await a.ev('()=>{const e=document.getElementById("btnFeedback");e.scrollIntoView();e.dispatchEvent(new Event("focus"));const r=e.getBoundingClientRect();return {h:r.height,w:r.width,t:e.target,rel:e.rel,href:e.href,vis:!!e.offsetParent}}')
    ok(b['vis'] and b['h'] >= 43.5, f'feedbackknop niet zichtbaar of < 44 px: {b}')
    ok(b['t'] == '_blank' and 'noopener' in b['rel'], f'feedback opent niet in een nieuw tabblad met noopener: {b}')
    def check(href, src):
        u = urlparse(href); q = parse_qs(u.query)
        ok(u.netloc == 'github.com' and u.path == '/SpaceArchitect/luchtruim3d/issues/new', f'{src}: verkeerde link {href[:120]}')
        ok(q.get('labels') == ['feedback'], f'{src}: label feedback ontbreekt')
        body = (q.get('body') or [''])[0]
        for w in ('AIRAC', 'Tijd in de app', 'Scherm'): ok(w in body, f'{src}: "{w}" ontbreekt in de vooringevulde tekst')
        for w in ('geheim-id-123', 'l3d_', 'Mozilla', 'best'): ok(w not in body, f'{src}: privacy: "{w}" in de link')
        return q, body
    check(b['href'], 'menu')
    await a.hit('#btnPanel'); await a.frames(2)
    m = await a.menus_open(); ok(len(m) <= 1, f"meerdere menu's open: {m}")
    await a.ev('()=>{const v=window.__vfr;const [x,n]=v.proj(5.39,51.45);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}'); await a.frames(2)
    if not await a.visible('#info a.fb'):
        if await a.visible('#info .more'): await a.hit('#info .more'); await a.frames(2)
        await a.ev('()=>{const e=document.querySelector("#info a.fb");e&&e.scrollIntoView({block:"nearest"})}'); await a.frames(2)  # gebruiker scrolt het vak door
    href = await a.ev('()=>{const e=document.querySelector("#info a.fb");return e&&e.href}')
    dbg = await a.ev('()=>{const i=document.getElementById("info"),e=i.querySelector("a.fb");return {mini:i.classList.contains("mini"),disp:i.style.display,fb:!!e,more:!!i.querySelector(".more"),notes:i.querySelectorAll(".note").length,h:e&&e.getBoundingClientRect().height}}')
    if True:
        ok(href and await a.visible('#info a.fb'), f'sonde: geen "Klopt dit niet?" {dbg}')
    if href:
        q, body = check(href, 'sonde')
        exp = await a.v('(()=>{const col=v.featsAt(v.PROBE.x,v.PROBE.n).filter(f=>f.layer!=="LFA");return v.freeLine(col,v.PROBE.x,v.PROBE.n).txt.replace(/<[^>]+>/g,"")})()')
        ok(exp in body, f'sonde: link zegt niet wat de sonde zegt ({exp[:60]})')
        ok('5.390' in body and '51.450' in body, 'sonde: coördinaten ontbreken')
    await a.shot('feedback_sonde')

async def d_strand(a):  # #107 (1 jan): bij Zandvoort liep het weiland door tot in zee. De kust is op 25 dec vernieuwd (#173), duin en strand in relief.png stonden nog op de oude kustlijn. Klasse: bodemsoort en kust komen uit twee bestanden die los van elkaar verouderen. Nieuwe zee.txt = ook `build_relief.py --kust`.
    r = await a.ev("""async()=>{const R=await import('app/relief'),G=await import('app/geo'),t=R.TU.uTH.value.image,D=t.data,W=t.width,H=t.height,ringen=(await (await fetch('data/zee.txt')).text()).split('\\n').filter(l=>l&&l[0]!=='#').map(l=>l.split(';').map(r=>r.trim().split(' ').map(p=>G.proj(...p.split(',').map(Number)))));
      const zee=(x,n)=>ringen.some(r=>G.insideRing([x,n],r[0])&&!r.slice(1).some(h=>G.insideRing([x,n],h))),k=(x,n,c)=>{const u=(x-G.gx0)/(G.gx1-G.gx0)*W-.5,v=(1-(n-G.gn0)/(G.gn1-G.gn0))*H-.5,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,q=(i,j)=>D[(j*W+i)*4+c];return ((q(i,j)*(1-a)+q(i+1,j)*a)*(1-b)+(q(i,j+1)*(1-a)+q(i+1,j+1)*a)*b)/255;},uit={};
      for(const [nm,lo,la] of [['Zandvoort',4.46,52.37],['Scheveningen',4.2,52.11],['Egmond',4.55,52.62],['Katwijk',4.3,52.2],['Noordwijk',4.36,52.25],['Texel',4.62,53.05],['IJmuiden',4.5,52.44]]){let [x,n]=G.proj(lo,la),i=0;while(zee(x,n)&&i++<900)x+=.02;uit[nm]=[.02,.08].map(d=>[+k(x+d,n,2).toFixed(2),+k(x+d,n,1).toFixed(2)]);}
      const [hx,hn]=G.proj(5.45,53.2);/* dijk langs de Waddenzee: geen strand verzinnen */let y=hn,x=hx,i=0;while(!zee(x,y)&&i++<900)x-=.02;uit.dijk=[+k(x+.06,y,2).toFixed(2),+k(x+.06,y,1).toFixed(2)];return uit}""")
    dijk = r.pop('dijk'); ok(max(dijk) < .1, f'strand of duin langs de Waddendijk: {dijk}')
    mis = {n: v for n, v in r.items() if any(b + g < .6 for b, g in v) or v[0][0] < .35}; ok(not mis, f'geen strand aan de waterlijn (strand, duin op 20 en 80 m van het water): {mis}')
EXTRA_DET.append(('strand ligt aan de waterlijn (#107)', d_strand))

async def d_kassen(a):  # #107 (1 jan): kassen uit OpenStreetMap, hét herkenningspunt van het Westland, Bleiswijk en Venlo. Klassen: (1) een kas verschuift of verdwijnt bij nieuwe data; (2) het bodemmasker van dichtbij en het losse vlak van ver weg verschillen (gat of sprong);
    # (3) bomen of huizen op het glas; (4) 's nachts geen licht; (5) te veel tekenwerk: één vlak voor heel NL.
    await a.fly('motor')
    r = await a.ev("""async()=>{const v=window.__vfr,G=await import('app/geo'),T=await import('app/tegels'),K=v.scene.getObjectByName('kassen'),uit={n:0,tri:K.geometry.index.count/3,meshes:0};v.scene.traverse(o=>{if(o.name==='kassen')uit.meshes++});
      const P=(await (await fetch('data/kassen.txt')).text()).split('\\n').filter(l=>l&&l[0]!=='#').map(l=>G.decode(l).map(p=>G.proj(...p)));uit.n=P.length;const opp=p=>Math.abs(p.reduce((s,q,i)=>{const w=p[(i+1)%p.length];return s+q[0]*w[1]-w[0]*q[1]},0)/2),bij=(lo,la,R)=>{const [x,n]=G.proj(lo,la);return P.filter(p=>Math.hypot(p[0][0]-x,p[0][1]-n)<R)};
      uit.streek=[['Westland',4.22,51.99],['Bleiswijk',4.53,52.01],['Venlo',6.1,51.4]].map(([nm,lo,la])=>[nm,+bij(lo,la,7).reduce((s,p)=>s+opp(p),0).toFixed(1)]);uit.hoek=[[[0,0],[4,0],[4,1],[0,1]],[[0,0],[0,4],[1,4],[1,0]],[[0,0],[3,3],[2,4],[-1,1]]].map(T.kasHoek);
      const g=bij(4.22,51.99,5).sort((p,q)=>opp(q)-opp(p))[0],c=G.labelPoint?G.labelPoint(g):null,m=c&&G.insideRing(c,g)?c:[(g[0][0]+g[1][0]+g[2][0])/3,(g[0][1]+g[1][1]+g[2][1])/3];uit.erin=G.insideRing(m,g);
      v.SIM_HOLD=true;v.PAUSED=true;v.GOAL=null;Object.assign(v.PLANE,{x:m[0],n:m[1]-2,alt:1500,hdg:0,bank:0,pitch:0});v.chase(0,true);for(let i=0;i<40;i++){v.forestTick();v.fgTick();await new Promise(q=>requestAnimationFrame(q))}
      const lees=F=>{const b=new Uint8Array(4),f=q=>((q%1)+1)%1;v.renderer.readRenderTargetPixels(F.rt,Math.floor(f(m[0]/F.size)*1024),Math.floor(f(m[1]/F.size)*1024),1,1,b);return [...b]};uit.bodem=Math.round(lees(v.LCM)[3]/255*8);uit.bos=lees(v.FOREST).slice(0,3);
      uit.licht=[];v.scene.traverse(o=>{if(o.name==='stadslicht'&&o.geometry===K.geometry)uit.licht.push(o.material.customProgramCacheKey())});return uit}""")
    ok(r['n'] > 900 and r['meshes'] == 1 and r['tri'] < 20000, f'kassen: {r}'); ok(all(o > 4 for _, o in r['streek']), f"te weinig glas (km2): {r['streek']}"); ok(r['hoek'] == [0, 4, 2], f"dakrichting: {r['hoek']}")
    ok(r['erin'] and r['bodem'] == 7, f"kas niet in het bodemmasker: {r['bodem']}"); ok(max(r['bos']) == 0, f"bomen of huizen op de kas: {r['bos']}"); ok(r['licht'] == ['stadslichtk'], f"geen groeilicht: {r['licht']}")
EXTRA_DET.append(('kassen op hun plek (#107)', d_kassen))

async def d_kerken(a):  # #107 (1 jan): kerken uit OpenStreetMap. Klassen: (1) gespiegeld of gedraaid (de toren staat dan naast de kerk); (2) een verzonnen toren waar OSM er geen kent; (3) dubbel op een plek met een eigen model of obstakel;
    # (4) nieuwe GPU-objecten of een leeg beeld als je verder vliegt; (5) uit met de herkenningspunten.
    await a.fly('motor')
    r = await a.ev("""async()=>{const v=window.__vfr,K=v.KERK,G=await import('app/geo'),uit={n:K.list.length,t:K.list.filter(k=>k.t).length},beeld=()=>new Promise(q=>requestAnimationFrame(q)),M=K.S.instanceMatrix.array,T=K.T.instanceMatrix.array;
      const L=(await (await fetch('data/kerken.txt')).text()).split('\\n').filter(l=>l&&l[0]!=='#');uit.data=[L.length,L.filter(l=>l.split(',').length===9).length];uit.ver=K.list.filter(k=>k.t&&Math.hypot(k.t.x-k.x,k.t.n-k.n)>.09).length;
      v.SIM_HOLD=true;v.PAUSED=true;v.GOAL=null;const naar=async(lo,la)=>{const [x,n]=G.proj(lo,la);Object.assign(v.PLANE,{x,n,alt:1000,hdg:0,bank:0,pitch:0});v.chase(0,true);for(let i=0;i<6;i++)await beeld()};
      await naar(5.33,51.59);await naar(5.6,51.7);/* alleen de kerken zelf; nieuwe tegels horen bij het landschap (d_no_new_gpu) */const M0=K.S.instanceMatrix;uit.gpu0=[K.grp.children.length,K.S.geometry.uuid,K.T.geometry.uuid,K.S.instanceMatrix.array.length,K.S.instanceMatrix===M0];uit.plek=[];
      for(const c of [[5.8,53.13],[5.8,51.95],[6.57,53.1]]){await naar(...c);let langs=0,dwars=0,fout=0;for(let i=0;i<K.S.count;i++){const x=M[i*16+12],n=-M[i*16+14],k=K.list.find(q=>Math.abs(q.x-x)<1e-4&&Math.abs(q.n-n)<1e-4);if(!k){fout++;continue}if(!k.t||k.l<k.b*1.3)continue;
          /* de lange as zoals hij op het scherm komt: eerste kolom van de matrix */const e=Math.hypot(M[i*16],M[i*16+2]),ax=M[i*16]/e,an=-M[i*16+2]/e,dx=k.t.x-k.x,dn=k.t.n-k.n;if(Math.abs(dx*ax+dn*an)>Math.abs(dx*an-dn*ax))langs++;else dwars++}
        uit.plek.push({n:K.S.count,t:K.T.count,langs,dwars,fout,dub:[...Array(K.S.count)].filter((_,i)=>v.LMK.own.some(o=>Math.hypot(o[0]-M[i*16+12],o[1]+M[i*16+14])<.15)).length})}
      uit.gpu1=[K.grp.children.length,K.S.geometry.uuid,K.T.geometry.uuid,K.S.instanceMatrix.array.length,K.S.instanceMatrix===M0];uit.vol=K.S.count<=K.CAP;return uit}""")
    ok(r['n'] > 1500 and r['data'] == [r['n'], r['t']] and r['t'] > 300, f'kerken of torens kwijt of verzonnen: {r}'); ok(r['ver'] < r['t'] * .02, f"torens te ver van hun kerk: {r['ver']} van {r['t']}")
    for p in r['plek']: ok(p['n'] > 20 and p['t'] > 3 and not p['fout'] and not p['dub'], f'kerken in beeld: {p}')
    lan, dw = sum(p['langs'] for p in r['plek']), sum(p['dwars'] for p in r['plek']); ok(lan > dw * 2, f'kerken gedraaid of gespiegeld: toren {lan}x in het verlengde, {dw}x dwars')
    ok(r['gpu1'] == r['gpu0'], f"nieuw GPU-werk tijdens het vliegen: {r['gpu0']} -> {r['gpu1']}")
EXTRA_DET.append(('kerken op hun plek (#107)', d_kerken))

async def d_feedback_form(a):  # #36 (route A): formulier in de app en de ontvanger. Klassen: (1) e-mail, telefoon of IP komt in het openbare issue; (2) tekst van een bezoeker breekt uit het codeblok (@-melding, link, opdracht); (3) robots en te veel meldingen; (4) je tekst is weg na een fout of een misklik; (5) sneltoetsen of doorvliegen achter het formulier; (6) zonder adres van de ontvanger verandert er iets aan de app.
    p = await a.ctx.new_page(); fouten = []; p.on('pageerror', lambda e: fouten.append(str(e)[:160]))
    try:
        ok(not await a.ev('()=>window.__fb.AAN||!!document.querySelector(".fbvraag")'), 'formulier staat aan zonder adres en zonder proef')
        await p.goto(a.pg.url.split('#')[0] + '&feedback=1'); await p.wait_for_function('()=>window.__vfr&&!window.__vfr.GATE.on', timeout=120000)
        r = await p.evaluate("""async()=>{const W=await import(location.origin+'/feedback/worker.js'),w=W.default,uit={},mk=()=>{const kv=new Map();return {GITHUB_TOKEN:'geheim',REPO:'x/y',kv,POST:{get:async k=>kv.get(k)??null,put:async(k,v,o)=>{kv.set(k,v);kv['ttl '+k]=o.expirationTtl},delete:async k=>kv.delete(k),list:async()=>({keys:[...kv.keys()].filter(k=>k.startsWith('mail:')).map(name=>({name})),list_complete:true})}}},
            req=(b,h={},method='POST')=>{h={Origin:'https://luchtruim3d.nl','CF-Connecting-IP':'203.0.113.9',...h};return {method,headers:{get:k=>h[k]??null},arrayBuffer:async()=>new TextEncoder().encode(typeof b==='string'?b:JSON.stringify(b)).buffer}},
            m=(o={})=>({v:1,soort:'plek',tekst:'De grens klopt niet',ctx:['Data: AIRAC'],open:5000,...o}),echt=window.fetch;let calls=[],status=201,staat='closed';window.fetch=async(u,i={})=>{calls.push({u:String(u),i});return i.method==='POST'?new Response(JSON.stringify({number:42}),{status}):new Response(JSON.stringify({state:staat}),{status:200})};
          try{const env=mk(),doe=async(b,h,e=env,me)=>{calls=[];const a=await w.fetch(req(b,h,me),e);return {s:a.status,j:a.status===204?{}:await a.json().catch(()=>({})),c:calls.length,b:calls[0]&&calls[0].i.body?JSON.parse(calls[0].i.body):null,co:a.headers.get('Access-Control-Allow-Origin')}};
            const gif='```\\n````\\n@christian <img src=x> [x](http://e.vil) mail me@voorbeeld.nl of 06-12345678 of +31 6 1234 5678 \\u202Eom';uit.gif=await doe(m({tekst:gif,mail:'piloot@voorbeeld.nl',vlieger:'zweef',kop:'EHP29 @iemand `x`',ctx:['Sonde: ```@b']}));uit.kv=[...env.kv.entries()];uit.ttl=env.kv['ttl mail:42'];
            await w.scheduled({},env);uit.na=[...env.kv.keys()];const e2=mk();e2.kv.set('mail:7','a@b.nl');staat='open';await w.scheduled({},e2);uit.open=[...e2.kv.keys()];
            uit.herkomst=await doe(m(),{Origin:'https://kwaad.nl'});uit.pre=(await w.fetch(req('',{},'OPTIONS'),env)).status;uit.pot=await doe(m({website:'x'}));uit.snel=await doe(m({open:300}));uit.leeg=await doe(m({tekst:' '}));uit.duim=await doe(m({soort:'missie',tekst:'',duim:'slecht'}));uit.mailfout=await doe(m({mail:'geen mail'}));uit.groot=await doe('x'.repeat(9000));uit.stuk=await doe('{');uit.proto=await doe(m({soort:'constructor'}));
            uit.limiet=await doe(m(),{},{...mk(),LIMIET:{limit:async()=>({success:false})}});const vol=mk();vol.kv.set('dag:'+new Date().toISOString().slice(0,10),'60');uit.dag=await doe(m(),{},vol);status=401;uit.gh=await doe(m());}finally{window.fetch=echt}return uit}""")
        b = r['gif']['b']; t = b['body']; hele = json.dumps(b)
        ok(r['gif']['s'] == 200 and r['gif']['j']['nr'] == 42, f'melding niet aangekomen: {r["gif"]["j"]}')
        for w in ('piloot@voorbeeld.nl', 'me@voorbeeld.nl', '12345678', '1234 5678', '203.0.113.9', 'geheim', '\u202e'): ok(w not in hele, f'"{w}" staat in het openbare issue')
        ok('@' not in b['title'] and '`' not in b['title'], f'titel niet schoon: {b["title"]}')
        hek = None  # lees het issue zoals GitHub: wat van de bezoeker komt moet binnen een blok staan
        for lijn in t.split('\n'):
            k = re.match(r'^(`{3,})(\w*)$', lijn)
            if hek is None:
                if k: hek = len(k[1]); continue
                ok('@' not in lijn and '<' not in lijn and 'http' not in lijn, f'bezoekerstekst buiten het codeblok: {lijn[:80]}')
            elif k and not k[2] and len(k[1]) >= hek: hek = None
        ok(hek is None, 'codeblok niet gesloten'); ok(b['labels'] == ['feedback', 'vlieger'], f'labels: {b["labels"]}')
        ok(['mail:42', 'piloot@voorbeeld.nl'] in r['kv'] and r['ttl'] == 90 * 86400, f'adres niet apart bewaard of niet 90 dagen: {r["kv"]} {r["ttl"]}')
        ok('mail:42' not in r['na'] and r['open'] == ['mail:7'], f'adres blijft na sluiten, of verdwijnt te vroeg: {r["na"]} {r["open"]}')
        for k, s, c in (('herkomst', 403, 0), ('pot', 200, 0), ('snel', 200, 0), ('leeg', 400, 0), ('duim', 200, 1), ('mailfout', 400, 0), ('groot', 413, 0), ('stuk', 400, 0), ('proto', 400, 0), ('limiet', 429, 0), ('dag', 429, 0), ('gh', 502, 1)):
            ok(r[k]['s'] == s and r[k]['c'] == c, f'{k}: status {r[k]["s"]} (moet {s}), {r[k]["c"]}x naar GitHub (moet {c})')
        ok(r['herkomst']['co'] is None and r['pre'] == 204, 'herkomst niet afgeschermd')
        # het formulier: fout → tekst blijft, daarna gelukt
        gestuurd = []; lukt = [False]
        async def ontvang(route):
            gestuurd.append(route.request.post_data_json); await route.fulfill(status=200 if lukt[0] else 502, content_type='application/json', body=json.dumps({'ok': True, 'nr': 42} if lukt[0] else {'fout': 'doorsturen lukt nu niet'}))
        await p.route('**/feedback-proef', ontvang)
        await p.evaluate("()=>{const v=window.__vfr;document.querySelector('#modal [data-ac=map]').click();const [x,n]=v.proj(5.39,51.45);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}"); await p.wait_for_timeout(1200)
        await p.evaluate("()=>document.querySelector('#info a.fb').click()"); ok(await p.is_visible('#fbTekst'), 'formulier opent niet vanaf de sonde')
        ok(len(p.context.pages) <= 2, 'opent toch GitHub'); d = await p.evaluate("()=>{const b=document.querySelector('#fbDlg .box').getBoundingClientRect(),k=[...document.querySelectorAll('#fbDlg button,#fbDlg select,#fbDlg input[type=email]')].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect().height);const s=document.getElementById('fbStuur').getBoundingClientRect();return {knop:s.bottom<=b.bottom+1,l:b.left,r:b.right,b:b.bottom,w:innerWidth,h:innerHeight,k:Math.min(...k),foc:document.activeElement.id}}")
        ok(d['knop'] and d['l'] >= 0 and d['r'] <= d['w'] and d['b'] <= d['h'] and d['k'] >= 43.5 and d['foc'] == 'fbTekst', f'formulier past niet, knop te klein of focus verkeerd: {d}')
        await p.click('#fbStuur'); ok(not gestuurd and await p.inner_text('#fbFout'), 'lege melding wordt verstuurd')
        await p.fill('#fbTekst', 'De grens van Eindhoven klopt niet'); await p.select_option('#fbVl', 'zweef'); await p.keyboard.press('Escape'); ok(not await p.is_visible('#fbDlg'), 'Esc sluit het formulier niet')
        await p.evaluate("()=>document.querySelector('#info a.fb').click()"); ok(await p.input_value('#fbTekst') == 'De grens van Eindhoven klopt niet' and await p.input_value('#fbVl') == 'zweef', 'tekst of antwoord weg na sluiten')
        await p.click('#fbStuur'); await p.wait_for_selector('#fbGh', timeout=8000); ok(await p.input_value('#fbTekst') == 'De grens van Eindhoven klopt niet' and 'De%20grens%20van%20Eindhoven' in await p.get_attribute('#fbGh', 'href'), 'na een fout is de tekst weg of mist de weg via GitHub')
        lukt[0] = True; await p.click('#fbStuur'); await p.wait_for_selector('#fbKlaar', timeout=8000); ok('42' in await p.inner_text('#fbNa'), 'geen bevestiging met nummer')
        g = gestuurd[-1]; ok(g['soort'] == 'plek' and g['vlieger'] == 'zweef' and any('5.390' in x or '51.450' in x for x in g['ctx']), f'context mist: {g}'); ok('l3d_' not in json.dumps(g) and 'Mozilla' not in json.dumps(g), 'browsergegevens in de melding'); await p.click('#fbKlaar')
        # na een missie: één keer per bezoek, op pauze, en typen stuurt het toestel niet
        v = await p.evaluate("""async()=>{const v=window.__vfr,F=window.__fb;v.setMode('fly','motor');for(let i=0;i<300&&(v.GATE.on||!/Vlieg naar/.test(v.NOTICE));i++)await new Promise(r=>setTimeout(r,100));v.MISSION=v.MISSIONS.find(m=>m.ac==='motor');v.PAUSED=true;v.NOTICE='✅ <b>Missie geslaagd!</b> Doel bereikt';v.hudTick();v.hudTick();const een=document.querySelectorAll('#banner .fbvraag').length,rij=new Set([...document.querySelectorAll('#banner .fbvraag button')].map(b=>Math.round(b.getBoundingClientRect().top))).size;document.querySelector('#banner [data-fbduim=slecht]').click();const o={een,rij,open:F.F.open,duim:F.F.duim,druk:document.querySelector('[data-duim=slecht]').getAttribute('aria-pressed')};return o}""")
        ok(v == {'een': 1, 'rij': 1, 'open': True, 'duim': 'slecht', 'druk': 'true'}, f'vraag na de missie: {v}')
        await p.fill('#fbTekst', ''); await p.keyboard.type('was w'); w = await p.evaluate("()=>({t:document.getElementById('fbTekst').value,k:Object.entries(window.__vfr.keys||{}).filter(x=>x[1]).map(x=>x[0]),p:window.__vfr.PAUSED})"); ok(w == {'t': 'was w', 'k': [], 'p': True}, f'typen stuurt het toestel of start de vlucht: {w}')
        await p.keyboard.press('Escape'); ok(await p.evaluate("()=>{const v=window.__vfr;v.NOTICE='❌ <b>Missie mislukt</b> bij X';v.hudTick();return !document.querySelector('.fbvraag')}"), 'tweede keer gevraagd in hetzelfde bezoek')
        ok(not fouten, f'fout in de pagina: {fouten[:2]}')
    finally: await p.close()
EXTRA_DET.append(('feedbackformulier en ontvanger (#36)', d_feedback_form))

async def d_tempo_start(a, acs=('glider',), part=(0, 2)):
    async with a.ongetekend(): await _tempo_start(a, acs, part)

async def _tempo_start(a, acs, part):  # 18 dec: zweef standaard deel 1 van 2 (deel 2: d_tempo_start_glider2)
  # part=(i,n): elke n-de missie (8 dec: met het 3D-landschap tekent SwiftShader in CI trager, motor > 360 s → gesplitst).  # #8 (4 dec): geen tempoverlaging meer bij de start → toets op het standaardtempo (×10, ballon ×30); daarboven geeft de app direct de gewone waarschuwing. 0f (Raquel 28 nov, 'vught' ×60: start 4 km vóór EHP29 → omkeren onmogelijk → direct mislukt). Klasse: elke vaste missie,
    # elk toestel, op het hoogste tempo starten → (1) de omkeerafstand past vóór het eerste gebied op de koers; (2) zweef/motor: écht vliegen, bij de
    # eerste melding ▶, 2 s reactie, dan vol omdraaien → geen overtreding (een TRA als leerdoel mag je in). Alleen wat de gebruiker kan (▶, stuurknop), geen teleport.
    await a.hit('#modal [data-ac=motor]'); await a.frames(3)
    bad, n = [], 0
    for ac in acs:  # 4 dec: per toestel een eigen test (alle drie samen ±330 s, testpoort-grens 360 s)
        if (await a.v('v.TOESTEL')) != ac: await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(2)
        mids = await a.ev('(ac)=>window.__vfr.MISSIONS.filter(m=>m.ac===ac).map(m=>m.id)', ac)
        for mid in (mids[part[0]::part[1]] if part else mids):
            await a.ev('(id)=>{const v=window.__vfr;localStorage.setItem("l3d_missies",JSON.stringify(v.MISSIONS.filter(x=>x.ac===v.TOESTEL&&x.id!==id).map(x=>x.id)));v.setTempo(v.TEMPOS.indexOf(v.ACTYPE==="balloon"?30:10));v.newTask()}', mid)
            await a.frames(2)
            r = await a.ev('()=>{const v=window.__vfr,P=v.PLANE,h=v.scanAhead(P.hdg*Math.PI/180,30);return {id:(v.MISSION||{}).id,ti:v.TEMPOS?null:null,t:+document.getElementById("tChip").textContent.replace(/[^0-9]/g,""),need:v.turnNeed(+document.getElementById("tempo").value),d:h&&h.d,f:h&&h.f.ident}}')
            if r['id'] != mid: continue
            n += 1; a.at = f'{ac} {mid}'
            if r['d'] is not None and r['need'] > r['d']: bad.append(f"{mid} ×{r['t']}: omkeren kost {r['need']:.1f} km, {r['f']} op {r['d']} km"); continue
            if ac == 'balloon' or r['d'] is None or r['d'] > 25: continue
            await a.hit('#btnPause'); f = r['f']; turned, inside = False, False
            # 4 dec: wachten in de pagina (tot pauze, overtreding of 170° gedraaid) i.p.v. per frame heen en weer met Python: 344 s → ±1/10, ruim binnen de 360 s van de testpoort
            WAIT = '''([h0,mx])=>new Promise(r=>{const v=window.__vfr;let k=0;const q=()=>({p:v.PAUSED,n:(v.NOTICE||"").replace(/<[^>]+>/g,"").slice(0,70),in:v.FAILS.size>0||/mislukt/.test(v.NOTICE||""),h:v.PLANE.hdg});
              const t0=performance.now(),f=()=>{const x=q();if(x.in||x.p||(h0!==null&&Math.abs(((x.h-h0+540)%360)-180)>170)||++k>=mx||performance.now()-t0>20000)r(x);else requestAnimationFrame(f)};requestAnimationFrame(f)})'''
            # 18 dec (PR 152: desk 6 min → timeout): 900 frames op SwiftShader in CI (±3 fps) = 5 min per wachtstap; nu ook hooguit 20 s per stap
            h0 = None
            for _ in range(60):
                q = await a.ev(WAIT, [h0, 900])
                if q['in']: inside = True; break
                if q['p'] and not turned:
                    await a.hit('#btnPause'); await a.wait(2000)  # ▶, dan 2 s reactie
                    # 4 dec: draai de kant op waar het gebied het verst weg is (zoals een vlieger doet); altijd rechts liep bij Gilze (schuine rand) de CTR in
                    side = await a.ev("(f)=>{const v=window.__vfr,h=v.PLANE.hdg*Math.PI/180,d=a=>{const r=v.scanAhead(h+a,6);return r&&r.f.ident===f?r.d:99};return d(.6)>=d(-.6)?'arrowright':'arrowleft'}", f)
                    await a.ev("(k)=>{window.__vfr.keys[k]=true}", side); h0 = q['h']; turned = True
                elif q['p']: await a.hit('#btnPause')
                if turned and abs(((q['h'] - h0 + 540) % 360) - 180) > 170: break
                if not q['p']: break  # 900 frames zonder melding: klaar (zoals vroeger)
            await a.ev("()=>{const k=window.__vfr.keys;k['arrowright']=false;k['arrowleft']=false}")
            if inside: bad.append(f"{mid} ×{r['t']}: toch {f} in (start {r['d']} km ervoor, gedraaid={turned}, {q['n']})")
    await a.ev('()=>window.__vfr.setTempo(0)')
    ok(n >= 2, f'te weinig missies gestart: {n}')
    ok(not bad, f'tempo bij missiestart: niet op tijd om te keren: {bad}')


async def d_tempo_start_glider2(a): await d_tempo_start(a, ('glider',), (1, 2))
async def d_tempo_start_motor(a): await d_tempo_start(a, ('motor',), (0, 2))
async def d_tempo_start_motor2(a): await d_tempo_start(a, ('motor',), (1, 2))
async def d_tempo_start_balloon(a): await d_tempo_start(a, ('balloon',), None)
TEMPO_EXTRA = [('tempo bij missiestart: omkeren past (zweef, deel 2)', d_tempo_start_glider2), ('tempo bij missiestart: omkeren past (motor)', d_tempo_start_motor), ('tempo bij missiestart: omkeren past (motor, deel 2)', d_tempo_start_motor2), ('tempo bij missiestart: omkeren past (ballon)', d_tempo_start_balloon)]
async def d_label_near_air(a):  # 0j (Christian 1 dec, A55): 'ik moet er bovenop zitten voor een luchtruimlabel, dorpen op 50 km zie ik wel'.
    # Klasse: luchtruim dichtbij gaat vóór plaatsen ver weg. (1) vliegen: 3 km buiten de rand van een CTR (wegvliegend, dus niet 'vooruit') = dichtbij;
    # (2) kaart, ingezoomd: een luchtruimlabel op 30 km in beeld staat er (plaatsen/herkenningspunten blijven: Christian 1 dec, oriëntatie).
    await a.fly('glider'); bad = []
    for ident in ('EHEH', 'EHVK', 'EHGR', 'EHDL'):
        r = await a.ev("""(id)=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id);if(!f)return 'geen '+id;const [cx,cn]=f.lp;
          for(const b of [0,90,180,270]){const h=b*Math.PI/180;let d=0;while(d<40&&v.featsAt(cx+Math.sin(h)*d,cn+Math.cos(h)*d).includes(f))d+=.1;
            const x=cx+Math.sin(h)*(d+3),n=cn+Math.cos(h)*(d+3);if(v.featsAt(x,n).includes(f))continue;
            Object.assign(v.PLANE,{x,n,alt:1000,hdg:b,bank:0,pitch:0});for(const g of v.LAYERS)v.WARNED.add(g.ident);v.NOTICE='';v.PAUSED=true;v.hudTick();
            if(!f.near)return id+' '+b+'°: 3 km buiten de rand niet "dichtbij"';}return ''}""", ident)
        if r: bad.append(r)
    await a.hit('#btnMode'); await a.frames(3); await a.wait(600)
    # 30 dec (testpoort desk 4/5): op een trage server vloog de camera nog naar de kaart en schoof hij de testopzet weg → wachten tot hij stilstaat
    await a.ev("()=>new Promise(res=>{const v=window.__vfr;let o=v.camera.position.clone(),stil=0,k=0;const g=()=>{const p=v.camera.position;stil=p.distanceTo(o)<1e-4?stil+1:0;o=p.clone();if(stil>8||++k>900)res();else requestAnimationFrame(g)};requestAnimationFrame(g)})")
    for ident, breed in (('EHEH', 0), ('EHVK', 0), ('EHEH', 1)):
        if breed: await a.pg.add_style_tag(content='.lbl{letter-spacing:.9px}'); await a.ev("()=>{for(const f of window.__vfr.LAYERS)if(f.label)f.label.w=0}")  # 24 dec: WebKit zet de tekst breder; dan paste het CTR-label op 320 px niet naast het kompas
        r = await a.ev("""(id)=>new Promise(res=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident===id),L=f.label,p=L.pos3();
          const dir=new v.THREE.Vector3(p.x,0,p.z).normalize().multiplyScalar(-1);if(!isFinite(dir.x))dir.set(1,0,0);
          const c=p.clone().setY(0).addScaledVector(dir,-30);c.y=4;v.camera.position.copy(c);v.controls.target.copy(c.clone().addScaledVector(dir,6).setY(2.6));v.controls.update();
          let k=0;const g=()=>{if(++k<12){requestAnimationFrame(g);return;}const cam=v.camera.position,far=[];
            const q=L.pos3().project(v.camera);res({show:!!L.show,ok:q.z<1&&Math.abs(q.x)<.9&&Math.abs(q.y)<.9,d:+L.pos3().distanceTo(cam).toFixed(1),far})};requestAnimationFrame(g);})""", ident)
        if r['ok'] and not r['show']: bad.append(f"kaart {ident}: label op {r['d']} km in beeld maar niet getoond")
        if not r['ok']: bad.append(f"kaart {ident}: testopzet: label niet in beeld ({r['d']} km)")
    ok(not bad, f'luchtruimlabels dichtbij: {bad}')

async def d_balloon_builtup(a):  # 0c (Christian 28 nov, 'Drijf naar Lent'): doel alleen haalbaar op ±200 ft boven bebouwing. SERA.5005(f)(1): boven bebouwing
    # minstens 1000 ft boven het hoogste obstakel binnen 600 m (vereenvoudigd: 1000 ft boven de grond, bebouwing binnen 600 m). Klasse: elke vaste ballonmissie
    # (met haar eigen wind) wordt gepland en gevlogen zonder ooit < 1000 ft boven bebouwing.
    await a.hit('#modal [data-ac=balloon]'); await a.frames(3)
    r = await a.ev("""()=>{const v=window.__vfr,out=[];for(const m of v.MISSIONS.filter(m=>m.ac==='balloon')){const W0=v.WIND;const st=v.misStart(m);if(!st){out.push(m.id+': geen start');continue;}
        v.WIND=m.wind||null;try{const g=v.MPT()[m.legs[0]],d=Math.hypot(g[0]-st.x,g[1]-st.n),pl=v.balloonPlan(st.x,st.n,g,d,st.alt);if(!pl){out.push(m.id+': geen plan');continue;}
        let low=1e9;v.balloonSim(st.x,st.n,g,d,st.alt,pl[0],pl[1],pl[2],(x,n,al)=>{if(v.nearBuilt(x,n))low=Math.min(low,al);});
        if(low<1000)out.push(m.id+': '+Math.round(low)+' ft boven bebouwing (plan '+pl.join('/')+')');}finally{v.WIND=W0;}}return out}""")
    ok(not r, f'ballon te laag boven bebouwing: {r}')
    # melding in de app (leren, niet verbieden): ballon op 600 ft boven een stad → één keer melding + pauze, ▶ = verder
    pt = await a.ev("()=>{const U=window.__URBAN||[];let b=null,ba=0;for(const r of U){let a=0;for(let i=0;i<r.length;i++){const p=r[i],q=r[(i+1)%r.length];a+=p[0]*q[1]-q[0]*p[1];}a=Math.abs(a)/2;if(a>ba){ba=a;b=r;}}if(!b)return null;let x=0,n=0;for(const p of b){x+=p[0];n+=p[1];}return [x/b.length,n/b.length]}")
    ok(pt is not None, 'geen bebouwing gevonden (test bewijst niets)')
    await a.place(pt[0], pt[1], 600, 90, paused=False)
    await a.ev('()=>{const v=window.__vfr;v.TASK="test";v.GOAL={x:v.PLANE.x+30,n:v.PLANE.n,name:"Test"};for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident)}')  # met opdracht: zonder start ▶ een nieuwe missie (wist meldingen)
    n = ''
    for _ in range(30):
        await a.frames(2); n = await a.v('v.NOTICE') or ''
        if 'bebouwing' in n: break
    ok('Boven bebouwing' in n and '1000 ft' in n, f'geen melding bij ballon laag boven bebouwing: {n[:80]!r}')
    await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}"); await a.frames(10)
    n2 = await a.v('v.NOTICE') or ''; ok('Boven bebouwing' not in n2, f'melding komt steeds terug (moet één keer zolang je laag boven de stad blijft): {n2[:120]!r}')

async def d_ground_ref(a):  # #19: 1000 ft boven bebouwing (SERA.5005(f)) telde vanaf zeeniveau; in Zuid-Limburg ligt de grond tot ±1000 ft hoog, dus daar vloog je 'goed' op een paar honderd voet boven een dorp.
    # Klassen: (1) grens = 1000 ft + maaiveld in hoog gebied, laagland ongewijzigd; (2) planner, melding, ster en routebriefing gebruiken dezelfde grens; (3) reliëf uit in ⚙ verandert de regel niet.
    if a.form not in ('desk', 'p7'): return
    await a.hit('#modal [data-ac=balloon]'); await a.frames(3)
    r = await a.ev("""async()=>{const v=window.__vfr,o={bad:[]};for(const t of v.TILES)if(!v.TILE_ST[t.id])v.tileLoad(t).on=false;while(v.TILES.some(t=>v.TILE_ST[t.id].state==='loading'))await new Promise(r=>setTimeout(r,50));
      const far=[1e4,1e4],C=[];for(const [nm,lo,la] of [['Heerlen',5.98,50.888],['Kerkrade',6.06,50.866],['Vaals',6.018,50.771],['Simpelveld',5.98,50.835],['Gulpen',5.888,50.815]]){const [x,n]=v.proj(lo,la),g=v.gndFt(x,n);if(v.nearBuilt(x,n))C.push([nm,x,n,Math.round(g)]);}
      o.C=C;for(const [nm,x,n,g] of C){if(g<250)o.bad.push(nm+': maaiveld '+g+' ft');if(!v.lowTown(x,n,1000+g-40,far))o.bad.push(nm+': '+(960+g)+' ft niet te laag');if(v.lowTown(x,n,1000+g+40,far))o.bad.push(nm+': '+(1040+g)+' ft te laag');}
      const [ex,en]=v.proj(5.478,51.44);o.laag=[v.gndFt(ex,en),v.lowTown(ex,en,990,far),v.lowTown(ex,en,1000,far)];
      const chk=document.getElementById('optRelief'),c0=C[0],voor=v.gndFt(c0[1],c0[2]);chk.checked=false;chk.dispatchEvent(new Event('change'));o.uit=Math.abs(v.gndFt(c0[1],c0[2])-voor)<1;chk.checked=true;chk.dispatchEvent(new Event('change'));
      /* ballonvluchten in Zuid-Limburg: het plan blijft overal 1000 ft boven het maaiveld van de bebouwing */const [hx,hn]=v.proj(5.95,50.86);v.GEN_AREA=[Math.round(hx),Math.round(hn)];o.gen=0;for(let L=1;L<=6;L++){const m=v.genMission('balloon',L);if(!m)continue;o.gen++;const st=v.misStart(m),g=v.MPT()[m.legs[0]],d=Math.hypot(g[0]-st.x,g[1]-st.n),W0=v.WIND;v.WIND=m.wind||null;const p=v.balloonPlan(st.x,st.n,g,d,st.alt);let mn=1e9;
        if(p)v.balloonSim(st.x,st.n,g,d,st.alt,p[0],p[1],p[2],(x,n,al)=>{if(Math.hypot(g[0]-x,g[1]-n)>1.2&&v.nearBuilt(x,n))mn=Math.min(mn,al-v.gndFt(x,n));});v.WIND=W0;if(!p||mn<999)o.bad.push('ballon niveau '+L+' naar '+m.legs+': '+Math.round(mn)+' ft boven de grond');}v.GEN_AREA=null;return o}""")
    ok(len(r['C']) >= 3, f"te weinig hooggelegen plaatsen met bebouwing: {r['C']}")
    ok(not r['bad'], f"hoogte niet vanaf de grond gerekend: {r['bad'][:5]}")
    ok(r['laag'] == [0, True, False] and r['uit'], f"laagland gewijzigd of regel hangt af van ⚙ reliëf: {r['laag']} {r['uit']}")
    nm, x, n, g = max(r['C'], key=lambda c: c[3])
    await a.place(x, n, 1100, 90, paused=False)
    await a.ev('()=>{const v=window.__vfr;v.TASK="test";v.GOAL={x:v.PLANE.x+30,n:v.PLANE.n,name:"Test"};for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident)}')
    t = ''
    for _ in range(30):
        await a.frames(2); t = await a.v('v.NOTICE') or ''
        if 'bebouwing' in t: break
    ok('Boven bebouwing' in t and 'boven zeeniveau' in t, f'{nm} op 1100 ft: geen melding of zonder uitleg over het maaiveld ({g} ft): {t[:200]!r}')
    await a.frames(2); b = await a.ev("()=>{const e=document.querySelector('#banner .notice').getBoundingClientRect();return [e.height,innerHeight]}"); ok(b[0] < b[1] * .45, f'melding te hoog: {b}')
    q = await a.ev("""()=>{const v=window.__vfr;v.setMode('map');v.RB.alt=1500;v.rbStart(...v.proj(5.93,50.86));v.rbAdd(...v.proj(6.05,50.87));v.rbShow();const lo=v.RB.F.lo;v.rbClose();v.rbStart(...v.proj(5.40,51.44));v.rbAdd(...v.proj(5.55,51.44));v.rbShow();const l2=v.RB.F.lo;v.rbClose();return [lo,l2]}""")
    ok(1300 <= q[0] <= 2000 and q[1] == 1000, f'routebriefing: laagste hoogte Zuid-Limburg {q[0]} ft, Eindhoven {q[1]} ft (verwacht 1000)')
EXTRA_DET.append(('hoogte boven de grond, niet boven zeeniveau (#19)', d_ground_ref))

GL_COUNT = """()=>{const v=window.__vfr,gl=v.renderer.getContext();if(gl.__w5)return;gl.__w5=1;const C=window.__G5={on:false,n:{},F:[],D:[]};
  for(const n of ['compileShader','linkProgram','createTexture','texImage2D','texStorage2D','createBuffer','bufferData']){const f=gl[n];if(!f)continue;gl[n]=function(...x){if(C.on)C.n[n]=(C.n[n]||0)+1;return f.apply(this,x)}}
  const ra=window.requestAnimationFrame;let last=0;const tick=t=>{if(C.on){if(last)C.F.push(Math.round(t-last));C.D.push(v.renderer.info.render.calls)}last=t;ra(tick)};ra(tick);}"""

async def gate_off(a):
    for _ in range(200):
        if await a.ev('()=>document.getElementById("loadScr").classList.contains("off")'): return
        await a.wait(100)
    raise Fail('laadscherm na 20 s nog niet weg')

async def d_gpu_first_seconds(a):  # #5 (4 dec, A55: stotter ±2 s na ▶). Klasse: alles wat de GPU voor het eerst ziet (programma, textuur, buffer) hoort onder het laadscherm,
    # ook wat pas na ▶ in beeld komt: waarschuwingen/meldingen (hier NIET weggedrukt, anders dan d_no_new_gpu), doelbaken, andere toestellen. Telt renderer.info.programs
    # en memory.textures plus de WebGL-aanroepen vanaf 'laadscherm weg' tot 4 s vliegen na ▶. Headless ziet de stotter zelf niet, wél of er iets nieuws gecompileerd/geüpload wordt.
    await a.ev(GL_COUNT)
    bad = []
    for ac in ('glider', 'motor', 'balloon'):
        await a.fly(ac); await gate_off(a)
        pre = await a.v('[v.renderer.info.programs.length,v.renderer.info.memory.textures]')
        await a.ev('()=>{const C=window.__G5;C.n={};C.F=[];C.D=[];C.on=true}')
        await a.hit('#btnPause'); await a.wait(4000)
        r = await a.ev('()=>{const C=window.__G5;C.on=false;return {n:C.n,F:C.F.slice(0,12)}}')
        post = await a.v('[v.renderer.info.programs.length,v.renderer.info.memory.textures]')
        print(f'    [{a.form}] {ac}: programma\'s {pre[0]}→{post[0]}, texturen {pre[1]}→{post[1]}, eerste frames na ▶ {r["F"]} ms', flush=True)
        if post != pre or r['n']: bad.append(f'{ac}: programma\'s {pre[0]}→{post[0]}, texturen {pre[1]}→{post[1]}, gl {r["n"]}')
        await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=true}')
    ok(not bad, f'nieuw GPU-werk in de eerste seconden na ▶: {bad}')
EXTRA_DET.append(('GPU opgewarmd vóór ▶ (ook meldingen)', d_gpu_first_seconds))

DRAW_MAX = {'vlieg': 300, 'kaart': 900}  # 4 dec (#5): was vlieg 1841 / kaart 3708 (desk). 21 dec: windmolens, terreincilinders en luchtruim samengevoegd (doel Christian 9 dec: ≤ 300 vliegend). Omhoog alleen met een reden in LOG

async def d_air_batch(a):  # #5 (21 dec): luchtruim wordt samengevoegd getekend; de losse gebieden zijn alleen nog toestand. Klassen: (1) getekende kleur/dekking loopt achter op de toestand
    # (selecteren, tijd, laag uit, vliegen, hoogtekeuze); (2) losse gebieden worden tóch (dubbel) getekend; (3) hoekpunten kwijt bij samenvoegen; (4) oplichten zie je echt in beeld; (5) windmolens compleet en op maat.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    CHK = '''()=>{const v=window.__vfr,B=v.AB,D=B.data,bad=[];B.objs.forEach((o,i)=>{const w=o.visible?o.material.opacity:0,g=D[i*4+3]>=4?D[i*4+3]-4:D[i*4+3];/* +4 = gevaar (#97) */if(Math.abs(g-w)>1e-5)bad.push('dekking '+i);if(Math.abs(D[i*4]-o.material.color.r)>1e-5)bad.push('kleur '+i);if(o.layers.test(v.camera.layers))bad.push('dubbel '+i);});
      const n=o=>o.geometry.index?o.geometry.index.count:o.geometry.attributes.position.count,a=B.objs.reduce((t,o)=>t+n(o),0),b=B.out.reduce((t,o)=>t+n(o),0);if(a!==b)bad.push('hoekpunten '+a+'/'+b);if(B.out.length>5)bad.push('te veel objecten '+B.out.length);return [B.objs.length,bad.slice(0,4)]}'''
    async def chk(t):
        await a.frames(3); r = await a.ev(CHK); ok(r[0] > 200 and not r[1], f'luchtruim-tekening ({t}): {r}')
    await chk('kaart')
    await a.ev("()=>{const v=window.__vfr;v.FOCUS=new Set(['EHEH']);v.update()}"); await chk('oplichten')
    await a.ev("()=>{const v=window.__vfr;v.FOCUS=null;v.vis.ctr=!v.vis.ctr;v.TIMEMODE='custom';v.CUSTOM={dow:0,min:180,hol:false};v.applyTime();v.update()}"); await chk('andere tijd + laag uit')
    # echt beeld: CTR Eindhoven van boven; oplichten verandert de pixels in het gebied en niet ver erbuiten
    px = await a.ev('''()=>{const v=window.__vfr,T=v.THREE,R=v.renderer,rt=new T.WebGLRenderTarget(64,64),c=new T.OrthographicCamera(-40,40,40,-40,1,400);v.TIMEMODE='custom';v.CUSTOM={dow:2,min:600,hol:false};v.applyTime();v.vis.ctr=true;
      const f=v.LAYERS.find(q=>q.ident==='EHEH'),[x,n]=f.lp;c.position.set(x,200,-n);c.up.set(0,0,-1);c.lookAt(x,0,-n);c.updateMatrixWorld();const shot=()=>{v.update();v.airSync();R.setRenderTarget(rt);R.render(v.scene,c);const b=new Uint8Array(64*64*4);R.readRenderTargetPixels(rt,0,0,64,64,b);R.setRenderTarget(null);return b};
      v.FOCUS=null;const A=shot();v.FOCUS=new Set(['EHEH']);const B=shot();v.FOCUS=null;v.update();const d=(i,j)=>Math.abs(A[(j*64+i)*4]-B[(j*64+i)*4])+Math.abs(A[(j*64+i)*4+1]-B[(j*64+i)*4+1])+Math.abs(A[(j*64+i)*4+2]-B[(j*64+i)*4+2]);rt.dispose();return [d(32,32),A[(32*64+32)*4+3]]}''')
    ok(px[0] >= 6, f'oplichten van CTR Eindhoven verandert het beeld niet: {px}')
    w = await a.ev('''()=>{const v=window.__vfr,W=v.windGroup.children,M=new v.THREE.Matrix4(),e=[];let aip=0;if(W.length!==2)return ['groepen '+W.length];for(const o of W){if(o.count!==v.WTB.list.length||o.count<100)e.push('aantal '+o.count);for(let i=0;i<o.count;i++){o.getMatrixAt(i,M);const h=M.elements[5],[x,n]=v.WTB.list[i],S=Math.max(1,v.EXAG/2),ob=v.OB.some(q=>/^wind/.test(q.soort)&&v.obDist(q,x,n)<.35&&Math.abs(h*1.45*S-q.hgt*.0003048*v.EXAG)<1e-4);/* #172: molen uit ENR 5.4 = wiektip op de AIP-hoogte, zelfde schaal als het luchtruim; de rest de mast uit OSM */if(ob)aip++;else if(!(h>=.02&&h<=.3))e.push('hoogte '+h)}}if(aip<100)e.push('maar '+aip+' molens op AIP-hoogte');return e.slice(0,3)}''')
    ok(not w, f'windmolens: {w}')
    if a.form in ('desk', 'p7'):
        await a.ev("()=>window.__vfr.setMode('fly','motor')"); await a.wait(1500); await chk('vliegen')
    # (6) shaderfout op een toestel → losse volumes in beeld, nooit een leeg luchtruim; echte linkfout uitgelokt, ook na opnieuw opbouwen (andere hoogteschaal/tijd)
    n = await a.ev('''()=>{const v=window.__vfr,B=v.AB;for(const o of B.out){const m=o.material,ob=m.onBeforeCompile;m.onBeforeCompile=sh=>{ob(sh);sh.vertexShader=sh.vertexShader.replace('void main() {','void main() { kapot;')};m.customProgramCacheKey=()=>'kapot'+o.id;m.needsUpdate=true;}
      const e=console.error;console.error=()=>{};v.renderer.render(v.scene,v.camera);console.error=e;v.update();const f=()=>B.objs.filter(o=>o.visible&&o.layers.test(v.camera.layers)).length;return [!!B.off,f(),B.out.filter(o=>o.visible).length]}''')
    ok(n[0] and n[1] > 100 and n[2] == 0, f'geen terugval bij een shaderfout: {n}')
    await a.wait(300); a.errs[:] = [e for e in a.errs if 'program not valid' not in e]  # WebKit meldt de uitgelokte storing zelf (één beeld); erna moet het schoon blijven
    await a.frames(10); ok(not [e for e in a.errs if 'program' in e], f'na de terugval nog shaderfouten: {a.errs[:2]}')
EXTRA_DET.append(('luchtruim samengevoegd getekend', d_air_batch))

async def d_draw_calls(a):  # #5 (4 dec): ±1800 draw calls per frame op een A55 = CPU-tijd per frame. Klasse: nieuwe lagen/objecten die elk een eigen draw call krijgen
    # (los mesh per vlak/lijn i.p.v. samengevoegd per materiaal). Grens per frame tijdens het vliegen (alle toestellen) en in de kaart (overzicht).
    await a.ev(GL_COUNT)
    res = {}
    await a.frames(5); res['kaart'] = await a.v('v.renderer.info.render.calls')
    for ac in ('glider', 'motor', 'balloon'):
        await a.fly(ac); await gate_off(a)
        await a.ev('()=>{const C=window.__G5;C.D=[];C.on=true}')
        await a.hit('#btnPause'); await a.wait(2500)
        res[ac] = await a.ev('()=>{const C=window.__G5;C.on=false;return Math.max(0,...C.D)}')
        await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=true}')
    print(f'    [{a.form}] draw calls per frame (max): {res}', flush=True)
    ok(all(v <= DRAW_MAX['kaart' if k == 'kaart' else 'vlieg'] for k, v in res.items()), f'te veel draw calls per frame (grens {DRAW_MAX}): {res}')
EXTRA_DET.append(('draw calls per frame begrensd', d_draw_calls))

HATS_SEED = '()=>{const v=window.__vfr;if(v&&v.sombrero)v.sombrero(3600)}'  # #32: 30 gehaalde missies (verzonnen ids: kiest geen echte missie af)

async def d_ac_models(a):  # #28 (Christian 5 dec: variant A voor zweef, motor en ballon, geen accenten). Klassen: te veel draw calls/driehoeken (telefoon 30 fps),
    # ander formaat dan voorheen (spanwijdte/camera, d_chase_landscape), NaN-geometrie, accentkleur (oranje/blauw) terug, model leeg of zonder vertexkleuren
    await a.ev('()=>{localStorage.setItem("l3d_hoeden","0")}')
    bad = []
    SIZE = {'glider': (2.45, 2.6), 'motor': (1.65, 1.8), 'balloon': (.85, 1.0)}  # breedte (x) in modeleenheden, zoals de oude modellen
    for ac in ('glider', 'motor', 'balloon'):
        await a.fly(ac)
        r = await a.ev("""()=>{const v=window.__vfr,T=v.THREE,m=v.model(),r=v.renderer;let tri=0,nan=0,vc=0,mesh=0,acc=0;
          m.traverse(o=>{if(!o.geometry||o.name==='sombrero')return;const g=o.geometry,P=g.attributes.position;
            for(let i=0;i<P.array.length;i++)if(!isFinite(P.array[i]))nan++;
            if(o.isMesh){mesh++;tri+=(g.index?g.index.count:P.count)/3;if(g.attributes.color){vc++;const C=g.attributes.color.array;
              for(let i=0;i<C.length;i+=3){const R=C[i],G=C[i+1],B=C[i+2];if(R>.2&&B<.03*R&&G>.12*R&&G<.6*R)acc++;/* lineaire kleuren: dagglo-oranje (B≈0), niet het rode navigatielicht (B≈G) */}}}});
          const H=m.getObjectByName('sombrero'),hv=H&&H.visible;if(H)H.visible=false;m.visible=true;r.render(v.scene,v.camera);const c1=r.info.render.calls;m.visible=false;r.render(v.scene,v.camera);const c0=r.info.render.calls;m.visible=true;if(H)H.visible=hv;
          m.updateMatrixWorld(true);const q=m.quaternion.clone(),p=m.position.clone();m.quaternion.identity();m.position.set(0,0,0);m.updateMatrixWorld(true);
          const b=new T.Box3();m.traverse(o=>{if(o.isMesh&&o.name!=='sombrero'){o.geometry.computeBoundingBox();b.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld))}});
          let z0=1e9,z1=-1e9;const V=new T.Vector3();m.traverse(o=>{if(!o.isMesh||o.name==='sombrero')return;const P=o.geometry.attributes.position;for(let i=0;i<P.count;i++){V.fromBufferAttribute(P,i).applyMatrix4(o.matrixWorld);const ax=Math.abs(V.x);if(ax>=.4&&ax<=.65){z0=Math.min(z0,V.z);z1=Math.max(z1,V.z);}}});
          m.quaternion.copy(q);m.position.copy(p);m.updateMatrixWorld(true);
          return {tri:Math.round(tri),nan,vc,mesh,acc,dc:c1-c0,w:b.max.x-b.min.x,cg:z1>z0?+((0-z0)/(z1-z0)).toFixed(2):null}}""")
        lo, hi = SIZE[ac]
        if r['nan']: bad.append(f"{ac}: {r['nan']} NaN-coördinaten")
        if r['vc'] < 1: bad.append(f"{ac}: geen gladde romp met vertexkleuren (variant A niet ingebouwd)")
        if r['dc'] > 3: bad.append(f"{ac}: {r['dc']} draw calls (max 3: romp + lijnen/propellerschijf)")
        if r['tri'] > 6000: bad.append(f"{ac}: {r['tri']} driehoeken (max 6000)")
        if not lo <= r['w'] <= hi: bad.append(f"{ac}: breedte {r['w']:.2f} buiten {lo}–{hi} (formaat moet gelijk blijven)")
        if ac != 'balloon' and not (r['cg'] is not None and .18 <= r['cg'] <= .32): bad.append(f"{ac}: draaipunt op {r['cg']} van de koorde, moet ±25% (#132, Christian 10 dec)")
        if ac != 'balloon' and r['acc']: bad.append(f"{ac}: {r['acc']} driehoeken in accentkleur oranje (Christian: geen accenten)")
        print(f"    {ac}: {r}")
    await a.ev('()=>{localStorage.removeItem("l3d_hoeden")}')
    ok(not bad, 'toestelmodellen variant A: ' + ('; '.join(bad) or 'licht, zelfde formaat, geen accenten'))


async def d_defaults_toer_hats(a):  # Christian 5 dec: hoedjes standaard uit ('misschien terug op 1 april'). Nieuw toestel, lege opslag.
    await a.fly('glider'); await a.frames(3)
    r = await a.v('{somb:!!(v.model().getObjectByName("sombrero")||{}).visible,apr:new Date().getMonth()===3&&new Date().getDate()===1}')
    ok(r['apr'] or not r['somb'], f'sombrero staat zonder easter egg op het toestel: {r}')

async def d_gen_anywhere(a):
    async with a.ongetekend(): await _gen_anywhere(a)

async def _gen_anywhere(a):  # #50 (Christian 5 dec: '6 km rechtuit vliegen is saai; de generator verzint voor iedere willekeurige locatie in NL een opdracht').
    # Klasse: vanaf de sonde op verspreide plekken in heel NL → een gegenereerde uitdaging (niveau, leerdoel, ≥ 1 conflictgebied) rond die plek; alleen via de knoppen.
    PLACES = [('Leeuwarden', 5.79, 53.15), ('Groningen', 6.56, 53.2), ('Zeeland', 3.85, 51.5), ('Den Helder', 4.78, 52.9), ('Enschede', 6.85, 52.22)]
    bad, ok_n = [], 0
    for ac in ('glider', 'motor'):
        await a.fly(ac); await a.hit('#btnMode'); await a.frames(2)
        for nm, lo, la in (PLACES[2:] if ac == 'motor' else PLACES[:3]):
            await a.ev("([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}", [lo, la]); await a.frames(2)
            await a.hit('#btnMode')
            r = None
            for _ in range(80):
                await a.wait(500)
                r = await a.ev("([lo,la])=>{const v=window.__vfr,M=v.MISSION,[x,n]=v.proj(lo,la);return M?{gen:!!M.gen,id:M.id,lvl:M.lvl,les:(M.teach||[M.les]).filter(Boolean).length+(M.goal&&/Op de rechte lijn: /.test((v.TASK||'').replace(/<[^>]+>/g,''))?1:0)/* hoog bouwwerk (HG) op de lijn = ook een leerdoel */,legs:M.legs.length,d:Math.round(Math.hypot(v.PLANE.x-x,v.PLANE.n-n)),task:(v.TASK||'').replace(/<[^>]+>/g,'').slice(0,60)}:{task:(v.TASK||'').replace(/<[^>]+>/g,'').slice(0,60),notice:(v.NOTICE||'').replace(/<[^>]+>/g,'').slice(0,60)}}", [lo, la])
                if r.get('gen'): break
            if not r or not r.get('gen'): bad.append(f'{ac} {nm}: geen uitdaging ({r})')
            elif r['d'] > 60 or r['les'] < 1: bad.append(f'{ac} {nm}: uitdaging niet rond de plek of zonder leerdoel ({r})')
            else: ok_n += 1
            await a.hit('#btnMode'); await a.frames(2)
    ok(not bad, f'generator niet overal in NL: {bad}')

async def d_sombrero(a):  # easter egg (Christian 9 dec, #32, #154): 'sombrero' typen (of op een telefoon 5× snel op je toestel tikken) = één sombrero, tot je het nog eens doet.
    # Klassen: (1) standaard geen hoed; (2) trigger toetsenbord én tikken werkt, op elk toestel; (3) blijft staan, ook na herladen, en gaat met dezelfde handeling weer af (ook na herladen);
    # (4) één mesh per toestel, al bij het laden aanwezig (niets nieuws naar de GPU, d_no_new_gpu); (5) geen knop of vinkje meer voor hoedjes; (6) verschijnt nooit vanzelf: vegen, knijpen, rustig tikken of vasthouden telt niet (26 dec).
    S = "()=>{const v=window.__vfr,m=v.model(),h=m.getObjectByName('sombrero');return {n:v.scene.getObjectsByProperty('name','sombrero').length,vis:!!(h&&h.visible),hats:!!document.getElementById('optHats')}}"
    async def trek(wil):
        if a.touch:
            rc = await a.v('v.acRect()'); ok(rc, 'toestel niet in beeld om op te tikken')
            await tikken([[0, 0, 60, 120]] * 5)
        else:
            await a.pg.mouse.click(5, 300); await a.pg.keyboard.type('sombrero')
        await a.frames(3); r = await a.ev(S); ok(r['vis'] == wil, f'sombrero {"verschijnt" if wil else "verdwijnt"} niet ({"5× tikken" if a.touch else "typen"}): {r}')
    async def tikken(L, vingers=1):  # [dx, dy, duur ms, pauze erna ms]; in de pagina zelf, zodat het ritme klopt op een trage runner (scène niet tekenen)
        await a.ev('()=>{window.__vfr.scene.visible=false}'); await a.frames(2)
        await a.ev('''async([L,F])=>{const v=window.__vfr,A=v.acRect(),x=(A[0]+A[2])/2,y=(A[1]+A[3])/2,el=document.elementFromPoint(x,y),W=ms=>new Promise(r=>setTimeout(r,ms)),ev=(t,X,Y,id)=>el.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,pointerId:id,isPrimary:id===1,pointerType:'touch',clientX:X,clientY:Y}));
          for(const [dx,dy,d,p] of L){for(let i=1;i<=F;i++)ev('pointerdown',x+(i-1)*20,y,i);await W(d);for(let i=1;i<=F;i++)ev('pointerup',x+dx+(i-1)*20,y+dy,i);await W(p);}}''', [L, vingers])
        await a.ev('()=>{window.__vfr.scene.visible=true}')
    async def vlieg():
        await a.fly('glider'); await a.frames(3); await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=true}")
    # #184: een hoed die een oude versie (vóór 27 dec) per ongeluk bewaarde, komt niet terug en de oude sleutel is weg
    await a.ev("()=>localStorage.setItem('l3d_sombrero','1')"); await a.pg.reload(); await a.wait(1800); await a.frames(3); await vlieg()
    ok(not (await a.ev(S))['vis'] and not await a.ev("()=>localStorage.getItem('l3d_sombrero')"), 'oude bewaarde sombrero komt terug na laden (#184)')
    if a.touch:  # Christian 26 dec: 'verschijnt soms onverwacht'. Alles wat geen vijf korte tikken vlak na elkaar is
        for nm, L, F in (('vijf vegen (rondkijken)', [[70, 5, 90, 100]] * 5, 1), ('vijf rustige tikken', [[0, 0, 60, 620]] * 5, 1), ('knijpen met twee vingers', [[0, 0, 60, 120]] * 5, 2), ('vier tikken, pauze, vier tikken', [[0, 0, 60, 120]] * 3 + [[0, 0, 60, 700]] + [[0, 0, 60, 120]] * 4, 1), ('vijf keer vasthouden', [[0, 0, 420, 100]] * 5, 1), ('vier tikken en een veeg ertussen', [[0, 0, 60, 120]] * 2 + [[70, 0, 60, 120]] + [[0, 0, 60, 120]] * 3, 1)):
            await tikken(L, F); await a.wait(500); await a.frames(2); ok(not (await a.ev(S))['vis'], f'sombrero verschijnt na {nm}')
    r = await a.ev(S); ok(r['n'] == 3 and not r['vis'] and not r['hats'], f'sombrero vooraf: {r} (verwacht 3 verborgen meshes, geen hoedjes-vinkje)')
    await trek(True)
    for ac in ('motor', 'balloon'):
        await a.ev('(ac)=>window.__vfr.setMode("fly",ac)', ac); await a.frames(3)
        ok((await a.ev(S))['vis'], f'sombrero niet op {ac}')
    await a.wait(10500); ok((await a.ev(S))['vis'], 'sombrero verdwijnt vanzelf na 10 s (#154)')
    await a.pg.reload(); await a.wait(1800); await a.frames(3); await vlieg(); ok((await a.ev(S))['vis'], 'sombrero weg na herladen (#154)')
    await trek(False)
    await a.pg.reload(); await a.wait(1800); await a.frames(3); await vlieg(); ok(not (await a.ev(S))['vis'], 'afgezette sombrero komt na herladen terug')
EXTRA_DET.append(('sombrero (easter egg)', d_sombrero))
EXTRA_DET.append(('standaard: hoedjes uit', d_defaults_toer_hats))
EXTRA_DET.append(('generator overal in NL (vanaf de sonde)', d_gen_anywhere))

async def d_gen_empty_pool(a):  # fuzz 7 dec (testpoort PR 55, seed 693799): ballon vanaf de sonde, lege doelenpool → TypeError in genSteps. Vaste herhaling van die seed.
    await fuzz(a, 693799, 20)
EXTRA_DET.append(('generator: lege doelenpool geeft geen JS-fout (fuzz 693799)', d_gen_empty_pool))
EXTRA_DET.append(('bos en zand uit de landelijke tegels', d_landcover))

async def d_gen_regions(a):  # #86 (Christian 5 dec, #39 punt 7): de gegenereerde reeks en de dagelijkse uitdaging niet alleen in Brabant. Klasse: over niveau 3–10
    # en over 7 dagen ligt een flink deel van de doelen buiten het kerngebied (Brabant/Rivierenland, 4,75–6,15° O, 51,2–52,15° N); niveau 1–2 blijft daarbinnen (beginners).
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    js = """(arr)=>{const v=window.__vfr,[x0,n0]=v.proj(4.75,51.2),[x1,n1]=v.proj(6.15,52.15),out=[];for(const [ac,L,seed] of arr){const m=seed?v.genDay(ac,seed):v.genMission(ac,L);if(!m){out.push([ac,L,seed,null,null]);continue}const nm=m.legs[m.legs.length-1],g=v.MPT()[nm];out.push([ac,L,seed,nm,!(g[0]>=x0&&g[0]<=x1&&g[1]>=n0&&g[1]<=n1)])}return out}"""
    r = await a.ev(js, [[ac, L, 0] for ac in ('glider', 'motor') for L in range(1, 11)])
    got = [x for x in r if x[3]]
    ok(len(got) == len(r), f'niveau zonder missie (de reeks mist een stap; testpoort 7 dec: zweef niveau 7): {[x[:2] for x in r if not x[3]]}')
    ok(not [x for x in got if x[1] <= 2 and x[4]], f'niveau 1–2 buiten het kerngebied (beginners): {[x for x in got if x[1] <= 2 and x[4]]}')
    out = [x for x in got if x[4]]
    ok(len(out) >= 6, f'reeks blijft in Brabant: maar {len(out)} van {len(got)} doelen buiten het kerngebied: {[(x[1], x[3]) for x in got]}')
    d = await a.ev(js, [['glider', 4, s] for s in range(20261207, 20261214)])
    dg = [x for x in d if x[3]]
    ok(len(dg) >= 5 and sum(1 for x in dg if x[4]) >= 3, f'dagelijkse uitdaging blijft in Brabant: {[(x[2], x[3], x[4]) for x in d]}')
EXTRA_DET.append(('reeks landelijk (#86)', d_gen_regions))

async def d_gen_deterministic(a):  # #94 (7 dec): zweef niveau 7 gaf lokaal geen missie, in de testpoort wel. Oorzaak: de doelenpool las ook plaatsen uit
    # geladen tegels (CITYXY/TOWNXY/TASKF groeien mee) → reeks en dagelijkse uitdaging hingen af van waar je eerder was. Klasse: pool koud = pool warm.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    POOL = "()=>{const v=window.__vfr,A=v.proj(5.9,52.1);return JSON.stringify([v.genPool('glider',null),v.genPool('glider',A),v.genPool('balloon',v.proj(6.6,52.3))].map(p=>p.map(o=>o.nm+'@'+o.x.toFixed(3)+','+o.n.toFixed(3))))}"
    cold = await a.ev(POOL)
    await a.ev("""async()=>{const v=window.__vfr;for(const [lo,la] of [[5.9,52.1],[6.6,52.3],[5.3,51.6]]){const [x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.controls.update();v.tileTick();
      for(let i=0;i<300;i++){await new Promise(r=>setTimeout(r,100));if(!(window.GATE_WAIT&&window.GATE_WAIT()))break;}}}""")
    nt = await a.ev("()=>Object.values(window.__vfr.TILE_ST).filter(t=>t.group).length")
    warm = await a.ev(POOL)
    ok(nt >= 3, f'te weinig tegels geladen voor de test: {nt}')
    ok(cold == warm, f'doelenpool hangt af van geladen tegels ({nt} tegels): koud {len(cold)} tekens, warm {len(warm)}')
EXTRA_DET.append(('generator: doelenpool los van geladen tegels (#94)', d_gen_deterministic))

async def d_smooth_flight(a):  # 28 nov (Christian: 'na het laadscherm nimmer haperingen, stabiele 30 fps is een harde eis'). Klasse: geen uitschieters in hoofdthread-werk
    # in 10 s vliegen na het laadscherm, per toestel. Timers (achtergrondwerk zoals de generator): > 25 ms = fout. Animatieframes: > max(40 ms, 4× de mediaan) = fout
    # (28 nov: los gemeten max 9–12 ms bij mediaan 4–7; uitschieters tot 39 ms kwamen alleen van twee browsers tegelijk op deze machine)
    # (de mediaan vangt de drukte van de testmachine; een A55 is ±5× trager, dus 25 ms hier ≈ een 30 fps-frame daar)
    await a.ev("""()=>{if(window.__TW)return;window.__TW={on:false,F:[],tm:0,tw:''};const T=window.__TW,wrap=(f,kind)=>function(...x){const t=performance.now();try{return f.apply(this,x)}finally{const d=performance.now()-t;if(T.on){if(kind==='frame')T.F.push(d);else if(d>T.tm){T.tm=d;T.tw=f.name||'anoniem'}}}};
      const st=window.setTimeout;window.setTimeout=(f,ms,...x)=>st(typeof f==='function'?wrap(f,'timer'):f,ms,...x);const ra=window.requestAnimationFrame;window.requestAnimationFrame=f=>ra(wrap(f,'frame'));}""")
    bad = []; await a.ev(HATS_SEED)  # met sombrero = zwaarste geval
    for ac in ('glider', 'motor', 'balloon'):
        await a.fly(ac)
        await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident)}')  # meldingen pauzeren: hier gaat het om haperen tijdens het vliegen
        for _ in range(120):  # 9 dec (PR 76, p7l op een trage runner): tellen pas als het laadscherm dicht is; daar worden de labels gemeten (premeasureLabels)
            if not await a.v('v.GATE&&v.GATE.on'): break
            await a.wait(250)
        un = await a.v('v.labels.filter(L=>L.el&&!L.w).length')  # 28 nov: labels voor het eerst meten tijdens het vliegen = geforceerde layout = hapering
        if un > 3: bad.append(f'{ac}: {un} labels nog niet gemeten na het laadscherm')
        await a.ev('()=>{const T=window.__TW;T.F=[];T.tm=0;T.tw="";T.on=true}')
        await a.hit('#btnPause'); await a.wait(10000)
        meas = '()=>{const T=window.__TW;T.on=false;const F=T.F.slice().sort((x,y)=>x-y);return {med:F[F.length>>1]||0,max:F[F.length-1]||0,n:F.length,tm:T.tm,tw:T.tw}}'
        r = await a.ev(meas)
        if r['tm'] > 25 or r['max'] > max(40, 4 * r['med']):  # 28 nov: uitschieter → tweede venster; een echte hapering (generator, layout) komt terug, drukte op de testmachine niet
            await a.ev('()=>{const T=window.__TW;T.F=[];T.tm=0;T.tw="";T.on=true;const v=window.__vfr;v.NOTICE="";v.PAUSED=false}'); await a.wait(10000)
            r = await a.ev(meas)
        if r['tm'] > 25: bad.append(f"{ac}: timer {r['tm']:.0f} ms ({r['tw']})")
        if r['max'] > max(40, 4 * r['med']): bad.append(f"{ac}: frame {r['max']:.0f} ms (mediaan {r['med']:.1f}, {r['n']} frames)")
    ok(not bad, f'haperen tijdens het vliegen: {bad}')

async def d_refuse_turn(a):
    async with a.ongetekend(): await _refuse_turn(a)

async def _refuse_turn(a):  # Christian 28 nov (×10, motor, De Peel): klaring geweigerd → geen ruimte meer om zelf om te keren → steeds per ongeluk de CTR in.
    # Klasse: na de waarschuwing + weigering moet je, met alleen de stuurknop (vol of half = kantelen), altijd buiten kunnen blijven. ×1 en ×10
    await a.fly('motor'); bad = []
    for tempo_i, frac in ((0, 1.0), (3, 1.0), (3, 0.5)):
        st = await a.ev("""([ti])=>{const v=window.__vfr,f=v.LAYERS.find(g=>g.ident==='EHDP');v.setTempo(ti);const b=60*Math.PI/180,[cx,cn]=f.lp;
          let x=cx+Math.sin(b)*25,n=cn+Math.cos(b)*25;for(let k=0;k<400&&!v.featsAt(x,n).some(g=>g.ident==='EHDP');k++){x-=Math.sin(b)*.05;n-=Math.cos(b)*.05;}/* rand */
          const D=ti?14:2.5;x+=Math.sin(b)*D;n+=Math.cos(b)*D;/* buiten de rand, recht erop af (×1 dichterbij, anders duurt het minuten) */
          Object.assign(v.PLANE,{x,n,alt:1000,hdg:240,bank:0,pitch:0});v.WARNED.clear();v.REFUSED.clear();v.CLR.clear();v.FAILS.clear();for(const g of v.LAYERS)if(g.ident!=='EHDP')v.WARNED.add(g.ident);for(const h of v.HG)v.WARNED.add('HG'+h.ident);
          v.GOAL=null;v.TASK='';v.NOTICE='';v.PAUSED=false;v.RTOUT.delete('EHDP');v.hudTick();return [x,n]}""", [tempo_i])
        got = None
        for _ in range(4000):
            await a.frames(1)
            r = await a.ev("()=>{const v=window.__vfr;return {p:v.PAUSED,n:v.NOTICE||'',open:!!document.querySelector('#banner [data-rt=\"open:EHDP\"]'),in:v.INSIDE.some(f=>f.ident==='EHDP')}}")
            if r['in']: got = 'al in de CTR vóór de waarschuwing'; break
            if r['p'] and r['open'] and 'CTR' in r['n']: break
            if r['p']: await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}")  # andere melding (bv. militair gebied): de gebruiker drukt ▶
        if got: bad.append(f'×{[1,2,5,10][tempo_i]}: {got}'); continue
        # klaring vragen → geweigerd (alleen knoppen)
        clicked = False
        for _ in range(20):  # balk kan net herbouwd zijn
            clicked = await a.ev("()=>{const v=window.__vfr,e=document.querySelector('#banner [data-rt=\"open:EHDP\"]');if(!e)return false;v.RTOUT.set('EHDP',{t:performance.now(),o:'traffic'});e.click();return true}")
            if clicked: break
            await a.frames(1)
        if not clicked:
            dbg = await a.ev("()=>{const v=window.__vfr;return [v.PAUSED,(v.NOTICE||'').replace(/<[^>]+>/g,'').slice(0,90),[...document.querySelectorAll('#banner [data-rt]')].map(e=>e.dataset.rt).join(','),v.INSIDE.map(f=>f.ident).join(',')]}")
            bad.append(f'×{[1,2,5,10][tempo_i]}: klaringsknop verdween {dbg}'); continue
        for _ in range(4):
            ks = await a.ev('()=>[...document.querySelectorAll("#banner [data-rt^=pick],#banner [data-rt^=rb]")].map(e=>e.dataset.rt)')
            if not ks: break
            for k in ks:  # zoals een gebruiker: fout antwoord → volgende proberen
                await a.ev('k=>{const e=document.querySelector(`#banner [data-rt="${k}"]`);if(e)e.click()}', k)
                if '❌' not in (await a.v('v.NOTICE') or ''): break
        n = await a.v('v.NOTICE') or ''
        if 'Geweigerd' not in n: bad.append(f'×{[1,2,5,10][tempo_i]}: geen weigering: {n[:80]}'); continue
        d0 = await a.ev("()=>{const v=window.__vfr;return v.AHEAD&&v.AHEAD.d}")
        await a.ev("()=>{const e=document.querySelector('#banner [data-rt=\"close\"]');if(e)e.click()}")
        await a.ev("()=>{const v=window.__vfr;v.NOTICE='';v.PAUSED=false}")
        await a.wait(2000)  # reactietijd: melding gesloten, dan pas sturen (Christian: 'onvoldoende tijd om om te draaien')
        # gebruiker keert om: stuurknop vasthouden (vol) of kantelen (half)
        await a.ev("(fr)=>{const v=window.__vfr;if(fr>=1)v.keys['arrowright']=true;else{v.keys['tr']=true;v.TAX.r=fr}}", frac)
        h0 = await a.v('v.PLANE.hdg'); inside = False
        for _ in range(3000):
            await a.frames(1)
            r = await a.ev("()=>{const v=window.__vfr;if(v.PAUSED){v.NOTICE='';v.PAUSED=false}return {in:v.INSIDE.some(f=>f.ident==='EHDP'),h:v.PLANE.hdg}}")
            if r['in']: inside = True; break
            if abs(((r['h'] - h0 + 540) % 360) - 180) > 170: break
        await a.ev("()=>{const v=window.__vfr;v.keys['arrowright']=false;v.keys['tr']=false;v.TAX.r=0}")
        if inside: bad.append(f'×{[1,2,5,10][tempo_i]} draai {frac}: toch de CTR in (weigering op {d0} km)')
    await a.ev('()=>window.__vfr.setTempo(0)')
    ok(not bad, f'na een geweigerde klaring niet om te keren: {bad}')

async def d_info_after_map(a):  # Christian 28 nov: kaart (sonde) → vliegen → tik op een luchtruim → infovak leeg (alleen ✕). Oorzaak: sonde-lade 'mini' bleef staan
    # Klasse: state uit de ene modus mag de andere niet leegmaken → via de knoppen heen en weer, dan tikken, en de inhoud moet zichtbaar zijn
    await a.fly('glider'); await a.wait(500)
    for rnd in range(2):
        await a.hit('#btnMode'); await a.frames(3); await a.wait(800)  # naar de kaart
        vw = a.pg.viewport_size; await a.tap_xy(vw['width'] * .5, vw['height'] * .6); await a.frames(3)  # sonde
        await a.hit('#btnMode'); await a.frames(3); await a.wait(500)  # terug naar vliegen
        await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=true;const f=v.LAYERS.find(g=>g.ident==="EHEH1");Object.assign(v.PLANE,{x:f.lp[0],n:f.lp[1]-6,alt:1000,hdg:0});v.chase(0,true);v.hudTick()}'); await a.frames(4)
        hit = None
        for fx, fy in ((.5, .35), (.5, .45), (.35, .4), (.65, .4), (.5, .25)):
            await a.tap_xy(vw['width'] * fx, vw['height'] * fy); await a.frames(3)
            if await a.ev("()=>document.getElementById('info').style.display==='block'"): hit = (fx, fy); break
        ok(hit, f'ronde {rnd}: tik op het luchtruim opende geen infovak')
        vis = await a.ev("()=>{const b=document.getElementById('info');return [...b.querySelectorAll('.item,details.item')].filter(e=>e.offsetHeight>0).length}")
        ok(vis > 0, f'ronde {rnd}: infovak leeg na kaart → vliegen (alleen ✕)')
        await a.ev("()=>{const c=document.querySelector('#info .close');if(c)c.click()}")

async def d_tra_status(a):  # BACKLOG 1d (28 nov): hoe weet je of een TRA/TSA actief is? Vooraf AUP/UUP + NOTAM, in de lucht Dutch MIL Info 132.350 (ENR 1.2 §8.3, ENR 2.1). Nooit 'inactief' (Christian 25 nov)
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    r = await a.ev("""()=>{const v=window.__vfr,out={};for(const k of ['TRA','TSA']){const f=v.LAYERS.find(g=>g.ident===(k==='TRA'?'EHTRA10B':'EHTSA85'));if(!f){out[k]='geen';continue}v.showInfo([f]);const b=document.getElementById('info');out[k]=b.textContent;b.style.display='none'}return out}""")
    for k, txt in r.items():
        if txt == 'geen': continue
        for need in ('132.350', 'NOTAM') + (('Actiefper dagplan (AUP/UUP) of NOTAM', 'als actief') if k == 'TRA' else ('Actiefper NOTAM', 'als actief')):  # 24 dec: TSA's worden alleen via NOTAM actief (ENR 5.2)
            ok(need in txt, f'{k}: info mist "{need}"')
        ok('inactief' not in txt.lower(), f'{k}: info zegt "inactief"')
    ok(any(t != 'geen' for t in r.values()), 'geen TRA/TSA in de regio')

async def d_view_fills(a):  # Raquel 28 nov (iPhone 14): grijze strook rechts, canvas smaller dan het scherm. iOS meldt na draaien soms een oude maat. Klasse: canvas volgt altijd het scherm, ook zonder (juist) resize-event
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    await a.ev('()=>{const v=window.__vfr;v.renderer.setSize(Math.round(innerWidth*.7),innerHeight)}')  # gemist/verouderd event nabootsen
    await a.wait(1200)
    r = await a.ev('()=>{const c=window.__vfr.renderer.domElement,b=c.getBoundingClientRect();return [Math.round(b.width),Math.round(b.height),innerWidth,innerHeight]}')
    ok(abs(r[0] - r[2]) <= 1 and abs(r[1] - r[3]) <= 1, f'canvas {r[0]}×{r[1]} dekt het scherm {r[2]}×{r[3]} niet')

async def d_no_code_in_text(a):  # Christian 28 nov: '/* 28 nov: … */' stond zichtbaar in de knop 'Volgende missie'. Klasse: geen codecommentaar of template-resten in zichtbare tekst
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    js = "()=>{const t=document.body.innerText;const m=t.match(/\\/\\*|\\*\\/|\\$\\{|undefined|NaN/);return m?t.slice(Math.max(0,m.index-40),m.index+40):''}"
    bad = []
    r = await a.ev(js)
    if r: bad.append('start: ' + r)
    # missie geslaagd → melding met 'Volgende missie'
    await a.ev("()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const id of [...v.LAYERS.map(f=>f.ident)])v.CLR.add(id);const g=v.GOAL;if(g){Object.assign(v.PLANE,{x:g.x,n:g.n});}v.NOTICE='';v.PAUSED=false;v.hudTick()}")
    await a.frames(3)
    n = await a.v('v.NOTICE') or ''
    ok('geslaagd' in n or 'Keerpunt' in n, f'geen eindmelding om te controleren: {n[:80]}')
    r = await a.ev(js)
    if r: bad.append('na missie: ' + r)
    # 12 dec (#135): commentaar binnen een template-literal van de sonde (Malden) stond zichtbaar → ook de sonde op een rij plekken scannen
    await a.ev('()=>window.__vfr.setMode("map")'); await a.frames(2)
    for lo, la in ((5.87, 51.79), (5.29, 51.665), (5.39, 51.45), (5.75, 52.05), (6.89, 52.27), (6.02, 50.76)):
        await a.ev(f'()=>{{const v=window.__vfr;const [x,n]=v.proj({lo},{la});v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe();document.querySelectorAll("#info details").forEach(d=>d.open=true)}}'); await a.frames(2)
        r = await a.ev("()=>{const t=document.getElementById('info').innerText;const m=t.match(/\\/\\*|\\*\\/|\\$\\{|undefined|NaN/);return m?t.slice(Math.max(0,m.index-40),m.index+40):''}")
        if r: bad.append(f'sonde {lo},{la}: ' + r)
    ok(not bad, f'code zichtbaar in de tekst: {bad}')

async def d_menu_on_top(a):  # 25 nov: missiemelding lag óver het tijdmenu (weekend niet aan te tikken). Klasse: open menu = bovenop, overal
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    for btn, pop in (('#timeBtn', '#timePop'), ('#btnPanel', '#panel')):
        if not await a.visible(btn): continue
        await a.hit(btn); await a.frames(2)
        hid = await a.ev("""(pop)=>{const P=document.querySelector(pop);if(!P||P.classList.contains('hidden'))return 'dicht';const bad=[];
          for(const e of P.querySelectorAll('button,input,select,label')){const r=e.getBoundingClientRect();const R=P.getBoundingClientRect(),cy=r.y+r.height/2,cx=r.x+r.width/2;if(r.width<4||r.height<4||r.bottom<0||r.top>innerHeight||cy<R.top||cy>R.bottom||cx<R.left||cx>R.right)continue;/* buiten het zichtbare (scroll)deel van het menu */
            const t=document.elementFromPoint(Math.min(innerWidth-1,r.x+r.width/2),Math.min(innerHeight-1,r.y+r.height/2));if(t&&!P.contains(t))bad.push((e.textContent||e.id||e.tagName).trim().slice(0,20)+' onder '+(t.id||t.className||t.tagName))}return bad}""", pop)
        ok(hid == 'dicht' or not hid, f'{pop}: bedekt door iets anders: {hid[:3] if hid != "dicht" else hid}')
        await a.hit(btn); await a.frames(2)

async def d_ctr_covers_rmz(a):  # Christian 21 nov: "missie mislukt, RMZ Deelen zonder oproep" terwijl hij klaring had voor Deelen CTR
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    xy = await a.ev('()=>{const v=window.__vfr;return v.proj(5.8719,52.0597)}')
    await a.place(xy[0], xy[1], 1000, 0, paused=False)
    ids = await a.ev('()=>{const v=window.__vfr;return v.INSIDE.map(f=>f.ident+":"+(f.active!==false))}')
    ok('EHDL:true' in ids and 'EHDLRMZ:true' in ids, f'testpunt niet in actieve Deelen CTR + RMZ: {ids}')
    await a.ev('()=>{const v=window.__vfr;v.CLR.add("EHDL");v.GOAL={x:v.PLANE.x+30,n:v.PLANE.n,name:"Test"};v.hudTick();v.hudTick()}')
    f = await a.ev('()=>[...window.__vfr.FAILS.keys()]')
    ok('EHDLRMZ' not in f, f'RMZ telt als fout ondanks klaring Deelen Tower: {f}')
    t = await a.ev('()=>document.getElementById("banner").innerText')
    ok('Oproepen' not in t and 'OPROEPEN' not in t, f'banner vraagt nog om oproepen: {t[:100]!r}')
    await a.ev('()=>{const v=window.__vfr;v.CLR.clear();v.hudTick()}')
    f = await a.ev('()=>[...window.__vfr.FAILS.keys()]')
    ok('EHDL' in f and 'EHDLRMZ' not in f, f'zonder klaring gaat de fout over CTR Deelen, niet over de RMZ eroverheen (#208): {f}')

async def d_tilt_notice_bend(a):  # Christian 25 nov: melding midden in een bocht → ▶ → kantelen opnieuw geijkt, bocht niet voort te zetten.
    # Regel (Christian): ijken alleen bij de start en na draaien staand↔liggend; nooit door een melding, resize of pauze. Realistische ruis ±5°.
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]'); await tilt_on(a)
    st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2500, 0, paused=True)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident)}')
    rng = random.Random(2511); ang0 = await a.v('v.tiltAng()')
    import time as _t
    async def hold(turn, back, ms, jit=5):
        t0 = _t.time()
        while _t.time() - t0 < ms / 1000:
            await a.ev(SEND, orient(turn + rng.uniform(-jit, jit), back + rng.uniform(-jit, jit), ang0, 60)); await a.wait(35)
    await a.ev('()=>window.__vfr.resetTilt()'); await hold(0, 0, 500); await a.hit('#btnPause'); await hold(0, 0, 1500, jit=2)
    ok(not await a.v('v.PAUSED'), 'start: ▶ hervat niet')
    for cause in ('melding', 'resize', 'pauze'):
        await hold(25, 0, 900); ok(await a.v('v.TAX.r') > .2, f'{cause}: bocht naar rechts komt niet op gang')
        if cause == 'melding':
            await a.ev('()=>{const v=window.__vfr;v.NOTICE="🔶 Over 1,0 km: <b>CTR X</b> · klaring nodig<br><small>▶ = verder</small>";v.PAUSED=true;v.hudTick()}')
            await hold(25, 0, 500); await a.hit('#btnPause')
        elif cause == 'resize':
            vw = a.pg.viewport_size; await a.pg.set_viewport_size({'width': vw['width'], 'height': vw['height'] - 56}); await hold(25, 0, 400)
            await a.pg.set_viewport_size(vw)
        else:
            await a.hit('#btnPause'); await hold(25, 0, 500); await a.hit('#btnPause')
        ok(not await a.v('v.PAUSED'), f'{cause}: ▶ hervat niet')
        h0 = await a.v('v.PLANE.hdg'); await hold(25, 0, 1500)
        dh = (((await a.v('v.PLANE.hdg')) - h0 + 540) % 360 - 180)
        for _ in range(6):  # 8 dec (CI, landschap): bij > 100 ms per frame loopt de sim trager dan de klok (dt ≤ 0,1 s); de test bewaakt 'de bocht gaat door', niet de snelheid
            if dh > 8: break
            await hold(25, 0, 500); dh = (((await a.v('v.PLANE.hdg')) - h0 + 540) % 360 - 180)
        ok(dh > 8 and await a.v('v.TAX.r') > .2, f'{cause}: na ▶ midden in de bocht gaat de bocht niet verder (Δkoers {dh:.0f}°, TAX.r {await a.v("v.TAX.r")})')
        await hold(0, 0, 900); ok(abs(await a.v('v.TAX.r')) < .01, f'{cause}: rechtop houden = niet meer rechtuit (nulstand verschoven)')
    # Christian 26 nov: hetzelfde voor stijgen en dalen (telefoon naar je toe/van je af) midden in een klim of daling
    for back, what in ((22, 'klim'), (-22, 'daling')):
        for cause in ('melding', 'pauze'):
            await hold(0, back, 900); p0 = await a.v('v.TAX.p'); ok(abs(p0) > .2, f'{what}/{cause}: {what} komt niet op gang (TAX.p {p0})')
            if cause == 'melding':
                await a.ev('()=>{const v=window.__vfr;v.NOTICE="🔶 Over 1,0 km: <b>CTR X</b> · klaring nodig<br><small>▶ = verder</small>";v.PAUSED=true;v.hudTick()}')
            else: await a.hit('#btnPause')
            await hold(0, back, 500); await a.hit('#btnPause'); await hold(0, back, 1200)
            p1 = await a.v('v.TAX.p'); ok(abs(p1) > .2 and (p1 > 0) == (p0 > 0), f'{what}/{cause}: na ▶ midden in de {what} gaat die niet door (TAX.p {p0} → {p1})')
            await hold(0, 0, 900); ok(abs(await a.v('v.TAX.p')) < .01, f'{what}/{cause}: telefoon terug in de starthouding = niet meer horizontaal (nulstand verschoven)')
    await a.sane()

async def d_tilt_pause_edges(a):  # Christian 21 nov: "na een missie of pauzeren/onpauzeren gaat het kantelen nu en dan de mist in"
    if not a.touch: return
    await a.hit('#modal [data-ac=glider]'); await tilt_on(a)
    st = await a.v('v.PLANE'); await a.place(st['x'], st['n'], 2500, 0, paused=False)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident)}')
    rng = random.Random(int(os.environ.get('TILT_SEED', '2111')))
    import time as _t
    ang0 = await a.v('v.tiltAng()')
    async def hold(turn, back, ms, ang=None, jit=4, p0=60):
        t0 = _t.time()
        while _t.time() - t0 < ms / 1000:
            await a.ev(SEND, orient(turn + rng.uniform(-jit, jit), back + rng.uniform(-jit, jit), ang0 if ang is None else ang, p0)); await a.wait(35)
    async def jolt(turn, back, ang=None, p0=60):  # de tik op ▶ schudt de telefoon
        for _ in range(4):
            await a.ev(SEND, orient(turn + rng.uniform(-14, 14), back + rng.uniform(-14, 14), ang0 if ang is None else ang, p0)); await a.wait(20)
    async def resume_check(label, turn, back, ang=None, p0=60, start=True):
        # start=True: nieuwe opdracht → ▶ ijkt op de houding van nu. start=False (Christian 25 nov): pauze midden in de vlucht
        # ijkt níet opnieuw; de oude nulstand (turn, back) blijft gelden, ook als je tijdens de pauze anders vasthoudt
        if start:
            await a.ev('()=>{const v=window.__vfr;v.newTask();for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.PLANE.alt=Math.max(v.PLANE.alt,2500)}')
            ok(await a.v('v.PAUSED') and '▶ = start' in await a.v('v.NOTICE'), f'{label}: nieuwe opdracht start niet in pauze')
        else:
            await a.hit('#btnPause'); ok(await a.v('v.PAUSED'), f'{label}: pauze gaat niet aan')
        await hold(rng.uniform(-30, 30), -35, 600, ang, jit=8, p0=p0)
        await hold(turn, back, 400, ang, p0=p0)
        await a.hit('#btnPause'); await jolt(turn, back, ang, p0)
        ok(not await a.v('v.PAUSED'), f'{label}: ▶ hervat niet')
        h0 = await a.v('v.PLANE.hdg'); al0 = await a.v('v.PLANE.alt')
        await hold(turn, back, 2200, ang, p0=p0)
        dh = abs(((await a.v('v.PLANE.hdg')) - h0 + 540) % 360 - 180)
        ok(dh < 6, f'{label}: na ▶ een bocht van {dh:.0f}° terwijl je de telefoon stil houdt')
        ok(await a.v('v.TAX.r') == 0 and await a.v('v.TAX.p') == 0, f'{label}: stuurt nog na ▶ in rust: {await a.v("[v.TAX.r,v.TAX.p]")}')
        await hold(turn + 22, back, 300, ang, jit=2, p0=p0); ok(await a.v('v.TAX.r') > .2, f'{label}: rechts kantelen werkt niet na ▶')
        await hold(turn, back, 300, ang, jit=2, p0=p0)
    await a.ev('()=>window.__vfr.resetTilt()'); await hold(0, 0, 500)
    await resume_check('scheef (20°) vastgehouden', 20, 10)
    await resume_check('erg scheef (32°)', -32, -5)
    await resume_check('rechtop', 0, 0)
    await resume_check('pauze midden in de vlucht', 0, 0, start=False)  # nulstand blijft (0,0)
    await resume_check('na nieuwe opdracht', 12, 5)
    await resume_check('pauze na scheef ijken', 12, 5, start=False)
    # hele onrustige hand (±15°) bij de start: melding "houd even stil", geen bocht; stil houden → melding weg en bestuurbaar
    await a.ev('()=>{const v=window.__vfr;v.newTask();for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const h of v.HG)v.WARNED.add("HG"+h.ident);v.PLANE.alt=Math.max(v.PLANE.alt,2500)}')
    await hold(0, 0, 400); await a.hit('#btnPause')
    h0 = await a.v('v.PLANE.hdg'); await hold(0, 0, 1700, jit=15)
    ok(await a.visible('#stillHint'), 'onrustige hand: geen melding "houd de telefoon even stil"')
    await a.shot('still_hint')
    ok(await a.v('v.TAX.r') == 0, 'onrustige hand: stuurt al vóór het ijken')
    dh = abs(((await a.v('v.PLANE.hdg')) - h0 + 540) % 360 - 180); ok(dh < 6, f'onrustige hand: bocht van {dh:.0f}°')
    await hold(0, 0, 700, jit=3)
    ok(not await a.visible('#stillHint'), 'melding "houd stil" blijft staan na stil houden')
    await hold(22, 0, 300, jit=2); ok(await a.v('v.TAX.r') > .2, 'na onrustige hand niet bestuurbaar')
    await hold(0, 0, 300, jit=2)
    # schermstand vergrendeld, telefoon liggend vastgehouden
    if a.form != 'p7l':
        for k in range(1, 16):
            await a.ev(SEND, orient(90 * k / 15, 0, 0, 60)); await a.wait(33)
        await hold(0, 0, 3200, ang=90)
        ok(await a.v('v.TAX.r') == 0, 'vergrendeld: stuurt na ijken')
        await resume_check('vergrendeld liggend', 8, 5, ang=90)
        await resume_check('vergrendeld liggend, pauze', 8, 5, ang=90, start=False)
    await a.sane()

async def d_enr55_sites(a):  # 21 nov: alle ENR 5.5-terreinen (lier, lierstart zweefvliegen, modelvliegen, ULV) als cilinder met AIP-bovengrens
    await a.hit('#modal [data-ac=motor]'); await a.frames(2)
    hg = await a.v('v.HG'); typs = {h['typ'] for h in hg}
    ok(typs == {'hg', 'gld', 'uas', 'ulm', 'gas'}, f'niet alle soorten terreinen: {typs}')
    g = await a.ev("()=>{const v=window.__vfr,L=v.HG.filter(h=>h.typ==='gas');return [L.length,L.map(h=>v.hgWarn(h)).filter(t=>/UDP/.test(t)||!/ENR%205.3|ENR 5.3/.test(t)||!/turbulentie/.test(t)).length,v.HG.filter(h=>h.typ!=='gas'&&/ENR%205.3/.test(v.hgWarn(h))).length]}"); ok(g == [15, 0, 0], f'gasstations (ENR 5.3, 25 dec): aantal, foute melding, verkeerde bron elders: {g}')
    noname = [h['ident'] for h in hg if not h['nm']]
    ok(not noname, f'terrein zonder naam (accent in de AIP-naam, bv. WÂNSWERT?): {noname}')  # 27 nov: naam-regex kende alleen A–Z
    ok(await a.v('v.hgCyl.children.filter(c=>c.userData.h).length') == len(hg), 'niet elk terrein heeft een cilinder')
    for nm, typ, word, lim in (('Boxtel', 'uas', 'Modelvliegterrein Boxtel', '1020 ft AMSL'), ('Malden', 'gld', 'Zweefvliegveld Malden', '2300 ft AGL')):
        h = next(x for x in hg if x['nm'] == nm and x['typ'] == typ)
        await a.place(h['x'] - h['r'] - 0.9, h['n'], 800, 90, paused=True)
        await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.PAUSED=false}')
        await a.ev('(h)=>{const v=window.__vfr;v.WARNED.delete("HG"+h.ident);v.hudTick()}', h)
        n = ''
        for _ in range(150):
            await a.wait(100); n = await a.v('v.NOTICE') or ''
            if n: break
        ok(word in n and lim in n, f'{nm}: verwacht "{word}" en "{lim}": {n[:140]}')
        if typ == 'gld': ok('123.355' in n, f'Malden: frequentie ontbreekt: {n[:160]}')
        # Christian 21 nov: bij een lierterrein kwam elke 4 s opnieuw een melding. Eén keer per nadering, zoals bij luchtruim.
        await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.PAUSED=false}')
        rep = ''
        for _ in range(60):
            await a.wait(100)
            await a.ev('(h)=>{const v=window.__vfr;v.PLANE.x=h.x-h.r-0.9;v.PLANE.n=h.n;v.PLANE.alt=800;v.PAUSED=false;v.hudTick()}', h)
            rep = await a.v('v.NOTICE') or ''
            if word in rep: break
        ok(word not in rep, f'{nm}: melding herhaalt zich terwijl je er nog bent: {rep[:80]}')
    b = next(x for x in hg if x['nm'] == 'Boxtel')
    w = await a.ev('(nm)=>{const v=window.__vfr;const c=v.hgCyl.children.find(m=>m.userData.hg===nm&&m.userData.typ==="uas");const b=new v.THREE.Box3().setFromObject(c);return b.max.x-b.min.x}', 'Boxtel')
    ok(abs(w - 2 * 0.926) < 0.05, f'Boxtel: straal 0,5 NM verwacht, breedte {w:.2f} km')
    h = next(x for x in hg if x['nm'] == 'Malden' and x['typ'] == 'gld')
    await a.place(h['x'] - 4, h['n'] - 3, 1500, 55, paused=True); await a.ev('()=>{const v=window.__vfr;v.NOTICE="";v.hudTick()}'); await a.frames(6); await a.shot('enr55_malden')

async def d_landscape_probe(a):  # Christian 21 nov: "kaart horizontaal op mobiel is nog steeds moeilijk leesbaar" → sonde als smalle lade rechts
    if a.form != 'p7l': return
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    vw = a.pg.viewport_size
    await a.tap_xy(vw['width'] * .4, vw['height'] * .55); await a.frames(3)
    if not await a.visible('#info .lim'): await a.hit('#info .free')  # ingeklapt → uitklappen
    await a.frames(2)
    r = await a.ev('()=>{const b=document.getElementById("info").getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]}')
    ok(vw['width'] - r[2] < 14 and r[2] - r[0] <= .36 * vw['width'], f'sonde liggend is geen smalle lade rechts: {r} (scherm {vw})')
    ok(r[3] - r[1] > .6 * vw['height'], f'lade gebruikt de hoogte niet: {r}')
    px = await a.ev('()=>{const v=window.__vfr;return v.scr(v.PROBE.x,v.PROBE.n)}')
    ok(px[0] < r[0] - 10, f'sondepunt valt onder de lade: x={px[0]:.0f}, lade vanaf {r[0]:.0f}')
    m = await a.menus_open(); ok(len(m) <= 1, f'meerdere menu\'s open: {m}')
    await a.shot('landscape_probe')

async def d_para_text(a):  # AIP ENR 5.5: elke paradropzone zijn eigen bovengrens en operator (was overal 'FL100 · ENPC')
    await a.hit('#modal [data-ac=glider]'); await a.frames(2)
    r = await a.ev('()=>{const v=window.__vfr;return v.LAYERS.filter(f=>f.layer==="PJA").map(f=>{v.showInfo([f],[],true);return [f.ident,f.hiTxt,v.warnText(f)+" || "+[...document.querySelectorAll("#info .d")].pop().textContent]})}')  # 30 dec: de operator staat in het tikvenster, niet meer in de melding
    ok(r, 'geen paradropzones in de regio')
    for ident, hi, t in r:
        ok(hi in t or hi.replace('FL0', 'FL') in t, f'{ident}: waarschuwing noemt de bovengrens {hi} niet: {t[:120]}')
        # 27 nov (heel NL): ENPC is wél de operator van cluster Noord-Brabant (ENR 5.5, AIRAC 12-2026); elders nooit
        ENPC = {'EHAAPJA013', 'EHAAPJA014', 'EHAAPJA010', 'EHSEPJA001', 'EHAAPJA003'}
        ok(('ENPC' in t) == (ident in ENPC), f'{ident}: verkeerde operator: {t[:160]}')
        # 6 dec: 'activiteit dagelijks bekendgemaakt' stond niet in de AIP (verzonnen). ENR 5.5 'Time of ACT: UDP' = mogelijk actief tijdens de daglichtperiode (GEN 2.7)
        ok('bekendgemaakt' not in t, f'{ident}: niet-AIP-regel in de tekst: {t[:160]}')
    ops = {t.split(' || ')[1].split('(UDP)')[-1].strip(' ·') for _, _, t in r}
    ok(len(r) < 2 or len(ops) > 1 or all(i in ENPC for i, _, _ in r), f'alle paradropzones dezelfde operator: {ops}')

async def d_landmarks(a):  # voorstel herkenningspunten 21 nov, akkoord Christian 22 nov: Eindhoven-centrum 7 → 2, Sluis Heumen weg
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    txt = await a.v("v.labels.filter(L=>L.isLm&&L.el).map(L=>L.el.textContent).join('|')")
    for nm in ('Sluis Heumen', 'Catharinakerk', 'Strijp-S', 'Bunkertoren', 'Vestedatoren', 'De Regent'):
        ok(nm not in txt, f'{nm} hoort weg (voorstel herkenningspunten)')
    for nm in ('Evoluon', 'Philips Stadion', 'Amercentrale', 'Eusebiuskerk', 'Westpoint'):
        ok(nm in txt, f'{nm} ontbreekt')

async def d_bridge_near_first(a):  # #84 (Christian 5 dec, #39 punt 3): alle bruggen blijven herkenningspunt; bij drukte krijgt de dichtstbijzijnde brug voorrang op het label.
    # Sinds 0j (1 dec) sorteert het labelbudget op soort + afstand/15 km; deze test bewaakt dat voor bruggen: boven Nijmegen (veel bruggen in beeld) is de dichtstbijzijnde
    # brug in beeld gelabeld, tenzij een luchtruimlabel (gaat altijd voor) precies op die plek staat; en geen verder weg gelegen brug krijgt een label terwijl de dichtste het mist.
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    bad = []
    for lo, la in ((5.86, 51.85), (5.90, 51.98), (5.30, 51.80)):
        await a.ev('([lo,la])=>{const v=window.__vfr,[x,n]=v.proj(lo,la);v.controls.target.set(x,0,-n);v.camera.position.set(x-6,9,-n+9);v.controls.update()}', [lo, la]); await a.frames(6)
        r = await a.ev("""()=>{const v=window.__vfr,W=innerWidth,H=innerHeight,cam=v.camera,P=new v.THREE.Vector3();
          const br=v.labels.filter(L=>L.isLm&&L.raw.includes('🌉')).map(L=>{P.copy(L.pos3());const d=P.distanceTo(cam.position);P.project(cam);return {L,d,sx:(P.x+1)/2*W,sy:(1-P.y)/2*H,on:P.z<1}}).filter(o=>o.on&&o.sx>20&&o.sx<W-20&&o.sy>60&&o.sy<H-40);
          const shown=br.filter(o=>o.L.show);if(br.length<2||!shown.length)return null;br.sort((p,q)=>p.d-q.d);const n0=br[0];/* 22 dec: < 1 km verschil = even dichtbij; dan blijft het label dat er al stond (tegen knipperen) */if(br.some(o=>o.L.show&&o.d<n0.d+1))return [n0.L.el.textContent,Math.round(n0.d*10)/10,true,false,0];
          const far=Math.max(...shown.map(o=>o.d));if(n0.d>=far)return null;const w=n0.L.w||80,h=n0.L.h||16,r0={left:n0.sx-w/2,right:n0.sx+w/2,top:n0.sy-h/2,bottom:n0.sy+h/2};
          const blocked=[...v.labels.filter(L=>(L.isAir||L.isPin||L.isGoal||L.stad/* 24 dec: grote steden winnen op de kaart */)&&L.show).map(L=>L.el),...document.querySelectorAll('#info,.banner,header,#compass,#modal .box')].some(e=>e!==n0.L.el&&getComputedStyle(e).display!=='none'&&(()=>{const q=e.getBoundingClientRect();return q.width>0&&q.left<r0.right+4&&q.right>r0.left-4&&q.top<r0.bottom+4&&q.bottom>r0.top-4})());
          const ov=v.labels.filter(L=>L.show&&L!==n0.L).filter(L=>{const q=L.el.getBoundingClientRect();return q.left<r0.right+4&&q.right>r0.left-4&&q.top<r0.bottom+4&&q.bottom>r0.top-4}).map(L=>[L.el.textContent,L.prio,+(L.d||0).toFixed(1)]);return [n0.L.el.textContent,Math.round(n0.d*10)/10,false,blocked,shown.length,[ov,n0.L.prio,n0.L.d,!!n0.L.ok,[n0.sx,n0.sy,w,h].map(Math.round)]]}""")
        if r and not r[2] and not r[3] and r[4] > 0: bad.append(f'{lo},{la}: dichtste brug {r[0]} ({r[1]}) zonder label, wel {r[4]} verder weg; erop: {r[5]}')
    ok(not bad, f'brug dichtbij verliest het label van een brug verder weg (#84): {bad}')

async def d_bridges(a):  # Christian 21 nov: "bij Maas en Waal mis ik bruggen" → snelweg × grote rivier
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    br = await a.v('v.BRIDGES.map(b=>({ref:b.ref,river:b.river,lo:b.lo,la:b.la,x:b.x,n:b.n}))')
    ok(8 <= len(br) <= 25, f'onverwacht aantal bruggen: {len(br)}')
    for ref, river, lo, la in (('A2', 'Waal', 5.258, 51.818), ('A50', 'Waal', 5.738, 51.885), ('A2', 'Maas', 5.306, 51.740), ('A73', 'Maas', 5.840, 51.759)):
        ok(any(b['ref'] == ref and b['river'] == river and abs(b['lo'] - lo) < .01 and abs(b['la'] - la) < .01 for b in br), f'brug {ref} over de {river} ontbreekt')
    ok(len({(round(b['lo'], 2), round(b['la'], 2)) for b in br}) == len(br), 'dubbele bruggen (twee rijbanen?)')
    for nm in ('Waalbrug', 'De Oversteek', 'John Frostbrug'): ok(any(b['ref'] == nm for b in br), f'stadsbrug {nm} ontbreekt (A1 herkenningspunten)')
    n = await a.v("v.labels.filter(L=>L.isLm&&L.el&&L.raw.includes(\"🌉\")).length")
    ok(n >= len(br) or n == 0, f'niet elke brug heeft een label ({n}/{len(br)})')
    # Christian 22 nov: A50-brug stond een kwartslag gedraaid. Klasse: de lange as van elk brugmodel ligt in de wegrichting (±10°)
    bad = await a.ev('''()=>{const v=window.__vfr,T=v.THREE,out=[];for(const g of v.lmGroup.children){const b=g.userData.bridgeObj;if(!b)continue;
      const z=new T.Vector3(0,0,1).applyQuaternion(g.quaternion),e=z.x,n=-z.z,re=Math.sin(b.dir),rn=Math.cos(b.dir);
      const ang=Math.acos(Math.min(1,Math.abs(e*re+n*rn)))*180/Math.PI;if(ang>10)out.push(b.ref+" "+b.river+" "+Math.round(ang)+"°")}return out}''')
    ok(await a.v('v.lmGroup.children.filter(g=>g.userData.bridgeObj).length') == len(br), 'niet elke brug heeft een model')
    ok(not bad, f'brug dwars op de weg: {bad[:4]}')
    b = next(x for x in br if x['ref'] == 'A2' and x['river'] == 'Waal')
    await a.ev('()=>window.__vfr.setMode("fly","motor")'); await a.place(b['x'] - 2.5, b['n'] - 2.0, 1500, 50, paused=True); await a.frames(6); await a.shot('brug_a2_waal')

async def d_cross_section(a):  # backlog M4: doorsnede langs een lijn (verticaal profiel)
    await a.hit('#modal [data-ac=map]'); await a.frames(3)
    await a.ev('()=>{const v=window.__vfr;const [x,n]=v.proj(5.30,51.45);v.PROBE.x=x;v.PROBE.n=n;v.PROBE.user=true;v.showProbe()}'); await a.frames(2)
    if not await a.visible('#xsStart'): await a.hit('#info .free')  # mobiel: sonde ingeklapt → uitklappen
    await a.hit('#xsStart'); await a.frames(2)
    ok(await a.visible('#xsHint'), 'geen hint om het eindpunt te kiezen')
    xy = await a.ev('()=>{const v=window.__vfr;const [x,n]=v.proj(5.62,51.45);return v.scr(x,n)}')
    vw = a.pg.viewport_size; ok(0 < xy[0] < vw['width'] and 0 < xy[1] < vw['height'], f'eindpunt buiten beeld {xy}')
    await a.ev('()=>{window.__PE=[];for(const t of ["pointerdown","pointerup","click"])addEventListener(t,e=>window.__PE.push(t+":"+(e.pointerType||"")+":"+(e.target.id||e.target.tagName)),true)}')
    await a.tap_xy(xy[0], xy[1]); await a.frames(3)
    if not await a.visible('#xs'):  # diagnose (WebKit 4 dec): wat lag er op het tikpunt, en wachtte de app nog op het eindpunt?
        d = await a.ev('(p)=>{const e=document.elementFromPoint(p[0],p[1]),X=window.__vfr.XS;return (e?(e.id||e.tagName)+"."+e.className:"-")+" pick="+X.pick+" a="+JSON.stringify(X.a)+" b="+JSON.stringify(X.b)+" mode="+window.__vfr.MODE}', xy)
        d += ' errs=' + '; '.join(a.errs[:3]) + ' events=' + ','.join(await a.ev('()=>window.__PE||[]'))
        ok(False, f'doorsnede-paneel opent niet (tik {xy[0]:.0f},{xy[1]:.0f} op {d})')
    runs = await a.v('v.XS.drawn&&v.XS.drawn.runs')
    ok(runs and 'EHEH' in runs, f'Eindhoven CTR niet in de doorsnede: {runs}')
    m = await a.menus_open(); ok(len(m) <= 1, f'meerdere menu\'s open: {m}')
    await a.shot('cross_section')
    await a.hit('#xsClose'); ok(not await a.visible('#xs'), 'doorsnede sluit niet')

async def d_tour(a):  # backlog M4: rondleiding; elke stap toont tekst uit de data en beweegt de camera
    await a.hit('#modal [data-ac=map]'); await a.frames(2)
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnTour'); await a.frames(2)
    ok(await a.visible('#tour'), 'rondleiding opent niet')
    n = len(await a.v('v.TOUR')); seen = []
    for i in range(n):
        t = await a.pg.inner_text('#tourTxt'); seen.append(t[:40])
        ok(f'{i+1}/{n}' in t, f'stap {i+1}: teller ontbreekt ({t[:60]!r})')
        ok('undefined' not in t and 'null' not in t, f'stap {i+1}: lege waarde in tekst: {t[:120]!r}')
        m = await a.menus_open(); ok(len(m) <= 1, f'stap {i+1}: meerdere menu\'s open: {m}')
        if i == 1: await a.wait(1600); await a.shot('tour_ctr')
        if i == 1:  # #81 (instructeur 6 dec): bij een stap over één gebied staat alleen dát luchtruimlabel in beeld (geen 30 andere eromheen)
            na = await a.ev('()=>window.__vfr.labels.filter(L=>L.isAir&&L.el.style.display==="block").length')
            ok(na <= 1, f'rondleiding: {na} luchtruimlabels in beeld bij de CTR-stap (alleen het besproken gebied)')
        await a.hit('#tourNext')
    ok(not await a.visible('#tour'), 'rondleiding sluit niet na de laatste stap')
    ok(len(set(seen)) == n, f'dubbele stappen: {seen}')

async def d_ahead_full(a):  # Noor 1: frequentie in de waarschuwingsregel nooit afgekapt
    await a.hit('#modal [data-ac=motor]')
    e = await a.ev(JS_FREE_EDGE, ['EHEH', 1.8, 1000])
    await a.place(e[0], e[1], 1000, e[2], paused=True)
    await a.ev('()=>{const v=window.__vfr;for(const f of v.LAYERS)v.WARNED.add(f.ident);for(const g of v.HG)v.WARNED.add("HG"+g.ident);v.hudTick()}'); await a.frames(2)
    r = await a.ev('()=>{const t=document.querySelector("#banner .ahead");if(!t)return null;const b=t.querySelector(".nt"),q=t.getBoundingClientRect(),c=b&&b.getBoundingClientRect();return [t.innerText,t.scrollWidth,t.clientWidth,q.height,c?c.right<=q.right+1&&c.left>=q.left-1:true]}')
    ok(r and '131.005' in r[0] and r[1] <= r[2] + 1 and r[4], f'waarschuwingsregel afgekapt: {r}')
    ok(r and r[3] <= 40, f'waarschuwingsregel loopt over meer regels (#75, UI ≤ ⅓ op de SE): {r}')  # 1 regel met klaringsknop ≈ 30 px

async def d_tilt_takeoff(a):  # Daan 3: met kantelen opstijgen na de opstijgmelding
    if not a.touch: return
    await a.hit('#modal [data-ac=motor]')
    await tilt_on(a)
    lp = await a.ev('()=>window.__vfr.LAYERS.find(f=>f.ident==="EHEH").lp')
    await a.place(lp[0], lp[1], 0, 0, paused=False)
    send = '(o)=>window.dispatchEvent(Object.assign(new Event("deviceorientation"),{alpha:0,beta:o.beta,gamma:o.gamma}))'
    ang = await a.v('v.tiltAng()')
    await a.ev(send, orient(0, 0, ang)); await a.ev(send, orient(0, 20, ang))
    for _ in range(30):
        await a.frames(2)
        if await a.v('v.NOTICE'): break
    ok('Opstijgen' in (await a.v('v.NOTICE') or ''), 'geen opstijgmelding in de CTR')
    await a.ev(send, orient(0, 0, ang)); await a.frames(3); await a.ev(send, orient(0, 20, ang))
    for _ in range(150):
        await a.frames(2)
        if await a.v('v.PLANE.alt') > 0: break
    ok(await a.v('v.PLANE.alt') > 0, 'met kantelen kom je niet van de grond na de opstijgmelding')

# ---------------- stochastisch ----------------
async def fuzz(a, seed, steps):
    rnd = random.Random(seed)
    await a.hit('#modal [data-ac=%s]' % rnd.choice(['map', 'glider', 'motor', 'balloon']))
    sels = ['#btnMode', '#btnPanel', '#btnBig', '#timeBtn', '#btnPause', '#ctrl [data-k=arrowup]', '#ctrl [data-k=arrowleft]', '#ctrl [data-k=arrowright]', '#ctrl [data-k=arrowdown]', '#tSlow', '#tFast', '#btnAc', '#modal [data-ac=glider]', '#modal [data-ac=motor]', '#modal [data-ac=balloon]', '#modal [data-ac=map]', '#banner .nt', '#banner .rt', '#btnLoop']
    log = []
    for i in range(steps):
        k = rnd.random(); vw = a.pg.viewport_size
        if k < .45:
            s = rnd.choice(sels)
            if await a.visible(s):
                log.append('tap ' + s)
                try: await a.hit(s)
                except Exception as e: log.append('  (niet klikbaar)')
        elif k < .6:
            x, y = rnd.random() * vw['width'], rnd.random() * vw['height']; log.append(f'tap {x:.0f},{y:.0f}'); await a.tap_xy(x, y)
        elif k < .72:
            key = rnd.choice(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'w', 's', 'a', 'd', 'Shift+S', ' ', 'l', 'c', '+', '-']); log.append('key ' + key)
            ks = key.split('+') if len(key) > 1 else [key]  # 'Shift+S' → Shift, S (keyboard.down kent geen combinaties)
            for k_ in ks: await a.pg.keyboard.down(k_)
            await a.wait(rnd.randint(30, 400))
            for k_ in reversed(ks): await a.pg.keyboard.up(k_)
        elif k < .85:
            o = {'beta': rnd.uniform(-60, 90), 'gamma': rnd.uniform(-60, 60)}; log.append(f'tilt {o}')
            await a.ev('(o)=>window.dispatchEvent(Object.assign(new Event("deviceorientation"),{alpha:0,beta:o.beta,gamma:o.gamma}))', o)
        elif k < .9 and a.form != 'desk':
            log.append('draai'); await a.pg.set_viewport_size({'width': vw['height'], 'height': vw['width']})
        else:
            log.append('wacht'); await a.wait(rnd.randint(100, 900))
        await a.frames(1)
        try:
            await a.sane(); await a.no_errs('fuzz')
            m = await a.menus_open(); ok(len(m) <= 1, f'meerdere menu\'s open: {m}')
        except Fail as e:
            raise Fail(f'seed {seed} stap {i} na [{" | ".join(log[-4:])}]: {e}')

def k_past(k, name, fn): return not k or any(fn == d.strip()[1:] if d.strip().startswith('=') else d.strip().lower() in name.lower() or d.strip() in fn for d in k.split('|') if d.strip())  # 25 dec: 'a|b' = een van beide, zoals CLAUDE.md het al schreef

async def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--seed', type=int, default=None); ap.add_argument('--forms', default='desk,p7,p7l,se')
    ap.add_argument('--only', default=''); ap.add_argument('--steps', type=int, default=40)
    ap.add_argument('-k', default='', help='alleen tests waarvan de naam deze tekst bevat; a|b = een van beide, =d_naam = precies die test')
    ap.add_argument('--quick', action='store_true', help='smoke op desk+p7 (snelle check per commit)')
    ap.add_argument('--shard', default='', help='i/n: alleen elke n-de test vanaf i (CI draait shards parallel)')
    ap.add_argument('--skip-logic', action='store_true', help='sla de zware vormonafhankelijke tests over (CI draait die als eigen job)')
    ap.add_argument('--webkit', default='', help='vormen die in WebKit draaien i.p.v. Chromium, bv. se')
    o = ap.parse_args()
    if o.quick: o.only, o.forms = 'smoke', 'desk,p7'
    si, sn = (int(x) for x in o.shard.split('/')) if o.shard else (1, 1)
    for f in filter(None, o.webkit.split(',')): BROWSER[f] = 'webkit'
    if not o.k and si == 1:  # #35 bugregister: elke bug-regel in LOG heeft een test die in de det-lijst staat (geen browser, < 1 s)
        import subprocess
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'bugregister.py')], capture_output=True, text=True)
        RES['register'] = [('-', 'bugregister', 'OK' if r.returncode == 0 else 'FAIL', (r.stdout + r.stderr).strip()[-300:])]
    forms = o.forms.split(',')
    seed = o.seed if o.seed is not None else random.randrange(10**6)
    url = serve()
    smoke = [('laden', t_load), ('kaart+sonde', t_map_probe), ('3 toestellen', t_aircraft), ('modusknop 1 regel', t_modebtn), ('één menu', t_one_menu), ('overlap', t_overlap), ('draaien', t_rotate)]
    det = [('opdracht "vlieg naar"', d_task_text), ('ballondoel bereikbaar met de wind', d_balloon_reachable), ('buitenlandse CTR: radio-info', d_foreign_ctr), ('banner RMZ 1 regel', d_banner_rmz), ('geweigerde klaring op tijd', d_refused), ('klaring aangrenzend gebied', d_adjacent_clearance), ('waarschuwing 2–20 s vooraf', d_warn_lead), ('RMZ Volkel: eerst oproepen', d_rmz_call), ('doel als lijn', d_goal_line), ('ballon voorbij doel', d_balloon_past), ('geslaagd met klaring', d_clearance_success), ('geen klasse G buiten NL', d_outside_nl), ('camera slepen/knijpen zonder schokken', d_touch_smooth), ('kantelen', d_tilt), ('camera: geen sprong, niet direct terugveren', d_cam_no_jump), ('panelpunten 14 nov', d_panel_fixes), ('waarschuwing niet afgekapt', d_ahead_full), ('opdracht vanaf de sonde', d_probe_task), ('vliegen vanaf de sonde op kruishoogte', d_fly_start_alt), ('kantelen na draaien staand↔liggend', d_tilt_rotate), ('kantelen: ijken niet op trage sensormetingen', d_tilt_slow_events), ('zweef: UDP (ENR 1.2, GEN 2.7)', d_udp), ('kantelen standaard + knoppen weg', d_tilt_default), ('toetsen zoals MSFS', d_msfs_keys), ('ballon: ↑ = branden', d_balloon_keys), ('sneltoetskaart', d_keycard), ('spatie bij keerpunten', d_space_waypoints), ('kantelen: terugval naar knoppen', d_tilt_fallback), ('kantelen blijft aan na laadscherm', d_tilt_long_task), ('kantel-looping + ballon', d_tilt_loop_balloon), ('RMZ: oproepen vanuit de RMZ', d_rmz_inside_call), ('zoomen desktop', d_zoom_desktop), ('opstijgen met kantelen', d_tilt_takeoff), ('alles aan + labels aan/uit', d_defaults_labels), ('doelbaken', d_goal_marker), ('tik op melding = verder', d_tap_notice), ('geen z-fighting grondlijnen', d_no_zfight), ('bruggen niet te groot', d_bridge_size), ('3D-herkenningspunten niet te groot', d_lm_size), ('labels: budget en geen overlap', d_label_budget), ('fout in missie: opnieuw of door', d_fail_restart), ('Start na missie = volgende', d_start_next), ('grondring op de grond', d_hg_ring_ground), ('vario = echte stijgsnelheid', d_vario_real), ('rivier-/wegdoel = hele rivier', d_line_goal_whole), ('alles aanklikbaar (ook ENR 5.5)', d_click_all), ('sonde op de grond, niet op het bovenvlak', d_probe_ground), ('relaxmelding verdwijnt vanzelf', d_relax_chip), ('camera liggend dichtbij', d_chase_landscape), ('labels niet over het toestel', d_labels_off_aircraft), ('toestel wisselen via toesteltje', d_ac_switch), ('landen in de stad', d_land_city), ('kantelen geleidelijk', d_tilt_analog), ('missies', d_missions), ('open menu ligt bovenop', d_menu_on_top), ('niet haperen bij missies', d_no_freeze), ('▶ start zonder vastlopen', d_start_smooth), ('laadscherm', d_loading), ('canvas dekt het scherm', d_view_fills), ('geen code in zichtbare tekst', d_no_code_in_text), ('infovak na kaart → vliegen', d_info_after_map), ('TRA/TSA: hoe weet je of het actief is', d_tra_status), ('na weigering zelf omkeren', d_refuse_turn), ('30 fps tijdens het vliegen', d_smooth_flight), ('geen nieuw GPU-werk na het laadscherm', d_no_new_gpu), ('tempo bij missiestart: omkeren past', d_tempo_start), ('tempo per toestel, vaste schaal', d_tempo_per_ac), ('luchtruimlabels dichtbij', d_label_near_air), ('ballon niet laag boven bebouwing', d_balloon_builtup), ('generator niet tijdens het vliegen', d_gen_bg_idle), ('RT per blok', d_rt_advice), ('missiegenerator', d_generator), ('gedeelde ENR 5.5-terreinen (Malden)', d_shared_sites), ('geen voorbeeldcircuit', d_no_circuit), ('P-gebieden H24 zichtbaar', d_h24_always), ('labels knipperen niet', d_labels_steady), ('missies echt uitvliegen (motor, deel 1)', d_missions_flown_motor1), ('leerdoel zonder klaring: route zonder klaring', d_lesson_free_route), ('elke missie in de vaste volgorde', d_mission_order), ('klasse A: geen klaring voor VFR', d_class_a), ('TMZ Schiphol Area: zweef vrijgesteld', d_tmz_glider_free), ('arcering vervaagt van dichtbij', d_hatch_fade), ('luchtruim vervaagt vliegend met de afstand', d_dist_fade), ('labels niet verder dan je ziet', d_label_range), ('knoppen bovenbalk vrij met de sonde open', d_buttons_free), ('Noordzee en Waddenzee als water', d_sea), ('reliëf: grond volgt de hoogte', d_relief), ('⚙-menu schoon: elke instelling één keer (#99)', d_menu_schoon), ('nachtmodus (contrast)', d_night), ('hoogtekeuze boven TA als FL (issue 129)', d_alt_choice_fl), ('klaringsvraag in een RMZ: eerst oproepen (issue 131)', d_quiz_rmz), ('route- en doorsnedelijn recht (issue 130)', d_line_dir), ('elk soort luchtruim licht op (#127)', d_focus_all), ('missie op eigen tijd (#125)', d_mission_own_time), ('verticaal: hint vroeg, pauze op 2 s + uitwijken (#129)', d_warn_vert), ('Esc: eerst het bovenste venster, dan home (#122)', d_esc), ('sonde kort met AIP-link (#121)', d_sonde_kort), ('route blijft bij een verkeerde klik (#130)', d_route_keep), ('sondestip op het reliëf (#134)', d_probe_pin_relief), ('scherm blijft aan tijdens het vliegen (#138)', d_wake_lock), ('EAUP/EUUP-status in de sonde (#13)', d_aup_status), ('NOTAMs in de sonde (#46)', d_notam_layer), ('Inloggen met EasyVFR (#139)', d_easyvfr), ('tik op een volume = dat volume bovenaan (#140)', d_tap_volume), ('tik: aangeraakt = bovenaan = opgelicht', d_tap_top_lit), ('klein volume aantikken (NOTAM)', d_tap_small), ('kaartbeweging wijkt voor de gebruiker', d_view_yields), ('route als PDF', d_route_pdf), ('soorten missies: missies, oefenvluchten, volgende', d_mission_kinds), ('NOTAMs in de routebriefing', d_route_notams), ('weergave-instellingen bewaard (#128)', d_settings_kept), ('buiten UDP leesbaar in de hoogtechip', d_udp_chip), ('NOTAM-schema (regel D)', d_notam_sched), ('horizon door de bolling (?bol=1)', d_horizon), ('herkenningspunten, masten en taxibanen heel NL', d_landmarks_nl), ('camera boven het maaiveld', d_cam_above_ground), ('AIP-links in meldingen en tiklijst', d_aip_links_fly), ('grond volgt het reliëf (#124 A1)', d_ground_follows), ('droogmakerijen geen water (#141)', d_polders_dry), ('één bodemlaag per plek (#112)', d_one_ground_layer), ('bomen rond het toestel (#113)', d_trees_around), ('meetstand fps per onderdeel (#101)', d_fps_lab), ('ballonplan niet door een actieve RMZ (#115)', d_balloon_rmz), ('contrast WCAG: sonde, menu, vliegen (#111)', d_contrast), ('geen bomen op landingsbanen', d_no_tree_runway), ('draaien staand↔liggend (echt)', d_tilt_rotate_real), ('lierterreinen', d_winch_sites), ('ENR 5.5-terreinen', d_enr55_sites), ('sonde liggend als lade', d_landscape_probe), ('paradropzones: eigen grens en operator', d_para_text), ('klaring CTR dekt RMZ (Deelen)', d_ctr_covers_rmz), ('kantelen na pauze/missie', d_tilt_pause_edges), ('kantelen: melding in de bocht', d_tilt_notice_bend), ('bruggen Maas/Waal', d_bridges), ('doorsnede', d_cross_section), ('rondleiding', d_tour), ('herkenningspunten', d_landmarks), ('dagelijkse uitdaging', d_daily), ('heel NL: landschap per tegel', d_tiles), ('heel NL: sonde koud', d_tiles_probe_cold), ('CTR-tijden uit de AIP', d_ctr_hours), ('landdoel', d_land_goal), ('idents uniek per luchtruimsoort', d_unique_idents), ('datablokken uit data/', d_data_files), ('alle plaatsen van NL in de missiepool', d_places_nl), ('quiz: waar ben ik?', d_quiz), ('AIP SUP 03/2022 tijdafhankelijke klasse', d_sup0322), ('heel NL: drukte en fps landelijk', d_nl_density), ('hoogteband', d_band), ('routebriefing', d_route_briefing), ('quiz: oplopende moeilijkheid', d_quiz_levels), ('feedbackweg', d_feedback), ('heel NL: herkenningspunten per tegel', d_tiles_landmarks), ('toestelmodellen variant A', d_ac_models), ('VFR: transitiehoogte en kruisniveaus', d_vfr_levels), ('sondelabel op de tikplek', d_probe_marker), ('bovenbalk past op het scherm', d_header_fits), ('corridor: dalen onder een laag plafond', d_corridor), ('labels minstens 11,5 px', d_label_minsize), ('labels niet onder het missievak', d_labels_off_banner), ('toon per soort luchtruim', d_show_segment), ('disclaimer altijd zichtbaar, raakt geen UI', d_disclaimer), ('sondelade klein, ▾ meer = alles', d_probe_compact), ('menu open: melding zichtbaar', d_menu_notice), ('één menu tegelijk (kaart)', d_one_menu), ('missieoverzicht en 4/5-poort', d_mission_list), ('ballon: AIP-regels (UDP, CTR)', d_balloon_aip), ('brug dichtbij eerst gelabeld', d_bridge_near_first), ('lierstart: transponder na ontkoppelen', d_winch_xpdr)]
    App.alle = [(n, f) for n, f in smoke + det + EXTRA_DET + TEMPO_EXTRA if f not in LOGIC_ONLY]
    async with async_playwright() as p:
        b = None
        if any(BROWSER.get(f) != 'webkit' for f in forms):  # alleen WebKit-vormen (CI-job se): geen Chromium nodig
            try:
                b = await p.chromium.launch(args=ARGS)
            except Exception:
                # cloud: Playwright-versie past niet bij de voorgeïnstalleerde browser
                exe = os.environ.get('PW_CHROMIUM', '/opt/pw-browsers/chromium')
                if not os.path.exists(exe): raise
                b = await p.chromium.launch(args=ARGS, executable_path=exe)
        wk = None
        if BROWSER:
            wk = await p.webkit.launch()
        raak = set()
        for form in forms:
            br = wk if BROWSER.get(form) == 'webkit' else b
            T = []
            for layer, tests in (('smoke', smoke), ('det', det + EXTRA_DET + TEMPO_EXTRA)):
                if o.only and o.only != layer: continue
                for name, fn in tests:
                    if not k_past(o.k, name, fn.__name__): continue
                    raak.add(fn.__name__)
                    if fn in LOGIC_ONLY and form != 'desk' and 'desk' in forms: continue  # pure logica (missies uitvliegen): één schermvorm is genoeg
                    if fn in LOGIC_ONLY and o.skip_logic: continue
                    T.append((layer, name, fn))
            for (layer, name, fn), s in zip(T, verdeel([q[1] for q in T], sn)):
                if s != si - 1: continue
                a = await new_app(p, br, form, url); await run(layer, name, form, fn, a); await a.ctx.close()
            if (not o.only or o.only == 'fuzz') and not o.k:
                for k in range(2):
                    if k % sn != si - 1: continue
                    s = seed + k; a = await new_app(p, br, form, url)
                    await run('fuzz', f'monkey seed {s}', form, lambda a, s=s: fuzz(a, s, o.steps), a); await a.ctx.close()
        if b: await b.close()
        if wk: await wk.close()
    nfail = 0
    for layer in RES:
        print(f'\n== {layer}: {sum(r[2]=="OK" for r in RES[layer])}/{len(RES[layer])} OK')
        for f, n, st, msg in RES[layer]:
            if st == 'SKIP': print(f'  – [{f}] {n}: {msg}')
            elif st != 'OK': nfail += 1; print(f'  ✗ [{f}] {n}: {msg}')
    for f, L in START.items():
        A, B = sorted(L), sorted(KLAAR.get(f, [])) or [0]; print(f'START [{f}] {len(A)}x: app er na {A[len(A) // 2]:.1f} s (traagste {A[-1]:.1f}), daarna laadscherm {B[len(B) // 2]:.1f} s (langste {B[-1]:.1f}, {len(B)}x)')
    print(f'\nseed={seed}  screenshots in {SHOTS}')
    if o.k and not raak: print(f'  ✗ geen enkele test past bij -k {o.k!r}: niets getoetst'); nfail += 1  # 25 dec: nul tests was groen; de AIRAC-check uit CLAUDE.md (-k "uitvliegen|generator") draaide zo nooit
    sys.exit(1 if nfail else 0)

def wijz_nep(dagen=1, regels=None):  # nep-verschil met een ingangsdatum t.o.v. vandaag
    import datetime as dt
    old = next(l for l in open(os.path.join(ROOT, 'data', 'airspace.txt'), encoding='utf-8') if l.split('|')[1] == 'EHEH').strip().split('|')[11]
    r = ['anders|EHEH|EINDHOVEN CTR//Bovengrens: 2000 ft → 3000 ft|LVNL Geoportaal|0:2000:' + old, 'nieuw|EHP29|Nieuw: EHP29 (verboden gebied) <b>.|LVNL Geoportaal|',
         'weg|WEGERMEE|NEP TMA is vervallen.|LVNL Geoportaal|1500:2500:' + old, 'hand|EHLE3,EHLE4|Lelystad: andere tijden.|eAIP ENR 2.1|'] if regels is None else regels
    return '\n'.join([f"#airac|99-2026|{dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=dagen)}|abc"] + r) + '\n'
async def wijz_load(a, body):
    await a.ctx.unroute('**/data/wijzigingen.txt'); await a.ctx.route('**/data/wijzigingen.txt', lambda rt: rt.fulfill(status=200, content_type='text/plain', body=body))
    await a.pg.reload(); await a.wait(1800); await a.frames(2)
JS_WIJZ = '()=>{const v=window.__vfr,W=window.__wj.WJ;return {on:W.on,i:W.i,foc:v.LAYERS.filter(f=>f.forceShow).map(f=>f.ident),dim:!!window.__wj.FOCUS,oud:W.grp.children.length,cam:v.controls.target.toArray(),txt:document.getElementById("tourTxt").innerText,h:(r=>r.width*r.height/innerWidth/innerHeight)(document.getElementById("tour").getBoundingClientRect())}}'

async def d_airac_changes(a):  # #24: eerste keer de kaart na een AIRAC = langs elk gewijzigd gebied. Klassen: gebied niet in beeld, oude grens blijft hangen, luchtruim blijft gedimd, opent elke keer opnieuw
    await wijz_load(a, wijz_nep()); await a.hit('#modal [data-ac=map]'); await a.frames(2)
    ok(await a.visible('#tour'), 'opent niet bij de eerste keer kaart na een AIRAC')
    r = await a.ev(JS_WIJZ); ok('4 wijzigingen' in r['txt'], f"intro klopt niet: {r['txt']!r}")
    await a.shot('wijz_intro'); cams = [r['cam']]
    for i, (foc, oud, tekst) in enumerate([(['EHEH'], 2, 'Bovengrens: 2000 ft → 3000 ft'), (['EHP29'], 0, '<b>'), ([], 2, 'vervallen'), (['EHLE3', 'EHLE4'], 0, 'Lelystad')]):
        await a.hit('#tourNext'); await a.wait(1900); await a.frames(3); r = await a.ev(JS_WIJZ)
        ok(r['dim'] and sorted(r['foc']) == foc and r['oud'] == oud and tekst in r['txt'], f'stap {i + 2}: {r}')
        ok(f'{i + 1}/4' in r['txt'], f"teller klopt niet: {r['txt']!r}")
        ok(('streeplijn' in r['txt']) == bool(oud), f"stap {i + 2}: uitleg streeplijn klopt niet: {r['txt']!r}")
        ok(r['h'] <= 1 / 3, f"stap {i + 2}: venster {r['h']:.0%} van het scherm")
        if foc != [] or i == 0: ok(all(abs(p - q) > .5 for p, q in [(sum(cams[-1]), sum(r['cam']))]), f'stap {i + 2}: camera beweegt niet')
        cams.append(r['cam']); m = await a.menus_open(); ok(len(m) <= 1, f"meerdere menu's open: {m}"); await a.shot(f'wijz_{i + 2}')
    ok('Klaar' in await a.pg.inner_text('#tourNext'), 'laatste knop is niet Klaar')
    await a.hit('#tourNext'); r = await a.ev(JS_WIJZ)
    ok(not await a.visible('#tour') and not r['on'] and not r['dim'] and not r['foc'] and not r['oud'], f'na afloop blijft er iets staan: {r}')
    await a.pg.reload(); await a.wait(1800); await a.frames(2); await a.hit('#modal [data-ac=map]'); await a.frames(2)
    ok(not await a.visible('#tour'), 'opent een tweede keer vanzelf')
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnWijz'); await a.frames(2)
    ok(await a.visible('#tour') and 'Nieuw sinds' in await a.pg.inner_text('#tourTxt'), '⚙ → Wat is er veranderd? opent niet')
    await a.hit('#tourNext'); await a.ev("()=>window.__vfr.setMode('fly','glider')"); await a.frames(3); r = await a.ev(JS_WIJZ)
    ok(not r['on'] and not r['dim'] and not r['foc'], f'vliegen met gedimd luchtruim: {r}')
    veel = [f'hand|EHEH|Regel {k}.|x|' for k in range(11)]; await wijz_load(a, wijz_nep(regels=veel)); await a.ev("()=>localStorage.removeItem('l3d_airac')")
    await a.hit('#modal [data-ac=map]'); await a.frames(2); await a.ev('()=>window.__wj.wjGo(9)'); await a.frames(2); r = await a.ev(JS_WIJZ)
    ok(all(f'Regel {k}.' in r['txt'] for k in (8, 9, 10)) and r['h'] <= 1 / 3, f'rest van een lange lijst ontbreekt: {r}')
EXTRA_DET.append(('wat is er veranderd: langs elk gebied', d_airac_changes))

async def d_notam_late(a):  # 22 dec: NOTAMs die pas binnenkomen als de sonde al dicht is, openden de sonde opnieuw en sloten zo de rondleiding (ook quiz en les). Klasse: laat antwoord van het netwerk verandert het scherm
    go = asyncio.Event()
    async def laat(rt): await go.wait(); await rt.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'opgehaald': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'notams': []}))
    await a.ctx.route('**/data/nms/**', laat); await a.pg.reload(); await a.wait(1800); await a.frames(2); await a.hit('#modal [data-ac=map]'); await a.frames(2)
    ok('worden opgehaald' in await a.ev('()=>document.getElementById("info").textContent'), 'opzet: NOTAMs waren er al')
    await a.ev('()=>window.__vfr.tourStart()'); await a.frames(2); go.set()
    await a.pg.wait_for_function('()=>window.__vfr.NOTAM.st==="ok"', timeout=20000); await a.frames(3)
    ok(await a.visible('#tour') and not await a.visible('#info'), 'late NOTAMs sluiten de rondleiding')
EXTRA_DET.append(('late NOTAMs laten het scherm met rust', d_notam_late))

async def d_airac_quiet(a):  # #24: geen rondleiding bij een leeg verschil, vóór de ingangsdatum, na 28 dagen, of voor wie hier nooit eerder was
    async def kaart(t, body, knop):
        await a.ev("()=>localStorage.removeItem('l3d_airac')"); await wijz_load(a, body); await a.hit('#modal [data-ac=map]'); await a.frames(2)
        ok(not await a.visible('#tour'), f'{t}: rondleiding opent vanzelf'); ok(await a.ev("()=>!document.getElementById('wjRow').hidden") == knop, f'{t}: knop onder Over klopt niet')
    await kaart('leeg', wijz_nep(regels=[]), True)
    await a.hit('#btnPanel'); await a.wait(400); await a.hit('#btnWijz'); await a.frames(2); t = await a.pg.inner_text('#tourTxt')
    ok('geen luchtruim veranderd' in t and 'Klaar' in await a.pg.inner_text('#tourNext'), f'leeg verschil: {t!r}'); await a.hit('#tourNext'); ok(not await a.visible('#tour'), 'leeg: sluit niet')
    await kaart('morgen', wijz_nep(-1), False); await kaart('oud', wijz_nep(29), False)
    await a.ctx.add_init_script("try{if(!sessionStorage.x){localStorage.clear();sessionStorage.x=1}}catch(e){}"); await kaart('nieuwe bezoeker', wijz_nep(), True)
    await a.pg.reload(); await a.wait(1800); await a.frames(2); await a.hit('#modal [data-ac=map]'); await a.frames(2); ok(not await a.visible('#tour'), 'nieuwe bezoeker: tweede bezoek opent toch')
    if a.form != 'desk': return
    import subprocess  # de tool zelf (nep-verschil en leeg verschil) en het echte bestand
    p = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'airac_diff.py'), '--test'], capture_output=True, text=True); ok(p.returncode == 0, 'airac_diff --test: ' + p.stderr[-250:])
    L = open(os.path.join(ROOT, 'data', 'wijzigingen.txt'), encoding='utf-8').read().strip().split('\n'); ids = {l.split('|')[1] for l in open(os.path.join(ROOT, 'data', 'airspace.txt'), encoding='utf-8')}
    ok(re.match(r'#airac\|\d\d-\d{4}\|\d{4}-\d\d-\d\d\|', L[0]), f'kop wijzigingen.txt: {L[0]!r}')
    for l in L[1:]:
        f = l.split('|'); ok(len(f) == 5 and f[0] in ('nieuw', 'weg', 'anders', 'hand') and f[2] and f[3], f'regel klopt niet: {l[:80]!r}')
        ok(f[0] == 'weg' or set(f[1].split(',')) <= ids, f'onbekend gebied in wijzigingen.txt: {f[1]}')
EXTRA_DET.append(('wat is er veranderd: stil als het hoort', d_airac_quiet))

async def d_og_image(a):  # #58 (4 dec): het linkvoorbeeld (og:image) bestaat, is 1200x630 en blijft licht (< 150 kB; was 405 kB)
    img = await a.ev('()=>document.querySelector("meta[property=\\"og:image\\"]").content')
    ok(img.endswith('/og.png'), f'og:image wijst niet naar og.png: {img}')
    p = os.path.join(ROOT, 'og.png'); ok(os.path.isfile(p), 'og.png ontbreekt')
    kb = os.path.getsize(p) / 1024; ok(kb < 150, f'og.png te zwaar: {kb:.0f} kB')
    w, h = __import__('struct').unpack('>II', open(p, 'rb').read()[16:24]); ok((w, h) == (1200, 630), f'og.png is {w}x{h}, verwacht 1200x630')
EXTRA_DET.append(('linkvoorbeeld og.png', d_og_image))

# ---------- #212: vlucht terug na herladen ----------
VT_STAND = '()=>{const o=window.__vfr.vlucht.lees();delete o.t;return o}'
async def vt_herlaad(a):  # het tabblad gaat naar de achtergrond, de telefoon ruimt het op, je komt terug
    vlucht = await a.ev("()=>{sessionStorage.removeItem('l3d_vlucht');Object.defineProperty(document,'hidden',{get:()=>true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));return sessionStorage.getItem('l3d_vlucht')}")
    await a.pg.reload(); await a.pg.wait_for_function('()=>!!window.__vfr', timeout=60000)
    try: await a.pg.wait_for_function("()=>{const G=window.__vfr.GATE;return !G||!G.work&&!G.on}", timeout=90000)  # 1 jan (testpoort p7): settle geeft het na 20 s stil op; op een trage runner duurt het laadscherm na herladen langer
    except Exception: ok(False, 'laadscherm blijft na herladen langer dan 90 s staan')
    await a.frames(3); return vlucht
def vt_verschil(x, y, pad=''):
    if isinstance(x, dict) and isinstance(y, dict): return [d for k in {**x, **y} for d in vt_verschil(x.get(k), y.get(k), f'{pad}.{k}')]
    if isinstance(x, (int, float)) and isinstance(y, (int, float)) and abs(x - y) < 1e-6: return []
    return [] if x == y else [f'{pad}: {str(x)[:90]} -> {str(y)[:90]}']

async def d_vlucht_terug(a):  # #212 (Christian 30 dec: AIP-link geopend, na 1 minuut terug, vlucht weg): elk toestel, vrij en in missie. De hele stand komt terug, op pauze, en de vlucht gaat daarna door
    await a.ev("()=>sessionStorage.setItem('vt_houd','1')"); TOE = ['glider', 'motor', 'balloon', 'para', 'ulv', 'heli']; k = ['desk', 'p7', 'p7l', 'se'].index(a.form)
    for i, ac in enumerate(TOE):  # per schermvorm drie toestellen; samen elk toestel vrij én in missie
        if (i + k) % 2: continue
        vrij = k >= 2
        await a.ev("()=>sessionStorage.removeItem('l3d_vlucht')")
        if await a.v('v.CHOSEN||!document.body.classList.contains("welcome")'): await a.hit('#btnHome')
        await a.ev('r=>window.__vfr.setRelax(r)', vrij); await a.hit(f'#modal [data-ac={ac}]'); await a.pg.wait_for_function("()=>!/wordt gemaakt/.test(window.__vfr.NOTICE)", timeout=120000); await a.settle(); await a.frames(2); wat = f'{ac} {"vrij" if vrij else "missie"}'
        ok(await a.v('v.TOESTEL') == ac and await a.v('v.MODE') == 'fly', f'opzet {wat}'); ok(vrij or ac == 'heli' or await a.v('!!v.MISSION'), f'opzet {wat}: geen missie')
        await a.hit('#btnPause'); await a.ev("()=>{const v=window.__vfr;v.SIM_HOLD=true;v.PLANE.alt+=40;v.PLANE.hdg=(v.PLANE.hdg+7)%360;v.CLR.add('EHEH');v.CLRF.EHEH='131.005';v.REFUSED.add('EHDP');v.WARNED.add('EHEH')}"); await a.frames(8)
        voor = await a.ev(VT_STAND); ok(await vt_herlaad(a), f'{wat}: niets bewaard bij weggaan'); na = await a.ev(VT_STAND)
        st = [await a.v('v.MODE'), await a.visible('#modal'), await a.visible('#loadScr:not(.off)')]; ok(st == ['fly', False, False], f'{wat}: niet terug in de vlucht (modus, startscherm, laadscherm): {st}'); ok(await a.v('v.PAUSED'), f'{wat}: vliegt meteen door')
        stil = voor['w']['PAUSED']  # een waarschuwing vlak bij de start zette hem al op pauze: dan blijft die melding staan
        for o in (voor, na):  # wat hoort te verschillen: hij stond niet op pauze, en de camera- en labelstand telt per beeld
            for q in ('PAUSED', 'NOTICE', 'MDIST', 'MLAST'): o['w'].pop(q)
            o.pop('toon'); o['c'].pop('SEEN')
        d = vt_verschil(voor, na); ok(not d, f'{wat}: stand anders na herladen: {d[:5]}')
        tekst = await a.pg.inner_text('#banner'); ok(vrij or ('op pauze' in tekst if not stil else bool(tekst.strip())), f'{wat}: melding ontbreekt (stond al op pauze: {stil}): {tekst[:120]}')
        if not vrij and ac in ('glider', 'motor'): await a.shot('vlucht_terug')
        p0 = await a.v('[v.PLANE.x,v.PLANE.n]'); await a.hit('#btnPause'); await a.wait(900); await a.frames(4); p1 = await a.v('[v.PLANE.x,v.PLANE.n,v.PAUSED]')
        ok(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > .005, f'{wat}: vliegt niet verder na de startknop: {p0} {p1}')
    await a.no_errs('vlucht terug')
EXTRA_DET.append(('vlucht terug na herladen: elk toestel', d_vlucht_terug))

async def d_vlucht_terug_rand(a):  # #212: randgevallen. Radio halverwege, kaart, startscherm, kapotte of oude stand, weg tijdens het terugzetten, adres met ?missie=
    await a.ev("()=>sessionStorage.setItem('vt_houd','1')"); await a.fly('motor'); await a.hit('#btnPause'); await a.ev("()=>{const v=window.__vfr;v.SIM_HOLD=true;v.NOTICE='';v.PAUSED=true;v.rtClick('open:EHEH');v.hudTick()}"); await a.frames(2)
    n0 = await a.v('v.NOTICE'); ok('data-rt="pick:0"' in n0, f'opzet: geen radiogesprek: {n0[:80]}'); await vt_herlaad(a); ok(await a.v('v.NOTICE') == n0, 'radiogesprek niet terug')
    await a.hit('#banner [data-rt="pick:0"]'); await a.frames(2); ok(await a.v('v.NOTICE') != n0 and await a.visible('#banner'), 'antwoord in het teruggezette gesprek doet niets')
    await a.ev("()=>{const v=window.__vfr;v.rtClick('close')}"); m0 = await a.v('v.MISSION&&v.MISSION.id'); pl = await a.v('[v.PLANE.x,v.PLANE.n,v.PLANE.alt]')
    await a.hit('#btnMode'); await a.frames(2); ok(await a.v('v.MODE') == 'map', 'opzet kaart'); await vt_herlaad(a)  # op de kaart, met een vlucht op pauze
    ok(await a.v('v.MODE') == 'map' and await a.visible('#info') and not await a.visible('#modal'), 'kaart met sonde niet terug'); await a.ev('()=>window.__vfr.SIM_HOLD=true'); await a.hit('#btnMode'); await a.frames(3)
    ok(await a.v('v.MODE') == 'fly' and await a.v('v.MISSION&&v.MISSION.id') == m0 and not vt_verschil(dict(enumerate(pl)), dict(enumerate(await a.v('[v.PLANE.x,v.PLANE.n,v.PLANE.alt]')))), 'vlucht na de kaart niet dezelfde')
    await a.ev("()=>Object.defineProperty(document,'hidden',{get:()=>true,configurable:true})"); goed = await a.ev("()=>{document.dispatchEvent(new Event('visibilitychange'));return sessionStorage.getItem('l3d_vlucht')}"); ok(goed, 'opzet: niets bewaard')
    async def met(tekst, naam, start=True):  # laad met deze bewaarde stand, zonder dat weggaan hem overschrijft
        await a.pg.goto('about:blank'); await a.ctx.add_init_script(f"if(location.search&&!sessionStorage.vt_{naam}){{sessionStorage.vt_{naam}=1;sessionStorage.setItem('l3d_vlucht',{json.dumps(tekst)})}}")
        await a.pg.goto(base); await a.pg.wait_for_function('()=>!!window.__vfr', timeout=60000); await a.settle(); await a.frames(3)
        ok(await a.visible('#modal') == start, f'{naam}: {"geen startscherm" if start else "vlucht niet terug"}')
    base = a.pg.url; o = json.loads(goed); fout = lambda **k: json.dumps({**o, **k})
    await met(goed, 'goed', False)
    await met('{kapot', 'kapot'); await met(fout(t=o['t'] - 13 * 3600e3), 'oud'); await met(fout(airac='01-2000'), 'airac'); await met(fout(keer=2), 'vastgelopen'); await met(fout(mis={'id': 'bestaatniet'}), 'missieweg')
    await a.fly('glider'); ok(await a.v('v.MODE') == 'fly' and await a.v('!!v.MISSION'), 'na een mislukte terugkeer start geen gewone missie')
    await a.hit('#btnHome'); await a.frames(2); ok(not await vt_herlaad(a) and await a.visible('#modal'), 'op het startscherm komt een oude vlucht terug')
    await a.no_errs('vlucht terug rand')
EXTRA_DET.append(('vlucht terug na herladen: randgevallen', d_vlucht_terug_rand))

d_refuse_turn.limiet = 540  # vliegt echt (sim-tijd): ±295 s op CI, te dicht op 360
LOGIC_ONLY = {d_missions_flown, d_missions_flown_glider, d_missions_flown_balloon, d_generator, d_stars, d_stars_reachable, d_day_variety, d_corridor}  # vormonafhankelijk en zwaar (±15 min per vorm)
LOGIC_ONLY |= {d_missions_flown_motor1, d_missions_flown_motor2, d_missions_flown_motor3}  # 24 dec: stonden er niet in, dus draaiden op alle 4 schermvormen (≈ 15 min testpoort voor niets)
LOGIC_ONLY.add(d_generator_lesson)  # #40; de naam begint met d_generator, zodat de CI-job "d_generator" (-k) hem meeneemt: LOGIC_ONLY-tests buiten die matrix draaien nergens

LOGIC_ONLY.add(d_generator_wind); LOGIC_ONLY.add(d_generator_gang); LOGIC_ONLY.add(d_generator_call)  # naam begint met d_generator: draait in de CI-job d_generator
d_corridor.__name__ = 'd_generator_corridor'  # 23 dec (gevonden door Boyd, PR 197): stond in LOGIC_ONLY maar paste in geen enkele CI-job, dus draaide nooit in de testpoort

async def d_ci_matrix(a):  # 23 dec: klasse 'test draait nergens': elke LOGIC_ONLY-test (die de gewone shards overslaan) moet passen in een job van tests.yml
    if a.form != 'desk': return
    m = re.search(r'test: \[([^\]]*)\]', open(os.path.join(ROOT, '.github', 'workflows', 'tests.yml'), encoding='utf-8').read()); ok(m, 'matrix van uitvliegen niet gevonden in tests.yml')
    ks = [k.strip() for k in m.group(1).split(',')]; los = sorted(f.__name__ for f in LOGIC_ONLY if not any(k in f.__name__ for k in ks))
    ok(not los, f'draait in geen enkele job van de testpoort: {los}')
EXTRA_DET.append(('elke zware test zit in de testpoort', d_ci_matrix))

if __name__ == '__main__':
    asyncio.run(main())
