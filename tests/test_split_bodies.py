"""Task 0760: Split into its bodies / One part again in the app (Blender as a Python module).

Model: ``tests/data/test_bodies_a.step`` / ``_b.step`` (tools/make_test_bodies.py) – an invented supplier's unit sent
as ONE part "SUPPLIER UNIT" of 11 bodies (BASE, COLUMN, ARM, a motor and a sensor without names, CYL BARREL, CYL ROD,
four bolts "ISO 4017 - M10 x 30") and a loose fin, twice, on a FRAME. Revision B: one bolt less, a GUARD and an
unnamed bracket more."""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (bodies, build, cylinders, decals, faces, import_settings as IS, joints,  # noqa: E402
                                    logic, ops_bodies, ops_import)
from fresing_render.core import bodies as CB  # noqa: E402

HERE = os.path.dirname(__file__)
A = os.path.join(HERE, "data", "test_bodies_a.step")
B = os.path.join(HERE, "data", "test_bodies_b.step")
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
UNIT = "SUPPLIER UNIT"


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    return bpy.context.scene


def window(**kw):
    data = IS.defaults()
    data.update({"picked": [], "paint_look_changed": False})
    data.update(kw)
    data["leave"] = IS.leave_of(data)
    return data


def imported(path=A, **kw):
    sc = fresh()
    IS.PENDING[IS.path_key(path)] = window(**kw)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def updated(sc, path, **kw):
    root = build.model_roots(sc)[0]
    IS.PENDING[IS.path_key(path)] = window(**kw)
    res = bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name)
    assert res == {"FINISHED"}, sc.fresing.last_message
    return sc


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def parts(sc):
    return list(build.iter_parts(sc))


def named(sc, name, copy=0):
    """The ``copy``-th (by x) part or split sub-assembly called ``name`` (its name in the file)."""
    found = [o for o in sc.objects if o.get(build.PROP_NAME) == name and o.get(build.PROP_KIND) in build.MODEL_KINDS]
    found.sort(key=lambda o: o.matrix_world.translation.x + (bounds(o)[0].x if o.type == "MESH" else 0.0))
    return found[copy]


def splits(sc):
    return sorted((o for o in sc.objects if bodies.is_split(o)), key=lambda o: o.matrix_world.translation.x)


def kids(ob):
    return sorted((o.get(build.PROP_NAME) for o in bodies.body_parts(ob, logic.Tree(bpy.context.scene))))


def bounds(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return (Vector([min(p[k] for p in pts) for k in range(3)]), Vector([max(p[k] for p in pts) for k in range(3)]))


def world_box(objs):
    lo = Vector([min(bounds(o)[0][k] for o in objs) for k in range(3)])
    hi = Vector([max(bounds(o)[1][k] for o in objs) for k in range(3)])
    return lo, hi


def cad_face_at(ob, point, normal):
    """The CAD face of ``ob``'s mesh whose middle lies nearest ``point`` (its own coordinates) and faces ``normal``."""
    me = ob.data
    starts = faces.face_starts(me)
    n = len(me.polygons)
    cen = np.empty(n * 3)
    nor = np.empty(n * 3)
    me.polygons.foreach_get("center", cen)
    me.polygons.foreach_get("normal", nor)
    cen, nor = cen.reshape(-1, 3), nor.reshape(-1, 3)
    best, best_d = -1, None
    for f in range(len(starts) - 1):
        a, b = int(starts[f]), int(starts[f + 1])
        if b <= a or np.dot(nor[a:b].mean(axis=0), normal) < 0.9:
            continue
        d = float(np.linalg.norm(cen[a:b].mean(axis=0) - np.asarray(point)))
        if best_d is None or d < best_d:
            best, best_d = f, d
    return best


ARM_TOP = (0.24, 0.08, 0.244)        # (part coordinates, m) on the arm's top face
COLUMN_SIDE = (0.17, 0.08, 0.12)     # on the column's +x side


# ---- the import ---------------------------------------------------------------------------------------------------

def test_off_is_the_import_as_before():
    sc = imported()
    unit = [o for o in parts(sc) if o.get(build.PROP_NAME) == UNIT]
    assert len(unit) == 2 and not splits(sc)
    assert all(bodies.body_count(o) == 12 for o in unit)          # the right-click knows it has 12 bodies
    assert not any(o.get(bodies.SPLIT) or o.data.get(build.BODY_FACES) is not None for o in parts(sc))
    assert len(parts(sc)) == 3                                       # two units and the frame, as the file has them


def test_off_changes_nothing_on_a_model_of_single_bodies():
    sc = imported(CRANE)
    before = sorted((o.get(build.PROP_UID), len(o.data.polygons)) for o in parts(sc))
    sc = imported(CRANE, split=True)
    assert sorted((o.get(build.PROP_UID), len(o.data.polygons)) for o in parts(sc)) == before
    assert not splits(sc)


def test_the_tick_splits_every_copy_in_its_place():
    plain = imported()
    boxes = [world_box([o]) for o in sorted((o for o in parts(plain) if o.get(build.PROP_NAME) == UNIT),
                                            key=lambda o: bounds(o)[0].x)]
    sc = imported(split=True)
    a = splits(sc)
    assert len(a) == 2 and all(o.get(build.PROP_KIND) == "assembly" and o.get(bodies.SPLIT) == 12 for o in a)
    tree = logic.Tree(sc)
    for ob, (lo, hi) in zip(a, boxes):
        ks = bodies.body_parts(ob, tree)
        assert len(ks) == 12
        lo2, hi2 = world_box(ks)
        assert (lo2 - lo).length < 1e-4 and (hi2 - hi).length < 1e-4   # the bodies sit where the part sat
    assert kids(a[0]) == kids(a[1])
    assert "CYL BARREL" in kids(a[0]) and f"{UNIT} surfaces" in kids(a[0])
    st = IS.settings(build.model_roots(sc)[0])
    assert st.split is True and IS.stored_dict(build.model_roots(sc)[0])["split"] is True


def test_bolts_among_the_bodies_are_sorted_as_bolts():
    sc = imported(split=True)
    bolts = [o for o in parts(sc) if o.get(build.PROP_NAME) == "ISO 4017 - M10 x 30"]
    assert len(bolts) == 8
    groups = {o.get("fr_group") for o in bolts}
    assert len(groups) == 1 and "fastener" in next(iter(groups)).lower()


def test_each_body_keeps_its_colour_and_the_painted_face():
    sc = imported(split=True)
    col = named(sc, "COLUMN")
    assert col.get(build.PROP_COLOR) == "#DD7100"
    base = named(sc, "BASE")
    assert any(st.get("kind") == "cad" for st in faces.get_sets(base.data))   # the red top face stays red


# ---- the right-click and the way back -------------------------------------------------------------------------------

def _set_up_work(sc):
    """A joint on the unit, a painted face, a decal and a label on it – all before the split."""
    unit = named(sc, UNIT)
    joints.create(sc, "SLIDE", [unit], Vector((0, 0, 0)), Vector((0, 1, 0)), name="Unit slide")
    f = cad_face_at(unit, COLUMN_SIDE, (1, 0, 0))
    assert f >= 0
    faces.paint(unit, [f], "Painted by hand")
    top = cad_face_at(unit, ARM_TOP, (0, 0, 1))
    decals.add(unit, top, ARM_TOP, (0, 0, 1), "TEXT", text="LOGO")
    c = sc.fresing.callouts.add()
    c.part, c.local = unit, (0.33, 0.08, 0.27)                       # on the motor
    c.name = "Motor label"
    update()
    return unit


def test_split_into_its_bodies_keeps_the_work():
    sc = imported()
    unit = _set_up_work(sc)
    assert bodies.why_not(unit) == ""
    assert bodies.losses(sc, unit, True) == []
    assert bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=unit.name) == {"FINISHED"}
    s = sc.fresing
    assert len(splits(sc)) == 2                                      # every copy splits
    assert not len(s.report_new) and not len(s.report_missing)
    j = s.joints["Unit slide"]
    assert joints.is_valid(j)
    m = joints.members(j)
    assert len(m) == 1 and bodies.is_split(m[0])                     # the joint is on the sub-assembly
    column = named(sc, "COLUMN")
    assert any(st.get("kind") == "hand" for st in faces.get_sets(column.data))      # the painted face on its body
    assert "Painted by hand" in faces.groups_on(column)
    arm = named(sc, "ARM")
    items = list(arm.data.fresing_decals)
    assert [d.text for d in items] == ["LOGO"] and not items[0].lost  # the decal on the body under it
    assert sc.fresing.callouts["Motor label"].part.get(build.PROP_NAME) == f"{UNIT} body 1"   # the motor
    assert "split into 12 parts" in sc.fresing.last_message


def test_one_part_again_puts_it_back_and_names_what_is_lost_first():
    sc = imported()
    unit = _set_up_work(sc)
    bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=unit.name)
    arm = named(sc, "ARM")
    joints.create(sc, "ROTATE", [arm], Vector((0.15, 0.08, 0.232)), Vector((0, 1, 0)), name="Arm lift")
    a = splits(sc)[0]
    lost = bodies.losses(sc, a, False)
    assert lost == ["Arm lift (ARM)"]                                 # named before OK
    assert any("Arm lift" in t for t in ops_bodies._join_lines(bpy.context, a))
    assert bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=arm.name) == {"FINISHED"}
    s = sc.fresing
    assert not splits(sc) and not len(s.report_new) and not len(s.report_missing)
    unit = named(sc, UNIT)
    assert unit.get(build.PROP_KIND) == "part" and unit.type == "MESH"
    assert joints.is_valid(s.joints["Unit slide"]) and "Arm lift" not in s.joints
    assert "Painted by hand" in faces.groups_on(unit)
    assert [d.text for d in unit.data.fresing_decals] == ["LOGO"] and not unit.data.fresing_decals[0].lost
    assert s.callouts["Motor label"].part == unit


def test_hidden_stays_hidden_and_a_copy_model_splits_alike():
    sc = imported()
    unit = named(sc, UNIT, 1)
    logic.set_hidden(unit, True)
    bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=unit.name)
    a = splits(sc)
    tree = logic.Tree(sc)
    hidden = [(logic.is_hidden(o), all(k.hide_viewport and k.hide_render for k in bodies.body_parts(o, tree)))
              for o in a]
    assert sorted(hidden) == [(False, False), (True, True)]          # the hidden copy's bodies are hidden


def test_a_part_of_one_body_or_a_merged_one_says_why_not():
    sc = imported()
    frame = named(sc, "FRAME")
    assert "one body" in bodies.why_not(frame)
    assert bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=frame.name) == {"CANCELLED"}
    unit = named(sc, UNIT)
    unit["fr_merged"] = True
    assert "merged" in bodies.why_not(unit)


def test_more_than_the_limit_asks_with_the_number_first(monkeypatch):
    sc = imported()
    unit = named(sc, UNIT)
    monkeypatch.setattr(CB, "LIMIT", 5)
    lines = ops_bodies._split_lines(bpy.context, unit)
    # 11 solids and the loose fin: the fin always stays one part, so 6 solids (not 7) go into "small pieces"
    assert lines[0].startswith(f"{UNIT} has 11 bodies. The 5 biggest become parts of their own, the 6 smallest"), lines
    assert bodies.parts_made(unit) == (7, 6)


# ---- a model update -----------------------------------------------------------------------------------------------

def test_a_new_revision_finds_the_same_bodies_again():
    sc = imported(split=True)
    arm, motor = named(sc, "ARM"), named(sc, f"{UNIT} body 1")
    assert motor.dimensions.z > 0.059                                # the motor (60 mm high)
    joints.create(sc, "ROTATE", [arm], Vector((0.15, 0.08, 0.232)), Vector((0, 1, 0)), name="Arm lift")
    joints.create(sc, "SLIDE", [motor], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Motor slide")
    barrel, rod, column = named(sc, "CYL BARREL"), named(sc, "CYL ROD"), named(sc, "COLUMN")
    u = Vector((115.0, 0.0, 120.0)).normalized()
    pin_b = Vector((0.185, 0.08, 0.100))
    pin_r = pin_b + u * 0.166
    cyl, _notes = cylinders.create(sc, [barrel], [rod], (pin_b, Vector((0, 1, 0)), column),
                                   (pin_r, Vector((0, 1, 0)), arm), name="Lift cylinder")
    update()
    updated(sc, B, split=True)
    s = sc.fresing
    new = sorted(t.text for t in s.report_new)
    missing = sorted(t.text for t in s.report_missing)
    assert new == ["GUARD", "GUARD", f"{UNIT} body 2", f"{UNIT} body 2"]        # the bracket: a made name
    assert missing == ["ISO 4017 - M10 x 30", "ISO 4017 - M10 x 30"]            # one bolt in each copy
    for name in ("Arm lift", "Motor slide"):
        assert joints.is_valid(s.joints[name]), name
    assert [o.get(build.PROP_NAME) for o in joints.members(s.joints["Arm lift"])] == ["ARM"]
    motor = joints.members(s.joints["Motor slide"])[0]
    assert motor.dimensions.z > 0.059                                # still the motor, though it is "body 1" again
    assert "Lift cylinder" in [c.name for c in s.cylinders]


def test_the_choice_by_hand_stays_through_an_update_and_a_save(tmp_path):
    sc = imported()
    bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=named(sc, UNIT).name)
    root = build.model_roots(sc)[0]
    assert json.loads(IS.settings(root).split_names) == {UNIT: True}
    updated(sc, B)                                                   # the window's tick off: the hand's choice stays
    assert len(splits(sc)) == 2
    path = str(tmp_path / "split.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    a = splits(sc)
    assert len(a) == 2 and "GUARD" in kids(a[0])
    assert bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=a[0].name) == {"FINISHED"}
    assert not splits(sc)
    root = build.model_roots(sc)[0]
    assert not IS.settings(root).split_names                         # the same as the import's tick: no own choice


# ---- found by the independent tester (task 0760) -------------------------------------------------------------------

def test_a_milling_bit_or_workpiece_is_named_first_and_the_split_works():
    from fresing_render.blender import machining
    sc = imported()
    machining.set_workpiece(sc, named(sc, UNIT))
    machining.add_bit(sc, named(sc, "FRAME"))
    lines = ops_bodies._split_lines(bpy.context, named(sc, UNIT))
    assert any("Milling: it is the workpiece" in ln for ln in lines), lines
    assert bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=named(sc, UNIT).name) == {"FINISHED"}, \
        sc.fresing.last_message                      # was: "failed ('NoneType' object has no attribute 'get')"
    assert len(splits(sc)) == 2 and machining.workpiece(sc) is None
    assert any("pick one of its bodies again" in t.text for t in sc.fresing.report_notes)


def test_a_weld_on_the_part_is_named_before_the_split():
    from fresing_render.blender import welds
    sc = imported()
    welds.make(sc, named(sc, UNIT), [], named(sc, "FRAME"), [], whole=True)
    lines = ops_bodies._split_lines(bpy.context, named(sc, UNIT))
    assert any("the weld on SUPPLIER UNIT" in ln for ln in lines), lines


def test_one_part_again_names_what_hangs_on_a_body_of_any_copy():
    from fresing_render.blender import states
    sc = imported(split=True)
    arm2 = named(sc, "ARM", copy=1)                  # the SECOND copy's arm
    joints.create(sc, "ROTATE", [arm2], Vector((0.63, 0.08, 0.232)), Vector((0, 1, 0)), name="Arm 2 lift")
    motor = named(sc, f"{UNIT} body 1")
    from mathutils import Matrix
    motor.matrix_basis = Matrix.Translation((0, 0, 0.05)) @ motor.matrix_basis
    update()
    states.save_pose(sc, "Motor up")
    states.reset_pose(sc)
    a = sc.fresing.animations.add()
    a.name = "Film"
    b = a.blocks.add()
    b.kind = "CAMERA"
    b.aim_uid = motor[build.PROP_UID]
    for asm in splits(sc):                           # from either copy
        got = bodies.losses(sc, asm, False)
        assert any(g.startswith("Arm 2 lift (ARM)") for g in got), got
        assert any('Pose "Motor up"' in g for g in got) and any("Camera step" in g for g in got), got


def test_a_removed_body_does_not_hand_its_joint_to_a_new_one_and_a_renamed_part_stays_split():
    """Revision C: the part renamed "… MK2", the unnamed motor gone, an unnamed bracket new. Bodies are placed by
    their middle (every body has the sub-assembly's origin), so the motor's joint is not handed to the bracket."""
    C = os.path.join(HERE, "data", "test_bodies_c.step")
    sc = imported()
    assert bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=named(sc, UNIT).name) == {"FINISHED"}   # by hand
    joints.create(sc, "SLIDE", [named(sc, f"{UNIT} body 1")], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Motor")
    joints.create(sc, "ROTATE", [named(sc, "ARM")], Vector((0.15, 0.08, 0.232)), Vector((0, 1, 0)), name="Arm")
    joints.create(sc, "SLIDE", [splits(sc)[0]], Vector((0, 0, 0)), Vector((0, 1, 0)), name="Unit")
    updated(sc, C)
    s = sc.fresing
    assert sorted(o.get(build.PROP_NAME) for o in splits(sc)) == [f"{UNIT} MK2"] * 2     # still split, new name
    assert s.joints.get("Motor") is None                                                # gone with the motor
    arm = s.joints.get("Arm")
    assert arm is not None and [o.get(build.PROP_NAME) for o in joints.members(arm)] == ["ARM"]
    unit = s.joints.get("Unit")
    assert unit is not None and [o.get(build.PROP_NAME) for o in joints.members(unit)] == [f"{UNIT} MK2"]
    assert sorted(t.text for t in s.report_new) == [f"{UNIT} MK2 body 1"] * 2           # the bracket
    assert any("is now called SUPPLIER UNIT MK2" in t.text for t in s.report_notes)
