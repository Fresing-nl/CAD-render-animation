"""Test tour set "lifting_worn": one crane three times – New, Slightly worn, Worn out (task 0807d).

``set_up_example`` is shared by the stop and the PC check's line ``lifting.condition``: three KB-20 beside each other on
the quay, each with its rope reeved, the condition set the way the buttons under Equipment do."""

from __future__ import annotations

import os

from ..tour import ALL, DATA, MOTION, Build, _camera, _check, _shot, _update, _yard, stop, tour_set

CRANE = "KB-20"
AT = (("NEW", (8.0, -8.0)), ("USED", (8.0, -16.0)), ("WORN", (8.0, -24.0)))


def set_up_example(scene) -> list:
    """The three cranes ``FRLiftCrane`` names, new to worn out."""
    import bpy

    from .. import lifting, lifting_rope
    out = []
    for condition, (x, y) in AT:
        c = lifting.place(bpy.context, os.path.join(DATA, "lifting", CRANE), (x, y, 0.0), 0.0)
        name = c.name
        lifting.apply_pose(scene, c, "Set up")
        _update()
        c = lifting.plan(scene).cranes[name]
        lifting_rope.reeve(scene, c)
        lifting.plan(scene).cranes[name].condition = condition
        out.append(name)
    return out


def summary(scene) -> dict:
    """Per crane: its condition, its parts, how many show a worn look, the rope's look, the roles found."""
    from ...core import crane_wear as W
    from .. import crane_wear, lifting
    out = {}
    for c in lifting.plan(scene).cranes:
        obs = crane_wear.parts_of(c)
        worn = [o for o in obs if o.material_slots and o.material_slots[0].material is not None
                and o.material_slots[0].material.get(crane_wear.PROP)]
        rope = [o for o in worn if W.parse(o.get(crane_wear.PROP))[1] == "ROPE"]
        out[c.name] = {"condition": c.condition, "parts": len(obs), "worn": len(worn), "rope": len(rope),
                       "roles": sorted({W.parse(o.get(crane_wear.PROP))[1] for o in worn}),
                       "right": all(W.parse(o.material_slots[0].material[crane_wear.PROP])[0] == c.condition for o in worn)}
    return out


@tour_set("lifting_worn", "Lifting plan, worn cranes", "test_loads.step", added="next", order=605)
def build_lifting_worn(b: Build):
    """Three KB-20 beside each other: new, slightly worn, worn out."""
    import numpy as np
    from mathutils import Vector

    from .. import crane_wear, lifting
    _yard(b)
    set_up_example(b.scene)
    _update()
    pts = [tuple(o.matrix_world @ Vector(q)) for c in lifting.plan(b.scene).cranes for o in crane_wear.parts_of(c)
           for q in o.bound_box]
    _camera(b, "ISO", "Tour lifting worn", lens=40.0, points=np.array(pts))
    _shot(b, "@lifting_condition")


def _check_lifting_condition(scene):
    s = summary(scene)
    _check([v["condition"] for v in s.values()] == [k for k, _at in AT], f"not new, slightly worn, worn out: {s}")
    new, used, worn = s.values()
    _check(new["worn"] == 0, f"the new crane shows {new['worn']} worn parts")
    for v in (used, worn):
        _check(v["worn"] >= 0.9 * v["parts"], f"only {v['worn']} of {v['parts']} parts are worn")
        _check(v["rope"] >= 1 and v["right"], "the hoist rope is not worn, or a part has another condition's look")
    return f"{worn['parts']} parts per crane; worn {new['worn']} / {used['worn']} / {worn['worn']}; {len(worn['roles'])} kinds of wear"


stop("lifting_condition", MOTION, "lifting_worn", "Lifting: new, worn and worn out",
     "Three KB-20 truck cranes stand beside each other on the quay: new, slightly worn and worn out. The slightly worn one "
     "has a greasy grey rope, chipped edges, road dirt low down and slide marks on the boom. The worn-out one has faded "
     "paint, rust on the frame, the stabiliser legs, the bed's sides and round the boom's end, bare steel tracks where the boom "
     "sections run and a dirty rope with rust in stretches. In 8 Lifting plan > Equipment pick a crane in the list: under "
     "its poses are the buttons Condition: New, Slightly worn, Worn out. Chart, masses and joints do not change.",
     where="8 Lifting plan > Equipment > Condition", since="next", check=_check_lifting_condition, models=ALL, order=862)
