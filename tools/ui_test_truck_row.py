"""Real-app test, task 0884m: a truck and its trailer as one on the vehicle page – what fits and what is grey, the truck that gives way, Random for each and
both, one paint, the bend, Save as mine, put down coupled, changed from the trailer, Undo.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_truck_row.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_truck_row)."""

META = {
    "key": "truckrow",
    "checks": 15,
    "run": "app",
    "about": ("Real app: a truck and its trailer together on the vehicle page – add, swap, take off, Random, one paint, Save as mine, put down coupled, "
              "changed from the trailer, Undo (ui_test_truck_row.py)"),
}

import importlib
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_truck_row"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_truck_row.log"), "w", encoding="utf-8")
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


def VC():
    return mod("blender.vehicle_combos")


def C():
    return mod("core.vehicles.combination")


@step
def s_page():
    with override():
        bpy.ops.ed.undo_push(message="Ready")
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT")
    return 1.0


@step
def s_truck():
    if ui_wait.more("the page", lambda: bool(windows(PAGE))):
        return "again"
    bpy.ops.fresing.veh_pick(group="truck")
    bpy.ops.fresing.veh_pick(design="truck_town")
    bpy.ops.fresing.veh_show(what="trailers", arg="1")
    return 1.5


@step
def s_grey():
    if ui_wait.more("the trailers' pictures", quiet, end=400.0):
        return "again"
    grab("1_trailers.png")
    p = O().page()
    R = mod("blender.ops_truck_row")
    why = p.does_not_hang(1, R.trailers()[0][1])
    check("behind a truck with a box every trailer is grey, with a sentence", "fifth wheel" in why, why)
    bpy.ops.fresing.veh_hang(design="semi_curtain_long")
    check("picked anyway, the truck becomes a tractor and says so", len(p.row) == 2 and p.whole["body"] == "tractor" and any("tractor" in w for w in p.said), str(p.said))
    return 1.5


@step
def s_pair():
    if ui_wait.more("the picture of both", lambda: quiet() and bool(VP().icon_id(O().page().whole, live=True)), end=300.0):
        return "again"
    grab("2_together.png")
    p = O().page()
    check("one picture shows both, and the bend from above", bool(VP().icon_id(p.whole, live=True)) and bool(VP().bend_id(p.whole)))
    t = time.perf_counter()
    bpy.ops.fresing.veh_hang(design="semi_tank_fuel")
    k = VP()._key(p.whole, None, True)
    while k not in VP().S["mem"] and k not in VP().S["bad"] and time.perf_counter() - t < 60:
        time.sleep(.005)
    took = time.perf_counter() - t
    log(f"MEASURED another trailer: {took:.2f} s")
    check("another trailer in its place", k in VP().S["mem"] and p.row[1]["design"] == "semi_tank_fuel" and took < 8, f"{took:.2f} s")
    bpy.ops.fresing.veh_random(at=1)
    a = [q["design"] for q in p.row]
    bpy.ops.fresing.veh_hold(at=1)
    was = C().alone(p.row[1])
    for _ in range(3):
        bpy.ops.fresing.veh_random(all=True)
    check("Random leaves a locked trailer as it is", C().alone(p.row[1]) == was and len(p.row) == 2, str(a))
    bpy.ops.fresing.veh_hold(at=1)
    bpy.ops.fresing.veh_hang(design="semi_curtain_long")
    bpy.ops.fresing.veh_row(at=0)
    bpy.ops.fresing.veh_one_paint(on=True)
    bpy.ops.fresing.veh_paint(scheme="line")
    bpy.ops.fresing.veh_paint(which="c1", colour="RAL 5010")
    check("the truck's paint runs on over the trailer", p.at == 0 and C().runs_on(p.row[1]) and p.row[1]["paint"]["c1"] == "RAL 5010")
    bpy.ops.fresing.veh_row(at=1)
    bpy.ops.fresing.veh_show(what="field", arg="axles")
    check("a choice that is a number on a trailer has no pictures", T().shown()["what"] != "field")
    bpy.ops.fresing.veh_show(what="field", arg="body")
    return 1.5


@step
def s_save():
    if ui_wait.more("the pictures", quiet, end=300.0):
        return "again"
    grab("3_one_paint.png")
    with inside():
        bpy.ops.fresing.veh_save("INVOKE_DEFAULT")
    return 1.5


@step
def s_saved():
    if ui_wait.more("the window Save as mine", lambda: bool(windows("fresing.veh_save"))):
        return "again"
    d = mod("blender.form_window").data("fresing.veh_save")
    check("Save as mine offers the whole combination first", d.what == "ALL" and " + " in d.name, d.name)
    d.name, d.where = "Our blue one", S["own"]
    return 1.0


@step
def s_save_it():
    grab("4_save.png")
    press("fresing.veh_save")
    return 1.5


@step
def s_mine():
    if ui_wait.more("the own vehicle's picture", quiet, end=60.0):
        return "again"
    grab("5_mine.png")
    r = T().mine(O().page())                                             # (the trailer is the one that is changed: it is listed all the same)
    check("it is one file under Mine, with its trailer", len(r) == 1 and len(C().row(r[0].sp)) == 2 and os.listdir(S["own"]) == ["Our blue one.frvehicle"])
    press(PAGE)
    return 1.0


@step
def s_held():
    h = mod("blender.vehicle_hold").RUNNING
    if ui_wait.more("both on the mouse", lambda: h["hold"] is not None):
        return "again"
    check("both hang on the mouse", len(h["hold"].parts) == 2)
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    return 1.0


@step
def s_click():
    h = mod("blender.vehicle_hold").RUNNING
    if ui_wait.more("a place on the floor", lambda: h["hold"] is not None and h["hold"].frame is not None):
        return "again"
    grab("6_mouse.png")
    S["t"] = time.perf_counter()
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])
    return 0.3


@step
def s_down():
    if ui_wait.more("both put down", lambda: len(cars()) == 2 and mod("blender.vehicle_hold").RUNNING["hold"] is None, end=300.0):
        return "again"
    log(f"MEASURED put down: {time.perf_counter() - S['t']:.1f} s")
    check("one click puts both down, coupled", len(VC().living(scene())) == 1)
    return 1.0


@step
def s_from_trailer():
    grab("7_down.png")
    trailer = VC().living(scene())[0].trailer
    with override():
        bpy.ops.object.select_all(action="DESELECT")
        trailer.select_set(True)
        bpy.context.view_layer.objects.active = trailer
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT", change=True)
    return 1.0


@step
def s_changed():
    if ui_wait.more("the page", lambda: bool(windows(PAGE))):
        return "again"
    p = O().page()
    check("opened from the trailer, the page has both and shows the trailer", len(p.row) == 2 and p.at == 1 and bool(p.change), str([q["design"] for q in p.row]))
    bpy.ops.fresing.veh_hang(design="semi_flat_long")
    press(PAGE)
    return 1.0


@step
def s_told():
    B = mod("blender.vehicles")
    if ui_wait.more("the other trailer", lambda: len(cars()) == 2 and any(B.spec(o)["design"] == "semi_flat_long" for o in cars()), end=200.0):
        return "again"
    check("another trailer behind the placed truck, coupled again", len(VC().living(scene())) == 1, str(mod("blender.vehicle_trains").those(scene(), cars()[0])))
    return 1.0


@step
def s_undo():
    grab("8_changed.png")
    ev("Z", "PRESS", S["xy"], unicode="z", ctrl=True)
    ev("Z", "RELEASE", S["xy"], ctrl=True)
    return 1.0


@step
def s_undone():
    B = mod("blender.vehicles")
    if ui_wait.more("the change undone", lambda: any(B.spec(o)["design"] == "semi_curtain_long" for o in cars())):
        return "again"
    check("one Ctrl+Z brings the first trailer back, coupled", len(cars()) == 2 and len(VC().living(scene())) == 1)
    ev("Z", "PRESS", S["xy"], unicode="z", ctrl=True)
    ev("Z", "RELEASE", S["xy"], ctrl=True)
    return 1.0


@step
def s_gone():
    if ui_wait.more("both undone", lambda: not cars()):
        return "again"
    check("one more takes both away", not cars() and not VC().living(scene()))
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
