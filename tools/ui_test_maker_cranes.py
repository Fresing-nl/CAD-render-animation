"""Real-app test, task 0623d: step 6 Cranes of the Surroundings maker's Workshop tab, as a user goes through it.

On a 1920 x 1080 screen: the test mill is imported, Fresing > Surroundings maker… opens, the made-up DXF hall (40.3 x
22.3 m) is loaded, its walls and door taken from the layers. Then:

* **Add crane** – a mouse click on the button: a 10 t crane with two girders (the hall is wider than 12 m) with
  its three joints, its row picked, the line "Fits.";
* **Capacity** – the field set to 16 t (as a button does: the value set, then Blender's undo push): made again in place;
* a **colour** – the bridge's search opened, "5010" typed, Enter: the bridge is RAL 5010;
* **Ctrl+Z twice** – the colour, then the capacity are back, the same joints;
* a **corner dragged** in the view: the crane stands still while the mouse moves and fits the new hall at the release;
  one Ctrl+Z puts hall and crane back;
* **Lift and move**: a lead motion that ends over the mill.

The maker window's pictures (cropped to the window) go to $UITEST_OUT/img; the guide's come from them.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/wsc xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker_cranes.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker_cranes",
    "checks": 12,
    "run": "app",
    "about": ("Real app: the Workshop tab's step 6 Cranes (task 0623d) – Add crane by a click, a changed capacity, a "
              "colour by typing in its search, Ctrl+Z twice, a corner dragged (the crane follows at the release), Lift "
              "and move (ui_test_maker_cranes.py)"),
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


def root():
    return WS().machine_roots(bpy.context.scene)[0]

def MC():
    return mod("blender.maker_cranes")


def KC():
    return mod("blender.ops_maker_cranes")


def WC():
    return mod("blender.workshop_crane")


def crane():
    """(root, its choices, its joints' names) of the workshop's one crane, or (None, None, ())."""
    sc = bpy.context.scene
    rs = list(MC().roots(sc).values())
    if len(rs) != 1:
        return None, None, ()
    js = [WC().joint(sc, rs[0], k) for k in ("bridge", "trolley", "hoist")]
    return rs[0], WC().crane_of(rs[0]), tuple(j.name if j is not None else "" for j in js)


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


def type_text(text, x, y):
    for ch in text:
        k = {"0": "ZERO", "1": "ONE", "2": "TWO", "3": "THREE", "5": "FIVE"}[ch]
        mwin().event_simulate(type=k, value="PRESS", unicode=ch, x=int(x), y=int(y))
        mwin().event_simulate(type=k, value="RELEASE", x=int(x), y=int(y))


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
    S["tmp"] = tempfile.mkdtemp(prefix="maker cranes é ")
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
    mk.mode = "MORE"
    with ov():
        r = bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=S["dxf"])
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    check("the made-up hall's DXF lies under the floor, to scale", r == {"FINISHED"}
          and MP().state(bpy.context.scene).scaled, str(r))
    return 0.8


# ---- the hall, step 6, Add crane by a click

@step
def s_hall():
    with ov():
        r1 = bpy.ops.fresing.ws_from_layer("EXEC_DEFAULT", True, layer="A-WALL", how="REPLACE")
        r2 = bpy.ops.fresing.ws_doors_from_layer("EXEC_DEFAULT", True, layer="A-DOOR")
    rs = rooms()
    check("the hall 40.0 x 22.0 m from the plan's layers", r1 == r2 == {"FINISHED"} and len(rs) == 1
          and abs(size_of(rs[0])[0] - 40.0) < 0.05, f"{r1} {r2} {size_of(rs[0]) if rs else None}")
    sc, W = bpy.context.scene, mod("blender.maker_workshop")  # task 0834a: the runway passes over its door, open too
    W.set_room(sc, W.get(sc).rooms[0].id, eaves=W.TEST_EAVES)
    for o in W.get(sc).openings:
        W.set_opening(sc, o.id, height=W.TEST_DOOR)
    bpy.ops.ed.undo_push(message="Hall")
    redraw()
    return 1.0


@step
def s_open_step():
    U = mod("blender.ui_maker_workshop")                  # (once the page was drawn with the hall: its title's click)
    mod("blender.ui").fold_set(U.FOLD + "cranes", True)
    redraw()
    return 1.0


@step
def s_add():
    redraw()
    S["add"] = main_button(shot("0623d_add"))
    log("Add crane at", S["add"])
    if S["add"] is None:
        check("the Add crane button is on the page", False)
        return 0.2
    move(*S["add"])
    return 0.4


@step
def s_add_click():
    click(*S["add"])
    return 2.0


@step
def s_added():
    sc = bpy.context.scene
    root, c, names = crane()
    p = MC().placed(sc)
    check("a click on Add crane: a 10 t crane with two girders and three joints, as wide as the hall lets it be",
          root is not None and c.capacity_t == 10.0 and c.girders == 2 and all(names) and 20.0 < c.span < 22.0,
          f"{c.capacity_t if c else None} t, span {c.span if c else None}, {names}")
    line = KC().problem_line(sc, "k1")
    check("the crane is picked and its line says Fits.", sc.fresing.maker.pick == "crane k1" and line == "Fits."
          and p[0].made, f"{sc.fresing.maker.pick!r} {line!r}")
    S["names"], S["span"], S["at"] = names, c.span, root.matrix_world.copy()
    S["colour"] = c.colour
    S["pic_step"] = crop_window(shot("0623d_step"))
    sc.fresing.maker.crane_capacity = 16.0                # what the field does …
    bpy.ops.ed.undo_push(message="Capacity (t)")          # … and the undo step Blender pushes after a button edit
    return 1.0


# ---- a colour by typing in the search

@step
def s_capacity():
    _root, c, names = crane()
    check("Capacity 16 t: the crane made again in its place, the same joints", c is not None and c.capacity_t == 16.0
          and names == S["names"], f"{c.capacity_t if c else None} {names}")
    a = MW().area_of(mwin())
    r = region(a, "TOOLS")
    S["pop"] = (r.x + r.width * 0.5, r.y + r.height * 0.5)
    move(*S["pop"])
    return 0.3


@step
def s_search():
    with ov():
        bpy.ops.fresing.ws_crane_ral("INVOKE_DEFAULT", True, section="colour")
    return 0.8


@step
def s_search_type():
    type_text("5010", *S["pop"])
    return 0.8


@step
def s_search_enter():
    shot("0623d_search")
    ev("RET", "PRESS", *S["pop"])
    ev("RET", "RELEASE", *S["pop"])
    return 1.2


@step
def s_coloured():
    _root, c, names = crane()
    check("the colour search: 5010 typed, Enter – the bridge is RAL 5010", c is not None and c.colour == "RAL 5010"
          and names == S["names"], f"{c.colour if c else None}")
    S["pic_colour"] = crop_window(shot("0623d_colour"))
    key("Z", ctrl=True)
    return 1.5


# ---- Ctrl+Z twice

@step
def s_undo1():
    _root, c, names = crane()
    check("Ctrl+Z: the colour is back, still 16 t", c is not None and c.colour == S["colour"] and c.capacity_t == 16.0
          and names == S["names"], f"{c.colour if c else None} {c.capacity_t if c else None}")
    key("Z", ctrl=True)
    return 1.5


@step
def s_undo2():
    _root, c, names = crane()
    check("Ctrl+Z again: 10 t, the same joints", c is not None and c.capacity_t == 10.0 and names == S["names"]
          and abs(c.span - S["span"]) < 1e-4, f"{c.capacity_t if c else None} {names}")
    with ov("WINDOW"):
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    return 0.6


# ---- a corner dragged live: the crane follows at the release

@step
def s_drag():
    with ov():
        bpy.ops.fresing.ws_pick("INVOKE_DEFAULT")
    w = ws()
    x1 = max(x for x, _y in w.nodes.values())
    y1 = max(y for _x, y in w.nodes.values())
    S["nid"] = min(w.nodes, key=lambda k: math.dist(w.nodes[k], (x1, y1)))
    S["was"] = tuple(w.nodes[S["nid"]])
    S["from"] = screen_xy(S["was"])
    move(*S["from"])
    ev("LEFTMOUSE", "PRESS", *S["from"])
    return 0.4


@step
def s_drag2():
    S["to"] = (S["from"][0], S["from"][1] + 2.0 / px_m())      # 2 m out; Ctrl: no catching on the right angle
    move(S["from"][0], S["from"][1] + 1.0 / px_m(), ctrl=True)
    return 0.4


@step
def s_drag3():
    move(*S["to"], ctrl=True)
    return 0.6


@step
def s_dragging():
    root, c, _n = crane()
    cols = [k for k in root.users_collection] if root is not None else []
    moved = math.dist(ws().nodes[S["nid"]], S["was"])
    check("while the corner is dragged the walls follow and the crane stands still", moved > 1.0 and root is not None
          and abs(c.span - S["span"]) < 1e-4 and not any(k.hide_viewport for k in cols) and MC().HOLD[0] == 1,
          f"corner {moved:.2f} m, span {c.span if c else None}, hold {MC().HOLD[0]}")
    ev("LEFTMOUSE", "RELEASE", *S["to"], ctrl=True)
    return 1.2


@step
def s_dropped():
    sc = bpy.context.scene
    p = MC().placed(sc)[0]
    root, c, names = crane()
    hidden = root is not None and any(k.hide_viewport for k in root.users_collection)
    fits = p.made and abs(c.span - p.crane.span) < 1e-4 and not hidden
    waits = not p.made and hidden and KC().problem_line(sc, "k1") != "Fits."
    check("at the release the crane agrees with the hall: fitted, or hidden with the reason said", names == S["names"]
          and MC().HOLD[0] == 0 and (fits or waits), f"made {p.made}, hidden {hidden}, "
                                                     f"{KC().problem_line(sc, 'k1')!r}")
    shot("0623d_dragged")
    key("Z", ctrl=True)
    return 1.5


@step
def s_drag_undone():
    sc = bpy.context.scene
    root, c, names = crane()
    back = math.dist(ws().nodes[S["nid"]], S["was"])
    hidden = root is None or any(k.hide_viewport for k in root.users_collection)
    ok = back < 1e-6 and not hidden and abs(c.span - S["span"]) < 1e-4 and names == S["names"]
    key("ESC")
    with ov():
        r = bpy.ops.fresing.ws_crane_lead("EXEC_DEFAULT", True, crane="k1")
    lms = sc.fresing.lead_motions
    rows = [x.joint for x in lms[-1].rows] if len(lms) else []
    check("Ctrl+Z puts corner and crane back; Lift and move makes a lead motion of its joints", ok
          and r == {"FINISHED"} and len(rows) == 4 and set(rows) == set(names),
          f"corner off {back:.6f} m, hidden {hidden}, {r} {rows}")
    return 0.5


@step
def s_finish():
    R["pictures"] = {k: v for k, v in S.items() if k.startswith("pic_")}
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
