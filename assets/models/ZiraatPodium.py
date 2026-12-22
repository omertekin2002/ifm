"""Ziraat podium: two rounded wings with arched lobby glazing and bulging fin boxes, the atrium between them, swept entrance canopy, roof gardens.
Plan, bays and arches from assets/blender/ZiraatPodium.py; lips, rising rim, sign panels and roofs from the 2026 street photos and the architects' aerials
(the rim is about Y 37 beside the atrium and climbs to 42-43 at wing B's west corner and wing A's east end)."""
from ziraat_common import wheat
from ornament import *

m = Model("ZiraatPodium")
for k, *v in (("Glass", "Glass", (98, 122, 134), .2), ("Screen", "Glass", (92, 86, 78), .1), ("Fin", "Metal", (140, 128, 115), .06), ("Frame", "Metal", (124, 119, 111), .06), ("Seal", "Metal", (54, 61, 65), .04), ("Rim", "Metal", (175, 180, 180), .1, 0, 35),
              ("Soffit", "Metal", (146, 149, 147), .05), ("Panel", "Metal", (107, 123, 130), .08), ("Paving", "Limestone", (212, 203, 186)), ("Green", "Grass", (92, 114, 64)), ("Shrub", "LeafyGrass", (70, 92, 56)), ("White", "SmoothPlastic", (226, 228, 226)),
              ("Pale", "Glass", (142, 172, 190), .15), ("Lamp", "Neon", (255, 214, 150)), ("Sign", "SmoothPlastic", (44, 48, 52)), ("Louvre", "Metal", (92, 98, 100), .04)): m.mat(k, *v)
S0, DECK = 16.5, 38.5                                                   # soffit line and roof terrace
smooth = lambda t: (lambda c: c * c * (3 - 2 * c))(min(1, max(0, t)))


class Wing:
    """Rounded rectangle walked by chainage s with the outside on the right (faces in the order +X, +Z, -X, -Z)."""
    def __init__(self, x0, x1, z0, z1, bays, lift, hidden, r=8.0):
        self.b, self.r, self.lift, self.hidden = (x0, x1, z0, z1), r, lift, hidden; W, D = x1 - x0 - 2 * r, z1 - z0 - 2 * r; self.arc = r * pi / 2
        self.cx, self.cz = (x0 + x1) / 2, (z0 + z1) / 2; self.st = [D, W, D, W]; self.start = [0]
        for L in self.st: self.start.append(self.start[-1] + L + self.arc)          # face k: straight then the corner after it
        self.P = self.start[4]; self.G = []                                         # pier chainages, bays run from corner middle to corner middle
        for k in range(4):
            a, L = self.start[k] - self.arc / 2, self.st[k] + self.arc; self.G += [(a + L * i / bays[k], L / bays[k]) for i in range(bays[k])]

    def plan(self, s, e=0.0):
        s %= self.P; k = max(i for i in range(4) if self.start[i] <= s + 1e-9); q = s - self.start[k]; L = self.st[k]; x0, x1, z0, z1 = self.b; r = self.r
        if q <= L: return [(x1 + e, z0 + r + q), (x1 - r - q, z1 + e), (x0 - e, z1 - r - q), (x0 + r + q, z0 - e)][k]
        a = (q - L) / r; cx, cz = [(x1 - r, z1 - r), (x0 + r, z1 - r), (x0 + r, z0 + r), (x1 - r, z0 + r)][k]; b = k * pi / 2 + a; return cx + (r + e) * cos(b), cz + (r + e) * sin(b)

    def pt(self, s, y, e=0.0): x, z = self.plan(s, e); return x, y, z
    def top(self, s): return DECK - .5 + self.lift(*self.plan(s))
    def seen(self, s, e=.6): return not self.hidden(*self.plan(s, e))
    def stations(self, step=6.0):
        out = []
        for k in range(4):
            a, L = self.start[k], self.st[k]; n = max(1, round(L / step)); out += [a + L * i / n for i in range(n)] + [a + L + self.arc * i / 6 for i in range(6)]
        return out

    def skin(self, key, S, lo, hi, closed=True, skip=False, inward=False):
        for a, b in zip(S, S[1:] + ([S[0] + self.P] if closed else [])):
            if skip and not self.seen((a + b) / 2) and not self.seen(a) and not self.seen(b): continue
            q = [self.pt(a, *lo(a)), self.pt(a, *hi(a)), self.pt(b, *hi(b)), self.pt(b, *lo(b))]; m.quad(key, *(q[::-1] if inward else q))

    def bar(self, key, s, w, prof, e0, e1, faces="flr"):
        """Vertical bar of width w following the profile prof(t) -> (y, extra offset)."""
        for (ya, ea), (yb, eb) in zip(prof, prof[1:]):
            p = [[self.pt(s + d, y, e + f) for d, f in ((-w / 2, e0), (-w / 2, e1), (w / 2, e1), (w / 2, e0))] for y, e in ((ya, ea), (yb, eb))]; a, b = p
            if "f" in faces: m.quad(key, a[1], b[1], b[2], a[2])
            if "l" in faces: m.quad(key, a[0], b[0], b[1], a[1])
            if "r" in faces: m.quad(key, a[2], b[2], b[3], a[3])

    def sweep(self, key, S, section, y=None, closed=True, skip=False):
        for (d0, h0), (d1, h1) in zip(section, section[1:]): self.skin(key, S, lambda s: ((y or self.top(s)) + h0, d0), lambda s: ((y or self.top(s)) + h1, d1), closed, skip)

    BULGE = [(0, 0), (.18, .85), (.38, 1.4), (.6, 1.4), (.8, .95), (1, .15)]
    def profile(self, s, lo=S0 + .1, cut=.75): h = self.top(s) - cut - lo; return [(lo + t * h, e) for t, e in self.BULGE]
    def bulge(self, s, y): h = self.top(s) - .75 - S0 - .1; return float(np.interp((y - S0 - .1) / h, *zip(*self.BULGE)))

    def build(self):
        S = self.stations()
        # lobby: glass to the ground, transoms every 3.1 m, piers with a shallow groove, quarter-round arch heads
        self.skin("Glass", S, lambda s: (-7, -.5), lambda s: (S0, -.5), skip=True)
        for y in (-3.1, .4, 3.5, 6.6, 9.7, 12.7): self.sweep("Seal", S, [(-.5, -.06), (-.36, -.06), (-.36, .06), (-.5, .06)], y, skip=True)
        for g, p in self.G:
            if not (self.seen(g) or self.seen(g + p / 2)): continue
            for q in (-.38, .38): self.bar("Frame", g + q, .62, [(-7, 0), (S0 - .6, 0)], -.5, .4)
            self.bar("Seal", g, .2, [(-7, 0), (S0 - .6, 0)], 0, .16, "f"); self.bar("Frame", g, 1.6, [(-7, 0), (-6.6, 0)], -.4, .5)
            for j in (1, 2, 3): self.bar("Seal", g + j * p / 4, .09, [(-7, 0), (S0 - 1, 0)], -.5, -.34)
            r = 1.95; w = p / 2 - .75; c = g + p / 2; A = [(c - w, S0 - .6 - r)] + [(c - w + r - r * cos(a), S0 - .6 - r + (r - .1) * sin(a)) for a in (k * pi / 10 for k in range(1, 6))]
            A += [(2 * c - u, y) for u, y in A[::-1]]
            for (u, y), (v, z) in zip(A, A[1:]):
                if v - u > 1e-3: m.quad("Frame", self.pt(u, y, .2), self.pt(u, S0 - .3, .2), self.pt(v, S0 - .3, .2), self.pt(v, z, .2))
                m.quad("Frame", self.pt(u, y, -.5), self.pt(u, y, .2), self.pt(v, z, .2), self.pt(v, z, -.5))
            for q in (.33, .67): x, z = self.plan(g + p * q, .75); m.flat("Lamp", circle(x, z, .11, 6), S0 - .29, False)
        self.sweep("Rim", S, [(-.5, -.3), (.95, -.26), (1.3, -.05), (1.3, .2), (1.05, .34), (-.4, .42)], S0, skip=True)
        # fin box: brown glass behind, five storey rails, one deep double fin per pier line, a medium one at mid-bay, eight thin blades
        for i in range(5):
            f = lambda s, i=i: (lambda q: (q[0], q[1] - .4))(self.profile(s)[i]); h = lambda s, i=i: (lambda q: (q[0], q[1] - .4))(self.profile(s)[i + 1]); self.skin("Screen", S, f, h, skip=True)
        self.skin("Screen", S, lambda s: (self.top(s) - .75, -.25), lambda s: (self.top(s) - .3, -.25), skip=True)
        for i in range(1, 5):
            y = lambda s, i=i: S0 + (self.top(s) - S0) * i / 4.75
            for lo, hi in (((-.09, -.4), (-.09, .06)), ((-.09, .06), (.09, .06)), ((.09, .06), (.09, -.4))): self.skin("Frame", S, lambda s: (y(s) + lo[0], self.bulge(s, y(s)) + lo[1]), lambda s: (y(s) + hi[0], self.bulge(s, y(s)) + hi[1]), skip=True)
        for g, p in self.G:
            for k in range(10):
                s = g + k * p / 10
                if not self.seen(s, 1): continue
                P = self.profile(s)
                if k == 0:
                    for q in (-.3, .3): self.bar("Fin", s + q, .26, P, -.4, .85)
                elif k == 5: self.bar("Fin", s, .26, P, -.4, .6)
                else: self.bar("Fin", s, .11, P, -.4, .42)
        keep, self.hidden = self.hidden, (lambda x, z: keep(x, z) or under_canopy(x, z))
        # roof rim: thin outer lip, wide pale top, inner upstand down to the terrace
        self.sweep("Rim", S, [(-.4, -.8), (.75, -.75), (1.2, -.45), (1.2, -.12), (.95, .12), (-1.0, .2), (-1.05, -.35)], skip=True); self.inner(S)
        ring = [self.plan(s, -.3) for s in S]; m.flat("Paving", ring, DECK); self.hidden = keep

    def inner(self, S):
        """Back of the rim: slatted screen where it stands high above the terrace, propped by V-struts."""
        for a, b in zip(S, S[1:] + [S[0] + self.P]):
            if not self.seen(a) and not self.seen(b): continue
            ya, yb = max(DECK + .02, self.top(a) - .35), max(DECK + .02, self.top(b) - .35); m.quad("Louvre", self.pt(b, DECK, -1.05), self.pt(b, yb, -1.05), self.pt(a, ya, -1.05), self.pt(a, DECK, -1.05))
            k = int((min(ya, yb) - DECK) / .55)
            for i in range(k): y = DECK + .3 + i * .55; m.quad("Frame", self.pt(b, y, -1.12), self.pt(b, y + .2, -1.12), self.pt(a, y + .2, -1.12), self.pt(a, y, -1.12))

    def lip(self, s0, length, width=.9):
        """The roof edge turning down round the end of the road face and running back as the soffit line (one rounded ribbon)."""
        R = 6.0; T = self.top; yt, yb = T(s0) + .14, S0 + .15; path = []
        path += [(s0 + R + (length - R) * (1 - i / 5), None, (0, 1)) for i in range(6)]
        path += [(s0 + R - R * sin(a), yt - R + R * cos(a), (-sin(a), cos(a))) for a in (pi / 2 * i / 7 for i in range(1, 8))]
        path += [(s0, yt - R + (yb + 2 * R - yt) * i / 5, (-1, 0)) for i in range(1, 5)]
        path += [(s0 + R - R * cos(a), yb + R - R * sin(a), (-cos(a), -sin(a))) for a in (pi / 2 * i / 7 for i in range(0, 8))]
        path += [(s0 + R + (length - R) * i / 5, yb, (0, -1)) for i in range(1, 6)]
        rows = []
        for j, (s, y, n) in enumerate(path):
            w = width * min(1, .25 + (len(path) - 1 - j) / 5, .25 + j / 5)
            y = T(s) + .14 if y is None else y; e = self.bulge(s, min(max(y, S0 + .1), T(s) - .8)); k = w / width; f = .8 + .75 * min(1, max(0, (k - .25) / .6))
            rows.append([self.pt(s - n[0] * w * a, y - n[1] * w * a, e + d if d < 0 else max(e + d, min(1.38, f - .1))) for a, d in ((1, -.4), (1, f - .35), (.8, f), (.2, f), (0, f - .35), (0, -.4))])
        m.surface("Rim", rows, flip=True)
        A, B = rows[0], rows[-1]
        for i in range(1, 5): m.tri("Rim", A[0], A[i], A[i + 1]); m.tri("Rim", B[0], B[i + 1], B[i])

    def struts(self, L):
        for s, w in L:
            a = self.pt(s, DECK + .5, -6.5); m.block("Paving", a[0] - .52, a[0] + .52, DECK, DECK + .62, a[2] - .52, a[2] + .52)
            for d in (-w, w): m.beam("Rim", a, self.pt(s + d, self.top(s + d) - .9, -1.1), .26, caps=False)


in_tower = lambda x, z: -69.5 < x < -36 and 73 < z < 126
under_canopy = lambda x, z: -95.6 < x < -60.6 and 41 < z < 73.8 or -95.6 < x < -69 and 73 < z < 103
in_atrium = lambda x, z: -95 < x < -70.5 and 74.2 < z < 101.6
B = Wing(-136.88, -94.48, 15.1, 111.5, (9, 4, 9, 4), lambda x, z: 4.8 * smooth((-98 - x) / 34) * smooth((z - 45) / 60) - .9 * smooth((z - 85) / 20) * smooth((x + 112) / 14), in_atrium)
A = Wing(-71.95, -3.35, 67.25, 107.25, (4, 7, 4, 7), lambda x, z: 5.4 * smooth((x + 58) / 50) ** 1.2, lambda x, z: in_tower(x, z) or in_atrium(x, z))
B.build(); A.build(); B.lip(B.start[0] + B.st[0] + B.arc * .62, 30); A.lip(A.start[0] + A.st[0] + A.arc * .43, 26, 1.7)
A.struts([(A.start[0] + 8, 2.6), (A.start[0] + 18, 2.6), (A.start[3] + 38, 2.8), (A.start[3] + 26, 2.8), (A.start[3] + A.st[3] + A.arc / 2, 2.4)]); B.struts([(B.start[2] + 6, 2.8), (B.start[1] + 21, 2.8), (B.start[1] + B.st[1] + B.arc / 2, 2.4), (B.start[2] + 13, 2.8)])


# ---- atrium ------------------------------------------------------------------------------------------------------------------
def doors(e, t, y, n, w=3.4):
    for j in range(n):
        c = t + (j - (n - 1) / 2) * (w + .3); m.panel("Seal", e, c - w / 2, c + w / 2, y, y + 3.2, .05)
        for u in (-w / 2, 0, w / 2): m.fin("Rim", e, c + u, .13, y, y + 3.3, 0, .2)
        m.rib("Rim", e, c - w / 2, c + w / 2, y + 3.2, y + 3.4, 0, .24, "ftb")
        for u in (-.25, .25): m.fin("Rim", e, c + u, .06, y + .8, y + 1.9, .2, .28)


def atrium():
    X0, X1 = -95.6, -70.4; plaza = Edge((X0, 73.4), (X1, 73.4)); road = Edge((X1, 102.4), (X0, 102.4)); plaza = plaza if plaza.n[1] < 0 else plaza.flip(); road = road if road.n[1] > 0 else road.flip(); L = plaza.L; c = L / 2
    for e, levels, (y0, y1), rows in ((plaza, (-3, .3, 3.2, 6.3, 8.6, 10.9, 13.2, 15.5, 17.8, 20.1, 22.4, 24.7, 27, 29.3), (31.8, 37.6), 2), (road, (-3, .3, 3.2, 6.2, 9.3, 11.9, 14.1, 16.3, 18.4, 20.4, 22.5, 24.8), (26.7, 35.6), 3)):
        m.panel("Glass", e, 0, L, -7, y0, 0)
        for y in levels: m.rib("Seal", e, 0, L, y - .09, y + .09, 0, .3 if e is road else .2, "ftb")
        for t in bays(L, 2.3)[1:-1]: m.panel("Seal", e, t - .035, t + .035, -7, y0, .06)
        prof = [(y0 + (y1 - y0) * k / 4, .35 + .75 * (k / 4) ** 2.4) for k in range(5)]                     # sign panel, curving out toward the top
        for (a, da), (b, db) in zip(prof, prof[1:]): m.quad("Panel", e.at(0, a, da), e.at(0, b, db), e.at(L, b, db), e.at(L, a, da))
        m.quad("Soffit", e.at(0, y0, 0), e.at(0, y0, .35), e.at(L, y0, .35), e.at(L, y0, 0)); m.rib("Rim", e, 0, L, y1, y1 + .35, -.6, 1.35, "ftb")
        for j in range(1, rows): y = y0 + (y1 - y0) * j / rows; d = float(np.interp(y, *zip(*prof))); m.rib("Seal", e, 0, L, y - .035, y + .035, d - .05, d + .05, "f")
        for t in bays(L, 2.8)[1:-1]:
            for (a, da), (b, db) in zip(prof, prof[1:]): m.quad("Seal", e.at(t - .035, a, da + .05), e.at(t - .035, b, db + .05), e.at(t + .035, b, db + .05), e.at(t + .035, a, da + .05))
    # wheat ear and name: road side X -86..-71.5, Y 29-31; entrance side Y 33-36.4
    t = lambda e, x: (x - e.p[0]) * e.u[0]
    wheat(m, "Sign", road, t(road, -84.9), 30.3, 3.6, .72); m.sign(road, t(road, -77.4), 30.1, .78, 11.6, 2.1, "Ziraat Bankası", (44, 48, 52))
    wheat(m, "White", plaza, t(plaza, -76.4), 34.8, 4, .74); m.sign(plaza, t(plaza, -84.2), 34.7, .85, 12.4, 2.1, "Ziraat Bankası", (244, 240, 228), glow=True)
    doors(plaza, c, 0, 3); doors(road, c, -7, 3); m.rib("Rim", plaza, 1, L - 1, 5.6, 5.9, 0, 3.2, "flrtb"); m.rib("Pale", plaza, 1.3, L - 1.3, 5.9, 5.96, .2, 3, "t")
    # roof: paving with the pale-blue rounded glass roof
    m.flat("Paving", rect(X0, X1, 73, 103), DECK - .02); r = fillet(rect(-91, -76.5, 78, 99.5), 3, 5); m.moulding("Rim", r, [(.35, DECK - .1), (.35, DECK + .55), (0, DECK + .7), (0, DECK + .6)]); m.flat("Pale", r, DECK + .62)
    for x in (-87.4, -83.75, -80.1): m.block("Rim", x - .06, x + .06, DECK + .62, DECK + .72, 78, 99.5)
    for i in range(1, 6): z = 78 + 21.5 * i / 6; m.block("Rim", -91, -76.5, DECK + .62, DECK + .7, z - .05, z + .05)


def canopy():
    """Concave ribbon from B's east edge into A's north edge, with a rounded triangular coffer of glass squares over the entrance."""
    P = bezier((-94.48, 40), (-94.48, 63.6), (-86, 67.25), (-59, 67.25), 26); y0, y1 = 36.6, 38.0
    ring = ccw(P + [(-59, 73.5), (-95.4, 73.5), (-95.4, 40)]); hole = fillet([(-93.2, 60.6), (-93.2, 71.6), (-75.5, 71.6)], 1.7, 4)
    m.flat("Soffit", ring, y0, False, [hole]); m.flat("Paving", ring, DECK - .06, True, [hole]); m.wall("Soffit", hole, y0, y1 + .4, inward=True); m.flat("Pale", hole, y1 + .42); m.flat("Pale", hole, y1 - .2, False)
    n = Edge(P[10], P[11]).n; Q = P if n[0] - n[1] > 0 else P[::-1]                                       # outside on the right
    m.moulding("Rim", Q, [(-.02, y0), (-.02, y0 - .08), (.15, y0 - .06), (.5, y0 + .5), (.5, y0 + .75), (.95, y0 + .85), (1.25, y1 - .25), (1.25, y1), (.95, y1 + .2), (-1.1, y1 + .25), (-1.1, DECK - .06)], closed=False)
    inside = lambda x, z: x > -93 and z < 71.4 and (x + 93.2) / 17.7 + (71.6 - z) / 11.0 < .97
    for s in (-1, 1):                                                   # diagonal lattice in the coffer
        for k in range(-8, 12):
            pts = [q for q in ((-93.2 + u, 60.6 + (k * 3.2 + s * u if s > 0 else 11 - k * 3.2 - u)) for u in (i * .25 for i in range(75))) if inside(*q)]
            if len(pts) > 3: a, b = pts[0], pts[-1]; m.beam("Soffit", (a[0], y0 + .5, a[1]), (b[0], y0 + .5, b[1]), .42, .8, False)
    for k in range(3, 24, 2):                                           # panel joints of the underside, square to the edge
        a = P[k]; e = Edge(P[k - 1], P[k + 1]); d = -1 if (e.n[0] - e.n[1]) > 0 else 1; q = (a[0] + e.n[0] * d * 4.2, a[1] + e.n[1] * d * 4.2)
        if q[1] < 73 and q[0] > -95: m.beam("Seal", (a[0], y0 - .02, a[1]), (q[0], y0 - .02, q[1]), .06, .06, False)


# ---- roof gardens ---------------------------------------------------------------------------------------------------------------
def bed(ring, h=.55, key="Green", kerb="White", top=None):
    r = ccw(ring); m.wall(kerb, r, DECK, DECK + h); m.flat(key, r, DECK + h - .02)


def shrub(x, z, r, h=1.5): m.lathe("Shrub", x, z, [(r * .5, DECK + .5), (r, DECK + .5 + h * .4), (r * .75, DECK + .5 + h * .85), (.03, DECK + .5 + h)], 6)


def garden_a():
    o = fillet(rect(-31.8, -25.2, 73.1, 86.6), 1.4, 4); bed(o, 1.0, "Green"); lens = [(-31.0, 84.6)] + [(-31 + 5.1 * sin(a), 75.2 + 9.4 * cos(a)) for a in (pi / 2 * k / 7 for k in range(1, 8))]; lens = [(-26.0, 75.2)] + [(-26 - 5 * sin(a), 75.2 + 9.6 * (1 - cos(a))) for a in (pi / 2 * k / 8 for k in range(1, 9))] + [(-29.4, 84.8), (-27.2, 82.4), (-26.1, 79)]
    q = ccw(lens); m.wall("White", q, DECK + .9, DECK + 1.22); m.flat("Pale", q, DECK + 1.2)
    for z0 in (90, 75.4):                                               # stair wells down to the podium
        m.block("White", -20.4, -18.1, DECK, DECK + 2.3, z0, z0 + 2.6); w = rect(-18.1, -8.2, z0, z0 + 2.6); m.wall("White", w, DECK, DECK + 1); m.flat("Seal", w, DECK + .55); m.block("White", -17.6, -9.6, DECK + .5, DECK + 1.05, z0 + 1.15, z0 + 1.45)
    for i in range(4):                                                  # stripes of planting and white pebble
        z = 81.8 + i * 1.35; bed(rect(-19, -9.4, z, z + 1.0), .45, "Green" if i % 2 else "Shrub"); m.block("White", -18.9, -9.5, DECK, DECK + .16, z + 1.0, z + 1.35)
    for x0, x1, z0, z1 in ((-23, -19.8, 81.8, 87.2), (-35, -33.4, 82, 87.2), (-35, -33.4, 74.5, 80), (-33, -23.8, 89.4, 91.4), (-20.6, -9.4, 72.2, 73.2), (-20.6, -9.6, 69.3, 71.2), (-41, -35, 72.2, 73.2), (-41.5, -35.5, 69.3, 71), (-54, -44, 69.2, 70.6), (-33, -22, 94.4, 104.4)): bed(rect(x0, x1, z0, z1))
    for x, z in ((-21.4, 85.6), (-21.4, 83), (-34.2, 86), (-34.2, 78.6), (-34.2, 75.6), (-31.6, 90.4), (-28.4, 90.4), (-25.2, 90.4), (-19, 76.6), (-24.4, 97), (-24.4, 102), (-30.6, 97), (-30.6, 102)): shrub(x, z, .95)
    m.block("White", -31, -24, DECK + .5, DECK + .62, 98.6, 100.2); q = rect(-19.6, -7.6, 95.4, 104); m.wall("White", q, DECK, DECK + 1.6); m.flat("Seal", q, DECK + .9)                      # louvred plant bay
    for i in range(16): z = 95.8 + i * .5; m.beam("Louvre", (-19.6, DECK + 1.45, z), (-7.6, DECK + 1.45, z), .16, .28, False)


def garden_b():
    for s in (-1, 1):                                                   # two fans of lens-shaped beds at the road end
        for i in range(4):
            a = radians(s * (14 + i * 20)); cx, cz = -115.5 + sin(a) * 6.5 + s * 4.5, 84.5 + cos(a) * 3 + i * -.2; L = 11.5 - i * 1.4; P = [(u * L, w * .95 * sin(pi * u)) for u, w in [(k / 8, 1) for k in range(9)] + [(1 - k / 8, -1) for k in range(1, 8)]]
            bed(ccw([(cx + sin(a) * u + cos(a) * v, cz + cos(a) * u - sin(a) * v) for u, v in P]), .55); shrub(cx + sin(a) * L * .55, cz + cos(a) * L * .55, .8)
    bed(rect(-128, -103, 106.4, 108), .6, "Shrub"); bed(rect(-133.6, -132.4, 82, 100), .6, "Shrub"); bed(rect(-125.5, -106, 17, 18.2), .5)
    c = circle(-115.5, 81, 1.8, 14); m.wall("White", c, DECK, DECK + .6); m.flat("Pale", c, DECK + .58)


def branch_door():
    """Bank branch entrance on the spine, one bay west of the corner."""
    e = Edge((-121, 15.38), (-101, 15.38)); e = e if e.n[1] < 0 else e.flip(); t = (-110.8 - e.p[0]) * e.u[0]; doors(e, t, 0, 1, 3.6); m.rib("Rim", e, t - 2.6, t + 2.6, 3.7, 3.95, 0, 1.9, "flrtb"); m.sign(e, t, 5.0, 1.0, 7.5, 1.1, "Ziraat Bankası", (240, 238, 230), glow=True)


atrium(); canopy(); garden_a(); garden_b(); branch_door()
for w in (A, B): x0, x1, z0, z1 = w.b; m.collider(fillet(rect(x0, x1, z0, z1), 6, 2), -7, DECK)
m.collider(rect(-95.6, -70.4, 73.4, 102.4), -7, DECK)
if __name__ == "__main__": m.export()
