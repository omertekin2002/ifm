"""South-west side between the plaza deck and the ring-road pavement: GroundSW1 (X -385..-137) and GroundSW2 (X -137..300).
Plan: satellite mosaic corrected for lean, architects' plan; positions near the road by ray from the Street View cameras
(sw-west-07, -08, -11, sw-east-03..-10, -13, -18, -19); profile of the lozenge walls from sw-west-12, -14, -17, -20.
Run: ~/.cache/ifm-dem/venv/bin/python assets/models/GroundSW.py [1|2]"""
import random
from kit import *
from site_levels import RING, ring_level
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union, substring
from shapely import prepare
from shapely.strtree import STRtree

TRACE = json.load(open(os.path.expanduser("~/.cache/ifm-dem/trace.json")))
DECK = Polygon(TRACE["deck"]).buffer(0)
CAMPUS = Polygon(RING).buffer(-8.5, join_style=2)                      # inner edge of the kerbside pavement (Roads.py)
F = footprints(); PLAN = {k: Polygon(v).buffer(0) for k, v in F.items()}
LOW = -6.9                                                             # forecourts and streets below the plaza
polys = lambda g: [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .03]
pave = lambda x, z: ring_level(x, z) + .16                             # kerbside pavement level
smooth = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, t)))
lerp = lambda a, b, t: a + (b - a) * t


def ground(x, z):
    """Forecourt level: the pavement at the plot line, -6.9 further in (over 24 m where the road has fallen away)."""
    d = CAMPUS.exterior.distance(Point(x, z)); d = max(0, d - 5 * smooth((x - 201) / 6) * smooth((249 - x) / 6)); reach = lerp(3, 24, smooth((-215 - x) / 60)) if x < 0 else lerp(3, 14, smooth((x - 262) / 30))
    return lerp(pave(x, z), LOW, min(1, d / reach))


# ---- meshing ------------------------------------------------------------------------------------------------------
def dens(pts, step):
    return list(LineString(pts).segmentize(step).coords)


def ringof(r):
    return [tuple(p) for p in list(r.coords)[:-1]]


def carpet(m, key, geom, level, lift=0.0, step=6.0):
    """Flat parts as one polygon, sloping parts in cells that follow the level function."""
    for p in polys(geom):
        p = p.simplify(.015)
        for q in polys(p):
            x0, z0, x1, z1 = q.bounds; b = dens(list(q.exterior.coords), 3); ys = [level(*c) for c in b] + [level(*q.representative_point().coords[0])]
            if callable(lift) or max(ys) - min(ys) > .004:
                prepare(q); cells_ = [c for i in range(floor(x0 / step), ceil(x1 / step)) for j in range(floor(z0 / step), ceil(z1 / step)) for c in polys(q.intersection(box(i * step, j * step, (i + 1) * step, (j + 1) * step)))]
            else: cells_ = [q]
            up = lift if callable(lift) else (lambda x, z: lift)
            for c in cells_:
                R = [[(x, level(x, z) + up(x, z), z) for x, z in ringof(r)] for r in [c.exterior] + list(c.interiors)]
                if len(R[0]) > 2: m.poly(key, R[0], True, [r for r in R[1:] if len(r) > 2])


def skirt(m, key, geom, level, lo, hi, keep=None):
    for p in polys(geom):
        p = p.simplify(.015)
        for r, out in [(p.exterior, True)] + [(i, False) for i in p.interiors]:
            c = dens(list(r.coords), 7)
            if (area(c[:-1]) > 0) != out: c = c[::-1]
            for a, b in zip(c, c[1:]):
                if keep and not keep((a[0] + b[0]) / 2, (a[1] + b[1]) / 2): continue
                ya, yb = level(*a), level(*b)
                m.quad(key, (a[0], ya + lo, a[1]), (a[0], ya + hi, a[1]), (b[0], yb + hi, b[1]), (b[0], yb + lo, b[1]))


class Site:
    """Ground of one level zone cut into materials: what is laid first wins, `fill` covers the rest, so nothing gaps or overlaps."""
    def __init__(s, m, region, level):
        s.m, s.rest, s.level = m, region.buffer(0), level
    def lay(s, key, shape, lift=0.0, edge=None, step=6.0):
        g = shape if hasattr(shape, "geom_type") else Polygon(shape); s.last = q = unary_union(polys(g.buffer(0).intersection(s.rest))); s.rest = s.rest.difference(g.buffer(0))
        n = len(s.m.tris[key]); carpet(s.m, key, q, s.level, lift, step)
        if not callable(lift): s.m.__dict__.setdefault("paving", []).extend((key, t) for t in s.m.tris[key][n:])
        if edge and not callable(lift): skirt(s.m, edge, q, s.level, -.06, lift)
        return q
    def rim(s, key, shape, w=.2, h=.15):
        """Kerb band just inside the outline of a shape."""
        g = shape if hasattr(shape, "geom_type") else Polygon(shape); return s.lay(key, g.difference(g.buffer(-w, join_style=2)), h, key)
    def bed(s, key, shape, rim="Granite", w=.2, h=.15, lift=.1, step=6.0):
        g = shape if hasattr(shape, "geom_type") else Polygon(shape)
        if rim: s.rim(rim, g, w, h); g = g.buffer(-w, join_style=2)
        return s.lay(key, g, lift, step=step)
    def cut(s, shape):
        s.rest = s.rest.difference(shape if hasattr(shape, "geom_type") else Polygon(shape))
    def fill(s, key): return s.lay(key, s.rest)


# ---- markings lie on the finished paving: each is cut by the triangles under it, so its height above them never varies
PAVED = {"Slab", "Cream", "Setts", "PaleSetts", "Asphalt", "Drive", "Burgundy", "Slate"}
plane = lambda t, x, z: (lambda a, b, c: (lambda d: a[1] + ((x - a[0]) * ((c[2] - a[2]) * (b[1] - a[1]) - (b[2] - a[2]) * (c[1] - a[1])) + (z - a[2]) * ((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]))) / d)((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])))(*t)


def mark(m, key, shape, lift=.04):
    m.__dict__.setdefault("marks", []).append((key, shape, lift))


def drape(m):
    """Lay all recorded markings."""
    T = [t for k, t in m.paving if k in PAVED]; T = [(t, Polygon([(p[0], p[2]) for p in t])) for t in T]; T = [(t, q) for t, q in T if q.area > 1e-5]; tree = STRtree([q for _, q in T])
    for key, shape, lift in m.marks:
        flat = defaultdict(list)
        for i in tree.query(shape):
            t, q = T[i]; c = polys_(shape.intersection(q), 2e-4)
            if not c: continue
            if max(p[1] for p in t) - min(p[1] for p in t) < .002: flat[round(t[0][1], 2)] += c; continue
            for g in c: m.poly(key, [(x, plane(t, x, z) + lift, z) for x, z in ringof(g.exterior)], True)
        for y, c in flat.items():
            for g in polys_(unary_union([q.buffer(.0004, join_style=2) for q in c]).simplify(.001), 2e-4): m.poly(key, [(x, y + lift, z) for x, z in ringof(g.exterior)], True, [[(x, y + lift, z) for x, z in ringof(h)] for h in g.interiors])


polys_ = lambda g, a: [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > a]


def surf(m, x, z):
    """Height of the finished paving, planting or kerb at a point."""
    q = Point(x, z); return max((plane(t, x, z) for _, t in m.paving if min(p[0] for p in t) <= x <= max(p[0] for p in t) and min(p[2] for p in t) <= z <= max(p[2] for p in t) and Polygon([(p[0], p[2]) for p in t]).buffer(.001).contains(q)), default=ground(x, z))


def plot_z(x):
    """Z of the plot line (inner edge of the ring-road pavement) at x."""
    return CAMPUS.intersection(LineString([(x, 100), (x, 175)])).bounds[3]


def along(path, step=None):
    """Points of an open path with unit direction: (x, z, ux, uz, distance)."""
    p = dens(path, step) if step else path; out, s = [], 0
    for i, a in enumerate(p):
        u = _u(p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]); s += hypot(a[0] - p[i - 1][0], a[1] - p[i - 1][1]) if i else 0; out.append((a[0], a[1], u[0], u[1], s))
    return out


def _u(a, b):
    L = hypot(b[0] - a[0], b[1] - a[1]) or 1e-9; return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


def toward(path, dx, dz):
    """Order an open path so that its outward side (kit convention) looks along dx, dz."""
    s = sum((b[1] - a[1]) * dx - (b[0] - a[0]) * dz for a, b in zip(path, path[1:])); return list(path) if s > 0 else list(path)[::-1]


num = lambda f: f if callable(f) else (lambda x, z: f)


def sheet(m, key, path, lo, hi, d=0.0):
    """Vertical skin on the outward side of an open path; lo and hi may be functions of x, z."""
    lo, hi = num(lo), num(hi); q = shifted(path, d) if d else path
    for a, b, A, B in zip(q, q[1:], path, path[1:]): m.quad(key, (a[0], lo(*A), a[1]), (a[0], hi(*A), a[1]), (b[0], hi(*B), b[1]), (b[0], lo(*B), b[1]))


def shifted(path, d):
    out = []
    for i, b in enumerate(path):
        u = _u(path[i - 1], b) if i else _u(b, path[1]); v = _u(b, path[i + 1]) if i < len(path) - 1 else u
        n1, n2 = (u[1], -u[0]), (v[1], -v[0]); k = max(1 + n1[0] * n2[0] + n1[1] * n2[1], .3); out.append((b[0] + d * (n1[0] + n2[0]) / k, b[1] + d * (n1[1] + n2[1]) / k))
    return out


def wall(m, key, path, w, lo, hi, cap=None, over=0.0, capth=.08, ends=True):
    """Free-standing wall: outward face on the path, thickness w behind it, optional coping."""
    lo, hi = num(lo), num(hi); back = shifted(path, -w)
    sheet(m, key, path, lo, hi)
    for a, b, A, B in zip(back, back[1:], path, path[1:]): m.quad(key, (b[0], lo(*B), b[1]), (b[0], hi(*B), b[1]), (a[0], hi(*A), a[1]), (a[0], lo(*A), a[1]))
    c, d = (shifted(path, over), shifted(path, -w - over)) if cap else (path, back); t = capth if cap else 0; k = cap or key
    for i in range(len(path) - 1):
        ya, yb = hi(*path[i]) + t, hi(*path[i + 1]) + t; m.quad(k, (c[i][0], ya, c[i][1]), (d[i][0], ya, d[i][1]), (d[i + 1][0], yb, d[i + 1][1]), (c[i + 1][0], yb, c[i + 1][1]))
        if cap:
            m.quad(k, (c[i][0], ya - t, c[i][1]), (c[i][0], ya, c[i][1]), (c[i + 1][0], yb, c[i + 1][1]), (c[i + 1][0], yb - t, c[i + 1][1]))
            m.quad(k, (d[i + 1][0], yb - t, d[i + 1][1]), (d[i + 1][0], yb, d[i + 1][1]), (d[i][0], ya, d[i][1]), (d[i][0], ya - t, d[i][1]))
    if ends:
        for i, s in ((0, 1), (-1, -1)):
            a, b, A = path[i], back[i], path[i]; q = [(b[0], lo(*A), b[1]), (b[0], hi(*A) + t, b[1]), (a[0], hi(*A) + t, a[1]), (a[0], lo(*A), a[1])]; m.quad(key, *(q if s > 0 else q[::-1]))


def collide(m, path, w, lo, hi):
    """Boxes along a wall for players."""
    lo, hi = num(lo), num(hi)
    for a, b in zip(path, path[1:]):
        if hypot(b[0] - a[0], b[1] - a[1]) < .3: continue
        c, d = shifted([a, b], -w); m.collider([a, b, d, c], round(min(lo(*a), lo(*b)), 2), round(max(hi(*a), hi(*b)), 2))


def coarse(path, tol=.25): return list(LineString(path).simplify(tol).coords)


def slabs(m, key, path, lo, hi, run=1.2, course=.6, d=.035, w=.022):
    """Stack-bond joints on a slate wall: thin lines a little in front of the face."""
    lo, hi = num(lo), num(hi); L = LineString(path); n = max(1, int(L.length / run)); P = lambda s: L.interpolate(s).coords[0]
    y1 = max(hi(*p) for p in path); y0 = min(lo(*p) for p in path)
    for i in range(1, n):
        s = i * L.length / n; a, b = P(s - w / 2), P(s + w / 2); q = shifted([a, b], d); c = P(s)
        if hi(*c) - lo(*c) > .1: m.quad(key, (q[0][0], lo(*c), q[0][1]), (q[0][0], hi(*c), q[0][1]), (q[1][0], hi(*c), q[1][1]), (q[1][0], lo(*c), q[1][1]))
    y = y1 - course; f = shifted(path, d)
    while y > y0:
        for a, b, A, B in zip(f, f[1:], path, path[1:]):
            if min(hi(*A), hi(*B)) > y + .02 and max(lo(*A), lo(*B)) < y: m.quad(key, (a[0], y, a[1]), (a[0], y + w, a[1]), (b[0], y + w, b[1]), (b[0], y, b[1]))
        y -= course


def leaf(m, g, c, core, w):
    """Small loose triangle standing off a clipped surface, facing away from the plant's core."""
    n = np.subtract(c, core); n = n / (np.linalg.norm(n) or 1); a = np.cross(n, (0.3, 1, .2)); a /= np.linalg.norm(a) or 1; b = np.cross(n, a); t = g.uniform(0, tau); o = np.add(c, n * .035)
    A = [tuple(o + (a * cos(t + k) + b * sin(t + k)) * w * g.uniform(.7, 1.3) + n * j) for k, j in ((0, .07), (2.1, 0), (4.2, 0))]
    m.tri("Leaf" if g.random() < .6 else "LeafDark", *(A if np.dot(np.cross(np.subtract(A[1], A[0]), np.subtract(A[2], A[0])), n) > 0 else (A[0], A[2], A[1])))


# ---- planting -----------------------------------------------------------------------------------------------------
def hedge(m, key, path, w, h, level, seed=1, rough=.06, step=.75, base=0.0):
    """Clipped hedge with slightly uneven shoulders and crown."""
    g = random.Random(seed); P = along(path, step); rows = []
    for x, z, ux, uz, s in P:
        y = level(x, z) + base; j = lambda k=1: g.uniform(-rough, rough) * k; n = (uz, -ux); e = .35 if s == 0 or s == P[-1][4] else 0
        x += ux * (e if s == 0 else -e) * 0; row = []
        for o, v in ((-.5, 0), (-.53, .5), (-.45, .93), (0, 1.0), (.45, .93), (.53, .5), (.5, 0)): row.append((x + n[0] * (o * w + j()) + ux * j(), y + h * v + (j() if v else 0), z + n[1] * (o * w + j()) + uz * j()))
        rows.append(row)
    m.surface(key, rows, flip=True)
    for r, s in ((rows[0], 1), (rows[-1], -1)):
        for a, b in zip(r[:-1], r[1:]):
            c = r[0]; m.tri(key, *((c, a, b) if s < 0 else (c, b, a)))
    if key == "Hedge":                                                 # loose leaf tips on crown and sides
        for q in range(int(P[-1][4] * (22 + 16 * h))):
            i = g.randrange(len(rows) - 1); f = g.random(); k = g.randrange(6); v = g.random(); c = [lerp(lerp(rows[i][k][n], rows[i + 1][k][n], f), lerp(rows[i][k + 1][n], rows[i + 1][k + 1][n], f), v) for n in range(3)]; leaf(m, g, c, (lerp(P[i][0], P[i + 1][0], f), c[1] - .3, lerp(P[i][1], P[i + 1][1], f)), .075)


def bush(m, key, x, y, z, r, h=None, seed=0, n=9, k=5, rough=.05):
    """Clipped ball or loose shrub: a dented sphere standing on the ground."""
    g = random.Random(f"{seed}{x:.1f}{z:.1f}"); h = h or 2 * r; rows = []; a0 = g.uniform(0, 1); n, k = (max(n, 11), max(k, 6)) if key == "Hedge" and r > .4 else (n, k)
    for i in range(k):
        v = .04 + .84 * (.5 - .5 * cos(pi * (i + .35) / k)); rr = r * sqrt(max(.05, 1 - ((v - .46) / .56) ** 2)); yy = y + (h * v if i else -.03)
        rows.append([(x + rr * (1 + g.uniform(-rough, rough)) * cos((q + a0 + i * .5) * tau / n), yy + (g.uniform(-rough, rough) * h * .4 if i else 0), z + rr * (1 + g.uniform(-rough, rough)) * sin((q + a0 + i * .5) * tau / n)) for q in range(n)])
    m.surface(key, rows, closed_u=True, flip=True); top = (x + g.uniform(-.06, .06) * r, y + h, z)
    for q in range(n): m.tri(key, rows[-1][(q + 1) % n], rows[-1][q], top)
    if key == "Hedge" and r > .4:
        for q in range(int(90 * r)): i, k_ = g.randrange(1, k), g.randrange(n); p, o = rows[i][k_], rows[i][(k_ + 1) % n]; f = g.random(); leaf(m, g, [lerp(p[d], o[d], f) for d in range(3)], (x, y + h * .45, z), .065)


def ivy(m, path, lo, hi, seed=1, d=.14, cell=.62, dense=16):
    """Climbing plants on a wall: a dented leaf skin covered with small leaves."""
    g = random.Random(seed); P = along(path, cell); lo, hi = num(lo), num(hi); rows = max(2, round((hi(*path[0]) - lo(*path[0])) / cell)); J = lambda a: g.uniform(-a, a); G_ = []
    for j in range(rows + 1):
        row = []
        for i, (x, z, ux, uz, s) in enumerate(P):
            y0, y1 = lo(x, z), hi(x, z); e = .02 if i in (0, len(P) - 1) else d + J(.1); y = lerp(y0, y1, j / rows) + (J(.14) if 0 < j else 0); row.append((x + uz * e + ux * J(.1), y, z - ux * e + uz * J(.1)))
        G_.append(row)
    m.surface("LeafDark", G_, flip=True)
    L = LineString(path); H = hi(*path[0]) - lo(*path[0])
    for q in range(int(L.length * H * dense)):                         # small leaves, two close greens
        s = g.uniform(.12, max(.13, L.length - .12)); c = L.interpolate(s).coords[0]; a, b = L.interpolate(max(0, s - .1)).coords[0], L.interpolate(min(L.length, s + .1)).coords[0]; u = _u(a, b); y = lerp(lo(*c), hi(*c), g.uniform(.01, 1)); w = g.uniform(.06, .13); o = d + g.uniform(.08, .17); t = g.uniform(0, tau)
        A = [(c[0] + u[0] * w * cos(t + k) + u[1] * (o - (.07 if k else 0)), y + w * sin(t + k), c[1] + u[1] * w * cos(t + k) - u[0] * (o - (.07 if k else 0))) for k in (0, 2.0, 4.2)]
        nrm = np.cross(np.subtract(A[1], A[0]), np.subtract(A[2], A[0])); m.tri("Leaf" if q % 5 == 0 else "Hedge", *(A if nrm[0] * u[1] - nrm[2] * u[0] > 0 else (A[0], A[2], A[1])))


def cone(m, key, x, y, z, r, h, n=8, seed=0):
    g = random.Random(f"{seed}{x:.1f}{z:.1f}"); rows = [[(x + r * f * (1 + g.uniform(-.09, .09)) * cos(q * tau / n), y + h * v, z + r * f * (1 + g.uniform(-.09, .09)) * sin(q * tau / n)) for q in range(n)] for f, v in ((.8, 0), (1, .18), (.62, .6))]
    m.surface(key, rows, closed_u=True, flip=True)
    for q in range(n): m.tri(key, rows[-1][(q + 1) % n], rows[-1][q], (x, y + h, z))


def tuft(m, key, x, y, z, r, h, seed=0, n=7):
    """Ornamental grass: a spray of narrow leaves seen from both sides."""
    g = random.Random(f"{seed}{x:.2f}{z:.2f}")
    for q in range(n):
        a = (q + g.random() * .7) * tau / n; c, s = cos(a), sin(a); w = .07 + r * .12; hh = h * g.uniform(.75, 1.1); b0, b1 = (x - s * w, y, z + c * w), (x + s * w, y, z - c * w); mid = (x + c * r * .5, y + hh * .8, z + s * r * .5); tip = (x + c * r * 1.05, y + hh * .72, z + s * r * 1.05)
        for t in ((b0, b1, mid), (b1, b0, mid)): m.tri(key, *t)
        e0, e1 = (mid[0] - s * w * .5, mid[1], mid[2] + c * w * .5), (mid[0] + s * w * .5, mid[1], mid[2] - c * w * .5)
        for t in ((e0, e1, tip), (e1, e0, tip)): m.tri(key, *t)


def scatter(poly, pitch, seed, margin=.25):
    g = random.Random(seed); q = Polygon(poly).buffer(-margin) if not hasattr(poly, "geom_type") else poly.buffer(-margin); out = []
    for p in polys(q):
        x0, z0, x1, z1 = p.bounds; prepare(p)
        for i in range(int((x1 - x0) / pitch) + 1):
            for j in range(int((z1 - z0) / pitch) + 1):
                x, z = x0 + (i + g.uniform(.15, .85)) * pitch, z0 + (j + g.uniform(.15, .85)) * pitch
                if p.contains(Point(x, z)): out.append((x, z))
    return out


def cover(m, key, poly, level, h=.35, seed=3, step=.9, base=.0):
    """Low uneven ground cover filling a bed: a bumpy blanket that falls to the soil at its edge."""
    P = poly if hasattr(poly, "geom_type") else Polygon(poly); B = P.boundary
    def lift(x, z):
        n = random.Random(f"{seed}{x:.2f},{z:.2f}").uniform(-.28, .22); return base + h * (min(1, B.distance(Point(x, z)) / .3) * (1 + n) if B.distance(Point(x, z)) > .02 else .35)
    carpet(m, key, P, level, lift, step); skirt(m, key, P, level, 0, base + h * .35)


def flowers(m, key, poly, level, base=0.0, seed=5):
    """Dense low flower bed: a fine uneven blanket in the flower colour with green showing at its edge."""
    P = poly if hasattr(poly, "geom_type") else Polygon(poly); cover(m, "Hedge", P, level, .16, seed, 1.2, base); cover(m, key, P.buffer(-.16), level, .27, seed + 1, .42, base)


# ---- furniture ----------------------------------------------------------------------------------------------------
def rail(m, path, level, h=1.05, base=0.0, top=True):
    """Frameless glass balustrade with a slim metal edge, visible from both sides."""
    lv = lambda x, z: level(x, z) + base; up = lambda x, z: lv(x, z) + h
    for p in (path, path[::-1]): sheet(m, "Clear", p, lv, up)
    if top:
        for a, b in zip(path, path[1:]): m.beam("Steel", (a[0], up(*a), a[1]), (b[0], up(*b), b[1]), .05, .04, False)


def mast(m, x, z, y, h=5.6, heads=3, yaw=0.0, key="Pole"):
    """Slim blue-black campus light column: short cube spotlights stacked on both sides near the top."""
    m.prism(key, obb(x, z, .17, .17, yaw), y, y + h); c, d = cos(radians(yaw)), sin(radians(yaw))
    for i in range(heads):
        for s in (-1, 1): yy = y + h - .28 - i * .36 - (.18 if s > 0 else 0); m.prism(key, obb(x + c * .16 * s, z + d * .16 * s, .17, .15, yaw), yy - .11, yy + .11, bottom=True)


def streetlamp(m, x, z, y, dx=0, dz=1, h=10.0, arm=2.4):
    """Galvanised tapered column with a single arm toward the road."""
    m.tube("Steel", [(x, y, z), (x, y + 1.2, z), (x, y + h - 1.3, z), (x + dx * arm * .8, y + h, z + dz * arm * .8)], [.12, .1, .06, .045], 7, False); m.beam("Steel", (x + dx * arm * .72, y + h - .02, z + dz * arm * .72), (x + dx * (arm + .5), y + h + .12, z + dz * (arm + .5)), .3, .11)
    m.prism("Steel", obb(x, z, .4, .4), y, y + .05)


def hydrant(m, x, z, y):
    m.prism("Granite", circle(x, z, .2, 8), y, y + .1); m.lathe("Red", x, z, [(.13, y + .1), (.1, y + .22), (.1, y + .62), (.15, y + .66), (.13, y + .78), (.02, y + .88)], 9); m.beam("Red", (x - .2, y + .6, z), (x + .2, y + .6, z), .13)


def bollard(m, x, z, y, h=.95, r=.1, key="Steel", band=None):
    m.tube(key, [(x, y, z), (x, y + h, z)], r, 9)
    if band: m.lathe(band, x, z, [(r + .012, y + h * .78), (r + .012, y + h * .93)], 9)


def boom(m, x, z, y, dx, dz, L, key="White", post="Pole", h=1.05, lift=0.0, bands="Red"):
    """Barrier cabinet with its arm, banded in two colours."""
    m.prism(post, obb(x, z, .34, .34, degrees(atan2(dz, dx))), y, y + h); n = max(3, round(L / .8))
    for i in range(n): a, b = (.2 + (L - .2) * i / n), (.2 + (L - .2) * (i + 1) / n); m.beam(bands if i % 2 else key, (x + dx * a, y + .92 + lift * a, z + dz * a), (x + dx * b, y + .92 + lift * b, z + dz * b), .07, .1, i in (0, n - 1))


def flagpole(m, x, z, y, h=11.5, flag=None, yaw=20.0, plinth=True):
    if plinth: m.prism("White", obb(x, z, .55, .55), y, y + .08)
    m.tube("Steel", [(x, y, z), (x, y + h * .5, z), (x, y + h, z)], [.1, .08, .045], 9, False); m.lathe("Steel", x, z, [(.05, y + h), (.1, y + h + .08), (.01, y + h + .18)], 8)
    if flag:
        c, s = cos(radians(yaw)), sin(radians(yaw)); P = lambda u, v, o=0: (x + c * u - s * (.16 * sin(u * 2.6) + o), y + h - .25 - v - .12 * u, z + s * u + c * (.16 * sin(u * 2.6) + o)); n = 5
        for i in range(n):
            a, b = .06 + 2.3 * i / n, .06 + 2.3 * (i + 1) / n; q = [P(a, 1.5), P(b, 1.5), P(b, 0), P(a, 0)]; m.quad(flag, *q); m.quad(flag, *q[::-1])
        if flag == "Red":                                              # crescent and star
            for o, sgn in ((.03, 1), (-.03, -1)):
                O, I = [(.86 + .36 * cos(t), .75 + .36 * sin(t)) for t in np.linspace(.62, tau - .62, 9)], [(.95 + .29 * cos(t), .75 + .29 * sin(t)) for t in np.linspace(.78, tau - .78, 9)]
                for a, b, c_, d in zip(O, O[1:], I[1:], I): q = [P(*a, o), P(*b, o), P(*c_, o), P(*d, o)]; m.quad("White", *(q if sgn < 0 else q[::-1]))
                S = [(1.38 + r * cos(k * pi / 5), .75 + r * sin(k * pi / 5)) for k, r in enumerate([.18, .075] * 5)]
                for a, b in zip(S, S[1:] + S[:1]): q = [P(1.38, .75, o), P(*a, o), P(*b, o)]; m.tri("White", *(q if sgn < 0 else q[::-1]))


def tub(m, x, z, y, s=1.15, h=1.0, kind="Slim", scale=1.0, key="White"):
    """White cube planter with its tree."""
    r = obb(x, z, s, s); m.loft(key, [(y, offset(r, -.05)), (y + h, r)], top=False); m.flat(key, r, y + h, True, [offset(r, -.1)[::-1]]); m.flat("Soil", offset(r, -.1), y + h - .06); m.tree(kind, x, y + h - .06, z, scale); m.collider(r, y, y + h)


def hut(m, ring, y, h, body="Hut", glass="HutGlass", win=(.45, .8), eave=.55, band=True, sides=None, joints=1.5):
    """Guard house: metal panels, dark window band, two stacked fascias with a white band between."""
    m.wall(body, ring, y, y + h - .75); m.prism("Granite", offset(ring, .06), y - .3, y + .12)
    for i, e in enumerate(edges(ring)):
        if sides is None or i in sides:
            a, b = y + h * win[0] - .2, y + h * win[1] - .35; m.rib("Pole", e, .35, e.L - .35, a - .06, b + .06, 0, .03, "flrtb"); n = max(1, round(e.L / 2.2))
            for k in range(n): w = (e.L - .7) / n; m.panel(glass, e, .35 + k * w + .04, .35 + (k + 1) * w - .04, a, b, .065)
        for t in bays(e.L, joints)[1:-1]: m.panel("Pole", e, t - .012, t + .012, y + .15, y + h * win[0] - .3, .031)
    t = y + h - .75
    m.moulding(body, ring, [(-.05, t - .02), (eave * .6, t + .05), (eave * .6, t + .28), (.1, t + .28)])
    if band: m.wall("White", offset(ring, eave * .38), t + .28, t + .5)
    m.moulding(body, ring, [(eave * .3, t + .5), (eave, t + .52), (eave, t + .85), (eave - .12, t + .85)]); m.flat("HutRoof", offset(ring, eave - .1), t + .83)
    m.collider(ring, y - .1, y + h)


def shed(m, ring, y, h, body, trim, roof, joints=1.9):
    """Plain panelled service box with corner trims and an oversailing flat cap."""
    m.wall(body, ring, y - .3, y + h - .4)
    for e in edges(ring):
        for t in (0, e.L): m.rib(trim, e, max(0, t - .45), min(e.L, t + .45), y - .3, y + h - .4, 0, .05, "flr")
        for t in bays(e.L, joints)[1:-1]: m.panel(trim, e, t - .015, t + .015, y, y + h - .4, .032)
    m.moulding(trim, ring, [(-.05, y + h - .42), (.35, y + h - .4), (.35, y + h - .05), (.5, y + h - .05), (.5, y + h + .22), (.3, y + h + .22)]); m.flat(roof, offset(ring, .32), y + h + .2); m.collider(ring, y - .1, y + h)


def slat_fence(m, path, level, h=2.1, pitch=.37, turn=8.0, kerb=None):
    """Free-standing vertical blades set at an angle: timber brown on one side, pale grey on the other."""
    L = LineString(path); n = int(L.length / pitch)
    for i in range(n + 1):
        s = i * L.length / n; x, z = L.interpolate(s).coords[0]; a, b = L.interpolate(max(0, s - .2)).coords[0], L.interpolate(min(L.length, s + .2)).coords[0]
        yaw = degrees(atan2(b[1] - a[1], b[0] - a[0])) + 90 - turn; y = level(x, z); r = obb(x, z, .27, .1, yaw)
        for e in edges(r): m.panel("Timber" if e.L > .2 else "Pale", e, 0, e.L, y, y + h)
        m.flat("Pale", r, y + h)
    if kerb: wall(m, "White", path, .3, lambda x, z: level(x, z) - .1, lambda x, z: level(x, z) + kerb)
    for a, b in zip(path, path[1:]): u = _u(a, b); m.collider([(a[0] - u[1] * .15, a[1] + u[0] * .15), (a[0] + u[1] * .15, a[1] - u[0] * .15), (b[0] + u[1] * .15, b[1] - u[0] * .15), (b[0] - u[1] * .15, b[1] + u[0] * .15)], level(*a), level(*a) + h)


def mesh_fence(m, path, level, h=2.4):
    """Black welded-mesh fence: posts, wires as thin double-sided lines."""
    for x, z, *_ in along(path, 2.5): y = level(x, z); m.prism("Pole", obb(x, z, .07, .07), y, y + h + .05)
    for a, b in zip(path, path[1:]):
        ya, yb = level(*a), level(*b); L = hypot(b[0] - a[0], b[1] - a[1])
        for k in range(9): y = .12 + (h - .2) * k / 8; [m.quad("Pole", (p[0], yp + y, p[1]), (p[0], yp + y + .022, p[1]), (q[0], yq + y + .022, q[1]), (q[0], yq + y, q[1])) for p, q, yp, yq in ((a, b, ya, yb), (b, a, yb, ya))]
        n = int(L / .34)
        for i in range(1, n):
            f = i / n; x, z, y = lerp(a[0], b[0], f), lerp(a[1], b[1], f), lerp(ya, yb, f); u = _u(a, b)
            for s in (-1, 1): m.quad("Pole", (x - u[0] * .009 * s, y + .05, z - u[1] * .009 * s), (x - u[0] * .009 * s, y + h, z - u[1] * .009 * s), (x + u[0] * .009 * s, y + h, z + u[1] * .009 * s), (x + u[0] * .009 * s, y + .05, z + u[1] * .009 * s))


def stripe(m, path, level, w=.12, key="White", lift=.04, on=None, off=0.0):
    """Painted line on the ground; on/off makes it dashed."""
    L = LineString(path); s = 0
    while s < L.length - .05:
        e = min(L.length, s + (on or L.length)); mark(m, key, substring(L, s, e).buffer(w / 2, cap_style=2, join_style=2), lift); s = e + off


def arrow(m, x, z, dx, dz, level, L=2.6):
    P = lambda a, b: (x + dx * a - dz * b, z + dz * a + dx * b); mark(m, "White", Polygon([P(-L / 2, -.08), P(-L / 2, .08), P(L * .1, .08), P(L * .1, .3), P(L / 2, 0), P(L * .1, -.3), P(L * .1, -.08)]))


def zebra(m, x0, x1, level, depth=2.9):
    """White bars across a gate mouth, just inside the plot line and running in the direction of travel."""
    for x in np.arange(x0 + .05, x1 - .45, 1.0): mark(m, "White", Polygon([(x, plot_z(x) - .55 - depth), (x + .5, plot_z(x + .5) - .55 - depth), (x + .5, plot_z(x + .5) - .55), (x, plot_z(x) - .55)]))


def joints(m, geom, level, pitch=(2.4, 1.2), yaw=0.0, key="JointLine", w=.03, lift=.03):
    """Open joints of a slab paving as hairlines just above it."""
    from shapely.affinity import rotate as turn
    c = geom.centroid; q = turn(geom, -yaw, origin=c)
    x0, z0, x1, z1 = q.bounds; L = [LineString([(x0 + i * pitch[0], z0 - 1), (x0 + i * pitch[0], z1 + 1)]) for i in range(1, int((x1 - x0) / pitch[0]) + 1)] + [LineString([(x0 - 1, z0 + i * pitch[1]), (x1 + 1, z0 + i * pitch[1])]) for i in range(1, int((z1 - z0) / pitch[1]) + 1)]
    prepare(q)
    for l in L:
        for g in getattr(l.intersection(q), "geoms", [l.intersection(q)]):
            if g.geom_type == "LineString" and g.length > .4: stripe(m, list(turn(g, yaw, origin=c).coords), level, w, key, lift)


def soffit_lights(m, poly, y, n, seed, key="Lit", L=1.5, yaw=None):
    g = random.Random(seed); P = scatter(poly, sqrt(poly.area / n), seed, .6)
    for x, z in P: r = obb(x, z, L, .09, yaw if yaw is not None else g.choice((25, 25, 25, 90))); m.flat(key, r, y - .03, False)


def lozenges(m, path, top, foot, pitch=2.7, w=1.9, h=3.3, drop=.3, skip=lambda x, z: False):
    """Raised pale diamonds, each on a larger shaded one (the folded panels), and the panel joints between them.
    Every piece is cut at the bends of the wall, so it keeps its distance from it."""
    L = LineString(path); n = round(L.length / pitch); p = L.length / n; top, foot = num(top), num(foot); S = [L.project(Point(q)) for q in path]; S[0], S[-1] = 0, L.length; at = lambda s: L.interpolate(min(max(s, 0), L.length)).coords[0]
    F = {d: shifted(path, d) for d in (.03, .055, .095)}
    def lay(key, g, d):
        for i, (s0, s1) in enumerate(zip(S, S[1:])):
            for c in polys_(g.intersection(box(s0, -50, s1, 50)), 1e-4):
                f = lambda s: (s - s0) / (s1 - s0); a, b = F[d][i], F[d][i + 1]; R = [(lerp(a[0], b[0], f(s)), y, lerp(a[1], b[1], f(s))) for s, y in ringof(c.exterior.normalize())]; nx, nz = b[1] - a[1], a[0] - b[0]
                for j in range(1, len(R) - 1): q = (R[0], R[j], R[j + 1]); v = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m.tri(key, *(q if v[0] * nx + v[2] * nz > 0 else q[::-1]))
    above = Polygon([(s, foot(*at(s))) for s in np.linspace(0, L.length, 120)] + [(L.length, 40), (0, 40)])
    rhomb = lambda s, y0, y1, a: Polygon([(s - a, (y0 + y1) / 2), (s, y0), (s + a, (y0 + y1) / 2), (s, y1)]).intersection(above)
    for i in range(n):
        s = (i + .5) * p; x, z = at(s); T = top(x, z)
        if skip(x, z): continue
        lay("Shade", rhomb(s, T - drop - h - .33, T - drop + .33, w / 2 + .33), .055); lay("Diamond", rhomb(s, T - drop - h, T - drop, w / 2), .095)
    for i in range(1, n):
        s = i * p; x, z = at(s); y0, y1 = foot(x, z), top(x, z) - .05
        if y1 - y0 > .1: lay("Shade", box(s - .012, y0, s + .012, y1), .03)


def materials(m, extra):
    M = dict(
        Slab=("Pavement", (178, 178, 172)), Cream=("Pavement", (192, 181, 164)), Setts=("Cobblestone", (122, 124, 129)), PaleSetts=("Cobblestone", (190, 189, 183)), Asphalt=("Asphalt", (112, 112, 114)), Granite=("Granite", (82, 84, 88)),
        Slate=("Slate", (80, 86, 91)), SlateLine=("SmoothPlastic", (56, 60, 65)), Burgundy=("Pavement", (124, 88, 84)), Grass=("Grass", (100, 124, 62)), Hedge=("LeafyGrass", (50, 72, 38)), Leaf=("LeafyGrass", (57, 80, 43)), LeafDark=("LeafyGrass", (43, 63, 33)), Bloom=("LeafyGrass", (158, 50, 44)), Drive=("Concrete", (180, 173, 161)), Navy=("Metal", (50, 58, 72)), Column=("Concrete", (174, 169, 158)), Gold=("LeafyGrass", (148, 142, 56)), Cover=("LeafyGrass", (94, 58, 52)), Soil=("Ground", (92, 74, 58)),
        Red=("SmoothPlastic", (192, 38, 36)), Precast=("Concrete", (180, 173, 167)), Shade=("Concrete", (162, 155, 149)), Diamond=("Concrete", (208, 203, 193)), White=("SmoothPlastic", (236, 237, 235)), Bronze=("Metal", (124, 102, 64)), Slat=("WoodPlanks", (96, 78, 56)),
        JointLine=("SmoothPlastic", (128, 125, 118)), Hut=("Metal", (124, 126, 116)), HutRoof=("Concrete", (150, 150, 146)), HutGlass=("Glass", (40, 50, 50)), Steel=("Metal", (176, 180, 182)), Pole=("Metal", (46, 51, 60)), Timber=("Wood", (118, 80, 56)), Pale=("Metal", (192, 192, 187)), Render=("Concrete", (150, 150, 153)), Shutter=("Metal", (206, 200, 186)))
    for k in extra: mat, c = M[k]; m.mat(k, mat, c, smooth=50 if k in ("Hedge", "Gold", "Cover", "Bloom") else 0)
    m.mat("Clear", "Glass", (150, 180, 172), .04, .8, shadow=False)
    if "HutGlass" in extra: m.mats["HutGlass"]["reflectance"] = .18
    m.mat("Lit", "Neon", (255, 240, 210)); m.mat("Void", "SmoothPlastic", (52, 53, 55))


# ======================================================================================================================
# GroundSW1: slate wall end, lozenge walls, F's lawn, garden plaza, court, D's garden, street under the plaza
# ======================================================================================================================
def west():
    m = Model("GroundSW1")
    materials(m, "Slab Cream Setts PaleSetts Asphalt Granite Slate SlateLine Burgundy Grass Hedge Gold Soil Red Precast Shade Diamond White Bronze Slat Hut HutRoof HutGlass Steel Pole Timber Pale Render Shutter JointLine Leaf LeafDark Bloom Drive Cover".split())
    X0, X1 = -385.0, -137.0; pod = PLAN["DEF"].buffer(-1.9)
    frame = CAMPUS.intersection(box(X0, 40, X1, 175)); court = box(-342, 55, -189.75, 140)

    # ---- the two lozenge walls and what lies between them
    up = spline([(-391.5, 101), (-390, 104), (-384, 124), (-371.5, 145.2), (-357.5, 150), (-344, 147), (-328, 140), (-312.5, 134), (-306, 132.6)], 6)
    cutx = lambda path: ringless(LineString(path).intersection(box(X0, 0, X1, 200)))
    upper = toward(cutx(up), 0, 1)
    low_ = spline([(-395, 156.6), (-385, 157.6), (-370, 158.1), (-355, 157.3), (-340, 155.9), (-325, 155.6), (-313, 156.2)], 5); lower = toward(cutx(low_), 0, 1)
    ramp_t = lambda x: smooth((x + 366) / 56)
    prom = lambda x, z: lerp(-3.4, ground(x, z), .5 * ramp_t(x) + .5 * min(1, max(0, (x + 366) / 56)))      # promenade, then ramp down to the garden plaza
    ltop = lambda x, z: prom(x, z) + lerp(1.0, .35, smooth((x + 330) / 16))
    terr = Polygon([p for p in up if p[0] > X0 - 5] + [(-306, 131.2), (-331, 131.0), (-339.4, 127.8), (-345, 120), (-357, 122), (-380, 100)]).intersection(box(X0, 40, X1, 175)).difference(DECK)
    split = [(-341.5, 146.2), (-341.2, 151.6), (-330, 150.4), (-318, 150.4), (-309.5, 150.7)]                     # retaining wall between ramp and garden pocket
    band = Polygon(cutx(up) + [(-305, 131), (-300, 140), (-300, 156.2)] + cutx(low_)[::-1]).buffer(0)
    pocket = Polygon([(-341.5, 145.5), (-341.3, 151.6), (-330, 150.4), (-309.5, 150.7), (-300, 150.7), (-300, 120), (-341.5, 120)])
    promenade = band.difference(pocket).difference(box(-309.5, 0, 0, 200)).difference(terr).intersection(box(X0, 0, X1, 200))
    slate = [(X0, 160.55), (-352, 160.55)]; stop = lambda x, z: lerp(-7.4, -8.9, (x + 385) / 33)      # top of the slate wall
    shelf = Polygon([(X0, 160.6), (-352, 160.6), (-352, 157.1)] + [p for p in cutx(low_)[::-1] if p[0] < -352]).buffer(0)

    # F's lawn on top of the upper wall, level with the plaza
    T = Site(m, terr, lambda x, z: 0.0); edge = LineString(upper)
    T.lay("Precast", edge.buffer(.42), .32)
    wells = [obb(-352, 141.5, 7, 3.2), obb(-366.5, 134.5, 7, 3, 42)]
    for w in wells:
        T.lay("White", Polygon(w).buffer(.25, join_style=2).difference(Polygon(w)), .3, "White"); T.cut(Polygon(w)); m.wall("Render", w, -4, .3, inward=True); m.flat("Void", w, -4); r = offset(w, .12); rail(m, r + r[:1], lambda x, z: .3, .95)
    T.lay("Slab", Polygon([(-332, 131), (-306, 131.2), (-306, 132.6), (-324, 137), (-331, 135.5)]), .05); T.lay("Slab", DECK.buffer(1.3).intersection(terr), .05)
    beds = [("Bloom", obb(-359, 146.3, 5, 1.5, 6)), ("Gold", obb(-349.5, 146.4, 5, 1.4, -14)), ("Bloom", obb(-374.5, 133, 4.5, 1.4, 58)), ("Gold", obb(-339.5, 141.5, 4.5, 1.4, -24))]
    for k, r in beds: q = T.lay("Soil", Polygon(r), .1, "Granite"); flowers(m, k, q, lambda x, z: .1)
    T.fill("Grass"); skirt(m, "Soil", T.rest, lambda x, z: 0, -.1, 0)
    hedge(m, "Hedge", [p for p in shifted(upper, -.95) if p[0] > X0 + .4 and p[0] < -309], .7, .5, lambda x, z: 0, 11)
    for x, z in ((-381.5, 118.5), (-378.6, 123.8), (-374.9, 128.6), (-370.6, 133), (-366.2, 137.6), (-360.6, 141.6), (-354.6, 144.9), (-344.6, 143.6), (-338, 138.6), (-331.8, 138)): tub(m, x, z, .02, 1.1, .95, "Slim", .82)
    # upper wall: pale lozenges; east of X -343 a dark slate retaining wall with only a pale band above
    foot = lambda x, z: (prom(x, z) if x < -341.4 else ground(x, z)) - .25
    sheet(m, "Precast", upper, foot, .32); skirt(m, "Precast", edge.buffer(.42).intersection(terr), lambda x, z: 0, 0, .32)
    dtop = lambda x, z: max(prom(x, z), float(np.interp(x, [-350, -341, -325, -312.5, -306], [prom(-350, 148.6), -3.4, -2.7, -2.15, -2.05])))
    lozenges(m, upper, .3, lambda x, z: dtop(x, z) + .02 if x > -350 else foot(x, z), drop=.32, skip=lambda x, z: x > -319)
    dark = [p for p in dens(upper, 2) if p[0] > -350]
    sheet(m, "Slate", dark, foot, dtop, .1); D = shifted(dark, .1)
    for a, b in zip(dark, dark[1:]):
        c, d = shifted([a, b], .1); level_quad(m, "Slate", [(p[0], dtop(*q), p[1]) for p, q in ((a, a), (b, b), (d, b), (c, a))])
    slabs(m, "SlateLine", D, foot, dtop)
    rail(m, [p for p in shifted(upper, -.2) if p[0] > -333], lambda x, z: .32, .95)
    # the terrace's return above the drop-off, slate below a pale band
    back = toward([(-306, 132.6), (-306, 131.2), (-331, 131.0), (-339.6, 127.7)], .1, -1)
    sheet(m, "Slate", back, LOW - .25, -1.2); slabs(m, "SlateLine", back, LOW - .25, -1.2); sheet(m, "Precast", back, -1.2, .32, .06); wall(m, "Precast", shifted(back, .06), .32, 0, .32, ends=False); rail(m, shifted(back, -.1), lambda x, z: .32, .95)
    sheet(m, "Precast", toward([(-306.06, 132.7), (-306.06, 131.1)], 1, 0), LOW - 1, .32, .02)
    collide(m, coarse(upper), .5, -8.5, 1.2); collide(m, back, .4, -8, 1.2); m.colliders += [dict(ring=[[round(x, 2), round(z, 2)] for x, z in ccw(ringof(p.exterior))], y0=-.4, y1=0.05) for p in polys(terr.simplify(.3))]

    # promenade and ramp
    P = Site(m, promenade, prom)
    for r in ([(-391, 141), (-386.5, 138.6), (-381.6, 142.6), (-384.6, 145.6)], [(-380.7, 147.6), (-377.6, 146.8), (-374.6, 149.5), (-377, 150.6)]):
        g = Polygon(r).intersection(box(X0, 0, X1, 200)); q = P.lay("Slate", g.difference(g.buffer(-.28)), .55, "Slate"); q = P.lay("Soil", g, .45)
        for x, z in scatter(q, .62, 4, .12): tuft(m, "Gold", x, prom(x, z) + .45, z, .32, .5)
    long_ = Polygon(cutx(spline([(-392, 148.4), (-385, 151.2), (-378, 153.2), (-372.2, 154.6)], 4)) + cutx(spline([(-372.2, 155.4), (-378, 155.3), (-385, 154.2), (-392, 152.4)], 4))).buffer(0)
    P.lay("Slate", long_.difference(long_.buffer(-.28)), .7, "Slate"); q = P.lay("Soil", long_, .5)
    for i, (x, z) in enumerate(scatter(q, .85, 6, .1)): bush(m, ("Hedge", "Gold", "Hedge")[i % 3], x, prom(x, z) + .45, z, .42, .62, i, 7, 3, .16)
    q = P.fill("Slab"); joints(m, q.buffer(-.05), prom, (2.7, 1.35), 6)
    wall(m, "Precast", lower, .32, lambda x, z: min(prom(x, z), pave(x, z), (stop(x, z) if x < -352 else 0)) - .4, ltop)
    lozenges(m, lower, ltop, lambda x, z: (stop(x, z) - .15 if x < -352 else ground(x, z) - .02), drop=.75)
    collide(m, coarse(lower), .32, lambda x, z: ground(x, z) - 1, ltop)
    s = toward(dens(split[1:], 3), 0, -1); wall(m, "Slate", s, .3, lambda x, z: ground(x, z) - .3, lambda x, z: max(prom(x, z), ground(x, z)) + lerp(1, .3, smooth((x + 322) / 12)), "Precast", .03); slabs(m, "SlateLine", s, ground, lambda x, z: max(prom(x, z), ground(x, z)) + lerp(.95, .28, smooth((x + 322) / 12)))
    s = toward([(-341.5, 145.6), (-341.4, 151.7)], 1, 0); wall(m, "Slate", s, .3, lambda x, z: ground(x, z) - .3, lambda x, z: prom(x, z) + 1.0, "Precast", .03); slabs(m, "SlateLine", s, ground, lambda x, z: prom(x, z) + .95)
    collide(m, coarse(split), .3, -9.5, lambda x, z: prom(x, z) + 1)
    for x in (-383, -371, -358.5, -346): z = np.interp(x, [-385, -370, -355, -340], [156.4, 157, 156.2, 154.6]); mast(m, x, z - .4, prom(x, z), 5.6, 4, 15)
    for x, z in ((-335.5, 153.2), (-323, 153)): mast(m, x, z, prom(x, z), 5.6, 4)
    # slate wall on the pavement, shelf behind it
    S = Site(m, shelf, lambda x, z: stop(x, z) - .12); S.fill("Slab")
    s = toward(dens(slate, 6), 0, 1); wall(m, "Slate", s, .35, lambda x, z: pave(x, z) - .4, stop, "SlateLine", .04, .06); slabs(m, "SlateLine", s, pave, stop); collide(m, [slate[0], slate[1]], .35, -10.5, -6.6)
    sheet(m, "Slate", toward([(-351.98, 160.55), (-351.98, 157)], 1, 0), lambda x, z: pave(x, z) - .4, lambda x, z: stop(x, z) + .06)

    # ---- everything at street level
    street = box(-189.75, 88, -141.65, 113.7)                         # below the deck
    region = frame.difference(DECK.difference(court).difference(street)).difference(pod).difference(terr).difference(promenade).difference(shelf)
    G = Site(m, region, ground); g = ground
    ellipse = lambda x, z, a, b, n=28: Polygon([(x + a * cos(k * tau / n), z + b * sin(k * tau / n)) for k in range(n)])
    # second gate: street under the plaza
    tongue = Polygon([(-181, 140), (-182.6, 141.2), (-186.8, 150), (-187.8, 161), (-174.8, 161), (-178.2, 150), (-179.9, 141.2)])
    road2 = Polygon([(-188.4, 88), (-188.6, 143), (-190.5, 149), (-195, 154.5), (-202.5, 161), (-150, 161), (-158, 159.2), (-164.2, 155), (-168.6, 149.6), (-170.8, 143), (-171.2, 88)])
    G.rim("Granite", tongue, .22, .16); G.lay("Setts", tongue, .13)
    G.rim("Granite", road2.buffer(.25).difference(road2).intersection(box(-300, 113, 0, 158.8)), 5, .15)
    G.lay("Asphalt", road2)
    stripe(m, spline([(-171.6, 114), (-171.3, 143), (-169, 149.8), (-164.6, 154.7), (-158.4, 158.9)], 5), g, .14); stripe(m, spline([(-188.1, 114), (-188.1, 143), (-190.1, 149.2), (-194.7, 154.8), (-200.6, 159.6)], 5), g, .14)
    stripe(m, [(-179.9, 139), (-179.9, 90)], g, .12, on=2.5, off=2.5)
    for z in (134, 122): arrow(m, -184.2, z, 0, 1, g); arrow(m, -175.6, z, 0, -1, g)
    # gate road, junction, drop-off loop
    loop = ellipse(-316.4, 122.6, 11.3, 8.2); bed = ellipse(-316.4, 122.6, 5.9, 3.6)
    spur = LineString(spline([(-248, 108.3), (-272, 108.3), (-294, 108.3), (-301.5, 110.4), (-306.6, 115), (-308.6, 121)], 5)).buffer(3.0, cap_style=2)
    gate = Polygon([(-271.2, 161), (-271.2, 131.5), (-273.4, 128), (-274.2, 111.3), (-240.5, 111), (-240.5, 131), (-256.8, 131.2), (-259.8, 133.4), (-260.2, 161)])
    lane = unary_union([box(-241, 125.4, -225.9, 129.4), LineString(spline([(-249, 129.2), (-241, 129.2), (-237, 131.8), (-235.2, 136), (-233.6, 141), (-230.4, 144.2), (-225.9, 145)], 5)).buffer(2.3, cap_style=2)])
    north = Polygon([(-254.4, 74), (-249.4, 74), (-249.4, 112), (-254.4, 112)])
    isle = ellipse(-265.2, 123.9, 2.4, 2.4, 24)
    G.rim("White", isle, .25, .3); q = G.lay("Soil", isle, .25); hedge(m, "Gold", [(-266.7, 123.9), (-263.7, 123.9)], 2.4, .55, g, 5, .1, .5, .2); m.tree("Olive", -265.2, g(-265, 124) + .25, 123.9, .9)
    G.rim("Granite", bed, .25, .25); q = G.lay("Grass", bed, .16); hedge(m, "Hedge", [(-320.4, 122.6), (-312.4, 122.6)], 1.5, .6, g, 8, .07, .75, .15); m.tree("Magnolia", -316.4, LOW + .15, 121.2, .9)
    roads = unary_union([loop, spur, gate, lane, north, box(-277, 111.2, -273, 111.4)])
    G.rim("Granite", roads.buffer(.22).difference(roads).intersection(box(-330, 74, -225.5, 160.4)).difference(box(-341, 126.8, -330, 140)), 5, .14)
    G.lay("Asphalt", roads)
    stripe(m, [(-265.7, 160), (-265.7, 132)], g, .12); stripe(m, [(-270.6, 160), (-270.6, 132)], g, .1); stripe(m, [(-260.8, 160), (-260.8, 134)], g, .1)
    for z in (151, 139): arrow(m, -268.3, z, 0, -1, g); arrow(m, -263, z, 0, 1, g)
    stripe(m, [(-250, 129.3), (-243, 129.3)], g, .12, on=2, off=2); stripe(m, [(-272, 108.3), (-296, 108.3)], g, .1, on=2, off=2.5)
    # lawns
    lawnW = Polygon([(-296.2, 111.7), (-277.3, 111.7), (-275.6, 113.6), (-275.6, 128), (-284.6, 128), (-284.6, 130.9), (-305.4, 130.9), (-304.6, 126), (-304.4, 121.2), (-296.2, 121.2)])
    lawnT = Polygon([(-278, 79.6), (-278, 101.2), (-297.2, 101.2)])
    lawnC = Polygon([(-259.4, 135.6), (-240.7, 135.6), (-239, 140), (-237, 145), (-233, 147.8), (-226, 148.2), (-211.6, 148.2), (-215.4, 153), (-220, 159.2), (-259.4, 159.2)])
    lawnD = Polygon([(-237, 139.6), (-237, 129.65), (-228.6, 129.65), (-200.2, 129.6), (-200, 127.4), (-195, 122.8), (-192.4, 122.8), (-196, 128), (-199.4, 134), (-203, 140.4), (-206, 143.2), (-226, 143.2), (-234, 143.2)])
    lawnE = Polygon([(-170.4, 114.6), (-170.2, 143), (-168.2, 148.6), (-164.2, 151.8), (-158, 153.6), (-151.6, 154.8), (-151.6, 145.4), (-155, 142.2), (-155, 114.6)])
    house = ccw(rect(-259.6, -252.2, 139.4, 151.4)); HR = fillet(house, {i: 3.4 for i, p in enumerate(house) if p[0] < -256}, 6)
    kiosk1, kiosk2, long_roof = rect(-267.2, -258.8, 111.9, 117), rect(-253.8, -247.4, 121.8, 125.4), rect(-244.4, -240.4, 144.6, 158)
    flat = rect(-284, -275.8, 128.3, 130.7)
    shed1 = rect(-210.4, -206.4, 131.4, 138.2); plant = rect(-160.8, -155.2, 131.6, 141.8)
    for r in (HR, long_roof, shed1, plant, rect(-226, -211.6, 143.2, 146.8), rect(-226, -201.2, 125.6, 129.2), rect(-222.8, -217.6, 149.4, 152), kiosk1): G.cut(Polygon(r))
    for poly in (lawnW, lawnT, lawnC, lawnD): G.bed("Grass", poly, "Granite", .16, .16, .1)
    G.lay("Granite", LineString([(-170.2, 143), (-168.2, 148.6), (-164.2, 151.8), (-158, 153.8), (-151.6, 155)]).buffer(.13, cap_style=2), .3, "Granite")
    dropoff(m, G); verge(m, G, box(-151.6, 145.75, -137, 159.5), [(-146.8, -137.3)], [(-151.2, -145.4), (-144.8, -137.4)], (-149.6, -144.8, -140.4), returns=[(-151.1, 154.6, 157.9)])
    mound = lambda x, z: .9 * smooth(LineString([(-171, 100), (-170.2, 143), (-168.2, 148.6), (-164.2, 151.8), (-158, 153.8), (-130, 157.8)]).distance(Point(x, z)) / 14) * smooth(LineString([(-155.1, 112), (-155.1, 143), (-151.6, 145.5), (-151.6, 156)]).distance(Point(x, z)) / 3.5) + .12
    q = G.lay("Grass", lawnE, mound, step=4)
    G.lay("Setts", Polygon([(-171, 143), (-168.4, 149.6), (-164.4, 153.8), (-158, 158.2), (-155, 161), (-151.6, 161), (-151.6, 155), (-158, 154.2), (-168, 148.4)]))
    G.lay("Setts", Polygon([(-188.6, 121), (-188.8, 143), (-190.6, 149.2), (-195.2, 154.7), (-202.7, 161), (-223, 161), (-215.6, 153.4), (-207, 143.4), (-203, 140.6), (-199.4, 134.2), (-196, 128), (-192.4, 121)]))
    # garden plaza
    for r in (rect(-308.6, -296, 133, 148.8), rect(-290.6, -276.6, 135.6, 140.4), rect(-305, -296.4, 111.9, 121)): G.lay("Burgundy", Polygon(r), .01)
    for r in (rect(-290.6, -276.6, 141.4, 148.6), [(-291, 152.6), (-276.6, 152.6), (-276.6, 157.4), (-287.4, 157.4)], rect(-317.8, -312.2, 139.8, 149.6), [(-331.5, 146.2), (-322.5, 145), (-322.5, 148.8), (-331.5, 148.8)]): q = G.bed("Soil", r, "Granite", .3, .42, .32); garden_bed(m, r, g, .32)
    # court garden
    for x0, x1, z0, z1, k in ((-272.3, -270.2, 76, 102, "Grass"), (-258.8, -256.4, 76, 102, "Grass"), (-265.5, -262.8, 76, 102, "Slate"), (-270.2, -265.5, 76, 102, "Burgundy"), (-262.8, -258.8, 76, 102, "Burgundy")):
        q = Polygon(rect(x0, x1, z0, z1)).difference(Polygon(rect(-272.8, -269.2, 83.4, 89.2))).difference(Polygon(rect(-259.4, -255.8, 83.4, 89.2)))
        for p in polys(q): G.bed(k, p, "Granite" if k == "Grass" else None, .14, .14, .08 if k == "Grass" else .01)
    for r in (rect(-272.8, -269.2, 83.4, 89.2), rect(-259.4, -255.8, 83.4, 89.2), rect(-281.2, -278, 97.4, 101.2)): G.cut(Polygon(r)); m.prism("White", r, LOW - .2, LOW + 1); m.flat("Clear", offset(r, -.4), LOW + 1.05); m.collider(r, LOW, LOW + 1)
    G.lay("Setts", box(-270, 55, -262, 74)); G.lay("Cream", Polygon(rect(-277.8, -273, 74, 104.8)), .02)
    q = G.fill("Slab"); joints(m, q.intersection(box(-312, 131, -271.4, 160.6)).buffer(-.05), g, (2.0, 1.0)); joints(m, q.intersection(box(-246, 110, -190, 126)).buffer(-.05), g, (2.4, 1.2)); joints(m, q.intersection(box(-352, 156, -312, 160.6)).buffer(-.05), g, (1.2, .6))
    zebra(m, -271, -260.4, g); zebra(m, -201.5, -188.2, g); zebra(m, -174.4, -158.5, g, 2.2)

    # deck columns, walls and soffit over the street
    street_deck(m, g)
    # huts, sheds, covered ramps
    hut(m, rect(-185.4, -179.9, 149.7, 153.3), LOW + .45, 4.4, eave=.65)
    hut(m, kiosk1, LOW, 3.4, joints=2.1); hut(m, kiosk2, LOW, 3.1)
    shed(m, shed1, LOW, 3.6, "Render", "Hut", "HutRoof"); shed(m, flat, LOW, 2.7, "Render", "Hut", "HutRoof")
    for r, y in ((long_roof, LOW),): shed(m, r, g(-242, 150), 2.9, "Hut", "Hut", "White", 2.4)
    y = g(-256, 145); m.wall("White", HR, y - .4, y + 1.5); m.wall("White", offset(HR, -.35), y + .9, y + 1.5, inward=True); m.flat("White", HR, y + 1.5, True, [offset(HR, -.35)[::-1]]); m.flat("HutRoof", offset(HR, -.35), y + .95); m.collider(HR, y, y + 1.5)
    e = nearest(edges(house), -256, 151.4)                              # mosaic strip on the road side
    for j in range(3):
        for i in range(24): m.panel(("Slate", "Diamond", "Bronze", "Shade", "Burgundy", "Slate", "Gold")[(i * 5 + j * 3) % 7], e, .5 + i * .24, .5 + i * .24 + .21, y + .6 + j * .22, y + .79 + j * .22, .035)
    for r in (rect(-226, -211.6, 143.2, 146.8), rect(-226, -201.2, 125.6, 129.2)): ramp_cover(m, r, LOW)
    y = g(-220, 151); shed(m, rect(-222.8, -217.6, 149.4, 152), y, 2.6, "Shutter", "Shutter", "Shutter", .95); mesh_fence(m, [(-224.6, 157), (-224.6, 148.6), (-214.6, 148.6), (-218, 153.2), (-221, 157), (-224.6, 157)], g)
    r = plant; m.wall("Render", r, LOW - .3, -2.35); m.flat("HutRoof", r, -2.35); m.collider(r, LOW, -2.4)
    e = nearest(edges(r), -160.8, 137)
    for k in range(17): y = LOW + .5 + k * .2; m.rib("Pale", e, 1.2, e.L - 1.2, y, y + .09, .02, .09, "ftb")
    for e in edges(r): [m.panel("Shade", e, t - .012, t + .012, LOW, -2.4, .03) for t in bays(e.L, 2.7)[1:-1]]
    # fences and hedges
    slat_fence(m, spline([(-155, 142.3), (-152.6, 144.4), (-149, 145.3), (-143, 145.35), (-137.1, 145.35)], 5), lambda x, z: LOW + .1, 2.1, kerb=.32)
    line = [(-259, 158.6), (-245.2, 158.6)]; hedge(m, "Hedge", line, .9, .75, g, 1, base=.1); hedge(m, "Hedge", [(-239.6, 158.6), (-221.4, 158.7)], .9, .75, g, 2, base=.1)
    hedge(m, "Hedge", spline([(-221, 158.7), (-216.6, 153.2), (-212.6, 148.2), (-207.8, 143), (-204, 140), (-200.4, 134.2), (-197, 128), (-194.4, 123.6)], 4), 1.0, .75, g, 3, base=.3)
    hedge(m, "Gold", spline([(-205.6, 139.6), (-201.6, 133.6), (-198.2, 127.6)], 4), .8, .9, g, 4, .1, base=.3)
    for a, b in (((-228, 130.7), (-203, 130.7)), ((-226, 142.6), (-207, 142.6)), ((-296, 130.1), (-286, 130.1)), ((-295.4, 112.4), (-278, 112.4)), ((-276.3, 115), (-276.3, 127)), ((-258.8, 136.4), (-242, 136.4))): hedge(m, "Hedge", [a, b], .7, .6, g, int(a[0]), base=.08)
    rail(m, spline([(-239.4, 135.4), (-238, 139.6), (-236, 144.4), (-232.6, 147.4), (-226, 147.9)], 4), g, 1.0, .1); rail(m, [(-226, 147.4), (-211.8, 147.4)], g, 1.0, .1); rail(m, [(-226, 129.75), (-201, 129.75)], g, 1.0, .1)
    # trees: positions of the architects' plan and the satellite picture
    for x, z in ((-227.2, 132.4), (-218.4, 132.4), (-209.2, 132.4), (-203, 133.6), (-227.2, 142), (-218.4, 142), (-212, 141.4), (-237.3, 154.6), (-229, 156.6), (-233, 151), (-203.6, 131), (-248, 139.6), (-249.6, 154.6), (-257, 155.6)): m.tree("BareTall", x, g(x, z) + .1, z, .85)
    for x, z in ((-268.4, 79.6), (-261, 79.6), (-268.4, 93), (-261, 93), (-283, 91), (-283, 96), (-290, 99.6)): m.tree("BareTall", x, LOW + .05, z, .8)
    for x, z in ((-304.4, 138.4), (-304.4, 143.6), (-299.4, 138.4), (-299.4, 143.6), (-287, 138), (-280, 138)): m.tree("Clipped", x, g(x, z), z, .85); m.prism("Granite", obb(x, z, 1.5, 1.5), g(x, z) - .1, g(x, z) + .1)
    for x, z in ((-287.4, 155), (-279.6, 155)): m.tree("Magnolia", x, g(x, z) + .35, z, .7)
    for x, z in ((-166.3, 131.5), (-164.2, 134.2), (-166.6, 136.8), (-163.6, 138.4)): m.tree("Magnolia", x, g(x, z) + mound(x, z), z, 1.08)
    m.tree("Cloud", -153.6, g(-153.6, 150.4) + .3, 150.4, 1.1)
    for x, z in ((-155.4, 148.4), (-152.8, 153.2)): bush(m, "Hedge", x, g(x, z) + .12, z, .8, 1.0, 2, 9, 4, .12)
    # lamps, barriers, flags, hydrants
    for x, z in ((-309.6, 131.8), (-294, 150.6), (-294, 134.4), (-275, 150.4), (-275, 134), (-272.4, 117), (-256.6, 133), (-279, 106), (-291, 106), (-240, 127), (-222, 124), (-204, 124), (-227, 152), (-191.4, 128), (-213, 155.4), (-187.9, 126), (-172.2, 121), (-248.4, 104), (-248.4, 88)): mast(m, x, z, g(x, z), 5.6, 3, 45 if x > -200 else 0)
    x, z = -249, 148.4; y = g(x, z); m.prism("Pole", obb(x, z, .7, .7), y, y + 7.4); m.loft("Pole", [(y + 7.2, obb(x, z, 3.6, 1.1)), (y + 9.4, obb(x, z, 4.2, 1.6))], bottom=True); m.collider(obb(x, z, .8, .8), y, y + 7)
    for x, f in ((-250.6, "Red"), (-249, "White")): flagpole(m, x, 151.4, g(x, 151), 10, f, 10)
    for x, z, dx, L in ((-189.4, 146.8, .96, 4.2), (-178.4, 149.4, .96, 6.2), (-271.6, 134.4, 1, 5.2), (-260, 134.4, -1, 5.2)): boom(m, x, z, g(x, z) + .1, dx, sqrt(1 - dx * dx) * (1 if L < 5 else 0), L)
    m.prism("White", obb(-187, 154.6, 1.2, .8, 0), LOW, LOW + 1.5)
    for x in (-347, -318.6, -285.4, -254, -221.6, -153.4): z = plot_z(x) - .45; streetlamp(m, x, z, surf(m, x, z))
    for x in (-346, -328, -256, -152.6): z = plot_z(x) - .6; hydrant(m, x, z, surf(m, x, z))
    for z in (133.5, 137, 141, 145, 149, 153, 157): bollard(m, -272.6, z, g(-272.6, z))
    for x, z in ((-300, 151.4), (-284, 151), (-320.4, 142), (-310.6, 145)): r = obb(x, z, 2.2, .55, 0 if z > 150 else 90); y = g(x, z); m.prism("Timber", r, y + .3, y + .45, bottom=True); m.prism("Granite", offset(r, -.12), y - .05, y + .3, top=False)
    m.colliders += [dict(mesh=k) for k in ("Slab", "Asphalt", "Setts", "Grass", "Cream", "Burgundy", "Drive", "Soil")]
    drape(m); m.export()


def level_quad(m, key, q):
    """Quad facing up whatever its order."""
    m.quad(key, *(q if np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[1] > 0 else q[::-1]))


def ringless(g):
    """Coordinates of the longest line in an intersection."""
    g = max(getattr(g, "geoms", [g]), key=lambda q: q.length); return [tuple(p[:2]) for p in g.coords]


def garden_bed(m, ring, level, base):
    """Green parterre: clipped edge, low ground cover, and an inner hedge where there is room."""
    p = Polygon(ring).buffer(-.35, join_style=2); ring_ = lambda d: (lambda c: c + c[:1])(ringof(p.buffer(-d, join_style=2).exterior)); c = ring_(.28); hedge(m, "Hedge", c, .5, .42, level, int(c[0][0]), .04, .9, base)
    q = p.buffer(-.5, join_style=2); cover(m, "Leaf", q, level, .17, 3, .8, base); x0, z0, x1, z1 = q.bounds
    if min(x1 - x0, z1 - z0) > 4.5: c = ring_(2.3); hedge(m, "Hedge", c, .7, .62, level, 77, .05, .9, base)


def ramp_cover(m, r, y, hi=2.35, lo=.7):
    """Car-park ramp under a roof that sinks with it: mouth with a roller shutter toward -X, beige side walls."""
    x0, x1 = min(p[0] for p in r), max(p[0] for p in r); z0, z1 = min(p[1] for p in r), max(p[1] for p in r); H = lambda x, z=0: y + lerp(hi, lo, (x - x0) / (x1 - x0)); o = .16
    for path in ([(x0, z1), (x1, z1)], [(x0, z0), (x1, z0)]): sheet(m, "Precast", toward(path, 0, 1 if path[0][1] == z1 else -1), y - .4, H)
    sheet(m, "Precast", toward([(x1, z0), (x1, z1)], 1, 0), y - .4, H)
    for d, k in ((0, .22),):                                           # roof slab with a slim shadow edge
        ring = [(x0 - .5, z0 - o), (x1 + o, z0 - o), (x1 + o, z1 + o), (x0 - .5, z1 + o)]
        for a, b in zip(ring, ring[1:] + ring[:1]): a, b = (a, b) if (b[1] - a[1]) * ((a[0] + b[0]) / 2 - (x0 + x1) / 2) - (b[0] - a[0]) * ((a[1] + b[1]) / 2 - (z0 + z1) / 2) > 0 else (b, a); sheet(m, "Precast", [a, b], H, lambda x, z: H(x) + k)
        m.poly("Precast", [(x, H(x) + k, z) for x, z in ring], True); m.poly("Shade", [(x, H(x), z) for x, z in ring], False)
    for x in np.arange(x0 + 2.4, x1, 2.4): m.poly("Shade", [(x - .02, H(x) + .255, z0 - o), (x + .02, H(x) + .255, z0 - o), (x + .02, H(x) + .255, z1 + o), (x - .02, H(x) + .255, z1 + o)], True)
    e = Edge((x0, z0), (x0, z1)); e = e if e.n[0] < 0 else e.flip(); m.panel("Precast", e, 0, .22, y - .4, y + hi); m.panel("Precast", e, e.L - .22, e.L, y - .4, y + hi); m.panel("Pole", e, .22, e.L - .22, y + hi - .35, y + hi, 0)
    for k in range(10): h = (hi - .35) / 10; m.panel("Shutter" if k % 2 else "Pale", e, .22, e.L - .22, y - .05 + k * h, y + (k + 1) * h, -.02 if k % 2 else -.05)
    for a, b in zip(np.linspace(x0, x1, 5), np.linspace(x0, x1, 5)[1:]): m.collider(rect(a, b, z0, z1), y - .4, round(H((a + b) / 2) + .22, 2))


# drop-off drive in front of Ziraat's west wing (satellite, moved 5 m inward with the slat fence of ZiraatGate); both models lay their half
DRIVE_W = Polygon([(-154.6, 113.75)] + spline([(-154.6, 130), (-153.6, 135.6), (-150.4, 140.4), (-145.6, 143.5), (-141, 144.4)], 5) + [(-86, 144.4), (-86, 136)] + spline([(-140, 136), (-143.2, 134.4), (-144.8, 131), (-145, 127)], 5) + [(-145, 113.75)])
DRIVE_IN = Polygon([(-80, 126.4), (-88, 135.2)] + spline([(-127, 135.2), (-130.4, 133.8), (-131.8, 130.8), (-130.4, 127.8), (-127, 126.4)], 5))
LAWN_W = Polygon([(-144.7, 118.9), (-142.4, 118.9), (-142.4, 132.8), (-133.2, 132.8), (-131.4, 134.5), (-129, 135.5), (-140, 135.6), (-142.9, 134.1), (-144.5, 131)])

RIBBON = LineString(spline([(-70, 134.2), (-60, 134.2), (-47, 134.3), (-42, 135), (-37, 137.1), (-33, 138.3), (-26, 138.7), (-20, 138.7)], 5)).buffer(2.05, cap_style=2)      # second drive, slipping in under the white deck


def dropoff(m, G):
    G.rim("White", LAWN_W, .18, .16); G.lay("Grass", LAWN_W, .1); G.lay("White", box(-129, 135.2, -96, 136), .16, "White")
    ring = Point(-79.5, 137.5).buffer(11.8, 24).difference(Point(-79.5, 137.5).buffer(5.4, 24)).difference(box(-100, 148.2, 0, 160)); whole = unary_union([DRIVE_W, DRIVE_IN, ring, RIBBON]).difference(Point(-79.5, 137.5).buffer(5.4, 24))
    G.lay("White", whole.buffer(.2, join_style=2).difference(whole).difference(box(-160, 100, -100, 114)).difference(Point(-79.5, 137.5).buffer(5.6)).difference(box(-95, 146, -60, 151)).difference(box(-33.6, 100, 12, 150)), .1, "White"); G.lay("Drive", whole)
    for x in (-141, -131.2, -121.4, -111.6, -101.8, -92): stripe(m, [(x, 126), (x, 144.4)], ground, .05, "JointLine", .03)
    for z in (118, 126): stripe(m, [(-154.6, z), (-145, z)], ground, .05, "JointLine", .03)


def verge(m, G, shape, lids, runs, trees, golds=(), returns=(), plinth=None):
    """Planting behind the pavement: dark kerb, clipped hedge, white-rimmed paved lids with dark red cover between them, lawn with a tree row."""
    P = shape.intersection(G.rest); G.cut(shape); lv = lambda x, z: LOW + .22; x0, _, x1, _ = shape.bounds; skirt(m, "Granite", P, lambda x, z: 0, LOW - .1, LOW + .22); B = Site(m, P, lv); B.lay("Granite", box(x0, 159.05, x1, 159.5), .14, "Granite")
    if plinth: B.rim("Granite", box(plinth[0], 151.9, plinth[1], 159.05), .35, .14); B.lay("Setts", box(plinth[0], 140, plinth[1], 159.05), .06)
    for (_, a), (b, _) in zip(runs, runs[1:]): any(c < a and b < d for c, d in lids) and B.lay("White", box(a - .1, 157.9, b + .1, 159.05), .26, "White")
    for a, b in lids: q = box(a, 154.6, b, 157.9); B.lay("White", q.difference(q.buffer(-.28, join_style=2)), .26, "White"); q = B.lay("Slab", q, .2); joints(m, q.buffer(-.02), lv, (1.4, .7))
    for a, b in golds: q = B.lay("Soil", box(a, 152.5, b, 153.9), .06); hedge(m, "Gold", [(a + .08, 153.2), (b - .08, 153.2)], 1.2, .62, lv, int(a), .07, .5, .05)
    q = B.lay("Soil", unary_union([box(x0, 154.3, x1, 157.95)] + [box(a - .2, 152.4, b + .2, 155) for a, b in golds]), .04)
    for c in polys(q): c.area > .4 and cover(m, "Cover", c, lv, .34, 5, .85, .04)
    B.fill("Grass")
    for i, (a, b) in enumerate(runs): hedge(m, "Hedge", [(a, 158.5), (b, 158.5)], .95, .78, lv, i + int(x1), .06)
    for i, (x, a, b) in enumerate(returns): hedge(m, "Hedge", [(x, a), (x, b)], .9, .78, lv, i + int(x0), .06)
    for x in trees: m.tree("BareRed", x, LOW + .25, 151, .95)


def white_stair(m, x0, x1, z0, z1, top, land=1.7, drop=1.05):
    """Straight stair rising toward +X in two flights between solid white balustrades, cut off by the soffit at `top`."""
    run = (x1 - x0 - land) / 2; X = [x0, x0 + run, x0 + run + land, x1]; H = lambda x: float(np.interp(x, X, [LOW, LOW / 2, LOW / 2, 0])); xe = float(np.interp(top, [LOW / 2, 0], X[2:])); n = 34; quad = lambda k, q, c: (m.quad(k, *q), m._fix(k, 2, c))
    for i in range(n):
        a, b = lerp(x0, xe, i / n), lerp(x0, xe, (i + 1) / n); ya, yb = H(a), H(b); c = ((a + b) / 2, yb - 4, z0); quad("White", [(a, yb, z0), (b, yb, z0), (b, yb, z1), (a, yb, z1)], c)
        if yb - ya > .01: quad("Shade", [(a, ya, z0), (a, yb, z0), (a, yb, z1), (a, ya, z1)], (a + 3, yb, z0))
    Q = [x for x in X if x < xe] + [xe]; up = lambda x: min(H(x) + drop, top); dn = lambda x: max(H(x) - .45, LOW - .1)
    for z, s in ((z0, -1), (z1, 1)):
        S = sorted(set(Q + [float(np.interp(top - drop, [LOW / 2, 0], X[2:])), float(np.interp(LOW + .35, [LOW, LOW / 2], X[:2]))])); o = z + s * .16
        for a, b in zip(S, S[1:]):
            c = ((a + b) / 2, (up(a) + dn(a)) / 2, z + s * .08)
            for w in (z, o): quad("White", [(a, dn(a), w), (a, up(a), w), (b, up(b), w), (b, dn(b), w)], c)
            quad("White", [(a, up(a), z), (a, up(a), o), (b, up(b), o), (b, up(b), z)], (c[0], c[1] - 3, c[2])); quad("White", [(a, dn(a), z), (a, dn(a), o), (b, dn(b), o), (b, dn(b), z)], (c[0], c[1] + 3, c[2]))
        quad("White", [(x0, dn(x0), z), (x0, up(x0), z), (x0, up(x0), o), (x0, dn(x0), o)], (x0 + 3, -6, z))
    for a, b in zip(Q, Q[1:]): quad("White", [(a, dn(a), z0), (b, dn(b), z0), (b, dn(b), z1), (a, dn(a), z1)], ((a + b) / 2, 5, z0))
    for i in range(5): a, b = lerp(x0, xe, i / 5), lerp(x0, xe, (i + 1) / 5); m.collider(rect(a, b, z0, z1), LOW, round(H((a + b) / 2), 2))


def shopfront(m, path, y0, y1, slats=lambda x, z: False, bay=3.3, head=1.15):
    """Dark wall 0.3 m thick with both faces, on its outward side glazed bays under a fascia or brown and white slats."""
    wall(m, "Void", path, .3, y0 - .3, y1); collide(m, path, .3, y0, y1)
    for a, b in zip(path, path[1:]):
        e = Edge(a, b); B = bays(e.L, bay); m.rib("Mauve", e, 0, e.L, y1 - head, y1 - head + .16, 0, .14, "ftb")
        for t0, t1 in zip(B, B[1:]):
            c = e.plan((t0 + t1) / 2)
            if slats(*c):
                n = round((t1 - t0) / .3)
                for k in range(n): m.fin("White" if k % 3 else "Timber", e, t0 + (k + .5) * (t1 - t0) / n, .13, y0, y1 - head, 0, .16)
            else:
                m.panel("HutGlass", e, t0 + .1, t1 - .1, y0 + .06, y1 - head - .02, .04); m.fin("Pole", e, (t0 + t1) / 2, .07, y0, y1 - head, 0, .1); m.rib("Pole", e, t0 + .1, t1 - .1, y0 + 2.25, y0 + 2.33, .04, .1, "ftb")
        for t in B: t = min(max(t, .12), e.L - .12); m.rib("Drum", e, t - .12, t + .12, y0, y1, 0, .16, "flr")


def street_deck(m, g):
    """White fascia, bronze columns and slatted soffit where the cross street runs in under the plaza (sw-west-11)."""
    c = (-146.7, 113.45); arc = [(-149.4 + 3.4 * sin(t), 110.2 + 3.4 * cos(t)) for t in np.linspace(0, 1.95, 9)]
    path = [(-188.4, 113.65)] + [(-150, 113.6)] + arc + [(-141.75, 107.3)]; path = toward(path, 0, 1); lo, hi = -1.7, 1.6
    sheet(m, "White", path, lo, hi)
    for y in (-.9, 0, .85): sheet(m, "Shade", path, y - .012, y + .012, .032)
    L = LineString(path)
    for i in range(1, int(L.length / 3)): t = i * 3; a, b = L.interpolate(t - .012).coords[0], L.interpolate(t + .012).coords[0]; sheet(m, "Shade", [a, b], lo, hi, .032)
    inner = shifted(path, -.4); sheet(m, "White", inner[::-1], -.02, hi)
    for a, b, c_, d in zip(path, path[1:], inner[1:], inner):
        for k, y, up in (("White", hi, True), ("White", lo, False)): m.poly(k, [(p[0], y, p[1]) for p in (a, b, c_, d)], up)
    cap = Polygon(path + [(-141.75, 100), (-188.4, 100)]).buffer(0).difference(DECK.buffer(.02))
    for p in polys(cap): m.poly("White", [(x, .0, z) for x, z in ringof(p.exterior)], True)
    end = [(-188.4, 113.65), (-189.7, 111.2)]; e = toward(end, -.3, 1); sheet(m, "White", e, lo, hi); wall(m, "White", e, .3, 0, hi)
    # soffit: bronze slats, side bays 11 m deep, the roadway 24 m
    y = -1.62; Z0 = 101.5; r = rect(-189.6, -141.8, 88, 113.2); m.flat("Slat", r, y, False)
    for z in np.arange(88.6, 113.2, .8): m.quad("Void", (-189.6, y - .035, z), (-141.8, y - .035, z), (-141.8, y - .035, z + .14), (-189.6, y - .035, z + .14)) ; m._fix("Void", 2, (-165, y + 5, z))
    soffit_lights(m, box(-188, 90, -143, 112.6), y - .03, 46, 9, "Lit", 1.4, 24)
    # columns: pale in front, bronze behind
    for i, x in enumerate((-187.6, -169.4, -164.2, -159, -153.8, -148.6)):
        for j, z in enumerate((111.8, 106.6, 101.8, 95)):
            if j == 3 and x > -169: continue
            k = "Precast" if j == 0 else "Bronze"; r = fillet(rect(x - .5, x + .5, z - .5, z + .5), .28, 2); m.wall(k, r, LOW - .3, y); m.collider(rect(x - .5, x + .5, z - .5, z + .5), LOW, y)
            m.wall("Granite", offset(r, .03), LOW - .3, LOW + .14)
    for z in (107.4, 101.6, 95.6):
        for x in (-183.6, -179.2, -174.8) if z < 100 else (-179.2,):
            q = fillet(rect(x - .42, x + .42, z - .42, z + .42), .24, 2); m.wall("Bronze", q, LOW - .3, y); m.collider(rect(x - .42, x + .42, z - .42, z + .42), LOW, y)
    # back walls: white panels, two shutters, dark street mouth
    b = toward([(-141.8, 113), (-141.8, 99), (-170.6, 99), (-170.6, 88)], -1, .4); sheet(m, "White", b, LOW - .3, y)
    e = Edge((-141.8, 99), (-170.6, 99)); e = e if e.n[1] > 0 else e.flip()
    for t0 in (3, 12, 21):
        m.rib("Pole", e, t0 - .12, t0 + 5.12, LOW, LOW + 3.62, 0, .05, "flrt")
        for k in range(18): m.panel("Shutter" if k % 2 else "Pale", e, t0, t0 + 5, LOW + k * .2, LOW + (k + 1) * .2, .085)
    for t in bays(e.L, 2.4)[1:-1]: m.panel("Shade", e, t - .012, t + .012, LOW, y, .035)
    for key, a, c_, y0, y1, d in (("Render", -189.7, -170.6, LOW - .2, y, 0), ("Void", -187, -180.6, LOW, -2.9, .05), ("Void", -178, -171.6, LOW, -2.9, .05)): m.quad(key, (a, y0, 88 + d), (a, y1, 88 + d), (c_, y1, 88 + d), (c_, y0, 88 + d)); m._fix(key, 2, (-180, -4, 80))
    for x in (-184, -175): m.beam("Lit", (x - 2.4, -2.6, 88.2), (x + 2.4, -2.6, 88.2), .1, .1)
    w = toward([(-189.72, 88), (-189.72, 111)], 1, 0); sheet(m, "Render", w, LOW - .3, y)
    for x in (-187.4, -172.4): m.beam("Lit", (x, y - .1, 89), (x, y - .1, 112), .08, .05, False)
    m.collider(rect(-189.7, -141.8, 86, 88), LOW, y); m.collider(rect(-170.6, -141.8, 98, 99), LOW, y)
    # white stair from the plaza to the drop-off (sw-west-11, sw-east-19, ziraat-gate-a)
    x0, x1, z0, z1 = -141.55, -139.0, 118.2, 131.4; n = 40; mid = 125
    H = lambda z: float(np.interp(z, [z0, 124, 125.6, z1], [0, -3.3, -3.3, LOW]))
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n; ya, yb = H(a), H(b); m.quad("White", (x0, ya, a), (x0, ya, b), (x1, ya, b), (x1, ya, a)); m.quad("Shade", (x1, yb, b), (x1, ya, b), (x0, ya, b), (x0, yb, b)); m._fix("Shade", 2, (x0, ya, a - 1))
    for x, s in ((x0, -1), (x1, 1)):
        Z = [z0 - .4, 124, 125.6, z1 + .2]; top = [H(max(z, z0)) + 1.0 for z in Z]; bot = [t - 1.75 for t in top]; bot[-1] = LOW - .2; bot[-1] = max(bot[-1], LOW - .2)
        for o, f in ((s * .16, s), (-s * .02, -s)):
            for i in range(3): m.quad("White", (x + o, bot[i], Z[i]), (x + o, top[i], Z[i]), (x + o, top[i + 1], Z[i + 1]), (x + o, bot[i + 1], Z[i + 1])); m._fix("White", 2, (x + o - f, (top[i] + bot[i]) / 2, (Z[i] + Z[i + 1]) / 2))
        for i in range(3):
            for y_, up in ((top, 1), (bot, -1)): m.quad("White", (x - s * .02, y_[i], Z[i]), (x + s * .16, y_[i], Z[i]), (x + s * .16, y_[i + 1], Z[i + 1]), (x - s * .02, y_[i + 1], Z[i + 1])); m._fix("White", 2, (x, (y_[i] + y_[i + 1]) / 2 - up * 3, (Z[i] + Z[i + 1]) / 2))
        m.quad("White", (x - s * .02, bot[-1], Z[-1]), (x + s * .16, bot[-1], Z[-1]), (x + s * .16, top[-1], Z[-1]), (x - s * .02, top[-1], Z[-1])); m._fix("White", 2, (x, -5, Z[-1] - 3))
    for i in range(3): Z = [z0, 124, 125.6, z1]; m.quad("White", (x0, H(Z[i]) - .5, Z[i]), (x1, H(Z[i]) - .5, Z[i]), (x1, H(Z[i + 1]) - .5, Z[i + 1]), (x0, H(Z[i + 1]) - .5, Z[i + 1])); m._fix("White", 2, (x0, H(Z[i]) + 5, Z[i]))
    for i in range(6): a, b = z0 + (z1 - z0) * i / 6, z0 + (z1 - z0) * (i + 1) / 6; m.collider(rect(x0, x1, a, b), LOW, round(H((a + b) / 2), 2))


def bridge_edge(m, path, lo, hi, key="Mauve", joints=2.4, courses=2, inner=.35, glass=.9, end=True):
    """Deck fascia as a parapet: panels outside, coping, inner face down to the plaza, glass balustrade on top."""
    sheet(m, key, path, lo, hi); back = shifted(path, -inner); sheet(m, key, back[::-1], -.02, hi)
    for a, b, c, d in zip(path, path[1:], back[1:], back):
        for y, up in ((hi, True), (lo, False)): m.poly(key, [(p[0], y, p[1]) for p in (a, b, c, d)], up)
    L = LineString(path)
    for i in range(1, courses): y = lerp(lo, hi, i / courses); sheet(m, "Joint", path, y - .014, y + .014, .032)
    for i in range(1, int(L.length / joints)): t = i * joints; sheet(m, "Joint", [L.interpolate(t - .013).coords[0], L.interpolate(t + .013).coords[0]], lo, hi, .032)
    if glass: rail(m, shifted(path, -.15), lambda x, z: hi, glass)
    collide(m, coarse(path), inner, lo, hi + (glass or 0))


def east():
    m = Model("GroundSW2")
    materials(m, "Slab Cream Setts PaleSetts Asphalt Granite Grass Hedge Gold Cover Soil Red White Hut HutRoof HutGlass Steel Pole Timber Pale Slate Leaf LeafDark JointLine Navy Drive Column Render Shade".split())
    m.mat("Mauve", "SmoothPlastic", (112, 109, 115)); m.mat("Joint", "SmoothPlastic", (84, 82, 88)); m.mat("Honey", "Limestone", (205, 190, 162)); m.mat("Orange", "SmoothPlastic", (226, 96, 34)); m.mat("Flag", "SmoothPlastic", (212, 160, 36)); m.mat("Soffit", "Metal", (146, 146, 148)); m.mat("Drum", "Concrete", (206, 206, 202))
    X0, X1 = -137.0, 300.0; S = lambda x0, x1, z0, z1: box(min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))
    # ---- what others already fill at this level
    halk = S(9.72, 134.5, 40, 148.45).difference(unary_union([S(10.6, 17.5, 140, 149), S(40.35, 55.4, 144.4, 149), S(89, 101, 144.4, 149), S(59.6, 79.2, 137.6, 149), S(52.3, 87.7, 126.1, 138.3)]))
    white = [(-34.8, 121.5), (-33.4, 129)] + spline([(-32.2, 136.5), (-29.6, 143), (-25, 147.3), (-19, 149.1)], 5) + [(-8, 149.2), (9.72, 149.25)]
    wdeck = Polygon(white + [(9.72, 131), (-19, 131), (-31, 121.5)]).buffer(0); under_w = Polygon(white + [(9.72, 149), (9.72, 112), (-35.2, 112), (-35.2, 121.5)]).buffer(0)
    fas = [(221, 81.34), (221, 123.3), (234.2, 123.3), (261, 96.5), (267.81, 104.27), (290.29, 125.21), (300, 121.33)]
    bc = Polygon([(187.1, 70), (187.1, 81.4)] + fas + [(300, 108.5), (284.2, 104.5), (260.6, 80.9), (232, 109.5), (232, 70)]).buffer(0)
    tower = [(-35.3, 90), (-35.3, 117), (-35.6, 119.4), (-36.5, 121.6), (-38, 123.6), (-39.9, 125), (-42.1, 125.9), (-48.4, 126.9), (-52.2, 127.1), (-56.1, 126.9), (-62.4, 125.9), (-64.6, 125), (-66.5, 123.6), (-68, 121.6), (-68.9, 119.4), (-69.2, 117), (-69.2, 90)]
    wing = [(-136.4, 90), (-136.4, 102), (-136.1, 105.4), (-135.4, 107.3), (-134.2, 108.8), (-132.6, 110), (-130.8, 110.7), (-127.9, 111), (-103.5, 111), (-100.5, 110.7), (-98.7, 110), (-97.2, 108.8), (-96, 107.3), (-95.2, 105.4), (-95, 102.4), (-70.7, 102.4), (-69.3, 104.6), (-67.7, 105.7), (-67.7, 90)]
    base_z = unary_union([Polygon(tower), Polygon(wing), S(-36, 12, 90, 105.9)]).buffer(-.8, join_style=2)      # glass line of ZiraatA and ZiraatPodium at street level; the paving runs 0.8 m under it
    solid = unary_union([DECK.difference(under_w).difference(S(-132.4, -35.2, 90, 135)).difference(bc).difference(S(130, 141, 80, 150)).difference(S(52, 88, 126, 150)), base_z, PLAN["VakifA"].buffer(-.3), halk, S(130.7, 134.5, 80, 148.4), S(134.4, 140.4, 80, 107.9)])
    solid = solid.difference(unary_union([S(10.62, 17.48, 140, 149.1), S(40.35, 55.4, 144.4, 149.1), S(89, 101, 144.4, 149.1), S(59.6, 79.2, 137.6, 149.1), S(52.3, 87.7, 126.1, 138.3)]))
    apron = Polygon([(-64, 158.6)] + [(-64 + 5.5 * sin(a), 153.1 + 5.5 * cos(a)) for a in (pi * k / 10 for k in range(1, 10))] + [(-64, 147.6)]); pad = S(-87, -76, 149.4, 157.4)      # dark slabs laid by ZiraatGate
    region = CAMPUS.intersection(box(X0, 40, X1, 175)).difference(solid).difference(apron).difference(pad); g = ground; strip = lambda x, z: LOW + .45
    G = Site(m, region, g)

    # ================= Ziraat: planting strip, slat fence, setts under the arch
    # (the slat fence on Z 145.3 / 143..145 and the gas cabinet with its mesh fence stand in ZiraatGate)
    c = (-79.5, 137.5); R_ = circle(*c, 5.4, 32); G.rim("White", R_, .4, .4); q = G.lay("Soil", R_, .3); cover(m, "Hedge", q, g, .55, 3, .9, .3); bush(m, "Hedge", c[0], LOW + .5, c[1], 1.5, 2.2, 1, 11, 5, .1)
    dropoff(m, G)
    verge(m, G, S(-137, -101.6, 145.9, 159.5), [(-135.4, -120.7), (-106.3, -103.3)], [(-136.8, -129.6), (-129, -121.4), (-120.8, -117.1), (-106.5, -102.7)], (-134, -128.6, -123.2), golds=[(-106.3, -104.6), (-104, -102.8)], returns=[(-102.2, 154.8, 158.95)], plinth=(-116.9, -106.7))
    verge(m, G, Polygon([(-55.6, 144.7), (-37, 143.5), (6.4, 145.4), (6.4, 159.5), (-55.6, 159.5)]), [(-52.8, -43.3), (-35, -25.5), (-8.5, 1)], [(-54.7, -40), (-39.4, -24), (-23.4, -9), (-8.4, 5.8)], (-51.6, -47.2, -42.4, -34.6, -30, -25.4, -17, -12.6, -8.4, -3.4), returns=[(-55.1, 154.6, 158.95), (5.9, 154.6, 158.95)])
    # forecourt: pale setts round the gate and the drop-off
    q = G.bed("Soil", [(-97.8, 152.6), (-93.2, 151.4), (-93, 156.2), (-97.4, 156.8)], "Granite", .2, .3, .22); cover(m, "Cover", q, g, .5, 9, .9, .2)
    for r in (rect(-130.4, -120.4, 114, 117.4), rect(-117, -106.6, 114, 117.4)):                                   # clipped planters in front of the west wing's glass
        r = fillet(r, 1.5, 4); G.rim("White", r, .3, .5); q = G.lay("Soil", r, .4); hedge(m, "Gold", [(r_ + .5, 115.7) for r_ in (min(p[0] for p in r) + .2, max(p[0] for p in r) - 1.2)], 2.2, .55, g, int(r[0][0]), .07, .8, .4)
    lawn1 = Polygon([(-47, 131.8), (-45.4, 129.4), (-34.4, 129.4), (-33.8, 131), (-33.2, 135.4), (-36.6, 134.6), (-41.4, 132.7)]); lawn2 = Polygon([(-55.4, 136.8), (-47, 136.9), (-42.6, 137.6), (-37.8, 139.6), (-34, 140.8), (-34, 142.6), (-37, 142.4), (-55.4, 143.5)])
    for q in (lawn1, lawn2): G.rim("White", q, .24, .2)
    q = G.lay("Soil", S(-55.4, -53.4, 136, 144).intersection(lawn2), .1); G.lay("Grass", lawn1, .12); G.lay("Grass", lawn2, .12)
    edge2 = [(-54.8, 142.9), (-54.8, 137.5), (-47, 137.6), (-42.9, 138.2), (-38, 140.2)]; hedge(m, "Hedge", edge2, .75, .5, g, 61, .05, .75, .1); hedge(m, "Cover", [(-53.9, 142.8), (-53.9, 138.4), (-47, 138.5), (-43.2, 139.1), (-38.6, 140.9)], .8, .75, g, 62, .07, .75, .1)
    hedge(m, "Hedge", [(-45, 130), (-34.9, 130)], .8, .6, g, 63, .05, .75, .1)
    for x in (-52, -43.5, -36): stripe(m, [(x + 1, 130.5), (x - 1, 143)], g, .05, "JointLine", .03)
    q = G.lay("PaleSetts", S(-137, -58, 95, 161)); joints(m, unary_union(polys(q)).intersection(S(-137, -58, 100, 150)).buffer(-.05), g, (3.2, 3.2), 0, "JointLine", .035); q = G.lay("PaleSetts", S(-58, -33, 116, 143.4)); joints(m, unary_union(polys(q)).buffer(-.05), g, (3.2, 3.2), 0, "JointLine", .035)
    for x in (-75.4, -66, -91.6, -87.6): stripe(m, [(x, 160.4), (x, 150)], g, .12)
    for i, t in enumerate(np.linspace(-.45, .95, 13)): bollard(m, c[0] + 12.7 * cos(t), c[1] - 12.7 * sin(t), g(0, 130), .95, .13, "White", "Red")
    # white curved deck on round columns
    white = toward(white, 0, 1); lo, hi = -1.4, 2.0
    sheet(m, "White", white, lo, hi)
    for y in (-.27, .87): sheet(m, "Joint", white, y - .012, y + .012, .032)
    L = LineString(white)
    for i in range(1, int(L.length / 3.2)): sheet(m, "Joint", [L.interpolate(i * 3.2 - .01).coords[0], L.interpolate(i * 3.2 + .01).coords[0]], lo, hi, .032)
    inn = shifted(white, -.4); sheet(m, "White", inn[::-1], -.02, hi)
    for a, b, c_, d in zip(white, white[1:], inn[1:], inn): m.poly("White", [(p[0], hi, p[1]) for p in (a, b, c_, d)], True)
    for p in polys(wdeck.difference(DECK.buffer(.01))): m.poly("Cream", [(x, 0, z) for x, z in ringof(p.exterior)], True)
    for p in polys(under_w): m.poly("Soffit", [(x, lo, z) for x, z in ringof(p.exterior)], False)
    soffit_lights(m, under_w.buffer(-1.5), lo - .02, 40, 4, "Lit", .9, 0); collide(m, coarse(white), .4, lo, hi)
    for z, X in ((142, (-28.8, -18.7, -10.6, -.2, 8)), (134.6, (-14.6, -10.6, -.2, 8)), (127.2, (-29.8, -18.7, -10.6, -.2, 8)), (119.8, (-29.8, -18.7, -10.6, -.2, 8)), (114.4, (-24, -14.6, -5.4, 4))):
        for x in X:
            if under_w.buffer(-.7).contains(Point(x, z)): m.wall("Column", circle(x, z, .65, 14), LOW - .2, lo); m.collider(circle(x, z, .65, 6), LOW, lo)
    white_stair(m, -32.4, -18.4, 128.9, 131.3, lo - .02)
    b = [(9.7, 112.05), (-35.25, 112.05)]; wall(m, "Void", toward(b, 0, 1), .3, LOW - .3, lo); collide(m, toward(b, 0, 1), .3, LOW, lo); sheet(m, "Void", toward([(-35.25, 112), (-35.25, 117.2)], 1, 0), LOW - .3, lo); sheet(m, "Shade", toward([(9.66, 149), (9.66, 112)], -1, 0), LOW - .3, lo)
    for z in (124, 117): [m.beam("Lit", (x, lo - .16, z), (x + 3.4, lo - .16, z), .09, .07) for x in (-26, -17, -8, 1)]
    q = G.lay("PaleSetts", under_w.buffer(.3).union(S(-58, 9.72, 128, 151.4))); joints(m, unary_union(polys(q)).buffer(-.05), g, (3.2, 3.2), 0, "JointLine", .035)
    for x in np.arange(-13, 9, 2.6): stripe(m, [(x, 112.6), (x, 117.4)], g, .1)

    # ================= Halk
    G.lay("Setts", Polygon([(10.6, 140), (17.5, 140), (17.5, 149), (20.6, 161), (9.6, 161), (10.6, 152)]))
    for x0, x1, z in ((10.66, 17.44, 140.04),):                       # dark lining of the garage mouth
        for p, t in ((((x0, 149), (x0, z)), (1, 0)), (((x1, 149), (x1, z)), (-1, 0)), (((x0, z), (x1, z)), (0, 1))): sheet(m, "Void", toward(list(p), *t), LOW, -1.45)
        for zz in (146.5, 143.5): m.beam("Lit", (12, -1.62, zz), (16.1, -1.62, zz), .1, .06)
    boat = Polygon(spline([(65.4, 147.8), (69, 146.1), (72.6, 147.8), (69, 149.6)], 6, True)).buffer(.1); G.rim("Honey", boat, .35, .75); G.lay("Soil", boat, .65)
    G.lay("Setts", Polygon([(60, 149.2), (59.4, 153), (60.6, 157), (61.2, 161), (75.8, 161), (76.6, 157.2), (79.4, 154.9), (78.6, 149.2)])); G.lay("Setts", S(59, 80, 137, 150)); G.lay("Setts", S(52, 88, 126, 138.4))
    # low granite plinths with clipped balls in white gravel
    for x0, x1, k in ((20.8, 45.2, 0), (79.6, 116, 1)):
        P = S(x0, x1, 157.4, 159.2) if not k else S(x0, x1, 157.5, 159.9); G.rim("Granite", P, .25, .42); G.lay("White" if not k else "Granite", P.buffer(-.25, join_style=2), .36)
        X = np.arange(x0 + .9, x1 - .6, 1.36) if not k else np.arange(90.6, 104.8, 1.3)
        for i, x in enumerate(X):
            y = g(x, 158.4) + .34
            if i % 9 == 8 or (k and i in (0, len(X) - 1)): cone(m, "Hedge", x, y, 158.3, .5, 1.45)
            else: bush(m, "Hedge", x, y, 158.3, .53, .95, i, 9, 4, .05)
        if k: q = S(90, 105, 157.9, 159.4); carpet(m, "White", q, g, .42)
        else:
            for x in X[::2]: m.beam("Pole", (x + .68, LOW, 156.7), (x + .68, LOW + .95, 156.7), .05); m.prism("Pole", obb(x + .68, 156.7, .24, .12), LOW + .95, LOW + 1.0, bottom=True)
    for i, (x, f) in enumerate(((80.6, "Pale"), (84.8, "Red"), (88.4, "Pale"), (107.5, None), (111.1, "Pale"), (114.7, None))): flagpole(m, x, 158.7, g(x, 158.7) + .37, 13.6 if i % 3 != 1 else 17.6, f, 25)
    for s in range(2): G.lay("Granite", S(46.2, 48.8, 156.6 + s * .35, 156.95 + s * .35), .3 - s * .14, "Granite")
    for x in (46, 49): m.tube("Pole", [(x, LOW, 157.4), (x, LOW + .95, 157.4), (x, LOW + 1.2, 156.4), (x, LOW, 156.4)], .03, 5)
    for i, (x, z) in enumerate(((66.7, 147.8), (67.7, 148.3), (68.9, 148.6), (70.2, 148.3), (71.3, 147.8), (67.7, 147.3), (70.2, 147.3))): bush(m, "Hedge", x, LOW + .62, z, .5, .75, i, 8, 4, .06)
    m.lathe("Steel", 69, 147.4, [(.02, LOW + .8), (.36, LOW + .94), (.5, LOW + 1.3), (.36, LOW + 1.66), (.02, LOW + 1.8)], 12)
    for x in (66.4, 71.6): cone(m, "Hedge", x, LOW + .6, 146.8 if x < 69 else 146.8, .45, 2.2)
    m.collider(ringof(boat.convex_hull.exterior), LOW, LOW + .8)
    for x, dx, n in ((60.8, 1, 4.4), (77.8, -1, 4.8)): boom(m, x, 147.6, LOW, dx, 0, n)
    for x in (73.4, 74.6, 75.8): bollard(m, x, 150.6, LOW)
    G.lay("Setts", Polygon([(116.2, 161), (116.2, 157.5), (76.4, 157.5), (79, 154.9), (131.6, 154.9), (131.6, 161)]))
    q = G.lay("Cream", S(17, 131.6, 144, 158)); joints(m, q.buffer(-.05), g, (1.8, .9)); G.lay("Cream", S(8, 11, 149, 161))
    for x, z in ((18.9, 154.3), (34.6, 152.6), (51.4, 151.6), (82.4, 154.4), (101.6, 154.5), (108.9, 154.5), (121.4, 154.5)): mast(m, x, z, LOW + .05, 5.7, 4, 12)

    # ================= lane between Halk and Vakif: ivy walls, booth, tunnel mouth
    ivyb = [(129.3, 154.2), (133.0, 154.2), (134.55, 149.15), (133.75, 149.15)]; m.prism("Render", ivyb, LOW - .2, LOW + 5.7); m.collider(ivyb, LOW, LOW + 6); G.cut(Polygon(ivyb))
    face = lambda pts, dx, dz, h, sd: ivy(m, toward(pts, dx, dz), LOW, LOW + h, sd)
    face([(129.25, 154.22), (133.05, 154.22)], 0, 1, 5.85, 31); face([(133.05, 154.25), (134.6, 149.1)], 1, .3, 5.85, 32); face([(134.7, 149.1), (134.7, 109)], 1, 0, 6.0, 37); m.flat("Leaf", ivyb, LOW + 5.84)
    for x in (129.6, 130.7, 131.8, 132.9): m.prism("Navy", obb(x, 154.55, .12, .12), LOW, LOW + 6.4)
    m.beam("Navy", (129.5, LOW + 6.35, 154.55), (133, LOW + 6.35, 154.55), .1); vent = spline([(131.8, -1.3, 152.7), (131.8, .5, 152.7), (131.6, 1.4, 152.9), (131, 2.05, 153.4), (130.5, 2.35, 153.8)], 3); m.tube("White", vent, .4, 14, False); m.tube("Void", [np.add(vent[-1], (.12, -.07, -.1)), np.add(vent[-1], (.02, -.01, -.02))], .385, 14)
    m.lathe("White", 131.8, 152.7, [(.41, -1.25), (.52, -1.2), (.52, -1.08), (.41, -1.03)], 12)
    # west garden of Vakif: closed ivy-clad enclosure under an oversailing dark slab with an open, slatted middle
    enc = [(138.6, 141.4), (145, 141.4), (145, 153.6), (141, 153.6), (141, 151.8), (138.6, 151.8)]; y = LOW + 3.75; m.wall("Navy", ccw(enc), LOW - .2, y); cap = rect(137.95, 145.7, 140.8, 154.3); well = rect(139.8, 143.4, 144.6, 149.6); m.collider(rect(138.5, 145.1, 141.3, 153.7), LOW, y + .3); G.cut(Polygon(enc))
    m.prism("Navy", cap, y, y + .3, True, True, [well[::-1]]); m.flat("Soil", rect(138.7, 144.9, 141.5, 151.7), LOW + 2.6); m.tree("Olive", 141.6, LOW + 2.6, 147, .8)
    for i in range(16): z = 141.5 + i * .8; [m.prism("Pole", rect(a, b, z, z + .1), y + .3, y + .36) for a, b in (((138.2, 145.4),) if not 144 < z < 149.9 else ((138.2, 139.7), (143.5, 145.4)))]
    for a, b, d in (((141, 153.62), (145, 153.62), (0, 1)), ((145.02, 153.6), (145.02, 141.4), (1, 0)), ((138.6, 151.82), (141, 151.82), (0, 1)), ((140.98, 151.8), (140.98, 153.6), (-1, 0)), ((138.58, 141.4), (138.58, 151.8), (-1, 0))): face([a, b], *d, 3.72, int(a[0] * 7 + a[1]))
    q = G.bed("Soil", [(126.6, 155.2), (132.3, 155.2), (131.8, 157.4), (130.8, 159), (126.6, 159)], "Navy", .22, .7, .6)
    for i, (x, z) in enumerate(((127.5, 156.2), (127.6, 157.9), (129, 158), (130.2, 157.9), (128.9, 156.5), (130.4, 156.5), (131.3, 156.2), (129.6, 156))): (cone(m, "Hedge", x, LOW + .55, z, .55, 1.6) if i == 1 else bush(m, "Hedge", x, LOW + .55, z, .68, 1.05, i, 9, 4, .1))
    G.lay("Setts", Polygon([(132.6, 161), (133.4, 154), (134.9, 149), (134.4, 107.8), (139.6, 107.8), (138.4, 141), (138.2, 154), (137, 156), (137, 161)]))
    for p in ([(133.2, 160), (134, 154), (135.2, 149), (135.2, 109)], [(136.7, 160), (136.9, 155), (138, 150), (138.9, 141), (139, 109)]): stripe(m, p, g, .12)
    arrow(m, 135.2, 153, 0, 1, g, 2.2); arrow(m, 136.6, 151, 0, -1, g, 2.2)
    zebra(m, 132.8, 137, g, 2.2); zebra(m, 11, 19.6, g); zebra(m, 62, 75.2, g); zebra(m, 116.6, 126.2, g)
    m.quad("Void", (134.4, LOW - .2, 107.95), (134.4, -1.2, 107.95), (140.6, -1.2, 107.95), (140.6, LOW - .2, 107.95)); m._fix("Void", 2, (137, -4, 100))
    m.flat("Slab", rect(130.7, 140.3, 83.7, 108), 0); m.flat("Slab", rect(130.7, 133.62, 108, 146.4), 0); m.collider(rect(130.7, 140.3, 83.7, 108), -1.2, 0); m.collider(rect(130.7, 133.6, 108, 146.4), -1.2, 0)
    bridge_edge(m, toward([(133.7, 108), (140.6, 108)], 0, 1), -1.2, .5, courses=1)
    hutx = rect(137.15, 139.05, 155.5, 158.9); booth(m, hutx, LOW + .05, 3.3)
    boom(m, 132.8, 154.4, LOW, .98, .1, 2.4, "Flag", "Orange", 1.05, bands="Pole"); boom(m, 137.6, 155.2, LOW, -1, 0, 2.2, "Flag", "Orange", 1.05, bands="Pole")
    for x in (132.5, 137.0): bollard(m, x, 159, surf(m, x, 159), .8, .07)

    # ================= Vakif gate, VB garden, east garden
    lawn = Polygon([(139.4, 151.8), (146.5, 151.8), (146.5, 156.7), (139.4, 156.7)]).union(S(145, 146.5, 141.4, 152)); G.rim("Navy", lawn, .16, .55); G.lay("Grass", lawn, .48)
    e = Edge((143.1, 154.9), (140.3, 155.7)); vb_logo(m, e if e.n[1] > 0 else e.flip(), LOW + .48, 2.4)
    for ring in (S(147.6, 150.8, 152.2, 157.2), S(147.6, 150.4, 146, 150.8)):
        ring = ring.intersection(CAMPUS.buffer(-.6)); q = G.bed("Soil", ring, "Navy", .14, .6, .5); x0, z0, x1, z1 = q.bounds
        for i, (x, z) in enumerate([(x0 + .62, z1 - .62), ((x0 + x1) / 2, z1 - .6), (x1 - .62, z1 - .62), (x0 + .6, z1 - 1.75), (x1 - .6, z1 - 1.75), (x0 + .6, z0 + .62), (x1 - .6, z0 + .62)]): bush(m, "Hedge", x, LOW + .46, z, .56, .9, i, 10, 4, .08)
        for i, (x, z) in enumerate(scatter(q, .95, 8, .7)): tuft(m, "Leaf" if i % 2 else "Gold", x, LOW + .5, z, .55, .85, i, 9)
    m.prism("Navy", obb(149.2, 151.5, 1.1, .8), LOW, LOW + 2.6); m.prism("Pole", obb(149.2, 151.5, 1.2, .9), LOW + 2.6, LOW + 2.7); m.collider(obb(149.2, 151.5, 1.1, .8), LOW, LOW + 2.7)
    for x, z in ((149, 148.4), (146, 143.2)): standard(m, x, z, LOW + .45)
    for x in (140.4, 142.1, 143.8): z = plot_z(x) - .9; y = surf(m, x, z); m.lathe("Pole", x, z, [(.4, y), (.66, y + .46), (.6, y + .46)], 12); m.flat("Soil", circle(x, z, .6, 12), y + .43); [tuft(m, "Gold", x + dx, y + .42, z + dz, .5, .55, x, 10) for dx, dz in ((0, 0), (.25, .1), (-.2, -.15), (.05, -.25))]
    # dark setts with white edge lines, pale footpath between, half-moon island at the doors
    moon = Polygon([(152.6, 131.4)] + [(159.6 + 7 * cos(t), 131.4 + 7 * sin(t)) for t in np.linspace(pi, 0, 19)])
    G.rim("White", moon, .25, .3); inner = moon.buffer(-.25); G.lay("Grass", inner, .24); hedge(m, "Hedge", [(159.6 + 6 * cos(t), 131.4 + 6 * sin(t)) for t in np.linspace(pi - .05, .05, 16)], .8, .6, g, 41, .06, .8, .24)
    for t in np.linspace(pi - .3, .3, 34): r = obb(159.6 + 4.4 * cos(t), 132.4 + 3.6 * sin(t), .3, .06, degrees(t) + 60); m.prism("Slate", r, LOW + .2, LOW + 1.5)
    m.tube("Steel", spline([(158.6, LOW + .3, 134.4), (159.4, LOW + 1.2, 134.7), (158.9, LOW + 2.2, 134.3), (160.1, LOW + 3, 134.6), (159.4, LOW + 3.8, 134.4)], 4), .14, 7); m.tube("Steel", spline([(160.4, LOW + .3, 134), (159.6, LOW + 1.6, 134.2), (160.7, LOW + 2.5, 134.5), (159.8, LOW + 3.3, 134.2)], 4), .1, 6)
    foot = Polygon([(159.9, 161), (165.0, 161), (164.4, 157), (164.6, 149), (163.4, 147.2), (161, 147.2), (159.8, 149), (160.2, 156)])
    G.lay("Cream", foot)
    wl, wr = spline([(152, 161), (154.4, 157.4), (153.7, 154), (151.9, 150), (149.6, 145), (146.6, 141.4), (146.2, 136)], 5), spline([(173.4, 161), (172.6, 154), (172.7, 147), (174.6, 141.6), (175.4, 136)], 5)
    G.lay("Setts", Polygon(wl + [(146.2, 118), (175.4, 118)] + wr[::-1]).buffer(0))
    for p in (shifted(wl, .2 if wl[0][1] > wl[-1][1] else -.2), [(160, 160.4), (159.9, 156), (159.6, 149.4)], [(164.9, 160.4), (164.6, 156), (164.8, 149.4)], shifted(wr, -.2)): stripe(m, p, g, .12)
    zebra(m, 213.8, 222.2, g); zebra(m, 187.6, 197.6, g); zebra(m, 152.4, 159.4, g, 1.9); zebra(m, 165.4, 172.6, g, 1.9)
    arrow(m, 156.6, 151.5, .1, 1, g); arrow(m, 168.4, 152.6, 0, -1, g)
    gate(m, g)
    # east garden: raised slate planters with tiered hedges
    for i, (ring, tiers) in enumerate(((S(177.2, 186.4, 151.9, 157.3).intersection(Polygon([(170, 140), (170, 160), (178, 157.2), (200, 151.4), (200, 140)])), 0), (S(177.2, 189.2, 145.6, 150.6), 1), (S(177.2, 184, 139.2, 144.4), 2))):
        for p in polys(ring.intersection(CAMPUS.buffer(-.5))):
            q = G.bed("Soil", p, "Navy", .14, .75, .62); x0, z0, x1, z1 = p.bounds
            for j in range(3): z = lerp(z0, z1, (j + .5) / 3); a = LineString([(x0 - 1, z), (x1 + 1, z)]).intersection(p.buffer(-.55)); (a.length > 1 and hedge(m, ("Hedge", "Gold", "Hedge")[j], ringless(a), (z1 - z0) / 3.4, (1.0, .55, .8)[(j + tiers) % 3], g, 50 + i * 3 + j, .07, .8, .6))
            for x, z in scatter(p, 1.5, i, .5): tuft(m, "Gold" if i else "Hedge", x, LOW + 1.1, z, .55, .75, i, 7)
    for x, z in ((179, 149.8), (182.4, 148.4), (187.6, 149.4), (180.4, 142.6)): standard(m, x, z, LOW + .6, 1.15)
    for x, z in ((188, 147.2),): cone(m, "Hedge", x, LOW + .6, z, 1.1, 4.2, 10)
    r = rect(178.2, 181.2, 140.2, 142.8); m.prism("Navy", r, LOW, LOW + 3.6); [m.rib("Pole", e, .3, e.L - .3, y, y + .1, 0, .07, "ftb") for e in edges(r) for y in np.arange(LOW + 1.4, LOW + 3.4, .24)]
    mast_sign(m)
    G.lay("Cream", S(140.2, 177.4, 110, 161)); G.lay("Cream", S(177, 189.4, 111, 158))
    q = G.lay("Grass", S(186.8, 189.4, 82, 133), .1)

    # ================= street X 189..222 and its two islands
    q = G.lay("Slab", Polygon([(198.4, 150.4), (205, 149.4), (213.4, 147.6), (212, 161), (198.4, 161)])); joints(m, q.buffer(-.05), g, (1.4, .7), -9)
    isl1 = fillet(rect(199, 209.4, 101, 133.6), 1.2, 4); isl2 = fillet([(198.4, 139.2), (211.2, 139.2), (211.6, 147.6), (205, 150.6), (198.4, 152)], .9, 4)
    G.rim("Granite", isl1, .2, .14); G.bed("Grass", rect(200, 208.4, 102, 112), "Granite", .15, .22, .2); G.lay("Setts", isl1, .1)
    G.rim("Granite", isl2, .2, .12); G.lay("Slate", isl2, .09)
    way = unary_union([S(191.4, 198.9, 72, 161), Polygon([(191.4, 143), (190.6, 148), (186.9, 154), (186.9, 161), (198.2, 161), (198.9, 147)]), S(209.5, 215.6, 72, 133.8), S(191.4, 219.6, 133, 139.6), Polygon([(209, 139), (219.6, 133), (222, 141), (228.6, 150), (211.5, 153.6), (210.4, 146)]), S(198, 210, 99, 101.2)])
    loopin = [(219.6, 126)] + spline([(219.4, 131), (221.4, 136), (225.8, 140.2), (232, 141.8), (240, 140.8), (252, 138.2), (268, 133.6), (284, 128.8), (296, 125)], 5)
    core = spline([(226, 126), (226.6, 131), (229.8, 134.8), (235, 136.2), (242, 135.3), (254, 132.4), (268, 128)], 5)
    loop = Polygon(loopin[:-9] + [(270, 128.6)] + core[::-1])
    G.lay("Granite", LineString(loopin).buffer(.22, cap_style=2), .34, "Granite"); rail(m, dens(loopin, 3), lambda x, z: g(x, z) + .34, 1.05)
    collide(m, coarse(loopin), .3, lambda x, z: g(x, z), lambda x, z: g(x, z) + 1.4)
    G.lay("Asphalt", loop.buffer(0)); G.lay("Granite", LineString(core).buffer(.22, cap_style=2), .12, "Granite")
    G.lay("Asphalt", way)
    G.lay("Setts", unary_union([S(198.8, 209.6, 72, 101.3), S(189.4, 191.5, 82, 161), S(215.5, 220, 72, 133.4), S(189, 229, 146, 161)]))
    stripe(m, [(195.1, 134), (195.1, 84)], g, .12, on=2, off=3); stripe(m, [(195.1, 150), (195.1, 140)], g, .12)
    hut(m, rect(200.6, 206, 135.9 + 4.2, 140.9 + 3.4), LOW + .1, 3.1, joints=1.8); hut(m, rect(201, 207.4, 122, 131.4), LOW + .1, 3.0, joints=2.3); hut(m, rect(200.6, 203.6, 112.8, 116.2), LOW + .1, 2.8, win=(.5, .8))
    for x, z in ((211.2, 137), (216.4, 134.6)): boom(m, x, z, LOW, (1 if x < 214 else -1), 0, 2.5, post="Orange", h=1.15)
    for x, z in ((190.6, 144.4), (197.8, 141)): boom(m, x, z, LOW, (.98 if x < 194 else -.98), 0, 3.4)
    for x, z in ((211.8, 139.4), (212.4, 141.4), (199.2, 145), (199.4, 148.4), (190.2, 146), (209, 148.4)): bollard(m, x, z, LOW + .08, 1.05, .09, "Pole")
    # ---- deck of blocks B and C
    F_ = toward(fas, -.2, 1); bridge_edge(m, F_, -1.3, 1.7)
    bridge_edge(m, toward([(187.1, 81.34), (221, 81.34)], 0, 1), -1.3, 1.1)
    ext = Polygon([(224.42, 81.3), (221, 81.3)] + fas[1:4] + [(259.99, 95.3), (235.56, 119.23), (224.42, 119.23)]).buffer(0).difference(DECK.buffer(.01))
    for p in polys(ext): m.poly("Cream", [(x, 0, z) for x, z in ringof(p.exterior)], True); m.collider(ringof(p.convex_hull.exterior), -1.2, 0) if p.area < 1 else None
    under = bc.intersection(box(187.1, 72, 300, 126)); [m.poly("Soffit", [(x, -1.28, z) for x, z in ringof(p.exterior)], False) for p in polys(under)]
    soffit_lights(m, under.buffer(-1.2), -1.33, 44, 6, "Lit", .6, 0)
    P = LineString(shifted(F_, -1.5))
    for k in range(int(P.length / 6.8) + 1):
        x, z = P.interpolate(1 + k * 6.8).coords[0]; q = P.interpolate(1.3 + k * 6.8).coords[0]; yaw = degrees(atan2(q[1] - z, q[0] - x)); r = obb(x, z, .75, 1.5, yaw)
        if x < 299: m.wall("Drum", r, g(x, z) - .4, -1.28); m.collider(r, g(x, z) - .4, -1.3)
    for x in (190, 199, 208.4, 216.6): r = rect(x - .4, x + .4, 78.6, 80.2); m.wall("Drum", r, LOW - .3, -1.28); m.collider(r, LOW, -1.3)
    for x in (226.4,): r = rect(x - .4, x + .4, 108, 109.6); m.wall("Drum", r, LOW - .3, -1.28)
    b = toward([(187.1, 72.1), (232, 72.1)], 0, 1); sheet(m, "White", b, LOW - .3, -1.28); m.collider(rect(187, 232, 71, 72.1), LOW, -1.3); e = Edge(*b)
    for a, c_ in ((191.6, 198.6), (209.8, 215.4)): t = sorted((e.L * abs(v - e.p[0]) / abs(e.q[0] - e.p[0]) for v in (a, c_))); m.panel("Void", e, t[0], t[1], LOW, -2.3, .04); m.rib("Pole", e, t[0] - .2, t[1] + .2, -2.3, -2.0, 0, .1, "flrtb")
    for a, c_ in ((200, 208.6), (217, 231)):
        t = sorted((e.L * abs(v - e.p[0]) / abs(e.q[0] - e.p[0]) for v in (a, c_))); n = 9
        for k in range(n): m.rib("Mauve", e, t[0], t[1], -5.6 + k * .45, -5.45 + k * .45, 0, .06, "ftb")
    back = [(231.9, 72.1), (231.9, 109.5), (260.6, 80.8), (284.2, 104.4), (300, 108.4)]; back = back if Edge(back[2], back[3]).n[1] > 0 else back[::-1]
    shopfront(m, back, LOW, -1.28, lambda x, z: x > 275 or 262 < x < 266)
    Q = LineString(shifted(F_, -7.6))
    for k in range(int(Q.length / 6.8) + 1):                           # second column row
        x, z = Q.interpolate(1 + k * 6.8).coords[0]; q = Q.interpolate(1.3 + k * 6.8).coords[0]; r = obb(x, z, .75, 1.1, degrees(atan2(q[1] - z, q[0] - x)))
        if x < 299 and bc.buffer(-1).contains(Point(x, z)): m.wall("Drum", r, LOW - .3, -1.28); m.collider(r, LOW, -1.3)
    r = rect(226.4, 229.2, 113, 115.8); m.prism("White", r, LOW, LOW + 2.9); m.collider(r, LOW, LOW + 2.9); e = nearest(edges(r), 227.8, 115.8); m.panel("HutGlass", e, .5, 2.3, LOW + 1, LOW + 2.2, .04)
    # forecourt: cream slabs, cube, flags, escalators
    r = rect(230.9, 235.7, 123.9, 127.3); y = LOW; m.prism("White", r, y, y + 4); m.moulding("White", r, [(0, y + 4), (.12, y + 4), (.12, y + 4.18), (-.2, y + 4.18)]); m.collider(r, y, y + 4.2); G.cut(S(231, 235.6, 124, 127.2)); e = nearest(edges(r), 233.3, 127.3)
    m.rib("Pale", e, 1.5, 2.6, y, y + 2.2, 0, .05, "flrt"); m.panel("Joint", e, 1.58, 2.52, y + .05, y + 2.12, .085); [m.panel("Joint", q, 0, q.L, y + h, y + h + .02, .032) for q in edges(r) for h in (1.35, 2.7)]
    m.tube("Steel", spline([(232.2, y + 4.1, 125.6), (232.2, y + 4.8, 125.6), (233, y + 5.15, 125.6), (234.4, y + 5.1, 125.6)], 4), .42, 12)
    for i, f in enumerate(("White", "Red", "Pale", "White", "Pale", "Red")): flagpole(m, 238.4 + i * 1.9, 129.8 - i * 1.75, LOW, 11.5, f, 35)
    m.prism("Granite", ccw([(237.6, 130), (238.6, 131), (249.2, 121.2), (248.2, 120.2)]), LOW, LOW + .1)
    for k, o in enumerate((-1.9, 0)): escalator(m, (255.6 + o, 110.4 - o * .1), (261.4 + o * .6, 98.4 - o * .35), LOW, 0.0)
    G.rim("Granite", rect(222.6, 225.6, 112, 121), .15, .16); G.lay("Grass", rect(222.6, 225.6, 112, 121), .1)
    G.lay("Cream", Polygon([(219, 119), (219, 140), (300, 140), (300, 78), (222, 78), (222, 119)]).buffer(0)); joints(m, unary_union(polys(G.last)).intersection(S(222, 300, 80, 140)).buffer(-.05), g, (2.4, 2.4), 42); q = G.fill("Slab"); joints(m, q.intersection(S(-60, 300, 143, 161)).buffer(-.05), g, (1.2, .6))
    for x, z in ((234, 134.4), (246, 131.6), (258, 128), (270.6, 124.6), (221.8, 128.6), (217.4, 126), (217.4, 108), (217.4, 94), (190.4, 128), (190.4, 112), (190.4, 98), (198.2, 137.6), (210.6, 145.6), (283, 126.6)): mast(m, x, z, g(x, z), 5.6, 2, 10)
    for x, z in ((254.7, 116.4), (248.4, 126.4), (261, 123.2), (267.6, 118), (273.4, 122.6), (280, 126)):
        m.prism("Granite", obb(x, z, 1.6, 1.6, 20), g(x, z) - .1, g(x, z) + .45, top=False); m.flat("Soil", obb(x, z, 1.6, 1.6, 20), g(x, z) + .43); m.tree("BareRed", x, g(x, z) + .4, z, 1)
    # ---- pavement side: lamps and hydrants
    for x in (-131, -100.9, -57, -22, 28, 77.6, 116.7, 161.4, 199, 238, 268): z = plot_z(x) - .45; streetlamp(m, x, z, surf(m, x, z), .15 if x > 140 else 0, 1)
    for x in (-116, -25, 61, 78.6, 163.6, 231.4): z = plot_z(x) - .6; hydrant(m, x, z, surf(m, x, z))
    m.colliders += [dict(mesh=k) for k in ("Slab", "Asphalt", "PaleSetts", "Setts", "Grass", "Cream", "Drive", "Soil")]
    drape(m); m.export()


def standard(m, x, z, y, r=1.0):
    """Ball-headed standard tree."""
    m.tube("Timber", [(x, y, z), (x + .04, y + 1.9, z)], .05, 6, False); bush(m, "Hedge", x, y + 1.6, z, r * .85, r * 1.5, 3, 11, 5, .1)


def booth(m, ring, y, h):
    """Slate-blue ribbed sentry box with an oversailing cap."""
    m.wall("Navy", ring, y, y + h); m.prism("Pole", offset(ring, .08), y - .1, y + .25)
    for e in edges(ring):
        for k in range(4): m.rib("Navy", e, 0, e.L, y + .3 + k * .28, y + .5 + k * .28, 0, .04, "ftb")
        m.panel("HutGlass", e, .18, e.L - .18, y + 1.45, y + h - .35, .05); [m.fin("Pole", e, t, .06, y + 1.45, y + h - .35, .05, .1) for t in bays(e.L - .36, 1.1)[1:-1]]
    for x, z, k in ((None, None, 0),):                                 # orange bank tiles and the louvred cooler on the roof
        for e in edges(ring): m.rib("Orange", e, e.L / 2 - .24, e.L / 2 + .24, y + .82, y + 1.3, .04, .07, "flrtb")
        cx, cz = sum(p[0] for p in ring) / 4, sum(p[1] for p in ring) / 4; b = rect(cx - .6, cx + .6, cz - 1, cz + .4); m.wall("Navy", b, y + h + .3, y + h + .95); m.flat("Pole", b, y + h + .95); [m.rib("Pole", e, .08, e.L - .08, y + h + .38 + j * .14, y + h + .45 + j * .14, 0, .02, "f") for e in edges(b) for j in range(4)]
    m.moulding("Navy", ring, [(-.05, y + h), (.35, y + h + .05), (.45, y + h + .32), (.3, y + h + .32)]); m.flat("Pole", offset(ring, .32), y + h + .3); m.collider(ring, y, y + h)


def gate(m, g):
    """Vakif's gate: thin slate-blue slab on a tapered leg and the gatehouse; orange barrier posts, bollards, flags (sw-east-08, -13)."""
    r = rect(158, 173.6, 149.8, 154.2); m.prism("Navy", r, -2.86, -2.4, bottom=True); m.prism("Navy", offset(r, -.25), -2.4, -2.3); m.collider(r, -2.9, -2.3)
    m.loft("Navy", [(LOW - .1, rect(171.7, 172.7, 150.4, 153.4)), (-2.86, rect(171.2, 173, 150, 154))], top=False); m.collider(rect(171.6, 172.8, 150.2, 153.6), LOW, -2.9)
    b = rect(160.1, 164.1, 149.9, 153.4); m.wall("Navy", b, LOW - .1, -2.86); m.collider(b, LOW, -2.9)
    for e in edges(b): m.panel("HutGlass", e, .4, e.L - .4, LOW + 1.35, -3.5, .04); [m.fin("Navy", e, t, .1, LOW + 1.35, -3.5, .04, .1) for t in bays(e.L, 1.15)[1:-1]]; m.rib("Navy", e, 0, e.L, LOW - .1, LOW + .3, 0, .06, "ft")
    m.prism("Navy", rect(160.4, 161.5, 153.5, 154.2), LOW, LOW + 1.4)
    for x, dx in ((150.9, 1), (159.4, -1), (164.4, 1), (171.3, -1)):
        m.prism("Pole", obb(x, 153.7, .9, .5), LOW, LOW + .2); boom(m, x, 153.7, LOW + .1, dx, 0, 3.7, "Flag", "Orange", 1.15, bands="Pole"); m.rib("White", Edge((x + .1, 153.88), (x - .1, 153.88)) if Edge((x + .1, 153.88), (x - .1, 153.88)).n[1] > 0 else Edge((x - .1, 153.88), (x + .1, 153.88)), .02, .18, LOW + .35, LOW + 1.05, 0, .02, "f")
    for x in (153.9, 155.6, 157.3): bollard(m, x, 154.6, surf(m, x, 154.6), 1.0, .11)
    for x in (160.9, 163): bollard(m, x, 155.8, surf(m, x, 155.8), 1.0, .1, "Pale")
    for x, f in ((159.7, "Flag"), (161.5, "Red"), (163.4, "Flag")): flagpole(m, x, 154.8, LOW + .05, 17.2 if f == "Red" else 12.4, f, -160)


def vb_logo(m, e, y, h):
    """Free-standing grey VB monogram: a leaning V bar melting into the two bows of the B, 0.55 m thick."""
    W = e.L; X = lambda t: W * t
    B = [(.10, 0), (.72, 0), (.88, .05), (.97, .16), (.98, .33), (.93, .45), (.84, .53), (.94, .61), (.98, .74), (.95, .89), (.86, .98), (.76, 1.0), (.27, 1.0), (.19, .97), (.15, .88), (0, .08), (.03, .02)]
    P = [(X(1 - a), y + b * h) for a, b in B]                          # t runs right to left seen from outside
    import mapbox_earcut as ec
    v = np.array(P); idx = ec.triangulate_float64(v, np.array([len(P)], dtype=np.uint32)).reshape(-1, 3); c = e.at(W / 2, y + h / 2, 0)
    for d, s in ((.28, 1), (-.28, -1)):
        for i, j, k in idx: q = [e.at(P[a][0], P[a][1], d) for a in (i, j, k)]; m.tri("Soffit", *q); T = m.tris["Soffit"]; n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); (n[0] * e.n[0] + n[2] * e.n[1]) * s < 0 and T.__setitem__(-1, (q[0], q[2], q[1]))
    A = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1]))
    for a, b in zip(P, P[1:] + P[:1]): q = [e.at(*a, -.28), e.at(*a, .28), e.at(*b, .28), e.at(*b, -.28)]; m.quad("Soffit", *(q if A > 0 else q[::-1]))
    for d, sgn in ((.31, 1), (-.31, -1)):                              # the two dark cuts that separate the V from the B
        for cut in ([(.29, .86), (.35, .86), (.27, .36), (.22, .22)], [(.50, .88), (.62, .88), (.47, .55), (.36, .16), (.26, .12), (.36, .42)]):
            O = [e.at(X(1 - a), y + b * h, d) for a, b in cut]
            for k in range(1, len(O) - 1): q = (O[0], O[k], O[k + 1]); n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m.tri("Pole", *(q if (n[0] * e.n[0] + n[2] * e.n[1]) * sgn > 0 else q[::-1]))
    m.collider([e.plan(0, .3), e.plan(W, .3), e.plan(W, -.3), e.plan(0, -.3)], y, y + h)


def mast_sign(m):
    """Dark wedge-shaped box on a leaning mast at the corner of the street (sw-east-08, -20)."""
    m.tube("Navy", [(185.2, LOW - .1, 148.2), (185.5, 6.5, 149)], [.6, .46], 14, False); m.collider(circle(185.3, 148.5, .7, 6), LOW, 6.3)
    hi = obb(185.6, 149.1, 4.9, 2.5, -14); m.loft("Navy", [(6.3, obb(185.6, 149.1, 4.3, 2.15, -14)), (8.1, hi)], bottom=True); m.collider(hi, 6.3, 8.1)


def escalator(m, a, b, y0, y1, w=1.55):
    """Glass-sided escalator from a up to b with flat landings."""
    e = Edge(a, b); n = 30; flat = 1.6; H = lambda t: y0 + (y1 - y0) * min(1, max(0, (t - flat) / (e.L - 2 * flat))); P = lambda t, d, y: e.at(t, y, d)
    for i in range(n):
        t0, t1 = e.L * i / n, e.L * (i + 1) / n; h0, h1 = H(t0) + .08, H(t1) + .08; level_quad(m, "Pole", [P(t0, 0, h1), P(t1, 0, h1), P(t1, w, h1), P(t0, w, h1)])
        if h1 - h0 > .01: m.quad("Steel", P(t0, 0, h0), P(t0, w, h0), P(t0, w, h1), P(t0, 0, h1)); m._fix("Steel", 2, P(t0 + 2, w / 2, h0))
    T = [0, flat, e.L - flat, e.L]
    for d in (0, w):
        for i in range(3):
            q = [P(T[i], d, H(T[i])), P(T[i + 1], d, H(T[i + 1])), P(T[i + 1], d, H(T[i + 1]) + .95), P(T[i], d, H(T[i]) + .95)]; m.quad("Clear", *q); m.quad("Clear", *q[::-1]); m.beam("Pole", P(T[i], d, H(T[i]) + .98), P(T[i + 1], d, H(T[i + 1]) + .98), .1, .08)
            q = [P(T[i], d, H(T[i]) - .75), P(T[i + 1], d, H(T[i + 1]) - .75), P(T[i + 1], d, H(T[i + 1]) + .1), P(T[i], d, H(T[i]) + .1)]; m.quad("Steel", *q); m.quad("Steel", *q[::-1])
    for i in range(3): q = [P(T[i], 0, H(T[i]) - .75), P(T[i], w, H(T[i]) - .75), P(T[i + 1], w, H(T[i + 1]) - .75), P(T[i + 1], 0, H(T[i + 1]) - .75)]; level_quad(m, "Steel", q); m.tris["Steel"][-2:] = [(p, r, s) for p, s, r in m.tris["Steel"][-2:]]
    for i in range(5): t0, t1 = e.L * i / 5, e.L * (i + 1) / 5; m.collider([e.plan(t0, 0), e.plan(t1, 0), e.plan(t1, w), e.plan(t0, w)], y0 - .2, round(H((t0 + t1) / 2), 2))


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2"]
    if "1" in which: west()
    if "2" in which: east()
