"""Everything that is not body skin: lamps, bar, grilles, mirrors, handles, spoiler, wheel wells, cabin shell, wheel."""
import numpy as np
from math import pi, sin, cos, tau, radians
from scipy.interpolate import LinearNDInterpolator
from shapely.geometry import Polygon, box
import mapbox_earcut as ec
import auris as A
from auris import O, line, sheet, resample, both, mir, band, rope, dial, smooth_line, warp, join, unit, HUBS, META, MATS, ANGLE, SPEC
import auris_cabin as cab
from auris_cabin import Model, rounded, lathe, ellipse, lin, mix, write

def model(name, mats):
    M = Model(name)
    for k, kind, col, refl, alpha in mats: M.mat(k, kind, col, refl, alpha, ANGLE.get(k, 40), not alpha)
    M.skin = {}; cab.use(M); return M
def put(M, k, T, N, mirror=True):
    M.skin.setdefault(k, []).append((T, N))
    if mirror: M.skin[k].append((T[:, ::-1] * [1, 1, -1], N[:, ::-1] * [1, 1, -1]))
def layer(M, sk, labels, off, k, wall=None, top=-.003, behind=0.):
    """Housing under a lens: the same outline pushed in by `off`, with side walls seen from the front."""
    P_, N_, F_, L_ = sk.weld(); key = F_[np.isin(L_, [sk.id(n) for n in labels])]; T, N = P_[key], unit(N_[key]); put(M, k, T + N * off, N)
    ed = {}
    for t in range(len(key)):
        for i in range(3): ed.setdefault(tuple(sorted((key[t, i], key[t, i - 2]))), []).append((t, i))
    W = []
    for l in ed.values():
        if len(l) > 1: continue
        t, i = l[0]; p, q = T[t, i], T[t, (i + 1) % 3]
        if abs(p[2]) < 1e-4 and abs(q[2]) < 1e-4: continue
        a, b = N[t, i], N[t, (i + 1) % 3]; Q = np.array([p + a * top, q + b * top, q + b * off, p + a * off]); n = np.cross(Q[1] - Q[0], Q[2] - Q[0])
        if n @ (T[t].mean(0) - p) < 0: Q = Q[::-1]; n = -n
        n = unit(n); Q = Q - n * behind; W += [(Q[[0, 1, 2]], np.tile(n, (3, 1))), (Q[[0, 2, 3]], np.tile(n, (3, 1)))]
    if W: put(M, wall or k, np.array([w[0] for w in W]), np.array([w[1] for w in W]))

def chamber(M, s, top, bot, deep, ribs, k='Chrome', rib=.0045, hollow=.010, rows=3):
    """Reflector bowl between two lines on the lens: hollow, with upright flutes. Flat facets, so it sparkles."""
    n = 2 * ribs + 1; A_, B_ = resample(top, n), resample(bot, n); G = []
    for t in lin(0, 1, rows): c, nn = s.foot(A_ + (B_ - A_) * t); G.append(c - nn * (deep + hollow * 4 * t * (1 - t) + rib * (np.arange(n) % 2))[:, None])
    T = []
    for i in range(rows):
        for j in range(n - 1): a, b, c, d = G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]; T += [(a, b, c), (a, c, d)]
    T = np.array(T); nn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); out = s.foot(T.mean(1))[1]; fl = (nn * out).sum(1) < 0; T[fl] = T[fl][:, ::-1]; nn[fl] *= -1; put(M, k, T, np.repeat(unit(nn)[:, None], 3, 1))

def headlamp(M, s, low):
    """Dark housing 6 cm deep under a flush clear lens: two projectors in tubes, inner and outer fluted reflector, light guide."""
    layer(M, low, ['lamp'], -.062, 'PaintDark', top=-.006)
    lt = O['lamp'][:8]; band(s, 'Chrome', smooth_line(lt, .02, 60), line('lampChrome', .02, 60), .0025, .003, 3)
    rope(s, 'DRL', line('drl'), .0036, -.007, flat=.8); rope(s, 'Chrome', line('drl2', .012, 60), [.0030, .0046, .0050, .0046, .0032], -.011, flat=.9)
    chamber(M, s, O['refA1'], O['refA2'], .017, 7, rib=.0032); chamber(M, s, O['refB1'], O['refB2'], .017, 6, rib=.0036)
    band(s, 'PaintDark', O['lamInner1'], O['lamInner1'] + [-.0, .012, .012], -.012, .002, 2)
    d = unit(np.array([1, .02, .30])); w = unit(np.cross([0, 1, 0], d)); r = .0245; m = s.foot((O['proj1'] + O['proj2']) / 2)[0][0]; m = m - d * .024      # both lenses in one plane across the driving direction
    for i in (-1, 1):
        c = m + w * i * r * 1.17 - d * (.006 if i * w[2] > 0 else 0)
        for k, prof in (('PaintDark', [(r * 1.09, -.034), (r * 1.09, .002), (r * 1.03, .0045)]), ('Chrome', [(r * 1.03, .0045), (r * .97, .0055), (r * .90, .001)]), ('PaintDark', [(r * .90, .001), (r * .84, -.006)]), ('Metal', [(r * .84, -.006), (r * .72, .0045), (r * .42, .0125), (0, .015)])): both(dial(k, c, d, prof, 20))

def front(M, s, low):
    headlamp(M, s, low)
    # chrome bar, second blade, emblem
    bt = line('bar', .015); bl = line('barLow', .015, 60); band(s, 'Chrome', join(O['lamp'][6], bt[1:]), join(O['lamp'][7], bl[1:]), .007, .006, 5, 30, lip=.02)
    band(s, 'Chrome', line('strip2t', .015, 60), line('strip2b', .015, 60), .004, .004, 4, 26, lip=.03)
    c, _ = s.foot(np.array([[2.2, .632 * A.K[1], 0]])); c = c[0] + [-.004, 0, 0]; d = (1, .16, 0); r = .078
    for k, prof in (('Chrome', [(r, -.05), (r, .012), (r * .985, .018), (r * .93, .021), (r * .86, .019), (r * .85, .012)]), ('PaintDark', [(r * .85, .013), (r * .7, .017), (r * .4, .0205), (0, .022)])): dial(k, c, d, prof, 32, .70)(1)
    # upper grille: two fins; lower grille: four long fins that split at the corners
    gu, bl = resample(line('grUp', .02), 14), resample(line('strip2b', .02, 60), 14)
    for t in (.40, .72): fin(s, bl + (gu - bl) * t, .007, -.016, .030)
    lw = O['lowOpen']; tp = lw[[3, 2, 1, 0]]; tp = join(O['corner'][4], O['corner'][2] + [0, -.002, 0], O['corner'][1], lw[2], lw[1], lw[0])
    for n in ('slat1', 'slat2', 'slat3'): fin(s, line(n, .03, 60), .013, -.010, .040)
    fin(s, resample(tp, 16) - [0, .006, 0], .010, -.012, .040)
    band(s, 'Chrome', line('chrA', .02, 60), line('chrB', .02, 60), .0035, .004, 4, 34, lip=.012)
    rope(s, 'Chrome', line('chrC', .02, 60), [.004, .006, .006, .005, .004], 0, 26, .8); rope(s, 'Chrome', line('chromeLow', .03), .0055, .001, 24, .8)
    layer(M, low, ['intake', 'corner', 'grille'], -.075, 'Trim', top=-.012, behind=.007)
    c, nn = s.foot(O['fogC']); d = unit(np.array([1, 0, .72])); c = c[0] - d * .0205
    for k, prof in (('PaintDark', [(.055, -.03), (.054, .012), (.050, .016), (.043, .006)]), ('Chrome', [(.043, .006), (.040, .010), (.037, .002)]), ('Metal', [(.037, .002), (.030, .006), (.012, .009), (0, .0095)])): both(dial(k, c, d, prof, 20))
    y = .5 * (O['plateF'][:, 1].min() + O['plateF'][:, 1].max()); f = s.foot(np.array([[2.25, y, 0]]))[0][0]; x = min(f[0] + .012, 2.249)
    rounded('Trim', (x - .012, y, 0), (.024, .124, .534), .006, 2); rounded('Plate', (x, y, 0), (.012, .110, .520), .004, 2)
    for n in ('senI', 'senM', 'senO', 'rsI', 'rsO'):
        c, nn = s.foot(O[n]); both(dial('PaintDark', c[0], nn[0], [(.0125, .0004), (.0112, .0006)], 10)); both(dial('Paint', c[0], nn[0], [(.0112, .0006), (.009, .0014), (0, .0018)], 10))

def fin(s, p, h, off, deep, k='PaintDark'):
    """Horizontal blade that follows the nose; rounded front edge."""
    c, n = s.foot(resample(p, max(8, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / .05)))); n = unit(n * [1, 0, 1]); up = np.array([0, 1., 0])
    R = np.array([c + n * (off - deep) + up * h * .35, c + n * (off - .006) + up * h * .5, c + n * off + up * h * .2, c + n * off - up * h * .25, c + n * (off - .006) - up * h * .5, c + n * (off - deep) - up * h * .5])
    both(lambda q: sheet(k, mir(R, q), lambda e: np.stack([np.stack([mir(up * v, q) + mir(n[:-1], q).mean(0) * w for _ in range(len(c) - 1)]) for v, w in ((1, .3), (.6, .8), (0, 1), (-.6, .8), (-1, .3))])))

def rear(M, s, low):
    layer(M, low, ['clear'], -.020, 'Metal')
    for n, w in (('glow1', .0075), ('glow2', .0085), ('glow3', .0085), ('glow3b', .005)): rope(s, 'TailGlow', line(n, .012, 60), w, .0022, cols=11, flat=.28)
    c, _ = s.foot(np.array([[-1.96, .999 * A.K[1], 0]])); r = .052; d = (-1, .10, 0)
    for k, prof in (('Chrome', [(r, -.02), (r, .004), (r * .97, .007), (r * .9, .008), (r * .84, .005)]), ('PaintDark', [(r * .84, .005), (r * .6, .008), (0, .010)])): dial(k, c[0], d, prof, 32, .68)(1)
    G = []; ctr = A.GRIP['ctr']                      # shallow bowl, deepest just under its upper edge
    for v, dp in ((1.03, -.003), (1, 0), (.93, .0065), (.80, .0135), (.58, .0195), (.30, .0220), (0, .0225)): c, n = s.along(ctr + (A.GRIP['edge'] - ctr) * v + [0, .010 * (1 - v), 0], 0); q = c - n * abs(dp); q[[0, -1], 2] = 0; G.append(q)
    both(lambda q: sheet('Paint', mir(np.array(G[1:]), q), (-1, 0, 0))); both(lambda q: sheet('Paint', mir(np.array(G[:2]), q), (-1, 0, 0))); c, n = s.along(ctr + np.array([(0, .026, z) for z in (0, .02, .034, .040)]), 0); rope(s, 'Trim', c, [.0055, .0055, .0050, .0012], -.017, 9, .8)
    for z in (.545, .505, .465): c = s.foot(np.array([[-1.90, .925 * A.K[1], z]])); both(dial('Chrome', c[0][0] - c[1][0] * .016, (-1, .1, .25), [(.017, 0), (.015, .006), (.006, .001), (0, .001)], 14))
    q = O['rplate']; y = .5 * (q[:, 1].min() + q[:, 1].max()); f = s.foot(np.array([[-2.05, y + .05, 0], [-2.05, y - .05, 0]]))[0]; x = min(f[0][0], f[1][0]) + .012
    rounded('Trim', (x + .010, y, 0), (.020, .118, .530), .005, 2); rounded('Plate', (x, y, 0), (.012, .110, .520), .004, 2)
    rope(s, 'Chrome', line('difChrome', .03), .0075, -.001, 24, .8)
    # roof spoiler with a blunt lip; lower edge returns to the glass
    tip = warp([(-1.660, 1.367, 0), (-1.656, 1.367, .15), (-1.641, 1.364, .28), (-1.613, 1.358, .39), (-1.572, 1.344, .47), (-1.520, 1.306, .538)]); tip = smooth_line(tip, .035, 80); n = len(tip); t = np.linspace(0, 1, n)[:, None]
    lowt = tip + np.c_[np.full(n, .009), -.036 * (1 - .75 * t[:, 0] ** 3), np.zeros(n)]; g = resample(line('rgTop_', .03), n); g, gn = s.foot(g); g = g - gn * .003
    seam = resample(warp([(-1.445, 1.40, 0), (-1.440, 1.40, .15), (-1.432, 1.40, .28), (-1.425, 1.39, .39), (-1.432, 1.372, .465), (-1.468, 1.330, .520)]), n); a, an = s.foot(seam); mid, mn = s.foot(a + (tip - a) * .5)
    rows = np.array([a - an * .002, a + an * .003, (mid + mn * .006) * .5 + (a + tip) * .25 + [0, .002, 0], tip + [.022, .0028, 0], tip + [.004, -.001, 0], tip + [0, -.008, 0], lowt + [-.004, .005, 0], lowt, g + (lowt - g) * .5 + [0, .004, 0], g])
    e0, e1 = seam[-1] + [.004, .004, .012], O['rgSide'][-1] + [.004, -.012, .010]; m = rows[:, int(n * .7)]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]; u = (u / u[-1])[:, None]      # the section closes along one clean line on the pillar
    c, cn = s.foot(e0 + (e1 - e0) * u); w = np.clip((t - .62) / .38, 0, 1); w = w * w * (3 - 2 * w); lift = np.full(len(rows), .0028)[:, None]; lift[[0, -1]] = -.003; rows = rows * (1 - w[None]) + (c + cn * lift)[:, None] * w[None]
    for i in range(1, 8): q, qn = s.foot(rows[i]); d = ((rows[i] - q) * qn).sum(1, keepdims=True); rows[i] = rows[i] + qn * np.maximum(0, .0028 - d)
    rim = np.array([rows[1:9, -1], c[1:9] - cn[1:9] * .004]); both(lambda q: sheet('PaintDark', mir(rim, q), (0, 0, q)))          # shut line against the pillar
    both(lambda q: sheet('Paint', mir(rows[:8], q), lambda e: unit(e - mir([-1.45, 1.30, 0], 1) * [1, 1, 0] - e * [0, 0, 1]) + [0, .3, 0])); both(lambda q: sheet('PaintDark', mir(rows[7:], q), (-.3, -1, 0)))
    rounded('TailLight', (lowt[0][0] - .010, lowt[0][1] + .016, 0), (.012, .011, .26), .004, 1)
    # shark fin
    c, _ = s.foot(np.array([[-1.36, 1.45, 0]])); b = c[0]; rows = []
    for v in lin(0, 1, 6): w = .019 * (1 - v) ** .75 + .0015; rows.append([(b[0] + mix(.062, -.044, v ** .75) - .0 + 0 * u, 0, 0) for u in (0,)] and [(b[0] + x, s.foot(np.array([[b[0] + x, 1.45, 0]]))[0][0][1] - .003 + .044 * v, z * w) for x, z in ((mix(.066, -.040, v ** .8), 0), (mix(.045, -.041, v ** .8), .75), (mix(.0, -.044, v ** .8), 1), (-.050 - .004 * v, .85), (-.052 - .004 * v, 0), (-.050 - .004 * v, -.85), (mix(.0, -.044, v ** .8), -1), (mix(.045, -.041, v ** .8), -.75), (mix(.066, -.040, v ** .8), 0))])
    sheet('Paint', rows, lambda q: unit((q - [b[0], b[1], 0]) * [.3, .3, 6]))
    # rear wiper
    w, wn = s.foot(line('rwip', .03) * [1, 1, 1]); cab.m.tube('Trim', [tuple(mir(p + q * .016, -1)) for p, q in zip(w, wn)], [.014] + [.010] * (len(w) - 2) + [.005], 8); c, nn = s.foot(np.array([[-1.80, w[0][1], 0]])); dial('Trim', c[0], nn[0], [(.026, -.004), (.026, .018), (.018, .028), (0, .031)], 18)(1)

cos_ = lambda t: np.cos(t * pi / 2)

def flank(M, s):
    q = join(line('belt', .06)[::-1], line('quarter', .03)[1:]); c, nn = s.foot(q); up = np.array([0, 1., 0]); t = unit(np.gradient(c, axis=0)); b = unit(np.cross(t, nn)); b *= np.sign((b[:1] @ up))[:, None]
    n = len(c); w = .0085 * np.clip(np.linspace(0, 12, n), .25, 1) * np.clip(np.linspace(8, 0, n), .3, 1); w = w[:, None]; rows = np.array([c - nn * .004 - b * .001] + [c + b * (w * (1 - cos(a))) + nn * (.001 + .0035 * sin(a)) for a in lin(.25, pi - .25, 4)] + [c + b * (2 * w + .001) - nn * .006]); both(lambda e: sheet('Chrome', mir(rows, e), unit(mir(nn, e).mean(0))))
    for h in ('handleR', 'handleF'):
        o = line(h, .012, 170); ring, rn = s.along(o, 2); ctr = (ring.min(0) + ring.max(0)) / 2; R = []
        for v, dp in ((1.03, -.004), (1, 0), (.90, .0088), (.70, .0170), (.35, .0215), (.02, .022)): p, pn = s.along(ctr + (o - ctr) * v, 2); R.append(np.r_[p - pn * abs(dp), (p - pn * abs(dp))[:1]])
        both(lambda e: sheet('Paint', mir(np.array(R[1:]), e), (0, 0, e))); both(lambda e: sheet('Paint', mir(np.array(R[:2]), e), (0, 0, e)))
        x0, x1 = ring[:, 0].min() - .030, ring[:, 0].max() - .004; split = x0 + .046; y0 = ctr[1] + .004                                      # bar 33 mm high with full round ends, 12 mm clear of the bowl
        for xa, xb, ea, eb in ((x0, split - .0011, 1, 0), (split + .0011, x1, 0, 1)):
            L = .0165; a_ = np.radians([0, 32, 56, 74, 90]); cap = L * np.sin(a_); body = np.array(lin(0, 1, 2 if ea else 7))                    # straight bar, then a true half-round end
            xs = np.r_[(xa + L - cap)[::-1], xa + L + (xb - xa - L) * body[1:]] if ea else np.r_[xa + (xb - L - xa) * body[:-1], xb - L + cap]; en = np.maximum(np.cos(a_), .004) ** .85; en = np.r_[en[::-1], np.ones(len(body) - 1)] if ea else np.r_[np.ones(len(body) - 1), en]
            p, pn = s.along(np.c_[xs, y0 - .030 * (xs - x0), np.full(len(xs), ctr[2])], 2); out = .013 + .019 * np.clip(1 - np.clip(np.maximum(x0 + .040 - xs, xs - x1 + .040) / .040, 0, 1) ** 2.2, 0, 1) ** .5; foot = np.clip(np.maximum(x0 + .050 - xs, xs - x1 + .034) / .016, 0, 1); inn = out - .017 - foot * (out - .013)
            G = []
            for a in lin(0, tau, 12): u, v = cos(a), sin(a); u, v = np.sign(u) * abs(u) ** .72, np.sign(v) * abs(v) ** .72; mid, half = (out + inn) / 2, (out - inn) / 2 * (.03 + .97 * en); G.append(p + pn * (mid + half * u)[:, None] + np.array([0, 1, 0]) * (.0165 * en * v)[:, None])
            mc = p + pn * ((out + inn) / 2)[:, None]; G = np.array(G); both(lambda e: sheet('Paint', mir(G, e), lambda k: unit(k - mir(mc[:-1], e)[None])))
            i = -1 if ea else 0; both(lambda e: sheet('PaintDark', mir(np.array([G[:, i], np.broadcast_to(mc[i], G[:, i].shape)]), e), (1 if ea else -1, 0, 0)))
    # door mirrors: a tapering shell with a flat glass, dark lower half and foot
    def shell(v, u):   # v 0 inner .. 1 outer end, u 0 rear top edge .. .5 front .. 1 rear bottom edge
        z = .792 + .190 * v; top = 1.078 - .026 * v ** 2; bot = .975 + .012 * v ** 1.5; hy, cy = (top - bot) / 2, (top + bot) / 2; L = .150 - .035 * v ** 2; back = .612 + .010 * v; a = u * pi; c, q = np.cos(a), np.sin(a)
        end = np.sqrt(np.clip(1 - np.clip((v - .80) / .21, 0, 1) ** 2.6, .02, 1)); return np.stack([back + L * q ** .62 * (.55 + .45 * end) * (1 - .16 * c), cy + hy * np.sign(c) * abs(c) ** .55 * (.35 + .65 * end) - .004 * q, np.full_like(a, z)], -1)
    us = np.linspace(0, 1, 13); G = np.array([shell(v, us) for v in (0, .03, .3, .6, .80, .89, .95, .985, 1.)]); c0 = G.mean(1, keepdims=True); shr = np.array([.80, 1, 1, 1, 1, 1, 1, .92, .6])[:, None, None]; G = c0 + (G - c0) * shr; cc = c0[:-1]
    both(lambda e: (sheet('Paint', mir(G[:, :10], e), lambda k: unit(k - mir(cc, e))), sheet('PaintDark', mir(G[:, 9:], e), lambda k: unit(k - mir(cc, e)))))
    both(lambda e: (sheet('PaintDark', mir(np.array([G[0], np.broadcast_to(c0[0], G[0].shape)]), e), (0, 0, -e)), sheet('Paint', mir(np.array([G[-1], np.broadcast_to(c0[-1], G[0].shape)]), e), (0, 0, e))))
    back = np.stack([G[:, 0], G[:, -1]], 1); inn = np.stack([back[:, 0] * .92 + back[:, 1] * .08, back[:, 0] * .08 + back[:, 1] * .92], 1) + [.004, 0, 0]
    both(lambda e: (sheet('PaintDark', mir(np.stack([back[:, 0], inn[:, 0]], 1), e), (-1, 0, 0)), sheet('PaintDark', mir(np.stack([inn[:, 1], back[:, 1]], 1), e), (-1, 0, 0)), sheet('Metal', mir(inn, e), (-1, 0, 0))))
    for e in (1, -1): cab.m.tube('LightClear', [tuple(mir((.750 - .012 * t - .065 * t ** 5, 1.012, .885 + .092 * t), e)) for t in lin(0, 1, 5)], [.003, .007, .010, .011, .010, .005], 6)
    f, fn = s.foot(np.array([[.760, .962, .775]])); q = f[0]; R = []                        # short solid arm between door and housing
    for t, ax, ay in ((-.25, .050, .017), (0, .048, .0165), (.4, .042, .0155), (.8, .040, .0165), (1.15, .040, .018)):
        c = q + (np.array([.690, .990, .845]) - q) * t; R.append([c + [ax * np.sign(cos(a)) * abs(cos(a)) ** .8, ay * np.sign(sin(a)) * abs(sin(a)) ** .8, 0] for a in lin(0, tau, 16)])
    R = np.array(R); cc = R[:-1, :-1].mean(1, keepdims=True); both(lambda e: sheet('PaintDark', mir(R, e), lambda k: unit((k - mir(cc, e)) * [1, 1, 0])))
    # wipers lying on the lower edge of the screen
    for a, b, d in (((.55, .038), (-.10, .085), 1), ((-.05, .038), (-.52, .075), 1)):
        z = np.linspace(a[0], b[0], 12); w = np.linspace(a[1], b[1], 12); xb = np.interp(abs(z), [0, .15, .35, .52, .60], [1.222, 1.217, 1.202, 1.177, 1.155]); p, nn = s.foot(np.c_[xb - w, 1.0 + w * .45, abs(z)]); p = p * [1, 1, 1]; p[:, 2] *= np.sign(z + 1e-9); nn = nn * np.c_[np.ones(12), np.ones(12), np.sign(z + 1e-9)]
        cab.m.tube('Trim', [tuple(k) for k in p + nn * .010], .0065, 6); cab.m.tube('Trim', [tuple(p[1] + nn[1] * .004 + np.array([.03, -.01, 0])), tuple(p[4] + nn[4] * .020), tuple(p[7] + nn[7] * .017)], [.012, .008, .006], 6)

def wells(M, s):
    for fr, nm in ((1, 'archF'), (0, 'archR')):
        a = line(nm, .035); bot = lambda q: s.X0[(abs(s.X0[:, 0] - q[0]) < .05) & (s.X0[:, 2] > .65), 1].min() + .001; a = join([a[0][0], bot(a[0]), a[0][2]], a, [a[-1][0], bot(a[-1]), a[-1][2]]); c, nn = s.foot(a); z0 = c[:, 2] - .016; cn = np.array([1.3 if fr else -1.3, .316]); a = a.copy(); a[:, :2] += (a[:, :2] - cn) / np.linalg.norm(a[:, :2] - cn, axis=1, keepdims=True) * .009; rim = np.c_[a[:, 0], a[:, 1], z0]; inn = np.c_[a[:, 0], a[:, 1], np.full(len(a), .50)]
        ctr = np.array([1.3 if fr else -1.3, .316, .7]); both(lambda e: sheet('Trim', mir(np.array([rim, inn]), e), lambda k: unit(mir(ctr, e) - k)))
        both(lambda e: sheet('Trim', mir(np.array([inn, np.c_[a[:, 0], np.interp(a[:, 0], [-1.72, -1.45, 1.60, 1.70], [.275, .185, .185, .190]), np.full(len(a), .50)]]), e), (0, 0, e)))
    # floor: the outline of the lower edge, closed, minus the wells
    f = s.F0; e = np.sort(np.stack([f, np.roll(f, -1, 1)], 2).reshape(-1, 2), 1); e, c = np.unique(e, axis=0, return_counts=True); e = e[c == 1]; m = s.X0[e].mean(1); e = e[(m[:, 2] > 1e-3) & (m[:, 1] < .5)]; p = s.X0[np.unique(e)]; p = p[np.argsort(-np.where(p[:, 2] > .70, p[:, 0], np.sign(p[:, 0]) * (3 - p[:, 2])))][::2]
    pts = join([p[0][0], p[0][1], 0], p, [p[-1][0], p[-1][1], 0]); R = Polygon(pts[:, [0, 2]]).buffer(0)
    for fr in (1, -1): R = R.difference(box(fr * 1.3 - .374, .50, fr * 1.3 + .374, 1.2))
    from scipy.spatial import cKDTree
    kd = cKDTree(pts[:, [0, 2]])
    for g in getattr(R, 'geoms', [R]):
        q = np.array(g.exterior.coords)[:-1]; d, i = kd.query(q); y = np.where(d < .05, pts[i, 1] + .004, np.interp(q[:, 0], [-2.0, -1.72, -1.60, 1.70, 2.1], [.33, .29, .20, .195, .215])); V = np.c_[q[:, 0], y, q[:, 1]]
        for f in ec.triangulate_float64(q, np.array([len(q)], np.uint32)).reshape(-1, 3):
            for e in (1, -1):
                t = mir(V[f], e); n = np.cross(t[1] - t[0], t[2] - t[0]); t = t[::-1] if n[1] > 0 else t; cab.m.tris['Trim'].append(tuple(map(tuple, t)))
    for e in (1, -1):
        for f in (1, -1):
            hub = HUBS[('F' if f > 0 else 'R') + ('R' if e > 0 else 'L')]; lathe('Disc', [(0, -.041), (.142, -.041), (.142, -.021), (.137, -.016), (.065, -.016), (.062, .022), (0, .022)], 20, hub, e); rounded('Disc', (hub[0] - f * .128, .348, hub[2]), (.069, .133, .082), .018, 2)
            cab.m.beam('Disc', (f * 1.3 - .13, .211, e * .47), (f * 1.3, .282, e * .737), .052, .033); cab.m.beam('Disc', (f * 1.3 + .13, .211, e * .47), (f * 1.3, .282, e * .737), .052, .033); cab.m.tube('Disc', [(f * 1.3, .316, e * .49), (f * 1.3, .316, e * .75)], .039, 7)
    cab.m.tube('Disc', [(1.22, .180, -.085), (.475, .170, -.085), (-.692, .170, -.081), (-1.01, .185, -.26), (-1.34, .215, -.30)], .026, 7); rounded('Trim', (-1.64, .300, -.30), (.30, .10, .40), .04, 2); cab.m.tube('Disc', [(-1.72, .285, -.40), (-1.86, .275, -.42), (-1.93, .235, -.42)], .024, 10); dial('PaintDark', (-1.931, .234, -.42), (-1, -.55, 0), [(.021, .0005), (0, .0005)], 10)(1)

def cabin(M, s):
    """Inner faces: roof lining, pillars, door cards, shelf, dash top; everything seen through the glass or from the seats."""
    n = {k: s.id(k) for k in SPEC}; P_, N_, key, L = s.weld(); T, N = P_[key], N_[key]; cen = T.mean(1); up = cen[:, 1]
    from auris_skin import displace
    glass = np.isin(L, [n['pane'], n['screen'], n['rearpane']]); belt = np.interp(cen[:, 0], *zip(*sorted((p[0], p[1]) for p in line('belt', .05)))); cx = cen[:, 0]
    k = ~glass & (up > np.where(cx > 1.0, .945, belt - .035)) & (cx < 1.17) & (cx > -1.86) & ~np.isin(L, [n['red'], n['clear'], n['open'], n['cowl']]) & ((cx > -1.72) | (up > 1.07)); dark = np.isin(L, [n['surround'], n['gap']])
    for sel, mat in ((k & dark, 'Trim'), (k & ~dark, 'InteriorLight')):
        put(M, mat, (T[sel] - N[sel] * .024)[:, ::-1], -N[sel][:, ::-1])
    # reveals between the panes and the lining
    ed = {}
    for t in np.flatnonzero(glass | k):
        for i in range(3): ed.setdefault(tuple(sorted((key[t, i], key[t, i - 2]))), []).append((t, i))
    W = []
    for l in ed.values():
        if len(l) == 1 and (not glass[l[0][0]] or abs(T[l[0]][2]) < 1e-4): continue          # an edge with a vertex on one side only has no partner: close it from the glass side
        if len(l) > 2 or (len(l) == 2 and glass[l[0][0]] == glass[l[1][0]]): continue
        t, i = l[0] if glass[l[0][0]] else l[1]; p, q = T[t, i], T[t, (i + 1) % 3]; a, b = N[t, i], N[t, (i + 1) % 3]; Q = np.array([p - a * .0035, q - b * .0035, q - b * .024, p - a * .024]); nn = np.cross(Q[1] - Q[0], Q[2] - Q[0])
        if nn @ (T[t].mean(0) - p) < 0: Q = Q[::-1]; nn = -nn
        nn = np.tile(unit(nn), (3, 1)); W += [(Q[[0, 1, 2]], nn), (Q[[0, 2, 3]], nn)]
    put(M, 'Trim', np.array([w[0] for w in W]), np.array([w[1] for w in W]))
    f = s.N0[:, 2] > .25; zs = LinearNDInterpolator(s.X0[f][:, :2], s.X0[f][:, 2]); xs = np.array([1.10, 1.0, .9, .75, .55, .3, .05, -.2, -.45, -.7, -.95, -1.15, -1.35, -1.5, -1.62])
    by = np.interp(xs, *zip(*sorted([(p[0], p[1]) for p in line('belt', .05)] + [(1.15, .955), (-1.4, 1.075), (-1.7, 1.085)])))
    G = np.array([[(x, y, float(zs(x, np.clip(y, .3, 1.07))) - d) for x, b in zip(xs, by) for y in (b + dy if dy is not None else yy,)] for dy, yy, d in ((.004, 0, .024), (-.012, 0, .040), (-.03, 0, .062), (None, .80, .085), (None, .55, .095), (None, .32, .090), (None, .235, .13))]); G = np.nan_to_num(G, nan=.70)
    both(lambda e: sheet('Interior', mir(G, e), (0, 0, -e)))
    q = np.linspace(-1, 1, 9); fl = np.array([[(x, .24, .70 * z) for z in q] for x in (1.05, .3, -.5, -1.2)]); sheet('Trim', fl, (0, 1, 0))
    cz = np.linspace(-.70, .70, 15); xc = np.interp(abs(cz), [0, .25, .45, .60, .70], [1.20, 1.19, 1.17, 1.14, 1.11]); yc = np.interp(abs(cz), [0, .5, .70], [.972, .982, .975])
    sheet('Interior', [np.c_[xc, yc, cz], np.c_[xc - .16, yc - .012, cz], np.c_[np.full(15, .80), np.full(15, .930), cz], np.c_[np.full(15, .62), np.full(15, .918), cz], np.c_[np.full(15, .535), np.full(15, .885), cz], np.c_[np.full(15, .515), np.full(15, .80), cz], np.c_[np.full(15, .56), np.full(15, .60), cz], np.c_[np.full(15, .72), np.full(15, .45), cz], np.c_[np.full(15, .80), np.full(15, .24), cz]], lambda k: np.array([[(0, 1, 0)] * 14] * 4 + [[(-1, .3, 0)] * 14] + [[(-1, 0, 0)] * 14] * 3))
    xr = np.interp(abs(cz), [0, .3, .5, .70], [-1.835, -1.79, -1.72, -1.60]); sheet('Trim', [np.c_[np.full(15, -1.02), np.full(15, .985), cz], np.c_[np.full(15, -1.10), np.full(15, 1.035), cz], np.c_[xr, np.full(15, 1.068), cz * .93]], (0, 1, 0)); sheet('Trim', [np.c_[np.full(15, -1.02), np.full(15, .985), cz], np.c_[np.full(15, -1.02), np.full(15, .24), cz]], (1, 0, 0))
    for e in (-1, 1):
        for x in (0, -.79):
            z = .367 * e; rounded('Interior', (x + .063, .411, z), (.494, .171, .514), .065); rounded('Interior', (x - .214, .735, z), (.151, .605, .501), .066, lean=-.21); rounded('Interior', (x - .284, 1.111, z), (.153, .203, .259), .06)
    rounded('Trim', (.002, .394, 0), (1.183, .311, .226), .043); x, y, z = META['steering']['pos']; u = np.array([.396, .918, 0]); ax = np.array([-.918, .396, 0]); ring = np.array([[(x, y, z) + (u * cos(a) + np.array([0, 0, sin(a)])) * (.167 + .0165 * cos(b)) + ax * .018 * sin(b) for a in lin(0, tau, 32)] for b in lin(0, tau, 8)]); core = np.array([(x, y, z) + (u * cos(a) + np.array([0, 0, sin(a)])) * .167 for a in lin(0, tau, 32)])[:-1]; sheet('Trim', ring, lambda q: unit(q - core[None])); rounded('Trim', (x, y, z), (.077, .134, .174), .036, 3, .42)
    cab.cabin_details()

COARSE = ('pane', 'screen', 'rearpane', 'frit', 'roof', 'red', 'surround', 'rearframe', 'cowl', 'skirt', 'diffuser', 'grille', 'corner', 'intake', 'insert', 'reflector', 'platebay', 'gap')
def skins():
    """Cut and thinned skin, and a coarser copy for the inside faces."""
    s = A.skin(); exact = s.weld(); s.simplify(ang=.64, coarse=COARSE, tight=lambda p: (p[:, 0] < -1.75) & (abs(p[:, 2]) < .62) & (p[:, 1] > .62) & (p[:, 1] < .97)); s.refit(exact); low = s.copy(); low.simplify(.0025, 7, edge=.0005, longest=.6); print('normals off the exact surface, rms deg: %.3f -> %.3f' % s.fit); return s, low

def body():
    A.prepare(); O['rgTop_'] = warp([(-1.632, 1.312, 0), (-1.622, 1.311, .15), (-1.602, 1.305, .28), (-1.577, 1.299, .39), (-1.545, 1.290, .47), (-1.512, 1.284, .535)])
    M = model('Auris', MATS); s, low = skins()
    for k, (T, N) in s.build(SPEC).items(): put(M, k, T, N)
    front(M, s, low); rear(M, s, low); flank(M, s); wells(M, s); cabin(M, low); return M, s

def patch(M, k, G, out):
    """Smooth sheet with normals taken from the grid itself, so long narrow quads show no facets."""
    G = np.asarray(G, float); n = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))); fl = (n * np.asarray(out, float)).sum() < 0; n = -n if fl else n; T, N = [], []
    for i in range(len(G) - 1):
        for j in range(G.shape[1] - 1):
            for q in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))): q = q[::-1] if fl else q; T.append([G[i + a, j + b] for a, b in q]); N.append([n[i + a, j + b] for a, b in q])
    put(M, k, np.array(T), np.array(N), mirror=False)

def wheel():
    M = model('AurisWheel', [('Tire', 'SmoothPlastic', (28, 29, 31), 0, 0), ('Rim', 'Metal', (205, 208, 212), .22, 0), ('Hub', 'Metal', (44, 46, 50), .05, 0)]); M.smooth.update(Tire=50, Rim=40, Hub=35)
    o = .008; T = [(.2175, -.074), (.232, -.089), (.258, -.0995), (.284, -.098), (.304, -.0865), (.3135, -.075), (.3158, -.062)]
    for z in (-.024, .024): T += [(.3160, z - .005), (.3095, z - .003), (.3095, z + .003), (.3160, z + .005)]
    T += [(.3158, .062), (.3135, .075), (.304, .0865), (.290, .0962), (.270, .1000), (.250, .0985), (.230, .0875), (.2175, .074)]; lathe('Tire', [(r, z - o) for r, z in T], 60)
    lathe('Rim', [(.2070, .050), (.2212, .0660), (.2230, .0725), (.2222, .0795), (.2190, .0822), (.2150, .0812), (.2110, .0760), (.2070, .062), (.2035, .040)], 64); lathe('Hub', [(.2035, .040), (.200, -.030)], 40); lathe('Hub', [(0, .028), (.2035, .028)], 28)
    lathe('Rim', [(.062, .020), (.0645, .038), (.0625, .0515), (.056, .0572), (.038, .0585)], 36); lathe('Hub', [(.038, .0585), (.0355, .0575), (.035, .0635)], 28); lathe('Rim', [(.035, .0635), (.0325, .068), (.0275, .0700), (.014, .0715), (0, .072)], 28)
    ease = lambda t: t * t * (3 - 2 * t)
    for i in range(5):
        lug = i * tau / 5 + .30; c = (.0510 * cos(lug), .0510 * sin(lug), 0); lathe('Hub', [(.0135, .0590), (.0125, .0600), (.0112, .050), (0, .050)], 12, c); lathe('Rim', [(.0078, .050), (.0078, .0585), (.006, .0600), (0, .0602)], 6, c)
        root = lug + tau / 10          # a pair leaves the hub as one arm between two wheel nuts, then opens into a V; both blades sweep the same way
        inner = []
        for e, sweep in ((1, -.330), (-1, -.725)):
            p0, p1 = [np.array([cos(root + g), sin(root + g)]) * r for g, r in ((e * .200, .046), (sweep, .2125))]; dr = unit(p1 - p0); tn = np.array([-dr[1], dr[0]]); top = []; sides = [[], []]; web = []
            for t in (0, .14, .30, .46, .62, .78, .90, 1.0):
                p = p0 + (p1 - p0) * t + tn * (.009 if e < 0 else .005) * 4 * t * (1 - t); w = .0100 + .0135 * t ** 1.2; z = .0535 + .0225 * ease(min(1, t * 1.12)) - .0030 * max(0, t - .85) / .15; dn = .032 - .013 * t; at = lambda u, d: (*(p + tn * u * w), z + d)
                top.append([at(u, .0020 - .0085 * (u + .22 * e) ** 2 * (.7 if u * e < 0 else 1)) for u in (-1, -.55, 0, .55, 1)])
                for j, u in enumerate((-1, 1)): sides[j].append([top[-1][0 if u < 0 else -1], at(u * 1.12, -dn)])
                web.append(at(-e, -.0075))
            patch(M, 'Rim', top, (0, 0, 1)); inner.append(web)
            for j, u in enumerate((-1, 1)): patch(M, 'Rim', sides[j], (*(tn * u), 0))
        W = np.stack(inner, 1); W = np.concatenate([W[:3], W[2:3] * .5 + W[3:4] * .5]); patch(M, 'Rim', W, (0, 0, 1)); o_ = unit(W[-1].mean(0) * [1, 1, 0]); patch(M, 'Rim', [W[-1], W[-1] - [0, 0, .022]], o_)       # the arm stays closed until the V opens
    return M

def main():
    write(wheel()); M, s = body(); hl = [O['proj2'][0] + [.02, 0, 0], O['proj2'][0] * [1, 1, -1] + [.02, 0, 0]]; tl = O['glow3'].mean(0)
    write(M, **META, headlights=[np.round(p, 4).tolist() for p in hl[::-1]], taillights=[np.round(tl * [1, 1, e], 4).tolist() for e in (-1, 1)])
