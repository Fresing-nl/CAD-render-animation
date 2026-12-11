"""Real-app test, task 0620e: the whole Workshop tab of the Surroundings maker, as a user goes through it.

On a 1920 x 1080 screen: the test mill is imported, Fresing > Surroundings maker… opens, the made-up DXF hall (40.3 x
22.3 m) is loaded. Then:

* **Simple** – the form (30 x 18 m, two roller doors) and **Make the workshop**: one room, four walls, the doors;
* **More** – **Walls from layer** A-WALL (replace) and **Doors from layer** A-DOOR: the hall 40.0 x 22.0 m;
* a row of step 3 picks the room; its **Eaves** changed in its field (as a button does: the value set, then Blender's
  undo push) – the roof goes up – and **Ctrl+Z** puts eaves and roof back (DESIGN R1);
* **Place the machine** in the view: the mill follows the mouse, **R** turns it 15°, a click puts it down; Ctrl+Z puts
  it back, Ctrl+Shift+Z places it again;
* step 7 **Full** and the room's **Lamps** field: high-bay lamps;
* **save, reopen**: the same building – the same text, the same parts with the same vertices, the mill where it was put.

The maker window's pictures (cropped to the window) go to $UITEST_OUT/img; the guide's come from them.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/wst xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_workshop_tab.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_workshop_tab",
    "checks": 13,
    "run": "app",
    "about": ("Real app: the whole Workshop tab (task 0620e) – Simple's Make the workshop, More's Walls / Doors from "
              "layer, a room's eaves by its field and Ctrl+Z (R1), Place the machine by the mouse with R, undo / redo, "
              "Full, save and reopen keep the same building (ui_test_maker_workshop_tab.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker_workshop_tab"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker_workshop_tab.log"), "w")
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
    S["tmp"] = tempfile.mkdtemp(prefix="maker ws tab é ")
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
        r = bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=S["dxf"])
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    check("the made-up hall's DXF lies under the floor, to scale", r == {"FINISHED"}
          and MP().state(bpy.context.scene).scaled, str(r))
    return 0.8


# ---- Simple: Make the workshop

@step
def s_simple():
    f = bpy.context.window_manager.fresing_maker_simple
    f.start, f.width, f.depth, f.doors = "RECT", 30.0, 18.0, 2
    with ov():
        r = bpy.ops.fresing.ws_make("EXEC_DEFAULT", True)
    w = ws()
    rs = rooms()
    sz = size_of(rs[0]) if rs else (0, 0)
    rollers = [o for o in w.openings if o.kind == "roller"] if w is not None else []
    check("Simple, Make the workshop: one room 30 x 18 m, four walls, two roller doors and a personnel door",
          r == {"FINISHED"} and len(w.walls) == 4 and len(rs) == 1 and abs(sz[0] - 30.0) < 0.05
          and abs(sz[1] - 18.0) < 0.05 and len(rollers) == 2 and len(w.openings) == 3,
          f"{r} {len(w.walls) if w else 0} walls, {sz}, {[o.kind for o in w.openings] if w else []}")
    return 1.0


@step
def s_simple_shot():
    S["pic_simple"] = crop_window(shot("0620e_simple"))
    mk = bpy.context.scene.fresing.maker
    mk.mode = "MORE"
    with ov():
        r1 = bpy.ops.fresing.ws_from_layer("EXEC_DEFAULT", True, layer="A-WALL", how="REPLACE")
        r2 = bpy.ops.fresing.ws_doors_from_layer("EXEC_DEFAULT", True, layer="A-DOOR")
    w = ws()
    rs = rooms()
    sz = size_of(rs[0]) if rs else (0, 0)
    check("More, Walls + Doors from layer: the hall 40.0 x 22.0 m with the A-DOOR roller door", r1 == r2 == {"FINISHED"}
          and len(w.walls) == 4 and len(rs) == 1 and abs(sz[0] - 40.0) < 0.05 and len(w.openings) == 1,
          f"{r1} {r2} {sz} {len(w.openings)}")
    return 1.0


# ---- a room's eaves by its field, then Ctrl+Z (R1)

@step
def s_room_pick():
    sc = bpy.context.scene
    rid = ws().rooms[0].id
    with ov():
        bpy.ops.fresing.ws_show("EXEC_DEFAULT", True, what=f"room {rid}")
    mk = sc.fresing.maker
    S["picked"] = mk.pick == f"room {rid}"
    S["eaves0"], S["roof0"] = mk.room_eaves, roof_top(sc)
    S["before"] = snapshot(sc)
    mk.room_eaves = S["eaves0"] + 2.0                     # what the field does …
    bpy.ops.ed.undo_push(message="Eaves")                 # … and the undo step Blender pushes after a button edit
    return 0.8


@step
def s_room_set():
    sc = bpy.context.scene
    mk = sc.fresing.maker
    check("a row of step 3 picks the room, and its step opens at the next draw", S["picked"]
          and mod("blender.ui_maker_workshop").open_steps(sc).get("rooms"), mk.pick)
    check("the eaves field: the roof goes up 2 m", abs(mk.room_eaves - S["eaves0"] - 2.0) < 1e-4
          and abs(roof_top(sc) - S["roof0"] - 2.0) < 0.01, f"{mk.room_eaves} roof {S['roof0']:.2f} -> {roof_top(sc):.2f}")
    S["pic_rooms"] = crop_window(shot("0620e_rooms"))
    key("Z", ctrl=True)
    return 1.2


@step
def s_room_undo():
    sc = bpy.context.scene
    mk = sc.fresing.maker
    now = snapshot(sc)
    check("Ctrl+Z: the eaves and the roof back, every part as before (R1)", abs(mk.room_eaves - S["eaves0"]) < 1e-4
          and now == S["before"], f"{mk.room_eaves} vs {S['eaves0']}, same parts {now[1] == S['before'][1]}")
    # Place the machine
    S["was"] = root().matrix_world.copy()
    with ov():
        r = bpy.ops.fresing.ws_machine("INVOKE_DEFAULT")
    check("Place the machine waits for the mouse, with its help line", r == {"RUNNING_MODAL"} and MW().HELP["text"],
          f"{r} {MW().HELP['text']!r}")
    x0, y0, x1, y1 = hall_box()
    S["to"] = (x0 + (x1 - x0) * 0.3, y0 + (y1 - y0) * 0.6)
    x, y = screen_xy(S["to"])
    move(x - 20, y)
    return 0.3


@step
def s_machine_move():
    x, y = screen_xy(S["to"])
    move(x, y)
    return 0.3


@step
def s_machine_turn():
    key("R")
    return 0.3


@step
def s_machine_click():
    x, y = screen_xy(S["to"])
    click(x, y)
    return 0.8


@step
def s_machine_placed():
    import math as m
    t = root().matrix_world.translation
    turned = m.degrees(root().matrix_world.to_euler().z - S["was"].to_euler().z) % 360.0
    S["placed"] = root().matrix_world.copy()
    check("the mill follows the mouse and is put down where clicked, R turned it 15°",
          m.dist((t.x, t.y), S["to"]) < 3 * px_m() + 0.05 and abs(turned - 15.0) < 0.01,
          f"{(round(t.x, 2), round(t.y, 2))} vs {S['to']}, turned {turned:.2f}°")
    S["pic_machine"] = crop_window(shot("0620e_machine"))
    key("Z", ctrl=True)
    return 1.2


@step
def s_machine_undo():
    d = (root().matrix_world.translation - S["was"].translation).length
    check("Ctrl+Z puts the mill back", d < 1e-4, f"{d:.5f} m")
    key("Z", ctrl=True, shift=True)
    return 1.2


@step
def s_machine_redo():
    d = (root().matrix_world.translation - S["placed"].translation).length
    check("Ctrl+Shift+Z places it again", d < 1e-4, f"{d:.5f} m")
    mk = bpy.context.scene.fresing.maker
    with ov():                                            # (the pick was not an undo step: Ctrl+Z took it away)
        bpy.ops.fresing.ws_show("EXEC_DEFAULT", True, what=f"room {ws().rooms[0].id}")
    mk.detail = "FULL"                                    # step 7: Full …
    mk.room_lamps = "HIGHBAY"                             # … and step 3: the room's lamps (the room is still picked)
    bpy.ops.ed.undo_push(message="Lamps")
    return 0.8


@step
def s_full():
    sc = bpy.context.scene
    mk = sc.fresing.maker
    lamp = WS().lamp_object(sc)
    n = len(lamp.data.vertices) if lamp is not None else 0
    check("Full and the room's Lamps field: high-bay lamps hang in the hall", mk.detail == "FULL" and n > 0, f"{mk.detail} {n} lamps")
    S["pic_building"] = crop_window(shot("0620e_building"))
    S["kept"] = snapshot(sc)
    S["kept_root"] = root().matrix_world.copy()
    if mwin() is not None:
        MW().close()
    return 1.0


@step
def s_save():
    S["blend"] = os.path.join(S["tmp"], "workshop project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=S["blend"])
    os.remove(S["dxf"])
    bpy.ops.wm.open_mainfile(filepath=S["blend"])
    return 2.0


@step
def s_reopened():
    sc = bpy.context.scene
    WS().forget()
    now = snapshot(sc)
    d = (root().matrix_world.translation - S["kept_root"].translation).length
    check("save and reopen: the same building (text, parts, vertices) and the mill where it was put",
          now == S["kept"] and d < 1e-5,
          f"same text {now[0] == S['kept'][0]}, same parts {now[1] == S['kept'][1]}, mill off {d:.6f} m")
    R["pictures"] = {k: v for k, v in S.items() if k.startswith("pic_")}
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker_workshop_tab.json"), "w"), indent=1,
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
