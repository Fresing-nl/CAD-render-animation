"""Real-app test, the project's "in use" file goes at quit (task 0394, hunt 9 row 9).

Open a saved project, File > Quit: ``<project>.blend.inuse`` used to stay (Blender switches the add-on off at quit and
``unregister()`` took the ``atexit`` handler away before it ran), so a colleague saw "in use by ..." for 15 minutes.

This script is both halves. Started as the test (no FR_LOCKQ_MODE) it saves a project in a folder with an accent
(the lock appears, with this window's number), then starts the app again for each way a window can end, each on its own
copy of the project, and looks in the folder when that app has gone:
  clean   open it, File > Quit
  dirty   a change not saved, Quit (what the "Don't save" answer ends in)
  render  a render running, Quit
  second  a colleague's fresh lock in the folder (another computer), Quit: it must stay
  crash   the process ends at once (as a crash does): the file stays and its 15-minute rule applies
  hb      task 0419, hunt 10's repeat case hB: a colleague's fresh lock, open, change, Ctrl+S (refused), File > Quit and
          Return on Blender's "Save changes?" question = its blue Save (refused, the app stays open), Save As (works)
Started as the child (FR_LOCKQ_MODE = the way) it opens the project it was given on the command line, writes what it
saw to FR_LOCKQ_OUT and ends the way asked.

Install the extension and the app template first (see ui_test_app.py), then run (Linux, a virtual screen):
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_projectlock.py
ui_test_projectlock.log goes to $UITEST_OUT (default ~/fresing_ui_test_projectlock).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "projectlock",
    "checks": 23,
    "run": "app",
    "about": ("Real app: the project's in-use file goes at File > Quit – also with an unsaved change and during a "
              "render, a colleague's file stays, after a crash the file stays and the 15-minute rule frees it "
              '(ui_test_projectlock.py)'),
}

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

import bpy

MODE = os.environ.get("FR_LOCKQ_MODE", "")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_projectlock"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_projectlock%s.log" % ("_" + MODE if MODE else "")), "w")
RESULTS = []
TMP = tempfile.mkdtemp(prefix="fr_lockq é ")
THIS = os.path.abspath(__file__)


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def lock_mod():
    import importlib
    return importlib.import_module(pkg() + ".blender.project_lock")


def lock_file(path):
    return path + ".inuse"


# ---------------------------------------------------------------- the child: one way of ending

def child():
    out = os.environ["FR_LOCKQ_OUT"]
    t = {"n": 0, "phase": 0}
    seen = {"mode": MODE}

    def write():
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(seen, fh)

    def step():
        t["n"] += 1
        if pkg() is None and t["n"] < 40:
            return 0.5
        if MODE == "hb":
            return hb_step(t, seen, write)
        if MODE == "ro":
            return ro_step(t, seen, write)
        if t["phase"] == 0:
            try:
                lk = lock_mod()
                seen["file"] = bpy.data.filepath
                seen["lock_state_path"] = lk._STATE.get("path")
                seen["lock_exists"] = os.path.exists(lock_file(bpy.data.filepath))
                seen["pid"] = os.getpid()
                if seen["lock_exists"]:
                    seen["lock_pid"] = json.load(open(lock_file(bpy.data.filepath), encoding="utf-8")).get("pid")
            except Exception:  # noqa: BLE001
                seen["error"] = traceback.format_exc()
            if MODE == "dirty":
                bpy.ops.object.empty_add("EXEC_DEFAULT", True)   # a change that was not saved (like a button: with its undo step)
                seen["dirty"] = bpy.data.is_dirty
            write()
            t["phase"] = 1
            if MODE == "render":
                try:
                    sc = bpy.context.scene
                    sc.render.engine = "CYCLES"
                    sc.cycles.samples = 4096
                    sc.render.resolution_x = sc.render.resolution_y = 1024
                    bpy.ops.render.render("INVOKE_DEFAULT")     # a job in a thread of its own while the window is open
                    seen["rendering"] = bool(bpy.app.is_job_running("RENDER"))
                except Exception:  # noqa: BLE001
                    seen["render_error"] = traceback.format_exc()
                write()
            return 2.0 if MODE == "render" else 0.5
        if MODE == "crash":
            write()
            os._exit(137)                                  # no unregister, no atexit: what a crash does
        bpy.ops.wm.quit_blender()
        return None

    bpy.app.timers.register(step, first_interval=4.0, persistent=True)


def _stamp(path):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return [st.st_size, st.st_mtime_ns]


def _key(k, **mods):
    win = bpy.context.window_manager.windows[0]
    x, y = win.width // 2, win.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, **mods)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, **mods)


def hb_step(t, seen, write):
    """Task 0419: one phase per timer call, so each simulated key is handled before the next look."""
    path = seen.setdefault("file", bpy.data.filepath)
    ph = t["phase"]
    t["phase"] += 1
    try:
        lk = lock_mod()
        if ph == 0:
            _key("ESC")                                  # the splash swallows keys (CLAUDE.md section 8)
            return 1.0
        if ph == 1:
            _key("ESC")                                  # task 0522: the "Open read-only" window
            return 1.0
        if ph == 2:
            seen["before"] = _stamp(path)
            seen["other"] = bool(lk.blocker(path))
            seen["line"] = lk.in_use_text()
            bpy.ops.object.empty_add("EXEC_DEFAULT", True)   # a change, like a button: with its undo step
            seen["dirty"] = bpy.data.is_dirty
            seen["refused0"] = lk.REFUSED[0]
            _key("S", ctrl=True)                         # Ctrl+S
            return 1.5
        if ph == 3:
            seen["after_ctrl_s"] = _stamp(path)
            seen["refused_ctrl_s"] = lk.REFUSED[0] - seen["refused0"]
            seen["message"] = bpy.context.scene.fresing.last_message
            bpy.ops.wm.quit_blender("INVOKE_DEFAULT")    # File > Quit: Blender's "Save changes?" question
            return 1.5
        if ph == 4:
            seen["refused1"] = lk.REFUSED[0]
            _key("RET")                                  # its default (blue) button: Save
            return 2.5
        if ph == 5:
            seen["still_open"] = True                    # this timer still runs: Blender did not quit
            seen["after_quit_save"] = _stamp(path)
            seen["refused_quit"] = lk.REFUSED[0] - seen["refused1"]
            seen["guard_left"] = os.path.exists(path + "@")
            _key("ESC")                                  # close what is still open (the question / the message)
            return 1.0
        if ph == 6:
            mine = os.path.join(os.path.dirname(path), "kraan mine.blend")
            seen["save_as"] = sorted(bpy.ops.fresing.save_as("EXEC_DEFAULT", name="kraan mine"))
            seen["mine"] = os.path.isfile(mine)
            seen["now_open"] = bpy.data.filepath
            seen["mine_lock"] = os.path.exists(mine + ".inuse")
            seen["after_save_as"] = _stamp(path)
            write()
            bpy.ops.wm.quit_blender()
            return None
    except Exception:  # noqa: BLE001
        seen["error"] = traceback.format_exc()
        write()
        bpy.ops.wm.quit_blender()
        return None
    return None


def ro_step(t, seen, write):
    """Task 0522 (user tests F4): a colleague's project – the window offers Open read-only; pressed (as its button),
    Ctrl+S is refused, and after the colleague closed it Quit > Save is still refused; the file stays as it was."""
    path = seen.setdefault("file", bpy.data.filepath)
    ph = t["phase"]
    t["phase"] += 1
    try:
        lk = lock_mod()
        if ph == 0:
            seen["offered"] = lk.OFFERED[0]              # the window was shown at the open (after ~1 s)
            _key("ESC")                                  # the splash / the window
            return 1.0
        if ph == 1:
            _key("ESC")
            return 1.0
        if ph == 2:
            seen["before"] = _stamp(path)
            seen["ro_op"] = sorted(bpy.ops.fresing.open_read_only("EXEC_DEFAULT", True))   # as its button calls it
            seen["title"] = lk.read_only_title()
            bpy.ops.object.empty_add("EXEC_DEFAULT", True)
            seen["refused0"] = lk.REFUSED[0]
            _key("S", ctrl=True)                         # Ctrl+S
            return 1.5
        if ph == 3:
            seen["after_ctrl_s"] = _stamp(path)
            seen["message"] = bpy.context.scene.fresing.last_message
            os.remove(lock_file(path))                   # the colleague closes it: still read-only here
            bpy.ops.wm.quit_blender("INVOKE_DEFAULT")    # File > Quit: Blender's "Save changes?" question
            return 1.5
        if ph == 4:
            _key("RET")                                  # its blue Save
            return 2.5
        if ph == 5:
            seen["still_open"] = True
            seen["after_quit_save"] = _stamp(path)
            seen["refused"] = lk.REFUSED[0] - seen["refused0"]
            seen["no_lock_taken"] = not os.path.exists(lock_file(path))
            write()
            bpy.ops.wm.quit_blender()
            return None
    except Exception:  # noqa: BLE001
        seen["error"] = traceback.format_exc()
        write()
        bpy.ops.wm.quit_blender()
        return None
    return None


# ---------------------------------------------------------------- the test

def run_child(mode, project, extra_env=None):
    out = os.path.join(TMP, f"seen_{mode}.json")
    env = dict(os.environ, FR_LOCKQ_MODE=mode, FR_LOCKQ_OUT=out, UITEST_OUT=os.path.join(OUT, mode))
    env.pop("FRESING_USAGE_TEST", None)
    env.update(extra_env or {})
    t = time.time()
    try:
        with open(os.path.join(OUT, f"child_{mode}.out"), "w", encoding="utf-8", errors="replace") as outfile:
            subprocess.run([bpy.app.binary_path, "--app-template", "fresing_render", "--enable-event-simulate",
                            "-p", "0", "0", "1280", "900", project, "--python", THIS],
                           env=env, timeout=120, check=False, stdout=outfile, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        log(f"the {mode} app did not finish in 120 s")
    try:
        got = json.load(open(out, encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    log(f"{mode} app ({time.time() - t:.0f} s):", got)
    return got


def test():
    lk = lock_mod()
    base = os.path.join(TMP, "Shared é", "kraan.blend")
    os.makedirs(os.path.dirname(base))
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))      # the render case needs one
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    bpy.ops.wm.save_as_mainfile(filepath=base)
    time.sleep(0.5)
    check("a saved project has its in-use file", os.path.exists(lock_file(base)))
    info = json.load(open(lock_file(base), encoding="utf-8")) if os.path.exists(lock_file(base)) else {}
    check("the file names this window", info.get("pid") == os.getpid(), str(info.get("pid")))

    def copy_for(mode):
        folder = os.path.join(TMP, "Shared é", mode)
        os.makedirs(folder)
        path = os.path.join(folder, "kraan.blend")
        shutil.copy2(base, path)
        return path

    # File > Quit
    p = copy_for("clean")
    seen = run_child("clean", p)
    check("clean: the child saw its own in-use file while open", seen.get("lock_exists") is True and seen.get("lock_pid") == seen.get("pid"), str(seen))
    check("clean: File > Quit takes the in-use file away", not os.path.exists(lock_file(p)))

    # Quit with a change not saved (the "Don't save" answer)
    p = copy_for("dirty")
    seen = run_child("dirty", p)
    check("dirty: the child had its in-use file and an unsaved change", seen.get("lock_exists") is True and seen.get("dirty") is True, str(seen))
    check("dirty: Quit without saving takes the in-use file away", not os.path.exists(lock_file(p)))

    # Quit while a render runs
    p = copy_for("render")
    seen = run_child("render", p)
    check("render: the child had its in-use file and a render running", seen.get("lock_exists") is True and seen.get("rendering") is True, str(seen))
    check("render: Quit during a render takes the in-use file away", not os.path.exists(lock_file(p)))

    # A colleague's fresh lock stays
    p = copy_for("second")
    now = time.time()
    with open(lock_file(p), "w", encoding="utf-8") as fh:
        json.dump({"user": "anna", "computer": "WS-07", "pid": 4242, "since": now, "heartbeat": now}, fh)
    seen = run_child("second", p)
    kept = json.load(open(lock_file(p), encoding="utf-8")) if os.path.exists(lock_file(p)) else {}
    check("second: a colleague's in-use file is not touched by our Quit", kept.get("user") == "anna" and kept.get("computer") == "WS-07", str(kept))

    # Task 0419, hunt 10 hB: a colleague's fresh lock – Ctrl+S, Quit > Save refused, Save As works
    p = copy_for("hb")
    now = time.time()
    with open(lock_file(p), "w", encoding="utf-8") as fh:
        json.dump({"user": "anna.berg", "computer": "WS-07", "pid": 4242, "since": now - 600, "heartbeat": now}, fh)
    seen = run_child("hb", p)
    before = seen.get("before")
    check("hb: the colleague's lock is seen, the left panel's line says so",
          seen.get("other") is True and str(seen.get("line") or "").startswith("In use by anna.berg on WS-07"), str(seen.get("line")))
    check("hb: Ctrl+S is refused and the file is not written", seen.get("refused_ctrl_s") == 1 and seen.get("after_ctrl_s") == before
          and seen.get("dirty") is True, str(seen))
    check("hb: the message says who and offers Save As", str(seen.get("message", "")).startswith("In use by anna.berg")
          and "Save As" in str(seen.get("message", "")), str(seen.get("message")))
    check("hb: Quit > Save (the blue default) is refused: the file is not written, the app stays open",
          seen.get("still_open") is True and seen.get("refused_quit", 0) >= 1 and seen.get("after_quit_save") == before
          and not seen.get("guard_left"), str(seen))
    check("hb: Save As works and the new project is this window's own",
          seen.get("save_as") == ["FINISHED"] and seen.get("mine") is True and seen.get("mine_lock") is True
          and seen.get("after_save_as") == before, str(seen))
    check("hb: the colleague's file and lock are untouched at the end",
          _stamp(p) == before and json.load(open(lock_file(p), encoding="utf-8")).get("user") == "anna.berg")

    # Task 0522 (user tests F4): Open read-only
    p = copy_for("ro")
    now = time.time()
    with open(lock_file(p), "w", encoding="utf-8") as fh:
        json.dump({"user": "jan", "computer": "PC-7", "pid": 4242, "since": now - 600, "heartbeat": now}, fh)
    seen = run_child("ro", p)
    before = seen.get("before")
    check("ro: opening a colleague's project offers Open read-only", (seen.get("offered") or 0) >= 1, str(seen))
    check("ro: Open read-only says who and where", seen.get("ro_op") == ["FINISHED"]
          and str(seen.get("title", "")).startswith("Read-only – open by jan on PC-7"), str(seen.get("title")))
    check("ro: Ctrl+S is refused with the read-only note", seen.get("after_ctrl_s") == before
          and str(seen.get("message", "")).startswith("Read-only – open by jan"), str(seen.get("message")))
    check("ro: after the colleague closed it, Quit > Save is still refused and no lock is taken",
          seen.get("still_open") is True and seen.get("after_quit_save") == before and seen.get("refused", 0) >= 1
          and seen.get("no_lock_taken") is True and _stamp(p) == before, str(seen))

    # A crash leaves the file; the 15-minute rule frees it (here: this PC sees a window that is gone as free at once)
    p = copy_for("crash")
    seen = run_child("crash", p)
    check("crash: the in-use file stays (nothing could remove it)", os.path.exists(lock_file(p)) and seen.get("lock_exists") is True)
    left = lk.read(p)
    check("crash: it is still fresh (a colleague on another PC waits for the 15 minutes)", left is not None)
    check("crash: this PC takes it as free (its window is gone)", lk.other_user(p) is None)
    old = dict(left or {}, user="anna", computer="WS-07", heartbeat=time.time() - lk.STALE_SECONDS - 60)
    with open(lock_file(p), "w", encoding="utf-8") as fh:
        json.dump(old, fh)
    check("crash: after 15 minutes anyone takes it as free", lk.read(p) is None)


def finish():
    if MODE:
        return None
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.flush()
    bpy.ops.wm.quit_blender()
    return None


def go():
    if pkg() is None:
        return 0.5
    try:
        test()
    except Exception:
        log("ERROR", traceback.format_exc())
        check("test", False, "exception")
    finish()
    return None


if MODE:
    child()
else:
    bpy.app.timers.register(go, first_interval=6.0, persistent=True)
