"""Catmull-Clark subdivision as sparse matrices, with semi-sharp creases. Half cage at z >= 0, mirrored across z = 0."""
import numpy as np
from scipy.sparse import csr_matrix, coo_matrix, identity, diags


def edges_of(F):
    e = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2)
    u, inv, cnt = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True)
    return u, inv.reshape(-1, 4), cnt


def step(n, F, sharp):
    """One refinement of a quad mesh: (matrix new x old, faces, creases {edge: sharpness})."""
    E, fe, cnt = edges_of(F); nf, ne = len(F), len(E)
    s = np.array([sharp.get(tuple(e), 0.) for e in E.tolist()]); s = np.where(cnt == 1, 99., s)
    Fp = csr_matrix((np.full(4 * nf, .25), (np.repeat(np.arange(nf), 4), F.ravel())), (nf, n))
    Mid = csr_matrix((np.full(2 * ne, .5), (np.repeat(np.arange(ne), 2), E.ravel())), (ne, n))
    EF = csr_matrix((np.ones(4 * nf), (fe.ravel(), np.repeat(np.arange(nf), 4))), (ne, nf))
    smooth = .5 * Mid + .25 * (EF @ Fp); k = np.clip(s, 0, 1)
    Ep = diags(1 - k) @ smooth + diags(k) @ Mid
    VE = csr_matrix((np.ones(2 * ne), (E.ravel(), np.repeat(np.arange(ne), 2))), (n, ne)); VF = csr_matrix((np.ones(4 * nf), (F.ravel(), np.repeat(np.arange(nf), 4))), (n, nf))
    val = np.asarray(VE.sum(1)).ravel(); nvf = np.asarray(VF.sum(1)).ravel()
    I = identity(n, format='csr')
    Vs = diags(1 / (val * nvf)) @ VF @ Fp + diags(2 / val ** 2) @ VE @ Mid + diags((val - 3) / val) @ I
    ns = np.asarray(VE @ (s > 0).astype(float)).ravel(); sv = np.asarray(VE @ np.minimum(s, 99)).ravel() / np.maximum(ns, 1)
    Vc = .75 * I + .125 * (VE @ diags((s > 0).astype(float)) @ (2 * Mid)) - .125 * diags(ns) @ I
    w = np.where(ns >= 2, np.clip(sv, 0, 1), 0.); corner = ns >= 3
    Vp = diags(1 - w) @ Vs + diags(np.where(corner, 0, w)) @ Vc + diags(np.where(corner, w, 0)) @ I
    from scipy.sparse import vstack
    A = vstack([Vp, Ep, Fp]).tocsr()
    ev, fv = n + fe, n + ne + np.arange(nf)
    G = np.concatenate([np.stack([F[:, i], ev[:, i], fv, ev[:, i - 1]], 1) for i in range(4)])
    ns_ = {}
    for i in np.flatnonzero((s > 0) & (s < 50)):
        r = s[i] - 1
        if r > 0:
            for a in E[i]: ns_[tuple(sorted((int(a), int(n + i))))] = r
    return A, G, ns_


def limit(n, F):
    """Limit position and two limit tangents for a smooth interior vertex (boundary vertices: curve rule)."""
    E, fe, cnt = edges_of(F); nxt = {}
    for f in F.tolist():
        for i in range(4): nxt[(f[i], f[(i + 1) % 4])] = (f[(i + 2) % 4], f[i - 1])   # (v, next) -> diagonal, previous
    out = [[] for _ in range(n)]
    for f in F.tolist():
        for i in range(4): out[f[i]].append(f[(i + 1) % 4])
    r, c, p, t1, t2 = [], [], [], [], []
    bd = {}
    for e in E[cnt == 1].tolist():
        for a, b in (e, e[::-1]): bd.setdefault(a, []).append(b)
    for v in range(n):
        if not out[v]: r.append(v); c.append(v); p.append(1); t1.append(0); t2.append(0); continue
        if v in bd:
            a, b = bd[v][:2] if len(bd[v]) > 1 else (v, v)
            if a not in out[v]: a, b = b, a
            inner = [x for x in out[v] + [q for w in out[v] for q in [nxt[(v, w)][1]]] if x not in bd[v]]
            for w, k, u1, u2 in [(v, 2 / 3, 0, -1), (a, 1 / 6, 1, 0), (b, 1 / 6, -1, 0)] + [(x, 0, 0, 1 / len(inner)) for x in inner]:
                r.append(v); c.append(w); p.append(k); t1.append(u1); t2.append(u2)
            if not inner: pass
            continue
        ring, w = [], out[v][0]
        for _ in range(len(out[v])): d, q = nxt[(v, w)]; ring.append((w, d)); w = q
        m = len(ring); an = 1 + np.cos(2 * np.pi / m) + np.cos(np.pi / m) * np.sqrt(2 * (9 + np.cos(2 * np.pi / m)))
        r.append(v); c.append(v); p.append(m / (m + 5)); t1.append(0); t2.append(0)
        for i, (e, d) in enumerate(ring):
            th = 2 * np.pi * i / m; tn = 2 * np.pi * (i + 1) / m
            r += [v, v]; c += [e, d]; p += [4 / (m * (m + 5)), 1 / (m * (m + 5))]
            t1 += [an * np.cos(th), np.cos(th) + np.cos(tn)]; t2 += [an * np.sin(th), np.sin(th) + np.sin(tn)]
    return tuple(csr_matrix((x, (r, c)), (n, n)) for x in (p, t1, t2))


class Surface:
    """Half cage F (quads, CCW from outside) -> refined half with exact limit points and normals as linear maps of the cage."""
    def __init__(s, P, F, sharp, levels=2):
        F = np.asarray(F); n = len(P); on = np.abs(P[:, 2]) < 1e-9
        mir = np.arange(n); mir[~on] = n + np.arange((~on).sum()); full = n + (~on).sum()
        src = np.r_[np.arange(n), np.flatnonzero(~on)]
        S = csr_matrix((np.ones(full), (np.arange(full), src)), (full, n)); s.sgn = np.r_[np.ones(n), -np.ones((~on).sum())]
        FF = np.r_[F, mir[F][:, ::-1]]; sh = {}
        for (a, b), k in sharp.items(): sh[tuple(sorted((a, b)))] = k; sh[tuple(sorted((int(mir[a]), int(mir[b]))))] = k
        half = np.r_[np.ones(len(F), bool), np.zeros(len(F), bool)]; A = identity(full, format='csr'); m = full; s.patch = np.r_[np.arange(len(F))] ; pid = np.r_[np.arange(len(F)), np.arange(len(F))]
        for _ in range(levels):
            B, FF, sh = step(m, FF, sh); A = B @ A; m = A.shape[0]; half = np.tile(half, 4); pid = np.tile(pid, 4)
        L, T1, T2 = limit(m, FF)
        s.F = FF[half]; s.pid = pid[half]; use = np.unique(s.F); idx = np.full(m, -1); idx[use] = np.arange(len(use)); s.F = idx[s.F]
        s.X = [(A[use] @ diags(k) @ S).tocsr() for k in (np.ones(full), s.sgn)]
        s.L = [((L @ A)[use] @ diags(k) @ S).tocsr() for k in (np.ones(full), s.sgn)]
        s.T = [[((T @ A)[use] @ diags(k) @ S).tocsr() for k in (np.ones(full), s.sgn)] for T in (T1, T2)]
        s.full = (A, FF, S)

    def ev(s, M, P): return np.c_[M[0] @ P[:, :2], M[1] @ P[:, 2]]
    def pos(s, P): return s.ev(s.L, P)
    def normal(s, P):
        n = np.cross(s.ev(s.T[0], P), s.ev(s.T[1], P)); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
