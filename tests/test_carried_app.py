"""Task 0898b: material that parts carry, in the app (``blender/carried.py``, ``carried_draw.py``, ``ops_carried.py``, the steps
Fill and Empty) on the invented excavator, dumper and mixer."""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
from fresing_render.blender import (animation, carried, carried_alone, carried_draw, carried_look, carried_settings, joints,  # noqa: E402
                                    ops_carried, remove, soil, soil_draw)
from fresing_render.blender import carried_example as X  # noqa: E402
from fresing_render.core import carried as K  # noqa: E402
from fresing_render.core import carried_marks as CM  # noqa: E402

MODEL = os.path.join(HERE, "data", X.MODEL)


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def imported(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    scene.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return scene


@pytest.fixture
def sc(imported):
    X.add_joints(imported)
    return imported


def named(sc, n):
    return X.named(sc, n)


def film(sc, moves, seconds):
    """An animation of (joint, start, seconds, to in degrees) and what is worked out for it."""
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Test", 0.0, "25"
    for name, start, long_, to in moves:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from, b.to_angle = "JOINT", name, start, long_, True, math.radians(to)
    a.tail = 0.0 if not moves else seconds - max([q[1] + q[2] for q in moves], default=0.0)
    return a


def build(sc, a):
    got = animation.bake(sc, a)
    soil.prepare(sc)
    return got["warnings"]


def inside(sc, name):
    return carried.state(sc)["in"][name]


def at(sc, frame):
    sc.frame_set(frame)
    return carried.state(sc)


def pixels(tag, sc):
    ob = next(o for o in soil_draw.home(sc).objects if str(o.get(soil_draw.TAG, "")).startswith(tag))
    m = ob.modifiers[carried_draw.MOD]
    im = getattr(m.properties.inputs, soil_draw._ids(m.node_group)["Picture"]).value
    p = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(p)
    return ob, p.reshape(im.size[1], im.size[0], 4)


def test_the_models_numbers_are_the_makers():
    import make_test_earthworks as M
    assert X.DUMPER == tuple(q / 1000 for q in M.DUMPER) and X.MIXER == tuple(q / 1000 for q in M.MIXER)
    assert X.TIP == tuple(q / 1000 for q in M.TIP) and X.HANG == tuple(q / 1000 for q in M.HANG)
    assert X.DRUM_AT == tuple(q / 1000 for q in M.DRUM_AT) and X.SLOPE == M.SLOPE


def test_the_inside_is_found_and_the_tailgate_too(sc):
    c = ops_carried.choices(sc, named(sc, "BED"))
    assert c.what == "BED" and c.gate == named(sc, "TAILGATE") and c.full == 100.0
    got = ops_carried.look(sc, c)
    assert got.said == "" and got.level == pytest.approx(2.6 * 1.7 * 0.56, rel=0.03) and got.heaped > got.level * 1.2
    assert ops_carried.choices(sc, named(sc, "BUCKET")).what == "BUCKET" and ops_carried.choices(sc, named(sc, "BUCKET")).full == 0
    assert ops_carried.choices(sc, named(sc, "DRUM")).what == "DRUM"
    p, t = ops_carried.inside(sc, c)                                  # what the view shows, where the bed is
    lo = np.array([X.DUMPER[0], X.DUMPER[1] - 0.85, 0.9])
    assert np.allclose(p.min(0), lo, atol=0.06) and len(t) > 100


@pytest.mark.parametrize("pose", [{"Tailgate": -40}, {"Tip": 48, "Tailgate": -55}, {"Tip": 20}, {"Dumper": 3.0, "Drum": 77}])
def test_the_inside_is_the_same_whatever_the_joints_do(sc, pose):
    """The real-app test found it: ticked (or worked out anew) with its tailgate open, the bed had no inside."""
    def seen():
        carried._SHAPES.clear()
        out = []
        for n in ("BED", "DRUM", "BUCKET"):
            c = ops_carried.choices(sc, named(sc, n))
            got = ops_carried.look(sc, c)
            out.append((got.said, round(got.heaped, 3), c.gate and c.gate.name))
        return out
    want = seen()
    assert all(w[0] == "" for w in want)
    for name, v in pose.items():
        joints.set_value(sc.fresing.joints[name], v if name == "Dumper" else math.radians(v))
    bpy.context.view_layer.update()
    got = seen()
    assert [g[0::2] for g in got] == [w[0::2] for w in want] and all(abs(g[1] - w[1]) < 0.02 for g, w in zip(got, want))


def test_a_tipped_bed_comes_to_rest(sc):
    """The last handful crept out of the open tailgate for the whole 20 s: the real app went on working all that time."""
    ops_carried.add(sc, named(sc, "BED"))
    soil.refresh(sc)
    joints.set_value(sc.fresing.joints["Tip"], math.radians(36))
    joints.set_value(sc.fresing.joints["Tailgate"], math.radians(-55))
    bpy.context.view_layer.update()
    soil.refresh(sc)
    run = soil.run_of(sc)
    got = carried.state(sc)
    assert not run.sim.awake and run.rest < 400 and got["air"] == 0        # (nothing hangs in the air)
    assert got["in"]["BED"] < 1.5 and got["heaps"] > 1.0 and got["lost"] < 1e-5
    # tipped further it slides on, put back what is left lies in it
    joints.set_value(sc.fresing.joints["Tip"], math.radians(48))
    bpy.context.view_layer.update()
    soil.refresh(sc)
    assert carried.state(sc)["in"]["BED"] < 0.8 * got["in"]["BED"]


def test_a_lift_of_the_whole_mixer_does_not_turn_its_drum(sc):
    """The tester's sixth: without its own joint the drum took the one that turns the machine, and "held" 291 m3."""
    joints.remove(sc, sc.fresing.joints["Drum"])
    joints.create(sc, "ROTATE", [named(sc, "MIXER.ASM")], (-1.0, 6.0, 0.0), (0, 0, 1), name="Slew mixer")
    bpy.context.view_layer.update()
    got = ops_carried.look(sc, ops_carried.choices(sc, named(sc, "DRUM")))
    assert "needs a joint that turns it" in got.said, got.said


def test_digs_switches_an_empty_live_ground_on(sc):
    """Found on GitHub: with Live ground switched off before (and nothing in it), a bucket that digs took nothing."""
    sc.fresing.soil.show = False
    it = ops_carried.add(sc, named(sc, "BUCKET"), full=0.0)
    it.digs = True
    soil.refresh(sc)
    assert sc.fresing.soil.show and not soil.run_of(sc).said and soil.run_of(sc).hold.bodies[0].tool == 0


def test_a_part_without_an_inside_is_refused_in_words(sc):
    with pytest.raises(ValueError, match="no inside"):
        ops_carried.add(sc, named(sc, "TAILGATE"), what="BED")
    assert not len(sc.fresing.carried.parts)


def test_a_look_first_then_it_is_taken(sc):
    bed = named(sc, "BED")
    bpy.ops.object.select_all(action="DESELECT")
    bed.select_set(True)
    bpy.context.view_layer.objects.active = bed
    assert bpy.ops.fresing.carry_part() == {"FINISHED"}
    assert not len(sc.fresing.carried.parts) and ops_carried.trying(sc).drawn is not None
    assert bpy.ops.fresing.carry_kind(what="HOPPER") == {"FINISHED"} and ops_carried.trying(sc).choices.what == "HOPPER"
    assert bpy.ops.fresing.carry_kind(what="BED") == {"FINISHED"}
    assert bpy.ops.fresing.carry_take() == {"FINISHED"}
    assert [it.part for it in sc.fresing.carried.parts] == [bed] and ops_carried.trying(sc) is None
    assert bpy.ops.fresing.carry_part() == {"CANCELLED"}               # it is in the list already
    chute = named(sc, "CHUTE")
    chute[CM.MARK] = X.chute_mark()                                    # one that says itself what it is: at once
    bpy.ops.object.select_all(action="DESELECT")                       # (a click on a part selects its whole machine)
    chute.select_set(True)
    bpy.context.view_layer.objects.active = chute
    assert bpy.ops.fresing.carry_part() == {"FINISHED"} and len(sc.fresing.carried.parts) == 2


def test_it_lies_in_the_bed_and_goes_along_when_dragged(sc):
    ops_carried.add(sc, named(sc, "BED"), full=80.0)
    soil.refresh(sc)
    v = inside(sc, "BED")
    assert v == pytest.approx(0.8 * ops_carried.look(sc, sc.fresing.carried.parts[0]).heaped, rel=0.02)
    ob, p = pixels("load:", sc)
    there = p[..., 3] > 150
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    def middle():
        M = np.array(ob.evaluated_get(dg).matrix_world)
        return (p[there][:, :3] @ M[:3, :3].T + M[:3, 3]).mean(0)
    a = middle()
    assert np.allclose(a[:2], (X.DUMPER[0] + 1.3, X.DUMPER[1]), atol=0.1) and 1.0 < a[2] < 1.6
    joints.set_value(sc.fresing.joints["Dumper"], 2.0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    assert np.allclose(middle() - a, (2.0, 0, 0), atol=2e-3)           # at once, before anything is worked out anew
    soil.refresh(sc)
    assert inside(sc, "BED") == pytest.approx(v, rel=0.03)


def test_it_runs_out_when_the_bed_tips_and_the_tailgate_opens(sc):
    ops_carried.add(sc, named(sc, "BED"), kind="GRAVEL", full=60.0)
    a = film(sc, (("Tip", 0.2, 1.5, 48.0),), 4.0)
    assert build(sc, a) == []
    shut = at(sc, 101)["in"]["BED"]                                    # the tailgate stays shut: all of it stays in
    full = at(sc, 1)["in"]["BED"]
    assert shut > 0.75 * full                                          # (what lay over the tailgate's edge runs over it)
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from, b.to_angle = "JOINT", "Tailgate", 0.2, 0.6, True, math.radians(-55)
    build(sc, a)
    got = at(sc, 101)
    assert got["in"]["BED"] < 0.15 * full and got["heaps"] > 0.5 * full / K.kind_of("Gravel").swell and got["lost"] < 1e-5
    tags = {o[soil_draw.TAG] for o in soil_draw.home(sc).objects}
    assert any(str(t).startswith("heap:Gravel") for t in tags)


def test_jumping_gives_the_same_as_playing(sc):
    ops_carried.add(sc, named(sc, "BED"), kind="RUBBLE", full=70.0, gate=named(sc, "TAILGATE"))
    a = film(sc, (("Tip", 0.0, 1.5, 48.0), ("Tailgate", 0.0, 0.5, -55.0)), 2.0)
    build(sc, a)
    played = {}
    for f in range(1, 52):
        sc.frame_set(f)
        if f in (20, 33, 51):
            played[f] = (carried.state(sc)["in"]["BED"], pixels("load:", sc)[1].copy())
    for f in (33, 51, 20):
        sc.frame_set(1)
        sc.frame_set(f)
        assert carried.state(sc)["in"]["BED"] == played[f][0] and np.array_equal(pixels("load:", sc)[1], played[f][1])


def test_the_drum_pours_one_way_and_mixes_the_other(sc):
    ops_carried.add(sc, named(sc, "DRUM"), kind="CONCRETE", full=40.0)
    a = film(sc, (("Drum", 0.0, 3.0, 720.0),), 3.0)
    build(sc, a)
    v0, v1 = at(sc, 1)["in"]["DRUM"], at(sc, 76)["in"]["DRUM"]
    assert v1 < v0 - 0.1
    sc.fresing.carried.parts[0].turns = "MINUS"
    build(sc, a)
    assert at(sc, 76)["in"]["DRUM"] == pytest.approx(v0, rel=1e-3)


def test_a_drum_without_a_joint_says_so(sc):
    joints.remove(sc, sc.fresing.joints["Drum"])
    with pytest.raises(ValueError, match="needs a joint that turns it"):
        ops_carried.add(sc, named(sc, "DRUM"))


def test_fill_and_empty_on_the_time_line(sc):
    it = ops_carried.add(sc, named(sc, "FORMWORK"), kind="CONCRETE", full=0.0, gate=None)
    uid = it.uid
    a = film(sc, (), 0.0)
    for kind, start in (("FILL", 0.0), ("EMPTY", 2.0)):
        b = a.blocks.add()
        b.kind, b.start, b.duration = kind, start, 1.0
        b.carry_part = uid
        b.carry_much, b.carry_kind = 50.0, "CONCRETE"
    assert b.carry_uid == uid and animation.block_label(b) == "Empty FORMWORK"
    assert build(sc, a) == []
    heaped = ops_carried.look(sc, sc.fresing.carried.parts[0]).heaped
    assert at(sc, 1)["in"]["FORMWORK"] == 0
    assert at(sc, 49)["in"]["FORMWORK"] == pytest.approx(0.5 * heaped, rel=0.05)
    got = at(sc, 76)
    assert got["in"]["FORMWORK"] < 0.02 * heaped and got["lost"] < 1e-5
    animation.clear_keys(sc)
    assert carried.PLAN not in sc


def test_a_step_without_its_part_says_so(sc):
    a = film(sc, (), 0.0)
    b = a.blocks.add()
    b.kind = "FILL"
    assert any("pick a part that carries material" in w for w in build(sc, a) or animation.bake(sc, a)["warnings"])


def test_the_bucket_digs_and_the_bed_catches(sc):
    X.roll(sc)
    X.add_parts(sc)
    a = X.add_animation(sc, ("excavator",))
    assert build(sc, a) == []
    dug = at(sc, 95)
    assert dug["in"]["BUCKET"] > 0.1 and dug["ground"] < -0.05         # out of the ground, into the bucket
    bed0, bed = at(sc, 1)["in"]["BED"], at(sc, 248)["in"]["BED"]
    assert bed > bed0 + 0.08 and at(sc, 248)["in"]["BUCKET"] < 0.3 * dug["in"]["BUCKET"]
    assert at(sc, 248)["lost"] < 1e-5


def test_two_containers_share_one_film_and_none_hides_the_other(sc):
    ops_carried.add(sc, named(sc, "BED"), full=50.0)
    ops_carried.add(sc, named(sc, "FORMWORK"), kind="WATER", full=50.0)
    soil.refresh(sc)
    tags = [t for t in (o[soil_draw.TAG] for o in soil_draw.home(sc).objects) if str(t).startswith("load:")]
    assert len(tags) == 2
    sc.fresing.carried.show = False
    soil.refresh(sc)
    assert all((pixels(t, sc)[1][..., 3] == 0).all() for t in tags)
    sc.fresing.carried.show = True
    soil.refresh(sc)
    assert all((pixels(t, sc)[1][..., 3] > 150).any() for t in tags)


def test_remove_takes_the_material_away(sc):
    ops_carried.add(sc, named(sc, "BED"))
    soil.refresh(sc)
    assert bpy.ops.fresing.carry_remove() == {"FINISHED"}
    soil.refresh(sc)
    assert not [o for o in bpy.data.objects if str(o.get(soil_draw.TAG, "")).startswith("load:")]
    assert soil.run_of(sc, new=False).sim is None and carried.now_in(sc) == {}


def test_only_choices_are_saved(sc, tmp_path):
    ops_carried.add(sc, named(sc, "BED"), full=80.0)
    soil.refresh(sc)
    p = str(tmp_path / "carried.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    assert (pixels("load:", sc)[1][..., 3] > 150).any()                # still there after the save
    bpy.ops.wm.open_mainfile(filepath=p)
    scene = bpy.context.scene
    assert (pixels("load:", scene)[1][..., 3] == 0).all()              # the file holds none of it
    soil.refresh(scene)
    assert inside(scene, "BED") > 2.0 and (pixels("load:", scene)[1][..., 3] > 150).any()


def test_fill_again(sc):
    ops_carried.add(sc, named(sc, "BED"), kind="GRAVEL", full=60.0)
    soil.refresh(sc)
    v = inside(sc, "BED")
    joints.set_value(sc.fresing.joints["Tailgate"], math.radians(-55))
    joints.set_value(sc.fresing.joints["Tip"], math.radians(48))
    bpy.context.view_layer.update()
    soil.refresh(sc)
    assert inside(sc, "BED") < 0.4 * v
    joints.set_value(sc.fresing.joints["Tip"], 0.0)
    joints.set_value(sc.fresing.joints["Tailgate"], 0.0)
    bpy.context.view_layer.update()
    soil.refresh(sc)
    assert bpy.ops.fresing.carry_again() == {"FINISHED"}
    soil.refresh(sc)
    assert inside(sc, "BED") == pytest.approx(v, rel=0.02) and carried.state(sc)["heaps"] == 0


def test_the_floor_is_measured_under_the_machine(sc):
    assert carried_alone.measured_level(sc) == pytest.approx(0.0, abs=2e-3)


def test_every_material_has_a_look():
    assert list(K.KINDS) == [n for _i, n, _d in carried_settings.MATERIALS] == list(carried_look.LOOKS)
    for name in carried_look.LOOKS:
        m = carried_look.material(name)
        assert m is carried_look.material(name) and m.node_tree.nodes
        assert len(carried_look.lumps(carried_look.of(name).form).objects) == 4


def test_a_copy_carries_the_same_and_a_removed_part_nothing(sc):
    ops_carried.add(sc, named(sc, "BED"), kind="GRAVEL", full=40.0)
    root = named(sc, "DUMPER.ASM")
    from fresing_render.blender import copy
    copy.paste(sc, [root])
    rows = sc.fresing.carried.parts
    assert len(rows) == 2 and rows[1].kind == "GRAVEL" and rows[1].uid != rows[0].uid and rows[1].part != rows[0].part
    assert rows[1].gate is not None and rows[1].gate != rows[0].gate
    remove.remove(sc, [rows[1].part])
    assert len(sc.fresing.carried.parts) == 1


@pytest.mark.parametrize("kind", ["Wet sand", "Gravel", "Fresh concrete"])
def test_air_draws_only_the_actual_pieces(kind):
    w = K.World()
    a = w.air = np.zeros((3, 14))
    a[:, K.KIND] = w._number(K.KINDS[kind])
    a[:, K.X], a[:, K.Z], a[:, K.VZ] = [0, 3, 5], 2, -3
    a[:, K.BORN], a[:, K.MUCH], a[:, K.WIDE] = [0, 0, 0.04], 0.00015, 0.2
    w.t = 0.1

    def drawn():
        p = carried_draw.pieces(w, kind, carried_look.of(kind), 0.0)
        return p[p[:, 3] > 0]

    pts = drawn()
    assert len(pts) == 3
    np.testing.assert_allclose(pts[:, :3], a[:, :3])
    w.air = a[:1]
    assert len(drawn()) == 1
    w.air = a[1:2]
    assert (drawn() == pts[1]).all()


def test_one_scoop_springs_and_hoist(imported):
    scene = imported
    assert not build(scene, X.set_up_review(scene))
    got = X.result(scene)
    assert got["start"]["BED"] == 0 and not X.wrong(got), got
    # The concrete has its own book. Check the sand alone at each review picture,
    # including a pour and the final residue. Picture zero is Blender frame one.
    world = soil.run_of(scene).sim.world
    for picture in (0, 54, 76, 104, 116, 145, 180, 210, 261):
        scene.frame_set(1 + 2 * picture)
        bed, _, _, form, bucket = world.containers
        air = world.air
        sand = air[np.isin(air[:, K.FROM], (0, 4)), K.MUCH].sum()
        total = bucket.firm() + bed.firm() + sand + world.ground.amount()
        assert total == pytest.approx(world.lifted, abs=1e-6)
        assert abs(world.error()) < 1e-6
    assert sand < 1e-7 and world.ground.amount() > 0.15
    assert form.firm() > 0.4

    tyre = named(scene, "WHEEL RL")
    chassis = named(scene, "CHASSIS")
    travel = []
    for frame in (1, 280, 445):
        scene.frame_set(frame)
        assert min((tyre.matrix_world @ v.co).z for v in tyre.data.vertices) == pytest.approx(0, abs=0.002)
        ram = scene.objects["Hoist barrel"]
        base, top = [c.target.matrix_world.translation for c in ram.constraints[:2]]
        axis = ram.matrix_world.to_3x3().col[2].normalized()
        assert (ram.matrix_world.translation - base).length < 0.001
        assert axis.dot((top - base).normalized()) > 0.999
        travel.append((chassis.matrix_world.translation.z, (top - base).length))
    empty, full, raised = travel
    assert 0.03 < empty[0] - full[0] < 0.06
    assert full[0] < raised[0] <= empty[0]
    assert full[1] == pytest.approx(empty[1], abs=0.001)
    assert 0.5 < raised[1] - full[1] < 1.2


def test_concrete_follows_the_flow_only_as_far_as_the_next_near_piece():
    w = K.World()
    a = w.air = np.zeros((4, 14))
    a[:, K.KIND] = w._number(K.KINDS["Fresh concrete"])
    a[:, K.MUCH], a[:, K.VZ] = 0.00025, -1.0
    a[:, K.Z] = [2, 1.86, 1.72, 1]
    a[2, K.EXIT] = 1
    bits = carried_draw.pieces(w, "Fresh concrete", carried_look.of("Fresh concrete"), 0.0)
    extra = bits[4:][bits[4:, 3] > 0]
    assert len(extra) > 0
    assert np.all((extra[:, 2] < 2) & (extra[:, 2] > 1.86))
