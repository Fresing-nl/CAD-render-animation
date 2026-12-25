"""Real-app test, made tracks (task 0868b): Make a track by a click on a plain block, Make a track by clicks on two wheels,
Make a digging chain round a boom, undo, the settings, the panel – on test_chains.step, with the time each took.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_chain_make.py
Screenshots and ui_test_chain_make.log go to $UITEST_OUT (default ~/fresing_ui_test_chain_make).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "chainmake",
    "checks": 12,
    "run": "app",
    "about": "Real app: make a track from a block, from two wheels, a digging chain by clicks (ui_test_chain_make.py)",
}

import math
import os
import subprocess
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_chain_make"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_chains.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_chain_make.log"), "w")
RESULTS = []
STATE = {}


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
    sidebar = next(r for r in area.regions if r.type == "UI")
    return win, area, region, sidebar


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def op(_idname, **kw):
    """Call an operator like a button press (EXEC, with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)("EXEC_DEFAULT", True, **kw)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def sidebar_shot(name, height=1500):
    win, area, region, sb = ui()
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    top = win.height - (sb.y + sb.height)
    h = min(height, sb.height)
    subprocess.run(["convert", full, "-crop", f"{sb.width}x{h}+{sb.x}+{top}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def to_window(world_pt):
    win, area, region, _sb = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(world_pt))
    return int(round(region.x + co.x)), int(round(region.y + co.y))


def click(x, y):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 3, y=y + 3)


def key(k, ctrl=False, shift=False):
    win, area, region, _sb = ui()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, ctrl=ctrl, shift=shift)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, ctrl=ctrl, shift=shift)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def named(name):
    return next((o for o in bpy.context.scene.objects if o.get("fr_name") == name), None)


def seen(name):
    """The window point of ``name`` that the view shows with the most of it round that point; None: hidden."""
    win, area, region, _sb = ui()
    ob = named(name)
    rot = region.data.view_rotation
    look, right, up = (rot @ Vector(v) for v in ((0, 0, -1), (1, 0, 0), (0, 1, 0)))
    dg = bpy.context.evaluated_depsgraph_get()
    box = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mid, size = sum(box, Vector()) / 8, (box[6] - box[0]).length

    def shows(p):
        ok, _loc, _n, _i, hit, _m = bpy.context.scene.ray_cast(dg, p - look * 20, look)
        return ok and hit.name == ob.name
    best = (0, None)
    for i in range(-12, 13):
        for k in range(-12, 13):
            p = mid + right * (size * i / 24) + up * (size * k / 24)
            if not shows(p):
                continue
            n = 1
            while n < 8 and all(shows(p + (right * x + up * y) * size * n / 48) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                n += 1
            if n > best[0]:
                best = (n, p)
    if best[1] is None:
        log("not seen:", name)
        return None
    return to_window(best[1])


def view(deg_up, turn=0.0, at=(0.9, 0.0, 0.6), dist=4.2):
    win, area, region, _sb = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "ORTHO"
    r3d.view_rotation = (Quaternion((0, 0, 1), math.radians(turn))
                         @ Quaternion((1, 0, 0), math.radians(90 - deg_up)))
    r3d.view_location, r3d.view_distance = Vector(at), dist
    redraw()


def made():
    return bpy.context.scene.fresing.tracks


def start(idname):
    with override():
        group, name = idname.split(".")
        return getattr(getattr(bpy.ops, group), name)("INVOKE_DEFAULT")


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb = ui()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 300, y=region.y + 300)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 300, y=region.y + 300)
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="normal")
    log("import", res, bpy.context.scene.fresing.last_message)
    return 1.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    mod("blender.workspaces").use_all(sc)
    ui()[1].spaces.active.shading.type = "SOLID"
    mod("blender.panels").open_to("FRESING_PT_tracks")
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    view(35, -30, at=(1.8, 0.0, 0.8), dist=17.0)
    return 1.0


def ask(idname, what):
    STATE["n"], STATE["t"] = len(made()), time.time()
    r = start(idname)
    check(what + " waits for a click", r == {"RUNNING_MODAL"}, r)


def click_on(name):
    p = seen(name)
    if p is None:
        check(name + " is in view", False)
    click(*(p or (0, 0)))


def was_made(what):
    """The last one, once it is there (None: not yet)."""
    if ui_wait.more(what + " is made", lambda: len(made()) > STATE["n"]):
        return None
    log("message:", bpy.context.scene.fresing.last_message)
    t = time.time() - STATE["t"]
    it = made()[-1]
    text, level = mod("blender.tracks").status(bpy.context.scene, it)
    check(what + ": made and right", it.make.on and level == "OK", f"{it.links} links, {text}")
    check(what + ": in under a minute", t < 60.0, f"{t:.1f} s with the test's own waiting")
    return it


@step
def s_block():
    ask("fresing.track_make", "Make a track")
    click_on("TRACK BLOCK R")
    return 1.0


@step
def s_block_made():
    it = was_made("A track from a block")
    if it is None:
        return "again"
    check("the block is no longer drawn", it.make.block is not None and it.make.block.get("fr_name") == "TRACK BLOCK R")
    shot("01_block")
    key("Z", ctrl=True)
    return 1.0


@step
def s_undone():
    if ui_wait.more("the track is undone", lambda: len(made()) == STATE["n"]):
        return "again"
    check("one Ctrl+Z takes the track away", not [o for o in bpy.data.objects if o.name.startswith("FR track run")])
    ask("fresing.track_make", "Make a track, again,")
    click_on("SPARE DRIVE")
    return 0.8


@step
def s_second_wheel():
    click_on("SPARE IDLER")
    return 0.8


@step
def s_enter():
    shot("02_wheels")
    key("RET")
    return 1.0


@step
def s_wheels_made():
    it = was_made("A track round two wheels")
    if it is None:
        return "again"
    ask("fresing.digging_chain_make", "Make a digging chain")
    click_on("HEAD WHEEL")
    return 0.8


@step
def s_nose():
    shot("02b_head")
    click_on("NOSE WHEEL")
    return 0.8


@step
def s_enter_chain():
    shot("02c_nose")
    key("RET")
    return 1.0


@step
def s_chain_made():
    it = was_made("A digging chain")
    if it is None:
        return "again"
    was = it.links
    it.make.shoe *= 1.5
    check("a longer link: fewer of them", it.links < was and not it.make.problem, f"{was} -> {it.links}")
    redraw()
    wiggle()
    return 1.5


@step
def s_panel():
    shot("03_chain")
    sidebar_shot("04_panel", 1700)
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
        wiggle()                                         # events keep the import's timer going
        return 1.0
    if r == "again":
        return ui_wait.AGAIN
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
