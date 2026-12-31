"""Real-app test, task 0831b: the small workshop cranes in step 6 Cranes of the Surroundings maker's Workshop tab.

On a 1920 x 1080 screen: a garage of 7 x 6 m with eaves of 3.4 m round the test mill, More, step 6 open. Then with real mouse events:

* a click on **Add crane**: a light crane hangs under the roof, its line says Fits. and the one about the roof stands there;
* **Ctrl+Z** takes it back, Ctrl+Shift+Z brings it again; dragged with **Pick** it says what to do (it fills its room);
* a single track dragged to the side with **Pick**; a **gantry on castors** put down by a click on the floor;
* **Lift and move** by its button's call.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/wsg xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_small_cranes.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender)
META = {
    "key": "small_cranes",
    "checks": 9,
    "run": "app",
    "about": ("Real app: the small workshop cranes in the Workshop tab's step 6 (task 0831b) – Add crane in a garage, Ctrl+Z, "
              "dragged with Pick, a gantry on castors put down by a click, Lift and move (ui_test_small_cranes.py)"),
}

import importlib
import json
import math
import os
import subprocess
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_small_cranes"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_small_cranes.log"), "w")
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


def MC():
    return mod("blender.maker_cranes")


def KC():
    return mod("blender.ops_maker_cranes")


def WC():
    return mod("blender.workshop_crane")


def main_button(path):
    """The middle of the open step's main button (window coordinates) in a whole-screen picture: the lowest wide bar
    in the theme's accent colour on the page (the tabs at the top have it too)."""
    import numpy as np
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    px = px.reshape(h, w, 4)
    win = mwin()
    r = region(MW().area_of(win), "TOOLS")
    ox, oy = win.x + r.x, win.y + r.y
    part = px[oy:oy + r.height, ox:ox + r.width, :3]
    accent = np.array([c for c in bpy.context.preferences.themes[0].user_interface.wcol_tool.inner_sel[:3]])
    hit = (np.abs(part - accent) < 0.06).all(axis=2)
    rows = np.flatnonzero(hit.sum(axis=1) > 0.25 * r.width)
    if not len(rows):
        return None
    band = rows[rows < rows[0] + 40]
    y = int(np.median(band))
    return r.x + int(np.median(np.flatnonzero(hit[y]))), r.y + y


def stands():
    """{kind: Placed} of the workshop's cranes that stand."""
    return {p.crane.kind: p for p in MC().placed(bpy.context.scene) if p.made}


def spot(kind):
    m = stands()[kind].matrix
    return m[0][3], m[1][3]


def at(x, y):
    """A place in the hall (m from its front left corner) in the maker window's coordinates."""
    return screen_xy((S["x0"] + x, S["y0"] + y))


def press(p, **mods):
    ev("LEFTMOUSE", "PRESS", *p, **mods)


def let_go(p, **mods):
    ev("LEFTMOUSE", "RELEASE", *p, **mods)


def said(kind):
    p = stands().get(kind)
    return KC().problem_line(bpy.context.scene, p.id) if p is not None else "not there"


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
def s_room():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    sc = bpy.context.scene
    mk = sc.fresing.maker
    mk.tab, mk.mode = "WORKSHOP", "MORE"
    WS()._feet_on_floor(sc)
    lo, hi = MC()._machine_box(sc)
    w = W().rectangle(7.0, 6.0, 3.4, "flat", doors=False)
    cx, cy = (lo[0] + hi[0]) / 2.0 - 4.9, (lo[1] + hi[1]) / 2.0 - 3.0      # (the machine to the right: room for the clicks)
    for k, (x, y) in list(w.nodes.items()):
        w.nodes[k] = (x + cx, y + cy)
    WS().put(sc, w)
    WS().build(sc)
    xs, ys = [p[0] for p in w.nodes.values()], [p[1] for p in w.nodes.values()]
    S["x0"], S["y0"] = min(xs), min(ys)
    with ov():
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    bpy.ops.ed.undo_push(message="Garage")
    redraw()
    return 1.0


@step
def s_open_step():
    mod("blender.ui").fold_set(mod("blender.ui_maker_workshop").FOLD + "cranes", True)
    bpy.context.scene.fresing.maker.crane_add_kind = "BRIDGE"
    redraw()
    return 1.0


@step
def s_add():
    redraw()
    S["add"] = main_button(shot("0831b_add"))
    log("Add crane at", S["add"])
    if S["add"] is None:
        check("the Add crane button is on the page", False)
        return 0.2
    move(*S["add"])
    return 0.4


@step
def s_add_click():
    click(*S["add"])
    return 1.5


@step
def s_added():
    sc = bpy.context.scene
    p = stands().get("LIGHT")
    check("Add crane in a garage: a light crane hangs under the roof, picked, and fits", p is not None
          and p.carried == "roof" and sc.fresing.maker.pick == f"crane {p.id}" and said("LIGHT") == "Fits.", said("LIGHT"))
    check("its hook goes 1.5 m high or more", p is not None and mod("core.workshop_crane").sizes(
        mod("core.workshop_crane").fitted(p.crane)).hook_high >= 1.5)
    S["pic_step"] = crop_window(shot("0831b_step"))
    key("Z", ctrl=True)
    return 1.5


@step
def s_undone():
    check("Ctrl+Z takes it back", not stands() and not MC().roots(bpy.context.scene), str(sorted(stands())))
    key("Z", ctrl=True, shift=True)
    return 1.5


@step
def s_redone():
    sc = bpy.context.scene
    check("Ctrl+Shift+Z brings it back", set(stands()) == {"LIGHT"} and len(MC().roots(sc)) == 1, str(sorted(stands())))
    MC().remove(sc, stands()["LIGHT"].id)
    cid = MC().add_small(sc, WS().get(sc).rooms[0].id, "MONORAIL")
    sc.fresing.maker.pick = f"crane {cid}"
    bpy.ops.ed.undo_push(message="Single track")
    with ov():
        bpy.ops.fresing.ws_pick("INVOKE_DEFAULT")
    S["was"] = mod("core.workshop_small").middle_of(stands()["MONORAIL"])
    move(*screen_xy(S["was"]))
    return 0.6


@step
def s_press():
    press(screen_xy(S["was"]))
    return 0.4


@step
def s_drag():
    move(*screen_xy((S["was"][0], S["was"][1] + 0.4)))
    return 0.4


@step
def s_drag2():
    S["to"] = screen_xy((S["was"][0], S["was"][1] + 1.0))
    move(*S["to"])
    return 0.5


@step
def s_drop():
    shot("0831b_drag")
    let_go(S["to"])
    return 1.5


@step
def s_dragged():
    x, y = mod("core.workshop_small").middle_of(stands()["MONORAIL"])
    check("a single track dragged 1 m to the side with Pick", abs(y - S["was"][1] - 1.0) < 0.15 and
          abs(x - S["was"][0]) < 0.6, f"{x - S['was'][0]:.2f}, {y - S['was'][1]:.2f}")
    key("Z", ctrl=True)
    return 1.5


@step
def s_drag_undone():
    sc = bpy.context.scene
    at_ = mod("core.workshop_small").middle_of(stands()["MONORAIL"])
    check("Ctrl+Z puts it back", math.dist(at_, S["was"]) < 1e-6)
    key("ESC")
    MC().remove(sc, stands()["MONORAIL"].id)
    bpy.ops.ed.undo_push(message="Taken out")
    return 0.8


@step
def s_castors_tool():
    sc = bpy.context.scene
    sc.fresing.maker.crane_add_kind = "GANTRY_CASTORS"
    with ov():
        bpy.ops.fresing.ws_crane_place("INVOKE_DEFAULT", kind="GANTRY_CASTORS")
    move(*at(2.0, 3.0))
    return 0.6


@step
def s_castors_click():
    shot("0831b_castors")
    click(*at(2.0, 3.0))
    return 1.5


@step
def s_castors():
    p = stands().get("GANTRY_CASTORS")
    x, y = mod("core.workshop_small").middle_of(p) if p else (0.0, 0.0)
    check("a click on the floor: a gantry on castors stands there", p is not None and
          math.dist((x, y), (S["x0"] + 2.0, S["y0"] + 3.0)) < 0.4, f"{x - S['x0']:.2f}, {y - S['y0']:.2f}; {said('GANTRY_CASTORS')}")
    key("ESC")
    return 0.6


@step
def s_lift():
    sc = bpy.context.scene
    cid = stands()["GANTRY_CASTORS"].id
    sc.fresing.maker.pick = f"crane {cid}"
    with ov():
        r = bpy.ops.fresing.ws_crane_lead("EXEC_DEFAULT", True, crane=cid)
    check("Lift and move makes its lead motion", r == {"FINISHED"} and len(sc.fresing.lead_motions) == 1, str(r))
    return 0.8


@step
def s_finish():
    crop_window(shot("0831b_done"))
    R["pictures"] = {k: v for k, v in S.items() if k.startswith("pic_")}
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_small_cranes.json"), "w"), indent=1,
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
