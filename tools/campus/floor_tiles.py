"""Exact invisible floor for players on roads, pavements and lawns -> FloorData/*.luau.

  ~/.cache/ifm-dem/venv/bin/python -I tools/campus/floor_tiles.py src/Server/WorldBuild/FloorData [MODELS_DIR]

Roblox simplifies the collision shape of long ground meshes so much that players float above or sink into them. So the surfaces a
model declares walkable (colliders with a "mesh" key in its export) are rasterised here in two layers (the top one and what passes under bridges)
and covered with tilted boxes: large where the ground is flat, small where it bends. Run after every change of a ground model."""
import json, os, struct, sys
import numpy as np
OUT = sys.argv[1]; DIR = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../studio/uploads/models')
ST, CLEAR, BLOCK, SMALL = .5, 2.6, 32, 4                             # metres, metres, cells, cells
NEAR, FAR = .12, .4                                                 # allowed error on and around the campus, and beyond


def load(n):
    keys = {c['mesh'] for c in json.load(open(f'{DIR}/{n}.json'))['colliders'] if 'mesh' in c}
    if not keys: return
    b = open(f'{DIR}/{n}.glb', 'rb').read(); k = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + k]); B = b[28 + k:]
    for o in g['nodes']:
        q = g['meshes'][o['mesh']]['primitives'][0]
        if g['materials'][q['material']]['name'] not in keys: continue
        a = g['accessors'][q['attributes']['POSITION']]; v = g['bufferViews'][a['bufferView']]; P = np.frombuffer(B, np.float32, a['count'] * 3, v['byteOffset']).reshape(-1, 3)
        a = g['accessors'][q['indices']]; v = g['bufferViews'][a['bufferView']]; I = np.frombuffer(B, {5123: np.uint16, 5125: np.uint32}[a['componentType']], a['count'], v['byteOffset']).reshape(-1, 3)
        yield P[I] + np.array(o.get('translation', [0, 0, 0]))


T = np.concatenate([t for f in sorted(os.listdir(DIR)) if f.endswith('.json') for t in load(f[:-5])])
c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(c, axis=1); T = T[(c[:, 1] > .7 * L) & (L > .01)]
X0, Z0 = np.floor(T[:, :, [0, 2]].min((0, 1))) - 1; X1, Z1 = np.ceil(T[:, :, [0, 2]].max((0, 1))) + 1
W, H = (int(np.ceil((b - a) / ST / BLOCK)) * BLOCK for a, b in ((X0, X1), (Z0, Z1)))
cells, ys = [], []
for t in T:                                                        # every covered cell of every triangle
    x, z = (t[:, 0] - X0) / ST - .5, (t[:, 2] - Z0) / ST - .5
    i0, i1, j0, j1 = int(np.ceil(x.min())), int(np.floor(x.max())), int(np.ceil(z.min())), int(np.floor(z.max()))
    d = (z[1] - z[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (z[0] - z[2])
    if i1 < i0 or j1 < j0 or abs(d) < 1e-9: continue
    J, I = np.mgrid[j0:j1 + 1, i0:i1 + 1]
    a = ((z[1] - z[2]) * (I - x[2]) + (x[2] - x[1]) * (J - z[2])) / d; b = ((z[2] - z[0]) * (I - x[2]) + (x[0] - x[2]) * (J - z[2])) / d; ok = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
    cells.append((J * W + I)[ok]); ys.append((a * t[0, 1] + b * t[1, 1] + (1 - a - b) * t[2, 1])[ok])
cells, ys = np.concatenate(cells), np.concatenate(ys); layers = []
for _ in range(2):                                                 # top surface, then whatever lies CLEAR below it
    Y = np.full(W * H, -99.); np.maximum.at(Y, cells, ys); layers.append(Y.reshape(H, W)); keep = ys < Y[cells] - CLEAR; cells, ys = cells[keep], ys[keep]
out = []


def tile(Y, j, i, n, tol):
    V = Y[j:j + n, i:i + n]; ok = V > -90; m = int(ok.sum())
    if not m: return
    zz, xx = np.nonzero(ok); v = V[ok]
    if m >= 6: A = np.c_[xx + .5, zz + .5, np.ones(m)]; sx, sz, h = np.linalg.solve(A.T @ A + 1e-6 * np.eye(3), A.T @ v); r = np.abs(A @ (sx, sz, h) - v)
    else: sx = sz = 0; h = float(np.median(v)); r = np.abs(v - h)
    if n > SMALL and ((r > tol).mean() > .08 or r.max() > 4 * tol or m < .5 * n * n):
        for a, b in ((0, 0), (0, n // 2), (n // 2, 0), (n // 2, n // 2)): tile(Y, j + a, i + b, n // 2, tol)
        return
    if max(abs(sx), abs(sz)) > .4: sx = sz = 0; h = float(np.median(v))             # a wall or step inside the smallest tile, not a slope
    x0, x1, z0, z1 = xx.min(), xx.max() + 1, zz.min(), zz.max() + 1; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; err.append(np.abs(sx * (xx + .5) + sz * (zz + .5) + h - v))
    out.append((X0 + (i + cx) * ST, h + sx * cx + sz * cz, Z0 + (j + cz) * ST, (x1 - x0) * ST + .06, (z1 - z0) * ST + .06, sx / ST, sz / ST))


err = []
for Y in layers:
    a = len(out)
    for j in range(0, H, BLOCK):
        for i in range(0, W, BLOCK):
            x, z = X0 + (i + BLOCK / 2) * ST, Z0 + (j + BLOCK / 2) * ST
            if abs(x) < 985 and abs(z) < 785: tile(Y, j, i, BLOCK, NEAR if -560 < x < 660 and -330 < z < 300 else FAR)
    print('layer', int((Y > -90).sum() * ST * ST), 'm2', len(out) - a, 'tiles')
err = np.concatenate(err); print('height error: 95 % within', np.percentile(err, 95).round(2), 'm, 99 % within', np.percentile(err, 99).round(2), 'm')
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.startswith('Part') and f.endswith('.luau'): os.remove(os.path.join(OUT, f))
f = lambda v, k: str(round(v * k))
N = 5000
for p in range(0, len(out), N):
    open(f'{OUT}/Part{p // N + 1}.luau', 'w').write('-- Generated by tools/campus/floor_tiles.py. Do not edit by hand.\n-- x, y, z, width, depth in centimetres, slopes along X and Z in thousandths; tiles separated by spaces\nreturn "' + ' '.join(','.join((f(t[0], 100), f(t[1], 100), f(t[2], 100), f(t[3], 100), f(t[4], 100), f(t[5], 1000), f(t[6], 1000))) for t in out[p:p + N]) + '"\n')
print(len(out), 'tiles; range', X0, X1, Z0, Z1, '; sizes', {f: os.path.getsize(f'{OUT}/{f}') for f in sorted(os.listdir(OUT))})
