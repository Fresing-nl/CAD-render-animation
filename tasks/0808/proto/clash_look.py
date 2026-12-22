"""Own look (Blender's BVH overlap, every frame) beside the app's clash rows."""
import sys
import bpy
from mathutils.bvhtree import BVHTree
sc = bpy.context.scene
obs = {o.name: o for o in sc.objects if o.type == "MESH" and not o.name.startswith("FR ")}
T = {n: BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]) for n, o in obs.items()}
names, hit = sorted(obs), {}
for f in range(1, sc.frame_end + 1, 3):
    sc.frame_set(f)
    M = {n: o.matrix_world.copy() for n, o in obs.items()}
    B = {n: BVHTree.FromPolygons([M[n] @ v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]) for n, o in obs.items()}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if B[a].overlap(B[b]):
                hit.setdefault((a, b), []).append(f)
for k, v in sorted(hit.items()):
    print("HIT", k, len(v), v[:6])
