"""Turns the exported campus models into the files of the web page (web/.raw, then packed by pack.mjs).

  ~/.cache/ifm-dem/venv/bin/python -I web/build/convert.py [CACHE_DIR]

Reads the same exports the Roblox world is made of (studio/uploads/models), the shared colours (assets/looks.json), the trees and the
terrain (CACHE_DIR, default ~/.cache/ifm-dem). Surfaces are merged per model into a few looks with the colour stored per vertex, which
turns 1,259 meshes into about 330."""
import json, math, os, shutil, struct, sys
from collections import defaultdict
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT + "/tools/campus")
from looks import look
CACHE = (sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.cache/ifm-dem")) + "/"
SRC, RAW = ROOT + "/studio/uploads/models/", ROOT + "/web/.raw/"
CELL = 400                                                          # metres: longer meshes are cut so that the browser can skip what is out of view
# file -> models, in loading order
PACKS = {
    "towers": ["CBRT", "ZiraatA", "ZiraatB", "ZiraatPodium", "HalkA", "HalkB", "VakifA", "VakifB", "KuveytTurk"],
    "blocks": ["BlockA", "BlocksBC", "BlocksDEF", "BlockG", "BlockH", "BlocksIJ", "BlocksKL", "BlocksMN", "Mosque"],
    "plaza": ["PlazaDeck", "Piaz", "Pavilions", "PavilionsNorth", "ZiraatGate"],
    "ground": ["GroundSW1", "GroundSW2", "GroundN", "GroundE", "GroundWest"],
    "roads": ["Roads", "RoadFurniture"],
    "landmarks": ["LandmarksNear", "LandmarksFar"],
    "city": ["CityWest", "CityEast", "CityTrees"],
}
CAST = {"towers", "blocks", "plaza", "ground", "roads"}
# Roblox's own textures darken asphalt and grass, and looks.py makes up for that. The page draws plain colours, so these differ here.
WEB = {("Piaz", "Globe"): (255, 226, 176), ("Piaz", "Marble"): (232, 228, 222), ("Roads", "Grass"): (104, 126, 66), ("Roads", "Dry"): (117, 112, 71), ("ZiraatA", "Edge"): (124, 131, 137), ("ZiraatB", "Edge"): (124, 131, 137), ("ZiraatA", "Dark"): (108, 116, 122), ("ZiraatB", "Dark"): (108, 116, 122), **{(n, k): c for n in ("ZiraatA", "ZiraatB") for k, c in dict(SeamGlass=(40, 48, 56), SeamSlat=(62, 70, 77)).items()}}
WEB_MATERIAL = {"Asphalt": .7, "Cobblestone": .85}
linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def read(path):
    b = open(path, "rb").read(); k = struct.unpack_from("<I", b, 12)[0]; g = json.loads(b[20:20 + k]); B = b[28 + k:]
    def arr(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; t = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]; n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        assert "byteStride" not in v; return np.frombuffer(B, t, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)
    for o in g["nodes"]:
        if "mesh" not in o: continue
        for q in g["meshes"][o["mesh"]]["primitives"]:
            A = q["attributes"]; yield o["name"], g["materials"][q["material"]]["name"], arr(A["POSITION"]) + np.array(o.get("translation", [0, 0, 0]), np.float32), arr(A["NORMAL"]), arr(A["TEXCOORD_0"]) if "TEXCOORD_0" in A else None, arr(q["indices"]).reshape(-1, 3)


def write(path, meshes):
    """meshes: (name, {attribute: array}, triangles)"""
    blob, acc, views, ms, nodes = bytearray(), [], [], [], []
    def put(a, target, kind, comp, **kw):
        while len(blob) % 4: blob.append(0)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target)); blob.extend(a.tobytes()); acc.append(dict(bufferView=len(views) - 1, componentType=comp, count=len(a) if a.ndim > 1 else a.size, type=kind, **kw)); return len(acc) - 1
    for name, at, I in meshes:
        P = at["POSITION"].astype(np.float32); A = dict(POSITION=put(P, 34962, "VEC3", 5126, min=P.min(0).tolist(), max=P.max(0).tolist()), NORMAL=put(at["NORMAL"].astype(np.float32), 34962, "VEC3", 5126))
        if "COLOR_0" in at: c = at["COLOR_0"]; A["COLOR_0"] = put(np.ascontiguousarray(np.round(c * 65535).astype(np.uint16)), 34962, "VEC4", 5123, normalized=True)
        if "TEXCOORD_0" in at: A["TEXCOORD_0"] = put(at["TEXCOORD_0"].astype(np.float32), 34962, "VEC2", 5126)
        ms.append(dict(name=name, primitives=[dict(attributes=A, indices=put(I.astype(np.uint32).reshape(-1), 34963, "SCALAR", 5125))])); nodes.append(dict(name=name, mesh=len(ms) - 1))
    blob.extend(b"\0" * (-len(blob) % 4))
    g = json.dumps(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))]), separators=(",", ":")).encode(); g += b" " * (-len(g) % 4)
    open(path, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(g) + len(blob)) + struct.pack("<I4s", len(g), b"JSON") + g + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob))


def kind(mat, material, model):
    if mat["transparency"] >= .3: return "clear"
    if material == "Neon": return "glow"
    if mat["material"] == "Glass": return "glass"
    if model == "CityTrees": return "foliage"
    if material in ("Grass", "Ground"): return "green"
    return "metal" if material == "Metal" else "matte"


# Loose plants, chairs and curtains can be walked through; everything else that is drawn is solid (web/src/body.js)
SOFT = {"ChairWood", "ChairSeat", "ChairRed", "ChairTeak", "Curtain", "Leaf", "LeafDark", "Sage", "Straw", "Gold", "GoldTip", "Silver", "Bloom", "Rust", "Rust2", "RustTip", "Tuft", "Rosemary", "Rosemary2", "RedBed", "RedBed2", "Scrub", "Scrub2", "Stalk", "Conifer", "Pine", "Shrub"}


def parts(P, I):
    """Connected part of every triangle, and the bounds of the parts."""
    _, v = np.unique(np.round(P * 50).astype(np.int64), axis=0, return_inverse=True); v = v.reshape(-1)[I]; root = np.arange(v.max() + 1)
    while True:
        r2 = root.copy(); low = root[v].min(1)
        for q in range(3): np.minimum.at(r2, v[:, q], low)
        r2 = r2[r2]
        if (r2 == root).all(): break
        root = r2
    g = root[v[:, 0]]; T = P[I]; lo, hi = np.full((len(root), 3), 1e9), np.full((len(root), 3), -1e9)
    np.minimum.at(lo, g, T.min(1)); np.maximum.at(hi, g, T.max(1)); return g, lo, hi


def carpets(P, I):
    """Wide flat layers of leaves are the visible ground of a flower bed: people stand on them."""
    g, lo, hi = parts(P, I); T = P[I]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area, flat = np.zeros(len(lo)), np.zeros(len(lo))
    np.add.at(area, g, np.linalg.norm(n, axis=1)); np.add.at(flat, g, np.maximum(n[:, 1], 0)); s = hi - lo
    return ((s[:, [0, 2]].min(1) > 1.2) & (flat > .9 * area))[g]


def arms(P, I):
    """Barrier arms at the gates (short red, white or yellow pieces hanging at waist height) let people pass."""
    g, lo, hi = parts(P, I); s = hi - lo
    bar = (s[:, 1] < .3) & (s[:, [0, 2]].max(1) < 2.5) & (s[:, [0, 2]].min(1) < .35)
    r, c = np.clip(((lo[:, 2] + 380) * 2).astype(int), 0, F.shape[0] - 1), np.clip(((lo[:, 0] + 620) * 2).astype(int), 0, F.shape[1] - 1); above = lo[:, 1] - F[r, c]
    return (bar & (above > .55) & (above < 1.5))[g]


shutil.rmtree(RAW, ignore_errors=True); os.makedirs(RAW); signs, trees, boxes, total, count = [], defaultdict(list), {}, 0, 0
TOPS = np.full((400, 500), -99, np.float32)                          # highest surface in every 4 m cell: names hide behind it


def tops(T):
    e = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1)
    for lo, hi, n in ((0, 4, 1), (4, 16, 5), (16, 60, 18), (60, 1e9, 60)):
        U = T[(e >= lo) & (e < hi)]; w = np.array([(i / n, j / n, 1 - (i + j) / n) for i in range(n + 1) for j in range(n + 1 - i)], np.float32)
        for c in range(0, len(U), 5000):
            X = np.einsum('kj,tjd->tkd', w, U[c:c + 5000]).reshape(-1, 3); r, q = ((X[:, 2] + 800) // 4).astype(int), ((X[:, 0] + 1000) // 4).astype(int); ok = (r >= 0) & (r < 400) & (q >= 0) & (q < 500); np.maximum.at(TOPS, (r[ok], q[ok]), X[ok, 1])


hash_ = lambda a, b: (lambda v: v - math.floor(v))(math.sin(a * 12.9898 + b * 78.233) * 43758.5453)      # as in Trees.luau, so that every tree is the same one
KINDS = dict(Magnolia=["MagnoliaA", "MagnoliaB", "MagnoliaC"], Slim=["MagnoliaSlim"], Clipped=["ClippedA", "ClippedB"], Olive=["OliveA", "OliveB"], Cloud=["CloudA", "CloudB"], BareRed=["BareRed"], BareTall=["BareTall"])
# visible walking surface of the campus, 0.5 m cells
tmp = RAW + "floor"; os.makedirs(tmp); import subprocess; subprocess.run([sys.executable, "-I", ROOT + "/tools/campus/floor_surface.py", tmp], check=True, stdout=subprocess.DEVNULL)
F = np.load(tmp + "/floor.npy"); shutil.rmtree(tmp)
for pack, models in PACKS.items():
    out = []
    for n in models:
        j = json.load(open(SRC + n + ".json")); G = defaultdict(list); lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for name, key, P, N, _, I in read(SRC + n + ".glb"):
            c = P[I].mean(1); I = I[(np.abs(c[:, 0]) < 998) & (np.abs(c[:, 2]) < 798)] if pack in ("roads", "city") else I          # nothing beyond the edge of the ground
            if not len(I): continue
            m = j["materials"][key]; rgb, material, _ = look(n, key, m); f = WEB_MATERIAL.get(m["material"]); rgb = WEB.get((n, key)) or (tuple(v * f for v in m["color"]) if f else rgb); C = np.empty((len(P), 4)); C[:, :3] = linear(np.array(rgb) / 255); C[:, 3] = 1 - m["transparency"]
            soft = np.full(len(I), key in SOFT or n == "CityTrees")
            if key in ("Red", "White", "Yellow", "Orange"): soft |= arms(P, I)
            if key in SOFT: soft &= ~carpets(P, I)
            for loose in (False, True):
                if (soft == loose).any(): G[kind(m, material, n) + ("|soft" if loose else "")].append((P, N, C, I[soft == loose]))
            lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0)); total += len(I)
            if n not in ("CityTrees", "RoadFurniture"): tops(P[I])
        boxes[n] = [round(float(v), 1) for v in (*lo, *hi)]
        for k, L in G.items():
            o = np.cumsum([0] + [len(q[0]) for q in L]); P, N, C = (np.concatenate([q[i] for q in L]) for i in range(3)); I = np.concatenate([q[3].astype(np.int64) + b for q, b in zip(L, o)])
            c = P[I].mean(1); size = np.ptp(P, axis=0); cx = np.floor((c[:, 0] - P[:, 0].min()) / CELL) if size[0] > CELL * 1.3 else np.zeros(len(I)); cz = np.floor((c[:, 2] - P[:, 2].min()) / CELL) if size[2] > CELL * 1.3 else np.zeros(len(I))
            for u in np.unique(cx * 100 + cz):
                T = I[cx * 100 + cz == u]; v, T = np.unique(T, return_inverse=True); out.append((f"{n}|{k}" + f"|{int(u)}", dict(POSITION=P[v], NORMAL=N[v], COLOR_0=C[v]), T.reshape(-1, 3))); count += 1
        for s in j.get("signs", []):
            if s["text"].strip(): signs.append(dict(text=s["text"], pos=s["pos"], n=s["normal"], w=round(s["w"], 3), h=round(s["h"], 3), color=s["color"], glow=bool(s.get("glow"))))
        for t, x, y, z, s in j.get("trees", []):
            V = KINDS[t]; trees[V[int(hash_(x, z) * len(V))]] += [round(x, 2), round(y, 2), round(z, 2), round(s * (.94 + .12 * hash_(z, x)), 3), round(hash_(x + 3, z) * 2 * math.pi, 3)]
    write(RAW + pack + ".glb", out)

# ---- tree meshes; far away only some leaf cards are drawn, larger, and no wood
T, look_ = json.load(open(ROOT + "/assets/tree-manifest.json")), {}; out = []; rng = np.random.default_rng(3); src = {n: q for n, *q in read(ROOT + "/studio/uploads/trees/Trees.glb")}
for t in trees:
    w, l = src[t + "_Wood"], src[t + "_Leaves"]; atlas = next(o["atlas"] for o in T["trees"][t]["objects"] if o["atlas"]); look_[t] = dict(atlas=atlas, wood=T["trees"][t]["wood_color"])
    want = next(o for o in T["trees"][t]["objects"] if o["atlas"]); assert abs(l[1].max(0) - want["max_m"]).max() < .02, t
    _, P, N, UV, I = l; out += [(t + "|wood", dict(POSITION=w[1], NORMAL=w[2]), w[4]), (t + "|leaves", dict(POSITION=P, NORMAL=N, TEXCOORD_0=UV), I), (t + "|farwood", dict(POSITION=w[1], NORMAL=w[2]), w[4])]          # pack.mjs simplifies farwood
    # cards are connected components
    root = np.arange(len(P))
    for _ in range(12):
        m = root[I].min(1); r2 = root.copy()
        for q in range(3): np.minimum.at(r2, I[:, q], m)
        if (r2 == root).all(): break
        root = r2
    card = root[I[:, 0]]; ids = np.unique(card); keep = rng.permutation(ids)[:max(12, round(len(ids) * .2))]; sel = np.isin(card, keep); J = I[sel]; v, J = np.unique(J, return_inverse=True); Q = P[v].copy(); r = root[v]
    for c in keep: k = r == c; Q[k] = Q[k].mean(0) + (Q[k] - Q[k].mean(0)) * 2.05
    out.append((t + "|far", dict(POSITION=Q, NORMAL=N[v], TEXCOORD_0=UV[v]), J.reshape(-1, 3))); look_[t]["triangles"] = [len(w[4]), len(I), int(sel.sum())]
write(RAW + "trees.glb", out)
for a in {v["atlas"] for v in look_.values()}:
    q = np.array(Image.open(f"{ROOT}/studio/uploads/trees/v2/{a}.png").convert("RGBA")).astype(np.float32)
    if a == "twig": q[..., 3] = nd.maximum_filter(q[..., 3], 7)                    # hair-thin twigs would vanish at a few metres
    w = (np.array(Image.open(f"{ROOT}/studio/uploads/trees/v2/{a}.png").convert("RGBA"))[..., 3] > 100).astype(np.float32); d = nd.gaussian_filter(w, 6) + 1e-4
    for c in range(3): blur = nd.gaussian_filter(q[..., c] * w, 6) / d; q[..., c] = np.where(w > 0, q[..., c], np.where(d > .002, blur, (q[..., c] * w).sum() / w.sum()))      # no dark rims
    Image.fromarray(q.clip(0, 255).astype(np.uint8)).save(RAW + a + ".png")

# ---- terrain, continued beyond the mapped area by plain land that fades into the haze
R = json.load(open(CACHE + "terrain-built.json")); H = np.array(R["h"], np.float32); g, x0, z0 = R["grid"], R["x0"], R["z0"]; nz, nx = H.shape; zz, xx = np.mgrid[0:nz, 0:nx]
ri, ci = np.clip(((z0 + zz * g + 380) * 2).astype(int), 0, F.shape[0] - 1), np.clip(((x0 + xx * g + 620) * 2).astype(int), 0, F.shape[1] - 1); covered = (F[ri, ci] > H + .2) & (np.abs(z0 + zz * g) < 379) & (np.abs(x0 + xx * g) < 619)
# ramps under a deck: the ground there must not fill them
H = H.copy(); low = 0
for x, y, z in json.load(open(ROOT + "/tools/campus/ramps.json")):          # points on the ramps around block M
    u, q = (x - x0) / g, (z - z0) / g; i, k = int(u), int(q)
    if not (0 <= i < nx - 1 and 0 <= k < nz - 1): continue
    f, e = u - i, q - k; h = (H[k, i] * (1 - f) + H[k, i + 1] * f) * (1 - e) + (H[k + 1, i] * (1 - f) + H[k + 1, i + 1] * f) * e
    if h > y + .12 and covered[k:k + 2, i:i + 2].any(): S_ = H[k:k + 2, i:i + 2]; S_[covered[k:k + 2, i:i + 2]] = np.minimum(S_, y - .8)[covered[k:k + 2, i:i + 2]]; low += 1
print("ground lowered at", low, "points of ramps")
P = np.stack([x0 + xx * g, H, z0 + zz * g], -1).reshape(-1, 3); dx, dz = np.gradient(H, g, axis=1), np.gradient(H, g, axis=0); N = np.stack([-dx, np.ones_like(H), -dz], -1).reshape(-1, 3); N /= np.linalg.norm(N, axis=1)[:, None]
a = (zz[:-1, :-1] * nx + xx[:-1, :-1]).ravel(); I = np.concatenate([np.c_[a, a + nx, a + 1], np.c_[a + 1, a + nx, a + nx + 1]]); UV = np.c_[(xx / (nx - 1)).ravel(), (zz / (nz - 1)).ravel()]
# ---- the space under the plaza, reached down the garage ramps: a concrete ceiling (floors are only drawn from above) and a grey floor
def garage():
    """Rectangles just below every paved surface that stands well clear of the ground, facing down."""
    h, w = F.shape; X_, Z_ = -620 + (np.arange(w) + .5) * .5, -380 + (np.arange(h) + .5) * .5; u, q = (X_ - x0) / g, (Z_ - z0) / g; i, k = u.astype(int), q.astype(int); f, e = (u - i)[None], (q - k)[:, None]
    land = (H[k][:, i] * (1 - f) + H[k][:, i + 1] * f) * (1 - e) + (H[k + 1][:, i] * (1 - f) + H[k + 1][:, i + 1] * f) * e
    top = F[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2); low = land[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2).max((1, 3)); lo, hi = top.min((1, 3)), top.max((1, 3))
    on = (lo > -90) & (lo - low > 4.2) & (hi - lo < .6); y = np.where(on, np.floor((lo - .55) * 4) / 4, np.nan); done = ~on; R = []
    for r in range(on.shape[0]):                                       # 1 m cells, merged into rectangles of one height
        c = 0
        while c < on.shape[1]:
            if done[r, c]: c += 1; continue
            v = y[r, c]; c1 = c
            while c1 + 1 < on.shape[1] and not done[r, c1 + 1] and y[r, c1 + 1] == v: c1 += 1
            r1 = r
            while r1 + 1 < on.shape[0] and (~done[r1 + 1, c:c1 + 1]).all() and (y[r1 + 1, c:c1 + 1] == v).all(): r1 += 1
            done[r:r1 + 1, c:c1 + 1] = True; R.append((-620 + c, -380 + r, -619 + c1, -379 + r1, v)); c = c1 + 1
    P = np.array([p for a, b, c, d, v in R for p in ((a, v, b), (c, v, b), (c, v, d), (a, v, d))]); n = np.arange(len(R))[:, None] * 4; print("garage ceiling:", len(R), "rectangles,", int(on.sum()), "m2")
    return (P, np.concatenate([n + (0, 1, 2), n + (0, 2, 3)])), on


(CP, CI), under = garage()
cover = json.load(open(CACHE + "wide/cover.json")); col = dict(G=(104, 134, 58), S=(136, 119, 94), P=(158, 156, 150)); im = np.array([[col[c] for c in r] for r in cover], np.uint8)
r_, c_ = np.nonzero(under); im[(c_ * 0 + (r_ - 380 - z0) // (g * (nz - 1) / im.shape[0])).astype(int), ((c_ - 620 - x0) // (g * (nx - 1) / im.shape[1])).astype(int)] = (118, 116, 112)
big = np.array(Image.fromarray(im).resize((im.shape[1] * 4, im.shape[0] * 4), Image.BICUBIC)); Image.fromarray(big).save(RAW + "cover.png")
rim = [(0, i) for i in range(nx)] + [(k, nx - 1) for k in range(1, nz)] + [(nz - 1, i) for i in range(nx - 2, -1, -1)] + [(k, 0) for k in range(nz - 2, 0, -1)]; K = len(rim); r_, c_ = np.array(rim).T
e = P[r_ * nx + c_]; edge = im[np.minimum(r_ * im.shape[0] // nz, im.shape[0] - 1), np.minimum(c_ * im.shape[1] // nx, im.shape[1] - 1)].astype(np.float32); LAND = np.array((112, 126, 82), np.float32)
mid = np.array([x0 + g * (nx - 1) / 2, 0, z0 + g * (nz - 1) / 2]); out_ = (e - mid) * (1, 0, 1); V, CV = [], []
for t, sm, k in ((0, 0, 0), (.06, 4, .5), (.2, 16, 1), (.6, 60, 1), (1.6, 200, 1), (3.2, 400, 1)):
    y = nd.gaussian_filter1d(e[:, 1], sm, mode="wrap") if sm else e[:, 1]; c = nd.gaussian_filter1d(edge, 3 + sm, axis=0, mode="wrap") * (1 - k) + LAND * k
    q = e + out_ * t; q[:, 1] = y - 6 * min(t, 1); V.append(q); CV.append(c)
V, CV = np.concatenate(V), np.concatenate(CV); a = np.arange(K); b = (a + 1) % K; I2 = np.concatenate([np.concatenate([np.c_[a + o, b + o, b + o + K], np.c_[a + o, b + o + K, a + o + K]]) for o in range(0, 5 * K, K)])
n = np.cross(V[I2[:, 1]] - V[I2[:, 0]], V[I2[:, 2]] - V[I2[:, 0]]); I2[n[:, 1] < 0] = I2[n[:, 1] < 0][:, ::-1]; n[n[:, 1] < 0] *= -1; NV = np.zeros_like(V)
for q in range(3): np.add.at(NV, I2[:, q], n)
NV /= np.linalg.norm(NV, axis=1)[:, None]
write(RAW + "terrain.glb", [("Terrain|terrain|0", dict(POSITION=P, NORMAL=N, TEXCOORD_0=UV), I), ("Terrain|land|0", dict(POSITION=V, NORMAL=NV, COLOR_0=np.c_[linear(CV / 255), np.ones(len(V))]), I2),
    ("Terrain|matte|garage", dict(POSITION=CP, NORMAL=np.tile((0., -1, 0), (len(CP), 1)), COLOR_0=np.tile((*linear(np.array((168, 166, 160)) / 255), 1), (len(CP), 1))), CI)])
# ---- ground level every 4 m, so that the camera never dives under the floor
F = F[:F.shape[0] // 8 * 8, :F.shape[1] // 8 * 8].reshape(F.shape[0] // 8, 8, -1, 8).max((1, 3)); G4 = np.zeros((400, 500), np.float32)
for r in range(400):
    for c in range(500):
        x, z = -1000 + c * 4 + 2, -800 + r * 4 + 2; h = H[min(nz - 1, round((z - z0) / g)), min(nx - 1, round((x - x0) / g))]; i, k = int((z + 380) // 4), int((x + 620) // 4); f = F[i, k] if 0 <= i < F.shape[0] and 0 <= k < F.shape[1] else -99; G4[r, c] = max(h, f)
np.round(G4 * 50).astype("<i2").tofile(RAW + "level.bin")
np.round(np.maximum(TOPS, G4) * 50).astype("<i2").tofile(RAW + "tops.bin")
json.dump(dict(packs=[dict(file=p, shadow=p in CAST) for p in PACKS], boxes=boxes, signs=signs, trees=dict(trees), treeLooks=look_, terrain=dict(x0=x0, z0=z0, x1=x0 + g * (nx - 1), z1=z0 + g * (nz - 1))), open(RAW + "scene.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(total, "triangles in", count, "meshes;", len(signs), "signs;", sum(len(v) // 5 for v in trees.values()), "trees", {k: v["triangles"] for k, v in look_.items()})
