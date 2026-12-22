"""Shared façade ornaments of the office blocks (see gmaps-2026-12-22/notes/facades-west.md, "Shared kit"). Flat strapwork is
made of single quads a few centimetres in front of its backing, so a square metre costs tens of triangles, not hundreds."""
import random
from kit import *


def strap(m, key, e, a, b, w, d):
    """Flat bar between two points (t, y) on a face, facing outward."""
    t0, y0 = a; t1, y1 = b; L = hypot(t1 - t0, y1 - y0)
    if L < 1e-6: return
    nx, ny = -(y1 - y0) / L * w / 2, (t1 - t0) / L * w / 2
    p = [e.at(t0 + nx, y0 + ny, d), e.at(t1 + nx, y1 + ny, d), e.at(t1 - nx, y1 - ny, d), e.at(t0 - nx, y0 - ny, d)]
    m.quad(key, *p)


def frieze(m, key, e, t0, t1, y0, y1, d, w=None):
    """Row of interlocking links (the "bone" band)."""
    h = y1 - y0; n = max(1, round((t1 - t0) / h)); s = (t1 - t0) / n; w = w or h * .13
    for i in range(n):
        a = t0 + i * s
        P = [(a, y0 + h * .5), (a + s * .25, y0 + h * .1), (a + s * .75, y0 + h * .1), (a + s, y0 + h * .5), (a + s * .75, y0 + h * .9), (a + s * .25, y0 + h * .9)]
        for p, q in zip(P, P[1:] + P[:1]): strap(m, key, e, p, q, w, d)
        strap(m, key, e, (a + s * .5, y0 + h * .1), (a + s * .5, y0 + h * .9), w, d)


def hexes(m, key, e, t0, t1, y0, y1, d, s=1.6, w=.2):
    """Flat-topped hexagon strapwork with an X inside each (portal jambs of D/E/F and block A)."""
    c = max(1, round((t1 - t0) / s)); cw = (t1 - t0) / c; r = max(1, round((y1 - y0) / (cw * .92))); rh = (y1 - y0) / r
    for i in range(c):
        for j in range(r):
            x, y = t0 + (i + .5) * cw, y0 + (j + .5) * rh
            P = [(x + cos(k * pi / 3) * cw * .5, y + sin(k * pi / 3) * rh * .5) for k in range(6)]
            for p, q in zip(P, P[1:] + P[:1]): strap(m, key, e, p, q, w, d)
            for k in range(3): strap(m, key, e, P[k], P[k + 3], w * .8, d + .01)


def cracked(m, key, e, t0, t1, y0, y1, d, cell=.95, w=.09, seed=1):
    """Irregular "cracked" metal lattice: jittered grid of cells, each split once."""
    g = random.Random(f"{seed}{t0:.2f}{y0:.2f}{e.p}"); nx, ny = max(2, round((t1 - t0) / cell)), max(2, round((y1 - y0) / cell))
    P = [[(t0 + (t1 - t0) * (i + (g.uniform(-.33, .33) if 0 < i < nx else 0)) / nx, y0 + (y1 - y0) * (j + (g.uniform(-.33, .33) if 0 < j < ny else 0)) / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny + 1):
        for i in range(nx + 1):
            if i < nx: strap(m, key, e, P[j][i], P[j][i + 1], w, d)
            if j < ny: strap(m, key, e, P[j][i], P[j + 1][i], w, d)
            if i < nx and j < ny and g.random() < .7:
                a, b = (P[j][i], P[j + 1][i + 1]) if g.random() < .5 else (P[j][i + 1], P[j + 1][i])
                strap(m, key, e, a, b, w, d)


def rosette(m, key, e, t, y, d, r=.55):
    """Ten-pointed star boss."""
    for k in range(10):
        a, b, c = k * tau / 10, (k + .5) * tau / 10, (k + 1) * tau / 10
        o = e.at(t, y, d + .2)
        for u, v, ru, rv in ((a, b, r, r * .62), (b, c, r * .62, r)):
            p, q = e.at(t + cos(u) * ru, y + sin(u) * ru, d), e.at(t + cos(v) * rv, y + sin(v) * rv, d)
            m.tri(key, o, q, p)


def inlay(m, key, e, t, y, sx, w, h, d, n=2, gap=.42, s=.15):
    """Parallel raised lines that turn a corner at 90 degrees: from (t, y) sideways (sx = +1/-1) and down."""
    for i in range(n):
        a, b = t + sx * i * gap, y - i * gap
        strap(m, key, e, (a, b), (t + sx * w, b), s, d); strap(m, key, e, (a, b), (a, y - h), s, d)


def pentagons(m, key, e, t0, t1, y0, y1, d, up=True):
    """Column (or row) of half pentagons in low relief."""
    if up:
        n = max(1, round((y1 - y0) / 1.1)); s = (y1 - y0) / n; w = t1 - t0
        for i in range(n):
            y = y0 + i * s; f = 1 if i % 2 else -1; a, b = (t0, t0 + w * .85) if f > 0 else (t1, t1 - w * .85)
            P = [(a, y + s * .06), (b - (b - a) * .3, y + s * .06), (b, y + s * .45), (b - (b - a) * .45, y + s * .94), (a, y + s * .94)]
            for p, q in zip(P, P[1:]): strap(m, key, e, p, q, .12, d)
    else:
        n = max(1, round((t1 - t0) / 1.1)); s = (t1 - t0) / n; h = y1 - y0
        for i in range(n):
            t = t0 + i * s; f = i % 2; a, b = (y0, y0 + h * .85) if f else (y1, y1 - h * .85)
            P = [(t + s * .06, a), (t + s * .06, b - (b - a) * .3), (t + s * .45, b), (t + s * .94, b - (b - a) * .45), (t + s * .94, a)]
            for p, q in zip(P, P[1:]): strap(m, key, e, p, q, .12, d)


def curtain(m, e, glass, bar, t0, t1, y0, y1, d, pt=1.6, py=2.2, w=.07, proud=.09):
    """Curtain wall: one glass sheet with a grid of slim bars."""
    m.panel(glass, e, t0, t1, y0, y1, d)
    for t in bays(t1 - t0, pt)[1:-1]: m.fin(bar, e, t0 + t, w, y0, y1, d, d + proud)
    for y in bays(y1 - y0, py)[1:-1]: m.rib(bar, e, t0, t1, y0 + y - w / 2, y0 + y + w / 2, d, d + proud, "ftb")


def revolving(m, e, t, y, d, r=1.65, h=3.6, metal="Bronze", glass="DoorGlass"):
    """Revolving door drum with a bronze crown, half set into the wall."""
    c = e.at(t, y, d)
    m.lathe(glass, c[0], c[2], [(r * .96, y), (r * .96, y + h - .4)], 16); m.lathe(metal, c[0], c[2], [(r, y + h - .4), (r, y + h), (0.01, y + h)], 16)
    for k in range(8):
        a = k * tau / 8; m.beam(metal, (c[0] + cos(a) * r, y, c[2] + sin(a) * r), (c[0] + cos(a) * r, y + h - .4, c[2] + sin(a) * r), .08, caps=False)


def glass_canopy(m, e, t0, t1, y, d0, d1, metal, glass, n=8, rods=0):
    """Glass sheet on tapered steel brackets; rods = height of the hangers above it."""
    m.rib(glass, e, t0, t1, y, y + .06, d0, d1, "flrtb")
    for t in [t0 + (t1 - t0) * (i + .5) / n for i in range(n)]:
        m.extrude(metal, e, t, [(d0, y - .45), (d1, y - .12), (d1, y), (d0, y)], .07)
        if rods: m.beam(metal, e.at(t, y + .06, d1 - .3), e.at(t, y + rods, d0), .05, caps=False)
