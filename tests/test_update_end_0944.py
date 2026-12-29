"""Task 0944: an update ends with the right version or the old one, and asks the network only when it may.

The helper's part runs with the stand-in Blender of ``test_updates.py``; ``test_every_step_fails_once`` makes every
single file or program call of the helper fail once, one after the other, and looks at what the user is left with."""

import builtins
import errno
import http.server
import json
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from fresing_render import update_helper as H  # noqa: E402
from fresing_render import update_window as W  # noqa: E402
from fresing_render.core import updates as U  # noqa: E402
from test_updates import _ext_zip, _fake_blender_process, _status, _wait_for, helper_env  # noqa: E402,F401

linux = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="/proc")
OLD_LAYOUT = {"__init__.py": b"# old template\n", "splash.png": b"png"}
NEW_LAYOUT = {"__init__.py": b"# new template\n", "splash.png": b"png"}


def _content(folder) -> dict:
    folder = pathlib.Path(folder)
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


@pytest.fixture()
def env(helper_env, tmp_path, monkeypatch):  # noqa: F811
    """The helper's plan with short waits, a fuller old version and the window's progress file."""
    plan, marker = helper_env
    ext = pathlib.Path(plan["ext_dir"])
    (ext / "wheels").mkdir()
    (ext / "wheels" / "old.whl").write_bytes(b"old wheel")
    (ext / "old_only.py").write_text("old", encoding="utf-8")
    plan["progress_file"] = str(tmp_path / "cfg" / W.PROGRESS_FILE)
    W.write(plan["progress_file"], stage="closing", to="0.2.15", **{"from": "0.2.14"})
    plan.update(retry_waits=[0.0], restore_waits=[0.0, 0.0], backup_waits=[0.0])
    return plan, marker, _content(ext)


def _window(plan) -> dict:
    return W.view(json.loads(pathlib.Path(plan["progress_file"]).read_text(encoding="utf-8")), time.time(), time.time())


# ---------------------------------------------------------------------------------------- no backup, no update

@pytest.mark.parametrize("swap_fails", [False, True])
def test_disk_full_at_the_backup_stops_before_anything_is_touched(env, tmp_path, monkeypatch, swap_fails):
    plan, marker, old = env
    if swap_fails:                                                 # the review's case: plain Blender afterwards
        monkeypatch.setenv("FAKE_BLENDER_BREAK", "1")

    def full(src, dst, **kw):
        os.makedirs(dst)
        raise shutil.Error([(str(src), str(dst), "[Errno 28] No space left on device")])
    monkeypatch.setattr(H.shutil, "copytree", full)
    assert not H.run(plan)
    assert not (tmp_path / "fake.log").exists()                    # Blender's installer never ran
    assert _content(plan["ext_dir"]) == old and _content(plan["template_dir"]) == OLD_LAYOUT
    st = _status(plan)
    assert not st["ok"] and "the disk is full" in st["message"] and "Nothing was changed" in st["message"]
    assert st["installed"] == "0.2.14"
    v = _window(plan)
    assert v["failed"] and "disk is full" in v["line"] and v["sub"] == "Nothing was changed: 0.2.14 still works."
    assert _wait_for(marker) and not list((tmp_path / "cfg" / H.BACKUP_DIR).glob("*"))


def test_a_layout_that_cannot_be_backed_up_stops_it_too(env, tmp_path, monkeypatch):
    plan, marker, old = env
    real = shutil.copytree

    def refuse(src, dst, *a, **kw):
        if str(src) == plan["template_dir"]:
            raise PermissionError(13, "Permission denied", str(src))
        return real(src, dst, *a, **kw)
    monkeypatch.setattr(H.shutil, "copytree", refuse)
    assert not H.run(plan)
    assert "no safety copy" in _status(plan)["message"] and not (tmp_path / "fake.log").exists()
    assert _content(plan["ext_dir"]) == old and _wait_for(marker)


# ---------------------------------------------------------------------------------------- only the expected version

def test_the_wrong_version_gives_way_to_the_old_one_layout_too(env, tmp_path, monkeypatch):
    """Blender switches the new version on right after the install: it copies its own app template then. The wrong
    version's layout goes too."""
    plan, marker, old = env
    plan["expected_version"] = "0.2.16"                            # the zip holds 0.2.15
    real = H.run_install

    def install(p):
        out = real(p)
        H.copy_template(os.path.join(p["ext_dir"], H.TEMPLATE_FILES_DIR), p["template_dir"])
        (pathlib.Path(p["template_dir"]) / "new_only.py").write_text("new", encoding="utf-8")
        return out
    monkeypatch.setattr(H, "run_install", install)
    assert not H.run(plan)
    assert _content(plan["ext_dir"]) == old and _content(plan["template_dir"]) == OLD_LAYOUT
    st = _status(plan)
    assert not st["ok"] and st["installed"] == "0.2.14" and "instead of 0.2.16" in st["message"]
    assert "old version 0.2.14 was put back" in st["message"] and "0.2.14 still works" in _window(plan)["sub"]
    assert _wait_for(marker) and not list((tmp_path / "cfg" / H.BACKUP_DIR).glob("*"))


def test_an_installer_that_stopped_after_the_swap_is_no_success(env, monkeypatch):
    plan, _marker, old = env
    real = H.run_install
    monkeypatch.setattr(H, "run_install", lambda p: (real(p)[0] and False, "Blender's installer stopped"))
    assert not H.run(plan)
    assert _content(plan["ext_dir"]) == old and _status(plan)["installed"] == "0.2.14"


def test_a_half_deleted_old_version_is_made_whole(env, monkeypatch):
    """The manifest still says 0.2.14, half of the files are gone: a readable version is not enough."""
    plan, _marker, old = env

    def half(p):
        pathlib.Path(p["ext_dir"], "old_only.py").unlink(missing_ok=True)
        return False, "a file is in use"
    monkeypatch.setattr(H, "run_install", half)
    assert not H.run(plan)
    assert _content(plan["ext_dir"]) == old


def test_nothing_can_be_put_back_says_which_version_is_there(env, tmp_path, monkeypatch):
    """The last resort: the backup cannot be moved or copied. The version that is there stays (never plain Blender), the
    copy is kept, and the app and the window name it."""
    plan, marker, _old = env
    plan["expected_version"] = "0.2.16"
    backup = str(tmp_path / "cfg" / H.BACKUP_DIR / "fresing_render")
    real_replace, real_tree = os.replace, shutil.copytree

    def replace(a, b):
        if str(a) == backup:
            raise PermissionError("held")
        return real_replace(a, b)

    def tree(a, b, *more, **kw):
        if str(a) == backup:
            raise PermissionError("held")
        return real_tree(a, b, *more, **kw)
    monkeypatch.setattr(H.os, "replace", replace)
    monkeypatch.setattr(H.shutil, "copytree", tree)
    monkeypatch.setattr(H, "_copy_over", lambda src, dst: tree(src, dst))
    assert not H.run(plan)
    assert H.installed_version(plan["ext_dir"]) == "0.2.15" and H.installed_version(backup) == "0.2.14"
    st = _status(plan)
    assert not st["ok"] and st["installed"] == "0.2.15" and "this is 0.2.15" in st["message"]
    v = _window(plan)
    assert "This is Fresing Render 0.2.15 now" in v["sub"] and "still works" not in v["sub"]
    assert _wait_for(marker)


# ---------------------------------------------------------------------------------------- the layout

def test_a_layout_that_cannot_be_written_is_said_not_hidden(env, monkeypatch):
    plan, marker, _old = env
    real = os.replace

    def replace(a, b):
        if os.path.dirname(str(b)) == plan["template_dir"]:
            raise PermissionError(13, "Permission denied", str(b))
        return real(a, b)
    monkeypatch.setattr(H.os, "replace", replace)
    monkeypatch.setattr(H.time, "sleep", lambda s: None)
    assert H.run(plan)
    st = _status(plan)
    assert st["installed"] == "0.2.15" and "layout files could not be written" in st["note"]
    assert st["note"] in st["message"]
    assert _content(plan["template_dir"]) == OLD_LAYOUT                    # whole, nothing left beside it
    assert "already current" not in pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")
    assert "layout files could not be written" in _window(plan)["sub"]


def test_the_template_is_copied_whole_or_not_at_all(tmp_path, monkeypatch):
    src, dst = tmp_path / "src", tmp_path / "dst"
    for d, text in ((src, "new"), (dst, "old")):
        d.mkdir()
        for name in ("a.py", "b.py", "c.py"):
            (d / name).write_text(text + name, encoding="utf-8")
    (src / "d.py").write_text("new", encoding="utf-8")
    before = _content(dst)
    real = os.replace
    monkeypatch.setattr(H.time, "sleep", lambda s: None)

    def refuse(a, b):
        if str(b).endswith("c.py"):
            raise PermissionError("in use")
        return real(a, b)
    monkeypatch.setattr(H.os, "replace", refuse)
    failed = []
    assert H.copy_template(str(src), str(dst), failed) == [] and failed
    assert _content(dst) == before
    monkeypatch.setattr(H.os, "replace", real)
    failed = []
    assert H.copy_template(str(src), str(dst), failed) == ["a.py", "b.py", "c.py", "d.py"] and not failed
    assert _content(dst) == _content(src)


# ---------------------------------------------------------------------------------------- other Blenders, the restart

@linux
def test_a_second_blender_opened_while_it_waits_for_the_first(env, tmp_path):
    plan, _marker, _old = env
    folder = pathlib.Path(plan["blender"]).parent
    first = _fake_blender_process(folder / "queue", 1.0)
    late = {}

    def open_second():
        late["p"] = _fake_blender_process(folder / "second window", 30)
    timer = threading.Timer(0.4, open_second)
    timer.start()
    try:
        plan["wait_seconds"] = 3.0
        assert not H.wait_for_others(plan)
        late["p"].kill()
        late["p"].wait()
        assert H.wait_for_others(plan)
    finally:
        timer.cancel()
        for p in (first, late.get("p")):
            if p is not None:
                p.kill()
                p.wait()


@linux
def test_a_blender_opened_during_the_backup(env, tmp_path, monkeypatch):
    plan, marker, old = env
    opened = []
    real = H.make_backup

    def backup(p):
        opened.append(_fake_blender_process(pathlib.Path(plan["blender"]).parent / "window", 30))
        return real(p)
    monkeypatch.setattr(H, "make_backup", backup)
    plan["wait_seconds"] = 0.5
    try:
        assert not H.run(plan)
    finally:
        for p in opened:
            p.kill()
            p.wait()
    assert "still open" in _status(plan)["message"] and not (tmp_path / "fake.log").exists()
    assert _content(plan["ext_dir"]) == old and _wait_for(marker)
    assert not list((tmp_path / "cfg" / H.BACKUP_DIR).glob("*"))


def test_a_program_that_cannot_be_started_gives_way_to_blenders_own(env, tmp_path):
    plan, marker, _old = env
    plan["restart"][0] = str(tmp_path / "Fresing Render.exe")              # gone, or blocked by Windows
    plan["blender_was"], plan["blender"] = plan["blender"], sys.executable
    assert H.restart(plan) and _wait_for(marker)
    assert "could not be started" in pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------- the independent check's findings

def _like_blender(plan, starts: bool):
    """Blender's installer as measured with 5.2.3: it switches the new version on only when the old one was on. A new
    version that does not start: exit code 1 with the files already in place; installed over itself: exit code 0."""
    import zipfile
    ext, tries = pathlib.Path(plan["ext_dir"]), []

    def run(plan, cmd, cwd, seconds):
        over_old = H.installed_version(str(ext)) == "0.2.14"
        tries.append(over_old)
        shutil.rmtree(ext, ignore_errors=True)
        with zipfile.ZipFile(plan["zip"]) as zf:
            zf.extractall(ext)
        if starts or not over_old:
            return 0, 'STATUS Reinstalled "fresing_render"\n'
        return 1, f'STATUS Reinstalled "fresing_render"\nException in module register(): {ext}/__init__.py\nError: boom\n'
    return run, tries


def test_a_new_version_that_does_not_start_is_not_a_success(env, monkeypatch):
    plan, marker, old = env
    plan["retry_waits"] = [0.0, 0.0]
    run, tries = _like_blender(plan, starts=False)
    monkeypatch.setattr(H, "_run_limited", run)
    assert not H.run(plan)
    assert tries == [True, True, True]                             # every try is a real update of the old version
    st = _status(plan)
    assert _content(plan["ext_dir"]) == old and st["installed"] == "0.2.14" and "does not start on this PC" in st["message"]
    assert _wait_for(marker)


def test_what_blender_says_about_switching_on(tmp_path):
    ext = str(tmp_path / "user_default" / "fresing_render")
    done, line = '  STATUS Reinstalled "fresing_render"\n', "Exception in module register(): "
    assert H.not_switched_on(f"{done}  {line}{ext}/__init__.py\n", ext)
    assert not H.not_switched_on(f"{done}{line}{tmp_path}/user_default/other_tool/__init__.py\n", ext)
    assert not H.not_switched_on(f"{done}{line}{ext}_more/__init__.py\n", ext) and not H.not_switched_on("", ext)
    # the old version's own trouble, before the install: the update that repairs it must go in
    assert not H.not_switched_on(f"{line}{ext}/__init__.py\n{done}", ext)


@pytest.mark.parametrize("text, ok", [('STATUS Reinstalled "fresing_render"\n', True), ("", False),
                                      ('STATUS Reinstalled "fresing_render"\nError: boom\n', False)])
def test_blender_that_crashes_while_it_closes(env, monkeypatch, text, ok):
    """Another add-on or a driver that ends Blender with a code of its own after the install was done: the update counts
    when Blender said "installed" and nothing else, else the old version is back."""
    plan, _marker, old = env
    run, _tries = _like_blender(plan, starts=True)
    monkeypatch.setattr(H, "_run_limited", lambda *a: (run(*a) and 11, text))
    assert H.run(plan) is ok
    assert _status(plan)["installed"] == ("0.2.15" if ok else "0.2.14")
    assert ok or _content(plan["ext_dir"]) == old


@linux
def test_an_installer_that_takes_too_long_is_ended_with_its_children(env, tmp_path):
    """Blender's second program (its Python, which unpacks and swaps) holds the output open and would go on."""
    plan, marker, old = env
    lock = pathlib.Path(plan["ext_dir"]).parent / ".blender_ext" / "index.lock"
    late = tmp_path / "late.txt"
    pathlib.Path(plan["blender"]).write_text(f"""#!{sys.executable}
import os, subprocess, sys, time
os.makedirs({str(lock.parent)!r}, exist_ok=True)
open({str(lock)!r}, "w").write({str(tmp_path)!r})
open({str(tmp_path / 'tries.txt')!r}, "a").write("x")
subprocess.Popen([sys.executable, "-c", "import time; time.sleep(3); open({str(late)!r}, 'w').write('swapped')"])
print("unpacking", flush=True)
time.sleep(60)
""", encoding="utf-8")
    plan.update(install_seconds=1.0, retry_waits=[0.0, 0.0])
    t0 = time.time()
    assert not H.run(plan)
    assert time.time() - t0 < 10 and (tmp_path / "tries.txt").read_text() == "x"      # not tried again
    st = _status(plan)
    assert "had not finished after" in st["message"] and _content(plan["ext_dir"]) == old
    assert not lock.exists() and "unpacking" in pathlib.Path(plan["log_file"]).read_text(encoding="utf-8")
    assert _wait_for(marker)
    time.sleep(3.0)
    assert not late.exists()                                       # nobody swaps files behind the app's back


def test_a_lock_left_by_a_killed_installer_goes_a_fresh_one_stays(env):
    plan, _marker, _old = env
    lock = pathlib.Path(plan["ext_dir"]).parent / ".blender_ext" / "index.lock"
    lock.parent.mkdir()
    lock.write_text("x")
    H.drop_lock(plan)
    assert lock.exists()
    os.utime(lock, (time.time() - 300, time.time() - 300))
    assert H.run(plan) and not lock.exists()


def test_a_second_helper_leaves_the_first_alone(env, tmp_path, monkeypatch):
    plan, marker, old = env
    busy = tmp_path / "cfg" / H.BUSY_FILE
    first = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        text = json.dumps({"pid": first.pid, "to": "0.2.15", "started": time.time(), "exe": sys.executable})
        busy.write_text(text)
        backup = tmp_path / "cfg" / H.BACKUP_DIR / "fresing_render"
        backup.mkdir(parents=True)
        (backup / "first").write_text("the first helper's")
        assert not H.run(plan)
        assert busy.read_text() == text and (backup / "first").exists() and _content(plan["ext_dir"]) == old
        assert not (tmp_path / "fake.log").exists() and not marker.exists()          # the first one starts the app
    finally:
        first.kill()
        first.wait()
    assert H.run(plan) and not busy.exists()                       # its note is left over now: no hindrance


def test_a_helper_note_is_never_seen_half_written(env, tmp_path, monkeypatch):
    """A note that cannot be read is not "nobody": it is looked at again until its words are there."""
    plan, _marker, _old = env
    busy = tmp_path / "cfg" / H.BUSY_FILE
    first = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    naps = []

    def nap(_seconds):
        naps.append(1)
        busy.write_text(json.dumps({"pid": first.pid, "to": "0.2.15", "started": time.time(), "exe": sys.executable}))
    try:
        busy.write_text("")
        with monkeypatch.context() as m:
            m.setattr(H.time, "sleep", nap)
            assert H.mark_busy(plan, True) is False and naps == [1] and str(first.pid) in busy.read_text()
        assert "_busy" not in plan                                 # so an error here never deletes the other's note
    finally:
        first.kill()
        first.wait()
    assert H.mark_busy(plan, True) and json.loads(busy.read_text())["pid"] == os.getpid()
    assert [p.name for p in busy.parent.glob("installing*")] == [H.BUSY_FILE]


def test_the_note_that_cannot_be_deleted_says_nobody_installs(env, tmp_path, monkeypatch):
    plan, _marker, _old = env
    busy, real = str(tmp_path / "cfg" / H.BUSY_FILE), os.remove
    monkeypatch.setattr(H.time, "sleep", lambda s: None)
    monkeypatch.setattr(H.os, "remove", lambda p: (_ for _ in ()).throw(HELD()) if str(p) == busy else real(p))
    assert H.run(plan)
    assert open(busy).read() == "{}" and H.busy_helper(busy) is None


def _failed_put_back(plan, monkeypatch):
    """An update whose old version cannot go back: half of the new files stay in place."""
    ext = pathlib.Path(plan["ext_dir"])
    with monkeypatch.context() as m:
        def half(p):
            (ext / "old_only.py").unlink(missing_ok=True)
            (ext / "new_only.py").write_text("new")
            return False, "a file is in use"
        m.setattr(H, "run_install", half)
        m.setattr(H, "_swap_back", lambda *a, **k: (_ for _ in ()).throw(HELD()))
        assert not H.run(dict(plan))


def test_a_mixed_version_is_never_called_working(env, monkeypatch):
    plan, _marker, _old = env
    _failed_put_back(plan, monkeypatch)
    st, v = _status(plan), _window(plan)
    assert st["whole"] is False and st["installed"] == "0.2.14" and "could not be put back" in st["message"]
    assert "Install.bat" in v["sub"] and "still works" not in v["sub"]


def test_the_next_update_first_puts_the_kept_copy_back(env, tmp_path, monkeypatch):
    """The mixed files still say 0.2.14: the next update used to throw the good copy away and keep the mix."""
    plan, _marker, old = env
    _failed_put_back(plan, monkeypatch)
    assert _content(plan["ext_dir"]) != old
    monkeypatch.setenv("FAKE_BLENDER_FAIL", "1")                   # and this one fails too
    assert not H.run(dict(plan))
    assert _content(plan["ext_dir"]) == old and "whole" not in _status(plan)
    assert not (tmp_path / "cfg" / H.BACKUP_DIR / H.NOT_PUT_BACK).exists()
    monkeypatch.delenv("FAKE_BLENDER_FAIL")
    _failed_put_back(plan, monkeypatch)
    assert H.run(plan) and _status(plan)["installed"] == "0.2.15"


@pytest.mark.parametrize("note", ["a file has gone since", "cut short by a full disk"])
def test_the_kept_copy_is_used_all_the_same(env, tmp_path, monkeypatch, note):
    plan, _marker, old = env
    _failed_put_back(plan, monkeypatch)
    if note == "a file has gone since":
        os.remove(os.path.join(plan["ext_dir"], "new_only.py"))
    else:
        (tmp_path / "cfg" / H.BACKUP_DIR / H.NOT_PUT_BACK).write_text('{"backup": "')
    monkeypatch.setenv("FAKE_BLENDER_FAIL", "1")
    assert not H.run(dict(plan))
    assert _content(plan["ext_dir"]) == old and "whole" not in _status(plan)


@pytest.mark.parametrize("note", ["whole", ""])
def test_a_kept_copy_never_goes_over_what_install_bat_put_there(env, tmp_path, monkeypatch, note):
    plan, _marker, _old = env
    _failed_put_back(plan, monkeypatch)
    ext = pathlib.Path(plan["ext_dir"])
    shutil.rmtree(ext)
    ext.mkdir()
    (ext / "blender_manifest.toml").write_text('version = "0.2.20"\n', encoding="utf-8")
    fresh = _content(ext)
    if not note:
        (tmp_path / "cfg" / H.BACKUP_DIR / H.NOT_PUT_BACK).write_text("")
    monkeypatch.setenv("FAKE_BLENDER_FAIL", "1")
    assert not H.run(plan)
    assert _content(ext) == fresh and not (tmp_path / "cfg" / H.BACKUP_DIR / H.NOT_PUT_BACK).exists()


def test_a_backup_on_another_disk_is_copied_whole_before_anything_is_touched(env, tmp_path, monkeypatch):
    plan, _marker, _old = env
    ext = pathlib.Path(plan["ext_dir"])
    assert H.make_backup(plan)
    (ext / "new_only.py").write_text("new")
    now = _content(ext)
    monkeypatch.setattr(H, "_same_disk", lambda a, b: False)

    def half(src, dst, **kw):
        os.makedirs(dst)
        (pathlib.Path(dst) / "blender_manifest.toml").write_text('version = "0.2.14"')
        raise FULL()
    with monkeypatch.context() as m:
        m.setattr(H.shutil, "copytree", half)
        assert not H.restore_backup(plan, plan["_backup"])
    assert _content(ext) == now and sorted(p.name for p in ext.parent.iterdir()) == ["fresing_render"]
    assert H.restore_backup(plan, plan["_backup"])
    assert "new_only.py" not in _content(ext) and sorted(p.name for p in ext.parent.iterdir()) == ["fresing_render"]


# ---------------------------------------------------------------------------------------- every step fails once

class _Faults:
    """Counts the helper's calls that can fail and raises at call number ``at``."""

    def __init__(self, monkeypatch, at: int, error, own: str):
        self.n, self.at, self.error, self.own, self.what = 0, at, error, own, ""
        for mod, names in ((H.os, ("replace", "remove", "makedirs", "listdir", "walk")),
                           (H.shutil, ("copytree", "rmtree")), (H.subprocess, ("run", "Popen")),
                           (H.hashlib, ("sha256",)), (H.json, ("dump",))):
            for name in names:
                monkeypatch.setattr(mod, name, self.wrap(getattr(mod, name), name))
        monkeypatch.setattr(builtins, "open", self.wrap(open, "open"))

    def wrap(self, real, name):
        def call(*a, **kw):
            f = sys._getframe(1)
            if f.f_code.co_filename == H.__file__ and f.f_code.co_name != "_log":
                self.n += 1
                if self.n == self.at:
                    self.what = f"{name} in {f.f_code.co_name}, line {f.f_lineno}"
                    raise self.error()
            return real(*a, **kw)
        return call


FULL = lambda: OSError(errno.ENOSPC, "No space left on device")                # noqa: E731
HELD = lambda: PermissionError(errno.EACCES, "used by another process", "x")   # noqa: E731
CRASH = lambda: RuntimeError("something nobody thought of")                     # noqa: E731


@pytest.mark.parametrize("scene", ["good", "wrong version", "swap fails"])
@pytest.mark.parametrize("error", [FULL, HELD, CRASH], ids=["disk full", "file held", "a crash"])
def test_every_step_fails_once(env, tmp_path, monkeypatch, scene, error):
    plan, marker, old = env
    monkeypatch.setattr(H, "_start_beat", lambda plan: None)              # (its thread would count as steps too)
    if scene == "wrong version":
        plan["expected_version"] = "0.2.16"
    if scene == "swap fails":
        monkeypatch.setenv("FAKE_BLENDER_BREAK", "1")
    # the installer's result without a program of its own (~50 runs a case): what the stand-in Blender does
    ext, tdir, keep = pathlib.Path(plan["ext_dir"]), pathlib.Path(plan["template_dir"]), tmp_path / "keep"
    shutil.copytree(ext, keep / "ext")
    zip_bytes = pathlib.Path(plan["zip"]).read_bytes()
    monkeypatch.setattr(H.time, "sleep", lambda s: None)
    new = None
    k, steps = 0, []
    while True:
        k += 1
        for d in (ext, tdir, tmp_path / "cfg"):
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(keep / "ext", ext)
        tdir.mkdir()
        for name, data in OLD_LAYOUT.items():
            (tdir / name).write_bytes(data)
        pathlib.Path(plan["zip"]).write_bytes(zip_bytes)
        W.write(plan["progress_file"], stage="closing", to=plan["expected_version"], **{"from": "0.2.14"})
        plan_file = tmp_path / "plan.json"
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        started = []
        with monkeypatch.context() as m:
            class App:
                """A started program: the installer, or the app opened again."""
                pid = 0

                def __init__(self, cmd, **kw):
                    if "install-file" not in cmd:
                        started.append(cmd)
                        return
                    import zipfile
                    shutil.rmtree(ext, ignore_errors=True)
                    if scene != "swap fails":
                        with zipfile.ZipFile(plan["zip"]) as zf:
                            zf.extractall(ext)

                def wait(self, timeout=None):
                    return 1 if scene == "swap fails" else 0
            m.setattr(H.subprocess, "Popen", App)
            faults = _Faults(m, k, error, H.__file__)
            H.main([str(plan_file)])
        step = f"{scene}, step {k}: {faults.what}"
        got, layout = _content(ext), _content(tdir)
        if new is None and scene == "good" and got != old:
            new = got
        # the app starts, once, with the whole old or the whole new version – and never with the wrong one
        assert len(started) == 1, step
        assert got == old or (scene == "good" and got == new and "blender_manifest.toml" in got), step
        assert layout == OLD_LAYOUT or (got == new and layout == NEW_LAYOUT), step
        version = H.installed_version(str(ext))
        # what it says fits what is there (the note or the window's file itself may be what failed: then the other)
        st = _status(plan) if os.path.isfile(plan["status_file"]) else None
        p = W.read(plan["progress_file"]) or {}
        assert st is not None or p.get("installed") == version or p.get("changed") is False, step
        if st is not None:
            assert st["installed"] == version and st["ok"] == (got != old), f"{step}: {st}"
        if got != old:
            assert layout == NEW_LAYOUT or (st or p).get("note"), step
        if p.get("stage") == "failed":
            assert "0.2.14 still works" in W.view(p, time.time(), time.time())["sub"], step
        if not faults.what:
            break
        steps.append(faults.what)
    assert len(steps) > 25, steps                                        # every one of them was tried


@pytest.mark.parametrize("scene", ["wrong version", "swap fails"])
def test_a_disk_that_fills_up_during_the_install(env, monkeypatch, scene):
    """The backup is made, then there is no byte left: putting back is a rename and needs none."""
    plan, marker, old = env
    real_install, real_open = H.run_install, open
    if scene == "wrong version":
        plan["expected_version"] = "0.2.16"
    else:
        monkeypatch.setenv("FAKE_BLENDER_BREAK", "1")

    def full(path, mode="r", *a, **kw):
        if "r" not in mode and sys._getframe(1).f_code.co_filename == H.__file__:
            raise FULL()
        return real_open(path, mode, *a, **kw)

    def install(p):
        out = real_install(p)
        monkeypatch.setattr(builtins, "open", full)
        monkeypatch.setattr(H.shutil, "copytree", lambda *a, **k: (_ for _ in ()).throw(FULL()))
        return out
    monkeypatch.setattr(H, "run_install", install)
    assert not H.run(plan)
    monkeypatch.setattr(builtins, "open", real_open)
    assert _content(plan["ext_dir"]) == old and _content(plan["template_dir"]) == OLD_LAYOUT and _wait_for(marker)


# ---------------------------------------------------------------------------------------- the update address

@pytest.mark.parametrize("raw", ["{", "", '{"url": ', "null", "[]", "{}", '{"url": ""}', '{"url": null}', b"\xff\xfe\x00{"])
def test_a_set_address_that_cannot_be_read_never_becomes_github(tmp_path, monkeypatch, raw):
    folder = tmp_path / "Fresing Render é"
    folder.mkdir()
    file = folder / U.URL_FILE
    file.write_bytes(raw if isinstance(raw, bytes) else raw.encode())
    url, source = U.index_url_from(str(folder), env={})
    assert url == "" and source == str(file)

    def never(*a, **k):
        raise AssertionError("the network was asked")
    monkeypatch.setattr(U.urllib.request, "urlopen", never)
    res = U.check(url, "0.2.14")
    assert res["state"] == "error" and res["message"] == U.ADDRESS_UNREADABLE and "\n" not in res["message"]
    # the pack's check takes the same address: the same line, no other place
    with pytest.raises(U.AddressError):
        U.fetch_json(U.sibling_url(url, "assets.json"))


def test_an_address_without_permission_or_a_folder_in_its_place(tmp_path, monkeypatch):
    file = tmp_path / U.URL_FILE
    file.mkdir()
    assert U.index_url_from(str(tmp_path), env={}) == ("", str(file))
    file.rmdir()
    assert U.index_url_from(str(tmp_path), env={}) == (U.DEFAULT_INDEX_URL, "GitHub")      # none was set
    file.write_text('{"url": "//srv/x/index.json"}', encoding="utf-8")
    real = open

    def denied(path, *a, **k):
        if str(path) == str(file):
            raise PermissionError(13, "Permission denied", str(path))
        return real(path, *a, **k)
    monkeypatch.setattr(builtins, "open", denied)
    assert U.index_url_from(str(tmp_path), env={}) == ("", str(file))


# ---------------------------------------------------------------------------------------- online access

@pytest.fixture()
def server(tmp_path):
    """A web server on this machine that writes down every request."""
    asked = []
    folder = tmp_path / "web"
    folder.mkdir()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(folder), **k)

        def do_GET(self):
            asked.append(self.path)
            super().do_GET()

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    old = {k: os.environ.pop(k, None) for k in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy")}
    yield folder, f"http://127.0.0.1:{srv.server_port}", asked
    srv.shutdown()
    for k, v in old.items():
        if v is not None:
            os.environ[k] = v


def test_nothing_is_asked_when_online_access_is_off(server, tmp_path):
    folder, url, asked = server
    (folder / "x.zip").write_bytes(b"x" * 3_000_000)
    with pytest.raises(U.OfflineError, match="online access is off"):
        U.download(url + "/x.zip", str(tmp_path / "dl" / "x.zip"), allowed=lambda: False)
    assert U.check(url + "/index.json", "0.2.14", allowed=lambda: False)["state"] == "off"
    assert not asked and not (tmp_path / "dl").exists()
    # switched off while it downloads: it stops, nothing stays
    answers = iter([True, True, True, False])
    with pytest.raises(U.OfflineError):
        U.download(url + "/x.zip", str(tmp_path / "dl" / "x.zip"), allowed=lambda: next(answers))
    assert not list((tmp_path / "dl").iterdir())


def test_switched_off_between_the_list_and_whats_new(server):
    folder, url, asked = server
    item = {"id": "fresing_render", "version": "9.9.9", "platforms": [U.platform_tag()], "archive_url": "./x.zip",
            "archive_size": 1, "archive_hash": "sha256:" + "0" * 64}
    (folder / "index.json").write_text(json.dumps({"data": [item]}), encoding="utf-8")
    answers = iter([True, False])
    res = U.check(url + "/index.json", "0.2.14", allowed=lambda: next(answers))
    assert res["state"] == "available" and res["changes"] == [] and asked == ["/index.json"]


def test_0973_a_redirect_is_asked_too(server, tmp_path, monkeypatch):
    """GitHub answers with two redirects: each is a request of its own, none after online access was switched off."""
    folder, url, asked = server
    (folder / "x.zip").write_bytes(b"x" * 10)
    (folder / "x.json").write_text("{}", encoding="utf-8")
    on = {"online": True}
    handler = http.server.SimpleHTTPRequestHandler
    real = handler.send_head

    def send_head(self):
        if self.path.startswith("/go/"):
            on["online"] = on["stay"]
            self.send_response(302)
            self.send_header("Location", self.path[3:])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        return real(self)
    monkeypatch.setattr(handler, "send_head", send_head)
    for stay in (True, False):
        on.update(online=True, stay=stay)
        asked.clear()

        def ask():
            return on["online"]
        for name, call in (("x.json", lambda: U.fetch_json(url + "/go/x.json", allowed=ask)),
                           ("x.zip", lambda: U.download(url + "/go/x.zip", str(tmp_path / "dl" / "x.zip"), allowed=ask))):
            on["online"] = True
            asked.clear()
            if stay:
                call()
                assert asked == ["/go/" + name, "/" + name]
            else:
                with pytest.raises(U.OfflineError):
                    call()
                assert asked == ["/go/" + name]
    assert not [p for p in (tmp_path / "dl").iterdir() if p.name != "x.zip"]


# ---------------------------------------------------------------------------------------- two downloads at once

def test_two_processes_download_the_same_file(tmp_path):
    """The review: the second one took the first one's part file away. Each has a name of its own; clearing up leaves a
    running one's files alone."""
    src = tmp_path / "src.zip"
    src.write_bytes(os.urandom(3_000_000))
    folder = tmp_path / "dl"
    code = ("import os, sys, time; sys.path.insert(0, sys.argv[1])\n"
            "from fresing_render.core import updates as U\n"
            "folder = sys.argv[3]; os.makedirs(folder, exist_ok=True); U.clear_downloads(folder)\n"
            "same = os.path.join(folder, 'x.zip')\n"
            "def slow(d, t):\n"
            "    open(os.path.join(folder, 'at-%s-%d' % (sys.argv[4], d)), 'w').close()\n"
            "    end = time.time() + 20\n"
            "    while time.time() < end and not os.path.exists(os.path.join(folder, 'at-%s-1048576' % sys.argv[5])):\n"
            "        time.sleep(0.02)\n"
            "U.download(sys.argv[2], same, progress=slow)\n"
            "own = os.path.join(folder, U.own_name('y.zip')); U.download(sys.argv[2], own); print(own)\n")
    root = str(pathlib.Path(__file__).resolve().parents[1])
    procs = [subprocess.Popen([sys.executable, "-c", code, root, str(src), str(folder), a, b], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) for a, b in (("one", "two"), ("two", "one"))]
    outs = [p.communicate(timeout=60) for p in procs]
    assert [p.returncode for p in procs] == [0, 0], outs
    names = {o[0].strip() for o in outs}
    assert len(names) == 2 and all(pathlib.Path(n).read_bytes() == src.read_bytes() for n in names)
    assert (folder / "x.zip").read_bytes() == src.read_bytes() and not list(folder.glob("*.part"))


def test_clearing_downloads(tmp_path):
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        mine, theirs = tmp_path / U.own_name("a.zip"), tmp_path / f"p{other.pid}-a.zip.part"
        ages = tmp_path / f"p{other.pid}-old.zip"
        for f in (mine, theirs, ages, tmp_path / "fresing_render-0.2.1.zip", tmp_path / "status.json"):
            f.write_bytes(b"x")
        long_ago = time.time() - 2 * 86400
        os.utime(ages, (long_ago, long_ago))
        U.clear_downloads(str(tmp_path))
        assert sorted(p.name for p in tmp_path.iterdir()) == sorted([theirs.name, "status.json"])
    finally:
        other.kill()
        other.wait()
    U.clear_downloads(str(tmp_path))
    assert [p.name for p in tmp_path.iterdir()] == ["status.json"]
