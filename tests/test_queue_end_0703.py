"""Task 0703 (review 0668 H1 – H5): the render queue's end – sleep / shut down – is safe.

- H1: Blender does not answer Windows' "may I close?" (no WM_QUERYENDSESSION in Blender 5.2.3), so ``shutdown /s`` would
  close an open Fresing window with unsaved work without a question. Every open window keeps a note (unsaved work, a long
  job) beside the PC queue's file and the renderer asks it before it shuts down – and once more right before Windows is
  asked;
- H2: jobs still waiting in the PC queue (the night's, for a later start) keep the PC on;
- H3: one job started by itself (Render animation, Time test, Current view) and a run of Time tests never sleep or shut
  down, whatever the standard in Settings says;
- H4: a failed job keeps the PC on (the guide always said so);
- H5: a long job in an open window (an F12 render, a Web 3D export …) keeps the PC on before sleep and shut-down.

Before 0703, ``tasks/0668/H_outputs/test_h_0567_when_done.py`` proved H2 – H4 ("shutdown" every time) and the words
promised "a program with unsaved work asks first".
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render import queue_runner  # noqa: E402
from fresing_render.blender import queue  # noqa: E402
from fresing_render.core import queue_store as qs  # noqa: E402
from fresing_render.core import render_pace as RP  # noqa: E402

ALIVE = lambda pid: True  # noqa: E731
GONE = lambda pid: False  # noqa: E731


def _note(folder, pid=4242, dirty=False, busy="", project="/p/crane.blend", age=0.0):
    assert RP.write_app_note(str(folder), pid, dirty, busy, project, now=time.time() - age)


# ---------------------------------------------------------------------------------------------------------------------
# the windows' notes (core)
# ---------------------------------------------------------------------------------------------------------------------

def test_unsaved_work_keeps_the_pc_on_before_a_shut_down_only(tmp_path):
    _note(tmp_path, dirty=True)
    why = RP.open_apps_keep_on(str(tmp_path), "shutdown", ALIVE)
    assert why == "an open Fresing Render window has unsaved work ('crane.blend')"
    assert RP.open_apps_keep_on(str(tmp_path), "sleep", ALIVE) == ""          # sleep keeps the work in memory
    _note(tmp_path, pid=4243, dirty=True, project="")
    assert "a project not saved yet" in RP.open_apps_keep_on(str(tmp_path), "shutdown",
                                                               lambda pid: pid == 4243)


def test_a_clean_window_lets_it_shut_down_and_a_closed_ones_note_goes(tmp_path):
    _note(tmp_path, pid=11, dirty=False)
    assert RP.open_apps_keep_on(str(tmp_path), "shutdown", ALIVE) == ""
    _note(tmp_path, pid=12, dirty=True)
    assert RP.open_apps_keep_on(str(tmp_path), "shutdown", lambda pid: pid == 11) == ""   # 12 crashed / closed
    assert sorted(os.listdir(tmp_path)) == ["app_11.json"]
    assert RP.open_apps_keep_on(str(tmp_path / "none"), "shutdown", ALIVE) == ""          # no window ever wrote


def test_a_long_job_keeps_the_pc_on_before_sleep_and_shut_down(tmp_path):
    _note(tmp_path, busy="Web 3D export")
    for what in ("sleep", "shutdown"):
        assert RP.open_apps_keep_on(str(tmp_path), what, ALIVE) == \
            "an open Fresing Render window is busy: Web 3D export"


def test_a_window_that_does_not_answer_keeps_it_on(tmp_path):
    _note(tmp_path, age=RP.APP_STALE + 5)
    assert "does not answer" in RP.open_apps_keep_on(str(tmp_path), "sleep", ALIVE)
    (tmp_path / "app_99.json").write_text("{ half a no")                           # cannot be read
    os.remove(tmp_path / "app_4242.json")
    why = RP.open_apps_keep_on(str(tmp_path), "shutdown", ALIVE, pause=lambda s: None)
    assert "could not be asked" in why


def test_the_warning_ends_when_unsaved_work_comes_during_it():
    """The window was clean at the queue's end; a change during the 2-minute warning keeps the PC on."""
    t = {"now": 1000.0}
    ran = []

    def sleep(s):
        t["now"] += s
    got = RP.end_queue("shutdown", lambda: False, log=lambda s: None, clock=lambda: t["now"], sleep=sleep,
                       windows=True, run=lambda cmd: ran.append(cmd) or True,
                       keep_on=lambda: "unsaved" if t["now"] > 1060 else "")
    assert got == "kept on" and not ran
    # and right before Windows is asked (the last second)
    t["now"] = 1000.0
    got = RP.end_queue("shutdown", lambda: False, log=lambda s: None, clock=lambda: t["now"], sleep=sleep,
                       windows=True, run=lambda cmd: ran.append(cmd) or True,
                       keep_on=lambda: "unsaved" if t["now"] >= 1120 else "")
    assert got == "kept on" and not ran
    t["now"] = 1000.0
    got = RP.end_queue("shutdown", lambda: False, log=lambda s: None, clock=lambda: t["now"], sleep=sleep,
                       windows=True, run=lambda cmd: ran.append(cmd) or True, keep_on=lambda: "")
    assert got == "shutdown" and len(ran) == 1


def test_the_words_no_longer_promise_what_blender_cannot_do():
    from fresing_render.blender import render_pace
    tip = dict((k, d) for k, _n, d in render_pace._WHEN)["shutdown"]
    for text in (RP.shutdown_text(), tip):
        # main said "a program with unsaved work asks first and keeps the PC on": Blender never asks (0668 H 1)
        assert "asks first" not in text and "a program with unsaved work" not in text.lower()
        assert "Never forced" not in text
    assert "Fresing Render window with unsaved work" in tip
    assert len(RP.shutdown_text()) < 512                                   # shutdown /c takes at most 512 characters


# ---------------------------------------------------------------------------------------------------------------------
# the renderer's decision (queue_runner)
# ---------------------------------------------------------------------------------------------------------------------

def _store(tmp_path, change):
    store = str(tmp_path / "store" / "queue.json")
    os.makedirs(os.path.dirname(store), exist_ok=True)
    qs.edit(store, change)
    return store


def test_a_failed_job_keeps_the_pc_on(tmp_path):
    """0668 H4 (was "shutdown")."""
    store = _store(tmp_path, lambda d: d.update(run={"pid": os.getpid()}))
    status = {"jobs": {"a": {"status": "DONE"}, "b": {"status": "FAILED", "message": "Out of memory"}}}
    assert queue_runner._when_done({"when_done": "shutdown", "store": store}, qs, status, lambda: False) == "nothing"


def test_jobs_still_waiting_for_a_later_start_keep_the_pc_on(tmp_path):
    """0668 H2 (was "shutdown"): a Render animation started while the night's jobs wait."""
    def change(d):
        qs.add(d, {"id": "film", "status": "DONE", "project": "/p/a.blend"})
        qs.add(d, {"id": "night1", "status": "WAITING", "project": "/p/a.blend"})
        d["run"] = {"pid": os.getpid()}
    store = _store(tmp_path, change)
    q = {"when_done": "shutdown", "store": store, "jobs": [{"id": "film", "kind": "ANIMATION"}]}
    assert queue_runner._when_done(q, qs, {"jobs": {"film": {"status": "DONE"}}}, lambda: False) == "nothing"
    # yesterday's stopped job is not waiting for anything: it does not keep the PC on
    qs.edit(store, lambda d: qs.update(d, "night1", status="STOPPED"))
    assert queue_runner._when_done(q, qs, {"jobs": {"film": {"status": "DONE"}}}, lambda: False) == "shutdown"


def test_one_job_alone_or_a_time_test_never_ends_with_sleep_or_shut_down(tmp_path):
    """0668 H3 (was "shutdown"): the Settings standard 'Shut down' is meant for the night queue."""
    store = _store(tmp_path, lambda d: d.update(run={"pid": os.getpid()}, when_done="shutdown"))
    done = {"jobs": {"t": {"status": "DONE"}}}
    test = {"when_done": "shutdown", "store": store, "jobs": [{"id": "t", "kind": "TEST"}]}
    assert queue_runner._when_done(test, qs, done, lambda: False) == "nothing"
    alone = {"when_done": "shutdown", "store": store, "jobs": [{"id": "t", "kind": "ANIMATION"}], "alone": True}
    assert queue_runner._when_done(alone, qs, done, lambda: False) == "nothing"
    whole = {"when_done": "shutdown", "store": store, "jobs": [{"id": "t", "kind": "ANIMATION"}]}
    assert queue_runner._when_done(whole, qs, done, lambda: False) == "shutdown"


def test_without_the_windows_folder_a_shut_down_is_never_risked(tmp_path):
    assert "could not be checked" in queue_runner._keep_on({}, "shutdown", ALIVE)
    assert queue_runner._keep_on({}, "sleep", ALIVE) == ""
    folder = tmp_path / RP.OPEN_APPS
    _note(folder, dirty=True)
    store = str(tmp_path / "queue.json")
    assert "unsaved work" in queue_runner._keep_on({"store": store}, "shutdown", ALIVE)   # beside the store
    assert queue_runner._keep_on({"store": store}, "shutdown", GONE) == ""


def test_the_window_that_started_the_queue_must_have_answered(tmp_path):
    """Independent review of 0703 (2): a window whose notes could not be written (a blocked folder, a start that
    failed) left no note – that must not read as "no window open"."""
    folder = str(tmp_path / RP.OPEN_APPS)
    why = RP.open_apps_keep_on(folder, "shutdown", ALIVE, expect=(4242,))
    assert why == "the Fresing Render window that started the queue could not be asked whether it has unsaved work"
    assert RP.open_apps_keep_on(folder, "sleep", ALIVE, expect=(4242,)) == ""
    assert RP.open_apps_keep_on(folder, "shutdown", GONE, expect=(4242,)) == ""          # it was closed: fine
    _note(folder, pid=4242)
    assert RP.open_apps_keep_on(folder, "shutdown", ALIVE, expect=(4242,)) == ""          # it answered: clean
    app = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])     # a running window, no note
    try:
        q = {"apps_dir": str(tmp_path / "other"), "app_pid": app.pid}
        assert "started the queue" in queue_runner._keep_on(q, "shutdown")
    finally:
        app.kill()
        app.wait()
    assert queue_runner._keep_on(q, "shutdown") == ""                                    # closed: nothing kept


def test_an_old_note_or_a_broken_time_keeps_it_on(tmp_path):
    """Review (1): a window blocked by a long Build writes nothing – its note goes stale within a minute."""
    assert RP.APP_STALE <= 60 and RP.APP_EVERY * 3 < RP.APP_STALE
    _note(tmp_path, age=RP.APP_STALE - 5)
    assert RP.open_apps_keep_on(str(tmp_path), "shutdown", ALIVE) == ""
    (tmp_path / "app_4242.json").write_text(json.dumps({"pid": 4242, "time": "soon", "dirty": False}))
    assert "could not be asked" in RP.open_apps_keep_on(str(tmp_path), "shutdown", ALIVE)


def test_a_queue_file_that_cannot_be_read_keeps_the_pc_on(tmp_path, monkeypatch):
    """Review (3): a busy or damaged PC queue file skipped the check for jobs still waiting."""
    store = _store(tmp_path, lambda d: d.update(run={"pid": os.getpid()}))

    def busy(path, wait=0):
        raise qs.Busy("busy")
    monkeypatch.setattr(qs, "read", busy)
    q = {"when_done": "shutdown", "store": store, "jobs": [{"id": "t", "kind": "STILL"}]}
    assert queue_runner._when_done(q, qs, {"jobs": {"t": {"status": "DONE"}}}, lambda: False) == "nothing"


def test_the_queue_names_the_window_that_started_it():
    assert queue.app_pid() == 0                     # a background Blender has no window and writes no note


def _runner(tmp_path, when, apps_dir):
    qdir = str(tmp_path / "q")
    os.makedirs(qdir)
    blend = str(tmp_path / "p.blend")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    q = {"blend": blend, "when_done": when, "apps_dir": apps_dir,
         "jobs": [{"id": "a", "kind": "STILL", "shot": "X", "animation": "", "camera": "", "quality": "draft",
                   "label": "Image: X", "out_dir": str(tmp_path)}]}
    with open(os.path.join(qdir, "queue.json"), "w") as fh:
        json.dump(q, fh)
    open(os.path.join(qdir, "skip_a"), "w").close()               # nothing to render: the queue ends at once
    env = dict(os.environ, PYTHONPATH=os.path.dirname(queue.PACKAGE_DIR))
    res = subprocess.run(queue.runner_command(qdir), env=env, cwd=qdir, timeout=120, capture_output=True, text=True)
    return queue.read_status(qdir), res.stdout


def test_the_renderer_asks_the_open_window_first(tmp_path):
    """End to end: a real renderer, this test's process as the open window with unsaved work."""
    folder = str(tmp_path / RP.OPEN_APPS)
    RP.write_app_note(folder, os.getpid(), True, "", "/p/crane.blend")
    st, out = _runner(tmp_path, "shutdown", folder)
    assert st["ending"]["result"] == "kept on", out
    assert st["ending"]["why"] == "an open Fresing Render window has unsaved work ('crane.blend')"
    RP.write_app_note(folder, os.getpid(), False, "", "/p/crane.blend")
    st, out = _runner(tmp_path / "b", "shutdown", folder)
    assert st["ending"]["result"] == "would shutdown", out


# ---------------------------------------------------------------------------------------------------------------------
# the window's side (blender/queue.py)
# ---------------------------------------------------------------------------------------------------------------------

def test_the_window_writes_its_note_and_takes_it_away(tmp_path, monkeypatch):
    store = str(tmp_path / "config" / "fresing_queue" / "queue.json")
    queue.use_store(store)
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        folder = queue.apps_dir()
        assert folder == os.path.join(os.path.dirname(store), RP.OPEN_APPS)
        assert queue.note_app(force=True)
        path = RP.app_note_path(folder, os.getpid())
        note = json.load(open(path))
        assert note["pid"] == os.getpid() and note["busy"] == ""
        assert queue.app_state() == (bpy.data.is_dirty, "", bpy.data.filepath)
        # unsaved work (Blender as a module never sets is_dirty: the app's undo steps do)
        monkeypatch.setattr(queue, "app_state", lambda: (True, "", "/p/crane.blend"))
        assert queue.note_app()                                    # changed: written at once
        assert json.load(open(path))["dirty"] is True
        assert not queue.note_app()                                # unchanged: not written again within a minute
        queue.drop_app()
        assert not os.path.exists(path)
    finally:
        queue.use_store("", pc=None)


@pytest.fixture()
def addon():
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_a_one_job_start_tells_the_renderer(tmp_path, monkeypatch, addon):
    """queue.start(only=…) (Render animation, Time test, Current view) writes ``alone``; Start queue does not."""
    seen = []

    class Proc:
        pid = 0

    def spawn(qdir, exe=None):
        seen.append(json.load(open(os.path.join(qdir, "queue.json"))))
        return Proc()
    monkeypatch.setattr(queue, "_spawn", spawn)
    monkeypatch.setattr(queue, "_RUNS", {})
    monkeypatch.setattr(queue, "sync", lambda scene: False)
    monkeypatch.setattr(queue, "ensure_polling", lambda: None)
    store = str(tmp_path / "config" / "fresing_queue" / "queue.json")
    queue.use_store(store)
    try:
        for only in ({"a"}, None):
            qs.edit(store, lambda d: (d.__setitem__("run", None), d.pop("starting", None),
                                      [qs.add(d, {"id": i, "status": "WAITING", "project": "/p/x.blend",
                                                  "kind": "STILL", "label": i})
                                       for i in ("a", "b") if qs.find(d, i) is None]))
            queue._start_pc(bpy.context, only)
        assert [w["alone"] for w in seen] == [True, False]
        assert [len(w["jobs"]) for w in seen] == [1, 2]
        assert all(w["apps_dir"] == queue.apps_dir() for w in seen)
    finally:
        queue.use_store("", pc=None)
