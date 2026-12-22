"""Scale of a reference drawing (task 0826, tasks/0826/FROM-PICTURES.md): set from the wheelbase, checked on sizes that did not set it.
python scale.py <drawing.pgm> <row top> <row bottom> <front axle px> <rear axle px> <wheelbase mm> "<name>:<px a>:<px b>:<mm>,..."
The pixels are rough readings: each is moved to the nearest upright line in those rows (its middle, to a part of a pixel)."""
import sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
A = 255 - np.asarray(Image.open(sys.argv[1]).convert("L"), float)
r0, r1 = int(sys.argv[2]), int(sys.argv[3])
col = A[r0:r1].mean(0)


def line(x, reach=30):
    a = int(max(0, x - reach)); w = col[a:int(x + reach)]
    p = int(np.argmax(w - .3 * np.abs(np.arange(len(w)) - (x - a)))); s = slice(max(0, p - 5), p + 6)
    return a + float((np.arange(len(w))[s] * w[s]).sum() / w[s].sum()), w[p] / 255


f, r = line(float(sys.argv[4])), line(float(sys.argv[5]))
mm = float(sys.argv[6]) / (r[0] - f[0])
print(f"front axle {f[0]:.1f} px, rear axle {r[0]:.1f} px -> {mm:.4f} mm per pixel (line strength {f[1]:.2f} {r[1]:.2f})")
for t in sys.argv[7].split(","):
    n, a, b, s = t.split(":"); a, b = line(float(a)), line(float(b)); got = (b[0] - a[0]) * mm
    print(f"{n:18s} measured {got:7.0f}  sheet {float(s):6.0f}  {got - float(s):+5.0f} mm  {100 * (got / float(s) - 1):+.2f} %   ({a[0]:.0f}, {b[0]:.0f}; strength {a[1]:.2f} {b[1]:.2f})")
