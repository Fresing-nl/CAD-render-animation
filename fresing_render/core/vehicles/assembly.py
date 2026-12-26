"""A vehicle put together from shared shapes (task 0883a; no Blender): which shape stands where, and what only the whole one has – its list of
lamps, its axles and hinges, its far shape. ``blender/vehicles.py`` shows it.

``put_together(pieces, axles, size, budget, far_budget, folder, split)`` -> ``Whole``. The shapes come from the disk when they were made
before; the rest takes a few milliseconds, so a new combination of known modules is there at once.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace

import numpy as np

from ..lamps import Lamp
from . import bake
from .far import LIMIT
from .kit import rbox
from .modular import on, placed_lamps, placed_logo, renamed
from .modular import Posed, stood_lamps


LAMPS = 64                                              # triangles of the far shape for its lamps


@dataclass
class Shape:
    """One shared shape: ``key`` says what it is made from, ``data`` = ``bake.bake_piece``'s arrays."""
    key: str
    kind: str
    label: str
    data: dict


@dataclass
class Row:
    """One shape in its place: ``part`` = which arrays ("" or, split, the moving part). A point p of it stands at ``at`` + turn * p; on the
    vehicle at rest it is ``rest_at`` + turn * rest. ``first`` = its first lamp's number in the list of whoever carries it."""
    shape: str
    part: str
    at: tuple
    turn: tuple
    rest_at: tuple
    first: int = 0
    rot: tuple = ()                                     # a turn, row by row, before it is moved to ``at`` (a boom's section: ``modular.Posed``)


@dataclass
class Whole:
    shapes: dict                                        # key -> Shape
    rows: dict                                          # node ("body", "wheel_fl", …; not split: only "body") -> [Row]
    lamps: dict                                         # node -> [Lamp], places from the node's own hinge
    far: dict = field(default_factory=dict)             # arrays of the far shape; "slot" = which shape's picture, "keys" = their keys
    meta: dict = field(default_factory=dict)            # size, axles, doors, pivots, steer, logo: as ``bake.bake`` says them


def _lamps_of(data) -> list:
    return [Lamp(**{k: tuple(v) if isinstance(v, list) else v for k, v in d.items()}) for d in data["meta"]["lamps"]]


def put_together(pieces, axles, size, budget: dict, far_budget: dict, folder: str = "", split: bool = False) -> Whole:
    shapes, rows, lamps, seen, doors, pivots, steer, logo, placed = {}, {"body": []}, {"body": []}, set(), {}, {"body": [0.0, 0.0, 0.0]}, (), [], []
    for p in pieces:
        s, own = _shape(shapes, p, budget, far_budget, folder, split)
        if own and p.turn[0] * p.turn[1] < 0 and any(q.function in ("left", "right") for q in own):
            p = replace(p, mirrored=True, turn=(p.turn[0], -p.turn[1]))
            s, own = _shape(shapes, p, budget, far_budget, folder, split)
        placed.append((p, s))
        if isinstance(p, Posed):                                       # on something that moves: a boom, a mast, a turning upper part
            steer = _posed(p, s, own, split, rows, lamps, seen, pivots, doors) or steer
            continue
        m = s.data["meta"]
        here = placed_lamps(own, p)
        new = renamed(seen, [q.name for q in here])
        seen |= set(new.values())
        here = [replace(q, name=new[q.name]) for q in here]
        logo += [[*q, s.key, list(p.at)] for q in placed_logo(m["logo"], p)]
        doors.update({p.prefix + k: {**d, "pivot": list(on(p, d["pivot"]))} for k, d in m["doors"].items()})
        steer = steer or ([list(on(p, m["steer"][0])), list(on(p, m["steer"][1], False))] if m["steer"] else ())
        for part in ([k.partition(":")[2] for k in s.data if k.startswith("near:")] if split else [""]):
            node = p.node if part in ("", "body") else p.prefix + part
            node = node if split else "body"
            if part in ("", "body") and node != "body":                # a wheel: it turns about its middle
                pivots[node], at = list(p.at), (0.0, 0.0, 0.0)
            elif node != "body":
                pivots[node], at = list(on(p, m["pivots"][part])), (0.0, 0.0, 0.0)
            else:
                at = p.at
            mine = here
            if split:                                                  # the lamps a part carries, from its own hinge
                names = {n.rpartition(":")[0] for level in ("near", "light") for n in m["names"].get(f"{level}:{part}", ())}
                mine = [replace(q, at=tuple(a - b for a, b in zip(q.at, pivots[node]))) if node != "body" else q for q, o in zip(here, own) if o.name in names]
            row = rows.setdefault(node, [])
            row.append(Row(s.key, part, tuple(at), tuple(p.turn), tuple(p.at), len(lamps.setdefault(node, []))))
            lamps[node] += mine
    out = Whole(shapes, rows, lamps, meta={"size": asdict(size), "axles": [asdict(a) for a in axles], "doors": doors, "pivots": pivots, "steer": steer, "logo": logo})
    if not split:
        out.far = _far(placed, axles, lamps["body"])
    return out


def _posed(p, s, own, split, rows, lamps, seen, pivots, doors):
    """A ``modular.Posed`` piece in the lists of ``put_together``: in parts it hangs on its node, from the node's hinge. -> its steering wheel."""
    m, here = s.data["meta"], stood_lamps(own, p)
    new = renamed(seen, [q.name for q in here])
    seen |= set(new.values())
    here = [replace(q, name=new[q.name]) for q in here]
    doors.update({k: {**d, "pivot": list(p.point(d["pivot"])), "on": d.get("on") or p.node} for k, d in m["doors"].items()})
    for part in ([k.partition(":")[2] for k in s.data if k.startswith("near:")] if split else [""]):
        inner = part not in ("", "body")
        node = (part if inner else p.node) if split else "body"
        at, mine = tuple(p.at), here
        if node != "body":
            pivots[node] = list(p.point(m["pivots"][part])) if inner else list(p.pivot)
            at = (0.0, 0.0, 0.0) if inner else tuple(a - b for a, b in zip(p.at, p.pivot))
            if inner:                                                  # (it goes along with what carries it)
                doors.setdefault(node, {"pivot": pivots[node], "how": "z", "far": 0.0, "on": p.node})
        if split:
            names = {n.rpartition(":")[0] for level in ("near", "light") for n in m["names"].get(f"{level}:{part}", ())}
            mine = [replace(q, at=tuple(a - b for a, b in zip(q.at, pivots[node]))) for q, o in zip(here, own) if o.name in names]
        rows.setdefault(node, []).append(Row(s.key, part, at, tuple(p.turn), tuple(p.rest_at), len(lamps.setdefault(node, [])), tuple(p.rot)))
        lamps[node] += mine
    return [list(p.point(m["steer"][0])), list(p.point(m["steer"][1], False))] if m["steer"] else ()


def _shape(shapes, p, budget, far_budget, folder, split):
    s = shapes.get(p.key)
    if s is None:
        s = shapes[p.key] = Shape(p.key, p.kind, p.module.label, bake.cached_piece(p, budget, 0 if split else far_budget.get(p.kind, 0), folder, split))
    return s, _lamps_of(s.data)


def lamps_in(shape: Shape, part: str) -> list:
    """The lamps the arrays of ``part`` have, in the order a ``Row`` counts them."""
    names = {n.rpartition(":")[0] for level in ("near", "light") for n in shape.data["meta"]["names"].get(f"{level}:{part}" if part else level, ())}
    every = _lamps_of(shape.data)
    return [q for q in every if q.name in names] if part else every


def _far(placed, axles, lamps) -> dict:
    """The far shapes of the pieces in one mesh of at most 300 triangles: cab, body and wheels first, then the largest things."""
    P, N, U, slot, keys = [], [], [], [], []
    lamp_V, lamp_T, own, names = bake.far_lamps(lamps, lambda p: .05 + p.ahead if p.ahead else .06, LAMPS)
    room = LIMIT - len(lamp_T)

    def take(p, s, V=None, n=None):
        nonlocal room
        f = s.data["far"]
        V, n = f["V"] if V is None else V, f["N"] if n is None else n
        if isinstance(p, Posed):
            V, n = (a * [*p.turn, 1] @ np.array(p.rot).reshape(3, 3).T * [*p.turn, 1] for a in (V, n))      # (the sides are swapped below)
        room -= len(V) // 3
        if s.key not in keys:
            keys.append(s.key)
        v, w, t = V * [*p.turn, 1] + p.at, n * [*p.turn, 1], f["uv"]
        if p.turn[0] * p.turn[1] < 0:
            v, w, t = (a.reshape(-1, 3, a.shape[1])[:, ::-1].reshape(-1, a.shape[1]) for a in (v, w, t))
        P.append(v), N.append(w), U.append(t)
        slot.extend([keys.index(s.key)] * (len(v) // 3))
    have = [(p, s) for p, s in placed if "far" in s.data]
    many = len(axles) > 2                                              # from the second axle of a group on: one block a side
    n = next((i for i, a in enumerate(axles) if not a.steered), len(axles))       # the front axles, each wheel by itself
    block = axles[n:] if many else []
    lead = {n for a in axles if a not in block for n in a.wheels.values()}
    rest = []
    for p, s in have:
        if p.kind in ("cab", "body"):
            take(p, s)
        elif p.kind == "wheel" and p.node in lead:
            take(p, s)
        elif p.kind != "wheel":
            rest.append((p, s))
    if block:
        lo, hi = min(a.x - a.r for a in block), max(a.x + a.r for a in block)
        p, s = next((p, s) for p, s in have if p.kind == "wheel" and p.node == block[0].wheels["L"])
        black = np.array([s.data["far"]["uv"].min(0)])                 # (a dark corner of the tyre's picture)
        for sign in (1, -1):
            q = rbox("w", "rubber", (hi - lo, block[0].w, 2 * block[0].r), ((lo + hi) / 2, sign * block[0].y, block[0].r), 0, 0)
            P.append(q.V[q.T].reshape(-1, 3)), N.append(q.N[q.T].reshape(-1, 3)), U.append(np.repeat(black, 3 * len(q.T), 0))
            if s.key not in keys:
                keys.append(s.key)
            slot.extend([keys.index(s.key)] * len(q.T))
            room -= len(q.T)
    for p, s in sorted(rest, key=lambda ps: (ps[0].kind != "crane", ps[0].kind != "rails", -np.ptp(ps[1].data["far"]["V"], axis=0).prod())):
        if len(s.data["far"]["V"]) // 3 <= room:
            take(p, s)
    return {"V": np.concatenate(P).astype("f4"), "N": np.concatenate(N).astype("f4"), "uv": np.concatenate(U).astype("f4"), "slot": np.array(slot, "i4"), "keys": keys,
            "lamp_V": lamp_V, "lamp_T": lamp_T, "lamp": own, "names": names}
