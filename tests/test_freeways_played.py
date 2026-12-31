"""Task 1000a, no Blender: the take-apart as it is played (``core/freeways_played.py``) and the piece the assembly starts
with (``core/freeways.stand``), on boxes and tubes made here."""

import numpy as np

from fresing_render.core import freeways as F
from fresing_render.core import freeways_played as P

UP = (0.0, 0.0, 1.0)


def box(uid, lo, hi, **kw):
    lo, hi = np.array(lo, float), np.array(hi, float)
    p = np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    t = np.array([x for a, b, c, d in q for x in ((a, b, c), (a, c, d))])
    return F.Piece(uid, p, t, name=uid, **kw)


def tube(uid, x, y, z0, z1, r0, r1, n=24, **kw):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = lambda r, z: np.stack((x + r * np.cos(a), y + r * np.sin(a), np.full(n, z)), axis=1)  # noqa: E731
    p = np.concatenate((ring(r1, z0), ring(r1, z1), ring(r0, z0), ring(r0, z1)))
    t = []
    for i in range(n):
        j = (i + 1) % n
        t += [(i, j, n + j), (i, n + j, n + i), (2 * n + j, 2 * n + i, 3 * n + i), (2 * n + j, 3 * n + i, 3 * n + j),
              (j, i, 2 * n + i), (j, 2 * n + i, 2 * n + j), (n + i, n + j, 3 * n + j), (n + i, 3 * n + j, 3 * n + i)]
    return F.Piece(uid, p, np.array(t), axis=(np.array((x, y, z0)), np.array(UP)), name=uid, **kw)


def played(res, pieces):
    m = F.Model(pieces)
    by = res.by_uid()
    moves = [[(by[p.uid].offset, by[p.uid].window)] if by[p.uid].status == "out" else [] for p in pieces]
    return P.touches(m, moves)


def test_two_straight_moves_that_cross_are_found_and_when():
    m = F.Model([box("A", (0, 0, 0), (1, 1, 1)), box("B", (3, 0, 0), (4, 1, 1))])
    hit = P.touches(m, [[((5.0, 0, 0), (0.0, 1.0))], []])
    assert [(t.i, t.j) for t in hit] == [(0, 1)] and abs(hit[0].t - 2.0 / 5.0) < 0.01
    # B leaves first: free; both at the same speed: never
    assert P.touches(m, [[((5.0, 0, 0), (0.5, 1.0))], [((0, 0, 5.0), (0.0, 0.5))]]) == []
    assert P.touches(m, [[((5.0, 0, 0), (0.0, 1.0))], [((5.0, 0, 0), (0.0, 1.0))]]) == []
    # known pairs are not tested
    assert P.touches(m, [[((5.0, 0, 0), (0.0, 1.0))], []], bodies=([7, 7],)) == []


def test_nothing_slips_through_between_two_frames():
    """A thin plate crossed in a hundredth of the time line."""
    m = F.Model([box("A", (0, 0, 0), (0.1, 1, 1)), box("PLATE", (5, 0, 0), (5.001, 1, 1))])
    got = P.touches(m, [[((10.0, 0, 0), (0.495, 0.505))], []])
    assert len(got) == 1 and 0.495 < got[0].t < 0.505


def test_easing_moves_the_moment_not_the_answer():
    m = F.Model([box("A", (0, 0, 0), (1, 1, 1)), box("B", (3, 0, 0), (4, 1, 1))])
    slow = P.touches(m, [[((5.0, 0, 0), (0.0, 1.0))], []], ease=lambda s: s * s)
    assert len(slow) == 1 and abs(slow[0].t - np.sqrt(0.4)) < 0.01


def test_a_piece_does_not_go_through_one_that_is_parked():
    """A slides out of the frame to where B, which left before it, hangs: one of them makes room."""
    pieces = [box("BASE", (-3, -3, -1), (3, 3, 0)), box("A", (0, -0.5, 0.01), (1, 0.5, 1)),
              box("LID", (-0.2, -0.7, 1.02), (1.2, 0.7, 1.2)), box("WALL", (-0.5, -0.7, 0.01), (-0.2, 0.7, 1.0)),
              box("POST", (1.3, -0.7, 0.01), (1.5, 0.7, 1.0))]
    F.stand(pieces, UP)
    res = F.solve(pieces)
    assert res.counts()["out"] == 4 and played(res, pieces) == []
    for spread in (0.0, 0.3, 2.5):                      # another spread: still nothing meets
        assert played(F.respread(res, spread), pieces) == [], spread


def test_a_lip_on_a_big_plate_is_seen():
    """The gantry's side plate: 12 mm of half a metre slide over a rail that is parked beside it."""
    m = F.Model([box("SIDE", (0, 0, 0), (0.012, 0.5, 0.5)), box("RAIL", (0.0, 1.0, 0.49), (0.02, 1.4, 0.51))])
    assert P.touches(m, [[((0, 1.0, 0), (0.0, 1.0))], []])


def test_a_washer_waits_until_its_bolt_is_out():
    head = tube("BOLT", 0, 0, 0.02, 0.03, 0.0001, 0.01, fastener=True)
    shank = tube("BOLT", 0, 0, -0.02, 0.02, 0.0001, 0.005)
    bolt = F.Piece("BOLT", np.concatenate((head.points, shank.points)),
                   np.concatenate((head.tris, shank.tris + len(head.points))), axis=head.axis, fastener=True, name="BOLT")
    pieces = [box("PLATE", (-0.1, -0.1, -0.05), (0.1, 0.1, 0.017)), bolt,
              tube("WASHER", 0, 0, 0.0175, 0.0195, 0.0055, 0.011, fastener=True)]
    F.stand(pieces, UP)
    by = F.solve(pieces).by_uid()
    assert by["BOLT"].status == by["WASHER"].status == "out" and by["BOLT"].round < by["WASHER"].round
    assert played(F.solve(pieces), pieces) == []


def test_starts_with_what_the_machine_stands_on():
    big = box("ARM", (0, 0, 2), (4, 4, 6))
    foot = box("FRAME", (0, 0, 0), (4, 4, 0.2))
    screw = box("SCREW", (1, 1, 0), (1.1, 1.1, 0.3), fastener=True)
    pieces = [big, foot, screw]
    assert F.stand(pieces, UP) == 1 and foot.start and foot.ground and not screw.ground
    assert F.stand(pieces, (0, 0, -1)) == 0             # turned over: the arm lies on the ground
    assert F.stand(pieces, UP, 0) == 0 and big.start and not foot.start      # the user's pick
    assert F.solve(pieces).by_uid()["ARM"].status == "base"


def test_small_feet_carry_the_frame_and_a_loose_shaft_has_no_ground():
    feet = [box(f"FOOT{k}", (x, y, 0), (x + 0.1, y + 0.1, 0.1)) for k, (x, y) in
            enumerate(((0, 0), (3.9, 0), (0, 3.9), (3.9, 3.9)))]
    frame, tank = box("FRAME", (0, 0, 0.1), (4, 4, 0.3)), box("TANK", (0, 0, 0.3), (4, 4, 3))
    pieces = feet + [tank, frame]
    assert pieces[F.stand(pieces, UP)].uid == "FRAME"
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    lying = tube("SHAFT", 0, 0, 0, 3, 0.01, 0.2, n=48)
    lying.points = lying.points[:, [2, 0, 1]]
    ring = tube("RING", 0, 0, 1, 1.2, 0.2, 0.3, n=48)
    ring.points = ring.points[:, [2, 0, 1]]
    both = [ring, lying]
    assert both[F.stand(both, UP)].uid == "SHAFT" and len(a)
    assert F.stand([], UP) is None


def test_what_stands_on_the_ground_leaves_after_the_rest():
    pieces = [box("BED", (0, 0, 0), (4, 4, 0.5)), box("STAND", (5, 0, 0), (6, 1, 1)), box("DISC", (5, 0, 1.01), (6, 1, 1.2)),
              box("TOP", (0, 0, 0.51), (4, 4, 1))]
    F.stand(pieces, UP)
    by = F.solve(pieces).by_uid()
    assert by["BED"].status == "base" and by["STAND"].round == max(a.round for a in by.values())


def test_drawn_into_each_other():
    a, b, c = (F.Mesh(p.points, p.tris) for p in (box("A", (0, 0, 0), (1, 1, 1)), box("B", (0.5, 0.2, 0.2), (2, 0.8, 0.8)),
                                                  box("C", (1.0, 0, 0), (2, 1, 1))))
    assert P.inside(b, a) and not P.inside(a, c) and not P.inside(c, a)
    pin, bore = tube("PIN", 0, 0, -1, 1, 0.001, 0.1, n=24), tube("BORE", 0, 0, -0.5, 0.5, 0.1, 0.3, n=16)
    p, q = F.Mesh(pin.points, pin.tris), F.Mesh(bore.points, bore.tris)
    assert not P.inside(p, q) and not P.inside(q, p)    # a round face in a bore of other facets
