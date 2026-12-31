"""Task 0891d: the reach machines' skin close up and their crossed legs (cut from ``test_machine_telescopes``: too long for one file)."""
import math

import numpy as np
import pytest
from test_machine_telescopes import F, SITE, STARTS, TT, TURNING, V, drawn, kit, lay, smooth_check

SPLIT_FROM = "test_machine_telescopes"


@pytest.mark.parametrize("i", ("site_17m", "rotating_25m"))
def test_its_surfaces_stay_smooth(i):
    P = drawn(i, "close").parts
    got, _out = smooth_check.check(P)
    painted = [q for q in got if P[q.index].mat == "body"]
    # the paint is the bar; the rest is dark trim round the cab's panes, 149 and 110 small places when it was drawn
    assert len(painted) <= 20 and len(got) <= 160, "\n".join(q.text() for q in [*painted, *got][:20])


@pytest.mark.parametrize("i", ("site_17m", "rotating_30m"))
def test_a_road_broom_in_front_stays_within_the_limit(i):
    sp = V.change(STARTS[i][1], tool="broom")
    assert kit.triangles(F.make(sp, "near").parts) <= 60000


@pytest.mark.parametrize("i", [*SITE, *TURNING])
def test_far_away_it_stays_light(i):
    """The two biggest turning ones had 6,010 and 6,112 triangles with their legs in three parts."""
    assert kit.triangles(F.make(STARTS[i][1], "light").parts) <= 6000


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
