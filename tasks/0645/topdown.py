"""Task 0645: the photo's ground seen from straight above (what "Stand on its ground" lays on the floor), with a 1 m
grid – to read a known distance (a parking bay, a paving stone) and so find "Photo taken at":
every distance on the projected ground scales with the height, so  h_true = h_used × (true distance / measured).

    python3 tasks/0645/topdown.py <equirect.jpg> <out.png> [--h 1.7] [--r 10] [--px 1000]
"""
import argparse
import math

import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--h", type=float, default=1.7)
    ap.add_argument("--r", type=float, default=10.0)
    ap.add_argument("--px", type=int, default=1000)
    a = ap.parse_args()
    eq = np.asarray(Image.open(a.src).convert("RGB"))
    H, W = eq.shape[:2]
    n = a.px
    xs = (np.arange(n) + 0.5) / n * 2 * a.r - a.r
    X, Y = np.meshgrid(xs, -xs)
    rho = np.hypot(X, Y)
    lon = np.arctan2(Y, -X)                      # Blender's equirect: u = atan2(y, -x) / 2pi + 0.5
    lat = np.arctan2(-a.h, rho)
    u = (lon / (2 * math.pi) + 0.5) * W
    v = (0.5 - lat / math.pi) * H
    img = eq[np.clip(v.astype(int), 0, H - 1), np.clip(u.astype(int), 0, W - 1)]
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for m in range(-int(a.r), int(a.r) + 1):
        p = (m + a.r) / (2 * a.r) * n
        c = (255, 255, 0) if m % 5 == 0 else (255, 255, 255)
        d.line([(p, 0), (p, n)], fill=c, width=1)
        d.line([(0, p), (n, p)], fill=c, width=1)
    d.text((6, 6), f"from above, photo taken at {a.h} m; grid 1 m", fill=(255, 255, 0))
    im.save(a.out)


if __name__ == "__main__":
    main()
