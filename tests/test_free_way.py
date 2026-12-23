"""The free way of a slide or a turn from the shapes (task 0852j): ``core/free_way.py`` and ``core/joint_ways.py`` – hand
cases with answers worked out on paper, and the words and limits made of them. No Blender project is needed."""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import auto_contacts as AC
from fresing_render.core import free_way as FW
from fresing_render.core import joint_ways as W
from fresing_render.core.clash_pairs import MeshStore

X, Z, O = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.0, 0.0)


def box(lo, hi):
    v = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], np.float64)
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def tube(r, z0, z1, rin=0.0, n=48):
    a = np.arange(n) * 2 * math.pi / n
    c = np.stack([np.cos(a), np.sin(a)], 1)
    ring = lambda q, z: np.c_[c * q, np.full(n, z)]  # noqa: E731
    v, t = [ring(r, z0), ring(r, z1), ring(rin, z0), ring(rin, z1)], []
    for k in range(n):
        m = (k + 1) % n
        t += [(k, m, n + m), (k, n + m, n + k), (k, 2 * n + m, m), (k, 2 * n + k, 2 * n + m),
              (n + k, n + m, 3 * n + m), (n + k, 3 * n + m, 3 * n + k)]
        if rin:
            t += [(2 * n + k, 3 * n + m, 2 * n + m), (2 * n + k, 3 * n + k, 3 * n + m)]
    return np.concatenate(v), np.array(t)


def go(kind, direction, moving, still, places=None, **kw):
    store, out = MeshStore(), []
    for k, (v, t) in enumerate((*moving, *still)):
        out.append(FW.add(store, str(k), v, t, np.eye(4) if places is None or places[k] is None else places[k]))
    return FW.free_way(kind, O, direction, out[:len(moving)], out[len(moving):], store, **kw)


CUBE = box((0, 0, 0), (0.1, 0.1, 0.1))


def test_a_slide_ends_at_the_first_part_each_way_and_names_it():
    w = go(FW.SLIDE, X, [CUBE], [box((0.35, 0, 0), (0.4, 0.2, 0.2)), box((-0.2, 0.05, 0.05), (-0.1, 0.5, 0.06)),
                                 box((0.2, 0.3, 0), (0.3, 0.5, 0.2))])           # (the third stands beside the way)
    assert w.minus.way == pytest.approx(0.1, abs=5e-5) and w.minus.hit == 1
    assert w.plus.way == pytest.approx(0.25, abs=5e-5) and w.plus.hit == 0


def test_what_it_slides_on_does_not_stop_it():
    w = go(FW.SLIDE, X, [CUBE], [box((-1, -1, -0.1), (1, 1, 0)), box((0.35, 0, 0), (0.4, 0.2, 0.2))])
    assert w.minus.open and w.plus.way == pytest.approx(0.25, abs=5e-5) and w.plus.hit == 1


def test_two_bars_that_cross_meet_edge_on_face():
    w = go(FW.SLIDE, Z, [box((-0.5, -0.01, 0), (0.5, 0.01, 0.02))], [box((-0.01, -0.5, 0.12), (0.01, 0.5, 0.14))])
    assert w.minus.open and w.plus.way == pytest.approx(0.1, abs=5e-5)


def test_a_shaft_turns_freely_in_its_bore_and_its_collar_stops_the_slide():
    bore = tube(0.05, 0.0, 0.1, 0.02)
    assert go(FW.TURN, Z, [tube(0.02, -0.2, 0.2)], [bore]).plus.open
    w = go(FW.SLIDE, Z, [tube(0.02, -0.2, 0.2), tube(0.04, -0.1, -0.05)], [bore])
    assert w.plus.way == pytest.approx(0.05, abs=1e-4) and w.plus.mover == 1 and w.minus.open


def test_an_arm_turns_until_it_meets_a_post():
    w = go(FW.TURN, Z, [box((0, -0.02, 0), (1, 0.02, 0.05))], [box((-0.03, 0.8, 0), (0.03, 0.86, 0.1))])
    by_hand = math.atan2(0.8, 0.03) - math.asin(0.02 / math.hypot(0.8, 0.03))    # the arm's side meets the near corner
    assert w.plus.way == pytest.approx(by_hand, abs=2e-4)
    assert w.minus.way == pytest.approx(2 * math.pi - math.pi + by_hand, abs=2e-4)   # the other side, the same way round


def test_a_scaled_and_a_mirrored_part_count_in_their_real_size():
    twice, flip = np.diag([2.0, 1, 1, 1]), np.diag([-1.0, 1, 1, 1])
    wall = box((0.35, 0, 0), (0.4, 0.2, 0.2))
    assert go(FW.SLIDE, X, [CUBE], [wall], [twice, None]).plus.way == pytest.approx(0.15, abs=5e-5)
    w = go(FW.SLIDE, X, [CUBE], [box((-0.4, 0, 0), (-0.35, 0.2, 0.2))], [None, flip])      # mirrored: 0.35 … 0.4
    assert w.plus.way == pytest.approx(0.25, abs=5e-5) and w.minus.open


def test_pairs_that_may_go_through_and_stop():
    wall = box((0.35, 0, 0), (0.4, 0.2, 0.2))
    assert go(FW.SLIDE, X, [CUBE], [wall], skip={(0, 0)}).plus.open

    class Halt(Exception):
        pass

    def stop():
        raise Halt
    with pytest.raises(Halt):
        go(FW.SLIDE, X, [CUBE], [wall], stop=stop)


# ------------------------------------------------------------------------------------------------ words and limits

def test_the_words_and_the_limits_of_a_way():
    w = W.Ways(FW.SLIDE, W.Side(0.06, "SPINDLE", "STOCK"), W.Side(0.5, hit="RAIL Z", why="guide"))
    assert w.text() == "−60.0 mm (SPINDLE meets STOCK) … +500.0 mm (the end of RAIL Z)"
    assert w.text(W.GAP) == "−55.0 mm (SPINDLE meets STOCK) … +500.0 mm (the end of RAIL Z)"      # no gap at a rail's end
    assert w.limits(W.GAP, 0.1) == pytest.approx((0.045, 0.6))                    # from where it stands
    assert w.text(at=0.1).startswith("+40.0 mm (SPINDLE") and "+600.0 mm" in w.text(at=0.1)        # the joint's own values
    assert W.Ways(FW.SLIDE, W.Side(0.1, "A", "B"), W.Side(0.05996, "A", "B")).text(at=0.1) == \
        "0.0 mm (A meets B) … +159.9 mm (A meets B)"                              # rounded back, never farther
    assert w.flipped().limits() == pytest.approx((-0.5, 0.06))
    assert W.Ways(FW.TURN, W.Side(0.5, "A", "B", "", 1.0), W.Side(0.5, "A", "B", "", 0.1)).limits(0.005) == \
        pytest.approx((-0.495, 0.45))                                             # 5 mm at the place where they meet


def test_an_open_side_keeps_the_limit_the_joint_has():
    w = W.Ways(FW.SLIDE, W.Side(0.1, "A", "B"), W.Side())
    assert w.limits() == pytest.approx((-0.1, W.WIDE))
    assert w.limits(0, 0, (-3.0, 0.4)) == pytest.approx((-0.1, 0.4))


def test_free_all_round_and_held_give_no_limits():
    assert W.Ways(FW.TURN).limits() is None and "all the way round" in W.Ways(FW.TURN).text()
    held = W.Ways(FW.TURN, W.Side(0.001, "ROD", "LUG"), W.Side(0.002, "ROD", "LUG"))
    assert held.limits() is None and held.text() == "cannot move: ROD meets LUG where they stand"


@pytest.mark.parametrize("name, yes", [("STOCK 200x200x40", True), ("Werkstück", True), ("WORKPIECE_2", True),
                                       ("FINISHED PART", True), ("STOCKER ARM", False), ("BLANKET", False)])
def test_what_a_cutter_may_go_into(name, yes):
    assert W.is_workpiece(name) == yes
    assert W.through(["END MILL D10", "SPINDLE"], ["TABLE", name]) == ({(0, 1)} if yes else set())
    assert W.through(["TABLE", name], ["END MILL D10"]) == ({(1, 0)} if yes else set())


@pytest.mark.parametrize("name, yes", [("WAY COVER Y FRONT 5", True), ("HOSE 1/2", True), ("FALTENBALG X", True),
                                       ("CABLE CHAIN", True), ("BELLOWS COUPLING", False), ("COVER PLATE", False),
                                       ("TABLE", False)])
def test_what_gives_way(name, yes):
    assert W.gives_way(name) == yes


def _part(name, lo, hi):
    v, t = box(lo, hi)
    return AC.Part(name, name, AC.from_blender_like(v.astype(np.float32), t.astype(np.int32)), np.eye(4))


def test_a_slide_ends_where_its_rail_ends():
    parts = [_part("BLOCK", (0.2, 0, 0), (0.3, 0.1, 0.1)), _part("RAIL", (0, 0, 0), (1, 0.05, 0.05)),
             _part("BOX", (0.19, 0, 0), (0.31, 0.2, 0.2))]
    w = W.with_guides(W.Ways(FW.SLIDE, W.Side(), W.Side(0.9, "BLOCK", "WALL")), parts, X, [(0, 1)])
    assert w.text() == "−200.0 mm (the end of RAIL) … +700.0 mm (the end of RAIL)"
    w = W.with_guides(W.Ways(FW.SLIDE, W.Side(), W.Side(0.3, "BLOCK", "WALL")), parts, X, [(0, 1)])
    assert w.plus.hit == "WALL"                                                   # what comes first counts
    assert W.with_guides(W.Ways(FW.SLIDE), parts, X, [(0, 2)]).free               # a drawer's box is no rail
