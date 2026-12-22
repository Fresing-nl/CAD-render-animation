"""Real-app test, task 0629c: the Surroundings maker's Outdoor tab – the Roads step.

On a 1920 x 1080 screen: the test crane is imported; Fresing > Surroundings maker… opens on the Outdoor tab; the test
terrain is made; then with simulated clicks and keys in the window's view:

* **Draw a road** (a street): three clicks – it stands on the ground from the second one on –, Enter ends it, picked;
* a **side road** whose last click lands on the street: joined there and finished by that click, its kerb open;
* no button first: the side road's middle point **dragged** (the banks come along), an end pulled off the street lets go;
  **Ctrl+Z twice** takes the two edits back one by one – joined again, the point where it was –, Ctrl+Shift+Z brings one
  back;
* a press on the line puts a point in, a **right click** on it pins its height, **X** over it deletes it; a click on the
  street picks it;
* a brush stroke beside the street with Follow the ground on fits it again in the stroke's own undo step;
* the **Map** with the roads in their kinds' colours.

Pictures (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mr xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_roads.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_roads",
    "checks": 16,
    "run": "app",
    "about": ("Real app: the Surroundings maker's Roads step (task 0629c) on a 1920 x 1080 screen – a street drawn with "
              "clicks, a side road that joins it, a point dragged and an end pulled off with no button first, Ctrl+Z "
              "twice, a point put in, pinned with a right click and deleted with X, a brush stroke beside the street, "
              "the Map (ui_test_maker_roads.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_roads"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_roads.log"), "w")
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


def MR():
    return mod("blender.maker_roads")


def OR():
    return mod("blender.ops_maker_roads")


def RV():
    return mod("blender.maker_roads_view")


def key(k, at, **mods):
    ev(k, "PRESS", *at, **mods)
    ev(k, "RELEASE", *at, **mods)


def roads():
    return {r.id: r for r in MR().roads(bpy.context.scene)}


def at(*p):
    """Metres from the machine's middle -> the ground."""
    return S["c"][0] + p[0], S["c"][1] + p[1]


def point_xy(rid, i):
    """Point i of a road where it is drawn, in the window's coordinates."""
    p = RV().knots(roads()[rid])[i]
    return view_xy(p[:2], p[2])


def empty_xy():
    return view_xy(at(-40.0, 45.0))


# --------------------------------------------------------------------------------------------------------------------

@step
def s_start():
    check("the extension is on", pkg() is not None)
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    ev("ESC", "PRESS", a.x + 30, a.y + 30, w)
    ev("ESC", "RELEASE", a.x + 30, a.y + 30, w)
    mod("blender.workspaces").use_all(bpy.context.scene)
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_crane_a.step"))
    with ov():
        r = bpy.ops.fresing.import_step(filepath=data, quality="draft")
    log("import", data, r)
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0:
        return "again"
    return 0.8


@step
def s_open():
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    check("Fresing > Surroundings maker… opens on the Outdoor tab", r == {"FINISHED"}
          and bpy.context.scene.fresing.maker.tab == "OUTDOOR", str(r))
    return 0.3


@step
def s_ground():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    sc = bpy.context.scene
    t = MT().set_up_test(sc)
    S["c"] = MT()._middle(t)
    from mathutils import Euler, Vector
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(30), 0.0, 0.0)).to_quaternion()
    rv.view_location = Vector((S["c"][0], S["c"][1] - 5.0, 0.0))
    rv.view_distance = 170.0
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Ready")
    check("the test terrain, the Roads step on the page", t is not None
          and "Roads" in mod("blender.ui_maker_outdoor").STEPS)
    return 0.8


@step
def s_street():
    with ov("WINDOW"):
        r = bpy.ops.fresing.road_draw("INVOKE_DEFAULT", kind="street")
    check("Add road > Street starts drawing in the window's view", "RUNNING_MODAL" in r, str(r))
    move(*view_xy(at(-52, -22)))
    return 0.4


@step
def s_street2():
    for p in ((-52, -22), (0, -25)):
        click(*view_xy(at(*p)))
    move(*view_xy(at(30, -28)))
    return 0.8


@step
def s_street3():
    check("the street stands on the ground from the second click on", len(roads()) == 1
          and len(MR().ribbons(bpy.context.scene)) == 1 and OR().LIGHT["road"] is not None, str(list(roads())))
    shot("drawing")
    click(*view_xy(at(52, -22)))
    key("RET", view_xy(at(52, -22)))
    return 1.0


@step
def s_side():
    S["main"], r = next(iter(roads().items()))
    check("three clicks and Enter: one street of three points, picked", len(roads()) == 1 and len(r.points) == 3
          and bpy.context.scene.fresing.maker.road_pick == r.id, str(r.points))
    with ov("WINDOW"):                                  # the kind picked again while the tool runs
        bpy.ops.fresing.road_draw("INVOKE_DEFAULT", kind="lane")
    for p in ((14, -52), (10, -40), (6, -25)):
        click(*view_xy(at(*p)))
    return 1.0


@step
def s_side2():
    S["side"] = next((k for k in roads() if k != S["main"]), "")
    r = roads().get(S["side"])
    check("a last click on the street joins the lane to it and ends it", r is not None and r.kind == "lane"
          and r.joins == ("", S["main"]) and len(r.points) == 3, str(getattr(r, "joins", None)))
    esc(empty_xy())
    return 0.6


@step
def s_joined_shot():
    check("Esc ends the tool", not mod("blender.ops_maker_water").running())
    crop_window(shot("joined"), "maker_roads")
    S["was"] = roads()[S["side"]].points
    S["lv"] = roads()[S["side"]].levels
    q = point_xy(S["side"], 1)
    move(*q)
    return 0.4


@step
def s_drag():
    check("the mouse over a point says what a press does", RV().STATE["hover"] == ("point", 1)
          and "drag to move it" in MW().HELP["text"], f"{RV().STATE['hover']} {MW().HELP['text']}")
    q = point_xy(S["side"], 1)
    ev("LEFTMOUSE", "PRESS", *q)
    to = view_xy(at(19, -40))
    for k in (0.3, 0.7, 1.0):
        move(q[0] + (to[0] - q[0]) * k, q[1] + (to[1] - q[1]) * k)
    S["to"] = to
    return 0.8


@step
def s_drag2():
    live = roads()[S["side"]].points[1]
    S["live"] = live
    shot("dragging")
    ev("LEFTMOUSE", "RELEASE", *S["to"])
    return 0.8


@step
def s_drag3():
    r = roads()[S["side"]]
    want = at(19, -40)
    check("the point follows the mouse, its road and banks with it, still joined",
          math.dist(r.points[1], want) < 1.0 and math.dist(S["live"], want) < 1.0 and r.joins[1] == S["main"]
          and r.levels != S["lv"], f"{r.points[1]} {want}")
    S["dragged"] = r.points
    q = point_xy(S["side"], 2)                          # the joined end pulled off the street
    move(*q)
    ev("LEFTMOUSE", "PRESS", *q)
    to = view_xy(at(6, -36))
    for k in (0.4, 1.0):
        move(q[0] + (to[0] - q[0]) * k, q[1] + (to[1] - q[1]) * k)
    ev("LEFTMOUSE", "RELEASE", *to)
    return 1.0


@step
def s_off():
    r = roads()[S["side"]]
    check("an end pulled off the street lets go of it", r.joins == ("", ""), f"{r.joins} {r.points[-1]}")
    key("Z", empty_xy(), ctrl=True)
    return 1.0


@step
def s_undo1():
    r = roads()[S["side"]]
    S["u1"] = (r.joins, r.points)
    key("Z", empty_xy(), ctrl=True)
    return 1.0


@step
def s_undo2():
    r = roads()[S["side"]]
    check("Ctrl+Z twice takes the two edits back one by one", S["u1"] == (("", S["main"]), S["dragged"])
          and r.points == S["was"] and r.joins == ("", S["main"]) and r.levels == S["lv"],
          f"{S['u1']} / {r.points}")
    key("Z", empty_xy(), ctrl=True, shift=True)
    return 1.0


@step
def s_redo():
    check("Ctrl+Shift+Z brings the first one back", roads()[S["side"]].points == S["dragged"],
          str(roads()[S["side"]].points))
    r = roads()[S["side"]]
    ln = r.line()
    s = float(ln.knot_s[1]) * 0.5
    import numpy as np
    p = ln.at(np.array([s]))[0][0]
    S["on"] = view_xy(p, float(r.z_centre(np.array([s]))[0]))
    click(*S["on"])
    return 0.8


@step
def s_insert():
    r = roads()[S["side"]]
    check("a press on the line puts a point in", len(r.points) == 4 and r.joins == ("", S["main"]), str(r.points))
    q = point_xy(S["side"], 1)
    move(q[0] + 40, q[1])
    move(*q)
    return 0.4


@step
def s_pin():
    q = point_xy(S["side"], 1)
    ev("RIGHTMOUSE", "PRESS", *q)
    ev("RIGHTMOUSE", "RELEASE", *q)
    return 0.8


@step
def s_pin2():
    r = roads()[S["side"]]
    check("a right click on a point pins its height, Follow the ground goes off", 1 in dict(r.pins) and not r.follow
          and "pinned" in OR().SAID["text"], f"{r.pins} {OR().SAID['text']}")
    shot("pinned")
    q = point_xy(S["side"], 1)
    move(q[0] + 40, q[1])
    move(*q)
    return 0.4


@step
def s_x():
    key("X", point_xy(S["side"], 1))
    return 0.8


@step
def s_x2():
    r = roads()[S["side"]]
    check("X over a point deletes it (no Remove window)", len(r.points) == 3 and not [i for i, _z in r.pins if i == 1],
          str(r.points))
    click(*view_xy(at(-35, -23.5)))
    return 0.6


@step
def s_pick():
    sc = bpy.context.scene
    r = roads()[S["main"]]
    check("a click on the street picks it", sc.fresing.maker.road_pick == S["main"], sc.fresing.maker.road_pick)
    S["lv"] = r.levels
    sc.fresing.maker.outdoor.radius = 9.0
    sc.fresing.maker.outdoor.strength = 1.0
    with ov("WINDOW"):
        r = bpy.ops.fresing.terrain_brush("INVOKE_DEFAULT", brush="RAISE")
    log("brush", r)
    return 0.5


@step
def s_stroke():
    drag([at(-45, -27), at(-35, -26), at(-25, -27), at(-35, -26), at(-45, -27)])
    return 1.2


@step
def s_stroke2():
    esc(empty_xy())
    r = roads()[S["main"]]
    S["fitted"] = r.levels != S["lv"]
    key("Z", empty_xy(), ctrl=True)
    return 1.2


@step
def s_stroke3():
    check("a stroke beside the street fits it again, in the stroke's own undo step",
          S["fitted"] and roads()[S["main"]].levels == S["lv"], str(S["fitted"]))
    with ov("TOOLS"):
        bpy.ops.view2d.pan(deltay=-900)
    return 0.8


@step
def s_page():
    crop_window(shot("page"), "maker_roads_page")
    bpy.context.scene.fresing.maker.outdoor.view = "MAP"
    return 1.5


@step
def s_map():
    crop_window(shot("map"), "maker_roads_map")
    shapes = OR().map_shapes(bpy.context.scene)
    check("the Map shows both roads in their kinds' colours", len(shapes) == 2 and shapes[0][0] != shapes[1][0])
    return 0.3


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_roads.json"), "w"), indent=1,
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
