"""Tracks on the live ground (task 0922a; the ground itself: ``soil.py``, ``tasks/0861/APP-API.md``).

A machine on track sets whose tracks are ticked as "Presses" in 4 Motion > Live ground rides **on the soil as nobody has dug it
yet**, a little below its surface: how much says the kind of soil (``PRESSES``). So the ground its tracks press down never has
to know where the machine stands and the machine never asks what its own share has just thrown up – neither waits for the other.
The print is the live ground's own work: the tracks go through the soil that much deeper. A track that is not ticked leaves no
print, so it stands on the surface.
"""

from __future__ import annotations

import numpy as np

from ..core import track_sets as S
from . import build

PRESSES = {"DRY": 0.03, "WET": 0.015, "CLAY": 0.02, "GRAVEL": 0.01, "MUD": 0.06}      # m a track goes into it
SAME = 0.05                                 # m: a floor this near the soil's surface is what the bed takes the place of


def sinks(scene, rig, sp: dict) -> float | None:
    """Metres the machine's tracks go into the live ground; 0: they are not ticked as pressing; None: no live ground."""
    from . import soil, tracks
    from .track_ride import _uid, parts_below, track_item
    if not soil.wanted(scene):
        return None
    mine = S.all_parts(sp)
    items = [track_item(scene, t.get("key", "")) for s in sp["sets"] for t in s["tracks"]]
    runs = {o.name for it in items if it is not None for o in (*tracks.parts_of(scene, it), it.make.block, it.run)
            if o is not None}
    for row, ob in soil.entries(scene):
        if not row.press:
            continue
        under = parts_below(ob, scene) if ob.get(build.PROP_KIND) in build.MODEL_KINDS else [ob]
        if any(o.name in runs or (_uid(o) and _uid(o) in mine) for o in under) or ob.name in runs:
            return PRESSES[soil.settings(scene).kind]
    return 0.0


def pressed(scene, rig, sp: dict, ground):
    """fn(heights, who) -> heights: what ``ground`` (``ground_drag.Ground``) says, with the soil as the tracks press it. None
    without a live ground."""
    from . import soil, surroundings
    deep = sinks(scene, rig, sp)
    if deep is None:
        return None
    kind = soil.ground_kind(scene)
    level = None
    if kind == "BED":
        level = float(soil.settings(scene).level)
    elif kind == "SEABED":
        level = float(surroundings.seabed_z(scene))
    env = np.array([ob.get("fr_env") is not None for ob, _inst in ground.objs] + [False, False])      # (-1: the terrain, -2: nothing)

    def fn(h, who):
        soft = who < 0 if level is None else (who < 0) | env[who] | (np.abs(h - level) < SAME)
        if kind == "TERRAIN":
            return np.where(who == -1, h - deep, h)
        if kind == "SEABED":                                 # (its floor may have shapes of its own)
            return np.where(soft, np.where(who == -2, level, h) - deep, h)
        return np.where(soft | (h < level - deep), level - deep, h)
    return fn
