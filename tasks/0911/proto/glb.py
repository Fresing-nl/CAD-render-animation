"""Study 0911 (never app code): a very small glTF writer for the prototype. In: Fresing's metres, Z up; out: glTF, Y up."""
from __future__ import annotations

import io
import json
import struct

import numpy as np


def yup(a):
    """(x, y, z) of Fresing -> (x, z, -y) of glTF and Godot."""
    a = np.asarray(a, float)
    return np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def png(a) -> bytes:
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(np.asarray(a, np.uint8)).save(b, "PNG", optimize=True)
    return b.getvalue()


class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.d = {"asset": {"version": "2.0", "generator": "Fresing study 0911"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [],
                  "materials": [], "accessors": [], "bufferViews": [], "images": [], "textures": [], "samplers": []}
        self.tris = 0

    def view(self, data, target=None):
        self.bin += b"\0" * (-len(self.bin) % 4)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        self.bin += data
        self.d["bufferViews"].append(v)
        return len(self.d["bufferViews"]) - 1

    def acc(self, a, kind, ct, target, mm=False):
        r = {"bufferView": self.view(a.tobytes(), target), "componentType": ct, "count": len(a), "type": kind}
        if mm:
            r["min"], r["max"] = a.min(0).tolist(), a.max(0).tolist()
        self.d["accessors"].append(r)
        return len(self.d["accessors"]) - 1

    def picture(self, data: bytes, mime="image/png", nearest=False):
        self.d["images"].append({"bufferView": self.view(data), "mimeType": mime})
        self.d["samplers"].append({"magFilter": 9728, "minFilter": 9728} if nearest else {"magFilter": 9729, "minFilter": 9987})
        self.d["textures"].append({"source": len(self.d["images"]) - 1, "sampler": len(self.d["samplers"]) - 1})
        return len(self.d["textures"]) - 1

    def material(self, name, color=(1, 1, 1, 1), rough=.8, metal=0., tex=None, orm=None, alpha=None, double=False, emit=None):
        p = {"baseColorFactor": [float(x) for x in color], "roughnessFactor": float(rough), "metallicFactor": float(metal)}
        if tex is not None:
            p["baseColorTexture"] = {"index": tex}
        if orm is not None:
            p["metallicRoughnessTexture"] = {"index": orm}
        m = {"name": name, "pbrMetallicRoughness": p}
        if alpha:
            m["alphaMode"] = alpha
        if double:
            m["doubleSided"] = True
        if emit:
            m["emissiveFactor"] = list(emit)
        self.d["materials"].append(m)
        return len(self.d["materials"]) - 1

    def mesh(self, name, prims):
        """prims: [(material, V, N, UV | None, T)] in Fresing's axes."""
        out = []
        for mat, V, N, UV, T in prims:
            if not len(T):
                continue
            used, inv = np.unique(np.asarray(T).ravel(), return_inverse=True)
            self.tris += len(T)
            at = {"POSITION": self.acc(yup(np.asarray(V)[used]).astype("<f4"), "VEC3", 5126, 34962, True),
                  "NORMAL": self.acc(yup(np.asarray(N)[used]).astype("<f4"), "VEC3", 5126, 34962)}
            if UV is not None:
                at["TEXCOORD_0"] = self.acc(np.asarray(UV)[used].astype("<f4"), "VEC2", 5126, 34962)
            ix = inv.astype("<u4") if len(used) > 65000 else inv.astype("<u2")
            out.append({"attributes": at, "indices": self.acc(ix, "SCALAR", 5125 if len(used) > 65000 else 5123, 34963), "material": mat})
        self.d["meshes"].append({"name": name, "primitives": out})
        return len(self.d["meshes"]) - 1

    def node(self, name, mesh=None, at=(0, 0, 0), parent=None, turn=None):
        n = {"name": name, "translation": yup(at).tolist()}
        if mesh is not None:
            n["mesh"] = mesh
        if turn is not None:                       # 3 x 3 in Fresing's axes
            A = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)
            M = np.eye(4)
            M[:3, :3] = A @ np.asarray(turn, float) @ A.T
            M[:3, 3] = yup(at)
            n = {"name": name, "matrix": M.T.ravel().tolist(), **({"mesh": mesh} if mesh is not None else {})}
        self.d["nodes"].append(n)
        k = len(self.d["nodes"]) - 1
        if parent is None:
            self.d["scenes"][0]["nodes"].append(k)
        else:
            self.d["nodes"][parent].setdefault("children", []).append(k)
        return k

    def save(self, path):
        d = {k: v for k, v in self.d.items() if v != []}
        d["buffers"] = [{"byteLength": len(self.bin)}]
        j = json.dumps(d, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        b = bytes(self.bin) + b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(b)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(b), 0x004E4942) + b)
        return 28 + len(j) + len(b)


class Palette:
    """All plain looks of a vehicle as two tiny pictures (one pixel a look): the whole vehicle is one material, its panes a second."""

    def __init__(self, g: Glb, rows: dict, glass: dict):
        """rows: key -> (colour linear, roughness, metal)."""
        self.keys = list(rows)
        n = len(self.keys)
        col = np.array([srgb(rows[k][0]) * 255 for k in self.keys]).round()[None]
        orm = np.array([(255, rows[k][1] * 255, rows[k][2] * 255) for k in self.keys]).round()[None]
        self.u = {k: ((i + .5) / n, .5) for i, k in enumerate(self.keys)}
        self.solid = g.material("palette", rough=1, metal=1, tex=g.picture(png(col), nearest=True), orm=g.picture(png(orm), nearest=True))
        self.glass = g.material("glass", (.05, .07, .07, .35), .05, 0, alpha="BLEND", double=True) if glass else None
        self.panes = set(glass)

    def prims(self, rows):
        """rows: [(key, V, N, T)] -> at most two primitives."""
        out = []
        for mat, want in ((self.solid, False), (self.glass, True)):
            vs, ns, us, ts, n = [], [], [], [], 0
            for k, V, N, T in rows:
                if (k in self.panes) != want or not len(T):
                    continue
                vs.append(V); ns.append(N); ts.append(np.asarray(T) + n)
                us.append(np.tile(self.u.get(k, (0, 0)), (len(V), 1)))
                n += len(V)
            if vs:
                out.append((mat, np.concatenate(vs), np.concatenate(ns), np.concatenate(us), np.concatenate(ts)))
        return out
