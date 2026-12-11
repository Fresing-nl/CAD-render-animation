"""Real-app test, task 0480b (study 0480 pick A): animation steps that start together and last the whole animation.

Test crane: the boom joint; 6 Animation, + adds an animation; + Move joint takes the boom (the first joint no step moves)
and starts "After the one above"; + Camera, Ride along on the boom, Starts "With the one above", Lasts "The whole
animation" – its times greyed and worked out (0 s, 2 s). Build & play: the camera keyed to frame 51. The user lifts the
camera's first key; the lift made 3 s long – the camera follows at once (3 s), the Build says "changed"; Build & play:
the camera rides to frame 76 and the user's key is kept. Start scene lists the saved scene made last first. A picture of
the steps box (panel6_steps_together.png).

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_steps.py
Screenshots and ui_test_steps.log go to $UITEST_OUT (default ~/fresing_ui_test_steps).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "steps",
    "checks": 14,
    "run": "app",
    "about": ('Real app: animation steps that start together and last the whole animation – + Move joint takes the '
              'first free joint and starts after the one above; a Ride along camera With the one above + The whole '
              "animation; the lift made longer: the camera follows, Build rides to the new end and keeps the user's own"
              ' camera key; Start scene lists the newest first (ui_test_steps.py)'),
}

import os
import subprocess
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_steps"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_steps.log"), "w")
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


def anim():
    return mod("blender.animation")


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
        res = bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    log("import", res, said())
    return 1.0


@step
def s_steps():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    mod("blender.tour")._boom_joint(sc)
    mod("blender.panels").open_to("FRESING_PT_animation")
    check("+ adds an animation", op("fresing.anim_add") == {"FINISHED"})
    a = anim().active(sc)
    a.fps, a.tail = "25", 0.0
    check("+ Move joint", op("fresing.block_add", kind="JOINT") == {"FINISHED"})
    lift = a.blocks[0]
    check("the new step moves the boom (the first joint no step moves) and starts after the one above",
          lift.joint == "Boom" and lift.start_rule == "AFTER" and (lift.start, lift.duration) == (0.0, 2.0),
          f"{lift.joint} {lift.start_rule} {lift.start} {lift.duration}")
    check("+ Camera", op("fresing.block_add", kind="CAMERA") == {"FINISHED"})
    cam = a.blocks[1]
    check("the camera step starts after the lift at first", (cam.start_rule, cam.start) == ("AFTER", 2.0),
          f"{cam.start_rule} {cam.start}")
    boom = mod("blender.tour")._ob(sc, "BOOM")
    cam.camera_mode, cam.cam_blend = "RIDE", 0.0
    cam.target_uid, cam.target_name = boom[mod("blender.build").PROP_UID], "BOOM"
    cam.start_rule = "WITH"                     # (the Starts drop-down)
    cam.length_rule = "WHOLE"                   # (the Lasts drop-down)
    check("Starts With the one above + Lasts The whole animation: 0 s, 2 s, both greyed",
          (cam.start, cam.duration) == (0.0, 2.0) and anim().follows_rules(cam) == (True, True),
          f"{cam.start} {cam.duration}")
    mod("blender.states").save_shot(sc, "Wide")
    mod("blender.states").save_shot(sc, "Close")
    names = [it[1] for it in mod("blender.props")._start_shot_items(a, bpy.context)]
    check("Start scene lists the saved scene made last first", names[1:3] == ["Close", "Wide"], f"{names}")
    a.blocks_index = 1
    redraw()
    wiggle()
    return 1.0


@step
def s_shot():
    sidebar_shot("panel6_steps_together")
    guide = os.environ.get("STEPS_GUIDE")             # the guide's pictures: run once on a 2560 x 1440 screen
    if guide:
        win, area, region, sb = ui()
        full = os.path.join(guide, "steps_together_2560.png")
        subprocess.run(["import", "-window", "root", full], check=False)
        STATE["guide"] = (full, win, sb)
    return 0.3


@step
def s_build():
    sc = bpy.context.scene
    check("Build & play", op("fresing.anim_build") == {"FINISHED"}, said())
    fc = anim()._bag(bpy.data.objects[anim().ANIM_CAMERA]).fcurves.find("location", index=2)
    check("the camera rides to the lift's end (frame 51)", fc is not None and fc.keyframe_points[-1].co[0] == 51.0,
          f"{fc.keyframe_points[-1].co[0] if fc else None}")
    k = fc.keyframe_points[0]
    STATE["mine"] = k.co[1] + 0.5               # the user lifts the camera's first key (Graph Editor)
    k.co[1] = k.handle_left[1] = k.handle_right[1] = STATE["mine"]
    fc.update()
    a = anim().active(sc)
    a.blocks[0].duration = 3.0                  # the lift made longer
    cam = a.blocks[1]
    check("the camera follows the longer lift at once (3 s) and the Build says changed",
          (cam.start, cam.duration) == (0.0, 3.0) and anim().is_stale(sc), f"{cam.start} {cam.duration}")
    return 0.5


@step
def s_build_again():
    check("Build & play again", op("fresing.anim_build") == {"FINISHED"}, said())
    fc = anim()._bag(bpy.data.objects[anim().ANIM_CAMERA]).fcurves.find("location", index=2)
    check("the camera rides to the new end (frame 76)", fc.keyframe_points[-1].co[0] == 76.0,
          f"{fc.keyframe_points[-1].co[0]}")
    check("the user's own camera key is kept", abs(fc.keyframe_points[0].co[1] - STATE["mine"]) < 1e-5,
          f"{fc.keyframe_points[0].co[1]:.4f} vs {STATE['mine']:.4f}")
    check("the message says the own change is kept", "your own keys of 'Animation camera' kept" in said(), said())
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
