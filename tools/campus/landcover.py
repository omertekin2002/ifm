"""Surroundings of the campus from open data: real building outlines, tree positions and ground cover (campus frame v2, metres).

  ~/.cache/ifm-dem/venv/bin/python -I tools/campus/landcover.py CACHE_DIR/wide

Reads   ms.json     building outlines: Microsoft Global ML Building Footprints, ODbL 1.0, moved into the campus frame
        wide.png    1 m satellite image of X -1000..1000, Z -800..800, only used to tell green, soil and paving apart
        canopy.npy  2 m tree heights: Meta / WRI Global Canopy Height Map, CC BY 4.0
Writes  houses.json, trees.json (for assets/models/City.py) and cover.json (for gen_site.py: one letter per 5 m cell)."""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
D = sys.argv[1] + '/'
I = np.array(Image.open(D + 'wide.png').convert('RGB')).astype(float); H, W = I.shape[:2]
C = np.kron(np.load(D + 'canopy.npy'), np.ones((2, 2)))[:H, :W]
B = nd.uniform_filter(I, (5, 5, 1)); r, g, b = B[..., 0], B[..., 1], B[..., 2]; v = B.mean(-1)
e = (2 * g - r - b) / v                                                # greenness that grey roads and shadows do not have
green = (e > .13) & (g >= r - 4) & (v < 125)
wood = (e > .2) & (v < 84) | (C > 2.5) & (v < 95) & (e > .08)
soil = ~green & (r - b > 34) & (v > 70) & (v < 175) & (r - g < 38)
wood = nd.binary_opening(wood, iterations=2)
# ---- ground cover, 5 m cells
def frac(m): return m.reshape(H // 5, 5, W // 5, 5).mean((1, 3))
fg, fs = frac(green | wood), frac(soil)
cover = np.where(fg > .42, 'G', np.where(fs > .45, 'S', 'P'))
zz, xx = np.mgrid[0:H // 5, 0:W // 5]; X, Z = xx * 5 - 1000 + 2.5, zz * 5 - 800 + 2.5
cover[(X > -540) & (X < 700) & (Z > -345) & (Z < 345)] = 'G'             # checked against Street View, paved by its own meshes
cover[(X > 420) & (cover == 'P') & (Z > -520) & (Z < 700) & (fg > .2)] = 'G'     # shaded motorway loops
json.dump([''.join(q) for q in cover], open(D + 'cover.json', 'w'))
# ---- trees: jittered 10 m grid over wood and dark green
rng = np.random.default_rng(4); trees = []; P = 10
dens = nd.uniform_filter(wood.astype(float), 7)
for j in range(int(H / (P * .87))):
    for i in range(int(W / P)):
        x, z = (i + .5 * (j % 2)) * P + rng.uniform(-3.2, 3.2), j * P * .87 + rng.uniform(-3.2, 3.2)
        if not (0 <= x < W and 0 <= z < H) or dens[int(z), int(x)] < .55: continue
        if -560 < x - 1000 < 452 and -345 < z - 800 < 300: continue                     # planted by the campus models
        c = C[max(0, int(z) - 3):int(z) + 4, max(0, int(x) - 3):int(x) + 4].max(); trees.append([round(x - 1000, 1), round(z - 800, 1), round(float(np.clip(c, 4.5, 14) * rng.uniform(.85, 1.15)), 1)])
json.dump(trees, open(D + 'trees.json', 'w'))
# ---- houses
houses = []
for q in json.load(open(D + 'ms.json')):
    ring = np.array(q['ring'][:-1] if q['ring'][0] == q['ring'][-1] else q['ring']); cx, cz = ring.mean(0)
    if abs(cx) > 975 or abs(cz) > 775 or len(ring) < 4: continue
    z0, z1, x0, x1 = int(cz + 800) - 3, int(cz + 800) + 4, int(cx + 1000) - 3, int(cx + 1000) + 4; t = np.median(I[max(z0, 0):z1, max(x0, 0):x1].reshape(-1, 3), 0)
    houses.append(dict(ring=ring.round(1).tolist(), roof='tile' if t[0] - t[2] > 22 and t[0] - t[1] > 10 else 'flat', rgb=t.round().tolist()))
json.dump(houses, open(D + 'houses.json', 'w'))
print(len(houses), 'houses,', sum(h['roof'] == 'tile' for h in houses), 'tiled;', len(trees), 'trees; cover', {k: round(float((cover == k).mean()), 2) for k in 'GSP'})
if len(sys.argv) > 2:
    O = np.zeros((H // 5, W // 5, 3), np.uint8); O[cover == 'G'] = (90, 130, 60); O[cover == 'S'] = (170, 140, 100); O[cover == 'P'] = (170, 170, 170); O = np.kron(O, np.ones((5, 5, 1), np.uint8)); im = Image.fromarray(O)
    from PIL import ImageDraw; d = ImageDraw.Draw(im)
    for x, z, h in trees: d.ellipse((x + 997, z + 797, x + 1003, z + 803), fill=(20, 80, 20))
    for h in houses: d.polygon([(x + 1000, z + 800) for x, z in h['ring']], fill=(200, 90, 60) if h['roof'] == 'tile' else (235, 230, 220))
    im.resize((1500, 1200)).save(sys.argv[2])
