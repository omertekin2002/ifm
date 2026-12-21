"""Common output and interpolation for the seven bank meshes."""

from tempfile import TemporaryDirectory
from pathlib import Path

import ifc


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def finish(name, origin, check):
    # Keep canonical object names in glTF and never write over a v1 file.
    root = ifc.out
    with TemporaryDirectory(dir=root) as tmp:
        try:
            ifc.out = Path(tmp)
            ifc.export(name, origin, check)
            scene = ifc.bpy.context.scene
            assert len(scene.objects) <= 10
            assert sum(len(ob.data.polygons) for ob in scene.objects) <= 60000
            for ext in (".glb", ".json"):
                (ifc.out / (name + ext)).replace(root / (name + "-v2" + ext))
        finally:
            ifc.out = root
