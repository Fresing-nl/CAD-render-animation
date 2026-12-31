"""World-space triangle interference at 101 positions, including moving catches."""

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

import make as m
import objects


def rotate(p, a):
    t = Matrix.Translation
    return t(p) @ Matrix.Rotation(a, 4, "X") @ t(-m.V(p))


def sweep(steps=100):
    m.reset()
    indices = objects.chair()
    dg = bpy.context.evaluated_depsgraph_get()
    groups = []
    for a, b in zip(indices, indices[1:]):
        group = []
        for o in m.parts[a:b]:
            name = o.name.split(".")[0]
            if name in ("Hinge", "Drive"):
                continue
            ob = o.evaluated_get(dg)
            d = ob.data
            group.append(
                (name, [ob.matrix_world @ v.co for v in d.vertices], [p.vertices[:] for p in d.polygons])
            )
        groups.append(group)
    problems = {}
    for i in range(steps + 1):
        f = i / steps
        prior = []
        transforms = [
            Matrix.Identity(4),
            rotate(objects.HINGE, objects.rear_angle(f)),
            rotate(objects.SEAT, objects.seat_angle(f)),
        ]
        for group, t in zip(groups, transforms):
            current = []
            for name, v, faces in group:
                tr = t @ rotate((0, -123, 417), objects.catch_angle(f)) if name == "Latch" else t
                tree = BVHTree.FromPolygons([tr @ p for p in v], faces)
                for label, bvh in prior:
                    if bvh.overlap(tree):
                        problems.setdefault((label, name), []).append(i)
                current.append((name, tree))
            prior.extend(current)
    return {k: (min(v), max(v)) for k, v in problems.items()}


if __name__ == "__main__":
    hits = sweep()
    print("101 positions", hits)
    assert not hits
