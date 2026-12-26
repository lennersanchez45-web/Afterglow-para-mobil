"""Draws the diagrams of docs/primer.md: python3 tools/docs/diagrams.py   (nothing to install; writes docs/primer/*.svg)
Every picture brings its own dark ground, so it reads the same on a light and a dark page."""
import os
from html import escape as E
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../docs/primer/')
INK, DIM, GROUND, CARD, LINE = '#f5effc', '#bfb4d6', '#15121f', '#231e34', '#4a4166'
SUN, ROSE, SKY, LILAC, MINT = '#ff9a55', '#ff5f95', '#4fd4ff', '#a58bff', '#5fe3b0'
FONT = "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif\""
HALO = 'paint-order="stroke" stroke="#0c0a12" stroke-width="7" stroke-linejoin="round"'
WEIGHT, DASH = ' font-weight="600"', ' stroke-dasharray="6 5"'


class Pic:
    def __init__(s, name, w, h, alt):
        s.name, s.w, s.h, s.alt, s.o, s.heads = name, w, h, alt, [], {}

    def add(s, x): s.o.append(x)

    def text(s, x, y, t, size=15, col=INK, bold=False, at='start', extra=''):
        s.add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}" text-anchor="{at}"{WEIGHT if bold else ""} {extra}>{E(t)}</text>')

    def lines(s, x, y, ts, size=15, col=DIM, step=21, at='start'):
        for i, t in enumerate(ts): s.text(x, y + i * step, t, size, col, at=at)

    def box(s, x, y, w, h, title, body=(), col=LILAC, path=None, dash=False, fill=CARD):
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{col}" stroke-width="1.6"{DASH if dash else ""}/>')
        s.text(x + 16, y + 29, title, 18, INK, True)
        s.lines(x + 16, y + 53, body)
        if path: s.text(x + 16, y + h - 14, path, 14, col, extra='style="font-family:ui-monospace,Menlo,Consolas,monospace"')

    def arrow(s, d, col=DIM, dash=False, wide=2):
        k = s.heads.setdefault(col, f'h{len(s.heads)}')
        s.add(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{wide}" marker-end="url(#{k})"{DASH if dash else ""}/>')

    def save(s):
        defs = ''.join(f'<marker id="{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>' for c, k in s.heads.items())
        os.makedirs(OUT, exist_ok=True)
        with open(OUT + s.name + '.svg', 'w') as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" width="{s.w}" height="{s.h}" role="img" aria-label="{E(s.alt)}" {FONT}>\n<title>{E(s.alt)}</title>\n<defs>{defs}'
                    f'<linearGradient id="dusk" x1="0" x2="1"><stop offset="0" stop-color="{SUN}"/><stop offset=".5" stop-color="{ROSE}"/><stop offset="1" stop-color="{LILAC}"/></linearGradient></defs>\n'
                    f'<rect width="{s.w}" height="{s.h}" rx="14" fill="{GROUND}"/>\n' + '\n'.join(s.o) + '\n</svg>\n')


def project():
    p = Pic('map', 1000, 610, 'Map of the project: Blender scripts build model packs, the Rust engine has a core, a renderer and a sound part, and thin shells run it in the browser and in the recorder')
    p.text(40, 38, 'Workshop, used only when a model or sound changes', 15, DIM)
    p.box(40, 54, 240, 104, 'Finished packs', ['Models and textures'], SUN, 'assets')
    p.box(380, 54, 240, 104, 'Blender scripts', ['Cars, city, trees, tunnel'], SUN, 'tools/blender')
    p.box(720, 54, 240, 104, 'Engine measurements', ['Real engines, as numbers'], SUN, 'tools/engines')
    p.arrow('M380 106H286', SUN); p.text(333, 96, 'builds', 14, DIM, at='middle')
    p.add(f'<rect x="20" y="214" width="960" height="172" rx="14" fill="#1b1729" stroke="{LINE}"/>')
    p.text(500, 242, 'The engine, written in Rust', 15, DIM, at='middle')
    p.box(40, 256, 240, 112, 'Renderer', ['Light, shadows, reflections,', 'smoke, lens and film'], ROSE, None)
    p.box(380, 256, 240, 112, 'Core', ['The game itself: driving,', 'road, traffic, score'], ROSE, None, fill='#3a2140')
    p.box(720, 256, 240, 112, 'Sound', ['Engines, tyres, weather,', 'music'], ROSE, None)
    for x, t in ((40, 'crates/render'), (380, 'crates/core'), (720, 'crates/audio')):
        p.text(x + 224, 356, t, 14, ROSE, at='end', extra='style="font-family:ui-monospace,Menlo,Consolas,monospace"')
    p.arrow('M380 312H286', ROSE); p.lines(333, 282, ['state of', 'the world'], 14, DIM, 17, 'middle')
    p.arrow('M620 312H714', ROSE); p.lines(667, 282, ['26 numbers,', 'events'], 14, DIM, 17, 'middle')
    p.arrow('M160 158V250', SUN); p.text(172, 194, 'loaded at start', 14, DIM)
    p.arrow('M840 158V250', SUN); p.text(852, 194, 'fitted once', 14, DIM)
    p.text(40, 584, 'Where it runs', 15, DIM)
    p.box(40, 452, 240, 104, 'Browser game', ['Page, menus, meters'], SKY, 'crates/web + web')
    p.box(380, 452, 240, 104, 'Recorder', ['Films and stills on a Mac'], SKY, 'crates/shot')
    p.box(720, 452, 240, 104, 'iPhone and Mac app', ['Planned, not started'], SKY, None, dash=True)
    p.arrow('M160 386V446', SKY); p.text(172, 422, 'WebAssembly, WebGPU', 14, DIM)
    p.arrow('M500 386V446', SKY); p.text(512, 422, 'Metal', 14, DIM)
    p.arrow('M840 386V446', SKY, True); p.text(852, 422, 'Metal', 14, DIM)
    p.save()


def frame():
    p = Pic('frame', 1000, 440, 'One frame: the page reads the keys, the core drives the world in steps of 1/120 second, the stage moves camera and smoke, the graphics chip draws, the page updates the meters; sound runs on its own thread')
    p.text(24, 38, 'Picture: up to 60 times a second', 15, DIM)
    B = [('1  Keys', ['Which keys', 'are down?'], 'web', SKY), ('2  Drive', ['Car, traffic and', 'score move on in', 'steps of 1/120 s'], 'core', ROSE), ('3  Set the stage', ['Camera, smoke,', 'weather, new land', 'on the horizon'], 'render', ROSE),
         ('4  Draw', ['The graphics chip', 'builds the picture'], 'render', ROSE), ('5  Meters', ['Score, nitro and', 'speed on top'], 'web', SKY)]
    for i, (t, b, m, c) in enumerate(B):
        x = 24 + i * 195; p.box(x, 58, 172, 142, t, b, c, m)
        if i: p.arrow(f'M{x-23} 129H{x-5}', DIM)
    p.arrow('M890 200V228Q890 238 880 238H120Q110 238 110 228V206', DIM); p.text(500, 258, 'next frame', 14, DIM, at='middle')
    p.text(325, 318, 'Sound: on a thread of its own, so a slow picture never makes it stutter', 15, DIM)
    for i in range(10):
        p.add(f'<rect x="{24+i*95.5:.1f}" y="336" width="88" height="54" rx="8" fill="{CARD}" stroke="{MINT}" stroke-width="1.6"/>'); p.text(round(68 + i * 95.5, 1), 369, '128', 16, INK, True, 'middle')
    p.text(24, 418, 'Each block is 128 samples, about 3 thousandths of a second', 15, DIM)
    p.arrow('M305 200V330', MINT); p.text(293, 288, '26 numbers and events', 14, DIM, at='end')
    p.save()


def picture():
    p = Pic('picture', 1000, 420, 'How a picture is built: surroundings, surfaces, smaller helper pictures, lighting, lens and film')
    C = [('Surroundings', SUN, ['Sky and clouds', 'Sun shadows', 'Bounced light', 'Reflections around', 'the car'], 'prepared, reused'),
         ('Surfaces', ROSE, ['For every pixel:', 'own colour', 'direction it faces', 'material', 'movement, distance'], 'no light yet'),
         ('Helpers', LILAC, ['Dark corners', 'Road reflections', 'Light in the air', 'Which lamps reach', 'which spot'], 'half size or smaller'),
         ('Lighting', SKY, ['Sun, sky, lamps', 'Bounced light', 'Reflections', 'Car windows', 'Smoke, rain, fire'], 'real brightness, HDR'),
         ('Lens and film', MINT, ['Steady and sharpen', 'Motion blur', 'Glow, lens flare', 'Exposure', 'Drops, film grain'], 'to the screen')]
    for i, (t, c, b, f) in enumerate(C):
        x = 24 + i * 195
        p.add(f'<rect x="{x}" y="70" width="172" height="250" rx="10" fill="{CARD}" stroke="{c}" stroke-width="1.6"/>')
        p.add(f'<circle cx="{x+86}" cy="70" r="18" fill="{c}"/>'); p.text(x + 86, 76, str(i + 1), 17, GROUND, True, 'middle')
        p.text(x + 86, 122, t, 18, INK, True, 'middle')
        p.lines(x + 86, 158, b, 15, DIM, 25, 'middle')
        p.text(x + 86, 302, f, 14, c, at='middle')
        if i: p.arrow(f'M{x-23} 195H{x-5}', DIM)
    p.arrow('M890 320V356Q890 368 878 368H512Q500 368 500 356V328', DIM, True)
    p.text(695, 392, 'the finished picture helps the next one: steadier edges, reflections', 14, DIM, at='middle')
    p.save()


def road():
    p = Pic('road', 1000, 470, 'The endless road: one seed number decides it; it is planned 7 kilometres ahead, the landscape is built to 2350 metres, detail to 740 metres, grass to 190 metres, and everything 700 metres behind is forgotten')
    p.text(24, 38, 'One number, the seed, decides a run: areas, bends, weather, traffic, obstacles', 15, DIM)
    road_ = 'M-10 176C70 176 110 176 170 168C250 156 262 92 350 96S456 214 556 200S668 84 772 98S900 176 1010 150'
    p.add(f'<path d="{road_}" fill="none" stroke="#0c0a12" stroke-width="44"/><path d="{road_}" fill="none" stroke="url(#dusk)" stroke-width="40" opacity=".32"/><path d="{road_}" fill="none" stroke="{INK}" stroke-width="2" stroke-dasharray="12 12" opacity=".75"/>')
    for x, y, t in ((300, 66, 'Golden Coast'), (520, 246, 'Maple Pass'), (770, 66, 'Neon City'), (930, 206, 'Harbour Bridge')): p.text(x, y, t, 15, INK, True, 'middle')
    p.add(f'<g transform="translate(170 168) rotate(-10)"><rect x="-19" y="-9.5" width="38" height="19" rx="6" fill="{SKY}"/><rect x="-10" y="-7" width="16" height="14" rx="3" fill="{GROUND}"/></g>')
    p.add(f'<path d="M170 184V436" stroke="{SKY}" stroke-width="1.6" stroke-dasharray="4 5"/>')
    for i, (x, t, c) in enumerate(((300, 'Grass, to 190 m', MINT), (452, 'Full detail, to 740 m', SKY), (690, 'Coarse landscape, to 2,350 m', LILAC), (976, 'Road already planned, to 7,000 m', SUN))):
        y = 276 + i * 42
        p.add(f'<rect x="172" y="{y}" width="{x-172}" height="30" rx="6" fill="{c}" opacity=".22"/><path d="M{x} {y}v30" stroke="{c}" stroke-width="3"/>')
        p.text(184 if x > 310 else 178, y + 20, t, 15 if x > 310 else 14, INK)
    p.add(f'<rect x="24" y="276" width="144" height="156" rx="6" fill="{ROSE}" opacity=".16"/>'); p.lines(96, 338, ['Forgotten after', '700 m'], 15, INK, 21, 'middle')
    p.text(976, 456, 'not to scale', 14, DIM, at='end')
    p.save()


def drift():
    p = Pic('drift', 1000, 460, 'A drift from above: the nose points into the bend, the car travels outwards of it, the rear tyres slide, the front wheels steer against the slide')
    way = 'M170 480C170 250 230 60 330 -150'
    p.add(f'<path d="{way}" fill="none" stroke="{LINE}" stroke-width="252"/><path d="{way}" fill="none" stroke="#0c0a12" stroke-width="246"/>')
    # The car stands with its nose up before it is turned; 52 degrees into the bend, while it travels 14 degrees from straight up.
    p.arrow('M232 262L273 96', SKY, wide=4); p.text(284, 92, 'where the car is going', 15, SKY, extra=HALO)
    p.add(f'<path d="M232 262L369 155" stroke="{SUN}" stroke-width="2.5" stroke-dasharray="7 6"/>'); p.text(378, 156, 'where the nose points', 15, SUN, extra=HALO)
    p.add(f'<path d="M262.200 141.800A124 124 0 0 1 329.700 185.700" fill="none" stroke="{INK}" stroke-width="2"/>'); p.text(330, 124, 'drift angle', 15, INK, extra=HALO)
    wheel = lambda x, y, a, c: f'<rect x="{x-6}" y="{y-14}" width="12" height="28" rx="4" fill="{c}" transform="rotate({a} {x} {y})"/>'
    p.add(f'<g transform="translate(232 262) rotate(52)">' + wheel(-27, -42, -38, SKY) + wheel(27, -42, -38, SKY) + wheel(-28, 42, 0, ROSE) + wheel(28, 42, 0, ROSE) +
          f'<path d="M-24 -66Q0 -78 24 -66L27 60Q27 70 18 70H-18Q-27 70 -27 60Z" fill="#5b4fa8" stroke="{INK}" stroke-width="1.5"/><path d="M-18 -22H18L21 34H-21Z" fill="{GROUND}"/></g>')
    p.add(f'<path d="M160 296q-34 14 -44 46M180 330q-30 18 -34 50" fill="none" stroke="{ROSE}" stroke-width="3" opacity=".8"/>')
    p.lines(84, 414, ['Rear tyres past their grip:', 'they slide and smoke'], 15, ROSE)
    p.lines(330, 256, ['Front wheels turned', 'against the slide'], 15, SKY)
    p.add(f'<path d="M326 258L290 240" stroke="{SKY}" stroke-width="1.5"/>')
    K = [('Space, a tap', 'throws the weight forward, the tail steps out', SUN), ('Space, held', 'locks the rear wheels', SUN), ('Left and Right', 'against the slide close it, with it open it', SKY), ('Up', 'power pushes the tail out, lifting tucks it in', ROSE), ('Shift', 'nitro: more push than the tyres can take', LILAC)]
    p.text(590, 52, 'What the keys do to that balance', 18, INK, True)
    for i, (a, b, c) in enumerate(K):
        y = 92 + i * 70; p.add(f'<path d="M592 {y-14}v42" stroke="{c}" stroke-width="4" stroke-linecap="round"/>'); p.text(610, y, a, 17, INK, True); p.text(610, y + 23, b, 15, DIM)
    p.save()


def sound():
    p = Pic('sound', 1000, 440, 'How sound is made: 26 numbers and events feed engine, tyres, nitro, world and music, which pass through the room and a limiter to the speakers')
    p.box(24, 150, 178, 124, 'From the game', ['26 numbers: revs,', 'slide, rain, tunnel …', 'and events'], SKY)
    S = [('Engine', 'every ignition made on its own', SUN), ('Tyres', 'rubber that sticks and slips', SUN), ('Turbo, wind, nitro', 'air and fire', SUN), ('World', 'knocks, traffic, rain, thunder', ROSE), ('Music', 'drum and bass, written as you drive', LILAC)]
    for i, (t, b, c) in enumerate(S):
        y = 24 + i * 80; p.add(f'<rect x="276" y="{y}" width="290" height="66" rx="10" fill="{CARD}" stroke="{c}" stroke-width="1.6"/>'); p.text(292, y + 27, t, 17, INK, True); p.text(292, y + 50, b, 15, DIM)
        p.arrow(f'M202 212C240 212 234 {y+33} 270 {y+33}', DIM)
        if i < 4: p.arrow(f'M566 {y+33}C604 {y+33} 600 153 634 153', DIM)
    p.box(640, 96, 150, 114, 'Place', ['A tunnel rings,', 'open country', 'swallows it'], MINT)
    p.box(840, 176, 136, 114, 'Mix', ['Volumes, and a', 'limiter against', 'clipping'], MINT)
    p.arrow('M790 153C822 153 806 220 834 220', DIM); p.arrow('M566 377H700C790 377 780 250 834 250', DIM)
    p.arrow('M908 290V344', MINT); p.text(908, 368, 'speakers', 16, INK, True, 'middle')
    p.save()


for f in (project, frame, picture, road, drift, sound): f()
