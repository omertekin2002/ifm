"""Kuveyt Türk (built as İş Kule): mauve picture-frame podium, forked-fin slab, flush glass slab, stone-grid slab, tree terrace.
Spec: notes/facades-west.md (Kuveyt Türk, measured on a near-frontal photo) and ne.md section 6 (rear)."""
from ornament import *

X0, X1, Z0, Z1 = -134.9, -92.1, -72.2, -10.2                 # podium
PT, FINS, GLASS, GRID = 15.5, (-134, -121.3, 74), (-121.3, -114.4, 68), (-114.4, -101.5, 72.5)
ROWS = [(63.0 + 1.1, 67.2), (55.1 + 1.1, 63.0), (50.9 + 1.1, 55.1), (42.9 + 1.1, 50.9), (38.8 + 1.1, 42.9), (30.8 + 1.1, 38.8), (26.7 + 1.1, 30.8), (19.6, 26.7)]
COLS = [(1.5, .7), (3.1, .75), (4.8, 1.3), (7.1, 1.25), (10.0, .7), (11.4, 1.25), (13.3, .75), (15.0, .75), (16.6, .7), (18.9, 1.3), (20.9, .8), (22.6, 1.35), (24.9, 1.3), (27.9, 1.25), (29.9, 1.25), (32.2, .75), (33.9, 1.3),
        (36.9, 1.25), (38.9, 1.25), (41.2, .7), (42.9, 1.25), (46.1, 1.25), (48.3, 1.25), (50.6, .75), (52.2, .7)]
S0, S1 = -68.4, -13.8                                          # slabs along Z (54.6 m)

m = Model("KuveytTurk")
m.mat("Mauve", "Limestone", (170, 147, 137)); m.mat("MauveDark", "Limestone", (146, 126, 118)); m.mat("Glass", "Glass", (104, 142, 156), .18); m.mat("GridGlass", "Glass", (76, 98, 98), .16); m.mat("Blue", "Glass", (112, 156, 172), .2)
m.mat("Fin", "Metal", (66, 74, 78)); m.mat("Dark", "Metal", (46, 52, 56)); m.mat("Shop", "Glass", (58, 66, 68), .12); m.mat("White", "Limestone", (224, 221, 214)); m.mat("Roof", "Concrete", (168, 162, 154)); m.mat("Rail", "Glass", (170, 196, 198), .1, .5)
m.mat("Plant", "Metal", (176, 178, 176)); m.mat("Pale", "SmoothPlastic", (198, 198, 194)); m.mat("Bronze", "Metal", (120, 98, 78), .1); m.mat("DoorGlass", "Glass", (80, 90, 92), .1); m.mat("Clear", "Glass", (170, 196, 196), .1, .55); m.mat("Lit", "Neon", (255, 230, 186))


def fork(e, t0, t1, y0, split, y1, d0, d1, n):
    """Pairs of thin fins that part once in a shallow S just above the podium and meet their neighbour's half."""
    p = (t1 - t0) / n
    for i in range(n + 1):
        c = t0 + i * p
        for s in (-1, 1):
            if (i == 0 and s < 0) or (i == n and s > 0): continue
            a, b = c + s * .22, c + s * (p / 2 - .22)                 # below the split beside the pier line, above it at mid-bay
            pts = [(a, y0), (a, split - 2.6), (a + (b - a) * .15, split - 1.4), (a + (b - a) * .85, split + 1.4), (b, split + 2.6), (b, y1)]
            for (u, v), (w, z) in zip(pts, pts[1:]):
                h = .085; P = lambda t, y, d: e.at(t, y, d)
                m.quad("Fin", P(u - h, v, d1), P(w - h, z, d1), P(w + h, z, d1), P(u + h, v, d1)); m.quad("Fin", P(u - h, v, d0), P(w - h, z, d0), P(w - h, z, d1), P(u - h, v, d1)); m.quad("Fin", P(u + h, v, d1), P(w + h, z, d1), P(w + h, z, d0), P(u + h, v, d0))


def roof(ring, y, box=None):
    m.flat("Roof", ring, y)
    if box: x, z, w, l, h = box; m.prism("Plant", rect(x - w / 2, x + w / 2, z - l / 2, z + l / 2), y, y + h)


# ---- fin slab: highest, on the garden (-X) side
r = rect(FINS[0], FINS[1], S0, S1); roof(r, FINS[2] - .8, (-127.6, -45, 7, 16, 2.4)); m.wall("Fin", offset(r, .1), FINS[2] - 1.6, FINS[2]); m.wall("Fin", offset(r, -.3), FINS[2] - .8, FINS[2], inward=True)
E = edges(r); W = nearest(E, FINS[0], -41)
for e in E:
    curtain(m, e, "Glass", "Dark", 0, e.L, PT, FINS[2] - 1.6, 0, 1.33 if e.L > 20 else 1.4, 4.03, .06, .08)
    for y in np.arange(PT + 4.03, FINS[2] - 2, 4.03): m.rib("Dark", e, 0, e.L, y - .1, y + .1, 0, .06, "f")
    if e.n[0] > .5: continue
    fork(e, .3, e.L - .3, PT, 23.5, FINS[2] - .2, 0, .62, 14 if e is W else 3)
# ---- flush glass slab
r = rect(GLASS[0], GLASS[1], S0 + .4, S1 - .4); roof(r, GLASS[2], (-118, -40, 4, 20, 2))
for e in edges(r):
    if abs(e.n[1]) > .5: curtain(m, e, "Blue", "Dark", 0, e.L, PT, GLASS[2] - 2.6, 0, 1.15, 2.015, .05, .05); m.rib("Pale", e, 0, e.L, GLASS[2] - 2.6, GLASS[2] + .6, -.3, .02, "ft")
m.wall("Blue", r, GLASS[2] - 3, GLASS[2])
# ---- stone grid slab: irregular windows, open loggia below, open frame above
r = rect(GRID[0], GRID[1], S0, S1); roof(offset(r, -.3), 67.9, (-108, -36, 5, 18, 2.2)); E = edges(r)
for e in E:
    if e.n[0] < -.5: m.wall("Mauve", [e.p, e.q], 66, 68.5, closed=False); continue
    long_ = e.L > 20
    cols = [(e.L - a - w, e.L - a) for a, w in COLS][::-1] if long_ and e.at(0, 0)[2] < e.at(e.L, 0)[2] else [(a, a + w) for a, w in COLS]
    if not long_:                                                  # ends: narrow, wide, narrow, wide, narrow, narrow
        k = e.L / 12.9; cols = [(a * k, (a + w) * k) for a, w in ((1.1, .75), (2.9, 1.3), (5.2, .75), (6.9, 1.3), (9.2, .75), (10.8, .75))]
    rows = sorted(ROWS); m.windows(e, "Mauve", "GridGlass", cols, rows, 0, .6, y0=18.4, y1=68.5)
    for a, b in rows:
        if b - a > 5:
            for c0, c1 in cols: m.rib("Dark", e, c0, c1, (a + b) / 2 - .16, (a + b) / 2 + .16, -.6, -.5, "ft")
    m.panel("Shop", e, 0, e.L, PT, 18.4, -2.2)                      # recessed loggia storey
    for t in bays(e.L, 8.9 if long_ else 6.4): m.fin("Mauve", e, min(max(t, .5), e.L - .5), 1, PT, 18.4, -1.1, 0)
    n = 6 if long_ else 2                                          # open roof frame
    B = bays(e.L, e.L / n, .8, e.L - .8)
    for t in B: m.rib("Mauve", e, t - .8, t + .8, 68.5, 71.3, -1.2, 0, "flrk")
    m.rib("Mauve", e, 0, e.L, 71.3, 72.5, -1.2, 0, "fktb")
m.flat("MauveDark", r, 18.4, False)
# ---- podium
P = rect(X0, X1, Z0, Z1); m.flat("Roof", P, PT - .25); E = edges(P); street = nearest(E, -113, Z1); rear = nearest(E, -113, Z0); se = nearest(E, X1, -41); nw = nearest(E, X0, -41)
for e in E:
    low = -7.2 if e is rear else 0; a, b = 3.8, e.L - 3.8
    m.rib("Mauve", e, 0, e.L, 13.2, PT, -1.4, 0, "fb"); m.rib("Mauve", e, 0, e.L, PT - .3, PT, -.5, 0, "tk")
    for t0, t1 in ((0, a), (b, e.L)): m.rib("Mauve", e, t0, t1, low, 13.2, -1.4, 0, "flr")
    if e is rear:                                                  # road side: one glazed front down to the forecourt, fins full height
        curtain(m, e, "Glass", "Dark", a, b, low, 13.2, -1.3, 1.7, 2.6); fork(e, a + .1, b - .1, low, 4.5, 13.2, -1.3, -.35, max(3, round((b - a) / 4))); continue
    curtain(m, e, "Shop", "Dark", a, b, low, 4.2, -1.3, 1.7, 9); m.rib("Fin", e, a, b, 4.2, 5.3, -1.3, -.9, "ftb"); curtain(m, e, "Glass", "Dark", a, b, 5.3, 13.2, -1.3, 1.7, 2.6)
    n = max(3, round((b - a) / 4)); fork(e, a + .1, b - .1, 5.3, 9.4, 13.2, -1.3, -.35, n)
    if low < 0: m.rib("Mauve", e, a, b, -.5, .5, -1.3, -.2, "ftb")
# white splayed stone portal on the south-east side
c = se.L - (se.at(0, 0)[2] - Z0 if se.u[1] < 0 else 0); c = min(range(2), key=lambda q: abs(se.at((26.6, se.L - 26.6)[q], 0)[2] - (Z1 - 26.6))); c = (26.6, se.L - 26.6)[c]
for t0, t1, y0, y1 in ((c - 6.4, c - 4.9, 0, 17.5), (c + 4.9, c + 6.4, 0, 17.5), (c - 4.9, c + 4.9, 15.6, 17.5)): m.rib("White", se, t0, t1, y0, y1, -1.4, 1, "flrtbk")
A = se.at
for s in (-1, 1): q = [A(c + s * 4.9, 0, 1.02), A(c + s * 4.9, 15.6, 1.02), A(c + s * 3.4, 14.2, -1.1), A(c + s * 3.4, 0, -1.1)]; m.quad("White", *(q if s < 0 else q[::-1]))
m.quad("White", A(c - 4.9, 15.6, 1.02), A(c + 4.9, 15.6, 1.02), A(c + 3.4, 14.2, -1.1), A(c - 3.4, 14.2, -1.1)); curtain(m, se, "Shop", "Dark", c - 3.4, c + 3.4, 0, 14.2, -1.05, 1.36, 2.4); revolving(m, se, c, 0, -.9, 1.5, 3.4)
# street entrance and sign
t = street.L * .72 if street.at(street.L * .72, 0)[0] < -113 else street.L * .28
m.rib("White", street, t - 3.2, t + 3.2, 0, 5.2, -1.3, .1, "flrt"); curtain(m, street, "Shop", "Dark", t - 2.7, t + 2.7, 0, 4.6, .12, 1.8, 3); m.sign(street, t, 6.1, -.3, 6.5, 1.0, "KuveytTürk", (240, 238, 230)); m.sign(rear, rear.L / 2, 14.3, .05, 9, 1.2, "KuveytTürk", (240, 238, 230))
# terrace rail and planters on the south-east edge (trees are planted in the game)
e = se.shifted(-.4); m.panel("Rail", e, 0, e.L, PT, PT + 1.05); f = e.flip(); m.panel("Rail", f, 0, f.L, PT, PT + 1.05)
for t in bays(se.L, se.L / 7, 4, se.L - 4): x, z = se.plan(t, -4.6); m.prism("White", rect(x - .7, x + .7, z - .7, z + .7), PT - .25, PT + .55)
m.collider(P, -7.2, PT); m.collider(rect(FINS[0], GRID[1], S0, S1), PT, 72)
if __name__ == "__main__": m.export()
