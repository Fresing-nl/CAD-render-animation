"""Reproduce the ten three-distance checks with Blender 5.2.3 as a module.

From the repository root run python tasks/1018_page/r/pictures.py [house numbers 1 to 10].
"""

import math
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

import bpy  # noqa: F401  (registers mathutils)
from mathutils import Vector
from fresing_render.blender import buildings as BL
from fresing_render.core import building as B, building_gen as G, building_grow as H
from tools import building_picture as P

lighting = runpy.run_path(str(HERE.parent / "n" / "pictures.py"))
NL, IT, GB = "nl_thirties", "it_old_town", "gb_thirties"
# Style, kind, seed, care, sky, 1 m target, 3 m target, requested additions.
HOUSES = [
    (NL, "row", 217, "run down", "sun", (2.16, -0.07, 1.65), (1.7, 0, 1.46), {}),
    (NL, "row", 2, "new", "cloud", (3.61, -1.95, 1.25), (4.05, -1.95, 1.81), {"closed_porch": {}}),
    (NL, "row", 24, "old", "cloud", (1.5, -0.18, 0.92), (1.9, 0, 1.32), {}),
    (NL, "detached", 6, "lived in", "sun", (1.5, -0.98, 3.82), (1.8, -0.65, 3.62), {}),
    (GB, "semi", 68, "renovated", "cloud", (4.8, -0.68, 1.18), (4.7, -0.68, 1.71), {}),
    (GB, "detached", 2, "old", "sun", (5.03, 1.54, 0.96), (4.9, 1.43, 1.53), {}),
    (GB, "semi", 8, "lived in", "cloud", (1.31, -0.04, 1.3), (1.74, 0, 1.3), {}),
    (IT, "shop", 10, "old", "sun", (5.9, -0.06, 5.37), (5.65, 0, 5.76), {}),
    (IT, "shop", 75, "old", "cloud", (3.76, -1.32, 2.64), (4.45, -0.94, 2.67), {}),
    (IT, "row", 77, "new", "sun", (0.86, -0.08, 1.35), (1.42, 0, 1.85), {}),
]


def picture(i):
    style, kind, n, care, sky, close, near, fixed = HOUSES[i - 1]
    sc = lighting["setup"](896, 4, True)
    sc.render.image_settings.quality = 88
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    b = G.make(kind, n, style)
    b.care = care
    house = H.grow(b, fixed=fixed)
    print(i, house.care, [item["id"] for item in H.items(house)], flush=True)
    BL.add(house, "close")
    P.slab("Paving", -100, 100, -100, 100, -0.002, P.plain("stone", (0.33, 0.32, 0.31), 0.89, 0.23, 3))
    x0, x1 = min(q[0] for q in b.parts[0].outline), max(q[0] for q in b.parts[0].outline)
    z = B.eaves(b.parts[0]) + B.roof_height(b.parts[0])
    far = ((x0 + x1) / 2, 0, z * 0.46)
    for label, point, dist, lens in (("1m", close, 1, 32), ("3m", near, 3, 26), ("street", far, max(13, 1.52 * z), 26)):
        direction = Vector((-0.16 if i == 1 else 0.225 if i % 2 else -0.25, -1, 0.12 if label == "1m" else 0.015))
        if label == "street":
            direction = Vector((0.28, -1, 0))
            dist = math.sqrt(dist**2 - (point[2] - 1.65) ** 2)
        eye = Vector(point) + direction.normalized() * dist
        if label == "street":
            eye.z = 1.65
        lighting["shoot"](sc, HERE / f"{i:02}-{label}.jpg", sky, eye, point, lens)


if __name__ == "__main__":
    for number in map(int, sys.argv[1:] or range(1, 11)):
        picture(number)
