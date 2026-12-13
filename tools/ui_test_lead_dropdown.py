"""Real-app test, task 0572d: the Lead motions drop-down's stop chips and "Show in the menu".

On the test crane: three lead motions, one of them hidden from the menu and one with stops. The drop-down lists only the
shown ones (+ "1 more not shown"), ◆ marks the composite, a chip per stop; the chip's operator plays the slider (a modal
run under the real window's timer) to the stop at the lead motion's pace; the Client view allows it (the lock lets the
operator through); one Ctrl+Z puts the slider back.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ld xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lead_dropdown.py
"""

META = {
    "key": "leaddropdown",
    "checks": 12,
    "run": "app",
    "about": ('Real app: the Lead motions drop-down lists only "Show in the menu" ones, ◆ on a composite, a chip per '
              'stop plays the slider there (also in the Client view), Ctrl+Z puts it back (ui_test_lead_dropdown.py)'),
}

import importlib
import math
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lead_dropdown"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lead_dropdown.log"), "w")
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


def override():
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


class Lay:
    def __init__(self, log_):
        self.log = log_
        self.ui_units_x = 0
        self.alignment = ""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def f(*a, **k):
            new = Lay(self.log)
            self.log.append((name, a, k, new))
            return new
        return f


def drawn():
    out = []
    mod("blender.ui_lead_motions").draw_menu(Lay(out), bpy.context)
    return out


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
    S["t_import"] = time.time()
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t_import"] < 120:
        return "again"
    check("the test crane is imported", sc.fresing.model_count > 0)
    tour, crane = mod("blender.tour"), mod("blender.lessons.crane")
    LM, core = mod("blender.lead_motions"), mod("core.lead_motions")
    tour._boom_joint(sc)
    crane._trolley(sc)
    boom = LM.add(sc, "Boom up", [core.Row("Boom", 0.0, math.radians(30))])
    trol = LM.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")])
    comp = LM.add(sc, "Set up")
    LM.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    LM.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    LM.set_stops(comp, [core.Stop("Stowed", 0.0), core.Stop("Working", 80.0)])
    comp.seconds = 1.0
    trol.in_menu = False
    S["i"] = list(sc.fresing.lead_motions).index(comp)
    return 1.0


@step
def s_menu():
    log_ = drawn()
    texts = [k.get("text", "") for n, a, k, _ in log_ if n == "label"]
    check("the drop-down lists the shown ones, not the hidden", "Boom up" in texts and "Trolley out" not in texts, str(texts))
    check("a composite has the diamond", "◆ Set up" in texts)
    check('"1 more not shown" line', "1 more not shown" in texts)
    chips = [(k.get("text"), o.stop) for n, a, k, o in log_ if n == "operator" and a[0] == "fresing.lead_play_to_stop"]
    check("a chip per stop", chips == [("Stowed", "Stowed"), ("Working", "Working")], str(chips))
    return 0.5


@step
def s_chip_plays():
    sc = bpy.context.scene
    comp = sc.fresing.lead_motions["Set up"]
    comp.position = 0.0
    with override():
        res = bpy.ops.fresing.lead_play_to_stop("INVOKE_DEFAULT", index=S["i"], stop="Working")
    check("the chip starts playing", res == {"RUNNING_MODAL"}, str(res))
    return 2.5


@step
def s_chip_there():
    sc = bpy.context.scene
    comp = sc.fresing.lead_motions["Set up"]
    check("the slider stands at the stop", abs(comp.position - 80.0) < 1e-3, f"{comp.position:.2f}")
    chips = [(k.get("depress")) for n, a, k, o in drawn() if n == "operator" and a[0] == "fresing.lead_play_to_stop"]
    check("its chip is pressed", chips == [False, True], str(chips))
    return 0.5


@step
def s_client():
    sc = bpy.context.scene
    mod("blender.workspaces").switch(sc, "Client view")
    return 1.5


@step
def s_client_chip():
    sc = bpy.context.scene
    lock = mod("blender.lock")
    comp = sc.fresing.lead_motions["Set up"]
    check("the Client view is on", lock.ON[0])
    with override():
        ok = bpy.ops.fresing.lead_play_to_stop.poll()
        res = bpy.ops.fresing.lead_play_to_stop("EXEC_DEFAULT", True, index=S["i"], stop="Stowed")
    check("the Client view lets the chip through", ok and res == {"FINISHED"}, str(res))
    check("the Client view's chip moved the slider", abs(comp.position) < 1e-3, f"{comp.position:.2f}")
    mod("blender.workspaces").switch(sc, "All functions")
    return 1.5


@step
def s_undo():
    sc = bpy.context.scene
    comp = sc.fresing.lead_motions["Set up"]
    with override():
        bpy.ops.fresing.lead_play_to_stop("EXEC_DEFAULT", True, index=S["i"], stop="Working")
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.fresing.lead_play_to_stop("EXEC_DEFAULT", True, index=S["i"], stop="Stowed")
    moved = abs(comp.position) < 1e-3
    with override():
        bpy.ops.ed.undo()
    comp = bpy.context.scene.fresing.lead_motions["Set up"]
    check("Ctrl+Z puts the slider back at the stop before", moved and abs(comp.position - 80.0) < 1e-3,
          f"{comp.position:.2f}")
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
