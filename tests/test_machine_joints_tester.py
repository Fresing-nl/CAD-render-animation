"""Task 0908a, the independent tester's checks of standing, walking and reaching (his own measures, not the author's).
 The faults he found are among them, mended."""
import math
import re

import bpy                                                       # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core.vehicles import machine_frame as F, machine_stand as MS

DIG, WALK = F.starts()["digger_22t"][1], F.starts()["walker_14t"][1]


def slope(deg, way):
    k, w = math.tan(math.radians(deg)), math.radians(way)
    return lambda x, y: k * (x * math.cos(w) + y * math.sin(w))


def under(sp, S, ground):
    """{leg: (tyre's gap, foot plate's gap)}: the drawn wheel and foot at the pose, against the ground; below 0 = in it."""
    lay = F.FRAME.layout({**sp, **S.pose})
    st, W, out = lay.rig.solve(lay.pose), S.matrix(), {}
    for leg in ("fl", "fr", "rl", "rr"):
        put = next(p for p in lay.rig.puts if p.shape in ("wheel", "walk_wheel") and p.on == f"wheel_{leg}")
        M, (r, w) = W @ st.M[put.on], next((a.r, a.w) for a in lay.axles)
        a, y = np.meshgrid(np.radians(np.arange(0, 360, 2)), np.linspace(-.3, .3, 7) * w)
        P = np.stack([put.at[0] + r * np.cos(a), put.at[1] + y, put.at[2] + r * np.sin(a)], -1).reshape(-1, 3)
        P = P @ M[:3, :3].T + M[:3, 3]
        foot = None
        for node, p in lay.rig.marks:
            if node == f"foot_{leg}":
                q = W[:3, :3] @ np.asarray(st.at(node, p)) + W[:3, 3]
                foot = float(q[2] - ground(q[0], q[1]))
        out[leg] = float((P[:, 2] - ground(P[:, 0], P[:, 1])).min()), foot
    return out


@pytest.mark.parametrize("deg,way", [(0, 0), (15, 40), (22, 0), (20, 200), (24, 180)])
def test_every_wheel_touches_and_it_is_level(deg, way):
    g = slope(deg, way)
    S = MS.stand(WALK, g)
    assert S.level and S.lean < .1 and not S.words
    assert max(abs(t) for t, _ in under(WALK, S, g).values()) < .01


def test_the_slope_it_says_it_levels_is_true():
    for way in (0, 75, 180, 240):
        n = int(re.search(r"level up to (\d+)°", " ".join(MS.stand(WALK, slope(50, way)).words))[1])
        assert MS.stand(WALK, slope(n - .1, way)).level and not MS.stand(WALK, slope(n + 1.1, way)).level


@pytest.mark.parametrize("deg", [25, 35])
def test_the_foot_beside_a_standing_wheel_is_not_in_the_ground(deg):
    g = slope(deg, 90)
    assert min(f for _, f in under(WALK, MS.stand(WALK, g), g).values() if f is not None) > -.01


def test_reach_finds_places_in_front_and_follows_a_line():
    for sp, far in ((DIG, 6.0), ({**DIG, "tilt": "rotor_two"}, 6.0), (WALK, 5.0)):
        before = None
        for k in range(40):
            R = MS.reach(sp, (far - .03 * k, .5, .3 - .01 * k), before=before)
            assert R.off < .02 and not R.words
            if before:
                assert max(abs(R.pose[i] - before[i]) for i in R.pose) < 6
            before = R.pose


def test_reach_finds_a_place_from_any_pose_it_comes_from():
    at = (-1.39, 4.173, -4.62)
    assert MS.reach(DIG, at).off < .02
    assert MS.reach(DIG, at, before={"slew": -149.3, "raise": 21.8, "stick": -130.2, "curl": -90.5}).off < .02


def test_it_walks_over_a_ditch_of_a_metre():
    W = MS.steps(WALK, (0, 0), (12, 0), lambda x, y: -1.5 * (abs(x - 6) < .5))
    assert not W.why and W.rows and all(b.t > a.t for a, b in zip(W.rows, W.rows[1:]))
    assert math.dist(W.rows[-1].middle[:2], (12, 0)) < .05


def test_a_hole_ahead_does_not_stop_it_at_its_start():
    W = MS.steps(WALK, (0, 0), (12, 0), lambda x, y: np.where(abs(x - 6) < 1.15, np.nan, 0 * x))
    assert len(W.rows) > 5 and "4.2 m" not in W.why


@pytest.mark.parametrize("call", [lambda: MS.stand(WALK, lambda x, y: 0 * x, at=(math.nan, 0)),
                                  lambda: MS.reach(DIG, (7, 0, 1), before={"to_raise": math.nan}), lambda: MS.reach(DIG, (5, 0))])
def test_a_number_that_is_none_is_said(call):
    assert call().words


@pytest.mark.parametrize("ground", [lambda x, y: np.full(np.shape(x), np.nan), lambda x, y: np.where(x > 0, np.nan, 0 * x)])
def test_a_digger_on_tracks_without_ground_is_said(ground):
    S = MS.stand(DIG, ground)
    assert S.lean < 60 and any("no ground" in w or "cannot stand" in w for w in S.words)


def test_an_eight_tonne_machine():
    words = [c.text for c in F.FRAME.layout({**DIG, "size": "8", "wheelbase": 4.5}).clashes]
    assert not any(w.startswith("A 8 ") for w in words)


def test_a_thumb_on_a_front_shovel():
    import machine_hits as H
    lay = F.FRAME.layout({**DIG, "size": "50", "arm": "digger_shovel", "coupler": "hitch", "tool": "sorting", "thumb": "thumb"})
    assert lay.clashes or max([h[1] for h in H.hits(lay, nodes=True)], default=0) <= .025
