"""0890f – independent checks of float-on loads, turned ships, changed steps and deletion."""

SECS = 187      # until a run has recorded it (task 1022)

import math

import bpy
import numpy as np
import pytest
from mathutils import Vector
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
