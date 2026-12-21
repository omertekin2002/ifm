"""Halkbank. Local longitudinal distances increase toward the gateway."""

from ifc import *
from bank import finish


def tower(name, origin, h, sign, packs):
    material("Glass", "Glass", [65, 105, 144], 0.19)
    material("GateGlass", "Glass", [52, 87, 129], 0.18)
    material("ShadowGlass", "Glass", [26, 44, 59], 0.08)
    material("Frame", "Metal", [92, 88, 84], 0.08)
    material("Mullion", "Metal", [43, 56, 67], 0.1)
    material("Stone", "Limestone", [211, 202, 184])
    material("Fins", "Metal", [198, 189, 171], 0.09)
    material("Roof", "Concrete", [150, 146, 135])

    def block(key, x, z, w, d, lo, hi):
        box(key, x, sign * z, w, d, lo, hi)

    width = 35.4
    front, back, outer = -22, 16.4, 28.5
    depth, center = back - front, (front + back) / 2
    cap, roof = h - 7.45, h - 9.5

    def wall(key, side, u, offset, span, thick, y, t):
        if side:
            block(key, side * (width / 2 + offset), center + u, thick, span, y, t)
        else:
            block(key, u, front - offset, span, thick, y, t)

    # The shaft is inset from the street arcade of the separate podium.
    block("ShadowGlass", 0, center, width - 1, depth - 0.6, -6.8, 32.67)
    for side in (-1, 0, 1):
        span = depth if side else width
        for i in range(9):
            wall(
                "Stone",
                side,
                (span - 1.6) * (i / 8 - 0.5),
                -0.25,
                0.81,
                0.85,
                -6.95 + 0.07 * abs(side),
                32.59 - 0.07 * abs(side),
            )
        for y in (-1, 4, 9, 14, 19, 24, 29):
            wall(
                "Frame",
                side,
                0,
                -0.22,
                span - 0.7,
                0.68,
                y + 0.07 * abs(side),
                y + 0.42 - 0.07 * abs(side),
            )

    def gap(y, t):
        block("ShadowGlass", 0, center + 0.96, width - 4.4, depth - 2, y - 0.4, t + 0.3)
        block("Frame", 0, center, width + 0.93, depth + 0.97, y - 0.73, y + 0.22)
        block("Mullion", 0, center, width + 1.41, depth + 1.37, t - 0.34, t + 0.28)
        for side in (-1, 0, 1):
            span = depth - 1.5 if side else width - 2.8
            n = round(span / 1.49)
            for i in range(n):
                wall("Fins", side, span * ((i + 0.5) / n - 0.5), -1.30, 0.34, 0.93, y + 0.15, t - 0.21)
            wall(
                "Mullion",
                side,
                0,
                -1.96,
                span - 0.55,
                0.38,
                (y + t) / 2 + 0.07 * abs(side),
                (y + t) / 2 + 0.19 + 0.07 * abs(side),
            )

    # One giant-order bay spans two ordinary office floors.
    start, clearance = 36.1, 7.65
    rise = (roof - start - (packs - 1) * clearance) / packs
    gap(32.69, start)
    for k in range(packs):
        y = start + k * (rise + clearance)
        t = y + rise
        block("Glass", 0, center, width, depth, y, t)
        for side in (-1, 0, 1):
            span, bays = (depth, 8) if side else (width, 7)
            pitch = span / bays
            for i in range(1, bays * 3):
                major = i % 3 == 0
                wall(
                    "Frame" if major else "Mullion",
                    side,
                    i * pitch / 3 - span / 2,
                    0.24 if major else 0.065,
                    1.02 if major else 0.09,
                    0.61 if major else 0.21,
                    y - 0.1,
                    t + 0.1,
                )
            for i in range(1, 12):
                major = i % 4 == 0
                mid = y + i * rise / 12
                w = 1.23 if major else 0.11
                wall(
                    "Frame" if major else "Mullion",
                    side,
                    0,
                    0.31 if major else 0.057,
                    span + (0.55 if side else 1.03) if major else span - 0.36,
                    0.84 if major else 0.15,
                    mid - w / 2 + 0.06 * abs(side),
                    mid + w / 2 + 0.06 * abs(side),
                )
        for side in (-1, 1):
            block("Mullion", side * (width / 2 + 0.04), front - 0.04, 0.28, 0.28, y - 0.12, t + 0.12)
        if k < packs - 1:
            gap(t, t + clearance)

    block("Frame", 0, center, width + 0.8, depth + 0.9, roof - 0.61, roof + 0.39)
    block("Roof", 0, center, width - 0.9, depth - 0.65, roof + 0.16, roof + 0.56)
    block("Mullion", 0, center, width - 6, depth - 10, roof + 0.45, roof + 1.07)
    for j in range(3):
        block("Roof", -8 + 8 * j, center, 6.3, 18, roof + 0.9, roof + 1.86)

    # The outer gate remains uninterrupted through all the recesses.
    d = outer - back
    zc = (outer + back) / 2
    block("GateGlass", 0, zc - 0.25, 35.68, d + 0.62, -6.96, cap + 0.16)
    for s in (-1, 1):
        for z in (back + 0.23, outer - 0.43):
            block("Stone", s * 17.25, z, 1.94, 1.63, -7, cap + 0.34)
        for i in range(1, 6):
            block("Stone", s * 17.92, back + d * i / 6, 0.43, 0.36, -6.84, cap + 0.24)
        for j in range(1, round(cap / 4.3)):
            y = j * 4.3
            block("Mullion", s * 17.85, zc, 0.15, d - 0.8, y, y + 0.14)
    for j in range(-5, 6):
        block("Stone", j * 2.83, outer + 0.22, 0.35, 0.51, -6.9, cap + 0.27)
    for j in range(1, round(cap / 4.3)):
        y = j * 4.3
        block("Mullion", 0, outer + 0.09, 33, 0.17, y, y + 0.14)
    # Projecting stone reveal around the ground-floor vestibule.
    block("ShadowGlass", 0, outer + 0.59, 11.9, 0.56, -6.91, 6.6)
    for j in range(-3, 4):
        block("Mullion", j * 1.89, outer + 0.92, 0.16, 0.18, -6.85, 6.5)
    for side in (-1, 1):
        block("Stone", side * 6.16, outer + 0.67, 0.78, 1.62, -7, 6.8)
    block("Stone", 0, outer + 1.45, 13.3, 3.42, 6.46, 7.04)
    block("Stone", 0, outer - 7, 37.3, 15.2, cap, h)
    finish(
        name,
        origin,
        "Gateway with striped glass and a plain limestone cap faces "
        + ("+Z (motorway)." if sign == 1 else "-Z (outer road)."),
    )
