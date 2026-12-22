"""Bare-earth terrain, road levels and surrounding buildings -> terrain.json (campus frame v2, metres, Y=0 at +83.90 m).

  uv run --with numpy,scipy,rasterio,shapely,opencv-python-headless python -I tools/campus/terrain.py CACHE_DIR
CACHE_DIR holds cop.tif / cop40.tif (Copernicus GLO-30 N41/N40 E029), trace.json (digitize.py) and lean.json (satellite fit).
Levels: plaza +83.90, ground floor +77.00 (architects' drawings); ring road from assets/models/site_levels.py and the other
roads near the campus from Street View (KNOWN below); everything else Copernicus GLO-30, buildings and trees filtered out, lowered 2.5 m to agree with Esri's ground model.
"""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/models'))
from site_levels import ring_level
import numpy as np, rasterio
from scipy import ndimage as ni, sparse as sp
from scipy.sparse.linalg import spsolve
from shapely.geometry import Polygon, LineString, Point
from shapely import prepare, contains_xy, distance, points
D = sys.argv[1]; R = os.path.expanduser('~/Pictures/ifc-reference/00-site/')
j = lambda p: json.load(open(p))
T, q, C = j(D + '/trace.json'), j(D + '/lean.json'), j(R + 'campus-frame/calib.json')
S = C['scale_m_per_px']; a = complex(*C['a']); b = complex(*C['b'])
A = np.array([[q[0], q[1]], [q[3], q[4]]]); t = np.array([q[2] + q[6] * -7, q[5] + q[7] * -7]); Ai = np.linalg.inv(A)
def ll2v(lat, lon):
    g = ((np.asarray(lon) - C['lon0']) * C['kx'] + 1j * (np.asarray(lat) - C['lat0']) * C['ky'] - b) / a
    o = np.stack([(g.real - 1000) * S, (-g.imag - 560) * S], -1)
    return (o - t) @ Ai.T
def v2ll(X, Z):
    o = np.stack([X, Z], -1) @ A.T + t
    g = a * ((o[..., 0] / S + 1000) - 1j * (o[..., 1] / S + 560)) + b
    return g.imag / C['ky'] + C['lat0'], g.real / C['kx'] + C['lon0']
kerb = Polygon(T['kerb']); ring = kerb.buffer(8.5, join_style=1); ringline = ring.exterior
LOWER = -6.9
# road surface levels read from Street View capture altitudes or solved cameras: x, z, y
KNOWN = [(-601, 27, -23), (326, -167, -17.9), (453, -207, -17.4), (351, -215, -26.7), (505, 16, -7.9), (568, -86, -8.1), (339, 205, -7.4), (62.6, -343, -29.9), (-144, -278, -15.9),
         (-625, 326, -46.9), (-619, -206, -40.9), (-611, -257, -41.9), (131, 315, -11.9), (204, 199, -1.5), (755, -163, -9.9), (-178, 301, -4.9)]
# O-4 main line: one profile for all parallel carriageways (Google capture altitudes, level with the ring road's -6.9)
MAIN = np.array([(-1100, 240, -14.9), (-784, 235, -14.9), (-448, 250, -13.9), (-395, 251, -13.6), (-291, 257, -13.1), (-182, 261, -12.2), (-63, 262, -10.9), (91, 254, -9), (213, 239, -7.9), (332, 218, -7), (455, 193, -6.2), (533, 165, -5.6), (607, 131, -5), (709, 78, -4.8)])
def main_line(p):
    L_ = LineString(MAIN[:, :2]); q = Point(*p); d_ = L_.project(q); c_ = np.r_[0, np.cumsum(np.hypot(*np.diff(MAIN[:, :2], axis=0).T))]
    return L_.distance(q), float(np.interp(d_, c_, MAIN[:, 2]))
# the far carriageway of Finans Caddesi stays high from X -407 to -225 while the campus side dips (Street View)
SPLIT = lambda x: np.interp(x, [-407, -375, -330, -290, -250, -225], [0, .5, 1, 1, .5, 0])
# ---- natural ground -------------------------------------------------------------------------------------------
G = 6.25; xs = np.arange(-1000, 1000.1, G); zs = np.arange(-800, 800.1, G); X, Z = np.meshgrid(xs, zs)
c1 = rasterio.open(D + '/cop.tif'); tr = c1.transform
M = np.vstack([c1.read(1)[-120:], rasterio.open(D + '/cop40.tif').read(1)[:120]])
F = ni.gaussian_filter(np.minimum(M, ni.grey_opening(M, size=(3, 3)) + 1.5), .8)
def nat(X, Z):
    la, lo = v2ll(X, Z)
    return ni.map_coordinates(F, [(la - tr.f) / tr.e - .5 - 3480, (lo - tr.c) / tr.a - .5], order=3, mode='nearest') - 2.5 - 83.9
N = nat(X, Z)
# ---- roads ----------------------------------------------------------------------------------------------------
WID = dict(motorway=15, trunk=14, primary=11, secondary=10, tertiary=9, unclassified=7, residential=7, living_street=6, motorway_link=8, trunk_link=8, primary_link=8, secondary_link=8, tertiary_link=7)
E = j(R + 'osm/campus-bbox-buildings-roads.json')['elements']
raw = []
for e in E:
    tg = e.get('tags', {}); h = tg.get('highway')
    if h not in WID or tg.get('tunnel') in ('yes', 'building_passage') or not e.get('geometry'): continue
    raw.append((h, int(tg.get('layer', 1 if tg.get('bridge') else 0)) if tg.get('bridge') else 0, ll2v([p['lat'] for p in e['geometry']], [p['lon'] for p in e['geometry']]), [(round(p['lat'], 7), round(p['lon'], 7)) for p in e['geometry']]))
# pull OSM onto the architects' ring road: displacement measured where OSM's ring runs, faded out with distance
src, dsp = [], []
for h, l, p, _ in raw:
    if h in ('secondary', 'tertiary'):
        for x, z in p:
            dd = ringline.distance(Point(x, z))
            if dd < 24 and h == 'secondary':
                n = ringline.interpolate(ringline.project(Point(x, z))); src.append((x, z)); dsp.append((n.x - x, n.y - z))
src, dsp = np.array(src), np.array(dsp); print('ring samples', len(src), 'mean shift', dsp.mean(0).round(1), 'max', np.hypot(*dsp.T).max().round(1))
def warp(p):
    d = np.hypot(p[:, None, 0] - src[None, :, 0], p[:, None, 1] - src[None, :, 1]); w = np.exp(-(d / 45) ** 2) + 1e-12
    k = np.exp(-(np.minimum(d.min(1), 400) / 140) ** 2)[:, None]
    return p + (w @ dsp / w.sum(1)[:, None]) * k
# node graph along the roads
key, pos, dem, edges, segs = {}, [], [], [], []
def node(k, p):
    if k not in key: key[k] = len(pos); pos.append(p)
    return key[k]
inner = kerb.buffer(-3); prepare(inner)
for ri, (h, l, p, ids) in enumerate(raw):
    p = warp(p); ln = LineString(p)
    if ln.distance(Point(0, 0)) > 1150 or inner.intersection(ln).length > .5 * ln.length: continue
    path = []
    for i in range(len(p)):
        path.append(node(ids[i], p[i]))
        if i < len(p) - 1:
            n = int(np.hypot(*(p[i + 1] - p[i])) // 14)
            for m in range(1, n + 1): path.append(node((ri, i, m), p[i] + (p[i + 1] - p[i]) * m / (n + 1)))
    segs.append((h, l, path)); edges += [(u, v) for u, v in zip(path, path[1:])]
pos = np.array(pos); n = len(pos); demn = nat(pos[:, 0], pos[:, 1])
wt = np.full(n, .02); fixed = np.array([ringline.distance(Point(*p)) < 7 for p in pos]); target = demn.copy()
layer = np.zeros(n); mot = np.zeros(n, bool)
for h, l, path in segs:
    if l: layer[path[1:-1]] = l; wt[path[1:-1]] = .0005
    if h in ('motorway', 'trunk') and not l: mot[path] = True
fast_ = np.zeros(n, bool)
for h, l, path in segs:
    if h.startswith(('motorway', 'trunk')): fast_[path] = True
ml = [main_line(p) for p in pos]; on_main = fast_ & np.array([a_ < 27 for a_, _ in ml]) & (pos[:, 0] < 700); prof = np.array([b_ for _, b_ in ml])
near = mot & (np.abs(pos[:, 0]) < 420) & (np.abs(pos[:, 1] - 245) < 70)
target[on_main] = prof[on_main]; wt[on_main] = 30
target[fixed] = [ring_level(*p) for p in pos[fixed]]; wt[fixed] = 50
for kx, kz, ky in KNOWN:                                    # nearest road node takes the measured level
    dk = np.hypot(pos[:, 0] - kx, pos[:, 1] - kz); dk[fixed] = 1e9; k_ = int(dk.argmin())
    if dk[k_] < 25: target[k_] = ky; wt[k_] = 8
    else: print('  no road near', kx, kz, round(dk[k_]))
# grade separation: every crossing of an elevated road over a lower one needs 6.4 m
cross = []
L = [(LineString(pos[pt]), l, pt) for h, l, pt in segs]
near_n = lambda pt, c: pt[int(np.argmin(np.hypot(*(pos[pt] - c).T)))]
for i in range(len(L)):
    for k in range(i + 1, len(L)):
        if L[i][1] != L[k][1] and L[i][0].crosses(L[k][0]):
            g = L[i][0].intersection(L[k][0]); g = g if g.geom_type == 'Point' else g.geoms[0]
            hi, lo = (L[i], L[k]) if L[i][1] > L[k][1] else (L[k], L[i]); c = np.array([g.x, g.y]); cross.append((near_n(hi[2], c), near_n(lo[2], c)))
e = np.array(edges); ln = np.maximum(np.hypot(*(pos[e[:, 0]] - pos[e[:, 1]]).T), 2)
B = sp.csr_matrix((np.r_[1 / ln, -1 / ln] * 3, (np.r_[range(len(e)), range(len(e))], np.r_[e[:, 0], e[:, 1]])), (len(e), n))
act, ew = [], np.ones(len(e))
Lp = sp.csr_matrix((np.r_[np.ones(len(e)), np.ones(len(e))], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)); deg = np.asarray(Lp.sum(1)).ravel(); Bend = sp.diags(1 / np.maximum(deg, 1)) @ Lp - sp.identity(n)
for it in range(40):
    H = sp.diags(wt) + B.T @ sp.diags(ew) @ B * .6 + Bend.T @ Bend * 1.5; r = wt * target
    if act:
        ca = np.array(act); Cc = sp.csr_matrix((np.r_[np.ones(len(ca)), -np.ones(len(ca))], (np.r_[range(len(ca)), range(len(ca))], np.r_[ca[:, 0], ca[:, 1]])), (len(ca), n)); H = H + 40 * Cc.T @ Cc; r = r + 40 * Cc.T @ np.full(len(ca), 6.5)
    y = spsolve(H.tocsc(), r); bad = [c for c in cross if y[c[0]] - y[c[1]] < 6.3 and c not in act]
    act += bad; steep = np.abs(y[e[:, 0]] - y[e[:, 1]]) / ln > .085
    if not bad and not steep.any(): break
    ew[steep] *= 1.6
gr = np.abs(y[e[:, 0]] - y[e[:, 1]]) / ln
for a_, b_ in cross:
    if y[a_] - y[b_] < 6: print('  low crossing', pos[a_].round(), pos[b_].round(), y[a_].round(1), y[b_].round(1), 'same node' if a_ == b_ else '')
print('road nodes', n, 'crossings', len(cross), 'min clearance', round(min(y[a_] - y[b_] for a_, b_ in cross), 1), 'grade p95 %.3f max %.3f' % (np.percentile(gr, 95), gr.max()), 'ring', y[fixed].min().round(1), y[fixed].max().round(1), 'motorway near', y[near].min().round(1), y[near].max().round(1))
# ---- final surface: cut and fill against roads, platform inside the ring ---------------------------------------
Hh = N.copy(); pts = points(X, Z)
dl = np.full(X.shape, 1e9); yl = np.zeros(X.shape)
up, dn = np.full(X.shape, 1e9), np.full(X.shape, -1e9)
for h, l, pt in segs:
    P = pos[pt]; Y = y[pt] - (1.5 if l else 0); hw = WID[h] / 2 + 6
    for i in range(len(pt) - 1):
        p, d = P[i], P[i + 1] - P[i]; LL = d @ d + 1e-9
        i0, i1 = np.searchsorted(xs, [min(p[0], p[0] + d[0]) - 60, max(p[0], p[0] + d[0]) + 60]); k0, k1 = np.searchsorted(zs, [min(p[1], p[1] + d[1]) - 60, max(p[1], p[1] + d[1]) + 60])
        if i0 == i1 or k0 == k1: continue
        sx, sz = X[k0:k1, i0:i1], Z[k0:k1, i0:i1]; u = np.clip(((sx - p[0]) * d[0] + (sz - p[1]) * d[1]) / LL, 0, 1)
        ds = np.hypot(sx - p[0] - u * d[0], sz - p[1] - u * d[1]); yy = Y[i] + u * (Y[i + 1] - Y[i]) - .65; ex = np.maximum(ds - hw, 0)
        up[k0:k1, i0:i1] = np.minimum(up[k0:k1, i0:i1], yy + ex * .5); near_ = ds < dl[k0:k1, i0:i1]
        if l: continue                                       # bridges only keep the ground below them
        dl[k0:k1, i0:i1] = np.where(near_, ds, dl[k0:k1, i0:i1]); yl[k0:k1, i0:i1] = np.where(near_, yy, yl[k0:k1, i0:i1])
        dn[k0:k1, i0:i1] = np.maximum(dn[k0:k1, i0:i1], np.where(ds < 60, yy - ex * .5, -1e9))
Hh = np.minimum(np.maximum(Hh, dn), up)
dr = distance(pts, ring.buffer(8.5)); lev = np.vectorize(ring_level)(X, Z); din = distance(pts, ringline)
fade = np.clip((din - 30) / 40, 0, 1); inside = contains_xy(ring, X, Z)
plat = np.where(inside, lev + (LOWER - lev) * fade, lev) - .45   # at the ring its own level, further in the lower floor
via = (X > 130) & (X < 430) & (Z < 0)                       # the north-east ring road is a viaduct here
Hh = np.where(dr < 60, np.where(via, np.minimum(Hh, plat), np.clip(Hh, plat - dr * .5, plat + dr * .5)), Hh); Hh = np.where(dr == 0, plat, Hh)
Hh = np.where(dr == 0, np.where(via, np.minimum(plat, up), plat), np.minimum(Hh, up))
hi = (X > -407) & (X < -225) & (Z < -179) & (Z > -215); f_ = SPLIT(X) * np.clip((Z + 215) / 20, 0, 1); Hh = np.where(hi, Hh + f_ * np.maximum(-1.8 - Hh, 0), Hh)
print('surface', Hh.min().round(1), Hh.max().round(1), 'ASL', (Hh.min() + 83.9).round(1), (Hh.max() + 83.9).round(1))
# ---- surrounding buildings ------------------------------------------------------------------------------------
ctx = []
sp_ = ni.map_coordinates
for el in E:
    tg = el.get('tags', {})
    if 'building' not in tg or not el.get('geometry') or len(el['geometry']) < 4: continue
    p = Polygon(ll2v([v['lat'] for v in el['geometry']], [v['lon'] for v in el['geometry']])).buffer(0)
    if p.is_empty or p.area < 60 or p.distance(ring) < 12 or abs(p.centroid.x) > 960 or abs(p.centroid.y) > 760: continue
    r = p.minimum_rotated_rectangle; co = np.array(r.exterior.coords)[:4]; ux = co[1] - co[0]; vx = co[2] - co[1]
    f = p.area / max(r.area, 1); w, l_ = np.hypot(*ux) * math.sqrt(f), np.hypot(*vx) * math.sqrt(f)
    try: hgt = float(tg.get('height', '0').split()[0]) or float(tg['building:levels']) * 3.2
    except Exception: hgt = 0
    known = hgt > 0; hgt = hgt or (13 if p.area < 900 else 10)
    cx, cz = r.centroid.x, r.centroid.y; g = lambda xx, zz: float(sp_(Hh, [[(zz + 800) / G], [(xx + 1000) / G]], order=1)[0]); lows = [g(np.clip(c[0], -999, 999), np.clip(c[1], -799, 799)) for c in co]
    ctx.append([round(cx, 1), round(cz, 1), round(w, 1), round(l_, 1), round(math.degrees(math.atan2(ux[1], ux[0])), 1), round(min(lows) - 1, 1), round(max(lows) + hgt, 1)]); ctx[-1].append(int(known))
print('context buildings', len(ctx), 'with mapped heights', sum(c[-1] for c in ctx))
roads = [dict(kind=h, width=WID[h], layer=l, pts=[[round(float(pos[i][0]), 1), round(float(y[i]), 2), round(float(pos[i][1]), 1)] for i in pt]) for h, l, pt in segs]
json.dump(dict(grid=G, x0=-1000, z0=-800, nx=len(xs), nz=len(zs), h=Hh.round(2).tolist(), roads=roads, context=ctx, ring=[[round(x, 1), round(z, 1)] for x, z in ringline.simplify(.7).coords[:-1]]), open(D + '/terrain.json', 'w'))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fg, ax = plt.subplots(figsize=(16, 12.5)); hs = matplotlib.colors.LightSource(315, 45); im = ax.imshow(hs.shade(Hh + 83.9, plt.cm.terrain, vert_exag=2, dx=G, dy=G, vmin=30, vmax=110), extent=[-1000, 1000, 800, -800]); cs = ax.contour(X, Z, Hh + 83.9, range(30, 115, 5), colors='k', linewidths=.4); ax.clabel(cs, fontsize=6)
for r in roads: ax.plot([p[0] for p in r['pts']], [p[2] for p in r['pts']], 'r' if r['layer'] else 'w', lw=r['width'] / 6)
ax.plot(*np.array(T['deck'] + T['deck'][:1]).T, 'm', lw=1.5); ax.set_xlim(-1000, 1000); ax.set_ylim(800, -800); fg.tight_layout(); fg.savefig(D + '/terrain.jpg', dpi=90)
