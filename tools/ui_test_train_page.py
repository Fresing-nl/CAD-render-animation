"""Real-app test, task 0905g: a train on the vehicle page – ready ones, coupled on, what is grey, all alike, Random by use, put down on the rails with one click,
changed, Undo; wagons left in a yard.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_train_page.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_train_page)."""

META = {
    "key": "trainpage",
    "checks": 13,
    "run": "app",
    "about": ("Real app: a train on the vehicle page – ready ones, coupled on, Random by use, put down on the rails, changed, Undo, wagons in a yard "
              "(ui_test_train_page.py)"),
}

import importlib
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_train_page"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_train_page.log"), "w", encoding="utf-8")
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
    L = mod("blender.locations")
    S["own"] = os.path.join(OUT, "own vehicles")
    os.makedirs(S["own"], exist_ok=True)
    for f in os.listdir(S["own"]):
        os.remove(os.path.join(S["own"], f))
    L.add_mine("own_vehicles", S["own"])
    mod("blender.workspaces").switch(scene(), "All functions")
    mod("blender.panels").show_only(["FRESING_PT_road_vehicles"])
    view()[1].spaces.active.region_3d.view_distance = 60
    return 1.0


def VR():
    return mod("blender.vehicle_rail")


@step
def s_page():
    R, N = mod("blender.rails"), mod("core.rail_net")
    net = N.Net().put(N.Track("t1", ((-150.0, 0.0), (500.0, 0.0)), use="main"))
    R.put(scene(), mod("core.rail_make").yard(net, "t1", 120.0, 3, 120.0)[0])
    with override():
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT")
    return 1.0


@step
def s_rail():
    if ui_wait.more("the page", lambda: bool(windows(PAGE))):
        return "again"
    bpy.ops.fresing.veh_pick(group="rail")
    p = O().page()
    check("Rail starts with a ready train", p.train and len(p.row) > 1, str(len(p.row)))
    bpy.ops.fresing.veh_show(what="ready")
    return 1.5


@step
def s_ready():
    if ui_wait.more("the ready trains' pictures", quiet, end=500.0):
        return "again"
    grab("1_ready.png")
    n = len(T().OW.ready("rail"))
    check("the ready trains are pictures", n >= 6, str(n))
    bpy.ops.fresing.veh_show(what="designs")
    p = O().page()
    p.put(mod("core.vehicles.train_row").made(mod("core.vehicles.train_row").item("rail_electric")))
    bpy.ops.fresing.veh_couple(what="rail_container_60")
    bpy.context.window_manager.fr_v_count = 4
    bpy.ops.fresing.veh_couple(what="unit:container_90")
    check("coupled on, and the number typed", len(p.row) == 7, str(len(p.row)))
    bpy.ops.fresing.veh_couple(what="unit:regional")
    check("what does not couple is refused in words", len(p.row) == 7 and "couple" in p.said[0], str(p.said))
    bpy.ops.fresing.veh_row(at=1)
    bpy.ops.fresing.veh_show(what="couple")
    return 1.5


@step
def s_couple():
    if ui_wait.more("what can be coupled", quiet, end=500.0):
        return "again"
    grab("2_couple.png")
    p = O().page()
    check("a train in one piece is grey behind a wagon", bool(p.does_not_couple("unit:regional")) and not p.does_not_couple("rail_container_40"))
    bpy.ops.fresing.veh_paint(scheme="one")
    bpy.ops.fresing.veh_paint(which="c1", colour="RAL 5010")
    check("one colour goes to all alike", [q["paint"].get("c1") for q in p.row[1:5]] == ["RAL 5010"] * 4)
    p.use = "container"
    t = time.perf_counter()
    bpy.ops.fresing.veh_random()
    log(f"MEASURED a train at random: {time.perf_counter() - t:.2f} s")
    check("Random makes a container train", len(p.row) > 10 and all("container" in q["design"] for q in p.row[2:]), str(len(p.row)))
    return 1.5


@step
def s_random():
    if ui_wait.more("its picture", quiet, end=300.0):
        return "again"
    grab("3_random.png")
    O().page().put(mod("core.vehicles.train_uses").random_train(3, "regional"))
    O().ready()
    press(PAGE)
    return 1.0


@step
def s_held():
    h = mod("blender.vehicle_hold").RUNNING
    if ui_wait.more("the train on the mouse", lambda: h["hold"] is not None):
        return "again"
    S["n"] = len(h["hold"].parts)
    _w, _a, region = view()
    from bpy_extras import view3d_utils
    q = view3d_utils.location_3d_to_region_2d(region, view()[1].spaces.active.region_3d, (4.0, .4, 0.0))
    S["xy"] = (region.x + q.x, region.y + q.y)
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    return 1.0


@step
def s_click():
    h = mod("blender.vehicle_hold").RUNNING
    if ui_wait.more("a place on the rails", lambda: h["hold"] is not None and h["hold"].frame is not None):
        return "again"
    grab("4_mouse.png")
    check("near the track it hangs on the rails", h["hold"].words.startswith("On the rails"), h["hold"].words)
    S["t"] = time.perf_counter()
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.3


@step
def s_down():
    if ui_wait.more("the train put down", lambda: len(cars()) == S["n"] and mod("blender.vehicle_hold").RUNNING["hold"] is None, end=300.0):
        return "again"
    log(f"MEASURED put down {S['n']} vehicles: {time.perf_counter() - S['t']:.1f} s")
    check("one click puts the whole train down, all of it selected",
          len(VR().those(scene(), cars()[0])) == S["n"] and sum(o.select_get() for o in cars()) == S["n"])
    return 1.0


@step
def s_change():
    grab("5_down.png")
    with override():
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT", change=True)
    return 1.0


@step
def s_changed():
    if ui_wait.more("the page", lambda: bool(windows(PAGE))):
        return "again"
    p = O().page()
    check("Change… opens the whole train", len(p.row) == S["n"] and bool(p.change))
    bpy.ops.fresing.veh_couple(what="unit:regional")
    S["m"] = len(p.row)
    press(PAGE)
    return 1.0


@step
def s_longer():
    if ui_wait.more("the longer train", lambda: len(cars()) == S["m"], end=200.0):
        return "again"
    check("a second one coupled behind it", S["m"] > S["n"] and len(VR().those(scene(), cars()[0])) == S["m"], f"{S['n']} -> {S['m']}")
    return 1.0


@step
def s_undo():
    ev("Z", "PRESS", S["xy"], unicode="z", ctrl=True)
    ev("Z", "RELEASE", S["xy"], ctrl=True)
    return 1.0


@step
def s_undone():
    if ui_wait.more("the change undone", lambda: len(cars()) == S["n"]):
        return "again"
    ev("Z", "PRESS", S["xy"], unicode="z", ctrl=True)
    ev("Z", "RELEASE", S["xy"], ctrl=True)
    return 1.0


@step
def s_gone():
    if ui_wait.more("the train undone", lambda: not cars()):
        return "again"
    check("one Ctrl+Z for the change, one for the train", not cars())
    with override():
        bpy.ops.fresing.veh_many("INVOKE_DEFAULT")
    return 1.0


@step
def s_many():
    if ui_wait.more("the window for many", lambda: bool(windows("fresing.veh_many"))):
        return "again"
    d = mod("blender.form_window").data("fresing.veh_many")
    d.way, d.filled, d.seed = "TRACKS", 100.0, 4
    return 1.0


@step
def s_wagons():
    grab("6_many.png")
    S["t"] = time.perf_counter()
    press("fresing.veh_many")
    return 1.0


@step
def s_yard():
    if ui_wait.more("wagons in the yard", lambda: len(cars()) > 4 and bool(mod("blender.vehicle_sets").sets(scene())), end=500.0):
        return "again"
    log(f"MEASURED {len(cars())} wagons: {time.perf_counter() - S['t']:.1f} s")
    view()[1].spaces.active.region_3d.view_location = (190.0, 5.0, 0.0)
    return 1.0


@step
def s_yard_seen():
    grab("7_yard.png")
    check("wagons stand on the yard's tracks", all(mod("core.vehicles.rail_stand").nearest(mod("blender.rails").worked(scene()), *o.matrix_world.translation.xy, 1.0) for o in cars()))
    return 0.5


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
