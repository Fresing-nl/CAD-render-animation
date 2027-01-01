"""Real-app test, task 0847d: potholes and ruts brushed in the Surroundings maker, and a vehicle that drives along a road, with
simulated clicks and keys on a 1920 x 1080 screen.

* The test car is imported, its wheels made, a terrain with two streets that cross made round it.
* The maker window, step Bumps and ruts: **Potholes** dragged over the ground, **Ruts** dragged, **Ctrl+Z** twice takes them back one by
  one, **Fill up** with Ctrl held.
* The main view: **Along a road…**, a click on the street, a click on the dot of a way out, **Backspace**, the way out again, Enter: a
  drive in the lane; Ctrl+Z takes it away. A **right click** on the street offers "Drive along this road…" and "Speed bump here".

Pictures (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/vr xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_vehicle_road.py
"""

META = {
    "secs": 198, "key": "vehicle_road",
    "checks": 12,
    "run": "app",
    "about": ("Real app: potholes and ruts dragged in the Surroundings maker, taken back one by one and filled up; a car sent along a "
              "street with clicks – its lane, a way out of the crossing, Backspace, Enter – and the road's right-click menu "
              "(ui_test_vehicle_road.py, task 0847d)"),
}

import importlib
import json
import math
import os
import subprocess
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_vehicle_road"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_vehicle_road.log"), "w")
RESULTS = []
S = {}
R = {"times": {}}
STEPS = []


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
    return importlib.import_module(pkg() + "." + name)


def MW():
    return mod("blender.maker_window")


def MP():
    return mod("blender.maker_plan")


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS", w=None):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = w or mwin()
    if w is None:
        w = win0()
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
        kind = "WINDOW"
    else:
        a = MW().area_of(w)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or mwin()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, w=None):
    ev("MOUSEMOVE", "NOTHING", x, y, w)


def click(x, y, w=None, **mods):
    move(x, y, w)
    ev("LEFTMOUSE", "PRESS", x, y, w, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, w, **mods)


def screen_xy(p):
    """A floor point (x, y) in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


def shot(name):
    redraw()
    for w in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    log("picture", name)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


def MT():
    return mod("blender.maker_terrain")


def MM():
    return mod("blender.maker_map")


def crop_window(path, name):
    """The maker window cut out of the whole screen, for the guide (docs/img/<name>.png, 256 colours)."""
    w = mwin()
    if w is None:
        return
    out = os.path.join(IMG, name + "_window.png")
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{max(0, 1080 - w.y - w.height)}",
                    "+repage", "-colors", "256", out], check=False)
    log("window picture", out)


def view_xy(p, z=None):
    """A ground point (x, y) – on the terrain – in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    t = MT().current(bpy.context.scene)
    zz = float(t.height(p[0], p[1])) if z is None else z
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], zz)))
    return r.x + q.x, r.y + q.y


def drag(points):
    """Press at the first point, move through the others, release at the last (each its own event)."""
    xy = [view_xy(p) for p in points]
    move(*xy[0])
    ev("LEFTMOUSE", "PRESS", *xy[0])
    for q in xy[1:]:
        move(*q)
    ev("LEFTMOUSE", "RELEASE", *xy[-1])


def esc(at):
    ev("ESC", "PRESS", *at)
    ev("ESC", "RELEASE", *at)


def main_undo():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        bpy.ops.ed.undo()


def T3():
    return mod("blender.tour_sets.vehicle_road")


def scene():
    return bpy.context.scene


def marks():
    t = MT().current(scene())
    G = mod("core.terrain_marks")
    return sum(len(s.holes) for s in G.of(t) if isinstance(s, G.Potholes)), sum(isinstance(s, G.Ruts) for s in G.of(t))


def fine():
    return sorted((o.name, len(o.data.vertices)) for o in mod("blender.vehicle_terrain").patches(scene()).values())


def key(k, at, w=None, **mods):
    ev(k, "PRESS", *at, w, **mods)
    ev(k, "RELEASE", *at, w, **mods)


def main_area():
    return max((x for x in win0().screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)


def main_xy(p, z=None):
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = main_area()
    r = region(a)
    zz = float(MT().current(scene()).height(p[0], p[1])) if z is None else z
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], zz)))
    return r.x + q.x, r.y + q.y


def look(a, at, dist):
    from mathutils import Euler, Vector
    rv = a.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(28), 0.0, 0.0)).to_quaternion()
    rv.view_location, rv.view_distance = Vector((*at, 0.0)), dist


def tool():
    return mod("blender.drive_view").STATE["tool"]


def drives():
    return mod("blender.drive").items(scene())


@step
def s_start():
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    a = main_area()
    key("ESC", (a.x + 30, a.y + 30), win0())
    mod("blender.workspaces").use_all(scene())
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_car.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    if scene().fresing.model_count == 0:
        return "again"
    return 0.8


@step
def s_open():
    root = mod("blender.build").model_roots(scene())[0]
    mod("blender.ops_vehicle_rig").example(scene(), root)
    t = MT().make(scene(), 128.0, 128.0, 0.5)
    if t.stamp(MT().PAD) is not None:
        t.remove_stamp(MT().PAD)
        MT()._put_meta(MT().collection(scene()), t)
        MT().update(scene())
    OMR = mod("blender.ops_maker_roads")
    S["a"] = OMR.draw(scene(), "street", ((-55.0, -20.0), (0.0, -22.0), (55.0, -20.0)))
    S["b"] = OMR.draw(scene(), "street", ((10.0, -55.0), (11.0, -21.0), (8.0, 45.0)))
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    check("the Surroundings maker opens on the Outdoor tab, with the step Bumps and ruts", r == {"FINISHED"}
          and "Bumps and ruts" in mod("blender.ui_maker_outdoor").STEPS, str(r))
    return 0.3


@step
def s_brush():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    look(MW().area_of(mwin()), (0.0, 10.0), 70.0)
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Ready")
        r = bpy.ops.fresing.terrain_marks_brush("INVOKE_DEFAULT", tool="HOLES")
    check("Potholes starts the brush in the window's view", "RUNNING_MODAL" in r, str(r))
    return 0.8


@step
def s_holes():
    drag([(-15.0, 8.0), (-10.0, 9.0), (-5.0, 10.0), (0.0, 10.0)])
    return 1.2


@step
def s_holes2():
    S["holes"], S["fine1"] = marks(), fine()
    check("a drag makes potholes, drawn in the ground", S["holes"][0] > 1 and S["holes"][1] == 0 and len(S["fine1"]) > 0,
          f"{S['holes']} {len(S['fine1'])}")
    with ov("WINDOW"):
        bpy.ops.fresing.terrain_marks_brush("INVOKE_DEFAULT", tool="RUTS")
    drag([(-15.0, 18.0), (-8.0, 19.0), (0.0, 18.0), (6.0, 20.0)])
    return 1.2


@step
def s_ruts():
    check("a drag with Ruts makes one stroke of two tracks", marks() == (S["holes"][0], 1), str(marks()))
    shot("marks")
    key("Z", view_xy((-20.0, 25.0)), ctrl=True)
    return 1.2


@step
def s_undo1():
    S["u1"] = (marks(), fine() == S["fine1"])
    key("Z", view_xy((-20.0, 25.0)), ctrl=True)
    return 1.2


@step
def s_undo2():
    check("Ctrl+Z twice takes the strokes back one by one, the drawn ground too", S["u1"] == (S["holes"], True)
          and marks() == (0, 0) and not [n for _o, n in fine() if n], f"{S['u1']} {marks()} {fine()}")
    key("Z", view_xy((-20.0, 25.0)), ctrl=True, shift=True)
    return 1.2


@step
def s_redo():
    check("Ctrl+Shift+Z brings the potholes back", marks() == S["holes"] and fine() == S["fine1"], f"{marks()}")
    with ov("WINDOW"):
        bpy.ops.fresing.terrain_marks_brush("INVOKE_DEFAULT", tool="FILL")
    scene().fresing.maker.marks_reach = 4.0
    drag([(-17.0, 8.0), (-10.0, 9.0), (-5.0, 10.0), (3.0, 10.0)])
    return 1.2


@step
def s_filled():
    check("Fill up makes the ground level again", marks() == (0, 0), str(marks()))
    esc(view_xy((-20.0, 25.0)))
    return 0.6


@step
def s_drive():
    MW().close()
    return 0.8


@step
def s_drive1():
    look(main_area(), (0.0, -12.0), 75.0)
    root = mod("blender.build").model_roots(scene())[0]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    w, a = win0(), main_area()
    with bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a)):
        bpy.ops.ed.undo_push(message="Ready to drive")
        r = bpy.ops.fresing.drive_road("INVOKE_DEFAULT", True)
    check("Along a road… starts in the view", "RUNNING_MODAL" in r and tool() is not None, str(r))
    return 0.8


@step
def s_drive2():
    click(*main_xy((-25.0, -22.7)), win0())
    return 1.0


def exit_xy(words):
    e = next(e for e in tool().way.exits if e.words.startswith(words))
    return main_xy(e.at)


@step
def s_drive3():
    tl = tool()
    check("a click on the street: it starts in that lane and shows the ways out", tl.way is not None
          and {e.words.split(" –")[0] for e in tl.way.exits} == {"straight on", "left", "right"},
          str(tl.way and [e.words for e in tl.way.exits]))
    click(*exit_xy("left"), win0())
    return 0.8


@step
def s_drive4():
    S["turned"] = list(tool().route["turns"])
    shot("way")
    key("BACK_SPACE", main_xy((-25.0, 5.0)), win0())
    return 0.8


@step
def s_drive5():
    S["back"] = list(tool().route["turns"])
    click(*exit_xy("left"), win0())
    return 0.8


@step
def s_drive6():
    key("RET", main_xy((-25.0, 5.0)), win0())
    return 1.2


@step
def s_drive7():
    d = mod("blender.drive").read(drives()[0]) if len(drives()) else None
    check("a way out clicked, taken back, clicked again; Enter makes the drive, as a car", S["turned"] == [[S["b"], 1]]
          and S["back"] == [] and d is not None and d.kind == "car" and tool() is None, f"{S['turned']} {S['back']} {d and d.kind}")
    key("Z", main_xy((-25.0, 5.0)), win0(), ctrl=True)
    return 1.2


@step
def s_drive8():
    check("Ctrl+Z takes the drive away again", len(drives()) == 0, str(len(drives())))
    x, y = main_xy((-20.0, -23.0))
    move(x, y, win0())
    ev("RIGHTMOUSE", "PRESS", x, y, win0())
    ev("RIGHTMOUSE", "RELEASE", x, y, win0())
    return 1.2


@step
def s_menu():
    hit = mod("blender.context_menu").HIT
    shot("menu")
    check("a right click on the street knows the road", hit.get("road") is not None, str(hit.get("road")))
    a = main_area()
    key("ESC", (a.x + 40, a.y + 40), win0())
    return 0.6


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_vehicle_road.json"), "w"), indent=1,
              default=str)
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
        S["again"] = S.get("again", 0) + 1
        if S["again"] < 80:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
