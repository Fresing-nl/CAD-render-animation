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
import numpy as np  # noqa: E402
import make_test_places as samples  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import make_place, maker_things, surroundings, world_check as live  # noqa: E402
from fresing_render.core import extra_pieces, place_land, place_street, world_check  # noqa: E402


def measure():
    plans = []
    peaks = {}
    say, put = make_place.Job._say, make_place._put
    refresh = surroundings.refresh_ground
    phase = "Start"

    def mark(name):
        peaks[name] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024

    def planning(job, key, share):
        nonlocal phase
        mark(phase)  # The worker announces a step before doing it.
        phase = f"Plan {key}"
        say(job, key, share)

    def ground(*args, **kwargs):
        mark("Before ground refresh")
        result = refresh(*args, **kwargs)
        mark("After ground refresh")
        return result

    def building(scene, job):
        mark(phase)
        for words, share in put(scene, job):
            # Each yield follows the work. Keep the last reading for each step.
            # In _after, 0.98 is the first view layer update, before sky and cameras.
            if words == "Sky, sea and cameras":
                mark(f"{words} ({share:g})")
            else:
                mark(f"Build {words}")
            yield words, share

    def record(build):
        def capture(*args, **kwargs):
            plan = build(*args, **kwargs)
            plans.append(plan)
            return plan
        return capture

    scene = bpy.context.scene
    maker = scene.fresing.maker
    maker.place_gardens, maker.place_street, maker.place_land = True, "USUAL", True
    with (patch.object(place_street, "build", record(place_street.build)),
          patch.object(place_land, "build", record(place_land.build)),
          patch.object(surroundings, "refresh_ground", ground),
          patch.object(make_place.Job, "_say", planning),
          patch.object(make_place, "_put", building)):
        start = time.perf_counter()
        job = make_place.start(scene, lambda: samples.make_place("village"))
        job._thread.join()
        while job.running:
            make_place.step(job)
        assert job.state == "done", job.error
        elapsed = time.perf_counter() - start
        mark("Done")
        for name, peak in peaks.items():
            print(f"{name}: {peak:.1f} MiB peak so far")
        print(f"{elapsed:.2f} s, {len(scene.objects)} objects, "
              f"{peaks['Done']:.1f} MiB peak, "
              f"{make_place.TIMES['longest']:.2f} s longest step", flush=True)

    # Array sizes describe the shapes still held by the plan, separate from process peaks.
    sizes = Counter()
    for piece in extra_pieces.pieces(job.ready.place.terrain):
        mesh = job.ready.pieces.get(piece.id)
        if mesh is not None:
            key = type(piece).__name__, getattr(piece, "style", "")
            sizes[key] += sum(a.nbytes for a in vars(mesh).values() if isinstance(a, np.ndarray))
    print(f"Shape arrays: {sum(sizes.values()) / 2**20:.1f} MiB")
    for key, size in sizes.most_common(5):
        print(*key, f"{size / 2**20:.1f} MiB")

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
