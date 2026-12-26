"""Task 0553b: pictures of the 3D view's header with the level row and the breadcrumb (real app under xvfb).

    BLENDER_USER_RESOURCES=~/fr_user PICK_OUT=<png> PICK_LEVEL=L1 PICK_FULL=0 xvfb-run -a -s "-screen 0 W x 1000x24" blender
        -p 0 0 W 1000 --app-template fresing_render --python tools/pick_row_pictures.py

Imports the test crane, clicks the trolley's wheel at the row PICK_LEVEL (the click's own work without the pointer,
``pick.click``), draws, and writes the strip with the main 3D view's header (ImageMagick ``import``). PICK_FULL=1 =
Full access (Blender's whole header), PICK_NAMES="a,b,c" renames the chain's objects (long names: the fold). Prints
PICK_SHOT with the area, the header's size and the plan (shown / folded).
"""
import importlib
import math
import os
import subprocess

import bpy

OUT = os.environ["PICK_OUT"]
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
STATE = {"step": 0, "t": 0}


def mod(name):
    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(f"{pkg}.{name}")


def win_override():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    reg = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, reg


def step():
    s = STATE["step"]
    ctx = bpy.context
    if s == 0:
        STATE["step"] = 1
        ctx.preferences.system.use_region_overlap = False
        with ctx.temp_override(window=ctx.window_manager.windows[0]):
            try:
                bpy.ops.fresing.first_setup_skip("EXEC_DEFAULT")       # a new settings folder starts with the set-up
            except Exception:  # noqa: BLE001
                pass
            bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
            bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
        return 2.0
    if s == 1:
        if ctx.scene.fresing.model_count == 0:
            STATE["t"] += 1
            return 2.0 if STATE["t"] < 90 else None
        STATE["step"] = 2
        return 2.0
    if s == 2:
        STATE["step"] = 3
        build, logic, pick, lock = (mod(f"blender.{n}") for n in ("build", "logic", "pick", "lock"))
        if os.environ.get("PICK_FULL") == "1":
            mod("blender.workspaces").switch(ctx.scene, "Full access")
        pick.set_row(os.environ.get("PICK_LEVEL", "L1"), create=True)
        wheel = next(o for o in ctx.scene.objects if o.get(build.PROP_NAME) == "WHEEL")
        names = [n for n in os.environ.get("PICK_NAMES", "").split(",") if n]
        chain = logic.chain_of(wheel, logic.cached_tree(ctx.scene))
        for o, n in zip(chain, names):
            o[build.PROP_NAME] = n
        win, area, reg = win_override()
        with ctx.temp_override(window=win, area=area, region=reg):
            pick.click(bpy.context, wheel, 5, 5)
        if os.environ.get("PICK_DEEP"):      # the crane's chain is short: an invented deep one for the header's width
            fake = [bpy.data.objects.new(n, None) for n in ("OSS-TOPSIDE-M01", "MEZZANINE DECK EL+12",
                    "SWITCHGEAR ROOM S1", "SWITCHGEAR LINEUP 33 kV", "SWG CABINET E1000", "SWG CABINET BODY E1000",
                    "BUSBAR SUPPORT")]
            real = pick.picked_depth

            def deep(context):
                r = real(context)
                return None if r is None else (r[0], fake, int(os.environ["PICK_DEEP"]))
            pick.picked_depth = deep
        for a in win.screen.areas:
            a.tag_redraw()
        return 2.0
    if s == 3:
        STATE["step"] = 4
        win, area, reg = win_override()
        head = next(r for r in area.regions if r.type == "HEADER")
        ph = mod("blender.pick_header")
        pick = mod("blender.pick")
        with ctx.temp_override(window=win, area=area, region=head):
            got = pick.picked_depth(bpy.context)
            shown, folded = ph.plan(bpy.context, got[1], got[2])[0] if got else (None, None)
        top = max(0, win.height - (head.y + head.height))
        x, w = area.x, area.width
        subprocess.run(["import", "-window", "root", "-crop", f"{w}x{head.height}+{x}+{top}", OUT], check=False)
        print("PICK_PX", {t: round(ph.text_px(t), 1) for t in ("Pick:", "Part", "Sub", "1", "Top", "OSS-TOPSIDE-M01", "BUSBAR SUPPORT", "›", "…")},
              flush=True)
        print("PICK_SHOT", OUT, (area.width, head.width, head.height), shown, folded, flush=True)
        bpy.ops.wm.quit_blender()
        return None
    return None


bpy.app.timers.register(step, first_interval=4.0, persistent=True)
