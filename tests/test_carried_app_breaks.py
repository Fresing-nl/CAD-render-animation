"""Independent tests of task 0898b (4 Motion > Carries material), written from the brief and the guide by someone who did
not write the code. Each says what a user would expect; ``tests/test_carried_app.py`` has the author's own."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import fresing_render  # noqa: E402
from fresing_render.blender import (live_made, animation, build, carried, carried_draw, carried_look, copy, joints,  # noqa: E402
                                    maker_terrain, ops_carried, ops_soil, place, reimport, soil, soil_draw)
from fresing_render.blender import carried_example as X  # noqa: E402

MODEL = os.path.join(HERE, "data", X.MODEL)
FULL = 0.6 * 3.338                                        # a bed of gravel at 60 %, m3


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def bare(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    scene.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return scene


@pytest.fixture
def sc(bare):
    X.add_joints(bare)
    return bare


def named(sc, name):
    return X.named(sc, name)


def turn(sc, **joint):
    for name, deg in joint.items():
        joints.set_value(sc.fresing.joints[name], math.radians(deg))
    bpy.context.view_layer.update()


def bed(sc, full=60.0, kind="GRAVEL"):
    return ops_carried.add(sc, named(sc, "BED"), kind=kind, full=full)


def formwork(sc, full=0.0, kind="GRAVEL"):
    return ops_carried.add(sc, named(sc, "FORMWORK"), kind=kind, full=full, gate=None)


def inside(sc):
    soil.refresh(sc)
    said = soil.run_of(sc).said
    assert not said, said
    return carried.state(sc)["in"]


def tip_out(sc):
    """The bed tipped out by hand and put level again: what stayed in it."""
    soil.refresh(sc)                                       # (its inside is read while it stands level)
    turn(sc, Tailgate=-55, Tip=48)
    soil.refresh(sc)
    turn(sc, Tip=0, Tailgate=0)
    left = inside(sc)["BED"]
    assert left < 0.3
    return left


def film(sc, moves=(), seconds=2.0):
    a = sc.fresing.animations.add()
    a.name, a.fps = "Test", "25"
    for name, start, long_, to in moves:
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from, b.to_angle = "JOINT", name, start, long_, True, math.radians(to)
    a.tail = seconds - max([m[1] + m[2] for m in moves], default=0.0)
    return a


def step(a, kind, uid, start, long_, much, material="GRAVEL", way="IN"):
    b = a.blocks.add()
    b.kind, b.start, b.duration = kind, start, long_
    b.carry_part, b.carry_much, b.carry_kind, b.carry_way = uid, much, material, way


def bake(sc, a):
    got = animation.bake(sc, a)
    soil.prepare(sc)
    return got["warnings"]


def at(sc, frame):
    sc.frame_set(frame)
    return carried.state(sc)


TIPS = (("Tailgate", 0.0, 1.0, -55.0), ("Tip", 1.0, 1.0, 45.0))


def drawn(sc, uid):
    """How many points of a load its picture shows."""
    ob = next(o for o in soil_draw.home(sc).objects if o.get(soil_draw.TAG) == "load:" + uid)
    m = ob.modifiers[carried_draw.MOD]
    im = getattr(m.properties.inputs, soil_draw._ids(m.node_group)["Picture"]).value
    p = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(p)
    return int((p[3::4] > 50).sum())


# ---- the inside of a part, however the machine stands ---------------------------------------------------------------------
@pytest.mark.parametrize("pose", [{"Tailgate": -55}, {"Tip": 40}, {"Tailgate": -55, "Tip": 48}])
def test_the_inside_is_the_same_however_the_joints_stand(sc, pose):
    turn(sc, **pose)
    g = ops_carried.look(sc, ops_carried.choices(sc, named(sc, "BED")))
    assert not g.said and g.heaped == pytest.approx(3.338, abs=0.01)


def test_another_material_while_the_tailgate_is_open(sc):
    it = bed(sc)
    inside(sc)
    turn(sc, Tailgate=-55)
    it.kind = "CLAY"
    assert inside(sc)["BED"] > 1.0


def test_a_film_saved_in_its_middle_opens_the_same(sc, tmp_path):
    bed(sc)
    bake(sc, film(sc, TIPS, 3.0))
    want = {f: at(sc, f)["in"]["BED"] for f in (1, 40, 60, 76)}
    sc.frame_set(60)
    path = str(tmp_path / "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    soil.prepare(sc)
    assert not soil.run_of(sc).said
    assert {f: at(sc, f)["in"]["BED"] for f in want} == want


def test_undo_back_to_a_tipped_bed(sc):
    bed(sc)
    soil.refresh(sc)
    bpy.ops.ed.undo_push(message="full")
    bpy.ops.ed.undo_push(message="full too")
    turn(sc, Tailgate=-55, Tip=48)
    out = inside(sc)["BED"]
    bpy.ops.ed.undo_push(message="tipped")
    turn(sc, Tip=0, Tailgate=0)
    back = inside(sc)["BED"]
    bpy.ops.ed.undo_push(message="back")
    got = []
    for way in ("undo", "undo", "redo", "redo"):
        getattr(bpy.ops.ed, way)()
        got.append(inside(bpy.context.scene)["BED"])
    assert got == pytest.approx([out, FULL, out, back], abs=1e-3)


def test_a_model_drawn_lying_and_turned_upright_with_place(bare):
    r = build.model_root_of(named(bare, "BED"))
    side = Matrix.Rotation(math.pi / 2, 4, "X")
    r.matrix_basis = lying = side @ r.matrix_basis
    for k in (build.PROP_REST_BASIS, build.PROP_CAD_BASIS):
        build.set_mat(r, k, lying)
    bpy.context.view_layer.update()
    place.move(bare, [r], side.inverted())
    bpy.context.view_layer.update()
    g = ops_carried.look(bare, ops_carried.choices(bare, named(bare, "BED")))
    assert not g.said and g.heaped == pytest.approx(3.338, abs=0.01)


@pytest.mark.parametrize("M, size", [(Matrix.Translation((50000.0, 30000.0, 100.0)), 1.0), (Matrix.Rotation(1.0, 4, "Z"), 1.0),
                                     (Matrix.Scale(0.05, 4), 0.05), (Matrix.Scale(10.0, 4), 10.0),
                                     (Matrix.Scale(-1.0, 4, (1, 0, 0)), 1.0)], ids=["far", "turned", "toy", "large", "mirrored"])
def test_a_moved_turned_scaled_or_mirrored_machine(sc, M, size):
    r = build.model_root_of(named(sc, "BED"))
    r.matrix_world = M @ r.matrix_world
    bpy.context.view_layer.update()
    bed(sc)
    full = inside(sc)["BED"]
    assert full == pytest.approx(FULL * size ** 3, rel=0.03)
    bake(sc, film(sc, TIPS, 3.0))
    s = at(sc, 76)
    assert s["in"]["BED"] < 0.98 * full and abs(s["lost"]) < 1e-5 * full


# ---- several parts, the ground beside them --------------------------------------------------------------------------------
def test_a_second_part_beside_the_live_ground(sc):
    ops_soil.tick(sc, [named(sc, "BUCKET")])
    bed(sc)
    inside(sc)
    formwork(sc, 50.0, "CONCRETE")
    assert set(inside(sc)) == {"BED", "FORMWORK"}


def test_a_second_part_on_the_terrain(sc):
    maker_terrain.set_up_test(sc)
    bed(sc)
    inside(sc)
    formwork(sc, 50.0, "CONCRETE")
    assert set(inside(sc)) == {"BED", "FORMWORK"}


def test_undo_and_redo_of_a_second_part(sc):
    bed(sc)
    soil.refresh(sc)
    bpy.ops.ed.undo_push(message="one")
    bpy.ops.ed.undo_push(message="one too")
    formwork(sc, 50.0, "CONCRETE")
    bpy.ops.ed.undo_push(message="two")
    bpy.ops.ed.undo_push(message="two too")
    got = []
    for way in ("undo", "undo", "redo", "redo"):
        getattr(bpy.ops.ed, way)()
        live_made._draw_again()                                # (the app's timer: there are none in the background)
        got.append(set(inside(bpy.context.scene)))
    assert got == [{"BED", "FORMWORK"}, {"BED"}, {"BED", "FORMWORK"}, {"BED", "FORMWORK"}]


def test_a_hidden_bed_leaves_the_live_ground_alone(sc):
    ops_soil.tick(sc, [named(sc, "BUCKET")])
    bed(sc)
    named(sc, "BED").hide_render = True
    soil.changed(sc)
    soil.refresh(sc)
    r = soil.run_of(sc)
    assert r.sim is not None and r.said == ["BED is hidden, or has no shape"]


def test_a_copied_dumper_carries_its_own_load(sc):
    bed(sc)
    inside(sc)
    copy.paste(sc, [ops_soil.FRESING_OT_soil_group.above(named(sc, "BED"))])
    bpy.context.view_layer.update()
    a, b = sc.fresing.carried.parts
    assert a.part != b.part and a.gate != b.gate and a.uid != b.uid
    b.full = 20.0
    soil.refresh(sc)
    now = carried.now_in(sc)
    assert now[a.uid][0] == pytest.approx(FULL, abs=0.01) and now[b.uid][0] == pytest.approx(FULL / 3, abs=0.01)


def test_a_model_update_keeps_the_load(sc):
    bed(sc)
    formwork(sc, 20.0, "CONCRETE")
    want = inside(sc)
    r = build.model_root_of(named(sc, "BED"))
    reimport.update_model(bpy.context, r, r["fr_cache"])
    assert inside(sc) == pytest.approx(want, abs=1e-3)


# ---- "What you tip by hand stays until you close the project" --------------------------------------------------------------
def _stays(sc, change):
    left = tip_out(sc)
    change(sc)
    assert inside(sc)["BED"] == pytest.approx(left, abs=0.05)


def test_tipped_by_hand_stays_when_another_part_is_added(sc):
    bed(sc)
    _stays(sc, lambda s: formwork(s, 50.0, "CONCRETE"))


def test_tipped_by_hand_stays_when_the_floor_is_moved(sc):
    bed(sc)
    _stays(sc, lambda s: setattr(s.fresing.carried, "level", -0.02))


def test_tipped_by_hand_stays_when_a_wheel_is_ticked_in_live_ground(sc):
    bed(sc)
    _stays(sc, lambda s: ops_soil.tick(s, [named(s, "WHEEL RL")]))


def test_tipped_by_hand_stays_on_the_terrain(sc):
    maker_terrain.set_up_test(sc)
    bed(sc)
    _stays(sc, lambda s: formwork(s, 50.0, "CONCRETE"))        # (another material for the bed itself fills it again, as on a floor)


# ---- films ------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("start, long_", [(1.0, 0.0), (0.0, 0.04), (0.0, 1.0), (0.4, 1.0)])
def test_a_fill_step_brings_what_it_says(sc, start, long_):
    it = formwork(sc)
    whole = ops_carried.look(sc, it).heaped
    a = film(sc)
    step(a, "FILL", it.uid, start, long_, 20.0)
    assert not bake(sc, a)
    assert at(sc, sc.frame_end)["in"]["FORMWORK"] == pytest.approx(0.2 * whole, rel=0.01)


def test_fills_that_overlap_and_one_too_many(sc):
    it = formwork(sc)
    a = film(sc)
    step(a, "FILL", it.uid, 0.2, 1.0, 30.0)
    step(a, "FILL", it.uid, 0.5, 1.0, 30.0, "WATER")
    step(a, "FILL", it.uid, 0.6, 1.0, 100.0)
    step(a, "FILL", it.uid, 90.0, 1.0, 100.0)             # far beyond the end of what matters
    bake(sc, a)
    s = at(sc, 76)
    assert abs(s["lost"]) < 1e-4 and s["heaps"] > 0.0


def test_built_again_and_after_a_change(sc):
    it = bed(sc)
    a = film(sc, TIPS, 3.0)
    bake(sc, a)
    want = [at(sc, f)["in"]["BED"] for f in (1, 40, 60, 76)]
    sc.frame_set(1)
    it.full = 20.0
    bake(sc, a)
    assert at(sc, 1)["in"]["BED"] == pytest.approx(FULL / 3, abs=0.01)
    sc.frame_set(1)
    it.full = 60.0
    bake(sc, a)
    assert [at(sc, f)["in"]["BED"] for f in (76, 40, 1, 60)] == [want[3], want[1], want[0], want[2]]


def test_part_of_the_film_shows_the_same(sc):
    """A render of pictures 50 to 76 shows what the whole film shows there."""
    bed(sc)
    bake(sc, film(sc, TIPS, 3.0))
    want = {f: at(sc, f)["in"]["BED"] for f in (50, 60, 76)}
    sc.frame_set(1)
    sc.frame_start = 50
    soil.prepare(sc)
    assert {f: at(sc, f)["in"]["BED"] for f in want} == pytest.approx(want, abs=1e-3)


@pytest.mark.parametrize("kind", ["FULL_COPY", "LINK_COPY"])
def test_a_copied_scene_has_its_own_choices(sc, kind):
    bed(sc)
    bake(sc, film(sc, TIPS, 3.0))
    want = {f: at(sc, f)["in"]["BED"] for f in (1, 40, 76)}
    sc.frame_set(1)
    bpy.ops.scene.new(type=kind)
    other = bpy.context.scene
    other.fresing.carried.parts[0].full = 10.0
    soil.prepare(other)
    assert at(other, 1)["in"]["BED"] == pytest.approx(FULL / 6, abs=0.01)
    assert {f: at(sc, f)["in"]["BED"] for f in want} == want


def test_a_load_is_hidden_with_its_part(sc):
    it = bed(sc)
    bake(sc, film(sc, (("Boom", 0.0, 0.2, 5.0),), 2.0))
    ob = named(sc, "BED")
    for f, off in ((1, False), (26, True)):
        ob.hide_render = off
        ob.keyframe_insert("hide_render", frame=f)
    soil.changed(sc)
    soil.prepare(sc)
    sc.frame_set(10)
    assert drawn(sc, it.uid) > 100
    sc.frame_set(40)
    assert drawn(sc, it.uid) == 0


def test_the_stream_is_drawn_when_the_hand_is_uneven(sc):
    """The band shows every row of the stream that has material in it, however fast the mouse went."""
    bed(sc, 80.0)
    soil.refresh(sc)
    turn(sc, Tailgate=-55)
    soil.refresh(sc)
    r, deg, worst = soil.run_of(sc), 0.0, 1.0
    for d in np.random.default_rng(1).choice([0.5, 1, 2, 4, 6], 16):
        deg = min(deg + d, 48.0)
        turn(sc, Tip=deg)
        now, old = r.now(sc), r.last_places
        hops = soil._hops(old, now)
        for k in range(1, hops + 1):
            r.sim.step(now if k == hops else soil._between(old, now, k / hops), soil.SETTLE_DT / hops)
        r.last_places = now
        st = [s for s in r.sim.world.streams() if s.much.sum() > 1e-3]
        rows = sum(len(s.born) for s in st)
        if rows >= 4:
            band = carried_draw.ribbons(st, carried_look.of("Gravel"), 0.02, r.sim.world.t)
            worst = min(worst, float((band[:, 0, 3] > 0).sum()) / rows)
    assert worst > 0.8


# ---- cleaning up ------------------------------------------------------------------------------------------------------------
def test_nothing_piles_up_in_the_file(sc):
    def count():
        return [len(x) for x in (bpy.data.objects, bpy.data.meshes, bpy.data.images, bpy.data.materials, bpy.data.node_groups)]
    seen = []
    for _ in range(3):
        bed(sc)
        ops_carried.add(sc, named(sc, "DRUM"), kind="CONCRETE", full=30.0)
        soil.refresh(sc)
        ops_carried.take_off(sc, 1)
        ops_carried.take_off(sc, 0)
        soil.refresh(sc)
        seen.append(count())
    assert seen[0] == seen[1] == seen[2]


def test_digs_off_again_leaves_live_ground_as_it_was(sc):
    it = ops_carried.add(sc, named(sc, "BUCKET"), full=0.0)
    assert len(sc.fresing.soil.parts) == 0
    it.digs = True
    it.digs = False
    assert len(sc.fresing.soil.parts) == 0


def test_digs_says_when_the_live_ground_does_not_know_the_bucket(sc):
    it = ops_carried.add(sc, named(sc, "BUCKET"), full=0.0)
    it.digs = True
    sc.fresing.soil.parts.clear()
    soil.changed(sc)
    soil.refresh(sc)
    assert not it.digs or soil.run_of(sc).said
