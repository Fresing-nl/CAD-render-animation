"""Task 0847c: the clip for the owner's OK – the car over a ramp and a rough deck, the truck braking (the tour set
"vehicle_ride", rendered on the processor). The wheels' rolling is task 0847g's; until it is in, this script keys it itself.

    ~/venv/bin/python tasks/0847/make_ride_clip.py car|truck <out folder> [first] [last] [step]   (frames as PNG)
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
from fresing_render.blender import animation, build, drive, joints, vehicle_ride, vehicle_rig, workspaces  # noqa: E402
from fresing_render.blender.tour_sets import vehicle_ride as T  # noqa: E402
from fresing_render.core import vehicle_rig as V  # noqa: E402

which, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", f"test_{which}.step"), quality="normal")
scene = bpy.context.scene
workspaces.switch(scene, "All functions")
root = build.model_roots(scene)[0]
if which == "truck":
    root.location = (-6.0, T.BESIDE, 0.0)
bpy.ops.fresing.light_look(look="PRODUCT")
T.ground(scene)
bpy.context.view_layer.update()
anim = list(T.set_up(scene, *((root, None) if which == "car" else (None, root))).values())[0]


def rolls(k, sc, rig, ride, f0):
    js, n = vehicle_rig.joints_of(sc, rig), len(ride.pitch) - ride.tail
    for i, s, d in V.stations(vehicle_rig.spec(rig)):
        j = js[V.key(i, s, "roll")]
        if j.name not in k.jkeys:
            drive.joint_keys(k, j, "clip", f0, ride.rolled[V.key(i, s)][:n] / V.radius(d) * vehicle_rig.roll_sign(j))


vehicle_ride.AFTER.append(rolls)
print(animation.bake(scene, anim), T.check_ride(scene, f"Test {which}"))


class _B:
    pass


b = _B()
b.scene = scene
cam = T.side_camera(b, "Clip", *(((4.0, -9.5, 2.0), (4.0, 0.0, 0.7)) if which == "car" else
                                 ((4.0, -19.5, 2.4), (4.0, T.BESIDE, 1.3))), 26.0)
r = scene.render
r.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 8, True, "CPU"
r.resolution_x, r.resolution_y, r.resolution_percentage = 720, 404, 100
r.image_settings.file_format = "PNG"
r.use_persistent_data = True
a, z, step = (int(q) for q in (sys.argv[3:6] + [1, scene.frame_end, 1][len(sys.argv[3:6]):]))
for f in range(a, min(z, scene.frame_end) + 1, step):
    path = os.path.join(out, f"{f:04d}.png")
    if os.path.exists(path):
        continue
    scene.frame_set(f)
    cam.location.x = root.matrix_world.translation.x - (2.0 if which == "truck" else 0.5)      # it goes along
    scene.camera = cam
    r.filepath = path
    bpy.ops.render.render(write_still=True)
