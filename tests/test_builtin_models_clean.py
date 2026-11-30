"""Task 0425 (bug hunt 10 row 6): the app's own models are drawn clean – "Check overlaps in the model itself"
(6 Animation > Clash check) finds nothing in a built-in crane or in the test loads.

Every crane class and the test loads by their shapes (``tools/model_overlaps.py``, OpenCascade: seconds), and the app's
own check on the AT-40 (the lifting set's crane) and on the test loads, as a user ticks it. Before: AT-40 17 rows
(chassis × cab 380 mm, hook block × hook 63 mm, six 1 mm lugs …), the crawlers 200–460 (lacing in the chords), the test
loads 12 (container shell × corner castings 25 mm, IBC cage × eyes 5 mm).
"""

from __future__ import annotations

import os
import sys
import tempfile

import pytest

pytest.importorskip("OCP")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "tools"), HERE]

import model_overlaps as MO  # noqa: E402
from fresing_render.lifting_model import classes as C  # noqa: E402


@pytest.mark.parametrize("name", list(C.CLASSES))
def test_a_built_in_crane_has_no_parts_drawn_into_each_other(name):
    assert MO.crane(name) == []


def test_the_test_loads_have_no_parts_drawn_into_each_other():
    assert MO.loads() == []


def test_the_shape_check_finds_an_overlap():
    """The check itself: two boxes 3 mm into each other are found, touching ones and a cylinder's rod are not."""
    from fresing_render.demo_model import geom as g
    root = g.Asm("T")
    for name, x in (("A", 0.0), ("B", 97.0), ("C", 197.0), ("LUFF CYLINDER ROD", 50.0)):
        g.Asm.add(root, g.Part(name, g.box(x, 0.0, 0.0, 100.0, 100.0, 100.0), (1, 1, 1)))
    rows = MO.overlaps(root, skip_pair=MO.moving_pair)
    assert [(a, b) for _d, a, b in rows] == [("A", "B")] and abs(rows[0][0] - 3.0) < 0.2, rows


# --- the app's own check -------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    """Registered for these tests only, as every other test module does (the next module registers it again)."""
    bpy = pytest.importorskip("bpy")
    import fresing_render
    import lifting_rig as LR
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield bpy, LR
    fresing_render.unregister()


def test_the_app_finds_nothing_in_the_model_itself_in_the_at40(app):
    _bpy, LR = app
    from fresing_render.blender import animation, clash, logic
    r = LR.Rigged("AT-40", out=tempfile.mkdtemp(prefix="fr_0425_"))
    logic.exclude(r.m.by_name.get("HOIST ROPE", []))
    a = r.projects.make_animation(r.scene, r.m, LR.pose_tour(r, seconds=0.6))
    animation.bake(r.scene, a)
    r.scene.fresing.clash.model_overlaps = True
    run = clash.check(r.scene, store=False)
    assert [clash.core.row_text(x) for x in run.model_rows] == []
    assert [clash.core.row_text(x) for x in run.rows] == []


def test_the_app_finds_nothing_in_the_model_itself_in_the_test_loads(app):
    _bpy, _LR = app
    import fresing_render
    import make_site_pictures as kit
    from fresing_render.blender import clash
    sc = kit.fresh_import(fresing_render, os.path.join(HERE, "data", "test_loads.step"), "draft", "Z",
                          tempfile.mkdtemp(prefix="fr_0425_"))
    sc.fresing.anim_baked = "Test"                       # nothing moves: the model's own overlaps only
    sc.frame_set(1)
    sc.fresing.clash.model_overlaps = True
    run = clash.check(sc, store=False)
    assert [clash.core.row_text(x) for x in run.model_rows] == []
