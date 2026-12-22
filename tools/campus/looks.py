"""Final colour and Roblox material of every model surface. Used for Roblox (gen_models.py) and for the web page (web/build/convert.py).

assets/looks.json holds colours matched against Street View inside Roblox, where light and reflections differ from the export renderer.
Thin mullions there stay close to the colour of their glass, or they break up into dark dashes at a distance."""
import json, os

LOOKS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/looks.json")))


def look(model, key, mat):
    """-> (r, g, b), Enum.Material name, reflectance"""
    tint = LOOKS.get(model, {}).get(key); c = tuple(tint or mat["color"]); kind = mat["material"]
    scale = lambda *f: tuple(min(255, round(v * k)) for v, k in zip(c, f))
    if kind == "Glass" and mat["transparency"] < .3: return c, "SmoothPlastic" if tint else "Glass", 0      # Glass mirrors the sun as white streaks on round towers
    if kind == "Metal" and (key == "Louvre" or tint): return c, "SmoothPlastic", 0
    if kind == "LeafyGrass": return scale(1.2, 1.25, 1.15), "Grass", 0                                       # LeafyGrass renders as brown rock on meshes
    if kind == "Limestone" and not key.startswith("Hex"): return c, "Concrete", mat["reflectance"]           # Limestone is blotchy on large pale faces
    if kind == "Cobblestone": return scale(1.25, 1.25, 1.25), "Pavement", 0                                  # Cobblestone draws metre-wide boulders, the drives have small blocks
    if kind == "Pavement": return c, "Concrete", mat["reflectance"]                                          # dark herringbone; the real slabs are plain and their joints are modelled
    if kind == "Asphalt": return scale(1.22, 1.21, 1.18), "Asphalt", 0
    return c, kind, mat["reflectance"]
