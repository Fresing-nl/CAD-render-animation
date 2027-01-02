"""1044b – a crane and carrier in one STEP. Work through the same buttons as the picker."""

SECS = 36      # until a run has recorded it (task 1022)
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from test_deck_cranes import new, registered  # noqa: E402,F401
from fresing_render.blender import build, cable_lift, joints, lifting, print_model  # noqa: E402


def model():
    scene = new(os.path.join(os.path.dirname(__file__), "data", "test_print_crane.step"))
    return scene, {o.get(build.PROP_NAME): o for o in scene.objects}


def test_one_hook_identifies_the_chain(tmp_path):
    from types import SimpleNamespace
    from test_paths_panel import Layout
    from fresing_render.blender import ui_lifting
    scene, parts = model()
    errors = []
    ui_lifting.FRESING_PT_lifting.draw(SimpleNamespace(layout=Layout(errors, [])), bpy.context)
    assert not errors
    print_model.set_up_test_model(scene)
    assert bpy.ops.fresing.crane_from_hook(hook=parts["HOOK"].name, library=str(tmp_path)) == {"FINISHED"}
    c = cable_lift.crane_at(scene, parts["HOOK"])
    assert c.in_ship and c.root == build.model_root_of(parts["HOOK"])
    assert not lifting.charts_of(c)
    from fresing_render.blender import lifting_path
    rows = lifting_path.live_rows(scene, c, force=True)
    from fresing_render.core import lifting as checks
    assert any(row.id == "C5" and row.status == checks.NOT_CHECKED for row in rows), rows
    assert lifting.rig_of(c).role["second"] == "Boom bend"
    assert not cable_lift.lifting_root(scene, parts["CRAWLER FRAME"])
    for role, value in (("luff", 0.4), ("knuckle", -0.5), ("hoist", 0.5)):
        j = next(j for j in lifting.own_joints(scene, c) if j.role == role)
        joints.set_value(j, value)
        bpy.context.view_layer.update()
        assert np.linalg.norm(lifting.hook_world(scene, c) - lifting._hook_block_world(scene, c)) < 0.0001


def test_folding_groups_make_their_hook_and_rope(tmp_path):
    scene, parts = model()
    groups = ["HOUSE.ASM", "LOWER BOOM.ASM", "UPPER BOOM.ASM", "HOOK.ASM"]
    assert bpy.ops.fresing.crane_fold(groups="|".join(parts[n].name for n in groups),
                                     rope=parts["HOOK ROPE"].name, library=str(tmp_path)) == {"FINISHED"}
    c = cable_lift.crane_at(scene, parts["HOOK"])
    assert len(c.rope_objects)
    assert {"slew", "luff", "knuckle", "hoist", "swing"} <= {j.role for j in lifting.own_joints(scene, c)}


def test_wrong_rope_creates_nothing(tmp_path):
    scene, parts = model()
    groups = ["HOUSE.ASM", "LOWER BOOM.ASM", "UPPER BOOM.ASM", "HOOK.ASM"]
    assert bpy.ops.fresing.crane_fold(groups="|".join(parts[n].name for n in groups),
                                     rope=parts["CRAWLER FRAME"].name, library=str(tmp_path)) == {"CANCELLED"}
    assert not scene.fresing.joints and not list(tmp_path.iterdir())


def test_carry_from_pick_to_release():
    import test_lifting_rigging as T
    from fresing_render.blender import animation, lifting_landing, lifting_path as LP, lifting_rig as RG
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    part = lifting.load_parts(ld)[0]
    target = lifting.above_load(sc, ld) + np.array([3., -5., 0.])
    target[2] = 0.
    count = len(sc.fresing.poses)
    pick = dict(hook=LP._hook_part(sc, c).name, part=part.name)
    before = lifting.values(sc, c)
    assert bpy.ops.fresing.crane_carry(**pick, place=(500, 300, 0)) == {"CANCELLED"}
    assert lifting.values(sc, c) == pytest.approx(before) and ld.rig_state == "NONE"
    assert len(sc.fresing.poses) == count
    assert bpy.ops.fresing.crane_carry(**pick, place=target) == {"FINISHED"}
    assert len(sc.fresing.poses) == count + 2
    assert [p.name.split()[0] for p in list(sc.fresing.poses)[-2:]] == ["Pickup", "Release"]
    animation.bake(sc, LP.path_anim(sc))
    for f in (sc.frame_start, sc.frame_end):
        sc.frame_set(f)
        assert lifting_landing.standing(ld)
        assert abs(RG.ground_gap(sc, ld, pose=RG.rest_matrix(ld))["gap"]) < 0.005


def test_carry_a_single_part_without_preparing_a_load():
    import test_lifting_rigging as T
    from fresing_render.blender import lifting_path as LP
    sc = T._new()
    c = T._crane(sc)
    part = next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "SKID FRAME")
    lo, hi = build.world_bounds([part])
    point = (lo + hi) / 2
    point[2] = hi[2]
    pick = dict(hook=LP._hook_part(sc, c).name, part=part.name, point=point)
    assert bpy.ops.fresing.crane_carry(**pick, place=(500, 300, 0)) == {"CANCELLED"}
    assert not lifting.plan(sc).loads
    assert bpy.ops.fresing.crane_carry(**pick, place=(point[0] + 3, point[1] - 5, 0)) == {"FINISHED"}
    assert lifting.active_load(sc).rig_state == "HUNG"
    assert LP.path_anim(sc).blocks[0].lift_ground


def test_carry_with_the_models_own_hook(tmp_path):
    from fresing_render.blender import lifting_path as LP
    sc, parts = model()
    print_model.set_up_test_model(sc)
    assert bpy.ops.fresing.crane_from_hook(hook=parts["HOOK"].name, library=str(tmp_path)) == {"FINISHED"}
    root = lifting.import_model(bpy.context, os.path.join(os.path.dirname(__file__), "data", "test_loads.step"), "draft")
    root.location.x = 11.
    lifting._update()
    part = next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "SKID FRAME")
    lo, hi = build.world_bounds([part])
    point = (lo + hi) / 2
    point[2] = hi[2]
    pick = dict(hook=parts["HOOK"].name, part=part.name, point=point)
    assert bpy.ops.fresing.crane_carry(**pick, place=(9., 6., 0.)) == {"FINISHED"}
    assert LP.path_anim(sc).blocks[0].lift_ground
    roles = [joints.find(sc, b.joint).role for b in LP.path_anim(sc).blocks]
    assert roles[:3] == ["hoist", "hoist", "slew"]
    assert roles[-2:] == ["hoist", "hoist"]
    from fresing_render.blender import animation, lifting_rope
    crane = cable_lift.crane_at(sc, parts["HOOK"])
    assert lifting_rope.is_reeved(crane)
    assert parts["HOOK ROPE"].get(build.PROP_EXCLUDED)
    animation.bake(sc, LP.path_anim(sc))
    travel = []
    for frame in range(sc.frame_start, sc.frame_end+1, 10):
        sc.frame_set(frame)
        travel.append(lifting_rope.drum_angle(sc, crane))
        if frame % 50 == sc.frame_start % 50:
            line = lifting_rope.evaluated_points(sc, crane)
            assert np.linalg.norm(line[-1, :2] - line[-2, :2]) < .001
    assert np.ptp(travel) > 1.
    animation.clear_keys(sc)
    assert lifting_rope.is_reeved(crane)
    lifting_rope.unreeve(sc, crane)
    assert not parts["HOOK ROPE"].get(build.PROP_EXCLUDED)


@pytest.mark.parametrize("button", ["cable", "carry"])
def test_a_hook_offer_waits_for_enter(tmp_path, monkeypatch, button):
    from types import SimpleNamespace
    from fresing_render.blender import ops_cable_lift, quick_crane
    sc, parts = model()
    print_model.set_up_test_model(sc)
    monkeypatch.setattr(lifting, "user_folder", lambda make=False: str(tmp_path))
    cls = (ops_cable_lift.FRESING_OT_cable_lift if button == "cable"
           else quick_crane.FRESING_OT_crane_carry)
    messages = []
    count = 2 if button == "cable" else 0
    pick = SimpleNamespace(_clicks=[None] * count, next=False, _status=lambda ctx, text, **kw: messages.append(text),
                           _next_prompt=lambda ctx: "Next pick")
    cls._click(pick, bpy.context, parts["CRAWLER FRAME"], 0, (0, 0, 0), (0, 0, 1))
    assert "belongs to no crane" in messages[-1]
    assert not pick._pending
    for take in (False, True):
        cls._click(pick, bpy.context, parts["HOOK"], 0, (0, 0, 0), (0, 0, 1))
        assert "Boom bend" in messages[-1] and "Enter" in messages[-1]
        assert not lifting.plan(sc).cranes
        if not take:
            cls._take_back(pick)
            assert not pick._pending and len(pick._clicks) == count
        else:
            assert cls._enter(pick, bpy.context) == {"RUNNING_MODAL"}
    assert len(pick._clicks) == count + 1 and len(lifting.plan(sc).cranes) == 1


def test_carry_box_reuses_the_chosen_load_and_its_mass():
    import test_lifting_rigging as T
    from fresing_render.blender import lifting_path as LP
    sc = T._new(None)
    crane = T._crane(sc)
    ld = T._box_load(sc, 1.5, (2.6, 1.8, 1.7))
    pick = dict(hook=LP._hook_part(sc, crane).name, part=ld.box.name, point=(6., 0., 1.7))
    assert bpy.ops.fresing.crane_carry(**pick, place=(500, 300, 0)) == {"CANCELLED"}
    assert len(lifting.plan(sc).loads) == 1 and not ld.points and ld.rig_state == "NONE"
    assert bpy.ops.fresing.crane_carry(**pick, place=(8., -4., 0.)) == {"FINISHED"}
    assert len(lifting.plan(sc).loads) == 1 and lifting.active_load(sc) == ld
    assert ld.mass_t == 1.5 and len(ld.points) == 1 and ld.rig_state == "HUNG"


def test_box_picks_only_the_load_it_belongs_to():
    import test_lifting_rigging as T
    sc = T._new(None)
    for x in (4., 9.):
        lifting.new_box(sc, (1., 1., 1.), 1., location=(x, 0., 0.))
    one, two = lifting.plan(sc).loads
    assert lifting.load_of_object(sc, two.box) == two
    assert lifting.load_of_object(sc, one.box) == one


def test_box_counts_for_the_load_pick_only(monkeypatch):
    from types import SimpleNamespace
    import test_lifting_rigging as T
    from fresing_render.blender import hover, ops_lifting_rig, quick_crane
    sc = T._new(None)
    ld = T._box_load(sc, 1., (2., 1., 1.))
    dg = bpy.context.evaluated_depsgraph_get()
    ray = (sc, dg, (6.3, 0., 3.), (0., 0., -1.))
    picker = SimpleNamespace(_clicks=[])
    carry = quick_crane.FRESING_OT_crane_carry._also_point
    rig = ops_lifting_rig.FRESING_OT_lifting_point_add._also_point
    monkeypatch.setattr(hover, "_region_ray", lambda context, event: (None, *ray[2:]))

    def click(ob):
        return carry(picker, ob)

    assert hover.pick(bpy.context, None, also=click) is None
    picker._clicks.append(None)
    ld.name = "Pump case"
    preview = hover.look_point(*ray, also=click)
    assert preview.part == ld.box.name and preview.text == ld.name
    ob, face, location, _normal = hover.pick(bpy.context, None, also=click)
    assert ob == ld.box and face >= 0 and location.z == pytest.approx(1.)
    picker._clicks.append(None)
    assert hover.pick(bpy.context, None, also=click) is None
    picker._mine = {ld.box.name}
    assert rig(picker, ld.box)
    picker._mine.clear()
    assert not rig(picker, ld.box)
