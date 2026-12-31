"""Real-app test, task 0863e: the real sun and its north arrow, with the mouse.

The test crane on the quay, Rotterdam's harbour (a pasted link), seen from above:

* the arrow is drawn beside the machine; the mouse on its N finds it;
* press on the N and drag: north turns (nothing is written before the release), the sky follows; one Ctrl+Z puts it back;
* the right-click menu's North to the right; X hides the arrow, Ctrl+Z brings it back;
* the panel with its row ticked draws; the Client view shows no arrow and takes no press.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_real_sun.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_real_sun)."""

META = {
    "key": "realsun",
    "checks": 13,
    "run": "app",
    "about": ("Real app: Real sun for this place – the north arrow turned with the mouse, its menu, X, one Ctrl+Z per edit; "
              "the Client view and a typed weather report (ui_test_real_sun.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_real_sun"))
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_real_sun.log"), "w", encoding="utf-8")
RESULTS = []
S = {}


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


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def V():
    return mod("blender.drive_view")


def ev(t, value, xy, **kw):
    win = view()[0]
    kw = {k: int(v) if k == "x" or k == "y" else v for k, v in kw.items()}
    win.event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", xy=None, **kw):
    xy = xy or S["xy"]
    if char:
        ev(t, "PRESS", xy, unicode=char, **kw)
    else:
        ev(t, "PRESS", xy, **kw)
    ev(t, "RELEASE", xy, **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def px(p):
    """The window pixel of a world point."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _w, _a, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready):
    return ui_wait.more(what, ready)


def PS():
    return mod("blender.place_sun")


def w():
    return scene().fresing.weather


def side():
    return float(scene()["fr_wx_sun_az"])


def arrow():
    got = PS().SOURCE.shown(bpy.context)
    return got[0] if got else None


def hover():
    got = V().STATE["hover"]
    return got[2].id if got is not None and got[2] is not None else ("line",) if got is not None else None


def undo():
    key("ESC")
    key("Z", "z", ctrl=True)


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, _area, region = view()
    S["xy"] = (region.x + 300, region.y + 300)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_setup():
    ev("ESC", "RELEASE", S["xy"])
    with override():
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    return 2.0


@step
def s_scene():
    sc = scene()
    if not sc.fresing.model_count:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    sc.fresing.env_detail = "SIMPLE"
    sc.fresing.background = "QUAY"
    PS().set_up_example(sc)
    mod("blender.ui").fold_set("fr_real_sun_more", True)
    mod("blender.panels").open_to("FRESING_PT_scene")
    return 1.5


@step
def s_view():
    from mathutils import Euler
    ln = arrow()
    check("the arrow lies beside the machine", ln is not None and ln.north == 90.0)
    size = math.dist(ln.middle, ln.dots[0].at)
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = ln.middle
    r3.view_rotation = Euler((math.radians(50), 0.0, math.radians(20))).to_quaternion()
    r3.view_distance = 5.5 * size
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    return 1.5


@step
def s_hover():
    S["side"] = side()
    move(px(arrow().dots[0].at))
    return 0.6


@step
def s_press():
    if later("the N is seen", lambda: hover() == ("north",)):
        return "again"
    check("the mouse on the N finds it", True)
    grab("1_hover.png")
    ln = arrow()
    r = math.dist(ln.middle, ln.dots[0].at)
    ev("LEFTMOUSE", "PRESS", S["xy"])
    for a in (75, 55, 35, 15, 0):
        move(px((ln.middle[0] + r * math.cos(math.radians(a)), ln.middle[1] + r * math.sin(math.radians(a)), ln.middle[2])))
    return 0.8


@step
def s_drag_drawn():                                          # (without a graphics card the quay takes a while to draw)
    return 2.0


@step
def s_dragged():
    grab("2_drag.png")
    h = V().STATE["hold"]
    check("the arrow turns under the mouse, nothing is written yet", w().real_north == 90.0 and h is not None
          and abs(h.line.north) <= 2.0, str(getattr(getattr(h, "line", None), "north", None)))
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.6


@step
def s_released():
    if later("the drag is kept", lambda: V().STATE["hold"] is None):
        return "again"
    check("dragged to the right: north 0", abs(w().real_north) <= 2.0, str(w().real_north))
    check("the sun turned along", abs((side() - S["side"] + 90.0 + 180.0) % 360.0 - 180.0) <= 2.1, f"{S['side']:.1f} -> {side():.1f}")
    undo()
    return 1.2


@step
def s_undone():
    if later("undone", lambda: w().real_north == 90.0):
        return "again"
    check("one Ctrl+Z puts it back", abs(side() - S["side"]) < 0.01)
    with override():
        bpy.ops.fresing.sun_north("EXEC_DEFAULT", True, angle=180.0)
    check("the menu's North to the left", w().real_north == 180.0)
    undo()
    return 1.2


@step
def s_x():
    if later("undone too", lambda: w().real_north == 90.0):
        return "again"
    move((S["xy"][0] + 40, S["xy"][1] + 40))
    move(px(arrow().dots[0].at))
    return 0.6


@step
def s_x_press():
    if later("the N is seen again", lambda: hover() == ("north",)):
        return "again"
    key("X", "x")
    return 0.8


@step
def s_hidden():
    if later("the arrow is hidden", lambda: not w().real_arrow):
        return "again"
    check("X hides the arrow and nothing else", arrow() is None and w().real_sun and scene().fresing.model_count == 1)
    undo()
    return 1.2


@step
def s_back():
    if later("the arrow is back", lambda: w().real_arrow):
        return "again"
    check("Ctrl+Z brings it back", arrow() is not None)
    grab("3_panel.png")
    check("everything was drawn", not V().STATS, str(V().STATS))
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 0.8


@step
def s_client():
    move(px(PS().arrow_line(scene(), 90.0).dots[0].at))
    return 0.6


@step
def s_client_seen():
    check("the Client view takes hold of nothing", hover() is None and not bpy.ops.fresing.path_grab.poll())
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 0.8


@step
def s_report():
    form = bpy.context.window_manager.fresing_day
    S["old_sight"] = w().visibility
    form.shown, form.sight = True, 0.3
    return 0.6


@step
def s_use_report():
    grab("4_day_weather.png")
    check("typing leaves the sky alone", w().visibility == S["old_sight"] and S["old_sight"] != 300)
    with override():
        bpy.ops.fresing.day_weather("EXEC_DEFAULT", True)
    return 0.8


@step
def s_undo_report():
    S["used_sight"] = w().visibility
    undo()
    return 1.2


@step
def s_report_back():
    if later("the weather is back", lambda: w().visibility == S["old_sight"]):
        return "again"
    check("Use this weather changes sight and one Ctrl+Z puts it back",
          S["used_sight"] == 300 and w().real_sun and w().visibility == S["old_sight"])
    return 0.2


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
    if r == "again":
        return 0.08
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
