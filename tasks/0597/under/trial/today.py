"""Trial: what the app gives today with a camera 3 m under its sea (no prototype)."""
import os, sys, time, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setup import build
import bpy
from mathutils import Vector
sea = sys.argv[-1] if sys.argv[-1].isupper() else "NORTH_SEA"
sc = build("/tmp/claude-0/s/862836474227/scratchpad/work", sea=sea)
print("floor hide", bpy.data.objects["FR Floor"].hide_render)
cam = sc.camera
cam.data.lens = 18
eye, at = Vector((-14.0, -12.0, -3.0)), Vector((6.0, 0.0, -1.0))
cam.matrix_world = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
cam.matrix_world.translation = eye
sc.frame_set(36)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "img", f"trial_today_{sea.lower()}.jpg")
sc.render.filepath = out
t0 = time.perf_counter(); bpy.ops.render.render(write_still=True); print("render s", round(time.perf_counter()-t0, 1))
