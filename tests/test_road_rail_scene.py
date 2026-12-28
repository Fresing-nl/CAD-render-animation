"""Task 0907a: rail gear in the scene (``blender/road_rail.py``): a van's own, a gear for any other vehicle by numbers, where its pieces stand.

    ~/venv/bin/python -m pytest -q tests/test_road_rail_scene.py
"""
from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from fresing_render.blender import road_rail as RR  # noqa: E402
from fresing_render.blender import vehicle_rig as VR  # noqa: E402
from fresing_render.blender import vehicles as B  # noqa: E402
from fresing_render.core import drive_car as C  # noqa: E402
from fresing_render.core import drive_models, rail_drive as D, rail_gear as G, rail_net as N, road_rail as R, vehicles as V  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def wheels_at(ob):
    """The middle of a rail axle in the world."""
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world.translation)


def test_a_van_goes_onto_the_track():
    scene = bpy.context.scene
    root = B.add(scene, V.change(V.new("van"), at_front=["rail_front"], at_rear=["rail_rear"]), parts=True)
    assert RR.why_not(root) == "" and len(RR.nodes(root)) == 8
    text = B.rig(root)
    VR.set_up(scene, root, text)
    g = RR.gear_of(root)
    size = V.design_of(B.spec(root)).size(B.spec(root))
    w = N.work(N.Net("NL", (N.Track("t", ((0, 0), (300, 0))),)))
    mv = R.Move(g, N.Place("t", 63.0, 1), start=(50.0, -20.0, 1.1), goals=(D.Goal("t", 90),), nose=size.front, tail=size.rear, width=size.width)
    d = R.work(w, mv, C.from_rig(text, drive_models.make("car", "Van")), floors=R.crossing(w, "t", 60, 14, 90, 1.1, 9))
    there = RR.nodes(root)
    RR.put(scene, root, d, 0.0)
    assert wheels_at(there["rail_f_axle"])[2] > .3
    RR.put(scene, root, d, d.seconds)
    for tag, e in zip(RR.TAGS, (g.front, g.rear)):
        x, y, z = wheels_at(there[tag + "_axle"])
        assert abs(y) < .002 and abs(z - e.r) < .002                                  # its middle one radius above the rail
        foot, eye = there[tag + "_ram"].matrix_world, there[tag + "_rod"].matrix_world
        f, q = foot.translation, eye.translation
        rest = Vector((e.eye[0], 0, e.eye[1]))
        assert (q - f).length == pytest.approx(e.ram(d.at([d.seconds]).front[0] if tag == "rail_f" else d.at([d.seconds]).rear[0])[0], abs=1e-3) and rest.length > 0
    js = {j.name for j in scene.fresing.joints}
    vals = RR.joint_values(scene, root, d.at([1.0, 2.0]))
    assert set(vals) <= js and any("teer" in k for k in vals) and len(vals) >= 9
    RR.raised(root)
    assert np.allclose(np.array(there["rail_f"].matrix_basis)[:3, :3], np.eye(3), atol=1e-6)


def test_any_vehicle_gets_its_gear_by_numbers():
    scene = bpy.context.scene
    top = bpy.data.objects.new("Mine", None)
    scene.collection.objects.link(top)
    assert RR.why_not(top) == "it has no rail gear"
    g = G.fit((G.Tyre(0, .40, .90, .24, steered=True), G.Tyre(-3.6, .40, .90, .24)), nose=.9, tail=-4.7, clear=.30, name="Mine")
    F = Matrix.Translation((5, 2, 0)) @ Matrix.Rotation(np.pi, 4, "Z")                # it looks the other way in its own coordinates
    made = RR.fit_on(scene, top, g, frame=F)
    assert len(made) == 9 and RR.gear_of(top) == g and RR.why_not(top) == ""
    a, b = g.down()
    st, z = g.stand(a, b), np.zeros(1)
    M = np.array(Matrix.Translation((40, 0, st.z)) @ Matrix.Rotation(-st.pitch, 4, "Y"))
    for ob, q in RR.rows(top, g, R.Pose(z, M[None], z, {}, z[None], np.array([a]), np.array([b]), z, z, z)).items():
        ob.matrix_basis = Matrix(q[0].tolist())
    x, y, h = wheels_at(RR.nodes(top)["rail_f_axle"])
    assert x == pytest.approx(40 + g.axles()[0], abs=.002) and abs(y) < .002 and h == pytest.approx(g.front.r, abs=.002)
    n = len(bpy.data.objects)
    RR.fit_on(scene, top, g, frame=F)
    assert len(bpy.data.objects) == n                                                # made again, not twice
    RR.take_off(top)
    assert len(bpy.data.objects) == n - 9 and RR.gear_of(top) is None
