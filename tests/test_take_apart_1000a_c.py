"""Task 1000a: what the independent tester found – undo and redo with a view shown, a film whose joints stand elsewhere
than in the window, a step that starts inside another piece, pieces without a clear way, texts that were out of date."""

SPLIT_FROM = "test_take_apart_1000a"

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import steel  # noqa: E402
import take_apart_models as T  # noqa: E402
from fresing_render.blender import animation, freeways, joints, ops_instructions, xview_touch, xviews  # noqa: E402
from take_apart_set import addon, go_to, load, movie, view  # noqa: E402,F401


def places(sc, f=None):
    if f is None:
        T._update()
    else:
        sc.frame_set(f)
    return {o.name: np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def off(a, b, names=None) -> list:
    """The parts that stand more than 0.05 mm apart in the two."""
    return [(n, round(float(np.abs(a[n] - b[n]).max()), 4)) for n in (names or a) if np.abs(a[n] - b[n]).max() > 5e-5]


def driver(sc):
    return next(j for j in sc.fresing.joints if not j.follows)


def steel_and_named(sc, f0, f1, closed, under=None):
    got = steel.film(sc, f0, f1, closed, under=under)
    real = {frozenset(k[:2]) for k in got["pairs"] if not k[4]}
    return real, {frozenset((m.a, m.b)) for m in xview_touch.LAST}


@pytest.mark.parametrize("name,kind", [("crane_stack", "LEVELS"), ("luffer", "REALISTIC"), ("spindle", "REALISTIC")])
def test_undo_redo_and_shown_0_puts_every_part_home(name, kind):
    """Explode, Ctrl+Z, Ctrl+Y, Shown 0 %: the cylinder's and the spindle's parts stayed out; the film after it is the
    window's too."""
    sc, target = T.MODELS[name](load)
    v = view(sc, target, kind)
    rest = places(sc)
    bpy.ops.ed.undo_push(message="before")
    xviews.explode(sc, v)
    full = places(sc)
    bpy.ops.ed.undo_push(message="Explode")
    bpy.ops.ed.undo()
    assert not off(places(bpy.context.scene), rest)
    bpy.ops.ed.redo()
    sc = bpy.context.scene
    v = sc.fresing.exploded_views[0]
    assert not off(places(sc), full)
    xviews.state().shown = 0.0
    assert not off(places(sc), rest)
    movie(sc, v)
    assert not off(places(sc, 1), rest) and not off(places(sc, 51), full)


@pytest.mark.parametrize("name,kind,value,one", [("crane_stack", "LEVELS", 0.5, ""), ("luffer", "LEVELS", -0.4, ""),
                                                 ("crane_stack", "REALISTIC", 0.5, "HYDRAULIC CYLINDER.ASM")])
def test_a_joint_step_before_the_view_plays_what_the_window_shows(name, kind, value, one):
    """The joints stand elsewhere when the view starts than at Build: the pieces go where the window has them with the
    joint at that value (they went along the ways of the pose at Build)."""
    sc, target = T.MODELS[name](load)
    v = view(sc, target, kind)
    if one:
        r = xviews.row_of(v, xviews.uid_of(T.ob(sc, one)), make=True)
        r.together, r.order_only = r.uid, True
    j = driver(sc)
    to, jname = joints.get_value(j) + value, j.name
    f = movie(sc, v, before=[(jname, to, 1.0)])["xview_at"]
    film = places(sc, f + 50)
    animation.clear_keys(sc)
    joints.set_value(sc.fresing.joints[jname], to)
    T._update()
    xviews.show(sc, 1.0)
    assert not off(places(sc), film)


@pytest.mark.parametrize("a,z", [(30, 70), (70, 10)])
def test_a_step_that_starts_inside_another_piece_is_named(a, z):
    """A bolt moved by hand into the base plate, the step from 30 %: it is in the plate at the first frame already. The
    frame Build names is one that shows it."""
    sc, target = T.crane_stack(load)
    v = view(sc, target)
    rest = places(sc)
    bolt = T.ob(sc, "ISO 4017 M30 x 120 - 8.8 HDG")
    r = xviews.row_of(v, xviews.uid_of(bolt), make=True)
    r.offset, r.spread_at = (0.41, -0.09, -0.25), v.spread
    r.win_set, r.win_start, r.win_end = True, 0.0, 100.0
    movie(sc, v, a, z)
    obs = steel.parts(sc)
    c = steel.Count(sc, obs)
    c.close(np.array([rest[o.name] for o in obs]))

    def meeting(f):
        sc.frame_set(f)
        return {frozenset((c.names[i], c.names[k])) for i, k, _v, was in c.at(c.places()) if not was}
    named = {frozenset((m.a, m.b)): m.t for m in xview_touch.LAST}
    assert meeting(1) and meeting(1) <= set(named), (meeting(1), named)
    assert all(p in meeting(t) for p, t in named.items()), named


def test_a_boss_between_two_rays_is_seen_and_a_piece_without_a_way_stays():
    """The tracks' beam went through the main frame's flange (a boss of 90 mm on a beam of 2 m), the cover of a way
    cover through its neighbour: a way called free is looked at once more with a finer net."""
    for name in ("test_waycover_b.step", "test_tracksets.step"):
        sc = load(name)
        v = view(sc)
        movie(sc, v)
        real, named = steel_and_named(sc, 1, 51, 1)
        assert not real and not named, (name, real, named)


def test_a_piece_that_ends_after_the_others_of_its_round_waits_for_them():
    sc = load("test_flex_chains_a.step")
    v = view(sc)
    movie(sc, v)
    real, named = steel_and_named(sc, 1, 51, 1)
    assert real <= named, real - named


def test_a_machine_in_its_cabinet_starts_with_the_cabinet():
    """The mill in its cabinet: with the base as the one that stays, half of the machine found no way out."""
    sc = load("test_mill_cabinet.step")
    v = view(sc)
    freeways.result(sc, v)
    plan = xviews.plan_of(sc, v)
    out = sum(1 for o, _w in plan.values() if np.linalg.norm(o) > 1e-6)
    assert out > 40, (out, len(plan), freeways.start_text(sc, v))


def test_a_nut_turns_round_its_own_axis_at_every_frame():
    """A nut whose CAD origin lies 0.7 m beside its axis: between two keys it swung 12 mm out of its bolt."""
    sc = load("test_ball_ends_a.step")
    v = view(sc)
    movie(sc, v)
    real, named = steel_and_named(sc, 1, 51, 1)
    nuts = [o for o in steel.parts(sc) if "LOCK NUT" in o.name]
    assert nuts and not real, (real, named)
    P = {f: places(sc, f) for f in range(1, 52)}
    mids = {o.name: np.array([o.bound_box[0], o.bound_box[6]]).mean(axis=0) for o in nuts}
    for n, m in mids.items():
        way = np.array([P[f][n][:3, :3] @ m + P[f][n][:3, 3] for f in range(1, 52)])
        d = way[-1] - way[0]
        if np.linalg.norm(d) < 1e-6:
            continue
        d = d / np.linalg.norm(d)
        beside = (way - way[0]) - np.outer((way - way[0]) @ d, d)
        assert np.abs(beside).max() < 1e-3, (n, np.abs(beside).max())


def test_a_second_view_after_a_joint_step_leaves_the_first_ones_parts():
    """View A stays at 100 %, a joint moves, view B of a sub-assembly plays: what is no piece of B stands still."""
    sc, target = T.crane_stack(load)
    for name, t, kind in (("A", target, "LEVELS"), ("B", T.ob(sc, "BOOM.ASM"), "LEVELS")):
        view(sc, t, kind, name)
    j = driver(sc)
    an = sc.fresing.animations.add()
    an.name, an.tail, an.fps = "Film", 0.0, "25"
    for kind, start, what in (("XVIEW", 0.0, "A"), ("JOINT", 1.0, j.name), ("XVIEW", 2.0, "B")):
        b = an.blocks.add()
        b.kind, b.start, b.duration, b.easing = kind, start, 1.0, "LINEAR"
        if kind == "JOINT":
            b.joint = what
            go_to(b, joints.get_value(j) + 0.3)
        else:
            b.xview, b.xview_from, b.xview_to = what, 0, 100
    animation.bake(sc, an)
    inside = {o.name for o in steel.parts(sc, T.ob(sc, "BOOM.ASM"))}
    rest = [o.name for o in steel.parts(sc) if o.name not in inside]
    at = places(sc, 51)
    for f in (52, 64, 76):
        assert not off(at, places(sc, f), rest)


def test_the_instructions_line_follows_a_joint_that_moved():
    sc, target = T.lift_moving(load)
    v = view(sc, target)
    ops_instructions.summary(sc, v.name)
    j = driver(sc)
    joints.set_value(j, joints.get_value(j) + 0.2)
    T._update()
    ops_instructions.summary(sc, v.name)
    kept = list(ops_instructions._MEET.values())
    ops_instructions._MEET.clear()
    ops_instructions._SUM.clear()
    ops_instructions.summary(sc, v.name)
    assert kept[-1:] == list(ops_instructions._MEET.values())[-1:]


def test_a_view_whose_assembly_is_gone_is_no_fault():
    sc, target = T.crane_stack(load)
    v = view(sc, target)
    v.target = "gone"
    assert xview_touch.of_view(sc, v) == []
    freeways.start_text(sc, v)
    freeways.touch_line(sc, v)
