"""Levels shared by every model (campus frame v2, metres, Y = 0 plaza deck, +83.90 m above sea level).

ring_level(x, z)  surface of the campus-side carriageway of the ring road at the point nearest to x, z.
base(x, z)        where walls facing the road should end: a little below the road there.
Measured from Street View capture altitudes and solved cameras (notes west, sw-west, sw-east, ne, east): +-1 m."""
from math import hypot
RING = [(-514.6, -36.3), (-514.6, 139.9), (-505.6, 159.6), (-501.2, 163.1), (-476.8, 169.2), (9.8, 169.2), (136.8, 168), (190.6, 161.6), (228.1, 155.5), (337.5, 122), (387, 83.6), (413.4, 48.5), (433.1, 16.4), (456.8, -13.9),
        (478.5, -60.1), (504.2, -100.5), (506.5, -118.7), (502.7, -140.3), (500.6, -144), (484.9, -159.4), (461.4, -166.5), (438.2, -162.3), (416, -156.2), (375, -142.2), (302.6, -127.6), (232.8, -135.1), (223.9, -143), (193.1, -151.1),
        (142.4, -168.5), (95.8, -172.4), (-415.2, -168.8), (-433.8, -160.2), (-459.6, -135.8), (-497.2, -95.4), (-506.5, -80.6)]
LEVELS = [(-496, -27, -5.5), (-497, 26, -6), (-499, 100, -8), (-500, 142, -9.5), (-470, 161, -10.2), (-425, 160, -10.7), (-400, 160, -10.4), (-300, 160, -8.6), (-230, 160, -7.1), (-180, 160, -6.9), (0, 160, -6.9), (278, 142, -6.9), (324, 128, -9.4),
          (371, 101, -13.4), (399, 71, -16.4), (427, 27, -17), (445, 0, -17), (462, -29, -17.1), (501, -95, -19.7), (499, -152, -23.2), (428, -159, -21.3), (358, -138, -15), (268, -133, -7.5), (230, -140, -6.9), (100, -172, -6.9), (-75, -170, -6.9),
          (-130, -170, -7.8), (-205, -170, -9), (-298, -170, -9), (-345, -170, -6), (-388, -172, -3), (-424, -159, -2), (-464, -119, -1), (-490, -78, 0)]


def _along(x, z):
    best, s0 = (1e9, 0), 0.0
    for a, b in zip(RING, RING[1:] + RING[:1]):
        L = hypot(b[0] - a[0], b[1] - a[1]); t = max(0, min(1, ((x - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / L ** 2))
        d = hypot(a[0] + t * (b[0] - a[0]) - x, a[1] + t * (b[1] - a[1]) - z)
        if d < best[0]: best = (d, s0 + t * L)
        s0 += L
    return best[1], s0


_K = sorted((_along(x, z)[0], y) for x, z, y in LEVELS); _T = _along(0, 0)[1]


def ring_level(x, z):
    s, _ = _along(x, z); K = [(_K[-1][0] - _T, _K[-1][1])] + _K + [(_K[0][0] + _T, _K[0][1])]
    for (a, u), (b, v) in zip(K, K[1:]):
        if a <= s <= b:
            t = (s - a) / (b - a or 1); return u + (v - u) * t
    return -6.9


def base(x, z, below=1.0):
    return ring_level(x, z) - below


if __name__ == "__main__":
    for x, z, y in LEVELS: print(x, z, y, round(ring_level(x, z), 1))
