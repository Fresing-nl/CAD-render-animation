"""Task 0419 (hunt 10 row 1): a project someone else has open (their fresh ``.inuse``) is never saved over – the app's
Save refuses, Blender's own save fails on purpose and leaves the file as it was, Save As works; a stale lock or this
user's crashed window keeps today's rules (Blender as a Python module)."""

from __future__ import annotations

import json
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import project_lock  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def project(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    project_lock.GUARD_IN_BACKGROUND[0] = True
    path = str(tmp_path / "Gedeeld é" / "kraan.blend")
    os.makedirs(os.path.dirname(path))
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    project_lock.GUARD_IN_BACKGROUND[0] = False
    project_lock._unguard()
    project_lock._STATE.update(path="", other=None)


def _colleague(path, age=0.0):
    now = time.time()
    with open(project_lock.lock_path(path), "w", encoding="utf-8") as fh:
        json.dump({"user": "anna.berg", "computer": "WS-07", "pid": 4242, "since": now - 600,
                   "heartbeat": now - age}, fh)


def _stamp(path):
    st = os.stat(path)
    return st.st_size, st.st_mtime_ns


def _change():
    bpy.data.objects.new("My change", None)


def test_the_apps_save_refuses_and_says_who(project):
    _colleague(project)
    before = _stamp(project)
    _change()
    n = project_lock.REFUSED[0]
    assert bpy.ops.fresing.save() == {"CANCELLED"}
    assert _stamp(project) == before, "the colleague's project was written over"
    assert project_lock.REFUSED[0] == n + 1
    msg = bpy.context.scene.fresing.last_message
    assert msg.startswith("In use by anna.berg on WS-07 since ") and "Save As…" in msg, msg


def test_blenders_own_save_fails_and_leaves_the_file(project):
    """What the quit question's Save and File > Save of Blender itself call."""
    _colleague(project)
    before = _stamp(project)
    _change()
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_mainfile()
    assert _stamp(project) == before
    assert not os.path.exists(project + "@"), "the folder that stopped the write is taken away again"
    assert bpy.data.objects.get("My change") is not None, "the change is still there to Save As"


def test_save_as_works(project):
    _colleague(project)
    _change()
    mine = os.path.join(os.path.dirname(project), "kraan (1).blend")
    bpy.ops.wm.save_as_mainfile(filepath=mine)
    assert os.path.isfile(mine)
    assert bpy.data.filepath == mine
    bpy.ops.fresing.save()                                  # now my own file: saved
    assert bpy.data.objects.get("My change") is not None


def test_save_as_onto_the_colleagues_file_is_refused_too(project, tmp_path):
    _colleague(project)
    before = _stamp(project)
    other = str(tmp_path / "other.blend")
    bpy.ops.wm.save_as_mainfile(filepath=other)
    _change()
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_as_mainfile(filepath=project)
    assert _stamp(project) == before


def test_a_stale_lock_keeps_todays_rules(project):
    _colleague(project, age=project_lock.STALE_SECONDS + 60)   # a crashed PC: 15 minutes without a heartbeat
    _change()
    assert bpy.ops.fresing.save() == {"FINISHED"}
    assert project_lock.blocker(project) is None


def test_no_lock_saves_as_before(project):
    _change()
    before = _stamp(project)
    assert bpy.ops.fresing.save() == {"FINISHED"}
    assert _stamp(project) != before


def test_a_leftover_file_of_blender_is_moved_aside_and_the_save_refused(project):
    """A file (not our folder) at <file>@ is Blender's own leftover. Until task 0983 it let the save through: now it
    is moved aside (never deleted) and the save is stopped like any other."""
    _colleague(project)
    with open(project + "@", "w") as fh:
        fh.write("x")
    os.utime(project + "@", (1.7e9, 1.7e9))
    assert project_lock._guard(project) is True
    assert os.path.isdir(project + "@")
    project_lock._unguard()
    assert not os.path.exists(project + "@")
    left = [n for n in os.listdir(os.path.dirname(project)) if "(unfinished save" in n]
    assert len(left) == 1
    with open(os.path.join(os.path.dirname(project), left[0])) as fh:
        assert fh.read() == "x"


def test_the_left_panel_line(project):
    assert project_lock.in_use_text() is None
    _colleague(project)
    project_lock._STATE["other"] = project_lock.other_user(project)
    text = project_lock.in_use_text()
    assert text and text.startswith("In use by anna.berg on WS-07") and "Save As…" in text, text


# ---- task 0494: plain messages --------------------------------------------------------------------------------

def test_app_save_as_over_the_colleagues_file_is_refused_before_blender_writes(project):
    """Row 3: Save As with the same name: the app's note only, no write, no folder made, no Blender error."""
    _colleague(project)
    before = _stamp(project)
    _change()
    s = bpy.ops.fresing.save_as
    op = bpy.types.FRESING_OT_save_as
    n = project_lock.REFUSED[0]
    # the operator's own execute, as the dialog's Save button runs it
    class Fake:
        name = os.path.splitext(os.path.basename(project))[0]
        folder = os.path.dirname(project)
        reported = []
        def report(self, kind, text):
            self.reported.append(text)
    res = op.execute(Fake(), bpy.context)
    assert res == {"CANCELLED"}
    assert project_lock.REFUSED[0] == n + 1
    assert _stamp(project) == before
    assert not os.path.exists(project + "@")
    assert bpy.context.scene.fresing.last_message.startswith("In use by anna.berg")


def test_a_good_save_clears_the_not_saved_line(project):
    """Row 4: the colleague quits, Ctrl+S saves: the red line is gone."""
    _colleague(project)
    _change()
    assert bpy.ops.fresing.save() == {"CANCELLED"}
    assert "not saved" in bpy.context.scene.fresing.last_message
    os.remove(project_lock.lock_path(project))
    project_lock._STATE["other"] = None
    assert bpy.ops.fresing.save() == {"FINISHED"}
    msg = bpy.context.scene.fresing.last_message
    assert "In use by" not in msg and "not saved" not in msg, msg


def test_a_other_message_is_not_cleared_by_a_save(project):
    bpy.context.scene.fresing.last_message = "Imported something"
    _change()
    assert bpy.ops.fresing.save() == {"FINISHED"}
    assert bpy.context.scene.fresing.last_message == "Imported something"


def test_two_pcs_the_lock_never_lets_a_file_be_overwritten(project):
    """Save over, Save As same name, the colleague quits, then Ctrl+S."""
    _colleague(project)
    before = _stamp(project)
    _change()
    assert bpy.ops.fresing.save() == {"CANCELLED"}
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_mainfile()
    assert _stamp(project) == before
    os.remove(project_lock.lock_path(project))
    assert bpy.ops.fresing.save() == {"FINISHED"}
    assert _stamp(project) != before
