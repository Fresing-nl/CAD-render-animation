"""A ship floats (task 0851c): the first time the open sea is picked, the model's parts are read and, when they are a
hull, Water level is set to a third of its height (``core/draught.py``). Never over a level somebody set, never on the
vessel deck or the quay."""

from __future__ import annotations

import numpy as np

SMALL = 0.01           # in a big model, parts under 1 % of the model's size are left out of the reading (bolts)
MANY = 2000


def models(scene) -> tuple[list, float]:
    """(each model's triangles in world coordinates, the lowest point the surroundings stand on) – the same parts and
    the same still moment the surroundings measure."""
    from . import build, logic, surroundings, vessel_motion
    with vessel_motion.at_rest(scene), logic.awake(scene):
        mn, mx = surroundings._model_box(scene)
        parts = [ob for ob in build.iter_parts(scene) if not ob.get(build.PROP_EXCLUDED)]
        small = SMALL * float(np.linalg.norm(mx - mn)) if len(parts) > MANY else 0.0
        meshes: dict = {}
        roots: dict = {}
        memo: dict = {}
        for ob in parts:
            root = build.model_root_of(ob, memo)
            if surroundings._is_crane(root) or ob.data is None:
                continue
            me = ob.data
            got = meshes.get(me.name)
            if got is None:
                me.calc_loop_triangles()
                co = np.empty(len(me.vertices) * 3, dtype=np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                index = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
                me.loop_triangles.foreach_get("vertices", index)
                size = float(np.linalg.norm(np.ptp(co, axis=0))) if len(co) else 0.0
                got = meshes[me.name] = (co[index], size)
            tris, size = got
            M = np.array(logic.world(ob), dtype=np.float32)
            if small and size * float(np.linalg.norm(M[:3, 0])) < small:
                continue
            roots.setdefault(root.name if root is not None else "", []).append(tris @ M[:3, :3].T + M[:3, 3])
    return [np.concatenate(t).reshape(-1, 3, 3) for t in roots.values()], float(mn[2])


def suggest(scene) -> tuple[float, float] | None:
    """(water level, how much of it lies under the keel) for this project, or None when the model is no hull."""
    from ..core import draught
    got, bottom = models(scene)
    return draught.suggest(got, bottom, float(scene.fresing.floor_offset))


def background_picked(s) -> None:
    """Called when the background changes, before the surroundings are made again. Once per project: writing Water
    level marks it as set, and a set level is never touched."""
    from . import build, surroundings
    if s.is_property_set("water_level"):
        return
    root = surroundings.root_object()
    if root is not None and root.get("fr_kind") == "SEA":      # the project has its sea already: leave it standing
        s.water_level = s.water_level
        return
    scene = s.id_data
    if s.background != "SEA" or next(build.iter_parts(scene), None) is None:
        return
    try:
        got = suggest(scene)
    except Exception as exc:                                   # never break picking a background over a suggestion
        print("Fresing Render: no water level could be suggested:", exc)
        return
    level, below = got if got else (0.0, 0.0)
    s.water_suggested, s.water_keel = level, below
    s.water_level = level


def words(s) -> str:
    """The line under Water level ('' when nothing was ever suggested)."""
    from ..core import draught, units
    if s.water_suggested <= 0.0:
        return ""
    return draught.line(float(s.water_suggested), float(s.water_keel), float(s.water_level),
                        lambda v: units.show(v, "distance", decimals=1))
