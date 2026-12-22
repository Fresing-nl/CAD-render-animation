"""The owner's sand test (task 0795): how fast does real sand run on this PC's graphics card, and how does it look?

Started by "Run sand test.bat" with Blender's own Python. Writes results.txt, a clip per size and Sand results.zip into
the results folder. ``--cpu --sizes 8000,20000 --frames 6`` = the same on a PC without a card (our own check)."""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
import traceback
import zipfile

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--cpu", action="store_true")
ap.add_argument("--sizes", default="100000,300000,1000000,2000000")
ap.add_argument("--box", default="300000,600000", help="sizes of the small box that travels with the tool")
ap.add_argument("--frames", type=int, default=125, help="pictures in a clip (25 = one second)")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
T_START = time.time()

LINES = []


def say(text=""):
    print(text, flush=True)
    LINES.append(text)
    with open(os.path.join(args.out, "results.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES) + "\n")


def card():
    try:
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        return subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.used",
                               "--format=csv,noheader"], capture_output=True, text=True, timeout=20, **kw).stdout.strip()
    except Exception:
        return "no NVIDIA card found"


import warp as wp                          # noqa: E402

wp.config.quiet = True
wp.init()
dev = "cpu" if args.cpu else "cuda:0"
if not args.cpu and not wp.is_cuda_available():
    say("This PC has no NVIDIA card that the test can use (or its driver is older than what is needed).")
    say("Card: " + card())
    sys.exit(2)
wp.set_device(dev)

import newton                              # noqa: E402
import numpy as np                         # noqa: E402

import picture                             # noqa: E402
import soilbox                             # noqa: E402

FPS = 25
RESULT = {"card": card(), "newton": newton.__version__, "warp": wp.config.version, "python": platform.python_version(),
          "rows": []}


def used_mb():
    d = wp.get_device(dev)
    return (d.total_memory - d.free_memory) / 1e6 if d.is_cuda else 0.0


def writer(path, w, h):
    import imageio_ffmpeg
    g = imageio_ffmpeg.write_frames(path, (w, h), fps=FPS, codec="libx264", quality=None, macro_block_size=8,
                                    output_params=["-crf", "20", "-preset", "veryfast"])
    g.send(None)
    return g


def one(name, count, size, start, speed, depth_tool, eye, at, clip=None, follow=False):
    """Time the sand alone (one step per picture, 25 a second), then the clip."""
    before = used_mb()
    t0 = time.time()
    tool = soilbox.plough_mesh(depth=depth_tool)
    b = soilbox.SoilBox(count, size=size, tool=tool, tool_at=(start, size[1] / 2, size[2]))
    b.step(b.at, 1 / FPS)                                  # the first step also prepares the programs for the card
    wp.synchronize()
    made = time.time() - t0
    x = start
    ms = []
    for i in range(min(12, args.frames)):
        x += speed / FPS
        t = time.perf_counter()
        b.step((x, size[1] / 2, size[2], 0, 0, 0, 1), 1 / FPS)
        wp.synchronize()
        ms.append((time.perf_counter() - t) * 1000)
    step = float(np.median(ms[2:])) if len(ms) > 4 else float(np.median(ms))
    t = time.perf_counter()
    q = b.points.numpy()
    read = (time.perf_counter() - t) * 1000
    row = {"name": name, "lumps": b.count, "lump_cm": round(b.lump * 100, 1), "box": list(size), "made_s": round(made, 1),
           "sand_ms": round(step, 1), "read_ms": round(read, 1), "bad": int((~np.isfinite(q)).sum())}
    if clip:
        b.add_grains(8 if b.count <= 1_000_000 else 4)
        pic = picture.Picture(1280, 720, tool, base=(0.62, 0.49, 0.32))
        r = b.lump * (0.28 if b.count <= 1_000_000 else 0.36)
        row["memory_mb"] = round(used_mb() - before)
        n = args.frames
        v = max(speed, 0.0)
        g = writer(os.path.join(args.out, clip), 1280, 720)
        draw = []
        # back to the start: a fresh box would cost the making time again; the clip goes on from here
        room = size[0] - 0.7 - x
        v = min(v, room / (n / FPS))
        t_clip = time.time()
        for i in range(n):
            x += v / FPS
            b.step((x, size[1] / 2, size[2], 0, 0, 0, 1), 1 / FPS)
            wp.synchronize()
            t = time.perf_counter()
            dx = (x - start) if follow else 0.0
            pic.draw(b.grains.flatten(), r, b.at, (eye[0] + dx, eye[1], eye[2]), (at[0] + dx, at[1], at[2]),
                     centre=(size[0] / 2, size[1] / 2, size[2] / 2), span=1.45 * max(size[0], size[1]) + 1.0)
            wp.synchronize()
            draw.append((time.perf_counter() - t) * 1000)
            a = pic.bytes()
            g.send(a.tobytes())
            if i == n - 1:
                picture.save_png(os.path.join(args.out, clip.replace(".mp4", ".png")), a)
        g.close()
        row["clip_s"] = round(time.time() - t_clip, 1)
        row["draw_ms"] = round(float(np.median(draw)), 1)
    else:
        row["memory_mb"] = round(used_mb() - before)
    RESULT["rows"].append(row)
    say(f"{name:<22}{b.count:>10,}  {row['lump_cm']:>6.1f} cm  {1000 / step:>8.1f}  {step:>9.1f}  {row['memory_mb']:>8,}"
        f"  {row.get('draw_ms', 0):>8.1f}{'   BROKEN NUMBERS' if row['bad'] else ''}")
    del b
    import gc
    gc.collect()


say("Fresing sand test (task 0795)")
say("Card: " + RESULT["card"])
say(f"Newton {newton.__version__}, Warp {wp.config.version}, Python {platform.python_version()}, {platform.platform()}")
say("Aim: 25 pictures a second (15 with grains). \"sand ms\" is the sand alone, one step per picture.")
say("")
say(f"{'':<22}{'lumps':>10}  {'size':>9}  {'pict./s':>8}  {'sand ms':>9}  {'mem. MB':>8}  {'draw ms':>8}")

sizes = [int(s) for s in args.sizes.split(",") if s]
for n in sizes:
    label = f"{n / 1e6:g}M".replace("0.", "0.")
    try:
        one(f"Big box {label}", n, (6.0, 3.0, 0.9), 0.75, 0.75, 0.55, (0.9, -2.3, 3.3), (3.0, 1.55, 0.7),
            clip=f"sand_{label}.mp4")
    except Exception as e:
        say(f"Big box {label}: did not work – {type(e).__name__}: {str(e)[:200]}")
        with open(os.path.join(args.out, "errors.txt"), "a", encoding="utf-8") as fh:
            traceback.print_exc(file=fh)
for n in [int(s) for s in args.box.split(",") if s]:
    label = f"{n / 1e6:g}M"
    try:
        one(f"Small box {label}", n, (2.6, 1.8, 0.8), 0.7, 0.5, 0.45, (0, 0, 0), (0, 0, 0))
    except Exception as e:
        say(f"Small box {label}: did not work – {type(e).__name__}: {str(e)[:200]}")

try:                                       # Newton's own example "MPM Granular", as its makers ship it
    import newton.examples
    from newton.examples.mpm import example_mpm_granular as ex
    p = ex.Example.create_parser().parse_args([])
    e = ex.Example(newton.viewer.ViewerNull(), p)
    for _ in range(3):
        e.step()
    wp.synchronize()
    t = time.perf_counter()
    k = min(60, args.frames)
    for _ in range(k):
        e.step()
    wp.synchronize()
    ms = (time.perf_counter() - t) * 1000 / k
    RESULT["newton_example"] = {"lumps": e.model.particle_count, "ms": round(ms, 1)}
    say(f"{'Newton own example':<22}{e.model.particle_count:>10,}  {'':>9}  {1000 / ms:>8.1f}  {ms:>9.1f}")
except Exception as e:
    say(f"Newton's own example: did not work – {type(e).__name__}: {str(e)[:200]}")

say("")
say(f"Whole test: {(time.time() - T_START) / 60:.1f} minutes. Memory afterwards: {card()}")
with open(os.path.join(args.out, "results.json"), "w", encoding="utf-8") as fh:
    json.dump(RESULT, fh, indent=1)
with zipfile.ZipFile(os.path.join(args.out, "Sand results.zip"), "w", zipfile.ZIP_STORED) as z:
    for f in sorted(os.listdir(args.out)):
        if f.endswith((".txt", ".json", ".mp4", ".png")):
            z.write(os.path.join(args.out, f), f)
