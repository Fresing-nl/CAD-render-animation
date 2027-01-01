"""The lifting gear's Close-up forms (task 0918): which drawn piece has one, and how it is made.

A shape function of ``core/`` with ``@gear_hardware.close_up`` has one: its pieces remember what they were asked for
(``lifting_shapes.Mesh.close``), ``mark`` writes that on the Blender mesh they become part of (``lifting_wrap.mesh_of``, so
every drawer of gear), and for a picture that needs it ``make`` asks the function again with ``lv=CLOSE``."""

from __future__ import annotations

import importlib
import json

import numpy as np

from ..core import gear_hardware as HW

LOOKS = {}              # look of ``gear_hardware`` -> fn(the Normal form's material) -> the material from very near


def mark(me, parts, M) -> None:
    """``parts`` = [(level, slot, Mesh)] as ``mesh_of`` takes them, their triangles in this order the mesh's faces."""
    from . import close_up
    found: dict = {}
    for i, (lv, slot, m) in enumerate(parts):
        if m.close is None or lv != 1 or not len(m.tris):
            continue
        recipe, F = m.close
        F = M @ F
        key = json.dumps([recipe, np.round(F, 6).tolist()])
        row = found.setdefault(key, {"r": recipe, "F": F, "on": [], "slots": {}})
        row["on"].append(i)
        row["slots"][0 if m.look is None else int(m.look[0])] = int(slot)
    if not found:
        return
    whole = len(found) == 1 and len(next(iter(found.values()))["on"]) == sum(1 for lv, _s, m in parts if lv == 1 and len(m.tris))
    if not whole:
        piece = np.zeros(len(parts), np.int32)
        for n, row in enumerate(found.values(), 1):
            piece[row["on"]] = n
        at = me.attributes.new(close_up.PIECE, "INT", "FACE")
        at.data.foreach_set("value", np.repeat(piece, [len(m.tris) for _lv, _s, m in parts]).astype(np.int32))
    for n, row in enumerate(found.values(), 1):
        first = min(row["slots"].values())
        inv = np.linalg.inv(row["F"])
        pts = np.vstack([parts[i][2].verts for i in row["on"]]) @ (inv @ M)[:3, :3].T + (inv @ M)[:3, 3]
        close_up.mark(me, "gear", row["r"], row["F"], None if whole else n, [pts.min(0), pts.max(0)],
                      [row["slots"].get(k, first) for k in range(5)])


def shape(recipe: dict):
    """The Close-up form as a ``lifting_shapes.Mesh``."""
    module, name = recipe["f"].split(".")
    if not module.isidentifier() or not name.isidentifier():
        raise ValueError(recipe["f"])
    if module == "gear_beams":
        from ..core import gear_close_beams as beams
        return getattr(beams, name)(*recipe["a"])
    return getattr(importlib.import_module(f"..core.{module}", __package__), name)(*recipe["a"], lv=HW.CLOSE)


def make(recipe: dict, have: list):
    from . import close_looks, lifting_wrap
    m = shape(recipe)
    if recipe["f"].startswith("gear_beams."):
        from . import gear_close_looks, render
        paint = close_looks.painted(have[HW.BODY]) if have else None
        colour = tuple(render.linear_to_srgb(c) for c in paint[0]) if paint else None
        return gear_close_looks.mesh("close-up", m, colour=colour)
    rows = HW.by_look(m)
    me = lifting_wrap.mesh_of("close-up", [(1, i, p) for i, (_k, p) in enumerate(rows)])
    for k, _p in rows:
        me.materials.append(close_looks.gear(k, have[k] if k < len(have) else None))
    close_looks.wear(me, m, rows)
    return me


def choice(scene, ob) -> str:
    """The level chosen for the gear of the load it belongs to."""
    from . import lifting_rig
    name = ob.get(lifting_rig.TAG)
    if not name:
        return "AUTO"
    from . import lifting
    ld = next((x for x in lifting.plan(scene).loads if x.name == name), None)
    return getattr(ld, "gear_detail", "AUTO") if ld is not None else "AUTO"


def changed(ld, scene) -> None:
    """``gear_detail`` of a load was changed: its gear shows it at once (Normal or Light in the view)."""
    from . import props_scale as PS
    for r in ld.rig_objects:
        if r.obj is not None and r.obj.modifiers.get(PS.MODIFIER) is not None:
            PS.ensure_modifier(r.obj, scene)


from .close_up import Source  # noqa: E402

CLOSE_UP = (Source("gear", make, choice=choice),)
