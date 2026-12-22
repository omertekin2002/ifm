"""North-east and east side between the plaza deck and the ring-road pavement: "GroundN" (Z < 0, X -330..230) and "GroundE"
(X 230 round the east end to X 300 on the south side).
Plan: satellite mosaic (as built; the architects' plan is 6-8 m off between H and CBRT), Street View ne-01..21, east-02..25.
Surfaces, planting and furniture come from GroundSW, so both sides share one hand.
Run: ~/.cache/ifm-dem/venv/bin/python assets/models/GroundNE.py [N|E]"""
import inspect, random, re
import GroundSW as sw
from GroundSW import *
from ornament import strap, frieze, cracked
from City import terrain

S = lambda x0, x1, z0, z1: box(min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))
P = lambda *p: Polygon(p).buffer(0)
rnd = random.Random(3)


def inner(x):
    """How far in from the plot line the ground has reached the lower level of the buildings."""
    return float(np.interp(x, [-330, -140, -120, -96, -72], [50, 50, 40, 18, 5]))


def gn(x, z):
    """North side: pavement level at the plot line, 6.9 m below the plaza further in, never below the terrain."""
    d = CAMPUS.exterior.distance(Point(x, z)); g = lerp(pave(x, z), -6.9, min(1, max(0, d - 2) / inner(x)))
    return max(g, terrain(x, z) + .14) if x < 125 else g


# ---- open cuts: garage ramps that sink below the terrain model ------------------------------------------------------
# name: x0, x1 (outside of the side walls), z of the upper end, z of the mouth, fall
RAMPS = dict(W=(-258.6, -249.8, -151, -113.6, 2.55), E=(-214.8, -206.2, -151, -113.6, 2.55), KT=(-115.6, -107.4, -138.4, -110.6, 3.2), V=(145.0, 150.8, -141, -117, 3.2))


def rampline(k, z):
    """Floor of a ramp as built (ne-21: the beam over the mouth ends below eye level at the road)."""
    x0, x1, z0, z1, drop = RAMPS[k]; return gn((x0 + x1) / 2, z0) - drop * min(1, max(0, (z - z0) / (z1 - z0)))


def rampfloor(k, z):
    """The same, kept above the terrain as long as that has not been lowered by terrain_cap()."""
    x0, x1, *_ = RAMPS[k]; return max(rampline(k, z), max(terrain(x, z) for x in (x0 + .4, (x0 + x1) / 2, x1 - .4)) + .12)


def terrain_cap(x, z):
    """Highest terrain level these models allow at a grid point (inf where they don't care). For tools/campus/terrain.py: Hh = min(Hh, cap),
    then run GroundNE.py again. The ramps sink to their full depth and the wall behind the viaduct stands free down to the lower road."""
    cap = float("inf")
    for k, (x0, x1, z0, z1, drop) in RAMPS.items():
        if S(x0, x1, z0, z1 + 3).distance(Point(x, z)) < 9: cap = min(cap, rampline(k, z + 6.3) - .5)
    if 124 < x < 440 and z < -90:
        q = Point(x, z); d = CAMPUS.exterior.distance(q) * (-1 if CAMPUS.contains(q) else 1)
        if -12.5 < d < 30: cap = min(cap, lowroad(x) - .5)
    return cap


def lowroad(x):
    """Road and verge under the viaduct (pavement in Roads, further east the terrain at the foot of its slope)."""
    return float(np.interp(x, [118, 126, 160, 197, 215, 235, 300, 349, 400, 430], [-20.5, -23, -24.3, -24.2, -22.2, -21.9, -21.6, -23.4, -28.2, -29.8]))


# ---- pieces both models use ---------------------------------------------------------------------------------------
def colours(m):
    """All colours are declared; the export keeps only those that are used."""
    keys = re.findall(r"(\w+)=\(\"", inspect.getsource(materials)); materials(m, keys)
    M = dict(Kerbwall=("Concrete", (226, 224, 215)), Cap=("SmoothPlastic", (128, 130, 131)), Picket=("Metal", (206, 208, 204)), Mauve=("Metal", (112, 106, 110)), MauveLine=("Metal", (78, 73, 77)), Soffit=("Metal", (122, 124, 128)), WoodSoffit=("WoodPlanks", (92, 69, 53)), Retain=("Concrete", (172, 169, 159)), RetainLine=("SmoothPlastic", (136, 133, 125)),
             Olive=("Metal", (106, 109, 100)), Orange=("Wood", (170, 92, 48)), Panel=("SmoothPlastic", (212, 210, 204)), Louvre=("Metal", (122, 126, 132)), LouvreDark=("Metal", (62, 65, 70)), PaleGreen=("Metal", (172, 184, 168)), Taupe=("Concrete", (138, 124, 114)), Gravel=("Pebble", (158, 150, 136)), Amber=("SmoothPlastic", (246, 152, 44)), Coping=("Metal", (154, 138, 136)), Earth=("Sand", (200, 186, 160)), EarthDark=("Sand", (188, 173, 146)), Blade=("Metal", (152, 156, 160)), RoofGlass=("Glass", (95, 100, 100)), SkyPane=("Glass", (170, 184, 190)), Sage=("LeafyGrass", (124, 130, 98)), Honey=("Limestone", (205, 190, 162)),
             Straw=("LeafyGrass", (150, 136, 88)), GreenFence=("Metal", (32, 72, 56)), ShopGlass=("Glass", (58, 66, 70)), SlatPale=("SmoothPlastic", (206, 198, 188)), SlatMauve=("SmoothPlastic", (146, 124, 120)), RoofGrey=("Concrete", (156, 158, 160)), Water=("Glass", (72, 128, 146)), OrangeSign=("SmoothPlastic", (238, 96, 40)), Yellow=("SmoothPlastic", (236, 178, 48)))
    for k, (mat, c) in M.items(): m.mat(k, mat, c, smooth=50 if k in ("Sage", "Straw") else 0)
    m.mats["ShopGlass"]["reflectance"] = .14


def two(m, key, a, b, y0a, y1a, y0b, y1b):
    """Upright sheet between two plan points, seen from both sides."""
    q = ((a[0], y0a, a[1]), (a[0], y1a, a[1]), (b[0], y1b, b[1]), (b[0], y0b, b[1])); m.quad(key, *q); m.quad(key, *q[::-1])


def outline(p, q, d=0.0):
    """Stretch of the plot line from the point nearest p to the point nearest q, the shorter way round, outside on its outward side."""
    c = CAMPUS.buffer(-d, join_style=2).exterior if d else CAMPUS.exterior; a, b = c.project(Point(p)), c.project(Point(q)); L = c.length
    if abs(b - a) > L / 2: a, b = (a, b - L) if b > a else (a - L, b)
    n = [x for x in sorted({a, b, *[s + k * L for s in (c.project(Point(v)) for v in c.coords) for k in (-1, 0, 1)]}) if min(a, b) <= x <= max(a, b)]
    pts = [c.interpolate(x % L).coords[0] for x in n]; i = len(pts) // 2; e = Edge(pts[i - 1], pts[i]); t = e.at(e.L / 2, 0, .5)
    return pts if not CAMPUS.contains(Point(t[0], t[2])) else pts[::-1]


def kerbwall(m, path, level, sec=7.0, h=.62, fence=1.5, w=.3, tail=.5, collide_=True):
    """White rendered wall with a dark cap that steps down with the road, and the pale picket fence on it.
    Every section is level: h above the pavement at its upper end."""
    L = LineString(path); n = max(1, round(L.length / sec)); V = [L.project(Point(p)) for p in path]; V[-1] = L.length; tops = []
    for i in range(n):
        s0, s1 = L.length * i / n, L.length * (i + 1) / n; ss = [s0] + [v for v in V if s0 + .05 < v < s1 - .05] + [s1]; q = [L.interpolate(s).coords[0] for s in ss]; top = max(level(*q[0]), level(*q[-1])) + h; tops.append(top)
        lo = lambda x, z: level(x, z) - tail; wall(m, "Kerbwall", q, w, lo, top, "Cap", .03, .07)
        e = [Edge(a, b) for a, b in zip(q, q[1:])]
        for a, b in zip(q, q[1:]):
            c = Edge(a, b).shifted(-w / 2); y = top + .07
            for r in (.26, fence - .32):                              # two flat rails
                two(m, "Picket", c.plan(0), c.plan(c.L), y + r - .025, y + r + .025, y + r - .025, y + r + .025)
            k = max(1, round(c.L / .175)); post = max(1, round(c.L / 2.3)); P_ = {round(k * j / post) for j in range(post + 1)}
            for j in range(k + 1):
                t = c.L * j / k; f = .045 if j in P_ else .026; o = .03 if j in P_ else 0; hh = fence + (.12 if j in P_ else 0)
                if j == 0 and i: continue
                for s in ((o, 1), (-o, -1)):
                    A = [c.at(t - f, y, s[0]), c.at(t - f, y + hh, s[0]), c.at(t + f, y + hh - .07, s[0]), c.at(t + f, y, s[0])]; m.quad("Picket", *(A if s[1] > 0 else A[::-1]))
            if collide_: d, g = shifted([a, b], -w); m.collider([a, b, g, d], round(min(level(*a), level(*b)) - tail, 2), round(top + .07 + fence, 2))
    for i in range(n - 1):                                             # dark return of the cap at every step
        s = L.length * (i + 1) / n; hi, lo = max(tops[i], tops[i + 1]), min(tops[i], tops[i + 1])
        if hi - lo < .05: continue
        a, b = L.interpolate(max(0, s - .06)).coords[0], L.interpolate(min(L.length, s + .06)).coords[0]; e = Edge(a, b); e = e.shifted(.035); m.rib("Cap", e, 0, e.L, lo, hi + .07, -w - .07, 0, "flrk")


def louvrebox(m, ring, y, h, frame="Louvre", back="LouvreDark", step=.2, cap=.35, plinth=.25, blade=None):
    """Plant or vent box: horizontal blades between corner posts under an overhanging flat cap."""
    blade = blade or ("Blade" if frame == "Louvre" else frame)
    m.wall(back, offset(ring, -.08), y, y + h - .2); m.prism(frame, offset(ring, .02), y - .4, y + plinth)
    for e in edges(ring):
        for t in (0, e.L - .18): m.rib(frame, e, t, t + .18, y + plinth, y + h - .2, -.1, .02, "flr")
        k = max(1, int((h - .2 - plinth) / step))
        for i in range(k):
            a = y + plinth + (h - .2 - plinth) * i / k; q = [e.at(.18, a + step * .62, -.07), e.at(e.L - .18, a + step * .62, -.07), e.at(e.L - .18, a + step * .12, .01), e.at(.18, a + step * .12, .01)]; m.quad(blade, *q)
    m.prism(frame, offset(ring, cap), y + h - .2, y + h, bottom=True); m.collider(ring, y - .3, y + h)


def pavilion(m, ring, y, h, fins=(), glass=(), doors=(), posts=(), step=2.6):
    """Garden building of the north side: pale panels, groups of orange timber fins, deep olive-grey fascia that leans out.
    Faces are named by compass in the campus frame: n toward the road (-Z), s, e (+X), w. t runs right to left seen from outside."""
    m.wall("Panel", ring, y - .6, y + h - .9); E = edges(ring); c = Polygon(ring).centroid; FACE_ = {k: nearest(E, c.x + a * 99, c.y + b * 99) for k, a, b in (("n", 0, -1), ("s", 0, 1), ("e", 1, 0), ("w", -1, 0))}
    def face(k, a, b):
        e = FACE_[k]
        if a < -.01 or b > e.L + .01: raise ValueError(f"pavilion at {c.x:.0f},{c.y:.0f}: {a:.1f}..{b:.1f} lies beyond face {k} ({e.L:.1f} m)")
        return e
    for i, e in enumerate(E):
        for t in bays(e.L, step)[1:-1]: m.panel("Pale", e, t - .015, t + .015, y, y + h - .9, .012)
        for t in (0, e.L - .5): m.rib("Olive", e, t, t + .5, y - .5, y + h - .9, 0, .06, "flr")
        m.rib("Olive", e, 0, e.L, y - .5, y + .16, 0, .05, "ft")
    for k, t in fins:
        e = face(k, t, t + 1)
        for q in range(3): m.rib("Orange", e, t + q * .42, t + q * .42 + .16, y + .16, y + h - .9, 0, .16, "flr")
    for k, t in posts: m.rib("Orange", face(k, t, t + .16), t, t + .16, y + .16, y + h - .9, 0, .2, "flr")
    for k, a, b in glass:
        e = face(k, a, b); m.panel("HutGlass", e, a, b, y + 1, y + h - 1.15, .03); m.rib("Pole", e, a - .06, b + .06, y + .94, y + 1, 0, .07, "ftb")
        for t in np.linspace(a, b, max(2, round((b - a) / 1.1)) + 1): m.rib("Pole", e, t - .03, t + .03, y + 1, y + h - 1.15, .03, .07, "flr")
    for k, t in doors: m.rib("Pole", face(k, t - .55, t + .55), t - .55, t + .55, y, y + 2.2, 0, .04, "flrt")
    r = y + h - .9
    m.moulding("Olive", ring, [(-.05, r - .02), (.35, r), (.75, r + .5), (.75, r + .9), (.45, r + .9)]); m.flat("RoofGrey", offset(ring, .46), r + .82)
    m.collider(ring, y - .5, y + h)


def boxes(m, x, z, y, yaw=0, w=1.5, h=.9, kind="Slim", scale=.9):
    """Square off-white concrete planter with a young tree and low planting."""
    r = obb(x, z, w, w, yaw); m.loft("Panel", [(y - .15, offset(r, -.04)), (y + h, r)], top=False); m.flat("Panel", r, y + h, True, [offset(r, -.09)[::-1]]); m.flat("Hedge", offset(r, -.09), y + h - .05); m.tree(kind, x, y + h - .06, z, scale); m.collider(r, y - .1, y + h)


def studs(m, path, level, step=1.6, h=.5):
    """Truncated stone bollards."""
    for x, z, *_ in along(path, step): y = level(x, z); r = obb(x, z, .34, .34); m.loft("Panel", [(y - .03, r), (y + h, offset(r, -.06))])


def grass(m, poly, level, pitch=.85, keys=("Sage", "Sage", "Straw", "Hedge"), h=.6, seed=9, n=5, base=0.0):
    """Loose bed of ornamental grasses and low shrubs."""
    for i, (x, z) in enumerate(scatter(poly, pitch, seed, .2)):
        k = keys[(i * 7 + int(x)) % len(keys)]; y = level(x, z) + base
        if k == "Hedge": bush(m, k, x, y, z, .34, .5, i, 6, 3, .16)
        else: tuft(m, k, x, y, z, .42, h, i, n)


def slats(m, e, t0, t1, y0, y1, d=0.0, pitch=.44):
    """Shopfront pier of alternating pale and mauve upright slats (blocks K, L, A)."""
    n = max(2, round((t1 - t0) / pitch)); p = (t1 - t0) / n; m.panel("SlatMauve", e, t0, t1, y0, y1, d)
    for i in range(n): m.rib("SlatPale", e, t0 + (i + .2) * p, t0 + (i + .72) * p, y0, y1, d, d + .13, "flr")


def shop(m, e, t0, t1, y0, y1, d=0.0, head=.95):
    """Glazing with a lattice strip above, five or six lights."""
    m.panel("ShopGlass", e, t0, t1, y0, y1 - head, d); m.panel("Void", e, t0, t1, y1 - head, y1, d); cracked(m, "SlatPale", e, t0 + .05, t1 - .05, y1 - head + .05, y1 - .05, d + .03, .42, .055, 4)
    for t in np.linspace(t0, t1, max(2, round((t1 - t0) / 1.25)) + 1): m.rib("Pole", e, t - .035, t + .035, y0, y1 - head, d, d + .08, "flr")
    for y in (y0 + (y1 - head - y0) * .7, y1 - head): m.rib("Pole", e, t0, t1, y - .035, y + .035, d, d + .08, "ftb")


def deck_edge(m, path, y0=-2.2, y1=.0, key="Mauve", joint=2.4, glass=1.05, inner_=.35):
    """Charcoal-mauve metal fascia of the plaza deck, faintly leaning out, dark open joints, frameless glass on top."""
    out, back = shifted(path, .12), shifted(path, -inner_)
    for a, b, c, d in zip(out, out[1:], path, path[1:]):
        m.quad(key, (c[0], y0, c[1]), (a[0], y1 - .5, a[1]), (b[0], y1 - .5, b[1]), (d[0], y0, d[1])); m.quad(key, (a[0], y1 - .5, a[1]), (a[0], y1 + .12, a[1]), (b[0], y1 + .12, b[1]), (b[0], y1 - .5, b[1]))
        e = Edge(c, d)
        for t in bays(e.L, joint)[:-1]:
            if t: m.quad("MauveLine", e.at(t - .02, y0, .015), e.at(t - .02, y1 - .5, .135), e.at(t + .02, y1 - .5, .135), e.at(t + .02, y0, .015)); m.panel("MauveLine", e, t - .02, t + .02, y1 - .5, y1 + .12, .135)
    for i in range(len(path) - 1):
        a, b, c, d = out[i], out[i + 1], back[i + 1], back[i]; m.quad(key, *[(p[0], y1 + .12, p[1]) for p in (a, d, c, b)]); m.quad(key, (c[0], y1, c[1]), (c[0], y1 + .12, c[1]), (d[0], y1 + .12, d[1]), (d[0], y1, d[1]))
    foot = shifted(path, -.45)                                         # return of the fascia, closes the joint to the soffit
    for a, b, c, d in zip(path, path[1:], foot[1:], foot): m.poly(key, [(p[0], y0, p[1]) for p in (a, b, c, d)], False)
    if glass: rail(m, shifted(path, -.12), lambda x, z: y1 + .12, glass)
    for a, b in zip(path, path[1:]): d = shifted([a, b], -inner_); m.collider([a, b, d[1], d[0]], y0, round(y1 + .12 + glass, 2))




# ======================================================================================================================
# GroundN: H's gravel plot, garage gardens, glazed terrace and street under the plaza, KT court, Halk and Vakif forecourts
# ======================================================================================================================
TERRACE = P((-185.5, -162.4), (-170.2, -162.4), (-171.6, -98.5), (-134.5, -98.5), (-134.5, -72.6), (-140.6, -72.6), (-140.6, -93.15), (-177.2, -93.15), (-177.2, -88.56), (-185.5, -88.56))      # deck level beyond the drawn edge, as built
ROOFS = [rect(-185.2, -170.0, -163.2, -137.9), rect(-185.2, -170.4, -137.3, -113)]
STREET = [(-155.6, -150.5), (-149.2, -142)]                          # asphalt left and right of the median, at the gate


def ramp_cut(m, G, k, g, signs=("", "")):
    """Open garage ramp: white side walls under a mauve coping with a glass balustrade, the mouth at the deep end under a mauve beam."""
    x0, x1, z0, z1, _ = RAMPS[k]; xm, w = (x0 + x1) / 2, .45; fl = lambda z: rampfloor(k, z); a, b = g(xm, z0) + .75, g(xm, z1) + .2; top = lambda x, z: lerp(a, b, (z - z0) / (z1 - z0)); zs = list(np.linspace(z0, z1, 9)); G.cut(S(x0, x1, z0, z1 + 1.7))
    for i, (u, v) in enumerate(zip(zs, zs[1:])):
        if i == 0: m.poly("Precast", [(x, g(xm, z0) - (.02 if z < z0 else .0), z) for x, z in rect(x0 + w, x1 - w, z0 - .3, z0)], True)      # laps under the drive
        m.poly("Precast", [(x0 + w, fl(u), u), (x1 - w, fl(u), u), (x1 - w, fl(v), v), (x0 + w, fl(v), v)], True); m.collider(rect(x0 + w, x1 - w, u, v), round(min(fl(u), fl(v)) - .4, 2), round((fl(u) + fl(v)) / 2, 2))
    for x, s in ((x0, 1), (x1, -1)):
        q = [(x + s * w, z) for z in zs]; o = [(x, z0), (x, z1 + 1.7)]; t = lambda x_, z: top(0, min(z, z1)); sheet(m, "Panel", toward(q, s, 0), lambda x_, z: fl(z) - .3, lambda x_, z: t(0, z) - .5); sheet(m, "Coping", toward([q[0], q[-1]], s, 0), lambda x_, z: t(0, z) - .55, t, .04)
        sheet(m, "Panel", toward(o, -s, 0), lambda x_, z: g(x, z) - .4, lambda x_, z: t(0, z) - .25); sheet(m, "Coping", toward([o[0], (x, z1)], -s, 0), lambda x_, z: t(0, z) - .3, t, .04); sheet(m, "Panel", toward([(x, z1), o[1]], -s, 0), b - .3, b)
        m.poly("Coping", [(p, top(0, z), z) for p, z in ((x - s * .04, z0 - .02), (x + s * (w + .04), z0 - .02), (x + s * (w + .04), z1), (x - s * .04, z1))], True)
        e = Edge(*toward([(x, z0), (x + s * w, z0)], 0, -1)); m.panel("Panel", e, 0, e.L, a - 1.6, a - .5); m.panel("Coping", e, -.04, e.L + .04, a - .55, a, .02)
        rail(m, [(x + s * w / 2, z0 + .1), (x + s * w / 2, z1 + .3)], lambda x_, z: t(0, z), .95); m.collider(rect(min(x, x + s * w), max(x, x + s * w), z0, z1), round(fl(z1) - .4, 2), round(b + .9, 2))
    e = Edge(*toward([(x0 + w, z1), (x1 - w, z1)], 0, -1)); y1 = fl(z1); lo = rampline(k, z1) + 2.35; m.rib("Coping", e, 0, e.L, lo, b, 0, .2, "ftb"); m.panel("MauveLine", e, 0, e.L, b - .52, b - .49, .212)
    m.flat("Panel", rect(x0, x1, z1, z1 + 1.7), b); m.panel("Panel", Edge(*toward([(x0, z1 + 1.7), (x1, z1 + 1.7)], 0, 1)), 0, x1 - x0, g(xm, z1 + 1.7) - .4, b); rail(m, [(x0 + w / 2, z1 + .3), (x1 - w / 2, z1 + .3)], lambda x, z: b, .95); m.collider(rect(x0, x1, z1, z1 + 1.7), round(max(lo, y1), 2), round(b + .9, 2))
    if lo - y1 > .3:
        m.panel("Void", e, 0, e.L, y1 - .4, lo, -5); m.poly("Shade", [(x, lo + .01, z) for x, z in rect(x0 + w, x1 - w, z1, z1 + 5)], False); m.poly("Precast", [(x, y1 - .1 * (z > z1), z) for x, z in rect(x0 + w, x1 - w, z1, z1 + 5)], True)
        for x, s in ((x0 + w, 1), (x1 - w, -1)): sheet(m, "LouvreDark", toward([(x, z1), (x, z1 + 5)], s, 0), y1 - .4, lo)
        for x in (lerp(x0, x1, .3), lerp(x0, x1, .7)): m.flat("Lit", rect(x - .06, x + .06, z1 + .6, z1 + 2.4), lo - .02, False)
    for f, t in zip((.27, .73), signs):                                # f from the right-hand (west) end, seen from the road
        if t: q = lerp(x0, x1, f); tt = abs(q - e.p[0]); m.rib("Olive", e, tt - 1.3, tt + 1.3, b - .98, b - .56, .2, .26, "flrtb"); m.sign(e, tt, b - .77, .28, 2.4, .36, t, (246, 244, 238))


def barriers(m, G, g, x0, x1, z):
    """Kerbed lane islands before a garage ramp, each with an orange cabinet, its raised white boom and two dark signal posts (ne-21)."""
    for x in ((x0 + x1) / 2, x1 - .55):
        r = S(x - .42, x + .42, z - 2.6, z).buffer(-.2).buffer(.2); G.rim("Granite", r, .14, .16); G.lay("Slab", r, .15); y = g(x, z - 1) + .15
        m.prism("Amber", obb(x - .12, z - .7, .42, .42), y, y + 1.2); m.flat("White", obb(x - .12, z - .7, .3, .3), y + 1.215); m.collider(obb(x, z - .7, .5, .5), y, y + 1.2)
        for i in range(7): p, q = (.95 + i * .5), (.95 + (i + 1) * .5); m.beam("Red" if i in (2, 5) else "White", (x - .38 - p * .06, y + p, z - .72), (x - .38 - q * .06, y + q, z - .72), .1, .05, i == 6)
        for dx, dz, hh in ((.27, -1.2, 1.5), (.27, -1.95, 1.9)): m.prism("Pole", obb(x + dx, z + dz, .13, .13), y, y + hh); m.prism("Pole", obb(x + dx, z + dz - .1, .24, .2), y + hh - .1, y + hh + .28, bottom=True)


def planttower(m, x, z, y, w=1.85, h=3.35):
    """Slim dark plant tower with louvred fields and a shallow hipped cap (ne-10)."""
    r = obb(x, z, w, w); m.wall("Navy", r, y - .3, y + h - .2); m.prism("Granite", offset(r, .05), y - .3, y + .1); m.moulding("Navy", r, [(-.05, y + h - .22), (.2, y + h - .2), (.22, y + h - .02)]); m.collider(r, y - .3, y + h)
    for a, b in zip(*[iter([p for q in zip(offset(r, .22), offset(r, .22)[1:] + offset(r, .22)[:1]) for p in q])] * 2): m.tri("Navy", (a[0], y + h - .02, a[1]), (x, y + h + .22, z), (b[0], y + h - .02, b[1]))
    for e in edges(r):
        m.panel("Void", e, .3, w - .3, y + 1.3, y + h - .5, .012); [m.quad("LouvreDark", e.at(.3, a, .06), e.at(.3, a + .1, .015), e.at(w - .3, a + .1, .015), e.at(w - .3, a, .06)) for a in np.arange(y + 1.34, y + h - .55, .16)]
        for t in (.22, w - .3): m.rib("Pole", e, t, t + .08, y + 1.22, y + h - .42, 0, .08, "flr")
        for q in (y + .45, y + .85): m.panel("Pole", e, 0, w, q, q + .025, .012)


def greenroof(m, ring, y, over=1.6, th=.16):
    """Thin pale-green metal slab with a soffit that rises to a knife edge (Kuveyt Türk gate)."""
    m.moulding("PaleGreen", ring, [(-.1, y - .35), (over, y - .02), (over, y + th), (over - .1, y + th)]); m.flat("PaleGreen", offset(ring, over - .1), y + th)


def yscreen(m, e, t0, t1, y0, y1, d):
    """Row of small Y-shaped fins, the motif of Kuveyt Türk's façade."""
    n = max(3, round((t1 - t0) / .42)); p = (t1 - t0) / n; ym = lerp(y0, y1, .52)
    for i in range(n):
        t = t0 + (i + .5) * p; m.rib("White", e, t - .03, t + .03, y0, ym, d, d + .07, "flr")
        for s in (-1, 1): strap(m, "White", e, (t, ym - .02), (t + s * p / 2, y1), .055, d + .07)


def terrace(m, g):
    """Pergola terrace level with the plaza and the street that dives under it."""
    T = Site(m, TERRACE, lambda x, z: 0.0)
    for r in (S(-171.4, -134.9, -98.1, -93.2),): T.lay("Grass", r, .06, "Granite")
    q = T.lay("Cream", S(-190, -170, -113, -70)); joints(m, q.buffer(-.05), lambda x, z: 0, (3.2, 1.6)); q = T.fill("Slab"); joints(m, q.buffer(-.05), lambda x, z: 0, (3, 3))
    W = [(-185.5, -88.56), (-185.5, -162.4), (-170.2, -162.4), (-171.6, -98.5), (-134.5, -98.5), (-134.5, -72.6)]
    lo = lambda x, z: g(x, z) - .5
    for a, b, dx, dz in ((W[0], W[1], -1, 0), (W[1], W[2], 0, -1), (W[2], W[3], 1, 0)):
        p = toward(dens([a, b], 6), dx, dz); sheet(m, "Precast", p, lo, 0); e = Edge(*toward([a, b], dx, dz)); m.rib("Panel", e, -.1, e.L + .1, -.55, .16, -.3, .12, "ftbklr"); rail(m, shifted([e.p, e.q], -.1), lambda x, z: .16, 1.0); m.collider([e.p, e.q, e.plan(e.L, -.3), e.plan(0, -.3)], -9.5, 1.15)
        for t in bays(e.L, 6)[1:-1]: x, z = e.plan(t); m.panel("Pale", e, t - .02, t + .02, lo(x, z), -.55, .012)
        for y in (-2.4, -4.4): m.panel("Pale", e, 0, e.L, y - .015, y + .015, .012)
    # shop storey of the terrace toward the street: grey piers, mauve panels, dark glass under a pale ledge
    e = Edge(*toward([W[2], W[3]], 1, 0)); t = lambda z: abs(z - (e.p[1])) / abs(e.q[1] - e.p[1]) * e.L
    for i, (a, b) in enumerate(zip(*[iter([-152, -147, -145, -139, -137, -130, -128, -121, -119, -112, -110, -103])] * 2)):
        u, v = sorted((t(a), t(b))); y0 = g(-168, (a + b) / 2) + .02
        if i % 3 == 1: m.rib("Mauve", e, u, v, y0, -2.6, 0, .06, "flrt")
        else: m.rib("Panel", e, u - .25, v + .25, y0, -2.35, 0, .1, "flrt"); shop(m, e, u, v, y0, -2.6, .12, .6)
    # deck edge over the street: white fascia with a planted upstand
    f = toward([W[3], W[4]], 0, -1); e = Edge(*f); m.rib("Panel", e, 0, e.L, -1.7, .45, -.4, .15, "ftbk")
    for t_ in bays(e.L, 3.1)[1:-1]: m.panel("Pale", e, t_ - .02, t_ + .02, -1.7, .45, .165)
    rail(m, shifted([e.p, e.q], -.2), lambda x, z: .45, .9); m.collider([e.p, e.q, e.plan(e.L, -.4), e.plan(0, -.4)], -1.7, 1.35); hedge(m, "Hedge", [(-170.6, -97.2), (-135.4, -97.2)], .8, .7, lambda x, z: .06, 4)
    # inside: side walls, soffit, round columns, black end toward the open court
    cave = P((-171.6, -98.5), (-134.5, -98.5), (-134.5, -80.4), (-171.6, -80.4)); m.flat("Shade", ringof(cave.exterior), -1.72, False)
    for a, b, dx, dz, k in (((-171.6, -98.5), (-171.6, -80.4), 1, 0, "Precast"), ((-134.5, -98.5), (-134.5, -80.4), -1, 0, "Precast"), ((-171.6, -80.4), (-134.5, -80.4), 0, -1, "Void")): sheet(m, k, toward([a, b], dx, dz), -7.4, -1.7)
    for x in (-163.8, -141.2):
        for z in (-95.5, -88.5): m.wall("Column", circle(x, z, .55, 12), -7, -1.72)
    soffit_lights(m, cave, -1.74, 14, 5, yaw=90)
    # east wall of the terrace corner toward the Kuveyt Türk garden
    e = Edge(*toward([W[4], W[5]], 1, 0)); m.panel("Precast", e, 0, e.L, -7.6, 0); m.rib("Panel", e, 0, e.L, -.5, .16, -.3, .1, "ftbk"); rail(m, shifted([e.p, e.q], -.1), lambda x, z: .16, 1.0); m.collider([e.p, e.q, e.plan(e.L, -.3), e.plan(0, -.3)], -7.4, 1.15)
    e = Edge(*toward([(-190.52, -88.56), (-185.5, -88.56)], 0, -1)); m.panel("Precast", e, 0, e.L, -7.6, 0); m.rib("Panel", e, 0, e.L, -.5, .16, -.3, .1, "ftbk"); rail(m, shifted([e.p, e.q], -.1), lambda x, z: .16, 1.0)
    e = Edge(*toward([(-190.52, -88.56), (-190.52, -76.6)], -1, 0)); m.panel("Precast", e, 0, e.L, -7.6, 0); m.rib("Panel", e, 0, e.L, -.5, .16, -.3, .1, "ftbk"); rail(m, shifted([e.p, e.q], -.1), lambda x, z: .16, 1.0)
    m.collider(rect(-185.5, -171, -162.4, -88.6), -.5, 0); m.collider(rect(-171, -134.5, -98.5, -93.1), -.5, 0); m.collider(rect(-140.6, -134.5, -93.2, -72.6), -.5, 0)
    # two long glazed roofs on grey piers
    for k, r in enumerate(ROOFS):
        y = 4.75 - k * .02; x0, x1 = -185.2, -170.2; z0, z1 = min(p[1] for p in r), max(p[1] for p in r); H = []
        rows = np.linspace(z0 + 4, z1 - 4, 8 if k == 0 else 6); rows = [z + (.7 if i % 3 == 0 else -.7 if i % 3 == 2 else 0) for i, z in enumerate(rows)]
        for z in rows:
            for x in (-181.1, -178.7, -176.3, -173.9): H.append(rect(x - .82, x + .82, z - .82, z + .82))
        m.flat("RoofGrey", r, y + .55); m.flat("Olive", r, y, False); m.wall("Olive", r, y, y + .4); m.moulding("White", r, [(0, y + .36), (.14, y + .4), (.14, y + .56), (-.1, y + .56)])
        for h in H: m.flat("RoofGlass", h, y + .585); m.flat("SkyPane", offset(h, -.06), y - .035, False)      # plain dark panes flush in the roof (satellite-11)
        for z in np.linspace(z0 + 2.2, z1 - 2.2, 5 if k == 0 else 5):
            for x in (-183.3, -172.6):
                c = rect(x - .42, x + .42, z - .55, z + .55); m.wall("Render", c, 0, y); m.wall("White", offset(c, .03), y - .62, y - .42); m.collider(c, 0, y)
    for z in (-157, -147.5, -129.5, -119.5): bench = rect(-178.6, -177.6, z - 2, z + 2); m.prism("Slat", bench, .42, .55, bottom=True); m.prism("Granite", offset(bench, -.15), 0, .42, top=False)
    louvrebox(m, rect(-180, -175.4, -112, -107.6), 0, 2.8); louvrebox(m, rect(-175.4, -172.6, -98.4, -96), 0, 1.4)
    for z in (-109, -102, -95.4): boxes(m, -183.4, z, 0, kind="Olive", scale=.85)
    for z in (-104, -91): mast(m, -173.6, z, 0, 5.4, 4, 90)


def precast(m, g):
    """White precast mass between Kuveyt Türk and the Central Bank: garage mouth, planted walk on top, taller block, taupe lodge."""
    lo = lambda x, z: g(x, z) - .5; F0 = -157.4
    # front with the garage mouth, right jamb leaning out
    e = Edge(*toward([(-97, F0), (-81.4, F0)], 0, -1)); T = lambda x: abs(x - e.p[0]); a, b = T(-95.4), T(-86.6); s = 1 if a < b else -1; y0 = lo(-90, F0); ym = -2.7
    m.quad("Precast", *([e.at(T(-97) - s * 2.3, y0, 0), e.at(T(-97), .5, 0), e.at(T(-95.4) + s * .0, .5, 0), e.at(T(-95.4) - s * 1.6, y0, 0)][::s])); m._fix("Precast", 2, (-90, -4, F0 + 5))
    xj = -95.4 - 1.6 * (.5 - ym) / (.5 - y0)      # inner edge of the jamb at the head of the mouth
    m.quad("Precast", (xj, ym, F0), (-95.4, .5, F0), (-81.4, .5, F0), (-81.4, ym, F0)); m._fix("Precast", 2, (-90, -1, F0 + 5)); m.panel("Precast", e, *sorted((T(-86.6), T(-81.4))), y0, ym)
    m.quad("Precast", (-97, y0, F0), (xj, ym, F0), (xj, ym, -155), (-97, y0, -155)); m._fix("Precast", 2, (-99, -5, -156)); m.quad("Shade", (-97, ym, F0), (xj, ym, F0), (xj, ym, -155), (-97, ym, -155)); m._fix("Shade", 2, (-96, 5, -156))
    m.quad("Precast", *[(x, y, z) for x, y, z in ((-99.3, y0, F0), (-97, .5, F0), (-97, .5, -155), (-99.3, y0, -155))]); m._fix("Precast", 2, (-90, -4, -156)); m.quad("Precast", (-99.3, y0, -155), (-97, .5, -155), (-96.9, .5, -155), (-96.9, y0, -155)); m._fix("Precast", 2, (-97.5, -4, -157))
    m.panel("Void", e, *sorted((T(-97), T(-86.6))), y0, ym, -12); m.poly("Shade", [(x, ym, z) for x, z in rect(-97, -86.6, F0, F0 + 12)], False); fy = lambda x, z: max(g(x, F0) + .02 - .3 * (z - F0) / 12, terrain(x, z) + .1)
    for z0, z1 in ((F0 - .2, F0 + 4), (F0 + 4, F0 + 8), (F0 + 8, F0 + 12)):
        for x0, x1 in ((-96.95, -91.8), (-91.8, -86.55)): m.poly("Asphalt", [(x, fy(x, z), z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], True)
    for x, dx in ((-86.6, -1), (-96.9, 1)): sheet(m, "LouvreDark", toward([(x, F0 + (.5 if dx < 0 else 2.4)), (x, F0 + 12)], dx, 0), y0 - 1, ym)
    for x in (-93.2, -90.2, -88.2): m.panel("Lit", e, *sorted((T(x), T(x + .1))), ym - .3, ym - .22, -5)
    for t in (-91.5, -84.5): m.panel("Shade", e, T(t) - .02, T(t) + .02, ym if t < -87 else y0, .5, .013)
    m.panel("Shade", e, *sorted((T(-95.4), T(-81.4))), -1.1, -1.07, .013)
    # west flank toward the drive and the planted top
    w = toward(dens([(-96.95, -155), (-96.95, -73.2)], 8), -1, 0); sheet(m, "Precast", w, lo, .5); e = Edge(w[0], w[-1]); m.rib("Precast", e, 0, e.L, .3, .5, -.4, 0, "tk")
    for t in bays(e.L, 4.1)[1:-1]: x, z = e.plan(t); m.panel("Shade", e, t - .02, t + .02, lo(x, z), .5, .013)
    m.panel("Shade", e, 0, e.L, -3.2, -3.17, .013); m.collider([e.p, e.q, e.plan(e.L, -.4), e.plan(0, -.4)], -8.5, .5)
    m.block("Precast", -97, -86.8, -.3, .02, F0, -155); m.block("Precast", -86.8, -84, -.3, .02, F0, -157.9)
    r = [(-96.7, -73.6), (-96.7, F0 + .25), (-86.2, F0 + .25)]; rail(m, r, lambda x, z: .5, 1.0); m.rib("Precast", Edge(*toward([(-97, F0), (-86, F0)], 0, -1)), 0, 11, -.3, .5, -.45, 0, "tk")
    for i, z in enumerate(np.arange(-153.5, -128, 1.9)): cone(m, "Hedge", -95.5 + (i % 2) * .5, .02, z, .62 + (i % 3) * .08, 2.7 + (i * 7 % 5) * .28, 8, i)
    # taller block beside the Central Bank gate, its street edge raked
    R0 = [(-86, F0), (-81.4, F0), (-81.4, -112), (-86, -112)]; R1 = [(-85.2, F0 + 2.2), (-81.4, F0 + 2.2), (-81.4, -112), (-85.2, -112)]
    m.loft("Precast", [(-7.5, R0), (0, [(-86, F0 + .6), (-81.4, F0 + .6), (-81.4, -112), (-86, -112)]), (7, R1)]); m.collider(ccw(R0), -8, 7)
    for z in np.arange(-151, -114, 4.1): m.quad("Shade", (-86.02, .1, z - .02), (-85.22, 6.98, z - .02), (-85.22, 6.98, z + .02), (-86.02, .1, z + .02)); m._fix("Shade", 2, (-83, 3, z)); m.quad("Shade", (-81.385, -7, z - .02), (-81.385, 6.98, z - .02), (-81.385, 6.98, z + .02), (-81.385, -7, z + .02)); m._fix("Shade", 2, (-83, 3, z))
    sheet(m, "Precast", toward([(-84.1, -112), (-84.1, -95.1)], 1, 0), -7.5, .5); sheet(m, "Precast", toward([(-84.1, -95.1), (-71.8, -95.1)], 0, -1), -7.5, .3); rail(m, [(-84.2, -112), (-84.2, -95), (-72.4, -95)], lambda x, z: .3, 1.0)
    sheet(m, "Precast", toward([(27.2, -95.1), (38.65, -95.1)], 0, -1), -7.5, .3); rail(m, [(27.4, -95), (38.7, -95)], lambda x, z: .3, 1.0)
    # taupe and white lodge pushed through the wall, pale green roof
    r = rect(-101.2, -92.2, -129.5, -105.4); m.wall("Taupe", r, -8, -1.2); m.wall("Panel", offset(r, -.04), -1.2, 3.6); greenroof(m, r, 3.95, 1.5); m.collider(r, -8, 4)
    for e in edges(r):
        if e.n[0] < -.9:
            for t in (3.2, 12, 20.4): m.rib("Drive", e, t - 1, t + 1, .3, 2.2, -.04, .04, "flrtb")
        if e.n[1] < -.9: m.rib("Drive", e, 2.6, 5, .3, 2.2, -.04, .04, "flrtb")
        for t in bays(e.L, 3)[1:-1]: m.panel("Pale", e, t - .015, t + .015, -1.2, 3.55, -.028)
    # dark plant box wrapped in uneven upright fins
    r = rect(-100.9, -97.3, -151, -142.6); y = g(-99, -147); louvrebox(m, r, y, 3.1); gg = random.Random(6)
    for e in edges(offset(r, .55)):
        if e.n[0] > .9: continue
        for t in np.arange(.1, e.L, .42): t += gg.uniform(-.1, .1); a, b = e.at(t, y, 0), e.at(t + gg.uniform(-.3, .3), y + gg.uniform(2.7, 3.2), 0); m.beam("Louvre", a, b, .05, .16)


def halk(m, G, g):
    """Halk B: lawns with slim trees, limestone boxes, teardrop drop-off."""
    for z0, z1 in ((-149.5, -140), (-137.6, -130.5), (-128.4, -121.6), (-119.4, -115.4)): G.bed("Grass", S(53.6, 75, z0, z1), "Panel", .22, .12, .1)
    G.bed("Grass", P((54, -155.4), (77, -155.4), (77, -160.6), (58, -160.6), (54, -158.2)), "Panel", .22, .12, .1)
    for x, z in ((56.5, -157.2), (63, -157.2), (70, -157.2), (57.4, -134), (64, -134), (70.2, -134), (64, -125), (70.4, -125)): m.tree("Slim", x, g(x, z) + .1, z, .95)
    for r in (S(54.4, 74.2, -160.2, -158.6), S(54.4, 74.2, -148.9, -147.9)): hedge(m, "Hedge", [(r.bounds[0], (r.bounds[1] + r.bounds[3]) / 2), (r.bounds[2], (r.bounds[1] + r.bounds[3]) / 2)], .8, .6, g, 3, base=.1)
    for r in (rect(53.4, 58.2, -126, -122.4), rect(53.4, 59, -117.8, -114.9), rect(73.2, 76.6, -118.2, -114.9)): louvrebox(m, r, g(56, -120) + .1, 2.2)
    grass(m, S(60, 72.6, -119, -115.8), g, 1.0, seed=4, base=.1)
    # square planters along the paved strips, four electrical cabinets on a dark plinth beside the Central Bank (ne-05)
    for i, (x, z) in enumerate(((50.8, -147.6), (50.8, -141.2), (50.8, -134.8), (50.8, -128.4), (76.9, -146.2), (76.9, -133.4))): boxes(m, x, z, g(x, z), kind=("Slim", "Olive")[i % 2], scale=.8)
    r = rect(40.2, 45.6, -162.4, -161.2); y = g(43, -161.8); m.prism("Drive", r, y - .4, y + .3); m.collider(r, y - .3, y + 1.95)
    for i in range(4):
        c = rect(40.34 + i * 1.3, 41.56 + i * 1.3, -162.25, -161.45); m.prism("Cap", c, y + .3, y + 1.86); m.prism("Louvre", offset(c, .04), y + 1.86, y + 1.93)
        for e in edges(c):
            if abs(e.n[1]) > .9: m.panel("Pole", e, e.L / 2 - .012, e.L / 2 + .012, y + .36, y + 1.8, .012); [m.panel("LouvreDark", e, e.L * f - .16, e.L * f + .16, y + 1.45, y + 1.66, .012) for f in (.26, .74)]
    # east of the garden wall: lawns, entrance island, drop-off
    lane = P((99.6, -166), (99.6, -150.6), (88.4, -150.2), (88.4, -139.6), (121.8, -139.6), (121.8, -150.4), (111.6, -150.6), (111.6, -166))
    tear = unary_union([Point(99.4, -125.4).buffer(4.8, 20), P((103.9, -138), (103.2, -137.6), (95.6, -128.4), (99.4, -124), (104.2, -125.2), (104.4, -137.4))]).buffer(1).buffer(-1); loop = tear.buffer(4.7, 16).union(P((99.4, -139.7), (109, -139.7), (109, -126), (103, -134)))
    isle = P((102.4, -161.4), (107.2, -161.4), (107.2, -151.6), (104.8, -150.2), (102.4, -151.6)).buffer(.8).buffer(-.3)
    G.rim("Granite", tear, .22, .16); G.lay("Grass", tear, .1); G.rim("Granite", isle, .2, .16); G.lay("Slab", isle, .14)
    apron = P((87.6, -122.5), (92.4, -120.2), (96, -117.2), (101, -116.4), (102.4, -108), (87.6, -108)); G.lay("Setts", loop.union(lane))
    G.lay("Cream", apron); G.lay("Cream", S(110, 114.6, -121.4, -108))
    kerb = lambda s: s
    for s in (S(88.4, 101, -139.3, -121), S(108.6, 114.4, -139.3, -121.6), S(102.6, 110, -118, -112.6)): G.bed("Grass", s.difference(loop.buffer(.9)).difference(apron.buffer(.2)), "Panel", .2, .12, .1)
    for s in (P((79.6, -157), (90, -157), (90, -151), (99, -151), (99, -162.6), (82, -162.9), (79.6, -161)), P((112.2, -151), (121.6, -151), (121.6, -154), (138.6, -154), (138.6, -160.2), (124, -161.6), (112.2, -162.4))):
        G.bed("Grass", s, "Granite", .2, .14, .1)
    bush_rows = [[(80.4, -157.6), (88.6, -157.6)], [(122, -154.6), (137.6, -154.6)]]
    for i, p in enumerate(bush_rows): hedge(m, "Hedge", p, .9, .75, g, 21 + i, .12, .6, .1)
    grass(m, P((123, -156), (137.6, -156), (137.6, -159.6), (124, -161)), g, 1.05, seed=8, base=.1); grass(m, P((80.2, -159), (89, -159), (89, -162), (82, -162.2)), g, 1.05, seed=12, base=.1)
    m.tree("Magnolia", 99.6, g(99, -125) + .1, -125.8, 1.0)
    for x, z in ((92.6, -158.6), (96, -155), (115.6, -158), (118.6, -153.6), (92, -136), (91, -130.4), (112, -134), (112, -127)): m.tree("Slim", x, g(x, z) + .1, z, .95)
    hut(m, rect(103.1, 106.6, -157.4, -152.2), g(105, -155) + .14, 3.0)
    for x, s in ((102.2, -1), (107.6, 1)): boom(m, x + s * .1, -150.8, g(x, -151) + .1, s, 0, 2.6, "White", "Navy", bands="Red")
    for x, z in ((54, -152.6), (66, -152.6), (76.2, -152.6), (76.2, -139), (54, -139), (89.6, -148), (113, -148), (111, -122.6), (98.6, -152), (112.4, -152)): mast(m, x, z, g(x, z), 5.6, 4, 90 if x < 80 else 0)
    # limestone return of the garden wall beyond the wave canopy, then the rendered wall toward Vakıfbank
    e = Edge(*toward([(139.46, -153.4), (139.46, -110)], 1, 0)); m.panel("Render", e, 0, e.L, -8, .9); m.rib("Render", e, 0, e.L, .7, .9, -.4, 0, "tk"); m.collider([e.p, e.q, e.plan(e.L, -.4), e.plan(0, -.4)], -8, .9)
    for t in bays(e.L, 6)[1:-1]: m.panel("Shade", e, t - .015, t + .015, -8, .9, .012)
    e2 = Edge(*toward([(138.05, -153.36), (139.46, -153.36)], 0, -1)); m.panel("Honey", e2, 0, e2.L, -8, .9); q = [(139.3, -153), (139.3, -134.6)]; rail(m, q, lambda x, z: .9, .95)
    louvrebox(m, rect(136.2, 139, -128, -117), .02, 2.9)


def halk_edge(m):
    """Plaza deck before Halk B: honey stone fascia with glass, dark soffit back to the building."""
    e = Edge(*toward([(88.2, -108.1), (122, -108.1)], 0, -1)); m.rib("Honey", e, 0, e.L, -1.2, .16, -.4, .1, "ftbk"); rail(m, shifted([e.p, e.q], -.15), lambda x, z: .16, 1.0); m.collider([e.p, e.q, e.plan(e.L, -.4), e.plan(0, -.4)], -1.2, 1.15)
    for t in bays(e.L, 1.8)[1:-1]: m.panel("Shade", e, t - .012, t + .012, -1.2, .16, .112)
    m.flat("Shade", rect(87.6, 123.4, -108.1, -98.8), -1.21, False)


def vakif(m, G, g):
    """Vakıfbank's north gate: dark lodge under a long slab roof, flags, two drives, garage ramp, clipped trees along the wall."""
    u = _unit2((140.6, -160.1), (190.6, -143)); court = P((158.4, -168), (158.4, -146), (159.4, -118), (159.4, -108), (182.4, -108), (182.4, -134.4), (168.4, -145.6), (167.4, -160))
    isle = P((165.4, -133.6), (168.4, -136), (173.4, -133.4), (174, -124), (171.6, -120.4), (167, -120.8), (165.4, -124)).buffer(.6)
    drive = P((145.2, -168), (145.2, -141), (150.6, -141), (150.6, -147.6), (158.4, -146), (158.4, -150.6), (151.2, -153), (151.2, -168))
    ramp = S(145.2, 150.6, -141, -116.6)
    lodge_pad = P((151.2, -168), (151.2, -153), (158.4, -150.6), (163.4, -149), (163.4, -168)); G.rim("Granite", lodge_pad.intersection(CAMPUS.buffer(-.3)), .22, .16); G.lay("Slab", lodge_pad, .13)
    G.bed("Grass", isle, "Granite", .22, .18, .12); G.cut(ramp); G.lay("Setts", unary_union([court, drive]))
    lawn = P((152.2, -140.6), (154, -143.6), (156.4, -142.6), (157.6, -140), (157.6, -116.8), (152.2, -116.8)); G.bed("Grass", lawn, "Panel", .2, .14, .1)
    bed_ = P((169.4, -146.4), (187.8, -140.2), (187.8, -134), (183.6, -134.6)); G.bed("Soil", bed_, "Granite", .25, .4, .3)
    grass(m, bed_.buffer(-.4), g, .8, seed=31, base=.3); [m.tree("Clipped", x, g(x, z) + .3, z, .9) for x, z in ((175, -142.8), (180, -140), (185, -137.4))]
    G.bed("Grass", S(187.2, 189.6, -109, -72), "Panel", .15, .3, .25); hedge(m, "Hedge", [(188.4, -108.4), (188.4, -72.6)], 1.3, .9, g, 40, .08, .9, .25)
    for i, z in enumerate((-152, -147.4, -143, -138.6, -134.2)):
        G.bed("Soil", S(140, 143, z - 1.5, z + 1.5), "Granite", .15, .35, .3); hedge(m, "Hedge", [(140.6, z), (142.4, z)], 1.9, .55, g, 50 + i, .08, .6, .3); m.tree("Clipped", 141.5, g(141, z) + .3, z, 1.0)
    for x, z in ((169.4, -130), (170, -125)): m.tree("Olive", x, g(x, z) + .1, z, 1)
    hedge(m, "Hedge", [(153, -140), (153, -118)], .8, .7, g, 60, base=.1); hedge(m, "Hedge", [(156.8, -139), (156.8, -118)], .8, .7, g, 61, base=.1)
    # garage ramp between white kerb walls with a black railing, its mouth under the canopy
    y0 = g(148, -141); fl = lambda z: rampfloor("V", z); zs = list(np.linspace(-141, -117, 9)); hd = min(rampline("V", -117) + 2.35, y0 - .05)
    m.poly("Setts", [(x, g(148, -141) - (.02 if z < -141 else 0), z) for x, z in rect(145.2, 150.6, -141.3, -141)], True)
    for a, b in zip(zs, zs[1:]): m.poly("Setts", [(145.2, fl(a), a), (150.6, fl(a), a), (150.6, fl(b), b), (145.2, fl(b), b)], True); m.collider(rect(145.2, 150.6, a, b), round(fl(b) - .4, 2), round((fl(a) + fl(b)) / 2, 2))
    e = Edge(*toward([(145.2, -117.4), (150.6, -117.4)], 0, -1)); m.rib("Precast", e, -.2, e.L + .2, hd, y0 + .6, 0, .3, "ftblr"); m.panel("Mauve", e, 0, e.L, hd + .02, hd + .42, .315); m.panel("Void", e, 0, e.L, fl(-117) - .4, hd + .05, -.4)
    for x, s in ((145.2, 1), (150.6, -1)):
        a = toward([(x, -141), (x, -117)], s, 0); sheet(m, "Precast", a, y0 - 3.9, y0 + .55); sheet(m, "Precast", [(p[0] - s * .25, p[1]) for p in a[::-1]], y0 - .4, y0 + .55); m.poly("Precast", [(px, y0 + .55, z) for px, z in rect(min(x, x - s * .25), max(x, x - s * .25), -141, -117)], True)
        for z in np.arange(-140.8, -117, .16): two(m, "Pole", (x - s * .12, z), (x - s * .12, z + .03), y0 + .55, y0 + 1.5, y0 + .55, y0 + 1.5)
        m.beam("Pole", (x - s * .12, y0 + 1.5, -141), (x - s * .12, y0 + 1.5, -117), .06, .05); m.collider(rect(min(x, x - s * .25), max(x, x - s * .25), -141, -117), y0 - .4, y0 + 1.5)
    planttower(m, 143.5, -155.4, g(143.5, -155.4))
    # lodge under its slab: parallel to the road
    yaw = degrees(atan2(u[1], u[0])); c = (158, -151); y = g(*c) + .13; r = obb(c[0] - u[0] * 1.3, c[1] - u[1] * 1.3, 6.4, 3.4, yaw); m.wall("Navy", r, y - .4, y + 3.15); m.collider(r, y - .4, y + 3.9)
    for e in edges(r):
        a, b = .35, e.L - .35; m.panel("HutGlass", e, a, b, y + .95, y + 2.55, .03)
        for t in np.linspace(a, b, max(2, round((b - a) / 1.45)) + 1): m.rib("Pole", e, t - .05, t + .05, y + .9, y + 2.6, .02, .1, "flr")
        for q in (.9, 2.6): m.rib("Pole", e, a - .05, b + .05, y + q - .05, y + q + .05, .02, .1, "ftb")
        m.panel("Pole", e, 0, e.L, y + .44, y + .46, .012)
    roof = obb(c[0] + u[0] * .6, c[1] + u[1] * .6, 12, 4.9, yaw); m.prism("Navy", roof, y + 3.15, y + 3.85, bottom=True)
    leg = obb(c[0] + u[0] * 5.8, c[1] + u[1] * 5.8, .8, 3.6, yaw); m.wall("Navy", leg, y - .4, y + 3.15); m.collider(leg, y - .4, y + 3.15)
    for i, f in enumerate(("Red", "Yellow", "Yellow")): x, z = ((151.8, -153.2), (151.7, -154.7), (153, -155.2))[i]; flagpole(m, x, z, g(x, z) + .13, 11.2 - i * .7, f, 15 + i * 22)
    for x, z, dx in ((151.7, -149.4, -1), (157.9, -147.6, 1), (163.2, -147.2, 1)):
        yy = g(x, z); m.prism("OrangeSign", obb(x, z, .32, .42, yaw), yy, yy + 1.1); m.collider(obb(x, z, .4, .5), yy, yy + 1.1)
        for k in range(5): a, b = .2 + k * .62, .2 + (k + 1) * .62; m.beam("Yellow" if k % 2 else "White", (x + dx * u[0] * a, yy + .92, z + dx * u[1] * a), (x + dx * u[0] * b, yy + .92, z + dx * u[1] * b), .07, .09, k in (0, 4))
    e = Edge(*toward([(151.6 + 1.2, -141.4), (157, -141.4)], 0, -1)); yl = g(155, -141); vb_logo(m, e, yl + .1, 1.7)
    louvrebox(m, rect(183.4, 186.8, -132.4, -128.6), g(185, -131), 2.6)
    for x, z in ((144.2, -150), (144.2, -138), (163.8, -141), (175.6, -138.4), (184.8, -126), (184.8, -116)): mast(m, x, z, g(x, z), 5.6, 4, 90)
    signbox(m, 187.6, -145.2, pave(187, -146), (0, -1))
    # street down between Vakıf B and block K, under the plaza to the open court
    a1, a2 = P((192.4, -150), (193.6, -140), (193.6, -68.7), (200.7, -68.7), (200.7, -140), (203, -150)), P((214, -140), (211.6, -136), (211.6, -68.7), (218.9, -68.7), (218.9, -122), (222, -127.4), (230, -131), (230, -142))
    nose = P((201.6, -150), (200.7, -133), (203, -137.2), (206.2, -138.6), (209.4, -137.2), (211.6, -133), (211.6, -126), (200.7, -126))
    med = unary_union([S(200.7, 211.6, -133, -68.7), nose.intersection(CAMPUS)]).difference(a1).difference(a2); G.rim("Granite", med, .22, .16); G.lay("Grass", S(206.4, 211, -110, -72), .13); q = G.lay("Slab", med, .14); joints(m, q.buffer(-.1), lambda x, z: g(x, z) + .14, (1.8, 1.8))
    G.lay("Asphalt", unary_union([a1, a2]))
    for p, d in (([(193.9, -139), (193.9, -69)], None), ([(200.4, -133), (200.4, -69)], None), ([(211.9, -133), (211.9, -69)], None), ([(218.6, -121), (218.6, -69)], None), ([(197.15, -128), (197.15, -69)], 3), ([(215.25, -124), (215.25, -69)], 3)): stripe(m, p, g, .14, on=d, off=3 if d else 0)
    for x, dz in ((195.4, 1), (198.9, 1), (213.5, -1), (217, -1)): arrow(m, x, -112, 0, dz, g)
    for x0, x1 in ((194, 200.4), (212, 218.6)): [mark(m, "White", S(x + .1, x + .6, -131 if x < 205 else -127.5, -128 if x < 205 else -124.5)) for x in np.arange(x0, x1 - .4, 1.0)]
    y = g(206, -125) + .14; hut(m, rect(203.4, 208.4, -127.4, -123.2), y, 3.0); louvrebox(m, rect(201.6, 205.8, -119, -110.6), y, 2.7); louvrebox(m, rect(202.4, 208.6, -106.8, -102.6), y, 2.4); mast(m, 206, -134.6, y, 5.6, 4)
    for x, s in ((201.2, -1), (211, 1)): boom(m, x, -126, y, s, 0, 6, "White", "Navy")
    hedge(m, "Hedge", [(208.7, -109), (208.7, -73)], 1.4, .8, g, 70, .08, 1.0, .13)
    for z in (-131, -114, -98): mast(m, 191.6, z, g(191, z), 5.6, 4, 90); mast(m, 222.4, z + (1.6 if z == -114 else 6), g(222, z), 5.6, 4, 90)
    deck_edge(m, toward([(185.9, -70.21), (190.61, -70.21), (190.61, -80.58), (226.77, -80.58)], 0, -1))      # K's side of the street belongs to GroundE
    cave = S(185.8, 235.4, -80.5, -68.9); m.flat("Shade", ringof(cave.exterior), -2.24, False); m.flat("Shade", rect(226.9, 228.3, -111.6, -80.4), -2.24, False)
    for x, dx in ((190.6, 1), (226.8, -1)): sheet(m, "Kerbwall", toward([(x, -80.5), (x, -68.8)], dx, 0), -7.4, -2.2)
    for x0, x1 in ((190.6, 194.6), (220.8, 226.8)): sheet(m, "Kerbwall", toward([(x0, -68.8), (x1, -68.8)], 0, -1), -7.4, -2.2)
    sheet(m, "Void", toward([(194.6, -68.8), (220.8, -68.8)], 0, -1), -7.4, -2.2)
    for x in (201.6, 210.8): m.prism("Kerbwall", rect(x - .55, x + .55, -79.4, -78.3), -7.1, -2.2, top=False)
    soffit_lights(m, cave.intersection(S(191, 226, -80, -69)), -2.26, 14, 9, yaw=90)
    G.lay("Setts", S(218.9, 228.3, -109.4, -104.4)); e = Edge(*toward([(228.2, -103.4), (228.2, -80.6)], -1, 0)); under_front(m, e, lambda x, z: g(x, z), 7.2)      # K's lower floor toward the street


def shapely_order(q):
    """Outline of a half-oval from its lower left corner over the rounded head to the lower right one."""
    c = ringof(q.exterior); i = max(range(len(c)), key=lambda k: (c[k][1] > max(p[1] for p in c) - .01, -c[k][0])); c = c[i:] + c[:i]; return c if c[1][1] < c[-1][1] or c[1][0] < c[0][0] + .01 else [c[0]] + c[:0:-1]


def _unit2(a, b):
    L = hypot(b[0] - a[0], b[1] - a[1]); return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


def signbox(m, x, z, y, face, tilt=1.1):
    """Charcoal box sign, 3 m cube, on a mast that leans."""
    m.tube("Navy", [(x, y, z), (x - face[1] * tilt, y + 12.6, z + face[0] * tilt)], [.46, .36], 12); r = obb(x - face[1] * tilt, z + face[0] * tilt, 3.2, 3.2, degrees(atan2(face[0], -face[1]))); m.prism("Navy", r, y + 12.5, y + 15.4, bottom=True); m.collider(obb(x, z, 1, 1), y, y + 12)
    for e in edges(r): m.rib("Pole", e, .25, e.L - .25, y + 12.8, y + 15.1, 0, .03, "flrtb")


KBED = S(227, 230, -128, -111.6)                                       # head of K's planted bed: all of it belongs to GroundE


def north():
    m = Model("GroundN"); colours(m); g = gn
    X0, X1 = -330.0, 230.0; H_ = P((-349, -107), (-323.4, -132.4), (-319.4, -128.4), (-293.2, -101.9), (-326, -69), (-360, -90)).buffer(-.6, join_style=2)
    region = CAMPUS.intersection(S(X0, X1, -175, 0)).difference(DECK).difference(H_).difference(P((-190.5, -88.5), (-185.5, -88.5), (-185.5, -162.3), (-170.3, -162.3), (-171.5, -98.6), (-171.5, -80), (-190.5, -76)).buffer(-.05)).difference(S(-96.8, -84.2, -157.2, -73)).difference(S(-85, -81.6, -157.2, -112.1)).difference(PLAN["KT"])
    region = unary_union([region, S(-171.6, -134.5, -98.6, -80.4), S(190.6, 226.8, -81, -68.8), S(226.7, 228.3, -111.7, -80.4), S(87.4, 123.7, -108.3, -98.6), S(38.6, 53, -113.6, -112.3), S(-87.2, -83.8, -158.1, -157.35)]).difference(KBED).buffer(0)
    G = Site(m, region, g)

    # ---- H: gravel plot behind the picket fence, forecourt with its gate house
    kw = outline((X0, -161), (-296.6, -161)); kerbwall(m, kw, pave, 6.5, .75, 1.45)
    curb = LineString([(-300.6, -161), (-300.4, -146), (-301, -137), (-312.8, -124.4)]).buffer(.18, cap_style=2, join_style=2); G.lay("Panel", curb, .4, "Panel")
    plot = P((X0, -165), (-300.6, -165), (-300.4, -146), (-301, -137), (-312.8, -124.4), (-317.6, -129.6), (-323.4, -135.8), (X0, -129)); 
    gg = random.Random(4); q = plot.intersection(G.rest)
    for x, z, r in ((-321, -147, 4.6), (-309, -151.5, 3.4), (-314, -139, 3.8), (-305.5, -142.5, 2.6), (-326.5, -137, 3), (-312, -159, 2.8), (-304, -158, 2)): G.lay("EarthDark", Polygon([(x + r * gg.uniform(.65, 1.25) * cos(a) * 1.5, z + r * gg.uniform(.65, 1.25) * sin(a) * .8) for a in np.linspace(0, tau, 12)[:-1]]).buffer(.4).intersection(plot), .02)
    G.lay("Earth", plot, .02)
    for i, (x, z) in enumerate(scatter(q.difference(Polygon(rect(-326, -303, -156, -134))), 2.6, 17, .6)): tuft(m, ("Sage", "Hedge", "Sage")[i % 3], x, g(x, z), z, .3 + (i % 4) * .06, .34, i, 5)
    r = rect(-329.4, -318.8, -159.4, -153); y = g(-324, -156) + .02; pavilion(m, r, y, 3.7, fins=(("n", 1.6), ("n", 6.6), ("s", 7.6)), glass=(("s", .8, 6.4), ("e", 1.2, 4.8)), doors=(("n", 4.6),))
    walk = P((-323.6, -136), (-317.6, -129.8), (-312.8, -124.6), (-293, -104), (-296, -98), (-300, -98), (-306, -110), (-324, -128)); 
    entry = unary_union([P((-288.6, -165), (-288.6, -118), (-291.6, -111.6), (-299.4, -103.6), (-303.4, -98), (-303.4, -88), (-296, -84), (-287, -93.6), (-277.4, -104), (-276.6, -112), (-276.6, -165)), LineString(spline([(-296, -90.5), (-290, -93), (-283, -93.6), (-276, -91.6), (-269, -88.4), (-262, -87), (-252, -87), (-186, -87)], 6)).buffer(3.7, cap_style=2)])
    ring_ = Point(-237.5, -65).buffer(9.2, 24); court = unary_union([Point(-237.5, -65).buffer(17.4, 32).intersection(S(-262, -224, -90, -40)), P((-262, -84), (-251, -71), (-228, -71), (-224.2, -76), (-224.2, -84))])
    isle = P((-236.6, -98), (-236.6, -90.4), (-234.4, -89.2), (-232.2, -90.4), (-232.2, -98))
    drives = [S(-240.6, -235.2, -166, -83), S(-232, -226.9, -166, -83)]
    med = S(-235.2, -232, -160.5, -106.4)
    for s in (med, isle, ring_): G.rim("Granite", s, .22, .16)
    G.lay("Slab", isle, .14); G.lay("Grass", med, .12); G.lay("Grass", ring_, .16)
    ramps = [S(-258.4, -250, -166, -151), S(-214.6, -206.4, -166, -151)]
    ovals = [S(x0, x1, -161.35, -148).buffer(-4).buffer(4, 10).intersection(S(x0, x1, -162, -156.9)) for x0, x1 in ((-249.2, -240.8), (-226.8, -214.6))]
    for q in ovals:                                                    # pale paved heads of the two gardens, flush, with bollards round the curve
        q_ = G.lay("Cream", q, .015); joints(m, q_.buffer(-.1), g, (2.1, 1.05)); x0, _, x1, _ = q.bounds; c = LineString([p for p in shapely_order(q.buffer(-.35)) if p[1] < -157.6]); studs(m, [c.interpolate(t).coords[0] for t in np.linspace(0, c.length, round(c.length / 2) + 1)], g, 99)
    for k in ("W", "E"): barriers(m, G, g, RAMPS[k][0] + .45, RAMPS[k][1] - .45, -151.1)
    ramps += [S(-250, -240.6, -166, -155.4), S(-226.9, -214.6, -166, -155.4)]
    dr = unary_union([entry, court] + drives).difference(isle); G.lay("Setts", unary_union([S(-240.6, -226.9, -106, -83)] + ramps)); G.lay("Asphalt", dr)
    wid = LineString([(-288.6, -162), (-288.6, -118.4), (-291.8, -111.4), (-300, -103)]); stripe(m, [(-282.6, -158), (-282.6, -116), (-285, -110.4), (-296, -98.6)], g, .12, on=3, off=3)
    for x in (-279.2,): [stripe(m, [(x - 2.4, z), (x + 2.4, z)], g, .1) for z in np.arange(-150, -114, 2.7)]
    for x, dz in ((-237.9, 1), (-229.4, -1), (-285.4, 1), (-279.8, -1)): arrow(m, x, -153, 0, dz, g)
    for c in ramps[:2]:
        x0, _, x1, _ = c.bounds; [mark(m, "White", S(x, x + .5, -161, -158.4)) for x in np.arange(x0 + .5, x1 - .4, 1.0)]; stripe(m, [((x0 + x1) / 2, -157.6), ((x0 + x1) / 2, -154)], g, .12)
    q = G.lay("Cream", walk); joints(m, q.buffer(-.05), g, (2.4, 1.2), 45)
    hutp = P((-296.6, -165), (-289, -165), (-289, -152), (-296.6, -148)); G.lay("Slab", hutp, .1, "Granite"); pavilion(m, rect(-295, -290.6, -159.8, -153.6), g(-292, -156) + .1, 3.2, fins=(("n", .8), ("s", .8)), glass=(("e", .8, 3.6), ("w", .8, 3.6)))
    boom(m, -289.4, -152.6, g(-289, -152), 1, 0, 5.6, "White", "Navy"); boom(m, -276, -152.6, g(-276, -152), -1, 0, 5.6, "White", "Navy")
    # low roofed car port, white vent boxes, lawns in front of the travertine portal
    G.bed("Grass", P((-309.6, -127.4), (-301.6, -135.2), (-300.8, -128), (-305, -122.8)), "Panel", .18, .14, .1); G.bed("Grass", P((-301.6, -119), (-298.4, -120.4), (-294.8, -117.2), (-294.8, -111.4)), "Panel", .18, .14, .1)
    r = rect(-292, -289.2, -143.6, -130.4); louvrebox(m, r, g(-290, -137), 2.4); louvrebox(m, rect(-294.4, -291.4, -117.8, -112.4), g(-293, -115), 1.5)
    q = G.lay("Slab", P((-300.4, -152), (-288.6, -152), (-288.6, -118), (-292, -111), (-304, -99), (-315, -124), (-301, -137))); joints(m, q.buffer(-.05), g, (2.4, 1.2))
    for x, z in ((-303.4, -131), (-306, -127), (-298.6, -117.4)): m.tree("Slim", x, g(x, z) + .1, z, .95)
    # louvred plant enclosure, mesh fence, kiosk
    y = g(-273, -140); louvrebox(m, rect(-275.8, -272.6, -152.8, -125.4), y, 2.6); pavilion(m, rect(-272.2, -268.6, -153, -146.6), g(-270, -150), 3.0, fins=(("e", 1), ("n", 1)), glass=(("w", 1, 5.2),))
    mf = [(-274.6, -160.4), (-269.2, -160.4), (-269.2, -155.6), (-274.6, -155.6), (-274.6, -160.4)]
    for x, z, *_ in along(mf, 1.6): yy = g(x, z); m.prism("GreenFence", obb(x, z, .08, .08), yy, yy + 2.1)
    for a, b in zip(mf, mf[1:]):
        e = Edge(a, b); ya, yb = g(*a), g(*b)
        for yy in (.1, .7, 1.3, 1.95): two(m, "GreenFence", a, b, ya + yy, ya + yy + .04, yb + yy, yb + yy + .04)
        for t in np.arange(.2, e.L, .2): p, q_ = e.plan(t - .008), e.plan(t + .008); two(m, "GreenFence", p, q_, ya + .1, ya + 1.95, ya + .1, ya + 1.95)
    G.lay("Gravel", S(-276.4, -269.2, -161.4, -153.2), .02); [boxes(m, x, z, g(x, z) + .1, kind="Slim", scale=.95) for x, z in ((-261, -159.6), (-264.2, -159), (-264.6, -154.6), (-268.6 + .3, -146 - 7.4))]

    # ---- two garage ramps with their gardens, central drive
    ramp_cut(m, G, "W", g, ("ÇIKIŞ", "GİRİŞ")); ramp_cut(m, G, "E", g, ("ÇIKIŞ", "GİRİŞ"))
    lawnW = [P((-276.4, -165), (-259, -165), (-259, -107), (-272.4, -106.6), (-272.4, -100), (-285, -100), (-276.4, -110.6)), S(-249.4, -242.6, -155.4, -107)]
    path_ = unary_union([S(-267.6, -265.4, -165, -106.4), S(-272.4, -259, -109, -106.4)]); G.lay("Slab", path_)
    G.lay("Slab", S(-263.8, -258.8, -157, -150.4), .1); pavilion(m, rect(-263, -259.6, -156.4, -151.4), g(-261, -154) + .1, 3.0, posts=(("n", .02), ("n", .82), ("n", 2.42), ("n", 3.22), ("e", .02), ("e", 4.82), ("w", .02), ("w", 4.82)), glass=(("n", 1.04, 2.36), ("e", 1.6, 3.4)), doors=(("w", 2.5),)); pavilion(m, rect(-263.2, -259.2, -119, -110.6), g(-261, -115), 3.0, fins=(("n", .9), ("s", .9)), glass=(("e", 1, 4.6), ("w", 1, 4.6)))
    for i, s in enumerate(lawnW): G.bed("Grass", s, "Panel", .16, .12, .1)
    lawnE = [P((-224.4, -155.4), (-221.4, -155.4), (-221.4, -147), (-224.4, -147)), S(-224.4, -215.2, -136.2, -129.8), P((-224.4, -119.6), (-222.4, -119.6), (-222.4, -109), (-215, -109), (-215, -113), (-206, -113), (-206, -150), (-201, -150), (-201, -155), (-194.8, -155), (-194.8, -106.8), (-224.4, -106.8))]
    for s in lawnE: G.bed("Grass", s, "Panel", .16, .12, .1)
    pavilion(m, rect(-221, -215.4, -155.2, -137), g(-218, -147) + .02, 3.6, fins=(("w", 1), ("w", 9), ("e", 3), ("e", 12.4)), glass=(("w", 4, 8), ("n", 1, 4.6), ("e", 7, 11)), doors=(("w", 13), ("e", 16)))
    pavilion(m, rect(-221.8, -215.4, -128.4, -110), g(-218, -120) + .02, 3.6, fins=(("w", 2), ("w", 12), ("e", 4), ("e", 14)), glass=(("w", 5, 10), ("n", 1, 4.6), ("e", 8, 12)), doors=(("w", 16),))
    pavilion(m, rect(-205.6, -202, -155.4, -151.2), g(-204, -153) + .02, 3.0, fins=(("w", .5), ("n", .4)), glass=(("w", 2, 3.8), ("n", 1.7, 3), ("e", .8, 2.8)))
    G.bed("Soil", S(-202.6, -197, -120.4, -107.4), "Granite", .2, .16, .12); hedge(m, "Hedge", [(-201.4, -119.6), (-201.4, -108.2)], 1.1, .8, g, 80, base=.12); hedge(m, "Hedge", [(-198.2, -119.6), (-198.2, -108.2)], 1.1, .8, g, 81, base=.12); grass(m, S(-200.6, -199, -119.6, -108.2), g, .8, seed=5, base=.12)
    for x0, x1, z0, z1 in ((-267.4, -247.2, -101.4, -98), (-220.8, -200.2, -101.2, -97.6)): G.bed("Soil", S(x0, x1, z0, z1), "Panel", .2, .3, .24); hedge(m, "Hedge", [(x0 + .6, (z0 + z1) / 2), (x1 - .6, (z0 + z1) / 2)], 2.3, .75, g, int(x0), .08, .9, .24)
    for x in (-249, -221.6): pass
    hedge(m, "Hedge", [(-248.9, -154.5), (-243.1, -154.5)], .9, .55, g, 83, base=.1); hedge(m, "Hedge", [(-224, -154.7), (-221.8, -154.7)], .8, .55, g, 84, base=.1)
    q = G.lay("Setts", unary_union([S(-267, -240.6, -106.4, -101.8), S(-226.9, -190.4, -106.8, -101.6), S(-194.6, -190.4, -158, -101.6)])); 
    q = G.lay("Cream", unary_union([S(-272.4, -240.6, -101.8, -83), S(-226.9, -185.4, -101.6, -83), S(-242.6, -240.6, -155.4, -83), S(-226.9, -224.4, -155.4, -83), S(-286, -272, -100, -90), S(-262, -224, -84, -34), S(-206, -185.6, -166, -157.6)])); joints(m, unary_union(polys(q)).buffer(-.05), g, (2.7, 1.35))
    G.bed("Grass", S(-190.3, -187.6, -161, -102), "Panel", .15, .12, .1); hedge(m, "Hedge", [(-189, -160), (-189, -103)], 1.1, .7, g, 90, .07, 1.1, .1)
    for x in (-278.6,): pavilion(m, rect(-278.4, -272.6, -107.6, -97.4), g(-275, -102) + .02, 3.4, fins=(("w", 1.5), ("e", 5)), glass=(("w", 4, 8), ("s", 1, 4.6)))
    pavilion(m, rect(-236.2, -232.7, -96.6, -91), g(-234, -94) + .14, 3.0, fins=(("w", .6), ("e", .6)), glass=(("n", .6, 2.9), ("s", .6, 2.9), ("w", 2.2, 4.8), ("e", 2.2, 4.8)))
    for x0, x1, k in ((-262.4, -257.2, "v"), (-249.6, -246.4, "v"), (-221.2, -219, "v"), (-217.6, -213.4, "g"), (-212.4, -207, "v"), (-197.6, -195.4, "v"), (-194, -190.4, "g")):
        r = rect(x0, x1, -95.6, -92); y = g(x0, -94)
        if k == "v": louvrebox(m, r, y, 1.15, "Panel", "LouvreDark", .16, .06, .1)
        else: m.prism("Panel", r, y - .1, y + .6, top=False); m.flat("Panel", r, y + .6, True, [offset(r, -.15)[::-1]]); m.flat("Soil", offset(r, -.15), y + .52); [bush(m, "Hedge", x, y + .5, z, .55, .75, 3) for x in np.arange(x0 + .8, x1 - .3, 1.1) for z in (-94.7, -93)]
    pavilion(m, rect(-189.2, -186.2, -95.4, -91.2), g(-188, -93) + .02, 3.0, glass=(("w", .8, 3.2),))
    T_ = [("Magnolia", -269.6, -142), ("Magnolia", -269.6, -138), ("Magnolia", -269.6, -128.5), ("Magnolia", -269.6, -112), ("Slim", -263.8, -142.4), ("Slim", -263.8, -138), ("Slim", -263.8, -129), ("Slim", -264.4, -122.4), ("Magnolia", -247, -141.4), ("Magnolia", -247, -133), ("Magnolia", -247, -128.4), ("Magnolia", -247, -111),
          ("Slim", -280.4, -103.4), ("Slim", -274.4, -121), ("Slim", -274.4, -114), ("Slim", -198.2, -153), ("Slim", -203.6, -148.4), ("Slim", -198.2, -148.4), ("Slim", -203.6, -137), ("Slim", -203.6, -128)] + [("Clipped", -233.6, z) for z in (-158, -150.6, -144.6, -138, -128.6, -119.6, -111.4)]
    for k, x, z in T_: m.tree(k, x, g(x, z) + .1, z, .95)
    for i, (x, z) in enumerate(((-203.4, -160.6), (-198.6, -160.6), (-193.6, -160.6), (-247.8, -152.6), (-244.4, -151.8), (-222.9, -153.2), (-222.9, -149.2), (-229, -89.2 - 7.6), (-243.6, -97), (-253.4, -94), (-265, -94), (-204, -94), (-200.4, -94))):
        if abs(x + 229) > .1: boxes(m, x, z, g(x, z), kind=("Magnolia", "Slim")[i % 2], scale=.85)
    for i, a in enumerate(np.linspace(.4, 5.9, 9)): bush(m, "Hedge", -237.5 + 5.6 * cos(a), g(-237, -65) + .14, -65 + 5.6 * sin(a), .75, 1.0, i)
    m.tree("Cloud", -237.5, g(-237, -65) + .16, -65, 1.3); flowers(m, "Sage", Point(-237.5, -65).buffer(3), g, .16)
    # lamp columns, bollards and seats along both drives, shelter with sorted bins
    for z in (-154, -141, -128, -115): mast(m, -241.6, z, g(-241, z), 5.6, 4, 90); mast(m, -225.7, z - 2, g(-225, z), 5.6, 4, 90); mast(m, -192.6 + 1.6, z, g(-191, z), 5.6, 4, 90)
    for x, z in ((-287, -101), (-268.4, -85.4 - 5), (-246, -91), (-222, -91), (-206, -91), (-259.6, -78), (-226, -80), (-296.6, -121), (-289.6, -121)): mast(m, x, z, g(x, z), 5.6, 4)
    for p in ([(-250, -90.6), (-243, -92.6), (-241.2, -97)], [(-226.4, -97), (-225, -91.4), (-190, -91.2)], [(-242.3, -156.6), (-242.3, -108)], [(-224.9, -156.6), (-224.9, -108)]): studs(m, p, g, 2.4)
    for x, z in ((-241.4, -147), (-241.4, -134), (-226, -147), (-226, -134), (-226, -121)): r = rect(x - .3, x + .3, z - 1.2, z + 1.2); y = g(x, z); m.prism("Granite", r, y, y + .32, top=False); m.prism("Slat", offset(r, .06), y + .32, y + .44, bottom=True)
    r = rect(-223.8, -219.6, -90.9 - 1.6, -91.9 + 1.0 - .4); y = g(-221, -91.6)

    # ---- glazed terrace and the street under the plaza
    terrace(m, g)
    street = P((-171, -98.6), (-157.8, -98.6), (-155.6, -120), (-155.4, -152), (-158.4, -157.4), (-166, -164), (-131, -164), (-139.4, -157.6), (-142, -152), (-142.6, -98.6), (-142.6, -80.4), (-158.6, -80.4), (-158.2, -98.6))
    tongue = P((-159.6, -166), (-153.4, -159), (-150.6, -156.8), (-147.4, -158.8), (-138.6, -166)); G.rim("Granite", tongue.intersection(CAMPUS.buffer(-.2)), .22, .16); G.lay("Slab", tongue, .13)
    medl = P((-150.3, -156), (-148.6, -156), (-149.6, -98.6), (-150, -80.4), (-151.3, -80.4), (-150.8, -98.6)); G.rim("Granite", medl, .15, .16); G.lay("Grass", medl, .1)
    lane = P((-155.6, -150), (-157.4, -128), (-158.8, -98.6), (-159, -80.4), (-142.8, -80.4), (-142.6, -98.6), (-142.2, -150), (-139.6, -157), (-131.6, -166), (-166.6, -166), (-158.4, -157)); G.lay("Asphalt", lane)
    for p in ([(-155.3, -150), (-157.1, -128), (-158.5, -98.6), (-158.7, -81)], [(-142.5, -150), (-142.9, -98.6), (-143.1, -81)]): stripe(m, p, g, .14)
    for p in ([(-152.8, -150), (-153.9, -128), (-154.7, -98.6), (-155, -81)], [(-145.6, -150), (-146.2, -98.6), (-146.4, -81)]): stripe(m, p, g, .12, on=3, off=3)
    for x, dz in ((-154.4, 1), (-151.9, 1), (-147.4, -1), (-144, -1)): arrow(m, x, -138, 0, dz, g)
    q = G.lay("Setts", S(-171, -134.4, -166, -80.4)); 
    pavilion(m, rect(-168.4, -163.2, -151.6, -142.4), g(-166, -147), 2.9, glass=(("e", 1.6, 6),)); hut(m, rect(-168.4, -164.4, -159.6, -153.6), g(-166, -156), 2.9)
    wl = toward(dens([(-133.6, -160.4), (-134.4, -98.6)], 8), -1, 0); wall(m, "Kerbwall", wl, .4, lambda x, z: g(x, z) - .5, lambda x, z: lerp(g(x, z) + .9, .3, smooth((z + 158) / 34)), "Panel", .04, .08); collide(m, [wl[0], wl[-1]], .4, -8.6, .3)
    for z in (-153, -145): louvrebox(m, rect(-133.2, -130.6, z - 1.2, z + 1.2), g(-132, z), 1.7)
    louvrebox(m, rect(-133.4, -130.6, -106, -102.6), g(-132, -104), 2.4); louvrebox(m, rect(-133.4, -130.6, -97, -92.4), g(-132, -95), 2.4)
    for z in (-150, -138, -126, -114, -103): mast(m, -160.4, z, g(-160, z), 5.6, 4, 90); mast(m, -139.6, z, g(-139, z), 5.6, 4, 90)
    pass

    # ---- Kuveyt Türk: gate, two drives, covered ramp, court with the octagonal fountain
    d1, d2 = S(-115.4, -107.6, -166, -138.4), S(-103.6, -97, -166, -104); courtk = P((-124, -104), (-97, -104), (-97, -73), (-131, -73), (-131, -84.6), (-124.4, -84.6))
    G.lay("Setts", d1); 
    fo = circle(-111.4, -93.6, 4.6, 8, pi / 8); G.rim("Granite", Polygon(fo), .45, .5); G.lay("Water", Polygon(fo), .36); m.wall("Granite", offset(fo, -.45), g(-111, -93) + .3, g(-111, -93) + .5, inward=True); m.collider(fo, -7.2, g(-111, -93) + .5)
    m.lathe("Column", -111.4, -93.6, [(.5, g(-111, -93) + .3), (.35, g(-111, -93) + .9), (1.3, g(-111, -93) + 1.15), (1.35, g(-111, -93) + 1.25), (.2, g(-111, -93) + 1.2), (.12, g(-111, -93) + 1.75), (.02, g(-111, -93) + 1.8)], 12)
    q = G.lay("Slab", S(-131, -97, -84.6, -72.6)); joints(m, q.buffer(-.05), g, (2.4, 1.2)); q = G.lay("Setts", unary_union([d2, courtk]))
    isle2 = P((-107.4, -166), (-107.4, -105), (-103.8, -105), (-103.8, -166)); G.bed("Grass", isle2, "Panel", .2, .16, .12)
    m.tree("Slim", -105.6, g(-105, -120) + .1, -120, .95); m.tree("Slim", -105.6, g(-105, -134) + .1, -134, .95); m.tree("Slim", -105.6, g(-105, -110) + .1, -110, .95)
    pad = P((-123, -166), (-115.6, -166), (-115.6, -148), (-123, -148)); G.rim("Granite", pad.intersection(CAMPUS), .2, .16); G.lay("Slab", pad, .13)
    y = g(-119, -154) + .13; r = rect(-121.6, -116.4, -156.6, -150.4); m.wall("Panel", r, y - .4, y + 2.85); greenroof(m, r, y + 3.25, 1.7); m.collider(r, y - .4, y + 3.2)
    for e in edges(r):
        m.panel("HutGlass", e, .8, e.L - .8, y + .95, y + 2.2, .02); yscreen(m, e, .75, e.L - .75, y + .9, y + 2.25, .08); m.rib("White", e, .7, e.L - .7, y + .84, y + .9, 0, .16, "ftb"); m.rib("White", e, .7, e.L - .7, y + 2.25, y + 2.31, 0, .16, "ftb")
    for x, dx in ((-115, 1), (-104.2, 1), (-96.9 - .6, -1)): boom(m, x, -150.6, g(x, -150), dx, 0, 3.4 if x < -100 else 2.6, "White", "PaleGreen")
    ramp_cut(m, G, "KT", g)
    walk2 = S(-124.6, -121.6, -166, -104); q = G.lay("Cream", walk2); joints(m, q.buffer(-.05), g, (1.5, 3))
    G.bed("Grass", P((-133, -161.4), (-124.8, -161.4), (-124.8, -85), (-133, -85)), "Panel", .16, .12, .1); G.bed("Grass", S(-121.4, -115.8, -147.6, -104.4), "Panel", .16, .12, .1)
    hedge(m, "Hedge", [(-132.2, -160.4), (-132.2, -155.4)], .9, .8, g, 95, base=.1); hedge(m, "Hedge", [(-126, -141), (-126, -108)], .8, .65, g, 96, base=.1)
    for x, z in ((-129, -151), (-129, -143), (-129, -134.6), (-129, -126), (-129, -117.6), (-129, -109), (-129, -100), (-129, -91.4), (-119, -143), (-119, -134), (-119, -125), (-119, -116)): m.tree("Slim" if x < -125 else "Magnolia", x, g(x, z) + .1, z, .95)
    for z in (-158, -146, -134, -122, -110, -97, -84): mast(m, -98.2, z, g(-98, z), 5.6, 4, 90); mast(m, -125.2 + .6, z + 4, g(-124, z), 5.6, 4, 90)
    for i, z in enumerate((-139.6, -135.4, -131.6)): boxes(m, -98.9, z, g(-98, z), kind="Slim", scale=.9)
    precast(m, g)
    hydrant(m, -104.8, -157, g(-104, -157) + .12); signbox(m, -130.8, -153, g(-130, -153) + .1, (0, -1))
    for p in ([(-130.6, -85), (-97.8, -85)],): studs(m, p, g, 2.6)

    # ---- in front of the Central Bank: pale paving round its own gate and fence
    q = G.lay("Setts", unary_union([S(-81, -72.6, -165, -95.2), S(-41, -34, -168, -150), S(-11, -4, -168, -150)])); q = G.lay("Slab", S(-81.6, 33.4, -168, -95)); joints(m, q.buffer(-.05), g, (4.8, 2.4))
    halk(m, G, g); halk_edge(m); vakif(m, G, g)
    q = G.lay("Cream", unary_union([S(33.4, 79, -166, -112), S(141, 145.4, -166, -108), S(183, 190, -148, -108)])); joints(m, unary_union(polys(q)).buffer(-.05), g, (2.4, 1.2))
    # K's planted corner west of X 230 belongs to the same bed as in GroundE
    q = G.lay("Slab", S(218.9, 230, -140, -68)); joints(m, q.buffer(-.05), g, (2.4, 1.2)); G.fill("Slab")
    retaining(m, outline((126, -161.3), (230, -127.4)), g, (197, 204.2, -20.1)); verge_slab(m, outline((58, -164), (230, -127.4)))
    m.colliders += [dict(mesh=k) for k in ("Slab", "Cream", "Setts", "Asphalt", "Grass", "Drive", "Soil", "Gravel")]
    drape(m); m.export(); return m


def verge_slab(m, path, w=4.2):
    """Concrete slab that closes the strip between the plot line and the bridge deck of the ring road; it lies below the asphalt, whose edge wanders."""
    p = dens(path, 5); o = shifted(p, w); y = lambda q: ring_level(*q) - .3
    for a, b, c, d in zip(p, p[1:], o[1:], o):
        A, B = y(a), y(b); m.poly("Slab", [(a[0], A, a[1]), (b[0], B, b[1]), (c[0], B, c[1]), (d[0], A, d[1])], True); m.poly("Column", [(a[0], A - .45, a[1]), (b[0], B - .45, b[1]), (c[0], B - .45, c[1]), (d[0], A - .45, d[1])], False)
        m.quad("Column", (d[0], A - .45, d[1]), (d[0], A, d[1]), (c[0], B, c[1]), (c[0], B - .45, c[1])); m._fix("Column", 2, (a[0], A - .2, a[1])); m.quad("Slab", (a[0], A, a[1]), (a[0], pave(*a) + .02, a[1]), (b[0], pave(*b) + .02, b[1]), (b[0], B, b[1])); m._fix("Slab", 2, (2 * a[0] - d[0], A, 2 * a[1] - d[1]))
        if hypot(b[0] - a[0], b[1] - a[1]) > .3: m.collider([a, b, c, d], round(min(A, B) - .45, 2), round((A + B) / 2, 2))


def retaining(m, path, level, door=None):
    """Tall wall of pale precast panels under the plot line, behind the viaduct of the ring road, down to the road below (ne-11, east-10)."""
    foot = lambda x, z: min(terrain(x, z) - 1.2, lowroad(x) - .5); top = lambda x, z: pave(x, z) + .02; path = dens(path, 6); L = LineString(path)
    if door:                                                           # leave the opening out of the wall
        x0, x1, head = door; ss = sorted(L.project(CAMPUS.exterior.interpolate(CAMPUS.exterior.project(Point(x, plot_n(x))))) for x in (x0, x1)); a, b = (list(substring(L, *q).coords) for q in ((0, ss[0]), (ss[1], L.length))); c = list(substring(L, *ss).coords)
        sheet(m, "Retain", a, foot, top); sheet(m, "Retain", b, foot, top); sheet(m, "Retain", c, head, top); e = Edge(c[0], c[-1]); y = foot(*c[0])
        m.panel("Void", e, 0, e.L, y, head, -4); m.poly("Shade", [(*q[:1], head, q[1]) for q in (e.plan(0), e.plan(e.L), e.plan(e.L, -4), e.plan(0, -4))], False)
        for t, f in ((0, 1), (e.L, -1)): q = [e.at(t, y, 0), e.at(t, head, 0), e.at(t, head, -4), e.at(t, y, -4)]; m.quad("Retain", *q); m._fix("Retain", 2, e.at(t - f, head, -2))
        m.rib("Retain", e, -.5, e.L + .5, head, head + .35, 0, .12, "flrtb")
        w = Edge(e.plan(e.L + .7), e.plan(e.L + 7.4)); m.rib("Panel", w, 0, w.L, y, head + .05, 0, .16, "flrt"); m.panel("Void", w, w.L * .55, w.L * .55 + 1.6, y, head - 2.0, .175)      # white service front with a small door
        for t in (1.4, 5.6): m.rib("Pole", e, t - .12, t + .12, head + .55, head + .8, 0, .3, "flrtb")
    else: sheet(m, "Retain", path, foot, top)
    gap = lambda s, d=0: door and ss[0] - d < s < ss[1] + d; n = round(L.length / 2.45)
    for i in range(1, n):
        s = L.length * i / n; a, b = (L.interpolate(s + d).coords[0] for d in (-.02, .02)); c = L.interpolate(s).coords[0]; f, t = door[2] + .4 if gap(s) else foot(*c), top(*c)
        q = shifted([a, b], .02); m.quad("RetainLine", (q[0][0], f, q[0][1]), (q[0][0], t, q[0][1]), (q[1][0], t, q[1][1]), (q[1][0], f, q[1][1]))
        if i % 10 == 4 and not gap(s, 1): a, b = (L.interpolate(s + d).coords[0] for d in (-.4, .4)); e = Edge(a, b); m.rib("Retain", e, 0, e.L, f, t - .3, 0, .4, "flrt")
    for a, b in zip(path, path[1:]):
        for y in (-10.4, -14.6, -18.8, -23.0, -27.2):                  # horizontal joints
            e = Edge(a, b)
            if y < min(top(*a), top(*b)) - .8 and y > max(foot(*a), foot(*b)) + .5 and not (door and y < door[2] + .5 and gap(L.project(Point(e.plan(e.L / 2))), 9)): m.panel("RetainLine", e, 0, e.L, y, y + .05, .024)


def plot_n(x):
    """Z of the plot line at x on the north side."""
    return CAMPUS.intersection(LineString([(x, -180), (x, -60)])).bounds[1]


def under_front(m, e, foot, bay=9.0):
    """Back wall under the deck of K and L: glazed shops with lattice heads between slatted piers."""
    B = bays(e.L, bay)
    for i, (a, b) in enumerate(zip(B, B[1:])):
        x, z = e.plan((a + b) / 2); y = foot(x, z) - .1; w = min(1.35, (b - a) * .15); slats(m, e, a, a + w, y, -2.25, 0, .5); slats(m, e, b - w, b, y, -2.25, 0, .5); shop(m, e, a + w, b - w, y, -2.25, -.12, .8)


# ======================================================================================================================
# GroundE: forecourt of K and L, strips behind the stepped wall round M, N, the mosque and block A, retaining wall
# ======================================================================================================================
A0, A1 = (389.6, 42), (311, 123)                                       # block A's outer face, north-east to south-west
_u = _unit2(A0, A1); FACE = lambda t, d=0.0: (A0[0] + _u[0] * t - _u[1] * -d, A0[1] + _u[1] * t - _u[0] * d)
FLOOR = -7.2                                                           # lower floor of K and L


def ge(x, z):
    """East end: follows the falling road; A's gate court lies at -13.2, the yards behind M about 1 m above the pavement."""
    d = CAMPUS.exterior.distance(Point(x, z)); y = pave(x, z)
    if z > 40:
        t = (x - A0[0]) * _u[0] + (z - A0[1]) * _u[1]; k = smooth((t - 22) / 10) * smooth((96 - t) / 12); y = lerp(y, lerp(y, -13.2, k), smooth((d - .5) / 7)); y = max(y, terrain(x, z) + .14)
        if x < 314: y = lerp(sw.ground(x, z), y, smooth((x - 300) / 12))
    elif z < -100:
        if x < 246: y = lerp(gn(x, z), y, smooth((x - 230) / 16))      # one level with GroundN at the joint
        y += 1.0 * smooth((x - 342) / 5.8) * smooth((412 - x) / 3) * smooth(d / lerp(5, .3, smooth((x - 346.4) / 1.3)))
        if 412 < x < 448: y = max(lerp(y, -22.55, smooth(d / 8) * smooth((x - 412) / 9) * smooth((448 - x) / 4)), terrain(x, z) + .1)
    return y


def stair_in(m, G, a, b, n=6, rise=.165, run=.32):
    """Concrete stair from the pavement up into the yard, a broad solid cheek with a raked top on its western side (east-22)."""
    e = Edge(a, b); e = e if not CAMPUS.contains(Point(e.plan(e.L / 2, .3))) else e.flip(); W = e.plan(0)[0] < e.plan(e.L)[0]; ck = 1.2; t0, t1 = (ck, e.L) if W else (0, e.L - ck); h = [pave(*e.plan(t)) for t in (t0, t1)]
    for i in range(n):
        d0, d1 = -i * run, -(i + 1) * run - (.5 if i == n - 1 else 0); y = [q + (i + 1) * rise for q in h]; lo = [q + i * rise - (.4 if i == 0 else 0) for q in h]
        m.quad("Column", e.at(t0, lo[0], d0), e.at(t0, y[0], d0), e.at(t1, y[1], d0), e.at(t1, lo[1], d0)); m.quad("Column", e.at(t0, y[0], d0), e.at(t0, y[0], d1), e.at(t1, y[1], d1), e.at(t1, y[1], d0)); m.panel("Shade", e, t0, t1, min(lo) + (.4 if i == 0 else 0) + .0, min(lo) + (.4 if i == 0 else 0) + .02, d0 + .012)
        m.collider([e.plan(t0, d0), e.plan(t1, d0), e.plan(t1, -n * run - .5), e.plan(t0, -n * run - .5)], round(min(h) - .4, 2), round(sum(y) / 2, 2))
    y = pave(*e.plan(0 if W else e.L)); t = ck / 2 if W else e.L - ck / 2; m.extrude("Column", e, t, [(0, y - .8), (0, y + .28), (-1.5, y + 1.18), (-2.6, y + 1.18), (-2.6, y - .8)], ck); q = [e.plan(t - ck / 2, 0), e.plan(t + ck / 2, 0), e.plan(t + ck / 2, -2.6), e.plan(t - ck / 2, -2.6)]; m.collider(q, round(y - .6, 2), round(y + 1.1, 2))
    t = e.L + .15 if W else -.15; y = pave(*e.plan(t)); m.extrude("Kerbwall", e, t, [(0, y - .8), (0, y + 1.3), (-2.6, y + 1.3), (-2.6, y - .8)], .3)      # end of the tall white wall
    G.cut(Polygon([e.plan(-.02, .5), e.plan(e.L + .02, .5), e.plan(e.L + .02, -n * run), e.plan(-.02, -n * run)]))


def stair(m, a, b, w, level, n=4, rise=.15):
    """Short concrete stair along the pavement edge with solid sloping cheeks; climbs from a to b."""
    e = Edge(a, b); e = e if CAMPUS.contains(Point(e.plan(e.L / 2, -.5))) else e.flip(); up = e.p == a; y0 = min(level(*a), level(*b)); T = lambda t: t if up else e.L - t; run = .34
    for i in range(n): p, q = sorted((T(i * run), T(e.L))); m.rib("Column", e, p, q, y0 - .4, y0 + (i + 1) * rise, -w, 0, "flrt")
    for d in (0, -w - .25):
        P_ = [(T(-.3), y0 - .4), (T(e.L), y0 - .4), (T(e.L), y0 + n * rise + .55), (T(n * run), y0 + n * rise + .55), (T(-.3), y0 + .35)]
        for dd, s in ((d + .25, 1), (d, -1)):
            for k in range(1, 4): q = [e.at(t, y, dd) for t, y in (P_[0], P_[k], P_[k + 1])]; nn = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m.tri("Column", *(q if (nn[0] * e.n[0] + nn[2] * e.n[1]) * s > 0 else (q[0], q[2], q[1])))
        for u, v in ((P_[2], P_[3]), (P_[3], P_[4])):
            q = [e.at(*u, d), e.at(*u, d + .25), e.at(*v, d + .25), e.at(*v, d)]; nn = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m.quad("Column", *(q if nn[1] > 0 else q[::-1]))
        for k in ((P_[4], P_[0]), (P_[1], P_[2])):
            q = [e.at(*k[0], d), e.at(*k[0], d + .25), e.at(*k[1], d + .25), e.at(*k[1], d)]; m.quad("Column", *q); m._fix("Column", 2, e.at(e.L / 2, y0, d + .12))
    m.collider([e.plan(0, .25), e.plan(e.L, .25), e.plan(e.L, -w - .25), e.plan(0, -w - .25)], y0 - .4, y0 + n * rise)


def plainwall(m, path, level, h=.95, w=.35, key="Column"):
    wall(m, key, dens(path, 4), w, lambda x, z: level(x, z) - .5, lambda x, z: level(x, z) + h); collide(m, path, w, lambda x, z: level(x, z) - .5, lambda x, z: level(x, z) + h)


def kl(m, G, g):
    """Forecourt of K and L: charcoal-mauve deck on white columns, slatted ceiling, lower floor with its own thin edge and shutters below."""
    edge = toward([(226.77, -111.69), (312.76, -111.69), (341.1, -109.7), (345.6, -111.4)], 0, -1); far = (226.77, -80.6); deck_edge(m, [far] + edge if edge[0][0] < edge[-1][0] else edge + [far], -2.25)
    hall = P((228.2, -111.5), (312.76, -111.5), (341.1, -109.5), (344.8, -110.6), (338.6, -103.4), (228.2, -103.4)); m.flat("WoodSoffit", ringof(hall.exterior), -2.3, False)
    for x in np.arange(229, 340, 1.05): m.block("WoodSoffit", x, x + .2, -2.48, -2.31, -109.6, -104.2, True)
    m.flat("Mauve", ringof(LineString(edge).buffer(1.1, cap_style=2).intersection(hall).simplify(.05).exterior), -2.33, False)
    hl = lambda x, z: FLOOR + max(0, ge(x, -111.7) - FLOOR, gn(228, z) - FLOOR if x < 228.4 else 0) * min(1, max(0, 1 - (z + 111.5) / 3.4 if x > 228.4 else 1)); F_ = Site(m, hall, hl)
    q = F_.lay("Setts", LineString(spline([(232.9, -112), (232.7, -109.4), (231, -107.2), (228, -106.9)], 5)).buffer(2.5, cap_style=2)); q = F_.fill("Slab"); joints(m, q.buffer(-.05), hl, (2.4, 2.4))
    under_front(m, Edge(*toward([(228.2, -103.5), (338.6, -103.5)], 0, -1)), lambda x, z: FLOOR, 11.2)
    L = LineString(edge[::-1] if edge[0][0] > edge[-1][0] else edge); n = 17
    for i in range(n):
        s = 2.6 + (L.length - 7) * i / (n - 1); x, z = L.interpolate(s).coords[0]; z += 1.2; c = rect(x - .8, x + .8, z - .8, z + .8)
        m.wall("Kerbwall", c, FLOOR - .05, -2.3); m.collider(c, FLOOR, -2.3)
        for e in edges(c): m.panel("Pale", e, 0, e.L, -4.8, -4.77, .012)
    low = lambda x, z: g(x, z) - .3
    face = [p for p in dens(shifted(edge, -.12), 3)]; sheet(m, "Kerbwall", face, low, FLOOR)
    lip = [p for p in dens(edge, 3) if p[0] > 272]; e_ = [lip, shifted(lip, .75)]
    sheet(m, "Mauve", e_[1], -8.75, FLOOR + .06); m.poly("Mauve", [(x, FLOOR + .06, z) for x, z in e_[1] + e_[0][::-1]], True); m.poly("Panel", [(x, -8.75, z) for x, z in e_[1] + e_[0][::-1]], False); rail(m, shifted(coarse(lip), .6), lambda x, z: FLOOR + .06, 1.0)
    c = min(e_[1], key=lambda p: p[0]); d = min(e_[0], key=lambda p: p[0]); sheet(m, "Mauve", toward([c, d], -1, 0), -8.75, FLOOR + .06)
    for e, a, b in ((Edge(*toward([(312.76, -111.57), (341.1, -109.58)], 0, -1)), 3, 28), (Edge(*toward([(290, -111.57), (312.76, -111.57)], 0, -1)), 3, 22)):
        B = bays(b - a, 6.6)
        for u, v in zip(B, B[1:]):
            u, v = u + a + .55, v + a - .55; x, z = e.plan((u + v) / 2); y = g(x, z) + .02
            if y < -10.6:
                m.panel("LouvreDark", e, u, v, y, -9.1, .03); [m.rib("Louvre", e, u, v, q, q + .03, .03, .06, "f") for q in np.arange(y + .4, -9.2, .42)]; m.rib("Kerbwall", e, u - .55, u, y - .4, -8.75, 0, .35, "flr")
    # drives, beds, sentry box, flags
    lane = LineString(spline([(249.6, -128), (249, -121.4), (243.5, -119.7), (238, -119.6), (234.4, -117.6), (232.9, -114.4), (232.9, -111.4)], 5)).buffer(2.9, cap_style=2); up = LineString(spline([(249, -120.6), (262, -119.7), (284, -117.6), (302, -115.4), (322, -115.2), (338, -117.6), (344.4, -121.4), (346.4, -131)], 5)).buffer(2.9, cap_style=2); G.lay("Setts", unary_union([lane, up]))
    for r in (P((227.4, -127.4), (246, -124.8), (243.6, -123), (234, -123.2), (230.6, -120.8), (229.4, -117), (229.4, -112.2), (227.4, -112.2)), P((259, -115.6), (283, -113.9), (283, -112.6), (259, -112.6)), P((308, -119.4), (334, -122.4), (334, -121.2), (322, -118.7), (310, -118.7))):
        r = r.intersection(G.rest); G.bed("Soil", r, "Granite", .25, .35, .28); grass(m, r.buffer(-.35), g, .72, ("Sage", "Hedge", "Straw", "Sage", "Hedge"), .7, int(r.bounds[0]), 6, .28)
    r = rect(236.9, 243.5, -116.3, -113.3); y = g(240, -115); m.prism("Slate", offset(r, .05), y - .3, y + 1.5); louvrebox(m, r, y + 1.3, 1.55, "Pale", "LouvreDark", .17, .3, .05)
    for i, f in enumerate(("White", "Red", "White")): x = 251.6 + i * 2.2; flagpole(m, x, -114.6 + i * .2, g(x, -114.6), 10.5, f, 25)
    for x, z in ((231, -126.2), (257, -122), (272, -121.2), (288, -119.4), (305, -118.4), (322, -121.2), (338, -114)): mast(m, x, z, g(x, z), 5.6, 4)
    for x, z in ((-1, 0),): pass
    hut(m, rect(336.4, 339.4, -114.6, -112.4), g(338, -113), 2.7); boom(m, 343.2, -124.6, g(343, -124), 1, 0, 5, "White", "Navy")


def aside(m, G, g):
    """Strip between block A and the road: vent boxes stepping down, beds of grasses, gate court, flags."""
    q = lambda t0, t1, d0, d1: P(FACE(t0, d0), FACE(t1, d0), FACE(t1, d1), FACE(t0, d1))
    out = lambda r: r.intersection(CAMPUS.buffer(-.7))
    for t0, t1, d0, d1 in ((2, 31, 10, 18), (34, 50, 12.4, 20), (64, 104, 10, 16)):
        r = polys(out(q(t0, t1, d0, d1)))
        for p in r: G.bed("Soil", p, "Granite", .22, .4, .3); grass(m, p.buffer(-.5), g, .92, ("Sage", "Sage", "Straw", "Hedge"), .85, t0, 6, .3)
    yaw = degrees(atan2(_u[1], _u[0])); 
    for i, (t, l, h) in enumerate(((8, 5.4, 1.9), (14, 4.8, 2.1), (19.6, 4.6, 2.2), (25, 4.4, 2.4), (30.4, 4.4, 3.0))):
        x, z = FACE(t, 8.4); louvrebox(m, obb(x, z, l, 3.1, yaw), g(x, z), h, step=.17)
    for t in (6, 17, 29, 40, 52, 63, 74, 86, 98): x, z = FACE(t, 9.6 if t < 32 or t > 70 else 11.4); mast(m, x, z, g(x, z), 5.6, 5, yaw)
    for i, f in enumerate(("White", "Red", "White")): x, z = FACE(2.5 - i * 3.4, 12.6 - i * .6); flagpole(m, x, z, g(x, z), 10.8, f, 115)
    for t in (36, 47, 66, 78): x, z = FACE(t, 9.8); r = obb(x, z, 3, .9, yaw); y = g(x, z); m.prism("Granite", r, y - .1, y + .4, top=False); m.prism("Slat", offset(r, .05), y + .4, y + .52, bottom=True)


def drum_core():
    """Inner wall of the drum's road storey: from M's end wall round to N, in front of the solid ground under the plaza."""
    a = np.radians(np.linspace(-158, 26, 15)); return toward_out([(427.6, -127.8)] + [(457 + 21 * cos(t), -118 + 21 * sin(t)) for t in a] + [(486.5, -105.3)])


def toward_out(p):
    e = Edge(p[7], p[8]); return p if e.n[0] * (p[7][0] - 457) + e.n[1] * (p[7][1] + 118) > 0 else p[::-1]


def round_(m, G, g):
    """Mosque forecourt, N's entrance and bend, the drum, the yards behind M."""
    F = Edge((425, -9.2), (413.5, 23.2)); F = F if F.n[0] > 0 else F.flip()
    # shrub bed before the louvred openings of the annex, low white wall
    bed = P((418.4, 23.6), (413.4, 23.4), (411.4, 26), (404.6, 46.4), (406.2, 43.9)).intersection(CAMPUS.buffer(-.25)); G.lay("Soil", bed, .5); [bush(m, "Hedge" if i % 4 else "Sage", x, g(x, z) + .42, z, .5, .95, i, 7, 3, .18) for i, (x, z) in enumerate(scatter(bed, .95, 14, .15))]
    wall(m, "Kerbwall", dens(outline((419, 23.1), (406.8, 43.2)), 4), .3, lambda x, z: g(x, z) - .5, lambda x, z: g(x, z) + .8, "Panel", .03)
    # guard hut and its plinth between the car-park mouth and the forecourt
    ux, uz = _unit2((425, -9.2), (413.5, 23.2)); yaw = degrees(atan2(uz, ux)); h = obb(423.2, 8.2, 5.2, 2.6, yaw); y = g(425, 5) + .1; G.rim("Granite", Polygon(h).buffer(.5, join_style=2), .2, .14); m.wall("Mauve", h, y - .4, y + 2.5); m.moulding("Mauve", h, [(-.05, y + 2.45), (.45, y + 2.5), (.55, y + 3.1), (.1, y + 3.3)]); m.flat("Louvre", offset(h, .1), y + 3.3); m.collider(h, y - .3, y + 3.3)
    for e in edges(h):
        for k in np.arange(y + .3, y + 2.4, .42): m.panel("MauveLine", e, 0, e.L, k, k + .025, .012)
        if e.L > 4: m.panel("HutGlass", e, .5, 2.4, y + 1.1, y + 1.95, .03); m.rib("Pole", e, .44, 2.46, y + 1.04, y + 1.1, 0, .06, "ftb"); m.panel("Pole", e, 3.2, 3.9, y + .1, y + 2.1, .025)
    plainwall(m, outline((431.6, 4.6), (427.4, 10)), g, .95); plainwall(m, outline((448.2, -17), (438.4, -4.4)), g, .95)
    for x, z in ((437.4, -8), (447, -20), (429, 9)): mast(m, x, z, g(x, z), 5.6, 2, 40)
    # N: paved strip with bench blocks, flags at the bend
    for i, f in enumerate(("White", "Red", "White")): x, z = 487.6 + i * 1.7, -101.4 + i * -2.2 + 1; flagpole(m, x, z, g(x, z), 11.2, f, 60)
    for x, z in ((459.6, -44), (468, -66), (476.4, -80), (489.4, -108)): mast(m, x, z, g(x, z), 5.6, 3, 60)
    # drum: drive with its red gate, lawn edge
    core = drum_core(); lo = lambda x, z: g(x, z) - .6; sheet(m, "Panel", core, lo, -17.62); L = LineString(core); n = round(L.length / 2.6)
    for i in range(1, n):
        c = [L.interpolate(L.length * i / n + d).coords[0] for d in (-.015, .015)]; q = shifted(c, .015); m.quad("Pale", *[(p[0], y, p[1]) for p, y in ((q[0], lo(*c[0])), (q[0], -17.62), (q[1], -17.62), (q[1], lo(*c[1])))])
    for f in (.16, .34, .52, .7):                                      # service doors to the garage under N
        a, b = L.interpolate(L.length * f - 1.9).coords[0], L.interpolate(L.length * f + 1.9).coords[0]; e = Edge(a, b); y = g(*e.plan(e.L / 2)); m.rib("LouvreDark", e, 0, e.L, y, y + 3, 0, .2, "flrt"); [m.panel("Louvre", e, .1, e.L - .1, y + q, y + q + .03, .215) for q in np.arange(.5, 2.9, .5)]
    for a, b in zip(core, core[1:]): d = shifted([a, b], -.4); m.collider([a, b, d[1], d[0]], -23.5, -17.6)
    # M: narrow planted strip under the wall, flags at the link
    for a, b in (((352, -127.6), (374, -131.4)), ((378, -132.6), (418, -146.4))):
        p = outline(a, b, 1.1); r = P(*(p + shifted(p, -1.25)[::-1])); G.bed("Soil", r, "Granite", .14, .25, .2); grass(m, r, g, .95, ("Sage", "Hedge", "Hedge"), .6, int(a[0]), 5, .2)
    for i, f in enumerate(("White", "Red", "White")): x = 362 + i * 3.6; z = -128.3 - i * 1.0; flagpole(m, x, z + .4, g(x, z), 10.8, f, 25)
    for x, z in ((351.6, -126.6), (386, -134.4), (408, -141.6)): mast(m, x, z, g(x, z), 5.6, 3)


def sorted_core():
    """Ground nobody sees: behind the inner wall of the drum and inside block N."""
    p = drum_core(); p = p if p[0][0] < p[-1][0] else p[::-1]; return p + [(464.4, -67), (448, -62), (420, -62), (420, -120)]


def east():
    m = Model("GroundE"); colours(m); g = ge
    und = P((226, -111.5), (312.76, -111.5), (341.1, -109.5), (345.4, -111), (346, -60), (226, -60)); inside = DECK.buffer(-24)
    region = unary_union([CAMPUS.intersection(S(230, 520, -170, 0)).difference(und), CAMPUS.intersection(S(300, 520, 0, 135))]).difference(inside.intersection(S(345, 520, -170, 135))).difference(DECK.buffer(-12).intersection(S(345, 520, -170, -62)))
    region = region.union(KBED.intersection(CAMPUS)).difference(Polygon(sorted_core()).buffer(0)); region = region.difference(P((300, 0), (300, 116), FACE(100, -9), FACE(0, -9), (396, 20), (380, 0)))
    G = Site(m, region, g); p = outline((346.9, -127.9), (351.9, -128.9)); stair_in(m, G, p[0], p[-1]); kl(m, G, g); aside(m, G, g); round_(m, G, g)
    q = G.lay("Cream", S(296, 420, 20, 135).difference(P(FACE(0, 30), FACE(0, -30), (440, -30), (440, 60)))); joints(m, q.buffer(-.05), g, (2.4, 2.4), -45)
    q = G.lay("Drive", S(404, 452, -21, 44)); q = G.lay("Setts", S(416, 448, -170, -120)); q = G.fill("Slab"); joints(m, unary_union(polys(q)).buffer(-.05), g, (2.4, 2.4), 12)
    # the stepped wall with its picket fence, broken at the gates
    for a, b, sec, h in (((256.4, -124), (302, -119.1), 7.5, .7), ((303.2, -119), (341, -126.6), 5.2, .85), ((352.2, -129), (377, -134), 4.1, 1.15), ((377.4, -134), (424.4, -149.6), 3.7, 1.15), ((441.4, -154.3), (480.2, -151.9), 9.4, .8), ((480.6, -151.7), (495, -110.8), 9.6, .8),
                         ((489.6, -93.4), (450.4, -20.4), 10.5, .7), ((405.4, 45), (381.2, 77.2), 6.8, .8), ((380.6, 77.8), (334, 113.9), 7.2, .8), ((333.4, 114.3), (300, 124.55), 7.6, .7)):
        kerbwall(m, outline(a, b), pave, sec, h, 1.5)
    p = outline((425, -149.8), (428, -150.6)); stair(m, p[0] if p[0][0] > p[-1][0] else p[-1], p[-1] if p[0][0] > p[-1][0] else p[0], 1.5, pave)
    retaining(m, outline((230, -127.1), (430, -151.2)), g); verge_slab(m, outline((230, -127.1), (249, -125)), 5.6); verge_slab(m, outline((249, -125), (326, -123.6)), 2.6); verge_slab(m, outline((326, -123.6), (444, -154.6)), 1.9)
    m.colliders += [dict(mesh=k) for k in ("Slab", "Cream", "Setts", "Drive", "Soil") if m.tris.get(k)]
    drape(m); m.export(); return m


if __name__ == "__main__":
    which = sys.argv[1:] or ["N", "E"]
    if "N" in which: north()
    if "E" in which: east()
