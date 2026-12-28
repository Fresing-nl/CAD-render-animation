"""Real-app test, task 0777 (review RV1): a try, Ctrl+Z and Blender's timer autosave.

The test tour's crane is built; a try (Boom highest angle 80°) is opened with its button. Ctrl+Z takes the try and its
value back TOGETHER, Ctrl+Shift+Z brings both; the app's Save refuses while the try is open; Blender's own timer
autosave (which calls no save handler and writes the last undo step) is let run for real while the try is open; Reset
and Apply are one undo step each; and the autosave file, opened, holds the value from before the try and says so once.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_review_try.py
ui_test_review_try.log goes to $UITEST_OUT (default ~/fresing_ui_test_review_try).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "reviewtry",
    "checks": 26,
    "run": "app",
    "about": ("Real app: a try on the crane's Boom limit – Ctrl+Z / Ctrl+Shift+Z take the try and its value together, "
              "the app's Save refuses, Blender's timer autosave written with the try open opens with the old value "
              "and one line, Reset and Apply one undo step each (ui_test_review_try.py)"),
}

import glob
import json
import math
import os
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_review_try"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_review_try.log"), "w")
RESULTS = []
SNAP = {}
rad = math.radians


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


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def key(k, ctrl=False, shift=False):
    win, area, region = ui()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="PRESS", x=x, y=y)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="PRESS", x=x, y=y, ctrl=ctrl)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, ctrl=ctrl, shift=shift)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, ctrl=ctrl, shift=shift)
    if shift:
        win.event_simulate(type="LEFT_SHIFT", value="RELEASE", x=x, y=y, ctrl=ctrl)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="RELEASE", x=x, y=y)


def boom():
    return bpy.context.scene.fresing.joints.get("Boom")


def stamp():
    return "fr_try" in bpy.context.scene


def deg(v):
    return round(math.degrees(v), 3)


def agree(name, tried_deg):
    """The stamp and the value agree: a try open = the tried value, no try = the value from before."""
    st, v = stamp(), deg(boom().rot_max)
    if tried_deg is None:
        check(name, not st and v == SNAP["old"], f"stamp={st} value={v}° old={SNAP['old']}°")
    else:
        check(name, st and v == tried_deg, f"stamp={st} value={v}° tried={tried_deg}°")


def try_boom(value_deg):
    lk = mod("blender.review_things").link_to(bpy.context.scene, "joint", boom())
    with override():
        return bpy.ops.fresing.review_try("EXEC_DEFAULT", True, thing=json.dumps(lk), field="rot_max",
                                         value=json.dumps(rad(value_deg)))


def button(op):
    with override():
        return op("EXEC_DEFAULT", True)


def autosaves():
    roots = {tempfile.gettempdir(), os.path.dirname(bpy.app.tempdir.rstrip("/\\")),
             bpy.context.preferences.filepaths.temporary_directory or tempfile.gettempdir()}
    out = []
    for r in roots:
        out += glob.glob(os.path.join(r, "*autosave*.blend"))
    return out


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    key("ESC")                                          # closes the splash screen
    return 1.0


@step
def s_build():
    log("extension", pkg())
    tour = mod("blender.tour")
    ts = tour.SETS["crane"]
    folder = os.path.join(OUT, "crane")
    os.makedirs(folder, exist_ok=True)
    scene = tour._fresh(ts.models, folder, ts.quality)
    ts.build(tour.Build(scene, folder, "0777"))
    SNAP["project"] = os.path.join(OUT, "crane_try.blend")
    bpy.ops.wm.save_as_mainfile(filepath=SNAP["project"])
    return 1.0


@step
def s_ready():
    check("the crane has its Boom joint", boom() is not None)
    SNAP["old"] = deg(boom().rot_max)
    check("80° is another value than the Boom's own", SNAP["old"] != 80.0, f"{SNAP['old']}°")
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    return 0.5


@step
def s_open_try():
    res = try_boom(80)
    check("the try opens", res == {"FINISHED"}, str(res))
    agree("the try drives the Boom's limit", 80.0)
    line = mod("blender.review_try").blocked(bpy.context.scene)
    check("the gate names it", line == "A try is open: Boom highest angle 80° – Apply or Reset", line)
    return 0.5


@step
def s_undo_1():
    key("Z", ctrl=True)
    return 1.0


@step
def s_after_undo_1():
    agree("Ctrl+Z takes the try and its value back together", None)
    return 0.2


@step
def s_redo_1():
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_after_redo_1():
    agree("Ctrl+Shift+Z brings the try and its value together", 80.0)
    return 0.2


@step
def s_app_save():
    t0 = os.path.getmtime(SNAP["project"])
    res = button(bpy.ops.fresing.save)
    check("the app's Save waits while a try is open", res == {"CANCELLED"} and os.path.getmtime(SNAP["project"]) == t0,
          str(res))
    said = mod("blender.review_try").SAID[-1:] or [""]
    check("… and says which try", "Save" in said[0] and "Boom highest angle 80°" in said[0], said[0])
    res = button(bpy.ops.fresing.anim_build)
    check("Build & play waits too", res == {"CANCELLED"} and not mod("blender.animation").has_keys(bpy.context.scene),
          str(res))
    return 0.2


@step
def s_close_offer():
    key("ESC")                                          # the refusal's small window (Apply / Reset) closes
    return 0.5


@step
def s_close_offer_2():
    key("ESC")
    return 0.5


@step
def s_autosave_on():
    SNAP["autosaves"] = {p: os.path.getmtime(p) for p in autosaves()}
    SNAP["t_auto"] = time.time()
    fp = bpy.context.preferences.filepaths
    SNAP["prefs"] = (fp.use_auto_save_temporary_files, fp.auto_save_time)
    fp.use_auto_save_temporary_files = True
    fp.auto_save_time = 1                               # minutes: Blender's own timer, as on the owner's PC
    log("waiting for Blender's timer autosave (about a minute)")
    return 1.0


@step
def s_autosave_wait():
    new = [p for p in autosaves() if os.path.getmtime(p) > SNAP["t_auto"] and SNAP["autosaves"].get(p) !=
           os.path.getmtime(p)]
    if not new:
        if time.time() - SNAP["t_auto"] > 200:
            check("Blender's timer autosave was written", False, "none within 200 s")
            return 0.5
        return "wait"
    SNAP["auto"] = max(new, key=os.path.getmtime)
    check("Blender's timer autosave was written with the try open", stamp(), SNAP["auto"])
    fp = bpy.context.preferences.filepaths
    fp.use_auto_save_temporary_files, fp.auto_save_time = SNAP["prefs"]
    agree("the try stands after the autosave", 80.0)
    return 0.5


@step
def s_reset():
    res = button(bpy.ops.fresing.review_try_reset)
    check("Reset", res == {"FINISHED"}, str(res))
    agree("Reset puts the old value back", None)
    return 0.5


@step
def s_undo_reset():
    key("Z", ctrl=True)
    return 1.0


@step
def s_after_undo_reset():
    agree("Ctrl+Z after Reset: the try and its value come back together", 80.0)
    return 0.2


@step
def s_redo_reset():
    key("Z", ctrl=True, shift=True)
    return 1.0


@step
def s_after_redo_reset():
    agree("Ctrl+Shift+Z: Reset again", None)
    return 0.2


@step
def s_apply():
    res = try_boom(70)
    check("a second try opens", res == {"FINISHED"}, str(res))
    res = button(bpy.ops.fresing.review_try_apply)
    check("Apply", res == {"FINISHED"} and not stamp() and deg(boom().rot_max) == 70.0, str(res))
    folder = mod("blender.review_things").store(bpy.context.scene).folder
    lines = []
    for f in glob.glob(os.path.join(folder, "*.frreview")):
        with open(f, encoding="utf-8") as fh:
            lines += [json.loads(x) for x in fh if x.strip()]
    sets = [x for x in lines if x.get("e") == "record.set"]
    check("Apply wrote its record with the value read back", sets and abs(math.degrees(sets[-1]["b"]["written"]
                                                                                       if "b" in sets[-1] else
                                                                                       sets[-1]["written"]) - 70.0)
          < 1e-3, str(sets[-1:])[:300])
    return 0.5


@step
def s_undo_apply():
    key("Z", ctrl=True)
    return 1.0


@step
def s_after_undo_apply():
    agree("Ctrl+Z after Apply: the try is open again with its value", 70.0)
    return 0.2


@step
def s_undo_try():
    key("Z", ctrl=True)
    return 1.0


@step
def s_after_undo_try():
    agree("Ctrl+Z once more: before the try", None)
    return 0.2


@step
def s_open_autosave():
    if not SNAP.get("auto"):
        check("the autosave opens", False, "no autosave")
        return 0.5
    with override():
        bpy.ops.wm.open_mainfile(filepath=SNAP["auto"], load_ui=False)
    return 2.0


@step
def s_after_autosave():
    agree("the autosave opens with the value from before the try", None)
    msg = bpy.context.scene.fresing.last_message
    check("… and says so once", msg.startswith("This file was saved while a try was open (Boom highest angle 80°)")
          and "put back" in msg, msg)
    said = [x for x in mod("blender.review_try").SAID if x.startswith("This file was saved while a try was open")]
    check("one line, not two", len(said) == 1, str(len(said)))
    key("Z", ctrl=True)
    return 1.0


@step
def s_after_autosave_undo():
    agree("Ctrl+Z after opening it never brings the try back", None)
    check("Blender is still running", True)
    return 0.2


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_n = [0]
_w = [0.0]


def driver():
    if _n[0] >= len(STEPS):
        return None
    fn = STEPS[_n[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        win, area, region = ui()                         # events keep Blender's timers going
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7,
                           y=region.y + 300)
        return 2.0
    _w[0] = 0.0
    _n[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
