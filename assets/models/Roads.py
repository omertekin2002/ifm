"""Roads round the campus: carriageways, kerbs, pavements, markings, rails, bridges, viaducts, verges.
The network near the campus is traced from the satellite mosaic (levels taken into account); everything further out is OpenStreetMap
((c) OpenStreetMap contributors, ODbL 1.0). Levels: ring_level() for the ring road, tools/campus/terrain.py for the rest.
Carriageways of one level zone are merged before meshing, so junctions have no gaps, and every zone has its own height function, so
roads that pass close by at another level cannot pull each other out of shape.
Import gives the plan (U asphalt, K kerbs, P pavements, level functions); running the script builds the meshes.
Run: ~/.cache/ifm-dem/venv/bin/python assets/models/Roads.py              the model
     ~/.cache/ifm-dem/venv/bin/python assets/models/Roads.py --cap FILE    terrain.json lowered where it would stick out of a road
IFC_TERRAIN=FILE builds on another terrain."""
import random
from kit import *
from site_levels import RING, ring_level
from shapely.geometry import LineString, MultiLineString, Polygon, Point, box
from shapely.ops import unary_union, linemerge, substring
from shapely import prepare, distance, box as bounds
from shapely.strtree import STRtree
from scipy.interpolate import PchipInterpolator
import scipy.ndimage as ndi

T = json.load(open(os.environ.get("IFC_TERRAIN") or os.path.expanduser("~/.cache/ifm-dem/terrain.json"))); _H = np.array(T["h"])
terrain = lambda x, z: float(ndi.map_coordinates(_H, [[(z - T["z0"]) / T["grid"]], [(x - T["x0"]) / T["grid"]]], order=1, mode="nearest")[0])
WIDTH = dict(motorway=10.8, trunk=10.4, primary=9.6, secondary=9.5, tertiary=8, unclassified=6.5, residential=6, living_street=5.5, motorway_link=7.4, trunk_link=7.4, primary_link=6.6, secondary_link=6.6, tertiary_link=6)
LANES = dict(motorway=3, trunk=2, primary=2, secondary=2, tertiary=2, residential=0, motorway_link=1, trunk_link=1, primary_link=1, secondary_link=1)
FAST = {"motorway", "trunk", "motorway_link", "trunk_link"}
lerp = lambda a, b, t: a + (b - a) * t
smooth = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1.0, max(0.0, t)))
polys = lambda g: [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .05]
lines = lambda g, least=.5: [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length > least]
ringof = lambda r: [tuple(p[:2]) for p in list(r.coords)[:-1]]


def _u(a, b):
    L = hypot(b[0] - a[0], b[1] - a[1]) or 1e-9; return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


class Path:
    """Centre line in plan with width and level per point."""
    def __init__(s, pts, w=8.0, y=None, bend=4):
        P = [pts[0]] + [q for p, q in zip(pts, pts[1:]) if hypot(q[0] - p[0], q[1] - p[1]) > .3]
        s.p = [tuple(p[:2]) for p in (spline([p[:2] for p in P], bend) if bend > 1 and len(P) > 2 else P)]
        s.line = LineString(s.p); s.cum = np.concatenate([[0], np.cumsum([hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(s.p, s.p[1:])])]); s.L = float(s.cum[-1])
        if hasattr(w, "__len__"): k = [s.line.project(Point(q[:2])) for q, _ in w]; v = [c for _, c in w]; s.w = lambda d, k=k, v=v: float(np.interp(d, k, v))
        else: s.w = lambda d, w=w: w
        if y is not None:
            k = [s.line.project(Point(q[:2])) for q, _ in y]; o = np.argsort(k); s._k, s._v = np.array(k)[o], np.array([c for _, c in y])[o]
        s.wide = max(s.w(d) for d in np.linspace(0, s.L, 12))
    def y(s, d): return float(np.interp(d, s._k, s._v))
    def ylevel(s, x, z): return s.y(s.line.project(Point(x, z)))
    def at(s, d, off=0.0):
        """Point at distance d, `off` to the side on which +Z lies when the path runs toward +X."""
        i = min(max(int(np.searchsorted(s.cum, d)) - 1, 0), len(s.p) - 2); a, b = s.p[i], s.p[i + 1]; u = _u(a, b); t = d - s.cum[i]
        n = (-u[1], u[0])
        return (a[0] + u[0] * t + n[0] * off, a[1] + u[1] * t + n[1] * off)
    def side(s, f, step=5.0, d0=0.0, d1=None, extra=0.0):
        """Line parallel to the path: f = -1 / +1 for the edges, fractions for lanes."""
        d1 = s.L if d1 is None else d1; n = max(1, ceil((d1 - d0) / step)); D = [d0 + (d1 - d0) * i / n for i in range(n + 1)]
        return [s.at(d, f * s.w(d) / 2 + (extra if f > 0 else -extra if f < 0 else 0)) for d in D]
    def area(s, more=0.0, step=4.0):
        q = Polygon(s.side(-1, step, extra=more) + s.side(1, step, extra=more)[::-1]).buffer(0)
        return q if q.geom_type == "Polygon" and q.area > .7 * s.L * s.w(s.L / 2) else s.line.buffer(s.wide / 2 + more, cap_style=2)


# ---- 1. ring road: distance of the campus-side kerb from the plot line (width of the pavement) and width of the carriageway ---------
CAMPUS = Polygon(RING); PLOT = CAMPUS.buffer(-8.5, join_style=2); _E = PLOT.exterior; _EL = _E.length
station = lambda x, z: _E.project(Point(x, z))
SECT = [(-506.1, 60, 2.0, 8.0), (-506.1, 38, 2.0, 12.9), (-506.1, -36, 2.0, 12.9), (-502.5, -62, 1.7, 11.2), (-493, -84, 1.5, 10.3), (-425, -157, 1.6, 10.4), (-405, -160.4, 4.6, 13.8), (-380, -160.5, 5.2, 14.5), (-160, -162.1, 5.2, 14.5), (-130, -162.3, 3.6, 13.8),
        (-100, -162.5, 2.6, 13.2), (40, -163.5, 2.6, 12.4), (142, -160, 2.4, 12.4), (230, -127, 2.4, 12.6), (345, -128, 2.4, 12.2), (400, -143, 2.4, 12.2), (438, -154, 2.2, 12.6), (470, -157, 2.0, 11.4), (488, -142, 2.0, 10), (497, -115, 2.0, 9.6), (470, -55, 2.0, 9.6), (440, -4, 2.0, 9.6),
        (406, 44, 2.2, 10), (340, 112, 3.4, 11.2), (300, 124.6, 4.8, 13.2), (229, 146.3, 4.6, 14.6), (205, 150.5, 5.0, 13.6), (180, 154, 5.6, 12.6), (160, 156.7, 5.4, 13.0), (137, 159.4, 5.2, 13.2), (120, 159.7, 5.0, 13.6), (92, 160, 4.7, 15), (60, 160.2, 4.4, 15.6), (-20, 160.7, 4.1, 15.6),
        (-48, 160.7, 3.7, 14), (-60, 160.7, 3.5, 12.8), (-140, 160.7, 3.2, 12.8), (-200, 160.7, 3.1, 13.4), (-236, 160.7, 3.1, 12.2), (-262, 160.7, 3.1, 10.4), (-300, 160.7, 3.1, 10.4), (-334, 160.7, 3.1, 11.6), (-350, 160.7, 3.1, 9.4), (-366, 160.7, 3.1, 7.4), (-384, 160.7, 3.1, 6.4), (-470, 160, 3.1, 6.4), (-500, 150, 2.6, 7.4), (-506.1, 125, 2.0, 8.0)]
_S = sorted((station(x, z), p, w) for x, z, p, w in SECT); _S = [(_S[-1][0] - _EL, *_S[-1][1:])] + _S + [(_S[0][0] + _EL, *_S[0][1:])]; _S = np.array(_S)
pw = lambda s: (float(np.interp(s % _EL, _S[:, 0], _S[:, 1])), float(np.interp(s % _EL, _S[:, 0], _S[:, 2])))


def _nrm(s):
    a, b = _E.interpolate((s - 5) % _EL), _E.interpolate((s + 5) % _EL); u = _u((a.x, a.y), (b.x, b.y)); n = (u[1], -u[0]); q = _E.interpolate(s % _EL)
    return n if not PLOT.contains(Point(q.x + n[0], q.y + n[1])) else (-n[0], -n[1])


def ringline(f, s0, s1, step=3.0):
    """Line along the ring road between stations; f(p, w) = distance from the plot line."""
    if s1 < s0: s1 += _EL
    n = max(1, round((s1 - s0) / step)); out = []
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n; q = _E.interpolate(s % _EL); k = _nrm(s); d = f(*pw(s)); out.append((q.x + k[0] * d, q.y + k[1] * d))
    return out


def ringstrip(f, g, s0=0.0, s1=None, step=3.0):
    """Area along the ring road between two such lines."""
    whole = s1 is None; s1 = _EL if whole else s1; a, b = ringline(f, s0, s1, step), ringline(g, s0, s1, step)
    if whole:
        o, i = Polygon(b).buffer(0), Polygon(a).buffer(0); return o.difference(i)
    return Polygon(a + b[::-1]).buffer(0)


kerbin, kerbout = lambda p, w: p, lambda p, w: p + w
RINGWAY = ringstrip(kerbin, kerbout)
# split level north of H: the outer half stays high behind a panel wall
split = lambda x: float(np.interp(x, [-407, -375, -330, -290, -250, -225], [0, .5, 1, 1, .5, 0]))
NORTH = box(-409, -230, -223, -150); WALLW = .8; LOW = 6.3
WALLSTRIP = ringstrip(lambda p, w: p + LOW, lambda p, w: p + LOW + WALLW, station(-409, -160.4), station(-223, -161.6)) if station(-409, -160.4) < station(-223, -161.6) else ringstrip(lambda p, w: p + LOW, lambda p, w: p + LOW + WALLW, station(-223, -161.6), station(-409, -160.4))
_a, _b = sorted((station(-409, -160.4), station(-223, -161.6))); UPPER = ringstrip(lambda p, w: p + LOW + WALLW, kerbout, _a, _b); RINGLOW = RINGWAY.difference(UPPER).difference(WALLSTRIP)
upper_level = lambda x, z: (lambda r: r + split(x) * (-1.55 - r))(ring_level(x, z))

# ---- 2. motorway: four carriageways, edges read off the mosaic at stations along X ------------------------------------------------
_MX = [-560, -480, -400, -300, -200, -160, -60, 0, 60, 140, 200, 230, 300, 340, 400, 440, 500, 558]
MW = dict(A=([222.5, 224.4, 225.8, 230.4, 237.6, 240.2, 241.6, 240.4, 237.2, 231, 222.4, 216.4, 204.6, 197.6, 185.4, 175, 157.6, 136.2], [230.4, 232.1, 235.4, 241.6, 246.9, 247.8, 248.8, 248.4, 244.8, 238.2, 231.6, 227.6, 214.4, 206.6, 192.8, 183, 166, 145.6]),
          B=([235, 237.4, 240, 245.2, 250.4, 251.8, 251.8, 251, 248, 242.4, 235.2, 231, 217.4, 209, 192.8, 183, 166, 145.6], [244.9, 247, 251.2, 255.8, 258.8, 259.4, 259.6, 258.8, 256.4, 250.3, 243, 239, 226, 215.4, 200, 190.8, 174.6, 155.4]),
          C=([251.2, 253, 255.8, 260.8, 264.5, 265, 264.5, 264, 260.9, 255.4, 247.8, 243.2, 230.4, 220.8, 205.4, 195.4, 179.2, 159.4], [260.9, 263, 266.2, 270.2, 272, 272.6, 272.8, 272, 268.8, 264, 256, 251.4, 238, 230, 215, 205, 189, 173]),
          D=([266.2, 268, 270.4, 273.6, 275.6, 276.6, 278, 276.4, 272.6, 268, 260, 254.8, 241, 233, 218.5, 208.5, 195.5, 183.6], [275, 276.9, 280.4, 282.6, 284, 284.4, 285.6, 285, 281.4, 276, 268.4, 264.8, 254.4, 246.6, 235.2, 226, 208, 194]))
MAIN = LineString([(-1100, 240), (-784, 235), (-448, 250), (-395, 251), (-291, 257), (-182, 261), (-63, 262), (91, 254), (213, 239), (332, 218), (455, 193), (533, 165), (607, 131), (709, 78)]); _my = [-14.9, -14.9, -13.9, -13.6, -13.1, -12.2, -10.9, -9, -7.9, -7, -6.2, -5.6, -5, -4.8]; _mk = [MAIN.project(Point(c)) for c in MAIN.coords]
main_level = lambda x, z: float(np.interp(MAIN.project(Point(x, z)), _mk, _my))
_edge = {k: tuple(PchipInterpolator(_MX, v) for v in e) for k, e in MW.items()}
top = lambda k, x: float(_edge[k][0](x)); bot = lambda k, x: float(_edge[k][1](x))
XW, XE = -395, 555                                                 # ends of the traced part that lies on the ground
_xs = [float(v) for v in np.linspace(XW, XE, 160)]
_xsv = [float(v) for v in np.linspace(-560, XW, 24)]


def mline(k, f, x0=XW, x1=XE, step=6.0, off=0.0):
    """Line along a carriageway: f = 0 campus-side edge, 1 the other; off shifts it square to the road (+ = south-west)."""
    n = max(1, round((x1 - x0) / step)); P = [(x, lerp(top(k, x), bot(k, x), f)) for x in np.linspace(x0, x1, n + 1)]
    return shift(P, off) if off else P


def shift(P, off):
    """Parallel line, `off` to the right-hand side in plan (for a line toward +X that is +Z)."""
    out = []
    for i, p in enumerate(P):
        u = _u(P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]); out.append((p[0] - u[1] * off, p[1] + u[0] * off))
    return out


LANE = {k: Polygon(mline(k, 0) + mline(k, 1)[::-1]).buffer(0) for k in "ABCD"}
MOTORWAY = unary_union(list(LANE.values()))
STRIPS = dict(AB=Polygon(mline("A", 1) + mline("B", 0)[::-1]).buffer(0), BC=Polygon(mline("B", 1) + mline("C", 0)[::-1]).buffer(0), CD=Polygon(mline("C", 1) + mline("D", 0)[::-1]).buffer(0))

# ---- 3. slip roads, bridges, loop, second level ------------------------------------------------------------------------------------
OSM = T["roads"]
def osm(i, x0=-9e9, x1=9e9, z0=-9e9, z1=9e9): return [((p[0], p[2]), p[1]) for p in OSM[i]["pts"] if x0 <= p[0] <= x1 and z0 <= p[2] <= z1]


def slip(pts, w, src, kind="slip"):
    """Slip road: traced plan, level of the mapped road beside it (src = its number) or a profile of its own."""
    q = Path(pts, w, y=[y for i in src for y in (osm(i) if isinstance(i, int) else [i])]); q.kind = kind; return q


SLIP = dict(
    west=slip([(-228, 176.4), (-235.4, 177), (-250.8, 182.4), (-266, 191.4), (-281.5, 201), (-297, 209.6), (-310.8, 218), (-323, 225), (-337, 228.8), (-352, 229.6)], [((-228, 176.4), 5), ((-250.8, 183.5), 7.6), ((-323, 225), 8), ((-352, 229.6), 5)], (196,)),
    loop=slip([(-212, 242), (-224.6, 238.4), (-238.5, 232.7), (-249, 222.7), (-253, 210.4), (-251.5, 198.8), (-244.6, 189.6), (-233.8, 184.5), (-221.5, 183.5), (-209.2, 186.5), (-198.5, 193.5), (-191, 202.7), (-186.6, 213.5), (-185, 224), (-184.6, 236.8)], [((-212, 242), 5), ((-238.5, 232.7), 8.4), ((-209.2, 186.5), 8.6), ((-191, 202.7), 7.6), ((-184.6, 236.8), 6.4)], [((-212, 242), -12.6), ((-238.5, 232.7), -12.3), ((-253, 210.4), -11.3), ((-244.6, 189.6), -10.6), ((-233.8, 184.5), -10.1), ((-221.5, 183.5), -9.3), ((-209.2, 186.5), -8.4), ((-198.5, 193.5), -7.7), ((-186.6, 213.5), -7.1), ((-184.6, 236.8), -6.4)]),
    turn=slip([(-150, 175.4), (-156, 177.4), (-167, 181.6), (-174.6, 190.6), (-178.7, 201.6), (-180.6, 214), (-181.6, 226), (-181.9, 236.8)], [((-150, 175.4), 5.5), ((-167, 181.6), 7.4), ((-180.6, 214), 6.4), ((-181.9, 236.8), 5.8)], (186,)),
    mid=slip([(-32, 178.2), (-46, 180), (-58.5, 185.4), (-70.8, 194), (-83, 204.8), (-92.3, 213.4), (-103, 223.6), (-113.8, 231.6), (-126.2, 237.3), (-141.5, 240.6), (-156, 242.4)], [((-32, 178.2), 5), ((-58.5, 185.4), 7.6), ((-126.2, 237.3), 8), ((-156, 242.4), 5)], (197,)),
    east=slip([(56, 178), (68, 180), (80, 183.2), (90.8, 187.2), (101.5, 195), (112.3, 203.4), (121.5, 212.8), (132.3, 221.4), (143, 226), (158.5, 228.2), (176, 228)], [((56, 178), 5), ((90.8, 187.2), 7.4), ((132.3, 221.4), 8), ((176, 228), 6)], (198,)),
    # south side
    s218=slip([(-262, 279.6), (-246, 281.8), (-232, 284.6), (-222, 290.4), (-214.6, 298), (-208, 308), (-206.4, 316), (-206.6, 324), (-209.4, 331.4), (-213, 339), (-218.7, 345.2), (-225.1, 353.3)], [((-262, 279.6), 5), ((-240, 283), 7.6), ((-225, 353), 7.6)], (218,)),
    s200=slip([(-160, 281.6), (-146, 283.2), (-133, 288), (-122.3, 294), (-112, 301.4), (-103.4, 310.4), (-96.2, 318.6), (-90, 326.2), (-85, 331.4), (-79.7, 337.2), (-68.4, 344.1), (-54.2, 350.2)], [((-160, 281.6), 5), ((-133, 288), 7.6), ((-54, 350), 7.6)], (200,)),
    s199=slip([(206, 263.6), (194, 267.4), (182, 271.6), (170, 276.6), (160, 282.6), (152.6, 291), (146.4, 299), (139.4, 307), (132, 314.6), (123.6, 322.7), (115.3, 331.3), (106.9, 340), (98.3, 344.6), (89.7, 349.2), (81, 353.9)], [((206, 263.6), 5), ((170, 276.6), 7.6), ((81, 354), 7.6)], (199,)))
_o2 = [(322, 200.6), (340, 194.6), (360, 185.4), (381.5, 173.8), (400, 161.5), (420, 145.4), (437, 127.7), (450.8, 109.2), (466.2, 84.6), (481.5, 55.4), (497, 27.7)]
SLIP["o2"] = Path(_o2 + [p for p, _ in osm(2, z1=14)][::-1][::1], [((322, 200.6), 6), ((360, 185.4), 8.2), ((497, 27.7), 8.2), ((597, -578), 8.2)], osm(2)); SLIP["o2"].kind = "slip"
# east bridge: two decks, one lane each way in from the ring road and from the yard road
EB1 = Path([(152, 172.4), (158.5, 175.8), (170.8, 178.4), (183, 182.2), (192.3, 188.4), (200, 199), (205, 210), (208, 222), (211.4, 245), (214.6, 268), (217.6, 285), (222, 300)], [((152, 172.4), 5), ((183, 182.2), 8.4), ((208, 222), 7), ((214.6, 268), 7), ((222, 300), 7)], [((152, 172.4), -6.9), ((170.8, 178.4), -6.7), ((192.3, 188.4), -4.8), ((200, 199), -3.4), ((205, 210), -2.5), ((210, 235), -1.5), ((214.6, 268), -2.2), ((222, 300), -5.2)])
EB2 = Path([(288, 175.4), (283, 176.6), (260, 182), (241.5, 186.6), (230.8, 192), (223, 201), (219, 212), (219, 222), (221.4, 245), (223.2, 268), (225, 285), (225.6, 300)], [((283, 176.6), 7), ((230.8, 192), 7), ((219, 222), 5.4), ((223.2, 268), 5.4), ((225.6, 300), 5.4)], [((288, 175.4), -4.6), ((260, 182), -4.6), ((241.5, 186.6), -4.2), ((223, 201), -2.9), ((219.5, 225), -1.5), ((223.2, 268), -2.2), ((225.6, 300), -5.3)])
EBL = lambda x, z: lerp(EB1.ylevel(x, z), EB2.ylevel(x, z), .5)      # one level for both decks of the east bridge
ZB = {"W": (237.6, 286.2), "E": (216.5, 268.8)}                    # abutments
WBY = lambda z: float(np.interp(z, [176, 215, 240, 262, 286, 300, 305], [-6.9, -7.0, -6.3, -6.0, -6.0, -5.2, -4.97]))      # surface of the west bridge and its approaches
WB = Path([(-183.2, 226), (-183.3, 262), (-183.5, 287), (-183.6, 304.8)], [((-183.2, 226), 10), ((-183.5, 287), 10), ((-183.6, 304.8), 11)], [((-183.2, z), WBY(z)) for z in (226, 237.6, 262, 286.2, 300, 304.8)])
# outer lane of the south-west corner, on its own level down to the diagonal road
CORNER = Path([(-338, 173.4), (-352, 173.6), (-366, 174.4), (-384, 175), (-420, 175.2), (-464, 175.2), (-484, 175), (-496, 173.6), (-506, 170.6), (-514.8, 164.6), (-523.7, 156), (-532.8, 144.4), (-543, 131.4), (-553.2, 118.2), (-561.5, 108), (-573, 94.4), (-583, 82.4), (-592, 71)], [((-338, 173.4), 4), ((-366, 174.4), 5), ((-464, 175.2), 5), ((-496, 173.6), 6.4), ((-592, 71), 6.6)],
              [((x, 175), ring_level(x, 160)) for x in range(-480, -335, 10)] + [((-496, 173.6), -10.4), ((-514.8, 164.6), -11.7), ((-532.8, 144.4), -13.7), ((-561.5, 108), -17), ((-583, 82.4), -19.4), ((-592, 71), -20.4)])
CUT = CORNER.line.project(Point(-553.2, 118.2))
# loop viaduct from the north-east corner back along the valley side, and the unfinished road beside it
_ls = lambda P: [(x, z + float(np.interp(x, [-20, 40, 70, 225, 290], [0, 2, 3.6, 3.6, 0]))) for x, z in P]       # the mosaic shows the middle part 3.6 m nearer to the campus
LOOP = Path(_ls([(446, -171.6), (462, -171.4), (487, -170.2), (502.9, -170.4), (517, -172.3), (532.9, -178.7), (544.3, -189.4), (550.7, -202.3), (550.7, -215.1), (545.7, -229.4), (537.1, -238.7), (524.3, -243.7), (511.4, -243.7), (498.6, -238), (481.4, -227.3), (460, -213), (438.6, -200.9), (417.1, -189.4), (395.7, -179.4), (374.3, -171.6), (352.9, -166.6), (331.4, -163.4),
             (310, -160.6), (299.2, -159.5), (279.2, -159.7), (259, -163.3), (243.6, -168.7), (219, -180), (197.4, -189.7), (174, -201), (150.8, -214.6), (127.6, -226.6), (104.4, -239.5), (81, -248.5), (57.9, -258.6), (38, -270), (17, -284), (-2, -299.6), (-19.6, -318), (-37.5, -336.6), (-53.6, -350), (-72.6, -361.4), (-83.6, -367)]),
            [((446, -171.6), 6), ((487, -170.2), 10.6), ((300, -159.5), 10.6), ((230, -171.6), 8.8), ((57.9, -255), 8.8), ((-2, -299.6), 9), ((-83.6, -367), 8)],
            [((446, -171.6), -21.9), ((487, -170.2), -22.6), ((517, -172.3), -22), ((550.7, -205), -20), ((511.4, -243.7), -18.2), ((453, -207), -17.4), ((331.4, -163.4), -17.8), ((259, -163.3), -17.2), ((197.4, -186.1), -16.4), ((104.4, -235.9), -15), ((57.9, -255), -14.6), ((17, -284), -15.4), ((-19.6, -318), -18), ((-53.6, -350), -22), ((-83.6, -367), -25.4)])
_yl = lambda x, z: -28.8 + .045 * (x - 470) + .04 * (z + 196)      # paved yard inside the loop: one sloping plane
PALE = Path([(474, -198), (470, -196), (452, -189), (434.2, -181.6), (413.9, -172), (395, -164), (376.8, -158), (355.3, -154.4), (333.9, -151.4), (300, -149.4), (279, -149.6), (260, -152.6), (244, -157), (229, -163), (213.6, -169.6), (198, -176.2), (175, -187.4), (152, -199.4), (128, -212.6), (106, -225), (84, -235.6), (62, -245.6), (40, -258), (20, -272), (0, -287), (-18, -304.6), (-37, -321), (-56, -334), (-72, -340), (-94.1, -341.5)],
            [((474, -198), 8), ((300, -149.4), 7), ((244, -157), 6.2), ((213.6, -170), 5.6), ((62, -246), 5.6), ((0, -287), 6.4), ((-94, -341), 6.4)],
            [((474, -198), _yl(474, -198)), ((452, -189), _yl(452, -189)), ((434.2, -181.6), -28.7), ((395, -164), -25.4), ((355.3, -154.4), -23.2), ((300, -149.4), -21.6), ((260, -152.6), -20.6), ((213.6, -170), -18.4), ((152, -200.4), -16.2), ((106, -226), -15.2), ((62, -246.4), -14.7), ((20, -272), -15.6), ((-18, -304.6), -18.4), ((-56, -334), -22.4), ((-94.1, -341.5), -23.1)])
# lanes on the ground below: hairpin under the ring road, passage below both decks up to the boulevard, lane along the foot of the loop viaduct, yard inside the loop
YARD = Path([(206, -138), (202, -146), (195, -155.6), (184, -164.6), (173, -172), (163.6, -181), (158.6, -190), (158, -200), (160.4, -212), (165, -224), (169.6, -234), (170, -242), (166, -249)], [((206, -138), 6.4), ((163.6, -181), 6.6), ((160.4, -212), 6.6), ((169.6, -234), 5.4), ((166, -249), 6.4)], [((206, -138), -21.5), ((195, -155.6), -22.9), ((173, -172), -25.6), ((158.6, -190), -28.2), ((158, -202), -29.6), ((160.4, -212), -30.6), ((165, -224), -31.6), ((169.6, -234), -32), ((166, -249), -32.2)])
YARDB = Path([(217, -139), (214, -148), (207.6, -157), (196, -166.4), (183, -173.4), (170, -180.4), (161.6, -187.6)], 6.2, [((217, -139), -21.6), ((207.6, -157), -22.9), ((183, -173.4), -25.4), ((161.6, -187.6), -27.9)])
YARDC = Path([(161.6, -210), (166.4, -219.4), (173, -226), (183, -230), (194, -231.4), (202, -231.6)], [((161.6, -210), 6), ((183, -230), 6), ((202, -231.6), 7.4)], [((161.6, -210), -30.5), ((166.4, -219.4), -31.3), ((183, -230), -32), ((202, -231.6), -31.8)])
_nlp = [(163.4, -208.4), (172, -204.4), (183, -199), (198, -192.6), (213, -186), (228, -180.4), (250, -174.6), (270, -171.8), (290, -171), (310, -172), (330, -175), (350, -179), (369, -182.6)]; NLANE = Path(_nlp, 5.4, [(_nlp[0], -30.3), (_nlp[1], -30.9)] + [(p, max(terrain(p[0] + a, p[1] + b) for a in (-3, 3) for b in (-3, 3)) + .35) for p in _nlp[2:]])
YARDL = Polygon([(462, -201.6), (476, -210), (496, -223), (513, -233.4), (527, -233.8), (536, -228), (541, -217), (541.4, -203), (537.6, -193), (528, -184.4), (518, -179.6), (504, -177.6), (478, -177.4), (458, -178.8), (444, -182.4), (430.6, -186.4), (436, -191)]).buffer(2).buffer(-2)
YGREEN = [Polygon([(464.4, -196.4), (473, -199.6), (483, -206.4), (497, -217.4), (512, -229), (524.6, -238), (526.4, -235), (514, -224.6), (500, -213), (489, -203.4), (481.4, -195.6), (479.4, -191.6), (471, -190.8)]).intersection(YARDL.buffer(-.8)), Polygon([(499, -198.6), (511, -207), (528, -217), (533.6, -216.4), (537.4, -199.6), (518, -198), (500, -197.4), (496, -192.2), (493.4, -193.4)]).intersection(YARDL.buffer(-.6)), Polygon([(478, -179.6), (500, -180), (516, -181.6), (524, -185.4), (510, -182.6), (490, -181.6)])]
# Senol Gunes Boulevard near the campus: four lanes and a parking strip on the far side, edges traced from the mosaic
_o51 = osm(51); BLV = Path([(84, -300), (100, -290), (116, -278.4), (133, -267), (150.5, -256.6), (168, -246.6), (186, -236.6), (205, -228.4), (226, -220.4), (250, -214.6), (272, -210.6), (290, -208.4), (305, -207.2)] + [p for p, _ in _o51 if p[0] > 316], [((84, -300), 9.6), ((100, -290), 11.6), ((116, -278.4), 15.4), ((133, -267), 16.8), ((168, -246.6), 17.4), ((186, -236.6), 19), ((205, -228.4), 21), ((226, -220.4), 22), ((250, -214.6), 21), ((272, -210.6), 17), ((290, -208.4), 12.6), ((305, -207.2), 9.8), ((513, -293), 9.6)], [((84, -300), -33.4), ((100, -290), -33)] + _o51)
# side street between the Finanspark block and the hospital annex, as wide as the gap between those two models
SIDE = Path([(-321.9, -178), (-321.9, -186), (-321.9, -200), (-321.8, -230), (-322, -252), (-323.4, -266), (-327, -274), (-334, -279)], [((-321.9, -178), 9), ((-321.9, -186), 6.6), ((-321.9, -192), 5), ((-322, -258), 5), ((-334, -279), 6)], [((-321.9, -178), -1.55), ((-321.9, -184), -1.6), ((-321.9, -196), -2.7), ((-321.8, -230), -9.6), ((-322, -252), -12.4), ((-334, -279), -15.2)], 3); SIDEH = Point(-338, -281).buffer(7.4)
# road down to the valley below the west end: two carriageways; ramp that dives under the corner lane and joins them
DIAGN = Path([(-501.4, 347), (-500, 310), (-496.5, 275), (-493.6, 240), (-497.5, 219), (-499.5, 211), (-504.8, 199), (-512.8, 186.4), (-523.8, 170), (-536.8, 154), (-548.4, 140.4), (-562.7, 123.4), (-576, 107), (-588, 90), (-598, 72), (-605, 50), (-610, 26), (-612.6, 4), (-611, -14.4)] + [p for p, _ in osm(168, z1=-26)], [((-501.4, 347), 7.6), ((-611, -14), 8.2), ((-160, -342), 8)],
             [((-501.4, 347), -25.5), ((-496.5, 275), -25), ((-499.5, 211), -25), ((-523.8, 170), -23.6), ((-562.7, 123.4), -21.2), ((-598, 72), -20.6), ((-610, 26), -22.9)] + osm(168, z1=9))
_s188 = [p for p, _ in osm(188, z1=-56, x1=-430)][::-1]
DIAGS = Path([(-511.4, 347), (-510.4, 310), (-507, 275), (-504, 243), (-508.6, 222), (-513, 208), (-521.6, 193), (-533.6, 176), (-546.8, 159), (-560.8, 141), (-578, 119.6), (-592, 98), (-604, 74), (-612.6, 49), (-618, 24), (-620.6, 4), (-618.6, -18)] + [(x - 8.2, z - 3) for x, z in (p for p, _ in osm(168, z1=-26, x1=-540))], [((-511.4, 347), 7.6), ((-620, 4), 8.4), ((-545, -170), 8)],
             [(p, y - .25) for p, y in zip([(-511.4, 347), (-507, 275), (-513, 208), (-533.6, 176), (-578, 119.6), (-604, 74), (-618, 24)], [-25.5, -25, -25, -23.8, -21.4, -20.9, -22.9])] + [((x - 8.2, z - 3), y - .25) for (x, z), y in osm(168, z1=-2, x1=-540)])
RAMP = Path([(-515.6, 48), (-518.6, 58), (-520.1, 70), (-520.2, 100), (-520.2, 130), (-519.4, 146), (-515, 162), (-506.6, 178), (-498.6, 193), (-493.6, 209), (-492.6, 226)], [((-515.6, 48), 5), ((-520.1, 70), 6.8), ((-498.6, 193), 7), ((-492.6, 226), 5.6)], [((-515.6, 48), -6.95), ((-520.1, 70), -8.4), ((-519.4, 146), -14.8), ((-506.6, 178), -18.9), ((-498.6, 193), -21.4), ((-492.6, 226), -24.9)])
RAMPFREE = -.12 > max(terrain(*RAMP.at(d, o)) - RAMP.y(d) for d in np.linspace(12, RAMP.L - 30, 40) for o in (-3.6, 0, 3.6)); OPEN = RAMPFREE or os.environ.get("IFC_RAMP") == "1"      # the terrain leaves room for the ramp


def terrain_cap(x, z):
    """Highest terrain level these roads allow at a grid point (inf where they don't care). For tools/campus/terrain.py: Hh = min(Hh, cap),
    then run Roads.py and RoadFurniture.py again: the ramp under the south-west corner opens and no bank cuts into the carriageways."""
    q = Point(x, z); cap = float("inf"); d = RAMP.line.distance(q)
    if 40 < z < 236 and d < 15: cap = RAMP.ylevel(x, z) - .6 + max(0, d - 9) * 1.2
    if PLOT.contains(q) and _E.distance(q) > 12: return cap
    for l, f, g, reach in WINGS:                                     # ground held by walls
        if g.distance(q) < 5: c = l.interpolate(l.project(q)); cap = min(cap, f(c.x, c.y) - .5 + .5 * max(0, l.distance(q) - 2))
    for b in ((-206, 281, -160, 290), (194, 209, 234, 217)):         # abutments
        if b[0] < x < b[2] and b[1] < z < b[3]: cap = min(cap, main_level(x, z) - 1)
    if -490 < x < -320:                                              # path and car park on the slope
        for a, f in ((MPATH.line, MPATH.ylevel), (PARKING, lambda x, z: -22.4)):
            d = a.distance(q); cap = min(cap, f(x, z) - .4 + .55 * max(0, d - 6)) if d < 18 else cap
    for zone, reach in ((top_, 7), (far_, 5), (low_, 6), (dn_, 5)):
        for i in zone.tree.query(q.buffer(reach + 7)):
            a, f = zone.pieces[i]; d = a.distance(q)
            if d > reach + 7 or d > .5 and i == 0 and zone is top_ and NORTH.contains(q): continue                    # the panel wall holds the higher half
            c = q if d < .01 else min((g.exterior.interpolate(g.exterior.project(q)) for g in polys(a)), key=q.distance); cap = min(cap, f(c.x, c.y) - .5 + .5 * max(0, d - reach))
    return cap


WALLW2 = LineString([(-263.4, 192.4), (-261.3, 191.2), (-253.8, 186.7), (-247.5, 184), (-241.3, 181.5), (-236.3, 180), (-230, 178.8), (-221.3, 178.3), (-213.3, 178.6), (-205.4, 179.6)])      # wall between the loop and the higher roads
_w2 = list(WALLW2.coords); LOWSIDE = Polygon(_w2 + [(-203, 182), (-203, 244), (-263.4, 244)]); UPSIDE = Polygon(_w2 + [(-203, 178), (-203, 172), (-296, 172), (-296, 215)]).buffer(0)


class Zone:
    """Carriageways of one level zone: pieces = [(area, level function)]. level() averages the pieces that meet at a point."""
    def __init__(s, pieces, close=.5):
        s.rules = []; s.pieces = [(a.buffer(0), f) for a, f in pieces]; s.tree = STRtree([a for a, _ in s.pieces]); s.memo = {}
        u = unary_union([a for a, _ in s.pieces]); s.area = u.buffer(close, join_style=2).buffer(-close, join_style=2).buffer(0) if close else u
    def level(s, x, z):
        k = (round(x, 2), round(z, 2)); v = s.memo.get(k)
        if v is None:
            q = Point(x, z); W = Y = 0.0
            for g, f in s.rules:                                     # a wall separates the levels here
                if g.contains(q): v = s.memo[k] = f(x, z); return v
            for i in s.tree.query(bounds(x - .5, z - .5, x + .5, z + .5)):
                a, f = s.pieces[i]; w = max(0, .5 - a.distance(q)) ** 2
                if w: W += w; Y += w * f(x, z)
            if not W: Y, W = s.pieces[int(s.tree.nearest(q))][1](x, z), 1.0
            v = s.memo[k] = Y / W
        return v


prepare(MOTORWAY); prepare(RINGWAY)
def blend(path, ring=True, main=True):
    """Level of a slip road: its own profile, running into the motorway and the ring road where it meets them."""
    def f(x, z):
        q = Point(x, z); y = path.ylevel(x, z)
        if main: d = MOTORWAY.distance(q); y = lerp(main_level(x, z), y, smooth(d / 16)) if d < 16 else y
        if ring: d = RINGWAY.distance(q); y = lerp(ring_level(x, z), y, smooth(d / 16)) if d < 16 else y
        return y
    return f


clipz = lambda g, a, b: g.intersection(box(-3000, a, 3000, b))
wb_level = lambda x, z: WBY(z)
_g = {k: p.area() for k, p in SLIP.items()}; CUTC = substring(CORNER.line, CUT, CORNER.L).buffer(12, cap_style=2)
CORNERA = CORNER.area(); CORNER1 = CORNERA.difference(CUTC)
def approach(p):
    """Loop and right turn: from the ring or the motorway up to the level of the west bridge."""
    f = blend(p, ring=p is not SLIP["loop"]); return lambda x, z: lerp(f(x, z), WBY(z), smooth((z - 196) / 20) if x > -200 else 0)


def corner_level(x, z):
    return lerp(ring_level(x, z), CORNER.ylevel(x, z), smooth((-478 - x) / 14)) if x > -492 else CORNER.ylevel(x, z)


_g["west"] = _g["west"].difference(LOWSIDE.buffer(.5)); _g["loop"] = _g["loop"].difference(UPSIDE.buffer(.8)); loop_level = approach(SLIP["loop"])
joint = lambda f: lambda x, z: lerp(f(x, z), EBL(x, z), smooth((z - 199) / 15) if z < 240 else smooth((284 - z) / 15))      # both arms run into the one level of the east bridge


def taper(line, path, end, L, least=.25):
    """Merging lane that thins out along the main road beyond the blunt end of a slip road. Returns its area and its outer edge."""
    e, b = (path.at(0), path.at(30)) if end == 0 else (path.at(path.L), path.at(path.L - 30)); d = line.project(Point(e)); a = line.interpolate(d).coords[0]; u = _u(a, line.interpolate(d + .5).coords[0]); go = 1 if (e[0] - b[0]) * u[0] + (e[1] - b[1]) * u[1] > 0 else -1
    c = max((path.at(0 if end == 0 else path.L, s * path.w(0 if end == 0 else path.L) / 2) for s in (-1, 1)), key=lambda q: line.distance(Point(q)) if not (MOTORWAY.contains(Point(q)) or RINGWAY.contains(Point(q))) else -1)
    d = line.project(Point(c)); o0 = line.distance(Point(c)); a = line.interpolate(d).coords[0]; n = _u(a, c); sd = 1 if n[0] * -u[1] + n[1] * u[0] > 0 else -1; O, I = [], []
    if o0 < least or MOTORWAY.contains(Point(c)) or RINGWAY.contains(Point(c)): return None
    for i in range(-1, 17):
        t = d + go * L * i / 16; p, q = line.interpolate(t).coords[0], line.interpolate(t + .5).coords[0]; u = _u(p, q); k = o0 * (1 - smooth(i / 16)); O.append((p[0] - u[1] * sd * k, p[1] + u[0] * sd * k)); I.append((p[0] + u[1] * sd * .4, p[1] - u[0] * sd * .4))
    return Polygon(O + I[::-1]).buffer(0), O


_mA, _mD = LineString(mline("A", 0)), LineString(mline("D", 1)); _rS = LineString(ringline(kerbout, *sorted((station(-300, 160.7), station(290, 127))))); _rN = LineString(ringline(kerbout, *sorted((station(300, -127.7), station(470, -157)))))
TAPER = {k: t for k, t in dict(west=taper(_mA, SLIP["west"], 1, 34), mid=taper(_mA, SLIP["mid"], 1, 8), east=taper(_mA, SLIP["east"], 1, 18), o2=taper(_mA, SLIP["o2"], 0, 40), s218=taper(_mD, SLIP["s218"], 0, 34), s200=taper(_mD, SLIP["s200"], 0, 8), s199=taper(_mD, SLIP["s199"], 0, 26),
                                 west2=taper(_rS, SLIP["west"], 0, 16), turn=taper(_rS, SLIP["turn"], 0, 30), mid2=taper(_rS, SLIP["mid"], 0, 34), east2=taper(_rS, SLIP["east"], 0, 34), eb1=taper(_rS, EB1, 0, 30), loop=taper(_rN, LOOP, 0, 48)).items() if t}
if "west2" in TAPER: TAPER["west2"] = (TAPER["west2"][0].difference(LOWSIDE.buffer(.5)), TAPER["west2"][1])


_st3 = unary_union(list(STRIPS.values()))
def nose(a, b, la, lb, where, r=2.2):
    """Paved wedge between two roads where they part: as far back as a circle of radius r still fits, level taken from both edges."""
    g = unary_union([a, b]); g = g.buffer(r).buffer(-r).difference(g.buffer(.001)).intersection(box(*where)); g = unary_union([p for p in polys(g.difference(_st3).buffer(.02)) if p.area > 1.2])
    def f(x, z):
        q = Point(x, z); da, db = a.distance(q), b.distance(q); return la(x, z) if da + db < 1e-6 else (la(x, z) * db + lb(x, z) * da) / (da + db)
    return g, f


_ringA = unary_union([RINGWAY] + [TAPER[k][0] for k in ("turn", "mid2", "east2", "eb1") if k in TAPER]); _bs = {k: blend(SLIP[k]) for k in SLIP}
NOSES = [n for n in (nose(RINGWAY, _g["west"], ring_level, _bs["west"], (-275, 170, -232, 192)), nose(RINGWAY, _g["mid"], ring_level, _bs["mid"], (-80, 170, -36, 192)), nose(RINGWAY, _g["east"], ring_level, _bs["east"], (70, 170, 118, 194)), nose(RINGWAY, EB1.area(), ring_level, lambda x, z: EB1.ylevel(x, z), (158, 160, 200, 184)), nose(RINGWAY, _g["turn"], ring_level, _bs["turn"], (-184, 170, -154, 186)),
                     nose(MOTORWAY, _g["west"], main_level, _bs["west"], (-350, 222, -300, 236)), nose(MOTORWAY, _g["loop"], main_level, loop_level, (-262, 226, -224, 237)), nose(MOTORWAY, _g["mid"], main_level, _bs["mid"], (-150, 230, -98, 246)), nose(MOTORWAY, _g["east"], main_level, _bs["east"], (120, 216, 172, 232)), nose(MOTORWAY, _g["o2"], main_level, _bs["o2"], (330, 170, 385, 202)),
                     nose(MOTORWAY, _g["s218"], main_level, _bs["s218"], (-250, 276, -216, 296)), nose(MOTORWAY, _g["s200"], main_level, _bs["s200"], (-150, 276, -104, 300)), nose(MOTORWAY, _g["s199"], main_level, _bs["s199"], (146, 262, 190, 290))) if not n[0].is_empty]
NOSE = unary_union([g for g, _ in NOSES])
TOP = [(RINGLOW, ring_level), (UPPER, upper_level), (MOTORWAY, main_level)] + [(clipz(_g[k], -999, ZB["W"][0]), approach(SLIP[k])) for k in ("loop", "turn")] + [(_g[k], blend(SLIP[k])) for k in ("west", "mid", "east")] + [(_g[k], blend(SLIP[k], ring=False)) for k in ("s218", "s200", "s199", "o2")]
TOP += [(clipz(WB.area(), 0, ZB["W"][0]), wb_level), (CORNER1, corner_level)] + NOSES + [(g, ring_level if k in ("west2", "turn", "mid2", "east2", "eb1", "loop") else main_level) for k, (g, _) in TAPER.items()]
_e1 = joint(lambda x, z: (lambda d: lerp(ring_level(x, z), EB1.ylevel(x, z), smooth(d / 22)))(RINGWAY.distance(Point(x, z)))); _e2 = joint(EB2.ylevel); _a1, _a2 = clipz(EB1.area(), 0, ZB["E"][0] + .3), clipz(EB2.area(), 0, ZB["E"][0] + .3)
EAPRON = Polygon([(188, 182), (196.2, 182.4), (204.3, 189.5), (209.4, 195.8), (215.9, 202.7), (219.6, 205), (217.4, ZB["E"][0] + .3), (209, ZB["E"][0] + .3), (205, 206), (200, 199)]).buffer(0); prepare(_a1); prepare(_a2)
def apron_east(x, z):
    q = Point(x, z); d1, d2 = _a1.distance(q), _a2.distance(q); return .5 * (_e1(x, z) + _e2(x, z)) if d1 + d2 < 1e-6 else (_e1(x, z) * d2 + _e2(x, z) * d1) / (d1 + d2)


TOP += [(_a1, _e1), (_a2, _e2), (EAPRON.difference(_a1).difference(_a2), apron_east)]
EYARD = Polygon([(283.3, 174.7), (285.2, 173.5), (299, 161), (309, 152.2), (316.5, 147.4), (327.7, 144.6), (333.3, 145.4), (338.3, 153.5), (340.2, 162.9), (331, 169.4), (320.2, 175.4), (309, 183.5), (296.5, 186.6), (289, 182.9), (283.6, 180.4)]).buffer(1).buffer(-1); eyard = lambda x, z: -4.6 + .022 * (x - 288)      # paved yard at the end of the road to the east bridge
TOP += [(EYARD, eyard)]
TOP += [(LOOP.area(), lambda x, z: lerp(ring_level(x, z), LOOP.ylevel(x, z), smooth(RINGWAY.distance(Point(x, z)) / 14)))]
JUNC = Polygon([(452, -168), (478, -164.6), (497, -152), (507, -160), (512, -168), (500, -168), (478, -170.5)]).buffer(0); TOP += [(JUNC.difference(PLOT), lambda x, z: LOOP.ylevel(x, z) if x > 497 else ring_level(x, z))]
_nl = Zone([p for i, p in enumerate(TOP) if i != 3])                 # everything but the loop
top_ = Zone(TOP); top_.area = top_.area.difference(WALLSTRIP).difference(WALLW2.buffer(.3)); prepare(LOWSIDE); prepare(UPSIDE); top_.rules = [(LOWSIDE, loop_level), (UPSIDE, _nl.level), (box(-206, ZB["W"][0] + .01, -160, ZB["W"][1]), main_level), (box(192, ZB["E"][0] + .4, 236, ZB["E"][1]), main_level)]
RAMPEND = Point(-490, 233).buffer(1)
ramp_ = Zone([(RAMP.area().difference(box(-512, 214, -480, 240)), RAMP.ylevel)]) if OPEN else None
# beyond: mapped roads
GONE = {51, 226, 227, 49, 2, 4, 6, 7, 20, 24, 164, 169, 165, 166, 167, 170, 173, 179, 196, 197, 198, 199, 200, 218, 186, 187, 192, 224, 238, 240, 252, 255, 257, 260, 261, 262, 42, 135, 206, 207, 214, 215, 220, 193, 194, 195, 247, 205, 246, 41, 138, 258, 259, 124, 216, 217, 188, 213, 204, 270, 168, 137, 221, 222, 244}
FAR = []
for i, r in enumerate(OSM):
    if i in GONE or len(r["pts"]) < 2 or LineString([(p[0], p[2]) for p in r["pts"]]).length < 2: continue
    q = Path([(p[0], p[2]) for p in r["pts"]], WIDTH.get(r["kind"], 6), osm(i), 3); q.kind, q.lanes, q.layer = r["kind"], LANES.get(r["kind"], 0), r["layer"]; FAR.append(q)
def extra(pts, w, y, kind, lanes):
    q = Path(pts, w, y, 3); q.kind, q.lanes, q.layer = kind, lanes, 0; FAR.append(q); return q


def onward(k0, k1, src, w1, n, kind="motorway"):
    """Mapped motorway beyond the traced part: starts on its edges, in line and with its lanes, and runs over to the mapped line and width."""
    c = lambda x: (top(k0, x) + bot(k1, x)) / 2; X, Z = zip(*[p for p, _ in src]); X2 = [543, 549, XE]; s0 = c(XE) - float(np.interp(XE, X, Z)); u = _u((543, c(543)), (XE, c(XE))); w0 = (bot(k1, XE) - top(k0, XE)) * u[0]
    P = [(x, c(x)) for x in X2] + [(x, z + s0 * (1 - smooth((x - XE) / 95))) for (x, z), _ in src if x > XE + 8]; Y = [((x, c(x)), main_level(x, c(x))) for x in X2] + [(p, y) for p, y in src if p[0] > 590]
    q = extra(P, [((543, c(543)), w0), ((XE, c(XE)), w0), (min(P, key=lambda p: abs(p[0] - 655)), w1)], Y, kind, n); q.margin = 1.0; return q


EN = onward("A", "B", osm(226)[::-1], 14.6, 4); ES = onward("C", "C", osm(259, x0=530) + osm(227, x0=612), 10.4, 2); ED = onward("D", "D", osm(7, x0=500), 9.6, 2, "motorway_link")
extra([(-140.6, -321.3)] + [p for p, _ in osm(244, z0=-317, z1=-186)] + [(-148, -186), (-149.4, -174)], [((-140, -321), 8), ((-147.4, -190), 8.4), ((-149.4, -178), 15)], osm(244, z1=-180) + [((-149.4, -174), ring_level(-149.4, -170))], "tertiary", 2)
extra([p for p, _ in osm(244, z1=-320)], 8, osm(244, z1=-320), "tertiary", 2)
BLV.kind, BLV.lanes, BLV.layer, BLV.vary = "primary", 0, 0, True; FAR.append(BLV); SIDE.kind, SIDE.lanes, SIDE.layer, SIDE.vary = "tertiary", 0, 0, True; FAR.append(SIDE)
for q, l in ((DIAGN, 2), (DIAGS, 2), (LOOP, 0), (PALE, 0), (YARD, 0), (YARDB, 0), (YARDC, 0), (NLANE, 0)): q.kind, q.lanes, q.layer = "tertiary", l, 0
WBS = Path([(-183.5, ZB["W"][1]), (-183.5, 288), (-183.5, 294), (-183.6, 300), (-183.6, 306)], [((-183.5, 286.2), 10), ((-183.5, 294), 12.6), ((-183.6, 306), 12.6)], [((-183.5, z), WBY(z)) for z in (286.2, 294, 300, 306)], 1); WBS.kind, WBS.lanes, WBS.layer = "secondary", 0, 0
for q in (EB1, EB2, WB): q.kind, q.lanes, q.layer = "secondary", 1, 0
VIA = {}                                                             # motorway viaduct west of X -395: OSM lines, moved onto the traced edges
for k, i in dict(A=164, B=24, C=20, D=169).items():
    o = osm(i); f = lambda x, k=k: (top(k, x) + bot(k, x)) / 2; near_ = [((x, f(x)), main_level(x, f(x))) for x in np.linspace(XW, -555, 12)]
    s = f(-560) - float(np.interp(-560, *zip(*sorted((p[0], p[1]) for p, _ in o)))); rest = sorted([((x, z + s * smooth((x + 828) / 268)), y) for (x, z), y in o if x < -565], key=lambda c: -c[0][0]); P = near_ + rest
    VIA[k] = Path([p for p, _ in P], [((x, f(x)), bot(k, x) - top(k, x)) for x in (XW, -480, -555)] + [(P[-1][0], 9.6)], [(p, lerp(main_level(*p), y, smooth((-560 - p[0]) / 200))) for p, y in P], 2); VIA[k].kind, VIA[k].lanes, VIA[k].layer = "trunk", 2, 1
_low = [q for q in FAR if not q.layer]
CORNER2 = CORNERA.intersection(CUTC).difference(DIAGN.area())
side_level = lambda x, z: lerp(upper_level(x, z), SIDE.ylevel(x, z), smooth(RINGWAY.distance(Point(x, z)) / 8))
FARP = [(q.line.buffer(q.wide / 2, cap_style=1, join_style=1) if not hasattr(q, "margin") and not hasattr(q, "vary") and q.wide - q.w(0) < .01 else q.area(), side_level if q is SIDE else q.ylevel) for q in _low] + [(SIDEH, SIDE.ylevel)] + [(q.area(), q.ylevel) for q in (DIAGN, DIAGS, WBS)] + [(CORNER2, CORNER.ylevel)]
FARP += [(clipz(q.area(), ZB["E"][1] - .3, 999), joint(q.ylevel)) for q in (EB1, EB2)]
wide = lambda q, m: q.area(m) if hasattr(q, "vary") or hasattr(q, "margin") else q.line.buffer(q.wide / 2 + m, cap_style=2)
far_ = Zone(FARP, 0)
# street corners are rounded where the roads that meet are level with each other
_fast = unary_union([q.area(3) for q in _low if q.kind in FAST]); _c = far_.area.buffer(3.0).buffer(-3.0).difference(far_.area.buffer(.01)); far_.area = unary_union([far_.area] + [p.buffer(.03) for p in polys(_c) if (lambda y: max(y) - min(y))([far_.level(*c) for c in ringof(p.exterior)[::2] or [(0, 0)]]) < .7 and p.distance(Point(-560, 120)) > 120 and not p.intersects(_fast)])
far_.area = far_.area.difference(top_.area)
EMED = Polygon(EN.side(1, 6) + ES.side(-1, 6)[::-1]).buffer(0)
EMED = unary_union([p for p in polys(EMED.difference(far_.area).difference(top_.area).intersection(box(XE - .2, 0, 800, 400)).buffer(-.05)) if p.area > 8])      # median on toward the south-east
low_ = Zone([(PALE.area(), PALE.ylevel)]); low_.area = low_.area.difference(top_.area).difference(LOOP.area(1.4)).difference(YARDL)
_ya = unary_union([YARD.area(), YARDB.area(), YARDC.area(), NLANE.area()]); _ya = unary_union([_ya, *[p for p in polys(_ya.buffer(3).buffer(-3).difference(_ya)) if p.area < 60 and p.centroid.y < -196]])
dn_ = Zone([(YARD.area(), YARD.ylevel), (YARDB.area(), YARDB.ylevel), (YARDC.area(), YARDC.ylevel), (NLANE.area(), NLANE.ylevel), (YARDL, _yl)]); dn_.area = unary_union([_ya.buffer(.02), YARDL]).difference(PLOT).difference(far_.area); PASS = YARD.area(2.2).intersection(box(140, -222, 176, -186))      # ground lanes run below the decks
_ground = [top_, far_, low_, dn_] + ([ramp_] if ramp_ else [])

# ---- 4. pavement of the campus side, with the drives crossing it -------------------------------------------------------------------------
GATES = [((-458.5, 160), (-446, 160.7), 1), ((-419.4, 160.7), (-413, 160.7), 0), ((-271.2, 160.7), (-260.2, 160.7), 1), ((-202.6, 160.7), (-187.6, 160.7), 1), ((-175, 160.7), (-159.6, 160.7), 1), ((9.9, 160.7), (18.6, 160.6), 0), ((61.4, 160.2), (75.6, 160.1), 1), ((116.4, 159.7), (124.6, 159.6), 1), ((127.6, 159.6), (132.4, 159.5), 1), ((154.4, 157.3), (160.2, 156.7), 1), ((164.4, 156.2), (172.4, 155.2), 1), ((189.6, 153.2), (198.2, 151.7), 1), ((213.4, 149.3), (226.3, 147.1), 1),
         ((-506.1, -3.4), (-506.1, 10.8), 1), ((-505.4, -39.8), (-506.1, -25.4), 1), ((-506.1, 23.8), (-506.1, 35.2), 1), ((-506.1, 39.3), (-506.1, 46.3), 0), ((-506.1, 60.8), (-506.1, 67), 1),
         ((-288.4, -161.2), (-276.8, -161.3), 1), ((-258.2, -161.4), (-240.8, -161.5), 1), ((-226.7, -161.6), (-206.8, -161.8), 1), ((-170.2, -162), (-156.4, -162.1), 1), ((-143, -162.2), (-135.1, -162.3), 1), ((-115.2, -162.4), (-107.8, -162.5), 1), ((-80.8, -162.7), (-72.8, -162.7), 1), ((-40.8, -162.9), (-34.2, -163), 0), ((-10.8, -163.1), (-4.2, -163.2), 0), ((99.8, -163.6), (111.4, -162.5), 1),
         ((145.4, -158.6), (151, -156.5), 1), ((163.6, -152.3), (167.8, -150.7), 1), ((193.5, -142.3), (200.6, -140.3), 1), ((212.5, -137.2), (226.2, -129.4), 1), ((246.9, -125.1), (252.3, -124.4), 0), ((416.4, -147.2), (438, -154), 0), ((410, 38), (418.6, 24.6), 0)]
SIDEWALK = ringstrip(lambda p, w: -2.0, kerbin).difference(PLOT); _gate = []; CROSS = []
for a, b, z in GATES:
    s0, s1 = sorted((station(*a), station(*b)))
    if s1 - s0 > _EL / 2: s0, s1 = s1, s0 + _EL
    _gate.append(Polygon(ringline(lambda p, w: -.6, s0, s1) + ringline(lambda p, w: p + .03, s0 - 1.6, s1 + 1.6)[::-1]).buffer(0))
    if z and not (a[1] > 100 and a[0] > -300 or -259 < a[0] < -206 and a[1] < 0): CROSS.append((s0, s1))      # elsewhere the drive itself carries the zebra
APRON = unary_union(_gate).intersection(SIDEWALK.buffer(.05)).difference(RINGWAY).difference(PLOT)
KERBW = .22
def apron_level(x, z):
    d = RINGWAY.distance(Point(x, z)); w = pw(station(x, z))[0]; return ring_level(x, z) + .16 * min(1, d / max(.5, w))


pave_level = lambda x, z: ring_level(x, z) + .16
_kin = RINGWAY.buffer(KERBW).intersection(SIDEWALK).difference(APRON)
# ---- 5. outer edges --------------------------------------------------------------------------------------------------------------------------
ASPH = unary_union([top_.area, far_.area])
ALLTOP = top_.area.buffer(.01)
_st = lambda x, z: station(x, z)
def along(a, b):
    """Stations from a to b, running the short way round."""
    s0, s1 = sorted((_st(*a), _st(*b))); return (s0, s1) if s1 - s0 < _EL / 2 else (s1, s0 + _EL)


BRW, BRE = box(-200, 160, -166, 300), box(196, 160, 232, 300)
OUTW = 2.5
_out = ringstrip(kerbout, lambda p, w: p + w + OUTW).difference(ALLTOP).difference(PLOT)
_out = _out.difference(far_.area).difference(LOWSIDE).difference(WALLW2.buffer(.22))
SLIPEDGE = unary_union([SLIP[k].area(1.3) for k in ("west", "loop", "turn", "mid", "east", "s218", "s200", "s199", "o2")] + [EB1.area(2.0).intersection(box(150, 160, 260, ZB["E"][0])), EB2.area(1.4).intersection(box(196, 160, 300, ZB["E"][0])), LOOP.area(1.5), CORNER1.buffer(1.6), NOSE.buffer(1), EYARD.buffer(.5), EAPRON.buffer(1.3)] + [g.buffer(1.4) for g, _ in TAPER.values()])
SLIPEDGE = clipz(SLIPEDGE.intersection(box(-560, -400, 700, ZB["W"][0])).union(SLIPEDGE.difference(box(-196, 200, -172, 290))), -999, 999).difference(ALLTOP).difference(far_.area).difference(_out).difference(PLOT).difference(WALLW2.buffer(.22))
PLAZAW = Polygon([(-191.4, 178), (-178, 178), (-183, 205), (-187.4, 203)]).buffer(0)                                          # paved wedge before the west bridge
PLAZAW = PLAZAW.union(Polygon([(-190.4, 179.6), (-172, 179.6), (-181, 196), (-183.6, 210), (-187, 204)]).buffer(0)).difference(ALLTOP).difference(_out)
BPAVE = unary_union([box(-193, 212, -188.2, ZB["W"][0]), box(-178.4, 206, -173.8, ZB["W"][0])]).difference(ALLTOP); SLIPEDGE = SLIPEDGE.difference(BPAVE).difference(PLAZAW)
GUTTER = unary_union([Polygon(mline("A", 0) + mline("A", 0, off=-1.5)[::-1]).buffer(0), Polygon(mline("D", 1) + mline("D", 1, off=1.5)[::-1]).buffer(0)]).difference(ALLTOP).difference(SLIPEDGE).difference(BPAVE).difference(box(-193.1, 225, -173.7, ZB["W"][0] + .02)).difference(box(200, 206, 227, ZB["E"][0] + .02)).difference(box(-193.1, ZB["W"][1] - .02, -173.7, 300)).difference(box(200, ZB["E"][1] - .02, 227, 280))
STRIPS["CD"] = STRIPS["CD"].difference(Polygon([(498, 230), (512, 196), (520, 184), (508, 170), (600, 150), (600, 230)]))
STRIP = {k: p.difference(ALLTOP) for k, p in STRIPS.items()}
# far streets: narrow pavement on both sides
TOWNWALK = unary_union([wide(q, 1.2 if q is SIDE else 2.2) for q in _low if q.kind not in FAST] + [SIDEH.buffer(1.2)]).difference(far_.area.buffer(.16)).difference(ALLTOP.buffer(3)).difference(CAMPUS.buffer(9)).difference(unary_union([wide(q, 1.2) for q in _low if q.kind in FAST] + [DIAGN.area(3), DIAGS.area(2), _out, SLIPEDGE, GUTTER, MOTORWAY.buffer(3)])).buffer(-.3).buffer(.3)
DIAGEDGE = unary_union([DIAGN.area(1.4), DIAGS.area(1.4), CORNER2.buffer(1.5)]).difference(ASPH).difference(TOWNWALK).difference(SLIPEDGE).difference(_out).buffer(-.05).buffer(.05)
PALEDGE = PALE.area(1.0).difference(low_.area).difference(ALLTOP).difference(LOOP.area(1.5)).difference(far_.area).difference(YARDL)
DNEDGE = unary_union([_ya.buffer(.35), YARDL.buffer(.35)]).difference(dn_.area).difference(PLOT).difference(far_.area.buffer(.05)).difference(low_.area.difference(PASS.buffer(1)))
# paved wedges of the corner: sand-coloured over the ramp, brick-red where the corner lane parts from the valley road
SAND = Polygon([(-523.4, 145.6), (-508, 145.6), (-507.4, 156), (-503, 164.6), (-498, 170), (-505, 169.4), (-514.6, 163), (-523.4, 154.6)]).buffer(2.5).intersection(box(-524, 145.6, -480, 174)).difference(ALLTOP).difference(_out.intersection(box(-480, 0, 999, 300))); SAND = unary_union([p for p in polys(SAND) if p.area > 20]); _out = _out.difference(SAND.buffer(.01)); SLIPEDGE = SLIPEDGE.difference(SAND.buffer(.01))
if OPEN: _out = _out.difference(RAMP.area(1.0).intersection(box(-540, 0, -480, 145.6)))
def _plane(area_, level):
    """Best plane through the levels along the outline."""
    P = np.array([p[:2] for p in LineString(max(polys(area_), key=lambda p: p.area).exterior.coords).segmentize(2).coords]); Y = np.array([level(*p) for p in P]); o = P.mean(0); c = np.linalg.lstsq(np.c_[P - o, np.ones(len(P))], Y, rcond=None)[0]
    return lambda x, z: float(c[0] * (x - o[0]) + c[1] * (z - o[1]) + c[2])


sand_level = _plane(SAND, lambda x, z: ring_level(x, z) + .15 - .05 * RINGWAY.distance(Point(x, z)))      # deck over the ramp: one plane at the level of the ring road, a low wall down to the corner lane
BRICK = Polygon([(-515, 171), (-508, 171), (-500.6, 177), (-495.4, 185), (-506.9, 189.1), (-512, 180)]).buffer(0).difference(CORNERA.buffer(1.6)).difference(DIAGN.area(1.6)); BRICK = max(polys(unary_union([BRICK, RAMP.area(.55).intersection(box(-540, 160, -480, 184)).difference(CORNERA.buffer(1.6)).difference(SAND)]).buffer(.3, join_style=2).buffer(-.3, join_style=2)), key=lambda p: p.area)                # paved roof of the ramp tunnel, level with the corner lane
PORTAL = LineString([(-495.4, 185), (-506.9, 189.1)])
brick_level = lambda x, z: float(np.interp(x, [-516, -508, -500, -495], [-11.75, -11.0, -10.45, -10.3])) + .14
# paths of the verge

U = unary_union([top_.area, far_.area, APRON]); K = unary_union([_kin, _out]); P = unary_union([SIDEWALK.difference(APRON).difference(_kin), TOWNWALK])
AP = unary_union([Polygon([(-193, 286.2), (-187, 286.2), (-187, 306), (-192.6, 306)]), Polygon([(-180, 286.2), (-173.8, 286.2), (-174.6, 306), (-180, 306)])]).difference(ASPH)      # pavements of the approach south of the west bridge

# ---- 6. ground between the roads -----------------------------------------------------------------------------------------------------------
lowroad = lambda x: float(np.interp(x, [100, 118, 126, 160, 197, 215, 235, 300, 349, 400, 430, 450], [-17, -19.6, -22.4, -23.4, -21.4, -21.6, -21.6, -21.5, -23.3, -27.6, -29.2, -29.6]))      # foot of the wall behind the viaduct (GroundNE)
NEVIA = along((126, -161), (442, -155))                              # stations of the ring-road viaduct
WALLFOOT = LineString(ringline(lambda p, w: .1, *NEVIA, 6))
_under = ringstrip(lambda p, w: -.1, lambda p, w: p + w + OUTW, *NEVIA)
MPATH = Path([(-334.6, 175), (-335, 190), (-336.4, 204), (-341, 209.4), (-352, 211.6), (-380, 211.4), (-410, 209.4), (-440, 207), (-462, 201), (-476, 206)], 3.8, [((-334.6, 175), -9.1), ((-335, 183), -11), ((-335, 190), -13.2), ((-336.4, 204), -16.3), ((-352, 211.6), -16.8), ((-380, 211.4), -16.9), ((-410, 209.4), -19.8), ((-440, 207), -21.3), ((-476, 206), -22.6)])
PARKING = Polygon([(-481, 219.4), (-479, 211), (-472, 205.4), (-462, 203.6), (-450, 205), (-442, 211), (-440, 219.4)])
PARKA = Polygon([(-460.6 + 17 * cos(a), 221.4 - 13 * sin(a)) for a in np.linspace(0, pi, 25)]).intersection(box(-480, 200, -440, 219.2))
MEADOW = unary_union([MPATH.line.buffer(1.9), PARKING, LineString([(202.6, 170), (205, 178), (210.4, 185.4), (215.6, 193), (218, 198.4)]).buffer(1.7), LineString([(266, 160), (268, 178)]).buffer(1.2)]).buffer(1.6).buffer(-1.6).difference(ASPH.buffer(2))
_edges = [(RINGWAY.difference(ringstrip(lambda p, w: -9, lambda p, w: 40, NEVIA[0] - 1, NEVIA[1] + 1)), None, OUTW)] + [(MOTORWAY, main_level, 1.5)] + [(p.area(), None, 1.3) for k, p in SLIP.items()] + [(CORNERA, None, 1.6), (DIAGN.area().union(DIAGS.area()), far_.level, 1.4), (LOOP.area().intersection(Polygon([(-120, -420), (104.4, -420), (104.4, -200), (-120, -200)])), None, 1.5), (PALE.area().difference(PASS.buffer(1)), PALE.ylevel, 1), (_ya, dn_.level, .4), (YARDL, _yl, .4), (NOSE, None, 1), (unary_union([g for g, _ in TAPER.values()]), None, 1.4), (EYARD, eyard, .5), (unary_union([EN.area(), ES.area(), ED.area()]), far_.level, .4), *([(RAMP.area(.3).intersection(box(-540, 40, -480, 145)), lambda x, z: RAMP.ylevel(x, z) + .5, .1)] if OPEN else []), (SIDE.area().union(SIDEH), far_.level, 1.2),
          (EB1.area().intersection(box(150, 160, 260, 217)), None, 1.6), (EB2.area().intersection(box(196, 160, 300, 217)), EB2.ylevel, 1.4), (box(-193, 206, -173.8, 237.6), wb_level, .1), (PLAZAW, wb_level, .1), (WALLFOOT.buffer(.1), lambda x, z: lowroad(x), 0),
          (box(-193, 286.2, -173.8, 306), lambda x, z: WBY(z), .1), (clipz(EB1.area().union(EB2.area()), ZB["E"][1], 300), far_.level, 2), (far_.area.intersection(box(-260, 296, -20, 372)), far_.level, 2.3), (far_.area.intersection(box(60, 296, 262, 372)), far_.level, 2.3), (PARKING, lambda x, z: -22.4, 0), (MPATH.line.buffer(1.9), MPATH.ylevel, 0)]
_edges = [(a, f or top_.level, r) for a, f, r in _edges]; [prepare(a) for a, _, _ in _edges]; _areas = np.array([a for a, _, _ in _edges]); _vm = {}


FRONTS = []
WINGS = []                                                           # walls that hold the ground: line, height of the ground along it, side it lies on, reach
def _behind(a, b, k, w=7.5): return Polygon([a, b, (b[0], b[1] - k * w), (a[0], a[1] - k * w)]).buffer(.01)
ABUT = []
for x0, x1, z, k in ((-193, -173.8, ZB["W"][0], 1), (-193, -173.8, ZB["W"][1], -1), (201.95, 223.2, ZB["E"][0], 1), (209.7, 227.9, ZB["E"][1], -1)): FRONTS.append((box(x0 - .2, min(z, z + 5 * k), x1 + .2, max(z, z + 5 * k)), k))
for x0, x1, z, k, lv in ((-193, -173.8, ZB["W"][0], 1, wb_level), (-193, -173.8, ZB["W"][1], -1, wb_level), (201.95, 223.2, ZB["E"][0], 1, EBL), (209.7, 227.9, ZB["E"][1], -1, EBL)):
    for x, sd in ((x0, -1), (x1, 1)):
        xe = x + sd * 9.5; ze = top("A", xe) - 1.62 if k > 0 else bot("D", xe) + 1.62; ya, yb = lv(x, z) + .3, main_level(xe, ze) + 1.2
        if x == 201.95: xe, ze, yb = x - 9, z - 4.6, main_level(x, z) + 2.6      # splayed back up the bank (mosaic)
        ABUT.append(((x, z), (xe, ze), ya, yb, k))
        WINGS.append((LineString([(x, z), (xe, ze)]), lambda px, pz, x=x, xe=xe, ya=ya, yb=yb: lerp(ya, yb, min(1, max(0, (px - x) / (xe - x)))) - .14, _behind((x, z), (xe, ze), k), 6)); FRONTS.append((_behind((x, z), (xe, ze), -k, 12), k))
wall_top = lambda x, z: _nl.level(x, z - .3) + .34                   # retaining wall above the loop
WINGS.append((WALLW2, lambda x, z: lerp(loop_level(x, z) + .16, wall_top(x, z) - .2, smooth((-249 - x) / 14)), LOWSIDE.intersection(WALLW2.buffer(7)), 5))
RAMPWING = [RAMP.at(d, o) for o in [min((-4.2, 4.2), key=lambda o: -RAMP.at(RAMP.L - 45, o)[0])] for d in np.linspace(RAMP.line.project(Point(-499.8, 187.2)), RAMP.L - 14, 9)]; ramp_wing = lambda x, z: lerp(brick_level(-497, 184) + .1, RAMP.ylevel(x, z) + .7, min(1, max(0, (z - RAMPWING[0][1]) / (RAMPWING[-1][1] - RAMPWING[0][1]))) ** .8)
if OPEN: WINGS.append((LineString([(BRICK.centroid.x + 9, 180)] + RAMPWING), lambda x, z: ramp_wing(x, z) - .14, Polygon(RAMPWING + [(q[0] + 9, q[1]) for q in RAMPWING[::-1]]).buffer(.01), 7))


def verge(x, z):
    """Ground beside the roads: level with their edges, running out into the terrain."""
    k = (round(x, 2), round(z, 2)); v = _vm.get(k)
    if v is None:
        q = Point(x, z); t = terrain(x, z) + .1; W = 1 / 9 ** 3; Y = W * t; near = 1e9
        for (a, f, r), d in zip(_edges, distance(_areas, q).tolist()):
            d -= r; near = min(near, d)
            if d > 45: continue
            d = max(d, .15); w = 1 / d ** 3
            if w > 2e-5: W += w; c = q if d < .2 else a.exterior.interpolate(a.exterior.project(q)) if a.geom_type == "Polygon" else q; Y += w * (f(c.x, c.y) + .02)
        v = Y / W
        v = max(v, t) if near > 1.5 else v
        for l, f, g, reach in WINGS:
            if g.distance(q) < .3 and (d := l.distance(q)) < reach: c = l.interpolate(l.project(q)); v = lerp(f(c.x, c.y), v, smooth(d / reach))
        if x < -500 and 150 < z < 192 and (d := DIAGN.line.distance(q)) < 12: v = lerp(v, min(v, far_.level(x, z) + .1 + .35 * max(0, d - 5.4)), smooth((x + 537) / 7))      # the walls of the corner stand free above the valley road
        if 136 < x < 244 and -204 < z < -134 and z > PALE.at(PALE.line.project(q))[1]: d = _ya.distance(q); v = min(v, dn_.level(x, z) + .2 + .3 * max(0, d - .5) + .05 * d * d)      # same beside the hairpin under the ring road
        for g, k in FRONTS:
            if g.contains(q): v = min(v, main_level(x, z) + .12 + .12 * MOTORWAY.distance(q))
        _vm[k] = v
    return v


SURF = unary_union([ASPH, EMED, low_.area, _out, SLIPEDGE, GUTTER, DIAGEDGE, PALEDGE, BPAVE, PLAZAW, SAND, BRICK, TOWNWALK, APRON, SIDEWALK, AP, dn_.area, DNEDGE, WALLW2.buffer(.22)] + ([ramp_.area.buffer(.7).difference(box(-540, 145.6, -480, 187))] if ramp_ else [])).buffer(.02)
VERGE = unary_union([box(-482, 160, 300, 246), Polygon([(295, 118), (330, 116), (372, 84), (396, 60), (412, 40), (438, 40), (506, 40), (500, 20), (496, 40), (478, 80), (452, 116), (430, 140), (402, 164), (360, 188), (300, 210)]).buffer(0), Polygon([(-552, 100), (-514, 60), (-514, 175), (-480, 175), (-480, 216), (-530, 200), (-560, 160)]), Polygon([(-60, -176), (125, -174), (215, -146), (300, -138), (400, -150), (446, -174), (466, -197), (395, -166), (300, -152), (228, -166), (150, -203), (62, -248), (0, -288), (-60, -300)]).buffer(0), _under, box(-245, 280, -60, 344), box(60, 270, 262, 344), box(226, 255, 545, 262)])
VERGE = unary_union([VERGE, MOTORWAY.buffer(7), unary_union([p.area(5) for k, p in SLIP.items() if k != "o2"] + [q.area(5).intersection(box(XE - 1, 0, 716, 260)) for q in (EN, ES, ED)] + [SIDE.area(3.2), SIDEH.buffer(2.6), EYARD.buffer(12), SLIP["o2"].area(6).intersection(box(300, 40, 520, 240)), EB2.area(8).intersection(box(200, 160, 300, 216))]), CORNERA.buffer(6), DIAGN.area(6).union(DIAGS.area(6)).intersection(box(-640, -20, -470, 214)), ringstrip(kerbout, lambda p, w: p + w + OUTW + 5)])
HOUSES = unary_union([Polygon(obb(*c[:5])).buffer(.4) for c in T["context"] if abs(c[0]) < 640 and abs(c[1]) < 420])
VERGE = VERGE.difference(SURF).difference(PLOT.difference(_under)).difference(HOUSES).difference(box(-3000, 216, XW + .02, 300)).difference(box(-545, -200, -523.6, 68)).difference(box(-600, -260, -330, -183)).difference(MEADOW).difference(unary_union(list(STRIPS.values()))).difference(box(-321.9 + 3.05, -270, -300, -186)).difference(box(-360, -262, -324.9, -192))
VERGE = VERGE.difference(unary_union([Polygon([a, b, (b[0], b[1] - .4 * k), (a[0], a[1] - .4 * k)]) for a, b, _, _, k in ABUT])); prepare(VERGE)
VERGE = unary_union([p for p in polys(VERGE.buffer(-.02).buffer(.02)) if p.area > 3])


RUSTY = [[(20, 199.6), (50, 196.6), (80, 193.4), (97, 194.6), (92, 198.6), (62, 202.6), (36, 204.8), (20, 203.6)], [(58, 212), (72, 209.6), (92, 210), (104, 206.4), (112, 211), (113, 217), (100, 219), (80, 217.6), (62, 216)], [(38, 217), (52, 219), (72, 224), (92, 225.6), (116, 227.4), (118, 230.4), (92, 231.6), (60, 231.6), (40, 227)], [(48, 181), (74, 182.6), (92, 188.4), (84, 192.4), (62, 193.6), (47, 190)],
         [(108, 181.4), (130, 181.8), (158, 182.4), (176, 184.8), (178, 188), (160, 189.6), (138, 190.6), (116, 190.6)], [(124, 201), (138, 195.6), (160, 193.4), (168, 195), (156, 200), (142, 204), (128, 207.6)], [(143, 217.4), (156, 211), (170, 203), (184, 194.8), (190, 197), (191, 206), (188, 217), (172, 221), (156, 220.6)],
         [(-98, 219.6), (-70, 217), (-46, 218), (-22, 217.6), (-10, 219), (-12, 228.6), (-34, 231.2), (-62, 231.6), (-88, 232), (-104, 230)], [(-84, 209.6), (-60, 208.6), (-30, 209.4), (-10, 211.6), (-10, 215.6), (-40, 215.6), (-72, 214.8)], [(-26, 182), (-4, 181.6), (12, 184), (30, 189), (28, 192), (8, 189.6), (-12, 187)], [(20, 206), (34, 211), (48, 218.6), (44, 221), (28, 213.4), (18, 208.6)],
         [(-313, 221.6), (-300, 214.6), (-288, 206), (-277, 199.6), (-268, 199), (-262, 203), (-260, 214), (-256, 224), (-252, 231), (-264, 231), (-286, 228.6), (-304, 226.4)], [(-404, 216), (-385, 215.6), (-364, 217.6), (-346, 218.6), (-346, 222), (-366, 224), (-385, 223), (-402, 221)], [(-318, 180.6), (-296, 181), (-276, 181), (-284, 186.4), (-300, 186), (-316, 184.6)], [(-330, 206), (-316, 203), (-303, 201), (-313, 209), (-326, 214)],
         [(-152, 181.6), (-136, 179.8), (-112, 179.6), (-92, 180), (-96, 185), (-116, 187.6), (-140, 188)], [(-166, 208), (-148, 209.6), (-126, 211), (-108, 212.6), (-122, 222), (-140, 230), (-160, 233), (-168, 224)],
         [(232, 199), (256, 196.6), (282, 194), (300, 192), (322, 186), (340, 180), (344, 184), (322, 193.6), (296, 200), (264, 205.6), (236, 208)], [(330, 170), (352, 166), (374, 158), (392, 146), (396, 152), (376, 168), (350, 178), (336, 179)]]
DRY = VERGE.intersection(unary_union([Polygon(spline(r, 3, True)).buffer(0) for r in RUSTY]))

# ==== meshes ==================================================================================================================================
def build():
    m = Model("Roads"); rnd = random.Random(7)
    m.mat("Asphalt", "Asphalt", (121, 120, 118), smooth=35); m.mat("Line", "SmoothPlastic", (226, 225, 218), shadow=False); m.mat("Yellow", "SmoothPlastic", (222, 172, 58), shadow=False); m.mat("Kerb", "Concrete", (172, 170, 162)); m.mat("Pave", "Pavement", (178, 178, 172)); m.mat("Joint", "SmoothPlastic", (150, 149, 143), shadow=False)
    m.mat("Steel", "Metal", (166, 170, 172), .05); m.mat("RailOld", "Metal", (138, 134, 125), .03); m.mat("Olive", "Metal", (118, 122, 84)); m.mat("Dark", "Metal", (74, 78, 82)); m.mat("Deck", "Concrete", (182, 178, 166)); m.mat("Under", "Concrete", (140, 137, 130)); m.mat("Column", "Concrete", (174, 170, 158)); m.mat("Girder", "Metal", (142, 156, 140))
    m.mat("Dry", "Grass", (117, 112, 71), smooth=50); m.mat("Earth", "Ground", (146, 134, 118)); m.mat("Grass", "Grass", (102, 118, 70), smooth=50); m.mat("PanelA", "Concrete", (150, 154, 152)); m.mat("PanelB", "Concrete", (164, 163, 152)); m.mat("Sand", "Pavement", (200, 180, 146)); m.mat("Brick", "Brick", (152, 122, 106), smooth=45); m.mat("Void", "Concrete", (98, 100, 98)); m.mat("Grate", "Metal", (112, 90, 78))
    num = lambda v: v if callable(v) else (lambda x, z: v)

    def carpet(key, geom, level, lift=0.0, step=8.0, tol=.006):
        """Plan area meshed in cells that follow the level function; flat pieces stay whole."""
        up = num(lift)
        for p in polys(geom):
            p = p.simplify(.02); x0, z0, x1, z1 = p.bounds; far = max(abs(x0 + x1), abs(z0 + z1)) / 2 > 700; st = 24 if far else step; prepare(p)
            for i in range(floor(x0 / st), ceil(x1 / st)):
                for j in range(floor(z0 / st), ceil(z1 / st)):
                    c = box(i * st, j * st, (i + 1) * st, (j + 1) * st)
                    if not p.intersects(c): continue
                    for q in ([c] if p.contains(c) else polys(p.intersection(c))):
                        R = [[(x, level(x, z) + up(x, z), z) for x, z in ringof(r)] for r in [q.exterior] + list(q.interiors)]
                        if len(R[0]) > 2: m.poly(key, R[0], True, [r for r in R[1:] if len(r) > 2])

    def outline(geom, step=8.0):
        """Boundary segments with the area on the inner side, wound so that a quad a-b faces outward."""
        for p in polys(geom):
            for r, out in [(p.exterior, True)] + [(i, False) for i in p.interiors]:
                c = [q[:2] for q in LineString(r.coords).segmentize(step).coords]
                if (area(c[:-1]) > 0) != out: c = c[::-1]
                yield from zip(c, c[1:])

    def sheet(key, path, lo, hi, both=False):
        """Upright face along a line, seen from its right-hand side in plan (line toward +X: from -Z)."""
        lo, hi = num(lo), num(hi)
        for a, b in zip(path, path[1:]):
            q = ((a[0], lo(*a), a[1]), (a[0], hi(*a), a[1]), (b[0], hi(*b), b[1]), (b[0], lo(*b), b[1])); m.quad(key, *q)
            if both: m.quad(key, *q[::-1])

    def facing(key, a, b, ya0, ya1, yb0, yb1, away):
        """Upright quad between two plan points that faces away from a plan point."""
        n = (-(b[1] - a[1]), b[0] - a[0]); s = (a[0] - away[0]) * n[0] + (a[1] - away[1]) * n[1]
        if s > 0: a, b, ya0, ya1, yb0, yb1 = b, a, yb0, yb1, ya0, ya1
        m.quad(key, (a[0], ya0, a[1]), (a[0], ya1, a[1]), (b[0], yb1, b[1]), (b[0], yb0, b[1]))

    def fall(key, geom, level, lift=0.0, taken=None, keep=None, deep=.6, least=.12):
        """Closes the free edge of a raised surface down into the ground."""
        t = STRtree(polys(taken)) if taken is not None else None
        for a, b in outline(geom.simplify(.06)):
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); u = _u(a, b); o = Point(c[0] + u[1] * .2, c[1] - u[0] * .2)
            if keep and not keep(*c): continue
            if t is not None and len(t.query(o, predicate="within")): continue
            ya, yb = level(*a) + lift, level(*b) + lift; ga, gb = (min(y - least, terrain(*p) - deep) for p, y in ((a, ya), (b, yb))); m.quad(key, (a[0], ga, a[1]), (a[0], ya, a[1]), (b[0], yb, b[1]), (b[0], gb, b[1]))

    def bank(key, geom, level, lift, taken):
        """Kerb face between a raised strip and the asphalt beside it."""
        t = STRtree(polys(taken))
        for a, b in outline(geom):
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); u = _u(a, b)
            if len(t.query(Point(c[0] + u[1] * .16, c[1] - u[0] * .16), predicate="within")): ya, yb = level(*a), level(*b); m.quad(key, (a[0], ya - .03, a[1]), (a[0], ya + lift, a[1]), (b[0], yb + lift, b[1]), (b[0], yb - .03, b[1]))

    # ---- markings
    def stripe(path, level, w=.16, key="Line", lift=.035):
        for i in range(len(path) - 1):
            a, b = path[i], path[i + 1]; ua = _u(path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]); ub = _u(path[i], path[min(i + 2, len(path) - 1)]); P = [(a[0] - ua[1] * w / 2, a[1] + ua[0] * w / 2), (b[0] - ub[1] * w / 2, b[1] + ub[0] * w / 2), (b[0] + ub[1] * w / 2, b[1] - ub[0] * w / 2), (a[0] + ua[1] * w / 2, a[1] - ua[0] * w / 2)]
            P = [(x, level(x, z) + lift, z) for x, z in P]; n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])); m.quad(key, *(P if n[1] > 0 else P[::-1]))

    def dashes(path, level, on, off, w=.16, area_=None, key="Line", d0=0.0):
        L = LineString(path)
        for l in (lines(L.intersection(area_), 1) if area_ is not None else [L]):
            d = d0
            while d + on * .6 < l.length: stripe([c[:2] for c in substring(l, d, min(l.length, d + on)).coords], level, w, key); d += on + off

    def solid(path, level, w=.16, area_=None, key="Line"):
        L = LineString(path)
        for l in (lines(L.intersection(area_), 1.5) if area_ is not None else [L]): stripe([c[:2] for c in l.simplify(.03).segmentize(8).coords], level, w, key)

    def patch(key, poly, level, lift=.035):
        for p in polys(poly): m.poly(key, [(x, level(x, z) + lift, z) for x, z in ringof(p.exterior)], True)

    def gore(tip, b1, b2, level, pitch=2.6, w=.7, area_=None, line=True, ang=.7):
        """Painted nose: outline and chevrons that point toward the tip."""
        p = Polygon([tip, b1, b2]); c = ((b1[0] + b2[0]) / 2, (b1[1] + b2[1]) / 2); L = hypot(c[0] - tip[0], c[1] - tip[1]); u = _u(tip, c); n = (-u[1], u[0]); h = 9
        if line: solid([tip, b1], level, .2, area_); solid([tip, b2], level, .2, area_)
        inner = p.buffer(-.3) if area_ is None else p.intersection(area_.buffer(-.12))
        for i in range(1, int(L / pitch) + 3):
            o = (tip[0] + u[0] * i * pitch, tip[1] + u[1] * i * pitch)
            for s in (-1, 1): q = Polygon([o, (o[0] + (u[0] + n[0] * s * .7 / ang) * h * ang, o[1] + (u[1] + n[1] * s * .7 / ang) * h * ang), (o[0] + (u[0] + n[0] * s * .7 / ang) * h * ang + u[0] * w * 1.4, o[1] + (u[1] + n[1] * s * .7 / ang) * h * ang + u[1] * w * 1.4), (o[0] + u[0] * w * 1.4, o[1] + u[1] * w * 1.4)]); patch("Line", q.intersection(inner), level)

    def zebra(s, wide, level, f0=0.0, f1=1.0, key="Yellow", rows=True, pitch=1.15, bar=.58):
        """Crossing of the ring road at station s: bars along the traffic, white teeth on both sides."""
        w = pw(s); L0, L1 = w[0] + w[1] * f0 + .3, w[0] + w[1] * f1 - .3; n = max(2, round((L1 - L0) / pitch)); P = lambda t, a: ringline(lambda p, w_: t, s + a, s + a + .01, 1)[0]
        for i in range(n):
            a, b = L0 + (L1 - L0) * (i + .5) / n - bar / 2, L0 + (L1 - L0) * (i + .5) / n + bar / 2
            patch(key, Polygon([P(a, -wide / 2), P(b, -wide / 2), P(b, wide / 2), P(a, wide / 2)]), level)
            if rows:
                for k in (-1, 1): patch("Line", Polygon([P(a - .1, k * (wide / 2 + .35)), P(b + .1, k * (wide / 2 + .35)), P(b + .1, k * (wide / 2 + .85)), P(a - .1, k * (wide / 2 + .85))]), level)

    clear = lambda line, keep_off, least=6: [[c[:2] for c in l.coords] for l in lines(LineString(line).difference(keep_off), least)]
    # ---- rails
    def beam(path, level, key="Steel", h=.78, base=0.0, near=1, post=4.0):
        """W-beam guard rail on posts, both sides visible."""
        c = [q[:2] for q in LineString(path).simplify(.05).segmentize(8 if near == 2 else 12).coords]; lv = lambda q: level(*q) + base
        prof = [(0, h), (.07, h - .08), (.02, h - .155), (.07, h - .23), (0, h - .31)] if near == 2 else [(.06, h), (.0, h - .16), (.06, h - .31)] if near else [(.04, h), (.04, h - .31)]
        for i, (a, b) in enumerate(zip(c, c[1:])):
            ya, yb = lv(a), lv(b); u = _u(a, b); n = (-u[1], u[0])
            for s in (-1, 1):
                for (d0, y0), (d1, y1) in zip(prof, prof[1:]):
                    q = [(a[0] + n[0] * d0 * s, ya + y0, a[1] + n[1] * d0 * s), (b[0] + n[0] * d0 * s, yb + y0, b[1] + n[1] * d0 * s), (b[0] + n[0] * d1 * s, yb + y1, b[1] + n[1] * d1 * s), (a[0] + n[0] * d1 * s, ya + y1, a[1] + n[1] * d1 * s)]
                    m.quad(key, *(q if s < 0 else q[::-1]))
        L = LineString(path); k = max(1, round(L.length / (post if near else 9)))
        for i in range(k + 1):
            d = L.length * i / k; p = L.interpolate(d).coords[0]; q = L.interpolate(min(L.length, d + .1)).coords[0]; u = _u(p, q) if d < L.length - .1 else u; y = lv(p); f = .05
            for a, b in ((((-f, 0), (f, 0)), ((0, -f), (0, f))) if near == 2 else (((-f, -f * .4), (f, f * .4)),)):
                A, B = (p[0] + u[0] * a[0] - u[1] * a[1], p[1] + u[1] * a[0] + u[0] * a[1]), (p[0] + u[0] * b[0] - u[1] * b[1], p[1] + u[1] * b[0] + u[0] * b[1]); q_ = ((A[0], y - .05, A[1]), (A[0], y + h - .06, A[1]), (B[0], y + h - .06, B[1]), (B[0], y - .05, B[1])); m.quad(key, *q_); m.quad(key, *q_[::-1])

    def pickets(path, level, base=0.0, h=1.1, key="Steel", pitch=.22, post=2.4, w=.018, near=True):
        """Bar railing: hand rail, bottom rail, thin upright bars, a flat post every bay."""
        if not near: pitch, w, post = pitch * 4, w * 2.6, post * 1.5
        L = LineString(path); n = max(1, round(L.length / post)); k = max(2, round(post / pitch)); lv = lambda q: level(*q) + base
        for i in range(n):
            a, b = L.interpolate(L.length * i / n).coords[0][:2], L.interpolate(L.length * (i + 1) / n).coords[0][:2]; ya, yb = lv(a), lv(b); u = _u(a, b)
            for y0, y1 in ((h - .07, h), (.1, .15)):
                q = ((a[0], ya + y0, a[1]), (a[0], ya + y1, a[1]), (b[0], yb + y1, b[1]), (b[0], yb + y0, b[1])); m.quad(key, *q); m.quad(key, *q[::-1])
            for j in range(k):
                t = j / k; x, z, y = lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(ya, yb, t); f = .05 if j == 0 else w; q = ((x - u[0] * f, y + (0 if j == 0 else .1), z - u[1] * f), (x - u[0] * f, y + h - .02, z - u[1] * f), (x + u[0] * f, y + h - .02, z + u[1] * f), (x + u[0] * f, y + (0 if j == 0 else .1), z + u[1] * f)); m.quad(key, *q); m.quad(key, *q[::-1])

    isnear = lambda c: abs(c[0]) < 470 and abs(c[1]) < 300

    # ---- bridges
    def span(left, right, level, depth, beams, fascia="Deck", soffit="Under", ribs="Deck", thick=.35, lip=.22, edge=None):
        """Deck between two edge lines: fascia, soffit slab and I-beams under it. edge = depth of the fascia."""
        edge = edge or .75
        for i in range(len(left) - 1):
            a, b, c, d = left[i], left[i + 1], right[i + 1], right[i]; mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2); Y = [level(*q) for q in (a, b, c, d)]
            for (p, q, yp, yq) in ((a, b, Y[0], Y[1]), (d, c, Y[3], Y[2])): facing(fascia, p, q, yp - edge, yp + lip, yq - edge, yq + lip, mid)
            V = [(p[0], y - thick, p[1]) for p, y in zip((a, b, c, d), Y)]; m.poly(soffit, V, False)
            for k in range(beams):
                f = (k + .5) / beams; g = .26 / max(1, hypot(a[0] - d[0], a[1] - d[1])); P = lambda t, e, p, q, yp, yq: (lerp(p[0], q[0], t), lerp(yp, yq, t) - e, lerp(p[1], q[1], t)); A = [P(f + s * g, e, a, d, Y[0], Y[3]) for s, e in ((-1, thick), (-1, depth), (1, depth), (1, thick))]; B = [P(f + s * g, e, b, c, Y[1], Y[2]) for s, e in ((-1, thick), (-1, depth), (1, depth), (1, thick))]
                for j in range(3): m.quad(ribs, A[j], A[j + 1], B[j + 1], B[j]); m._fix(ribs, 2, np.mean(A + B, 0) + (0, .2, 0))

    def pier(c, u, width, top_y, kind="round", r=1.3, cap=1.7):
        """Column with hammerhead; u = direction of the road, width = length of the head across it."""
        ang = degrees(atan2(u[1], u[0])); g = min(terrain(c[0] + i, c[1] + j) for i in (-1, 1) for j in (-1, 1)) - 1; y = top_y
        if y - cap - g < 1: return False
        m.prism("Column", obb(*c, 2.3, width, ang), y - cap * .5, y, True, True); m.loft("Column", [(y - cap, obb(*c, 2.3, width * .42, ang)), (y - cap * .5, obb(*c, 2.3, width, ang))], False, True)
        if kind == "round": m.lathe("Column", c[0], c[1], [(r, g), (r, y - cap)], 16)
        else:
            m.wall("Column", obb(*c, 2.2, 4, ang), g, y - cap)
            for s in (-1, 1): q = (c[0] + u[0] * 1.12 * s, c[1] + u[1] * 1.12 * s); n = (-u[1] * .22, u[0] * .22); facing("Under", (q[0] - n[0], q[1] - n[1]), (q[0] + n[0], q[1] + n[1]), g, y - cap, g, y - cap, c)
        m.collider(obb(*c, 2.4, 2.8 if kind == "round" else 4, ang), g, y); return True

    # ==== surfaces
    LOOPVIA = substring(LOOP.line, *sorted((LOOP.line.project(Point(104.4, -239.5)), LOOP.line.project(Point(500, -170.4))))).buffer(9, cap_style=2); prepare(LOOPVIA)
    onair = lambda x, z: onvia.contains(Point(x, z)) or LOOPVIA.contains(Point(x, z))
    mark_ = [0, defaultdict(int)]
    def count(label):
        if os.environ.get("IFC_COUNT"): d = {k: len(v) - mark_[1][k] for k, v in m.tris.items() if len(v) - mark_[1][k] > 300}; mark_[1] = defaultdict(int, {k: len(v) for k, v in m.tris.items()}); print("  ", label, d)
    PASSX = PASS.buffer(1.0, join_style=2); prepare(PASSX)
    raised = unary_union([_out, SLIPEDGE, GUTTER, PLAZAW]); NEARBOX = box(-560, -420, 560, 420)
    carpet("Asphalt", top_.area.union(top_.area.buffer(.1).intersection(raised)).simplify(.04), top_.level); carpet("Kerb", EYARD.difference(EB2.area(.3)).buffer(-.05), eyard, .03, 12); carpet("Asphalt", far_.area.intersection(NEARBOX).simplify(.05), far_.level); carpet("Asphalt", far_.area.difference(NEARBOX).simplify(.1), far_.level, 0, 24)
    carpet("Kerb", low_.area, low_.level); carpet("Asphalt", _ya.intersection(dn_.area).difference(YARDL), dn_.level); _yg = unary_union([g.buffer(.18) for g in YGREEN]); carpet("Pave", YARDL.intersection(dn_.area).difference(_yg), dn_.level, 0, 12)
    for g in YGREEN: c = g.buffer(.18).difference(g); carpet("Kerb", c, dn_.level, .15, 12); carpet("Grass", g, dn_.level, .14, 12); bank("Kerb", g.buffer(.18), dn_.level, .15, YARDL.buffer(.5))
    carpet("Asphalt", APRON, apron_level, .004)
    J = SIDEWALK.difference(APRON); carpet("Pave", J.difference(_kin.buffer(-.06)), pave_level); carpet("Kerb", J.intersection(_kin), pave_level, .012); carpet("Pave", ringstrip(lambda p, w: -1.3, lambda p, w: .25), pave_level, -.07); carpet("Pave", ringstrip(lambda p, w: p - .7, lambda p, w: p + .05).difference(APRON.buffer(.05)), pave_level, -.05); bank("Kerb", J, ring_level, .17, unary_union([RINGWAY.buffer(.02), APRON]))
    count("pave")
    # slab joints of the campus pavement
    for a, b in ((.0, 1),):
        L = LineString(ringline(lambda p, w: p * .5, 0, _EL)); Jn = J.buffer(-.3)
        for f in (.36, .68):
            for l in lines(LineString(ringline(lambda p, w, f=f: p * f, 0, _EL)).intersection(Jn), 2): stripe([c[:2] for c in l.simplify(.03).segmentize(8).coords], pave_level, .03, "Joint", .03)
        n = int(_EL / 3.2)
        for i in range(n):
            s = i * 3.2; q = ringline(lambda p, w: .25, s, s + .01, 1)[0], ringline(lambda p, w: p - .3, s, s + .01, 1)[0]
            if Jn.contains(LineString(q)): stripe(q, pave_level, .03, "Joint", .03)
    every = unary_union([SURF, VERGE.buffer(.03)])
    lvl_low = lambda x, z: PALE.ylevel(x, z)
    onvia = ringstrip(lambda p, w: -9, lambda p, w: 40, *NEVIA)
    for key, g, lv, h in (("Kerb", _out, top_.level, .15), ("Kerb", SLIPEDGE, top_.level, .13), ("Kerb", GUTTER, top_.level, .1), ("Kerb", DIAGEDGE, far_.level, .14), ("Kerb", PALEDGE, lvl_low, .14), ("Kerb", DNEDGE, dn_.level, .14), ("Pave", AP, lambda x, z: WBY(z), .16), ("Pave", BPAVE, wb_level, .16), ("Pave", PLAZAW, lambda x, z: top_.level(x, z), .13)):
        g = g.simplify(.07); carpet(key, g, lv, h); bank("Kerb", g, lv, h, ASPH.union(low_.area).union(dn_.area).buffer(.12)); fall("Deck" if key == "Kerb" else "Kerb", g, lv, h, every, (lambda x, z: not PASSX.contains(Point(x, z))) if lv is lvl_low else (lambda x, z: not onair(x, z)))
    fall("Deck", top_.area, top_.level, 0, every, lambda x, z: not onair(x, z) and not (z > 200 and -196 < x < -172 or 200 < x < 226 and abs(z - ZB["E"][0] - .3) < .8))
    fall("Deck", far_.area.intersection(box(-560, -360, 560, 360)), far_.level, 0, every); fall("Deck", low_.area, low_.level, 0, every, lambda x, z: not PASSX.contains(Point(x, z))); fall("Deck", dn_.area, dn_.level, 0, every)
    tw = TOWNWALK.simplify(.12); twn = tw.intersection(box(-480, -400, 480, 400)); carpet("Pave", twn, far_.level, .16, 14); carpet("Pave", unary_union([p for p in polys(tw.difference(box(-480, -400, 480, 400))) if p.area > 25]).simplify(.3), far_.level, .16, 30)
    bank("Kerb", twn, far_.level, .16, far_.area.buffer(.3)); fall("Kerb", twn, far_.level, .16, every, lambda x, z: x > -430, .3)
    count("kerbs+town")
    # medians: bare earth and gravel, a low concrete kerb between main and collector road
    for k, g in STRIP.items(): carpet("Earth", g, main_level, -.05, 12)
    carpet("Earth", EMED.buffer(.5), far_.level, -.05, 12)
    for q, s, o, e in ((EN, 1, .55, 0), (EN, -1, .75, 1), (ES, -1, .55, 0), (ES, 1, .38, 1), (ED, -1, .38, 1), (ED, 1, .75, 1)):      # rails of the traced part go on without a break
        d0 = q.line.project(Point(XE, q.line.interpolate(12).y)); l = [q.at(d, s * (q.w(d) / 2 + o)) for d in np.append(np.arange(0, 12, 1.0), np.arange(12, min(q.L, 200), 7))]
        for l in clear(l, top_.area.buffer(.1).union(box(-999, 0, XE, 400)).union(far_.area.buffer(.1)), 5): beam(l, far_.level, "RailOld", base=.08 if e else -.05)
    for a, b in (("A", "B"), ("C", "D")):
        P = [(x, (bot(a, x) + top(b, x)) / 2) for x in _xs if top(b, x) - bot(a, x) > 1.1]
        for q in ([P] if P else []):
            for s in (-1, 1): e = shift(q, .24 * s); sheet("Deck", e if s < 0 else e[::-1], lambda x, z: main_level(x, z) - .1, lambda x, z: main_level(x, z) + .32)
            carpet("Deck", LineString(q).buffer(.24, cap_style=2), main_level, .32, 40)
    carpet("Pave", MEADOW.difference(PARKA.buffer(.2)), verge, .07, 4); GROUND_ = VERGE.difference(DRY); carpet("Grass", GROUND_, verge, 0, 6.25); carpet("Dry", DRY, verge, 0, 6.25)
    pk = lambda x, z: -22.4 + .02; carpet("Kerb", PARKA.buffer(.25).difference(PARKA), pk, .2); bank("Kerb", PARKA.buffer(.25).difference(PARKA), pk, .2, PARKA.buffer(.1)); carpet("Asphalt", PARKA, pk, .05); fall("Kerb", MEADOW.union(PARKA), pk, .06, every.union(MEADOW.buffer(.05)), lambda x, z: z > 217, .6)
    for a in np.linspace(.06 * pi, .94 * pi, 13):                    # radial bays of the small car park
        stripe([(-460.6 + (17 - r) * cos(a), 221.4 - (13 - r) * sin(a)) for r in (.3, 5.2)], pk, .12, "Line", .085)
    count("median verge")
    # south-west corner: paved decks above the ramp, retaining walls, portal
    def skirt(key, geom, level, lo, keep=None, step=4):
        """Upright faces round an area from its level down to lo."""
        for a, b in outline(geom, step):
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if keep and not keep(*c): continue
            la, lb = lo(*a), lo(*b); ya, yb = level(*a), level(*b)
            if ya - la > .02 or yb - lb > .02: m.quad(key, (a[0], min(la, ya), a[1]), (a[0], ya, a[1]), (b[0], yb, b[1]), (b[0], min(lb, yb), b[1]))
    carpet("Sand", SAND, sand_level, 0, 60); skirt("Deck", SAND, sand_level, lambda x, z: min(sand_level(x, z) - .1, min(top_.level(x + dx, z + dz) for dx in (-1, 1) for dz in (-1, 1)) - .4, terrain(x, z) - .5 if x < -521 and OPEN else 9), lambda x, z: z > 145.8 or not OPEN)
    carpet("Brick", BRICK, brick_level, 0, 60); foot_b = lambda x, z: min(terrain(x, z), far_.level(x, z) if x < -500 else 9) - .8
    skirt("Column", BRICK, brick_level, foot_b, lambda x, z: not (OPEN and RAMP.line.distance(Point(x, z)) < 4.4 and PORTAL.distance(Point(x, z)) < .1) and CORNERA.distance(Point(x, z)) > 1.7)
    edge_ = [e for e in outline(BRICK, 99) if CORNERA.distance(Point((e[0][0] + e[1][0]) / 2, (e[0][1] + e[1][1]) / 2)) > 1.7]     # parapet and rail along the drop
    for a, b in edge_:
        u = _u(a, b); n = (-u[1] * .3, u[0] * .3); q = [(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1])]; Y = [brick_level(*c) for c in (a, b)]; mid_ = ((q[0][0] + q[1][0]) / 2 + n[0] * 9, (q[0][1] + q[1][1]) / 2 + n[1] * 9); far__ = (mid_[0] - n[0] * 30, mid_[1] - n[1] * 30)
        facing("Column", a, b, Y[0] - .1, Y[0] + .45, Y[1] - .1, Y[1] + .45, mid_); facing("Column", q[0], q[1], Y[0], Y[0] + .45, Y[1], Y[1] + .45, far__); m.poly("Column", [(a[0], Y[0] + .45, a[1]), (b[0], Y[1] + .45, b[1]), (q[1][0], Y[1] + .45, q[1][1]), (q[0][0], Y[0] + .45, q[0][1])])
        pickets([(a[0] + n[0] / 2, a[1] + n[1] / 2), (b[0] + n[0] / 2, b[1] + n[1] / 2)], brick_level, .45, 1.0)
        L_ = hypot(b[0] - a[0], b[1] - a[1])
        for i in range(1, int(L_ / 3)):                              # joints of the concrete face
            p = (lerp(a[0], b[0], i * 3 / L_), lerp(a[1], b[1], i * 3 / L_)); o_ = (-n[0] * .1, -n[1] * .1); facing("Under", (p[0] - u[0] * .03 + o_[0], p[1] - u[1] * .03 + o_[1]), (p[0] + u[0] * .03 + o_[0], p[1] + u[1] * .03 + o_[1]), foot_b(*p) if RAMP.line.distance(Point(p)) > 4.4 or PORTAL.distance(Point(p)) > .1 else brick_level(*p) - 3, brick_level(*p) + .3, foot_b(*p) if RAMP.line.distance(Point(p)) > 4.4 or PORTAL.distance(Point(p)) > .1 else brick_level(*p) - 3, brick_level(*p) + .3, mid_)
    if ramp_:
        carpet("Asphalt", ramp_.area, ramp_.level); out_ = box(-560, 188.6, -480, 240).union(box(-560, 0, -480, 144.6)); solid(RAMP.side(-1, extra=-.5), RAMP.ylevel); solid(RAMP.side(1, extra=-.5), RAMP.ylevel); dashes(RAMP.side(0), RAMP.ylevel, 3, 3)
        def deck_(x, z):
            q = Point(x, z); return sand_level(x, z) if SAND.distance(q) < .6 else brick_level(x, z) if BRICK.distance(q) < .6 else top_.level(x, z)
        ceil_ = lambda x, z: min(deck_(x, z) - .8, RAMP.ylevel(x, z) + 5.8)
        dp = RAMP.line.project(Point(-501.4, 187)); dn0 = RAMP.line.project(Point(-519.4, 145.6))
        for s in (-1, 1):
            cut = [RAMP.at(d, s * (RAMP.w(d) / 2 + .02)) for d in np.linspace(4, dn0, 26)]; sheet("PanelB", cut if s > 0 else cut[::-1], lambda x, z: RAMP.ylevel(x, z) - .3, lambda x, z: max(RAMP.ylevel(x, z) + .5, ring_level(x, z) + .4 if x > RAMP.at(RAMP.line.project(Point(x, z)))[0] else min(ring_level(x, z), terrain(x - 6, z) + .5)))      # walls of the open cut
            tun = [RAMP.at(d, s * (RAMP.w(d) / 2 + .02)) for d in np.linspace(dn0, dp + 1.6, 14)]; sheet("PanelB", tun if s > 0 else tun[::-1], lambda x, z: RAMP.ylevel(x, z) - .3, lambda x, z: ceil_(x, z) + .05)
        D_ = np.linspace(dn0, dp, 14)
        for d, e in zip(D_, D_[1:]): V = [RAMP.at(d, -RAMP.w(d) / 2 - .1), RAMP.at(e, -RAMP.w(e) / 2 - .1), RAMP.at(e, RAMP.w(e) / 2 + .1), RAMP.at(d, RAMP.w(d) / 2 + .1)]; m.poly("Under", [(x, ceil_(x, z), z) for x, z in V], False)
        a, b = RAMP.at(dn0, -3.7), RAMP.at(dn0, 3.7); facing("Column", a, b, ceil_(*a), deck_(a[0], a[1] + .3) + .5, ceil_(*b), deck_(b[0], b[1] + .3) + .5, (a[0] + 3, a[1] + 9)); facing("Column", (a[0], a[1] + .3), (b[0], b[1] + .3), deck_(a[0], a[1] + .4) - .1, deck_(a[0], a[1] + .4) + .5, deck_(b[0], b[1] + .4) - .1, deck_(b[0], b[1] + .4) + .5, (a[0] + 3, a[1] - 9)); m.poly("Column", [(a[0], deck_(a[0], a[1] + .4) + .5, a[1]), (b[0], deck_(b[0], b[1] + .4) + .5, b[1]), (b[0], deck_(b[0], b[1] + .4) + .5, b[1] + .3), (a[0], deck_(a[0], a[1] + .4) + .5, a[1] + .3)]); pickets([(a[0], a[1] + .15), (b[0], b[1] + .15)], lambda x, z: deck_(x, z + .4), .5, 1.0)
        rim = [LineString([a, b]) for a, b in outline(BRICK, 99) if PORTAL.distance(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) < .1 and RAMP.line.distance(LineString([a, b])) < 1]      # portal: head wall over the opening, jambs beside it
        for l in rim:
            for part, open__ in ((l.intersection(RAMP.area()), 1), (l.difference(RAMP.area()).intersection(RAMP.line.buffer(4.4)), 0)):
                for g in lines(part, .05): a, b = g.coords[0], g.coords[-1]; m.quad("Column", (a[0], ceil_(*a) if open__ else RAMP.ylevel(*a) - .4, a[1]), (a[0], brick_level(*a), a[1]), (b[0], brick_level(*b), b[1]), (b[0], ceil_(*b) if open__ else RAMP.ylevel(*b) - .4, b[1]))
        W = RAMPWING; sheet("Column", W[::-1], lambda x, z: RAMP.ylevel(x, z) - .4, ramp_wing, both=False)      # wing wall along the way out
        W2 = shift(W, .3) if Point(shift(W, .3)[4]).distance(RAMP.line) > Point(W[4]).distance(RAMP.line) else shift(W, -.3); sheet("Column", W2, lambda x, z: ramp_wing(x, z) - .4, ramp_wing)
        for p, r_ in zip(W[1:-1], W[2:]): u = _u(p, r_); o_ = RAMP.line.interpolate(RAMP.line.project(Point(p))); q = (lerp(p[0], o_.x, .012), lerp(p[1], o_.y, .012)); facing("Under", (q[0] - u[0] * .03, q[1] - u[1] * .03), (q[0] + u[0] * .03, q[1] + u[1] * .03), RAMP.ylevel(*p), ramp_wing(*p) - .05, RAMP.ylevel(*p), ramp_wing(*p) - .05, (2 * p[0] - o_.x, 2 * p[1] - o_.y))
        for (a, b), (c, d) in zip(zip(W, W[1:]), zip(W2, W2[1:])): m.poly("Column", [(p[0], ramp_wing(*q), p[1]) for p, q in ((a, a), (b, b), (d, b), (c, a))])
    # walls under the corner lane above the valley road, and under the higher road beside the hairpin
    for path_, lv, lo_, keep_ in ((CORNER, top_.level, lambda x, z: min(far_.level(x, z), terrain(x, z)) - .6, lambda x, z: -538 < x < -511), (PALE, lambda x, z: PALE.ylevel(x, z), lambda x, z: min(dn_.level(x, z), terrain(x, z)) - .6, lambda x, z: 134 < x < 246 and not PASSX.contains(Point(x, z)))):
        for s in (-1, 1):
            P_ = path_.side(s, 2.5, extra=1.6 if path_ is CORNER else 1.0)
            if path_ is CORNER and DIAGN.line.distance(Point(P_[24])) > DIAGN.line.distance(Point(path_.side(-s, 2.5, extra=1.6)[24])) or path_ is PALE and P_[len(P_) // 2][1] < path_.side(-s, 2.5, extra=1.0)[len(P_) // 2][1]: continue
            for i, (a, b) in enumerate(zip(P_, P_[1:])):
                c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if not keep_(*c): continue
                o_ = path_.line.interpolate(path_.line.project(Point(c))); o_ = (o_.x, o_.y); facing("Column", a, b, lo_(*a), lv(*a) + .12, lo_(*b), lv(*b) + .12, o_); u = _u(a, b)
                if i % 2: q = (lerp(a[0], o_[0], -.012), lerp(a[1], o_[1], -.012)); facing("Under", (q[0] - u[0] * .03, q[1] - u[1] * .03), (q[0] + u[0] * .03, q[1] + u[1] * .03), lo_(*a), lv(*a) - .02, lo_(*a), lv(*a) - .02, o_)
    # retaining wall between the loop and the higher roads, with coping
    W = [c[:2] for c in WALLW2.segmentize(3).coords]; f_, b_ = shift(W, .2), shift(W, -.2); lo_ = lambda x, z: loop_level(x, z) - .5
    for i in range(len(W) - 1):
        T_ = [wall_top(*W[k]) for k in (i, i + 1)]; B_ = [min(loop_level(*W[k]), terrain(*W[k])) - .5 for k in (i, i + 1)]; o1, o2 = W[i], W[i + 1]; up_ = ((o1[0] + o2[0]) / 2, (o1[1] + o2[1]) / 2 - 5); dn__ = (up_[0], up_[1] + 10)
        facing("Column", f_[i], f_[i + 1], B_[0], T_[0], B_[1], T_[1], up_); facing("Column", b_[i], b_[i + 1], T_[0] - .6, T_[0], T_[1] - .6, T_[1], dn__); m.poly("Column", [(p[0], t, p[1]) for p, t in ((f_[i], T_[0]), (f_[i + 1], T_[1]), (b_[i + 1], T_[1]), (b_[i], T_[0]))])
        if i % 2: p = f_[i]; u = _u(f_[i], f_[i + 1]); facing("Under", (p[0] - u[0] * .03, p[1] + .03), (p[0] + u[0] * .03, p[1] + .03), loop_level(*p) - .3, T_[0] - .1, loop_level(*p) - .3, T_[0] - .1, up_)
    for k in (0, -1): facing("Column", f_[k], b_[k], loop_level(*W[k]) - .5, wall_top(*W[k]), loop_level(*W[k]) - .5, wall_top(*W[k]), W[1] if k == 0 else W[-2])
    beam(W, wall_top, "RailOld", base=-.02, near=True)
    # yard beside the ring road: low wall round it; passage of the ground lane below the decks
    for a, b in outline(EYARD.buffer(.35), 6):
        c = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if EB2.line.distance(c) < 5: continue
        u = _u(a, b); n = (-u[1] * .3, u[0] * .3); y0, y1 = eyard(*a), eyard(*b); q = [(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1])]; o_ = (EYARD.centroid.x, EYARD.centroid.y); facing("Column", a, b, y0 - 1.6, y0 + .75, y1 - 1.6, y1 + .75, (c.x + n[0] * 20, c.y + n[1] * 20)); facing("Column", q[0], q[1], y0, y0 + .75, y1, y1 + .75, (c.x - n[0] * 20, c.y - n[1] * 20)); m.poly("Column", [(a[0], y0 + .75, a[1]), (b[0], y1 + .75, b[1]), (q[1][0], y1 + .75, q[1][1]), (q[0][0], y0 + .75, q[0][1])])
    P_ = PALE.area(1.0).intersection(PASSX); under_ = lambda x, z: PALE.ylevel(x, z) - .7
    for p in polys(P_): m.poly("Under", [(x, under_(x, z), z) for x, z in ringof(p.exterior)], False)
    for a, b in outline(P_, 99):
        c = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); ya, yb = PALE.ylevel(*a) + .14, PALE.ylevel(*b) + .14; o_ = (P_.centroid.x, P_.centroid.y)
        if PASSX.exterior.distance(c) < .2 and PALE.area(.9).contains(c): facing("Column", a, b, dn_.level(*a) - .5, under_(*a), dn_.level(*b) - .5, under_(*b), (2 * c.x - o_[0], 2 * c.y - o_[1]))     # abutments
        else: facing("Deck", a, b, ya - 1.3, ya, yb - 1.3, yb, o_)

    count("ramp")
    # ==== walls and decks
    # panel wall between the two levels of Finans Caddesi: octagonal precast panels in staggered rows
    sa, sb = along((-405, -160.4), (-228, -161.6)); foot = ringline(lambda p, w: p + LOW, sa, sb, 1.0); flip = foot[0][0] > foot[-1][0]; foot = foot[::-1] if flip else foot; base = LineString(foot); Y0 = lambda x: ring_level(x, -168); Y1 = lambda x: upper_level(x, -175) + .3
    back = LineString(ringline(lambda p, w: p + LOW + WALLW, sa, sb, 4)); FACE = lambda t, y, d=0.0: (lambda c: (c[0], y, c[1] + d))(base.interpolate(t).coords[0])
    face_ = [c[:2] for c in base.segmentize(6).coords]; sheet("Void", face_[::-1], lambda x, z: Y0(x) - .4, lambda x, z: max(Y1(x) - .12, Y0(x) - .3))
    pw_, ph = 1.72, 1.42; ch = .36
    for i in range(int(base.length / pw_) + 1):
        for j in range(8):
            t = i * pw_; y = -9.3 + j * ph + (ph / 2 if i % 2 else 0); c = base.interpolate(min(t, base.length)).coords[0]; lo, hi = Y0(c[0]) + .1, Y1(c[0]) - .9
            if y > hi or y + ph < lo or t + pw_ > base.length: continue
            c0, c1 = t + pw_ / 2, ch / 2; X = (pw_ / 2 - c1, pw_ / 2 + c1); h1, h2, h3, h4 = (ph * f + e for f, e in ((.25, -c1), (.25, c1), (.75, -c1), (.75, c1)))
            q = Polygon([(c0 - X[0], y), (c0 + X[0], y), (c0 + X[0], y + h1), (c0 + X[1], y + h2), (c0 + X[1], y + h3), (c0 + X[0], y + h4), (c0 + X[0], y + ph), (c0 - X[0], y + ph), (c0 - X[0], y + h4), (c0 - X[1], y + h3), (c0 - X[1], y + h2), (c0 - X[0], y + h1)]).buffer(-.022, join_style=2).intersection(box(-9, lo, 9999, hi))
            for p in polys(q):
                V = [FACE(a, b, .05) for a, b in ringof(p.exterior)]; key = "PanelB" if (i * 5 + j * 3) % 7 < 2 else "PanelA"; o = FACE(p.centroid.x, p.centroid.y, .05); inn = p.buffer(-.11, join_style=2); near_ = y < Y0(c[0]) + 3.9 and inn.geom_type == "Polygon" and inn.area > .4
                if not near_: [m.tri(key, o, V[k - 1], V[k]) for k in range(len(V))]; m._fix(key, len(V), np.add(o, (0, 0, -5))); continue
                R_ = ringof(inn.exterior); m_ = len(m.tris[key]); hole = np.array([q for q in ringof(p.exterior) + R_]); idx = __import__("mapbox_earcut").triangulate_float64(hole, np.array([len(hole) - len(R_), len(hole)], dtype=np.uint32)).reshape(-1, 3)      # raised rim
                for t3 in idx: m.tri(key, *[FACE(*hole[q], .06) for q in t3])
                m._fix(key, len(m.tris[key]) - m_, np.add(o, (0, 0, -5))); t0, _, t1, _ = inn.bounds; nr = max(2, round((t1 - t0) / .21)); cut_ = lambda t: (lambda g: (g.bounds[1], g.bounds[3]) if not g.is_empty else (o[1], o[1]))(inn.intersection(LineString([(t, -50), (t, 50)])))
                G_ = [lerp(t0, t1, r / nr) for r in range(nr + 1)]; G_ = sorted(set([g for g in G_ if all(abs(g - v[0]) > .06 for v in R_)] + [round(v[0], 3) for v in R_])); G_ = [g for i, g in enumerate(G_) if not i or g - G_[i - 1] > .004]
                for r in range(len(G_) - 1): ta, tb = G_[r], G_[r + 1]; (a0, a1), (b0, b1) = cut_(ta + 1e-4), cut_(tb - 1e-4); da, db = (.055, .0) if r % 2 else (.0, .055); m.quad(key, FACE(ta, a0, da + .005), FACE(ta, a1, da + .005), FACE(tb, b1, db + .005), FACE(tb, b0, db + .005)); m._fix(key, 2, np.add(o, (0, 0, -5)))
    cope = [((x, z), max(Y1(x), Y0(x) + .3)) for x, z in face_]
    for (a, ya), (b, yb) in zip(cope, cope[1:]):
        A, B = (a[0], a[1] + .12), (b[0], b[1] + .12); C, D = (a[0], a[1] - WALLW), (b[0], b[1] - WALLW); facing("Kerb", A, B, max(ya - .9, Y0(a[0]) - .2), ya, max(yb - .9, Y0(b[0]) - .2), yb, C); facing("Kerb", C, D, ya - 1, ya, yb - 1, yb, A); m.poly("Kerb", [(A[0], ya, A[1]), (B[0], yb, B[1]), (D[0], yb, D[1]), (C[0], ya, C[1])]); m.poly("Kerb", [(p[0], max(y - .9, Y0(p[0]) - .2), p[1]) for p, y in ((A, ya), (B, yb), (D, yb), (C, ya))], False)
        if hypot(b[0] - a[0], b[1] - a[1]) > 2: g_ = _u(A, B); facing("Joint", (A[0] - .02, A[1] + .03), (A[0] + .02, A[1] + .03), max(ya - .88, Y0(a[0])), ya - .02, max(ya - .88, Y0(a[0])), ya - .02, C)
    toe = ringstrip(lambda p, w: p + LOW - .42, lambda p, w: p + LOW, sa, sb); carpet("Kerb", toe, ring_level, .16); bank("Kerb", toe, ring_level, .16, RINGLOW.difference(toe))      # kerb and gutter at the foot
    ct = lambda x, z: max(Y1(x), Y0(x) + .3); pickets([(x, z - .3) for x, z in face_ if Y1(x) - Y0(x) > .9], ct, 0, 1.05, "Dark", .2, w=.024)
    m.collider([(-400, -172.4), (-232, -172.4), (-232, -171.6), (-400, -171.6)], -9, -1)

    count("panelwall")
    # ring road on its viaduct: beams, round columns, scalloped edge beam
    s0, s1 = NEVIA; IN, OUTE = ringline(lambda p, w: .1, s0, s1, 7), ringline(lambda p, w: p + w + OUTW, s0, s1, 7)
    if "loop" in TAPER:                                              # the deck widens under the merging lane of the loop road
        TL = TAPER["loop"][0].buffer(1.45); prepare(TL)
        for i, p in enumerate(OUTE):
            n = _nrm(_E.project(Point(p))); k = next((k for k in np.arange(8, -.1, -.2) if TL.contains(Point(p[0] + n[0] * k, p[1] + n[1] * k))), 0); OUTE[i] = (p[0] + n[0] * k, p[1] + n[1] * k)
    def scallops(E, level, away, y=-.22, r=.62, pitch=1.5):
        L = LineString(E); n = round(L.length / pitch)
        for i in range(n):
            q, q2 = L.interpolate((i + .5) * L.length / n).coords[0], L.interpolate((i + .5) * L.length / n + .1).coords[0]; u = _u(q, q2); o = (-u[1], u[0]); a = away(*q); s = 1 if (q[0] - a[0]) * o[0] + (q[1] - a[1]) * o[1] > 0 else -1; c = (q[0] + o[0] * s * .05, level(*q) + y, q[1] + o[1] * s * .05)
            V = [(c[0] + u[0] * r * cos(k * pi / 5), c[1] - r * .8 * sin(k * pi / 5), c[2] + u[1] * r * cos(k * pi / 5)) for k in range(6)]
            for k in range(1, 5): m.tri("Kerb", V[0], V[k], V[k + 1])
            m._fix("Kerb", 4, (a[0], c[1], a[1]))
    ringmid = lambda x, z: (lambda q: (q.x, q.y))(_E.interpolate(_E.project(Point(x, z)))); scallops(OUTE, ring_level, ringmid)
    fall_ = ringline(lambda p, w: p + w + OUTW, s0, s1, 7)
    D = np.arange(s0 + 8, s1 - 4, 28.5)
    for s in D:
        w = pw(s); c = ringline(lambda p, w_: (p + w_ + OUTW) * .5, s, s + .01, 1)[0]; n = _nrm(s); pier(c, (n[1], -n[0]), sum(w) + OUTW - .6, ring_level(*c) - 1.75)
    for s, k in ((s0, 1), (s1, -1)):                                 # abutments
        a, b = (ringline(lambda p, w, f=f: f(p, w), s, s + .01, 1)[0] for f in (lambda p, w: .1, lambda p, w: p + w + OUTW)); o = ringline(lambda p, w: p + w / 2, s - 5 * k, s - 5 * k + .01, 1)[0]; facing("Column", a, b, terrain(*a) - 9, ring_level(*a), min(terrain(*b), terrain(*a)) - 9, ring_level(*b), o)
    count("ringvia")
    # loop viaduct
    d0, d1 = LOOP.line.project(Point(104.4, -239.5)), LOOP.line.project(Point(500, -170.4)); d0, d1 = d1, d0
    n = round((d1 - d0) / 7); E1, E2 = ([LOOP.at(lerp(d0, d1, i / n), s * (LOOP.w(lerp(d0, d1, i / n)) / 2 + 1.5)) for i in range(n + 1)] for s in (-1, 1)); span(E1, E2, LOOP.ylevel, 1.7, 6, edge=.8, lip=.13)
    for E in (E1, E2): scallops(E, LOOP.ylevel, lambda x, z: (lambda q: (q.x, q.y))(LOOP.line.interpolate(LOOP.line.project(Point(x, z)))), pitch=1.9, r=.75)
    k = round((d1 - d0) / 30)
    for i in range(k):
        d = lerp(d0, d1, (i + .5) / k); c = LOOP.at(d); u = _u(LOOP.at(d - 1), LOOP.at(d + 1)); pier(c, u, LOOP.w(d) + 2.2, LOOP.ylevel(*c) - 1.7)
    count("loopvia")
    # motorway viaduct over the valley: four decks on tall shafts
    XP = [x for x in np.arange(-820, -396, 36.2)]
    for k, q in VIA.items():
        d1 = q.line.project(Point(-826, q.line.interpolate(q.L).y)); n = round(q.L / 9); D = [q.L * i / n for i in range(n + 1)]; more = 1.2; carpet("Asphalt", q.area(), q.ylevel, 0, 9)
        side = {s: [q.at(d, s * (q.w(d) / 2 + more)) for d in D] for s in (-1, 1)}; span(side[-1], side[1], q.ylevel, 2.1, 5, edge=.7, lip=.18)
        for s in (-1, 1):
            e = [q.at(d, s * q.w(d) / 2) for d in D]; g = Polygon(e + side[s][::-1]).buffer(0); carpet("Kerb", g, q.ylevel, .16, 18); bank("Kerb", g, q.ylevel, .16, q.area().buffer(-.05))
            outer = (k, s) in (("A", 1), ("D", -1)) or (k, s) == ("A", 1); mid = [q.at(d, s * (q.w(d) / 2 + .45)) for d in D]; beam(mid, q.ylevel, "RailOld", base=.16, near=False)
        o = 1 if k == "A" else -1 if k == "D" else 0
        if o: E = [q.at(d, o * (q.w(d) / 2 + more - .12)) for d in D]; pickets(E, q.ylevel, .16, 1.2, near=False)
        for x in XP:
            d = q.line.project(Point(x, q.line.interpolate(0).y + 0)); d = min(D, key=lambda e: abs(q.at(e)[0] - x)); d = d + (q.at(d)[0] - x); c = q.at(d); u = _u(q.at(d - 1), q.at(d + 1)); pier(c, u, q.w(d) + 2.2, q.ylevel(*c) - 2.1, "shaft", cap=2)
        solid([q.at(d, q.w(d) / 2 - .9) for d in D], q.ylevel, .22); solid([q.at(d, -q.w(d) / 2 + .9) for d in D], q.ylevel, .22); dashes([q.at(d) for d in D], q.ylevel, 8, 12, .18)
    gr = Polygon([(x, bot("B", x) + 1.2) for x in _xsv] + [(x, top("C", x) - 1.2) for x in _xsv[::-1]]).buffer(0); carpet("Grate", gr, main_level, -.1, 12); _ = [m.poly("Grate", [(x, main_level(x, z) - .16, z) for x, z in ringof(p.exterior)], False) for p in polys(gr)]

    count("mwvia")
    # west bridge over the motorway: green girders on one wall pier
    z0, z1 = ZB["W"]; X0, X1 = -193, -173.8; Zs = [z0, 249, 260.5, 273, z1]; el = lambda x: [(x, z) for z in Zs]; roadway = WB.area().intersection(box(-999, z0, 999, z1)); carpet("Asphalt", roadway, wb_level)
    foot_ = box(X0, z0, X1, z1).difference(WB.area().buffer(.001)); carpet("Pave", foot_, wb_level, .16); bank("Kerb", foot_, wb_level, .16, roadway.buffer(.05)); span(el(X0), el(X1), wb_level, 1.55, 9, "Deck", "Under", "Girder", edge=.42, lip=.16)
    def girder(E, level, y0, y1, away):
        """Steel edge girder with flanges and stiffeners."""
        for a, b in zip(E, E[1:]):
            u = _u(a, b); s = 1 if (a[0] - away[0]) * -u[1] + (a[1] - away[1]) * u[0] > 0 else -1; o = (-u[1] * s, u[0] * s); sh = lambda p, d: (p[0] + o[0] * d, p[1] + o[1] * d); ya, yb = level(*a), level(*b)
            facing("Girder", sh(a, -.1), sh(b, -.1), ya + y0, ya + y1, yb + y0, yb + y1, away)
            for t in (y0, y1 - .1): facing("Girder", sh(a, .1), sh(b, .1), ya + t, ya + t + .1, yb + t, yb + t + .1, away); m.poly("Girder", [(*sh(a, -.1), 0), (*sh(b, -.1), 0), (*sh(b, .1), 0), (*sh(a, .1), 0)] and [(q[0], y + t + (.1 if t == y0 else 0), q[1]) for q, y in ((sh(a, -.1), ya), (sh(b, -.1), yb), (sh(b, .1), yb), (sh(a, .1), ya))], t == y0)
            n = max(1, round(hypot(b[0] - a[0], b[1] - a[1]) / 2.4))
            for i in range(n): f = (i + .5) / n; p = (lerp(a[0], b[0], f), lerp(a[1], b[1], f)); y = lerp(ya, yb, f); q = [(*sh(p, -.1), y + y0), (*sh(p, .08), y + y0), (*sh(p, .08), y + y1), (*sh(p, -.1), y + y1)]; q = [(c[0], c[2], c[1]) for c in q]; m.quad("Girder", *q); m.quad("Girder", *q[::-1])
    mc = (-183.4, 262)
    for x in (X0, X1): girder(el(x), wb_level, -1.6, -.42, mc)
    def abut(x0, x1, z, k, level):
        """Abutment wall under the end of a deck and its sloping wing walls; k = side on which the motorway lies."""
        o = ((x0 + x1) / 2, z - 9 * k); y = lambda x: main_level(x, z) - 1; facing("Column", (x0, z), (x1, z), y(x0), level(x0, z) - .05, y(x1), level(x1, z) - .05, o); facing("Column", (x0 + .8, z + .9 * k), (x1 - .8, z + .9 * k), y(x0), level(x0, z) - 2.0, y(x1), level(x1, z) - 2.0, o); m.poly("Column", [(x0 + .8, level(x0, z) - 2, z + .9 * k), (x1 - .8, level(x1, z) - 2, z + .9 * k), (x1 - .8, level(x1, z) - 2, z), (x0 + .8, level(x0, z) - 2, z)])
        for x in (x0 + .8, x1 - .8): facing("Column", (x, z), (x, z + .9 * k), y(x), level(x, z) - 2, y(x), level(x, z) - 2, o)
        for i in range(1, 9): x = lerp(x0 + .8, x1 - .8, i / 9); facing("Under", (x - .03, z + .93 * k), (x + .03, z + .93 * k), y(x) + 1, level(x, z) - 2.05, y(x) + 1, level(x, z) - 2.05, o)
        for a, b, ya, yb, k_ in ABUT:
            if k_ != k or abs(a[1] - z) > .1 or min(abs(a[0] - x0), abs(a[0] - x1)) > .7: continue
            sd = 1 if b[0] > a[0] else -1; c, d = (a[0], a[1] - .45 * k), (b[0], b[1] - .45 * k); g = y(a[0]); facing("Column", a, b, g, ya, main_level(*b) - .6, yb, (a[0] - 20 * sd * (b[1] - a[1]) / 9 * -k, z - 30 * k)); facing("Column", c, d, min(ya - .8, g + 9), ya, yb - .8, yb, (a[0], z + 30 * k)); m.poly("Column", [(a[0], ya, a[1]), (b[0], yb, b[1]), (d[0], yb, d[1]), (c[0], ya, c[1])]); facing("Column", b, d, main_level(*b) - .6, yb, main_level(*b) - .6, yb, a); facing("Column", a, c, level(*a) - 3, ya, level(*a) - 3, ya, (a[0] + sd * 5, z))
    abut(X0, X1, z0, 1, wb_level); abut(X0, X1, z1, -1, wb_level)
    m.prism("Column", rect(X0 + .3, X1 - .3, 259.5, 261.6), main_level(-183, 260) - .6, WBY(260.5) - 1.7, True); m.prism("Column", rect(X0 - .1, X1 + .1, 259.2, 261.9), WBY(260.5) - 2.5, WBY(260.5) - 1.58, True, True)
    for x, s in ((X0 + .12, 1), (X1 - .12, -1)):
        pickets([(x, z) for z in (z0 - 14, z0)], lambda x, z: wb_level(x, z), .16, 1.15); pickets([(x, z) for z in Zs], wb_level, .16, 1.35, "Olive", .16, 2.2, .022); pickets([(x, z) for z in (z1, z1 + 12)], wb_level, .16, 1.15)
    for x in (-188.35, -178.05): beam([(x + (-.35 if x < -183 else .35), z) for z in (214, z0, 262, z1, 300)], wb_level, "RailOld", base=.16)
    # its approach to the south: three lanes, pavement right at the kerb
    fall("Kerb", AP, lambda x, z: WBY(z), .16, every, None, .6)
    # east bridge: two decks, tall dark fence
    z0, z1 = ZB["E"]; Zs = [z0, 229, 242.5, 256, z1]; mid = lambda q, z, o: (lambda d: q.at(d, o))(min(np.linspace(0, q.L, 700), key=lambda d: abs(q.at(d)[1] - z)))
    eb = EBL; WL = [mid(EB1, z, 1.6 + EB1.w(EB1.line.project(Point(210, z))) / 2) for z in Zs]; ER = [mid(EB2, z, -(1.9 + 2.7)) for z in Zs]
    if WL[1][0] > ER[1][0]: WL = [mid(EB1, z, -(1.6 + 3.5)) for z in Zs]; ER = [mid(EB2, z, 1.9 + 2.7) for z in Zs]
    WL = [(min(a[0], b[0]), z) for a, b, z in zip(WL, [mid(EB1, z, -(1.6 + 3.5)) for z in Zs], Zs)]; ER = [(max(a[0], b[0]), z) for a, b, z in zip(ER, [mid(EB2, z, -(1.9 + 2.7)) for z in Zs], Zs)]
    slab = Polygon(WL + ER[::-1]); rd = unary_union([EB1.area(), EB2.area()]).intersection(slab); head = Polygon([(lerp(EB1.at(EB1.line.project(Point(210, 221)), 3.5)[0], EB2.at(EB2.line.project(Point(219, 221)), -2.7)[0], .5) + 3.1 * cos(a), 222.4 + 3.4 * sin(a)) for a in np.linspace(0, tau, 20)]); mid_g = [p for p in polys(slab.difference(rd)) if abs(p.centroid.x - 215.5) < 3.4 and p.centroid.x < 217.5]; mid_g = unary_union(mid_g); cut_ = mid_g.intersection(box(190, 200, 240, 222.4)).difference(head)      # the median begins with a rounded kerbed nose
    rd = rd.union(cut_.buffer(.01)); carpet("Asphalt", rd, eb); rest = slab.difference(rd); carpet("Dark", box(slab.bounds[0], z0 - .15, slab.bounds[2], z0 + .15).intersection(rd.buffer(.2)), eb, .03); carpet("Dark", box(slab.bounds[0], z1 - .15, slab.bounds[2], z1 + .15).intersection(rd.buffer(.2)), eb, .03); carpet("Pave", rest, eb, .16); bank("Kerb", rest, eb, .16, rd.buffer(.05)); span(WL, ER, eb, 1.6, 9, "Deck", "Under", "Girder", edge=.42, lip=.16)
    for E in (WL, ER): girder(E, eb, -1.65, -.42, (214, 242))
    abut(WL[0][0], ER[0][0], z0, 1, eb); abut(WL[-1][0], ER[-1][0], z1, -1, eb); m.prism("Column", [(WL[2][0] + .3, 241.8), (ER[2][0] - .3, 241.8), (ER[2][0] - .3, 243.3), (WL[2][0] + .3, 243.3)], main_level(214, 242) - .6, eb(214, 242.5) - 1.75, True); m.prism("Column", [(WL[2][0] - .1, 241.4), (ER[2][0] + .1, 241.4), (ER[2][0] + .1, 243.7), (WL[2][0] - .1, 243.7)], eb(214, 242.5) - 2.6, eb(214, 242.5) - 1.62, True, True)
    for E, s in ((WL, 1), (ER, -1)): pickets([(x + .12 * s, z) for x, z in E], eb, .16, 3.4, "Dark", .3, 2.9, .02)
    for q, o in ((EB1, -.5), (EB1, .5), (EB2, .5), (EB2, -.5)):
        P = [q.at(d, (q.w(d) + 1) * o) for d in np.linspace(0, q.L, 120)]; inner = mid_g.buffer(.4).contains(Point(q.at(q.line.project(Point(q.line.interpolate(q.L * .6).x, 245)), (q.w(80) + 1) * o))); P = [p for p in P if (224 if inner else z0 - .2) < p[1] < (z1 - 1 if inner else z1 + .2)]; beam(P, eb, "RailOld", base=.16)

    count("bridges")
    # ==== guard rails and railings on the ground
    off = ASPH.buffer(.3)
    for k, f, o, e in (("A", 0, -.75, 1), ("A", 1, .38, 0), ("B", 0, -.38, 0), ("B", 1, .55, 0), ("C", 0, -.55, 0), ("C", 1, .38, 0), ("D", 0, -.38, 0), ("D", 1, .75, 1)):
        for q in clear(mline(k, f, step=8, off=o), off if e else top_.area.buffer(.12).union(box(-9999, 0, XW + 1, 400)), 8):
            for c in ([q] if len(q) < 3 else [q]): beam(c, main_level, "RailOld", base=.08 if e else -.05, near=True)
    for k, q in SLIP.items():
        for s in (-1, 1):
            keep_ = off.union(box(-196, 236, -172, 290))
            if k == "west": keep_ = keep_.union(LOWSIDE.buffer(.7))      # there the rail stands on the wall
            if k == "loop": keep_ = keep_.union(UPSIDE.buffer(.2))
            for l in clear(q.side(s, 6, extra=.6), keep_, 6): beam(l, top_.level, "RailOld", base=.13, near=k != "o2" and isnear(l[len(l) // 2]))
    for s in (-1, 1):
        for l in clear(CORNER.side(s, 5, extra=.55), off): beam(l, top_.level if l[0][0] > -550 else CORNER.ylevel, "Steel", base=.14, near=2)
        for l in clear(CORNER.side(s, 5, extra=1.35), off.union(BRICK.buffer(.3)).union(_out).union(SAND.buffer(.1))): pickets(l, top_.level if l[0][0] > -550 else CORNER.ylevel, .14)
        for l in clear(LOOP.side(s, 7, extra=.5), off): beam(l, top_.level, "Steel", base=.13, near=False)
        for l in clear(LOOP.side(s, 7, extra=1.38), off): pickets(l, top_.level, .13, near=False)
        for l in clear(PALE.side(s, 8, extra=.55), unary_union([off, low_.area.buffer(.2), LOOP.area(1.6), YARDL.buffer(9)])): beam(l, PALE.ylevel, "Steel", base=.14, near=False)
        for q in (DIAGN, DIAGS):
            for l in clear([p for p in q.side(s, 8, extra=.7)], off.union(box(-560, 214, -480, 290)), 12): beam(l, far_.level, "Steel", base=.14, near=False)
        for l in clear(EB1.side(s, 5, extra=.6), off.union(box(150, 216.3, 260, 400))) + clear(EB2.side(s, 5, extra=.6), off.union(box(150, 216.3, 260, 400))): beam(l, top_.level, "RailOld", base=.13)
    for k, (_, O) in TAPER.items():
        l = shift(O, .7) if Point(shift(O, .7)[3]).distance(RINGWAY if k in ("west2", "turn", "mid2", "east2", "eb1", "loop") else MOTORWAY) > Point(O[3]).distance(RINGWAY if k in ("west2", "turn", "mid2", "east2", "eb1", "loop") else MOTORWAY) else shift(O, -.7)
        if k != "west2":
            for l_ in clear(l, off, 4): beam(l_, top_.level, "Steel" if k == "loop" else "RailOld", base=.13, near=True)
    outer = lambda a, b, d: clear(ringline(lambda p, w: p + w + d, *along(a, b), 6), off, 5)
    for l in outer((-128, -162), (418, 24), .45) + outer((-506.1, 138), (-503, -60), .45): beam(l, top_.level, "Steel", base=.15, near=2)
    for l in outer((-128, -162), (497, -110), 2.35) + outer((-506.1, 138), (-503, -60), 2.35): pickets(l, top_.level, .15, near=True, pitch=.26, w=.02)
    for l in outer((497, -110), (418, 24), 2.35): pickets(l, top_.level, .15, near=True, pitch=.3, w=.022)

    count("rails")
    # ==== markings
    R = lambda f: lambda p, w: p + w * f; RL = lambda f, a, b, o=0.0: ringline(lambda p, w: p + w * f + o, *along(a, b), 4)
    inring = RINGLOW.buffer(-.15); noX = unary_union([Polygon(ringline(lambda p, w: p, s - h, s + h, 1) + ringline(kerbout, s - h, s + h, 1)[::-1]) for s, h in ((station(-334, 160), 4.2), (station(-188, 160), 3), (station(200, 152), 4), (station(-238, -162), 3), (station(-146, -162), 3))]); inside = inring.difference(noX.buffer(0)); wide_ = RINGWAY.buffer(-.15).difference(noX.buffer(0))
    a4 = ((-235, 160), (-334, 160))
    solid(RL(0, (-506.1, 60), (-505, -39), .45), ring_level, area_=wide_)
    corners = [((-506.1, 60), (-500, -68)), ((-500, -68), (-407, -160)), ((-407, -160), (-225, -161)), ((-225, -161), (130, -161)), ((130, -161), (440, -154)), ((440, -154), (300, 124)), ((300, 124), (228, 146)), ((228, 146), (124, 159.6)), ((124, 159.6), (62, 160.2)), ((62, 160.2), (-46, 160.7)), ((-46, 160.7), (-236, 160.7)), ((-236, 160.7), (-345, 160.7)), ((-345, 160.7), (-506.1, 60))]
    lanes = [4, 3, 0, 4, 3, 2, 3, 4, 4, 5, 4, 3, 2]
    def innerline(a, b):                                             # solid line on the campus side, open at the gates
        for l in lines(LineString(RL(0, a, b, .4)).intersection(wide_).difference(APRON.buffer(1.2)), 2): stripe([c[:2] for c in l.simplify(.03).segmentize(8).coords], top_.level, .16)
    for (a, b), n in zip(corners, lanes):
        innerline(a, b)
        if n == 0:
            lo = (LOW - .8) / 2
            for s_, area_ in ((lambda p, w: p + LOW / 2, inside), (lambda p, w: p + LOW + WALLW + (w - LOW - WALLW) * .42, UPPER.buffer(-.1).difference(noX.buffer(0)))): dashes(ringline(s_, *along(a, b), 4), top_.level, 3, 3, .15, area_)
            solid(ringline(lambda p, w: p + LOW - .62, *along(a, b), 4), top_.level, area_=inside); solid(ringline(lambda p, w: p + LOW + WALLW + .45, *along(a, b), 4), top_.level, area_=UPPER.buffer(-.1).difference(noX.buffer(0))); solid(RL(1, a, b, -.4), top_.level, area_=UPPER.buffer(-.1).difference(noX.buffer(0))); continue
        for i in range(1, n):
            if n == 4 and a[0] < -480 and i == 2:                    # west side: two ways, double line
                for o in (-.13, .13): solid(RL(.5, a, b, o), top_.level, .12, wide_)
            else: dashes(ringline(lambda p, w, f=i / n: p + .4 + (w - .8) * f, *along(a, b), 4), top_.level, 1.5 if n == 5 and i == 4 else 3, 1.5 if n == 5 and i == 4 else 3, .15, wide_)
        for l in lines(LineString(RL(1, a, b, -.4)).intersection(wide_).difference(top_.area.difference(RINGWAY).buffer(.9)), 2): stripe([c[:2] for c in l.simplify(.03).segmentize(8).coords], top_.level, .16)
    for x, z, h in ((-334, 160, 4.6), (200, 152, 3.6), (-188, 160, 3.4)): zebra(station(x, z), h, top_.level)
    zebra(station(-238, -162), 2.5, top_.level, 0, LOW / 14.5); zebra(station(-238, -162), 2.5, top_.level, (LOW + WALLW) / 14.5, 1); zebra(station(-146, -162), 2.6, top_.level)
    for x, z in ((-329.6, 160), (-183.4, 160), (196, 153), (-233.5, -162)):
        w = pw(station(x, z)); s = station(x, z); solid(ringline(lambda p, q: 0, s, s + .01, 1) and [ringline(lambda p, q, t=t: p + q * t, s, s + .01, 1)[0] for t in ((.03, .97) if z > 0 else (.03, .4))], top_.level, .4)
    for s0_, s1_ in CROSS:                                           # white crossings along the pavement at the gates
        n = max(3, round((s1_ - s0_) / 1.1))
        for i in range(n):
            s = lerp(s0_, s1_, (i + .5) / n); w = pw(s)[0]; t1 = min(w - .35, 2.9); q = [ringline(lambda p, _, t=t: p - t, s + e, s + e + .01, 1)[0] for t, e in ((.25, -.27), (.25, .27), (t1, .27), (t1, -.27))]; patch("Line", Polygon(q), apron_level)
    # motorway: edge lines, 8 m dashes every 20 m
    for k in "ABCD":
        for f, o in ((0, 1.0), (1, -1.0)):
            line_ = mline(k, f, x1=402 if (k, f) in (("A", 1), ("B", 0)) else XE, step=9, off=o); keep_ = MOTORWAY.buffer(-.5).difference(unary_union([SLIP[q].area(-.4) for q in SLIP])) if (k, f) in (("A", 0), ("D", 1)) else MOTORWAY.buffer(-.4); solid(line_, main_level, .24, keep_)
        for x0, x1, n in dict(A=((XW, 380, 2),), B=((XW, 390, 2), (390, XE, 4)), C=((XW, XE, 2),), D=((XW, 215, 2), (215, 330, 3), (330, 500, 4), (500, XE, 2)))[k]:
            K0 = "A" if k == "B" and n == 4 else k
            for i in range(1, n): dashes([(x, lerp(top(K0, x) + 1, bot(k, x) - 1, i / n)) for x in np.linspace(x0, x1, max(2, round((x1 - x0) / 9)))], main_level, 8, 12, .2)
    for k, f, sg, x0, x1 in (("C", 1, -1, -266, -196), ("B", 0, 1, -222, -196), ("C", 0, 1, 470, 512)):      # hatched margins where a lane ends
        n = round((x1 - x0) / 2.7); wd = lambda x: 2.1 * min(1, (x - x0) / 22) if k != "B" else 2.1 * min(1, (x1 + 2 - x) / 9 + .3)
        for i in range(1, n):
            x = lerp(x0, x1, i / n); P_ = [mline(k, f, x + dx, x + dx + .1, off=sg * o)[0] for dx, o in ((0, .35), (.7, .35), (.7 + wd(x), .35 + wd(x)), (wd(x), .35 + wd(x)))]; patch("Line", Polygon(P_).buffer(0), main_level, .04)
        solid([mline(k, f, x, x + .1, off=sg * (.5 + wd(x)))[0] for x in np.linspace(x0, x1, 12)], main_level, .2)
    for k, q in SLIP.items():
        for s in (-1, 1): solid(q.side(s, 6, extra=-.55), top_.level, .18, _g[k].buffer(-.2).difference(unary_union([RINGWAY, MOTORWAY] + [_g[j].buffer(-.3) for j in _g if j != k] + [WB.area()]).buffer(.4)))
    for q in (CORNER,):
        for s in (-1, 1): solid(q.side(s, 6, extra=-.35), lambda x, z: top_.level(x, z) if x > -553 else CORNER.ylevel(x, z), .15, CORNERA.difference(RINGWAY.buffer(.3)))
    for s in (-1, 1): solid(LOOP.side(s, 8, extra=-.5), top_.level, .16, LOOP.area().difference(RINGWAY.buffer(.3)))
    for f in (-.34, .34): dashes(LOOP.side(f, 8), top_.level, 3, 6, .15, LOOP.area().difference(RINGWAY.buffer(3)))
    for f in (-1, 1): solid(WB.side(f, 9, extra=-.4), wb_level, .16)
    dashes(WB.side(0, 9), wb_level, 3, 4.5, .16)
    for f in (-1, 1): solid(WBS.side(f, 5, extra=-.4), wb_level, .16)
    for f in (-.34, .34): dashes(WBS.side(f, 5, 4), wb_level, 3, 4.5, .16)
    q = SLIP["loop"]; d = q.line.project(Point(-190.6, 203.4)); w_ = q.w(d); n = 9      # raised yellow crossing of the loop lane
    for i in range(n):
        o = lerp(-w_ / 2 + .45, w_ / 2 - .45, (i + .5) / n); b_ = (w_ - .9) / n * .27; patch("Yellow", Polygon([q.at(d - 1.5, o - b_), q.at(d - 1.5, o + b_), q.at(d + 1.5, o + b_), q.at(d + 1.5, o - b_)]), top_.level)
        for k in (-1, 1): patch("Line", Polygon([q.at(d + k * 1.85, o - b_), q.at(d + k * 1.85, o + b_), q.at(d + k * 2.3, o + b_), q.at(d + k * 2.3, o - b_)]), top_.level)
    patch("Line", Polygon([q.at(d - 3.6, -w_ / 2 + .4), q.at(d - 3.6, w_ / 2 - .4), q.at(d - 3.2, w_ / 2 - .4), q.at(d - 3.2, -w_ / 2 + .4)]), top_.level)
    q = BLV; k0, k1 = q.line.project(Point(118, -277)), q.line.project(Point(286, -208.8)); side_ = 1 if q.at(k0 + 50, 5)[1] > q.at(k0 + 50, -5)[1] else -1      # boulevard: four lanes toward the campus, parking strip on the far side
    for t in (3.7, 6.9, 10.1): dashes([q.at(d, side_ * (q.w(d) / 2 - t)) for d in np.arange(k0 - (22 if t < 8 else 0), k1 + (30 if t < 8 else 0), 7)], far_.level, 3, 4.5, .16, far_.area.buffer(-.6))
    solid([q.at(d, side_ * (q.w(d) / 2 - 13.4)) for d in np.arange(k0 + 8, k1 - 14, 7)], far_.level, .16)
    dashes(q.side(0, 8, k1 + 24), far_.level, 3, 4.5, .16)
    for s in (-1, 1): solid(q.side(s, 8, extra=-.5), far_.level, .16, far_.area.difference(unary_union([k.area(1) for k in (YARD, YARDC)])))
    solid(SIDE.side(1, 6, 8, extra=-.35), far_.level, .12); solid(SIDE.side(-1, 6, 8, extra=-.35), far_.level, .12)
    for q in (EB1, EB2):
        if q is EB1: solid(shift([(190, 179.6), (196.2, 182.4), (204.3, 189.5), (209.4, 195.8), (215.4, 202.2)], .5), top_.level, .15)
        for s in (-1, 1): solid(q.side(s, 8, extra=-.5), lambda x, z: (eb(x, z) if z < ZB["E"][1] else far_.level(x, z)) if z > ZB["E"][0] else top_.level(x, z), .15, q.area().difference(RINGWAY.buffer(.4)).difference(EAPRON).difference(far_.area.intersection(box(0, 292, 999, 999))))
    pn = top_.area.difference(TAPER["loop"][0] if "loop" in TAPER else Polygon())
    for tip, a, b, lv in (((-362, 171.6), (-384, 170.7), (-384, 172.5), top_.level), ((-222, 238), (-241, 238), (-240, 235), main_level), ((404, 193.6), (378, 196.4), (378, 199.6), main_level), ((478, 199), (512, 187.4), (512, 191.8), main_level)):
        if tip[0] in (-362, 404, 478): gore(tip, a, b, lv, area_=pn)
    for g, _ in NOSES:                                               # paved noses: chevrons inside, outline along the edge of the main road
        for p in polys(g):
            road = RINGWAY if p.distance(RINGWAY) < .3 and p.distance(MOTORWAY) > 5 else MOTORWAY; P_ = np.array(ringof(p.exterior)); wd_ = p.buffer(1.1).buffer(-1.75)      # wide part lies toward the kerb
            if wd_.is_empty: continue
            c = np.array(wd_.centroid.coords[0]); tip = P_[np.argmax(np.hypot(*(P_ - c).T))]; u = _u(tip, c); w_ = 6; n = (-u[1], u[0]); a = (tip[0] + u[0] * 40 + n[0] * w_, tip[1] + u[1] * 40 + n[1] * w_); b = (tip[0] + u[0] * 40 - n[0] * w_, tip[1] + u[1] * 40 - n[1] * w_)
            gore(tuple(tip - np.array(u) * 3), a, b, top_.level, area_=p.buffer(.35).intersection(pn), pitch=3, w=.75, line=False, ang=.55)
            edge = _rS if road is RINGWAY else (_mA if p.distance(_mA) < .5 else _mD)
            for l in lines(edge.intersection(p.buffer(.3)), 2): stripe([q[:2] for q in l.segmentize(6).coords], top_.level, .2)
    # arrows before the junctions
    def arrow(x, z, f, back=False, key="Line"):
        s = station(x, z); P = lambda a, b: ringline(lambda p, w: p + w * f + b, s + a * (-1 if back else 1), s + a * (-1 if back else 1) + .01, 1)[0]; patch(key, Polygon([P(0, -.09), P(0, .09), P(2.6, .09), P(2.6, -.09)]), top_.level); patch(key, Polygon([P(2.6, -.34), P(2.6, .34), P(4, 0)]), top_.level)
    for x, z, f in ((-110, 160.7, .125), (-110, 160.7, .375), (-110, 160.7, .625), (-215, 160.7, .5), (-290, 160.7, .5), (-290, 160.7, .83), (30, 160.6, .3), (30, 160.6, .1), (110, 159.8, .4), (110, 159.8, .15), (150, 158, .4), (0, -163.2, .15), (0, -163.2, .4), (-190, -162, .15), (-190, -162, .4), (90, -164, .4)): arrow(x, z, f, back=True)
    # beyond: centre and edge lines
    for q in FAR + [WBS, DIAGN, DIAGS]:
        if not q.lanes or q.line.distance(Point(0, 0)) > 640: continue
        other = [k for k in FAR + [DIAGN, DIAGS] if k is not q and k.line.distance(q.line) < 9 and abs(k.y(k.L / 2) - q.y(q.L / 2)) < 7]; keep_ = q.area(.1).difference(unary_union([k.area(1.2) for k in other] + [top_.area.buffer(.5)])).intersection(box(-800, -640, 800, 640)); lv = q.ylevel if q.layer else far_.level
        on, gap = (8, 12) if q.kind in FAST else (3, 4.5)
        mg = getattr(q, "margin", 0)
        if mg: keep_ = far_.area.buffer(.05).intersection(box(XE, 0, 740, 400))
        for i in range(1, q.lanes): dashes(q.side(2 * i / q.lanes - 1, 7) if not mg else [q.at(d, (2 * i / q.lanes - 1) * (q.w(d) / 2 - mg)) for d in np.arange(0, q.L, 7)], lv, on, gap, .2 if mg else .16, keep_)
        for s in (-1, 1): solid(q.side(s, 9, extra=-(mg or .5)), lv, .24 if mg else .15, keep_)
    count("markings")
    # other mapped bridges
    for q in FAR:
        if q.layer: carpet("Asphalt", q.area(.4), q.ylevel, 0, 9); n = max(1, round(q.L / 9)); D = [q.L * i / n for i in range(n + 1)]; h = q.wide / 2 + .9; span([q.at(d, -h) for d in D], [q.at(d, h) for d in D], q.ylevel, 1.4, 4, edge=1, lip=.5)
    m.colliders += [dict(mesh=k) for k in ("Asphalt", "Pave", "Kerb", "Grass", "Earth", "Sand", "Brick")]
    count("rest")
    m.export(); return m


def write_capped(path):
    """Copy of terrain.json lowered to what the roads (and GroundNE) allow. Give it to IFC_TERRAIN to try it out; terrain.json itself stays as it is."""
    try: from GroundNE import terrain_cap as other
    except ImportError: other = lambda x, z: float("inf")
    n = 0; h = np.array(T["h"])
    for j in range(T["nz"]):
        for i in range(T["nx"]):
            x, z = T["x0"] + i * T["grid"], T["z0"] + j * T["grid"]
            if abs(x) < 700 and abs(z) < 520:
                c = min(terrain_cap(x, z), other(x, z))
                if c < h[j, i]: h[j, i] = c; n += 1
    json.dump({**T, "h": h.round(2).tolist()}, open(path, "w")); print("lowered", n, "grid points ->", path)


if __name__ == "__main__": write_capped(sys.argv[2]) if sys.argv[1:2] == ["--cap"] else build()
