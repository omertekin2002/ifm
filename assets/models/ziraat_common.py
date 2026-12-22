"""Shared parts of the Ziraat towers: two rounded halves that slide past one another at mid-depth, flare upward and end in tilted rims.
Plan and flare come from assets/blender/ziraat.py (they match the photos); levels, rims, blades and roofs from notes/rebuild-spec.md 1d and the drone frames.

Every wall point is pt(i, y, e): i = position on the half outline (from the step on +X round the +Z end to the step on -X), y = level,
e = offset outward. The other half is the same thing turned by 180 degrees (s = -1).

The joint (photo-archdaily-towers-podium-daytime-full-height, drone-19, sw-west-10): on each long face one half stands 3.5 m in front of the other
(measured in sw-west-10: the dark strip beside the fin is the return wall plus its equally wide mirror image in the glass next to it).
The front sheet (outline positions 0-4) carries three pale blades per storey and ends in a slim pale fin; behind the fin a dark glazed wall with
fine horizontal slats runs back to the other half, which starts there as flush glass with plain floor bands. The glass is the same everywhere: the
bright stripes of the front sheet in sw-west-10 are glass that mirrors the sky between dark blade undersides, not pale metal."""
from ornament import *


SHADE = (0, 1, 1, 0, -1, 0, 1, 0, -1, -1, 0)                               # the panes beside the joint mirror its dark wall: three panes, one more or less from storey to storey


def palette(m):
    for k, *v in (("Glass", "Glass", (88, 108, 118), .2, 0, 30), ("Blade", "Metal", (192, 196, 198), .12, 0, 30), ("Edge", "Metal", (158, 163, 167), .1, 0, 30), ("Spandrel", "Metal", (84, 94, 102), .06, 0, 30), ("Rim", "Metal", (186, 196, 203), .1, 0, 30),
                  ("Louvre", "Metal", (120, 130, 138), .05), ("Dark", "Metal", (48, 54, 60)), ("Paving", "Limestone", (212, 206, 194)), ("Plant", "Metal", (206, 210, 212)), ("Duct", "Metal", (150, 156, 160)),
                  ("Green", "Grass", (92, 116, 66)), ("Wood", "WoodPlanks", (134, 92, 62)), ("Disc", "Glass", (104, 128, 148), .2), ("Red", "SmoothPlastic", (204, 40, 48)), ("Gold", "Neon", (255, 206, 120)), ("Clear", "Glass", (168, 188, 194), .15, .4),
                  # the joint and the front sheet
                  ("SeamGlass", "Glass", (46, 56, 64), .08), ("SeamSlat", "Metal", (78, 88, 95)), ("SeamEdge", "Metal", (166, 171, 174), .08),
                  ("SeamShade", "Glass", (123, 138, 152), .18, 0, 30), ("SheetBlade", "Metal", (178, 180, 179), .08, 0, 30), ("SheetBand", "Metal", (126, 131, 134), .05, 0, 30)):
        m.mat(k, *v)


def wheat(m, key, e, t, y, h, d, flip=1):
    """The bank's wheat ear: two columns of slanting grains and a split tip, h metres tall, centred at t, y."""
    w = h * .23; g = h / 4.6
    def shape(p):
        p = [e.at(t + flip * a, y + b, d) for a, b in p]; n = np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])); p = p if n[0] * e.n[0] + n[2] * e.n[1] > 0 else p[::-1]
        for i in range(1, len(p) - 1): m.tri(key, p[0], p[i], p[i + 1])
    for s in (-1, 1):
        for k in range(3):
            b = -h / 2 + k * g * 1.22 + (0 if s < 0 else 0); a = .06 * h
            shape([(s * a, b), (s * w * .8, b + g * .45), (s * w, b + g * .75), (s * w, b + g * 1.42), (s * a, b + g * .95)])
        b = -h / 2 + 3 * g * 1.22; shape([(s * .05 * h, b), (s * w * .72, b + g * .4), (s * w * .72, b + g * .95), (s * .05 * h, b + g * .5)])


class Tower:
    def __init__(self, name, origin, low, high, floor, y0):
        """low / high = rim top at the step and at the outer end; floor = roof deck; y0 = first level that can be seen."""
        self.m = Model(name); palette(self.m); self.o, self.low, self.high, self.floor, self.y0 = origin, low, high, floor, y0
        self.levels = [.4, 6.4, 12.2] + [12.2 + 4.5 * k for k in range(1, 60) if 12.2 + 4.5 * k <= high - 6]
        self.H = high - 5.6; self.N = 4 + 6 + 4 + 6 + 5                    # +X side, corner, end, corner, -X side
        self.plain = [0] + list(range(4, 21)) + [25]                       # indices that matter on a straight level band

    # -- outline
    def dims(self, y):
        f = min(1.04, max(y, 0) / self.H); return 16.65 + 3.27 * f ** 1.5, 28.25 + 3.75 * f ** 1.48, 9.2 + 2.5 * f, 1.75

    def half(self, y, e=0.0):
        x, z, r, dx = self.dims(y); x0, x1 = -x + dx - e, x + dx + e; ze = z + e; R = r + e; P = [(x1, (ze - R) * i / 4) for i in range(4)]
        P += [(x1 - R + R * cos(a), ze - R + R * sin(a)) for a in (pi / 2 * k / 6 for k in range(7))]
        w = x1 - x0 - 2 * R; P += [(x1 - R - w * k / 4, ze + .8 * (1 - (k / 2 - 1) ** 2)) for k in (1, 2, 3)]
        P += [(x0 + R - R * sin(a), ze - R + R * cos(a)) for a in (pi / 2 * k / 6 for k in range(7))]
        return P + [(x0, (ze - R) * (1 - i / 5)) for i in range(1, 6)]

    def pt(self, u, y, e=0.0, s=1, H=None):
        H = H or self.half(y, e); i = min(int(u), len(H) - 2); f = u - i; a, b = H[i], H[i + 1]
        return (self.o[0] + s * (a[0] + (b[0] - a[0]) * f), y, self.o[1] + s * (a[1] + (b[1] - a[1]) * f))

    def rim(self, u):
        """(top, underside) of the rim above outline position u."""
        z = self.pt(u, self.H, 0)[2] - self.o[1]; f = min(1, max(0, z / (self.dims(self.H)[1] - 1))); k = f ** 1.3 * (1.0 - .0 * f)
        a, b = self.low + (self.high - self.low) * k, self.low - 2.4 + (self.high - self.low - 4.2) * k
        if u > 21: c = min(1, (u - 21) / 4); c = c * c * (3 - 2 * c); a, b = a + (self.low - 2.5 - a) * c, b + (self.low - 2.95 - b) * c       # behind the joint the rim starts as a thin point
        return a, b

    # -- skins between two offsets; idx = outline positions
    def skin(self, key, idx, a, b, s, inward=False):
        """a, b = functions u -> (y, e): lower and upper edge."""
        A = [self.pt(u, *a(u), s) for u in idx]; B = [self.pt(u, *b(u), s) for u in idx]
        for i in range(len(idx) - 1):
            if max(B[i][1] - A[i][1], B[i + 1][1] - A[i + 1][1]) < 1e-4 and abs(a(idx[i])[1] - b(idx[i])[1]) < 1e-4: continue
            q = (A[i], B[i], B[i + 1], A[i + 1]); self.m.quad(key, *(q[::-1] if inward else q))

    def cut(self, y, lo=0.0, hi=25.0, margin=.25):
        """Part of [lo, hi] where the façade still exists at level y (below the tilted rim)."""
        f = lambda u: self.rim(u)[1] - margin - y
        def edge(a, b):
            for _ in range(24):
                c = (a + b) / 2; a, b = (c, b) if f(c) < 0 else (a, c)
            return b
        if f(12) <= 0: return None
        return (lo if f(lo) > 0 else edge(lo, 12)), (hi if f(hi) > 0 else edge(hi, 12))

    def band(self, key, y, h, d0, d1, s, lo, hi, faces="tfb", caps=True):
        idx = [lo] + [i for i in self.plain if lo + .02 < i < hi - .02] + [hi]
        D = d1 if callable(d1) else lambda u: d1; d = lambda u: d0          # the depth d1 may change along the outline
        low = "Edge" if key == "Blade" else key
        if "b" in faces: self._ring("Edge" if "Blade" in key else key, idx, y, d, y, D, s)       # undersides are always in shade
        if "f" in faces: self.skin(low, idx, lambda u: (y, D(u)), lambda u: (y + h, D(u)), s)
        if "t" in faces: self._ring(key, idx, y + h, D, y + h, d, s)
        if caps:
            for u, w in ((lo, 1), (hi, -1)):
                q = [self.pt(u, y, d0, s), self.pt(u, y + h, d0, s), self.pt(u, y + h, D(u), s), self.pt(u, y, D(u), s)]; self.m.quad(low, *(q if w > 0 else q[::-1]))

    def _ring(self, key, idx, ya, da, yb, db, s):
        A = [self.pt(u, ya, da(u), s) for u in idx]; B = [self.pt(u, yb, db(u), s) for u in idx]
        for i in range(len(idx) - 1): self.m.quad(key, A[i], B[i], B[i + 1], A[i + 1])

    # -- the body
    def body(self, ground):
        """ground = {s: level where the glass of that half starts}."""
        m = self.m
        for s in (1, -1):
            g0 = ground[s]; L = [g0] + [y for y in self.levels if y > g0 + .5]; full = list(range(26))
            for n, (a, b) in enumerate(zip(L, L[1:] + [None])):
                w = 24 - SHADE[n % len(SHADE)] / 3; lo = lambda u, a=a: (min(a, self.rim(u)[1]), 0); hi = lambda u, b=b: (min(b, self.rim(u)[1]) if b else self.rim(u)[1], 0)
                idx = self.plain if b and b < self.low - 4 else full
                self.skin("Glass", [u for u in idx if u < w] + [w], lo, hi, s)
                self.skin("SeamShade", [w] + [u for u in idx if u > w], lo, hi, s)
            zs = lambda y: 5 + 10 * min(1, max(0, y - 20) / self.H)         # length of the flush glass beside the step
            for y in L[1:]:
                c = self.cut(y)
                if not c: continue
                x, z, r, dx = self.dims(y); end = min(c[1], 25 - 5 * zs(y) / (z - r)) if c[1] == 25 else min(c[1], 24.2)
                a = max(c[0], .95 / ((z - r) / 4))                       # blades stop just short of the fin
                self.skin("SheetBand", [c[0]] + [i for i in self.plain if c[0] + .02 < i < c[1] - .02] + [c[1]], lambda u: (y - 1.12, .24), lambda u: (y - .06, .24), s)
                if y > 1:
                    # 1.08 m apart (daytime photo: 112 of 465 px per storey), one tone from the fin round the corner to the end; the third gets shallower and stops on the corner (sw-east-04)
                    for y0, h, d, e, k in ((y - .2, .22, .68, .24, end), (y - 1.28, .24, .84, .24, end), (y - 2.36, .22, lambda u: .76 - .4 * min(1, max(0, u - 4) / 4), 0, min(8.7, c[1]))):
                        if a < k: self.band("SheetBlade", y0, h, e, d, s, a, k)
                if c[1] - end > 1: self.band("SheetBand", y - 1.24, .12, .1, .32, s, end, c[1], "f", False); self.band("SeamEdge", y - .1, .12, .1, .34, s, end, c[1], "ft", False)
            # vertical joints every 1.5 m, in eight runs up the flare
            runs = [g0] + [y for y in (.4, 26, 52, 78, 104, 130, 156, 180, 200) if g0 + 3 < y < self.low - 8] + [None]; H0 = self.half(90); us = []
            for i in range(25):
                n = max(1, round(hypot(H0[i + 1][0] - H0[i][0], H0[i + 1][1] - H0[i][1]) / 1.5)); us += [i + k / n for k in range(n)]
            for a, b in zip(runs, runs[1:]):
                Ha, Hb = self.half(a, .13), self.half(b or self.low, .13)
                for u in us[1:]:
                    top = b or self.rim(u)[1]; Hb = Hb if b else self.half(top, .13); w = .035
                    p, q = self.pt(u, a, 0, s, Ha), self.pt(u, top, 0, s, Hb); v = self.pt(min(u + .01, 25), a, 0, s, Ha); o = self.pt(max(u - .01, 0), a, 0, s, Ha); dx, dz = v[0] - o[0], v[2] - o[2]; l = hypot(dx, dz); dx, dz = dx / l * w, dz / l * w
                    m.quad("Spandrel", (p[0] - dx, a, p[2] - dz), (q[0] - dx, top, q[2] - dz), (q[0] + dx, top, q[2] + dz), (p[0] + dx, a, p[2] + dz))
            self.seam(s, g0, L)

    def seam(self, s, g0, L):
        """End of the front sheet on the side s: dark slatted return wall, slim pale fin on its outer corner that flows into the rim."""
        m = self.m; low = self.low; W = 3.4; D = 2 * self.dims(0)[3]; back = -D - .1; bf = low - 2.4; yT = low - 3.05
        def at(y, x, z):                                                    # x from the glass line of the front sheet, z along the face (positive = front sheet)
            X, _, _, dx = self.dims(y); return (self.o[0] + s * (X + dx + x), y, self.o[1] + s * z)
        def face(key, n, *P):                                               # convex polygon of (y, x, z), turned toward the local direction n = (x, y, z)
            q = [at(*p) for p in P]; c = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); q = q if c[0] * s * n[0] + c[1] * n[1] + c[2] * s * n[2] > 0 else q[::-1]
            for i in range(1, len(q) - 1): m.tri(key, q[0], q[i], q[i + 1])
        strip = lambda key, y0, y1, z: face(key, (0, 0, -1), (y0, .6, z), (y0, back, z), (y1, back, z), (y1, .6, z))
        Y = [y for y in L if y < yT - 1.5] + [yT]
        for a, b in zip(Y, Y[1:]):
            strip("SeamGlass", a, b, -.1)
            if b - a < 2: continue
            strip("SeamSlat", b - .95, b - .05, -.26); n = max(1, round((b - a - 1) / .4))
            for k in range(n): y = a + .08 + (b - a - 1) * k / n; strip("SeamSlat", y, y + .2, -.26)
        # above the thin start of the other rim the wall stands free: it follows the rim of the front sheet and ends in a coping
        top = lambda x: low - .35 * (.75 - x) / (.75 + W); xa = -D + .7; low2 = max(low - 2.8, self.floor)
        for x0, x1, y0 in ((xa, .6, yT), (-W, xa, low - 2.8)): face("SeamGlass", (0, 0, -1), (y0, x0, -.1), (y0, x1, -.1), (top(x1) - .05, x1, -.1), (top(x0) - .05, x0, -.1))
        y = yT + .12
        while y < low - .9: x0 = xa if y < low - 2.5 else -W; face("SeamSlat", (0, 0, -1), (y, x0, -.26), (y, .6, -.26), (y + .2, .6, -.26), (y + .2, x0, -.26)); y += .4
        u, v = (top(.4), .4), (top(-W), -W); H = .24
        face("SeamEdge", (0, 1, 0), (*u, 0), (*u, -.36), (*v, -.36), (*v, 0)); face("SeamEdge", (0, 0, -1), (*u, -.36), (*v, -.36), (v[0] - H, -W, -.36), (u[0] - H, .4, -.36)); face("SeamEdge", (0, -1, 0), (u[0] - H, .4, -.36), (v[0] - H, -W, -.36), (v[0] - H, -W, -.1), (u[0] - H, .4, -.1))
        face("SeamEdge", (-1, 0, 0), (low2, -W, 0), (low2, -W, -.36), (v[0], -W, -.36), (v[0], -W, 0))
        m.flat("Paving", ccw([at(self.floor, *p)[::2] for p in ((back - .2, -.1), (-W, -.1), (-W, 0), (back - .2, 0))]), self.floor)      # deck up to the wall
        # fin: L-shaped up to the rim, then a blade with the rim's own profile
        R = 2.5; S = []
        for y in [g0 + (bf - R - g0) * k / 10 for k in range(11)] + [bf]: S.append((y, [at(y, *p)[::2] for p in ((.56, -.36), (.95, -.36), (.95, .5), (-.05, .5), (-.05, -.03), (.56, -.03))]))
        m.loft("SeamEdge", S, top=False)
        P = [(bf, .95), (low - .5, 1.17), (low, .77), (top(.4), .4)]; I = [(bf, .56), (top(.4) - H, .4), (top(.4), .4)]
        for (y0, x0), (y1, x1), n in zip(P, P[1:], ((1, 0, 0), (1, .5, 0), (0, 1, 0))): face("SeamEdge", n, (y0, x0, -.36), (y1, x1, -.36), (y1, x1, 0), (y0, x0, 0))
        face("SeamEdge", (0, 0, -1), *[(*p, -.36) for p in P + I[1::-1]])
        face("SeamEdge", (0, 0, 1), *[(*p, 0) for p in P[:3]], (low, .7, 0), (bf, .85, 0))                                   # its 2-5 cm in front of the rim
        face("SeamEdge", (-1, 0, 0), (*I[0], -.36), (*I[1], -.36), (*I[1], -.05), (*I[0], -.05))                       # toward the return wall
        # rounded inner corner in the plane of the fin: it hangs from the sloping underside of the rim and thins out into the rim's face
        X, zz, r, _ = self.dims(bf); b0, b1 = self.rim(0)[1], self.rim(1)[1]; bot = lambda z: b0 + (b1 - b0) * z / ((zz - r) / 4)
        c = [(bot(z) - R * (1 - cos(a)), z) for a, z in ((pi / 2 * k / 6, .5 + R * (1 - sin(pi / 2 * k / 6))) for k in range(7))]; out = lambda z: .95 - .06 * (z - .5) / R
        face("SeamEdge", (1, 0, 0), (bf, .95, 0), (bot(0) + .4, .95, 0), (bot(.5) + .4, .95, .5), (bf, .95, .5))
        for (ya, za), (yb, zb) in zip(c, c[1:]):
            face("SeamEdge", (1, 0, 0), (ya, out(za), za), (yb, out(zb), zb), (bot(zb) + .4, out(zb), zb), (bot(za) + .4, out(za), za)); face("SeamEdge", (0, -1, 1), (ya, out(za), za), (yb, out(zb), zb), (yb, .02, zb), (ya, .02, za))

    def patches(self, levels, ends=(1, -1)):
        """Louvred plant-room openings: two patches side by side on the round ends."""
        for y in levels:
            for s in ends:
                for u0, u1 in ((10.35, 11.55), (12.45, 13.65)):
                    idx = [u0] + [i for i in range(26) if u0 < i < u1] + [u1]; self.skin("Dark", idx, lambda u: (y + .15, .22), lambda u: (y + 3.3, .22), s)
                    for k in range(5): self.skin("Blade", idx, lambda u: (y + .35 + k * .6, .48), lambda u: (y + .6 + k * .6, .32), s)

    def logo(self, h=10.5):
        """Red wheat ear on the flush glass of both long faces, just below the rim."""
        for s in (1, -1):
            y = self.low - 4.8 - h / 2 + 1.4; u = 22.9; p, q = self.pt(u - .8, y, .42, s), self.pt(u + .8, y, .42, s); e = Edge((p[0], p[2]), (q[0], q[2])); lo, hi = self.pt(u, y - h / 2, .3, s), self.pt(u, y + h / 2, .3, s)
            tilt = ((hi[0] - lo[0]) * e.n[0] + (hi[2] - lo[2]) * e.n[1]) / h; n0 = len(self.m.tris["Red"]); wheat(self.m, "Red", e, e.L / 2, y, h, .05)
            f = lambda v: (v[0] + e.n[0] * tilt * (v[1] - y), v[1], v[2] + e.n[1] * tilt * (v[1] - y)); T = self.m.tris["Red"]
            for i in range(n0, len(T)): T[i] = tuple(f(v) for v in T[i])

    def crown(self):
        """Pale metal collar per half: outer band, wide sloping top, louvred inner wall and a glazed gap above the deck."""
        m = self.m; F = self.floor; I = list(range(26)); W = 3.4; top = lambda u: self.rim(u)[0]; bot = lambda u: self.rim(u)[1]
        sh = lambda u: top(u) - min(.5, (top(u) - bot(u)) / 2); inn = lambda u: max(F + .3, top(u) - .35); mid = lambda u: max(F + .3, top(u) - .08)      # shoulder, inner edge and middle of the rim top
        foot = lambda u: max(F + .3, top(u) - 1.1) if top(u) > F + 1.4 else F
        for s in (1, -1):
            self.skin("Rim", I, lambda u: (bot(u), 0), lambda u: (bot(u), .9), s, False); self.skin("Rim", I, lambda u: (bot(u), .9), lambda u: (sh(u), 1.15), s); self.skin("Rim", I, lambda u: (sh(u), 1.15), lambda u: (top(u), .75), s)
            self.skin("Rim", I[:22], lambda u: (top(u), .75), lambda u: (top(u) - .35, -W), s); self.skin("Rim", I[21:], lambda u: (top(u), .75), lambda u: (mid(u), -.2), s); self.skin("Rim", I[21:], lambda u: (mid(u), -.2), lambda u: (inn(u), -W), s)
            self.skin("Rim", I, lambda u: (foot(u), -W), lambda u: (inn(u), -W), s, True)
            g = lambda u: max(F + .3, min(F + 2.6, top(u) - 1.1)); self.skin("Louvre", I, lambda u: (g(u), -W + .1), lambda u: (max(F + .3, top(u) - 1.1), -W + .1), s, True)
            for k in range(9):                                          # horizontal slats on the inner wall
                yk = F + 2.9 + k * .75; J = [u for u in I if top(u) - 1.4 > yk]
                if len(J) > 2: self.skin("Blade", J, lambda u: (yk, -W - .1), lambda u: (yk + .28, -W - .02), s, True)
            self.skin("Glass", I, lambda u: (F, -.35), lambda u: (max(F + .1, g(u) + .4), -.35), s, True)
            for u in range(1, 25, 2):                                    # props below the inner edge
                if top(u) > F + 4: a, b = self.pt(u, F, -W + .3, s), self.pt(u, F + 3, -W + .5, s); m.beam("Rim", a, b, .28, caps=False)
            q = [self.pt(25, y, e, s) for y, e in ((bot(25), 0), (bot(25), .9), (sh(25), 1.15), (top(25), .75), (mid(25), -.2), (inn(25), -W), (min(bot(25), F), -W))]      # end face at the notch; the wall of seam() closes the other end
            for i in range(1, 6): m.tri("Rim", q[0], q[i], q[i + 1])
        ring = [self.pt(u, F, -.3, 1)[::2] for u in I] + [self.pt(u, F, -.3, -1)[::2] for u in I]; m.flat("Paving", ring, F)

    # -- roof furniture in local coordinates (x across, z along the tower)
    def L(self, x0, x1, z0, z1): return rect(self.o[0] + x0, self.o[0] + x1, self.o[1] + z0, self.o[1] + z1)

    def box(self, key, x0, x1, z0, z1, y0, y1): self.m.prism(key, self.L(x0, x1, z0, z1), y0, y1)

    def fan(self, x, z, r, y, h):
        m = self.m; X, Z = self.o[0] + x, self.o[1] + z; self.box("Plant", x - r - .2, x + r + .2, z - r - .2, z + r + .2, y, y + h)
        m.lathe("Plant", X, Z, [(r * 1.02, y + h), (r, y + h + .55), (r * .9, y + h + .55), (r * .88, y + h + .1)], 12); m.flat("Dark", circle(X, Z, r * .9, 12), y + h + .12)
        for k in range(3): a = k * pi / 3; m.beam("Duct", (X - cos(a) * r * .86, y + h + .3, Z - sin(a) * r * .86), (X + cos(a) * r * .86, y + h + .3, Z + sin(a) * r * .86), .22, .06, False)

    def core(self, x0, x1, z0, z1, top):
        """Pale plant house with an open top: walls, sunk deck, trusses and the façade crane."""
        m = self.m; F = self.floor; o = self.L(x0, x1, z0, z1); i = offset(o, -.7); m.wall("Plant", o, F, top); m.poly("Plant", [(x, top, z) for x, z in o], True, [[(x, top, z) for x, z in i]]); m.wall("Plant", i, top - 3, top, inward=True); m.flat("Paving", i, top - 3)
        for e in edges(o):
            for t in bays(e.L, 3)[1:-1]: m.panel("Duct", e, t - .04, t + .04, F, top, .06)
            m.panel("Duct", e, 0, e.L, F + 2.4, F + 2.48, .06)
        n = round((z1 - z0) / 4)
        for k in range(1, n): z = z0 + (z1 - z0) * k / n; self.box("Duct", x0 + .7, x1 - .7, z - .18, z + .18, top - 1, top - .6)
        for x in (x0 + 4, x1 - 4): self.box("Duct", x - .15, x + .15, z0 + .7, z1 - .7, top - .6, top - .3)
        z = (z0 + z1) / 2 + 5; self.box("Plant", x0 + 3, x1 - 3, z, z + 3.4, top - .3, top + 1.5); X, Z = self.o; m.beam("Duct", (X, top + 1.6, Z + z + 1.7), (X + 1, top + 2.3, Z + z - 9), .5)
        for k in range(3): self.box("Duct", x0 + 2 + k * 4, x0 + 5 + k * 4, z0 + 3, z0 + 8, top - 3, top - 1.2)

    def finish(self, y0):
        self.m.collider([self.pt(u, 60, 0, 1)[::2] for u in (0, 5, 7, 9, 11, 13, 15, 17, 19, 25)] + [self.pt(u, 60, 0, -1)[::2] for u in (0, 5, 7, 9, 11, 13, 15, 17, 19, 25)], y0, self.floor); self.m.export()
