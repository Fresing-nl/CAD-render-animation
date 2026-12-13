"""Real-app test, started without the Fresing Render layout (task 0563).

Blender's crash box's Restart starts the app's own Blender without ``--app-template fresing_render``. This test is
started the same way by ``tools/ci_real_app.py`` (key ``applayout``): Blender's program in a made-up install folder
(``installed.txt`` beside it), the extension on, no app template. It checks: the left panel draws the line "Started
without the Fresing Render layout"; Open Fresing Render's command (``FRESING_APP_LAYOUT_DRY``: worked out, nothing is
closed or started) names the same program, ``--app-template fresing_render`` and the saved project; New project (File >
New) takes the app template, opens the Fresing start (no cube, millimetres, Cycles) and the line goes.

    FRESING_APP_LAYOUT_DRY=1 xvfb-run -a -s "-screen 0 1800x1400x24" <install>/blender-dir/blender \\
        --enable-event-simulate --python tools/ui_test_app_layout.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "applayout",
    "checks": 19,
    "run": "app",
    "about": ("Real app: started without the app's layout (as Blender's crash box's Restart does) from a made-up "
              "install folder – the left panel's line, Open Fresing Render's command with --app-template, New project "
              'opens the Fresing start (ui_test_app_layout.py)'),
}

import os
import tempfile
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_app_layout"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_app_layout.log"), "w")
RESULTS = []
STATE = {}
TMP = tempfile.mkdtemp(prefix="fr_app_layout é ")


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


def view():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return win, area


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    check("the extension is on", pkg() is not None)
    check("started without the app template", (bpy.context.preferences.app_template or "") == "",
          repr(bpy.context.preferences.app_template))
    A = mod("blender.app_layout")
    check("this Blender is the app's own (its install folder)", bool(A.app_folder(bpy.app.binary_path)),
          bpy.app.binary_path)
    check("the app template is installed", A._installed())
    check("the rule says: started without the layout", A.started_without())
    win, area = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # Blender's splash
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    win, area = view()
    area.spaces.active.show_region_toolbar = True
    STATE["drawn"] = mod("blender.ui_app_layout").DRAWN["line"]
    redraw()
    return 1.0


@step
def s_line():
    U = mod("blender.ui_app_layout")
    win, area = view()
    region = next(r for r in area.regions if r.type == "TOOLS")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        check("the line's panel shows in the left panel", U.FRESING_PT_app_layout.poll(bpy.context))
    check("the line is drawn: Started without the Fresing Render layout", U.DRAWN["line"] > 0, str(U.DRAWN))
    order = [c.__name__ for c in __import__("importlib").import_module(pkg())._all_classes() if getattr(c, "_fr_left", False)]
    check("... above the update notice", order.index("FRESING_PT_app_layout") < order.index("FRESING_PT_update"))
    os.system(f'import -window root "{os.path.join(OUT, "line.png")}"')
    return 0.3


@step
def s_button():
    A = mod("blender.app_layout")
    path = os.path.join(TMP, "Kraan é.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    win, area = view()
    region = next(r for r in area.regions if r.type == "TOOLS")
    with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
        r = bpy.ops.fresing.open_app_layout("INVOKE_DEFAULT")
    cmd = A.STATE["command"]
    check("Open Fresing Render ran (nothing restarted: dry run)", r == {"FINISHED"} and A.STATE["starts"] == 0, str(r))
    check("its command starts the same program", bool(cmd) and os.path.realpath(cmd[0]) ==
          os.path.realpath(bpy.app.binary_path), str(cmd[:1]))
    check("its command carries --app-template fresing_render", cmd[1:3] == ["--app-template", "fresing_render"],
          str(cmd))
    check("its command opens the project again", cmd[-1:] == [path], str(cmd))
    check("still running (the window was not closed)", len(bpy.context.window_manager.windows) >= 1)
    return 0.3


@step
def s_new_project():
    q = mod("blender.quiet")
    check("New project takes the app template here", q.template() == "fresing_render", q.template())
    win, area = view()
    with bpy.context.temp_override(window=win, screen=win.screen, area=area):
        bpy.ops.wm.read_homefile("EXEC_DEFAULT", app_template=q.template())
    return 2.0


@step
def s_new_project_ok():
    A = mod("blender.app_layout")
    sc = bpy.context.scene
    check("New project opened the Fresing start (the app template is in use)",
          bpy.context.preferences.app_template == "fresing_render", repr(bpy.context.preferences.app_template))
    check("... without Blender's cube", "Cube" not in bpy.data.objects, str(list(bpy.data.objects.keys())))
    check("... in millimetres with Cycles", sc.unit_settings.length_unit == "MILLIMETERS"
          and sc.render.engine == "CYCLES", f"{sc.unit_settings.length_unit} {sc.render.engine}")
    check("the extension is still on", pkg() is not None and hasattr(bpy.types, "FRESING_PT_app_layout"))
    check("the line is gone", not A.started_without())
    return 0.3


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
