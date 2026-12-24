"""Task 0643: are the brand's colours the brand's in the rendered picture? A kit whose logo is six flat fields is put on
the stand, the camera looks straight at the wall, the fields' middles are read. Prints one line per colour (0 … 255).

    ~/venv/bin/python tasks/0643/colours.py [exposure] [brightness] [style]
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, REPO)
KITS = tempfile.mkdtemp()
os.environ["FRESING_BRAND_KITS_DIR"] = KITS
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import brand  # noqa: E402

EXP, LIGHT, STYLE = (sys.argv[1:] + ["0", "1", "WHITE"][len(sys.argv) - 1:])[:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
s = sc.fresing
assert bpy.ops.fresing.import_step(filepath=os.path.join(REPO, "fresing_render", "data", "test_mill.step")) == {"FINISHED"}
FIELDS = ["#E4002B", "#0057B8", "#00843D", "#F2A900", "#808080", "#FFFFFF"]
px = np.ones((200, 1200, 4), np.float32)
for i, c in enumerate(FIELDS):
    px[:, i * 200:(i + 1) * 200, :3] = brand.hex_to_rgb(c)
px[:, :4, 3] = 0.0                                   # (see-through somewhere: the panel stays the first colour)
png = os.path.join(KITS, "f.png")
brand.write_png(png, np.round(px * 255).astype(np.uint8))
brand.save_kit(KITS, brand.BrandKit("Fields", color1="#1A2027", color2="#F2A03D"), png)
s.use_gpu = False
s.env_stand_kit = "Fields"
s.env_stand_style = STYLE
s.exposure, s.light_strength = float(EXP), float(LIGHT)
s.background = "SHOWROOM"
from fresing_render.blender import render, surroundings as SB  # noqa: E402

ob = next(o for o in SB._objects(sc) if o.name.endswith("logo"))
bpy.context.view_layer.update()
co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
cd = bpy.data.cameras.new("c")
cd.type, cd.ortho_scale = "ORTHO", float(np.ptp(co[:, 0])) * 1.1
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
cam.location = (co[:, 0].mean(), co[:, 1].min() - 0.3, co[:, 2].mean())
cam.rotation_euler = (np.pi / 2, 0, 0)
sc.camera = cam
s.out_format, s.out_custom_w, s.out_custom_h = "custom", 440, 90
sc.render.resolution_x, sc.render.resolution_y = 440, 90
out = os.path.join(KITS, "o.png")
render.render_still(sc, s, "draft", filepath=out)
img = bpy.data.images.load(out)
w, h = img.size
a = np.array(img.pixels[:]).reshape(h, w, 4)
if img.depth > 32:                                   # (a 16-bit PNG loads as linear values)
    a = np.where(a <= 0.0031308, 12.92 * a, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)
for i, c in enumerate(FIELDS):
    x = int(w * (0.5 + ((i + 0.5) / 6 - 0.5) / 1.1))
    got = np.median(a[h // 2 - 3:h // 2 + 4, x - 3:x + 4, :3].reshape(-1, 3), axis=0) * 255
    want = np.array(brand.hex_to_rgb(c)) * 255
    print("COLOUR", c, "want", want.round().astype(int), "got", got.round(1), "largest off", round(float(np.abs(got - want).max()), 1))
x = int(w * 0.02)
got = np.median(a[h // 2 - 3:h // 2 + 4, x:x + 4, :3].reshape(-1, 3), axis=0) * 255
print("PANEL #1A2027", got.round(1))
