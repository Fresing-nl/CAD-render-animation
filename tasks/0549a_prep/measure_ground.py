"""Prep 0549a: the ground read from the theme, Dark and Blender Light, and its cost (bpy as a module).
Run: ~/venv/bin/python tasks/0549a_prep/measure_ground.py"""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from fresing_render.blender import ui_colours as B  # noqa: E402
from fresing_render.core import ui_colours as U  # noqa: E402

PRESET = os.path.join(bpy.utils.resource_path("LOCAL"), "scripts", "presets", "interface_theme", "Blender_Light.xml")


def timed(f, n=2000):
    t = time.perf_counter()
    for _ in range(n):
        f()
    return (time.perf_counter() - t) / n * 1e6


g = B.read()
print("dark read:", g, "== DARK:", g == U.DARK)
print(f"read() {timed(B.read):.1f} us, palette() kept {timed(B.palette):.1f} us, "
      f"palette worked out {timed(lambda: (B.changed(), B.palette()), 200):.0f} us")
bpy.ops.script.execute_preset(filepath=PRESET, menu_idname="USERPREF_MT_interface_theme_presets")
g = B.read()
print("light read:", g)
print("== LIGHT:", g == U.LIGHT, "problems:", U.problems(B.palette()))
for f in U.FIELDS:
    if getattr(g, f) != getattr(U.LIGHT, f):
        print("  differs", f, getattr(g, f), getattr(U.LIGHT, f))
