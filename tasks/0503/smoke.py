"""Study 0503 – quick look in a plain Blender (factory settings): the canvas of one set, a picture of the screen."""
import os
import subprocess
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "/tmp/smoke")
SET = argv[1] if len(argv) > 1 else "c"
os.makedirs(OUT, exist_ok=True)
import topdown as TD  # noqa: E402
TD.use()
import canvas as C  # noqa: E402
import sets as S  # noqa: E402
C.set_look(argv[2] if len(argv) > 2 else "wide")

STEP = [0]


def main_area():
    win = bpy.context.window_manager.windows[0]
    return win, max(win.screen.areas, key=lambda a: a.width * a.height)


def driver():
    s = STEP[0]
    STEP[0] += 1
    win, area = main_area()
    if s == 0:
        win.event_simulate(type="ESC", value="PRESS", x=500, y=500)
        win.event_simulate(type="ESC", value="RELEASE", x=500, y=500)
        C.register()
        g = S.SETS[SET]()
        C.write(g)
        area.ui_type = C.TREE
        area.spaces.active.node_tree = C.tree()
        C.build(g)
        return 0.5
    if s == 1:
        reg = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(window=win, area=area, region=reg):
            bpy.ops.node.view_all()
        area.tag_redraw()
        return 1.0
    if s == 2:
        subprocess.run(["import", "-window", "root", os.path.join(OUT, f"smoke_{SET}.png")])
        t = C.tree()
        n = t.nodes[0]
        print("[smoke] dims", [tuple(round(v) for v in x.dimensions) for x in t.nodes][:3], "fac", C.fac(),
              "times", {k: v for k, v in list(C.PIC._P["times"].items())[:20]}, "solve", C.STATE.get("solve_ms"),
              "draw", C.STATE.get("draw_ms"), "summary", C.STATE.get("summary"), flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(driver, first_interval=1.5, persistent=True)
