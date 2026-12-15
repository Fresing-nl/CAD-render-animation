"""Real-app test, task 0622d: doors that open in the Surroundings maker's Workshop tab, as a user goes through it.

On a 1920 x 1080 screen: the test mill is imported, Fresing > Surroundings maker… opens, Simple makes a 30 x 18 m
workshop with two roller doors and a personnel door. Then in More, 4 Doors and windows:

* a row picks the first roller door; its **Open** set to 0.6 (as the slider does: the value, then Blender's undo push) –
  the bottom bar goes up and the curtain winds onto its roll (every point where the core model puts it), nothing of the
  workshop is built again; **Ctrl+Z** shuts it again;
* the second roller door's **Kind** changed to a sectional door: made again as a sectional door with its own joint, its
  panels on their tracks;
* **Open the doors** (its button's call, as the page's button makes it): one lead motion with a row per door;
* an animation with that lead motion as its step, **Build & play**'s build, its last frame: every door stands open as
  the lead motion says, the sectional's top panel level on its track.

Pictures (the maker window, cropped) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/doors xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_doors.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_doors",
    "checks": 9,
    "run": "app",
    "about": ("Real app: doors that open in the Workshop tab (task 0622d) – Simple's workshop, a roller door's Open "
              "(curtain onto its roll, nothing rebuilt) and Ctrl+Z, a roller made a sectional (a new door and joint), "
              "Open the doors, an animation built and its last frame (ui_test_maker_doors.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_doors"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_doors.log"), "w")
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




def MD():
    return mod("blender.maker_doors")


def joints():
    return mod("blender.joints")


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
    S["tmp"] = tempfile.mkdtemp(prefix="maker doors é ")
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_mill.step"))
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
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    log("maker", r)
    return 0.3


@step
def s_laid():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    S["dxf"] = MP().write_test_hall(S["tmp"], "DXF")
    mk = bpy.context.scene.fresing.maker
    mk.tab = "WORKSHOP"
    mk.mode = "SIMPLE"
    with ov():
        bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=S["dxf"])
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    f = bpy.context.window_manager.fresing_maker_simple
    f.start, f.width, f.depth, f.doors = "RECT", 30.0, 18.0, 2
    with ov():
        r = bpy.ops.fresing.ws_make("EXEC_DEFAULT", True)
    sc = bpy.context.scene
    w = ws()
    rollers = [o.id for o in w.openings if o.kind == "roller"] if w is not None else []
    S["rollers"] = rollers
    n = len(MD().doors(sc))
    check("Simple, Make the workshop: two roller doors and a personnel door, each a door that opens with its joint",
          r == {"FINISHED"} and len(rollers) == 2 and n == 3 and all(MD().joint(sc, o) is not None for o in rollers),
          f"{r} {[o.kind for o in w.openings] if w else []} {n} doors")
    mk.mode = "MORE"
    return 1.0


@step
def s_pick():
    sc = bpy.context.scene
    oid = S["rollers"][0]
    with ov():
        bpy.ops.fresing.ws_show("EXEC_DEFAULT", True, what=f"opening {oid}")
    mk = sc.fresing.maker
    S["picked"] = mk.pick == f"opening {oid}"
    S["parts_before"] = {n: ob.as_pointer() for n, ob in WS().objects(sc).items()}
    S["text_before"] = mk.workshop
    S["bar0"] = MD().objects(sc, oid)["bar"].matrix_world.translation.z
    mk.opening_open = 0.6                                 # what the slider does …
    bpy.ops.ed.undo_push(message="Open")                  # … and the undo step Blender pushes after a button edit
    return 0.8


@step
def s_opened():
    sc = bpy.context.scene
    oid = S["rollers"][0]
    mk = sc.fresing.maker
    check("a row of step 4 picks the roller door, and its step opens", S["picked"]
          and mod("blender.ui_maker_workshop").open_steps(sc).get("openings"), mk.pick)
    j = MD().joint(sc, oid)
    lo, hi = joints().limits(j)
    v = joints().get_value(j)
    bar = MD().objects(sc, oid)["bar"].matrix_world.translation.z
    got = MD().check_places(sc)
    check("Open 0.6: the bottom bar goes up, the curtain winds onto its roll (within 1 mm of the core model)",
          abs(v - 0.6 * hi) < 1e-4 and bar - S["bar0"] > 1.0 and got["per"][oid] < 1e-3,
          f"joint {v:.3f} of {hi:.3f} m, bar up {bar - S['bar0']:.2f} m, worst {got['per'][oid] * 1000:.3f} mm")
    same = {n: ob.as_pointer() for n, ob in WS().objects(sc).items()} == S["parts_before"]
    check("the slider moves only the door: the workshop's text and parts stay", same and mk.workshop == S["text_before"],
          f"same parts {same}, same text {mk.workshop == S['text_before']}")
    S["pic_open"] = crop_window(shot("0622d_roller_open"))
    key("Z", ctrl=True)
    return 1.2


@step
def s_undone():
    sc = bpy.context.scene
    oid = S["rollers"][0]
    j = MD().joint(sc, oid)
    v = joints().get_value(j) if j is not None else -1
    check("Ctrl+Z: the roller door shut again", j is not None and abs(v) < 1e-4, f"joint {v}")
    # the second roller made a sectional door by its Kind field
    oid2 = S["rollers"][1]
    with ov():
        bpy.ops.fresing.ws_show("EXEC_DEFAULT", True, what=f"opening {oid2}")
    S["name2"] = MD().joint(sc, oid2).name
    sc.fresing.maker.opening_type = "SECTIONAL"
    bpy.ops.ed.undo_push(message="Kind")
    return 1.0


@step
def s_sectional():
    sc = bpy.context.scene
    oid2 = S["rollers"][1]
    o = ws().opening(oid2)
    have = MD().objects(sc, oid2)
    j = MD().joint(sc, oid2)
    moves = mod("blender.joints").members(j) if j is not None else None
    check("Kind Sectional door: made again on its tracks with a joint of its own under the roller's name (task 0699)",
          o.kind == "sectional" and "panels" in have and "curtain" not in have and j is not None
          and j.name == S["name2"] and not moves,      # the sectional's joint moves nothing (the roller's moved its bar)
          f"{o.kind} {sorted(have)} {j.name if j else None} was {S['name2']}, moves {moves}")
    # Open the doors: called as its button on the page calls it
    with ov():
        r = bpy.ops.fresing.maker_open_doors("INVOKE_DEFAULT", True)
    lm = sc.fresing.lead_motions.get("Open the doors")
    check("Open the doors: one lead motion with a row per door", r == {"FINISHED"} and lm is not None
          and len(lm.rows) == len(MD().doors(sc)) == 3, f"{r} {len(lm.rows) if lm else None} rows")
    return 0.8


@step
def s_build():
    sc = bpy.context.scene
    lm = sc.fresing.lead_motions.get("Open the doors")
    with ov():
        bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.fps = "25"
    lms = mod("blender.lead_motions")
    b = lms.add_step(sc, a, lm, 0.0, 100.0, start=0.0, seconds=lm.seconds)
    an = mod("blender.animation")
    S["f0"], S["f1"] = an.frame_of(a, b.start), an.frame_of(a, b.start + b.duration)
    with ov():
        r = bpy.ops.fresing.anim_build("EXEC_DEFAULT", True)
    S["built"] = r
    sc.frame_set(S["f1"])
    return 1.0


@step
def s_played():
    sc = bpy.context.scene
    got = MD().check_places(sc)
    oid2 = S["rollers"][1]
    j = MD().joint(sc, oid2)
    lo, hi = joints().limits(j)
    v = joints().get_value(j)
    lo_z, hi_z = got["top_panel"] or (0.0, 1.0)
    check("Build, the last frame: every door open where the lead motion puts it, the sectional's top panel level",
          S["built"] == {"FINISHED"} and got["worst"] < 1e-3 and abs(v - hi) < 1e-3 and hi_z - lo_z < 0.06,
          f"{S['built']} worst {got['worst'] * 1000:.3f} mm, sectional {v:.2f} of {hi:.2f} m, top panel "
          f"{lo_z:.2f}–{hi_z:.2f} m")
    S["pic_played"] = crop_window(shot("0622d_doors_open"))
    R["pictures"] = {k: v for k, v in S.items() if k.startswith("pic_")}
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_doors.json"), "w"), indent=1,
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
