"""Real-app test, the three doors to the ready-made camera moves (task 0854c): the right-click on a part in the 3D view
(Fly around this, Follow this), the + menu's "Camera moves" and the picture tiles of the Camera step's box. Each door is used with
real mouse and key events in the menu or popover itself; each makes one undo step.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_camera_doors.py
Screenshots and ui_test_camera_doors.log go to $UITEST_OUT (default ~/fresing_ui_test_camera_doors).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "cameradoors",
    "checks": 11,
    "run": "app",
    "about": ("Real app: the three doors to the ready-made camera moves – right-click a part ▸ Fly around this or Follow this, the + "
              "menu ▸ Camera moves ▸ Push in, the box's picture tiles; one undo step each (ui_test_camera_doors.py)"),
}

import os
import subprocess
import sys
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_camera_doors"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_camera_doors.log"), "w")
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
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def ev(type_, value, xy):
    ui()[0].event_simulate(type=type_, value=value, x=xy[0], y=xy[1])


def key(type_, xy):
    ev(type_, "PRESS", xy)
    ev(type_, "RELEASE", xy)


def part():
    build = mod("blender.build")
    return next(o for o in bpy.context.scene.objects if o.get(build.PROP_NAME) == "TROLLEY")


def pixel(point):
    _w, _a, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(point))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def film():
    anims = bpy.context.scene.fresing.animations
    return anims[bpy.context.scene.fresing.animations_index] if len(anims) else None


def steps_now():
    a = film()
    return [(b.kind, b.mv_kind, b.aim_name) for b in a.blocks] if a else []


def undo():
    with override():
        bpy.ops.ed.undo()


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    check("the extension is on", pkg() is not None)
    bpy.context.preferences.view.show_tooltips = False
    _w, area, region = ui()
    ev("ESC", "PRESS", (area.x + 30, area.y + 30))                     # the splash
    ev("ESC", "RELEASE", (area.x + 30, area.y + 30))
    return 1.0


@step
def s_import():
    with override():
        log("import", bpy.ops.fresing.import_step(filepath=MODEL, quality="draft"))
    return 3.0


@step
def s_ready():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.view3d.view_all()
        bpy.ops.ed.undo_push(message="Ready")
    return 1.5


@step
def s_right_click():
    ob = part()
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    centre = sum(pts, Vector()) / len(pts)
    STATE["xy"] = pixel(centre)
    ev("MOUSEMOVE", "NOTHING", STATE["xy"])
    return 0.5


@step
def s_press():
    key("RIGHTMOUSE", STATE["xy"])
    return 1.0


@step
def s_menu():
    if ui_wait.more("the menu on the trolley", lambda: mod("blender.context_menu").HIT["target"]):
        return "again"
    cm = mod("blender.context_menu")
    check("the right-click landed on the trolley", cm.HIT["target"] and "TROLLEY" in cm.HIT["target"], cm.HIT["target"])
    shot("right_click_menu")
    ev("MOUSEMOVE", "NOTHING", (STATE["xy"][0] - 60, STATE["xy"][1]))
    # Find in, Zoom to it, Pick from list, Hide, Show only this, Fly around this
    for _ in range(6):
        key("DOWN_ARROW", STATE["xy"])
    shot("right_click_chosen")
    key("RET", STATE["xy"])
    return 1.5


@step
def s_fly_around():
    if ui_wait.more("the Orbit step", lambda: steps_now()):
        return "again"
    got = steps_now()
    check("Fly around this: an Orbit round the trolley, one step", len(got) == 1 and got[0][:2] == ("CAMERA_MOVE", "ORBIT")
          and got[0][2].startswith("TROLLEY"), got)
    undo()
    return 1.0


@step
def s_fly_undone():
    if ui_wait.more("the Orbit taken off", lambda: not steps_now()):
        return "again"
    check("one Ctrl+Z takes it off again", steps_now() == [], steps_now())
    with override():
        bpy.ops.wm.call_menu(name="FRESING_MT_camera_moves_add")
    return 1.0


@step
def s_plus_menu():
    shot("plus_menu")
    _w, _a, region = ui()
    at = (region.x + 300, region.y + 300)
    for _ in range(2):                         # the menu opens with Orbit under the mouse: two down is Push in
        key("DOWN_ARROW", at)
    key("RET", at)
    return 1.5


@step
def s_plus_done():
    if ui_wait.more("the Push in step", lambda: steps_now()):
        return "again"
    got = steps_now()
    check("the + menu: Push in at the playhead", len(got) == 1 and got[0][:2] == ("CAMERA_MOVE", "PUSH_IN"), got)
    undo()
    return 1.0


@step
def s_plus_undone():
    if ui_wait.more("the Push in taken off", lambda: not steps_now()):
        return "again"
    check("one Ctrl+Z takes it off again", steps_now() == [], steps_now())
    with override():
        bpy.ops.fresing.block_add(kind="CAMERA_MOVE")
        bpy.ops.ed.undo_push(message="A step")
    area = ui()[1]
    area.spaces.active.show_region_ui = True
    with override():
        bpy.ops.wm.call_panel(name="FRESING_PT_camera_tiles", keep_open=True)
    return 1.5


@step
def s_tiles():
    shot("tiles")
    _w, _a, region = ui()
    at = (region.x + 300, region.y + 300)
    STATE["before"] = steps_now()
    key("HOME", at)                                             # the first tile: whether one is chosen as it opens depends on the test before (0836g)
    for _ in range(4):                                          # Orbit, Loop, Push in, Pull out, Crane up
        key("DOWN_ARROW", at)
    key("RET", at)
    return 1.5


@step
def s_tiles_done():
    if ui_wait.more("the step as a Crane up", lambda: [g[1] for g in steps_now()] == ["CRANE_UP"]):
        return "again"
    got = steps_now()
    check("a tile picks its move for the step", len(got) == 1 and got[0][1] == "CRANE_UP", got)
    check("... and the step was an Orbit before", STATE["before"][0][1] == "ORBIT", STATE["before"])
    key("ESC", (ui()[2].x + 300, ui()[2].y + 300))
    undo()
    return 1.0


@step
def s_tiles_undone():
    if ui_wait.more("the Orbit back", lambda: [g[1] for g in steps_now()] == ["ORBIT"]):
        return "again"
    got = steps_now()
    check("one Ctrl+Z gives the Orbit back", len(got) == 1 and got[0][1] == "ORBIT", got)
    return 0.3


@step
def s_follow_press():                                           # task 0854e: Follow this
    undo()                                                      # (the step the tiles worked on)
    ev("MOUSEMOVE", "NOTHING", STATE["xy"])
    return 1.0


@step
def s_follow_click():
    STATE["n"] = len(steps_now())
    mod("blender.context_menu").HIT["target"] = ""
    key("RIGHTMOUSE", STATE["xy"])
    return 1.0


@step
def s_follow_menu():
    if ui_wait.more("the menu on the trolley again", lambda: mod("blender.context_menu").HIT["target"]):
        return "again"
    ev("MOUSEMOVE", "NOTHING", (STATE["xy"][0] - 60, STATE["xy"][1]))
    # the menu opens on the entry used last (Fly around this): back to its top first, then down to Follow this
    key("HOME", STATE["xy"])
    for _ in range(7):
        key("DOWN_ARROW", STATE["xy"])
    shot("right_click_follow")
    key("RET", STATE["xy"])
    return 1.5


@step
def s_follow_done():
    if ui_wait.more("the Follow step", lambda: len(steps_now()) > STATE["n"]):
        return "again"
    got = steps_now()
    check("Follow this: a Follow of the trolley, one step more", len(got) == STATE["n"] + 1
          and any(g[1] == "FOLLOW" and g[2].startswith("TROLLEY") for g in got), got)
    undo()
    return 1.0


@step
def s_follow_undone():
    if ui_wait.more("the Follow taken off", lambda: len(steps_now()) == STATE["n"]):
        return "again"
    check("one Ctrl+Z takes it off again", len(steps_now()) == STATE["n"], steps_now())
    return 0.3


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
    if r == "again":                                     # the thing is not there yet: ask this step again
        return ui_wait.AGAIN
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
