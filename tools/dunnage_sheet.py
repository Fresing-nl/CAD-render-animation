"""Twelve public, invented examples of loose supports. Run with the project's bpy Python."""

import math
import os
import sys

import spmt_sheet as S

import bpy
import numpy as np

from fresing_render.blender import dunnage, vehicle_supports as SU
from fresing_render.core.vehicles import dunnage as D
from fresing_render.core.vehicles.kit import part, rbox, revolve, tube, FRONT
from fresing_render.core.vehicles.heavy_parts._kit import slab

OUT = os.path.join(S.ROOT, "tasks", "1041", "g")
WHITE, STEEL, BLUE = "load_white", "support_galv", "support_blue"


def machine():
    yield rbox("SKID", "load_grey", (2.75, 1.08, 0.12), (0, 0, 0.06))
    for x in (-0.68, 0.68):
        yield rbox("CASE", WHITE, (1.33, 1, 0.96), (x, 0, 0.61), 0.032)
        yield rbox("DOOR", "support_grey", (1.24, 0.032, 0.83), (x, -0.511, 0.61))
        yield rbox("DOOR", WHITE, (1.22, 0.034, 0.81), (x, -0.514, 0.61))
        yield rbox("HANDLE", "pad_rubber", (0.04, 0.04, 0.18), (x + 0.48, -0.55, 0.61))
        for i in range(13):
            yield rbox("VENT", "load_inside", (0.58, 0.018, 0.014), (x - 0.21, -0.535, 0.33 + i * 0.038), 0.004)
        for side in (-1, 1):
            yield rbox("RAIL", BLUE, (1.32, 0.08, 0.08), (x, side * 0.44, 1.1))
            for z in (0.32, 0.90):
                yield rbox("HINGE", STEEL, (0.026, 0.03, 0.095), (x - 0.61, -0.54, z), 0.004)
    for i in range(23):
        yield rbox("FIN", "support_grey", (0.09, 0.022, 0.73), (1.369, (i - 11) * 0.034, 0.62), 0.003)


def cylinder(drum):
    end = 1.16 if drum else 1.9
    mat = "load_red" if drum else "support_grey"
    yield revolve("BARREL", mat, [(0.57, -end), (0.57, end), (0.54, end), (0.54, -end)], 96, "x", closed=True)
    for s in (-1, 1):
        x = end * s
        yield revolve("RIM", STEEL, [(0.54, x), (0.54, x + 0.04 * s), (0.63, x + 0.04 * s), (0.63, x)], 64, "x", closed=True)
        if drum:
            yield revolve("END", mat, [(0, x), (0.54, x), (0.54, x + 0.015 * s), (0, x + 0.015 * s)], 64, "x")
            yield revolve("BOSS", STEEL, [(0.08, x), (0.08, 1.26 * s), (0.15, 1.26 * s), (0.15, x)], 48, "x", closed=True)
        for t in np.linspace(0, 2 * math.pi, 28, endpoint=False):
            yield revolve("BOLT", "support_bare", [(0, x), (0.019, x), (0.019, x + 0.055 * s), (0, x + 0.055 * s)], 6, "x").moved(
                t=(0, 0.59 * math.sin(t), 0.59 * math.cos(t))
            )
        for dx in (0.29, 0.33):
            yield revolve(
                "BAND",
                "load_yellow",
                [(0.569, x - s * dx), (0.573, x - s * dx), (0.573, x - s * (dx + 0.012)), (0.569, x - s * (dx + 0.012))],
                64,
                "x",
                closed=True,
            )


def boat():
    arc = [(1.2 * math.sin(a), 1.2 - 1.2 * math.cos(a)) for a in np.linspace(-0.97, 0.97, 65)]
    yield slab("HULL", BLUE, [*arc, (1.05, 0.78), (-1.05, 0.78)], FRONT, -2, 1.7, 0.012, sides=2)
    ring = [*arc, (1.05, 0.78), (-1.05, 0.78)]
    n = len(ring)
    vertices, triangles = [], []
    for i in range(25):
        t = i / 24
        for y, z in ring:
            vertices.append((1.69 + t, y * (1 - 0.98 * t * t), z + (0.78 - z) * t * t))
        if i:
            for j in range(n):
                a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                triangles.extend(((a, b, b + n), (a, b + n, a + n)))
    triangles.extend((24 * n, 24 * n + j, 24 * n + j + 1) for j in range(1, n - 1))
    yield part("BOW", BLUE, np.array(vertices), np.array(triangles))
    yield rbox("DECK", WHITE, (3.74, 2.14, 0.065), (-0.15, 0, 0.79))
    yield rbox("CABIN", WHITE, (1.6, 1.45, 0.82), (-0.1, 0, 1.21), 0.075)
    yield rbox("WINDOWS", "load_inside", (1.62, 1.47, 0.36), (-0.1, 0, 1.34), 0.06)
    yield rbox("ROOF", WHITE, (1.95, 1.74, 0.085), (-0.1, 0, 1.64), 0.034)
    for s in (-1, 1):
        for x in (-0.85, -0.32, 0.16, 0.64):
            yield rbox("POST", WHITE, (0.05, 0.04, 0.42), (x, 0.73 * s, 1.34))
        for x in np.linspace(-1.94, 1.65, 7):
            yield tube("POST", STEEL, [(x, s, 0.81), (x, s, 1.16)], 0.014)
        yield tube("RAIL", STEEL, [(-1.94, s, 1.16), (1.65, s, 1.16)], 0.018)


def put(scene, name, parts, at, worn=False):
    ob = bpy.data.objects.new(name, SU.V._mesh(name, *SU.SH.arrays(list(parts)), []))
    scene.collection.objects.link(ob)
    if name in D.TITLES:
        dunnage.finish(ob.data, worn=worn, crib=name == "crib")
    ob.location = at
    if worn:
        bpy.context.view_layer.update()
        ob[dunnage.CO.CHOICE] = dunnage.CO.pack(dunnage.CO.of("HARD"))
        dunnage.condition.write(scene, ob, [ob], {})
    return ob


def main():
    scene, cam, sun = S.ready(5)
    scene.cycles.max_bounces = 3
    for i, k in enumerate(("beam", "stack", "crib", "ribs", "studs", "stand", "round", "vee", "saddle", "round", "saddle", "vee"), 1):
        if sys.argv[1:] and str(i) not in sys.argv[1:]:
            continue
        model = "machine" if i <= 6 else "pipe" if i <= 8 else "drum" if i <= 10 else "boat"
        hull = model == "boat"
        curved = i > 6
        r = 1.2 if hull else 0.57
        d = 1.12 if hull or model == "pipe" else 0.62 if curved else 0.90
        height = [0.19, 0.4, 0.5, 0.055, 0.048, 0.64, 0.26, 0.3, 0.34, 0.25, 0.44, 0.4][i - 1]
        l = 2.45 if hull else 1.65 if curved else 1.4
        p = D.Piece(k, l, 0.38 if curved or i <= 2 else 0.65, height, r, i in (2, 8, 12), i in (1, 7, 10, 12))
        parts = boat() if hull else cylinder(model == "drum") if curved else machine()
        obs = [put(scene, model, parts, (0, 0, p.bearing + (r if curved and not hull else 0)))]
        for x in (-d, d):
            obs.append(put(scene, k, D.draw(p), (x, 0, 0), worn=i == 10))
        close = i in (2, 4, 5, 7, 10, 12)
        at = (d + 0.65, -l / 2 - 0.65, height + 0.38) if close else (3.4, -5.7, 2.05)
        target = (d, -l * 0.32, height * 0.69) if close else (0, 0, height * 0.85 + 0.28)
        if i == 12:
            at, target = (2.65, -1.85, 0.68), (d, -0.48, 0.3)
        if i == 10:
            at, target = (d + 0.32, -l / 2 - 0.38, 0.27), (d, -l / 2, 0.132)
        S.shoot(scene, cam, sun, os.path.join(OUT, f"{i:02}_{model}_{k}.jpg"), at, target, 36 if close or hull else 47, 0.655, 900, turn=-38)
        bpy.data.batch_remove(obs)


if __name__ == "__main__":
    main()
