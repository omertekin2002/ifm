"""Ziraat ring-road gate: thin raw-concrete ribbon arch 35 m wide, C-shaped gatehouse with near-black glass, booms, flagpoles, bollards, slat fence.
Measured in notes/sw-east.md section 1 and 3 (feet X -99.2 and -64, front lip Z 157.7, gatehouse X -85..-78, fence line Z 145.3)."""
from ornament import *
from flags import cloth

m = Model("ZiraatGate"); G = -6.95
for k, *v in (("Concrete", "Concrete", (158, 153, 142), 0, 0, 40), ("Streak", "Concrete", (144, 138, 126), 0, 0, 40), ("Black", "Glass", (28, 32, 36), .2), ("Seal", "Metal", (40, 43, 46)), ("Steel", "Metal", (190, 194, 196), .15), ("Slab", "Slate", (92, 94, 98)),
              ("White", "SmoothPlastic", (234, 234, 230)), ("Red", "SmoothPlastic", (196, 40, 40)), ("Grey", "Metal", (120, 124, 128)), ("Timber", "WoodPlanks", (120, 88, 62)), ("Pale", "Metal", (190, 190, 185)), ("Cream", "Metal", (184, 180, 168)), ("Pipe", "Metal", (214, 160, 40)), ("Green", "Metal", (38, 92, 62))): m.mat(k, *v)


def arch():
    """The shell rolls from upright plates at the feet to a flat crown; its front lip leans out over the road and stands higher than the back."""
    back = spline([(-99.0, G - .4), (-99.5, -5.4), (-98.6, -3.9), (-95.8, -2.9), (-90.5, -1.4), (-84.5, -.6), (-78.2, -.2), (-72.4, -.6), (-67.6, -1.6), (-64.2, -3.2), (-63.0, -5.0), (-63.5, G - .4)], 4)
    front = spline([(-98.8, G - .4), (-99.4, -5.1), (-98.6, -3.4), (-95.8, -2.0), (-90.4, -.8), (-84.4, 0), (-78, .4), (-72.2, 0), (-67.6, -1.1), (-64.4, -2.9), (-63.4, -4.8), (-63.9, G - .4)], 4); n = len(back); V = 7
    def sheet(lift):
        rows = []
        for i in range(n):
            f = sin(pi * min(1, max(0, i / (n - 1)))) ** 1.7; zb, zf = 147.8 + 4.2 * f, 153.9 + 3.4 * f; a, b = np.array(back[i]), np.array(front[i]); j, k = min(i + 1, n - 1), max(i - 1, 0); row = []
            for v in range(V):
                t = v / (V - 1); p = a + (b - a) * t ** 1.5; q = np.array(back[j]) * (1 - t) + np.array(front[j]) * t - np.array(back[k]) * (1 - t) - np.array(front[k]) * t; nx, ny = -q[1], q[0]; l = hypot(nx, ny); row.append((p[0] + nx / l * lift, p[1] + ny / l * lift, zb + (zf - zb) * t))
            rows.append(row)
        return rows
    up, dn = sheet(.22), sheet(-.22)
    for i in range(n - 1):
        for v in range(V - 1):
            m.quad("Concrete", up[i][v], up[i][v + 1], up[i + 1][v + 1], up[i + 1][v]); m.quad("Concrete", dn[i][v], dn[i + 1][v], dn[i + 1][v + 1], dn[i][v + 1])
        m.quad("Concrete", up[i][V - 1], dn[i][V - 1], dn[i + 1][V - 1], up[i + 1][V - 1]); m.quad("Concrete", up[i][0], up[i + 1][0], dn[i + 1][0], dn[i][0])
    g = random.Random(4); hi, lo = sheet(.3), sheet(-.3); at = lambda R, u, v: tuple(np.array(R[int(u)][int(v)]) * (1 - u % 1) * (1 - v % 1) + np.array(R[min(int(u) + 1, n - 1)][int(v)]) * (u % 1) * (1 - v % 1) + np.array(R[int(u)][min(int(v) + 1, V - 1)]) * (1 - u % 1) * (v % 1) + np.array(R[min(int(u) + 1, n - 1)][min(int(v) + 1, V - 1)]) * (u % 1) * (v % 1))
    for R, up_ in ((hi, True), (lo, False)):                                # weathering: narrow darker runs across the shell, starting at the lip
        for _ in range(46 if up_ else 60):
            u, w, b = g.uniform(1, n - 2.5), g.uniform(.04, .16), g.uniform(1.2, 4.6); c = 5.9; k = [at(R, u, c), at(R, u + w, c), at(R, u + w * .7, c - b), at(R, u + w * .3, c - b)]; m.quad("Streak", *(k if up_ else k[::-1]))
    for x0, x1 in ((-100.2, -98.7), (-64.4, -63.0)): m.collider(rect(x0, x1, 148.6, 154.8), G, -2.5)


def gatehouse():
    """C lying on its back: the shell rises from the ground on the west side and runs over as a flat roof tongue to the east."""
    z0, z1 = 150.6, 155.5; T = .32; H = G + 4.9
    out = [(-82.6, G), (-83.6, G), (-85.2, G + .9), (-85.8, G + 2.3), (-85.3, G + 3.8), (-83.9, G + 4.7), (-81.8, H), (-77.2, H - .05)]; out = spline(out[1:], 3); out = [(-82.6, G)] + out
    n = len(out); inn = []
    for i, p in enumerate(out):
        a, b = out[max(i - 1, 0)], out[min(i + 1, n - 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = hypot(dx, dy); inn.append((p[0] + dy / l * T, p[1] - dx / l * T))
    for (a, b), (c, d) in zip(zip(out, out[1:]), zip(inn, inn[1:])):
        P = lambda p, z: (p[0], p[1], z); m.quad("Concrete", P(a, z1), P(b, z1), P(b, z0), P(a, z0)); m.quad("Streak", P(c, z0), P(d, z0), P(d, z1), P(c, z1)); m.quad("Concrete", P(a, z1), P(c, z1), P(d, z1), P(b, z1)); m.quad("Concrete", P(b, z0), P(d, z0), P(c, z0), P(a, z0))
    a, c = out[-1], inn[-1]; m.quad("Concrete", (a[0], a[1], z1), (c[0], c[1], z1), (c[0], c[1], z0), (a[0], a[1], z0))
    prof = [p for p in inn if p[1] > G + .1]; ring = [(-78.6, G + .05)] + prof[:-1] + [(-78.6, H - T)]
    for z, s in ((z1 - .5, 1), (z0 + .5, -1)):                               # black glass, three by three
        pts = [(x, y, z) for x, y in ring]; v = np.array(ring, float)
        for i, j, k in __import__("mapbox_earcut").triangulate_float64(v, np.array([len(ring)], dtype=np.uint32)).reshape(-1, 3):
            q = (pts[i], pts[j], pts[k]); w = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[2]; m.tri("Black", *(q if w * s > 0 else q[::-1]))
        e = Edge((-78.6, z), (-85, z)); e = e if e.n[1] * s > 0 else e.flip(); tt = lambda x: (x - e.p[0]) * e.u[0]
        for x in (-80.3, -82.6): m.fin("Seal", e, tt(x), .08, G, H - T, 0, .07)
        for y in (G + 1.6, G + 3.2): m.rib("Seal", e, *sorted((tt(-78.6), tt(-85.1))), y - .04, y + .04, 0, .07, "ftb")
    e = Edge((-78.6, z1 - .5), (-78.6, z0 + .5)); e = e if e.n[0] > 0 else e.flip(); m.panel("Black", e, 0, e.L, G, H - T, 0)
    for t in (0, 1.3, 2.6, e.L): m.fin("Seal", e, min(max(t, .04), e.L - .04), .08, G, H - T, 0, .07)
    m.rib("Seal", e, 1.3, 2.6, G + 2.3, G + 2.4, 0, .08, "ftb"); m.fin("Steel", e, 1.5, .05, G + .8, G + 1.6, .07, .15); m.collider(rect(-85.6, -78, z0, z1), G, H)


def boom(x, z, s, L):
    m.block("Grey", x - .2, x + .2, G, G + 1.1, z - .2, z + .2); n = 6
    for i in range(n): a, b = sorted((x + s * (.2 + L * i / n), x + s * (.2 + L * (i + 1) / n))); m.block("Red" if i in (2, 4) else "White", a, b, G + .92, G + 1.02, z - .04, z + .04, True)


def bollard(x, z): m.lathe("White", x, z, [(.11, G), (.11, G + .78)], 7); m.lathe("Red", x, z, [(.115, G + .78), (.115, G + .95), (.02, G + 1)], 7)


def fence(p, q, skip=()):
    """Free-standing vertical fins 2.1 m high every 0.37 m, turned 35 degrees: timber on one side, pale grey on the other."""
    L = hypot(q[0] - p[0], q[1] - p[1]); n = round(L / .37); u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); a = atan2(u[1], u[0]) + radians(55); c, s = cos(a), sin(a)
    for i in range(n + 1):
        x, z = p[0] + u[0] * i * L / n, p[1] + u[1] * i * L / n
        if any(a0 < x < a1 for a0, a1 in skip): continue
        P = [(x + c * a1 - s * b1, z + s * a1 + c * b1) for a1, b1 in ((-.125, -.05), (.125, -.05), (.125, .05), (-.125, .05))]; r = ccw(P)
        for g, h in zip(r, r[1:] + r[:1]):
            m.quad("Timber" if (h[1] - g[1]) * -s + (h[0] - g[0]) * -c < -.1 else "Pale", (g[0], G, g[1]), (g[0], G + 2.1, g[1]), (h[0], G + 2.1, h[1]), (h[0], G, h[1]))
        m.tri("Pale", *((x_, G + 2.1, z_) for x_, z_ in (r[0], r[3], r[1]))); m.tri("Pale", *((x_, G + 2.1, z_) for x_, z_ in (r[1], r[3], r[2])))


arch(); gatehouse()
boom(-86.6, 153, -1, 5.2); boom(-76.2, 153, 1, 5.2); boom(-86.6, 149.6, -1, 5.2)
for x, z in ((-87.6, 156.4), (-75.4, 156.4)): m.block("Grey", x - .2, x + .2, G, G + 1.3, z - .15, z + .15); m.block("Seal", x - .24, x + .24, G + .9, G + 1.2, z - .19, z + .19)
m.block("Grey", -74.6, -74, G, G + 2.4, 149.4, 149.7)
apron = [(-64, 158.6)] + [(-64 + 5.5 * sin(a), 153.1 + 5.5 * cos(a)) for a in (pi * k / 10 for k in range(1, 10))] + [(-64, 147.6)]
m.prism("Slab", ccw(apron), G - .1, G + .05); m.prism("Slab", rect(-87, -76, 149.4, 157.4), G - .1, G + .04)
for x, h, f in ((-63.4, 11.6, "Turkey"), (-61.9, 15.4, "Turkey"), (-60.4, 11.6, "Ziraat")):
    cloth(m, x, 157.2, G + h - .2, f, 1.65 if h < 12 else 2.1); m.lathe("Steel", x, 157.2, [(.16, G), (.16, G + .3), (.075, G + .35), (.045, G + h), (.09, G + h), (.09, G + h + .15), (.01, G + h + .2)], 8)
for i in range(14): bollard(-98 + i * 2.55, 146.9)
for i in range(3): bollard(-101 - i * .1, 150 + i * 2)
fence((-136.8, 145.3), (-101.2, 145.3), ((-116.4, -106.6),)); fence((-61.5, 144.4), (-37, 143)); fence((-37, 143), (9, 145))
# gas station on the verge: cream cabinet, green frame with yellow pipes, black mesh fence
m.prism("Cream", rect(-115.4, -111.9, 146.2, 149.4), G, G + 2.95); m.prism("Cream", rect(-115.55, -111.75, 146.05, 149.55), G + 2.9, G + 3.1)
for x in (-110.9, -108.4):
    for z in (146.6, 149): m.block("Green", x - .06, x + .06, G, G + 2.3, z - .06, z + .06)
for z in (146.6, 149): m.block("Green", -110.9, -108.4, G + 2.2, G + 2.34, z - .06, z + .06, True)
m.tube("Pipe", [(-110.3, G, 147.8), (-110.3, G + 1.4, 147.8), (-109.9, G + 1.7, 147.8), (-109.3, G + 1.7, 147.8), (-108.9, G + 1.4, 147.8), (-108.9, G, 147.8)], .16, 7)
F = rect(-116.2, -107.2, 145.4, 152)
for e in edges(F):
    for t in bays(e.L, 2.4): m.fin("Seal", e, min(max(t, .05), e.L - .05), .08, G, G + 2.4, -.04, .04, "tk")
    for i in range(7): y = G + .1 + i * .37; m.panel("Seal", e, 0, e.L, y, y + .02, 0); m.panel("Seal", e.flip(), 0, e.L, y, y + .02, 0)
    for t in bays(e.L, .3): m.panel("Seal", e, max(0, t - .008), min(e.L, t + .008), G + .1, G + 2.35, .01)
if __name__ == "__main__": m.export()
