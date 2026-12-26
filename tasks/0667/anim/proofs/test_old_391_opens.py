"""0667 anim – the project made by 0.2.391 (``make_old_391.py``: before 0480f … 0480j) opens in today's app: no traceback,
the old Build stands or is rebuilt, the old exploded view plays in an Explode to view step, in a ready-made Explode ·
hold · back, as a realistic take-apart, and a saved scene / the turntable take it.
Run: FR_OLD391=<out folder>/old391.blend ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_old_391_opens.py
"""
import json
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

OLD = os.environ.get("FR_OLD391", "/tmp/claude-0/s/548031020988/scratchpad/anim_oldout/old391.blend")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_old_project(tmp_path):
    from fresing_render.blender import animation, xviews
    from fresing_render.core import anim_presets as P
    if not os.path.exists(OLD):
        pytest.skip("make_old_391.py first")
    bpy.ops.wm.open_mainfile(filepath=OLD)
    sc = bpy.context.scene
    old = json.load(open(os.path.join(os.path.dirname(OLD), "old391_places.json")))
    bpy.context.view_layer.update()
    now = {o.get("fr_uid"): tuple(o.matrix_world.translation) for o in sc.objects
           if o.get("fr_kind") in ("part", "assembly")}
    off = max(max(abs(a - b) for a, b in zip(old[k], now[k])) for k in old if k in now)
    print("\nopened; view shown at open:", xviews.shown_now(sc), "| largest move vs the old save's exploded places:",
          round(off, 4), "m | baked:", sc.fresing.anim_baked, "| message:", sc.fresing.last_message)
    v = sc.fresing.exploded_views["Old view"]
    print("old view:", v.kind, v.spread, "unscrew", v.unscrew_mode, "trail", v.trail, "rows", len(v.parts))
    a = sc.fresing.animations["Old film"]
    res = animation.bake(sc, a)
    print("Build of the old film:", res["warnings"])
    b = a.blocks.add()
    b.kind, b.xview, b.duration = "XVIEW", v.name, 2.0
    b.start_rule = "AFTER"
    res = animation.bake(sc, a)
    print("with an Explode to view step:", res["warnings"], "frames", sc.frame_start, sc.frame_end)
    with bpy.context.temp_override(scene=sc):
        r = bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=P.EXPLODE, view=v.name)
    res = animation.bake(sc, a)
    print("ready-made explode on the old view:", r, res["warnings"], "steps", len(a.blocks))
    v.kind = "REALISTIC"
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    print("realistic:", xviews.freeways_summary(sc, v) if hasattr(xviews, "freeways_summary") else
          __import__("fresing_render.blender.freeways", fromlist=["x"]).summary(sc, v))
    res = animation.bake(sc, a)
    print("Build after realistic:", res["warnings"])
    sc.fresing.turntable_xview, sc.fresing.turntable_xview_shown = v.name, 50.0
    path = str(tmp_path / "again.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    print("saved again + reopened: views", [x.name for x in bpy.context.scene.fresing.exploded_views])
