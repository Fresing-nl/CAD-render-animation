"""Run from the root with bpy installed: python tasks/1042/g/checks.py."""

from itertools import combinations
from pathlib import Path
import sys
import math

import bpy  # registers mathutils
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, parts, car_running


class Mesh:
    """Keep triangle names to make failures useful in the drawing."""

    def __init__(self, group):
        self.p = kit.join(group)
        self.names = np.repeat([p.name for p in group], [len(p.T) for p in group])
        self.faces = self.p.T.tolist()
        self.tree = self.at(self.p.V)

    def at(self, points):
        return BVHTree.FromPolygons(points.tolist(), self.faces, all_triangles=True)

    def clear(self, other, pose):
        hits = self.tree.overlap(other.tree)
        if hits:
            names = {(str(self.names[i]), str(other.names[j])) for i, j in hits}
            raise AssertionError((pose, names))


def lines(m, truck):
    """Check selected supply and driveline runs against both ends and nearby obstacles."""
    obstacles = {
        "CROSSMEMBER",
        "STEERING RACK",
        "FRAME RAIL",
        "REAR VALANCE",
        "FLOOR",
        "CAB SKIN",
        "BOX SKIN",
        "GEARBOX",
        "SUMP",
        "WHEEL HOUSE",
    }
    runs = {
        "EXHAUST": ("ENGINE", "SILENCER"),
        "FUEL PIPE": ("ENGINE", "FUEL TANK"),
        "INTAKE PIPE": ("AIR BOX", "ENGINE"),
        "COOLANT HOSE": ("ENGINE", "RADIATOR"),
    }
    if truck:
        runs["PROPELLER SHAFT"] = ("GEARBOX", "DIFFERENTIAL")
    else:
        runs["DRIVE SHAFT"] = ("TRANSAXLE", "STUB AXLE")
    for run, ends in runs.items():
        group = Mesh([p for p in m.parts if p.name == run])
        for end in ends:
            other = Mesh([p for p in m.parts if p.name == end])
            assert group.tree.overlap(other.tree), (run, end)
        nearby = Mesh([p for p in m.parts if p.name in obstacles.difference(ends)])
        group.clear(nearby, run)


def openings(m):
    fixed = Mesh([p for p in m.parts if p.node not in m.doors])
    moving = {}
    for name in m.doors:
        group = [p for p in m.parts if p.node == name]
        moving[name] = []
        for share in np.linspace(0, 1, 25):
            shape = Mesh(parts.opened(group, m.doors, {name: share}))
            shape.clear(fixed, (name, share))
            moving[name].append(shape)
    for a, b in combinations(moving, 2):
        for i, first in enumerate(moving[a]):
            for j, second in enumerate(moving[b]):
                first.clear(second, (a, i, b, j))


def wheels(m, d):
    # Test the rotating wheel as a rigid unit at the steering pivot. Calipers
    # ride on the carrier and keep their orientation relative to the disc.
    limit, _ = car_running.lock(d.wheelbase, d.tracks[0], 12.8 if d.pickup else 11.1, d.section)
    for axle in m.axles:
        for side, node in axle.wheels.items():
            carrier = ("knuckle." if axle.steered else "rear_knuckle.") + side
            wheel = Mesh([p for p in m.parts if p.node == node])
            brake = Mesh([p for p in m.parts if p.node == carrier])
            wheel.clear(brake, (node, "brake"))
            pivot = np.array([axle.x, axle.y if side == "L" else -axle.y, axle.r])
            extent = np.array([0.56, 0.53, 0.56])
            fixed = Mesh(
                [
                    p
                    for p in m.parts
                    if p.node not in {node, carrier}
                    and np.all(p.V.max(0) > pivot - extent)
                    and np.all(p.V.min(0) < pivot + extent)
                ]
            )
            for angle in np.linspace(-limit, limit, 25) if axle.steered else [0.0]:
                a = math.radians(angle)
                c, s = math.cos(a), math.sin(a)
                rotation = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
                points = (wheel.p.V - pivot) @ rotation.T + pivot
                for z in np.linspace(-0.044, 0.045, 25):
                    wheel.tree = wheel.at(points + [0, 0, z])
                    wheel.clear(fixed, (node, angle, z))


if __name__ == "__main__":
    for key in ("car", "pickup"):
        sp = V.new(key)
        design = V.design_of(sp)
        model = design.make(sp, "full", True)
        lines(model, key == "pickup")
        openings(model)
        print(key, "all six openings clear", flush=True)
        wheels(model, design.frame.dimensions)
        print(key, "wheels clear", flush=True)
