"""Draws the game's own display typeface from strokes and writes it as a TrueType file. Usage: afterglow_font.py out.ttf"""
import struct, sys, math
H, T, W, SK = 700, 132, 560, .20     # cap height, stroke, width, slant
R = 118                              # corner radius along the stroke's middle
O, L = True, False
BOX = [(0,0),(1,0),(1,1),(0,1)]
G = {
 '0': [(O,BOX)], '1': [(L,[(.12,1),(.62,1,30),(.62,0)])], '2': [(L,[(0,1),(1,1),(1,.52),(0,.52),(0,0),(1,0)])],
 '3': [(L,[(0,1),(1,1),(1,0),(0,0)]),(L,[(.3,.52),(1,.52)])], '4': [(L,[(0,1),(0,.36,60),(1,.36)]),(L,[(1,1),(1,0)])],
 '5': [(L,[(1,1),(0,1,40),(0,.56,40),(1,.56),(1,0),(0,0)])], '6': [(L,[(1,1),(0,1),(0,0),(1,0),(1,.56),(0,.56)])],
 '7': [(L,[(0,1),(1,1,60),(1,.80,60),(.38,0)])], '8': [(O,BOX),(L,[(0,.52),(1,.52)])], '9': [(L,[(0,0),(1,0),(1,1),(0,1),(0,.44),(1,.44)])],
 'A': [(L,[(0,0),(0,1),(1,1),(1,0)]),(L,[(0,.38),(1,.38)])], 'B': [(O,[(0,0,10),(1,0),(1,1),(0,1,10)]),(L,[(0,.52),(1,.52)])],
 'C': [(L,[(1,1),(0,1),(0,0),(1,0)])], 'D': [(O,[(0,0,10),(1,0,190),(1,1,190),(0,1,10)])], 'E': [(L,[(1,1),(0,1,50),(0,0,50),(1,0)]),(L,[(0,.52),(.85,.52)])],
 'F': [(L,[(1,1),(0,1,50),(0,0)]),(L,[(0,.46),(.85,.46)])], 'G': [(L,[(1,1),(0,1),(0,0),(1,0),(1,.48,40),(.55,.48)])], 'H': [(L,[(0,1),(0,0)]),(L,[(1,1),(1,0)]),(L,[(0,.52),(1,.52)])],
 'I': [(L,[(0,1),(0,0)])], 'J': [(L,[(1,1),(1,0),(0,0),(0,.28)])], 'K': [(L,[(0,1),(0,0)]),(L,[(1,1),(.16,.52,0),(1,0)])], 'L': [(L,[(0,1),(0,0,50),(1,0)])],
 'M': [(L,[(0,0),(0,1),(1,1),(1,0)]),(L,[(.5,1),(.5,.30)])], 'N': [(L,[(0,0),(0,1,30),(1,1),(1,0)])], 'O': [(O,BOX)], 'P': [(L,[(0,0),(0,1,30),(1,1),(1,.40),(0,.40)])],
 'Q': [(O,BOX),(L,[(.62,.30),(1.02,-.06)])], 'R': [(L,[(0,0),(0,1,30),(1,1),(1,.44),(0,.44)]),(L,[(.45,.44),(.98,.0)])], 'S': [(L,[(1,1),(0,1),(0,.52),(1,.52),(1,0),(0,0)])],
 'T': [(L,[(-.04,1),(1.04,1)]),(L,[(.5,1),(.5,0)])], 'U': [(L,[(0,1),(0,0),(1,0),(1,1)])], 'V': [(L,[(0,1),(.5,.02,0),(1,1)])], 'W': [(L,[(0,1),(0,0),(1,0),(1,1)]),(L,[(.5,.70),(.5,0)])],
 'X': [(L,[(0,1),(1,0)]),(L,[(1,1),(0,0)])], 'Y': [(L,[(0,1),(0,.46),(1,.46),(1,1)]),(L,[(.5,.46),(.5,0)])], 'Z': [(L,[(0,1),(1,1,0),(0,0,0),(1,0)])],
 '×': [(L,[(.08,.66),(.92,.0)]),(L,[(.92,.66),(.08,.0)])], '+': [(L,[(.02,.46),(.98,.46)]),(L,[(.5,.85),(.5,.07)])], '-': [(L,[(.1,.44),(.9,.44)])],
 '.': [(L,[(0,0),(0,.0)])], ',': [(L,[(.0,.04),(-.30,-.16)])], '/': [(L,[(0,-.05),(1,1.05)])], ':': [(L,[(0,.1),(0,.1)]),(L,[(0,.72),(0,.72)])], "'": [(L,[(0,1),(0,.82)])], '!': [(L,[(0,1),(0,.42)]),(L,[(0,0),(0,0)])],
}
WID = {'1': .72, 'I': 0, 'M': 1.42, 'W': 1.42, '.': 0, ',': 0, ':': 0, "'": 0, '!': 0, '×': .86, '+': .9, '-': .7, '/': .7, 'V': 1.1, 'X': 1.05, 'T': 1.02, 'J': .92, 'L': .9, 'E': .94, 'F': .92}
def soft(pts, closed):
    """Rounds the corners of a path into short segments."""
    out, n = [], len(pts)
    for i, (x, y, r) in enumerate(pts):
        if not closed and i in (0, n - 1) or r <= 0: out.append((x, y)); continue
        (ax, ay, _), (bx, by, _) = pts[i - 1], pts[(i + 1) % n]
        la, lb = math.hypot(ax - x, ay - y), math.hypot(bx - x, by - y); r = min(r, la * .5, lb * .5)
        a, b = (x + (ax - x) / la * r, y + (ay - y) / la * r), (x + (bx - x) / lb * r, y + (by - y) / lb * r)
        for k in range(8):
            t = k / 7; out.append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * x + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * y + t * t * b[1]))
    return out
def offset(p, d, closed):
    out, n = [], len(p)
    for i in range(n):
        q = []
        for j in (i - 1, i):
            a, b = j, j + 1
            if closed: a, b = a % n, b % n
            elif a < 0 or b >= n: continue
            dx, dy = p[b][0] - p[a][0], p[b][1] - p[a][1]; l = math.hypot(dx, dy) or 1; q.append((-dy / l, dx / l))
        nx, ny = sum(v[0] for v in q), sum(v[1] for v in q); l = math.hypot(nx, ny) or 1; nx, ny = nx / l, ny / l
        c = max(nx * q[0][0] + ny * q[0][1], .45); out.append((p[i][0] + nx * d / c, p[i][1] + ny * d / c))
    return out
area = lambda p: sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2
def way(p, cw): return p if (area(p) < 0) == cw else p[::-1]
def glyph(ch):
    w = W * WID.get(ch, 1.0) - (T if WID.get(ch, 1.0) else 0); cs = []
    for closed, pts in G[ch]:
        P = [(a[0] * w, a[1] * (H - T), a[2] if len(a) > 2 else R) for a in pts]
        p = soft(P, closed)
        if closed: a, b = offset(p, T / 2, True), offset(p, -T / 2, True); a, b = (a, b) if abs(area(a)) > abs(area(b)) else (b, a); cs += [way(a, True), way(b, False)]
        else:
            q = []
            for i, (x, y) in enumerate(p):
                if i in (0, len(p) - 1):  # square ends reach the edge of the letter
                    o = p[1] if i == 0 else p[-2]; dx, dy = x - o[0], y - o[1]; l = math.hypot(dx, dy); 
                    if l < 1: dx, dy, l = 0, (-1 if i == 0 else 1), 1
                    x += dx / l * T / 2; y += dy / l * T / 2
                q.append((x, y))
            cs.append(way(offset(q, T / 2, False) + offset(q, -T / 2, False)[::-1], True))
    side = 40
    cs = [[(round(x + T / 2 + side + (y + T / 2) * SK), round(y + T / 2)) for x, y in c] for c in cs]
    return cs, round(w + T + side * 2 - 8)
def write(path):
    order = ['.notdef', ' '] + list(G); glyf, loca, hmtx, boxes = b'', [0], b'', []; mp = mc = 0
    for g in order:
        cs, adv = glyph(g) if g in G else ([], 330 if g == ' ' else 500)
        if cs:
            xs = [x for c in cs for x, _ in c]; ys = [y for c in cs for _, y in c]; bb = (min(xs), min(ys), max(xs), max(ys)); boxes.append(bb); mp = max(mp, len(xs)); mc = max(mc, len(cs))
            d = struct.pack('>5h', len(cs), *bb); e = -1
            for c in cs: e += len(c); d += struct.pack('>H', e)
            # First flag marks overlapping outlines, so every rasteriser fills them solid.
            d += struct.pack('>H', 0) + b'\x41' + b'\x01' * (len(xs) - 1); X = Y = 0; dx = dy = b''
            for c in cs:
                for x, y in c: dx += struct.pack('>h', x - X); dy += struct.pack('>h', y - Y); X, Y = x, y
            d += dx + dy; d += b'\0' * (-len(d) % 4); glyf += d
        hmtx += struct.pack('>Hh', adv, min((x for c in cs for x, _ in c), default=0)); loca.append(len(glyf))
    n = len(order); bb = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    m = {ord(c): i for i, c in enumerate(order) if len(c) == 1}; m.update({ord(c.lower()): m[ord(c)] for c in G if c.isalpha()}); m[0x2212] = m[ord('-')]; ks = sorted(m)
    sub = b''.join(struct.pack('>3I', k, k, m[k]) for k in ks); s12 = struct.pack('>HHIII', 12, 0, 16 + len(sub), 0, len(ks)) + sub
    segs = [(k, k, (m[k] - k) & 0xffff) for k in ks] + [(0xffff, 0xffff, 1)]; c = len(segs); lg = int(math.log2(c)); s4 = struct.pack('>7H', 4, 16 + 8 * c, 0, c * 2, 2 ** (lg + 1), lg, c * 2 - 2 ** (lg + 1))
    s4 += b''.join(struct.pack('>H', s[1]) for s in segs) + b'\0\0' + b''.join(struct.pack('>H', s[0]) for s in segs) + b''.join(struct.pack('>H', s[2]) for s in segs) + b'\0\0' * c
    cmap = struct.pack('>HHHHIHHI', 0, 2, 3, 1, 20, 3, 10, 20 + len(s4)) + s4 + s12
    names = {1: 'Afterglow Display', 2: 'Regular', 4: 'Afterglow Display', 6: 'AfterglowDisplay-Regular'}; st, rec = b'', b''
    for k, v in names.items(): e = v.encode('utf-16-be'); rec += struct.pack('>6H', 3, 1, 0x409, k, len(e), len(st)); st += e
    tb = {
     'head': struct.pack('>IIIIHHQQ4hHHhhh', 0x10000, 0x10000, 0, 0x5F0F3CF5, 3, 1000, 0, 0, *bb, 0, 8, 2, 1, 0), 'hhea': struct.pack('>I3hH3h8hH', 0x10000, 820, -180, 0, 1000, 0, 0, bb[2], 1, 0, 0, 0, 0, 0, 0, 0, n),
     'maxp': struct.pack('>IH13H', 0x10000, n, mp, mc, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0), 'hmtx': hmtx, 'loca': struct.pack('>%dI' % len(loca), *loca), 'glyf': glyf, 'cmap': cmap,
     'post': struct.pack('>IIhhIIIII', 0x30000, 0, -100, 50, 0, 0, 0, 0, 0), 'name': struct.pack('>3H', 0, len(names), 6 + len(rec)) + rec + st,
     'OS/2': struct.pack('>HhHHH', 4, 550, 700, 5, 0) + struct.pack('>11h', *[0] * 11) + b'\0' * 10 + struct.pack('>4I', 1, 0, 0, 0) + b'AGLW' + struct.pack('>HHHhhhHH', 0x40, min(ks), 0xffff, 820, -180, 0, 850, 220) + struct.pack('>II', 1, 0) + struct.pack('>hhHHH', 500, 700, 0, 32, 1)}
    csum = lambda b: sum(struct.unpack('>%dI' % ((len(b) + 3) // 4), b + b'\0' * (-len(b) % 4))) & 0xffffffff
    k = len(tb); lg = int(math.log2(k)); hd = struct.pack('>I4H', 0x10000, k, 16 * 2 ** lg, lg, 16 * k - 16 * 2 ** lg); off = 12 + 16 * k; body = b''
    for t in sorted(tb): d = tb[t]; hd += t.encode().ljust(4) + struct.pack('>3I', csum(d), off + len(body), len(d)); body += d + b'\0' * (-len(d) % 4)
    f = bytearray(hd + body); i = off + sum(len(tb[t]) + (-len(tb[t]) % 4) for t in sorted(tb) if t < 'head'); struct.pack_into('>I', f, i + 8, (0xB1B0AFBA - csum(bytes(f))) & 0xffffffff); open(path, 'wb').write(f); print(path, len(f), 'bytes', n, 'glyphs')
write(sys.argv[1])
