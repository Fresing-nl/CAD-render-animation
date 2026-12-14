"""Task 0683 (crash hunt 0670 rows C2, C4, C6, E3): Quick look, crane Save and crane Check push their own undo step,
the crane Check runs step by step (``setup_crane.check_steps``: the button's job with progress and Cancel), a Check
closed early leaves the crane as it was, and the set-up's name cache is dropped at an undo / redo. Blender as a Python
module; the crashes themselves are proved in the real app (``tools/ui_test_undo_0683.py``)."""

from __future__ import annotations

import os

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402

import crane_setup_drive as D  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFT = os.path.join(ROOT, "fresing_render", "data", "lifting")
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _rigged(cls="KB-20"):
    from fresing_render.blender import lifting, setup_crane as SC, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    sc.fresing.out_folder = "/tmp/fr_crane_check_job_test"
    lifting.forget()
    SC.forget()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(LIFT, cls, cls + ".step"), quality="normal") == {"FINISHED"}
    D.rig(sc, cls, check=False)
    return sc


@pytest.mark.parametrize("cls_name", ["FRESING_OT_make_quick_look", "FRESING_OT_crane_save", "FRESING_OT_crane_check"])
def test_the_buttons_push_their_own_undo_step(cls_name):
    """0670 C2 / C4 / C6: each changes the project (a Build's actions and keys, keys taken off, a check animation baked
    and taken away) – without an undo step of its own, Ctrl+Z / Ctrl+Shift+Z landed on freed data and crashed."""
    cls = getattr(bpy.types, cls_name)
    assert "UNDO" in cls.bl_options and "REGISTER" in cls.bl_options


def test_the_name_cache_is_dropped_at_undo_and_redo():
    from fresing_render.blender import setup_crane as SC
    for hl in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        assert SC.forget in hl
    SC._LOOKUP.update(key=("x", 1), map={"x": []})
    SC.forget(bpy.context.scene, None)            # (a handler's arguments)
    assert not SC._LOOKUP


def test_check_steps_progress_and_cancel_leaves_the_crane_as_it_was():
    """The Check as a job (0670 E3): the share done only grows from 0 to 1, the same problems as all at once; closed
    in the middle of the clash check (Cancel), no check animation, start pose or keys stay and the list is as before."""
    from fresing_render.blender import setup_crane as SC
    sc = _rigged()
    s = sc.fresing
    cs = SC.settings(sc)
    anims, poses = len(s.animations), [p.name for p in s.poses]
    out: list = []
    seen = list(SC.check_steps(sc, clash=False, out=out))
    assert seen[0] == 0.0 and seen[-1] == 1.0 and seen == sorted(seen), seen
    assert cs.checked and [p.text for p in out] == [p.text for p in cs.problems]
    assert [p.text for p in out] == [p.text for p in SC.run_check(sc, clash=False)]
    before = [(p.text, p.step, p.severity) for p in cs.problems]
    cs.checked = False
    g = SC.check_steps(sc, clash=True)
    shares = []
    for p in g:
        shares.append(p)
        if p > 0.3:                                # inside the clash check, after the bake
            break
    assert s.animations.find("FR crane check") >= 0 and s.anim_baked == "FR crane check", (shares, s.anim_baked)
    g.close()                                      # what Cancel does
    assert s.animations.find("FR crane check") < 0 and len(s.animations) == anims
    assert [p.name for p in s.poses] == poses
    assert not s.anim_baked
    assert [(p.text, p.step, p.severity) for p in cs.problems] == before and not cs.checked
    assert not SC.check_running(sc)


def test_the_check_step_shows_progress_and_cancel_while_it_runs():
    """The Check step's row while the job runs: 'Checking … N%' and Cancel instead of the Check button; the set-up's
    other buttons wait (their poll is false) until it is done or cancelled."""
    from fresing_render.blender import setup_crane as SC
    sc = _rigged()
    job = SC.check_job(sc)
    job.update(running=True, progress=0.42)
    try:
        assert not bpy.ops.fresing.crane_check.poll() and not bpy.ops.fresing.crane_save.poll()
        assert bpy.ops.fresing.crane_check_cancel("EXEC_DEFAULT") == {"FINISHED"} and job["cancel"]
    finally:
        job.clear()
    assert bpy.ops.fresing.crane_save.poll()
