"""Real-app test, task 0619: the Surroundings maker window and the floor plan under the floor.

On a 1920 x 1080 screen: the test mill is imported; Fresing > Surroundings maker… opens the window (the page on the
left, the floor from above beside it) – it must fit the screen. Its tabs (Outdoor says it comes later), Simple | More.
Then with simulated mouse clicks in the window's view:

* a made-up **DXF** hall (40.3 x 22.3 m, a door, texts and a hatch to leave out) is loaded – to scale at once; Set the
  scale's two clicks land on the wall's ends (caught by the snap 3 px off) and the typed distance confirms it;
* a **photo** of the same hall (the DXF drawn as a picture, no scale) is loaded: two clicks on its wall ends + "40.3 m"
  – its corners must land within 0.1 m of the hall's (the study's number);
* **Move** by the mouse, Ctrl+Z back; **Turn**, Esc puts it back; Fade, Show in the picture;
* the project is saved and opened again: the plan (packed) and its choices are still there;
* Remove; Close and open again at the same size.

Pictures for the guide (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/mk xvfb-run -a -s "-screen 0 1920x1080x24" blender \\
        -p 0 0 1920 1080 --app-template fresing_render --enable-event-simulate --python tools/ui_test_maker.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "maker",
    "checks": 23,
    "run": "app",
    "about": ('Real app: the Surroundings maker (task 0619) on a 1920 x 1080 screen – the window fits, its page and the'
              " floor from above; a made-up DXF hall to scale, Set the scale's two clicks caught on the wall's ends and"
              ' the typed distance; a photo of the hall scaled by two clicks (its corners within 0.1 m); Move + Ctrl+Z,'
              ' Turn + Esc, Fade, Show in the picture; save, delete the DXF, reopen: the plan packed with its choices; '
              'Remove; the window opens again at its size (ui_test_maker.py)'),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_maker"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_maker.log"), "w")
RESULTS = []
S = {}
R = {"times": {}}
STEPS = []
HALL = (40.3, 22.3)              # m: the made-up hall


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


def hall_dxf(folder: str) -> str:
    """A made-up hall of 40.3 x 22.3 m drawn in mm: walls, a roller door, a column grid, texts and a hatch."""
    D = mod("core.dxf")
    w = D.Writer({"A-WALL": (7,), "A-DOOR": (1,), "S-GRID": (8,), "A-TEXT": (3,)})
    L, H = HALL[0] * 1000, HALL[1] * 1000
    w.polyline([(0, 0), (L, 0), (L, H), (0, H)], closed=True, layer="A-WALL")
    w.polyline([(300, 300), (L - 300, 300), (L - 300, H - 300), (300, H - 300)], closed=True, layer="A-WALL")
    w.line((6000, 0), (11000, 0), layer="A-DOOR")
    w.arc((6000, 0), 5000, 0, 90, layer="A-DOOR")
    for k in range(1, 6):
        w.line((k * L / 6, 300), (k * L / 6, H - 300), layer="S-GRID")
    w.text((2000, 2000), "MACHINE HALL (made up)", 600, layer="A-TEXT")
    return w.write(os.path.join(folder, "made_up_hall.dxf"))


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
    S["tmp"] = tempfile.mkdtemp(prefix="maker_")
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)    # the first open at the window's own size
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
    S["t_open"] = time.perf_counter()
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    check("Fresing > Surroundings maker… opens the window", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_laid():
    if not MW().W.get("laid"):
        return "again"
    w = mwin()
    R["times"]["open_and_layout_s"] = round(MW().W["layout_s"], 2)
    a = MW().area_of(w)
    tools, view = region(a, "TOOLS"), region(a)
    screen_w, screen_h = win0().width, win0().height
    check("the window fits a 1080p screen", w.width <= 1920 and w.height <= 1080 - 40,
          f"{w.width} x {w.height} on {screen_w} x {screen_h}")
    check("the page is about 380 px wide, the view of the floor beside it",
          abs(tools.width - MW().page_width()) <= 8 and view.width > 700, f"page {tools.width}, view {view.width}")
    check("the window shows its page", bool(mod("blender.ui_maker").DRAW_TIMES), "")
    sp = a.spaces.active
    check("no header, no side panel; the view from straight above", not sp.show_region_header
          and not sp.show_region_ui and sp.region_3d.view_perspective == "ORTHO")
    S["size"] = (w.width, w.height)
    shot("0619_window_empty")
    return 0.5


@step
def s_tabs():
    mk = bpy.context.scene.fresing.maker
    mk.tab = "OUTDOOR"
    redraw()
    return 0.4


@step
def s_tabs2():
    shot("0619_outdoor")
    mk = bpy.context.scene.fresing.maker
    check("the Outdoor tab draws (its one line)", mk.tab == "OUTDOOR" and mod("blender.ui_maker").DRAW_TIMES)
    mk.tab = "WORKSHOP"
    mk.mode = "MORE"
    S["dxf"] = hall_dxf(S["tmp"])
    t0 = time.perf_counter()
    with ov():
        r = bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=S["dxf"])
    R["times"]["load_dxf_s"] = round(time.perf_counter() - t0, 3)
    p = MP().state(bpy.context.scene)
    check("Load plan… reads the DXF: to scale, its layers with lines listed, text left out", r == {"FINISHED"} and p.kind == "DXF"
          and p.scaled and len(p.layers) == 3 and "TEXT" in p.left_out, f"{r} {p.kind} {len(p.layers)} {p.left_out}")
    check("the plan lies on the floor 2 mm up, never in a render",
          abs(MP().plan_object(bpy.context.scene).location.z - 0.002) < 1e-6
          and MP().plan_object(bpy.context.scene).hide_render)
    return 0.8


def wall_ends():
    """The DXF hall's outer wall along x (its two corners) on the floor now."""
    segs = [s for s in MP().floor_lines(bpy.context.scene) if s[0] == "A-WALL"]
    longest = max(segs, key=lambda s: math.hypot(s[3] - s[1], s[4] - s[2]) - 1e3 * min(s[2], s[4]))
    return (longest[1], longest[2]), (longest[3], longest[4])


@step
def s_scale_dxf():
    shot("0619_dxf")
    S["a"], S["b"] = wall_ends()
    with ov():
        r = bpy.ops.fresing.plan_scale_clicks("INVOKE_DEFAULT")
    check("Set the scale waits for two clicks, with its help line", r == {"RUNNING_MODAL"} and MW().HELP["text"],
          f"{r} {MW().HELP['text']!r}")
    x, y = screen_xy(S["a"])
    move(x + 3, y + 2)
    return 0.3


@step
def s_scale_dxf2():
    check("the mouse 3 px beside a wall's end catches on it", MW().HELP.get("snap") == "end of a line",
          MW().HELP.get("snap"))
    shot("0619_scale_clicks")
    x, y = screen_xy(S["a"])
    click(x + 3, y + 2)
    return 0.3


@step
def s_scale_dxf3():
    x, y = screen_xy(S["b"])
    move(x - 2, y + 3)
    return 0.2


@step
def s_scale_dxf4():
    x, y = screen_xy(S["b"])
    click(x - 2, y + 3)
    return 1.5


@step
def s_scale_form():
    fw = mod("blender.form_window")
    d = fw.data("fresing.plan_scale")
    if d is None:
        return "again"
    check("the typed distance is asked in a window of its own, the measured one filled in",
          d.distance.replace(" ", "") in ("40.30m", "40.3m"), d.distance)
    S["before"] = MP().long_side_m(bpy.context.scene)
    d.distance = "40.3 m"
    with bpy.context.temp_override(window=win0()):
        r = fw.press_ok("fresing.plan_scale", bpy.context)
    check("Set the scale: a DXF stays as it is (the clicks only confirm it)", r == {"FINISHED"}
          and abs(MP().long_side_m(bpy.context.scene) - S["before"]) < 0.01, f"{r} {S['before']:.3f}")
    check("the help line is gone", not MW().HELP["text"])
    return 0.8


@step
def s_photo():
    """The hall as a picture: the DXF drawn, saved as a PNG (a stand-in for a phone photo of the plan)."""
    import numpy as np
    P = mod("core.plan")
    d = mod("core.dxf_read").read(S["dxf"])
    fr = P.dxf_frame(d.bounds())
    rgba = P.draw_lines(d.only(["A-WALL", "A-DOOR"]), fr)
    img = bpy.data.images.new("photo", rgba.shape[1], rgba.shape[0])
    img.pixels.foreach_set(np.ascontiguousarray(rgba).reshape(-1))
    path = os.path.join(S["tmp"], "made_up_hall_photo.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    S["photo_px"] = (fr, rgba.shape)
    with ov():
        r = bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=path)
    p = MP().state(bpy.context.scene)
    check("a photo loads, not scaled yet, 40 m long at first", r == {"FINISHED"} and p.kind == "PICTURE"
          and not p.scaled and abs(MP().long_side_m(bpy.context.scene) - 40.0) < 0.01)
    return 0.8


def photo_point(xm, ym):
    """A point of the hall (DXF metres) as it lies on the floor in the photo plan now."""
    fr, _shape = S["photo_px"]
    u, v = (xm - fr.u0) * fr.px_per_m, (ym - fr.v0) * fr.px_per_m
    return MP().placement(bpy.context.scene).to_floor(u, v)


@step
def s_photo_scale():
    with ov():
        bpy.ops.fresing.plan_scale_clicks("INVOKE_DEFAULT")
    S["pa"], S["pb"] = photo_point(0, 0), photo_point(HALL[0], 0)
    x, y = screen_xy(S["pa"])
    click(x, y)
    return 0.3


@step
def s_photo_scale2():
    x, y = screen_xy(S["pb"])
    click(x, y)
    return 1.5


@step
def s_photo_scale3():
    fw = mod("blender.form_window")
    d = fw.data("fresing.plan_scale")
    if d is None:
        return "again"
    d.distance = "40.3 m"
    with bpy.context.temp_override(window=win0()):
        fw.press_ok("fresing.plan_scale", bpy.context)
    a = photo_point(0, 0)
    pts = [photo_point(x, y) for x, y in ((0, 0), (HALL[0], 0), (HALL[0], HALL[1]), (0, HALL[1]))]
    ideal = [(a[0] + x, a[1] + y) for x, y in ((0, 0), (HALL[0], 0), (HALL[0], HALL[1]), (0, HALL[1]))]
    err = max(math.dist(p, q) for p, q in zip(pts, ideal))
    R["photo_corner_error_m"] = round(err, 3)
    check("the photo's corners land within 0.1 m of the 40.3 x 22.3 m hall (clicks on whole pixels)", err < 0.1,
          f"{err:.3f} m")
    with ov():
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    return 0.6


@step
def s_move():
    shot("0619_photo_scaled")
    S["was"] = MP().placement(bpy.context.scene)
    with ov():
        bpy.ops.fresing.plan_move("INVOKE_DEFAULT", True)
    a = MW().area_of(mwin())
    r = region(a)
    S["m0"] = (r.x + r.width * 0.5, r.y + r.height * 0.5)
    move(*S["m0"])
    return 0.2


@step
def s_move2():
    move(S["m0"][0] + 100, S["m0"][1])
    return 0.2


@step
def s_move3():
    x, y = S["m0"][0] + 100, S["m0"][1]
    click(x, y)
    return 0.6


@step
def s_move4():
    now = MP().placement(bpy.context.scene)
    moved = now.x - S["was"].x
    check("Move: the plan follows the mouse and stays where it was put down", moved > 0.5 and abs(now.y - S["was"].y)
          < 1e-3, f"{moved:.3f} m")
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        bpy.ops.ed.undo()
    return 0.8


@step
def s_turn():
    now = MP().placement(bpy.context.scene)
    check("Ctrl+Z puts the plan back", abs(now.x - S["was"].x) < 1e-4, f"{now.x:.4f} vs {S['was'].x:.4f}")
    with ov():
        bpy.ops.fresing.plan_turn("INVOKE_DEFAULT", True)
    move(S["m0"][0] + 200, S["m0"][1])
    return 0.2


@step
def s_turn2():
    move(S["m0"][0] + 200, S["m0"][1] + 150)
    return 0.3


@step
def s_turn3():
    ob = MP().plan_object(bpy.context.scene)
    turning = abs(ob.rotation_euler.z - S["was"].turn) > 0.05
    ev("ESC", "PRESS", S["m0"][0] + 200, S["m0"][1] + 150)
    ev("ESC", "RELEASE", S["m0"][0] + 200, S["m0"][1] + 150)
    S["turning"] = turning
    return 0.4


@step
def s_turn4():
    ob = MP().plan_object(bpy.context.scene)
    check("Turn: the plan turns with the mouse; Esc puts it back", S["turning"]
          and abs(ob.rotation_euler.z - S["was"].turn) < 1e-5, f"{ob.rotation_euler.z:.4f}")
    p = MP().state(bpy.context.scene)
    p.fade = 0.5
    p.in_picture = True
    check("Fade and Show in the picture", abs(ob.color[3] - 0.5) < 1e-6 and MP()._twin_of(ob) is not None)
    # back to the DXF for the save, the tour's kind of plan
    with ov():
        bpy.ops.fresing.plan_load("EXEC_DEFAULT", True, filepath=S["dxf"])
        bpy.ops.fresing.maker_frame("EXEC_DEFAULT", True)
    return 0.6


@step
def s_save():
    shot("0619_dxf_more")
    S["blend"] = os.path.join(S["tmp"], "maker project.blend")
    S["kept"] = (MP().placement(bpy.context.scene), MP().state(bpy.context.scene).fade)
    bpy.ops.wm.save_as_mainfile(filepath=S["blend"])
    os.remove(S["dxf"])                                    # (the plan must come from inside the project now)
    bpy.ops.wm.open_mainfile(filepath=S["blend"])
    return 2.0


@step
def s_reopened():
    sc = bpy.context.scene
    p = MP().state(sc)
    place, fade = S["kept"]
    ob = MP().plan_object(sc)
    check("after save and reopen the plan is there, packed, with its choices", ob is not None and p.kind == "DXF"
          and p.image is not None and p.image.packed_file is not None and abs(p.fade - fade) < 1e-6
          and abs(p.x - place.x) < 1e-4 and p.in_picture and len(MP().floor_lines(sc)) > 10,
          f"{ob} {p.kind} {p.fade}")
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True)
    return 0.5


@step
def s_reopened2():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    w = mwin()
    check("the window opens again at the size it had", abs(w.width - S["size"][0]) <= 10
          and abs(w.height - S["size"][1]) <= 10, ((w.width, w.height), S["size"]))
    with ov():
        r = bpy.ops.fresing.plan_remove("EXEC_DEFAULT", True)
    check("Remove takes the plan away", r == {"FINISHED"} and not MP().has_plan(bpy.context.scene))
    return 0.5


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_maker.json"), "w"), indent=1, default=str)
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
