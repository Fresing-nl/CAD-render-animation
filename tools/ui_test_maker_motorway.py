"""Real-app test, task 0629e: motorways, bridges and interchanges in the Surroundings maker's Roads step.

On a 1920 x 1080 screen: the test crane is imported; Fresing > Surroundings maker… opens on the Outdoor tab; on a 1,800 x 640 m
ground, with simulated clicks and keys in the window's view:

* **Add road > Motorway** drawn with clicks, a lane drawn across it: it goes over on a **bridge**;
* **Interchange > Diamond**: one click on the motorway puts it in its line, the ground grows, the motorway goes on from its end (the other end lay inside);
* its middle **dragged**; a road drawn on from one of its ends with a click on the dot;
* **Ctrl+Z** takes the road, the drag and the interchange back one by one, Ctrl+Shift+Z brings the interchange back;
* **X** over its middle takes it away and the motorway is one road again; the Map;
* a country road drawn over the motorway at an angle, **What fits here**: a click on the crossing opens the list, Enter takes its first
  row – it stands on the two roads at their angle (task 0629f); the **dot on its slip road** dragged outwards: larger; Ctrl+Z twice.

Pictures (the whole 1920 x 1080 screen) go to $UITEST_OUT/img; the maker window alone as <name>_window.png (the guide's).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mm xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_motorway.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_motorway",
    "checks": 18,
    "run": "app",
    "about": ("Real app: motorways, bridges and interchanges in the Surroundings maker's Roads step (task 0629e) on a "
              "1920 x 1080 screen – a motorway drawn with clicks, a lane over it on a bridge, a diamond put into the motorway "
              "with one click, its middle dragged, a road drawn on from its end, undone and redone step by step, taken away "
              "with X; What fits here on a crossing of two roads, the first of its list made, its size dragged (task 0629f) "
              "(ui_test_maker_motorway.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_motorway"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_motorway.log"), "w")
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


def junctions():
    return MR().junctions(bpy.context.scene)


def look(at_, dist, pitch=52.0, turn=0.0):
    from mathutils import Euler, Vector
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(pitch), 0.0, math.radians(turn))).to_quaternion()
    t = MT().current(bpy.context.scene)
    rv.view_location = Vector((at_[0], at_[1], float(t.height(at_[0], at_[1]))))
    rv.view_distance = dist


def ivs():
    return MR().interchanges(bpy.context.scene)


def snap():
    return OR().snapshot(bpy.context.scene)


def said():
    return OR().SAID["text"]


MID = (-60.0, -110.0)


@step
def s_ground():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    sc = bpy.context.scene
    MT().make(sc, 1800.0, 640.0, 1.0)
    MT().hills(sc, 1.5, 160.0, keep_flat=30.0)
    MR().set_country(sc, "NL")
    S["c"] = (0.0, 0.0)
    look(MID, 330.0)
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Ready")
    check("the ground, the Roads step on the page", MT().current(sc) is not None
          and "Roads" in mod("blender.ui_maker_outdoor").STEPS)
    return 0.8


@step
def s_motorway():
    with ov("WINDOW"):
        r = bpy.ops.fresing.road_draw("INVOKE_DEFAULT", kind="motorway")
    check("Add road > Motorway starts in the window's view", "RUNNING_MODAL" in r, str(r))
    look((0, -110), 2100.0, 12.0)
    return 0.8


@step
def s_motorway2():
    for p in ((-885, -110), (885, -110)):
        click(*view_xy(p))
    key("RET", view_xy((-200, 60)))
    return 2.0


@step
def s_motorway3():
    r = list(roads().values())
    check("two clicks and Enter: a motorway", len(r) == 1 and r[0].kind == "motorway", f"{list(roads())} {said()}")
    esc(view_xy((-200, 60)))
    S["motorway"] = r[0].id if r else ""
    S["one"] = snap()
    S["y"] = 0.5 * (r[0].points[0][1] + r[0].points[-1][1])
    S["long"] = r[0].line().length
    look((-60, -110), 420.0, 25.0)
    return 0.8


@step
def s_lane():
    with ov("WINDOW"):
        bpy.ops.fresing.road_draw("INVOKE_DEFAULT", kind="lane")
    for p in ((-60, -245), (-55, 40)):
        click(*view_xy(p))
    key("RET", view_xy((-55, 60)))
    return 1.5


@step
def s_lane2():
    lane = next((r for r in roads().values() if r.kind == "lane"), None)
    check("a lane drawn across it goes over it on a bridge", lane is not None and lane.over == (S["motorway"],)
          and len(lane.decks) == 1 and not junctions(), f"{lane and (lane.over, lane.decks)} {said()}")
    esc(view_xy((-200, 60)))
    look((-58, -112), 125.0, 66.0, 38.0)
    return 1.0


@step
def s_lane3():
    crop_window(shot("bridge"), "maker_roads_bridge")
    key("Z", view_xy((-58, -150)), ctrl=True)
    return 1.5


@step
def s_tool():
    check("Ctrl+Z takes the lane and its bridge away", snap() == S["one"], str(list(roads())))
    look((-200, -110), 700.0, 30.0)
    with ov("WINDOW"):
        r = bpy.ops.fresing.interchange_draw("INVOKE_DEFAULT", form="diamond")
    log("tool", r)
    return 0.8


@step
def s_tool2():
    move(*view_xy((-180, -100)))
    move(*view_xy((-200, -108)))
    return 0.8


@step
def s_tool3():
    S["lines"] = len(OR().LIGHT["lines"])
    shot("interchange_outline")
    click(*view_xy((-200, -108)))
    return 3.0


@step
def s_tool4():
    if not ivs():
        S["w"] = S.get("w", 0) + 1
        if S["w"] < 40:
            return "again"
    esc(view_xy((-200, 60)))
    iv = (ivs() or [None])[0]
    t = MT().current(bpy.context.scene)
    check("Interchange: its shape under the mouse, one click puts it into the motorway, the ground grows",
          S["lines"] > 4 and iv is not None and abs(iv.at[1] - S["y"]) < 1.0 and len(roads()) == 1
          and all(iv.id in r.joins for r in roads().values()) and t.rect[0] < -960.0, f"{S['lines']} {iv and iv.at} "
          f"{list(roads())} {t.rect} {said()}")
    S["with"] = snap()
    look((-190, -112), 560.0, 52.0, 24.0)
    with ov("TOOLS"):
        bpy.ops.view2d.pan(deltay=-900)
    return 1.2


@step
def s_drag():
    crop_window(shot("interchange"), "maker_roads_interchange")
    iv = ivs()[0]
    look(iv.at, 560.0, 25.0)
    return 0.8


@step
def s_drag2():
    iv = ivs()[0]
    q = view_xy(iv.at, iv.z)
    move(q[0] + 60, q[1] + 30)
    move(*q)
    return 0.6


@step
def s_drag3():
    iv = ivs()[0]
    S["at"] = tuple(iv.at)
    S["help"] = MW().HELP["text"]
    q, to = view_xy(iv.at, iv.z), view_xy((iv.at[0] + 24.0, iv.at[1]), iv.z)
    ev("LEFTMOUSE", "PRESS", *q)
    for k in (0.4, 1.0):
        move(q[0] + (to[0] - q[0]) * k, q[1] + (to[1] - q[1]) * k)
    ev("LEFTMOUSE", "RELEASE", *to)
    return 3.0


@step
def s_drag4():
    iv = ivs()[0]
    if snap() == S["with"]:
        S["d"] = S.get("d", 0) + 1
        if S["d"] < 40:
            return "again"
    check("its middle dragged: it moves and its motorway comes along", abs(iv.at[0] - S["at"][0] - 24.0) < 4.0
          and all(iv.id in r.joins for r in roads().values()), f"{S['at']} {iv.at} {S['help']} {said()}")
    S["moved"] = snap()
    p = next(p for p in iv.ports() if not p.motorway and p.out[1] < 0)
    S["port"] = p
    look((p.at[0], p.at[1] + 10.0), 150.0, 20.0)
    return 1.0


@step
def s_on():
    with ov("WINDOW"):
        bpy.ops.fresing.road_draw("INVOKE_DEFAULT", kind="road")
    p = S["port"]
    for q in ((p.at[0] + 1.0, p.at[1]), (p.at[0] + 12.0, p.at[1] - 38.0)):
        click(*view_xy(q))
    key("RET", view_xy((p.at[0] + 12.0, p.at[1] - 38.0)))
    return 1.5


@step
def s_on2():
    r = next((r for r in roads().values() if r.kind == "road"), None)
    esc(view_xy((S["port"].at[0] - 30.0, S["port"].at[1])))
    check("a road's first click on one of its dots starts there", r is not None and ivs()[0].id in r.joins
          and math.dist(r.points[0], S["port"].at) < 0.01, f"{r and (r.joins, r.points)} {S['port'].at} {said()}")
    return 0.8


@step
def s_undo():
    key("Z", view_xy((S["port"].at[0] - 30.0, S["port"].at[1])), ctrl=True)
    return 2.0


@step
def s_undo2():
    S["u1"] = snap() == S["moved"]
    key("Z", view_xy((S["port"].at[0] - 30.0, S["port"].at[1])), ctrl=True)
    return 2.5


@step
def s_undo3():
    S["u2"] = snap() == S["with"]
    key("Z", view_xy((S["port"].at[0] - 30.0, S["port"].at[1])), ctrl=True)
    return 2.5


@step
def s_undo4():
    t = MT().current(bpy.context.scene)
    check("Ctrl+Z three times: the road, the drag and the interchange go one by one, the ground is as small as before",
          S["u1"] and S["u2"] and snap() == S["one"] and not ivs() and t.rect[0] >= -960.0
          and len(MR().ribbons(bpy.context.scene)) == 1, f"{S['u1']} {S['u2']} {list(roads())} {t.rect}")
    look((-200, -110), 560.0, 25.0)
    key("Z", view_xy((-200, 40)), ctrl=True, shift=True)
    return 3.0


@step
def s_redo():
    empty = [ob.name for ob in MR().ribbons(bpy.context.scene) if not len(ob.data.polygons)]
    check("Ctrl+Shift+Z brings it back, drawn", snap() == S["with"] and len(MR().ribbons(bpy.context.scene)) == 2 and not empty
          and MR().ground_missing(bpy.context.scene, most=800) == 0, f"{list(roads())} {empty}")
    bpy.context.scene.fresing.maker.outdoor.view, S["view"] = "MAP", bpy.context.scene.fresing.maker.outdoor.view
    return 1.5


@step
def s_map():
    crop_window(shot("map"), "maker_roads_interchange_map")
    bpy.context.scene.fresing.maker.outdoor.view = S["view"]
    OR().pick(bpy.context.scene, ivs()[0].id)
    look(ivs()[0].at, 560.0, 25.0)
    return 1.5


@step
def s_x():
    iv = ivs()[0]
    q = view_xy(iv.at, iv.z)
    move(q[0] + 60, q[1] + 30)
    move(*q)
    return 0.8


@step
def s_x2():
    iv = ivs()[0]
    key("X", view_xy(iv.at, iv.z))
    return 2.5


@step
def s_x3():
    check("X over its middle takes it away: one motorway again", not ivs() and list(roads()) == [S["motorway"]]
          and roads()[S["motorway"]].joins == ("", "")
          and abs(roads()[S["motorway"]].line().length - S["long"]) < 1.0, f"{list(roads())} {said()}")
    return 0.3


# ---- task 0629f: What fits here, the size ----

@step
def s_cross():
    sc = bpy.context.scene
    S["alone"] = snap()
    with ov("WINDOW"):
        OR().draw(sc, "road", [(30.0, -330.0), (-150.0, 110.0)])
        bpy.ops.ed.undo_push(message="Country road")
    S["two"] = snap()
    up = next(r for r in roads().values() if r.kind == "road")
    a, b, _z = up.decks[0]
    S["cross"] = tuple(float(c) for c in up.line().at([0.5 * (a + b)])[0][0])
    OR().pick(sc, "")
    look(S["cross"], 700.0, 42.0)
    with ov("WINDOW"):
        r = bpy.ops.fresing.interchange_fits("INVOKE_DEFAULT", place=True)
    check("What fits here waits for a click in the view", "RUNNING_MODAL" in r, str(r))
    return 1.0


@step
def s_fits():
    move(*view_xy((S["cross"][0] + 40.0, S["cross"][1] + 30.0)))
    click(*view_xy(S["cross"]))
    return 2.5


@step
def s_fits2():
    rows = mod("blender.ops_maker_interchange").FITS["rows"]
    good = [d for d in rows if d["why"] is None]
    S["first"] = good[0] if good else {"form": ""}
    size = [d["long"] * d["wide"] for d in good]
    check("a click on the crossing: the shapes that fit, smallest first", len(good) >= 4 and size == sorted(size), str(rows))
    crop_window(shot("fits"), "maker_roads_fits")
    q = view_xy(S["cross"])
    move(q[0] + 6, q[1] + 1)
    move(*q)
    return 0.6


@step
def s_fits3():
    key("RET", view_xy(S["cross"]))
    return 4.0


@step
def s_fits4():
    if not ivs():
        S["f"] = S.get("f", 0) + 1
        if S["f"] < 40:
            return "again"
    iv = (ivs() or [None])[0]
    check("Enter takes the first of the list: it stands on the two roads, at their angle", iv is not None
          and iv.form == S["first"]["form"] and math.dist(iv.at, S["cross"]) < 1.0 and min(abs(iv.angle - 67.8), abs(iv.angle - 112.2)) < 1.0
          and len(roads()) >= 2 and all(iv.id in r.joins for r in roads().values()), f"{iv and (iv.form, iv.at, iv.angle)} "
          f"{S['first']} {S['cross']} {list(roads())} {said()}")
    S["put"] = snap()
    if iv is None:
        return 0.3
    S["spot"] = OR().size_spot(iv)
    look(((S["spot"][0] + iv.at[0]) * 0.5, (S["spot"][1] + iv.at[1]) * 0.5), 620.0, 20.0)
    return 1.0


@step
def s_size():
    iv = ivs()[0]
    c, z = iv.at, iv.z
    out = [S["spot"][i] + (S["spot"][i] - c[i]) * 0.25 for i in (0, 1)]
    q, to = view_xy(S["spot"][:2], S["spot"][2]), view_xy(out, z)
    move(q[0] + 50, q[1] + 30)
    move(*q)
    ev("LEFTMOUSE", "PRESS", *q)
    for k in (0.4, 1.0):
        move(q[0] + (to[0] - q[0]) * k, q[1] + (to[1] - q[1]) * k)
    ev("LEFTMOUSE", "RELEASE", *to)
    return 4.0


@step
def s_size2():
    if snap() == S["put"]:
        S["z"] = S.get("z", 0) + 1
        if S["z"] < 40:
            return "again"
    iv = ivs()[0]
    check("the dot on its slip road dragged outwards: it is larger, its roads stay on it", 1.03 < iv.size < 2.0
          and all(iv.id in r.joins for r in roads().values()) and MR().ground_missing(bpy.context.scene, most=800) == 0,
          f"{iv.size} {said()}")
    shot("size")
    S["free"] = view_xy((iv.at[0] + 60.0, iv.at[1] + 160.0))
    move(*S["free"])
    key("Z", S["free"], ctrl=True)
    return 3.0


@step
def s_size3():
    S["v1"] = snap() == S["put"]
    key("Z", S["free"], ctrl=True)
    return 3.0


@step
def s_size4():
    check("Ctrl+Z twice: its size, then the interchange – the two roads are there again, the one over the other", S["v1"]
          and snap() == S["two"] and not ivs(), f"{S['v1']} {list(roads())} {said()}")
    return 0.3


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_motorway.json"), "w"), indent=1,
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
