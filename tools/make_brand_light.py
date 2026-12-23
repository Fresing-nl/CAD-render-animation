"""Task 0643: the light a surface has to send so the picture shows a brand's own colour -> fresing_render/data/brand_light.npz.

The app's pictures go through Blender's AgX with the look "AgX - Medium High Contrast" (``blender/render.apply_quality``),
which makes strong colours paler. This works the curve backwards on a grid of 25 x 25 x 25 screen colours with Blender's own
OpenColorIO set-up. A colour the curve cannot show (a strong yellow, orange) gets the nearest one as the eye sees it
(least distance in OKLab). ``core/showroom.to_scene`` reads the table. Make it again when the app's look changes:

    blender -b --factory-startup --python tools/make_brand_light.py
"""
import os

import bpy
import numpy as np
import PyOpenColorIO as OCIO

N = 25
TOP = 0.985                                          # white itself would ask for endless light
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "fresing_render", "data", "brand_light.npz")


def curve():
    cfg = OCIO.Config.CreateFromFile(os.path.join(bpy.utils.system_resource("DATAFILES"), "colormanagement", "config.ocio"))
    p = OCIO.LegacyViewingPipeline()
    p.setDisplayViewTransform(OCIO.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view="AgX"))
    p.setLooksOverride("AgX - Medium High Contrast")
    p.setLooksOverrideEnabled(True)
    cpu = p.getProcessor(cfg).getDefaultCPUProcessor()

    def f(x):
        a = np.ascontiguousarray(x, np.float32).copy()
        cpu.applyRGB(a)
        return a
    return f


def oklab(srgb):
    c = np.clip(srgb, 0.0, 1.0)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lms = np.cbrt(c @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376],
                                [0.0514459929, 0.1073969566, 0.6299787005]]))
    return lms @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662],
                           [-0.0040720468, 0.4505937099, -0.8086757660]])


f = curve()
g = np.linspace(0.0, 1.0, N)
want = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
goal = oklab(np.minimum(want, TOP))
rng = np.random.default_rng(643)
best, err = None, None
for start in range(3):
    lin = np.where(want <= 0.04045, want / 12.92, ((want + 0.055) / 1.055) ** 2.4)
    x = np.log2(np.maximum(lin * (0.9, 1.6, 0.6)[start], 2.0 ** -9))
    e = np.linalg.norm(oklab(f(2.0 ** x)) - goal, axis=1)
    step = np.full(len(x), 1.0)
    for it in range(1600):
        y = np.clip(x + rng.normal(0.0, 1.0, x.shape) * step[:, None] * (rng.random(x.shape) < 0.7), -12.0, 3.6)
        q = np.linalg.norm(oklab(f(2.0 ** y)) - goal, axis=1)
        ok = q < e
        x[ok], e[ok] = y[ok], q[ok]
        step = np.clip(np.where(ok, step * 1.4, step * 0.97), 0.002, 2.0)
    if best is None:
        best, err = x.copy(), e.copy()
    else:
        ok = e < err
        best[ok], err[ok] = x[ok], e[ok]
print("BRAND LIGHT: distance (OKLab)  middle", round(float(np.median(err)), 4), " 90 %", round(float(np.quantile(err, 0.9)), 4),
      " most", round(float(err.max()), 3))
np.savez_compressed(OUT, log2=best.reshape(N, N, N, 3).astype(np.float16))
print("BRAND LIGHT:", os.path.getsize(OUT), "bytes")
