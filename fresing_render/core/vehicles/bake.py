"""A vehicle's shape as plain arrays, near, light and far, kept on disk (task 0836b; no Blender).

``bake(sp)`` makes it (a few seconds), ``cached(sp, folder)`` takes it from ``folder`` when it was made before. The file's name holds the
shape's choices and ``CODE``: raise that number when the tools change what every shape looks like.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import asdict, replace

import numpy as np

from . import kit, looks, spec
from .far import far

CODE = 1
NEAR, LIGHT = 60000, 6000
FAR_LAMPS = ("dipped", "daytime", "indicator", "stop", "tail", "beacon")       # what still shows from far away


def _spray(V, N, axles):
    """0 … 1: where the wheels throw the road's water – fans behind each wheel, and over the back."""
    f = np.zeros(len(V))
    for a in axles:
        for s in (1, -1):
            d = a.x - V[:, 0]
            back = np.clip(d, 0, 9)
            up = V[:, 2] / (a.r * 1.1 + back * .55)
            f += np.where(d > -a.r * .6, np.exp(-back / .75) * np.clip(1 - up, 0, 1) * (V[:, 1] * s > 0), 0)
    rear = V[:, 0].min()
    f += .45 * (N[:, 0] < -.5) * (V[:, 0] < rear + .7) * np.clip(1.15 - V[:, 2] / 3, 0, 1)        # the back lies in the vehicle's own wake
    return np.clip(f, 0, 1)


def _arrays(parts, m, rest):
    """Parts as one mesh."""
    n, T, out = 0, [], {}
    for p in parts:
        T.append(p.T + n)
        n += len(p.V)
    count = [len(p.T) for p in parts]
    names = sorted({p.lamp for p in parts if p.lamp})
    R = np.concatenate([rest[id(p)] if id(p) in rest else p.V for p in parts])
    out["V"], out["N"] = np.concatenate([p.V for p in parts]).astype("f4"), np.concatenate([p.N for p in parts]).astype("f4")
    out["T"] = np.concatenate(T).astype("i4")
    out["mat"] = np.repeat([looks.KEYS.index(p.mat) for p in parts], count).astype("i2")
    out["zone"] = np.repeat([p.zone for p in parts], count).astype("i1")
    out["lamp"] = np.repeat([names.index(p.lamp) + 1 if p.lamp else 0 for p in parts], count).astype("i2")
    out["rest"] = R.astype("f4")
    out["spray"] = _spray(R, out["N"], m.axles).astype("f4")
    out["uv"] = np.concatenate([p.uv if p.uv is not None else np.zeros((len(p.V), 2)) for p in parts]).astype("f4")
    return out, names


def model(sp: dict, level: str, split: bool = False) -> kit.Model:
    """The kind's shape at a level, within its limit of triangles."""
    with kit.at_level(level):
        m = spec.get(sp["kind"]).make(sp, level, split)
        m.parts = kit.within(m.parts, NEAR) if level == "near" else kit.within(kit.light_only(m.parts), LIGHT)
    return m


def bake(sp: dict, split: bool = False) -> dict:
    """{"meta": {...}, "near": {...}, "light": {...}, "far": {...}}. ``split``: near and light per part that moves (``"near:door_fl"``),
    each about its own hinge, no far shape."""
    from ..lamps import shape as lamp_shape
    near, light = model(sp, "near", split), model(sp, "light", split)
    lamps = clear_of_nose(near)
    size = spec.get(sp["kind"]).size(sp)
    out = {}
    meta = {"lamps": [asdict(p) for p in lamps], "names": {}, "size": asdict(size), "pivots": {},
            "axles": [asdict(a) for a in near.axles], "doors": {k: asdict(d) for k, d in near.doors.items()},
            "logo": near.logo, "steer": near.steer}
    for name, m in (("near", near), ("light", light)):
        if not split:
            out[name], meta["names"][name] = _arrays(m.parts, m, {})
            continue
        for node in sorted({p.node for p in m.parts}):
            ps = [p for p in m.parts if p.node == node]
            at = pivot(near, node)
            rest, moved = {}, []
            for p in ps:
                q = p.moved(t=-at)
                rest[id(q)] = p.V
                moved.append(q)
            out[f"{name}:{node}"], meta["names"][f"{name}:{node}"] = _arrays(moved, m, rest)
            meta["pivots"][node] = at.tolist()
    if not split:
        L = [p for p in lamps if p.kind in FAR_LAMPS]
        pts, tri, own, names, n = [], [], [], [], 0
        for p in L:
            a, faces, keys = lamp_shape(p, "far")
            names.append(keys[0].rpartition(":")[0])
            for f, k in zip(faces, keys):
                if k.endswith(":housing") or p.kind == "beacon" and len(f) > 4:
                    continue
                for i in range(1, len(f) - 1):
                    tri.append((n + f[0], n + f[i], n + f[i + 1]))
                    own.append(len(names))
            lift = np.asarray(p.aim, float) * (clearance(near, p) if p.kind != "beacon" else 0)
            pts += [tuple(np.asarray(q, float) + lift) for q in a]
            n += len(a)
        out["far"] = far(near, near.parts, len(tri))
        out["far"].update(lamp_V=np.array(pts, "f4").reshape(-1, 3), lamp_T=np.array(tri, "i4").reshape(-1, 3), lamp=np.array(own, "i2"))
        meta["names"]["far"] = [f"{x}:face" for x in names]
    out["meta"] = meta
    return out


def clear_of_nose(m) -> list:
    """The lamps with how far the vehicle stands out before each: the light a pair shares must not shine inside the bodywork."""
    V = np.concatenate([p.V for p in m.parts if p.node == "body"] or [p.V for p in m.parts])
    out = []
    for p in m.lamps:
        a = p.aim[0]
        if abs(a) > .9:
            here = V[(np.abs(V[:, 2] - p.at[2]) < .22) & (np.abs(V[:, 1]) < .6)]
            if len(here):
                p = replace(p, ahead=round(max(0.0, float((here[:, 0] * np.sign(a)).max()) - p.at[0] * np.sign(a) + .03), 3))
        out.append(p)
    return out


def clearance(m, p) -> float:
    """How far the bodywork right around a lamp stands before its middle: the far shape's lamp lies on it."""
    a, r = np.asarray(p.aim, float), .5 * max(p.w, p.h) + .06
    V = np.concatenate([q.V for q in m.parts if q.node == "body"]) - p.at
    d = V @ a
    here = d[(np.linalg.norm(V - d[:, None] * a, axis=1) < r) & (np.abs(d) < .3)]
    return float(max(0.0, here.max())) + .04 if len(here) else .04


def pivot(m, node) -> np.ndarray:
    """Where a part turns: a wheel about its middle, a door about its hinge, the steering wheel about its middle."""
    if node in m.doors:
        return np.array(m.doors[node].pivot, float)
    for a in m.axles:
        for side, name in a.wheels.items():
            if name == node:
                return np.array([a.x, a.y if side == "L" else -a.y, a.r], float)
    if node == "steer" and m.steer:
        return np.array(m.steer[0], float)
    return np.zeros(3)


# --------------------------------------------------------------------------------------------- kept on disk
def file_name(sp: dict, split: bool = False) -> str:
    key = f"{CODE}|{int(split)}|{spec.shape_key(sp)}"
    return f"{sp['kind']}_{hashlib.sha256(key.encode()).hexdigest()[:16]}.npz"


def save(path: str, got: dict) -> None:
    flat = {f"{g}/{k}": v for g, a in got.items() if g != "meta" for k, v in a.items()}
    flat["meta"] = np.frombuffer(json.dumps(got["meta"]).encode(), np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".npz", dir=os.path.dirname(path))
    with os.fdopen(fd, "wb") as f:
        np.savez_compressed(f, **flat)
    os.replace(tmp, path)


def load(path: str) -> dict | None:
    """The arrays of a file, or None when it is not there or not whole."""
    try:
        with np.load(path, allow_pickle=False) as z:
            out = {"meta": json.loads(z["meta"].tobytes().decode())}
            for k in z.files:
                if k != "meta":
                    g, _, n = k.partition("/")
                    out.setdefault(g, {})[n] = z[k]
        return out
    except Exception:       # noqa: BLE001 – a half-written or foreign file: make it again
        return None


def cached(sp: dict, folder: str = "", split: bool = False) -> dict:
    """The shape from ``folder``, made and kept there when it is not in it; ``folder`` "" = not kept."""
    path = os.path.join(folder, file_name(sp, split)) if folder else ""
    got = load(path) if path else None
    if got is None:
        got = bake(sp, split)
        if path:
            try:
                save(path, got)
            except OSError:
                pass                                             # a full or read-only disk: it is made again next time
    return got
