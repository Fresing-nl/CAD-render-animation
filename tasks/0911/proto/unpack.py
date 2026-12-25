"""The app's own web export says "needs KHR_mesh_quantization" (points as whole numbers); Godot 4.8 refuses such a file.
This writes the same .glb with ordinary numbers.   python3 unpack.py in.glb out.glb"""
import json, re, struct, sys
import numpy as np
T = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(d, B, i):
    a = d["accessors"][i]; v = d["bufferViews"][a["bufferView"]]
    t, n = np.dtype(T[a["componentType"]]), N[a["type"]]
    o, st = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride") or t.itemsize * n
    x = np.ndarray((a["count"], n), t, B, o, (st, t.itemsize)).copy()
    return x


def main(src, dst):
    b = open(src, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    d, B = json.loads(b[20:20 + n]), b[20 + n + 8:]
    out, done = bytearray(B), {}
    for m in d["meshes"]:
        for p in m["primitives"]:
            for k, i in p["attributes"].items():
                a = d["accessors"][i]
                if a["componentType"] == 5126 or i in done or k.startswith(("JOINTS", "COLOR")):
                    continue
                x = read(d, B, i).astype(np.float32)
                if a.get("normalized"):
                    x = np.maximum(x / {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}[a["componentType"]], -1)
                if k == "NORMAL":
                    x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
                while len(out) % 4:
                    out.append(0)
                d["bufferViews"].append({"buffer": 0, "byteOffset": len(out), "byteLength": x.nbytes, "target": 34962})
                out += x.astype("<f4").tobytes()
                a.update(bufferView=len(d["bufferViews"]) - 1, componentType=5126)
                a.pop("normalized", None); a.pop("byteOffset", None)
                if "min" in a:
                    a["min"], a["max"] = x.min(0).tolist(), x.max(0).tolist()
                done[i] = 1
    for k in ("extensionsUsed", "extensionsRequired"):
        d[k] = [e for e in d.get(k, []) if e != "KHR_mesh_quantization"]
        if not d[k]:
            d.pop(k)
    seen = {}                                                  # every name once, with letters every engine keeps
    for x in d["nodes"]:
        if x.get("name"):
            c = seen[x["name"]] = seen.get(x["name"], -1) + 1
            x["name"] = re.sub(r'[.:@/"%]', "_", x["name"]) + (f"_{c:03d}" if c else "")
    # only the pieces still used
    keep = sorted({a["bufferView"] for a in d["accessors"] if "bufferView" in a} | {i["bufferView"] for i in d.get("images", []) if "bufferView" in i})
    new, views = bytearray(), []
    for k in keep:
        v = d["bufferViews"][k]
        while len(new) % 4:
            new.append(0)
        o = v.get("byteOffset", 0)
        views.append({**v, "byteOffset": len(new)})
        new += out[o:o + v["byteLength"]]
    at = {k: i for i, k in enumerate(keep)}
    for a in d["accessors"] + d.get("images", []):
        if "bufferView" in a:
            a["bufferView"] = at[a["bufferView"]]
    while len(new) % 4:
        new.append(0)
    d["bufferViews"], d["buffers"] = views, [{"byteLength": len(new)}]
    j = json.dumps(d, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
    open(dst, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(new)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(new), b"BIN\0") + new)
    print(src, len(b), "->", 28 + len(j) + len(new))


main(*sys.argv[1:3])
