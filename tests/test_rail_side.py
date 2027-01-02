"""Task 0904f2: signals, boards, platforms, fences … beside a track (``core/rail_side.py``, ``rail_side_parts.py``). No Blender."""

SECS = 144      # until a run has recorded it (task 1022)

import json
import math
from dataclasses import replace

import numpy as np
import pytest

from fresing_render.core import rail_beside_shapes as BS
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_side as SD
from fresing_render.core import rail_side_parts as SP
from fresing_render.core import rail_side_types as ST
from fresing_render.core import rail_wire as W
from fresing_render.core import rail_wire_parts as WP
from fresing_render.core.rail_line import RailError


def two(country="NL", long=1000.0, apart=4.0, use="main", bend=0.0):
    pts = ((0, 0), (0.5 * long, 0), (long, bend)) if bend else ((0, 0), (long, 0))
    return N.Net(country, (N.Track("t1", pts, use=use), N.Track("t2", (), beside=("t1", apart), use=use)))


def made(net, side=SD.Side(), wire=W.Wire(), busy=None):
    w = N.work(net)
    b = SD.Beside(w, side)
    o = W.Overhead(w, wire, b.flats) if wire is not None else None
    b.place([(*o.post_at(f, j)[:2], 0.55) for f in o.frames for j in range(len(f.posts))] if o else (), busy)
    return b, o


def line_of(country):
    return W.Wire(kind="us_main") if country in ("US", "") else W.Wire()


def yard(country="NL"):
    net, *_ = M.yard(two(country), "t1", 420.0, 3, 260.0, "right", use="side", both=False)
    return net


def of(b, kind):
    return [q for q in b.things if q.kind == kind]


# ---------------------------------------------------------------------------------------------------- where things stand

@pytest.mark.parametrize("country", ["NL", "DE", "BE", "FR", "GB", "US", ""])
def test_everything_a_line_needs_is_there_and_nothing_stands_in_anything(country):
    b, o = made(yard(country), wire=line_of(country))
    had = {q.kind for q in b.things}
    assert {"signal", "low_signal", "speed", "km", "balise", "cabinet", "end_board"} <= had, had
    posts = np.array([o.post_at(f, j)[:2] for f in o.frames for j in range(len(f.posts))])
    stand = [q for q in b.things if q.kind not in ("balise", "end_board")]
    for q in stand:
        assert np.hypot(*(posts - q.at[:2]).T).min() > 0.55 + ST.KINDS[q.kind].round - 1e-6, q.key
        clear = SD.LOW_CLEAR if q.kind == "low_signal" else SD.CLEAR
        for t in b.T.values():
            _m, off, past = t.line.locate(q.at[:1], q.at[1:2])
            assert math.hypot(off[0], past[0]) > clear - 1e-6 or q.kind == "low_signal" and t.id == q.track, (q.key, t.id)
    for i, q in enumerate(stand):
        for r in stand[:i]:
            assert np.hypot(*(q.at[:2] - r.at[:2])) > ST.KINDS[q.kind].round + ST.KINDS[r.kind].round - 1e-6, (q.key, r.key)


@pytest.mark.parametrize("country,hand", [("NL", 1), ("DE", 1), ("US", 1), ("GB", -1), ("FR", -1), ("BE", -1)])
def test_a_signal_stands_on_its_countrys_side_and_faces_its_trains(country, hand):
    b, _o = made(two(country))
    for q in of(b, "signal"):
        right = -(q.off * q.way)
        assert right * hand > 0
        assert float(q.ahead[0]) * q.way > 0.99
    ways = {q.track: q.way for q in of(b, "signal")}                   # t2 lies left of t1: right-hand trains on t1 drive ahead
    assert ways == ({"t1": 1, "t2": -1} if hand > 0 else {"t1": -1, "t2": 1})


def test_a_signal_waits_before_a_turnout():
    b, _o = made(yard())
    homes = [q for q in of(b, "signal") if q.text == "home" and q.track == "t1"]
    toes = b._toes(b.T["t1"])
    assert homes and all(any(20.0 < (a - q.m) * q.way < 80.0 for a, c in toes) or any(20.0 < (c - q.m) * q.way < 80.0 for a, c in toes) for q in homes)
    assert all(q.lit == ((0, "stop"),) for q in homes)


def test_beacons_lie_on_sleepers_in_pairs():
    b, _o = made(two())
    q = of(b, "balise")
    assert len(q) == 2 * len(of(b, "signal")) and all(abs(v.off) < 1e-9 for v in q)
    for v in q:
        assert np.abs(b.w.own_sleepers(v.track) - v.m).min() < 1e-6


def test_km_boards_count_from_the_first_kilometre():
    b, _o = made(two(), SD.Side(km0=12.34))
    q = sorted(of(b, "km"), key=lambda v: v.auto)
    assert [v.text for v in q[:3]] == ["12/4", "12/5", "12/6"] and q[0].auto == pytest.approx(60.0, abs=0.11)
    assert all(v.track == "t1" for v in q)


def test_nothing_on_a_road_or_in_water():
    def busy(X, Y):
        return (X > 100.0) & (X < 260.0)
    b, _o = made(two(), SD.Side(longs=(SD.Long("f", "fence_mesh", "t1", 0, 400, -1),)), busy=busy)
    assert not [q for q in b.things if 100 < q.at[0] < 260 and q.kind not in ("balise",)]
    a = SP.things(b)[0].arrays()
    x = a["at"][a["kind"] == WP.KIND["fence_mesh"]][:, 0]
    assert len(x) and not ((x > 98.0) & (x < 259.0)).any()
    x = a["at"][a["kind"] == WP.KIND["trough"]][:, 0]
    assert len(x) and not ((x > 100.0) & (x < 260.0)).any()


# ---------------------------------------------------------------------------------------------------- moved, taken away, added

def test_a_click_moves_removes_and_adds():
    v = SD.Side()
    b, _o = made(two(), v)
    q = of(b, "signal")[0]
    v = SD.moved(v, q, q.m + 20.0)
    b2, _o = made(two(), v)
    r = next(x for x in b2.things if x.key == q.key)
    assert r.m == pytest.approx(q.m + 20.0)
    v = SD.moved(v, r, q.m + 33.0)
    assert len(v.moved) == 1
    v = SD.removed(v, r)
    b3, _o = made(two(), v)
    assert q.key not in {x.key for x in b3.things} and not v.moved
    v = SD.added(v, "cabinet", "t1", 300.0, -1)
    v = SD.added(v, "cabinet", "t1", 300.0, -1)                        # the same once more: still one
    b4, _o = made(two(), v)
    mine = [x for x in b4.things if x.own]
    assert len(mine) == 1 and mine[0].m == 300.0 and mine[0].off < 0
    v = SD.moved(v, mine[0], 310.0)
    b5, _o = made(two(), v)
    mine = [x for x in b5.things if x.own]
    assert [x.m for x in mine] == [310.0]
    assert not SD.removed(v, mine[0]).own


def test_a_thing_taken_away_does_not_come_back_as_another():
    v = SD.Side()
    b, _o = made(two(), v)
    for q in b.things:
        v = SD.removed(v, q)
    b2, _o = made(two(), v)
    assert not b2.things, [q.key for q in b2.things]


def test_choices_survive_the_text():
    v = SD.Side(without=("trough",), km0=3.2, gone=("a",), moved=(("k", 4.0),), own=(("km", "t1", 5.0, -1, 1),),
                longs=(SD.Long("p1", "platform", "t1", 10, 90, -1, wide=5.0, ends=("wall", "ramp")), SD.Long("w", "wall_glass", "t1", 100, 200)), lit=(("k", ((0, "go"), (20, "stop"))),))
    d = json.loads(json.dumps(SD.to_dict(v)))
    assert SD.from_dict(d) == v
    d["new"] = 1
    d["own"].append(["rocket", "t1", 1.0, 1, 1])
    d["longs"].append({"id": "x", "kind": "canal", "on": "t1", "a": 0, "b": 9})
    assert SD.from_dict(d) == v
    assert SD.to_dict(SD.Side()) == {}


@pytest.mark.parametrize("bad", [dict(own=(("rocket", "t1", 1.0),)), dict(lit=(("k", ((0, "blue"),)),)), dict(km0=float("nan"))])
def test_nonsense_is_said(bad):
    with pytest.raises(RailError):
        SD.Side(**bad)
    with pytest.raises(RailError):
        SD.Long("a", "signal", "t1", 0, 1)


# ---------------------------------------------------------------------------------------------------- platforms

@pytest.mark.parametrize("country", ["NL", "DE", "FR", "GB", "US"])
@pytest.mark.parametrize("kind", ["", "nl_old"])
def test_no_post_stands_in_a_platform(country, kind):
    longs = (SD.Long("a", "platform", "t1", 300, 520, -1), SD.Long("b", "platform", "t2", 300, 520, 1))
    b, o = made(two(country), SD.Side(longs=longs), replace(line_of(country), **({"kind": kind} if kind and country == "NL" else {})))
    assert len(b.strips) == 2 and not b.problems
    P = np.array([o.post_at(f, j)[:2] for f in o.frames for j in range(len(f.posts))])
    for s in b.strips:
        assert not s.covers(P[:, 0], P[:, 1], 0.1).any()
    x = P[:, 0]
    assert ((x > 300) & (x < 520)).any()                               # the wire still goes on there
    for q in b.things:
        assert q.kind in ("balise",) or not any(s.covers(q.at[:1], q.at[1:2], 0.0)[0] for s in b.strips)


def test_an_island_is_as_wide_as_there_is_room():
    net = two(apart=10.0)
    b, o = made(net, SD.Side(longs=(SD.Long("i", "platform", "t1", 200, 400, 1),)))
    s = b.strips[0]
    assert s.other and np.allclose(s.lo, 1.70, atol=1e-3) and np.allclose(s.hi, 8.30, atol=1e-3)
    assert len(SP.guides(s)) == 2 and SP.stairs(s) == []
    P = np.array([o.post_at(f, j)[:2] for f in o.frames for j in range(len(f.posts))])
    assert not s.covers(P[:, 0], P[:, 1], 0.1).any()
    b, _o = made(two(apart=5.0), SD.Side(longs=(SD.Long("i", "platform", "t1", 200, 400, 1),)))
    assert not b.strips and "No room" in b.problems[0].words


def test_a_platforms_edge_keeps_off_in_a_bend_and_has_its_height():
    b, _o = made(two(bend=160.0), SD.Side(longs=(SD.Long("a", "platform", "t1", 420, 600, -1),)))
    s = b.strips[0]
    k = np.abs(s.track.at(s.m).k)
    assert (s.lo >= 1.70 + 30.0 * k - 1e-9).all() and s.lo.max() > 1.71
    m = SP.platform(s).data()
    P, _d, _out = s.at(s.m, s.lo)
    assert abs(m["co"][:, 2].max() - (P[:, 2].max() + 0.76)) < 1.2     # (a stair's hand rail stands higher)
    d = np.array([s.track.line.locate(p[:1], p[1:2])[1][0] for p in m["co"][:: max(1, len(m["co"]) // 300)]])
    assert np.abs(d).min() > 1.69


def test_a_platform_too_short_says_so():
    b, _o = made(two(), SD.Side(longs=(SD.Long("a", "platform", "t1", 100, 104, -1),)))
    assert not b.strips and "short" in b.problems[0].kind


def test_what_stands_on_a_platform_leaves_the_guide_strip_free():
    b, _o = made(two(), SD.Side(longs=(SD.Long("a", "platform", "t1", 300, 520, -1),)))
    s = b.strips[0]
    a = SP.things(b)[0].arrays()
    n = 0
    for name, half in (("plat_lamp", 0.13), ("shelter", 0.50), ("bench", 0.20), ("bin", 0.23), ("track_sign", 0.09)):
        at = a["at"][a["kind"] == WP.KIND[name]]
        assert len(at), name
        o = -s.track.line.locate(at[:, 0], at[:, 1])[1] - 1.70
        assert (o - half > SP.guides(s)[0][0] + 0.15 + 0.55).all() and (o < 4.0).all(), name
        n += len(at)
    assert n > 15


# ---------------------------------------------------------------------------------------------------- fences and noise walls

@pytest.mark.parametrize("kind", ST.FENCES)
def test_a_fence_follows_the_ground_and_stops_for_a_track(kind):
    net = replace(two(), tracks=(*two().tracks, N.Track("x", ((300, -60), (300, -3.5)), use="side")))
    b, _o = made(net, SD.Side(by_itself=False, longs=(SD.Long("f", kind, "t1", 200, 400, -1),)), None)
    q = SP.things(b, lambda X, Y: -0.7 + 0.01 * np.asarray(X))[0].arrays()
    at = q["at"][q["kind"] == WP.KIND[kind]]
    assert len(at) > 60
    assert np.allclose(at[:, 2], -0.7 + 0.01 * at[:, 0] + (0.05 if kind in ("fence_mesh", "fence_pales") else 0.0), atol=1e-6)
    assert np.abs(at[:, 0] - 300.0).min() > 2.0


@pytest.mark.parametrize("kind", ST.WALLS)
def test_a_noise_wall_reaches_its_height_and_the_ground(kind):
    b, _o = made(two(), SD.Side(by_itself=False, longs=(SD.Long("w", kind, "t1", 200, 400, -1),)), None)
    q = SP.things(b)[0].arrays()
    kind = b.strips[0].kind.id
    n = WP.KIND[kind]
    at, size = q["at"][q["kind"] == n], q["size"][q["kind"] == n]
    top = at[:, 2] + 0.5 * size[:, 2]
    rails = b.T["t1"].at(np.array([300.0])).mid[0, 2]
    assert 0.0 <= top.max() - rails - ST.KINDS[kind].high < 0.55
    assert (np.abs(at[:, 1] + ST.KINDS[kind].off) < 0.3).all()


def test_fast_lines_are_fenced_in():
    b, _o = made(two(use="high_speed"))
    f = [s for s in b.strips if s.kind.group == "fence"]
    assert len(f) == 2 and all(s.by_app for s in f) and not of(b, "signal")
    v = SD.Side(gone=(f[0].long.id,))
    assert len(made(two(use="high_speed"), v)[0].strips) == 1


# ---------------------------------------------------------------------------------------------------- signals that change

class _Ride:
    """A train of ``long`` metres that drives over a track at 20 m/s from metre 0 on."""

    def __init__(self, track, long, back=False, total=1000.0):
        self.track, self.long, self.back, self.total = track, long, back, total

    def over(self, track, a, b):
        if track != self.track:
            return []
        if self.back:
            a, b = self.total - b, self.total - a
        return [(a / 20.0, (b + self.long) / 20.0)]


def test_signals_go_red_behind_a_train_then_yellow_then_green():
    net = two(long=3000.0)
    b, _o = made(net)
    qs = sorted((q for q in of(b, "signal") if q.track == "t1"), key=lambda q: q.m)
    assert len(qs) == 3
    lit = SD.by_trains(b, [(_Ride("t1", 100.0), lambda s: 1 + 25 * s)])
    for i, q in enumerate(qs):
        end = qs[i + 1].m if i < 2 else 3000.0
        rows = dict(lit[q.key])
        assert rows[round(1 + 25 * q.m / 20.0)] == "stop"
        free = round(1 + 25 * (end + 100.0) / 20.0 + 3)
        assert rows[free] == ("caution" if i < 2 else "go")
        assert [a for _f, a in lit[q.key]][-1] == "go"
    assert lit[qs[0].key][0][1] in ("go", "caution")
    other = [q for q in of(b, "signal") if q.track == "t2"]
    assert all([a for _f, a in lit[q.key]] == ["go"] for q in other)


def test_lamps_shine_one_after_the_other():
    b, _o = made(two())
    q = of(b, "signal")[0]
    v = SD.Side(lit=((q.key, ((0, "go"), (50, "stop"), (90, "caution"))),))
    b, _o = made(two(), v)
    p, lamps = SP.things(b)
    mine = [r for r in lamps if np.hypot(*(r[0][:2] - q.at[:2])) < 1.0]
    assert [(r[4], r[5]) for r in mine] == [(-math.inf, 50), (50, 90), (90, math.inf)]
    assert [r[3] for r in mine] == [ST.LAMPS[c] for c in ("green", "red", "yellow")]
    a = p.arrays()                                                     # one that never changes is a part like any other
    assert (a["kind"] == WP.KIND["lamp_disc"]).sum() >= len(of(b, "signal")) - 1


# ---------------------------------------------------------------------------------------------------- shapes, words

def test_every_thing_has_a_plain_name_and_a_sentence():
    for k in ST.KINDS.values():
        assert k.words[0].isupper() and k.about.endswith(".") and len(k.about) < 130, k.id
    assert {k for g in ST.GROUPS.values() for k in g} - {"fence"} <= set(ST.THINGS)


NEW = [n for n in BS.PARTS if BS.PARTS[n].make.__module__.endswith("rail_side_shapes")]


@pytest.mark.parametrize("name", NEW)
def test_a_shape_has_three_levels_each_lighter(name):
    n = [BS.shape(name, lv).triangles for lv in BS.LEVELS]
    assert n[0] >= n[1] >= n[2] > 0 and n[2] <= 400
    a = [BS.shape(name, lv).arrays() for lv in BS.LEVELS]
    boxes = [(np.asarray(q["co"]).reshape(-1, 3).min(0), np.asarray(q["co"]).reshape(-1, 3).max(0)) for q in a]
    for lo, hi in boxes[1:]:
        assert np.abs(lo - boxes[0][0]).max() < 0.45 and np.abs(hi - boxes[0][1]).max() < 0.65, name


COVERED = {"wheel", "warn", "switch", "clamp_beam", "bond", "wall_stone"}      # faces inside a hub, behind a plate, between two baskets


def in_one_plane(name, level) -> list:
    """Pairs of faces that lie in the same plane, look the same way and cover each other: Cycles draws those black."""
    s = BS.shape(name, level).arrays()
    co, end = s["co"], np.cumsum(s["counts"])
    planes: dict = {}
    for i, (a, b) in enumerate(zip(end - s["counts"], end)):
        P = co[s["loops"][a:b]]
        n = np.cross(P - P[0], np.roll(P, -1, 0) - P[0]).sum(0)
        area = np.linalg.norm(n) / 2
        if area < 1e-4 or s["mat"][i] in (BS.MAT["print"], BS.MAT["yellow"]):   # too small; black as it is; a plate's back
            continue
        n = n / (2 * area)
        if n[2] < -0.99:                                   # stands on something
            continue
        planes.setdefault((*np.round(n, 3) + 0.0, round(float(n @ P[0]) / 1e-4)), []).append((i, P, n))
    out = []
    for faces in planes.values():
        for i, P, n in faces:
            for j, Q, _ in faces:
                if i == j:
                    continue
                c = P.mean(0)
                e = np.roll(Q, -1, 0) - Q
                X = np.vstack([c, c + 0.9 * (P - c)])
                inside = (np.einsum("ijk,k->ij", np.cross(e[None], X[:, None] - Q[None]), n) > 1e-7).all(1)
                if inside.any():
                    out.append((i, j, tuple(np.round(X[inside][0], 3))))
    return out


@pytest.mark.parametrize("level", BS.LEVELS)
def test_no_two_faces_in_one_place(level):
    """A door's frame of three boxes crossed at its corners: two black squares in the picture."""
    bad = {n: in_one_plane(n, level)[:3] for n in BS.PARTS if n not in COVERED}
    assert {n: v for n, v in bad.items() if v} == {}


@pytest.mark.parametrize("name", ("board_square", "board_round", "board_km", "board_end"))
def test_nothing_of_the_back_comes_through_a_board(name):
    """The bars that hold a board to its post lay across its number (seen in a picture)."""
    s = BS.shape(name, "fine").arrays()
    for i, (n, end) in enumerate(zip(s["counts"], np.cumsum(s["counts"]))):
        if s["mat"][i] in (BS.MAT["alu"], BS.MAT["steel"]):
            assert s["co"][s["loops"][end - n:end]][:, 1].max() < -0.002


@pytest.mark.parametrize("seed", (1022, 1024, 1028, 1041, 1058, 2003, 2011, 2019))
def test_platforms_and_posts_by_chance(seed):
    """Tracks, a yard, platforms anywhere and posts a user drags into them: no post in a platform, nothing in something else. (The first
    five went wrong: a post between two tracks, the post behind a buffer, a post dragged past the track's end into the one there.)"""
    r = np.random.default_rng(seed)
    long, use = float(r.uniform(600, 1200)), str(r.choice(["main", "side", "tram"]))
    many, gap = int(r.integers(2, 4)), float(r.choice([4.0, 9.0, 11.0]))
    bend = float(r.uniform(-0.2, 0.2)) * long * float(r.random() < 0.6)
    net = N.Net(str(r.choice(["NL", "DE", "BE", "GB", "US"])), (N.Track("t1", ((0, 0), (0.5 * long, 0), (long, bend)) if bend else ((0, 0), (long, 0)), use=use),
                                                                *(N.Track(f"t{j}", (), beside=("t1", gap * (j - 1)), use=use) for j in range(2, many + 1))))
    try:
        net, *_ = M.yard(net, "t1", float(r.uniform(60, 0.4 * long)), int(r.integers(1, 5)), float(r.uniform(80, 300)), "right", use="side")
    except N.RailError:
        pass
    a = float(r.uniform(0, 0.7 * long))
    longs = (SD.Long("p", "platform", str(r.choice(["t1", "t2"])), a, a + float(r.uniform(60, 250)), int(r.choice([-1, 1])), wide=float(r.choice([0, 3, 6]))),
             SD.Long("f", "fence_mesh", "t1", 0, 200, -1))
    wire = W.Wire(kind="tram_arm" if use == "tram" else str(r.choice(["de_main", "nl_old", "us_main"])))
    b, o = made(net, SD.Side(longs=longs), wire)
    for i in r.integers(len(o.frames), size=3):
        f = o.frames[int(i)]
        wire = replace(wire, own=(*wire.own, ("t1", a + 5.0), ("t1", a + 5.0)),
                       moved=tuple({q[:2]: q for q in (*wire.moved, (f.track, f.auto, float(r.choice([a + 20.0, 5000.0]))))}.values()))
    b, o = made(net, SD.Side(longs=longs), wire)
    import fresing_render.core.rail_wire_parts as WP
    for q in (WP.overhead(o)[0], SP.things(b)[0]):
        q = q.arrays()
        assert np.isfinite(q["at"]).all() and np.isfinite(q["quat"]).all()
    P = np.array([o.post_at(f, j)[:2] for f in o.frames for j in range(len(f.posts)) if j not in f.same])
    X = np.array([q.at[:2] for q in b.things if q.kind not in ("balise", "trough", "end_board")]).reshape(-1, 2)
    for s in b.strips:
        assert s.long.kind != "platform" or not s.covers(P[:, 0], P[:, 1], 0.05).any()
        assert not len(X) or not s.covers(X[:, 0], X[:, 1], 0.0).any()
    A = np.concatenate([P, X])
    D = np.linalg.norm(A[:, None] - A[None], axis=2) + 99.0 * np.eye(len(A))
    assert D.min() > 0.5
