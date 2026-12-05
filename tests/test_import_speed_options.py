"""Import speed options (task 0341) in the app: "One object per sub-assembly" and "Leave out parts hidden inside others".

Models: ``tests/data/test_crane_a.step`` / ``_b`` (made-up crane: three sub-assemblies under the model, bolts) and
``tests/data/test_sequence.step`` (two bearings and a spacer closed in a housing)."""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, faces, hidden_check, import_settings as IS, joints, logic, merged  # noqa: E402
from fresing_render.blender import ops_import  # noqa: E402
from fresing_render.core import import_options as IO  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
CRANE_B = os.path.join(HERE, "data", "test_crane_b.step")
SEQ = os.path.join(HERE, "data", "test_sequence.step")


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


def imported(path=CRANE, sc=None, **kw):
    sc = sc or fresh()
    IS.PENDING[IS.path_key(path)] = window(**kw)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def updated(sc, path, **kw):
    root = build.model_roots(sc)[0]
    IS.PENDING[IS.path_key(path)] = window(**kw)
    res = bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name)
    assert res == {"FINISHED"}, sc.fresing.last_message
    return sc


def parts(sc):
    return list(build.iter_parts(sc))


def group_counts(sc):
    return {g.name: g.count for g in sc.fresing.groups if g.count}


# ---- one object per sub-assembly ---------------------------------------------------------------------------------

def test_off_by_default_and_the_import_is_as_before():
    sc = imported()
    assert not any(merged.is_merged(o) for o in parts(sc))
    st = IS.settings(build.model_roots(sc)[0])
    assert not st.merge and not st.hidden and st.merge_level == 1


def test_each_sub_assembly_at_level_1_becomes_one_object_with_its_parts_as_looks():
    plain = imported()
    n_plain, groups_plain = len(parts(plain)), group_counts(plain)
    uids_plain = {build.unscoped(o[build.PROP_UID]) for o in parts(plain)}
    sc = imported(merge=True, merge_level=1)
    objs = parts(sc)
    big = [o for o in objs if merged.is_merged(o)]
    assert len(big) == 3 and len(objs) < n_plain
    assert sorted(o[build.PROP_NAME] for o in big) == ["BOOM.ASM", "HYDRAULIC CYLINDER.ASM", "TROLLEY.ASM"]
    # every part is still counted in its group, as in the plain import
    assert group_counts(sc) == groups_plain
    # every part's ID is still there: on its own object or in a merged object's records
    uids = {build.unscoped(o[build.PROP_UID]) for o in objs if not merged.is_merged(o)}
    uids |= {build.unscoped(u) for o in big for u in merged.member_uids(o)}
    assert uids == uids_plain
    for o in big:
        assert o[build.PROP_KIND] == "part" and o.type == "MESH"
        sets = faces.get_sets(o.data)
        assert sum(1 for st in sets if st["kind"] == merged.KIND) == o[merged.MERGED]
        # one material slot per group, each with its group's material
        groups = faces.groups_on(o)
        assert len(o.material_slots) == len(set(groups))
        mats = {s.material.name for s in o.material_slots}
        assert mats == {f"FR {g}" for g in groups}
        mi = np.empty(len(o.data.polygons), dtype=np.int32)
        o.data.polygons.foreach_get("material_index", mi)
        assert mi.max() < len(o.material_slots)
    st = IS.settings(build.model_roots(sc)[0])
    assert st.merge and st.merge_level == 1


def test_a_merged_object_keeps_the_parts_triangles_in_their_places():
    plain = imported()
    tris_plain = sum(len(o.data.polygons) for o in parts(plain))
    bpy.context.view_layer.update()
    lo_p, hi_p = build.world_bounds(parts(plain))
    sc = imported(merge=True, merge_level=1)
    bpy.context.view_layer.update()
    assert sum(len(o.data.polygons) for o in parts(sc)) == tris_plain
    lo, hi = build.world_bounds(parts(sc))
    assert np.allclose(lo, lo_p, atol=1e-5) and np.allclose(hi, hi_p, atol=1e-5)


def test_a_level_with_no_sub_assembly_merges_nothing():
    sc = imported(merge=True, merge_level=5)
    assert not any(merged.is_merged(o) for o in parts(sc))


def test_a_group_changed_in_3_looks_reaches_the_merged_parts():
    sc = imported(merge=True, merge_level=1)
    boom = next(o for o in parts(sc) if o[build.PROP_NAME] == "BOOM.ASM")
    name = faces.groups_on(boom)[0]
    g = sc.fresing.groups[name]
    g.material = "rubber_black"
    logic.refresh_group_materials(sc)
    assert any(s.material is not None and s.material.name == f"FR {name}" for s in boom.material_slots)
    assert boom in logic.parts_in_group(sc, name)


def test_sorting_again_puts_a_part_inside_a_merged_object_in_a_rule_s_group():
    sc = imported(merge=True, merge_level=1)
    s = sc.fresing
    rule = s.rules.add()
    rule.field, rule.op, rule.value, rule.target = "name", "contains", "PIN", "Test pins"
    s.rules.move(len(s.rules) - 1, 0)                     # first: it wins
    logic.apply_rules(sc)
    assert s.groups["Test pins"].count == 3              # BOOM.PIN, BOOM.LUFF.PIN (in the boom), PEDESTAL.LUFF.PIN
    boom = next(o for o in parts(sc) if o[build.PROP_NAME] == "BOOM.ASM")
    assert "Test pins" in faces.groups_on(boom)
    assert any(s_.material is not None and s_.material.name == "FR Test pins" for s_ in boom.material_slots)


def test_a_joint_on_a_merged_object_moves_it_whole():
    sc = imported(merge=True, merge_level=1)
    boom = next(o for o in parts(sc) if o[build.PROP_NAME] == "BOOM.ASM")
    bpy.context.view_layer.update()
    before = boom.matrix_world.translation.copy()
    j = joints.create(sc, "SLIDE", [boom], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Shift")
    joints.set_value(j, 0.1)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    assert abs((boom.matrix_world.translation - before).x - 0.1) < 1e-4


def test_model_update_switching_merge_on_and_off_keeps_parts_and_reports_no_missing_or_new():
    sc = imported()
    updated(sc, CRANE, merge=True, merge_level=1)
    s = sc.fresing
    assert len([o for o in parts(sc) if merged.is_merged(o)]) == 3
    assert not len(s.report_missing) and not len(s.report_new)
    assert any("now inside 3 objects" in n.text for n in s.report_notes)
    updated(sc, CRANE, merge=False)
    assert not any(merged.is_merged(o) for o in parts(sc))
    assert not len(s.report_missing) and not len(s.report_new)
    assert any("came out of the merged sub-assemblies" in n.text for n in s.report_notes)
    assert len(parts(sc)) == len(parts(imported()))


def test_a_joint_on_a_merged_object_goes_to_its_sub_assembly_when_the_switch_goes_off():
    sc = imported(merge=True, merge_level=1)
    boom = next(o for o in parts(sc) if o[build.PROP_NAME] == "BOOM.ASM")
    joints.create(sc, "SLIDE", [boom], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Shift")
    updated(sc, CRANE, merge=False)
    j = sc.fresing.joints["Shift"]
    assert joints.is_valid(j)
    assert [m.get(build.PROP_NAME) for m in joints.members(j)] == ["BOOM.ASM"]
    assert joints.members(j)[0].get(build.PROP_KIND) == "assembly"


def test_a_new_revision_of_a_merged_model_matches_each_object_as_one_part():
    sc = imported(merge=True, merge_level=1)
    updated(sc, CRANE_B, merge=True, merge_level=1)
    s = sc.fresing
    assert len([o for o in parts(sc) if merged.is_merged(o)]) == 3
    assert all(not t.text.endswith(".ASM") for t in s.report_missing)
    assert all(not t.text.endswith(".ASM") for t in s.report_new)


def test_identical_sub_assemblies_share_one_merged_mesh():
    """Two copies of one sub-assembly (same parts at the same places) share their mesh, as copies of a part do."""
    plan = build.MergePlan(4)
    nodes = [{"uid": "A#1", "name": "A", "kind": "assembly", "parent": -1, "matrix": None},
             {"uid": "A#1/S#1", "name": "S", "kind": "assembly", "parent": 0, "matrix": None},
             {"uid": "A#1/S#1/P#1", "name": "P", "kind": "part", "parent": 1, "mesh": 0, "matrix": None},
             {"uid": "A#1/S#2", "name": "S", "kind": "assembly", "parent": 0, "matrix": [[1, 0, 0, 1], [0, 1, 0, 0],
                                                                                        [0, 0, 1, 0], [0, 0, 0, 1]]},
             {"uid": "A#1/S#2/P#1", "name": "P", "kind": "part", "parent": 3, "mesh": 0, "matrix": None}]
    plan = build.merge_plan(nodes, 1, 1)
    assert sorted(plan.members) == [1, 3] and plan.members[1] == [2] and plan.members[3] == [4]


def test_the_choices_are_kept_with_the_model_and_by_use_these_next_time():
    sc = imported(merge=True, merge_level=2, hidden=True)
    old = IS.stored_dict(build.model_roots(sc)[0])
    assert old["merge"] and old["merge_level"] == 2 and old["hidden"]
    assert IS.stored_leave(build.model_roots(sc)[0]).get("hidden") is True
    saved = IO.clean_saved({"merge": True, "merge_level": 3, "hidden": True})
    assert saved["merge"] and saved["merge_level"] == 3 and saved["hidden"]
    assert IO.clean_saved({})["merge"] is False and IO.clean_saved({})["hidden"] is False


# ---- parts hidden inside others ----------------------------------------------------------------------------------

def test_parts_closed_in_a_housing_are_left_out_and_reported():
    plain = imported(SEQ)
    n_plain = len(parts(plain))
    sc = imported(SEQ, hidden=True)
    names = sorted(o[build.PROP_NAME] for o in parts(sc))
    assert len(names) == n_plain - 3
    assert "SPACER" not in names and not any(n.startswith("BEARING") for n in names)
    texts = [ln.text for ln in sc.fresing.report_left]
    assert any("3 parts hidden inside other parts" in t for t in texts), texts
    root = build.model_roots(sc)[0]
    info = IS.tree_of(root["fr_cache"])
    assert info.get(hidden_check.CHECKED) and info["stats"]["parts_hidden"] == 3


def test_a_model_update_with_the_switch_off_brings_them_back():
    sc = imported(SEQ, hidden=True)
    n = len(parts(sc))
    updated(sc, SEQ, hidden=False)
    assert len(parts(sc)) == n + 3
    assert {t.text for t in sc.fresing.report_new} >= {"SPACER"}


def test_the_check_with_rays_keeps_a_candidate_a_view_reaches(tmp_path):
    """A candidate of the grid that is NOT closed in (a box open on one side): the rays keep it."""
    import shutil
    sc = imported(SEQ, hidden=True)
    src = build.model_roots(sc)[0]["fr_cache"]
    dst = tmp_path / "copy"
    shutil.copytree(src, dst)
    info = json.loads((dst / "tree.json").read_text(encoding="utf-8"))
    outer = next(n["uid"] for n in info["nodes"] if n["kind"] == "part" and n["name"] not in ("SPACER",)
                 and not n["name"].startswith("BEARING"))
    info["left_out"] = [r for r in info["left_out"] if r.get("reason") != "hidden"]
    info.pop(hidden_check.CHECKED, None)
    info["hidden_candidates"] = info.get("hidden_candidates", []) + [outer]
    (dst / "tree.json").write_text(json.dumps(info), encoding="utf-8")
    got = hidden_check.confirm(str(dst))
    assert got["candidates"] == 4 and got["hidden"] == 3
    again = hidden_check.confirm(str(dst))                    # checked once: stored
    assert again == {}
