#!/usr/bin/env python3
"""Replace car0 (player default) in assets/cars.agp with the Naftal tanker truck GLB.
Runs in GitHub Actions during build_web.sh. Vertex format from tools/blender/assets.py:
pos f32x3 | normal snorm8x3+AO | colour unorm8x4 sqrt-linear | rough,metal,emissive,matid | uv f32x2
Game axes: x forward, y up, z right. Truck credit: Belmihoub CC-BY-4.0 (see CREDITS.md)."""
import struct, json, math, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
GLB = os.path.join(ROOT, 'assets-src', 'camion-naftal.glb')
AGP = os.path.join(ROOT, 'assets', 'cars.agp')

d = open(GLB, 'rb').read()
ln = struct.unpack('<I', d[12:16])[0]
g = json.loads(d[20:20+ln])
off = 20 + ln
blen = struct.unpack('<I', d[off:off+4])[0]
bin_ = d[off+8:off+8+blen]

def acc(i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    n = a['count']; t = a['type']; ct = a['componentType']
    comp = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[t]
    fmt = {5126:'f',5123:'H',5125:'I',5121:'B'}[ct]
    sz = struct.calcsize(fmt)
    stride = bv.get('byteStride', sz*comp)
    out = []
    for k in range(n):
        out.append(struct.unpack_from('<'+fmt*comp, bin_, o+k*stride))
    return out

# textures via PIL if available
try:
    from PIL import Image
    import io
    tex = []
    for im in g.get('images', []):
        bv = g['bufferViews'][im['bufferView']]
        o = bv.get('byteOffset', 0)
        img = Image.open(io.BytesIO(bin_[o:o+bv['byteLength']])).convert('RGB')
        tex.append(img)
except Exception as e:
    print('no PIL/textures:', e); tex = []

def srgb2lin(c):
    return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4

def mat_color(mi, uv):
    m = g['materials'][mi] if mi is not None and mi < len(g.get('materials', [])) else {}
    pbr = m.get('pbrMetallicRoughness', {})
    base = pbr.get('baseColorFactor', [1,1,1,1])
    rough = pbr.get('roughnessFactor', 0.6); metal = pbr.get('metallicFactor', 0.0)
    col = [base[0], base[1], base[2]]
    t = pbr.get('baseColorTexture')
    if t is not None and tex:
        img = tex[g['textures'][t['index']]['source']]
        x = int((uv[0] % 1.0) * (img.width-1)); y = int((uv[1] % 1.0) * (img.height-1))
        px = img.getpixel((x, y))
        col = [srgb2lin(px[i]/255.0) * (base[i] if base[i] > 0 else 1.0) for i in range(3)]
    elif max(col) < 0.01:
        col = [0.55, 0.55, 0.55]  # black factor with no texture: neutral grey, not a black blob
    g_=sum(col)/3; col=[max(0,min(1,g_+(c-g_)*1.7))*1.15 for c in col]
    return col, rough, metal

def qmat(q):
    x,y,z,w = q
    return [[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
            [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
            [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]

def node_mat(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[0],m[4],m[8]],[m[1],m[5],m[9]],[m[2],m[6],m[10]]], [m[12],m[13],m[14]]
    R = qmat(n.get('rotation', [0,0,0,1])); s = n.get('scale', [1,1,1]); t = n.get('translation', [0,0,0])
    return [[R[i][j]*s[j] for j in range(3)] for i in range(3)], t

def mul(A, B):
    return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

tris = []  # (pos3, nrm3, col3, rough, metal)
def walk(ni, M, T):
    n = g['nodes'][ni]
    m2, t2 = node_mat(n)
    Mw = mul(M, m2)
    Tw = [T[i] + sum(M[i][k]*t2[k] for k in range(3)) for i in range(3)]
    if 'mesh' in n:
        mesh = g['meshes'][n['mesh']]
        for p in mesh['primitives']:
            pos = acc(p['attributes']['POSITION'])
            nor = acc(p['attributes']['NORMAL']) if 'NORMAL' in p['attributes'] else [(0,1,0)]*len(pos)
            uv = acc(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else [(0,0)]*len(pos)
            idx = [x[0] for x in acc(p['indices'])] if 'indices' in p else list(range(len(pos)))
            for k in range(0, len(idx)-2, 3):
                tri = []
                for vi in idx[k:k+3]:
                    P = [Tw[i] + sum(Mw[i][j]*pos[vi][j] for j in range(3)) for i in range(3)]
                    N = [sum(Mw[i][j]*nor[vi][j] for j in range(3)) for i in range(3)]
                    ln_ = math.sqrt(sum(c*c for c in N)) or 1.0
                    N = [c/ln_ for c in N]
                    col, rough, metal = mat_color(p.get('material'), uv[vi])
                    tri.append((P, N, col, rough, metal))
                tris.append(tri)
    for c in n.get('children', []):
        walk(c, Mw, Tw)

scene = g['scenes'][g.get('scene', 0)]
for ni in scene['nodes']:
    walk(ni, [[1,0,0],[0,1,0],[0,0,1]], [0,0,0])

pts = [v[0] for t in tris for v in t]
mins = [min(p[i] for p in pts) for i in range(3)]
maxs = [max(p[i] for p in pts) for i in range(3)]
size = [maxs[i]-mins[i] for i in range(3)]
print('truck tris', len(tris), 'bounds', mins, maxs, 'size', size)
# glTF: x right, y up, z toward viewer. Longest horizontal axis is length.
# Game: x forward, y up, z right. Target length ~9.5 m, ground at y=0, centred.
L = 6.6
axis_len = 0 if size[0] > size[2] else 2
scale = L / size[axis_len]
cx = (mins[0]+maxs[0])/2; cz = (mins[2]+maxs[2])/2
def convert(P, N):
    if axis_len == 0:   # length along glTF x -> forward = +x (flip if cab at -x handled by sign below)
        gx, gz = -(P[0]-cx)*scale, -(P[2]-cz)*scale*0.82
        nx, nz = -N[0], -N[2]
    else:
        gx, gz = (P[2]-cz)*scale, (P[0]-cx)*scale
        nx, nz = N[2], N[0]
    gy = (P[1]-mins[1])*scale*1.28
    return (gx, gy, gz), (nx, N[1], nz)

verts = {}; vlist = []; ilist = []
for tri in tris:
    for P, N, col, rough, metal in tri:
        gp, gn = convert(P, N)
        rec = struct.pack('<3f4b4B4B2f', gp[0], gp[1], gp[2],
            int(max(-127, min(127, round(gn[0]*127)))),
            int(max(-127, min(127, round(gn[1]*127)))),
            int(max(-127, min(127, round(gn[2]*127)))), 110,
            int(math.sqrt(max(0, min(1, col[0])))*255),
            int(math.sqrt(max(0, min(1, col[1])))*255),
            int(math.sqrt(max(0, min(1, col[2])))*255), 255,
            int(max(0, min(1, rough))*255), int(max(0, min(1, metal))*255), 0, 23,
            0.0, 0.0)
        if rec not in verts:
            verts[rec] = len(vlist); vlist.append(rec)
        ilist.append(verts[rec])
vb = b''.join(vlist); ib = struct.pack('<%dI' % len(ilist), *ilist)
gp_all = [convert(v[0], v[1])[0] for t in tris for v in t]
lo = [min(p[i] for p in gp_all) for i in range(3)]
hi = [max(p[i] for p in gp_all) for i in range(3)]
print('game bounds', lo, hi, 'verts', len(vlist))

# rewrite cars.agp replacing car0, car0_g and wheel0 with truck / empties
data = open(AGP, 'rb').read()
assert data[:4] == b'AGP2'
n, vbytes, _ = struct.unpack('<III', data[4:16])
entries = []; o = 16
for i in range(n):
    name = data[o:o+16].split(b'\0')[0].decode()
    nv, ni = struct.unpack('<II', data[o+16:o+24])
    lohi = struct.unpack('<6f', data[o+24:o+48])
    entries.append([name, nv, ni, lohi]); o += 48
vstart = o; istart = vstart + vbytes
vo = vstart; io_ = istart
for e in entries:
    e.append(data[vo:vo+e[1]*32]); e.append(data[io_:io_+e[2]*4])
    vo += e[1]*32; io_ += e[2]*4
empty_v = struct.pack('<3f4b4B4B2f', 0,0.01,0, 0,127,0,110, 0,0,0,255, 200,0,0,23, 0,0)
for e in entries:
    if e[0] == 'car0':
        e[1] = len(vlist); e[2] = len(ilist); e[3] = tuple(lo+hi); e[4] = vb; e[5] = ib
    elif e[0] in ('car0_g', 'wheel0'):
        e[1] = 3; e[2] = 3; e[3] = (0,0,0,0,0.02,0); e[4] = empty_v*3; e[5] = struct.pack('<3I', 0,1,2)
out = bytearray()
out += b'AGP2' + struct.pack('<III', n, sum(e[1]*32 for e in entries), 0)
for e in entries:
    out += e[0].encode().ljust(16, b'\0') + struct.pack('<II6f', e[1], e[2], *e[3])
for e in entries: out += e[4]
for e in entries: out += e[5]
open(AGP, 'wb').write(out)
print('cars.agp rewritten', len(out))
