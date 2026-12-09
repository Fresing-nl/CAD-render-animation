"""Task 0192 (the owner's error on the demo in 0.2.146): "The cables could not be worked out again (StructRNA of type
Object has been removed)". The re-bake job's pass through the frames (``flex.read_steps``) hid every object the read
places do not depend on and kept Python references to them; a sea, weather or vessel setting changed while the job ran
makes the surroundings again – those objects were deleted, and putting their visibility back failed.

Now they are kept as the objects themselves and asked if they are still there (what is gone is skipped; task 0551h:
not by name – an object made again under a deleted one's name is not touched), and an object the pass READS that is deleted
meanwhile makes the job start over (``flex.ReadLost``, ``rebake.steps``).

Model: tests/data/test_moving.step, ``paths.set_up_moving_model`` (a sea cable that moves with the clock).
"""

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.dirname(HERE))
MODEL = os.path.join(HERE, "data", "test_moving.step")

import fresing_render  # noqa: E402
from fresing_render.blender import animation, flex, paths, rebake  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _built(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    paths.forget()
    flex.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    paths.set_up_moving_model(sc)
    animation.bake(sc, sc.fresing.animations[paths.MOVING_ANIMATION])
    return sc


def _shape(sc) -> np.ndarray:
    sh = paths._shapes(sc, paths.find(sc, paths.MOVING_CABLE))
    co = np.empty(len(sh.data.vertices) * 3, np.float32)
    sh.data.vertices.foreach_get("co", co)
    return co


def _stand_in(sc, name, moving=True):
    """An object like the sea's (no read place depends on it: the pass hides it). Task 0532a: the pass hides only what
    Blender works out at a frame change – the sea moves with the clock (``moving``: a keyed place); a plain object
    standing still is left as it is."""
    ob = bpy.data.objects.new(name, None)
    sc.collection.objects.link(ob)
    if moving:
        for f, x in ((1, 0.0), (20, 1.0)):
            ob.location.x = x
            ob.keyframe_insert("location", index=0, frame=f)
    return ob


def test_an_object_the_pass_hid_is_deleted_during_the_job(tmp_path):
    sc = _built(tmp_path)
    want = _shape(sc)
    _stand_in(sc, "Sea stand-in")
    gen = rebake.steps(sc, {"paths": True})
    for _ in range(5):
        next(gen)
    assert bpy.data.objects["Sea stand-in"].hide_viewport          # (hidden by the pass)
    bpy.data.objects.remove(bpy.data.objects["Sea stand-in"])      # the surroundings made again meanwhile
    for _ in gen:                                                   # (before: ReferenceError, "StructRNA of type
        pass                                                        # Object has been removed")
    assert np.abs(_shape(sc) - want).max() < 1e-5
    assert not any(o.hide_viewport for o in sc.objects if o.name.startswith("FR flex"))


def test_an_object_the_pass_reads_is_deleted_the_job_starts_over(tmp_path, monkeypatch):
    sc = _built(tmp_path)
    want = _shape(sc)
    _stand_in(sc, "Rig stand-in")
    real = rebake._paths_objects

    def with_rig(scene):                         # (a read object made again by a setting: the vessel rig)
        obs, animated = real(scene)
        rig = bpy.data.objects.get("Rig stand-in")
        return obs + ([rig] if rig is not None else []), animated
    monkeypatch.setattr(rebake, "_paths_objects", with_rig)
    gen = rebake.steps(sc, {"paths": True})
    for _ in range(5):
        next(gen)
    bpy.data.objects.remove(bpy.data.objects["Rig stand-in"])
    for _ in gen:                                # starts over without it (before: ReferenceError)
        pass
    assert np.abs(_shape(sc) - want).max() < 1e-5


@pytest.mark.parametrize("hidden", [False, True])
def test_a_still_object_is_left_shown_and_one_made_again_under_its_name_is_left_alone(tmp_path, hidden):
    """Task 0532a / 0551h: the pass hides only what costs Blender work at a frame change and puts visibility back on the
    objects it hid – kept as the objects themselves, not by name: an object deleted and made again under the same
    name meanwhile (the surroundings made again) is not the pass's – it is neither hidden nor shown by it, whatever
    its visibility was (review 0551: by name, one made HIDDEN came out shown, one made shown could be hidden)."""
    sc = _built(tmp_path)
    want = _shape(sc)
    still = _stand_in(sc, "Still stand-in", moving=False)
    _stand_in(sc, "Sea stand-in")
    gen = rebake.steps(sc, {"paths": True})
    for _ in range(5):
        next(gen)
    assert not still.hide_viewport                                  # (never hidden: it costs nothing per frame)
    assert bpy.data.objects["Sea stand-in"].hide_viewport
    bpy.data.objects.remove(bpy.data.objects["Sea stand-in"])
    again = _stand_in(sc, "Sea stand-in")                           # (the same name, made again)
    again.hide_viewport = hidden
    for _ in gen:
        pass
    assert np.abs(_shape(sc) - want).max() < 1e-5
    assert again.hide_viewport == hidden and not still.hide_viewport


def test_frame_work_rule():
    """Task 0532a: keys, drivers, constraints and modifiers make an object (and what rides on it) frame work."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    def new(name, parent=None):
        ob = bpy.data.objects.new(name, None)
        sc.collection.objects.link(ob)
        ob.parent = parent
        return ob
    plain = new("plain")
    child_of_plain = new("child of plain", plain)
    keyed = new("keyed")
    keyed.keyframe_insert("location", index=0, frame=1)
    rider = new("rider", keyed)
    rider2 = new("rider2", rider)
    con = new("con")
    con.constraints.new("COPY_LOCATION").target = keyed
    drv = new("drv")
    drv.driver_add("location", 0).driver.expression = "frame"
    me = bpy.data.meshes.new("m")
    mod = bpy.data.objects.new("mod", me)
    sc.collection.objects.link(mod)
    mod.modifiers.new("n", "NODES")
    busy = flex._frame_work(sc)
    assert {"keyed", "rider", "rider2", "con", "drv", "mod"} <= busy
    assert not {"plain", "child of plain"} & busy
