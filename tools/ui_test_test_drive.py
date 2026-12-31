"""Real-app test, task 0916a: from the button Test drive… to Enter.

* The window from 4 Motion > Drive along a path: pictures, the car and the drive ground picked, Start driving; the open project has
  changes, so it asks first (Don't save);
* one sits at the wheel: the car at the start, the view behind it, V and H among the keys; the Up arrow drives; H is back at the start;
* a made-up controller drives on; Enter keeps the drive, Add to animation and Build & play work as always, Back to the start stops it and
  drives again;
* V, then a click on the menu: the AT-40 crane on the same ground, asked first because a drive was kept (Save is not pressed).

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_test_drive.py
The log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_test_drive)."""

META = {
    "key": "test_drive",
    "checks": 22,
    "run": "app",
    "about": ("Real app: Test drive – the window, the question about the open project, the car on the drive ground with keys and a "
              "made-up controller, back to the start, Enter, Build & play, another vehicle (ui_test_test_drive.py)"),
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

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_test_drive"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_test_drive.log"), "w", encoding="utf-8")
RESULTS, STEPS = [], []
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
    return mod("blender.ops_test_drive")._view()


def scene():
    return bpy.context.scene


def TD():
    return mod("blender.test_drive")


def OPS():
    return mod("blender.ops_drive_live")


def FW():
    return mod("blender.form_window")


def live():
    return mod("blender.drive_live").RUN["live"]


def ev(t, value, xy=None, win=None, **kw):
    w, _a, region = view()
    x, y = xy or (region.x + region.width // 2, region.y + region.height // 2)
    (win or w).event_simulate(type=t, value=value, x=int(x), y=int(y), **kw)


def key(t, char="", **kw):
    if char:
        kw["unicode"] = char
    ev(t, "PRESS", **kw)
    kw.pop("unicode", None)
    ev(t, "RELEASE", **kw)


def call(name, *args, **kw):
    win, area, region = view()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        return getattr(bpy.ops.fresing, name)(*args, **kw)


def grab(name):
    try:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        log("no picture:", exc)


def step(fn):
    STEPS.append(fn)
    return fn


def later(what, ready):
    return ui_wait.more(what, ready)


def place(ob):
    return tuple(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation)


def wide(win):
    """The window's page fills it and has been drawn for a moment."""
    full = max((r.width for a in win.screen.areas for r in a.regions if r.type in ("TOOLS", "UI", "WINDOW")), default=0)
    side = max((r.width for a in win.screen.areas for r in a.regions if r.type in ("TOOLS", "UI")), default=0)
    if side < 0.9 * min(full, win.width):
        S.pop("wide", None)
        return False
    S.setdefault("wide", time.perf_counter())
    return time.perf_counter() - S["wide"] > 1.0


def form():
    return next(iter(FW().windows("fresing.test_drive")), None)


@step
def s_esc():
    key("ESC")
    return 0.6


@step
def s_change():
    mod("blender.workspaces").switch(scene(), "All functions")
    mod("blender.panels").open_to("FRESING_PT_drive")
    call("test_drive", "INVOKE_DEFAULT")
    return 1.2


@step
def s_window():
    if later("the window is open", lambda: form() is not None and FW().data("fresing.test_drive") is not None
             and wide(form())):
        return "again"
    grab("1_window.png")
    d = FW().data("fresing.test_drive")
    check("Test drive… opens its window", form() is not None)
    check("it offers the five vehicles", [v.key for v in TD().vehicles()][:5] == ["car", "truck", "crane", "tracks", "trolley"])
    check("every vehicle and ground has its picture", all(TD().picture(k) for k in [v.key for v in TD().vehicles()] + list(TD().GROUNDS)))
    d.vehicle, d.ground = "car", "drive"
    with bpy.context.temp_override(window=view()[0]):
        bpy.ops.mesh.primitive_cube_add()                            # a change of the user's own
        bpy.ops.ed.undo_push(message="A cube")
    S["dirty"] = bpy.data.is_dirty
    S["t"] = time.perf_counter()
    win = form()
    with bpy.context.temp_override(window=win, screen=win.screen, area=win.screen.areas[0]):
        log("start driving", bpy.ops.fresing.form_ok(form="fresing.test_drive"))
    return 1.6


@step
def s_asked():
    if later("the window closed", lambda: form() is None):
        return "again"
    grab("2_question.png")
    check("the open project is asked about, nothing is lost yet", S["dirty"] and not TD().now(scene())[0]
          and any(o.name.startswith("Cube") for o in scene().objects))
    key("ESC")                                                       # (Cancel)
    return 0.8


@step
def s_cancelled():
    check("Cancel stays in the project", not TD().now(scene())[0] and live() is None)
    S["t"] = time.perf_counter()
    call("close_go", action="DRIVE", filepath="car|drive")           # Don't save
    return 0.5


@step
def s_started():
    if later("one sits at the wheel", lambda: live() is not None and OPS().HUD["live"] is not None):
        return "again"
    log(f"TIME ready to drive after {time.perf_counter() - S['t']:.1f} s: {TD().STATS}")
    S["car"] = place(TD().driven(scene()))
    check("the car stands at the start", math.dist(S["car"], (*TD().G.START[:2], 0.0)) < 0.01, str(S["car"]))
    check("it is a new project without a name", not bpy.data.filepath and TD().now(scene()) == ("car", "drive"))
    check("the view is behind it, nothing drives yet", live().waiting and view()[1].spaces.active.region_3d.view_distance < 15.0)
    check("V and H stand with the other keys", [c for c, _t, _o in OPS().rows()[-1]][-2:] == ["V", "H"], str(OPS().rows()[-1]))
    ev("UP_ARROW", "PRESS")
    return 1.0


@step
def s_drives():
    if later("it has driven 3 s", lambda: live().seconds > 3.0):
        return "again"
    grab("3_driving.png")
    check("the Up arrow drives the car", live().metres > 5.0, f"{live().metres:.1f} m")
    ev("UP_ARROW", "RELEASE")
    key("H", "h")
    return 0.6


@step
def s_home():
    check("H: back at the start", live().seconds < 1.0 and math.dist(place(TD().driven(scene())), S["car"]) < 0.5,
          f"{live().seconds:.2f} s, {place(TD().driven(scene()))}")
    S["pad"] = mod("blender.devices").made_up({p.name: 0.0 for p in mod("core.gamepad").PARTS}, "Controller 1")
    return 0.8


@step
def s_pad():
    S["pad"].raw = {"right_trigger": 1.0, "left_x": 0.0}
    S["t"], S["n"] = time.perf_counter(), 0
    return 1.0


@step
def s_pad_1():
    if later("the controller drove 60 m", lambda: live().metres > 60.0):
        return "again"
    check("the controller drives it", live().metres > 60.0 and live().device.name == "Controller 1")
    S["pad"].raw = {"right_trigger": 0.0, "left_trigger": 0.0, "a": 1.0}
    return 1.5


@step
def s_pad_2():
    if later("it stands", lambda: abs(live().speed) < 0.01):
        return "again"
    grab("4_field.png")
    mod("blender.devices").pull_out(S["pad"])
    key("RET")
    return 1.0


@step
def s_kept():
    if later("the drive is kept", lambda: len(scene().fresing.drives) == 1 and live() is None):
        return "again"
    st = OPS().STATS
    log(f"TIME {st['pictures'] / st['seconds']:.0f} pictures a second asked for, {st['tick_ms']:.2f} ms of work each")
    check("Enter keeps it, the car stands at the start again", math.dist(place(TD().driven(scene())), S["car"]) < 1e-3)
    check("the keys V and H went with the drive", not any(k in OPS().HELP for k in mod("blender.ops_test_drive").KEYS.values()))
    call("drive_add_step", "EXEC_DEFAULT")
    return 0.8


@step
def s_build():
    log("build", call("anim_build", "EXEC_DEFAULT"))
    return 1.5


@step
def s_built():
    if later("it is built", lambda: mod("blender.animation").has_keys(scene())):
        return "again"
    f = scene().frame_end
    scene().frame_set(f)
    check("Add to animation and Build & play: the car drives there", math.dist(place(TD().driven(scene())), S["car"]) > 50.0,
          str(place(TD().driven(scene()))))
    grab("5_built.png")
    call("test_drive_start", "EXEC_DEFAULT")
    return 1.0


@step
def s_again():
    if later("one sits at the wheel again", lambda: live() is not None):
        return "again"
    check("Back to the start: at the wheel again, the kept drive stays", len(scene().fresing.drives) == 1
          and math.dist(place(TD().driven(scene())), S["car"]) < 1e-3)
    key("V", "v")
    return 0.8


@step
def s_menu():
    grab("6_menu.png")
    key("ESC")                                                       # (the menu only)
    return 0.6


@step
def s_menu_1():
    check("V shows the vehicles, Esc closes only that menu", live() is not None and TD().now(scene())[0] == "car")
    call("test_drive_change", "EXEC_DEFAULT", vehicle="crane")
    return 1.4


@step
def s_asked_2():
    grab("7_question.png")
    check("a kept drive is asked about before another vehicle comes", TD().now(scene())[0] == "car" and live() is None)
    key("ESC")
    return 0.6


@step
def s_crane():
    S["t"] = time.perf_counter()
    call("close_go", action="DRIVE", filepath="crane|drive")
    return 0.6


@step
def s_crane_1():
    if later("one sits in the crane", lambda: live() is not None and TD().now(scene())[0] == "crane"):
        return "again"
    log(f"TIME crane ready after {time.perf_counter() - S['t']:.1f} s: {TD().STATS}")
    check("the crane stands on the same ground", TD().now(scene()) == ("crane", "drive"))
    ev("UP_ARROW", "PRESS")
    return 1.0


@step
def s_crane_2():
    if later("the crane drove 8 m", lambda: live().metres > 8.0):
        return "again"
    grab("8_crane.png")
    ev("UP_ARROW", "RELEASE")
    check("the crane drives", live().metres > 8.0)
    key("ESC")
    return 0.8


@step
def s_page():
    check("Esc: it stands at the start, nothing kept", live() is None and not len(scene().fresing.drives)
          and math.dist(place(TD().driven(scene()))[:2], TD().G.START[:2]) < 0.01)
    with bpy.context.temp_override(window=view()[0]):
        bpy.ops.mesh.primitive_cube_add()                            # the user's own work, no kept drive (task 0938)
        bpy.ops.ed.undo_push(message="A cube")
    call("test_drive_change", "EXEC_DEFAULT", vehicle="car")
    return 1.4


@step
def s_asked_3():
    grab("8b_question.png")
    check("work of your own is asked about too, with no kept drive", TD().now(scene())[0] == "crane" and live() is None
          and any(o.name.startswith("Cube") for o in scene().objects))
    key("ESC")
    return 0.8


@step
def s_settings():
    call("settings", "INVOKE_DEFAULT", tab="devices")
    return 1.5


@step
def s_page_1():
    if "w1" not in S:
        S["w1"] = S.pop("wide", None) or 1
    win = next((w for w in bpy.context.window_manager.windows if w != view()[0]), None)
    if later("the settings window is open", lambda: win is not None and wide(win)):
        return "again"
    grab("9_settings.png")
    call("settings_close")
    return 0.8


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
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.08
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
