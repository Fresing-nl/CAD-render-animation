"""Task 0626a: the pictures of the jib and gantry cranes for the owner's OK – every kind small and large, seen from a
standing person's eye height, with a person beside the crane, and a load on the hook of the large ones. Rendered with the
app's own render (Cycles).

    ~/venv/bin/python tools/workshop_crane_kinds_pictures.py <out folder> [--px 2560] [--quality final]
        [--only pillar_small,pillar_large,wall_small,wall_large,gantry_small,gantry_large,semi_small,semi_large]
        [--samples N]

The floor, the walls and the columns are only this script's. Blender as a Python module (the venv's ``bpy``).
"""

from __future__ import annotations

import argparse
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from workshop_crane_pictures import camera, plain, slab, start, still  # noqa: E402

EYE = 1.65


def person(sc, x, y, turn=0.0, **kw):
    import bpy

    from fresing_render.blender import surroundings
    ob = surroundings.add_prop(sc, "PERSON")
    ob.location = (x, y, 0.0)
    ob.rotation_euler.z = math.radians(turn)
    bpy.context.view_layer.update()
    return ob


def load(sc, root, size, mat):
    """A crate on two slings under the hook."""
    from mathutils import Vector

    from fresing_render.blender import workshop_crane as wc
    p = wc.hook_point(sc, root)
    sx, sy, sz = (v / 2.0 for v in size)
    top = p.z - 1.1 * max(sx, sy) - 0.12
    slab(sc, "Load", (p.x - sx, p.y - sy, top - 2.0 * sz), (p.x + sx, p.y + sy, top), mat)
    import bpy
    cu = bpy.data.curves.new("Slings", "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", 0.012
    for ax, ay in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        sp = cu.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co = (*Vector((p.x, p.y, p.z)), 1.0)
        sp.points[1].co = (p.x + ax * sx * 0.96, p.y + ay * sy * 0.96, top, 1.0)
    cu.materials.append(plain("Sling", (0.5, 0.12, 0.05), 0.7))
    sc.collection.objects.link(bpy.data.objects.new("Slings", cu))


def values(sc, root, first, trolley, z):
    """The joints: the first at ``first``, the trolley at this share of its way, the hook's seat at the height z."""
    import bpy

    from fresing_render.blender import joints
    from fresing_render.blender import workshop_crane as wc
    from fresing_render.core import workshop_crane as core
    c = wc.crane_of(root)
    s = core.sizes(c)
    lo, hi = s.limits["trolley"]
    for key, v in (("bridge", first), ("trolley", lo + trolley * (hi - lo)), ("hoist", s.hook_high - z)):
        j = wc.joint(sc, root, key)
        if j is not None:                                        # (a single track has no bridge joint: task 0831a)
            joints.set_value(j, v)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def hall(sc, x0, x1, y0, y1, z, columns=(), yard=False):
    floor = plain("Shell floor", (0.33, 0.33, 0.32) if not yard else (0.3, 0.3, 0.29), 0.6)
    slab(sc, "Floor", (x0 - 60, y0 - 60, -0.2), (x1 + 60, y1 + 60, 0.0), floor)
    if yard:
        return
    wall, col = plain("Shell wall", (0.76, 0.77, 0.78), 0.8), plain("Shell column", (0.5, 0.52, 0.55), 0.6)
    slab(sc, "Wall x", (x0 - 0.3, y0, 0.0), (x0, y1 + 0.3, z), wall)
    slab(sc, "Wall y", (x0, y1, 0.0), (x1, y1 + 0.3, z), wall)
    for x, y in columns:
        slab(sc, "Column", (x - 0.3, y - 0.15, 0.0), (x, y + 0.15, z), col)


def scenes():
    """name → (crane choices, set-up, camera)."""
    rad = math.radians
    return {
        "pillar_small": dict(kind="JIB_PILLAR", crane=dict(capacity_t=0.25, reach=2.5, height=2.7), pose=(rad(-10), 0.75, 1.5),
                             room=(-3.2, 9, -9, 3.2, 5.0), people=((-0.95, -0.7, 100),), load=(0.5, 0.4, 0.3),
                             cam=((3.3, -5.2, EYE), (0.75, 0.0, 1.72), 27)),
        "pillar_large": dict(kind="JIB_PILLAR", crane=dict(capacity_t=5.0, reach=8.0, height=5.0, control="RADIO"),
                             pose=(rad(-12), 0.72, 2.8), room=(-6, 18, -18, 6, 9.5), people=((2.2, -2.2, 60),),
                             load=(1.6, 1.0, 0.9), cam=((8.2, -12.6, EYE), (3.1, 0.0, 3.15), 24)),
        "wall_small": dict(kind="JIB_WALL", crane=dict(capacity_t=0.25, reach=3.0, height=2.8, bracket_on="walls"),
                           pose=(rad(-10), 0.7, 1.5), room=(0, 9, -9, 3.6, 5.0), people=((3.9, 0.3, -80),),
                           load=(0.5, 0.4, 0.3), cam=((4.9, -5.6, EYE), (1.75, 0.0, 1.85), 27)),
        "wall_large": dict(kind="JIB_WALL", crane=dict(capacity_t=3.2, reach=7.0, height=4.5, bracket_on="columns"),
                           pose=(rad(-10), 0.75, 2.6), room=(-0.3, 16, -16, 7.0, 8.5), columns=((0.0, 0.0), (0.0, -6.0), (0.0, 6.0)),
                           people=((2.7, -1.6, 60),), load=(1.4, 1.0, 0.8), cam=((9.4, -10.6, EYE), (3.1, 0.0, 2.95), 25)),
        "gantry_small": dict(kind="GANTRY", crane=dict(capacity_t=2.0, span=5.0, height=3.6, girders=1, length=12.0),
                             pose=(3.0, 0.6, 1.8), room=(0, 12, -5, 5, 0), yard=True, people=((3.2, -0.6, -160),),
                             load=(0.9, 0.7, 0.6), cam=((-3.6, -5.0, EYE), (4.0, 0.1, 2.0), 27)),
        "gantry_large": dict(kind="GANTRY", crane=dict(capacity_t=32.0, span=18.0, height=9.0, girders=2, length=50.0,
                                                       cant_high=5.0), pose=(16.0, 0.42, 4.2), room=(0, 50, -14, 14, 0),
                             yard=True, people=((13.0, -5.6, -150),), load=(6.0, 2.4, 2.5),
                             cam=((-1.0, -13.5, EYE), (17.0, 1.2, 4.7), 20)),
        "semi_small": dict(kind="SEMI_GANTRY", crane=dict(capacity_t=2.0, span=6.0, rail_z=4.0, girders=1, length=15.0),
                           pose=(4.4, 0.45, 1.8), room=(-9, 17, -18, 3.75, 6.5), people=((3.8, -1.1, -160),),
                           load=(0.9, 0.7, 0.6), cam=((-2.6, -6.2, EYE), (5.6, 0.3, 2.3), 26)),
        "semi_large": dict(kind="SEMI_GANTRY", crane=dict(capacity_t=16.0, span=14.0, rail_z=7.5, girders=2, length=36.0),
                           pose=(12.0, 0.5, 3.6), room=(-16, 38, -40, 7.9, 12.0), people=((9.6, -3.9, -150),),
                           load=(3.4, 2.2, 2.0), cam=((-1.5, -11.0, EYE), (13.0, 0.4, 4.3), 20)),
        "gantry_tyres": dict(kind="GANTRY", crane=dict(capacity_t=10.0, span=9.0, height=6.0, girders=2, length=30.0,
                                                       travel="TYRES", control="RADIO"), pose=(8.0, 0.5, 2.6),
                             room=(0, 30, -8, 8, 0), yard=True, people=((8.0, -2.4, -150),), load=(2.4, 1.6, 1.4),
                             cam=((-2.5, -9.0, EYE), (9.5, 0.2, 3.2), 25)),
    }


def corbels(sc, c, room):
    """A semi-gantry's runway beam is carried by the hall: columns along the wall with a corbel under the beam."""
    from fresing_render.core import workshop_crane as core
    s = core.sizes(c)
    zb = c.rail_z - s.rail[1] - s.beam[0]
    col = plain("Shell column", (0.5, 0.52, 0.55), 0.6)
    y1 = room[3]
    n = max(1, round(c.length / c.bay))
    for i in range(n + 1):
        x = c.length * i / n
        slab(sc, "Column", (x - 0.15, y1 - 0.3, 0.0), (x + 0.15, y1, room[4]), col)
        slab(sc, "Corbel", (x - 0.12, c.span / 2.0 - s.beam[1] / 2.0 - 0.05, zb - 0.3), (x + 0.12, y1 - 0.25, zb), col)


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
    for n, (name, d) in enumerate(scenes().items(), 1):
        if only and name not in only:
            continue
        sc = start()
        c = core.fitted(core.Crane(kind=d["kind"], **{"hook_low": 0.5, **d["crane"]}))
        root = wc.make(sc, c)
        hall(sc, *d["room"], columns=d.get("columns", ()), yard=d.get("yard", False))
        if d["kind"] == "SEMI_GANTRY":
            corbels(sc, c, d["room"])
        values(sc, root, *d["pose"])
        load(sc, root, d["load"], plain("Load", (0.42, 0.44, 0.46), 0.5))
        for p in d["people"]:
            person(sc, *p)
        camera(sc, *d["cam"])
        still(sc, os.path.join(a.out, f"{n}_{name}.png"), a.px, a.quality, a.samples)


if __name__ == "__main__":
    main()
