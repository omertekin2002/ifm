"""West end between the plaza deck and the ring road: terraced hedge garden, prow over the covered street, slate wall with the
institutions' names, gates, ramps and plant enclosures beside G, platform edge with picket fence, service lane of the restaurants.
Plan: satellite picture, bent onto the deck outline of the architects' plan with W(); that outline lies 8-12 m further west than
the built edge, so everything beside it moves along. Levels: Street View (west-03..-07, -15, -19, sw-west-02, -19, -23) and the
2025 aerial of the architects. Helpers for walls, hedges, huts and paving come from GroundSW.
Run: ~/.cache/ifm-dem/venv/bin/python assets/models/GroundWest.py"""
from scipy.interpolate import RBFInterpolator, RegularGridInterpolator
from shapely.geometry import MultiLineString
from shapely.ops import nearest_points, linemerge
from shapely import wkt
from GroundSW import *
from GroundSW import _u
from City import terrain

m = Model("GroundWest")
for k, a in dict(
    Slab=("Pavement", (178, 178, 172)), Setts=("Cobblestone", (108, 110, 115)), Granite=("Granite", (82, 84, 88)), Slate=("Slate", (80, 86, 91)), SlateLine=("SmoothPlastic", (56, 60, 65)),
    Burgundy=("Pavement", (124, 88, 84)), Grass=("Grass", (92, 120, 58)), Hedge=("LeafyGrass", (50, 72, 38)), Leaf=("LeafyGrass", (60, 85, 45)), LeafDark=("LeafyGrass", (43, 63, 33)),
    Gold=("LeafyGrass", (136, 126, 54)), GoldTip=("LeafyGrass", (204, 172, 70)), Box=("LeafyGrass", (50, 74, 38)), Silver=("LeafyGrass", (134, 148, 128)), Bloom=("LeafyGrass", (112, 34, 38)), Rust=("LeafyGrass", (118, 70, 46)), Wire=("Metal", (34, 82, 62)), Blade=("Metal", (146, 147, 150)), Bright=("LeafyGrass", (224, 184, 62)), Soil=("Ground", (92, 70, 56)),
    White=("SmoothPlastic", (236, 237, 235)), Precast=("Concrete", (180, 173, 167)), Shade=("Concrete", (162, 155, 149)), Diamond=("Concrete", (208, 203, 193)), Render=("Concrete", (176, 170, 169)), Taupe=("Metal", (140, 124, 124)), Planter=("Concrete", (188, 188, 184)),
    Hut=("Metal", (104, 106, 100)), HutRoof=("Concrete", (150, 150, 146)), HutGlass=("Glass", (44, 54, 56), .16), Steel=("Metal", (176, 180, 182)), Pole=("Metal", (46, 51, 60)), Timber=("Wood", (170, 92, 48)), Oak=("WoodPlanks", (122, 86, 58)), Wine=("SmoothPlastic", (112, 26, 32)), Pane=("Glass", (112, 126, 140), .2),
    Verge=("LeafyGrass", (92, 108, 56)), VergeDry=("LeafyGrass", (128, 112, 66)), VergeLight=("LeafyGrass", (104, 122, 60)),
    Slat=("WoodPlanks", (62, 45, 35)), Cream=("Metal", (212, 202, 172)), Pale=("Metal", (192, 192, 187)), Shutter=("Metal", (172, 167, 154)), JointLine=("SmoothPlastic", (128, 125, 118)), Red=("SmoothPlastic", (196, 42, 38)), Blue=("SmoothPlastic", (44, 84, 160)), Yellow=("SmoothPlastic", (226, 176, 48))).items(): m.mat(k, *a, smooth=75 if k in ("Hedge", "Box", "Gold", "Silver") else 0)
m.mat("Clear", "Glass", (150, 180, 172), .04, .8, shadow=False); m.mat("Lit", "Neon", (255, 214, 150)); m.mat("Sign", "Neon", (226, 40, 44)); m.mat("Void", "SmoothPlastic", (44, 45, 47))
rnd = random.Random(11); RT = sqrt(2); XZ = lambda p, q: ((p - q) / RT, (p + q) / RT)          # p along the prow, q outward from it

# ---- plan: deck, roads, satellite -> model ------------------------------------------------------------------------
D = [tuple(p) for p in TRACE["deck"]]; TURN = area(D) < 0


def edge(i, j):
    """Deck outline from vertex i to j, ordered so that its outward side is the kit's."""
    p = [D[k % len(D)] for k in range(i, (j if j >= i else j + len(D)) + 1)]; return p[::-1] if TURN else p


def road_edges():
    """Carriageway, kerbs and kerbside pavement as Roads.py lays them near the west end (kept in a cache, it takes half a minute)."""
    src = os.path.join(ROOT, "assets/models/Roads.py"); f = os.path.expanduser("~/.cache/ifm-dem/roads-west.wkt")
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(src):
        import Roads
        near = box(-560, -200, -310, 200); open(f, "w").write(unary_union(polys(unary_union([Roads.U, Roads.K, Roads.P]).intersection(near))).buffer(.01).wkt)
    return wkt.loads(open(f).read())


# Tops of kerb and pavement of Roads.py along the seam, read off its mesh: this paving starts exactly there.
SEAM = [(-330.0, -160.9, -6.79), (-345.0, -160.8, -5.84), (-375.0, -160.6, -3.74), (-387.0, -160.5, -3.06), (-396.0, -160.4, -2.62), (-405.0, -160.4, -2.3), (-411.0, -160.3, -2.14), (-413.9, -160.0, -2.06), (-418.8, -158.0, -1.92), (-426.2, -152.9, -1.72), (-436.1, -146.1, -1.51), (-438.5, -144.4, -1.46), (-443.2, -140.6, -1.35), (-444.3, -138.5, -1.32), (-453.0, -130.3, -1.12), (-467.4, -114.9, -0.75), (-475.6, -106.2, -0.51), (-485.8, -95.2, -0.18), (-489.9, -90.8, -0.11), (-491.6, -88.3, -0.14), (-494.8, -83.3, -0.27), (-496.4, -80.7, -0.44), (-498.0, -78.2, -0.68), (-499.2, -74, -0.9), (-504.9, -43, -3.75), (-505.3, -40.0, -3.92), (-506.1, -38.0, -4.06), (-506.6, -29.0, -4.76), (-506.4, -26.6, -4.97), (-506.1, -23.7, -5.1), (-506.1, -17.7, -5.39), (-506.1, -8.7, -5.52), (-506.1, 18.3, -5.77), (-506.1, 27.3, -5.9), (-506.1, 36.3, -6.14), (-506.1, 45.3, -6.35), (-506.1, 78.3, -7.27), (-506.7, 80.5, -7.32), (-504.7, 98.4, -7.81), (-503.1, 113.3, -8.26), (-502.4, 119.3, -8.47), (-500.8, 134.2, -9.07), (-500.0, 143.2, -9.3), (-499.3, 146.1, -9.38), (-497.8, 148.7, -9.45), (-496.0, 151.1, -9.53), (-493.9, 153.1, -9.61), (-491.2, 154.5, -9.68), (-485.4, 155.9, -9.78), (-464.6, 158.4, -10.08), (-452.6, 159.9, -10.22), (-443.6, 160.1, -10.33), (-431.6, 159.9, -10.46), (-422.7, 159.8, -10.47), (-410.7, 159.7, -10.36), (-395.7, 159.6, -10.15), (-386.7, 159.5, -9.99)]
_seam = LineString([p[:2] for p in SEAM]); _sd = np.concatenate([[0], np.cumsum([hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(SEAM, SEAM[1:])])])


def pave(x, z): return float(np.interp(_seam.project(Point(x, z)), _sd, [p[2] for p in SEAM]))


ROAD = road_edges(); WEST = unary_union([box(-560, 0, -385, 200), box(-560, -200, -330, 0)])
PAIRS = [((-449.5, 92.3), (-457.7, 92.3)), ((-420.5, 123.6), (-428, 122.2)), ((-443.2, 73), (-452.4, 73.4)), ((-436.5, 80), (-446.5, 80.3)), ((-436, 66), (-446.5, 67.4)), ((-443, 58), (-454.4, 59.4)), ((-460, 60), (-469.5, 61)),
         ((-496, 60), (-506, 60)), ((-496, 80), (-506.4, 80)), ((-496.5, 100), (-504.7, 100)), ((-495, 125), (-502, 123.5)), ((-492, 143), (-500, 144.5)), ((-486, 152.5), (-493.8, 152.3)), ((-480, 157), (-484, 156.2)), ((-470, 161), (-470, 157.9)), ((-460, 162.5), (-460, 159.2)),
         ((-450, 163), (-450, 160.2)), ((-430, 163), (-430, 160.1)), ((-471.5, 139.5), (-475, 137)), ((-476, 90.5), (-485, 88)), ((-476, 117), (-483, 114.5))] + \
        [(XZ(*a), XZ(*b)) for a, b in (((-241.8, 397), (-247, 401)), ((-230.5, 397), (-236, 401)), ((-241.8, 418), (-246.5, 419)), ((-230.5, 416), (-235.5, 418)), ((-210.7, 414.7), (-216.2, 413)), ((-205.8, 413), (-208, 414)), ((-212, 397.5), (-217, 401)))]
_w = RBFInterpolator(np.array([a for a, _ in PAIRS]), np.array([b for _, b in PAIRS]), kernel="thin_plate_spline", smoothing=2.0)


def W(pts, step=2.5, closed=False):
    """Satellite positions -> model positions; long edges are bent along."""
    p = dens(list(pts) + ([pts[0]] if closed else []), step) if step and len(pts) > 1 else list(pts); q = [tuple(map(float, r)) for r in _w(np.array(p, float))]; return q[:-1] if closed else q


def W1(x, z): return W([(x, z)], 0)[0]


FIELD = CAMPUS.buffer(1.6, join_style=2).intersection(WEST).difference(DECK).difference(ROAD)

# ---- levels -------------------------------------------------------------------------------------------------------
_edge = [p for g in polys(ROAD) for p in dens(list(g.exterior.coords), 7) if FIELD.distance(Point(p)) < .3]
_P = {}
for x, z in _edge: _P[(round(x, 1), round(z, 1))] = pave(x, z)
for x, z, y in ((-499, 62, -6.75), (-492, 63, -6.6), (-478, 63.5, -6.15), (-466, 64.5, -5.8), (-458, 70, -5.6), (-462, 84, -5.6), (-455, 95, -5.6), (-430, 120, -5.6), (-450, 70, -5.6), (-450, 88, -5.6), (-440, 100, -5.6), (-492, 73, -7.15), (-489.5, 90, -7.9), (-486, 108, -8.55),
                (-483, 121, -8.95), (-475, 137, -9.45), (-466, 145, -9.8), (-463, 131, -9.1), (-458, 120, -8.55), (*XZ(-241, 400), -8.3), (*XZ(-245, 401), -8.3), (*XZ(-237, 401), -8.3), (*XZ(-241, 407), -8.35), (-450, 143, -9.95), (-446, 154, -10.3), (-440.5, 138, -9.35), (*XZ(-212, 400), -8.0), (*XZ(-212, 386), -6.6), (*XZ(-212, 374), -5.6), (*XZ(-212, 362), -5.6),
                (-499, 29, -5.95), (-486, 29, -6.0), (-474, 29, -6.15), (-503, 6, -5.55), (-492, 10, -5.6), (-478, 14, -5.7), (-488, -4, -5.65), (-503, -29, -4.9), (-487, -36, -4.75), (-478, -42, -4.55), (-466, -48, -4.6), (-500, -14, -5.2), (-484, -26, -5.0), (-496, 52, -6.45), (-470, 53, -5.9), (-444, 152, -10.2), (-432, 152, -10.0), (-430, 147, -9.7),
                *((*XZ(t - 258.4, 389 - d), -5.6) for t in (2, 12, 22, 32, 39.5) for d in (-2.6, 2, 8, 14, 20))): _P[(x, z)] = y          # street and hall under the prow are level
_s = RBFInterpolator(np.array(list(_P)), np.array(list(_P.values())), kernel="linear", smoothing=.02)
_gx, _gz = np.arange(-516, -376, 1.0), np.arange(-60, 172, 1.0); _g = _s(np.array([(x, z) for x in _gx for z in _gz])).reshape(len(_gx), len(_gz))
_t = np.array([[max(terrain(x + i, z + j) for i in (-2, 0, 2) for j in (-2, 0, 2)) + .24 for z in _gz] for x in _gx]); _i = RegularGridInterpolator((_gx, _gz), np.maximum(_g, _t), bounds_error=False, fill_value=None)
_memo = {}


def S(x, z):
    """Streets, drives and pavements south of Z -60."""
    k = (round(x, 2), round(z, 2))
    if k not in _memo:
        e = ROAD.distance(Point(x, z)); v = float(_i((x, z))); _memo[k] = lerp(pave(x, z), v, smooth((e - 2) / 5)) if e < 7 else v
    return _memo[k]


Cw, Ew = (-422.8, 155.8), (-428.8, 147.1); FOOT = (-435.6, 156.7)                                      # corner of the slate wall, end of its leg, foot of the lawn shelf
LEG = hypot(Cw[0] - Ew[0], Cw[1] - Ew[1])
_c = (-392.0, 160.55); ROADLEG = [Cw] + [(lerp(lerp(v[0], _c[0], t), lerp(_c[0], -385, t), t), lerp(lerp(v[1], _c[1], t), lerp(_c[1], 160.55, t), t)) for v in ((-399.0, lerp(_c[1], Cw[1], 7 / (_c[0] - Cw[0]))),) for t in (0, .25, .5, .75, 1)]      # leaves the neighbour's wall in line, then runs straight to the corner


def T(x, z):
    """Lower public terrace behind the slate wall; joins the promenade of GroundSW1 at X -385, Y -3.4."""
    a, b = Cw, Ew; q = Point(x, z); leg, road = LineString([a, b]), LineString(ROADLEG)
    y = min(lerp(-4.95, -3.4, smooth((x + 420) / 28)), lerp(-4.8, -5.9, min(1, hypot(x - a[0], z - a[1]) / LEG)) - .12 + .13 * leg.distance(q))
    return min(y, stop(x, z) - .12 + .13 * road.distance(q)) if x < -403 else y if x > -399 else lerp(min(y, stop(x, z) - .12 + .13 * road.distance(q)), y, smooth((x + 403) / 4))


stop = lambda x, z: lerp(-4.8, -7.4, min(1, max(0, (x - Cw[0]) / (-385 - Cw[0]))))        # top of the slate wall on the road


def N(x, z):
    """Service yard between the restaurants and H's rear: falls with the ring road."""
    return pave(x, z) - .3 * smooth((ROAD.distance(Point(x, z)) - 1) / 8) * smooth((-333 - x) / 10)


def slabs(m, key, path, lo, hi, run=1.2, course=.6, d=.035, w=.022, grid=None, hole=None, least=.12):
    """Stack-bond joints on a slate wall: level courses cut off exactly at foot and coping. grid = height of one joint
    (else counted down from the highest point), hole = (s0, s1, head) an opening the joints stop at."""
    L = LineString(path); n = max(1, round(L.length / run)); H = [(num(lo)(*p), num(hi)(*p)) for p in path]; top = max(h for _, h in H) if grid is None else grid; f = shifted(path, d)
    D_ = np.concatenate([[0], np.cumsum([hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])])])
    for i in range(1, n):
        q = i * L.length / n; c = L.interpolate(q).coords[0]; a, b = shifted([L.interpolate(q - w / 2).coords[0], L.interpolate(q + w / 2).coords[0]], d); y0, y1 = (float(np.interp(q, D_, [h[j] for h in H])) for j in (0, 1))
        if hole and hole[0] - .01 < q < hole[1] + .01: y0 = hole[2]
        if y1 - y0 > least: m.quad(key, (a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]))
    for a, b, (la, ha), (lb, hb), s, e_ in zip(f, f[1:], H, H[1:], D_, D_[1:]):
        l = e_ - s
        if l < .05: continue
        for k in range(floor((min(la, lb) - top) / course), ceil((max(ha, hb) - top) / course) + 1):
            y = top + k * course; t0, t1 = 0.0, 1.0
            for u, v in ((y - la - .03, y - lb - .03), (ha - y - .05, hb - y - .05)):            # inside where both are positive
                if u <= 0 and v <= 0: t1 = -1
                elif u < 0: t0 = max(t0, u / (u - v))
                elif v < 0: t1 = min(t1, u / (u - v))
            for x0, x1 in ([(t0, t1)] if not hole or y > hole[2] else [(t0, min(t1, (hole[0] - s) / l)), (max(t0, (hole[1] - s) / l), t1)]):
                if (x1 - x0) * l > .08: p, q = [(lerp(a[0], b[0], x), lerp(a[1], b[1], x)) for x in (x0, x1)]; m.quad(key, (p[0], y, p[1]), (p[0], y + w, p[1]), (q[0], y + w, q[1]), (q[0], y, q[1]))


# ---- small parts --------------------------------------------------------------------------------------------------
def face(key, q, c): m.quad(key, *q); m._fix(key, 2, c)


def leafy(key, path, w, h, level, seed=1, tip=None, per=12, base=0.0, step=1.7, rough=.07):
    """Hedge with loose leaves; `tip` is the colour of the young shoots."""
    if LineString(path).length < .7: return
    if key == "Hedge": key, tip, per = "Box", ("Leaf", "Leaf", "LeafDark"), round(5 + 5 * h)
    hedge(m, key, path, w, h, level, seed, rough, step, base); g = random.Random(seed); P = along(path, step); L = P[-1][4]
    for _ in range(int(L * per * .88) if tip else 0):
        i = min(int(g.random() * (len(P) - 1)), len(P) - 2); f = g.random(); x, z = lerp(P[i][0], P[i + 1][0], f), lerp(P[i][1], P[i + 1][1], f); ux, uz = P[i][2], P[i][3]; o = g.uniform(-.56, .56); v = 1.02 if abs(o) < .4 else g.uniform(.35, .95)
        c = (x + uz * o * w, level(x, z) + base + h * v + .03, z - ux * o * w); a, r = g.uniform(0, tau), g.uniform(.06, .12); A = [(c[0] + r * cos(a + k), c[1] + (.07 if k == 0 else 0) + (0 if abs(o) < .4 else r * sin(a + k)), c[2] + r * sin(a + k)) for k in (0, 2.1, 4.2)]
        n = np.cross(np.subtract(A[1], A[0]), np.subtract(A[2], A[0])); m.tri(tip if isinstance(tip, str) else tip[_ % len(tip)], *(A if n[1] + (n[0] * uz - n[2] * ux) * o * 3 > 0 else (A[0], A[2], A[1])))


def lines_in(line, poly, least=.8):
    g = line.intersection(poly); return [[tuple(c[:2]) for c in l.coords] for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length > least]


def spare(line, boxes, w):
    """Pieces of a hedge line that stay clear of the cube planters."""
    g = LineString(line)
    if boxes: g = g.difference(unary_union([b.buffer(w / 2 + .14, join_style=2) for b in boxes]))
    return [[tuple(c[:2]) for c in l.coords] for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length > .9]


def settle(x, z, s, yaw, poly, edge=.35):
    """Move a cube planter inwards until it stands wholly on the soil of its bed; None if there is no room near by."""
    a = poly.buffer(-edge); b = lambda x, z: Polygon(obb(x, z, s, s, yaw))
    if a.contains(b(x, z)): return x, z, b(x, z)
    for k in np.arange(.55, .78, .05):
        c = a.buffer(-s * k)
        if c.is_empty: return None
        q = nearest_points(c, Point(x, z))[0]
        if q.distance(Point(x, z)) > 2.2: return None
        if a.contains(b(q.x, q.y)): return q.x, q.y, b(q.x, q.y)
    return None


def blossom(poly, y, seed, keys=("Bright", "Bright", "Bloom"), pitch=.62, low=1.0):
    """Bedding plants set in staggered rows, one small cushion each (aerial 2025)."""
    g = random.Random(seed); lv = num(y)
    for p in polys(poly):
        prepare(p); x0, z0, x1, z1 = p.bounds; c = .7071; U0, U1, V0, V1 = min(x0 * c + z0 * c, 1e9), x1 * c + z1 * c, z0 * c - x1 * c, z1 * c - x0 * c
        for j in range(int((V1 - V0) / pitch) + 1):
            for i in range(int((U1 - U0) / pitch) + 1):
                u, v = U0 + (i + .5 * (j % 2)) * pitch + g.uniform(-.06, .06), V0 + j * pitch + g.uniform(-.06, .06); x, z = u * c - v * c, u * c + v * c
                if not p.contains(Point(x, z)): continue
                y = lv(x, z); r, h, a = g.uniform(.22, .3) * (2 - low), g.uniform(.17, .26) * low, g.random(); k = g.choice(keys) if "Rust" in keys else keys[(j // 2) % len(keys)]; q = [(x + r * cos(a + n * tau / 5), y + .04, z + r * sin(a + n * tau / 5)) for n in range(5)]
                for n in range(5): m.tri(k, q[(n + 1) % 5], q[n], (x, y + h, z))


def cube(x, z, y, kind="Slim", scale=1.0, s=1.3, h=1.05, yaw=45, key="Planter"):
    """White-grey cube planter with its tree, slightly wider at the top."""
    r = obb(x, z, s, s, yaw); m.loft(key, [(y - .25, offset(r, -.09)), (y + h, r)], top=False); m.flat(key, r, y + h, True, [offset(r, -.08)[::-1]]); m.wall(key, offset(r, -.08), y + h - .12, y + h, inward=True); m.flat("Soil", offset(r, -.08), y + h - .1)
    m.tree(kind, x, y + h - .1, z, scale); m.collider(r, y, y + h)


def pickets_(path, level, h=1.35, pitch=.34, post=2.7):
    """White palisade: flat pointed bars on two rails, a wider post every 2.5 m; seen from both sides."""
    L = LineString(path); n = max(2, round(L.length / pitch)); k = max(1, round(post / pitch)); lv = num(level)
    for i in range(n + 1):
        s = L.length * i / n; x, z = L.interpolate(s).coords[0]; a, b = L.interpolate(max(0, s - .05)).coords[0], L.interpolate(min(L.length, s + .05)).coords[0]; u = _u(a, b); w = .062 if i % k == 0 else .034; y = lv(x, z); t = y + h + (.06 if i % k == 0 else 0)
        for f in (1, -1): p, q = (x - u[0] * w * f, z - u[1] * w * f), (x + u[0] * w * f, z + u[1] * w * f); m.quad("White", (p[0], y, p[1]), (p[0], t - .1, p[1]), (q[0], t - .1, q[1]), (q[0], y, q[1])); m.tri("White", (p[0], t - .1, p[1]), (x, t, z), (q[0], t - .1, q[1]))
    for v in (.22, h - .32):
        for p in (path, path[::-1]): sheet(m, "White", p, lambda x, z: lv(x, z) + v, lambda x, z: lv(x, z) + v + .06, .02)
    for a, b in zip(coarse(path), coarse(path)[1:]):
        if hypot(b[0] - a[0], b[1] - a[1]) > .4: c, d = shifted([a, b], -.12); m.collider([a, b, d, c], round(min(lv(*a), lv(*b)), 2), round(max(lv(*a), lv(*b)) + h, 2))


def panels(key, path, lo, hi, pitch=4.0, line="JointLine", d=.03):
    """Vertical panel joints on a wall."""
    lo, hi = num(lo), num(hi)
    for a, b in zip(path, path[1:]):
        e = Edge(a, b)
        for t in bays(e.L, pitch)[1:-1]: x, z = e.plan(t); m.quad(line, *[e.at(tt, y, d) for tt, y in ((t - .013, lo(x, z)), (t - .013, hi(x, z)), (t + .013, hi(x, z)), (t + .013, lo(x, z)))])


def fascia(path, lo=-2.1, hi=.3, key="White", inner=.32, glass=.75, pitch=3.0, course=True):
    """Deck edge: smooth parapet band outside, coping, inner face down to the paving, glass above."""
    sheet(m, key, path, lo, hi); back = shifted(path, -inner); sheet(m, key, back[::-1], -.02, hi)
    for a, b, c, d in zip(path, path[1:], back[1:], back):
        for y, up in ((hi, True), (lo, False)): m.poly(key, [(p[0], y, p[1]) for p in (a, b, c, d)], up)
    panels(key, path, lo, hi, pitch)
    if course: sheet(m, "JointLine", path, (lo + hi) / 2 - .01, (lo + hi) / 2 + .01, .03)
    if glass: rail(m, shifted(path, -.16), lambda x, z: hi, glass)
    collide(m, coarse(path), inner, lo, hi + (glass or 0))


def band(path, lo=-2.1, hi=.3, key="White", inner=.45, glass=.75, pitch=3.0):
    """Deck edge: one smooth band with hairline upright joints, broad coping, glass above set back from the edge. The soffit closes it below."""
    sheet(m, key, path, lo, hi); back = shifted(path, -inner); sheet(m, key, back[::-1], -.02, hi)
    for a, b, c, d in zip(path, path[1:], back[1:], back): m.poly(key, [(p[0], hi, p[1]) for p in (a, b, c, d)], True)
    panels(key, path, lo, hi, pitch, "Shade")
    if glass: rail(m, shifted(path, -.3), lambda x, z: hi, glass)
    collide(m, coarse(path), inner, lo, hi + (glass or 0))


def skin(key, path, lo, hi=.3, line="JointLine", pitch=4.0, inner=.3, back=True):
    """Solid wall under the deck edge with its upstand."""
    sheet(m, key, path, lo, hi)
    if back:
        b = shifted(path, -inner); sheet(m, key, b[::-1], -.02, hi)
        for p, q, r, s in zip(path, path[1:], b[1:], b): m.poly(key, [(c[0], num(hi)(*c), c[1]) for c in (p, q, r, s)], True)
    if line: panels(key, path, lo, hi, pitch, line)
    collide(m, coarse(path), .3, -11, hi)


def under(path, depth, floor=None):
    """Plan of the covered strip behind a stretch of the deck edge."""
    a = LineString(path).buffer(-depth, single_sided=True, join_style=2, mitre_limit=2.5); b = LineString(path).buffer(depth, single_sided=True, join_style=2, mitre_limit=2.5)
    q = max((a, b), key=lambda g: g.intersection(DECK).area).intersection(DECK).difference(PLAN["G"].buffer(.3)); return max(polys(q.buffer(0)), key=lambda p: p.area)


def back_wall(u, keep=.12):
    """Inner boundary of a covered strip, facing the strip."""
    g = u.exterior.difference(DECK.exterior.buffer(keep)); from shapely.ops import linemerge
    g = linemerge(g) if g.geom_type == "MultiLineString" else g; out = []
    for l in getattr(g, "geoms", [g]):
        if l.length < .6: continue
        p = [tuple(c[:2]) for c in l.simplify(.05).coords]; a, b = p[0], p[1]; v = _u(a, b); c = Point((a[0] + b[0]) / 2 + v[1] * .2, (a[1] + b[1]) / 2 - v[0] * .2); out.append(p if u.contains(c) else p[::-1])
    return out


def louvres(e, t0, t1, y0, y1, d=.02, key="Pole", back="Void", step=.2, frame="Hut"):
    """Weather louvre: dark ground, sloping blades, frame."""
    m.panel(back, e, t0, t1, y0, y1, d); n = max(2, round((y1 - y0) / step)); s = (y1 - y0) / n
    for i in range(n): y = y0 + i * s; m.quad(key, e.at(t0, y + s * .1, d + .1), e.at(t0, y + s * .72, d + .02), e.at(t1, y + s * .72, d + .02), e.at(t1, y + s * .1, d + .1))
    if frame:
        for a, b, c, f in ((t0 - .08, t0, y0 - .08, y1 + .08), (t1, t1 + .08, y0 - .08, y1 + .08), (t0, t1, y1, y1 + .08), (t0, t1, y0 - .08, y0)): m.rib(frame, e, a, b, c, f, 0, d + .13, "flrtb")


def guard(ring, y, h=3.35, glass=(0, 1, 2, 3), fins=3):
    """Guard house of the west gates: olive-grey panels, stacked eaves, dark glass between orange fins."""
    m.wall("Hut", ring, y - .4, y + h - .7); m.collider(ring, y, y + h); t = y + h - .7
    for i, e in enumerate(edges(ring)):
        if i in glass and e.L > 1.6:
            a, b = e.L * .22, e.L * .78; m.panel("HutGlass", e, a, b, y + .15, t - .15, .03); m.rib("Pole", e, a, b, y + 1.05, y + 1.11, .03, .07, "ftb")
            for k in range(fins): s = a + (b - a) * k / (fins - 1); m.rib("Timber", e, s - .07, s + .07, y + .05, t, 0, .2, "flr")
        for s in (e.L * .12, e.L * .88): m.panel("Pole", e, s - .012, s + .012, y, t, .03)
    m.moulding("Hut", ring, [(-.05, t - .02), (.32, t + .02), (.32, t + .24), (.14, t + .24), (.14, t + .32), (.62, t + .34), (.62, t + .72), (.5, t + .72)]); m.flat("HutRoof", offset(ring, .52), t + .7)


def mast_(x, z, y, h=5.9, yaw=0.0):
    """Square blue-black light column, small spot heads close to the shaft over its upper third, in turn on all four sides."""
    r = obb(x, z, .27, .27, yaw); m.prism("Pole", r, y - .1, y + h); E = edges(r)
    for i in range(6): t = y + h - .75 - .27 * i; e = E[(0, 2, 1, 3)[i % 4]]; m.rib("Pole", e, .055, .215, t - .08, t + .08, 0, .15, "flrtb")


def flag_(x, z, y, h, kind, yaw=None):
    """Pole with the national flag, or a white one: the centre's on the first pole of a group, the wealth fund's on the last (west-04). The wind comes from flags.py."""
    flagpole(m, x, z, y, h, "Turkey" if kind == "Red" else "Fund" if x in (-500.2, -434.2) else "Centre", hoist=1.75 if kind == "Red" else 1.4)


def cage(poly, level, h=2.05, gate=None):
    """Green welded-wire fence round the switchgear, posts every 2.3 m, seen through from both sides; open against the plaza wall."""
    g = poly.exterior.difference(DECK.buffer(.3)); g = linemerge(g) if g.geom_type == "MultiLineString" else g; lv = num(level)
    for l in getattr(g, "geoms", [g]):
        C = [tuple(c[:2]) for c in l.coords]
        for a, b in zip(C, C[1:]):
            e = Edge(a, b)
            if e.L < .3: continue
            B = bays(e.L, 2.3); Y = lambda t: lv(*e.plan(t)); door = gate is not None and LineString([a, b]).distance(Point(gate)) < .05
            for t in B: x, z = e.plan(t); m.prism("Wire", obb(x, z, .08, .08, degrees(atan2(e.u[1], e.u[0]))), Y(t) - .2, Y(t) + h + .1)
            for t0, t1 in zip(B, B[1:]):
                for d, s in ((.012, 1), (-.012, -1)):
                    q = lambda u0, u1, v0, v1: m.quad("Wire", *(lambda k: k if s > 0 else k[::-1])([e.at(u0, Y(u0) + v0, d), e.at(u0, Y(u0) + v1, d), e.at(u1, Y(u1) + v1, d), e.at(u1, Y(u1) + v0, d)]))
                    for v in (.08, .55, 1.02, 1.49, h - .06): q(t0, t1, v, v + .024)
                    n = max(2, round((t1 - t0) / .4))
                    for i in range(1, n): t = lerp(t0, t1, i / n); q(t - .008, t + .008, .06, h)
            m.collider(obb(*e.plan(e.L / 2), e.L, .12, degrees(atan2(e.u[1], e.u[0]))), lv(*e.plan(e.L / 2)) - .3, lv(*e.plan(e.L / 2)) + h)
            if door: x, z = gate; t = nearest_t(e, x, z); [m.rib("Wire", e, u - .06, u + .06, Y(u), Y(u) + h - .1, -.05, .05, "flrkt") for u in (t - .6, t + .6)]; m.rib("Wire", e, t - .6, t + .6, Y(t) + h - .22, Y(t) + h - .1, -.05, .05, "fktb"); m.rib("Wire", e, t - .6, t + .6, Y(t) + .05, Y(t) + .15, -.05, .05, "fkt")


def post(x, z, y, key="Pole", h=1.0): m.prism(key, obb(x, z, .12, .12, 45), y - .05, y + h)


def cones(pts, level):
    for x, z in pts: post(x, z, level(x, z))


# ---- 1. the garden ------------------------------------------------------------------------------------------------
PROW = edge(18, 19); PRW = LineString(PROW); Eprow = Edge(*PROW)
LANE = PRW.buffer(2.9, cap_style=2).union(LineString(edge(17, 18)).buffer(1.2))
A_ = W([(-479, 87.5), (-474, 90.6), (-466, 92.3), (-456, 102.5), (-447.5, 111.5), (-443, 117), (-436, 125), (-427, 134.5)], 2); A_line = LineString(A_)
OUT = Polygon(W([(-476.2, 73), (-475, 70.4), (-472.8, 69), (-463.6, 68.6), (-460, 70.8), (-455.8, 77), (-455.2, 87), (-452, 92), (-440, 103), (-428, 115.5), (-418, 126), (-421.5, 124.6), (-442, 144.8), (-445.5, 143.4), (-449, 140), (-456.8, 131), (-456.4, 129.4), (-466.2, 127.6), (-471, 123.4), (-475.6, 118.4), (-476.2, 116.6)], 2, True)).buffer(0)
r2 = lambda p, q0=350, q1=420, n=2: [XZ(p, q0 + (q1 - q0) * i / (n - 1)) for i in range(n)]
DRIVE = Polygon([XZ(-215.8, 345), XZ(-208, 345), XZ(-208, 416), XZ(-215.8, 414)])                  # drive from the entry up under the plaza
SLOT = Polygon([XZ(-247, 401), XZ(-235.6, 401), XZ(-235.6, 432), XZ(-247, 432)])               # car-park ramp between the two halves
GARDEN = max(polys(OUT.difference(LANE).difference(DECK).difference(DRIVE.buffer(.32))), key=lambda p: p.area)
YL = (-5.6, -6.4, -7.2, -8.0)
upper_side = Polygon(A_ + [(-400, 100), (-440, 60), (-500, 60)]).buffer(0)
UL = GARDEN.intersection(upper_side); LOWER = GARDEN.difference(upper_side).difference(SLOT).difference(Polygon([XZ(-247, 396), XZ(-235.6, 396), XZ(-235.6, 402), XZ(-247, 402)])); near_ = lambda d: A_line.buffer(d)
TIERS = [UL, LOWER.intersection(near_(6.4)), LOWER.intersection(near_(12)).difference(near_(6.4)), LOWER.difference(near_(12))]


def tier_at(x, z):
    q = Point(x, z)
    for p, y in zip(TIERS, YL):
        if p.contains(q): return y
    return None


def terrace(p, y, foot, cap=.3, key="Slate", lip=.14):
    """One level of the garden: slate riser with coping wherever the ground outside is lower. The outline is cut where the
    neighbouring level changes; every piece then goes down below the lowest ground on its outer side."""
    ext = p.exterior; at = {round(ext.project(Point(c)), 3) for c in dens(list(ext.coords), 2.0)[:-1]} | {0.0}
    for o in [q for t in TIERS for q in polys(t)] + [SLOT, DRIVE]:
        if o.equals(p) or ext.distance(o) > .05: continue
        g = ext.intersection(o.buffer(.04)); at |= {round(ext.project(Point(c)), 3) for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" for c in (l.coords[0], l.coords[-1])}
    at = sorted(at); at = [v for v, w in zip(at, at[1:] + [ext.length + 9]) if w - v > .02]; ring = [ext.interpolate(v).coords[0][:2] for v in at]; ring = ring if area(ring) > 0 else ring[::-1]; ring.append(ring[0]); run = []
    def flush():
        if len(run) > 1:
            pth = list(run); lo = lambda x, z: min(foot(x, z), S(x, z)) - .5; sheet(m, key, pth, lo, y + lip); slabs(m, "SlateLine", pth, S, y + lip, 1.25, .42, .03, .018); b = shifted(pth, -cap); sheet(m, key, b[::-1], y, y + lip)
            for i in range(len(pth) - 1): level_quad(m, "Granite", [(pth[i][0], y + lip, pth[i][1]), (b[i][0], y + lip, b[i][1]), (b[i + 1][0], y + lip, b[i + 1][1]), (pth[i + 1][0], y + lip, pth[i + 1][1])])
            collide(m, coarse(pth), .3, min(foot(*c) for c in pth) - .3, y + lip)
        run.clear()
    for a, b in zip(ring, ring[1:]):
        u = _u(a, b); f = min(foot(lerp(a[0], b[0], t) + u[1] * .12, lerp(a[1], b[1], t) - u[0] * .12) for t in (.15, .5, .85))
        if y - f > .06:
            if not run: run.append(a)
            run.append(b)
        else: flush()
    flush()


def foot_of(x, z):
    q = Point(x, z)
    for p, y in zip(TIERS, YL):
        if p.contains(q): return y
    if SLOT.contains(q): return S(x, z) - .2
    return S(x, z)


def garden():
    basin = Polygon([XZ(p, q) for p, q in [(-256, 392.4), (-228, 392.4)] + [(-228 - 28 * i / 12, 392.6 + 3.4 * sin(pi * i / 12) ** .6) for i in range(1, 12)]]).intersection(UL.buffer(-.1))
    for i, (p, y) in enumerate(zip(TIERS, YL)):
        lv = lambda x, z, y=y: y
        for q in polys(p): terrace(q, y, foot_of) if i else None
        s = Site(m, p.buffer(0), lv)
        if i == 0:                                                     # lawn with a white kerb toward the street and the basin strip
            kerb = p.difference(p.buffer(-.34, join_style=2)).difference(LineString(A_).buffer(1.2)); s.lay("White", kerb, .3); skirt(m, "White", p, lambda x, z: 0, -8.7, y + .3, lambda x, z: A_line.distance(Point(x, z)) > .7 and foot_of(x, z) is not None); skirt(m, "White", kerb, lv, 0, .3)
            rim = basin.buffer(.28).difference(basin).intersection(p); s.lay("White", rim, .22, "White"); s.cut(basin); [m.wall("Void", ringof(b.exterior), y - .5, y + .22, inward=True) or m.flat("HutGlass", ringof(b.exterior), y - .42) for b in polys(basin)]
            for q0 in range(-252, -228, 4): c = LineString([XZ(q0, 391), XZ(q0, 398)]).intersection(basin); c.length > .4 and m.beam("Pole", (c.coords[0][0], y - .38, c.coords[0][1]), (c.coords[-1][0], y - .38, c.coords[-1][1]), .07, .05, False)
            for q in polys(p): terrace_edge(q, y)
            band = p.intersection(near_(3.4)); s.lay("Leaf", band, .02); s.fill("Grass")
        else: s.lay("Leaf", p, .0)
    rows = lambda i, d: lines_in(A_line.offset_curve(d if up_is_left else -d), TIERS[i].buffer(-.5))
    up_is_left = upper_side.contains(Point(A_line.offset_curve(1).interpolate(.5, normalized=True)))
    CUBE = [[], [], [], []]; n = 0                                         # per level: tree, x, z, outline of the planter
    # cubes with trees, positions read off the satellite picture and the aerial
    C = [("Magnolia", -475, 73.8), ("Slim", -475, 81.5), ("Clipped", -475, 88.6), ("Magnolia", -468.4, 90.6), ("BareRed", -461.6, 96.2), ("Clipped", -456, 101.6), ("Olive", -450.4, 107.6), ("Magnolia", -444.6, 113.8), ("Olive", -438.4, 121), ("Clipped", -432.6, 127.6),
         ("Olive", -469.5, 79), ("BareRed", -464.5, 84.5), ("BareRed", -462, 77), ("Clipped", -474.4, 97.4), ("Clipped", -469, 99.8), ("Clipped", -462.8, 105.8), ("Slim", -456.6, 112), ("Slim", -474.6, 105.6), ("Clipped", -469.4, 109), ("Slim", -464, 114), ("Clipped", -474.4, 113.4), ("Clipped", -469, 118), ("Magnolia", -462.6, 123.8), ("Slim", -444.4, 121), ("Clipped", -437.8, 128), ("Clipped", -450.8, 122.6), ("Slim", -445.2, 128.6), ("Clipped", -439.4, 134), ("Magnolia", -453.6, 127.6), ("Clipped", -447.6, 133.6), ("Slim", -441.8, 139.4)]
    for k, x, z in C:
        x, z = W1(x, z); i = min(range(4), key=lambda i: TIERS[i].distance(Point(x, z)) if not TIERS[i].is_empty else 99); q = [settle(x, z, 1.45, 45, p, .34) for p in polys(TIERS[i]) if p.distance(Point(x, z)) < 1.5]; q = [v for v in q if v]
        if q and all(q[0][2].distance(b) > 1 for *_, b in CUBE[i]): CUBE[i].append((k, *q[0]))
    def row(i, d, key, w, h, tip=None, per=16, cut=None):
        nonlocal n
        for l in rows(i, d):
          for l in spare(l, [b for *_, b in CUBE[i]], w):
            for q in ([l] if not cut else [[tuple(c[:2]) for c in substring(LineString(l), a, min(a + cut[0], LineString(l).length)).coords] for a in np.arange(0, LineString(l).length - 1, cut[0] + cut[1])]):
                n += 1; leafy(key, q, w, h, lambda x, z: YL[i], n, tip, per)
    def bed(i, d0, d1): return TIERS[i].intersection(near_(max(d0, d1))).difference(near_(min(d0, d1))).buffer(-.12).difference(unary_union([b.buffer(.3) for *_, b in CUBE[i]]))
    # top: clipped green row with the cubes in it, gold in front of the coping
    row(0, 2.6, "Hedge", .95, .62); row(0, 1.35, "Gold", 1.2, .55, ("GoldTip", "GoldTip", "Leaf"), 14, (15, 5))
    row(1, -1.35, "Hedge", 1.5, .8); row(1, -2.75, "Silver", .8, .62); blossom(bed(1, 3.4, 5.0), YL[1], 3); row(1, -5.5, "Hedge", .7, .3)
    row(2, -7.5, "Hedge", 1.4, .62); row(2, -8.75, "Silver", .5, .4); blossom(bed(2, 9.2, 10.4), YL[2], 5, ("Bloom", "Bright")); row(2, -11.0, "Gold", .9, .42, ("GoldTip", "GoldTip", "Leaf"), 13)
    row(3, -13.5, "Hedge", 1.5, .95); box3 = [b for *_, b in CUBE[3]]
    for p in polys(TIERS[3]):                                          # clipped hedge behind the wall all round the lowest level, shrubs inside it
        ins = p.buffer(-1.0, join_style=2)
        for q in polys(ins):
            for l in lines_in(LineString(q.exterior.coords), TIERS[3].difference(near_(14.6)), 1.2):
                for v in spare(l, box3, 1.1): n += 1; leafy("Hedge", v, 1.15, .92, lambda x, z: YL[3], n)
        for i, (x, z) in enumerate(scatter(p.buffer(-2.0).difference(near_(14.8)).difference(unary_union(box3).buffer(.5)), 1.25, 17, .1)): cone(m, ("Leaf", "Silver", "Gold")[i % 3], x, YL[3] - .02, z, .5, rnd.uniform(.4, .62), 6, i)
    west = lines_in(LineString(W([(-475, 72), (-475, 89)])), UL.buffer(-.5)); [leafy("Hedge", v, .9, .6, lambda x, z: YL[0], 31) for l in west for v in spare(l, [b for *_, b in CUBE[0]], .9)]
    for l in lines_in(LineString(W([(-473.5, 70.6), (-464.2, 70.2), (-461, 72.2), (-457.4, 78)])), UL.buffer(-.4)): [leafy("Gold", v, .8, .45, lambda x, z: YL[0], 32, "GoldTip") for v in spare(l, [b for *_, b in CUBE[0]], .8)]
    for l in lines_in(LineString([XZ(-226, 392.7), XZ(-217.5, 392.7)]), UL.buffer(-.3)): [leafy("Gold", v, .7, .4, lambda x, z: YL[0], 33, "GoldTip") for v in spare(l, [b for *_, b in CUBE[0]], .7)]
    for i, (y, L_) in enumerate(zip(YL, CUBE)):
        for k, x, z, _ in L_: cube(x, z, y, k, {"Olive": 1.25, "Slim": 1.0, "BareRed": 1.05, "Magnolia": .8, "Clipped": .85}[k] * rnd.uniform(.92, 1.1), 1.45)
    for x, z in ((-474, 86), (-468, 97), (-456.5, 108.6), (-444.6, 121), (-435.5, 132.4), (-473.6, 106), (-460.4, 119.6), (-447.6, 134)):
        x, z = W1(x, z); y = tier_at(x, z)
        if y is not None: mast_(x, z, y, 5.6, 45)
    portal()


def terrace_edge(p, y):
    """Retaining side of the lawn above the drive and above the next bed."""
    ring = dens(list(p.exterior.coords), 2.0); ring = ring[::-1] if area(ring[:-1]) < 0 else ring; run = []
    for a, b in zip(ring, ring[1:]):
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if A_line.distance(Point(c)) < .7: run.append((a, b))
    if not run: return
    k = max(range(len(run)), key=lambda i: hypot(run[i][0][0] - run[i - 1][1][0], run[i][0][1] - run[i - 1][1][1])); run = run[k:] + run[:k]; pth = [run[0][0]] + [b for _, b in run]
    along_ = lambda c: (c[0] + c[1]) / RT; gate = lambda a, b: -247 < (along_(a) + along_(b)) / 2 < -235.6      # the car-park mouth stays open
    fine = [pth[0]]
    for a, b in zip(pth, pth[1:]):
        fine += [(lerp(a[0], b[0], f), lerp(a[1], b[1], f)) for f in sorted((v - along_(a)) / (along_(b) - along_(a) or 1e-9) for v in (-247, -235.6)) if .001 < f < .999] + [b]
    for a, b in zip(fine, fine[1:]): sheet(m, "Slate", [a, b], -5.9 if gate(a, b) else -8.9, y + .16); gate(a, b) or slabs(m, "SlateLine", [a, b], S, y + .16, 1.25, .42, .03, .018)
    b = shifted(pth, -.55); sheet(m, "Granite", b[::-1], y, y + .16); collide(m, coarse(pth), .4, -8.4, y + .16)
    for i in range(len(pth) - 1): level_quad(m, "Granite", [(pth[i][0], y + .16, pth[i][1]), (b[i][0], y + .16, b[i][1]), (b[i + 1][0], y + .16, b[i + 1][1]), (pth[i + 1][0], y + .16, pth[i + 1][1])])


def portal():
    """Car-park mouth in the middle of the garden: black sign band CIKIS / OTOPARK over a dark opening (west-19)."""
    a, b = XZ(-247, 401), XZ(-235.6, 401); e = Edge(a, b); e = e if e.n[1] > 0 else e.flip(); y = max(S(*e.plan(t, .2)) for t in (0, e.L / 2, e.L)); top = -5.2
    m.rib("Void", e, 0, e.L, top - .85, top, 0, .22, "flrtb"); m.panel("Void", e, 0, e.L, y - 1.4, top - .8, -2.6); fl = lambda t, d: (lambda c: max([S(*c) if d > -.1 else -99] + [terrain(c[0] + i, c[1] + j) + .16 for i in (-3, 0, 3) for j in (-3, 0, 3)]) + .03)(e.plan(t, d))
    for t0, t1 in zip(np.linspace(-.3, e.L + .3, 9), np.linspace(-.3, e.L + .3, 9)[1:]):
        for d0, d1 in ((.7, 0), (0, -2.8)): level_quad(m, "Setts", [e.at(t0, fl(t0, d0), d0), e.at(t1, fl(t1, d0), d0), e.at(t1, fl(t1, d1), d1), e.at(t0, fl(t0, d1), d1)])
    for t in (0, e.L):                                                   # side walls inside the mouth
        q = [e.at(t, y - 1.4, 0), e.at(t, top - .8, 0), e.at(t, top - .8, -2.6), e.at(t, y - 1.4, -2.6)]; face("Slate", q, (e.at(t + (1 if t else -1), y, -1)))
    m.rib("Slate", e, e.L / 2 - .5, e.L / 2 + .5, y - .3, top - .8, -.5, 0, "flr")
    for t in (e.L * .92, e.L * .68):                                       # no-entry discs
        c = e.at(t, top - .42, .25); P = lambda r, s: e.at(t + r * cos(s), top - .42 + r * sin(s), .25)
        for k in range(14): m.tri("Red", c, P(.24, (k + 1) * tau / 14), P(.24, k * tau / 14)); m._fix("Red", 1, e.at(t, top - .42, -1))
        m.panel("White", e, t - .17, t + .17, top - .47, top - .37, .28)
    m.sign(e, e.L * .8, top - .36, .26, 1.9, .42, "ÇIKIŞ", (255, 255, 255)); m.sign(e, e.L * .5, top - .36, .26, 2.8, .42, "OTOPARK", (255, 255, 255)); m.sign(e, e.L * .5, top - .7, .26, 2.0, .2, "CAR PARK", (225, 225, 225))
    m.beam("Lit", e.at(.6, top - .95, -1.2), e.at(e.L - .6, top - .95, -1.2), .1, .06)
    # slate walls of the cutting
    for p, s in ((-247, -1), (-235.6, 1)):
        path = [XZ(p, q) for q in np.linspace(401, 420, 9)]; path = [c for c in path if any(t.buffer(.5).contains(Point(c)) for t in TIERS)]; path = toward(path, -s, -s)
        hi = lambda x, z, s=s, p=p: (tier_at(*[(v[0], v[1]) for v in [XZ(p + s * .6, (z - x) / 2 ** .5)]][0]) or S(x, z) + .3) + .16
        if len(path) > 1:
            for a_, b_ in zip(path, path[1:]): h = max(hi(*a_), hi(*b_)); wall(m, "Slate", [a_, b_], .34, lambda x, z: S(x, z) - .4, h, "Granite", .02, .05); collide(m, [a_, b_], .34, -11, h); slabs(m, "SlateLine", [a_, b_], S, h, 1.2, .42, .03, .018)
    # barrier island
    lv = lambda x, z: S(x, z); isle = Polygon([XZ(-241.8, 408), XZ(-240.8, 408), XZ(-240.6, 416.5), XZ(-242, 416.5)]); n = 9
    for i in range(n): q0, q1 = 407.6 + i, 408.6 + i; r = ccw([XZ(-241.8, q0), XZ(-240.8, q0), XZ(-240.8, q1), XZ(-241.8, q1)]); m.prism("Yellow" if i % 2 else "Pole", r, S(*r[0]) - .3, S(*XZ(-241.3, 412)) + .2)
    y = S(*XZ(-241.3, 412)) + .2
    for q, k, w, h in ((415.6, "Pole", .5, 1.7), (412.6, "Red", .4, 1.1), (410.6, "Pole", .16, 2.3), (408.8, "Red", .4, 1.1)): m.prism(k, obb(*XZ(-241.3, q), w, .3, 45), y, y + h)
    for q, s in ((412.6, -1), (408.8, 1)):
        x, z = XZ(-241.3, q); L = 4.6
        for i in range(6): a, b = .25 + L * i / 6, .25 + L * (i + 1) / 6; m.beam("Red" if i % 2 else "White", (x + s * .7071 * a, y + .95, z + s * .7071 * a), (x + s * .7071 * b, y + .95, z + s * .7071 * b), .07, .1, i in (0, 5))


# ---- 2. streets, roundabout, roadside strips ------------------------------------------------------------------------
PT = lambda t, d: Eprow.plan(Eprow.L - t, -d)                                         # under the prow: t from its west corner along the front, d inward from the fascia
SHOPS = 19.6                                                                           # depth of the shop front behind the fascia (west-19: slats and light lines end there)
_box = lambda t0, t1, d0, d1: Polygon([PT(t0, d0), PT(t1, d0), PT(t1, d1), PT(t0, d1)])
WB = PT((-451.2 - PT(0, 29.6)[0]) / (PT(1, 0)[0] - PT(0, 0)[0]), 29.6)                      # bend of the recessed wall, 3.2 m behind the band; from here a passage runs to the ramp (aerial 2025)
HALL = _box(-1.5, 43.4, -1, SHOPS).intersection(DECK); UND = max(polys(unary_union([Polygon([PT(-6.3, 16), PT(-6.3, 29.6), WB, (WB[0], 47.48), (-456, 47.48), (-456, 62), PT(-22, 16)]).buffer(0), _box(-6.4, -1.4, 16, SHOPS)]).intersection(DECK).union(HALL).buffer(0)), key=lambda p: p.area); UNOTCH = max(polys(_box(43.4, 55.9, 12, SHOPS).intersection(DECK)), key=lambda p: p.area)
USW = under(edge(5, 7), 8); UPORT = under(edge(3, 4), 7)
BOX = box(-499.4, 17.4, -470, 37.9).difference(DECK); RAMPZ = box(-497.5, 37.9, -420, 47.44).difference(DECK)
ENC = box(-487.5, 47.44, -454.3, 58.4)
TERR = Polygon([XZ(-208, 368), XZ(-208, 391), XZ(-199.2, 391), Ew, *ROADLEG, (-385, 100), (-405.5, 100)]).difference(DECK)
BANK = Polygon([XZ(-208, 391), XZ(-208, 411), XZ(-203, 411), XZ(-199.2, 408), XZ(-199.2, 391)])
SHELF = Polygon([Cw, Ew, FOOT])


def streets():
    region = unary_union([FIELD.intersection(box(-560, -60, -385, 200)), UND, UNOTCH, USW, UPORT]).buffer(.004).buffer(-.004)
    for c in (*TIERS, BOX, RAMPZ.intersection(box(-490, 0, 0, 60)), ENC, TERR, BANK, SHELF, Polygon(edge(3, 4) + [XZ(0, 0)]).buffer(-99)): region = region.difference(c)
    G = Site(m, region, S)
    carpet(m, "Setts", region.buffer(-.02), S, -.22, 6)                                     # closes the hairlines between the pavings
    ctr = (-475, 137); disc = lambda r: Point(ctr).buffer(r, 20)
    G.rim("Granite", disc(6.1), .28, .3); isle = G.lay("Soil", disc(6.1), .24)
    burg = G.lay("Burgundy", disc(9.4))
    lv = lambda x, z: S(*ctr) + .24
    ringp = lambda r, n=30: [(ctr[0] + r * cos(k * tau / n), ctr[1] + r * sin(k * tau / n)) for k in range(n + 1)]
    leafy("Leaf", ringp(5.0, 26), 1.75, .32, lambda x, z: S(x, z) + .24, 41, ("Hedge", "Gold", "Leaf"), 15); m.tree("Olive", ctr[0], S(*ctr) + .3, ctr[1], 1.75)
    dome = lambda x, z: S(*ctr) + .24 + .3 * max(0, 1 - (hypot(x - ctr[0], z - ctr[1]) / 4.25) ** 2); carpet(m, "Soil", disc(4.25), dome, .02, 1.6)
    blossom(disc(4.2).difference(disc(.8)), dome, 42, ("Bloom", "Rust", "Bloom"), .52, .6); blossom(disc(4.0).difference(disc(.9)), lambda x, z: dome(x, z) + .07, 43, ("Rust", "Bloom"), .85, .75)
    for a in (.5, 2.6, 4.7): x, z = ctr[0] + 5.65 * cos(a), ctr[1] + 5.65 * sin(a); mast_(x, z, S(x, z) + .1, 5.9, 30)
    # raised strip between lay-by and drive, with slate walls (west-03, -15)
    strip = Polygon(W([(-488.4, 70.6), (-485.4, 69.6), (-483.9, 72), (-483.7, 99.6), (-483.9, 118), (-484.6, 134), (-487, 138), (-485, 143.6), (-479.4, 148), (-471.5, 150.4), (-462, 150.9), (-457, 151), (-452.6, 157), (-455, 158.6), (-478, 158.9), (-486, 155.4), (-491, 149.4), (-494, 140), (-494.4, 112), (-493.6, 104.6), (-489, 98.6), (-488.8, 80)], 2, True)).buffer(0).difference(ROAD.buffer(2.4)).buffer(-.2).buffer(.2)
    strip = strip.union(ROAD.buffer(6.6).difference(ROAD.buffer(2.4)).intersection(Polygon([(-520, 107), (-480, 107), (-480, 150), (-455, 150), (-455, 175), (-520, 175)]))).buffer(.8).buffer(-1.1).buffer(.3)
    VENT = obb(-492.3, 140.7, 5.2, 3.2, -42); strip = strip.union(Polygon(VENT).buffer(1.0).difference(ROAD.buffer(2.6))).buffer(1.2).buffer(-1.2)      # the bed widens round the vent house
    strip = max(polys(strip), key=lambda p: p.area); up = lambda x, z: .16 + .5 * smooth((119 - z) / 14)
    G.cut(strip)
    # splitter islands of the junction (satellite)
    for r, k in (([(-480, 121.6), (-473.6, 127.8), (-476, 130), (-479.6, 132.6)], "Slab"), ([(-459, 141), (-456, 141.6), (-451.6, 146.4), (-453.4, 148.2), (-457.6, 146.6), (-460, 143.6)], "Soil"), ([(-462, 152), (-457, 150), (-455, 152.8), (-462, 153.6)], "Slab")):
        p = Polygon(W(r, 1.5, True)).buffer(-.9).buffer(1.1); G.rim("Granite", p, .25, .3 if k == "Soil" else .16); q = G.lay(k, p, .22 if k == "Soil" else .14)
        if k == "Soil":
            c = p.centroid; l = lines_in(LineString([XZ((c.x + c.y) / RT - 6, (c.y - c.x) / RT), XZ((c.x + c.y) / RT + 6, (c.y - c.x) / RT)]), p.buffer(-.5)); [leafy("Hedge", v, 1.1, .5, lambda x, z: S(x, z) + .2, 43) for v in l]; mast_(c.x - .9, c.y + .9, S(c.x, c.y) + .1, 5.9, 45)
    inner = strip.buffer(-.3, join_style=2); carpet(m, "Granite", strip.difference(inner), lambda x, z: S(x, z) + up(x, z)); skirt(m, "Slate", strip, lambda x, z: S(x, z), -.2, 0); ringp_ = dens(list(strip.exterior.coords), 2); ringp_ = ringp_[::-1] if area(ringp_[:-1]) < 0 else ringp_
    sheet(m, "Slate", ringp_, lambda x, z: S(x, z) - .1, lambda x, z: S(x, z) + up(x, z)); [slabs(m, "SlateLine", v, S, lambda x, z: S(x, z) + up(x, z), 1.2, .32, .03, .018, least=.2) for v in lines_in(LineString(ringp_), box(-520, 60, -480, 119))]; carpet(m, "Leaf", inner, lambda x, z: S(x, z) + up(x, z), -.04, 4)
    top = lambda x, z: S(x, z) + up(x, z) - .04; edge_ = LineString(ringof(strip.exterior) + ringof(strip.exterior)[:1])
    south = Polygon([(-520, 119), (-445, 119), (-445, 170), (-520, 170)])
    off = lambda d: strip.buffer(-d).exterior if strip.buffer(-d).geom_type == "Polygon" else max(polys(strip.buffer(-d)), key=lambda p: p.area).exterior
    # taller slate-faced bed with the red planting beside the lay-by, lower wall standing in front further on (west-15)
    tall = strip.buffer(-.02).intersection(Polygon(W([(-492, 82.6), (-480, 82.6), (-480, 93.2), (-492, 93.2)], 2, True))); tl_ = lambda x, z: S(x, z) + 1.12
    for p in polys(tall):
        r = dens(ring_out(p), 2); sheet(m, "Slate", r, lambda x, z: S(x, z) - .1, tl_, .03); slabs(m, "SlateLine", shifted(r, .03), S, tl_, 1.2, .32, .03, .018); collide(m, coarse(r), .3, -9, tl_)
        carpet(m, "Granite", p.buffer(.03).difference(p.buffer(-.27)), tl_); carpet(m, "Soil", p.buffer(-.27), tl_, -.05); blossom(p.buffer(-.4), tl_, 44, ("Bloom", "Rust", "Bloom"), .55)
    fr = [p for p in dens(ring_out(strip), 1.5) if 94 < p[1] < 105 and ROAD.distance(Point(p)) < strip.centroid.distance(Point(-506, 100)) and p[0] < strip.intersection(box(-520, p[1] - .05, -470, p[1] + .05)).centroid.x]
    fr = max(lines_in(LineString(ring_out(strip)), box(-520, 94, strip.intersection(box(-520, 94, -480, 100)).centroid.x, 104.6), 3), key=len); fr = dens(fr, 2); z0_ = min(p[1] for p in fr); fr_ = [shifted(fr, lerp(.95, .4, (p[1] - z0_) / 10.6))[i] for i, p in enumerate(fr)]
    ft = lambda x, z: S(x, z) + .5; wall(m, "Slate", fr_, .3, lambda x, z: S(x, z) - .4, ft, "Granite", .02, .05); slabs(m, "SlateLine", fr_, S, ft, 1.2, .32, .03, .018); collide(m, coarse(fr_), .3, -9, ft)
    carpet(m, "Soil", Polygon(shifted(fr_, -.25) + fr[::-1]).buffer(0), S, .34)
    k = 50; reach = strip.intersection(box(-520, 103.5, -430, 175)); STRIP_CUBES = []; hem = min(ROAD.distance(Point(c)) for c in dens(ringof(reach.exterior), 1) if c[1] > 110)
    for t, x, z in (("Magnolia", -486.2, 95.2), ("Magnolia", -486.4, 104), ("Olive", -491, 109), ("Magnolia", -486.4, 114.5), ("Magnolia", -487.4, 125), ("Olive", -489.4, 131), ("Magnolia", -485, 148.4), ("Magnolia", -472, 154.6), ("Magnolia", -458.8, 155.2)):
        yaw = 45 if -497 < x < -478 and z > 140 else 0; q = settle(*W1(x, z), 1.75, yaw, strip, .4)
        if q and q[2].distance(Polygon(VENT)) > .6: STRIP_CUBES.append(q[2]); cube(q[0], q[1], top(q[0], q[1]), t, {"Magnolia": 1.12, "Olive": 1.2}[t], 1.75, 1.0, yaw)
    solid = STRIP_CUBES + [Polygon(VENT).buffer(.15)]
    for d, key, w, h, tip, per in ((.95, "Hedge", 1.05, .5, ("Leaf", "Leaf", "LeafDark"), 28), (2.2, "Gold", 1.0, .74, ("GoldTip", "GoldTip", "Leaf"), 34), (3.45, "Gold", .9, .8, ("GoldTip", "GoldTip", "Leaf"), 26)):
        for l in lines_in(LineString(max(polys(ROAD.buffer(hem + d, 6).intersection(box(-600, 0, -300, 200))), key=lambda p: p.area).exterior.coords).simplify(.08), reach.buffer(-.45), 1.5):
            for l in spare(l, solid, w): k += 1; leafy(key, l, w, h, top, k, tip, per * .78, step=1.0)
    for l in lines_in(LineString(off(.8).coords), south.difference(ROAD.buffer(hem + 4.6)).intersection(strip.buffer(-.3)), 2):
        for l in spare(l, solid, .7): k += 1; leafy("Hedge", l, .7, .4, top, k)
    for i, (x, z) in enumerate(scatter(strip.intersection(Polygon([(-520, 66), (-480, 66), (-480, 121), (-520, 121)])), 1.1, 8, .6)):
        if z > 103 and ROAD.distance(Point(x, z)) < hem + 4.4 or tall.distance(Point(x, z)) < .4 or any(b.distance(Point(x, z)) < .5 for b in solid): continue
        tuft(m, ("Leaf", "Leaf", "Gold")[i % 3], x, top(x, z), z, .62, .62, i, 5)
    # electricity cabinet and vent houses with climbers standing in the strip
    x, z = W1(-486, 78.2); r = obb(x, z, 2.5, 4.6); y = top(x, z); cabinet(r, y, 2.4); cage(Polygon(obb(x, z, 3.5, 6.0)), y, 2.05, (x - 1.75, z))
    c = W1(-486.4, 99.2); vent_house(obb(*c, 2.6, 4.2, 0), top(*c), 1.9, .55); vent_house(VENT, top(-492.3, 140.7), 3.5, .9)
    # paving
    lay = Polygon(W([(-496.6, 71), (-493.6, 73.6), (-491.4, 80), (-491.4, 97), (-494, 102.6), (-496.9, 104), (-500, 104), (-500, 71)], 2, True)).buffer(0)
    G.lay("Granite", lay.difference(lay.buffer(-.2)).difference(ROAD.buffer(.9)), .02); q = G.lay("Slab", lay.difference(ROAD), 0); joints(m, q, S, (2.6, .9), 90)
    kerbside = ROAD.buffer(3.2).difference(Polygon(W([(-500, 60.4), (-480, 60.4), (-480, 67.4), (-500, 67.4)], 2, True))).difference(box(-452, 140, -438, 170)).difference(box(-520, 23.5, -495, 35.5)).difference(box(-520, 39, -490, 46.6)).difference(box(-520, -3.5, -485, 11)).difference(box(-520, -40, -480, -25))
    kerbside = kerbside.difference(Polygon(W([(-500, 98), (-488, 98), (-488, 106), (-500, 106)], 2, True)))
    kerbside = kerbside.union(box(-437, 155.5, -385, 161).difference(Polygon([(-440.4, 157.2), (-437, 157.2), (-433.4, 152.8), (-434.8, 151.2), (-439, 153)]))); q = G.lay("Slab", kerbside, step=4.5); joints(m, q.buffer(-.04), S, (3.2, 1.05), 0)
    # pale paving in front of the enclosure and under the zigzag of the deck
    q = G.lay("Slab", HALL.intersection(_box(-2, 42.1, 1.0, SHOPS)), .12, "White"); joints(m, q.buffer(-.04), lambda x, z: S(x, z) + .12, (2.4, 1.2), 45)      # floor of the hall under the prow
    pale = Polygon(W([(-470, 58), (-441, 55), (-430, 66), (-434, 84), (-440, 85), (-446, 75.4), (-458, 62), (-461, 59.8), (-470, 59.6)], 2, True)).buffer(0).union(UND.intersection(LineString(edge(14, 17)).buffer(9))).union(UND.intersection(box(-456, 47, WB[0] + .1, 62))); q = G.lay("Slab", pale); joints(m, q.buffer(-.04), S, (4, 2), 45)
    mouth = box(-497, 47.4, -487.5, 58.4).union(box(-512, 47.4, -497, 58.4)); q = G.lay("Slab", mouth, .12, "Granite")
    G.lay("Setts", SLOT.intersection(region), step=3.0); q = G.lay("Setts", G.rest, step=4.0)
    # white cubes scattered through the setts
    zone = q.buffer(-.4); g = random.Random(5); prepare(zone); x0, z0, x1, z1 = zone.bounds; c = 0
    while c < 350:
        x, z = g.uniform(x0, x1), g.uniform(z0, z1)
        if zone.contains(Point(x, z)): c += 1; mark(m, "White", Polygon(obb(x, z, .22, .11, 45 * (c % 2))), .03)
    # drains, stop lines, posts along the drives
    for a, b in (((-496.8, 24), (-496.8, 34.6)), (W1(-492.6, 60.8), W1(-492.6, 67)), ((-447.6, 156.6), (-440.8, 156.6))): mark(m, "Void", LineString([a, b]).buffer(.13, cap_style=2), .03)
    for l in (W([(-460, 59.2), (-455, 60.6), (-446, 70), (-441.5, 76)], 1.9), W([(-454.8, 77), (-454.2, 86.6), (-450, 92.6)], 1.9)):
        for x, z in l[::1]: GARDEN.contains(Point(x, z)) or post(x, z, S(x, z))
    for t in np.arange(1.5, Eprow.L - 1, 1.9): x, z = Eprow.plan(t, 2.7); post(x, z, S(x, z), h=.8)
    for x, z in ((-470, 60.2), (-461, 60.4), (-452, 66.6), (-481, 60), (-502, 88), (-503.4, 72)): x, z = (x, z) if x < -500 else W1(x + 9, z); mast_(x, z, S(x, z))
    for x, z in ((-500.9, 112), (-498.8, 130)): mast_(x, z, S(x, z))
    # entry from the ring road: guard house, black totem, flags, low hedge island
    gx, gz = -454.2, 148.6; y = S(gx, gz); m.prism("Granite", obb(gx, gz, 6.6, 5.2, 45), y - .5, y + .14); guard(obb(gx, gz, 5.4, 3.9, 45), y + .14, 3.3, fins=4)
    tx, tz = -452.6, 155.2; y = S(tx, tz); e0 = obb(tx, tz, .55, 1.7, 15); m.prism("Void", e0, y, y + 5.9); m.prism("White", obb(tx + .32, tz + .08, .1, 1.8, 15), y, y + 6.05); m.collider(e0, y, y + 6)
    for x, z, f in ((-439.0, 156.2, "White"), (-436.5, 154.8, "Red"), (-434.2, 153.1, "White")): flag_(x, z, -9.62, 10.2 if f == "Red" else 8.7, f, 15)
    bankp = Polygon([(-440, 152.4), (-431.2, 150.6), (-433.9, 157.0), (-440.2, 157.0)])
    r = Polygon([(-440.4, 157.2), (-437, 157.2), (-433.4, 152.8), (-434.8, 151.2), (-439, 153)]).buffer(-.05); n0 = len(m.paving)
    m.wall("Slate", ringof(r.exterior), -10.8, -9.55); carpet(m, "Granite", r.difference(r.buffer(-.25)), lambda x, z: -9.55); carpet(m, "Soil", r.buffer(-.25), lambda x, z: -9.6)
    for l in lines_in(LineString([(-439.6, 156.3), (-437, 156.3), (-434.6, 153.2)]), r.buffer(-.3)): leafy("Hedge", l, .9, .5, lambda x, z: -9.6, 71)
    for l in lines_in(LineString([(-438.8, 154.8), (-437.4, 154.6), (-435.4, 152.2)]), r.buffer(-.3)): leafy("Gold", l, .9, .5, lambda x, z: -9.6, 72, "GoldTip")
    for x, z in ((-437.7, 153.5),): mast_(x, z, -9.7, 6.0, 45)
    for x, dx in ((-450.6, 1), (-440.8, -1)): boom(m, x, 151.6, S(x, 151.6), dx, 0, 4.3)
    # gate road: island with booth and barriers
    bx, bz = -496.2, 63.2; r = fillet(rect(bx - 4.5, bx + 4, bz - 1.3, bz + 1.3), 1.2, 3); y = S(bx, bz); m.prism("Granite", r, y - .4, y + .16); guard(rect(bx - 1.6, bx + 1.6, bz - 1.05, bz + 1.05), y + .16, 3.0, fins=3)
    for z, dz in ((61.7, -1), (64.7, 1)): boom(m, bx + 3, z, S(bx, z), 0, dz, 2.6)
    for x in np.arange(-501, -491, 1.0): mark(m, "Yellow", Polygon([(x, 60), (x + .45, 60), (x + .45, 67), (x, 67)]).difference(Polygon(r).buffer(.2)), .03)
    # two service houses at the gate
    for r, h in ((rect(-497.4, -492.4, 48.6, 52.2), 3.3), (rect(-492, -487.7, 52.6, 57.6), 3.5)): guard(r, S(r[0][0], r[0][1]) + .1, h, fins=3)
    for l in ([(-491.8, 49), (-488.2, 49)], [(-497, 57.2), (-493, 57.2)], [(-497, 53.2), (-493, 53.2)]): leafy("Hedge", l, .9, .6, lambda x, z: S(x, z) + .1, int(l[0][1]))
    # lamps of the ring road, hydrants
    for x, z, dx, dz in ((-503.4, 84, -1, 0), (-500.6, 121, -1, 0), (-491.4, 150, -.7, .7), (-464, 157.4, 0, 1), (-433, 158.6, 0, 1), (-402, 159.45, 0, 1), (-505.2, 50, -1, 0), (-505.2, 20.4, -1, 0), (-505, -18, -1, 0)): streetlamp(m, x, z, S(x, z), dx, dz)
    for x, z in ((-504, 58), (-428, 158.8), (-395, 159.1)): hydrant(m, x, z, S(x, z))



def cabinet(r, y, h=2.3):
    """Cream switchgear container on a teal base; cage() puts the wire fence round it."""
    m.prism("Cream", r, y + .12, y + h); m.wall("Wire", offset(r, .03), y - .3, y + .16); m.collider(r, y, y + h); m.prism("Cream", offset(r, .1), y + h, y + h + .1, bottom=True)
    for e in edges(r):
        for t in bays(e.L, 1.25)[1:-1]: m.panel("JointLine", e, t - .012, t + .012, y + .2, y + h - .1, .03)
        if e.L > 3: louvres(e, e.L * .1, e.L * .1 + .8, y + h - .7, y + h - .25, .02, "Cream", "Shade", .09, None)


def vent_house(r, y, h, green=.7):
    """Louvred plant house on a slate base in upright grey blades, folded grey cap, overgrown with climbers (west-15, -16)."""
    m.wall("Void", offset(r, -.25), y - .3, y + h - .35); m.collider(r, y, y + h); m.moulding("Slate", r, [(.12, y - .9), (.12, y + .22), (-.25, y + .22)]); E = edges(r); g = random.Random(int(h * 10))
    for e in E:
        louvres(Edge(e.plan(0, -.25), e.plan(e.L, -.25)), .1, e.L - .1, y + .3, y + h - .45, .02, "Hut", "Void", .2, None)
        n = max(2, round(e.L / .42))
        for i in range(n + 1): m.rib("Blade", e, e.L * i / n - .04, e.L * i / n + .04, y + .2, y + h - .45, -.12, .06, "flr")
    m.moulding("Hut", r, [(-.1, y + h - .45), (.16, y + h - .45), (.16, y + h - .12), (-.2, y + h)]); m.flat("HutRoof", offset(r, -.2), y + h)
    for i, e in enumerate(E):                                           # curtains of different height, hanging over the roof edge at the top
        t = -.05 * e.L
        while t < e.L * (.55 + green * .45) - .5:
            w = min(g.uniform(.8, 1.7), e.L - t); f = g.uniform(.45, 1.1) if h > 2.5 else g.uniform(.6, 1.1); a_, b_ = max(t, 0), min(t + w, e.L)
            if b_ - a_ > .4: mid = (a_ + b_) / 2; ivy(m, dens([e.plan(a_, .08), e.plan(b_, .08)], .45), y + .05, lambda x, z, e=e, mid=mid, f=f, w=w: y + h * f * (1 - .45 * abs(nearest_t(e, x, z) - mid) / w), i * 7 + int(t * 3), .1, .42, 11)
            t += w + g.uniform(.05, .5) * (1.6 - green)
        for q in range(int(e.L * 2.2 * green)): t = g.uniform(.2, e.L - .2); x, z = e.plan(t, g.uniform(-.15, .2)); bush(m, "Leaf" if q % 3 else "LeafDark", x, y + h - .32, z, g.uniform(.24, .42), g.uniform(.4, .62), q, 6, 3, .2)


# ---- 3. prow and covered street ---------------------------------------------------------------------------------------
def prow():
    """White deck edge in straight, stepped faces over an open hall: five white piers 8.5 m apart at the front, a second row clad in
    timber, dark slatted ceiling with two rows of bent light lines 2 m apart, shops 19.6 m behind (measured in west-19, aerial 2025).
    West of the hall the band floats over a paved forecourt and a passage to the ramp, with white walls set back below it."""
    Y, up, floor = -2.1, -1.88, -5.6; band(edge(13, 21), Y, .3); C = (4.1, 12.6, 21.05, 29.6, 38.0); at = lambda t, y, d: Eprow.at(Eprow.L - t, y, -d); K = _box(.6, 41.6, .6, SHOPS); mid = PT(21, 10)
    for p in polys(unary_union([UND, UNOTCH.buffer(.002)]).difference(K)): m.poly("White", [(x, Y, z) for x, z in ringof(p.exterior)], False, [[(x, Y, z) for x, z in ringof(h)] for h in p.interiors])
    for a, b in ((PT(.6, SHOPS), PT(.6, .6)), (PT(.6, .6), PT(41.6, .6)), (PT(41.6, .6), PT(41.6, SHOPS))): face("White", [(a[0], Y, a[1]), (a[0], up, a[1]), (b[0], up, b[1]), (b[0], Y, b[1])], (a[0] + b[0] - mid[0], Y, a[1] + b[1] - mid[1]))
    # ceiling: slats running inward, light lines fanning out toward the west corner
    m.poly("Void", [(x, up, z) for x, z in ringof(K.exterior)], False)
    for t in np.arange(.8, 41.5, .36):
        a, b, c, d = t - .07, t + .07, Y + .05, up; m.quad("Slat", at(a, c, .6), at(a, c, SHOPS), at(b, c, SHOPS), at(b, c, .6)); m._fix("Slat", 2, at(t, 0, 9))
        for v, s in ((a, 1), (b, -1)): face("Slat", [at(v, c, .6), at(v, d, .6), at(v, d, SHOPS), at(v, c, SHOPS)], at(v + s, c, 9))
    posts = unary_union([_box(c - .95, c + .95, d - .95, d + .95) for c in C for d in (1.15, 10)])
    for i, t0 in enumerate(np.arange(2.3, 41.4, 2.0)):
        sw = 2.3 * (1 - t0 / 36); d0 = 2.0 + (0, .8, .3)[i % 3]; g = lambda f: 1 - (1 - f) ** 1.7
        for pts in ([(t0 - sw * g(k / 5), lerp(d0, 11.2, k / 5)) for k in range(6)], [(t0 - sw - .25 - .8 * sw * g(k / 4), lerp(12.0, 18.8, k / 4)) for k in range(5)]):
            for (ta, da), (tb, db) in zip(pts, pts[1:]):
                if min(ta, tb) < .8 or LineString([PT(ta, da), PT(tb, db)]).intersects(posts): continue
                w, lo, hi = .06, Y - .02, Y + .05; m.quad("Lit", at(ta - w, lo, da), at(tb - w, lo, db), at(tb + w, lo, db), at(ta + w, lo, da)); m._fix("Lit", 2, at(ta, 0, da))
                for s in (-w, w): face("Lit", [at(ta + s, lo, da), at(ta + s, hi, da), at(tb + s, hi, db), at(tb + s, lo, db)], at(ta - s, lo, da))
    # piers: white at the front, timber in the second row (the first of them white toward the forecourt)
    for i, c in enumerate(C):
        for d, key in ((1.15, "White"), (10, "Oak")):
            r = ringof(_box(c - .8, c + .8, d - .8, d + .8).exterior); m.collider(r, floor - .3, Y)
            for e in edges(r):
                k = "White" if key == "Oak" and i == 0 and hypot(*np.subtract(e.plan(.8, 1), PT(c - 1.8, d))) < .2 else key; m.panel(k, e, 0, e.L, floor - .8, up)
                if k == "Oak": [m.panel("Slat", e, t - .012, t + .012, floor + .3, up, .03) for t in (.4, .8, 1.2)]
            if key == "Oak": q = offset(r, .03); m.wall("Pole", q, floor, floor + .3); m.flat("Pole", q, floor + .3, True, [r])
    for a, b in zip((0,) + C, C + (42.1,)):                                                 # posts along the kerb of the hall
        n = 4 if b - a > 5 else 1
        for k in range(n): x, z = PT(lerp(a, b, (k + .8) / (n + .6)), 1.4); post(x, z, S(x, z) + .1, h=.8)
    # shop front
    e = Eprow.shifted(-SHOPS); U = lambda t: e.L - t; top, sill = -2.95, floor + .12
    pan = lambda key, t0, t1, y0, y1, d=0.0: m.panel(key, e, U(t1), U(t0), y0, y1, d); rib = lambda key, t0, t1, y0, y1, d0, d1, f="flrtb": m.rib(key, e, U(t1), U(t0), y0, y1, d0, d1, f)
    def oak(t0, t1):
        pan("Oak", t0, t1, floor - .4, up); rib("Pole", t0, t1, floor, floor + .22, 0, .04, "ft"); n = max(2, round((t1 - t0) / .45)); [pan("Slat", v - .012, v + .012, floor + .22, up, .03) for v in np.linspace(t0, t1, n + 1)[1:-1]]
    def glazing(t0, t1, head=top, door=None, lit=True):
        """Dark glass 25 cm behind the piers with frames, transom and a pair of doors."""
        pan("HutGlass", t0, t1, sill, head, -.25); rib("Pole", t0, t1, floor - .4, sill + .1, -.25, -.12, "ft"); door = door or (t0 + t1) / 2; ds = (door - 1.15, door, door + 1.15); T_ = [t0 + .05] + [v for v in np.linspace(t0, t1, max(2, round((t1 - t0) / 1.5)) + 1)[1:-1] if abs(v - door) > 1.7] + list(ds) + [t1 - .05]
        for v in T_: rib("Pole", v - .04, v + .04, sill, head, -.25, -.13, "flr")
        for a, b, y in ((t0, ds[0], sill + .95), (ds[2], t1, sill + .95), (ds[0], ds[2], sill + 2.15 if head > -3.2 else head - .1)): rib("Pole", a, b, y, y + .07, -.25, -.14, "ftb")
        for s in (-1, 1): rib("Steel", door + s * .14 - .02, door + s * .14 + .02, sill + .7, sill + 1.5, -.13, -.07, "flr")
        if head > -3.2: rib("Void", t0, t1, head, up, -.25, .06, "fb"); lit and rib("Lit", t0 + .3, t1 - .3, head - .05, head, -.1, -.02, "fb")
    def roller(t0, t1, h=2.75, head=.32):
        rib("Pole", t0 - .12, t1 + .12, floor + h, floor + h + head, 0, .1, "flrb"); n = 7
        for k in range(n): pan("Pale", t0, t1, floor - .2 if k == 0 else floor + h * k / n + .02, floor + h * (k + 1) / n, .05)
        for v in (t0 - .06, t1 + .06): rib("Pole", v - .06, v + .06, floor - .2, floor + h, 0, .1, "flr")
    pan("White", -6.3, 0, floor - .6, Y); roller(-4.9, -1.9, 2.7, .7); oak(0, .35)          # dark box over the shutter: seen between tree and pier in west-19
    pan("HutGlass", .35, 2.05, sill, top, -.25); rib("Pole", .35, 2.05, floor - .4, sill + .1, -.25, -.12, "ft"); rib("Void", .35, 2.05, top, up, -.25, .06, "fb"); rib("Pole", .35, 2.05, sill + .95, sill + 1.02, -.25, -.14, "ftb")
    for v in (.39, 1.2, 2.01): rib("Pole", v - .04, v + .04, sill, top, -.25, -.13, "flr")
    for i, c in enumerate((2.8,) + C[1:]): rib("Oak", c - .8, c + .8, floor - .4, up, -.25, .3, "flr"); rib("Pole", c - .8, c + .8, floor, floor + .22, .3, .34, "ft"); [pan("Slat", v - .012, v + .012, floor + .22, up, .33) for v in (c - .4, c, c + .4)]
    for a, b in ((2.8, C[1]), (C[1], C[2]), (C[2], C[3])): glazing(a + .8, b - .8); [pan("Lit", v - .09, v + .09, y, y + .035, -.21) for v, y in ((lerp(a, b, .16 + .097 * k + .02 * (k % 2)), -3.2 - .11 * (k * 5 % 4)) for k in range(8))]      # lamps inside the shops
    a, b = C[3] + .8, C[4] - .8; glazing(a, b, -3.42, a + 2.2, False); rib("Wine", a, b, -3.42, -2.12, -.25, .12, "fb"); [pan("Red", a, b, y, y + .07, .15) for y in (-3.42, -2.2)]; rib("Void", a, b, -2.12, up, -.25, 0, "fb")
    for v in (a, b - .45): rib("Wine", v, v + .45, sill, -3.42, -.25, .02, "flr")
    m.sign(e, U(33.7), -2.98, .15, 3.3, .5, "ECZANE", (255, 72, 72), glow=True); oak(C[4] + .8, 41.6); pan("White", 41.6, 55.9, floor - 1.4, up)
    rib("White", 39.2, 40.4, -3.5, -2.3, 0, .12); pan("Red", 39.68, 39.92, -3.35, -2.45, .16); pan("Red", 39.35, 39.68, -3.02, -2.78, .16); pan("Red", 39.92, 40.25, -3.02, -2.78, .16)      # pharmacy cross
    roller(44.3, 47.2); rib("White", 47.6, 48.8, floor - 1.4, Y, 0, .35, "flr"); pan("HutGlass", 49.0, 55.4, floor - 1.2, -2.6, .05)
    for v in np.linspace(49.05, 55.35, 5): rib("Pole", v - .06, v + .06, floor - 1.2, -2.6, 0, .14, "flr")
    rib("Pole", 48.99, 55.41, -2.6, -2.45, 0, .14, "ftb"); rib("Pole", 49.0, 55.4, -4.4, -4.3, .05, .1, "ftb")
    # panelled walls further back under the stepped edge, small dark lights below the soffit
    def plain(p, q, c):
        g = Edge(p, q); g = g if np.dot(g.n, np.subtract(c, g.p)) > 0 else g.flip(); m.panel("White", g, 0, g.L, floor - .6, Y)
        for t in bays(g.L, 3.0)[1:-1]: m.panel("Shade", g, t - .013, t + .013, floor - .3, Y, .03)
        w = [g.plan(0), g.plan(g.L)]; collide(m, w, .3, floor - .3, Y); return g
    c = PT(-12, 24); g = plain(PT(-6.3, 29.6), WB, c); plain(PT(-6.3, 29.6), PT(-6.3, SHOPS), c); plain(PT(55.9, 17.9), PT(55.9, SHOPS), PT(50, 17))
    # passage under the band to the ramp: wall with one dark door, ramp wall across the end, low wall of the planting beside it
    h = plain(WB, (WB[0], 47.48), (-454, 52)); plain((-454.36, 47.48), (WB[0], 47.48), (-453, 52)); v = nearest_t(h, WB[0], 48.9); y = S(WB[0], 48.9)
    m.panel("Void", h, v - .6, v + .6, y - .1, y + 2.2, .04); m.rib("Pole", h, v - .68, v + .68, y + 2.2, y + 2.28, 0, .09, "flrtb"); [m.rib("Pole", h, v + s * .64 - .04, v + s * .64 + .04, y - .1, y + 2.2, 0, .09, "flr") for s in (-1, 1)]; m.rib("Steel", h, v + .42, v + .46, y + .95, y + 1.15, .04, .1, "flrtb")
    for r, y1 in ((rect(-455.4, -454.36, 47.44, 47.7), -1.95), (rect(-455.4, -454.62, 49.95, 50.2), -4.4), (rect(-454.62, -454.3, 49.95, 55.5), -4.4), (rect(-454.6, -454.3, 55.5, 58.4), -4.66)): m.prism("White", r, -6.4, y1); m.collider(r, -6.4, y1)
    face("Soil", [(-458.4, -6.3, 55.5), (-458.4, -4.55, 55.5), (-454.62, -4.55, 55.5), (-454.62, -6.3, 55.5)], (-456, -5, 50))
    for t in (-16.6, -11.9, -7.6): v = nearest_t(g, *PT(t, 29.6)); m.panel("HutGlass", g, v - .33, v + .33, Y - .5, Y - .08, .04)
    for t0, t1 in ((-6.3, 0), (0, 14), (14, 28), (28, 43.4), (43.4, 55.9)): m.collider([PT(t0, SHOPS), PT(t1, SHOPS), PT(t1, SHOPS + .3), PT(t0, SHOPS + .3)], floor - (1.2 if t1 > 50 else .3), Y)
    # white louvred awning of the cafe, fixed under the edge of the step with an upstand; a second one behind it under the band (drone-40)
    X = (-12.4, -8.6, -4.8, -1.0); hi, lo = -2.72, -3.1; d1 = 11.2; w0 = lambda t, o=0.0: 17.1 + (t + 9.72) * (16.34 - 17.1) / 9.08 - o; yy = lambda t, d: lerp(lo, hi, (d - d1) / (w0(t) - d1))
    R = lambda t, d, dy=0.0: at(t, yy(t, d) + dy, d)
    def sheet_(key, a, b, da, db, dy=.1):
        """Roof panel from t a to b between two lines da(t), db(t), top and underside."""
        q = [R(a, da(a)), R(b, da(b)), R(b, db(b)), R(a, db(a))]
        for k, up_ in ((dy, 1), (dy - .06, -1)): p = [(v[0], v[1] + k, v[2]) for v in q]; face(key, p, (p[0][0], p[0][1] - 9 * up_, p[0][2]))
    def blades(a, b, da, db):
        n = round(abs(db(a) - da(a)) / .2)
        for k in range(1, n):
            f = k / n; p = [R(t, lerp(da(t), db(t), f) + o, .13) for t, o in ((a, -.014), (b, -.014), (b, .014), (a, .014))]; face("Shade", p, (p[0][0], -9, p[0][2]))
    for t in X:
        for d in (w0(t, .3), d1): x, z = PT(t, d); m.prism("White", obb(x, z, .13, .13, 45), S(x, z) - .1, yy(t, d), False); m.collider(obb(x, z, .2, .2, 45), floor, lo)
        m.beam("White", R(t, w0(t, .1)), R(t, d1), .12, .18, False)
    ta, tb = X[0] - .06, X[-1] + .06; m.beam("White", R(ta, d1), R(tb, d1), .14, .22); m.beam("White", R(ta, w0(ta, .3), -.07), R(tb, w0(tb, .3), -.07), .14, .2)
    q = [at(t, 0, w0(t, o)) for t, o in ((ta, .05), (tb, .05), (tb, .17), (ta, .17))]; m.prism("White", [(v[0], v[2]) for v in q], hi - .12, Y + .04, True, True)
    front, rear = lambda t: d1 + .07, lambda t: w0(t, .17); cut = lambda t: d1 + 1.35
    for i, (a, b) in enumerate(zip(X, X[1:])):
        a, b = a + .06, b - .06
        if i: sheet_("White", a, b, front, cut); blades(a, b, front, cut); sheet_("Pane", a, b, lambda t: cut(t) + .04, rear, .06); m.beam("Pole", R(a - .06, cut(a), .15), R(a - .06, w0(a, .2), .15), .16, .1)
        else: sheet_("White", a, b, front, rear); blades(a, b, front, rear)
    a, b = -10.9, -6.4; y = hi + .02; f0, f1 = lambda t: w0(t, -.1), lambda t: 20.4                  # the one behind: level roof
    yy = lambda t, d: y; sheet_("White", a, b, f0, f1); blades(a, b, f0, f1); m.beam("White", at(a, y - .05, w0(a, -.05)), at(a, y - .05, 20.4), .12, .2); m.beam("White", at(a - .06, y - .05, 20.4), at(b, y - .05, 20.4), .12, .2); x, z = PT(a, 20.4); m.prism("White", obb(x, z, .13, .13, 45), S(x, z) - .1, y, False); m.collider(obb(x, z, .2, .2, 45), floor, lo)
    for q in (370.1, 371.2): m.beam("Lit", (*[XZ(-214, q)[0]], Y - .05, XZ(-214, q)[1]), (XZ(-210, q)[0], Y - .05, XZ(-210, q)[1]), .1, .06, False)
    for pp, s in ((-208, 1), (-215.8, -1)):                                                # walls of the drive
        path = toward([XZ(pp, q) for q in np.linspace(373 if s < 0 else 372, 413, 12)], -s, -s); path = [c for c in path if not DECK.contains(Point(c))]
        if s > 0: hi = lambda x, z: max(S(x, z) + .9, min(-3.9, T(x, z) + .95) - 1.15 * max(0, ((z - x) / RT - 391) / 5)); key = "Slate"
        else: hi = lambda x, z: max(S(x, z) + .55, (tier_at(*XZ(-216.8, (z - x) / RT)) or S(x, z)) + .35); key = "Slate"
        wall(m, key, path, .32, lambda x, z: S(x, z) - .4, hi, "Granite", .03, .06); slabs(m, "SlateLine", path, S, hi, 1.25, .5, .035, .02); slabs(m, "SlateLine", shifted(path, -.32)[::-1], S, hi, 1.25, .5, .035, .02); collide(m, path, .32, -11, hi)


# ---- 4. slate wall, lawn shelf, lower terrace ---------------------------------------------------------------------------
def disc_(e, key, t, y, r, d, n=16, r0=0.0):
    P = lambda q, a: e.at(t + q * cos(a), y + q * sin(a), d); c = e.at(t, y, -5)
    for k in range(n):
        a, b = k * tau / n, (k + 1) * tau / n
        if r0: m.quad(key, P(r0, a), P(r, a), P(r, b), P(r0, b)); m._fix(key, 2, c)
        else: m.tri(key, e.at(t, y, d), P(r, a), P(r, b)); m._fix(key, 1, c)


def star(e, key, t, y, r, d, n=5, inner=.42):
    c = e.at(t, y, -5); P = [(t + (r if k % 2 == 0 else r * inner) * sin(k * pi / n), y + (r if k % 2 == 0 else r * inner) * cos(k * pi / n)) for k in range(2 * n)]
    for a, b in zip(P, P[1:] + P[:1]): m.tri(key, e.at(t, y, d), e.at(*a, d), e.at(*b, d)); m._fix(key, 1, c)


def ilbank(e, key, t, y, s, d):
    """Diamond of dots."""
    for j, n in enumerate((2, 4, 6, 4, 2)):
        for i in range(n): disc_(e, key, t + (i - (n - 1) / 2) * s, y + (2 - j) * s * .98, s * .47, d, 8)


def capt(path, top, key="SlateLine", w=.35, over=.04, t=.06):
    """Thin coping, closed underneath where it stands proud of the wall."""
    top = num(top); f, b = shifted(path, over), shifted(path, -w - over)
    for i in range(len(path) - 1):
        ya, yb = top(*path[i]), top(*path[i + 1]); A = lambda q, y: (q[0], y, q[1])
        m.quad(key, A(f[i], ya + t), A(b[i], ya + t), A(b[i + 1], yb + t), A(f[i + 1], yb + t)); m.quad(key, A(f[i], ya - .02), A(f[i], ya + t), A(f[i + 1], yb + t), A(f[i + 1], yb - .02)); m.quad(key, A(b[i + 1], yb - .02), A(b[i + 1], yb + t), A(b[i], ya + t), A(b[i], ya - .02))
        for p, q in ((path, f), (b, shifted(path, -w))): m.quad(key, A(p[i], ya - .02), A(q[i], ya - .02), A(q[i + 1], yb - .02), A(p[i + 1], yb - .02))


def slate_wall():
    road = toward(ROADLEG, 0, 1); leg = toward([Cw, Ew], -1, 1); side = toward([Ew, XZ(-199.2, 391)], -1, -1)
    tl = lambda x, z: lerp(-4.8, -5.9, min(1, hypot(x - Cw[0], z - Cw[1]) / LEG)); base_ = lambda x, z: S(x, z) - .4
    e = max((Edge(p, q) for p, q in zip(road, road[1:])), key=lambda e: e.L); t_of = lambda x: min(max((x - e.p[0]) / e.u[0], 0), e.L); a, b = sorted((t_of(-419.25), t_of(-415.3))); head = -7.8
    rest = [q for q in zip(road, road[1:]) if hypot(q[1][0] - q[0][0], q[1][1] - q[0][1]) < e.L - .01]; [sheet(m, "Slate", list(q), base_, stop) for q in rest]
    for t0, t1, lo in ((0, a, None), (a, b, head), (b, e.L, None)): sheet(m, "Slate", dens([e.plan(t0), e.plan(t1)], 3), base_ if lo is None else head, stop)      # pierced by the roller shutter
    s0 = LineString(road).project(Point(e.p)); fine = [q for i, (p, q_) in enumerate(zip(road, road[1:])) for q in dens([p, q_], 5)[(i > 0):]]
    slabs(m, "SlateLine", fine, lambda x, z: S(x, z) - .05, stop, 1.222, .6, .035, .022, grid=-7.4, hole=(s0 + a, s0 + b, head)); m.rib("SlateLine", e, a - .02, b + .02, head - .02, head + .02, 0, .035, "fb")
    full = fine; bk = shifted(full, -.35); sheet(m, "Slate", bk[::-1], lambda x, z: -7.6, stop); capt(full, stop); collide(m, coarse(road, .05), .35, -11, stop)
    y = S(*e.plan((a + b) / 2)); q = lambda t: [e.at(t, y - .4, 0), e.at(t, head, 0), e.at(t, head, -.7), e.at(t, y - .4, -.7)]
    face("Slate", q(a), e.at(a - 1, y, -.3)); face("Slate", q(b), e.at(b + 1, y, -.3)); face("Slate", [e.at(a, head, 0), e.at(b, head, 0), e.at(b, head, -.7), e.at(a, head, -.7)], e.at((a + b) / 2, head + 2, -.3))
    face("Granite", [e.at(a, y + .02, .02), e.at(b, y + .02, .02), e.at(b, y + .02, -.7), e.at(a, y + .02, -.7)], e.at((a + b) / 2, y - 3, -.3))
    [(m.panel("Shutter", e, a, b, v, min(v + .085, head), -.5), m.panel("JointLine", e, a, b, v + .085, v + .11, -.5)) for v in np.arange(head - 24.5 * .11, head, .11)]; m.rib("Shutter", e, a, b, y, y + .09, -.5, -.44, "ft"); [m.rib("Pole", e, t, t + .07, y, head, -.5, -.4, "flr") for t in (a, b - .07)]
    # steel plaques beside it (bearings from sw-west-03 and -05)
    for i, x in enumerate((-412.7, -408.7, -405.4, -402.7)):
        t = t_of(x); py = -7.5
        if i < 2:
            m.rib("Steel", e, t - .6, t + .6, py - .6, py + .6, .04, .1, "flrtb")
            if i == 0: ilbank(e, "Blue", t, py + .15, .105, .13); m.sign(e, t, py - .38, .12, 1.0, .24, "İLBANK", (34, 52, 110))
            else: roof_logo(e, "Blue", t, py + .16, .34, .13); m.sign(e, t, py - .3, .12, 1.1, .2, "EMLAK KONUT", (34, 52, 110))
        else: disc_(e, "Steel", t, py, .56, .08, 18); disc_(e, "Blue" if i == 2 else "Red", t, py, .38, .12, 16); m.sign(e, t, py, .14, .6, .28, "TVF" if i == 2 else "", (255, 255, 255))
    # leg with the institutions' names
    p = dens(leg, 3); sheet(m, "Slate", p, lambda x, z: -9.4, tl); slabs(m, "SlateLine", p, -9.4, tl, 1.2, .6, .035, .022, grid=-7.4); sheet(m, "Slate", shifted(p, -.35)[::-1], -7, tl); capt(p, tl); collide(m, leg, .35, -10.5, -5)
    e = Edge(*leg); tt = lambda d: (d if hypot(e.p[0] - Cw[0], e.p[1] - Cw[1]) < 1 else e.L - d); sgn = 1 if tt(1) == 1 else -1        # d = metres from the corner
    ilbank(e, "White", tt(2.3), -6.95, .235, .06); m.sign(e, tt(2.3), -8.0, .07, 1.7, .5, "İLBANK", (232, 234, 232), "Garamond")
    roof_logo(e, "White", tt(4.8), -7.05, .42, .06); m.sign(e, tt(4.8), -7.8, .07, 2.0, .45, "EMLAK KONUT", (232, 234, 232)); m.panel("White", e, tt(4.8) - .95, tt(4.8) + .95, -8.13, -8.1, .06)
    disc_(e, "White", tt(6.7), -7.6, .56, .06, 20, .47); disc_(e, "Pale", tt(6.7), -7.6, .47, .055, 20, .38); disc_(e, "White", tt(6.7), -7.6, .37, .06, 18); m.sign(e, tt(6.7), -7.6, .08, .6, .24, "TVF", (60, 66, 72))
    for d in (8.3, 9.9): disc_(e, "White", tt(d), -7.55, .36, .06, 16, .3); star(e, "White", tt(d), -7.55, .24, .06, 8, .5); m.sign(e, tt(d), -8.1, .07, 1.2, .26, "T.C. BAKANLIĞI" if d > 9 else "HAZİNE VE MALİYE", (232, 234, 232))
    star(e, "Bright", tt(8.6), -6.35, .42, .06, 16, .62)
    for k in range(16): star(e, "Bright", tt(8.6) + .5 * sin(k * tau / 16), -6.35 + .58 * cos(k * tau / 16), .075, .06, 5)
    m.sign(e, tt(6.4), -6.12, .07, 3.0, .42, "TÜRKİYE CUMHURİYETİ", (232, 234, 232)); m.sign(e, tt(6.4), -6.62, .07, 3.0, .42, "CUMHURBAŞKANLIĞI", (232, 234, 232))
    # lawn shelf behind a low slate wall
    ylaw = lambda x, z: lerp(-9.0, -8.65, min(1, abs(z - 157.3) / 9)); low = toward([Cw, FOOT], 0, 1); w2 = toward([FOOT, Ew], -1, -1)
    for w_ in (low, w2): wall(m, "Slate", dens(w_, 3), .28, lambda x, z: S(x, z) - .4, lambda x, z: ylaw(x, z) + .1, "Granite", .03, .05); slabs(m, "SlateLine", dens(w_, 3), S, lambda x, z: ylaw(x, z) + .1, 1.25, .6, .035, .02); collide(m, w_, .28, -11, -8.8)
    carpet(m, "Grass", SHELF.buffer(-.002), ylaw)
    # side of the terrace above the planted bank
    p = dens(side, 3); top = lambda x, z: T(x, z) + .5; sheet(m, "Slate", p, -9.6, top); sheet(m, "Slate", shifted(p, -.3)[::-1], lambda x, z: T(x, z) - .1, top); capt(p, top); collide(m, side, .3, -10, -4)
    # planted bank in three steps beside the drive, vent house at its foot
    steps = [(391, 396.5, -6.1), (396.5, 402, -7.2), (402, 411, -8.6)]
    front = toward([XZ(-199.2, 391), XZ(-208, 391)], -1, 1); sheet(m, "Slate", front, -6.4, lambda x, z: T(x, z) + .16)
    for i, (q0, q1, y) in enumerate(steps):
        P = BANK.intersection(Polygon([XZ(-210, q0), XZ(-190, q0), XZ(-190, q1), XZ(-210, q1)])); carpet(m, "Leaf", P, lambda x, z, y=y: y)
        f = toward([XZ(-199.2, q1), XZ(-208, q1)], -1, 1) if i < 2 else toward([XZ(-199.2, 408), XZ(-203, 411), XZ(-208, 411)], -1, 1)
        lo = steps[i + 1][2] - .2 if i < 2 else (lambda x, z: S(x, z) - .4); wall(m, "Slate", f, .3, lo, y + .14, "Granite", .02, .04)
        if i < 2:
            for d, k, w_, h in ((1.0, "Hedge", 1.1, .6), (2.4, "Gold", .9, .5), (3.7, "Hedge", .8, .45)): leafy(k, [XZ(-207.2, q0 + d), XZ(-200, q0 + d)], w_, h, lambda x, z, y=y: y, 80 + i * 3 + int(d), "GoldTip" if k == "Gold" else None, 20)
            blossom(Polygon([XZ(-207.4, q0 + 4.2), XZ(-199.8, q0 + 4.2), XZ(-199.8, q0 + 5.1), XZ(-207.4, q0 + 5.1)]), y, 90 + i, ("Bloom", "Bright"))
    c = XZ(-203.9, 405); r = obb(*c, 6.0, 4.2, 45); vent = r; m.wall("Hut", r, -9.2, -6.3); m.collider(r, -9, -5.6)
    for e_ in edges(r): louvres(e_, e_.L * .2, e_.L * .8, -8.4, -6.5, .02, "Pole", "Void", .16)
    m.moulding("Hut", r, [(-.05, -6.32), (.4, -6.28), (.4, -5.85), (.2, -5.85)]); m.flat("HutRoof", offset(r, .19), -5.89)
    leafy("Hedge", [XZ(-207.2, 409.6), XZ(-203.4, 409.6)], .9, .7, lambda x, z: -8.6, 95)
    for p_, q_, k in ((-205.6, 393.4, "Olive"), (-201.4, 399, "Slim")): x, z = XZ(p_, q_); y = -6.1 if q_ < 396 else -7.2; cube(x, z, y, k, 1.0, 1.3, .95)


def roof_logo(e, key, t, y, s, d):
    """Emlak Konut's house: a bent roof line over an open square."""
    for a, b in (((-1, .15), (-.1, .95)), ((-.1, .95), (.95, .35)), ((-.7, .1), (-.7, -1)), ((-.7, -.85), (.7, -.85)), ((.7, -1), (.7, -.35)), ((-.95, .95), (.6, 1.05))): strap_(e, key, (t - a[0] * s, y + a[1] * s), (t - b[0] * s, y + b[1] * s), .3 * s, d)


def strap_(e, key, a, b, w, d):
    L = hypot(b[0] - a[0], b[1] - a[1]); nx, ny = -(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2; m.quad(key, *[e.at(u, v, d) for u, v in ((a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny))]); m._fix(key, 2, e.at(a[0], a[1], -5))


def lower_terrace():
    """Pale paving behind the slate wall, end of both lozenge walls, broad steps up to the plaza."""
    up_ = spline([(-391.5, 101), (-390, 104), (-384, 124), (-371.5, 145.2)], 6); up_ = [p for p in up_ if p[0] < -385] + [min((p for p in up_ if p[0] >= -385), key=lambda p: p[0])]
    x0, z0, x1, z1 = *up_[-2], *up_[-1]; f = (-385 - x0) / (x1 - x0); up_[-1] = (-385.0, lerp(z0, z1, f)); upper = toward(ringless(LineString(up_).difference(DECK)), -1, .2)
    lawn = Polygon(ringless(LineString(up_).difference(DECK)) + [(-385, 100)]).buffer(0).difference(DECK).intersection(TERR)
    low_ = [(-385, 157.6), (-390, 157.2), (-395, 156.2), (-399.6, 153.8), (-403, 150.4)]; lower = toward(spline(low_, 4), 0, 1); shelf = Polygon(spline(low_, 4) + [(-409, 150.4), (-409, 163), (-385, 163)]).buffer(0).intersection(TERR)
    P = Site(m, TERR.difference(lawn), T)
    # broad steps from the plaza
    a, b = edge(21, 22) if edge(21, 22)[0][0] > edge(21, 22)[-1][0] else edge(21, 22)[::-1]; e = Edge(a, b); e = e if e.n[1] > 0 else e.flip(); t0, t1 = sorted((nearest_t(e, -404.2, 118.2), nearest_t(e, -391.6, 108))); n = 21; run = .46
    y1 = T(*e.plan((t0 + t1) / 2, 10)); st = Polygon([e.plan(t0, 0), e.plan(t1, 0), e.plan(t1, n * run), e.plan(t0, n * run)]); P.cut(st)
    for i in range(n):
        ya, yb = lerp(0, y1, i / n), lerp(0, y1, (i + 1) / n); m.quad("Slab", e.at(t0, yb, i * run), e.at(t0, ya, i * run), e.at(t1, ya, i * run), e.at(t1, yb, i * run)); m._fix("Slab", 2, e.at((t0 + t1) / 2, yb, i * run - 2)); level_quad(m, "Slab", [e.at(t0, yb, i * run), e.at(t1, yb, i * run), e.at(t1, yb, (i + 1) * run), e.at(t0, yb, (i + 1) * run)]); m.panel("JointLine", e, t0, t1, ya - .04, ya - .01, i * run + .012)
    for i in range(4): m.collider([e.plan(t0, i * n * run / 4), e.plan(t1, i * n * run / 4), e.plan(t1, (i + 1) * n * run / 4), e.plan(t0, (i + 1) * n * run / 4)], y1 - .3, round(lerp(0, y1, (i + .5) / 4), 2))
    for t, s in ((t0, -1), (t1, 1)):
        q0, q1 = e.plan(t, -.3), e.plan(t, n * run + .4); path = toward([q0, q1], *(np.array(e.u) * s)); H = lambda x, z: lerp(.35, y1 + .3, min(1, max(0, ((x - e.plan(t, 0)[0]) * e.n[0] + (z - e.plan(t, 0)[1]) * e.n[1]) / (n * run)))); wall(m, "Precast", dens(path, 3), .3, lambda x, z: y1 - .5, H); wall(m, "Precast", dens(path[::-1], 3), .02, lambda x, z: y1 - .5, H); collide(m, path, .3, y1, .3)
    for t_a, t_b in ((0, t0 - .1), (t1 + .1, e.L)):
        if t_b - t_a > .3: q = [e.plan(t_a), e.plan(t_b)]; skin("White", q, lambda x, z: T(x, z) - .4, .3, pitch=3); rail(m, shifted(q, -.15), lambda x, z: .3, .8)
    # end of F's lawn and of the upper lozenge wall
    L = Site(m, lawn, lambda x, z: 0.0); L.lay("Precast", LineString(upper).buffer(.42), .32); L.fill("Grass"); sheet(m, "Precast", upper, lambda x, z: T(x, z) - .3, .32); skirt(m, "Precast", LineString(upper).buffer(.42).intersection(lawn), lambda x, z: 0, 0, .32); lozenges(m, upper, .3, lambda x, z: T(x, z) - .1, drop=.32); collide(m, coarse(upper), .5, -6, 1.2)
    # lower lozenge wall above the shelf; the shelf climbs back to the terrace in broad steps
    ltop = lambda x, z: T(x, z) + lerp(.45, 1.0, smooth((x + 403) / 14)); sh = lambda x, z: stop(x, z) - .12
    P.cut(shelf); G = Site(m, shelf, lambda x, z: sh(x, z) if x >= -403 else lerp(sh(-403, z), T(-409, z), smooth((-403 - x) / 6))); q = G.fill("Slab"); joints(m, q.buffer(-.05), G.level, (3.4, 1.7), 6)
    wall(m, "Precast", lower, .32, lambda x, z: sh(x, z) - .4, ltop); lozenges(m, lower, ltop, lambda x, z: sh(x, z) + .02, drop=.75); collide(m, coarse(lower), .32, -8, ltop)
    s = toward([(-403, 150.5), (-409.2, 150.5)], 0, 1); wall(m, "Precast", s, .3, -7, lambda x, z: T(x, z) + .45)
    # planters: a five-sided bed with a hedge, two long beds with rounded ends, wedge-shaped light slot (satellite)
    for i, r in enumerate(([(-398.4, 127), (-393.4, 122.9), (-390.2, 126.8), (-391, 131), (-394.2, 132.8)], [(-393, 137.6), (-388.6, 133), (-385.8, 137.8), (-387.4, 140.4)], [(-402, 139.4), (-398.6, 137), (-390, 144.2), (-391.6, 146.4)])):
        g = Polygon(r).buffer(.3); q = P.lay("Slate", g.difference(g.buffer(-.3)), .5, "Slate"); q = P.lay("Soil", g, .42); lv = lambda x, z: T(x, z) + .42
        c = g.buffer(-.9).exterior; leafy("Hedge", [tuple(v) for v in c.simplify(.3).coords], .8, .5, lv, 100 + i)
        for x, z in scatter(g.buffer(-1.4), .8, i, .05): tuft(m, "Gold", x, lv(x, z), z, .4, .55, i)
    bedl = Polygon(spline([(-385, 154.2), (-392, 152.6), (-399, 148.6), (-404.8, 143.6)], 4) + spline([(-402.6, 141.8), (-398, 146), (-392, 149.2), (-385, 151.1)], 4)).buffer(0); q = P.lay("Slate", bedl.difference(bedl.buffer(-.3)), .55, "Slate"); q = P.lay("Soil", bedl, .47); lv = lambda x, z: T(x, z) + .47
    for i, (x, z) in enumerate(scatter(q, 1.0, 6, .15)): bush(m, ("Hedge", "Gold", "Hedge")[i % 3], x, lv(x, z), z, .4, .6, i, 8, 3, .2)
    for x, z, k in ((-399.6, 146.2, "Olive"), (-393.4, 150, "Olive"), (-387.4, 152, "Olive")): m.tree(k, x, T(x, z) + .5, z, .95)
    slot = Polygon([(-411.8, 137.6), (-399.4, 123.6), (-398, 124.8), (-409, 138.8)]); P.lay("White", slot.buffer(.3, join_style=2).difference(slot), .4, "White"); P.cut(slot); m.wall("Render", ringof(slot.exterior), -7.4, -3.4, inward=True); m.flat("Void", ringof(slot.exterior), -7.3); r = [tuple(c) for c in slot.buffer(.15, join_style=2).exterior.coords]; rail(m, r if area(r[:-1]) > 0 else r[::-1], lambda x, z: T(x, z) + .4, .8)
    yard = Polygon([(-414, 146.6), (-409.6, 141.6), (-405.4, 145.4), (-409.6, 150.2)]); P.lay("Slate", yard.buffer(.3, join_style=2).difference(yard), .7, "Slate"); q = P.lay("Granite", yard, .1)
    r = obb(-410, 145.8, 3, 2.2, 45); m.prism("White", r, T(-410, 146), T(-410, 146) + 1.5); m.collider(r, -5, -3)
    q = P.fill("Slab"); joints(m, q.buffer(-.05), T, (3.4, 1.7), 6)
    for x, z in ((-415, 132), (-407, 128), (-404.6, 135), (-396.6, 140.8), (-413, 154), (-404, 156.8), (-388, 146.4), (-419, 145.6)): TERR.contains(Point(x, z)) and mast_(x, z, T(x, z), 5.7, 20)
    rt = [XZ(-207.4, q) for q in (373.6, 380, 390)]; rail(m, rt, T, 1.0)


def nearest_t(e, x, z): return min(max((x - e.p[0]) * e.u[0] + (z - e.p[1]) * e.u[1], 0), e.L)


# ---- 5. beside G: covered ramp, rendered walls, plant enclosures -----------------------------------------------------------
RL = lambda x, z=42.6: float(np.interp(x, [-490, -484, -441, -431], [S(-490, z), S(-490, 42.6) + .42, -.55, 0.0]))       # ramp up to the plaza


def ramp_house():
    top = 1.7; x0, x1 = -499.4, -472.6; f = S(-499, 29)
    B = Site(m, BOX.difference(unary_union([box(x0, 17.4, x1, 20), box(x0, 17.4, -488.4, 24.2), box(x0, 35, x1, 37.9)])), S)
    B.rim("Slab", Polygon(obb(-482, 28.4, 9, 2.4)).buffer(.6), .35, .2); B.lay("Soil", Polygon(obb(-482, 28.4, 9, 2.4)).buffer(.6), .15); leafy("Hedge", [(-485.6, 28.4), (-478.4, 28.4)], 1.0, .55, lambda x, z: S(x, z) + .15, 110)
    B.lay("Slab", box(-499.6, 27.2, -492.8, 32), .14, "Granite"); B.fill("Setts")
    solids = [(rect(x0, x1, 17.5, 20.2), 0), (rect(x0, -488.6, 20.2, 24.2), 1), (rect(x0, x1, 35, 37.9), 2)]
    for r, i in solids: m.wall("Render", r, f - .6, top) ; m.collider(r, f - .5, top)
    for r in (Polygon(solids[0][0]).union(Polygon(solids[1][0])), Polygon(solids[2][0])):            # copings and sunk flat roofs
        r = ringof(r.exterior); m.moulding("Diamond", r, [(0, top - .02), (.1, top), (.1, top + .28), (-.35, top + .28), (-.35, top - .1)]); m.flat("HutRoof", offset(r, -.35), top - .08)
    e = Edge((x1, 35), (x0, 35)); e = e if e.n[1] < 0 else e.flip(); T_ = lambda x: nearest_t(e, x, 35); louvres(e, *sorted((T_(-494.6), T_(-477))), f + 2.5, top - .5, .02, "Hut", "Void", .24)
    for x in (-490.2, -485.8, -481.4): m.rib("Hut", e, T_(x) - .06, T_(x) + .06, f + 2.5, top - .5, 0, .16, "flr")
    e = nearest(edges(rect(x0, -488.6, 17.5, 24.2)), -494, 24.2); louvres(e, 1.2, 3.4, f + 2.6, top - .6, .02, "Hut", "Void", .24); m.rib("Shade", e, 6, 7, f, f + 2.15, 0, .05, "flrt"); louvres(e, 4.4, 5.4, f + .2, f + 2.4, .02, "Hut", "Void", .2)
    e = nearest(edges(rect(x0, -488.6, 17.5, 24.2)), x0, 20.8); louvres(e, .8, 1.9, f + 1.8, f + 2.7, .02, "Hut", "Void", .16)
    for x, z in ((-477, 20.2),): e = nearest(edges(rect(x0, x1, 17.5, 20.2)), -486, 20.2); [louvres(e, *sorted((nearest_t(e, a, 20.2), nearest_t(e, b, 20.2))), f + 2.2, f + 4.4, .02, "Hut", "Void", .22) for a, b in ((-486.4, -482), (-480.6, -476.2))]
    # open beam roof over the entrance
    for x in (x0 + .55, -492.9): m.beam("Render", (x, top - .45, 24.2), (x, top - .45, 35), .9, .95, False)
    for z in np.linspace(25.4, 33.8, 7): m.beam("Render", (x0 + 1, top - .5, z), (-493.3, top - .5, z), .42, .75, False)
    guard(rect(-498.4, -495.2, 28, 31.2), S(-497, 29.6) + .14, 3.5, fins=3); boom(m, -498.6, 27.4, S(-499, 27), 0, -1, 2.7); boom(m, -498.6, 31.9, S(-499, 32), 0, 1, 2.6)
    # way in under G's terrace
    p = edge(9, 10); e = Edge(p[0], p[1]); y = S(-473, 29); skin("White", p, y - .4, .3, pitch=3.2); rail(m, shifted(p, -.15), lambda x, z: .3, .8); a, b = sorted((nearest_t(e, -472.5, 21), nearest_t(e, -472.5, 34.6))); m.panel("Void", e, a, b, y - .2, y + 3.2, .05); m.rib("Render", e, a - .4, b + .4, y + 3.2, y + 3.7, 0, .12, "flrtb"); m.fin("Render", e, (a + b) / 2, .8, y - .2, y + 3.2, .05, .2)
    m.beam("Lit", e.at(a + .5, y + 3.0, .1), e.at(b - .5, y + 3.0, .1), .08, .06, False)
    # outside of the long wall: round lights in red and blue, four small square windows (aerial)
    e = nearest(edges(solids[2][0]), -486, 37.9); T_ = lambda x: nearest_t(e, x, 37.9)
    for x, k in ((-481.4, "Blue"), (-477, "Red")): disc_(e, "White", T_(x), .1, .46, .03, 16); disc_(e, k, T_(x), .1, .36, .06, 16)
    for x in (-496, -492.4, -488.8, -485.2): m.panel("HutGlass", e, T_(x) - .28, T_(x) + .28, -.2 - .0, .36, .03); m.rib("Diamond", e, T_(x) - .36, T_(x) + .36, -.28, -.2, 0, .07, "ftb")
    # the ramp itself with its walls
    Z0, Z1 = 37.9, 47.44; strip = RAMPZ.intersection(box(-490, 0, -400, 60)); s = Site(m, strip, RL); s.lay("Slab", box(-490, Z1 - 1.5, -455, Z1), .12, step=4.0); k_ = [(-490, Z1), (-490, Z1 - 1.5)] + [(x, Z1 - 1.5) for x in np.arange(-488, -455, 2.0)] + [(-455, Z1 - 1.5)]; k_ = toward(k_, 0, -1); sheet(m, "Granite", k_, lambda x, z: RL(x, z) - .3, lambda x, z: RL(x, z) + .12); s.lay("Setts", s.rest, step=4.0)
    p = edge(10, 11); skin("White", p, lambda x, z: RL(x) - .6, .3, pitch=4); rail(m, shifted(p, -.15), lambda x, z: .3, .8)
    p = edge(12, 13); skin("White", p, lambda x, z: RL(x) - .6, .3, pitch=4); rail(m, shifted(p, -.15), lambda x, z: .3, .8)
    q = edge(11, 12)
    for x in (-480, -466, -452): mast_(x, Z1 - .8, RL(x) + .12, 5.2)
    # plant enclosures: slate base, long louvres, sloping cap, hedge between (west-15, drone-40)
    y0 = -6.7; H1 = lambda x: float(np.interp(x, [-487, -455], [-2.7, -.9]))
    for z0, z1, hi, xa, xb in ((47.5, 50.2, H1, -486.6, -455.4), (55.4, 58.2, lambda x: -2.35, -485.6, -458.4)):
        r = rect(xa, xb, z0, z1); n = 8
        for e in edges(r):
            P = [e.plan(t) for t in bays(e.L, 3.9)]; sheet(m, "Slate", P, y0, lambda x, z: hi(x) - 1.75); slabs(m, "SlateLine", P, lambda x, z: max(S(x, z), -6.4) - .1, lambda x, z: hi(x) - 1.75, 1.2, .5, .03, .02); sheet(m, "Hut", P, lambda x, z: hi(x) - 1.75, lambda x, z: hi(x) - .2)
            for a, b in zip(P, P[1:]):
                E = Edge(a, b)
                for k in range(7):
                    ya, yb = hi(a[0]) - 1.62 + k * .2, hi(b[0]) - 1.62 + k * .2; m.quad("Pole", E.at(.06, ya, .02), E.at(.06, ya + .1, .05), E.at(E.L - .06, yb + .1, .05), E.at(E.L - .06, yb, .02))
        o = .28; xs = np.linspace(xa - o, xb + o, n)
        for a, b in zip(xs, xs[1:]):
            ya, yb = hi(a), hi(b); level_quad(m, "HutRoof", [(a, ya, z0 - o), (b, yb, z0 - o), (b, yb, z1 + o), (a, ya, z1 + o)])
            for z, s in ((z0 - o, -1), (z1 + o, 1)): face("Steel", [(a, ya - .24, z), (a, ya, z), (b, yb, z), (b, yb - .24, z)], ((a + b) / 2, ya, z - s)); face("Steel", [(a, ya - .22, z), (b, yb - .22, z), (b, yb - .22, z - s * o), (a, ya - .22, z - s * o)], ((a + b) / 2, ya + 3, z))
        for x, s in ((xa - o, -1), (xb + o, 1)): face("Steel", [(x, hi(x) - .24, z0 - o), (x, hi(x), z0 - o), (x, hi(x), z1 + o), (x, hi(x) - .24, z1 + o)], (x - s, hi(x), z0))
        for a, b in zip(np.linspace(xa, xb, 5), np.linspace(xa, xb, 5)[1:]): m.collider(rect(a, b, z0, z1), y0, round(hi((a + b) / 2), 2))
        for x in np.arange(xa + 3, xb - 2, 5.6): z = z1 + .24; m.beam("Pole", (x, hi(x) - .42, z), (x, hi(x) - .42, z + .3), .2, .16)
    y = -4.55; m.flat("Soil", rect(-486.12, -454.3, 50.2, 55.5), y); m.flat("Soil", rect(-454.7, -454.3, 55.4, 58.4), -6.3); m.flat("Granite", rect(-486.7, -486.35, 47.5, 55.4), S(-486.5, 51)); leafy("Hedge", [(-483, 53.6), (-456, 53.6)], 1.7, .9, lambda x, z: y, 111); hedge(m, "Box", [(-483, 51.6), (-458, 51.6)], 1.2, .4, lambda x, z: y, 112, .12, 1.4)
    e = [(-486.2, 58.2), (-486.2, 47.5)]; wall(m, "Slate", toward([(-486.4, 47.5), (-486.4, 55.4)], -1, 0), .3, lambda x, z: S(x, z) - .4, -4.2, "Granite", .02); fence = [(-486.2, 50.5), (-486.2, 55), (-459, 55)]
    for a, b in zip(fence, fence[1:]):
        L = hypot(b[0] - a[0], b[1] - a[1]); n = int(L / .5)
        for i in range(n + 1): x, z = lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n); m.prism("Pole", obb(x, z, .04, .04), y, y + 1.3, False)
        m.beam("Pole", (a[0], y + 1.3, a[1]), (b[0], y + 1.3, b[1]), .06, .05, False)
    P = Site(m, box(-487.5, 47.44, -454.36, 59.4).difference(DECK).difference(box(-486.6, 47.4, -454.3, 58.2)).intersection(ENC), S); P.fill("Slab")
    r = ccw([(-458, 55.2), (-454.6, 55.2), (-454.6, 58.4), (-458, 58.4)]); m.wall("White", r, -6.4, -4.7); m.flat("Soil", r, -4.8); blossom(Polygon(r).buffer(-.3), -4.8, 115, ("Bright", "Bloom"))


# ---- 6. platform with the tree tubs, garage gates ---------------------------------------------------------------------------
def platform():
    p = edge(4, 5); lo = lambda x, z: S(x, z) - .5; sheet(m, "White", p, lo, -1.75); panels("White", p, S, -1.75, 4.05); taupe(p); collide(m, p, .3, -7, .35); pickets_(shifted(p, -.18), .35)
    # south-west face: garage mouth between white piers
    p = edge(5, 6); e = Edge(*p); taupe(p); pickets_(shifted(p, -.18), .35); m.poly("Render", [(x, -1.7, z) for x, z in ringof(USW.exterior)], False)
    for w in back_wall(USW): sheet(m, "Void", w, -6.4, -1.7); collide(m, coarse(w), .3, -6, -1.7)
    ends = (0, e.L * .13, e.L * .4, e.L * .67, e.L)
    for t in ends[1:-1]: r = [e.plan(t - .6, -.1), e.plan(t + .6, -.1), e.plan(t + .6, -1.2), e.plan(t - .6, -1.2)]; m.wall("White", r, -6.6, -1.7); m.collider(r, -6, -1.7)
    for t0, t1 in ((0, 1.8), (e.L - 5.2, e.L)): m.rib("White", e, t0, t1, -6.6, -1.75, -.4, 0, "flr")
    for q in (p, ): m.rib("White", e, 0, e.L, -2.25, -1.7, -.35, 0, "fb")
    t = e.L * .53; m.rib("Pole", e, t - 2.1, t + 2.1, -2.2, -1.75, 0, .06, "flrtb"); m.sign(e, t, -1.97, .08, 3.6, .36, "ÇIKIŞ", (255, 170, 60))
    for k in (.27, .53, .8): m.beam("Lit", e.at(e.L * k - 1.6, -1.8, -3.5), e.at(e.L * k + 1.6, -1.8, -3.5), .12, .06, False)
    for i, j in ((6, 7), (7, 8), (8, 9)):
        q = edge(i, j); skin("Render", q, lambda x, z: S(x, z) - .4, -1.6, None, back=False); taupe(q); rail(m, shifted(q, -.18), lambda x, z: .35, .8)
    # bay in front: islands, tickets, barriers
    for c, L in (((-497.6, 6.4), 5.5), ((-491.4, 12.2), 4.6)):
        r = fillet(obb(*c, L, 1.0, -45 + 90 * 0), .45, 3); y = S(*c); m.prism("Granite", r, y - .4, y + .17); f = 1 / RT
        for o, k, h in ((-1.4, "Pole", 1.5), (0, "Red", 1.05), (1.5, "Pole", 2.4)): m.prism(k, obb(c[0] + o * f, c[1] - o * f, .32, .32, 45), y + .1, y + h)
        boom(m, c[0], c[1], y + .1, f, f, 3.4)
    # planted corner with cabinets and flags (west-04)
    y = S(-500, 14); r = fillet(rect(-505.4, -491, 11.8, 17), 1.4, 3); r_ = Polygon(r).difference(ROAD); m.wall("Granite", ringof(r_.exterior), y - .5, y + .22); carpet(m, "Granite", r_.difference(r_.buffer(-.2)), lambda x, z: y + .22); carpet(m, "Soil", r_.buffer(-.2), lambda x, z: y + .18)
    for i, (x, z) in enumerate(scatter(box(-504.6, 12.6, -499.6, 16.4), 1.05, 21, .1)): r_.buffer(-.6).contains(Point(x, z)) and cone(m, "LeafDark" if i % 3 else "Leaf", x, y + .16, z, .5, .5 + .12 * (i % 2), 6, i)
    for z, x0_ in ((16.35, -499.6), (12.45, -501.6)): leafy("Hedge", [(x0_, z), (-492.2, z)], .75, .6, lambda x, z: y + .18, int(z))
    for x in (-497.0, -493.6): cabinet(obb(x, 14.4, 2.6, 1.6), y + .2, 1.9)
    cage(box(-499.1, 13.1, -491.5, 15.7), y + .18, 2.0, (-495.3, 15.7))
    for x, z, f in ((-504.3, 14.5, "White"), (-501.9, 12.9, "Red"), (-500.2, 15.5, "White")): flag_(x, z, y + .15, 10.4 if f == "Red" else 8.7, f, 12)


def taupe(p, hi=.35, lo=-1.75):
    """Smooth taupe metal panels, 4 m long, with an upstand along the platform."""
    sheet(m, "Taupe", p, lo, hi, .12); q = shifted(p, .12); panels("Taupe", q, lo, hi, 4.05, "Pole", .02); b = shifted(p, -.3); sheet(m, "Taupe", b[::-1], -.02, hi)
    for a, c, d, f in zip(q, q[1:], b[1:], b):
        for y, up in ((hi, True), (lo, False)): m.poly("Taupe", [(v[0], y, v[1]) for v in (a, c, d, f)], up)


def bank():
    """Mound of ivy and shrubs from a slate foot up to the platform edge, round the corner beside the booth (west-05)."""
    c = edge(0, 2); c = c if c[0][0] < c[-1][0] else c[::-1]; g = random.Random(5); P = dens(c, 1.15); L_ = LineString(c).length; out = lambda t: lerp(2.0, .75, smooth((t - 6) / 12)); J = lambda a: g.uniform(-a, a)
    flat = LineString(c)
    foot = [(-505.78, -37.3)] + [(x + (0 if i else -.18), z + out(flat.project(Point(x, z)))) for i, (x, z) in enumerate(P)] + [(c[-1][0] + .02, c[-1][1] + .1)]
    lo = lambda x, z: S(x, z) + .62; w = toward(foot, 0, 1); wall(m, "Slate", w, .3, lambda x, z: S(x, z) - .4, lo, "Granite", .03, .05); slabs(m, "SlateLine", w, S, lo, 1.2, .32, .035, .02); collide(m, coarse(w), .3, -6, -3.6)
    B = [(-505.62, -37.3)] + P + [c[-1]]; rows = 7; G_ = []
    for j in range(rows + 1):                                          # swelling out at first, then leaning back to a rounded crest just inside the edge
        v = j / rows; row = []
        for i, ((x, z), (fx, fz)) in enumerate(zip(B, foot)):
            end = i in (0, len(B) - 1); y0 = lo(fx, fz); top = .5 + .3 * sin(i * 1.3) + J(.14); d = 0 if v >= 1 else (1 - v ** 2.2) * .97; back = .75 if v >= 1 else 0
            y = y0 - .05 + (top - y0) * min(1, v * rows / (rows - 1)) if v < 1 else -.03
            row.append((x + (fx - x) * d + (0 if end else J(.13)), y + (0 if end or v in (0, 1) else J(.12)), z + (fz - z) * d - back + (0 if end or v == 0 else J(.13))))
        G_.append(row)
    for j in range(rows):
        for i in range(len(B) - 1):
            q = (G_[j][i], G_[j][i + 1], G_[j + 1][i + 1], G_[j + 1][i])
            for t in ((q[0], q[2], q[1]), (q[0], q[3], q[2])):
                r = sin(i * .9 + j * 1.7) + sin(i * .37 - j * .8) + J(.25); k = "Rust" if j == rows - 2 and r > .1 else "Leaf" if j == rows - 1 or r > .75 else "LeafDark"; n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])); m.tri(k, *(t if n[2] * 1.0 + n[1] * .8 - n[0] * (.6 if i == 0 else 0) > 0 else (t[0], t[2], t[1])))
    for q in range(760):                                               # loose leaves
        j, i = min(rows - 1, int(g.random() ** .8 * rows)), g.randrange(1, len(B) - 2); a, b, d = G_[j][i], G_[j][i + 1], G_[j + 1][i]; u, v = g.random(), g.random(); leaf_ = [lerp(a[n], b[n], u) + (d[n] - a[n]) * v for n in range(3)]
        n = np.cross(np.subtract(d, a), np.subtract(b, a)); n = n / np.linalg.norm(n); n = n if n[1] + n[2] > 0 else -n; o = np.array(leaf_) + n * .06; s_, t_ = np.cross(n, (0, 1, .1)), None; s_ = s_ / np.linalg.norm(s_); t_ = np.cross(n, s_); w_, r = g.uniform(.1, .2), g.uniform(0, tau)
        A = [tuple(o + (s_ * cos(r + k) + t_ * sin(r + k)) * w_ + n * (.09 if k == 0 else 0)) for k in (0, 2.1, 4.2)]; nn = np.cross(np.subtract(A[1], A[0]), np.subtract(A[2], A[0])); m.tri(("Rust", "Leaf", "Rust", "Gold")[q % 4] if j >= rows - 2 or j == rows - 3 and q % 3 == 0 else ("Leaf", "Hedge", "Leaf", "Rust", "Hedge", "Leaf")[q % 6], *(A if np.dot(nn, n) > 0 else (A[0], A[2], A[1])))
    for x, z, k in ((-502.4, -39.6, 1.0), (-500.6, -41.2, .86), (-493.4, -38.7, .8)): m.tree("BareTall", x, 0, z, k)


def garage_gate():
    """Two sett drives between slate walls going in under the plaza, planted bank beside them (west-05)."""
    p = edge(3, 4); e = Edge(*p); m.poly("Render", [(x, -1.75, z) for x, z in ringof(UPORT.exterior)], False); sheet(m, "Render", p, -1.8, .35, .1); m.poly("Render", [(x, .35, z) for x, z in ringof(Polygon(shifted(p, .1) + shifted(p, -.3)[::-1]).exterior)], True); sheet(m, "Render", shifted(p, -.3)[::-1], -.02, .35); pickets_(shifted(p, -.15), .35)
    for w in back_wall(UPORT): sheet(m, "Void", w, -5.6, -1.75); collide(m, coarse(w), .3, -5.5, -1.7)
    m.rib("White", e, e.L / 2 - .4, e.L / 2 + .4, -5.6, -1.75, -.8, 0, "flr"); m.beam("Lit", e.at(1, -1.85, -2.5), e.at(e.L - 1, -1.85, -2.5), .12, .06, False)
    lv = lambda x, z: S(x, z); f = 1 / RT
    # north side: plaza edge as rendered wall with slate foot, planted bank round the corner
    q = edge(2, 3); skin("Render", q, lambda x, z: S(x, z) - .5, .3); sheet(m, "Slate", q, lambda x, z: S(x, z) - .4, lambda x, z: S(x, z) + 1.1, .16); slabs(m, "SlateLine", shifted(q, .16), S, lambda x, z: S(x, z) + 1.1, 1.2, .5, .03, .02); pickets_(shifted(q, -.15), .3)
    bank()
    # wall between the two drives, running on into the mouth, and south wall, both with pickets
    for w, h in (([(-503, -29.6), (-484.6, -30.3), (-475.4, -39.6)], 1.15), ([(-502.4, -21.6), (-485.8, -25.8)], 1.05)):
        w = toward(dens(w, 3), 0, 1); hi = lambda x, z: S(x, z) + h; bk_ = shifted(w, -.45)[::-1]; wall(m, "Slate", w, .45, lambda x, z: S(x, z) - .4, hi, "Granite", .02, .05); [slabs(m, "SlateLine", v, S, hi, 1.2, .5, .035, .02) for v in (w, bk_)]; pickets_(shifted(w, -.22), lambda x, z: hi(x, z) + .05, 1.0); collide(m, coarse(w), .45, -7, -3)
    # white octagonal booth, guard house, cabinets
    x, z = -501.2, -32.8; y = S(x, z); r = fillet(rect(x - 1.2, x + 1.2, z - 1.2, z + 1.2), .55, 1); m.wall("White", r, y - .1, y + 2.3); m.moulding("White", r, [(0, y + 2.3), (.18, y + 2.35), (.18, y + 2.55), (-.3, y + 2.8)]); m.flat("White", offset(r, -.3), y + 2.8); m.collider(r, y, y + 2.7)
    for e_ in edges(r, 1): m.panel("HutGlass", e_, .25, e_.L - .25, y + 1.1, y + 2.1, .03)
    x, z = -490.6, -21.6; guard(obb(x, z, 3.6, 3.2, -14), S(x, z) + .1, 3.4, fins=3); x, z = -496.6, -16.4; cabinet(obb(x, z, 5.4, 2.6, -45), S(x, z) + .1, 2.5); f_ = obb(x, z, 7.0, 4.2, -45); cage(Polygon(f_), lambda x, z: S(x, z) + .12, 2.1, (x - 2.1 / RT, z - 2.1 / RT))
    tri = Polygon([(-501, -20.4), (-482.4, -26.8), (-499.4, -9.8), (-501.8, -9.8)]).difference(DECK.buffer(.2)); carpet(m, "Granite", tri.difference(tri.buffer(-.2)), S, .16); skirt(m, "Granite", tri, S, -.1, .16); carpet(m, "Soil", tri.buffer(-.2), S, .12)
    for l in ([(-500.2, -19.7), (-494.6, -21.5)], [(-500.6, -13.2), (-500.6, -10.6)], [(-491.4, -17.6), (-486.6, -22.4)]): leafy("Hedge", l, 1.0, .7, lambda x, z: S(x, z) + .12, int(l[0][1]) + 200)
    for i, (x, z) in enumerate(scatter(tri, 1.6, 9, .7)): Polygon(f_).buffer(.4).union(Point(-490.6, -21.6).buffer(2.9)).contains(Point(x, z)) or cone(m, ("Leaf", "Gold")[i % 2], x, S(x, z) + .1, z, .42, .5, 6, i)
    for (x, z), (dx, dz) in (((-496.4, -30.6), (0, -1)), ((-496.6, -23.7), (0, -1))): boom(m, x, z, S(x, z), dx, dz, 3.4 if z < -28 else 4.9, bands="Red"); m.prism("Red", obb(x + .5, z - .1, .3, .3), S(x, z), S(x, z) + 1.05); m.prism("Pole", obb(x + .5, z - .1, .12, .12), S(x, z) + 1.05, S(x, z) + 1.9)
    for x, z in ((-484.5, -30.5), (-477.6, -42.0)): mast_(x, z, S(x, z), 5.6, 45)
    mark(m, "Void", LineString([(-505.9, -34.4), (-505.75, -25.6)]).buffer(.15, cap_style=2), .025)                 # drain across the mouth


def verge(q, h, seed=130):
    """Overgrown bank against the fence wall (ne-01): leans on the wall, bulges, and runs out on the pavement."""
    g = random.Random(seed); P = [c for c in dens(q, .75)]; n = len(P); rows = []
    top = lambda x, z: max(pave(x, z) + .15, h - .34)
    for d, f in ((.03, 1.0), (.5, .97), (.95, .8), (1.25, .5), (1.42, .2), (1.5, 0)):       # distance from the wall, share of the height
        row = []
        for k, (x, z) in enumerate(shifted(P, d)):
            lo_, hi_ = pave(*P[k]), top(*P[k]); a = min(1, k / 3, (n - 1 - k) / 3); w = min(1, (hi_ - lo_) / 1.4) * (.35 + .65 * a); o = P[k]
            row.append((o[0] + (x - o[0]) * w, lerp(lo_, hi_, f * (.5 + .5 * a)) + (g.uniform(-.13, .13) if f > 0 else -.05), o[1] + (z - o[1]) * w))
        rows.append(row)
    before = len(m.tris["Verge"]); m.surface("Verge", rows)
    for t in range(before, len(m.tris["Verge"])):                     # every facet faces up and away from the wall
        a, b, c = m.tris["Verge"][t]; nrm = np.cross(np.subtract(b, a), np.subtract(c, a)); mid = min(range(n), key=lambda k: abs(P[k][0] - a[0]) + abs(P[k][1] - a[2])); o_ = np.subtract(rows[-1][mid], rows[0][mid])
        if nrm[1] + .3 * (nrm[0] * o_[0] + nrm[2] * o_[2]) < 0: m.tris["Verge"][t] = (a, c, b)
    for t in range(int(n * 34)):                                      # leaves and dry stems in the photo's olive, green and straw
        k, r = g.randrange(n - 1), g.randrange(len(rows) - 1); u, v = g.random(), g.random(); A, B, C = (np.array(x) for x in (rows[r][k], rows[r][k + 1], rows[r + 1][k]))
        c = A + (B - A) * u + (C - A) * v; nrm = np.cross(B - A, C - A); nrm = nrm / (np.linalg.norm(nrm) or 1); nrm = nrm if nrm[1] > 0 or (abs(nrm[1]) < .05) else -nrm; e1 = (B - A) / (np.linalg.norm(B - A) or 1); e2 = np.cross(nrm, e1); w, t0 = g.uniform(.07, .14), g.uniform(0, 6.3)
        T = [tuple(c + nrm * (.05 + .06 * (q_ == 0)) + (e1 * cos(t0 + q_ * 2.1) + e2 * sin(t0 + q_ * 2.1)) * w) for q_ in range(3)]
        N_ = np.cross(np.subtract(T[1], T[0]), np.subtract(T[2], T[0])); T = T if np.dot(N_, nrm) > 0 else [T[0], T[2], T[1]]; m.tri(("Leaf", "VergeDry", "Leaf", "VergeLight")[t % 4], *T)


# ---- 7. round the north-west bend: hedge bank, service lane, yard ------------------------------------------------------------
def north():
    lo = lambda x, z: pave(x, z) - .5
    # wall of plants under a pale coping with pickets (west-06)
    for q, h in ((edge(139, 142), .3), (edge(133, 136), .3)):
        q = dens(q, 3); sheet(m, "Render", q, lo, h); b = shifted(q, -.35); sheet(m, "Render", b[::-1], -.02, h); [m.poly("Render", [(v[0], h, v[1]) for v in s], True) for s in zip(q, q[1:], b[1:], b)]; collide(m, coarse(q), .35, -8, h)
        verge(q, h)
        pickets_(shifted(q, -.17), h)
    # service lane in front of the restaurants: level with their floor, planter wall takes up the fall of the road; both ends run down to the pavement
    lane = FIELD.intersection(box(-500, -165, -405, -78)); lvl = lambda x, z: lerp(pave(x, z), -.1, min(smooth((x + 490) / 8), min(1, max(0, (-428 - x) / 17))))
    front = LineString([(-498.4, -77.5), (-490.4, -90.2), (-453.6, -129.8), (-429, -153.1), (-413.3, -160.3)]); full = substring(front, 9, front.project(Point(-430.5, -151.7)))
    core = max(polys(CAMPUS.difference(ROAD.buffer(.05)).buffer(-.72)), key=lambda p: p.area).exterior; q0, q1 = sorted(core.project(full.interpolate(f, normalized=True)) for f in (0, 1)); c = substring(core, q0, q1); c = LineString([p[:2] for p in c.simplify(.05).coords]); P = c.buffer(.62, cap_style=2, join_style=2).difference(ROAD.buffer(.02)).difference(DECK); L = Site(m, lane, lvl); L.cut(P)
    yt = lambda x, z: max(pave(x, z) + .8, lvl(x, z) + .36); walls = P.difference(P.buffer(-.13, join_style=2)); carpet(m, "Render", walls, yt); skirt(m, "Render", P, yt, -2.6, 0); carpet(m, "Soil", P.buffer(-.13, join_style=2), yt, -.06)
    leafy("Hedge", [p[:2] for p in substring(c, .5, c.length - .5).coords], .95, .42, yt, 140, base=-.06)
    for s in np.arange(3, c.length - 1, 3): a, b = c.interpolate(s - .015), c.interpolate(s + .015); d = c.interpolate(s); u = _u((a.x, a.y), (b.x, b.y)); [m.quad("Shade", *(lambda o: [(a.x + u[1] * o, pave(d.x, d.y), a.y - u[0] * o), (a.x + u[1] * o, yt(d.x, d.y) - .01, a.y - u[0] * o), (b.x + u[1] * o, yt(d.x, d.y) - .01, b.y - u[0] * o), (b.x + u[1] * o, pave(d.x, d.y), b.y - u[0] * o)][::1 if o > 0 else -1])(o)) for o in (.65, -.65)]
    for i, s in enumerate(np.arange(3.2, c.length - 2, 6.4)): d = c.interpolate(s); m.tree("BareTall", d.x, yt(d.x, d.y) - .1, d.y, .82)
    for s in np.arange(6.4, c.length - 2, 12.8): d = c.interpolate(s); mast_(d.x, d.y, yt(d.x, d.y) - .1, 5.4, 45)
    d = c.interpolate(26); y = pave(d.x, d.y); x, z = d.x, d.y; m.tube("Pole", [(x, y, z), (x - .5, y + 6.6, z - .3)], [.42, .3], 12, False); m.loft("Hut", [(y + 6.4, obb(x - .5, z - .3, 3.6, 1.9, 45)), (y + 8.3, obb(x - .5, z - .3, 4.1, 2.3, 45))], bottom=True); m.collider(obb(x, z, .8, .8), y, y + 6)
    L.lay("Setts", L.rest, step=4.0); q = dens(edge(138, 139), 2.5); skin("Slate", q, lambda x, z: lvl(x, z) - .4, .02, None, back=False); q = [p for p in q if p[0] > -437.5]; pickets_(shifted(q, -.15), .02)
    # rest of the bend: pavement up to the deck
    q = FIELD.intersection(box(-560, -100, -496, -60)).difference(lane).union(FIELD.intersection(box(-412, -170, -385, -150)).difference(lane)); carpet(m, "Slab", q.difference(box(-385.001, -170, -330, 0)), pave)
    q = edge(136, 138); skin("Render", dens(q, 3), lo, .3); pickets_(shifted(q, -.17), .3)
    # yard with the garage ramps behind the restaurants
    yard = FIELD.intersection(box(-385, -170, -330, -95)).union(FIELD.intersection(box(-400, -162, -364, -120))); mouths = [under(edge(132, 133), 6), under(edge(128, 129), 6)]; yard = yard.difference(box(-412, -170, -385, -150)); Y = Site(m, unary_union([yard] + mouths).buffer(.003).buffer(-.003), N)
    for u, (i, j) in zip(mouths, ((132, 133), (128, 129))):
        p = edge(i, j); e = Edge(*p); m.poly("Render", [(x, -1.0, z) for x, z in ringof(u.exterior)], False); fascia(p, -1.05, .3, "White", pitch=3.2, course=False)
        for w in back_wall(u): sheet(m, "Void", w, -7.4, -1)
        m.beam("Lit", e.at(1, -1.1, -2), e.at(e.L - 1, -1.1, -2), .1, .06, False)
        for t in (.25, e.L - .25): m.rib("White", e, t - .25, t + .25, -7.4, -1, -.8, 0, "flr")
    for i, j in ((127, 128), (129, 130), (131, 132)):
        q = [p for p in dens(edge(i, j), 1.5) if p[0] <= -329.9]
        if len(q) > 1: skin("White", q, lambda x, z: N(x, z) - .5, .3, pitch=3.2); rail(m, shifted(q, -.15), lambda x, z: .3, .8)
    q = edge(130, 131); skin("White", q, lambda x, z: N(x, z) - .5, .3)
    green = Polygon([(-357.6, -141.6), (-354.6, -138.4), (-341.4, -152), (-344.4, -155.2)]); hi = lambda x, z: lerp(-.3, N(x, z) + .9, smooth((x + 356) / 15)); Y.cut(green); sheet(m, "White", ring_out(green), lambda x, z: N(x, z) - .4, lambda x, z: hi(x, z) + .15); carpet(m, "White", green.difference(green.buffer(-.25, join_style=2)), hi, .15); carpet(m, "Grass", green.buffer(-.25, join_style=2), hi, .05, 3)
    leafy("Hedge", [(-355, -141.4), (-343.6, -152.6)], 1.1, .6, lambda x, z: hi(x, z) + .05, 150)
    # beam-roofed ramp and a second plain one with white walls
    a = np.array((-339.6, -146.2)); u = np.array((-1, 1)) / RT; v = np.array((1, 1)) / RT; Q = lambda s, t: tuple(a + u * s + v * t)
    for t0, t1, beams in ((0, 5.6, True), (6.2, 10.4, False)):
        L_ = 20 if beams else 15.5; body = Polygon([Q(0, t0), Q(L_, t0), Q(L_, t1), Q(0, t1)]).intersection(yard)
        if body.area < 5: continue
        for t in (t0, t1):
            w = [Q(s, t) for s in np.linspace(0, L_, 6)]; w = [c for c in w if yard.contains(Point(c))]; h = lambda x, z: N(x, z) + 1.35 if not beams else max(N(x, z) + 1.6, -2.9)
            if len(w) > 1: wall(m, "White", w, .35, lambda x, z: N(x, z) - .4, h); collide(m, w, .35, -8, -4)
        if beams:
            for s in np.arange(1.2, L_ - .5, 1.75):
                p, q_ = Q(s, t0), Q(s, t1)
                if yard.contains(Point(p)) and yard.contains(Point(q_)): yy = max(N(*p) + 1.75, -2.75); m.beam("White", (p[0], yy, p[1]), (q_[0], yy, q_[1]), .62, .34, False)
        Y.lay("Granite", body, .02)
    hut_ = obb(-337.4, -156.4, 4.6, 3.0, 0); guard(hut_, N(-337, -156), 3.1, fins=3); Y.cut(Polygon(hut_).buffer(-.05))
    w = toward([(-364.3, -160.4), (-345.5, -160.4)], 0, -1); wall(m, "Render", dens(w, 3), .3, lambda x, z: pave(x, z) - .5, lambda x, z: pave(x, z) + .55, "Diamond", .02); pickets_(shifted(w, -.15), lambda x, z: pave(x, z) + .62, 1.2); leafy("Hedge", [(-363.4, -159.2), (-346.4, -159.2)], 1.0, .9, N, 151)
    Y.lay("Soil", box(-364.2, -160.2, -345.6, -158.4), .06); q = Y.lay("Slab", box(-400, -170, -330, -160.75)); Y.fill("Setts")
    boom(m, -344.6, -159, N(-344.6, -159), 1, 0, 3.2)
    for x, z in ((-368, -146), (-347, -131), (-334, -141), (-374, -138)): mast_(x, z, N(x, z), 5.4, 45) if yard.contains(Point(x, z)) else None
    for x, z in ((-399, -162.6), (-352, -162.2)): streetlamp(m, x, z, pave(x, z), 0, -1)


def ring_out(p):
    r = ringof(p.exterior); r = r if area(r) > 0 else r[::-1]; return r + r[:1]


garden(); streets(); prow(); slate_wall(); lower_terrace(); ramp_house(); platform(); garage_gate(); north()
m.colliders += [dict(mesh=k) for k in ("Slab", "Setts", "Grass", "Burgundy", "Granite", "Soil")]
for r in (rect(-490, -487.6, 19.8, 24.8), rect(-486.8, -485, 54.6, 58.4), rect(-456.4, -454.2, 47.3, 50.6), rect(-459, -456.8, 54.9, 58.4), rect(-444.6, -441.6, 116.4, 119.6)): m.flat("Granite", r, min(S(*c) for c in r) - .1)      # closes slivers between plinths
def hem():
    """Closes the small step between this paving and the kerbs of Roads.py: a skirt facing the road."""
    seam = FIELD.boundary.intersection(ROAD.buffer(.03))
    for l in lines_in(seam, box(-600, -300, 0, 300), .05):
        for a, b in zip(dens(l, 5), dens(l, 5)[1:]):
            u = _u(a, b); mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if hypot(b[0] - a[0], b[1] - a[1]) < .05: continue
            if not ROAD.buffer(.02).contains(Point(mid[0] + u[1] * .1, mid[1] - u[0] * .1)): a, b = b, a
            m.quad("Slab", *[(c[0], pave(*c) + o, c[1]) for c, o in ((a, -.45), (a, .02), (b, .02), (b, -.45))])


hem()
drape(m)
for a, b in dict(Box="Hedge", LeafDark="Hedge", Pale="Planter", HutRoof="Shade", Bright="GoldTip", Sign="Red").items(): m.tris[b] += m.tris.pop(a, [])      # near-identical tones share one mesh
if __name__ == "__main__": m.export()
