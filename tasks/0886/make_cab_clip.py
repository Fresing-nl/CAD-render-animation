"""Task 0886: the clip for the owner's OK – the tour set "vehicle_cab" from seven places, rendered on the processor.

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
ROAD = (88.0, 8.0, 1.9)                 # the camera that stands on the road, ahead of the bend: it turns and zooms after the truck, no more
CLOSE = "Close by: "
POST = (-1.30, 1.30)
# first, last, every n-th picture, where the camera is and looks from the truck (m, going along), its lens, words
SHOTS = (
    (112, 192, 1, (3.6, 9.0, 1.9), (-.4, 0, 1.75), 45, "Over a speed bump"),
    (112, 192, 1, (-3.0, 2.5, 2.3), (.05, 0, 1.02), 38, "The same with the cab left out: its springs, dampers and hoses"),
    (178, 262, 1, ROAD, (1.2, 0, 2.6), None, "Into a bend: the two red posts stay upright, the cab leans outwards"),
    (drive_ends - 85, drive_ends + 50, 1, (2.8, 9.5, 1.9), (-.4, 0, 1.75), 45, "It brakes hard, then its engine idles"),
    (drive_ends + 52, end - 12, 3, (4.4, 9.4, 3.0), (.7, 0, 2.3), 31, "The cab tilts forward (three times as fast)"),
    (678, 721, 1, (-1.75, -.80, 1.65), (.1, -.42, 1.08), 26, CLOSE + "the locks let go"),
    (722, 779, 1, (.15, -.05, 1.60), (.75, -.50, 1.12), 20, CLOSE + "the cylinder goes out and pushes the cab over"),
)
r = scene.render
r.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 4, True, "CPU"
r.resolution_x, r.resolution_y, r.resolution_percentage = 800, 450, 100
r.image_settings.file_format, r.use_persistent_data, r.threads_mode, r.threads = "PNG", True, "FIXED", 4 // of
cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
scene.collection.objects.link(cam)
r.use_stamp, r.use_stamp_note, r.stamp_font_size, r.stamp_background = True, True, 17, (.02, .02, .02, .85)
for n in ("date", "time", "render_time", "frame", "camera", "scene", "filename", "lens", "marker", "memory", "hostname", "frame_range", "sequencer_strip"):
    if hasattr(r, "use_stamp_" + n):
        setattr(r, "use_stamp_" + n, False)
r.use_stamp_labels, r.stamp_foreground = False, (1, 1, 1, 1)
CAB = [o for o in vehicles._own_objects(rig.top) if o.get(vehicles.PART) in ("cab", "hatch", "steer", "door_fl", "door_fr", "mirror_l", "mirror_r")]
red = bpy.data.materials.new("Post")
red.use_nodes = True
red.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.8, .03, .02, 1)
posts = []                                                       # go along beside the cab, always upright: what one sees the lean by
for y in POST:
    bpy.ops.mesh.primitive_cylinder_add(radius=.018, depth=3.7)
    posts.append((bpy.context.object, Vector((1.62, y, 2.15))))
    posts[-1][0].data.materials.append(red)
lamp = bpy.data.objects.new("Lamp for the close shots", bpy.data.lights.new("Lamp for the close shots", "AREA"))
lamp.data.size = .8
scene.collection.objects.link(lamp)
ONLY = [int(q) for q in os.environ.get("ONLY", "").split(",") if q]
i = 0
for first, last, every, eye, at, lens, words in SHOTS:
    for f in range(first, last + 1, every):
        i += 1
        path = os.path.join(out, f"{i:04d}.png")
        if i % of != part or os.path.exists(path):
            continue
        if ONLY and i not in ONLY:
            continue
        scene.frame_set(f)
        W = rig.top.matrix_world
        # it goes along on the flat: the camera neither nods nor bobs, so what moves in the picture is the truck
        flat = Matrix.Translation((W.translation.x, W.translation.y, 0.0)) @ Matrix.Rotation(W.to_euler("XYZ").z, 4, "Z")
        e, q = Vector(eye) if eye is ROAD else flat @ Vector(eye), flat @ Vector(at)
        cam.matrix_world = Matrix.LocRotScale(e, (q - e).to_track_quat("-Z", "Y"), None)
        cam.data.lens, cam.data.clip_end, cam.data.clip_start = lens or 36 * (q - e).length / 5.0, 500.0, .02
        for o, at_ in posts:
            o.location, o.hide_render = flat @ at_, eye is not ROAD
        lamp.data.energy = 14.0 if "locks" in words else 45.0
        lamp.matrix_world, lamp.hide_render = Matrix.LocRotScale(e + Vector((0, 0, .15)), (q - e).to_track_quat("-Z", "Y"), None), CLOSE not in words
        for o in CAB:
            o.hide_render = "left out" in words
        scene.camera, r.stamp_note_text, r.filepath = cam, words, path
        bpy.ops.render.render(write_still=True)
print("pictures", i)
# ffmpeg -framerate 25 -pattern_type glob -i "$OUT/*.png" -c:v libx264 -crf 25 -pix_fmt yuv420p clip.mp4 (then to the private clips repository, 0886/clip.mp4)
