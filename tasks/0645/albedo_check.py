"""Task 0645: today's photo ground colour = photo × π / E (E = the light falling on flat ground from the photo's upper
half). A real ground reflects at most ~0.4 (fresh concrete), asphalt ~0.05–0.15. Above 1 the ground gives back more
light than reaches it. Prints per photo: E, and the ground colour's share above 0.5 and above 1 within 20 m.

    ~/venv/bin/python tasks/0645/albedo_check.py <photos folder> [res]
"""
import json
import math
import os
import sys

import bpy
import numpy as np

folder = sys.argv[-2] if len(sys.argv) > 2 and os.path.isdir(sys.argv[-2]) else sys.argv[-1]
res = sys.argv[-1] if not os.path.isdir(sys.argv[-1]) else "1k"
out = {}
for f in sorted(os.listdir(folder)):
    if not f.endswith(f"_{res}.exr"):
        continue
    img = bpy.data.images.load(os.path.join(folder, f))
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[:, :, :3].astype(np.float64)
    lat = ((np.arange(h) + 0.5) / h - 0.5) * math.pi
    wt = np.where(lat > 0, np.sin(lat) * np.cos(lat), 0.0) * (math.pi / h) * (2 * math.pi / w)
    E = (px * wt[:, None, None]).sum(axis=(0, 1))
    # the ground rows: from straight down to 1.7 m / 20 m below the horizon (≈ -4.9°)
    rows = (lat < -math.atan(1.7 / 20.0))
    g = px[rows] * math.pi / E
    lum = g @ np.array([0.2126, 0.7152, 0.0722])
    out[f.rsplit("_", 1)[0]] = {"E": [round(x, 3) for x in E], "albedo_median": round(float(np.median(lum)), 2),
                                "albedo_p99": round(float(np.percentile(lum, 99)), 2),
                                "share_over_0.5": round(float((lum > 0.5).mean()), 3),
                                "share_over_1": round(float((lum > 1.0).mean()), 4)}
    bpy.data.images.remove(img)
print(json.dumps(out, indent=1))
