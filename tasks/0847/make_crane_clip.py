"""Task 0847f: the clip for the owner's OK – the AT-40 drives in and sets itself up (the button's own function), rendered on the processor.

    ~/venv/bin/python tasks/0847/make_crane_clip.py <out folder> <start> <step> [last] [WxH]    (every step-th picture as PNG, from start)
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
from mathutils import Matrix, Vector  # noqa: E402
from fresing_render.blender import animation, cameras, crane_arrival, lifting, surroundings, workspaces  # noqa: E402
from fresing_render.blender.tour_sets import crane_arrival as T  # noqa: E402

out, start, step = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs(out, exist_ok=True)
scene = bpy.context.scene
workspaces.switch(scene, "All functions")
crane = lifting.place(bpy.context, os.path.join(T.DATA, "lifting", T.CRANE), location=(0.0, 0.0, 0.0), heading=0.0)
bpy.context.view_layer.update()
bpy.ops.fresing.light_look(look="SUN")
scene.fresing.background = "SKY"
bpy.context.view_layer.update()
for kind, x, y, turn in (("CONTAINER", 9.0, 9.5, 0.1), ("CONTAINER", 9.0, 12.4, 0.1), ("PERSON", 5.0, 7.0, -2.0)):
    ob = surroundings.add_prop(scene, kind)
    ob.location, ob.rotation_euler = (x, y, ob.location.z), (0.0, 0.0, turn)
got = crane_arrival.make(scene, crane, side="LEFT", far=5.0, speed=11.0 / 3.6, how="Working")
crane, root = lifting.crane_named(scene, T.CRANE), lifting.crane_named(scene, T.CRANE).root
a = got["anim"]
a.tail = 1.0
info = animation.bake(scene, a)
print(info, got["notes"], T.check_arrival(scene))
steps = {b.name: (animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)) for b in a.blocks}
print(steps)
cam = cameras.add_camera(scene, "FRONT", 28.0, "Clip")
r = scene.render
r.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 8, True, "CPU"
w, h = (sys.argv[5] if len(sys.argv) > 5 else "720x404").split("x")
r.resolution_x, r.resolution_y, r.resolution_percentage = int(w), int(h), 100
r.image_settings.file_format = "PNG"
r.use_persistent_data = True


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def look(f):
    """Close beside its wheels while it comes and steers, then back until the whole boom fits."""
    near = ease((f - 0.55 * steps["Drives in"][1]) / (0.35 * steps["Drives in"][1]))
    up = ease((f - steps["Boom up"][0]) / (steps["Boom out"][0] - steps["Boom up"][0]))
    legs = ease((f - steps["Legs out"][0] + 40) / 70)
    at = root.matrix_world @ Vector((3.0, 0.0, 1.5))
    eye = Vector((-6.0, -6.0, 2.2)).lerp(Vector((13.0, -11.5, 2.8)), near).lerp(Vector((13.0, -9.5, 2.6)), legs).lerp(Vector((25.0, -34.0, 6.5)), up)
    aim = at.lerp(Vector((2.5, 0.0, 1.1)), legs).lerp(Vector((2.0, 0.0, 9.5)), up)
    cam.matrix_world = Matrix.LocRotScale(eye, (aim - eye).to_track_quat("-Z", "Y"), None)
    cam.data.lens = 40.0 - 14.0 * near


last = min(int(sys.argv[4]) if len(sys.argv) > 4 else scene.frame_end, scene.frame_end)
for f in range(start, last + 1, step):
    path = os.path.join(out, f"{f:04d}.png")
    if os.path.exists(path):
        continue
    scene.frame_set(f)
    look(f)
    bpy.context.view_layer.update()
    scene.camera = cam
    r.filepath = path
    bpy.ops.render.render(write_still=True)
