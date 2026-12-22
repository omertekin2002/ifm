"""Lowers terrain.json wherever the smooth terrain would stick out of the modelled ground (paving, lawns, roads).

  ~/.cache/ifm-dem/venv/bin/python -I tools/campus/terrain_cap.py CACHE_DIR/terrain.json CACHE_DIR/terrain-built.json [MODELS_DIR]

Run after every change of a ground model, with terrain.json as input and terrain-built.json as output; gen_site.py reads the latter.
terrain.json itself stays as it is: the models stand on it. Grid points are only lowered, never raised."""
import json, os, struct, sys
import numpy as np
from scipy import ndimage as nd
SRC, DST = sys.argv[1:3]
DIR = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../studio/uploads/models')
GROUND = ('Roads', 'GroundSW1', 'GroundSW2', 'GroundN', 'GroundE', 'GroundWest', 'PlazaDeck', 'ZiraatGate')
# Roblox draws terrain further than a few metres away with coarser blocks, which rise well above the real surface on slopes.
# So the ground is buried DEEP under paving and roads, and only EDGE deep along their outer rim, where a step would show. Players walk
# on the tiles of floor_tiles.py.
ST, DEEP, EDGE, X0, X1, Z0, Z1 = .5, 3.0, .3, -620, 640, -380, 380
W, H = int((X1 - X0) / ST), int((Z1 - Z0) / ST)


def load(n):
    b = open(f'{DIR}/{n}.glb', 'rb').read(); k = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + k]); B = b[28 + k:]
    for o in g['nodes']:
        q = g['meshes'][o['mesh']]['primitives'][0]
        if g['materials'][q['material']]['name'].startswith('Verge') or n == 'Roads' and g['materials'][q['material']]['name'] in ('Grass', 'Earth', 'Dry'): continue     # grass banks: players walk on the terrain
        a = g['accessors'][q['attributes']['POSITION']]; v = g['bufferViews'][a['bufferView']]; P = np.frombuffer(B, np.float32, a['count'] * 3, v['byteOffset']).reshape(-1, 3)
        a = g['accessors'][q['indices']]; v = g['bufferViews'][a['bufferView']]; I = np.frombuffer(B, {5123: np.uint16, 5125: np.uint32}[a['componentType']], a['count'], v['byteOffset']).reshape(-1, 3)
        yield P[I] + np.array(o.get('translation', [0, 0, 0]))


def top(names):
    """Highest upward face of these models in every cell, -99 where there is none."""
    Y = np.full((H, W), -99., np.float32)
    for n in names:
        T = np.concatenate(list(load(n))); c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(c, axis=1); T = T[(c[:, 1] > .8 * L) & (L > .3)]
        for t in T:
            x, z = (t[:, 0] - X0) / ST - .5, (t[:, 2] - Z0) / ST - .5
            i0, i1, j0, j1 = max(0, int(np.ceil(x.min()))), min(W - 1, int(np.floor(x.max()))), max(0, int(np.ceil(z.min()))), min(H - 1, int(np.floor(z.max())))
            if i1 < i0 or j1 < j0: continue
            d = (z[1] - z[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (z[0] - z[2])
            if abs(d) < 1e-9: continue
            I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
            a = ((z[1] - z[2]) * (I - x[2]) + (x[2] - x[1]) * (J - z[2])) / d; b = ((z[2] - z[0]) * (I - x[2]) + (x[0] - x[2]) * (J - z[2])) / d; ok = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
            s = Y[j0:j1 + 1, i0:i1 + 1]; s[ok] = np.maximum(s[ok], (a * t[0, 1] + b * t[1, 1] + (1 - a - b) * t[2, 1])[ok])
    return Y


R = json.load(open(SRC)); G = np.array(R['h'], float); before = G.copy(); g = R['grid']; Y = top(GROUND)
xs, zs = (X0 + (np.arange(W) + .5) * ST - R['x0']) / g, (Z0 + (np.arange(H) + .5) * ST - R['z0']) / g
i, j = xs.astype(int), zs.astype(int); fx, fz = (xs - i)[None, :], (zs - j)[:, None]; J, I = j[:, None], i[None, :]
w = [((0, 0), (1 - fz) * (1 - fx)), ((0, 1), (1 - fz) * fx), ((1, 0), fz * (1 - fx)), ((1, 1), fz * fx)]
at = lambda: sum(G[J + a, I + b] * k for (a, b), k in w)
room = np.clip((nd.distance_transform_edt(nd.binary_closing(Y > -90, iterations=3)) * ST - 1) * .6, EDGE, DEEP)
over = np.where(Y > -90, at() - Y, -9); print('terrain above the ground models:', round((over > 0).sum() * ST * ST), 'm2; too close below:', round((over > -room).sum() * ST * ST), 'm2')
for step in range(60):
    e = np.where(Y > -90, at() - Y + room, 0); e[e < .02] = 0
    if not e.any(): break
    D = np.zeros_like(G)
    for (a, b), k in w: np.maximum.at(D, (np.broadcast_to(J + a, e.shape), np.broadcast_to(I + b, e.shape)), e * np.minimum(1, k * 1.6))
    G -= D
over = np.where(Y > -90, at() - Y, -9); print('after', step, 'rounds:', round((over > 0).sum() * ST * ST), 'm2 above;', int((before - G > .01).sum()), 'grid points lowered, at most', round(float((before - G).max()), 2), 'm')
R['h'] = G.round(3).tolist(); json.dump(R, open(DST, 'w'))
