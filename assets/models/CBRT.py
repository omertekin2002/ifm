"""Central Bank of the Republic of Türkiye: shaft, green crown, four lantern towers, plaza front, recessed rear, gate and fence.
Levels: notes/rebuild-spec.md 1a. Rear: notes/ne.md 8, corrected with a camera solved for the full-height photo from the north-east
(flat canopy at Y 25, centre bay 4.5 m and wings 7 m behind the tower fronts, glass cones at +-12 m of the axis, gate bays 2.75 m,
lantern needles Y 78)."""
from ornament import *

OX, OZ = -22.5, -104.5
m = Model("CBRT")
for k, *v in (("Stone", "Limestone", (200, 190, 176)), ("Inlay", "Marble", (110, 93, 77)), ("Glass", "Glass", (112, 142, 142), .2), ("CrownGlass", "Glass", (108, 144, 126), .16),
              ("Metal", "Metal", (106, 128, 115), .08), ("Rib", "Metal", (150, 163, 144), .1), ("Louvre", "Metal", (68, 88, 77), .05), ("Deep", "Metal", (44, 54, 50)), ("Soffit", "Metal", (62, 78, 72)),
              ("Terrace", "Limestone", (198, 188, 170)), ("Lawn", "Grass", (104, 124, 74)), ("Clear", "Glass", (150, 186, 176), .1, .45), ("Block", "SmoothPlastic", (222, 228, 222)), ("Plant", "Metal", (150, 154, 156)),
              ("White", "SmoothPlastic", (232, 232, 228)), ("Red", "SmoothPlastic", (200, 32, 38))): m.mat(k, *v)


# ---- helpers ------------------------------------------------------------------------------------------------------
def corners(r, cut, cx, cz, keep):
    """Square whose corners are cut only on the sides listed in keep ("N" or "S")."""
    a = [(cx - r + cut, cz - r), (cx + r - cut, cz - r), (cx + r, cz - r + cut)] if "N" in keep else [(cx + r, cz - r)]
    b = [(cx + r, cz + r - cut), (cx + r - cut, cz + r), (cx - r + cut, cz + r), (cx - r, cz + r - cut)] if "S" in keep else [(cx + r, cz + r), (cx - r, cz + r)]
    return ccw(a + b + ([(cx - r, cz - r + cut)] if "N" in keep else [(cx - r, cz - r)]))


def octo(r, cut, cx=OX, cz=OZ, rz=None):
    """Square with cut corners as a ccw ring; r = half width in X, rz in Z."""
    z = rz or r
    return ccw([(cx - r + cut, cz - z), (cx + r - cut, cz - z), (cx + r, cz - z + cut), (cx + r, cz + z - cut), (cx + r - cut, cz + z), (cx - r + cut, cz + z), (cx - r, cz + z - cut), (cx - r, cz - z + cut)])


def sides(ring):
    """Main faces by compass letter of the frame (N = -Z road, S = +Z plaza, E = +X Halk, W = -X), and the four corner cuts."""
    F, C = {}, []
    for e in edges(ring):
        nx, nz = e.n
        if abs(nx) > .98: F["E" if nx > 0 else "W"] = e
        elif abs(nz) > .98: F["S" if nz > 0 else "N"] = e
        else: C.append(e)
    return F, C


def slats(key, e, t0, t1, y0, y1, n, d0, d1, back="Louvre"):
    """Louvre bank: n tilted blades (front and underside) in front of a dark sheet."""
    if back: m.panel(back, e, t0, t1, y0, y1, d0)
    p = (y1 - y0) / n; A = e.at
    for i in range(n):
        a, b = y0 + (i + 1) * p - .04, y0 + (i + .38) * p
        m.quad(key, A(t0, b, d1), A(t0, a, d0 + .02), A(t1, a, d0 + .02), A(t1, b, d1)); m.quad(key, A(t0, b, d0), A(t0, b, d1), A(t1, b, d1), A(t1, b, d0))


def boss(key, e, t, y, d, r=.22):
    """Round metal stud."""
    o = e.at(t, y, d + r * .8); P = [[(t + cos(k * tau / 8) * r * f, y + sin(k * tau / 8) * r * f, d + r * h) for k in range(8)] for f, h in ((1, 0), (.75, .55))]
    for k in range(8):
        j = (k + 1) % 8; a, b, c, g = (e.at(*q) for q in (P[0][k], P[0][j], P[1][j], P[1][k])); m.quad(key, a, g, c, b); m.tri(key, g, o, c)


def guilloche(e, t0, t1, y0, y1, d):
    """Green cast panel: frame, upright bars and a ring in the middle."""
    m.panel("Louvre", e, t0, t1, y0, y1, d); c, y, h = (t0 + t1) / 2, (y0 + y1) / 2, y1 - y0
    m.rib("Metal", e, t0, t1, y1 - .14, y1, d, d + .14, "fb"); m.rib("Metal", e, t0, t1, y0, y0 + .14, d, d + .14, "ft")
    m.quad("Louvre", e.at(t0, y0, d - .32), e.at(t0, y0, d), e.at(t1, y0, d), e.at(t1, y0, d - .32)); m.quad("Louvre", e.at(t0, y1, d), e.at(t0, y1, d - .32), e.at(t1, y1, d - .32), e.at(t1, y1, d))
    n = 6
    for i in range(n): x = t0 + (t1 - t0) * (i + .5) / n; m.panel("Metal", e, x - .045, x + .045, y0 + .14, y1 - .14, d + .06)
    r = h * .36
    for k in range(10): a, b = k * tau / 10, (k + 1) * tau / 10; strap(m, "Rib", e, (c + cos(a) * r, y + sin(a) * r), (c + cos(b) * r, y + sin(b) * r), .11, d + .12)


def grille(e, t0, t1, y0, y1, d, key="Metal"):
    m.panel("Louvre", e, t0, t1, y0, y1, d); n = max(3, round((t1 - t0) / .3))
    for i in range(n): x = t0 + (t1 - t0) * (i + .5) / n; m.panel(key, e, x - .06, x + .06, y0, y1, d + .07)
    m.quad("Louvre", e.at(t0, y0, d - .38), e.at(t0, y0, d), e.at(t1, y0, d), e.at(t1, y0, d - .38)); m.rib(key, e, t0, t1, y1 - .12, y1, d - .38, d + .16, "ftb")


def stripe(e, t, y0, y1, w=.28, ball=False, squares=0, d=.035):
    """Inlaid brown marble line, optionally hanging from a metal ball or ending in small squares."""
    m.panel("Inlay", e, t - w / 2, t + w / 2, y0, y1, d)
    if ball: boss("Metal", e, t, y0, d, .26)
    for i in range(squares): m.panel("Inlay", e, t - .13, t + .13, y0 - .75 - i * .6, y0 - .49 - i * .6, d)


def needle(x, z, y, tip, s, n=8):
    """Swollen collars, ball and needle in one turned profile."""
    prof = [(0, .33), (.04, .51), (.12, .77), (.19, .86), (.26, .74), (.33, .36), (.39, .28), (.4, .55), (.44, .55), (.46, .29), (.59, .25), (.62, .39), (.67, .4), (.7, .23), (.92, .15), (1, .05)]
    m.lathe("Metal", x, z, [(r * s, y + f * (tip - y)) for f, r in prof], n)


def tiers(cx, cz, r, cut, y0, y1, shape, n, glass_to, ribs, lip=.28, gap=None):
    """Stepped glass pyramid: every tier is a sheet of sloping glass under a pale lip. shape = [(t, r/r0)]; above glass_to it is close metal rings."""
    f = lambda t: float(np.interp(t, [a for a, _ in shape], [b for _, b in shape]))
    ringat = lambda t, extra=0: octo(r * f(t) + extra, (r * f(t) + extra) * cut / r, cx, cz); H = y1 - y0
    T = [i / n * glass_to for i in range(n + 1)]
    for a, b in zip(T, T[1:]):
        if gap and gap[0] <= a < gap[1]: continue
        ya, yb = y0 + a * H, y0 + b * H
        lo, hi = ringat(a), ringat(b, lip * .55); m.loft("CrownGlass", [(ya, lo), (yb, hi)], top=False)
        m.moulding("Rib", hi, [(0, yb - .16), (lip, yb - .1), (lip, yb + .1), (-lip, yb + .16)])
        m.moulding("Louvre", hi, [(-.05, yb - .16 - (yb - ya) * .2), (lip * .5, yb - .16 - (yb - ya) * .16), (lip * .5, yb - .2), (0, yb - .16)])
        for e, g in zip(edges(lo), edges(hi)):
            k = max(1, round(e.L / ribs))
            for i in range(k + 1):
                s = .04; u, v = min(max(e.L * i / k, s), e.L - s), min(max(g.L * i / k, s), g.L - s)
                m.quad("Metal", e.at(u - s, ya + .05, .12), g.at(v - s, yb - .1, .12), g.at(v + s, yb - .1, .12), e.at(u + s, ya + .05, .12))
    if gap:                                                          # belt of tall open bays under the metal cap
        a, b = gap; lo, hi = ringat(a, -.5), ringat(b, -.3); ya, yb = y0 + a * H, y0 + b * H; m.loft("Deep", [(ya, lo), (yb, hi)], top=False)
        m.moulding("Metal", ringat(a), [(-.5, ya + .02), (1.1, ya + .06), (1.1, ya + .5), (-.5, ya + .55)]); m.moulding("Metal", ringat(b), [(-.6, yb - .4), (.9, yb - .3), (.9, yb), (-.2, yb + .25)])
        for e, g in zip(edges(ringat(a, -.2)), edges(ringat(b, .1))):
            k = max(2, round(e.L / 1.5))
            for i in range(k): p, q = e.at(e.L * i / k, ya + .4, 0), g.at(g.L * i / k, yb - .3, 0); m.beam("Rib", p, q, .22, caps=False)
    c = 7 if n > 14 else 5
    for i in range(c):                                                # concave metal cap in close rings
        a, b = glass_to + (1 - glass_to) * i / c, glass_to + (1 - glass_to) * (i + 1) / c; ya, yb = y0 + a * H, y0 + b * H
        q = (yb - ya) / 2; mid = ringat((a + b) / 2, .02)
        m.loft("Louvre", [(ya, ringat(a, .05)), (ya + q * .7, mid), (ya + q, ringat((a + b) / 2, lip * .5)), (ya + q + .02, mid), (yb - q * .3, ringat(b, 0)), (yb, ringat(b, lip * .5)), (yb + .01, ringat(b, 0))], top=i == c - 1)


# ---- shaft --------------------------------------------------------------------------------------------------------
def shaft(y0, y1, r, floors, cut=4.55):
    F, C = sides(octo(r, cut)); h = (y1 - y0) / floors; top = y1
    for e in F.values():
        c = e.L / 2; m.panel("Glass", e, 0, e.L, y0, y1, 0); g0, g1 = 7.83, 7.83 + 5 * 2.2
        ys = [y0 + i * h for i in range(1, floors)]
        for a, b in ((-5.3, 5.3), (-g1, -g0), (g0, g1)):
            for y in ys: m.rib("Metal", e, c + a, c + b, y - .3, y + .2, 0, .12, "ftb"); m.panel("Metal", e, c + a, c + b, y + .5 * h - .05, y + .5 * h + .05, .06)
        for u in (-3.07, 0, 3.07): m.fin("Metal", e, c + u, .13, y0, top, 0, .22)
        for u in (-4.6, -1.54, 1.54, 4.6): m.fin("Louvre", e, c + u, .3, y0, top, 0, .6); m.fin("Metal", e, c + u, .2, y0, top + .9, .6, .8, "t")
        for s in (-1, 1):
            for u, w in ((6.52, 2.62), (g1 + 1.31 + .0, 2.62)):
                m.fin("Stone", e, c + s * u, w, y0, top, 0, 1.07)
                for q in (-.55, .55): m.panel("Inlay", e, c + s * u + q - .07, c + s * u + q + .07, top - 13, top - 2.2, 1.12)
            m.panel("Stone", e, *sorted((c + s * (g1 + 2.6), c + s * e.L / 2)), y0, top, .1)
            for j in range(1, 5): u = c + s * (g0 + j * 2.2); m.fin("Stone", e, u, .62, y0, top, 0, .85); m.fin("Metal", e, u, .26, y0, top + .7, .85, 1.03, "t")
            a, b = sorted((c + s * g0, c + s * g1)); slats("Louvre", e, a, b, top - 10, top - 1, 14, .16, .4)
    for e in C:                                                        # louvred corner between the end piers
        m.panel("Glass", e, 0, e.L, y0, y1, 0); n = floors
        for i in range(n):
            y = y0 + i * h; m.panel("Deep", e, .3, e.L - .3, y + .1, y + h * .62, .03)
            for k in range(3): a = y + .15 + k * h * .2; m.rib("Metal" if k == 2 else "Louvre", e, .3, e.L - .3, a, a + h * .1, .03, .42, "ftb")
        for t in (.2, e.L - .2): m.fin("Stone", e, t, .7, y0, y1, 0, .55)
    o = octo(r, cut)
    m.moulding("Stone", o, [(0, top - 1), (1.1, top - .9), (1.15, top - .35), (1.55, top - .2), (1.55, top + .1), (.2, top + .15)])
    m.moulding("Metal", o, [(1.1, top - 1.4), (1.32, top - 1.3), (1.32, top - 1), (1.1, top - .95)])
    for e in F.values():                                               # little lanterns standing on the ledge at every fin
        c = e.L / 2
        for s in (-1, 1):
            for j in range(0, 6): u = c + s * (7.83 + j * 2.2); m.fin("Rib", e, u, .5, top + .1, top + 1.5, .7, 1.2, "tk")
    m.flat("Terrace", offset(o, 1.2), top - .06)


shaft(27, 95.5, 25.55, 16)
shaft(95.5, 208, 24.43, 27)


def crown():
    """Banded green storeys Y 208-247 with an open notch over each glass column, the lantern storey to 263 and the pyramid to 320."""
    y0, top, cap = 208.1, 247.0, 238.8; r, cut = 24.9, 6.4; ring = octo(r, cut); F, C = sides(ring); n = 7; h = (cap - y0) / n; w = 6.5
    for e in list(F.values()) + C:
        zones = [(0, e.L)] if e in C else [(0, e.L / 2 - w), (e.L / 2 + w, e.L)]
        for a, b in zones:
            m.panel("Glass", e, a, b, y0, cap, 0); m.panel("Deep", e, a, b, cap, top - .8, 0)
    # bands run round the corner from one notch to the next as one mitred strip
    E = edges(ring); idx = [i for i, q in enumerate(E) if max(map(abs, q.n)) > .98]
    for i in idx:
        a, b, c = E[i], E[(i + 1) % 8], E[(i + 2) % 8]
        path = [a.plan(a.L / 2 + w), a.q, b.q, c.plan(c.L / 2 - w)]
        for k in range(n):
            y = y0 + k * h
            m.moulding("Deep", path, [(0, y + h * .5), (.1, y + h * .5), (.1, y + h), (0, y + h)], closed=False)
            for j in range(4):
                s = y + h * (.5 + j * .13); m.moulding("Metal" if j % 2 else "Louvre", path, [(.1, s), (.62, s + .03), (.62, s + .2), (.1, s + .26)], closed=False)
            m.moulding("Metal", path, [(0, y + h * .24), (.1, y + h * .24), (.1, y + h * .27), (0, y + h * .27)], closed=False)
        for k in range(11): s = cap + .2 + k * .64; m.moulding("Louvre", path, [(.0, s), (.5, s + .05), (.42, s + .22), (0, s + .4)], closed=False)
        m.moulding("Stone", path, [(0, top - 1.5), (.9, top - 1.2), (.9, top - .95), (1.3, top - .85), (1.5, top - .4), (1.5, top - .1), (-2.2, top)], closed=False)
        m.moulding("Metal", path, [(.4, top - 1.9), (.95, top - 1.85), (.95, top - 1.5), (.4, top - 1.45)], closed=False)
    for e in F.values():                                              # glass column and the notch above it
        c = e.L / 2; col = top - 6.2; A = e.at
        m.panel("Glass", e, c - w, c + w, y0 - .2, col, .7)
        for u in (-w, w): s = 1 if u > 0 else 0; m.rib("Metal", e, c + u - .15, c + u + .15, y0, top, -2.4, .95, "flr")
        for k in range(8): y = y0 + (k + .5) * h; m.rib("Louvre", e, c - w, c + w, y - .3, y + .2, .7, .82, "ftb"); m.panel("Metal", e, c - w, c + w, y + h * .45, y + h * .45 + .1, .76)
        for j in range(-2, 3): m.fin("Louvre", e, c + j * 2.6, .4, y0 - 1, top + .4, .7, 1.25, "tk"); m.fin("Metal", e, c + j * 2.6, .24, y0 - 1.4, top + 1.2, 1.25, 1.55, "t")
        for j in (-2.5, -1.5, -.5, .5, 1.5, 2.5): m.fin("Metal", e, c + j * 2.6, .12, y0, col, .7, .86)
        m.quad("Terrace", A(c - w, col, .7), A(c - w, col, -2.4), A(c + w, col, -2.4), A(c + w, col, .7)); m.panel("Deep", e, c - w, c + w, col, top, -2.4)
        for a, b, s in ((c - w, .7, 1), (c + w, .7, -1)):
            q = [A(a, col, -2.4), A(a, top, -2.4), A(a, top, .7), A(a, col, .7)]; m.quad("Deep", *(q if s < 0 else q[::-1]))
        for a, b in ((c - w - .3, c - w + 1.6), (c + w - 1.6, c + w + .3)): m.rib("Metal", e, a, b, top - 1.5, top - 1.1, .2, 1.1, "ftblr")
    m.flat("Terrace", offset(ring, .2), top - .3)
    # lantern storey
    lr, lc = 22.7, 6.6; L = octo(lr, lc); y1 = 263.0; m.wall("Glass", L, top - .3, y1); lf, lcn = sides(L)
    for e in edges(L):
        k = 9 if e.L > 20 else 4; p = e.L / k
        for i in range(k + 1):
            if i == k: continue
            m.fin("Rib", e, i * p + (.3 if i == 0 else 0), .5, top, y1 + 1.0, 0, .85, "t"); m.fin("Metal", e, (i + .5) * p, .14, top, y1 - 2, 0, .2)
            x, _, z = e.at(i * p + .15, 0, .75); m.lathe("Rib", x, z, [(.05, y1 + .8), (.42, y1 + 1.2), (.42, y1 + 1.6), (.05, y1 + 2)], 6)
    for a, b, d, k in ((top + .3, top + .9, .45, "Metal"), (252.6, 252.85, .25, "Metal"), (258.6, 259.1, .5, "Metal"), (260.2, 260.6, .55, "Rib"), (261.6, 262.0, .55, "Metal"), (262.5, 263.05, 1.0, "Rib")): m.moulding(k, L, [(0, a), (d, a), (d, b), (0, b)])
    shape = [(0, 1), (.14, .885), (.3, .725), (.456, .56), (.59, .42), (.69, .31), (.75, .252), (.86, .145), (.93, .085), (1, .045)]
    tiers(OX, OZ, 23.6, 6.9, 263, 320, shape, 15, .72, 2.6, .55, gap=(.672 - .0001, .72 - .0001))
    needle(OX, OZ, 319.6, 347, 1.77, 10)


# ---- corner towers -------------------------------------------------------------------------------------------------
CORN = 33.2
def corner(cx, cz, r, rear):
    """One lantern tower. Faces: road (open loggia), plaza (glazed), flank and inner."""
    cut = 3.8; o = corners(r, cut, cx, cz, "N" if rear else "S"); F, C = sides(o); road, plaza = ("N", "S") if rear else (None, "S"); east = cx > OX; outer = "E" if east else "W"
    for k, e in F.items():
        inner = k == ("W" if east else "E") or (k == "S" and rear) or (k == "N" and not rear)
        order(e, "inner" if inner else "road" if k == road else "plaza" if k == "S" else "flank", rear, mid(e, cx, cz))
    for i, e in enumerate(C):
        m.panel("Stone", e, 0, e.L, -7, 31.5, 0); c = e.L / 2
        stripe(e, c, 13.5, 29, .46); stripe(e, c, -4.8, 13.4, .2); stripe(e, c - 1.75, 13.2, 28.2, .28); stripe(e, c + 1.75, 13.2, 28.2, .28); stripe(e, c - 1.75, -4.8, 13.1, .2)
        stripe(e, c + 1.75, -4.8, 13.1, .2); stripe(e, c + .9, 6.2, 12.6, .2, squares=4); boss("Metal", e, c + .9, 12.8, .03, .27); stripe(e, c - .9, 6.2, 12.6, .2, squares=4); boss("Metal", e, c - .9, 12.8, .03, .27)
    # dark marble base with pale lines (stops at the loggia openings)
    for k, e in list(F.items()) + [(None, e) for e in C]:
        spans = [(0, e.L)] if k is None else [(0, mid(e, cx, cz) - 8), (mid(e, cx, cz) + 8, e.L)]
        if k and ((k == "S" and rear) or (k == "N" and not rear)): continue
        y = -.4 if not rear and (k or e.n[1] > 0) and (k in ("S", None)) else -7
        for a, b in spans: m.rib("Inlay", e, a, b, y, y + 2.2, 0, .14, "ft"); [m.panel("Stone", e, a, b, y + 1.2 + j * .24, y + 1.29 + j * .24, .18) for j in range(4)]
    m.moulding("Stone", o, [(0, 31.2), (.22, 31.3), (.22, 31.75), (.5, 31.95), (.95, 32.5), (1.15, 32.75), (1.15, 33.1), (.9, CORN), (-2.4, CORN + .02)])
    for e in edges(offset(o, .22)):
        k = max(1, round(e.L / 1.05))
        for i in range(k): m.rib("Metal", e, (i + .3) * e.L / k, (i + .7) * e.L / k, 31.45, 31.8, 0, .42, "fb")
    m.flat("Terrace", offset(o, -.2), CORN - .14)
    lantern(cx, cz + (1 if rear else -.5), r)
    m.collider(octo(r, cut, cx, cz), -7, 33); m.collider(octo(r - 2.2, 4, cx, cz), 33, 42)


def mid(e, cx, cz):
    return (cx - e.p[0]) * e.u[0] + (cz - e.p[1]) * e.u[1]


def order(e, kind, rear, c):
    B = 8.0; p = 2 * B / 6; low = -7 if kind != "plaza" else -.4; D = -.95; A = e.at
    if kind == "inner":                                               # seen above the lower roofs and beside the rear recess
        m.panel("Stone", e, 0, e.L, -7, 31.5, 0)
        if rear and abs(e.n[0]) > .9:
            t = 1.85 if e.at(0, 0)[2] < e.at(e.L, 0)[2] else e.L - 1.85
            for a, b in ((-6, 7.8), (9.4, 19), (20.2, 29.5)): slats("Metal", e, t - 1.7, t + 1.7, a, b, round((b - a) / .6), .05, .4)
            guilloche(e, t - 1.7, t + 1.7, 19.1, 20.1, .12); 
        for i in range(6): a = c - B + i * p + .5; slats("Metal", e, a, a + p - 1, 27.4, 30, 5, .05, .3)
        return
    # stone masses beside the bays
    for a, b in ((0, c - B), (c + B, e.L)): m.panel("Stone", e, a, b, -7, 31.5, 0)
    for s in (-1, 1): stripe(e, c + s * (B + .75), 2, 30, .2); stripe(e, c + s * (B + 1.6), 8, 29.2, .26)
    cols = [(c - B + i * p, c - B + (i + 1) * p) for i in range(6)]; f = 1.02
    for i, (a, b) in enumerate(cols):
        a, b = a + (f / 2 if i else 0), b - (f / 2 if i < 5 else 0)
        glazed = kind != "flank" or i in (2, 3)
        guilloche(e, a, b, 9.2, 10.45, D + .3)
        if glazed:
            m.panel("Glass", e, a, b, 10.45, 18.1, D)
            for y in (13.7, 15.9): m.rib("Metal", e, a, b, y - .07, y + .07, D, D + .16, "ftb")
            m.rib("Metal", e, a, b, 17.95, 18.15, D, D + .3, "fb")
        else: slats("Metal", e, a, b, 10.45, 18.1, 13, D, D + .4)
        guilloche(e, a, b, 18.15, 19.4, D + .3); slats("Metal", e, a, b, 19.4, 28.3, 15, D, D + .4); grille(e, a, b, 28.3, 29.7, D + .25, "Rib"); m.panel("Stone", e, a, b, 29.7, 31.5, -.25)
        m.quad("Stone", A(a, 29.7, D), A(a, 29.7, -.25), A(b, 29.7, -.25), A(b, 29.7, D)); m.quad("Stone", A(a, 9.2, -.0), A(a, 9.2, D), A(b, 9.2, D), A(b, 9.2, 0))
    for i in range(1, 6): m.fin("Stone", e, c - B + i * p, f, 9.2, 31.4, D, 0)
    m.quad("Stone", A(c - B, 9.2, 0), A(c - B, 31.5, 0), A(c - B, 31.5, D), A(c - B, 9.2, D)); m.quad("Stone", A(c + B, 9.2, D), A(c + B, 31.5, D), A(c + B, 31.5, 0), A(c + B, 9.2, 0))
    for i in range(7):                                                # carved brackets under the cornice and lamps at the fin feet
        t = min(max(c - B + i * p, c - B - .0), c + B); m.rib("Stone", e, t - .42, t + .42, 29.5, 31.9, 0, .5, "flrb"); m.panel("Metal", e, t - .06, t + .06, 29.6, 31.7, .54); m.rib("Stone", e, t - .15, t + .15, 28.3, 29.5, 0, .2, "flrb")
    if kind == "plaza": m.panel("Stone", e, c - B, c + B, -7, low, 0); m.quad("Terrace", A(c - B, low + .3, 0), A(c - B, low + .3, -1.2), A(c + B, low + .3, -1.2), A(c + B, low + .3, 0))
    # stud band and what is below it
    m.panel("Stone", e, c - B, c + B, 8, 9.2, .06)
    for i in range(6): boss("Metal", e, c - B + (i + .5) * p, 8.65, .06, .24)
    H = -5.2 if kind in ("road", "flank") else -1.2; k = [(-B, -4.67), (-1.67, 1.67), (4.67, B)]
    y0 = low
    m.quad("Deep", A(c - B, 8, H), A(c - B, 8, .06), A(c + B, 8, .06), A(c + B, 8, H))
    m.quad("Stone", A(c - B, y0, .0), A(c - B, 8, 0), A(c - B, 8, H), A(c - B, y0, H)); m.quad("Stone", A(c + B, y0, H), A(c + B, 8, H), A(c + B, 8, 0), A(c + B, y0, 0))
    for u in (-3.17, 3.17):                                           # two free square piers with brown stripes
        m.rib("Stone", e, c + u - 1.5, c + u + 1.5, y0, 7.4, max(H, -3), 0, "flrk" if H < -3 else "flr"); m.rib("Stone", e, c + u - 1.65, c + u + 1.65, 7.4, 8, max(H, -3.1), .1, "flrb" if H < -3 else "flr")
        for q in (-.75, 0, .75): m.panel("Inlay", e, c + u + q - .1, c + u + q + .1, y0 + 2, 7.1, .04)
        m.rib("Inlay", e, c + u - 1.6, c + u + 1.6, y0, y0 + 1.3, -3 if H < -3 else H, .1, "flrt")
    if kind == "plaza":
        for a, b in k:
            curtain(m, e, "Glass", "Metal", c + a, c + b, y0, 8, H, 1.65, 3.9, .12, .16); m.rib("Metal", e, c + a, c + b, 3.3, 3.75, H, H + .3, "ftb"); grille(e, c + a, c + b, 6.8, 8, H + .3)
    else:
        m.panel("Deep", e, c - B, c + B, y0, 8, H)
        for a, b in k: curtain(m, e, "Glass", "Metal", c + a + .3, c + b - .3, y0, 6.8, H + .08, 1.4, 3, .1, .12)
        if kind == "flank":                                           # ventilation shaft in the bay next to the road corner
            a, b = k[0] if (e.n[0] > 0) == (e.u[1] > 0) else k[2]; slats("Metal", e, c + a, c + b, y0, 8, 22, -.6, .02)
    if kind != "plaza": m.quad("Terrace", A(c - B, y0 + .03, 0), A(c - B, y0 + .03, H), A(c + B, y0 + .03, H), A(c + B, y0 + .03, 0))


def lantern(cx, cz, r):
    """Glazed lantern Y 33.2-41.8, stepped pyramid, needle to 78."""
    lr, lc = 12.1, 4.4; L = octo(lr, lc, cx, cz); y0, y1 = CORN, 41.8; m.wall("Glass", L, y0, y1)
    for e in edges(L):
        k = 6 if e.L > 8 else 3; p = e.L / k
        for i in range(k):
            t = i * p + (.22 if i == 0 else 0); m.fin("Rib", e, t, .42, y0, y1 + .5, 0, .6, "t"); m.fin("Metal", e, t + p / 2, .1, y0 + 1, y1 - 1.8, 0, .14)
    for a, b, d, k in ((y0, y0 + .9, .3, "Louvre"), (37.1, 37.3, .2, "Metal"), (39.6, 39.95, .42, "Metal"), (40.6, 40.9, .42, "Metal"), (41.4, 41.85, .95, "Rib")): m.moulding(k, L, [(0, a), (d, a), (d, b), (0, b)])
    q = octo(r - .5, 3.6, cx, cz)                                       # green balustrade on the cornice
    for e in edges(q):
        k = max(1, round(e.L / 1.5))
        for y in (34.15, 33.75): m.rib("Metal", e, 0, e.L, y, y + .1, -.05, .05, "fkt")
        for i in range(k): m.rib("Metal", e, i * e.L / k, i * e.L / k + .14, CORN, 34.25, -.07, .07, "fklrt")
    shape = [(0, 1), (.14, .80), (.28, .64), (.42, .49), (.56, .375), (.66, .29), (.8, .18), (.9, .11), (1, .06)]
    tiers(cx, cz, 12.9, 4.7, 41.85, 69, shape, 13, .76, 2.6, .42); needle(cx, cz, 68.7, 78, .94)


# ---- flanks between the corner towers --------------------------------------------------------------------------------
ZR, ZF, XE = -140.6, -68.4, 49.6                                       # centres of the rear and front towers, half width of the flank wall
def flank(s):
    x = OX + s * XE; a, b = (x, -126.6), (x, -81.6); E = Edge(a, b) if Edge(a, b).n[0] * s > 0 else Edge(b, a); T = lambda z: E.L * ((z - E.p[1]) / (E.q[1] - E.p[1])); A = E.at
    span = lambda z0, z1: sorted((T(z0), T(z1)))
    for z0, z1 in ((-126.6, -115.4), (-93.6, -81.6)):                # wide bay behind a fine green lattice, opening below
        t0, t1 = span(z0, z1); u0, u1 = t0 + .9, t1 - .9
        for p, q in ((t0, u0), (u1, t1)): m.panel("Stone", E, p, q, -7, 31.5, 0)
        m.panel("Stone", E, u0, u1, 7.2, 9, 0); m.panel("Stone", E, u0, u1, 29.6, 31.5, 0); m.panel("Glass", E, u0, u1, 9, 29.6, -.8)
        for p, w in ((u0, 1), (u1, -1)): q = [A(p, -7, 0), A(p, 29.6, 0), A(p, 29.6, -4), A(p, -7, -4)]; m.quad("Stone", *(q if w > 0 else q[::-1]))
        n = 8
        for i in range(n + 1): t = u0 + (u1 - u0) * i / n; m.fin("Metal", E, min(max(t, u0 + .1), u1 - .1), .2, 9, 29.6, -.8, -.1)
        for i in range(22): y = 9.2 + i * .94; m.rib("Louvre" if i % 3 else "Rib", E, u0, u1, y, y + .22, -.8, -.32, "ftb")
        m.quad("Deep", A(u0, 7.2, -4), A(u0, 7.2, 0), A(u1, 7.2, 0), A(u1, 7.2, -4)); m.panel("Deep", E, u0, u1, -7, 7.2, -4); m.quad("Terrace", A(u0, -6.97, 0), A(u0, -6.97, -4), A(u1, -6.97, -4), A(u1, -6.97, 0))
        t = (u0 + u1) / 2; m.rib("Stone", E, t - .9, t + .9, -7, 7.2, -2, 0, "flr"); stripe(E, t, -4, 6.6, .24)
    t0, t1 = span(-109.5, -99.5); p = (t1 - t0) / 6                    # five fins between the two turrets
    m.panel("Stone", E, t0, t1, 29.6, 31.5, 0); m.panel("Stone", E, t0, t1, -7, -4.8, 0); m.panel("Glass", E, t0, t1, -4.8, 29.6, -.9)
    for i in range(1, 6): m.fin("Stone", E, t0 + i * p, .62, -4.8, 29.6, -.9, .1)
    for i in range(14): y = -4 + i * 2.4; m.rib("Metal", E, t0, t1, y, y + (.9 if i % 2 else .16), -.9, -.62, "ftb")
    m.moulding("Stone", [E.p, E.q], [(0, 31.2), (.22, 31.3), (.22, 31.75), (.8, 32.5), (1, 32.8), (1, 33.1), (-1.4, CORN)], closed=False)
    for i in range(40): t = (i + .5) * E.L / 40; m.rib("Metal", E, t - .2, t + .2, 31.45, 31.8, .22, .46, "fb")
    m.panel("Stone", E.shifted(-1.4).flip(), 0, E.L, 30.6, CORN, 0)
    for z in (-112.45, -96.55):                                       # turrets with small metal spires
        cx = x - s * 2.1; o = octo(2.95, .5, cx, z); m.wall("Stone", o, -7, 44); m.moulding("Stone", o, [(0, 43.4), (.3, 43.6), (.3, 44.1), (-.4, 44.3)]); m.flat("Stone", o, 44.25)
        f, _ = sides(o)
        for e in f.values():
            for u, y in ((-1.5, 38), (-.75, 41), (0, 42.4), (.75, 41), (1.5, 38)): stripe(e, e.L / 2 + u, y - 14 if u else 6, y, .2)
            m.rib("Inlay", e, 0, e.L, -7, -4.8, 0, .14, "ft")
        R = [(2.1, 44.3), (2.35, 44.9), (2.2, 45.5), (2.3, 46.2), (2.0, 47), (2.05, 47.6), (1.7, 48.4), (1.75, 49), (1.35, 49.8), (1.4, 50.4), (.95, 51.4), (.98, 51.9), (.5, 53), (.55, 53.4)]
        m.lathe("Louvre", cx, z, R, 10); needle(cx, z, 53.2, 61, .6); m.collider(o, -7, 44)
        for k in range(8): a = k * tau / 8; m.beam("Rib", (cx + cos(a) * 2.25, 44.4, z + sin(a) * 2.25), (cx + cos(a) * 1.05, 51.6, z + sin(a) * 1.05), .16, caps=False)


# ---- plaza front -----------------------------------------------------------------------------------------------------
def plaza_front():
    """Louvred link between the two front towers with the entrance canopy: kept from the first model, which matches the site video."""
    e = Edge((OX - 24.6, -58), (OX + 24.6, -58)); e = e if e.n[1] > 0 else e.flip(); c = e.L / 2; P = 2.78
    m.panel("Glass", e, 0, e.L, -.4, 12.3, -.55); m.panel("Stone", e, 0, e.L, -7, -.4, 0); m.quad("Terrace", e.at(0, -.05, .1), e.at(0, -.05, -.55), e.at(e.L, -.05, -.55), e.at(e.L, -.05, .1))
    for lo, hi, n in ((12.79, 17.5, 8), (18.3, 26.3, 13)): slats("Metal", e, 0, e.L, lo, hi, n, -.3, .1)
    for j in range(-8, 9):
        t = c + j * P; m.fin("Stone", e, t, .62, 12.1, 27, -.3, .6)
        if abs(j) > 2: m.rib("Stone", e, t - .78, t + .78, -.4, 12.1, -.55, .5, "flr"); [m.panel("Inlay", e, t + q - .06, t + q + .06, .8, 11.4, .54) for q in (-.4, 0, .4)]; m.rib("Inlay", e, t - .84, t + .84, -.4, .9, -.5, .58, "ftlr")
        else: m.fin("Metal", e, t, .22, -.4, 12.1, -.55, -.1)
        for s in (-.92, .92): m.fin("Metal", e, t + s, .12, -.4, 12.1, -.55, -.3)
    for y in (6.57, 12.2, 17.9): m.rib("Stone", e, 0, e.L, y - .4, y + .42, -.55, .8 if y > 7 else .3, "ftb")
    m.moulding("Soffit", [e.p, e.q], [(-.3, 26.4), (2.2, 27.3), (2.3, 27.35), (2.3, 27.65), (-.4, 28.2)], closed=False)
    for j in range(-8, 9): m.extrude("Metal", e, c + j * P, [(-.2, 25.7), (2.1, 27.2), (-.2, 26.5)], .16)
    for x in (-8.58, 8.58): m.rib("Stone", e, c + x - .52, c + x + .52, -.4, 7.95, 3.2, 4.5, "flrk"); m.rib("Inlay", e, c + x - .58, c + x + .58, -.4, 1, 3.14, 4.56, "flrkt")
    m.rib("Soffit", e, c - 10.4, c + 10.4, 7.54, 7.9, -.5, 7.8, "flrb"); m.rib("Rib", e, c - 10.55, c + 10.55, 7.87, 8.5, -.5, 7.95, "flrb"); m.rib("Metal", e, c - 10.7, c + 10.7, 8.46, 8.7, -.5, 8.1, "flrbt")
    for j in range(-6, 7): m.rib("Stone", e, c + j * 1.46 - .06, c + j * 1.46 + .06, 7.4, 7.56, -.2, 7.4, "flrb")
    for j in range(-2, 3):
        t = c + j * P; m.panel("Deep", e, t - 1.2, t + 1.2, -.4, 3.5, -.45)
        for s in (-1, 1):
            m.fin("Rib", e, t + s * 1.23, .15, -.4, 3.64, -.5, -.05); m.rib("Glass", e, *sorted((t + s * .08, t + s * 1.12)), -.3, 3.4, -.45, -.3, "flr"); m.fin("Rib", e, t + s * .16, .08, .8, 1.7, -.3, -.12, "tb")
        m.rib("Rib", e, t - 1.34, t + 1.34, 3.44, 3.76, -.5, 0, "ftb")
    m.collider(rect(OX - 23.2, OX + 23.2, -81, -58), -.4, 28)


# ---- rear recess -------------------------------------------------------------------------------------------------------
def rear():
    """Behind the towers: green metal fins between two stone piers, stone wings further back, the flat stepped canopy and the porte-cochere below."""
    W = 21.9; ZW, ZC = -147.6, -150.3; Z0, Z1, Z2 = 8.2, 9.6, 24.6
    w = Edge((OX + W, ZW), (OX - W, ZW)); w = w if w.n[1] < 0 else w.flip(); e = w.shifted(ZW - ZC); c = e.L / 2; A = e.at; D = ZW - ZC
    for s in (-1, 1):
        t = c + s * 8.8; m.rib("Stone", e, t - 1.2, t + 1.2, -7, Z2 + .2, -D, .5, "flr"); m.rib("Inlay", e, t - 1.3, t + 1.3, -7, -5, -D, .6, "flrt")
        for q in (-.55, .55): m.panel("Inlay", e, t + q - .13, t + q + .13, -4.5, 23.6, .54)
        boss("Metal", e, t, 8.9, .5, .27)
        a, b = sorted((c + s * 10, c + s * W)); n = 9; p = (b - a) / n       # wings: stone fins, windows, rail, louvres
        m.panel("Stone", w, a, b, Z0, Z1, .1); m.quad("Soffit", w.at(a, Z0, -7), w.at(a, Z0, .1), w.at(b, Z0, .1), w.at(b, Z0, -7))
        m.panel("Glass", w, a, b, Z1, 18.2, -.8); m.rib("Stone", w, a, b, 18.2, 19.3, -.8, .35, "ftb"); slats("Louvre", w, a, b, 19.3, Z2, 9, -.7, -.3)
        for y in (13, 15.2): m.rib("Metal", w, a, b, y - .06, y + .06, -.8, -.66, "ftb")
        for i in range(n + 1): t = min(max(a + i * p, a + .2), b - .2); m.fin("Stone", w, t, .5, Z1, 18.2, -.8, .1); m.fin("Stone", w, t, .5, 19.3, Z2, -.8, .1)
        for i in range(n): grille(w, a + i * p + .25, a + (i + 1) * p - .25, Z1, 10.7, -.45); boss("Metal", w, a + (i + .5) * p, 8.9, .1, .2)
        x = w.at(c + s * 15.5, 0, -.9); m.prism("Stone", rect(x[0] - .8, x[0] + .8, x[2] - .8, x[2] + .8), -7, Z0, top=False); m.prism("Stone", rect(x[0] - 1, x[0] + 1, x[2] - 1, x[2] + 1), Z0 - .9, Z0, False, True)
    a, b = c - 7.6, c + 7.6; n = 11; p = (b - a) / n                       # centre: eleven pale green fins
    m.panel("Stone", e, a, b, Z0, Z1, .1); m.quad("Soffit", A(a, Z0, -10), A(a, Z0, .1), A(b, Z0, .1), A(b, Z0, -10))
    m.panel("Glass", e, a, b, 10.7, 18.3, -.5); slats("Louvre", e, a, b, 19.5, Z2, 9, -.5, -.1); m.rib("Stone", e, a, b, 9.3, Z1, .1, .3, "ftb")
    for y in (13.4, 15.6): m.rib("Metal", e, a, b, y - .06, y + .06, -.5, -.36, "ftb")
    for i in range(n):
        t = a + (i + .5) * p; m.fin("Metal", e, t, .42, 8.6, Z2, -.5, .75, "b"); m.fin("Rib", e, t, .16, 17.4, 21.4, .75, .9, "tb")
    for i in range(n + 1):
        u, v = max(a, a + (i - .5) * p + .21), min(b, a + (i + .5) * p - .21); grille(e, u, v, Z1, 10.7, -.2); grille(e, u, v, 18.3, 19.5, -.2); boss("Metal", e, (u + v) / 2, 8.9, .1, .22)
    # flat canopy, stepped in plan: thin front edge, dark green underside that deepens toward the wall, ribs
    def leaf(u0, u1, d0, d1, y, ribs):
        f = d0 + (d1 - d0) * .55; q = [(d1, y), (f, y - .75), (d0, y - .95)]; top = y + .42
        for (da, ya), (db, yb) in zip(q, q[1:]): m.quad("Soffit", A(u0, yb, db), A(u0, ya, da), A(u1, ya, da), A(u1, yb, db))
        m.quad("Metal", A(u0, top, d1), A(u0, top, d0), A(u1, top, d0), A(u1, top, d1)); m.rib("Metal", e, u0, u1, y, top, d1 - .1, d1, "fb")
        for u, r in ((u0, 0), (u1, 1)):
            g = [A(u, top, d1), A(u, y, d1), A(u, y - .75, f), A(u, y - .95, d0), A(u, top, d0)]; g = g if r else g[::-1]
            for k in range(1, 4): m.tri("Metal", g[0], g[k], g[k + 1])
        for i in range(ribs):
            t = u0 + (u1 - u0) * (i + .5) / ribs; m.extrude("Louvre", e, t, [(d1 - .1, y + .02), (f, y - .73), (d0, y - .93), (d0, y - 1.2), (f, y - .95), (d1 - .1, y - .1)], .14); m.rib("Rib", e, t - .1, t + .1, y + .08, y + .5, d1, d1 + .25, "ftblr")
        for v in (.3, .8): d = d0 + (d1 - d0) * v; yy = y - .75 * (d1 - d) / (d1 - f) if d > f else y - .75 - .2 * (f - d) / (f - d0); m.rib("Louvre", e, u0, u1, yy - .06, yy, d - .05, d + .05, "fkb")
    leaf(c - 12.6, c + 12.6, 0, 8.1, 25.1, 11)
    for s in (-1, 1): leaf(*sorted((c + s * 12.6, c + s * W)), -D, 2.8, 24.75, 4)
    m.flat("Terrace", rect(OX - 12.6, OX + 12.6, ZC - .1, ZW + .3), 25.42)      # deck between the centre bay and the wings
    y = 25.5; m.quad("Terrace", w.at(0, y, .1), w.at(0, y, -20), w.at(e.L, y, -20), w.at(e.L, y, .1))
    for k in (y + .6, y + 1): m.rib("Rib", w, 0, w.L, k, k + .08, -.5, -.42, "fkt")
    for i in range(23): m.rib("Rib", w, i * w.L / 22 - .05, i * w.L / 22 + .05, y, y + 1.1, -.5, -.4, "fklr")
    # glazed roof behind the canopy with the two faceted glass cones
    m.flat("Glass", rect(OX - 18, OX + 18, -145.2, -131.2), y + .12)
    for i in range(19): x = OX - 18 + i * 2; m.block("Metal", x - .07, x + .07, y + .1, y + .3, -145.2, -131.2)
    for i in range(6): z = -145.2 + i * 2.8; m.block("Metal", OX - 18, OX + 18, y + .1, y + .26, z - .06, z + .06)
    for s in (-1, 1):
        x, z = OX + s * 12, -140; L = [(y, 4.6), (32, 3.1), (38.6, 1.55), (43, .5)]; q = [circle(x, z, r, 12, pi / 12) for _, r in L]; m.loft("Glass", [(h, k) for (h, _), k in zip(L, q)]); needle(x, z, 42.8, 46.5, .55)
        for (g, _), (h, _), lo, hi in zip(L, L[1:], q, q[1:]):
            for p1, p2 in zip(lo, hi): m.beam("Rib", (p1[0], g, p1[1]), (p2[0], h, p2[1]), .13, caps=False)
        for h in (y + .3, 28.8, 32, 35.3, 38.6): m.moulding("Metal", circle(x, z, float(np.interp(h, [a for a, _ in L], [b for _, b in L])), 12, pi / 12), [(0, h - .08), (.1, h), (0, h + .08)])
        m.moulding("Metal", circle(x, z, 1.5, 12, pi / 12), [(0, 38.8), (.12, 38.9), (-.85, 43.1)])
    # porte-cochere: dark lobby wall far back, leaf canopy over the doors
    b = w.shifted(-7); m.panel("Deep", b, 0, b.L, -7, Z0, 0); m.quad("Terrace", w.at(0, -6.95, .1), w.at(0, -6.95, -7), w.at(w.L, -6.95, -7), w.at(w.L, -6.95, .1))
    for t in bays(b.L, 2.4): m.fin("Metal", b, min(max(t, .1), b.L - .1), .16, -7, Z0, 0, .2)
    for h in (-3.4, .4, 4.2): m.rib("Metal", b, 0, b.L, h, h + .16, 0, .2, "ftb")
    for t in (c - 8.8, c + 8.8): x = b.at(t, 0, 0); m.block("Stone", x[0] - 1.2, x[0] + 1.2, -7, Z0, ZW + .05, x[2])
    for i in range(5):                                                  # five curved glass leaves on green arms
        t0 = c - 9.5 + i * 3.8; h = 5.6; P = [A(t0 + 1.9 + 1.85 * cos(pi - k * pi / 8), h + .3, 3.2 + 2.9 * sin(k * pi / 8) ** .7) for k in range(9)]; F = [A(t0 + .05, h, .6)] + P + [A(t0 + 3.75, h, .6)]
        for j in range(1, len(F) - 1): m.tri("Clear", F[0], F[j], F[j + 1]); m.tri("Clear", F[0], F[j + 1], F[j])
        for u, v in zip(P, P[1:]): m.beam("Rib", u, v, .07, .1, False)
        m.beam("Metal", A(t0, h - .15, 0), A(t0, h + .15, 5.4), .16, .3)
    m.beam("Metal", A(c + 9.5, 5.45, 0), A(c + 9.5, 5.75, 5.4), .16, .3)
    for u0, u1 in ((0, c - 10), (c + 10, w.L)): m.rib("Louvre", w, u0, u1, 4.4, 4.75, .2, 2.4, "ftbk")
    m.collider(rect(OX - W, OX + W, ZW, -130), Z0, 25.6); m.collider(rect(OX - 12, OX + 12, ZC, ZW), Z0, 25.6)


# ---- gate pavilion, fence, enclosures ------------------------------------------------------------------------------------
G = -7.0                                                              # pavement level behind the ring road
def screen(e, t0, t1, y0, y1, d, rows, k=4):
    """Green rods with rows of small square rings."""
    n = round((t1 - t0) / .24)
    for i in range(n + 1): t = t0 + (t1 - t0) * i / n; m.panel("Metal", e, t - .03, t + .03, y0, y1, d); m.panel("Metal", e.flip(), e.L - t - .03, e.L - t + .03, y0, y1, -d + .01)
    for y in rows:
        for i in range(k):
            t = t0 + (t1 - t0) * (i + .5) / k
            for a, b, c, g in ((-.14, .14, .08, .14), (-.14, .14, -.14, -.08), (-.14, -.08, -.08, .08), (.08, .14, -.08, .08)): m.panel("Rib", e, t + a, t + b, y + c, y + g, d + .05)


def pier(x, z, w, h, cap=True):
    m.prism("Stone", rect(x - w / 2, x + w / 2, z - w / 2, z + w / 2), G, G + h, top=not cap); m.prism("Inlay", rect(x - w / 2 - .04, x + w / 2 + .04, z - w / 2 - .04, z + w / 2 + .04), G, G + .35)
    if cap:
        q = rect(x - w / 2 - .03, x + w / 2 + .03, z - w / 2 - .03, z + w / 2 + .03); m.wall("Block", q, G + h, G + h + .42)
        for a, b in zip(q, q[1:] + q[:1]): m.tri("Block", (a[0], G + h + .42, a[1]), (x, G + h + .8, z), (b[0], G + h + .42, b[1]))


def gate():
    z = -163.6; XA, XB = -32.8, -14.8; e = Edge((XB, z), (XA, z)); e = e if e.n[1] < 0 else e.flip(); n = 7; p = e.L / n; A = e.at; H = G + 5.1
    kinds = ["bars", "door", "wall", "wall", "door", "wall", "bars"]             # seen from the road, left to right
    for i, k in enumerate(kinds[::-1]):
        t0, t1 = i * p + .22, (i + 1) * p - .22; top = G + 3.2
        if k == "wall": m.panel("Stone", e, t0, t1, G, H, -.12); screen(e, t0 + .08, t1 - .08, G + .1, H - .1, .02, (G + .6, G + 1.2, G + 2.3, G + 2.7, G + 4.0, G + 4.6))
        else:
            m.panel("Stone", e, t0, t1, top, H, -.12); screen(e, t0 + .08, t1 - .08, top + .1, H - .1, .02, (G + 3.7, G + 4.5)); m.panel("Deep", e, t0, t1, G, top, -.3)
            if k == "bars": screen(e, t0 + .08, t1 - .08, G + .1, top - .1, -.05, (G + .5, G + 1.0, G + 2.2, G + 2.6))
            else:
                for q in (t0 + .07, (t0 + t1) / 2, t1 - .07): m.fin("Rib", e, q, .13, G, top, -.3, 0)
                m.rib("Rib", e, t0, t1, top - .14, top, -.3, .02, "fb")
    for i in range(n + 1): t = i * p; m.rib("Stone", e, t - .24, t + .24, G, H, -.2, .3, "flr"); m.rib("Block", e, t - .3, t + .3, H - 1.2, H - .6, 0, .38, "flrtb"); m.panel("Inlay", e, t - .03, t + .03, G + 2.4, H - 1.4, .33)
    body = rect(XA, XB, z, z + 4.2); b = edges(body)
    for f in b:
        if f.n[1] > -.9: m.panel("Stone", f, 0, f.L, G, H, 0); curtain(m, f, "Glass", "Metal", 1, f.L - 1, G + .1, H - 1, .05, 1.8, 2, .1, .12)
    m.rib("Stone", e, -.24, e.L + .24, H, H + .25, -.2, .36, "ftb"); m.collider(body, G, H)
    # canopy X -40.5..0: solid over the rooms, glazed over the car lanes at both ends
    x0, x1, zf, zb = -41.5, -4, -167.6, -157.2; y = H + .15
    R = rect(x0, x1, zf, zb); m.wall("Metal", R, y, y + .42); m.moulding("Rib", R, [(0, y + .42), (.16, y + .46), (.16, y + .74), (-.3, y + .8)]); m.flat("Soffit", rect(XA - .8, XB + .8, zf, zb), y + .02, False)
    for f in edges(R):
        k = round(f.L / .55)
        for i in range(k): m.rib("Louvre", f, (i + .25) * f.L / k, (i + .75) * f.L / k, y + .5, y + .64, .16, .24, "ftb")
    zr = (zf + zb) / 2; top = y + 1.7; m.quad("Metal", (XA - .8, y + .78, zf), (XA - .8, top, zr), (XB + .8, top, zr), (XB + .8, y + .78, zf)); m.quad("Metal", (XB + .8, y + .78, zb), (XB + .8, top, zr), (XA - .8, top, zr), (XA - .8, y + .78, zb))
    for xa, xb, s in ((XA - .8, x0, -1), (XB + .8, x1, 1)):                 # hipped glass ends on green bars, both sides visible
        h = y + .75; hip = (xb - s * 3.2, top, zr)
        for tri in (((xa, h, zf), (xa, top, zr), hip, (xb, h, zf)), ((xb, h, zb), hip, (xa, top, zr), (xa, h, zb)), ((xb, h, zf), hip, (xb, h, zb))):
            for q in (tri, tri[::-1]):
                for j in range(1, len(q) - 1): m.tri("Clear", q[0], q[j], q[j + 1])
        for i in range(6):
            x = xa + (xb - xa) * i / 5; r = min(1, abs(xb - x) / 3.2); m.beam("Metal", (x, h - .17, zf), (x, h - .17 + (top - h) * r, zr), .14, .2, False); m.beam("Metal", (x, h - .17 + (top - h) * r, zr), (x, h - .17, zb), .14, .2, False)
        for f in (.33, .66): yy = h - .14 + (top - h) * f; m.beam("Metal", (xa, yy, zf + (zr - zf) * f), (xb - s * 3.2 * f, yy, zf + (zr - zf) * f), .1, .12, False); m.beam("Metal", (xa, yy, zb + (zr - zb) * f), (xb - s * 3.2 * f, yy, zb + (zr - zb) * f), .1, .12, False)
        for zz in (zf + 4, zb - .6):                                    # green posts with raking brackets
            x = xb - s * 1.8; m.block("Metal", x - .16, x + .16, G, y + .05, zz - .16, zz + .16)
            for dx, dz in ((-1.5, 0), (1.5, 0), (0, -1.6), (0, 1.0)): m.beam("Metal", (x, y - 1.3, zz), (x + dx, y + .05, zz + dz), .16, .28, False)
        boom(xa + s * .5, -161.8, s, 5)


def boom(x, z, s, L):
    m.block("Plant", x - .18, x + .18, G, G + 1.05, z - .18, z + .18); n = 8
    for i in range(n): a, b = sorted((x + s * (.2 + L * i / n), x + s * (.2 + L * (i + 1) / n))); m.block("Red" if i % 2 else "White", a, b, G + .92, G + 1.04, z - .05, z + .05, True)


def fence(x0, x1, z=-163.6):
    n = round((x1 - x0) / 3.6); p = (x1 - x0) / n; e = Edge((x1, z), (x0, z)); e = e if e.n[1] < 0 else e.flip()
    for i in range(n + 1): pier(x0 + i * p, z, .62, 3.4)
    for i in range(n):
        t0, t1 = i * p + .33, (i + 1) * p - .33; screen(e, t0, t1, G + .25, G + 3.0, 0, (G + .7, G + 2.0, G + 2.4), 4)
        for y in (.2, 2.95): m.rib("Metal", e, t0, t1, G + y, G + y + .12, -.06, .06, "fktb")
    m.collider(rect(x0, x1, z - .3, z + .3), G, G + 3.6)


def enclosures():
    """Row of green cast-metal housings along the lane toward Halk, and the grey plant in front of them."""
    def housing(z0, z1, top, frieze=True, x0=34.4, x1=39):
        q = rect(x0, x1, z0, z1); m.wall("Louvre", q, G, top)
        for f in edges(q):
            k = max(3, round(f.L / .42))
            for i in range(k): m.panel("Metal", f, (i + .3) * f.L / k, (i + .7) * f.L / k, G + .3, top - (1.3 if frieze else .3), .07)
            for y in ((G + .1, top - 1.35, top - .5) if frieze else (G + .1, top - .3)): m.rib("Metal", f, 0, f.L, y, y + .18, 0, .16, "ftb")
            if frieze:
                for i in range(max(2, round(f.L / .8))): w = f.L / max(2, round(f.L / .8)); guil = (i + .5) * w; m.panel("Rib", f, guil - .24, guil + .24, top - 1.1, top - .62, .06)
        m.moulding("Metal", q, [(0, top - .3), (.45, top - .15), (.6, top), (.6, top + .2), (-.1, top + .28)]); a, b = offset(q, .3), ((q[0][0] + q[2][0]) / 2, (q[0][1] + q[2][1]) / 2)
        if frieze:
            for u, v in zip(a, a[1:] + a[:1]): m.tri("Metal", (u[0], top + .25, u[1]), (b[0], top + 1.3, b[1]), (v[0], top + .25, v[1]))
        else: m.flat("Metal", a, top + .27)
        m.collider(q, G, top)
    for z0, z1, y, f in ((-107.5, -102, 1.4, True), (-101.9, -95.5, 1.4, True), (-155, -149.5, 3.2, True), (-149.5, -143, 2.4, True), (-143, -138, .6, False), (-138, -132, 1.6, True), (-131.9, -126, 1.6, True), (-126, -115.2, .2, False), (-115.2, -109.8, 1.4, True)): housing(z0, z1, y, f)
    housing(-158, -153.5, 1.8, True, -81, -77.8)                       # beside the vehicle gate at the west end
    q = rect(34.2, 39.2, -162, -157.2); m.wall("Stone", q, G, G + 2.4); m.moulding("Louvre", q, [(0, G + 2.4), (.7, G + 2.5), (.7, G + 2.8), (.2, G + 2.9)]); a = offset(q, .6)
    for u, v in zip(a, a[1:] + a[:1]): m.tri("Metal", (u[0], G + 2.85, u[1]), (36.7, G + 4, -159.6), (v[0], G + 2.85, v[1]))
    for i in range(4): m.block("Plant", 36.2 + i * 1.12, 37.26 + i * 1.12, G + .35, G + 2, -165.4, -164.6)
    m.block("Deep", 35.9, 41, G, G + .35, -165.6, -164.4)
    q = rect(40, 43.6, -154.5, -121); m.prism("Plant", q, G, G + 4.2)                   # louvred grey plant housing
    for f in edges(q):
        for i in range(12): y = G + .5 + i * .3; m.rib("Deep", f, .15, f.L - .15, y, y + .13, 0, .05, "ftb")
        for t in bays(f.L, 3): m.fin("Plant", f, min(max(t, .1), f.L - .1), .2, G, G + 4.2, 0, .12)
        m.rib("Plant", f, 0, f.L, G + 2.2, G + 2.4, 0, .13, "ftb")
    m.collider(q, G, G + 4.2)


def booth(x, z):
    q = rect(x - 1.7, x + 1.7, z - 1.2, z + 1.2); m.prism("White", q, G, G + 2.5); m.prism("Metal", offset(q, .35), G + 2.45, G + 2.75, bottom=True); m.prism("Metal", offset(q, .06), G, G + .2)
    for e in edges(q): m.panel("Deep", e, .4, e.L - .4, G + 1.1, G + 2.1, .04)


def flags():
    for i, x in enumerate((-44, -47.2, -50.4, -53.6, -56.8)):
        z = -161.6; m.lathe("Plant", x, z, [(.09, G), (.05, G + 10), (.01, G + 10.1)], 6); e = Edge((x, z), (x - 2.1, z)); k = "White" if i % 2 else "Red"
        for f, o in ((e, 0), (e.flip(), 1)):
            m.panel(k, f, 0, f.L, G + 8.5, G + 9.9, .015)
            if k == "Red":
                u = f.L * (.62 if o else .38)
                for j in range(8): a, b = radians(40 + j * 35), radians(75 + j * 35); s = -1 if o else 1; strap(m, "White", f, (u + s * cos(a) * .36, G + 9.1 + sin(a) * .36), (u + s * cos(b) * .36, G + 9.1 + sin(b) * .36), .13, .06)
                h, v = u + s * .5, G + 9.1; q = [(h + cos(j * pi / 5) * (.2 if j % 2 == 0 else .08), v + sin(j * pi / 5) * (.2 if j % 2 == 0 else .08)) for j in range(10)]
                for (a, b), (c, d) in zip(q, q[1:] + q[:1]): m.tri("White", f.at(h, v, .06), f.at(c, d, .06), f.at(a, b, .06))
            else: m.panel("Red", f, .86, 1.24, G + 9.2, G + 9.58, .06); m.panel("Red", f, .45, 1.65, G + 8.95, G + 9.05, .06); m.panel("Red", f, .6, 1.5, G + 8.76, G + 8.83, .06)


# ---- roofs between the towers ------------------------------------------------------------------------------------------------
def roofs():
    y = 30.6
    for s in (-1, 1):
        a, b = sorted((OX + s * 24, OX + s * 48.3)); m.flat("Terrace", rect(a, b, -127, -81.5), y)
        l, r = sorted((OX + s * 30, OX + s * 35)); m.block("Lawn", l, r, y, y + .35, -124, -110)
        l, r = sorted((OX + s * 26.8, OX + s * 40)); g = rect(l, r, -107.5, -83); m.flat("Glass", g, y + .5); m.wall("Metal", g, y, y + .5)   # atrium roof
        for i in range(8): x = l + (r - l) * i / 7; m.block("Metal", x - .07, x + .07, y + .48, y + .7, -107.5, -83)
        for i in range(10): z = -107.5 + 24.5 * i / 9; m.block("Metal", l, r, y + .48, y + .66, z - .06, z + .06)
        l, r = sorted((OX + s * 40.6, OX + s * 46.6)); q = rect(l, r, -125, -116.4)                                                    # small green canopy on the terrace
        m.prism("Metal", q, y + 3.4, y + 3.8, bottom=True); m.moulding("Rib", q, [(0, y + 3.7), (.3, y + 3.75), (.3, y + 3.95), (0, y + 4)]); m.flat("Rib", q, y + 3.98)
        for x, z in ((l + .5, -124.4), (r - .5, -124.4), (l + .5, -117), (r - .5, -117)): m.block("Metal", x - .15, x + .15, y, y + 3.4, z - .15, z + .15)
        for i in range(3): z = -114 + i * 2.6; m.block("Plant", *sorted((OX + s * 42, OX + s * 45.6)), y, y + 1.7, z, z + 2)
    # low link roof on the plaza side, in front of the shaft, with planters
    m.flat("Terrace", rect(OX - 24, OX + 24, -80.6, -58.2), 27.9); e = [q for q in edges(rect(OX - 48, OX + 48, -131, -80)) if q.n[1] > .9]
    for i in range(6): x = OX - 17.5 + i * 7; m.block("Stone", x - 1.6, x + 1.6, 27.9, 28.6, -63.4, -61.4); m.block("Lawn", x - 1.4, x + 1.4, 28.5, 28.75, -63.2, -61.6)
    for x0, x1 in ((OX - 24.2, OX - 23), (OX + 23, OX + 24.2)): m.block("Stone", x0, x1, 27, 31, -81.7, -80.6)
    for s in (-1, 1): a, b = sorted((OX + s * 22, OX + s * 24.6)); m.block("Stone", a, b, 25, 30.62, -131, -126)


crown()
for x in (OX - 36, OX + 36): corner(x, ZR, 14, True); corner(x, ZF, 13.25, False)
flank(1); flank(-1); plaza_front(); rear(); gate(); fence(-67, -42.6); fence(-81.5, -77.5); fence(-2.6, 33); enclosures(); booth(-62, -166); flags(); roofs()
boom(-76.8, -163.6, 1, 9)
m.collider(octo(25.6, 4.5), 27, 95.5); m.collider(octo(24.4, 4.5), 95.5, 208); m.collider(octo(23.6, 8), 208, 262); m.collider(rect(OX - 48.5, OX + 48.5, -126, -81), -7, 30.6)
if __name__ == "__main__": m.export()
