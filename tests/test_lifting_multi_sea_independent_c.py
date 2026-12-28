"""Task 0858f in Blender, by the independent tester: cranes on vessels of the list, a vessel that sails, three cranes. The drawn legs
are measured in Blender's matrices (``multi_sea_scenes.look``)."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import multi_sea_scenes as M  # noqa: E402
import sea_winch_scenes as W  # noqa: E402
from multi_sea_scenes import NEAR  # noqa: E402
from test_lifting_sea import registered  # noqa: E402,F401

SPLIT_FROM = "test_lifting_multi_sea_independent"


def test_two_vessels_tension_against_the_other_deck():
    """FAULT: Build stops with AttributeError ('numpy.ndarray' object has no attribute 'x'): lifting_multi_sea._under."""
    from fresing_render.blender import lifting_multi_sea as MS, winch_sea as WS
    sc, it, _ua, ub = M.ships("TWO")
    c = M.cranes(sc, it)[0]
    c.sea_on_name, c.sea_on = "Berta", WS.SHIP + ub
    WS.set_mode(sc, c, "TENSION")
    M.quiet(sc)
    assert MS.why(sc, c) == "" and not MS.line(sc, it)[1]
    assert M.build(sc, it) == []
    m, h = M.look(sc, it), M.hangs(sc, it)
    assert np.abs(m["leg"][h[8:-8]]).max() < NEAR


def test_both_cranes_on_one_vessel_of_the_list_that_sails():
    """Must work. FAULT: the same AttributeError at Build, lying still or sailing."""
    from fresing_render.blender import lifting_multi_sea as MS, vessel_sail as VS, winch_sea as WS
    sc, it, ua, _ub = M.ships("ONE")
    WS.set_mode(sc, M.cranes(sc, it)[0], "ACTIVE")
    sh = VS.ship(sc, ua)
    x, y = VS.start_of(sc, sh)[:2]
    VS.set_line(sh, [(x, y), (x + 160.0, y + 10.0), (x + 260.0, y + 90.0)])
    sh.begins, sh.speed = "SAILING", 6.0
    W.update()
    assert MS.refused(sc, it) == ""
    assert M.build(sc, it) == []
    m = M.look(sc, it)
    assert np.abs(m["leg"]).max() < NEAR and np.linalg.norm(m["load"][-1][:3, 3] - m["load"][0][:3, 3]) > 20.0


def test_a_vessel_that_sails_away_from_the_quay_is_refused():
    from fresing_render.blender import lifting_multi as ML, lifting_multi_sea as MS, vessel_sail as VS
    from fresing_render.core import lifting as L
    sc, it, ua, _ub = M.ships("QUAY")
    sh = VS.ship(sc, ua)
    x, y = VS.start_of(sc, sh)[:2]
    VS.set_line(sh, [(x, y), (x + 160.0, y + 10.0)])
    sh.begins, sh.speed = "SAILING", 6.0
    W.update()
    no = MS.refused(sc, it)
    assert "Anna" in no and "sails" in no and not any(w.lower() in no.lower() for w in L.FORBIDDEN_WORDS)
    assert MS.line(sc, it) == (no, True) and any(no in p for p in ML.problems(sc, it))
    assert any("sail" in w for w in M.build(sc, it, 4.0))
    assert any("sails" in p for p in ML.check(sc, it).problems)


@pytest.fixture(scope="module")
def three(registered):  # noqa: F811
    from fresing_render.blender import deck_example as DE, lifting, lifting_multi as ML, lifting_rig as RG
    from fresing_render.blender import multi_sea_example as X, vessel_motion as VM
    from fresing_render.core import lifting_multi as MM
    sc = W.new()
    sc.fresing.background = "DECK"
    W.update()
    q, names = X.quay(sc), []
    for x, y, t, on in ((1.9, 6.6, 90.0, None), (-6.6, 6.6, 90.0, None), (-2.35, 20.0, -90.0, q)):
        c = lifting.place(bpy.context, DE.item("pedestal"), (x, y, 0.0), math.radians(t), on=on or bpy.data.objects[DE.FLOOR])
        names.append(c.name)
        DE.set_to(sc, c, **X.POSE)
        c.winch.speed, c.winch.accel, c.winch.delay_known, c.winch.delay = 6.0, 5.0, True, 0.05
    ld = lifting.new_box(sc, (9.4, 1.6, 0.6), 3.0, location=(-2.35, 13.2, 0.0), name="Slab")
    ld.clearance = 0.0
    W.update()
    for x, y in ((1.9, 12.8), (-6.6, 12.8), (-2.35, 13.8)):
        RG.add_point(sc, ld, ld.box, (x, y, 0.6))
    for p in ld.points:
        p.length = 1.2
    it = ML.add(sc, ld, [lifting.crane_named(sc, n) for n in names], "Three")
    for p, n in zip(ld.points, names):
        ML.hold(it, p.name, n)
    assert not ML.propose(sc, it, MM.tandem_poses(ML.core_lift(sc, it, with_motions=False), lift_by=1.0, travel=(0.0, 0.3))).problems
    VM.add_marks(sc, [lifting.crane_named(sc, names[2]).root], "STILL")
    sc.fresing.sea_state = "ROUGH"
    VM.settings(sc).enabled = True
    VM.changed(sc)
    W.update()
    return sc


@pytest.mark.parametrize("mode", ["ACTIVE", "OFF"])
def test_three_cranes_two_of_them_on_the_ship(three, mode):
    """FAULT with Off (small): 34 mm off in the four pictures after the lift-off and before the set-down (the 3-D hang is worked out
    every 0.2 s and a smooth curve runs through the corner where the load comes off the ground)."""
    from fresing_render.blender import animation, winch_sea as WS
    sc, it = three, M.first(three)
    animation.clear_keys(sc)
    WS.set_mode(sc, M.cranes(sc, it)[0], mode)
    assert [c.sea_mode for c in M.cranes(sc, it)] == [mode, mode, "OFF"]
    M.build(sc, it, 8.0)
    m, h = M.look(sc, it), M.hangs(sc, it)
    off = np.abs(m["leg"][h]).max(axis=1)
    assert off.max() < NEAR, {int(f) + 1: round(float(x) * 1000, 1) for f, x in zip(h, off) if x > NEAR}
