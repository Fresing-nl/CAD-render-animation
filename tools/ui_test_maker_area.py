"""Real-app test, task 0860h: Generate a yard, quay or field… on the Surroundings maker's Outdoor tab, and step 11.

On a 1920 x 1080 screen: the test crane is imported, Fresing > Surroundings maker… opens on Outdoor. With mouse clicks:

* the page opens; Yard and **Generate**: a yard stands round the crane, the crane never moved; **Again**, **Back**, Ctrl+Z;
* the Quay tile and Generate: the sea comes; the Field tile and Generate: it goes again;
* a fence is changed: Again asks in a box that names it, Esc leaves everything;
* step 11: a surface and a fence drawn with clicks in the view, a gate clicked into the fence, the surface moved; one Ctrl+Z each;
* a hall of the user's own: Put this workshop on my terrain.

The maker window's pictures go to $UITEST_OUT/img (UI scale 1 and 1.25).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mar xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_area.py
"""

META = {
    "key": "maker_area",
    "secs": 240,  # Planning estimate until CI records clicks. Headless actions 152 s, waits 55 s, plus startup and screenshots.
    "checks": 12,
    "run": "app",
    "about": ("Real app: Generate a yard, quay or field… (task 0860h) by clicks – yard, Again, Back, Ctrl+Z, quay and its sea, field, the "
              "question before a changed fence, a surface, a fence and its gate drawn in the view and moved, a workshop put on the terrain "
              "(ui_test_maker_area.py)"),
}

import importlib
import json
import math
import os
import subprocess
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_area"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_area.log"), "w")
RESULTS = []
S = {}
R = {"times": {}}
STEPS = []
T0 = time.perf_counter()


def log(*a):
    msg = f"{time.perf_counter() - T0:.1f} " + " ".join(str(x) for x in a)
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


def WS():
    return mod("blender.maker_workshop")


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS"):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = mwin()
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


def move(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y, **mods)


def click(x, y, **mods):
    move(x, y, **mods)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(t, **mods):
    x, y = view_middle()
    ev(t, "PRESS", x, y, **mods)
    ev(t, "RELEASE", x, y, **mods)


def view_middle():
    a = MW().area_of(mwin())
    r = region(a)
    return r.x + r.width * 0.5, r.y + r.height * 0.5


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


def crop_window(path):
    """The maker window's part of a whole-screen picture (as the guide shows it)."""
    w = mwin()
    if w is None or not os.path.isfile(path):
        return path
    H = win0().height
    out = path[:-4] + "_window.png"
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{H - w.y - w.height}", "+repage", out],
                   check=False)
    return out


def root():
    return WS().machine_roots(bpy.context.scene)[0]


def OA():
    return mod("blender.ops_maker_area")


def MA():
    return mod("blender.maker_area")


def MT():
    return mod("blender.maker_terrain")


def scene():
    return bpy.context.scene


def rec():
    return MA().record(scene())


def stood():
    return (root().matrix_world.translation - S["crane"].translation).length < 1e-6


def view_xy(p):
    """A place in the world in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector(p))
    return r.x + q.x, r.y + q.y


def look(at, distance, down=35.0, round_=0.0):
    from mathutils import Euler, Vector
    rv = MW().area_of(mwin()).spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler((math.radians(down), 0.0, math.radians(round_))).to_quaternion()
    rv.view_location, rv.view_distance = Vector(at), distance


def ground(x, y):
    return (x, y, float(MT().current(scene()).height(x, y)))


def solid():
    """The views in Solid: the looks' shaders take minutes without a graphics card, and nothing here looks at them."""
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D" and a.spaces.active.shading.type != "SOLID":
                a.spaces.active.shading.type = "SOLID"


def press(xy):
    """A click on a button of the page: the mouse goes there first and rests, as a hand does (a press in the same moment
    as the move is not taken by the button)."""
    x, y = xy[0], mwin().height - xy[1]
    move(x - 3, y)
    move(x, y)

    def down():
        move(x + 1, y)
        ev("LEFTMOUSE", "PRESS", x + 1, y)
        ev("LEFTMOUSE", "RELEASE", x + 1, y)
    bpy.app.timers.register(down, first_interval=0.25)


def clicked(name, xy, done, before=None):
    """Steps: a click on the page's button at ``xy``, waited for until ``done()``. The slow drawing without a graphics card
    can fall between the mouse's move and the press, and the press is lost: then once more (written in the log)."""
    def go():
        if before is not None:
            before()
        S["tries"] = 0
        press(xy)
        return 0.7

    def wait():
        if done():
            return 0.2
        if mod("blender.vehicle_ahead").S["job"] is not None:                 # (new vehicles' shapes are made first, once on a PC)
            S["shapes"] = S.get("shapes", 0) + 1
            S["again"] = 0 if S["shapes"] < 600 else S["again"]
            return "again"
        S["tries"] += 1
        if S["tries"] % 6 == 0:
            log("pressed once more:", name)
            press(xy)
        return "again"
    go.__name__, wait.__name__ = f"s_{name}", f"s_{name}_done"
    step(go)
    step(wait)


def click_ground(x, y):
    """Steps: the mouse goes over the ground at (x, y), rests, clicks."""
    def over():
        S["xy"] = view_xy(ground(x, y))
        move(S["xy"][0] - 4, S["xy"][1])
        move(*S["xy"])
        return 0.4

    def down():
        click(*S["xy"])
        return 0.6
    over.__name__, down.__name__ = f"s_over_{x}_{y}", f"s_click_{x}_{y}"
    step(over)
    step(down)


def hit(k, wait=0.6):
    def fn():
        key(k)
        return wait
    fn.__name__ = "s_key_" + k
    step(fn)


def tool(kind):
    def fn():
        with ov("WINDOW"):
            log("tool", kind, bpy.ops.fresing.area_draw("INVOKE_DEFAULT", kind=kind))
        return 0.6
    fn.__name__ = "s_tool_" + kind
    step(fn)


# Where the page's buttons are, in pixels from the maker window's top left at UI scale 1.
KINDS = {"yard": (71, 212), "quay": (197, 212), "field": (324, 212)}
AT = {"generate": (207, 355), "again": (115, 382), "back": (298, 382)}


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
    mod("blender.workspaces").use_all(scene())
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_crane_a.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    solid()
    return "again" if scene().fresing.model_count == 0 else 0.8


@step
def s_open():
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    return 0.3


@step
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    solid()
    mk = scene().fresing.maker
    mk.tab, mk.mode = "OUTDOOR", "SIMPLE"
    S["crane"] = root().matrix_world.copy()
    return 1.0


@step
def s_closed_shot():
    crop_window(shot("0860h_closed"))
    with ov():
        bpy.ops.fresing.area_page("EXEC_DEFAULT")
    return 1.0


@step
def s_page_open():
    press((200, 900))                                     # (the first click only gives the page the focus)
    return 3.0                                            # (the pictures are read in the background)


@step
def s_page_shot():
    crop_window(shot("0860h_page"))
    OA().FORM["size"] = "S"
    OA().FORM["text"] = "2"
    return 0.5


clicked("tile_yard", KINDS["yard"], lambda: OA().FORM["kind"] == "yard")
clicked("yard", AT["generate"], lambda: rec() is not None)


@step
def s_yard():
    solid()
    r = rec()
    check("Yard and Generate clicked: a yard round the crane, the crane where it was", r["kind"] == "yard" and r["number"] == 2 and stood()
          and len(MA().objects(scene())) >= 2 and MA().by_hand(scene()) == [], f"{r['kind']} {r['number']} {OA().SAID}")
    S["marks"] = MA()._marks(scene())
    return 1.5


@step
def s_yard_shot():
    crop_window(shot("0860h_yard"))
    return 0.3


clicked("again", AT["again"], lambda: rec()["number"] == 3)
clicked("back", AT["back"], lambda: rec()["number"] == 2)


@step
def s_back():
    check("Again, then Back: the same yard as before", MA()._marks(scene()) == S["marks"] and stood())
    key("Z", ctrl=True)
    return 1.5


@step
def s_undone():
    if rec() is None or rec()["number"] != 3:
        return "again"
    check("Ctrl+Z: the one before it is back, drawn and whole", set(MA().objects(scene())) >= {"area slab", "area fence"}
          and MA().by_hand(scene()) == [] and stood(), str(MA().by_hand(scene())))
    return 0.5


clicked("tile_quay", KINDS["quay"], lambda: OA().FORM["kind"] == "quay")
clicked("quay", AT["generate"], lambda: rec()["kind"] == "quay")


@step
def s_quay():
    solid()
    q = MT().current(scene()).stamp("area quay")
    check("Quay and Generate: a quay at the sea", scene().fresing.background == "SEA" and "area quay" in MA().objects(scene()) and stood()
          and abs(mod("blender.surroundings").waterline(scene()) - q.level) < 2e-3, scene().fresing.background)
    return 1.5


@step
def s_quay_shot():
    crop_window(shot("0860h_quay"))
    return 0.3


clicked("tile_field", KINDS["field"], lambda: OA().FORM["kind"] == "field")
clicked("field", AT["generate"], lambda: rec()["kind"] == "field")


@step
def s_field():
    solid()
    check("Field and Generate: hills and a road, the sea is gone", scene().fresing.background == "SKY" and stood()
          and "area road" in {r.id for r in mod("core.roads").roads(MT().current(scene()))}, scene().fresing.background)
    return 1.5


@step
def s_field_shot():
    crop_window(shot("0860h_field"))
    return 0.3


clicked("tile_yard_2", KINDS["yard"], lambda: OA().FORM["kind"] == "yard")
clicked("yard_2", AT["generate"], lambda: rec()["kind"] == "yard")


@step
def s_change_fence():
    with ov():
        scene().fresing.maker.area_pick = "area fence"
        S["style"] = "mesh" if MT().current(scene()).stamp("area fence").style == "palisade" else "palisade"
        scene().fresing.maker.area_style = S["style"].upper()
        bpy.ops.ed.undo_push(message="Another fence")
    S["asked"] = []
    S["ask"] = OA()._ask

    def seen(op, context, *a, **k):
        S["asked"].append(OA().would_lose(scene())[1])
        return S["ask"](op, context, *a, **k)
    OA()._ask = seen
    S["n"] = rec()["number"]
    return 0.8


clicked("ask", AT["again"], lambda: bool(S["asked"]))


@step
def s_asked():
    crop_window(shot("0860h_question"))
    key("ESC")
    return 1.0


@step
def s_not_done():
    OA()._ask = S["ask"]
    check("a changed fence: it asks first and names it, Esc keeps everything", "fence" in S["asked"][0] and rec()["number"] == S["n"]
          and MT().current(scene()).stamp("area fence").style == S["style"], str(S["asked"]))
    with ov():
        bpy.ops.fresing.area_page("EXEC_DEFAULT")
    scene().fresing.maker.mode = "MORE"
    MT().make(scene(), 120.0, 120.0, 1.0)                 # flat ground of the user's own for the drawing
    look((0.0, 0.0, 0.0), 130.0)
    solid()
    return 1.5


tool("SURFACE")
for _p in ((-40, -40), (-15, -40), (-15, -25), (-40, -25)):
    click_ground(*_p)
hit("RET", 1.0)
hit("ESC")


@step
def s_surface():
    st = OA().picked(scene())
    check("Surface…: four clicks and Enter make a slab", st is not None and st.KIND == "surface" and len(st.outline) == 4
          and st.id in MA().objects(scene()), str(OA().PSAID))
    S["surface"] = st.id if st else ""
    return 0.3


tool("MOVE")
click_ground(-28, -32)
click_ground(-28, -22)


@step
def s_moved():
    ys = [p[1] for p in MT().current(scene()).stamp(S["surface"]).outline]
    check("Move…: two clicks take it 10 m along", abs(min(ys) + 30) < 0.8 and abs(max(ys) + 15) < 0.8, str(ys))
    return 0.3


tool("FENCE")                                              # (Move… ends by itself after its second click)
for _p in ((15, -42), (42, -42), (42, -18)):
    click_ground(*_p)
hit("RET", 1.0)
hit("ESC")
tool("GATE")
click_ground(28, -42)
hit("ESC")


@step
def s_fence():
    st = OA().picked(scene())
    check("Fence…: three clicks and Enter; Gate…: a click puts a gate in it", st is not None and st.KIND == "fence" and len(st.gates) == 1
          and not st.closed, f"{st and st.points} {st and st.gates} {OA().PSAID}")
    with ov():
        for _ in range(80):
            bpy.ops.view2d.scroll_down(page=False)
    return 1.0


@step
def s_step_shot():
    crop_window(shot("0860h_step10"))
    key("Z", ctrl=True)
    return 1.0


@step
def s_gate_undone():
    st = next((s for s in OA().rows(scene()) if s.KIND == "fence"), None)
    if st is None or st.gates:
        return "again"
    check("Ctrl+Z takes the gate out, the fence stays drawn", st.id in MA().objects(scene()))
    return 0.3


@step
def s_hall():
    OG = mod("blender.ops_maker_generate")
    OG.forget()
    OG.FORM["size"] = "S"
    OG.generate(scene(), "2")
    scene().fresing.maker.site_pick = ""
    CP = mod("blender.maker_car_park")
    for p in list(CP.parks(scene())):                     # (the last yard's car park stands before the door: no way there)
        CP.remove(scene(), p["id"])
    with ov():
        S["r"] = bpy.ops.fresing.area_workshop("EXEC_DEFAULT", True)
    solid()
    return 1.0


@step
def s_hall_down():
    b = max(mod("blender.maker_site").buildings(scene()), key=lambda q: q.area)       # (none picked: the biggest)
    t = MT().current(scene())
    check("Put this workshop on my terrain: level ground and a road to its door", S["r"] == {"FINISHED"}
          and t.stamp(f"pad {b.id}") is not None and f"way {b.id}" in {r.id for r in mod("core.roads").roads(t)}, str(S["r"]))
    bpy.context.preferences.view.ui_scale = 1.25
    MW().W["laid"] = False
    mod("blender.ui").fold_set("FRESING_FOLD_maker_area", True)
    with ov():
        bpy.ops.fresing.area_page("EXEC_DEFAULT")
        for _ in range(80):
            bpy.ops.view2d.scroll_up(page=False)
    return 2.0


@step
def s_wishes_shot():
    crop_window(shot("0860h_wishes_125"))
    mod("blender.ui").fold_set("FRESING_FOLD_maker_area", False)
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.view.ui_scale = 1.0
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_maker_area.json"), "w"), indent=1, default=str)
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
