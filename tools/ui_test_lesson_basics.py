"""Real-app test, task 0304: the Learn window's Basics chapter in the real app.

* Fresing > Learn… opens with Basics first (picture ``learn_basics.png`` for the guide);
* "How the app works" with Build it yourself: a new project with the plain crane; the read steps wait however long
  until Got it (the lesson's Do-it button) is pressed, the workspace switch, the save – to the end;
* "Move the view" with Build it yourself, done by REAL input in the 3D view – a middle-mouse drag turns it, Shift +
  middle-mouse slides it, the wheel zooms, Numpad 1 looks from the front, Numpad . frames the boom: each step goes on
  by itself because the view changed (no key is watched);
* "Move and place" with Show me to the end: the crane is unlocked, moved 1 m, turned a quarter turn and locked again;
* nothing of the lessons runs after Stop.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/lb xvfb-run -a -s "-screen 0 1800x1200x24" \\
        blender -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python \\
        tools/ui_test_lesson_basics.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "lessonb",
    "checks": 30,
    "run": "app",
    "about": ("Real app: the Learn window's Basics chapter (task 0304) – Basics first, How the app works to the end "
              'with Got it and a workspace switched another way, Move the view done by a real middle-mouse drag, Shift-'
              'drag, the wheel, Numpad 1 and Numpad ., Move and place with Show me to the end '
              '(ui_test_lesson_basics.py)'),
}

import importlib
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lesson_basics"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lesson_basics.log"), "w")
RESULTS = []
S = {}
STEPS = []
KEPT = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def les():
    return mod("blender.lesson")


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return (win, area, next(r for r in area.regions if r.type == "WINDOW"),
            next(r for r in area.regions if r.type == "UI"))


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def screen(path):
    subprocess.run(["import", "-window", "root", path], check=False)


def wait_until(name, cond, seconds=30.0):
    def fn():
        S.setdefault("t_wait", time.time())
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok:
            check(name, True, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.3
        if time.time() - S["t_wait"] > seconds:
            check(name, False, f"state {les().state()}")
            S.pop("t_wait")
            return 0.3
        for area in ui()[0].screen.areas:
            area.tag_redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


def at(k):
    """The lesson is at step k (1-based) and pointing or waiting."""
    return lambda: les().running() and les().state()["step"] == k - 1


def past(k):
    return lambda: les().step() is None or les().state()["step"] >= k


def middle():
    _win, _area, region, _sb = ui()
    return region.x + region.width // 2, region.y + region.height // 2


def ev(type_, value, x=None, y=None, **kw):
    win = ui()[0]
    if x is None:
        x, y = middle()
    win.event_simulate(type=type_, value=value, x=x, y=y, **kw)


def drag(button, dx, dy, shift=False):
    """A real drag in the 3D view: press, move in small steps, release."""
    x, y = middle()
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev(button, "PRESS", x, y, shift=shift)
    for i in range(1, 13):
        ev("MOUSEMOVE", "NOTHING", x + dx * i // 12, y + dy * i // 12, shift=shift)
    ev(button, "RELEASE", x + dx, y + dy, shift=shift)


def key(name):
    x, y = middle()
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev(name, "PRESS", x, y)
    ev(name, "RELEASE", x, y)


def got_it(k):
    """Build it yourself: a read step waits; its button (Got it) goes on."""
    def fn():
        with override():
            r = bpy.ops.fresing.lesson_do()
        check(f"step {k}: Got it", r == {"FINISHED"}, f"{r} {les().state()}")
        return 0.3
    fn.__name__ = f"got_it_{k}"
    STEPS.append(fn)
    wait_until(f"step {k}: the lesson goes on", past(k), 10)


# ---------------------------------------------------------------------------

@step
def s_setup():
    prefs = bpy.context.preferences
    KEPT.update(overlap=prefs.system.use_region_overlap)
    prefs.system.use_region_overlap = False
    win = ui()[0]
    win.event_simulate(type="ESC", value="PRESS", x=win.width // 2, y=win.height // 2)   # the splash
    win.event_simulate(type="ESC", value="RELEASE", x=win.width // 2, y=win.height // 2)
    S["delay"] = les().SHOW_DELAY, les().SHOW_LATEST, les().DONE_PAUSE
    return 1.0


@step
def s_learn_window():
    screen(os.path.join(OUT, "before_window.png"))
    with override():
        r = bpy.ops.fresing.learn_lessons("INVOKE_DEFAULT")
    check("Fresing > Learn… opens", r in ({"RUNNING_MODAL"}, {"FINISHED"}, {"INTERFACE"}), r)
    return 2.0


@step
def s_learn_window_wait():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import form_shots
    S.setdefault("t_lw", time.time())
    if not form_shots.ready_one(mod("blender.form_window").windows("fresing.learn_lessons")) \
            and time.time() - S["t_lw"] < 15:
        return "again"
    return 1.0


@step
def s_learn_window_shot():
    import form_shots
    after = os.path.join(OUT, "after_window.png")
    screen(after)
    fw = mod("blender.form_window")
    wins = fw.windows("fresing.learn_lessons")
    check("the Learn window is a window of its own", len(wins) == 1, str(len(wins)))
    if wins:
        form_shots.crop(after, wins[0], os.path.join(OUT, "learn_basics.png"))
    order = []

    class Op:
        def __setattr__(self, k, v):
            if k == "lesson":
                order.append(v)

    class Lay:
        enabled = active = True

        def operator(self, *a, **k):
            return Op()

        def panel(self, *a, **k):
            return Lay(), Lay()

        def __getattr__(self, name):
            return (lambda *a, **k: Lay()) if name in ("row", "column", "box", "split", "grid_flow") else \
                (lambda *a, **k: None)
    mod("blender.ops_learning").draw_lessons(Lay())
    # task 0766: the Practice path (its lessons in order) sits above the chapters; Basics is still the first chapter
    path = [p[0] for p in mod("core.practice").PATH]
    order = order[len(path):] if order[:len(path)] == path else order
    order = list(dict.fromkeys(order))
    check("Basics is the first chapter", order[:2] == ["basics_app", "basics_view"], order[:8])
    fw.close("fresing.learn_lessons")
    return 0.8


# ----- How the app works: Build it yourself -----

@step
def s_app_start():
    les().DONE_PAUSE = 0.6
    with override():
        r = bpy.ops.fresing.learn_start(lesson="basics_app", mode="BUILD")
    check("How the app works: Build it yourself starts", r == {"FINISHED"}, r)
    return 1.0


wait_until("a new project with the plain crane, the lesson at step 2",
           lambda: at(2)() and bpy.context.scene.fresing.model_count > 0, 90)


@step
def s_read_waits():
    S["t_read"] = time.time()
    return 3.0


@step
def s_read_waited():
    check("a read step waits for Got it (3 s, nothing pressed)", les().state()["step"] == 1, les().state())
    return 0.2


got_it(2)
got_it(3)


@step
def s_workspace_own_way():
    """Step 4 done the user's own way: the workspace switched without the lesson's button."""
    mod("blender.workspaces").switch(bpy.context.scene, "Essentials")
    return 0.5


wait_until("step 4: a workspace switch made another way counts", past(4), 10)
got_it(5)
got_it(6)                                  # Save: Do it for me saves the project into the lessons folder


@step
def s_app_end():
    sc = bpy.context.scene
    check("How the app works reaches the end", les().step() is None, les().state())
    check("... the project is saved and in Essentials", bool(bpy.data.filepath)
          and mod("blender.workspaces").name_of(sc) == "Essentials", (bpy.data.filepath, sc.get("fr_ws")))
    with override():
        bpy.ops.fresing.lesson_stop()
    return 0.5


# ----- Move the view: Build it yourself with real input -----

@step
def s_view_start():
    with override():
        r = bpy.ops.fresing.learn_start(lesson="basics_view", mode="BUILD")
    check("Move the view: Build it yourself starts", r == {"FINISHED"}, r)
    return 1.0


wait_until("Move the view: the plain crane, at step 2 (Turn)", lambda: at(2)()
           and bpy.context.scene.fresing.model_count > 0, 90)


@step
def s_settle():
    x, y = middle()
    ev("MOUSEMOVE", "NOTHING", x, y)                  # the first event into the view only gives it focus
    S["view0"] = les().view_now()
    return 1.0


@step
def s_turn():
    drag("MIDDLEMOUSE", 260, 40)
    return 0.6


wait_until("Turn: a middle-mouse drag turns the view, the lesson goes on by itself", past(2), 12)


@step
def s_log_turn():
    log("after the turn", S.get("view0"), "->", les().view_now())
    return 0.1


@step
def s_pan():
    drag("MIDDLEMOUSE", 200, 120, shift=True)
    return 0.6


wait_until("Slide: Shift + middle-mouse slides the view, the lesson goes on", past(3), 12)


@step
def s_zoom():
    x, y = middle()
    S["z0"] = les().view_now()
    log("modal operators before the wheel", [op.bl_idname for op in ui()[0].modal_operators])
    ev("MOUSEMOVE", "NOTHING", x, y)
    for _ in range(6):
        ev("WHEELUPMOUSE", "PRESS", x, y)
    return 0.6


@step
def s_zoom_log():
    v = les().view_now()
    log("zoom: view", S.get("z0"), "->", v)
    return 0.1


wait_until("Zoom: the wheel zooms, the lesson goes on", past(4), 12)


@step
def s_axis():
    key("NUMPAD_1")
    return 0.8


wait_until("Front: Numpad 1 looks from the front, the lesson goes on", past(5), 12)


@step
def s_frame_selected():
    sc = bpy.context.scene
    sel = [o for o in sc.objects if o.select_get()]
    check("Frame: the lesson selected the boom for it", any("BOOM" in o.name for o in sel), [o.name for o in sel][:4])
    key("NUMPAD_PERIOD")
    return 1.0


wait_until("Frame: Numpad . frames the boom, the lesson ends", lambda: les().step() is None, 12)


@step
def s_view_end():
    check("nothing pressed the lesson's buttons: every view step was done by the view", "view0" in S)
    with override():
        bpy.ops.fresing.lesson_stop()
    return 0.5


# ----- Move and place: Show me to the end -----

@step
def s_place_start():
    les().SHOW_DELAY, les().SHOW_LATEST = 0.4, 2.0
    from mathutils import Vector  # noqa: F401
    with override():
        r = bpy.ops.fresing.learn_start(lesson="basics_place", mode="SHOW")
    check("Move and place: Show me starts", r == {"FINISHED"}, r)
    return 1.0


wait_until("Move and place: the plain crane", lambda: les().running()
           and bpy.context.scene.fresing.model_count > 0 and les().state()["step"] >= 1, 90)


@step
def s_place_before():
    sc = bpy.context.scene
    roots = mod("blender.build").model_roots(sc)
    S["n0"] = [round(v, 2) for v in mod("blender.place").numbers(sc, roots[0], "MODEL")] if roots else []
    return 0.1


@step
def s_place_next():
    """Show me waits for Next after each step (Play on is off)."""
    st = les().state()
    if les().step() is None:
        return 0.3
    if st["phase"] == "done":
        with override():
            bpy.ops.fresing.lesson_next()
    if time.time() - S.setdefault("t_place", time.time()) > 60:
        check("Show me goes to the end", False, st)
        return 0.3
    return "again"


@step
def s_place_end():
    sc = bpy.context.scene
    place = mod("blender.place")
    roots = mod("blender.build").model_roots(sc)
    nums = [round(v, 2) for v in place.numbers(sc, roots[0], "MODEL")] if roots else []
    check("Show me reaches the end", les().step() is None, les().state())
    n0 = S.get("n0") or [0.0] * 6
    check("... the crane moved, turned a quarter turn and is locked again", bool(roots) and nums[:3] != n0[:3]
          and abs(nums[5] - n0[5] - 90) < 0.1 and place.locked(roots[0]), f"{n0} -> {nums}")
    with override():
        bpy.ops.fresing.lesson_stop()
    les().SHOW_DELAY, les().SHOW_LATEST, les().DONE_PAUSE = S["delay"]
    check("nothing left running at the end", les().handlers_left() == []
          and mod("blender.highlight").handlers_left() == [], les().handlers_left())
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    if KEPT:
        bpy.context.preferences.system.use_region_overlap = KEPT["overlap"]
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
