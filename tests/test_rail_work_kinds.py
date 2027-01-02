"""Task 0904i: every kind of railway bridge and tunnel mouth, what stands there by itself, what is refused and what the app proposes. No Blender but its search tree.

    ~/venv/bin/python -m pytest -q tests/test_rail_work_kinds.py
"""

from __future__ import annotations

SECS = 88      # until a run has recorded it (task 1022)

from collections import Counter
from functools import lru_cache

import numpy as np
import pytest

from fresing_render.core import rail_net as N
from fresing_render.core import rail_work_fits as FT
from fresing_render.core import rail_work_kinds as WK
from fresing_render.core import rail_work_shapes as SH
from fresing_render.core import rail_works as RW
from fresing_render.core.rail_work_mesh import MATS

LONG = {"stayed": 200.0, "swing": 60.0, "steel_arch": 110.0, "culvert": 4.0, "concrete_arch": 90.0, "viaduct": 100.0}
DECKS = [(k, d) for k in WK.BRIDGES for d in (WK.KINDS[k].decks or ("",))]
UP = 14.0


def valley(x, y):
    """A road, 6 m wide, at x = 0; a brook with its water at 0 beside it."""
    return np.where(np.abs(np.asarray(x) - 14.0) < 5.0, -1.2, 0.3) + np.zeros(np.shape(y))


def hill(x, y):
    return np.where(np.abs(x) < 78.0, 16.0, UP - 0.7) + np.zeros(np.shape(y)) + UP * (np.abs(x) < 78.0)


def below():
    X, Y = np.meshgrid(np.arange(-3.0, 3.01, 0.5), np.arange(-40.0, 40.1, 0.5))
    W, V = np.meshgrid(np.arange(9.5, 18.6, 0.5), np.arange(-40.0, 40.1, 0.5))
    return [RW.Under(np.c_[X.ravel(), Y.ravel()], np.full(X.size, 0.3), "road", RW.ROAD_FREE), RW.Under(np.c_[W.ravel(), V.ravel()], np.zeros(W.size), "water", RW.WATER_FREE)]


def net(kind, count=2, up=UP, country="NL", **more):
    long = LONG.get(kind, 78.0) if kind != "tunnel" else 200.0
    t = [N.Track("t1", ((-300.0, 0.0), (300.0, 0.0)), use="main", heights=((0.0, up), (600.0, up)), follow=False)]
    t += [N.Track("t2", use="main", beside=("t1", 4.0), follow=False)] if count == 2 else []
    return N.work(N.Net(country, tuple(t), works=(N.Work("w1", kind, "t1", 300.0 - 0.5 * long, 300.0 + 0.5 * long, **more),)))


@lru_cache(maxsize=None)
def made(kind, count=2, deck="", mouth="", stuff="usual", clean=False, care=""):
    s = RW.sites(net(kind, count, deck=deck, mouth=mouth, stuff=stuff, clean=clean, care=care), 0.5)[0]
    return s, SH.build(s, hill if kind == "tunnel" else valley, () if kind in ("tunnel", "culvert") else below()).data()


ALL = [(k, d, "") for k, d in DECKS] + [("tunnel", "", m) for m in WK.MOUTHS]


def test_as_many_kinds_as_asked_for():
    assert len(WK.BRIDGES) >= 12 and len(WK.MOUTHS) >= 8
    for k in WK.BRIDGES:
        row = WK.KINDS[k]
        assert row.for_what and row.countries and row.years[0] >= 1800 and row.words.endswith(".") and (row.span_range[1] or row.most or row.least)
    for m in WK.MOUTHS.values():
        assert m.words.endswith(".") and m.countries and m.years[0] >= 1800


@pytest.mark.parametrize("count", (1, 2))
@pytest.mark.parametrize("kind,deck,mouth", ALL)
def test_nothing_stands_where_the_train_goes(kind, deck, mouth, count):
    """1.7 m to both sides from the rails' tops to 4.65 m over them, with all that stands there by itself at its most."""
    s, d = made(kind, count, deck, mouth, "many")
    co = d["co"]
    for y in (0.0, 4.0)[:count]:
        bad = (np.abs(co[:, 1] - y) < 1.7) & (co[:, 2] > UP + 0.05) & (co[:, 2] < UP + 4.65)
        assert not bad.any(), (kind, co[bad][:3])
    assert np.isfinite(co).all() and np.isfinite(d["at"]).all()


@pytest.mark.parametrize("kind", [k for k in WK.BRIDGES if k != "culvert"])
def test_nothing_new_stands_in_the_road_or_the_brook(kind):
    """What is there more with Many than with a bare bridge keeps off the road; in the water only reeds and the stones round a pier."""
    _s, d = made(kind, 2, "", "", "many")
    start = np.concatenate([[0], np.cumsum(d["counts"])[:-1]])
    mid = np.add.reduceat(d["co"][d["loops"]], start) / d["counts"][:, None]
    mats = np.array(MATS)[d["mat"]]
    green = np.isin(mats, ("leaf", "rock"))
    assert not (green & (np.abs(mid[:, 0]) < 2.9) & (mid[:, 2] < 5.0)).any()
    ivy = mid[:, 2] > 2.5
    wet = np.abs(mid[:, 0] - 14.0) < 3.0
    assert not ((mats == "zinc") & wet & (mid[:, 2] < 1.0)).any() and ivy.any()


@pytest.mark.parametrize("kind,deck,mouth", ALL)
def test_no_two_faces_lie_in_one_place(kind, deck, mouth):
    """Two faces in one plane that look the same way flicker and render black (a bracket or two may happen to end flush with a timber)."""
    pytest.importorskip("bpy")
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    s, d = made(kind, 2, deck, mouth)
    co = d["co"].astype(float)
    start = np.concatenate([[0], np.cumsum(d["counts"])[:-1]])
    a, b, c = (co[d["loops"][start + k]] for k in range(3))
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1)
    n = n / np.maximum(area, 1e-12)[:, None]
    mid = np.add.reduceat(co[d["loops"]], start) / d["counts"][:, None]
    keep = ~np.isin(np.array(MATS)[d["mat"]], ("leaf", "rock")) & ((n[:, 2] > -0.9) | (mid[:, 2] > (0.0 if kind != "tunnel" else UP)))   # (undersides in the ground)
    f = [tuple(d["loops"][i:i + k].tolist()) for i, k in zip(start, d["counts"])]
    tree = BVHTree.FromPolygons(co.tolist(), f)
    big = np.flatnonzero((area > 0.06) & keep)
    big = big[:: max(1, len(big) // 4000)]
    bad = []
    for i in big:
        # a little beside the middle: two boxes of a row may share an edge there
        p = mid[i] + 0.21 * (a[i] - mid[i]) + 0.13 * (b[i] - mid[i])
        for q, _n, j, far in tree.find_nearest_range(Vector(p), 0.0008):
            if j != i and keep[j] and area[j] > 0.02 and n[i] @ n[j] > 0.999 and far < 0.0008:
                bad.append((np.array(MATS)[d["mat"][i]], np.array(MATS)[d["mat"][j]], tuple(np.round(p, 2)), tuple(np.round(n[i], 2))))
    assert len(bad) <= 3, "\n".join(f"  @@ {len(bad)} {a} on {b} at {p} facing {v}" for a, b, p, v in bad[:: max(1, len(bad) // 12)])


@pytest.mark.parametrize("kind,mouth", [("girder", ""), ("concrete", ""), ("stone_arch", ""), ("tunnel", "wings"), ("tunnel", "ramp")])
def test_few_usual_many(kind, mouth):
    few, usual, many = (len(made(kind, 2, "", mouth, k)[1]["counts"]) for k in ("few", "usual", "many"))
    assert few < usual < many
    again = SH.build(RW.sites(net(kind, 2, mouth=mouth, stuff="many"), 0.5)[0], hill if kind == "tunnel" else valley, () if kind == "tunnel" else below()).data()
    assert np.array_equal(again["co"], made(kind, 2, "", mouth, "many")[1]["co"])


def test_paint_on_the_walls_can_be_switched_off():
    marks = MATS.index("marks")
    some = 0
    for kind in ("concrete", "girder", "half_through", "beams"):
        some += int((made(kind, 2, "", "", "many")[1]["mat"] == marks).sum())
        assert not (made(kind, 2, "", "", "many", True)[1]["mat"] == marks).any()
        assert not (made(kind, 2, "", "", "many", False, "fresh")[1]["mat"] == marks).any()
    assert some


def test_what_cannot_carry_its_span_is_refused_in_a_sentence():
    busy = [(20.0, 75.0, 0.0, "water", 2.0)]
    s = RW.Site(net("half_through"), N.Work("x", "half_through", "t1", 250.0, 350.0))
    why = RW.cannot(s, [(10.0, 90.0, 0.0, "road", 4.7)], hard=True)
    assert "42 m from pier to pier" in why and why[0].isupper()
    s = RW.Site(net("swing"), N.Work("x", "swing", "t1", 200.0, 400.0))
    assert "90 m is the most" in RW.cannot(s, busy, hard=True)
    s = RW.Site(net("warren"), N.Work("x", "warren", "t1", 250.0, 350.0))
    assert RW.cannot(s, busy, hard=True) == ""


def row(under, up, long, deep, country="NL", use="main", n=40):
    out = Counter()
    for i in range(n):
        x0 = 41.0 * i
        w = N.work(N.Net(country, (N.Track("t1", ((x0 - 400.0, 0.0), (x0 + 400.0, 0.0)), use=use, heights=((0.0, up), (800.0, up)), follow=False),)))

        def things(_s):
            for what, half, free in under:
                X, Y = np.meshgrid(np.arange(x0 - half, x0 + half + 0.1, 0.5), np.arange(-20.0, 20.1, 1.0))
                yield RW.Under(np.c_[X.ravel(), Y.ravel()], np.zeros(X.size), what, free)
        f = FT.bridge(w, "t1", 400.0 - 0.5 * long, 400.0 + 0.5 * long, things, lambda x, y: np.full(np.shape(x), -deep))
        s = RW.Site(w, N.Work("x", f.kind, "t1", 400.0 - 0.5 * long, 400.0 + 0.5 * long, span=f.settings.get("span", 0.0)))
        assert f.why and (f.kind == "culvert" or not RW.cannot(s, RW.crossed(s, list(things(s))))), f
        out[f.kind] += 1
    return out


def test_what_the_app_proposes():
    road, water = ("road", 4.0, RW.ROAD_FREE), RW.WATER_FREE
    low = row([road], 5.9, 24.0, 0.0)
    assert low.most_common(1)[0][0] == "half_through" and set(low) <= {"half_through", "beams", "truss"}
    assert set(row([("water", 1.0, water)], 3.0, 30.0, 0.0)) == {"culvert"}
    wide = row([("water", 35.0, water)], 8.0, 90.0, 3.0)
    assert set(wide) <= {"warren", "truss", "bow", "steel_arch", "stayed"} and len(wide) >= 3
    valley_ = row([], 0.0, 120.0, 25.0)
    assert set(valley_) <= {"viaduct", "concrete_arch", "concrete"} and valley_["viaduct"] > 8
    usual = row([road], 9.0, 40.0, 0.0)
    assert len(usual) >= 4 and "culvert" not in usual and "lift" not in usual
    assert not {"brick_arch", "stone_arch"} & set(row([road], 9.0, 40.0, 0.0, use="high_speed"))


def test_the_same_place_gives_the_same_bridge():
    road = [("road", 4.0, RW.ROAD_FREE)]
    assert row(road, 9.0, 40.0, 0.0, n=8) == row(road, 9.0, 40.0, 0.0, n=8)


def test_a_bridge_of_200_m_is_no_heavier_than_a_crane():
    """The limit of 0904g: a long bridge with all its rivets and what stands round it stays light enough to turn round on."""
    for kind in ("concrete", "girder", "warren", "viaduct"):
        w = N.work(N.Net("NL", net(kind).net.tracks, works=(N.Work("w1", kind, "t1", 200.0, 400.0),)))
        n = len(SH.build(RW.sites(w, 0.5)[0], valley, below()).data()["counts"])
        assert n < 260000, (kind, n)
