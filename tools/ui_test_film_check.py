"""Real-app test, the clash check before a render (task 0852h): the two-arm test model. Ctrl+F12 (Render animation) checks
the film first: the progress stands in the button's place, the question comes with Look / Render anyway; Look = the
worst row and its moment; Esc stops the check and starts nothing; Render anyway starts and is not asked again; a long
check goes on beside the render; a film without clashes starts by itself; Ctrl+Z after it all leaves a sound project.

The render itself is not started here (``queue.start`` is noted; ``ui_test_queue_pc.py`` renders for real).

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_film_check.py
Screenshots and ui_test_film_check.log go to $UITEST_OUT (default ~/fresing_ui_test_film_check).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "filmcheck",
    "checks": 16,
    "run": "app",
    "about": ("Real app: the clash check before a render – progress, the question, Look, Render anyway, Esc, beside the "
              "render (ui_test_film_check.py)"),
}

import math
import os
import subprocess
import sys
import time
import traceback

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

os.environ["FRESING_FILM_CHECK_TEST"] = "1"            # simulated clicks count as the user's here
os.environ["FRESING_NO_ESTIMATE"] = "1"                # the time question is ui_test's own business

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_film_check"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_clash.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_film_check.log"), "w")
RESULTS = []
STATE = {}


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
    sidebar = next(r for r in area.regions if r.type == "UI")
    return win, area, region, sidebar


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(_idname, _how="EXEC_DEFAULT", **kw):
    """Call an operator like a button press (with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)(_how, True, **kw)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def clash():
    return mod("blender.clash")


def settings():
    return bpy.context.scene.fresing.clash


def F():
    return mod("blender.film_check")


def fr():
    return bpy.context.scene.fresing


def key(k, ctrl=False, over=None):
    win, area, region, _sb = ui()
    x, y = region.x + 300, region.y + 300
    for v in ("PRESS", "RELEASE"):
        win.event_simulate(type=k, value=v, x=x, y=y, ctrl=ctrl)


def panel(which):
    """Show one panel and its rows."""
    try:
        ui()[3].active_panel_category = "Fresing"
    except (TypeError, AttributeError):
        pass
    mod("blender.panels").show_only((which,))
    redraw()


STARTED = []


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="normal")
    log("import", res, bpy.context.scene.fresing.last_message)
    return 1.0


@step
def s_wait():
    if fr().model_count == 0:
        return "wait"
    win, area, region, sb = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = Quaternion((1, 0, 0, 0))                    # from the top
    r3d.view_location = Vector((0.4, 0.25, 0.0))
    r3d.view_distance = 3.0
    area.spaces.active.shading.type = "SOLID"
    mod("blender.areas").set_regions(area, show_region_ui=True)
    sc = bpy.context.scene
    a = fr().animations.add()
    a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
    mod("blender.tour").clash_arms(sc, a)
    clean = fr().animations.add()
    clean.name, clean.tail, clean.fps = "Arm B turns", 0.0, "25"
    b = clean.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", "Arm B", 0.0, 1.0, math.radians(90)
    fr().animations_index = 0
    q = mod("blender.queue")

    def start(context, *_a, **_k):
        STARTED.append([j.animation for j in context.scene.fresing.queue if j.status == "WAITING"])
        return OUT
    q.start = start
    panel("FRESING_PT_animation")
    bpy.ops.ed.undo_push(message="Ready")
    return 1.0


@step
def s_press():
    F().TICK = 1e-6                                                 # one step a tick, so the progress is seen
    key("F12", ctrl=True)
    return 0.05


def asked():
    j = F().RUN["job"]
    return j is not None and j.phase == "ASK"


@step
def s_checking():
    j = F().RUN["job"]
    if j is not None and j.phase == "CHECK" and "bar" not in STATE and not j.building and j.progress > 0.1:
        STATE["bar"] = (j.progress, F().line(bpy.context.scene))
        shot("01_checking")
    if ui_wait.more("the question", asked):
        return "again"
    check("Ctrl+F12 checks first, with progress", "bar" in STATE and "Checking for clashes" in STATE["bar"][1],
          str(STATE.get("bar")))
    check("nothing rendered yet", not STARTED and not len(fr().queue))
    check("the question names clashes, depth and parts", fr().last_message.startswith("1 clash, 6.0 mm: ARM.")
          and " in ARM." in fr().last_message, fr().last_message)
    return 1.0


@step
def s_question():
    shot("02_question")
    key("ESC")                                                      # closes the menu, the row keeps the choice
    return 0.6


@step
def s_row():
    shot("03_question_row")
    check("the question stays on the row when its menu is closed", asked())
    bpy.context.scene.frame_set(1)
    r = op("fresing.film_check_look")
    sc = bpy.context.scene
    row = settings().rows[0]
    check("Look: the worst row, its moment, both parts red", r == {"FINISHED"} and settings().rows_index == 0
          and abs(sc.frame_current + sc.frame_subframe - row.deep) < 1e-3 and len(clash().red_names()) == 2,
          f"frame {sc.frame_current}, row {row.deep}")
    check("Look renders nothing", not STARTED and F().RUN["job"] is None)
    return 1.0


@step
def s_looked():
    shot("04_look")
    check("Look opened the list", mod("blender.panels").is_open("FRESING_PT_clash"))
    panel("FRESING_PT_animation")
    fr().animations[0].blocks[1].to_angle *= 0.999                  # changed: the next click checks again
    key("F12", ctrl=True)
    return 0.05


@step
def s_esc():
    j = F().RUN["job"]
    if ui_wait.more("the second check runs", lambda: F().RUN["job"] is not None and F().RUN["job"].progress > 0):
        return "again"
    check("a changed step is checked again", j is None or j.phase == "CHECK")
    key("ESC")
    return 0.4


@step
def s_esc_done():
    if ui_wait.more("Esc ended the check", lambda: F().RUN["job"] is None):
        return "again"
    check("Esc: no check, no render, the app is free", not STARTED and not clash().runtime(bpy.context.scene).get("running")
          and mod("blender.queue").busy_job(bpy.context.scene) == "", fr().last_message)
    key("F12", ctrl=True)
    return 0.05


@step
def s_again():
    if ui_wait.more("the question again", asked):
        return "again"
    key("ESC")
    return 0.5


@step
def s_anyway():
    op("fresing.film_check_anyway")
    if ui_wait.more("the render starts", lambda: STARTED):
        return "again"
    check("Render anyway starts the film once", STARTED == [["Arms meet"]], f"{STARTED}")
    fr().queue.clear()
    STARTED.clear()
    key("F12", ctrl=True)
    return 0.3


@step
def s_not_asked():
    if ui_wait.more("the accepted film starts", lambda: STARTED):
        return "again"
    check("accepted clashes are not asked again", STARTED == [["Arms meet"]] and F().RUN["job"] is None, f"{STARTED}")
    fr().queue.clear()
    STARTED.clear()
    fr().animations_index = 1
    key("F12", ctrl=True)
    return 0.2


@step
def s_clean():
    if ui_wait.more("the clean film starts", lambda: STARTED):
        return "again"
    check("no clash: it goes on without a click", STARTED == [["Arm B turns"]] and F().RUN["job"] is None, f"{STARTED}")
    fr().queue.clear()
    STARTED.clear()
    # a long check: the choice is there at once and the check goes on beside the render
    fr().animations_index = 0
    fr().animations[0].blocks[1].to_angle *= 0.999
    key("F12", ctrl=True)
    return 0.05


@step
def s_long():
    if ui_wait.more("the long check runs", lambda: F().RUN["job"] is not None and F().RUN["job"].progress > 0):
        return "again"
    j = F().RUN["job"]
    j.long, j.left = True, 240.0
    redraw()
    return 0.1


@step
def s_beside():
    if "long" not in STATE:
        STATE["long"] = F().line(bpy.context.scene)
        op("fresing.film_check_skip")
        STATE["gen"] = F().RUN["job"] is not None and F().RUN["job"].gen is not None
    if ui_wait.more("the render starts beside the check", lambda: STARTED):
        return "again"
    check("a long check: the render starts at once", STARTED == [["Arms meet"]] and STATE["gen"], STATE["long"])
    return 0.1


@step
def s_beside_asks():
    if ui_wait.more("the check beside tells what it found", asked):
        return "again"
    check("the check beside the render tells what it found", fr().last_message.startswith("'Arms meet': 1 clash"),
          fr().last_message)
    return 0.6


@step
def s_beside_row():
    key("ESC")
    shot("05_beside")
    panel("FRESING_PT_queue")
    return 0.8


@step
def s_queue_row():
    shot("06_queue")
    op("fresing.film_check_anyway")
    check("Let it render starts no second render", len(STARTED) == 1 and F().RUN["job"] is None, f"{STARTED}")
    for _k in range(3):
        key("Z", ctrl=True)
    return 1.0


@step
def s_undone():
    clean = [o.name for o in bpy.context.scene.objects if o.get("fr_name")]
    check("three Ctrl+Z after it: the project stands", len(clean) > 3 and len(fr().animations) == 2, f"{len(clean)} parts")
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_w = [0.0]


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
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()                                         # events keep the import's timer going
        return 0.5
    if r == "again":
        redraw()
        wiggle()
        return ui_wait.AGAIN
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
