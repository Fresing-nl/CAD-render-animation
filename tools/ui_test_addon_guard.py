"""Real-app test, task 0783: a code add-on is on - one line at start, and the Client view stays off.

In the real app (a window): the plain app has no listening port and no line (no false alarm); a stand-in add-on that
opens a port is switched on; the app's own start-up check finds it and the left panel says so; picking Client view
from the Workspace list is refused with the add-on's name; with the add-on off the line goes and Client view opens.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_addon_guard.py
The log and pictures go to $UITEST_OUT (default ~/fresing_ui_test_addon_guard). Linux only (a window)."""

META = {
    "key": "addonguard",
    "checks": 10,
    "run": "app",
    "about": ('Real app: a code add-on on (a stand-in that opens a port) - no line without it, the start-up check '
              'finds it, the left panel says so, Client view stays off, and comes back when it is off '
              '(ui_test_addon_guard.py)'),
}

import importlib
import os
import subprocess
import sys
import tempfile
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_addon_guard"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_addon_guard.log"), "w", encoding="utf-8")
RESULTS = []
S = {"waited": 0.0}
STANDIN = '''bl_info = {"name": "Stand-in server", "blender": (5, 0, 0), "category": "System"}
import socket
SOCK = []
def register():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(1); SOCK.append(s)
def unregister():
    while SOCK:
        SOCK.pop().close()
'''
NAME = "standin_server_addon"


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


def override():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def texts():
    with override():
        return [t for _i, t in mod("blender.ui_left").messages(bpy.context)]


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_esc():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_plain():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    guard = mod("blender.addon_guard")
    ports = mod("core.addon_guard").listening_ports()
    check("the plain app listens on no port", not ports, str(ports))
    check("... and has nothing to say", guard.check() == "" and not guard.line(), guard.FOUND["text"])
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    return 0.3


@step
def s_enable():
    import addon_utils
    folder = tempfile.mkdtemp()
    with open(os.path.join(folder, NAME + ".py"), "w", encoding="utf-8") as f:
        f.write(STANDIN)
    sys.path.insert(0, folder)
    addon_utils.enable(NAME, default_set=True)
    check("the stand-in add-on is on and listens", mod("core.addon_guard").listening_ports() != set())
    # as at the next start: the app's own timers look (register() sets them)
    mod("blender.addon_guard")._later()
    return 0.5


@step
def s_wait():
    guard = mod("blender.addon_guard")
    if not guard.FOUND["text"] and S["waited"] < 30:
        S["waited"] += 1
        STEPS.insert(_i[0] + 1, s_wait)
        return 1.0
    check("the start-up check finds it by itself", "Stand-in server" in guard.FOUND["text"], guard.FOUND["text"])
    return 1.0


@step
def s_line():
    lines = texts()
    check("the left panel says it in one line", any("Stand-in server" in t and "reach your project!" in t
                                                    for t in lines), str(lines)[:200])
    for area in bpy.context.window_manager.windows[0].screen.areas:
        area.tag_redraw()
    return 1.0


@step
def s_line_shot():
    shot("warning")
    return 0.5


@step
def s_refused():
    lock, workspaces = mod("blender.lock"), mod("blender.workspaces")
    with override():
        res = bpy.ops.fresing.workspace_pick("INVOKE_DEFAULT", name="Client view")
    check("Client view stays off", res == {"CANCELLED"} and not lock.ON[0]
          and workspaces.name_of(bpy.context.scene) != "Client view", str(res))
    return 1.0


@step
def s_refused_shot():
    shot("refused")
    why = mod("blender.addon_guard").refusal()
    check("... with the add-on's name", why.startswith("Client view stays off.") and "Add-on 'Stand-in server'" in why, why[:90])
    return 0.3


@step
def s_off():
    import addon_utils
    addon_utils.disable(NAME, default_set=True)
    guard = mod("blender.addon_guard")
    check("the line goes with the add-on", not guard.line() and not any("Stand-in" in t for t in texts()))
    return 0.5


@step
def s_client():
    lock = mod("blender.lock")
    with override():
        res = bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    check("Client view opens again", res == {"FINISHED"} and lock.ON[0], str(res))
    with override():
        bpy.ops.fresing.client_unlock("EXEC_DEFAULT", True)
    check("... and Unlock… leaves it", not lock.ON[0])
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
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
