"""Task 0402: the 11 ocean types on the demo vessel, the same camera, for the owner's check (tasks/img/0402-*.png).

    ~/venv/bin/python tools/sea_types_pictures.py <made demo folder> <out folder> [--width 2560] [--only NORTH_SEA,…]
        [--limit <seconds per picture>]

Opens the made demo project ("Vessel in a wind park", tests/demo_made.py), shows its sea scene from one camera at
frame 1 with Detailed surroundings and no cut-away, picks each ocean type as the panel does and renders it at Final quality (Cycles, 2560 px wide); then a
contact sheet of all of them with their names. Nothing of the private cable-lay equipment is in the public demo.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("made")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=2560)
    ap.add_argument("--only", default="")
    ap.add_argument("--limit", type=float, default=0.0)
    ap.add_argument("--camera", default="")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    info = json.load(open(os.path.join(a.made, "made.json"), encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=info["out"]["path"])
    from fresing_render.blender import render, sea_settings, world
    from fresing_render.core import sea_types as T
    sc = bpy.context.scene
    s = sc.fresing
    if a.list:
        for c in sc.objects:
            if c.type == "CAMERA":
                print("CAMERA", c.name, tuple(round(v, 1) for v in c.matrix_world.translation))
        print("background", s.background, "state", s.sea_state, "frame", sc.frame_current)
        return
    cam = sc.objects.get(a.camera) if a.camera else sc.camera
    sc.camera = cam
    sc.frame_set(sc.frame_start)
    s.background = "SEA"
    s.env_detail = "DETAILED"          # the waves' height drawn (Simple draws a flat sea with moving shading)
    s.sea_cutaway = False
    render.apply_quality(sc, "final", use_gpu=False)
    if a.limit:
        sc.cycles.time_limit = a.limit
    sc.render.resolution_x, sc.render.resolution_y = a.width, a.width * 9 // 16
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    os.makedirs(a.out, exist_ok=True)
    ids = a.only.split(",") if a.only else list(T.ORDER)
    done = []
    for tid in ids:
        t0 = time.perf_counter()
        sea_settings.apply_type(sc, tid)
        world.apply(sc, s)
        bpy.context.view_layer.update()
        built = time.perf_counter() - t0
        path = name(a.out, tid)
        sc.render.filepath = path
        t1 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f"PICTURE {tid} {sea_settings.title(sc)} | {T.words(sea_settings.values(sc))} | built {built:.1f} s, "
              f"render {time.perf_counter() - t1:.0f} s -> {path}", flush=True)
        done.append((path, T.TYPES[tid].title, T.words(sea_settings.values(sc))))
    every = [(name(a.out, t), T.TYPES[t].title, T.words(T.type_values(t))) for t in T.ORDER]
    if all(os.path.exists(p) for p, _, _ in every):     # --only re-renders a few: the sheet still shows all
        sheet(every, os.path.join(a.out, "0402-00-contact-sheet.png"))


def name(out, tid) -> str:
    from fresing_render.core import sea_types as T
    return os.path.join(out, f"0402-{T.ORDER.index(tid) + 1:02d}-{tid.lower().replace('_', '-')}.png")


def sheet(done, path) -> None:
    """Three across, each picture 840 px wide with its name and numbers under it (ImageMagick)."""
    tiles = []
    for p, title, words in done:
        tile = p[:-4] + "_tile.png"
        subprocess.run(["convert", p, "-resize", "840x", "-gravity", "south", "-background", "#202020",
                        "-splice", "0x58", "-fill", "white", "-font", "DejaVu-Sans", "-pointsize", "24",
                        "-annotate", "+0+28", title, "-fill", "#bbbbbb", "-pointsize", "17", "-annotate", "+0+6",
                        words, tile], check=True)
        tiles.append(tile)
    subprocess.run(["montage", *tiles, "-tile", "3x", "-geometry", "+6+6", "-background", "#101010", path],
                   check=True)
    for t in tiles:
        os.remove(t)


if __name__ == "__main__":
    main()
