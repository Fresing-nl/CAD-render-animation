"""Study 0673: the prototype "Send a report" window in the real app (branch claude/task-0673-findings-bvlg1o only).

Imports the test crane, renames one part like a client's part and saves the project in a made-up customer folder,
makes a button raise a Python error (as a fault would), opens Help > Send a report…, takes pictures, makes the zip and
checks: the error is in the app's log and in the report, no name / path of the made-up user is in the zip.

    xvfb-run -a -s "-screen 0 2560x1440x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender \\
        --app-template fresing_render --enable-event-simulate -p 0 0 2560 1440 --python tasks/0673/ui_proto_report.py
(BLENDER_USER_RESOURCES=<a settings folder with the branch's extension installed>, UITEST_OUT=<folder>)
"""

import os
import subprocess
import sys
import time
import traceback
import zipfile

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import form_shots  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fr_0673"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_proto_report.log"), "w")
RESULTS, S, STEPS = [], {}, []
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
CUSTOMER = os.path.join(OUT, "Klant Acme", "Pump skid rev4.blend")
PART = "IMPELLER HOUSING 250-3"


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


def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def override():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=30.0):
    def fn():
        S.setdefault("t_wait", time.time())
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            check(name, ok, f"{time.time() - S.pop('t_wait'):.1f} s")
            return 0.5
        redraw()
        return "again"
    STEPS.append(fn)


class FRTEST_OT_fault(bpy.types.Operator):
    """Stands in for a Fresing button with a fault"""
    bl_idname = "frtest.fault"
    bl_label = "A button with a fault"

    def execute(self, context):
        part = bpy.data.objects[PART]
        raise KeyError(f"'{part.name}' has no fr_rest_basis (in {bpy.data.filepath})")


@step
def s_start():
    check("the extension is on", pkg() is not None)
    win = main_win()
    win.event_simulate(type="ESC", value="PRESS", x=300, y=300)
    win.event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    bpy.context.preferences.system.use_region_overlap = False
    rep = mod("core.report")
    check("the app's log is on (stderr goes through it)", isinstance(sys.stderr, rep.Log), type(sys.stderr).__name__)
    return 1.5


@step
def s_import():
    # its own step: an Esc sent in the same step reaches the import's modal and cancels it (CLAUDE.md section 8)
    with override():
        r = bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    log("import", r)
    return 1.0


wait_until("the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 90)


@step
def s_customer():
    ob = next(o for o in bpy.data.objects if o.type == "MESH")
    ob.name = PART                                      # a made-up client's part name
    os.makedirs(os.path.dirname(CUSTOMER), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=CUSTOMER)
    bpy.utils.register_class(FRTEST_OT_fault)
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    # the fault as the user meets it: Blender runs the button and prints the error (no caller to catch it)
    with bpy.context.temp_override(window=win, screen=win.screen, area=area):
        try:
            bpy.ops.frtest.fault("INVOKE_DEFAULT")
        except RuntimeError:
            pass

    def timer_fault():                                  # and a timer that fails: Blender prints it, nothing else
        raise ValueError(f"timer could not read {CUSTOMER}")
    bpy.app.timers.register(timer_fault, first_interval=0.1)
    return 1.5


@step
def s_log_has_it():
    rep = mod("core.report")
    text = rep.read_log(mod("blender.ops_report").log_path())
    errs = rep.errors_in(text)
    log("log errors:", len(errs), [e[1].splitlines()[-1][:80] for e in errs])
    check("the timer's error is in the app's log", any("ValueError" in e[1] for e in errs))
    with override():
        r = bpy.ops.fresing.send_report("INVOKE_DEFAULT")
    check("Help > Send a report… opens its window", r == {"FINISHED"}, str(r))
    return 0.5


wait_until("the report window is open", lambda: form_shots.ready_one(mod("blender.form_window").windows(
    "fresing.send_report")))


@step
def s_type():
    d = mod("blender.form_window").data("fresing.send_report")
    d.note = f"After Sort parts the {PART} part turned pink and Undo did nothing"
    redraw()
    return 1.5


@step
def s_pictures():
    win = mod("blender.form_window").windows("fresing.send_report")[0]
    path = shot("01_whole_screen")
    form_shots.crop(path, win, os.path.join(OUT, "02_report_window.png"))
    return 0.5


@step
def s_zip():
    d = mod("blender.form_window").data("fresing.send_report")
    d.tick_screenshot = True
    path, size = mod("blender.ops_report").make_zip(bpy.context, open_mail=False)
    S["zip"] = path
    with zipfile.ZipFile(path) as z:
        names = sorted(z.namelist())
        text = z.read("report.txt").decode("utf-8")
    open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8").write(text)
    log("zip", path, size, names)
    rep = mod("core.report")
    secrets = ["Klant Acme", "Pump skid rev4", PART, os.path.basename(os.path.expanduser("~"))]
    lk = rep.leaks(text, secrets)
    check("the zip holds report.txt and the picture", names == ["report.txt", "window.png"], str(names))
    check("no made-up name, folder or path in the report", lk == [], str(lk[:5]))
    check("the button's and the timer's errors are in the report",
          "KeyError" in text and "ValueError" in text and "<name>" in text)
    check("the tester's note is in it, the part name taken out",
          "After Sort parts the <name> part turned pink" in text)
    return 0.5


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = True
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()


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
