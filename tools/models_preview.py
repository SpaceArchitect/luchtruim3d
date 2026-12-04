"""#28 Toestelmodellen: vergelijkingsplaten (huidig + A/B/C) van tools/models_preview.html.

Gebruik:  python tools/models_preview.py [uitvoermap]   (standaard /tmp/toestelmodellen)
Vereist:  playwright (python) en three@0.160.0 in $THREE_DIR (zoals tools/e2e.py). Poort: $E2E_PORT (standaard 8775).
Schrijft per toestel toestelmodellen-<ac>.png (deviceScaleFactor 2) en stats.json (driehoeken, draw calls, lijnen).
"""
import asyncio, json, os, sys, tempfile, threading, http.server, functools
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THREE = os.environ.get('THREE_DIR') or os.path.join(ROOT, '.devenv', 'node_modules', 'three')
PORT = int(os.environ.get('E2E_PORT', '8775'))
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

def serve():
    d = tempfile.mkdtemp()
    html = open(os.path.join(ROOT, 'tools', 'models_preview.html'), encoding='utf-8').read()
    open(os.path.join(d, 'p.html'), 'w', encoding='utf-8').write(html.replace('https://cdn.jsdelivr.net/npm/three@0.160.0/', '/three/'))
    os.symlink(THREE, os.path.join(d, 'three'))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path.startswith('/favicon'): self.send_response(204); self.end_headers(); return
            super().do_GET()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Q, directory=d))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{PORT}/p.html'

async def main(out):
    os.makedirs(out, exist_ok=True)
    url = serve(); stats = {}
    async with async_playwright() as p:
        try: b = await p.chromium.launch(args=ARGS)
        except Exception:  # cloud: Playwright-versie past niet bij de voorgeïnstalleerde browser (zoals e2e.py)
            b = await p.chromium.launch(args=ARGS, executable_path=os.environ.get('PW_CHROMIUM', '/opt/pw-browsers/chromium'))
        pg = await b.new_page(viewport={'width': 1600, 'height': 52 + 44 + 900}, device_scale_factor=2)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        for ac in ('glider', 'motor', 'balloon'):
            await pg.goto(f'{url}?ac={ac}')
            await pg.wait_for_function('window.__ready', timeout=60000)
            stats[ac] = await pg.evaluate('window.__stats')
            await pg.screenshot(path=os.path.join(out, f'toestelmodellen-{ac}.png'), full_page=True)
            print(ac, json.dumps(stats[ac]['variants'], ensure_ascii=False))
        await b.close()
    json.dump(stats, open(os.path.join(out, 'stats.json'), 'w'), indent=1, ensure_ascii=False)
    if errs: print('FOUTEN:', *errs, sep='\n  '); sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/toestelmodellen'))
