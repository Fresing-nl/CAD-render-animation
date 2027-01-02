"""Task 0904g: where a railway's bridges, tunnels, walls … lie and their shapes, without Blender (``core/rail_works.py``, ``rail_work_shapes.py`` and what they use).

    ~/venv/bin/python -m pytest -q tests/test_rail_works.py
"""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import rail_bed as RB
from fresing_render.core import rail_draw as D
from fresing_render.core import rail_net as N
from fresing_render.core import rail_work_kinds as WK
from fresing_render.core import rail_work_mesh as WM
from fresing_render.core import rail_work_shapes as SH
from fresing_render.core import rail_works as RW
from fresing_render.core.rail_line import RailError

STEP = 0.5


def flat(x, y):
    return np.zeros(np.shape(x))


def straight(up=6.0, two=True, floor=False, use="main", type_="", long=300.0):
    rows = [N.Track("t1", ((0.0, 0.0), (long, 0.0)), use=use, type=type_, heights=((0.0, up), (long, up)), follow=False, floor=floor)]
    if two:
        rows.append(N.Track("t2", use=use, type=type_, beside=("t1", 4.0), follow=False, floor=floor))
    return N.Net("NL", tuple(rows))


def worked(net, *works):
    return N.work(net.put(*works))


def one(w, i=0):
    return RW.sites(w, STEP)[i]


# ---------------------------------------------------------------------------------------------------- what is saved

def test_a_net_without_works_reads_and_writes_as_before():
    net = straight()
    text = N.to_text(net)
    assert "works" not in text
    assert N.from_text(text) == net


def test_works_are_written_and_read_back():
    k = N.Work("w1", "truss", "t1", 20.0, 90.5, "left", "red", "ballast", 70.0, "Bridge 1")
    net = straight().put(k)
    back = N.from_text(N.to_text(net))
    assert back == net and back.work("w1") == k


def test_everything_gets_a_name_of_its_own():
    net = D.named(straight().put(*(N.Work(f"w{n}", k, "t1", 10.0, 60.0) for n, k in enumerate(WK.KINDS))))
    names = [k.name for k in net.works]
    assert names[:3] == ["Bridge 1", "Bridge 2", "Bridge 3"] and "Tunnel 1" in names and len(set(names)) == len(WK.KINDS)


# --------------------------------------------------------------------------------------------------- where they lie

def test_one_bridge_carries_the_tracks_beside_it():
    s = one(worked(straight(), N.Work("w1", "concrete", "t1", 50.0, 120.0)))
    assert set(s.tracks) == {"t1", "t2"} and s.length == pytest.approx(70.0)
    assert max(s.left.max(), -s.right.min()) == pytest.approx(4.0, abs=0.01)
    assert RW.gaps(worked(straight(), N.Work("w1", "wall", "t1", 50.0, 120.0))) == []


def test_a_click_makes_it_as_long_as_the_ground_asks_for():
    w = N.work(straight(up=1.0))
    dip = lambda x, y: np.where((x > 100.0) & (x < 180.0), -6.0, 0.0)            # noqa: E731
    a, b = RW.extent(w, "concrete", "t1", 140.0, dip)
    assert 99.0 <= a <= 102.0 and 178.0 <= b <= 181.0
    a, b = RW.extent(w, "concrete", "t1", 40.0, dip)                              # flat there: its usual length round the click
    assert b - a == pytest.approx(RW.USUAL["bridge"]) and a < 40.0 < b


def test_over_a_road_it_is_as_long_as_the_road_and_the_slopes():
    w = N.work(straight(up=6.0))
    a, b = RW.extent(w, "concrete", "t1", 150.0, flat, lambda x, y: np.abs(x - 150.0) < 4.0)
    assert 20.0 < b - a < 32.0 and a < 144.0 and b > 156.0


def test_one_click_makes_no_viaduct_of_a_kilometre():
    w = N.work(straight(up=8.0, long=1500.0))
    a, b = RW.extent(w, "concrete", "t1", 700.0, flat)
    assert b - a == pytest.approx(RW.MOST["bridge"]) and a < 700.0 < b


def test_a_tunnel_needs_a_hill_and_says_how_high():
    w = N.work(straight(up=0.0))
    with pytest.raises(RailError, match=r"needs a hill of \d+ m .* 5 m"):
        RW.extent(w, "tunnel", "t1", 150.0, lambda x, y: np.full(np.shape(x), 5.0))
    a, b = RW.extent(w, "tunnel", "t1", 150.0, lambda x, y: np.where(np.abs(x - 150.0) < 50.0, 20.0, 0.0))
    assert a == pytest.approx(101.0, abs=2.0) and b == pytest.approx(199.0, abs=2.0)


def test_two_bridges_do_not_stand_in_each_other_also_not_on_the_track_beside():
    w = worked(straight(), N.Work("w1", "concrete", "t1", 50.0, 120.0, name="Bridge 1"))
    for tid in ("t1", "t2"):
        with pytest.raises(RailError, match="Bridge 1 stands there"):
            RW.clear(w, N.Work("w2", "girder", tid, 100.0, 140.0))
        RW.clear(w, N.Work("w2", "girder", tid, 121.0, 160.0))
    RW.clear(w, N.Work("w2", "bank", "t1", 100.0, 140.0))


def test_piers_keep_off_what_passes_under():
    s = one(worked(straight(up=8.0), N.Work("w1", "concrete", "t1", 50.0, 134.0)))
    even = RW.supports(s)
    assert len(even) == 4
    busy = [(even[1] - 3.0, even[1] + 3.0)]
    u = RW.supports(s, busy)
    assert all(not (a - 1.5 < v < b + 1.5) for v in u[1:-1] for a, b in busy) and np.all(np.diff(u) > 0)


def test_headroom_says_how_much_too_low():
    s = one(worked(straight(up=3.0), N.Work("w1", "concrete", "t1", 130.0, 170.0)))
    road = RW.Under(np.column_stack([np.full(9, 150.0), np.linspace(-8.0, 8.0, 9)]), np.zeros(9), "road", RW.ROAD_FREE)
    need, what, u = RW.headroom(s, [road])
    assert what == "road" and need == pytest.approx(RW.ROAD_FREE + s.under() - 3.0, abs=0.01) and u == pytest.approx(20.0, abs=0.5)
    high = one(worked(straight(up=9.0), N.Work("w1", "concrete", "t1", 130.0, 170.0)))
    assert RW.headroom(high, [road])[0] == 0.0


# --------------------------------------------------------------------------------- the track changes, the works stay put

def test_works_stay_where_they_stand_when_the_track_gets_longer():
    net = straight(two=False).put(N.Work("w1", "girder", "t1", 100.0, 140.0))
    old = N.work(net)
    t = net.track("t1")
    longer = net.put(N.replace(t, points=((-50.0, 0.0), (300.0, 0.0)), heights=((0.0, 6.0), (350.0, 6.0))))
    k = RW.carry(old, longer).work("w1")
    assert (k.a, k.b) == (pytest.approx(150.0), pytest.approx(190.0))


def test_a_track_cut_in_two_hands_its_bridge_to_the_right_half():
    net = straight(two=False).put(N.Work("w1", "girder", "t1", 200.0, 240.0))
    old = N.work(net)
    out, new = D.split(old, "t1", 120.0)
    k = RW.carry(old, out).work("w1")
    assert k.on == new and k.b - k.a == pytest.approx(40.0, abs=0.1) and k.a == pytest.approx(80.0, abs=0.5)


def test_a_track_that_goes_takes_its_bridge_along_but_not_the_other_one_s():
    net = straight().put(N.Work("w1", "girder", "t1", 100.0, 140.0))
    old = N.work(net)
    left = D.remove(old, "t2")
    assert [k.id for k in RW.carry(old, left).works] == ["w1"]
    gone = N.Net("NL", ())
    assert RW.carry(old, N.replace(gone, works=())).works == ()


# ----------------------------------------------------------------------------------------------------------- the ground

def bed(net, H, step=STEP):
    st = RB.Rails(net=N.to_text(net))
    st._ready(N.work(net))
    X, Y = np.meshgrid(np.arange(40.0, 260.0, step), np.arange(-40.0, 44.0, step))
    return X, Y, st.shape(X, Y, np.broadcast_to(np.asarray(H, float), X.shape).copy())


def test_there_is_no_dam_under_a_bridge_and_one_beside_it():
    X, Y, Z = bed(straight(up=6.0).put(N.Work("w1", "concrete", "t1", 120.0, 180.0)), 0.0)
    mid = (np.abs(X - 150.0) < 10.0) & (np.abs(Y) < 1.0)
    dam = (np.abs(X - 80.0) < 5.0) & (np.abs(Y) < 1.0)
    assert np.abs(Z[mid]).max() < 0.05 and Z[dam].min() > 4.0


def test_a_tunnel_keeps_the_hill_and_a_wall_keeps_the_ground_behind_it():
    X, Y, Z = bed(straight(up=0.0).put(N.Work("w1", "tunnel", "t1", 100.0, 200.0)), 15.0)
    assert Z[(np.abs(X - 150.0) < 20.0) & (np.abs(Y) < 1.0)].min() > 14.5
    assert Z[(np.abs(X - 60.0) < 5.0) & (np.abs(Y) < 1.0)].max() < 0.0
    net = straight(up=0.0).put(N.Work("w1", "wall", "t1", 100.0, 200.0))
    X, Y, Z = bed(net, 6.0)
    s = one(N.work(net))
    back = (np.abs(X - 150.0) < 20.0) & (np.abs(Y + s.beside + 2.0) < 0.5)
    assert Z[back].min() > 5.8
    X, Y, Z0 = bed(straight(up=0.0), 6.0)
    assert Z0[back].max() < 4.0                                                   # (a slope there without the wall)


def test_the_sleepers_make_room_for_the_bridge_s_own_timbers():
    net = straight(two=False)
    w = worked(net, N.Work("w1", "girder", "t1", 100.0, 200.0))
    (a, b), = RW.bare(w)["t1"]
    assert 100.0 < a < 102.0 and 198.0 < b < 200.0
    assert RW.bare(worked(net, N.Work("w1", "girder", "t1", 100.0, 200.0, deck="ballast"))) == {}
    assert RW.bare(worked(net, N.Work("w1", "pit", "t1", 100.0, 120.0))) == {"t1": [(100.0, 120.0)]}


# ---------------------------------------------------------------------------------------------------------- the shapes

CASES = [(k.id, look, deck) for k in WK.KINDS.values() for look in [i for i, _n in k.looks][:2] for deck in (k.decks or ("",))]


def site(kind, look="", deck="", side="both", two=True, bend=False):
    hall = WK.KINDS[kind].group in ("hall", "port")
    up = 0.012 if hall else 0.0 if kind in ("tunnel",) else 6.0
    net = straight(up, two and not hall, floor=hall, use="yard" if hall else "main", type_="cast_in" if hall else "")
    if bend:
        t = net.track("t1")
        net = net.put(N.replace(t, points=((0.0, 0.0), (150.0, 0.0), (290.0, 60.0)), heights=((0.0, up),)))
    long = 60.0 if not hall else 20.0
    return one(worked(net, N.Work("w1", kind, "t1", 100.0, 100.0 + long, side, look, deck)))


GROUND = {"tunnel": lambda x, y: np.where(np.abs(x - 130.0) < 32.0, 15.0, -0.7)}


@pytest.mark.parametrize("kind,look,deck", CASES)
def test_every_kind_is_drawn_whole_and_where_it_stands(kind, look, deck):
    s = site(kind, look, deck)
    d = SH.build(s, GROUND.get(kind, flat), ()).data()
    assert len(d["counts"]) > 100 and np.isfinite(d["co"]).all() and np.isfinite(d["at"]).all() and np.isfinite(d["low"]).all()
    assert d["loops"].max() < len(d["co"]) and d["mat"].max() < len(WM.MATS)
    assert d["counts"].sum() == len(d["loops"]) and set(np.unique(d["counts"])) <= {3, 4}
    lo, hi = d["co"].min(0), d["co"].max(0)
    assert lo[0] > 100.0 - 25.0 and hi[0] < s.b + 25.0 and hi[2] < (30.0 if kind not in ("lift", "stayed", "steel_arch") else 70.0)
    area = 0.0
    at = 0
    for c in d["counts"][:4000]:
        q = d["co"][d["loops"][at:at + c]]
        at += c
        area = max(area, np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])))
    assert area > 0.01


@pytest.mark.parametrize("kind", ["concrete", "girder", "truss", "tunnel", "wall", "bank"])
def test_in_a_bend_too(kind):
    d = SH.build(site(kind, bend=True), GROUND.get(kind, flat), ()).data()
    assert len(d["counts"]) > 100 and np.isfinite(d["co"]).all()


@pytest.mark.parametrize("kind", ["concrete", "girder", "truss"])
def test_nothing_of_a_bridge_stands_where_the_train_goes(kind):
    """Free room round the track: 1.7 m to both sides from the rails' tops to 4.6 m over them (a train is 1.45 m wide to each side)."""
    s = site(kind)
    d = SH.build(s, flat, ()).data()
    for y in (0.0, 4.0):
        co = d["co"]
        assert not ((np.abs(co[:, 1] - y) < 1.7) & (co[:, 2] > 6.0 + 0.05) & (co[:, 2] < 6.0 + 4.6)).any(), kind


@pytest.mark.parametrize("kind", ["tunnel", "wall"])
def test_nothing_of_a_tunnel_or_wall_stands_where_the_train_goes(kind):
    s = site(kind)
    d = SH.build(s, GROUND.get(kind, flat), ()).data()
    z = float(s.z.min())
    co = d["co"]
    for y in s.lane_offsets(np.array([30.0])):
        assert not ((np.abs(co[:, 1] - float(y[0])) < 1.7) & (co[:, 2] > z + 0.05) & (co[:, 2] < z + 4.8)).any()


def test_a_tunnel_has_no_two_faces_in_one_place():
    """The tube and the portal's own opening lay in each other for half a portal: that stretch rendered black."""
    s = site("tunnel")
    co = SH.build(s, GROUND["tunnel"], ()).data()
    at, wall, mid = 0, [], max(float(v[0]) for v in s.lane_offsets(np.array([30.0])))
    y = mid + s.beside
    for c in co["counts"]:
        q = co["co"][co["loops"][at:at + c]]
        at += c
        if np.abs(q[:, 1] - y).max() < 1e-3 and q[:, 2].max() < s.z.max() + 2.5 and np.ptp(q[:, 0]) > 0.02:
            wall.append((q[:, 0].min(), q[:, 0].max(), q[:, 2].min(), q[:, 2].max()))
    assert len(wall) >= 6
    for i, a in enumerate(wall):
        for b in wall[i + 1:]:
            assert min(a[1], b[1]) - max(a[0], b[0]) < 1e-3 or min(a[3], b[3]) - max(a[2], b[2]) < 1e-3, (a, b)


def test_one_side_only():
    left, both = (SH.build(site("wall", side=side), flat, ()).data()["co"] for side in ("left", "both"))
    assert left[:, 1].min() > 0.0 and both[:, 1].min() < -1.0


def test_a_shape_is_the_same_every_time():
    a, b = (SH.build(site("girder"), flat, ()).data() for _k in range(2))
    assert all(np.array_equal(a[k], b[k]) for k in a)


def test_a_wheel_is_closed_and_as_big_as_it_should_be():
    from fresing_render.core.rail_hall_shapes import wheelset
    m = WM.Mesh()
    wheelset(m, [(0.0, 0.0, 0.46)], (0.0, 1.0, 0.0), 1.435, 0.92, np.array([True]), None)
    co = m.data()["co"]
    assert np.ptp(co[:, 0]) == pytest.approx(0.976, abs=0.01)                     # the flanges are the widest
    assert 2.0 < np.ptp(co[:, 1]) < 2.35


def test_the_pit_s_hole_is_as_large_as_the_pit():
    from fresing_render.core.rail_hall_shapes import pit_box
    s = site("pit")
    mid, d, long_, half, deep = pit_box(s)
    co = SH.build(s, flat, ()).data()["co"]
    assert mid[0] == pytest.approx(110.0) and long_ == pytest.approx(10.0, abs=0.1) and deep > RW.PIT_DEEP
    assert np.abs(co[:, 1]).max() == pytest.approx(half + 0.02, abs=0.005)        # its coping lies over the hole's edge


def test_every_kind_has_its_words_and_its_picture():
    import os
    from fresing_render.core import rail_work_kinds
    here = os.path.join(os.path.dirname(rail_work_kinds.__file__), "..", "data", "rail_works")
    for k in WK.KINDS.values():
        assert k.words.endswith(".") and 40 < len(k.words) < 150 and k.looks and os.path.getsize(os.path.join(here, k.id + ".jpg")) > 2000
