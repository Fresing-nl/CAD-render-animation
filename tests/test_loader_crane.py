"""A truck crane lifts something (task 0897b), in a project: the crane's pieces, the steps, Build, the slings, Stop."""
import math
import os

import bpy
import numpy as np
import pytest

import fresing_render
import loader_scenes as S
from fresing_render.blender import animation as AN, key_states as KS, loader_crane as LC, loader_crane_gear as G, ops_loader_crane as O, vehicles as B


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = os.environ.get("FRESING_TEST_VEHICLES") or str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(app):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S.ground(bpy.context.scene)
    return bpy.context.scene


def at(scene, f):
    scene.frame_set(f)
    bpy.context.view_layer.update()


def seat(root):
    """Where the ring lies in the hook, in the world."""
    c = LC.of(root).crane
    st = LC.L.ready_row(c)
    st.a[:], st.b[:], st.ext[:] = 1.0, -.2, .3                               # the hook hangs free
    own = np.linalg.inv(LC.M.poses(c, st)["hook"][0]) @ np.r_[LC.M.seats(c, st)[0], 1.0]
    return (np.array(LC.pieces_of(root)["hook"].matrix_world) @ own)[:3]


def bones(ob):
    """An object's points as they are drawn now."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    P = np.empty(3 * len(me.vertices), "f4")
    me.vertices.foreach_get("co", P)
    ev.to_mesh_clear()
    return P.reshape(-1, 3) @ np.array(ob.matrix_world)[:3, :3].T + np.array(ob.matrix_world)[:3, 3]


def test_a_crane_gets_pieces_that_move_and_loses_them(scene):
    root = S.truck(scene, ready=False)
    assert not LC.pieces_of(root) and not LC.is_ready(root) and LC.truck_of(root) == root and LC.trucks(scene) == [root]
    many = sum(len(o.data.polygons) for o, _m in B.solid(root))
    LC.make_ready(scene, root)
    have = LC.pieces_of(root)
    assert {"column", "main", "outer", "hook", "leg_r", "foot_l"} <= set(have) and any(k.startswith("hose") for k in have)
    assert sum(len(o.data.polygons) for o, _m in B.solid(root)) < many                     # the arm is no longer part of the truck
    assert all(o.parent == root and all(o.lock_location) for o in have.values())
    again = LC.pieces_of(root)
    B.change(scene, root, paint={**B.spec(root)["paint"], "cab": "#AA3311"} if "cab" in B.spec(root)["paint"] else B.spec(root)["paint"])
    assert LC.pieces_of(root) == again                                       # paint makes nothing anew
    B.change(scene, root, crane_size="xs")
    assert set(LC.pieces_of(root).values()) and all(o[LC.KEY] == LC.M.key_of(LC.of(root).v) for o in LC.pieces_of(root).values())
    B.change(scene, root, crane_pose="folded")
    assert not LC.pieces_of(root) and not [o for o in scene.objects if LC.BODY in o]


def test_one_lift_ends_where_it_was_told_and_stop_puts_all_back(scene):
    root = S.truck(scene, "m")
    ob = S.box("Pump", S.beside(root, -1.0, 3.2), (1.2, .8, 1.0), .5)
    to = S.on_bed(scene, root, ob, 3.0)
    before = {o.name: np.array(o.matrix_world) for o in scene.objects}
    a, b, why = O.lift(scene, root, ob, to, math.radians(30))
    assert why == "" and [x.crane_job for x in a.blocks] == ["LIFT", "FOLD"] and 30 < b.duration < 80
    info = AN.bake(scene, a)
    assert info["warnings"] == [] and "no lifting plan" in LC.estimate(b)      # (said at the click and in the step, not at every Build)
    f = [AN.frame_of(a, x.start) for x in a.blocks]
    have = LC.pieces_of(root)
    ring = next(o for o in scene.objects if G.MARK in o and o.name.endswith("ring"))
    slings = next(o for o in scene.objects if G.MARK in o and o.name.endswith("slings"))
    held = 0
    for q in range(f[0], f[1], 12):
        at(scene, q)
        P, C = S.middle(ob), seat(root)
        if P[2] > .02 and abs(P[2] - to[2]) > .02:                           # in the air
            R = np.array(ring.matrix_world)
            top = (R @ np.r_[0, 0, G.G.link_for(LC.of(root).crane.k)[1], 1])[:3]
            assert np.linalg.norm(top - C) < .02, (q, top, C)           # the ring hangs in the hook
            assert np.hypot(*(P - C)[:2]) < .25                            # the thing under it, but for its swing
            low = bones(slings)
            assert low[:, 2].max() < C[2] + .02
            held += 1
        # every hose ends on its two pieces: no point far from the crane
        far = LC.of(root).crane.S.main + LC.of(root).crane.longest + 1
        for k, o in have.items():
            if k.startswith("hose"):
                H = bones(o)
                assert len(H) and np.linalg.norm(H - np.array(have["column"].matrix_world)[:3, 3], axis=1).max() < far
    assert held > 8
    at(scene, f[1])
    assert np.allclose(S.middle(ob), to, atol=.005) and abs(S.heading(ob) - (.5 + math.radians(30))) < .003
    at(scene, scene.frame_end)
    for k, o in have.items():                                                 # folded for the road, as it began
        assert np.allclose(np.array(o.matrix_world), before[o.name], atol=.004), k
    AN.clear_keys(scene)
    bpy.context.view_layer.update()
    assert {o.name for o in scene.objects} == set(before)
    for o in scene.objects:
        if "Beacon" not in o.name:                                            # (it turns by itself)
            assert np.allclose(np.array(o.matrix_world), before[o.name], atol=1e-5), o.name


def test_several_things_one_after_another_and_one_on_the_other(scene):
    root = S.truck(scene, "m")
    obs = [S.box(f"Crate {i}", S.beside(root, -2.0 - 1.3 * i, 3.0), (1.0, .8, .6)) for i in range(2)]
    a, b, why = O.lift(scene, root, obs[0], S.on_bed(scene, root, obs[0], 3.0))
    assert not why
    run = LC.after(scene, a)
    top = S.on_bed(scene, root, obs[1], 3.0)
    a, b, why = O.lift(scene, root, obs[1], (*top[:2], top[2] + .6))
    assert not why, why
    assert [x.crane_job for x in a.blocks] == ["LIFT", "LIFT", "FOLD"] and "Crate 0" in run.worlds
    assert a.blocks[1].duration < a.blocks[0].duration                        # the crane stands ready already
    # put on the time line at a moment (task 0856a), a step has the length it gets there: the ones before it count
    for x in a.blocks:
        same = KS.Thing("TRUCK_CRANE", {k: tuple(getattr(x, k)) if k == "crane_to" else getattr(x, k) for k in ("crane_job", "crane_truck", "crane_thing", "crane_to", "crane_turn")})
        assert abs(KS.sized(scene, a, same, x.start - .05).seconds - x.duration) < .05, x.crane_job
    assert len(a.blocks) == 3
    AN.bake(scene, a)
    at(scene, scene.frame_end)
    assert abs(S.middle(obs[1])[2] - S.middle(obs[0])[2] - .6) < .005
    assert G.G.STRAPS and all(LC.gear_of(x, o) == "STRAPS" for x, o in zip(a.blocks, obs))
    # the order can be changed: then the upper one comes first, onto nothing, and the lower one is refused in words
    AN.clear_keys(scene)
    a.blocks.move(1, 0)
    info = AN.bake(scene, a)
    assert any("Crate" in w for w in info["warnings"])


def test_a_refusal_changes_nothing(scene):
    root = S.truck(scene, "s", ready=False)
    ob = S.box("Block", S.beside(root, -1.0, 3.0), (1.0, 1.0, 1.0))
    a, b, why = O.lift(scene, root, ob, S.beside(root, 0.0, 40.0))
    assert why.startswith("Too far") and b is None
    assert not LC.is_ready(root) and not LC.pieces_of(root) and not len(scene.fresing.animations)
    a, b, why = O.lift(scene, root, ob, S.on_bed(scene, root, ob, 3.0))
    assert not why
    old = tuple(b.crane_to)
    _a, _b, why = O.lift(scene, root, ob, S.beside(root, 0.0, 40.0), step=(a, b))
    assert why and tuple(b.crane_to) == old
    b.crane_weight = 60.0
    assert "Too heavy" in LC.try_out(scene, a, b)
    assert "truck itself" in LC.check_thing(scene, root, LC.pieces_of(root)["hook"])
    assert LC.check_thing(scene, root, None)


def test_the_words_when_something_is_gone(scene):
    root = S.truck(scene, "s")
    ob = S.box("Block", S.beside(root, -1.0, 3.0), (.6, .6, .6))
    a, b, why = O.lift(scene, root, ob, S.beside(root, 1.0, 3.2))
    assert not why
    assert LC.problem(scene, b) == "" and LC.label(b) == "Lift Block"
    bpy.data.objects.remove(ob)
    assert "pick another thing" in LC.problem(scene, b)
    info = AN.bake(scene, a)
    assert any("Block" in w for w in info["warnings"])
    AN.clear_keys(scene)
    B.change(scene, root, crane_pose="work")
    assert "another way of standing" in LC.problem(scene, b)


def test_only_folded_again(scene):
    root = S.truck(scene, "s")
    ob = S.box("Block", S.beside(root, -1.0, 3.0), (.6, .6, .6))
    a, _b, why = O.lift(scene, root, ob, S.beside(root, 1.0, 3.2))
    bpy.context.view_layer.objects.active = root
    assert bpy.ops.fresing.crane_plain() == {"FINISHED"}
    assert not len(a.blocks) and not LC.pieces_of(root)


@pytest.mark.parametrize("kind", ["CHAINS", "STRAPS", "FORK"])
def test_every_gear_holds(scene, kind):
    root = S.truck(scene, "s")
    ob = S.box("Thing", S.beside(root, -1.5, 3.0), (1.2, .8, .9))
    a, b, why = O.lift(scene, root, ob, S.beside(root, .8, 3.0))
    b.crane_gear = kind
    why = LC.try_out(scene, a, b)
    assert not why, why
    AN.bake(scene, a)
    sets = [o for o in scene.objects if G.MARK in o]
    assert len(sets) == (1 if kind == "FORK" else 3)
    at(scene, AN.frame_of(a, b.start + b.duration * .72))
    P = np.concatenate([bones(o) for o in sets])
    assert np.linalg.norm(P - seat(root), axis=1).min() < .08
    assert P[:, 2].min() < S.middle(ob)[2] + (1.0 if kind == "CHAINS" else .08)      # it reaches down to its corners, or right under it


def test_winch_on_a_straight_truck_checks_first_then_winds_and_resets(scene, monkeypatch):
    from dataclasses import replace
    from fresing_render.core import vehicles as V

    sp = V.change(V.new("truck", design="truck_site"), axles="8x4", body="flat", crane="stiff",
                  crane_at="behind_cab", crane_size="s25", crane_extensions=3)
    root = B.add(scene, sp)
    LC.make_ready(scene, root)
    bpy.context.view_layer.update()
    ob = S.box("Crate", S.beside(root, -1.6, 5.4), (1.2, .8, 1.), .2)
    to = S.on_bed(scene, root, ob, 4.2)
    truck = LC.of(root)
    with monkeypatch.context() as patch:
        short = replace(truck, crane=replace(truck.crane, stock=10.))
        patch.setattr(LC, "of", lambda root: short)
        _, step, why = O.lift(scene, root, ob, to)
        assert "rope" in why and step is None
        assert not len(scene.fresing.animations) and not AN.has_keys(scene)
    have = LC.pieces_of(root)
    slot = B._slot(have["coil"].modifiers[LC.TUBE], "Length")
    full = slot.value
    a, b, why = O.lift(scene, root, ob, to)
    assert not why and len(a.blocks) == 1
    m = LC.work_out(scene, a, b, AN.fps_of(a)).motion
    assert LC.L.is_folded(truck.crane, m.last)
    start = AN.frame_of(a, b.start)
    assert not AN.bake(scene, a)["warnings"]
    i = start + m.marks["there"]
    at(scene, i)
    length = slot.value
    head = np.array(have["head"].matrix_world)
    block = have["block"].matrix_world.translation.copy()
    at(scene, start + m.marks["leaves"] + 70)
    rise = have["block"].matrix_world.translation.z - block.z
    assert rise > 1 and np.allclose(head, have["head"].matrix_world, atol=1e-5)
    assert slot.value - length == pytest.approx(4 * rise, abs=.015)
    for f in range(i, start + m.marks["stands"], 25):
        at(scene, f)
        head, block = (have[k].matrix_world.translation for k in ("head", "block"))
        assert (head.xy - block.xy).length < .001
        assert np.min(np.linalg.norm(bones(have["coil"]) - have["leave"].matrix_world.translation, axis=1)) < .012
    at(scene, scene.frame_end)
    assert np.allclose(S.middle(ob), to, atol=.005)
    at(scene, i)
    AN.clear_keys(scene)
    bpy.context.view_layer.update()
    assert slot.value == pytest.approx(full, abs=.001)
