"""Task 0645: a copy of a Poly Haven photo with a made-up tripod patch at its nadir (an own 360° photo's stick, feet
and shadow) – to show the tripod fill. ``~/venv/bin/python tasks/0645/make_patch_photo.py <in.exr> <out.exr>``"""
import sys

import bpy
import numpy as np

src, dst = sys.argv[-2], sys.argv[-1]
img = bpy.data.images.load(src)
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h, w, 4)
lat = ((np.arange(h) + 0.5) / h - 0.5) * 180.0              # row 0 = bottom (nadir) in Blender's pixels
lon = (np.arange(w) + 0.5) / w * 360.0
# a dark, soft disc out to 72° below the horizon (r ≈ 0.55 m at 1.7 m) and a stick's streak along one azimuth
dark = np.clip((-lat - 72.0) / 4.0, 0, 1)[:, None] * np.ones((1, w))
stick = np.exp(-((lon - 200.0) / 6.0) ** 2)[None, :] * np.clip((-lat - 55.0) / 10.0, 0, 1)[:, None]
k = np.clip(0.85 * dark + 0.6 * stick, 0, 0.92)
px[:, :, :3] *= (1.0 - k)[:, :, None]
out = bpy.data.images.new("patch", w, h, float_buffer=True)
out.pixels.foreach_set(px.ravel())
out.filepath_raw = dst
out.file_format = "OPEN_EXR"
out.save()
print("written", dst)
