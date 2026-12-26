"""0667 anim – Duplicate (Exploded views window, ``fresing.xv_duplicate``) copies a view's name, target, kind, spread and
rows, but not 0480h's trail lines (on, dashed, width, colour) nor 0480j's Unscrew fasteners choice.
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_xv_duplicate.py
"""
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import ops_import, xviews  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SEQ = os.path.join(ROOT, "tests", "data", "test_sequence.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def test_duplicate_drops_trails_and_unscrew():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    v = xviews.active_view(sc)
    v.kind = "REALISTIC"
    v.trail, v.trail_dashed, v.trail_width, v.trail_colour = True, True, 2.5, (1.0, 0.0, 0.0)
    v.unscrew_mode = "OFF"
    assert bpy.ops.fresing.xv_duplicate() == {"FINISHED"}
    c = sc.fresing.exploded_views[-1]
    got = lambda x: (x.name, x.kind, x.trail, x.trail_dashed, round(x.trail_width, 2),  # noqa: E731
                     tuple(round(k, 2) for k in x.trail_colour), x.unscrew_mode)
    print("\noriginal:", got(v), "\ncopy:    ", got(c))
    assert (c.trail, c.unscrew_mode) != (v.trail, v.unscrew_mode)     # fault = pass
