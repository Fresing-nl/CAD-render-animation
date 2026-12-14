"""C4 (0404): "Make the fine sea" is a modal job with no cancel(); opening another project while it runs ends the
modal (Blender drops modal handlers on a file load) but sea_detail._STATE["running"] stays True – so in the next
project the Make button is greyed for good ("running"), the panel shows a Cancel that does nothing, until the app
restarts. Real Blender:
  xvfb-run -a ~/blender-5.2.3/blender-5.2.3-linux-x64/blender --factory-startup --python tasks/0666/proofs/C/c4_fine_sea_stuck_after_open.py
"""
import os, sys, tempfile
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path.insert(0, REPO)
import bpy
import fresing_render
fresing_render.register()
from fresing_render.blender import sea_detail

TMP = tempfile.mkdtemp(prefix="c4_")
OTHER = os.path.join(TMP, "other.blend")
sea_detail._CACHE_IN.append(os.path.join(TMP, "cache"))
bpy.ops.wm.save_as_mainfile(filepath=OTHER, copy=True)
step = [0]


def ctx():
    w = bpy.context.window_manager.windows[0]
    return bpy.context.temp_override(window=w, screen=w.screen, area=w.screen.areas[0])


def tick():
    step[0] += 1
    sc = bpy.context.scene
    if step[0] == 1:
        sc.fresing.background = "SEA"
        sc.fresing.sea.type = "NORTH_SEA"
        sc.fresing.sea.quality = "MEDIUM"
        print("C4 plan:", sea_detail.plan_of(sc) is not None)
        with ctx():
            print("C4 make:", bpy.ops.fresing.sea_fine_make("EXEC_DEFAULT"))
        return 1.5
    if step[0] == 2:
        print(f"C4 while making: running={sea_detail.running()} progress={sea_detail.progress():.2f}")
        bpy.ops.wm.open_mainfile(filepath=OTHER)
        return 2.0
    if step[0] == 3:
        sc = bpy.context.scene
        p1 = sea_detail.progress()
        sc.fresing.background = "SEA"
        sc.fresing.sea.type = "NORTH_SEA"
        with ctx():
            can = bpy.ops.fresing.sea_fine_make.poll()
        print(f"C4 after opening another project: running={sea_detail.running()} progress={p1:.2f} "
              f"Make can be pressed: {can}; panel state: {sea_detail.status(sc)[0]}")
        return 2.0
    if step[0] == 4:
        print(f"C4 two seconds later: running={sea_detail.running()} progress={sea_detail.progress():.2f}")
        with ctx():
            bpy.ops.fresing.sea_fine_cancel()
        return 1.0
    print(f"C4 after Cancel: running={sea_detail.running()}")
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(tick, first_interval=1.0, persistent=True)
