"""Reproduce the 1020a review list or the town timing. Run separately with the test venv."""

import argparse
import json
import sys
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import make_test_places as places  # noqa: E402
from fresing_render.core import mapdata, place_fit, real_place, world_check  # noqa: E402


def review(name):
    ready = place_fit.work_out(lambda: places.make_place(name))
    report = world_check.inspect(ready)
    assert len(report.samples) == 100
    print(name, len(report.findings), Counter(f.code for f in report.findings), flush=True)
    for i, f in enumerate(report.findings, 1):
        print(i, json.dumps(asdict(f), allow_nan=False))


def town():
    import bpy
    import fresing_render
    from fresing_render.blender import make_place, world_check as live

    def make():
        data = json.dumps(places.big("town", 1000).data()).encode()
        return real_place.make(mapdata.read(data), places.LAT, places.LON, 1000)

    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run this separately with the test venv.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        result = make_place.make_now(scene, make)
        print(result["counts"], flush=True)
        bpy.ops.mesh.primitive_cube_add(size=.1)
        mesh = bpy.context.object.data
        for i in range(1, 25_000):
            ob = bpy.data.objects.new("Part", mesh)
            ob.location = (i % 100 * .1, i // 100 * .1, 1.)
            scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        print(len(scene.objects), "scene objects", flush=True)
        previous = None
        for _ in range(2):
            start = time.perf_counter()
            report = live.inspect(scene)
            elapsed = time.perf_counter() - start
            print(f"{elapsed:.3f} s", Counter(f.code for f in report.findings), flush=True)
            assert len(report.samples) == 100
            assert previous is None or report == previous
            previous = report
    finally:
        fresing_render.unregister()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--town", action="store_true", help="time the Blender check beside 25,000 linked parts")
    if parser.parse_args().town:
        town()
    else:
        for name in places.NAMES:
            review(name)
