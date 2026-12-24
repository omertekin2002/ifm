"""Fairing of the body: takes the waves out of the control cage. Run once after changing the cage; stores "fair" in auris_shape.json.

The cage is subdivided twice; every vertex of that finer cage may move along its normal. The offsets minimise the variation
of curvature (what makes a reflected horizon wobble) against a spring to the measured surface, bounded to LIMIT metres."""
import json
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix, diags
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from auris_subd import step, limit, edges_of
LIMIT, LEVELS = .0045, 2


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-15)


def fine_cage(P, F, creases, levels=LEVELS):
    """Subdivided full cage, mirror sign and half-face mask; the half vertices come first as in the input order."""
    n = len(P); on = np.abs(P[:, 2]) < 1e-9; mir = np.arange(n); mir[~on] = n + np.arange((~on).sum()); X = np.r_[P, P[~on] * [1, 1, -1]]; FF = np.r_[F, mir[F][:, ::-1]]; sh = {}
    for a, b, k in creases: sh[tuple(sorted((a, b)))] = k; sh[tuple(sorted((int(mir[a]), int(mir[b]))))] = k
    half = np.r_[np.ones(len(F), bool), np.zeros(len(F), bool)]
    for _ in range(levels): A, FF, sh = step(len(X), FF, sh); X = A @ X; half = np.tile(half, 4)
    use = np.unique(FF[half]); Xh = X[use]; Xh[np.abs(Xh[:, 2]) < 1e-7, 2] = 0
    ix = np.full(len(X), -1); ix[use] = np.arange(len(use)); return Xh, ix[FF[half]], sh


def normals(P, F):
    n = len(P); on = np.abs(P[:, 2]) < 1e-9; mir = np.arange(n); mir[~on] = n + np.arange((~on).sum()); X = np.r_[P, P[~on] * [1, 1, -1]]; FF = np.r_[F, mir[F][:, ::-1]]
    L, a, b = limit(len(X), FF); N = unit(np.cross(a @ X, b @ X))[:n]; N[on, 2] = 0; return unit(N), mir, FF


def arch_distance(X):
    r = [np.hypot(X[..., 0] - c, np.maximum(X[..., 1] - .315, 0)) - .372 for c in (1.3, -1.3)]; return np.where(X[..., 0] > 0, *r)


def flare(P):
    """Measured height of the wheel-arch flare: 9 mm at the lip."""
    sm = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1)); return .009 * (1 - sm(arch_distance(P) / .085)) ** 1.5 * sm((P[:, 1] - .20) / .14) * (P[:, 2] > .55)


def solve(P, F, lines, strength, free=None):
    """P, F: fine half cage. lines: points of the creases that must stay crisp. Returns the offset per vertex."""
    n = len(P); N, mir, FF = normals(P, F); m = n + (mir != np.arange(n)).sum(); src = np.r_[np.arange(n), np.flatnonzero(mir != np.arange(n))]; sg = np.r_[np.ones(n), -np.ones(m - n)]
    X = P[src] * np.c_[np.ones(m), np.ones(m), sg]; NN = N[src] * np.c_[np.ones(m), np.ones(m), sg]; A, F3, _ = step(m, FF, {}); Y = A @ X
    T = np.r_[F3[:, [0, 1, 2]], F3[:, [0, 2, 3]], F3[:, [1, 2, 3]], F3[:, [1, 3, 0]]]; ar = np.linalg.norm(np.cross(Y[T[:, 1]] - Y[T[:, 0]], Y[T[:, 2]] - Y[T[:, 0]]), axis=1); I, J, V = [], [], []; M = len(Y); mass = np.zeros(M)
    for k in range(3):
        i, j, o = T[:, (k + 1) % 3], T[:, (k + 2) % 3], T[:, k]; c = np.clip(((Y[i] - Y[o]) * (Y[j] - Y[o])).sum(1) / np.maximum(ar, 1e-9), -.5, 8) * .25; I += [i, j, i, j]; J += [j, i, i, j]; V += [-c, -c, c, c]; np.add.at(mass, o, ar / 12)
    D = diags(1 / mass) @ csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (M, M))
    E, _, cnt = edges_of(F3); el = np.linalg.norm(Y[E[:, 0]] - Y[E[:, 1]], axis=1); am = (mass[E[:, 0]] + mass[E[:, 1]]) / 2; mid = Y[E].mean(1) * [1, 1, 1]
    bd = np.zeros(M, bool); bd[np.unique(E[cnt == 1])] = True; near = bd.copy(); near[np.unique(E[bd[E].any(1)])] = True
    d = cKDTree(np.r_[lines, lines * [1, 1, -1]]).query(mid)[0]; w = np.clip((d - .012) / .035, .02, 1) ** 2 * ~near[E].any(1) * np.clip(1 + (arch_distance(np.abs(mid) * [0, 1, 1] + mid * [1, 0, 0]) + .035) / .03, .002, 1)
    G = diags(np.sqrt(w * am) / el) @ csr_matrix((np.r_[np.ones(len(E)), -np.ones(len(E))], (np.tile(np.arange(len(E)), 2), E.T.ravel())), (len(E), M)) @ D @ A
    H, g = 0, 0; S = csr_matrix((np.ones(m), (np.arange(m), src)), (m, n))
    for c in range(3): Q = (G @ diags(NN[:, c]) @ S).tocsr(); H = H + Q.T @ Q; g = g + Q.T @ (G @ X[:, c])
    vm = np.zeros(n); np.add.at(vm, F.ravel(), np.repeat(np.linalg.norm(np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]]), axis=1) / 8, 4)); k = np.ones(n)
    low = np.zeros(n, bool); e2, _, c2 = edges_of(F); low[np.unique(e2[c2 == 1])] = True; low &= P[:, 2] > 1e-9; k[low] = 1e4
    dl = cKDTree(lines).query(P)[0]; k *= 1 + 30 * np.exp(-(dl / .02) ** 2)
    k *= 1 + 300 * np.clip((P[:, 1] - 1.12) / .10, 0, 1) * np.clip((P[:, 0] + 1.25) / .15, 0, 1)      # roof and windscreen frame are smooth as measured
    b = lambda t: np.clip(t, 0, 1); pillar = b((-1.15 - P[:, 0]) / .10) * b((P[:, 1] - .92) / .06) * b((1.27 - P[:, 1]) / .06) * b((P[:, 2] - .50) / .08)      # inside every outline of the car: may move more
    ra = arch_distance(P); lip = (ra > -.03) & (ra < .022) & (P[:, 1] > .26); k[lip] *= 60; k[(ra < -.05) & (P[:, 1] > .24)] *= .02; tgt = flare(P)
    lam = 1 / strength
    for it in range(14):
        x = splu((H + diags(lam * k * vm)).tocsc()).solve(-g + lam * k * vm * tgt); over = np.abs(x - tgt) / (LIMIT * (1 + 1.2 * pillar)) * (ra > -.03)
        if over.max() < 1.03: break
        k *= np.where(over > .92, np.clip(over / .92, 1, 3) ** 1.6, 1)
    return x, N, x - tgt


def crease_points(P, creases):
    """Lines that stay crisp. The belt line ends at the quarter window and the shoulder at the lamp: behind them the C pillar is smooth."""
    q = np.concatenate([P[a] + (P[b] - P[a]) * np.linspace(0, 1, 12)[:, None] for a, b, _ in creases]); x, y, z = q.T
    return q[~((x < -1.17) & (y > .94) & (y < 1.12) & (z > .60))]


if __name__ == '__main__':
    import sys
    f = Path(__file__).resolve().parent / 'auris_shape.json'; S = json.loads(f.read_text()); P0, F0 = np.array(S['cage']), np.array(S['faces']); P, F, _ = fine_cage(P0, F0, S['creases'])
    from auris_subd import limit as _l
    ok = arch_distance(P) > -.02; x, N, dx = solve(P, F, crease_points(P0, S['creases']), float(sys.argv[1]) if len(sys.argv) > 1 else 1e-7); print('offset mm: rms %.2f max %.2f' % (1e3 * np.sqrt((dx[ok] ** 2).mean()), 1e3 * abs(dx[ok]).max()))
    S['fair'] = np.round(x * 1e5).astype(int).tolist(); f.write_text(json.dumps(S, separators=(',', ':')))
