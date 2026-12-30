"""Task 0983: what an independent tester found after the author's own tests had passed (tasks/0983/TRIED.md, F1 – F19 and R2 – R3, the later rounds on the corrected code). Each
test here but ``test_my_own_saves_make_no_extra_copies`` failed on the code that was tried."""
import os
import sys
import time
from datetime import date, datetime, timedelta

import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import backups, open_check, project_lock, project_name  # noqa: E402
from fresing_render.core import backups as core  # noqa: E402
from fresing_render.core import blend_file  # noqa: E402
from fresing_render.core import compat as core_compat  # noqa: E402
from test_work_kept_0983 import addon, age, backup_marks, colleague, mark_in, other_file, place, save  # noqa: E402,F401


def edit(mark):
    bpy.context.scene["mark"] = mark
    bpy.ops.ed.undo_push(message="Edit")
    backups._S["changes"] += 1


def never_saved(mark, name="Unsaved project", when=None) -> str:
    """A backup of never-saved work of another session."""
    return other_file(core.free_name(core.unsaved_folder(backups.documents()), name, when or datetime.now()), mark)


def marks(place) -> set:
    out = set()
    for d, _s, names in os.walk(place):
        out |= {mark_in(os.path.join(d, n)) for n in names if n.endswith(".blend")}
    return out


@pytest.fixture
def crashed(place, monkeypatch):  # noqa: F811
    monkeypatch.setitem(backups._S, "prev", {"project": "", "ended": False, "pid": 999999})
    return place


@pytest.fixture
def full_disk():
    """Blender's save stops half way (compressed: it says "saved" all the same)."""
    resource = pytest.importorskip("resource")
    files, was = bpy.context.preferences.filepaths, bpy.context.preferences.filepaths.use_file_compression
    limits = resource.getrlimit(resource.RLIMIT_FSIZE)
    files.use_file_compression = True

    def on(size=20000):
        resource.setrlimit(resource.RLIMIT_FSIZE, (size, limits[1]) if size > 0 else limits)
    yield on
    resource.setrlimit(resource.RLIMIT_FSIZE, limits)
    files.use_file_compression = was


def try_save(path="") -> bool:
    """A save on a full disk: Blender says FINISHED when only the end of the file did not fit, else it fails itself."""
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path) if path else bpy.ops.wm.save_mainfile()
        assert "NOT SAVED" in bpy.context.scene.fresing.last_message and backups.save_failed()
        return True
    except RuntimeError:
        return False


# F1 ------------------------------------------------------------------------

@pytest.mark.parametrize("dirty", [False, True])
def test_recover_with_a_project_open_never_writes_into_it(crashed, dirty):
    a = save(crashed / "job" / "A.blend", "A saved")
    never_saved("never saved")
    if dirty:
        edit("A open")
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert mark_in(a) == "A saved" and bpy.context.scene["mark"] == "never saved" and backups.stand_in()
    said = bpy.context.scene.fresing.last_message
    assert "Save asks where" in said
    if dirty:                                                        # F17: kept beside A, and told
        assert "A open" in backup_marks(a) and "is kept as" in said and core.BEFORE_RESTORE in said


def test_the_question_with_a_project_open_never_writes_into_it(place):  # noqa: F811
    b = never_saved("never saved")
    a = save(place / "job" / "A.blend", "A saved")
    bpy.ops.fresing.backup_offer(choice="UNSAVED", path=b)
    assert mark_in(a) == "A saved" and bpy.context.scene["mark"] == "never saved"


# F2 ------------------------------------------------------------------------

def test_a_backup_on_a_full_disk_is_no_backup(place, full_disk):  # noqa: F811
    a = save(place / "job" / "A.blend", "saved")
    good = backups.make(force=True)
    edit("since")
    full_disk()
    assert backups.make(force=True) == "" and "could not" in backups._S["last_reason"]
    assert [b.path for b in backups.project_backups(a)] == [good]
    left = [f for d, _s, names in os.walk(place) for f in names if ".part" in f]
    assert not left


def test_recover_on_a_full_disk_opens_nothing(crashed, full_disk):
    never_saved("other work")
    edit("open, never saved")
    full_disk()
    with pytest.raises(RuntimeError, match="Nothing was opened"):
        bpy.ops.fresing.recover_last()
    assert bpy.context.scene["mark"] == "open, never saved"


def test_a_save_on_a_full_disk_says_so_and_the_saved_file_stays(place, full_disk):  # noqa: F811
    a = save(place / "job" / "A.blend", "saved")
    edit("since")
    full_disk()
    for _twice in range(2):
        try_save()
        assert bpy.data.is_dirty and backups.changed()
    full_disk(-1)
    assert blend_file.problem(a) == "" and mark_in(a) == "saved"


def test_room_is_asked_for_the_newest_backup_not_the_old_save(tmp_path):
    a = tmp_path / "A.blend"
    a.write_bytes(b"x" * 10)
    folder = tmp_path / "Backups"
    folder.mkdir()
    (folder / core.backup_name("A", datetime.now())).write_bytes(b"x" * 1000)
    assert backups.project_size(str(a), str(folder)) == 1000


# F3 ------------------------------------------------------------------------

def test_a_colleagues_newer_save_is_kept_before_mine(place):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    colleague(a)
    bpy.ops.wm.open_mainfile(filepath=a)
    edit("mine")
    os.replace(other_file(place / "else" / "A.blend", "anna's"), a)
    os.remove(project_lock.lock_path(a))
    for _twice in range(2):
        bpy.ops.wm.save_mainfile()
    assert mark_in(a) == "mine" and backup_marks(a).count("anna's") == 1
    assert core.BEFORE_SAVE in [b.label for b in backups.project_backups(a)]


def test_a_save_that_cannot_keep_a_colleagues_version_is_refused(place, monkeypatch):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    edit("mine")
    os.replace(other_file(place / "else" / "A.blend", "anna's"), a)

    def no(*_a):
        raise OSError("no room")
    monkeypatch.setattr(core, "copy_new", no)
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_mainfile()
    assert mark_in(a) == "anna's" and "Not saved" in bpy.context.scene.fresing.last_message


def test_my_own_saves_make_no_extra_copies(place):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    for i in range(4):
        edit(f"work {i}")
        bpy.ops.wm.save_mainfile()
    bpy.ops.wm.save_as_mainfile(filepath=str(place / "job" / "B.blend"))
    bpy.ops.wm.open_mainfile(filepath=a)
    bpy.ops.wm.save_mainfile()
    assert backups.project_backups(a) == [] and backups.project_backups(str(place / "job" / "B.blend")) == []


# F4 ------------------------------------------------------------------------

def test_a_backup_opened_by_hand_is_not_a_project(place):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    b = backups.make(force=True)
    bpy.ops.wm.open_mainfile(filepath=b)
    assert backups.stand_in() and backups.project_file() == ""
    mine = core.custom_folder(str(place / "share"), a)
    assert core.is_own_backup(os.path.join(mine, os.path.basename(b)))
    assert core.is_own_backup(os.path.join(core.fallback_folder(str(place), a), os.path.basename(b)))
    assert not core.is_own_backup(str(place / "Backups" / "Work" / "A backup 2026-12-29 14-35.blend"))
    for name in ("A backup 2026-12-29 14-35.blend", "A.blend", "backup.blend"):     # a project that is only called so
        assert not core.is_own_backup(str(place / "job" / name))


# F5 ------------------------------------------------------------------------

def test_the_recovered_session_counts_as_not_saved(place, monkeypatch):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    edit("not saved")
    backups._S["saving"] = True
    monkeypatch.setattr(bpy.context.preferences.filepaths, "temporary_directory", str(place / "temp"))
    bpy.ops.wm.save_as_mainfile(filepath=str(place / "temp" / core.QUIT), copy=True)
    backups._S["saving"] = False
    bpy.ops.wm.read_factory_settings(use_empty=True)
    monkeypatch.setattr(bpy.context.preferences.filepaths, "temporary_directory", str(place / "temp"))
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert bpy.context.scene["mark"] == "not saved" and bpy.data.is_dirty and backups.changed()
    assert mark_in(a) == "first"


# F6, F15 -------------------------------------------------------------------

def test_never_saved_work_does_not_push_out_anothers_backups(place):  # noqa: F811
    lost = never_saved("crashed work", when=datetime.now() - timedelta(minutes=30))
    age(lost, 1800)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    made = []
    for i in range(9):
        edit(f"work {i}")
        made.append(backups.make(force=True))
    assert os.path.isfile(lost) and sum(map(os.path.isfile, made)) == core.DEFAULT_KEEP
    old = never_saved("of last month", when=datetime.now() - timedelta(days=40))
    edit("more")
    backups.make(force=True)
    assert not os.path.isfile(old) and os.path.isfile(lost)


def test_saving_my_work_leaves_the_other_windows_backups_to_be_offered(place):  # noqa: F811
    backups._S["was_unsaved"], backups._S["opened_at"] = True, time.time() - 100
    edit("mine")
    mine, other = backups.make(force=True), never_saved("the other window's", "Other model")
    save(place / "job" / "Mine.blend", "mine")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    got = backups.offer()[0]
    assert got.path == other != mine


def test_closing_a_second_window_leaves_the_firsts_session(place, monkeypatch):  # noqa: F811
    monkeypatch.setattr(backups, "enabled_here", lambda: True)
    monkeypatch.setattr(backups, "_still_running", lambda pid: pid == 1)
    path = backups.state_path()
    first = {"project": "A.blend", "ended": False, "pid": 1}
    core.put_session(path, first)
    monkeypatch.setitem(backups._S, "prev", core.note_session(path, project="", ended=False))
    backups._at_exit()
    now = core.last_session_of(core.load_state(path))
    assert (now["project"], now["ended"], now["pid"]) == ("A.blend", False, 1)
    core.put_session(path, dict(first, project="B.blend"))                 # the first one saved after we opened
    backups._at_exit()
    assert not core.last_session_of(core.load_state(path))["ended"]


def test_two_windows_never_take_one_name(tmp_path):
    for n in ("one", "two"):
        (tmp_path / n).write_text(n)
    dst = str(tmp_path / "A backup.blend")
    core.place_new(str(tmp_path / "one"), dst)
    with pytest.raises(FileExistsError):
        core.place_new(str(tmp_path / "two"), dst)
    assert open(dst).read() == "one" and (tmp_path / "two").is_file() and not (tmp_path / "one").exists()


# F7 ------------------------------------------------------------------------

def test_closing_without_saving_keeps_a_copy_also_while_a_backup_would_wait(place, monkeypatch):  # noqa: F811
    a = save(place / "job" / "A.blend", "saved")
    edit("not saved")
    monkeypatch.setattr(backups, "wait_reason", lambda _s: "the animation playing")
    assert backups.make(force=True) == ""
    assert backups.keep_unsaved_work() and "not saved" in backup_marks(a)


# F8, F10, F11, F16, F19 ----------------------------------------------------

@pytest.fixture
def job(place):  # noqa: F811
    a = save(place / "job" / "A.blend", "v1")
    old = backups.make(force=True)
    save(a, "v2")
    edit("open work")
    return a, old


def test_a_failing_look_at_the_project_is_not_no_project(job, monkeypatch):
    a, old = job
    real = os.stat

    def stat(p, *x, **k):
        if str(p) == a and sys._getframe(1).f_code.co_name == "_disk":
            raise OSError(112, "The network name is no longer available")
        return real(p, *x, **k)
    monkeypatch.setattr(os, "stat", stat)
    with pytest.raises(RuntimeError):
        bpy.ops.fresing.backup_restore(path=old)
    monkeypatch.setattr(os, "stat", real)
    assert mark_in(a) == "v2"


def test_a_share_without_times_restores_all_the_same(job, monkeypatch):
    a, old = job

    def utime(*_a, **_k):
        raise PermissionError(1, "Operation not permitted")
    monkeypatch.setattr(os, "utime", utime)
    assert bpy.ops.fresing.backup_restore(path=old) == {"FINISHED"}
    assert mark_in(a) == "v1" and {"v2", "open work"} <= set(backup_marks(a))


def test_a_save_during_restore_stays(job, monkeypatch, place):  # noqa: F811
    a, old = job
    newer = other_file(place / "else" / "A.blend", "anna's")
    real = core.copy_new

    def copy_new(src, dst):
        got = real(src, dst)
        if src == a:
            os.replace(newer, a)
        return got
    monkeypatch.setattr(core, "copy_new", copy_new)
    with pytest.raises(RuntimeError, match="saved by someone else a moment ago"):
        bpy.ops.fresing.backup_restore(path=old)
    assert mark_in(a) == "anna's" and "v2" in backup_marks(a)


def test_a_backup_of_a_newer_app_is_not_put_in_the_projects_place(job, monkeypatch):
    a, old = job
    monkeypatch.setattr(core_compat, "is_newer", lambda f: f == core_compat.FORMAT)
    from fresing_render.blender import compat
    monkeypatch.setattr(compat, "blocked", lambda *_a: "")
    with pytest.raises(RuntimeError, match="newer Fresing Render"):
        bpy.ops.fresing.backup_restore(path=old)
    assert open_check.FORMAT[0] == core_compat.FORMAT and mark_in(a) == "v2"


@pytest.mark.skipif(sys.platform == "win32", reason="links need rights there")
def test_a_project_behind_a_link_stays_behind_it(place):  # noqa: F811
    real = save(place / "real" / "A.blend", "v1")
    os.makedirs(place / "job")
    link = str(place / "job" / "A.blend")
    os.symlink(real, link)
    bpy.ops.wm.open_mainfile(filepath=link)
    old = backups.make(force=True)
    edit("v2")
    backups.restore(old)
    assert os.path.islink(link) and mark_in(real) == "v1"


def test_unfinished_copies_of_a_stopped_app_go_after_a_day(tmp_path):
    old, new, other = tmp_path / ".fresing-7.part.blend", tmp_path / ".fresing-8.part.blend", tmp_path / "x.part.blend"
    for p in (old, new, other):
        p.write_bytes(b"x")
    for p in (old, other):
        age(str(p), 2 * 86400)
    assert core.sweep_parts(str(tmp_path)) == [str(old)]
    assert new.is_file() and other.is_file()


def test_a_backup_of_a_read_only_file_can_be_cleaned_up_and_odd_times_do_no_harm(tmp_path):
    src = tmp_path / "A.blend"
    src.write_bytes(b"x")
    os.chmod(src, 0o444)
    assert os.stat(core.copy_new(str(src), str(tmp_path / "B.blend"))).st_mode & 0o200
    assert core.when_of(-1e20).date() == date.today()


# F12 -----------------------------------------------------------------------

@pytest.mark.parametrize("choice", ["PROJECT", "AUTOSAVE"])
def test_work_begun_before_the_question_is_answered_is_kept(crashed, choice):
    a = save(crashed / "job" / "A.blend", "saved")
    b = backups.make(force=True)
    auto = other_file(crashed / "temp" / "999999_autosave.blend", "autosave")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    edit("begun")
    kw = {"project": a, "project_backup": b} if choice == "PROJECT" else {"autosave": auto}
    assert bpy.ops.fresing.backup_offer(choice=choice, **kw) == {"FINISHED"}
    assert "begun" in marks(crashed)


# F13 -----------------------------------------------------------------------

def test_a_colleagues_slow_save_is_not_taken_for_a_leftover(tmp_path, monkeypatch):
    tmp = tmp_path / "A.blend@"
    tmp.write_bytes(b"x")
    age(str(tmp), 3600)                                              # her server's clock is off
    import threading

    def write():
        for _i in range(4):
            time.sleep(0.8)
            with open(tmp, "ab") as fh:
                fh.write(b"more")
        os.replace(tmp, tmp_path / "A.blend")
    t = threading.Thread(target=write)
    t.start()
    assert project_lock._stop_write(str(tmp)) == ""
    t.join()
    project_lock._unguard()
    assert (tmp_path / "A.blend").stat().st_size == 17


# F18 -----------------------------------------------------------------------

def test_a_damaged_autosave_does_not_hide_the_good_backup(crashed):
    whole = save(crashed / "job" / "A.blend", "x")
    with open(whole, "rb") as f, open(crashed / "temp" / "999999_autosave.blend", "wb") as g:
        g.write(f.read()[:5000])
    age(never_saved("good backup"), 240)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.recover_last() == {"FINISHED"}
    assert bpy.context.scene["mark"] == "good backup" and "could not be opened" in bpy.context.scene.fresing.last_message


# R2: the second round, on the corrected code ---------------------------------

@pytest.mark.parametrize("action", ["NEW", "QUIT"])
def test_save_and_go_on_stops_when_nothing_was_saved(place, full_disk, action):  # noqa: F811
    save(place / "job" / "A.blend", "saved")
    edit("since")
    del project_name.WENT[:]
    full_disk()
    assert project_name.save_then(action) == {"CANCELLED"}
    assert not project_name.WENT and bpy.context.scene["mark"] == "since" and bpy.data.is_dirty
    full_disk(-1)
    assert project_name.save_then("QUIT") == {"FINISHED"} and project_name.WENT == ["QUIT"]


def test_the_save_browser_goes_on_only_when_the_file_was_written(place, full_disk):  # noqa: F811
    edit("never saved")
    del project_name.WENT[:]
    project_name._PENDING.update(action="QUIT", filepath="")
    os.makedirs(place / "job")
    full_disk()
    if try_save(str(place / "job" / "A.blend")):                      # (else Blender runs nothing after the save)
        project_name.go_on_pending()
    assert not project_name.WENT and bpy.context.scene["mark"] == "never saved"


@pytest.mark.parametrize("times", [1, 99])
def test_a_save_that_cannot_be_read_back_is_not_thrown_away(place, monkeypatch, times):  # noqa: F811
    a = save(place / "job" / "A.blend", "saved")
    edit("since")
    real, left = blend_file._damage, [times]

    def damage(path):
        if left[0]:
            left[0] -= 1
            raise PermissionError(13, "in use by another program")
        return real(path)
    monkeypatch.setattr(blend_file, "_damage", damage)
    bpy.ops.wm.save_mainfile()
    assert mark_in(a) == "since"
    assert backups.save_failed() == (times > 1)
    if times > 1:
        assert "cannot be read now" in bpy.context.scene.fresing.last_message and bpy.data.is_dirty


def test_what_a_save_or_a_restore_put_aside_outlives_the_next_backups(place):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    age(a, 3 * 3600)
    bpy.ops.wm.open_mainfile(filepath=a)
    newer = other_file(place / "else" / "A.blend", "anna's")
    age(newer, 2 * 3600)
    os.replace(newer, a)
    first = [backups.make(force=True) for _i in range(5)][0]
    edit("mine")
    bpy.ops.wm.save_mainfile()
    edit("open work")
    backups.restore(first)
    for i in range(7):
        edit(f"work {i}")
        backups.make(force=True)
    assert {"anna's", "open work"} <= set(backup_marks(a))
    timer = [b for b in backups.project_backups(a) if b.label not in core.KEPT_LABELS]
    assert len(timer) <= core.DEFAULT_KEEP + 1


def test_what_was_put_aside_goes_after_the_kept_days(tmp_path):
    now, name = datetime.now(), "A"
    for i in range(8):
        for label in ("", core.BEFORE_SAVE):
            when = now - timedelta(minutes=i)
            p = tmp_path / core.backup_name(name, when, label=label)
            p.write_bytes(b"x")
            os.utime(p, (when.timestamp(),) * 2)
    core.clean(str(tmp_path), name, 3, 0, now.date())
    left = [b.label for b in core.listing(str(tmp_path), name)]
    assert left.count(core.BEFORE_SAVE) >= 3 and len(left) <= 6
    core.clean(str(tmp_path), name, 3, 0, now.date() + timedelta(days=5))
    assert len(core.listing(str(tmp_path), name)) == 3


def test_nothing_is_saved_into_a_backup_opened_by_hand(place):  # noqa: F811
    save(place / "job" / "A.blend", "first")
    b = backups.make(force=True)
    bpy.ops.wm.open_mainfile(filepath=b)
    edit("work in the backup")
    with pytest.raises(RuntimeError):                                 # Blender's own save, Update now
        bpy.ops.wm.save_mainfile()
    assert mark_in(b) == "first" and "is a backup" in bpy.context.scene.fresing.last_message
    del project_name.WENT[:]
    assert project_name.save_then("QUIT") == {"CANCELLED"}            # asks where (no file browser in a test)
    assert not project_name.WENT
    assert project_name.proposed_path() == str(place / "job" / "A (1).blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(place / "job" / "A (1).blend"))
    assert mark_in(place / "job" / "A (1).blend") == "work in the backup"


def test_save_as_over_another_file_on_a_full_disk_leaves_it_whole(place, full_disk):  # noqa: F811
    b = save(place / "job" / "B.blend", "the other project")
    save(place / "job" / "A.blend", "saved")
    edit("since")
    full_disk()
    said = not try_save(b) or "as it was before" in bpy.context.scene.fresing.last_message
    full_disk(-1)
    assert mark_in(b) == "the other project" and said


def test_the_save_after_a_failed_one_blames_nobody(place, full_disk, monkeypatch):  # noqa: F811
    monkeypatch.setattr(bpy.context.preferences.filepaths, "save_version", 0)
    a = save(place / "job" / "A.blend", "saved")
    edit("since")
    full_disk()
    try_save()
    full_disk(-1)
    bpy.ops.wm.save_mainfile()
    assert mark_in(a) == "since" and not backups.save_failed() and not backups.project_backups(a)


def test_a_failing_save_keeps_a_colleagues_version_once(place, full_disk):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    edit("mine")
    os.replace(other_file(place / "else" / "A.blend", "anna's"), a)
    size = os.path.getsize(a)
    bpy.context.preferences.filepaths.use_file_compression = False
    full_disk(size // 2)
    for _i in range(3):
        with pytest.raises(RuntimeError):
            bpy.ops.wm.save_mainfile()
    full_disk(-1)
    bpy.ops.wm.save_mainfile()
    assert backup_marks(a) == ["anna's"] and "is kept as" in bpy.context.scene.fresing.last_message


def test_a_name_taken_meanwhile_gets_the_next_one(place, monkeypatch):  # noqa: F811
    a = save(place / "job" / "A.blend", "first")
    edit("mine")
    real, other = core.place_new, []

    def place_new(src, dst, **kw):
        if not other:
            other.append(dst)
            with open(dst, "wb") as fh:
                fh.write(b"another window's")
        return real(src, dst, **kw)
    monkeypatch.setattr(core, "place_new", place_new)
    got = backups.make(force=True)
    assert got and got != other[0] and mark_in(got) == "mine" and open(other[0], "rb").read() == b"another window's"
    assert os.path.dirname(got) == core.folder_next_to(a)


def test_blenders_own_question_cannot_lose_the_work(place, monkeypatch):  # noqa: F811
    """Round 3: Blender's own "Save changes before closing?" goes on after a save that failed: the work is then in Documents,
    and offered when the project is opened again. The line about it goes with the next good save."""
    a = save(place / "job" / "A.blend", "saved")
    b = save(place / "job" / "B.blend", "other")
    bpy.ops.wm.open_mainfile(filepath=a)
    edit("since")
    real = blend_file._damage
    monkeypatch.setattr(blend_file, "_damage", lambda p: blend_file.CUT if p == a else real(p))
    bpy.ops.wm.save_mainfile()
    said = bpy.context.scene.fresing.last_message
    monkeypatch.setattr(blend_file, "_damage", real)
    bpy.ops.wm.open_mainfile(filepath=b)                              # (what Blender does next)
    assert mark_in(a) == "saved" and backup_marks(a) == ["since"] and "Your work is kept as" in said
    age(a, 60)
    bpy.ops.wm.open_mainfile(filepath=a)
    assert backups.offer()[1] is not None or backups.offer()[0] is not None
    edit("again")
    bpy.context.scene.fresing.last_message = said
    bpy.ops.wm.save_mainfile()
    bpy.ops.wm.open_mainfile(filepath=a)
    assert "NOT SAVED" not in bpy.context.scene.fresing.last_message
