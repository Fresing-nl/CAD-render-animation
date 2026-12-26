"""Task 0831a: the pictures of the small workshop cranes for the owner's OK – every kind at its smallest and its largest, seen
from a standing person's eye height, with a person beside it; the light crane in a garage; the chain hoists near by.
Rendered with the app's own render (Cycles).

    ~/venv/bin/python tools/workshop_crane_light_pictures.py <out folder> [--px 2560] [--quality final] [--samples N]
        [--only light_small,light_large,garage,track_small,track_large,castors_small,castors_large,jib,hoist,hand_hoist]

The floor, the walls and the ceiling are only this script's. Blender as a Python module (the venv's ``bpy``).
"""

from __future__ import annotations

import argparse
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from workshop_crane_kinds_pictures import EYE, load, person, values  # noqa: E402
from workshop_crane_pictures import camera, plain, slab, start, still  # noqa: E402


def room(sc, x0, x1, y0, y1, z, ceiling=True, open_=("x0",)):
    """A room: floor, walls (without those in ``open_``) and a ceiling of ``z``, with two flat lamps under it."""
    import bpy
    slab(sc, "Floor", (x0 - 30, y0 - 30, -0.2), (x1 + 30, y1 + 30, 0.0), plain("Shell floor", (0.36, 0.36, 0.35), 0.55))
    wall = plain("Shell wall", (0.8, 0.8, 0.79), 0.8)
    for key, lo, hi in (("x0", (x0 - 0.2, y0, 0.0), (x0, y1, z)), ("x1", (x1, y0, 0.0), (x1 + 0.2, y1, z)),
                        ("y0", (x0, y0 - 0.2, 0.0), (x1, y0, z)), ("y1", (x0, y1, 0.0), (x1, y1 + 0.2, z))):
        if key not in open_:
            slab(sc, f"Wall {key}", lo, hi, wall)
    if not ceiling:
        return
    slab(sc, "Ceiling", (x0 - 0.2, y0 - 0.2, z), (x1 + 0.2, y1 + 0.2, z + 0.2), plain("Shell ceiling", (0.86, 0.86, 0.85), 0.8))
    for i in range(3):
        lamp = bpy.data.lights.new("Room lamp", "AREA")
        lamp.shape, lamp.size, lamp.size_y = "RECTANGLE", 0.25, min(1.5, 0.5 * (y1 - y0))
        lamp.energy = 14.0 * (x1 - x0) * (y1 - y0) / 6.0
        ob = bpy.data.objects.new("Room lamp", lamp)
        ob.location = (x0 + (x1 - x0) * (i + 0.5) / 3.0, (y0 + y1) / 2.0, z - 0.03)
        sc.collection.objects.link(ob)


def bench(sc, x0, x1, y0, y1, z=0.9):
    top, leg = plain("Bench top", (0.45, 0.31, 0.18), 0.6), plain("Bench legs", (0.16, 0.2, 0.26), 0.5)
    slab(sc, "Bench", (x0, y0, z - 0.05), (x1, y1, z), top)
    for x in (x0 + 0.05, x1 - 0.12):
        for y in (y0 + 0.05, y1 - 0.12):
            slab(sc, "Bench leg", (x, y, 0.0), (x + 0.07, y + 0.07, z - 0.05), leg)


def scenes():
    """name → (kind, choices, pose (first joint, share of the trolley's way, the hook's height), room, people, load, camera)."""
    return {
        "light_small": dict(kind="LIGHT", crane=dict(capacity_t=0.08, span=1.2, length=2.0, height=2.1, hang=0.1),
                            pose=(0.9, 0.5, 1.35), under=True, room=(-1.0, 4.0, -2.6, 1.5), people=((1.3, 0.75, -110),),
                            load=(0.3, 0.25, 0.2), cam=((-0.9, -2.45, EYE), (1.25, 0.1, 1.45), 22)),
        "light_large": dict(kind="LIGHT", crane=dict(capacity_t=3.2, span=8.0, length=18.0, height=4.6, girders=2, supports="COLUMNS",
                                                     bay=6.0), pose=(6.0, 0.55, 2.4), room=(-6, 26, -12, 9, 8.0),
                            people=((7.0, -2.2, -150),), load=(1.8, 1.2, 1.0), cam=((-4.4, -7.6, EYE), (6.6, 0.2, 2.8), 22)),
        "garage": dict(kind="LIGHT", crane=dict(capacity_t=0.25, span=2.7, length=5.4, height=2.2, hang=0.05), pose=(2.0, 0.62, 1.4),
                       garage=(6.0, 3.5, 2.6), people=((3.45, -0.2, 170),), load=(0.45, 0.35, 0.3),
                       cam=((-0.22, -1.25, EYE), (3.0, 0.15, 1.5), 19)),
        "track_small": dict(kind="MONORAIL", crane=dict(capacity_t=0.08, length=2.0, height=2.2, hang=0.1), pose=(0.0, 0.6, 1.35),
                            under=True, room=(-1.2, 4.0, -2.6, 1.3), people=((2.0, 0.3, -130),), load=(0.3, 0.25, 0.2),
                            cam=((-0.7, -2.4, EYE), (1.2, 0.05, 1.5), 24)),
        "track_large": dict(kind="MONORAIL", crane=dict(capacity_t=3.2, length=24.0, height=5.0, supports="COLUMNS", bay=4.0),
                            pose=(0.0, 0.32, 2.6), room=(-6, 30, -11, 6, 8.5), people=((9.6, -1.4, -160),), load=(1.8, 1.2, 1.0),
                            cam=((-2.6, -7.6, EYE), (8.0, 0.0, 2.9), 22)),
        "castors_small": dict(kind="GANTRY_CASTORS", crane=dict(capacity_t=0.25, span=2.0, height=1.9, length=3.0), pose=(0.4, 0.45, 1.0),
                              room=(-3, 6, -4, 2.6, 3.4), people=((1.1, 1.35, -120),), load=(0.45, 0.35, 0.3),
                              cam=((-1.6, -2.5, EYE), (1.0, 0.0, 1.05), 27)),
        "castors_large": dict(kind="GANTRY_CASTORS", crane=dict(capacity_t=2.0, span=8.0, height=5.0, length=6.0, hoist="CHAIN"),
                              pose=(1.0, 0.42, 2.2), room=(-6, 18, -12, 9, 8.0), people=((2.6, -1.9, -150),), load=(1.4, 1.0, 0.8),
                              cam=((-4.6, -6.8, EYE), (2.2, 0.0, 2.6), 21)),
        "jib": dict(kind="JIB_PILLAR", crane=dict(capacity_t=0.125, reach=2.5, height=2.3), pose=(math.radians(-15), 0.7, 1.35),
                    room=(-2.5, 6, -5, 2.4, 3.6), people=((2.5, 0.35, -150),), load=(0.35, 0.3, 0.25),
                    cam=((2.7, -3.6, EYE), (0.95, 0.0, 1.45), 25)),
        "hoist": dict(kind="LIGHT", crane=dict(capacity_t=0.5, span=3.0, length=5.0, height=2.6), pose=(2.0, 0.5, 1.9), under=True,
                      room=(-1.0, 6.0, -3.0, 3.0), people=(), load=None, cam=((1.15, -1.55, 1.75), (2.2, 0.05, 2.32), 40)),
        "hand_hoist": dict(kind="GANTRY_CASTORS", crane=dict(capacity_t=1.0, span=2.5, height=2.4, length=4.0), pose=(0.5, 0.5, 1.6),
                           room=(-3, 6, -4, 3, 3.6), people=(), load=None, cam=((-0.85, -1.05, 1.6), (1.15, 0.05, 1.95), 38)),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out")
    ap.add_argument("--px", type=int, default=2560)
    ap.add_argument("--quality", default="final")
    ap.add_argument("--only", default="")
    ap.add_argument("--samples", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    only = [x for x in a.only.split(",") if x]
    from fresing_render.blender import workshop_crane as wc
    from fresing_render.core import workshop_crane as core
    from fresing_render.core import workshop_crane_kinds as kinds
    from fresing_render.core import workshop_crane_light as light
    for n, (name, d) in enumerate(scenes().items(), 1):
        if only and name not in only:
            continue
        sc = start()
        mod = light if d["kind"] in light.KINDS else kinds
        c = mod.start(d["kind"], **{"hook_low": 0.4, **d["crane"]})
        x0 = 0.0
        if "garage" in d:                                        # its height from the garage's ceiling
            gl, gw, gh = d["garage"]
            c.height = light.height_under(c, gh)
            c = core.fitted(c)
            x0 = (gl - c.length) / 2.0
        root = wc.make(sc, c, at=(x0, 0.0, 0.0))
        if "garage" in d:
            room(sc, 0.0, gl, -gw / 2.0, gw / 2.0, gh)
            bench(sc, gl - 2.4, gl - 0.6, gw / 2.0 - 0.6, gw / 2.0)
        elif d.get("under"):
            room(sc, *d["room"], core.sizes(c).z_top)
        else:
            room(sc, *d["room"], ceiling=False, open_=("x0", "y0"))
        values(sc, root, *d["pose"])
        if d["load"]:
            load(sc, root, d["load"], plain("Load", (0.42, 0.44, 0.46), 0.5))
        for p in d["people"]:
            person(sc, *p)
        camera(sc, *d["cam"])
        print(name, c, flush=True)
        still(sc, os.path.join(a.out, f"{n:02d}_{name}.png"), a.px, a.quality, a.samples)


if __name__ == "__main__":
    main()
