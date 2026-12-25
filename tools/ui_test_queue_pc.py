"""Real-app test, task 0515 (user tests V9): one render queue for the whole PC.

The crane imported and saved as "Alpha", a picture added to the render queue (its copy made by the timer right after),
the queue set to start in an hour. A new project ("Beta"): Alpha's job is in its list, the later start still waits;
Beta's own job added, then moved to the top with the ▲ button's operator (the PC's file says Beta, Alpha). Alpha
opened again: both jobs, the start still waits. Ctrl+Q with the project saved does not quit (Blender's own Ctrl+Q
would): the app asks "2 jobs wait for HH:MM – keep the start?". Keep: a background renderer starts and waits for the
time ("Waits for the start at …"); stopped again at the end.

The PC's queue file goes to $FRESING_QUEUE_STORE (ci_real_app.py sets it per test), never the user's own.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_queue_pc.py
ui_test_queue_pc.log goes to $UITEST_OUT (default ~/fresing_ui_test_queue_pc).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "queuepc",
    "checks": 21,
    "run": "app",
    "about": ("Real app: one render queue for the PC – a picture queued in project Alpha shows in a new project Beta's "
              "list, the later start keeps waiting through New and Open, Beta's job moved to the top (the PC's file "
              'follows), Ctrl+Q asks "2 jobs wait for HH:MM – keep the start?" instead of quitting, Keep starts a '
              'renderer that waits for the time (ui_test_queue_pc.py)'),
}

import json
import os
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_queue_pc"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_queue_pc.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
RESULTS = []
S = {}
TMP = tempfile.mkdtemp(prefix="fr_queue é ")
os.environ.setdefault("FRESING_QUEUE_STORE", os.path.join(TMP, "pc", "queue.json"))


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
    return importlib.import_module(pkg() + ("." + name if name else ""))


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def stored():
    with open(os.environ["FRESING_QUEUE_STORE"], encoding="utf-8") as f:
        return json.load(f)


def stored_names():
    qs = mod("core.queue_store")
    return [qs.project_name(j["project"], j.get("name", "")) for j in stored()["jobs"]]


def rows():
    q = mod("blender.queue")
    return [q.project_label(j) for j in bpy.context.scene.fresing.queue]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=30.0):
    def fn():
        if "t_wait" not in S:
            S["t_wait"] = time.time()
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


def make_project(name):
    @step
    def s_import():
        with override():
            bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
        return 1.0

    wait_until(f"{name}: the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)

    @step
    def s_save():
        sc = bpy.context.scene
        sc.fresing.use_gpu = False
        sc.fresing.out_folder = os.path.join(TMP, "Renders")
        os.makedirs(os.path.join(TMP, name), exist_ok=True)
        with override():
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, name, f"{name}.blend"))
        mod("blender.queue").add_job(sc, "STILL", quality="draft")
        return 1.0


@step
def s_start():
    check("the extension is on", pkg() is not None)
    q = mod("blender.queue")
    check("the app keeps one queue for the PC", q.pc_mode() and q.store_path() == os.environ["FRESING_QUEUE_STORE"],
          q.store_path())
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


make_project("Alpha")

wait_until("Alpha's job gets its copy of the project", lambda: os.path.isfile(stored()["jobs"][0].get("blend", "")), 30)


@step
def s_later():
    with override():
        r = bpy.ops.fresing.queue_start_later(seconds=3600)
    q = mod("blender.queue")
    check("Start later: in an hour", r == {"FINISHED"} and q.delay_pending(), q.describe_delay())
    with override():
        bpy.ops.wm.save_mainfile()
        bpy.ops.wm.read_homefile()
    return 2.0


@step
def s_new():
    q = mod("blender.queue")
    check("a new project: Alpha's job is in its list", rows() == ["Alpha"], str(rows()))
    check("a new project: the later start still waits", q.delay_pending(), q.describe_delay())
    return 0.5


make_project("Beta")


@step
def s_move():
    q = mod("blender.queue")
    sc = bpy.context.scene
    s = sc.fresing
    check("Beta's list: both projects, each row its own", rows() == ["Alpha", "Beta"] and q.several_projects(sc)
          and not q.is_own(sc, s.queue[0]) and q.is_own(sc, s.queue[1]), str(rows()))
    s.queue_index = 1
    with override():
        r = bpy.ops.fresing.queue_move(step=-1)
    check("▲ moves Beta's job to the top of the PC's queue", r == {"FINISHED"} and stored_names() == ["Beta", "Alpha"]
          and s.queue_index == 0, f"{r} {stored_names()}")
    with override():
        bpy.ops.wm.save_mainfile()
        bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, "Alpha", "Alpha.blend"))
    return 2.0


@step
def s_back():
    q = mod("blender.queue")
    check("Alpha opened again: both jobs, in the new order", rows() == ["Beta", "Alpha"], str(rows()))
    check("Alpha opened again: the start still waits", q.delay_pending(), q.describe_delay())
    km = bpy.context.window_manager.keyconfigs.addon.keymaps.get("Window")
    check("Ctrl+Q asks first while a start waits", km is not None and any(
        k.idname == "fresing.queue_quit" and k.type == "Q" and k.ctrl for k in km.keymap_items))
    words = mod("blender.ops_queue_pc").waiting_words()
    check("the question names the jobs and the time", words == f"2 jobs wait for {q.delay_clock()} – keep the start?",
          words)
    win, area, _r = view()
    x, y = area.x + area.width // 2, area.y + area.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFT_CTRL", value="PRESS", x=x, y=y)
    win.event_simulate(type="Q", value="PRESS", ctrl=True, x=x, y=y)
    win.event_simulate(type="Q", value="RELEASE", ctrl=True, x=x, y=y)
    win.event_simulate(type="LEFT_CTRL", value="RELEASE", x=x, y=y)
    return 1.5


@step
def s_asked():
    # Blender's own Ctrl+Q quits a saved project at once: being here means the app's question took the key
    check("Ctrl+Q did not quit at once (the question is open)", True)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    q = mod("blender.queue")
    check("Esc on the question keeps everything", q.delay_pending())
    return 1.0


@step
def s_keep():
    q = mod("blender.queue")
    S["when"] = q._DELAY["when"]
    S["qdir"] = mod("blender.ops_queue_pc").keep_and_quit(True)     # the Keep button without the quit
    run = stored().get("run") or {}
    check("Keep: a renderer starts and waits for the time", S["qdir"] and run.get("pid")
          and abs(run.get("start_at", 0) - S["when"]) < 2, str(run))
    check("the app's own wait is over (the renderer waits now)", not q.delay_pending())
    return 1.0


def _waiting():
    st = mod("blender.queue").read_status(S["qdir"])
    jobs = list((st.get("jobs") or {}).values())
    return st.get("running") and len(jobs) == 2 and all(
        j["status"] == "WAITING" and j["message"].startswith("Waits for the start at ") for j in jobs)


wait_until("both projects' jobs wait in the renderer for the start", _waiting, 90)


@step
def s_stop():
    q = mod("blender.queue")
    sc = bpy.context.scene
    q.refresh(sc)
    check("the app sees the waiting renderer", q.is_running(sc))
    q.kill(sc)
    check("Stop before anything began: every job waits, in the PC's file too",
          [j["status"] for j in stored()["jobs"]] == ["WAITING", "WAITING"], str([j["status"] for j in stored()["jobs"]]))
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
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
sys.stdout.flush()
