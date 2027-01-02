"""Large-model comparison for ci_stress. Run with the project's Linux bpy Python.

    python tools/ci_stress.py --measure results.jsonl /path/to/old /path/to/new .

Each checkout needs fresing_render, tools and tests. Each row is a fresh process.
Times are wall seconds, play is per frame and peak_mib is process peak RSS.
Start includes bpy and registration. Import starts at the STEP cache. The first
checkout prepares the shared cache and place once, outside the action timings.
Click starts after picking the face. Panel uses the test layout, without rasterization.
Use an unused output name. The last line of a stopped run is the last complete case.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter as clock
from types import SimpleNamespace


def cache(folder, n):
    """Repeat the frame of the public machine in groups of 100, keeping separate part IDs."""
    from fresing_render.importer import step_reader
    step_reader.read_step("tests/data/test_machine.step", str(folder), "draft", workers=0)
    path = folder / "tree.json"
    data = json.loads(path.read_text())
    root, frame = data["nodes"][:2]
    assert frame["kind"] == "part"
    nodes = [root]
    width = max(1, int(n ** .5))
    for i in range(n):
        if i % 100 == 0:
            parent = len(nodes)
            group = f"Group {i // 100:04d}"
            nodes.append(dict(root, parent=0, uid=group, name=group))
        name = f"P{i:06d}"
        matrix = [[1, 0, 0, (i % width - width // 2) * 1.4],
                  [0, 1, 0, (i // width - width // 2) * 1.4], [0, 0, 1, 3], [0, 0, 0, 1]]
        nodes.append(dict(frame, parent=parent, uid=name, name=name, matrix=matrix))
    data["nodes"] = nodes
    path.write_text(json.dumps(data))


def measure(folder, n, place):
    if not __debug__:
        raise RuntimeError("Run Stress with Python assertions enabled")
    t = clock()
    import resource
    import bpy
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    row = dict(parts=n, place=place, version=fresing_render.__version__, start=clock() - t,
               modules=sum(k.startswith("fresing_render.") for k in sys.modules))

    from mathutils import Vector
    from fresing_render.blender import animation, build, joints, panels, pick, queue, render, tree, ui
    from test_blender import FakeLayout
    from test_flex import steps
    import pickrow

    def timed(key, fn, *args, **kw):
        start = clock()
        result = fn(*args, **kw)
        row[key] = clock() - start
        print(key, row[key], flush=True)
        return result

    ctx = bpy.context
    sc = ctx.scene
    if place:
        from fresing_render.blender import make_place
        from fresing_render.core import mapdata, place_store, real_place
        from make_test_places import LAT, LON
        square = place_store.Square.of(LAT, LON, 1000.)
        seed = folder.parent / "farm.blend"
        if not seed.exists():
            data = mapdata.read(Path("tests/data/place/farmland.json"))
            make_place.make_now(sc, lambda: real_place.make(data, LAT, LON, 1000., step=2., grass=False), square)
            saved = bpy.ops.wm.save_as_mainfile(filepath=str(seed), copy=True)
            assert saved == {"FINISHED"}
        opened = bpy.ops.wm.open_mainfile(filepath=str(seed))
        assert opened == {"FINISHED"}
        sc = ctx.scene
        assert make_place.stands(sc)
    source = folder.parent / str(n)
    if not source.exists():
        cache(source, n)

    def load():
        build.build(str(source))
        ctx.view_layer.update()
        tree.rebuild(sc)

    timed("import", load)
    parts = list(build.iter_parts(sc))
    assert len(parts) == n
    with joints._batch(sc, objs=parts[:10]):
        for i, ob in enumerate(parts[:10]):
            joints.create(sc, "ROTATE", [ob], ob.location.copy(), Vector((0, 0, 1)), name=f"Turn {i}")
    steps(sc, [(j.name, 0, 1, 1) for j in sc.fresing.joints])
    sc.fresing.animations_index = 0
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Machine"))
    sc.collection.objects.link(camera)
    camera.location = Vector((1, -1, 1)) * (2 * n ** .5)
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.clip_end = 3000.
    sc.camera = camera
    render.apply_quality(sc, "preview", False)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 160, 90, 100
    sc.cycles.samples, sc.cycles.use_denoising = 1, False
    sc.render.image_settings.file_format = "PNG"
    sc.world = sc.world or bpy.data.worlds.new("Sky")
    sc.world.color = (.8, .8, .8)
    ctx.view_layer.update()
    path = folder / "model.blend"
    ctx.preferences.filepaths.save_version = 0
    ctx.preferences.filepaths.file_preview_type = "NONE"
    saved = timed("save", bpy.ops.wm.save_as_mainfile, filepath=str(path), compress=False)
    assert saved == {"FINISHED"}
    row["bytes"] = path.stat().st_size
    del parts, ob, sc, camera
    opened = timed("open", bpy.ops.wm.open_mainfile, filepath=str(path))
    assert opened == {"FINISHED"}
    sc = ctx.scene
    s = sc.fresing
    pickrow.set_level("PART")
    part = bpy.data.objects["P000111"]
    assert len(s.tree) > n
    bpy.ops.fresing.panel_tab(tab="1")
    timed("tab", bpy.ops.fresing.panel_tab, tab="2")
    assert panels.tab() == "2"

    def click():
        picked = pick.click(ctx, part, 1, 1)
        assert picked == part
        ctx.view_layer.update()
        assert part.select_get()

    timed("click", click)
    errors = []
    timed("panel", ui.FRESING_PT_structure.draw, SimpleNamespace(layout=FakeLayout(errors)), ctx)
    assert not errors, errors
    mask = timed("search", tree.visible_rows, s, "P000111")
    assert sum(mask) == 3
    timed("build", animation.bake, sc, s.animations[0])
    start = clock()
    for f in range(2, 7):
        sc.frame_set(f)
    row["play"] = (clock() - start) / 5
    image = folder / "frame.png"
    timed("picture", queue._render_frame, sc, dict(composite=False), 7, str(image))
    assert image.stat().st_size > 100
    row["peak_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    (folder / "row.json").write_text(json.dumps(row))
    fresing_render.unregister()


def cases(trees, runs, sizes):
    for n in sizes:
        for place in (0, 1):
            for run in range(1, runs + 1):
                for i, root in enumerate(trees):
                    yield n, place, run, i, root


def compare(output, roots, runs=10, sizes=(3000, 25000, 100000)):
    """Use a shared model and place for all checkouts. Flush after each successful picture."""
    roots = [Path(p).resolve() for p in roots]
    heads = [subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=p, text=True).strip() for p in roots]
    with open(output, "x", encoding="utf-8") as out, tempfile.TemporaryDirectory() as work:
        for n, place, run, i, root in cases(roots, runs, sizes):
            with tempfile.TemporaryDirectory(dir=work) as tmp:
                folder = Path(tmp)
                env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (root, root / "tests", root / "tools"))),
                           BLENDER_USER_RESOURCES=str(folder / "user"), XDG_CACHE_HOME=str(folder / "cache"),
                           OPENBLAS_NUM_THREADS="1")
                print(heads[i][:9], n, place, run, flush=True)
                subprocess.run([sys.executable, "-u", str(Path(__file__).resolve()), tmp, str(n), str(place)],
                               cwd=root, env=env, check=True)
                row = json.loads((folder / "row.json").read_text())
                print(json.dumps(dict(row, run=run, checkout=i, commit=heads[i])), file=out, flush=True)


if __name__ == "__main__":
    measure(Path(sys.argv[1]), int(sys.argv[2]), bool(int(sys.argv[3])))
