"""Task 0390 (bug hunt 0380 rows 12, 13): a model update keeps the model's names and says which parts changed shape.

Row 12: the new revision was built while the old model was still there, so every object got Blender's ".001" name
("TEST.CRANE.001", "BOOM.001"); the next update gave clean names again. Now each new object takes its old part's name
once the old model is gone, and everything that points at parts (joints, looks, poses, saved scenes, welds) still
finds its part.
Row 13: an update with parts whose shape changed said "N parts kept, 0 new, 0 missing" and nothing more. Now one line
names them ("1 part changed shape: BLOCK – its work is kept") and Select changed parts selects them – also a part
whose size and triangle count stayed (a handrail's posts moved), never a part whose colour alone changed.
"""
import math
import os
import re

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, logic, ops_import, reimport, states  # noqa: E402

HERE = os.path.join(os.path.dirname(__file__), "data")
CRANE_A = os.path.join(HERE, "test_crane_a.step")
CRANE_B = os.path.join(HERE, "test_crane_b.step")
WELDMENT = os.path.join(HERE, "test_weldment.step")
WELDMENT_B = os.path.join(HERE, "test_weldment_b.step")
SUFFIX = re.compile(r"\.\d{3}$")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def load(tmp_path, path):
    ops_import.use_cache_root(str(tmp_path / "cache"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def update_to(sc, path):
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name) == {"FINISHED"}
    bpy.context.view_layer.update()


def by_uid(sc):
    return {o.get(build.PROP_UID): o.name for o in sc.objects if o.get(build.PROP_UID)}


def named(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def changed_notes(sc):
    return [n for n in sc.fresing.report_notes if n.uid.startswith(reimport.CHANGED)]


# ---------------------------------------------------------------------------
# row 12: names
# ---------------------------------------------------------------------------

def test_update_keeps_the_names_and_the_work(tmp_path):
    sc = load(tmp_path, CRANE_A)
    names_a = sorted(o.name for o in sc.objects)
    before = by_uid(sc)
    j = joints.create(sc, "ROTATE", [named(sc, "BOOM.ASM")], Vector((0.5, 1.5, 2.4)), Vector((0, 0, 1)),
                      name="Slew")
    joints.set_value(j, math.radians(20))
    logic.set_hidden(named(sc, "COVER"), True)
    named(sc, "BOOM")["fr_group_manual"] = "Boom"
    states.save_pose(sc, "Work")
    states.save_shot(sc, "Shot")
    update_to(sc, CRANE_B)

    root = build.model_roots(sc)[0]
    assert root.name == "TEST.CRANE"                                 # was "TEST.CRANE.001"
    assert named(sc, "BOOM").name == "BOOM"                          # was "BOOM.001"
    after = by_uid(sc)
    # every part kept has its old part's name (a repeated bolt its own number); the new one its CAD name
    assert sorted(set(after.values()) - set(before.values())) == ["BOOM.LAMP"]
    assert len(set(before.values()) - set(after.values())) == 1     # the missing bolt
    # what points at parts still finds them
    j = joints.find(sc, "Slew")
    assert j is not None and joints.is_valid(j)
    assert [m.name for m in joints.members(j)] == ["BOOM.ASM"]
    assert math.degrees(joints.get_value(j)) == pytest.approx(20, abs=1e-6)
    assert logic.is_hidden(named(sc, "COVER"))
    assert named(sc, "BOOM").get("fr_group_manual") == "Boom"
    joints.set_value(j, 0.0)
    assert states.apply_pose(sc, "Work")
    assert math.degrees(joints.get_value(j)) == pytest.approx(20, abs=1e-6)
    assert "Shot" in [s.name for s in sc.fresing.shots]

    update_to(sc, CRANE_A)                                           # and back: the names of the first import
    assert sorted(o.name for o in sc.objects if o.get(build.PROP_UID)) == \
        sorted(n for n in names_a if bpy.data.objects[n].get(build.PROP_UID))


def test_welds_find_their_parts_after_the_update(tmp_path):
    from fresing_render.blender import welds
    sc = load(tmp_path, WELDMENT)
    names = by_uid(sc)
    welds.set_up_test_model(sc)
    update_to(sc, WELDMENT_B)
    after = by_uid(sc)
    assert set(after.values()) <= set(names.values()) | {o.get(build.PROP_NAME) for o in sc.objects}
    held = [it for it in welds.items(sc) if not it.lost]
    assert held
    for it in held:
        for part in (it.part_a, it.part_b):
            if part is not None:
                assert part.name in sc.objects and not SUFFIX.search(part.name)


# ---------------------------------------------------------------------------
# row 13: what changed shape
# ---------------------------------------------------------------------------

def _write_model(path, block_h=20.0, bracket=(0.5, 0.5, 0.5)):
    """BLOCK (100 x 50 x block_h mm), PIN, BRACKET (its colour)."""
    from fresing_render.demo_model import geom as G
    root = G.Asm("TEST.CHANGED")
    root.add(G.Part("BLOCK", G.box(0, 0, 0, 100, 50, block_h), (0.8, 0.2, 0.2)), instance="BLOCK:1")
    root.add(G.Part("PIN", G.cyl(10, 40), (0.3, 0.3, 0.3)), G.T(200, 0, 0), instance="PIN:1")
    root.add(G.Part("BRACKET", G.box(0, 0, 0, 30, 30, 30), bracket), G.T(300, 300, 0), instance="BRACKET:1")
    G.write_step(root, str(path))
    return str(path)


@pytest.mark.parametrize("full", [False, True])
def test_report_names_the_parts_that_changed_shape(full, tmp_path, monkeypatch):
    from fresing_render.importer import runner
    if full:
        monkeypatch.setenv(runner.FULL_ENV, "1")
    else:
        monkeypatch.delenv(runner.FULL_ENV, raising=False)
    a = _write_model(tmp_path / "a.step")
    b = _write_model(tmp_path / "b.step", block_h=20.1, bracket=(0.1, 0.2, 0.9))   # a face 0.1 mm up; a colour
    sc = load(tmp_path, a)
    update_to(sc, b)
    s = sc.fresing
    assert s.report_title.endswith("3 parts kept, 0 new, 0 missing")
    lines = changed_notes(sc)
    assert [n.text for n in lines] == ["1 part changed shape: BLOCK – its work is kept"]     # not the BRACKET
    for ob in sc.objects:
        ob.select_set(False)
    assert bpy.ops.fresing.report_select_changed() == {"FINISHED"}
    assert [o.get(build.PROP_NAME) for o in bpy.context.selected_objects] == ["BLOCK"]
    update_to(sc, b)                                                 # the same file again: nothing changed
    assert changed_notes(sc) == []


def _suffixed(n):
    """n parts as an update leaves them (task 0428): the old model held the names, so the new objects are ".001";
    the old objects are gone. Returns [(new object, wanted name)]."""
    import time
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("part")
    names = [f"BOLT M8x{k % 90 + 10} ISO 4017:{k}" for k in range(n)]
    old = [bpy.data.objects.new(nm, me) for nm in names]
    new = [bpy.data.objects.new(nm, me) for nm in names]
    bpy.data.batch_remove(old)
    assert all(SUFFIX.search(o.name) for o in new)
    return list(zip(new, names)), time.perf_counter


def test_take_names_keeps_a_name_another_object_holds():
    wanted, _clock = _suffixed(3)
    (a, na), (b, nb), (c, _nc) = wanted
    bpy.data.objects.new(na, None)                       # a part of another model holds A's name: A keeps its ".001"
    keep_b = b.name
    # B wants a name twice (the second is skipped), C wants the name B leaves behind (it may take it)
    n = reimport._take_names([(a, na), (b, nb), (c, nb), (c, keep_b)])
    assert SUFFIX.search(a.name) and b.name == nb and c.name == keep_b and n == 2


def test_take_names_costs_what_blender_s_own_renames_cost():
    """Task 0428 (hunt 10 row 10): 0390's renames searched every name with ``bpy.data.objects.get`` (a walk through
    the list): 11,000 names took 7.9 s and four times the names sixteen times the time. Now they cost about what
    Blender's own renames cost (which grow with the number of objects too); the old way at 8,000 names was ~8 x."""
    wanted, clock = _suffixed(8000)
    t = clock()
    for ob, name in wanted:                              # Blender's own work: the bare renames, nothing looked up
        ob.rename(name, mode="NEVER")
    bare = clock() - t
    wanted, clock = _suffixed(8000)
    t = clock()
    n = reimport._take_names(wanted)
    took = clock() - t
    assert n == 8000 and all(ob.name == name for ob, name in wanted)
    assert took < 2.0 * bare + 0.1, f"8,000 names took {took:.2f} s, Blender's bare renames {bare:.2f} s"


def test_changed_line_folds_long_lists():
    names = [f"PL12 STIFFENER S{k:03d}" for k in range(14)]
    line = reimport.changed_line(names)
    assert line.startswith("14 parts changed shape: PL12 STIFFENER S000, ")
    assert "S005 … and 8 more – their work is kept" in line and "S006" not in line


def _mesh(name, points):
    me = bpy.data.meshes.new(name)
    me.from_pydata(points, [], [(0, 1, 2), (1, 3, 2)])
    ob = bpy.data.objects.new(name, me)
    return {"ob": ob, "kind": "part", "shape": reimport._shape(ob)}


def test_same_size_other_points_is_changed_same_points_in_another_order_is_not():
    """A handrail whose posts moved keeps its size and triangle count (0380 row 13: 4 of the 14 parts)."""
    quad = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)]
    old = _mesh("RAIL old", quad)
    moved = _mesh("RAIL moved", [(0, 0, 0), (0.7, 0.2, 0), (0, 1, 0), (1, 1, 0)])    # a point moved inside the box
    shuffled = _mesh("RAIL shuffled", [quad[3], quad[2], quad[1], quad[0]])
    assert old["shape"] == moved["shape"] == shuffled["shape"]
    pairs = [(old, moved), (dict(old), shuffled), (dict(old), dict(old))]
    assert [name for name, _uid in reimport.changed_parts(pairs)] == ["RAIL moved"]
