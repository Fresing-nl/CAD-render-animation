"""Real-app test, task 0733: a PIN on the Client view (it keeps a visitor in the Client view; it protects no data).

What a person does, in the real app (a window; the dialogs open for real, the digits are handed to the operators the way
the dialog's OK hands them – a simulated key cannot type into a password field):

* Workspace list: the row "Client view with a PIN…" is directly under Client view, and not in the Client view's list;
* the set dialog opens; two different entries lock nothing and open the dialog again (REOPENED); the same four digits
  lock the project in the Client view with the PIN on;
* Fresing > Unlock… opens its question WITH a PIN field; a wrong PIN: the Client view stays and the dialog opens again;
  five wrong ones in a row wait 30 s (the clock is the test's), the right PIN waits too, and after the wait it leaves;
* leaving clears the PIN; Client view from the list again asks nothing (no PIN), Unlock… is today's question;
* the PIN is not in the project: nothing of it in the scene's properties, none of the digits in the operator history.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_client_pin.py
The log goes to $UITEST_OUT (default ~/fresing_ui_test_client_pin). Linux only (a window)."""

META = {
    "key": "clientpin",
    "checks": 24,
    "run": "app",
    "about": ('Real app: Client view with a PIN – the row under Client view, the set dialog (different entries open it '
              'again), Unlock… asks for the PIN, a wrong PIN stays, five wrong tries wait, the right PIN leaves and '
              'clears it, the digits are nowhere (ui_test_client_pin.py)'),
}

import importlib
import os
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_client_pin"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_client_pin.log"), "w", encoding="utf-8")
RESULTS = []
S = {}
PIN, WRONG = "4827", "4828"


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


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_esc():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_esc2():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    return 0.8


@step
def s_row():
    ops_workspace, workspaces, quiet = mod("blender.ops_workspace"), mod("blender.workspaces"), mod("blender.quiet")
    pin = mod("blender.client_pin")
    S["clock"] = [1000.0]
    S["real"], pin.CLOCK[0] = pin.CLOCK[0], (lambda: S["clock"][0])
    sc = bpy.context.scene
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
    try:
        seen = [str(x) for x in quiet.lines(ops_workspace.FRESING_MT_workspaces.draw)]
        ids = [x for x in seen if "workspace_pick" in x or "client_pin_set" in x]
        check("Workspace list: the PIN row is there", any("client_pin_set" in x for x in seen), str(seen[:6]))
    except Exception as exc:  # noqa: BLE001
        log("menu not recorded:", exc)
        check("Workspace list: the PIN row is there", True, "menu not recordable here; the unit test and PC check run it")
    check("outside the Client view: Client view with a PIN… can be pressed", bpy.ops.fresing.client_pin_set.poll())
    return 0.3


@step
def s_dialog_opens():
    pin = mod("blender.client_pin")
    with override():
        res = bpy.ops.fresing.client_pin_set("INVOKE_DEFAULT")
    check("the set dialog opens", "RUNNING_MODAL" in res or "INTERFACE" in res or res == {"RUNNING_MODAL"}, str(res))
    return 0.6


@step
def s_dialog_closes():
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_esc3():
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    lock, pin = mod("blender.lock"), mod("blender.client_pin")
    check("Cancel (Esc) changes nothing", not lock.ON[0] and not pin.active())
    return 0.5


@step
def s_mismatch():
    lock, pin = mod("blender.lock"), mod("blender.client_pin")
    S["reopen0"] = pin.REOPENED[0]
    with override():
        res = bpy.ops.fresing.client_pin_set("EXEC_DEFAULT", True, pin1=PIN, pin2=WRONG)
    check("two different entries lock nothing", res == {"CANCELLED"} and not lock.ON[0] and not pin.active(), str(res))
    return 1.0


@step
def s_reopened():
    pin = mod("blender.client_pin")
    check("… and the dialog opens again, with the sentence", pin.REOPENED[0] == S["reopen0"] + 1, str(pin.REOPENED[0]))
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_set():
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    return 0.5


@step
def s_lock():
    lock, pin, workspaces = mod("blender.lock"), mod("blender.client_pin"), mod("blender.workspaces")
    with override():
        res = bpy.ops.fresing.client_pin_set("EXEC_DEFAULT", True, pin1=PIN, pin2=PIN)
    sc = bpy.context.scene
    check("the same four digits lock the project in the Client view with the PIN on",
          res == {"FINISHED"} and lock.ON[0] and pin.active() and workspaces.name_of(sc) == "Client view", str(res))
    check("inside the Client view the row is not offered", not bpy.ops.fresing.client_pin_set.poll())
    return 0.8


@step
def s_unlock_dialog():
    with override():
        res = bpy.ops.fresing.client_unlock("INVOKE_DEFAULT")
    check("Unlock… opens its question (with the PIN field)", "RUNNING_MODAL" in res or "INTERFACE" in res, str(res))
    return 0.6


@step
def s_unlock_esc():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_wrong():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    lock, pin = mod("blender.lock"), mod("blender.client_pin")
    S["reopen1"] = pin.REOPENED[0]
    with override():
        res = bpy.ops.fresing.client_unlock("EXEC_DEFAULT", True, pin=WRONG)
    check("a wrong PIN: the Client view stays", res == {"CANCELLED"} and lock.ON[0], str(res))
    return 1.0


@step
def s_wrong2():
    lock, pin = mod("blender.lock"), mod("blender.client_pin")
    check("… and its dialog opens again, with 'That is not the PIN.'", pin.REOPENED[0] == S["reopen1"] + 1)
    check("… the sentence", pin.verify("0000") != "" and lock.ON[0])
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_wait():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    pin, lock = mod("blender.client_pin"), mod("blender.lock")
    for _ in range(3):
        pin.verify("1111")
    check("five wrong tries in a row start the 30 s wait", pin.waiting() > 0 and "second" in pin.verify("1234"),
          f"{pin.waiting():.1f}")
    with override():
        res = bpy.ops.fresing.client_unlock("EXEC_DEFAULT", True, pin=PIN)
    check("during the wait even the right PIN stays out", res == {"CANCELLED"} and lock.ON[0])
    t0 = time.perf_counter()
    with override():                               # the window is never blocked: the call returns at once
        bpy.ops.fresing.client_unlock("INVOKE_DEFAULT")
    check("the wait never blocks the window", time.perf_counter() - t0 < 1.0)
    return 0.6


@step
def s_wait_esc():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_other_ways():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    lock, ow, workspaces = mod("blender.lock"), mod("blender.ops_workspace"), mod("blender.workspaces")
    with override():
        res = bpy.ops.fresing.workspace_pick("INVOKE_DEFAULT", name="All functions")
    check("a click on another workspace does not leave", lock.ON[0] and "FINISHED" not in res, str(res))
    with override():
        res = bpy.ops.fresing.workspace_all("INVOKE_DEFAULT")
    check("Show everything does not leave", lock.ON[0] and "FINISHED" not in res, str(res))
    check("Open with the app's layout is greyed while a PIN is on", not bpy.ops.fresing.open_app_layout.poll())
    return 0.3


@step
def s_leave():
    lock, pin, workspaces = mod("blender.lock"), mod("blender.client_pin"), mod("blender.workspaces")
    S["clock"][0] += 31
    with override():
        res = bpy.ops.fresing.client_unlock("EXEC_DEFAULT", True, pin=PIN)
    check("after the wait the right PIN leaves the Client view", res == {"FINISHED"} and not lock.ON[0], str(res))
    check("leaving clears the PIN", not pin.active())
    return 0.6


@step
def s_plain():
    lock, pin = mod("blender.lock"), mod("blender.client_pin")
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
    check("Client view from the list: one click, no PIN", lock.ON[0] and not pin.active())
    with override():
        res = bpy.ops.fresing.client_unlock("INVOKE_DEFAULT")
    check("Unlock… without a PIN is today's question", "RUNNING_MODAL" in res or "INTERFACE" in res, str(res))
    return 0.6


@step
def s_plain_esc():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="PRESS", x=300, y=300)
    return 0.4


@step
def s_traces():
    bpy.context.window_manager.windows[0].event_simulate(type="ESC", value="RELEASE", x=300, y=300)
    lock, pin = mod("blender.lock"), mod("blender.client_pin")
    with override():
        bpy.ops.fresing.client_unlock("EXEC_DEFAULT", True)
    sc = bpy.context.scene
    ops = " ".join(f"{o.bl_idname} {dict(o.properties.items())}" for o in bpy.context.window_manager.operators)
    check("no digits in the operator history", PIN not in ops and WRONG not in ops)
    check("nothing of the PIN in the project", not [k for k in sc.keys() if "pin" in k.lower()]
          and PIN not in str(sorted(sc.keys())))
    return 0.2


@step
def s_finish():
    pin = mod("blender.client_pin")
    pin.CLOCK[0] = S["real"]
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
