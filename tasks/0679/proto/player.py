"""Task 0679 prototype: a stand-in "reference player" – what a game engine does with the export, in plain Python.

Godot's release binaries could not be fetched on the web machine (godotengine.org and Godot's GitHub releases were
refused by the session's proxy, 14 Dec 2026), so this does the engine's part with a glTF reader (pygltflib) + NumPy:

* loads ``model.glb`` and ``machine.json`` (no Blender, no Fresing Render code);
* builds each joint from the machine file: its frame node, its motion node, the axis (the frame node's local +Z in
  Fresing's frame, turned into the file's frame by the model entry's ``from_fresing`` matrix);
* sets joints by a **function** (lead-motion rows, the same formulas as the app) or by **PLC tags** (the map's scale /
  offset / sign), works out every node's world matrix, and
* ``check``: compares the parts' places with what Blender itself gave at the same function positions (export.json);
* ``draw``: a small software picture (NumPy z-buffer) of a pose, for the report.

  PYTHONPATH=<pylib> python3 player.py check <out dir>
  PYTHONPATH=<pylib> python3 player.py draw <out dir> <function> <position %> <png>
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np

EASE = {
    "LINEAR": lambda p: p,
    "EASE_IN": lambda p: 1.0 - math.cos(p * math.pi / 2),
    "EASE_OUT": lambda p: math.sin(p * math.pi / 2),
    "SMOOTH": lambda p: 0.5 - 0.5 * math.cos(math.pi * p),
}


def _quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _axis_angle(a, t):
    a = np.asarray(a, float) / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k


class Machine:
    def __init__(self, folder, model_kind="gltf"):
        import pygltflib
        t0 = time.time()
        self.doc = json.load(open(os.path.join(folder, "machine.json")))
        entry = next(m for m in self.doc["model"] if m["kind"] == model_kind)
        self.C = np.array(entry.get("from_fresing", np.eye(3).tolist()), float)    # Fresing → file coordinates
        self.g = pygltflib.GLTF2().load(os.path.join(folder, entry["file"]))
        self.blob = self.g.binary_blob()
        nodes = self.g.nodes
        self.by_name = {n.name: i for i, n in enumerate(nodes)}
        self.parent = {}
        for i, n in enumerate(nodes):
            for c in n.children or []:
                self.parent[c] = i
        self.local0 = [self._local(n) for n in nodes]
        self.order = self._order()
        self.joints = {}
        for j in self.doc["joints"]:
            axis = self.C @ np.array(j.get("axis_local", [0.0, 0.0, 1.0]))
            self.joints[j["id"]] = {"kind": j["kind"], "motion": self.by_name[j["motion_node"]], "axis": axis,
                                    "limits": j.get("limits"), "value": float(j.get("home", 0.0))}
        self.functions = {f["id"]: f for f in self.doc.get("functions", [])}
        self.load_s = time.time() - t0

    @staticmethod
    def _local(n):
        if n.matrix:
            return np.array(n.matrix, float).reshape(4, 4).T
        m = np.eye(4)
        s = np.diag(n.scale or [1, 1, 1])
        r = _quat(n.rotation) if n.rotation else np.eye(3)
        m[:3, :3] = r @ s
        m[:3, 3] = n.translation or [0, 0, 0]
        return m

    def _order(self):
        seen, out = set(), []

        def visit(i):
            if i in seen:
                return
            if i in self.parent:
                visit(self.parent[i])
            seen.add(i)
            out.append(i)
        for i in range(len(self.g.nodes)):
            visit(i)
        return out

    # --- the joints' values -------------------------------------------------------------------------------------------
    def set_joint(self, name, v):
        j = self.joints[name]
        if j["limits"]:
            v = min(max(v, j["limits"][0]), j["limits"][1])
        j["value"] = v

    def function_values(self, fid, pct, depth=0):
        """{joint: value} of a function at a position (%) – the rows' rule of the machine file (= the app's)."""
        out = {}
        if depth > 8:
            return out
        for r in self.functions[fid]["rows"]:
            a, b = sorted((float(r.get("start", 0)), float(r.get("end", 100))))
            p = min(max(pct, 0.0), 100.0)
            share = (1.0 if p >= b else 0.0) if b - a < 1e-9 else EASE[r.get("easing", "SMOOTH")]((min(max((p - a) / (b - a), 0), 1)))
            if r.get("kind") == "LEAD":
                if p < a and out:
                    continue
                sub = r["from"] + (r["to"] - r["from"]) * share
                for k, v in self.function_values(r["child"], sub, depth + 1).items():
                    if p >= a or k not in out:
                        out[k] = v
            else:
                v = r["v0"] + (r["v1"] - r["v0"]) * share
                if p >= a or r["joint"] not in out:
                    out[r["joint"]] = v
        return out

    def set_function(self, fid, pct):
        for k, v in self.function_values(fid, pct).items():
            self.set_joint(k, v)

    def set_tags(self, tags: dict):
        for m in self.doc.get("signals", {}).get("map", []):
            if m.get("joint") and m["tag"] in tags:
                self.set_joint(m["joint"], (tags[m["tag"]] - m.get("offset", 0.0)) * m.get("scale", 1.0) * m.get("sign", 1))

    # --- the scene ----------------------------------------------------------------------------------------------------
    def world(self):
        local = list(self.local0)
        for j in self.joints.values():
            m = np.eye(4)
            if j["kind"] == "slide":
                m[:3, 3] = j["axis"] * j["value"]
            else:
                m[:3, :3] = _axis_angle(j["axis"], j["value"])
            local[j["motion"]] = self.local0[j["motion"]] @ m
        w = [None] * len(local)
        for i in self.order:
            w[i] = local[i] if i not in self.parent else w[self.parent[i]] @ local[i]
        return w

    def to_fresing(self, p):
        return self.C.T @ p

    # --- a software picture -------------------------------------------------------------------------------------------
    def triangles(self, world):
        import pygltflib
        tris, cols = [], []
        mats = self.g.materials
        for i, n in enumerate(self.g.nodes):
            if n.mesh is None:
                continue
            inst = [np.eye(4)]
            ext = (n.extensions or {}).get("EXT_mesh_gpu_instancing")
            if ext:
                tr = self._acc(ext["attributes"].get("TRANSLATION"))
                ro = self._acc(ext["attributes"].get("ROTATION"))
                sc = self._acc(ext["attributes"].get("SCALE"))
                inst = []
                for k in range(len(tr)):
                    m = np.eye(4)
                    m[:3, :3] = (_quat(ro[k]) if ro is not None else np.eye(3)) @ np.diag(sc[k] if sc is not None else [1, 1, 1])
                    m[:3, 3] = tr[k]
                    inst.append(m)
            for prim in self.g.meshes[n.mesh].primitives:
                pos = self._acc(prim.attributes.POSITION)
                idx = self._acc(prim.indices).reshape(-1, 3) if prim.indices is not None else np.arange(len(pos)).reshape(-1, 3)
                c = [0.6, 0.6, 0.6]
                if prim.material is not None and mats[prim.material].pbrMetallicRoughness:
                    c = mats[prim.material].pbrMetallicRoughness.baseColorFactor[:3]
                for m in inst:
                    M = world[i] @ m
                    p = pos @ M[:3, :3].T + M[:3, 3]
                    tris.append(p[idx])
                    cols.append(np.repeat([c], len(idx), axis=0))
        return np.concatenate(tris), np.concatenate(cols)

    def _acc(self, k):
        if k is None:
            return None
        import pygltflib
        a = self.g.accessors[k]
        bv = self.g.bufferViews[a.bufferView]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a.type]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a.componentType]
        off = (bv.byteOffset or 0) + (a.byteOffset or 0)
        arr = np.frombuffer(self.blob, dtype=dt, count=a.count * n, offset=off)
        return arr.reshape(a.count, n) if n > 1 else arr


def draw(m, png, w=1200, h=800, eye=(2.4, -2.9, 2.2), target=(0.25, 0.0, 0.5)):
    """A z-buffered software picture (flat shading by the light from the camera's side). Camera in Fresing's frame."""
    world = m.world()
    tris, cols = m.triangles(world)
    tris = tris @ m.C            # file → Fresing (C is orthonormal: C⁻¹ = Cᵀ, points are rows)
    e, t = np.array(eye, float), np.array(target, float)
    f = (t - e) / np.linalg.norm(t - e)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    rel = tris - e
    x, y, z = rel @ r, rel @ u, rel @ f
    ok = (z > 0.05).all(axis=1)
    pu, pv = (x / z)[ok], (y / z)[ok]                     # fit the picture round the model (90 % of the frame)
    fl = 0.9 * min(w / (pu.max() - pu.min()), h / (pv.max() - pv.min()))
    cu, cv = (pu.max() + pu.min()) / 2, (pv.max() + pv.min()) / 2
    sx = w / 2 + fl * (x / z - cu)
    sy = h / 2 - fl * (y / z - cv)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    light = np.array([0.4, -0.6, 0.7]); light /= np.linalg.norm(light)
    shade = 0.35 + 0.65 * np.abs(n @ light)
    col = np.clip(cols ** (1 / 2.2) * shade[:, None], 0, 1)
    img = np.full((h, w, 3), [0.93, 0.94, 0.95])
    zb = np.full((h, w), np.inf)
    for k in np.argsort(-z.mean(axis=1)):
        X, Y, Z = sx[k], sy[k], z[k]
        if (Z <= 0.05).any():
            continue
        x0, x1 = int(max(math.floor(X.min()), 0)), int(min(math.ceil(X.max()), w - 1))
        y0, y1 = int(max(math.floor(Y.min()), 0)), int(min(math.ceil(Y.max()), h - 1))
        if x0 > x1 or y0 > y1:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
        if abs(d) < 1e-12:
            continue
        a = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / d
        b = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / d
        c = 1 - a - b
        inside = (a >= 0) & (b >= 0) & (c >= 0)
        zz = a * Z[0] + b * Z[1] + c * Z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        put = inside & (zz < sub)
        sub[put] = zz[put]
        img[y0:y1 + 1, x0:x1 + 1][put] = col[k]
    _png(png, (img * 255).astype(np.uint8))
    return len(tris)


def _png(path, a):
    import struct
    import zlib
    raw = b"".join(b"\x00" + a[i].tobytes() for i in range(a.shape[0]))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def check(folder):
    m = Machine(folder)
    ref = json.load(open(os.path.join(folder, "export.json")))["check"]
    worst = 0.0
    rows = []
    for c in ref:
        for k, v in m.function_values(c["function"], c["position"]).items():
            if abs(v - c["joints"][k]) > 1e-5:
                rows.append(f"value {c['function']} {c['position']} {k}: {v} vs Blender {c['joints'][k]}")
        for j in m.joints:
            m.set_joint(j, c["joints"][j])           # Blender's own joint values (also those the function leaves)
        w = m.world()
        for jn, node in c["nodes"].items():
            p = m.to_fresing(w[m.by_name[node]][:3, 3])
            e = float(np.linalg.norm(p - np.array(c["places"][jn])))
            worst = max(worst, e)
    return {"load s": round(m.load_s, 3), "checks": len(ref), "worst place error m": worst, "value problems": rows}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "check":
        print(json.dumps(check(a[1]), indent=1))
    elif a[0] == "draw":
        m = Machine(a[1])
        m.set_function(a[2], float(a[3]))
        t0 = time.time()
        n = draw(m, a[4])
        print(json.dumps({"triangles": n, "draw s": round(time.time() - t0, 2),
                          "joints": {k: round(j["value"], 4) for k, j in m.joints.items()}}))
