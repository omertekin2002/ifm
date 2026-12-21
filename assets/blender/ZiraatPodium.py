"""Ziraat podium. Dimensions in the traced campus frame until the final translation."""

import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from ifc import *
from bank import finish, mix

origin = (-83.5, 67)
material("Glass", "Glass", [102, 131, 145], 0.2)
material("Screen", "Glass", [66, 75, 81], 0.09)
material("Bronze", "Metal", [128, 116, 105], 0.1)
material("Frame", "Metal", [123, 117, 108], 0.08)
material("Seal", "Metal", [54, 61, 65], 0.06)
material("Soffit", "Metal", [191, 192, 185], 0.09)
material("Terrace", "Limestone", [195, 185, 168])
material("Planting", "Slate", [81, 106, 68])


def wing(x, z, w, d, nx, nz, delta):
    r = 8

    def outline(e):
        return rounded(w + 2 * e, d + 2 * e, r + e, x, z, 8)

    # The lobby transoms return around the corners with the storefront.
    slab("Glass", outline(-0.5), -6.78, 16.3)
    for y in (-3.4, -0.11, 3.19, 6.31, 9.43, 12.55):
        slab("Frame", outline(-0.03), y - 0.11, y + 0.18)
    slab("Frame", outline(0.65), 15.75, 16.37)
    slab("Seal", outline(0.78), 16.17, 16.43)
    slab("Soffit", outline(0.95), 16.29, 16.57)
    profile = [(16.48, 0), (20.8, 0.77), (25.1, 1.15), (29.4, 1.15), (33.7, 0.77), (38, 0)]
    loft("Screen", [(y + 0.08, outline(e - 0.38)) for y, e in profile])
    for y, e in profile[1:-1]:
        slab("Frame", outline(e + 0.28), y - 0.13, y + 0.13)
    slab("Soffit", outline(1.04), 37.85 + delta, 38.47 + delta)
    slab("Terrace", outline(-0.9), 38.35 + delta, 38.62 + delta)

    for side in range(4):
        width, depth, bays = (w, d, nx) if side % 2 == 0 else (d, w, nz)
        arc = r * pi / 4
        straight = width - 2 * r
        pitch = (straight + 2 * arc) / bays

        def at(u, e):
            # Chainage runs from the middle of one corner to the next.
            t = u - arc - straight / 2
            a = max(-straight / 2, min(straight / 2, t))
            angle = (t - a) / r
            return rotate(
                (a + (r + e) * sin(angle), depth / 2 - r + (r + e) * cos(angle)), side * pi / 2, (x, z)
            )

        def bar(u, width, inner, outer):
            return [
                at(u + du, offset)
                for du, offset in (
                    (-width / 2, inner),
                    (width / 2, inner),
                    (width / 2, outer),
                    (-width / 2, outer),
                )
            ]

        for i in range(bays):
            u = i * pitch
            slab("Frame", bar(u, 1.44, -0.65, 0.02), -6.83, 16)
            for s in (-1, 1):
                slab("Frame", bar(u + s * 0.33, 0.52, -0.12, 0.42), -6.73, 15.94)
            for j in (1, 2, 3):
                slab("Seal", bar(u + j * pitch / 4, 0.092, -0.57, -0.33), -6.63, 15.59)

            # The springing is high and the straight head runs between
            # two quarter circles. Use the same curved plan for corner bays.
            arch = []
            for s in (-1, 1):
                for k in range(6) if s < 0 else reversed(range(6)):
                    a = pi * k / 10
                    station = u + pitch / 2 + s * (pitch / 2 - 2.75 + 2.09 * cos(a))
                    arch.append((station, 13.21 + 2.09 * sin(a)))
            verts = [
                (*at(v, e), h)
                for v, b in arch
                for e, h in ((-0.51, b), (0.26, b), (0.26, 15.89), (-0.51, 15.89))
            ]
            n = len(verts)
            faces = [(0, 1, 2, 3), tuple(range(n - 4, n))]
            for j in range(0, n - 4, 4):
                for k in range(4):
                    a = j + k
                    b = j + (k + 1) % 4
                    faces.append((a, b, b + 4, a + 4))
            solid("Frame", verts, faces)
            # One deep rib and one secondary rib frame eight slim blades.
            for k in range(10):
                thick, reach = (0.49, 0.83) if k == 0 else ((0.26, 0.55) if k == 5 else (0.13, 0.43))
                loft(
                    "Bronze",
                    [(h, bar(u + k * pitch / 10, thick, e - 0.43, e + reach)) for h, e in profile],
                )
            slab("Seal", ring(8, 0.135, *at(u + pitch / 2, 0.37)), 15.66, 15.81)


# Footings at the road. Stop at the tower foundations, whose undersides
# also sit at -7, so the combined model has no coincident bottom faces.
slab("Frame", rounded(42.65, 31.5, 8.1, -115.68, 95.8, 8), -7, -6.47)
slab("Frame", rounded(28.32, 40.24, 8.1, -17.4, 87.25, 8), -7, -6.47)
wing(-115.68, 63.3, 42.4, 96.4, 4, 9, 0)
wing(-37.65, 87.25, 68.6, 40, 7, 4, 0.06)


# The -Z branch door, one bay west of the corner. Leave all signs blank.
def doors(x, z, count):
    for j in range(count):
        center = x + (j - (count - 1) / 2) * 3.8
        box("Screen", center, z, 3.57, 0.53, -0.17, 3.42)
        for u in (-1.69, 0, 1.69):
            box("Frame", center + u, z - 0.34, 0.13, 0.24, -0.13, 3.37)
        for u in (-0.22, 0.22):
            box("Soffit", center + u, z - 0.52, 0.067, 0.17, 0.85, 1.86)
        box("Frame", center, z - 0.23, 3.61, 0.7, 3.19, 3.55)


doors(-106, 15.16, 1)
box("Glass", -83.21, 87.89, 24.21, 29.04, -6.94, 37.84)
for side, z in ((-1, 73.37), (1, 102.41)):
    for i in range(-5, 6):
        box("Seal", -83.21 + 2.28 * i, z + side * 0.08, 0.114, 0.28, -6.8, 32.1)
    for i in range(-2, 14):
        box("Frame", -83.21, z + side * 0.11, 24.6, 0.36, 2.3 * i - 0.103, 2.3 * i + 0.103)
    box("Soffit", -83.21, z + side * 0.34, 24.48, 0.85, 31.8, 37.58)
    for i in range(-5, 6):
        box("Frame", -83.21 + 2.25 * i, z + side * 0.8, 0.064, 0.14, 31.86, 37.54)
doors(-83.21, 73, 3)
box("Glass", -83.21, 88.1, 23.36, 28.93, 37.72, 38.12)
for i in range(-5, 6):
    box("Frame", -83.21 + 2.2 * i, 88.1, 0.17, 29, 38.02, 38.35)


# Sweep a single tangent roof ribbon from B's east edge into A's north
# edge. The canopy is a concave infill, with a coffer above the entrance.
def curve(t, e=0):
    p = [(-93.44 - e, 43), (-93.44 - e, 63.4 + e), (-87, 66.21 + e), (-61, 66.21 + e)]
    for _ in range(3):
        p = [mix(a, b, t) for a, b in zip(p, p[1:])]
    return p[0]


front = [curve(i / 24) for i in range(25)]
slab("Soffit", front + [(-64, 74.7), (-95.2, 74.7), (-95.2, 42.45)], 37.67, 38.34)
slab(
    "Frame",
    [curve(i / 24, -0.14) for i in range(1, 25)]
    + [curve(i / 24, 0.69) for i in reversed(range(1, 25))],
    37.57,
    38.22,
)
for i in range(1, 23):
    a = curve(i / 24, 0.83)
    b = (-94.7, min(73.6, a[1] + (a[0] + 95) * 2)) if i < 10 else (a[0], 73.87)
    beam("Frame", (*a, 37.64), (*b, 37.64), 0.069, 0.08)
slab(
    "Seal",
    [(-92, 60), (-91.35, 59.6), (-79, 70.76), (-79.45, 71.4), (-91.1, 71.4), (-92, 70.44)],
    37.45,
    37.86,
)
for z in (67.5, 69.54, 71.57):
    beam("Frame", (-93.1, z, 37.60), (-70, z, 37.60), 0.069, 0.11)
for j in range(5):
    for k in range(j + 1):
        box("Glass", -90.74 + k * 1.98, 61.99 + j * 1.95, 1.59, 1.54, 37.32, 37.53)
slab("Planting", rounded(10.7, 19, 4.1, -21, 87), 38.44, 39.03)
slab("Soffit", rounded(7, 15.6, 3, -21, 87), 38.87, 39.31)
slab("Glass", rounded(6.45, 15.05, 2.8, -21, 87), 39.23, 39.49)
slab("Planting", rounded(22, 6.3, 2, -115, 95), 38.38, 39.07)
# Roof garden beyond B and parallel planting beds east of A.
for j in range(3):
    slab("Planting", rounded(4.6, 9.8, 1.1, -124 + j * 8.2, 84.7), 38.48, 39.11)
for z in (71.7, 102.9):
    slab("Planting", rounded(22, 2.78, 1.1, -21, z), 38.57, 39.22)
# Low parapet rails follow the roof terrace. Each rail is a hollow
# closed solid, keeping the roof paving visible inside.
for x, z, w, d in ((-115.68, 63.3, 42.4, 96.4), (-37.65, 87.25, 68.6, 40)):
    outer = rounded(w - 0.81, d - 0.81, 7.595, x, z, 8)
    inner = rounded(w - 1.47, d - 1.47, 7.265, x, z, 8)
    contours = [(outer, 38.39), (outer, 39.29), (inner, 39.29), (inner, 38.39)]
    n = len(outer)
    vs = [(u, v, y) for ring_pts, y in contours for u, v in ring_pts]
    faces = []
    for i in range(n):
        for j in range(4):
            a, b = j * n, ((j + 1) % 4) * n
            k = (i + 1) % n
            faces.append((a + i, a + k, b + k, b + i))
    solid("Soffit", vs, faces)
for key, items in parts.items():
    for i, (vs, fs) in enumerate(items):
        items[i] = ([(x - origin[0], z - origin[1], y) for x, z, y in vs], fs)
finish(
    "ZiraatPodium",
    origin,
    "Long B wing at -X. The blank atrium fascia faces -Z at world (-83.21, 34.69, 72.605).",
)
