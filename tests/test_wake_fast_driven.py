"""Task 0838d, round 2 (review 1011c, findings 8 and 9): a boat that is driven takes her hollow, her spray and her lift along, at
the speed of the drive – alone and as the second vessel, also when she was put turned –, and Vessel at work on Still leaves them."""

from __future__ import annotations

SECS = 229      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import sail_scenes as S  # noqa: E402

KN = 1852.0 / 3600.0


@pytest.fixture(scope="module", autouse=True)
def app(tmp_path_factory):
    import fresing_render
    from fresing_render.blender import ops_import
    fresing_render.register()
    keep = list(ops_import._ROOT_OVERRIDE)
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("driven") / "cache")]
    yield
    ops_import._ROOT_OVERRIDE[:] = keep
    fresing_render.unregister()


def boat(x=0.0, y=0.0, deg=0.0):
    r = S.model()
    r.matrix_basis = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ Matrix.Scale(0.25, 4) \
        @ r.matrix_basis
    S.update()
    return r


def camera(sc, x, y, z=14.0):
    """The sea's mesh is fine near the camera only."""
    ob = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    ob.location = (x, y, z)
    sc.collection.objects.link(ob)
    sc.camera = ob
    S.update()


def drive(sc, root, way, knots=36.0):
    from fresing_render.blender import animation, vessel_sail as VS
    from fresing_render.blender import drive as DR, drive_sea as SEA
    sh = SEA.vessel_of(sc, root)
    x, y = VS.start_of(sc, sh)
    it = DR.add(sc, root, [(x, y), *[(x + a, y + b) for a, b in way]], kind="vessel", preset="RIB")
    it.speed = knots * KN
    a, _b = DR.add_step(sc, it)
    a.fps, a.tail = "25", 1.0
    DR.changed(sc, it)
    animation.bake(sc, a)
    S.update()
    return sh


def seen(sc, sh, root, rest, frame):
    """(her middle, her heading, the spray's points, the hollow's deepest place) at a frame."""
    from fresing_render.blender import vessel_sail as VS, wake_fast as WF
    S.at(sc, frame)
    dg = bpy.context.evaluated_depsgraph_get()
    h = VS.hull(sc, sh)
    M = root.matrix_world @ rest.inverted()
    mid, bow = M @ h.mid, M.to_3x3() @ Vector((math.cos(h.psi), math.sin(h.psi), 0.0))

    def points(ob):
        me = ob.evaluated_get(dg).to_mesh()
        co = np.empty(3 * len(me.vertices), np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ np.array(ob.matrix_world.to_3x3()).T + np.array(ob.matrix_world.translation)
        fast = np.empty(4 * len(me.vertices), np.float32) if WF.ATTR in me.attributes else None
        if fast is not None:
            me.attributes[WF.ATTR].data.foreach_get("color", fast)
        ob.to_mesh_clear()
        return co, fast
    spray = points(WF._sprays()[0])[0]
    co, fast = points(WF._sea())
    near = np.abs(fast.reshape(-1, 4)).sum(axis=1) > 1e-3
    return mid, math.atan2(bow.y, bow.x), spray, co[near]


@pytest.mark.parametrize("deg, mode", [(0.0, "AHEAD"), (0.0, "STILL"), (50.0, "STILL")])
def test_alone_and_driven_she_takes_them_along(deg, mode):
    from fresing_render.blender import vessel_sail as VS, vessel_work, wake_fast as WF
    from fresing_render.core import vessel_work as VW
    sc = S.empty()
    root = boat(deg=deg)
    S.sea(sc, level=1.0)
    sc.fresing.vessel_work.mode = mode
    sc.fresing.weather.vessel_speed = 40.0 if mode == "AHEAD" else 6.0
    VS.add(sc, [root], "Fast")
    S.update()
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    rest = root.matrix_world.copy() if mode == "STILL" else S.rest(sc, [root])[root.name]
    camera(sc, 105.0 * c, 105.0 * s)
    sh = drive(sc, root, [(460.0 * c, 460.0 * s)])
    assert not [w for w in VS.cannot(sc) if "Still" in w]
    lay = vessel_work.stored_layout(sc)
    assert 9.0 < 2 * lay["hl"] < 11.0
    mid, psi, spray, hollow = seen(sc, sh, root, rest, 324)
    kn = sc[VW.prop("ahead")]
    assert kn > 20.0 and math.hypot(mid.x, mid.y) > 80.0
    assert abs(math.remainder(psi - math.radians(deg), math.tau)) < 0.05
    u = np.array([math.cos(psi), math.sin(psi)])
    along = (spray[:, :2] - np.array(mid)[:2]) @ u
    aside = (spray[:, :2] - np.array(mid)[:2]) @ np.array([-u[1], u[0]])
    assert len(spray) > 500 and -9.0 < along.min() and along.max() < 6.0
    assert aside.min() < -1.0 and aside.max() > 1.0 and abs(aside.min() + aside.max()) < 1.5
    along = (hollow[:, :2] - np.array(mid)[:2]) @ u
    assert len(hollow) > 60 and along.max() < 6.0 and -60.0 < along.min() < -8.0      # behind her, not at the start
    top = WF.top_speed(sc)
    assert top == 40.0 if mode == "AHEAD" else kn - 0.01 <= top < 40.0


def test_the_second_vessel_is_driven_and_the_first_lies_still():
    from fresing_render.blender import vessel_sail as VS, wake_fast as WF
    sc = S.empty()
    one = S.model(y=90.0)
    S.sea(sc, level=5.15)
    VS.add(sc, [one], "Anna")
    two = boat(0.0, -40.0)
    two.matrix_basis = Matrix.Translation((0.0, 0.0, water(sc) - 1.0)) @ two.matrix_basis
    S.update()
    VS.add(sc, [two], "Fast")
    S.update()
    was, rest = one.matrix_world.copy(), two.matrix_world.copy()
    camera(sc, 105.0, -40.0)
    sh = drive(sc, two, [(460.0, 0.0)])
    assert WF.boat(sc) is not None and 9.0 < WF.boat(sc).length < 11.0
    mid, _psi, spray, hollow = seen(sc, sh, two, rest, 324)
    assert mid.x - rest.translation.x > 80.0
    assert np.abs(spray[:, 0] - mid.x).max() < 10.0 and np.abs(spray[:, 1] - mid.y).max() < 12.0
    assert len(hollow) > 60 and hollow[:, 0].max() < mid.x + 6.0 and hollow[:, 0].min() > mid.x - 60.0
    assert (one.matrix_world.translation - was.translation).length < 1.0
    assert [q.name for q in VS.ships(sc) if WF.hers(sc, q)] == ["Fast"]


def water(sc) -> float:
    from fresing_render.blender import vessel_motion as VM
    return float(VM.hull(sc)["water"])
