"""The picture sheets of task 0859h: 0859f's sheet maker with this task's kinds. Doors and rungs are stood up on a wall.

    ~/venv/bin/python tasks/0859/h/make_sheet.py <out dir> [kind id …] [--quick] [--one]
"""
import math
import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "..", "f", "make_sheet.py"), encoding="utf-8").read()
head, main = src.split("def main():")
g = {"__file__": os.path.join(HERE, "..", "f", "make_sheet.py"), "__name__": "sheet"}
exec(compile(head, "sheet", "exec"), g)
g["SIZES"] = {"bollard": ("200 single", "", "630"), "cleat": ("150", "", "1200"), "chock": ("100", "", "600 panama"),
              "roller_fairlead": ("100", "", "450 x 4"), "hatch_cover": ("420 x 600", "", "1300 x 1300"),
              "weathertight_door": ("1000 x 500", "", "1600 x 900"), "manhole": ("450 x 350", "", "800 x 600"),
              "mushroom_vent": ("250", "", "1400 x 1500"), "fender_cylinder": ("150 x 600", "", "1600 x 4000"),
              "fender_d": ("100 x 100", "", "500 x 500 x 4000"), "fender_cone": ("600", "", "1800"),
              "corner_casting": ("top", "", "bottom"), "twist_lock": ("right", "", "left"), "sea_plate": ("200 x 100 x 10", "", "1500 x 1000 x 40"),
              "stopper": ("100 x 80 x 100 x 8", "", "800 x 500"), "deck_padeye": ("20 x 60 x 10", "", "150 x 400 x 80 x 700"),
              "hull_rungs": ("3", "", "30")}
plain = g["put"]


def put(sc, kind, text):
    root, name, n = plain(sc, kind, text)
    if kind in ("weathertight_door", "hull_rungs"):
        M = g["Matrix"]
        root.matrix_world = M.Rotation(math.radians(90), 4, "X")
        lo, hi = g["box_of"](root)
        root.matrix_world = M.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z + 1e-4)) @ root.matrix_world
    return root, name, n


g["put"] = put
exec(compile("def main():" + main, "sheet", "exec"), g)
