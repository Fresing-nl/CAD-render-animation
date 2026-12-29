"""Real-app test, automatic backups (task 0246): the app's own timer makes a backup once the interval has gone by and
something changed (an Empty added like a button would); the open project keeps its path and its "unsaved" mark, Ctrl+Z
still takes the Empty away; the save handlers (queue, usage, "in use" file) keep out; an idle app makes no file; none
in the Client view nor while a clash check runs; Restore keeps the work as a backup and opens the chosen one; the start
question shows for a saved project whose backup is newer and, at the start, for unsaved work (Esc = turned down).

Install the extension and the app template first (see ui_test_app.py), then run (FRESING_BACKUP_TEST: backups and
the start question work although events are simulated):
    FRESING_BACKUP_TEST=1 xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_backups.py
ui_test_backups.log goes to $UITEST_OUT (default ~/fresing_ui_test_backups).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "backups",
    "checks": 33,
    "run": "app",
    "about": ('Real app: automatic backups – the timer makes one after a change, the project keeps its path, unsaved '
              'mark and undo, the save handlers keep out, none when idle, in the Client view or during a clash check, '
              'Restore, the start question for a saved and an unsaved project (ui_test_backups.py)'),
}

import os
import shutil
import subprocess
import tempfile
import time
import traceback

import bpy

os.environ.setdefault("FRESING_BACKUP_TEST", "1")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_backups"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_backups.log"), "w")
RESULTS = []
TMP = tempfile.mkdtemp(prefix="fr_backups é ")
DOCS = os.path.join(TMP, "Documents")
STATE = {}
CALLS = []
CHILDREN = []
TICK_WAIT = 12.0                          # the timer looks every 10 s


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


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def win0():
    return bpy.context.window_manager.windows[0]


def override():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def esc():
    win = win0()
    win.event_simulate(type="ESC", value="PRESS")
    win.event_simulate(type="ESC", value="RELEASE")


def files():
    folder = os.path.join(os.path.dirname(STATE["project"]), "Backups")
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def due_now():
    b = mod("blender.backups")
    b._S["since"] = time.time() - 3600
    b._S["retry_at"] = 0.0


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_setup():
    esc()                                                    # the splash
    b = mod("blender.backups")
    b.documents = lambda: DOCS
    b.state_path = lambda: os.path.join(TMP, "config", "fresing_backups.json")
    p = mod("blender.prefs").get()
    check("the four settings are in Fresing's preferences",
          p is not None and (p.backups_on, p.backup_minutes, p.backup_keep, p.backup_days) == (True, 5, 5, 7),
          str(p and (p.backups_on, p.backup_minutes, p.backup_keep, p.backup_days)))
    check("task 0525: the backup folder is empty and the pointer switch on, by default",
          p is not None and p.backup_folder == "" and p.view_pointer is True)
    q, u, lk = mod("blender.queue"), mod("blender.usage"), mod("blender.project_lock")
    for m, name in ((q, "project_saved"), (u, "save"), (lk, "write")):
        real = getattr(m, name)

        def wrapped(*a, _real=real, _n=name, **k):
            CALLS.append(_n)
            return _real(*a, **k)
        setattr(m, name, wrapped)
    STATE["project"] = os.path.join(TMP, "Projekt é.blend")
    bpy.ops.wm.save_as_mainfile(filepath=STATE["project"])
    CALLS.clear()
    return 1.0


@step
def s_change():
    STATE["lock"] = STATE["project"] + ".inuse"
    STATE["lock_mtime"] = os.path.getmtime(STATE["lock"]) if os.path.isfile(STATE["lock"]) else None
    n = len(bpy.data.objects)
    with override():
        bpy.ops.object.empty_add("EXEC_DEFAULT", True)
    check("an Empty was added", len(bpy.data.objects) == n + 1)
    STATE["n"] = n
    STATE["dirty"] = bpy.data.is_dirty
    due_now()
    return TICK_WAIT


@step
def s_backup_made():
    made = files()
    check("the timer made one backup in Backups next to the project", len(made) == 1, str(made))
    check("its name is '<project> backup <date> <time>.blend'",
          made and made[0].startswith("Projekt é backup ") and made[0].endswith(".blend"), str(made))
    check("the open project keeps its path", bpy.data.filepath == STATE["project"], bpy.data.filepath)
    check("the open project keeps its unsaved mark", bpy.data.is_dirty and STATE["dirty"], str(bpy.data.is_dirty))
    check("the save handlers kept out (queue, usage, 'in use' file)", CALLS == [], str(CALLS))
    lm = os.path.getmtime(STATE["lock"]) if os.path.isfile(STATE["lock"]) else None
    check("the 'in use' file was not touched", lm == STATE["lock_mtime"], f"{STATE['lock_mtime']} -> {lm}")
    check("the side panel says 'Backup saved'", bpy.context.scene.fresing.last_message.startswith("Backup saved"),
          bpy.context.scene.fresing.last_message)
    with override():
        bpy.ops.ed.undo()
    check("Ctrl+Z still takes the Empty away after the backup", len(bpy.data.objects) == STATE["n"],
          str(len(bpy.data.objects)))
    with override():
        bpy.ops.ed.redo()
    check("redo brings it back", len(bpy.data.objects) == STATE["n"] + 1)
    return 1.0


@step
def s_idle():
    mod("blender.backups").restart_clock()
    STATE["files"] = files()
    return 3.0                                              # whatever the app does by itself meanwhile


@step
def s_idle_due():
    due_now()
    return TICK_WAIT


@step
def s_idle_check():
    b = mod("blender.backups")
    check("an idle app makes no new backup", files() == STATE["files"], f"{files()} changes {b._S['changes']} "
                                                                       f"base {b._S['base']}")
    ws = mod("blender.workspaces")
    ws.switch(bpy.context.scene, "Client view")
    b._S["changes"] += 1
    due_now()
    return TICK_WAIT


@step
def s_client_check():
    b = mod("blender.backups")
    check("no backup in the Client view", files() == STATE["files"] and b._S["last_reason"] == "Client view",
          f"{b._S['last_reason']!r} {len(files())}")
    with override():
        check("Restore a backup… is greyed in the Client view", not bpy.ops.fresing.backups_window.poll())
    ws = mod("blender.workspaces")
    ws.switch(bpy.context.scene, "Full access")
    ws.switch(bpy.context.scene, "All functions")
    clash = mod("blender.clash")
    STATE["runtime"] = clash.runtime
    clash.runtime = lambda scene: {"running": True}
    b._S["changes"] += 1
    due_now()
    return TICK_WAIT


@step
def s_busy_check():
    b = mod("blender.backups")
    check("no backup while a clash check runs", files() == STATE["files"] and b._S["last_reason"] == "Clash check",
          f"{b._S['last_reason']!r}")
    mod("blender.clash").runtime = STATE["runtime"]
    b._S["changes"] += 1
    due_now()
    return TICK_WAIT


@step
def s_after_busy():
    check("tried again once the job is done", len(files()) == len(STATE["files"]) + 1, str(files()))
    win = win0()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=win.width // 2, y=win.height // 2)
    with override():
        bpy.ops.fresing.backups_window("INVOKE_DEFAULT")
    return 2.0


@step
def s_window_wait():
    """Task 0282: the window opens, then its page is widened to fill it: wait for both before the picture."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import form_shots
    STATE.setdefault("t_win", time.time())
    if not form_shots.ready_one(mod("blender.form_window").windows("fresing.backups_window")) \
            and time.time() - STATE["t_win"] < 15:
        return "again"
    return 1.0


@step
def s_window_shot():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import form_shots
    fw = mod("blender.form_window")
    wins = fw.windows("fresing.backups_window")
    check("Restore a backup… opens in a window of its own (task 0282)", len(wins) == 1, str(len(wins)))
    shot("restore_window")
    if wins:                                               # the guide's picture (docs/img/backups_window.png)
        form_shots.crop(os.path.join(OUT, "restore_window.png"), wins[0], os.path.join(OUT, "backups_window.png"))
    fw.close("fresing.backups_window")
    return 1.0


@step
def s_restore():
    STATE["first"] = os.path.join(os.path.dirname(STATE["project"]), "Backups", files()[0])
    bpy.context.scene["mark"] = "work now"
    STATE["before_restore"] = files()
    with override():
        r = bpy.ops.fresing.backup_restore("EXEC_DEFAULT", path=STATE["first"])
    check("Restore ran", r == {"FINISHED"}, str(r))
    return 3.0


@step
def s_restore_check():
    check("the project file opened again", bpy.data.filepath == STATE["project"], bpy.data.filepath)
    check("the restored project has the backup's Empty", any(o.type == "EMPTY" for o in bpy.data.objects))
    check("the restored project is the backup, not the work", bpy.context.scene.get("mark") != "work now")
    kept = sorted(set(files()) - set(STATE["before_restore"]))     # task 0983: the file as last saved AND the work since
    check("the work before Restore was kept as a backup", len(kept) == 2 and all("[before Restore]" in f for f in kept),
          str(files()))
    b = mod("blender.backups")
    core = mod("core.backups")
    labels = [x.label for x in b.project_backups()]
    check("task 0525: the copy kept before Restore says 'before Restore', the timer's say 'automatic'",
          core.BEFORE_RESTORE in labels and "" in labels, str(labels))
    r = bpy.ops.fresing.backup_now()
    check("task 0525: Back up now makes a backup labelled 'saved'",
          r == {"FINISHED"} and any(x.label == core.SAVED for x in b.project_backups()), str(r))
    check("task 0525: the restore window's list draws with labels (two files with different labels)",
          len({x.label for x in b.project_backups()}) >= 2)
    newest = b.project_backups()[0]
    future = time.time() + 300
    os.utime(newest.path, (future, future))
    STATE["newer"] = newest.path
    b._S["shown"] = ""
    bpy.ops.wm.open_mainfile(filepath=STATE["project"])
    return 6.0


@step
def s_question_saved():
    b = mod("blender.backups")
    check("the start question shows for a newer backup", b._S["shown"] == STATE["newer"], b._S["shown"])
    shot("question_saved")
    esc()
    return 1.0


@step
def s_unsaved():
    bpy.ops.wm.read_homefile()
    b, core = mod("blender.backups"), mod("core.backups")
    folder = core.unsaved_folder(DOCS)
    os.makedirs(folder, exist_ok=True)
    from datetime import datetime
    STATE["unsaved"] = os.path.join(folder, core.backup_name(core.UNSAVED_NAME, datetime.now()))
    shutil.copyfile(STATE["project"], STATE["unsaved"])
    b._S["shown"] = ""
    b._schedule_question(first=0.5)                        # as at the start of the app
    return 4.0


@step
def s_question_unsaved():
    b = mod("blender.backups")
    check("the start question shows for unsaved work", b._S["shown"] == STATE["unsaved"], b._S["shown"])
    shot("question_unsaved")
    esc()
    return 1.5


@step
def s_turned_down():
    b, core = mod("blender.backups"), mod("core.backups")
    handled = core.load_state(b.state_path())["handled"]
    check("Esc turns it down: not asked again", core.file_key(STATE["unsaved"]) in handled, str(handled))
    found, _mt = b.offer()
    check("nothing more to ask", found is None)
    return 0.5


# ---------------------------------------------------------------------------
# task 0448 (0455 row 2): a real kill – the next start offers the project that was open
# ---------------------------------------------------------------------------

CHILD = r"""
import json, os, sys, bpy
OUT = os.environ["FR_CHILD_OUT"]
def look():
    import importlib
    name = next(n for n in sys.modules if n.endswith(".blender.backups") and "fresing" in n)
    b = importlib.import_module(name)
    if not b._S.get("shown") and look.n < 40:
        look.n += 1
        return 0.5
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"prev": b._S.get("prev"), "shown": b._S.get("shown"), "file": bpy.data.filepath}, fh)
    os._exit(0)
look.n = 0
bpy.app.timers.register(look, first_interval=3.0, persistent=True)
"""


def real_state():
    """The state file the other apps write (this test's own app reads one in TMP: ``s_setup``)."""
    return os.path.join(bpy.utils.user_resource("CONFIG"), mod("core.backups").STATE_FILE)


def _child(args, out=None):
    env = dict(os.environ, FRESING_BACKUP_TEST="1")
    if out:
        env["FR_CHILD_OUT"] = out
    log_file = open(os.path.join(OUT, f"child_{len(CHILDREN)}.log"), "w")
    CHILDREN.append(log_file)
    return subprocess.Popen([bpy.app.binary_path, "--app-template", "fresing_render", "--enable-event-simulate"]
                            + args, env=env, stdout=log_file, stderr=subprocess.STDOUT)


@step
def s_kill_start():
    from datetime import datetime
    b, core = mod("blender.backups"), mod("core.backups")
    project = STATE["project"]
    folder = core.folder_next_to(project)
    os.makedirs(folder, exist_ok=True)
    newer = os.path.join(folder, core.backup_name(core.project_name(project), datetime.now(), seconds=True))
    shutil.copyfile(project, newer)                      # work after the last save, backed up
    future = time.time() + 600
    os.utime(newer, (future, future))
    STATE["crash_backup"] = newer
    STATE["child"] = _child([project])                   # a second app with the project open …
    STATE["t"] = time.time()
    return 2.0


@step
def s_kill_wait():
    b, core = mod("blender.backups"), mod("core.backups")
    sess = core.last_session_of(core.load_state(real_state()))
    if (sess["pid"] != STATE["child"].pid or sess["project"] != STATE["project"]) and time.time() - STATE["t"] < 60:
        return "again"
    check("a second app notes the project it opened (and that it runs)",
          sess["pid"] == STATE["child"].pid and sess["project"] == STATE["project"] and not sess["ended"], sess)
    STATE["child"].kill()                                # … killed, as the user's Task Manager would
    STATE["child"].wait(30)
    return 1.0


@step
def s_kill_next_start():
    b, core = mod("blender.backups"), mod("core.backups")
    sess = core.last_session_of(core.load_state(real_state()))
    check("after the kill the state says it did not end cleanly", not sess["ended"], sess)
    STATE["out"] = os.path.join(TMP, "child.json")
    script = os.path.join(TMP, "child_look.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(CHILD)
    STATE["child2"] = _child(["--python", script], STATE["out"])      # the next start, no project
    STATE["t"] = time.time()
    return 2.0


@step
def s_kill_asked():
    import json
    if not os.path.isfile(STATE["out"]) and time.time() - STATE["t"] < 90:
        return "again"
    try:
        got = json.load(open(STATE["out"], encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    if STATE["child2"].poll() is None:
        STATE["child2"].kill()
    check("the next start asks about the project that was open, with its newer backup",
          got.get("shown") == STATE["crash_backup"] and not got.get("file"), got)
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":                    # task 0282: a step that waits for something
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
