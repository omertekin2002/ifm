"""IFM trees. Blender 5.2.6 -b -t 4 --python-exit-code 1 -P trees.py -- /content/trees
All dimensions are metres. Generate cards in Blender XY, trees in Z-up, export Y-up.
No input files, add-ons beyond the bundled glTF exporter, or external Python modules.
"""

import itertools
import json
import math
import random
import struct
import sys
import zlib
from math import cos, pi, sin, tau
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V

OUT = (
    Path(sys.argv[sys.argv.index("--") + 1])
    if "--" in sys.argv
    else Path(__file__).resolve().parents[2] / "studio/uploads/trees"
)
PRE = OUT / "previews"
PRE.mkdir(parents=True, exist_ok=True)
ALBEDO = {
    "magnolia": (74, 92, 48),
    "clipped": (62, 86, 44),
    "olive": (118, 128, 96),
    "cloud": (84, 100, 52),
    "twig": (134, 84, 62),
}
R = random.Random()
u = R.uniform
Z = V((0, 0, 1))
X = V((1, 0, 0))
Y = V((0, 1, 0))
GOLD = 2.39996323


def radial(a):
    return V((cos(a), sin(a), 0))


def srgb(rgb):
    return [((max(c, 11) / 255 + 0.055) / 1.055) ** 2.4 for c in rgb] + [1]


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.render.compositor_device = "CPU"
    s.cycles.max_bounces = 0
    s.cycles.transparent_max_bounces = 128
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_light_tree = False
    s.cycles.seed = 17
    s.view_settings.view_transform = "Standard"
    s.render.dither_intensity = 0
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ["OPTIX", "CUDA"]:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
        except (TypeError, RuntimeError):
            continue
        if any(d.type == backend for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == backend
            s.cycles.device = "GPU"
            s.cycles.denoiser = "OPENIMAGEDENOISE"
            s.cycles.denoising_use_gpu = True
            break
    s.camera = link("Camera", bpy.data.cameras.new("Camera"))
    return s


def link(name, data):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def render(s, path, w, h, samples):
    s.render.resolution_x, s.render.resolution_y = w, h
    s.cycles.samples = samples
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


class Spray:
    """Geometry for an orthographic, unshadowed botanical study, one per tile."""

    def __init__(self, species):
        self.k = species
        self.v, self.c, self.f = [], [], []
        self.layer = 0
        self.base = ALBEDO[species]
        self.wood = self.base if species == "twig" else (113, 89, 49)

    def strip(self, rows):
        prev = None
        for row in rows:
            at = len(self.v)
            for p, col in row:
                self.v.append(p)
                self.c.append(srgb(col))
            if prev is not None:
                for j in range(len(row) - 1):
                    self.f.append((prev + j, prev + j + 1, at + j + 1, at + j))
            prev = at

    def stem(self, a, b, r, t, col=None, depth=0):
        n = (b - a).cross(Z).normalized()
        c = V(col or self.wood)
        self.strip(
            [
                [(p + n * radius * f + Z * depth, c * (1 + 0.16 * f)) for f in (-1, 1)]
                for p, radius in ((a, r), (b, t))
            ]
        )

    def blade(self, base, angle, size, width):
        large = self.k == "magnolia"
        d = radial(angle)
        across = d.cross(Z)
        rust = large and R.random() < 0.18
        c = V((145, 68, 27) if rust else self.base)
        if R.random() < 0.065:
            c = c.lerp(V((161, 139, 51)), 0.51)
        c *= u(0.59, 1.46)
        c += V((u(-9, 9), u(-5, 5), u(-7, 10)))
        self.layer += 0.05
        b = base + Z * self.layer
        hull = []
        ribs = []
        fold = u(-0.32, 0.32)
        curve = size * u(-0.16, 0.16)
        count = 18 if large else 10
        shine = u(0.25, 0.8)
        for j in range(count + 1):
            t = j / count
            wave = max(0.002, sin(pi * t))
            half = width * 0.5 * wave ** (0.69 if large else 0.82) * (0.8 + 0.4 * t)
            mid = (
                b + d * (size * t) + across * (curve * sin(t * pi)) + Z * (0.005 * wave)
            )
            row = []
            for f in (-1, -0.52, 0, 0.52, 1):
                lateral = half * f * (1 + 0.06 * sin(13 * t + f))
                p = (
                    mid
                    + across * lateral
                    + Z * (half * (0.18 * abs(f) + fold * f) * 0.25)
                )
                bright = 0.75 + 0.21 * t + fold * f + 0.13 * abs(f)
                if large:
                    bright += (0.76 if f == 0.52 else 0.12) * math.exp(
                        -(((t - shine) * 6) ** 2)
                    )
                row.append((p, c * (bright + u(-0.035, 0.035))))
            hull.append(row)
            ribs.append((mid, row[0][0], row[-1][0]))
        self.strip(hull)
        if self.k != "cloud":
            for j, ((p, l, r), (q, _, _)) in enumerate(itertools.pairwise(ribs)):
                w = width * (0.019 - 0.014 * j / count)
                self.stem(p, q, w, w, c * 1.42 + V((21, 13, 0)), 0.009)
                if large and j % 2 and j < 15:
                    for side in (1, 2):
                        self.stem(
                            p, ribs[j + 2][side], 0.00095, 0.00013, c * 1.17, 0.007
                        )

    def twig(self, p, a, length, r, depth):
        count = 8 if depth == 2 else 5
        side = R.choice([-1, 1])
        for j in range(count):
            a += u(-0.22, 0.22)
            q = p + radial(a) * (length / count * u(0.78, 1.22))
            self.stem(
                p, q, r * (1 - 0.78 * j / count), r * (1 - 0.78 * (j + 1) / count)
            )
            if depth and j > 0 and j < count - 1 and R.random() < 0.81:
                self.twig(
                    q,
                    a + side * u(0.4, 1.02),
                    length * u(0.27, 0.58),
                    r * 0.58,
                    depth - 1,
                )
                side *= -1
            elif j == count - 1 or R.random() < 0.32:
                self.stem(q, q + radial(a + 0.27) * 0.014, 0.004, 0.001, (154, 65, 40))
            p = q

    def grow(self):
        k = self.k
        if k == "twig":
            self.twig(V(), pi / 2 + u(-0.24, 0.24), 0.9, 0.0105, 2)
        elif k == "magnolia":
            # Two staggered whorls of leathery blades, copper reverse and new buds.
            tip = V((u(-0.07, 0.07), 0.56, 0))
            fork = tip * 0.49
            self.stem(V(), fork, 0.012, 0.009)
            self.stem(fork, tip, 0.01, 0.006)
            sign = R.choice([-1, 1])
            for center, n, offset in [(fork, 4, sign * 0.5), (tip, 8, u(-0.35, 0.35))]:
                for j in range(n):
                    a = (
                        pi / 2
                        + offset
                        + (j // 2 + 0.5) * 0.63 * (-1) ** j
                        + u(-0.22, 0.22)
                    )
                    base = center + radial(a) * u(0.025, 0.07)
                    self.stem(center, base, 0.005, 0.003)
                    self.blade(base, a, u(0.28, 0.406), u(0.096, 0.181))
            self.stem(
                tip, tip + Y * 0.11, 0.015, 0.002, (155, 124, 66), self.layer + 0.04
            )
        else:
            olive = k == "olive"
            cloud = k == "cloud"
            main = V((u(-0.07, 0.07), 0.83, 0))
            self.stem(V(), main, 0.011, 0.003)
            count = 10 if olive or cloud else 7
            for i in range(count):
                t = i / count
                p = main * (0.095 + t * 0.69)
                a = pi / 2 + (-1) ** i * (u(0.69, 1.33) - 0.39 * t)
                length = u(0.34, 0.49) * (1 - 0.34 * t)
                steps = 9 if cloud else 6 if olive else 4
                for j in range(steps):
                    a += u(-0.17, 0.17)
                    q = p + radial(a) * (length / steps)
                    self.stem(
                        p, q, 0.006 - 0.004 * j / steps, 0.005 - 0.004 * j / steps
                    )
                    for side in [-1, 1]:
                        b = a + side * u(0.32, 1.15)
                        if cloud:
                            self.blade(q, b, u(0.052, 0.117), u(0.015, 0.036))
                            self.blade(q, b + side * 0.38, u(0.045, 0.09), 0.019)
                        elif olive:
                            self.blade(q, b, u(0.109, 0.182), u(0.022, 0.041))
                        else:
                            self.blade(q, b, u(0.131, 0.21), u(0.066, 0.113))
                    p = q
                self.blade(
                    p, a, 0.103 if cloud else 0.165, 0.026 if olive or cloud else 0.082
                )

    def tile(self, i, verts, colors, faces):
        self.grow()
        scale = min(
            0.464 / max(abs(p.x) for p in self.v), 0.92 / max(p.y for p in self.v)
        )
        assert min(p.y for p in self.v) * scale > -0.024
        offset = V((i % 2 + 0.5, i // 2 + 0.04, 0))
        start = len(verts)
        verts.extend(offset + V((p.x * scale, p.y * scale, p.z * 0.08)) for p in self.v)
        colors.extend(self.c)
        faces.extend(tuple(start + j for j in face) for face in self.f)


def write_atlas(path, target):
    """Keep straight sRGB even under zero alpha, which Blender normally discards."""
    im = bpy.data.images.load(str(path))
    px = np.empty(1024 * 1024 * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(1024, 1024, 4)[::-1]
    alpha = px[:, :, 3]
    mask = alpha > 0.45
    rgb = 255 * (
        1.055
        * np.maximum(0, px[:, :, :3] / np.maximum(0.01, alpha[:, :, None])) ** (1 / 2.4)
        - 0.055
    )
    rgb *= np.array(target) / rgb[mask].mean(axis=0)
    rgb[~mask] = target
    y, x = np.where(mask)
    assert (
        min(
            (x % 512).min(),
            (y % 512).min(),
            511 - (x % 512).max(),
            511 - (y % 512).max(),
        )
        >= 7
    )
    filled = mask.copy()
    for _ in range(6):
        for axis, shift in [(0, -1), (1, 1), (0, 1), (1, -1)]:
            grow = ~filled & np.roll(filled, shift, axis)
            rgb[grow] = np.roll(rgb, shift, axis)[grow]
            filled |= grow
    data = np.dstack([rgb, 255 * mask]).round().clip(0, 255).astype("uint8")

    def chunk(key, body):
        return (
            struct.pack(">I", len(body))
            + key
            + body
            + struct.pack(">I", zlib.crc32(key + body))
        )

    rows = b"".join(b"\0" + line.tobytes() for line in data)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", 1024, 1024, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, 8))
        + chunk(b"IEND", b"")
    )
    bpy.data.images.remove(im)


def atlases():
    s = scene_setup()
    s.camera.location = (1, 1, 8)
    s.camera.data.type = "ORTHO"
    s.camera.data.ortho_scale = 2
    s.render.film_transparent = True
    s.cycles.filter_width = 0.85
    mat = bpy.data.materials.new("Study")
    nt = mat.node_tree
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Pigment"
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(attr.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], nt.nodes.get("Material Output").inputs[0])
    for k, target in ALBEDO.items():
        R.seed(k)
        verts, colors, faces = [], [], []
        for i in range(4):
            Spray(k).tile(i, verts, colors, faces)
        mesh = bpy.data.meshes.new(k)
        mesh.from_pydata(verts, [], faces)
        pigment = mesh.color_attributes.new(
            name="Pigment", type="FLOAT_COLOR", domain="POINT"
        )
        pigment.data.foreach_set("color", np.asarray(colors, dtype=np.float32).ravel())
        mesh.materials.append(mat)
        ob = link(k, mesh)
        path = OUT / (k + ".png")
        render(s, path, 1024, 1024, 4)
        write_atlas(path, target)
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(mesh)


class Tree:
    def __init__(self, name, atlas, bark, h, width, center):
        self.name, self.atlas, self.bark = name, atlas, bark
        self.h, self.width = h, width
        self.center = Z * center
        self.wood, self.faces, self.cards, self.uv, self.normals = [], [], [], [], []
        R.seed(name)

        self.segments = []

    def attached(self, p):
        # A shoot may sprout from a joint or partway along a parent branch.
        for a, b in self.segments:
            v = b - a
            f = max(0, min(1, (p - a).dot(v) / v.length_squared))
            if (a + v * f - p).length_squared < 1e-9:
                return True
        return False

    def tube(self, path, radii, n=5, rugged=0):
        """Transport a polygonal section through joints, with caps at both ends."""
        assert len(path) == len(radii)
        assert not self.segments or self.attached(path[0]) or path[0].z < 0
        self.segments.extend(itertools.pairwise(path))
        axis = X
        for i, (p, r) in enumerate(zip(path, radii)):
            tangent = (
                path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
            ).normalized()
            if abs(axis.dot(tangent)) > 0.96:
                axis = Y if abs(tangent.y) < 0.96 else Z
            b = tangent.cross(axis).normalized()
            axis = b.cross(tangent)
            idx = len(self.wood)
            for j in range(n):
                a = j * tau / n + i * rugged * 0.64
                self.wood.append(
                    p
                    + (axis * cos(a) + b * sin(a))
                    * r
                    * (1 + rugged * sin(3 * a + 0.7 * i))
                )
            if not i:
                self.faces.append(tuple(reversed(range(idx, idx + n))))
            else:
                for j in range(n):
                    f, g = idx + j, idx + (j + 1) % n
                    self.faces.append((f - n, g - n, g, f))
        self.faces.append(tuple(range(idx, idx + n)))

    def stem(self, clear, top, r, lean=0.055):
        path = [-Z * 0.3, V(), Z * 0.15, Z * (clear * 0.56) + X * u(-0.015, 0.015)]
        for i in range(6):
            path.append(
                Z * (clear + (top - clear) * i / 5)
                + radial(u(0, tau)) * lean * (i + 0.2) / 5
            )
        self.tube(
            path,
            [r * f for f in (1.33, 1.32, 1.07, 1, 0.88, 0.73, 0.58, 0.42, 0.22, 0.08)],
            8,
            0.032,
        )

        def point(t):
            i = min(4, int(t * 5))
            return path[4 + i].lerp(path[5 + i], t * 5 - i)

        return point

    def spray(self, p, d, size, count, spread, center=None, aspect=1):
        """Cross fans around the growth axis. The painted stem starts 4% above v0."""
        assert self.attached(p), (self.name, p)
        d = d.normalized()
        x = d.cross(Z if abs(d.z) < 0.94 else X).normalized()
        y = d.cross(x)
        angle = u(0, tau)
        center = self.center if center is None else center
        for i in range(count):
            a = angle + i * GOLD + u(-0.18, 0.18)
            v = (d + (x * cos(a) + y * sin(a)) * u(0.06, spread)).normalized()
            roll = angle + i * 1.39 + u(-0.39, 0.39)
            w = (x * cos(roll) + y * sin(roll)).cross(v).normalized()
            length = size * u(0.82, 1.14)
            left = w * (length * aspect * u(0.43, 0.53))
            normal = w.cross(v)
            if normal.dot(p + v * length * 0.5 - center) < 0:
                left = -left
                normal = -normal
            tile = R.randrange(4)
            for s, t in ((0, 0), (1, 0), (1, 1), (0, 1)):
                q = p + v * (length * (t - 0.049)) + left * (s * 2 - 1)
                self.cards.append(q)
                self.uv.append(((tile % 2 + s) * 0.5, (tile // 2 + t) * 0.5))
                self.normals.append(
                    ((q - center).normalized() * 0.81 + normal * 0.19).normalized()
                )

    def finish(self, root, metadata, materials):
        # Fit the envelope using positive height only. Keep the root and buried
        # extension fixed. Use one horizontal factor for a natural asymmetry.
        v = self.wood + self.cards
        span = max(max(p[j] for p in v) - min(p[j] for p in v) for j in [0, 1])
        xy = self.width / span
        z = self.h / max(p.z for p in v)
        for p in v:
            p.x *= xy
            p.y *= xy
            if p.z > 0:
                p.z *= z
        parent = link(self.name, None)
        metadata["woodColors"][self.name] = self.bark
        total = 0
        for leaves in (False, True):
            label = self.name + ("_Leaves" if leaves else "_Wood")
            coords = self.cards if leaves else self.wood
            faces = (
                [tuple(range(i, i + 4)) for i in range(0, len(coords), 4)]
                if leaves
                else self.faces
            )
            mesh = bpy.data.meshes.new(label)
            mesh.from_pydata(coords, [], faces)
            assert not mesh.validate(), label
            mesh.update()
            mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
            if leaves:
                layer = mesh.uv_layers.new(name="UVMap")
                layer.data.foreach_set("uv", np.array(self.uv, dtype="f").ravel())
                # Inverse transpose of the envelope fit above.
                mesh.normals_split_custom_set_from_vertices(
                    [
                        V((p.x / xy, p.y / xy, p.z / z)).normalized()
                        for p in self.normals
                    ]
                )
            else:
                bm = bmesh.new()
                bm.from_mesh(mesh)
                assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
                bm.free()
            key = self.atlas if leaves else self.name + "_Bark"
            if key not in materials:
                mat = bpy.data.materials.new(key)
                mat.use_backface_culling = not leaves
                mat.diffuse_color = [1] * 4 if leaves else srgb(self.bark)
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                bsdf.inputs["Base Color"].default_value = mat.diffuse_color
                bsdf.inputs["Roughness"].default_value = 0.81
                materials[key] = mat
            mesh.materials.append(materials[key])
            ob = link(label, mesh)
            ob.parent = parent
            root.setdefault(self.name, []).append(ob)
            bounds = [(p.x, p.z, -p.y) for p in coords]
            count = sum(len(f) - 2 for f in faces)
            total += count
            metadata["meshes"].append(
                {
                    "name": label,
                    "id": self.name,
                    "atlas": self.atlas if leaves else None,
                    "min": [min(k) for k in zip(*bounds)],
                    "max": [max(k) for k in zip(*bounds)],
                    "triangles": count,
                }
            )
        print(self.name, total, "scale", round(xy, 3), round(z, 3), flush=True)
        assert total <= {"cloud": 3000, "twig": 2200}.get(self.atlas, 2600), self.name


def standard(name, height, width, clear, clipped=False):
    slim = name.endswith("Slim")
    t = Tree(
        name,
        "clipped" if clipped else "magnolia",
        (123, 113, 93) if clipped else (129, 113, 91),
        height,
        width,
        (height + clear) / 2,
    )
    pt = t.stem(clear, height - 0.41, 0.077 if clipped else 0.061 if slim else 0.069)
    n = 19 if slim else 16 if clipped else 17
    phase = u(0, tau)
    for i in range(n):
        f = i / n
        a = i * GOLD + phase + u(-0.22, 0.22)
        d = radial(a)
        side = d.cross(Z)
        if clipped:
            base = pt(f**1.54 * 0.78)
            reach = (0.73 - 0.16 * f**3) * u(0.955, 1.045)
            rise = (
                0.648 + min(1, f * 1.67) * (height - clear - 1.135) + u(-0.031, 0.031)
            )
        else:
            base = pt(f**1.45 * 0.92)
            reach = (
                (width * 0.5 - 0.29)
                * (0.84 + 0.20 * sin(f * pi * 1.49) - 0.41 * f**2)
                * u(0.78, 1.09)
            )
            rise = 0.365 + f * (height - clear - 0.76) + u(-0.128, 0.128)
        tip = d * reach + Z * (clear + rise)
        fork = base.lerp(tip, 0.48) + side * u(-0.11, 0.11) - Z * u(0.015, 0.09)
        elbow = fork.lerp(tip, 0.57) + side * u(-0.09, 0.09) - Z * 0.046
        t.tube([base, fork, elbow, tip], [0.024 - 0.013 * f, 0.014, 0.009, 0.0045])
        for j in (-1, 1):
            joint = elbow if j > 0 else fork
            end = (
                joint
                + side * (j * u(0.11, 0.24))
                + d * u(0.06, 0.17)
                + Z * u(0.095, 0.28)
            )
            if clipped:
                end.z = tip.z + (0.061 if j < 0 else -0.117) + 0.055 * sin(i)
                end += side * j * 0.087
            t.tube([joint, end], [0.011, 0.004])
            t.spray(
                end,
                end - joint + Z * 0.08,
                0.418 if clipped else 0.453,
                13 if clipped else 6,
                1.65,
            )
        if not clipped:
            # Low forks are especially visible from underneath the avenue.
            if not slim:
                lateral = base.lerp(fork, 0.68)
                bud = lateral + side * (0.146 * (-1) ** i) + Z * 0.216 + d * 0.107
                t.tube([lateral, bud], [0.009, 0.003])
            else:
                bud = fork
            t.spray(bud, d * 0.47 + Z, 0.453, 6 if slim else 7, 1.72)
        t.spray(
            tip,
            d * (1 - f) + Z * 0.84,
            0.391 if clipped else 0.478,
            14 if clipped else 8,
            1.72,
        )
    t.spray(pt(1), Z, 0.441 if clipped else 0.47, 25 if clipped else 10, 1.35)
    return t


def olive(name, h, width, n):
    t = Tree(name, "olive", (105, 92, 75), h, width, 2.26)
    twist = 1 if n == 4 else -1
    crotch = V((-0.079 * twist, 0.03, 0.63))
    t.tube(
        [
            -Z * 0.3,
            V(),
            V((0.038 * twist, 0, 0.152)),
            V((-0.012, -0.025, 0.28)),
            V((-0.066 * twist, -0.035, 0.411)),
            crotch - Z * 0.088,
            crotch,
            crotch + Z * 0.137,
        ],
        [0.29, 0.309, 0.237, 0.216, 0.238, 0.187, 0.193, 0.142],
        8,
        0.23,
    )
    for i in range(6):
        d = radial(i * tau / 6)
        t.tube(
            [
                d * u(0.265, 0.335) - Z * 0.062,
                d * u(0.178, 0.24)
                + radial(i * tau / 6 + 0.91) * 0.058
                + Z * u(0.117, 0.213),
                crotch * 0.57 + d * u(0.11, 0.196) + Z * 0.012,
                crotch + d * 0.092 - Z * u(0.002, 0.132),
            ],
            [0.096, u(0.072, 0.118), 0.073, 0.035],
            5,
            0.18,
        )
    phase = u(0, tau)
    for i in range(n):
        a = phase + i * tau / n + u(-0.21, 0.21)
        d = radial(a)
        side = d.cross(Z)
        limb = [
            crotch - Z * 0.088,
            crotch + d * u(0.111, 0.174) + Z * u(0.135, 0.218) + side * u(-0.095, 0.12),
            d * u(0.32, 0.51) + Z * u(1.12, 1.32) + side * u(-0.177, 0.057),
            d * 0.58 + Z * 1.56 + side * u(-0.11, 0.12),
            d * 0.66 + Z * u(1.94, 2.17) + side * 0.15,
        ]
        # Keep the old scaffold thick and irregular below the finer regrowth.
        bend = limb[1].lerp(limb[2], 0.48) + side * (0.086 * (-1) ** i) + d * 0.033
        knuckle = limb[2].lerp(limb[3], 0.51) - d * 0.048 + side * 0.04
        t.tube(
            [*limb[:2], bend, limb[2], knuckle, *limb[3:]],
            [0.132, 0.112, 0.086, 0.094, 0.062, 0.056, 0.026],
            7,
            0.17,
        )
        for j in range(6):
            b = a + j * GOLD
            base = limb[2 + min(2, j // 2)]
            end = base + radial(b) * u(0.235, 0.49) + Z * u(0.25, 0.65)
            fork = base.lerp(end, 0.56) + radial(b + 0.63) * 0.116
            other = fork + radial(b - 1.45) * 0.238 + Z * u(0.11, 0.32)
            t.tube([base, fork, end], [0.036, 0.021, 0.006])
            t.tube([fork, other], [0.017, 0.005])
            for p, v in [(end, end - fork), (other, other - fork)]:
                t.spray(p, v, 0.483, 10 if n == 3 else 7, 2.15)
            t.spray(fork, d + Z * 0.36, 0.427, 4, 2.1)
    return t


def cloud(name, h, n):
    t = Tree(name, "cloud", (132, 112, 82), h, 1.78 if n == 11 else 1.55, h * 0.5)
    path = [-Z * 0.3, V()]
    for i in range(n):
        f = i / (n - 1)
        path.append(
            V(
                (
                    0.128 * sin(f * 6.3) + 0.084 * f + 0.026 * sin(f * 17),
                    0.093 * sin(f * 9),
                    0.19 + (h - 0.35) * f,
                )
            )
        )
    t.tube(
        path, [0.097, 0.103] + [0.073 - 0.057 * i / (n - 1) for i in range(n)], 7, 0.09
    )
    for i, base in enumerate(path[2:]):
        top = i == n - 1
        a = GOLD * i + (0.65 if n == 11 else 2.3)
        d = radial(a)
        center = (
            base if top else base + d * u(0.41, 0.55) * (1 - 0.28 * i / n) + Z * 0.055
        )
        if not top:
            joint = (
                base.lerp(center, 0.5)
                + Z * u(-0.064, 0.043)
                + radial(a + pi / 2) * 0.065
            )
            t.tube([base, joint, center], [0.036, 0.024, 0.014])
        for j in range(6):
            v = radial(j * tau / 6 + u(-0.24, 0.24))
            tip = (
                center
                + v * u(0.112, 0.203) * (1.33 if top else 1)
                + Z * u(-0.013, 0.057)
            )
            t.tube([center, tip], [0.013, 0.004])
            t.spray(tip, v + Z * u(0.28, 0.82), 0.253, 9, 1.36, center)
        t.spray(center, Z, 0.239, 11, 1.43, center)
    return t


def bare(tall):
    h, clear = (6.5, 2.55) if tall else (3.6, 1.71)
    t = Tree(
        "BareTall" if tall else "BareRed",
        "twig",
        (136, 122, 106) if tall else (182, 142, 114),
        h,
        2.19 if tall else 1.87,
        (h + clear) / 2,
    )
    pt = t.stem(clear, h - 0.36, 0.058 if tall else 0.043, 0.117 if tall else 0.059)
    n = 12 if tall else 17
    for i in range(n):
        f = i / n
        d = radial(GOLD * i + u(-0.35, 0.35))
        side = d.cross(Z)
        base = pt(f * 0.89 if tall else f**1.59 * 0.81)
        v = d * (u(0.36, 0.76) if tall else u(0.38, 0.64)) * (1 - 0.32 * f)
        tip = base + v + Z * (u(0.41, 0.88) if tall else u(0.24, 0.48))
        joint = base.lerp(tip, 0.37) + side * u(-0.085, 0.085) - Z * 0.057
        fork = joint.lerp(tip, 0.54) + side * u(-0.1, 0.1)
        t.tube([base, joint, fork, tip], [0.017 - 0.009 * f, 0.010, 0.006, 0.003])
        for j, p in enumerate([joint, fork]):
            end = (
                p + side * ((-1) ** j * u(0.09, 0.19)) + Z * u(0.125, 0.27) + v * 0.174
            )
            t.tube([p, end], [0.008, 0.0025])
            t.spray(end, end - p, 0.376 if tall else 0.435, 2, 0.46)
        if not tall:
            t.spray(fork, Z + d * 0.24, 0.391, 3, 0.87)
        t.spray(tip, tip - fork + Z * 0.08, 0.437 if tall else 0.466, 2, 0.43)
    t.spray(pt(1), Z, 0.43, 3, 0.47)
    return t


def models():
    s = scene_setup()
    root, materials = {}, {}
    metadata = {"meshes": [], "woodColors": {}}
    for tree in [
        standard("MagnoliaA", 4.9, 2.54, 1.96),
        standard("MagnoliaB", 5.2, 2.78, 2.04),
        standard("MagnoliaC", 4.6, 2.32, 1.93),
        standard("MagnoliaSlim", 4.6, 1.54, 1.1),
        standard("ClippedA", 4.4, 2.26, 2.38, True),
        standard("ClippedB", 4.2, 2.17, 2.41, True),
        olive("OliveA", 3.6, 3, 4),
        olive("OliveB", 3, 2.6, 3),
        cloud("CloudA", 2.5, 11),
        cloud("CloudB", 2.1, 9),
        bare(False),
        bare(True),
    ]:
        tree.finish(root, metadata, materials)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT / "Trees.glb"),
        export_format="GLB",
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_texcoords=True,
        export_normals=True,
        export_image_format="NONE",
    )
    (OUT / "trees.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return s, root, materials


def previews(s, root, materials):
    # Use the exact meshes and fitted UVs just exported. Textures are only
    # linked now, so the interchange file has no image or texture dependencies.
    s.world = bpy.data.worlds.new("Sky")
    s.world.node_tree.nodes.get("Background").inputs["Color"].default_value = srgb(
        (142, 195, 236)
    )
    s.world.cycles.sampling_method = "NONE"
    world = s.world.node_tree
    ray = world.nodes.new("ShaderNodeLightPath")
    world.links.new(
        ray.outputs["Is Camera Ray"], world.nodes["Background"].inputs["Strength"]
    )
    sun = link("Afternoon", bpy.data.lights.new("Afternoon", "SUN"))
    sun.data.energy = 5.4
    sun.data.angle = 0.055
    sun.rotation_euler = V((0.79, 0.69, -1)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=240)
    ground = bpy.context.object
    mat = bpy.data.materials.new("Stone")
    mat.diffuse_color = srgb((151, 147, 138))
    ground.data.materials.append(mat)
    materials["Stone"] = mat
    for k, mat in materials.items():
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Specular IOR Level"].default_value = 0.085
        bsdf.inputs["Emission Strength"].default_value = 0.61 if k in ALBEDO else 0.76
        mat.cycles.emission_sampling = "NONE"
        if k in ALBEDO:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(str(OUT / (k + ".png")))
            tex.image.alpha_mode = "STRAIGHT"
            nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
            nt.links.new(tex.outputs[0], bsdf.inputs["Emission Color"])
            bsdf.inputs["Roughness"].default_value = 0.45 if k == "magnolia" else 0.71
            gt = nt.nodes.new("ShaderNodeMath")
            gt.operation = "GREATER_THAN"
            gt.inputs[1].default_value = 0.46
            nt.links.new(tex.outputs[1], gt.inputs[0])
            nt.links.new(gt.outputs[0], bsdf.inputs["Alpha"])
        else:
            bsdf.inputs["Base Color"].default_value = mat.diffuse_color
            bsdf.inputs["Emission Color"].default_value = mat.diffuse_color
    cam = s.camera
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    cam.location = (0, -7, 1.6)
    for name, pair in root.items():
        for obs in root.values():
            for ob in obs:
                ob.hide_render = obs is not pair
        high = max(p.co.z for p in pair[1].data.vertices)
        low_angle = math.atan(-1.6 / 7)
        high_angle = math.atan((high - 1.6) / 7)
        cam.rotation_euler = (pi / 2 + (high_angle + low_angle) * 0.5, 0, 0)
        cam.data.lens = 18 / math.tan((high_angle - low_angle) * 0.59)
        render(s, PRE / (name + ".png"), 960, 1080, 24)
    for pair in root.values():
        for ob in pair:
            ob.hide_render = True
    for i, letter in enumerate("ACBACABABC"):
        for ob in root["Magnolia" + letter]:
            inst = link("Avenue", ob.data)
            inst.location = (0, i * 4.5, 0)
            inst.rotation_euler.z = i * GOLD
    cam.location = (2.30, -3.55, 1.6)
    cam.rotation_euler = (pi / 2 + 0.104, 0, 0.091)
    cam.data.lens = 48
    render(s, PRE / "row.png", 1728, 1080, 32)


if __name__ == "__main__":
    atlases()
    previews(*models())
