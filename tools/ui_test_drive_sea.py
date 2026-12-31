"""Real-app test, task 0843b: a ship driven with the keys and along a drawn line.

The workboat test model on the open sea: "Drive it yourself…" makes her a vessel (an undo step of its own), the arrow keys sail her,
Enter keeps the take, Ctrl+Z and redo go through both steps, Esc changes nothing; a line drawn on the water is her way in the film.

    ~/venv/bin/python tools/ci_real_app.py --only drive_sea --blender <blender> --wheels <linux wheels dir> --out <dir>"""

META = {
    "key": "drive_sea",
    "checks": 19,
    "run": "app",
    "about": ("Real app: a ship driven with the arrow keys, kept, undone and redone, thrown away with Esc; a line drawn on the water "
              "becomes her way in the film (ui_test_drive_sea.py)"),
}

import importlib
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_drive_sea"))
HERE = os.path.dirname(os.path.abspath(__file__))
BARGE = os.path.join(HERE, "..", "tests", "data", "test_thrusters.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_drive_sea.log"), "w", encoding="utf-8")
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


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def DR():
    return mod("blender.drive")


def V():
    return mod("blender.drive_view")


def root():
    return mod("blender.build").model_roots(scene())[0]


def at(ob):
    """Where Blender has it (just after an undo the part's own number is still nothing)."""
    return tuple(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation)


def far(a, b):
    return math.dist(a, b)


def ev(t, value, xy, **kw):
    win = view()[0]
    kw = {k: int(v) if k == "x" or k == "y" else v for k, v in kw.items()}
    win.event_simulate(type=t, value=value, x=int(xy[0]), y=int(xy[1]), **kw)


def key(t, char="", xy=None, **kw):
    xy = xy or S["xy"]
    if char:
        ev(t, "PRESS", xy, unicode=char, **kw)
    else:
        ev(t, "PRESS", xy, **kw)
    ev(t, "RELEASE", xy, **kw)


def move(xy):
    S["xy"] = xy
    ev("MOUSEMOVE", "NOTHING", xy)


def px(p):
    """The window pixel of a world point."""
    from bpy_extras import view3d_utils
    from mathutils import Vector
    _w, _a, region = view()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + co.x), int(region.y + co.y)


def select(*obs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0] if obs else None


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def path(a, b, n=8):
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready):
    return ui_wait.more(what, ready)


def undo():
    key("Z", "z", ctrl=True)


def LV():
    return mod("blender.drive_live")


def OPS():
    return mod("blender.ops_drive_live")


def item():
    return DR().active(scene())


def live():
    return LV().RUN["live"]


def r3d():
    return view()[2].data


def seen():
    r = r3d()
    return (*r.view_location, *r.view_rotation, r.view_distance, r.view_perspective)


def same_view(a, b):
    return a[-1] == b[-1] and all(abs(p - q) < 1e-4 for p, q in zip(a[:-1], b[:-1]))


def start(**kw):
    win, area, _r = view()
    side = next(r for r in area.regions if r.type == "UI")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        return bpy.ops.fresing.drive_live("INVOKE_DEFAULT", **kw)


def down(t):
    ev(t, "PRESS", S["xy"])


def up(t):
    ev(t, "RELEASE", S["xy"])


def SEA():
    return mod("blender.drive_sea")


def ships():
    return [sh.name for sh in scene().fresing.vessel.ships]


def click(xy):
    move(xy)
    ev("LEFTMOUSE", "PRESS", xy)
    ev("LEFTMOUSE", "RELEASE", xy)


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, _area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_setup():
    ev("ESC", "RELEASE", S["xy"])
    with override():
        bpy.ops.fresing.import_step(filepath=BARGE, quality="draft")
    return 2.0


@step
def s_scene():
    from mathutils import Euler
    sc = scene()
    if not sc.fresing.model_count:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    sc.fresing.water_level = 5.15
    sc.fresing.background = "SEA"
    mod("blender.panels").open_to("FRESING_PT_drive")
    r3 = r3d()
    r3.view_perspective = "PERSP"
    r3.view_location = (40.0, 10.0, 0.0)
    r3.view_rotation = Euler((math.radians(50), 0.0, math.radians(-25))).to_quaternion()
    r3.view_distance = 160.0
    select(root())
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    move(S["xy"])
    S["at"], S["seen"] = at(root()), seen()
    return 1.5


@step
def s_start():
    check("she is no vessel yet", ships() == [])
    log("start", start(kind="vessel", preset="Harbour tug"))
    return 0.6


@step
def s_started():
    if later("it runs", lambda: live() is not None):
        return "again"
    check("driven as a vessel she is one", len(ships()) == 1 and live() is not None, str(ships()))
    check("nothing jumps before the first key", far(at(root()), S["at"]) < 0.7, f"{far(at(root()), S['at']):.2f} m")
    grab("1_waiting.png")
    down("UP_ARROW")
    return 0.6


@step
def s_going():
    if later("she makes way", lambda: live().speed > 2.0):
        return "again"
    down("LEFT_ARROW")
    return 3.0


@step
def s_steer():
    grab("2_driving.png")
    up("LEFT_ARROW")
    up("UP_ARROW")
    s = live().rec.state
    check("she makes way and turns to port", live().speed > 2.0 and s.r > 0.0, f"{live().speed:.1f} m/s, {s.r:.3f} rad/s")
    check("the model goes with her", far(at(root()), S["at"]) > 5.0, f"{far(at(root()), S['at']):.1f} m")
    check("the view went along", far(r3d().view_location, S["seen"][:3]) > 5.0)
    check("knots on the screen", "knots" in live().head()[0], live().head()[0])
    key("RET")
    return 1.0


@step
def s_kept():
    if later("it is kept", lambda: live() is None and item() is not None):
        return "again"
    check("Enter keeps a take", item() is not None and len(item().takes) == 1 and DR().read(item()).kind == "vessel")
    check("she lies where she lay", far(at(root()), S["at"]) < 0.7, f"{far(at(root()), S['at']):.2f} m")
    check("the view is back", same_view(seen(), S["seen"]))
    undo()
    return 1.0


@step
def s_undone():
    check("one Ctrl+Z takes the drive away, she stays a vessel", len(scene().fresing.drives) == 0 and len(ships()) == 1,
          f"{len(scene().fresing.drives)} drives, {ships()}")
    undo()
    return 1.0


@step
def s_undone_twice():
    check("a second one and she is a model again", ships() == [], str(ships()))
    check("… lying where she lay", far(at(root()), S["at"]) < 0.7, f"{far(at(root()), S['at']):.2f} m")
    key("Z", "Z", ctrl=True, shift=True)
    return 1.0


@step
def s_redone():
    key("Z", "Z", ctrl=True, shift=True)
    return 1.0


@step
def s_redone_twice():
    check("redone twice the drive is back", len(scene().fresing.drives) == 1 and len(ships()) == 1)
    select(root())
    S["data"] = item().data
    log("again", start())
    return 0.6


@step
def s_esc_live():
    if later("it runs again", lambda: live() is not None):
        return "again"
    down("UP_ARROW")
    return 2.5


@step
def s_esc_live_2():
    up("UP_ARROW")
    key("ESC")
    return 1.0


@step
def s_esc_done():
    check("Esc: nothing changed, she lies where she lay", live() is None and item().data == S["data"] and far(at(root()), S["at"]) < 0.7,
          f"{far(at(root()), S['at']):.2f} m")
    win, area, _r = view()
    side = next(r for r in area.regions if r.type == "UI")
    select(root())
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        log("draw", bpy.ops.fresing.drive_draw("INVOKE_DEFAULT", True))
    return 0.6


@step
def s_draw():
    if later("the drawing tool runs", lambda: V().STATE["tool"] is not None):
        return "again"
    click(px((75.0, 10.0, 0.0)))
    return 0.6


@step
def s_draw_2():
    click(px((95.0, 45.0, 0.0)))
    return 0.6


@step
def s_draw_3():
    tool = V().STATE["tool"]
    check("the clicks lie on the water", len(tool.clicks) == 2 and all(abs(p[2]) < 0.05 for p in tool.clicks), str(tool.clicks))
    grab("3_drawing.png")
    key("RET")
    return 1.0


@step
def s_drawn():
    if later("the path is there", lambda: len(scene().fresing.drives) == 2):
        return "again"
    check("a line drawn for her drives as a vessel", DR().read(item()).kind == "vessel", item().name)
    log(DR().summary(scene(), item()))
    with override():
        bpy.ops.fresing.drive_add_step("EXEC_DEFAULT", True)
    an = mod("blender.animation")
    info = an.bake(scene(), an.active(scene()))
    log("built", info["frames"], info["warnings"])
    n = info["frames"]
    scene().frame_set(n)
    S["end"], S["n"] = at(root()), n
    with override():
        bpy.ops.ed.undo_push(message="Built")
    return 1.5


@step
def s_built():
    grab("4_film_end.png")
    check("at the film's end she lies at the end of her line", far(S["end"], S["at"]) > 40.0, f"{far(S['end'], S['at']):.0f} m")
    undo()
    return 1.5


@step
def s_built_undone():
    check("Ctrl+Z after Build", not scene().fresing.anim_baked and far(at(root()), S["at"]) < 0.7,
          f"'{scene().fresing.anim_baked}', {far(at(root()), S['at']):.2f} m")
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
    if r == "again":
        return 0.08
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
