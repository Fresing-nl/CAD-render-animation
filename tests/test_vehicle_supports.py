"""Carry my model (task 0889d): blender/vehicle_supports.py. The sums: test_heavy_supports.py."""

SECS = 181      # until a run has recorded it (task 1022)
import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, transporter as T, transporter_ways as W, vehicle_supports as SU, vehicles as V)  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def world(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world, float)


def lowest(scene, ob):
    from fresing_render.blender import ground_drag as GD
    out = []
    for o, M, _lo, _hi, ev in GD._shapes(scene, GD.members(scene, [ob]).values()):
        P, _t = GD._mesh_arrays(o, ev)
        out.append((np.asarray(P) @ np.array(M)[:3, :3].T + np.array(M)[:3, 3])[:, 2].min())
    return min(out)


def gaps(scene, top):
    """Metres between the top of every stool and the load, by a ray up from it."""
    root = SU.load_of(scene, top)
    from fresing_render.blender import ground_drag as GD
    solids = [GD._Solid(o, M, bvh=GD._bvh(o.data)) for o, M, _a, _b, ev in GD._shapes(scene, GD.members(scene, [root]).values()) if not ev]
    from mathutils import Vector
    out = []
    for ob, p in SU.pieces_of(top):
        if p.kind != "stool" or p.size["sx"] or p.size["sy"]:
            continue
        at = ob.matrix_world @ Vector((0, 0, p.size["high"] - .03))
        best = np.inf
        for dx in (-.15, 0, .15):
            for dy in (-.15, 0, .15):
                for s in solids:
                    hit, loc, _n, _i = s.cast(s.mi @ (at + Vector((dx, dy, 0))), (s.mi.to_3x3() @ Vector((0, 0, 1))).normalized())
                    if hit:
                        best = min(best, (s.mw @ loc - at).z - .03)
        out.append(best)
    return out


@pytest.mark.parametrize("kind", ["ship_section", "monopile", "transition_piece", "jacket_foot", "transformer", "column", "bridge_beam", "tunnel_head"])
def test_every_load_of_our_own_is_lifted_only(scene, kind):
    ob = SU.add_load(scene, kind, (5.0, 3.0, 0.0), .4)
    was = world(ob)
    top = SU.carry(scene, ob)
    now = world(ob)
    assert np.allclose(now[:3, :3], was[:3, :3], atol=1e-5) and np.allclose(now[:2, 3], was[:2, 3], atol=2e-3), "it is only lifted"
    assert now[2, 3] - was[2, 3] > 1.4
    g = gaps(scene, top)
    assert all(-.002 < v < .03 for v in g), g
    assert SU.ties_of(top) and not SU.kept(top)["said"]
    it = SU.item_of(scene, top)
    assert T.loads(scene, it) == [ob, top]
    assert SU.take_off(scene, top)
    assert np.allclose(world(ob), was, atol=1e-5)
    assert not [o for o in scene.objects if o != ob and not o.name.startswith("FR lamp")] and not len(T.items(scene))


def test_a_machine_of_the_app_stands_on_stools(scene):
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_plain.step"), quality="draft") == {"FINISHED"}
    root = build.model_roots(scene)[0]
    was = world(root)
    scene.fresing.vehicle_support.tonnes = 40.0
    top = SU.carry(scene, root)
    assert SU.kept(top)["source"] == "typed"
    assert all(-.002 < v < .03 for v in gaps(scene, top))
    SU.take_off(scene, top)
    assert np.allclose(world(root), was, atol=1e-5)


def test_moving_the_transporter_moves_all_of_it(scene):
    ob = SU.add_load(scene, "transformer")
    top = SU.carry(scene, ob)
    it = SU.item_of(scene, top)
    a, b = world(ob), world(top)
    it.top.location.x += 5
    it.height = it.height + .2
    assert np.allclose(world(ob)[:3, 3] - a[:3, 3], (5, 0, .2), atol=1e-4)
    assert np.allclose(world(top)[:3, 3] - b[:3, 3], (5, 0, .2), atol=1e-4)


def test_a_moved_stool_fits_again_and_a_deleted_one_is_missed(scene):
    ob = SU.add_load(scene, "ship_section")
    top = SU.carry(scene, ob)
    one = next(o for o, p in SU.pieces_of(top) if p.kind == "stool" and p.size["high"] > .3)
    high = json.loads(one[SU.PIECE])["size"]["high"]
    one.location.y *= .55
    assert not SU.fit(scene, top)
    assert json.loads(one[SU.PIECE])["size"]["high"] < high - .02
    assert all(-.002 < v < .03 for v in gaps(scene, top))
    left = [o for o, p in SU.pieces_of(top) if p.kind == "stool" and p.at[1] > -.3]
    assert SU.remove_pieces(scene, left) == len(left)
    assert "tip" in SU.kept(top)["said"][0]


def test_pieces_are_added_one_by_one(scene):
    ob = SU.add_load(scene, "ship_section")
    top = SU.carry(scene, ob)
    n = len(SU.pieces_of(top))
    x = next(p.at[0] for _o, p in SU.pieces_of(top) if p.kind == "cross")
    assert len(SU.add_piece(scene, top, "stool", x, .9)) == 1
    assert len(SU.add_piece(scene, top, "stairs", x, 9)) == 1
    assert len(SU.add_piece(scene, top, "cross", x, 0)) >= 2
    m = len(SU.ties_of(top))
    assert len(SU.add_piece(scene, top, "chain", x + 1, 4)) == 1 and len(SU.ties_of(top)) == m + 1
    assert len(SU.pieces_of(top)) >= n + 4
    with pytest.raises(ValueError, match="stand on something"):
        SU.add_piece(scene, top, "stool", 40, 0)
    with pytest.raises(ValueError, match="tube"):
        SU.add_piece(scene, top, "saddle", x, 0)
    for how in ("wires", "straps", "none", "chains"):
        assert (SU.lash(scene, top, how) == 0) == (how == "none")


def film(scene, top):
    it = SU.item_of(scene, top)
    W.go(scene, it, [W.line(W.last(scene, it)[:2], np.array(W.last(scene, it)[:2]) + (25, 0))])
    SU.stands(scene, top)
    W.down(scene, it)
    return it, animation.bake(scene, animation.active(scene))


@pytest.mark.parametrize("kind", ["transition_piece", "column"])
def test_it_rides_along_and_is_left_on_stands(scene, kind):
    ob = SU.add_load(scene, kind)
    top = SU.carry(scene, ob)
    a, b = world(ob), world(top)
    it, got = film(scene, top)
    assert not got["warnings"], got["warnings"]
    bed = T.part_of(it.top, "body")
    rel = None
    fc = None
    for f in range(1, scene.frame_end + 1, 40):
        scene.frame_set(f)
        A, B, C = world(ob), world(top), world(bed)
        R = np.linalg.inv(A) @ B
        if rel is not None:
            assert np.abs(R - rel).max() < 2e-3, "the load never moves on its supports"
        rel = R
        fc = C
    end = world(ob)
    assert abs(end[0, 3] - a[0, 3] - 25) < .02
    low = T.machine(it.top)[1].t.low
    assert abs((end[2, 3] - a[2, 3]) - (low + .16 - it.height)) < .01, "it stands on its stands"
    assert fc[0, 3] - end[0, 3] > 5, "the transporter is out from under it"
    chain = SU.ties_of(top)[0][0]
    assert chain.hide_render
    scene.frame_set(1)
    assert not chain.hide_render
    from fresing_render.blender import drive as DR
    DR.still(scene)
    assert np.allclose(world(ob), a, atol=1e-4) and np.allclose(world(top), b, atol=1e-4)


def test_other_choices_of_the_transporter_keep_the_load_on_it(scene):
    ob = SU.add_load(scene, "column")
    top = SU.carry(scene, ob)
    it = SU.item_of(scene, top)
    was = world(ob)
    n = V.spec(it.top)["lines"]
    T.change(scene, it.top, lines=n + 4)
    assert SU.item_of(scene, top) == it and T.machine(it.top)[0].lines_long == n + 4
    assert np.allclose(world(ob), was, atol=1e-3)
    T.remove(scene, it)
    assert not SU.tops(scene) and abs(lowest(scene, ob)) < 1e-3


def test_onto_a_transporter_that_stands_there(scene):
    it = T.add(scene, lines=14, trains="two", beside="coupled", at=(30, 0, 0), heading=1.0)
    ob = SU.add_load(scene, "bridge_beam", long=20)
    top = SU.carry(scene, ob, it)
    assert SU.item_of(scene, top) == it and len(T.items(scene)) == 1
    d = world(ob)[:3, 0]
    assert abs(np.arctan2(d[1], d[0]) - 1.0) < 1e-3
    with pytest.raises(ValueError, match="already"):
        SU.carry(scene, SU.add_load(scene, "transformer"), it)
    SU.take_off(scene, top)
    assert len(T.items(scene)) == 1 and np.allclose(world(ob), np.eye(4), atol=1e-4)


def test_what_cannot_be_is_said(scene):
    with pytest.raises(ValueError, match="Select your model"):
        SU.carry(scene, None)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_plain.step"), quality="draft") == {"FINISHED"}
    root = build.model_roots(scene)[0]
    scene.fresing.vehicle_support.style = "saddles"
    with pytest.raises(ValueError, match="tube"):
        SU.carry(scene, root)
    assert not len(T.items(scene)) and not SU.tops(scene)


def test_the_buttons(scene):
    """What the panel's buttons do, one after the other, as a user presses them."""
    from fresing_render.blender import support_picture as P
    op = bpy.ops.fresing
    assert not op.supports_carry.poll() and not op.supports_off.poll()
    scene.cursor.location = (3.0, 4.0, 0.0)
    assert op.supports_load(kind="transformer", long=9.0) == {"FINISHED"}
    ob = bpy.context.view_layer.objects.active
    assert 8.8 < ob.dimensions.x < 10.5 and abs(world(ob)[0, 3] - 3) < 1e-5
    start = world(ob)
    scene.fresing.vehicle_support.tonnes = 90.0
    scene.fresing.vehicle_support.style = "beams"
    assert op.supports_carry() == {"FINISHED"}
    top = SU.current(bpy.context)
    assert SU.load_of(scene, top) == ob and SU.kept(top)["tonnes"] == 90 and SU.kept(top)["source"] == "typed"
    n = len(SU.pieces_of(top))
    assert op.supports_add(kind="stairs") == {"FINISHED"} and len(SU.pieces_of(top)) == n + 1
    assert op.supports_remove() == {"FINISHED"} and len(SU.pieces_of(top)) == n, "the new piece was selected"
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    assert op.supports_lash(how="none") == {"FINISHED"} and not SU.ties_of(top)
    assert op.supports_lash(how="chains") == {"FINISHED"} and len(SU.ties_of(top)) >= 4
    assert op.supports_fit() == {"FINISHED"} and op.supports_stands() == {"FINISHED"} and top[SU.STANDS].children
    img = P.draw(T.machine(SU.item_of(scene, top).top)[0], SU.kept(top)["rim"], SU.kept(top)["cog"], P.spots(p for _o, p in SU.pieces_of(top)))
    assert img.shape == (P.SIZE, P.SIZE, 4) and (img[..., 2] > .8).sum() > 100 and img[0, 0, 3] == 0
    assert op.supports_off() == {"FINISHED"} and np.allclose(world(ob), start, atol=1e-5)
    assert not SU.tops(scene) and not [o for o in scene.objects if SU.PIECE in o or SU.TIE in o]


def test_the_two_examples(scene):
    from fresing_render.blender import vehicle_supports_example as X
    a, top = X.left_behind(scene)
    X.section(scene, 60.0)
    assert not animation.bake(scene, a)["warnings"]
    from fresing_render.blender import transporter_load
    data = SU.kept(top)
    assert transporter_load.on_lines(scene, SU.item_of(scene, top))["load"] == pytest.approx(data["tonnes"] + data["extra"])
    assert X.loose(scene, top) < .002
    assert all(X.measure(scene, t)["gap"] < .03 and not X.measure(scene, t)["said"] for t in SU.tops(scene))
