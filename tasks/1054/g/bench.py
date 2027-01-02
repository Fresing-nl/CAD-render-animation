"""1054g. From root, PYTHONPATH=.:tools:tests ~/venv/bin/python tasks/1054/g/bench.py DIR case [label]."""
import cProfile
import json
from pathlib import Path
import sys
import time

import bpy
import addon_utils
import numpy as np

import fresing_render
from fresing_render.blender import animation, build, drive, make_place, ops_import, pattern, tour, vehicle_rig, vehicles, workspaces

folder, case = Path(sys.argv[1]).absolute(), sys.argv[2]
folder.mkdir(exist_ok=True)
clock = time.perf_counter
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
vehicles.FOLDER[0] = str(folder / "shapes")
ops_import.use_cache_root(str(folder / "cache"))


def truck(sc, world):
    sp = vehicles.SP.change(vehicles.SP.new("truck", design="truck_town", seed=2), quality="full")
    root = vehicles.add(sc, sp, (-40, 170, 5 if world else 0), .124, parts=True, lights=False)
    vehicles.set_level(root, "NEAR")
    vehicle_rig.set_up(sc, root, vehicles.rig(root), name="Truck")
    return root


def place(sc):
    import far_world
    from fresing_render.core import real_place, terrain, place_store
    workspaces.use_all(sc)
    sc.fresing.out_folder = str(folder)
    old = set(build.model_roots(sc))
    assert bpy.ops.fresing.import_step(filepath=str(Path("tests/data/test_car.step").absolute()), quality="draft") == {"FINISHED"}
    root = next(o for o in build.model_roots(sc) if o not in old)
    print("car", len(list(build.iter_parts(sc))))
    root.location = (-400, 140, 5)
    bpy.context.view_layer.update()
    row = pattern.make(sc, root, dict(layout="ROW", count=109, dist=6.), "LIGHT")
    print("copies", len(row.copies))
    kept, _ = far_world.whole("coast", 1000)
    lat, lon = far_world.TP.LAT, far_world.TP.LON
    t = terrain.Terrain.new(1000, 1000, 2.)
    x, y = t.grid(t.whole())
    heights = far_world.coast(x, y) + np.clip(y-220, 0, 260) * .55
    m = sc.fresing.maker
    m.place_gardens, m.place_land, m.place_street = True, True, "USUAL"
    def coast():
        return real_place.make(kept.map, lat, lon, 1000, step=2., ground=heights, country="NO")
    info = make_place.make_now(sc, coast, place_store.Square.of(lat, lon, 1000), "NO", far=(kept, False))
    print("place", info["words"], len(sc.objects))
    truck(sc, True)
    bpy.context.view_layer.update()
    print("total", len(sc.objects))
    if case == "place":
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "place.blend"))


if case == "place":
    place(bpy.context.scene)
    fresing_render.unregister()
    sys.exit()


def setup(kind, world):
    if kind == "demo":
        info = json.loads((folder / "demo/made.json").read_text())
        # For the second case start from the same unbuilt demo.
        bpy.ops.wm.open_mainfile(filepath=str(folder / "demo.blend") if world else info["out"]["path"])
        sc = bpy.context.scene
        if not world:
            animation.clear_keys(sc)
        if world:
            place(sc)
        a = animation.active(sc)
    else:
        if world:
            bpy.ops.wm.open_mainfile(filepath=str(folder / "place.blend"))
        sc = bpy.context.scene
        sc.fresing.out_folder = str(folder)
        if kind == "crane":
            from test_anim_bars import lift_ride_back, CRANE_A
            assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
            tour._boom_joint(sc)
            a = lift_ride_back(sc)
        else:
            root = vehicles.vehicles(sc)[0] if world else truck(sc, False)
            it = drive.add(sc, root, [(-40, 170), (0, 175), (40, 180)], None if world else 0.)
            it.speed = 8.
            a, _ = drive.add_step(sc, it)
    bpy.context.view_layer.update()
    print(kind, world, len(sc.objects), a.name, len(a.blocks))
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (case + ".blend")))


def plain(sc):
    """Offscreen solid drawing on machines without a window. Includes render setup and readback."""
    from mathutils import Vector
    if case.startswith("truck"):
        cam = bpy.data.objects.new("Test camera", bpy.data.cameras.new("Test camera"))
        sc.collection.objects.link(cam)
        target = Vector((-40, 170, 5 if case.endswith("_place") else 0))
        cam.location = target + Vector((14, -18, 8))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 3050, 1820, 100
    sc.display.shading.color_type = "MATERIAL"
    sc.display.render_aa = "FXAA"
    sc.frame_set(1)
    sc.render.filepath = str(folder / (case + "-" + sys.argv[3] + "-plain.jpg"))
    sc.render.image_settings.file_format = "JPEG"
    bpy.ops.render.render(write_still=True)
    t = clock()
    for f in range(2, 5):
        sc.frame_set(f)
        bpy.ops.render.render()
    return 3 / (clock() - t)


def run(label):
    import hashlib
    from statistics import median
    if case == "demo" and "provided" in sys.argv[4:]:
        info = json.loads((folder / "demo/made.json").read_text())
        bpy.ops.wm.open_mainfile(filepath=info["out"]["path"])
        result = {"solid": plain(bpy.context.scene)}
        (folder / (case + "-" + label + ".solid")).write_text(json.dumps(result))
        print(result)
        return
    bpy.ops.wm.open_mainfile(filepath=str(folder / (case + ".blend")))
    sc = bpy.context.scene
    a = animation.active(sc)
    print(case, len(sc.objects), a.name, [b.kind for b in a.blocks])
    base = folder / (case + "-" + label)
    result = {}
    def measure(name, fn):
        t = clock()
        v = fn()
        result[name] = (clock()-t)*1000
        print(name, result[name], v)
    measure("build", lambda: animation.bake(sc, a))
    def edit():
        if case.startswith("truck"):
            a.blocks[0].start_rule = "AT"
            a.blocks[0].start = .2
        else:
            b = next(b for b in a.blocks if b.kind == "JOINT")
            b.duration += .2
    edit()
    measure("changed", lambda: animation.bake(sc, a))
    if "draw" in sys.argv[4:]:
        result["solid"] = plain(sc)
        print(result)
        base.with_suffix(".solid").write_text(json.dumps(result))
        return
    n = sc.frame_end
    result["frames"] = n
    sc.frame_set(1)
    times = []
    for i in range(2, min(n, 31 if "repeat" in sys.argv[4:] else 101) + 1):
        start = clock()
        sc.frame_set(i)
        times.append(clock()-start)
    result["fps"] = len(times)/sum(times)
    jumps = []
    for i in range(30):
        start = clock()
        sc.frame_set(1 + i*47 % n)
        jumps.append(clock()-start)
    result["jump"] = 1000*median(jumps)
    print(result)
    pr = cProfile.Profile()
    pr.enable()
    for i in range(2, 32):
        sc.frame_set(i)
    pr.disable()
    pr.dump_stats(str(base)+".frame")
    print("handlers", [h.__module__.split(".")[-1]+"."+h.__name__ for h in
                       bpy.app.handlers.frame_change_pre+bpy.app.handlers.frame_change_post])
    sc.frame_set(1)
    if "repeat" in sys.argv[4:]:
        measure("add", lambda: bpy.ops.fresing.block_add(kind="JOINT"))
        measure("move", lambda: bpy.ops.fresing.block_move(direction="UP"))
        base.with_suffix(".json").write_text(json.dumps(result))
        return
    # All object matrices, including parts driven indirectly, on every picture.
    co = np.empty(16*len(sc.objects), dtype=np.float32)
    rows = []
    for i in range(1, n+1):
        sc.frame_set(i)
        if i % 250 == 0:
            print("compared through", i)
        sc.objects.foreach_get("matrix_world", co)
        rows.append(hashlib.sha256(co).hexdigest())
    result["poses"] = rows
    base.with_suffix(".json").write_text(json.dumps(result))
    sc.frame_set(1)
    pr = cProfile.Profile()
    if not case.startswith("demo"):
        pr.runcall(animation.bake, sc, a)
        pr.dump_stats(str(base)+".build")
    measure("add", lambda: bpy.ops.fresing.block_add(kind="JOINT"))
    measure("move", lambda: bpy.ops.fresing.block_move(direction="UP"))
    base.with_suffix(".json").write_text(json.dumps(result))
    if "solid" in sys.argv[4:]:
        result["solid"] = plain(sc)
        print("solid", result["solid"])
        base.with_suffix(".json").write_text(json.dumps(result))


for case in sys.argv[2].split(","):
    if len(sys.argv) == 3:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        setup(case.split("_")[0], case.endswith("_place"))
    else:
        run(sys.argv[3])
fresing_render.unregister()
