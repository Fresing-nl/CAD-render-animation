"""Task 0604f (Lifting W3 P5; study 0504): slings round a part made visible – the shipped test model, the example the
tour stop and the PC check share, and the scene's Detail switch reaching the drawn slings.

Blender as a Python module on ``test_wrap.step`` (``tools/make_test_wrap.py``: an invented pipe Ø610 × 6 m on two
saddles, a box beam) and the built-in AT-40."""

from __future__ import annotations

import math
import os

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = os.path.join(ROOT, "tests", "data", "test_wrap.step")


def test_the_shipped_model_is_the_test_model():
    with open(STEP, "rb") as a, open(os.path.join(ROOT, "fresing_render", "data", "test_wrap.step"), "rb") as b:
        assert a.read() == b.read(), "copy tests/data/test_wrap.step to fresing_render/data/"


@pytest.fixture(scope="module", autouse=True)
def registered():
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture(scope="module")
def hung(tmp_path_factory):
    """The tour's example: the pipe on '2 slings round a part' (5 m slings), its spots clicked, Put on, hung."""
    from fresing_render.blender import import_settings as IS
    from fresing_render.blender import lifting, workspaces
    from fresing_render.blender.tour_sets import lifting_wrap as TW
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("wrapvis"))
    IS.PENDING.clear()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    lifting.forget()
    c = lifting.place(bpy.context, os.path.join(ROOT, "fresing_render", "data", "lifting", TW.WRAP_CRANE),
                      (*TW.WRAP_CRANE_AT, 0.0), math.pi)
    lifting.apply_pose(sc, c, "Set up")
    lifting._update()
    ld, put = TW.set_up_example(sc, c)
    return sc, ld, put


def test_the_example_hangs_the_pipe_on_two_chokes(hung):
    """What the stop and the PC line show: two chokes of about 120°, each 2 t round sling rated 0.8 × 2 t, nothing
    amber or red at Put on, the pipe level on the hook, Rigging's two rows."""
    from fresing_render.blender.tour_sets import lifting_wrap as TW
    sc, ld, put = hung
    assert not put.blocked and put.words == []
    # the set: two legs up to 45°, EN 1492's 1.4 × one choked sling's 0.8 × 2 t = 2.24 t – the number the window and the
    # sheet's list say too (task 0833a; before: one sling's 1.60 t, which the rows below still say)
    assert put.rating.rating == pytest.approx(1.4 * 0.8 * 2000.0, rel=1e-3)
    s = TW.summary(sc)
    assert s["state"] == "HUNG" and len(s["drawn"]) == 2
    assert [w["hitch"] for w in s["wraps"]] == ["choke", "choke"]
    assert all(115.0 <= float(w["angle"]) <= 125.0 for w in s["wraps"])
    assert abs(s["tilt"]) < 0.5 and s["c4"][0]["status"] == "ok"
    assert s["rows"] == [f"Sling {n} round PIPE – choke {float(w['angle']):.0f}°, 1.60 t"
                         for n, w in zip("AB", s["wraps"])]
    assert TW._check_lifting_wrap(sc).startswith("Sling A round PIPE – choke")   # the stop's check passes


def test_the_detail_switch_reaches_the_drawn_slings(hung):
    """0604a's open point: a change of the scene's Detail setting goes to the slings drawn round a part too (both detail
    levels are in one mesh, switched by the props-for-scale modifier)."""
    from fresing_render.blender import lifting_wrap as LW
    from fresing_render.blender import props_scale as PS
    sc, ld, _put = hung
    drawn = LW.drawn(ld)
    assert drawn and PS.WRAP_KEY == LW.KEY

    def mode(ob):
        mod = ob.modifiers[PS.MODIFIER]
        ng = mod.node_group
        item = next(i for i in ng.interface.items_tree if getattr(i, "in_out", "") == "INPUT" and i.name == "Mode")
        return getattr(mod.properties.inputs, item.identifier).value

    was = sc.fresing.props_detail
    try:
        for want in ("LIGHT", "DETAILED", "AUTO"):
            sc.fresing.props_detail = want
            assert [mode(o) for o in drawn] == [PS.MODES[want]] * len(drawn), want
    finally:
        sc.fresing.props_detail = was
