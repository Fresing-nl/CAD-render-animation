"""Task 0891d: spider lifts on tracks and lifts on a trailer: the sheets' sizes, legs that carry the machine, nothing through each other and nothing in the air at both ends of
everything that moves, what a real one refuses, the smooth look (the limits: test_machine_levels_a to _d). The numbers: tasks/0891/REF-spiders.md."""
import functools
import os
import random
import sys

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import machine_hits as H                                                 # noqa: E402
import smooth_check                                                      # noqa: E402
from fresing_render.core import vehicles as V                            # noqa: E402
from fresing_render.core.vehicles import machine_frame as F              # noqa: E402
from fresing_render.core.vehicles.machine_parts import fold_lift as G, lift_turntable as T                # noqa: E402

STARTS = F.starts()
# start: length and height as it drives, width without what sticks out of it, how high the floor goes, how far out, the legs on the ground (long, wide: over the feet's outer edges), tonnes
SHEET = {"spider_17m": (4.48, 1.99, .79, 14.9, 7.5, 2.9, 2.9, 2.1), "spider_23m": (6.20, 1.97, .98, 21.0, 11.2, 5.98, 4.33, 3.0), "spider_30m": (7.20, 1.98, 1.58, 28.0, 15.7, 5.30, 4.75, 4.2),
         "trailer_12m": (5.50, 1.94, 1.45, 10.4, 5.6, 3.26, 3.59, 1.4), "trailer_15m": (7.16, 2.08, 1.68, 15.1, 8.9, 4.37, 4.37, 2.1)}
UP = {"to_legs": 100.0, "to_riser": 99.0, "to_reach": 9.0, "to_raise": 78.0, "to_extend": 99.0, "to_jib": 70.0}


def refused(i, **choices) -> str:
    """Why this pose does not go; "" = it goes."""
    try:
        return "; ".join(str(c) for c in lay(i, **choices).clashes)
    except ValueError as e:
        return str(e)


def lay(i, **choices):
    """A ready machine with these choices; a pose beyond what it can do stops at its end."""
    sp = V.change(STARTS[i][1], **{k: v for k, v in choices.items() if not k.startswith("to_")})
    moves = {"to_" + m.id: m for m in F.FRAME.layout(sp).rig.moves}
    return F.FRAME.layout(V.change(sp, **{k: max(moves[k].lo, min(moves[k].hi, v)) for k, v in choices.items() if k in moves}))


@functools.lru_cache(3)
def drawn(i, level):
    return F.make(STARTS[i][1], level)


def floor(q):
    return np.array([q.state.at(n, p) for n, p in q.rig.feels])


@pytest.mark.parametrize("i", SHEET)
def test_the_sheets_sizes(i):
    q, (long, high, wide, *_rest, t) = lay(i, stand="drive"), SHEET[i]
    s = q.size()
    assert q.clashes == [] and abs(s.front - s.rear - long) < .15 and abs(s.height - high) < .08 and abs(q.width - wide) < .001
    assert min(p[2] for p in floor(q)) > .15 and abs(STARTS[i][1]["body"].get("weight", t) if isinstance(STARTS[i][1].get("body"), dict) else t) - t < .01


@pytest.mark.parametrize("i", SHEET)
def test_how_high_it_goes(i):
    q = lay(i, **UP)
    assert q.clashes == [] and abs(floor(q)[:, 2].mean() - SHEET[i][3]) < .35


@pytest.mark.parametrize("i", SHEET)
def test_how_far_out_it_goes(i):
    """So far and no further: the last stretch is refused, with a sentence."""
    most, best, no = SHEET[i][4], 0.0, []
    for x in np.linspace(0, 1, 13):
        q0 = lay(i)
        ext = next(m for m in q0.rig.moves if m.id == "extend")
        one = dict(to_legs=100.0, to_riser=80.0, to_reach=0.0, to_raise=12.0, to_extend=float(ext.hi * x), to_jib=0.0, to_slew=90.0)
        why = refused(i, **one)
        if why:
            no.append(why)
            assert "m out at most" in why, why
        else:
            q = lay(i, **one)
            C = floor(q)
            best = max(best, float(np.hypot(C[:, 0] - q.v("arm").ring[0], C[:, 1]).max()))
    assert most - 1.1 < best < most + .12, (best, no[:2])


@pytest.mark.parametrize("i", SHEET)
def test_its_legs_carry_it(i):
    """All four feet on the ground, as far apart as the sheet says; tracks and wheels off it; not a foot moves sideways as the machine goes up."""
    q, (long, wide) = lay(i, to_legs=100.0), SHEET[i][5:7]
    feet = {n: np.array([q.state.at(n, p) for k, p in q.rig.marks if k == n]).mean(0) for n in ("foot_fl", "foot_fr", "foot_rl", "foot_rr")}
    assert all(abs(p[2]) < .004 for p in feet.values())
    G4 = np.array([q.state.at(n, p) for n, p in q.rig.marks if n.startswith("foot_")])
    assert abs(np.ptp(G4[:, 0]) - long) < .20 and abs(np.ptp(G4[:, 1]) - wide) < .20, np.ptp(G4, axis=0)
    assert q.state.at("raised", (0, 0, 0))[2] > .08
    half = lay(i, to_legs=70.0)
    assert half.state.at("raised", (0, 0, 0))[2] < .001 and all(abs(half.state.at(n, p)[2]) < .004 for n, p in half.rig.marks if n.startswith("foot_"))
    for n, p in feet.items():
        got = np.array([half.state.at(k, a) for k, a in half.rig.marks if k == n]).mean(0)
        assert np.hypot(*(got - p)[:2]) < .12


@pytest.mark.parametrize("i", SHEET)
def test_no_going_up_on_its_tracks_or_wheels(i):
    for one in ({"to_raise": 40.0}, {"to_riser": 40.0}, {"to_slew": 60.0}, {"to_extend": 1.0}):
        assert "four legs are down" in refused(i, stand="drive", to_legs=0.0, **one), one
    assert lay(i, stand="drive", to_legs=0.0, to_jib=-40.0).clashes == []


def test_the_basket_stands_on_nothing_of_its_own():
    assert "The basket would stand" in refused("spider_23m", to_legs=100.0, to_riser=0.0, to_raise=-12.0, to_extend=0.0, to_jib=-86.0, to_slew=30.0)
    assert "The basket would stand" in refused("trailer_15m", to_legs=100.0, to_riser=-7.5, to_raise=-6.0, to_extend=0.0, to_jib=-60.0, to_slew=0.0)


@pytest.mark.parametrize("i, no, yes", (("trailer_15m", {"riser": -7.5, "raise": -6.0}, {"riser": -7.5, "raise": 0.0}), ("trailer_12m", {"riser": -7.0, "raise": -6.0}, {"riser": 20.0, "raise": -10.0}),
                                        ("spider_30m", {"riser": 0.0, "reach": 2.55, "raise": -12.0, "jib": 0.0}, {"riser": 0.0, "reach": 0.0, "raise": -6.0, "jib": 0.0}),
                                        ("spider_17m", {"riser": 0.0, "reach": 1.4, "raise": 15.5, "jib": -86.0, "slew": 180.0}, {"riser": 0.0, "slew": 90.0, "raise": 0.0, "jib": 0.0})))
def test_the_boom_does_not_lie_in_the_lower_arm(i, no, yes):
    """The independent tester's: each was let through with the boom up to 8 cm inside the arm below it."""
    at = lambda d: F.FRAME.layout({**STARTS[i][1], "to_legs": 100.0, "to_extend": 0.0, **{"to_" + k: v for k, v in d.items()}})                     # noqa: E731
    assert "in the lower arm" in "; ".join(str(c) for c in at(no).clashes) and H.hits(at(no))
    assert at(yes).clashes == [] and H.hits(at(yes)) == []


@pytest.mark.parametrize("i", ("trailer_12m", "trailer_15m"))
def test_the_name_lies_on_the_paint(i):
    from fresing_render.core.vehicles.machine_parts import _lift as K
    m = drawn(i, "near")
    paint = type("Paint", (), {"parts": [p for p in m.parts if p.mat == "body"]})
    names = [p for p in m.parts if p.name.startswith("LETTER")]
    assert names
    for p in names:
        n = np.array([0, np.sign(p.V[:, 1].mean()), 0.0])
        over = K._under(K._ground(paint, p.V.mean(0), n, .4), n, np.vstack([p.V, p.V[p.T].mean(1)]), .05)      # (also between its corners)
        assert np.nanmax(over) < .0005, p.name


@pytest.mark.parametrize("i", SHEET)
def test_the_floor_and_the_head_stay_level(i):
    for one in (dict(UP), {**UP, "to_riser": 40.0, "to_raise": 20.0, "to_extend": .5, "to_jib": -30.0}):
        q = lay(i, **one)
        assert np.ptp(floor(q)[:, 2]) < .02
        a, b = q.state.at("lift_tower", (0, 0, 0)), q.state.at("lift_tower", (0, 0, 1))
        assert abs(b[2] - a[2] - 1) < .001


ENDS = [dict(), dict(to_legs=100.0), dict(to_legs=45.0), dict(UP), {**UP, "to_reach": 0.0, "to_extend": 0.0}, {**UP, "to_riser": -20.0, "to_raise": 78.0}, {**UP, "to_raise": -20.0, "to_jib": -90.0, "to_extend": .4, "to_slew": 90.0}, {**UP, "to_riser": 45.0, "to_raise": 20.0, "to_extend": .4, "to_turn": 99.0}]


@pytest.mark.parametrize("i", SHEET)
@pytest.mark.parametrize("k", range(len(ENDS)))
def test_nothing_through_each_other_and_nothing_in_the_air(i, k):
    q = lay(i, stand="drive", **ENDS[k])
    assert H.hits(q) == [] and H.loose(q) == []


def test_random_ones():
    rng = random.Random(8914)
    mine = [d for d in F.designs() if d.id in ("machine_spider", "machine_trailer_lift")]
    for _ in range(8):
        sp = H.anyone(rng, mine)
        q = F.FRAME.layout(sp)
        assert q.clashes or H.hits(q) == [] and H.loose(q) == [], sp           # (what it refuses in words may stand anyhow)


@pytest.mark.parametrize("i", ("spider_23m", "trailer_15m"))
def test_its_surfaces_stay_smooth(i):
    P = drawn(i, "close").parts
    got, _out = smooth_check.check(P)
    painted = [q for q in got if P[q.index].mat == "body"]
    assert len(painted) <= 20 and all(q.kind == "edge" or q.much <= 10 for q in painted), "\n".join(q.text() for q in painted[:20])


@pytest.mark.parametrize("i", SHEET)
def test_the_leg_carries_from_the_pin_the_drawing_shows(i):
    q = lay(i)
    pins, g = G.leg_pins(q.v("arm")), T.LOOKS[q.plan.look].legs
    assert len(pins) == 4 and all(abs(p[4][2] - g["z"]) < 1e-9 for p in pins)


@pytest.mark.parametrize("start", ("spider_17m", "spider_23m", "spider_30m"))
def test_a_spider_is_not_made_lower_than_it_is(start):
    """Lower, the lower arm's cylinder lay in the turntable (found by the frame's random poses)."""
    sp = F.starts()[start][1]
    high = F.FRAME.layout(sp).top
    assert F.FRAME.layout({**sp, "door": 2.3}).clashes == []
    said = [c.text for c in F.FRAME.layout({**sp, "top": round(high * .95, 2)}).clashes]
    assert any("does not get lower than" in t for t in said), said
