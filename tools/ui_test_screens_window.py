"""Real-app test, the Screens window (task 0579b2): Fresing > Screens… opens a function window that lists every screen
by its part; a click on a screen picks it (nothing in the project changes, no undo step); the picked screen's picture
is made after the click has drawn and shows the frame the screen shows then – made again once a new frame stands
still; View puts the main 3D view straight in front of the screen (also from a camera view); the Client view keeps the
window, the pick and View and greys the settings; Esc over the window closes it. Task 0579d: "When" lists the picked
screen's Screen steps – a real click on a step's time moves the playhead to its frame and picks it, a real click on
"Add a step at m:ss" adds one at the playhead (screens_window_when.png = the guide's picture).

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x2600x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_screens_window.py
Screenshots and ui_test_screens_window.log go to $UITEST_OUT (default ~/fresing_ui_test_screens_window).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "screens_window",
    "checks": 34,
    "run": "app",
    "about": ("Real app: the Screens window – Fresing > Screens… lists the screens by part, a pick changes nothing in "
              "the project, the picked screen's picture follows the frame (once it stands still), View puts the 3D view "
              "in front of the screen (also from a camera view), the Client view keeps View only, Esc closes it; "
              "When: a click on a step's time jumps there, Add a step at m:ss adds one "
              "(ui_test_screens_window.py)"),
}

import os
import re
import subprocess
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import form_shots  # noqa: E402

ROOT = os.path.dirname(HERE)
MODEL = os.path.join(ROOT, "tests", "data", "test_decals_a.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")      # 300 frames, 25 fps, a frame code
WIN = "fresing.screens_window"
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_screens_window"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_screens_window.log"), "w")
RESULTS = []
S = {}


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
    import importlib
    return importlib.import_module(pkg() + ("." + name if name else ""))


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override(win=None):
    if win is None:
        win, area, region = view()
    else:
        area, region = form_shots.page(win)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def wins():
    return mod("blender.form_window").windows(WIN)


def page():
    return mod("blender.ui_screens_window").PAGE


def iw():
    return mod("blender.item_window")


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=20.0):
    def fn():
        if "t_wait" not in S:
            S["t_wait"] = time.time()
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.5
        redraw()
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


def eye_error():
    """How far the main view's eye is from the picked screen's normal at the view's distance (m)."""
    from mathutils import Vector
    _w, area, _r = view()
    rv3d = area.spaces.active.region_3d
    W = mod("blender.ui_screens_window")
    part, it = W.item_of(iw().picked(page()))
    c, n, _up, _w2, _h = W.screen_frame(it, part)
    eye = rv3d.view_location + rv3d.view_rotation @ Vector((0, 0, rv3d.view_distance))
    return (eye - (c + n * rv3d.view_distance)).length, (rv3d.view_location - c).length


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    p = mod("blender.prefs").get()
    S["was"] = {"window_places": p.window_places}
    p.window_places = ""
    mod("blender.ops_make").forget_places()
    bpy.context.preferences.system.use_region_overlap = False
    return 1.5


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        r = bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    check("the decal test panel's import starts", r in ({"FINISHED"}, {"RUNNING_MODAL"}), str(r))
    return 0.5


def _panel_there():
    build = mod("blender.build")
    return any(o.get(build.PROP_NAME) == "PANEL" for o in build.iter_parts(bpy.context.scene))


wait_until("… and the panel is there", _panel_there, 60)


@step
def s_screens():
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 25, 1.0
    screens = mod("blender.screens")
    build = mod("blender.build")
    panel = sorted((o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "PANEL"),
                   key=lambda o: o[build.PROP_UID])[0]
    a = screens.add(panel, 5, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    b = screens.add(panel, 5, (0.2, 0.15, 0.01), (0, 0, 1), only_copy=True)
    b.name = "Second screen"
    S["a"], S["b"] = a.key, b.key
    bpy.ops.ed.undo_push(message="Ready")
    check("two screens on the panel", screens.count(scene) == 2)
    return 0.5


@step
def s_open():
    with override():
        r = bpy.ops.fresing.screens_window("INVOKE_DEFAULT")
    check("Fresing > Screens… opens (its window is on its way)", r == {"FINISHED"}, str(r))
    menu = mod("blender.ui_topbar")
    import inspect
    check("… it is in the Fresing menu", "fresing.screens_window" in inspect.getsource(menu.TOPBAR_MT_fresing.draw))
    return 0.5


wait_until("the Screens window opens", lambda: form_shots.ready_one(wins()))


@step
def s_rows():
    rows = iw().rows(bpy.context.scene, page())
    check("it lists both screens under their part", [r.group for r in rows] == ["PANEL · 2 screens"] * 2,
          str([(r.group, r.label, r.note) for r in rows]))
    check("the first screen is the picked one", iw().picked(page()).key == rows[0].key)
    S["dirty"] = bpy.data.is_dirty
    S["selected"] = sorted(o.name for o in bpy.context.selected_objects)
    S["camera"] = bpy.context.scene.camera
    with override(wins()[0]):
        r = bpy.ops.fresing.screen_pick("EXEC_DEFAULT", True, key=S["b"])
    check("a click on the second screen picks it", r == {"FINISHED"} and iw().picked_key(page()) == S["b"], str(r))
    return 0.2


wait_until("its picture is made after the click has drawn",
           lambda: iw()._PIC.get(page().id, {}).get("row") == S["b"] and iw()._PIC[page().id].get("icon"), 5)


@step
def s_nothing_changed():
    check("the pick selected nothing and left the camera", sorted(o.name for o in bpy.context.selected_objects)
          == S["selected"] and bpy.context.scene.camera is S["camera"])
    cls = bpy.types.FRESING_OT_screen_pick
    check("… and it is no undo step (nothing to undo)", "UNDO" not in cls.bl_options and "INTERNAL" in cls.bl_options
          and bpy.data.is_dirty == S["dirty"], f"dirty {S['dirty']} -> {bpy.data.is_dirty}")
    with override(wins()[0]):
        bpy.ops.fresing.screen_pick("EXEC_DEFAULT", True, key=S["a"])
    return 1.0


wait_until("the first screen's picture", lambda: iw()._PIC.get(page().id, {}).get("row") == S["a"], 5)


@step
def s_frame():
    p = iw()._PIC[page().id]
    S["made"] = p.get("made")
    bpy.context.scene.frame_set(40)
    S["t_frame"] = time.perf_counter()
    return 0.15


@step
def s_frame_waits():
    p = iw()._PIC[page().id]
    check("a new frame: no picture while it has not stood still yet", p.get("f") != 40 and p.get("made") == S["made"],
          f"{time.perf_counter() - S['t_frame']:.2f} s, picture of frame {p.get('f')}")
    return 0.05


def _frame_40():
    p = iw()._PIC[page().id]
    W = mod("blender.ui_screens_window")
    row = iw().picked(page())
    return p.get("f") == 40 and p.get("made") == W.picture_key(bpy.context.scene, row, 40)


wait_until("… once it stood still the picture shows that frame", _frame_40, 5)


@step
def s_frame_code():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from make_test_video import read_code
    W = mod("blender.ui_screens_window")
    screens = mod("blender.screens")
    part, it = W.item_of(iw().picked(page()))
    big = W.screen_picture(bpy.context.scene, it, 40, 1280)
    x0, y0, x1, y1 = it.rect
    a = (x1 - x0) / (y1 - y0)
    w, h = 1280, round(1280 / a)
    y = (1280 - h) // 2
    got = read_code(big[y:y + h, :w, :3])
    want = screens.shows(bpy.context.scene, it, 40).video_frame
    check("the picture's frame code is what the screen shows at that frame", got == want, f"{got} / {want}")
    path = shot("01_window")
    form_shots.crop(path, wins()[0], os.path.join(OUT, "screens_window.png"))
    return 0.5


# ---------------------------------------------------------------------------------------------- task 0579d: "When"
def _region_shot(name):
    """The window's page as a picture (top-left origin), uncropped below."""
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", name)      # (a ':' in a file name fails the artifact upload on GitHub)
    path = shot("_" + name)
    dst = os.path.join(OUT, "_" + name + "_page.png")
    form_shots.crop(path, wins()[0], dst, trim=False)
    return dst


def _diff_box(a, b):
    """(cx, cy) in page pixels (top-left origin) of what differs between two page pictures, or None."""
    got = subprocess.run(["convert", a, b, "-compose", "difference", "-composite", "-colorspace", "gray",
                          "-threshold", "8%", "-format", "%@", "info:"], capture_output=True, text=True).stdout.strip()
    try:
        wh, x, y = got.split("+")
        w, h = (int(v) for v in wh.split("x"))
        x, y = int(x), int(y)
    except ValueError:
        return None
    if w <= 1 or h <= 1 or h > 80:                       # (one button: a row high at most)
        return None
    return x + w // 2, y + h // 2, (w, h)


def find_and_click(mark, name):
    """Real clicks on a button of "When": it is found by drawing it red (ops_screen_steps.MARK) and comparing."""
    @step
    def plain():
        redraw()
        S["plain"] = _region_shot(name + "_plain")
        mod("blender.ops_screen_steps").MARK[0] = mark
        redraw()
        return 0.6

    @step
    def marked():
        S["marked"] = _region_shot(name + "_marked")
        mod("blender.ops_screen_steps").MARK[0] = None
        redraw()
        got = _diff_box(S["plain"], S["marked"])
        check(f"the button '{name}' is found in the window", got is not None, str(got))
        S["pt"] = None
        if got is not None:
            _area, reg = form_shots.page(wins()[0])
            S["pt"] = (reg.x + got[0], reg.y + reg.height - got[1])
            tx, ty = form_shots.title_point(wins()[0])       # (the first click into the window may only focus it)
            w = wins()[0]
            w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=tx, y=ty)
            w.event_simulate(type="LEFTMOUSE", value="PRESS", x=tx, y=ty)
            w.event_simulate(type="LEFTMOUSE", value="RELEASE", x=tx, y=ty)
        return 0.5

    @step
    def press():
        if S.get("pt") is not None and wins():
            x, y = S["pt"]
            w = wins()[0]
            w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
            w.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
            w.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
        return 0.8


@step
def s_when_setup():
    scene = bpy.context.scene
    animation = mod("blender.animation")
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = "Demo", "25", 2.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    for start, do, at in ((1.0, "PLAY", 3.0), (2.0, "PAUSE", 0.0)):
        b = a.blocks.add()
        b.kind, b.start_rule, b.start, b.duration = "SCREEN", "AT", start, 0.0
        b.scr_key, b.scr_do, b.scr_at = S["a"], do, at
    animation.bake(scene, a)
    a.blocks_index = 0
    scene.frame_set(1)
    S["anim"] = a.name
    bpy.ops.ed.undo_push(message="Steps")
    with override(wins()[0]):
        bpy.ops.fresing.screen_pick("EXEC_DEFAULT", True, key=S["a"])
    W = mod("blender.ops_screen_steps")
    st = mod("blender.steps.screen").steps_of(scene, a, S["a"])
    check("When: the picked screen's two steps in the built animation", len(st) == 2
          and scene.fresing.anim_baked == "Demo" and not W.OPEN, str([(i, b.start) for i, b in st]))
    redraw()
    return 1.0


find_and_click(1, "0:02")         # the Pause at 2 s is step 1


wait_until("a click on a step's time moves the playhead to its frame and picks it",
           lambda: bpy.context.scene.frame_current == 51
           and bpy.context.scene.fresing.animations["Demo"].blocks_index == 1, 5)


@step
def s_when_open():
    W = mod("blender.ops_screen_steps")
    check("… and opens its settings under its row", W.OPEN.get(S["a"]) == "Demo#1", str(W.OPEN))
    check("… without an undo step of its own", "UNDO" not in bpy.types.FRESING_OT_screen_step_jump.bl_options
          and not hasattr(bpy.types.FRESING_OT_screen_step_jump, "fr_client_view"))
    redraw()
    return 1.0


@step
def s_when_frame():
    bpy.context.scene.frame_set(1 + 3 * 25 + 12)                  # 3.48 s: "Add a step at 0:03.48"
    redraw()
    return 1.0


@step
def s_when_scroll():
    """The window is 900 px tall: "When" ends below it – scroll its page down as a user would (the wheel)."""
    w = wins()[0]
    x, y = form_shots.centre(w)
    w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    for _ in range(25):
        w.event_simulate(type="WHEELDOWNMOUSE", value="PRESS", x=x, y=y)
    redraw()
    return 1.0


@step
def s_when_shot():
    path = shot("04_when")                                        # the guide's picture: scrolled to "When"
    form_shots.crop(path, wins()[0], os.path.join(OUT, "screens_window_when.png"))
    return 0.3


find_and_click("add", "Add a step")


def _added():
    a = bpy.context.scene.fresing.animations["Demo"]
    b = a.blocks[-1]
    return len(a.blocks) == 3 and b.kind == "SCREEN" and b.scr_key == S["a"] and abs(b.start - 3.48) < 1e-6


wait_until("a click on Add a step at m:ss adds a Screen step at the playhead", _added, 5)


@step
def s_when_added():
    a = bpy.context.scene.fresing.animations["Demo"]
    b = a.blocks[-1]
    check("… it goes on with the paused screen, is picked and opened", b.scr_do == "GO_ON" and a.blocks_index == 2
          and mod("blender.ops_screen_steps").OPEN.get(S["a"]) == "Demo#2", f"{b.scr_do} {a.blocks_index}")
    with override(wins()[0]):
        r = bpy.ops.fresing.screen_step_remove("EXEC_DEFAULT", True, anim="Demo", index=2)
    check("Remove takes it out again", r == {"FINISHED"} and len(a.blocks) == 2
          and not mod("blender.ops_screen_steps").OPEN.get(S["a"]), str(r))
    bpy.context.scene.frame_set(40)
    return 0.5


@step
def s_view():
    _w, area, _r = view()
    rv3d = area.spaces.active.region_3d
    rv3d.view_perspective = "PERSP"
    rv3d.view_distance = 25.0
    with override(wins()[0]):
        r = bpy.ops.fresing.screen_view("EXEC_DEFAULT", True, key=S["a"])
    check("View runs from the window", r == {"FINISHED"}, str(r))
    return 0.8


@step
def s_view_check():
    err, off = eye_error()
    check("View: the eye on the screen's normal (0.1 mm)", err < 1e-4 and off < 1e-4, f"{err * 1000:.4f} mm")
    shot("02_view")
    _w, area, _r = view()
    rv3d = area.spaces.active.region_3d
    scene = bpy.context.scene
    if scene.camera is None:
        cam = bpy.data.objects.new("test cam", bpy.data.cameras.new("test cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    rv3d.view_perspective = "CAMERA"
    rv3d.view_distance = 25.0
    return 0.5


@step
def s_view_camera():
    with override(wins()[0]):
        r = bpy.ops.fresing.screen_view("EXEC_DEFAULT", True, key=S["a"])
    return 0.8


@step
def s_view_camera_check():
    _w, area, _r = view()
    rv3d = area.spaces.active.region_3d
    err, _off = eye_error()
    check("View from a camera view: the free view, in front of the screen", rv3d.view_perspective == "PERSP"
          and err < 1e-4, f"{rv3d.view_perspective}, {err * 1000:.4f} mm")
    return 0.3


@step
def s_client():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    return 2.0


@step
def s_client_check():
    W = mod("blender.ui_screens_window")
    check("Client view: the window's settings are read only", W.locked(bpy.context.scene))
    lock = mod("blender.lock")
    check("Client view: the window, the pick and View are allowed",
          all(lock.allowed(x) for x in (WIN, "fresing.screen_pick", "fresing.screen_view")))
    with override():
        r = bpy.ops.fresing.screens_window("INVOKE_DEFAULT")
    check("Client view: Screens… still opens (or comes to the front)", r == {"FINISHED"} and len(wins()) == 1, str(r))
    with override(wins()[0]):
        r1 = bpy.ops.fresing.screen_pick("EXEC_DEFAULT", True, key=S["b"])
        _w, area, _r = view()
        area.spaces.active.region_3d.view_distance = 30.0
        r2 = bpy.ops.fresing.screen_view("EXEC_DEFAULT", True)
    err, _off = eye_error()
    check("Client view: a pick and View work", r1 == r2 == {"FINISHED"} and err < 1e-4, f"{r1} {r2} {err}")
    redraw()
    return 1.0


@step
def s_client_shot():
    path = shot("03_client_view")
    form_shots.crop(path, wins()[0], os.path.join(OUT, "screens_window_client.png"))
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 1.5


@step
def s_esc():
    form_shots.key(wins()[0], "ESC")
    return 0.3


wait_until("Esc over the window closes it", lambda: not wins(), 8)


@step
def s_keep_back():
    """Put things back: the next real-app test in this settings folder starts as before (CLAUDE.md 8)."""
    p = mod("blender.prefs").get()
    for n, v in S.get("was", {}).items():
        setattr(p, n, v)
    mod("blender.ops_make").forget_places()
    bpy.context.preferences.system.use_region_overlap = True
    return 2.5


@step
def s_finish():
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
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
