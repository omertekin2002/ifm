"""Piaz dining room, terrace and kitchen fittings. Local X runs along the
front, +Z faces the guest. Dimensions in metres, yaw in degrees as in kit.obb.
"""
from contextlib import contextmanager
from math import cos, pi, radians, sin, tau
from random import Random

from kit import Edge, Model, circle, fillet, obb, rect


def materials(m):
    # Chairs have their own four walk-through meshes, including the cane insert.
    m.mat("ChairWood", "Wood", (103, 67, 46), smooth=46)
    m.mat("ChairSeat", "Fabric", (230, 207, 176), smooth=48)
    m.mat("ChairRed", "Metal", (125, 28, 43), .06, smooth=44)
    m.mat("ChairTeak", "Wood", (147, 99, 65), smooth=45)
    m.mat("Walnut", "Wood", (91, 57, 39), smooth=42)
    m.mat("Marble", "Marble", (244, 238, 229), .04, smooth=42)
    m.mat("StripeA", "Marble", (234, 225, 215), .04, smooth=42)
    m.mat("StripeB", "Marble", (173, 157, 147), .04, smooth=42)
    m.mat("TableRed", "Metal", (120, 26, 41), .06, smooth=44)
    m.mat("Ivory", "Wood", (230, 211, 181), smooth=48)
    m.mat("Bench", "Fabric", (227, 207, 177), smooth=22)
    m.mat("Globe", "Neon", (255, 226, 176), smooth=52)
    m.mat("Brass", "Metal", (194, 142, 80), .16, smooth=48)
    m.mat("Copper", "Metal", (207, 123, 83), .18, smooth=48)
    m.mat("Steel", "Metal", (184, 185, 182), .15, smooth=48)
    m.mat("Black", "Metal", (40, 34, 33), .04, smooth=44)
    m.mat("ClearGlass", "Glass", (218, 233, 232), .08, .6, 40, False)
    m.mat("Canvas", "Fabric", (247, 240, 226), smooth=45)
    m.mat("Leaf", "SmoothPlastic", (81, 116, 52), smooth=34)
    m.mat("LeafDark", "SmoothPlastic", (43, 77, 39), smooth=34)
    m.mat("Terracotta", "SmoothPlastic", (165, 93, 76), smooth=42)
    m.mat("JarRed", "SmoothPlastic", (189, 59, 28), .05, smooth=62)
    m.mat("JarGreen", "SmoothPlastic", (126, 144, 46), .05, smooth=62)
    m.mat("JarYellow", "SmoothPlastic", (230, 164, 37), .05, smooth=62)
    m.mat("LitWhite", "Neon", (255, 246, 222))
    m.mat("Paper", "SmoothPlastic", (237, 219, 189))
    m.mat("Curtain", "Fabric", (249, 235, 210), 0, .35, 70, False)


@contextmanager
def _local(m, x, z, yaw, y):
    """Finish each piece in its own frame before rotating its triangles."""
    piece = Model("local")
    piece.mats = m.mats
    yield piece
    c, s = cos(radians(yaw)), sin(radians(yaw))

    def world(u, v, w):
        return x + c*u - s*w, y + v, z + s*u + c*w

    for key, triangles in piece.tris.items():
        for a, b, d in triangles:
            m.tri(key, world(*a), world(*b), world(*d))


def _pad(m, w, d, z, base):
    rim = fillet(obb(0, z, w, d), .075, 1)
    m.loft("ChairSeat", [(base, rim), (.446, rim), (.46, [(x*.95, v*.95) for x, v in rim])],
           bottom=True)


def chair_cane(m, x, z, yaw=0, y=0.0):
    with _local(m, x, z, yaw, y) as p:
        wood = "ChairWood"
        rim = fillet(obb(0, .014, .47, .434), .12, 2)
        p.prism(wood, rim, .399, .433, top=False, bottom=True)
        p.loft("ChairSeat", [(.433, rim), (.46, [(u*.92, v*.92) for u, v in rim])])
        for s in (-1, 1):
            p.tube(wood, [(s*.207, 0, .196), (s*.184, .29, .161), (s*.186, .41, .168)],
                   [.013, .016, .021], 4, False)
            p.tube(wood, [(s*.198, 0, -.24), (s*.177, .25, -.176), (s*.176, .41, -.164),
                          (s*.209, .767, -.209)], [.013, .016, .019, .014], 4)
        # Bow the rails and insert together. The two profiles meet at the posts.
        def bow(w, h):
            rim = fillet(obb(0, .71, w, h), .042, 1)
            rim.insert(6, (0, .71+h/2))
            rim.insert(2, (0, .71-h/2))
            return [(u, v, -.247 + 1.15*u*u - .11*(v-.71)) for u, v in rim]
        outer, inner = bow(.44, .22), bow(.39, .17)
        rear = [(u, v, d-.025) for u, v, d in outer]
        inside = [(u, v, d-.025) for u, v, d in inner]
        p.surface(wood, [inner, outer, rear, inside], closed_u=True, closed_v=True, flip=True)
        p.surface("ChairTeak", [[inner[i] for i in (0, 1, 2, 3, 4)],
                                [inner[i] for i in (9, 8, 7, 6, 5)]], both=True)


def chair_red(m, x, z, yaw=0, y=0.0):
    with _local(m, x, z, yaw, y) as p:
        red = "ChairRed"
        _pad(p, .468, .418, .043, .396)
        for s in (-1, 1):
            for t in (-1, 1):
                p.tube(red, [(s*.252, 0, t*.235), (s*.226, .389, t*.18)], .014, 4, False)
            p.tube(red, [(s*.226, .39, .18), (s*.264, .607, .17), (s*.267, .629, .137),
                         (s*.215, .629, -.234)], .013, 4, False)
        for v in (-.18, .18):
            p.tube(red, [(-.232, .389, v), (.232, .389, v)], .016, 4)
        for i in range(-3, 4):
            u = .072*i
            p.tube(red, [(u, .39, .18), (u, .39, -.181), (u, .438, -.209),
                         (u, .813, -.271)], .012, 3, False)
        p.tube(red, [(-.224, .812, -.271), (.224, .812, -.271)], .015, 4)


def chair_teak(m, x, z, yaw=0, y=0.0):
    with _local(m, x, z, yaw, y) as p:
        teak = "ChairTeak"
        _pad(p, .486, .453, .022, .402)
        p.block(teak, -.26, .26, .357, .402, -.208, .25, True)
        for s in (-1, 1):
            u = s*.266
            p.beam(teak, (u, .004, .254), (u, .59, .177), .041, .047)
            p.beam(teak, (u, .006, -.302), (u, .393, -.17), .044, .048)
            p.beam(teak, (u, .38, -.17), (u, .823, -.286), .044, .045)
            p.block(teak, u-.034, u+.034, .58, .62, -.249, .234, True)
        for v in (.644, .752):
            p.beam(teak, (0, v, -.17-(v-.38)*.262), (0, v+.096, -.17-(v+.096-.38)*.262),
                   .512, .027)


def table_striped(m, x, z, yaw=0, y=0.0, size=.92, legs="Walnut"):
    with _local(m, x, z, yaw, y) as p:
        # Slice the superellipse at band edges so adjacent colours share their seam.
        r = size/2
        stops = [-1, -.985, -.93, -.84, -.77, -.58, -.54, -.49, -.34, -.29,
                 -.11, -.01, .04, .24, .28, .37, .61, .66, .8, .91, .98, 1]
        sections = [(r*u, r*(1-abs(u)**5)**.2) for u in stops]
        for i, ((a, h), (b, k)) in enumerate(zip(sections, sections[1:])):
            key = "StripeB" if i in (2, 4, 6, 8, 10, 12, 14, 16, 18) else "StripeA"
            strip = [(a, -h), (b, -k), (b, k), (a, h)]
            p.flat(key, strip, .75)
            p.flat(legs, strip, .715, False)
            p.wall(key, strip[:2], .715, .75, closed=False)
            p.wall(key, strip[2:], .715, .75, closed=False)
        for s in (-1, 1):
            for t in (-1, 1):
                p.loft(legs, [(0, obb(s*r*.81, t*r*.81, .034, .034)),
                              (.715, obb(s*r*.72, t*r*.72, .059, .059))], top=False)


def table_marble(m, x, z, yaw=0, y=0.0, length=1.45, width=.9, legs="Walnut"):
    with _local(m, x, z, yaw, y) as p:
        p.prism("Marble", fillet(obb(0, 0, length, width), .052, 3), .717, .75, bottom=True)
        for s in (-1, 1):
            for t in (-1, 1):
                u, v = s*(length/2-.065), t*(width/2-.065)
                p.prism(legs, obb(u, v, .056, .056), 0, .717, top=False)
            p.block(legs, -.5*length+.07, .5*length-.07, .672, .717,
                    s*(width/2-.065)-.018, s*(width/2-.065)+.018, True)
            p.block(legs, s*(length/2-.065)-.018, s*(length/2-.065)+.018,
                    .672, .717, -.5*width+.07, .5*width-.07, True)
        for a, b in ((-.41, -.27), (-.16, .13), (.18, -.4), (.27, .21)):
            points = [(a, b), (a+.082, b+.06), (a+.097, b+.04), (a+.17, b+.14), (a+.205, b+.26)]
            p.surface("StripeB", [[(u*length, .7525, v*width+d*w) for d in (-1, 1)]
                                  for (u, v), w in zip(points, (.0008, .0034, .0017, .0028, .0006))])


def table_long(m, x, z, yaw=0, y=0.0, length=3.2, width=1.05):
    with _local(m, x, z, yaw, y) as p:
        p.loft("Walnut", [(v, obb(0, 0, length-d, width-d))
                          for v, d in ((.69, .048), (.701, .032), (.71, 0), (.744, 0), (.75, .012))], bottom=True)
        p.prism("Ivory", obb(0, 0, length-.11, width-.11), .616, .69, top=False, bottom=True)
        for s in (-1, 1):
            for t in (-1, 1):
                u, v = s*(length/2-.11), t*(width/2-.11)
                p.lathe("Ivory", u, v, [(.026, 0), (.036, .032), (.023, .069), (.036, .085),
                                        (.023, .108), (.048, .492), (.04, .516), (.055, .544),
                                        (.053, .562), (.038, .582)], 8)
                p.prism("Ivory", obb(u, v, .105, .105), .582, .62, top=False, bottom=True)


def bench(m, x, z, yaw=0, y=0.0, length=2.0):
    with _local(m, x, z, yaw, y) as p:
        a = length/2
        front = Edge((0, 0), (-1, 0))
        # A single-place module has a plain upholstered base. Longer runs
        # have enough triangles for the plinth and a rolled cushion edge.
        if length < .7:
            p.block("Bench", -a, a, 0, .46, -.31, .31)
        else:
            p.prism("Walnut", rect(-a, a, -.31, .237), 0, .32, top=False)
            p.extrude("Bench", front, 0, [(-.31, .32), (.28, .32), (.31, .365), (.31, .437),
                                          (.28, .46), (-.31, .46)], length)
        # Eight triangles per scallop, plus the rear face and two ends.
        n = max(1, int((length*60-p.count()-6)/8))
        rows = [[(-a+length*i/(2*n), v, d+(step if i%2 else 0)) for i in range(2*n+1)]
                for v, d, step in ((.46, -.15, .03), (.896, -.208, .03), (.92, -.31, 0))]
        p.surface("Bench", rows)
        p.wall("Bench", [(-a, -.31), (a, -.31)], .46, .92, closed=False)
        for i in (0, -1):
            u = rows[0][i][0]
            ends = [rows[0][i], rows[1][i], (u, .92, -.31), (u, .46, -.31)]
            p.quad("Bench", *(ends if i == 0 else ends[::-1]))


# Lighting. Each shade starts at local y=0, including the two pole fans.
def _shade(p, u, r):
    n = 12
    b = r*.91
    rows = [[(x, b*(1-cos(i*pi/7)), z) for x, z in circle(u, 0, r*sin(i*pi/7), n)]
            for i in range(1, 7)]
    p.surface("Globe", rows, closed_u=True, flip=True)
    for j in range(n):
        p.tri("Globe", (u, 0, 0), rows[0][j-1], rows[0][j])
        p.tri("Globe", (u, 2*b, 0), rows[-1][j], rows[-1][j-1])
    p.lathe("Brass", u, 0, [(.38*r, b*1.88), (.38*r, b*2), (.084*r, b*2.11)], 10)
    p.flat("Brass", circle(u, 0, .084*r, 10), b*2.11)
    return b*2.11


def globe(m, x, z, top, bottom, r=.19):
    with _local(m, x, z, 0, bottom) as p:
        start = _shade(p, 0, r)
        end = min(start+.7, top-bottom)
        if end > start:
            p.tube("Brass", [(0, start-.005, 0), (0, end, 0)], .012, 5)
        if top-bottom > end:
            p.tube("Brass", [(0, end, 0), (0, top-bottom, 0)], .005, 4, False)


def chandelier(m, x, z, yaw, top, bottom):
    with _local(m, x, z, yaw, bottom) as p:
        bar = .72
        p.tube("Brass", [(-.85, bar, 0), (.85, bar, 0)], .018, 6)
        for u in (-.82, 0, .82):
            start = _shade(p, u, .25)
            p.tube("Brass", [(u, start-.01, 0), (u, bar+.056, 0)], .014, 5)
        for s in (-1, 1):
            p.lathe("Brass", s*.82, 0, [(.014, bar+.02), (.026, bar+.04), (.009, bar+.075)], 7)
            p.flat("Brass", circle(s*.82, 0, .009, 7), bar+.075)
            p.tube("Brass", [(0, 1.06, 0), (.072*s, .868, 0), (.19*s, .758, 0),
                             (.37*s, bar, 0)], .008, 4, False)
        p.lathe("Brass", 0, 0, [(.023, bar), (.023, .951), (.045, .977), (.024, 1.0),
                                (.038, 1.06), (.014, 1.105), (.014, top-bottom)], 8)


# Kitchen and service
def pot(m, x, z, yaw=0, y=0.0):
    with _local(m, x, z, yaw, y) as p:
        p.lathe("Copper", 0, 0, [(.177, 0), (.246, .026), (.286, .086), (.304, .184),
                                 (.31, .208), (.275, .214), (.259, .252), (.192, .271),
                                 (.187, .286), (.042, .303)], 16)
        p.lathe("Brass", 0, 0, [(.276, .214), (.285, .222), (.263, .247)], 16)
        p.lathe("Brass", 0, 0, [(.052, .299), (.025, .327), (.041, .34)], 10)
        p.flat("Brass", circle(0, 0, .041, 10), .34)
        for s in (-1, 1):
            p.tube("Brass", [(s*.28, .168, -.073), (s*.342, .196, -.058),
                             (s*.342, .196, .058), (s*.28, .168, .073)], .014, 4, False)


def pans(m, x, z, yaw=0, y=0.0, length=2.4):
    with _local(m, x, z, yaw, y) as p:
        a = length/2
        p.tube("Brass", [(-a, 0, 0), (a, 0, 0)], .016, 6)
        for s in (-1, 1):
            p.beam("Brass", (s*a*.95, 0, -.07), (s*a*.95, 0, 0), .023, caps=False)
        for i in range(14):
            u = length*((i+.5)/14-.5)
            r = min(length/30, .075) * (1, .81, .56, .93, .62)[i%5]
            ladle = i%5 in (2, 4)
            h = -.197 + .038*sin(i*4) - (.067 if ladle else 0)
            p.tube("Brass", [(u, .005, 0), (u, h+.83*r, .007)], .008 if ladle else .011, 4, False)
            # Copper bowl facing out, with a rolled, golden edge.
            rings = [[(u+w, h+v*(1.27 if ladle else 1), d) for w, v in circle(0, 0, k*r, 9)]
                     for k, d in ((.68, -.038), (1, .022), (.91, .023), (.65, -.025))]
            p.surface("Copper", rings[:2], closed_u=True)
            p.surface("Brass", rings[1:3], closed_u=True)
            p.surface("Copper", rings[2:], closed_u=True)
            for j in range(1, 8):
                p.tri("Copper", rings[0][0], rings[0][j+1], rings[0][j])
                p.tri("Copper", rings[-1][0], rings[-1][j], rings[-1][j+1])


def jars(m, x, z, yaw, y, length, seed, colors=("JarRed", "JarYellow"), h=.17):
    with _local(m, x, z, yaw, y) as p:
        rng = Random(seed)
        n = max(1, int(length/(.82*h)))
        for i in range(n):
            u = length*((i+.5)/n-.5)
            v, r = h*rng.uniform(.92, 1), .336*h
            rim = circle(u, 0, r, 6)
            neck = circle(u, 0, r*.78, 6)
            p.wall(rng.choice(colors), rim, 0, v*.87)
            p.loft("Steel", [(v*.87, rim), (v, neck)])


def frames(m, x, z, yaw, y, length, height, seed):
    """Gallery with staggered pairs, larger suspended prints and oval miniatures."""
    with _local(m, x, z, yaw, y) as p:
        rng = Random(seed)
        weights = [1, 1.18, 1.65, 1.07, .89, 1.5, 1, .94, 1.78, .86, 1.16, 1]
        pitch = length/sum(weights)
        left = -length/2
        for i, w in enumerate(weights):
            u = left+w*pitch/2
            left += w*pitch
            oval = i in (4, 9)
            single = i in (2, 5, 8, 10)
            split = rng.uniform(.43, .53)
            bounds = [(0, .57)] if oval else [(0, .82)] if single else [(0, split), (split, 1)]
            for a, b in bounds:
                v = (a+b)*height/2
                rx, ry = .434*w*pitch, .433*(b-a)*height
                if single:
                    for s in (-1, 1):
                        p.beam("Walnut", (u, height*.99, 0), (u+s*rx*.65, v+ry, 0), .006, caps=False)
                shape = circle(0, 0, 1, 12) if oval else rect(-1, 1, -1, 1)
                rings = [[(u+du*rx*scale, v+dv*ry*scale, d) for du, dv in shape]
                         for scale, d in ((1, -.022), (1, .019), (.82, .019), (.79, .008), (.58, .008))]
                p.surface("Walnut", rings[:4], closed_u=True)
                p.surface("Paper", rings[3:], closed_u=True)
                key = rng.choice(("Walnut", "Black"))
                for j in range(1, len(shape)-1):
                    p.tri(key, rings[-1][0], rings[-1][j], rings[-1][j+1])


def fridge_display(m, x, z, yaw=0, y=0.0, length=1.7):
    with _local(m, x, z, yaw, y) as p:
        a = length/2
        p.block("Steel", -a, a, 0, .081, -.302, .302)
        p.block("Black", -a+.015, a-.015, .08, .089, -.286, .286)
        path = [(-a, -.3), (-a, .3), (a, .3), (a, -.3)]
        p.surface("ClearGlass", [[(u, v, d) for u, d in path] for v in (.08, .63)], both=True)
        for u, d in path:
            p.block("Steel", u-.011, u+.011, .08, .63, d-.011, d+.011)
        for u in (-a+.021, a-.021):
            for v in (.25, .43):
                p.block("Steel", u-.014, u+.014, v-.028, v-.011, -.302, .302, True)
        for v in (.25, .43, .63):
            b = .30 if v == .63 else .249
            p.prism("ClearGlass", obb(0, 0, 2*a, b*2), v-.011, v, bottom=True)
            p.block("Steel", -a, a, v-.019, v, -b, -b+.028, True)
            p.block("LitWhite", -a, a, v-.017, v, b-.017, b+.004, True)


def grill(m, x, z, yaw=0, y=0.0, length=1.4):
    with _local(m, x, z, yaw, y) as p:
        a = length/2
        p.block("Steel", -a, a, 0, .195, -.315, .315)
        p.block("Steel", -a, a, .195, .273, -.315, -.285)
        for i in range(4):
            u = length*((i+.5)/4-.5)
            p.block("Black", u-.114*length, u+.114*length, .195, .205, -.249, .253)
            p.block("Steel", u-.105*length, u+.105*length, .205, .211, -.238, .242)
            p.tube("Black", [(u, .121, .314), (u, .121, .357)], .03, 6)


def coffee_machine(m, x, z, yaw=0, y=0.0):
    with _local(m, x, z, yaw, y) as p:
        p.block("Black", -.475, .19, 0, .06, -.25, .25)
        p.block("Steel", -.46, .175, .06, .067, -.01, .24)
        p.block("Black", -.475, .19, .06, .294, -.25, -.063)
        p.block("Steel", -.475, .19, .294, .451, -.25, .21, True)
        p.block("Black", -.457, .172, .313, .407, .21, .218, True)
        for u in (-.285, 0):
            p.prism("Steel", circle(u, .107, .059, 8), .223, .294, top=False, bottom=True)
            p.beam("Black", (u, .241, .146), (u+.047, .235, .303), .026)
            for v in (-.051, 0, .051):
                p.block("Ivory", u+v-.012, u+v+.012, .344, .373, .218, .231, True)
        for u in (-.422, .138):
            p.tube("Steel", [(u, .31, .116), (u, .245, .139), (u, .124, .214)], .009, 5)
        p.block("Black", .245, .475, 0, .036, -.191, .198)
        p.block("Steel", .27, .45, .036, .285, -.161, .054)
        p.block("Black", .29, .43, .181, .271, .054, .146, True)
        p.lathe("Black", .36, -.044, [(.056, .285), (.114, .365), (.114, .526)], 9)
        p.prism("Steel", circle(.36, -.044, .115, 9), .526, .546)


def range_line(m, x, z, yaw=0, y=0.0, length=4.2):
    with _local(m, x, z, yaw, y) as p:
        a = length/2
        p.block("Black", -a, a, 0, .83, -.358, .327)
        p.block("Steel", -a, a, .83, .91, -.365, .365, True)
        n = min(8, max(2, round(length/.55)))
        for i in range(n):
            u, w = length*((i+.5)/n-.5), length/(2*n)-.007
            p.block("Steel", u-w, u+w, .094, .818, .327, .35, True)
            p.beam("Black", (u-.112, .685, .364), (u+.112, .685, .364), .032)
            p.tube("Black", [(u, .776, .348), (u, .776, .395)], .028, 5)
            if i >= n//2:
                p.block("Black", u-w+.02, u+w-.02, .91, .932, -.313, .313)
                for d in (-.155, .155):
                    p.prism("Steel", circle(u, d, .115, 8), .932, .952)
        p.loft("Black", [(2, obb(0, 0, length, .862)), (2.18, obb(0, 0, length, .862)),
                         (2.5, obb(0, -.13, length-.17, .56))], bottom=True)
        p.block("Steel", -a+.04, a-.04, 1.981, 2, -.386, .401, True)
        p.block("LitWhite", -a+.14, a-.14, 1.971, 1.981, .309, .371, True)


def oven(m, x, z, yaw=0, y=0.0):
    with _local(m, x, z, yaw, y) as p:
        p.block("Steel", -.4, .4, 0, 1.8, -.4, .333)
        p.block("Black", -.376, .248, .32, 1.726, .333, .348, True)
        p.block("Black", .27, .38, .32, 1.726, .333, .355, True)
        for v in (.61, .75, .89, 1.03, 1.17, 1.31, 1.45):
            p.block("Steel", -.305, .184, v, v+.02, .348, .367, True)
        p.block("LitWhite", -.314, .189, 1.59, 1.622, .348, .361, True)
        p.block("ClearGlass", -.319, .193, .417, 1.637, .372, .377, True)
        p.block("Steel", .208, .237, .731, 1.316, .348, .4, True)
        p.block("LitWhite", .284, .365, 1.454, 1.569, .355, .36, True)
        for v in (1.15, 1.32):
            p.tube("Steel", [(.323, v, .355), (.323, v, .386)], .033, 7)


def till(m, x, z, yaw=0, y=0.0):
    with _local(m, x, z, yaw, y) as p:
        outline = [(-.65, -.375), (-.434, -.375), (-.434, .166),
                   (.65, .166), (.65, .375), (-.65, .375)]
        p.prism("Walnut", outline, 0, 1.1)
        p.block("Walnut", -.443, .628, .815, .86, -.339, .173, True)
        # Proud stiles leave a dark groove between them below the counter lip.
        for edge, count in ((Edge((.65, .375), (-.65, .375)), 8),
                            (Edge((-.65, .375), (-.65, -.375)), 5)):
            step = edge.L/count
            p.panel("Black", edge, 0, edge.L, .089, 1.065, .002)
            for i in range(count):
                p.rib("Walnut", edge, i*step+.008, (i+1)*step-.008, .089, 1.065, 0, .014)
        p.block("Black", -.149, -.101, .86, 1.145, -.138, -.092)
        p.block("Black", -.31, .06, 1.042, 1.278, -.147, -.103, True)
        p.block("Steel", -.294, .044, 1.059, 1.26, -.15, -.147, True)


def sideboard(m, x, z, yaw=0, y=0.0, length=1.3):
    with _local(m, x, z, yaw, y) as p:
        a = length/2
        p.block("Walnut", -a+.067, a-.067, 0, .1, -.219, .219)
        p.block("Walnut", -a+.022, a-.022, .1, .908, -.251, .235, True)
        p.block("Marble", -a, a, .908, .95, -.275, .275, True)
        for i in range(3):
            u = length*(i-1)/3
            w = length/6-.022
            for low, high in ((.118, .678), (.698, .891)):
                p.block("Walnut", u-w, u+w, low, high, .235, .259, True)
                p.block("Brass", u-.072, u+.072, high-.073, high-.055, .259, .291, True)


# Terrace and planting
def plant(m, x, z, yaw=0, y=0.0, pot="Terracotta", h=2.0):
    rng = Random(f"{x:.3f}/{z:.3f}")
    with _local(m, x, z, yaw, y) as p:
        k = h/2
        profile = [(.123, 0), (.169, .054), (.207, .174), (.194, .189),
                   (.218, .204), (.218, .289), (.202, .304), (.217, .319),
                   (.21, .417), (.157, .518), (.165, .548), (.144, .548), (.135, .496)]
        p.lathe(pot, 0, 0, [(r*k, v*k) for r, v in profile], 13)
        p.flat("Walnut", circle(0, 0, .135*k, 13), .496*k)
        for i in range(12):
            a = i*2.4+rng.uniform(-.24, .24)
            c, s = cos(a), sin(a)
            reach = (.374+.042*i)*k
            high = (2.018-.069*i)*k
            root = high-rng.uniform(.54, .72)*k*(1-i*.031)
            u = min(reach*.36, .205*k)
            p.tube("LeafDark", [(.074*c*k, .48*k, .074*s*k), (u*c, root, u*s)],
                   [.013*k, .008*k], 4, False)
            blade = []
            for t, width in ((0, .009), (.18, .103), (.41, .143), (.71, .139), (.91, .081), (1, .005)):
                d = u+(reach-u)*t
                v = root+(high-root)*(2*t-t*t)-(.023+.016*i)*k*t**5
                blade.append([(d*c-s*j*width*k, v-abs(j)*width*k*.38, d*s+c*j*width*k)
                              for j in (-1, 0, 1)])
            p.surface("Leaf" if i%3 else "LeafDark", blade, both=True)


def shrub(m, x, z, yaw=0, y=0.0, length=1.0, width=.28, h=.4):
    rng = Random(f"{x:.3f}/{z:.3f}")
    with _local(m, x, z, yaw, y) as p:
        n = int(length*13)
        for i in range(n):
            u = length*((i+.5)/n-.5)
            d = width*rng.uniform(-.36, .36)
            tall = h*rng.uniform(.6, 1)
            for j in range(6):
                a = j*tau/6+rng.random()
                c, s = cos(a), sin(a)
                w = width*(.16 if j < 2 else .055)
                tip = (u+c*.117, tall*rng.uniform(.65, 1.05), d+s*.119)
                l, r = (u-s*w, 0, d+c*w), (u+s*w, 0, d-c*w)
                key = rng.choice(("Leaf", "LeafDark"))
                if j < 2:
                    l2 = (u+c*.056-s*w, tall*.57, d+s*.056+c*w)
                    r2 = (u+c*.056+s*w, tall*.57, d+s*.056-c*w)
                    p.surface(key, [[l, r], [l2, r2]], both=True)
                    l, r = l2, r2
                p.tri(key, l, r, tip)
                p.tri(key, l, tip, r)


def parasol(m, x, z, yaw=0, y=0.0, size=3.6, h=2.95):
    with _local(m, x, z, yaw, y) as p:
        r = size/2
        p.block("Black", -.47, .47, 0, .051, -.036, .036)
        p.block("Black", -.036, .036, 0, .051, -.47, .47)
        for u, d in obb(0, 0, .459, .459):
            p.prism("Steel", obb(u, d, .38, .38), 0, .089)
        p.prism("Black", circle(0, 0, .043, 8), 0, h-.016)
        p.prism("Black", circle(0, 0, .08, 8), h-.65, h-.52, bottom=True)
        for i in range(4):
            c, s = cos(i*pi/2), sin(i*pi/2)

            def cloth(t, f, hem=0):
                w = r*f
                return (w*(c*t-s), h-f*(.319+.047*(1-t*t))-.059*sin(pi*f)*(1-t*t)-hem, w*(s*t+c))

            cuts = (-1, -.92, -.38, .38, .92, 1)
            rows = [[cloth(t, f) for t in cuts] for f in (.32, .68, 1)]
            for a, b in zip(rows[0], rows[0][1:]):
                p.tri("Canvas", (0, h, 0), a, b)
                p.tri("Canvas", (0, h, 0), b, a)
            rows.append([cloth(t*.994, 1, .159-.105*abs(t)**22) for t in cuts])
            p.surface("Canvas", rows, both=True)
            corner = cloth(1, 1)
            p.beam("Black", (0, h-.023, 0), (.997*corner[0], corner[1]-.021, .997*corner[2]), .022)
            p.beam("Black", (0, h-.574, 0), (.37*corner[0], h-.14, .37*corner[2]), .023, caps=False)


def curtain(m, x, z, yaw, y0, y1, width, gather=.12):
    with _local(m, x, z, yaw, y0) as p:
        n = max(1, int(width*24)-1)
        waves = max(1, round(width*4))
        p.surface("Curtain", [[(width*(i/n-.5), v, gather*.5*cos(tau*waves*i/n))
                               for i in range(n+1)] for v in (0, y1-y0)], both=True)
