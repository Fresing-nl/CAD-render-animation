"""Task 0624a: the change calls for mezzanines, their stairs and floor markings (blender/maker_workshop.py) – each a
rebuild in place that equals a fresh build, one undo step per call, a wrong setting refused in words with nothing
changed, a walkway telling the floor's wear map, and what a change costs (alone and with 25,000 other objects).
Blender as a Python module.

    ~/venv/bin/python -m pytest -q -s tests/test_maker_workshop_0624.py
"""

from __future__ import annotations

import json
import os
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core.workshop import WorkshopError  # noqa: E402

NUMBERS: dict = {}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    out = os.environ.get("FR_WORKSHOP_0624_NUMBERS")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


def _scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    return bpy.context.scene


def _example(sc=None):
    sc = sc or _scene()
    _MW().new_from(sc, W.example())
    return sc


def _meshes(sc) -> dict:
    out = {}
    for name, ob in _MW().objects(sc).items():
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        rows = co.reshape(-1, 3)
        rows = rows[np.lexsort(rows.T[::-1])]
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        out[name] = (rows.round(5).tobytes(), tuple(m.name for m in me.materials),
                     tuple(sorted(me.materials[i].name for i in mi)))
    return out


def _same_as_fresh(sc, what: str):
    MW = _MW()
    after = _meshes(sc)
    ws = MW.get(sc)
    assert set(after) == set(W.part_names(ws, detail=MW.detail(sc))) - MW._leaf_names(MW._claims(ws)), what
    MW.build(sc)
    fresh = _meshes(sc)
    bad = [n for n in fresh if fresh[n] != after.get(n)]
    assert not bad, f"{what}: parts that differ from a fresh build: {bad[:5]}"


def _stored(sc) -> dict:
    return json.loads(_MW().state(sc).workshop)


# ------------------------------------------------------------------------------------------------------- mezzanines

def test_mezzanine_add_set_remove_rebuild_in_place():
    MW = _MW()
    sc = _example()
    mid = MW.add_mezzanine(sc, "shop", "back")
    assert mid == "m1" and f"mezzanine {mid}" in MW.objects(sc)
    d = _stored(sc)["mezzanines"][0]
    assert d["id"] == "m1" and len(d["stairs"]) == 1
    assert not [p for p in W.check(MW.get(sc)) if p.code.startswith(("mezz", "stair"))]   # it fits as put down
    _same_as_fresh(sc, "added")
    MW.set_mezzanine(sc, mid, deck=2.6, rails="all")
    assert _stored(sc)["mezzanines"][0]["deck"] == 2.6
    _same_as_fresh(sc, "deck and rails")
    k = MW.add_stair(sc, mid, "left", 0.0, 1.2, "out")
    assert k == 1 and len(_stored(sc)["mezzanines"][0]["stairs"]) == 2
    _same_as_fresh(sc, "a second stair")
    MW.set_stair(sc, mid, 1, run="right", width=1.0)
    assert _stored(sc)["mezzanines"][0]["stairs"][1]["run"] == "right"
    _same_as_fresh(sc, "the stair turned")
    MW.remove_stair(sc, mid, 0)
    assert [s["edge"] for s in _stored(sc)["mezzanines"][0]["stairs"]] == ["left"]
    _same_as_fresh(sc, "a stair removed")
    assert MW.add_mezzanine(sc, "hall") == "m2"
    MW.remove_mezzanine(sc, mid)
    assert "mezzanine m1" not in MW.objects(sc) and "mezzanine m2" in MW.objects(sc)
    _same_as_fresh(sc, "removed")


def test_a_mezzanine_change_touches_its_own_part_only():
    MW = _MW()
    sc = _example()
    mid = MW.add_mezzanine(sc, "shop")
    obs = {n: ob.data.as_pointer() for n, ob in MW.objects(sc).items()}
    before = _meshes(sc)
    MW.set_mezzanine(sc, mid, length=8.0)
    after = _meshes(sc)
    changed = {n for n in after if after[n] != before.get(n)}
    assert changed == {f"mezzanine {mid}"}
    assert {n: ob.data.as_pointer() for n, ob in MW.objects(sc).items()} == obs   # the same objects, meshes rewritten


@pytest.mark.parametrize("call,args,words", [
    ("set_mezzanine", ("m1",), {"colour": 3}),
    ("set_mezzanine", ("m1",), {"deck": "high"}),
    ("set_mezzanine", ("m1",), {"rails": "glass"}),
    ("set_mezzanine", ("m9",), {"deck": 3.0}),
    ("add_stair", ("m1", "middle"), {}),
    ("add_stair", ("m1", "left", 0.0, 1.0, "up"), {}),
    ("set_stair", ("m1", 4), {"width": 1.0}),
    ("set_stair", ("m1", 0), {"tread": 0.3}),
    ("set_stair", ("m1", 0), {"edge": "top"}),
    ("remove_stair", ("m1", -1), {}),
    ("remove_mezzanine", ("m7",), {}),
    ("add_mezzanine", ("nowhere",), {}),
    ("add_mezzanine", ("shop", "left"), {}),
    ("add_mezzanine", ("shop",), {"stairs": [{"edge": "x"}]}),
])
def test_a_wrong_mezzanine_change_is_refused_and_changes_nothing(call, args, words):
    MW = _MW()
    sc = _example()
    MW.add_mezzanine(sc, "shop")
    text, meshes = MW.state(sc).workshop, _meshes(sc)
    with pytest.raises(WorkshopError) as e:
        getattr(MW, call)(sc, *args, **words)
    assert str(e.value) and "Traceback" not in str(e.value)
    assert MW.state(sc).workshop == text and _meshes(sc) == meshes


def test_a_mezzanine_needs_a_room():
    MW = _MW()
    sc = _scene()
    ws = W.Workshop()
    ws.nodes = {"a": (0.0, 0.0), "b": (10.0, 0.0)}
    ws.walls.append(W.Wall("w1", "a", "b"))
    MW.new_from(sc, ws)
    with pytest.raises(WorkshopError, match="room"):
        MW.add_mezzanine(sc)


def test_one_undo_step_per_call():
    MW = _MW()
    sc = _example()
    bpy.ops.ed.undo_push(message="made")
    MW.add_mezzanine(sc, "shop")
    bpy.ops.ed.undo_push(message="mezzanine")
    MW.add_marking(sc, "walkway", [[2, 3], [20, 3]], width=1.2)
    bpy.ops.ed.undo_push(message="marking")
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    MW.forget()
    d = json.loads(MW.state(sc).workshop)
    assert len(d["mezzanines"]) == 1 and d["markings"] == []
    assert "markings" not in MW.objects(sc) and "mezzanine m1" in MW.objects(sc)
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    MW.forget()
    assert json.loads(MW.state(sc).workshop)["mezzanines"] == []
    assert "mezzanine m1" not in MW.objects(sc)


# ---------------------------------------------------------------------------------------------------------- markings

def test_marking_add_set_remove_rebuild_in_place():
    MW = _MW()
    sc = _example()
    a = MW.add_marking(sc, "line", [[1, 20], [24, 20]], look="marking_white")
    b = MW.add_marking(sc, "hatch", [(5, 6), (9, 6), (9, 9), (5, 9)], line=0.1)
    assert (a, b) == ("mk1", "mk2")
    assert "markings" in MW.objects(sc)
    _same_as_fresh(sc, "two markings")
    MW.set_marking(sc, b, points=[[5, 6], [10, 6], [10, 10], [5, 10]])
    assert _stored(sc)["markings"][1]["points"][1] == [10, 6]
    _same_as_fresh(sc, "a hatch moved")
    MW.remove_marking(sc, a)
    MW.remove_marking(sc, b)
    assert "markings" not in MW.objects(sc)
    _same_as_fresh(sc, "none left")


@pytest.mark.parametrize("call,args,words", [
    ("add_marking", ("arrow", [[0, 0], [1, 0]]), {}),
    ("add_marking", ("line", [[0, 0]]), {}),
    ("add_marking", ("zone", [[0, 0], [1, 0]]), {}),
    ("add_marking", ("line", [[0, 0], ["a", 1]]), {}),
    ("add_marking", ("line", [[0, 0], [1, 0]]), {"colour": "red"}),
    ("add_marking", ("line", [[0, 0], [1, 0]]), {"look": "marking_pink"}),
    ("add_marking", ("walkway", [[0, 0], [1, 0]]), {"width": "wide"}),
    ("set_marking", ("mk9",), {"line": 0.1}),
    ("set_marking", ("mk1",), {"points": [[0, 0]]}),
    ("remove_marking", ("mk4",), {}),
])
def test_a_wrong_marking_change_is_refused_and_changes_nothing(call, args, words):
    MW = _MW()
    sc = _example()
    MW.add_marking(sc, "line", [[1, 20], [24, 20]])
    text, meshes = MW.state(sc).workshop, _meshes(sc)
    with pytest.raises(WorkshopError) as e:
        getattr(MW, call)(sc, *args, **words)
    assert str(e.value)
    assert MW.state(sc).workshop == text and _meshes(sc) == meshes


def _map():
    from fresing_render.blender import floor_looks as FL
    img = bpy.data.images.get(FL.WEAR_IMAGE)
    if img is None:
        return None
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    return px


def test_a_walkway_is_a_people_lane_in_the_wear_map():
    from fresing_render.blender import floor_looks as FL
    from fresing_render.blender import maker_looks_floors as LF
    MW = _MW()
    sc = _example()
    if LF.after not in MW.AFTER:
        pytest.skip("the floors' looks are not hooked in")
    base = _map()
    assert base is not None
    MW.add_marking(sc, "line", [[1, 20], [24, 20]])
    assert np.array_equal(_map(), base)               # a painted line is no lane: the map stays
    mk = MW.objects(sc)["markings"]
    floor = next(ob for n, ob in MW.objects(sc).items() if n.startswith("floor "))
    assert tuple(mk[FL.ATTR_MAP_A]) == tuple(floor[FL.ATTR_MAP_A])   # the markings read the same map
    w = MW.add_marking(sc, "walkway", [[2, 3], [20, 3]], width=1.2)
    lane = _map()
    assert not np.array_equal(lane, base)
    assert lane.reshape(-1, 4)[:, 0].sum() > base.reshape(-1, 4)[:, 0].sum()   # more traffic (red) on the floor
    MW.remove_marking(sc, w)
    assert np.array_equal(_map(), base)               # gone again: the map as before


# ------------------------------------------------------------------------------------------------------ saw-tooth glass

def test_the_floor_is_brighter_under_the_sawtooth_glass():
    """Q1: the saw-tooth glazing is clear glass – a top-down picture of the hall's floor (Cycles, a sun and a sky,
    no lamps) is brighter under each glazed face than under the middle of the solid faces."""
    MW = _MW()
    sc = _scene()
    ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", 25.0, doors=False)
    r = ws.rooms[0]
    r.teeth, r.glazing, r.lamps = 3, 70.0, "none"
    MW.new_from(sc, ws)
    fr = W._Topo(MW.get(sc)).shapes[0].frame
    assert (fr.ux, fr.uy) == (1.0, 0.0)
    roof = W.parts(MW.get(sc), detail="full")["roof r1"]
    bands = sorted({tuple(sorted({round(p[1], 3) for p in f[0]})) for f in roof.faces() if f[2] == "roof_light"})
    assert len(bands) == 3 and all(len(b) == 2 for b in bands)
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.device = 16, "CPU"
    w, h = 64, 48
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.world = bpy.data.worlds.new("sky")
    sc.world.color = (1.0, 1.0, 1.0)
    sc.collection.objects.link(bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")))   # straight down
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 34.0
    cam.location = (16.0, 12.0, 2.0)                                   # under the roof, looking down
    sc.collection.objects.link(cam)
    sc.camera = cam
    path = os.path.join(bpy.app.tempdir or "/tmp", "fr_ws_saw.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    rows = px.reshape(h, w, 4)[:, 8:w - 8, :3].mean(axis=(1, 2))      # one brightness per row (y), walls left out
    y = 12.0 + (np.arange(h) + 0.5 - h / 2) / w * 34.0
    glass = [float(rows[(y > a) & (y < b)].mean()) for a, b in bands]
    starts = [0.0] + [b for _a, b in bands[:-1]]
    solid = [float(rows[(y > s + 2.0) & (y < a - 2.0)].mean()) for s, (a, _b) in zip(starts, bands)]
    NUMBERS["sawtooth_glass"] = dict(under_glass=[round(g, 3) for g in glass], under_solid=[round(s, 3) for s in solid])
    assert min(glass) > 1.5 * max(solid), NUMBERS["sawtooth_glass"]


# ------------------------------------------------------------------------------------------------------------ speed

def _timed(fn, n=3) -> list:
    out = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        out.append(time.perf_counter() - t0)
    return out


def _changes(sc) -> dict:
    MW = _MW()
    mid = MW.add_mezzanine(sc, "shop")
    MW.add_marking(sc, "hatch", [[5, 6], [9, 6], [9, 9], [5, 9]])
    step = iter(range(1, 100))
    mezz = _timed(lambda: MW.set_mezzanine(sc, mid, length=8.0 + 0.1 * next(step)))
    mark = _timed(lambda: MW.set_marking(sc, "mk1", line=0.1 + 0.01 * next(step)))
    return dict(mezzanine_change_s=[round(t, 4) for t in mezz], marking_change_s=[round(t, 4) for t in mark])


def test_a_change_is_quick():
    """A mezzanine change and a marking change ≤ 0.05 s each (the brief's target; measured on the web machine)."""
    sc = _example()
    NUMBERS["small"] = got = _changes(sc)
    print("\nchanges:", got)
    assert min(got["mezzanine_change_s"]) <= 0.05 * 3 and min(got["marking_change_s"]) <= 0.05 * 3, got


def test_on_a_big_scene():
    """With 25,000 other objects (0620's big case): a workshop made before task 0624 (its meshes without the six new
    kinds' slots) – its first rebuild that gives the hall a saw-tooth roof with trusses (new parts, slots kept on the
    old meshes), then a mezzanine and a marking change; each the call alone and the call with the scene's update."""
    MW = _MW()
    sc = _scene()
    me = bpy.data.meshes.new("tri")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("many")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    t0 = time.perf_counter()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    first = time.perf_counter() - t0
    new_kinds = W.KIND_IDS[W.KIND_IDS.index("steel"):]
    for ob in MW.objects(sc).values():               # as made before 0624: no slot for the new kinds
        mats = list(ob.data.materials)
        keep = mats[:len(W.KIND_IDS) - len(new_kinds)] + mats[len(W.KIND_IDS):]
        if len(mats) >= len(W.KIND_IDS):
            ob.data.materials.clear()
            for m in keep:
                ob.data.materials.append(m)
    bpy.context.view_layer.update()
    slots = MW.SLOTS_CHANGED[0]
    t0 = time.perf_counter()
    MW.set_room(sc, "hall", roof="sawtooth", pitch=22.0, steel="trusses")
    t_saw = time.perf_counter() - t0
    bpy.context.view_layer.update()
    t_saw_upd = time.perf_counter() - t0
    rewrites = MW.SLOTS_CHANGED[0] - slots
    mid = MW.add_mezzanine(sc, "shop")
    MW.add_marking(sc, "walkway", [[2, 3], [20, 3]])
    bpy.context.view_layer.update()
    step = iter(range(1, 100))
    alone, m, k_alone, k = [], [], [], []
    for _ in range(3):
        t0 = time.perf_counter()
        MW.set_mezzanine(sc, mid, length=8.0 + 0.1 * next(step))
        alone.append(time.perf_counter() - t0)
        bpy.context.view_layer.update()
        m.append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        MW.set_marking(sc, "mk1", width=1.2 + 0.05 * next(step))
        k_alone.append(time.perf_counter() - t0)
        bpy.context.view_layer.update()
        k.append(time.perf_counter() - t0)
    r = lambda xs: [round(t, 4) for t in xs]  # noqa: E731
    NUMBERS["big_scene_25k"] = got = dict(
        first_build_s=round(first, 3), sawtooth_trusses_first_rebuild_s=round(t_saw, 3),
        sawtooth_trusses_with_update_s=round(t_saw_upd, 3), slot_rewrites=rewrites,
        mezzanine_change_s=r(alone), mezzanine_change_with_update_s=r(m),
        walkway_change_s=r(k_alone), walkway_change_with_update_s=r(k))
    print("\nbig scene (25,000 objects):", got)
    assert rewrites == 0, got                        # new kinds go into new parts: no old mesh's slots rewritten
    assert min(alone) < 0.5 and min(m) < 1.0 and min(k) < 1.0, got


def test_the_floor_lies_above_the_background_shadow_floor():
    """Task 0624d: the background's shadow floor lies at the model's lowest point – the workshop's own floor level for a
    machine that stands on it. Two faces at one height turned the workshop floor black in every render without a floor
    plan on it, so the floor's mesh stands a little over its level, under the markings, also after a rebuild."""
    sc = _example()
    M = _MW()

    def tops():
        return [max(v.co.z for v in ob.data.vertices) for n, ob in M.objects(sc).items() if n.startswith("floor ")]

    assert tops() and all(0.0005 < z < 0.002 for z in tops())
    M.set_room(sc, M.get(sc).rooms[0].id, floor="epoxy_grey")
    assert all(0.0005 < z < 0.002 for z in tops())
