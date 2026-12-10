"""Task 0587: the studio light pictures (core/studio.env_pixels, blender/world._studio_pixels) – today vs a separable
NumPy version: a box's mask is fx(longitude) x fy(latitude), so it is worked out on one row and one column (3,072
numbers) instead of on all 2,097,152 pixels, and its complex exponential (np.angle(np.exp(1j*…))) on 2,048 numbers.

    ~/venv/bin/python tasks/0587/studio_numpy.py
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from fresing_render.core import studio  # noqa: E402


def env_pixels_separable(kind, width=2048, height=1024):
    v = (np.arange(height) + 0.5) / height
    u = (np.arange(width) + 0.5) / width
    lat = (v - 0.5) * math.pi                              # (H,)
    lon = (u - 0.5) * 2 * math.pi                          # (W,)
    LON, LAT = np.meshgrid(lon, lat)
    if kind == "OVERCAST":
        return studio.env_pixels(kind, width, height)      # no boxes: today's is already cheap
    d = studio.DESIGNS[kind]
    base = np.where(LAT >= 0, d.sky + d.sky_top * np.clip(np.sin(LAT), 0, 1) ** 0.6, d.ground)
    img = np.repeat(base[:, :, None], 3, axis=2).astype(np.float32)
    for b in d.boxes:
        dlon = np.angle(np.exp(1j * (lon - math.radians(-b.az))))          # one row
        dlat = lat - math.radians(b.el)                                     # one column
        edge = 0.02
        fx = np.clip((math.radians(b.w) / 2 - np.abs(dlon)) / edge, 0, 1)
        fy = np.clip((math.radians(b.h) / 2 - np.abs(dlat)) / edge, 0, 1)
        rows = np.nonzero(fy)[0]
        cols = np.nonzero(fx)[0]
        if not len(rows) or not len(cols):
            continue
        mask = fy[rows][:, None] * fx[cols][None, :]                         # only the box's own rectangle
        r0, r1, c0, c1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
        if r1 - r0 == len(rows) and c1 - c0 == len(cols):
            for c in range(3):
                img[r0:r1, c0:c1, c] += mask * b.power * b.tint[c]
        else:                                                               # a box across the picture's seam
            full = fy[:, None] * fx[None, :]
            for c in range(3):
                img[:, :, c] += full * b.power * b.tint[c]
    alpha = np.ones(img.shape[:2] + (1,), np.float32)
    return np.concatenate([img, alpha], axis=2).astype(np.float32)


for kind, w in (("PRODUCT", 2048), ("WHITE", 1024), ("DARK", 2048)):
    h = w // 2
    t = time.perf_counter(); a = studio.env_pixels(kind, w, h); ta = time.perf_counter() - t
    t = time.perf_counter(); b = env_pixels_separable(kind, w, h); tb = time.perf_counter() - t
    print(f"{kind:8} {w}x{h}: today {ta:.3f} s, separable {tb:.3f} s  x{ta / tb:.0f}; "
          f"largest difference {float(np.abs(a - b).max()):.2e} (of values up to {float(a.max()):.1f})")
