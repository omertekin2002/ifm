"""Unbadged 2015-2018 five-door hatchback, drivable: car body and one wheel.
Run: ~/.cache/ifm-dem/venv/bin/python assets/vehicles/auris.py      metres, X forward, Y up, +Z = the car's right side

auris_shape.json  control cage of the body and the outlines of every feature on it, measured from photographs
auris_fair.py     takes the waves out of the cage (run once after changing it)
auris_subd.py     Catmull-Clark subdivision          auris_skin.py  cutting the skin along outlines
auris_cabin.py    writer, solids, seats, dashboard   auris.py       this file: regions, lamps, trim, wheel
"""
import json, sys
from pathlib import Path
from math import pi, sin, cos, tau, radians
import numpy as np
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auris_cabin as cab
from auris_cabin import Model, META, HUBS, write, rounded, lathe, ellipse, lin, mix, unit
from auris_fair import fine_cage, normals as cage_normals
from auris_skin import Skin, refine, displace, smooth_line, VIEWS
from shapely.geometry import Polygon, LineString, box
import mapbox_earcut as ec
from scipy.spatial import cKDTree

S = json.loads((Path(__file__).resolve().parent / 'auris_shape.json').read_text())
MATS = [('Paint', 'Metal', (117, 109, 104), .17, 0), ('PaintDark', 'SmoothPlastic', (20, 21, 24), .14, 0), ('Glass', 'Glass', (22, 26, 30), .11, .25), ('Trim', 'SmoothPlastic', (24, 24, 26), 0, 0),
        ('Metal', 'Metal', (150, 152, 156), .12, 0), ('Chrome', 'Metal', (216, 219, 223), .35, 0), ('LightClear', 'Glass', (62, 68, 74), .06, .84), ('DRL', 'Neon', (235, 244, 255), 0, 0),
        ('TailLight', 'SmoothPlastic', (112, 6, 13), .14, 0), ('TailGlow', 'Neon', (255, 44, 30), 0, 0), ('Plate', 'SmoothPlastic', (236, 236, 233), 0, 0), ('Interior', 'SmoothPlastic', (55, 54, 56), 0, 0),
        ('InteriorLight', 'SmoothPlastic', (176, 171, 161), 0, 0), ('Screen', 'SmoothPlastic', (47, 123, 165), .07, 0), ('Disc', 'Metal', (91, 92, 95), .05, 0)]
ANGLE = dict(Paint=50, PaintDark=45, Glass=60, Trim=38, Metal=45, Chrome=50, LightClear=50, DRL=40, TailLight=47, TailGlow=45, Plate=15, Interior=55, InteriorLight=50, Screen=45, Disc=35)
sm = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1))

sm5 = lambda t: (lambda u: u ** 3 * (10 - 15 * u + 6 * u * u))(np.clip(t, 0, 1));

# ---- body surface -------------------------------------------------------------------------------------------------
def arch_distance(X, front):
    cx = 1.300 if front else -1.300
    return np.hypot(X[..., 0] - cx, np.maximum(X[..., 1] - .315, 0)) - .372
# feature creases: outline, height, width of the flanks, fade at both ends (all in photo metres)
CREASE = [('cheek', .0060, .115, .38, .25), ('lipCrease', .0040, .055, .16, 0), ('shelf', .0048, .070, .20, 0), ('shoulder', .0040, .085, .22, .40), ('doorCrease', .0045, .100, .30, .30), ('bonnetV', .0030, .150, .50, .30)]
def polyline_distance(X, p, reach=9.):
    """Distance to a polyline and the arc length of the foot point; points further away than `reach` get 9."""
    l = np.linalg.norm(np.diff(p, axis=0), axis=1); s0 = np.r_[0, np.cumsum(l)]; best = np.full(len(X), 9.); at = np.zeros(len(X)); d, v = cKDTree(p).query(X, distance_upper_bound=reach + l.max()); k = np.flatnonzero(np.isfinite(d)); v = v[k]; Q = X[k]
    for o in (-1, 0):       # the foot lies on one of the two segments at the nearest vertex
        i = np.clip(v + o, 0, len(l) - 1); ab = p[i + 1] - p[i]; t = np.clip(((Q - p[i]) * ab).sum(1) / l[i] ** 2, 0, 1); e = np.linalg.norm(Q - p[i] - t[:, None] * ab, axis=1); j = e < best[k]; best[k[j]] = e[j]; at[k[j]] = s0[i[j]] + t[j] * l[i[j]]
    return best, at, s0[-1]
def relief(X):
    """Fine modelling on top of the cage: the feature creases (the flare of the wheel arches is part of the faired cage)."""
    d = 0; Y = X * [1, 1, 0] + [0, 0, 1] * abs(X)
    for n, h, w, f0, f1 in CREASE:
        r, at, L = polyline_distance(Y, CREST[n], w); d = d + h * np.clip(1 - np.sqrt(r * r + 4e-6) / w, 0, 1) ** 3 * (sm5(at / f0) if f0 else 1) * (sm5((L - at) / f1) if f1 else 1)
    return d
def fine(c, n):
    y = c * [1, 1, 0] + abs(c) * [0, 0, 1]; return np.any([polyline_distance(y, CREST[n], .04)[0] < .028 for n, *_ in CREASE], 0)
P = np.array(S['cage']); O = {k: np.array(v['pts']) for k, v in S['outlines'].items()}
for k, v in O.items():      # lines that were traced to the centre plane end exactly on it
    if not S['outlines'][k]['closed']:
        for i in (0, -1):
            if abs(v[i][2]) < .03: v[i][2] = 0
RAW = dict(O, shoulder=np.array([(-1.46, 1.0, .765), (-1.1, .977, .785), (-.78, .96, .797), (-.12, .92, .812), (.53, .87, .822), (.9, .83, .83), (1.15, .79, .838)]), doorCrease=np.array([(-1.0, .425, .865), (-.5, .395, .845), (0, .37, .84), (.5, .35, .84), (1.0, .335, .85)]),
           bonnetV=np.array([(1.10, 1.0, .60), (1.35, .965, .535), (1.60, .915, .455), (1.85, .845, .345), (2.03, .765, .20)]))
CREST = {n: smooth_line(RAW[n], .012, 170) for n, *_ in CREASE}
P, F, _ = fine_cage(P, np.array(S['faces']), S['creases']); P = P + cage_normals(P, F)[0] * (np.array(S['fair']) * 1e-5)[:, None]
X, N, F = refine(P, F, [], fine, 1)
def seams(X, N, F):
    """Put mesh edges along the crests of the creases before they are raised, so highlights break on a clean line."""
    s = Skin(X, N, F); view = dict(cheek='front', lipCrease='front', shelf='tail', shoulder='side', doorCrease='side', bonnetV='top')
    for n, h, w, *_ in CREASE:
        q = LineString(smooth_line(RAW[n], .02, 60) @ VIEWS[view[n]][:2].T)
        for i, r in enumerate((w * .33, .002)): s.cut(q.buffer(r, cap_style='flat'), view[n], f'{n}{i}', where=lambda c: (c[:, 1] < .75) if n in ('cheek', 'lipCrease', 'shelf') else np.ones(len(c), bool))
    P_, N_, F_, L = s.weld(); return P_, N_, F_, np.isin(L, [i for i, n in enumerate(s.names) if n.endswith('1')])
X, N, F, CRESTS = seams(X, N, F); X, N = displace(X, N, F, relief)
K, KF, KR = np.array([1, 1.013576, .991460]), .983302, .957831       # scale from the photographs to the published length, width and height
def warp(p):
    """Photo measurements -> published length, width and height (all corrections under 3 %)."""
    q = np.array(p, float) * K; x = q[..., 0]; q[..., 0] = np.where(x > 1.3, 1.3 + (x - 1.3) * KF, np.where(x < -1.3, -1.3 + (x + 1.3) * KR, x)); return q
X = warp(X); N = unit(N / K); O = {k: warp(v) for k, v in O.items()}
CLOSED = {k for k, v in S['outlines'].items() if v['closed']}
def line(name, step=.018, corner=40): return smooth_line(O[name], step, corner, name in CLOSED)
def join(*p): return np.concatenate([np.atleast_2d(q) for q in p])
def out0(p): return join(p, np.array(p[-1]) * [1, 1, 0] + [0, 0, -.03])         # carry a line across the centre plane

def skin():
    s = Skin(X, N, F); s.lab[CRESTS] = s.id('crest')         # crest lines keep their edges when the mesh is thinned out
    side, front, rear, top = 'side', 'front', 'rear', 'top'
    fr, rr = (lambda c: c[:, 0] > 1.2), (lambda c: c[:, 0] < -1.3)
    # wheel openings
    for n in ('archF', 'archR'):
        a = line(n, .02); s.cut(s.poly(join(a, [a[-1][0], -.1, .8], [a[0][0], -.1, .8]), side), side, 'open')
    # black skirt and sill below the painted edge
    k = line('skirt'); s.cut(s.poly(join(out0(k[::-1])[::-1], [1.62, k[-1][1] - .004, .85], [1.60, -.2, .85], [2.2, -.2, -.03]), front), front, 'skirt', only=['Paint'], where=fr)
    lo = line('sillLow', .2); s.cut(s.poly(join([-1.1, lo[0][1], .8], lo, [1.05, lo[-1][1], .8], [1.05, 0, .8], [-1.1, 0, .8]), side), side, 'skirt', only=['Paint'], where=lambda c: abs(c[:, 0]) < 1.1)
    d = line('diff'); b = line('rbLow'); s.cut(s.poly(join([-2.2, d[0][1], -.05], d[0], d, b[1:], [-1.60, b[-1][1] - .012, .85], [-1.6, -.2, .85], [-2.2, -.2, -.05]), rear), rear, 'diffuser', only=['Paint'], where=rr)
    # side windows: black surround, panes
    dl = join(line('belt', .03), line('glassTop', .03)[::-1][1:], line('quarter', .03)[::-1][1:-1])
    s.cut(s.poly(dl, side), side, 'surround')
    for n in ('glF', 'glR', 'glT', 'glQ'): s.cut(s.poly(smooth_line(O[n], .03, 38, True), side).buffer(-.001), side, 'pane', only=['surround'])
    a, b = (O['glR'][7] + O['glT'][2]) / 2, (O['glR'][8] + O['glT'][1]) / 2; e = (b - a) * .12; s.gap([a - e, b + e], side, 'surround', w=.017, only=['pane'])     # bar in the rear door window
    # windscreen, cowl, roof panel, rear window
    ws = SCREEN; s.cut(s.poly(ws['rim'], top), top, 'frit', where=lambda c: (c[:, 0] > .1)); s.cut(s.poly(ws['glass'], top), top, 'screen', only=['frit']); s.cut(s.poly(ws['cowl'], top), top, 'cowl', only=['Paint', 'frit'], where=fr if 0 else (lambda c: c[:, 0] > .8))
    s.cut(s.poly(ws['roof'], top), top, 'roof', only=['Paint', 'frit'], where=lambda c: c[:, 1] > 1.2)
    g = join(line('rgSide', .02)[::-1], line('rgLow', .02)); s.cut(s.poly(join([g[0][0] + .05, g[0][1] + .06, -.03], [g[0][0] + .05, g[0][1] + .06, g[0][2] - .05], g, [g[-1][0], g[-1][1], -.03]), 'tail'), 'tail', 'rearframe', where=lambda c: (c[:, 0] < -1.4) & (c[:, 1] > 1.0))
    s.cut(s.poly(join([-1.6, 1.36, -.05], [-1.5, 1.36, g[0][2] - .07], g, [-1.86, g[-1][1], -.05]), 'tail').buffer(-.022), 'tail', 'rearpane', only=['rearframe'])
    # head lamp, grille bar, openings
    lamp = s.poly(line('lamp', .014), front); s.cut(lamp.buffer(.0028), front, 'gap', only=['Paint'], where=fr); s.cut(lamp, front, 'lamp', where=fr)
    bt, gu = line('bar', .012), line('grUp', .012)
    s.cut(s.poly(join(line('strip2b', .012)[0], bt[0], out0(bt), out0(gu)[::-1]), front), front, 'grille', only=['Paint'], where=fr)
    lw = O['lowOpen']; i = 14; tp, bo = smooth_line(lw[:14], .015, 45), smooth_line(lw[13:], .015, 45); low = join(tp, bo[1:]); low = join([low[0][0], low[0][1], -.03], low, [low[-1][0], low[-1][1], -.03])
    s.cut(s.poly(low, front), front, 'corner', only=['Paint'], where=fr)
    c = smooth_line(O['corner'], .015, 45); a, b_ = lw[0], lw[-1]; s.cut(s.poly(join(c, smooth_line(lw[[18, 19, 20, 21, 22]], .02, 45), b_ * [1, 1, 0] - [0, 0, .03], a * [1, 1, 0] - [0, 0, .03], smooth_line(lw[[0, 1, 2, 3]], .02, 45)), front), front, 'intake', only=['corner'], where=fr)
    # rear lamps, bumper inserts, recesses
    s.cut(s.poly(line('tlOutT', .014), rear), rear, 'red', where=rr); s.cut(s.poly(line('tlIn', .014), rear), rear, 'red', where=rr)
    r = line('tlRed'); s.cut(s.poly(join(r[0] + [0, 0, .02], r, r[-1] + [0, 0, -.04], [r[-1][0], r[-1][1] - .2, r[-1][2] - .04], [r[0][0], r[0][1] - .2, r[0][2] + .02]), 'tail'), 'tail', 'clear', only=['red'], where=lambda c: (c[:, 2] < TLS(c[:, 1])) & (c[:, 0] < -1.6))
    r = line('tlRedO'); q = O['tlOutT']; s.cut(s.poly(join(r[0] + [-.02, 0, -.02], r, q[11] + [0, -.02, 0], q[12] + [0, -.03, 0], q[13] + [-.03, -.03, -.02]), rear), rear, 'clear', only=['red'], where=lambda c: c[:, 2] > TLS(c[:, 1]) - .004)
    s.cut(s.poly(line('refl', .014), rear), rear, 'insert', where=rr); s.cut(s.poly(line('reflRed', .014), rear), rear, 'reflector', only=['insert'], where=rr)
    h = smooth_line(O['rplate'], .02, 30); s.cut(s.poly(join(out0([h[0]])[1], h, out0([h[-1]])[1]), 'tail'), 'tail', 'platebay', only=['Paint'], where=rr)
    s.cut(s.poly(GRIP['outline'], 'tail'), 'tail', 'grip', only=['Paint'], where=rr)
    for n in ('handleR', 'handleF'): s.cut(s.poly(line(n, .012, 170), side), side, 'scoop', only=['Paint'])
    # shut lines
    body = ['Paint']
    s.gap(line('gapA'), side, only=body + ['surround']); s.gap(join(line('doorLow'), line('doorLow2')[1:]), side, only=body)
    s.gap(line('gapB'), side, only=body + ['surround']); s.gap(line('gapC'), side, only=body + ['surround'])
    s.gap(line('bonnetSide'), top, only=body, where=fr if 0 else (lambda c: c[:, 0] > 1.0)); s.gap(line('fbGap'), side, only=body, w=.0035); s.gap(join(O['tlBot_'], O['rbGap_']), side, only=body, w=.0035)
    s.gap(line('hatchLow'), 'tail', w=.007, only=body, where=rr); s.gap(line('tlSeam_'), rear, w=.006, only=['red', 'clear'], where=rr)
    s.gap(line('tow', .01), front, w=.0018, only=body, where=fr)
    return s

TLS = None; SCREEN = {}; GRIP = {}
def prepare():
    """Outlines derived from the traces: windscreen, roof panel, lamp seam."""
    global TLS
    q = O['tlOutT']; seam = join(q[13], q[14], q[15], q[16]); O['tlSeam_'] = join(seam[0] - [0, .01, 0], seam, seam[-1] + [.02, .012, 0]); o = np.argsort(seam[:, 1]); TLS = lambda y: np.interp(y, seam[o, 1], seam[o, 2])
    h = O['hrec']; y1, y0, w1 = h[:, 1].max() - .004, h[:, 1].min() - .004, abs(h[:, 2]).max() * 1.03        # hand recess under the emblem
    GRIP['ctr'] = np.array([-1.95, (y0 + y1) / 2, 0]); GRIP['edge'] = GRIP['ctr'] + np.array([(0, -(y1 - y0) / 2 * cos(a), w1 * (sin(a) ** .84) * (1 - .16 * cos(a))) for a in lin(0, pi, 20)]); GRIP['outline'] = join(GRIP['edge'], GRIP['edge'][::-1] * [1, 1, 0] - [0, 0, .02])
    O['tlBot_'] = O['tlOut'][8:9]; a = O['archR']; O['rbGap_'] = np.array([O['tlOut'][8] + (a[5] - O['tlOut'][8]) * t + np.array([.0, .012, 0]) * sin(pi * t) for t in lin(0, 1, 8)][1:])
    c = O['bonnetSide'][0]; re = warp([(x, 1.4, np.interp(x, [-1.42, -1.1, -.7, -.3, .05, .22], [.468, .484, .496, .505, .514, .522])) for x in np.linspace(.2, -1.42, 24)])
    def half(p): return join(p, np.array(p)[::-1] * [1, 1, -1])
    A = warp([(1.142, .99, .664), (1.075, 1.0, .672), (.95, 1.05, .652), (.73, 1.16, .607), (.50, 1.265, .568), (.30, 1.345, .535)]); A = smooth_line(A, .04, 60); tp = warp([(.3225, 1.352, .48), (.335, 1.355, .42), (.346, 1.357, .33), (.354, 1.358, .22), (.3585, 1.36, .11), (.36, 1.36, 0)]); bt = warp([(1.175, .98, .52), (1.20, .97, .35), (1.215, .97, .15), (1.22, .97, 0)])
    rim = join(bt[::-1], A, tp); SCREEN['rim'] = half(join(bt[::-1][:-1], A, tp)); g = Polygon(SCREEN['rim'][:, [0, 2]]).buffer(-.028, join_style='round'); gx = np.array(g.exterior.coords)[:-1]; SCREEN['glass'] = np.c_[gx[:, 0], 0 * gx[:, 0], gx[:, 1]]
    bon = warp([(1.147, .99, .672), (1.20, .97, .60), (1.245, .96, .45), (1.27, .96, .25), (1.28, .96, 0)]); bon = smooth_line(bon, .04, 80); SCREEN['cowl'] = half(join(bt[::-1] - [.03, 0, 0], [1.10, 1, .64], bon)); SCREEN['bonnet'] = bon
    sp = line('spTop', .04); z = np.array([(p[2], p[0]) for p in re]); R = join(tp[::-1] + [.008, 0, 0], A[-1] + [.012, 0, 0], A[-1] - [.004, 0, 0], re[re[:, 0] < .24][:], sp[1:]); R[:, 1] = 0; SCREEN['roof'] = half(R)

SPEC = {'Paint': ('Paint', 0, 'Paint', .022), 'crest': ('Paint', 0, 'Paint', .022), 'open': None, 'skirt': ('Trim', -.006), 'diffuser': ('Trim', -.004), 'surround': ('PaintDark', -.002), 'pane': ('Glass', -.0045, 'PaintDark'),
        'frit': ('PaintDark', -.0022), 'screen': ('Glass', -.0032, 'PaintDark'), 'cowl': ('Trim', -.016), 'roof': ('PaintDark', -.0022), 'rearframe': ('PaintDark', -.004), 'rearpane': ('Glass', -.0042, 'PaintDark'),
        'lamp': ('LightClear', 0, 'PaintDark'), 'grille': ('Trim', -.045, 'PaintDark'), 'corner': ('PaintDark', -.010, 'PaintDark'), 'intake': ('Trim', -.055, 'PaintDark'),
        'red': ('TailLight', .001, 'TailLight'), 'clear': ('LightClear', .001, 'TailLight'), 'insert': ('PaintDark', -.012, 'PaintDark'), 'reflector': ('TailLight', -.005, 'TailLight'),
        'grip': None, 'platebay': ('Paint', -.014, 'Paint'), 'scoop': None, 'gap': ('Trim', -.010, 'Paint')}

# ---- helpers on the surface ----------------------------------------------------------------------------------------
def sheet(k, rows, hint, close=False):
    """Quads between point rows, oriented so the average normal agrees with hint(point) or a vector."""
    R = np.asarray(rows, float); a, b, c, d = R[:-1, :-1], R[1:, :-1], R[1:, 1:], R[:-1, 1:]; n = np.cross(c - a, d - b); h = hint(R[:-1, :-1]) if callable(hint) else np.array(hint, float)
    fl = (n * h).sum() < 0
    for q in np.stack([a, b, c, d], 2).reshape(-1, 4, 3): q = q[::-1] if fl else q; cab.m.tris[k] += [(tuple(q[0]), tuple(q[1]), tuple(q[2])), (tuple(q[0]), tuple(q[2]), tuple(q[3]))]
def resample(p, n):
    p = np.asarray(p, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, l[-1], n); return np.stack([np.interp(t, l, p[:, i]) for i in range(3)], 1)
def both(f):
    for s in (1, -1): f(s)
def mir(p, s): return np.asarray(p, float) * [1, 1, s]
def band(sk, k, a, b, off, bulge, n=5, cols=None, lip=.006, power=.5):
    """Raised strip between two lines on the skin with a rounded section, both sides of the car."""
    cols = cols or max(3, int(np.linalg.norm(np.diff(a, axis=0), axis=1).sum() / .03)); A, B = resample(a, cols), resample(b, cols); pa, na = sk.foot(A); pb, nb = sk.foot(B); rows = [pa - na * lip]
    for t in lin(0, 1, n): c, nn = sk.foot(pa + (pb - pa) * t); rows.append(c + nn * (off + bulge * (4 * t * (1 - t)) ** power))
    rows.append(pb - nb * lip); R = np.array(rows)
    both(lambda s: sheet(k, mir(R, s), unit(mir(na + nb, s).mean(0))))
def rope(sk, k, p, r, off=0., cols=None, flat=1., n=4):
    """Half-round bead of radius r along a line on the skin."""
    cols = cols or max(3, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / .03)); A = resample(p, cols); c, nn = sk.foot(A); t = unit(np.gradient(c, axis=0)); b = np.cross(nn, t); w = r if np.ndim(r) == 0 else np.interp(np.linspace(0, 1, cols), np.linspace(0, 1, len(r)), r)[:, None]
    R = np.array([c + nn * off + b * w * cos(a) + nn * w * flat * sin(a) for a in lin(-.25, pi + .25, n)]); both(lambda s: sheet(k, mir(R, s), unit(mir(nn, s).mean(0))))
def dial(k, c, d, prof, n=24, ratio=1.):
    """Turned part about direction d at point c: profile of (radius, height). Ends open unless radius reaches 0."""
    def one(s):
        o, e = mir(c, s), unit(mir(d, s)); a = unit(np.cross([0, 1, 0], e)); b = np.cross(e, a)
        R = np.array([[o + e * h + (a * cos(t) + b * sin(t) * ratio) * r for t in lin(0, tau, n)] for r, h in prof])
        sheet(k, R, lambda q: unit(q - o) * 1.0 + e * .3 if prof[-1][0] == 0 or prof[0][0] > prof[-1][0] else e)
    return one

if __name__ == '__main__':
    sys.modules['auris'] = sys.modules['__main__']; import auris_parts
    auris_parts.main()
