"""The 420i: converts "2021 BMW 430i xDrive Coupé (4-Series)" by Ddiaz Design (https://sketchfab.com/ddiaz-design), CC BY-NC-SA 4.0, into the
format of the game's cars: green paint, no badges or lettering, fewer triangles, one mesh per material, wheels apart.

  ~/.cache/ifm-dem/venv/bin/python assets/vehicles/bmw420i.py MODEL.glb

The original isn't in this repository; https://sketchfab.com/3d-models/2021-bmw-430i-xdrive-coupe-4-series-3d507e8432494480b31bdc0dcdcf51d5"""
import json, os, struct, subprocess, sys, tempfile
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = ROOT + "/studio/uploads/vehicles/"
LENGTH = 4.768

MATS = dict(
    Paint=("SmoothPlastic", (17, 62, 40), .16), Cap=("SmoothPlastic", (58, 61, 65), .1), PaintDark=("SmoothPlastic", (12, 13, 15), .12), Trim=("SmoothPlastic", (22, 23, 25), 0), Metal=("SmoothPlastic", (74, 77, 82), .12), Chrome=("Metal", (196, 200, 204), .25),
    Glass=("Glass", (16, 22, 24), .1, .28), LightClear=("Glass", (190, 205, 215), .1, .72), DRL=("Neon", (232, 243, 255), 0), TailLight=("Glass", (120, 8, 12), .1, .25), TailGlow=("SmoothPlastic", (150, 14, 12), 0),
    Interior=("SmoothPlastic", (30, 30, 32), 0), Screen=("SmoothPlastic", (28, 52, 74), .05), Disc=("Metal", (96, 98, 102), .05), Plate=("SmoothPlastic", (232, 232, 228), 0),
    Tire=("SmoothPlastic", (24, 24, 25), 0), Rim=("SmoothPlastic", (15, 15, 17), .14), Hub=("SmoothPlastic", (60, 62, 66), .05))
# material of the original -> ours
KEY = dict(CarPaint="Paint", Black_Plastic="PaintDark", Chassis="Trim", d_gray_platic="Trim", METAL="Metal", CHROME="Chrome", Light_CHROME="Chrome", mirrors="Chrome", Dark_glass="Glass", Windows="Glass", BrakeLights_Glass="TailLight", red_glass="TailLight",
           Light_glass="LightClear", lambert10SG="LightClear", front_GL="DRL", HeadLights1="PaintDark", lambert13SG="DRL", lambert20SG="TailGlow", lambert25SG="Interior", lambert25SG1="Interior", lambert28SG="Interior", lambert2SG="Trim", lambert29SG="Trim",
           lambert24SG="Interior", lambert23SG="Interior", lambert26SG="Interior", phong1SG="Interior", lambert4SG="Tire", Rim_Color="Rim", rim_Mat="Hub", bwheel_boltsSG1="Disc", bbrake_disc_frontSG1="Disc", bbrake_disc_frontSG3="Disc", bcaliper_frontSG1="Trim")
DROP_MATS = {"m_badge", "Light_Emiss"}                                      # lettering and glow cards
DROP = set()
WHEEL = {"lambert4SG", "Rim_Color", "rim_Mat"}
KEEP = dict(bcaliper_frontSG1=.12, bwheel_boltsSG1=.12, bbrake_disc_frontSG3=.4, Rim_Color=1)      # share of the triangles that stays


def load(path):
    b = open(path, "rb").read(); k = struct.unpack_from("<I", b, 12)[0]; g = json.loads(b[20:20 + k]); B = b[28 + k:]; out = []
    def arr(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; t = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]; n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; s = np.dtype(t).itemsize
        st = v.get("byteStride") or n * s; o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.lib.stride_tricks.as_strided(np.frombuffer(B, t, offset=o, count=((a["count"] - 1) * st) // s + n), (a["count"], n), (st, s)).copy()
    def walk(i, M, path):
        n = g["nodes"][i]; L = np.eye(4)
        if "matrix" in n: L = np.array(n["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = n.get("rotation", [0, 0, 0, 1]); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            L[:3, :3] = R * np.array(n.get("scale", [1, 1, 1])); L[:3, 3] = n.get("translation", [0, 0, 0])
        M = M @ L; path = path + [n.get("name", "")]
        if "mesh" in n:
            for p in g["meshes"][n["mesh"]]["primitives"]:
                N = arr(p["attributes"]["NORMAL"]) @ np.linalg.inv(M[:3, :3]); I = arr(p["indices"]).reshape(-1, 3).astype(np.int64)
                out.append(dict(node=path[-2], mat=g["materials"][p["material"]]["name"].replace("M_2021_BMW_M430i_Coupe_", ""), P=arr(p["attributes"]["POSITION"]) @ M[:3, :3].T + M[:3, 3], N=N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12), I=I if np.linalg.det(M[:3, :3]) > 0 else I[:, ::-1]))
        for c in n.get("children", []): walk(c, M, path)
    for r in g["scenes"][g.get("scene", 0)]["nodes"]: walk(r, np.eye(4), [])
    return out


def used(o):
    v, I = np.unique(o["I"], return_inverse=True); return {**o, "P": o["P"][v], "N": o["N"][v], "I": I.reshape(-1, 3)}


def thin(parts):
    jobs = []
    for o in parts:
        q = np.unique(np.round(np.hstack([o["P"] * 2e4, o["N"] * 50])).astype(np.int64), axis=0, return_index=True, return_inverse=True); o["P"], o["N"], o["I"] = o["P"][q[1]], o["N"][q[1]], q[2].reshape(-1)[o["I"]]
        f = KEEP.get((o["node"], o["mat"]), KEEP.get(o["mat"], 1)); jobs.append(dict(name=o["node"] + "/" + o["mat"], pos=o["P"].round(6).ravel().tolist(), nrm=o["N"].round(4).ravel().tolist(), idx=o["I"].ravel().tolist(), target=len(o["I"]) * f, error=.02))
    with tempfile.TemporaryDirectory() as d:
        json.dump(jobs, open(d + "/a", "w")); subprocess.run(["node", ROOT + "/tools/campus/simplify.mjs", d + "/a", d + "/b"], check=True, stdout=subprocess.DEVNULL); R = json.load(open(d + "/b"))
    for o, r in zip(parts, R): o["I"] = np.array(r["idx"], np.int64).reshape(-1, 3)
    return [used(o) for o in parts if len(o["I"])]


def split(P, I, limit=18000):
    todo, done = [np.arange(len(I))], []; c = P[I].mean(1)
    while todo:
        q = todo.pop()
        if len(q) <= limit: done.append(q); continue
        ax = int(np.ptp(c[q], axis=0).argmax()); o = q[np.argsort(c[q, ax], kind="stable")]; todo += [o[len(o) // 2:], o[:len(o) // 2]]
    return done


def write(name, parts, extra):
    blob, acc, views, meshes, nodes, objs, mats = bytearray(), [], [], [], [], [], []
    def put(a, target, kind, comp, **kw):
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target)); blob.extend(a.tobytes()); acc.append(dict(bufferView=len(views) - 1, componentType=comp, count=len(a) if a.ndim > 1 else a.size, type=kind, **kw)); return len(acc) - 1
    keys = [k for k in MATS if any(o["key"] == k for o in parts)]
    for k in keys:
        L = [o for o in parts if o["key"] == k]; s = np.cumsum([0] + [len(o["P"]) for o in L]); P, N, I = np.concatenate([o["P"] for o in L]), np.concatenate([o["N"] for o in L]), np.concatenate([o["I"] + a for o, a in zip(L, s)])
        m = MATS[k]; lin = [((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3294.6 for c in m[1]]; mats.append(dict(name=k, pbrMetallicRoughness=dict(baseColorFactor=lin + [1 - (m[3] if len(m) > 3 else 0)], metallicFactor=0, roughnessFactor=.5)))
        for n, q in enumerate(split(P, I), 1):
            v, J = np.unique(I[q], return_inverse=True); X = P[v]; lo, hi = X.min(0), X.max(0); c = (lo + hi) / 2; V = (X - c).astype(np.float32); label = f"{name}_{k}_{n}"
            a = put(V, 34962, "VEC3", 5126, min=V.min(0).tolist(), max=V.max(0).tolist()); b = put(N[v].astype(np.float32), 34962, "VEC3", 5126); j = put(J.reshape(-1).astype(np.uint32), 34963, "SCALAR", 5125)
            meshes.append(dict(name=label, primitives=[dict(attributes=dict(POSITION=a, NORMAL=b), indices=j, material=len(mats) - 1)])); nodes.append(dict(name=label, mesh=len(meshes) - 1, translation=c.tolist()))
            objs.append(dict(name=label, key=k, min=[round(float(x), 4) for x in lo], max=[round(float(x), 4) for x in hi], triangles=len(q)))
    g = dict(asset=dict(version="2.0", extras=dict(author="Ddiaz Design (https://sketchfab.com/ddiaz-design), changed", license="CC-BY-NC-SA-4.0")), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    js = json.dumps(g, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    open(OUT + name + ".glb", "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob))
    json.dump(dict(name=name, materials={k: dict(material=MATS[k][0], color=list(MATS[k][1]), reflectance=MATS[k][2], transparency=MATS[k][3] if len(MATS[k]) > 3 else 0, shadow=len(MATS[k]) < 4) for k in keys}, objects=objs, **extra), open(OUT + name + ".json", "w"))
    print(name, sum(o["triangles"] for o in objs), "triangles;", ", ".join(f"{k} {sum(o['triangles'] for o in objs if o['key'] == k)}" for k in keys))


def main():
    parts = [o for o in load(sys.argv[1]) if o["mat"] not in DROP_MATS and o["node"] not in DROP]
    A = np.vstack([o["P"] for o in parts]); s = LENGTH / np.ptp(A[:, 2])
    for o in parts:                                                        # the original looks along +Z
        P, N = o["P"] * s, o["N"]; o["P"], o["N"] = np.stack([P[:, 2], P[:, 1], -P[:, 0]], 1), np.stack([N[:, 2], N[:, 1], -N[:, 0]], 1); o["key"] = KEY[o["mat"]]
    wheel, body = [o for o in parts if o["mat"] in WHEEL], [o for o in parts if o["mat"] not in WHEEL]
    Q = np.vstack([used(o)["P"] for o in wheel if o["key"] == "Tire"]); half = Q[:, 0].mean(); hubs = {}
    for end, e in (("F", Q[:, 0] > half), ("R", Q[:, 0] < half)):
        for side, d in (("L", Q[:, 2] < 0), ("R", Q[:, 2] > 0)): T = Q[e & d]; hubs[end + side] = (T.min(0) + T.max(0)) / 2; size = np.ptp(T, axis=0)
    mid, ground = (hubs["FR"][0] + hubs["RR"][0]) / 2, hubs["FR"][1] - size[1] / 2; O = np.array([mid, ground, 0])
    one = []
    for o in wheel:
        q = used({**o, "I": o["I"][(np.hypot(*(o["P"][o["I"]] - hubs["FR"]).transpose(2, 0, 1)[[0, 2]]) < .6).all(1)]}); q["P"] = q["P"] - hubs["FR"]; one.append(q)
    for o in body: o["P"] = o["P"] - O
    for o in [o for o in body if o["key"] == "Paint"]:                     # mirror caps: dark grey on this car
        T = o["P"][o["I"]]; cap = ((abs(T[:, :, 2]) > .9) & (T[:, :, 1] > .88) & (T[:, :, 0] > 0)).all(1)
        if cap.any(): body.append(used({**o, "I": o["I"][cap], "key": "Cap", "mat": "Cap"})); o["I"] = o["I"][~cap]
    print("scale", s, "wheelbase", hubs["FR"][0] - hubs["RR"][0], "tyre", size, {k: (v - O).round(3).tolist() for k, v in hubs.items()})
    write("Bmw420iWheel", thin(one), {})
    B = np.vstack([o["P"] for o in body if o["key"] == "Paint"]); print("size", B.min(0), B.max(0))
    lamp = lambda f: [(lambda q: [round(float(v), 3) for v in q.mean(0)])((lambda P: P[P[:, 2] * z > 0])(np.vstack([used(o)["P"] for o in body if f(o)]))) for z in (-1, 1)]
    write("Bmw420i", thin(body), dict(wheels={k: (v - O).round(4).tolist() for k, v in hubs.items()}, radius=round(float(size[1] / 2), 4), width=round(float(size[2]), 4),
          seats=[[-.2, .42, -.37], [-.2, .42, .37], [-1.05, .46, -.37], [-1.05, .46, .37]], headlights=lamp(lambda o: o["mat"] == "front_GL"), taillights=lamp(lambda o: o["mat"] == "lambert20SG")))


main()
