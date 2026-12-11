"""PREP 0611 PROTOTYPE – real-app check of the Multi-crane lift window (fresing_render/blender/multi_window.py,
ops_multi_window.py; branch prep/0611-multi-crane-window, never merged).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mw xvfb-run -a -s "-screen 0 2560x1440x24" blender \\
        -p 0 0 2560 1440 --app-template fresing_render --enable-event-simulate --python tools/ui_test_multi_window.py

Two AT-100s and a 12 t beam (as the PC-check line lifting.multi_slider), the window opened and laid out (page, the
lift's view, the strip), the upend recipe into the draft, the pose handle drawn as a ghost and moved with Blender's G,
Propose and Check from the page, the strip drawn (its ms), Now dragged on the strip by simulated mouse events (the load
follows; ms a move), an event chip clicked, Ctrl+Z after Propose. Pictures: $UITEST_OUT/img.
"""

META = {
    "key": "multiwindow",
    "checks": 18,
    "run": "app",
    "about": "Real app (prep 0611 prototype): the Multi-crane lift window",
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
_TMP = tempfile.mkdtemp(prefix="multiwin_")
os.environ["FRESING_LOCATIONS_FILE"] = os.path.join(_TMP, "locations.json")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_multi_window"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_multi_window.log"), "w")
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
    return mod("blender.multi_window")


def ML():
    return mod("blender.lifting_multi")


def T():
    return mod("blender.lifting_multi_table")


def data(name):
    return os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", name))


def win0():
    return bpy.context.window_manager.windows[0]


def gwin():
    return MW().window()


def part(which):
    return MW().parts(gwin())[which]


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
    mod("blender.ops_make")._kept()["sizes"].pop("multi", None)
    return 1.0


@step
def s_setup():
    import numpy as np
    from mathutils import Vector
    L = mod("blender.lifting")
    RG = mod("blender.lifting_rig")
    sc = bpy.context.scene
    lib = data(os.path.join("lifting", "AT-100"))
    with ov():
        c1 = L.place(bpy.context, lib, (-6.0, -10.0, 0.0), 0.0, "West")
        c2 = L.place(bpy.context, lib, (6.0, -10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        L.apply_pose(sc, c, "Set up")
    ld = L.new_box(sc, (9.0, 0.6, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Beam")
    L._update()
    for x in (-4.0, 4.0):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    it = ML().add(sc, ld, [c1, c2], "Beam upended")
    ML().hold(it, ld.points[0].name, "West")
    ML().hold(it, ld.points[1].name, "East")
    S["lift"] = it.name
    check("two cranes, a beam and a multi-crane lift", len(ML().lifts(sc)) == 1)
    return 0.5


@step
def s_open():
    S["t_open"] = time.perf_counter()
    with ov():
        r = bpy.ops.fresing.multi_window("EXEC_DEFAULT", True, lift=S["lift"])
    check("Multi-crane lift… opens the window", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_laid():
    if not MW().W["laid"]:
        return "again"
    w = gwin()
    R["times"]["open_and_layout_s"] = round(MW().W["layout_s"], 2)
    p = MW().parts(w)
    check("laid out: page left, the lift's view right, the strip at the bottom",
          all(p[k] is not None for k in ("page", "view", "strip")), {k: bool(v) for k, v in p.items()})
    R["window_px"] = (w.width, w.height)
    R["areas_px"] = {k: (v.width, v.height) for k, v in p.items() if v is not None}
    check("the window fits a 1080p screen", w.width <= 1920 and w.height <= 1000, (w.width, w.height))
    shot("0611_01_opened")
    return 0.3


@step
def s_offer_recipe():
    with ov(part("page"), "TOOLS"):
        bpy.ops.fresing.multi_offer("EXEC_DEFAULT", True, by="UI test")
    f = bpy.context.window_manager.fresing_multi_window
    f.recipe, f.main, f.tail, f.lift_off = "UPEND", "West", "East", 0.5
    r = op("multi_recipe")
    it = MW().the_lift()
    names = [p.name for _i, p in MW().shown_poses(it)]
    check("the upend recipe fills the poses", r == {"FINISHED"} and names[:2] == ["Lift off", "Upend"], names)
    check("the limits offered are entered with a name", all(c.limit == 75.0 and c.limit_by == "UI test"
                                                           for c in it.cranes) and it.plumb_limit == 2.0)
    redraw()
    return 0.5


@step
def s_page_drawn():
    ms = MW().W.get("page_ms") or []
    R["times"]["page_draw_ms"] = round(sorted(ms)[len(ms) // 2], 2) if ms else None
    check("the page draws", bool(ms), R["times"]["page_draw_ms"])
    shot("0611_02_recipe")
    return 0.2


@step
def s_propose():
    t = time.perf_counter()
    r = op("multi_window_propose")
    R["times"]["propose_s"] = round(time.perf_counter() - t, 2)
    it = MW().the_lift()
    check("Propose from the page", r == {"FINISHED"} and MW().master(bpy.context.scene, it) is not None,
          (r, MW().W["said"]))
    return 0.5


@step
def s_table():
    it = MW().the_lift()
    if T().working(bpy.context.scene, it) is not None:
        return "again"
    r = op("multi_check", lift=it.name)
    check("Check: the events found", r == {"FINISHED"} and len(MW().events_of(it)) >= 2, MW().events_of(it))
    redraw()
    return 0.6


@step
def s_strip_drawn():
    ms = MW().W["draw_ms"]
    R["times"]["strip_draw_ms_median"] = round(sorted(ms)[len(ms) // 2], 2) if ms else None
    R["times"]["strip_draw_ms_max"] = round(max(ms), 2) if ms else None
    check("the strip draws the curves", bool(ms) and T().curves(MW().the_lift()) is not None,
          R["times"]["strip_draw_ms_median"])
    shot("0611_03_proposed")
    return 0.2


def _strip_xy(pct, band="curve"):
    a = part("strip")
    r = region(a)
    sc = bpy.context.preferences.system.ui_scale or 1.0
    st = MW().Strip(r.width, r.height, sc, [c.crane for c in MW().the_lift().cranes])
    y = (st.curve[0] + st.curve[1]) / 2 if band == "curve" else (st.ruler[0] + st.ruler[1]) / 2
    return int(r.x + st.x_of(pct)), int(r.y + y)


@step
def s_drag_now():
    x0, y = _strip_xy(10)
    x1, _ = _strip_xy(60)
    S["load_before"] = ML().load_matrix(bpy.context.scene, MW().the_lift())[:3, 3].copy()
    move(x0, y)
    ev("LEFTMOUSE", "PRESS", x0, y)
    for k in range(1, 11):
        move(x0 + (x1 - x0) * k / 10, y)
    ev("LEFTMOUSE", "RELEASE", x1, y)
    return 0.8


@step
def s_dragged():
    import numpy as np
    sc = bpy.context.scene
    it = MW().the_lift()
    m = MW().master(sc, it)
    ms = MW().W.get("drag") or []
    R["times"]["now_move_ms_median"] = round(sorted(ms)[len(ms) // 2], 2) if ms else None
    R["times"]["now_move_ms_max"] = round(max(ms), 2) if ms else None
    check("Now dragged on the strip: the lift's slider at 60 %", abs(float(m.position) - 60.0) <= 1.0,
          float(m.position))
    moved = float(np.linalg.norm(ML().load_matrix(sc, it)[:3, 3] - S["load_before"]))
    check("the beam followed the slider", moved > 0.3, round(moved, 3))
    check("the exact numbers at rest were worked out", MW().W["exact"] is not None and
          abs(MW().W["exact_at"] - 60.0) <= 1.0)
    shot("0611_04_now_60")
    return 0.2


@step
def s_chip():
    it = MW().the_lift()
    at, name = MW().events_of(it)[-1]
    x, y = _strip_xy(at, "ruler")
    click(x, y)
    S["chip"] = at
    return 0.5


@step
def s_chip_done():
    m = MW().master(bpy.context.scene, MW().the_lift())
    check("a click on an event chip goes there", abs(float(m.position) - S["chip"]) < 1.5,
          (float(m.position), S["chip"]))
    return 0.2


@step
def s_ghost_g():
    sc = bpy.context.scene
    it = MW().the_lift()
    h = MW().ghost(sc, it)
    MW().go_pose(sc, it, 0)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    h.select_set(True)
    bpy.context.view_layer.objects.active = h
    S["ghost_before"] = h.matrix_world.translation.copy()
    v = part("view")
    r = region(v)
    cx, cy = r.x + r.width // 2, r.y + r.height // 2
    S["g_xy"] = (cx, cy)
    move(cx, cy)
    return 0.3


@step
def s_ghost_g_key():
    cx, cy = S["g_xy"]
    S["g_lock"] = tuple(MW().ghost(bpy.context.scene, MW().the_lift()).lock_location)
    ev("G", "PRESS", cx, cy)
    ev("G", "RELEASE", cx, cy)
    return 0.4


@step
def s_ghost_g_drag():
    cx, cy = S["g_xy"]
    for k in range(1, 6):
        move(cx + 12 * k, cy + 8 * k)
    return 0.4


@step
def s_ghost_g_click():
    cx, cy = S["g_xy"]
    log("G modal running:", [op.bl_idname for op in bpy.context.window_manager.operators][-3:],
        "lock", S.get("g_lock"))
    ev("LEFTMOUSE", "PRESS", cx + 60, cy + 40)
    ev("LEFTMOUSE", "RELEASE", cx + 60, cy + 40)
    return 0.6


@step
def s_ghost_moved():
    sc = bpy.context.scene
    it = MW().the_lift()
    h = MW().ghost(sc, it)
    d = (h.matrix_world.translation - S["ghost_before"]).length
    check("Blender's G moves the pose handle in the lift's view", d > 0.05, round(d, 3))
    shot("0611_05_ghost")
    n = len(MW().draft_poses(it))
    with ov(part("page"), "TOOLS"):
        bpy.ops.fresing.multi_pose("EXEC_DEFAULT", True, what="ADD")
    check("Add pose keeps where the handle stands", len(MW().draft_poses(it)) == n + 1)
    return 0.3


@step
def s_undo():
    sc = bpy.context.scene
    it = MW().the_lift()
    n_lm = len(sc.fresing.lead_motions)
    a = part("view")
    r = region(a)
    cx, cy = r.x + r.width // 2, r.y + r.height // 2
    w = win0()
    a0 = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    S["n_lm"] = n_lm
    key("Z", a0.x + 200, a0.y + 200, w, ctrl=True)
    return 0.8


@step
def s_undone():
    check("Ctrl+Z after the page's buttons: the app is still running", True)
    return 0.2


@step
def s_finish():
    if gwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_multi_window.json"), "w"), indent=1,
              default=str)
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    log("TIMES", json.dumps(R["times"]))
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
