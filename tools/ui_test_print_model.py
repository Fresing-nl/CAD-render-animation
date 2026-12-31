"""Real-app test, task 0871: File > Model for 3D printing… with real keys.

A plain crawler crane with its four joints. The window opens, says how big the model gets, what gets thicker and what is
left out; 1 : 100 is changed to 1 : 150 and the words follow; the joints are tried before Make; Return starts the making,
Esc cancels it (the program is gone, no temporary folder and no half set left); made again, the files are there and pass their check, the
second window opens with the joints that work; Esc closes it. Guide pictures of both windows when GUIDE_OUT is set.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_print_model.py
Screenshots and ui_test_print_model.log go to $UITEST_OUT (default ~/fresing_ui_test_print_model).
"""

META = {
    "key": "printmodel",
    "checks": 24,
    "run": "app",
    "about": ("Real app: File > Model for 3D printing: the window's words follow the scale, Return makes, Esc cancels the "
              "making, made again the crane slews, lifts and bends and the files pass their check; the second window lists "
              "the joints (ui_test_print_model.py)"),
}

import os
import subprocess
import sys
import tempfile
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_print_model"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_print_model.log"), "w")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_print_crane.step")
RESULTS = []
S = {}
TMP = tempfile.mkdtemp(prefix="fr_print é ")
OP = "fresing.print_model"
DONE = "fresing.print_result"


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


def fw():
    return mod("blender.form_window")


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


def invoke():
    with override():
        return bpy.ops.fresing.print_model("INVOKE_DEFAULT")


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def wins(op=OP):
    return fw().windows(op)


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
        redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():
    # a step of its own: an Esc sent in the same step reaches the import's modal handler and cancels it
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


wait_until("the machine is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


def ops():
    return mod("blender.ops_print_model")


def temp_folders():
    return [f for f in os.listdir(tempfile.gettempdir()) if f.startswith("fresing_print_")]


@step
def s_project():
    sc = bpy.context.scene
    mod("blender.print_model").set_up_test_model(sc)
    s = sc.fresing.printing
    s.folder = TMP
    s.title = "Test crane" if os.environ.get("GUIDE_OUT") else "Crane é"
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "print project.blend"))
    r = invoke()
    check("it opens its window", r == {"FINISHED"}, str(r))
    return 0.5


wait_until("the window opens", lambda: form_shots.ready_one(wins()))


@step
def s_window():
    sc = bpy.context.scene
    r = ops().reading(bpy.context)
    S["100"] = ops().size_words(sc, r)[1]
    w = ops().before_words(sc, r)
    check("it says what gets thicker", any("DECK PLATE" in t for t in w["thick"]), str(w["thick"])[:200])
    check("it says what is left out", w["gone"] == ["20 × BOLT M24x80"], str(w["gone"]))
    name, what = ops().place_words(sc, 100.0)
    check("it says which folder it goes to", name.endswith("for 3D printing") and "nothing is replaced" in what, f"{name}: {what}")
    check("no joint is too small at 1 : 100", not w["joints"], str(w["joints"]))
    redraw()
    return 1.0


def tried():
    r = ops().reading(bpy.context)
    line = ops().trial_line(bpy.context.scene, r)
    if line != S.get("line"):
        S["line"] = line
        log("the line says:", line)
    return line[1] == "CHECKMARK" and "all 4 joints" in line[0]


wait_until("the joints are tried before Make, by themselves", tried, 90)       # task 1010


@step
def s_drawn():
    redraw()
    return 1.0


@step
def s_shot():
    path = shot("01_window")
    out = os.environ.get("GUIDE_OUT") or OUT
    form_shots.crop(path, wins()[0], os.path.join(out, "print_model.png"))
    sc = bpy.context.scene
    sc.fresing.printing.scale_pick = "150"
    now = ops().size_words(sc, ops().reading(bpy.context))[1]
    check("the words follow the scale", now != S["100"] and now.startswith("1 : 150"), f"{S['100']} -> {now}")
    form_shots.key(wins()[0], "RET")                  # Return = Make
    return 1.0


wait_until("Make closes the window and starts", lambda: not wins() and ops().STATE["running"], 30)


@step
def s_cancel():
    S["pid"] = ops().STATE["task"].proc
    win, area, _r = view()
    x, y = area.x + area.width // 2, area.y + area.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="ESC", value="PRESS", x=x, y=y)
    win.event_simulate(type="ESC", value="RELEASE", x=x, y=y)
    return 0.5


wait_until("Esc cancels the making", lambda: not ops().STATE["running"], 10)


@step
def s_cancelled():
    check("its program is gone", S["pid"].poll() is not None)
    check("no temporary folder is left", not temp_folders(), str(temp_folders()))
    left = [f for f in os.listdir(TMP) if f.startswith(("~", "Crane", "Test crane"))]
    check("no half set is left beside it", not left, str(left))
    check("it says so", "cancelled" in bpy.context.scene.fresing.last_message, bpy.context.scene.fresing.last_message)
    invoke()
    return 0.5


wait_until("opened again", lambda: form_shots.ready_one(wins()))


@step
def s_make():
    check("it kept the scale", bpy.context.scene.fresing.printing.scale_pick == "150")
    S["t"] = time.time()
    form_shots.key(wins()[0], "RET")
    return 1.0


wait_until("made", lambda: not ops().STATE["running"] and ops().STATE["result"], 240)


@step
def s_made():
    got, folder = ops().STATE["result"], ops().STATE["folder"]
    log(f"made in {time.time() - S['t']:.0f} s: {bpy.context.scene.fresing.last_message}")
    works = {j["name"] for j in got["joints"] if j["least"] is None or j["least"] > 0.1}
    check("the crane slews, lifts and bends", {"Slew", "Boom", "Boom bend", "Hook"} <= works, str(works))
    check("every file passes its check", not got["wrong"], str(got["wrong"]))
    missing = [f for f in got["files"] if not os.path.isfile(os.path.join(folder, f))]
    check("every file is there", got["files"] and not missing, str(missing))
    return 0.5


wait_until("the second window opens", lambda: form_shots.ready_one(wins(DONE)))


@step
def s_result():
    redraw()
    return 1.0


@step
def s_result_shot():
    path = shot("02_result")
    out = os.environ.get("GUIDE_OUT") or OUT
    form_shots.crop(path, wins(DONE)[0], os.path.join(out, "print_result.png"))
    form_shots.key(wins(DONE)[0], "ESC")
    return 1.0


wait_until("Esc closes it", lambda: not wins(DONE), 8)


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
