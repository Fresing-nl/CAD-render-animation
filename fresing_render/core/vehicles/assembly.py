"""A vehicle put together from shared shapes (task 0883a; no Blender): which shape stands where, and what only the whole one has – its list of
lamps, its axles and hinges, its far shape. ``blender/vehicles.py`` shows it.

``put_together(pieces, axles, size, budget, far_budget, folder, split)`` -> ``Whole``. The shapes come from the disk when they were made
before; the rest takes a few milliseconds, so a new combination of known modules is there at once.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace

import numpy as np

from ..lamps import Lamp
from . import bake, lettering, modular
from .far import LIMIT
from .kit import Door, rbox
from .modular import Posed, Turned, hung, inner_name, inner_on, on, placed_lamps, placed_logo, renamed, stood_lamps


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
    says: tuple = ()                                    # its own texts (``words.piece``)
    rot: tuple = ()                                     # a turn, row by row, before it is moved to ``at`` (a boom's section: ``modular.Posed``, a wheel pair that steers: ``Turned``)


@dataclass
class Whole:
    shapes: dict                                        # key -> Shape
    rows: dict                                          # node ("body", "wheel_fl", …; not split: only "body") -> [Row]
    lamps: dict                                         # node -> [Lamp], places from the node's own hinge
    far: dict = field(default_factory=dict)             # arrays of the far shape; "slot" = which shape's picture, "keys" = their keys
    meta: dict = field(default_factory=dict)            # size, axles, doors, pivots, steer, logo: as ``bake.bake`` says them


def _lamps_of(data) -> list:
    return [Lamp(**{k: tuple(v) if isinstance(v, list) else v for k, v in d.items()}) for d in data["meta"]["lamps"]]


def put_together(pieces, axles, size, budget: dict, far_budget: dict, folder: str = "", split: bool = False, top: str = "near") -> Whole:
    """``top`` = "full": the best level is the one above Close-up (task 1017a); its arrays are called "near:…" all the same, and there is no far shape."""
    def _shape(*a):
        return _shape_at(*a, top)
    shapes, rows, lamps, seen, doors, pivots, steer, logo, places, placed, every, along = {}, {"body": []}, {"body": []}, set(), {}, {"body": [0.0, 0.0, 0.0]}, (), [], [], [], [], {}
    sprung: dict = {}
    spots, first = [], {}
    if top != modular.FULL and budget.get("whole"):
        def counts(p):
            got = counted(_shape(first, p, budget, far_budget, folder, split)[0].data)
            # Close-up is stored in the near arrays for display.
            return {"close": got["near"]} if top == "close" and "near" in got else got

        pieces = modular.fair(pieces, counts, budget)
        # Reuse the measurements of unaltered pieces, particularly a whole cab.
        for p in pieces:
            key = p.key if modular.level_of(p.module, top) == "near" else f"{p.key} {modular.level_of(p.module, top)}"
            if key in first:
                shapes[key] = first[key]
    for p in pieces:
        p = p.for_instance()
        s, own = _shape(shapes, p, budget, far_budget, folder, split)
        if own and p.turn[0] * p.turn[1] < 0 and any(q.function in ("left", "right") for q in own):
            p = replace(p, mirrored=True, turn=(p.turn[0], -p.turn[1]))
            s, own = _shape(shapes, p, budget, far_budget, folder, split)
        placed.append((p, s))
        if isinstance(p, Posed):                                       # on something that moves: a boom, a mast, a turning upper part
            steer = _posed(p, s, own, split, rows, lamps, seen, pivots, doors) or steer
            continue
        m = s.data["meta"]
        if m.get("springs"):
            sprung = {**m["springs"], "mid": list(on(p, m["springs"]["mid"]))}
        here = placed_lamps(own, p)
        new = renamed(seen, [q.name for q in here])
        seen |= set(new.values())
        here = [replace(q, name=new[q.name]) for q in here]
        every += here
        logo += [[*q, s.key, list(p.at)] for q in placed_logo(m["logo"], p)]
        places += [[*_moved(q, p), s.key, list(p.at)] for q in m.get("places", ())]
        for q in p.module.spots(p.v) if p.module.spots is not None else ():
            spots.append(asdict(replace(q.moved(p.turn, p.at), node=p.prefix + q.node + p.tag if split and q.node != "body" else p.node if split else "body")))
        if isinstance(p, Turned):                                      # a wheel pair that steers: its parts are called after its node
            doors.update({inner_name(p, k): {**d, "pivot": list(on(p, d["pivot"])), "on": inner_on(p, k, d.get("on", ""))} for k, d in m["doors"].items()})
        else:
            for k, d in m["doors"].items():
                # Transform the hinge, retaining the module's extra motion data
                # (e.g. the wiper rack's shared crank) across a cache round trip.
                hinge = Door(d["pivot"], d["how"], d["far"], d.get("on", ""))
                doors[p.prefix + k + p.tag] = {**d, **asdict(hung(p, hinge, m["doors"]))}
        if p.hinge is not None:
            doors[p.node] = asdict(p.hinge)
        if p.on:
            along[p.node] = p.on
        steer = steer or ([list(on(p, m["steer"][0])), list(on(p, m["steer"][1], False))] if m["steer"] else ())
        for part in ([k.partition(":")[2] for k in s.data if k.startswith("near:")] if split else [""]):
            node = p.node if part in ("", "body") else inner_name(p, part) if isinstance(p, Turned) else p.prefix + part + p.tag
            node = node if split else "body"
            if node == "body":
                at = p.at
            else:                                                      # a wheel turns about its middle, a door and a body of its own about their hinge
                mid = p.at if part in ("", "body") else on(p, m["pivots"][part])
                first = p.hinge.pivot if part in ("", "body") and p.hinge is not None else mid
                hinge = pivots.setdefault(node, list(first))           # several pieces that move as one have the first one's
                at = tuple(a - b for a, b in zip(mid, hinge))
            mine = here
            if split:                                                  # the lamps a part carries, from its own hinge
                names = {n.rpartition(":")[0] for level in ("near", "light") for n in m["names"].get(f"{level}:{part}", ())}
                mine = [replace(q, at=tuple(a - b for a, b in zip(q.at, pivots[node]))) if node != "body" else q for q, o in zip(here, own) if o.name in names]
            row = rows.setdefault(node, [])
            row.append(Row(s.key, part, tuple(at), tuple(p.turn), tuple(p.at), len(lamps.setdefault(node, [])), rot=() if split else getattr(p, "rot", ()), says=p.says))
            lamps[node] += mine
    if any(p.kind == "part" for p in pieces):                          # a lamp and the nose around it are different shapes now
        far_out = {q.name: q.ahead for q in bake.clear_of(every, _nose(placed))}
        lamps = {n: [replace(q, ahead=far_out[q.name]) for q in some] for n, some in lamps.items()}
    on_sides = [(p, s) for p, s in placed if any(q[0] == "tile" for q in s.data["meta"].get("places", ()))]                    # (a bus: its sides are many pieces)
    tiles = {k: [(*q[1:5], round(q[5], 4), *q[6:]) for (p, _s), q in zip(on_sides, (q for q in places if q[0] == "tile")) if p.turn[1] == k] for k in (1, -1)}
    places = [q for q in places if q[0] != "tile"] + lettering.along_side(tiles)
    out = Whole(shapes, rows, lamps, meta={"size": asdict(size), "axles": [asdict(a) for a in axles], "doors": doors, "pivots": pivots, "steer": steer, "logo": logo, "places": places, "spots": spots, **({"on": along} if along else {}), **({"springs": sprung} if sprung else {})})
    if not split and top == "near":
        out.far = _far(placed, axles, lamps["body"], far_budget.get("most", LIMIT))
    return out


def _nose(placed) -> np.ndarray:
    """The points of the cab or van and its parts, where they stand on the vehicle."""
    out = []
    for p, s in placed:
        if p.kind in ("cab", "part"):
            for k, d in s.data.items():
                if k.partition(":")[0] == "near":
                    V = d["V"] + np.asarray(s.data["meta"]["pivots"].get(k.partition(":")[2], (0.0, 0.0, 0.0)))
                    out.append(V * [*p.turn, 1] + p.at)
    return np.concatenate(out)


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
        rows.setdefault(node, []).append(Row(s.key, part, at, tuple(p.turn), tuple(p.rest_at), len(lamps.setdefault(node, [])), rot=tuple(p.rot), says=p.says))
        lamps[node] += mine
    return [list(p.point(m["steer"][0])), list(p.point(m["steer"][1], False))] if m["steer"] else ()


def counted(data: dict) -> dict:
    """{level: triangles} of ``bake.bake_piece``'s arrays."""
    out: dict = {}
    for tag, a in data.items():
        if tag.partition(":")[0] in modular.LEVELS[:3]:                 # (the far shape is boxes, with a limit of its own)
            out[tag.partition(":")[0]] = out.get(tag.partition(":")[0], 0) + len(a["T"])
    return out


def _shape_at(shapes, p, budget, far_budget, folder, split, top):
    level = modular.level_of(p.module, top)
    key = p.key if level == "near" else f"{p.key} {level}"             # what draws no more at Full is the same shape as ever
    s = shapes.get(key)
    if s is None and level != "near":
        got = bake.cached_piece(p, budget, 0, folder, split, (level,))
        data = {"near" + k[len(level):] if k != "meta" else k: a for k, a in got.items()}
        data["meta"] = {**got["meta"], "names": {"near" + k[len(level):]: n for k, n in got["meta"]["names"].items()}}
        s = shapes[key] = Shape(key, p.kind, p.module.label, data)
    if s is None:
        s = shapes[p.key] = Shape(p.key, p.kind, p.module.label, bake.cached_piece(p, budget, 0 if split else far_budget.get(p.kind, 0), folder, split))
    return s, _lamps_of(s.data)


def _moved(place, p) -> list:
    """A place for letters (``lettering.free``) where the piece stands."""
    k = 1 if place[0] == "rear" else 0
    ends = sorted(a * p.turn[k] + p.at[k] for a in place[1:3])
    return [place[0], *(round(float(v), 4) for v in (*ends, place[3] + p.at[2], place[4] + p.at[2], place[5] + p.at[0] if k else place[5]))]


def lamps_in(shape: Shape, part: str) -> list:
    """The lamps the arrays of ``part`` have, in the order a ``Row`` counts them."""
    names = {n.rpartition(":")[0] for level in ("near", "light") for n in shape.data["meta"]["names"].get(f"{level}:{part}" if part else level, ())}
    every = _lamps_of(shape.data)
    return [q for q in every if q.name in names] if part else every


def _groups(axles) -> list:
    """The axles that stand close behind each other."""
    out = []
    for a in axles:
        if out and out[-1][-1].x - a.x < 2 * a.r + 1.0:
            out[-1].append(a)
        else:
            out.append([a])
    return out


def _far(placed, axles, lamps, most: int = LIMIT) -> dict:
    """The far shapes of the pieces in one mesh of at most 300 triangles (``most``: a transporter of 100 lines has a few boxes a line): cab, body and
    wheels first, then the largest things."""
    axles = [a for a in axles if any(p.kind.startswith("wheel") and p.node in a.wheels.values() for p, _s in placed)]       # (a train's are in its bogies' shapes, a transporter's in its pairs')
    P, N, U, slot, keys = [], [], [], [], []
    lamp_V, lamp_T, own, names = bake.far_lamps(lamps, lambda p: .05 + p.ahead if p.ahead else .06, LAMPS)
    room = most - len(lamp_T)

    def take(p, s, V=None, n=None):
        nonlocal room
        f = s.data["far"]
        V, n = f["V"] if V is None else V, f["N"] if n is None else n
        if isinstance(p, Posed):
            V, n = (a * [*p.turn, 1] @ np.array(p.rot).reshape(3, 3).T * [*p.turn, 1] for a in (V, n))      # (the sides are swapped below)
        room -= len(V) // 3
        if s.key not in keys:
            keys.append(s.key)
        c, z = np.cos(getattr(p, "spin", 0.0)), np.sin(getattr(p, "spin", 0.0))
        R = np.array([[c, z, 0], [-z, c, 0], [0, 0, 1]])
        v, w, t = V * [*p.turn, 1] @ R + p.at, n * [*p.turn, 1] @ R, f["uv"]
        if p.turn[0] * p.turn[1] < 0:
            v, w, t = (a.reshape(-1, 3, a.shape[1])[:, ::-1].reshape(-1, a.shape[1]) for a in (v, w, t))
        P.append(v), N.append(w), U.append(t)
        slot.extend([keys.index(s.key)] * (len(v) // 3))
    have = [(p, s) for p, s in placed if "far" in s.data]
    many = len(axles) > 2                                              # from the second axle of a group on: one block a side
    n = 0 if not any(p.kind == "cab" for p, _s in placed) else next((i for i, a in enumerate(axles) if not a.steered), len(axles))       # a truck's front axles, each wheel by itself
    blocks = _groups(axles[n:]) if many else []
    lead = {w for a in axles if not any(a in q for q in blocks) for w in a.wheels.values()}
    rest = []
    for p, s in have:
        if p.kind in ("cab", "body"):
            take(p, s)
        elif p.kind.startswith("wheel") and p.node in lead:
            take(p, s)
        elif not p.kind.startswith("wheel"):
            rest.append((p, s))
    for block in blocks:
        lo, hi = min(a.x - a.r for a in block), max(a.x + a.r for a in block)
        p, s = next((p, s) for p, s in have if p.kind.startswith("wheel") and p.node == block[0].wheels["L"])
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
