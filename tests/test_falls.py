"""Task 0850a: falling water without Blender (core/falls.py) – the choices and how they find their place again, the
shapes' numbers (drops leave the lip and land where a thrown body does, rocks from their number), the limits 0.3-10 m x
1-30 m, the hole cut in the river's mesh.

    ~/venv/bin/python -m pytest -q tests/test_falls.py
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from fresing_render.core import falls as F
from fresing_render.core import terrain as T
from fresing_render.core import water as W


def ground(height, width, depth=0.8):
    def at(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        bed = np.where(x < 0, height, np.where(x < 0.5, height * (1 - x / 0.5), 0.0))
        a = np.abs(y)
        return bed - depth * np.clip(1 - (a / (width / 2)) ** 2, 0, 1) + 0.7 * np.clip((a - width / 2) / 1.2, 0, 1)
    return at


def site(kind="waterfall", height=2.0, width=5.0, depth=0.8, **kw):
    return F.Site(kind, height, width, depth, ground(height, width, depth), **kw)


def valley(drops=((-6.0, 2.0), (14.0, 1.0)), points=None, width=5.0):
    """A straight river down a valley with these drops (x, m)."""
    t = T.Terrain.new(80.0, 56.0, 0.5)
    X, _Y = t.grid(t._all())
    z = np.full(X.shape, 4.0)
    for x, h in drops:
        z = z - h * (X > x)
    t.base += z.astype(np.float32)
    t._changed(t._all())
    pts, lv, now = [(-38.0, 0.0)], [3.2], 3.1
    for x, h in drops:
        pts += [(x, 0.0), (x, 0.0)]
        lv += [now, now - h]
        now -= h + 0.02
    r = W.River(id="river 1", points=tuple(points or (*pts, (38.0, 0.0))), levels=(*lv, now), width=width, depth=0.8)
    W.add_body(t, r)
    return t, W.sync(t), r


# ------------------------------------------------------------------------------------------------ the choices

def test_choices_there_and_back():
    a = F.Choice("river 1", "weir", gate=0.5, seed=7, row=((0.0, 0.0), (1.5, -2.0), (9.0, 1.0), (12.0, 0.0)), k=1, id="fall 3").check()
    b = F.Choice("river 2", id="fall 4").check()
    assert F.from_text(F.to_text([a, b])) == [a, b]


@pytest.mark.parametrize("text", [None, "", "{", "[1, 2]", '{"a": 1}', '[{"kind": "weir"}]', '[{"river": "r", "kind": "geyser"}]',
                                  '[{"river": "r", "water": "much"}]', '[{"river": "r", "row": [[NaN, 0], [1, 1], [2, 2]]}]'])
def test_damaged_choices_are_left_out(text):
    assert F.from_text(text) == []


def test_two_choices_never_share_an_id():
    one = F.to_text([F.Choice("r", id="fall 1"), F.Choice("r", id="fall 1")])
    assert len({c.id for c in F.from_text(one)}) == 2


@pytest.mark.parametrize("bad", [dict(kind="fountain"), dict(detail="ultra"), dict(water=5), dict(stones=-1), dict(mist=9), dict(gate=2),
                                 dict(water=float("nan"))])
def test_a_wrong_setting_is_refused_in_words(bad):
    with pytest.raises(F.FallError):
        dataclasses.replace(F.Choice("r"), **bad).check()


def test_the_rivers_drops_are_found_and_kept_by_order():
    t, w, _r = valley()
    assert [round(f.height, 1) for f in w.falls] == [2.0, 1.0]
    cs = [F.place(F.Choice("river 1", id=f"fall {i}"), w.falls, f) for i, f in enumerate(w.falls)]
    assert [F.match(cs, w.falls)[i] for i in (0, 1)] == w.falls
    moved = [dataclasses.replace(f, x=f.x + 40) for f in w.falls]            # dragged far, still two: the same ones
    assert F.match(cs, moved) == {0: moved[0], 1: moved[1]}


def test_a_drop_that_is_gone_waits_and_comes_back():
    _t, w, _r = valley()
    cs = [F.place(F.Choice("river 1", id=f"fall {i}"), w.falls, f) for i, f in enumerate(w.falls)]
    one = [w.falls[1]]
    assert F.match(cs, one) == {1: one[0]}
    assert F.match(cs, []) == {}
    assert F.match(cs, w.falls) == {0: w.falls[0], 1: w.falls[1]}


def test_a_new_drop_far_away_takes_no_choice():
    _t, w, _r = valley()
    c = F.place(F.Choice("river 1"), w.falls, w.falls[0])
    far = [dataclasses.replace(w.falls[0], x=w.falls[0].x + 25), dataclasses.replace(w.falls[0], x=w.falls[0].x + 90, s=99),
           dataclasses.replace(w.falls[0], x=w.falls[0].x + 60, s=77)]
    assert F.match([c], far) == {}


def test_a_low_drop_is_a_rapid_and_says_so():
    low = W.Fall("r", 1, 0, 0, 0.5, 0, 0.5, 4, 0.5, 0)
    assert F.propose(low) == "rapid" and F.kind_drawn(F.Choice("r"), 0.5) == "rapid"
    assert "rapid" in F.words(F.Choice("r"), low)[0]
    assert F.kind_drawn(F.Choice("r", "weir"), 0.5) == "weir"
    big = dataclasses.replace(low, height=14.0, width=40.0)
    assert len(F.words(F.Choice("r"), big)) == 2
    assert F.words(F.Choice("r"), dataclasses.replace(low, height=3.0)) == []


# ------------------------------------------------------------------------------------------------ the shapes

SIZES = [(k, h, w, d) for k, h in (("rapid", 0.3), ("rapid", 0.7), ("waterfall", 0.8), ("waterfall", 10.0), ("weir", 0.3), ("weir", 3.0), ("weir", 10.0))
         for w in (1.0, 30.0) for d in ("simple", "full")]


@pytest.mark.parametrize("kind,height,width,detail", SIZES)
def test_every_size_is_made_whole_and_small_enough(kind, height, width, detail):
    m = F.build(site(kind, height, width, min(0.8, width * 0.3), detail=detail))
    for group in (m.solids, m.water, m.points):
        for part in group.values():
            for a in part.values():
                assert np.isfinite(a).all()
            if "F" in part:
                assert part["F"].min() >= 0 and part["F"].max() < len(part["V"])
    assert sum(len(p["V"]) for g in (m.solids, m.water) for p in g.values()) < 700_000
    assert sum(len(p["V"]) for p in m.points.values()) < 1_200_000
    assert m.cut[0] < 0 < m.cut[1] and m.cut[2] >= width / 2


def test_simple_is_much_lighter():
    n = [sum(len(p["V"]) for p in F.build(site(detail=d)).points.values()) for d in ("simple", "full")]
    assert n[0] < 0.4 * n[1]


def test_a_drop_is_a_thrown_body():
    """It leaves the lip, and lands on rock or at the lower water – not under it, not before it falls."""
    s = site()
    d = F.build(s).points["drops"]
    t0, life, per = d["fr_k"].T
    p, v = d["V"], d["fr_v"]
    end = p[:, 2] + v[:, 2] * life - 0.5 * F.G * life ** 2
    assert (p[:, 2] > 0.3).all() and (p[:, 2] <= s.height + 0.01).all()
    assert np.quantile(end, 0.99) < 1.6 and end.min() > -0.45
    in_pool = np.abs(end) < 0.12
    assert 0.3 < in_pool.mean() < 1.0
    free = math.sqrt(2 * s.height / F.G)
    assert abs(np.median((life + d["fr_u"][:, 0] if "fr_u" in d else life)[in_pool]) - free) < 0.30
    assert (per > life).all() and len(np.unique(per.round(4))) > 1000                 # no common period: no loop to see
    a = np.abs(p[:, 1])
    assert a.max() <= s.width / 2 + 0.05


def test_splashes_start_where_a_drop_lands():
    m = F.build(site())
    s, n = m.points["splash"], len(m.points["drops"]["V"])
    assert 0.3 * n < len(s["V"]) < 1.2 * n
    assert np.quantile(s["V"][:, 2], 0.02) > -0.2 and s["V"][:, 2].max() < 2.2
    assert (s["fr_g"][:, 1] > 0).all()                                              # they know when their drop left


def test_the_same_number_the_same_rocks():
    a, b, c = (F.build(site(seed=k)) for k in (4, 4, 5))
    assert np.array_equal(a.solids["rock"]["V"], b.solids["rock"]["V"]) and np.array_equal(a.points["drops"]["V"], b.points["drops"]["V"])
    assert not np.array_equal(a.solids["rock"]["V"], c.solids["rock"]["V"])


def test_no_gap_at_the_banks():
    """At the lip the rock stands over the water at both edges, and past them it reaches into the ground."""
    s = site()
    V = F.build(s).solids["rock"]["V"]
    for side in (-1, 1):
        y = V[:, 1] * side
        at = (y > s.hw + 0.15) & (y < s.hw + 0.8) & (np.abs(V[:, 0] - 0.4) < 0.5)
        assert V[at, 2].max() > s.height + 0.1
        far = y > s.hw + F._bank_run(s) - 0.02
        far &= y < s.hw + F._bank_run(s) + 0.02
        if far.any():
            assert (V[far, 2] < s.ground(V[far, 0], V[far, 1]) + 0.05).mean() > 0.9


def test_a_weir_holds_the_level_and_its_gate_shuts():
    s = site("weir", 1.0)
    m = F.build(s)
    assert 0 < m.numbers["head"] < 0.6 and abs(m.numbers["crest"] + m.numbers["head"] - 1.0) < 1e-6
    W_ = m.water["slope"]["V"]
    assert abs(W_[W_[:, 0] < -1.5, 2] - 1.0).max() < 0.03                          # the level above it stays
    shut = F.build(site("weir", 1.0, gate=0.0))
    assert not shut.points and "steel" in shut.solids
    assert "steel" not in m.solids and "steel" in F.build(site("weir", 1.0, gate=0.6)).solids
    assert F.build(site("weir", 1.0, 20.0, gate=0.6)).numbers["piers"] == 3


def test_the_weirs_water_is_one_surface():
    """No edge between slope and foam: one mesh, and the white changes a little at a time along it."""
    m = F.build(site("weir", 1.0)).water
    assert list(m) == ["slope"]
    V, w = m["slope"]["V"], m["slope"]["fr_w"][:, 0]
    n = len(np.unique(V[:, 1]))
    w = w.reshape(-1, n)
    assert np.abs(np.diff(w, axis=0)).max() < 0.35
    assert w[0].max() < 0.02 and w[-1].max() < 0.02                                # none where it joins the river


def test_the_river_joins_without_a_step():
    for kind in ("waterfall", "weir", "rapid"):
        m = F.build(site(kind))
        for name, p in m.water.items():
            if name in ("pool", "slope"):
                e = p["V"][:, 0] > m.cut[1] - 0.02
                assert e.any() and np.abs(p["V"][e, 2]).max() < 0.03 and p["fr_h"][e, 1].max() < 1e-3


# ------------------------------------------------------------------------------------------------ into the river

def _area(V, Fa):
    a, b, c = (V[Fa[:, k], :2] for k in range(3))
    return 0.5 * np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])).sum()


@pytest.mark.parametrize("toward", [0.0, 33.0, -120.0])
def test_the_hole_in_the_river_is_exact(toward):
    n = 41
    g = np.linspace(-10, 10, n)
    X, Y = np.meshgrid(g, g, indexing="ij")
    V = np.stack([X.ravel(), Y.ravel(), 0.1 * X.ravel()], 1).astype(np.float32)
    q = F._grid_faces(n, n)
    Fa = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    fall = W.Fall("r", 0, 0.7, -0.4, 0, 0, 1, 4, 0.5, toward)
    box = (-1.3, 4.2, 2.35)
    c, s = math.cos(math.radians(toward)), math.sin(math.radians(toward))
    hole = [(fall.x + u * c - v * s, fall.y + u * s + v * c) for u, v in ((-1.3, -2.35), (4.2, -2.35), (4.2, 2.35), (-1.3, 2.35))]
    V2, F2, A = F.cut_mesh(V, Fa, {"d": V[:, 0].copy(), "f": V[:, :2].copy()}, hole)
    assert abs(_area(V2, F2) - (400 - 5.5 * 4.7)) < 1e-2
    m = V2[F2].mean(1)[:, :2] - (0.7, -0.4)
    x, y = m[:, 0] * c + m[:, 1] * s, -m[:, 0] * s + m[:, 1] * c
    assert not ((x > box[0] + 1e-4) & (x < box[1] - 1e-4) & (np.abs(y) < box[2] - 1e-4)).any()
    assert np.allclose(A["d"], V2[:, 0], atol=1e-5) and np.allclose(A["f"], V2[:, :2], atol=1e-5)
    assert np.allclose(V2[:, 2], 0.1 * V2[:, 0], atol=1e-5)


def test_nothing_to_cut_changes_nothing():
    V, Fa = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], np.float32), np.array([[0, 1, 2]])
    V2, F2, _A = F.cut_mesh(V, Fa, {}, ((49, 49), (51, 49), (51, 51), (49, 51)))
    assert len(F2) == 1 and np.array_equal(V2, V)


def test_in_the_world_the_fall_stands_in_its_river():
    t, w, r = valley()
    f = w.falls[0]
    c = F.place(F.Choice("river 1"), w.falls, f)
    s = F.site_of(c, f, r, t, [w.falls[1]])
    assert abs(s.height - 2.0) < 0.1 and s.down < 21 and s.up == 8.0
    solids, water, points, _holes = F.to_world(F.build(s), f, r, t)
    assert abs(np.median(solids["rock"]["V"][:, 0]) - f.x) < 4
    V = water["V"]
    d, _s, _n, z = r._sn(V[:, 0].astype(float), V[:, 1].astype(float))
    pool = water["fr_h"][:, 2] > 8.5
    edge = pool & (V[:, 0] > V[pool, 0].max() - 0.05)
    assert np.abs(V[edge, 2] - z[edge]).max() < 0.03                               # it ends on the river's own surface
    assert points["drops"]["V"][:, 2].max() <= f.top + 0.02
    assert np.isfinite(water["fr_c"]).all() and set(water) >= {"fr_depth", "fr_flow"}


# --------------------------------------------------------------------------- what the independent tester found (0850a)

def _made(at, river, lake=None, kind="waterfall", i=0):
    t = T.Terrain.new(80.0, 56.0, 0.5)
    X, Y = t.grid(t._all())
    t.base += at(X, Y).astype(np.float32)
    t._changed(t._all())
    if lake is not None:
        W.add_body(t, lake)
    river = river if isinstance(river, W.River) else river(t)
    W.add_body(t, river)
    w = W.sync(t)
    f = w.falls[i]
    others = [g for g in w.falls if g is not f]
    m = F.build(F.site_of(F.Choice("river 1", kind, detail="simple"), f, river, t, others, river.meets is not None, F.drift_speed(river, w.falls)))
    return t, river, f, m, F.to_world(m, f, river, t)


@pytest.mark.parametrize("kind", F.KINDS)
def test_a_fall_into_a_lake_leaves_no_hole_in_it(kind):
    _t, _r, f, m, (_s, wa, _p, _h) = _made(lambda X, Y: np.where((X < 0) | (X > 34) | (abs(Y) > 24), 4.0, 0.0),
                                       W.River(id="river 1", points=((-34.0, 0.0), (2.0, 0.0)), levels=(3.2, 3.1), width=5.0, depth=0.8),
                                       W.Lake(id="lake 1", seed=(15.0, 0.0), level=1.0), kind)
    assert wa["V"][:, 0].max() == pytest.approx(f.x + m.cut[1], abs=0.01)


@pytest.mark.parametrize("kind", F.KINDS)
def test_down_a_long_slope_the_water_lies_on_the_river(kind):
    t, r, f, m, (solids, wa, _p, _h) = _made(lambda X, Y: 8.0 - np.clip(X + 12, 0, 24) * 0.4,
                                         lambda t: W.fit_river(t, ((-36.0, 0.0), (-14.0, 0.0), (-12.0, 0.0), (12.0, 0.0), (36.0, 0.0)),
                                                               width=5.0, depth=0.8, rid="river 1"), kind=kind)
    assert f.length > 20 and F.kind_drawn(F.Choice("river 1", kind), f.height, f.length) == "rapid" and F.propose(f) == "rapid"
    assert kind == "rapid" or "slope" in F.words(F.Choice("river 1", kind), f)[0]
    V = wa["V"].astype(float)
    x = V[:, 0] - f.x
    z = r._sn(V[:, 0], V[:, 1])[3]
    ends = (x < m.cut[0] + 0.02) | (x > m.cut[1] - 0.02)
    assert ends.sum() > 40 and np.abs(V[ends, 2] - z[ends]).max() < 0.02
    mid = np.abs(V[:, 1]) < 2.0
    assert np.abs(V[mid, 2] - z[mid]).max() < 0.6                              # white water, never a wall of it


def test_on_a_steep_river_both_ends_meet_it():
    _t, r, f, m, (_s, wa, _p, _h) = _made(lambda X, Y: np.where(X < 0, 4.0, 2.0) - X * 0.12,
                                      W.River(id="river 1", points=((-30.0, 0.0), (0.0, 0.0), (0.0, 0.0), (30.0, 0.0)),
                                              levels=(6.8, 3.2, 1.2, -2.4), width=5.0, depth=0.8), kind="rapid")
    V = wa["V"].astype(float)
    x = V[:, 0] - f.x
    ends = (x < m.cut[0] + 0.02) | (x > m.cut[1] - 0.02)
    assert np.abs(V[ends, 2] - r._sn(V[ends, 0], V[ends, 1])[3]).max() < 0.02


@pytest.mark.parametrize("gate", [-1.0, 0.0, 0.7])
def test_a_weirs_water_is_as_wide_as_its_hole(gate):
    m = F.build(site("weir", gate=gate))
    assert np.abs(m.water["slope"]["V"][:, 1]).max() == pytest.approx(m.cut[2], abs=1e-3)


@pytest.mark.parametrize("kind", F.KINDS)
def test_nothing_floats_beyond_the_terrain(kind):
    t, _r, _f, _m, (solids, wa, points, _h) = _made(lambda X, Y: np.where(X < 38, 4.0, 2.0),
                                                W.River(id="river 1", points=((0.0, 25.0), (38.0, 25.0), (38.0, 25.0), (39.9, 25.0)),
                                                        levels=(3.2, 3.1, 1.1, 1.0), width=5.0, depth=0.8), kind=kind)
    for m in [*solids.values(), *points.values()] + ([wa] if wa else []):
        assert F.on_terrain(t, m["V"][:, 0], m["V"][:, 1]).all()


def test_a_drop_that_is_gone_never_hands_its_fall_to_a_neighbour():
    at = [W.Fall("r", 10.0 + x, x, 0.0, 2, 0, 2, 5.0, 0.5, 0) for x in (-25.5, -6.0, 14.0, 30.0)]
    a, b, c, d = at
    top = F.place(F.Choice("r", id="fall 1"), [b, c], b)
    assert F.match([top], [c]) == {}                                          # 20 m on: another drop
    assert F.match([top], [b, c]) == {0: b}
    low = F.place(F.Choice("r", "weir", id="fall 2"), [b, c], c)
    low = F.place(low, [c], F.match([low], [c])[0])                              # the upper one is taken out
    assert F.match([top, low], [c, d]) == {1: c}                              # a new one below: the weir stays
    assert F.match([top], [a, b]) == {0: b}                                   # one gone, one new, still two


def test_a_river_moved_as_a_whole_takes_its_falls_along():
    fs = [W.Fall("r", 10.0 + x, x, 0.0, 2, 0, 2, 5.0, 0.5, 0) for x in (-6.0, 14.0)]
    ends = {"r": ((-30.0, 0.0), (30.0, 0.0))}
    cs = [F.place(F.Choice("r", id=f"fall {i}"), fs, f, ends) for i, f in enumerate(fs)]
    moved = [dataclasses.replace(f, x=f.x + 20.0) for f in fs]                  # the first now stands where the second was
    assert F.match(cs, moved, {"r": ((-10.0, 0.0), (50.0, 0.0))}) == {0: moved[0], 1: moved[1]}


def test_a_text_nested_without_end_is_no_choice():
    assert F.from_text("[" * 100000) == []


def test_drops_close_together_keep_out_of_each_others_water():
    for kind in F.KINDS:
        m = F.build(site(kind, 1.5, down=2.0))
        assert m.cut[1] <= max(0.6 * 2.0, 2.0 * 0.6 + 1.0)


@pytest.mark.parametrize("kind", F.KINDS)
def test_no_spray_over_dry_ground(kind):
    """Drops start over the river, on its surface (a slope's too), not on the bank stones."""
    m = F.build(site(kind, 1.5, 8.0, seed=3))
    p = m.points["splash"]["V"]
    assert np.abs(p[:, 1]).max() < 4.0 + 0.9 and p[:, 2].min() > -0.35
    out = np.abs(p[:, 1]) > 4.0 + 0.5
    assert out.mean() < 0.005


def test_the_table_for_many_drops_is_the_lip_itself():
    st = site("waterfall", 2.0, 30.0, seed=5)
    lip = F.Lip(st, 0.3, [(-4.0, 0.4), (3.0, 0.3)])
    a = np.linspace(-14.9, 14.9, 60000).astype(np.float32)
    for name in ("z", "x", "share", "speeds"):
        fast = np.asarray(getattr(lip, name)(a))
        slow = np.concatenate([np.asarray(getattr(lip, name)(b)) for b in np.split(a, 6)], -1)
        off = np.abs(fast - slow)                              # only the sideways speed jumps, right at a stone's edge
        assert (off > 0.005).mean() < (0.002 if name == "speeds" else 1e-9), name


def test_the_lip_stones_are_part_of_the_ledge():
    """Set in the rock, wider than they stand up: no balls on a shelf; none hangs over the edge with water under it."""
    for seed in range(6):
        st = site("waterfall", 2.0, 8.0, seed=seed)
        lip = F.Lip(st, 0.3, F._splits(st, np.random.default_rng(seed)))
        stones = [s for s in F._fall_stones(st, lip, np.random.default_rng(seed), 1.0) if s.part == "lip"]
        assert len(stones) >= 2 * len(lip.splits) > 0
        for s in stones:
            V, _ = F._stone_mesh([s], False)
            rock = float(lip.z(np.array([s.y]))[0])
            assert V[:, 2].min() < rock - 0.02                 # stands in the rock
            if s.long > 1:
                up = V[:, 2].max() - (rock + lip.thick)
                assert np.ptp(V[:, 1]) > 1.3 * up


def test_haze_stays_at_the_foot():
    m = F.build(site("waterfall", 6.0, 8.0, seed=1)).points["mist"]
    fast = m["fr_k"][:, 1] < 1.3
    assert fast.sum() > 100 and m["V"][fast, 2].max() < 6.0


def test_no_stone_hangs_out_over_its_bank():
    """A boulder beside the water lies in the ground on its low side too (one hung over the sand)."""
    for kind, height in (("waterfall", 2.0), ("rapid", 0.5), ("waterfall", 6.0)):
        st = site(kind, height, 5.0, seed=2)
        lip = F.Lip(st, 0.3, [])
        stones = [s for s in F._fall_stones(st, lip, np.random.default_rng(3), 1.0) if s.part == "bank"]
        assert len(stones) >= 10
        t = np.linspace(0, 2 * math.pi, 9)
        for s in stones:
            low = st.ground(s.x + 0.8 * s.r * np.cos(t), s.y + 0.8 * s.r * np.sin(t)).min()
            assert s.z <= max(low, -0.5) + 0.2 * s.r * s.squash + 1e-6          # its widest part at the ground


def test_the_splash_is_mostly_fine_with_a_few_big_drops():
    """Drops of one size looked like sprinkles: the sizes spread over 4 x and more, half of them under 2.5 mm."""
    r = F.build(site(seed=4)).points["splash"]["fr_r"][:, 0]
    assert np.median(r) < 0.0025
    assert np.percentile(r, 98) > 2.5 * np.median(r)
    assert np.percentile(r, 98) > 4 * np.percentile(r, 10)


# --------------------------------------------------------------------------- river and fall are one water (third round)

def _grid(water):
    """A fall's own water mesh as rows down the river x columns across it."""
    n = int(np.flatnonzero(np.diff(water["fr_c"][:, 0]) < 0)[0]) + 1
    return {k: v.reshape(-1, n, *v.shape[1:]) for k, v in water.items() if k != "F"}


def _rows(water, first: bool):
    """Its outermost two rows (the sheet / slope begins, the pool / slope ends), without what lies under the banks."""
    g = _grid(water)
    mid = np.abs(g["V"][0 if first else -1, :, 1]) < np.abs(g["V"][:, :, 1]).max() - 0.6
    return [{k: v[i][mid] for k, v in g.items()} for i in ((0, 1) if first else (-1, -2))]


def _speed(p, q):
    """m/s its pattern runs at between two rows."""
    return abs(p["V"][0, 0] - q["V"][0, 0]) / abs(np.median(p["fr_c"][:, 1]) - np.median(q["fr_c"][:, 1])) * F.RATE


SIZES = [("waterfall", 2.0, 5.0), ("waterfall", 6.0, 8.0), ("waterfall", 10.0, 30.0), ("weir", 1.0, 5.0), ("rapid", 0.5, 5.0)]


@pytest.mark.parametrize("kind,height,width", SIZES)
@pytest.mark.parametrize("drift", [0.5, 1.6])
def test_no_jump_at_either_seam(kind, height, width, drift):
    """Height, slope, colour and speed where the river becomes the fall and the fall the river again."""
    s = site(kind, height, width, drift=drift)
    m = F.build(s)
    top, out = (m.water["sheet"], m.water["pool"]) if kind == "waterfall" else (m.water["slope"],) * 2
    for water, first, level in ((top, True, s.height), (out, False, 0.0)):
        p, q = _rows(water, first)
        assert abs(p["V"][0, 0] - m.cut[0 if first else 1]) < 1e-3
        assert np.abs(p["V"][:, 2] - level).max() < 0.004                                          # the same height …
        assert np.abs((q["V"][:, 2] - p["V"][:, 2]) / (q["V"][:, 0] - p["V"][:, 0])).max() < 0.02      # … and flat, as the river
        assert p["fr_w"][:, 0].max() < 0.01 and p["fr_w"][:, 1].max() < 0.01                       # no white, no hole
        assert p["fr_fall_n"].max() < 0.01 and p["fr_h"][:, 1].max() < 1e-3                             # the river's own ripples
        assert _speed(p, q) == pytest.approx(drift, rel=0.06)


@pytest.mark.parametrize("kind,height,width", SIZES)
def test_the_water_speeds_up_and_slows_down_without_a_step(kind, height, width):
    """Along the way nothing steps: its speed and its ripples from row to row; and it tears on the way down only."""
    m = F.build(site(kind, height, width, drift=0.8))
    for name in ("sheet", "pool", "slope"):
        if name not in m.water:
            continue
        g = _grid(m.water[name])
        mid = np.abs(g["V"][0, :, 1]) < width / 2 - 0.2
        go = np.linalg.norm(np.diff(g["V"], axis=0), axis=2)[:, mid] / np.diff(g["fr_c"][:, mid, 1], axis=0) * F.RATE
        v = np.median(go, axis=1)
        assert (v > 0.3).all() and np.abs(np.diff(np.log(v))).max() < 0.45
        assert np.abs(np.diff(g["fr_fall_n"][:, mid], axis=0)).max() < 0.30
        if name != "sheet":
            continue
        white, age = g["fr_w"][..., 0][:, mid], g["fr_h"][..., 2][:, mid]
        assert white[g["V"][:, mid, 0] < 0].max() < 0.02                                          # dark above the edge
        at = np.array([age[np.argmax(white[:, k] > 0.5), k] for k in range(white.shape[1])])
        assert at.min() > 0.03 and at.std() > 0.010                                               # at another height everywhere


def test_the_white_runs_out_farther_below_a_higher_and_a_fuller_fall():
    ends = [F.build(site("waterfall", h, 5.0, down=60.0)).cut[1] for h in (1.0, 2.0, 5.0)]
    assert ends[0] + 1.5 < ends[1] < ends[2] - 3
    p = F.build(site("waterfall", 2.0, 5.0)).water["pool"]
    x, w = p["V"][:, 0], p["fr_w"][:, 0]
    q = np.linspace(4.0, x.max(), 7)
    means = [w[(x >= a) & (x < b)].mean() for a, b in zip(q, q[1:])]
    assert all(b <= a + 1e-3 for a, b in zip(means, means[1:])) and means[0] > 0.2 and means[-1] < 0.05


def _two(gap: float, kinds=("waterfall", "waterfall")):
    t, w, r = valley(((-6.0, 2.0), (-6.0 + gap, 1.0)))
    made, carry = [], None
    for i, kind in enumerate(kinds):
        s = F.site_of(F.Choice("river 1", kind), w.falls[i], r, t, [w.falls[1 - i]], drift=F.drift_speed(r, w.falls), stands=i == 0, carry=carry)
        made.append(F.build(s))
        carry = made[-1].tail
    return t, w, r, made


@pytest.mark.parametrize("gap", [4.0, 9.0, 16.0])
@pytest.mark.parametrize("below", ["waterfall", "weir"])
def test_two_falls_close_together_share_the_water_between(gap, below):
    t, w, r, (a, b) = _two(gap, ("waterfall", below))
    f, g = w.falls
    assert a.tail is not None
    assert f.x + a.cut[1] <= g.x + b.cut[0] + 0.02                                                 # never twice the same water
    if abs((f.x + a.cut[1]) - (g.x + b.cut[0])) > 0.02:                                            # a stretch of river between: calm
        return
    p, _p = _rows(a.water["pool"], False)
    q, _q = _rows(b.water["sheet" if below == "waterfall" else "slope"], True)
    k = np.interp(q["fr_c"][:, 2], p["V"][:, 1], p["fr_w"][:, 0])
    assert np.abs(q["fr_w"][:, 0] - k).mean() < 0.04
    assert abs(np.median(p["fr_fall_n"]) - np.median(q["fr_fall_n"])) < 0.05
    assert abs(np.median(p["fr_c"][:, 1]) - np.median(q["fr_c"][:, 1])) < 0.02                      # the pattern runs on


def test_round_a_bend_the_water_stays_in_its_river():
    t = T.Terrain.new(80.0, 56.0, 0.5)
    X, _Y = t.grid(t._all())
    t.base += np.where(X < 0, 4.0, 2.0).astype(np.float32)
    t._changed(t._all())
    r = W.River(id="river 1", points=((-30.0, -8.0), (-6.0, -8.0), (0.0, 0.0), (0.0, 0.0), (7.0, 7.0), (30.0, 8.0)),
                levels=(3.3, 3.2, 3.1, 1.1, 1.0, 0.8), width=5.0, depth=0.8)
    W.add_body(t, r)
    w = W.sync(t)
    f = max(w.falls, key=lambda q: q.height)
    m = F.build(F.site_of(F.Choice("river 1"), f, r, t, drift=F.drift_speed(r, w.falls)))
    _s, wa, _p, holes = F.to_world(m, f, r, t)
    V = wa["V"].astype(float)
    d, _a, off, z = r._sn(V[:, 0], V[:, 1])
    far = wa["fr_h"][:, 2] > 8.5
    assert np.abs(off).max() < r.width / 2 + 1.2                                                   # inside its banks all the way
    x = m.water["pool"]["V"][:, 0]
    end = far & (np.abs(wa["fr_w"][:, 0]) < 1e-3) & (wa["fr_fall_n"] < 1e-3) & (np.abs(off) < 2)
    assert end.any() and np.abs(V[end, 2] - z[end]).max() < 0.06 and x.max() > 5
    for h in holes:                                                                               # its hole: whole pieces, no folded one
        q = np.array(h)
        e = np.roll(q, -1, 0) - q
        assert (e[:, 0] * np.roll(e[:, 1], -1) - e[:, 1] * np.roll(e[:, 0], -1) > -1e-6).all()


@pytest.mark.parametrize("kind", F.KINDS)
@pytest.mark.parametrize("lo,hi", [(-0.05, 0.6), (-0.05, 40.0), (-20.0, 0.6), (-1.0, 3.0)])
def test_where_there_is_hardly_any_river_it_still_fits(kind, lo, hi):
    """A lake right above the edge, a pool or another drop right below: shorter, never folded, never past its room."""
    for h in (0.4, 2.0, 6.0):
        m = F.build(site(kind, h, 5.0, lo=lo, hi=hi))
        assert m.cut[0] >= lo - 0.45 and m.cut[0] < m.cut[1]
        for w in m.water.values():
            assert all(np.isfinite(v).all() for v in w.values())
        for name in ("sheet", "pool", "slope"):
            if name in m.water:
                x = _grid(m.water[name])["V"][..., 0]
                assert (np.diff(np.median(x, axis=1)) > 0).all()
