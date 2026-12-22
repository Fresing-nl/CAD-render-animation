"""blender -b x.blend --python render.py -- <folder> <first> <last> [w h samples]"""
import bpy
import sys
a = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene
r = sc.render
r.resolution_percentage = 100
if len(a) > 3:
    r.resolution_x, r.resolution_y, sc.cycles.samples = map(int, a[3:6])
sc.frame_start, sc.frame_end = int(a[1]), int(a[2])
r.filepath = a[0] + "/f_"
r.image_settings.file_format = "PNG"
bpy.ops.render.render(animation=True)
