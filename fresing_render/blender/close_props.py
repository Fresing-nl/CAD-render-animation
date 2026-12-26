"""The Close-up forms of the props (task 0918): those ``core/props_detail.CLOSE`` has a shape for. A prop needs no mark: its
kind stands on it (``fr_prop``), so the props of older projects get them too. The assets pack's props keep their own."""

from __future__ import annotations

import numpy as np

from ..core import props_detail as P
from . import surroundings as sur
from .close_up import Source, Thing


def _things(ob, _near) -> list:
    from . import assets_scene
    kind = ob.get(sur.PROP_TAG)
    if kind not in P.CLOSE or assets_scene.is_pack(ob.data):
        return []
    lo, hi = P.CLOSE[kind].box
    return [Thing("prop", {"kind": kind}, box=np.array([lo, hi], float))]


def make(recipe: dict, have: list):
    from . import close_looks, lifting_wrap
    m = P.CLOSE[recipe["kind"]].shape()
    from ..core import gear_hardware as HW
    rows = HW.by_look(m)
    me = lifting_wrap.mesh_of("close-up", [(1, i, p) for i, (_k, p) in enumerate(rows)])
    names = P.CLOSE[recipe["kind"]].looks
    for k, _p in rows:
        me.materials.append(close_looks.prop(names[k]))
    close_looks.wear(me, m, rows)
    return me


CLOSE_UP = (Source("prop", make, tag=sur.PROP_TAG, things=_things),)
