"""Reproduce the 1031c comparison in a fresh Linux bpy process, offline, from the repository root."""
from collections import Counter
import resource
import sys
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import bpy  # noqa: E402
import make_test_places as samples  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import make_place, maker_things, world_check as live  # noqa: E402
from fresing_render.core import place_land, place_street, world_check  # noqa: E402


def measure():
    plans = []

    def record(build):
        def capture(*args, **kwargs):
            plan = build(*args, **kwargs)
            plans.append(plan)
            return plan
        return capture

    scene = bpy.context.scene
    maker = scene.fresing.maker
    maker.place_gardens, maker.place_street, maker.place_land = True, "USUAL", True
    with patch.object(place_street, "build", record(place_street.build)), patch.object(place_land, "build", record(place_land.build)):
        start = time.perf_counter()
        job = make_place.start(scene, lambda: samples.make_place("village"))
        job._thread.join()
        while job.running:
            make_place.step(job)
        assert job.state == "done", job.error
        print(f"{time.perf_counter() - start:.2f} s, {len(scene.objects)} objects, "
              f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.1f} MiB peak, "
              f"{make_place.TIMES['longest']:.2f} s longest step", flush=True)

    # Live reads terrain, water, plants and buildings. Add every loose solid at its actual foot.
    objects = maker_things.objects(scene)
    by_id = {ob[maker_things.TAG]: ob for ob in objects}
    assert len(by_id) == len(objects)
    extra = []
    for plan in plans:
        for p in plan["pieces"]:
            ob = by_id.get(p["id"])
            if ob is None:
                continue
            row = dict(p, place=tuple(ob.location))
            if p["kind"] in ("bin", "cabinet", "skip"):
                row["size"] = tuple(ob.dimensions)
                assert min(row["size"]) > 0
            extra.extend(world_check.planned([row]))
    assert {p.name for p in extra} == set(by_id)
    print("Loose objects", Counter(p.kind for p in extra))
    report = live.inspect(scene, pieces=extra)
    print(len(report.samples), "samples", Counter(f.code for f in report.findings))
    for f in report.findings:
        print(f.code, f.piece, f.other, f.what)
    assert len(report.samples) == 100
    assert not [f for f in report.findings if f.severity == "wrong"]


if __name__ == "__main__":
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run separately in a fresh background process.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        measure()
    finally:
        fresing_render.unregister()
