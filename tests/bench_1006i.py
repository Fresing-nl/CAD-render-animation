"""Reproduce the 0997f yard comparison with the same Python environment, in two fresh processes per size.

    python tests/bench_1006i.py /path/to/old/checkout 25000 /path/to/results reference
    python tests/bench_1006i.py . 25000 /path/to/results check

The check compares every decoded picture against the old checkout and the original terrain.
Timings and memory are observations. The automated test counts work and data instead.
"""

from __future__ import annotations

import gc
import math
import statistics
import sys
import time
from pathlib import Path

import bpy
from PIL import Image


def main(checkout, count, folder, mode):
    sys.path.insert(0, str(Path(checkout).resolve()))
    import fresing_render
    from fresing_render.blender import build, maker_site, maker_terrain, queue, workspaces, world

    assert mode in ("reference", "check")
    out = Path(folder).resolve() / str(count)
    out.mkdir(parents=True, exist_ok=True)
    fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    sc.fresing.background = "SKY"
    world.apply(sc, sc.fresing)
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.use_denoising = False
    r.threads_mode, r.threads = "FIXED", 4
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 96, 54, 100
    r.image_settings.file_format = "PNG"

    def add(name, data=None, parent=None):
        ob = bpy.data.objects.new(name, data)
        if parent:
            ob.parent = parent
        sc.collection.objects.link(ob)
        return ob

    cam = sc.camera = add("Wide", bpy.data.cameras.new("Wide"))
    cam.data.lens, cam.data.clip_end = 25, 1000
    cam.location = (24, -67, 52)
    cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
    root = add("Machine")
    root[build.PROP_ROOT] = True
    mesh = bpy.data.meshes.new("Cube")
    h = .035
    mesh.from_pydata([(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)], [],
                     [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    width = math.ceil(math.sqrt(count))
    for i in range(count):
        if i % 100 == 0:
            group = add("Group", parent=root)
            group[build.PROP_KIND] = "assembly"
        part = add(f"Part {i}", mesh, group)
        part[build.PROP_KIND] = "part"
        part.location = ((i % width - width / 2) * .1, (i // width - width / 2) * .1, (i % 3) * .1 + h)
    bpy.context.view_layer.update()
    maker_terrain.set_up_test(sc)

    def series(label):
        times = []
        pictures = []
        for f in range(14, 20):
            path = out / "current.png"
            start = time.perf_counter()
            queue._render_frame(sc, {"composite": False}, f, str(path))
            times.append(time.perf_counter() - start)
            with Image.open(path) as im:
                pictures.append(im.convert("RGB").tobytes())
        target = out / (label + ".rgb")
        if mode == "reference":
            target.write_bytes(b"".join(pictures))
        else:
            assert b"".join(pictures) == target.read_bytes(), label
        gc.collect()
        if Path("/proc/self/status").is_file():
            print(next(line for line in Path("/proc/self/status").read_text().splitlines() if line.startswith("VmRSS:")))
        print("MEASURE", count, label, round(statistics.median(times[1:]), 4), len(bpy.data.all_ids),
              len(sc.fresing.tree), sc.statistics(bpy.context.view_layer), flush=True)
        return pictures

    before = series("before")
    ids = {x.session_uid for x in bpy.data.all_ids}
    for i in range(1, 21 if mode == "check" else 2):
        y = maker_site.draw_yard(sc, [(-17, -31), (21, -31), (21, -20), (-17, -20)])
        if i == 1:
            assert series("with") != before
        maker_site.remove_yard(sc, y)
        if mode == "check":
            assert {x.session_uid for x in bpy.data.all_ids} == ids
        if i in (1, 20):
            assert series("after") == before
    print("PASS", mode, count, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4])
