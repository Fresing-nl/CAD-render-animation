"""Scenes with a crane whose winch works at sea (task 0858d), shared by the ``test_lifting_sea*`` files."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")

A, P = "TEST A-FRAME", "TEST PEDESTAL CRANE"


def update():
    bpy.context.view_layer.update()


def new():
    from fresing_render.blender import lifting, setup_crane as SC, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    lifting.forget()
    SC.forget()
    return sc


def pose(sc):
    from fresing_render.blender import deck_example as DE
    DE.set_to(sc, crane(sc), Slew=0.0, Main_boom=40.0, Knuckle=-45.0, Extension=1000.0, Hoist=8000.0)


def on_deck(state="ROUGH", strong=True):
    """The app's own work vessel in the sea with both test cranes on her. ``strong``: the pedestal crane has the winch of study
    0616 (2.0 m/s, 1.5 m/s², 0.1 s at the hook; its block hangs on two falls)."""
    from fresing_render.blender import deck_example as DE, vessel_motion as VM
    sc = new()
    DE.on_own_vessel(sc)
    sc.fresing.sea_state = state
    VM.settings(sc).enabled = True
    VM.changed(sc)
    pose(sc)
    if strong:
        w = crane(sc).winch
        w.speed, w.accel, w.delay = 4.0, 3.0, 0.1
    sc.frame_end = 125
    update()
    return sc


def crane(sc, name=P):
    from fresing_render.blender import lifting
    return lifting.crane_named(sc, name)


def hoist(sc, name=P):
    from fresing_render.blender import lifting_sea as LS
    return LS.hoist(sc, crane(sc, name))


def mode(sc, m, name=P):
    from fresing_render.blender import lifting_sea as LS
    LS.set_mode(sc, crane(sc, name), m)
    update()


def film(sc, seconds=6.0, moves=(), fps="25"):
    """A film of ``seconds``. ``moves``: (crane, joint, start, duration, value in degrees / mm)."""
    from fresing_render.blender import lifting
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = f"Film {len(sc.fresing.animations)}", fps, 0.0
    b = a.blocks.add()
    b.kind, b.start, b.duration = "VESSEL", 0.0, seconds
    b.vw_mode = "STILL"
    for c, jn, t, d, v in moves:
        from fresing_render.blender import joints
        j = joints.find(sc, lifting.prefix(crane(sc, c)) + jn)
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", j.name, t, d
        if j.kind == "SLIDE":
            b.to_dist = v / 1000.0
        else:
            b.to_angle = math.radians(v)
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def bake(sc, a):
    from fresing_render.blender import animation
    return animation.bake(sc, a)


def look(sc, name=P, step=5, last=None):
    """At every ``step``-th frame: the hook (its joint's motion), the rope's top and the crane's root, as Blender shows them."""
    j = hoist(sc, name)
    hook, tip, root = [], [], []
    for f in range(1, (last or sc.frame_end) + 1, step):
        sc.frame_set(f)
        F = np.array(j.frame.matrix_world, float)
        d = F[:3, 2] / np.linalg.norm(F[:3, 2])
        hook.append(np.array(j.motion.matrix_world.translation))
        tip.append(F[:3, 3] - (d if d[2] < 0 else -d) * j.swing_top)
        root.append(np.array(crane(sc, name).root.matrix_world))
    return np.array(hook), np.array(tip), np.array(root)


def keys(sc) -> dict:
    """Every curve and driver of every object, as numbers."""
    from fresing_render.blender import animation
    out = {}
    for ob in sc.objects:
        ad = ob.animation_data
        if ad is None:
            continue
        for fc in ad.drivers:
            out[ob.name, "d", fc.data_path, fc.array_index] = (fc.driver.expression, tuple(
                tuple(k.co) for k in fc.keyframe_points), tuple(tuple(v.targets[0].data_path for v in fc.driver.variables)))
        cb = animation._bag(ob)
        for fc in cb.fcurves if cb is not None else ():
            out[ob.name, "k", fc.data_path, fc.array_index] = tuple(tuple(k.co) for k in fc.keyframe_points)
    return out
