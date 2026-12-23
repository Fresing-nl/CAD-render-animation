"""Real-app test, task 0835c: Use this set-up on… for many copies – what cannot be known is asked, the progress, Esc, undo.

On 60 invented clamps round 15 tables (``tests/data/test_same_many.step``), simulated events and the app's own window:
1. CLAMP 01 set up as the owner would: a pusher along X, the clamp's slide follows it, with limits.
2. The window lists the 59 others; the 30 at 90° / 270° ask "Same way | Other way" (their place does not say it).
3. CLAMP 02 answered "Other way", Return: the window closes, the bottom line counts "8 of 59 – Esc stops", Ctrl+Z is off
   meanwhile; Esc stops between two lots: the ones done are whole, the others have nothing, and it says so.
4. One Ctrl+Z takes them away. Then all 59 without a stop, one Ctrl+Z again.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/sm FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_same_many.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports.
META = {
    "key": "samemany",
    "checks": 11,
    "run": "app",
    "about": ("Real app: Use this set-up on… for 59 clamps – 30 rows ask which way, the answer flips ratio and limits, "
              "the progress at the bottom, Ctrl+Z off meanwhile, Esc leaves whole ones, one Ctrl+Z takes them away "
              "(ui_test_same_many.py)"),
}

import importlib
import os
import shutil
import subprocess
import sys
import time
import traceback

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_same_many"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
MODEL = os.path.join(DATA, "test_same_many.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_same_many.log"), "w")
RESULTS, S, STEPS = [], {}, []
OP = "fresing.use_setup_on"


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


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def scene():
    return bpy.context.scene


def step(fn):
    STEPS.append(fn)
    return fn


def ev(t, v, x, y, **kw):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **kw)


def tap(t, xy, **kw):
    ev(t, "PRESS", *xy, **kw)
    ev(t, "RELEASE", *xy, **kw)


def wiggle():
    _win, _area, region = view()
    ev("MOUSEMOVE", "NOTHING", region.x + 300 + int(time.time()) % 7, region.y + 300)


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


def shot_root(name):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def shot_view(name):
    whole = shot_root("whole_" + name)
    _win, area, _region = view()
    win = win0()
    screen_h = int(subprocess.run(["identify", "-format", "%h", whole], capture_output=True, text=True).stdout or 1300)
    top = screen_h - (win.y + area.y + area.height)
    subprocess.run(["convert", whole, "-crop", f"{area.width}x{area.height}+{win.x + area.x}+{top}", "+repage",
                    os.path.join(OUT, name)], check=False)


def one_window(op_id):
    wins = mod("blender.form_window").windows(op_id)
    return wins[0] if len(wins) == 1 and form_shots.ready(wins[0]) else None


def asm(name, instance):
    build = mod("blender.build")
    return next((o for o in scene().objects if o.get(build.PROP_NAME) == name
                 and o.get(build.PROP_INSTANCE) == instance), None)


def child(top, name):
    build, logic = mod("blender.build"), mod("blender.logic")
    return next(o for o in logic.cached_tree(scene()).descendants(top) if o.get(build.PROP_NAME) == name)


def names():
    return sorted(j.name for j in scene().fresing.joints)


@step
def s_set_up():
    ops_import = mod("blender.ops_import")
    cache = os.path.join(OUT, "cache")
    shutil.rmtree(cache, ignore_errors=True)
    ops_import.use_cache_root(cache)
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    _win, area, _region = view()
    tap("ESC", (area.x + 30, area.y + 30))           # the splash swallows keys
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    if scene().fresing.model_count < 1 and time.time() - S["t"] < 120:
        wiggle()
        return "again"
    joints, build = mod("blender.joints"), mod("blender.build")
    top = asm("CLAMP.ASM", "CLAMP 01")
    pusher = next(o for o in scene().objects if o.get(build.PROP_NAME) == "PUSHER")
    from mathutils import Euler, Vector
    joints.create(scene(), "SLIDE", [pusher], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Push")
    joints.create(scene(), "SLIDE", [child(top, "CLAMP SLIDE")], Vector((0.3, 0, 0)), Vector((-1, 0, 0)), name="Clamp")
    j = joints.find(scene(), "Clamp")
    joints.set_follows(scene(), j, "Push", ratio=0.5)
    j = joints.find(scene(), "Clamp")
    j.use_limits, j.slide_min, j.slide_max = True, 0.0, 0.03
    S["src"] = top.name
    with override():
        bpy.ops.ed.undo_push(message="Set up by hand")
    S["before"] = names()
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = Euler((0.8, 0.0, -0.1)).to_quaternion()
    rv3d.view_location = Vector((10.0, 0.0, 0.0))
    rv3d.view_distance = 40.0
    redraw()
    return 1.0


@step
def s_focus():
    _win, _area, region = view()                  # the first click into a region only focuses it (CLAUDE.md 8)
    xy = (region.x + region.width // 2, region.y + region.height - 6)
    S["xy"] = (region.x + region.width // 2, region.y + region.height // 2)
    ev("MOUSEMOVE", "NOTHING", *xy)
    tap("LEFTMOUSE", xy)
    return 0.6


def open_window():
    with override():
        res = bpy.ops.fresing.use_setup_on("INVOKE_DEFAULT", True, source=S["src"])
    log("invoke:", res)
    S["t"] = time.time()


@step
def s_open():
    open_window()
    return 1.5


@step
def s_window():
    win = one_window(OP)
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    rows = list(bpy.context.window_manager.fresing_same)
    asked = [r.label for r in rows if r.asked]
    want = [f"CLAMP {k:02d}" for k in range(2, 61, 2)]
    check("the window lists the 59 others", win is not None and len(rows) == 59, str(len(rows)))
    check("... the 30 at 90° and 270° ask which way, the ones at 0° and 180° do not", asked == want, str(asked[:4]))
    form_shots.crop(shot_root("whole_window.png"), win, os.path.join(OUT, "window_which_way.png"))
    rows[0].way = "OTHER"
    mod("blender.same_setup").CHUNK_S = 0.0           # the smallest lots: time for the picture and for Esc
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 0.2


@step
def s_running():
    job = mod("blender.ops_copy").JOB
    if not job["running"] and time.time() - S["t"] < 20:
        return "soon"
    check("Return: it goes on in lots, the bottom line counts them", job["running"] and 0 < job["done"] < 59
          and scene().fresing.last_message.endswith("of 59 – Esc stops"), scene().fresing.last_message)
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("Z", S["xy"], ctrl=True)
    return 0.15


@step
def s_no_undo():
    job = mod("blender.ops_copy").JOB
    shot_root("whole_progress.png")
    S["n"] = len(names())
    check("Ctrl+Z is off while it runs", job["running"] and S["n"] > len(S["before"]), str((dict(job), S["n"])))
    tap("ESC", S["xy"])
    S["t"] = time.time()
    return 0.3


@step
def s_stopped():
    job, joints = mod("blender.ops_copy").JOB, mod("blender.joints")
    if job["running"] and time.time() - S["t"] < 20:
        return "soon"
    made = [n for n in names() if n not in S["before"]]
    log("stopped:", scene().fresing.last_message)
    check("Esc stops between two lots: some have the set-up, all of those are whole",
          not job["running"] and 0 < len(made) < 59 and all(joints.is_valid(j) for j in scene().fresing.joints)
          and scene().fresing.last_message.startswith(f"Stopped: {len(made)} of 59"),
          f"{len(made)}: {scene().fresing.last_message}")
    two, three = (joints.find(scene(), f"Clamp (CLAMP {k:02d})") for k in (2, 3))
    check("... CLAMP 02 goes the other way as answered, CLAMP 03 worked out: ratio and limits turned round",
          two is not None and three is not None and all(abs(j.couple_ratio + 0.5) < 1e-6 and abs(j.slide_min + 0.03) < 1e-6
                                                        and abs(j.slide_max) < 1e-6 for j in (two, three)),
          str([(j.couple_ratio, j.slide_min, j.slide_max) for j in (two, three) if j is not None]))
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("Z", S["xy"], ctrl=True)
    return 1.5


@step
def s_undone():
    check("one Ctrl+Z takes the stopped ones away", names() == S["before"], str(names()[:6]))
    mod("blender.same_setup").CHUNK_S = 1.5
    open_window()
    return 1.5


@step
def s_all():
    win = one_window(OP)
    if win is None and time.time() - S["t"] < 20:
        wiggle()
        return "again"
    check("the window opens again after a stop", win is not None)
    form_shots.key(win, "RET")
    S["t"] = time.time()
    return 1.0


@step
def s_all_made():
    job = mod("blender.ops_copy").JOB
    if (job["running"] or len(names()) < 61) and time.time() - S["t"] < 40:
        wiggle()
        return "again"
    msg = scene().fresing.last_message
    check("all 59 get it, the unanswered ones are named to be checked", len(names()) == 61 and not job["running"]
          and "cannot be known" in msg and "Clamp (CLAMP 02)" in msg, f"{len(names())} {msg}")
    log("seconds:", mod("blender.same_setup").LAST["apply"]["seconds"])
    ev("MOUSEMOVE", "NOTHING", *S["xy"])
    tap("Z", S["xy"], ctrl=True)
    return 1.5


@step
def s_all_undone():
    check("... one Ctrl+Z", names() == S["before"], str(len(names())))
    tap("Z", S["xy"], ctrl=True, shift=True)
    return 1.5


@step
def s_all_redone():
    joints = mod("blender.joints")
    check("... and Ctrl+Shift+Z brings all of them back", len(names()) == 61
          and all(joints.is_valid(j) for j in scene().fresing.joints), str(len(names())))
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    return 0.5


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
        return 0.6
    if r == "soon":
        return 0.05
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
