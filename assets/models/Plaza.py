"""The plaza at deck level (Y 0): "PlazaDeck" = paving, lawns, pools, skylights, sunken courts, planting and furniture;
"Pavilions" = retail pavilions, kiosks, escalator canopies, vents and the lattice dome.
Plan: the traced architects' drawing (trace.json) for the middle and the east; rectified satellite tiles (satellite.md) where the built
west court differs from the drawing. Sizes of paving and furniture: site videos (kit-paving-furniture.md, seg*.md).
The ground is one flat partition of the deck: every zone is cut out of what is left, so no two pavings overlap. Thin things
(drains, tactile bars, white setts) float 3 cm above it."""
import random, re
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
from kit import *
from kit import _unit

G = random.Random(7); AX = .5; UP = .03; R2 = sqrt(2)
TR = json.load(open(os.path.expanduser("~/.cache/ifm-dem/trace.json"))); B = footprints()
m, v = Model("PlazaDeck"), Model("Pavilions")
for k, a in dict(
    SlabA=("Limestone", (206, 197, 179)), SlabB=("Limestone", (202, 192, 174)), SlabC=("Limestone", (210, 202, 185)),
    Joint=("Limestone", (142, 134, 120)), WoodB=("WoodPlanks", (122, 115, 107)), Brown=("Limestone", (158, 132, 114)), BrownB=("Limestone", (146, 122, 106)), Sett=("CeramicTiles", (116, 119, 120)), BurgA=("Marble", (122, 92, 93)), BurgB=("Marble", (112, 80, 84)), 
    Edge=("Granite", (92, 96, 100)), Wood=("WoodPlanks", (134, 126, 117)), Grass=("Grass", (92, 122, 62)), Soil=("Ground", (92, 66, 54)), 
    Hedge=("LeafyGrass", (58, 84, 46)), Silver=("LeafyGrass", (98, 114, 86)), Tuft=("LeafyGrass", (98, 124, 62)), Gold=("LeafyGrass", (150, 150, 60)),
    White=("SmoothPlastic", (214, 210, 198)), Planter=("Concrete", (206, 199, 184)), Lamp=("Metal", (38, 47, 53)),
    Trough=("Concrete", (70, 72, 75)), Green=("SmoothPlastic", (24, 138, 84)),
    Metal=("Metal", (196, 200, 200)), Timber=("Wood", (118, 74, 52)), 
    Red=("SmoothPlastic", (186, 40, 40)), Blue=("SmoothPlastic", (74, 106, 152))).items(): m.mat(k, *a)
m.mat("Sky", "Glass", (92, 124, 124), .2, .28); m.mat("Water", "Glass", (40, 54, 60), .25); m.mat("Rail", "Glass", (190, 212, 208), .1, .6); m.mat("Lit", "Neon", (255, 226, 178)); m.mat("Screen", "Neon", (96, 188, 204))


def polys(g): return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .03]
def P(*pts): return Polygon(pts).buffer(0)
def R(x0, x1, z0, z1): return box(min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))
def mz(z): return 2 * AX - z                                          # mirror across the garden axis
def mirror(r): return [(x, mz(z)) for x, z in r]
def W(p, q): return ((p + q) / R2, (p - q) / R2)                       # west court frame: p across the walk (south-west +), q along it (toward the fountain +)
def WR(p0, p1, q0, q1): return Polygon([W(p0, q0), W(p1, q0), W(p1, q1), W(p0, q1)])
def ring_of(p): return list(p.exterior.coords)[:-1]
def spin(ring, a, x, z):
    c, s = cos(radians(a)), sin(radians(a)); return [(x + u * c - w * s, z + u * s + w * c) for u, w in ring]


def tri_up(M, key, a, b, c):
    if (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]) < 0: b, c = c, b
    M.tri(key, a, b, c)


def quad_up(M, key, r, y): tri_up(M, key, *[(x, y, z) for x, z in r[:3]]); tri_up(M, key, *[(x, y, z) for x, z in (r[0], r[2], r[3])])


PODS = unary_union([R(141.4, 185.4, 100, 111.3), R(141.4, 185.4, -110.2, -99)])        # the entrance vaults of VakifA and VakifB are open down to the road: no paving across them


def emit(M, key, p, y):
    if p.intersection(PODS).area > .03: return [emit(M, key, q, y) for q in polys(p.difference(PODS))]
    x0, z0, x1, z1 = p.bounds
    if max(x1 - x0, z1 - z0) > 150:                                   # keep triangles short enough for the mesh size limit and for culling
        c = (box(x0, z0, (x0 + x1) / 2, z1), box((x0 + x1) / 2, z0, x1, z1)) if x1 - x0 > z1 - z0 else (box(x0, z0, x1, (z0 + z1) / 2), box(x0, (z0 + z1) / 2, x1, z1))
        for b in c: [emit(M, key, q, y) for q in polys(p.intersection(b))]
        return
    p = p.simplify(.015)
    if p.area > .03 and p.is_valid: M.flat(key, ring_of(p), y, True, [ring_of(Polygon(h)) for h in p.interiors])


# ---- openings in the deck ---------------------------------------------------------------------------------------
def skyring(A, Bs): return A + Bs[::-1]


S1 = ([(-69.4, 5.2), (-32, 5.2)], [(-68.2, 10.3), (-62, 12), (-54, 13.2), (-44, 13.7), (-32, 13.4)]); X1 = [(-31.7, 5.2), (-27.4, 5.2), (-29.9, 13.2), (-31.7, 13.35)]
S2 = ([(-21.7, 5.7), (-10.9, 5.5)], [(-21.1, 16.4), (-8.9, 16.9)]); S3 = ([(-5.4, 5.6), (21.4, 5.2)], [(-3.4, 16.8), (25.4, 16.1)])
S4 = ([(34.5, 5.2), (69.6, 5.2)], [(34.5, 13.9), (43, 13.9), (53, 13.2), (62, 11.9), (68.7, 10.3)]); X4 = [(28.5, 5.2), (34.2, 5.2), (34.2, 13.9), (33.4, 13.9)]
SKY = []                                                              # (side A, side B, columns, rows, crown, depth, louvred short ends)
for s, nu, nv, h in ((S1, 15, 4, 1.15), (S2, 5, 5, .95), (S3, 11, 5, 1.2), (S4, 14, 4, 1.15)):
    SKY.append((*s, nu, nv, h, 5.2, "")); SKY.append((mirror(s[0]), mirror(s[1]), nu, nv, h, 5.2, ""))
WA, WC = [(-397, 51.5), (-374.5, 29), (-369, 47.6), (-385, 63.8)], [(-357, 10), (-346, -1.5), (-340.5, 19), (-353, 30.8)]
SUNK = [(-371.5, 25.6), (-360, 14), (-354.9, 33), (-366.5, 45)]
for r in (WA, WC): SKY.append(([r[0], r[1]], [r[3], r[2]], 11 if r is WA else 6, 6, .9, 5.2, ""))
for x0, x1, e in ((-265.8, -257.6, ""), (-252.4, -245.8, "a"), (-225.7, -217.9, ""), (-208.1, -200.3, "a"), (-165, -156.8, ""), (-149.4, -142.6, "b"), (-113.2, -106, "b"), (105.7, 113.4, "b"), (136.2, 144.6, "b"), (207.6, 219.6, "ab")):
    SKY.append(([(x0, -2.6), (x1, -2.6)], [(x0, 3.6), (x1, 3.6)], max(3, round((x1 - x0) / 2.2)), 3, .85, 2.4, e))
# east court: louvred walls under flat white caps; the tuple gives the cap widths at -x, +x, -z, +z (satellite)
SKY.append(([(303, -5.2), (344, -5.2)], [(303, 8.2), (344, 8.2)], 14, 5, .55, 5.2, (1.9, 1.9, .5, .5))); SKY.append(([(319.6, -32.4), (325.4, -32.4)], [(319.6, -18), (325.4, -18)], 2, 6, .7, 4, "")); SKY.append(([(343.8, -42.2), (359.2, -42.2)], [(343.8, -27.2), (359.2, -27.2)], 6, 5, .6, 5.2, (1.6, 1.6, .5, 1.9)))
sky_holes = [Polygon(skyring(a, b)) for a, b, *_ in SKY]
COURTS = [R(194.4, 221, -68.6, -43.2), R(194.4, 221, 43.4, 68.7), R(-169.4, -151.8, -80.2, -62.4)]     # open to the streets under the plaza
FA, FC = (-1 / R2, 1 / R2), (-330.8, -5)                                                                # fountain axis (points away from the portal of I)
def F(u, w): return (FC[0] + FA[0] * u + FA[1] * w, FC[1] + FA[1] * u - FA[0] * w)
def FR(u0, u1, w0, w1): return Polygon([F(u0, w0), F(u1, w0), F(u1, w1), F(u0, w1)])
POOL_E = (332.2, 337.6, -36.6, -23.6)
POOLS = [(R(*POOL_E), .5), (FR(-6.3, 6.3, -2.35, 2.35), .5), (WR(-255.2, -251.1, -316.6, -305.6), .55), (R(-84.5, -79.6, 42, 46.8), .3), (R(79, 83.9, 42, 46.8), .3), (R(79, 83.9, -46.8, -41.8), .3), (P((-171.5, 94.6), (-165.2, 94.4), (-164.4, 96.2), (-170.8, 96.4)), .3), (P((14, 128.6), (16.9, 128.6), (16.9, 135), (14, 135.6)), .3)]
ESC = [(R(a, a + 10, z, z + 4), d) for z in (24.6, mz(28.6)) for a, d in ((-33.6, 1), (-18.4, -1))] + [(R(166.4, 175.4, -1.4, 2.4), 1), (WR(-254.6, -250.4, -238.4, -229), 0)]
holes = unary_union(sky_holes + [p for p, _ in ESC] + [Polygon(SUNK)] + COURTS + [p for p, _ in POOLS])
deck = Polygon(TR["deck"]).buffer(0)

# floors other models bring along at deck level
B["G"] = [(-420.3, 31.8), (-372.7, -14.8), (-398.9, -41.5), (-459.9, 18.4), (-447.1, 31.5)]              # rings as built by BlockG and PavilionsNorth
B.update(Rec1=[(-387, -132.6), (-408.7, -154.4), (-421.5, -141.6), (-399.7, -119.9)], Rec2=[(-411.3, -108.5), (-432.9, -130.2), (-445.7, -117.4), (-424, -95.8)], Rec3=[(-435.4, -83.8), (-457.3, -105.8), (-470.1, -93), (-448.1, -71.1)])
own = [Polygon(B[k]).buffer(.25 if k == "KL" else .02 if k == "G" or k[:3] == "Rec" else -.05) for k in B if k[:3] != "Pav"]
own.append(P((-341.1, -51.5), (-343, -53.4), (-351.3, -45.1), (-349.5, -43.3)))
own += [P((390.3, 11.4), (373.6, 28.6), (387.9, 42.5), (407.4, 19.1), (396.6, 17.4)), P((284.1, 110.1), (277.1, 117), (289.4, 127.6), (312.3, 124.2), (301, 106)),
        P((474.9, -134.8), (471.5, -138.3), (461.5, -143.9), (446.8, -144.5), (426.8, -138.9), (462, -112), (472.3, -92), (481.1, -114.8), (479.7, -126.1)), P((380.8, -107.6), (374.2, -125.7), (345.3, -115.1), (351.9, -97)),
        P((383.6, 4.7), (370.5, 1.5), (380, -37.1), (427.6, -25.5), (416.6, 13.1), (408.4, 10.7)), P((425, -9.2), (414.6, -12.9), (396.6, 17.4), (413.5, 23.2)), R(91.8, 127.2, 119.8, 145.8)]
own = unary_union(own)
free = deck.difference(holes).difference(own)
emitlist = polys(deck.difference(holes).difference(unary_union([Polygon(B[k]).buffer(-2) for k in B if k[:3] != "Pav"])))
for p in emitlist: emit(m, "SlabB", p.simplify(.35), -.12)                          # closes the hairline joints of the partition and the reveals of the shopfronts

SHOW = []                                                             # (key, polygon) for the 2-D check


def take(g):
    global free
    g = g if g.is_valid else g.buffer(0); q = free.intersection(g); free = free.difference(g); return q


def lay(key, g, y=0):
    q = take(g)
    for p in polys(q): emit(m, key, p, y); SHOW.append((key, p))
    return q


def slabs(g, ang, rows, length, keys, at=(0, 0), claim=True, joint=None):
    """Courses of stone along `ang` degrees; every slab is its own quad in one of the tones."""
    q = take(g) if claim else g
    for p in polys(q):
        SHOW.append((keys[0], p)); l = affinity.rotate(p, -ang, origin=at); u0, w0, u1, w1 = l.bounds; pl = prep(l); ca, sa = cos(radians(ang)), sin(radians(ang))
        def world(u, w): u -= at[0]; w -= at[1]; return (at[0] + u * ca - w * sa, at[1] + u * sa + w * ca)
        span = sum(rows); w = at[1] + floor((w0 - at[1]) / span) * span; i = 0
        while w < w1:
            h = rows[i % len(rows)]; i += 1
            if w + h > w0:
                u = u0 - G.random() * length
                while u < u1:
                    a = length * G.uniform(.7, 1.3); c = box(u, w, u + a, w + h); key = keys[min(int(G.random() ** 1.3 * len(keys)), len(keys) - 1)]
                    if pl.contains(c): quad_up(m, key, [world(u, w), world(u + a, w), world(u + a, w + h), world(u, w + h)], 0)
                    elif pl.intersects(c):
                        for z in polys(l.intersection(c)): m.flat(key, [world(*t) for t in ring_of(z)], 0, True, [[world(*t) for t in ring_of(Polygon(h_))] for h_ in z.interiors])
                    if joint and u > u0 and pl.contains(Point(u, w + h / 2)): line("Joint", [world(u, w), world(u, w + h)], joint)
                    u += a
                if joint and w > w0 + .05:
                    q_ = l.intersection(LineString([(u0 - 1, w), (u1 + 1, w)]))
                    for z in getattr(q_, "geoms", [q_]):
                        if z.length > .1: line("Joint", [world(*t) for t in (z.coords[0], z.coords[-1])], joint)
            w += h


STONE, BURG = ("SlabA", "SlabC", "SlabB"), ("BurgA", "BurgB", "BurgA")
def stone(g, ang, at=(0, 0)): slabs(g, ang, (.9, 1.5, .9), 4.6, STONE, at, joint=None)
def field(g, ang, at=(0, 0)): slabs(g, ang, (8, 5.2), 26, STONE, at)     # courses in bundles: unwalked areas
def burg(g, ang, at=(0, 0), w=.7): slabs(g, ang, (w,), 1.9, BURG, at)


def line(key, pts, w, y=UP, M=m):
    pts = [(p[0], p[1]) for p in LineString(pts).segmentize(120).coords]
    for a, b in zip(pts, pts[1:]):
        u = _unit(a, b); n = (-u[1] * w / 2, u[0] * w / 2); quad_up(M, key, [(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])], y)


def whites(g, ang, density, key="SlabC", s=.125):
    ca, sa = cos(radians(ang)), sin(radians(ang)); c = 1 / sqrt(density)
    for p in polys(g):
        l = affinity.rotate(p, -ang, origin=(0, 0)); pl = prep(l.buffer(-.15)); u0, w0, u1, w1 = l.bounds
        for i in range(int((u1 - u0) / c) + 1):
            for j in range(int((w1 - w0) / c) + 1):
                u, w = u0 + (i + G.random()) * c, w0 + (j + G.random()) * c; u, w = round(u / .108) * .108, round(w / .108) * .108
                if pl.contains(Point(u, w)): quad_up(m, key, [(a * ca - b * sa, a * sa + b * ca) for a, b in ((u, w), (u + s, w), (u + s, w + s), (u, w + s))], .022)


def checker(g, ang, c=1.1, base="Sett", keys=("SlabC", "SlabC", "SlabB")):
    """Regular grid on basalt (drone-47): every cell has one pale block, every other row a thin pale strip that ties two columns."""
    q = take(g)
    for p in polys(q):
        SHOW.append((base, p)); emit(m, base, p, 0); l = affinity.rotate(p, -ang, origin=(0, 0)); pl = prep(l); u0, w0, u1, w1 = l.bounds; ca, sa = cos(radians(ang)), sin(radians(ang))
        for j in range(int((w1 - w0) / c) + 1):
            for i in range(int((u1 - u0) / c) + 1):
                u, w = u0 + i * c, w0 + j * c
                for a, b, d, f, k in ((.06 if i % 2 else .3, .1, .62, .5, keys[(i * 7 + j * 3) % len(keys)]), (.02, .72, .94, .2, "SlabC")):
                    if f < .3 and (i + j) % 2: continue
                    t = box(u + a * c, w + b * c, u + (a + d) * c, w + (b + f) * c)
                    if pl.contains(t): quad_up(m, k, [(x * ca - z * sa, x * sa + z * ca) for x, z in ring_of(t)], UP)


def stripes(g, ang=90):
    """Brown stone in long courses with thin cream strips between the slabs (drone-34, drone-35)."""
    q = take(g)
    for p in polys(q):
        SHOW.append(("Brown", p)); emit(m, "SlabC", p, 0); l = affinity.rotate(p, -ang, origin=(0, 0)); pl = prep(l); u0, w0, u1, w1 = l.bounds; ca, sa = cos(radians(ang)), sin(radians(ang)); w = w0 + .1
        while w < w1:
            u = u0 + G.uniform(.05, .8); h = G.choice((.62, .62, .84))
            while u < u1:
                a = G.uniform(1, 2.7); a = min(a, u1 - u - .05); t = box(u, w, u + a, w + h)
                if a > .4 and G.random() < .95 and pl.contains(t): quad_up(m, "Brown" if G.random() < .8 else "BrownB", [(x * ca - z * sa, x * sa + z * ca) for x, z in ring_of(t)], UP)
                u += a + G.choice((.06, .1, .3))
            w += h + G.choice((.06, .12))


# ---- planting ---------------------------------------------------------------------------------------------------
def obbp(x, z, w): return Polygon(obb(x, z, w, w))


def mass(key, p, h, y=0, step=.9, rough=.13, inset=.1, mid=None):
    """Clipped or loose shrub volume over a plan shape: bulging sides, uneven top."""
    for q in polys(p):
        if q.interiors:                                               # a hedge round a bed: cut the ring open
            c = Polygon(q.interiors[0]).centroid; x0, z0, x1, z1 = q.bounds
            for b in (box(x0, z0, x1, c.y), box(x0, c.y, x1, z1)): mass(key, q.intersection(b), h, y, step, rough, inset, mid)
            continue
        r = ring_of(q.simplify(.12)); r = ccw(list(LineString(r + r[:1]).segmentize(step).coords)[:-1])
        if not Polygon(r).is_valid or Polygon(r).area < .1: continue
        f = lambda: h * G.uniform(1 - rough, 1 + rough * .7); lo = [(x, y, z) for x, z in r]; top = [(x, y + f(), z) for x, z in _in(r, inset)]
        belly = [[(x, y + h * G.uniform(.45, .7), z) for x, z in _in(r, -G.uniform(.0, .06))]] if (step < 1.5 if mid is None else mid) else []       # far hedges do without the bulge
        m.surface(key, [lo, *belly, top], closed_u=True, flip=True)
        t = Polygon([(a[0], a[2]) for a in top]); m.poly(key, top, True) if t.is_valid else None


def _in(r, d):
    o = offset(r, -d); return [(x + G.uniform(-.05, .05), z + G.uniform(-.05, .05)) for x, z in o]


def ball(key, x, z, r, y=0, n=6):
    h = r * G.uniform(1.4, 1.75); a = G.random() * 6; rows = [[(x + cos(a + k * tau / n) * r * f * G.uniform(.88, 1.12), y + h * g * G.uniform(.95, 1.05), z + sin(a + k * tau / n) * r * f * G.uniform(.88, 1.12)) for k in range(n)] for f, g in ((.7, 0), (1, .45), (.62, .88))]
    m.surface(key, rows, closed_u=True, flip=True)
    for k in range(n): tri_up(m, key, rows[2][k], rows[2][(k + 1) % n], (x, y + h, z))


def tufts(key, pts, h=.42, spread=.34, blades=6):
    for x, z in pts:
        a0 = G.random() * 6
        for k in range(blades):
            a = a0 + k * tau / blades + G.uniform(-.3, .3); s = spread * G.uniform(.7, 1.2); c, d = cos(a), sin(a); w = .07
            b0, b1, t = (x + c * .05 - d * w, 0, z + d * .05 + c * w), (x + c * .05 + d * w, 0, z + d * .05 - c * w), (x + c * s, h * G.uniform(.6, 1.1), z + d * s); m.tri(key, b0, t, b1); m.tri(key, b0, b1, t) if k % 2 else None


def sprig(x, z):
    """Young shrub: thin stems that lean apart, each with an open leaf (video 0m52, 1m04)."""
    a0 = G.random() * 6; h = G.uniform(.7, 1.15)
    for k in range(4):
        a = a0 + k * tau / 4 + G.uniform(-.4, .4); c, d = cos(a), sin(a); t = h * G.uniform(.72, 1.08); w = G.uniform(.08, .12); r = G.uniform(.1, .24)
        f = lambda q, y, o=0: (x + c * q - d * o, y, z + d * q + c * o); lo, l_, r_, up = f(.03, .25), f(r * .6, t * .68, w), f(r * .6, t * .68, -w), f(r, t)
        for q in ((lo, l_, r_), (l_, up, r_)): m.tri(("Hedge", "Tuft")[k % 2], *q); m.tri(("Hedge", "Tuft")[k % 2], *q[::-1])


CLUMPS = []                                                           # placed last, clear of the tree boxes and lamps
def clumps(p, per=48, keys=("Hedge", "Hedge", "Silver")): CLUMPS.append((p, per, keys))


def lay_clumps(p, per, keys):
    """Loose shrub groups along the edges of a lawn, a few in the middle."""
    e = p.buffer(-1.1)
    for q in polys(e):
        L = q.exterior
        for i in range(min(14, max(2, round(p.area / per)))):
            c = L.interpolate(G.random() * L.length) if G.random() < .8 else q.representative_point(); a = G.uniform(.7, 1.5)
            if any(hypot(c.x - x, c.y - z) < a * 1.3 + r + .3 for x, z, r in OCC): continue
            mass(G.choice(keys), affinity.rotate(affinity.scale(c.buffer(a, 2), G.uniform(.7, 1.3), 1), G.random() * 90).intersection(p), G.uniform(.45, .95), step=2.2, rough=.25, inset=.3, mid=False)


def along(a, b, step, jitter=.12):
    n = max(1, int(hypot(b[0] - a[0], b[1] - a[1]) / step)); return [(a[0] + (b[0] - a[0]) * (i + .5) / n + G.uniform(-jitter, jitter), a[1] + (b[1] - a[1]) * (i + .5) / n + G.uniform(-jitter, jitter)) for i in range(n)]


def planter(x, z, yaw=0, s=1.5, h=.7, gravel=True, spots=False, l=None, key="Planter"):
    l = l or s; o, i = obb(x, z, s, l, yaw), obb(x, z, s - .18, l - .18, yaw); m.wall(key, o, .02, h); m.flat(key, o, h, True, [i]); m.wall(key, i, h - .1, h, inward=True); m.flat("Soil", i, h - .1); m.collider(o, 0, h)
    if gravel: m.flat("White", obb(x, z, s + .5, l + .5, yaw), .06, True, [o])
    if spots:
        for k in (0, 2): a, b = o[k][0] * .92 + x * .08, o[k][1] * .92 + z * .08; m.lathe("Lamp", a, b, [(.07, h), (.07, h + .16), (.01, h + .17)], 5)


def trough(x, z, l, w=1.1, yaw=0, h=.5):
    """Long charcoal trough with a clipped hedge."""
    planter(x, z, yaw, l, h, False, False, w, "Trough"); mass("Hedge", Polygon(obb(x, z, l - .4, w - .4, yaw)), .5, h - .1, step=1.2, mid=False); OCC.append((x, z, l / 2))


OCC = []                                                              # (x, z, radius) of everything that stands on the deck
SOLID = unary_union([holes.buffer(.4), own.buffer(1)])                # the pavilions join it before the furniture is set out


def spot(x, z, r, reach=3.6):
    """The nearest free place: outside buildings and openings, clear of what already stands there."""
    for d in np.arange(0, reach + .01, .4):
        for k in range(12 if d else 1):
            X, Z = x + cos(k * tau / 12) * d, z + sin(k * tau / 12) * d
            if all(hypot(X - a, Z - b) > r + q + .3 for a, b, q in OCC) and SOLID.distance(Point(X, Z)) > r * .6: OCC.append((X, Z, r)); return X, Z
    print("no room for something at", round(x, 1), round(z, 1))


PLANTED = []
def tree(kind, x, z, boxed=False, yaw=0, s=1.0, scale=None, spots=False, gravel=True):
    PLANTED.append((x, z)); OCC.append((x, z, 1.1 if boxed else .5)); k = scale or G.uniform(.9, 1.08)
    if boxed: planter(x, z, yaw, s=s if s > 1 else 1.5, spots=spots, gravel=gravel)
    m.tree(kind, x, .6 if boxed else 0, z, k)


# ---- lamps and furniture ----------------------------------------------------------------------------------------
def bar(M, key, x, z, w, l, y0, y1, yaw=0, top=True): M.prism(key, obb(x, z, w, l, yaw), y0, y1, top)


LAMPS = []
def lamp(x, z, yaw=0):
    LAMPS.append((x, z)); b = obb(x, z, .42, .42, yaw); m.loft("Lamp", [(0, b), (.13, obb(x, z, .26, .26, yaw))], top=False)
    bar(m, "Lamp", x, z, .22, .22, .1, 2.6, yaw); bar(m, "Lamp", x, z, .14, .14, 2.6, 4.25, yaw, False); m.prism("Lamp", obb(x, z, .2, .2, yaw), 4.2, 4.8); c, s = cos(radians(yaw)), sin(radians(yaw))
    e = Edge((x - c * .27, z - s * .27), (x + c * .27, z + s * .27))
    for i in range(4):                                                # a pair of small square floodlights per tier
        y = 2.74 + i * .33; m.rib("Lamp", e, .04, .5, y, y + .13, -.065, .065, "flrk")
        for t in (.06,): q = [e.at(t + a, y - .004, d) for a, d in ((0, -.05), (.42, -.05), (.42, .05), (0, .05))]; m.quad("Lit", *(q if _down(q) else q[::-1]))
def _down(T): n = np.cross(np.subtract(T[1], T[0]), np.subtract(T[2], T[0])); return n[1] < 0
def _side(M, key, a, b, c, d, o):
    n = np.cross(np.subtract(b, a), np.subtract(c, a)); M.quad(key, a, b, c, d) if np.dot(n, np.subtract(np.add(a, c) / 2, o)) > 0 else M.quad(key, d, c, b, a)


def lamps(x0, z0, x1, z1, step, yaw=None):
    n = max(1, round(hypot(x1 - x0, z1 - z0) / step)); a = degrees(atan2(z1 - z0, x1 - x0)) if yaw is None else yaw
    for i in range(n + 1): lamp(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n, a)


def bollard(x, z, yaw=0):
    OCC.append((x, z, .2))
    e = Edge(*[(x + cos(radians(yaw)) * s, z + sin(radians(yaw)) * s) for s in (-.16, .16)])
    for a in (0, .26): m.rib("Lamp", e, a, a + .06, .02, 1.15, -.085, .085, "flrtk")
    m.rib("Lamp", e, .06, .26, .02, .2, -.085, .085, "ftk"); m.rib("Lamp", e, .06, .26, 1.08, 1.15, -.085, .085, "ftkb"); q = [e.at(t, 1.07, d) for t, d in ((.08, -.05), (.24, -.05), (.24, .05), (.08, .05))]; m.quad("Lit", *(q if _down(q) else q[::-1]))


def bench(x, z, yaw=0, l=2, w=.8, back=False):
    bar(m, "Lamp", x, z, l - .3, w - .2, 0, .36, yaw, False); o = obb(x, z, l, w, yaw); m.wall("Timber", o, .36, .45); m.flat("Timber", o, .36, False); m.flat("Timber", o, .45)
    c, s = cos(radians(yaw)), sin(radians(yaw))
    if back: e = Edge((x - c * l / 2, z - s * l / 2), (x + c * l / 2, z + s * l / 2)); m.rib("Timber", e, 0, l, .72, .95, -.04, .04, "flrtkb"); [m.rib("Lamp", e, t - .03, t + .03, .45, .72, -.03, .03, "flrk") for t in (.4, l - .4)]
    for i in range(1, 4): t = -w / 2 + w * i / 4; line("Lamp", [(x - c * l / 2 - s * t, z - s * l / 2 + c * t), (x + c * l / 2 - s * t, z + s * l / 2 + c * t)], .015, .48)
    m.collider(o, 0, .45)


def bin_(x, z, yaw=0):
    e = nearest(edges(obb(x, z, .7, .5, yaw)), x - sin(radians(yaw)) * .25, z + cos(radians(yaw)) * .25); m.extrude("Lamp", e, .35, [(0, .03), (0, .82), (-.08, .98), (-.2, 1.05), (-.3, 1.05), (-.42, .98), (-.5, .82), (-.5, .03)], .7)
    for a in (.06, .37): m.panel("Metal", e, a, a + .27, .1, .74, .03)
    m.panel("Lamp", e, .08, .62, .8, .9, .03)


def totem(x, z, yaw=0):
    bar(m, "Lamp", x, z, .9, .36, .02, .1, yaw); r = obb(x, z, .8, .16, yaw); m.prism("Lamp", r, .1, 2.7); m.collider(r, 0, 2.7)
    for e in edges(r):
        if e.L > .5: m.panel("Screen", e, .07, .73, 1.02, 2.56, .03)


def finger(x, z):
    m.lathe("BurgB", x, z, [(.2, .02), (.2, .06), (.045, .08), (.045, 2.9), (.01, 2.92)], 6)
    for i, a in enumerate((20, 200, 110, 290, 65)):
        y = 2.75 - i * .19; c, s = cos(radians(a)), sin(radians(a)); e = Edge((x + c * .05, z + s * .05), (x + c * .85, z + s * .85))
        for q in (e, e.flip()):
            m.panel("BurgB", q, 0, .8, y - .07, y + .07, .02)
        t = e.at(.95, y, 0)
        for q in (1, -1): a_, b_ = e.at(.8, y - .07, .02 * q), e.at(.8, y + .07, .02 * q); m.tri("BurgB", *((a_, b_, t) if q > 0 else (b_, a_, t)))


def post(x, z, yaw=0): OCC.append((x, z, .1)); bar(m, "Lamp", x, z, .16, .16, 0, 1.1, yaw)


def assembly(x, z, yaw=0):
    """Green assembly-point sign."""
    r = obb(x, z, .46, .09, yaw); m.prism("Green", r, .06, 1.86); bar(m, "Lamp", x, z, .5, .3, 0, .06, yaw); m.collider(r, 0, 1.8)
    for e in edges(r):
        if e.L > .3: m.panel("White", e, .07, .39, 1.42, 1.76, .012); m.panel("White", e, .13, .33, 1.12, 1.32, .012); m.panel("Green", e, .15, .31, 1.48, 1.62, .024); m.panel("Green", e, .19, .27, 1.62, 1.71, .024); [m.panel("White", e, .1 + k * .12, .15 + k * .12, .2, .95, .012) for k in range(3)]


def hydrant(x, z): m.lathe("Red", x, z, [(.16, .02), (.16, .1), (.11, .12), (.11, .8), (.15, .84), (.15, .92), (.01, 1.1)], 6); bar(m, "Red", x, z, .42, .13, .6, .74)


def parasol(x, z, key="SlabC", s=3.6):
    bar(m, "Metal", x, z, .9, .9, .02, .1); m.lathe("Metal", x, z, [(.035, .1), (.035, 3.1)], 5); r = obb(x, z, s, s, 45 if x < -290 else 0); t = (x, 3.3, z); r = ccw(r)
    for a, b in zip(r, r[1:] + r[:1]): A, C = (a[0], 2.65, a[1]), (b[0], 2.65, b[1]); tri_up(m, key, A, C, t); n = [t, A, C]; m.tri(key, *(n if _down(n) else (t, C, A))); m.quad(key, (a[0], 2.42, a[1]), (a[0], 2.65, a[1]), (b[0], 2.65, b[1]), (b[0], 2.42, b[1])); m.quad(key, (b[0], 2.42, b[1]), (b[0], 2.65, b[1]), (a[0], 2.65, a[1]), (a[0], 2.42, a[1]))


def table(x, z, y=0, chairs=4):
    if y == 0: OCC.append((x, z, .95))
    m.lathe("White", x, z, [(.05, y), (.04, y + .7), (.38, y + .7), (.38, y + .74), (.01, y + .745)], 8); a = G.random() * 6
    for k in range(chairs):
        t = a + k * tau / chairs; cx, cz = x + cos(t) * .72, z + sin(t) * .72; o = obb(cx, cz, .42, .42, degrees(t)); m.flat("Metal", o, y + .45); e = nearest(edges(o), cx + cos(t), cz + sin(t)); m.panel("Metal", e, 0, .42, y + .42, y + .85); m.panel("Metal", e.flip(), 0, .42, y + .42, y + .85); m.wall("Metal", obb(cx, cz, .3, .3, degrees(t)), y, y + .45)


# ---- skylights --------------------------------------------------------------------------------------------------
def along_side(L, f):
    s = LineString(L); p = s.interpolate(f, normalized=True); return (p.x, p.y)


def kerb(ring, h=.45, w=.45, up=.15, step=1.65):
    """White panel kerb with black joints, a shadow gap at the foot and a sloping top."""
    m.wall("Lamp", offset(ring, -.05), 0, .07); m.moulding("White", ring, [(-.05, .07), (0, .07), (0, h), (-w, h + up), (-w, .1)])
    for e in edges(ring):
        for t in bays(e.L, step)[:-1]:
            t = max(t, .06); m.panel("Lamp", e, t - .015, t + .015, .07, h, .03); q = [e.at(t - .015, h + UP, 0), e.at(t + .015, h + UP, 0), e.at(t + .015, h + up + UP, -w), e.at(t - .015, h + up + UP, -w)]; tri_up(m, "Lamp", *q[:3]); tri_up(m, "Lamp", q[0], q[2], q[3])


def louvre(e, t0, t1, y0, y1, d=0, key="White", back="Lamp", step=.135):
    """White blades in a frame."""
    m.panel(back, e, t0, t1, y0, y1, d - .06)
    for t in bays(t1 - t0, 1.7): m.fin(key, e, t0 + t, .08, y0, y1, d - .06, d + .02)
    for y in bays(y1 - y0, step)[:-1]: y += y0; a, b = [e.at(t, y + step * .56, d - .03) for t in (t0, t1)], [e.at(t, y + step * .08, d + .01) for t in (t0, t1)]; m.quad(key, b[0], a[0], a[1], b[1])


def vent_box(ring, h=.94, lou=()):
    """Flat-topped white box beside a skylight, tiled top, louvres on the given sides."""
    m.wall("Lamp", offset(ring, -.05), 0, .07); m.wall("White", ring, .07, h); m.flat("White", ring, h); m.collider(ring, 0, h)
    p = Polygon(ring); x0, z0, x1, z1 = p.bounds
    for i in range(1, max(2, round((x1 - x0) / 1.5))): x = x0 + (x1 - x0) * i / max(2, round((x1 - x0) / 1.5)); q = p.intersection(LineString([(x, z0), (x, z1)])); line("Lamp", list(q.coords), .02, h + UP) if q.length > .4 else None
    for i in range(1, max(2, round((z1 - z0) / 1.5))): z = z0 + (z1 - z0) * i / max(2, round((z1 - z0) / 1.5)); q = p.intersection(LineString([(x0, z), (x1, z)])); line("Lamp", list(q.coords), .02, h + UP) if q.length > .4 else None
    for e in edges(ring):
        if e.L > 1.2 and (not lou or any(hypot(e.at(e.L / 2, 0)[0] - x, e.at(e.L / 2, 0)[2] - z) < 1.2 for x, z in lou)): louvre(e, .25, e.L - .25, .2, h - .14, .07)


def skylight(A, Bs, nu, nv, crown, depth, ends):
    ring = skyring(A, Bs); hi = isinstance(ends, tuple); h, w = (.95, .5) if hi else (.45, .45)
    if hi:                                                            # upright louvred wall with a flat cap
        x0, x1, z0, z1 = Polygon(ring).bounds[0], Polygon(ring).bounds[2], Polygon(ring).bounds[1], Polygon(ring).bounds[3]; a, b, c, d = ends; inner = [(x0 + a, z0 + c), (x1 - b, z0 + c), (x1 - b, z1 - d), (x0 + a, z1 - d)]
        m.wall("Lamp", offset(ring, -.05), 0, .07); m.wall("White", ring, .07, h); m.flat("White", offset(ring, .04), h, True, [inner]); m.wall("White", offset(ring, .04), h - .18, h); m.flat("White", offset(ring, .04), h - .18, False, [ring])
        for e in edges(ring):
            q = nearest(edges(inner), *e.plan(e.L / 2)); g = abs((q.p[0] - e.p[0]) * e.n[0] + (q.p[1] - e.p[1]) * e.n[1])
            for t in bays(e.L, 1.65)[1:-1]:
                line("Lamp", [e.plan(t, .04), e.plan(t, -g)], .025, h + .03) if inner[0][0] < e.plan(t)[0] < inner[1][0] or abs(e.n[0]) > .5 else None; m.panel("Lamp", e, t - .012, t + .012, h - .18, h, .07)
    else: kerb(ring, h, w); inner = offset(ring, -w)
    if area(ring) <= 0: inner = inner[::-1]
    a, b = inner[:len(A)], inner[len(A):][::-1]; y0 = h - .06 if hi else h + .14
    if hi:
        for e in edges(ring): louvre(e, .3, e.L - .3, .26, h - .2, .07)
    m.wall("White", ccw(inner), -1.6, y0, inward=True); m.wall("SlabC", ccw(inner), -depth, -1.6, inward=True); m.flat("SlabC", ccw(inner), -depth)
    if depth > 3:                                                     # curved ceiling lights of the mall seen through the glass
        c = Polygon(inner).centroid; sx = affinity.scale(Polygon(inner), .62, .5); s2 = affinity.scale(Polygon(inner), .8, .72)
        for s in (sx.buffer(1.2).simplify(.2), s2.simplify(.2)): line("Lit", ring_of(s) + ring_of(s)[:1], .12, -depth + .06)
    rows = []
    for j in range(nv + 1):
        g = j / nv; us = [0.0] + [(i + (.5 if j % 2 else 0)) / nu for i in range(0 if j % 2 else 1, nu)] + [1.0]; row = []
        for u in us:
            p, q = along_side(a, u), along_side(b, u); k = (1 - (2 * g - 1) ** 2) ** .75 * (1 - abs(2 * u - 1) ** 5); row.append((u, (p[0] + (q[0] - p[0]) * g, y0 + crown * k, p[1] + (q[1] - p[1]) * g)))
        rows.append(row)
    seen = set()
    def edge(p, q):
        k = tuple(sorted((tuple(round(t, 2) for t in p), tuple(round(t, 2) for t in q))))
        if k in seen or hypot(p[0] - q[0], p[2] - q[2]) < .05: return
        seen.add(k); u = _unit((p[0], p[2]), (q[0], q[2])); n = (-u[1] * .035, u[0] * .035); A_ = [(p[0] + n[0], p[1] + .05, p[2] + n[1]), (q[0] + n[0], q[1] + .05, q[2] + n[1]), (q[0] - n[0], q[1] + .05, q[2] - n[1]), (p[0] - n[0], p[1] + .05, p[2] - n[1])]; tri_up(m, "Lamp", *A_[:3]); tri_up(m, "Lamp", A_[0], A_[2], A_[3])
    for r0, r1 in zip(rows, rows[1:]):
        i = k = 0
        while i < len(r0) - 1 or k < len(r1) - 1:
            if k == len(r1) - 1 or (i < len(r0) - 1 and r0[i + 1][0] <= r1[k + 1][0]): t = (r0[i][1], r0[i + 1][1], r1[k][1]); i += 1
            else: t = (r0[i][1], r1[k + 1][1], r1[k][1]); k += 1
            tri_up(m, "Sky", *t); edge(t[0], t[1]); edge(t[1], t[2]); edge(t[2], t[0])
    m.collider(ring, 0, h + .1); m.collider(inner, h, y0 + crown * .6)
    x0, x1 = ring[0][0], ring[len(A) - 1][0]; z0, z1 = sorted((ring[0][1], ring[-1][1]))
    ends = "" if hi else ends
    if "a" in ends: vent_box(rect(x0 - 1.5, x0 - .02, z0, z1), lou=[(x0 - 1.5, (z0 + z1) / 2), (x0 - .75, z0), (x0 - .75, z1)])
    if "b" in ends: vent_box(rect(x1 + .02, x1 + 1.5, z0, z1), lou=[(x1 + 1.5, (z0 + z1) / 2), (x1 + .75, z0), (x1 + .75, z1)])


def rail(ring, key="White", h=.42, top=1.2, closed=True):
    """White upstand with frameless glass."""
    m.moulding(key, ring, [(0, 0), (0, h), (-.3, h + .05), (-.3, -.3)])
    for e in edges(offset(ring, -.14)):
        for q in (e, e.flip()): m.panel("Rail", q, 0, e.L, h, top, .012)
        m.rib("Metal", e, 0, e.L, top, top + .04, -.03, .03, "ftkb")
        for t in bays(e.L, 1.6)[1:-1]: m.fin("Lamp", e, t, .02, h, top, -.03, .03)
    for e in edges(ring): m.collider([e.plan(0), e.plan(e.L), e.plan(e.L, -.3), e.plan(0, -.3)], -.3, 3.6)           # higher than a jump: there is no way back up


for a in SKY: skylight(*a)
vent_box(rect(319.6, 325.4, -34.3, -32.42), .72, lou=[(319.6, -33.4), (325.4, -33.4)])
for s in (1, -1):
    f = (lambda r: r) if s > 0 else mirror
    vent_box(f(X1), lou=f([(-28.6, 9.2)])); vent_box(f(X4), lou=f([(31, 9.5)]))
vent_box(WR(-244.7, -243.55, -316.4, -296).exterior.coords[:-1], 1.15, lou=[W(-244.7, -306.2)])
for q in (-312, -303.5): vent_box(ring_of(WR(-245.6, -244.75, q, q + 1.5)), .62, lou=[(0, 0)])
# sunken cafe court between the two west skylights
rail(SUNK); si = offset(SUNK, -.3); m.wall("White", si, -1.5, -.2, inward=True); m.wall("SlabC", si, -5.4, -1.5, inward=True); m.flat("SlabA", si, -5.4); m.collider(si, -5.8, -5.4)
for e in edges(si):
    e = e.flip()
    if e.L > 14: [m.panel("Lamp", e, t + .5, t + 3.1, -5.35, -2, .05) for t in bays(e.L, 3.6)[:-1]]
c0 = (-363.4, 24.6); m.prism("Blue", obb(*c0, 4.5, 4.5, 20), -2.4, -2.2, True, True)
for x, z in obb(*c0, 3.8, 3.8, 20): bar(m, "Metal", x, z, .1, .1, -5.4, -2.4, 20)
sp = prep(Polygon(si).buffer(-1.1))
for i in range(40):
    x, z = G.uniform(-371, -355), G.uniform(14, 45)
    if sp.contains(Point(x, z)) and all(hypot(x - a, z - b) > 2.3 for a, b in PLANTED + [(-1e3, 0)]): PLANTED.append((x, z)); table(x, z, -5.4, 3)
# courts open to the two streets that pass under the plaza
for c in COURTS:
    r = ring_of(c); r = ccw(r); x0, z0, x1, z1 = c.bounds; rail(r); i = offset(r, -.3); m.wall("White", i, -1.6, -.2, inward=True); m.flat("Sett", i, -6.85); m.collider(i, -7.2, -6.85); xs = 204.5 if x0 > 0 else -160.6
    for e in edges(i):
        e = e.flip()
        if abs(e.u[0]) > .5: m.panel("Lamp", e, 1.2, e.L - 1.2, -6.85, -1.6); m.panel("Planter", e, 0, 1.2, -6.85, -1.6, .06); m.panel("Planter", e, e.L - 1.2, e.L, -6.85, -1.6, .06); m.fin("Planter", e, e.L / 2, .9, -6.85, -1.6, 0, .4)
        else:
            m.panel("Planter", e, 0, e.L, -6.85, -1.6)
            for t in bays(e.L, 5): m.fin("White", e, t, .5, -6.85, -1.6, 0, .25)
    for q in bays(z1 - z0 - 2, 6)[:-1]: line("White", [(xs, z0 + 1 + q), (xs, z0 + 4 + q)], .15, -6.8)
    for s in (-1, 1): line("SlabB", [(xs + s * 7.2, z0 + .5), (xs + s * 7.2, z1 - .5)], 2.6, -6.72)
for p, d in ESC:                                                      # escalator pairs down to the covered mall level
    r = ccw(ring_of(p)); E = edges(r);
    m.wall("White", r, -5.2, 0, inward=True); m.flat("SlabC", r, -5.2); L = max(E, key=lambda e: e.L); top = min((e for e in E if e.L < 5), key=lambda e: (e.p[0] + e.q[0]) * (d or 1))
    for e in E:
        if e is not top:
            for q in (e, e.flip()): m.panel("Rail", q, .05, q.L - .05, 0, 1.05, .012)
            m.rib("Metal", e, 0, e.L, 1.05, 1.1, -.03, .03, "ftkb"); m.collider([e.plan(0, .05), e.plan(e.L, .05), e.plan(e.L, -.05), e.plan(0, -.05)], 0, 1.1)
    m.collider([top.plan(0, .1), top.plan(top.L, .1), top.plan(top.L, -.1), top.plan(0, -.1)], 0, 1.1); m.collider(r, -.6, 0)      # the mall below is not built: closed to players
    n = (-top.n[0], -top.n[1]); run = L.L - 1
    for s in (-1, 1):
        c = top.at(top.L / 2 + s * .95, 0); g = lambda t, w, y: (c[0] + n[0] * t + top.u[0] * w, y, c[2] + n[1] * t + top.u[1] * w)
        for i in range(12): t0, t1 = run * i / 12, run * (i + 1) / 12; y = -5.2 * i / 12; q = [g(t0, -.55, y), g(t1, -.55, y), g(t1, .55, y), g(t0, .55, y)]; tri_up(m, "Lamp", *q[:3]); tri_up(m, "Lamp", q[0], q[2], q[3])
        for w in (-.68, .68): m.beam("Metal", g(0, w, .45), g(run, w, -4.75), .2, 1.0, False); m.beam("Lamp", g(0, w, 1.0), g(run, w, -4.2), .1, .08, False)
# still water and the fountain
for p, w in POOLS:
    r = ccw(ring_of(p)); i = offset(r, -w); m.flat("Edge", r, 0, True, [i]); m.wall("Edge", i, -.22, 0, inward=True); m.flat("Water", i, -.1); m.collider(r, -.4, -.02)
def jets(f, n, L, w):
    """Two rows of arching jets that cross over the water; f(along, across) gives the plan point."""
    for i in range(n):
        for s in (-1, 1):
            u = -L / 2 + i * L / (n - 1); pts = [(*f(u, s * (w - w * .8 * t)), -.08 + 1.9 * t * (1 - t) * 1.25) for t in (0, .28, .55, .8, 1)]; m.tube("White", [(x, y, z) for x, z, y in pts], [.025, .035, .05, .06, .07], 3, False); x, z = f(u, s * (w + .05)); m.lathe("Lit", x, z, [(.06, -.1), (.01, .03)], 4)
jets(F, 9, 10, 1.45); jets(lambda a, b: ((POOL_E[0] + POOL_E[1]) / 2 + b, (POOL_E[2] + POOL_E[3]) / 2 + a), 7, 10.6, 1.7)

# ---- ground: the spine ------------------------------------------------------------------------------------------
STREETS = []
def lane(g, ang, dens): q = take(g); [emit(m, "Sett", p, 0) for p in polys(q)]; [SHOW.append(("Sett", p)) for p in polys(q)]; STREETS.append((q, ang, dens))


def bed(x0, x1, trees_=(), silver=True, hedge="Hedge", grass=True):
    """Planted strip of the shopping street: red stone edge, grass, silver hedge, dark hedge, magnolias."""
    burg(R(x0, x1, -3.05, -2.35), 0, (0, -3.05)); burg(R(x0, x1, 3.35, 4.05), 0, (0, 3.35)); lay("Hedge" if not grass else "Grass", R(x0, x1, -2.35, 3.35)); L = x1 - x0
    if L < 2: return
    for s in (-1, 1):
        z = AX + s * 2.45
        for a, b in ((x0 + .3, x1 - .3),): tufts("Tuft", along((a, z), (b, z), 1.3), .36, .32, 6)
        if silver: mass("Silver", R(x0 + .35, x1 - .35, AX + s * 1.25, AX + s * 2.05), .82, step=1.9, mid=False)
    mass(hedge, R(x0 + .5, x1 - .5, AX - .85, AX + .85), 1.0, step=2, mid=True)
    for x in trees_: tree("Magnolia", x, AX)


MEDIAN = [(x0 - 1.5 * ("a" in e), x1 + 1.5 * ("b" in e)) for (x0, _), (x1, _), e in [(a[0], a[1], e) for a, b, *_, e in SKY if a[0][1] == -2.6]] + [(-244.9, -235.2), (-126.2, -114.4), (124.6, 135.4), (163, 178.2), (-276.7, -274.1), (-199.9, -197.7), (146.5, 150.7), (115.1, 123.3)]


def gap(x0, x1):
    """Between the beds: setts right up to the skylight kerbs, kiosks and vents, pale slabs only in the cross passages."""
    g = R(x0, x1, -3.05, 4.05); s = unary_union([R(a - .02, b + .02, -3.05, 4.05) for a, b in MEDIAN]).intersection(g); lane(s, 0, .3); stone(g.difference(s), 90, (x0, 0))


SPINE = [(-284.6, -276.6, (-282.2, -279)), (-257.4, -254.2, (-255.8,)), (-231, -226, (-228.6,)), (-217.6, -210.2, (-215.5, -212)), (-196.6, -183.4, (-195, -191.8, -188.6, -185.6)), (-180.4, -169, (-178.4, -175.2, -172)), (-156.4, -149.7, (-154.6, -151.6)), (-140.9, -126.4, (-138.6, -132.8, -128.4)), (-104.2, -97, (-102.6, -98.9)),
         (81, 92.6, (84.4, 89)), (97.4, 103, (100.4,)), (151.6, 161.6, (154, 158.4)), (184.6, 205.6, (187.3, 190.3, 193.3, 196.4, 199.4, 202.6)), (221.4, 226, ())]
for a in SPINE: bed(*a)
gap(-300.5, -284.6); gap(-276.6, -226) ; gap(-226, -181); gap(-181, -94); stripes(R(93.3, 96.7, -3.05, 4.05)); burg(R(92.6, 97.4, -3.05, 4.05), 90, (92.6, 0)); gap(103, 162); gap(162, 184.6); gap(205.6, 227.4)


def bands(x0, x1, outer=True):
    """Cross-section of the garden walk: median, dark edging, three-course limestone path, red stone."""
    for s in (-1, 1):
        for a, b, k in ((.75, .95, "Edge"), (.95, 2.95, "S"), (2.95, 3.6, "B" if outer else "S")):
            z0, z1 = sorted((AX + s * a, AX + s * b)); g = R(x0, x1, z0, z1)
            if k == "Edge": lay("Edge", g)
            elif k == "S": slabs(g, 0, (.65, .7, .65), 1.6, STONE, (0, z0), joint=.016)
            else: burg(g, 0, (0, z0), .65)
        if outer: line("Lamp", [(x0, AX + s * 2.97), (x1, AX + s * 2.97)], .025)
    burg(R(x0, x1, AX - .75, AX + .75), 0, (0, AX - .75), .75)


ALLEYS = [(-26.9, -22.2), (-10.6, -5.8), (22, 27.8)]
m.prism("White", rect(-94.6, -93.4, -3.6, 4.6), 0, .5); m.collider(rect(-94.6, -93.4, -3.6, 4.6), 0, .5)
xs = [-93.4, -76.6]; bands(*xs, outer=False); last = -76.6
for a, b in ALLEYS + [(77, 77)]: bands(last, a); bands(a, b, False) if b > a else None; last = b
stripes(R(77.7, 80.3, -3.05, 4.05)); burg(R(77, 81, -3.05, 4.05), 90, (77, 0)); bands(227.4, 279.4)
for s in (-1, 1):                                                     # beds between the walk and the skylights, and round their curved ends
    q = (lambda r: r) if s > 0 else mirror
    for r in ([(-76.6, 4.1), (-26.9, 4.1), (-29.4, 14.7), (-76.6, 14.7)], [(27.8, 4.1), (77, 4.1), (77, 14.7), (33.2, 14.7)], [(-22.2, 4.1), (-10.6, 4.1), (-10.6, 5), (-22.2, 5)], [(-5.8, 4.1), (22, 4.1), (22, 4.6), (-5.8, 4.9)]):
        p = Polygon(q(r)); lay("Hedge", p)
    for x0, x1 in ((-68.8, -27.6), (28.8, 69), (-21.8, -11), (-5.2, 21.4)):
        z = AX + s * 4.05; mass("Hedge", R(x0, x1, z - .3, z + .3), .42, step=1.6, rough=.3, inset=.1, mid=False)
        for x, zz in along((x0, z + s * .25), (x1, z + s * .25), 2.15, .15): sprig(x, zz)
    for sx in (-1, 1):                                                # end beds: low clipped edge, pale boxes with magnolias, strappy tufts (drone-34, drone-35)
        mass("Hedge", R(sx * 75.75, sx * 76.35, *sorted(q([(0, 4.5), (0, 14.2)])[k][1] for k in (0, 1))), .42, step=1.5); mass("Silver", LineString(q([(sx * 64, 13.95), (sx * 74.8, 13.95)])).buffer(.4, cap_style=2), .6, step=1.6, mid=False)
        for z in (6.2, 9, 11.8): tree("Magnolia", *q([(sx * 73.4, z)])[0], True, 0, 1.44, .74)
        tufts("Silver", [q([(sx * (70.6 + G.random() * 4.6), z + G.uniform(-.35, .35))])[0] for z in (4.8, 5, 7.6, 7.6, 10.4, 10.4, 13.1, 13.1) for _ in range(2)], .75, .5, 6)
    for i in range(25):
        x = -68 + i * 5.7
        if x > 69: break
        if not any(a - .4 < x < b + .4 for a, b in ALLEYS): bollard(x, AX + s * 3.85, 90)
    line("Metal", [(-26, AX + s * 1.2), (-26, AX + s * 2.8)], .03)
XS = [-74.2 + i * 4.5 for i in range(11)] + [-19.8, -13.2] + [-3 + i * 4.3 for i in range(6)] + [29.6 + i * 4.2 for i in range(12)]
for i, x in enumerate(XS):
    tree("Magnolia", x, AX, True, 0, 1.44, spots=True)
    if i + 1 < len(XS) and XS[i + 1] - x < 5:
        for o in (.36, .64): c = x + (XS[i + 1] - x) * o; mass("Hedge", R(c - .56, c + .56, AX - .5, AX + .5), .55, step=.8, rough=.07, inset=.07, mid=False)
for i, x in enumerate((236, 240.3, 244.6, 248.9, 253.2)):
    tree("Magnolia", x, AX, True, 0, 1.44, .95)
    if i: mass("Hedge", R(x - 3.3, x - 1, AX - .5, AX + .5), .75, step=.9)
for x in (-25.6, -24.9, -9, -8.3): line("Metal", [(x, AX - 3.4), (x, AX + 3.4)], .05)

for z0, z1 in ((-56, -12.4), (13.4, 57)): stripes(R(85.4, 100.9, z0, z1))                       # both sides of the cross street
planter(93.4, -33, 0, 8.4, .5, False, False, 2.3, "Trough"); mass("Hedge", R(89.6, 97.2, -33.8, -32.2), .42, .4, step=1.2, rough=.25)
for x in (91.2, 95.7): m.tree("BareRed", x, .4, -33, 1.05); OCC.append((x, -33, 1.6))
# streets of the middle, plan lines
SW = [R(-300, -190, 4.05, 11.2), R(-300, -190, -13.6, -3.05), R(-190, -136.4, 4.05, 9.2), R(-190, -135, -11.6, -3.05), R(-136.4, -86.6, 4.05, 9.4), R(-135, -86.6, -10.6, -3.05), R(-86.6, -76.6, -40.5, 40.5), R(75.6, 85, -40.5, 40.5), R(-76.6, 77, 35.4, 40.5), R(-76.6, 77, -40.5, -34.4), R(77, 235, 4.05, 9.8), R(77, 235, -9.8, -3.05), R(-26, -10, 34, 41)]
lane(unary_union([SW[0], SW[2], SW[4]]), 0, .55); lane(unary_union([SW[10]]), 0, .5); lane(unary_union([SW[1], SW[3], SW[5], SW[11]]), 0, .22); lane(unary_union([SW[6], SW[7], SW[8], SW[9]]), 0, .12)

# ---- ground: the west court (satellite positions) ---------------------------------------------------------------
island = P((-403, 27), (-413.4, 37.4), (-402, 47.6), (-397.4, 52), (-384.5, 64.9), (-374.6, 74.3), (-304, 5), (-304, -19.5), (-330.3, -45.8)); west = P((-430.5, 45), (-416.5, 45.6), (-405.5, 56), (-382.5, 79), (-403, 99.5), (-407, 109), (-407.5, 119), (-380, 125), (-340, 70), (-299.8, 30), (-299.8, -20), (-318, -44), (-342, -60), (-372, -44), (-430.5, 20))
checker(P((-342.6, -51.5), (-332.6, -43), (-303.5, -72), (-307, -88)).difference(island), 45, 1.5); lane(west.difference(island), -45, .34)
g_ = FR(-7, 7.1, -7.3, 7.3)
lay("Hedge", unary_union([FR(-6.3, 6.3, s * 2.35, s * 5.6) for s in (-1, 1)]))
for s in (-1, 1):
    mass("Silver", FR(-6, 6, s * 3.9, s * 5.2), .98, step=1.1)
    for t in along(F(-6, s * 3.1), F(6, s * 3.1), .75, .2): ball("Gold", *t, .3, 0, 5)
    burg(FR(-7, 9.4, s * 5.6, s * 6.25), 135, F(0, s * 5.6), .65); slabs(FR(-19, 9.4, s * 6.25, s * 8.05), 135, (.6, .6, .6), 1.2, STONE, F(0, s * 6.25), joint=.016); burg(FR(-19, 9.4, s * 8.05, s * 8.7), 135, F(0, s * 8.05), .65)
burg(FR(6.3, 7, -5.6, 5.6), 45, F(6.3, 0)); burg(FR(-7, -6.3, -5.6, 5.6), 45, F(-7, 0))
slabs(WR(-249.2, -246.3, -320, -233.5), -45, (.62, .35, .65, .62, .66), 1.3, STONE, W(-249.2, 0), joint=.016); burg(WR(-246.3, -245.85, -317, -243.5), -45, W(-246.3, 0), .45)
slabs(unary_union([WR(-251.1, -249.2, -320, -305.6), WR(-251.7, -249.2, -305.6, -262.5)]), 45, (.29,), 1.3, ("Wood", "WoodB", "WoodB"), W(-251.7, 0)); [lay("Hedge", WR(-245.85, -244.75, a, b)) for a, b in ((-316.5, -285.6), (-279.8, -265.2), (-259.2, -243.8))]; lay("Grass", WR(-263.5, -255.2, -317.5, -305.4))
for q0, q1, k in ((-316, -294, 0), (-279.3, -265.7, 1), (-258.8, -245, 0)):
    if k: mass("Hedge", WR(-245.75, -244.95, q0, q1), .85, step=.7, rough=.2)
    else: tufts("Tuft", along(W(-245.5, q0), W(-245.5, q1), .5, .1) + along(W(-245.05, q0), W(-245.05, q1), .58, .1), .5, .4, 7)
for q in (-315, -309, -303, -297, -291, -286, -279.4, -272.5, -265.6, -258.8, -252.5, -247.5): bollard(*W(-245.6 if q < -256 else -246.05, q), 45)
for a, b in (((-373.6, 29.4), (-368.3, 47.6)), ((-359.2, 13.3), (-354.2, 32))):
    line("Lamp", [a, b], .02)
burg(unary_union([LineString([(-373.9, 27.9), (-368, 48.2)]).buffer(.45, cap_style=2), LineString([(-372.2, 26.3), (-366.9, 46.6)]).buffer(.3, cap_style=2), LineString([(-359.3, 12.7), (-354, 32.6)]).buffer(.35, cap_style=2), LineString([(-357.6, 11), (-353.6, 31.3)]).buffer(.35, cap_style=2)]).difference(holes), 105, (0, 0), .9)
WB = [P((-383, 67), (-376.5, 61.6), (-370.5, 69), (-374.8, 73.6)), P((-363.4, 6), (-358, 1.6), (-356.8, 4.4), (-361.8, 9.6)), P((-342.8, .6), (-335.6, 10.6), (-340, 15.6)), P((-333.4, 27.4), (-326.5, 21), (-325.6, 23.4), (-331, 30.4))]
for p in WB: lay("Grass", p); mass("Hedge", p.buffer(-.5).difference(p.buffer(-1.5)), .85, step=1.2)
slabs(FR(-19, 12.6, -17, 17).intersection(island), -45, (.7, 1, .7), 2.4, STONE, joint=.016); stone(island, -45)
for x, z in ((-346, -23.6), (-337.5, -28), (-333, -23.5), (-326.5, -15), (-323.5, -12), (-320.5, -9.3), (-321.5, 2.5), (-318.5, 5.8), (-315.2, 9)):
    if not FR(-7, 7, -6, 6).buffer(1).contains(Point(x, z)) : tree("Olive", x, z, True, 45, 1.75, G.uniform(1.1, 1.3))
for q in (-3.6, 0, 3.6): tree("Olive", *F(9.2, q), True, 45, 1.75, G.uniform(1.15, 1.3))
for x, z, a in ((-314.5, 1.5, 45), (-317, -1.2, 45), (-311, -3.4, -45), (-326.5, 8.5, -45)): bench(x, z, a, back=z == 1.5)

# west plaza beyond the cross street
REC = Polygon([(-478, -92), (-425, -150), (-392, -128), (-447, -66)])


def traced(k, x0, x1, z0, z1, dx=0, dz=0, tol=.9):
    out = []
    for h in TR["surfaces"][k]:
        p = Polygon(h[0], h[1:]).buffer(0); c = p.representative_point()
        if x0 < c.x < x1 and z0 < c.y < z1: d = 8.6 if REC.contains(c) and k in ("lawn", "wood") else 0; out += polys(affinity.translate(p.simplify(tol).buffer(0), dx + d, dz - d))
    return out


# the 45 degree square: L-shaped lawns inside two corners, a dark slab in the middle, eight trees in the setts (satellite, 22.8 x 24.5 m)
SQ = WR(-244.4, -221.7, -381.2, -356.6)
for g in (WR(-236, -221.7, -360.9, -356.6).union(WR(-226.1, -221.7, -369, -356.6)), WR(-244.4, -230.2, -381.2, -376.9).union(WR(-244.4, -239.4, -381.2, -368.6))):
    lay("Grass", g)
    for e in edges(ring_of(polys(g)[0])): tufts("Tuft", [e.plan(t, -.25) for t in np.arange(.4, e.L - .3, 1.1)], .3, .25, 4)
lay("Edge", WR(-234.6, -230, -372.4, -364.9)); lay("SlabC", WR(-239.4, -226.1, -364.5, -364.05)); checker(SQ, 45, 1.05)
for x, z in ((-420.6, 86.9), (-414.6, 93.6), (-437, 93.2), (-435.6, 102)): tree("Slim", x, z, scale=.95)
for x, z in ((-426.5, 86.4), (-424.4, 88.8), (-418.2, 95), (-420.2, 97.2), (-430.6, 94.6), (-432.8, 97), (-426.7, 103.7), (-424.4, 106)): tree("Clipped", x, z, scale=.8)
for x, z, a, l in ((-442, 84, -45, 2.2), (-443.6, 85.8, -45, .9), (-447.5, 89.8, -45, 2.2), (-449, 93.4, 45, 2.2), (-447.5, 94.9, 45, .9), (-417.5, 110, -45, 2.1), (-420.5, 113, -45, 2.1), (-424.6, 117, -45, 2.1), (-423, 115.4, -45, .9), (-427.7, 116.4, 45, .9), (-429.9, 114.2, 45, .9), (-434.2, 83.7, -45, 2.6)): bench(x, z, a, l); OCC.append((x, z, l / 2))
BED = WR(-265, -248.6, -367.4, -355.4); lay("Grass", BED); clumps(BED, 34)
g = WR(-245.3, -230.4, -353.7, -351.2); lay("Grass", g); mass("Hedge", WR(-244.9, -230.8, -352.5, -351.5), .6, step=1.3)
g = P((-406, 98.8), (-402, 103), (-405, 110.6), (-407.6, 113.4), (-414, 106.9)); lay("Soil", g); [mass(k, WR(*q).intersection(g.buffer(-.3)), .5, step=1.5, mid=False) for k, q in (("Silver", (-219.4, -217.2, -368.2, -358)), ("Hedge", (-216.6, -214, -368.2, -358)), ("Silver", (-213.4, -210, -368.2, -358)))]; tree("Slim", -411.6, 104, scale=.95)
walk = WR(-250, -240.6, -352.5, -321)
lay("Soil", WR(-245.1, -242.3, -350.6, -324.6))
for p in [q for a in traced("lawn", -460, -400, 47, 118, 2.5, -.5, 1.4) for q in polys(a.difference(walk))]:
    if p.intersects(unary_union([SQ.buffer(4), BED, WR(-245.3, -214, -372, -351)])): continue
    lay("Grass", p); clumps(p, 38) if p.area > 25 else mass("Hedge", p.buffer(-.2), .6)
slabs(P((-456, 47), (-430.5, 45), (-416.5, 45.6), (-382.5, 79), (-403, 99.5), (-407, 109), (-407.5, 125), (-440, 125), (-460, 92), (-440, 78)), -45, (.9, 1.5, .9), 4, STONE)
for i in range(8): tree("Clipped", *W(-243.5, -326.6 - i * 3), True, 45, 1.45, 1.05); bollard(*W(-245.3, -328 - i * 3), 45) if i % 2 else None
for q in np.arange(-349, -325.4, 1.5): ball("Hedge", *W(-244.8, q), .36, 0, 6)
mass("Hedge", WR(-249.3, -248.6, -350.6, -337.6), .9, step=1.2)
for a, b in ((-350.6, -349), (-349, -347.4), (-347.4, -345.8), (-345.8, -344.2)):
    e = Edge(W(-246.4, a), W(-246.4, b)); [m.panel("Rail", q, .05, q.L - .05, .1, 1.7, .012) for q in (e, e.flip())]; [m.rib("Lamp", e, .02, e.L - .02, y, y + .05, -.03, .03, "ftkb") for y in (.08, 1, 1.68)]; m.rib("Lamp", e, 0, .06, 0, 1.72, -.03, .03, "flrk")
for x, z in ((-415.4, 50.4), (-412.8, 52.9), (-410.2, 55.4)): tree("Cloud", x, z, True, 45, 1.35, 1.15)
for x, z in ((-406, 32.6), (-409.4, 36), (-404.6, 38.6)): tree("BareRed", x, z, True, 45, 1.3)
tufts("Gold", along((-411.5, 38.4), (-404.2, 45), .4, .3) + along((-404.6, 29.8), (-411.6, 36.6), .5, .3), .6, .3, 7)
for q in (-347.1, -342.9): parasol(*W(-247.6, q), s=3)
for q in (-349.2, -345, -340.8): table(*W(-247.6, q))

# ---- ground: the east court -------------------------------------------------------------------------------------
arm = lambda pts, a, d: lane(P(*pts), a, d)
arm([(235, -9.8), (273.6, -9.8), (352.5, -88.7), (357, -92), (386, -103), (400, -100), (384, -76), (366, -74), (352, -75.4), (279.4, -3.05), (235, -3.05)], -45, .36); arm([(235, 4.05), (279.2, 4.05), (324, 48.8), (329, 48.4), (356.4, 22), (367, -22), (376.6, -57), (366, -74), (386, -74), (376.5, -35), (370, -8), (366.4, 11), (360.6, 26.6), (322.8, 63.4), (308.6, 51), (274, 9.8), (235, 9.8)], 45, .3)
for s, a in ((-1, -45), (1, 45)):                                     # the garden walk forks along both arms
    n = (.7071, .7071 * s); o = (279.8, AX + s * 3.55); d = (.7071, .7071 * s); q = (.7071, -.7071 * s)
    L = 100 if s < 0 else 62; r = lambda a0, a1, l0=0: P(*[(o[0] + d[0] * t + q[0] * w, o[1] + d[1] * t + q[1] * w) for t, w in ((l0, a0), (L, a0), (L, a1), (l0 - (a1 - a0), a1))])
    burg(r(0, .75), a, (o[0], o[1]), .75); L = 23
    for w0, w1, k in ((3.2, 3.4, 0), (3.4, 4.7, 1), (4.7, 4.9, 0)): (lay("Edge", r(w0, w1, w0)) if not k else burg(r(w0, w1, w0), a, (o[0] + q[0] * w0, o[1] + q[1] * w0), 1.3))
# strips beside the fountain pool, the long bed south of it, the planted strip between the two pale walks (satellite + 4, - 1)
def bedding(g, h, keys=("Hedge",), base="Soil", step=1.5, edge=0):
    if edge: e = g.buffer(edge, join_style=2).difference(g); burg(e, 0, (0, 0), .6)
    lay(base, g)
    for i, p in enumerate(polys(g.buffer(-.15))): mass(keys[i % len(keys)], p, h, step=step, rough=.3, inset=.16, mid=False)
bedding(R(328.2, 329.8, -36.4, -18.6), .45, ("Tuft",)); bedding(R(340, 341.4, -41.8, -27.6), .45, ("Tuft",)); bedding(P((332.4, -20.4), (362.2, -20.4), (361.4, -17), (332.4, -17)), .85); bedding(P((325, -43.6), (339.4, -43.6), (339.4, -41.8), (323.2, -41.8)), .5)
STRIP = P((303.9, -11.9), (306.9, -15), (361.2, -15), (360.4, -11.9)); burg(STRIP.buffer(.5, join_style=2).difference(STRIP), 0, (0, 0), .5); lay("Soil", STRIP)
tufts("Silver", [(304.8 + G.random() * 2.4, -12.4 - G.random() * 1.2) for _ in range(9)], .5, .4, 5)
for i in range(16):
    x = 307.6 + i * 3.3; mass(("Silver", "Hedge", "Hedge", "Silver", "Hedge")[i % 5], R(x, x + 3 * G.uniform(.8, 1), -14.6 + G.uniform(0, .3), -12.3 - G.uniform(0, .3)), G.uniform(.45, .75), step=1.3, rough=.3, inset=.2, mid=False)
for x in (311, 321.8, 332.4, 342.2, 353): tree("Magnolia", x, -13.45, scale=.72)
checker(R(337.6, 343.9, -41.8, -22), 0, .74); checker(P((321.4, -41.8), (343.9, -41.8), (343.9, -26.8), (364, -26.8), (362, -17), (326, -17), (326, -34.6), (319.4, -34.6)), 0)
for z in (-36.8, -33.4, -30, -26.6): post(339.8, z); post(330.3, z + 1.2)
bench(338.5, -34.6, 90, 2.4, .7); bench(338.5, -26.4, 90, 2.4, .7)
checker(P((372, -98), (386, -103.4), (443, -124), (455, -95.5), (444.6, -81), (427, -49), (415, -40), (377, -37), (379, -56), (372, -74)), 21, 2.7); checker(P((366, -36), (385, -39), (432, -27.5), (420, 20), (409, 16), (385, 8), (366, 2)), 14, 2.7)
burg(P((302, -20), (318.6, -34.4), (326, -34.4), (326, -18), (302, -18)), 0, (0, 0), 1.2); burg(P((310, 18), (348, 18), (348, 26), (341, 33), (322, 33)), 0, (0, 0), 1.2)
lawnE = P((291, .6), (302, -9.6), (349, -9.6), (349, 13), (302, 13)); burg(lawnE.buffer(.6, join_style=2).difference(lawnE), 0, (0, 0), .6)
for x0, x1, z0, z1, k in ((302.9, 344.1, -6.7, -5.35, "Silver"), (302.9, 344.1, 8.35, 9.6, "Silver"), (301.3, 302.85, -6.6, 9.5, "Hedge"), (344.15, 345.6, -6.6, 9.5, "Hedge")):       # loose low shrubs all round the louvred wall
    g = R(x0, x1, z0, z1); lay("Soil", g); L = max(x1 - x0, z1 - z0); n = round(L / 5.5)
    for i in range(n): a, b = L * i / n, L * (i + 1) / n; mass(k if i % 3 else "Hedge", (R(x0 + a, x0 + b, z0 + .1, z1 - G.uniform(.1, .3)) if x1 - x0 > z1 - z0 else R(x0 + .15, x1 - .1, z0 + a, z0 + b)), G.uniform(.4, .62), step=1.2, rough=.3, inset=.15, mid=False)
lay("Grass", lawnE); tree("Olive", 294.9, .6, True, 45, 1.75, 1.3)
for x in (309, 318, 327, 336, 344.6): [tree("Magnolia", x, z, True, 0, 1.3, .74) for z in (-7.45, 10.5)]
for a, b, n in (((293.4, -1.2), (301.9, -9), 3), ((293.7, 2.9), (301.9, 12.4), 3), ((307.5, -9.35), (346, -9.35), 8), ((307.5, 12.75), (346, 12.75), 8)):
    for i in range(n): t = i / (n - 1); bollard(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 45 if n == 3 else 0)
g = P((294, 12.6), (296, 10.6), (307.4, 22), (305.4, 24)), P((309.2, 27.8), (311.2, 25.8), (319.6, 34.2), (317.6, 36.2))
for q in g: bedding(q, .55, ("Hedge",), "Grass")
mass("Hedge", R(303, 347.6, -9.1, -8.4), .6, step=2); mass("Hedge", R(303, 347.6, 11.7, 12.4), .6, step=2)
mass("Hedge", P((293, -16.4), (299.6, -21), (302.6, -18), (296, -12.4)), 1.45, step=1.3); mass("Silver", P((290.6, -13.8), (293, -16.2), (296, -12.2), (293.6, -10)), .55)
for p in traced("lawn", 284, 412, -112, 76, tol=1.4) + traced("lawn", 412, 455, -60, -10, tol=1.8):
    c = p.centroid
    if lawnE.contains(c) or p.intersects(R(300, 318, -40, -17)) or 300 < c.x < 364 and (-50 < c.y < -12.5 and p.area < 100): continue        # the drawing puts beds before the dome door and in the walks: not built
    lay("Grass", p); clumps(p) if p.area > 60 else mass("Silver" if c.x < 340 else "Hedge", p.buffer(-.25), .65, step=1.8)
stone(P((262, -3.05), (279.4, -3.05), (279.8, 4.05), (262, 4.05)), 0)
stone(P((279, -3.2), (300, -23.8), (324, -46), (324, -40), (300, -18), (292, -8), (289, .5), (292, 9), (303, 20), (322, 40), (318, 43), (279, 4.4)), 0)

# ---- ground: garden sides, Ziraat, Halk, Vakif, north -----------------------------------------------------------
for r in ([(-78, 42.3), (-78, 48.7), (-62.4, 48.7)], [(-68.3, 42.3), (-51, 42.3), (-51, 50.2)]):
    p = P(*r); lay("Grass", p.buffer(-.4)); w = p.difference(p.buffer(-.4)); r2 = ccw(ring_of(p)); m.wall("White", r2, 0, .45); m.wall("White", offset(r2, -.4), 0, .45, inward=True); m.flat("White", r2, .45, True, [offset(r2, -.4)])
burg(P((36.6, 41.6), (58.6, 41.6), (56, 48.6), (41.4, 54)), 0, (0, 0), 1.2); lay("Soil", P((-31, 42), (-5.2, 42), (-3.4, 49.6), (-32.8, 49.6))); lay("Edge", R(-83.4, -78.3, 41.8, 48.7))
g = P((-50.5, 42.4), (-40.6, 42.4), (-44, 53.2), (-50.5, 50.4)); lay("Grass", g); clumps(g, 14); tree("Slim", -47.6, 45.2, scale=1.05)
for x in (-27, -18.4, -9.8): tree("Slim", x + .6, 44); e = affinity.scale(Point(x, 48.7).buffer(1, 7), 1.6, 2.6); lay("Grass", e); mass("Hedge", affinity.scale(e, .85, .85), .45, step=1.6, mid=False)
for x, z in ((-23.6, 47.6), (-14.4, 47.6)): tree("Olive", x, z, scale=.8)
for x, z in ((-81.4, 56.3), (-72.7, 56.3), (-64.4, 56.3), (-27.8, 57), (-18.6, 57), (-9.6, 57)):             # oval lawns with one tree each
    e = affinity.scale(Point(x, z).buffer(1, 7), 1.55, 2.9); lay("Edge", affinity.scale(e, 1.1, 1.06).difference(e)); lay("Grass", e); tufts("Tuft", [(x + cos(a) * 1.15, z + sin(a) * 2.3) for a in np.arange(9) * tau / 9], .35, .3, 4); tree("Slim", x - .3, z, scale=1.12)
c = [(-60.2, 56.2), (-60.2, 59.2), (-53, 59.2), (-53, 56.2), (-57.8, 56.2), (-57.8, 57.9), (-54.7, 57.9)]        # square spiral bench
g = LineString(c).buffer(.27, cap_style=2, join_style=2); r = ccw(ring_of(g)); m.wall("Lamp", offset(r, -.1), 0, .37); m.wall("Timber", r, .37, .46); m.flat("Timber", r, .46); OCC.append((-56.6, 57.7, 4))
for a, b in zip(c, c[1:]): x0, x1 = sorted((a[0], b[0])); z0, z1 = sorted((a[1], b[1])); m.collider(R(x0 - .27, x1 + .27, z0 - .27, z1 + .27).exterior.coords[:-1], 0, .46)
for x, z in ((-51.3, 57.4), (-44.3, 57.7), (-38, 57.6)): tree("Olive", x, z, True, 0, 1.2, .72)
for x, z in ((-46.4, 58.8), (-40, 58.8)): bar(m, "Timber", x, z, .8, .8, .04, .45); OCC.append((x, z, .6))
# in front of the pale ramp wall and at the Ziraat corner: charcoal troughs and a square pale box (video 3m54, 4m18)
for x in (-176, -168.2, -160.4): trough(x, 13.4, 6.6)
trough(-148.6, 11.6, 5); planter(-143.4, 11.5, 0, 1.5, .7, False); mass("Hedge", obbp(-143.4, 11.5, 1.1), .5, .6, step=.9, mid=False); OCC.append((-143.4, 11.5, 1))
def inside(p, xs): return any(a < p.x < b and c < p.y < d for a, b, c, d in xs)
for p in traced("lawn", -300, 284, -160, 150, tol=1.7):
    c = p.representative_point()
    if inside(c, [(-78, 78, -16, 17), (-300, 235, -3.6, 4.4), (-95, -1, 40, 64), (-182, -118, 8, 20)]): continue
    q = lay("Grass", p); q = q.intersection(deck.buffer(-.5)); rim = p.buffer(-.4).intersection(q)
    if p.area < 40: mass("Hedge", rim, .55, step=2.2)
    elif p.area < 120: mass("Hedge" if c.x < 0 else "Silver", rim.difference(p.buffer(-1.25)), .7, step=5)
    else: [clumps(k, 85) for k in polys(q)]
# strip between the recreation building, G and H: the drawing sits 12 m off along the walk here, so it is laid by hand from the satellite
NW = WR(-364, -316, -350, -178)
SLOT = W(-357.7, -275), W(-357.7, -193); lay("Edge", LineString(SLOT).buffer(.75, cap_style=2)); line("Lamp", SLOT, .5)
C1, C2 = Point(-442, -37), Point(-380.5, -105)                        # turning places
def course(pts, w): return LineString([(x, z) for x, z in spline([W(*p) for p in pts], 8)]).buffer(w / 2, cap_style=2)
for c, r in ((C1, 3.4), (C2, 5.6)): lay("Edge", c.buffer(r + .3, 12).difference(c.buffer(r, 12))); lay("Grass", c.buffer(r, 12)); mass("Hedge", c.buffer(r - .5, 4).difference(c.buffer(r - 1.3, 4)), .5, step=1.5, mid=False)
lane(unary_union([C1.buffer(11, 16), C2.buffer(10.5, 16), course([(-327, -352), (-327, -330), (-327, -300), (-327, -270), (-327, -240), (-327.4, -220), (-331, -206), (-337, -198)], 6), course([(-343, -190), (-348.6, -178), (-351.2, -166), (-351.4, -148)], 5)]), -45, .05)
burg(WR(-349.5, -344.3, -344, -264), -45, W(-349.5, 0), 1.3)
def rows(kind, ps, q0, q1, n, **k): [tree(kind, *W(p, q0 + (q1 - q0) * (i + .5) / n), **k) for p in ps for i in range(n)]
TB = dict(boxed=True, yaw=45, s=1.25, gravel=False)
for g in (WR(-357, -350, -344, -293), WR(-355.3, -350, -266, -251.5), WR(-355.3, -350, -245.5, -212.5), WR(-338, -334.4, -272, -252.5), WR(-333, -330.8, -272, -252.5)):
    lay("Edge", g.buffer(.15, join_style=2).difference(g)); lay("Grass", g)
lay("Soil", WR(-349.4, -344.6, -263.5, -253)); mass("Silver", WR(-348.9, -348, -263, -253.5), .5, step=1.5, mid=False)
rows("Magnolia", (-355.5, -353.4, -351.3), -343, -294, 10, scale=.72, **TB); rows("BareRed", (-346.6,), -342, -318, 5, scale=.9, **TB); rows("BareRed", (-346.4,), -263, -253.5, 3, scale=.9, **TB)
rows("Magnolia", (-353.9, -351.4), -265, -252.5, 3, scale=.72, **TB); rows("BareRed", (-353.9, -351.4), -245, -213, 6, scale=.95, **TB); rows("Slim", (-336.2,), -271, -253.5, 4, scale=.95, **TB); rows("Clipped", (-331.9,), -271, -253.5, 4, scale=.85)
tree("BareTall", -442.6, -37.6, scale=.9); [tree("Slim", -380.5 + a, -105 + b, scale=.9) for a, b in ((-2, 1.4), (2.2, .6), (-.2, -2.4))]
for q in range(-262, -212, 9): mass("Hedge", WR(-355, -354.5, q, q + 5), .45, step=1.4, mid=False) if not -253 < q + 5 < -243 else None
for p in traced("lawn", -520, -300, -162, 47, tol=1.9):
    c = p.representative_point()
    if island.buffer(3).contains(c) or NW.contains(c): continue
    p = p.difference(NW); q = lay("Grass", p); rim = p.buffer(-.5).intersection(q)
    mass("Hedge", rim, .6, step=1.9) if p.area < 40 else [clumps(k, 85) for k in polys(q)]
slabs(NW, -45, (1.6, 2.6, 1.6), 6.5, STONE)
for p in traced("sett", -300, 235, -160, 130): lane(p, 0, .03)
for p in traced("wood", -520, 300, -162, 80): lay("Wood" if p.centroid.x > -330 else "BurgA", p)
slabs(unary_union([R(-190, -136, 9.2, 15), R(-137.5, -86.6, 9.4, 15.6)]), 0, (.9, 1.5, .9), 4, STONE)
slabs(unary_union([R(-76.6, 77, 14.6, 35.4), R(-76.6, 77, -34.4, -13.6), R(-30, 77, -13.7, 14.7)]), 0, (1.3, 2.1, 1.3), 5.5, STONE)
field(P((262, -60), (372, -60), (372, 66), (262, 66)), 45); lay("SlabA", free)
for q, a, d in STREETS: whites(q, a, d * .42)

# ---- drains, tactile paving, covers -----------------------------------------------------------------------------
for z, x0, x1 in ((6.9, -300, -86), (-6.1, -297, -87), (6.9, 85, 276), (-6.1, 85, 274)): line("Lamp", [(x0, z), (x1, z)], .035)
line("Lamp", [(-393, 82), (-316, 5.2), (-303, -7)], .035); line("Lamp", [(-420.6, 35), (-337.6, -48)], .035); line("Lamp", [(-414.5, 43), (-377.5, 79.6)], .035); line("Lamp", [(276, -6.1), (358, -88)], .035); line("Lamp", [(276, 6.9), (324.6, 55.5), (358.6, 24.4), (372, -34)], .035)
line("Lamp", [(-86, 37.8), (84, 37.8)], .035); line("Lamp", [(-86, -37.4), (84, -37.4)], .035); line("Lamp", [(-81.6, -39), (-81.6, 39)], .035); line("Lamp", [(80.3, -39), (80.3, 39)], .035)
line("Lamp", [(182.4, -9.6), (182.4, 9.6)], .6, .035); [line("Metal", [(x, -9.6), (x, 9.6)], .04, .065) for x in (182.05, 182.75)]
def tactile(x0, x1, z0):
    for i in range(8): line("Metal", [(x0, z0 + i * .075), (x1, z0 + i * .075)], .03)
for x0, x1 in ((120, 150), (152, 164), (166, 184), (186, 233)): tactile(x0, x1, 8.9)
for x in (151, 165, 185):
    for i in range(6):
        for j in range(6): quad_up(m, "Metal", [(x - .3 + i * .12, 8.85 + j * .12), (x - .24 + i * .12, 8.85 + j * .12), (x - .24 + i * .12, 8.91 + j * .12), (x - .3 + i * .12, 8.91 + j * .12)], UP)
for x, z in ((-291, 7.6), (-268, 8.8), (-242, 7.5), (-211, 8.7), (-176, 7.6), (-133, 7.7), (-104, 6.2), (99, 7.7), (127, 7.6), (153, 5.8), (176, 7.7), (214, 7.6), (244, 7.6)):
    r = rect(x - .32, x + .32, z - .32, z + .32); r = r + r[:1]; line("Lamp", r, .02)

# ---- trees of the landscape plan that still have room -----------------------------------------------------------
TREES = json.load(open(os.path.join(ROOT, "assets/models/plaza_trees.json")))     # kind, in a planter or not, places; read off the landscape plan
busy = unary_union([holes.buffer(.9), own.buffer(.8), R(-300, 262, -3.6, 4.6), R(-78, 78, -16, 15.4)])
BODIES = []                                                           # filled by the pavilions below
PLACED = unary_union([NW, SQ.buffer(3), R(-95, -1, 41, 63), R(-182, -118, 8, 21), R(286, 362, -16.5, 13.4)])      # planted by hand above


def plant_rest():
    solid = unary_union([busy] + [Polygon(r).buffer(.7) for r in BODIES]); inner = prep(deck.buffer(-1)); solid = prep(solid)
    for g in TREES:
        kind = g["kind"]
        for x, z in g["at"]:
            if -430 < x < -402 and 48 < z < 84 or -414 < x < -300 and -30 < z < 48: continue      # west court and its plaza are placed above
            if x > 300 and 14 < z < 18: z = 15.6
            if PLACED.contains(Point(x, z)): continue
            if not inner.contains(Point(x, z)) or solid.contains(Point(x, z)) or any(hypot(x - a, z - b) < r + 1.2 for a, b, r in OCC): continue
            tree(kind, x, z, g["box"], 45 if x < -300 or x > 270 else 0, 1.5)


def pits():
    """A tree that stands in paving gets a flush soil square with a stone edge."""
    green = prep(unary_union([p for k, p in SHOW if k in ("Grass", "Hedge", "Soil")]).buffer(.05))
    for _, x, y, z, _ in m.trees:
        if y == 0 and not green.contains(Point(x, z)): a = 45 if x < -300 or x > 270 else 0; o, i = obb(x, z, 1.7, 1.7, a), obb(x, z, 1.44, 1.44, a); m.flat("Edge", o, .07, True, [i]); m.flat("Soil", i, .065)


# ---- lamps, bollards, seats -------------------------------------------------------------------------------------
def furnish():
    global SOLID
    SOLID = unary_union([SOLID] + [Polygon(r).buffer(.4) for r in BODIES]); solid = prep(SOLID)
    def L(x0, z0, x1, z1, step):
        n = max(1, round(hypot(x1 - x0, z1 - z0) / step)); a = degrees(atan2(z1 - z0, x1 - x0))
        for i in range(n + 1):
            x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n
            if not solid.contains(Point(x, z)) and deck.contains(Point(x, z)) and all(hypot(x - p, z - q) > 5 for p, q in LAMPS):
                q = spot(x, z, .3, 1.8)
                if q: lamp(*q, a)
    def put(f, r, L_):
        for x, z, *a in L_:
            q = spot(x, z, r)
            if q: f(*q, *a)
    for z in (-3.45, 4.45): L(-290, z, -96, z, 10.8); L(88, z, 262, z, 10.6)
    for z in (-34, 35): L(-74, z, 74, z, 14.8)
    L(-88.4, -36, -88.4, -14, 11); L(-88.4, 16, -88.4, 38, 11); L(86.6, -36, 86.6, -14, 11); L(86.6, 16, 86.6, 38, 11)
    L(-303, 9, -372.6, 78, 11.6); L(-404.6, 25.4, -331.6, -47.6, 11.6); L(-414, 39.8, -379, 73.4, 11); L(-397, 97, -390, 90, 11); L(-431, 52, -444, 65, 11); L(-425.5, 77.8, -442.8, 95.2, 12.3); L(-409, 102.6, -421, 114.6, 17)
    L(279, -12.6, 352, -85.4, 11.8); L(288, -6.6, 350, -69.4, 11.8); L(277, 11.4, 318, 52.6, 11.8); L(287.6, 7.4, 322, 42, 11.8); L(330, 45, 355, 20.6, 11.8); L(362.6, 10, 372.6, -30, 11.8); L(381, -80, 420, -96, 13); L(404, -52, 412, -66, 13)
    L(*W(-360.6, -272), *W(-360.6, -190), 20); L(*W(-341.5, -345), *W(-341.5, -302), 14); L(*W(-341, -270), *W(-341, -210), 15); L(-184, -14, -184, -90, 32); L(-150, 13, -150, 100, 32); L(-60, -51, 24, -51, 32); L(-88.6, 51.3, -36, 51.3, 8.6); L(-23, 51.4, -4, 51.4, 9.5); L(-52, 61.8, -13, 61.8, 39); L(10, 58, 70, 58, 32); L(126, -100, 126, -20, 32); L(128, 24, 128, 80, 32)
    put(bench, 1.1, ((272, .5, 0), (276, .5, 0), (280, .5, 0), (303.5, 15.6, 0), (311, 15.6, 0), (-22.8, 54, 0), (-13.8, 54, 0), (4, 50.6, 0), (18, 50.6, 0), (30, 50.6, 0), (-50, -47.6, 0), (-31, -47.6, 0), (-11, -47.6, 0), (12, -47.6, 0), (-301.6, 17.4, -45), (420, -88, 21), (404, -84, 21)))
    put(bin_, .5, ((-305.4, 12.2, 45), (-288.4, 4.9, 0), (-227, 4.8, 0), (-168.2, 4.6, 0), (-7.4, 3.9, 0), (104, 4.9, 0), (164, -4.4, 180), (263, 4.7, 0), (-400.6, 45.4, 135), (-350.4, 2.4, 135), (274.6, -14.4, 135), (83, 5.2, 90), (-78.4, -7, 90), (-346, -44, 45)))
    put(totem, .6, ((-304.4, 19.4, 45), (-209.6, 4.6, 90), (79.4, 5.4, 90), (152.6, 4.9, 90), (187.4, 9.8, 90), (289.4, 12.4, 45), (-88, 13, 90)))
    put(finger, .6, ((-303.5, -9), (82.4, 6.2), (-398, 53.6), (262.6, -2.7)))
    put(hydrant, .95, ((-298.5, 5.4), (-137.4, 9.9), (112, 9.2), (159.2, 9.3), (230.6, 5.4), (-417, 45.2), (279.6, 5.8), (366, 27.6)))
    put(assembly, .4, ((86.6, -21, 60), (87.2, 30, 60), (289.4, -31, 20), (-94, -20, 60), (-309, -26, 45)))
    for q in (-4, 0, 4): bollard(*F(-8.2, q), 45); bollard(*F(10.8, q), 45)
    for i in range(6): t = i / 5; bollard(-399.5 + 14 * t, 62 + 13.4 * t, 45)




# ==== pavilions ==================================================================================================
for k, a in dict(Roof=("Concrete", (104, 105, 106)), Fascia=("Metal", (84, 90, 94)), Band=("Metal", (200, 201, 197)), Soffit=("Metal", (64, 70, 75)), Wall=("SmoothPlastic", (168, 160, 149)), WallW=("SmoothPlastic", (218, 215, 205)), Frame=("Metal", (46, 52, 56)), WallD=("SmoothPlastic", (112, 107, 101)), PierS=("Concrete", (88, 88, 88)), Yellow=("SmoothPlastic", (236, 164, 24)),
                 Timber=("Wood", (138, 74, 47)), Lattice=("Wood", (182, 100, 58)), Louvre=("Metal", (112, 116, 116)), Ashlar=("Slate", (84, 86, 86)), Pier=("Metal", (88, 100, 104)), Navy=("SmoothPlastic", (34, 42, 62)), GoldF=("SmoothPlastic", (178, 152, 92)), Awn=("SmoothPlastic", (226, 214, 172)), Eave2=("Metal", (176, 171, 158)), Dome=("SmoothPlastic", (226, 226, 220))).items(): v.mat(k, *a)
v.mat("Glass", "Glass", (62, 80, 86), .18); v.mat("Clear", "Glass", (150, 176, 178), .15, .5); v.mat("Lit", "Neon", (255, 214, 140)); v.mat("DomeGlass", "Glass", (74, 88, 92), .15)


def face(e, kinds, y1, y0=0.0, a=0.0, b=None):
    """Bays along a face, one letter each: P panel, W white panel with dark slots, T timber fins, G glass, D glass with door, L louvres, S steel door; a digit after a letter = its share of the width."""
    K = [(k, float(w or 1)) for k, w in re.findall(r"([A-Z])([\d.]*)", kinds)]; b = e.L if b is None else b; u = (b - a) / sum(w for _, w in K); t = a
    for k, w in K:
        t0, t1 = t, t + w * u; t = t1; L = t1 - t0
        if k in "PQW":
            v.panel(dict(P="Wall", Q="WallD", W="WallW")[k], e, t0, t1, y0, y1)
            for q in bays(L, 2.6)[1:-1]: v.panel("Frame", e, t0 + q - .012, t0 + q + .012, y0, y1, .03)
            if k == "W":
                n = max(1, round(L / 2.9)); g = min(1.05, L / n * .4)
                for q in range(n):
                    c = t0 + (q + .5) * L / n; v.panel("Frame", e, c - g / 2, c + g / 2, y0 + .12, y1 - .1, .03)
                    for z in (-.36, -.12, .12, .36): v.fin("Louvre", e, c + z * g, .06, y0 + .12, y1 - .1, .03, .12)
        elif k == "T":
            v.panel("Soffit", e, t0, t1, y0, y1, -.02); n = max(3, round(L / .4))
            for q in range(n): v.fin("Timber", e, t0 + (q + .5) * L / n, .12, y0 + .04, y1, -.02, .24)
        elif k in "GD":
            v.panel("Glass", e, t0, t1, y0, y1, -.16); n = max(1, round(L / 1.55))
            for q in range(n + 1): c = min(max(t0 + q * L / n, t0 + .05), t1 - .05); v.fin("Frame", e, c, .1 if q in (0, n) else .06, y0, y1, -.16, .03 if q in (0, n) else -.06)
            for y, h in ((y0, .16), (2.62, .09), (y1 - .14, .14)):
                if y < y1 - .1: v.rib("Frame", e, t0, t1, y, y + h, -.16, -.03, "ftb")
            if k == "D":
                c = (t0 + t1) / 2; v.panel("Frame", e, c - .95, c + .95, y0 + .1, 2.62, -.12); [v.panel("Glass", e, c + s, c + s + .82, y0 + .2, 2.52, -.09) for s in (-.87, .05)]; [v.rib("Band", e, c + s - .02, c + s + .02, .9, 1.7, -.09, -.02, "flr") for s in (-.12, .12)]
        elif k == "L":
            v.panel("Frame", e, t0, t1, y0, y1, -.05); v.panel("Wall", e, t0, t0 + .15, y0, y1); v.panel("Wall", e, t1 - .15, t1, y0, y1)
            for y in bays(y1 - y0 - .3, .24)[:-1]: A_, B_ = [e.at(t_, y0 + .15 + y + .17, -.04) for t_ in (t0 + .15, t1 - .15)], [e.at(t_, y0 + .15 + y, 0) for t_ in (t0 + .15, t1 - .15)]; v.quad("Louvre", B_[0], A_[0], A_[1], B_[1])
        elif k == "S":
            v.panel("Wall", e, t0, t1, y0, y1); c = (t0 + t1) / 2
            for s in (-1, 0): v.panel("Frame", e, c + s * .95 + .02, c + s * .95 + .93, y0 + .05, 2.5, .03)


def eave(ring, ys, over, h=.95, led=True, roof="Roof", fascia="Fascia", bands=2):
    """Flat roof. bands=2: the edge steps outward over two pale metal bands under a deep dark top (halls, street kiosks); 0: plain dark double edge (east court); None: one upright panelled face with a light line at its foot (open canopies)."""
    o = over; m_ = v.moulding; r = ccw(ring); k = o - .34
    if bands is None:
        k = o; m_(fascia, r, [(o, ys), (o, ys + h), (o - .24, ys + h), (o - .24, ys + h - .16)]); R_ = offset(r, o)
        for e in edges(R_): [v.panel("Frame", e, t - .012, t + .012, ys, ys + h, .03) for t in bays(e.L, 2.4)[1:-1]]
    elif bands: m_(fascia, r, [(o - .34, ys), (o - .34, ys + h * .22), (o - .17, ys + h * .24), (o - .17, ys + h * .44), (o, ys + h * .46), (o, ys + h), (o - .24, ys + h), (o - .24, ys + h - .16)])
    else: k = o - .16; m_(fascia, r, [(k, ys), (k, ys + h * .42), (o, ys + h * .45), (o, ys + h), (o - .24, ys + h), (o - .24, ys + h - .16)])
    v.flat("Soffit", offset(r, k), ys, False, [r]); v.flat(roof, offset(r, o - .24), ys + h - .16)
    for d, a, b in ((-.31, .03, .19), (-.14, .27, .42)) if bands else (): v.wall("Band", offset(r, o + d), ys + h * a, ys + h * b)
    if led and o > .8: t = o - .22 if bands is None else o * .52 + .05; v.flat("Lit", offset(r, t), ys - .03, False, [offset(r, t - .07)])
    R_ = offset(r, o); v.collider(R_, ys, ys + h)


def body(ring, h): BODIES.append(ring); v.collider(ring, 0, h)


def rooflights(ring, nx, nz, y, key="Band", glass="Glass", fill=.62):
    """White-framed square rooflights in a grid over an oblong roof (ring p0-p1 = long side)."""
    (a, b, c, d) = ring; f = lambda s, t: ((a[0] * (1 - s) + b[0] * s) * (1 - t) + (d[0] * (1 - s) + c[0] * s) * t, (a[1] * (1 - s) + b[1] * s) * (1 - t) + (d[1] * (1 - s) + c[1] * s) * t)
    for i in range(nx):
        for j in range(nz):
            s0, s1, t0, t1 = (i + .5 - fill / 2) / nx, (i + .5 + fill / 2) / nx, (j + .5 - fill / 2) / nz, (j + .5 + fill / 2) / nz; r = ccw([f(s0, t0), f(s1, t0), f(s1, t1), f(s0, t1)])
            v.wall(key, r, y, y + .16); q = offset(r, -.14); v.flat(key, r, y + .16, True, [q]); v.flat(glass, q, y + .1)


def frieze_band(ring, y0, y1):
    """Set-back storey of orange square lattice."""
    for e in edges(ring):
        v.panel("Frame", e, 0, e.L, y0, y1); n = max(3, round((e.L - 1) / .52)); rows = 3; h = (y1 - y0 - .1) / rows
        for r in range(rows):
            for k in range(n + 1):
                t = .5 + (k + (0, .5, .22)[r]) * (e.L - 1) / n
                if t < e.L - .45: v.panel("Lattice", e, t - .05, t + .05, y0 + .05 + r * h, y0 + .05 + (r + 1) * h, .1)
        for k in range(rows + 1): y = y0 + .05 + k * h; v.rib("Lattice", e, .4, e.L - .4, y - .045, y + .045, .02, .13, "ftb")
        for t in (0, e.L - .42): v.rib("Fascia", e, t, t + .42, y0, y1, 0, .16, "flr")


def kiosk(ring, over, ys, kinds, h=.9, led=True, bands=2):
    """kinds: one string per face, in the order front, then the other faces by distance."""
    w = offset(ring, -over); body(w, ys); E = edges(w); i = kinds[0]; E = E[i:] + E[:i]
    for e, k in zip(E, kinds[1:]): face(e, k, ys)
    eave(w, ys, over, h, led, bands=bands); return w


def idx(ring, over, x, z): E = edges(offset(ring, -over)); return E.index(nearest(E, x, z))


# ---- the garden rows: two dark halls joined by a lower white link ------------------------------------------------
Z0, Z1 = 18.2, 35.4
def hall(x0, x1, s, front, back, side0, side1, ys=6.3):
    r = rect(x0, x1, Z0, Z1) if s > 0 else rect(x0, x1, mz(Z1), mz(Z0)); w = offset(r, -1.75); body(w, ys); f = Z0 if s > 0 else mz(Z0); xm = (x0 + x1) / 2
    for x, z, k in ((xm, f, front), (xm, Z1 if s > 0 else mz(Z1), back), (x0, 26.5 * s, side0), (x1, 26.5 * s, side1)): face(nearest(edges(w), x, z), k, ys)
    eave(w, ys, 1.75, 1.25); return ys + 1.09
def link(x0, x1, s, n):
    a, b = (Z0 + 2.6, Z1 - 2.6) if s > 0 else (mz(Z1 - 2.6), mz(Z0 + 2.6)); r = rect(x0 - 1.7, x1 + 1.7, a, b); body(r, 6)
    for e in edges(r):
        if abs(e.u[0]) > .5: face(e, "W", 6); v.rib("Fascia", e, 1.7, e.L - 1.7, 6, 6.4, -.4, .25, "ftbk")
    q = rect(x0, x1, a, b); v.flat("Roof", q, 6.1); w = (x1 - x0) / n
    for i in range(n): c = x0 + (i + .5) * w; v.prism("WallW", rect(c - w * .3, c + w * .3, a + .3, b - .3), 6.1, 6.5)
for s in (1, -1):
    for (x0, x1), (l0, l1), (x2, x3), n in (((-73, -62), (-62, -52.6), (-52.6, -41), 4), ((-2.1, 6.4), (6.4, 12.6), (12.6, 20.9), 2), ((41.6, 53.2), (53.2, 60.6), (60.6, 72.6), 3)):
        y = hall(x0, x1, s, "QT.9GDGT.9", "QLGTSQ", "Q.6GTGQ.6", "Q3"); hall(x2, x3, s, "QGT.9DGQ.8", "QTGGLQ", "Q3", "Q.6TGGTQ.6"); link(l0, l1, s, n)
        for x, z in ((x0 + 3, 23), (x0 + 5.2, 30), (x3 - 3.6, 25.5)): z = z if s > 0 else mz(z); v.prism("Louvre", rect(x, x + 1.1, z, z + 1), y, y + .7)
    # open canopies over the escalators
    for x0 in (-35, -20.4):
        r = rect(x0, x0 + 13.4, Z0, Z1 - .4) if s > 0 else rect(x0, x0 + 13.4, mz(Z1 - .4), mz(Z0)); i = offset(r, -1.6); BODIES.append(r); z0, z1 = r[0][1], r[2][1]; z0, z1 = min(z0, z1), max(z0, z1)
        eave(offset(r, -1.3), 5.7, 1.3, 1.0, roof="Band" if s > 0 else "Fascia", bands=None); v.flat("Soffit", offset(r, -1.3), 5.7, False)
        g = rect(x0 + .9, x0 + 12.5, z0 + 1.6, z1 - 1.6); rooflights(g, 4, 4, 6.54, "Band" if s > 0 else "Fascia", fill=.56)
        for i in range(3):
            for j in range(3): a, b = x0 + 3 + i * 3.7 + (j % 2) * .8, z0 + 3.6 + j * (z1 - z0 - 7.2) / 2; v.flat("Lit", rect(a - .8, a + .8, b - .04, b + .04), 5.66, False)
        for x in (x0 + 1.7, x0 + 11.7):
            for z in (z0 + 2.1, (z0 + z1) / 2, z1 - 2.1): c = obb(x, z, .95, .95); v.wall("PierS", c, 0, 5.7); v.wall("Frame", offset(c, .03), 0, .16); v.collider(c, 0, 5.7)
        for z in (z0 + 2.1, z1 - 2.1):                                # hung dark wall panels between two columns
            q = Edge((x0 + 2.2, z), (x0 + 6.2, z)); v.rib("Frame", q, 0, q.L, .1, 3.4, -.08, .08, "flrtk"); v.collider([q.plan(0, .1), q.plan(q.L, .1), q.plan(q.L, -.1), q.plan(0, -.1)], 0, 3.4)
def pylon(x, z):
    """Two-legged black metro pylon: M in a white disc, yellow escalator symbol on top (drone-42)."""
    e = Edge((x, z - .62), (x, z + .62)); BODIES.append(rect(x - .2, x + .2, z - .7, z + .7)); L = e.L
    for t in (0, L - .2): v.rib("Frame", e, t, t + .2, 0, 4.7, -.1, .1, "flrkt")
    for a, b in ((3.05, 4.45), (2.6, 2.95), (2.1, 2.5)): v.rib("Frame", e, 0, L, a, b, -.12, .12, "flrktb")
    for q in (e, e.flip()):
        c = [q.at(L / 2 + cos(a) * .46, 3.8 + sin(a) * .46, .15) for a in np.arange(14) * tau / 14]; [v.tri("WallW", q.at(L / 2, 3.8, .15), c[(k + 1) % 14], c[k]) for k in range(14)]
        M_ = [(-.28, 3.52), (-.28, 4.02), (0, 3.68), (.28, 4.02), (.28, 3.52)]
        for a, b in zip(M_, M_[1:]): L_ = hypot(b[0] - a[0], b[1] - a[1]); n = (-(b[1] - a[1]) / L_ * .05, (b[0] - a[0]) / L_ * .05); f = lambda p, k: q.at(L / 2 + p[0] + n[0] * k, p[1] + n[1] * k, .185); v.quad("Frame", f(a, 1), f(b, 1), f(b, -1), f(a, -1))
    S_ = [(-.68, 5.75), (-.3, 5.75), (.3, 5.12), (.68, 5.12), (.68, 4.82), (.2, 4.82), (-.42, 5.45), (-.68, 5.45)]        # escalator outline, a rider and an arrow
    for a, b in list(zip(S_, S_[1:] + S_[:1])) + [((.2, 5.35), (.2, 5.68)), ((-.55, 5.22), (-.16, 4.84)), ((-.16, 4.84), (-.16, 5.08)), ((-.16, 4.84), (-.4, 4.84))]: v.beam("Yellow", (x, a[1], z - a[0]), (x, b[1], z - b[0]), .1, .1)
    v.beam("Yellow", (x, 5.74, z - .2), (x, 5.92, z - .2), .18, .18); v.collider([e.plan(0, .1), e.plan(L, .1), e.plan(L, -.1), e.plan(0, -.1)], 0, 4.7)
pylon(-35.9, 17.35); pylon(-35.9, mz(17.35))
# restaurant front with deep black awnings before the link next to the Halk B corner (drone-35)
r = rect(52.6, 61.8, mz(20.6), mz(17)); body(r, 4.1)
for e in edges(r):
    if e.n[1] < -.5: continue
    face(e, "GGDGG" if e.L > 5 else "GG", 3.1); v.rib("Navy", e, -.12, e.L + .12, 3.1, 4.1, -.1, .16, "flrtb")
    for t in bays(e.L, 2.3): t = min(max(t, .2), e.L - .2); v.fin("WallW", e, t, .4, 0, 3.1, -.1, .1); [v.fin("Band", e, t + d, .04, .1, 3.05, .1, .13) for d in (-.1, 0, .1)]
    a, b = -.1, e.L + .1; y0, y1, d = 2.42, 3.35, 1.5; A = [e.at(a, y0, d), e.at(a, y1, .18), e.at(b, y1, .18), e.at(b, y0, d)]; v.quad("Navy", *A); v.quad("Navy", *A[::-1]); v.panel("Navy", e, a, b, y0 - .28, y0, d); v.panel("Navy", e.flip(), e.L - b, e.L - a, y0 - .28, y0, -d)
    if e.L > 5: v.panel("WallW", e, e.L * .3, e.L * .7, 3.42, 3.92, .19)
v.flat("Roof", offset(r, .1), 4.1)
# glazed restaurant terrace in front of the south-east hall
r = rect(29.8, 41.6, 19, 34.4); body(r, 4.5)
for e in edges(r):
    v.panel("Glass", e, 0, e.L, 0, 3.5); v.rib("Navy", e, -.05, e.L + .05, 0, .5, 0, .08, "ft"); v.rib("GoldF", e, -.1, e.L + .1, 3.5, 3.95, 0, .12, "fb"); v.rib("Navy", e, -.3, e.L + .3, 3.95, 4.5, 0, .35, "ftb")
    for t in bays(e.L, 1.5): v.fin("Navy", e, min(max(t, .06), e.L - .06), .1, .5, 3.5, 0, .1)
    n = round(e.L / .5)
    for i in range(n): a, b = e.L * i / n, e.L * (i + 1) / n; k = "Awn" if i % 2 else "WallW"; v.quad(k, e.at(a, 2.6, 1.5), e.at(a, 3.45, .12), e.at(b, 3.45, .12), e.at(b, 2.6, 1.5)); v.quad(k, e.at(b, 2.57, 1.5), e.at(b, 3.42, .12), e.at(a, 3.42, .12), e.at(a, 2.57, 1.5)); v.panel(k, e, a, b, 2.4, 2.6, 1.5)
v.flat("Roof", offset(r, .35), 4.5); v.flat("Louvre", rect(31, 40.4, 20.4, 33), 4.56)

# ---- west court ---------------------------------------------------------------------------------------------------
def tall(ring, ys, kinds, over=2.2, second=True, inset=1.6):
    """Restaurant pavilion: deep lower eave, orange lattice storey, second flat roof."""
    w = kiosk(ring, over, ys, kinds, .62)
    if second:
        u = offset(w, over - inset - 1.0); y = ys + .46; frieze_band(u, y, y + 1.45); eave(u, y + 1.45, 1.5, .85, False); return y + 1.45 + .69
    return ys + .46
r = ring_of(WR(-265.5, -249.6, -303.3, -263.8)); y = tall(r, 4.2, [idx(r, 2.2, *W(-249.6, -283)), "PLGGPGGLPGGLP", "PLGGP", "PGLPGGPGLPGP", "PGGLP"])
e = [q for q in edges(offset(r, -2.2)) if q.L > 20 and q.n[0] > 0][0]
for i in range(8):                                                    # square rooflights in the deep canopy over the deck
    t = e.L * (i + .5) / 8; q = [e.plan(t - 1, -.7), e.plan(t + 1, -.7), e.plan(t + 1, 1.0), e.plan(t - 1, 1.0)]; v.prism("Fascia", q, y, y + .14); v.flat("Glass", offset(q, -.15), y + .17)
r = ring_of(WR(-224.6, -210.6, -281.6, -254.8)); tall(r, 4.0, [idx(r, 2.1, *W(-224.6, -268)), "PGGTGGLPGGP", "PTGGP", "PGGLPGGTGP", "PLSP"], 2.1)
r = ring_of(WR(-225, -209.2, -302.8, -286.6)); tall(r, 4.0, [idx(r, 2.1, *W(-225, -295)), "PGGDGGP", "PGTGP", "PGGDTP", "PLSP"], 2.1)
r = ring_of(WR(-228, -214, -253, -237)); kiosk(r, 1.5, 4.3, [idx(r, 1.5, *W(-228, -245)), "P2T.8D1.3G", "P1.5LP1.5", "PTGGP", "PT.7D.8P"], 1.0)
r = ring_of(WR(-265.5, -252.8, -251.2, -240)); kiosk(r, 1.4, 4.2, [idx(r, 1.4, *W(-252.8, -246)), "GT.8P1.4LT.7", "PGP", "PLPSP", "PTP"], 1.0)
def glasshall(ring, over, ys, plinth=.5, n=2, piers=()):
    """Escalator hall: clear glass, slim dark frame, dark plinth."""
    w = offset(ring, -over); BODIES.append(w)
    for e in edges(w):
        for q in (e, Edge(e.q, e.p)): v.panel("Clear", q, 0, q.L, plinth, ys, .012)
        v.rib("Pier", e, 0, e.L, 0, plinth, -.14, .1, "ftk")
        for t in bays(e.L, 1.9): v.fin("Frame", e, min(max(t, .05), e.L - .05), .08, plinth, ys, -.09, .09); v.rib("Frame", e, min(max(t, .05), e.L - .05) - .04, min(max(t, .05), e.L - .05) + .04, plinth, ys, -.09, .09, "k")
        for k in range(1, n): y = plinth + (ys - plinth) * k / n; v.rib("Frame", e, 0, e.L, y - .04, y + .04, -.08, .08, "ftbk")
        v.collider([e.plan(0, .1), e.plan(e.L, .1), e.plan(e.L, -.1), e.plan(0, -.1)], 0, ys)
    eave(w, ys, over, .95); v.flat("Soffit", w, ys, False); return w
r = ring_of(WR(-258.2, -246.6, -240, -227.4)); glasshall(r, 1.1, 4.3); q = offset(r, -1.4); rooflights(q, 4, 4, 5.09, "Fascia")
# west plaza
r = ring_of(WR(-241.9, -228.6, -350.6, -326)); kiosk(r, 1.3, 3.7, [idx(r, 1.3, *W(-241.9, -338)), "GGGGGGGG", "GDG", "GGGGGG", "GGG"], .8); q = offset(r, -1.8); L0 = hypot(q[1][0] - q[0][0], q[1][1] - q[0][1]); rooflights(q, *((5, 3) if L0 > 15 else (3, 5)), 4.34, "Band")
r = ring_of(WR(-229, -214.4, -351, -327.8)); tall(r, 4.2, [idx(r, 2.0, *W(-214.4, -339)), "PTGGLGTP", "PGTP", "PGGP", "PTGP"], 2.0, True)
r = ring_of(WR(-265.6, -249, -351, -335)); w = offset(r, -2.6); body(w, 4.4); E = edges(w); i = E.index(nearest(E, *W(-249, -343))); [face(e, k, 4.4) for e, k in zip(E[i:] + E[:i], ("P1.6L.8GTPG", "P1.5L.8GGT", "PGGP", "PLGGP1.6"))]
for o, y in ((1.5, 4.4), (2.6, 5.15)): v.moulding("Eave2", w, [(-.05, y), (o - .5, y + .05), (o, y + .3), (o, y + .62), (o - .3, y + .62)]); v.flat("Lit", offset(w, o - .62), y + .01, False, [offset(w, o - .7)])
v.flat("Roof", offset(w, 2.3), 5.77); v.collider(offset(w, 2.6), 5.15, 5.77)

# ---- along the shopping street ------------------------------------------------------------------------------------
def spine_kiosk(x0, x1, south, north, west_="P2L", east="P2S", ys=3.1): r = rect(x0, x1, -3, 4); w = offset(r, -.95); body(w, ys); [face(nearest(edges(w), x, z), k, ys) for x, z, k in (((x0 + x1) / 2, 4, south), ((x0 + x1) / 2, -3, north), (x0, .5, west_), (x1, .5, east))]; eave(w, ys, .95, 1.0)
spine_kiosk(-244.9, -235.2, "PLP.5DGGT.9P1.6", "PTGGDP"); spine_kiosk(-126.2, -114.4, "P.8SLDG1.6T.9P1.3", "PGGTDP", "P.4L2P.4"); spine_kiosk(124.6, 135.4, "P1.6T.8DGL.8P.5", "PGGDTP")
r = rect(163, 178.2, -3.1, 4.1); w = glasshall(r, .5, 4.3); q = rect(165, 176.2, -1.1, 2.1); rooflights(q, 5, 1, 5.09, "Fascia", fill=.7)
for x in (163.9, 170.6, 177.3):
    for z in (-2.6, 3.6): v.wall("Pier", obb(x, z, .85, .85), 0, 4.3); v.collider(obb(x, z, .85, .85), 0, 4.3)
def vent(x, z, w, l, h, yaw=0, split=.5):
    r = obb(x, z, w, l, yaw); v.wall("Ashlar", r, 0, h * split); u = offset(r, -.05); body(r, h)
    for e in edges(u):
        v.panel("Frame", e, 0, e.L, h * split, h, -.03)
        for y in bays(h * (1 - split) - .1, .2)[:-1]: y += h * split; v.quad("Louvre", e.at(0, y, .05), e.at(0, y + .14, -.01), e.at(e.L, y + .14, -.01), e.at(e.L, y, .05))
        for t in (0, e.L - .12): v.rib("Louvre", e, t, t + .12, h * split, h, -.03, .06, "flr")
    for e in edges(r):
        for k in range(1, int(h * split / .6) + 1): y = min(k * .6, h * split); v.panel("Frame", e, 0, e.L, y - .012, y, .03)
        for k in range(int(e.L / 1.2)): v.panel("Frame", e, .6 + k * 1.2, .615 + k * 1.2, 0, h * split, .03)
    v.flat("Ashlar", u, h * split); v.moulding("Band", r, [(-.2, h), (.18, h), (.18, h + .16), (-.2, h + .16)]); v.flat("Band", offset(r, -.2), h + .16)
vent(-275.4, .5, 2.4, 6.6, 4.6); vent(-198.8, .5, 2, 6, 2.4, split=.18); vent(148.6, .5, 4, 6, 3.9)
for i in range(3): vent(134.2, 16.4 + i * 6.6, 2.8, 2.8, 3.7, split=.72)
bx = rect(115, 123.4, -3, 4); BODIES.append(bx)
for x, z in ((221.6, -4), (221.6, -8)): v.wall("Frame", obb(x, z, .16, .16), 0, 5)
v.block("Frame", 221.5, 221.7, 4.8, 5, -8.1, -3.9, True)

# ---- larger pavilions traced from the plan --------------------------------------------------------------------------
def mall(x0, x1, z0, z1, ys, faces, l=None, slats=4, over=1.6, h=1.2):
    r = rect(x0, x1, z0, z1); w = offset(r, -over); body(w, ys)
    for (x, z), k in zip((((x0 + x1) / 2, z1), ((x0 + x1) / 2, z0), (x0, (z0 + z1) / 2), (x1, (z0 + z1) / 2)), faces): face(nearest(edges(w), x, z), k, ys)
    eave(w, ys, over, h)
    if l:
        s = (l[1] - l[0]) / slats
        for i in range(slats): v.prism("WallW", rect(l[0] + (i + .2) * s, l[0] + (i + .8) * s, z0 + 1, z1 - 1), ys + h - .16, ys + h + .3)
mall(-173.6, -143.8, -36.4, -15.4, 4.4, ("PTGGGDGTPWWGTGP", "PLSPGGPLSPP", "PGTGGP", "PGGLP"), (-161.5, -150)); mall(-182.4, -169, -56.4, -43, 3.8, ("PTGDP", "PGGP", "PLSP", "PGTP"))
mall(207, 225.6, -26.6, -8.2, 6.6, ("T1.2G2D1.4W2G1.4T", "PLSPGP", "T.8G2W1.4P", "PGGP"), None)
mall(192.6, 225.2, 8.9, 35.6, 7.4, ("PLSPPGGPLP", "T4D1.4G1.6W5G1.2G2D1.6P.8", "LPPG2T1.4", "PGGTPP"), (199.6, 209.6), over=.55)
e = nearest(edges(rect(192.6, 225.2, 8.9, 35.6)), 209, 8.9); o = e.L - (218.6 - 192.6) if e.p[0] > e.q[0] else 218.6 - 192.6      # lower canopy over the last bay
v.rib("Fascia", e, max(0, o - 6.4), min(e.L, o + 6.4), 4, 4.45, -.6, 1.2, "flrtb"); v.rib("Band", e, max(0, o - 6.45), min(e.L, o + 6.45), 4.12, 4.26, 0, 1.24, "flr")
# long covered ramp west of the Ziraat podium: blank pale wall to the street
r = rect(-181, -157.4, 14.6, 54); body(r, 4.7)
for e in edges(r): face(e, "PPPP" if e.L < 30 else "PPPPPPP", 4.7); v.rib("Fascia", e, 0, e.L, 4.55, 4.95, -.3, .08, "ftbk")
v.flat("Roof", r, 4.7); v.block("Louvre", -157.4, -153, 0, 3.4, 15, 54); [v.block("Fascia", -157.3, -153.1, 3.4, 3.6, z, z + .5) for z in np.arange(16, 53.6, 1.8)]; BODIES.append(rect(-157.4, -153, 15, 54))

# ---- east court -----------------------------------------------------------------------------------------------------
def simple(cx, cz, w, l, yaw, ys, kinds, over=.8, h=.6, led=False):
    kiosk(obb(cx, cz, w, l, yaw), over, ys, [0] + list(kinds), h, led, 0 if cx > 290 else 2)
r = rect(312.6, 320.4, -31.4, -20.6); w = offset(r, -.8); body(w, 4.2)
for e in edges(w): face(e, "W1.5S1.6W1.5" if e.L > 7 else "PWP", 4.2)
eave(w, 4.2, .8, .62, False, bands=0)
for x0 in (317.8, 328, 338.4): r = rect(x0, x0 + 9.2, 18.4, 23.6); w = offset(r, -.6); body(w, 3.1); [face(e, "PGGPGP" if e.L > 5 else "PLP", 3.1) for e in edges(w)]; eave(w, 3.1, .6, .5, False, bands=0)
for z0 in (-8.7, 2.7): r = rect(349.4, 354.8, z0, z0 + 8.6); w = offset(r, -.6); body(w, 3.2); [face(e, "PGPGP" if e.L > 5 else "PGP", 3.2) for e in edges(w)]; eave(w, 3.2, .6, .5, False, bands=0)
r = rect(266.4, 275.4, -31.6, -18); w = offset(r, -.9); body(w, 4)
for x, z, k in ((271, -18, "PLSLT.7P.4"), (271, -31, "PLP"), (266, -25, "P2LP2"), (276, -25, "P3T.6P")): face(nearest(edges(w), x, z), k, 4)
eave(w, 4, .9, .8, False); [v.prism("Louvre", rect(268.6 + i * 2.4, 270.2 + i * 2.4, z, z + 1.6), 4.64, 5) for i in range(2) for z in (-29, -25.6, -22)]
r = obb(392.85, -66.66, 17.4, 26.6, -39.3); body(r, 4.6)                 # plain white parapet box in the olive court
for e in edges(r): face(e, "PPGPPGPP" if e.L > 20 else "PGPGP", 4); v.rib("WallW", e, -.3, e.L + .3, 3.7, 4.75, -.3, .3, "ftbk")
v.flat("Roof", offset(r, -.3), 4.3)
simple(366.6, -49.5, 6.4, 12.4, 0, 3.2, ("PGP", "PLSP", "PGP", "PGGP"), .5); simple(308, 25.4, 3, 3, 45, 2.6, ("P", "S", "P", "L"), .3, .4)
for a in ((-385.5, -36.3, 6.6, 10.8, -45, 3.4), (-375.7, -26.7, 6.6, 11, -47.7, 3.4), (-328.6, -51.5, 10.8, 6.2, -45, 3.2), (-312.2, -67.9, 11, 6.2, -45, 3.2), (-411.5, -63.5, 10.4, 8.2, -45, 3.3), (-368.9, -112.9, 7.4, 5.6, 57, 3.4), (-446.6, -31.2, 3.6, 2.8, -45, 2.6), (*W(-360.8, -281.6), 4.6, 4.6, 45, 2.7), (-384.6, -149.6, 8.2, 13.4, -45, 3.6), (-466.8, -66, 8, 7.4, -45, 3.2), (-477, -65.2, 6, 3.4, -45, 2.8), (12.6, 61, 8, 8.6, 0, 3.8)): simple(*a, ("PGTP", "PLP", "PGGP", "PSP"), .6, .6)


def dome(cx, cz, rad=8.05, yc=1.35):
    """White strapwork shell: ten-petal rosettes in a net of pentagons = Voronoi cells of rosette centres, their petals and evenly spread fillers."""
    from scipy.spatial import SphericalVoronoi
    f = (1 + sqrt(5)) / 2; V = [np.array(p, float) for a in (-1, 1) for b in (-f, f) for p in ((0, a, b), (a, b, 0), (b, 0, a))]; V = [p / np.linalg.norm(p) for p in V]
    ang = np.array(sorted(V, key=lambda p: -p[1])[0]); z_ = np.array([0, 1.0, 0]); ax = np.cross(ang, z_); s, c = np.linalg.norm(ax), ang @ z_; ax = ax / (s or 1); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Q = np.eye(3) + s * K + (1 - c) * K @ K
    V = [Q @ p for p in V]; C = list(V)
    for i in range(12):
        for j in range(i):
            for k in range(j):
                if min(V[i] @ V[j], V[j] @ V[k], V[i] @ V[k]) > .4: q = V[i] + V[j] + V[k]; C.append(q / np.linalg.norm(q))
    fixed = []
    for p in C:                                                       # centre, ten petals, ten pentagons between the petal tips: the cell borders are the straps
        n = min((q for q in C if q @ p < .99), key=lambda q: -(q @ p)); u = n - (n @ p) * p; u /= np.linalg.norm(u); w = np.cross(p, u); fixed.append(p * 1.0)
        for r1, o in ((.168, .5), (.288, 0)):
            for k in range(10): a = (k + o) * tau / 10; fixed.append(p * cos(r1) + (u * cos(a) + w * sin(a)) * sin(r1))
    F_ = np.array(fixed); g = np.random.default_rng(3); S = []
    for _ in range(6000):
        q = g.normal(size=3); q /= np.linalg.norm(q)
        if np.max(F_ @ q) < cos(.09) and all(q @ t < cos(.105) for t in S): S.append(q)
    S = np.array(S)
    for _ in range(12):
        sv = SphericalVoronoi(np.vstack([F_, S])); sv.sort_vertices_of_regions(); S = np.array([(lambda t: t / np.linalg.norm(t))(sv.vertices[r_].mean(0)) for r_ in sv.regions[len(F_):]])
    sv = SphericalVoronoi(np.vstack([F_, S])); sv.sort_vertices_of_regions(); seen = set(); c = np.array([cx, yc, cz]); wd = .15
    door = lambda q: (lambda x, y, z: z > 0 and abs(x) < 3.5 and y < (2.2 + sqrt(max(0, 3.5 ** 2 - x * x)) * .857))(q[0] * rad + .6, q[1] * rad + yc, q[2])
    def cut(p, q, out):                                               # shorten a strap to where it leaves the opening or the ground
        a, b = 0.0, 1.0                                               # p is kept, q is dropped
        for _ in range(12): h = (a + b) / 2; t = p + (q - p) * h; t /= np.linalg.norm(t); a, b = (a, h) if out(t) else (h, b)
        t = p + (q - p) * a; return t / np.linalg.norm(t)
    for i in range(0, len(F_), 21):                                   # the hub of each rosette is a solid ten-pointed star, so that the petals read from afar
        r_ = sv.regions[i]; p = F_[i]; T = [sv.vertices[a] for a in r_]; H_ = [(lambda t: t / np.linalg.norm(t))(p + ((a + b) / 2 - p) * .62) for a, b in zip(T, T[1:] + T[:1])]
        if p[1] * rad + yc < .8 or any(door(t) for t in T): continue
        for k in range(len(T)): _side(v, "Dome", *[tuple(c + rad * t) for t in (p, H_[k - 1], T[k], H_[k])], tuple(c))
    for r_ in sv.regions:
        for a, b in zip(r_, r_[1:] + r_[:1]):
            k = (min(a, b), max(a, b)); p, q = sv.vertices[a], sv.vertices[b]
            if k in seen: continue
            seen.add(k)
            for out in (door, lambda t: t[1] * rad + yc < 0):
                if p is None or out(p) and out(q): p = None; break
                if out(q): q = cut(p, q, out)
                elif out(p): p = cut(q, p, out)
            if p is None or np.linalg.norm(p - q) < .012: continue
            n = p + q; n /= np.linalg.norm(n); s = np.cross(n, q - p); s = s / np.linalg.norm(s) * wd / 2 / rad; O = [c + rad * t for t in (p - s, q - s, q + s, p + s)]; I_ = [c + (rad - .16) * t for t in (p - s, q - s, q + s, p + s)]
            for A_ in ((O[0], O[1], O[2], O[3]), (O[1], O[0], I_[0], I_[1]), (O[3], O[2], I_[2], I_[3])): _side(v, "Dome", *[tuple(t) for t in A_], tuple(c + (rad - .08) * n))
    rows = [[(cx + (rad - .3) * cos(h) * cos(k * tau / 40), yc + (rad - .3) * sin(h), cz + (rad - .3) * cos(h) * sin(k * tau / 40)) for k in range(41)] for h in (-.17, 0, .17, .34, .51, .68, .85, 1.03, 1.25, 1.5)]
    for a, b in zip(rows, rows[1:]):
        for k in range(40):
            q = [a[k], a[k + 1], b[k + 1], b[k]]
            if not any(door((np.array(t) - c) / (rad - .3)) for t in q): _side(v, "DomeGlass", *q, tuple(c))
    # recessed dark entrance behind the round-headed opening
    e = Edge((cx + 3, cz + 5.2), (cx - 4.2, cz + 5.2)); e = e if e.n[1] > 0 else e.flip(); v.panel("DomeGlass", e, 0, e.L, 0, 5.4); face(e, "GDG", 2.75, 0, .8, e.L - .8)
    from scipy.spatial import Voronoi                                 # the same net as a flat screen above and beside the door
    P_ = [(t + .37 * (j % 2) + .17 * sin(9.1 * t + 3 * j), y + .17 * cos(7 * t + j)) for j, y in enumerate(np.arange(-.6, 7, .64)) for t in np.arange(-.8, e.L + .9, .74)]; vo = Voronoi(P_); lim = box(.1, .05, e.L - .1, 5.4).difference(box(e.L / 2 - 1.15, 0, e.L / 2 + 1.15, 2.75))
    for a, b in vo.ridge_vertices:
        if min(a, b) < 0: continue
        for l in (lambda g_: getattr(g_, "geoms", [g_]))(LineString([vo.vertices[a], vo.vertices[b]]).intersection(lim)):
            if l.length < .05 or l.geom_type != "LineString": continue
            (a0, b0), (a1, b1) = l.coords[0], l.coords[-1]; L_ = l.length; n0, n1 = -(b1 - b0) / L_ * .05, (a1 - a0) / L_ * .05; v.quad("Dome", e.at(a0 + n0, b0 + n1, .14), e.at(a1 + n0, b1 + n1, .14), e.at(a1 - n0, b1 - n1, .14), e.at(a0 - n0, b0 - n1, .14))
    arch = [(cx - .6 + cos(a) * 3.5, 2.2 + sin(a) * 3.0) for a in np.linspace(0, pi, 11)]; arch = [(cx + 2.9, 0)] + arch + [(cx - 4.1, 0)]
    pts = [(x, y, cz + sqrt(max(0, rad ** 2 - (x - cx) ** 2 - (y - yc) ** 2)) + .05) for x, y in arch]; back = [(x, y, cz + 5.2) for x, y in arch]
    for a, b, c_, d in zip(pts, pts[1:], back[1:], back): v.beam("Dome", a, b, .3, .3, False); v.quad("Dome", a, b, c_, d); v.quad("Dome", d, c_, b, a)
    [v.collider(obb(cx + cos(a) * rad * .92, cz + sin(a) * rad * .92, 1, 3.8, degrees(a)), 0, 6) for a in np.arange(14) * tau / 14 if not (.25 * pi < a < .78 * pi)]; BODIES.append(circle(cx, cz, rad + .4, 12))
dome(355, -55.5)
v.block("Fascia", 355.6, 360.4, 0, .5, -66, -63.4)

planter(119.2, AX, 0, 8, 1.05, False, False, 6.6); m.tree("Magnolia", 117.1, .95, AX, 1); m.tree("Magnolia", 121.3, .95, AX, 1.05); mass("Hedge", R(115.6, 122.8, -2.4, -1.4), .45, .95, step=1.6); mass("Hedge", R(115.6, 122.8, 2.4, 3.4), .45, .95, step=1.6)
plant_rest(); furnish(); pits(); [lay_clumps(*c) for c in CLUMPS]
# the walkable deck, cut into simple pieces at the edges of the openings
solid = deck.difference(unary_union([PODS] + [p for p in sky_holes] + [Polygon(SUNK)] + COURTS + [p for p, _ in POOLS] + [p for p, _ in ESC]))
def pieces(g, d=0):
    for p in polys(g):
        if not p.interiors or d > 9: m.collider(ring_of(p.simplify(.05)), -.6, 0); continue
        h = max(p.interiors, key=lambda i: Polygon(i).area).centroid; x0, z0, x1, z1 = p.bounds; a, b = (box(x0, z0, h.x, z1), box(h.x, z0, x1, z1)) if x1 - x0 > z1 - z0 else (box(x0, z0, x1, h.y), box(x0, h.y, x1, z1)); pieces(p.intersection(a), d + 1); pieces(p.intersection(b), d + 1)
pieces(solid)
if __name__ == "__main__":
    json.dump([(k, [list(map(list, p.exterior.coords))] + [list(map(list, i.coords)) for i in p.interiors]) for k, p in SHOW], open(os.path.expanduser("~/.cache/ifm-video/build/plaza/show.json"), "w")) if "--show" in sys.argv else None
    m.export(); v.export()
