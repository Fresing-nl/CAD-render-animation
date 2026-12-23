"""Task 0833a: what one mouse step costs in the Lifting gear window while a number of a node is dragged (its WLL, 60
steps: the set written, solved, the header and the canvas asked what they show), as the window with a screen does it.

    ~/venv/bin/python tasks/0833/drag.py [<repository folder>]"""
import os
import statistics
import sys
import time
from types import SimpleNamespace

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else
                       os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
os.chdir(ROOT)
sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
import bpy  # noqa: E402
import test_lifting_ratings_0689_app as R  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import gear_nodes as GN  # noqa: E402
from fresing_render.blender import gear_window as GW  # noqa: E402

try:
    from fresing_render.blender import gear_rating as RT
    RT.bpy = SimpleNamespace(app=SimpleNamespace(background=False, timers=bpy.app.timers), data=bpy.data)
except ImportError:
    RT = None


def drag(ld, what):
    g = GN.graph(ld)
    leg = next(n["id"] for n in g.nodes if n["kind"] in ("chain", "round_sling", "wire"))
    ms = []
    for i in range(60):
        g = GN.graph(ld)
        g.node(leg)["wll"] = 3.0 + 0.01 * i
        t = time.perf_counter()
        GN.set_graph(ld, g)
        GN.solve(GN.graph(ld), ld)
        for _ in range(3):                             # the header, the canvas under and over the nodes
            GN.summary_now() if RT else GN.summary_look()
        ms.append((time.perf_counter() - t) * 1000)
    print(f"{what}: {statistics.median(ms):.2f} ms a step, the slowest {max(ms):.1f} ms")
    if RT:
        t = time.perf_counter()
        RT._TIMER["at"] = 0.0
        RT.settle()
        print(f"{what}: once the mouse rests {1000 * (time.perf_counter() - t):.0f} ms - {GN.STATE['summary'][:90]}")


_sc, _c, ld = R._case_b()
GW.set_load(ld)
drag(ld, "4 legs, the CoG off centre")
