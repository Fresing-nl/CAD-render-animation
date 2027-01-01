"""Real-app test, task 0883m: the vehicle page – pictures of every option of a choice, a choice and a new body timed, Random for one group with a lock, Back,
every paint scheme, Save as mine… and what can be done with it, the own vehicle in the Assets window and put down from there.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_truck_page.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_truck_page)."""

META = {
    "key": "truckpage",
    "checks": 25,
    "run": "app",
    "about": ("Real app: the vehicle page – options as pictures, a choice and a new body timed, Random for one group, Back, full detail and Automatic, every paint scheme, "
              "Save as mine…, rename, copy, delete, the Assets window's Vehicles tab (ui_test_truck_page.py)"),
}

import importlib
import os
import subprocess
import sys
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_truck_page"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ui_wait  # noqa: E402
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_truck_page.log"), "w", encoding="utf-8")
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


def timed(name, do, most, what):
    """Press something and measure until its picture is there, drawn by the app's own thread."""
    p = O().page()
    t = time.perf_counter()
    do()
    k = VP()._key(p.sp, None, True)
    while k not in VP().S["mem"] and k not in VP().S["bad"] and time.perf_counter() - t < 60:
        time.sleep(.005)
    took = time.perf_counter() - t
    ui_sharp = time.perf_counter()
    while VP().S["busy"] and time.perf_counter() - ui_sharp < 60:
        time.sleep(.005)
    log(f"MEASURED {what}: {took:.2f} s, sharp after {time.perf_counter() - t:.2f} s")
    check(name, k in VP().S["mem"] and took < most, f"{took:.2f} s")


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
    return 1.0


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
    return 1.0


@step
def s_designs():
    if ui_wait.more("the designs' pictures", quiet, end=400.0):
        return "again"
    check("the page shows the designs, and the vehicle large", T().shown()["what"] == "designs" and VP().icon_id(O().page().sp, live=True))
    return 0.6


@step
def s_body():
    grab("1_designs.png")
    bpy.ops.fresing.veh_show(what="field", arg="body")
    return 1.5


@step
def s_bodies():
    if ui_wait.more("a picture of every body", quiet, end=300.0):
        return "again"
    sp = O().page().sp
    f = mod("core.vehicles.spec").field_of(sp, "body")
    got = [T().plain_and(sp, "body", o.id) for o in f.options[:15]]
    check("a picture of every body on the page", all(two and VP().icon_id(two[1], plain=two[0]) for two in got), f"{len(f.options)} bodies")
    return 0.6


@step
def s_grille():
    grab("2_bodies.png")
    p, was = O().page(), dict(O().page().sp)
    bpy.ops.fresing.veh_quality(value="full")                              # task 1017a
    check("Quality: Full detail is on the vehicle, and nothing else changed", p.sp == {**was, "quality": "full"})
    bpy.ops.fresing.veh_quality(value="")
    check("Quality: Automatic is as before", p.sp == was)
    bpy.ops.fresing.veh_show(what="field", arg="grille")
    return 1.5


@step
def s_measure():
    if ui_wait.more("a picture of every grille", quiet, end=300.0):
        return "again"
    grab("3_grilles.png")
    SP, p = mod("core.vehicles.spec"), O().page()
    ids = [i for i in SP.field_of(p.sp, "grille").ids() if i != SP.value(p.sp, "grille") and not SP.why_not(p.sp, "grille", i)]
    timed("another grille", lambda: bpy.ops.fresing.veh_set(path="grille", value=ids[0]), 2.0, "another grille")
    timed("another wheel rim", lambda: bpy.ops.fresing.veh_set(path="rim", value=next(i for i in SP.field_of(p.sp, "rim").ids() if i != SP.value(p.sp, "rim"))), 2.0, "another rim")
    timed("a colour", lambda: bpy.ops.fresing.veh_paint(which="c1", colour="RAL 3020"), 2.0, "another colour")
    for body in ("tipper", "curtain", "tank"):
        i = next((i for i in SP.field_of(p.sp, "body").ids() if body in i and i != p.sp["body"] and not SP.why_not(p.sp, "body", i)), None)
        if i:
            timed(f"a new body: {i}", lambda i=i: bpy.ops.fresing.veh_set(path="body", value=i), 6.0, f"new body {i}")
    return 0.6


@step
def s_group():
    p = O().page()
    PG = mod("core.vehicles.page")
    was = dict(p.sp)
    ids = p.ids_of("Wheels")
    bpy.ops.fresing.veh_lock(name="rim")
    steps = [dict(p.sp)]
    for _ in range(4):
        bpy.ops.fresing.veh_random(heading="Wheels")
        steps.append(dict(p.sp))
    other = [k for k in was if k not in ids and k not in ("made", "seed") and p.sp.get(k) != was[k]]
    check("Random for one group leaves the others and what is locked", all(a != b for a, b in zip(steps, steps[1:])) and not other and p.sp["rim"] == was["rim"], str(other))
    for _ in range(4):
        bpy.ops.fresing.veh_back()
    check("Back brings it back, step by step", p.sp == was)
    bpy.ops.fresing.veh_lock(name="rim")
    bpy.ops.fresing.veh_wish(which="use", value="builder")
    check("What is it for? is the page's", p.use == "builder" and PG.has_uses("truck"))
    bpy.ops.fresing.veh_wish(which="use", value="")
    bpy.ops.fresing.veh_set(path="body", value="box")
    bpy.ops.fresing.veh_show(what="paint")
    return 1.5


@step
def s_paint():
    if ui_wait.more("this vehicle in every paint scheme", quiet, end=300.0):
        return "again"
    grab("4_paint.png")
    p, paint = O().page(), mod("core.vehicles.paint")
    check("a picture of every paint scheme", all(VP().icon_id(p.in_scheme(s)) for s in paint.schemes(p.sp)[:15]), f"{len(paint.schemes(p.sp))} schemes")
    bpy.ops.fresing.veh_paint(scheme="swoosh")
    bpy.ops.fresing.veh_show(what="name")
    return 1.5


@step
def s_names():
    if ui_wait.more("this vehicle with every name", quiet, end=300.0):
        return "again"
    grab("5_names.png")
    bpy.ops.fresing.veh_word(key="name", value="Tamsloot")
    check("a name goes on it", O().page().sp["paint"].get("name") == "Tamsloot" and O().page().sp["paint"]["scheme"] == "swoosh")
    return 0.6


@step
def s_save():
    with inside():
        bpy.ops.fresing.veh_save("INVOKE_DEFAULT")
    return 1.5


@step
def s_saved():
    if ui_wait.more("the window Save as mine", lambda: bool(windows("fresing.veh_save"))):
        return "again"
    w = windows("fresing.veh_save")[0]
    check("Save as mine… opens at a size that can be read", w.width > 380 and w.height > 200, f"{w.width} x {w.height}")
    d = mod("blender.form_window").data("fresing.veh_save")
    d.name, d.where = "Our swoosh", S["own"]
    return 1.0


@step
def s_save_it():
    grab("6_save.png")
    press("fresing.veh_save")
    return 1.5


@step
def s_mine():
    if ui_wait.more("the pictures of the own vehicles", quiet, end=60.0):
        return "again"
    names = [r.name for r in T().rows("truck")]
    check("it is saved as one file and stands on the page under Mine", names == ["Our swoosh"] and os.listdir(S["own"]) == ["Our swoosh.frvehicle"] and T().shown()["what"] == "own", str(names))
    return 0.6


@step
def s_files():
    grab("7_mine.png")
    path = os.path.join(S["own"], "Our swoosh.frvehicle")
    bpy.ops.fresing.veh_own_copy(path=path)
    two = os.path.join(S["own"], "Our swoosh (2).frvehicle")
    bpy.ops.fresing.veh_own_rename("EXEC_DEFAULT", path=two, name="Second")
    check("Copy and Rename", sorted(os.listdir(S["own"])) == ["Our swoosh.frvehicle", "Second.frvehicle"], str(os.listdir(S["own"])))
    bpy.ops.fresing.veh_own_delete("EXEC_DEFAULT", path=os.path.join(S["own"], "Second.frvehicle"))
    check("Delete", os.listdir(S["own"]) == ["Our swoosh.frvehicle"])
    bpy.ops.fresing.veh_wish(which="mine", value="ONLY")
    bpy.ops.fresing.veh_random()
    check("Random with only mine takes it", O().page().sp["paint"].get("name") == "Tamsloot")
    bpy.ops.fresing.veh_wish(which="mine", value="NO")
    bpy.ops.fresing.form_close(form=PAGE)
    return 1.0


@step
def s_assets():
    with override():
        bpy.ops.fresing.materials(tab="VEHICLES")
    return 1.5


@step
def s_tab():
    if ui_wait.more("the Assets window", lambda: bool(mod("blender.ops_material_picker").materials_windows())):
        return "again"
    check("Assets opens on its tab Vehicles", bpy.context.window_manager.fresing_matpick.tab == "VEHICLES")
    return 1.5


@step
def s_listed():
    UA = mod("blender.ui_asset_picker")

    def listed():
        items = UA.all_items("vehicle")
        if len(items) != 1 + len(T().all_ready()) or items[0].name != "Our swoosh":
            return False
        sp = T().of_code(items[0].code)
        return sp is not None and VP().icon_id(sp)

    if ui_wait.more("the vehicle list and Our swoosh’s picture", listed, end=300.0):
        return "again"
    got = [i.name for i in UA.all_items("vehicle")]
    check("the Assets window lists it first, then the ready ones", got[0] == "Our swoosh" and len(got) == 35 + len(mod("core.vehicles.own").ready("rail")), str(got))
    return 0.8


@step
def s_use():
    grab("8_assets.png")
    UA = mod("blender.ui_asset_picker")
    bpy.ops.fresing.veh_asset_use(key=UA.all_items("vehicle")[0].key)
    return 1.0


@step
def s_held():
    h = mod("blender.vehicle_hold").RUNNING
    if ui_wait.more("the own vehicle on the mouse", lambda: h["hold"] is not None):
        return "again"
    check("from there it hangs on the mouse", h["hold"].sp["paint"].get("name") == "Tamsloot")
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
    if ui_wait.more("the vehicle put down", lambda: bool(cars()) and mod("blender.vehicle_hold").RUNNING["hold"] is None, end=300.0):
        return "again"
    sp = mod("blender.vehicles").spec(cars()[0])
    check("a click puts it down with its paint and name", len(cars()) == 1 and sp["paint"]["scheme"] == "swoosh" and sp["paint"]["name"] == "Tamsloot")
    return 1.0


@step
def s_end():
    grab("9_down.png")
    ev("Z", "PRESS", S["xy"], unicode="z", ctrl=True)
    ev("Z", "RELEASE", S["xy"], ctrl=True)
    return 1.0


@step
def s_undone():
    if ui_wait.more("the vehicle undone", lambda: not cars()):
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
