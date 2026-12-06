"""Task 0544: the gear pictures in the real app (Blender 5.2.3 with a window, under xvfb) – times and contact sheets.

    xvfb-run -a -s "-screen 0 1920x1200x24" blender --factory-startup --python tasks/0544/contact_sheet.py -- <out dir> \
        [<own item .json>] [<python with OpenCascade for the reader>]

Times: every built-in picture from an empty cache (graphics card), the same again from the PNG cache (a new session),
one own item (its model read by the app's reader in its own process, then drawn). Sheets: every picture at 100 % (the
128 px picture at 34 px – a node –, the 256 px picture at 96 px – the gear strip) and at 200 % (68 / 192 px), on Blender's
dark and light theme colours.
"""
import json
import os
import sys
import tempfile
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else tempfile.mkdtemp()
OWN = argv[1] if len(argv) > 1 else None
PY = argv[2] if len(argv) > 2 else None

from fresing_render.core import lifting_pictures as LP  # noqa: E402
from fresing_render.blender import gear_pictures as GP  # noqa: E402
from fresing_render.importer import runner  # noqa: E402

if PY:
    runner.python_executable = lambda: PY
CACHE = tempfile.mkdtemp(prefix="gear_cache_")
GP.FOLDER_OVERRIDE[:] = [CACHE]
DARK, LIGHT = (0.188, 0.188, 0.188), (0.85, 0.85, 0.85)      # Blender's node editor dark / light theme backs


def resize(img, n):
    """Area-average resize (premultiplied) of a square RGBA picture to n x n."""
    m = img.shape[0]
    from math import gcd
    up = n // gcd(m, n)
    big = np.repeat(np.repeat(img, up, 0), up, 1)
    f = big.shape[0] // n
    a = big[..., 3:4]
    pre = (big[..., :3] * a).reshape(n, f, n, f, 3).mean(axis=(1, 3))
    a = a.reshape(n, f, n, f, 1).mean(axis=(1, 3))
    return np.concatenate([np.where(a > 1e-6, pre / np.maximum(a, 1e-6), 0), a], axis=2)


def sheet(pics, shows, name):
    cols = 8
    cell = sum(shows) + 12 * len(shows) + 12
    rows = (len(pics) + cols - 1) // cols
    W, H = cols * cell, rows * (max(shows) + 16) * 2
    img = np.ones((H, W, 3), np.float32)
    for half, bg in enumerate((DARK, LIGHT)):
        y0 = half * H // 2
        img[y0:y0 + H // 2] = bg
        for i, p in enumerate(pics):
            r, c = divmod(i, cols)
            x = c * cell + 12
            for (src, n) in zip(p, shows):
                s = resize(src, n)[::-1]                      # rows top to bottom
                y = y0 + r * (max(shows) + 16) + 8 + (max(shows) - n) // 2
                a = s[..., 3:4]
                img[y:y + n, x:x + n] = s[..., :3] * a + img[y:y + n, x:x + n] * (1 - a)
                x += n + 12
    rgba = np.concatenate([img, np.ones(img.shape[:2] + (1,), np.float32)], axis=2)[::-1]
    with open(os.path.join(OUT, name), "wb") as fh:
        fh.write(LP.png_bytes(rgba))


def run():
    try:
        nodes = LP.all_nodes()
        out = {"gpu": None}
        t0 = time.perf_counter()
        for kind, node in nodes:
            GP.make_now(kind, node)
        out["first_open_s"] = round(time.perf_counter() - t0, 3)
        out["gpu"] = GP._S["gpu"]
        out["per_picture_ms"] = {k: round(v * 1000, 1) for k, v in GP.times().items()}
        GP.forget(memory_only=True)
        t0 = time.perf_counter()
        for kind, node in nodes:
            assert GP.ready(kind, node)
        out["cache_hit_s"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        ids = [GP.icon_id(k, n, 128) for k, n in nodes] + [GP.icon_id(k, n, 256) for k, n in nodes]
        texs = [GP.texture(k, n, 128) for k, n in nodes] + [GP.texture(k, n, 256) for k, n in nodes]
        out["icons_textures_s"] = round(time.perf_counter() - t0, 3)
        out["icons_nonzero"] = sum(1 for i in ids if i)
        out["textures"] = sum(1 for t in texs if t is not None)
        out["files"] = len(os.listdir(os.path.join(CACHE, f"v{LP.SHAPES_VERSION}")))
        out["kb_per_picture"] = round(sum(os.path.getsize(os.path.join(CACHE, f"v{LP.SHAPES_VERSION}", f))
                                          for f in os.listdir(os.path.join(CACHE, f"v{LP.SHAPES_VERSION}")))
                                      / out["files"] / 1024, 1)
        pics = [(GP.image(k, n, 128), GP.image(k, n, 256)) for k, n in nodes]
        if OWN:
            from fresing_render.core import lifting_library as LL
            item = LL.read_item(OWN)
            node = {"kind": "spreader", "ref": OWN}
            t0 = time.perf_counter()
            GP.icon_id("spreader", node)                      # queued: the reader starts
            GP.work_all(timeout=120)
            out["own_item_s"] = round(time.perf_counter() - t0, 3)
            out["own_key"] = GP.key("spreader", node)
            out["own_ready"] = GP.ready("spreader", node)
            out["own_parts"] = {k: round(v, 3) for k, v in GP.times().items() if k.startswith(("read", "own"))}
            out["own_triangles"] = int(GP._S["own_mesh"][LP.own_hash(item.model)].triangles)
            pics.append((GP.image("spreader", node, 128), GP.image("spreader", node, 256)))
            GP.forget(memory_only=True)
            t0 = time.perf_counter()
            out["own_cache_hit"] = GP.ready("spreader", node)
            out["own_cache_hit_s"] = round(time.perf_counter() - t0, 4)
        out["keys"] = [LP.key_of(k, n) for k, n in nodes] + (["own item"] if OWN else [])
        sheet([(a, b) for a, b in pics], (34, 96), "0544_pictures_100.png")
        sheet([(a, b) for a, b in pics], (68, 192), "0544_pictures_200.png")
        sheet([(b,) for a, b in pics], (256,), "0544_pictures_256_full.png")
        with open(os.path.join(OUT, "0544_times.json"), "w") as fh:
            json.dump(out, fh, indent=1)
        print("RESULT", json.dumps({k: v for k, v in out.items() if k not in ("per_picture_ms", "keys")}))
    except Exception:
        import traceback
        traceback.print_exc()
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(run, first_interval=1.0)
