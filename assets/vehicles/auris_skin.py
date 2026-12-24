"""A smooth surface as labelled triangles that can be cut along outlines: seams, windows, lamps and openings.

Every triangle carries exact surface normals. A label has a material and a depth; where two labels with different depth
meet, a wall closes the step, so a panel gap is a real 4 mm slot and glass sits a few millimetres inside its frame."""
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString
from shapely import STRtree
import mapbox_earcut as ec
from scipy.spatial import cKDTree
from auris_subd import step, limit, edges_of
from scipy.sparse import csr_matrix, identity, diags
from scipy.sparse.linalg import splu


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-15)


def frame(d):
    """Projection along d (pointing out of the car): two axes, right handed with d."""
    d = unit(np.array(d, float)); a = unit(np.cross([0, 1, 0], d)) if abs(d[1]) < .9 else np.array([1., 0, 0]); a = unit(a - d * (a @ d)); return np.stack([a, np.cross(d, a), d])


VIEWS = dict(side=frame((0, 0, 1)), top=frame((0, 1, 0)), front=frame((.70, .20, .68)), nose=frame((1, 0, 0)), rear=frame((-.72, .18, .67)), tail=frame((-1, 0, 0)))


def refine(P, F, creases, fine, levels=2):
    """Cage -> limit surface triangles. `levels` everywhere, one more where fine(centres) is true, without cracks."""
    n = len(P); on = np.abs(P[:, 2]) < 1e-9; mir = np.arange(n); mir[~on] = n + np.arange((~on).sum()); Pf = np.r_[P, P[~on] * [1, 1, -1]]
    FF = np.r_[F, mir[F][:, ::-1]]; sh = {}
    for a, b, k in creases: sh[tuple(sorted((a, b)))] = k; sh[tuple(sorted((int(mir[a]), int(mir[b]))))] = k
    X = Pf; half = np.r_[np.ones(len(F), bool), np.zeros(len(F), bool)]
    for _ in range(levels): A, FF, sh = step(len(X), FF, sh); X = A @ X; half = np.tile(half, 4)
    A, F3, _ = step(len(X), FF, sh); X3 = A @ X; L, T1, T2 = limit(len(X3), F3); Y = L @ X3; N = unit(np.cross(T1 @ X3, T2 @ X3))
    E, fe, _ = edges_of(FF); nv, ne, nf = len(X), len(E), len(FF)
    c = Y[nv + ne:]; flag = fine(c * [1, 1, 1], N[nv + ne:]) ; flag = flag | False
    ef = np.zeros(ne, bool); ef[fe[flag].ravel()] = True; T = []
    for f in np.flatnonzero(half):
        v = FF[f]; m = nv + ne + f; e = nv + fe[f]
        if flag[f]:
            for i in range(4): q = [v[i], e[i], m, e[i - 1]]; T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        elif ef[fe[f]].any():
            ring = []
            for i in range(4):
                ring.append(v[i])
                if ef[fe[f, i]]: ring.append(e[i])
            T += [(m, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]
        else:
            a, b = np.linalg.norm(Y[v[0]] - Y[v[2]]), np.linalg.norm(Y[v[1]] - Y[v[3]])
            T += [(v[0], v[1], v[2]), (v[0], v[2], v[3])] if a <= b else [(v[0], v[1], v[3]), (v[1], v[2], v[3])]
    T = np.array(T); u, inv = np.unique(T, return_inverse=True); Y = Y[u]; Y[np.abs(Y[:, 2]) < 1e-7, 2] = 0
    return Y, N[u], inv.reshape(-1, 3)


def displace(X, N, F, d, h=.002):
    """Move along the normal by the smooth scalar d(points); normals follow its gradient."""
    v = d(X); g = np.stack([(d(X + e) - d(X - e)) / (2 * h) for e in np.eye(3) * h], 1); g -= N * (g * N).sum(1, keepdims=True)
    return X + N * v[:, None], unit(N - g)


def smooth_line(p, step=.018, corner=40, closed=False):
    """Resample a traced polyline: Catmull-Rom between corners sharper than `corner` degrees."""
    p = np.array(p, float); n = len(p)
    if closed: p = np.r_[p, p[:1]]
    d = unit(np.diff(p, axis=0)); ang = np.degrees(np.arccos(np.clip((d[:-1] * d[1:]).sum(1), -1, 1))); cut = [0] + [i + 1 for i in np.flatnonzero(ang > corner)] + [len(p) - 1]; out = []
    for a, b in zip(cut, cut[1:]):
        q = p[a:b + 1]
        if len(q) == 2: k = max(1, int(np.ceil(np.linalg.norm(q[1] - q[0]) / step / 2))); out += [q[0] + (q[1] - q[0]) * t for t in np.arange(k) / k]; continue
        loop = closed and len(cut) == 2
        e0, e1 = (q[-2], q[1]) if loop else (2 * q[0] - q[1], 2 * q[-1] - q[-2]); q = np.r_[[e0], q, [e1]]
        for i in range(1, len(q) - 2):
            A, B, C, D = q[i - 1:i + 3]; l = np.linalg.norm(C - B); k = max(1, int(np.ceil(l / step))); t1, t2 = (np.linalg.norm(B - A) + 1e-9) ** .5, (np.linalg.norm(D - C) + 1e-9) ** .5; tm = (l + 1e-9) ** .5
            m1 = ((B - A) / t1 - (C - A) / (t1 + tm) + (C - B) / tm) * tm; m2 = ((C - B) / tm - (D - B) / (tm + t2) + (D - C) / t2) * tm
            for t in np.arange(k) / k: out.append((2 * t ** 3 - 3 * t * t + 1) * B + (t ** 3 - 2 * t * t + t) * m1 + (3 * t * t - 2 * t ** 3) * C + (t ** 3 - t * t) * m2)
    if not closed: out.append(p[-1])
    return np.array(out)


class Skin:
    def __init__(s, X, N, F):
        s.T, s.N, s.lab = X[F], N[F], np.zeros(len(F), int); s.names = ['Paint']; s.X0, s.N0, s.F0 = X, N, F

    def id(s, name):
        if name not in s.names: s.names.append(name)
        return s.names.index(name)

    def poly(s, pts, view): return Polygon(np.asarray(pts) @ VIEWS[view][:2].T).buffer(0)

    def cut(s, shape, view, label, only=None, where=None, facing=.05):
        """Give the part of the skin inside `shape` (2D, in the view plane) a new label."""
        V = VIEWS[view]; uv = s.T @ V[:2].T; nd = (s.N.mean(1) @ V[2]) > facing; b = shape.bounds
        ok = nd & (uv[..., 0].max(1) > b[0]) & (uv[..., 0].min(1) < b[2]) & (uv[..., 1].max(1) > b[1]) & (uv[..., 1].min(1) < b[3])
        if only is not None: ok &= np.isin(s.lab, [s.id(k) for k in (*only, *(['crest'] if 'Paint' in only else []))])
        if where is not None: ok &= where(s.T.mean(1))
        ids = np.flatnonzero(ok); l = s.id(label)
        if not len(ids): return
        tri = shapely.polygons(uv[ids]); shapely.prepare(shape); ins = shapely.contains(shape, tri); hit = shapely.intersects(shape, tri) & ~ins; s.lab[ids[ins]] = l
        nT, nN, nl, kill = [], [], [], []
        for i, t in zip(ids[hit], tri[hit]):
            a, o = t.intersection(shape), t.difference(shape)
            if a.area < 1e-10: continue
            if o.area < 1e-10: s.lab[i] = l; continue
            kill.append(i); A, B, C = uv[i]; M = np.linalg.inv(np.array([B - A, C - A]).T); flip = np.linalg.det(np.array([B - A, C - A])) < 0
            for g, lb in ((a, l), (o, s.lab[i])):
                for q in getattr(g, 'geoms', [g]):
                    if q.geom_type != 'Polygon' or q.area < 1e-11: continue
                    rings = [np.array(r.coords)[:-1] for r in (q.exterior, *q.interiors)]; p = np.concatenate(rings); ix = ec.triangulate_float64(p, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
                    w = (p - A) @ M.T; w = np.c_[1 - w.sum(1), w]; Q = w @ s.T[i]; K = w @ s.N[i]
                    for f in ix:
                        e = p[f]; ar = np.cross(np.append(e[1] - e[0], 0), np.append(e[2] - e[0], 0))[2]
                        if abs(ar) < 1e-12: continue
                        if (ar < 0) != flip: f = f[::-1]
                        nT.append(Q[f]); nN.append(K[f]); nl.append(lb)
        if kill:
            keep = np.ones(len(s.T), bool); keep[kill] = False
            s.T = np.r_[s.T[keep], np.array(nT)]; s.N = np.r_[s.N[keep], unit(np.array(nN))]; s.lab = np.r_[s.lab[keep], np.array(nl)]

    def gap(s, pts, view, label='gap', w=.0045, only=None, where=None):
        s.cut(LineString(np.asarray(pts) @ VIEWS[view][:2].T).buffer(w / 2, cap_style='square', join_style='mitre'), view, label, only=only, where=where)

    def foot(s, Q, off=0.):
        """Nearest surface points and normals of the uncut skin."""
        Q = np.atleast_2d(np.asarray(Q, float)); T = s.F0; X, N = s.X0, s.N0
        if not hasattr(s, '_k'): s._k = cKDTree(X[T].mean(1))
        _, I = s._k.query(Q, k=16); A, B, C = (X[T[I]][:, :, i] for i in range(3)); P = Q[:, None]; ab, ac, ap = B - A, C - A, P - A
        d1, d2, aa, bb, c = (ab * ap).sum(-1), (ac * ap).sum(-1), (ab ** 2).sum(-1), (ac ** 2).sum(-1), (ab * ac).sum(-1); D = np.maximum(aa * bb - c * c, 1e-16); v, w = np.clip((bb * d1 - c * d2) / D, 0, 1), np.clip((aa * d2 - c * d1) / D, 0, 1); k = np.maximum(v + w, 1); v, w = v / k, w / k
        f = A + ab * v[..., None] + ac * w[..., None]; d = ((f - P) ** 2).sum(-1); j = d.argmin(1); r = np.arange(len(Q)); t = T[I[r, j]]; b = np.c_[1 - v[r, j] - w[r, j], v[r, j], w[r, j]]
        n = unit((N[t] * b[:, :, None]).sum(1)); return f[r, j] + n * off, n

    def along(s, Q, axis):
        """Surface points with the same view position as Q: only the coordinate `axis` (0 = x, 2 = z) moves."""
        p = np.atleast_2d(np.array(Q, float)); k = [i for i in range(3) if i != axis]
        for _ in range(8): q, n = s.foot(p); d = ((q - p) * n).sum(1) / np.where(abs(n[:, axis]) < .15, .15 * np.sign(n[:, axis] + 1e-9), n[:, axis]); p[:, axis] += d
        return p, n

    def weld(s):
        q = s.T.reshape(-1, 3); _, first, inv = np.unique(np.round(q, 7), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); u = q[first]; par = np.arange(len(u))
        for a, b in sorted(cKDTree(u).query_pairs(2.5e-5)):
            while par[a] != a: a = par[a]
            while par[b] != b: b = par[b]
            par[max(a, b)] = min(a, b)
        for i in range(len(par)): par[i] = par[par[i]]
        _, k = np.unique(par, return_inverse=True); V = k[inv]; P = np.zeros((V.max() + 1, 3)); N = P.copy(); P[V] = q; np.add.at(N, V, s.N.reshape(-1, 3)); F = V.reshape(-1, 3); ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); return P, unit(N), F[ok], s.lab[ok]

    def simplify(s, tol=.0003, ang=1.2, edge=None, keep=None, longest=.35, coarse=(), tight=None):
        """Half-edge collapses: vertices stay on the exact surface with their exact normals, label outlines stay within `edge`."""
        edge = edge or tol; P, N, F, L = s.weld(); P, N = P.tolist(), N.tolist(); face = {i: (*f, l) for i, (f, l) in enumerate(zip(F.tolist(), L.tolist()))}; vf = [set() for _ in P]; err = [0.] * len(P); ca_ = [float(np.cos(np.radians(ang * (4 if n in coarse else 1)))) for n in s.names]; tol_ = [tol * (3 if n in coarse else 1) for n in s.names]
        for i, f in face.items():
            for v in f[:3]: vf[v].add(i)
        def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
        def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
        def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        def qual(a, b, c): e, f, g = sub(b, a), sub(c, a), sub(c, b); n = cross(e, f); l = dot(n, n) ** .5; return l, n, 3.4641 * l / (dot(e, e) + dot(f, f) + dot(g, g) + 1e-18)
        def attempt(v, k):
            nb = {}
            for i in vf[v]:
                for w in face[i][:3]:
                    if w != v: nb.setdefault(w, []).append(i)
            bd = [w for w, l in nb.items() if len(l) != 2 or face[l[0]][3] != face[l[1]][3]]; p, nv = P[v], N[v]
            if len(bd) == 2:
                a, b = P[bd[0]], P[bd[1]]; ab = sub(b, a); t = max(0, min(1, dot(sub(p, a), ab) / (dot(ab, ab) + 1e-18))); q = sub(p, tuple(a[j] + ab[j] * t for j in range(3))); de = dot(q, q) ** .5
                if de + err[v] > edge * k: return False
                cand = bd
            elif bd: return False
            else: cand, de = list(nb), 0.
            lb = face[next(iter(vf[v]))][3]; ca = ca_[lb] if not flat[v] else 1 - (1 - ca_[lb]) * .3; tol = tol_[lb]; old = min(qual(*(P[w] for w in face[i][:3]))[2] for i in vf[v]); lim = min(old * .95, .22); best = None
            for u in sorted(cand, key=lambda w: dot(sub(P[w], p), sub(P[w], p))):
                shared = set(nb[u]); ru = {w for i in vf[u] for w in face[i][:3]}; 
                if len(ru & set(nb)) != len(shared) + 1: continue
                ok, d, hit = True, de, False
                for i in vf[v] - shared:
                    f = face[i]; g = [u if w == v else w for w in f[:3]]; A, B, C = P[g[0]], P[g[1]], P[g[2]]; l, n, q = qual(A, B, C)
                    if q < lim or l < 1e-9: ok = False; break
                    n = (n[0] / l, n[1] / l, n[2] / l)
                    if min(dot(n, N[g[0]]), dot(n, N[g[1]]), dot(n, N[g[2]])) < .90 or max(dot(sub(A, B), sub(A, B)), dot(sub(C, B), sub(C, B)), dot(sub(A, C), sub(A, C))) > longest ** 2: ok = False; break
                    if len(bd) == 2: hit = True; d = max(d, abs(dot(sub(p, A), n)) if q > .02 else 0); continue
                    h = dot(sub(p, A), n); r = sub(p, A); e1, e2 = sub(B, A), sub(C, A); w1 = dot(cross(r, e2), n) / l; w2 = dot(cross(e1, r), n) / l; w0 = 1 - w1 - w2
                    if min(w0, w1, w2) > -.02:
                        hit = True; d = max(d, abs(h)); m = [w0 * N[g[0]][j] + w1 * N[g[1]][j] + w2 * N[g[2]][j] for j in range(3)]; ml = dot(m, m) ** .5
                        if dot(m, nv) / ml < ca: ok = False; break
                if ok and hit and d + err[v] <= tol * k: best = (u, shared, d); break
            if not best: return False
            u, shared, d = best; err[u] = max(err[u], err[v] + d)
            for i in shared:
                for w in face[i][:3]: vf[w].discard(i)
                del face[i]
            for i in list(vf[v]): f = face[i]; face[i] = tuple(u if w == v else w for w in f[:3]) + (f[3],); vf[u].add(i)
            vf[v].clear(); return True
        flat = np.zeros(len(P), bool) if tight is None else tight(np.array(P))
        fixed = set() if keep is None else set(np.flatnonzero(keep(np.array(P))).tolist())
        for k in (.35, .7, 1, 1, 1):
            size = [min((sum((P[v][j] - P[w][j]) ** 2 for j in range(3)) for i in vf[v] for w in face[i][:3] if w != v), default=9) for v in range(len(P))]
            for v in np.argsort(size):
                if vf[v] and v not in fixed: attempt(int(v), k)
        f = np.array(list(face.values())); P, N = np.array(P), np.array(N); s.T, s.N, s.lab = P[f[:, :3]], N[f[:, :3]], f[:, 3]

    def refit(s, exact, reg=.05):
        """Vertex normals that make the interpolated normal match the exact ones (least squares), not just at the vertices."""
        P0, N0, F0, Lq = exact; Q, M = P0[F0].mean(1), unit(N0[F0].mean(1)); P, N, F, L = s.weld(); s.T, s.N, s.lab = P[F], N[F], L; I, J, V, R = [], [], [], []; n = 0
        for l in np.unique(L):
            f = np.flatnonzero(L == l); q = np.flatnonzero(Lq == l)
            if len(f) < 4 or not len(q): continue
            X = P[F[f]]; ed = np.linalg.norm(X - np.roll(X, 1, 1), axis=2).max(1); k = min(24, len(f)); _, c = cKDTree(X.mean(1)).query(Q[q], k=k); T = X[c]; A, B, C = T[:, :, 0], T[:, :, 1], T[:, :, 2]; nn = np.cross(B - A, C - A); a2 = np.maximum((nn ** 2).sum(-1), 1e-20); p = Q[q][:, None]
            w1 = (np.cross(p - A, C - A) * nn).sum(-1) / a2; w2 = (np.cross(B - A, p - A) * nn).sum(-1) / a2; w = np.stack([1 - w1 - w2, w1, w2], -1); d = abs(((p - A) * nn).sum(-1)) / np.sqrt(a2) + 1e3 * np.maximum(0, -w.min(-1) - .002); j = d.argmin(1); r = np.arange(len(q)); ok = d[r, j] < .003
            r, j = r[ok], j[ok]; I.append(np.repeat(n + np.arange(len(r)), 3)); J.append(F[f[c[r, j]]].ravel()); V.append(w[r, j].ravel()); R.append(M[q[ok]]); n += len(r)
        B = csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (n, len(P))); H = (B.T @ B + reg * identity(len(P))).tocsc(); lu = splu(H); G = np.stack([lu.solve(B.T @ np.concatenate(R)[:, c] + reg * N[:, c]) for c in range(3)], 1); G = unit(G); dv = np.arccos(np.clip((G * N).sum(1, keepdims=True), -1, 1)); G = unit(N + (G - N) * np.minimum(1, np.radians(2.5) / np.maximum(dv, 1e-9))); e = lambda K: np.degrees(np.sqrt((np.sum((unit(B @ K) - np.concatenate(R)) ** 2, 1)).mean())); s.fit = (e(N), e(G)); s.N = G[F]

    def copy(s):
        import copy; return copy.copy(s)

    def build(s, spec, wall_default='Trim'):
        """spec: label -> (material, depth[, wall material]) or None to drop. Returns {material: [(T, N)]}."""
        out = {}; P_, N_, V, L_ = s.weld(); s.T, s.N, s.lab = P_[V], N_[V], L_; off = np.array([spec[n][1] if spec.get(n) else np.nan for n in s.names])[s.lab]; ed = {}
        for i, n in enumerate(s.names):
            if spec.get(n) is None: continue
            k = s.lab == i
            if k.any(): out.setdefault(spec[n][0], []).append((s.T[k] + s.N[k] * spec[n][1], s.N[k]))
        for t in range(len(V)):
            for i in range(3): ed.setdefault((min(V[t, i], V[t, i - 2]), max(V[t, i], V[t, i - 2])), []).append((t, i))
        s.open = []
        for e, l in ed.items():
            if e[0] == e[1] or len(l) > 2: continue
            t, i = l[0]; a = off[t]
            if len(l) == 1:
                s.open.append((t, i)); p, q = s.T[t, i], s.T[t, (i + 1) % 3]
                if np.isnan(a) or a < -.0025 or max(abs(p[2]), abs(q[2])) < 1e-4 or max(p[1], q[1]) < .24: continue
                sp = spec[s.names[s.lab[t]]]; n0, n1 = s.N[t, i], s.N[t, (i + 1) % 3]; quad = np.array([p + n0 * a, q + n1 * a, q + n1 * (a - .010), p + n0 * (a - .010)])[::-1]; nn = unit(np.cross(quad[1] - quad[0], quad[2] - quad[0])); out.setdefault(sp[2] if len(sp) > 2 and sp[2] else sp[0], []).append((np.array([quad[[0, 1, 2]], quad[[0, 2, 3]]]), np.broadcast_to(nn, (2, 3, 3)).copy())); continue
            u, j = l[1]; b = off[u]; la, lb = s.names[s.lab[t]], s.names[s.lab[u]]
            if (np.isnan(a) and np.isnan(b)) or a == b: continue
            if np.isnan(a) or b > a + 1e-9 or (np.isnan(a)): t, i, a, la, b, lb = u, j, b, lb, a, la   # t = outer side
            if np.isnan(a): continue
            sp = spec[la]; mat = sp[2] if len(sp) > 2 and sp[2] else sp[0]; b = a - (sp[3] if len(sp) > 3 else .012) if np.isnan(b) else b
            p, q = s.T[t, i], s.T[t, (i + 1) % 3]; n0, n1 = s.N[t, i], s.N[t, (i + 1) % 3]; quad = np.array([p + n0 * a, q + n1 * a, q + n1 * b, p + n0 * b])[::-1]
            nn = unit(np.cross(quad[1] - quad[0], quad[2] - quad[0])); W = np.array([quad[[0, 1, 2]], quad[[0, 2, 3]]]); out.setdefault(mat, []).append((W, np.broadcast_to(nn, (2, 3, 3)).copy()))
        return {k: (np.concatenate([a for a, _ in v]), np.concatenate([b for _, b in v])) for k, v in out.items()}
