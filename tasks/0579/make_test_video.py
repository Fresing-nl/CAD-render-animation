"""Task 0579: an invented machine-control screen as a test video (Fresing-made, no real product).

Draws a made-up HMI – two round gauges, a trend line, four buttons, a status bar – frame by frame with Pillow and
encodes it with ffmpeg (H.264, yuv420p). Every frame carries its number twice: as large text and as a 12-bit code
strip of black / white blocks along the bottom edge, so a render of the screen can be read back to the video frame it
shows (`read_code`).

    ~/venv/bin/python tasks/0579/make_test_video.py <out dir> [--fps 25] [--seconds 12] [--size 1280x720] [--name hmi]

Writes <name>_<w>p<fps>.mp4 and, with --frames, the PNG sequence too.
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys

import numpy as np

try:  # Pillow draws the video; read_code needs only NumPy (Blender's own Python has no Pillow)
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = ImageDraw = ImageFont = None

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_M = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BITS = 12

BG = (18, 24, 32)
PANEL = (30, 40, 52)
LINE = (70, 90, 110)
TXT = (210, 225, 235)
GREEN = (60, 200, 120)
AMBER = (240, 170, 40)
BLUE = (70, 150, 240)
RED = (220, 70, 60)


def code_box(w, h):
    """The code strip: BITS blocks along the bottom edge, each (x0, y0, x1, y1) in pixels."""
    bw = w // (BITS + 4)
    y0 = h - max(8, h // 30)
    return [((i + 2) * bw, y0, (i + 3) * bw - 2, h - 2) for i in range(BITS)]


def read_code(rgb: np.ndarray) -> int:
    """The frame number read from a picture of the whole screen (H x W x 3, 0..1 or 0..255, top row first)."""
    h, w = rgb.shape[:2]
    a = rgb.astype(float)
    if a.max() > 1.5:
        a = a / 255.0
    n = 0
    for i, (x0, y0, x1, y1) in enumerate(code_box(w, h)):
        v = a[y0 + 1:y1 - 1, x0 + 1:x1 - 1].mean()
        n |= (1 << i) if v > 0.5 else 0
    return n


def gauge(d, cx, cy, r, value, label, unit, colour, f_big, f_small):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=LINE, width=max(2, r // 30))
    a0, a1 = 135, 405
    d.arc([cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8], a0, a1, fill=(50, 62, 76), width=max(4, r // 9))
    d.arc([cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8], a0, a0 + (a1 - a0) * value, fill=colour,
          width=max(4, r // 9))
    for k in range(11):
        t = math.radians(a0 + (a1 - a0) * k / 10)
        p0 = (cx + (r - r * 0.32) * math.cos(t), cy + (r - r * 0.32) * math.sin(t))
        p1 = (cx + (r - r * 0.22) * math.cos(t), cy + (r - r * 0.22) * math.sin(t))
        d.line([p0, p1], fill=TXT, width=2)
    t = math.radians(a0 + (a1 - a0) * value)
    d.line([(cx, cy), (cx + r * 0.62 * math.cos(t), cy + r * 0.62 * math.sin(t))], fill=TXT, width=max(3, r // 25))
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=TXT)
    d.text((cx, cy + r * 0.38), f"{value * 100:4.1f} {unit}", font=f_big, fill=TXT, anchor="mm")
    d.text((cx, cy - r - 4), label, font=f_small, fill=TXT, anchor="md")


def frame(i, fps, w, h, seconds):
    s = h / 720.0
    f_big = ImageFont.truetype(FONT_B, int(34 * s))
    f_mid = ImageFont.truetype(FONT, int(24 * s))
    f_small = ImageFont.truetype(FONT, int(20 * s))
    f_mono = ImageFont.truetype(FONT_M, int(26 * s))
    t = i / fps
    im = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(im)
    # top bar
    d.rectangle([0, 0, w, int(56 * s)], fill=PANEL)
    d.text((int(20 * s), int(28 * s)), "LINE 2 · MILL CELL", font=f_mid, fill=TXT, anchor="lm")
    mm, ss = divmod(t, 60)
    d.text((w - int(20 * s), int(28 * s)), f"t {int(mm)}:{ss:05.2f}   frame {i:4d}", font=f_mono, fill=TXT,
           anchor="rm")
    # gauges
    spin = 0.5 + 0.4 * math.sin(t * 0.9)
    feed = 0.35 + 0.3 * (1 - math.cos(t * 0.55)) / 2 + 0.05 * math.sin(t * 3.1)
    r = int(120 * s)
    gauge(d, int(180 * s), int(250 * s), r, spin, "SPINDLE", "%", GREEN, f_big, f_small)
    gauge(d, int(470 * s), int(250 * s), r, feed, "FEED", "%", BLUE, f_big, f_small)
    # trend
    x0, y0, x1, y1 = int(640 * s), int(100 * s), w - int(30 * s), int(400 * s)
    d.rectangle([x0, y0, x1, y1], fill=PANEL, outline=LINE)
    for k in range(1, 5):
        yy = y0 + (y1 - y0) * k / 5
        d.line([(x0, yy), (x1, yy)], fill=(44, 56, 70))
    pts = []
    n = 160
    for k in range(n):
        tt = t - (n - 1 - k) * 0.05
        v = 0.5 + 0.25 * math.sin(tt * 1.3) + 0.1 * math.sin(tt * 4.7)
        pts.append((x0 + (x1 - x0) * k / (n - 1), y1 - (y1 - y0) * v))
    d.line(pts, fill=AMBER, width=max(2, int(3 * s)))
    d.text((x0 + 10, y0 + 8), "LOAD TREND", font=f_small, fill=TXT)
    # buttons
    names = [("START", GREEN), ("HOLD", AMBER), ("STOP", RED), ("HOME", BLUE)]
    active = int(t // 3) % 4
    bw = (w - int(60 * s)) // 4
    for k, (nm, c) in enumerate(names):
        bx = int(30 * s) + k * bw
        by0, by1 = int(440 * s), int(540 * s)
        fill = c if k == active else PANEL
        d.rounded_rectangle([bx + 6, by0, bx + bw - 6, by1], radius=int(14 * s), fill=fill, outline=c, width=3)
        d.text((bx + bw / 2, (by0 + by1) / 2), nm, font=f_big, fill=(15, 20, 26) if k == active else TXT,
               anchor="mm")
    # big counter
    d.text((int(30 * s), int(600 * s)), f"{t:05.2f} s", font=f_big, fill=TXT, anchor="lm")
    prog = (t % seconds) / seconds
    d.rectangle([int(220 * s), int(590 * s), w - int(30 * s), int(612 * s)], outline=LINE)
    d.rectangle([int(220 * s), int(590 * s), int(220 * s) + (w - int(250 * s)) * prog, int(612 * s)], fill=GREEN)
    # code strip
    d.rectangle([0, code_box(w, h)[0][1] - 3, w, h], fill=(0, 0, 0))
    for b, box in enumerate(code_box(w, h)):
        d.rectangle(box, fill=(255, 255, 255) if (i >> b) & 1 else (0, 0, 0))
    return im


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--fps", type=float, default=25)
    ap.add_argument("--seconds", type=float, default=12)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--name", default="hmi")
    ap.add_argument("--frames", action="store_true", help="keep the PNG sequence")
    ap.add_argument("--crf", type=int, default=23)
    a = ap.parse_args(argv)
    w, h = (int(v) for v in a.size.split("x"))
    n = int(round(a.fps * a.seconds))
    os.makedirs(a.out, exist_ok=True)
    tag = f"{a.name}_{h}p{a.fps:g}"
    seq = os.path.join(a.out, tag + "_frames")
    os.makedirs(seq, exist_ok=True)
    for i in range(n):
        frame(i, a.fps, w, h, a.seconds).save(os.path.join(seq, f"{i:04d}.png"))
    mp4 = os.path.join(a.out, tag + ".mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", f"{a.fps:g}", "-i",
                    os.path.join(seq, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(a.crf),
                    "-g", str(int(a.fps * 2)), "-movflags", "+faststart", mp4], check=True)
    if not a.frames:
        for f in os.listdir(seq):
            os.remove(os.path.join(seq, f))
        os.rmdir(seq)
    print(mp4, os.path.getsize(mp4), "bytes", n, "frames")
    return 0


if __name__ == "__main__":
    sys.exit(main())
