"""Real-app test, task 0904c: the Surroundings maker's Outdoor tab – step 10 Railway tracks, beside the invented deck pontoon (test_deck.step).

On a 1920 x 1080 screen with simulated mouse and keys in the maker window's view, first without a terrain:

* **Draw a track**: three clicks and Enter; Backspace, and Ctrl+Z while it is half drawn does nothing; one that begins on another track makes a
  turnout, one across it a crossing; one on the pontoon's deck lies on the deck;
* no button first: a point **dragged**, a new one put in on the line, one deleted with **X**, another track picked with a click;
* **Yard…** with two clicks; every edit is one undo step, back and forth; then Make terrain lays all of it into the ground;
* **Put it on a track** (task 0904g): one click on a track makes a bridge there; its end dragged makes it longer; both are one undo step.

Pictures (the maker window) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/rl xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_rails.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender).
META = {
    "key": "maker_rails",
    "checks": 28,
    "run": "app",
    "about": ("Real app: the Surroundings maker's railway tracks (task 0904c) on a 1920 x 1080 screen – drawn with clicks, a turnout, a crossing, one "
              "on a deck, a point dragged, put in and deleted with no button first, a yard, Ctrl+Z / Ctrl+Shift+Z, a terrain made under it "
              "; a bridge put on a track with a click and its end dragged (task 0904g) (ui_test_maker_rails.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_rails"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_rails.log"), "w")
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


HIGH = [1080]          # the screen's height (ci_real_app.py's own is higher)


def crop_window(path, name):
    """The maker window cut out of the whole screen, for the guide (docs/img/<name>.png, 256 colours)."""
    w = mwin()
    if w is None:
        return
    out = os.path.join(IMG, name + "_window.png")
    got = subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True, check=False).stdout
    HIGH[0] = int(got) if got.isdigit() else 1080
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{max(0, HIGH[0] - w.y - w.height)}",
                    "+repage", "-colors", "256", out], check=False)
    log("window picture", out)


def key(k, at, **mods):
    ev(k, "PRESS", *at, **mods)
    ev(k, "RELEASE", *at, **mods)


def M():
    return mod("blender.maker_rails")


def view_xy(p):
    """A place in the world in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector(p))
    return r.x + q.x, r.y + q.y


def look(at, distance, down=42.0, round_=-28.0):
    from mathutils import Euler, Vector
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(down), 0.0, math.radians(round_))).to_quaternion()
    rv.view_location, rv.view_distance = Vector(at), distance

def RL():
    return mod("blender.rails")


def OR():
    return mod("blender.ops_maker_rails")


def RV():
    return mod("blender.maker_rails_view")


def net():
    return RL().net(bpy.context.scene)


def tracks():
    n = net()
    return [t.id for t in n.tracks] if n is not None else []


def rows():
    n = net()
    return sorted(p.row for p in n.points) if n is not None else []


def tool(name="rail_draw"):
    with ov("WINDOW"):
        return getattr(bpy.ops.fresing, name)("INVOKE_DEFAULT")


def said():
    return f"{OR().SAID} | {MW().HELP['text']} | {tracks()} {rows()}"


def down():
    """The page scrolled to its end: step 10."""
    with ov():
        for _ in range(200):
            bpy.ops.view2d.scroll_down(page=False)
    redraw()


def drag(points):
    """One press at the first pixel, moves over the rest; the release is ``let_go``."""
    move(*points[0])
    ev("LEFTMOUSE", "PRESS", *points[0])
    for p in points[1:]:
        move(*p)


def objects():
    """Which cells of track lie in the scene: they come and go with the net."""
    c = RL().collection(bpy.context.scene)
    return sum(len(o.data.polygons) for o in RL()._objects(c).values() if o.type == "MESH") if c is not None else 0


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
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_deck.step"))
    with ov():
        log("import", data, bpy.ops.fresing.import_step(filepath=data, quality="draft"))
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
    check("Fresing > Surroundings maker… opens on the Outdoor tab", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_ready():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    look((0.0, -60.0, 0.0), 260.0)
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Ready")
    return 0.8



A = [(-120.0, -60.0, 0.0), (10.0, -60.0, 0.0), (120.0, -100.0, 0.0)]


@step
def s_draw():
    r = tool()
    check("Draw a track waits for clicks", "RUNNING_MODAL" in r and "Click along the track" in MW().HELP["text"], said())
    click(*view_xy(A[0]))
    return 0.4


@step
def s_draw2():
    click(*view_xy((30.0, -20.0, 0.0)))
    return 1.0


@step
def s_draw3():
    if len(tracks()) != 1:
        return "again"
    key("Z", view_xy(A[1]), ctrl=True)
    return 0.6


@step
def s_draw4():
    op = OR().tool()
    check("the second click lays the real track; Ctrl+Z half drawn takes nothing away", len(op._pts) == 2 and len(tracks()) == 1 and objects() > 0, said())
    key("BACK_SPACE", view_xy(A[1]))
    return 0.6


@step
def s_draw5():
    check("Backspace takes the click back", len(OR().tool()._pts) == 1 and tracks() == [], said())
    click(*view_xy(A[1]))
    return 0.6


@step
def s_draw6():
    click(*view_xy(A[2]))
    return 0.8


@step
def s_draw7():
    if len(OR().tool()._pts) != 3:
        return "again"
    move(*view_xy((140.0, -120.0, 0.0)))
    return 0.6


@step
def s_draw8():
    check("the light form follows the mouse, its tightest bend on the help line", OR().LIGHT["lines"] and "radius" in MW().HELP["text"], said())
    crop_window(shot("drawing"), "rail_drawing")
    key("RET", view_xy(A[2]))
    return 0.8


@step
def s_drawn():
    sc = bpy.context.scene
    check("Enter ends it: one track, picked, with a bend", tracks() == ["t1"] and OR().picked(sc) == "t1" and len(net().tracks[0].points) == 3, said())
    click(*view_xy((-80.0, -60.0, 0.6)))                 # on it: a turnout
    return 0.6


@step
def s_branch():
    click(*view_xy((40.0, -30.0, 0.0)))
    return 0.8


@step
def s_branch2():
    click(*view_xy((110.0, -30.0, 0.0)))
    return 0.8


@step
def s_branch3():
    key("RET", view_xy((110.0, -30.0, 0.0)))
    return 0.8


@step
def s_branch4():
    n = net()
    check("a track that begins on another one makes a turnout", len(tracks()) == 2 and bool(n.tracks[1].start) and len(rows()) == 1, said())
    S["two"] = RL().text(bpy.context.scene)
    click(*view_xy((-20.0, -140.0, 0.0)))
    return 0.5


@step
def s_cross():
    click(*view_xy((-5.0, 0.0, 0.0)))
    return 0.8


@step
def s_cross2():
    key("RET", view_xy((-5.0, 0.0, 0.0)))
    return 0.8


@step
def s_cross3():
    check("one across them makes crossings", len(tracks()) == 3 and len([p for p in net().points if p.other]) == 2, said())
    S["three"] = RL().text(bpy.context.scene)
    key("ESC", view_xy((-5.0, 0.0, 0.0)))
    return 0.5


@step
def s_esc():
    check("Esc puts the tool away", OR().tool() is None, said())
    down()
    crop_window(shot("drawn"), "rail_drawn")
    key("Z", view_xy((0.0, -20.0, 0.0)), ctrl=True)
    return 1.2


@step
def s_undo():
    if RL().text(bpy.context.scene) == S["three"]:
        return "again"
    check("Ctrl+Z takes the last track with its crossings", RL().text(bpy.context.scene) == S["two"], said())
    key("Z", view_xy((0.0, -20.0, 0.0)), ctrl=True, shift=True)
    return 1.2


@step
def s_redo():
    if RL().text(bpy.context.scene) != S["three"]:
        return "again"
    check("Ctrl+Shift+Z brings it back", objects() > 0, said())
    move(*view_xy((-110.0, -60.0, 0.6)))
    return 0.5


@step
def s_hover():
    check("over a track it says so, no button first", RV().STATE["hover"] == ("track", "t1") and "Click to pick" in MW().HELP["text"], f"{RV().STATE['hover']} {said()}")
    click(*view_xy((-110.0, -60.0, 0.6)))
    return 0.6


def corner():
    return next(p for h, p in RV().shape(bpy.context.scene)["handles"] if h.what == "point" and h.i == 1)


@step
def s_pick():
    check("a click picks it: its points show", OR().picked(bpy.context.scene) == "t1" and len(RV().shape(bpy.context.scene)["handles"]) == 3, said())
    crop_window(shot("picked"), "rail_picked")
    x, y = view_xy(corner())
    q = view_xy((20.0, -75.0, 0.6))
    drag([(x, y), (x + 6, y - 2), ((x + q[0]) / 2, (y + q[1]) / 2), q])
    S["to"] = q
    return 0.8


@step
def s_drag():
    if RV().STATE["hold"] is None or not RV().STATE["hold"].moved:
        return "again"
    crop_window(shot("dragging"), "rail_dragging")
    ev("LEFTMOUSE", "RELEASE", *S["to"])
    return 1.0


@step
def s_drag2():
    if RV().STATE["hold"] is not None:
        return "again"
    p = net().track("t1").points[1]
    check("a point dragged: the track follows, what hangs on it too", math.dist(p, (20.0, -75.0)) < 2.0 and len(tracks()) == 3, f"{p} {said()}")
    S["dragged"] = RL().text(bpy.context.scene)
    w = RL().worked(bpy.context.scene).tracks["t1"]
    q = w.line.at(w.length - 30.0)[0]
    a, b = view_xy((q[0], q[1], 0.75)), view_xy((q[0] + 4.0, q[1] + 14.0, 0.75))
    drag([a, (a[0], a[1] + 6), b])
    S["to"] = b
    return 0.8


@step
def s_insert():
    if RV().STATE["hold"] is None or not RV().STATE["hold"].moved:
        return "again"
    ev("LEFTMOUSE", "RELEASE", *S["to"])
    return 1.0


@step
def s_insert2():
    if RV().STATE["hold"] is not None:
        return "again"
    check("pressed on its line and dragged: a new point there", len(net().track("t1").points) == 4, said())
    p = next(p for h, p in RV().shape(bpy.context.scene)["handles"] if h.what == "point" and h.i == 2)
    move(*view_xy(p))
    S["p"] = view_xy(p)
    return 0.5


@step
def s_delete():
    key("X", S["p"])
    return 1.0


@step
def s_delete2():
    check("X over a point deletes it", len(net().track("t1").points) == 3, f"{RV().STATE['hover']} {said()}")
    for _k in range(3):
        key("Z", view_xy((0.0, -20.0, 0.0)), ctrl=True)
    return 2.0


@step
def s_undo3():
    if RL().text(bpy.context.scene) != S["three"]:
        return "again"
    check("three edits, three steps of Ctrl+Z", True, said())
    look((0.0, 0.0, 3.0), 110.0)
    tool()
    return 0.8


@step
def s_deck():
    click(*view_xy((-22.0, 5.0, 3.0)))
    return 0.6


@step
def s_deck2():
    click(*view_xy((-6.0, 5.0, 3.0)))
    return 0.8


@step
def s_deck3():
    key("RET", view_xy((-6.0, 5.0, 3.0)))
    return 0.8


@step
def s_deck4():
    t = net().tracks[-1]
    w = RL().worked(bpy.context.scene).tracks[t.id]
    check("one on the pontoon's deck lies on the deck", len(tracks()) == 4 and t.floor and w.height(5.0)[0] >= 3.0, f"{w.height(5.0)[0]} {said()}")
    crop_window(shot("deck"), "rail_deck")
    key("ESC", view_xy((-6.0, 5.0, 3.0)))
    look((0.0, -210.0, 0.0), 300.0)
    return 0.8


@step
def s_line0():
    tool()
    return 0.5


@step
def s_line():
    click(*view_xy((-150.0, -200.0, 0.0)))
    return 0.6


@step
def s_line2():
    click(*view_xy((150.0, -200.0, 0.0)))
    return 0.8


@step
def s_line3():
    key("RET", view_xy((150.0, -200.0, 0.0)))
    return 0.8


@step
def s_line4():
    if len(tracks()) != 5:
        return "again"
    key("ESC", view_xy((150.0, -200.0, 0.0)))
    return 0.6


@step
def s_yard():
    r = tool("rail_yard")
    check("Yard… asks for the track it leaves", "RUNNING_MODAL" in r and "track the yard leaves" in MW().HELP["text"], said())
    click(*view_xy((-130.0, -200.0, 0.6)))
    return 0.6


@step
def s_yard2():
    move(*view_xy((140.0, -225.0, 0.0)))
    return 0.8


@step
def s_yard3():
    check("the yard follows the mouse as light lines", len(OR().LIGHT["lines"]) >= 3, said())
    crop_window(shot("yard_light"), "rail_yard_light")
    click(*view_xy((140.0, -225.0, 0.0)))
    return 1.5


@step
def s_yard4():
    if len(tracks()) < 10:
        return "again"
    check("the second click lays it", len(tracks()) == 10 and not OR().SAID["bad"], said())
    key("ESC", view_xy((140.0, -225.0, 0.0)))
    return 0.6


@step
def s_yard5():
    crop_window(shot("yard"), "rail_yard")
    S["text"] = RL().text(bpy.context.scene)
    o = bpy.context.scene.fresing.maker.outdoor
    with ov():
        o.size = "LARGE"
        r = bpy.ops.fresing.terrain_make("EXEC_DEFAULT", True)
    check("Make terrain lays the tracks into the ground", r == {"FINISHED"} and mod("blender.maker_terrain").current(bpy.context.scene).stamp("rails") is not None, said())
    return 2.0


@step
def s_terrain():
    look((-20.0, -70.0, 0.0), 130.0)
    return 1.0


@step
def s_terrain2():
    crop_window(shot("terrain"), "rail_terrain")
    down()
    return 1.0


@step
def s_page():
    crop_window(shot("page"), "rail_page")
    bpy.context.scene.fresing.maker.mode = "MORE"
    redraw()
    return 0.6


@step
def s_page2():
    down()
    return 0.6


@step
def s_page3():
    crop_window(shot("page_more"), "rail_page_more")
    bpy.context.scene.fresing.maker.outdoor.view = "MAP"
    return 1.2


@step
def s_map():
    crop_window(shot("map"), "rail_map")
    return 0.3


def works():
    return net().works


@step
def s_bridge():
    sc = bpy.context.scene
    sc.fresing.maker.outdoor.view = "3D"
    t = RL().worked(sc).tracks["t5"]
    S["m"] = 0.5 * t.length
    q = t.line.at(S["m"])[0]
    S["at"] = (float(q[0]), float(q[1]), float(t.height(S["m"])[0]))
    look(S["at"], 90.0)
    return 1.2


@step
def s_bridge2():
    r = tool("rail_work_put")
    check("Put it on a track waits for a click on one", "RUNNING_MODAL" in r and "Click on a track" in MW().HELP["text"], said())
    move(*view_xy(S["at"]))
    return 0.6


@step
def s_bridge3():
    S["before"] = RL().text(bpy.context.scene)
    click(*view_xy(S["at"]))
    return 1.5


@step
def s_bridge4():
    if not works():
        return "again"
    k = works()[0]
    n = len(mod("blender.rail_works").objects(RL().collection(bpy.context.scene))[k.id].data.polygons)
    check("the click makes a bridge there, picked", k.on == "t5" and k.a < S["m"] < k.b and n > 500 and OR().picked(bpy.context.scene) == k.id and not OR().SAID["bad"],
          f"{k} {n} {said()}")
    key("ESC", view_xy(S["at"]))
    return 0.8


@step
def s_bridge5():
    down()
    crop_window(shot("bridge"), "rail_bridge")
    a = mod("blender.maker_rail_works").ends(bpy.context.scene, works()[0].id)[1]
    t = RL().worked(bpy.context.scene).tracks["t5"]
    q = t.line.at(works()[0].b + 12.0)[0]
    x, y = view_xy(a)
    to = view_xy((float(q[0]), float(q[1]), a[2]))
    S["b"] = works()[0].b
    drag([(x, y), (x + 5, y), ((x + to[0]) / 2, (y + to[1]) / 2), to])
    S["to"] = to
    return 0.8


@step
def s_bridge6():
    if RV().STATE["hold"] is None or not RV().STATE["hold"].moved:
        return "again"
    ev("LEFTMOUSE", "RELEASE", *S["to"])
    return 1.5


@step
def s_bridge7():
    if RV().STATE["hold"] is not None:
        return "again"
    check("its end dragged along the track makes it longer", abs(works()[0].b - S["b"] - 12.0) < 1.5, f"{S['b']} {works()} {said()}")
    key("Z", view_xy((S["at"][0], S["at"][1] + 15.0, S["at"][2])), ctrl=True)
    return 1.5


@step
def s_bridge8():
    if not works() or abs(works()[0].b - S["b"]) > 0.01:
        return "again"
    check("Ctrl+Z puts the end back", True, said())
    key("Z", view_xy((S["at"][0], S["at"][1] + 15.0, S["at"][2])), ctrl=True)
    return 1.5


@step
def s_bridge9():
    if works():
        return "again"
    check("once more takes the bridge away", RL().text(bpy.context.scene) == S["before"] and
          not mod("blender.rail_works").objects(RL().collection(bpy.context.scene)), said())
    return 0.3


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_rails.json"), "w"), indent=1, default=str)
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
