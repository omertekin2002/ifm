"""Mesh toolkit for the campus. Pure Python + numpy, no Blender.

World metres in campus frame v2: X south-east along the spine, Z south-west toward the motorway, Y up, Y = 0 at the plaza.
A model script calls palette()/m.* to add surfaces, then m.export(). Surfaces are single-sided and may be open: leave
out faces nobody can see (backs against a wall, undersides at the ground) to save triangles.

    from kit import *
    m = Model("BlockJ")
    m.mat("Stone", "Concrete", (200, 187, 177))
    for e in edges(ring):                      # e.t runs 0..e.L along the face, d is outward
        m.windows(e, "Stone", "Glass", cols, rows, d=0.0, depth=0.5)
    m.export()
Run: ~/.cache/ifm-dem/venv/bin/python assets/models/<script>.py   ->  studio/uploads/models/<Name>.glb + .json
"""
import json, math, os, struct, sys
from collections import defaultdict
from math import cos, sin, pi, tau, hypot, sqrt, atan2, radians, degrees, floor, ceil
import numpy as np
import mapbox_earcut as _ec

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.environ.get("IFC_OUT", os.path.join(ROOT, "studio/uploads/models"))
MAX_TRIS = 18000


# ---- plan helpers -----------------------------------------------------------------------------------------------
def area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def ccw(ring):
    """Orientation used everywhere: edge normals (dz, -dx) point outward."""
    ring = [tuple(map(float, p)) for p in ring]
    return ring if area(ring) > 0 else ring[::-1]


def offset(ring, d):
    """Mitred offset, outward for d > 0; keeps the vertex count."""
    r = ccw(ring); n = len(r); out = []
    for i in range(n):
        a, b, c = r[i - 1], r[i], r[(i + 1) % n]
        u, v = _unit(a, b), _unit(b, c)
        n1, n2 = (u[1], -u[0]), (v[1], -v[0])
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        k = max(k, 0.25)
        out.append((b[0] + d * (n1[0] + n2[0]) / k, b[1] + d * (n1[1] + n2[1]) / k))
    return out


def _unit(a, b):
    L = hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


def rect(x0, x1, z0, z1):
    return ccw([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])


def obb(cx, cz, w, l, yaw=0):
    """w along the direction `yaw` degrees (positive turns +X toward +Z), l across."""
    c, s = cos(radians(yaw)), sin(radians(yaw))
    return ccw([(cx + u * c - v * s, cz + u * s + v * c) for u, v in ((-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2))])


def circle(cx, cz, r, n=24, a0=0.0):
    return ccw([(cx + r * cos(a0 + i * tau / n), cz + r * sin(a0 + i * tau / n)) for i in range(n)])


def fillet(ring, radius, seg=6, only=None):
    """Round the corners of a ring; `only` = indices (of the ccw ring) to round; radius may be a dict index -> r."""
    r = ccw(ring); n = len(r); out = []
    for i in range(n):
        rad = radius.get(i, 0) if isinstance(radius, dict) else (radius if only is None or i in only else 0)
        a, b, c = r[i - 1], r[i], r[(i + 1) % n]
        if rad <= 0:
            out.append(b); continue
        u, v = _unit(b, a), _unit(b, c)
        dot = max(-1, min(1, u[0] * v[0] + u[1] * v[1])); half = math.acos(dot) / 2
        t = min(rad / math.tan(half), 0.49 * hypot(a[0] - b[0], a[1] - b[1]), 0.49 * hypot(c[0] - b[0], c[1] - b[1]))
        rr = t * math.tan(half); bis = _unit((0, 0), (u[0] + v[0], u[1] + v[1])); h = rr / sin(half)
        cx, cz = b[0] + bis[0] * h, b[1] + bis[1] * h
        p, q = (b[0] + u[0] * t, b[1] + u[1] * t), (b[0] + v[0] * t, b[1] + v[1] * t)
        a0, a1 = atan2(p[1] - cz, p[0] - cx), atan2(q[1] - cz, q[0] - cx)
        da = (a1 - a0 + pi) % tau - pi
        out += [(cx + rr * cos(a0 + da * k / seg), cz + rr * sin(a0 + da * k / seg)) for k in range(seg + 1)]
    return out


def bezier(p0, p1, p2, p3, n=12):
    return [tuple(sum(w * p[i] for w, p in zip(((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3), (p0, p1, p2, p3))) for i in range(len(p0))) for t in (k / n for k in range(n + 1))]


def spline(pts, n=6, closed=False):
    """Catmull-Rom through points of any dimension."""
    P = [np.array(p, float) for p in pts]; m = len(P); out = []
    for i in range(m if closed else m - 1):
        g = (lambda k: P[k % m]) if closed else (lambda k: P[min(max(k, 0), m - 1)])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out if closed else out + [tuple(P[-1])]


class Edge:
    """One vertical face. at(t, y, d) -> world point; t along the face (seen from outside it runs right to left), d outward."""
    def __init__(self, p, q):
        self.p, self.q = p, q
        self.L = hypot(q[0] - p[0], q[1] - p[1])
        self.u = _unit(p, q)
        self.n = (self.u[1], -self.u[0])

    def at(self, t, y, d=0.0):
        return (self.p[0] + self.u[0] * t + self.n[0] * d, y, self.p[1] + self.u[1] * t + self.n[1] * d)

    def plan(self, t, d=0.0):
        a = self.at(t, 0, d); return (a[0], a[2])

    def flip(self):
        return Edge(self.q, self.p)

    def shifted(self, d):
        return Edge(self.plan(0, d), self.plan(self.L, d))

    def __repr__(self):
        return f"Edge({self.p[0]:.1f},{self.p[1]:.1f} -> {self.q[0]:.1f},{self.q[1]:.1f} L={self.L:.1f} n=({self.n[0]:.2f},{self.n[1]:.2f}))"


def edges(ring, min_length=0.0):
    r = ccw(ring)
    return [e for e in (Edge(a, b) for a, b in zip(r, r[1:] + r[:1])) if e.L > min_length]


def nearest(E, x, z):
    """The face whose middle is closest to a plan point; the safe way to pick a face (ring order may be reversed)."""
    return min(E, key=lambda e: hypot((e.p[0] + e.q[0]) / 2 - x, (e.p[1] + e.q[1]) / 2 - z))


def bays(L, pitch, start=0.0, end=None):
    """Bay boundaries: as many whole bays as fit best."""
    end = L if end is None else end
    n = max(1, round((end - start) / pitch))
    return [start + (end - start) * i / n for i in range(n + 1)]


def cells(bounds, solid):
    """Window intervals between piers of width `solid` centred on the inner bounds (full piers at both ends)."""
    return [(a + solid / 2, b - solid / 2) for a, b in zip(bounds, bounds[1:])]


# ---- model ------------------------------------------------------------------------------------------------------
class Model:
    def __init__(self, name):
        self.name, self.mats, self.tris, self.smooth, self.colliders, self.signs, self.trees, self.lights, self.solids = name, {}, defaultdict(list), {}, [], [], [], [], []

    def mat(self, key, material, color, reflectance=0.0, transparency=0.0, smooth=0, shadow=True):
        """material = Enum.Material name; smooth = crease angle in degrees (0 = flat shading)."""
        self.mats[key] = dict(material=material, color=list(color), reflectance=reflectance, transparency=transparency, shadow=shadow)
        self.smooth[key] = smooth

    # -- raw surfaces; vertices counter-clockwise seen from the visible side
    def tri(self, key, a, b, c):
        assert key in self.mats, f"material {key} not declared"
        self.tris[key].append((a, b, c))

    def quad(self, key, a, b, c, d):
        self.tri(key, a, b, c); self.tri(key, a, c, d)

    def poly(self, key, pts, up=True, holes=()):
        """Flat polygon in plan at height given per point: pts = [(x, y, z)], facing up or down."""
        rings = [pts] + list(holes); flat = [p for r in rings for p in r]
        v = np.array([(p[0], p[2]) for p in flat], dtype=np.float64)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        for i, j, k in _ec.triangulate_float64(v, ends).reshape(-1, 3):
            a, b, c = flat[i], flat[j], flat[k]
            ny = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])
            if (ny > 0) != up: b, c = c, b
            self.tri(key, a, b, c)

    # -- solids
    def flat(self, key, ring, y, up=True, holes=()):
        self.poly(key, [(x, y, z) for x, z in ring], up, [[(x, y, z) for x, z in h] for h in holes])

    def wall(self, key, ring, y0, y1, closed=True, inward=False):
        """Vertical skin round a ring (or along an open polyline, visible on its outward side)."""
        r = ccw(ring) if closed else ring
        for a, b in zip(r, r[1:] + r[:1] if closed else r[1:]):
            if inward: a, b = b, a
            self.quad(key, (a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1]))

    def prism(self, key, ring, y0, y1, top=True, bottom=False, holes=(), top_key=None):
        self.wall(key, ring, y0, y1)
        for h in holes: self.wall(key, h, y0, y1, inward=True)
        if top: self.flat(top_key or key, ring, y1, True, holes)
        if bottom: self.flat(key, ring, y0, False, holes)

    def loft(self, key, sections, top=True, bottom=False):
        """sections = [(y, ring)] with equal vertex counts, bottom to top."""
        S = [(y, ccw(r)) for y, r in sections]; n = len(S[0][1])
        for (y0, r0), (y1, r1) in zip(S, S[1:]):
            for i in range(n):
                j = (i + 1) % n
                self.quad(key, (r0[i][0], y0, r0[i][1]), (r1[i][0], y1, r1[i][1]), (r1[j][0], y1, r1[j][1]), (r0[j][0], y0, r0[j][1]))
        if top: self.flat(key, S[-1][1], S[-1][0], True)
        if bottom: self.flat(key, S[0][1], S[0][0], False)

    def block(self, key, x0, x1, y0, y1, z0, z1, bottom=False):
        self.prism(key, rect(x0, x1, z0, z1), y0, y1, True, bottom)

    def surface(self, key, grid, closed_u=False, closed_v=False, flip=False, both=False):
        """Skin through a grid of points grid[v][u] = (x, y, z). Set flip if it faces the wrong way."""
        V, U = len(grid), len(grid[0])
        for v in range(V if closed_v else V - 1):
            for u in range(U if closed_u else U - 1):
                a, b, c, d = grid[v][u], grid[v][(u + 1) % U], grid[(v + 1) % V][(u + 1) % U], grid[(v + 1) % V][u]
                if not flip or both: self.quad(key, a, b, c, d)
                if flip or both: self.quad(key, a, d, c, b)

    def beam(self, key, p, q, w, h=None, caps=True):
        """Straight bar p -> q, w wide horizontally, h deep vertically (or square)."""
        p, q = np.array(p, float), np.array(q, float); t = q - p; t /= np.linalg.norm(t)
        s = np.array([-t[2], 0, t[0]]); s = np.array([1.0, 0, 0]) if np.linalg.norm(s) < 1e-6 else s / np.linalg.norm(s)
        b = np.cross(t, s); b /= np.linalg.norm(b); s = s * w / 2; b = b * (h or w) / 2
        c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        P = [tuple(p + i * s + j * b) for i, j in c]; Q = [tuple(q + i * s + j * b) for i, j in c]
        for i in range(4):
            j = (i + 1) % 4; self.quad(key, P[i], Q[i], Q[j], P[j])
        if caps: self.quad(key, *P); self.quad(key, *Q[::-1])
        self._fix(key, 12 if caps else 8, (p + q) / 2)

    def _fix(self, key, n, c):
        """Turn the last n triangles so that they face away from c (convex pieces only)."""
        L = self.tris[key]; c = np.array(c)
        for i in range(len(L) - n, len(L)):
            a, b, d = (np.array(v, float) for v in L[i])
            if np.dot(np.cross(b - a, d - a), a - c) < 0: L[i] = (L[i][0], L[i][2], L[i][1])

    def tube(self, key, path, r, n=8, caps=True):
        """Round bar along a 3-D polyline; r may be a number or one radius per point."""
        P = [np.array(p, float) for p in path]; R = r if hasattr(r, "__len__") else [r] * len(P); rows = []
        ref = None
        for i, p in enumerate(P):
            t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
            if ref is None: ref = np.array([0, 1.0, 0]) if abs(t[1]) < .9 else np.array([1.0, 0, 0])
            u = np.cross(ref, t); u /= np.linalg.norm(u); v = np.cross(t, u); ref = v
            rows.append([tuple(p + R[i] * (cos(k * tau / n) * u + sin(k * tau / n) * v)) for k in range(n)])
        self.surface(key, rows, closed_u=True)
        if caps:
            for row, p, s in ((rows[0], P[0], -1), (rows[-1], P[-1], 1)):
                for k in range(n):
                    a, b = row[k], row[(k + 1) % n]
                    self.tri(key, tuple(p), a, b) if s > 0 else self.tri(key, tuple(p), b, a)

    def lathe(self, key, cx, cz, profile, n=24, a0=0.0, a1=tau):
        """Profile [(radius, y)] from bottom to top turned about a vertical axis."""
        full = abs(a1 - a0 - tau) < 1e-6
        rows = [[(cx + r * cos(a0 + (a1 - a0) * k / n), y, cz + r * sin(a0 + (a1 - a0) * k / n)) for k in range(n if full else n + 1)] for r, y in profile]
        self.surface(key, rows, closed_u=full, flip=True)

    # -- on a face
    def panel(self, key, e, t0, t1, y0, y1, d=0.0):
        self.quad(key, e.at(t0, y0, d), e.at(t0, y1, d), e.at(t1, y1, d), e.at(t1, y0, d))

    def rib(self, key, e, t0, t1, y0, y1, d0, d1, faces="flrtb"):
        """Box on a face from depth d0 out to d1; faces: f front, l/r sides, t top, b bottom, k back."""
        A = e.at
        if "f" in faces: self.quad(key, A(t0, y0, d1), A(t0, y1, d1), A(t1, y1, d1), A(t1, y0, d1))
        if "k" in faces: self.quad(key, A(t1, y0, d0), A(t1, y1, d0), A(t0, y1, d0), A(t0, y0, d0))
        if "l" in faces: self.quad(key, A(t0, y0, d0), A(t0, y1, d0), A(t0, y1, d1), A(t0, y0, d1))
        if "r" in faces: self.quad(key, A(t1, y0, d1), A(t1, y1, d1), A(t1, y1, d0), A(t1, y0, d0))
        if "t" in faces: self.quad(key, A(t0, y1, d1), A(t0, y1, d0), A(t1, y1, d0), A(t1, y1, d1))
        if "b" in faces: self.quad(key, A(t0, y0, d0), A(t0, y0, d1), A(t1, y0, d1), A(t1, y0, d0))

    def fin(self, key, e, t, w, y0, y1, d0, d1, caps=""):
        self.rib(key, e, t - w / 2, t + w / 2, y0, y1, d0, d1, "flr" + caps)

    def extrude(self, key, e, t, section, w):
        """Side profile [(d, y)] (convex or not) given thickness w along the face, centred on t: brackets, wedges, blades."""
        area2 = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(section, section[1:] + section[:1]))
        s = section if area2 > 0 else section[::-1]
        v = np.array(s, float); idx = _ec.triangulate_float64(v, np.array([len(s)], dtype=np.uint32)).reshape(-1, 3)
        for tt, face in ((t - w / 2, -1), (t + w / 2, 1)):
            for i, j, k in idx:
                a, b, c = (np.array(e.at(tt, s[q][1], s[q][0])) for q in (i, j, k))
                nrm = np.cross(b - a, c - a); out = nrm[0] * e.u[0] + nrm[2] * e.u[1]
                if out * face < 0: b, c = c, b
                self.tri(key, tuple(a), tuple(b), tuple(c))
        cd, cy = sum(p[0] for p in s) / len(s), sum(p[1] for p in s) / len(s)
        for (d0, y0), (d1, y1) in zip(s, s[1:] + s[:1]):
            a, b, c, dd = e.at(t - w / 2, y0, d0), e.at(t + w / 2, y0, d0), e.at(t + w / 2, y1, d1), e.at(t - w / 2, y1, d1)
            nrm = np.cross(np.subtract(b, a), np.subtract(c, a)); nd = nrm[0] * e.n[0] + nrm[2] * e.n[1]
            if nd * (y1 - y0) - nrm[1] * (d1 - d0) < 0: self.quad(key, a, dd, c, b)
            else: self.quad(key, a, b, c, dd)

    def moulding(self, key, ring, section, closed=True):
        """Sweep a side profile [(d, y)] round a ring with mitred corners (cornices, ledges, canopies). d = outward offset.
        List the profile so that it runs from the bottom inner point outward and up to the top inner point."""
        r = ccw(ring) if closed else ring
        if closed:
            rows = [[(x, y, z) for x, z in offset(r, d)] for d, y in section]
        else:
            rows = [[(x, y, z) for x, z in _offset_open(r, d)] for d, y in section]
        self.surface(key, rows, closed_u=closed, flip=True)

    def windows(self, e, frame, glass, cols, rows, d=0.0, depth=0.4, t0=0.0, t1=None, y0=None, y1=None, sill=True, bars=None):
        """A flat stone (or metal) plane with rectangular openings. cols = [(t0, t1)], rows = [(y0, y1)], both sorted.
        Glass sits `depth` behind the plane. bars = (key, width, proud, [fractions across], [fractions up])."""
        t1 = e.L if t1 is None else t1
        y0 = rows[0][0] if y0 is None else y0; y1 = rows[-1][1] if y1 is None else y1
        cols, rows = [c for c in cols if c[1] - c[0] > .02], [r for r in rows if r[1] - r[0] > .02]
        T = [t0] + [v for c in cols for v in c] + [t1]
        for a, b in zip(T[::2], T[1::2]):
            if b - a > 1e-3: self.panel(frame, e, a, b, y0, y1, d)
        for c0, c1 in cols:
            Y = [y0] + [v for r in rows for v in r] + [y1]
            for a, b in zip(Y[::2], Y[1::2]):
                if b - a > 1e-3: self.panel(frame, e, c0, c1, a, b, d)
            for r0, r1 in rows:
                self.recess(e, frame, glass, c0, c1, r0, r1, d, depth, sill)
                if bars:
                    k, w, proud, fx, fy = bars
                    for f in fx: self.fin(k, e, c0 + (c1 - c0) * f, w, r0, r1, d - depth, d - depth + proud)
                    for f in fy: self.rib(k, e, c0, c1, r0 + (r1 - r0) * f - w / 2, r0 + (r1 - r0) * f + w / 2, d - depth, d - depth + proud, "ftb")

    def recess(self, e, frame, glass, c0, c1, r0, r1, d, depth, sill=True):
        A, b = e.at, d - depth
        if glass: self.panel(glass, e, c0, c1, r0, r1, b)
        self.quad(frame, A(c0, r0, d), A(c0, r1, d), A(c0, r1, b), A(c0, r0, b))
        self.quad(frame, A(c1, r0, b), A(c1, r1, b), A(c1, r1, d), A(c1, r0, d))
        self.quad(frame, A(c0, r1, b), A(c0, r1, d), A(c1, r1, d), A(c1, r1, b))
        if sill: self.quad(frame, A(c0, r0, d), A(c0, r0, b), A(c1, r0, b), A(c1, r0, d))

    # -- data for the game
    def collider(self, ring, y0, y1):
        """Invisible solid for players: a convex ring (4 points = one box) or any ring (cut into boxes by the builder)."""
        self.colliders.append(dict(ring=[[round(x, 2), round(z, 2)] for x, z in ccw(ring)], y0=y0, y1=y1))

    def sign(self, e, t, y, d, w, h, text, color, font="GothamBold", glow=False):
        """Lettering centred at t, y on a face; becomes a SurfaceGui in Roblox."""
        c = e.at(t, y, d)
        self.signs.append(dict(pos=[round(v, 3) for v in c], normal=[round(e.n[0], 5), round(e.n[1], 5)], w=w, h=h, text=text, color=list(color), font=font, glow=glow))

    def light(self, x, y, z, reach, brightness=1.0, color=(255, 226, 184)):
        """Lamp in Roblox (PointLight without shadows), reach in metres (at most 16). The web page has none."""
        self.lights.append(dict(pos=[round(x, 2), round(y, 2), round(z, 2)], reach=reach, brightness=brightness, color=list(color)))

    def solid(self, x0, x1, y0, y1, z0, z1):
        """Invisible box in Roblox for what collision.mjs doesn't make: ceilings, or people jump out over the walls."""
        self.solids.append([round(v, 2) for v in (x0, x1, y0, y1, z0, z1)])

    def tree(self, kind, x, y, z, scale=1.0):
        """One of the finished tree meshes, foot at x, y, z: Magnolia (4.6-5.2 m), Slim (4.6), Clipped (4.3), Olive (3-3.6), Cloud (2.3), BareRed (3.6), BareTall (6.5)."""
        assert kind in ("Magnolia", "Slim", "Clipped", "Olive", "Cloud", "BareRed", "BareTall"), kind
        self.trees.append([kind, round(x, 2), round(y, 2), round(z, 2), round(scale, 2)])

    def count(self):
        return sum(len(v) for v in self.tris.values())

    def export(self, out=None):
        out = out or OUT; os.makedirs(out, exist_ok=True)
        nodes, meshes, acc, views, blob, objs, mats = [], [], [], [], bytearray(), [], []
        def put(arr, target, kind, comp, **kw):
            while len(blob) % 4: blob.append(0)
            views.append(dict(buffer=0, byteOffset=len(blob), byteLength=arr.nbytes, target=target)); blob.extend(arr.tobytes())
            acc.append(dict(bufferView=len(views) - 1, componentType=comp, count=len(arr) if arr.ndim > 1 else arr.size, type=kind, **kw)); return len(acc) - 1
        for key, spec in self.mats.items():
            if not self.tris.get(key): continue
            T = np.array(self.tris[key], dtype=np.float64)
            nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(nrm, axis=1); T, nrm = T[A > 1e-6], nrm[A > 1e-6]; A = A[A > 1e-6]
            N = np.repeat((nrm / A[:, None])[:, None, :], 3, axis=1)
            if self.smooth[key]: N = _smooth(T, nrm, N, cos(radians(self.smooth[key])))
            lin = [((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3294.6 for c in spec["color"]]
            mats.append(dict(name=key, pbrMetallicRoughness=dict(baseColorFactor=lin + [1 - spec["transparency"]], metallicFactor=0, roughnessFactor=.8)))
            for i, ix in enumerate(_split(T.mean(1), MAX_TRIS), 1):
                P = T[ix].reshape(-1, 3); Q = N[ix].reshape(-1, 3)
                k = np.round(np.hstack([P * 1000, Q * 100])).astype(np.int64)
                _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
                lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
                V = (P[first] - c).astype(np.float32); label = f"{self.name}_{key}_{i}"
                a = put(V, 34962, "VEC3", 5126, min=V.min(0).tolist(), max=V.max(0).tolist()); b = put(Q[first].astype(np.float32), 34962, "VEC3", 5126)
                idx = inv.astype(np.uint32); j = put(idx, 34963, "SCALAR", 5125)
                meshes.append(dict(name=label, primitives=[dict(attributes=dict(POSITION=a, NORMAL=b), indices=j, material=len(mats) - 1)]))
                nodes.append(dict(name=label, mesh=len(meshes) - 1, translation=c.tolist()))
                objs.append(dict(name=label, key=key, min=[round(float(v), 4) for v in lo], max=[round(float(v), 4) for v in hi], triangles=len(ix)))
        g = dict(asset=dict(version="2.0", generator="ifm kit"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob) + (-len(blob) % 4))])
        blob.extend(b"\0" * (-len(blob) % 4)); js = json.dumps(g, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
        with open(os.path.join(out, self.name + ".glb"), "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob))
        json.dump(dict(name=self.name, materials={k: v for k, v in self.mats.items() if self.tris.get(k)}, objects=objs, colliders=self.colliders, signs=self.signs, trees=self.trees, **(dict(lights=self.lights) if self.lights else {}), **(dict(solids=self.solids) if self.solids else {})), open(os.path.join(out, self.name + ".json"), "w"))
        big = [o for o in objs if max(b - a for a, b in zip(o["min"], o["max"])) > 550]
        assert not big, f"over Roblox's 2048-stud limit: {[o['name'] for o in big]}"
        print(f"{self.name}: {self.count()} triangles in {len(objs)} meshes; " + ", ".join(f"{k} {len(v)}" for k, v in self.tris.items()))


def _offset_open(r, d):
    out = []
    for i, b in enumerate(r):
        u = _unit(r[i - 1], b) if i else _unit(b, r[1]); v = _unit(b, r[i + 1]) if i < len(r) - 1 else u
        n1, n2 = (u[1], -u[0]), (v[1], -v[0]); k = max(1 + n1[0] * n2[0] + n1[1] * n2[1], .25)
        out.append((b[0] + d * (n1[0] + n2[0]) / k, b[1] + d * (n1[1] + n2[1]) / k))
    return out


def _split(c, limit):
    """Cut a triangle set into compact pieces (longest axis first) so that the engine can cull and stream them."""
    todo, done = [np.arange(len(c))], []
    while todo:
        ix = todo.pop()
        size = np.ptp(c[ix], axis=0)
        if len(ix) <= limit and size.max() < 515: done.append(ix); continue
        ax = int(size.argmax())
        if len(ix) <= limit * .5:                                        # only too long: halve the ground, not the triangle count, which needs fewer pieces
            left = c[ix, ax] < c[ix, ax].min() + size[ax] / 2; todo += [ix[~left], ix[left]]; continue
        o = ix[np.argsort(c[ix, ax], kind="stable")]; todo += [o[len(o) // 2:], o[:len(o) // 2]]
    return done


def _smooth(T, nrm, N, limit):
    P = np.round(T.reshape(-1, 3) * 1000).astype(np.int64)
    _, inv = np.unique(P, axis=0, return_inverse=True); inv = inv.reshape(-1); order = np.argsort(inv); cuts = np.flatnonzero(np.diff(inv[order])) + 1
    face = np.repeat(np.arange(len(T)), 3); unit = N[:, 0]; out = N.reshape(-1, 3).copy()
    for g in np.split(order, cuts):
        f = face[g]; U = unit[f]; w = (U @ U.T) >= limit; s = w @ nrm[f]; L = np.linalg.norm(s, axis=1, keepdims=True); out[g] = np.where(L > 1e-9, s / np.maximum(L, 1e-9), U)
    return out.reshape(-1, 3, 3)


def footprints():
    """Building rings traced from the architects' plan (campus frame v2)."""
    p = os.path.join(ROOT, "assets/models/footprints.json")
    return {k: ccw(v) for k, v in json.load(open(p)).items()}
