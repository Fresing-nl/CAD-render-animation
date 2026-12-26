"""Task 0404 step 1: bake size and time of the finer sea per level and codec (bpy module, one core, web machine).

    ~/venv/bin/python tasks/0404/measure_bake.py [frames]      # -> tasks/0404/results/bake.json

Bakes ``frames`` frames (default 72 = 3 s) of North Sea and Severe North Sea storm at Medium (ZIP, DWAA) and High
(DWAA, ZIP) with the app's own writer, extrapolates to the 30 s loop, and reads frame 1 back to check the values.
"""
import json
import os
import platform
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from fresing_render.core import sea_detail as D, sea_types as T  # noqa: E402
from fresing_render.blender import sea_detail as B  # noqa: E402
from dataclasses import replace  # noqa: E402


def one(tid, level, codec, frames):
    spec = T.type_spec(tid)
    p = D.plan(spec, level, 24.0, 4.0)
    p = replace(p, level=replace(p.level, codec=codec))
    tmp = tempfile.mkdtemp(prefix="sea0404_")
    t0 = time.perf_counter()
    tiles = D.Tiles(p)
    t_init = time.perf_counter() - t0
    sc = B._writer_scene(codec)
    imgs = [bpy.data.images.new(f"m{i}", p.n, p.n, alpha=True, float_buffer=True) for i in range(2)]
    for im in imgs:
        im.colorspace_settings.is_data = True
    t_fft = t_write = 0.0
    gen = tiles.frames()
    first = None
    t_warm0 = time.perf_counter()
    for k, rgba in gen:            # (the warm-up loop runs inside the first next())
        if first is None:
            t_warm = time.perf_counter() - t_warm0
            first = rgba
            ta = time.perf_counter()
        tb = time.perf_counter()
        B.write_frame(sc, imgs, tmp, k, rgba)
        t_write += time.perf_counter() - tb
        if k >= frames:
            break
    t_loop = time.perf_counter() - ta
    t_fft = t_loop - t_write
    size = sum(os.path.getsize(os.path.join(tmp, f)) for f in os.listdir(tmp))
    # read frame 1 back
    errs = []
    for i in range(2):
        im = bpy.data.images.load(os.path.join(tmp, D.FILE.format(tile=i, frame=1)))
        im.colorspace_settings.is_data = True
        px = np.empty(p.n * p.n * 4, np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(p.n, p.n, 4)
        ref = first[i]
        scale = np.abs(ref).max(axis=(0, 1)) + 1e-9
        errs.append([round(float(v), 4) for v in (np.abs(px - ref).max(axis=(0, 1)) / scale)])
        bpy.data.images.remove(im)
    B._clean(sc, imgs)
    shutil.rmtree(tmp, ignore_errors=True)
    N = p.frames
    per = (t_fft + t_write) / frames
    return dict(type=tid, level=level, codec=codec, n=p.n, tiles_m=list(p.sizes), loop_s=p.loop, frames_in_loop=N,
                fft_ms=round(t_fft / frames * 1000, 1), write_ms=round(t_write / frames * 1000, 1),
                warmup_s=round(t_warm, 1), init_s=round(t_init, 2), mb_frame=round(size / frames / 1e6, 3),
                loop_mb=round(size / frames * N / 1e6), loop_s_one_core=round(per * N + t_warm + t_init),
                readback_rel_err_rgba=errs, tiles_hs=round(tiles.hs(), 4))


def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 72
    rows = []
    for tid in ("NORTH_SEA", "SEVERE_STORM"):
        for level, codec in (("MEDIUM", "ZIP"), ("MEDIUM", "DWAA"), ("HIGH", "DWAA"), ("HIGH", "ZIP")):
            r = one(tid, level, codec, frames)
            print(r, flush=True)
            rows.append(r)
    out = dict(rows=rows, frames_baked=frames, machine=f"web machine, {os.cpu_count()} cores, {platform.processor() or platform.machine()}",
               note="one core; NumPy FFT + Blender's EXR writer (half float RGBA); the loop extrapolated from the frames baked; "
                    "warm-up = the foam's first loop (FFT only)")
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "bake.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
