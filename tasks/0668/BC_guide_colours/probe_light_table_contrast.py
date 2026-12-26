"""0668 B+C: Fresing Light as it ends up on screen = the table's value where it has one, else the theme left as Blender
starts (Dark). Contrast of every text against the ground it is drawn on, per editor and per widget.

    ~/venv/bin/python tasks/0668/BC_guide_colours/probe_light_table_contrast.py
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import bpy
from fresing_render.core import modes as M

th = bpy.context.preferences.themes[0]


def get(path):
    if path in M.TABLES["FRESING_LIGHT"]:
        return tuple(M.TABLES["FRESING_LIGHT"][path])[:3], "table"
    obj = th
    for p in path.split("."):
        obj = getattr(obj, p, None)
        if obj is None:
            return None, ""
    return tuple(obj)[:3], "dark default"


def lum(c):
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def hx(c):
    return "#" + "".join(f"{round(x * 255):02X}" for x in c)


bad = []
for sp in dir(th):
    s = getattr(th, sp, None)
    if not hasattr(s, "space"):
        continue
    for ground, text in (("header", "header_text"), ("back", "text"), ("header", "header_text_hi")):
        g, gs = get(f"{sp}.space.{ground}")
        t, ts = get(f"{sp}.space.{text}")
        if g is None or t is None:
            continue
        r = ratio(g, t)
        if r < 3.0:
            bad.append((r, f"{sp}.space: {text} {hx(t)} ({ts}) on {ground} {hx(g)} ({gs}) = {r:.2f}:1"))
ui = th.user_interface
for w in dir(ui):
    if not w.startswith("wcol_"):
        continue
    for ground, text in (("inner", "text"), ("inner_sel", "text_sel")):
        g, gs = get(f"user_interface.{w}.{ground}")
        t, ts = get(f"user_interface.{w}.{text}")
        if g is None or t is None:
            continue
        r = ratio(g, t)
        if r < 3.0:
            bad.append((r, f"user_interface.{w}: {text} {hx(t)} ({ts}) on {ground} {hx(g)} ({gs}) = {r:.2f}:1"))
for r, line in sorted(bad):
    print(line)
print(len(bad), "pairs under 3:1")
