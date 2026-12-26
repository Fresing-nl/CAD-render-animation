"""0667 anim – 0566's Time test of the Product video.

(a) Client view: ``fresing.output_time_test`` is allowed there (``fr_client_view`` "changes nothing in the model") and its
    PRODUCT branch calls ``product_video.make`` – the Make a product video button itself is refused in the Client view.
(b) "steps you changed are kept": ``product_video.changed`` compares only some fields (``_sig``); a user's change of a
    step's Motion (easing) or of an Assembly sequence step's Direction is not seen and the Time test makes the video
    again over it.
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_time_test_product.py
"""
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import lock, product_video, queue, workspaces  # noqa: E402
from test_studio_cameras import CRANE, _scene  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def crane(tmp_path, monkeypatch):
    sc = _scene(tmp_path, CRANE)
    monkeypatch.setattr(queue, "start", lambda context, only=None: str(tmp_path))
    yield sc
    workspaces.switch(bpy.context.scene, "All functions")


def test_client_view_time_test_makes_the_product_video(crane):
    sc = crane
    workspaces.switch(sc, "Client view")
    assert lock.ON[0] and workspaces.locked(sc)
    print("Make a product video allowed in the Client view:", lock.allowed("fresing.product_video"),
          "poll:", bpy.ops.fresing.product_video.poll())
    print("Time test allowed in the Client view:", lock.allowed("fresing.output_time_test"),
          "poll:", bpy.ops.fresing.output_time_test.poll())
    n_anim, n_obj = len(sc.fresing.animations), len(bpy.data.objects)
    r = bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT")
    a = product_video.find_animation(sc)
    print("result", r, "animations", n_anim, "->", len(sc.fresing.animations),
          "objects", n_obj, "->", len(bpy.data.objects), "product video steps:", len(a.blocks) if a else None)
    assert r == {"FINISHED"} and a is not None          # fault = pass: the locked project got a new animation


def test_a_changed_motion_is_made_again_by_the_time_test(crane):
    sc = crane
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"FINISHED"}
    a = product_video.find_animation(sc)
    sc.fresing.queue[0].status = "DONE"
    i = next(k for k, b in enumerate(a.blocks) if b.kind not in ("TITLE",))
    b = a.blocks[i]
    old_ease = b.easing
    new_ease = next(e.identifier for e in b.bl_rna.properties["easing"].enum_items if e.identifier != old_ease)
    b.easing = new_ease
    seq = next((x for x in a.blocks if x.kind == "SEQUENCE"), None)
    if seq is not None:
        old_dir = seq.seq_direction
        new_dir = next(e.identifier for e in seq.bl_rna.properties["seq_direction"].enum_items if e.identifier != old_dir)
        seq.seq_direction = new_dir
    print("user changed step", i, b.kind, "easing", old_ease, "->", new_ease,
          "| sequence direction", (old_dir, new_dir) if seq is not None else None,
          "| changed() says:", product_video.changed(sc))
    assert bpy.ops.fresing.output_time_test("EXEC_DEFAULT", output="PRODUCT") == {"FINISHED"}
    a = product_video.find_animation(sc)
    b = a.blocks[i]
    seq = next((x for x in a.blocks if x.kind == "SEQUENCE"), None)
    print("after the Time test: easing", b.easing, "| sequence direction", seq.seq_direction if seq else None)
    assert b.easing == old_ease                          # fault = pass: the user's change is gone
