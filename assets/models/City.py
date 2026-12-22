"""The city round the campus: every mapped building with storeys, windows, balconies and the right kind of roof.
Footprints (c) OpenStreetMap contributors, ODbL 1.0; ordinary houses: Microsoft Global ML Building Footprints, ODbL 1.0. Trees: Meta / WRI
Global Canopy Height Maps, CC BY 4.0. Heights and looks: Street View survey (context-buildings.json) or, for
ordinary houses, typical for their size. Landmarks are modelled in CityLandmarks.py and skipped here."""
import random
from kit import *
from shapely.geometry import Polygon, Point
import scipy.ndimage as ndi

T = json.load(open(os.path.expanduser("~/.cache/ifm-dem/terrain.json"))); H = np.array(T["h"])
terrain = lambda x, z: float(ndi.map_coordinates(H, [[(z - T["z0"]) / T["grid"]], [(x - T["x0"]) / T["grid"]]], order=1, mode="nearest")[0])
SURVEY = json.load(open(os.path.expanduser("~/Pictures/ifc-reference/gmaps-2026-12-22/notes/context-buildings.json")))["buildings"]
LANDMARK = ("Varyap", "Uphill Court tower", "Mimar Sinan", "Finans twin", "Sail block", "Curved glass", "School (IFM", "FSM hospital", "Finanskent mosque", "Trafik", "Alize", "Sinpas tall", "Metropol", "Ulker", "Nidakule", "Bulvar")
WALLS = [("WallCream", (222, 208, 182)), ("WallSand", (206, 186, 156)), ("WallTan", (190, 166, 140)), ("WallPink", (206, 172, 152)), ("WallGrey", (188, 186, 180)), ("WallWhite", (226, 222, 212))]


def poly_of(b):
    if b.get("poly"): return ccw([tuple(p) for p in (b["poly"][:-1] if b["poly"][0] == b["poly"][-1] else b["poly"])])
    return obb(b["x"], b["z"], b["w"], b["d"], b.get("yaw_deg") or 0)


def facades(m, ring, wall, y0, y1, storey, g, far, bay=3.4, strip=None):
    """Punched windows; every few bays a balcony stack. Far away: window bands only."""
    n = max(1, round((y1 - y0) / storey)); h = (y1 - y0) / n
    m.wall(wall, ring, y0, y1)
    for e in edges(ring, 2.4):
        k = max(1, round(e.L / bay)); p = e.L / k; bal = [i for i in range(k) if k > 2 and (i * 7 + int(abs(e.p[0]))) % 4 == 1]
        if strip and k > 2: m.rib(strip, e, p * (k // 2) + p * .1, p * (k // 2) + p * .9, y0, y1, 0, .12, "flr")
        for s in range(n):
            a = y0 + s * h
            if far:
                m.panel("Window", e, p * .22, e.L - p * .22, a + h * .36, a + h * .78, .07); continue
            for i in range(k):
                t = i * p
                if i in bal and s:
                    m.panel("Window", e, t + p * .12, t + p * .88, a + h * .1, a + h * .84, .06); m.rib("Balcony", e, t + p * .05, t + p * .95, a - .1, a + .95, 0, 1.15, "flrtb")
                else: m.panel("Window", e, t + p * .24, t + p * .76, a + h * .32, a + h * .8, .06)


def hip(m, key, ring, y, rise, over=.7):
    """Hipped tile roof over a four-sided plan."""
    r = offset(ring, over); a, b, c, d = r
    if hypot(b[0] - a[0], b[1] - a[1]) < hypot(c[0] - b[0], c[1] - b[1]): a, b, c, d = b, c, d, a
    L, W = hypot(b[0] - a[0], b[1] - a[1]), hypot(c[0] - b[0], c[1] - b[1]); f = min(.5, W / 2 / L)
    mid = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    s, e = mid(a, d, .5), mid(b, c, .5); p, q = mid(s, e, f), mid(s, e, 1 - f); Y = y + rise; V = lambda p, y: (p[0], y, p[1]); o = np.array([(s[0] + e[0]) / 2, y - 9, (s[1] + e[1]) / 2])
    for P in ([V(a, y), V(b, y), V(q, Y), V(p, Y)], [V(c, y), V(d, y), V(p, Y), V(q, Y)]): m.quad(key, *P); m._fix(key, 2, o)
    for P in ([V(b, y), V(c, y), V(q, Y)], [V(d, y), V(a, y), V(p, Y)]): m.tri(key, *P); m._fix(key, 1, o)
    m.flat("Balcony", r, y, False)


def flat_roof(m, ring, y, g, wall):
    m.wall(wall, ring, y, y + .9); m.wall(wall, offset(ring, -.35), y, y + .9, inward=True); m.flat("RoofGrey", ring, y); inner = offset(ring, -.35)
    m.flat(wall, ring, y + .9, True, [inner[::-1]])
    c = Polygon(ring).centroid; e = max(edges(ring), key=lambda q: q.L); a = degrees(atan2(e.u[1], e.u[0]))
    if Polygon(ring).area > 150: m.prism("Plant", obb(c.x, c.y, 6.5, 4.5, a), y, y + 3)


def kentplus(m, b, g):
    """The tiled slabs across the motorway (motorway-14, roofs from satellite-15): ends and corners stepped back twice, a dark slot either side of the
    set-back middle of each long face, slightly darker spandrels under the wide windows, a glazed balcony stack, two stepped lift houses on a cream roof.
    The photos show nearly one colour: spandrels and roof edge are only a shade darker than the stone. Longer blocks get more window columns."""
    y0 = min(terrain(x, z) for x, z in poly_of(b)) - 1; foot = max(terrain(x, z) for x, z in poly_of(b)); y1 = b["top_y"]; h = 3.1; n = int((y1 - foot - .6) / h)
    long, wide, yaw = (b["w"], b["d"], b["yaw_deg"]) if b["w"] >= b["d"] else (b["d"], b["w"], b["yaw_deg"] + 90); A, B = long / 2, wide / 2; c, s = cos(radians(yaw)), sin(radians(yaw))
    P = lambda u, v: (b["x"] + u * c - v * s, b["z"] + u * s + v * c); e1, e2 = B * .56, B * .79; w0, w1 = A * .36, A * .36 - 1.3; mid = B - .8; orange = hypot(b["x"] + 117.9, b["z"] - 542.1) < 2
    quarter = [(A, e1), (A - 1.1, e1), (A - 1.1, e2), (A - 2.3, e2), (A - 2.3, B), (w0, B), (w0, B - 2.2), (w1, B - 2.2), (w1, mid)]      # from the middle of an end round to the middle of a long face
    plan = quarter + [(-u, v) for u, v in quarter[::-1]] + [(-u, -v) for u, v in quarter] + [(u, -v) for u, v in quarter[::-1]]; ring = ccw([P(*q) for q in plan])
    for (p, q), (r, t) in zip(zip(plan, plan[1:] + plan[:1]), zip([P(*k) for k in plan], [P(*k) for k in plan[1:] + plan[:1]])):
        slot = p[0] * q[0] > 0 and all(w1 - .01 <= abs(k[0]) <= w0 + .01 for k in (p, q)); r, t = (r, t) if area([P(*k) for k in plan]) > 0 else (t, r); top = y1 - 2 * h if orange and not slot else y1
        m.wall("Recess" if slot else "TanStone", [r, t], y0, top, False)
        if top < y1: m.wall("KentOrange", [r, t], top, y1, False)

    def face(p, q, columns, stack=None):
        """One facade between two plan corners; columns = [(place from p, width, brown strip)], stack = place of the balconies."""
        e = Edge(P(*p), P(*q)); m_ = P((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); turned = (m_[0] - b["x"]) * e.n[0] + (m_[1] - b["z"]) * e.n[1] < 0; e = e.flip() if turned else e; at = lambda t: e.L - t if turned else t; low = y1 - n * h
        for k in range(1, n): m.panel("TanLine", e, 0, e.L, y1 - k * h - .09, y1 - k * h + .09, .06)
        for t, w, brown in columns:
            t = at(t)
            for k in range(n):
                y = y1 - (k + 1) * h + 1
                if brown: m.panel("KentBrown", e, t - w / 2, t + w / 2, y - .78, y - .1, .12)
                m.panel("Frame", e, t - w / 2 - .06, t + w / 2 + .06, y - .1, y + 1.55, .18); lights = 2 if w > 1.5 else 1; p_ = w / lights
                for i in range(lights): m.panel("Window", e, t - w / 2 + i * p_ + .08, t - w / 2 + (i + 1) * p_ - .08, y + .04, y + 1.42, .24)
        if stack is not None:
            t = at(stack); m.panel("Window", e, t - 1.25, t + 1.25, low + .2, y1 - .5, .12)
            for k in range(n): y = y1 - (k + 1) * h; m.rib("Balcony", e, t - 1.4, t + 1.4, y - .1, y + .95, 0, 1.0, "flrtb")
    wing = A - 2.3 - w0; end = [(.95, 1.05, False), (e1 - 1.65, 2.3, True)] + [((e1 - 1.85) / 2 + .1, 1.05, False)] * (e1 > 6.6); inner_ = [(w1 - 2.75, 1.9, True)] + [(w1 - 5.05, 1.1, False)] * (w1 > 6)
    outer = [(1.25, 1.1, False), (2.95, 1.1, False), (wing - 1.9, 2.2, True)]; more = int((wing - 7.5) / 3.2 + .1); outer += [(2.95 + (wing - 4.85) * (i + 1) / (more + 1), 2.2, True) for i in range(more)]
    for i in (-1, 1):
        face((i * A, -e1), (i * A, e1), end + [(2 * e1 - t, w, q) for t, w, q in end])
        face((-w1, i * mid), (w1, i * mid), inner_ + [(2 * w1 - t, w, q) for t, w, q in inner_], w1)
        for j in (-1, 1): face((j * w0, i * B), (j * (A - 2.3), i * B), outer)
    # roof: beige coping, cream deck, stepped lift houses
    inner = offset(ring, -.35); edge = offset(ring, .14); m.wall("TanStone", ring, y1, y1 + .5); m.wall("KentEdge", edge, y1 + .45, y1 + .9); m.wall("WallCream", inner, y1, y1 + .9, inward=True); m.flat("KentEdge", edge, y1 + .9, True, [inner[::-1]]); m.flat("WallCream", ring, y1)
    for i in (-1, 1) if long > 36 or long > 30.5 and b["w"] > b["d"] else (0,):
        o = i * A * .42; r, q = 4.1, B * .5; body = ccw([P(o + u, v) for u, v in ((-r, -q + 1.3), (-r + 1.4, -q + 1.3), (-r + 1.4, -q), (r - 1.4, -q), (r - 1.4, -q + 1.3), (r, -q + 1.3), (r, q - 1.3), (r - 1.4, q - 1.3), (r - 1.4, q), (-r + 1.4, q), (-r + 1.4, q - 1.3), (-r, q - 1.3))])
        m.wall("TanStone", body, y1, y1 + 3.1); m.wall("KentEdge", offset(body, .12), y1 + 2.8, y1 + 3.15); m.flat("RoofGrey", offset(body, .12), y1 + 3.15)


WIDE = os.path.expanduser("~/.cache/ifm-dem/wide/")          # houses.json, trees.json from tools/campus/landcover.py
SHEDS = Polygon([(-420, 300), (-180, 300), (-180, 470), (-420, 470)])        # low sheds and showrooms in front of Varyap (motorway-14)
CAMPUS = Polygon([(-545, -340), (600, -340), (600, 300), (-545, 300)])       # checked against Street View and modelled by hand


def landmarks():
    """Ground covered by CityLandmarks.py, read back from its export, as a 4 m raster."""
    import struct
    A = np.zeros((500, 600), bool)
    for n in ("LandmarksNear", "LandmarksFar"):
        b = open(OUT + "/" + n + ".glb", "rb").read(); k = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + k]); B = b[28 + k:]
        for o in j["nodes"]:
            q = j["meshes"][o["mesh"]]["primitives"][0]; a = j["accessors"][q["attributes"]["POSITION"]]; v = j["bufferViews"][a["bufferView"]]
            P = np.frombuffer(B, np.float32, a["count"] * 3, v["byteOffset"]).reshape(-1, 3) + np.array(o.get("translation", [0, 0, 0])); i = ((P[:, [2, 0]] + [1000, 1200]) / 4).astype(int)
            ok = (i[:, 0] >= 0) & (i[:, 0] < 500) & (i[:, 1] >= 0) & (i[:, 1] < 600); A[i[ok, 0], i[ok, 1]] = True
    A = ndi.binary_dilation(A, iterations=2); return lambda x, z: bool(A[int((z + 1000) / 4), int((x + 1200) / 4)])


def houses(m, done, roads, tree, taken_by_landmark):
    """Ordinary houses on their mapped outlines; storeys are typical for the size and the district."""
    from shapely.strtree import STRtree
    ctx = [Polygon(obb(*c[:5])).buffer(1.5) for c in T["context"]] + list(done); near = STRtree(ctx); n = 0
    for i, b in enumerate(json.load(open(WIDE + "houses.json"))):
        q = Polygon(b["ring"]).buffer(0)
        if q.geom_type != "Polygon" or q.area < 28: continue
        c = q.centroid; g = random.Random(i * 13 + 5)
        if CAMPUS.contains(c) or taken_by_landmark(c.x, c.y): continue
        if any(ctx[k].intersection(q).area > .12 * q.area for k in near.query(q)): continue
        if any(roads[k].intersection(q).area > .2 * q.area for k in tree.query(q)): continue
        rect = q.minimum_rotated_rectangle; box4 = q.area > .74 * rect.area; R = ccw(list((rect if box4 else q.simplify(1.2)).exterior.coords)[:-1])
        if len(R) < 3: continue
        A = q.area; G = [terrain(*p) for p in R]; hi, lo = max(G), min(G)
        st = 1 if A < 60 else g.choice((2, 3, 3, 4)) if A < 130 else g.choice((4, 4, 5, 5, 6)) if A < 520 else g.choice((5, 6, 8)) if A < 1100 else 2
        if c.x > 60 and c.y < -330 and 250 < A < 1100: st = g.choice((8, 10, 12))
        if c.x > -200 and c.y > 330 and 250 < A < 1100: st = g.choice((9, 11, 13))
        y1 = hi + st * 3.05; bright = sum(b["rgb"]) / 3; wall = g.choice(WALLS)[0]; n += 1
        facades(m, R, wall, hi, y1, 3.05 if A < 1100 else 4.5, g, True); m.wall(wall, R, lo - 1, hi)
        if len(R) == 4 and (b["roof"] == "tile" or A < 420 and bright < 150) and A < 900:
            w = min(hypot(R[1][0] - R[0][0], R[1][1] - R[0][1]), hypot(R[2][0] - R[1][0], R[2][1] - R[1][1])); hip(m, g.choice(("Tile", "Tile", "TileDark")), R, y1, w * .2 + .4, .5)
        else: m.wall(wall, R, y1, y1 + .8); m.flat("RoofGrey", R, y1 + .8)
    print(n, "houses on mapped outlines")


def trees(roads, tree, taken_by_landmark):
    """Tree crowns of the wider surroundings: one rounded clump per mapped crown, no trunk (they are seen from 300 m and more)."""
    from shapely.strtree import STRtree
    m = Model("CityTrees"); K = ("TreeA", "TreeB", "TreeC"); n = 0
    for k, c in zip(K, ((62, 84, 44), (74, 94, 50), (54, 74, 42))): m.mat(k, "LeafyGrass", c, smooth=80, shadow=False)
    built = [Polygon(obb(*c[:5])).buffer(1) for c in T["context"]] + [Polygon(poly_of(b)).buffer(1) for b in SURVEY] + [Polygon(h["ring"]).buffer(.5) for h in json.load(open(WIDE + "houses.json"))]; near = STRtree(built)
    for i, (x, z, h) in enumerate(json.load(open(WIDE + "trees.json"))):
        o = Point(x, z)
        if abs(x) > 985 or abs(z) > 785 or -560 < x < 604 and -345 < z < 300 or taken_by_landmark(x, z) or any(roads[k].contains(o) for k in tree.query(o)) or any(built[k].contains(o) for k in near.query(o)): continue
        g = random.Random(i); y = terrain(x, z); r = min(5.6, h * .42 + 1.5) * g.uniform(.85, 1.15); a0 = g.random() * tau; s = 5; key = K[i % 3]; rows = []
        for f, t in ((.8, .12), (1, .52)): rows.append([(x + r * f * g.uniform(.84, 1.16) * cos(a0 + k * tau / s), y + h * t * g.uniform(.9, 1.1), z + r * f * g.uniform(.84, 1.16) * sin(a0 + k * tau / s)) for k in range(s)])
        m.surface(key, rows, closed_u=True, flip=True); top = (x + g.uniform(-.2, .2) * r, y + h, z + g.uniform(-.2, .2) * r)
        for k in range(s): m.tri(key, rows[-1][(k + 1) % s], rows[-1][k], top)
        n += 1
    print(n, "trees"); m.export()


def main():
    m = Model("City")
    for k, c in WALLS: m.mat(k, "Concrete", c)
    m.mat("TanStone", "Concrete", (198, 176, 148)); m.mat("TanLine", "Concrete", (178, 155, 128)); m.mat("Recess", "SmoothPlastic", (116, 88, 68)); m.mat("KentBrown", "SmoothPlastic", (182, 155, 134)); m.mat("KentEdge", "SmoothPlastic", (176, 154, 126)); m.mat("KentOrange", "Concrete", (226, 142, 66)); m.mat("Window", "Glass", (62, 74, 84), .14, shadow=False); m.mat("Frame", "SmoothPlastic", (232, 230, 224), shadow=False)
    m.mat("Balcony", "Concrete", (206, 200, 188)); m.mat("Tile", "Slate", (168, 92, 68)); m.mat("TileDark", "Slate", (146, 82, 64)); m.mat("RoofGrey", "Concrete", (170, 164, 154)); m.mat("Plant", "Concrete", (196, 190, 180)); m.mat("Terracotta", "SmoothPlastic", (176, 108, 74)); m.mat("Charcoal", "SmoothPlastic", (84, 84, 88)); m.mat("Cream", "SmoothPlastic", (226, 216, 196))
    done = []
    for b in SURVEY:
        ring = poly_of(b); done.append(Polygon(ring).buffer(3))
        if b["name"].startswith(LANDMARK): continue
        g = random.Random(b["name"] + str(b["x"])); name = b["name"]
        if "Kent Plus" in name or "by the shops" in name: kentplus(m, b, g); continue
        y0 = min(terrain(x, z) for x, z in ring) - 1; y1 = b["top_y"]
        wall, strip = ("Charcoal", "Terracotta") if "Sinpas" in name else ("WallCream", "Cream") if "Uphill" in name else ("WallPink", None) if "Soyak" in name else ("WallGrey", None)
        facades(m, ring, wall, max(y0, y1 - b["height"] - 2), y1, 3.1, g, False, strip=strip); m.wall(wall, ring, y0, max(y0 + .1, y1 - b["height"] - 2)); flat_roof(m, ring, y1, g, wall)
    for i, (x, z, w, l, yaw, low, top, known) in enumerate(T["context"]):
        if i in (235, 237, 238, 239, 358): continue               # stand inside the mosque courtyard and the hospital of CityLandmarks
        if any(p.contains(Point(x, z)) for p in done): continue
        g = random.Random(i * 7 + 1); ring = obb(x, z, w, l, yaw); A = w * l; ground = [terrain(px, pz) for px, pz in ring]; d = hypot(x, z)
        storeys = round((top - max(ground)) / 3.1) if known else (g.choice((3, 4, 4, 5, 5, 6)) if A < 420 else g.choice((5, 6, 8, 10)) if A < 900 else g.choice((3, 4, 5)))
        if x > 60 and z < -330 and not known: storeys = max(storeys, g.choice((8, 10, 12)))
        if not known and SHEDS.contains(Point(x, z)): storeys = 2     # low sheds and showrooms in front of Varyap (motorway-14)
        storeys = max(2, storeys); y0, y1 = min(ground) - 1, max(ground) + storeys * 3.05; wall = g.choice(WALLS)[0]
        facades(m, ring, wall, max(ground), y1, 3.05, g, d > 620); m.wall(wall, ring, y0, max(ground))
        if storeys <= 7 and A < 700: hip(m, g.choice(("Tile", "Tile", "TileDark")), ring, y1, min(w, l) * .2 + .6)
        else: flat_roof(m, ring, y1, g, wall)
    from shapely.geometry import LineString
    from shapely.strtree import STRtree
    lines = [(r, LineString([(p[0], p[2]) for p in r["pts"]])) for r in T["roads"] if len(r["pts"]) > 1]; roads = [l.buffer(r["width"] / 2 + 1.5) for r, l in lines]; tree = STRtree(roads); lm = landmarks()
    houses(m, done, roads, tree, lm); trees(roads, tree, lm)
    for name, keep in (("CityWest", lambda x: x < 0), ("CityEast", lambda x: x >= 0)):      # Roblox refuses one file with ~300 meshes
        h = Model(name); h.mats, h.smooth = m.mats, m.smooth
        for k, T_ in m.tris.items(): h.tris[k] = [t for t in T_ if keep((t[0][0] + t[1][0] + t[2][0]) / 3)]
        h.export()


if __name__ == "__main__": main()
