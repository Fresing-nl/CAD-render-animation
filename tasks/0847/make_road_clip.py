"""Task 0847d: the clip for the owner's OK – a street with a speed bump and potholes, a yard full of potholes, a muddy track with ruts
through water (the tour set "vehicle_road", rendered on the processor, the camera beside the vehicle).

    ~/venv/bin/python tasks/0847/make_road_clip.py street|yard|track <out folder> [first] [last] [step]   (frames as PNG)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
import fresing_render  # noqa: E402

fresing_render.register()
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from fresing_render.blender import animation, build, drive, drive_road, vehicle_ride, vehicle_rig, workspaces  # noqa: E402
from fresing_render.blender.tour_sets import vehicle_road as T  # noqa: E402
from fresing_render.blender.tour_sets.vehicle_ride import side_camera  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402

name, out = sys.argv[1], sys.argv[2]
key = "truck" if name == "track" else "car"
os.makedirs(out, exist_ok=True)
bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", f"test_{key}.step"), quality="normal")
scene = bpy.context.scene
workspaces.switch(scene, "All functions")
T.site(scene)
t, root = drive_road.terrain(scene), build.model_roots(scene)[0]
at = (30.0, 10.0) if key == "car" else (-44.0, 34.0)
root.location = (*at, float(t.height(*(np.array([v]) for v in at))[0]) + 0.1)
bpy.context.view_layer.update()
anim = T.set_up(scene, *((root, None) if key == "car" else (None, root)))[name]


def rolls(k, sc, rig, ride, f0):
    """The wheels turn as far as they go (task 0847g does it in the app)."""
    js, n = vehicle_rig.joints_of(sc, rig), len(ride.pitch) - ride.tail
    for i, s, d in V.stations(vehicle_rig.spec(rig)):
        j = js[V.key(i, s, "roll")]
        if j.name not in k.jkeys:
            drive.joint_keys(k, j, "clip", f0, ride.rolled[V.key(i, s)][:n] / V.radius(d) * vehicle_rig.roll_sign(j))


vehicle_ride.AFTER.append(rolls)
print(animation.bake(scene, anim)["warnings"], T.check(scene, f"Test {key}", 0.03))


class _B:
    pass


b = _B()
b.scene = scene
cam = side_camera(b, "Clip", *T.VIEWS[name], 30.0)
r = scene.render
r.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 8, True, "CPU"
r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 360, 100
r.image_settings.file_format = "PNG"
r.use_persistent_data = True
a, z, step = (int(q) for q in (sys.argv[3:6] + [1, scene.frame_end, 1][len(sys.argv[3:6]):]))
OFF = {"street": (1.0, -8.5, 1.9), "yard": (1.5, -7.5, 1.7), "track": (6.0, -12.0, 3.0)}[name]
for f in range(a, min(z, scene.frame_end) + 1, step):
    path = os.path.join(out, f"{f:04d}.png")
    if os.path.exists(path):
        continue
    scene.frame_set(f)
    p = root.matrix_world.translation.copy()
    eye = Vector((p.x + OFF[0], p.y + OFF[1], float(t.height(np.array([p.x + OFF[0]]), np.array([p.y + OFF[1]]))[0]) + OFF[2]))
    m = (Vector((p.x, p.y, p.z + 0.7)) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    scene.camera = cam
    r.filepath = path
    bpy.ops.render.render(write_still=True)
print("frames", scene.frame_end)
