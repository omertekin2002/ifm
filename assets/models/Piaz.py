"""Piaz, the restaurant behind the last two shopfronts of block K before the dome (köfte, tavuk, çorba), with its terrace.

Plan and views: the designer's concept renders. Everything is placed in pixels of their top view (2000 px wide): PX(px), IZ(py) inside,
TZ(py) on the terrace. The room fits the two bays that BlocksKL.py leaves open (mall(rooms=...)): glass line Z -55.06, piers at
X 299.47, 308.47 and 317.48. Furniture is in piaz_furniture.py, the traced logo in piaz_logo.json."""
import random
from shapely.geometry import Polygon, box
from shapely import affinity
from ornament import *
import piaz_furniture as F

LOGO = json.load(open(os.path.join(ROOT, "assets/models/piaz_logo.json")))
FLOOR, CEIL, GLASS = .03, 5.2, -55.06
WEST, EAST = 299.65, 316.5
PX = lambda p: float(np.interp(p, [523, 543, 1034, 1400], [299.3, WEST, 308.47, EAST - .1]))
IZ = lambda p: -55.15 - (660 - p) / 55
TZ = lambda p: -54.35 + (p - 680) / 55
FRONT, BACK = IZ(300), IZ(118)                                            # line of the counters, back wall of the kitchen
KITCHEN, LEG, SIDE = PX(778), PX(1275), IZ(492)                           # west end of the counter, its leg along the east wall, end of the leg
BAYS = ((300.44, 307.5, PX(720), PX(850)), (309.44, 316.51, PX(1197), PX(1325)))   # glass from, to, doors from, to
HEAD, TOP = 2.95, 4.82                                                    # door head, top of the glass

m = Model("Piaz")
F.materials(m)
for k, v in dict(
    TileRed=("SmoothPlastic", (122, 18, 26), .06), TileJoint=("SmoothPlastic", (92, 14, 20)), PaintRed=("SmoothPlastic", (112, 16, 26)),
    Wall=("SmoothPlastic", (222, 215, 203)), Groove=("SmoothPlastic", (58, 40, 30)), Metal=("Metal", (112, 105, 98)), Pane=("Glass", (205, 220, 222), .05, .82),
    Mirror=("SmoothPlastic", (164, 148, 138), .25), LogoRed=("SmoothPlastic", (118, 14, 22)), Mount=("SmoothPlastic", (226, 210, 178)), LogoShade=("SmoothPlastic", (188, 176, 154)), Ink=("SmoothPlastic", (30, 40, 120)),
    Ribbed=("SmoothPlastic", (128, 62, 52)), Ribs=("SmoothPlastic", (176, 116, 92)), Paving=("Concrete", (206, 202, 195)), Joint=("Concrete", (172, 168, 160)), Box=("Concrete", (138, 132, 125)), Soil=("Ground", (70, 56, 44))).items():
    m.mat(k, *v)
m.mats["Pane"]["shadow"] = False
for k in ("Canvas", "ChairSeat", "Curtain", "Bench", "Marble", "StripeA", "StripeB"): m.mats[k]["material"] = "SmoothPlastic"      # Roblox's cloth and marble textures come out grey and brown


def face(x0, z0, x1, z1, side):
    """Wall between two plan points that is seen from the side `side` (a rough direction)."""
    e = Edge((x0, z0), (x1, z1)); return e if e.n[0] * side[0] + e.n[1] * side[1] > 0 else e.flip()


N, S, W, O = (0, -1), (0, 1), (-1, 0), (1, 0)                             # north = into the building, O = east


def outline(key, e, t, y, d, w, shapes, both=False, flipped=False, lean=0.0, turn=0.0):
    """Traced shapes, w metres wide, on a face. lean: outward per metre up, turn: degrees in the plane."""
    c, s = cos(radians(turn)), sin(radians(turn))
    for rings in shapes:
        v = np.array([p for r in rings for p in r], float); idx = kit_ec().triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        Q = [e.at(t - w * (a * c - b * s), y + w * (a * s + b * c), d + lean * w * (a * s + b * c)) for a, b in v]
        for i, j, k in idx:
            a, b, q = Q[i], Q[j], Q[k]; nrm = np.cross(np.subtract(b, a), np.subtract(q, a))
            if nrm[0] * e.n[0] + nrm[2] * e.n[1] < 0: b, q = q, b
            m.tri(key, a, b, q)
            if both: m.tri(key, a, q, b)


def kit_ec():
    import mapbox_earcut; return mapbox_earcut


def logo(e, t, y, d, w, parts="word line hand", both=False, shade=False, **kw):
    """y = middle of the word PIAZ."""
    if shade: outline("LogoShade", e, t - .02 * w, y - .022 * w, d, w, LOGO["word"], **kw); d += .006
    for p in parts.split(): outline("Ink" if p == "hand" else "LogoRed", e, t, y, d, w, LOGO[p], both, **kw)


def leaning(e, t, y0, y1, w, d0, d1, turn=0.0, mirror=True, frame=.11):
    """Framed panel hung with its top leaning out. Returns what `logo` needs to write on it."""
    yc, h, lean = (y0 + y1) / 2, y1 - y0, (d1 - d0) / (y1 - y0); c, s = cos(radians(turn)), sin(radians(turn))
    P = lambda u, v, o=0.0: e.at(t + u * c + v * s, yc - u * s + v * c, (d0 + d1) / 2 + (-u * s + v * c) * lean + o)
    a, b = w / 2, h / 2
    m.quad("Mirror" if mirror else "Mount", P(-a, -b, .03), P(-a, b, .03), P(a, b, .03), P(a, -b, .03))
    if mirror:                                                            # what it shows: a strip of red tiles and the pale curtain
        for k, p, q, r in (("TileRed", .2, .4, .03), ("Wall", -.46, .13, .04)): m.quad(k, *[P(w * f, v, .036) for f, v in ((p, -b), (p + r, b), (q + r, b), (q, -b))])
    for A, B in (((-a, -b), (-a, b)), ((-a, b), (a, b)), ((a, b), (a, -b)), ((a, -b), (-a, -b))): m.beam("Walnut", P(*A, .04), P(*B, .04), frame, .1)
    return dict(e=e, t=t, y=yc, d=(d0 + d1) / 2 + .045, lean=lean, turn=turn)


def shift(q, dt=0.0, dy=0.0):
    """Another spot on the same leaning panel."""
    return {**q, "t": q["t"] + dt, "y": q["y"] + dy, "d": q["d"] + q["lean"] * dy}


def tiled(e, a, b, y0, y1, d=0.0):
    """Slim upright glazed tiles."""
    m.panel("TileRed", e, a, b, y0, y1, d)
    for t in bays(b - a, .1)[1:-1]: m.panel("TileJoint", e, a + t - .004, a + t + .004, y0, y1, d + .006)
    for y in bays(y1 - y0, .21)[1:-1]: m.panel("TileJoint", e, a, b, y0 + y - .005, y0 + y + .005, d + .009)


def boards(e, a, b, y0, y1, d=0.0, key="Walnut", groove="Groove", pitch=.19, cap=None):
    m.panel(key, e, a, b, y0, y1, d)
    for t in bays(b - a, pitch)[1:-1]: m.panel(groove, e, a + t - .013, a + t + .013, y0 + .06, y1 - .06, d + .008)
    if cap: m.rib(key, e, a, b, y1, y1 + .06, d - .02, d + .05, "ftlrb")


# ---- shell -------------------------------------------------------------------------------------------------------
def shell():
    room = box(WEST, BACK, EAST, GLASS - .02)
    m.flat("Marble", list(room.exterior.coords)[:-1], FLOOR)
    s, seen = .62, box(WEST, FRONT, EAST, GLASS - .1).union(box(PX(700), IZ(165), KITCHEN, FRONT)).difference(box(LEG, BACK, EAST, SIDE))
    for i in range(-32, 32):                                              # tiles on the diagonal, every second one striped, stripes turning in turn
        for k in range(-32, 32):
            if (i + k) % 2: continue
            for f, w in ((.1, .1), (.3, .07), (.5, .13), (.74, .08), (.9, .05)):
                u, v = i * s, k * s; b = box(u, v + f * s - w * s / 2, u + s, v + f * s + w * s / 2)
                p = affinity.rotate(b, 45, origin=(0, 0)); p = affinity.translate(p, 308, -59)
                if not p.intersects(seen): continue
                q = p.intersection(seen)
                for g in getattr(q, "geoms", [q]):
                    if g.geom_type == "Polygon" and g.area > 1e-3: m.flat("StripeB", list(g.exterior.coords)[:-1], FLOOR + .008)
    # ceiling, painted red, with its beams, ducts and track lights
    m.flat("PaintRed", rect(WEST, EAST, FRONT - .1, GLASS), CEIL, False)
    for x in (302.3, 305.4, 308.5, 311.6): m.block("TileJoint", x - .11, x + .11, CEIL - .16, CEIL, FRONT, GLASS, True)
    for z in (-57.2, -60.2): m.tube("PaintRed", [(WEST, CEIL - .3, z), (EAST, CEIL - .3, z)], .045, 6, False)
    for x, z in ((303.8, -58.8), (307, -58.8), (310.2, -58.8), (313.6, -58)):
        m.block("PaintRed", x - .42, x + .42, CEIL - .27, CEIL, z - .42, z + .42, True); m.flat("Black", rect(x - .3, x + .3, z - .3, z + .3), CEIL - .275, False)
    for x0, x1, z in ((300.6, 304.2, -56.6), (305, 308, -56.6), (300.6, 304.2, -61), (305, 308.4, -61), (309.6, 312.4, -61), (310, 313, -56.6)):
        m.beam("Marble", (x0, CEIL - .55, z), (x1, CEIL - .55, z), .05)
        for x in np.linspace(x0 + .3, x1 - .3, 4): m.beam("Marble", (x, CEIL - .57, z), (x, CEIL - .75, z + .07), .07); m.flat("LitWhite", rect(x - .03, x + .03, z + .04, z + .1), CEIL - .757, False)
        for x in (x0 + .1, x1 - .1): m.beam("Marble", (x, CEIL - .55, z), (x, CEIL, z), .012, caps=False)
    # west wall: panelling, bench, pictures, jars, leaning mirror
    w = face(WEST, IZ(297), WEST, GLASS, O)
    boards(w, 0, w.L, 0, 1.42, .02, cap=True); m.panel("Wall", w, 0, w.L, 1.42, CEIL)
    zc = IZ(436); F.bench(m, WEST + .36, zc, -90, FLOOR, length=4.75)
    F.frames(m, WEST + .02, zc, -90, 1.62, length=4.3, height=.92, seed=4)
    t = abs(zc - w.p[1]); m.rib("Walnut", w, t - 2.4, t + 2.4, 2.62, 2.67, 0, .24); m.rib("Brass", w, t - 2.4, t + 2.4, 2.76, 2.775, .2, .215, "ftbk")
    F.jars(m, WEST + .11, zc, -90, 2.67, length=4.5, seed=2, colors=("JarRed", "JarYellow", "JarRed", "JarGreen"), h=.2)
    leaning(w, t, 3.12, 4.62, 4.1, .06, .5, turn=2.5)
    # wall of the washrooms, corridor to them
    b = face(WEST, IZ(297), PX(700), IZ(297), S); boards(b, 0, b.L, 0, 1.42, .02, cap=True); m.panel("Wall", b, 0, b.L, 1.42, CEIL)
    e = face(PX(700), IZ(297), KITCHEN, IZ(297), S); m.panel("Wall", e, 0, e.L, 3.05, CEIL); m.flat("PaintRed", rect(PX(700), KITCHEN, IZ(165), IZ(297)), 3.05, False)
    for e in (face(PX(700), IZ(165), PX(700), IZ(297), O), face(KITCHEN - .06, IZ(165), KITCHEN - .06, IZ(297), W), face(PX(700), IZ(165), KITCHEN, IZ(165), S)): m.panel("PaintRed", e, 0, e.L, 0, 3.05)
    e = face(PX(700), IZ(165), KITCHEN, IZ(165), S); c = e.L / 2; m.panel("TileRed", e, c - .45, c + .45, 0, 2.1, .02)
    for a, b_ in ((c - .52, c - .45), (c + .45, c + .52)): m.rib("TileJoint", e, a, b_, 0, 2.17, 0, .05, "flr")
    m.rib("TileJoint", e, c - .52, c + .52, 2.1, 2.17, 0, .05, "ftb"); m.rib("Steel", e, c - .4, c - .28, 1, 1.03, .02, .08); m.sign(e, c, 2.45, .03, .9, .26, "WC", (250, 244, 230), glow=True)
    # inner side of the front between and beside the windows
    f = face(WEST, GLASS - .04, EAST, GLASS - .04, N); at = lambda x: abs(x - f.p[0])
    m.panel("Wall", f, 0, f.L, TOP - .05, CEIL)
    for x0, x1 in ((WEST, 300.44), (307.5, 309.44)): a, b_ = sorted((at(x0), at(x1))); m.panel("Wall", f, a, b_, 0, TOP)
    tile_column(PX(1002), PX(1065), IZ(570), GLASS); tile_column(WEST, 300.3, IZ(575), GLASS)
    m.panel("Wall", face(EAST, GLASS, EAST, SIDE, W), 0, abs(SIDE - GLASS), 0, CEIL)


def tile_column(x0, x1, z0, z1):
    for e, d in ((face(x0, z0, x1, z0, N), 1), (face(x0, z0, x0, z1, W), x0 > WEST), (face(x1, z0, x1, z1, O), 1)):
        if not d: continue
        boards(e, 0, e.L, 0, 1.42, .02, cap=True); tiled(e, 0, e.L, 1.42, CEIL)


# ---- kitchen and counters ----------------------------------------------------------------------------------------
def counter(e, a, b, top, deep, skin, gap=.1):
    """Counter front with a marble top and a strip of light along the floor. The face is its front."""
    if skin == "tile": tiled(e, a, b, gap, top - .09)
    else: boards(e, a, b, gap, top - .09)
    m.panel("Globe", e, a, b, 0, .04, -.05); m.panel("Groove", e, a, b, .035, gap, -.05); m.rib("Groove", e, a, b, gap, gap, -.05, 0, "b")
    m.rib("Marble", e, a - .03, b + .03, top - .09, top, -deep, .06, "flrtbk"); m.panel("Wall", e.shifted(-deep + .05).flip(), e.L - b, e.L - a, 0, top - .09)


def ribbed(e, a, b, y0=2.5, y1=3.3):
    """Band of ribbed glass in a walnut frame above the counter, lit from inside."""
    m.panel("Ribbed", e, a, b, y0, y1, -.02); m.panel("LitWhite", e, a, b, y1 - .2, y1 - .13, -.005)
    for t in bays(b - a, .1)[1:-1]: m.panel("Ribs", e, a + t - .02, a + t + .02, y0, y1, .012)
    for y in (y0 - .06, y1): m.rib("Walnut", e, a, b, y, y + (.06 if y < y0 else .14), -.1, .07 if y < y0 else .13, "ftb")
    for t in bays(b - a, 2.3): m.rib("Walnut", e, max(a, a + t - .05), min(b, a + t + .05), y0, y1, -.05, .06, "flr")
    m.panel("Ribbed", e.shifted(-.1).flip(), e.L - b, e.L - a, y0 - .06, y1)


def kitchen():
    front, leg, end = face(KITCHEN, FRONT, LEG, FRONT, S), face(LEG, FRONT, LEG, SIDE, W), face(LEG, SIDE, EAST, SIDE, S)
    at = lambda x: abs(x - front.p[0]); span = lambda p, q: sorted((at(p), at(q)))
    # walls above, ribbed glass, leaning mirror
    m.panel("Wall", front, 0, front.L, 3.44, CEIL); tiled(leg, 0, leg.L, 3.44, CEIL); tiled(end, 0, end.L, 3.44, CEIL)
    m.prism("Walnut", rect(LEG - .13, LEG + .06, SIDE - .06, SIDE + .13), 2.44, 3.44, True, True)
    ribbed(front, 0, front.L); ribbed(leg, 0, leg.L); ribbed(end, 0, end.L)
    q = leaning(front, at(PX(1010)), 3.62, 4.85, 3.7, .08, .45, turn=-2); logo(w=1.35, **shift(q, -.5, .1))
    m.beam("Walnut", (EAST - .07, 0, SIDE + .02), (EAST - .07, 3.44, SIDE + .02), .14); m.beam("Walnut", (KITCHEN - .02, 0, FRONT + .02), (KITCHEN - .02, 3.44, FRONT + .02), .16)
    m.flat("Wall", rect(KITCHEN, EAST, BACK, FRONT), 3.42, False); m.flat("Wall", rect(LEG, EAST, FRONT, SIDE), 3.42, False)
    # tiled walls of the kitchen, up past the ceiling, so that nobody climbs out over the oven
    back = face(KITCHEN, BACK, EAST, BACK, S); tiled(back, 0, back.L, 0, CEIL)
    side = face(EAST, BACK, EAST, SIDE, W); tiled(side, 0, side.L, 0, CEIL); e = face(KITCHEN, BACK, KITCHEN, FRONT, O); tiled(e, 0, e.L, 0, CEIL)
    # counters: bar, low shelf with the glass display, grill, the leg with the copper pots
    A, B, C = PX(980), PX(1160), LEG
    counter(front, *span(KITCHEN, A), 1.12, .85, "wood"); counter(front, *span(A, B), .62, .85, "wood"); counter(front, *span(B, C), .92, .85, "wood")
    counter(leg, 0, leg.L, .92, .85, "tile"); counter(end, *sorted((abs(LEG - end.p[0]), abs(LEG + .85 - end.p[0]))), .92, .3, "tile")
    m.flat("Marble", rect(LEG, LEG + .85, FRONT - .85, FRONT), .92)
    F.fridge_display(m, (A + B) / 2, FRONT - .42, 0, .62, length=B - A - .25); F.grill(m, (B + C) / 2, FRONT - .42, 0, .92, length=1.5)
    for p in (320, 366, 411, 456): F.pot(m, LEG + .42, IZ(p), 90, .92)
    F.pans(m, EAST - .03, IZ(385), 90, 2.02, length=2.9)
    e = face(KITCHEN, IZ(168), PX(965), IZ(168), S); m.block("Marble", KITCHEN, PX(965), .86, .92, BACK, BACK + .75); m.panel("Wall", face(KITCHEN, BACK + .7, PX(965), BACK + .7, S), 0, PX(965) - KITCHEN, 0, .86)
    F.coffee_machine(m, PX(890), BACK + .4, 0, .92); F.range_line(m, PX(1178), BACK + .02 + .4, 0, FLOOR, length=4.2); F.oven(m, EAST - .5, BACK + .45, 0, FLOOR)
    for x in np.linspace(KITCHEN + .8, LEG - .5, 6): F.globe(m, x, FRONT - .3, 3.4, 2.02, r=.16)
    for z in (IZ(345), IZ(400), IZ(455)): F.globe(m, LEG + .42, z, 3.4, 2.02, r=.16)
    # soup shelf in the east wall
    e = face(EAST, IZ(495), EAST, IZ(648), W); L = e.L; y0, y1 = .62, 2.12
    boards(e, 0, L, 0, y0, .3, "Wall", "Joint", cap=None); boards(e, 0, L, y1, 2.62, .3, "Wall", "Joint", cap=None); m.rib("Wall", e, 0, L, y0, y0, 0, .3, "t"); m.rib("Wall", e, 0, L, y1, 2.62, 0, .3, "tblr"); m.rib("Wall", e, 0, L, 0, y0, 0, .3, "lr")
    for a, b in ((0, .08), (L - .08, L)): m.rib("Wall", e, a, b, y0, y1, 0, .3, "flr")
    m.panel("LitWhite", e, .08, L - .08, y1 - .04, y1, .02)
    for i in range(5):
        y = y0 + i * .3; m.rib("Marble", e, .08, L - .08, y, y + .025, 0, .27, "ftb"); F.jars(m, EAST - .15, IZ(571.5), 90, y + .025, length=L - .3, seed=10 + i, colors=("JarGreen", "JarGreen", "JarYellow") if i == 1 else ("JarRed", "JarYellow", "JarYellow"), h=.19)
    m.sign(e, L / 2, 2.37, .315, 1.1, .24, "ÇORBA", (150, 98, 62), font="Garamond")
    q = leaning(e, L / 2, 3.0, 4.35, 2.1, .06, .38, turn=3); logo(w=1.2, **shift(q, 0, .12))


# ---- the front ---------------------------------------------------------------------------------------------------
def leaf(p, q, handle_at):
    """One glazed door leaf between two plan points: frame, pane, short curtain, bar handle, seen from both sides."""
    e = Edge(p, q); L = e.L; f = .085
    for a, b, y0, y1 in ((0, f, .02, HEAD - .02), (L - f, L, .02, HEAD - .02), (f, L - f, HEAD - .12, HEAD - .02), (f, L - f, .02, .16)): m.rib("Metal", e, a, b, y0, y1, -.03, .03, "flrtbk")
    m.panel("Pane", e, f, L - f, .16, HEAD - .12); m.panel("Pane", e.flip(), f, L - f, .16, HEAD - .12, .004)
    t = .16 if handle_at == 0 else L - .16
    for d in (-.1, .06): m.rib("Metal", e, t - .02, t + .02, .85, 1.6, d, d + .04, "flrtbk")
    return e


def shopfront():
    e = face(WEST, GLASS, EAST, GLASS, S); at = lambda x: abs(x - e.p[0]); inside = e.flip()
    for n, (x0, x1, d0, d1) in enumerate(BAYS):
        for a, b, y0, y1 in ((x0, d0, .1, HEAD), (d1, x1, .1, HEAD), (x0, d0, HEAD, TOP), (d0, d1, HEAD, TOP), (d1, x1, HEAD, TOP)):
            p, q = sorted((at(a), at(b))); m.panel("Pane", e, p, q, y0, y1); m.panel("Pane", inside, e.L - q, e.L - p, y0, y1, .004)
        for x in (x0 + .04, d0 - .04, d1 + .04, x1 - .04): m.fin("Metal", e, at(x), .09, 0, TOP, -.06, .08, "k")
        p, q = sorted((at(x0), at(x1)))
        for y in (HEAD + .04, TOP - .05): m.rib("Metal", e, p, q, y - .05, y + .05, -.06, .08, "ftbk")
        for a, b in ((x0, d0), (d1, x1)): p, q = sorted((at(a), at(b))); m.rib("Metal", e, p, q, 0, .1, -.06, .08, "ftbk")
        c = (d0 + d1) / 2
        leaves = [leaf((d0, GLASS), (c - .01, GLASS), 1)] + ([leaf((d1, GLASS), (c + .01, GLASS), 1)] if n == 0 else [leaf((d1, GLASS + .03), (d1 + .12, GLASS + .03 + (d1 - c)), 1)])
        if n: door = leaves
        for x, w in ((x0 + .75, 1.3), (x1 - .75, 1.3)): F.curtain(m, x, GLASS - .24, 0, FLOOR + .02, TOP - .03, w)
        m.beam("Brass", (x0, TOP - .02, GLASS - .24), (x1, TOP - .02, GLASS - .24), .03)
    # entrance: short curtains on both leaves, the hanging sign on the fixed one, which shows its face outside and inside
    a = door[0]; mid = a.plan(a.L / 2); F.curtain(m, mid[0], mid[1] - .05, 0, .2, 1.32, a.L - .2, gather=.03)
    b = door[1]; mid = b.plan(b.L / 2); F.curtain(m, mid[0] - .05, mid[1], 90, .2, 1.32, b.L - .2, gather=.03)
    for f_ in (e, inside):
        t = abs((BAYS[1][2] + (BAYS[1][2] + BAYS[1][3]) / 2) / 2 - f_.p[0]); q = leaning(f_, t, 1.72, 2.36, .92, .05, .07, mirror=False, frame=.07); logo(w=.62, **shift(q, 0, .07))
        for s in (-.2, .2): m.beam("Black", f_.at(t + s, 2.4, .06), f_.at(t, 2.78, .06), .012, caps=False)


# ---- dining room -------------------------------------------------------------------------------------------------
def around(chair, x, z, r, yaws, y=FLOOR):
    """Chairs at distance r from (x, z), each facing it. yaw as for the chair itself: 0 looks toward +Z."""
    for a in yaws: chair(m, x + r * sin(radians(a)), z - r * cos(radians(a)), a, y)


def pairs(chair, x, z, dx, dz, y=FLOOR):
    for s in (-1, 1):
        for k in ((-dz, dz) if dz else (0,)): chair(m, x + s * dx, z + k, -90 if s < 0 else 90, y)


def dining():
    for p in (343, 392, 470, 518):
        F.table_striped(m, PX(612), IZ(p), 0, FLOOR, size=.8); F.chair_cane(m, PX(612) + .66, IZ(p), 90, FLOOR)
    for px in (752, 861, 970):
        for py in (393, 490): F.table_striped(m, PX(px), IZ(py), 45, FLOOR); around(F.chair_cane, PX(px), IZ(py), .7, (45, 135, 225, 315))
    for px in (686, 789, 892): F.table_marble(m, PX(px), IZ(592), 90, FLOOR, length=1.5, width=.9); pairs(F.chair_cane, PX(px), IZ(592), .66, .33)
    x, z = PX(1115), IZ(457); F.table_long(m, x, z, 90, FLOOR, length=3.0, width=1.05)
    for s in (-1, 1):
        for k in range(4): F.chair_cane(m, x + s * .72, z + (k - 1.5) * .66, -90 if s < 0 else 90, FLOOR)
    F.chandelier(m, x, z, 90, CEIL, 2.05)
    F.till(m, PX(1065) + .42, IZ(592), -90, FLOOR); e = face(PX(1065) + .8, IZ(550), PX(1065) + .8, IZ(634), O); m.sign(e, e.L / 2, .93, .03, .72, .17, "K A S A", (190, 150, 104), font="Garamond")
    e = face(PX(1065), IZ(570), PX(1065), GLASS, O); q = leaning(e, abs(IZ(606) - e.p[1]), 1.78, 2.6, 1.05, .03, .04, mirror=False, frame=.08); logo(w=.78, shade=True, **shift(q, 0, .09))
    F.plant(m, WEST + .85, IZ(612), 20, FLOOR, h=2.3); F.plant(m, PX(972), IZ(612), 200, FLOOR, h=2.3)
    for px, py, low, r in ((612, 368, 2.3, .19), (612, 494, 2.15, .19), (752, 440, 2.35, .24), (861, 393, 2.05, .19), (861, 490, 2.4, .24), (970, 440, 2.1, .22), (686, 590, 2.15, .19), (789, 575, 2.45, .24), (892, 590, 2.1, .19), (1075, 330, 2.25, .19), (1240, 560, 2.4, .24)): F.globe(m, PX(px), IZ(py), CEIL, low, r=r)
    F.globe(m, PX(1100), IZ(630), CEIL, 1.95, r=.2)
    for px, py, y in ((640, 440, 3.2), (800, 380, 3.2), (870, 560, 3.2), (1115, 457, 2.9), (1240, 590, 3.2)): m.light(PX(px), y, IZ(py), 8, .34)
    m.light(PX(900), 2.3, FRONT - 1.2, 6, .30); m.light(PX(1180), 2.3, FRONT - 1.2, 6, .30); m.light(LEG + 1.2, 2.3, IZ(400), 5, .30); m.light(PX(739), 2.4, IZ(220), 4, .19)


# ---- terrace -----------------------------------------------------------------------------------------------------
def planter(x0, z0, x1, z1, outside, marks, ends=(0, 0)):
    """Box with loose shrubs and a glass screen with the logo. The line runs along its outer edge."""
    e = face(x0, z0, x1, z1, outside); w, h, top = .42, .56, 1.5; r = [e.plan(0), e.plan(e.L), e.plan(e.L, -w), e.plan(0, -w)]
    m.prism("Box", ccw(r), 0, h, top=False); m.flat("Soil", ccw(r), h - .03); inner = offset(r, -.03)
    m.moulding("Box", r, [(0, h), (0, h + .02), (-.05, h + .02), (-.05, h - .04)])
    n = max(1, round(e.L / 1.75)); B = bays(e.L, e.L / n)
    m.panel("Pane", e, 0, e.L, h, top, -.05); m.panel("Pane", e.flip(), 0, e.L, h, top, .054)
    for t in B: t = min(max(t, .03), e.L - .03); m.rib("Metal", e, t - .025, t + .025, h - .02, top + .05, -.08, -.03, "flrtk")
    yaw = degrees(atan2(e.u[1], e.u[0])); c = e.plan(e.L / 2, -w / 2 - .02); F.shrub(m, c[0], c[1], yaw, h - .03, length=e.L - .1, width=.26, h=.38)
    for a, b in zip(B, B[1:]):
        if b - a > .9 and marks: c = min(.78, (b - a) * .55); logo(e, (a + b) / 2, 1.14, -.03, c, "word", both=True); logo(e, (a + b) / 2, 1.14, -.03, c, "line")
    for t in B[1:-1:2] or B[:1]:
        m.beam("Black", e.at(t, h, -.2), e.at(t, h + .42, -.2), .03); m.beam("Globe", e.at(t, h + .42, -.2), e.at(t, h + .52, -.2), .06)


def terrace():
    x0, x1, z0, z1, y = PX(523), EAST, GLASS + .02, TZ(1086), .035
    ground = box(x0, z0 + .68, x1, z1).union(box(300.44, z0 - .1, 307.5, z0 + .7)).union(box(309.44, z0 - .1, 316.5, z0 + .7))
    m.flat("Paving", list(ground.exterior.coords)[:-1], y); m.wall("Joint", [(x0, z0 + .68), (x0, z1), (x1, z1), (x1, z0 + .68)][::-1], 0, y, closed=False); m.wall("Joint", [(x0, z0 + .68), (x0, z1), (x1, z1), (x1, z0 + .68)], 0, y, closed=False)
    for x in np.arange(x0 + .85, x1, .85): m.flat("Joint", rect(x - .008, x + .008, z0 + .7, z1), y + .006)
    for k, z in enumerate(np.arange(z0 + .9, z1, .6)): m.flat("Joint", rect(x0, x1, z - .008, z + .008), y + .006)
    for px in (610, 741, 870, 1015, 1141):
        x = PX(px); F.table_marble(m, x, TZ(728), 90, y, length=1.5, width=.88, legs="TableRed"); pairs(F.chair_red, x, TZ(728), .72, .36, y)
    for px in (617, 744, 872, 1003, 1137): F.table_striped(m, PX(px), TZ(843), 45, y, legs="TableRed"); around(F.chair_teak, PX(px), TZ(843), .8, (45, 135, 225, 315), y)
    for px in (613, 750, 865, 1006, 1128):
        x = PX(px); F.table_marble(m, x, TZ(940), 90, y, length=.8, width=.88, legs="TableRed"); pairs(F.chair_red, x, TZ(940), .72, 0, y)
        F.table_marble(m, x, TZ(1020), 90, y, length=1.45, width=.88, legs="TableRed"); pairs(F.chair_red, x, TZ(1020), .72, .36, y)
    for py in (889, 1003):
        F.table_marble(m, PX(1353), TZ(py), 0, y, length=.8, width=.8, legs="TableRed"); F.chair_red(m, PX(1353), TZ(py) - .68, 0, y); F.chair_red(m, PX(1353), TZ(py) + .68, 180, y)
    F.sideboard(m, PX(1355), TZ(778), 90, y, length=1.4)
    for px in (682, 934, 1186): F.parasol(m, PX(px), TZ(972), 0, y, size=4.4, h=3.1)
    F.plant(m, PX(1352), TZ(706), 40, y, h=2.2); F.plant(m, PX(1160), TZ(1052), 10, y, h=2.2); F.plant(m, PX(568), TZ(1052), 100, y, h=2.0)
    planter(PX(523), TZ(684), PX(523), TZ(1085), W, True); planter(PX(523) + .43, TZ(1085), PX(1192), TZ(1085), S, True)
    planter(EAST, TZ(684), EAST, TZ(1085), O, True); planter(PX(1318), TZ(1085), EAST - .43, TZ(1085), S, True)
    m.light(PX(740), 2.5, TZ(900), 7, .19); m.light(PX(1060), 2.5, TZ(900), 7, .19)


for r in ((WEST - .4, EAST + .4, CEIL, CEIL + .5, BACK - .4, GLASS + .1), (KITCHEN - .1, EAST + .4, 3.42, CEIL, BACK - .4, FRONT - .1), (LEG + .1, EAST + .4, 3.42, CEIL, FRONT - .1, SIDE - .1),
          (PX(700) - .1, KITCHEN, 3.05, CEIL, IZ(165) - .3, IZ(297) - .1)): m.solid(*r)
# and the shell itself, just behind the drawn walls: floor, back, west, east, washrooms, end of the corridor
for r in ((WEST - .4, EAST + .4, -.6, FLOOR, BACK - .4, GLASS + .1), (KITCHEN - .1, EAST + .4, -.4, CEIL, BACK - .4, BACK - .02), (WEST - .4, WEST - .02, -.4, CEIL, IZ(297) - .4, GLASS), (EAST + .02, EAST + .4, -.4, CEIL, BACK - .4, GLASS - .15),
          (WEST - .4, PX(700) - .02, -.4, CEIL, IZ(165) - .4, IZ(297) - .02), (PX(700) - .1, KITCHEN, -.4, CEIL, IZ(165) - .4, IZ(165) - .02)): m.solid(*r)
shell(); kitchen(); shopfront(); dining(); terrace()
if __name__ == "__main__":
    m.export()
