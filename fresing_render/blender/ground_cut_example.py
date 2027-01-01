"""The example of the look into the ground (task 0869b): the invented cable trencher of test_ground_cut.step
(tools/make_test_ground_cut.py) set up as a user would. Shared by the test tour, the PC check, the tests and the guide."""

from __future__ import annotations

import bpy

from . import animation, joints
from .soil_example import named

MODEL = "test_ground_cut.step"
ANIMATION = "Look into the trench"
PIN = (-2.5, 1.15)                    # m, x and z the boom turns about (as in the model's maker)
FOOT = -1.9085                        # m, the slot's bottom under the ground
BURIED = ("BOOM", "CHAIN", "CABLE GUIDE", "CABLE 1", "CABLE 2", "CABLE 3")
WAY = 7.0                             # m the machine drives


def add_joints(scene) -> list:
    """Trencher (slides along X), Boom (turns up and down)."""
    from mathutils import Vector
    m = named(scene, "TRENCHER.ASM").matrix_world
    joints.create(scene, "SLIDE", [named(scene, "TRENCHER.ASM")], m @ Vector((0, 0, 0)), m.to_3x3() @ Vector((1, 0, 0)),
                  name="Trencher")
    joints.create(scene, "ROTATE", [named(scene, "BOOM.ASM")], m @ Vector((PIN[0], 0, PIN[1])), m.to_3x3() @ Vector((0, 1, 0)),
                  name="Boom")
    bpy.context.view_layer.update()
    return ["Trencher", "Boom"]


def set_up(scene, length: float = 11.0) -> None:
    """The choices: the chain digs, the cable is what the depth line shows."""
    s = scene.fresing.ground_cut
    s.digger, s["length"] = named(scene, "CHAIN"), length
    s["staff_at"], s["mark_at"] = 28.0, 62.0                          # (both in the picture of ``camera_place``)
    s.mark_part, s["mark_text"] = named(scene, "CABLE 1"), "Cable"
    s.on = True


def add_animation(scene, seconds: float = 6.0):
    """The ground opens while the machine drives."""
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"
    k = seconds / 6.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing, b.use_from, b.to_dist = "JOINT", "Trencher", 0.0, 6.0 * k, "LINEAR", True, WAY
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.easing, b.ground_from, b.ground_to = "GROUND", 0.5 * k, 2.0 * k, "SMOOTH", 0.0, 100.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def camera_place() -> tuple:
    """(eye, looks at): from the side of the cable, a little from above."""
    from mathutils import Vector
    return Vector((WAY - 8.2, -11.9, 4.9)), Vector((WAY - 4.5, 0.0, -0.45))


def make_ground(scene, make):
    """``make()`` with everything that lies in the ground hidden: a new ground lies at the lowest point of what is shown of
    the machine (task 0834c) – here its tracks."""
    from . import logic
    buried = [named(scene, n) for n in BURIED]
    logic.set_visible_flags_many(buried, True)
    try:
        return make()
    finally:
        logic.set_visible_flags_many(buried, False)
        bpy.context.view_layer.update()


def set_up_test(scene, seconds: float = 6.0):
    """On a still terrain: the slot is drawn as deep as the chain goes, no live ground."""
    from . import maker_terrain
    add_joints(scene)
    t = make_ground(scene, lambda: maker_terrain.make(scene, 80.0, 60.0, 0.5))
    t.stamps[:] = []                                                  # (grass right up to the machine, no pad)
    t._refresh(t._all())
    maker_terrain.update(scene)
    maker_terrain.take_the_floor(scene)
    set_up(scene)
    return add_animation(scene, seconds)


def result(scene) -> dict:
    """Numbers of the look into the ground now, read from what is drawn: ``open`` (m), ``deep`` = the slot (m), ``line`` =
    how long the depth line is, without the scale (0: it is not there; m), ``over`` = faces of the ground left in the opening, ``behind`` = how far the
    cut face stands behind the nearest thing in the ground (m), ``words``."""
    import numpy as np

    from . import ground_cut as C, ground_cut_draw as D
    dg = bpy.context.evaluated_depsgraph_get()
    me = C.part(scene, C.LINE).evaluated_get(dg).data
    n = dict(zip(D.NUMS, (a.value for a in me.attributes["gc_num"].data)))
    p = C._PLANS[scene.session_uid]
    over = cut = 0
    for ob, how in C.surfaces(scene):
        if how != "FINE" or ob.modifiers.get(D.MOD) is None:
            continue
        me = ob.evaluated_get(dg).data
        k = len(me.polygons)
        mid, up = np.empty(k * 3, np.float32), np.empty(k * 3, np.float32)
        me.polygons.foreach_get("center", mid)
        me.polygons.foreach_get("normal", up)
        M = np.array(ob.matrix_world)
        q = p.line.to_su((mid.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3])[:, :2])
        flat = up.reshape(-1, 3)[:, 2] > 0.5
        over += int((flat & (q[:, 0] > n["s0"] + 0.03) & (q[:, 0] < n["s1"] - 0.03) & (q[:, 1] > n["back"] + 0.03)
                     & (q[:, 1] < n["front"] - 0.03)).sum())
        cut += int((~flat).sum())
    me = C.part(scene, C.MARKS).evaluated_get(dg).data
    z, k = np.empty(len(me.vertices) * 3, np.float32), np.zeros(len(me.vertices), np.float32)
    me.vertices.foreach_get("co", z)
    v = np.zeros((len(k), 3), np.float32)
    if "gm_k" in me.attributes:
        me.attributes["gm_k"].data.foreach_get("value", k)
        me.attributes["gm_p"].data.foreach_get("vector", v.reshape(-1))
    z = (z[2::3] - v[:, 2])[np.abs(k - 1.0) < 0.1]                       # (its points without the arrowheads' own height)
    return {"open": n["s1"] - n["s0"], "deep": p.deep, "line": float(np.ptp(z)) if len(z) else 0.0, "over": over, "cut": cut,
            "behind": min((q[0] for q in p.found), default=0.0) - n["back"], "words": p.words}
