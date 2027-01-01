"""Real-app test, task 0843c: the ready manoeuvres with real clicks.

The workboat test model on the open sea beside a plain quay: Come alongside… waits for a click in the view, Esc ends it and changes nothing, a click
beside everything says so and waits on, a click on the quay makes her line there; Ctrl+Z and redo; Turn on the spot goes on from there; the wheel over
the dot turns further; a second model is taken in tow with a click.

    ~/venv/bin/python tools/ci_real_app.py --only manoeuvres --blender <blender> --wheels <linux wheels dir> --out <dir>"""

META = {
    "secs": 153, "key": "manoeuvres",
    "checks": 11,
    "run": "app",
    "about": ("Real app: a ready manoeuvre with a click on a quay, thrown away with Esc, undone, redone, a turn after it, its dot turned with the "
              "wheel, the next vessel in tow (ui_test_manoeuvres.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_manoeuvres"))
HERE = os.path.dirname(os.path.abspath(__file__))
BARGE = os.path.join(HERE, "..", "tests", "data", "test_thrusters.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_manoeuvres.log"), "w", encoding="utf-8")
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


def MV():
    return mod("blender.manoeuvres")


def ready(what):
    win, area, _r = view()
    side = next(r for r in area.regions if r.type == "UI")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=side):
        got = bpy.ops.fresing.vessel_click("INVOKE_DEFAULT", True, what=what)
    log("ready", what, got, "waits:", V().STATE["tool"] is not None)
    return got


def pieces():
    it = item()
    return [p.kind for p in DR().read(it).pieces] if it is not None else []


@step
def s_esc_splash():
    _win, _area, region = view()
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    ev("ESC", "PRESS", S["xy"])
    return 0.4


@step
def s_model():
    ev("ESC", "RELEASE", S["xy"])
    with override():
        bpy.ops.fresing.import_step(filepath=BARGE, quality="draft")
    return 2.0


@step
def s_model_two():
    if len(mod("blender.build").model_roots(scene())) < 1:
        return "wait"
    with override():
        bpy.ops.fresing.import_step(filepath=BARGE, quality="draft")
    return 2.0


@step
def s_scene():
    from mathutils import Matrix
    sc = scene()
    if len(mod("blender.build").model_roots(sc)) < 2:
        return "wait"
    mod("blender.workspaces").switch(sc, "All functions")
    mod("blender.panels").open_to("FRESING_PT_drive")
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    rs = mod("blender.build").model_roots(sc)
    rs[1].matrix_world = Matrix.Translation((-90.0, 70.0, 0.0))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -35.0, -4.0), scale=(120.0, 20.0, 14.0))
    bpy.context.object.name, bpy.context.object["fr_prop"] = "Quay", "test"
    sc.fresing.water_level = 5.15                              # (over the hull's lowest point: the water lies at height 0)
    sc.fresing.background = "SEA"
    sc.fresing.sea.type = "CUSTOM"
    S["ship"], S["barge"] = rs[0].name, rs[1].name
    return 2.0


@step
def s_level():
    sc = scene()
    r = r3d()
    from mathutils import Euler
    r.view_perspective = "PERSP"
    r.view_location, r.view_distance = (0.0, 10.0, 0.0), 330.0
    r.view_rotation = Euler((math.radians(48), 0, math.radians(180)), "XYZ").to_quaternion()
    select(sc.objects[S["ship"]])
    bpy.ops.ed.undo_push(message="set up")
    return 1.0


@step
def s_ask():
    S["xy"] = px((0.0, 40.0, 0.0))
    move(S["xy"])
    ready("SIDE")
    return 1.0


@step
def s_esc():
    check("the view waits for a click", V().STATE["tool"] is not None)
    grab("ask.png")
    key("ESC")
    return 1.0


@step
def s_esc_done():
    check("Esc ends it and changes nothing", V().STATE["tool"] is None and not len(DR().items(scene())) and not len(ships()))
    ready("SIDE")
    return 1.0


@step
def s_beside():
    click(px((20.0, 90.0, 0.0)))
    return 1.0


@step
def s_beside_done():
    check("a click on the water only says so and waits on", V().STATE["tool"] is not None and not len(DR().items(scene())))
    click(px((5.0, -28.0, 3.0)))
    return 1.0


@step
def s_alongside():
    if V().STATE["said"] and V().STATE["said"] != S.get("said"):
        S["said"] = V().STATE["said"]
        log("the view says:", S["said"])
    if later("her line", lambda: len(DR().items(scene())) == 1 and V().STATE["tool"] is None):
        return "again"
    sc = scene()
    n = pieces()
    it = item()
    b = MV().M.berths(DR().read(it))
    check("a click on the quay makes her line there", n[-1:] == ["wait"] and len(b) == 1, str(n))
    check("she lies along it", len(b) == 1 and abs(math.sin(b[0].heading)) < 0.01 and -25.0 < b[0].y < -10.0, str(b))
    check("her line runs through nothing", not MV().in_the_way(sc, it))
    grab("alongside.png")
    undo()
    return 1.5


@step
def s_undone():
    if later("undo", lambda: not len(DR().items(scene()))):
        return "again"
    check("Ctrl+Z takes it back", not len(DR().items(scene())))
    key("Z", "Z", ctrl=True, shift=True)
    return 1.5


@step
def s_redone():
    if later("redo", lambda: len(DR().items(scene())) == 1):
        return "again"
    check("redo brings it again", pieces()[-1:] == ["wait"], str(pieces()))
    select(scene().objects[S["ship"]])
    with override():
        bpy.ops.fresing.vessel_turn("EXEC_DEFAULT", True, degrees=90.0)
    return 1.0


@step
def s_turn():
    from mathutils import Vector
    check("a turn goes on from the quay, clear of it first", pieces()[-3:] == ["wait", "drive", "spin"], str(pieces()))
    sc = scene()
    DD = mod("blender.drive_dots")
    ln = DD.line_of(sc, item(), True)
    d = next(q for q in ln.dots if q.id[0] == "turn")
    S["was"] = math.degrees(mod("core.drive_edit").turned_by(DR().read(item()).pieces[-1]))
    S["dot"] = px(Vector(d.at))
    move(S["dot"])
    return 1.0


@step
def s_wheel():
    ev("WHEELUPMOUSE", "PRESS", S["dot"])
    return 1.0


def turned():
    return math.degrees(mod("core.drive_edit").turned_by(DR().read(item()).pieces[-1]))


@step
def s_wheel_off():
    move((S["dot"][0] + 160, S["dot"][1] + 90))
    return 0.5


@step
def s_wheeled():
    if later("the turned dot", lambda: abs(turned() - S["was"]) > 0.5 and V().STATE["hold"] is None):
        return "again"
    now = turned()
    check("the wheel over its dot turns her further", abs(now - S["was"]) > 0.5, f"{S['was']:.0f} -> {now:.0f}")
    grab("turn.png")
    S["xy"] = px((0.0, 40.0, 0.0))
    move(S["xy"])
    select(scene().objects[S["ship"]])
    ready("TOW")
    return 1.0


@step
def s_tow():
    click(px((-70.0, 70.0, 2.0)))
    return 2.0


@step
def s_towed():
    if later("the tow", lambda: V().STATE["tool"] is None):
        return "again"
    T = mod("blender.vessel_tow")
    check("a click on the barge takes her in tow", T.of(item()) is not None and len(T.lines(scene())) == 1, str(T.of(item())))
    grab("tow.png")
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
