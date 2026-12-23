"""Study 0806: what the animals cost beside a machine of 11,000 parts (the PC check "Stress"'s invented topside).

    ~/venv/bin/python tasks/0806/cost.py make <work>      the model, imported at Draft, saved as stress.blend (once)
    ~/venv/bin/python tasks/0806/cost.py play <work>      ms per frame change beside a machine that moves, with and without
    ~/venv/bin/python tasks/0806/cost.py run <work>       set-up time, ms per frame change, project size, a small still

Each case starts from the same saved project. "ms" = the best of 5 passes over 48 frame changes (this thread's own time and
the clock); drawing on a graphics card is not in it."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [ROOT, HERE]
import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
import cow, fish, gull, life  # noqa: E402,E401
import fresing_render  # noqa: E402

FPS, SECS = 24, 60


def start(work):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import ops_import
    ops_import._ROOT_OVERRIDE[:] = [os.path.join(work, "cache")]


def make(work):
    start(work)
    from fresing_render.blender import build
    from fresing_render.pccheck import stress
    step = os.path.join(work, "stress.step")
    if not os.path.isfile(step):
        stress.make_model(step)
    bpy.ops.wm.read_homefile(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    print("parts", len(list(build.iter_parts(bpy.context.scene))))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, "stress.blend"), compress=True)


def ring(n, lite=False, seed=1):
    """n gulls on circles for a whole minute (paths as plain sums: only the size of the table matters here)."""
    g = np.random.default_rng(seed)
    F = FPS * SECS
    t = np.arange(F)[:, None] / FPS
    r, z, a, w = g.uniform(60, 400, n), g.uniform(10, 80, n), g.uniform(0, 6.28, n), g.uniform(0.02, 0.15, n)
    pos = np.stack([r * np.cos(a + w * t), r * np.sin(a + w * t), z + np.sin(t + a)], 2)
    rot = np.stack([0 * pos[..., 0], 0 * pos[..., 0], (a + w * t + 1.57)], 2)
    return pos, rot, (np.arange(F)[:, None] + g.integers(0, 24, n)) % 24


def add(sc, what):
    if what == "gulls 20 near":
        col = life.shapes(bpy, sc, "G", life.gull_poses(gull), life.material(bpy, "Gull"))
        life.table(bpy, sc, "Gulls", col, *ring(20))
    if what.endswith("far"):
        n = int(what.split()[1])
        col = life.shapes(bpy, sc, "L", [(*gull.lite(gull.flap(i / 24)), None) for i in range(24)], life.material(bpy, "Gull"))
        life.table(bpy, sc, "Far", col, *ring(n))
    if what == "cows 12":
        rest = cow.build(bpy, voxel=0.028)
        col = life.shapes(bpy, sc, "C", life.cow_poses(cow, rest), life.material(bpy, "Cow", coat=True))
        rows = [(40 + 4 * i, 30 + 3 * (i % 4), 0.4 * i, ("graze", "stand", "walk")[i % 3], 1.0) for i in range(12)]
        life.table(bpy, sc, "Cows", col, *life.herd(rows, SECS, FPS, lambda x, y: 0.0))
    if what == "fish 600":
        col = life.shapes(bpy, sc, "F", life.fish_poses(fish, "silver"), life.material(bpy, "Fish"))
        p, r, q = ring(600)
        life.table(bpy, sc, "Fish", col, p, r, q % len(col.objects))


def passes(sc):
    best = [1e9, 1e9]
    for _ in range(5):
        sc.frame_set(1)
        c, w = time.thread_time(), time.perf_counter()
        for f in range(2, 50):
            sc.frame_set(f)
        best = [min(best[0], time.thread_time() - c), min(best[1], time.perf_counter() - w)]
    return [round(1000 * b / 48, 2) for b in best]


def run(work):
    start(work)
    out = {}
    for what in ("nothing", "gulls 20 near", "gulls 300 far", "gulls 3000 far", "cows 12", "fish 600"):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(work, "stress.blend"))
        sc = bpy.context.scene
        sc.frame_end = FPS * SECS
        t = time.perf_counter()
        add(sc, what)
        bpy.context.view_layer.update()
        setup = time.perf_counter() - t
        own, clock = passes(sc)
        blend = os.path.join(work, "case.blend")
        t = time.perf_counter()
        bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True, copy=True)
        out[what] = dict(setup_s=round(setup, 2), own_ms=own, clock_ms=clock, blend_mb=round(os.path.getsize(blend) / 1e6, 2),
                         save_s=round(time.perf_counter() - t, 1))
        print(what, out[what], flush=True)
    with open(os.path.join(work, "cost.json"), "w") as fh:
        json.dump(out, fh, indent=1)


def play(work):
    """The fair comparison: a machine in which something moves already (one empty with keys), with and without animals; the
    same in an empty project; every case twice, in turn."""
    start(work)
    out = {}
    for _round in (1, 2):
        for base in ("11,000 parts", "empty project"):
            for what in ("still", "moving", "gulls 20 near", "gulls 300 far", "gulls 3000 far", "cows 12", "fish 600"):
                if base[0] == "e":
                    bpy.ops.wm.read_homefile(use_empty=True)
                else:
                    bpy.ops.wm.open_mainfile(filepath=os.path.join(work, "stress.blend"))
                sc = bpy.context.scene
                sc.frame_end = FPS * SECS
                if what != "still":
                    e = bpy.data.objects.new("mover", None)
                    sc.collection.objects.link(e)
                    for f, x in ((1, 0.0), (1440, 5.0)):
                        e.location.x = x
                        e.keyframe_insert("location", frame=f)
                    if what != "moving":
                        add(sc, what)
                bpy.context.view_layer.update()
                out.setdefault(f"{base} | {what}", []).append(passes(sc)[0])
                print(base, what, out[f"{base} | {what}"][-1], flush=True)
    with open(os.path.join(work, "play.json"), "w") as fh:
        json.dump(out, fh, indent=1)


{"make": make, "run": run, "play": play}[sys.argv[1]](os.path.abspath(sys.argv[2]))
