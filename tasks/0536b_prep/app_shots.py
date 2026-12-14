"""Prep P0536b: the prototype in the real app (branch prep/0536b-units-choice) – pictures of Fresing > Units ▸ and
Settings > Units, Metric -> Imperial, and undo after a switch. Not a test of the app (never run by ci_real_app.py).

    ~/venv/bin/python tools/web_install_app.py --user <dir>
    BLENDER_USER_RESOURCES=<dir> UITEST_OUT=<out> FRESING_WELCOME_TEST= xvfb-run -a -s "-screen 0 1920x1080x24" \\
        blender --app-template fresing_render --enable-event-simulate -p 0 0 1920 1080 \\
        --python tasks/0536b_prep/app_shots.py
"""
import os
import subprocess

import bpy

OUT = os.environ.get("UITEST_OUT", "/tmp/units_shots")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "app_shots.log"), "w")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[SHOTS]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def mod(name):
    import importlib
    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def shot(name):
    p = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", p], check=False)
    log("shot", p)
    return p


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def main_ctx():
    sm = mod("blender.ops_setup")
    win = next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region)


STEP = {"i": 0}


def esc():
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS")
    win.event_simulate(type="ESC", value="RELEASE")


def steps():
    UC = mod("blender.units_choice")
    sc = bpy.context.scene
    yield esc
    yield lambda: None

    def undo_check():
        with main_ctx():
            bpy.ops.mesh.primitive_cube_add(size=0.1)
            bpy.ops.ed.undo_push(message="cube")
            bpy.ops.fresing.units_use(name="Imperial")
            log("after switch:", bpy.context.scene.unit_settings.length_unit)
            bpy.ops.ed.undo()
            log("after undo:", bpy.context.scene.unit_settings.length_unit, "cube there:",
                any(o.name.startswith("Cube") for o in bpy.context.scene.objects))
            bpy.ops.ed.redo()
            log("after redo:", bpy.context.scene.unit_settings.length_unit)
            bpy.ops.fresing.units_use(name="Metric")
    yield undo_check

    def open_menu():
        with main_ctx():
            bpy.ops.wm.call_menu(name="TOPBAR_MT_fresing")
    yield open_menu
    yield lambda: shot("01_fresing_menu")
    yield esc

    def open_units_menu():
        with main_ctx():
            bpy.ops.wm.call_menu(name="TOPBAR_MT_fresing_units")
    yield open_units_menu
    yield lambda: shot("02_units_menu_metric")
    yield esc

    def settings():
        with main_ctx():
            bpy.ops.fresing.settings(tab="units")
    yield settings
    yield redraw
    yield lambda: None
    yield lambda: shot("03_settings_units_metric")

    def imperial():
        bpy.ops.fresing.units_use(name="Imperial")
        log("imperial:", bpy.context.scene.unit_settings.length_unit, mod("core.units").show(0.0135, "size"))
        redraw()
    yield imperial
    yield lambda: None
    yield lambda: shot("04_settings_units_imperial")

    def changed():
        w = bpy.context.window_manager.fresing_units
        w.unit_distance = "m"
        w.decimal = "COMMA"
        redraw()
    yield changed
    yield lambda: None
    yield lambda: shot("05_settings_units_changed_comma")

    def menu_changed():
        with main_ctx():
            bpy.ops.wm.call_menu(name="TOPBAR_MT_fresing_units")
    yield menu_changed
    yield lambda: shot("06_units_menu_changed")
    yield esc

    def back():
        bpy.ops.fresing.units_use(name="Metric")
        bpy.context.window_manager.fresing_units.decimal = "FOLLOW"
        log("back:", bpy.context.scene.unit_settings.length_unit, "file there:", os.path.exists(UC.path()))
    yield back


GEN = {"g": None}


def tick():
    try:
        next(GEN["g"])()
    except StopIteration:
        log("done")
        bpy.ops.wm.quit_blender()
        return None
    except Exception as exc:  # noqa: BLE001
        import traceback
        log("ERROR", exc, traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None
    return 1.5


def start():
    GEN["g"] = steps()
    bpy.app.timers.register(tick, first_interval=6.0)


start()
