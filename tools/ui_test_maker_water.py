"""Real-app test, task 0631c: the Surroundings maker's Outdoor tab – the Water step.

On a 1920 x 1080 screen: the test crane is imported; Fresing > Surroundings maker… opens on the Outdoor tab; the test
terrain is made (hills, a hollow dug east of the machine); then with simulated clicks and keys in the window's view:

* **Draw a pond**: five clicks round its outline, Backspace takes a sixth back, Enter closes it – a pond, picked;
* **Ctrl+Z** (pressed in the view while the tool runs and nothing is pending) takes the pond away; **Ctrl+Shift+Z**
  brings it back;
* **Draw a river**: three clicks along its way, Enter ends it – its water never rises downstream;
* **Fill a lake**: one click in the hollow – a lake under its spill level; Ctrl+Z, Ctrl+Shift+Z;
* a click on a hill top with Fill a lake is refused in words on the page's message row, nothing made;
* the picked lake's level typed on the page (its field) moves the lake; Esc ends the tool;
* task 0850b: **Make a drop** clicked on the river twice, Ctrl+Z and Ctrl+Shift+Z in the view; a waterfall and a weir put
  there, undone and back; a click on a drop's mark in the view picks it.

Pictures (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mw xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_water.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_water",
    "checks": 22,
    "run": "app",
    "about": ("Real app: the Surroundings maker's Water step (task 0631c) on a 1920 x 1080 screen – a pond drawn with "
              "clicks round its outline (Backspace, Enter), Ctrl+Z / Ctrl+Shift+Z in the view, a river clicked along "
              "its way, a lake filled with one click in a hollow, a refused click on a hill top, the lake's level "
              "typed on the page; task 0850b: Make a drop clicked on the river, Ctrl+Z / Ctrl+Shift+Z, a waterfall and a "
              "weir put there, undone and back, a drop picked by its mark in the view (ui_test_maker_water.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_water"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_water.log"), "w")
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




def MWa():
    return mod("blender.maker_water")


def OWa():
    return mod("blender.ops_maker_water")


def key(k, at, **mods):
    ev(k, "PRESS", *at, **mods)
    ev(k, "RELEASE", *at, **mods)


def ids():
    t = MT().current(bpy.context.scene)
    return [b.id for b in OWa().bodies(bpy.context.scene)] if t is not None else []


def clicks(points):
    for p in points:
        click(*view_xy(p))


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
    cx, cy = MT()._middle(t)
    S["c"] = (cx, cy)
    S["hollow"] = (cx + 32.0, cy - 30.0)
    for _ in range(4):
        t.dab("lower", cx + 32.0, cy - 30.0, 14.0, 0.6)
    MT().update(sc)
    import numpy as np
    j, i = np.unravel_index(int(np.argmax(t.h)), t.h.shape)
    S["top"] = (t.origin[0] + i * t.step, t.origin[1] + j * t.step)
    from mathutils import Euler, Vector
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(30), 0.0, 0.0)).to_quaternion()
    rv.view_location = Vector((cx, cy - 5.0, 0.0))
    rv.view_distance = 170.0
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Ready")
    check("the test terrain with a hollow, the Water step drawn", t is not None
          and "Water" in " ".join(mod("blender.ui_maker_outdoor").STEPS))
    return 0.8


@step
def s_pond():
    cx, cy = S["c"]
    px, py = cx - 30.0, cy - 30.0
    S["pond"] = [(px - 8, py - 4), (px + 6, py - 6), (px + 9, py + 4), (px, py + 9), (px - 9, py + 5)]
    with ov("WINDOW"):
        r = bpy.ops.fresing.water_draw("INVOKE_DEFAULT", kind="POND")
    check("Draw a pond starts in the window's view", "RUNNING_MODAL" in r, str(r))
    move(*view_xy(S["pond"][0]))
    return 0.4


@step
def s_pond2():
    clicks(S["pond"] + [(S["c"][0] - 22.0, S["c"][1] - 12.0)])
    at = view_xy(S["c"])
    key("BACK_SPACE", at)
    key("RET", at)
    return 1.0


@step
def s_pond3():
    sc = bpy.context.scene
    t = MT().current(sc)
    st = t.stamp("pond 1") if t is not None else None
    check("five clicks, Backspace and Enter make a pond of five corners, picked", st is not None
          and len(st.outline) == 5 and sc.fresing.maker.water_pick == "pond 1"
          and "pond 1" in MWa().objects(sc), f"{ids()} {getattr(st, 'outline', None)}")
    shot("pond")
    key("Z", view_xy(S["c"]), ctrl=True)
    return 1.0


@step
def s_pond_undo():
    check("Ctrl+Z in the view takes the pond away", "pond 1" not in ids()
          and "pond 1" not in MWa().objects(bpy.context.scene), str(ids()))
    key("Z", view_xy(S["c"]), ctrl=True, shift=True)
    return 1.0


@step
def s_pond_redo():
    check("Ctrl+Shift+Z brings it back", "pond 1" in ids() and "pond 1" in MWa().objects(bpy.context.scene),
          str(ids()))
    esc(view_xy(S["c"]))
    return 0.5


@step
def s_river():
    check("Esc ends the tool", not OWa().running())
    cx, cy = S["c"]
    S["river"] = [(cx - 50.0, cy + 30.0), (cx, cy + 40.0), (cx + 45.0, cy + 30.0)]
    with ov("WINDOW"):
        bpy.ops.fresing.water_draw("INVOKE_DEFAULT", kind="RIVER")
    move(*view_xy(S["river"][0]))
    return 0.4


@step
def s_river2():
    clicks(S["river"])
    key("RET", view_xy(S["c"]))
    return 1.0


@step
def s_river3():
    import numpy as np
    t = MT().current(bpy.context.scene)
    r = t.stamp("river 1")
    check("three clicks and Enter make a river whose water never rises downstream", r is not None
          and len(r.points) == 3 and bool(np.all(np.diff(np.asarray(r.water_levels())) <= 1e-6)),
          str(getattr(r, "levels", None)))
    esc(view_xy(S["c"]))
    return 0.5


@step
def s_lake():
    with ov("WINDOW"):
        bpy.ops.fresing.water_draw("INVOKE_DEFAULT", kind="LAKE")
    move(*view_xy(S["top"]))
    return 0.4


@step
def s_lake_refused():
    click(*view_xy(S["top"]))
    return 1.0


@step
def s_lake2():
    check("a click on a hill top is refused in words, nothing made", "lake 1" not in ids()
          and OWa().SAID["bad"] and "hollow" in OWa().SAID["text"], OWa().SAID["text"])
    click(*view_xy(S["hollow"]))
    return 1.2


@step
def s_lake3():
    sc = bpy.context.scene
    t = MT().current(sc)
    st = t.stamp("lake 1")
    w = MWa().water(sc)
    check("one click in the hollow fills a lake, picked, with water in it", st is not None
          and sc.fresing.maker.water_pick == "lake 1" and w.body("lake 1") is not None
          and bool(w.body("lake 1").wet.any()), str(ids()))
    S["lake_level"] = float(st.level) if st is not None else 0.0
    path = shot("water")
    crop_window(path, "maker_water")
    key("Z", view_xy(S["c"]), ctrl=True)
    return 1.0


@step
def s_lake_undo():
    check("Ctrl+Z takes the lake away (the pond and river stay)", ids() == ["pond 1", "river 1"], str(ids()))
    key("Z", view_xy(S["c"]), ctrl=True, shift=True)
    return 1.0


@step
def s_lake_redo():
    check("Ctrl+Shift+Z brings the lake back", ids() == ["pond 1", "river 1", "lake 1"], str(ids()))
    esc(view_xy(S["c"]))
    sc = bpy.context.scene
    if sc.fresing.maker.water_pick != "lake 1":
        with ov():
            bpy.ops.fresing.water_pick("EXEC_DEFAULT", True, sid="lake 1")
    sc.fresing.maker.water_level = S["lake_level"] - 0.3
    return 0.8


@step
def s_level():
    t = MT().current(bpy.context.scene)
    st = t.stamp("lake 1")
    check("the lake's level typed on the page moves it", st is not None
          and abs(float(st.level) - (S["lake_level"] - 0.3)) < 1e-3, f"{getattr(st, 'level', None)}")
    return 0.3


def OFa():
    return mod("blender.ops_maker_falls")


def drops():
    return [(round(p.fall.height, 1), p.choice.kind if p.choice else "") for p in OFa().places(bpy.context.scene)]


def on_river(s):
    """The view's pixel over the river's water ``s`` m along it (the ground the click meets)."""
    import numpy as np
    r = MT().current(bpy.context.scene).stamp("river 1")
    L = mod("core.water")._arc(r._P())
    return view_xy([float(np.interp(s, L, r._P()[:, k])) for k in (0, 1)])


@step
def s_drop():
    with ov():
        bpy.ops.fresing.water_pick("EXEC_DEFAULT", True, sid="river 1")
    S["drops0"] = drops()
    bpy.context.scene.fresing.maker.fall_height = 2.0
    with ov("WINDOW"):
        r = bpy.ops.fresing.fall_drop("INVOKE_DEFAULT")
    check("Make a drop starts in the window's view", "RUNNING_MODAL" in r, str(r))
    move(*on_river(35.0))
    return 0.4


@step
def s_drop2():
    click(*on_river(35.0))
    return 1.0


@step
def s_drop3():
    check("a click on the river makes a drop of 2 m, nothing on it", len(drops()) == len(S["drops0"]) + 1
          and (2.0, "") in drops(), f"{S['drops0']} -> {drops()} {OWa().SAID['text']}")
    key("Z", view_xy(S["c"]), ctrl=True)
    return 1.0


@step
def s_drop_undo():
    check("Ctrl+Z in the view takes the drop away", drops() == S["drops0"], str(drops()))
    key("Z", view_xy(S["c"]), ctrl=True, shift=True)
    return 1.0


@step
def s_drop_redo():
    check("Ctrl+Shift+Z brings it back", (2.0, "") in drops(), str(drops()))
    bpy.context.scene.fresing.maker.fall_height = 1.0
    click(*on_river(65.0))
    return 1.0


@step
def s_kinds():
    esc(view_xy(S["c"]))
    sc = bpy.context.scene
    hs = [h for h, _k in drops()]
    S["i"], S["j"] = hs.index(2.0), hs.index(1.0)
    for n, kind in ((S["j"], "WEIR"), (S["i"], "WATERFALL")):
        with ov():
            bpy.ops.fresing.fall_pick("EXEC_DEFAULT", True, n=n)
            bpy.ops.fresing.fall_kind("EXEC_DEFAULT", True, kind=kind)
    check("a waterfall and a weir stand at the two drops", drops()[S["i"]] == (2.0, "waterfall")
          and drops()[S["j"]] == (1.0, "weir") and len(mod("blender.maker_falls").objects(sc)) >= 8, str(drops()))
    with ov():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_kinds_undo():
    check("one undo takes only the waterfall away", drops()[S["i"]][1] == "" and drops()[S["j"]][1] == "weir", str(drops()))
    with ov():
        bpy.ops.ed.redo()
    return 1.0


@step
def s_mark():
    check("one redo brings the waterfall back, drawn", drops()[S["i"]][1] == "waterfall" and all(
        len(ob.data.vertices) for ob in mod("blender.maker_falls").objects(bpy.context.scene).values()), str(drops()))
    V, a = mod("blender.maker_falls_view"), MW().area_of(mwin())
    f = OFa().places(bpy.context.scene)[S["j"]].fall
    q = mod("blender.maker_site_view")._pixel(a, (f.x, f.y, f.top + V.OVER))
    r = region(a)
    S["mark"] = (r.x + q.x, r.y + q.y + V.PX * (bpy.context.preferences.system.ui_scale or 1.0))
    move(*S["mark"])
    return 0.4


@step
def s_mark2():
    click(*S["mark"])
    return 0.8


@step
def s_mark3():
    p = OFa().picked(bpy.context.scene)
    check("a click on a drop's mark in the view picks that drop", p is not None and round(p.fall.height, 1) == 1.0,
          OFa().label(p, 0) if p else "none")
    crop_window(shot("falls"), "maker_falls")
    return 0.3


@step
def s_page():
    """The page scrolled down to 7 Water, for the guide's picture (no check)."""
    with ov("TOOLS"):
        bpy.ops.view2d.pan(deltay=-900)
    return 0.8


@step
def s_page_shot():
    crop_window(shot("page"), "maker_water_page")
    return 0.3


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_water.json"), "w"), indent=1,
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
