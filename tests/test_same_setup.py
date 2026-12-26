"""Use this set-up on… (task 0769, 0757 gap 5): one winch / roller set up by hand, its set-up put onto the others that
are the same. Blender as a module (no window); the right-click menu and Ctrl+Z in a window: tools/ui_test_same_setup.py.
The model: tools/make_test_same_parts.py (4 same winches, one with another motor, 6 same rollers, one turned round)."""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, context_menu, copy, joints, logic, ops_copy,  # noqa: E402
                                    reimport, same_setup, workspaces)

DATA = os.path.join(os.path.dirname(__file__), "data")
SAME = os.path.join(DATA, "test_same_parts.step")
PATHS = os.path.join(DATA, "test_paths_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fresh(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


@pytest.fixture()
def deck():
    scene = _fresh(SAME)
    st = same_setup.set_up_test_model(scene)
    yield scene, st


def _asm(scene, name, instance):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name and o.get(build.PROP_INSTANCE) == instance)


def _part(scene, top, name):
    return next(o for o in logic.cached_tree(scene).descendants(top) if o.get(build.PROP_NAME) == name)


def _axis(j):
    bpy.context.view_layer.update()
    m = j.frame.matrix_world
    return m.translation.copy(), (m.to_3x3() @ Vector((0, 0, 1))).normalized()


def test_the_same_ones_are_found_and_the_odd_one_is_named(deck):
    scene, st = deck
    f = same_setup.find(scene, st["winch"])
    assert [d["label"] for d in f["same"]] == ["WINCH 2", "WINCH 3", "WINCH 4"]
    assert [n for n, _why in f["not_same"]] == ["WINCH 5"]
    assert "WINCH MOTOR" in f["not_same"][0][1]
    r = same_setup.find(scene, st["roller"])
    assert [d["label"] for d in r["same"]] == [f"ROLLER {k}" for k in range(2, 7)]
    assert not r["not_same"] and not r["busy"]
    # every part of the source has its own twin in each (no part used twice)
    for d in f["same"]:
        assert len(set(d["map"].values())) == len(d["map"])
    # a part alone: the same deck roller in every stand
    part = _part(scene, st["roller"], "DECK ROLLER")
    assert len(same_setup.find(scene, part)["same"]) == 5


def test_the_set_up_goes_on_where_each_one_stands(deck):
    scene, st = deck
    f = same_setup.find(scene, st["winch"])
    r = same_setup.apply(scene, st["winch"], [d["name"] for d in f["same"]])
    assert r["joints"] == 6 and not r["left"]
    for lab, deg in (("WINCH 2", 90.0), ("WINCH 3", 180.0), ("WINCH 4", 33.0)):
        top = _asm(scene, "WINCH.ASM", lab)
        drum, brake = joints.find(scene, f"Drum ({lab})"), joints.find(scene, f"Brake ({lab})")
        assert drum is not None and brake is not None
        assert [o.name for o in joints.members(drum)] == [_part(scene, top, "WINCH DRUM").name]
        assert [o.name for o in joints.members(brake)] == [_part(scene, top, "BRAKE LEVER").name]
        assert brake.follows == drum.name and math.isclose(brake.couple_ratio, 0.1, rel_tol=1e-5)
        assert brake.use_limits and math.isclose(brake.rot_max, math.radians(20.0), rel_tol=1e-5)
        at, ax = _axis(drum)
        t = top.matrix_world.translation
        a = math.radians(deg)
        assert (at - Vector((t.x, t.y, 0.6))).length < 1e-4
        assert (ax - Vector((math.cos(a), math.sin(a), 0.0))).length < 1e-4
        at, _ax = _axis(brake)
        want = Vector((t.x - 0.64 * math.cos(a) - 0.42 * math.sin(a), t.y - 0.64 * math.sin(a) + 0.42 * math.cos(a),
                       0.2))
        assert (at - want).length < 1e-4
    # turning one drum turns its own lever only
    lever4 = _part(scene, _asm(scene, "WINCH.ASM", "WINCH 4"), "BRAKE LEVER")
    lever2 = _part(scene, _asm(scene, "WINCH.ASM", "WINCH 2"), "BRAKE LEVER")
    before4, before2 = lever4.matrix_world.copy(), lever2.matrix_world.copy()
    joints.set_value(joints.find(scene, "Drum (WINCH 4)"), math.radians(90.0))
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    assert (lever4.matrix_world.translation - before4.translation).length > 1e-3
    assert (lever2.matrix_world.translation - before2.translation).length < 1e-6
    # a second look finds them set up
    again = same_setup.find(scene, st["winch"])
    assert not again["same"] and len(again["busy"]) == 3


def test_rollers_turn_with_the_same_cable_also_the_turned_one(deck):
    scene, st = deck
    f = same_setup.find(scene, st["roller"])
    r = same_setup.apply(scene, st["roller"], [d["name"] for d in f["same"]])
    assert r["joints"] == 5
    cable = joints.find(scene, st["cable"])
    spins = {}
    for k in range(1, 7):
        name = st["roller_joint"] if k == 1 else f"Roller (ROLLER {k})"
        j = joints.find(scene, name)
        assert j.follows == cable.name
        _at, ax = _axis(j)
        spins[k] = ax * j.couple_ratio                  # turn in the world per metre of cable
    for k in range(2, 7):
        assert (spins[k] - spins[1]).length < 1e-3, k   # ROLLER 4 stands turned round: its ratio is turned too
    assert joints.find(scene, "Roller (ROLLER 4)").couple_ratio < 0


def test_unticked_and_one_undo_step_through_the_button(deck):
    scene, st = deck
    bpy.ops.ed.undo_push(message="Ready")
    win = st["winch"]
    found = ops_copy.fill_same(bpy.context, win)
    assert [r.label for r in bpy.context.window_manager.fresing_same] == ["WINCH 2", "WINCH 3", "WINCH 4"]
    bpy.context.window_manager.fresing_same[1].use = False
    assert len(found["same"]) == 3
    assert bpy.ops.fresing.use_setup_on(source=win.name) == {"FINISHED"}
    names = {j.name for j in scene.fresing.joints}
    assert {"Drum (WINCH 2)", "Drum (WINCH 4)"} <= names and "Drum (WINCH 3)" not in names
    assert "Ctrl+Z" in scene.fresing.last_message


def test_nothing_set_up_says_so(deck):
    scene, _st = deck
    w2 = _asm(scene, "WINCH.ASM", "WINCH 2")
    with pytest.raises(RuntimeError, match="nothing to put on"):
        same_setup.apply(scene, w2, [_asm(scene, "WINCH.ASM", "WINCH 3").name])
    root = build.model_roots(scene)[0]
    assert "not the whole model" in same_setup.find(scene, root)["why"]


def test_the_right_click_offers_it_on_a_sub_assembly(deck):
    scene, st = deck
    assert "Use this set-up on…" in context_menu.ON_PART and "Use this set-up on…" in context_menu.CLIENT_DROPS
    drum = _part(scene, st["winch"], "WINCH DRUM")
    context_menu.pick(bpy.context, (drum, 0, (2.0, 2.0, 0.6), (0, 0, 1)))
    from test_keys_right_click import drawn
    assert "Use this set-up on…" in drawn(scene)[0]


def test_a_model_update_keeps_what_was_put_on(deck):
    scene, st = deck
    f = same_setup.find(scene, st["winch"])
    same_setup.apply(scene, st["winch"], [d["name"] for d in f["same"]])
    root = build.model_roots(scene)[0]
    before = {j.name: (tuple(round(v, 5) for v in _axis(j)[0]), [o.get(build.PROP_UID) for o in joints.members(j)])
              for j in scene.fresing.joints}
    reimport.update_model(bpy.context, root, root["fr_cache"])
    after = {j.name: (tuple(round(v, 5) for v in _axis(j)[0]), [o.get(build.PROP_UID) for o in joints.members(j)])
             for j in scene.fresing.joints}
    assert after == before


def test_copy_keeps_a_cable_roller_joint(deck):
    """0757 gap 5: Copy with joints dropped the joint of a roller that turns with a cable."""
    scene, st = deck
    roller = st["roller"]
    p = copy.paste(scene, [roller])
    names = {j.name for j in scene.fresing.joints}
    assert "Roller (2)" in names, (names, p["left"])
    j = joints.find(scene, "Roller (2)")
    assert joints.members(j) and not j.follows           # Copy's rule: a coupling outside the copy is said, not kept
    assert any("follows 'Deck cable'" in x for x in p["left"])


def test_a_cable_s_own_roller_joint_comes_along_with_a_copy():
    """A sheave joint the cable made (tagged fr_cable) on a copy of the sub-assembly it turns in, the cable left
    behind: before task 0769 it was dropped without a word."""
    from fresing_render.blender import paths
    scene = _fresh(PATHS)
    paths.set_up_test_model(scene)
    tagged = [j for j in scene.fresing.joints if j.motion is not None and j.motion.get("fr_cable")
              and joints.members(j)]
    assert tagged
    j = tagged[0]
    top = build.logical_parent(joints.members(j)[0])
    p = copy.plan(scene, [top])
    one = p["copies"][0]
    cable_comes = any(scene.fresing.cables[i].name == j.motion.get("fr_cable") for i in one["_cables"])
    assert cable_comes or j.name in one["_joints"]


def test_finding_is_quick_enough_on_many_parts(deck):
    scene, st = deck
    f = same_setup.find(scene, st["winch"])
    assert f["seconds"] < 0.5
    animation.clear_keys(scene)


# ---------------------------------------------------------------------------------------------------------------------
# task 0787: copies named by place, each its own ratio (0764's gap 5)
# ---------------------------------------------------------------------------------------------------------------------

def _carousel_spin_check(scene, j, centre):
    """The roller's surface where it touches the turntable moves with the turntable (per radian of the carousel)."""
    roll = joints.members(j)[0]
    bpy.context.view_layer.update()
    at, ax = _axis(j)
    co = [roll.matrix_world @ v.co for v in roll.data.vertices]
    t = [(p - at).dot(ax) for p in co]
    mid = at + ax * ((min(t) + max(t)) / 2.0)
    top = max(p.z for p in co)
    touch = Vector((mid.x, mid.y, top))
    table = Vector((0.0, 0.0, 1.0)).cross(touch - centre)       # the turntable's surface per radian
    roller = (ax * j.couple_ratio).cross(touch - mid)           # the roller's, per radian of the carousel
    return (table - roller).length, table.length


def test_supports_at_two_radii_get_each_their_own_ratio_and_a_place_name(deck):
    scene, st = deck
    f = same_setup.find(scene, st["support"])
    assert len(f["same"]) == 5 and not f["not_same"] and not f["busy"]
    # every one is called "SUPPORT.ASM": the window names each by its place
    assert {d["label"] for d in f["same"]} == {"SUPPORT.ASM"}
    shown = [same_setup._shown(d) for d in f["same"]]
    assert len(set(shown)) == 5 and all(" – " in s and "no. " in s for s in shown), shown
    assert f["source_place"] and f["source_place"] not in {d["place"] for d in f["same"]}
    r = same_setup.apply(scene, st["support"], [d["name"] for d in f["same"]])
    assert r["joints"] == 5 and not r["unsure"] and not r["left"]
    made = [j for j in scene.fresing.joints if j.follows == st["carousel"] and j.name != st["support_joint"]]
    assert len(made) == 5
    assert all(j.name.startswith("Support – ") and "(" not in j.name for j in made), [j.name for j in made]
    assert {j.name for j in made} == {f"Support – {d['place']}" for d in f["same"]}
    centre = Vector((30.0, 5.0, 0.0))
    ratios = {}
    for j in made + [joints.find(scene, st["support_joint"])]:
        off, speed = _carousel_spin_check(scene, j, centre)
        assert off < 1e-3 * speed, (j.name, j.couple_ratio, off, speed)
        ratios[j.name] = round(j.couple_ratio, 3)
    # three at 2 m (the source's ratio), three at 3.5 m – the one turned round turns the other way
    assert sorted(ratios.values()) == sorted([-16.667] * 3 + [-29.167] * 2 + [29.167])
    assert "SUPPORT.ASM – " in same_setup.summary(r)[0]


def test_a_ratio_that_cannot_be_worked_out_is_named(deck):
    scene, st = deck
    j = joints.find(scene, st["support_joint"])
    joints.set_follows(scene, j, st["carousel"], ratio=0.1)        # not a roller's ratio on that turntable
    f = same_setup.find(scene, st["support"])
    r = same_setup.apply(scene, st["support"], [d["name"] for d in f["same"]])
    made = {x.name: x.couple_ratio for x in scene.fresing.joints if x.follows == st["carousel"]
            and x.name != st["support_joint"]}
    assert all(math.isclose(abs(k), 0.1, rel_tol=1e-5) for k in made.values())
    # the two other ones at 2 m keep it quietly; the three at 3.5 m are named
    assert len(r["unsure"]) == 3 and set(r["unsure"]) <= set(made)
    assert any(line.startswith("Ratio not worked out") for line in same_setup.summary(r))


def test_places_number_from_the_model_s_origin_outwards(deck):
    scene, _st = deck
    tops = [_asm(scene, "ROLLER.ASM", f"ROLLER {k}") for k in (4, 1, 6, 2, 5, 3)]
    where = same_setup.places(tops)
    assert [where[_asm(scene, "ROLLER.ASM", f"ROLLER {k}").name] for k in range(1, 7)] == \
        [f"no. {k}" for k in range(1, 7)]
