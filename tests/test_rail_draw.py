"""Task 0904c: tracks drawn and changed with clicks (``core/rail_draw.py``, ``core/rail_offer.py``)."""

import math
import random
from dataclasses import replace

import numpy as np
import pytest

from fresing_render.core import rail_draw as D
from fresing_render.core import rail_net as N
from fresing_render.core import rail_offer as O
from fresing_render.core import rail_types as RT
from fresing_render.core.rail_draw import Handle, Hit, Want
from fresing_render.core.rail_line import RailError


def flat(x, y):
    return np.zeros(np.shape(x))


def lay(net, clicks, want=Want(), **kw):
    net, ids = D.lay(net, clicks, want, **kw)
    return D.settle(net, ids, flat), ids


def main(use="side", long=900.0, **kw):
    return lay(N.Net("NL"), ((0, 0), (long, 0)), Want(use, **kw))[0]


def words(net):
    return [p.words for p in N.work(net).problems]


def same_line(a, b, near=0.01):
    p = a.at(np.linspace(0, a.length, 200))[0]
    _m, o, past = b.locate(p[:, 0], p[:, 1])
    return float(np.hypot(o, past).max()) < near


# ---- the list of kinds

def test_every_kind_of_track_is_offered_with_its_words():
    assert set(O.KINDS) == set(RT.TYPES) == {t for g in O.GROUPS.values() for t in g.types}
    assert {g.use for g in O.GROUPS.values()} == set(RT.USES)
    for k in O.KINDS.values():
        assert k.words.endswith(".") and k.land in RT.COUNTRIES and len(k.name) < 45
    for g in O.GROUPS:
        for c in RT.COUNTRIES:
            rows = O.of_group(g, c)
            assert rows[0].type == O.usual(g, c) and len(rows) == len(O.GROUPS[g].types)
        for t in O.GROUPS[g].types:
            assert t in O.GROUPS[O.group_of(O.GROUPS[g].use, t)].types


# ---- drawing

def test_a_track_through_clicks():
    net, ids = lay(N.Net("NL"), ((0, 0), (200, 0), (200.1, 0.1), (400, 150)))
    w = N.work(net)
    t = w.tracks[ids[0]]
    assert len(net.tracks) == 1 and len(t.bends) == 1 and not w.problems and t.bends[0].r >= RT.USES["yard"].r_min
    assert net.tracks[0].name == "Track 1" and t.height(0)[0] == pytest.approx(D.M.lift(t))
    assert N.from_text(N.to_text(net)) == net
    with pytest.raises(RailError, match="two places"):
        D.lay(net, ((0, 0), (0.1, 0)), Want())


def test_the_kind_is_the_country_s_own_until_another_is_chosen():
    net, a = lay(N.Net("NL"), ((0, 0), (200, 0)), Want("yard", "nl_yard"))
    net, b = lay(net, ((0, 20), (200, 20)), Want("yard", "nl_yard_timber"))
    assert net.track(a[0]).type == "" and net.track(b[0]).type == "nl_yard_timber"


@pytest.mark.parametrize("to", [(350, 40), (350, -40), (-50, 40), (-50, -40)])
def test_a_track_from_another_one_makes_a_turnout(to):
    net = main()
    n, ids = lay(net, ((150, 0.4), to, (to[0] * 3 - 300, to[1])), start=Hit("t1", 150.0))
    w = N.work(n)
    p = n.points[0]
    assert (p.way, p.hand) == (1 if to[0] > 150 else -1, "left" if (to[1] > 0) == (to[0] > 150) else "right")
    assert p.name == "Turnout 1" and p.row == "NL 1:9" and not w.problems
    # the ways part where the click was, and the track is as high as the one it leaves
    assert p.m + p.way * D.RP.sizes(RT.POINTS[p.row])[0] == pytest.approx(150.0)
    assert w.tracks[ids[0]].height(0)[0] == pytest.approx(w.tracks["t1"].height(p.m)[0])
    assert w.route(N.Place("t1", 0 if p.way > 0 else 900, p.way), N.Place(ids[0], w.tracks[ids[0]].length, 1)) is not None


def test_the_angle_drawn_chooses_the_turnout():
    def row(y, use="side"):
        n, _ids = lay(main(use), ((100, 0), (500, y)), Want(use), start=Hit("t1", 100.0))
        return n.points[0].row
    assert row(150) == "NL 1:9" and row(400 / 12) == "NL 1:12" and row(400 / 18.5) == "NL 1:18.5"
    assert row(100, "main") == "NL 1:15" and row(200, "tram") == "tram 50" and row(60, "tram") == "tram 100"


def test_a_track_between_two_tracks():
    net = main()
    net, _b = lay(net, ((0, 60), (900, 60)), Want("side"))
    n, ids = lay(net, ((200, 0), (400, 60)), start=Hit("t1", 200.0), end=Hit("t2", 400.0))
    w = N.work(n)
    assert not w.problems and len(n.points) == 2 and w.tracks[ids[0]].lead[1] > 20
    assert w.route(N.Place("t1", 0), N.Place("t2", 890)) is not None


def test_two_clicks_on_tracks_side_by_side_make_a_crossover_and_a_second_one_a_scissors():
    net = main(count=2)
    assert len(net.tracks) == 2 and net.tracks[1].beside == ("t1", -4.0)
    n, ids = lay(net, ((200, 0), (240, -4)), start=Hit("t1", 200.0), end=Hit("t2", 240.0))
    assert len(n.points) == 2 and not words(n)
    n, ids = lay(n, ((240, 0), (200, -4)), start=Hit("t1", 238.0), end=Hit("t2", 200.0))
    assert len(n.points) == 5 and [p.name for p in n.points if p.row.startswith("diamond")] == ["Crossing 1"]
    w = N.work(n)
    assert w.route(N.Place("t1", 0), N.Place("t2", 890)) and w.route(N.Place("t2", 0), N.Place("t1", 890))


def test_going_on_from_an_end():
    net = main(long=300.0)
    h = D.hit(net, 302.0, 0.5, reach=4.0)
    assert h == Hit("t1", 300.0, "end")
    n, ids = lay(net, ((302, 0.5), (600, 60), (900, 60)), start=h)
    w = N.work(n)
    assert n.track(ids[0]).start == "t1.end" and not w.problems
    assert w.tracks[ids[0]].line.start[:2] == pytest.approx((300, 0))
    assert D.hit(n, 300.0, 0.5, reach=4.0).end == "" and D.hit(n, 1.0, 0.5).end == "start"


def test_a_ring():
    P = [(0, 0), (400, 0), (400, 400), (0, 400)]
    n, ids = lay(N.Net("NL"), P, closed=True)
    w = N.work(n)
    assert w.tracks[ids[0]].closed and not w.problems
    n, _ids = lay(n, ((200, 0), (500, -50), (800, -50)), start=Hit(ids[0], float(w.tracks[ids[0]].line.locate(200, 0)[0])))
    assert not words(n)


def test_side_by_side_from_a_turnout_they_begin_where_there_is_room():
    n, ids = lay(main(), ((100, 0), (400, 40), (700, 40)), Want("yard", count=3), start=Hit("t1", 100.0))
    assert len(ids) == 3 and not words(n)
    assert n.track(ids[1]).beside[1] == 4.5 and n.track(ids[2]).beside[1] == 9.0


def test_a_turnout_finds_its_place_beside_another_one():
    n, _a = lay(main(), ((100, 0), (300, 60)), start=Hit("t1", 100.0))
    n, _b = lay(n, ((110, 0), (300, -60)), start=Hit("t1", 110.0))
    assert not {p.kind for p in N.work(n).problems} & {"overlap", "turnout"}
    n, _b = lay(n, ((899, 0), (1100, -60)), start=Hit("t1", 899.0))
    assert not {p.kind for p in N.work(n).problems} & {"overlap", "turnout"}


def test_a_yard():
    n, ids = D.yard(main(), "t1", 100.0, 6, 150.0, "left")
    n = D.settle(n, ids, flat)
    assert len(ids) == 6 and not words(n) and [t.name for t in n.tracks] == [f"Track {i}" for i in range(1, 8)]
    n, ids = D.yard(main(), "t1", 700.0, 4, 150.0, "right", -1)
    assert len(ids) == 4
    n, ids = D.yard(main(), "t1", 60.0, 3, 150.0, "right", 1, True)
    assert all(n.track(i).end for i in ids)
    n, ids = D.yard(main("tram"), "t1", 60.0, 3, 50.0, "right", 1, want=Want("tram"))     # (wider apart: this turnout is)
    assert len(ids) == 3


# ---- crossings

def test_crossings_come_move_and_go():
    n = main()
    n, ids = lay(n, ((300, -100), (400, 100)))
    assert [(p.row, p.name) for p in n.points] == [("diamond", "Crossing 1")] and not words(n)
    n = D.set_row(n, "x1", "diamond 1:9")
    h = D.handles(n, ids[0])
    m = D.settle(D.move(n, ids[0], h[0], (320, -100)), ids, flat)
    assert m.points[0].row == "diamond 1:9" and m.points[0].m > n.points[0].m
    m = D.settle(D.move(D.move(m, ids[0], D.handles(m, ids[0])[0], (320, 50)), ids[0], h[1], (420, 100)), ids, flat)
    assert not m.points


def test_a_flat_crossing_gets_the_usual_one():
    n, _ids = lay(main(), ((200, -20), (560, 20)))
    assert n.points[0].row == "diamond 1:9" and not words(n)
    assert D.set_row(n, "x1", "double slip 1:9").points[0].row == "double slip 1:9"


def test_high_over_another_track_is_a_bridge():
    n = main()
    n, ids = D.lay(n, ((300, -300), (400, 300)), Want("mountain"))
    n = n.put(replace(n.track(ids[0]), heights=((0.0, 9.0),), follow=False))
    assert not D.settle(n, ids, flat).points


# ---- changing

def test_a_point_dragged_added_and_deleted_keeps_the_radius_typed():
    n, (a,) = lay(N.Net("NL"), ((0, 0), (300, 0), (600, 200), (900, 200)))
    n = D.set_radius(n, a, 1, 250.0)
    assert D.radius_of(n, a, 1) == (pytest.approx(250.0), 250.0) and D.radius_of(n, a, 0) == (0.0, 0.0)
    n, i = D.insert(n, a, 100.0, (150, -30))
    assert i == 1 and D.radius_of(n, a, 2)[1] == 250.0
    n = D.move(n, a, D.handles(n, a)[1], (150, -10))
    assert n.track(a).points[1] == (150.0, -10.0)
    n = D.delete(n, a, D.handles(n, a)[1])
    assert len(n.track(a).points) == 4 and D.radius_of(n, a, 1)[1] == 250.0
    with pytest.raises(RailError):
        D.set_radius(n, a, 1, 2.0)
    n = D.delete(D.delete(n, a, D.handles(n, a)[1]), a, D.handles(n, a)[1])
    with pytest.raises(RailError, match="remove the track"):
        D.delete(n, a, D.handles(n, a)[0])


def test_a_joined_end_slides_lets_go_and_joins_again():
    n, (b,) = lay(main(), ((150, 0), (420, 50), (700, 50)), start=Hit("t1", 150.0))
    h = D.handles(n, b)[0]
    assert h.what == "join" and (h.x, h.y) == (pytest.approx(150.0), pytest.approx(0.0))
    s = D.settle(D.move(n, b, h, (200, 2)), (b,), flat)
    assert D.handles(s, b)[0].x == pytest.approx(200.0) and not words(s)
    f = D.settle(D.move(n, b, h, (150, 20)), (b,), flat)
    assert not f.points and f.track(b).points[0] == (150.0, 20.0) and not f.track(b).start
    j = D.settle(D.move(f, b, D.handles(f, b)[0], (120, 0), Hit("t1", 120.0)), (b,), flat)
    assert j.track(b).start and len(j.points) == 1 and not words(j)
    d = D.delete(n, b, h)
    assert not d.points and not d.track(b).start


def test_an_end_put_on_its_own_other_end_closes_the_ring():
    n, (a,) = lay(N.Net("NL"), ((0, 0), (400, 0), (400, 400), (0, 400), (0, 60)))
    n = D.move(n, a, D.handles(n, a)[4], (0, 1), Hit(a, 0.0, "start"))
    assert n.track(a).closed and len(n.track(a).points) == 4 and not words(n)


def test_what_hangs_on_a_track_cannot_carry_it():
    n, (b,) = lay(main(), ((150, 0), (420, 50), (700, 50)), start=Hit("t1", 150.0))
    with pytest.raises(RailError, match="hangs on"):
        D.join(n, "t1", 1, b, 200.0)


@pytest.mark.parametrize("m", [100.0, 420.0, 700.0])
def test_split_keeps_the_line(m):
    n = main()
    n, (b,) = lay(n, ((500, 0), (650, 40), (850, 40)), start=Hit("t1", 500.0))
    n, (c,) = lay(n, ((700, -60), (760, 90)))
    was = N.work(n)
    s, new = D.split(n, "t1", m)
    s = D.settle(s, ("t1", new), flat)
    w = N.work(s)
    assert s.track(new).start == "t1.end" and w.tracks["t1"].length + w.tracks[new].length == pytest.approx(900.0)
    assert same_line(was.tracks[b].line, w.tracks[b].line) and len(s.points) == len(n.points) and not w.problems


def test_split_a_bent_one_a_ring_and_one_beside():
    n, (a, b) = lay(N.Net("NL"), ((0, 0), (300, 0), (600, 200), (900, 200)), Want("yard", count=2))
    was = N.work(n)
    s, c = D.split(n, a, 450.0)
    w = N.work(s)
    ln = w.tracks[a].line
    assert same_line(ln, was.tracks[a].line) and same_line(w.tracks[c].line, was.tracks[a].line)
    assert same_line(w.tracks[b].line, was.tracks[b].line) and not s.track(b).beside
    s, c = D.split(n, b, 100.0)
    assert same_line(N.work(s).tracks[c].line, was.tracks[b].line) and s.track(a) == n.track(a)
    n, (r,) = lay(N.Net("NL"), ((0, 0), (400, 0), (400, 400), (0, 400)), closed=True)
    was = N.work(n)
    s, c = D.split(n, r, 100.0)
    w = N.work(s)
    assert c == "" and not w.tracks[r].closed and same_line(was.tracks[r].line, w.tracks[r].line)


def test_a_ring_with_straights_is_cut_open_in_one():
    n, (r,) = lay(N.Net("NL"), ((0, 0), (900, 0), (900, 700), (0, 700)), closed=True)
    was = N.work(n).tracks[r].line
    s, _c = D.split(n, r, 300.0)
    now = N.work(s).tracks[r]
    assert len(s.track(r).points) == 6 and not now.closed and same_line(was, now.line)


def test_a_track_that_is_one_bend_is_not_cut():
    n, (r,) = lay(N.Net("NL"), ((0, 0), (200, 0), (200, 200)))
    n = D.set_radius(n, r, 1, 200.0)
    with pytest.raises(RailError, match="one long bend"):
        D.split(n, r, 100.0)


def test_a_point_put_into_a_ring():
    P = ((0, 0), (400, 0), (400, 400), (0, 400))
    n, (r,) = lay(N.Net("NL"), P, closed=True)
    ln = N.work(n).tracks[r].line
    for xy, i in (((200, -20), 1), ((420, 200), 2), ((200, 420), 3), ((-20, 200), 4)):
        m, k = D.insert(n, r, float(ln.locate(*xy)[0]), xy)
        assert k == i and m.track(r).points[i] == xy and m.track(r).closed


def test_split_refuses_a_turnout():
    n, _b = lay(main(), ((500, 0), (650, 40), (850, 40)), start=Hit("t1", 500.0))
    with pytest.raises(RailError, match="Turnout 1 lies there"):
        D.split(n, "t1", 505.0)


def test_remove_leaves_the_others_where_they_lie():
    n, (b,) = lay(main(count=2), ((150, 0), (420, 50), (700, 50)), start=Hit("t1", 150.0))
    was = N.work(n)
    r = D.settle(D.remove(n, "t1"), (), flat)
    w = N.work(r)
    assert {t.id for t in r.tracks} == {"t2", b} and not r.points
    assert same_line(was.tracks["t2"].line, w.tracks["t2"].line) and same_line(was.tracks[b].line, w.tracks[b].line)
    assert w.tracks[b].height(0)[0] == pytest.approx(was.tracks[b].height(0)[0], abs=1e-3)
    r = D.remove(n, b)
    assert not r.points and len(r.tracks) == 2


def test_another_turnout_in_its_place():
    n, (b,) = lay(main(), ((150, 0), (400, 50), (700, 50)), start=Hit("t1", 150.0))
    m = D.set_row(n, "w1", "NL 1:15")
    assert D.handles(m, b)[0].x == pytest.approx(150.0)
    with pytest.raises(RailError, match="cannot become"):
        D.set_row(n, "w1", "diamond")
    r = D.remove_point(n, "w1")
    assert not r.points and not r.track(b).start


def test_beside_a_stretch_the_stretch_stays():
    n, (a, b) = lay(N.Net("NL"), ((0, 0), (900, 0)), Want("yard", count=2))
    n = n.put(replace(n.track(b), beside=(a, -4.5, 200.0, 900.0)))
    m = D.move(n, a, D.handles(n, a)[0], (-100, 0))
    assert m.track(b).beside[2:] == (pytest.approx(300.0), pytest.approx(1000.0))


def test_on_a_floor():
    n, (a, b) = lay(N.Net("NL"), ((0, 0), (60, 0), (120, 1)), Want("industry", "cast_in", 2, floor=True, heights=(2.5, 2.5, 2.5)))
    w = N.work(n)
    assert n.track(a).heights == ((0.0, 2.5),) and w.tracks[b].height(10.0)[0] == pytest.approx(2.5)
    n, (c,) = lay(n, ((20, 0), (60, 20)), Want("industry", "cast_in", floor=True, heights=(2.5, 2.5)), start=Hit(a, 20.0))
    assert N.work(n).tracks[c].height(30.0)[0] == pytest.approx(2.5, abs=0.01)
    n, (a,) = lay(N.Net("NL"), ((0, 0), (100, 0)), Want("industry", "cast_in", floor=True, heights=(1.0, 1.4)))
    assert N.work(n).tracks[a].height(50.0)[0] == pytest.approx(1.2, abs=0.01)


def test_heights_over_hills_and_a_crossing_there():
    def hill(x, y):
        return 3.0 * np.sin(np.asarray(x) / 200.0) + 2.0 * np.cos(np.asarray(y) / 150.0)
    n, a = D.lay(N.Net("NL"), ((0, 0), (900, 0)), Want("side"))
    n = D.settle(n, a, hill)
    n, b = D.lay(n, ((300, -200), (420, 200)), Want("side"))
    n = D.settle(n, b, hill)
    n, c = D.lay(n, ((500, 0), (650, 40), (850, 40)), Want("side"), start=Hit("t1", 500.0))
    n = D.settle(n, c, hill)
    assert len(n.points) == 2 and not [p for p in N.work(n).problems if p.kind == "height"], words(n)


def test_a_yard_as_long_as_it_is_dragged():
    for both in (False, True):
        for way, m in ((1, 100.0), (-1, 800.0)):
            n, ids = D.yard_to(main(), "t1", m, 4, 500.0, "left", way, both)
            w = N.work(n)
            far = max((abs(q.m - m) for q in w.nodes.values() if q.track == "t1"), default=0.0) if both else \
                max(abs(w.tracks[i].line.end[0] - m) for i in ids)
            assert far == pytest.approx(500.0, abs=2.0), (both, way)


def test_a_height_typed():
    n, (a,) = lay(N.Net("NL"), ((0, 0), (900, 0)), Want("side"))
    z = N.work(n).tracks[a].height(0)[0]
    m = D.settle(D.set_height(n, a, 450.0, z + 2.0), (a,), flat)
    w = N.work(m)
    assert w.tracks[a].height(450.0)[0] == pytest.approx(z + 2.0, abs=2e-3) and w.tracks[a].height(5.0)[0] == pytest.approx(z, abs=0.01)
    assert not m.track(a).follow and not w.problems
    m = D.set_height(n, a, 0.0, z + 50.0)
    assert N.work(m).tracks[a].height(0.0)[0] == pytest.approx(z + 50.0)
    for at in (10.0, 200.0, 880.0):                         # near an end, on a short track
        k = lay(N.Net("NL"), ((0, 0), (900, 0)), Want("main"))[0]
        assert N.work(D.set_height(k, a, at, z + 5.0)).tracks[a].height(at)[0] == pytest.approx(z + 5.0, abs=5e-3)
    # a branch goes along, and a track that crosses it
    n, (b,) = lay(n, ((400, 0), (650, 30), (850, 30)), start=Hit(a, 400.0))
    n, (c,) = lay(n, ((500, -300), (560, 300)), Want("side"))
    m = D.settle(D.set_height(n, a, 450.0, z + 1.0), (a,), flat)
    w = N.work(m)
    ma, mb, _turn = w.nodes["x1"].mid
    assert not [p for p in w.problems if p.kind == "height"] and w.tracks[a].height(ma)[0] > z + 0.1
    assert w.tracks[c].height(mb)[0] == pytest.approx(w.tracks[a].height(ma)[0], abs=0.01)


# ---- anything at random: never a crash, never a net that cannot be worked out, only refusals in words

@pytest.mark.parametrize("seed", range(12))
def test_random_drawing(seed):
    r = random.Random(seed)
    net = N.Net(r.choice(list(RT.COUNTRIES)))
    refused = 0

    def spot():
        return r.uniform(0, 700), r.uniform(0, 500)
    for _ in range(18):
        w = N.work(net)
        ids = [t.id for t in net.tracks]
        what = r.choice(["lay", "lay", "move", "insert", "delete", "radius", "split", "remove", "yard", "row", "kind"]) if ids else "lay"
        try:
            if what == "lay":
                g = O.GROUPS[r.choice(list(O.GROUPS))]
                pts = [spot() for _ in range(r.randint(2, 4))]
                ends = []
                for k in (0, -1):
                    h = None
                    if ids and r.random() < 0.5:
                        i = r.choice(ids)
                        q = w.tracks[i].line.at(r.uniform(0, w.tracks[i].length))[0]
                        pts[k] = tuple(q)
                        h = D.hit(w, *q)
                    ends.append(h)
                new, got = D.lay(w, pts, Want(g.use, r.choice(("", *g.types)), r.choice((1, 1, 2, 3))), *ends)
            elif what == "yard":
                i = r.choice(ids)
                new, got = D.yard(w, i, r.uniform(0, w.tracks[i].length), r.randint(1, 5), r.uniform(20, 120), r.choice(("left", "right")),
                                  r.choice((1, -1)), r.random() < 0.3)
            elif what == "row":
                if not net.points:
                    continue
                p = r.choice(net.points)
                new, got = D.set_row(w, p.id, r.choice(list(RT.POINTS))), ids
            elif what == "split":
                i = r.choice(ids)
                new, j = D.split(w, i, r.uniform(0, w.tracks[i].length))
                got = (i, j)
            elif what == "remove":
                new, got = D.remove(w, r.choice(ids)), ()
            elif what == "kind":
                i = r.choice(ids)
                g = O.GROUPS[r.choice(list(O.GROUPS))]
                new, got = D.set_kind(w, i, g.use, r.choice(g.types)), (i,)
            else:
                i = r.choice(ids)
                hs = D.handles(w, i)
                got = (i,)
                if not hs:
                    continue
                h = r.choice(hs)
                if what == "move":
                    xy = spot()
                    new = D.move(w, i, h, xy, D.hit(w, *xy, reach=20.0))
                elif what == "insert":
                    new, _k = D.insert(w, i, r.uniform(0, w.tracks[i].length), spot())
                elif what == "delete":
                    new = D.delete(w, i, h)
                else:
                    new = D.set_radius(w, i, h.i, r.choice((0.0, 60.0, 300.0)))
            net = D.settle(new, got, lambda x, y: 0.004 * x)
        except RailError as exc:
            assert str(exc)[0].isupper() or str(exc)[0] == "'", str(exc)
            refused += 1
        w = N.work(net)
        assert N.from_text(N.to_text(net)) == net
        assert len({t.name for t in net.tracks}) == len(net.tracks)
        carried = {D._node_of(e) for t in net.tracks for e in (t.start, t.end)}
        assert all(p.id in carried for p in net.points if RT.POINTS[p.row].shape == "simple")
        assert all(math.isfinite(t.length) for t in w.tracks.values())
    assert refused < 12
