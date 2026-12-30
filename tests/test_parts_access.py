"""Task 0859d: stairs, ladder, rails, gratings, walkway, cable tray and fence hold their rules at every size."""
import math
import random

import numpy as np
import pytest

from fresing_render.core.parts import access, check, get
from fresing_render.core.parts.shapes import mesh_of

BENT = [[2000, 1500, 0], [0, 3000, 0], [-1500, 0, 0]]


def made(kind, **s):
    k = get(kind)
    s = k.settle({**k.start, **s}).s
    return k, s, {f"{a}/{n}" if a else n: (look, mesh_of(p)) for a, ps in k.parts(s).items() for n, (look, p) in ps.items()}


# ---- stairs

@pytest.mark.parametrize("deg", (27, 32, 38, 45))
def test_every_step_is_inside_the_rule(deg):
    for H in range(300, 15001, 37):
        c = access.Steps(H, deg)
        assert c.n * c.rise == pytest.approx(H) and sum(c.flights) == c.n and min(c.flights) >= 2
        assert 600 - 1e-6 <= c.going + 2 * c.rise <= 660 + 1e-6 and 210 <= c.going <= 310, (H, c.rise, c.going)
        assert len(c.flights) == 1 if H <= 4000 else max(c.flights) * c.rise <= 3000 + 1e-6


@pytest.mark.parametrize("H", (300, 2400, 4000, 4500, 9000))
def test_a_stair_ends_at_its_floor(H):
    k, s, m = made("stairs", height=H, width=900)
    sides = m["Sides"][1].v
    assert sides[:, 2].min() == pytest.approx(0, abs=1e-6) and sides[:, 2].max() == pytest.approx(H, abs=1e-6)
    assert abs(sides[:, 0].max() - k.run(s)) < 1e-6
    treads = m["Treads"][1].v
    assert np.ptp(treads[:, 1]) <= 900                                    # the clear width is between the sides
    assert not ((np.abs(sides[:, 1]) < 449) & (sides[:, 2] > 10.01) & (np.abs(sides[:, 1]) > 1)).any() or H > 4000
    rail = m["Handrails"][1].v
    assert rail[:, 2].max() == pytest.approx(H + 1000, abs=95)                  # (its last corner is round)
    if H == 2400:                                                        # in the middle of a flight: 900 … 1000 above the noses
        c = access.Steps(H, 38)
        ends = rail[(rail[:, 1] > 0) & (np.abs(rail[:, 0] - 0.0) < 60)]
        assert 900 <= (ends[:, 2] - c.rise / c.going * ends[:, 0]).max() - c.rise <= 1000 + 5


def test_what_a_stair_says():
    k = get("stairs")
    n = k.notes(k.settle({**k.start, "height": 5000, "width": 700, "rails": "left"}).s)
    assert "2 flights" in n and "800 mm" in n
    assert "two handrails" in k.notes(k.settle({**k.start, "width": 1200, "rails": "left"}).s)


# ---- ladder

@pytest.mark.parametrize("H", (600, 1000, 2350, 2999, 3000, 4500, 7777, 10000))
def test_a_ladder_holds_its_rule(H):
    k, s, m = made("ladder", height=H)
    r = k.rungs(s)
    assert 100 - 1e-6 <= r[0] <= 400 and r[-1] == H and np.allclose(np.diff(r), 280)
    v = m["Ladder"][1].v
    assert v[:, 2].max() == pytest.approx(H + 1100)
    x = s["wall"]
    if H >= 3000:                                                        # the cage: 650 … 800 deep, from 2200 … 3000 up
        cage = v[v[:, 0] > x + 100]
        assert 650 <= cage[:, 0].max() - x - 6.5 <= 800 and 2200 <= cage[:, 2].min() <= 3000
        hoops = np.unique(np.round(cage[(cage[:, 0] > x + 650)][:, 2], 1))
        assert np.diff(hoops).max() <= 1500
    else:
        assert v[:, 0].max() <= x + 31


def test_the_uprights_of_a_cage_stand_close():
    _k, s, m = made("ladder", height=5000)
    v = m["Ladder"][1].v
    top = v[(v[:, 0] > s["wall"] + 35) & (v[:, 2] > v[:, 2].max() - 2)]
    a = np.unwrap(np.sort(np.arctan2(top[:, 1], top[:, 0] - s["wall"] - 350)))
    assert np.diff(a).max() * 350 <= 300


def test_too_high_a_ladder_says_so():
    k = get("ladder")
    assert "6 m" in k.read("14 m", k.start).note


# ---- rails

@pytest.mark.parametrize("more", ([], BENT, [[1500, 1500, 1200], [300, 0, 0], [0, 2000, 0]]))
@pytest.mark.parametrize("ends", ("closed", "plain"))
def test_posts_stand_close_enough(more, ends):
    for L in (300, 1000, 2950, 6100):
        k, s, m = made("handrail", length=L, more=more, ends=ends)
        d = access.stretch(k.path(s))
        ps = k.posts(s)
        assert (np.diff(ps) > 50).all() and np.diff(ps).max(initial=0) <= 1500 + 700
        inside = [np.diff([p for p in ps if a <= p <= b]).max(initial=0) for a, b in zip(d, d[1:])]
        assert max(inside) <= 1500 + 1e-6
        assert ps[0] <= 1500 and d[-1] - ps[-1] <= 1500


@pytest.mark.parametrize("height", (500, 900, 1100, 1200, 1500))
def test_no_gap_in_a_rail_is_over_500(height):
    n = access.knees_for(height, 42.4)
    room = height - 42.4 - access.TOE - access.TOE_UP - n * 0.8 * 42.4
    assert room / (n + 1) <= 500 + 17                                     # (the lowest one is measured to the tube's middle)
    k, s, m = made("handrail", height=height)
    assert m["Rail"][1].v[:, 2].max() == pytest.approx(height, abs=0.2)


def test_a_rail_follows_a_slope():
    k, s, m = made("handrail", length=3000, rise=1500)
    v = m["Rail"][1].v
    end = v[v[:, 0] > 2950]
    assert end[:, 2].max() == pytest.approx(1500 + 1100, abs=90)
    t, frame = k.drawn(s, ((1000, 1000, 0), (1000, 4000, 1500), (3000, 4000, 1500)))
    p = np.c_[k.path(t.s), np.ones(3)] @ frame.T
    assert np.allclose(p[:, :3], ((1000, 1000, 0), (1000, 4000, 1500), (3000, 4000, 1500)), atol=0.1)


def test_bad_corners_are_left_out():
    assert access.clean_steps([[1000, 0], "x", [float("nan"), 1], [5, 5, 0], [-1000, 0, 0], [0, 1000, 5000]], (1, 0)) == [[1000, 0, 0], [0, 1000, 1000]]
    assert access.clean_steps("nonsense", (1, 0)) == []


# ---- gratings, walkway

def test_a_long_grating_is_drawn_light():
    k, s, m = made("grating", l=6000, w=2000)
    assert m["Grating"][0] == "open" and len(m["Grating"][1].t) == 12 and "drawn light" in k.notes(s)
    _k, _s, m = made("grating")
    assert m["Grating"][0] == "galvanised"
    lo, hi = m["Grating"][1].v.min(0), m["Grating"][1].v.max(0)
    assert np.allclose(hi - lo, (1000, 600, 30))


@pytest.mark.parametrize("L", (500, 1049, 3000, 12000, 30000))
def test_a_walkway_is_one_floor(L):
    k, s, m = made("walkway", length=L)
    v = m["Floor"][1].v
    assert v[:, 2].max() == pytest.approx(s["beam"], abs=1e-6)
    assert np.ptp(v[:, 0]) == pytest.approx(L - 4, abs=0.1) and np.ptp(v[:, 1]) <= s["width"]
    assert m["Handrails"][1].v[:, 2].max() == pytest.approx(s["beam"] + 1100, abs=0.2)
    t, frame = k.drawn(s, ((0, 0, 3000), (0, L, 3000)))
    assert (frame @ (0, 0, s["beam"], 1))[2] == pytest.approx(3000)       # its floor lies on the line


# ---- cable tray, fence

def test_cables_lie_in_the_tray():
    k = get("cable_tray")
    for w in (50, 300, 600):
        s = k.settle({**k.start, "width": w, "cables": 20, "thick": 30}).s
        at = k.lie(s)
        for i, (y, z, r) in enumerate(at):
            assert abs(y) + r <= w / 2 and z - r >= 0.7
            assert all(math.hypot(y - q[0], z - q[1]) >= r + q[2] - 1e-6 for q in at[:i])
        assert ("fit" in k.notes(s)) == (len(at) < 20)


def test_a_tray_goes_up_a_wall():
    k = get("cable_tray")
    t, m = k.drawn(k.start, ((100, 0, 0), (100, 0, 2500)))
    assert t.s["length"] == 2500 and np.allclose((m @ (2500, 0, 0, 1))[:3], (100, 0, 2500))


@pytest.mark.parametrize("more", ([], BENT))
@pytest.mark.parametrize("door", ("left", "right", "none"))
def test_a_fence_is_closed(door, more):
    for L in (1000, 1400, 4000, 9000):
        for at in (0, 300, 2000, 30000):
            k = get("fence")
            s = k.settle({**k.start, "length": L, "door": door, "at": at, "more": more}).s
            ps, bays, dr = k.bays(s)
            assert bays[0][0] == 0 and bays[-1][1] == pytest.approx(access.stretch(k.path(s))[-1])
            assert all(a[1] == pytest.approx(b[0]) for a, b in zip(bays, bays[1:])) and len(ps) == len(bays) + 1
            assert all(b - a <= 1500 + 1e-6 for a, b in bays if (a, b) != dr) and min(b - a for a, b in bays) > 95
            assert (dr is None) == (door == "none") and (not dr or dr in bays and dr[1] - dr[0] == pytest.approx(s["wide"] + 50))


@pytest.mark.parametrize("door", ("left", "right"))
def test_the_door_opens_clear_of_its_fence(door):
    k, s, m = made("fence", door=door, at=1500)
    j, = k.joints(s)
    assert j.moves == "Door" and (j.low, j.high) == (0, 110)
    v = np.concatenate([q.v for n, (_l, q) in m.items() if n.startswith("Door/")]) - j.at
    posts = m["Posts"][1].v
    for deg in (20, 60, 110):
        a = math.radians(deg) * j.along[2]
        y = math.sin(a) * v[:, 0] + math.cos(a) * v[:, 1] + j.at[1]
        x = math.cos(a) * v[:, 0] - math.sin(a) * v[:, 1] + j.at[0]
        assert y.max() > 300 * (deg > 20)                                 # to the left of the line
        inside = (np.abs(y) < 24.9) & (posts[:, 0].min() < x)
        near = np.min([np.abs(x[inside] - c) for c in k.bays(s)[0]], axis=0) if inside.any() else np.array([99.0])
        assert near.min() >= 24, (deg, near.min())


@pytest.mark.parametrize("kind", ("handrail", "cable_tray", "fence"))
def test_any_line_gives_whole_shapes(kind):
    """The library's own check never bends a line: 25 random ones, some crossing themselves."""
    k, rnd = get(kind), random.Random(5)
    for i in range(25):
        up = lambda: rnd.choice((0, 0, rnd.uniform(-900, 900))) if i % 3 else 0
        more = [[rnd.uniform(-3000, 3000), rnd.uniform(-3000, 3000), up()] for _ in range(rnd.randint(1, 4))]
        s = k.settle({**k.start, "length": rnd.uniform(300, 5000), "more": more, **({"corner": rnd.uniform(60, 1000)} if "corner" in k.start else {})}).s
        assert k.settle(s).s == s
        assert not check.shape_problems(k, s, f"{s}")


def test_a_line_through_itself_says_so():
    k = get("cable_tray")
    t = k.settle({**k.start, "more": [[0, 2000, 0], [-1500, 0, 0], [0, -4000, 0]]})
    assert t.s["more"] == [[0, 2000, 0], [-1500, 0, 0]] and "through itself" in t.note
