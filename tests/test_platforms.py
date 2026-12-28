"""Task 0857e: platforms on cylinders on the test model (tools/make_test_platforms.py): a gangway on six cylinders and a table
on three, on a boat. The balls are measured between the parts themselves (``ball_pick.test_errors``), never between the app's
markers."""

import os
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, ball_pick, build, copy, cylinders, joints, logic,  # noqa: E402
                                    platforms as PL, remove, review_motions, same_setup, vessel_motion)

DATA = os.path.join(os.path.dirname(__file__), "data")
MODEL_A, MODEL_B = (os.path.join(DATA, f"test_platforms_{r}.step") for r in "ab")
ON = 0.01                     # mm: every ball in its socket


def fresh(path=MODEL_A):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    assert bpy.ops.fresing.import_step(filepath=path, quality="normal") == {"FINISHED"}
    return bpy.context.scene


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    sc = fresh()
    PL.example(sc)
    PL.example(sc, "TABLE.BASE", "TABLE", "Table")
    path = str(tmp_path_factory.mktemp("platforms") / "platforms.blend")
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


def two(sc):
    return list(PL.platforms(sc))[:2]


def worst(sc):
    update()
    got = ball_pick.test_errors(sc)
    assert len(got) >= 9
    return max(got.values())


def at(ob):
    update()
    return np.array(logic.world(ob))


def rough_sea(sc):
    s = sc.fresing
    s.background, s.sea_state = "SEA", "ROUGH"
    s.vessel.heading, s.vessel.enabled = "BEAM", True
    vessel_motion.sync(sc)
    update()


# ------------------------------------------------------------------------------------------------------- found and made

def test_six_and_three_are_found_with_all_that_belongs_to_them(scene):
    gang, table = two(scene)
    d, t = PL.made(gang), PL.made(table)
    assert [g["name"] for g in d["legs"]] == [f"LEG.{k}" for k in range(1, 7)]
    assert all(g["use"] and not g["why"] and g["low"] for g in d["legs"] + t["legs"])
    assert len(d["legs"][1]["b"]) + len(d["legs"][1]["r"]) == 3                   # the hose fitting goes with its half
    assert [len(g["s"]) for g in t["legs"]] == [0, 0, 1]                          # the third is telescopic
    assert [o.name for o in PL.moved_objs(scene, gang)] == ["PLATFORM.ASM"]       # with its gangway
    assert set(PL.joints_of(scene, gang)) == set(PL.P.KEYS)
    assert set(PL.joints_of(scene, table)) == {"height", "tilt_x", "tilt_y"}
    assert PL.problem(scene, gang) == PL.problem(scene, table) == ""


def test_every_pose_keeps_every_ball_in_its_socket(scene):
    gang, table = two(scene)
    rnd = random.Random(3)
    most = 0.0
    for _ in range(12):
        for item, keys in ((gang, PL.P.KEYS), (table, ("height", "tilt_x", "tilt_y"))):
            for k in keys:
                setattr(item, k, rnd.uniform(-0.25, 0.25))
        most = max(most, worst(scene))
        for item in (gang, table):
            m, name = PL.margin(scene, item)
            assert m > -2 * PL.P.TOL, (name, m)                                  # never past a stroke
    assert most < ON


def test_a_slider_stops_at_the_last_place_all_reach_and_says_which(scene):
    gang, _table = two(scene)
    gang.height = 5.0
    update()
    assert 0.5 < gang.height < 1.0 and abs(PL.margin(scene, gang)[0]) < 1e-3
    text, bad = PL.state_words(scene, gang)
    assert text.startswith("Stops here: 'LEG.") and not bad
    gang.height = 0.0
    assert PL.state_words(scene, gang)[0].startswith("Nearest to its end:")
    gang.turn = 0.2
    PL.back_to_start(scene, gang)
    assert all(abs(v) < 1e-9 for v in PL.values(scene, gang).values())


def test_a_hair_past_the_end_is_the_stop_not_a_problem(scene, monkeypatch):
    """A slider stops up to TOL past the end; on Windows the rounding put it a hair further: "0 mm past the end of its stroke"."""
    table = two(scene)[1]
    table.tilt_x = 1.4
    update()
    for m in (-PL.P.TOL, -1.2 * PL.P.TOL, -2 * PL.P.TOL):
        monkeypatch.setattr(PL, "margin", lambda _s, _i, m=m: (m, "TRI.2"))
        text, bad = PL.state_words(scene, table)
        assert text.startswith("Stops here") and not bad, (m, text)
    monkeypatch.setattr(PL, "margin", lambda _s, _i: (-0.005, "TRI.2"))
    assert PL.state_words(scene, table) == ("'TRI.2' is 5 mm past the end of its stroke", True)


def test_a_stroke_typed_later_counts_at_once(scene):
    gang, _table = two(scene)
    c = cylinders.find(scene, "LEG.4")
    gang.height = 0.05
    update()
    c.full_stroke = cylinders.length_now(c) - c.closed_length + 0.02
    gang.height = 0.6
    assert 0.05 <= gang.height < 0.12 and "'LEG.4'" in PL.state_words(scene, gang)[0]


# ---------------------------------------------------------------------------------------------------------- at sea

def test_kept_still_in_a_rough_sea(scene):
    gang, table = two(scene)
    gang.still = True
    rough_sea(scene)
    plat, hull = N(scene, "PLATFORM.ASM"), N(scene, "HULL")
    places, ship, most = [], [], 0.0
    for f in range(1, 402, 40):
        scene.frame_set(f)
        most = max(most, worst(scene))
        places.append(at(plat))
        ship.append(at(hull)[:3, 3])
    assert np.ptp(ship, axis=0).max() > 0.3                                       # the ship does move
    assert np.ptp(places, axis=0).max() < 2e-5                                    # it does not
    assert most < ON


def test_how_well_leaves_its_share_of_the_motion(scene):
    gang, _table = two(scene)
    rough_sea(scene)
    plat = N(scene, "PLATFORM.ASM")

    def rise():
        z = []
        for f in range(1, 300, 25):
            scene.frame_set(f)
            z.append(at(plat)[2, 3])
        return np.ptp(z)
    free = rise()
    gang.still, gang.good = True, 80
    some = rise()
    assert worst(scene) < ON
    gang.good = 100
    assert rise() < 2e-5 and some == pytest.approx(0.2 * free, rel=0.15)
    gang.still = False
    assert rise() == pytest.approx(free, rel=1e-3)


def test_the_built_film_says_which_cylinder_when_and_how_much(scene):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = fresh()
    a = PL.set_up_test(sc)
    info = animation.bake(sc, a)
    assert not info["warnings"], info["warnings"]
    got = PL.test_check(sc, 13)
    assert got["ball"] < ON and got["still"] < 0.05 and got["ship"] > 300
    gang, _t = two(sc)
    assert PL.film_words(gang)[1].startswith("All cylinders reach through the film")
    leg5 = cylinders.find(sc, "LEG.5")
    leg5.full_stroke = 0.9
    info = animation.bake(sc, a)
    said = [t for t in info["warnings"] if "LEG.5" in t]
    assert len(said) == 1 and said[0].startswith("'LEG.5' runs out of stroke at ") and "has 900 mm" in said[0], said
    assert PL.film_words(two(sc)[0])[0] == said
    j = PL.joints_of(sc, two(sc)[0])["height"]
    assert PL.said_by_the_film(sc, j) == said
    animation.clear_keys(sc)
    assert PL.film_words(two(sc)[0]) == ([], "")


def test_review_moves_all_cylinders_and_cries_no_clash(scene):
    """What the brief asks for: no leg alone, no rod run through its barrel. (The plate itself meets a rod at 28°+: real.)"""
    names = {j.name for i in two(scene) for j in PL.joints_of(scene, i).values()}
    seen = 0
    for st in review_motions.steps(scene):
        if st.get("name") not in names:
            continue
        seen += 1
        for c in review_motions.checks(scene, st):
            assert c["id"] != "rod_stroke" or c["level"] not in ("look", "problem"), c["says"]
            assert not (c["id"].startswith("clash") and ".BARREL / " in str(c["numbers"])), c["says"]
    assert seen == 9


# ------------------------------------------------------------------------------------------- update, copy, others, removal

def test_a_model_update_moves_the_joints_to_the_new_balls(scene):
    gang, table = two(scene)
    gang.height, table.tilt_x = 0.1, 0.05
    before = {k: j.name for k, j in PL.joints_of(scene, gang).items()}
    root = build.model_roots(scene)[0]
    assert bpy.ops.fresing.import_step(filepath=MODEL_B, quality="normal", update_root=root.name) == {"FINISHED"}
    sc = bpy.context.scene
    gang, table = two(sc)
    notes = [n.text for n in sc.fresing.report_notes]
    assert any(t.startswith("Platform 'Gangway platform': the balls") for t in notes), notes
    assert not any("Platform 'Table'" in t for t in notes), notes
    assert {k: j.name for k, j in PL.joints_of(sc, gang).items()} == before
    assert gang.height == pytest.approx(0.1, abs=1e-6) and table.tilt_x == pytest.approx(0.05, abs=1e-6)
    assert np.linalg.norm(PL.made(gang)["B"][0][:2]) == pytest.approx(1.690, abs=1e-3)
    for item in (gang, table):
        item.tilt_x, item.tilt_y = 0.1, -0.08
    assert worst(sc) < ON and not PL.problem(sc, gang) and not PL.problem(sc, table)


def test_a_copy_is_a_platform_of_its_own(scene):
    copy.paste(scene, [build.model_roots(scene)[0]])
    its = list(PL.platforms(scene))
    assert len(its) == 4 and len(scene.fresing.cylinders) == 18 and len({i.uid for i in its}) == 4
    first = PL.moved_objs(scene, its[0])[0]
    was = at(first)
    new = max(its, key=lambda i: 0 if i.name in ("Gangway platform", "Table") else len(PL.joints_of(scene, i)))
    assert PL.problem(scene, new) == "" and len(PL.joints_of(scene, new)) == 6
    new.height = 0.2
    assert new.height == pytest.approx(0.2, abs=1e-6)
    assert np.abs(at(first) - was).max() < 1e-6                                   # the first one does not go along
    assert max(ball_pick.test_errors(scene).values()) < ON


def test_only_the_platform_copied_leaves_its_sliders_behind(scene):
    n = len(scene.fresing.joints)
    p = copy.paste(scene, [N(scene, "PLATFORM.ASM")])
    assert len(PL.platforms(scene)) == 2 and len(scene.fresing.joints) == n
    assert "Gangway platform" in str(p["left"]), p["left"]


def test_removing_parts_and_taking_it_off(scene):
    gang, table = two(scene)
    rest = at(N(scene, "PLATFORM.ASM"))
    gang.height = 0.2
    PL.take_off(scene, gang)
    assert np.abs(at(N(scene, "PLATFORM.ASM")) - rest).max() < 1e-6
    assert len(scene.fresing.cylinders) == 3 and len(PL.platforms(scene)) == 1
    remove.remove(scene, [N(scene, "TABLE.ASM")])
    assert not len(PL.platforms(scene)) and not any(PL.TAG in j.motion for j in scene.fresing.joints)


def test_use_this_set_up_on_the_same_unit(tmp_path):
    """Three tilting tables of the same drawing, turned and beside each other: set one up, use it on the others."""
    import sys

    from fresing_render.demo_model import geom as G
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    import make_test_platforms as M
    n, mid = M.NUMBERS, M.THREE
    unit = G.Asm("UNIT.ASM")
    z0, z1 = n["low3"][0][2], n["high3"][0][2]
    foot = G.fuse(G.cyl(1600, 120, (*mid, z0 - 300)), *[G.cyl(160, 200, (p[0], p[1], z0 - 200)) for p in n["low3"]])
    top = G.fuse(G.cyl(1400, 110, (*mid, z1 + 90)), *[G.cyl(150, 110, (p[0], p[1], z1)) for p in n["high3"]])
    unit.add(G.Part("FOOT", G.cut(foot, *[G.sphere(M.BALL3, p) for p in n["low3"]]), M.DARK))
    unit.add(G.Part("TOP", G.cut(top, *[G.sphere(M.BALL3, p) for p in n["high3"]]), M.BLUE))
    for k in range(3):
        unit.add(M.cylinder(f"C.{k + 1}", n["low3"][k], n["high3"][k], M.BALL3, 90.0))
    root = G.Asm("UNITS")
    for k, deg in enumerate((0, 90, 37)):
        root.add(unit, G.T(5000 * k) @ G.Rot((0, 0, 1), deg), instance=f"UNIT {k + 1}")
    path = str(tmp_path / "units.step")
    G.write_step(root, path)
    sc = fresh(path)
    one = next(o for o in sc.objects if o.get(build.PROP_INSTANCE) == "UNIT 1")
    kids = {o.get(build.PROP_NAME): o for o in one.children_recursive}
    item = PL.pick(sc, None, "base", [kids["FOOT"]])
    PL.set_up(sc, PL.pick(sc, item, "plat", [kids["TOP"]]))
    found = same_setup.find(sc, one)
    r = same_setup.apply(sc, one, [d["name"] for d in found["same"]])
    assert r["cylinders"] == 6 and len(PL.platforms(sc)) == 3
    assert not any(PL.problem(sc, i) for i in PL.platforms(sc))
    for i in PL.platforms(sc):
        i.height, i.tilt_x, i.tilt_y = 0.1, 0.06, -0.09
        assert i.height == pytest.approx(0.1, abs=1e-6) and i.tilt_y == pytest.approx(-0.09, abs=1e-6)
    update()
    assert len(ball_pick.test_errors(sc)) == 9 and max(ball_pick.test_errors(sc).values()) < ON


# ------------------------------------------------------------------------------------------------------ what is refused

def test_the_buttons_and_the_four_steps():
    from fresing_render.blender import ui_setup
    sc = fresh()
    ctx = bpy.context
    checks = lambda: [bool(f(ctx)) for f in ui_setup.CHECKS["PLATFORM"]]                             # noqa: E731
    assert bpy.ops.fresing.platform_setup(new=True) == {"FINISHED"} and sc.fresing.setup_kind == "PLATFORM"
    assert not bpy.ops.fresing.platform_make.poll() and checks() == [False] * 4
    assert bpy.ops.fresing.platform_pick(what="base", names=N(sc, "TABLE.BASE").name) == {"FINISHED"}
    assert checks() == [True, False, False, False]
    assert bpy.ops.fresing.platform_pick(what="plat", names=N(sc, "TABLE").name) == {"FINISHED"}
    assert checks() == [True, True, True, False]
    assert bpy.ops.fresing.platform_use(index=0, on=False) == {"FINISHED"}
    assert not checks()[2] and "three or on six" in PL.P.count_problem(2)
    with pytest.raises(RuntimeError, match="three or on six"):
        bpy.ops.fresing.platform_make()
    assert bpy.ops.fresing.platform_leg(names=N(sc, "TRI.1.ROD").name) == {"FINISHED"} and checks()[2]
    assert bpy.ops.fresing.platform_find() == {"FINISHED"} and checks()[2]
    assert bpy.ops.fresing.platform_make() == {"FINISHED"} and all(checks())
    item = PL.active(sc)
    item.tilt_x = 0.1
    assert bpy.ops.fresing.platform_start() == {"FINISHED"} and item.tilt_x == pytest.approx(0, abs=1e-9)
    names = [j.name for j in PL.joints_of(sc, item).values()]
    item.front = "+Y"
    assert PL.is_stale(item) and not checks()[3]
    assert bpy.ops.fresing.platform_make() == {"FINISHED"} and all(checks())
    assert [j.name for j in PL.joints_of(sc, PL.active(sc)).values()] == names
    assert bpy.ops.fresing.platform_remove() == {"FINISHED"} and not len(PL.platforms(sc)) and not len(sc.fresing.cylinders)


def test_what_does_not_fit_is_said_in_words():
    sc = fresh()
    base, plat, hull = (N(sc, n) for n in ("GANGWAY.BASE", "PLATFORM", "HULL"))
    with pytest.raises(RuntimeError, match="Click one part"):
        PL.pick(sc, None, "base", [])
    with pytest.raises(RuntimeError, match="whole model"):
        PL.pick(sc, None, "base", [build.model_roots(sc)[0]])
    assert not len(PL.platforms(sc))
    item = PL.pick(sc, None, "base", [base])
    with pytest.raises(RuntimeError, match="same part"):
        PL.pick(sc, item, "plat", [base])
    with pytest.raises(RuntimeError, match="is inside"):
        PL.pick(sc, item, "plat", [base.parent])
    PL.pick(sc, item, "plat", [plat])
    with pytest.raises(RuntimeError, match="belongs to a cylinder"):
        PL.also(sc, item, [N(sc, "LEG.1.ROD")])
    with pytest.raises(RuntimeError, match="holds the base"):
        PL.also(sc, item, [base])
    # a platform that moves with a joint already
    top = PL._objs(sc, PL.draft(item)["move"])[0]
    joints.create(sc, "SLIDE", [top], plat.matrix_world.translation, (0, 0, 1), name="By hand")
    with pytest.raises(RuntimeError, match="By hand"):
        PL.set_up(sc, item)
    joints.remove_many(sc, ["By hand"])
    item = PL.set_up(sc, PL.active(sc))
    # a wrong base: the cylinders are found, none is sure
    PL.take_off(sc, item)
    item = PL.pick(sc, None, "base", [N(sc, "TABLE.BASE")])
    item = PL.pick(sc, item, "plat", [plat])
    legs = PL.draft(item)["legs"]
    assert len(legs) == 6 and hull is not None
    joints.create(sc, "SLIDE", [base], base.matrix_world.translation, (0, 0, 1), name="Base moves")
    PL.find(sc, item)
    assert all(not g["use"] and "GANGWAY.BASE" in g["why"] for g in PL.draft(item)["legs"])


def test_an_upside_down_cylinder_and_one_there_already(scene):
    """The barrel may hang under the platform; a cylinder with ball ends made by hand is used and stays when it is taken off."""
    sc = fresh()
    c = cylinders.find(sc, "LEG.2")
    assert c is None
    item = PL.pick(sc, None, "plat", [N(sc, "GANGWAY.BASE")])              # the two swapped: every barrel is on the platform
    item = PL.pick(sc, item, "base", [N(sc, "PLATFORM")])
    d = PL.draft(item)
    assert len(d["legs"]) == 6 and not any(g["low"] for g in d["legs"])
    PL.set_up(sc, item)
    PL.active(sc).height = 0.1
    update()
    assert max(ball_pick.test_errors(sc).values()) < ON
    PL.take_off(sc, PL.active(sc))
    g = d["legs"][1]
    p = [logic.world(o) @ __import__("mathutils").Vector(q) for o, q in zip(PL._objs(sc, g["on"]), g["p"])]
    on = PL._objs(sc, g["on"])
    cylinders.create(sc, PL._objs(sc, g["b"]), PL._objs(sc, g["r"]), (p[1], (0, 0, 1), on[1]), (p[0], (0, 0, 1), on[0]),
                     name="Mine", ends="BALLS", barrel_carrier=on[1], rod_carrier=on[0])
    PL.example(sc)
    assert sorted(c.name for c in sc.fresing.cylinders)[-1] == "Mine" and len(sc.fresing.cylinders) == 6
    PL.take_off(sc, PL.active(sc))
    assert [c.name for c in sc.fresing.cylinders] == ["Mine"]


def test_reopened_and_built_again_as_the_queue_does_and_on_the_3d_page(tmp_path):
    from fresing_render.blender import web3d
    sc = fresh()
    a = PL.set_up_test(sc)
    animation.bake(sc, a)
    sc.frame_set(120)
    was, said = at(N(sc, "LEG.5.ROD")), PL.film_words(two(sc)[0])
    path = str(tmp_path / "queue.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    info = animation.bake(sc, sc.fresing.animations[sc.fresing.animations_index])
    sc.frame_set(120)
    assert not info["warnings"] and np.abs(at(N(sc, "LEG.5.ROD")) - was).max() < 1e-5
    assert PL.film_words(two(sc)[0]) == said and two(sc)[0].still
    got = web3d.export(sc, str(tmp_path / "a.glb"), size=256, animation=True, page=False, light="LIVE")
    assert got["animated"] and got["parts"] >= 26


def test_a_whole_sub_assembly_clicked_is_the_part_under_the_mouse():
    """A click in the main window selects the part's sub-assembly, with that part active."""
    from fresing_render.blender import ops_platforms as OPS
    sc = fresh()
    base, vl = N(sc, "GANGWAY.BASE"), bpy.context.view_layer
    for o in vl.objects:
        o.select_set(o.get(build.PROP_NAME) in ("HULL", "HOUSE", "GANGWAY.BASE", "TABLE.BASE"))
    vl.objects.active = base
    assert OPS.the_part(bpy.context, "") == [base]
    assert [o.name for o in OPS.in_one(bpy.context, "")] == ["BOAT.ASM"]


def test_the_values_put_back_stand_as_before(scene):
    gang, _t = two(scene)
    gang.height, gang.tilt_y = 0.2, 0.1
    was = at(N(scene, "PLATFORM.ASM"))
    js = {j.name: joints.get_value(j) for j in PL.joints_of(scene, gang).values()}
    PL.back_to_start(scene, gang)
    for n, v in js.items():
        joints.set_value(joints.find(scene, n), v)
    assert np.abs(at(N(scene, "PLATFORM.ASM")) - was).max() < 1e-6
