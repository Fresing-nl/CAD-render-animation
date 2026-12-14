"""Real-app test, task 0572d: the Lead motions drop-down's stop chips and "Show in the menu".

On the test crane: three lead motions, one of them hidden from the menu and one with stops. The drop-down lists only the
shown ones (+ "1 more not shown"), ◆ marks the composite, a chip per stop; the chip's operator plays the slider (a modal
run under the real window's timer) to the stop at the lead motion's pace; the Client view allows it (the lock lets the
operator through); one Ctrl+Z puts the slider back. Task 0685: Ctrl+Z / Ctrl+Shift+Z / Edit > Undo WHILE ▶, a stop chip
or Test plays on a built animation (the 0565 rule) – the play ends itself, the undo goes back to before it, the redo
brings its stop back and the three marked steps before it are kept.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ld xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/ui_test_lead_dropdown.py
"""

META = {
    "key": "leaddropdown",
    "checks": 30,
    "run": "app",
    "about": ('Real app: the Lead motions drop-down lists only "Show in the menu" ones, ◆ on a composite, a chip per '
              'stop plays the slider there (also in the Client view), Ctrl+Z puts it back, Ctrl+Z while a play runs ends it and undoes it (ui_test_lead_dropdown.py)'),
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


# ---------------------------------------------------------------------------
# task 0685: Ctrl+Z while a play runs (the 0565 rule). The play ends itself and the undo goes back to before it;
# Ctrl+Shift+Z brings the play's stop back; the steps before the play are kept (the redo is not wiped).
# ---------------------------------------------------------------------------

def joint_value(sc, name):
    j = next(j for j in sc.fresing.joints if j.name == name)
    return round(mod("blender.joints").get_value(j), 5)


def state():
    sc = bpy.context.scene
    comp = sc.fresing.lead_motions["Set up"]
    return {"pos": round(float(comp.position), 3), "built": bool(mod("blender.animation").has_keys(sc)),
            "mark": sc.get("fr_mark"), "boom": joint_value(sc, "Boom"), "trolley": joint_value(sc, "Trolley")}


def playing():
    return "Set up" in mod("blender.ops_lead_motions")._PLAYING


def press_z(shift=False):
    win = win0()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="Z", value="PRESS", ctrl=True, shift=shift)
    win.event_simulate(type="Z", value="RELEASE", ctrl=True, shift=shift)


@step
def s_anim():
    """A built animation with a lead motion step: a play takes the Build off while it moves (a datablock change)."""
    sc = bpy.context.scene
    a = sc.fresing.animations.add()
    a.name, a.fps = "Undo test", "25"
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.lead, b.lead_use_from = "LEAD", 0.0, 2.0, "Set up", False
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return 0.3


def _ready():
    sc = bpy.context.scene
    comp = sc.fresing.lead_motions["Set up"]
    mod("blender.lead_motions").set_position(comp, 0.0)
    comp.seconds = 3.0
    with override():
        res = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    for k in (1, 2, 3):                 # three marked steps: a Ctrl+Z during the play must not lose them
        sc["fr_mark"] = k
        with override():
            bpy.ops.ed.undo_push(message=f"Mark {k}")
    S["before"] = state()
    return res


def _start(label, op, kw):
    res = _ready()
    sc = bpy.context.scene
    kw = dict(kw, index=list(sc.fresing.lead_motions).index(sc.fresing.lead_motions["Set up"]))
    with override():
        r = getattr(bpy.ops.fresing, op)("INVOKE_DEFAULT", **kw)
    check(f"{label}: plays (a modal) on a built animation", r == {"RUNNING_MODAL"} and S["before"]["built"]
          and res == {"FINISHED"}, f"{r} {S['before']}")


def play_case(label, op, kw):
    @step
    def s_start():
        _start(label, op, kw)
        return 0.7

    @step
    def s_z():
        S["mid"] = state()
        log(f"{label} mid play: {S['mid']}")
        press_z()
        return 0.5

    @step
    def s_after_z():
        now = state()
        log(f"{label} after Ctrl+Z: {now}")
        check(f"{label}: Ctrl+Z ends the play", not playing() and S["mid"]["pos"] > 0.5, f"mid {S['mid']['pos']}")
        check(f"{label}: Ctrl+Z puts the project as before the play (slider, Build, joints, marks)",
              now == S["before"], f"{now} vs {S['before']}")
        S["undone"] = now
        press_z(shift=True)
        return 0.5

    @step
    def s_after_redo():
        now = state()
        log(f"{label} after Ctrl+Shift+Z: {now}")
        check(f"{label}: Ctrl+Shift+Z brings the play's stop back",
              not playing() and now["pos"] > 0.5 and now["mark"] == 3 and not now["built"], str(now))
        press_z()
        return 3.5                      # longer than the play: nothing may push a step of its own meanwhile

    @step
    def s_marks():
        sc = bpy.context.scene
        back = state()
        with override():
            bpy.ops.ed.undo()
        m2 = bpy.context.scene.get("fr_mark")
        with override():
            ok = bpy.ops.ed.redo.poll()
            if ok:
                bpy.ops.ed.redo()
        m3 = bpy.context.scene.get("fr_mark")
        check(f"{label}: the steps before the play are kept (Ctrl+Z → Mark 2, Ctrl+Shift+Z → Mark 3)",
              back == S["before"] and m2 == 2 and ok and m3 == 3, f"{back}, then {m2}, redo {ok} {m3}")
        return 0.5


play_case("Play", "lead_play", {})
play_case("Stop chip", "lead_play_to_stop", {"stop": "Working"})
play_case("Test", "lead_test", {})


@step
def s_menu_undo_start():
    _start("Edit > Undo", "lead_play", {})
    return 0.7


@step
def s_menu_undo():
    """Undo from the Edit menu (no key the play can see): the play ends at once and pushes no step of its own."""
    with override():
        bpy.ops.ed.undo()
    S["menu"] = state()
    return 3.5


@step
def s_menu_undo_after():
    now = state()
    log(f"Edit > Undo during the play: {S['menu']}, 3.5 s later {now}")
    check("Edit > Undo during a play: the play ends there and then", not playing() and now == S["menu"]
          and now["mark"] == 2, str(now))
    with override():
        ok = bpy.ops.ed.redo.poll()
        if ok:
            bpy.ops.ed.redo()
    check("Edit > Undo during a play: Ctrl+Shift+Z still brings Mark 3 back", ok
          and bpy.context.scene.get("fr_mark") == 3, f"redo {ok}, mark {bpy.context.scene.get('fr_mark')}")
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
