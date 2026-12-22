"""Blocks I and J: joined podium, glass waists, two framed towers. Spec: notes/facades-west.md (measured levels), ne.md."""
from ornament import *

RING = [(-323.8, -40.2), (-296.1, -13), (-189, -13), (-189, -76.5), (-223.6, -76.5), (-223.6, -34), (-255.3, -34), (-269.3, -47.7), (-262.3, -56.7), (-285.5, -79.6)]
I_BOX, J_BOX = (-290.5, -51, 36.6, 58, 44), (-205.3, -50.5, 36.8, 59, 0)      # -l/2 is the ring-road end


def materials(m):
    m.mat("Frame", "Concrete", (196, 182, 175)); m.mat("FrameShade", "Concrete", (126, 115, 108)); m.mat("Spandrel", "SmoothPlastic", (168, 149, 141))
    m.mat("Glass", "Glass", (66, 96, 114), .22); m.mat("Waist", "Glass", (70, 116, 122), .2); m.mat("Dark", "Metal", (62, 60, 60)); m.mat("Eave", "Metal", (92, 84, 80))
    m.mat("Fin", "Concrete", (222, 216, 205)); m.mat("Mauve", "SmoothPlastic", (164, 140, 134)); m.mat("Lime", "Limestone", (214, 193, 166)); m.mat("LimeRelief", "Limestone", (226, 207, 182))
    m.mat("Shop", "Glass", (60, 66, 68), .12); m.mat("Bronze", "Metal", (120, 98, 78), .1); m.mat("Louvre", "Metal", (130, 128, 124)); m.mat("Roof", "Concrete", (120, 118, 116))
    m.mat("Solar", "Glass", (28, 36, 58), .15); m.mat("Plant", "Metal", (186, 186, 182)); m.mat("Clear", "Glass", (170, 196, 196), .1, .55); m.mat("DoorGlass", "Glass", (80, 90, 92), .1); m.mat("Lattice", "SmoothPlastic", (206, 194, 178)); m.mat("Lit", "Neon", (255, 226, 178))
    m.mat("Slot", "Glass", (72, 104, 112), .14); m.mat("Link", "Glass", (150, 170, 182), .25); m.mat("RoofRim", "Concrete", (150, 152, 153))


def slab_face(m, e, n, storeys, triple_top, y0, top):
    """Framed window wall, read off the architects' elevation: a flat stone border, and inside it twin piers with dark cheeks, glass 0.34 behind,
    set-back spandrels and a double rail in front of every second floor."""
    base, head, side, deep = y0 + 1.1, top - 1.9, 1.2, .34      # deeper glass vanishes behind the piers in the steep street views (ne-02)
    h, p, A = (head - base) / storeys, (e.L - 2 * side) / n, e.at
    s0, s1 = side, e.L - side
    for a, b, c, d in ((0, s0, y0, top), (s1, e.L, y0, top), (s0, s1, y0, base), (s0, s1, head, top)): m.panel("Frame", e, a, b, c, d)
    m.quad("Frame", A(s0, base, 0), A(s0, head, 0), A(s0, head, -deep), A(s0, base, -deep)); m.quad("Frame", A(s1, base, -deep), A(s1, head, -deep), A(s1, head, 0), A(s1, base, 0))
    m.quad("Frame", A(s0, head, -deep), A(s0, head, 0), A(s1, head, 0), A(s1, head, -deep)); m.quad("Frame", A(s0, base, 0), A(s0, base, -deep), A(s1, base, -deep), A(s1, base, 0))
    m.panel("Glass", e, s0, s1, base, head, -deep)
    for k in range(n + 1):                                              # two strips with a shaded groove; one strip beside the border
        t = s0 + k * p
        for q in ((.3,) if k == 0 else (-.3,) if k == n else (-.18, .18)): m.rib("Frame", e, t + q - .125, t + q + .125, base, head, -deep, -.02, "f"); m.rib("FrameShade", e, t + q - .125, t + q + .125, base, head, -deep, -.02, "lr")
        a, b = (t, t + .19) if k == 0 else (t - .19, t) if k == n else (t - .08, t + .08); m.panel("FrameShade", e, a, b, base, head, -.13)
    solid = {storeys - 3} if triple_top else {storeys - 2}
    while min(solid) > 1: solid.add(min(solid) - 2)
    for s in range(1, storeys):
        y = base + s * h
        if s in solid:
            for a, b in ((-.36, -.09), (.09, .36)): m.rib("Frame", e, s0 - .12, s1 + .12, y + a, y + b, -.12, .1, "ftblr")
            m.rib("Dark", e, s0, s1, y - .3, y + .3, -deep, -.08, "ftb")
        else:
            m.rib("Spandrel", e, s0, s1, y - .5, y + .4, -deep, -.26, "ftb")
            for k in range(n): m.panel("FrameShade", e, s0 + (k + 1) * p - .75, s0 + (k + 1) * p - .3, y - .5, y + .4, -.2)
    for s in range(storeys):
        for f in (.24, .84): y = base + (s + f) * h; m.rib("Dark", e, s0, s1, y - .035, y + .035, -deep, -deep + .07, "ft")


def tower(m, cx, cz, w, l, yaw, storeys, near, frame_top):
    """Two framed slabs on one glass core, under one roof. The slab at the ring road starts at Y 30.5, the slab at the plaza hangs one
    storey lower; both end at frame_top. Between them a recess 7.5 m wide and 1.2 m deep runs the full height of both long sides.
    near = windows on the long side of the ring-road slab (the other one gets the rest of 19)."""
    c, s = cos(radians(yaw)), sin(radians(yaw)); back, notch = 1.95, 1.2
    def plan(u0, u1, v0, v1): return ccw([(cx + u * c - v * s, cz + u * s + v * c) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
    size = {14: w, 5: 14.4}; h = (frame_top - 1.9 - 31.6) / storeys; low = 30.5 - h; H = w / 2
    v1, v2 = -l / 2 + size[near], l / 2 - size[19 - near]                # the recess lies between v1 and v2
    slabs = ((plan(-H, H, -l / 2, v1), near, storeys, 30.5), (plan(-H, H, v2, l / 2), 19 - near, storeys + 1, low))
    whole = plan(-H, H, -l / 2, l / 2); mid = (cx - (v1 + v2) / 2 * s, cz + (v1 + v2) / 2 * c)
    for ring, n, count, y0 in slabs:
        E = edges(ring); inner = nearest(E, *mid)
        for e in E:
            if e is inner:                                              # only the two returns show beside the recessed glass
                for a, b in ((0, notch + .1), (e.L - notch - .1, e.L)):
                    m.panel("Frame", e, a, b, y0, frame_top)
                    for k in range(2, count, 2): y = frame_top - 1.9 - k * h; m.panel("FrameShade", e, a, b, y - .03, y + .03, .06)
                m.panel("Frame", e, notch + .1, e.L - notch - .1, frame_top - .4, frame_top)      # step up from the recess roof
            else: slab_face(m, e, 14 if abs(e.L - w) < .01 else n, count, (count % 2) == 1, y0, frame_top)
        m.flat("Dark", ring, y0, False); m.flat("Roof", ring, frame_top); m.moulding("Frame", offset(ring, -.6), [(0, frame_top), (0, frame_top + .45), (-.5, frame_top + .45), (-.5, frame_top)])
        m.collider(ring, y0, frame_top)
    core = offset(whole, -back)
    along = lambda q: (q[0] - cx) * -s + (q[1] - cz) * c                 # position on the long axis, ring road negative
    for e in edges(core):
        ends = [30.5 if along(q) < 0 else low for q in (e.p, e.q)]
        if e.L < w: curtain(m, e, "Waist", "Dark", 0, e.L, 23.6, ends[0], 0, 2.1, 1.72); continue
        a, b = sorted(abs(along(e.p) - v) for v in (v1, v2))
        curtain(m, e, "Waist", "Dark", 0, a, 23.6, ends[0], 0, 2.1, 1.72); curtain(m, e, "Waist", "Dark", b, e.L, 23.6, ends[1], 0, 2.1, 1.72)
        out = back - notch
        curtain(m, e, "Slot", "Dark", a, b, 23.6, frame_top - .3, out, 1.45, h / 2); m.rib("Slot", e, a, b, 23.6, max(ends), 0, out, "lr")
    m.flat("Roof", plan(-H + notch, H - notch, v1, v2), frame_top - .3)
    # open plant storey: posts and louvres stand far back, so the sky shows over the recess; the roof edge is flush with the stone
    top = frame_top + 3.5; screen = offset(whole, -4.7)
    m.collider(core, 23.6, frame_top)
    m.wall("Dark", screen, frame_top - .3, top)
    for e in edges(screen):
        for t in bays(e.L, 1.25): m.fin("Louvre", e, t, .16, frame_top, top, 0, .22)
        m.rib("Louvre", e, 0, e.L, top - .5, top - .2, 0, .3, "fb")
    for e in edges(offset(whole, -3.5)):
        for t in bays(e.L - .9, 11)[:-1]: m.fin("Frame", e, t + .45, .9, frame_top, top, -.9, 0)
        for t in bays(e.L - .9, 11)[:-1]: m.rib("Frame", e, t, t + .9, frame_top, top, -.9, 0, "k")
    m.moulding("Eave", whole, [(-4.9, top), (-.3, top), (0, top + .2)]); m.wall("RoofRim", whole, top + .2, top + 1.5)
    roof(m, plan, H, l / 2, top + 1.5)


def roof(m, plan, H, V, y):
    """Wide rim round an open well 3 m deep: dark plant house, fans at the ring-road end, plant along both sides, solar rows on the
    plaza end of the rim. Read off the rectified satellite view of J (satellite-40); drone-01 shows the same on I. V = half length."""
    u, v0, v1, low = H - 6.1, 6 - V, V - 16, y - 3
    well = plan(-u, u, v0, v1)
    m.flat("RoofRim", plan(-H, H, -V, V), y, True, [well]); m.wall("Eave", well, low, y, inward=True); m.flat("Dark", well, low)
    for q in ((-H, H, -V, v0), (-H, H, v1, V), (-H, -u, v0, v1), (u, H, v0, v1)): m.collider(plan(*q), y - 1.5, y)
    m.collider(plan(-u, u, v0, v1), y - 5, low)
    def box(key, a, b, c, d, h, base=low): m.prism(key, plan(a, b, c, d), base, h)
    house = (-6, 7, v0 + 11, v0 + 30); box("Roof", *house, y + 2); m.collider(plan(*house), low, y + 2)
    for a, b, c, d, h in ((-4.5, -1.5, 13, 16, .9), (1, 4, 14, 16, .7), (-3, 0, 22, 25, .6)): box("Plant", a, b, v0 + c, v0 + d, y + 2 + h, y + 2)
    for a in (-9.2, .2, 9.2):                                            # three large fans
        box("Plant", a - 2.6, a + 2.6, v0 + 1.3, v0 + 6.5, y - 1.1); x, z = plan(a, a, v0 + 3.9, v0 + 3.9)[0]; m.flat("Dark", circle(x, z, 1.9, 12), y - 1.02)
    for s in (-1, 1):
        for k, h in enumerate((.9, 1.3, .7, 1.1)): a, b = sorted((s * 8.2, s * (u - .7))); box("Louvre", a, b, v0 + 10 + k * 6.6, v0 + 14.6 + k * 6.6, y - h)
    for c in (8, v1 - v0 - 5.5): box("Roof", -u, u, v0 + c, v0 + c + 1.2, y - .5)      # service bridges
    for a, b in ((-5, -1.5), (0, 4.5)): box("Plant", a, b, v1 - 3.4, v1 - 1, y - .8)
    for i in range(11):
        for j in range(4):
            a, c = -10.9 + i * 2, V - 12.4 + j * 2.2; P = []
            for p, q, h in ((a, c, .8), (a, c + 1.8, .25), (a + 1.8, c + 1.8, .25), (a + 1.8, c, .8)): x, z = plan(p, p, q, q)[0]; P.append((x, y + h, z))
            m.quad("Solar", *P); m.quad("Louvre", *P[::-1])


def podium(m):
    m.flat("Roof", RING, 23.6)
    E = edges(RING); P0 = nearest(E, -310, -26.6); k = E.index(P0); E = E[k:] + E[:k]      # start at the portal face
    link = [nearest(E, *q) for q in ((-239.4, -34), (-262.3, -40.9), (-265.8, -52.2))]     # court faces at the back are the glass link
    m.wall("Dark", offset(RING, -.62), 0, 23)
    for i, e in enumerate(E):
        low = 0 if e is P0 or (e.p[1] + e.q[1]) / 2 > -14 else -7
        if e in link:                                                   # three-tier recessed glazing
            for a, b in ((-7, 0), (0, 9.5), (10.4, 22.6)): curtain(m, e, "Link", "Dark", 0, e.L, a, b, 0, 1.6, 2.4)
            m.rib("Mauve", e, 0, e.L, -.45, .45, 0, .3, "ftb")
            for a, b in ((8.75, 9.6), (21.75, 22.7)): m.rib("Dark", e, 0, e.L, a, b, 0, .55, "ftb")   # the dark bands that tie the towers together
            continue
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
for (cx, cz, w, l, yaw), storeys, near, top in ((I_BOX, 12, 14, 86.4), (J_BOX, 17, 5, 105.0)):
    tower(m, cx, cz, w, l, yaw, storeys, near, top)
m.collider(RING, -7, 23.6)
m.export()
