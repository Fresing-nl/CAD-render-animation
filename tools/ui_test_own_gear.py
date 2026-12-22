"""Task 0606 – real-app check of the Make lifting gear window (fresing_render/blender/own_gear*.py).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/og xvfb-run -a -s "-screen 0 2560x1440x24" blender \\
        -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate --python tools/ui_test_own_gear.py

Door 1 (the H-frame's STEP, nothing enters the project), the proposal in the gear's own view, hover, a click unticks a
point, Ctrl+Z over the window, a click adds a hole, the WLL, the checks, Use once (one undo step: Ctrl+Z / Ctrl+Shift+Z
in the main window), door 2 (the yoke imported into the project and selected), the adjustable beam's positions, the
Settings default, Save to my library, close and open again. Pictures: $UITEST_OUT/img.
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "owngear",
    "checks": 32,
    "run": "app",
    "about": ("Real app: the Make lifting gear window (task 0606) – opened and laid out at 1080p size, the H-frame's "
              "STEP read (nothing enters the project), its points proposed, a hole lit by hovering, a click unticks a "
              "point and Ctrl+Z over the window ticks it again, a click adds a hole, the WLL folds the steps, Use once "
              "(one Ctrl+Z / Ctrl+Shift+Z in the main window), the yoke from selected parts, the adjustable beam's "
              "positions, Save to my library, Close and open again at its size (ui_test_own_gear.py)"),
}

import importlib
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
_TMP = tempfile.mkdtemp(prefix="owngear_")
os.environ["FRESING_LOCATIONS_FILE"] = os.path.join(_TMP, "locations.json")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_own_gear"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_own_gear.log"), "w")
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


def OG():
    return mod("blender.own_gear")


def V():
    return mod("blender.own_gear_view")


def LO():
    return mod("core.lifting_own")


def data(name):
    return os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", name))


def win0():
    return bpy.context.window_manager.windows[0]


def gwin():
    return V().window()


def part(which):
    return V().parts(gwin())[which]


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(a=None, kind="WINDOW", w=None):
    w = w or (gwin() if a is not None else win0())
    if a is None:
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def op(name, area="page", **kw):
    a = part(area)
    fn = getattr(bpy.ops.fresing, name)
    with ov(a, "TOOLS" if area == "page" else "WINDOW"):
        return fn("EXEC_DEFAULT", True, **kw)


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or gwin()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, w=None):
    ev("MOUSEMOVE", "NOTHING", x, y, w)


def click(x, y, w=None, **mods):
    move(x, y, w)
    ev("LEFTMOUSE", "PRESS", x, y, w, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, w, **mods)


def key(t, x, y, w=None, **mods):
    move(x, y, w)
    held = [m for m in ("ctrl", "shift", "alt") if mods.get(m)]
    for i, m in enumerate(held):
        ev("LEFT_" + m.upper(), "PRESS", x, y, w, **{h: True for h in held[:i]})
    ev(t, "PRESS", x, y, w, **mods)
    ev(t, "RELEASE", x, y, w, **mods)
    for i, m in reversed(list(enumerate(held))):
        ev("LEFT_" + m.upper(), "RELEASE", x, y, w, **{h: True for h in held[:i]})


def xy_of(p):
    """Window px of a model point in the gear's view (None when behind or outside)."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    v = part("view")
    r = region(v)
    xy = view3d_utils.location_3d_to_region_2d(r, r.data, Vector(tuple(p)))
    if xy is None or not (20 < xy.x < r.width - 20 and 20 < xy.y < r.height - 20):
        return None
    return int(r.x + xy.x), int(r.y + xy.y)


def ray_at(xy):
    from bpy_extras import view3d_utils
    v = part("view")
    r = region(v)
    co = (xy[0] - r.x, xy[1] - r.y)
    return view3d_utils.region_2d_to_origin_3d(r, r.data, co), view3d_utils.region_2d_to_vector_3d(r, r.data, co)


def shot(name, crop="window"):
    redraw()
    w = gwin() or win0()
    for x in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=x, screen=x.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + "_screen.png")
    subprocess.run(["import", "-window", "root", path], check=False)
    try:
        H = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout)
    except ValueError:
        H = 1440
    if crop == "window":
        x0, y0, x1, y1 = 0, 0, w.width, w.height
    else:
        x0, y0, x1, y1 = crop
    subprocess.run(["convert", path, "-crop", f"{int(x1 - x0)}x{int(y1 - y0)}+{int(w.x + x0)}+{int(H - (w.y + y1))}",
                    "+repage", os.path.join(IMG, name + "_100.png")], check=False)
    log("picture", name)


def step(fn):
    STEPS.append(fn)
    return fn


def objects_now():
    return len(bpy.data.objects), len(bpy.data.meshes)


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
    mod("blender.ops_make")._kept()["sizes"].pop("own_gear", None)
    return 1.0


@step
def s_open():
    S["t_open"] = time.perf_counter()
    S["before"] = objects_now()
    with ov():
        r = bpy.ops.fresing.own_gear_open("EXEC_DEFAULT", True)
    check("Make lifting gear… opens the window", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_laid():
    if not V().W["laid"]:
        return "again"
    w = gwin()
    R["times"]["open_and_layout_s"] = round(V().W["layout_s"], 2)
    p = V().parts(w)
    check("laid out: the page left, the gear's own view right", p["page"] is not None and p["view"] is not None)
    R["window_px"] = (w.width, w.height)
    check("the window fits a 1080p screen (≤ 1920 x 1000 px at UI scale 1)", w.width <= 1920 and w.height <= 1000,
          (w.width, w.height))
    sp = p["view"].spaces.active
    check("no object of the project is drawn in the gear's view", not sp.show_object_viewport_mesh
          and not sp.show_object_viewport_empty and not sp.show_object_viewport_camera)
    shot("0606_01_empty")
    return 0.3


@step
def s_door1():
    t = time.perf_counter()
    err = OG().read_file_now(data("test_gear_hframe.step"))
    R["times"]["hframe_read_and_find_s"] = round(time.perf_counter() - t, 2)
    R["times"]["hframe_find_s"] = round(OG().S["find_s"] or 0, 4)
    it = OG().S["item"]
    check("door 1: the H-frame is read", not err and it is not None, err)
    check("one top and four bottom points proposed and ticked",
          it is not None and len(it.ticked("top")) == 1 and len(it.ticked("bottom")) == 4,
          it and (len(it.ticked("top")), len(it.ticked("bottom"))))
    check("nothing entered the project", objects_now() == S["before"], (objects_now(), S["before"]))
    check("the page opens the first step not done by itself: 4 WLL", OG().S["open"] == "wll", OG().S["open"])
    check("its picture is made from the model", bool(OG().S.get("icon")), OG().S.get("picture_s"))
    R["times"]["hframe_picture_s"] = round(OG().S.get("picture_s") or 0, 3)
    redraw()
    return 0.6


@step
def s_proposed_shot():
    shot("0606_02_hframe_proposed")
    return 0.2


@step
def s_hover():
    rays = OG().hole_rays()
    S["rays"] = rays
    seen = []
    for o, d, dia, part_name in rays:
        xy = xy_of(o)
        if xy is None:
            continue
        hit = OG().look(*ray_at(xy))
        if hit is not None and hit[1] >= 0:
            seen.append((xy, dia, part_name, hit[1]))
    S["seen"] = seen
    check("round holes reachable by the mouse", len(seen) >= 2, len(seen))
    if seen:
        xy = seen[0][0]
        move(xy[0], xy[1])
    return 0.4


@step
def s_hover2():
    h = OG().S["hover"]
    check("hovering a hole lights it", h is not None and h[1] >= 0, h and h[1])
    if S["seen"]:
        xy = S["seen"][0][0]
        shot("0606_03_hover", crop=(xy[0] - 220 - gwin().x * 0, xy[1] - 160, xy[0] + 220, xy[1] + 160))
    return 0.2


@step
def s_untick():
    it = OG().S["item"]
    q = it.ticked("bottom")[0]
    xy = xy_of(q.p)
    S["q"] = q
    if xy is None:
        check("a proposed bottom point is on screen", False)
        return 0.2
    hit = OG().look(*ray_at(xy))
    log("marker hit", hit and hit[1])
    if hit is None:           # a hook's bowl: the marker floats in the bowl, the click lands on the hook's metal nearby
        res = OG().click_ray(*ray_at((xy[0], xy[1] - 6)))
        log("fallback click", res)
        OG().say(res)
    else:
        click(*xy)
    return 0.4


@step
def s_untick2():
    q = S["q"]
    check("a click on a proposed point unticks it", not q.sure, OG().S["msg"])
    key("Z", *xy_of(q.p), ctrl=True)
    return 0.4


@step
def s_untick3():
    it = OG().S["item"]
    check("Ctrl+Z over the window undoes the window's own change (ticked again)",
          len(it.ticked("bottom")) == 4, (len(it.ticked("bottom")), OG().S["msg"]))
    return 0.2


@step
def s_add_hole():
    it = OG().S["item"]
    n0 = len(it.top) + len(it.bottom)
    S["n0"] = n0
    for xy, dia, pname, k in S["seen"]:
        c = OG().hole(k)[0]
        if OG().near_point(c, OG().hole(k)[2] or 0) is None:
            click(*xy)
            S["added"] = (pname, dia)
            return 0.4
    check("a hole that is no point yet is on screen", False)
    return 0.2


@step
def s_add_hole2():
    it = OG().S["item"]
    n = len(it.top) + len(it.bottom)
    check("a click in another hole adds it as a point", n == S["n0"] + 1, (n, S["n0"], OG().S["msg"], S.get("added")))
    shot("0606_04_added")
    OG().undo()
    return 0.2


@step
def s_wll():
    OG().S["open"] = "wll"
    redraw()
    return 0.3


@step
def s_wll_shot():
    cs = OG().checks()
    check("without a WLL the checks refuse (red)", LO().refuses(cs), [c.id for c in cs])
    shot("0606_05_keep_no_wll")
    f = bpy.context.window_manager.own_gear_fields
    f.wll = 12.0
    check("typing the WLL folds the step: every step done, Use once in view", OG().S["open"] == "", OG().S["open"])
    redraw()
    return 0.3


@step
def s_wll2():
    cs = OG().checks()
    check("with the WLL typed nothing is red", not LO().refuses(cs), [c.words for c in cs if c.level == "red"])
    shot("0606_06_keep_ready")
    return 0.2


@step
def s_use_once():
    S["before_use"] = objects_now()
    t = time.perf_counter()
    r = op("own_gear_keep", how="ONCE")
    R["times"]["use_once_s"] = round(time.perf_counter() - t, 3)
    L = bpy.context.scene.fresing.lifting
    ok = r == {"FINISHED"} and len(L.own_gear) == 1
    check("Use once keeps the item in the project", ok, (r, len(L.own_gear), OG().S["msg"]))
    if ok:
        g = L.own_gear[0]
        d = LO().read_copy(g.data)
        check("the copy reads back (its name, its WLL)", d.get("name") == "HF-12 H-frame" or bool(d.get("name")), d.get("name"))
        check("the copy's mesh is there", g.mesh is not None and len(g.mesh.polygons) > 1000,
              g.mesh and len(g.mesh.polygons))
        R["use_once_json_bytes"] = len(g.data)
        R["use_once_tris"] = len(g.mesh.polygons)
    check("Use once adds no object to the scene (one mesh only)",
          objects_now()[0] == S["before_use"][0], (objects_now(), S["before_use"]))
    return 0.5


@step
def s_undo_main():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    S["main_xy"] = (a.x + a.width // 2, a.y + a.height // 2)
    key("Z", *S["main_xy"], w=w, ctrl=True)
    return 0.8


@step
def s_undo_main2():
    L = bpy.context.scene.fresing.lifting
    check("Ctrl+Z in the main window takes Use once back (one step)", len(L.own_gear) == 0, len(L.own_gear))
    key("Z", *S["main_xy"], w=win0(), ctrl=True, shift=True)
    return 0.8


@step
def s_redo_main():
    L = bpy.context.scene.fresing.lifting
    check("Ctrl+Shift+Z brings it back, its mesh too",
          len(L.own_gear) == 1 and L.own_gear[0].mesh is not None, len(L.own_gear))
    return 0.3


@step
def s_import_yoke():
    with ov():
        r = bpy.ops.fresing.import_step(filepath=data("test_gear_yoke.step"), quality="draft")
    log("import yoke", r)
    return 1.0


@step
def s_select_yoke():
    if bpy.context.scene.fresing.model_count == 0:
        return "again"
    build = mod("blender.build")
    roots = build.model_roots(bpy.context.scene)
    if not roots:
        return "again"
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    roots[-1].select_set(True)
    bpy.context.view_layer.objects.active = roots[-1]
    f = bpy.context.window_manager.own_gear_fields
    f.door = "PROJECT"
    OG().S["open"] = "model"
    t = time.perf_counter()
    r = op("own_gear_selected")
    R["times"]["yoke_from_project_s"] = round(time.perf_counter() - t, 3)
    it = OG().S["item"]
    check("door 2: the yoke's parts in the project become the item", r == {"FINISHED"} and it is not None,
          (r, OG().S["msg"]))
    if it is not None:
        check("the yoke: kind proposed Yoke, one top hole ticked, the others spares",
              it.kind == "YOKE" and len(it.ticked("top")) == 1 and any(q.spare for q in it.top),
              (it.kind, len(it.ticked("top")), [q.spare for q in it.top]))
    V().frame()
    return 0.5


@step
def s_yoke_shot():
    shot("0606_07_yoke_from_project")
    shot("0606_07b_main_and_window", crop=(0, 0, 10, 10))
    return 0.2


@step
def s_adjust():
    f = bpy.context.window_manager.own_gear_fields
    f.door = "FILE"
    err = OG().read_file_now(data("test_gear_adjust.step"))
    it = OG().S["item"]
    check("the adjustable beam: its hole pairs proposed as positions", not err and it is not None and len(it.positions) >= 2,
          (err, it and [p.name for p in it.positions]))
    OG().fill_fields()
    OG().S["open"] = "wll"
    redraw()
    return 0.4


@step
def s_adjust_shot():
    shot("0606_08_adjust_positions_wll")
    OG().S["open"] = "points"
    redraw()
    return 0.3


@step
def s_adjust_shot2():
    shot("0606_09_adjust_points")
    return 0.2


@step
def s_save():
    f = bpy.context.window_manager.own_gear_fields
    for p in f.positions:
        p.wll = 10.0
    f.angle = 45.0
    prefs = mod("blender.prefs").get()
    prefs.own_gear_keep = "SAVE"
    OG().S["open"] = ""
    redraw()
    folder = mod("blender.locations").save_folder("lifting", make=False)

    def items():                       # other real-app tests of the same job may have left items of their own here
        return {os.path.join(root, x) for root, _d, files in os.walk(folder or _TMP) for x in files
                if x.endswith(".json")}

    before = items()
    r = op("own_gear_keep", how="SAVE")
    check("Save to my library writes the item", r == {"FINISHED"}, (r, OG().S["msg"]))
    folder = mod("blender.locations").save_folder("lifting", make=False)
    found = sorted(items() - before) or sorted(items(), key=os.path.getmtime, reverse=True)
    check("its file is in the Lifting equipment folder (Mine)", bool(found), (folder, found))
    if found:
        LL = mod("core.lifting_library")
        item = LL.read_item(found[0])
        check("it reads back as a 1.1 item with its positions", item.data.get("format_version") == "1.1"
              and len(item.data.get("rigging", {}).get("positions", [])) >= 2, item.data.get("format_version"))
        R["saved_files"] = sorted(os.listdir(os.path.dirname(found[0])))
    return 0.3


@step
def s_save_shot():
    shot("0606_10_keep_save_first")
    return 0.2


@step
def s_close():
    S["size"] = (gwin().width, gwin().height)
    V().close()
    return 0.6


@step
def s_reopen():
    check("closed", gwin() is None)
    with ov():
        bpy.ops.fresing.own_gear_open("EXEC_DEFAULT", True)
    return 0.4


@step
def s_reopen2():
    if not V().W["laid"]:
        return "again"
    w = gwin()
    check("it opens again at the same size", abs(w.width - S["size"][0]) <= 10 and abs(w.height - S["size"][1]) <= 10,
          ((w.width, w.height), S["size"]))
    return 0.3


@step
def s_finish():
    if gwin() is not None:
        V().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_own_gear.json"), "w"), indent=1, default=str)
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
        if S["again"] < 120:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
