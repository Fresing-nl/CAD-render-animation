"""The guide's picture of the Exploded views window on a Realistic take-apart (task 1000a): the test spindle taken apart, the
pulley clicked, the line "Nothing goes through anything on the way" and Starts with. Real app, no renders:

    BLENDER_USER_RESOURCES=~/fr_user GUIDE_OUT=docs/img xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tools/guide_xviews_picture.py
"""

import importlib
import os
import subprocess
import time
import traceback

import addon_utils
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.environ.get("GUIDE_OUT", os.path.join(ROOT, "docs", "img"))
S = {"step": 0, "t": time.time()}


def mod(name):
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def main_win():
    return bpy.context.window_manager.windows[0]


def in_view():
    win = main_win()
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def ob(name):
    return next((o for o in bpy.context.scene.objects if o.get("fr_name") == name), None)


def splash_away():
    for value in ("PRESS", "RELEASE"):
        main_win().event_simulate(type="ESC", value=value)
    return 1.0


def read_the_model():
    with in_view():
        bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_sequence.step"), quality="draft")
    return 1.0


def open_the_window():
    if ob("SPINDLE.UNIT") is None:
        if time.time() - S["t"] > 180:
            raise RuntimeError("the test model did not come in")
        S["step"] -= 1
        return 1.0
    v = bpy.context.scene.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Spindle taken apart", ob("SPINDLE.UNIT")["fr_uid"], "REALISTIC"
    with in_view():
        bpy.ops.fresing.xv_window("INVOKE_DEFAULT")
    return 2.0


def explode():
    with in_view():
        bpy.ops.fresing.xv_explode()
    mod("blender.xviews").state().current = ob("PULLEY")["fr_uid"]
    return 3.0


def picture():
    full = os.path.join(bpy.app.tempdir, "full.png")
    subprocess.run(["import", "-window", "root", full], check=True)
    w, mw = mod("blender.form_window").windows("fresing.xv_window")[0], main_win()
    top = mw.y + mw.height - (w.y + w.height)
    subprocess.run(["convert", full, "-crop", f"{w.width}x{min(w.height, 710)}+{w.x}+{top}", "+repage",
                    os.path.join(OUT, "xviews_realistic.png")], check=True)
    print("[GUIDE] xviews_realistic.png")
    bpy.ops.wm.quit_blender()


STEPS = [splash_away, read_the_model, open_the_window, explode, picture]


def run():
    fn = STEPS[S["step"]]
    S["step"] += 1
    try:
        return fn()
    except Exception:
        traceback.print_exc()
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(run, first_interval=3.0)
