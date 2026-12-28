"""Task 0886: the clip for the owner's OK – the tour set "vehicle_cab" from five places, rendered on the processor.

    ~/venv/bin/python tasks/0886/make_cab_clip.py <out folder> <part 0…1> <of 1…2>      (two at a time share the pictures)
    then: ffmpeg -framerate 25 -pattern_type glob -i '<out folder>/*.png' … (the last line of this file)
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
from fresing_render.blender import animation, vehicles  # noqa: E402
from fresing_render.blender.tour_sets import vehicle_cab as T  # noqa: E402

out, part, of = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs(out, exist_ok=True)
vehicles.FOLDER[0] = os.path.join(out, "shapes")
scene = bpy.context.scene
a, rig = T.set_up(scene)
bpy.ops.fresing.light_look(look="PRODUCT")
print(animation.bake(scene, a), T.check_cab(scene))
drive_ends = round(a.blocks[0].duration * 25)
end = scene.frame_end
# first, last, every n-th picture, where the camera is and looks from the truck (m, going along), its lens, words
SHOTS = (
    (112, 192, 1, (3.6, 9.0, 1.9), (-.4, 0, 1.75), 45, "Over a speed bump"),
    (112, 192, 1, (-3.0, 2.5, 2.3), (.05, 0, 1.02), 38, "The same with the cab left out: its springs, dampers and hoses"),
    (192, 372, 2, (10.5, -1.6, 2.1), (0, 0, 1.75), 50, "Through a bend (twice as fast)"),
    (drive_ends - 85, drive_ends + 50, 1, (2.8, 9.5, 1.9), (-.4, 0, 1.75), 45, "It brakes hard, then its engine idles"),
    (drive_ends + 52, end - 12, 3, (4.4, 9.4, 3.0), (.7, 0, 1.75), 32, "The cab tilts forward (three times as fast)"),
)
r = scene.render
r.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 6, True, "CPU"
r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 540, 100
r.image_settings.file_format, r.use_persistent_data, r.threads_mode, r.threads = "PNG", True, "FIXED", 4 // of
cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
scene.collection.objects.link(cam)
r.use_stamp, r.use_stamp_note, r.stamp_font_size, r.stamp_background = True, True, 20, (.02, .02, .02, .85)
for n in ("date", "time", "render_time", "frame", "camera", "scene", "filename", "lens", "marker", "memory", "hostname", "frame_range", "sequencer_strip"):
    if hasattr(r, "use_stamp_" + n):
        setattr(r, "use_stamp_" + n, False)
r.use_stamp_labels, r.stamp_foreground = False, (1, 1, 1, 1)
CAB = [o for o in vehicles._own_objects(rig.top) if o.get(vehicles.PART) in ("cab", "hatch", "steer", "door_fl", "door_fr", "mirror_l", "mirror_r")]
i = 0
for first, last, every, eye, at, lens, words in SHOTS:
    for f in range(first, last + 1, every):
        i += 1
        path = os.path.join(out, f"{i:04d}.png")
        if i % of != part or os.path.exists(path):
            continue
        scene.frame_set(f)
        W = rig.top.matrix_world
        # it goes along on the flat: the camera neither nods nor bobs, so what moves in the picture is the truck
        flat = Matrix.Translation((W.translation.x, W.translation.y, 0.0)) @ Matrix.Rotation(W.to_euler("XYZ").z, 4, "Z")
        e, q = flat @ Vector(eye), flat @ Vector(at)
        cam.matrix_world, cam.data.lens = Matrix.LocRotScale(e, (q - e).to_track_quat("-Z", "Y"), None), lens
        for o in CAB:
            o.hide_render = "left out" in words
        scene.camera, r.stamp_note_text, r.filepath = cam, words, path
        bpy.ops.render.render(write_still=True)
print("pictures", i)
# ffmpeg -framerate 25 -pattern_type glob -i "$OUT/*.png" -c:v libx264 -crf 25 -pix_fmt yuv420p tasks/0886/cab_clip.mp4
