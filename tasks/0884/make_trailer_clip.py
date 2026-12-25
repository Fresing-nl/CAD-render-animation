"""Task 0884c: the clip for the owner's OK – a pole trailer round a tight corner, stiff and steered beside each other, then a semi-trailer
backed to a dock (the tour set "trailers", rendered on the processor).

    ~/venv/bin/python tasks/0884/make_trailer_clip.py stiff|steered|dock <out folder> [part] [of] [step]    (frames as PNG; part 0 … of - 1)
    ~/venv/bin/python tasks/0884/make_trailer_clip.py film <out folder> <clip.mp4>                          (puts them together)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
which, out = sys.argv[1], sys.argv[2]
FPS = 25


def camera(scene, eye, at, lens):
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    scene.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_end = lens, 1000.0
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    return cam


def frames():
    import fresing_render
    fresing_render.register()
    from fresing_render.blender import animation, workspaces
    from fresing_render.blender.tour_sets import trailers as T
    part, of, step = (int(q) for q in (sys.argv[3:6] + ["0", "1", "4"][len(sys.argv[3:6]):]))
    folder = os.path.join(out, which)
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    T.yard(scene)
    a = T.dock(scene) if which == "dock" else T.corner(scene, (int(which == "steered"),))
    animation.bake(scene, a)
    r = scene.render
    if which == "dock":
        x, y = T.DOCK_AT
        eye, at, lens = (x + 40.0, y - 26.0, 12.0), (x + 20.0, y + 5.5, 0.5), 27.0
        r.resolution_x, r.resolution_y = 1280, 720
    else:
        x, y = (0.0, 0.0) if which == "stiff" else T.BESIDE
        eye, at, lens = (x + 47.0, y - 21.0, 23.0), (x + 36.5, y + 10.5, 0.0), 27.0
        r.resolution_x, r.resolution_y = 638, 720
    cam = camera(scene, eye, at, lens)
    sun = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.2, 0.03, (0.65, 0.35, 0.4)
    scene.collection.objects.link(sun)
    w = bpy.data.worlds.new("Clip sky")
    scene.world = w
    next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.55, 0.68, 0.85, 1.0)
    r.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 6, True, "CPU"
    r.resolution_percentage, r.use_persistent_data = 75, True
    r.image_settings.file_format = "PNG"
    first = 1 if which == "dock" else int(10.0 * FPS)                 # (the straight run up to the corner is left out)
    todo = list(range(first, scene.frame_end + 1, step))
    print(len(todo), "frames", flush=True)
    for i, f in enumerate(todo):
        path = os.path.join(folder, f"{i:04d}.png")
        if i % of != part or os.path.exists(path):
            continue
        scene.frame_set(f)
        scene.camera = cam
        r.filepath = path
        bpy.ops.render.render(write_still=True)


if which != "film":
    frames()
