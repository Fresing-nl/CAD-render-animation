"""Prep 0553bd: a picture of the 3D view's header with the prototype's level row + breadcrumb, real app under xvfb.

    PREP_BLEND=<saved stress .blend> PREP_OUT=<png> PREP_LEVEL=L2 xvfb-run … blender -p 0 0 W H --app-template
    fresing_render --python tasks/0553bd_prep/header_shot.py

Opens the project, clicks the deepest part at the level PREP_LEVEL with ``pick.click`` (the click's own work, without
the pointer), draws, and writes the screen's strip with the main 3D view's header (ImageMagick ``import``).
"""
import os
import subprocess

import bpy

OUT = os.environ["PREP_OUT"]
STATE = {"step": 0}


def step():
    s = STATE["step"]
    STATE["step"] += 1
    ctx = bpy.context
    if s == 0:
        bpy.ops.wm.open_mainfile(filepath=os.environ["PREP_BLEND"])
        return 3.0
    import addon_utils
    import importlib
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    build, logic, pick, prefs = (importlib.import_module(f"{pkg}.blender.{n}") for n in ("build", "logic", "pick",
                                                                                          "prefs"))
    if s == 1:
        prefs.get().pick_level = os.environ.get("PREP_LEVEL", "L2")
        tree = logic.cached_tree(ctx.scene)
        parts = [o for o in ctx.scene.objects if o.get(build.PROP_KIND) == "part"]
        part = max(parts, key=lambda o: len(logic.chain_of(o, tree)))
        win = ctx.window_manager.windows[0]
        area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
        reg = next(r for r in area.regions if r.type == "WINDOW")
        with ctx.temp_override(window=win, area=area, region=reg):
            pick.click(bpy.context, part, 5, 5)
        for a in win.screen.areas:
            a.tag_redraw()
        STATE["area"] = (area.x, area.y, area.width, area.height, win.height)
        return 2.0
    if s == 2:
        x, y, w, h, wh = STATE["area"]
        top = max(0, wh - (y + h) - 26)
        subprocess.run(["import", "-window", "root", "-crop", f"{w}x60+{x}+{top}", OUT], check=False)
        print("PREP_SHOT", OUT, STATE["area"], flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(step, first_interval=4.0, persistent=True)
