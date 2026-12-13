"""Real-app test, task 0529 (user tests M5 and M6): what the user clicks for a track that follows a joint and for hoses
in the clash check.

Tracks model (test_tracks.step): the belt gets a motor of its own ("Belt motor", a turning joint that turns none of its
wheels); Follows is set to it in 4 Motion > Tracks and belts – the panel says the radius is missing, From wheel is grey
until a wheel is selected, then takes that wheel's radius; Add a Run motor step puts the step on the motor; Build &
play – the belt runs with the motor at every frame (the run's driver is a simple expression on the motor). Follows
cleared: the belt is on its own speed joint again.

Avoid model (test_flex_avoid_a.step), a new project: the hose with Avoid off sags through the block while the lift is
down; Check hoses is ticked by default in 6 Animation > Clash check; Build & play, Check for clashes: one row, the hose
× BLOCK; Check hoses off, check again: no row.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_track_drive.py
Screenshots and ui_test_track_drive.log go to $UITEST_OUT (default ~/fresing_ui_test_track_drive).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "trackdrive",
    "checks": 23,
    "run": "app",
    "about": ('Real app: a track follows a joint – Follows set to a motor, the radius asked for, From wheel grey until '
              "a wheel is selected, then the wheel's radius; Add a Run motor step on the motor, Build & play: the belt "
              'runs with it; cleared: its own speed joint again. Hoses in the clash check – a hose through a block '
              'found (Check hoses on by default), none with it off (ui_test_track_drive.py)'),
}

import math
import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_track_drive"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
TRACKS = os.path.join(DATA, "test_tracks.step")
AVOID = os.path.join(DATA, "test_flex_avoid_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_track_drive.log"), "w")
RESULTS = []
STATE = {}
ANIM = "Belt run"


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


def can(_idname) -> bool:
    """The button is not grey."""
    group, op_name = _idname.split(".")
    with override():
        return bool(getattr(getattr(bpy.ops, group), op_name).poll())


def op(_idname, **kw):
    """Call an operator like a button press (EXEC, with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)("EXEC_DEFAULT", True, **kw)


def sidebar_shot(name, height=1300):
    win, area, region, sb = ui()
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    top = win.height - (sb.y + sb.height)
    h = min(height, sb.height)
    subprocess.run(["convert", full, "-crop", f"{sb.width}x{h}+{sb.x}+{top}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def redraw():
    for a in bpy.context.window_manager.windows[0].screen.areas:
        a.tag_redraw()


def said():
    return bpy.context.scene.fresing.last_message


def tracks():
    return mod("blender.tracks")


def joints():
    return mod("blender.joints")


def belt():
    return tracks().find(bpy.context.scene, "Belt")


def wrapped(x, length):
    return x - length * math.floor(x / length)


def build(name):
    s = bpy.context.scene.fresing
    s.animations_index = list(s.animations).index(s.animations[name])
    return op("fresing.anim_build")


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
    log("extension", pkg())
    with override():
        res = bpy.ops.fresing.import_step(filepath=TRACKS, quality="normal")
    log("import", res, said())
    return 1.0


@step
def s_wait():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    tracks().set_up_test_model(sc)
    mot = tracks().add_test_motor(sc)
    mod("blender.panels").open_to("FRESING_PT_tracks")
    it = belt()
    sc.fresing.tracks_index = list(tracks().items(sc)).index(it)
    STATE["own"] = it.joint
    check("the tracks model: the belt on its own speed joint, a motor beside it",
          it is not None and it.joint and not it.drive and mot.name == "Belt motor"
          and tracks().status(sc, it)[1] == "OK", tracks().status(sc, it)[0])
    check("Follows is empty: From wheel is grey, the motor step goes on the belt's own joint",
          not can("fresing.track_drive_radius") and can("fresing.track_motor_step"))
    redraw()
    wiggle()
    return 1.0


@step
def s_follows():
    sc = bpy.context.scene
    it = belt()
    it.drive = "Belt motor"                       # the Follows field (a search list of the project's joints)
    it = belt()
    st = tracks().status(sc, it)
    check("Follows a motor that turns none of its wheels: the panel asks for the radius", st[1] == "ERROR"
          and "radius" in it.problem, it.problem)
    it.wheels_index = -1
    check("no wheel selected: From wheel is grey", not can("fresing.track_drive_radius"))
    k = next(i for i, w in enumerate(it.wheels) if w.name == "BELT PULLEY A")
    it.wheels_index = k
    STATE["k"] = k
    check("a wheel selected: From wheel can be pressed", can("fresing.track_drive_radius"))
    redraw()
    wiggle()
    return 1.0


@step
def s_from_wheel():
    sc = bpy.context.scene
    r = op("fresing.track_drive_radius")
    it = belt()
    w = it.wheels[STATE["k"]]
    check("From wheel: the radius is pulley A's", r == {"FINISHED"}
          and abs(it.drive_radius - 1.0 / w.rate) < 1e-6 and "Radius" in said(), said())
    check("the panel says the belt follows the motor", tracks().status(sc, it) == (f"{it.parts} parts follow "
                                                                                 "'Belt motor'", "OK"),
          tracks().status(sc, it)[0])
    check("its own speed joint is kept", it.joint == STATE["own"] and joints().find(sc, STATE["own"]) is not None)
    redraw()
    wiggle()
    return 1.0


@step
def s_shot_panel():
    sidebar_shot("panel4_tracks_follows")
    return 0.5


@step
def s_motor_step():
    sc = bpy.context.scene
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = ANIM, 0.0, "25"
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    r = op("fresing.track_motor_step")
    blocks = [b for b in a.blocks if b.kind == "MOTOR"]
    check("Add a Run motor step: the step runs the motor", r == {"FINISHED"} and len(blocks) == 1
          and blocks[0].joint == "Belt motor" and "Belt motor" in said(), said())
    if blocks:
        rad_s = blocks[0].speed_rpm * joints().TURN / 60.0
        check("the step runs the chain at 10 m/min", abs(rad_s * belt().drive_radius * 60.0 - 10.0) < 0.01,
              f"{rad_s * belt().drive_radius * 60.0:.3f} m/min")
        STATE["dur"] = blocks[0].duration
    r = build(ANIM)
    check("Build & play", r == {"FINISHED"}, said())
    return 1.0


@step
def s_built():
    sc = bpy.context.scene
    it = belt()
    fcs = list(it.run.animation_data.drivers) if it.run and it.run.animation_data else []
    check("the belt's run reads the motor, scripts off", len(fcs) == 1 and fcs[0].driver.is_simple_expression
          and fcs[0].driver.variables[0].targets[0].id == joints().find(sc, "Belt motor").motion)
    worst = 0.0
    for f in (1, 26, 76):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        bpy.context.view_layer.update()
        x = joints().get_value(joints().find(sc, "Belt motor")) * it.drive_radius     # the chain's run
        t = tracks().travel_now(sc, belt())
        worst = max(worst, min(abs(t - wrapped(x, it.length)), abs(t - wrapped(-x, it.length))))
    check("the belt runs with the motor at every frame", worst < 1e-4, f"off by {worst * 1000:.3f} mm")
    w = it.wheels[STATE["k"]]
    mot = joints().get_value(joints().find(sc, "Belt motor"))
    pa = joints().get_value(joints().find(sc, w.joint))
    check("pulley A turns as the motor (the radius is its own)", abs(abs(pa) - abs(mot)) < 1e-3 * max(1.0, abs(mot)),
          f"motor {mot:.3f} rad, pulley {pa:.3f} rad")
    sc.frame_set(1)
    return 1.0


@step
def s_clear_follows():
    sc = bpy.context.scene
    mod("blender.animation").clear_keys(sc)
    belt().drive = ""
    it = belt()
    w = it.wheels[STATE["k"]]
    check("Follows cleared: the belt and its wheels are on its own speed joint again",
          tracks().lead_name(it) == STATE["own"] and joints().find(sc, w.joint).follows == STATE["own"]
          and tracks().status(sc, it)[1] == "OK" and not can("fresing.track_drive_radius"))
    with override():
        bpy.ops.wm.read_homefile(app_template="fresing_render")          # a new project for the hose
    return 2.0


@step
def s_import_avoid():
    with override():
        res = bpy.ops.fresing.import_step(filepath=AVOID, quality="normal")
    log("import", res, said())
    return 1.0


@step
def s_wait_avoid():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    made = mod("blender.flex").set_up_test_avoid(sc, avoid=False)
    check("the avoid model: the lift and its hose, Avoid off", len(made["items"]) == 1
          and not sc.fresing.flex[0].avoid)
    tour = mod("blender.tour")
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = tour.AVOID_ANIM, 0.0, "25"
    tour.avoid_motion(a)
    mod("blender.panels").open_to("FRESING_PT_clash")
    c = sc.fresing.clash
    check("Check hoses is ticked by default", c.check_hoses)
    r = build(tour.AVOID_ANIM)
    check("Build & play", r == {"FINISHED"}, said())
    redraw()
    wiggle()
    return 1.0


def _start_check():
    with override():
        r = bpy.ops.fresing.clash_check("INVOKE_DEFAULT")
    STATE["t0"] = time.time()
    return r


@step
def s_check():
    r = _start_check()
    check("Check for clashes starts", r in ({"RUNNING_MODAL"}, {"FINISHED"}), f"{r}")
    return 0.3


@step
def s_checked():
    sc = bpy.context.scene
    if mod("blender.clash").runtime(sc).get("running"):
        wiggle()
        return "wait"
    c = sc.fresing.clash
    it = sc.fresing.flex[0]
    rows = [x for x in c.rows if x.kind == "CLASH"]
    ok = len(rows) == 1 and "BLOCK" in (rows[0].label_a, rows[0].label_b) \
        and it.part.name in (rows[0].part_a, rows[0].part_b)
    check("one row: the hose × BLOCK", c.checked and ok,
          "; ".join(f"{x.label_a} × {x.label_b} {x.frame_from}-{x.frame_to} {x.depth * 1000:.0f} mm" for x in rows))
    if ok:
        check("while the lift is down, a few cm deep", rows[0].frame_from > sc.frame_start and rows[0].depth > 0.03,
              f"frames {rows[0].frame_from}-{rows[0].frame_to}, {rows[0].depth * 1000:.0f} mm")
    sidebar_shot("panel6_clash_hose")
    sc.fresing.clash.check_hoses = False
    return 0.5


@step
def s_check_off():
    r = _start_check()
    check("Check hoses off, Check for clashes again", r in ({"RUNNING_MODAL"}, {"FINISHED"}), f"{r}")
    return 0.3


@step
def s_checked_off():
    sc = bpy.context.scene
    if mod("blender.clash").runtime(sc).get("running"):
        wiggle()
        return "wait"
    c = sc.fresing.clash
    rows = [x for x in c.rows if x.kind == "CLASH"]
    check("Check hoses off: no row", c.checked and not rows, f"{len(rows)} rows")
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
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
