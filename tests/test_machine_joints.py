"""Excavators, the joints (task 0908a): what hangs between arm and tool, the arms, the legs – chains, limits, what does not fit and why, and that a machine without any of it is as it was."""
import random

import numpy as np
import pytest

pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, machine_stand as MS      # noqa: E402

STARTS = F.starts()
DIGGER = STARTS["digger_22t"][1]
WALKER = STARTS["walker_14t"][1]
ARMS = {"digger": "22", "digger_swing": "8", "digger_three": "22", "digger_long": "22", "digger_high": "50", "digger_slide": "22", "digger_tele": "22", "digger_shovel": "50"}
OF_SIZE = {"8": ("digger", "digger_swing", "digger_slide"), "22": ("digger", "digger_three", "digger_long", "digger_slide", "digger_tele"), "50": ("digger", "digger_long", "digger_high", "digger_shovel")}
HEADS = ("rotor_two", "rotor_one", "rotor_none")      # two cylinders, one, a motor of its own


def lay(sp):
    return F.FRAME.layout(sp)


def small(h) -> bool:
    """What touches on purpose, or what the finder takes for deeper than it is: a bracket stands on its own stick; a hose lies against the rotator it feeds."""
    n = h[0]
    return "HOSE BRACKET" in n and "STICK" in n or "ROTATOR" in n and "HOSE" in n and h[1] < .020 or h[1] < .025 and "(body, " in n      # (the machine takes a tool for its box less 2 cm)


def chain(tilt="none", under="none", tool="digging", **more):
    return {**DIGGER, "tilt": tilt, "under": under, "tool": tool, **more}


@pytest.mark.parametrize("arm", ARMS)
def test_every_arm_stands_whole_in_four_poses(arm):
    base = {**DIGGER, "arm": arm, "size": ARMS[arm]}
    assert F.FRAME.problems(base) == []
    moves = lay(base).rig.moves
    raise_ = next(m for m in moves if m.id == "raise")
    for t in (None, .25, .6, .9):
        sp = dict(base) if t is None else {**base, "to_raise": raise_.on_step(max(25.0, raise_.lo + t * (raise_.hi - raise_.lo)))}
        q = lay(sp)
        if t is not None and q.clashes:                               # said in a sentence ("Digging bucket would hit the machine itself"): refused, not shown
            assert all(H.sentence(c.text) for c in q.clashes)
            continue
        assert [h for h in H.hits(q, nodes=True) if not small(h)] == [] and H.loose(q) == []
        assert all(q.rig.rods(r, *q.rig.sizes()[r.id]) for r in q.rig.rams), arm


def test_the_joints_of_every_arm_have_limits_and_plain_names():
    for arm, size in ARMS.items():
        for m in lay({**DIGGER, "arm": arm, "size": size}).rig.moves:
            assert m.lo < m.hi and m.label[0].isupper() and "_" not in m.label, (arm, m)
    ids = {arm: {m.id for m in lay({**DIGGER, "arm": arm, "size": size}).rig.moves} for arm, size in ARMS.items()}
    assert {"swing"} <= ids["digger_swing"] and {"knee", "knee_2"} <= ids["digger_three"] and "knee" in ids["digger_high"] and "out" in ids["digger_slide"] and {"out", "roll"} <= ids["digger_tele"] and "stick" not in ids["digger_tele"]
    assert "swing" not in ids["digger"]


def test_a_small_machine_does_not_carry_a_big_arm_and_says_why():
    for arm, size in (("digger_high", "8"), ("digger_shovel", "22"), ("digger_swing", "22"), ("digger_long", "8")):
        said = F.FRAME.problems({**DIGGER, "arm": arm, "size": size})
        assert said and all(H.sentence(t) for t in said), (arm, size, said)
    said = F.FRAME.problems({**DIGGER, "arm": "digger_shovel", "size": "50", "tool": "hammer"})
    assert any("no oil" in t for t in said), said


@pytest.mark.parametrize("tilt", HEADS)
@pytest.mark.parametrize("under", ("none", "low", "gripper"))
def test_a_tool_under_a_tiltrotator_follows_every_joint(tilt, under):
    sp = chain(tilt, under, "ditch")
    if F.FRAME.problems(sp):
        assert all(H.sentence(t) for t in F.FRAME.problems(sp))
        return
    q = lay(sp)
    ids = {m.id for m in q.rig.moves}
    assert {"rotor", "tilt_head"} <= ids
    a = MS.Arm(sp)
    p0 = a.state(a.solve(np.array([a.rest[i] for i in a.ids])))[0]
    for i in ("rotor", "tilt_head"):
        if i in ids:
            m = next(m for m in q.rig.moves if m.id == i)
            turned = {**sp, "to_" + i: m.on_step(m.hi * .4)}
            r = lay(turned)
            x = np.array([r.pose[k] for k in a.ids])
            p = a.state(a.solve(x))[0]
            assert np.linalg.norm(p - p0) > .1, i                     # the tool goes along …
            assert np.allclose(a.solve(x), r.rig.solve(r.pose).M[a.node], atol=1e-9)       # … as the machine itself has it


def test_a_tiltrotator_weighs_and_is_too_much_for_a_small_one():
    heavy, plain = lay(chain("rotor_two")), lay(chain())
    assert np.linalg.norm(np.subtract(heavy.tool_at[1], plain.tool_at[1])) > .25        # it is as high as it is
    tried = 0
    for size in ("8", "22", "50"):
        for tilt in HEADS:
            said = F.FRAME.problems(chain(tilt, size=size))
            assert all(H.sentence(t) for t in said)
            tried += not said
    assert tried >= 4


def test_the_gripper_under_it_opens_and_the_thumb_closes():
    ids = {m.id for m in lay(chain("rotor_two", "gripper")).rig.moves}
    plain = {m.id for m in lay(chain("rotor_two")).rig.moves}
    assert len(ids - plain) == 1
    thumbs = [o.id for f in F.fields(DIGGER) if f.id == "thumb" for o in f.options if o.id != "none"]
    assert thumbs
    more = {m.id for m in lay({**DIGGER, "thumb": thumbs[0]}).rig.moves} - {m.id for m in lay(DIGGER).rig.moves}
    assert len(more) == 1


@pytest.mark.parametrize("seed", range(4))
def test_random_diggers_in_random_poses(seed):
    r = random.Random(900 + seed)
    done = 0
    while done < 5:
        size = r.choice(list(OF_SIZE))
        sp = {**DIGGER, "size": size, "arm": r.choice(OF_SIZE[size]), "tool": r.choice(("digging", "ditch", "hammer", "grab_sort", "grab_clam"))}
        if size != "50" and r.random() < .5:
            sp.update(tilt=r.choice(HEADS), under=r.choice(("none", "low", "gripper")))
        said = F.FRAME.problems(sp)
        assert all(H.sentence(t) for t in said), said
        if said:
            continue
        for m in lay(sp).rig.moves:
            sp["to_" + m.id] = m.on_step(r.uniform(m.lo, m.hi))
        sp["to_raise"] = max(sp["to_raise"], 15.0)
        q = lay(sp)
        assert all(H.sentence(c.text) for c in q.clashes), [c.text for c in q.clashes]
        if q.clashes:
            continue
        done += 1
        assert [h for h in H.hits(q, nodes=True) if not small(h)] == [] and H.loose(q) == [], sp


# --------------------------------------------------------------------------------------------- the legs
def test_the_walker_is_whole_and_its_legs_are_what_the_solver_reckons_with():
    assert F.FRAME.problems(WALKER) == []
    q = lay(WALKER)
    assert q.clashes == [] and H.hits(q, nodes=True) == [] and H.loose(q) == []
    assert all(q.rig.rods(r, *q.rig.sizes()[r.id]) for r in q.rig.rams)
    m, r = MS.Legged(WALKER), np.random.default_rng(1)
    assert len(m.legs) == 4 and sum(1 for g in m.legs if g.foot) == 2
    for _n in range(30):
        p = {}
        for g in m.legs:
            s = r.uniform(*g.sideways)
            p.update({"side_" + g.id: s, "lift_" + g.id: r.uniform(*g.updown), "turn_" + g.id: g.sx * g.sy * (s + r.uniform(-80, 10))})
            if g.foot:
                p["foot_" + g.id] = r.uniform(0, g.foot[3])
        st = q.rig.solve(p)
        for g in m.legs:
            w = next(u for u in q.rig.puts if u.shape in ("wheel", "walk_wheel") and u.on == "wheel_" + g.id)
            assert np.allclose(st.at(w.on, w.at), g.wheel(p["lift_" + g.id], p["side_" + g.id], p["turn_" + g.id]), atol=1e-9)
            if g.foot:
                n = q.rig.nodes["foot_" + g.id]
                sole = g.sole(p["lift_" + g.id], p["side_" + g.id], p["foot_" + g.id])[0]
                assert np.linalg.norm(st.at(n.id, np.add(n.at, (0, 0, -g.foot[2]))) - sole) < .03


def test_a_wheel_turned_into_its_leg_is_refused():
    said = [c.text for c in lay({**WALKER, "to_turn_fl": -60.0}).clashes] + [c.text for c in lay({**WALKER, "to_turn_fl": 60.0}).clashes]
    assert said and all(H.sentence(t) for t in said)


def test_the_words_of_the_new_choices_are_plain():
    for sp in (DIGGER, WALKER, {**DIGGER, "arm": "digger_tele"}, chain("rotor_two", "gripper")):
        for f in F.fields(sp):
            assert f.label and f.label[0].isupper() and "_" not in f.label
            assert all(o.label and "_" not in o.label for o in getattr(f, "options", ()) or ())


def test_a_digger_saved_before_these_choices_is_as_it_was():
    new = {f.id for f in F.fields(chain("rotor_two", "gripper"))} - {f.id for f in F.fields(DIGGER)}
    old = {k: v for k, v in DIGGER.items() if k not in new | {"tilt", "under", "thumb"}}
    a, b = F.make(old, "near").parts, F.make({**DIGGER, "tilt": "none", "under": "none", "thumb": "none"}, "near").parts
    assert [p.name for p in a] == [p.name for p in b] and all(np.array_equal(p.V, q.V) and np.array_equal(p.T, q.T) for p, q in zip(a, b))
    assert lay(old).rig.sizes() == lay(DIGGER).rig.sizes() and lay(old).pose == lay(DIGGER).pose


def test_every_colour_is_one_blender_knows():
    from fresing_render.core.vehicles import looks
    for sp in (WALKER, *({**DIGGER, "arm": a, "size": s} for a, s in ARMS.items()), *(chain(t, u) for t in (*HEADS, "tilt_only") for u in ("none", "low", "gripper")), {**DIGGER, "thumb": "thumb"}):
        for level in ("near", "light"):
            assert {p.mat for p in F.make(sp, level).parts} <= set(looks.KEYS)
