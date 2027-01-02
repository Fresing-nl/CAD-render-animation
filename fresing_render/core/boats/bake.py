"""A boat's shape as plain arrays (task 0837c1; no Blender needed but its math module)."""
from __future__ import annotations

import numpy as np

from ..vehicles import kit, thin
from . import looks, spec

NEAR, LIGHT, FAR = 80000, 8000, 400


def model(sp: dict, level: str = "near"):
    """The design's shape, "near" or "light"."""
    with kit.at_level(level):
        return spec.design_of(sp).make(sp, level)


def arrays(parts) -> tuple:
    """Parts as one mesh -> ({"V", "N", "T", "mat", "lamp"}, the lamps' faces' names)."""
    n, T = 0, []
    for p in parts:
        T.append(p.T + n)
        n += len(p.V)
    count = [len(p.T) for p in parts]
    names = sorted({p.lamp for p in parts if p.lamp})
    return {"V": np.concatenate([p.V for p in parts]).astype("f4"), "N": np.concatenate([p.N for p in parts]).astype("f4"), "T": np.concatenate(T).astype("i4"),
            "mat": np.repeat([looks.KEYS.index(p.mat) for p in parts], count).astype("i2"),
            "lamp": np.repeat([names.index(p.lamp) + 1 if p.lamp else 0 for p in parts], count).astype("i2")}, names


def triangles(m) -> int:
    return sum(len(p.T) for p in m.parts)


# --------------------------------------------------------------------------------------------- one module's shape of a boat put together (task 0890a)
CODE = 3                                # raise it when the tools change what every shape looks like


def piece(p, level: str, more: float = 1.0, folder: str = "") -> dict:
    """One ``modular.Piece`` as arrays, turned as it stands but at the zero of its own: {its node: arrays with ``at`` = the hinge its points count from}
    and ``meta`` = {"names", "lamps", "moves", "logo", "many"}. Kept in ``folder`` ("" = not kept)."""
    import hashlib
    import os
    from ..vehicles.bake import _kept
    key = f"{CODE}|{p.key}|{p.turn}|{level}|{more}"
    if level == "distant":
        key += "|2"  # keep long panels and exposed edges intact
    path = os.path.join(folder, f"{p.module.id}_{hashlib.sha256(key.encode()).hexdigest()[:16]}.npz") if folder else ""
    if level == "distant":
        def distant():
            near = piece(p, "near", more, folder)
            return {k: a if k == "meta" else thin.fewer(a) for k, a in near.items()}
        return _kept(path, distant)
    return _kept(path, lambda: _piece(p, level, more))


def _piece(p, level, more) -> dict:
    from dataclasses import asdict, replace
    from . import ship_frame as F
    m = F.placed(F.model_of(p, level, more), replace(p, at=(0.0, 0.0, 0.0)), set(), set())
    out = {"meta": {"names": {}, "lamps": [asdict(q) for q in m.lamps], "moves": {n: asdict(q) for n, q in m.moves.items()}, "logo": [[list(map(float, a)), list(map(float, n)), w, h] for a, n, w, h in m.logo],
                    "many": [[i, own, np.round(np.asarray(P, float), 4).tolist()] for i, own, P in m.many]}}
    for node in sorted({q.node for q in m.parts}):
        a, out["meta"]["names"][node] = arrays([q for q in m.parts if q.node == node])
        out[node] = a
    return out


def far_piece(lay) -> dict:
    """A whole boat from far away, as ``piece`` gives one."""
    from . import ship_frame as F
    a, names = arrays(F.far(lay).parts)
    return {"body": a, "meta": {"names": {"body": names}, "lamps": [], "moves": {}, "logo": [], "many": []}}
