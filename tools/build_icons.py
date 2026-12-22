#!/usr/bin/env python3
"""App-icoon van luchtruim3d.nl (#37): SVG-bron → icons/*.png + icons/favicon.svg.

  python tools/build_icons.py              # variant A (standaard)
  python tools/build_icons.py --keuze B    # andere variant, zelfde bestandsnamen: verder hoeft er niets om
  python tools/build_icons.py --blad x.png # overzicht van alle varianten op 240/96/48/32/16 px

Idee Christian (OPDRACHT-23nov §J): zweefvliegtuig boven gestapelde, licht transparante luchtruimlagen in Okabe-Ito-kleuren, ook leesbaar op 16 px.
Daarom twee tekeningen: 'groot' (beginscherm) en 'klein' (tabblad: twee lagen, dikker toestel).
"""
import argparse, base64, os
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'icons')
SKY = ('<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b3a6e"/>'
       '<stop offset="1" stop-color="#3f8fcb"/></linearGradient>')
# zweefvliegtuig van boven, neus omhoog, halve spanwijdte = 1
GLIDER = ('M0,-.40 C.05,-.40 .066,-.30 .066,-.17 L.45,-.125 L.97,-.02 Q1.03,0 .97,.022 L.45,.03 L.056,.05 C.05,.2 .035,.36 .03,.47 L.24,.52 '
          'Q.27,.55 .24,.575 L0,.60 L-.24,.575 Q-.27,.55 -.24,.52 L-.03,.47 C-.035,.36 -.05,.2 -.056,.05 L-.45,.03 L-.97,.022 '
          'Q-1.03,0 -.97,-.02 L-.45,-.125 L-.066,-.17 C-.066,-.30 -.05,-.40 0,-.40Z')


def glider(x, y, s, deg, dik=0):
    st = f' stroke="#fff" stroke-width="{dik}" stroke-linejoin="round"' if dik else ''
    return f'<path d="{GLIDER}" transform="translate({x} {y}) rotate({deg}) scale({s})" fill="#fff"{st}/>'


def laag(cy, w, h, t, boven, zij, dekking):  # isometrische plak
    a, b = 256 - w, 256 + w
    return (f'<path d="M{a},{cy} L256,{cy+h} L{b},{cy} V{cy+t} L256,{cy+h+t} L{a},{cy+t}Z" fill="{zij}"/>'
            f'<path d="M{a},{cy} L256,{cy-h} L{b},{cy} L256,{cy+h}Z" fill="{boven}" fill-opacity="{dekking}"/>')


def punt(cy, w, h, t, kleur):  # alleen de voorkant van een plak
    return f'<path d="M{256-w},{cy} L256,{cy+h} L{256+w},{cy} V{cy+t} L256,{cy+h+t} L{256-w},{cy+t}Z" fill="{kleur}"/>'


def a_groot():
    return (laag(414, 104, 52, 24, '#d55e00', '#9c4400', .9) + laag(342, 156, 78, 24, '#e69f00', '#a87400', .9)
            + laag(262, 208, 104, 24, '#8fd0f7', '#5aa9d8', .62) + glider(256, 140, 196, 24))


def a_klein():
    return punt(276, 222, 96, 60, '#8fd0f7') + punt(378, 132, 57, 60, '#e69f00') + glider(256, 170, 224, 24, .09)


def b_groot():
    bars = ''.join(f'<rect x="{256-w}" y="{y}" width="{2*w}" height="58" rx="14" fill="{c}"/>'
                   for y, w, c in ((250, 196, '#56b4e9'), (322, 138, '#e69f00'), (394, 80, '#d55e00')))
    return bars + ('<g transform="translate(256 158) rotate(-9)" fill="#fff"><path d="M-206,-16 Q-100,10 0,12 Q100,10 206,-16 Q100,-10 0,-14 Q-100,-10 -206,-16Z"/>'
                   '<ellipse rx="27" ry="31"/><path d="M-5,-20 V-78 H5 V-20Z"/><rect x="-46" y="-84" width="92" height="12" rx="6"/></g>')


def c_groot():
    return ''.join(f'<circle cx="256" cy="256" r="{r}" fill="{c}" fill-opacity="{o}"/>'
                   for r, c, o in ((214, '#56b4e9', .5), (156, '#e69f00', .75), (96, '#d55e00', .9))) + glider(256, 240, 205, 35)


VARIANT = {'A': (a_groot, a_klein), 'B': (b_groot, b_groot), 'C': (c_groot, c_groot)}


def svg(tekening, rond=112, schaal=1.0):
    """rond=0 → vierkant en dekkend (telefoon snijdt zelf de vorm uit); schaal < 1 → marge voor die vorm."""
    g = f'<g transform="translate(256 256) scale({schaal}) translate(-256 -256)">{tekening}</g>' if schaal != 1 else tekening
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>{SKY}</defs>'
            f'<rect width="512" height="512" rx="{rond}" fill="url(#s)"/>{g}</svg>\n')


def img(s, px):
    return f'<img width="{px}" height="{px}" style="display:block" src="data:image/svg+xml;base64,{base64.b64encode(s.encode()).decode()}">'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keuze', choices=sorted(VARIANT), default='A')
    ap.add_argument('--blad', help='schrijf alleen een overzicht van alle varianten naar dit png-bestand')
    o = ap.parse_args()
    exe = '/opt/pw-browsers/chromium'
    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': exe} if os.path.exists(exe) else {}))
        if o.blad:
            rij = ''.join(f'<div style="display:flex;gap:24px;align-items:center;margin-bottom:20px"><b style="width:24px">{k}</b>'
                          + ''.join(img(svg((gr if px > 48 else kl)()), px) for px in (240, 96, 48, 32, 16)) + '</div>' for k, (gr, kl) in VARIANT.items())
            pg = b.new_page(viewport={'width': 640, 'height': 810}, device_scale_factor=2)
            pg.set_content(f'<body style="margin:0;padding:24px;background:#e9edf1;font:20px sans-serif">{rij}')
            pg.screenshot(path=o.blad); b.close(); return
        groot, klein = VARIANT[o.keuze]
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, 'favicon.svg'), 'w', encoding='utf-8', newline='\n') as f: f.write(svg(klein()))
        pg = b.new_page()
        for naam, px, s in (('favicon-48', 48, svg(klein())), ('icon-192', 192, svg(groot())), ('icon-512', 512, svg(groot())),
                            ('maskable-512', 512, svg(groot(), 0, .74)),        # Android: alles binnen de cirkel van 80%
                            ('apple-touch-icon', 180, svg(groot(), 0, .88))):   # iPhone: vierkant zonder doorzichtige hoeken
            pg.set_viewport_size({'width': px, 'height': px})
            pg.set_content(f'<body style="margin:0;background:transparent">{img(s, px)}')
            pg.screenshot(path=os.path.join(OUT, naam + '.png'), omit_background=True)
        b.close()


if __name__ == '__main__': main()
