"""The gear pictures (task 0544, Lifting G2p; study 0503 pick 3 "app") – plain Python + NumPy, no Blender.

The app draws a small picture of every piece of lifting gear from its own shapes (``core/lifting_shapes``) the first
time it is needed and keeps it in a cache (``blender/gear_pictures`` draws them on the graphics card and keeps the PNGs).
This module says WHAT a picture shows and how it is lit:

* ``key_of(kind, node)`` – the settings that change a picture (shackle bow / D and its pin, hook clevis / eye, hoist
  chain / lever, a spreader's padeyes 2 / 4 / n as a beam or a frame, a round sling's colour by its WLL, a lift point's
  padeye / eye bolt / swivel point, a group's legs, your own item's model by its content hash; task 0604b: a web
  sling's colour by its WLL, a "Round a part" end's hitch – both drawn from 0603's sling round a part). Same key → same picture:
  one picture per key, not per node.
* ``parts_of(kind, node)`` – the meshes and their colours (plain steel greys; only the round sling has a colour – the
  EN 1492-2 colour says its WLL, owner's note b of study 0503).
* ``shade`` / ``raster`` / ``finish`` – the study's look: flat shading, two lights, a 3/4 view a little from above, 4 x 4
  samples a pixel, a thin dark rim so the piece reads on Blender's light theme too, transparent around it. ``raster`` is
  a NumPy drawer for a Blender without a graphics context (background, tests); the app draws with ``gpu``.
* ``SIZES``: 128 px for a node (shown at ~34 px at 100 %, 68 px at 200 %) and 256 px for the gear strip (note a: shown at
  ~72–96 px at 100 %, double at 200 %).
* ``SHAPES_VERSION``: raise it when a shape or the look changes – the cache keeps its pictures under it, so old ones are
  made again.
* PNG read / write (8-bit RGBA, no colour chunks) without Pillow (Blender's Python has none), own items' content hash,
  an own item's mesh from the STEP reader's cache.

EN 1492-2 round sling colours (WLL straight, t): 1 violet, 2 green, 3 yellow, 4 grey, 5 red, 6 brown, 8 blue, 10 and
above orange – checked 6 Dec 2026 at liftingequipmentstore.com ("EN 1492-2 European standard for polyester round
slings": "10 tonnes and above Orange"), Mennens ("colour coding of polyester slings") and Certex Danmark; the standard's
own text is sold and was not read. The same table as ``lifting_gear.ROUND_COLOURS`` (task 0190).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import zlib

import numpy as np

from . import lifting_shapes as S
from . import sling_standard as _SS

SHAPES_VERSION = 7             # raise when a shape or the look changes: the cache's pictures are made again
NODE, STRIP = 128, 256         # px: a node's picture, the gear strip's picture
SIZES = (NODE, STRIP)
SAMPLES = 4                    # 4 x 4 samples a pixel (the study's)

LIGHT_STEEL = (0.72, 0.74, 0.77)
STEEL = (0.62, 0.64, 0.68)
DARK_STEEL = (0.47, 0.49, 0.53)
RIM = (0.08, 0.08, 0.09)

# EN 1492-2 (see the module's text): WLL straight (t) -> the cover's colour
SLING_NAMES = ((1.0, "violet"), (2.0, "green"), (3.0, "yellow"), (4.0, "grey"), (5.0, "red"), (6.0, "brown"),
               (8.0, "blue"), (10.0, "orange"))
SLING_RGB = {n: _SS.screen(h) for n, h in _SS.NAMES.items()}   # task 0657a: the one shade per EN colour (owner's Q5)

# the view per kind: (turn about z, look down) in degrees – long flat pieces are seen a little more from above
VIEW = {"spreader": (30.0, 26.0), "fixed_point": (32.0, 18.0), "round_sling": (22.0, 10.0), "group": (24.0, 12.0),
        "web_sling": (62.0, 12.0), "round_part": (58.0, 16.0)}
INK = (0.17, 0.18, 0.20)     # letters, stripes and grips (task 0825c)
PART_GREY = (0.55, 0.57, 0.60)  # the part a "Round a part" picture's sling goes round (task 0604b)
DEFAULT_VIEW = (28.0, 14.0)
LIGHT_1 = (-0.45, 0.65, 0.62)
LIGHT_2 = (0.70, -0.20, 0.68)


# ---------------------------------------------------------------------------------------------------------------------
# what a picture shows

def _rgb(colour) -> tuple:
    """A picture's sling colour: the EN name's picture colour, or a company's "#rrggbb" (task 0657a)."""
    if colour in SLING_RGB:
        return SLING_RGB[colour]
    return _SS.screen(colour) or SLING_RGB["green"]


def sling_colour(wll_t) -> str:
    """The EN 1492-2 colour name of a round sling of this WLL (t): the step at or below it; 10 t and above orange."""
    return _SS.en_colour(wll_t)                         # task 0657a: the one rule (the 3D view and Rigging too)


def _lookup(ref, lookup):
    if not ref:
        return None
    if lookup is None:
        from . import lifting_set
        lookup = lifting_set.default_lookup
    try:
        d = lookup(ref)
    except Exception:  # noqa: BLE001 – an item that cannot be read: the kind's own picture
        return None
    return d if isinstance(d, dict) else None


def look(kind: str, node: dict | None = None, lookup=None) -> dict:
    """The settings of a node that change its picture, read from the node and its library item (``ref``) – the node's
    own values win, as in ``lifting_set.numbers``."""
    n = dict(node or {})
    d = _lookup(n.get("ref"), lookup) or {}
    rig = dict(d.get("rigging") or {})
    item_kind = str(d.get("kind", ""))
    v = {**rig, **{k: x for k, x in n.items() if k not in ("id", "kind", "ref", "pos", "name")}}
    if "wll" not in v and d.get("wll") is not None:
        w = d["wll"]
        v["wll"] = w.get("straight", next(iter(w.values()), None)) if isinstance(w, dict) else w
    out: dict = {}
    if kind == "shackle":
        out["style"] = "d" if str(v.get("style", "bow")).lower() in ("d", "dee") else "bow"
        out["pin"] = "screw" if str(v.get("pin", v.get("pin_kind", "safety"))) == "screw" else "safety"
    elif kind == "hook":
        out["style"] = "eye" if str(v.get("style", "")).startswith("eye") else "clevis"
    elif kind == "hoist":
        ref = str(n.get("ref", ""))
        lever = (item_kind == "lever_hoist" or "lever" in str(v.get("hoist_kind", ""))
                 or ref.startswith("builtin:LH"))
        out["type"] = "lever" if lever else "chain"
    elif kind == "spreader":
        b = v.get("bottom")
        b = b if isinstance(b, list) and b else []
        out["eyes"] = len(b) or 2
        ys = [float(p[1]) for p in b if isinstance(p, (list, tuple)) and len(p) > 1]
        out["frame"] = bool(ys) and (max(ys) - min(ys)) > 0.2
    elif kind in ("round_sling", "web_sling"):          # task 0604b: a web sling has the same colours (EN 1492-1)
        c = v.get("colour")                             # task 0657a: the node's own stamped colour first
        out["colour"] = (_SS.screen_hex(c).lower() if _SS.is_colour(c) and c.strip().startswith("#") else
                         c.strip().lower() if _SS.is_colour(c) else sling_colour(v.get("wll", 2.0)))
    elif kind == "round_part":                          # task 0604b: a sling choked (or in a basket) round a pipe
        out["hitch"] = "basket" if v.get("hitch") == "basket" else "choke"
    elif kind == "lift_point":
        st = str(v.get("style", ""))
        if item_kind == "eye_bolt" or st == "eye_bolt":
            out["style"] = "eye_bolt"
        elif item_kind == "swivel_point" or st in ("swivel", "swivel_point"):
            out["style"] = "swivel"
        else:
            out["style"] = "padeye"
    elif kind == "group":
        g = v.get("graph")
        legs = v.get("legs")
        if legs is None and g is not None:
            try:
                from . import lifting_set
                legs = len(lifting_set.as_graph(g).ends())
            except Exception:  # noqa: BLE001
                legs = None
        out["legs"] = max(1, min(int(legs or 4), 4))
    return out


def key_of(kind: str, node: dict | None = None, lookup=None, model_hash: str | None = None) -> str:
    """The picture's key: the kind and the settings that change its look (``look``). An own item with a model:
    "own/<16 hex of the model file's content>" (``own_hash``) – a changed file gets a new picture."""
    if model_hash:
        return "own/" + model_hash
    lk = look(kind, node, lookup)
    if not lk:
        return kind
    return kind + "/" + "/".join(f"{k}={lk[k]}" for k in sorted(lk))


def file_name(key: str, size: int) -> str:
    """A key as a file name: ``shackle/pin=screw/style=d`` -> ``shackle__pin-screw__style-d_128.png``."""
    safe = key.replace("/", "__").replace("=", "-")
    safe = "".join(c if c.isalnum() or c in "_-." else "_" for c in safe)
    return f"{safe}_{int(size)}.png"


def _inked(m, rgb) -> list:
    """A shape's stripes, letters and grips dark, the rest in ``rgb`` (task 0825c)."""
    from . import gear_hardware as HW
    return [(p, INK if k == HW.INK else rgb) for k, p in HW.by_look(m)]


def parts_of(kind: str, node: dict | None = None, lookup=None) -> list:
    """[(mesh, rgb)] of one piece at a usual size, in its own frame (m, z up)."""
    lk = look(kind, node, lookup)
    if kind == "shackle":
        return [(S.shackle_of(4.75, lk["style"], lk["pin"]), LIGHT_STEEL)]
    if kind == "master_link":
        return [(S.master_link(0.016, 0.100, 0.056), LIGHT_STEEL)]
    if kind == "quad_set":
        return [(S.quad_set(0.019, 0.100, 0.056, 0.014, 0.060, 0.032), LIGHT_STEEL)]
    if kind == "hook":
        return [(S.hook(0.022, True, "eye_latch" if lk["style"] == "eye" else "clevis_self_locking"), LIGHT_STEEL)]
    if kind == "hoist_hook":
        d = 0.010                                      # a hoist's bottom hook: on its load chain
        hk = S.hook(0.030, True, "eye_latch")
        top = hk.points["top"] + np.array([0.0, 0.0, 0.3 * 0.030])
        links = [S.chain_link(d).moved(M) for M in S.chain_along(top + [0, 0, 0.10], top, d)]
        return [(hk, LIGHT_STEEL), (S.join(*links), DARK_STEEL)]
    if kind == "crane_hook":
        return _inked(S.crane_hook_block(20.0, rated=False), LIGHT_STEEL)
    if kind == "fixed_point":
        return [(S.fixed_point(5.0, length=0.30), STEEL)]
    if kind == "swivel":
        return [(S.swivel(5.0), LIGHT_STEEL)]
    if kind == "heave_unit":                           # task 0858g
        from . import gear_swell as SW
        u = SW.Unit(length_in=3.0, length_out=4.5, mass=900.0)
        return [(SW.mesh(u, 3.6), STEEL)]
    if kind == "chain":
        return [(S.chain_leg(10.0, 0.16, end="none"), DARK_STEEL)]
    if kind == "wire":
        return [(S.wire_leg(20.0, 0.26), DARK_STEEL)]
    if kind == "round_sling":
        return [(S.round_sling(2.0, 0.24), _rgb(lk["colour"]))]
    if kind == "web_sling":                             # task 0604b: 0603's web sling in a basket round a thin bar
        m = _wrapped("web_sling", "basket")["textile"]
        return [(m, _rgb(lk["colour"]))]
    if kind == "round_part":                            # task 0604b: a green round sling round a pipe's piece
        out = _wrapped("round_sling", lk["hitch"])
        return [(out["pipe"], PART_GREY), (out["textile"], SLING_RGB["green"])]
    if kind == "spreader":
        n = int(lk["eyes"])
        if lk["frame"]:
            # exactly n eyes in two rows; an odd n has its extra eye in the front row (y = -0.32)
            n = max(n, 2)
            kf = (n + 1) // 2

            def row(c):
                return list(np.linspace(-0.5, 0.5, c)) if c > 1 else [0.0]
            bottom = [[x, -0.32] for x in row(kf)] + [[x, 0.32] for x in row(n - kf)[::-1]]
        else:
            bottom = [[x, 0.0] for x in np.linspace(-0.5, 0.5, max(n, 1))] if n > 1 else [[0.0, 0.0]]
        return _inked(S.spreader(bottom, 8.0, padeye_t=25.0, rated=False), STEEL)
    if kind == "hoist":
        lever = lk["type"] == "lever"
        body = S.hoist(0.38 if lever else 0.60, 3.0, "lever_hoist" if lever else "chain_hoist", rated=False)
        out = body.points["out"]
        d = 0.012
        load = [S.chain_link(d).moved(M) for M in S.chain_along(out, out + np.array([0, 0, -0.22]), d)]
        hk = S.hook(0.024, True, "eye_latch").moved(_T(*(out + np.array([0, 0, -0.22 - 3.25 * 0.024]))))
        parts = [*_inked(body, STEEL), (S.join(*load), DARK_STEEL), (hk, LIGHT_STEEL)]
        if not lever:
            g = body.points["grip"]                    # (task 0825c: from both sides of its wheel, through the hood's mouth)
            hand = S.hand_chain(0.36, 0.008, 2 * float(g[0])).moved(_T(0.0, g[1], g[2] - 0.02))
            parts.append((hand, DARK_STEEL))
        turn = _rz(math.radians(65))
        return [(m.moved(turn), c) for m, c in parts]
    if kind == "lift_point":
        if lk["style"] == "eye_bolt":
            return [(S.eye_bolt(0.020), LIGHT_STEEL)]
        if lk["style"] == "swivel":
            return [(S.swivel_point(0.020), LIGHT_STEEL)]
        return [(S.padeye(5.0), STEEL)]
    if kind == "group":
        return [(S.group_set(int(lk["legs"]), 10.0), LIGHT_STEEL)]
    raise KeyError(kind)


_WRAPPED: dict = {}


def _wrapped(kind: str, hitch: str) -> dict:
    """A sling round a pipe for the pictures (task 0604b): the wrap worked out by ``core/lifting_wrap`` (0602) on a
    pipe's mesh and drawn by ``lifting_shapes.sling_round_part`` (0603, far detail) – the app's own sling, not a picture
    of its own. {"textile", "pipe"} meshes; kept once per (kind, hitch)."""
    key = (kind, hitch)
    if key not in _WRAPPED:
        from . import lifting_wrap as LW
        web = kind == "web_sling"
        r, half = (0.035, 0.30) if web else (0.15, 0.32)
        pipe = S.cyl((-half, 0.0, 0.0), (half, 0.0, 0.0), r, 32)
        sling = LW.sling_of({"kind": kind, "wll": 2.0, "length": 1.2 if web else 1.6})
        end = LW.end_of({"hitch": hitch, "name": "A"}, sling, pipe.verts, pipe.tris, (0.0, 0.0, r), (1.0, 0.0, 0.0))
        res = LW.solve([end], 400.0, (0.0, 0.0, 0.0), (0.0, 0.0, 0.9 if web else 1.2))
        if res.problems or not res.paths:
            raise ValueError("; ".join(res.problems) or "no wrap")
        textile = S.sling_round_part(res.paths[0].data(), detail="far")["textile"]
        _WRAPPED[key] = {"textile": textile, "pipe": pipe}
    return _WRAPPED[key]


def _T(x=0.0, y=0.0, z=0.0):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def _rz(a):
    return S.rot((0, 0, 1), a)


def all_nodes() -> list:
    """(kind, node) of every built-in picture (one per key): what the app can draw without your own items."""
    out = [("crane_hook", {}), ("hoist_hook", {}), ("fixed_point", {}), ("master_link", {}), ("quad_set", {}),
           ("swivel", {}), ("chain", {}), ("wire", {}), ("heave_unit", {})]
    for style in ("bow", "d"):
        for pin in ("safety", "screw"):
            out.append(("shackle", {"style": style, "pin": pin}))
    out += [("hook", {"style": "clevis_self_locking"}), ("hook", {"style": "eye_latch"}),
            ("hoist", {"ref": "builtin:CH-5"}), ("hoist", {"ref": "builtin:LH-3"})]
    out += [("round_sling", {"wll": w}) for w, _ in SLING_NAMES]
    out += [("web_sling", {"wll": w}) for w, _ in SLING_NAMES]                      # task 0604b
    out += [("round_part", {"hitch": "choke"}), ("round_part", {"hitch": "basket"})]
    for n in (1, 2, 3, 4, 6):
        out.append(("spreader", {"bottom": [[x, 0.0, 0.0] for x in np.linspace(-1, 1, n).tolist()]}))
    for n in (4, 6):
        k = n // 2
        xs = np.linspace(-1, 1, k).tolist()
        out.append(("spreader", {"bottom": [[x, -0.6, 0.0] for x in xs] + [[x, 0.6, 0.0] for x in xs]}))
    out += [("lift_point", {"style": "padeye"}), ("lift_point", {"style": "eye_bolt"}),
            ("lift_point", {"style": "swivel"})]
    out += [("group", {"legs": n}) for n in (1, 2, 3, 4)]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# drawing (the numbers; the graphics card's drawing is in blender/gear_pictures.py)

def _view(V, view=DEFAULT_VIEW):
    """Item frame (z up) -> picture frame: x right, y up, z towards the eye."""
    yaw, pitch = math.radians(view[0]), math.radians(view[1])
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    x1, y1 = cy * x + sy * y, -sy * x + cy * y
    return np.stack([x1, cp * z - sp * y1, -(sp * z + cp * y1)], axis=1)


def shade(parts, view=DEFAULT_VIEW):
    """Flat-shaded triangles of all parts: positions (3n, 3) in the picture frame and colours (3n, 4)."""
    P_all, C_all = [], []
    L1 = np.asarray(LIGHT_1) / np.linalg.norm(LIGHT_1)
    L2 = np.asarray(LIGHT_2) / np.linalg.norm(LIGHT_2)
    H = L1 + np.array([0, 0, 1.0])
    H /= np.linalg.norm(H)
    for mesh, rgb in parts:
        if not len(mesh.tris):
            continue
        V = _view(np.asarray(mesh.verts, float), view)
        P = V[np.asarray(mesh.tris)]
        nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
        nrm *= np.where(nrm[:, 2:3] < 0, -1.0, 1.0)          # faces turned either way: light the side we see
        lam = 0.30 + 0.62 * np.clip(nrm @ L1, 0, 1) + 0.22 * np.clip(nrm @ L2, 0, 1)
        spec = 0.35 * np.clip(nrm @ H, 0, 1) ** 24
        col = np.clip(np.asarray(rgb, float)[None, :] * lam[:, None] + spec[:, None], 0, 1)
        P_all.append(P.reshape(-1, 3))
        C_all.append(np.concatenate([np.repeat(col, 3, axis=0), np.ones((len(col) * 3, 1))], axis=1))
    if not P_all:
        return np.zeros((0, 3)), np.zeros((0, 4))
    return np.vstack(P_all), np.vstack(C_all)


def fit(pos):
    """(centre, half width, depth) that put the piece in the middle of a square picture with a small margin."""
    lo, hi = pos.min(axis=0), pos.max(axis=0)
    c = (lo + hi) / 2
    half = max(hi[0] - lo[0], hi[1] - lo[1]) / 2 * 1.12 + 1e-6
    return c, half, max(hi[2] - lo[2], 1e-3)


def projection(pos) -> np.ndarray:
    """The 4 x 4 projection the graphics card draws with (orthographic, the piece fitted; nearer = smaller depth)."""
    c, half, dz = fit(pos)
    return np.array([[1 / half, 0, 0, -c[0] / half], [0, 1 / half, 0, -c[1] / half],
                     [0, 0, -2 / (dz * 1.2), c[2] * 2 / (dz * 1.2)], [0, 0, 0, 1]])


def raster(pos, col, W: int) -> np.ndarray:
    """A NumPy drawing of the shaded triangles at W x W (rows bottom to top, as the graphics card reads them), RGBA
    with alpha 0 around – for a Blender without a graphics context. Slower (~0.1–1 s), the same picture."""
    img = np.zeros((W, W, 4), np.float32)
    if not len(pos):
        return img
    c, half, _ = fit(pos)
    px = (pos[:, 0] - c[0]) / half * (W / 2) + W / 2 - 0.5
    py = (pos[:, 1] - c[1]) / half * (W / 2) + W / 2 - 0.5
    pz = pos[:, 2]
    zbuf = np.full((W, W), -np.inf)
    T = len(pos) // 3
    X, Y, Z = px.reshape(T, 3), py.reshape(T, 3), pz.reshape(T, 3)
    Cc = col.reshape(T, 3, 4)[:, 0]
    x0 = np.clip(np.floor(X.min(1)).astype(int), 0, W - 1)
    x1 = np.clip(np.ceil(X.max(1)).astype(int), 0, W - 1)
    y0 = np.clip(np.floor(Y.min(1)).astype(int), 0, W - 1)
    y1 = np.clip(np.ceil(Y.max(1)).astype(int), 0, W - 1)
    for t in range(T):
        if x1[t] < x0[t] or y1[t] < y0[t]:
            continue
        xs = np.arange(x0[t], x1[t] + 1)
        ys = np.arange(y0[t], y1[t] + 1)
        gx, gy = np.meshgrid(xs, ys)
        (ax, bx, cx), (ay, by, cy) = X[t], Y[t]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        z = w0 * Z[t, 0] + w1 * Z[t, 1] + w2 * Z[t, 2]
        sub = zbuf[y0[t]:y1[t] + 1, x0[t]:x1[t] + 1]
        win = inside & (z > sub)
        if win.any():
            sub[win] = z[win]
            img[y0[t]:y1[t] + 1, x0[t]:x1[t] + 1][win] = Cc[t]
    return img


def _reduce(pre: np.ndarray, f: int) -> np.ndarray:
    """Box filter by f of a premultiplied (n, n, 4) picture."""
    n = pre.shape[0] // f
    out = np.zeros((n, n, 4), np.float32)
    for dy in range(f):                                # f x f strided adds: ~10 x faster than reshape + mean
        for dx in range(f):
            out += pre[dy:n * f:f, dx:n * f:f]
    return out * (1.0 / (f * f))


def _rimmed(pre: np.ndarray) -> np.ndarray:
    """A premultiplied picture at its size -> straight RGBA with a thin dark rim round the shape."""
    px = pre.shape[0]
    a = pre[..., 3:4]
    rgb = pre[..., :3] / np.maximum(a, 1e-6)
    rim = a.copy()
    pad = np.pad(a, ((1, 1), (1, 1), (0, 0)))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            np.maximum(rim, pad[1 + dy:1 + dy + px, 1 + dx:1 + dx + px], out=rim)
    edge = np.clip(rim - a, 0, 1) * 0.85
    out_a = a + edge * (1 - a)
    out_rgb = (rgb * a + np.asarray(RIM, np.float32) * edge * (1 - a)) / np.maximum(out_a, 1e-6)
    out_rgb[out_a[..., 0] <= 1e-6] = 0
    return np.concatenate([np.clip(out_rgb, 0, 1), out_a], axis=2).astype(np.float32)


def _premul(img: np.ndarray) -> np.ndarray:
    img = np.asarray(img, np.float32)
    return np.concatenate([img[..., :3] * img[..., 3:4], img[..., 3:4]], axis=2)


def finish(img: np.ndarray, ss: int) -> np.ndarray:
    """Down by ``ss`` (premultiplied box filter) and a thin dark rim round the shape: (W/ss, W/ss, 4) float RGBA."""
    return _rimmed(_reduce(_premul(img), ss))


def sizes_from(big: np.ndarray, sizes=SIZES, ss: int = SAMPLES) -> dict:
    """Every picture size from one drawing at max(sizes) x ss: {size: (size, size, 4)} – one premultiplied reduce to
    the largest size, the smaller ones from it (the same as reducing the drawing directly when the sizes divide)."""
    W = big.shape[0]
    top = max(sizes)
    pre = _reduce(_premul(big), W // top)
    return {s: _rimmed(pre if s == top else _reduce(pre, top // s)) for s in sizes}


def stand_in(size: int = NODE) -> np.ndarray:
    """The picture shown while the real one is being made: a quiet grey ring (rows bottom to top, RGBA float)."""
    y, x = np.mgrid[0:size, 0:size] + 0.5
    r = np.hypot(x - size / 2, y - size / 2) / (size / 2)
    ring = np.clip(1.0 - np.abs(r - 0.55) / 0.06, 0, 1) * 0.55
    img = np.zeros((size, size, 4), np.float32)
    img[..., :3] = 0.55
    img[..., 3] = ring
    return img


# ---------------------------------------------------------------------------------------------------------------------
# PNG (8-bit RGBA, no colour chunks: the numbers are what is drawn)

def png_bytes(img: np.ndarray) -> bytes:
    """A float RGBA picture (rows bottom to top) as PNG bytes."""
    a = np.clip(np.asarray(img, np.float64) * 255.0 + 0.5, 0, 255).astype(np.uint8)[::-1]
    h, w = a.shape[:2]
    raw = b"".join(b"\x00" + a[i].tobytes() for i in range(h))

    def chunk(t, data):
        return struct.pack(">I", len(data)) + t + data + struct.pack(">I", zlib.crc32(t + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def png_read(data: bytes) -> np.ndarray:
    """PNG bytes (8-bit RGBA or RGB, not interlaced – what ``png_bytes`` writes) -> float RGBA, rows bottom to top."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, w = 8, b"", 0
    h = ctype = 0
    while pos < len(data):
        n = struct.unpack(">I", data[pos:pos + 4])[0]
        t = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + n]
        if t == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
            if depth != 8 or ctype not in (2, 6) or inter:
                raise ValueError("only 8-bit RGB(A) PNGs")
        elif t == b"IDAT":
            idat += body
        pos += 12 + n
    ch = 4 if ctype == 6 else 3
    raw = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, w * ch + 1)
    out = np.zeros((h, w * ch), np.int32)
    prev = np.zeros(w * ch, np.int32)
    for i in range(h):
        f, line = raw[i, 0], raw[i, 1:].astype(np.int32)
        if f == 0:
            cur = line
        elif f == 2:
            cur = (line + prev) & 255
        else:                                          # 1, 3, 4: byte by byte
            cur = np.zeros_like(line)
            for j in range(len(line)):
                a = cur[j - ch] if j >= ch else 0
                c = prev[j - ch] if j >= ch else 0
                b = prev[j]
                if f == 1:
                    p = a
                elif f == 3:
                    p = (a + b) // 2
                else:
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    p = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                cur[j] = (line[j] + p) & 255
        out[i] = cur
        prev = cur
    px = out.reshape(h, w, ch).astype(np.float32) / 255.0
    if ch == 3:
        px = np.concatenate([px, np.ones((h, w, 1), np.float32)], axis=2)
    return px[::-1].copy()


# ---------------------------------------------------------------------------------------------------------------------
# your own items

_HASHES: dict = {}


def _sample(path: str, size: int) -> bytes:
    """Task 0690 (0667 gear 0551f #2): a few bytes from the start, the middle and the end – an edit of the same size
    whose time was put back (copy tools that keep times) still gets another key. Cheap: 3 reads of 4 kB."""
    out = b""
    try:
        with open(path, "rb") as f:
            for at in (0, max(0, size // 2 - 2048), max(0, size - 4096)):
                f.seek(at)
                out += f.read(4096)
    except OSError:
        pass
    return out


def own_hash(path: str) -> str:
    """16 hex of a model file's content (SHA-256); read again only when its size or time changed."""
    st = os.stat(path)
    sig = (os.path.abspath(path), st.st_size, st.st_mtime_ns, _sample(path, st.st_size))
    if sig in _HASHES:
        return _HASHES[sig]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    _HASHES[sig] = h.hexdigest()[:16]
    return _HASHES[sig]


def mesh_from_cache(cache_dir: str) -> S.Mesh:
    """An own item's model as one mesh from the STEP / mesh reader's cache (``tree.json`` + ``meshes.npz``): every
    placed part in the model's coordinates."""
    with open(os.path.join(cache_dir, "tree.json"), encoding="utf-8") as fh:
        tree = json.load(fh)
    nodes = tree.get("nodes") or []
    arrays = np.load(os.path.join(cache_dir, "meshes.npz"))
    world = []
    V, T, off = [], [], 0
    for n in nodes:
        m = np.array(n.get("matrix") or np.eye(4), np.float64).reshape(4, 4)
        p = n.get("parent", -1)
        world.append(m if p is None or p < 0 else world[p] @ m)
        mid = n.get("mesh", -1) if n.get("kind") == "part" else -1
        if mid is None or mid < 0 or f"p{mid}" not in arrays:
            continue
        P = np.asarray(arrays[f"p{mid}"], np.float64).reshape(-1, 3)
        tri = np.asarray(arrays[f"t{mid}"], np.int64).reshape(-1, 3)
        W = world[-1]
        V.append(P @ W[:3, :3].T + W[:3, 3])
        T.append(tri + off)
        off += len(P)
    if not V:
        raise ValueError("the model has no parts with a shape")
    return S.Mesh(np.vstack(V), np.vstack(T))
