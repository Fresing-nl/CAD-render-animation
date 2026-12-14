"""Task 0678: does a texture material with a big pattern (0509 / 0510: box projection, one picture per ``size_m``
metres) keep its pattern on the 3D page? A 1 m picture of 4 x 4 squares (25 cm each) on the crane's parts, exported;
the page's baked tile is read back and compared with what 20 cm of the picture holds.

    ~/venv/bin/python tasks/0678/texture_scale.py <out folder>
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, texture_material, tour, web3d  # noqa: E402

OUT = os.path.abspath(sys.argv[1])
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
folder = os.path.join(OUT, "_tour")
tour.build_all(folder, "9.9.9", only=("crane",))
tour.open_set(folder, "9.9.9", "crane")
scene = bpy.context.scene
# the picture: 4 x 4 squares, black / white, plus a red stripe at the left – 256 px for 1 m
n = 256
img = np.zeros((n, n, 4), np.float32)
img[..., 3] = 1
for i in range(4):
    for j in range(4):
        if (i + j) % 2:
            img[i * 64:(i + 1) * 64, j * 64:(j + 1) * 64, :3] = 1.0
img[:, :16, :3] = (1.0, 0.0, 0.0)
path = os.path.join(OUT, "checker_1m.png")
im = bpy.data.images.new("checker_1m", n, n, alpha=True)
im.pixels.foreach_set(img.ravel())
im.filepath_raw = path
im.file_format = "PNG"
im.save()
mat = texture_material.build("Checker 1 m", {"colour": path}, 1.0, pack=True)
parts = list(build.iter_parts(scene))
for ob in parts:
    ob.data.materials.clear()
    ob.data.materials.append(mat)
out = web3d.export(scene, os.path.join(OUT, "texture.glb"), size=512, hide_names=False, page=False)
glb = open(out["path"], "rb").read()
jl = struct.unpack_from("<I", glb, 12)[0]
gl = json.loads(glb[20:20 + jl])
binstart = 20 + jl + 8
rep = {"images": len(gl.get("images", [])), "materials": [m.get("name") for m in gl.get("materials", [])]}
saved = []
for k, imd in enumerate(gl.get("images", [])):
    bv = gl["bufferViews"][imd["bufferView"]]
    data = glb[binstart + bv.get("byteOffset", 0): binstart + bv.get("byteOffset", 0) + bv["byteLength"]]
    ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(imd.get("mimeType"), "bin")
    p = os.path.join(OUT, f"page_image_{k}.{ext}")
    open(p, "wb").write(data)
    saved.append(p)
rep["saved"] = saved
rep["tile_m"] = 0.2
rep["note"] = ("20 cm of the 1 m picture = 0.8 of one 25 cm square: a tile of one colour and a bit of the next; "
               "repeated every 20 cm on the page instead of 4 squares per metre")
print(json.dumps(rep, indent=1))
json.dump(rep, open(os.path.join(OUT, "texture.json"), "w"), indent=1)
