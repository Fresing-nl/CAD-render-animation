"""Real-app test, the Lay line window (task 0532e): on the cable-lay test line (test_lay.step) 4 Motion > Cables and
paths > Lay line… opens a window; from the empty list real clicks on its buttons – Find stations, Into the sea, Make the
cable – give one cable from the carousel to the seabed, as long as the list said. Without its tensioners the list marks
the two rows the fault lies between and offers the missing one; Make is one undo step and Ctrl+Z leaves the list; Pick in
the view takes real clicks on the model; Esc over the window closes it.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_lay_window.py
Pictures (empty, whole, refused, made; the screen and the window alone) and ui_test_lay_window.log go to $UITEST_OUT
(default ~/fresing_ui_test_lay_window).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "laywindow",
    "checks": 23,
    "run": "app",
    "about": ("Real app: the Lay line window – empty, Find stations, Into the sea and Make the cable by real clicks give one "
              "cable; a list without its tensioners marks the two rows and adds the missing ones; one undo "
              "step; Pick in the view; Esc closes (ui_test_lay_window.py)"),
}

import os
import subprocess
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import form_shots  # noqa: E402

MODEL = os.path.join(os.path.dirname(HERE), "tests", "data", "test_lay.step")
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lay_window"))
WIN = "fresing.lay_window"
FRAME = ((12800.0, 3000.0, 4000.0), (0.0, -1.0, 0.0))        # onto the first tensioner's frame, from the side
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lay_window.log"), "w")
RESULTS, STEPS, S = [], [], {}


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


def view():
    win, area, region = mod("blender.ops_setup").main_view()
    return win, area, region


def override(win=None):
    if win is None:
        win, area, region = view()
    else:
        area, region = form_shots.page(win)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def wins():
    return mod("blender.form_window").windows(WIN)


def W():
    return mod("blender.lay_window")


def rows():
    return [(r.kind, r.name) for r in W().plan(bpy.context.scene).rows]


def page():
    return mod("blender.ui_lay_window").view(bpy.context.scene)


def cable():
    return mod("blender.paths").find(bpy.context.scene, "Lay cable")


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def both(name):
    """The whole screen and the window alone (100 %)."""
    form_shots.crop(shot(name), wins()[0], os.path.join(OUT, name + "_window.png"))


def click(win, x, y):
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=20.0):
    def fn():
        S.setdefault("t_wait", time.time())
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s; {bpy.context.scene.fresing.last_message}"[:300])
            return 0.5
        return "again"
    fn.__name__ = "wait: " + name
    step(fn)


def _page_shot(name):
    dst = os.path.join(OUT, "_" + name + "_page.png")
    form_shots.crop(shot("_" + name), wins()[0], dst, trim=False)
    return dst


def _diff_box(a, b):
    got = subprocess.run(["convert", a, b, "-compose", "difference", "-composite", "-colorspace", "gray",
                          "-threshold", "8%", "-format", "%@", "info:"], capture_output=True, text=True).stdout.strip()
    try:
        wh, x, y = got.split("+")
        w, h = (int(v) for v in wh.split("x"))
    except ValueError:
        return None
    return None if w <= 1 or h <= 1 or h > 90 else (int(x) + w // 2, int(y) + h // 2)


def press(idname):
    """A real click on the window's button ``idname``: found by drawing it red (ui_lay_window.MARK)."""
    short = idname.split(".")[1]

    @step
    def plain():
        w = wins()[0]                                        # (the first click into the window may only focus it)
        click(w, *form_shots.title_point(w))
        redraw()
        return 0.5

    @step
    def marked():
        S["plain"] = _page_shot(short + "_plain")
        mod("blender.ui_lay_window").MARK[0] = idname
        redraw()
        return 0.5

    @step
    def go():
        got = _diff_box(S["plain"], _page_shot(short + "_marked"))
        mod("blender.ui_lay_window").MARK[0] = None
        redraw()
        if got is None:
            check(f"the button {short} is found in the window", False)
            return 0.3
        w = wins()[0]
        _area, reg = form_shots.page(w)
        click(w, reg.x + got[0], reg.y + reg.height - got[1])
        return 0.8


def look_from(eye_mm, direction):
    _w, area, _r = view()
    r3d = area.spaces.active.region_3d
    d = Vector(direction).normalized()
    r3d.view_perspective = "PERSP"
    r3d.view_rotation = d.to_track_quat("-Z", "Z" if abs(d.z) < 0.99 else "Y")
    r3d.view_distance = 1.0
    r3d.view_location = Vector(eye_mm) * 0.001 + d
    area.spaces.active.clip_start = 0.005
    area.tag_redraw()
    return r3d.view_location.copy()


def view_click(eye, direction):
    """A real click on the model in the main 3D view, along this ray."""
    @step
    def aim():
        S["aim"] = look_from(eye, direction)
        return 0.6

    @step
    def go():
        win, _area, region = view()
        co = view3d_utils.location_3d_to_region_2d(region, region.data, S["aim"])
        x, y = int(round(region.x + co.x)), int(round(region.y + co.y))
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 4, y=y + 2)
        click(win, x, y)
        return 1.0


def undo(redo=False):
    with override():
        (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()


@step
def s_start():
    win, area, _r = view()
    for v in ("PRESS", "RELEASE"):
        win.event_simulate(type="ESC", value=v, x=area.x + 30, y=area.y + 30)       # the splash swallows keys
    p = mod("blender.prefs").get()
    p.window_places = ""
    mod("blender.ops_make").forget_places()
    bpy.context.preferences.system.use_region_overlap = False
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    return 1.0


wait_until("the test line is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


@step
def s_open():
    bpy.ops.ed.undo_push(message="Ready")
    mod("blender.panels").open_to("FRESING_PT_cables")
    _w, area, _r = view()
    area.spaces.active.shading.type = "SOLID"
    r3d = area.spaces.active.region_3d
    r3d.view_rotation = Vector((-0.45, 1.0, -0.42)).to_track_quat("-Z", "Z")
    r3d.view_location, r3d.view_distance = (11.0, 0.0, 2.5), 26.0
    with override():
        r = bpy.ops.fresing.lay_window("INVOKE_DEFAULT")
    check("Lay line… opens its window", r == {"FINISHED"}, str(r))
    return 0.5


wait_until("… and its page fills it", lambda: form_shots.ready_one(wins()), 20)


@step
def s_empty():
    v = page()
    check("an empty list says what to press, and is no error", rows() == [] and v["state"] == "wait"
          and "Find stations" in v["sentence"], v["sentence"])
    both("lay_window_empty")
    return 0.3


press("fresing.lay_find")
wait_until("a click on Find stations lists the line: carousel, sheave, two tensioners, two rollers, chute",
           lambda: [k for k, _n in rows()] == ["SPOOL", "SHEAVE", "TENSIONER", "TENSIONER", "ROLLER", "ROLLER", "CHUTE"], 10)
press("fresing.lay_sea")
wait_until("a click on Into the sea adds the sea as the last row", lambda: rows()[-1][0] == "SEA" and len(rows()) == 8, 10)


@step
def s_whole():
    v = page()
    S["total"] = W().check(bpy.context.scene).total
    check("the whole line fits but bends too tight: a warning sign; its lengths beside each other", v["state"] == "tight" and "on the reel 228 m" in v["lengths"],
          v["sentence"] + " | " + v["lengths"])
    check("nothing of the project changed", len(bpy.context.scene.fresing.cables) == 0)
    redraw()
    return 0.6


@step
def s_whole_shot():
    both("lay_window_whole")
    for _k in range(2):
        with override(wins()[0]):
            bpy.ops.fresing.lay_row("EXEC_DEFAULT", True, index=2)
            if W().plan(bpy.context.scene).picked != 2:
                bpy.ops.fresing.lay_row("EXEC_DEFAULT", True, index=2)
            bpy.ops.fresing.lay_remove("EXEC_DEFAULT", True)
    W().plan(bpy.context.scene).picked = -1
    redraw()
    return 0.8


@step
def s_refused():
    v = page()
    check("without the tensioners the two rows are marked", [r[0] for r in v["rows"] if r[6]] == [2, 3]
          and v["state"] == "wrong", str([r[0] for r in v["rows"] if r[6]]))
    check("… the sentence says into what, where, and what to add", "'TRACK PAD'" in v["sentence"]
          and "Add 'TENSIONER' between rows 2 and 3" in v["sentence"], v["sentence"])
    both("lay_window_refused")
    return 0.3


press("fresing.lay_fix")
wait_until("a click on the button in the sentence adds the first tensioner", lambda: len(rows()) == 7, 10)


@step
def s_second():
    if W().check(bpy.context.scene).fault is not None:       # (the second one: the same button once more)
        with override(wins()[0]):
            bpy.ops.fresing.lay_fix("EXEC_DEFAULT", True)
    else:
        with override(wins()[0]):
            bpy.ops.fresing.lay_find("EXEC_DEFAULT", True)
            bpy.ops.fresing.lay_sea("EXEC_DEFAULT", True)
    check("the line fits again", page()["state"] == "tight" and len(rows()) == 8, str(rows()))
    return 0.5


press("fresing.lay_make")
wait_until("a click on Make the cable makes it", lambda: cable() is not None, 30)


@step
def s_made():
    item = cable()
    paths = mod("blender.paths")
    check("one cable from the carousel into the sea", len(bpy.context.scene.fresing.cables) == 1 and item.b_kind == "SEA"
          and item.a_kind == "SPOOL" and len(bpy.context.scene.fresing.spools) == 1)
    check("as long as the list said: 119.50 m", abs(float(item.length) - 119.50) < 0.010,
          f"{float(item.length):.3f} m")
    v = page()
    check("the window shows it: 0532d's pull at the stations, Update waits for a change",
          v["cable"] == "Lay cable" and "kN" in v["rows"][0][5] and not v["changed"], str(v["rows"][0]))
    S["msg"] = paths.label(item)
    redraw()
    return 0.8


@step
def s_made_shot():
    both("lay_window_made")
    undo()
    return 1.0


@step
def s_undone():
    check("one Ctrl+Z takes the whole cable back, the list stays", len(bpy.context.scene.fresing.cables) == 0
          and len(bpy.context.scene.fresing.spools) == 0 and len(bpy.context.scene.fresing.joints) == 0
          and len(rows()) == 8, f"{len(bpy.context.scene.fresing.joints)} joints, {rows()}")
    undo(redo=True)
    return 1.0


@step
def s_redone():
    check("Ctrl+Shift+Z brings it back", cable() is not None and W().shown(bpy.context.scene) == "Lay cable")
    with override(wins()[0]):
        mod("blender.form_window").data(WIN).cable = "NEW"
    check("New cable starts an empty list", rows() == [])
    undo()                                                   # (a made cable hides the CAD coil: nothing to click there)
    return 1.0


@step
def s_new():
    with override(wins()[0]):
        if rows():
            mod("blender.form_window").data(WIN).cable = "NEW"
        p = W().plan(bpy.context.scene)
        p.rows[:] = []
        p.picked = -1
        W().touched(p)
    log("list", rows())
    redraw()
    return 0.5


press("fresing.lay_pick")
wait_until("a click on Pick in the view starts picking in the main 3D view",
           lambda: mod("blender.hover").active() and "Click where the cable starts" in mod("blender.ops_drawn").BANNER["text"],
           10)
view_click((19270.0, -206.0, 5000.0), (0.0, 0.0, -1.0))
view_click((16000.0, 0.0, 3400.0), (0.9979, 0.0, -0.0647))
view_click(*FRAME)


@step
def s_picked():
    check("three clicks: the carousel, the sheave, the whole tensioner by its frame", rows() ==
          [("SPOOL", "CABLE COIL"), ("SHEAVE", "GUIDE SHEAVE"), ("TENSIONER", "TENSIONER")], str(rows()))
    win, _a, region = view()
    for v in ("PRESS", "RELEASE"):
        win.event_simulate(type="RET", value=v, x=region.x + 200, y=region.y + 200)
    return 1.0


@step
def s_pick_done():
    check("Enter ends the picking, the rows stay", not mod("blender.hover").active() and len(rows()) == 3)
    form_shots.key(wins()[0], "ESC")
    return 1.0


@step
def s_closed():
    check("Esc over the window closes it", not wins())
    return 0.3


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = True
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
        return 0.4
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
