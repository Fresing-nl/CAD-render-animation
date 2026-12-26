"""Real-app test, task 0685 (review 0667 anim #5, the 0565 rule): Ctrl+Z, Ctrl+Shift+Z and Edit > Undo WHILE the
realistic take-apart's job ("Work out the ways out", ``fresing.xv_realistic``) runs. The job ends itself at the undo
(what Blender's own tools do: end the tool, then undo) and writes nothing, the undo goes on as asked, and the job never
pushes a step of its own afterwards – so the three marked steps before Explode are all kept (before 0685 the job placed
its pieces on the undone state and its own step wiped the redo: Mark 3 lost).

The job runs from 150 pieces up; here it is forced on the test sequence model's spindle unit (``freeways.big`` patched to
True, ``freeways.steps`` slowed: 0.1 s per yield) so it runs long enough to press keys. Three rounds by default
(``FREEWAYS_UNDO_ROUNDS``).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/fwu xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_freeways_undo.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number of checks
# this script reports.
META = {
    "key": "freewaysundo",
    "checks": 15,
    "run": "app",
    "about": ("Real app: Ctrl+Z / Ctrl+Shift+Z / Edit > Undo while 'Work out the ways out' runs – the job ends itself, "
              "places nothing, and the steps before Explode are kept (ui_test_freeways_undo.py)"),
}

import importlib
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_freeways_undo"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_sequence.step")
ROUNDS = int(os.environ.get("FREEWAYS_UNDO_ROUNDS", "3"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_freeways_undo.log"), "w")
RESULTS = []
S = {}
STEPS = []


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


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def ob(name):
    return next(o for o in bpy.context.scene.objects if o.get("fr_name") == name)


def moved():
    """How many parts stand off their CAD place (the job's result would move them)."""
    bpy.context.view_layer.update()
    n = 0
    for o in bpy.context.scene.objects:
        if o.get("fr_kind") in ("part", "assembly") and o.name in S["cad"]:
            if [round(v, 5) for v in o.matrix_world.translation] != S["cad"][o.name]:
                n += 1
    return n


def state():
    sc = bpy.context.scene
    return {"mark": sc.get("fr_mark"), "moved": moved(), "running": mod("blender.freeways").running()}


def press_z(shift=False):
    win, area, region = view()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="Z", value="PRESS", ctrl=True, shift=shift)
    win.event_simulate(type="Z", value="RELEASE", ctrl=True, shift=shift)


@step
def s_splash():
    win0().event_simulate(type="ESC", value="PRESS")
    win0().event_simulate(type="ESC", value="RELEASE")
    return 1.0


@step
def s_import():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if not any(o.get("fr_name") == "SPINDLE.UNIT" for o in sc.objects):
        if time.time() - S["t"] < 120:
            return "again"                  # the import is still running
    xv = mod("blender.xviews")
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Realistic", ob("SPINDLE.UNIT")["fr_uid"], "REALISTIC"
    xv._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xv._S["quiet"] = False
    fw = mod("blender.freeways")
    fw.big = lambda scene, view: True
    real = fw.steps

    def slow(scene, view, helpers=None):
        for p in real(scene, view, helpers):
            for _k in range(3):
                time.sleep(0.1)
                yield p
    fw.steps = slow
    bpy.context.view_layer.update()
    S["cad"] = {o.name: [round(v, 5) for v in o.matrix_world.translation] for o in sc.objects
                if o.get("fr_kind") in ("part", "assembly")}
    check("the test model is imported, a realistic view on the spindle unit", len(S["cad"]) > 5, str(len(S["cad"])))
    return 0.5


def _start(label):
    sc = bpy.context.scene
    fw = mod("blender.freeways")
    fw.forget()
    for k in (1, 2, 3):                     # three marked steps: a Ctrl+Z during the job must not lose them
        sc["fr_mark"] = k
        with override():
            bpy.ops.ed.undo_push(message=f"Mark {k}")
    S["before"] = state()
    with override():
        res = bpy.ops.fresing.xv_explode("INVOKE_DEFAULT", True)
    ok = fw.running() and S["before"] == {"mark": 3, "moved": 0, "running": False}
    return ok, f"{res}, running {fw.running()}, before {S['before']}"


def key_round(r):
    label = f"round {r}"

    @step
    def s_start():
        ok, why = _start(label)
        check(f"{label}: Explode starts the job (a modal)", ok, why)
        return 0.6

    @step
    def s_z():
        log(f"{label} mid job: {state()}")
        press_z()
        return 0.5

    @step
    def s_after_z():
        now = state()
        log(f"{label} after Ctrl+Z: {now}")
        check(f"{label}: Ctrl+Z ends the job; nothing placed, Mark 3 kept (the Explode click undone)",
              now == {"mark": 3, "moved": 0, "running": False}, str(now))
        press_z(shift=True)
        return 2.0                          # longer than the job's next ticks: it must not come back or place pieces

    @step
    def s_after_redo():
        now = state()
        log(f"{label} after Ctrl+Shift+Z: {now}")
        with override():
            bpy.ops.ed.undo()
            bpy.ops.ed.undo()
        m2 = bpy.context.scene.get("fr_mark")
        with override():
            ok = bpy.ops.ed.redo.poll()
            if ok:
                bpy.ops.ed.redo()
        m3 = bpy.context.scene.get("fr_mark")
        check(f"{label}: Ctrl+Shift+Z – no crash, nothing placed, no job; the marks before are kept (→ Mark 2, redo → 3)",
              now == {"mark": 3, "moved": 0, "running": False} and m2 == 2 and ok and m3 == 3,
              f"{now}, undo twice {m2}, redo {ok} {m3}")
        return 0.5


for _r in range(1, ROUNDS + 1):
    key_round(_r)


@step
def s_menu_start():
    ok, why = _start("Edit > Undo")
    check("Edit > Undo: Explode starts the job", ok, why)
    return 0.6


@step
def s_menu_undo():
    """Undo from the Edit menu (no key the job can see): the job ends at its next tick and writes nothing."""
    with override():
        bpy.ops.ed.undo()
    return 2.0


@step
def s_menu_after():
    now = state()
    log(f"Edit > Undo during the job, 2 s later: {now}")
    check("Edit > Undo during the job: it ends, nothing placed", now == {"mark": 3, "moved": 0, "running": False},
          str(now))
    with override():
        ok = bpy.ops.ed.redo.poll()
    check("Edit > Undo during the job: the redo is kept (no step of the job's own came after)", ok)
    return 0.5


@step
def s_whole():
    """And the job itself still works: Explode to the end places the pieces, one Ctrl+Z takes them back."""
    sc = bpy.context.scene
    fw = mod("blender.freeways")
    with override():
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.fresing.xv_explode("INVOKE_DEFAULT", True)
    S["t_job"] = time.time()
    return 1.0


@step
def s_whole_wait():
    fw = mod("blender.freeways")
    if fw.running() and time.time() - S["t_job"] < 120:
        return "again"
    n = moved()
    check("a job left to run places the pieces", not fw.running() and n > 0, f"{n} moved")
    with override():
        bpy.ops.ed.undo()
    check("one Ctrl+Z after the job takes them back", moved() == 0, f"{moved()} moved")
    return 0.5


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
    if r == "again":
        return 1.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
