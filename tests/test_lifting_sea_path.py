"""Check along the path (task 0833d) of a crane whose winch works at sea (task 0858d): the clearance is that of a hook that
goes with the ship, it says so, and another frame of the film does not make the result out of date."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sea_winch_scenes as W  # noqa: E402
from test_lifting_sea import LS, registered  # noqa: E402,F401


def test_the_path_is_checked_as_with_the_winch_off_and_says_so(LS):
    from fresing_render.blender import lifting_path as LP, lifting_sea as SEA
    sc = W.on_deck()
    c = W.crane(sc)
    a = W.film(sc, 6.0, [(W.P, "Slew", 1.0, 3.0, 20.0)])
    LP.use_animation(sc, a.name)                                  # (it forgets an older result)
    seen = {}
    for mode in ("OFF", "ACTIVE", "PASSIVE"):
        W.mode(sc, mode)
        if mode != "OFF":
            assert LP.stale(sc), mode                             # another mode: the words are other ones
        LP.check(sc, c)
        assert LS.is_on(W.hoist(sc).motion) == (mode != "OFF")
        row = next(r for r in LP.rows(sc) if r.id == "CLR")
        seen[mode] = (row.measure, SEA.WINCH in row.words)
        for f in (2, 37, 90):
            sc.frame_set(f)
            W.update()
            assert not LP.stale(sc), (mode, f)
    print(seen)
    assert [seen[m][1] for m in ("OFF", "ACTIVE", "PASSIVE")] == [False, True, True]
    if seen["OFF"][0] is not None:
        assert seen["ACTIVE"][0] == pytest.approx(seen["OFF"][0], abs=2e-3)


def test_a_load_and_another_crane_whose_winch_works(LS):
    """A box on the hook and the A-frame's winch at work beside it: the ropes they pay out are no change of the plan."""
    import numpy as np
    from fresing_render.blender import deck_example as DE, lifting, lifting_path as LP, lifting_rig as RG, vessel_motion as VM
    sc = W.on_deck()
    c = W.crane(sc)
    DE.set_to(sc, c, Hoist=500.0)
    w = W.crane(sc, W.A).winch
    w.speed, w.accel, w.delay = 4.0, 3.0, 0.1
    w.delay_known = True
    lifting.plan(sc).crane_index = 1
    with VM.at_rest(sc):
        h = np.array(W.hoist(sc).motion.matrix_world.translation)
        ld = lifting.new_box(sc, (1.0, 1.0, 1.0), 0.5, location=(h[0], h[1], h[2] - 6.0))
        W.update()
        pts = RG.load_points(ld)
        lo, hi = pts.min(0), pts.max(0)
        for x in (lo[0] + 0.1, hi[0] - 0.1):
            for y in (lo[1] + 0.1, hi[1] - 0.1):
                RG.add_point(sc, ld, ld.box, (x, y, hi[2]))
    ld.sling_length = 2.0
    lifting.hang(sc, c, ld)
    a = W.film(sc, 6.0, [(W.P, "Slew", 1.0, 3.0, 20.0)])
    LP.use_animation(sc, a.name)
    ld, least = lifting.plan(sc).loads[0], {}
    for modes in (("OFF", "OFF"), ("ACTIVE", "OFF"), ("ACTIVE", "ACTIVE"), ("OFF", "ACTIVE")):
        for n, m in zip((W.P, W.A), modes):
            W.mode(sc, m, n)
        LP.check(sc, c, ld)
        row = next(r for r in LP.rows(sc) if r.id == "CLR")
        least[modes] = row.measure
        for f in (2, 37, 90):
            sc.frame_set(f)
            W.update()
            assert not LP.stale(sc), (modes, f)
    print(least)
    assert max(least.values()) - min(least.values()) < 2e-3
