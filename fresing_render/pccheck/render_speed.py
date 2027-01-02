"""1054f – time Cycles on public scenes. Only for a throwaway PC-check project."""
from __future__ import annotations


class Picture:
    """Intervals between Blender's own callbacks. Never store the status text (it can name a part)."""

    def __init__(self):
        self.times = dict.fromkeys(("prepare", "update", "scene", "sample", "denoise", "write", "finish"), 0.0)
        self.stage = "prepare"
        self.synced = self.copies = 0

    def mark(self, stage):
        from time import perf_counter
        now = perf_counter()
        self.times[self.stage] += now - self.last
        self.last = now
        self.stage = stage

    def frame(self, *_):
        if self.stage != "finish":
            self.mark("update")

    def ready(self, *_):
        if self.stage != "finish":
            self.mark("scene")

    def finish(self, *_):
        self.mark("finish")

    def stats(self, line, *_):
        if not isinstance(line, str):
            return
        if "| Synchronizing object |" in line:
            self.synced += 1
        elif "| Copying Mesh to device" in line:
            self.copies += 1
        elif "Sample " in line and self.stage == "scene":
            self.mark("sample")
        elif line.endswith("| Denoising"):
            self.mark("denoise")
        elif line.endswith(("| Finished", "| Reading full buffer from disk", "| Finishing")):
            self.mark("write")

    def __enter__(self):
        from time import perf_counter
        from bpy.app import handlers as h
        self.hooks = [(h.frame_change_pre, self.frame), (h.render_pre, self.frame),
                      (h.frame_change_post, self.ready), (h.render_stats, self.stats),
                      (h.render_post, self.finish)]
        for lst, fn in self.hooks:
            lst.append(fn)
        self.last = perf_counter()
        return self

    def __exit__(self, *_):
        self.mark("finish")
        for lst, fn in self.hooks:
            lst.remove(fn)


def measure(scene, folder, count=10, *, gpu=True, width=960, samples=8, denoise=True, still=True, step=0.1):
    """Fixed workload, only on the check's own scene. No time limits or changes to quality presets."""
    import os
    from . import runner
    from ..blender import close_up, queue, render, round_edges

    s, r = scene.fresing, scene.render
    s.use_gpu = gpu
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 3840, 2160
    s.out_file_type = "PNG"
    s.out_folder = folder
    os.makedirs(folder, exist_ok=True)
    still_file = os.path.join(folder, "still.png")
    rows = []
    try:
        with Picture() as first:
            _, _, device = render.prepare_still(scene, s, "final")
            if gpu and not device.startswith("GPU"):
                raise RuntimeError("The speed test needs Cycles on the graphics card")
            scene.cycles.samples = samples
            scene.cycles.use_denoising = denoise
            if still:
                r.filepath = still_file + ".tmp.png"
                render.write_frame(scene)
                render.finish_still(scene, s, r.filepath, still_file)
        if still:
            rows.append(first)
        close_up.drop()
        if not count:
            return rows
        render.apply_motion_settings(scene)
        r.resolution_x, r.resolution_y = width, round(width * 9 / 16)
        r.image_settings.color_depth = "8"
        r.use_persistent_data = True
        r.film_transparent = s.background in ("COLOR", "TRANSPARENT")
        setup = dict(composite=s.background == "COLOR",
                     color=tuple(render.linear_to_srgb(c) for c in s.background_color[:3]))
        cam = scene.camera
        start = cam.location.x
        last = None
        for f in range(1, count + 1):
            if gpu:
                runner.check_cancel()
            with Picture() as picture:
                gap = picture.last - last if last is not None else 0
                cam.location.x = start + step * (f - 1)
                queue._guard_room(folder)
                queue._render_frame(scene, setup, f, os.path.join(folder, f"frame_{f:04d}.png"))
            last = picture.last
            picture.times["gap"] = gap
            rows.append(picture)
    finally:
        round_edges.off()
        close_up.drop()
        r.use_persistent_data = False
    return rows


def coast():
    """1054b's public kilometre square. The map is made by tools/measure_render.py map."""
    import gzip
    from pathlib import Path
    import numpy as np
    from ..core import mapdata, real_place, terrain

    path = Path(__file__).resolve().parents[1] / "data" / "render_coast.json.gz"
    data = mapdata.read(gzip.decompress(path.read_bytes()))
    grid = terrain.Terrain.new(1000, 1000, 1)
    x, y = grid.grid(grid.whole())
    z = 5 + np.clip((y + 145) * .65, -12, 0) + np.maximum(y - 160, 0) * (.52 + .15 * np.cos(x / 87))
    return real_place.make(data, 44., -30., 1000, ground=z, step=1, grass=True)


def place(scene):
    """Start with the 33-part test car. Use the near view of 1054b's coast."""
    import bpy
    from mathutils import Vector
    from ..blender import build, make_place, maker_terrain, pattern, vehicles
    from ..core import place_far, place_store

    root, = build.model_roots(scene)
    make_place.make_now(scene, coast, place_store.Square.of(44., -30., 1000), far=(place_far.Invented(), False))
    h = float(maker_terrain.current(scene).height(0, -95))
    foot, _ = pattern.box(scene, root)
    root.location += Vector((-337, -95, h)) - Vector(foot)
    bpy.context.view_layer.update()
    row = pattern.make(scene, root, {"layout": "ROW", "count": 109, "dist": 6.25}, "LIGHT")
    if len(row.copies) != 108:
        raise RuntimeError("The speed test needs all 108 cars")
    spec = vehicles.SP.new("truck", design="truck_long_round", quality="full")
    truck = vehicles.add(scene, spec, (4, -111, h))
    vehicles.set_level(truck, "NEAR")
    cam = bpy.data.objects.new("Coast", bpy.data.cameras.new("Coast"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens = 35
    cam.data.clip_end = 20000
    cam.location = (7, -123, h + 4)
    cam.rotation_euler = (Vector((1, -111, h + 1.6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.fresing.light_look(look="SUN")
    bpy.context.view_layer.update()
