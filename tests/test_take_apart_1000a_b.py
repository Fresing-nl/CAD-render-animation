"""Task 1000a: the rest of "a take-apart never goes through steel": joints stand still while a view plays and go on after
it without a jump; a pair that still meets is named with its frame; "Starts with" and the assembly instructions."""

SPLIT_FROM = "test_take_apart_1000a"

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import steel  # noqa: E402
import take_apart_models as T  # noqa: E402
from fresing_render.blender import freeways, instructions, joints, ops_instructions, xview_touch, xviews  # noqa: E402
from take_apart_set import addon, go_to, load, movie, view  # noqa: E402,F401


def places(sc, f):
    sc.frame_set(f)
    return {o.name: np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def far(a, b, names=None) -> float:
    return max(float(np.abs(a[n] - b[n]).max()) for n in (names or a))


def through(res) -> list:
    return [w for w in res["warnings"] if "through" in w]


def test_the_lift_drives_up_comes_apart_and_goes_on_without_a_jump():
    """The mechanism, its cylinder and the joints: as ever before and after the view, still while it plays."""
    sc, target = T.lift_moving(load)
    drive = next(j for j in sc.fresing.joints if not j.follows)
    rest = joints.get_value(drive)
    v = view(sc, target)
    # apart and together again inside one film, a drive step before and one after
    from fresing_render.blender import animation
    an = sc.fresing.animations.add()
    an.name, an.tail, an.fps = "Film", 0.0, "25"
    for kind, start, secs, a, z in (("JOINT", 0.0, 1.0, 0, rest + 0.2), ("XVIEW", 1.0, 2.0, 0, 100), ("XVIEW", 3.0, 2.0, 100, 0),
                                    ("JOINT", 5.0, 1.0, 0, rest)):
        b = an.blocks.add()
        b.kind, b.start, b.duration, b.easing = kind, start, secs, "LINEAR"
        if kind == "JOINT":
            b.joint = drive.name
            go_to(b, z)
        else:
            b.xview, b.xview_from, b.xview_to = v.name, a, z
    animation.bake(sc, an)
    up, out, back, down, cad = (places(sc, f) for f in (26, 76, 126, 151, 1))
    assert far(up, cad) > 0.05 and far(out, up) > 0.2             # it drove up, it came apart
    assert far(back, up) < 2e-5 and far(down, cad) < 2e-5         # together again where it was; the drive goes home
    near = places(sc, 127)
    assert far(near, back) < 0.05                                 # the first frame after the view: no jump
    values = []
    for f in (26, 40, 76, 100, 126):
        sc.frame_set(f)
        values.append([round(joints.get_value(j), 5) for j in sc.fresing.joints])
    assert all(x == values[0] for x in values), values            # no joint moves while the view plays


@pytest.mark.parametrize("name", ["luffer", "crane_stack", "gantry"])
def test_a_machine_out_of_its_cad_pose_comes_apart_where_it_stands(name):
    """A joint step before the view: every piece starts and ends where the joint put it, and what the counter sees go
    through something is named by Build."""
    sc, target = T.MODELS[name](load)
    j = next(j for j in sc.fresing.joints if not j.follows)
    v = view(sc, target)
    res = movie(sc, v, 100.0, 0.0, before=[(j.name, 0.15, 0.4)])
    f0 = res["xview_at"]
    got = steel.film(sc, f0, f0 + 50, f0 + 50, under=target)
    real = {frozenset(k[:2]) for k in got["pairs"] if not k[4]}
    named = {frozenset((m.a, m.b)) for m in xview_touch.LAST}
    assert real <= named, (real - named, through(res))
    assert bool(through(res)) == bool(xview_touch.LAST)


def test_a_piece_moved_by_hand_is_named_with_the_frame():
    sc, target = T.lift(load)
    v = view(sc, target)
    pin = T.ob(sc, "LIFT.PLATFORM.PIN")
    r = xviews.row_of(v, xviews.uid_of(pin), make=True)
    r.offset, r.spread_at = (0.5, 0.0, 0.0), v.spread            # sideways, through its own bracket
    res = movie(sc, v, 0.0, 100.0)
    said = through(res)
    assert len(said) == 1 and "LIFT.PLATFORM.PIN" in said[0] and "at frame " in said[0], res["warnings"]
    mine = [m for m in xview_touch.LAST if "LIFT.PLATFORM.PIN" in (m.a, m.b)]
    got = steel.film(sc, 1, 51, 1, under=target)
    seen = {frozenset(k[:2]): x[0][0] for k, x in got["pairs"].items() if "LIFT.PLATFORM.PIN" in k[:2]}
    assert seen
    for pair, frame in seen.items():
        assert any(frozenset((m.a, m.b)) == pair and abs(m.t - frame) <= 1 for m in mine), (pair, frame, mine)
    # the same film again: the answer is kept, no ray is cast
    again = movie(sc, v, 0.0, 100.0)
    assert through(again)[0].split(":")[1:] == said[0].split(":")[1:] and xview_touch.STATS["film_rays"] == 0


def test_the_window_and_the_instructions_name_the_pair():
    sc, target = T.MODELS["spindle"](load)
    v = view(sc, target)
    freeways.result(sc, v)
    assert xview_touch.of_view(sc, v) == []
    assert freeways.touch_line(sc, v) == ("Nothing goes through anything on the way", "CHECKMARK")
    steps, _rd = instructions.steps_of(sc, v)
    assert ops_instructions.meets(sc, v, steps) == ""
    cover = T.ob(sc, "COVER")
    r = xviews.row_of(v, xviews.uid_of(cover), make=True)
    r.offset, r.spread_at = (0.3, 0.0, 0.0), v.spread            # sideways over the housing's rim
    r.win_set, r.win_start, r.win_end = True, 0.0, 20.0          # … before its screws are out
    assert xview_touch.known(sc, v) is None                      # the kept answer is not for this
    assert xview_touch.of_view(sc, v)
    text, icon = freeways.touch_line(sc, v)
    assert icon == "ERROR" and "COVER" in text and "%" in text
    steps, _rd = instructions.steps_of(sc, v)
    said = ops_instructions.meets(sc, v, steps)
    assert "COVER" in said and "(step " in said
    n, _p, _w = ops_instructions.summary(sc, v.name)
    assert n and next(iter(ops_instructions._MEET.values())) == said


def test_a_part_round_the_sub_assembly_is_in_the_way():
    """A sub-assembly that leaves alone: what stands round it is looked at too, and named as outside the view."""
    sc, target = T.MODELS["spindle"](load)
    v = view(sc, target)
    assert xview_touch.of_view(sc, v) == []
    pulley = T.ob(sc, "PULLEY")
    r = xviews.row_of(v, xviews.uid_of(pulley), make=True)
    down = xviews.turn_of(pulley, v).inverted() @ Vector((0.0, 0.0, -1.5))
    r.offset, r.spread_at = down, v.spread                       # down through the plate the unit is bolted on
    out = [m for m in xview_touch.of_view(sc, v) if m.outside]
    assert out and all(m.a == "PULLEY" for m in out)
    assert "Goes through a part outside the view: PULLEY and " in xview_touch.words(out)


def test_a_joint_step_at_the_same_time_is_said():
    sc, target = T.lift_moving(load)
    drive = next(j for j in sc.fresing.joints if not j.follows)
    from fresing_render.blender import animation
    v = view(sc, target)
    an = sc.fresing.animations.add()
    an.name, an.tail, an.fps = "Film", 0.0, "25"
    b = an.blocks.add()
    b.kind, b.xview, b.start, b.duration, b.xview_from, b.xview_to = "XVIEW", v.name, 0.0, 2.0, 0.0, 100.0
    c = an.blocks.add()
    c.kind, c.joint, c.start, c.duration = "JOINT", drive.name, 1.0, 1.0
    go_to(c, 0.2)
    res = animation.bake(sc, an)
    assert any("moves joints at the same time" in w for w in res["warnings"]), res["warnings"]


# ---------------------------------------------------------------------------
# Starts with
# ---------------------------------------------------------------------------

def base(sc, v) -> str:
    freeways.result(sc, v)
    return next(freeways._C["meta"].names[a.uid] for a in freeways._C["result"].answers if a.status == "base")


def test_the_assembly_starts_with_what_stands_on_the_ground():
    """0996d: the lift's order started on an inner arm, its base came at step 23."""
    sc, target = T.lift(load)
    v = view(sc, target)
    assert base(sc, v) == "LIFT.BASE"
    steps, rd = instructions.steps_of(sc, v)
    assert "LIFT.BASE" in [rd.by[u].name for u in steps[0].uids]
    assert freeways.start_text(sc, v) == "Starts with: LIFT.BASE"


def test_the_user_picks_another_one_and_it_is_step_one():
    sc, target = T.lift(load)
    v = view(sc, target)
    base(sc, v)
    arm = T.ob(sc, "LIFT.ARM.IN")
    items = freeways._start_items(bpy.context)
    assert items[0][0] == "AUTO" and xviews.uid_of(arm) in [i[0] for i in items]
    assert bpy.ops.fresing.xv_start(pick=xviews.uid_of(arm)) == {"FINISHED"}
    assert v.start == xviews.uid_of(arm) and base(sc, v) == "LIFT.ARM.IN"
    steps, rd = instructions.steps_of(sc, v)
    assert xviews.uid_of(arm) in steps[0].uids
    bpy.ops.fresing.xv_duplicate()                               # a copy keeps the choice
    assert xviews.active_view(sc).start == xviews.uid_of(arm)
    assert bpy.ops.fresing.xv_start(pick="AUTO") == {"FINISHED"}
    assert xviews.active_view(sc).start == "" and base(sc, xviews.active_view(sc)) == "LIFT.BASE"


def test_a_picked_piece_that_is_gone_gives_the_choice_back_to_the_app():
    sc, target = T.lift(load)
    v = view(sc, target)
    v.start = "no such part"
    assert base(sc, v) == "LIFT.BASE" and freeways.start_text(sc, v) == "Starts with: LIFT.BASE"


# ---------------------------------------------------------------------------
# after a view: Back to CAD of one sub-assembly, a second view
# ---------------------------------------------------------------------------

def _film(sc, *steps):
    """One film of steps of 1 s: ("XVIEW", view, from, to) or ("CAD", sub-assembly or None)."""
    from fresing_render.blender import animation
    an = sc.fresing.animations.add()
    an.name, an.tail, an.fps = f"Film {len(sc.fresing.animations)}", 0.0, "25"
    for i, st in enumerate(steps):
        b = an.blocks.add()
        b.kind, b.start, b.duration, b.easing = st[0], float(i), 1.0, "LINEAR"
        if st[0] == "XVIEW":
            b.xview, b.xview_from, b.xview_to = st[1].name, st[2], st[3]
        else:
            b.cad_whole = st[1] is None
            if st[1] is not None:
                b.target_uid, b.target_name = st[1].get("fr_uid"), st[1].get("fr_name")
    animation.bake(sc, an)
    return [places(sc, 1 + 25 * i) for i in range(len(steps) + 1)]


@pytest.mark.parametrize("name", ["lift_moving", "luffer"])
def test_back_to_cad_of_the_sub_assembly_takes_the_cylinder_home_too(name):
    """A cylinder's rod hangs on a carrier outside the sub-assembly: it stayed 1.5 m away."""
    sc, target = T.MODELS[name](load)
    v = view(sc, target)
    cad, out, home = _film(sc, ("XVIEW", v, 0, 100), ("CAD", target))
    assert far(out, cad) > 0.2 and far(home, cad) < 1e-4


def test_a_second_view_leaves_what_the_first_one_moved():
    """The whole lift apart, then its base by a view of its own, then the base home: nothing else moves."""
    from fresing_render.blender import logic
    sc, target = T.lift_moving(load)
    first, base_asm = view(sc, target), T.ob(sc, "LIFT.BASE.ASM")
    second = view(sc, base_asm, "X", "The base")
    cad, a, b, c, d = _film(sc, ("XVIEW", first, 0, 100), ("XVIEW", second, 0, 100), ("CAD", base_asm), ("CAD", None))
    inside = {o.name for o in logic.Tree(sc).descendants(base_asm)} | {base_asm.name}
    others = [n for n in cad if n not in inside and sc.objects[n].get("fr_kind") == "part"]
    assert others and far(a, b, others) < 1e-4 and far(b, c, others) < 1e-4
    assert far(cad, d) < 1e-4


@pytest.mark.parametrize("name,piece", [("spindle", "COVER"), ("luffer", "ARM.BRACKET"), ("lift_moving", "LIFT.PLATFORM.PIN")])
def test_the_answer_is_the_same_whatever_the_slider_shows(name, piece):
    """The check measures from the closed machine, not from the pieces as the window shows them just now."""
    sc, target = T.MODELS[name](load)
    v = view(sc, target)

    def answers():
        got = []
        for shown in (None, 100.0, 40.0, 0.0):
            if shown is not None:
                xviews.explode(sc, v)
                xviews.state().shown = shown
            xview_touch.forget()
            got.append(sorted((m.a, m.b, round(m.t, 2)) for m in xview_touch.of_view(sc, v)))
        res = movie(sc, v, 0.0, 100.0)                           # and Build, pressed while the view is shown
        xviews.reset(sc)
        return got, {frozenset((m.a, m.b)) for m in xview_touch.LAST}, res
    got, _film_pairs, res = answers()
    assert got == [[]] * 4 and not through(res)
    r = xviews.row_of(v, xviews.uid_of(T.ob(sc, piece)), make=True)
    r.offset, r.spread_at = (0.3, 0.1, 0.0), v.spread
    r.win_set, r.win_start, r.win_end = True, 0.0, 20.0
    got, film_pairs, _res = answers()
    assert got[0] and all(g == got[0] for g in got), [len(g) for g in got]
    assert film_pairs == {frozenset(g[:2]) for g in got[0]}
