"""Real-app test, task 0811: Hide selected, Show all, Remove for good and Restore set all their parts in one go with
Blender's own Hide underneath. In the real app: each is ONE undo step (Ctrl+Z as a key over the 3D view), the selection
and the active part are as the old way left them, and it also works from a window without a 3D view (the Settings window).

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_hide.py
ui_test_hide.log goes to $UITEST_OUT (default ~/fresing_ui_test_hide).
"""

META = {
    "key": "hide",
    "checks": 15,
    "run": "app",
    "about": ("Real app: Hide, Show all, Remove for good and Restore in one go – one Ctrl+Z each, selection kept, also from a "
              "window without a 3D view (ui_test_hide.py)"),
}

import importlib
import os
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_hide"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_hide.log"), "w")
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
RESULTS = []
STEPS = []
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
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def main_window():
    setup = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not setup.is_setup_window(w))


def view():
    win = main_window()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def undo_key(redo=False):
    win, _area, region = view()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    for value in ("PRESS", "RELEASE"):
        win.event_simulate(type="Z", value=value, ctrl=True, shift=redo, x=x, y=y)


def parts():
    B = mod("blender.build")
    return [o for o in main_window().scene.objects if o.get(B.PROP_KIND) in B.MODEL_KINDS]


def hidden():
    vl = main_window().view_layer
    return sum(o.hide_get(view_layer=vl) and o.hide_viewport and o.hide_render for o in parts())


def look():
    vl = main_window().view_layer
    return {"hidden": hidden(), "selected": sorted(o.name for o in vl.objects.selected),
            "active": vl.objects.active.name if vl.objects.active else "", "mark": main_window().scene.get("mark")}


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, _r = view()
    for value in ("PRESS", "RELEASE"):                       # the splash swallows keys
        win.event_simulate(type="ESC", value=value, x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():                                              # (a step of its own: the Esc would cancel it)
    L = mod("blender.logic")
    L.EYES_FEW = L.FLAGS_FEW = 0                             # the crane is small: always in one go
    main_window().scene.fresing.out_folder = tempfile.mkdtemp()
    with override():
        bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    S["t"] = time.time()
    return 1.0


@step
def s_imported():
    if main_window().scene.fresing.model_count == 0 and time.time() - S["t"] < 180:
        return "again"
    check("the test crane is imported and shown", len(parts()) > 10 and hidden() == 0, f"{len(parts())} objects")
    vl = main_window().view_layer
    root = mod("blender.build").model_roots(main_window().scene)[0]
    keep = next(o for o in parts() if o.type == "MESH")
    for o in list(vl.objects.selected):
        o.select_set(False, view_layer=vl)
    for o in (root, keep):
        o.select_set(True, view_layer=vl)
    vl.objects.active = root
    return 0.5


def ready(n):
    """Two steps before the click: one Ctrl+Z too many would show in the mark."""
    sc = main_window().scene
    for k in (0, 1):
        sc["mark"] = n + k
        with override():
            bpy.ops.ed.undo_push(message=f"Ready {n + k}")


def a_round(label, op, n, before, after):
    """The button, Ctrl+Z, Ctrl+Shift+Z: how many parts are hidden after each (``before`` / ``after``: 0 or all)."""
    def press():
        ready(n)
        S["was"] = look()
        with override():
            S["r"] = getattr(bpy.ops.fresing, op)("EXEC_DEFAULT", True)
        S["done"] = look()
        return 0.5

    def undo():
        want = len(parts()) if after else 0
        check(f"{label}: all parts in one go", S["r"] == {"FINISHED"} and S["done"]["hidden"] == want, str(S["done"]))
        undo_key()
        return 1.0

    def redo():
        check(f"{label}: one Ctrl+Z takes back exactly that", look() == S["was"], f"{look()} – was {S['was']}")
        undo_key(redo=True)
        return 1.0

    def back():
        got = look()
        check(f"{label}: Ctrl+Shift+Z does it again, the active part stays", got["hidden"] == S["done"]["hidden"]
              and got["active"] == S["was"]["active"], str(got))
        return 0.3
    for f in (press, undo, redo, back):
        f.__name__ = f"{op}_{f.__name__}"
        STEPS.append(f)


a_round("Hide", "hide_selected", 10, False, True)
a_round("Show all", "show_all", 20, True, False)


@step
def s_select_again():
    vl = main_window().view_layer
    for o in parts():
        o.select_set(True, view_layer=vl)
    return 0.3


a_round("Remove for good", "exclude_selected", 30, False, True)
a_round("Restore", "restore_excluded", 40, True, False)


@step
def s_settings():
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT")
    return 1.5


@step
def s_from_settings():
    win = next((w for w in bpy.context.window_manager.windows if w != main_window()), None)
    root = mod("blender.build").model_roots(main_window().scene)[0]
    area = win.screen.areas[0] if win else None
    was = area.type if area else ""
    if win:
        area.type = "TEXT_EDITOR"                            # a window without any 3D view
        with bpy.context.temp_override(window=win):
            mod("blender.logic").set_hidden(root, True)
        area.type = was
    check("from a window without a 3D view", win is not None and hidden() == len(parts()), f"{hidden()} hidden")
    with override():
        bpy.ops.fresing.show_all("EXEC_DEFAULT", True)
    check("and everything shows again", hidden() == 0)
    return 0.5


@step
def s_finish():
    ok = sum(r[1] for r in RESULTS)
    log(f"RESULT {ok}/{len(RESULTS)} passed")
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
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
sys.stdout.flush()
