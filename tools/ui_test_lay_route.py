"""Real-app test, a lay route an engineer can click (task 0715, study 0665 F1 rows 1–4 and 23): the cable-lay test
line (test_lay.step) is imported and Draw cable route is started as its button starts it. While it picks: what to click
next is written in the 3D view; a drag on the navigation gizmo turns the view and a click on the view's header is not
taken as a missed click (the pick goes on). The coil and the guide sheave are clicked, a flat face of the hull says that
a click there ends the cable, then the deck rollers and the chute are clicked and Enter pressed: the route would run
through the first tensioner's track, so it is refused in a sentence that names the tensioner and Backspace – the pick
stays, the clicks stay, and the panel keeps the whole sentence. Backspace three times, one click on each tensioner's
frame (each takes its two cable rollers), the deck rollers and the chute again, Enter: one cable over the guide sheave,
the four cable rollers, the two deck rollers and the chute.

The clicks in the 3D view are real mouse events of the running picker.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_lay_route.py
Screenshots and ui_test_lay_route.log go to $UITEST_OUT (default ~/fresing_ui_test_lay_route).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "layroute",
    "checks": 15,
    "run": "app",
    "about": ("Real app: Draw cable route on the lay line (task 0715) – the prompt in the view, the gizmo and the "
              "header usable during the pick, a flat face says it ends the cable, a skipped tensioner refused in words "
              "(the pick and the clicks stay), one click per tensioner takes its rollers, the cable drawn "
              "(ui_test_lay_route.py)"),
}

import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_lay_route"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_lay.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_lay_route.log"), "w")
RESULTS = []
MM = 0.001
# side views of things that are not in paths.LAY_CLICKS: (eye (mm), direction, the part it must be)
HULL = ((16000.0, 0.0, 8000.0), (0.0, 0.0, -1.0), "HULL")
TENSIONERS = [((12800.0, 3000.0, 4000.0), (0.0, -1.0, 0.0), "BASE FRAME"),
              ((8900.0, 3000.0, 4000.0), (0.0, -1.0, 0.0), "BASE FRAME")]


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


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def ev(kind, value, x, y):
    bpy.context.window_manager.windows[0].event_simulate(type=kind, value=value, x=x, y=y)


def move(x, y):
    ev("MOUSEMOVE", "NOTHING", x, y)


def press(x, y):
    ev("LEFTMOUSE", "PRESS", x, y)
    ev("LEFTMOUSE", "RELEASE", x, y)


def key(k):
    win, area, region = ui()
    x, y = region.x + 400, region.y + 300
    ev(k, "PRESS", x, y)
    ev(k, "RELEASE", x, y)


def wiggle():
    win, area, region = ui()
    move(region.x + 300 + int(time.time()) % 7, region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def pixel(point):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(point))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def said():
    return bpy.context.scene.fresing.last_message


def banner():
    return mod("blender.ops_drawn").BANNER.get("text") or ""


def picking():
    return mod("blender.hover").active()


def look_from(eye_mm, direction):
    """The main view's eye at ``eye_mm`` looking along ``direction`` (perspective). Returns a point on the ray under
    the view's middle (m)."""
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    d = Vector(direction).normalized()
    r3d.view_perspective = "PERSP"
    r3d.view_rotation = d.to_track_quat("-Z", "Z" if abs(d.z) < 0.99 else "Y")
    r3d.view_distance = 1.0
    r3d.view_location = Vector(eye_mm) * MM + d
    area.spaces.active.clip_start = 0.005
    area.spaces.active.shading.type = "SOLID"
    redraw()
    return r3d.view_location.copy()


STEPS = []
S = {}


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    key("ESC")
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    bpy.context.preferences.system.use_region_overlap = False
    mod("blender.panels").open_to("FRESING_PT_cables")
    with override():
        r = bpy.ops.fresing.cable_draw("INVOKE_DEFAULT", True)
    check("Draw cable route starts its picker", r == {"RUNNING_MODAL"} and picking(), str(r))
    return 1.0


@step
def s_prompt_in_view():
    win, area, region = ui()
    od = mod("blender.ops_drawn")
    check("what to click is written in the 3D view (row 23)",
          banner().startswith("Click where the cable starts") and od.BANNER.get("area") == area.as_pointer(), banner())
    look_from((14000.0, -20000.0, 9000.0), (0.0, 1.0, -0.3))
    return 1.0


@step
def s_gizmo_drag():
    win, area, region = ui()
    S["rot"] = tuple(area.spaces.active.region_3d.view_rotation)
    size = bpy.context.preferences.view.gizmo_size_navigate_v3d * bpy.context.preferences.system.ui_scale
    x, y = region.x + region.width - int(0.5 * size) - 12, region.y + region.height - int(0.5 * size) - 12
    S["msg"] = said()
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 9):
        move(x - 10 * k, y - 4 * k)
    ev("LEFTMOUSE", "RELEASE", x - 80, y - 32)
    return 1.0


@step
def s_gizmo_done():
    win, area, region = ui()
    turned = tuple(area.spaces.active.region_3d.view_rotation) != S["rot"]
    check("a drag on the navigation gizmo turns the view during the pick (row 23)", turned)
    check("… and is no missed click: the pick goes on, nothing taken", picking() and "Missed" not in said()
          and banner().startswith("Click where the cable starts"), f"{said()} | {banner()}")
    header = next(r for r in area.regions if r.type == "HEADER")
    press(header.x + header.width // 2, header.y + header.height // 2)        # the header's empty middle
    return 1.0


@step
def s_header_done():
    check("a click on the view's header is no missed click either (row 23)", picking() and "Missed" not in said(),
          said())
    S["k"] = 0
    return 0.5


def aim_click(eye, direction, want, then_press=True):
    """Aim, move the mouse onto the middle, check the hover, click. Returns 'again' while it still works."""
    if not S.get("aimed"):
        S["aim"] = look_from(eye, direction)
        S["aimed"] = True
        return "again"
    x, y = pixel(S["aim"])
    if not S.get("moved"):
        move(x + 6, y + 3)
        move(x, y)
        S["moved"] = True
        return "again"
    h = mod("blender.hover").current()
    S["hover"] = (bpy.context.scene.objects[h.part].get("fr_name") if h is not None and h.part else "",
                  h.text if h is not None else "")
    if then_press:
        press(x, y)
    S["aimed"] = S["moved"] = False
    return None


def _click_step(name, index=None, view=None, then_press=True, after=None):
    def fn():
        if S.get("pending"):                    # the click was handled by now: check what it did
            S["pending"] = False
            log("clicked" if then_press else "hovered", S["want"], S["hover"], "|", said())
            if after:
                after(S["want"])
            return 0.3
        if index is not None:
            (eye, d), want = mod("blender.paths").LAY_CLICKS[index]
        else:
            eye, d, want = view
        r = aim_click(eye, d, want, then_press)
        if r:
            return r
        S["pending"], S["want"] = True, want
        return "again"
    fn.__name__ = f"s_{name}"
    step(fn)


_click_step("coil", 0)
_click_step("sheave", 1, after=lambda w: check("coil and guide sheave taken: the prompt counts one stop",
                                                banner().startswith("Taken: 'GUIDE SHEAVE'. 1 stop so far"), banner()))
_click_step("hull", view=HULL, then_press=False,
            after=lambda w: check("a flat face of the hull says a click there ENDS the cable (row 3)",
                                  S["hover"][0] == "HULL" and "ENDS the cable" in S["hover"][1], str(S["hover"])))
_click_step("deck1", 6)
_click_step("deck2", 7)
_click_step("chute", 8)


@step
def s_enter_refused():
    key("RET")
    return 1.5


@step
def s_refused():
    sc = bpy.context.scene
    od = mod("blender.ops_drawn")
    check("Enter without the tensioners: not drawn, the pick goes on (row 1)",
          len(sc.fresing.cables) == 0 and picking(), said())
    check("… refused in a sentence naming the tensioner and Backspace (rows 1, 2)",
          "'TENSIONER'" in said() and "Backspace" in said() and "TRACK PAD" in said(), said())
    check("… the whole sentence in the view and kept for the Cables and paths panel (row 4)",
          banner().startswith(said()) and "Find stations" in banner() and od.notice(sc) == said(), banner())
    redraw()
    return 1.0


@step
def s_refused_shot():
    shot("lay_route_refused")
    for _k in range(3):
        key("BACK_SPACE")
    return 1.0


@step
def s_backed():
    check("Backspace three times: back at the guide sheave", banner().startswith("1 stop so far"), banner())
    return 0.3


def _tensioner_says(n):
    def after(want):
        check(f"one click on tensioner {n} takes its 2 cable rollers (row 2)",
              "2 cable rollers taken" in banner() and "'TENSIONER'" in banner(), banner())
    return after


_click_step("tensioner1", view=TENSIONERS[0], after=_tensioner_says(1))
_click_step("tensioner2", view=TENSIONERS[1], after=_tensioner_says(2))
_click_step("deck1b", 6)
_click_step("deck2b", 7)
_click_step("chuteb", 8)


@step
def s_enter():
    key("RET")
    return 2.0


@step
def s_drawn():
    sc = bpy.context.scene
    cs = sc.fresing.cables
    names = [c.name for c in cs[0].contacts] if len(cs) else []
    check("Enter: one cable over the guide sheave, the four cable rollers, the deck rollers and the chute",
          names == ["GUIDE SHEAVE"] + ["CABLE ROLLER"] * 4 + ["DECK ROLLER"] * 2 + ["STERN CHUTE"], f"{names} {said()}")
    check("the pick has ended and its words left the view", not picking() and banner() == "", banner())
    return 0.5


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = True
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
    if r == "again":
        return 0.6
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
