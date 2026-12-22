"""Flags: one cloth on a pole in a light wind, shared by every model that has flagpoles.

    from flags import cloth
    cloth(m, x, z, top, "Turkey")             # hoist corner at x, z, height `top`; the emblem follows the folds on both sides
Kinds: Turkey, Fund (TVF disc), Centre (Istanbul Finans Merkezi), Halk, Regulator (BDDK), Vakif, Ziraat, CentralBank.
The shapes are moments of a small cloth simulation (gravity, gusty wind, hoist tied at head and foot), so the cloth keeps its length and hangs
as in the photos. They are stored in flag_poses.json, fresh to nearly calm; `flags.py --simulate` makes them again (a minute). One sheet drawn for both sides (same points, opposite winding); the emblem is cut into the cloth, not laid on it, so nothing can flicker."""
import functools, json, os, random, sys
from math import acos
from kit import *
from kit import _ec                                                               # the triangulator kit uses
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

WIND = 207.0                       # degrees in plan: the light wind that blows everywhere, along the ring road and slightly toward the plaza
COLOURS = dict(FlagRed=(206, 26, 36), FlagWhite=(234, 235, 238), FlagGold=(236, 176, 44), FlagBlue=(104, 130, 164), FlagTeal=(40, 130, 150))
LONG, U, V = 1.5, 7, 5             # cloth: length in hoist heights, cells along and down
circle_ = lambda x, y, r, n: Polygon([(x + r * cos(i * tau / n), y + r * sin(i * tau / n)) for i in range(n)])          # n even: mirrored about y


def turkey():
    """Official proportions, measured from the hoist in hoist heights: crescent open to the fly, one point of the star toward it. The hairline ends of the horns are cut off."""
    star = Polygon([(.854 - r * cos(k * pi / 5), .5 + r * sin(k * pi / 5)) for k, r in enumerate([.135, .052] * 5)])
    return unary_union([circle_(.531, .5, .255, 18).difference(circle_(.594, .5, .2, 14)).intersection(box(0, 0, .7, 1)), star])


def emblem(kind):
    """[(key, shape)]; x runs from the hoist to the fly (0..1.5), y from the top edge down (0..1)."""
    if kind == "Turkey": return [("FlagWhite", turkey())]
    if kind == "Fund":                                                            # teal disc with the letters TVF (sw-west-08)
        t, v, f = [(.6, .41), (.7, .41), (.7, .445), (.667, .445), (.667, .56), (.633, .56), (.633, .445), (.6, .445)], [(.705, .41), (.742, .41), (.765, .5), (.788, .41), (.825, .41), (.78, .56), (.75, .56)], [(.84, .41), (.92, .41), (.92, .445), (.875, .445), (.875, .47), (.91, .47), (.91, .505), (.875, .505), (.875, .56), (.84, .56)]
        return [("FlagTeal", circle_(.76, .485, .235, 16).difference(unary_union([Polygon(q) for q in (t, v, f)])))]
    if kind == "Centre": return [("FlagTeal", unary_union([Polygon([(.62, .46), (.72, .22), (.79, .22), (.69, .46)]), Polygon([(.73, .46), (.8, .3), (.87, .3), (.8, .46)])])), ("FlagBlue", box(.46, .56, 1.04, .61))]
    if kind == "Halk": return [("FlagBlue", unary_union([circle_(.75, .36, .15, 12).difference(unary_union([box(.5, y, 1, y + .022) for y in (.29, .355, .42)])), box(.44, .6, 1.06, .655)]))]          # striped round mark over fine lettering (sw-east-03)
    if kind == "Regulator": return [("FlagBlue", unary_union([box(.6, .22 + i * .1, .9, .27 + i * .1) for i in range(3)] + [box(.47, .58, 1.03, .63)]))]
    if kind == "Vakif": return [("FlagWhite", Polygon([(.36, .2), (.42, .2), (.46, .3), (.5, .2), (.56, .2), (.49, .38), (.43, .38)]))]                                                   # one small joined mark near the hoist (sw-east-08)
    if kind == "Ziraat": return [("FlagRed", unary_union([circle_(.75, .34, .13, 10), box(.44, .57, 1.06, .63)]))]
    if kind == "CentralBank": return [("FlagRed", circle_(.75, .32, .12, 10)), ("FlagBlue", unary_union([box(.42, .53, 1.08, .59), box(.5, .65, 1., .71)]))]                               # ne-13
    return []


def simulate(speed, count=10):
    """Moments of a cloth in a gusty wind along +x: arrays [i][j] = (along the wind, up, sideways) in hoist heights, from the head of the hoist."""
    k = 2; nu, nv = U * k, V * k; du, dv = LONG / nu, 1 / nv; I, J = np.meshgrid(np.arange(nu + 1), np.arange(nv + 1), indexing="ij")
    p = np.stack([I * du * .8, -J * dv - I * du * .6, .12 * np.sin(I * .5 + J * .3)], -1); q = p.copy(); free = np.ones(I.shape); free[0] = 0; links = []
    p[0] = np.stack([.05 * np.sin(np.pi * np.arange(nv + 1) / nv), -np.arange(nv + 1) * dv, np.zeros(nv + 1)], -1); q[0] = p[0]
    for a, b, stiff in ((1, 0, 1), (0, 1, 1), (1, 1, .35), (1, -1, .35), (2, 0, .12), (0, 2, .12)):                                    # warp, weft, shear, bending
        i, j = I[:nu + 1 - a, max(0, -b):nv + 1 - max(0, b)].ravel(), J[:nu + 1 - a, max(0, -b):nv + 1 - max(0, b)].ravel()
        for c in (0, 1):
            s = ((i // max(a, 1) if a else j // b) % 2) == c; A, B = (i[s], j[s]), (i[s] + a, j[s] + b); w = free[A] + free[B]; ok = w > 0; A, B = (A[0][ok], A[1][ok]), (B[0][ok], B[1][ok])
            links.append((A, B, hypot(a * du, b * dv), stiff * free[A][:, None] / w[ok][:, None], stiff * free[B][:, None] / w[ok][:, None], stiff < .2))
    dt = 1 / 120; out = []; start, every = 480, 97
    for n in range(start + every * count):
        t = n * dt; gust = speed * (1 + .3 * np.sin(1.7 * t) + .15 * np.sin(4.3 * t + 1)); wind = np.array([gust, .1 * gust * np.sin(2.3 * t), 0])
        wind = wind + np.stack([0 * I, 0 * I, gust * .45 * np.sin(5.1 * t - 3.2 * I * du + 1.1 * J * dv) + gust * .25 * np.sin(1.3 * t)], -1)
        N = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; r = wind - (p - q) / dt; vn = (r * N).sum(-1, keepdims=True)
        acc = np.array([0, -6.1, 0]) + 5.5 * N * vn * np.abs(vn) + .35 * r * np.linalg.norm(r, axis=-1, keepdims=True); q, p = p, p + ((p - q) * .985 + acc * dt * dt) * free[..., None]
        for _ in range(14):
            for A, B, L, wa, wb, bend in links:
                d = p[B] - p[A]; l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; e = (l - L) / l * d
                if bend: e = np.where(l < L, e, 0)
                p[A] += e * wa; p[B] -= e * wb
        if n >= start and (n - start) % every == every - 1:
            s = p.copy(); s[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4; s[:, 1:-1] = (s[:, :-2] + 2 * s[:, 1:-1] + s[:, 2:]) / 4; s[0] = p[0]; out.append(s[::k, ::k])
    return out


def make_poses():
    """Keep the moments whose fly hem and long edges run smoothly and whose crescent would be readable, ordered by how far the fly hangs down."""
    keep = []
    for speed in (2.4, 1.8, 1.4, 1.1):
        L = []
        for p in simulate(speed):
            turn = lambda e: max(degrees(acos(np.clip(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))) for a, b in zip(np.diff(e, axis=0), np.diff(e, axis=0)[1:]))
            flat = [abs(np.cross(p[i + 1, j] - p[i, j], p[i, j + 1] - p[i, j])[2]) for i in range(U) for j in range(V)]
            if p[1:, :, 0].min() < -.02: continue                                     # blown back round the pole
            L.append((turn(p[-1]) + .7 * turn(p[:, 0]) + .7 * turn(p[:, -1]) - 60 * sum(flat), p))
        L.sort(key=lambda q: q[0]); print(speed, [round(a) for a, _ in L]); keep += [p for _, p in L[:4]]
    keep.sort(key=lambda p: -p[-1, :, 1].mean()); json.dump([np.round(p, 3).tolist() for p in keep], open(POSES, "w"), separators=(",", ":"))


POSES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flag_poses.json")
poses = functools.lru_cache(None)(lambda: [np.array(p) for p in json.load(open(POSES))])


def cloth(m, x, z, top, kind="Turkey", hoist=1.6, yaw=None, droop=None, seed=None, gap=.07):
    """droop 0 = lifted by the wind, 1 = nearly hanging. Left open, wind and folds differ a little from pole to pole."""
    marks = emblem(kind); base = "FlagRed" if kind == "Turkey" else "FlagGold" if kind == "Vakif" else "FlagWhite"
    for k in [base] + [k for k, _ in marks]:
        if k not in m.mats: m.mat(k, "SmoothPlastic", COLOURS[k], smooth=80)
    g = random.Random(f"{x:.1f} {z:.1f}" if seed is None else seed); yaw = WIND + g.uniform(-13, 13) if yaw is None else yaw; droop = g.uniform(.15, 1) if droop is None else droop
    L = poses(); pose = L[min(len(L) - 1, int(droop * len(L)))]; turn = g.choice((-1, 1)); c, s = cos(radians(yaw)), sin(radians(yaw))
    def P(i, j): a, b, d = pose[i][j] * hoist; a += gap; d *= turn; return (x + c * a - s * d, top + b, z + s * a + c * d)
    grid = [[P(i, j) for j in range(V + 1)] for i in range(U + 1)]; at = lambda i, j: ((i / U * LONG, j / V), np.array(grid[i][j]))
    for i in range(U):
        for j in range(V):
            q = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            short = np.linalg.norm(q[0][1] - q[2][1]) <= np.linalg.norm(q[1][1] - q[3][1])
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if short else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                T = Polygon([p for p, _ in t]); (ax, ay), (bx, by), (dx, dy) = (p for p, _ in t); A, B, D = (w for _, w in t); det = (bx - ax) * (dy - ay) - (dx - ax) * (by - ay)
                def lift(p): k = ((p[0] - ax) * (dy - ay) - (dx - ax) * (p[1] - ay)) / det; n = ((bx - ax) * (p[1] - ay) - (p[0] - ax) * (by - ay)) / det; return tuple(A + (B - A) * k + (D - A) * n)
                parts = [(k, T.intersection(mark)) for k, mark in marks if T.intersects(mark)]; parts = [(k, r) for k, r in parts if r.area > 1e-6]
                for k, shape in [(base, T.difference(unary_union([r for _, r in parts])) if parts else T)] + parts:
                    for r in getattr(shape, "geoms", [shape]):
                        if r.geom_type != "Polygon" or r.area < 1e-5: continue
                        rings = [list(o.coords)[:-1] for o in [r.exterior] + list(r.interiors)]; flat = [p for o in rings for p in o]
                        for tri in _ec.triangulate_float64(np.array(flat), np.cumsum([len(o) for o in rings]).astype(np.uint32)).reshape(-1, 3):
                            a, b, d = (lift(flat[n]) for n in tri); m.tri(k, a, b, d); m.tri(k, a, d, b)


if __name__ == "__main__":                                                          # every pose as a row, then every kind, written to IFC_OUT
    if "--simulate" in sys.argv: make_poses()
    m = Model("FlagTest"); m.mat("Steel", "Metal", (190, 194, 196)); n = len(poses())
    for i in range(n): x, y = i % 9 * 3.3, 14 - i // 9 * 4; cloth(m, x, 0, y, "Turkey", yaw=0, droop=(i + .5) / n); m.lathe("Steel", x, 0, [(.05, y - 2.5), (.05, y + .1)], 9)
    for i, k in enumerate(("Turkey", "Fund", "Centre", "Halk", "Regulator", "Vakif", "Vakif", "Ziraat", "CentralBank")):
        x = i * 3.3; n = m.count(); cloth(m, x, 0, 5.5, k, yaw=0); print(k, m.count() - n); m.lathe("Steel", x, 0, [(.05, 3), (.05, 5.6)], 9)
    m.export()
