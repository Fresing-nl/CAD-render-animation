"""0667 anim – the Client view and a saved scene with an exploded view (0480f × 0480g).

"Use scene" is allowed in the Client view; ``states.show_shot_view`` → ``xviews.show_view`` makes the scene's view the
active one (``exploded_views_index``) – the update of that index is 0480g's ``refuse``, which puts the index back to the
one noted when the lock came on, and ``show`` then shows the ACTIVE view: the other view stands, at the scene's %.
Two views of the crane (A = Levels, B = Radial), a scene saved with B at 60 %, A active, Client view, Use the scene.
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_client_use_scene_view.py
"""
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import states, workspaces, xviews  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    workspaces.switch(bpy.context.scene, "All functions")
    fresing_render.unregister()


def places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def worst(a, b):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a)


def test_use_scene_in_the_client_view(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    workspaces.switch(sc, "All functions")
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}               # A: Levels
    assert bpy.ops.fresing.xv_new() == {"FINISHED"}
    vb = xviews.active_view(sc)
    vb.kind = "RADIAL"
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}               # B: Radial, shown
    xviews.show_view(sc, vb, 0.6)
    b60 = places(sc)
    states.save_shot(sc, "B at 60")
    va = sc.fresing.exploded_views[0]
    xviews.show_view(sc, va, 0.6)
    a60 = places(sc)
    xviews.reset(sc)
    print("\nA at 60 % vs B at 60 %: differ by", round(worst(a60, b60), 3), "m; active view:",
          xviews.active_view(sc).name)
    # full access: Use the scene shows B
    states.apply_shot(sc, "B at 60")
    print("full access, Use 'B at 60': active", xviews.active_view(sc).name, "| off B@60", round(worst(places(sc), b60), 4),
          "| off A@60", round(worst(places(sc), a60), 4))
    xviews.show_view(sc, va, 0.0)
    xviews.reset(sc)
    workspaces.switch(sc, "Client view")
    try:
        assert xviews.locked(sc)
        print("Use scene allowed in the Client view:", __import__("fresing_render.blender.lock",
                                                                  fromlist=["x"]).allowed("fresing.shot_apply"))
        w = states.apply_shot(sc, "B at 60")
        p = places(sc)
        print("Client view, Use 'B at 60': warnings", w, "| active", xviews.active_view(sc).name,
              "| off B@60", round(worst(p, b60), 4), "| off A@60", round(worst(p, a60), 4))
        assert worst(p, b60) > 1e-3                                    # fault = pass: not the scene's view
    finally:
        workspaces.switch(sc, "All functions")
