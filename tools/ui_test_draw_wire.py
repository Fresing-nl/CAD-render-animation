"""Real-app test, drawing a wire as a user clicks it (task 0851e, study 0830c rows 4, 5 and 7): the invented hoist
(test_hoist.step) – drum, deck sheave, the portal's sheave, the load. Three times the wire is drawn, the portal's sheave
clicked straight from its side, from the top beside the beam and from a corner: the text beside the mouse says that the
cable runs over it, the wire lies in the same groove each time. Then a wire that ends on the portal's post: with the
load on its own joint the panel's words are amber and name both, and the pipette + a click on the load moves the end
there. Then the lay line (test_lay_lesson.step) with the loading arm's guide sheave clicked on its top: Enter is refused
naming that sheave, key F turns it and the cable is drawn.

The clicks in the 3D view are real mouse events of the running pickers.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_draw_wire.py
Screenshots and ui_test_draw_wire.log go to $UITEST_OUT (default ~/fresing_ui_test_draw_wire).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "drawwire",
    "checks": 12,
    "run": "app",
    "about": ("Real app: Draw cable route on the hoist (task 0851e) – the portal's sheave clicked from the side, the top "
              "and a corner, an end that does not reach its load said and moved with the pipette, the wheel on the wrong "
              "side named and turned with F (ui_test_draw_wire.py)"),
}

import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_draw_wire"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
HOIST, LAY = (os.path.join(DATA, n) for n in ("test_hoist.step", "test_lay_lesson.step"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_draw_wire.log"), "w")
RESULTS = []
MM = 0.001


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


DRUM = ((9000.0, 0.0, 2000.0), (0.0, 0.0, -1.0))
UNDER = ((3000.0, 0.0, 100.0), (0.0, 0.0, 1.0))                 # the deck sheave from below, between its cheeks
LOAD = ((-250.0, 0.0, 2500.0), (0.0, 0.0, -1.0))
POST = ((0.0, 3000.0, 2500.0), (0.0, -1.0, 0.0))
HEAD = {"side": ((150.0, 3000.0, 4500.0), (0.0, -1.0, 0.0)), "top": ((180.0, 0.0, 6000.0), (0.0, 0.0, -1.0)),
        "corner": ((390.0, 675.0, 4590.0), (-1.2, -1.5, -0.4))}


def cable():
    cs = bpy.context.scene.fresing.cables
    return cs[len(cs) - 1] if len(cs) else None


@step
def s_start():
    key("ESC")
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=HOIST, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    bpy.context.preferences.system.use_region_overlap = False
    mod("blender.panels").open_to("FRESING_PT_cables")
    return 1.0


def aim(eye, direction, click=True, after=None, name=""):
    """Three steps: look there, move the mouse onto the middle, click (or only hover); then ``after()``."""
    def look():
        S["aim"] = look_from(eye, direction)
        return 0.8

    def hover():
        x, y = pixel(S["aim"])
        move(x + 6, y + 3)
        move(x, y)
        return 0.8

    def do():
        h = mod("blender.hover").current()
        S["hover"] = (h.part, h.text) if h is not None else ("", "")
        log(name, "hover", S["hover"])
        if click:
            press(*pixel(S["aim"]))
        return 1.0

    def done():
        log(name, "|", banner(), "|", said())
        if after is not None:
            after()
        return 0.3
    for fn in (look, hover, do, done):
        fn.__name__ = f"s_{name}_{fn.__name__}"
        step(fn)


def start(name):
    def fn():
        with override():
            r = bpy.ops.fresing.cable_draw("INVOKE_DEFAULT", True)
        log(name, r)
        return 1.0
    fn.__name__ = f"s_{name}_start"
    step(fn)


def _over_it(view):
    def after():
        check(f"the sheave seen from the {view}: the text says the cable runs over it (row 7)",
              S["hover"][0] == "SHEAVE.001" and "the cable runs over" in S["hover"][1], str(S["hover"]))
    return after


def _drawn(view):
    def after():
        it = cable()
        got = [(c.kind, c.part.name, round(1000 * c.radius)) for c in it.contacts] if it is not None else []
        check(f"… and the wire lies in its groove, on to the load ({view})",
              got[1:] == [("SHEAVE", "SHEAVE", 247), ("SHEAVE", "SHEAVE.001", 247)] and it.b_part is not None and it.b_part.name == "PUMP UNIT"
              and not picking(), f"{got} {said()}")
        if picking():                           # (so that the next view starts clean)
            key("ESC")
        if view == "corner":
            shot("draw_wire_corner")
        if it is not None:
            with override():
                bpy.ops.fresing.cable_remove("EXEC_DEFAULT", True)
    return after


for _view, _ray in HEAD.items():
    start(_view)
    aim(*DRUM, name=_view + "_drum")
    aim(*UNDER, name=_view + "_under")
    aim(*_ray, after=_over_it(_view), name=_view + "_head")
    aim(*LOAD, after=_drawn(_view), name=_view + "_load")

# ---- row 5: the end on the portal's post
start("post")
aim(*DRUM, name="post_drum")
aim(*UNDER, name="post_under")
aim(*HEAD["top"], name="post_head")


def _on_post():
    check("the post's face ends the cable (row 7)", "ENDS the cable" in S["hover"][1] and cable() is not None
          and cable().b_part.name == "PORTAL", f"{S['hover']} {said()}")


aim(*POST, after=_on_post, name="post_end")


@step
def s_load_joint():
    sc = bpy.context.scene
    mod("blender.joints").create(sc, "SLIDE", [sc.objects["PUMP UNIT"]], Vector((-0.25, 0.0, 0.9)), Vector((0, 0, 1)),
                                 name="Load up")
    text, level = mod("blender.paths").status(sc, cable())
    check("a wire that does not reach its load says so, with both names (row 5)",
          level == "WARN" and "'PORTAL'" in text and "'PUMP UNIT'" in text, text)
    redraw()
    return 1.0


@step
def s_pipette():
    shot("draw_wire_check_end")
    with override():
        r = bpy.ops.fresing.cable_end("INVOKE_DEFAULT", True, end="B")
    log("pipette", r)
    return 1.0


def _end_moved():
    paths = mod("blender.paths")
    sc = bpy.context.scene
    end = paths.shape_now(sc, cable())[-1]
    check("the pipette and a click on the load move the end there (row 5)",
          cable().b_part.name == "PUMP UNIT" and abs(end[0] + 0.25) < 0.02 and abs(end[2] - 1.1) < 0.05
          and paths.status(sc, cable())[1] == "OK", f"{[round(float(v), 3) for v in end]} {said()}")


aim((-250.0, 0.0, 2500.0), (0.0, 0.0, -1.0), after=_end_moved, name="to_load")


# ---- row 4: the guide sheave clicked on its top, two stops before the place where the cable runs into something
@step
def s_lay():
    with override():
        bpy.ops.wm.read_homefile(app_template="fresing_render")
    return 3.0


@step
def s_lay_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=LAY, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_lay_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    mod("blender.panels").open_to("FRESING_PT_cables")
    return 1.0


CLICKS = [((19270.0, -206.0, 4300.0), (0.0, 0.0, -1.0)), None] + \
    [((x, 0.0, z), (0.0, 0.0, -1.0)) for x, z in ((15400.0, 4600.0), (14200.0, 4470.0), (11400.0, 4470.0),
                                                  (10400.0, 4470.0), (7600.0, 4470.0), (6000.0, 4600.0),
                                                  (4300.0, 4600.0))]
CLICKS[1] = ((18200.5, 0.0, 9000.0), (0.0, 0.0, -1.0))
start("lay")
for _k, _ray in enumerate(CLICKS):
    aim(*_ray, name=f"lay{_k}")


@step
def s_lay_enter():
    key("RET")
    return 2.5


@step
def s_lay_refused():
    od = mod("blender.ops_drawn")
    on, fix = od.way_out(bpy.context.scene)
    check("Enter is refused and names the guide sheave, not the tensioner it runs into (row 4)",
          picking() and "'GUIDE SHEAVE' on the wrong side" in said() and fix is not None and fix["index"] == 0, said())
    check("… key F is offered in the view, the button in the panel", "Press F" in banner() and on, banner())
    redraw()
    return 1.0


@step
def s_lay_f():
    shot("draw_wire_other_side")
    key("F")
    return 3.0


@step
def s_lay_drawn():
    it = cable()
    names = [c.name for c in it.contacts] if it is not None else []
    check("F turns that wheel and the cable is drawn over everything clicked (row 4)",
          not picking() and names[:2] == ["GUIDE SHEAVE", "INLET CHUTE"] and names.count("CABLE ROLLER") == 4, f"{names} {said()}")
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
