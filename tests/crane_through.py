"""Nothing of a crane goes through anything else of it (task 0897a): a crane's pieces in groups – what stands on the frame, column, main boom, knuckle, outer
boom, jib, seat, what hangs –, and every pair of groups that no pin joins is looked at triangle by triangle, on the drawn shapes. Pieces that meet at a pin
touch there on purpose: of those pairs only the parts that never belong together are looked at (``MEET``)."""
from __future__ import annotations

import numpy as np
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import kit
from fresing_render.core.vehicles.cranes import _shape

JOINTS = {"PIN", "PIN KEEPER", "PIN BOLT", "GREASE NIPPLE", "CYLINDER EYE", "BOOM BOSS", "BOOM DOUBLER", "CYLINDER LUG", "KNUCKLE HUB", "KNUCKLE FORK", "KNUCKLE LINK", "KNUCKLE LEVER",
          "HOSE", "HOSE CLAMP", "COLUMN BOSS", "JIB ARM", "JIB HOLDER"}
MEET = {("column", "stand"): {"COLUMN SOCKET", "SLEWING HOUSING", "COLUMN FOOT", "COLUMN BACK", "CRANE COLUMN", "SLEW RING"},
        ("column", "main"): JOINTS | {"COLUMN FOOT", "STRUT PIN"},
        ("knuckle", "main"): JOINTS | {"MAIN BOOM FLANGE"},
        ("knuckle", "outer"): JOINTS,
        ("jib", "outer"): JOINTS | {"BOOM TIP"},
        ("hung", "outer"): {"SHACKLE", "SHACKLE EYE", "PIN", "BOOM TIP", "HOOK PEG", "PEG CLIP", "TOOL HOLDER", "HOLDER STRAP", "TOOL HOSE", "PARKED ROPE", "WINCH ROPE", "BASKET HANGER"},
        ("hung", "jib"): {"SHACKLE", "SHACKLE EYE", "PIN", "BOOM TIP", "HOOK PEG", "PEG CLIP", "TOOL HOLDER", "HOLDER STRAP", "TOOL HOSE", "PARKED ROPE", "WINCH ROPE", "BASKET HANGER", "JIB ARM"},
        ("main", "outer"): JOINTS,
        ("hung", "main"): {"WINCH ROPE"},                              # (a stiff boom: the falls run off the sheaves)
        ("hung", "column"): {"WINCH ROPE"},                            # (a post: the rope runs over its head)
        ("column", "seat"): {"SEAT BRACKET", "SEAT STRUT", "VALVE BLOCK", "SEAT VALVE", "VALVE FOOT"}}


def groups(v, kind=None, level="near") -> dict:
    """{group: its pieces} of one crane, as it is drawn."""
    with kit.at_level(level):
        w = (kind or _shape.Work)(v.at(level, False))
        w.make()
    n = len(w.b.out) - len(w.lit) - len(w.arm)
    out: dict = {"stand": list(w.b.out[:n])}
    jib = range(*w.jib_at) if w.p.jib else ()
    for name, a, b in w.group:
        for i in range(a, b):
            out.setdefault("jib" if i in jib else name, []).append(w.b.out[n + i])
    return out


def tree(ps):
    V, T, own, m = [], [], [], 0
    for j, p in enumerate(ps):
        V.append(p.V)
        T.append(p.T + m)
        m += len(p.V)
        own += [j] * len(p.T)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())


def crossings(v, kind=None, level="near") -> set:
    """{(group, group, piece, piece)} that go through each other and should not."""
    g, out = groups(v, kind, level), set()
    names = sorted(g)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            skip = MEET.get((a, b), MEET.get((b, a), set()))
            A = [p for p in g[a] if p.name not in skip]
            B = [p for p in g[b] if p.name not in skip]
            if not A or not B:
                continue
            (la, ha), (lb, hb) = ((np.min([p.V.min(0) for p in q], 0), np.max([p.V.max(0) for p in q], 0)) for q in (A, B))
            A = [p for p in A if (p.V.max(0) >= lb).all() and (p.V.min(0) <= hb).all()]
            B = [p for p in B if (p.V.max(0) >= la).all() and (p.V.min(0) <= ha).all()]
            if not A or not B:
                continue
            ia = np.repeat(np.arange(len(A)), [len(p.T) for p in A])
            ib = np.repeat(np.arange(len(B)), [len(p.T) for p in B])
            out |= {(a, b, A[ia[x]].name, B[ib[y]].name) for x, y in tree(A).overlap(tree(B))}
    return out


# --------------------------------------------------------------------------------------------- any crane at random
ON_TRUCK = {"frame_z": 1.03, "to_front": 2.4, "to_rear": -6.5, "to_wheel": 1.2, "wheels_at": (), "to_board": .12, "bed": 7.0, "bed_floor": 0.0}


def at_random(rnd, M, **held):
    """One crane of a module with everything chosen at random, only what the module itself says goes together."""
    from fresing_render.core.vehicles import modular
    while True:
        own = {f.id: rnd.choice(f.options).id if f.sort == "one" else rnd.choice([None, round(rnd.uniform(f.lo, f.hi) / f.step) * f.step]) for f in M.fields}
        v = modular.values(M, {**own, **held}, {**ON_TRUCK, "crane_at": rnd.choice(M.places)})
        if not list(M.wrong(v)):
            return v


def told(v) -> str:
    return ", ".join(f"{n} {x}" for n, x in v._got.items() if n not in ON_TRUCK and x is not None)
