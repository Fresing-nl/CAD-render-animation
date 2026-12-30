"""Task 0891d: the site telehandler (12, 14 and 17 m) and the ones whose upper part turns (16 to 30 m), put together from the frame's pieces: the sheets' sizes,
nothing through each other and nothing in the air at both ends of everything that moves, the smooth look (the limits: test_machine_levels_a to _d)."""
import functools
import math
import os
import sys

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import machine_hits as H                                                 # noqa: E402
import smooth_check                                                      # noqa: E402
from fresing_render.core import vehicles as V                            # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F         # noqa: E402
from fresing_render.core.vehicles.machine_parts import tele_turning as TT, telehandler_17 as T17          # noqa: E402

STARTS = F.starts()
SITE, TURNING = ("site_17m", "site_14m", "site_12m"), ("rotating_16m", "rotating_21m", "rotating_25m", "rotating_30m")
# start: rear, the forks' front face, width, roof, wheelbase, lift: the sheets' numbers (tasks/0891/REF-telehandler.md)
SHEET = {"site_17m": (-4.42, 1.94, 2.44, 2.69, 2.75, 16.7), "site_14m": (-4.31, 1.94, 2.35, 2.59, 2.75, 13.8), "site_12m": (-4.22, 1.62, 2.35, 2.59, 2.75, 12.3),
         "rotating_16m": (-3.715, 2.665, 2.42, 3.04, 2.43, 15.7), "rotating_21m": (-4.20, 2.67, 2.49, 3.05, 3.05, 20.9), "rotating_25m": (-4.70, 3.135, 2.49, 3.05, 3.05, 24.7), "rotating_30m": (-4.75, 3.05, 2.53, 3.12, 3.30, 29.8)}


def lay(i, **choices):
    """A ready machine with these choices; a pose beyond what it can do stops at its end."""
    sp = V.change(STARTS[i][1], **{k: v for k, v in choices.items() if not k.startswith("to_")})
    moves = {"to_" + m.id: m for m in F.FRAME.layout(sp).rig.moves}
    return F.FRAME.layout(V.change(sp, **{k: max(moves[k].lo, min(moves[k].hi, v)) for k, v in choices.items() if k in moves}))


@functools.lru_cache(4)
def drawn(i, level):
    return F.make(STARTS[i][1], level)


@pytest.mark.parametrize("i", SHEET)
def test_the_sheets_sizes(i):
    q, (rear, face, width, top, wb, lift) = lay(i), SHEET[i]
    s, n = q.size(), dict(q.facts["n"])
    assert q.clashes == [] and abs(q.wheelbase - wb) < .001 and abs(q.width - width) < .001 and abs(q.top - top) < .001
    assert abs(s.rear - rear) < .11 and abs(q.state.at(*q.tool_at)[0] - face) < .04 and abs(n["lift"] - lift) < .01
    up = lay(i, to_raise=90.0, to_extend=99.0)
    node, at = up.tool_at
    assert abs(up.state.at(node, at)[2] - lift) < .12


ENDS = [dict(), dict(to_steer=99.0), dict(to_steer=-99.0, to_legs=100.0), dict(to_raise=90.0), dict(to_raise=90.0, to_extend=99.0, to_tip=10.0), dict(to_extend=99.0, to_raise=20.0), dict(to_raise=30.0, to_tip=-70.0), dict(to_legs=45.0)]


POSES = pytest.mark.parametrize("pose", ENDS, ids=lambda p: "-".join(f"{k[3:]}{v:g}" for k, v in p.items()) or "rest")


def whole(q):
    assert q.clashes == [] and H.hits(q) == []
    assert [a for a in H.loose(q) if a[0] != "BEACON FOOT / BEACON"] == []


@POSES
@pytest.mark.parametrize("i", ("site_17m", "site_12m"))
def test_nothing_through_each_other_and_nothing_in_the_air(i, pose):
    """The ones whose upper part turns: ``test_machine_telescopes_turning``."""
    whole(lay(i, **pose))


CHOICES = [("site_17m", dict(place="canopy", drive="electric")), ("site_17m", dict(tool="bucket")), ("site_12m", dict(wheelbase=2.95, width=2.55, top=2.8)), ("site_14m", dict(coupler="quick")), ("site_14m", dict(arm_height=11.0)),
           ("rotating_25m", dict(drive="electric", doors="open")), ("rotating_25m", dict(wheelbase=2.80, width=2.55, top=3.2)), ("rotating_21m", dict(tool="basket")), ("rotating_30m", dict(tool="winch")), ("site_12m", dict(steer="front", to_steer=-38.0)), ("rotating_16m", dict(steer="front", to_steer=38.0)), ("rotating_25m", dict(legs_out=4.2, to_legs=100.0))]


@pytest.mark.parametrize("i, choices", CHOICES, ids=lambda c: c if isinstance(c, str) else "-".join(c))
def test_it_keeps_its_look_with_every_other_piece(i, choices):
    q = lay(i, **choices)
    assert q.clashes == [] and q.plan.look in (T17.LOOK, TT.LOOK)
    assert H.hits(q) == [] and [a for a in H.loose(q) if a[0] != "BEACON FOOT / BEACON"] == []
    assert kit.triangles(F.make(V.change(STARTS[i][1], **choices), "near").parts) <= 60000


@pytest.mark.parametrize("p", (0, 20, 40, 60, 78, 90, 100))
@pytest.mark.parametrize("i", TURNING)
def test_the_crossed_legs_stand_flat_on_the_ground(i, p):
    """Each foot comes down level, touches when the machine begins to rise, and stays there while it does."""
    q = lay(i, to_legs=float(p))
    for f in ("fl", "fr", "rl", "rr"):
        M = q.state.M[f"foot_{f}"]
        assert np.allclose(M[:3, :3], np.eye(3), atol=1e-9)
        x, y, z = q.state.at(f"foot_{f}", next(at for n, at in q.rig.marks if n == f"foot_{f}"))
        assert z > -1e-6 and (abs(z) < 1e-6 if p >= 78 else z > 0)
        assert p > 0 or abs(y) < q.width / 2 + .01                       # folded within the machine's width
    up = q.state.value["raised"]
    assert abs(up - TT.LIFT * max(0, (p - 78) / 22)) < 1e-9
    assert up == TT.LIFT if p == 100 else up < TT.LIFT


def test_the_legs_refuse_what_they_cannot_do():
    q = lay("rotating_25m", legs_out=3.0)
    assert q.clashes == [] or all("apart" in c.text for c in q.clashes)
    far, L = 5.14, TT.leg_at(5.14, 100)[0]
    assert abs(math.sqrt(L * L - (TT.FOOT - TT.LIFT - TT.HIGH0) ** 2) - TT.PIVOT - far / 2) < 1e-6
    assert (L - TT.TUCK) / 2 < TT.BOX - .30                             # what slides out keeps 30 cm in the part before it


def test_the_upper_part_turns_over_the_chassis():
    for a in (45.0, 90.0, 180.0):
        q = lay("rotating_25m", to_slew=a, to_steer=30.0)
        assert q.clashes == [] and H.hits(q) == []


def test_forks_are_not_put_into_the_ground():
    """0891b2 left this open: the boom right down and right out put the forks a metre into the ground."""
    with pytest.raises(ValueError, match="in the ground"):
        lay("site_17m", to_raise=-5.5, to_extend=99.0)
    assert lay("site_17m", to_raise=5.0, to_extend=99.0).clashes == []


@pytest.mark.parametrize("i", ("site_17m", "rotating_25m"))
def test_its_surfaces_stay_smooth(i):
    P = drawn(i, "close").parts
    got, _out = smooth_check.check(P)
    painted = [q for q in got if P[q.index].mat == "body"]
    # the paint is the bar; the rest is dark trim round the cab's panes, 149 and 110 small places when it was drawn
    assert len(painted) <= 20 and len(got) <= 160, "\n".join(q.text() for q in [*painted, *got][:20])


@pytest.mark.parametrize("i", ("site_12m", "site_14m", "site_17m"))
def test_its_forks_tip_forward_as_far_as_their_links_can(i):
    """The independent tester's: tipped further, the links of its carriage lay in the boom's head."""
    at = lambda tip: F.FRAME.layout({**STARTS[i][1], "to_raise": 73.0, "to_tip": tip})                     # noqa: E731
    assert "tip forward" in "; ".join(str(c) for c in at(-45.0).clashes)
    assert at(-33.0).clashes == [] and H.hits(at(-33.0)) == []


@pytest.mark.parametrize("i", ("site_17m", "rotating_30m"))
def test_a_road_broom_in_front_stays_within_the_limit(i):
    sp = V.change(STARTS[i][1], tool="broom")
    assert kit.triangles(F.make(sp, "near").parts) <= 60000
