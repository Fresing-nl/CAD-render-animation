"""Scenes with vessels that sail (task 0839b), shared by the ``test_vessel_sail*`` files."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
BARGE = os.path.join(DATA, "test_thrusters.step")        # a hull 39.5 m x 11.8 m with thrusters under it, bow at +x
CRANE = os.path.join(DATA, "test_crane_a.step")


def mods():
    from fresing_render.blender import animation, build, vessel_motion as VM, vessel_sail as VS
    return animation, build, VM, VS


def update():
    bpy.context.view_layer.update()


def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    return bpy.context.scene


def model(path=BARGE, x=0.0, y=0.0, deg=0.0, z=0.0):
    """A model, put at (x, y) and turned."""
    _a, build, _vm, _vs = mods()
    sc = bpy.context.scene
    before = {r.name for r in build.model_roots(sc)}
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    r = next(r for r in build.model_roots(sc) if r.name not in before)
    r.matrix_basis = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ r.matrix_basis
    update()
    return r


def sea(sc, kind="SEA", level=4.0, ocean="CUSTOM"):
    s = sc.fresing
    s.water_level = level
    s.background = kind
    if s.sea.type != ocean:
        s.sea.type = ocean
    update()


def no_camera(sc):
    """Without a camera nothing is far away: every wave counts everywhere."""
    sc.camera = None


def film(sc, seconds=20.0, fps="25"):
    """An animation that lasts ``seconds`` and moves nothing itself."""
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = f"Film {len(sc.fresing.animations)}", fps, 0.0
    b = a.blocks.add()
    b.kind, b.start, b.duration = "VESSEL", 0.0, seconds
    b.vw_mode = "STILL"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def parts(sc, root) -> list:
    _a, build, _vm, _vs = mods()
    memo = {}
    return [o for o in build.iter_parts(sc) if build.model_root_of(o, memo) == root]


def fleet(ocean="CUSTOM", line=True, seconds=20.0):
    """Two barges, a crane standing ashore, a person on the first barge and one beside it, a film."""
    _a, build, VM, VS = mods()
    from fresing_render.blender import surroundings
    sc = empty()
    a, b = model(), model(x=0.0, y=60.0, deg=30.0)
    quay = model(CRANE, x=120.0, y=-60.0)
    sea(sc, ocean=ocean)
    on, off = surroundings.add_prop(sc, "PERSON"), surroundings.add_prop(sc, "PERSON")
    on.matrix_basis = Matrix.Translation((12.0, 2.0, 3.0))
    off.matrix_basis = Matrix.Translation((60.0, -30.0, 0.0))
    update()
    ua = VS.add(sc, [a], "Anna").uid
    ub = VS.add(sc, [b], "Berta").uid
    if line:
        for u, pts in ((ua, [(160.0, 10.0), (260.0, 90.0)]), (ub, [(170.0, 150.0), (320.0, 300.0)])):
            sh = VS.ship(sc, u)
            VS.set_line(sh, [VS.start_of(sc, sh), *pts])
            sh.begins, sh.speed = "SAILING", 12.0
    film(sc, seconds)
    return sc, a, b, quay, on, off, ua, ub


def at(sc, frame, sub=0.0):
    sc.frame_set(frame, subframe=sub)
    update()


def rest(sc, obs) -> dict:
    """Where things stand when every vessel lies where it was put."""
    _a, _b, VM, _vs = mods()
    with VM.at_rest(sc):
        update()
        return {o.name: o.matrix_world.copy() for o in obs}


def truth(sc, sh, frame) -> Matrix:
    """A sailing vessel's whole motion at ``frame`` from the core alone: where she was put -> where she is."""
    from fresing_render.core import vessel_motion as core
    _a, _b, VM, VS = mods()
    h = VS.hull(sc, sh)
    ox, oy = VM.hull(sc)["sea_xy"]
    fps = sc.render.fps / sc.render.fps_base
    t = np.arange(0, sc.frame_end + 2) / fps
    rows, make, _k = VS._sea(sc)
    trip, why = VS.trip(sc, sh)
    assert trip is not None, why
    tr, rd = core.ride_trip(rows, trip, t, make(h.length, h.beam, sh.roll_period))
    i = int(frame)
    p = h.pivot - h.mid
    turn = Matrix.Rotation(tr.psi[i] - h.psi, 4, "Z")
    tilt = Matrix.Rotation(rd.pitch[i], 4, "Y") @ Matrix.Rotation(rd.roll[i], 4, "X")
    q = tr.psi[i] - math.pi
    at_ = Vector((tr.x[i] + ox, tr.y[i] + oy, h.mid.z)) + turn @ p + Vector((0, 0, rd.heave[i]))
    return Matrix.Translation(at_) @ Matrix.Rotation(q, 4, "Z") @ tilt @ Matrix.Rotation(math.pi - h.psi, 4, "Z") \
        @ Matrix.Translation(-h.pivot)


def flat(M: Matrix, h) -> Matrix:
    """The motion ``M`` of a hull without its heave, roll and pitch (what a Still part on it does)."""
    m = M @ Vector(h.pivot)
    d = M.to_3x3() @ Vector((math.cos(h.psi), math.sin(h.psi), 0.0))
    turn = math.atan2(d.y, d.x) - h.psi
    return Matrix.Translation((m.x, m.y, h.pivot.z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation(-h.pivot)


def apart(ob, M: Matrix) -> float:
    """The largest distance (m) of a corner of ``ob`` (or its three axes 10 m out) from where ``M`` puts it."""
    pts = [Vector(c) for c in ob.bound_box] if ob.type == "MESH" else \
        [Vector((0, 0, 0)), Vector((10, 0, 0)), Vector((0, 10, 0)), Vector((0, 0, 10))]
    return max((ob.matrix_world @ p - M @ p).length for p in pts)
