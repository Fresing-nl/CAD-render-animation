"""Study 0756 part A: what a building drag costs per mouse step. Blender as a Python module (the venv's bpy), web
machine. Run:   ~/venv/bin/python tasks/0756/measure_move.py <out dir> [--big N]
Ways measured for "the store follows the mouse" (30 steps of 0.2 m):
  full   – today's path: move_building + rebuild of the building's parts + terrain sync + dirty tiles (0630a)
  rigid  – the building's finished objects (walls, roof, floor, aprons, doors) moved as one: matrix_world per object
  ghost  – only a 2D outline with the doors worked out (what a draw handler would draw): no scene change at all
and the release (the one full move at the end).
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
import fresing_render
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
BIG = int(sys.argv[sys.argv.index("--big") + 1]) if "--big" in sys.argv else 0
fresing_render.register()
from fresing_render.blender import maker_terrain, maker_workshop as MW, workspaces  # noqa: E402
from mathutils import Matrix  # noqa: E402

maker_terrain.register()


def site_after(scene, ws, names):
    t = maker_terrain.current(scene)
    if t is not None and ws is not None:
        S.sync(t, ws)
        maker_terrain.update(scene)


MW.AFTER.append(site_after)
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
N = {"big_objects": BIG}

if BIG:
    t0 = time.perf_counter()
    coll = bpy.data.collections.new("Big model")
    sc.collection.children.link(coll)
    meshes = []
    for i in range(max(1, BIG // 20)):                 # ~20 copies per unique part, as an import has
        me = bpy.data.meshes.new(f"part {i}")
        v = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float) * 0.1
        f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v.tolist(), [], f)
        meshes.append(me)
    rng = np.random.default_rng(1)
    for i in range(BIG):
        ob = bpy.data.objects.new(f"obj {i}", meshes[i % len(meshes)])
        ob.location = (float(rng.uniform(-10, 30)), float(rng.uniform(-8, 20)), float(rng.uniform(0, 8)))
        coll.objects.link(ob)
    bpy.context.view_layer.update()
    N["big_make_s"] = time.perf_counter() - t0

t = maker_terrain.make(sc, 160.0, 160.0, 0.5, centre=(25.0, 20.0))
t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=18.0, centre=(13.0, 10.0))
maker_terrain.update(sc)
ws = W.rectangle(26.0, 20.0, 7.0, "pitched", 10.0, name="Hall")
S.add_building(ws, "office", at=(48.0, 8.0), turn=0.0)
S.add_building(ws, "store", at=(18.0, 52.0), turn=25.0)
for b in S.buildings(ws):
    if b.name != "Hall":
        S.set_level(ws, b, S.fit_level(t, b).level)
sc.fresing.maker.detail = "FULL"
MW.new_from(sc, ws)
N["workshop_objects"] = len(MW.collection(sc).objects)
N["scene_objects"] = len(bpy.data.objects)


def store_of(ws_):
    return [b for b in S.buildings(ws_) if b.name == "Store"][0]


def building_objects(scene, b, ws_):
    names = W.changes(ws_, level=b.rooms[0], detail=MW.detail(scene))
    obs = [ob for n, ob in MW.objects(scene).items() if n in names]
    try:
        from fresing_render.blender import maker_doors
        ops = {o.id for o in ws_.openings if o.wall in set(b.walls)}
        for ob in bpy.data.objects:
            if ob.get(maker_doors.DOOR_TAG) in ops:
                obs.append(ob)
    except Exception:  # noqa: BLE001
        pass
    return obs


STEPS = 30
DX = 0.2


def full_step(i):
    ws_ = MW.copy(sc)
    b = store_of(ws_)
    was = set(W.part_names(ws_, MW.detail(sc)))
    S.move_building(ws_, b, DX, 0.0)
    names = W.changes(ws_, level=b.rooms[0], detail=MW.detail(sc))
    MW.rebuild(sc, ws_, names, was)
    bpy.context.view_layer.update()


def timed(fn, n):
    ts = []
    for i in range(n):
        t0 = time.perf_counter()
        fn(i)
        ts.append(time.perf_counter() - t0)
    return ts


def summary(ts):
    a = np.array(ts)
    return {"median_ms": round(float(np.median(a)) * 1000, 2), "best_ms": round(float(a.min()) * 1000, 2),
            "worst_ms": round(float(a.max()) * 1000, 2), "per_second": round(1.0 / float(np.median(a)), 1)}


# full
N["full"] = summary(timed(full_step, STEPS))

# rigid
ws0 = MW.get(sc)
b0 = store_of(ws0)
obs = building_objects(sc, b0, ws0)
N["rigid_objects"] = len(obs)
start = {ob.name: ob.matrix_world.copy() for ob in obs}
mx, my = b0.middle
state = {"dx": 0.0, "turn": 0.0}


def rigid_step(i):
    state["dx"] += DX
    if i % 10 == 9:
        state["turn"] += 15.0
    M = (Matrix.Translation((mx + state["dx"], my, 0.0)) @ Matrix.Rotation(math.radians(state["turn"]), 4, "Z")
         @ Matrix.Translation((-mx, -my, 0.0)))
    for ob in obs:
        ob.matrix_world = M @ start[ob.name]
    bpy.context.view_layer.update()


N["rigid"] = summary(timed(rigid_step, STEPS))
for ob in obs:
    ob.matrix_world = start[ob.name]
bpy.context.view_layer.update()


# ghost: the outline with the doors' gaps (what a draw handler draws) – Python only
def ghost_step(i):
    M_dx = DX * (i + 1)
    lines = []
    for p in b0.polys:
        lines.append([(x + M_dx, y) for x, y in p])
    for d in b0.doors:
        cx, cy = d.centre
        lines.append([(cx + M_dx - d.out[1] * d.width / 2, cy + d.out[0] * d.width / 2),
                      (cx + M_dx + d.out[1] * d.width / 2, cy - d.out[0] * d.width / 2)])
    return lines


N["ghost"] = summary(timed(ghost_step, STEPS))


# release: the store 6 m to the left and a quarter turn, at once
def release(_i):
    ws_ = MW.copy(sc)
    b = store_of(ws_)
    was = set(W.part_names(ws_, MW.detail(sc)))
    S.move_building(ws_, b, -6.0, 0.0, turn=90.0)
    names = W.changes(ws_, level=b.rooms[0], detail=MW.detail(sc))
    n0 = (len(bpy.data.objects), len(bpy.data.meshes))
    t0 = time.perf_counter()
    MW.rebuild(sc, ws_, names, was)
    t1 = time.perf_counter()
    bpy.context.view_layer.update()
    t2 = time.perf_counter()
    REL.append({"rebuild_ms": round((t1 - t0) * 1000, 1), "update_ms": round((t2 - t1) * 1000, 1),
                "objects_before_after": [n0, (len(bpy.data.objects), len(bpy.data.meshes))],
                "times": {k: v for k, v in MW.TIMES.items() if k != "problems"}})


REL = []
N["release"] = summary(timed(release, 3))
N["release_parts"] = REL
# the fit of the level at the release (cut ≈ fill)
ws_ = MW.copy(sc)
b = store_of(ws_)
t0 = time.perf_counter()
f = S.fit_level(maker_terrain.current(sc), b, own=b.stamp_id)
N["fit_level_ms"] = round((time.perf_counter() - t0) * 1000, 2)
N["fit_words"] = f.words
with open(os.path.join(out, f"move_numbers_{BIG}.json"), "w") as fh:
    json.dump(N, fh, indent=1, default=str)
print(json.dumps(N, indent=1, default=str))

# what the update after a release pays for (study: one cause at a time)
if "--why" in sys.argv:
    W_ = {}
    tl = maker_terrain.tiles(sc)
    t0 = time.perf_counter()
    me = tl[0].data
    me.vertices[0].co.z += 0.01
    me.update()
    bpy.context.view_layer.update()
    W_["one_tile_mesh_changed_update_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    ob = next(iter(MW.objects(sc).values()))
    t0 = time.perf_counter()
    ob.data.vertices[0].co.z += 0.0
    ob.data.update()
    bpy.context.view_layer.update()
    W_["one_wall_mesh_changed_update_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    from fresing_render.blender import maker_doors
    ws_ = MW.get(sc)
    b = store_of(ws_)
    oid = next((o.id for o in ws_.openings if o.wall in set(b.walls)), None)
    if oid:
        t0 = time.perf_counter()
        try:
            maker_doors.update(sc, ws_, oid)
        except Exception as e:  # noqa: BLE001
            W_["door_err"] = str(e)
        t1 = time.perf_counter()
        bpy.context.view_layer.update()
        W_["door_update_ms"] = [round((t1 - t0) * 1000, 1), round((time.perf_counter() - t1) * 1000, 1)]
    t0 = time.perf_counter()
    t = maker_terrain.current(sc)
    t.dab("raise", 18.0, 52.0, 3.0, 0.1)
    n = maker_terrain.update(sc)
    t1 = time.perf_counter()
    bpy.context.view_layer.update()
    W_["terrain_dab_tiles"] = n
    W_["terrain_dab_update_ms"] = [round((t1 - t0) * 1000, 1), round((time.perf_counter() - t1) * 1000, 1)]
    N["why"] = W_
    print(json.dumps(W_, indent=1))
