"""Run the first-generation tower scripts (assets/blender/*.py, written for Blender) through the new toolkit.

  python assets/models/legacy.py CBRT            -> studio/uploads/models/CBRT.glb in world coordinates
To improve a tower: copy its script to assets/models/, keep the old calls that are good and add new surfaces with kit.
    from legacy import *            gives material, solid, loft, slab, box, beam, line, facade, ring, rect, rotate, rounded, edges2
    m = begin("HalkA", (70.4, 97.5))     then old-style calls (local x, z, height), then m.<kit calls> in world metres, then m.export()
"""
import runpy, types
from math import *
from collections import defaultdict
import kit
from kit import Model, math, np, sys, os, cos, sin, pi, tau, hypot, sqrt, atan2, radians, degrees, floor, ceil

M = None; ORIGIN = (0, 0); palette = {}


def begin(name, origin):
    global M, ORIGIN
    M, ORIGIN = Model(name), origin
    return M


def material(key, kind, rgb, reflectance=0, transparency=0):
    palette[key] = (kind, rgb, reflectance, transparency)
    if M: M.mat(key, kind, rgb, reflectance, transparency)


def solid(key, verts, faces):
    """Closed solid from (x, z, height) vertices; faces may be wound any way round."""
    tris = [(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)]
    owner = defaultdict(list)
    for i, t in enumerate(tris):
        for a, b in zip(t, t[1:] + t[:1]): owner[frozenset((a, b))].append(i)
    done = {}
    for s in range(len(tris)):
        if s in done: continue
        done[s] = False; todo = [s]; group = [s]
        while todo:
            i = todo.pop(); t = tris[i][::-1] if done[i] else tris[i]
            for a, b in zip(t, t[1:] + t[:1]):
                for j in owner[frozenset((a, b))]:
                    if j not in done:
                        u = tris[j]; same = (a, b) in zip(u, u[1:] + u[:1]); done[j] = same; todo.append(j); group.append(j)
        P = lambda i: (verts[i][0], verts[i][2], verts[i][1]); vol = 0
        for i in group:
            a, b, c = (np.array(P(k)) for k in (tris[i][::-1] if done[i] else tris[i])); vol += np.dot(a, np.cross(b, c))
        if vol < 0:
            for i in group: done[i] = not done[i]
    ox, oz = ORIGIN
    W = [(v[0] + ox, v[2], v[1] + oz) for v in verts]
    for i, t in enumerate(tris):
        a, b, c = t[::-1] if done[i] else t
        M.tri(key, W[a], W[b], W[c])


def ring(n, r, x=0, z=0, a=0): return [(x + r * cos(a + i * tau / n), z + r * sin(a + i * tau / n)) for i in range(n)]
def rect(w, d, x=0, z=0, cut=0):
    a, b = w / 2, d / 2
    if cut: return [(x + u, z + v) for u, v in [(-a + cut, -b), (a - cut, -b), (a, -b + cut), (a, b - cut), (a - cut, b), (-a + cut, b), (-a, b - cut), (-a, -b + cut)]]
    return [(x + i * a, z + j * b) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
def rotate(p, a, center=(0, 0)): return (center[0] + cos(a) * p[0] - sin(a) * p[1], center[1] + sin(a) * p[0] + cos(a) * p[1])
def edges2(p): return zip(p, p[1:] + p[:1])
def loft(key, levels, triangulate=False):
    n = len(levels[0][1]); verts = [(x, z, h) for h, pts in levels for x, z in pts]
    faces = [list(reversed(range(n))), list(range(len(verts) - n, len(verts)))]
    for k in range(len(levels) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            faces.extend([(a, b, b + n), (b + n, a + n, a)] if triangulate else [(a, b, b + n, a + n)])
    caps = _caps(levels[0][1], 0), _caps(levels[-1][1], len(verts) - n); solid(key, verts, caps[0] + caps[1] + faces[2:])
def _caps(pts, o):
    idx = kit._ec.triangulate_float64(np.array(pts, dtype=np.float64), np.array([len(pts)], dtype=np.uint32)).reshape(-1, 3); return [tuple(int(i) + o for i in t) for t in idx]
def slab(key, p, base, top): loft(key, [(base, p), (top, p)])
def box(key, x, z, w, d, base, top, cut=0): slab(key, rect(w, d, x, z, cut), base, top)
def beam(key, p, q, w, d=None):
    u, v = np.array(p, float), np.array(q, float); t = (v - u) / np.linalg.norm(v - u)
    s = np.array([-t[1], t[0], 0]) if abs(t[2]) < .999999 else np.array([1.0, 0, 0]); s /= np.linalg.norm(s); b = np.cross(t, s); b *= (d or w) / 2 / np.linalg.norm(b); s *= w / 2
    solid(key, [tuple(c + i * s + j * b) for c in (u, v) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])
def line(key, p, h, w, d=None):
    for a, b in edges2(p): beam(key, (*a, h), (*b, h), w, d)
def facade(key, side, x, z, w, d, base, top, center=(0, 0)):
    u, v = rotate((x, z), side * pi / 2, center); box(key, u, v, *((d, w) if side % 2 else (w, d)), base, top)
def rounded(w, d, r, x=0, z=0, segments=5):
    return [(x + sx * (w / 2 - r) + r * cos((j + i / segments) * pi / 2), z + sz * (d / 2 - r) + r * sin((j + i / segments) * pi / 2)) for j, (sx, sz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]) for i in range(segments + 1)]


def _run(name):
    """Execute an old script unchanged: record its solids first (the origin is only known at the end), then replay them."""
    g = globals(); parts, end = defaultdict(list), []
    fake = types.ModuleType("ifc"); fake.__dict__.update({k: v for k, v in g.items() if not k.startswith("_")}); fake.edges = edges2; fake.parts = parts
    keep = g["solid"]; g["solid"] = fake.solid = lambda key, v, f: parts[key].append((v, f))
    fake.export = lambda n, origin, note: end.append((n, origin))
    bank = types.ModuleType("bank"); bank.finish = fake.export; bank.mix = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
    sys.modules.update(ifc=fake, bank=bank)
    runpy.run_path(os.path.join(kit.ROOT, "assets/blender", name + ".py"), run_name="__main__")
    g["solid"] = keep; m = begin(*end[-1])
    for k, v in palette.items(): m.mat(k, *v)
    for k, items in parts.items():
        for v, f in items: solid(k, v, f)
    m.export()


if __name__ == "__main__":
    _run(sys.argv[1])
