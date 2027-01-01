"""Task 0843c: the ready manoeuvres without Blender – every kind of vessel comes up to a quay and a turbine, touches it and does
not go into it; the tow line is never longer than it is; the bow slips above 1.5 m of water movement and not below."""

SECS = 223      # until a run has recorded it (task 1022)

import json
import math

import numpy as np
import pytest

from fresing_render.core import drive as D
from fresing_render.core import drive_edit as E
from fresing_render.core import drive_plan as P
from fresing_render.core import drive_vessel as V
from fresing_render.core import manoeuvres as M
from fresing_render.core import vessel_kinds as VK

KINDS = [k.key for k in V.drivable()]


class Sea(D.Surface):
    def __init__(self, flow=(0.0, 0.0), wind=(0.0, 0.0)):
        self._f, self._w = flow, wind

    def flow(self, x, y, t):
        return self._f

    def wind(self, x, y, t):
        return self._w


def vessel(key):
    return V.Vessel(VK.BY_KEY[key])


def corners(m, t):
    x, y = V.middle(m, t.x, t.y, t.heading)
    c, s, a, b = np.cos(t.heading), np.sin(t.heading), m.length / 2.0, m.vessel.beam / 2.0
    return np.array([(x + p * c - q * s, y + p * s + q * c) for p in (-a, a) for q in (-b, b)])


def quay(m, start):
    """The quay's face is y = 0, the water is above it."""
    h = M.nearer_way(0.0, start, (0.0, m.vessel.beam / 2.0), m.length)
    return M.Berth(m.x_ref * math.cos(h), m.vessel.beam / 2.0 + 0.02, h, math.pi / 2.0)


def pile(m):
    """What she pushes on has its face at y = 0 too."""
    return M.Berth(0.0, m.length / 2.0 - m.x_ref + 0.02, -math.pi / 2.0, math.pi / 2.0)


def starts(m):
    L = m.length
    return ((-5.0 * L, 2.5 * L, 0.0), (-0.5 * L, 1.8 * L, -1.5), (4.0 * L, 3.0 * L, 0.5))


@pytest.mark.parametrize("key", KINDS)
@pytest.mark.parametrize("what", ("side", "bow"))
def test_every_kind_comes_up_to_it_softly_and_stays(key, what):
    m = vessel(key)
    for start in starts(m)[:3 if m.length < 60.0 else 2]:
        b = quay(m, start) if what == "side" else pile(m)
        pieces = (M.alongside if what == "side" else M.push_on)(m, start, b, 12.0)
        d = M.add(None, pieces, start, V.KIND, m.name)
        t = P.plan(d, m, 10.0, Sea())
        assert corners(m, t)[:, 1].min() > 0.0, (key, start)                       # never through the quay
        assert math.dist((t.x[-1], t.y[-1]), (b.x, b.y)) < 1e-6 and abs(D.wrap(t.heading[-1] - b.heading)) < 1e-6
        k = np.nonzero(t.piece == len(d.pieces) - 1)[0]
        still = k[t.t[k] > t.t[-1] - 11.0]
        assert np.ptp(t.x[still]) + np.ptp(t.y[still]) < 1e-9                       # stands the seconds asked, after she touched
        v = np.hypot(np.diff(t.x[k[0] - 3:]), np.diff(t.y[k[0] - 3:])) * t.fps
        assert v.max() < 0.4 and np.abs(np.diff(v)[2:]).max() < 0.08                # no jump where the pilot hands over
        assert not any("just waits" in n for n in t.notes)


def test_against_a_current_and_wind():
    for key in ("CTV", "PSV", "RIB"):
        m = vessel(key)
        start = starts(m)[0]
        for f, w in (((0.5, 0.0), (0.0, 0.0)), ((0.2, -0.3), (3.0, -4.0))):
            b = quay(m, start)
            t = P.plan(M.add(None, M.alongside(m, start, b, 8.0, carried=True), start, V.KIND, m.name), m, 10.0, Sea(f, w))
            assert math.dist((t.x[-1], t.y[-1]), (b.x, b.y)) < 1e-6, (key, f, t.notes)
            assert corners(m, t)[:, 1].min() > 0.0
            c, s = math.cos(t.heading[-1]), math.sin(t.heading[-1])
            assert t.u[-1] == pytest.approx(-(f[0] * c + f[1] * s), abs=1e-6)       # lying still, the current runs past her


def test_what_her_engines_do_there():
    m = vessel("CTV")
    start = starts(m)[0]
    d = M.add(None, M.push_on(m, start, pile(m), 20.0), start, V.KIND, m.name)
    t = P.plan(d, m, 25.0, Sea())
    assert t.ap_go[-1] == pytest.approx(M.PUSH)
    loads, _jets = V.propellers(m, t)
    assert loads[-1].max() > 0.4                                                    # white water behind her while she pushes
    m = vessel("PSV")
    b = quay(m, start)
    t = P.plan(M.add(None, M.alongside(m, starts(m)[0], b, 20.0), starts(m)[0], V.KIND, m.name), m, 25.0, Sea())
    i = int(np.argmax(t.piece == t.piece[-1])) + 40
    assert abs(t.ap_side[i:]).max() > 0.15 and t.ap_side[-1] == 0.0
    assert np.sign(t.ap_side[i:][np.abs(t.ap_side[i:]) > 0.1]).tolist()[0] == -np.sign(math.sin(b.out - b.heading))


def test_the_line_stays_an_ordinary_line():
    m = vessel("CTV")
    start = starts(m)[0]
    b = pile(m)
    d = D.from_data(json.loads(json.dumps(D.to_data(M.add(None, M.push_on(m, start, b, 15.0), start, V.KIND, m.name)))))
    i, last = 0, len(d.pieces[0].points) - 1
    assert E.wait_at(d, i, last) == 15.0
    e, _i, _j = E.stop_at(d, i, last, 40.0)                                         # the wheel on its last dot
    assert M.touches(e.pieces[1])["how"] == "bow" and e.pieces[1].seconds == 40.0
    t = P.plan(D.move_point(e, 0, 1, d.pieces[0].points[1] + (5.0, 3.0)), m, 10.0, Sea())
    assert math.dist((t.x[-1], t.y[-1]), (b.x, b.y)) < 1e-6                         # another way there, the same end
    away = D.move_point(e, 0, last, d.pieces[0].points[last] + (30.0, 30.0))
    t = P.plan(away, m, 10.0, Sea())
    assert any("just waits there" in n for n in t.notes)
    assert M.pushing(away, t).max() == 0.0
    f = E.extend(e, [(60.0, 60.0), (120.0, 80.0)])                                  # more path behind it
    f, _i, _j = E.stop_at(f, i, last, 22.0)
    assert M.touches(f.pieces[1])["how"] == "bow" and f.pieces[1].seconds == 22.0 and f.pieces[2].wait == 0.0


@pytest.mark.parametrize("key", ("RIB", "CTV", "PSV"))
def test_one_after_the_other(key):
    """Alongside, off again, up to a turbine, off again and round: each leaves what the one before held her against."""
    m = vessel(key)
    start = starts(m)[0]
    d = M.add(None, M.alongside(m, start, quay(m, start), 5.0), start, V.KIND, m.name)
    L = m.length
    b = M.Berth(6.0 * L, 8.0 * L, 0.5, 0.5 + math.pi)
    more = M.away(d, m)
    at = M.end_of(replace_pieces(d, more), m)
    d = M.add(d, [*more, *M.push_on(m, at, b, 5.0, M.berths(d))], at)
    n = len(d.pieces)
    d = M.add(d, M.away(d, m), M.end_of(d, m))
    assert d.pieces[n].reverse
    d = M.add(d, [M.turned(m, math.pi)], M.end_of(d, m))
    t = P.plan(d, m, 10.0, Sea())
    assert corners(m, t)[:, 1].min() > 0.0
    k = np.nonzero(t.piece == n - 1)[0][-1]
    assert math.dist((t.x[k], t.y[k]), (b.x, b.y)) < 1e-6
    x, y, h = M.end_of(d, m)
    assert math.dist((t.x[-1], t.y[-1]), (x, y)) < 0.35 * L and abs(D.wrap(t.heading[-1] - h)) < math.radians(4.0)
    ends = [q.points[-1] for q in d.pieces if q.kind == "drive"]
    firsts = [q.points[0] for q in d.pieces if q.kind == "drive"]
    assert all(math.dist(a, b_) < E.SAME for a, b_ in zip(ends, firsts[1:]))        # one place, one dot


def replace_pieces(d, more):
    from dataclasses import replace
    return replace(d, pieces=[*d.pieces, *more])


@pytest.mark.parametrize("angle", (-170.0, 90.0, 360.0))
def test_turn_on_the_spot_and_hold_without_a_path(angle):
    for key in ("CTV", "PSV"):
        m = vessel(key)
        d = M.add(None, [M.turned(m, math.radians(angle)), M.held(20.0)], (5.0, 6.0, 0.3), V.KIND, m.name)
        d = D.from_data(D.to_data(d))
        t = P.plan(d, m, 10.0, Sea())
        assert (t.x[0], t.y[0]) == (5.0, 6.0) and t.heading[0] == pytest.approx(0.3)
        assert math.degrees(t.heading[-1] - 0.3) == pytest.approx(angle, abs=4.0)
        k = t.piece == 0
        assert np.hypot(t.x[k] - 5.0, t.y[k] - 6.0).max() < 0.1 * m.length
        half = M.set_turn(d.pieces[0], math.radians(angle / 2.0))
        assert half.seconds < d.pieces[0].seconds and half.heading_keys[-1, 1] == pytest.approx(math.radians(angle / 2.0))
    with pytest.raises(ValueError, match="cannot turn on the spot"):
        M.turned(vessel("YACHT"), 1.0)


def test_holding_in_a_current_drifts_less_than_a_hand():
    m = vessel("PSV")
    t = P.plan(M.add(None, [M.held(120.0)], (0.0, 0.0, 0.7), V.KIND, m.name), m, 10.0, Sea((0.7, 0.7)))
    assert np.hypot(t.x, t.y).max() < 0.1


def tug_way(m, points, fps=10.0, flow=(0.0, 0.0)):
    t = P.plan(D.drawn(V.KIND, points, m.name), m, fps, Sea(flow), cruise=6.0 * M.KNOT)
    return t, np.column_stack(M.stern(m, t.x, t.y, t.heading))


@pytest.mark.parametrize("flow", ((0.0, 0.0), (0.3, -0.5)))
def test_the_tow_line_is_never_longer_than_it_is(flow):
    m = vessel("TUG")
    t, H = tug_way(m, [(0.0, 0.0), (150.0, 0.0), (300.0, 120.0), (300.0, 320.0)], flow=flow)
    for line, gap in ((40.0, 40.0), (60.0, 35.0)):                                  # taut at once, and slack at first
        start = (H[0, 0] - gap - 25.0, H[0, 1], 0.0)
        b = M.tow(H, 10.0, start, 50.0, line, flow)
        d = np.hypot(*(H - b.bow).T)
        assert d.max() <= line + 1e-6
        assert (b.x[0], b.y[0], b.heading[0]) == pytest.approx(start)
        v = np.hypot(np.gradient(b.x, 0.1), np.gradient(b.y, 0.1))
        assert np.abs(np.diff(v)).max() / 0.1 < 0.5                                 # no jerk (m/s²)
        assert np.hypot(b.x[-1] - b.x[0], b.y[-1] - b.y[0]) > 200.0
        assert b.u[len(t) // 2] > 1.5 and abs(D.wrap(b.heading[-1] - math.pi / 2)) < 0.6
        if gap < line:
            first = np.argmax(np.hypot(b.x - b.x[0], b.y - b.y[0]) > 0.05)
            assert d[first] > line - 20.1                                          # nothing moves while the line is slack


def test_a_line_that_is_too_short_is_as_long_as_the_way():
    m = vessel("TUG")
    _t, H = tug_way(m, [(0.0, 0.0), (100.0, 0.0)])
    b = M.tow(H, 10.0, (H[0, 0] - 100.0, 0.0, 0.0), 50.0, 20.0)
    assert np.hypot(*(H - b.bow).T).max() == pytest.approx(75.0, abs=0.01) and "that long" in b.notes[0]


def test_the_bow_slips_above_a_metre_and_a_half():
    t = np.arange(0.0, 120.0, 0.04)
    on = np.ones(len(t))
    for height, slips in ((1.0, False), (1.45, False), (1.6, True), (2.5, True)):   # from the lowest to the highest water
        up = 0.5 * height * np.sin(2.0 * np.pi * t / 7.0)
        more, slip = M.held_bow(up, on)
        bow = up + more
        assert (np.ptp(bow[500:]) > 0.05) == slips, height
        assert (slip[500:].max() > 1e-6) == slips
        assert np.abs(more).max() <= M.GRIP + 1e-9
    more, slip = M.held_bow(up, on * 0.0)
    assert not more.any() and not slip.any()
    heave, pitch = M.bow_to_motion(1.0, 26.0)
    assert heave + pitch * 13.0 == pytest.approx(1.0)


def test_the_bow_is_held_only_while_she_pushes():
    m = vessel("CTV")
    start = starts(m)[0]
    d = M.add(None, M.push_on(m, start, pile(m), 10.0), start, V.KIND, m.name)
    d = M.add(d, M.away(d, m), M.end_of(d, m))
    t = P.plan(d, m, 25.0, Sea())
    w = M.pushing(d, t)
    k = np.nonzero(w >= 1.0)[0]
    assert set(t.piece[k]) == {1} and 9.0 < len(k) / 25.0 < 14.0
    assert np.abs(np.diff(w)).max() < 0.05 and w[-1] == 0.0


def test_where_she_touches():
    assert M.reach([2.0, 1.0, math.nan], [10.0, 6.0, 3.0]) == 5.0
    assert M.reach([math.nan], [1.0]) is None
    assert M.face_of([(0, 0, 0)] * 2, [(1.0, 1.0, 0.0), (1.0, -1.0, 0.0)]) == pytest.approx(0.0)
    assert M.face_of([(0, 0, 0)], [(0.0, 0.0, 1.0)]) is None


def test_damaged_extra_is_an_ordinary_wait():
    m = vessel("PSV")
    for extra in ({"against": "side"}, {"against": 3, "at": [1, 2], "heading": 0}, {"against": "bow", "at": ["x", 1], "heading": 0}):
        d = D.Drive(V.KIND, m.name, [D.Piece(kind="wait", seconds=2.0, extra=extra, points=np.zeros((1, 2)))], heading=0.0)
        assert P.plan(d, m, 10.0, Sea()).seconds == pytest.approx(2.0, abs=0.1)
