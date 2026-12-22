"""Own outline over a reference drawing (task 0826). The drawing stays on this machine; only the millimetres go into the report.
python outline.py <van|truck> <drawing.pgm> <x0> <y0> <mm per px> <out.png> [side|front] [cab]: x0, y0 = the pixel of the front axle's middle on the ground
(front: the vehicle's middle on the ground)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, importlib
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
name, draw, x0, y0, mm, out = sys.argv[1], sys.argv[2], *[float(v) for v in sys.argv[3:6]], sys.argv[6]
view = sys.argv[7] if len(sys.argv) > 7 else "side"
kw = {"cab": sys.argv[8]} if len(sys.argv) > 8 else {}
P, S = importlib.import_module(name).build(near=False, **kw)
D = Image.open(draw).convert("L"); W, H = D.size
def uv(V):                                                  # the drawings look at the vehicle's left side with the nose to the left
    if view == "top": return np.stack([x0 - V[:, 0] * 1000 / mm, y0 - V[:, 1] * 1000 / mm], 1)      # y0 = the middle line
    a = -V[:, 0] if view == "side" else V[:, 1]
    return np.stack([x0 + a * 1000 / mm, y0 - V[:, 2] * 1000 / mm], 1)
SKIP = ("MIRROR", "AERIAL", "LIGHT BAR", "SUN VISOR", "VISOR", "GRAB")
whole = Image.new("L", (W, H), 0); dw = ImageDraw.Draw(whole); edges = np.zeros((H, W), bool)
for p in P:
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); q = uv(p.V)
    for t in q[p.T]: d.polygon([tuple(c) for c in t], fill=255)
    if p.mat in ("interior", "seat", "dark") or p.name in ("INNER SHELL", "UNDERSIDE"): continue
    a = np.asarray(m) > 0
    e = a ^ (a & np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    edges |= e
    if not p.name.startswith(SKIP):
        for t in q[p.T]: dw.polygon([tuple(c) for c in t], fill=255)
for _ in range(2): edges = edges | np.roll(edges, 1, 0) | np.roll(edges, 1, 1)
rgb = np.stack([np.asarray(D)] * 3, 2).copy(); rgb[edges] = (230, 30, 20)
Image.fromarray(rgb).resize((W * 1800 // W, H * 1800 // W), Image.LANCZOS).save(out)
ink, own = np.asarray(D) < 110, np.asarray(whole) > 0
np.savez(out + ".npz", ink=ink, own=own, k=np.array([x0, y0, mm]))
