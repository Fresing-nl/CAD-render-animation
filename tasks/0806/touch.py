"""Study 0806: do animals go through each other? Every picture of a clip: the drawn shapes of near neighbours tested
against each other, face by face. ``~/venv/bin/python tasks/0806/touch.py quay|ship|field|pile <work>``"""
import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import scenes  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

what, work = sys.argv[1], sys.argv[2]
sc, f0, n = getattr(scenes, what)(SimpleNamespace(work=work, f0=0, life=True, seed=0, size=(640, 360), samples=1, threads=2))
names = {"quay": ("Gulls",), "ship": ("Gulls",), "field": ("Cows",), "pile": ("Silver fish", "Brown fish")}[what]
keep = [o for o in sc.objects if o.name in names]
print("animal objects", [o.name for o in keep])
for o in sc.objects:                     # only the animals are worked out (the tables they read stay)
    if o not in keep:
        o.hide_viewport = True
hits, shapes = [], {}
for i in range(n):
    sc.frame_set(f0 + i)
    dg = bpy.context.evaluated_depsgraph_get()
    A = []
    for d in dg.object_instances:
        if d.is_instance and d.object.type == "MESH" and d.parent and d.parent.original in keep:
            me = d.object.data
            key = d.object.name
            if key not in shapes:
                shapes[key] = ([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
            A.append((key, d.matrix_world.copy()))
    C = np.array([m.translation for _, m in A])
    R = [max(v.length for v in shapes[k][0]) * m.median_scale for k, m in A]
    tree = {}
    for a in range(len(A)):
        near = np.where(np.linalg.norm(C - C[a], axis=1) < np.array(R) + R[a])[0]
        for b in near[near > a]:
            for j in (a, int(b)):
                if j not in tree:
                    k, m = A[j]
                    tree[j] = BVHTree.FromPolygons([m @ v for v in shapes[k][0]], shapes[k][1])
            if tree[a].overlap(tree[int(b)]):
                hits.append((i, a, int(b)))
k, m = A[0]                              # the test itself: a copy set a little to the side must be seen
one, two = (BVHTree.FromPolygons([w @ v for v in shapes[k][0]], shapes[k][1]) for w in (m, Matrix.Translation((0, 0.05 * R[0], 0)) @ m))
assert one.overlap(two), "the test sees nothing"
print("RESULT", json.dumps({"clip": what, "animals": len(A), "pictures": n, "pictures_with_a_touch": len({h[0] for h in hits}),
                  "pairs": sorted({(h[1], h[2]) for h in hits})[:20], "first": hits[:12]}))
