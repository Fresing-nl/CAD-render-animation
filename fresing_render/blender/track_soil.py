"""Tracks on the live ground (task 0922a; the ground itself: ``soil.py``, ``tasks/0861/APP-API.md``).

A machine on track sets whose tracks are ticked as "Presses" in 4 Motion > Live ground rides **on the soil as nobody has dug it
yet**, a little below its surface: how much says the kind of soil (``PRESSES``). So the ground its tracks press down never has
to know where the machine stands and the machine never asks what its own share has just thrown up – neither waits for the other.
The print is the live ground's own work: the tracks go through the soil that much deeper. A track that is not ticked leaves no
print, so it stands on the surface, also beside one on the same machine that is (task 0934: ``core.track_ride.Track.ground``).
"""

from __future__ import annotations

import numpy as np

from . import build

PRESSES = {"DRY": 0.03, "WET": 0.015, "CLAY": 0.02, "GRAVEL": 0.01, "MUD": 0.06}      # m a track goes into it
SAME = 0.05                                 # m: a floor this near the soil's surface is what the bed takes the place of


def key(scene) -> tuple:
    """Changes when the tracks may go into the ground another way (cheap: a panel asks)."""
    from . import soil
    if not soil.wanted(scene):
        return ()
    s = soil.settings(scene)
    return (s.kind, soil.ground_kind(scene), round(float(s.level), 4), *((ob.name, bool(row.press)) for row, ob in soil.entries(scene)))


def presses(scene, sp: dict) -> list | None:
    """Per set, per track: is it ticked as pressing (itself, a part of it, or a sub-assembly it is in)? None: no live ground."""
    from . import soil, tracks
    from .track_ride import _uid, parts_below, track_item
    if not soil.wanted(scene):
        return None
    names, uids = set(), set()
    for row, ob in soil.entries(scene):
        if row.press:
            for o in (ob, *(parts_below(ob, scene) if ob.get(build.PROP_KIND) in build.MODEL_KINDS else ())):
                names.add(o.name)
                uids.add(_uid(o))
    uids -= {"", None}

    def on(t) -> bool:
        it = track_item(scene, t.get("key", ""))
        own = [o for o in (*tracks.parts_of(scene, it), *tracks.wheel_parts(scene, it), it.make.block, it.run)
               if o is not None] if it is not None else []
        return any(o.name in names for o in own) or not uids.isdisjoint(t.get("parts", ()))
    return [[on(t) for t in s["tracks"]] for s in sp["sets"]]


def sinks(scene, rig, sp: dict) -> float | None:
    """Metres the machine's pressing tracks go into the live ground; 0: none is ticked as pressing; None: no live ground."""
    from . import soil
    got = presses(scene, sp)
    if got is None:
        return None
    return PRESSES[soil.settings(scene).kind] if any(map(any, got)) else 0.0


def pressed(scene, rig, sp: dict, ground, press: bool = True):
    """fn(heights, who) -> heights: what ``ground`` (``ground_drag.Ground``) says, with the soil as the tracks press it
    (``press`` False: as it is, for a track that is not ticked). None without a live ground."""
    from . import soil, surroundings
    deep = sinks(scene, rig, sp)
    if deep is None:
        return None
    if not press:
        deep = 0.0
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
