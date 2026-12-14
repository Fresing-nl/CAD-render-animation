"""Real-app test, the camera path as a curve (task 0528): the test crane with a built animation whose camera flies a
path round it (``tour.camera_curve``). Edit in the view is started as its button starts it: the mouse moves onto a
white dot (it lights up), a press and a drag move the point, the release puts it down – the built camera follows at
once (no Build) – and Enter finishes. Undo takes the edit back, redo brings it again. Then a press on the line adds a
point, X over it removes it, Esc puts the path back as it was.

The events in the 3D view are real mouse and key events of the running operator.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_camera_curve.py
Screenshots and ui_test_camera_curve.log go to $UITEST_OUT (default ~/fresing_ui_test_camera_curve).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "cameracurve",
    "checks": 16,
    "run": "app",
    "about": ("Real app: the camera path as a curve – Edit in the view on the crane's built flight: a dot dragged, the "
              'camera follows without a Build, Enter, undo / redo; a press on the line adds a point, X removes it, Esc '
              'puts the path back (ui_test_camera_curve.py)'),
}

import os
import subprocess
import time
import traceback

import bpy
import numpy as np
from bpy_extras import view3d_utils
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_camera_curve"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_camera_curve.log"), "w")
RESULTS = []
MM = 0.001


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
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def ev(type_, value, xy, **kw):
    bpy.context.window_manager.windows[0].event_simulate(type=type_, value=value, x=xy[0], y=xy[1], **kw)


def wiggle():
    win, area, region = ui()
    ev("MOUSEMOVE", "NOTHING", (region.x + 300 + int(time.time()) % 7, region.y + 300))


def pixel(point):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(point))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def anim():
    return bpy.context.scene.fresing.animations[S["anim"]]


def fly():
    a = anim()
    return next(b for b in a.blocks if b.kind == "CAMERA" and b.camera_mode == "PATH")


def points():
    return [tuple(p.co) for p in fly().path_points]


def miss(p):
    """How close the built camera's flight comes to ``p`` (m)."""
    sc = bpy.context.scene
    tour = mod("blender.tour")
    cam = sc.camera
    keep = sc.frame_current
    track = []
    for f in range(1, mod("blender.animation").frame_of(anim(), tour.PATH_END) + 1):
        sc.frame_set(f)
        track.append(tuple(cam.matrix_world.translation))
    sc.frame_set(keep)
    return tour._to_line(track, p)


def hot():
    return mod("blender.ops_camera_path")._DRAW["hot"]


STEPS = []
S = {}


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region = ui()
    ev("ESC", "PRESS", (region.x + 300, region.y + 300))
    ev("ESC", "RELEASE", (region.x + 300, region.y + 300))
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        log("import", bpy.ops.fresing.import_step(filepath=MODEL, quality="draft"))
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    bpy.context.preferences.system.use_region_overlap = False
    tour, animation = mod("blender.tour"), mod("blender.animation")
    tour._boom_joint(sc)
    s = sc.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = tour.CURVE_ANIM, 0.0, "25"
    s.animations_index = len(s.animations) - 1
    S["anim"] = a.name
    tour.camera_curve(sc, a)
    info = animation.bake(sc, a)
    check("the animation builds", not info["warnings"], "; ".join(info["warnings"][:2]))
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    pts = np.array(points())
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = (1.0, 0.0, 0.0, 0.0)                               # from the top
    r3d.view_location = Vector(pts.mean(axis=0).tolist())
    r3d.view_distance = float(np.ptp(pts[:, :2], axis=0).max()) * 1.8 + 1.0
    mod("blender.panels").open_to("FRESING_PT_animation")
    with override():
        bpy.ops.ed.undo_push(message="Set up the camera curve")           # (as the buttons would have pushed it)
    wiggle()
    return 1.0


@step
def s_edit_start():
    with override():
        r = bpy.ops.fresing.path_edit("INVOKE_DEFAULT", True)
    check("Edit in the view starts", r == {"RUNNING_MODAL"}, str(r))
    S["before"] = points()
    S["xy"] = pixel(S["before"][1])
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    return 0.5


@step
def s_press():
    h = hot()
    check("the mouse on the middle dot: it is under the mouse", h is not None and h[0] == "dot" and h[1] == 1, str(h))
    ev("LEFTMOUSE", "PRESS", S["xy"])
    return 0.5


@step
def s_drag():
    x, y = S["xy"]
    for k in range(1, 6):                                   # dragged 120 px to the right
        ev("MOUSEMOVE", "NOTHING", (x + 24 * k, y))
    S["to"] = (x + 120, y)
    return 0.5


@step
def s_release():
    ev("LEFTMOUSE", "RELEASE", S["to"])
    return 0.5


@step
def s_after_drag():
    sc = bpy.context.scene
    now = points()[1]
    moved = float(np.linalg.norm(np.subtract(now, S["before"][1])))
    S["moved"] = now
    check("dragged: the point went with the mouse", moved > 0.2, f"{moved * 1000:.0f} mm")
    check("… the others stayed", points()[0] == S["before"][0] and points()[2] == S["before"][2])
    check("… the animation is still built (no Build needed)", sc.fresing.anim_baked == S["anim"]
          and not sc.get(mod("blender.animation").STALE))
    m = miss(now)
    check("… and the camera flies through the moved point at once", m < 0.02, f"{m * 1000:.1f} mm")
    shot("camera_curve_dragged")
    ev("RET", "PRESS", S["to"])
    ev("RET", "RELEASE", S["to"])
    return 0.5


@step
def s_after_enter():
    check("Enter: done, the point stays", points()[1] == S["moved"] and mod("blender.ops_camera_path")._DRAW["where"]
          is None)
    with override():
        bpy.ops.ed.undo()
    return 1.0


@step
def s_undo():
    check("undo takes the drag back", np.allclose(points()[1], S["before"][1], atol=1e-6), str(points()[1]))
    with override():
        bpy.ops.ed.redo()
    return 1.0


@step
def s_redo():
    check("redo brings it again", np.allclose(points()[1], S["moved"], atol=1e-6), str(points()[1]))
    with override():
        r = bpy.ops.fresing.path_edit("INVOKE_DEFAULT", True)
    S["snap"] = points()
    line = mod("blender.camera_path").line_points(fly())
    S["on"] = tuple(line[12])                              # halfway between the first two points
    S["lxy"] = pixel(S["on"])
    ev("MOUSEMOVE", "NOTHING", S["lxy"])
    return 0.5


@step
def s_line():
    h = hot()
    check("the mouse on the line: it is under the mouse", h is not None and h[0] == "line", str(h))
    ev("LEFTMOUSE", "PRESS", S["lxy"])
    return 0.5


@step
def s_added():
    check("a press on the line adds a point there", len(points()) == 4, str(len(points())))
    ev("LEFTMOUSE", "RELEASE", S["lxy"])
    ev("MOUSEMOVE", "NOTHING", S["lxy"])
    return 0.5


@step
def s_remove():
    h = hot()
    check("the new point is under the mouse", h is not None and h[0] == "dot" and h[1] == 1, str(h))
    ev("X", "PRESS", S["lxy"])
    ev("X", "RELEASE", S["lxy"])
    return 0.5


@step
def s_esc():
    check("X over the dot removes it", len(points()) == 3, str(len(points())))
    camera_path = mod("blender.camera_path")
    camera_path.move_point(bpy.context.scene, fly(), 0, tuple(np.add(points()[0], (0.0, 0.0, 0.5))))
    ev("ESC", "PRESS", S["lxy"])
    ev("ESC", "RELEASE", S["lxy"])
    return 0.5


@step
def s_after_esc():
    check("Esc: the path as it was", points() == S["snap"], str(points()))
    m = miss(S["snap"][0])
    check("… and the camera with it", m < 0.02, f"{m * 1000:.1f} mm")
    bpy.context.preferences.system.use_region_overlap = True
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_w = [0.0]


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
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
