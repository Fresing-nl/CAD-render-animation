"""Round 2: a middle level for every plant: a quarter of its leaves, each twice as wide, and a thinner trunk.   lighter_trees.py <map folder>"""
import json, os, struct, sys
import numpy as np
from glb import Glb
f = os.path.join(sys.argv[1], "plants.glb")
raw = open(f, "rb").read()
n = struct.unpack("<I", raw[12:16])[0]
d, b = json.loads(raw[20:20 + n]), raw[28 + n:]


def arr(i):
    a = d["accessors"][i]
    v = d["bufferViews"][a["bufferView"]]
    t = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
    k = {"SCALAR": 1, "VEC3": 3}[a["type"]]
    return np.frombuffer(b, t, a["count"] * k, v["byteOffset"]).reshape(-1, k)


back = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1).astype(float)
g, mats, rng = Glb(), [], np.random.default_rng(1)
for m in d["materials"]:
    p = m["pbrMetallicRoughness"]
    mats.append(g.material(m["name"], p["baseColorFactor"], p["roughnessFactor"], double=m.get("doubleSided", False)))
count = {}
for m in d["meshes"]:
    if "_MID" in m["name"]:
        continue
    levels = {m["name"]: []}
    if m["name"].endswith("_FAR"):
        levels[m["name"].replace("_FAR", "_MID")] = []
    for q in m["primitives"]:
        V, N, T = back(arr(q["attributes"]["POSITION"])), back(arr(q["attributes"]["NORMAL"])), arr(q["indices"]).reshape(-1, 3).astype(int)
        levels[m["name"]].append((q["material"], V, N, None, T))
        if len(levels) == 1:
            continue
        # lumps that belong together (a leaf): points at the same place
        _, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True)
        root, I = np.arange(inv.max() + 1), inv.ravel()[T]
        while True:
            new = root.copy()
            lo = root[I].min(1)
            for c in range(3):
                np.minimum.at(new, I[:, c], lo)
            new = new[new]
            if (new == root).all():
                break
            root = new
        lump = root[I[:, 0]]
        ids = np.unique(lump)
        if d["materials"][q["material"]]["name"].startswith("bark"):
            size = np.array([np.ptp(V[T[lump == i]].reshape(-1, 3), 0).max() for i in ids])          # the trunk and the thick branches only
            some = ids[np.argsort(-size)[:max(1, len(ids) // 4)]]
            keep = np.isin(lump, some)
            levels[m["name"].replace("_FAR", "_MID")].append((q["material"], V, N, None, T[keep]))
        else:
            some = rng.permutation(ids)[:max(1, len(ids) // 4)] if len(ids) > 8 else ids
            keep = np.isin(lump, some)
            t = T[keep]
            P, NN = V[t].reshape(-1, 3), N[t].reshape(-1, 3)
            L = np.repeat(np.searchsorted(np.sort(some), lump[keep]), 3)
            c = np.stack([np.bincount(L, P[:, k]) / np.bincount(L) for k in range(3)], 1)
            levels[m["name"].replace("_FAR", "_MID")].append((q["material"], c[L] + (P - c[L]) * (1.9 if len(ids) > 8 else 1), NN, None, np.arange(len(P)).reshape(-1, 3)))
    for nm, L in levels.items():
        g.node(nm, g.mesh(nm, L))
        count[nm] = sum(len(x[4]) for x in L)
g.save(f)
print(sys.argv[1], count)
