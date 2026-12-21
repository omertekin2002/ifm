"""VakıfBank shafts. The roof halls and podiums belong to Blocks.luau."""

from ifc import *
from bank import finish, mix


def tower(name, origin, h, rows, floors):
    material("Glass", "Glass", [85, 129, 148], 0.17)
    material("ShadowGlass", "Glass", [31, 54, 69], 0.12)
    material("SmokeGlass", "Glass", [52, 82, 96], 0.14)
    material("Frame", "Metal", [43, 56, 65], 0.06)
    material("Mullion", "Metal", [54, 78, 90], 0.08)
    material("Roof", "Concrete", [155, 155, 149])
    base, top = 15, h - 0.36

    def section(j):
        f = j / rows
        radius = 20.65 + (5.85 if f >= 0.5 else 0.32) * (2 * f - 1) ** 2
        turn = pi / 8 - (rows - j) * pi / 21
        y = base + (top - base) * f
        return [
            (*rotate((radius * (0.848 if i % 2 else 1), 0), turn + i * pi / 8), y) for i in range(16)
        ]

    def radial(p, e):
        x, z, y = p
        k = 1 + e / hypot(x, z)
        return (k * x, k * z, y)

    def facet(key, a, b, c):
        # Back each triangle separately. The reveals expose the dark core
        # between facets and avoid a second skin coincident with the core.
        center = mix(mix(a, b, 0.5), c, 1 / 3)
        corners = [mix(p, center, 0.009) for p in (a, b, c)]
        solid(
            key,
            [radial(p, e) for e in (0, -0.38) for p in corners],
            [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)],
        )
        for k in range(1, floors):
            u = radial(mix(a, c, k / floors), 0.046)
            v = radial(mix(b, c, k / floors), 0.046)
            beam("Mullion", mix(u, v, 0.14 / dist(u, v)), mix(v, u, 0.14 / dist(u, v)), 0.11, 0.075)
        for k in range(1, 5):
            u = radial(mix(mix(a, b, k / 5), c, 0.004), 0.06)
            v = radial(mix(mix(a, c, k / 5), b, 0.004), 0.06)
            beam("Mullion", u, v, 0.07, 0.09)

    rings = [section(j) for j in range(rows + 1)]
    # Reverse the winding so ifc.loft splits the core along the same
    # diagonal as the two independently coloured glass triangles.
    loft("Frame", [(r[0][2], [radial(v, -0.19)[:2] for v in reversed(r)]) for r in rings], True)
    for j, (lower, upper) in enumerate(zip(rings, rings[1:])):
        for i, ((a, b), (c, d)) in enumerate(zip(edges(lower), edges(upper))):

            def glass(row):
                if i % 2:
                    return "SmokeGlass" if row % 2 else "ShadowGlass"
                return "Glass" if row % 2 else "SmokeGlass"

            facet(glass(j), b, a, c)
            facet(glass(j + 1), c, d, b)
            for v in (c, upper[i - 1]):
                start = mix(a, v, 0.003) if not j else a
                beam("Frame", radial(start, 0.065), radial(v, 0.065), 0.18, 0.19)
    # Flat star parapet. No antenna or projecting crown structure.
    slab("Frame", [radial(v, 0.07)[:2] for v in rings[-1]], top - 0.09, h - 0.11)
    slab("Roof", [radial(v, -0.38)[:2] for v in rings[-1]], top + 0.07, h)
    finish(
        name,
        origin,
        "Shaft starts at Y=15. The first two star points of the crown flank +X at 22.5 degrees.",
    )
