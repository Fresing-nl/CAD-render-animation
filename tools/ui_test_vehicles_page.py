"""Real-app test, task 0836g: vehicles with the mouse – the page with its pictures, Random, a click on the ground, R, one Ctrl+Z each, Change…,
Delete, a queue by two clicks, Shuffle, the Client view.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_vehicles_page.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_vehicles)."""

META = {
    "key": "vehiclespage",
    "checks": 24,
    "run": "app",
    "about": ("Real app: vehicles – the page with a picture of every design, Random, placed with a click, turned with R, changed in place, "
              "deleted, a queue by two clicks, Shuffle, a load on a vehicle that is removed (0931), one Ctrl+Z each, the Client view (ui_test_vehicles_page.py)"),
}

import importlib
import math
import os
import subprocess
import time
import traceback

import sys

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_vehicles"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_vehicles.log"), "w", encoding="utf-8")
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



def O():
    return mod("blender.ops_vehicles")


def H():
    return mod("blender.vehicle_hold").RUNNING["hold"]


def cars():
    return [o for o in scene().objects if "fr_vehicle" in o]


def windows(form):
    return [w for w in bpy.context.window_manager.windows if w.screen.get("fr_form") == form]


def press(form):
    """The blue button of a function window."""
    w = windows(form)[0]
    area = w.screen.areas[0]
    with bpy.context.temp_override(window=w, area=area, region=next(r for r in area.regions if r.type == "TOOLS")):
        return bpy.ops.fresing.form_ok(form=form)


def look(at, direction, distance):
    """The view's middle at ``at``, seen along ``direction``."""
    from mathutils import Vector
    r3 = view()[2].data
    r3.view_perspective = "PERSP"
    r3.view_location = at
    r3.view_rotation = Vector(direction).to_track_quat("-Z", "Y")
    r3.view_distance = distance


def tap(xy=None):
    if xy is not None:
        move(xy)
    ev("LEFTMOUSE", "PRESS", S["xy"])
    ev("LEFTMOUSE", "RELEASE", S["xy"])


def undo():
    key("Z", "z", ctrl=True)


def ready():
    with override():
        bpy.ops.ed.undo_push(message="Ready")


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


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
    mod("blender.workspaces").switch(scene(), "All functions")
    mod("blender.panels").show_only(["FRESING_PT_road_vehicles"])
    look((2, 0, 0), (-0.45, 0.8, -0.5), 32.0)
    return 1.0


@step
def s_page():
    ready()
    with override():
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT")
    return 1.0


@step
def s_pictures():
    VP, PG = mod("blender.vehicle_pictures"), mod("core.vehicles.page")
    ds = PG.designs(O().page().group)
    if ui_wait.more("the designs' pictures", lambda: all(VP.icon_id(PG.sample(d)) for d in ds), end=240.0):
        return "again"
    check("Add vehicle… opens the page", len(windows("fresing.veh_page")) == 1)
    check("a picture of every design of the type", len(ds) > 1 and all(VP.icon_id(PG.sample(d)) for d in ds), f"{len(ds)} designs")
    return 1.5


@step
def s_random():
    grab("1_page.png")
    p = O().page()
    was, group = dict(p.sp), p.group
    for _ in range(3):
        bpy.ops.fresing.veh_random()
    check("Random makes another one of the same type", p.sp != was and p.group == group, p.sp["design"])
    check("nothing is in the project yet", not cars())
    bpy.ops.fresing.veh_pick(design="truck_town")                          # (a cab takes a while the first time: only two of them here)
    return 3.0


@step
def s_place():
    grab("2_random.png")
    S["design"] = O().page().sp["design"]
    press("fresing.veh_page")
    return 1.0


@step
def s_held():
    if ui_wait.more("a vehicle on the mouse", lambda: H() is not None):
        return "again"
    check("the window closes and the vehicle hangs on the mouse", not windows("fresing.veh_page"))
    move(px((4, 0, 0)))
    return 0.5


@step
def s_turn():
    if ui_wait.more("it stands on the ground under the mouse", lambda: H() is not None and H().frame is not None):
        return "again"
    check("it stands on the floor under the mouse", abs(H().at[2]) < 0.01 and math.dist(H().at[:2], (4, 0)) < 0.2, str(H().at))
    key("R", "r")
    return 0.6


@step
def s_click():
    grab("3_on_the_mouse.png")
    check("R turned it 15 degrees", abs(math.degrees(H().turn) - 15) < 0.01, str(math.degrees(H().turn)))
    tap()
    return 1.0


@step
def s_down():
    if ui_wait.more("the vehicle put down", lambda: H() is None and cars(), end=150.0):
        return "again"
    c = cars()
    check("the click puts it there, selected", len(c) == 1 and O().selected(bpy.context) == c and mod("blender.vehicles").spec(c[0])["design"] == S["design"])
    S["place"] = tuple(c[0].matrix_world.translation)
    return 1.0


@step
def s_undo():
    grab("4_down.png")
    undo()
    return 0.8


@step
def s_undone():
    if ui_wait.more("the vehicle undone", lambda: not cars()):
        return "again"
    check("one Ctrl+Z takes it away", not cars())
    key("Z", "z", ctrl=True, shift=True)
    return 0.8


@step
def s_change():
    if ui_wait.more("the vehicle again", lambda: len(cars()) == 1):
        return "again"
    check("... and redo brings it back", len(cars()) == 1)
    c = cars()[0]
    c.select_set(True)
    bpy.context.view_layer.objects.active = c
    with override():
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT", change=True)
    return 1.0


@step
def s_changed():
    PG = mod("core.vehicles.page")
    if ui_wait.more("the page with the vehicle's choices", lambda: bool(windows("fresing.veh_page"))):
        return "again"
    p = O().page()
    check("Change… opens the page with this vehicle's choices", p.change == [cars()[0].name] and p.sp["design"] == S["design"], str(p.change))
    other = "truck_site"
    assert other in [d.id for d in PG.designs(p.group)]
    bpy.ops.fresing.veh_pick(design=other)
    press("fresing.veh_page")
    S["other"] = other
    return 1.0


@step
def s_changed_there():
    B = mod("blender.vehicles")
    if ui_wait.more("the vehicle changed", lambda: B.spec(cars()[0])["design"] == S["other"], end=150.0):
        return "again"
    at = cars()[0].matrix_world.translation
    check("Change… makes it another design on the same place", len(cars()) == 1 and math.dist(at, S["place"]) < 0.05, f"{tuple(at)} {S['place']}")
    undo()
    return 0.8


@step
def s_change_undone():
    B = mod("blender.vehicles")
    if ui_wait.more("the change undone", lambda: cars() and B.spec(cars()[0])["design"] == S["design"]):
        return "again"
    check("one Ctrl+Z brings the old one back", len(cars()) == 1)
    c = cars()[0]
    c.select_set(True)
    bpy.context.view_layer.objects.active = c
    with override():
        bpy.ops.fresing.veh_page("INVOKE_DEFAULT", change=True)
    return 1.0


@step
def s_stop_page():
    if ui_wait.more("the page once more", lambda: bool(windows("fresing.veh_page"))):
        return "again"
    bpy.ops.fresing.veh_pick(design="truck_electric")
    press("fresing.veh_page")
    return 1.0


def making():
    return any(o.bl_idname == "FRESING_OT_veh_shapes" for w in bpy.context.window_manager.windows for o in w.modal_operators)


@step
def s_making():
    if ui_wait.more("the shapes being made", making):
        return "again"
    check("a shape that is new on this PC is made beside the app", mod("blender.vehicle_ahead").S["job"] is not None)
    key("ESC")
    return 0.8


@step
def s_stopped():
    B = mod("blender.vehicles")
    if ui_wait.more("the making stopped", lambda: not making()):
        return "again"
    check("Esc stops it and nothing has changed", mod("blender.vehicle_ahead").S["job"] is None and B.spec(cars()[0])["design"] == S["design"])
    cars()[0].select_set(True)
    move(px((2, 9, 0)))
    key("X", "x")
    return 0.8


@step
def s_deleted():
    if ui_wait.more("the vehicle deleted", lambda: not cars()):
        return "again"
    check("X removes a selected vehicle", not cars())
    with override():
        bpy.ops.fresing.veh_many("INVOKE_DEFAULT", only={"trailer"})
    return 2.0


@step
def s_many():
    if ui_wait.more("the window of many", lambda: bool(windows("fresing.veh_many"))):
        return "again"
    check("Many at once… opens its window", len(windows("fresing.veh_many")) == 1)
    grab("5_many.png")
    press("fresing.veh_many")
    return 1.0


@step
def s_line():
    if ui_wait.more("the queue's line on the mouse", lambda: H() is not None):
        return "again"
    tap(px((8, 0, 0)))
    return 0.5


@step
def s_line_two():
    if ui_wait.more("the gate clicked", lambda: H() is not None and len(H().points) == 1):
        return "again"
    move(px((-9, 0, 0)))
    return 0.5


@step
def s_line_end():
    grab("6_line.png")
    tap()
    return 1.0


@step
def s_queue():
    V = mod("blender.vehicle_sets")
    if ui_wait.more("the queue", lambda: H() is None and len(V.sets(scene())) == 1, end=90.0):
        return "again"
    check("two clicks make a queue", len(cars()) >= 1, f"{len(cars())} vehicles")
    S["texts"] = sorted(o["fr_vehicle"] for o in cars())
    with override():
        bpy.ops.fresing.veh_shuffle("EXEC_DEFAULT", sid=next(iter(V.sets(scene()))))
    return 1.0


@step
def s_shuffled():
    grab("7_queue.png")
    check("Shuffle makes others", sorted(o["fr_vehicle"] for o in cars()) != S["texts"])
    undo()
    return 0.8


@step
def s_shuffle_undone():
    if ui_wait.more("the shuffle undone", lambda: sorted(o["fr_vehicle"] for o in cars()) == S["texts"]):
        return "again"
    check("one Ctrl+Z undoes a Shuffle", True)
    # task 0931: something of the user's on a vehicle of the set
    from mathutils import Matrix
    on = cars()[0]
    ob = bpy.data.objects.new("My load", bpy.data.meshes.new("My load"))
    ob.data.from_pydata([(0, 0, 0), (2, 0, 0), (0, 2, 0), (0, 0, 2)], [], [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)])
    scene().collection.objects.link(ob)
    ob.parent, ob.matrix_basis = on, Matrix.Translation((-4, 0, 3))
    bpy.context.view_layer.update()
    S["on"], S["at"] = on.name, ob.matrix_world.translation.copy()
    ready()
    return 0.5


@step
def s_load():
    V = mod("blender.vehicle_sets")
    move(px((0, 12, 0)))
    with override():
        bpy.ops.fresing.veh_shuffle("EXEC_DEFAULT", sid=next(iter(V.sets(scene()))))
    ob = scene().objects["My load"]
    check("Shuffle leaves the vehicle that carries a load, and the load", ob.parent is not None and ob.parent.name == S["on"])
    with override():
        bpy.ops.fresing.veh_set_remove("EXEC_DEFAULT", True, sid=next(iter(V.sets(scene()))))
    return 1.0


@step
def s_load_loose():
    ob = scene().objects.get("My load")
    grab("8_loose.png")
    check("the set removed: the load stays where it was", not cars() and ob is not None and ob.parent is None
          and (ob.matrix_world.translation - S["at"]).length < 1e-3, mod("blender.vehicle_loads").SAID[0])
    key("ESC")
    return 0.6


@step
def s_load_undo():
    move(px((0, -12, 0)))
    undo()
    return 0.8


@step
def s_load_back():
    if ui_wait.more("the set back", lambda: bool(cars())):
        return "again"
    ob = scene().objects["My load"]
    check("one Ctrl+Z brings the set back, the load on its vehicle", ob.parent is not None and ob.parent.name == S["on"])
    mod("blender.workspaces").switch(scene(), "Client view")
    return 1.5


@step
def s_client():
    if ui_wait.more("the Client view's lock", lambda: mod("blender.lock").ON[0]):
        return "again"
    with override():
        polls = [getattr(bpy.ops.fresing, n).poll() for n in ("veh_page", "veh_many", "veh_another", "veh_remove", "veh_shuffle")]
    check("the Client view changes no vehicle", not any(polls), str(polls))
    mod("blender.workspaces").use_all(scene())
    return 1.0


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
