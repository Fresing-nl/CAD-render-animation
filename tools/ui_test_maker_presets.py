"""Real-app test, task 0625b: ready-made halls and saved workshops on the Surroundings maker's Workshop tab.

On a 1920 x 1080 screen: the test mill is imported, Fresing > Surroundings maker… opens. Then:

* **Simple**, Start from A preset: the assembly hall picked, its size follows the mill; a typed width stays; **Make the
  workshop** (the hall with its crane round the mill, the mill unmoved); one Ctrl+Z takes it away, redo brings it back;
* **More**, 10 Building: **Save as my workshop…** opens its window, a name, Save – the file is in a Mine folder;
* **Save as environment…** (task 0625d): its window, Save – the .blend with its picture in a Mine folder;
* a **new project**: the list shows it with its badge and picture, **Use a saved workshop** brings it, **Add to it** puts
  a second one beside it; one Ctrl+Z takes only the second away.

The maker window's pictures go to $UITEST_OUT/img (UI scale 1 and 1.25).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mpr xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_presets.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_presets",
    "checks": 12,
    "run": "app",
    "about": ("Real app: ready-made halls and saved workshops (task 0625b) – Simple's A preset sized by the mill, Make, "
              "Ctrl+Z / redo in one step, Save as my workshop… in its window, a new project's list with the badge, Use, "
              "Add to it beside, Ctrl+Z, Save as environment… in its window (0625d) (ui_test_maker_presets.py)"),
}

import importlib
import json
import math
import os
import subprocess
import tempfile
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_presets"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_presets.log"), "w")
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


def WS():
    return mod("blender.maker_workshop")


def W():
    return mod("core.workshop")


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


def screen_xy(p):
    """A floor point (x, y) in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


def px_m():
    """Metres per pixel in the view now."""
    a = screen_xy((0.0, 0.0))
    b = screen_xy((10.0, 0.0))
    return 10.0 / max(1e-9, math.dist(a, b))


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


def ws():
    return WS().get(bpy.context.scene)


def hall_box():
    """The DXF hall's outer face on the floor now: (x0, y0, x1, y1)."""
    pts = [(s[1], s[2]) for s in MP().floor_lines(bpy.context.scene) if s[0] == "A-WALL"] + \
          [(s[3], s[4]) for s in MP().floor_lines(bpy.context.scene) if s[0] == "A-WALL"]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def rooms():
    w = ws()
    return W().layout(w) if w is not None else []


def size_of(info):
    xs = [p[0] for p in info.outline]
    ys = [p[1] for p in info.outline]
    return max(xs) - min(xs), max(ys) - min(ys)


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


def snapshot(sc):
    """The building as it stands: the stored text and every part's vertex count + first / last vertex."""
    obs = WS().objects(sc)
    out = {}
    for name, ob in obs.items():
        me = ob.data
        v = me.vertices
        out[name] = (len(v), tuple(round(c, 4) for c in v[0].co) if len(v) else (),
                     tuple(round(c, 4) for c in v[len(v) - 1].co) if len(v) else ())
    return sc.fresing.maker.workshop, out


def roof_top(sc):
    zs = [ob.bound_box[k][2] for name, ob in WS().objects(sc).items() if name.startswith("roof")
          for k in range(8)]
    return max(zs) if zs else 0.0


def root():
    return WS().machine_roots(bpy.context.scene)[0]


# --------------------------------------------------------------------------------------------------------------------

def form():
    return bpy.context.window_manager.fresing_maker_simple


def OMP():
    return mod("blender.ops_maker_presets")


def drawn(e):
    """The row's picture is there and not blank."""
    if not OMP().picture(e):
        return False
    coll = mod("blender.ops_from_project")._PREVIEWS["coll"]
    pv = coll.get("frsurr:builtin:" + e.builtin) if e.builtin else next(
        v for k, v in coll.items() if k.startswith("frsurr:") and ":builtin" not in k)
    return max(pv.icon_pixels_float) > 0.5


def width(w):
    x0, _y0, x1, _y1 = mod("core.workshop_presets").bounds(w)
    return x1 - x0


def only_open(key):
    ui, uw = mod("blender.ui"), mod("blender.ui_maker_workshop")
    for _n, k, _t in uw.STEPS:
        ui.fold_set(uw.FOLD + k, k == key)


@step
def s_start():
    import copy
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
    S["tmp"] = tempfile.mkdtemp(prefix="maker presets é ")
    loc = mod("blender.locations")
    S["mine"] = copy.deepcopy(loc.state()["mine"])
    loc.state()["mine"]["surroundings"] = [{"path": S["tmp"], "on": True, "ready": False}]
    loc.made(S["tmp"])
    S["env"] = tempfile.mkdtemp(prefix="maker env é ")
    loc.state()["mine"]["environments"] = [{"path": S["env"], "on": True, "ready": False}]
    loc.made(S["env"])
    OMP().forget()
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_mill.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    return "again" if bpy.context.scene.fresing.model_count == 0 else 0.8


@step
def s_open():
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    return 0.3


@step
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    mk = bpy.context.scene.fresing.maker
    mk.tab, mk.mode = "WORKSHOP", "SIMPLE"
    f = form()
    f.start = "PRESET"
    S["was"] = root().matrix_world.copy()
    with ov():
        bpy.ops.fresing.ws_preset_pick("EXEC_DEFAULT", key="builtin:ASSEMBLY")
    want = mod("core.workshop_presets").builtin_size("ASSEMBLY", mod("blender.maker_presets").model_size(
        bpy.context.scene))
    got = (f.hall_width, f.hall_depth, f.hall_eaves)
    check("the assembly hall's size follows the mill, its crane is ticked", f.hall_crane
          and all(abs(a - b) < 0.001 for a, b in zip(got, want)), f"{got} {want}")
    f.hall_width = 42.0
    check("a typed width stays, the others keep theirs", not f.hall_auto and abs(f.hall_width - 42.0) < 0.001
          and abs(f.hall_depth - want[1]) < 0.001, str((f.hall_width, f.hall_depth)))
    with ov():
        r = bpy.ops.fresing.ws_make("EXEC_DEFAULT", True)
    w = ws()
    check("Make the workshop: the hall 42 m wide with a crane, the mill where it was", r == {"FINISHED"}
          and len(w.rooms) == 1 and abs(width(w) - 42.0) < 0.01 and len(w.cranes) == 1
          and (root().matrix_world.translation - S["was"].translation).length < 1e-6, f"{r} {len(w.cranes)} cranes")
    return 1.0


@step
def s_simple_shot():
    crop_window(shot("0625b_simple"))
    key("Z", ctrl=True)
    return 1.2


@step
def s_undone():
    check("one Ctrl+Z takes the hall away, crane and all", ws() is None and not WS().objects(bpy.context.scene))
    key("Z", ctrl=True, shift=True)
    return 1.2


@step
def s_redone():
    check("Ctrl+Shift+Z brings it back", ws() is not None and len(ws().cranes) == 1)
    bpy.context.scene.fresing.maker.mode = "MORE"
    bpy.context.scene.fresing.maker.pick = ""
    only_open("building")
    with ov():
        bpy.ops.fresing.ws_preset_save("INVOKE_DEFAULT")
    return 1.0


@step
def s_save():
    fw = mod("blender.form_window")
    d = fw.data("fresing.ws_preset_save")
    if d is None or not fw.is_open("fresing.ws_preset_save"):
        return "again"
    S["first"] = d.name
    d.name = "Hall 3"
    return 0.8


@step
def s_save_ok():
    fw = mod("blender.form_window")
    shot("0625b_save")
    with ov():
        r = fw.press_ok("fresing.ws_preset_save", bpy.context)
    check("Save as my workshop…: the window, a free name, the file in the Mine folder", r == {"FINISHED"}
          and S["first"] and os.path.isfile(os.path.join(S["tmp"], "Hall 3.frsurr")),
          f"{r} {S['first']!r} {os.listdir(S['tmp'])}")
    return 1.0


@step
def s_more_shot():
    crop_window(shot("0625b_more"))
    bpy.context.preferences.view.ui_scale = 1.25
    MW().W["laid"] = False
    return 1.5


@step
def s_env():
    crop_window(shot("0625d_more_125"))
    bpy.context.preferences.view.ui_scale = 1.0
    with ov():
        bpy.ops.fresing.ws_environment_save("INVOKE_DEFAULT")
    return 1.0


@step
def s_env_ok():
    fw = mod("blender.form_window")
    d = fw.data("fresing.ws_environment_save")
    if d is None or not fw.is_open("fresing.ws_environment_save"):
        return "again"
    shot("0625d_environment")
    with ov():
        r = fw.press_ok("fresing.ws_environment_save", bpy.context)
    name = d.name if r != {"FINISHED"} else "Assembly hall"
    path = os.path.join(S["env"], name, name + ".blend")
    check("Save as environment…: the window, Save, the hall's .blend and picture in the Mine folder", r == {"FINISHED"}
          and os.path.isfile(path) and os.path.isfile(os.path.join(S["env"], name, "preview.png")),
          f"{r} {os.listdir(S['env'])}")
    MW().close()
    return 1.0


@step
def s_new():
    bpy.ops.wm.read_homefile(app_template="fresing_render")
    return 2.0


@step
def s_new_open():
    if not mod("blender.editors").settled():
        return "again"
    mod("blender.workspaces").use_all(bpy.context.scene)
    with ov():
        bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    return 0.5


@step
def s_new_use():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    mk = bpy.context.scene.fresing.maker
    mk.tab, mk.mode = "WORKSHOP", "SIMPLE"
    form().start = "PRESET"
    rows = [e for e in OMP().rows() if e.path]
    S["key"] = rows[0].key if rows else ""
    check("a new project lists it with its badge and its picture", len(rows) == 1 and rows[0].name == "Hall 3"
          and rows[0].badge and OMP().picture(rows[0]) > 0 and all(drawn(e) for e in OMP().rows()),
          str([OMP().words(e) for e in rows]))
    with ov():
        bpy.ops.fresing.ws_preset_pick("EXEC_DEFAULT", key=S["key"])
    bpy.context.preferences.view.ui_scale = 1.25
    MW().W["laid"] = False
    return 1.5


@step
def s_saved_shot():
    crop_window(shot("0625b_saved_125"))
    bpy.context.preferences.view.ui_scale = 1.0
    with ov():
        bpy.ops.wm.call_menu(name="FRESING_MT_ws_start")
    return 0.8


@step
def s_menu_shot():
    shot("0625b_menu")
    key("ESC")
    return 0.8


@step
def s_use():
    bpy.context.scene.fresing.maker.mode = "MORE"
    only_open("building")
    form().how = "REPLACE"
    with ov():
        r = bpy.ops.fresing.ws_preset_use("EXEC_DEFAULT", True, key=S["key"])
    w = ws()
    check("Use a saved workshop: the same hall in the new project", r == {"FINISHED"} and w is not None
          and abs(width(w) - 42.0) < 0.01 and len(w.cranes) == 1 and w.name == "Hall 3", str(r))
    return 1.0


@step
def s_add():
    form().how = "ADD"
    with ov():
        r = bpy.ops.fresing.ws_preset_use("EXEC_DEFAULT", True, key=S["key"])
    w = ws()
    stops = [p.text for p in WS().checked(bpy.context.scene) if p.stops]
    check("Add to it: a second hall beside the first, no problem", r == {"FINISHED"} and len(w.rooms) == 2
          and len(w.cranes) == 2 and width(w) > 83.9 and not stops, f"{r} {width(w):.2f} m {stops[:2]}")
    return 1.0


@step
def s_add_shot():
    crop_window(shot("0625b_add"))
    key("Z", ctrl=True)
    return 1.5


@step
def s_finish():
    w = ws()
    check("one Ctrl+Z takes only the second away", w is not None and len(w.rooms) == 1 and len(w.cranes) == 1,
          str(len(w.rooms) if w else None))
    if mwin() is not None:
        MW().close()
    loc = mod("blender.locations")
    loc.state()["mine"].clear()
    loc.state()["mine"].update(S["mine"])
    loc.save_state()
    bpy.context.preferences.view.ui_scale = 1.0
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "ui_test_maker_presets.json"), "w"), indent=1, default=str)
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
