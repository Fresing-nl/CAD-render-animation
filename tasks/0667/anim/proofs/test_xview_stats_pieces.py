"""0667 anim – ``animation.xview_step`` (0480j's turning keys) reuses the piece counter ``n`` for the key count of a
turning screw, so ``XVIEW_STATS["pieces"]`` (read by the PC-check line ``anim.xview``, the tests, the report) is wrong
for a realistic view with screws: the spindle unit's Explode to view step.
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_xview_stats_pieces.py
"""
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import, xviews  # noqa: E402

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


def test_pieces_count():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    unit = next(o for o in sc.objects if o.get("fr_name") == "SPINDLE.UNIT")
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Take apart", unit["fr_uid"], "REALISTIC"
    a = sc.fresing.animations.add()
    a.name = "Play"
    b = a.blocks.add()
    b.kind, b.xview, b.start, b.duration = "XVIEW", v.name, 0.0, 4.0
    res = animation.bake(sc, a)
    keyed = [o.get("fr_name") for o in sc.objects if o.get("fr_kind") in ("part", "assembly")
             and o.animation_data is not None and o.animation_data.action is not None]
    print("\nwarnings", res["warnings"], "| XVIEW_STATS pieces:", animation.XVIEW_STATS.get("pieces"),
          "| objects keyed:", len(keyed))
    assert animation.XVIEW_STATS.get("pieces") != len(keyed)          # fault = pass
