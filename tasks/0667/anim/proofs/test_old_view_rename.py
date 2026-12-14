"""0667 anim – 0480f's "renames follow" on a view made before 0.2.392: ``_renamer("xview")`` reads the old name from
``_old_name``, which only a name set since 0480f stamps. A project of 0.2.391 (``make_old_391.py``): add an Explode to
view step, an "Ends in" and the turntable's view on its old view, then rename the view once.
Run: FR_OLD391=<out folder>/old391.blend ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_old_view_rename.py
"""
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


def test_first_rename_of_an_old_view_loses_its_users():
    from fresing_render.blender import animation
    if not os.path.exists(OLD):
        pytest.skip("make_old_391.py first")
    bpy.ops.wm.open_mainfile(filepath=OLD)
    sc = bpy.context.scene
    v = sc.fresing.exploded_views["Old view"]
    print("\n_old_name stamped on the old view:", repr(v.get("_old_name")))
    a = sc.fresing.animations["Old film"]
    b = a.blocks.add()
    b.kind, b.xview, b.duration, b.start_rule = "XVIEW", v.name, 2.0, "AFTER"
    seq = next(x for x in a.blocks if x.kind == "SEQUENCE")
    seq.seq_view = v.name
    sc.fresing.turntable_xview = v.name
    v.name = "Spindle apart"
    print("after the rename: step", repr(b.xview), "| Ends in", repr(seq.seq_view), "| turntable",
          repr(sc.fresing.turntable_xview))
    res = animation.bake(sc, a)
    print("Build:", [w for w in res["warnings"] if "exploded view" in w])
    assert b.xview == "Old view"                      # fault = pass: the step lost its view
