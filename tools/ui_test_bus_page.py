"""Real-app test, task 0888g: a bus on the vehicle page – what it is for and where, Random, the destination sign, a ready one, put down, Undo.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_bus_page.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_bus_page)."""

META = {
    "secs": 510, "key": "buspage",
    "checks": 9,
    "run": "app",
    "about": "Real app: a bus on the vehicle page – its works and places, Random, the sign, a ready one, put down, Undo (ui_test_bus_page.py)",
}

import importlib
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_bus_page"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_bus_page.log"), "w", encoding="utf-8")
RESULTS = []
S = {}
PAGE = "fresing.veh_page"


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
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def ev(t, value, xy, **kw):
    view()[0].event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def O():
    return mod("blender.ops_vehicles")


def T():
    return mod("blender.ops_truck_page")


def VP():
    return mod("blender.vehicle_pictures")


def cars():
    return [o for o in scene().objects if "fr_vehicle" in o]


def windows(form):
    return [w for w in bpy.context.window_manager.windows if w.screen.get("fr_form") == form]


def inside(form=PAGE):
    """As if the button was pressed in the function window."""
    w = windows(form)[0]
    area = w.screen.areas[0]
    return bpy.context.temp_override(window=w, area=area, region=next(r for r in area.regions if r.type == "TOOLS"))


def press(form):
    with inside(form):
        return bpy.ops.fresing.form_ok(form=form)


def quiet():
    """Every picture that was asked for is there."""
    s = VP().S
    return not s["todo"] and not s["busy"] and not s["new"]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_esc():
    _w, _a, region = view()
    S["xy"] = (region.x + 300, region.y + 300)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_setup():
    ev("ESC", "RELEASE", S["xy"])
    mod("blender.workspaces").switch(scene(), "All functions")
    mod("blender.panels").show_only(["FRESING_PT_road_vehicles"])
    return 1.0


@step
def s_page():
    with override():
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT")
    return 1.0


@step
def s_bus():
    if ui_wait.more("the page", lambda: bool(windows(PAGE))):
        return "again"
    bpy.ops.fresing.veh_pick(group="truck")
    bpy.ops.fresing.veh_wish(which="use", value="furniture")
    bpy.ops.fresing.veh_pick(group="bus")
    p, PG = O().page(), mod("core.vehicles.page")
    check("Buses is a type of its own, with six designs", p.group == "bus" and len(PG.designs("bus")) == 6 and not p.use, str([d.id for d in PG.designs("bus")]))
    return 1.0


@step
def s_wish():
    if ui_wait.more("the designs' pictures", quiet, end=400.0):
        return "again"
    bpy.ops.fresing.veh_wish(which="use", value="holiday")
    bpy.ops.fresing.veh_wish(which="place", value="hotel")
    p = O().page()
    for k in range(4):
        bpy.ops.fresing.veh_random()
        if p.sp.get("use") != "holiday":
            break
    check("Random makes holiday coaches for a hotel", p.sp.get("use") == "holiday" and "coach" in p.sp["design"], p.sp["design"])
    bpy.ops.fresing.veh_wish(which="place", value="site")
    check("a place where that work is not seen takes the work back", p.place == "site" and not p.use)
    bpy.ops.fresing.veh_random()
    check("Random for a building site makes a crew bus", p.sp.get("use") == "crew")
    return 0.5


@step
def s_ready():
    p = O().page()
    sp = {i: v for i, _n, v in mod("core.vehicles.own").ready("bus")}["bus_town"]

    check("the ready buses are there", len(mod("core.vehicles.own").ready("bus")) == 12)
    p.look_at(0)
    p.whole = dict(sp)
    check("the sign takes his text", p.choose("sign", "12 Station") and p.sp["sign"] == "12 Station")
    bpy.ops.fresing.veh_wish(which="place", value="station")
    bpy.ops.fresing.veh_show(what="field", arg="doors")
    return 1.5


@step
def s_doors():
    if ui_wait.more("a picture of every set of doors", quiet, end=400.0):
        return "again"
    check("the bus is drawn large", bool(VP().icon_id(O().page().sp, live=True)))
    return 1.0


@step
def s_place():
    grab("1_bus.png")
    press(PAGE)
    return 1.0


@step
def s_held():
    h = mod("blender.vehicle_hold").RUNNING
    if ui_wait.more("the bus on the mouse", lambda: h["hold"] is not None, end=300.0):
        return "again"
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    return 1.0


@step
def s_click():
    h = mod("blender.vehicle_hold").RUNNING
    if ui_wait.more("a place on the floor", lambda: h["hold"] is not None and h["hold"].frame is not None):
        return "again"
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 1.0


@step
def s_down():
    if ui_wait.more("the bus put down", lambda: bool(cars()) and mod("blender.vehicle_hold").RUNNING["hold"] is None, end=300.0):
        return "again"
    sp = mod("blender.vehicles").spec(cars()[0])
    check("a click puts it down with its sign", len(cars()) == 1 and sp["kind"] == "bus" and sp["sign"] == "12 Station")
    return 1.0


@step
def s_end():
    grab("2_down.png")
    ev("Z", "PRESS", S["xy"], unicode="z", ctrl=True)
    ev("Z", "RELEASE", S["xy"], ctrl=True)
    return 1.0


@step
def s_undone():
    if ui_wait.more("the bus undone", lambda: not cars()):
        return "again"
    check("one Ctrl+Z takes it away", not cars())
    return 0.4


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
    if r == "again":
        return 0.08
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
