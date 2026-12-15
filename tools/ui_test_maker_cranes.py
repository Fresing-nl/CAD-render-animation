"""Real-app test, task 0623d: cranes on a runway in the Surroundings maker's Workshop tab, as a user does it.

On a 1920 x 1080 screen: the test mill is imported, Fresing > Surroundings maker… opens, the made-up DXF hall (40.3 x
22.3 m) is loaded and its walls and door come from the plan's layers (More). Then, step 6 Cranes:

* **Add crane** (as its button): a 10 t double-girder crane on a runway along the room, picked, its step open;
* the picked crane's **Capacity** field set to 16 t – the model is remade in place;
* a **colour by search**: the bridge's search button, "5015" typed, Return – the bridge turns sky blue;
* **Ctrl+Z twice**: the colour, then the capacity back, the crane still standing with its joints;
* a **live drag** of the hall's two east corners 3 m out (Pick): while the mouse moves the crane stands still, at
  each release it follows – one corner out and the room is no rectangle (the crane is hidden, the line says why), both
  out and it stands again with a runway 3 m longer, its joints kept; **Ctrl+Z** puts the corner back.

Pictures (the whole screen, and the maker window cut out) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/cranes xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_cranes.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_cranes",
    "checks": 11,
    "run": "app",
    "about": ("Real app: cranes in the Surroundings maker's Workshop tab (task 0623d) – Add crane in the made-up hall, "
              "its Capacity field, a bridge colour by search (\"5015\"), Ctrl+Z twice, the hall's corners dragged live "
              "(the crane follows at each release, joints kept) and Ctrl+Z (ui_test_maker_cranes.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_cranes"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_cranes.log"), "w")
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



def MC():
    return mod("blender.maker_cranes")


def WC():
    return mod("blender.workshop_crane")


def crane_root():
    rs = MC().roots(bpy.context.scene)
    return rs.get("k1")


def crane():
    r = crane_root()
    return WC().crane_of(r) if r is not None else None


def crane_shown(r) -> bool:
    return bool(r is not None and r.users_collection and not r.users_collection[0].hide_viewport)


def joint_names(r):
    return tuple(getattr(WC().joint(bpy.context.scene, r, k), "name", "") for k in ("bridge", "trolley", "hoist"))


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
    S["tmp"] = tempfile.mkdtemp(prefix="maker_cranes_")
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
    with ov():
        bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=S["dxf"])
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    mk = bpy.context.scene.fresing.maker
    mk.mode = "MORE"
    with ov():
        r1 = bpy.ops.fresing.ws_from_layer("EXEC_DEFAULT", True, layer="A-WALL", how="REPLACE")
        r2 = bpy.ops.fresing.ws_doors_from_layer("EXEC_DEFAULT", True, layer="A-DOOR")
    w = ws()
    check("More, Walls + Doors from layer: the hall with its roller door", r1 == r2 == {"FINISHED"} and w is not None
          and len(w.walls) == 4 and len(rooms()) == 1 and len(w.openings) == 1, f"{r1} {r2}")
    bpy.ops.ed.undo_push(message="Ready")
    return 1.0


# ---- step 6 Cranes: Add crane, Capacity, a colour by search

@step
def s_add():
    sc = bpy.context.scene
    with ov():
        r = bpy.ops.fresing.ws_crane_add("EXEC_DEFAULT", True)
    c = crane()
    p = next((q for q in MC().placed(sc) if q.id == "k1"), None)
    check("Add crane: a 10 t double-girder crane on a runway along the hall, picked",
          r == {"FINISHED"} and c is not None and p is not None and p.made and c.capacity_t == 10.0 and c.girders == 2
          and sc.fresing.maker.pick == "crane k1" and abs(c.length - p.crane.length) < 1e-3,
          f"{r} {c.capacity_t if c else None} t, {c.girders if c else None} girders, span {c.span if c else 0:.2f} m, "
          f"runway {c.length if c else 0:.2f} m, pick {sc.fresing.maker.pick!r}")
    S["root_name"] = crane_root().name if crane_root() else ""
    S["joints"] = joint_names(crane_root()) if crane_root() else ()
    S["length0"] = c.length if c else 0.0
    return 1.0


@step
def s_add_shot():
    sc = bpy.context.scene
    check("its step 6 Cranes opens on the page", bool(mod("blender.ui_maker_workshop").open_steps(sc).get("cranes")),
          str(mod("blender.ui_maker_workshop").open_steps(sc)))
    S["pic_page"] = crop_window(shot("0623d_page"))
    mk = sc.fresing.maker
    mk.crane_capacity = 16.0                               # what the Capacity field does …
    bpy.ops.ed.undo_push(message="Capacity")               # … and the undo step Blender pushes after a button edit
    return 1.0


@step
def s_capacity():
    c = crane()
    r = crane_root()
    check("the Capacity field: 16 t, the crane remade in place (same model, same joints)",
          c is not None and c.capacity_t == 16.0 and r is not None and r.name == S["root_name"]
          and joint_names(r) == S["joints"], f"{c.capacity_t if c else None} t, {r.name if r else None}")
    with ov():                                             # the bridge's search button
        res = bpy.ops.fresing.ws_crane_ral("INVOKE_DEFAULT", section="colour")
    log("ws_crane_ral", res)
    S["typed"] = 0
    return 0.6


TYPED = (("FIVE", "5"), ("ZERO", "0"), ("ONE", "1"), ("FIVE", "5"))


@step
def s_type():
    i = S["typed"]
    if i < len(TYPED):
        t, u = TYPED[i]
        x, y = view_middle()
        w = mwin()
        w.event_simulate(type=t, value="PRESS", unicode=u, x=int(x), y=int(y))
        w.event_simulate(type=t, value="RELEASE", x=int(x), y=int(y))
        S["typed"] = i + 1
        return "again"
    return 0.6


@step
def s_enter():
    x, y = view_middle()
    w = mwin()
    w.event_simulate(type="RET", value="PRESS", x=int(x), y=int(y))
    w.event_simulate(type="RET", value="RELEASE", x=int(x), y=int(y))
    return 1.2


@step
def s_coloured():
    c = crane()
    check("the bridge's colour by search: \"5015\" typed, Return – RAL 5015", c is not None and c.colour == "RAL 5015",
          c.colour if c else None)
    S["pic_colour"] = crop_window(shot("0623d_colour"))
    key("Z", ctrl=True)
    return 1.2


@step
def s_undo1():
    c = crane()
    check("Ctrl+Z: the colour back, the capacity still 16 t", c is not None and c.colour == "RAL 1003"
          and c.capacity_t == 16.0, f"{c.colour if c else None} {c.capacity_t if c else None}")
    key("Z", ctrl=True)
    return 1.2


@step
def s_undo2():
    c = crane()
    r = crane_root()
    check("Ctrl+Z again: 10 t again, the crane standing with its joints", c is not None and c.capacity_t == 10.0
          and crane_shown(r) and joint_names(r) == S["joints"], f"{c.capacity_t if c else None} t")
    return 0.5


# ---- the hall's east corners dragged live: the crane follows at each release

def _east(i):
    w = ws()
    x0, y0, x1, y1 = hall_box()
    want = (x1, y1) if i == 0 else (x1, y0)
    return min(w.nodes, key=lambda k: math.dist(w.nodes[k], want))


def _drag_start(i):
    with ov():
        bpy.ops.fresing.ws_pick("INVOKE_DEFAULT")
    nid = _east(i)
    S["nid"], S["was"] = nid, tuple(ws().nodes[nid])
    x, y = screen_xy(S["was"])
    S["to"] = screen_xy((S["was"][0] + 3.0, S["was"][1]))
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    return 0.3


def _drag_move():
    x, y = screen_xy(S["was"])
    tx, ty = S["to"]
    move((x + tx) / 2, (y + ty) / 2)
    return 0.3


def _drag_to():
    move(*S["to"])
    S["held"] = MC().HOLD[0]
    c = crane()
    S["len_during"] = c.length if c else 0.0
    return 0.3


def _drag_release():
    ev("LEFTMOUSE", "RELEASE", *S["to"])
    return 1.0


@step
def s_drag1():
    return _drag_start(0)


@step
def s_drag1_move():
    return _drag_move()


@step
def s_drag1_to():
    return _drag_to()


@step
def s_drag1_release():
    return _drag_release()


@step
def s_drag1_done():
    sc = bpy.context.scene
    r = crane_root()
    moved = math.dist(ws().nodes[S["nid"]], S["was"])
    p = next((q for q in MC().placed(sc) if q.id == "k1"), None)
    check("one corner dragged: the crane stands still while the mouse moves (held) and at the release follows – "
          "hidden, the room is no rectangle, the line says why",
          S["held"] > 0 and abs(S["len_during"] - S["length0"]) < 1e-6 and moved > 2.0 and p is not None
          and not p.made and p.problems and r is not None and not crane_shown(r),
          f"hold {S['held']}, corner {moved:.2f} m, made {p.made if p else None}, "
          f"{p.problems[0].sentence() if p and p.problems else ''}")
    key("ESC")
    return 0.4


@step
def s_drag2():
    return _drag_start(1)


@step
def s_drag2_move():
    return _drag_move()


@step
def s_drag2_to():
    return _drag_to()


@step
def s_drag2_release():
    return _drag_release()


@step
def s_drag2_done():
    r = crane_root()
    c = crane()
    grew = (c.length - S["length0"]) if c else 0.0
    check("the second corner: the crane stands again, its runway as much longer, the same model and joints",
          S["held"] > 0 and r is not None and crane_shown(r) and r.name == S["root_name"]
          and joint_names(r) == S["joints"] and 2.5 < grew < 3.5,
          f"hold {S['held']}, shown {crane_shown(r)}, runway {grew:+.2f} m")
    S["pic_drag"] = crop_window(shot("0623d_dragged"))
    S["length1"] = c.length if c else 0.0
    key("ESC")
    return 0.4


@step
def s_drag_undo():
    key("Z", ctrl=True)
    return 1.2


@step
def s_drag_undone():
    r = crane_root()
    c = crane()
    check("Ctrl+Z: the second corner back – the crane hidden again as it stood (it follows the undo), its joints kept",
          r is not None and not crane_shown(r) and joint_names(r) == S["joints"]
          and c is not None and abs(c.length - S["length0"]) < 1e-6,
          f"shown {crane_shown(r)}, runway {c.length if c else 0:.2f} m")
    R["pictures"] = {k: v for k, v in S.items() if k.startswith("pic_")}
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_cranes.json"), "w"), indent=1,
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
