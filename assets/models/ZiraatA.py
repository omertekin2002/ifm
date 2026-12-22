"""Ziraat tower A (taller, road end free-standing down to the ring road, roof garden inside its south-west rim)."""
from ziraat_common import *

T = Tower("ZiraatA", (-53, 98), 202, 212, 201.2, -7)
m = T.m
T.body({1: -7, -1: 34}); T.patches((39, 120.2, 192.2), (1,)); T.patches((120.2, 192.2), (-1,)); T.crown(); T.logo()


def base():
    """Lobby round the road end: clear glazing with doors under a shallow glass canopy that carries a line of gold light."""
    I = [2] + list(range(3, 23)); K = lambda y, e: (lambda u: (y, e))
    T.skin("Clear", I, K(.45, .1), K(.75, 2.6), 1) ; T.skin("Clear", I, K(.75, 2.6), K(.82, 2.6), 1); T.skin("Clear", I, K(.40, .1), K(.70, 2.6), 1, True)
    T.skin("Rim", I, K(.62, 2.62), K(.86, 2.66), 1); T.skin("Rim", I, K(.86, 2.66), K(.86, 2.5), 1); T.skin("Rim", I, K(.62, 2.5), K(.62, 2.62), 1)
    T.skin("Gold", I, K(.02, 1.5), K(.32, 1.5), 1); T.skin("Rim", I, K(.32, 1.55), K(.42, .1), 1); T.skin("Rim", I, K(.04, .1), K(.02, 1.5), 1, False)
    for i in range(2, 23):
        for f in ((0,) if i < 4 or 10 <= i < 14 else (0, .5)): m.beam("Rim", T.pt(i + f, .42, .1), T.pt(i + f, .66, 2.55), .1, .16, False)
    T.skin("Spandrel", I, K(-7, .24), K(-6.75, .24), 1); T.skin("Spandrel", I, K(-3.45, .24), K(-3.3, .24), 1)
    for u in (10.6, 11.6, 12.4, 13.4):                                     # paired doors
        p, q = T.pt(u - .22, -7, .26), T.pt(u + .22, -7, .26); e = Edge((p[0], p[2]), (q[0], q[2])); m.panel("Dark", e, 0, e.L, -6.95, -4.2, .02)
        for t in (0, e.L / 2, e.L): m.fin("Rim", e, t, .12, -6.95, -4.1, 0, .14)
        m.rib("Rim", e, 0, e.L, -4.25, -4.1, 0, .14, "ftb"); m.fin("Rim", e, e.L / 2 - .2, .05, -6.2, -5, .14, .2); m.fin("Rim", e, e.L / 2 + .2, .05, -6.2, -5, .14, .2)


def garden():
    """Cream paving, two oval rooflights, curved beds with seats, pergola in front of the plant house."""
    F = T.floor; X, Z = T.o; T.core(-8.3, 8.3, -15, 15.5, 206.2)
    oval = lambda x, z, a, b, n=20: ccw([(X + x + a * cos(k * tau / n), Z + z + b * sin(k * tau / n)) for k in range(n)])
    for s in (-1, 1):
        o = oval(s * 12, 17, 2.3, 3.3); m.moulding("Rim", o, [(0, F), (.3, F), (.3, F + .55), (-.3, F + .7), (-.3, F + .55)]); m.flat("Disc", offset(o, -.25), F + .56)
        for a, b in ((-.7, 0), (.7, 0)): m.block("Rim", X + s * 12 + a - .03, X + s * 12 + a + .03, F + .56, F + .62, Z + 14.1, Z + 19.9)
        for z in (-1.4, 0, 1.4): m.block("Rim", X + s * 12 - 2.1, X + s * 12 + 2.1, F + .56, F + .61, Z + 17 + z - .03, Z + 17 + z + .03)
        arc = lambda r, h: [(X + s * (3 + r * cos(a)), h, Z + 15 + r * 1.02 * sin(a)) for a in (radians(34 + 40 * k / 9) for k in range(10))]     # bed along the rim
        q = arc(10.9, F + .55) + arc(12.9, F + .55)[::-1]; m.poly("Green", q); g = ccw([(p[0], p[2]) for p in q]); m.wall("Rim", g, F, F + .6)
        for k in range(5):
            a = radians(37 + 8.5 * k); r = 11.9 if k % 2 else 12.3; x, z = X + s * (3 + r * cos(a)), Z + 15 + r * sin(a); m.lathe("Green", x, z, [(.2, F + .5), (.95, F + 1.2), (.75, F + 2), (.05, F + 2.5)], 7)
        T.box("Paving", *sorted((s * 8.6, s * 10.4)), 21, 22.2, F, F + .45)
        T.box("Duct", *sorted((s * 9.4, s * 10.6)), -14, 7, F + .5, F + 1.5); [T.box("Plant", *sorted((s * 11.6, s * 14.2)), z, z + 3.4, F, F + 1.9) for z in (-13, -8.4, -3.8)]
    for x in (-2.6, 2.6):
        for z in (17, 23): T.box("Rim", x - .1, x + .1, z - .1, z + .1, F, F + 2.7)
    for x in (-2.6, 2.6): T.box("Rim", x - .1, x + .1, 16.9, 23.1, F + 2.7, F + 2.95)
    for i in range(13): z = 17.2 + i * .47; T.box("Wood" if i % 4 else "Rim", -2.8, 2.8, z - .09, z + .09, F + 2.95, F + 3.1)
    T.box("Wood", -2, 2, 17.6, 18.2, F, F + .5)
    for i in range(5): T.fan(-8 + i * 4, -20.5, 1.45, F, 2.2)
    for i in range(3): T.box("Duct", -9 + i * 6.4, -4.6 + i * 6.4, -26, -23.4, F, F + 2.4)


base(); garden(); T.finish(-7)
