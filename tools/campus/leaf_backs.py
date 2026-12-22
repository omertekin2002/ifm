"""Give the leaf cards in Trees.glb back faces that keep the front's outward normals.

Roblox's DoubleSided flips the normal on back faces, which lights random cards from the wrong side. Real back faces
sharing the same vertices shade the crown as one volume.
  python3 -I tools/campus/leaf_backs.py studio/uploads/trees/Trees.glb studio/uploads/trees/v2/Trees.glb
"""
import json, struct, sys

raw = open(sys.argv[1], "rb").read()
assert raw[:4] == b"glTF"
n = struct.unpack_from("<I", raw, 12)[0]
G = json.loads(raw[20:20 + n])
m = struct.unpack_from("<I", raw, 20 + n)[0]
B = bytearray(raw[28 + n:28 + n + m])
SIZE = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}
for mesh in G["meshes"]:
    if not mesh["name"].endswith("_Leaves"):
        continue
    for p in mesh["primitives"]:
        a = G["accessors"][p["indices"]]
        v = G["bufferViews"][a["bufferView"]]
        c, w = SIZE[a["componentType"]]
        idx = struct.unpack_from(f"<{a['count']}{c}", B, v.get("byteOffset", 0) + a.get("byteOffset", 0))
        back = [i for t in range(0, len(idx), 3) for i in (idx[t], idx[t + 2], idx[t + 1])]
        B += b"\0" * (-len(B) % 4)
        G["bufferViews"].append({"buffer": 0, "byteOffset": len(B), "byteLength": 2 * len(idx) * w, "target": 34963})
        B += struct.pack(f"<{2 * len(idx)}{c}", *idx, *back)
        G["accessors"].append({"bufferView": len(G["bufferViews"]) - 1, "componentType": a["componentType"], "count": 2 * len(idx), "type": "SCALAR"})
        p["indices"] = len(G["accessors"]) - 1
        print(mesh["name"], len(idx) // 3, "->", 2 * len(idx) // 3)
B += b"\0" * (-len(B) % 4)
G["buffers"][0]["byteLength"] = len(B)
j = json.dumps(G, separators=(",", ":")).encode()
j += b" " * (-len(j) % 4)
with open(sys.argv[2], "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(B)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(B), b"BIN\0") + B)
