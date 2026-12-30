"""From the repository root, run with bpy as a module. Supply the output directory and optionally shot names.
For the comparison use 1018c (7dc85fcc3) then this checkout, with the same 1018b looks in both.
"""
import math
import os
from pathlib import Path
import sys

sys.path.insert(0, os.getcwd())
from tools import building_picture as P
from fresing_render import blender, core

if os.getenv("LOOKS"):
    for package in (blender, core):
        package.__path__.append(str(Path(os.environ["LOOKS"]) / package.__name__.split(".")[-1]))

from fresing_render.blender import buildings as BL
from fresing_render.core import building_gen as G

# House, point on its surface, direction from that point to the camera, horizontal lens, sky.
SHOTS = {
    "stone3": ("rubble", (.14, 0, 1.15), (-.68, -.75, .1), 32, "sun"),
    "cut3": ("ashlar", (3.53, 0, 1.5), (.44, -1, .06), 34, "cloud"),
    "entry3": ("entry", (1.5, -.22, .65), (1, -2, .72), 32, "sun"),
    "balcony3": ("high", (5.16, -.8, 3.95), (-1, -2, -.44), 34, "sun"),
    "gate3": ("timber", (1.59, -4.15, .66), (.32, -1, .21), 33, "cloud"),
    "brick3": ("brick", (.22, 0, 1.13), (-.7, -1, .12), 36, "sun"),
    "stone1": ("rubble", (.28, 0, .79), (-.75, -1, .1), 32, "cloud"),
    "step1": ("entry", (1.55, -.45, .2), (.35, -1, .32), 23, "cloud"),
    "sill1": ("ashlar", (3.48, 0, 1.18), (-.65, -1, -.52), 37, "sun"),
    "rail1": ("high", (4.38, -.73, 3.77), (-.48, -1, .48), 33, "cloud"),
    "foot1": ("brick", (.74, 0, .26), (-.35, -1, .2), 27, "sun"),
    "hinge1": ("timber", (1.05, -4.10, .68), (.35, -1, .1), 39, "sun"),
    "grey": ("high", (5.16, -.8, 3.87), (1, -2, .9), 34, "grey"),
}


def example(name):
    if name == "high":
        return G.make("row", 49, "it_old_town")
    b = G.make("detached", 3, {"entry": "nl_thirties", "brick": "gb_thirties"}.get(name, "plain"))
    b.care = "old"
    b.plot.update(front=4.25, fence="timber" if name == "timber" else "none")
    if name in ("rubble", "ashlar"):
        b.looks.update(wall="stone_" + name + " cream")
    return b


def render(folder, name, scale=1):
    street = name in ("dutch", "italian")
    sc = P.scene(round(1600 * scale), round(1000 * scale), int(os.getenv("SAMPLES", "6" if street else "4")))
    sc.cycles.max_bounces = 4
    if street:
        style = "nl_thirties" if name == "dutch" else "it_old_town"
        bs, road, pavement, soft = P.homes(style, 650)
        bs = sorted(bs, key=lambda b: abs(b.at[0]))[:200]
        assert len(bs) == 200
        P.ground(sc, road, pavement, soft)
        eye, target, lens = (-5, -2.7, 1.65), (9, 3, 3), 25
        if name == "dutch":
            # Stand on the pavement beside the low front walls. The hedge
            # across the road hides the very footpaths we want to compare.
            eye, target, lens = (14.2, 3.35, 1.75), (23, 7.6, 2.15), 24
        P.CLOSE = 8
        levels = [P.level_of(b, eye) for b in bs]
        print(name, {k: levels.count(k) for k in set(levels)}, flush=True)
        BL.street(bs, lambda b: P.level_of(b, eye))
        light = "sun" if soft else "cloud"
    else:
        house, target, axis, lens, light = SHOTS[name]
        r = 1 if name.endswith("1") else 3
        eye = tuple(p + a * r / math.hypot(*axis) for p, a in zip(target, axis))
        P.slab("forecourt", -100, 100, -100, 100, .005, P.plain("forecourt", (.59, .58, .54), .9, .18, 8))
        BL.add(example(house), "close")
    P.camera(sc, eye, target, lens)
    P.WEATHER["cloud"] = dict(hour=12.0, clouds=1.0, north=50.0)
    P.sky(sc, "cloud" if light == "cloud" else "day")
    if light == "grey":
        P.grey(sc)
    secs = P.render(sc, str(folder / (name + ".png")))
    print("seconds", name, round(secs, 3), flush=True)


if __name__ == "__main__":
    for shot in sys.argv[2:] or [*SHOTS, "dutch", "italian"]:
        render(Path(sys.argv[1]).resolve(), shot, float(os.getenv("SCALE", "1")))
