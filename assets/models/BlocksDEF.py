"""Parcel 3328/2. Campus v2 coordinates, heights above the pedestrian spine.
The architectural section sets slab levels. The exposed precast sills and
the lower court entrance follow the as-built elevations (SW views 08/10/14).
"""

import random
from math import atan2, cos, degrees, hypot, pi, sin, tau

import numpy as np
from kit import Edge, Model, bays, ccw, circle, edges, nearest, obb, offset, rect
from ornament import curtain, glass_canopy, revolving, strap
from site_levels import base

POD = ccw(
    [
        (-189.8, 10.4),
        (-295.5, 10.8),
        (-383.2, 101.5),
        (-357.4, 129.2),
        (-342.7, 129.2),
        (-270.5, 56.3),
        (-236.4, 56.3),
        (-236.4, 110.7),
        (-189.8, 110.7),
    ]
)
D = rect(-228.6, -187.7, 17, 75.8)
CUT = ccw([(-209.4, 17), (-187.7, 17), (-187.7, 75.8), (-228.6, 75.8), (-228.6, 36.2)])
E = ccw([(-286.2, 13.9), (-256.1, 43.3), (-290.65, 78.35), (-320.55, 48.75)])
F = ccw([(-337.1, 65.5), (-306.9, 94.9), (-334.6, 123.5), (-363.6, 123.5), (-379.2, 107.9)])
COURT = nearest(edges(POD), -305, 92)
ANNEX = Edge((-278.4, 71.3), (-311.5, 104.4))
A = ccw([ANNEX.p, ANNEX.q, ANNEX.plan(ANNEX.L, -6.7), ANNEX.plan(0, -6.7)])
BRIDGE = Edge(nearest(edges(E), -274, 62).q, nearest(edges(F), -321, 109).p)
LINK = ccw(
    [
        BRIDGE.plan(t, d)
        for t, d in [
            (-3, -4.5),
            (6.8, -4.5),
            (6.8, -3),
            (15.9, -3),
            (15.9, -4.5),
            (BRIDGE.L + 3, -4.5),
            (BRIDGE.L + 3, -33),
            (-3, -33),
        ]
    ]
)
DECK, PLINTH = 33.2, 36.4


def palette(m):
    m.mat("Precast", "Limestone", (184, 172, 163))
    m.mat("White", "Concrete", (225, 222, 215))
    m.mat("Band", "Metal", (158, 158, 152))
    m.mat("Fin", "Metal", (83, 85, 83))
    m.mat("Frame", "Metal", (44, 50, 52))
    m.mat("Teal", "Glass", (98, 133, 136), 0.22)
    m.mat("Shadow", "Glass", (66, 91, 95), 0.14)
    m.mat("Link", "Glass", (82, 114, 129), 0.21)
    m.mat("Window", "Glass", (108, 124, 131), 0.18)
    m.mat("Roof", "Concrete", (163, 154, 145))
    m.mat("Screen", "Metal", (130, 129, 118))
    m.mat("Shop", "Glass", (55, 70, 72), 0.13)
    m.mat("Fascia", "Metal", (124, 127, 118))
    m.mat("Marble", "Marble", (135, 132, 126))
    m.mat("Relief", "Limestone", (216, 192, 161))
    m.mat("Bronze", "Metal", (112, 95, 74), 0.1)
    m.mat("Solar", "Glass", (34, 43, 64), 0.16)
    m.mat("Plant", "Metal", (183, 190, 191))
    m.mat("Leaf", "LeafyGrass", (81, 103, 53), smooth=48)
    m.mat("Clear", "Glass", (157, 194, 190), 0.19, 0.58)


def grid(m, e, key, y0, y1, nx, ny, d=0, w=0.075):
    relief = 0.06 if key == "Link" else 0
    m.panel(key, e, 0, e.L, y0, y1, d)
    for i in range(1, nx):
        x = e.L * i / nx
        m.panel("Frame", e, x - w / 2, x + w / 2, y0, y1, d + 0.075 + relief)
    for i in range(1, ny):
        y = y0 + (y1 - y0) * i / ny
        m.panel("Frame", e, 0, e.L, y - w / 2, y + w / 2, d + 0.14 + relief)


def link(m):
    for y, h in ((40, 0.9), (66.75, 0.85)):
        m.prism("White", offset(LINK, 0.48), y, y + h, bottom=True)
    for e in edges(LINK):
        grid(m, e, "Link", 40.9, 66.75, max(1, round(e.L / 1.47)), 18, w=0.083)
        for i in range(6):
            y = 40.9 + i * 4.3
            m.panel("Window", e, 0, e.L, y + 0.13, y + 1.13, 0.065)
    m.flat("Roof", offset(LINK, 0.47), 39.93, False)
    m.wall("Roof", offset(LINK, 0.47), 39.93, 40)
    m.flat("Roof", offset(LINK, -0.22), 67.68)
    m.moulding("White", LINK, [(0.47, 67.6), (0.47, 67.98), (-0.26, 67.98), (-0.26, 67.67)])
    for t in bays(26, 1, 0, 26):
        m.rib("Fin", BRIDGE, BRIDGE.L - 1.8, BRIDGE.L - 0.48, 67.68, 67.83, -6.3 - t, -5.82 - t, "flrkt")
    for t in (7.35, 15.4):
        for d in (-4.5, -30):
            r = obb(*BRIDGE.plan(t, d), 1.35, 1.45, -45)
            m.wall("White", r, DECK, 40)
            m.collider(r, DECK, 40)
    m.collider(LINK, 40, 67.6)


def panel_group(m, e, lower, upper, n, sections=None, terraces=(), plain=False, dense=False):
    """e follows the glazing at the corners. The outer line of fins stays
    straight even where a run of glazing is set back behind another."""
    if plain:
        grid(m, e, "Link", lower, upper, round(e.L / 1.47), n * 3)
        return
    h = (upper - lower) / n
    folded = sections is not None
    # The return at each break is a glass reveal. Both ends meet the
    # neighbouring skin at the inset mitre.
    sections = sections or [(e.L, 0, 0)]
    a = 0
    last = 0
    for i, (b, da, db) in enumerate(sections):
        if abs(last - da) > 0.01:
            m.wall("Shadow", [e.plan(a, last), e.plan(a, da)], lower, upper, False)
        face = Edge(e.plan(a, da), e.plan(b, db))
        nx = max(1, round(face.L / 1.48))
        high = upper - h if i in terraces else upper
        m.panel("Teal" if folded and not dense else "Shadow", face, 0, face.L, lower, high)
        if i in terraces:
            m.recess(face, "Frame", "Shadow", 0, face.L, high, upper - 0.13, 0, 2.4)
            m.panel("Frame", face, 0, face.L, upper - 0.13, upper)
            grid(m, face, "Teal", high, high + 1.15, nx, 1, -0.32)
            m.rib("Fin", face, 0, face.L, high + 1.1, high + 1.2, -0.4, -0.2, "ftb")
        for t in range(nx):
            x = (t + 0.5) * face.L / nx
            m.panel("Frame", face, x - 0.105, x + 0.105, lower, high, 0.07)
            if folded:
                m.panel("Fin", face, x + 0.105, x + 0.153, lower, high, 0.07)
        for j in range(1, n):
            y = lower + j * h
            m.panel("Band", face, 0, face.L, y - 0.83, y + 0.08, 0.15)
            m.rib("Fin", face, 0, face.L, y + 0.08, y + 0.21, 0, 0.37, "ftb")
        for j in range(n - (i in terraces)):
            y = lower + j * h + 1.04
            m.panel("Frame", face, 0, face.L, y, y + 0.08, 0.14)
        a, last = b, db
    # Suspended sun screen. Each shelf returns diagonally to the glazing.
    xs = bays(e.L, 1.48)
    for t in xs:
        left = 0
        for b, da, db in sections:
            if t <= b + 0.001:
                depth = da + (db - da) * (t - left) / (b - left)
                break
            left = b
        width = 0.18 if folded and not dense else 0.215
        m.fin("Fin", e, t, width, lower, upper, 0.55 if folded and not dense else 0.34, 0.88, "k")
        m.panel("Fascia", e, t - 0.055, t + 0.055, lower, upper, 0.945)
        if folded:
            for j in range(1, n):
                y = lower + j * h
                pts = [e.at(t, y + dy, d) for dy, d in ((0.09, depth), (0.26, depth), (0.71, 0.63), (0.54, 0.63))]
                m.quad("Fin", *pts)
                m.quad("Fin", *pts[::-1])
    for j in range(1, n):
        y = lower + j * h
        m.rib("Fin", e, 0, e.L, y + 0.17, y + 0.26, 0.55, 0.76, "ftb")
        if folded:
            m.panel("Fin", e, 0, e.L, y + 0.43, y + 0.5, 0.69)
            m.panel("Fin", e, 0, e.L, y + 0.72, y + 0.79, 0.69)


def shell(m, ring, high, count):
    """The slab plan is also the extent of the cage. D's north triangle
    terminates at the level of the other two crowns."""
    waist = offset(ring, -2.4)
    for e in edges(waist):
        grid(m, e, "Teal", DECK, PLINTH - 1, round(e.L / 1.55), 1)
    m.collider(waist, DECK, PLINTH - 1)
    m.prism("White", ring, PLINTH - 1, PLINTH, bottom=True)
    for e in edges(offset(ring, -1.24)):
        for x in bays(e.L, 3.03)[1:-1]:
            m.rib("Fin", e, x - 0.11, x + 0.11, PLINTH - 1.06, PLINTH - 1, -0.22, 0.22, "bflrk")
    y1 = high - 1.4
    skin = edges(offset(ring, -0.95))
    south = nearest(skin, -208, 76)
    west = nearest(skin, -229, 46)
    north = nearest(skin, -208, 17)
    east = nearest(skin, -188, 46)
    for e in skin:
        if ring is D and e is south:
            panel_group(
                m, e, PLINTH, y1, count, [(12, 0, -0.22), (20.1, -1.55, -1.25), (29.2, -0.26, 0), (e.L, -1.65, 0)], (1, 3)
            )
        elif ring is F and e is nearest(skin, -321, 109):
            panel_group(m, e, PLINTH, y1, count, [(13, 0, -0.18), (29.2, -1.8, -1.42), (e.L, -0.1, 0)], (1,))
        elif ring is F and e is nearest(skin, -349, 124):
            panel_group(m, e, PLINTH, y1, count, [(8.3, 0, -0.2), (20, -1.58, -1.17), (e.L, -0.1, 0)], (1,))
        elif ring is F and e is nearest(skin, -371, 116):
            panel_group(m, e, PLINTH, y1, count, [(8, 0, -0.12), (15.2, -1.2, -1.5), (e.L, -0.1, 0)])
        elif ring is E and e is nearest(skin, -273, 61):
            panel_group(m, e, PLINTH, y1, count, [(13, 0, -0.12), (30, -1.64, -1.31), (e.L, -0.18, 0)], (1,), dense=True)
        elif ring is D and e in (west, north):
            panel_group(m, e, PLINTH, 71.2, 8)
        elif ring is D and e is east:
            panel_group(m, Edge(e.p, e.plan(15)), PLINTH, y1, count, plain=True)
            side = Edge(e.plan(15), e.q)
            panel_group(m, side, PLINTH, y1, count, [(13, 0, -0.3), (23, -1.22, -1.35), (side.L, -0.1, 0)])
        else:
            panel_group(m, e, PLINTH, y1, count)
    if ring is D:
        wing = [(-228.6, 17), (-206.5, 17), (-206.5, 38), (-227.4, 53), (-228.6, 53)]
        m.prism("White", wing, 71.2, 72, bottom=True, top_key="Roof")
        top_skin = edges(offset(CUT, -0.95))
        for q in [(-228, 55), (-219, 27), (-198, 18)]:
            e = nearest(top_skin, *q)
            panel_group(m, e, 71.2, y1, 11, plain=q[0] == -219)
        m.collider(D, PLINTH - 1, 72)
        m.collider(CUT, 72, high)
        ring = CUT
    else:
        m.collider(ring, PLINTH - 1, high)
    m.prism("White", ring, y1, high, bottom=True, top_key="Roof")
    crown(m, ring, high)


# Glazing sits behind the front arrises of the precast piers.
GL = -1.52


def wedge(m, e, t, y0, y1, w, root, d=0.1):
    path = [e.plan(t - root / 2, GL), e.plan(t - w / 2, d), e.plan(t + w / 2, d), e.plan(t + root / 2, GL)]
    m.wall("Precast", path, y0, y1, closed=False)
    if w < 0.4 and d > 0:
        for side in (Edge(path[0], path[1]), Edge(path[2], path[3])):
            for i in range(1, round((y1 - y0) / 4.4)):
                seam = y0 + i * (y1 - y0) / round((y1 - y0) / 4.4)
                m.panel("Roof", side, 0, side.L, seam, seam + 0.032, 0.038)
    if w > 1:
        for y in (0.18, 4.35):
            m.panel("Roof", e, t - w / 2, t + w / 2, y, y + 0.038, d + 0.08)
        m.collider(path, y0, y1)
    if w > 0.27:
        m.panel("Roof", e, t - 0.025, t + 0.025, y0, y1, d + 0.04)


def bevel(m, e, a, b, y, deep):
    """Folded soffit and sloping sill. The wider lower bay carries two lights above."""
    s = 0.85 if deep else 0.68
    tip = 0.14 if deep else 0.08
    drop = 1.04 if deep else 0.69
    x, z = a + 0.08, b - 0.08
    A = e.at
    m.quad("Roof", A(a + s, y - drop, GL), A(x, y - 0.09, tip), A(z, y - 0.09, tip), A(b - s, y - drop, GL))
    m.panel("Precast", e, x, z, y - 0.09, y + 0.1, tip)
    m.quad("Precast", A(x, y + 0.1, tip), A(a + s, y + 0.55, GL), A(b - s, y + 0.55, GL), A(z, y + 0.1, tip))
    for t, sign in ((a, 1), (b, -1)):
        p = [
            A(t + sign * s, y - drop, GL),
            A(t + sign * s, y + 0.55, GL),
            A(t + sign * 0.08, y + 0.1, tip),
            A(t + sign * 0.08, y - 0.09, tip),
        ]
        m.quad("Precast", *(p if sign > 0 else p[::-1]))


def lights(m, e, a, b, n, lo, hi, twin, annex=False):
    p = (b - a) / n
    m.panel("Window", e, a, b, lo, hi, GL)
    if twin:
        m.rib("Frame", e, a, b, hi - 0.95, hi - 0.82, GL, GL + 0.21, "ftb")
    # Asymmetrical rows of transoms mark the floor build-ups.
    rows = (
        ([0.17, 0.28, 0.5, 0.66, 0.81] if annex else [0.14, 0.21, 0.35, 0.50, 0.57, 0.7, 0.85, 0.92])
        if twin
        else [0.19, 0.31, 0.52, 0.74, 0.88]
    )
    for f in rows:
        y = lo + (hi - lo) * f
        m.panel("Frame", e, a, b, y - 0.043, y + 0.043, GL + 0.065)
    for i in range(n):
        t = a + p * (i + 0.5)
        if not twin:
            m.fin("Frame", e, t, 0.11, lo, hi, GL, GL + 0.17)
        else:
            wedge(m, e, t, lo, hi, 0.23, 0.56, -0.63)
        if i:
            wedge(m, e, a + i * p, lo, hi, 0.25 if twin else 0.31, 1.48 if twin else 1.38)
        for s in (-1, 1):
            x = t + s * (p / 2 - 0.75)
            m.panel("Frame", e, x - 0.06, x + 0.06, lo, hi, GL + 0.108)
        if not twin:
            bevel(m, e, a + p * i, a + p * (i + 1), hi, False)


def shop(m, e, a, b, low, y, street):
    x0, x1 = a + 0.81, b - 0.81
    start = y - 4.92
    key = "Shop" if street else "Window"
    grid(m, Edge(e.plan(x0), e.plan(x1)), key, low, y, 4, 6 if street else 8, GL, 0.10)
    if not street:
        m.rib("Fascia", e, x0, x1, -0.85, 0.02, GL, GL + 0.21, "ftb")
        # The lattice covers a deep, shaded clerestory above the clear storefront.
        m.panel("Shop", e, x0, x1, start, y - 1.04, GL + 0.2)
        for t in bays(x1 - x0, 1.8)[1:-1]:
            m.panel("Frame", e, x0 + t - 0.045, x0 + t + 0.045, start, y - 1.04, GL + 0.27)
    m.rib("Frame", e, x0, x1, start - 0.76, start, GL, GL + 0.26, "ftb")
    for i in range(6):
        z = start - 0.69 + 0.115 * i
        m.panel("Fascia", e, x0, x1, z, z + 0.045, GL + 0.32)
    if street:
        m.rib("Fascia", e, x0, x1, start - 1.71, start - 0.76, GL, GL + 0.51, "ftb")
    for h in (start, y - 1.05):
        m.rib("Screen", e, x0, x1, h - 0.06, h + 0.06, GL, GL + 0.47, "ftb")
    for x in (x0, x1):
        m.fin("Screen", e, x, 0.13, start, y - 1.05, GL, GL + 0.47)
    screen(m, e, x0, x1, start, y - 1.05)
    if street:
        for t in (x0, x1):
            m.fin("Fin", e, t, 0.14, low, start - 1.71, GL, GL + 0.23)
        for t in ((x0 + x1) / 2 - 0.12, (x0 + x1) / 2 + 0.12):
            m.fin("Bronze", e, t, 0.055, 0.75, 1.62, GL + 0.06, GL + 0.19, "tbk")
    bevel(m, e, a, b, y, True)


def surround(m, e, a, b, n, low, street=False, nose=False):
    s1, s2 = 9.6, 18.7                                    # one set of ledges all round (rebuild-spec, conflict 12)
    lights(m, e, a, b, n, s2, 32, True)
    lights(m, e, a, b, n, s1, s2, False)
    k = 1 if nose else max(1, round(n / 2))
    for i in range(k):
        t = a + i * (b - a) / k
        if i:
            wedge(m, e, t, low, s1, 1.26, 1.88)
        shop(m, e, t, a + (i + 1) * (b - a) / k, low, s1, street)


def edge_block(m, e, a, b, low, top, d=0):
    m.rib("Precast", e, a, b, low, top, GL - 0.07, d, "flr")
    t = (a + b) / 2
    m.panel("Roof", e, t - 0.04, t + 0.04, low, top, d + 0.04)


def cornice(m, ring, y):
    m.moulding(
        "Precast",
        ring,
        [(-1.65, y - 1.86), (0.96, y - 0.94), (1.33, y - 0.94), (1.33, y - 0.74), (1.58, y - 0.74), (1.58, y), (-0.28, y)],
    )
    m.flat("Roof", offset(ring, -0.28), y)
    m.wall("Precast", offset(ring, -0.35), y - 0.1, y + 0.39)
    m.moulding("Precast", ring, [(-0.35, y + 0.39), (-0.63, y + 0.39), (-0.63, y)])


def annex(m):
    # Behind the open colonnade the shopfront stays on the main building line.
    e = ANNEX
    cornice(m, A, 25.3)
    m.flat("Roof", A, 5.45, False)
    m.collider(A, 5.45, 25.3)
    for q in edges(A):
        if q.L > 10 and q.n[0] < 0:
            m.wall("Precast", [q.p, q.q], 5.45, 24, False)
            continue
        n = 10 if q.L > 10 else 2
        for t in (0, q.L - 0.9):
            edge_block(m, q, t, t + 0.9, 5.45, 24)
        lights(m, q, 0.77, q.L - 0.77, n, 6.35, 15.95, False, True)
        lights(m, q, 0.77, q.L - 0.77, n, 15.95, 24, True, True)
        m.rib("Precast", q, 0, q.L, 5.45, 6.4, -1.66, -0.13, "ft")
        for i in range(max(1, n // 2)):
            bevel(m, q, 0.77 + i * (q.L - 1.54) * 2 / n, 0.77 + (i + 1) * (q.L - 1.54) * 2 / n, 6.38, True)
    for t in bays(e.L, 9.1, 0.78, e.L - 0.78):
        p = [e.plan(t + u, d) for u, d in ((-0.71, 0), (0.71, 0), (0.92, -0.64), (0.92, -3.7), (-0.92, -3.7), (-0.92, -0.64))]
        m.wall("Precast", p, -8.9, 5.45)
        m.collider(p, -8.9, 5.45)
        for y in (-0.4, 3.9):
            m.panel("Roof", e, t - 0.71, t + 0.71, y, y + 0.045, 0.04)
    m.rib("Precast", e, 0, e.L, -8.9, -6.87, -6.6, 0.12, "ftlr")
    m.collider(A, -8.9, -6.87)
    for j in range(5):
        t = 0.78 + (j + 0.5) * (e.L - 1.56) / 5
        door(m, e, t, -6.87, -5.81)
    m.rib("Precast", COURT, 16.18, 63.08, 5.45, 25.1, -1.91, -1.57, "fb")
    for t in (16.25, 62.95):
        m.fin("Precast", COURT, t, 0.95, -9.3, 25.3, -1.72, 0.18, "t")
    for i in range(5):
        t = 0.78 + (i + 0.5) * (e.L - 1.56) / 5
        for k in (-1, 0, 1):
            m.rib("Fin", e, t + k * 2 - 0.18, t + k * 2 + 0.18, 5.32, 5.45, -2.9, -2.5, "bflr")


def podium(m):
    faces = edges(POD)
    street = nearest(faces, -341, 56)
    spine = nearest(faces, -242, 10)
    nose = nearest(faces, -350, 129)
    court = nearest(faces, -305, 92)
    cornice(m, POD, DECK)
    bottom = min(base(*p) for p in POD)
    m.collider(offset(POD, -1.36), bottom, 8.8)
    m.collider(POD, 8.8, DECK)
    m.wall("Shop", offset(POD, -1.86), bottom, 32)
    m.flat("Shop", offset(POD, -1.86), bottom, False)
    # Plinth returns into the plaza and supports the recessed shop thresholds.
    for e in (street, spine):
        m.rib("Roof", e, 0, e.L, bottom, -0.04, -1.97, -0.09, "ftlr")
    vip = nearest(faces, -236, 83)
    for e in faces:
        walk = e in (street, spine)
        low = min(base(*e.p), base(*e.q)) if not walk else -0.5
        for t in (0.54, e.L - 0.54):
            m.collider([e.plan(t + u, d) for u, d in ((-0.5, 0), (0.5, 0), (0.5, -1.6), (-0.5, -1.6))], bottom, 9)
        for t in (0, e.L - 1.1):
            edge_block(m, e, t, t + 1.1, bottom, 32)
        if e is court:
            surround(m, e, 0.93, 16.25, 3, low)
            surround(m, e, 62.95, e.L - 0.93, 8, low)
            lights(m, e, 16.25, 62.95, 10, 25, 32, True)
            grid(m, Edge(e.plan(16.25), e.plan(62.95)), "Shop", low, 5.55, 25, 7, GL, 0.11)
            continue
        if walk:
            openings = [(14, 30), (e.L - 22, e.L - 5.2)] if e is street else [(e.L - 20.9, e.L - 4.9)]
            a = 0.96
            for l, r in openings:
                surround(m, e, a, l, round((l - a) / 4.55), low, True)
                lights(m, e, l, r, 4, 18.7, 32, True)
                portal(m, e, l, r)
                a = r
            surround(m, e, a, e.L - 0.96, max(1, round((e.L - 0.96 - a) / 4.55)), low, True)
        else:
            n = 3 if e is nose else 2 * round(e.L / 9.25)
            surround(m, e, 0.98, e.L - 0.98, n, low, nose=e is nose)
    # The recessed VIP bay on the court has a much smaller glass hood.
    t = vip.L - 5.4
    threshold = [vip.plan(t + u, d) for u, d in ((-3.47, GL), (3.47, GL), (3.47, 0.13), (-3.47, 0.13))]
    m.prism("Precast", threshold, base(*vip.q), -6.86)
    m.collider(threshold, base(*vip.q), -6.86)
    door(m, vip, t, -6.86, GL + 0.32)
    glass_canopy(m, vip, t - 3.36, t + 3.36, -2.47, GL, 1.93, "Bronze", "Clear", 6)
    m.collider([vip.plan(t + u, d) for u, d in ((-3.36, GL), (3.36, GL), (3.36, 1.93), (-3.36, 1.93))], -2.58, -2.41)
    annex(m)


def screen(m, e, a, b, lo, hi):
    """Cracked metalwork. Each tile repeats a pinwheel of bent, crossing straps.
    Ends on opposite sides line up to form a continuous net across the bay."""
    nx = max(2, round((b - a) / 1.84))
    dx, dy = (b - a) / nx, (hi - lo) / 2
    paths = [
        ((0, 0.22), (0.37, 0.07), (0.59, 0.31), (0.5, 0.5)),
        ((0.22, 0), (0.29, 0.37), (0.5, 0.5)),
        ((0, 0.5), (0.59, 0.31)),
    ]
    rng = random.Random(1942)
    for i in range(nx):
        for j in range(2):
            shifts = {}

            def jitter(x, y):
                if min(x, 1 - x, y, 1 - y) < 0.01:
                    return x, y
                key = round(x, 2), round(y, 2)
                if key not in shifts:
                    shifts[key] = x + rng.uniform(-0.082, 0.082), y + rng.uniform(-0.078, 0.078)
                return shifts[key]

            for k in range(4):

                def rotate(x, y):
                    for step in range(k):
                        x, y = 1 - y, x
                    x, y = jitter(x, y)
                    return a + (i + x) * dx, lo + (j + y) * dy

                for path in paths:
                    pts = [rotate(*v) for v in path]
                    for p, q in zip(pts, pts[1:]):
                        strap(m, "Screen", e, p, q, 0.088, GL + 0.405)


def door(m, e, t, y, d):
    grid(m, Edge(e.plan(t - 1.68, d), e.plan(t + 1.68, d)), "Shop", y, y + 3.55, 2, 1)
    for x in (t - 1.7, t, t + 1.7):
        m.fin("Bronze", e, x, 0.14, y, y + 3.55, d - 0.08, d + 0.15)
    m.rib("Bronze", e, t - 1.78, t + 1.78, y + 3.55, y + 3.78, d - 0.15, d + 0.18, "ftblkr")
    for x in (t - 0.23, t + 0.23):
        m.fin("Band", e, x, 0.08, y + 0.88, y + 1.72, d + 0.03, d + 0.19, "tbk")


def weave(m, origin, across, along, width, length):
    """A continuous hexagon and fork pattern on the INSIDE of the portal.
    across and along define the local right-handed relief frame."""

    def point(u, v, h):
        return tuple(origin + across * u + along * v + normal * h)

    normal = np.cross(across, along)

    def bar(p, q):
        u, v = p
        x, y = q
        span = hypot(x - u, y - v)
        a, b = 0.085 * (v - y) / span, 0.085 * (x - u) / span
        coords = [(u - a, v - b), (x - a, y - b), (x + a, y + b), (u + a, v + b)]
        front = [point(i, j, 0.106) for i, j in coords]
        m.quad("Relief", *front)
        for i in (0, 2):
            m.quad("Relief", point(*coords[i], 0.002), point(*coords[i + 1], 0.002), front[i + 1], front[i])

    n = round(length / 1.39)
    h = length / n
    # Paired hexagons. A fork joins each side to its neighbour.
    for i in range(n):
        for j in range(2):
            x = width * (0.26 + 0.48 * j)
            y = h * (i + 0.5)
            pts = [(x + width * 0.23 * cos(k * pi / 3), y + h * 0.44 * sin(k * pi / 3)) for k in range(6)]
            for p, q in zip(pts, pts[1:] + pts[:1]):
                bar(p, q)
            u, v = (x, y - 0.135 * h), (x, y + 0.135 * h)
            for k in (1, 2, 4, 5):
                bar(pts[k], v if k < 3 else u)
            bar(u, v)
            if i:
                bar((x, y - 0.38 * h), (x, y - 0.62 * h))
        bar((width * 0.49, y), (width * 0.51, y))


def portal(m, e, l, r):
    center = (l + r) / 2
    a, b = l + 1.19, r - 1.19
    top, head, front, back = 20.55, 19.23, 1.02, -1.53
    for x, z in ((l, a), (b, r)):
        m.rib("Marble", e, x, z, -0.45, top, back, front, "flrt")
        vein = random.Random(round(31 * x))
        for i in range(18):
            u = x
            y = top * (i + 0.2) / 18
            for j in range(4):
                v = u + (z - x) / 4
                h = y + vein.uniform(-0.13, 0.27)
                strap(m, "Roof", e, (u, y), (v, h), 0.028, front + 0.043)
                y, u = h, v
        for i in range(1, 18):
            y = top * i / 18
            m.panel("Fin", e, x, z, y, y + 0.025, front + 0.078)
        m.collider([e.plan(t, d) for t, d in ((x, back), (x, front), (z, front), (z, back))], -0.45, top)
    m.rib("Marble", e, a, b, head, top, back, front, "ftb")
    for t in bays(b - a, 1.2)[1:-1]:
        m.panel("Fin", e, a + t - 0.012, a + t + 0.012, head, top, front + 0.034)
    # Orient the relief into the opening on both jambs and down on the lintel.
    U = np.array([e.u[0], 0, e.u[1]])
    N = np.array([e.n[0], 0, e.n[1]])
    Y = np.array([0, 1, 0])
    for x, direction in ((a, 1), (b, -1)):
        weave(
            m,
            np.array(e.at(x, 0.09, back + 0.09 if direction == 1 else front - 0.09)),
            N * direction,
            Y,
            front - back - 0.18,
            head - 0.18,
        )
    weave(m, np.array(e.at(a + 0.1, head, back + 0.09)), N, U, front - back - 0.18, b - a - 0.2)
    curtain(m, e, "Shop", "Frame", a, b, -0.25, head, back, 1.68, 2.14, 0.09, 0.105)
    m.rib("Marble", e, l, r, -0.58, 0.045, -1.82, 1.11, "ftlr")
    for dx in (-2.67, 2.67):
        t = center + dx
        revolving(m, e, t, 0.04, back + 0.53, 1.78, 3.85, "Bronze", "Shop")
        m.collider(circle(*e.plan(t, back + 0.53), 1.75, 8), 0, 3.85)
        m.prism("Bronze", circle(*e.plan(t, back + 0.53), 1.8, 16), 0, 0.12)
    for t in (a + 1.96, b - 1.96):
        door(m, e, t, 0, back + 0.19)
    glass_canopy(m, e, a + 0.32, b - 0.32, 6.18, back, 2.16, "Bronze", "Clear", 9)
    for d in (0.1, 2.07):
        m.rib("Bronze", e, a + 0.32, b - 0.32, 6.08, 6.18, d - 0.06, d + 0.06, "fkbt")
    m.collider([e.plan(t, d) for t, d in ((a, back), (a, 2.16), (b, 2.16), (b, back))], 6.06, 6.24)


def roof_box(m, e, t, d, w, length, y, h, key="White", cap="Roof"):
    plan = [e.plan(t + u, -d + v) for u, v in ((0, 0), (w, 0), (w, -length), (0, -length))]
    m.prism(key, plan, y, y + h, top_key=cap)
    if h >= 1.4:
        m.collider(plan, y, y + h)
        m.moulding(
            "Band",
            plan,
            [(0, y + h - 0.28), (0.11, y + h - 0.28), (0.11, y + h + 0.09), (-0.12, y + h + 0.09), (-0.12, y + h)],
        )
    return plan


def chiller(m, e, t, d, y):
    """Paired axial fans, dark intake grilles and two headers on a raised skid."""
    roof_box(m, e, t, d, 6.7, 3.6, y, 0.32, "Fin")
    unit = roof_box(m, e, t + 0.19, d + 0.15, 6.32, 3.22, y + 0.32, 1.98, "Plant", "Plant")
    for q in edges(unit):
        if q.L < 4:
            continue
        m.panel("Fin", q, 0.14, q.L - 0.14, y + 0.55, y + 1.91, 0.04)
        for i in range(7):
            m.panel("Fascia", q, 0.14, q.L - 0.14, y + 0.61 + i * 0.19, y + 0.68 + i * 0.19, 0.11)
        for x in (1.59, 3.16, 4.73):
            m.fin("Plant", q, x, 0.1, y + 0.4, y + 2, 0, 0.16)
    for x in (t + 1.82, t + 4.88):
        c = e.plan(x, -d - 1.76)
        m.prism("Plant", circle(*c, 1.28, 12), y + 2.3, y + 2.62, top_key="Frame")
        m.prism("Fascia", circle(*c, 0.27, 8), y + 2.62, y + 2.73)
        for j in range(6):
            a = j * tau / 6
            m.tri(
                "Fascia",
                *((c[0] + r * cos(k), y + 2.68, c[1] + r * sin(k)) for r, k in ((0.19, a), (1.1, a + 0.48), (1.1, a + 0.12))),
            )
    for x in (t + 0.95, t + 1.65):
        m.tube(
            "Band",
            [e.at(x, y + 1.5, -d - 0.2), e.at(x, y + 1.5, -d + 0.29), e.at(x, y + 1.08, -d + 0.74), e.at(x, y, -d + 0.74)],
            0.15,
            6,
            False,
        )


def field(m, e, t, d, n, rows, y):
    """Raked banks on rails. Panel seams are open to the metal backing."""
    for j in range(rows):
        z = d + 1.87 * j
        for a, b, h in ((0.09, 0.27, 0.38), (1.23, 1.45, 0.81)):
            m.rib("Fascia", e, t, t + n * 1.09, y, y + h, -z - b, -z - a, "fkrlt")
        for i in range(n):
            x = t + 1.09 * i
            corners = [
                e.at(x + u, y + h, -z - v) for u, v, h in ((0, 0, 0.32), (1.04, 0, 0.32), (1.04, 1.65, 0.9), (0, 1.65, 0.9))
            ]
            m.quad("Solar", *corners[::-1])
            m.quad("Fin", *corners)


def crown(m, ring, y):
    inner = offset(ring, -3.25)
    for e in edges(inner):
        m.panel("Frame", e, 0, e.L, y, y + 2.91)
        for j in range(11):
            h = y + 0.11 + 0.25 * j
            m.rib("Fascia", e, 0, e.L, h, h + 0.128, 0, 0.23, "ftb")
        for t in bays(e.L, 3.35)[1:-1]:
            m.fin("Band", e, t, 0.13, y, y + 2.91, 0, 0.29)
    m.collider(inner, y, y + 2.91)
    cap = offset(ring, -2.02)
    m.prism("White", cap, y + 2.91, y + 4.3, bottom=True, top_key="Roof")
    m.moulding("White", cap, [(0, y + 4.3), (0, y + 4.64), (-0.42, y + 4.64), (-0.42, y + 4.3)])
    m.collider(cap, y + 2.91, y + 4.3)
    roof = y + 4.3
    if ring is CUT:
        e = nearest(edges(ring), -188, 46)
        arrays = [(4.9, 6.1, 20, 3), (27.7, 6.1, 19, 3), (4.9, 13.2, 9, 3)]
        units = [(20.2 + i * 10, 32.5) for i in range(3)]
        blocks = [(18, 19, 5, 8, 2.45), (25, 16.5, 8, 13.5, 4.0), (39.5, 17.3, 7, 11.75, 3.3)]
    elif ring is E:
        e = nearest(edges(ring), -274, 62)
        solar_edge = nearest(edges(ring), -271, 28)
        for x in (4.6, 21.6):
            field(m, solar_edge, x, 5.1, 15, 3, roof)
        arrays = []
        units = [(x, d) for x in (12.2, 20) for d in (5.1, 33)]
        blocks = [(18, 15, 9, 9, 5.4), (28, 17, 6, 7, 2.7), (16, 25, 7, 4, 3.25)]
    else:
        e = nearest(edges(ring), -321, 109)
        arrays = [(6, 5, 14, 3), (22, 5, 14, 3)]
        units = [(x, 32.6) for x in (16, 25.4, 34.8)]
        blocks = [(15, 14, 12, 7, 3.3), (26, 21.5, 7, 6, 5.1), (9, 21, 6, 4, 2.3)]
    # Raised rim and access aisle around the plant deck.
    m.moulding("Band", cap, [(-0.42, roof + 0.08), (-1.25, roof + 0.08), (-1.25, roof)])
    for t, d, n, rows in arrays:
        field(m, e, t, d, n, rows, roof)
    for t, d in units:
        chiller(m, e, t, d, roof)
    for t, d, w, l, h in blocks:
        box = roof_box(m, e, t, d, w, l, roof, h)
        face = nearest(edges(box), *e.plan(t + w * 0.5, -d))
        for i in range(6):
            m.panel("Fascia", face, 0.6, w * 0.58, roof + 0.56 + i * 0.2, roof + 0.68 + i * 0.2, 0.06)
        for x in (t + w - 0.93, t + w - 1.7):
            c = e.plan(x, -d - l + 0.93)
            m.prism("Plant", circle(*c, 0.26, 8), roof + h, roof + h + 0.76, top_key="Fin")
    for t, d in units:
        for u in (0, 0.46):
            length = 2.7 if d > 20 else 2
            roof_box(m, e, t + 2.1 + u, d - length if d > 20 else d + 3.6, 0.36, length, roof, 0.41, "Plant", "Band")


def terraces(m):
    # Mechanical services behind the line of planting on the D court wing.
    e = nearest(edges(POD), -212, 111)
    for t in (6, 13.6, 27, 34.6):
        chiller(m, e, t, 8, DECK)
    for t in (9.1, 29.6):
        roof_box(m, e, t, 15.5, 7, 5.45, DECK, 2.1)
        for u in (1.2, 3.9, 5.5):
            c = e.plan(t + u, -18)
            m.prism("White", circle(*c, 0.49, 8), DECK + 2.1, DECK + 3.26, top_key="Fin")
            m.prism("Plant", circle(*c, 0.61, 8), DECK + 3.26, DECK + 3.42)
    for d in (12.8, 13.5):
        roof_box(m, e, 6, d, 35, 0.53, DECK, 0.54, "Plant", "Band")
    for x, z, w, l in ((-232, 41, 4.8, 12), (-249, 24, 7.2, 7.4)):
        m.prism("Band", obb(x, z, w, l), DECK, DECK + 2.4, top_key="Roof")
        m.collider(obb(x, z, w, l), DECK, DECK + 2.4)
    for side in (e, nearest(edges(POD), -236, 83), nearest(edges(POD), -251, 56)):
        for t in bays(side.L, 8.8, 4, side.L - 4):
            x, z = side.plan(t, -2.65)
            bed = obb(x, z, 3.9, 1.85, degrees(atan2(side.u[1], side.u[0])))
            m.prism("Precast", bed, DECK, DECK + 0.55, top_key="Leaf")
            m.collider(bed, DECK, DECK + 0.55)
            m.wall("Bronze", circle(x, z, 0.097, 6), DECK + 0.55, DECK + 2.04)
            h = DECK + 2.3 + sin(t) * 0.34
            m.loft(
                "Leaf",
                [
                    (h - 0.88, circle(x, z, 0.46, 7)),
                    (h, circle(x, z, 1.07, 7, 0.32)),
                    (h + 0.93, circle(x + 0.13, z, 0.81, 7)),
                    (h + 1.37, circle(x + 0.13, z, 0.29, 7, 0.26)),
                ],
                bottom=True,
            )
    # Clear guards on the terrace, with a metal capping rail.
    for face in edges(offset(POD, -0.58)):
        if face.n[0] > 0.99:
            runs = [(67, face.L)]
        else:
            runs = [(0, face.L)]
        for a, b in runs:
            m.rib("Clear", face, a, b, DECK + 0.32, DECK + 1.16, -0.09, -0.012, "fk")
            m.rib("Fascia", face, a, b, DECK + 1.16, DECK + 1.23, -0.13, 0.04, "fkbt")
            for t in bays(b - a, 3.1)[1:-1]:
                m.fin("Fin", face, a + t, 0.054, DECK + 0.33, DECK + 1.16, -0.1, 0, "k")
    for t in bays(ANNEX.L, 2.55, 1, ANNEX.L - 1):
        m.panel("Roof", ANNEX, t, t + 0.05, 25.3, 25.65, -0.29)
    # Expansion joints in the narrow paving around the bridge and annex.
    for t in bays(ANNEX.L, 2.55, 0.85, ANNEX.L - 0.85):
        m.rib("Fascia", ANNEX, t, t + 0.048, 25.3, 25.35, -3.04, -0.64, "t")
    for t in bays(BRIDGE.L, 2, 2, BRIDGE.L - 2):
        m.rib("Fascia", BRIDGE, t, t + 0.045, DECK, DECK + 0.046, -35, -0.18, "t")


def build():
    m = Model("BlocksDEF")
    palette(m)
    podium(m)
    for plan, height, floors in [(F, 71.9, 8), (E, 71.9, 8), (D, 119.2, 19)]:
        shell(m, plan, height, floors)
    link(m)
    terraces(m)
    assert m.count() <= 90_000
    return m


if __name__ == "__main__":
    build().export()
