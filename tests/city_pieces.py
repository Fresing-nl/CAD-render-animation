"""What the tests of the metro cars and trams share: a car, its pieces drawn, and whether a piece is right (task 0905d2)."""
from __future__ import annotations

import bpy  # noqa: F401  (first: the package needs its mathutils)
import numpy as np
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import looks, modular, train_frame as F

BODIES = {"rail_metro_mid": "metro_car", "rail_metro_tube": "metro_car", "rail_tram_mid": "tram_car", "rail_tram_short": "tram_car", "rail_tram_old": "tram_car"}
HEADS = {"rail_metro_end": "cab_metro", "rail_metro_tube": "cab_tube", "rail_tram_end": "cab_tram", "rail_tram_old": "cab_round"}


KEPT = {}


def model(piece, level="near"):
    """The piece's shape, drawn once for the tests of a file (a close-up takes up to 20 s). Look at it, never change it."""
    k = piece.key, level
    if k not in KEPT:
        if len(KEPT) > 30:
            del KEPT[next(iter(KEPT))]
        KEPT[k] = modular.model_of(piece, level, False, F.BUDGET)
    return KEPT[k]


def new(design, **kw):
    sp = V.new(V.design(design).kind, design=design, seed=3)
    return V.change(sp, **kw) if kw else sp


def drawn(sp, *ids, level="near"):
    ps = [p for p in F.FRAME.layout(sp).pieces() if p.module.id in ids]
    assert ps, ids
    return [(p, model(p, level)) for p in ps]


def right(m, role, level=1):
    assert sum(len(q.T) for q in m.parts) <= F.BUDGET[role][level]
    assert all(np.isfinite(q.V).all() and q.mat in looks.KEYS for q in m.parts), [q.mat for q in m.parts if q.mat not in looks.KEYS]
