"""The page of task 0896b: driven axles, axle sets, springs empty and loaded, crossed axles on the rig, every option of every choice.

    ~/venv/bin/python tools/truck_axles_sheet.py --only 0/4      # a quarter of the pictures (four side by side: a few minutes on 4 cores)
    ~/venv/bin/python tools/truck_axles_sheet.py --only hub,single
    ~/venv/bin/python tools/truck_axles_sheet.py --page [--one FILE]     # index.html from the pictures that are there; FILE = the same in one file

It borrows its scene, camera and materials from ``chassis_sheet.py``.
"""
from __future__ import annotations

import argparse
import base64
import html
import os
import re
import sys

import bpy  # noqa: F401 – first: it brings mathutils
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
OUT = os.path.join(HERE, "tasks", "0896_page", "b")

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import truck_frame as F  # noqa: E402
import chassis_sheet as C  # noqa: E402

AXLES = ("rails", "axle")
BARE = ("rails", "axle", "wheel")
COVERS = ("GUARD", "FLAP", "FENDER")


def truck(**k):
    k = {"body": "flat", "left": [], "right": [], "behind": [], "rear": [], **k}
    why = None
    for cab in ("long_round", "site"):
        sp = V.new("truck", design="truck_" + cab)
        try:
            for n in ("axles", "body", *[n for n in k if n not in ("axles", "body")]):
                sp = V.change(sp, **{n: k[n]})
        except ValueError as e:
            why = e
            continue
        if all(V.value(sp, n) == v for n, v in k.items() if n not in ("left", "right", "behind", "rear")):           # (nothing gave way)
            return sp
        why = ValueError(f"{cab}: {({n: V.value(sp, n) for n, v in k.items() if V.value(sp, n) != v})}")
    raise why


def layout(sp):
    return V.design_of(sp).frame.layout(sp)


def bare(sp, kinds=AXLES, level="close"):
    return [q for q in C.parts(sp, level, kinds) if not any(w in q.name for w in COVERS)]


def corner(k, high=.50, near=1.0, side=1, front=False, dx=0.0):
    """A camera at the rear corner of axle ``k`` (or before it)."""
    return lambda lay: ((lay.xs[k][0] + (2.1 if front else -2.1) * near + dx, side * .95 * near, high), (lay.xs[k][0] + dx, side * .05, .63), 34)


def under(k, dx=0.0, near=1.0):
    return lambda lay: ((lay.xs[k][0] - 1.15 * near + dx, 1.25 * near, -1.30 * near), (lay.xs[k][0] + dx, .05, .52), 30)


def side(k, dx=0.0):
    return lambda lay: ((lay.xs[k][0] + dx + .25, 3.3, .86), (lay.xs[k][0] + dx, 0, .70), 42)


def show(kind, k=1, kinds=AXLES, view=None, grey=False, level="close", **own):
    return (lambda: (lambda sp: (bare(sp, kinds, level), layout(sp)))(truck(**own))), view or corner(k), grey


STEEL = {"axles": "4x2", "springs": "steel"}
P = {}


def add(group, name, caption, what):
    P[name] = (group, caption, *what)


# --- driven axles
G = "Driven axles"
for name, label, own, k in (("single", "Single reduction: a large housing with one large crown wheel", {"axles": "4x2"}, 1),
                            ("hub", "Hub reduction: half as much housing over the road, planet gears in the hubs", {"axles": "4x2", "final_drive": "hub"}, 1),
                            ("tandem", "Two driven axles: the first has a gear case and hands the shaft on to the second", {"axles": "6x4"}, 1),
                            ("tandem_hub", "The same with hub reduction, on leaves", {"axles": "6x4", "final_drive": "hub", "springs": "leaves"}, 1),
                            ("front_driven", "Driven steered front axle: a joint in a ball at each end, the shaft beside the oil pan", {"axles": "4x4", "springs": "steel"}, 0),
                            ("oil", "Front axle with oil motors in its hubs: no shaft, the frame stays as low as ever", {"axles": "4x2", "front_drive": "hydraulic"}, 0),
                            ("electric", "Electric axle: two motors on the housing, no propeller shaft", {"axles": "4x2", "left": ["traction"], "final_drive": "electric"}, 1)):
    dx = -.45 if "tandem" in name else 0.0
    add(G, name, label + ". From the rear corner", show("axle", k, view=corner(k, near=1.25 if dx else 1.0, dx=dx, side=1), **own))
    add(G, name + "_below", "… and from below", show("axle", k, view=under(k, dx, 1.2 if dx else 1.0), **own))
add(G, "hubs", "Hubs beside each other: half shaft, planet gears, front: bearing cap, planet gears, oil motor", (lambda: (hubs(), None), ((1.3, 7.6, 1.15), (0, 0, .50), 38), False))
add(G, "hubs_grey", "The same in grey", (lambda: (hubs(), None), ((1.3, 7.6, 1.15), (0, 0, .50), 38), True))
add(G, "locks_rear", "Differential locks on the rear axles: a small air cylinder on each housing, one more between the two axles", show("axle", 1, view=lambda lay: ((lay.xs[1][0] + 1.25, .95, 1.55), (lay.xs[1][0] + .02, .10, .66), 46), axles="6x4", final_drive="hub", springs="steel"))
add(G, "locks_all", "On all driven axles: the front axle has one, too", show("axle", 0, view=lambda lay: ((-1.35, .85, .85), (0, -.12, .55), 44), axles="4x4", locks="all", springs="steel"))

# --- springs
G = "Springs at the rear"
REAR = (("air", "4x2"), ("air", "6x4"), ("air_two", "4x2"), ("steel", "4x2"), ("steel", "6x4"), ("leaves", "4x2"), ("leaves", "6x4"), ("rubber", "6x4"), ("hydraulic", "4x2"))
for kind, ax in REAR:
    label = next(o[1] for o in F.SPRINGS if o[0] == kind)
    many = ax == "6x4"
    words = {("air", "6x4"): "eight bellows under two axles", ("steel", "6x4"): "one pack a side on a pivot between two axles", ("leaves", "6x4"): "one pack a side on a pivot between two axles"}.get((kind, ax), "")
    n = f"rear_{kind}{'_two_axles' if many else ''}"
    dx = -.68 if many else 0.0
    for load in (0, 1):
        own = {"axles": ax, "springs": kind, **({"load": 14.0 if many else 9.0} if load else {})}
        text = f"{label}{', ' + words if words else ''}. " + ("Loaded with 14 t" if many and load else "Loaded with 9 t" if load else "Empty")
        add(G, n + ("_loaded" if load else ""), text, show("axle", 1, view=side(1, dx), **own))
G = "Springs in front"
for f, label in (("steel", "Steel, parabolic leaves"), ("leaves", "Steel, leaves in a pack"), ("air", "Air"), ("independent", "Independent wheels, double arms"), ("hydraulic", "Hydraulic, with levelling")):
    add(G, "front_" + f, label, show("axle", 0, view=lambda lay: ((2.0, 2.1, .95), (0, .15, .60), 40), axles="4x2", springs_front=f))
    add(G, f"front_{f}_below", "… and from below", show("axle", 0, view=lambda lay: ((1.2, 1.35, -1.25), (0, .05, .5), 30), axles="4x2", springs_front=f))

# --- sets
G = "Axle sets that are new"
for i in ("4x4", "6x6", "8x6", "8x8", "10x8", "8x4_pusher"):
    add(G, "set_" + i, F.module("axles", i).label + (" (was there; now with its transfer box and more room under the frame)" if i in ("4x4", "6x6") else ""), show("set", 0, kinds=BARE, view="set", axles=i))
add(G, "set_8x4_tractor", "8 x 4 with a fifth wheel, two steered axles", show("set", 0, kinds=(*BARE, "body"), view="set", axles="8x4", body="tractor"))
add(G, "set_8x4_pusher_tractor", "8 x 4 with a fifth wheel, lifting axle in front", show("set", 0, kinds=(*BARE, "body"), view="set", axles="8x4_pusher", body="tractor"))
add(G, "drive_8x8", "8 x 8 from below: transfer box behind the second axle, one shaft on to the front", show("set", 1, kinds=BARE, view=lambda lay: ((-3.6, 2.6, -2.5), (-2.3, 0, .5), 28), axles="8x8", springs="leaves"))

# --- grey, levels
G = "The grey test and the levels"
GREY = {"axles": "6x6", "springs": "leaves"}
for level, text in (("close", "Close-up"), ("near", "Normal")):
    P["grey_" + level] = (G, text + ", grey, low sun", (lambda lv=level: (C.parts(truck(**GREY), lv, BARE), layout(truck(**GREY)))), lambda lay: ((-7.6, 3.5, 1.7), (-4.6, 0, .65), 40), True)
    P["grey_below_" + level] = (G, text + " from below", (lambda lv=level: (C.parts(truck(**GREY), lv, BARE), layout(truck(**GREY)))), lambda lay: ((-2.2, 2.2, -2.3), (-4.4, 0, .5), 30), True)


def hubs(level="close"):
    from fresing_render.core.vehicles import modular
    from fresing_render.core.vehicles.chassis.wheel import wheel
    out, shape = [], F.module("shape", "wheel")
    for k, (twin, hub_drive) in enumerate(((True, ""), (True, "planets"), (False, ""), (False, "planets"), (False, "motor"))):
        v = modular.values(shape, {}, {"tyre_r": .5378, "tyre_w": .315, "rim_r": .2858, "rim": "steel", "tread": "road", "twin": twin, "driven": twin, "hubs": "plain", "hub_drive": hub_drive}).at(level, False)
        out += [q.moved(t=(2.5 - 1.25 * k, 0, .5378)) for q in wheel(v).parts]
    return out


def draw(names, small=False):
    for n in names:
        _g, _text, make, view, grey = P[n]
        ps, lay = make()
        h = 760
        if view == "set":
            m = (lay.end + 1.0) / 2
            at, aim, lens, h = (m + 1.5, 24.0, 3.4), (m, 0, .60), 900 / (1.0 - lay.end) * .78, 420
        else:
            at, aim, lens = view(lay) if callable(view) else view
            h = 420 if n.startswith("hubs") else 760
        s = C.scene(1300, h)
        if small:
            s.render.resolution_percentage, s.cycles.samples = 50, 12
        C.show(s, ps, grey)
        C.shoot(s, os.path.join(OUT if not small else small, n + ".jpg"), at, aim, lens, grey)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", default="")
    a.add_argument("--small", default="", help="a folder: half as large and quick, to look at while drawing")
    a.add_argument("--page", action="store_true")
    a.add_argument("--one", default="")
    o = a.parse_args()
    os.makedirs(o.small or OUT, exist_ok=True)
    if o.only:
        m = re.fullmatch(r"(\d+)/(\d+)", o.only)
        draw(list(P)[int(m[1])::int(m[2])] if m else o.only.split(","), o.small)


if __name__ == "__main__":
    main()
