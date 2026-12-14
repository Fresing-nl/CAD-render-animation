"""0668 H: task 0512 – the travel check's grey picture stand-in (images.new + pixels, never packed): what a
Save Copy holds of it. Run: ~/venv/bin/python tasks/0668/H_outputs/standin_image.py <scratch dir>"""
import os, sys
import bpy

out = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
img = bpy.data.images.new("FR stand-in", 4, 4)            # as travel_check._stand_in makes it
img.pixels.foreach_set([0.5, 0.5, 0.5, 1.0] * 16)
img.use_fake_user = True
print("in memory:", list(img.pixels[:4]), "source", img.source, "packed", bool(img.packed_file), "dirty", img.is_dirty)
p = os.path.join(out, "standin copy.blend")
bpy.ops.wm.save_as_mainfile(filepath=p, copy=True)
bpy.ops.wm.open_mainfile(filepath=p)
im = bpy.data.images["FR stand-in"]
print("in the saved copy:", list(im.pixels[:4]), "source", im.source, "generated colour", list(im.generated_color))
