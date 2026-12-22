"""Blocks I and J: joined podium, glass waists, two framed towers. Spec: notes/facades-west.md (measured levels), ne.md."""
from ornament import *

RING = [(-323.8, -40.2), (-296.1, -13), (-189, -13), (-189, -76.5), (-223.6, -76.5), (-223.6, -34), (-255.3, -34), (-269.3, -47.7), (-262.3, -56.7), (-285.5, -79.6)]
I, J = obb(-290.5, -51, 36.6, 58, 44), obb(-205.3, -50.5, 36.8, 59)


def materials(m):
    m.mat("Frame", "Concrete", (203, 190, 180)); m.mat("FrameShade", "Concrete", (150, 138, 130)); m.mat("Spandrel", "SmoothPlastic", (188, 154, 140))
    m.mat("Glass", "Glass", (66, 96, 114), .22); m.mat("Waist", "Glass", (70, 116, 122), .2); m.mat("Dark", "Metal", (62, 60, 60)); m.mat("Eave", "Metal", (92, 84, 80))
    m.mat("Fin", "Concrete", (222, 216, 205)); m.mat("Mauve", "SmoothPlastic", (164, 140, 134)); m.mat("Lime", "Limestone", (214, 193, 166)); m.mat("LimeRelief", "Limestone", (226, 207, 182))
    m.mat("Shop", "Glass", (60, 66, 68), .12); m.mat("Bronze", "Metal", (120, 98, 78), .1); m.mat("Louvre", "Metal", (130, 128, 124)); m.mat("Roof", "Concrete", (120, 118, 116))
    m.mat("Solar", "Glass", (28, 36, 58), .15); m.mat("Plant", "Metal", (186, 186, 182)); m.mat("Clear", "Glass", (170, 196, 196), .1, .55); m.mat("DoorGlass", "Glass", (80, 90, 92), .1); m.mat("Lattice", "SmoothPlastic", (206, 194, 178)); m.mat("Lit", "Neon", (255, 226, 178))


def tower(m, ring, storeys, y0, frame_top, slots):
    """y0 = underside of the frame, 1.1 m base beam, storeys of 4.13 m grouped 3 at the top and pairs below."""
    base = y0 + 1.1; h = (frame_top - 1.9 - base) / storeys
    groups, k = [(storeys - 3, storeys)], storeys - 3
    while k > 0: groups.append((max(0, k - 2), k)); k -= 2
    groups = groups[::-1]; E = edges(ring)
    def face(e, t0, t1, n):
        side = 1.2; p = (t1 - t0 - 2 * side) / n; pier = .6
        cols = [(t0 + side + i * p + pier / 2, t0 + side + (i + 1) * p - pier / 2) for i in range(n)]
        rows = [(base + a * h + .3, base + b * h - .3) for a, b in groups]
        m.windows(e, "Frame", "Glass", cols, rows, 0, .55, t0, t1, y0, frame_top)
        for a, b in groups:
            for s in range(a + 1, b):                                  # pink-bronze spandrels inside a group
                y = base + s * h
                for c0, c1 in cols: m.rib("Spandrel", e, c0, c1, y - .5, y + .4, -.55, -.25, "ftb")
            m.rib("Frame", e, t0, t1, base + b * h - .22, base + b * h + .22, 0, .22, "ftblr")   # double rail between groups
        for s in range(storeys):
            for f in (.24, .84):
                y = base + (s + f) * h
                for c0, c1 in cols: m.rib("Dark", e, c0, c1, y - .035, y + .035, -.55, -.48, "ft")
        for c0, c1 in cols[1:]: m.panel("FrameShade", e, c0 - pier / 2 - .05, c0 - pier / 2 + .05, base + .3, frame_top - 2.2, .03)
    for i, e in enumerate(E):
        if e.L < 40: face(e, 0, e.L, 14); continue
        # long faces: 14 windows, a recessed glass slot, 5 windows
        short = 5 * (e.L - 3 - 4.8) / 19 + 2.4; a = short if slots[i] else e.L - short - 3
        face(e, 0, a, 5 if slots[i] else 14); face(e, a + 3, e.L, 14 if slots[i] else 5)
        curtain(m, e, "Waist", "Dark", a, a + 3, y0, frame_top - .6, -1.2, 1.5, h / 2)
        A = e.at
        m.quad("Frame", A(a, y0, 0), A(a, frame_top, 0), A(a, frame_top, -1.2), A(a, y0, -1.2)); m.quad("Frame", A(a + 3, y0, -1.2), A(a + 3, frame_top, -1.2), A(a + 3, frame_top, 0), A(a + 3, y0, 0))
    m.flat("Dark", ring, y0, False); m.flat("Roof", ring, frame_top)
    gap = offset(ring, -1.6)                                            # recessed louvred gap, posts, floating roof slab
    m.wall("Louvre", gap, frame_top, frame_top + 3.5)
    for e in edges(gap):
        for y in range(6): m.rib("Dark", e, 0, e.L, frame_top + .35 + y * .55, frame_top + .5 + y * .55, 0, .12, "ftb")
    for e in edges(offset(ring, -.6)):
        for t in bays(e.L, 4.84): m.fin("Frame", e, t, .5, frame_top, frame_top + 3.5, -.5, 0, "")
    top = frame_top + 3.5
    m.moulding("Eave", ring, [(-1.6, top), (1.1, top + .35), (1.35, top + .55), (1.35, top + 1.5)]); m.flat("Roof", offset(ring, 1.35), top + 1.5)
    return top + 1.5


def plant(m, ring, y, solar):
    """Raised plant box, fan chillers and a solar field in the tower's own axes."""
    e = max(edges(ring), key=lambda q: q.L); W = 36.6
    def box(key, t0, t1, d0, d1, h):
        r = [e.plan(t0, -d0), e.plan(t1, -d0), e.plan(t1, -d1), e.plan(t0, -d1)]; m.prism(key, r, y, y + h)
    box("Louvre", 22, 36, 13, 23, 3); box("Plant", 24, 30, 15, 21, 4.2)
    for i in range(3):
        for j in range(2): box("Plant", 41 + i * 4, 44 + i * 4, 9 + j * 11, 16 + j * 11, 2)
    if solar:
        for i in range(6):
            for j in range(11):
                t, d = 3 + i * 2.6, 4 + j * 2.6; P = [e.at(t, y + .35, -d), e.at(t + 1.7, y + 1, -d), e.at(t + 1.7, y + 1, -d - 2.3), e.at(t, y + .35, -d - 2.3)]
                m.quad("Solar", *P); m.quad("Louvre", *P[::-1])


def podium(m):
    m.flat("Roof", RING, 23.6)
    E = edges(RING); P0 = nearest(E, -310, -26.6); k = E.index(P0); E = E[k:] + E[:k]      # start at the portal face
    link = [nearest(E, *q) for q in ((-239.4, -34), (-262.3, -40.9), (-265.8, -52.2))]     # court faces at the back are the glass link
    m.wall("Dark", offset(RING, -.62), 0, 23)
    for i, e in enumerate(E):
        low = 0 if e is P0 or (e.p[1] + e.q[1]) / 2 > -14 else -7
        if e in link:                                                   # three-tier recessed glazing
            for a, b in ((-7, 0), (0, 9.5), (10.4, 22.6)): curtain(m, e, "Waist", "Dark", 0, e.L, a, b, 0, 1.6, 2.4)
            m.rib("Mauve", e, 0, e.L, -.45, .45, 0, .3, "ftb"); continue
        portal = i == 0
        lo, hi = (e.L / 2 - 12.6, e.L / 2 + 12.6) if portal else (1e9, 1e9)
        inside = lambda t: lo < t < hi
        # shop order: ribbed pilaster groups on mauve panels, 5-light glazing, bronze band, frieze
        B = bays(e.L, 9.2)
        for a, b in zip(B, B[1:]):
            g0, g1 = a + 1.3, b - 1.3
            if inside(a) and inside(b): continue
            for y0, y1 in ((0, 4.1), (4.7, 7.9)):
                curtain(m, e, "Shop", "Dark", g0, g1, y0, y1, -.5, (g1 - g0) / 5, 9)
            m.rib("Bronze", e, g0, g1, 4.1, 4.7, -.5, -.2, "ftb"); m.panel("Mauve", e, g0, g1, 7.9, 9.5, -.3); m.rib("Mauve", e, g0, g1, 7.86, 7.9, -.5, -.3, "b"); frieze(m, "Lattice", e, g0, g1, 8.1, 9, -.26)
            if low < 0: curtain(m, e, "Shop", "Dark", g0, g1, -7, -.45, -.5, (g1 - g0) / 5, 3); m.rib("Mauve", e, a, b, -.45, .45, -.5, .12, "ftb")
        for k, t in enumerate(B):
            if inside(t): continue
            a, b = max(0, t - 1.3), min(e.L, t + 1.3); m.rib("Mauve", e, a, b, low, 9.5, -.5, -.05, "flr")
            for q in (-.95, -.32, .32, .95):
                if 0.2 < t + q < e.L - .2: m.fin("Fin", e, t + q, .34, low, 9.5, -.05, .3)
        # two fin rows with a stone ledge between; the corner bay stays plain glass
        n = max(3, round(e.L / 2.1)); p = e.L / n
        for y0, y1 in ((10.4, 14.4), (15, 22.6)):
            m.panel("Glass", e, 0, e.L, y0, y1, -.6)
            for f in ((.5,) if y1 < 15 else (.25, .5, .75)): y = y0 + (y1 - y0) * f; m.rib("Dark", e, 0, e.L, y - .04, y + .04, -.6, -.52, "ft")
        for k in range(1, n):
            t = k * p; c = portal and abs(t - e.L / 2) < 6.2; s = portal and abs(t - e.L / 2) < 12.6
            if not s: m.fin("Fin", e, t, .65, 10.4, 14.4, -.6, .3)
            m.fin("Fin", e, t, .65, 19.4 if c else 15, 22.6, -.6, .3)
        spans = [(0, lo), (hi, e.L)] if portal else [(0, e.L)]
        for a, b in spans: m.rib("Fin", e, a, b, 14.4, 15, -.6, .55, "ftblr")
        if portal: triple(m, e)
    # thin stepped canopy at 9.5-10.4 (interrupted by the triple portal) and the deep eave at 22.6-23.6
    e0 = E[0]                                                           # the canopy is an open path that starts and ends beside the portal
    path = [e0.plan(e0.L / 2 + 12.6)] + [e.p for e in E[1:]] + [e0.p, e0.plan(e0.L / 2 - 12.6)]
    m.moulding("Eave", path, [(-.6, 9.5), (2.3, 9.62), (2.3, 9.9), (2.6, 9.9), (2.6, 10.2), (2.8, 10.2), (2.8, 10.4), (-.6, 10.42)], closed=False)
    m.moulding("Eave", RING, [(-.6, 22.6), (2.3, 22.75), (2.3, 23.05), (2.6, 23.05), (2.6, 23.35), (2.8, 23.35), (2.8, 23.6), (-.6, 23.62)])
    for e in E:                                                         # relief coffers in the eave soffit
        for t in bays(e.L, 4.5)[1:-1]:
            a = [e.at(t + x, 22.6 + .15 * (d + .6) / 2.9 - .03, d) for x, d in ((-.7, .3), (.7, .3), (.7, 1.7), (-.7, 1.7))]; m.quad("Mauve", *a)


def triple(m, e):
    """Three stone portals on the axis of the fountain court."""
    c = e.L / 2
    def frame(t0, t1, y1, o0, o1, oy, d):
        for a, b, q0, q1 in ((t0, o0, 0, y1), (o1, t1, 0, y1), (o0, o1, oy, y1)): m.panel("Lime", e, a, b, q0, q1, d)
        A = e.at
        m.quad("Lime", A(t0, 0, -.6), A(t0, y1, -.6), A(t0, y1, d), A(t0, 0, d)); m.quad("Lime", A(t1, 0, d), A(t1, y1, d), A(t1, y1, -.6), A(t1, 0, -.6)); m.rib("Lime", e, t0, t1, y1 - .01, y1, -.6, d, "t")
        k = "Dark" if t1 - t0 < 11 else "Lime"
        m.quad(k, A(o0, 0, d), A(o0, oy, d), A(o0, oy, -.6), A(o0, 0, -.6)); m.quad(k, A(o1, 0, -.6), A(o1, oy, -.6), A(o1, oy, d), A(o1, 0, d)); m.quad(k, A(o0, oy, -.6), A(o0, oy, d), A(o1, oy, d), A(o1, oy, -.6))
        curtain(m, e, "Glass", "Dark", o0, o1, 0, oy, -.55, 1.3, 1.65)
    for s in (-1, 1):
        a, b = sorted((c + s * 6.05, c + s * 12.6)); o = sorted((c + s * 6.75, c + s * 9.75)); frame(a, b, 14.8, o[0], o[1], 11.9, .5)
        inlay(m, "LimeRelief", e, c + s * 12.2, 14.3, -s, 5.4, 5.2, .53, 3, .45)
    frame(c - 6.05, c + 6.05, 19.2, c - 3.9, c + 3.9, 16.5, 1)
    for a, b in ((c - 5.75, c - 4.3), (c + 4.3, c + 5.75)): pentagons(m, "LimeRelief", e, a, b, .5, 16.4, 1.04)
    pentagons(m, "LimeRelief", e, c - 5.7, c + 5.7, 16.9, 17.9, 1.04, False); pentagons(m, "LimeRelief", e, c - 5.7, c + 5.7, 17.95, 18.95, 1.04, False)
    glass_canopy(m, e, c - 3.7, c + 3.7, 5.5, -.5, 2.6, "Louvre", "Clear", 7, 3.6); revolving(m, e, c, 0, -.4)


def street_portal(m, e, t):
    """Stone gate with two rosettes on the shopping street."""
    for a, b, y0, y1 in ((t - 4.5, t - 2.7, 0, 13), (t + 2.7, t + 4.5, 0, 13), (t - 2.7, t + 2.7, 11, 13)): m.rib("Lime", e, a, b, y0, y1, -.6, 1.1, "flrtb")
    curtain(m, e, "Glass", "Dark", t - 2.7, t + 2.7, 0, 11, .1, 1.35, 1.8)
    for s in (-1, 1): rosette(m, "LimeRelief", e, t + s * 3.6, 12, 1.1, .6)
    glass_canopy(m, e, t - 2.6, t + 2.6, 5.4, .1, 3, "Louvre", "Clear", 5); revolving(m, e, t, 0, .4, 1.4, 3.4)


m = Model("BlocksIJ"); materials(m); podium(m)
S = nearest(edges(RING), -242.5, -13); street_portal(m, S, 71)
for ring, storeys, top, solar in ((I, 13, 86.4, False), (J, 17, 105.0, True)):
    w = offset(ring, -1.4); m.flat("Dark", w, 23.65)
    for e in edges(w): curtain(m, e, "Waist", "Dark", 0, e.L, 23.6, 30.5, 0, 2.1, 1.72)
    L = edges(ring); y = tower(m, ring, storeys, 30.5, top, [q.n[0] > 0 if ring is J else q.n[1] < 0 for q in L]); plant(m, ring, y, solar)
m.collider(RING, -7, 23.6); m.collider(I, 30.5, 91); m.collider(J, 30.5, 109.5)
m.export()
