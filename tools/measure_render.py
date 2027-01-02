"""1054f. Run from the checkout with bpy, in a fresh process, only on the three public test projects.

    python tools/measure_render.py map
    python tests/demo_made.py /path/to/demo
    python tools/measure_render.py demo /path/to/output --demo /path/to/demo
    python tools/measure_render.py studio /path/to/output
    python tools/measure_render.py coast /path/to/output

Each writes the still, frames and breakdown. --old selects the original Image path.
--choices instead renders five small pictures with one setting changed at a time.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def write_map():
    """The same invented roads, buildings, wood, water and parking as 1054b."""
    import make_test_places as sample

    m = sample._new(54)
    for y in (-40, 45, 130):
        road = [(-475, y), (475, y)]
        m.street(road, "residential")
        m.houses(road, every=23, back=16)
    m.area(m.box(0, 340, 820, 240), natural="wood")
    m.area(m.box(0, -350, 1100, 400), natural="water", water="sea")
    m.area(m.box(0, -97, 940, 76), amenity="parking")
    path = ROOT / "fresing_render/data/render_coast.json.gz"
    path.write_bytes(gzip.compress(json.dumps(m.data()).encode(), mtime=0))


def choices(scene, folder):
    """Same camera and seed. The variants are experiments in this disposable process only."""
    from fresing_render.blender import render, queue, close_up, round_edges
    from fresing_render.pccheck.render_speed import Picture

    s, r, c = scene.fresing, scene.render, scene.cycles
    s.use_gpu = False
    s.out_folder = str(folder)
    s.out_format = "custom"
    s.out_custom_w, s.out_custom_h = 256, 144
    render.prepare_still(scene, s, "final")
    results = {}
    try:
        r.use_persistent_data = True
        r.image_settings.color_depth = "8"
        setup = dict(composite=s.background == "COLOR", color=tuple(render.linear_to_srgb(v) for v in s.background_color[:3]))
        for name, samples, depth, threshold, clean in (
                ("base", 16, 12, .01, True), ("samples", 4, 12, .01, True),
                ("bounces", 16, 2, .01, True), ("threshold", 16, 12, .2, True),
                ("noise", 16, 12, .01, False)):
            c.samples, c.max_bounces = samples, depth
            c.adaptive_threshold, c.adaptive_min_samples = threshold, 4
            c.use_denoising = clean
            with Picture() as row:
                queue._render_frame(scene, setup, scene.frame_current, str(folder / (name + ".png")))
            results[name] = row.times
        (folder / "choices.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    finally:
        round_edges.off()
        close_up.drop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=("map", "studio", "demo", "coast"))
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--demo", type=Path)
    parser.add_argument("--choices", action="store_true")
    parser.add_argument("--old", action="store_true")
    parser.add_argument("--frames", type=int, default=50)
    parser.add_argument("--width", type=int, default=160)
    parser.add_argument("--samples", type=int, default=1)
    parser.add_argument("--denoise", action="store_true")
    parser.add_argument("--film-only", action="store_true")
    args = parser.parse_args()
    if args.project == "map":
        return write_map()
    if not args.folder or (args.project == "demo" and not args.demo):
        parser.error("Choose an output folder and, for the wind park, --demo")
    import bpy
    import addon_utils
    import fresing_render
    from fresing_render.blender import render
    from fresing_render.pccheck import checks, render_speed

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        if args.project == "demo":
            info = json.loads((args.demo / "made.json").read_text(encoding="utf-8"))
            bpy.ops.wm.open_mainfile(filepath=info["out"]["path"])
            bpy.context.scene.frame_set(1)
        elif args.project == "studio":
            bpy.ops.fresing.import_step(filepath=checks.MACHINE, quality="draft")
            bpy.ops.fresing.light_look(look="PRODUCT")
        else:
            bpy.ops.fresing.import_step(filepath=str(Path(checks.DATA) / "test_car.step"), quality="normal")
            render_speed.place(bpy.context.scene)
        if args.old:
            render._composite_over_color = render._composite_image
        folder = args.folder.resolve()
        folder.mkdir(parents=True, exist_ok=False)
        if args.choices:
            return choices(bpy.context.scene, folder)
        rows = render_speed.measure(bpy.context.scene, str(folder), args.frames, gpu=False, width=args.width,
                                    samples=args.samples, denoise=args.denoise, still=not args.film_only,
                                    step={"studio": .001, "demo": .3, "coast": .04}[args.project])
        result = [dict(**r.times, copies=r.copies, synced=r.synced) for r in rows]
        (folder / "times.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    finally:
        fresing_render.unregister()


if __name__ == "__main__":
    main()
