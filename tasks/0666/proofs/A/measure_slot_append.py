"""Why a new workshop part costs more on a big scene: Mesh.materials.append on a new mesh with N other objects."""
import sys
import time

from _common import bpy, scene, say

N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
sc = scene()
me = bpy.data.meshes.new("tri")
coll = bpy.data.collections.new("many")
for i in range(N):
    coll.objects.link(bpy.data.objects.new(f"o{i}", me))
sc.collection.children.link(coll)
bpy.context.view_layer.update()
mats = [bpy.data.materials.new(f"m{i}") for i in range(22)]
m2 = bpy.data.meshes.new("new")
ob = bpy.data.objects.new("new", m2)
sc.collection.objects.link(ob)
t0 = time.perf_counter()
for m in mats:
    m2.materials.append(m)
say("time", f"N={N}: 22 slots appended to one new mesh: {time.perf_counter() - t0:.3f} s")
