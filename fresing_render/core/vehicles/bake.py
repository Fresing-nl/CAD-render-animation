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

from . import kit, lettering, looks, spec
from .far import LIMIT, far

CODE = 7
NEAR, LIGHT = 60000, 6000
FAR_LAMPS = ("dipped", "daytime", "indicator", "stop", "tail", "beacon")       # what still shows from far away
CODE = f"{CODE}.w1"                     # w1: the wheels stand on the road (0888d; beside the number, because 0979 raised that one at the same time)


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


def _share(a):
    """Keep immutable baked buffers once. Never alias a moved hinge or a different UV.
    The on-disk arrays stay independent for older readers.
    """
    if ("rest" in a and "V" in a and a["rest"].dtype == a["V"].dtype == np.float32
            and (a["rest"] is a["V"] or np.array_equal(a["rest"].view("u4"), a["V"].view("u4")))):
        a["rest"] = a["V"]
        a["rest"].flags.writeable = False
    for name in ("uv", "lamp", "zone", "mat", "spray"):
        col = a.get(name)
        if col is None or len(col) < 2 or not col.strides[0]:
            continue
        bits = col.view("u4") if col.dtype == np.float32 else col
        if np.all(bits == bits[0]):
            a[name] = np.broadcast_to(col[:1].copy(), col.shape)
    return a


def _arrays(parts, m, rest):
    """Parts as one mesh."""
    n, T, out = 0, [], {}
    for p in parts:
        T.append(p.T + n)
        n += len(p.V)
    count = [len(p.T) for p in parts]
    names = sorted({p.lamp for p in parts if p.lamp})
    R = np.concatenate([rest[id(p)] if id(p) in rest else p.V for p in parts])
    # For a stationary part R already holds the positions. Spray still needs
    # their original precision. Only a moving part needs a second set.
    out["V"] = np.concatenate([p.V for p in parts], dtype="f4") if rest else R.astype("f4")
    out["N"] = np.concatenate([p.N for p in parts], dtype="f4")
    out["T"] = np.concatenate(T).astype("i4")
    out["mat"] = np.repeat([looks.KEYS.index(p.mat) for p in parts], count).astype("i2")
    out["zone"] = np.repeat([p.zone for p in parts], count).astype("i1")
    out["lamp"] = np.repeat([names.index(p.lamp) + 1 if p.lamp else 0 for p in parts], count).astype("i2")
    out["rest"] = R.astype("f4") if rest else out["V"]
    out["spray"] = _spray(R, out["N"], m.axles).astype("f4")
    if any(p.uv is not None for p in parts):
        out["uv"] = np.concatenate([p.uv if p.uv is not None else np.zeros((len(p.V), 2)) for p in parts]).astype("f4")
    else:
        out["uv"] = np.broadcast_to(np.zeros(2, "f4"), (n, 2))
    return _share(out), names


def model(sp: dict, level: str, split: bool = False) -> kit.Model:
    """The design's shape at a level, within its limit of triangles."""
    with kit.at_level(level):
        d = spec.design_of(sp)
        near, light = getattr(d.frame, "most", (NEAR, LIGHT))
        m = d.make(sp, level, split)
        m.parts = kit.within(m.parts, near) if level == "near" else kit.within(kit.light_only(m.parts), light)
    return m


def bake(sp: dict, split: bool = False) -> dict:
    """{"meta": {...}, "near": {...}, "light": {...}, "far": {...}}. ``split``: near and light per part that moves (``"near:door_fl"``),
    each about its own hinge, no far shape."""
    near, light = model(sp, "near", split), model(sp, "light", split)
    lamps = clear_of_nose(near)
    size = spec.design_of(sp).size(sp)
    out = {}
    meta = {"lamps": [asdict(p) for p in lamps], "names": {}, "size": asdict(size), "pivots": {},
            "axles": [asdict(a) for a in near.axles], "doors": {k: asdict(d) for k, d in near.doors.items()},
            "logo": near.logo, "steer": near.steer, "places": lettering.free(near.parts, _what(sp), near.doors["door_fl"].pivot[0] if "door_fl" in near.doors else None)}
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
        pts, tri, own, names = far_lamps(lamps, lambda p: clearance(near, p))
        out["far"] = far(near, near.parts, len(tri))
        out["far"].update(lamp_V=pts, lamp_T=tri, lamp=own)
        meta["names"]["far"] = [f"{x}:face" for x in names]
    out["meta"] = meta
    return out


def _what(sp) -> str:
    """What ``lettering.free`` looks at: a van, a truck with a body, or something pulled."""
    return "body" if spec.get(sp["kind"]).group == "trailer" else "truck" if spec.trait(sp, "zones") else "van" if spec.get(sp["kind"]).group != "truck" else "cab"


def clear_of_nose(m) -> list:
    """The lamps with how far the vehicle stands out before each: the light a pair shares must not shine inside the bodywork."""
    return clear_of(m.lamps, np.concatenate([p.V for p in m.parts if p.node in ("body", "cab", "hatch")] or [p.V for p in m.parts]))


def clear_of(lamps, V) -> list:
    """The same for lamps and the points of what stands around them."""
    out = []
    for p in lamps:
        a = p.aim[0]
        if abs(a) > .9:
            here = V[(np.abs(V[:, 2] - p.at[2]) < .22) & (np.abs(V[:, 1]) < .6)]
            if len(here):
                p = replace(p, ahead=round(max(p.ahead, float((here[:, 0] * np.sign(a)).max()) - p.at[0] * np.sign(a) + .03), 3))
        out.append(p)
    return out


def clearance(m, p) -> float:
    """How far the bodywork right around a lamp stands before its middle: the far shape's lamp lies on it."""
    a, r = np.asarray(p.aim, float), .5 * max(p.w, p.h) + .06
    V = np.concatenate([q.V for q in m.parts if q.node in ("body", "cab", "hatch")]) - p.at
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
                return np.array([a.x, a.y if side == "L" else -a.y, a.up or a.r], float)
    if node == "steer" and m.steer:
        return np.array(m.steer[0], float)
    return np.zeros(3)


# --------------------------------------------------------------------------------------------- one piece of a vehicle put together (modular.py)
def bake_piece(p, budget: dict, far_limit: int, split: bool = False, levels=("near", "light")) -> dict:
    """The arrays of one ``modular.Piece`` in its own coordinates, as ``bake`` gives them for a whole vehicle: each level (``split``: per part
    that moves, about its own hinge, ``"near:door_fl"``) and ``far`` with at most ``far_limit`` triangles. The dirt the wheels throw is worked
    out from the vehicle's axles by the material."""
    from .modular import model_of
    made = {level: model_of(p, level, split, budget) for level in levels}
    best = made[levels[0]]
    lamps = clear_of_nose(best) if best.lamps else []
    out, meta = {}, {"lamps": [asdict(q) for q in lamps], "names": {}, "doors": {k: asdict(d) for k, d in best.doors.items()}, "logo": best.logo, "steer": best.steer, "pivots": {},
                 "places": _places(p, best), **({"springs": best.springs} if best.springs else {})}
    for name, m in made.items():
        for node in sorted({q.node for q in m.parts}) if split else ("",):
            at = pivot(best, node) if split and node != "body" else np.zeros(3)
            ps, rest = [], {}
            for q in m.parts:
                if not split or q.node == node:
                    ps.append(q.moved(t=-at))
                    rest[id(ps[-1])] = q.V
            if not ps:                                                # (an axle in traffic: nothing of it shows)
                continue
            tag = f"{name}:{node}" if split else name
            out[tag], meta["names"][tag] = _arrays(ps, m, rest)
            if p.kind == "body":                                      # the body's back lies in the vehicle's wake (its floor is about 1 m up)
                R, N = out[tag]["rest"], out[tag]["N"]
                out[tag]["spray"] = (.45 * (N[:, 0] < -.5) * (R[:, 0] < R[:, 0].min() + .7) * np.clip(1.15 - (R[:, 2] + 1) / 3, 0, 1)).astype("f4")
            if all(hasattr(q, "tie") for q in m.parts if q.node == node) and split:      # what stands between cab and frame (``cab_move``)
                out[tag]["tie"] = np.concatenate([q.tie for q in m.parts if q.node == node]).astype("f4")
            if split:
                meta["pivots"][node] = at.tolist()
    if far_limit and (best.skin is not None or best.boxes or best.far or p.kind.startswith("wheel")):
        out["far"] = far(best, [q for q in best.seen or best.parts if q.mat != "number"], LIMIT - far_limit, p.v.tyre_r if p.kind.startswith("wheel") else 0.0)
    out["meta"] = meta
    return out


def _places(p, m) -> list:
    """Where a name or a logo has room: found on the shape; what its maker says himself (``Body.letters``) comes first. A bus's sides are many pieces, each a ``"tile"``."""
    if p.kind in ("side", "rear"):
        return lettering.on_piece(m.parts, p.kind)
    own = [list(q) for q in p.module.letters(p.v)] if getattr(p.module, "letters", None) else []
    return own + [q for q in (lettering.free(m.parts, p.kind) if p.kind in ("cab", "body") else ()) if q[0] not in ({"side"} if any(o[0] == "drum" for o in own) else ()) ]


def cached_piece(p, budget: dict, far_limit: int, folder: str = "", split: bool = False, levels=("near", "light")) -> dict:
    if p.kind == "cab" and len(levels) > 1 and not split:                       # (10 – 30 s each: every level by itself, so two can be made at once, and a picture needs one)
        out = cached_piece(p, budget, far_limit, folder, split, levels[:1])
        for level in levels[1:]:
            more = cached_piece(p, budget, 0, folder, split, (level,))
            out["meta"]["names"].update(more["meta"]["names"])
            out.update({k: a for k, a in more.items() if k != "meta"})
        return out
    return _kept(piece_path(p, folder, split, levels), lambda: bake_piece(p, budget, far_limit, split, levels))


def piece_path(p, folder: str, split: bool, levels) -> str:
    from .modular import FULL, level_of, piece_file
    levels = [level_of(p.module, q) if q == FULL else q for q in levels]          # (what draws no more at Full is its Close-up's file)
    return os.path.join(folder, piece_file(p, "+".join(levels), split, CODE, "part")) if folder else ""


def far_lamps(lamps, ahead, most: int = LIMIT) -> tuple:
    """The lamps that still show from far away as flat faces: points, triangles, 1 + the lamp's number among the names, the names.
    ``ahead(p)`` = how far the bodywork stands before a lamp. Of more than ``most`` triangles the kinds named last in ``FAR_LAMPS`` go."""
    from ..lamps import shape as lamp_shape
    pts, tri, own, names, n = [], [], [], [], 0
    shown = [p for p in lamps if p.kind in FAR_LAMPS]
    cost = {id(p): sum(len(f) - 2 for f in lamp_shape(p, "far")[1]) for p in shown}
    while sum(cost[id(p)] for p in shown) > most:
        last = max(FAR_LAMPS.index(p.kind) for p in shown)
        shown.remove([p for p in shown if FAR_LAMPS.index(p.kind) == last][-1])
    for p in shown:
        a, faces, keys = lamp_shape(p, "far")
        names.append(keys[0].rpartition(":")[0])
        for f, k in zip(faces, keys):
            if k.endswith(":housing") or p.kind == "beacon" and len(f) > 4:
                continue
            for i in range(1, len(f) - 1):
                tri.append((n + f[0], n + f[i], n + f[i + 1]))
                own.append(len(names))
        lift = np.asarray(p.aim, float) * (ahead(p) if p.kind != "beacon" else 0)
        pts += [tuple(np.asarray(q, float) + lift) for q in a]
        n += len(a)
    return np.array(pts, "f4").reshape(-1, 3), np.array(tri, "i4").reshape(-1, 3), np.array(own, "i2"), names


# --------------------------------------------------------------------------------------------- kept on disk
def file_name(sp: dict, split: bool = False) -> str:
    key = f"{CODE}|{int(split)}|{spec.shape_key(sp)}"
    return f"{sp['kind']}_{hashlib.sha256(key.encode()).hexdigest()[:16]}.npz"


def save(path: str, got: dict) -> None:
    flat = {f"{g}/{k}": v for g, a in got.items() if g != "meta" for k, v in a.items()}
    flat["meta"] = np.frombuffer(json.dumps({**got["meta"], "looks": looks.KEYS}).encode(), np.uint8)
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
        was = out["meta"].pop("looks")
        if tuple(was) != looks.KEYS:                                 # another version of the app with more looks, or fewer: by their names
            now = np.array([looks.KEYS.index(k) if k in looks.KEYS else -1 for k in was], "i2")
            for a in (a for g, a in out.items() if g != "meta" and "mat" in a):
                a["mat"] = now[a["mat"]]
                if (a["mat"] < 0).any():
                    return None
        for name, a in out.items():
            if name != "meta" and "T" in a:
                _share(a)
        return out
    except Exception:       # noqa: BLE001 – a half-written or foreign file: make it again
        return None


def cached(sp: dict, folder: str = "", split: bool = False) -> dict:
    """The shape from ``folder``, made and kept there when it is not in it; ``folder`` "" = not kept."""
    return _kept(os.path.join(folder, file_name(sp, split)) if folder else "", lambda: bake(sp, split))


def _kept(path: str, make) -> dict:
    got = load(path) if path else None
    if got is None:
        got = make()
        if path:
            try:
                save(path, got)
            except OSError:
                pass                                             # a full or read-only disk: it is made again next time
    return got
