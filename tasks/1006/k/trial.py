"""1006k. Run from repository root with PYTHONPATH=. and the project's bpy venv."""
import sys
from pathlib import Path

import bpy
import addon_utils
import fresing_render
from fresing_render.blender import tour

STOPS = ("lead_motions", "productvideo", "cutaway", "sequence", "vehicle_drive_truck",
         "vessel", "soil", "weather_step", "clash", "cables", "gcode", "film")


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()


def build(folder):
    sets = [tour.find(s).set for s in STOPS]
    result = tour.build_all(str(folder), "1006k", only=tuple(sets))
    print(result, flush=True)
    assert set(result["files"]) == set(sets)


def grid(scene, count):
    from math import ceil, sqrt
    import itertools
    size = ceil(sqrt(count))
    col = bpy.data.collections.new("1006k grid")
    verts = list(itertools.product((-.035, .035), repeat=3))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    parts = []
    for i in range(count):
        if i % 50 == 0:
            mesh = bpy.data.meshes.new("Box")
            mesh.from_pydata(verts, [], faces)
        ob = bpy.data.objects.new(f"Grid{i:06}", mesh)
        ob.location = ((i % size - size/2)*.1, (i//size - size/2)*.1, .1*(i % 3))
        col.objects.link(ob)
        parts.append(ob)
    scene.collection.children.link(col)
    bpy.context.view_layer.update()
    return col, parts


def run(folder, stop, count, mode, change=None):
    import json
    from time import perf_counter as clock
    from fresing_render.blender import queue
    from one_piece import combine
    import _cycles
    import resource
    import hashlib
    st = tour.find(stop)
    path = Path(tour.set_path(str(folder), "1006k", st.set))
    digest = hashlib.sha256(path.read_bytes()).digest()
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    scene = bpy.context.scene
    if change:
        change(scene.fresing.animations[st.animation])
    setup = queue._setup_animation(scene, dict(animation=st.animation, quality="draft"), lambda *a: None)
    scene.render.resolution_x, scene.render.resolution_y = 96, 54
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 0
    print("ready", stop, setup["frames"], scene.camera, flush=True)
    col, parts = grid(scene, count)
    print("grid", len(parts), flush=True)
    original = _cycles.render
    engine = []

    def measured(*args, **kw):
        t = clock()
        try:
            return original(*args, **kw)
        finally:
            engine.append(clock()-t)

    _cycles.render = measured
    stem = folder / f"{stop}-{count}-{mode}"
    t = clock()
    swap = count >= 25000 and mode in ("blocks", "swap")
    if mode in ("blocks", "again_blocks", "swap"):
        removed = combine(col, parts, swap=swap)
        if swap:
            col = scene.collection.children["1006k blocks"]
        assert removed == count, removed
        assert len(col.objects) == count//100
        bpy.context.view_layer.update()
    elif mode in ("nodes", "collection"):
        from alternatives import as_collection, as_nodes
        if mode == "nodes":
            as_nodes(col, parts)
        else:
            as_collection(scene, col)
        bpy.context.view_layer.update()
        instances = sum(1 for item in bpy.context.evaluated_depsgraph_get().object_instances
                        if item.is_instance and item.object.name.startswith(("Grid", "Box source")))
        assert instances == count, instances
    else:
        assert mode in ("plain", "again_plain")
    prep = clock() - t
    print("prep", prep, flush=True)
    times = []
    frames = range(14, 20)
    if count == 100:
        frames = [1 + round((setup["frames"] - 1) * k / 5) for k in range(6)]
    for frame in frames:
        t = clock()
        queue._render_frame(scene, setup, frame, f"{stem}-{frame}.png")
        times.append(clock()-t)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    assert len(engine) == 6 and len(times) == 6
    assert hashlib.sha256(path.read_bytes()).digest() == digest
    result = dict(swap=swap, frames=list(frames), stop=stop, n=count, mode=mode, prep=prep, times=times, engine=engine, rss=rss)
    print(result, flush=True)
    stem.with_suffix(".json").write_text(json.dumps(result))
    _cycles.render = original


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 5:
        import fcntl
        key = ("blocks" if sys.argv[4] == "swap" else sys.argv[4]) if sys.argv[3] == "100000" else "-".join(sys.argv[2:])
        # Schedule the last two controls in the second memory slot once the
        # 100k blocks finish. At most two 100k Blender scenes in memory.
        if key == "plain" and sys.argv[2] in ("weather_step", "productvideo"):
            key = "blocks"
        lock = (folder / (key + ".lock")).open("a")
        fcntl.flock(lock, fcntl.LOCK_EX)
        stem = "-".join(sys.argv[2:])
        if (folder / (stem + ".json")).exists():
            sys.exit(0)
        if stem.endswith("-100000-blocks") and (folder / (stem[:-6] + "swap.json")).exists():
            sys.exit(0)
    start()
    if len(sys.argv) == 2:
        build(folder)
    else:
        run(folder, sys.argv[2], int(sys.argv[3]), sys.argv[4])
    fresing_render.unregister()
