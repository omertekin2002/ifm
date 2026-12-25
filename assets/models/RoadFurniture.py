"""Furniture and planting of the roads round the campus: lamps, sign gantries and boards, verge trees, rosemary and grass bands, hedges,
interchange woods, cypresses, hexagon stone wall along the boulevard. Plan and levels come from Roads.py.
Tree positions and planting bands are read off the satellite mosaic; heights and looks from Street View (motorway-02..-21, sw-east-15).
Run: ~/.cache/ifm-dem/venv/bin/python assets/models/RoadFurniture.py"""
from Roads import *
from Roads import _u, _E, _EL

_grown = {}
def grown(g, d):
    """g.buffer(d), worked out once: the asphalt of the whole city takes a third of a second to grow."""
    k = (id(g), d)
    if k not in _grown: _grown[k] = (g, g.buffer(d))                  # g is kept, so that its id stays taken
    return _grown[k][1]


VERGE_TREES = [(-480.9, 211.7), (-480.4, 186.8), (-476.7, 187.1), (-472.6, 186.8), (-468.4, 186.9), (-460.4, 187), (-455.5, 187.3), (-452.4, 190.7), (-451.9, 187.3), (-449.4, 190.1), (-448.4, 187.1), (-441.1, 198.4), (-419.1, 186.2), (-414.1, 186.2), (-409.5, 185.4), (-405.6, 184.8), (-404, 217.1), (-398, 216.4), (-396.5, 183.3), (-394.5, 206), (-393.3, 189.6), (-392.6, 217), (-390.4, 180.3), (-389.5, 206), (-387.8, 217.3), (-386.9, 188.8), (-383.8, 222.7), (-383.3, 217.6), (-378.9, 181.5), (-377.6, 217.7), (-373.3, 203.9), (-372.4, 218.3), (-369.6, 190.3), (-367.5, 218.4), (-367.2, 203.7), (-364.4, 181.9), (-363.2, 218.5), (-361.8, 203.6), (-359.7, 181.8), (-358.4, 188.5), (-356.6, 180.5), (-356.2, 201.2), (-351.7, 219.7), (-351.5, 198.1), (-351.4, 203.3), (-349.3, 181.4), (-347.2, 200.3), (-346.7, 219.2), (-346.5, 194.7), (-346.2, 206.2), (-344.6, 180.9), (-342.1, 217.2), (-342, 206), (-341.3, 197), (-341.3, 201), (-341.2, 193), (-340.9, 184.5), (-340.1, 180.7), (-331.5, 219.5), (-329.2, 180.3), (-327.4, 200.1), (-326.3, 215.4), (-324.6, 179.6), (-324.5, 206.9), (-322.2, 197.9), (-319.7, 179.8), (-319.7, 212.8), (-318, 196), (-315.8, 202.8), (-314.7, 179.3), (-313.3, 209.2), (-313.1, 192.8), (-311.1, 198.5), (-309.3, 179.4), (-309.1, 226.9), (-307.8, 206), (-306.2, 191.8), (-304.5, 179.5), (-304.2, 227.3), (-303.7, 197.2), (-302.1, 203.3), (-299.6, 179.2), (-297.2, 227.9), (-295.6, 199.8), (-295.2, 179.3), (-290.6, 222.9), (-290.1, 227.9), (-289.6, 179.4), (-286.8, 212.5), (-285.4, 179.8), (-285, 190.1), (-284.9, 228.7), (-280.6, 179.6), (-280, 229), (-278.3, 208.7), (-275, 179.6), (-265.3, 180), (-265.1, 215), (-264.7, 209.5), (-263.8, 200.1), (-263.1, 219.7), (-262.2, 179.3), (-261.6, 223.7), (-259.8, 212.5), (-259.8, 228.7), (-254, 230.6), (-242.7, 199.4), (-237.2, 194.2), (-236.3, 204.9), (-229.8, 208.5), (-229.7, 192.1), (-228.5, 202.5), (-223.7, 210.6), (-223.1, 231.1), (-222.7, 190.8), (-213.6, 193.8), (-211.3, 206.9), (-206.1, 205.1), (-204.6, 199.5), (-204.5, 208.9), (-202, 204), (-199.4, 181.6), (-195.8, 181.9), (-193.5, 220.8), (-193, 187.6), (-192.1, 182.2), (-190.8, 191.9), (-174.6, 180.4), (-162.6, 209.6), (-155.6, 232.8), (-154.2, 207.3), (-153.7, 198.3), (-152.9, 227.4), (-149.8, 220.3), (-149, 213.8), (-148.4, 232.7), (-146.6, 184.8), (-144.2, 205), (-143.2, 197.9), (-142, 219), (-140.4, 211.5), (-140.1, 232.4), (-139.2, 226.6), (-135.9, 219.2), (-135.4, 204.9), (-133.4, 231.5), (-133.1, 196.7), (-130.6, 184), (-130.5, 227), (-127.5, 219.1), (-127, 205.3), (-126.5, 229.7), (-126.3, 198.5), (-123.8, 211.6), (-120, 226.8), (-118.6, 201.3), (-116.6, 220.7), (-113.5, 223.7), (-110.9, 198.9), (-110.9, 237.3), (-110, 214.4), (-104.9, 208), (-103.6, 214.2), (-98.2, 209.4), (-96.5, 201), (-92.4, 203.4), (-88.6, 218.7), (-86.8, 198.1), (-83, 213.9), (-81.9, 220.8), (-77.7, 226.7), (-74.3, 227.9), (-73.3, 213.8), (-70.2, 185.7), (-67.9, 220.7), (-67.4, 182.5), (-67.1, 227.7), (-66.6, 201.5), (-64.5, 212.8), (-63.8, 181), (-62, 201.1), (-61.2, 221.3), (-60.3, 228.4), (-57.3, 223), (-57, 199.6), (-56.3, 212), (-53.1, 228.9), (-52.5, 199.2), (-52.3, 190), (-47.8, 211.4), (-47.6, 198.9), (-47.2, 228.9), (-44.1, 188), (-43.2, 198.6), (-41.1, 221.2), (-39.7, 210.6), (-38, 198.3), (-35.2, 188), (-34, 221.1), (-31.1, 209.9), (-27.2, 221.5), (-26.5, 188), (-22.6, 209.4), (-20.5, 221.5), (-16.7, 188), (-14.6, 209.1), (-8.7, 187.7), (0.6, 187.2), (3.6, 236.6), (9.7, 187.8), (13.6, 225.9), (17.6, 234.5), (18.1, 188.4), (18.6, 194.5), (20.2, 199.7), (20.9, 205.7), (22.4, 210.5), (22.8, 194.3), (24.7, 201.9), (27, 207.3), (30.7, 203.7), (37.2, 210.3), (40.6, 206.1), (42.2, 228.1), (42.7, 211.8), (45.6, 205.8), (45.9, 186.6), (47.6, 227.8), (48.2, 212.9), (51.4, 226.9), (52.3, 205.9), (53.2, 214), (55.9, 186.2), (57.9, 205.8), (57.9, 228.1), (59.2, 215.3), (63, 227.3), (63.3, 204.9), (65, 216.6), (66.3, 186.6), (69.1, 226.9), (69.2, 204.4), (70.2, 218), (72.9, 208.7), (75, 226.4), (75.2, 203.3), (76, 218.9), (78.6, 207.7), (80.9, 226.1), (81.2, 202.1), (82.4, 219.2), (84.7, 207.4), (86, 200.8), (88.8, 219.4), (90, 205.9), (91.4, 199.4), (92.6, 225.7), (95.1, 219.8), (95.9, 204.3), (98.7, 225.1), (100.6, 219.4), (107.7, 218.9), (109.4, 182.8), (115.2, 195.6), (115.2, 224), (121.7, 203.9), (122.2, 197.2), (122.6, 183.4), (127.7, 184), (128.5, 196.9), (131.7, 212.3), (132.9, 183.8), (134.5, 197.1), (136.9, 211), (140.4, 182.9), (140.4, 197.3), (142.3, 218), (142.6, 209.3), (144.7, 184.9), (147.1, 207), (147.4, 220), (148.2, 196.9), (151.1, 185.2), (153.5, 196.5), (153.5, 204.7), (156.7, 185.8), (157.2, 220.5), (158.6, 202.4), (159.7, 196.3), (160.8, 221.2), (164.5, 200.5), (164.7, 185.9), (165.4, 195.3), (166.6, 221.8), (170.6, 194.4), (171.2, 185.6), (171.6, 221.5), (174.1, 187.3), (182.9, 190.4), (183.4, 195.9), (186.9, 193.3), (190.4, 196.9), (193.3, 200.9), (195.7, 205.9), (198.6, 178.2), (198.8, 214.8), (199.2, 182.1)]
LAWN_TREES = [(229.5, 267.5), (232.4, 275.9), (234.4, 272), (237.6, 268.3), (247.2, 270.5), (255.7, 275), (260.5, 268.4), (269.3, 266.7), (269.5, 271.7), (283.3, 263.7), (284, 268.8), (284.7, 275.9), (291.6, 274.1), (297.2, 266.4), (297.9, 273), (303.9, 259.5), (305.5, 271), (316, 256.9), (316.6, 269.2), (324, 261.5), (324.3, 255.1), (326.3, 274.6), (330.9, 254), (331.9, 265.6), (340.1, 257.3), (340.2, 252.3), (341.9, 270.6), (347, 249.7), (348.8, 261.2), (353.8, 253.5), (356.9, 266.7), (362.3, 247.7), (364.5, 257.1), (366.6, 272.2), (371.9, 262.6), (377.6, 244.5), (380, 254.5), (381.6, 263.2), (382.7, 268.8), (386.2, 247.7), (388.2, 257.4), (389.3, 266.5), (393.5, 240.7), (395.4, 250.1), (395.6, 273.4), (397.3, 259.7), (403.4, 253.6), (404.3, 270.4), (408.4, 236.6), (410.6, 246.5), (410.6, 265.4), (412.4, 254.1), (416, 265.7), (416.9, 239.6), (419.3, 250.2), (421.6, 264), (424.6, 241.2), (424.9, 262.1), (425.9, 259.1), (426.3, 253), (428.9, 264.1), (431.2, 257.8), (431.3, 235.7), (433.9, 245), (434.4, 255.1), (436.5, 264.4), (438.6, 255.8), (439.9, 238.4), (441.8, 247), (444.6, 260.4), (448.2, 241.3), (452.7, 261.9), (453, 225.8), (455.5, 234.3), (460.8, 228.1), (463.2, 236.4), (467.7, 221.6), (469.7, 230.3), (476.4, 223.7), (482.7, 217.5), (483.6, 225.3), (490.8, 219.3), (496.5, 227.4), (498.5, 213.7), (499.5, 224.9), (499.7, 221.2), (499.8, 228), (504.9, 220), (506.3, 215.1), (512.5, 224), (513.6, 209.4), (520.4, 218.4), (521.6, 211), (523.5, 226.3), (527.9, 219.2), (531.6, 213.7), (534.7, 222), (536.6, 207.2), (537.6, 214.8), (538.9, 222.7), (543, 223), (544.6, 212.7)]
VALLEY_ROWS = [(64.3, -224.2), (64.5, -235.4), (65.4, -229), (69.1, -232.5), (69.9, -220.1), (72.2, -225.7), (72.6, -222.3), (73.4, -215.2), (73.5, -230.1), (73.5, -203.1), (73.9, -208.7), (75.5, -221.3), (77.2, -199.9), (78.2, -227.9), (80.1, -205.1), (81.5, -199.9), (83, -226), (86.6, -196.4), (87.1, -224.1), (87.4, -219), (87.7, -214.6), (88.5, -210), (88.6, -200.7), (91.8, -217.4), (92.6, -204.4), (92.7, -213.2), (93, -200.2), (93.5, -208.5), (94.4, -221.4), (96.2, -202.2), (96.5, -216.2), (96.5, -211.7), (97.1, -197.3), (97.9, -207.2), (100, -199.9), (100.3, -188.6), (100.6, -209.9), (101.1, -195.4), (101.2, -214.6), (102.7, -219.2), (103.8, -198.2), (104.5, -213.3), (105.7, -193.3), (105.8, -206.2), (107.5, -212.1), (108.4, -196), (110.2, -191.9), (112.6, -186.7), (113.1, -193.7), (115.5, -208.3), (115.7, -201.4), (117.5, -190.4), (119.4, -205.8), (122, -196.3), (123.4, -203), (126.9, -194.8), (128.2, -199.7), (131.3, -192.5), (131.9, -197.4), (135.6, -195.6), (136.3, -187.8), (142.9, -186.9), (144.4, -196.3), (147.4, -193.1), (151.8, -192.2), (156.6, -187.1)]

m = Model("RoadFurniture"); rnd = random.Random(12)
m.mat("Steel", "Metal", (160, 164, 164), .05, smooth=50); m.mat("Mast", "Metal", (122, 119, 112), .03, smooth=50); m.mat("Head", "SmoothPlastic", (70, 72, 74)); m.mat("White", "SmoothPlastic", (232, 233, 230)); m.mat("Green", "SmoothPlastic", (30, 112, 74)); m.mat("Red", "SmoothPlastic", (190, 44, 42)); m.mat("Blue", "SmoothPlastic", (38, 84, 158)); m.mat("Yellow", "SmoothPlastic", (232, 186, 50)); m.mat("Black", "SmoothPlastic", (44, 45, 47))
m.mat("Rosemary", "LeafyGrass", (82, 96, 74), smooth=62); m.mat("Rosemary2", "LeafyGrass", (100, 110, 82), smooth=62); m.mat("Rust", "LeafyGrass", (140, 106, 68)); m.mat("RustTip", "LeafyGrass", (166, 134, 86)); m.mat("Rust2", "LeafyGrass", (118, 106, 62)); m.mat("RedBed", "LeafyGrass", (122, 60, 52), smooth=80); m.mat("RedBed2", "LeafyGrass", (140, 74, 58), smooth=80); m.mat("Hedge", "LeafyGrass", (52, 74, 40), smooth=40)
m.mat("Wood1", "LeafyGrass", (58, 80, 42), smooth=70); m.mat("Wood2", "LeafyGrass", (72, 94, 50), smooth=70); m.mat("Wood3", "LeafyGrass", (46, 66, 40), smooth=70); m.mat("Scrub", "LeafyGrass", (112, 98, 76), smooth=50); m.mat("Scrub2", "LeafyGrass", (96, 82, 66), smooth=50); m.mat("ScrubGreen", "LeafyGrass", (92, 98, 60), smooth=50); m.mat("Stalk", "LeafyGrass", (134, 112, 82)); m.mat("Soil", "Ground", (124, 112, 88), smooth=30); m.mat("SoilGreen", "Grass", (98, 110, 64), smooth=30); m.mat("Pine", "LeafyGrass", (46, 66, 46), smooth=40); m.mat("Conifer", "LeafyGrass", (66, 88, 58), smooth=40); m.mat("Trunk", "Wood", (98, 82, 66)); m.mat("HexA", "Limestone", (165, 157, 140)); m.mat("HexB", "Limestone", (178, 169, 150)); m.mat("HexC", "Limestone", (150, 143, 130)); m.mat("HexJoint", "Concrete", (112, 107, 97)); m.mat("Cope", "Concrete", (186, 182, 170))
prepare(VERGE); HOUSE = STRtree(polys(HOUSES)); clearof = unary_union([SURF, MEADOW, unary_union(list(STRIPS.values()))]); prepare(clearof)
gy = lambda x, z: verge(x, z) if VERGE.contains(Point(x, z)) else terrain(x, z) + .02
free = lambda x, z, r=0.0: not len(HOUSE.query(Point(x, z), predicate="within")) and (clearof.distance(Point(x, z)) > r)


# ---- lamps
def lamp(x, z, y, dirs, h=10.0, arm=2.4, key="Steel"):
    """Tapered mast with one or two rising arms and flat LED heads; dirs = [(dx, dz)] toward the road."""
    m.tube(key, [(x, y - .1, z), (x, y + h - .9, z)], [.13 if h > 11 else .11, .06], 6, False)
    for dx, dz in dirs:
        a, b, c = (x, y + h - 1, z), (x + dx * arm * .35, y + h - .32, z + dz * arm * .35), (x + dx * arm, y + h, z + dz * arm); m.tube(key, [a, b, c], [.055, .045, .04], 4, False); m.beam("Head", (c[0] - dx * .1, c[1], c[2] - dz * .1), (c[0] + dx * .7, c[1] + .1, c[2] + dz * .7), .3, .1)


def row(path, step, level, off=0.0, start=10.0, **k):
    """Single-arm lamps along a line, arms to its left (off < 0) or right."""
    L = LineString(path); d = start
    while d < L.length - 3:
        p, q = L.interpolate(d).coords[0], L.interpolate(d + .2).coords[0]; u = _u(p, q); s = 1 if off >= 0 else -1; yield p, (-u[1] * s, u[0] * s), level(*p); d += step


mid = lambda x: ((x, (bot("B", x) + top("C", x)) / 2))
for i, x in enumerate(np.arange(-556, 552, 36.2)):
    p, q = mid(x), mid(x + 1); u = _u(p, q); y = main_level(*p) - (.05 if x > XW else -.05); lamp(*p, y, [(-u[1], u[0]), (u[1], -u[0])], 13, 2.85, "Mast")
    if x < XW: m.beam("Steel", (p[0], y, bot("B", x)), (p[0], y, top("C", x)), .5, .3)


def disc(x, y, z, face, r=.42, rim="Red", body="White", text=None, color=(30, 30, 32), post=0.0, post_key="Steel"):
    """Round traffic sign; face = plan direction it looks to."""
    n = np.array([face[0], 0, face[1]]); n = n / np.linalg.norm(n); t = np.array([-n[2], 0, n[0]]); o = np.array([x, y, z])
    P_ = lambda R_, a: tuple(o + n * .03 + t * R_ * cos(a * tau / 12) + np.array([0, R_ * sin(a * tau / 12), 0]))
    V = [P_(r * .78, a) for a in range(12)]; [m.tri(body, V[0], V[i], V[i + 1]) for i in range(1, 11)]; m._fix(body, 10, tuple(o - n))
    for a in range(12): m.quad(rim, P_(r * .78, a), P_(r, a), P_(r, a + 1), P_(r * .78, a + 1)); m._fix(rim, 2, tuple(np.mean([P_(r * .9, a), P_(r * .9, a + 1)], 0) - n))      # the rim is a ring round the face
    V = [tuple(o - n * .0 + t * r * cos(a * tau / 12) + np.array([0, r * sin(a * tau / 12), 0])) for a in range(12)]; [m.tri("Steel", V[0], V[i], V[i + 1]) for i in range(1, 11)]; m._fix("Steel", 10, tuple(o + n))
    if post: b = o - n * .06; m.beam(post_key, (b[0], b[1] - post, b[2]), (b[0], b[1] + r, b[2]), .08, caps=False)
    if text: a, b = o + n * .05 + t * r, o + n * .05 - t * r; e = Edge((a[0], a[2]), (b[0], b[2])); e = e if e.n[0] * n[0] + e.n[1] * n[2] > 0 else e.flip(); m.sign(e, r, y, .01, r * 1.4, r * .8, text, color)


for x in (-300, -120, 62, 280, 440):
    p = mid(x); y = main_level(*p); disc(p[0] - .2, y + 3.0, p[1] + .9, (-1, .05), .5, text="110", post=3.1); disc(p[0] + .2, y + 3.0, p[1] - .9, (1, -.05), .5, text="110", post=3.1)
OUTL = lambda a, b, d: [[c[:2] for c in l.coords] for l in lines(LineString(ringline(lambda p, w: p + w + d, *along(a, b), 5)).difference(grown(ASPH, .4)), 12)]
for a, b, st in (((-478, 160), (-236, 160.7), 33), ((-232, 160.7), (226, 146), 33), ((228, 146), (418, 24), 32), ((420, 21), (497, -112), 31), ((440, -154), (-120, -162), 33), ((-405, -160), (-506, 58), 32)):
    P0 = ringline(lambda p, w: p + w * .5, *along(a, b), 5); far = [q for l in OUTL(a, b, 1.35) for q in row(l, st, lambda x, z: top_.level(x, z) + .15, start=8)]
    for p, d, y in far:
        c = (lambda q: (q.x, q.y))(_E.interpolate(_E.project(Point(p)))); u = _u(p, c); lamp(*p, y, [u], 10, 2.4)
for k, s, st in (("west", -1, 34), ("mid", 1, 34), ("east", 1, 34), ("loop", 1, 30), ("s199", 1, 34), ("s200", -1, 34), ("s218", -1, 30), ("o2", 1, 36)):
    q = SLIP[k]
    for d in np.arange(22, min(q.L, 330) - 18, st):
        p, c = q.at(d, s * (q.w(d) / 2 + 1.0)), q.at(d)
        if not grown(ASPH, .2).contains(Point(p)): lamp(*p, top_.level(*c) + .1, [_u(p, c)], 10, 2.2, "Mast")
for d in np.arange(20, LOOP.L - 100, 34):
    s = 1 if d % 2 else 1; p, c = LOOP.at(d, s * (LOOP.w(d) / 2 + 1.1)), LOOP.at(d)
    if not grown(RINGWAY, 2).contains(Point(p)): lamp(*p, LOOP.ylevel(*c) + .13, [_u(p, c)], 10, 2.4)
for d in np.arange(40, CORNER.L, 33):
    p, c = CORNER.at(d, (CORNER.w(d) / 2 + 1.1)), CORNER.at(d); lamp(*p, corner_level(*c) + .13, [_u(p, c)], 10, 2.3)
for k, s in (("A", 1), ("D", -1)):                                    # outer edge of the viaduct and of the collector roads
    q = VIA[k]
    for d in np.arange(16, q.L - 5, 36.2): p, c = q.at(d, (-s if q.at(0)[0] > q.at(9)[0] else s) * 0 + (q.w(d) / 2 + .9) * (1 if k == "A" else -1)), q.at(d); lamp(*p, q.ylevel(*c) + .16, [_u(p, c)], 11, 2.4)
for x in np.arange(-376, 545, 38):
    p = (x, bot("D", x) + 1.1)
    if not ASPH.contains(Point(p)) and not (-198 < x < -168 or 196 < x < 230): lamp(*p, main_level(*p) + .1, [(0, -1)], 11, 2.4, "Mast")


# ---- signs: lettering only where it could be read (notes/motorway.md), the other boards stay blank
def board(c, w, h, face, color="White", lines_=(), text=(40, 40, 42), back="Steel", t=.09):
    """Sign panel centred at c = (x, y, z), looking toward the plan direction `face`, with border and lettering."""
    n = np.array(face, float) / np.linalg.norm(face); s = (-n[1], n[0]); a, b = (c[0] - s[0] * w / 2, c[2] - s[1] * w / 2), (c[0] + s[0] * w / 2, c[2] + s[1] * w / 2); e = Edge(a, b); e = e if e.n[0] * n[0] + e.n[1] * n[1] > 0 else e.flip(); y0, y1 = c[1] - h / 2, c[1] + h / 2
    m.rib(back, e, 0, w, y0, y1, 0, t, "lrtbk"); framed = color in ("Green", "Blue")
    if framed:                                                       # face cut into border, white line and field: nothing lies on top of anything
        for i, key in ((0, color), (1, "White")): a0, a1 = .08 * i, .08 + .06 * i; [m.panel(key, e, *q, t) for q in ((a0, w - a0, y0 + a0, y0 + a1), (a0, w - a0, y1 - a1, y1 - a0), (a0, a1, y0 + a1, y1 - a1), (w - a1, w - a0, y0 + a1, y1 - a1))]
        m.panel(color, e, .14, w - .14, y0 + .14, y1 - .14, t)
    else: m.panel(color, e, 0, w, y0, y1, t)
    for i, s_ in enumerate(lines_): hh = h * .8 / len(lines_); m.sign(e, w / 2, y1 - h * .1 - hh * (i + .5), t + .02, w * .88, hh * .82, s_, (245, 245, 242) if color in ("Green", "Blue") else text)
    for y in (y0 + h * .28, y0 + h * .72): m.rib("Steel", e, .1, w - .1, y - .05, y + .05, -.06, 0, "ktb")


def tee(x, z, y, face, panels, h=7.6, arm=5.2, r=.21):
    """T gantry: one round steel post, a cross arm and two panels side by side."""
    n = np.array(face, float) / np.linalg.norm(face); s = (-n[1], n[0]); m.tube("Steel", [(x, y - .3, z), (x, y + h, z)], [r * 1.15, r], 9); m.prism("Steel", obb(x, z, .8, .8, degrees(atan2(n[1], n[0]))), y - .1, y + .12)
    for q in (h - 1.9, h - .5): m.beam("Steel", (x - s[0] * arm, y + q, z - s[1] * arm), (x + s[0] * arm, y + q, z + s[1] * arm), .16, .2)
    for k, (color, txt) in zip((-1, 1), panels): board((x + s[0] * k * arm * .53 + n[0] * .2, y + h - 1.15, z + s[1] * k * arm * .53 + n[1] * .2), 4.3, 2.9, face, color, txt)


def strut(key, a, b, w, n):
    """Thin brace as a flat bar visible from both sides; n = normal of the lattice plane."""
    a, b = np.array(a, float), np.array(b, float); s_ = np.cross(b - a, n); s_ = s_ / np.linalg.norm(s_) * w / 2; q = [tuple(v) for v in (a - s_, a + s_, b + s_, b - s_)]; m.quad(key, *q); m.quad(key, *q[::-1])


def truss(p, q, y0, y1, z_, key="Steel", w=.8, h=1.0):
    """Lattice gantry over a road: two lattice legs and a box girder with zigzag bracing. y0, y1 = feet, z_ = underside of the girder."""
    u = _u(p, q); n = (-u[1], u[0]); L = hypot(q[0] - p[0], q[1] - p[1]); C = [(a * w / 2, b) for a in (-1, 1) for b in (0, h)]; at = lambda t, d, y: (p[0] + u[0] * t + n[0] * d, y, p[1] + u[1] * t + n[1] * d)
    for d, b in C: m.beam(key, at(-.3, d, z_ + b), at(L + .3, d, z_ + b), .1, caps=False)
    k = max(4, round(L / 1.25))
    for i in range(k):
        a, b = L * i / k, L * (i + 1) / k; f = i % 2
        for d in (-w / 2, w / 2): strut(key, at(a, d, z_ + (h if f else 0)), at(b, d, z_ + (0 if f else h)), .07, (n[0], 0, n[1]))
        for y in (0, h): strut(key, at(a, -w / 2 if f else w / 2, z_ + y), at(b, w / 2 if f else -w / 2, z_ + y), .07, (0, 1, 0))
    for t, y in ((0, y0), (L, y1)):
        if y is None: continue
        for a in (-.3, .3):
            for d in (-w / 2, w / 2): m.beam(key, at(t + a, d, y - .2), at(t + a, d, z_ + h), .1, caps=False)
        j = max(3, round((z_ - y) / 1.1))
        for i in range(j):
            ya, yb = y + (z_ - y) * i / j, y + (z_ - y) * (i + 1) / j; f = i % 2
            for a in (-.3, .3): strut(key, at(t + a, -w / 2 if f else w / 2, ya), at(t + a, w / 2 if f else -w / 2, yb), .065, (u[0], 0, u[1]))
            for d in (-w / 2, w / 2): strut(key, at(t - .3 if f else t + .3, d, ya), at(t + .3 if f else t - .3, d, yb), .065, (n[0], 0, n[1]))
        m.prism("Cope", obb(*at(t, 0, 0)[::2], 1.2, 1.5, degrees(atan2(u[1], u[0]))), y - .4, y + .1); m.collider(obb(*at(t, 0, 0)[::2], .8, 1, degrees(atan2(u[1], u[0]))), y - .3, y + 6)


def over(x, z, f0, f1, boards, legs=(1, 1)):
    """Gantry over the ring road at the station of (x, z); f = distance from the plot line at both ends. boards = [(fraction, w, colour, text, side)]."""
    s = station(x, z); a, b = (ringline(lambda p, w, f=f: f(p, w), s, s + .01, 1)[0] for f in (f0, f1)); ya, yb = (max(top_.level(*c), pave_level(*c)) if grown(RINGWAY, 6).contains(Point(c)) else gy(*c) for c in (a, b)); zz = max(ya, yb) + 5.6
    truss(a, b, ya if legs[0] else None, yb if legs[1] else None, zz); u = _u(a, b); n = (-u[1], u[0]); L = hypot(b[0] - a[0], b[1] - a[1])
    for f, w, col, txt, side in boards: c = (a[0] + u[0] * L * f + n[0] * .55 * side, zz + .75, a[1] + u[1] * L * f + n[1] * .55 * side); board(c, w, 2.3, (n[0] * side, n[1] * side), col, txt)


W_ = lambda *t: ("White", t); G_ = lambda *t: ("Green", t)
over(-389, 160.7, lambda p, w: 1.2, lambda p, w: 18.4, [(.3, 4.2, "White", (), 1), (.78, 4.2, "Green", (), 1)])
over(-266, 160.7, lambda p, w: p + w - 6, lambda p, w: p + w + 3, [(.3, 4.4, "Green", (), -1), (.78, 3.2, "White", (), -1)], (0, 1)); over(-177, 160.7, lambda p, w: p + w - 2.4, lambda p, w: p + w + 9, [(.32, 4.2, "White", (), 1)], (0, 1))
over(137, 159.4, lambda p, w: 1.1, lambda p, w: p + w + 2.2, [(.3, 4.6, "Green", (), 1), (.72, 4.2, "White", (), 1)]); over(292, 127, lambda p, w: 1.3, lambda p, w: p + w + 1.6, [(.5, 4.4, "White", (), 1)])
over(-188, -162, lambda p, w: 1.3, lambda p, w: p + w + 1.6, [(.3, 4.2, "White", (), -1), (.72, 4.2, "Green", (), 1)]); over(-132, -162, lambda p, w: 1.3, lambda p, w: p + w + 1.8, [(.5, 4.6, "White", (), -1)]); over(-502, -62, lambda p, w: 1.0, lambda p, w: p + w + 1.4, [(.3, 4.2, "White", (), -1), (.72, 3.8, "Green", (), 1)]); over(-424, -157, lambda p, w: 1.0, lambda p, w: p + w + 1.4, [(.5, 4, "White", (), 1)])
a, b = SLIP["east"].at(SLIP["east"].line.project(Point(107, 199.5)), -5.4), SLIP["east"].at(SLIP["east"].line.project(Point(107, 199.5)), 5.4); yy = top_.level(107, 199.5); truss(a, b, yy, yy, yy + 5.6); u = _u(a, b); board(((a[0] + b[0]) / 2 - u[1] * .55, yy + 6.3, (a[1] + b[1]) / 2 + u[0] * .55), 4.8, 2.4, (-u[1], u[0]), "Green", ())
a, b = DIAGN.at(DIAGN.line.project(Point(-511, 189)), -5.4), DIAGN.at(DIAGN.line.project(Point(-511, 189)), 5.4); yy = DIAGN.ylevel(-511, 189); truss(a, b, yy, yy, yy + 5.6); u = _u(a, b); board(((a[0] + b[0]) / 2 - u[1] * .55, yy + 6.3, (a[1] + b[1]) / 2 + u[0] * .55), 4.4, 2.2, (-u[1], u[0]), "White", ())
for x, z, f, P_ in ((-360, 221.4, (1, -.05), (W_("Çamlıca", "Üsküdar"), W_("Atakent", "Ümraniye"))), (-259, 233, (1, -.05), (W_(), G_())), (-213.4, 287.6, (-1, 0), (W_("Ataşehir", "Barbaros", "Bostancı"), W_("İstanbul Finans Merkezi", "Yenisahra"))), (-129.6, 283, (-1, 0), (W_(), G_())), (123.6, 230.4, (1, -.1), (W_(), G_())), (367, 188.6, (1, -.24), (W_(), G_())), (518, 191.6, (-1, .3), (W_(), G_()))):
    tee(x, z, gy(x, z) if x != 518 else main_level(x, z), f, P_)
for x, k in ((482, "BC"), (-519, "BC")):                       # cantilevers from the median and from the south verge
    if k == "BC": p = mid(x); y = main_level(*p); q = (p[0], p[1] - 9.4) if x > 0 else (p[0], p[1] - 9); f = (1, -.3) if x > 0 else (1, 0)
    else: p = (x, bot("D", x) + 2.4); y = gy(*p); q = (p[0], p[1] - 9); f = (-1, .25)
    truss(p, q, y, None, y + 5.8); board((q[0] * .55 + p[0] * .45 + f[0] * .5, y + 6.8, q[1] * .55 + p[1] * .45), 6.4, 2.8, f, "Green", ("Çamlıca  Üsküdar", "Ataşehir  Yenisahra") if x > 0 else ())
for x, s in ((131, 1), (131, -1)):                                       # motorway start: green square under an orange panel
    p = (x, top("A", x) - 2.4) if s < 0 else (x, bot("D", x) + 2.4); y = gy(*p); m.beam("Steel", (p[0], y - .2, p[1]), (p[0], y + 4.4, p[1]), .12, caps=False); board((p[0] - .1, y + 2.7, p[1]), 1.9, 1.9, (-1, 0), "Green", ()); board((p[0] - .1, y + 4.0, p[1]), 1.9, .8, (-1, 0), "Yellow", ())


def chevrons(x, z, y, face, w=1.5, h=.75, n=3, keys=("Yellow", "Black")):
    """Direction board with chevrons on two posts."""
    f = np.array(face, float) / np.linalg.norm(face); s = (-f[1], f[0]); a, b = (x - s[0] * w / 2, z - s[1] * w / 2), (x + s[0] * w / 2, z + s[1] * w / 2); e = Edge(a, b); e = e if e.n[0] * f[0] + e.n[1] * f[1] > 0 else e.flip()
    m.rib(keys[0], e, 0, w, y + .5, y + .5 + h, -.04, .02, "flrtbk"); c = w / n
    for i in range(n):
        for a0, a1 in ((0, .5), (1, .5)): P = [(i * c + .06, a0), (i * c + c * .45, a0), (i * c + c * .95, a1), (i * c + c * .56, a1)]; V = [e.at(t, y + .5 + h * v, .052) for t, v in P]; m.quad(keys[1], *V); m._fix(keys[1], 2, e.at(w / 2, y + .5 + h / 2, -3))
    for t in (.2, w - .2): m.beam("Steel", e.at(t, y - .1, -.07), e.at(t, y + .5 + h, -.07), .06, caps=False)


for g_, _ in NOSES:
    for p in polys(g_):
        w_ = p.buffer(1.1).buffer(-1.75)
        if w_.is_empty: continue
        P_ = np.array(ringof(p.exterior)); c = np.array(w_.centroid.coords[0]); t0 = P_[np.argmax(np.hypot(*(P_ - c).T))]; u = _u(t0, c); L_ = max((P_ - t0) @ np.array(u)); b = (t0[0] + u[0] * (L_ + 1.3), t0[1] + u[1] * (L_ + 1.3))
        y = max(gy(*b), top_.level(*b) + .1); chevrons(*b, y, (-u[0], -u[1]), 1.6, .8, 3); disc(b[0] - u[0] * .1 - u[1] * 1.3, y + 1.75, b[1] - u[1] * .1 + u[0] * 1.3, (-u[0], -u[1]), .32, "Blue", "Blue", post=1.8)
q = SLIP["loop"]
for d in np.arange(38, 128, 11): p, c = q.at(d, q.w(d) / 2 + 1.5), q.at(d); p2 = q.at(d, -(q.w(d) / 2 + 1.5)); o = p if Point(p).distance(Point(-222, 212)) > Point(p2).distance(Point(-222, 212)) else p2; None if grown(ASPH, .4).contains(Point(o)) else chevrons(*o, top_.level(*c) + .1, (c[0] - o[0], c[1] - o[1]), 1.0, .7, 2, ("White", "Red"))

# ---- trees of the verges
g = random.Random(5); n = 0
for x, z in VERGE_TREES:
    if not free(x, z, .7): continue
    k = g.choices(("BareRed", "BareTall", "Slim", "Magnolia"), (5, 4, 2, .6))[0] if z > 186 else g.choice(("BareTall", "BareRed")); m.tree(k, x, gy(x, z) - .05, z, round(g.uniform(.72, .98) * (1.1 if k == "BareRed" else .8 if k == "BareTall" else 1), 2)); n += 1
    if n % 2: a = g.uniform(0, tau); y = gy(x, z); m.beam("Trunk", (x + .35 * cos(a), y - .1, z + .35 * sin(a)), (x + .35 * cos(a), y + 1.7, z + .35 * sin(a)), .06, caps=False)
have = [p for p in VERGE_TREES if p[1] < 183]
for a, b, st in (((-478, 160), (-345, 160.7), 4.9), ((-328, 160.7), (-272, 160.7), 4.9), ((-128, 160.7), (-66, 160.7), 9.8), ((-20, 160.7), (52, 160.2), 9.8), ((104, 159.8), (160, 157), 4.9)):
    s0, s1 = along(a, b); s = s0
    while s < s1:                                                 # the row along the ring road, filled up where the picture hides it
        x, z = ringline(lambda p, w: (lambda q: max(p + w + 3.7, 18.3 if x_ < -338 else 0))(0), s, s + .01, 1)[0] if (x_ := _E.interpolate(s % _EL).x) or True else 0; s += st
        if free(x, z, .6) and all(hypot(x - p[0], z - p[1]) > 3.6 for p in have): m.tree(g.choice(("BareRed", "BareTall")), x, gy(x, z) - .05, z, round(g.uniform(.72, .9), 2)); n += 1; have.append((x, z))


# ---- planting bands
def band(ring, r=(.75, 1.25), h=(.4, .7), seed=1, area_=3.7, keys=("Rosemary", "Rosemary2")):
    """Bed of low shrubs: rounded mounds of uneven size close together, thinning out at a broken edge."""
    P = Polygon(spline(ring, 4, True)).buffer(0).difference(grown(clearof, .6)); q = random.Random(seed)
    for p in polys(P):
        prepare(p); x0, z0, x1, z1 = p.bounds; st = sqrt(area_); edge = p.exterior; w = .25 + .5 * min(1, sqrt(p.area) / 14)
        for i in range(int((x1 - x0) / st) + 1):
            for j in range(int((z1 - z0) / (st * .87)) + 1):
                x, z = x0 + (i + .5 * (j % 2) + q.uniform(-.32, .32)) * st, z0 + (j + q.uniform(-.32, .32)) * st * .87; o = Point(x, z)
                if not p.contains(o) or edge.distance(o) < w and q.random() < .45: continue
                k = q.choice(keys); a, b = q.uniform(*r), q.uniform(*h); mound(x, z, a, b * .8, k, q); tussock(x + q.uniform(-.2, .2), z + q.uniform(-.2, .2), a * .95, b * 1.45, keys[1 - keys.index(k)], q, 6)      # soft body, upright shoots


def mound(x, z, r, h, key, q, n=5):
    """Small rounded shrub that sits on the ground."""
    y = gy(x, z); a0 = q.uniform(0, tau); f = [q.uniform(.8, 1.2) for _ in range(n)]; A = [(x + r * f[k] * cos(a0 + k * tau / n), z + r * f[k] * sin(a0 + k * tau / n)) for k in range(n)]
    lo = [(a, gy(a, b) - .08, b) for a, b in A]; up = [(lerp(x, a, .78), y + h * q.uniform(.55, .85), lerp(z, b, .78)) for a, b in A]; T_ = (x + q.uniform(-.2, .2) * r, y + h, z + q.uniform(-.2, .2) * r)
    for k in range(n): e = (k + 1) % n; m.quad(key, lo[k], up[k], up[e], lo[e]); m.tri(key, up[k], T_, up[e]); m._fix(key, 3, (x, y - h, z))


def tussock(x, z, r, h, key, q, n=8, y=None):
    """Clump of dry grass: narrow blades that spread from one root. Each blade faces the middle and the sky, so the far half of the clump shows from every side."""
    y = (gy(x, z) if y is None else y) - .06; a0 = q.uniform(0, tau)
    for k in range(n):
        a = a0 + (k + q.uniform(-.35, .35)) * tau / n; c, s_ = cos(a), sin(a); b = r * q.uniform(.1, .34); w = q.uniform(.045, .085) * (1 + r); t = r * q.uniform(.55, 1.15); g = h * q.uniform(.6, 1.15)
        V = ((x + b * c - w * s_, y, z + b * s_ + w * c), (x + b * c + w * s_, y, z + b * s_ - w * c), (x + t * c, y + g, z + t * s_)); m.tri(key, *V); m._fix(key, 1, (x + 9 * c, y - 9, z + 9 * s_))


ROSE = [[(-402, 202), (-395, 196), (-380, 192), (-365, 188), (-352, 186), (-341, 185.5), (-341, 189), (-352, 191), (-366, 195), (-380, 201), (-392, 206), (-400, 206)], [(-332, 185.5), (-318, 185), (-300, 187), (-284, 191), (-276, 194.6), (-290, 193.4), (-305, 191.4), (-320, 189.4), (-332, 188.9)], [(-243, 199), (-240, 193.4), (-230, 190), (-215, 189.4), (-205, 194), (-198, 201), (-197, 206), (-210, 204), (-225, 202), (-243, 203)],
        [(-155, 204), (-148, 200), (-130, 199), (-115, 201), (-100, 203), (-95, 206), (-105, 208), (-118, 206), (-135, 205), (-150, 207)], [(-70, 208), (-64, 203), (-50, 200), (-30, 198.5), (-12, 201), (-10, 206), (-25, 206), (-45, 209), (-60, 211)], [(-312, 219), (-300, 212), (-287, 204), (-276, 197.8), (-266, 195), (-262, 198.6), (-272, 200.6), (-284, 207), (-298, 215.6), (-308, 221)], [(74, 203.6), (90, 199.6), (104, 200.6), (100, 205), (86, 207.6), (74, 207.6)]]
RED = [[(-335, 198), (-328, 197), (-326, 201), (-328, 204.6), (-333, 204)], [(28, 232.6), (45, 229.6), (60, 231.6), (45, 234.4), (32, 235.4)]]
rq = random.Random(77); nf = 0
for i, r in enumerate(ROSE): band(r, seed=i)
for i, r in enumerate(RED): band(r, (.55, .9), (.3, .55), 40 + i, 2.4, ("RedBed", "RedBed2"))
near_road = unary_union([MOTORWAY, RINGWAY] + [SLIP[k].area() for k in ("west", "loop", "turn", "mid", "east")]); prepare(near_road); dry_ = DRY.buffer(.6); prepare(dry_); x0, z0, x1, z1 = dry_.bounds
for i in range(int((x1 - x0) / 1.1)):                                # rust grass on the dry patches: denser near the roads and along the edge, a few tufts strayed over it
    for j in range(int((z1 - z0) / 1.1)):
        x, z = x0 + (i + rq.uniform(0, 1)) * 1.1, z0 + (j + rq.uniform(0, 1)) * 1.1; o = Point(x, z)
        if not dry_.contains(o): continue
        d = near_road.distance(o); e = dry_.boundary.distance(o)
        if rq.random() > (.52 if d < 9 else .23 if d < 20 else .11) * (1.5 if e < 1.2 else 1) or not free(x, z, .75): continue
        tussock(x, z, rq.uniform(.32, .62), rq.uniform(.35, .72), rq.choice(("Rust", "Rust", "RustTip", "Rust2")), rq, 6 if d < 14 else 5); nf += 1


def curl(P, w=.85, seed=1):
    """Curved ribbon of clipped red shrubs on the campus-side bank (motorway-16)."""
    q = random.Random(seed); L = LineString(spline(P, 6)); d = 0
    while d < L.length:
        c = L.interpolate(d).coords[0]
        if free(*c, .8): mound(c[0] + q.uniform(-.2, .2), c[1] + q.uniform(-.2, .2), w * q.uniform(.8, 1.15), q.uniform(.4, .6), q.choice(("RedBed", "RedBed2")), q)
        d += w * 1.4


for k, P in enumerate(([(330, 178), (336, 172.6), (345, 171), (352, 173), (349, 176.4), (341, 176.6)], [(306, 188), (314, 184), (322, 184.4), (328, 181.6)], [(276, 192), (285, 190.4), (292, 193), (300, 190.6)], [(248, 199), (258, 195.6), (267, 197.6), (274, 195)], [(358, 166), (366, 159.6), (375, 158), (381, 152)], [(236, 160.4), (246, 158.6), (258, 158.8)])): curl(P, seed=k)
for x, z in ((236, 197), (247, 193.4), (259, 191.6), (271, 190), (283, 190.6), (295, 191.4), (309, 189.6), (318, 187.4), (326, 180.8), (337, 180), (346, 168.4), (355, 163), (364, 163.8), (373, 152.6)):
    if free(x, z, 1): m.tree(rq.choice(("BareRed", "BareRed", "BareTall")), x, gy(x, z) - .05, z, round(rq.uniform(.95, 1.35), 2))


def hedge(path, w, h, level, step=2.2, seed=1, key="Hedge"):
    """Clipped hedge with a slightly uneven top."""
    q = random.Random(seed); L = LineString(path); k = max(2, round(L.length / step)); R_ = []
    for i in range(k + 1):
        d = L.length * i / k; p, e = L.interpolate(max(0, d - .1)).coords[0], L.interpolate(min(L.length, d + .1)).coords[0]; u = _u(p, e); c = L.interpolate(d).coords[0]; y = level(*c); t = h * q.uniform(.9, 1.08); o = w / 2 * q.uniform(.92, 1.08); R_.append([(c[0] - u[1] * a, y + b, c[1] + u[0] * a) for a, b in ((-o, -.2), (-o * .96, t * .85), (-o * .6, t), (o * .6, t * q.uniform(.96, 1.04)), (o * .96, t * .85), (o, -.2))])
    m.surface(key, R_, flip=False); [m.tri(key, r[0], r[i], r[i + 1]) for r in (R_[0], R_[-1]) for i in range(1, 5)]; c0, c1 = np.mean(R_[1], 0), np.mean(R_[-2], 0); T_ = m.tris[key]
    for j, c in ((len(T_) - 8, c0), (len(T_) - 4, c1)):
        for i in range(j, j + 4): a, b, d = (np.array(v) for v in T_[i]); T_[i] = T_[i] if np.dot(np.cross(b - a, d - a), a - c) > 0 else (T_[i][0], T_[i][2], T_[i][1])


hedge([(x, bot("D", x) + 2.6) for x in np.arange(345, 552, 5)], 1.3, 1.5, gy, 2.6, 3)
def blockwall(path, h=.9, w=.45, course=.3):
    """Low wall of pale split blocks at the foot of the bank (east-15)."""
    L = LineString(path); n = round(L.length / 3); C = [L.interpolate(L.length * i / n).coords[0] for i in range(n + 1)]
    for a, b in zip(C, C[1:]):
        if not free(*a, .5) or not free(*b, .5): continue
        u = _u(a, b); nn = (-u[1], u[0]); ya, yb = gy(*a), gy(*b); c = ((a[0] + b[0]) / 2, (ya + yb) / 2, (a[1] + b[1]) / 2)
        for k in range(3):
            o = w / 2 - k * .04; y0, y1 = (-.3 if k == 0 else k * course), (k + 1) * course; P_ = lambda p, y, yy, s_: (p[0] + nn[0] * o * s_, yy + y, p[1] + nn[1] * o * s_)
            for s_ in (-1, 1): m.quad(("HexB", "HexA", "HexC")[k], P_(a, y0, ya, s_), P_(a, y1, ya, s_), P_(b, y1, yb, s_), P_(b, y0, yb, s_)); m._fix(("HexB", "HexA", "HexC")[k], 2, (c[0], c[1], c[2]))
            m.poly(("HexB", "HexA", "HexC")[k], [P_(a, y1, ya, -1), P_(b, y1, yb, -1), P_(b, y1, yb, 1), P_(a, y1, ya, 1)])


blockwall([(x, top("A", x) - 3.3) for x in np.arange(244, 318, 6)]); blockwall([SLIP["o2"].at(d, s_) for s_ in [min((-7.4, 7.4), key=lambda o: SLIP["o2"].at(30, o)[1])] for d in np.arange(12, 72, 5)])
for P in ([(240, 207.6), (258, 204.6)], [(268, 203), (284, 200.4)], [(292, 199), (306, 196)]): hedge(P, 1.0, .7, gy, 2, 9)
hedge([(-168, 187), (-171, 196), (-171.4, 214), (-171.2, 230)], .9, .9, gy, 2, 4)


# ---- woods: canopy clumps on short trunks
def clump(x, z, r, h, key, y=None, seed=0, trunk=True, n=7, cone=False):
    q = random.Random(seed * 7919 + int(x * 10)); y = gy(x, z) if y is None else y; a0 = q.uniform(0, tau); prof = ((.34, .3), (.62, .62), (.42, .86)) if cone else ((.62, .24), (1, .5), (.72, .82)); rows = []
    for f, t in prof: rows.append([(x + r * f * q.uniform(.8, 1.18) * cos(a0 + k * tau / n), y + h * (t + q.uniform(-.05, .05)), z + r * f * q.uniform(.8, 1.18) * sin(a0 + k * tau / n)) for k in range(n)])
    if cone: rows[0] = [(x + (p[0] - x) * 2.6, y + h * q.uniform(.08, .14), z + (p[2] - z) * 2.6) for p in rows[0]]
    m.surface(key, rows, closed_u=True, flip=True); T_ = (x + q.uniform(-.2, .2) * r, y + h, z + q.uniform(-.2, .2) * r); B_ = (x, y + h * (.06 if cone else .16), z)
    for k in range(n): m.tri(key, rows[-1][(k + 1) % n], rows[-1][k], T_); m.tri(key, rows[0][k], rows[0][(k + 1) % n], B_)
    if trunk: m.tube("Trunk", [(x, y - .4, z), (x, y + h * .3, z)], [.2 + h * .008, .14], 4, False)


def bush(x, z, r, h, key, seed=0, twigs=8):
    """Tangled shrub without a trunk: low body on the ground, a fan of bare shoots above it."""
    q = random.Random(seed * 131 + int(x * 17) + int(z * 29)); mound(x, z, r, h * q.uniform(.28, .45), key, q)
    tussock(x + q.uniform(-.2, .2) * r, z + q.uniform(-.2, .2) * r, r * 1.05, h, "Stalk" if q.random() < .5 else "Scrub2" if key != "Scrub2" else "Scrub", q, twigs)


def conifer(x, z, r, h, key="Conifer", n=5):
    """Young conifer: two tiers, slender like the saplings in east-10."""
    y = gy(x, z); a0 = x * 3.1; r *= .6; h *= 1 + .16 * sin(x * 5.3 + z); R_ = lambda f, t, o=0: [(x + r * f * cos(a0 + (k + o) * tau / n), y + h * t, z + r * f * sin(a0 + (k + o) * tau / n)) for k in range(n)]; A, B, C = R_(1, .06), R_(.4, .55), R_(.74, .47, .5); T_ = (x, y + h, z)
    for k in range(n): e = (k + 1) % n; m.quad(key, A[k], B[k], B[e], A[e]); m._fix(key, 2, (x, y - h, z)); m.tri(key, C[k], T_, C[e]); m._fix(key, 1, (x, y - h, z))


def cypress(x, z, h, r=.8):
    """Slender column with an uneven outline."""
    y = gy(x, z); q = random.Random(int(x * 7)); n = 6; rows = [[(x + r * f * q.uniform(.82, 1.15) * cos(k * tau / n + t), y + h * t, z + r * f * q.uniform(.82, 1.15) * sin(k * tau / n + t)) for k in range(n)] for f, t in ((.55, .03), (1, .22), (.92, .5), (.55, .8))]
    m.surface("Pine", rows, closed_u=True, flip=True); [m.tri("Pine", rows[-1][(k + 1) % n], rows[-1][k], (x, y + h, z)) for k in range(n)]


def wood(ring, pitch, h, r, keys, seed, holes=(), lim=1.5, cone=0.0, scrub=0.0):
    """Closed canopy: jittered triangular grid of clumps of different height. scrub = width of the bramble strip along the motorway."""
    P = Polygon(ring).buffer(0).difference(unary_union([Polygon(o) for o in holes]) if holes else Polygon()); q = random.Random(seed); prepare(P); x0, z0, x1, z1 = P.bounds; c = 0
    for j in range(int((z1 - z0) / (pitch * .87)) + 1):
        for i in range(int((x1 - x0) / pitch) + 1):
            x, z = x0 + (i + .5 * (j % 2) + q.uniform(-.28, .28)) * pitch, z0 + (j + q.uniform(-.28, .28)) * pitch * .87; o = Point(x, z)
            if not P.contains(o) or not free(x, z, lim) or scrub and roadside.distance(o) < scrub: continue
            k = q.random() < cone; H = q.uniform(*h)
            if k: clump(x, z, q.uniform(*r) * .6, H * 1.15, "Pine", None, j * 97 + i, clearof.distance(o) < 9, 6, True)
            else: grove(x, z, H, q)
            c += 1
    return c


def grove(x, z, h, q):
    """Leafy tree of the wood from the finished tree meshes, sunk so that the crown starts near the ground."""
    if q.random() < .62: t = h / 2.9; m.tree("Olive", x, gy(x, z) - .75 * t, z, t)
    else: t = h / 4.1; m.tree("Magnolia", x, gy(x, z) - 1.1 * t, z, t)


def thicket(P, pitch, h, seed, keys, twigs=2, lim=1.0, gaps=.12):
    """Bare brambles and scrub with an open, broken outline."""
    q = random.Random(seed); prepare(P); x0, z0, x1, z1 = P.bounds; c = 0
    for j in range(int((z1 - z0) / (pitch * .87)) + 1):
        for i in range(int((x1 - x0) / pitch) + 1):
            x, z = x0 + (i + .5 * (j % 2) + q.uniform(-.4, .4)) * pitch, z0 + (j + q.uniform(-.4, .4)) * pitch * .87
            if q.random() < gaps or not P.contains(Point(x, z)) or not free(x, z, lim): continue
            t = q.uniform(*h) * (1 if q.random() < .75 else .55); k = q.choice(keys)
            if k in ("ScrubGreen", "Wood1", "Wood2"): f = t / 2.2; m.tree("Olive", x, gy(x, z) - 1.15 * f, z, f)
            else: bush(x, z, pitch * q.uniform(.38, .62), t, k, i * 7 + j, twigs)
            c += 1
    return c


K3 = ("Wood1", "Wood2", "Wood3"); BR = ("Scrub", "ScrubGreen", "Scrub2", "ScrubGreen")
roadside = unary_union([MOTORWAY, EN.area(), SLIP["o2"].area()]); prepare(roadside)
WOODA = [(384, 186), (404, 170), (430, 150), (450, 122), (468, 92), (484, 62), (500, 34), (516, 8), (532, -4), (538, 20), (544, 60), (560, 90), (566, 120), (540, 138), (510, 152), (480, 163), (440, 176), (410, 183)]
nw = wood([(392, 119), (414, 108), (440, 82), (452, 58), (462, 36), (470, 12), (500, -8), (498, 14), (478, 52), (462, 80), (444, 106), (424, 120), (400, 134), (376, 146), (352, 154), (344, 149), (370, 136)], 8, (5, 9), (3.8, 5.2), K3, 1, scrub=8)
nw += wood(WOODA, 9, (6, 10), (4.4, 6), K3, 2, ([(456, 130), (470, 118), (500, 112), (530, 120), (528, 136), (500, 144), (468, 150), (454, 144)], [(480, 72), (488, 62), (506, 62), (510, 84), (500, 94), (484, 90)], [(508, 100), (516, 80), (546, 96), (548, 118), (536, 124), (512, 110)]), cone=.14, scrub=20)
nw += thicket(unary_union([Polygon(WOODA), EN.area(20).difference(EN.area(1.6)).intersection(Polygon([(556, 90), (700, 20), (720, 60), (556, 142)]))]).buffer(0).intersection(roadside.buffer(17)), 4.1, (1.5, 3.4), 21, BR, 8, 2.0, .16)
for x, z in ((420, 165), (441, 160), (463, 158), (487, 147), (497, 150), (524, 137), (548, 128), (572, 116), (589, 110), (616, 96), (650, 80)):
    if free(x, z, 1.5): m.tree(rq.choice(("BareRed", "BareTall")), x, gy(x, z) - .1, z, round(rq.uniform(1.2, 1.7), 2))
for i in range(60):                                                  # bare trees standing in the brambles
    d = 6 + (i % 34) * 6.4 + rq.uniform(-3, 3); p = EN.at(min(d, EN.L), -(EN.w(min(d, EN.L)) / 2 + rq.uniform(5, 15)))
    if free(*p, 2): m.tree(rq.choice(("BareRed", "BareRed", "BareTall")), p[0], gy(*p) - .1, p[1], round(rq.uniform(1.1, 1.7), 2))
nw += wood([(462, 243), (476, 231), (500, 219), (530, 209), (548, 206), (548, 214), (520, 222), (492, 233), (468, 245)], 6.8, (6, 9), (3.2, 4.4), K3, 3)
nw += wood([(398, 262), (430, 250), (462, 250), (490, 238), (500, 234), (498, 240), (470, 258), (430, 262), (402, 268)], 7, (6, 9), (3.2, 4.2), K3, 4)
nw += wood([(172, 281), (184, 274), (198, 270), (204, 280), (200, 298), (184, 300), (170, 292)], 6.4, (8, 12), (3.2, 4.4), ("Pine", "Wood3"), 5, cone=.5); nw += wood([(228, 268), (238, 266), (242, 274), (234, 284), (228, 280)], 5, (5, 8), (2.6, 3.4), K3, 6)
# slope east of block N down to the slip road: mapped crowns (landcover.py) as real trees, olives and bare ones mixed (east-21)
_old = [(t[1], t[3]) for t in m.trees if t[1] > 400]; ns = 0
for x, z, h in json.load(open(os.path.expanduser("~/.cache/ifm-dem/wide/trees.json"))):
    if not (452 < x < 604 and -345 < z < 300) or not free(x, z, 2.5) or any(hypot(x - a, z - b) < 6.5 for a, b in _old): continue
    q_ = random.Random(int(x * 10) * 31 + int(z * 10)); ns += 1
    if q_.random() < .3: m.tree(q_.choice(("BareRed", "BareTall")), x, gy(x, z) - .1, z, round(q_.uniform(1.0, 1.6), 2))
    else: grove(x, z, min(h, 7.5) * q_.uniform(.6, 1), q_)
print("slope trees", ns)
for x, h in ((478, 9), (486.5, 7.6), (505, 10.4), (508.6, 8.4), (531, 9.6), (549, 11), (577, 8.8), (581, 10.6), (612, 9.6), (640, 8.4)):      # single cypresses at uneven spacing (motorway-06)
    p = (x, top("A", x) - 8 - x * 7 % 4) if x < 550 else min((EN.at(EN.line.project(Point(x, EN.line.interpolate(EN.line.project(Point(x, 130))).y)), s * (EN.w(60) / 2 + 9 + x * 7 % 4)) for s in (-1, 1)), key=lambda c: c[1])
    if free(*p, 1.5): cypress(*p, h)

# ---- slope between the boulevard and the lane under the viaduct: rough earth, tangled scrub (east-10)
_bs = BLV.side(1 if BLV.at(60, 5)[1] > BLV.at(60, -5)[1] else -1, 6, extra=2.3); _bn = shift(_bs, 21) if shift(_bs, 21)[20][1] > _bs[20][1] else shift(_bs, -21)
ROUGH = Polygon(_bs + _bn[::-1]).buffer(0).difference(unary_union([far_.area.buffer(2.3), dn_.area.buffer(6.4), LOOP.area(3), HOUSES, PALE.area(2)])).intersection(box(176, -300, 556, -150)); ROUGH = unary_union([p for p in polys(ROUGH) if p.area > 60]); prepare(ROUGH)
def rough():
    q = random.Random(4); st = 3.4; H_ = {}; x0, z0, x1, z1 = ROUGH.bounds
    def hh(i, j):
        if (i, j) not in H_:
            x, z = x0 + (i + q.uniform(-.3, .3)) * st, z0 + (j + q.uniform(-.3, .3)) * st; o = Point(x, z); d = ROUGH.exterior.distance(o) if ROUGH.geom_type == "Polygon" else ROUGH.boundary.distance(o); H_[i, j] = (x, terrain(x, z) + .1 + min(1, d / 3) * q.uniform(.1, .55), z) if ROUGH.contains(o) else (x, terrain(x, z) - .1, z) if d < 2.4 else None
        return H_[i, j]
    for i in range(int((x1 - x0) / st) + 1):
        for j in range(int((z1 - z0) / st) + 1):
            for t in ((hh(i, j), hh(i, j + 1), hh(i + 1, j)), (hh(i + 1, j), hh(i, j + 1), hh(i + 1, j + 1))):
                if None in t: continue
                n_ = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])); c = np.mean(t, 0)
                if abs(n_[1]) > .05: m.tri("Soil" if q.random() < .62 else "SoilGreen", *(t if n_[1] > 0 else (t[0], t[2], t[1])))


rough(); nw += thicket(ROUGH.buffer(-1), 4.3, (.6, 1.9), 31, ("ScrubGreen", "Scrub", "Scrub2", "ScrubGreen", "Wood2"), 6, .4, .3)
nw += thicket(Polygon([(64, -276), (90, -272), (120, -258), (146, -244), (140, -238), (112, -252), (86, -264), (66, -268)]).difference(BLV.area(3)), 3.2, (.7, 1.8), 8, ("ScrubGreen", "Scrub", "Wood2"), 5, .8)
nw += thicket(Polygon([(254, 185.4), (268, 183), (282, 183.4), (286, 186), (276, 188.6), (258, 190)]), 2.6, (1.4, 3), 9, ("Wood2", "Wood1", "ScrubGreen"), 6, 1.0, .05)
for x, z in LAWN_TREES:                                              # young trees on the lawn: bare ones beside the road, small conifers behind
    q_ = random.Random(int(x * 31))
    if z < bot("D", x) + 24 and q_.random() < .8: m.tree("BareTall", x, gy(x, z) - .05, z, round(q_.uniform(.7, .95), 2))
    else: conifer(x, z, q_.uniform(.9, 1.4), q_.uniform(2.6, 4), "Conifer", 6)
for x, z in VALLEY_ROWS:
    if free(x, z, .5) and RINGWAY.distance(Point(x, z)) > 4: conifer(x, z, .85, 2.6 + x * 7 % 1.2)
for x in np.arange(244, 424, 5.5):                                   # young conifers on the strip under the viaducts
    z = float(np.interp(x, [244, 300, 355, 395, 424], [-147, -143.6, -146.6, -156, -165]))
    if free(x, z, .4): conifer(x, z, .7, 2.3 + x * 3 % .8)
# rows of small conifers and black lamp posts along the lane under the loop viaduct, planting of the yard inside the loop
nd = min((-1, 1), key=lambda s: NLANE.at(60, 9 * s)[1])
for o, d0 in ((3.7, 26), (5.6, 27)):
    for d in np.arange(d0, NLANE.L + 60, 2.05):
        p = NLANE.at(min(d, NLANE.L), nd * o) if d <= NLANE.L else (lambda a, b: (a[0] + (a[0] - b[0]) / 4 * (d - NLANE.L), a[1] + (a[1] - b[1]) / 4 * (d - NLANE.L)))(NLANE.at(NLANE.L, nd * o), NLANE.at(NLANE.L - 4, nd * o))
        if free(*p, .3) and LOOP.line.distance(Point(p)) > 8: conifer(*p, .55 + d % .2, 1.7 + d * 7 % .7)
def post(x, z, y, h=4.6): m.beam("Black", (x, y - .2, z), (x, y + h, z), .13, caps=False); m.beam("Black", (x - .02, y + h, z), (x + .02, y + h + .16, z), .34, .34)
for q_, st in ((NLANE, 11), (YARDB, 12), (YARD, 14)):
    for i, d in enumerate(np.arange(8, q_.L - 6, st)):
        p = q_.at(d, (1 if i % 2 else -1) * (q_.w(d) / 2 + .8))
        if not dn_.area.contains(Point(p)) and not grown(far_.area, 1).contains(Point(p)) and LOOP.line.distance(Point(p)) > 6 and not PASS.contains(Point(p)): post(*p, max(gy(*p), terrain(*p)))
for i, (x, z) in enumerate(((458, -183), (476, -181.4), (494, -182), (512, -184), (530, -192), (536, -208), (530, -224), (512, -227), (498, -218), (484, -207))): post(x, z, dn_.level(x, z))
for k, g_ in enumerate(YGREEN):
    x0, z0, x1, z1 = g_.bounds; st = 4.4 if k == 1 else 3.2; gb = g_.buffer(-.7)
    for i in range(int((x1 - x0) / st) + 1):
        for j in range(int((z1 - z0) / st) + 1):
            x, z = x0 + (i + rq.uniform(.2, .8)) * st, z0 + (j + rq.uniform(.2, .8)) * st
            if gb.contains(Point(x, z)): m.tree(rq.choice(("Slim", "BareTall", "Clipped")), x, dn_.level(x, z) + .1, z, round(rq.uniform(.5, .75), 2))
TRI = Polygon([(497.4, -159.6), (535.4, -156.6), (511.6, -106)]).buffer(-3)      # lawn with a grid of young trees outside the loop
for i in range(9):
    for j in range(11):
        x, z = 499 + i * 5 + j * .4 + rq.uniform(-.6, .6), -156 + j * 5 + rq.uniform(-.6, .6)
        if TRI.contains(Point(x, z)) and free(x, z, .5): m.tree(rq.choice(("Slim", "BareTall", "BareRed")), x, gy(x, z) - .05, z, round(rq.uniform(.5, .75), 2))


# ---- hexagon stone wall under the loop road, along the boulevard
def hexwall():
    L0, L1 = LOOP.line.project(Point(103, -240)), LOOP.line.project(Point(-46, -344)); sd = lambda d, o: (lambda s: LOOP.at(d, s * (LOOP.w(d) / 2 + o)))(min((-1, 1), key=lambda s: LOOP.at(d, s * 9)[1]))
    P = [sd(d, 1.56) for d in np.linspace(L0, L1, 44)]; L = LineString(P); hi = lambda x, z: LOOP.ylevel(x, z) - .35; lo = lambda x, z: min(terrain(x, z), terrain(x + 1.5, z - 1.5)) - .5
    q = random.Random(3); W_, H_ = 2.0, 1.75; area_ = 0
    def at(t, y, d):
        t = min(max(t, 0), L.length); p, e = L.interpolate(t).coords[0], L.interpolate(min(L.length, t + .1)).coords[0]; u = _u(p, e) if t < L.length - .1 else _u(L.interpolate(L.length - .2).coords[0], p); o = (u[1], -u[0]); o = o if o[1] < 0 or o[0] > .9 else (-o[0], -o[1]); return (p[0] + o[0] * d, y, p[1] + o[1] * d)
    for i in range(int(L.length / 4)):
        a, b = at(i * 4, 0, .03), at((i + 1) * 4, 0, .03); c = at(i * 4 + 2, 0, -5); ya, yb = lo(a[0], a[2]), lo(b[0], b[2]); za, zb = hi(a[0], a[2]), hi(b[0], b[2]); m.quad("HexJoint", (a[0], ya, a[2]), (a[0], za, a[2]), (b[0], zb, b[2]), (b[0], yb, b[2])); m._fix("HexJoint", 2, (c[0], (ya + za) / 2, c[2]))
        A, B, C, D = at(i * 4, 0, .32), at(i * 4 + 4, 0, .32), at(i * 4 + 4, 0, -.1), at(i * 4, 0, -.1); m.quad("Cope", (A[0], za - .3, A[2]), (A[0], za + .2, A[2]), (B[0], zb + .2, B[2]), (B[0], zb - .3, B[2])); m._fix("Cope", 2, (c[0], za, c[2])); m.poly("Cope", [(p[0], y, p[2]) for p, y in ((A, za + .2), (B, zb + .2), (C, zb + .2), (D, za + .2))])
    J_ = lambda i, j, k: random.Random(i * 7349 + j * 91 + k).uniform(-.17, .17); k = 0
    for i in range(int(L.length / (W_ * .75))):
        for j in range(16):
            cx, cy = (i + .5) * W_ * .75, -35.5 + (j + .5 * (i % 2)) * H_; c = at(cx, 0, 0); a, b = lo(c[0], c[2]), hi(c[0], c[2]) - .32
            if cy + H_ / 2 < a or cy - H_ / 2 > b: continue
            # corner points are shared between neighbours: jitter by their position on the lattice
            V = []
            for e in range(6): px, py = cx + W_ / 2 * cos(e * pi / 3), cy + H_ / 2 * (sin(e * pi / 3) / .866); s = round(px * 4), round(py * 4); r_ = random.Random(s[0] * 7349 + s[1] * 91); px, py = px + r_.uniform(-.09, .09), py + r_.uniform(-.09, .09); V.append((cx + (px - cx) * .95, min(max(cy + (py - cy) * .945, a), b)))
            key = q.choice(("HexA", "HexA", "HexB", "HexC")); X = [at(t, y, .09) for t, y in V]; [m.tri(key, X[0], X[f], X[f + 1]) for f in range(1, 5)]; o = at(cx, cy, -4); m._fix(key, 4, o); k += 1
    return k


nh = hexwall()
for x in np.arange(-6, 96, 6.4):                                      # birches on the grass strip in front of it
    c = min((LOOP.at(LOOP.line.project(Point(x, np.interp(x, [-6, 58, 96], [-302, -259, -243]))), s * 13.5) for s in (-1, 1)), key=lambda p: p[1])
    if free(*c, 1): m.tree("BareTall", c[0], gy(*c) - .1, c[1], round(rnd.uniform(1.2, 1.5), 2))


# ---- small things
def pylon(x, z, y, h):
    """Lattice pole of the power line below the viaducts."""
    for a in range(4):
        s = [(cos(a * pi / 2 + pi / 4 + e * pi / 2), sin(a * pi / 2 + pi / 4 + e * pi / 2)) for e in (0, 1)]; w = lambda t: lerp(.75, .28, t); m.beam("Steel", (x + s[0][0] * w(0), y - .3, z + s[0][1] * w(0)), (x + s[0][0] * w(1), y + h, z + s[0][1] * w(1)), .09, caps=False)
        for i in range(9): t0, t1 = i / 9, (i + 1) / 9; f = i % 2; m.beam("Steel", (x + s[f][0] * w(t0), y + h * t0, z + s[f][1] * w(t0)), (x + s[1 - f][0] * w(t1), y + h * t1, z + s[1 - f][1] * w(t1)), .045, caps=False)
    for t in (.88, .98): m.beam("Steel", (x - 1.6, y + h * t, z + .6), (x + 1.6, y + h * t, z - .6), .1, caps=False)


m.mat("Slab", "Pavement", (178, 178, 172)); m.flat("Slab", [(225.4, 145.75), (229.7, 145.75), (227.7, 147.35), (226.3, 147.2)], -6.722)      # closes a gap in the pavement at the B/C gate
pylon(377, -196.4, terrain(377, -196.4), 13)
hut = obb(-164.6, 199, 4.4, 2.8, -35); y = gy(-164.6, 199); m.prism("Cope", hut, y - .4, y + 2.5, False); m.prism("Cope", offset(hut, .3), y + 2.5, y + 2.66, bottom=True); m.collider(hut, y - .3, y + 2.6)
if __name__ == "__main__": print("verge trees", n, "clumps", nw, "tufts", nf, "hexagons", nh); m.export()
