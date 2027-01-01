"""Task 0857g: a swashplate set up from five clicks on ``test_swashplate.step`` (four blades, three cylinders, a pin in a slot).
What is measured is read from the parts' own places (``loops_examples.test_swash_errors``), never from the app's markers."""

import math
import os
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, ball_pick, build, copy, cylinders, joints, logic, loops,  # noqa: E402
                                    loops_examples, part_rows, remove, review_motions, swashplate as SW, ui_setup)

MODEL = os.path.join(os.path.dirname(__file__), "data", "test_swashplate.step")
OPS = bpy.ops.fresing


def fresh(path=MODEL):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    assert OPS.import_step(filepath=path, quality="normal") == {"FINISHED"}
    return bpy.context.scene


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    sc = fresh()
    SW.example(sc)
    path = str(tmp_path_factory.mktemp("swash") / "swash.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


@pytest.fixture()
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made)
    update()
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def N(sc, name):
    return ball_pick._named(sc, name)


def at(ob):
    update()
    return np.array(logic.world(ob))


def kinds(d):
    return [(r["k"], r["use"]) for r in d["rows"]]


def test_all_is_found_and_ticked(scene):
    item = SW.active(scene)
    d = SW.made(item)
    assert kinds(d) == [("BALL", True)] + [("LEG", True)] * 3 + [("LINK", True)] * 4 + [("SCISSOR", True), ("PIN", True)]
    assert not any(r["why"] for r in d["rows"]) and not d["notes"]
    names = {SW._uid(o): o.name for o in scene.objects}
    assert [names[r["blade"][0]] for r in d["rows"] if r["k"] == "LINK"] == [f"BLADE.{k}.ASM" for k in range(1, 5)]
    js = SW.joints_of(scene, item)
    assert [k for k in js if not loops.is_worked(js[k])] == list(SW.S.KEYS) and len(js) == 12
    assert joints.is_motor(js["rotor"]) and SW.problem(scene, item) == ""


def test_200_places_with_the_rotor_turning(scene):
    item = SW.active(scene)
    rnd, worst, turned = random.Random(857), 0.0, []
    for _ in range(200):
        item.height, item.rotor = rnd.uniform(-0.05, 0.05), rnd.uniform(-7, 7)
        item.tilt_x, item.tilt_y = rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3)
        bpy.context.view_layer.update()
        got = loops_examples.test_swash_errors(scene)
        worst = max(worst, got["worst"])
        turned.append(np.ptp(got["blades"]))
        m, name = SW.margin(scene, item)
        assert m > -2 * SW.S.TOL, (name, m)
    assert worst < 0.01 and max(turned) > 40
    said = SW.blade_angles(scene, item)
    assert np.allclose(np.abs(np.degrees(said)), np.abs(got["blades"]), atol=0.01)


def test_the_sliders_do_what_their_names_say(scene):
    item = SW.active(scene)
    ring = N(scene, "SWASH.FIXED RING")
    item.height = 0.02
    assert min(SW.blade_angles(scene, item)) > 0.05 and np.ptp(SW.blade_angles(scene, item)) < 1e-3
    item.height = 0.0
    item.tilt_y = 0.1                                                  # the front (+X) goes down
    assert at(ring)[2, 0] == pytest.approx(-math.sin(0.1), abs=1e-3)
    item.tilt_y, item.tilt_x = 0.0, 0.1                                # the right side (-Y) goes down
    assert at(ring)[2, 1] == pytest.approx(math.sin(0.1), abs=1e-3)
    OPS.swash_start()
    assert all(abs(v) < 1e-9 for v in SW.values(scene, item).values())


def test_a_slider_stops_where_the_first_one_ends_and_says_which(scene):
    item = SW.active(scene)
    item.height = 1.0
    update()
    assert 0.03 < item.height < 0.09 and SW.state_words(scene, item)[0].startswith("Stops here: '")
    top = item.height
    item.height = 1.0                                                  # dragged on: the same place, the same words
    assert item.height == pytest.approx(top, abs=1e-5) and SW.state_words(scene, item)[0].startswith("Stops here: '")
    item.height = 0.0
    assert SW.state_words(scene, item)[0].startswith("Nearest to its end: '")
    update()
    c = next(c for c in SW.rods_of(scene, item) if not c.one_part)
    c.full_stroke = cylinders.length_now(c) - c.closed_length + 0.01     # a stroke typed later counts at once
    item.height = 0.05
    assert item.height < 0.0102 and f"'{c.name}' is at the end of its stroke" in SW.state_words(scene, item)[0]
    item.tilt_x = 0.2
    before = item.tilt_x
    item.rotor = 2.0
    assert item.rotor == pytest.approx(2.0) and item.tilt_x == pytest.approx(before)    # a tilt that stands lets the rotor turn


def test_the_film_is_closed(scene):
    """(That its parts never meet: ``test_tour_clash*.py``, every frame of this film.)"""
    SW.take_off(scene, SW.active(scene))
    a = SW.set_up_test(scene)
    info = animation.bake(scene, a)
    assert not info["warnings"], info["warnings"]
    worst = 0.0
    for f in range(1, scene.frame_end + 1, 7):
        scene.frame_set(f)
        update()
        worst = max(worst, loops_examples.test_swash_errors(scene)["worst"])
    assert worst < 0.01


def test_a_pose_brings_the_sliders_back(scene):
    """… at once, and as a step between two poses."""
    from fresing_render.blender import states
    item, s = SW.active(scene), scene.fresing
    item.height, item.tilt_x, item.tilt_y, item.rotor = 0.02, 0.1, -0.08, 0.7
    p = s.poses.add()
    p.name = "Up"
    states.capture_pose(scene, p)
    SW.back_to_start(scene, item)
    states.apply_pose_data(scene, p)
    assert item.height == pytest.approx(0.02, abs=1e-5) and item.tilt_x == pytest.approx(0.1, abs=1e-5)
    assert item.tilt_y == pytest.approx(-0.08, abs=1e-5) and item.rotor == pytest.approx(0.7, abs=1e-5)
    update()
    assert loops_examples.test_swash_errors(scene)["worst"] < 0.01
    SW.back_to_start(scene, item)
    a = s.animations.add()
    a.name, a.fps = "To the pose", "25"
    b = a.blocks.add()
    b.kind, b.pose, b.duration = "POSE", "Up", 1.0
    info = animation.bake(scene, a)
    assert not info["warnings"], info["warnings"]
    for f in (1, 9, 17, scene.frame_end):
        scene.frame_set(f)
        update()
        assert loops_examples.test_swash_errors(scene)["worst"] < 0.01
    assert joints.get_value(SW.joints_of(scene, item)["height"]) == pytest.approx(0.02, abs=1e-5)


def test_review_moves_it_no_further_than_it_reaches(scene):
    names = {j.name for j in SW.joints_of(scene, SW.active(scene)).values()}
    seen = 0
    for st in review_motions.steps(scene):
        if st.get("name") in names:
            seen += 1
            assert not [c["says"] for c in review_motions.checks(scene, st) if c["level"] == "problem"]
    assert seen >= 4


def test_set_up_again_keeps_names_and_values(scene):
    item = SW.active(scene)
    item.height, item.tilt_x = 0.02, 0.05
    joints.find(scene, SW.joints_of(scene, item)["rotor"].name).name = "Main rotor"
    n = len(scene.fresing.cylinders), len(scene.fresing.loops), len(scene.fresing.joints)
    item.front = "+Y"
    assert SW.is_stale(item) and "Set it up again" in SW.problem(scene, item)
    assert OPS.swash_make() == {"FINISHED"}
    item = SW.active(scene)
    assert not SW.problem(scene, item) and SW.joints_of(scene, item)["rotor"].name == "Main rotor"
    assert item.height == pytest.approx(0.02, abs=1e-6) and item.tilt_x == pytest.approx(0.05, abs=1e-6)
    assert n == (len(scene.fresing.cylinders), len(scene.fresing.loops), len(scene.fresing.joints))
    update()
    assert loops_examples.test_swash_errors(scene)["worst"] < 0.01


def test_remove_takes_its_own_things_and_nothing_else(scene):
    item = SW.active(scene)
    s = scene.fresing
    rest = {o.name: at(o) for o in build.iter_parts(scene)}
    other = joints.create(scene, "SLIDE", [N(scene, "HOUSING.ASM")], (0, 0, 0), (0, 0, 1), name="Mine")
    assert other is not None
    item.height, item.tilt_x, item.rotor = 0.02, 0.1, 1.0
    assert OPS.swash_remove() == {"FINISHED"}
    assert [j.name for j in s.joints] == ["Mine"]
    assert not len(s.cylinders) and not len(s.loops) and not len(s.swashplates)
    assert max(np.abs(at(scene.objects[n]) - M).max() for n, M in rest.items()) < 3e-6


def test_a_part_taken_out_takes_the_set_up_along(scene):
    remove.remove(scene, [N(scene, "BLADE.3.ASM")])
    s = scene.fresing
    assert not len(s.swashplates) and not len(s.loops) and not any(SW.TAG in j.motion for j in s.joints)


def test_a_copy_is_a_swashplate_of_its_own(scene):
    old = build.model_roots(scene)[0]
    copy.paste(scene, [old])
    its = list(SW.swashplates(scene))
    assert len(its) == 2 and its[0].uid != its[1].uid and not any(SW.problem(scene, i) for i in its)
    was = at(N(scene, "BLADE.1"))
    new = its[1]
    new.height, new.tilt_x, new.rotor = 0.02, 0.1, 1.0
    assert new.tilt_x == pytest.approx(0.1, abs=1e-6)
    assert np.abs(at(N(scene, "BLADE.1")) - was).max() < 1e-6
    root = next(r for r in build.model_roots(scene) if r != old)
    assert loops_examples.test_swash_errors(scene, root)["worst"] < 0.01


def test_only_a_blade_copied_leaves_the_sliders_behind(scene):
    n = len(scene.fresing.joints)
    p = copy.paste(scene, [N(scene, "BLADE.1.ASM")])
    assert len(SW.swashplates(scene)) == 1 and len(scene.fresing.joints) == n and "Swashplate 'Swashplate'" in str(p["left"])


def test_found_again_from_one_of_its_parts(scene):
    assert ("swashplates", 0) in [p.path[-1] for p in part_rows.places_of(scene, N(scene, "BLADE.2"))]
    assert N(scene, "PITCH LINK.1") in part_rows.parts_of(scene, "swashplates", SW.active(scene), 0)["main"]


# ------------------------------------------------------------------------------------------------------ the window

def test_the_pages_and_the_buttons():
    sc = fresh()
    checks = lambda: [bool(f(bpy.context)) for f in ui_setup.CHECKS["SWASHPLATE"]]                   # noqa: E731
    assert OPS.swash_setup(new=True) == {"FINISHED"} and sc.fresing.setup_kind == "SWASHPLATE"
    assert not OPS.swash_make.poll() and checks() == [False] * 3
    for k in SW.PICKS:
        assert OPS.swash_pick(what=k, names=N(sc, SW.TEST[k]).name) == {"FINISHED"}
    assert checks() == [True, True, False]
    with pytest.raises(RuntimeError, match="already"):
        OPS.swash_pick(what="mast", names=N(sc, "HOUSING").name)
    item = SW.active(sc)
    links = [i for i, r in enumerate(SW.draft(item)["rows"]) if r["k"] == "LINK"]
    for i in links[1:]:
        OPS.swash_use(index=i, on=False)
    assert not checks()[1] and OPS.swash_find() == {"FINISHED"} and not checks()[1]                   # ticks taken off stay off
    with pytest.raises(RuntimeError, match="Only one blade"):
        OPS.swash_make()
    for n in (2, 3, 4):
        assert OPS.swash_add(names=N(sc, f"PITCH LINK.{n}").name) == {"FINISHED"}
    with pytest.raises(RuntimeError, match="cannot be one of its links"):
        OPS.swash_add(names=N(sc, "HOUSING").name)
    assert OPS.swash_make() == {"FINISHED"} and checks() == [True] * 3
    with pytest.raises(RuntimeError, match="is set up already"):
        OPS.swash_pick(what="mast", names=N(sc, "ROTOR.HUB").name)
    assert not SW.problem(sc, SW.active(sc))


def test_what_is_refused_changes_nothing():
    sc = fresh()
    joints.create(sc, "ROTATE", [N(sc, "BLADE.2.ASM")], (0, 0, .9), (0, 1, 0), name="Mine")
    item = None
    for k in SW.PICKS:
        item = SW.pick(sc, item, k, [N(sc, SW.TEST[k])])
    with pytest.raises(RuntimeError, match="moves with the joint 'Mine'"):
        SW.set_up(sc, item)
    assert [j.name for j in sc.fresing.joints] == ["Mine"] and not len(sc.fresing.cylinders) and not SW.is_made(item)
    joints.remove(sc, joints.find(sc, "Mine"))
    item = SW.active(sc)
    real = loops.rebuild_from_specs
    loops.rebuild_from_specs = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no"))              # it fails half-way
    try:
        with pytest.raises(RuntimeError, match="could not be set up: no"):
            SW.set_up(sc, item)
    finally:
        loops.rebuild_from_specs = real
    s = sc.fresing
    assert not len(s.joints) and not len(s.cylinders) and not len(s.loops) and not SW.is_made(SW.active(sc))
    assert not SW.problem(sc, SW.set_up(sc, SW.active(sc)))
