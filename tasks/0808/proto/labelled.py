"""blender -b swash.blend --python labelled.py -- out.png pts.json : a still, and where the named parts are in it."""
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

png, js = sys.argv[sys.argv.index("--") + 1:][:2]
sc = bpy.context.scene
sc.frame_set(118)
r = sc.render
sc.camera.data.lens = 74
sc.camera.location = (2.0, -2.9, 1.35)
sc.camera.rotation_euler = (Vector((0, 0, .56)) - sc.camera.location).to_track_quat("-Z", "Y").to_euler()
r.resolution_x, r.resolution_y, r.resolution_percentage, sc.cycles.samples = 1200, 800, 100, 32
r.filepath = png
bpy.ops.render.render(write_still=True)
dg, out = bpy.context.evaluated_depsgraph_get(), {}
for o in sc.objects:
    if o.type == "MESH" and o.name[:3] != "FR ":
        e = o.evaluated_get(dg)
        n = len(e.data.vertices)
        P = [world_to_camera_view(sc, sc.camera, e.matrix_world @ e.data.vertices[i].co) for i in range(0, n, max(1, n // 60))]
        out[o.name] = [[round(p.x * 1200), round((1 - p.y) * 800), round(p.z, 2)] for p in P]
json.dump(out, open(js, "w"))
