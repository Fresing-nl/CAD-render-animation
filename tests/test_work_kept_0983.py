"""Task 0983 (the second AI's review 0977b, and 0978d): work that could be lost around backups, Restore, the save lock and
Recover Last Session. bpy as a module; a colleague, a crash and Blender's temp folder are files in tmp folders.

1 Restore on a read-only project · 2 a leftover ``A.blend@`` let a locked save through · 3 Recover wrote another project's
work into the last project · 4 a backup that does not open replaced the project · 5 the backup just made was cleaned up, a
name that was taken came back · 9 one question turned down hid another project's. (6 – 8: test_work_kept_models_0983.py;
random orders of all of it: test_work_kept_orders_0983.py.)
"""

from __future__ import annotations

import json
import os
import shutil
import time
from datetime import date, datetime, timedelta

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import backups, compat, project_lock  # noqa: E402
from fresing_render.core import backups as core  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def place(tmp_path, monkeypatch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    docs, temp = tmp_path / "Documents", tmp_path / "temp"
    docs.mkdir()
    temp.mkdir()
    monkeypatch.setattr(backups, "documents", lambda: str(docs))
    monkeypatch.setattr(backups, "state_path", lambda: str(tmp_path / "config" / core.STATE_FILE))
    monkeypatch.setattr(backups, "temp_base", lambda: str(temp))
    monkeypatch.setattr(project_lock, "GUARD_IN_BACKGROUND", [True])
    monkeypatch.setitem(backups._S, "prev", {"project": "", "ended": True, "pid": 0})
    backups._S["offered"] = set()
    backups.restart_clock()
    yield tmp_path
    project_lock._unguard()
    project_lock._STATE.update(path="", other=None, read_only=None)


def save(path, mark: str) -> str:
    """The open project saved under ``path`` with a mark that says whose work it is."""
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    bpy.context.scene["mark"] = mark
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return str(path)


def mark_in(path: str) -> str:
    """The mark a file on disk holds ("" = it does not open)."""
    import tempfile
    copy = os.path.join(tempfile.mkdtemp(), "read.blend")
    shutil.copyfile(path, copy)
    try:
        with bpy.data.libraries.load(copy) as (src, dst):
            dst.scenes = list(src.scenes)
    except OSError:
        return ""
    out = dst.scenes[0].get("mark", "")
    for sc in dst.scenes:
        bpy.data.scenes.remove(sc)
    return out


def other_file(path, mark: str) -> str:
    """A whole project of somebody else at ``path``, made without touching the one that is open."""
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    was = bpy.context.scene.get("mark", "")
    bpy.context.scene["mark"] = mark
    backups._S["saving"] = True
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True)
    finally:
        backups._S["saving"] = False
    bpy.context.scene["mark"] = was
    return str(path)


def colleague(path: str, age: float = 0.0) -> None:
    now = time.time()
    with open(project_lock.lock_path(path), "w", encoding="utf-8") as fh:
        json.dump({"user": "anna.berg", "computer": "WS-07", "pid": 4242, "since": now - 600, "heartbeat": now - age}, fh)


def age(path: str, seconds: float) -> None:
    t = time.time() - seconds
    os.utime(path, (t, t))


def backup_marks(project: str) -> list:
    return [mark_in(b.path) for b in core.all_backups(project, backups.documents())]


# ---------------------------------------------------------------------------
# 1: Restore wherever Save is off
# ---------------------------------------------------------------------------

def test_restore_never_writes_over_a_project_opened_read_only(place):
    a = save(place / "job" / "A.blend", "old")
    old = backups.make(force=True)
    save(a, "mine")
    colleague(a)
    assert project_lock.open_read_only(a)
    newer = other_file(place / "elsewhere" / "A.blend", "the colleague's last save")
    os.replace(newer, a)
    os.remove(project_lock.lock_path(a))                      # they closed it: nobody has it open any more
    assert compat.blocked()
    with pytest.raises(RuntimeError, match="Saving is off"):
        bpy.ops.fresing.backup_restore(path=old)
    assert mark_in(a) == "the colleague's last save"


def test_restore_never_writes_over_a_project_from_a_newer_app(place):
    a = save(place / "job" / "A.blend", "newer")
    old = other_file(core.free_name(core.folder_next_to(a), "A", datetime.now() - timedelta(hours=1)), "old")
    compat.STATE["newer"] = {"format": 999, "saved_by": "9.9.9", "path": a, "note": "Made with a newer Fresing Render"}
    try:
        with pytest.raises(RuntimeError, match="newer Fresing Render"):
            bpy.ops.fresing.backup_restore(path=old)
    finally:
        compat.STATE["newer"] = None
    assert mark_in(a) == "newer"


def test_restore_keeps_what_somebody_saved_meanwhile(place):
    """Nobody's lock is there, yet the file on disk is not the one this window opened (a colleague without the app, a
    synced folder): Restore keeps that file as a backup too."""
    a = save(place / "job" / "A.blend", "old")
    old = backups.make(force=True)
    save(a, "mine")
    os.replace(other_file(place / "elsewhere" / "A.blend", "somebody's save"), a)
    assert bpy.ops.fresing.backup_restore(path=old) == {"FINISHED"}
    assert mark_in(a) == "old"
    assert {"somebody's save", "mine"} <= set(backup_marks(a))


# ---------------------------------------------------------------------------
# 2: the save lock and Blender's leftover
# ---------------------------------------------------------------------------

def test_a_leftover_does_not_let_a_locked_save_through(place):
    a = save(place / "job é" / "A.blend", "theirs")
    colleague(a)
    left = a + "@"
    with open(left, "wb") as fh:
        fh.write(b"a save that stopped half way")
    age(left, 3600)
    bpy.context.scene["mark"] = "mine"
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_as_mainfile(filepath=a)
    assert mark_in(a) == "theirs"
    assert not os.path.exists(left)
    aside = [f for f in os.listdir(os.path.dirname(a)) if "unfinished save" in f]
    assert len(aside) == 1, "the leftover is gone without a word"
    with open(os.path.join(os.path.dirname(a), aside[0]), "rb") as fh:
        assert fh.read() == b"a save that stopped half way"
    assert aside[0] in project_lock._STATE["said"]
    os.remove(project_lock.lock_path(a))                      # they are gone: saving works again
    save(a, "mine")
    assert mark_in(a) == "mine"


def test_a_leftover_folder_of_a_stopped_app_does_not_stop_every_save(place):
    """The app stopped in the moment it refused a save: its empty ``A.blend@`` stayed and no save worked any more."""
    a = save(place / "job" / "A.blend", "one")
    os.mkdir(a + "@")
    age(a + "@", 3600)
    save(a, "two")
    assert mark_in(a) == "two"


def test_a_locked_save_is_refused_where_no_folder_can_be_made(place, monkeypatch):
    a = save(place / "job" / "A.blend", "theirs")
    colleague(a)

    def no(*_a, **_k):
        raise PermissionError("no folders here")
    monkeypatch.setattr(project_lock.os, "mkdir", no)
    bpy.context.scene["mark"] = "mine"
    try:
        bpy.ops.wm.save_as_mainfile(filepath=a)
    except RuntimeError:
        pass
    monkeypatch.undo()
    marks = [mark_in(os.path.join(r, f)) for r, _d, fs in os.walk(os.path.dirname(a)) for f in fs if f.endswith(".blend")]
    assert "theirs" in marks, "the colleague's work is nowhere any more"


# ---------------------------------------------------------------------------
# 3: Recover
# ---------------------------------------------------------------------------

def crashed(place, project: str, pid: int = 987654, **more) -> None:
    backups._S["prev"] = {"project": project, "ended": False, "pid": pid, **more}


def test_recover_never_writes_another_projects_work_into_the_last_project(place):
    a = save(place / "job" / "A.blend", "A")
    age(a, 600)
    other_file(place / "temp" / "B_987654_autosave.blend", "B")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    crashed(place, a, since=time.time() - 900)
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert mark_in(a) == "A"
    assert os.path.dirname(bpy.data.filepath) == core.recovered_folder(backups.documents())
    assert bpy.context.scene["mark"] == "B" and backups.stand_in()
    assert "Save asks where" in bpy.context.scene.fresing.last_message


@pytest.mark.parametrize("session", [{}, {"since": 60}])
def test_a_project_of_the_same_name_elsewhere_is_not_certain(place, session):
    """``A_<pid>_autosave.blend`` from before A was opened: another A.blend, in another folder, was open then."""
    session = {k: time.time() + v for k, v in session.items()}       # (now, not when the tests were collected)
    a = save(place / "job" / "A.blend", "A")
    age(a, 600)
    other_file(place / "temp" / "A_987654_autosave.blend", "the other A")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    crashed(place, a, **session)
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert mark_in(a) == "A" and backups.stand_in()


def test_recover_puts_the_projects_own_work_back(place):
    a = save(place / "job" / "A.blend", "A")
    age(a, 600)
    other_file(place / "temp" / "A_987654_autosave.blend", "A, newer")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    crashed(place, a, since=time.time() - 900)
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert bpy.data.filepath == a and mark_in(a) == "A, newer"
    assert "A" in backup_marks(a)
    assert "Save asks where" not in bpy.context.scene.fresing.last_message


def test_the_question_at_the_start_says_a_new_file_for_uncertain_work(place, monkeypatch):
    a = save(place / "job" / "A.blend", "A")
    age(a, 600)
    auto = other_file(place / "temp" / "B_987654_autosave.blend", "B")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    crashed(place, a, since=time.time() - 900)
    shown = []
    monkeypatch.setattr(backups, "_show", lambda **kw: shown.append(kw))
    from fresing_render.blender import welcome
    monkeypatch.setattr(welcome, "_window_override", lambda: {})
    assert backups.ask()
    assert shown[0]["autosave"] == auto and not shown[0].get("autosave_project")
    assert bpy.ops.fresing.backup_offer(choice="AUTOSAVE", **shown[0]) == {"FINISHED"}
    assert mark_in(a) == "A" and backups.stand_in()


def test_recover_keeps_the_work_that_is_open_now(place):
    """File > Recover Last Session with work open that was never saved: that work is kept first."""
    save(place / "temp" / "made.blend", "last session")
    os.replace(place / "temp" / "made.blend", place / "temp" / "987654_autosave.blend")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    crashed(place, "")
    bpy.context.scene["mark"] = "open now"
    bpy.ops.object.empty_add()
    bpy.ops.ed.undo_push(message="work")
    assert bpy.data.is_dirty
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert bpy.context.scene["mark"] == "last session"
    kept = core.listing(core.unsaved_folder(backups.documents()), None)
    assert "open now" in [mark_in(b.path) for b in kept]


def test_an_old_quit_file_does_not_hide_the_work_of_a_crash(place, monkeypatch):
    """quit.blend is from the last time the app was closed the usual way; the session after it crashed."""
    a = save(place / "job" / "A.blend", "A")
    age(a, 600)
    age(other_file(place / "temp" / core.QUIT, "yesterday"), 90000)
    other_file(place / "temp" / "A_987654_autosave.blend", "A, newer")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    crashed(place, a, since=time.time() - 900)
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert mark_in(a) == "A, newer"


# ---------------------------------------------------------------------------
# 4: a backup that does not open
# ---------------------------------------------------------------------------

def broken(kind: str, whole: str, path: str) -> str:
    with open(whole, "rb") as fh:
        data = fh.read()
    body = {"seven bytes": b"BLENDER", "empty": b"", "half": data[:len(data) // 2], "no end": data[:-200],
            "not a project": b"%PDF-1.7 " * 500, "zeros": data[:64] + bytes(len(data) - 64)}[kind]
    with open(path, "wb") as fh:
        fh.write(body)
    return path


KINDS = ("seven bytes", "empty", "half", "no end", "not a project", "zeros")


@pytest.mark.parametrize("kind", KINDS)
def test_a_backup_that_does_not_open_never_replaces_the_project(place, kind):
    a = save(place / "job" / "A.blend", "A")
    with open(a, "rb") as fh:
        before = fh.read()
    os.makedirs(core.folder_next_to(a), exist_ok=True)
    bad = broken(kind, a, os.path.join(core.folder_next_to(a), core.backup_name("A", datetime.now() - timedelta(hours=1))))
    with pytest.raises(RuntimeError, match="does not open"):
        bpy.ops.fresing.backup_restore(path=bad)
    with open(a, "rb") as fh:
        assert fh.read() == before
    assert bpy.data.filepath == a and bpy.context.scene["mark"] == "A"
    assert not [f for f in os.listdir(os.path.dirname(a)) if "fresing-restore" in f]


@pytest.mark.parametrize("kind", ("seven bytes", "half"))
def test_nor_at_the_start(place, kind):
    a = save(place / "job" / "A.blend", "A")
    os.makedirs(core.folder_next_to(a), exist_ok=True)
    bad = broken(kind, a, os.path.join(core.folder_next_to(a), core.backup_name("A", datetime.now())))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with pytest.raises(RuntimeError, match="does not open"):
        bpy.ops.fresing.backup_offer(project=a, project_backup=bad, choice="PROJECT")
    assert mark_in(a) == "A"


def test_the_project_comes_back_when_the_opening_itself_fails(place, monkeypatch):
    a = save(place / "job" / "A.blend", "old")
    old = backups.make(force=True)
    save(a, "saved")
    bpy.context.scene["mark"] = "open"

    def fail(_path):
        raise RuntimeError("out of memory")
    monkeypatch.setattr(backups, "_open", fail)
    with pytest.raises(RuntimeError, match="out of memory"):
        backups.restore(old)
    assert mark_in(a) == "saved" and "open" in backup_marks(a)


def test_a_restore_that_cannot_copy_leaves_no_half_backup(place, monkeypatch):
    a = save(place / "job" / "A.blend", "A")
    b = other_file(core.free_name(core.folder_next_to(a), "A", datetime.now() - timedelta(hours=1)), "B")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    n = len(core.all_backups(a, backups.documents()))

    def full(src, dst, **_k):
        with open(dst, "wb") as fh:
            fh.write(b"BLENDER half a file")
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(core.shutil, "copyfile", full)
    with pytest.raises(OSError):
        backups.restore_project(a, b)
    monkeypatch.undo()
    assert len(core.all_backups(a, str(place / "Documents"))) == n and mark_in(a) == "A"


# ---------------------------------------------------------------------------
# 5 and 0978d: names, order, cleaning
# ---------------------------------------------------------------------------

def put(path: str, when: datetime) -> str:
    assert not os.path.exists(path), "a name that is taken"
    with open(path, "wb") as fh:
        fh.write(b"x")
    os.utime(path, (when.timestamp(), when.timestamp()))
    return path


def test_the_backup_just_made_is_never_the_one_cleaned_up(tmp_path):
    folder = str(tmp_path)
    at = datetime(2026, 12, 29, 12, 1, 5)
    for seconds, label in ((0, core.SAVED), (10, core.SAVED), (30, core.BEFORE_MODEL_UPDATE)):
        when = at + timedelta(seconds=seconds)
        made = put(core.free_name(folder, "A", when, label), when)
        core.clean(folder, "A", 1, 7, date(2026, 12, 29), just_made=made)
        assert [b.path for b in core.listing(folder, "A")] == [made]


def test_the_clock_put_back_does_not_clean_the_backup_just_made(tmp_path):
    folder = str(tmp_path)
    for minute in (10, 20, 30):
        when = datetime(2026, 12, 29, 12, minute)
        put(core.free_name(folder, "A", when), when)
    when = datetime(2026, 12, 29, 11, 40)                      # the PC's clock was put back an hour
    made = put(core.free_name(folder, "A", when), when)
    core.clean(folder, "A", 1, 7, date(2026, 12, 29), just_made=made)
    assert os.path.exists(made)


def test_a_free_name_is_free_after_five_hundred_in_a_burst(tmp_path):
    folder, when, made = str(tmp_path), datetime(2026, 12, 29, 12, 1, 5), []
    for i in range(500):
        made.append(put(core.free_name(folder, "A", when, core.SAVED if i % 3 == 0 else ""), when))
    assert len(set(made)) == 500
    assert [b.path for b in core.listing(folder, "A")] == made[::-1], "not in the order they were made"
    assert {b.label for b in core.listing(folder, "A")} == {"", core.SAVED}
    assert max(b.when for b in core.listing(folder, "A")) == when, "a name from a time that has not come yet"


def test_the_order_is_the_real_time_also_when_the_file_times_are_lost(tmp_path):
    folder = str(tmp_path)
    made = []
    for s in (5, 15, 35, 35, 50):
        when = datetime(2026, 12, 29, 12, 1, s)
        made.append(put(core.free_name(folder, "A", when, core.BEFORE_LOOKS if s == 35 else ""), when))
    for p in made:                                              # copied to another disk: every file has the same time
        os.utime(p, (2e9, 2e9))
    assert [b.path for b in core.listing(folder, "A")] == made[::-1]


def test_the_hour_the_clocks_go_back(tmp_path, monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Amsterdam")
    time.tzset()
    try:
        first = datetime(2026, 10, 25, 2, 50)                   # summer time
        second = datetime(2026, 10, 25, 2, 10, fold=1)          # twenty minutes later: winter time
        a = put(core.free_name(str(tmp_path), "A", first), first)
        b = put(core.free_name(str(tmp_path), "A", second), second)
        assert os.path.getmtime(b) - os.path.getmtime(a) == 1200
        assert [x.path for x in core.listing(str(tmp_path), "A")] == [b, a]
    finally:
        monkeypatch.undo()
        time.tzset()


def test_a_write_onto_a_backup_that_is_there_is_refused(place, monkeypatch):
    a = save(place / "job" / "A.blend", "A")
    there = backups.make(force=True)
    monkeypatch.setattr(core, "free_name", lambda *_a, **_k: there)
    bpy.context.scene["mark"] = "newer"
    with pytest.raises(RuntimeError, match="already there"):
        backups.write_copy(there)
    assert backups.make(force=True) == "" and mark_in(there) == "A"
    with pytest.raises(RuntimeError):
        backups.restore(there)
    assert mark_in(there) == "A" and mark_in(a) == "A"


def test_backup_now_never_hands_back_a_file_that_is_gone(place, monkeypatch):
    save(place / "job" / "A.blend", "A")
    monkeypatch.setattr(backups, "settings", lambda: (True, 5, 1, 7))
    for s, label in ((5, core.SAVED), (15, core.SAVED), (35, core.BEFORE_MODEL_UPDATE)):
        made = backups.make(force=True, now=datetime(2026, 12, 29, 12, 1, s), label=label)
        assert made and os.path.isfile(made)


# ---------------------------------------------------------------------------
# 9: dealt with
# ---------------------------------------------------------------------------

def test_one_question_turned_down_does_not_hide_another_projects(tmp_path):
    when, state = datetime.now(), str(tmp_path / "config" / core.STATE_FILE)
    paths = []
    for folder in ("one", "two"):
        os.makedirs(tmp_path / folder)
        paths.append(put(str(tmp_path / folder / core.backup_name("A", when)), when))
    core.mark_handled(state, [paths[0]])
    handled = core.load_state(state)["handled"]
    one, two = (core.listing(os.path.dirname(p), "A") for p in paths)
    assert core.newest_newer(one, time.time() - 900, handled) is None
    assert core.newest_newer(two, time.time() - 900, handled).path == paths[1]
    assert core.unsaved_offer(one, time.time(), handled) is None
    assert core.unsaved_offer(two, time.time(), handled).path == paths[1]


def test_what_an_older_app_noted_as_dealt_with_still_counts(tmp_path):
    when, state = datetime.now(), str(tmp_path / "config" / core.STATE_FILE)
    p = put(str(tmp_path / core.backup_name("A", when)), when)
    core.save_state(state, {"handled": [os.path.basename(p)]})          # 0.2.700 wrote the name alone
    assert core.newest_newer(core.listing(str(tmp_path), "A"), 0.0, core.load_state(state)["handled"]) is None


def test_restore_keeps_the_saved_file_and_the_work_since(place):
    """Saved, then changed, then an older backup put back: what was saved is not in the open work any more."""
    a = save(place / "job" / "A.blend", "first")
    old = backups.make(force=True)
    save(a, "saved")
    bpy.context.scene["mark"] = "since"
    bpy.ops.ed.undo_push(message="Change")
    assert bpy.data.is_dirty
    backups.restore(old)
    assert mark_in(a) == "first" and {"saved", "since", "first"} <= set(backup_marks(a))


def test_restore_does_not_date_the_project_ahead(place):
    """It stood 3 s ahead of its newest backup: work backed up in the next seconds looked older than the project."""
    a = save(place / "job" / "A.blend", "first")
    old = backups.make(force=True)
    save(a, "saved")
    backups.restore(old)
    newest = max(b.mtime for b in backups.project_backups(a))
    assert newest <= os.path.getmtime(a) <= time.time() + 0.01


def test_a_new_backup_under_a_dealt_with_name_is_a_new_one(place):
    """Dealt with, cleaned up, and its name taken again (the clock put back, many in one minute): asked about again."""
    from datetime import datetime
    a = save(place / "job" / "A.blend", "first")
    when = datetime.now()
    old = backups.make(force=True, now=when)
    core.mark_handled(backups.state_path(), [old])
    os.remove(old)
    os.utime(a, (time.time() - 60,) * 2)
    bpy.context.scene["mark"] = "since"
    assert backups.make(force=True, now=when) == old
    assert backups.offer()[0].path == old
