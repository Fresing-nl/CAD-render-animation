"""Task 0904b: what plain track is drawn from – rails' outlines, sleepers with fastenings, stones, a whole net cut into squares.
No Blender.

    ~/venv/bin/python -m pytest -q tests/test_rail_shapes.py
"""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from fresing_render.core import rail_ballast as B
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_profiles as P
from fresing_render.core import rail_shapes as S
from fresing_render.core import rail_track as T
from fresing_render.core import rail_types as RT


def straight(type_id="nl_main", long=60.0, use="main"):
    return N.work(N.Net("NL", (N.Track("a", ((0, 0), (long, 0)), use=use, type=type_id),)))


def volume(co, loops, counts) -> float:
    """What the faces enclose: above 0 when they look outwards."""
    out, at = 0.0, 0
    for n in np.unique(counts):
        first = np.cumsum(counts) - counts
        f = loops[first[counts == n][:, None] + np.arange(n)]
        for k in range(1, n - 1):
            out += np.einsum("ij,ij->i", co[f[:, 0]], np.cross(co[f[:, k]], co[f[:, k + 1]])).sum() / 6.0
        at += 1
    return float(out)


# --------------------------------------------------------------------------------------------------------------- rails

@pytest.mark.parametrize("rail", list(RT.RAILS))
def test_a_rails_outline_is_its_drawing(rail):
    """Height, foot and head as the table says, and steel enough for its weight per metre (7,850 kg/m3)."""
    r = RT.RAILS[rail]
    o = P.outline(rail)
    assert o.p[:, 1].max() == pytest.approx(0.0, abs=1e-6)
    assert -o.p[:, 1].min() == pytest.approx(r.height, abs=1e-4)
    assert np.ptp(o.p[:, 0]) == pytest.approx(r.foot, abs=2e-3)
    if r.mass:
        assert o.area * 7850 == pytest.approx(r.mass, rel=0.13 if r.mass < 25 else 0.08)
    for level in P.LEVELS:
        q = P.outline(rail, level)
        assert q.area > 0 and abs(q.area / o.area - 1) < 0.12           # further away: fewer corners, the same rail
        assert np.abs(q.band).max() <= P.OFF
        on = np.abs(q.band) <= 1.0
        assert on.any() and q.p[on, 1].min() > -0.02                     # the running surface is on top
        m = P.mirrored(q)
        assert m.area == pytest.approx(q.area) and np.allclose(sorted(m.p[:, 0]), sorted(-q.p[:, 0]))


# ------------------------------------------------------------------------------------------------------------ sleepers

@pytest.mark.parametrize("kind", list(RT.TYPES))
def test_every_kind_of_track_has_its_sleepers(kind):
    t = RT.TYPES[kind]
    seen = []
    for level in S.LEVELS:
        for age in S.AGES:
            a = S.tie(kind, 1, level, age).arrays()
            if t.bed == "street":
                assert not len(a["co"])
                continue
            assert np.isfinite(a["co"]).all() and a["loops"].max() < len(a["co"]) and len(a["mat"]) == len(a["counts"])
            assert volume(a["co"], a["loops"], a["counts"]) > 0
            body = np.isin(a["mat"], [S.MAT[m] for m in ("concrete", "timber")])
            v = np.unique(a["loops"][np.repeat(body, a["counts"])])
            if len(v):                                       # no sleeper reaches into the rail's foot
                y, z = a["co"][v, 1], a["co"][v, 2]
                under = np.min([np.abs(y - r) for r in S.rail_places(t)], axis=0) < 0.4 * RT.RAILS[t.rail].foot
                assert not under.any() or z[under].max() < -RT.RAILS[t.rail].height + 0.004
        if t.bed != "street":
            seen.append(S.tie(kind, 0, level).triangles)
    assert seen == sorted(seen, reverse=True)                # lighter the further away
    if seen and t.sleeper != "none":
        assert seen[-1] <= 40


def test_no_two_sleepers_alike_and_the_same_every_time():
    a, b = (S.tie("nl_yard_timber", v, "close").arrays()["co"] for v in (0, 1))
    assert len(a) != len(b) or np.abs(a - b).max() > 0.003
    S._tie.cache_clear()
    assert np.array_equal(S.tie("nl_yard_timber", 0, "close").arrays()["co"], a)
    off = [np.abs(np.array([S.lie(RT.TYPES["nl_yard_timber"], v, age) for v in range(S.VARIANTS)])).mean() for age in S.AGES]
    assert off == sorted(off) and off[0] < 0.4 * off[-1]     # crooked with age


def test_weeds_bearers_and_joints():
    for v in range(T.WEEDS):
        a, b = S.weed(v, "close"), S.weed(v, "mid")
        assert 0.2 < a.arrays()["co"][:, 2].max() < 1.4 and b.triangles <= a.triangles
    for kind, t in RT.TYPES.items():
        a = S.bearer(kind).arrays()
        assert bool(len(a["co"])) == (t.bed == "ballast")
        if len(a["co"]):
            assert np.ptp(a["co"][:, 1]) == pytest.approx(S.BEARER, abs=0.12)
    p = S.fishplates("46E3").arrays()["co"]
    assert p[:, 2].max() < -0.02 and p[:, 2].min() > -0.142  # between head and foot
    assert S.joints_of(RT.TYPES["nl_yard_timber"]).bolted and not S.joints_of(RT.TYPES["nl_main"]).bolted


# -------------------------------------------------------------------------------------------------------------- stones

@pytest.mark.parametrize("kind", ["nl_main", "nl_yard_timber", "narrow"])
def test_stones_lie_round_the_sleeper_and_under_the_rails(kind):
    t = RT.TYPES[kind]
    age = S.OF_TYPE[t.age]
    c, st = B.section(t), B.stones(kind, age)
    s = RT.SLEEPERS[t.sleeper]
    for v in range(S.VARIANTS):
        at, d = st.at[v], st.size[v]
        assert len(at) > 1000                                # a bay is full of them
        assert (np.abs(at[:, 0]) <= 0.5 * t.spacing + 1e-6).all()
        rail = np.min([np.abs(at[:, 1] - r) for r in S.rail_places(t)], axis=0)
        near = rail < 0.5 * RT.RAILS[t.rail].foot
        assert (at[near, 2] + 0.2 * d[near]).max() < -RT.RAILS[t.rail].height + 0.004     # none stands in a rail
        ox, oy, _turn = S.lie(t, v, age)
        inside = (np.abs(at[:, 0] - ox) < 0.5 * s.wide - 0.03) & (np.abs(at[:, 1] - oy) < 0.5 * s.long - 0.03)
        assert (at[inside, 2] > c.top).all() and inside.sum() < 30       # on the sleeper a few stray ones, none in it
        beside = (np.abs(at[:, 1]) < c.end) & ~inside
        assert np.quantile(at[beside, 2] + 0.3 * d[beside], 0.98) < c.top + 0.02          # not heaped over the sleepers
    tris = [B.bay(kind, 0, age, level).triangles for level in B.LEVELS]
    assert tris[0] > 3 * tris[1] > 6 * tris[2] > 0


def test_a_stone_is_a_closed_lump_and_no_stones_where_there_is_no_ballast():
    for k in range(B.KINDS):
        for level in B.LEVELS:
            V, F = B.stone(k, level)
            e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
            _u, n = np.unique(e, axis=0, return_counts=True)
            assert (n == 2).all()                            # every edge has two faces
            assert volume(V, F.ravel(), np.full(len(F), 3)) > 0 and 0.6 < np.ptp(V, axis=0).max() < 1.4
    assert B.bay("port_paved").triangles == 0 and B.bay("slab").triangles == 0


# ------------------------------------------------------------------------------------------------------------- a net

def one(w, look=None):
    c = T.build(w, look)
    assert len(c) == 1
    return next(iter(c.values()))


@pytest.mark.parametrize("kind", list(RT.TYPES))
def test_the_rails_lie_at_their_gauge(kind):
    w = straight(kind)
    t = w.tracks["a"]
    cell = one(w, lambda _t: T.Look("NEW", 0.5))
    m = cell.mesh
    rail = np.repeat(m["mat"] == S.MAT["rail"], m["counts"])
    v = np.unique(m["loops"][rail])
    co, band = m["co"][v] + cell.at, m["place"][v, 0]
    on = np.abs(band) < 1.0
    for y in S.rail_places(t.type):
        near = on & (np.abs(co[:, 1] - y) < 0.06)
        assert near.any()
        assert co[near, 1].mean() == pytest.approx(y, abs=0.006)
        assert co[near, 2].max() == pytest.approx(0.0, abs=0.002)                          # its top at the net's height
    inner = [co[(np.abs(co[:, 1] - y) < 0.06) & (np.abs(co[:, 2] + 0.014) < 0.010) & (np.abs(co[:, 0]) >= 0)] for y in S.rail_places(t.type)[:2]]
    if RT.RAILS[t.type.rail].groove == 0:
        assert inner[0][:, 1].min() - inner[1][:, 1].max() == pytest.approx(t.gauge, abs=0.008)      # measured 14 mm down
    assert volume(co := m["co"], m["loops"], m["counts"]) != 0
    f = m["mat"] == S.MAT["rail"]
    first = np.cumsum(m["counts"]) - m["counts"]
    q = f & (m["counts"] == 4)
    a, b, c, d = (co[m["loops"][first[q] + k]] for k in range(4))
    n = np.cross(c - a, d - b)
    up = np.abs(m["place"][m["loops"][first[q]], 0]) < 0.5
    assert (n[up, 2] > 0).all()                              # the running surface looks up


def test_every_metre_and_every_sleeper_is_there_once():
    net = N.Net("NL", (N.Track("t1", ((0, 0), (300, 0), (600, 120)), use="side"),))
    net, _p, side = M.branch(net, "t1", 60.0, ((250, -20), (450, -20)), use="yard")
    w = N.work(net)
    cells = T.build(w)
    assert sum(c.metres for c in cells.values()) == pytest.approx(sum(t.length for t in w.tracks.values()), abs=1e-6)
    p = [c.points for c in cells.values()]
    n = {k: sum(int((q["kind"] == k).sum()) for q in p) for k in range(4)}
    bare = sum(int((q["kind"] == T.BARE).sum()) for q in p)          # those that lie in a turnout's stones: laid there, not twice (task 0904d)
    assert bare > 0 and n[T.TIE] + bare == sum(len(w.own_sleepers(i)) for i in w.tracks)
    assert n[T.BEARER] == sum(len(w.gear(i).sleepers) for i in w.nodes) > 20
    for c in cells.values():
        assert np.abs(c.mesh["co"][:, :2]).max() < T.CELL       # near its own middle, wherever that lies
        assert np.allclose(np.linalg.norm(c.points["quat"], axis=1), 1, atol=1e-5)
    # a sleeper's frame: along the track, up is up
    t = w.tracks["t1"]
    m = w.own_sleepers("t1")
    laid = np.concatenate([c.points["at"][c.points["kind"] == T.TIE] + c.at for c in cells.values() if c.look == T.usual_look(t)])
    d = np.linalg.norm(laid[:, None] - t.at(m).mid[None], axis=2).min(1)
    assert d.max() < 0.02


def test_far_from_the_origin_the_rails_are_as_fine():
    a = one(straight())
    w = N.work(N.Net("NL", (N.Track("a", ((40960, 20480), (41020, 20480)), use="main", type="nl_main"),)))
    b = one(w)
    assert np.abs(a.mesh["co"] - b.mesh["co"]).max() < 2e-5     # 32-bit numbers there are 4 mm apart


def test_rough_with_age_and_still_in_a_turnout():
    net = N.Net("NL", (N.Track("t1", ((0, 0), (300, 0)), use="yard", type="nl_yard_timber"),))
    net, _p, _side = M.branch(net, "t1", 100.0, ((230, -14), (290, -14)), use="yard")
    w = N.work(net)
    t = w.tracks["t1"]
    m = np.linspace(0, t.length, 3000)
    much = [np.abs(T.Rough(w, t, T.Look(age)).at(m)).max() for age in S.AGES]
    assert much == sorted(much) and much[0] < 0.0012 and 0.004 < much[2] < 0.030
    r = T.Rough(w, t, T.Look("WORN"))
    a, b = next((min(v[1], v[1] + v[2] * v[3].length), max(v[1], v[1] + v[2] * v[3].length)) for i in w.nodes
                for v in w.gear(i).ways.values() if v[0] == "t1")
    assert np.abs(r.at(np.linspace(a, b, 200))).max() == 0.0
    assert ((r.joints < a) | (r.joints > b)).all() and len(r.joints) > 8


def test_bolted_joints_have_a_gap_and_their_plates():
    w = straight("nl_yard_timber", 100.0, "yard")
    cell = one(w)
    j = T.Rough(w, w.tracks["a"], cell.look).joints
    p = cell.points
    assert (p["kind"] == T.JOINT).sum() == 2 * len(j) == 14
    m = cell.mesh
    v = np.unique(m["loops"][np.repeat(m["mat"] == S.MAT["rail"], m["counts"])])
    x = m["place"][v, 1]
    for q in j:
        assert not ((x > q - 0.003) & (x < q + 0.003)).any() and (np.abs(x - q) < 0.0045).any()


def test_a_ring_closes():
    w = N.work(N.Net("NL", (N.Track("r", ((0, 0), (400, 0), (400, 400), (0, 400)), use="side", closed=True, radii=(150.,) * 4),)))
    t = w.tracks["r"]
    r = T.Rough(w, t, T.Look("WORN"))
    a, b = np.array(r.at(np.array([0.0]))), np.array(r.at(np.array([t.length])))
    assert np.abs(a - b).max() < 1e-6
    assert sum(c.metres for c in T.build(w).values()) == pytest.approx(t.length)


def test_paving_leaves_the_groove_open():
    w = straight("port_paved")
    m = one(w).mesh
    v = np.unique(m["loops"][np.repeat(m["mat"] == S.MAT["paving"], m["counts"])])
    y, z = m["co"][v, 1], m["co"][v, 2]
    a = 0.5 * w.tracks["a"].apart
    r = w.tracks["a"].rail
    for sg in (1, -1):
        d = sg * a - y if sg > 0 else y - sg * a                # towards the track's middle
        assert not ((d > -0.5 * r.head) & (d < 0.085)).any()     # neither on the head nor in the groove or on the lip
    assert z.max() < 0.0


def test_old_paving_stands_above_the_ground():
    """Sunken panels and the dirt in their joints stay higher than the terrain under them, or its grass shows there."""
    from fresing_render.core import rail_bed as RB
    w = straight("port_paved", 300.0)
    m = one(w, lambda _t: T.Look("WORN", 0.3)).mesh
    y, z = m["co"][:, 1], m["co"][:, 2]
    for mat in ("paving", "rubber"):
        v = np.unique(m["loops"][np.repeat(m["mat"] == S.MAT[mat], m["counts"])])
        top = {}
        for i in v[np.abs(y[v]) > RB.STREET_DUG]:
            k = round(float(m["co"][i, 0]), 2)
            top[k] = max(top.get(k, -9.0), float(z[i]))
        assert top and min(top.values()) > -RB.STREET_LOW + 0.001


def test_the_price_of_a_kilometre():
    """Counted, not clocked: what 1 km and 25 km put into a scene."""
    w = straight("nl_main", 1000.0)
    faces = sum(len(c.mesh["counts"]) for c in T.build(w).values())
    assert faces < 95_000
    w = N.work(N.Net("NL", (N.Track("a", ((0, 0), (25000, 0)), use="main", type="nl_main"),)))
    cells = T.build(w)
    assert sum(len(c.mesh["counts"]) for c in cells.values()) / 25000 < 45
    assert max(len(c.points["at"]) for c in cells.values()) < 1200 and len(cells) < 60


def test_looks_are_checked_and_usual_ones_differ():
    with pytest.raises(ValueError):
        T.Look("ANCIENT")
    with pytest.raises(ValueError):
        T.Look(use=1.4)
    looks = {k: T.usual_look(straight(k).tracks["a"]) for k in RT.TYPES}
    assert looks["nl_yard_timber"].weeds > 0 and looks["nl_yard_timber"].age == "WORN" and looks["nl_main"].use > 0.8
    assert looks["tram_street"].surface == "asphalt" and looks["port_paved"].surface == "panels"
    assert dataclasses.replace(looks["nl_main"], use=0.0).use == 0.0
