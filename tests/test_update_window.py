"""Task 0520 (owner's pick P9): the update's own window – what it says at each stage, the progress file the app and
the helper write, and the window program started as the app starts it (no Blender)."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import pytest

from fresing_render import update_helper
from fresing_render import update_window as W
from test_updates import FAKE_BLENDER, helper_env  # noqa: F401 - the helper's fixture (a fake Blender)

T0 = 1_000_000.0


def _v(p, now=T0 + 1, shown=T0):
    return W.view(p, now, shown)


def test_each_stage_says_what_happens():
    v = _v({"stage": "download", "to": "0.2.450", "done": 34e6, "total": 120e6, "t": T0})
    assert v["line"] == "Downloading Fresing Render 0.2.450 … 34 of 120 MB"
    assert abs(v["fraction"] - 34 / 120) < 1e-9 and not v["failed"] and v["close_in"] is None
    assert W.CLOSE_NOTE in v["sub"]
    assert _v({"stage": "saving", "t": T0})["line"] == "Saving your project …"
    assert "closes to install 0.2.450" in _v({"stage": "closing", "to": "0.2.450", "t": T0})["line"]
    assert "closes to install" in _v({"stage": "waiting", "to": "0.2.450", "t": T0})["line"]
    assert "other Fresing Render windows" in _v({"stage": "others", "t": T0})["line"]
    v = _v({"stage": "installing", "to": "0.2.450", "t": T0, "since": T0 - 30}, now=T0 + 1)
    assert v["line"] == "Installing 0.2.450 … (31 s)" and 0.3 < v["fraction"] < 0.5
    assert _v({"stage": "installing", "since": T0 - 900, "t": T0})["fraction"] == 0.95     # never full before it is
    v = _v({"stage": "starting", "to": "0.2.450", "t": T0})
    assert v["line"] == "Starting Fresing Render 0.2.450 again …" and v["close_in"] is None
    v = _v({"stage": "up", "to": "0.2.450", "running": "0.2.450", "t": T0}, now=T0 + 1)
    assert v["line"] == "Fresing Render 0.2.450 is open again." and abs(v["close_in"] - 2.0) < 1e-9
    assert _v({"stage": "cancelled", "t": T0})["close_in"] == 0.0
    assert _v(None)["line"] == "Getting the update ready …"


def test_a_failure_says_what_failed_and_that_the_old_version_works():
    p = {"stage": "failed", "message": "Blender's installer stopped with exit code 3", "from": "0.2.440",
         "to": "0.2.450", "t": T0}
    v = _v(p)
    assert v["failed"] and v["close_in"] is None                     # it stays until it is closed
    assert v["line"] == "The update did not work: Blender's installer stopped with exit code 3"
    assert v["sub"] == "The old version 0.2.440 still works – it opens again by itself."
    assert _v(dict(p, open_again=True))["sub"] == "The old version 0.2.440 still works – it is open again."
    assert _v(dict(p, changed=False))["sub"] == "Nothing was changed: 0.2.440 still works."
    assert _v(dict(p, t=T0 - 3600), now=T0)["failed"]                # a failure never goes stale


def test_no_news_for_minutes_says_so_instead_of_waiting_for_ever():
    for stage, words in (("download", "before anything was changed"), ("closing", "before anything was changed"),
                         ("installing", "has not answered"), ("starting", "did not open again by itself")):
        v = _v({"stage": stage, "to": "0.2.450", "from": "0.2.440", "t": T0}, now=T0 + W.STALE_SECONDS + 1)
        assert v["failed"] and words in v["line"], (stage, v)
        assert not _v({"stage": stage, "t": T0}, now=T0 + W.STALE_SECONDS - 1)["failed"]
    assert _v({"stage": "download", "t": T0}, now=T0 + W.MAX_SECONDS + 1, shown=T0)["close_in"] == 0.0


def test_progress_file_write_read_stage_and_up(tmp_path):
    path = str(tmp_path / "upd" / W.PROGRESS_FILE)
    assert W.read(path) is None and W.mark_up(path, "0.2.450") == ""
    assert W.write(path, stage="download", to="0.2.450", **{"from": "0.2.440"}, done=0, total=10)
    assert W.update(path, window_pid=1234)
    W.set_stage(path, "download", done=5, total=10)
    p = W.read(path)
    assert (p["stage"], p["done"], p["window_pid"], p["to"]) == ("download", 5, 1234, "0.2.450")
    W.set_stage(path, "closing")
    since = W.read(path)["since"]
    time.sleep(0.02)
    W.set_stage(path, "closing")
    assert W.read(path)["since"] == since                           # kept while the stage stays
    assert W.mark_up(path, "0.2.450") == "up"
    assert W.read(path)["stage"] == "up" and W.read(path)["running"] == "0.2.450"
    assert W.mark_up(path, "0.2.450") == ""                          # once
    W.set_stage(path, "failed", message="x")
    assert W.mark_up(path, "0.2.440") == "open_again"
    p = W.read(path)
    assert p["stage"] == "failed" and p["open_again"]
    W.set_stage(path, "download")
    assert W.mark_up(path, "0.2.440") == ""                          # a download the app itself runs: not its end
    assert not [n for n in os.listdir(os.path.dirname(path)) if n.endswith(".new")]
    (tmp_path / "bad.json").write_text("{half", encoding="utf-8")
    assert W.read(str(tmp_path / "bad.json")) is None
    assert not W.write("", stage="x")


def test_follow_closes_three_seconds_after_up(tmp_path):
    path = str(tmp_path / W.PROGRESS_FILE)
    clock = [time.time()]
    lines = []
    log = W.Log("")
    log_call = log.__call__
    follow = W.Follow(path, lambda text, once=True: (lines.append(text), log_call(text, once)), clock=lambda: clock[0])
    W.write(path, stage="installing", to="0.2.450", since=time.time())
    assert not follow.tick()["close"]
    W.write(path, stage="up", to="0.2.450")
    clock[0] = time.time()
    v = follow.tick()
    assert not v["close"]
    clock[0] += W.UP_CLOSE_SECONDS + 0.1
    assert follow.tick()["close"]
    assert any("Installing 0.2.450" in s for s in lines) and any("is open again" in s for s in lines)


def _stages(plan):
    return W.read(plan["progress_file"])


def test_the_helper_tells_the_window_each_stage(helper_env, tmp_path, monkeypatch):  # noqa: F811
    plan, marker = helper_env
    plan["progress_file"] = str(tmp_path / "cfg" / W.PROGRESS_FILE)
    W.write(plan["progress_file"], stage="closing", to="0.2.15", **{"from": "0.2.14"}, window_pid=99)
    seen = []
    real = update_helper.progress
    monkeypatch.setattr(update_helper, "progress", lambda pl, st, **kw: (seen.append(st), real(pl, st, **kw)))
    app = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(0.5)"])
    plan["wait_pid"] = app.pid
    assert update_helper.run(plan)
    app.wait()
    assert seen == ["waiting", "installing", "starting"]
    p = _stages(plan)
    assert p["stage"] == "starting" and p["installed"] == "0.2.15" and p["window_pid"] == 99
    assert "Starting Fresing Render 0.2.15 again" in W.view(p, time.time(), time.time())["line"]
    assert W.mark_up(plan["progress_file"], "0.2.15") == "up"         # what the app started again does


def test_the_helper_tells_the_window_what_failed(helper_env, tmp_path, monkeypatch):  # noqa: F811
    plan, marker = helper_env
    plan["progress_file"] = str(tmp_path / "cfg" / W.PROGRESS_FILE)
    W.write(plan["progress_file"], stage="closing", to="0.2.15", **{"from": "0.2.14"})
    monkeypatch.setenv("FAKE_BLENDER_FAIL", "1")
    plan["retry_waits"] = [0.1]
    assert not update_helper.run(plan)
    p = _stages(plan)
    v = W.view(p, time.time(), time.time())
    assert p["stage"] == "failed" and v["failed"] and "exit code 3" in v["line"]
    assert "0.2.14 still works" in v["sub"]


def test_the_helper_says_nothing_changed_when_the_app_stays_open(helper_env, tmp_path):  # noqa: F811
    plan, marker = helper_env
    plan["progress_file"] = str(tmp_path / "cfg" / W.PROGRESS_FILE)
    app = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        plan.update(wait_pid=app.pid, wait_seconds=0.5)
        assert not update_helper.run(plan)
    finally:
        app.kill()
        app.wait()
    v = W.view(_stages(plan), time.time(), time.time())
    assert "did not close" in v["line"] and v["sub"] == "Nothing was changed: 0.2.14 still works."


def test_a_plan_without_a_progress_file_writes_none(helper_env, tmp_path):  # noqa: F811
    plan, marker = helper_env                                        # an older app's plan
    assert update_helper.run(plan)
    assert not list(pathlib.Path(tmp_path).rglob(W.PROGRESS_FILE))


def test_the_window_program_runs_as_the_app_starts_it(tmp_path):
    """A copy outside the package, ``python -I -X utf8`` (as ``updates.start_window``): it ends with a line in the
    update's log – on Windows it shows its window (GitHub's Windows install checks that), here it says why not."""
    work = tmp_path / "upd é"
    work.mkdir()
    script = work / "update_window.py"
    shutil.copy2(W.__file__, script)
    progress, log = work / W.PROGRESS_FILE, work / "update.log"
    W.write(str(progress), stage="up", to="0.2.450", running="0.2.450", t=time.time() - 10)
    env = {k: v for k, v in os.environ.items() if k != "DISPLAY"}       # no screen: no window, never a hang
    proc = subprocess.run([sys.executable, "-I", "-X", "utf8", str(script), str(progress), str(log)], env=env,
                          capture_output=True, timeout=60)
    text = log.read_text(encoding="utf-8")
    assert "window: " in text, (proc.returncode, text, proc.stderr)
    if sys.platform != "win32":
        assert proc.returncode in (0, 1)
        assert "no window on this system" in text or "could not show the window" in text
    assert json.loads(progress.read_text(encoding="utf-8"))["window_pid"] > 0      # an app that comes next sees it


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows window")
def test_the_windows_window_shows_follows_and_closes(tmp_path):
    progress, log = tmp_path / W.PROGRESS_FILE, tmp_path / "update.log"
    W.write(str(progress), stage="installing", to="0.2.450", since=time.time())
    proc = subprocess.Popen([sys.executable, "-I", "-X", "utf8", W.__file__, str(progress), str(log)])
    time.sleep(2)
    W.set_stage(str(progress), "up", running="0.2.450")
    assert proc.wait(timeout=30) == 0
    text = log.read_text(encoding="utf-8")
    assert "window: shown" in text and "Installing 0.2.450" in text and "closed (by itself)" in text


def test_review_points_unknown_size_lost_install_and_a_refused_read(tmp_path):
    """Task 0520's independent review: a download of unknown size, an install that failed with nothing put back, a
    read refused for a moment (the last state kept), a file the texts cannot read (never a window for ever)."""
    assert _v({"stage": "download", "to": "1", "done": 5e6, "total": 0, "t": T0})["line"].endswith("… 5 MB")
    v = _v({"stage": "failed", "message": "m", "installed": "", "t": T0})
    assert "Install.bat" in v["sub"] and "still works" not in v["sub"]
    path = str(tmp_path / W.PROGRESS_FILE)
    follow = W.Follow(path, W.Log(""))
    W.write(path, stage="starting", to="1")
    assert "Starting" in follow.tick()["line"]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("{half")
    assert "Starting" in follow.tick()["line"]                     # not "Getting the update ready"
    W.write(path, stage="download", to="1", done="lots", total=3)
    assert not follow.tick()["close"]                              # a bad number: the plain text, no error out
    follow.shown_at -= W.MAX_SECONDS + 1
    assert follow.tick()["close"]


# ---------------------------------------------------------------------------------------------- task 0662

def test_0662_panel_and_window_say_the_same_number_and_sentence():
    """The side panel's "Downloading… 79 of 83 MB" and the window's line read the same numbers with the same words;
    the sentence about what happens next is one text in both."""
    v = _v({"stage": "download", "to": "0.2.492", "done": 79.4e6, "total": 83.2e6, "t": T0, "save": "SAVE"})
    assert v["line"] == "Downloading Fresing Render 0.2.492 … " + W.download_amount(79.4e6, 83.2e6)
    assert W.download_amount(79.4e6, 83.2e6) == "79 of 83 MB"
    assert v["sub"] == W.after_download("SAVE") + " " + W.CLOSE_NOTE
    assert "saves your project, closes and opens again with the new version" in v["sub"]
    v = _v({"stage": "download", "to": "1", "done": 1, "total": 2, "t": T0, "save": "DONT_SAVE"})
    assert v["sub"].startswith("Then Fresing Render closes without saving and opens again")
    src = (pathlib.Path(W.__file__).parent / "blender" / "updates.py").read_text(encoding="utf-8")
    assert "update_window.download_amount(done, total)" in src and "update_window.after_download(" in src
    assert "saves your project, closes and opens" not in src          # one wording, in update_window.py only


def test_0662_the_fresing_look_colours_mark_and_layout():
    css = (pathlib.Path(W.__file__).parent.parent / "site" / "style.css").read_text(encoding="utf-8")
    for name, var in (("green", "--green:"), ("ground", "--deep:"), ("band", "--charcoal:"), ("text", "--mist:")):
        assert f"{var} {W.COLOURS[name]};" in css, name                # the brand's own values
    shapes = W.mark_shapes(20, 15, 28)
    assert [c for c, _ in shapes] == ["green", "white", "white"]
    xs = [x for _, pts in shapes for x, _ in pts]
    ys = [y for _, pts in shapes for _, y in pts]
    assert min(ys) == 15 and max(ys) == 15 + 28 and min(xs) == 20
    assert abs(max(xs) - (20 + 28 * W.MARK_SIZE[0] / W.MARK_SIZE[1])) <= 1
    (x0, y0), (_arc, r, sweep, x1, y1) = W.MARK_PATHS[0][1][:2]
    arc = W._arc_points(x0, y0, r, sweep, x1, y1)                       # the swoosh's round corner: on its circle
    assert all(abs(((x - 52) ** 2 + (y - 52) ** 2) ** 0.5 - 52) < 0.5 for x, y in arc)
    for scale in (1.0, 1.25, 1.5, 2.0):
        lay = W.layout(scale)
        w, h = lay["size"]
        for name, box in lay.items():
            if name != "size":
                l, t, r, b = box
                assert 0 <= l < r <= w and 0 <= t < b <= h, (scale, name)
        l, t, r, b = lay["close"]
        assert W.hit_close((l + r) // 2, (t + b) // 2, scale) and not W.hit_close(l - 1, t, scale)
        assert lay["line"][3] <= lay["bar"][1] < lay["bar"][3] <= lay["sub"][1] and lay["sub"][3] <= t


def _dead_pid():
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def test_0662_an_app_started_by_hand_ends_a_download_whose_app_is_gone(tmp_path):
    path = str(tmp_path / W.PROGRESS_FILE)
    W.write(path, stage="download", to="1", done=1, total=2, app_pid=os.getpid())
    assert W.mark_up(path, "0", pid=os.getpid()) == ""                 # the app that downloads: not its end
    assert W.mark_up(path, "0", pid=1) == ""                           # another app while it still downloads
    W.write(path, stage="saving", to="1", app_pid=_dead_pid())
    assert W.mark_up(path, "0", pid=os.getpid()) == "cancelled"        # the downloading app is gone
    assert _v(W.read(path))["close_in"] == 0.0
    W.write(path, stage="failed", message="m")
    assert W.mark_up(path, "0") == "open_again" and W.mark_up(path, "0") == ""   # once
    for stage in W.UP_STAGES:
        W.write(path, stage=stage, to="1")
        assert W.mark_up(path, "1") == "up", stage


def test_0662_the_window_closes_once_the_restarted_app_runs_even_without_its_up(tmp_path):
    """The app's own "up" is the quick way (≤ 3 s); when it never comes, the app the helper started (``app_pid``)
    running APP_UP_SECONDS closes the window too – it never waits for "did not open again"."""
    path = str(tmp_path / W.PROGRESS_FILE)
    now = time.time()
    clock = [now]
    W.write(path, stage="starting", to="1", app_pid=os.getpid(), restarted=now)
    f = W.Follow(path, W.Log(""), clock=lambda: clock[0])
    assert not f.tick()["close"]
    clock[0] = now + W.APP_UP_SECONDS + 0.5
    v = f.tick()
    assert "is open again" in v["line"] and not v["close"]
    clock[0] = now + W.APP_UP_SECONDS + W.UP_CLOSE_SECONDS + 0.1
    assert f.tick()["close"]
    W.write(path, stage="starting", to="1", app_pid=_dead_pid(), restarted=now)   # the app is not there
    f = W.Follow(path, W.Log(""), clock=lambda: clock[0])
    clock[0] = now + W.APP_UP_SECONDS + 5
    v = f.tick()
    assert "Starting" in v["line"] and not v["close"]


def test_0662_a_failure_stays_past_the_time_limit_other_stages_do_not(tmp_path):
    assert _v({"stage": "failed", "message": "m", "t": T0}, now=T0 + W.MAX_SECONDS + 5)["close_in"] is None
    assert _v({"stage": "installing", "t": T0 + W.MAX_SECONDS}, now=T0 + W.MAX_SECONDS + 5)["close_in"] == 0.0


def test_0662_the_heartbeat_never_writes_over_starting(tmp_path):
    path = str(tmp_path / W.PROGRESS_FILE)
    plan = {"progress_file": path, "_beat": True}                       # no beat thread in this test
    update_helper.progress(plan, "installing")
    update_helper.progress(plan, "starting", installed="1")
    update_helper._beat_once(plan)                                      # a beat that woke too late
    assert W.read(path)["stage"] == "starting"
    W.set_stage(path, "up", running="1")                               # the app said it is up …
    plan.update(_restart_pid=os.getpid(), restart=[sys.executable])
    update_helper.note_restart(plan)                                    # … the helper's late note keeps it
    assert W.read(path)["stage"] == "up" and "app_pid" not in W.read(path)
    assert not [n for n in os.listdir(tmp_path) if n.endswith(".new")]


def test_0662_a_whole_update_with_its_window_file_end_to_end(helper_env, tmp_path):  # noqa: F811
    """A made-up update through the real helper (fake Blender, an app started again that runs 3 s): the file goes
    download → … → starting with the app's process; the window (no screen here: its rules) closes ≤ 3 s after
    the app says "up", and by the app's process alone when "up" never comes."""
    plan, marker = helper_env
    path = str(tmp_path / "cfg" / W.PROGRESS_FILE)
    plan["progress_file"] = path
    plan["restart"] = [sys.executable, "-c", "import time; time.sleep(3)"]
    W.write(path, stage="download", to="0.2.15", **{"from": "0.2.14"}, done=83e6, total=83e6, app_pid=os.getpid())
    W.set_stage(path, "closing")
    assert update_helper.run(plan)
    p = W.read(path)
    assert p["stage"] == "starting" and p["app_pid"] > 0 and p["restarted"] <= time.time()
    clock = [time.time()]
    f = W.Follow(path, W.Log(""), clock=lambda: clock[0])
    assert not f.tick()["close"]
    clock[0] = p["restarted"] + W.APP_UP_SECONDS + W.UP_CLOSE_SECONDS + 1      # no "up": the app's process
    assert f.tick()["close"]
    W.set_stage(path, "starting")
    assert W.mark_up(path, "0.2.15") == "up"                           # the quick way
    clock[0] = time.time()
    f = W.Follow(path, W.Log(""), clock=lambda: clock[0])
    assert not f.tick()["close"]
    clock[0] += W.UP_CLOSE_SECONDS + 0.1
    assert f.tick()["close"]


def test_0662_review_a_second_app_while_the_old_one_closes_is_not_up_and_long_messages_are_cut(tmp_path):
    """The independent review: an app started from the Desktop while the old one still saves and closes must not
    close the window; a failure's long message fits three lines."""
    path = str(tmp_path / W.PROGRESS_FILE)
    W.write(path, stage="closing", to="1", app_pid=os.getpid())
    assert W.mark_up(path, "0", pid=1) == "" and W.read(path)["stage"] == "closing"
    W.write(path, stage="waiting", to="1", app_pid=_dead_pid())
    assert W.mark_up(path, "1", pid=os.getpid()) == "up"
    v = _v({"stage": "failed", "message": "x" * 400, "t": T0})
    assert len(v["line"]) <= len("The update did not work: ") + W.MESSAGE_MAX and v["line"].endswith("…")
