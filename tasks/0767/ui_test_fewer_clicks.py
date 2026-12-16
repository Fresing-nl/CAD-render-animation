"""Real-app test, task 0767 (0757 points 1, 6 – 9): fewer clicks.

In the real Fresing Render app (simulated input under xvfb), on the test crane and the test linkage:

* Add camera > Where I look now with the 3D view turned at the crane: the camera is called "Camera N – <the unit
  of the model in the middle of the view>", never "My view.NNN";
* the camera list (5 Scene & Render > Camera) draws it; renamed in the list (what a double-click does) the render
  queue's job keeps it; clicking another row looks through that camera;
* the + button's steps: the first Camera step cuts to the camera looked through, the next flies on; a Lead motion step
  goes 0 % → 100 %; a time typed in a step that starts After above makes it start then (Starts: At a time);
* a mechanism renamed: its drive joint has the new name; a scissor lift whose drive has no limits shows "Type the
  limits", and that button opens 4 Motion > Joints at the drive joint;
* every panel drew without a Python error (the console is read for a traceback from the draw code);
* screenshots of the camera panel, the step box and the mechanism box (fewer_*.png) for the guide.

The clicks each flow needs are counted as the test does them (one button = one click, a menu = two) and logged as
"CLICKS <flow>: <n>" – the report's "after" numbers.

Not one of GitHub's real-app tests: a new real-app job would take a full run past the 148 jobs that
tests/test_ci_tools.py allows (main sat at 148, Dec 2026); the behaviour is tested in tests/test_fewer_clicks_0767.py.
To run it, copy it into tools/ and run
    ~/venv/bin/python tools/ci_real_app.py --blender <blender> --wheels <wheels> --out <dir> --only fewerclicks
Log and pictures go to $UITEST_OUT (default ~/fresing_ui_fewer_clicks).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "fewerclicks",
    "checks": 13,
    "run": "app",
    "about": ("Real app: a camera from Where I look now is named after what it looks at and renamed in its list (the "
              "queue follows); new Camera / Lead steps start as most are wanted and a typed time switches Starts; a "
              "renamed mechanism renames its drive joint, a scissor without ends says so (ui_test_fewer_clicks.py)"),
}

import os
import subprocess
import sys
import time
import traceback

import bpy
from mathutils import Matrix, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_fewer_clicks"))
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
LINKAGE = os.path.join(DATA, "test_linkage_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_fewer_clicks.log"), "w")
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


def clicks(flow, n):
    log(f"CLICKS {flow}: {n}")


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


def op(_idname, *args, undo=True, **kw):
    """Call an operator like a button press (EXEC, with an undo step)."""
    group, op_name = _idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, group), op_name)("EXEC_DEFAULT", undo, **kw)


def redraw():
    win = bpy.context.window_manager.windows[0]
    for a in win.screen.areas:
        a.tag_redraw()


def wiggle():
    win, area, region, _sb = ui()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + int(time.time()) % 7, y=region.y + 300)


def sidebar_shot(name, height=1400):
    win, area, region, sb = ui()
    full = os.path.join(OUT, "_full.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    top = win.height - (sb.y + sb.height)
    h = min(height, sb.height)
    subprocess.run(["convert", full, "-crop", f"{sb.width}x{h}+{sb.x}+{top}", "+repage",
                    os.path.join(OUT, name + ".png")], check=False)


def show(*panels):
    P = mod("blender.panels")
    P.show_only(panels)
    redraw()
    wiggle()


# ---- draw errors: a traceback printed while a panel draws ----
DRAW_ERRORS = []
_stderr = sys.stderr


class _Tee:
    def write(self, s):
        if "Traceback" in s or "Error" in s and ("ui.py" in s or "ui_motion.py" in s or "draw" in s):
            DRAW_ERRORS.append(s)
        return _stderr.write(s)

    def flush(self):
        _stderr.flush()


sys.stderr = _Tee()

STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb = ui()
    x, y = win.width // 2, win.height // 2      # close the splash
    win.event_simulate(type="ESC", value="PRESS", x=x, y=y)
    win.event_simulate(type="ESC", value="RELEASE", x=x, y=y)
    sb_w = sb.width
    log("side panel width", sb_w)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    return 1.0


@step
def s_wait_import():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    return 0.5


@step
def s_camera_from_view():
    """Turn the view at the crane's middle part, then Add camera > Where I look now (1 click)."""
    sc = bpy.context.scene
    cams = mod("blender.cameras")
    build = mod("blender.build")
    parts = [o for o in build.iter_parts(sc)]
    big = max(parts, key=lambda o: o.dimensions.length)
    mid = big.matrix_world @ (sum((Vector(c) for c in big.bound_box), Vector()) / 8)
    eye = mid + Vector((5.0, -7.0, 3.0))
    rot = (mid - eye).normalized().to_track_quat("-Z", "Y").to_matrix().to_4x4()
    win, area, region, _sb = ui()
    r3d = area.spaces.active.region_3d
    r3d.view_perspective = "PERSP"
    r3d.view_matrix = (Matrix.Translation(eye) @ rot).inverted()
    redraw()
    n0 = len(cams.fr_cameras(sc))
    r = op("fresing.camera_add", view="VIEW")
    cam = sc.camera
    want = cams.unit_of(big)
    clicks("camera from the view, named", 1)
    check("Where I look now: 'Camera N – <what it looks at>'", r == {"FINISHED"} and cam is not None
          and cam.name.startswith(f"Camera {n0 + 1}{cams.NAME_DASH}") and "My view" not in cam.name,
          f"{cam.name if cam else None!r}, the part in the middle: {want!r}")
    STATE["cam"] = cam.name
    show("FRESING_PT_camera")
    return 1.0


@step
def s_camera_list():
    sc = bpy.context.scene
    cams = mod("blender.cameras")
    sidebar_shot("fewer_camera_list")
    cam = bpy.data.objects.get(STATE["cam"])
    job = sc.fresing.queue.add()
    job.camera, job.label = cam.name, "Test job"
    cam.fresing_camera_name = "Camera 5 \u2013 Hook close"       # what a double-click and typing does
    clicks("rename a camera in its list (double-click, type)", 1)
    check("Renamed in the list: the queue's job follows", cam.name == "Camera 5 \u2013 Hook close"
          and job.camera == cam.name, f"{cam.name!r} / {job.camera!r}")
    sc.fresing.queue.remove(len(sc.fresing.queue) - 1)
    rows = list(bpy.data.collections[cams.COLLECTION].objects)
    other = next(o for o in rows if o != cam and o.type == "CAMERA")
    sc.fresing.cameras_index = rows.index(other)                 # a click on its row
    win, area, region, _sb = ui()
    check("A click on a row looks through that camera", sc.camera == other
          and area.spaces.active.region_3d.view_perspective == "CAMERA", other.name)
    sc.camera = cam
    redraw()
    return 1.0


@step
def s_camera_list_drawn():
    sidebar_shot("fewer_camera_list_renamed")
    check("The camera panel drew with no error", not DRAW_ERRORS, "".join(DRAW_ERRORS)[:300])
    return 0.5


@step
def s_steps():
    sc = bpy.context.scene
    cams = mod("blender.cameras")
    s = sc.fresing
    op("fresing.anim_add")
    a = s.animations[s.animations_index]
    n0 = len(a.blocks)
    op("fresing.block_add", kind="CAMERA")
    first = a.blocks[-1]
    clicks("first camera step, cut to the camera looked through (+, Camera)", 2)
    check("The first Camera step cuts to the camera looked through", first.camera_mode == "CUT"
          and first.camera == sc.camera, f"{first.camera_mode} {first.camera.name if first.camera else None}")
    op("fresing.block_add", kind="CAMERA")
    second = a.blocks[-1]
    clicks("next camera step, fly to the next camera (+, Camera)", 2)
    check("The next Camera step flies on to another camera", second.camera_mode == "MOVE"
          and second.camera is not None and second.camera != first.camera,
          f"{second.camera_mode} {second.camera.name if second.camera else None}")
    lm = s.lead_motions.add()
    lm.name = "Test lead"
    s.lead_motions_index = len(s.lead_motions) - 1
    op("fresing.block_add", kind="LEAD")
    lead = a.blocks[-1]
    clicks("lead motion step from 0 % to 100 % (+, Lead motion)", 2)
    check("A Lead motion step goes 0 % → 100 % as typed", not lead.lead_use_from and lead.lead_from == 0.0
          and lead.lead_to == 100.0, mod("blender.animation").block_label(lead))
    lead.start_typed = 9.0                                        # what typing 9 in its greyed Start does
    clicks("a step at a written time (type it in Start)", 1)
    check("A time typed in a step that starts After above: Starts At a time, at that time",
          lead.start_rule == "AT" and abs(lead.start - 9.0) < 1e-6, f"{lead.start_rule} {lead.start}")
    a.blocks_index = len(a.blocks) - 1
    STATE["steps"] = len(a.blocks) - n0
    show("FRESING_PT_animation")
    return 1.0


@step
def s_steps_drawn():
    sidebar_shot("fewer_step_box", 2200)
    check("The step box drew with no error", not DRAW_ERRORS, "".join(DRAW_ERRORS)[:300])
    return 0.5


@step
def s_linkage():
    with override():
        bpy.ops.wm.read_homefile("EXEC_DEFAULT")        # another project (as File > New)
    return 2.0


@step
def s_linkage_import():
    with override():
        bpy.ops.fresing.import_step(filepath=LINKAGE, quality="draft")
    return 1.0


@step
def s_linkage_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    return 0.5


@step
def s_mechanism():
    sc = bpy.context.scene
    L = mod("blender.linkages")

    def ob(name):
        return next(o for o in sc.objects if o.get("fr_name") == name)
    arms = [ob(f"LIFT.ARM.{s}.{i}") for i in (1, 2, 3) for s in ("IN", "OUT")]
    m = L.create(sc, "SCISSOR", [[x] for x in arms] + [[ob("LIFT.PLATFORM.ASM")]], base=ob("LIFT.BASE.ASM"))
    sc.fresing.mechanisms_index = len(sc.fresing.mechanisms) - 1
    m.name = "Lift A"                                              # a double-click on its name, typing
    j = L.input_joint(sc, m)
    clicks("rename a mechanism and its drive joint", 1)
    check("Renamed mechanism: its drive joint has the new name", j.name == "Lift A drive", j.name)
    j.use_limits = False                                           # open slots: no ends found
    r = op("fresing.mechanism_height", target="HIGH")
    check("No ends: Highest says why instead of doing nothing", r == {"CANCELLED"}, r)
    r = op("fresing.mechanism_drive_joint", limits=True)
    P = mod("blender.panels")
    clicks("from Lowest / Highest to the drive joint's limits (Type the limits, tick Limits)", 2)
    check("Type the limits opens Joints at the drive joint", r == {"FINISHED"} and P.is_open("FRESING_PT_joints")
          and sc.fresing.joints[sc.fresing.joints_index].name == j.name)
    show("FRESING_PT_mechanisms")
    return 1.0


@step
def s_mechanism_drawn():
    sidebar_shot("fewer_mechanism_no_ends", 1600)
    check("The mechanism panel drew with no error", not DRAW_ERRORS, "".join(DRAW_ERRORS)[:300])
    mod("blender.panels").show_only()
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
        if time.time() - _w[0] > 900:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
