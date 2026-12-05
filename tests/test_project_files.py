"""Task 0522 (user tests F1, F4, F5): a model named after its file with its "from … · updated" line and Rename…;
Open read-only of a project a colleague has open; Save As of a project from a newer app refused with Update now
(Blender as a Python module; the plain rules in ``core/project_name.py`` / ``core/compat.py``)."""

from __future__ import annotations

import json
import os
import time

import pytest

from fresing_render.core import project_name as core

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import build, project_lock, project_name  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------
# the rules (no Blender)
# ---------------------------------------------------------------------------

def test_a_model_is_named_after_its_file():
    assert core.from_file("/m/crane_revB.step") == "crane_revB"
    assert core.from_file(r"C:\Modellen é\Kraan rev C.stp") == "Kraan rev C"
    assert core.from_file("") == "" and core.from_file("/m/con.step") == "con_"


def test_two_models_of_one_file_are_told_apart():
    assert core.labels(["crane_revB", "Gearbox", "crane_revB", "CRANE_REVB"]) == [
        "crane_revB", "Gearbox", "crane_revB (2)", "CRANE_REVB (3)"]


def test_the_source_line_says_the_file_and_the_last_update():
    now = time.mktime((2026, 12, 4, 12, 0, 0, 0, 0, -1))
    dec3 = time.mktime((2026, 12, 3, 9, 0, 0, 0, 0, -1))
    old = time.mktime((2025, 6, 1, 9, 0, 0, 0, 0, -1))
    assert core.source_line("/m/crane_revB.step", dec3, now, now) == "from crane_revB.step · updated 4 Dec"
    assert core.source_line("/m/crane_revA.step", dec3, None, now) == "from crane_revA.step · imported 3 Dec"
    assert core.source_line("/m/a.step", old, None, now) == "from a.step · imported 1 Jun 2025"
    assert core.source_line("", dec3, now, now) == ""
    assert core.source_line("/m/a.step", 1e18, None, now) == "from a.step"     # an older project's "no time"


def test_rename_refuses_an_empty_name():
    assert core.rename_problem("  ") and core.rename_problem("a\nb") and core.rename_problem("x" * 200)
    assert core.rename_problem("Crane rev B") == ""


# ---------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def fresh(tmp_path):
    from fresing_render.blender import compat, panel_cache
    bpy.ops.wm.read_homefile(use_empty=True)
    compat.check_open()
    panel_cache.drop()
    project_lock.GUARD_IN_BACKGROUND[0] = True
    yield tmp_path
    project_lock.GUARD_IN_BACKGROUND[0] = False
    project_lock._unguard()
    project_lock._STATE.update(path="", other=None, read_only=None)
    bpy.ops.wm.read_homefile(use_empty=True)
    compat.check_open()


def _root(name, source, when, cad_name=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob[build.PROP_ROOT] = True
    ob[build.PROP_SOURCE] = source
    ob[build.PROP_IMPORTED] = when
    ob[build.PROP_NAME] = cad_name or name
    from fresing_render.blender import panel_cache
    panel_cache.drop()
    return ob


def test_a_new_import_is_named_after_its_file_and_a_second_one_told_apart(fresh):
    src = str(fresh / "crane_revB.step")
    a = _root("TEST.CRANE", src, time.time() - 60)
    b = _root("TEST.CRANE.001", src, time.time())
    assert project_name.name_new(a) == "crane_revB" and project_name.name_new(b) == "crane_revB"
    assert a.name == "TEST.CRANE" and a[build.PROP_NAME] == "TEST.CRANE"      # the STEP root stays the object's
    assert project_name.label(a) == "crane_revB" and project_name.label(b) == "crane_revB (2)"
    assert project_name.model_name() == "crane_revB" and project_name.proposal() == "crane_revB"
    assert project_name.source_line(a).startswith("from crane_revB.step · imported ")


def test_an_older_project_keeps_its_name(fresh):
    a = _root("TEST.CRANE", str(fresh / "test_crane_a.step"), time.time())
    assert project_name.label(a) == "TEST.CRANE" and project_name.MODEL_NAME not in a


def test_rename_gives_the_model_its_own_name(fresh):
    a = _root("TEST.CRANE", str(fresh / "crane_revB.step"), time.time())
    project_name.name_new(a)
    with pytest.raises(RuntimeError, match="Type a name"):
        bpy.ops.fresing.model_rename("EXEC_DEFAULT", root=a.name, name="  ")
    assert bpy.ops.fresing.model_rename("EXEC_DEFAULT", root=a.name, name=" Crane rev B ") == {"FINISHED"}
    assert project_name.label(a) == "Crane rev B" and a.name == "TEST.CRANE"
    assert project_name.proposal() == "Crane rev B"


def test_a_model_update_keeps_the_name_and_notes_the_date(fresh):
    """``reimport.update_model`` hands its new root to ``after_update`` (the whole update: the real-app / tour tests)."""
    old = _root("TEST.CRANE", str(fresh / "crane_revA.step"), time.time() - 3600)
    project_name.name_new(old)
    new = _root("TEST.CRANE.001", str(fresh / "crane_revB.step"), time.time())
    project_name.after_update(old[project_name.MODEL_NAME], new)
    assert new[project_name.MODEL_NAME] == "crane_revA"
    line = project_name.source_line(new)
    assert line.startswith("from crane_revB.step · updated ") and time.strftime("%b") in line


def test_a_real_import_is_named_after_the_file(fresh):
    """The import's own finish step (as Import STEP… runs it), on the test crane."""
    import shutil

    from fresing_render.blender import ops_import
    from fresing_render.importer import step_reader
    src = str(fresh / "crane_revB.step")
    shutil.copy(os.path.join(HERE, "data", "test_crane_a.step"), src)
    cache = str(fresh / "cache")
    step_reader.read_step(src, cache, "draft", workers=0)
    root = ops_import.finish_import(bpy.context, cache)
    project_name.name_new(root)
    assert root[build.PROP_NAME] == "TEST.CRANE" and project_name.label(root) == "crane_revB"


def _colleague(path):
    now = time.time()
    with open(project_lock.lock_path(path), "w", encoding="utf-8") as fh:
        json.dump({"user": "jan", "computer": "PC-7", "pid": 4242, "since": now - 600, "heartbeat": now}, fh)


def test_open_read_only_keeps_a_colleagues_project_safe(fresh):
    from fresing_render.blender import backups, compat
    path = str(fresh / "Gedeeld é" / "kraan.blend")
    os.makedirs(os.path.dirname(path))
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert bpy.ops.fresing.open_read_only() == {"CANCELLED"}                  # nobody else: nothing changes
    _colleague(path)
    before = open(path, "rb").read()
    assert bpy.ops.fresing.open_read_only() == {"FINISHED"}
    title = project_lock.read_only_title()
    assert title.startswith("Read-only – open by jan on PC-7 since "), title
    assert compat.blocked().startswith(title) and "Save As…" in compat.blocked()
    assert bpy.context.scene.fresing.last_message.startswith("Read-only – open by jan on PC-7")
    bpy.data.objects.new("My change", None)
    assert bpy.ops.fresing.save("EXEC_DEFAULT") == {"CANCELLED"}
    assert backups.wait_reason(bpy.context.scene)
    os.remove(project_lock.lock_path(path))                                   # jan closes it: still read-only
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_mainfile()                                            # Blender's own save is refused too
    assert open(path, "rb").read() == before
    mine = str(fresh / "Gedeeld é" / "kraan (1).blend")                        # Save As: my own copy, read-only ends
    assert bpy.ops.fresing.save_as("EXEC_DEFAULT", name="kraan (1)", folder=os.path.dirname(path)) == {"FINISHED"}
    assert bpy.data.filepath == mine and project_lock.read_only() is None and compat.blocked() == ""
    assert open(path, "rb").read() == before


def test_another_project_ends_read_only(fresh):
    path = str(fresh / "kraan.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    _colleague(path)
    project_lock.open_read_only()
    assert project_lock.read_only() is not None
    bpy.ops.wm.read_homefile(use_empty=True)
    assert project_lock.read_only() is None


def test_save_as_of_a_newer_project_is_refused_with_update_now(fresh):
    from fresing_render.blender import compat
    from fresing_render.core import compat as cc
    p = str(fresh / "From Eva.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    sc = bpy.context.scene
    sc[cc.STAMP] = cc.FORMAT + 1
    sc[cc.STAMP_APP] = "0.2.410"
    compat.check_open(p)
    assert compat.newer() is not None
    n = project_name.REFUSED_AS[0]
    assert bpy.ops.fresing.save_as("EXEC_DEFAULT", name="mine", folder=str(fresh)) == {"CANCELLED"}
    assert bpy.ops.fresing.save_as_browse("EXEC_DEFAULT") == {"CANCELLED"}
    assert project_name.REFUSED_AS[0] == n + 2
    assert not os.path.exists(str(fresh / "mine.blend"))
    msg = sc.fresing.last_message
    assert msg.startswith("Made by version 0.2.410 – Update now."), msg
