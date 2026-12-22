"""How much each thing left out changes the picture inside the vehicle's outline: 5 m, and 20 m (the same picture 4 x smaller)."""
import sys, os, numpy as np, bpy
d = sys.argv[1]
def px(f):
    i = bpy.data.images.load(os.path.join(d, f)); i.colorspace_settings.name = "Non-Color"
    a = np.array(i.pixels[:], np.float32).reshape(i.size[1], i.size[0], 4); return a
def small(a): h, w = a.shape[0] // 4 * 4, a.shape[1] // 4 * 4; return a[:h, :w].reshape(h // 4, 4, w // 4, 4, -1).mean((1, 3))
rows = {}
for v in ("van", "truck"):
    m = px(f"{v}_mask.png")[..., 3] > .5; b = px(f"{v}_nothing.png")[..., :3]
    ms = small(m[..., None].astype(np.float32))[..., 0] > .5
    for it in "curve gaps edges lamps tyres coat dirt inside plate mirrors under".split():
        a = px(f"{v}_{it}.png")[..., :3]; D = np.abs(a - b).mean(2) * 255; E = np.abs(small(a) - small(b)).mean(2) * 255
        rows.setdefault(it, []).extend([D[m].mean(), (D[m] > 12).mean() * 100, E[ms].mean(), (E[ms] > 12).mean() * 100])
for it, r in sorted(rows.items(), key=lambda q: -(q[1][1] + q[1][5])): print("%-8s" % it, " ".join("%6.1f" % x for x in r))
