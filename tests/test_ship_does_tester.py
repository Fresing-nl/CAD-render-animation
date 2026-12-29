"""What big ships do (task 0890f), tried by somebody who did not write it, from the owner's words: his own model as the load, ships that lie turned, steps
changed or deleted afterwards, and nothing going through anything. Everything here is invented."""
import math

import bpy
import numpy as np
import pytest
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from test_ship_scene import app, scene                                 # noqa: F401  (its set-up)

from fresing_render.blender import animation, build as BU, drive as DR, ship_example as X, ship_moves as S, ship_ways as W

SPLIT_FROM = "test_ship_scene"


# ------------------------------------------------------------------------------------------------- set-up and measures

def look(f):
    bpy.context.scene.frame_set(int(f))
    bpy.context.view_layer.update()


def steps(sc):
    a = animation.active(sc)
    return list(a.blocks) if a is not None else []


def ship(design="heavy_transport", at=(0, 0, 0), heading=0.0, tugs=0):
    it = W.put(bpy.context, design, at=at, heading=heading)
    it.tugs = tugs
    bpy.context.view_layer.update()
    return it


def on_deck(it, up=0.0):
    """The middle of her free deck, in the world."""
    lim = S.limits(it.top)
    x0, x1, y0, y1 = lim.free
    return it.top.matrix_world @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, lim.deck + up))


def block(sc, size, at, name="Block"):
    """A box, its underside's middle at ``at``."""
    ob = X._box(sc, name, size, Vector(at) + Vector((0, 0, size[2] / 2)), (.6, .6, .6, 1))
    bpy.context.view_layer.update()
    return ob


def machine(sc, at, turn=0.0):
    """A user's own model: empties in empties, a mirrored group, a hidden part that hangs far below, 30 x 12 x 12 m; its origin under its middle."""
    tops = []
    for name, up in (("Machine", None), ("Group", 0), ("Mirrored group", 1)):
        e = bpy.data.objects.new(name, None)
        sc.collection.objects.link(e)
        e.parent = tops[up] if up is not None else None
        tops.append(e)
    tops[2].scale = (1, -1, 1)
    for i in range(6):
        X._box(sc, f"Part {i}", (30, 12, 2), (0, 0, 1 + 2 * i), (.5, .5, .5, 1), tops[1 + i % 2])
    hidden = X._box(sc, "Hidden part", (3, 3, 30), (0, 0, -10), (1, 0, 0, 1), tops[1])
    hidden.hide_render = True
    hidden.hide_set(True)
    tops[0].location, tops[0].rotation_euler.z = at, turn
    bpy.context.view_layer.update()
    return tops[0]


def solid(obs, inv):
    """(points, triangles) of what these objects show, seen from ``inv``."""
    V, F, k = [np.zeros((0, 3))], [np.zeros((0, 3), int)], 0
    for o in obs:
        if o.type != "MESH" or not len(o.data.vertices) or o.hide_render or o.name.startswith("FR lamp"):
            continue
        P = np.empty(3 * len(o.data.vertices), "f4")
        o.data.vertices.foreach_get("co", P)
        V.append((np.c_[P.reshape(-1, 3), np.ones(len(P) // 3)] @ (inv @ np.array(o.matrix_world)).T)[:, :3])
        o.data.calc_loop_triangles()
        T = np.empty(3 * len(o.data.loop_triangles), "i4")
        o.data.loop_triangles.foreach_get("vertices", T)
        F.append(T.reshape(-1, 3) + k)
        k += len(V[-1])
    return np.concatenate(V), np.concatenate(F)


def whole(ob):
    return [ob, *ob.children_recursive]


def box(ob, root=None):
    P = solid(whole(ob), np.eye(4) if root is None else np.linalg.inv(np.array(root.matrix_world)))[0]
    return P.min(0), P.max(0)


def through(ob, others, root) -> list:
    """Names of ``others`` whose surface ``ob`` cuts, as they stand now."""
    inv = np.linalg.inv(np.array(root.matrix_world))
    V, F = solid(whole(ob), inv)
    tree, out = BVHTree.FromPolygons(V.tolist(), F.tolist()), []
    for o in others:
        P, T = solid([o], inv)
        if len(P) and (P.min(0) < V.max(0)).all() and (P.max(0) > V.min(0)).all() and tree.overlap(BVHTree.FromPolygons(P.tolist(), T.tolist())):
            out.append(o.name)
    return out


def hull(it):
    return list(S.parts(it.top).values())


def clashes(it, things, pictures) -> list:
    out = []
    for f in pictures:
        look(f)
        for ob in things:
            out += [(int(f), ob.name, n) for n in through(ob, hull(it), it.top)]
    return out


def largest_jump(obs, n, every=1):
    """The farthest any of them goes from one picture to the next (m)."""
    last, most = {}, 0.0
    for f in range(1, n + 1, every):
        look(f)
        for o in obs:
            p = np.array(o.matrix_world.translation)
            most = max(most, float(np.linalg.norm(p - last.get(o.name, p))) / every)
            last[o.name] = p
    return most


def places(sc):
    bpy.context.view_layer.update()
    return {o.name: (np.array(o.matrix_world), o.hide_render, o.rotation_mode, sorted(k for k in o.keys())) for o in sc.objects}


def changed(a, b) -> list:
    return [n for n in a if n not in b or np.abs(a[n][0] - b[n][0]).max() > 1e-4 or a[n][1:] != b[n][1:]] + [n for n in b if n not in a]


def part_of_step(sc, k):
    """The pictures of step ``k``: (first, last)."""
    b, fps = steps(sc)[k], sc.render.fps / sc.render.fps_base
    return int(b.start * fps) + 1, int((b.start + b.duration) * fps) + 1


# ------------------------------------------------------------------------------------------------- float on and off

@pytest.mark.parametrize("beside,turn", [(False, 30), (True, 30)])
def test_the_users_own_model_floats_on_a_ship_that_lies_turned(scene, beside, turn):
    it = ship(at=(500, -700, 0), heading=math.radians(37))
    load = machine(scene, it.top.matrix_world @ Vector((20, 95, -2)) if beside else on_deck(it), math.radians(turn))
    it.load = load
    W.float_on(scene, it)
    was = places(scene)
    got = X.built(bpy.context)
    n = got["frames"]
    assert not got["warnings"], got["warnings"]
    assert not clashes(it, [load], np.linspace(1, n, 25).astype(int))
    assert largest_jump([it.top, load], n, 5) < .3
    look(n)
    lo, hi = box(load, it.top)
    x0, x1, y0, y1 = S.limits(it.top).free
    assert abs(lo[2] - S.limits(it.top).deck - it.crib) < .02 and lo[0] > x0 and hi[0] < x1 and lo[1] > y0 and hi[1] < y1
    animation.clear_keys(scene)
    look(1)
    assert set(changed(was, places(scene))) <= {"Water on the deck", "Water over the side"}
    assert not bpy.data.actions


def test_building_twice_gives_the_same_film(scene):
    it, load = X.float_on(bpy.context, tugs=2)
    W.float_off(scene, it)
    films = []
    for at in (1, 700):
        n = X.built(bpy.context)["frames"]
        film = []
        for f in np.linspace(1, n, 9).astype(int):
            look(f)
            film.append([np.array(o.matrix_world) for o in (it.top, load, *S.help_of(scene, it.top, "TUG"))])
        films.append(np.array(film))
        look(at)
    assert np.abs(films[0] - films[1]).max() < 1e-4


def test_two_ships_each_take_their_own_load(scene):
    it, load = X.float_on(bpy.context, tugs=0)
    second = ship(at=(0, 300, 0))
    second.load = block(scene, (20, 10, 10), on_deck(second))
    W.float_on(scene, second)
    got = X.built(bpy.context)
    look(got["frames"])
    assert not got["warnings"]
    for q in (it, second):
        assert abs(box(q.load, q.top)[0][2] - S.limits(q.top).deck - q.crib) < .02


def test_the_tugs_are_out_of_the_way_when_she_comes_up_after_float_off(scene):
    """The load lies beside her, Float on, Float off: at the end two tugs stand in her hull."""
    it, _load = X.float_on(bpy.context, aboard=False)
    W.float_off(scene, it)
    n = X.built(bpy.context)["frames"]
    assert not clashes(it, S.help_of(scene, it.top, "TUG"), (n - 60, n))


def test_a_load_that_comes_in_over_the_stern_takes_no_tug_through_her_house(scene):
    it = ship(tugs=2)
    it.load = X.pontoon(scene, (-200, 0, -5), wide=20)
    W.float_on(scene, it)
    X.built(bpy.context)
    a, b = part_of_step(scene, 1)                                       # (until they have let go and gone off)
    assert not clashes(it, S.help_of(scene, it.top, "TUG"), np.linspace(a, b + 14 * 25, 16).astype(int))


@pytest.mark.parametrize("lies,side", [((170, 3, -3), "AUTO"), ((0, -90, -3), "ASTERN")])
def test_the_way_of_a_load_goes_round_her_house_and_her_towers(scene, lies, side):
    """It lies ahead of her bow; it lies to starboard and is to come in over the stern."""
    it = ship()
    it.side, it.load = side, block(scene, (40, 14, 10), lies)
    W.float_on(scene, it)
    X.built(bpy.context)
    a, b = part_of_step(scene, 1)
    assert not clashes(it, [it.load], np.linspace(a, b, 40).astype(int))


def test_a_load_that_stands_on_her_but_not_on_the_free_deck_is_refused_or_kept_out_of_her(scene):
    it = ship()
    lim = S.limits(it.top)
    it.load = block(scene, (12, 8, 6), (lim.free[1] + 8, 0, lim.deck))
    try:
        W.float_on(scene, it)
    except ValueError:
        return
    X.built(bpy.context)
    assert not clashes(it, [it.load], (1, 100))


def test_a_group_of_a_model_picked_in_the_load_field_floats_and_does_not_sink_with_her(scene):
    it = ship()
    top = machine(scene, on_deck(it))
    it.load = next(c for c in top.children if c.name == "Group")
    W.float_on(scene, it)
    n = X.built(bpy.context)["frames"]
    a, _b = part_of_step(scene, 1)
    look(a)
    assert abs(box(it.load)[0][2] + S.STATS[it.name]["draught"]) < .05          # afloat: as deep as it lies
    assert not clashes(it, [it.load], np.linspace(a, n, 8).astype(int))


def test_what_stands_on_the_load_goes_with_it_or_is_said(scene):
    it, load = X.float_on(bpy.context, tugs=0)
    crate = block(scene, (3, 3, 3), Vector(load.matrix_world.translation) + Vector((-18, 0, 9)), "Crate")
    way = np.array(crate.matrix_world.translation - load.matrix_world.translation)
    got = X.built(bpy.context)
    look(1)
    off = float(np.linalg.norm(np.array(crate.matrix_world.translation - load.matrix_world.translation) - way))
    assert off < .1 or got["warnings"], f"the crate hangs {off:.0f} m from its place on the load, and nothing is said"


def test_a_crate_on_her_deck_goes_along_when_its_group_has_things_ashore(scene):
    it, _load = X.float_on(bpy.context, tugs=0)
    lim = S.limits(it.top)
    group = bpy.data.objects.new("Cargo", None)
    scene.collection.objects.link(group)
    one = X._box(scene, "Crate", (2, 2, 2), (lim.free[0] + 5, 10, lim.deck + 1), (1, 1, 1, 1), group)
    X._box(scene, "Crate ashore", (2, 2, 2), (0, 200, 1), (1, 1, 1, 1), group)
    got = X.built(bpy.context)
    look(500)
    assert abs(box(one, it.top)[0][2] - lim.deck) < .02 or got["warnings"]


# ---- changed afterwards

def test_cribbing_changed_after_the_ready_move_still_reaches_the_load(scene):
    it, load = X.float_on(bpy.context, aboard=False, tugs=0)
    it.crib = 1.5
    look(X.built(bpy.context)["frames"])
    timber = S.help_of(scene, it.top, "CRIB")
    assert timber and abs(box(load, it.top)[0][2] - box(timber[0], it.top)[1][2]) < .05


def test_a_load_put_elsewhere_on_the_deck_afterwards_stands_on_its_timber(scene):
    it, load = X.float_on(bpy.context, tugs=0)
    load.location.x += 15
    bpy.context.view_layer.update()
    look(X.built(bpy.context)["frames"])
    (a, b), (c, d) = box(load, it.top), box(S.help_of(scene, it.top, "CRIB")[0], it.top)
    assert c[0] > a[0] - .1 and d[0] < b[0] + .1


def test_fewer_tugs_typed_afterwards_are_fewer_tugs(scene):
    it, _load = X.float_on(bpy.context, tugs=2)
    it.tugs = 1
    X.built(bpy.context)
    assert len(S.help_of(scene, it.top, "TUG")) == 1


@pytest.mark.parametrize("typed", ["", "Atlas"])
def test_her_steps_stay_hers_when_a_typed_name_is_blank_or_taken(scene, typed):
    it, _load = X.float_on(bpy.context, tugs=0)
    other = ship("wind_installer", at=(0, 400, 0))
    other.name = "Atlas"
    it.name = typed
    assert it.name not in ("", "Atlas") and {b.ship_of for b in steps(scene)} == {it.name}


def test_a_drive_of_the_load_after_it_was_floated_on_is_followed_or_said(scene):
    it = ship()
    load = machine(scene, (20, -100, -3))
    load[BU.PROP_KIND], load[BU.PROP_ROOT], it.load = "assembly", True, load
    W.float_on(scene, it)
    way = np.array(load.matrix_world.translation)[:2] + np.array([(0, 0), (60, 60.0)])
    DR.add_step(scene, DR.add(scene, load, way, z=-3.0))
    got = X.built(bpy.context)
    look(got["frames"])
    assert np.hypot(*(np.array(load.matrix_world.translation)[:2] - way[-1])) < 1 or got["warnings"]


def test_a_load_that_two_ships_share_is_carried_by_both_or_said(scene):
    """Off the first ship, then onto the second one."""
    it, load = X.float_on(bpy.context, tugs=0)
    animation.active(scene).blocks.clear()
    W.float_off(scene, it)
    second = ship(at=(0, 300, 0))
    second.load = load
    W.float_on(scene, second)
    got = X.built(bpy.context)
    assert got["warnings"] or not clashes(it, [load], (1, 100, 300))


# ---- refused, deleted

def test_a_refused_ready_move_leaves_everything_as_it_was(scene):
    it = ship()
    n = len(scene.objects)

    def refused(fn):
        was = places(scene)
        with pytest.raises(ValueError) as e:
            fn(scene, it)
        said = str(e.value)
        assert said[0].isupper() and len(said) > 20 and "\n" not in said
        return changed(was, places(scene)), said
    assert refused(W.float_on)[0] == refused(W.float_off)[0] == refused(W.legs_down)[0] == []
    it.load = machine(scene, on_deck(it))
    it.load_draught = 30
    assert refused(W.float_on)[0] == []
    it.load_draught, it.side, it.load.scale = 0, "ASTERN", (1, 2.6, 1)
    bpy.context.view_layer.update()
    assert refused(W.float_on)[0] == [], "the load was lifted onto timber that never came"
    assert not steps(scene) and len(scene.objects) == n + 10


def test_a_load_that_hangs_high_over_her_is_said_so(scene):
    it = ship()
    it.load = block(scene, (20, 10, 10), (0, 0, 55))
    with pytest.raises(ValueError) as e:
        W.float_on(scene, it)
    assert "Type a smaller Lies deep" not in str(e.value)               # 3 m is not its fault: it hangs 50 m over her deck


@pytest.mark.parametrize("what", ["load", "tug", "timber", "line", "ship"])
def test_things_deleted_by_hand_do_not_break_build_stop_or_remove(scene, what):
    it, load = X.float_on(bpy.context, aboard=False, tugs=2)
    X.built(bpy.context)
    look(400)
    root = it.top
    gone = {"load": whole(load), "tug": whole(S.help_of(scene, root, "TUG")[0]), "timber": S.help_of(scene, root, "CRIB"), "line": S.help_of(scene, root, "LINE")[:1],
            "ship": [o for o in whole(root)]}[what]
    for o in gone:
        bpy.data.objects.remove(o)
    X.built(bpy.context)
    look(500)
    animation.clear_keys(scene)
    look(1)
    W.remove(scene, scene.fresing.big_ships[0])
    assert not [o.name for o in scene.objects if S.HELP in o], "her tugs and lines are left, and no button takes them out"


# ------------------------------------------------------------------------------------------------- roll on

def test_two_vans_drive_aboard_a_ship_that_lies_turned(scene):
    it = W.put(bpy.context, "car_carrier", at=(300, -200, 0), heading=math.radians(37))
    vans = X.vans(bpy.context, it, many=2)
    W.roll_on(bpy.context, it)
    got = X.built(bpy.context)
    assert not got["warnings"]
    look(got["frames"])
    deck = S.layout(it.top).size()
    for v in vans:
        lo, hi = box(v, it.top)
        assert lo[0] > deck.stern + 15 and abs(lo[1] + hi[1]) / 2 < S.layout(it.top).beam / 2 - 2


def test_a_transporter_that_rolls_on_stays_in_her(scene):
    """0889's transporter drives from the ramp straight across the car deck, out through her side and ends in the water."""
    from fresing_render.blender import transporter as T
    it = W.put(bpy.context, "car_carrier")
    van = X.vans(bpy.context, it, many=1)[0]
    at = van.matrix_world.translation - Vector((3, 3, 0))
    for o in whole(van):
        bpy.data.objects.remove(o)
    t = T.add(scene, at=tuple(at), heading=math.radians(45), lines=6)
    bpy.context.view_layer.update()
    t.top.select_set(True)
    W.roll_on(bpy.context, it)
    look(X.built(bpy.context)["frames"])
    lo, hi = box(t.top, it.top)
    half = S.layout(it.top).beam / 2
    assert lo[1] > -half and hi[1] < half and lo[2] > 4, (lo.round(1), hi.round(1))


def test_more_cars_than_fit_do_not_end_in_one_another(scene):
    it = W.put(bpy.context, "car_carrier")
    vans = X.vans(bpy.context, it, many=8)
    try:
        W.roll_on(bpy.context, it)
    except ValueError:
        return
    got = X.built(bpy.context)
    look(got["frames"])
    B = [box(v, it.top) for v in vans]
    into = [(i, j) for i in range(8) for j in range(i + 1, 8) if (B[i][0] < B[j][1] - .05).all() and (B[j][0] < B[i][1] - .05).all()]
    assert not into or got["warnings"], into


def test_a_refused_roll_on_leaves_the_ramp_as_it_was(scene):
    """A roll-on ship with a stern ramp: refused, and her ramp hangs down in the project without a step to undo."""
    it = W.put(bpy.context, "roro")
    X.vans(bpy.context, it, many=1)
    was = places(scene)
    try:
        W.roll_on(bpy.context, it)
    except ValueError:
        assert not changed(was, places(scene))


def test_a_van_with_nothing_under_it_stands_on_the_car_deck_at_the_end_or_it_is_said(scene):
    it = W.put(bpy.context, "car_carrier")
    van = X.vans(bpy.context, it, many=1)[0]
    bpy.data.objects.remove(bpy.data.objects["Quay"])
    bpy.context.view_layer.update()
    try:
        W.roll_on(bpy.context, it)
    except ValueError:
        return
    got = X.built(bpy.context)
    look(got["frames"])
    p = van.matrix_world.translation
    hit, at, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), p + Vector((0, 0, 3)), Vector((0, 0, -1)), distance=9)
    low = box(van)[0][2]
    inside = through(van, hull(it), it.top)
    assert not inside or got["warnings"], f"the van ends {low:.1f} m over the water, in the deck: {inside}"


# ------------------------------------------------------------------------------------------------- legs, gangway, parts

def test_legs_down_and_up_again(scene):
    it = ship("wind_installer")
    it.bed = 40
    W.legs_down(scene, it)
    W.legs_down(scene, it, air=0)
    got = X.built(bpy.context)
    legs = [S.parts(it.top)[n] for n in next(w for w in S.works(it.top) if w.kind == "legs").values]
    assert not got["warnings"] and largest_jump([it.top, *legs], got["frames"], 3) < .3
    look(part_of_step(scene, 0)[1])
    assert abs(it.top.matrix_world.translation.z - 8) < .02 and all(abs(box(o)[0][2] + 40) < .05 for o in legs)
    look(got["frames"])
    assert abs(it.top.matrix_world.translation.z) < .02


def test_a_ship_that_stands_on_her_legs_does_not_push_them_through_the_seabed(scene):
    it = ship("wind_installer")
    it.bed = 40
    W.legs_down(scene, it)
    W.add_step(scene, it, "SINK", 10.0, down=1.0, heel=5.0)
    got = X.built(bpy.context)
    look(got["frames"])
    legs = [S.parts(it.top)[n] for n in next(w for w in S.works(it.top) if w.kind == "legs").values]
    assert got["warnings"] or min(box(o)[0][2] for o in legs) > -40.1


def test_legs_that_are_too_short_go_down_as_far_as_it_says(scene):
    it = ship("wind_installer")
    it.bed = 90
    W.legs_down(scene, it)
    got = X.built(bpy.context)
    legs = [S.parts(it.top)[n] for n in next(w for w in S.works(it.top) if w.kind == "legs").values]
    look(1)
    was = box(legs[0])[0][2]
    look(got["frames"])
    assert any("end over the seabed" in w for w in got["warnings"]) and box(legs[0])[0][2] < was - 40


def test_a_gangway_follows_a_spot_that_moves_or_says_so(scene):
    it = ship("service_ship")
    W.gangway_out(scene, it)
    spot = it.gangway_to
    for f, up in ((1, 0.0), (400, 4.0)):
        spot.location.z += up
        spot.keyframe_insert("location", frame=f)
    look(1)
    got = X.built(bpy.context)
    nodes = list(next(w for w in S.works(it.top) if w.kind == "gangway").values)
    tip = Vector(S.gangway_tip(it.top, nodes)) - Vector(S.moves(it.top)[nodes[2]][0])
    look(500)
    off = (S.parts(it.top)[nodes[2]].matrix_world @ tip - spot.matrix_world.translation).length
    assert off < .1 or got["warnings"], f"{off:.1f} m from the spot, and nothing is said"


def test_every_part_goes_to_work_and_back(scene):
    it = ship("bulk_carrier")
    for w in S.works(it.top):
        if w.kind in ("legs", "gangway"):
            continue
        a = animation.active(scene)
        if a is not None:
            a.blocks.clear()
        for share in (50, 100, 0):
            W.add_step(scene, it, "PART", 4.0, part=w.title, share=share)
        got = X.built(bpy.context)
        mine = [S.parts(it.top)[n] for n in w.values]
        look(1)
        was = [np.array(o.matrix_world) for o in mine]
        look(200)
        assert max(np.abs(np.array(o.matrix_world) - m).max() for o, m in zip(mine, was)) > .3, w.title
        look(got["frames"])
        assert max(np.abs(np.array(o.matrix_world) - m).max() for o, m in zip(mine, was)) < 1e-3 and not got["warnings"], w.title


def test_folding_hatch_covers_do_not_open_through_the_booms_that_lie_over_them(scene):
    from fresing_render.blender import boats as BB
    it = ship("bulk_carrier")
    BB.change(scene, it.top, deck_cover="lift")
    W.hatches_open(scene, it)
    got = X.built(bpy.context)
    look(got["frames"])
    P = S.parts(it.top)
    booms = [o for n, o in P.items() if "crane_boom" in n]
    root = np.linalg.inv(np.array(it.top.matrix_world))
    into = []
    for n, o in P.items():
        if n.startswith("hatch_") and len(o.data.vertices):
            V, F = solid([o], root)
            tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
            into += [(n, b.name) for b in booms if tree.overlap(BVHTree.FromPolygons(*(q.tolist() for q in solid([b], root))))]
    assert booms and (not into or got["warnings"]), into


# ------------------------------------------------------------------------------------------------- the sea, and many objects

def test_a_ship_that_does_not_lie_at_the_level_of_the_sea_is_said(scene):
    from fresing_render.blender import float_example
    it, _load = X.float_on(bpy.context, aboard=False, tugs=0)
    float_example.sea(scene, 3.0, level=4.0, still=True)
    bpy.context.view_layer.update()
    got = X.built(bpy.context)
    look(1)
    assert got["warnings"] or abs(it.top.matrix_world.translation.z - 4) < .5


def test_build_goes_over_a_project_with_many_objects_once_not_once_for_each(scene):
    """3,000 loose things: 2 s, 6,000: 9 s on the 4-core test machine."""
    from fresing_render.blender import tree_maps
    X.float_on(bpy.context, tugs=0)
    made = []
    for many in (0, 200):
        for i in range(many):
            o = bpy.data.objects.new(f"Loose {i}", bpy.data.meshes["Pontoon post"])
            o.location = (300 + i, 0, 5)
            scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        was = tree_maps.SCANS[0]
        X.built(bpy.context)
        made.append(tree_maps.SCANS[0] - was)
    assert made[1] < made[0] + 20, made


def test_undo_takes_a_ready_move_back(scene):
    bpy.ops.fresing.big_ship_add(design="heavy_transport")
    load = block(scene, (20, 10, 10), (0, -90, -3))
    for o in bpy.context.selected_objects:
        o.select_set(False)
    load.select_set(True)
    bpy.context.view_layer.objects.active = load
    assert bpy.ops.fresing.big_ship_load() == {"FINISHED"}
    bpy.ops.ed.undo_push(message="before")
    was = places(bpy.context.scene)
    assert bpy.ops.fresing.big_ship_way(what="ON") == {"FINISHED"}
    bpy.ops.ed.undo_push(message="float on")
    assert len(steps(bpy.context.scene)) == 3
    bpy.ops.ed.undo()
    assert not changed(was, places(bpy.context.scene)) and not steps(bpy.context.scene)
    assert Matrix(bpy.data.objects["Block"].matrix_world).translation.y == pytest.approx(-90)
