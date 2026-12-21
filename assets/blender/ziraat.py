"""The two rounded halves of each tower step past one another at mid-depth."""

from ifc import *
from bank import finish, mix


def tower(name, origin, h, floors):
    material("Glass", "Glass", [104, 136, 158], 0.2)
    material("Louvers", "Metal", [165, 167, 166], 0.15)
    material("Spandrel", "Metal", [58, 72, 81], 0.08)
    material("Trim", "Metal", [196, 199, 198], 0.13)
    material("Roof", "Concrete", [144, 148, 150])
    roof = h - 5.6
    pitch = roof / floors
    seg = 7

    def dims(y):
        f = min(1, max(y, 0) / roof)
        return 16.98 + 3.27 * f**1.5, 28.25 + 3.75 * f**1.48, 9.2 + 2.5 * f, 0.76 + 0.85 * f**2

    def half(y, e=0):
        # From the step on +X around the +Z end to the step on -X.
        # The opposite half is related by a half-turn in plan.
        x, z, r, dx = dims(y)
        return (
            [(x + dx + e, 0.04)]
            + rounded(2 * x + 2 * e, 2 * z + 2 * e, r + e, dx, 0, seg)[: 2 * (seg + 1)]
            + [(-x + dx - e, 0.04)]
        )

    def turn(points, s):
        return [(x * s, z * s) for x, z in points]

    def shape(y, e=0):
        side = half(y, e)
        side[0] = (side[0][0], -0.8 * e)
        side[-1] = (side[-1][0], 0.8 * e)
        return side + turn(side, -1)

    levels = [-7] + [i * pitch for i in range(floors + 1)]
    loft("Glass", [(y, shape(y)) for y in levels])
    for y in levels[1:]:
        slab("Spandrel", shape(y, 0.125), y - 0.68, y - 0.13)
        for s in (-1, 1):
            for z, reach in ((y - 0.92, 0.59), (y - 0.29, 0.79)):
                # The final straight stretches are flush curtain wall.
                p = half(z, reach)[:-1]
                p[-1] = (p[-1][0] + reach - 0.18, p[-1][1])
                slab("Louvers", turn(p, s), z, z + 0.19)
    for s in (-1, 1):

        def trim(y):
            x, z, r, dx = dims(y)
            return rect(2 * dx + 1.42, 0.51, s * (x + 0.54), 0)

        runs = [-7, 0] + [roof * i / 8 for i in range(1, 9)]
        loft("Trim", [(min(roof - 0.085, max(-6.89, y)), trim(y)) for y in runs])
        for y, t in zip(runs, runs[1:]):
            p, q = turn(half(y, 0.081), s), turn(half(t, 0.081), s)
            for (a, b), (c, d) in zip(edges(p), edges(q)):
                if a == p[-1]:
                    continue
                n = max(1, round(dist(a, b) / 1.68))
                for k in range(n):
                    if k == 0 and a == p[0]:
                        continue
                    beam(
                        "Spandrel",
                        (*mix(a, b, k / n), y + 0.05),
                        (*mix(c, d, k / n), t - 0.05),
                        0.081 if y >= 0 else 0.5,
                        0.12 if y >= 0 else 0.58,
                    )
        for floor in (round(floors * 0.65), floors - 2):
            y = floor * pitch
            x, z, r, dx = dims(y)
            for k in (-1, 1):
                u = s * dx + k * (x - r) * 0.53
                w = (x - r) * 0.86
                box("Spandrel", u, s * (z + 0.16), w, 0.26, y + 0.37, y + pitch - 1.13)
                for j in range(5):
                    b = y + 0.49 + j * 0.56
                    box("Louvers", u, s * (z + 0.34), w + 0.13, 0.25, b, b + 0.17)
            box("Spandrel", s * (x + dx + 0.135), s * 12, 0.24, 10.3, y + 0.34, y + pitch - 1.05)
            for j in range(5):
                b = y + 0.49 + j * 0.56
                box("Louvers", s * (x + dx + 0.24), s * 12, 0.4, 10, b, b + 0.18)
    # The crown falls toward the joint between the two halves. Wrap
    # each sloping rim as a closed ring, leaving a recessed roof terrace.
    for s in (-1, 1):
        outside = turn(half(h, 0.88), s)
        inside = turn(half(h, -0.68), s)
        n = len(outside)
        verts = [
            (x, z, h - 2.4 + 2.4 * abs(z) / (dims(h)[1] + 0.88) if high else roof - 0.07)
            for high in (False, True)
            for x, z in outside + inside
        ]
        faces = []
        for i in range(n - 1):
            for a, b in ((0, n), (n, 3 * n), (3 * n, 2 * n), (2 * n, 0)):
                faces.append((a + i, a + i + 1, b + i + 1, b + i))
        faces.extend((i, n + i, 3 * n + i, 2 * n + i) for i in (0, n - 1))
        solid("Trim", verts, faces)
    for s in (-1, 1):
        x, z, r, dx = dims(h)
        box("Trim", s * x, 0, 2 * dx + 1.66, 0.31, roof - 0.31, h - 2.3)
    slab("Roof", shape(h, 0.18), roof - 0.11, roof + 0.45)
    box("Spandrel", 0, 0, 17, 39, roof + 0.28, roof + 1.45, 2)
    for j in (-1, 0, 1):
        box("Roof", 0, 11.4 * j, 14, 9.6, roof + 1.3, roof + 2, 1.5)
    finish(
        name,
        origin,
        "On -X, the paired blades end at the central vertical trim. Glass toward +Z is flush. Reverse on +X.",
    )
