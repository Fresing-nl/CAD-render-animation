"""Are two folders of frames the same picture? python compare.py <folder a> <folder b> [name filter]"""
import glob, os, sys
import numpy as np
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import bpy


def px(p):
    im = bpy.data.images.load(p)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
    im.pixels.foreach_get(a)
    w, h = im.size
    bpy.data.images.remove(im)
    return a.reshape(h, w, -1)[..., :3] * 255


a, b = sys.argv[1:3]
rows = []
for p in sorted(glob.glob(os.path.join(a, "*.png"))):
    q = os.path.join(b, os.path.basename(p))
    if os.path.isfile(q):
        d = np.abs(px(p) - px(q))
        rows.append((os.path.basename(p), open(p, "rb").read() == open(q, "rb").read(), d.max(), d.mean(),
                     (d.max(axis=2) > 1.5).mean() * 100))
same = sum(r[1] for r in rows)
print(f"{len(rows)} pictures, {same} the same byte for byte; largest difference {max(r[2] for r in rows):.1f} of 255, "
      f"mean {np.mean([r[3] for r in rows]):.4f}, pixels off by more than 1: {np.mean([r[4] for r in rows]):.2f} %")
