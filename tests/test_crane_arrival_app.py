"""0847f in Blender. The four built-in cranes drive in, stop where placed and set up."""

SECS = 173      # until a run has recorded it (task 1022)

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, crane_arrival as CA, drive as DR, hook_tie, joints, lifting, vehicle_presets as VP,  # noqa: E402
                                    vehicle_rig as VR, workspaces)
from fresing_render.core import crane_arrival as A, vehicle_rig as V  # noqa: E402

LIB = os.path.join(os.path.dirname(fresing_render.__file__), "data", "lifting")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(name="AT-40", at=(3.0, 2.0, 0.0), heading=0.4):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    c = lifting.place(bpy.context, os.path.join(LIB, name), location=at, heading=heading)
    bpy.context.view_layer.update()
    return scene, c


def box(name, x, y, half, height, z=0.0):
    me = bpy.data.meshes.new(name)
    v = [(a * half, b * half, c) for c in (0.0, height) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    ob["fr_prop"] = "box"
    ob.location = (x, y, z)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def world(ob):
    return np.array(ob.matrix_world, float)


def frame(scene, t, a):
    scene.frame_set(animation.frame_of(a, t))


OFF = ["Hook lowered", "Sling slack", "Hook let go", "Hook up again"]            # its hook comes off the bumper


def shown(scene, crane):
    """What stands otherwise than on the road (there its hook is tied to its bumper)."""
    tied = hook_tie.values(scene, crane)
    return {k: v for k, v in lifting.values(scene, crane).items() if abs(v - tied.get(k, 0.0)) > 0.05}


def test_it_drives_in_and_sets_itself_up():
    scene, c = fresh()
    root, W = c.root, world(c.root)
    assert lifting.apply_pose(scene, c, "Working")
    want = {**lifting.values(scene, c), hook_tie.JOINT: 0.0}
    got = CA.make(scene, c)
    c, a = lifting.crane_named(scene, c.name), got["anim"]
    assert got["side"] == A.LEFT and got["notes"] == []
    assert [(b.kind, b.name) for b in a.blocks][:4] == [("POSE", CA.POSE), ("DRIVE", CA.DRIVE), ("JOINT", "Legs out"), ("JOINT", "Jacks down")]
    assert np.allclose(world(root), W, atol=1e-6)                                          # it stands as it stood
    assert lifting.values(scene, c) == pytest.approx(want, abs=1e-2)
    assert VP.mode_of(VR.spec(VR.rigs(scene)[0])) == VP.SITE
    info = animation.bake(scene, a)
    assert info["warnings"] == []
    scene.frame_set(1)
    assert shown(scene, c) == {} and np.linalg.norm(world(root)[:2, 3] - W[:2, 3]) > 30.0       # from the first picture on
    drive_end = a.blocks[1].start + a.blocks[1].duration
    frame(scene, drive_end, a)
    assert shown(scene, c) == {} and np.allclose(world(root), W, atol=3e-3)
    frame(scene, a.blocks[2].start + a.blocks[2].duration, a)
    assert set(shown(scene, c)) == {"Outriggers"} and np.allclose(world(root), W, atol=3e-3)
    let, up = next(b for b in a.blocks if b.name == "Hook let go"), next(b for b in a.blocks if b.name == "Boom up")
    frame(scene, let.start, a)
    assert 50.0 < lifting.values(scene, c)[hook_tie.JOINT] < 99.0                         # still on the hook, slack
    frame(scene, up.start, a)
    assert set(shown(scene, c)) == {"Outriggers", "Jacks", "Hoist", hook_tie.JOINT} and lifting.values(scene, c)["Hoist"] == pytest.approx(0.0, abs=0.1)
    scene.frame_set(scene.frame_end)
    assert lifting.values(scene, c) == pytest.approx(want, abs=1e-1)
    # its wheels rolled as far as the way is long
    js = VR.joints_of(scene, VR.rigs(scene)[0])
    track = DR.track_of(scene, got["drive"], animation.fps_of(a))
    metres = np.hypot(np.diff(track.x), np.diff(track.y)).sum()
    r = V.radius(VR.spec(VR.rigs(scene)[0])["axles"][0]["sides"]["L"])
    rolls = [abs(joints.get_value(j)) * r for k, j in js.items() if k.endswith(".roll")]
    assert min(rolls) > 0.8 * metres and max(rolls) < 1.25 * metres
    animation.clear_keys(scene)
    assert np.allclose(world(root), W, atol=1e-6) and lifting.values(scene, c) == pytest.approx(want, abs=1e-2)


@pytest.mark.parametrize("file", ["AT-100.step.gz", "AT-250.step.gz", "AT-500.step.gz"])        # (AT-40: every other test here)
def test_the_bigger_cranes_arrive_too(file):
    from fresing_render.blender.tour_sets import crane_arrival as T
    name = file.split(".")[0]
    assert os.path.isfile(os.path.join(LIB, name, file))
    scene, c = fresh()
    lifting.remove(scene, c)
    _crane, got = T.set_up(scene, name)
    info = animation.bake(scene, got["anim"])
    assert got["notes"] == [] and info["warnings"] == []
    T.check_arrival(scene, name)
