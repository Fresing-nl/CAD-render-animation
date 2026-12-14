"""Real-app test, Shape a screen (task 0579c): a screen on the door panel of test_decals_r (1200 x 800 mm, 10 screw
holes), seen from above. Shape is started as its button starts it: the mouse on the top-right corner lights it up, a
drag pulls it in (the shape kept, the opposite corner stays), Ctrl+Z inside Shape takes that one drag back and
Ctrl+Shift+Z brings it again; a Shift drag gives a free shape ("Own"); Esc while dragging puts that drag back; a drag
far out stops at the face's border and never covers a hole; the middle moves it; F fits it again; Enter: done.

The events in the 3D view are real mouse and key events of the running operator.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_screen_shape.py
Screenshots and ui_test_screen_shape.log go to $UITEST_OUT (default ~/fresing_ui_test_screen_shape).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "screenshape",
    "checks": 13,
    "run": "app",
    "about": ('Real app: Shape a screen – a corner dragged (shape kept), Ctrl+Z / Ctrl+Shift+Z inside Shape, Shift = '
              'free, Esc puts a drag back, never off the face or over a hole, the middle, F, Enter '
              '(ui_test_screen_shape.py)'),
}

import math
import os
import subprocess
import time
import traceback

import bpy
import numpy as np
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_screen_shape"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_decals_r.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_screen_shape.log"), "w")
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


def screens():
    return mod("blender.screens")


def core():
    return mod("core.screens")


def item():
    return screens().find(S["key"])[1]


def rect():
    return core().Rect(*tuple(item().rect))


def shape_mod():
    return mod("blender.ops_screen_shape")


def handle_px(k):
    """Window pixel of handle k of the screen."""
    part = bpy.data.objects[S["part"]]
    w = shape_mod().face_to_world(item(), part, [core().handle_points(rect())[k]])[0]
    return pixel(w)


def on_face():
    outer, holes = S["outline"]
    return core().rect_in(rect(), outer, holes)


def key(type_, xy, **kw):
    ev(type_, "PRESS", xy, **kw)
    ev(type_, "RELEASE", xy, **kw)


def drag_path(a, b, n=6, **kw):
    for k in range(1, n + 1):
        ev("MOUSEMOVE", "NOTHING", (int(a[0] + (b[0] - a[0]) * k / n), int(a[1] + (b[1] - a[1]) * k / n)), **kw)


def flat_face(ob):
    """(face, middle) of the CAD face of ``ob`` facing +z that lies highest."""
    decals, faces = mod("blender.decals"), mod("blender.faces")
    me = decals.cad_mesh(ob)
    best = None
    for f in range(len(faces.face_starts(me)) - 1):
        pos, _n = decals.face_triangles(me, f)
        if not len(pos) or decals.wraps_round(ob, f):
            continue
        tn = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
        area = np.linalg.norm(tn, axis=1)
        if area.sum() <= 0 or (tn.sum(axis=0) / area.sum())[2] < 0.999:
            continue
        mid = (pos.mean(axis=1) * area[:, None]).sum(axis=0) / area.sum()
        if best is None or mid[2] > best[1][2] + 1e-9:
            best = (f, mid)
    return best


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
    build = mod("blender.build")
    door = next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL")
    face, mid = flat_face(door)
    it = screens().add(door, face, tuple(mid), (0, 0, 1))
    S["key"], S["part"] = it.key, door.name
    S["outline"] = shape_mod().outline(it)
    S["fit"] = rect()
    check("a screen on the door panel, fitted clear of its 10 holes",
          len(S["outline"][1]) == 10 and on_face(), f"{len(S['outline'][1])} holes")
    mods = mod("blender.ops_screens")
    mods.set_picked(it.key)
    win, area, region = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = Quaternion((1, 0, 0, 0))                           # from above, y up
    c = door.matrix_world @ Vector(tuple(mid))
    r3d.view_location = c
    r3d.view_distance = 2.2
    mod("blender.panels").open_to("FRESING_PT_screens")
    with override():
        bpy.ops.ed.undo_push(message="Add screen")                       # (as its button would have pushed it)
    wiggle()
    return 1.0


@step
def s_shape_start():
    win, area, _region = ui()
    side = next(r for r in area.regions if r.type == "UI")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side, scene=win.scene):
        r = bpy.ops.fresing.screen_shape("INVOKE_DEFAULT", key=S["key"])     # as its button in the side panel
    check("Shape starts (pressed in the side panel)", r == {"RUNNING_MODAL"}, str(r))
    S["xy"] = handle_px(2)
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    return 0.5


@step
def s_hover():
    hot = shape_mod()._DRAW["hot"]
    check("the mouse on the top-right corner: it lights up", hot == 2, str(hot))
    shot("shape_handles")
    S["before"] = rect()
    ev("LEFTMOUSE", "PRESS", S["xy"])
    x, y = S["xy"]
    S["to"] = (x - 120, y - 40)
    drag_path(S["xy"], S["to"])
    return 0.5


@step
def s_release():
    ev("LEFTMOUSE", "RELEASE", S["to"])
    return 0.5


@step
def s_dragged():
    r, b = rect(), S["before"]
    kept = abs(r.w / r.h - b.w / b.h) < 1e-4 * (b.w / b.h)
    check("a corner pulled in: smaller, its shape kept, the opposite corner stays",
          r.w < b.w - 0.05 and kept and abs(r.x0 - b.x0) < 1e-6 and abs(r.y0 - b.y0) < 1e-6,
          f"{r.w * 1000:.0f} x {r.h * 1000:.0f} mm")
    S["dragged"] = r
    key("Z", S["to"], ctrl=True)
    return 1.0


@step
def s_undone():
    r, b = rect(), S["before"]
    check("Ctrl+Z inside Shape: that one drag back", abs(r.w - b.w) < 1e-6, f"{r.w * 1000:.0f} mm")
    key("Z", S["to"], ctrl=True, shift=True)
    return 1.0


@step
def s_redone():
    r, d = rect(), S["dragged"]
    check("Ctrl+Shift+Z: the drag again", abs(r.w - d.w) < 1e-6, f"{r.w * 1000:.0f} mm")
    check("… and Shape still runs", shape_mod().shaping() == S["key"])
    S["xy"] = handle_px(2)
    S["before"] = rect()
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    ev("LEFTMOUSE", "PRESS", S["xy"], shift=True)
    S["to"] = (S["xy"][0] - 60, S["xy"][1] + 50)
    drag_path(S["xy"], S["to"], shift=True)
    return 0.5


@step
def s_shift_release():
    ev("LEFTMOUSE", "RELEASE", S["to"], shift=True)
    return 0.5


@step
def s_shift():
    r, b = rect(), S["before"]
    check("Shift: a free shape – the screen's Shape is Own",
          abs(r.w / r.h - b.w / b.h) > 0.05 and item().shape == "OWN", f"{r.w * 1000:.0f} x {r.h * 1000:.0f} mm")
    S["before"] = r
    S["xy"] = handle_px(0)
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["to"] = (S["xy"][0] + 80, S["xy"][1] + 30)
    drag_path(S["xy"], S["to"])
    return 0.5


@step
def s_esc():
    moved = abs(rect().x0 - S["before"].x0) > 1e-4
    key("ESC", S["to"])
    S["esc_moved"] = moved
    return 0.5


@step
def s_after_esc():
    r, b = rect(), S["before"]
    check("Esc while dragging: that drag back", S["esc_moved"] and abs(r.x0 - b.x0) < 1e-6 and abs(r.w - b.w) < 1e-6)
    ev("LEFTMOUSE", "RELEASE", S["to"])
    S["xy"] = handle_px(2)
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    ev("LEFTMOUSE", "PRESS", S["xy"], shift=True)
    win, area, region = ui()
    S["to"] = (region.x + region.width - 5, region.y + region.height - 5)
    drag_path(S["xy"], S["to"], n=12, shift=True)
    return 0.5


@step
def s_far():
    ev("LEFTMOUSE", "RELEASE", S["to"], shift=True)
    return 0.5


@step
def s_far_after():
    r = rect()
    b = S["before"]
    check("a corner dragged far out: it stops at the face's border, clear of every hole, never smaller",
          on_face() and r.w >= b.w - 1e-6 and r.h >= b.h - 1e-6,
          f"{r.w * 1000:.0f} x {r.h * 1000:.0f} mm")
    shot("shape_far")
    S["before"] = r
    S["xy"] = handle_px(8)
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    ev("LEFTMOUSE", "PRESS", S["xy"])
    S["to"] = (S["xy"][0] - 40, S["xy"][1] - 40)
    drag_path(S["xy"], S["to"])
    ev("LEFTMOUSE", "RELEASE", S["to"])
    return 0.5


@step
def s_moved():
    r, b = rect(), S["before"]
    check("the middle moves the screen, same size, still on the face",
          abs(r.w - b.w) < 1e-6 and abs(r.h - b.h) < 1e-6 and (abs(r.x0 - b.x0) > 1e-4 or abs(r.y0 - b.y0) > 1e-4)
          and on_face())
    key("F", S["to"])
    return 0.5


@step
def s_fit():
    r, want = rect(), screens().fit_rect(item())
    check("F: fitted again in its own shape, as large as fits (the face's margin kept)",
          on_face() and want is not None and abs(r.w - want.w) < 1e-6 and abs(r.x0 - want.x0) < 1e-6
          and item().shape == "OWN", f"{r.w * 1000:.0f} x {r.h * 1000:.0f} mm")
    key("RET", S["to"])
    return 0.5


@step
def s_enter():
    check("Enter: done, the handles gone", shape_mod().shaping() == "")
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
