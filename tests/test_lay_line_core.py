"""Prep 0532d (prototype, branch prep/0532d-stations): the stations along a cable – the tightest bend, the pull at each
station – and the sea cut-away fitted to a camera. Plain Python, no Blender."""
import math

import numpy as np
import pytest

from fresing_render.core import lay_line as L
from fresing_render.core import sea_cut_fit as CF

W_WET, D = 13.68, 0.12
W_AIR = L.dry_weight(W_WET, D)


def test_dry_weight_adds_the_water_the_cable_displaces():
    assert W_AIR == pytest.approx(13.68 + 1025.0 * math.pi * 0.0036, abs=1e-9)
    assert W_AIR == pytest.approx(25.27, abs=0.01)


def _line(z_chute=4.5, grips=0):
    st = [L.Station("Carousel", L.SPOOL, s=0.0, radius=1.06, z=3.06)]
    st.append(L.Station("GUIDE SHEAVE", L.SHEAVE, s=5.0, radius=0.80, z=4.66))
    for k in range(grips):
        st.append(L.Station(f"TENSIONER {k + 1}", L.GRIP, s=10.0 + 4 * k, z=4.5))
    st.append(L.Station("STERN CHUTE", L.CHUTE, s=25.0, radius=3.0, z=z_chute))
    st.append(L.Station("STERN CHUTE", L.HANG, s=28.0, z=2.99))
    st.append(L.Station("Touch-down", L.TDP, s=68.0, radius=22.6, z=-19.98, under=True, extra={"pull": 3.04}))
    return st


def test_without_grips_the_pull_follows_the_height_from_the_hang_off():
    st = _line()
    p = L.pulls(st, top=6.12, z_top=2.99, w_air=W_AIR, w_water=W_WET)
    g = W_AIR * L.G / 1000.0
    assert p[2][0] == pytest.approx(6.12 + g * (4.5 - 2.99))            # the chute's top
    assert p[0][0] == pytest.approx(6.12 + g * (3.06 - 2.99))           # what the carousel holds
    assert p[3][0] == pytest.approx(6.12) and p[4][0] == pytest.approx(3.04)


def test_the_weight_in_water_counts_under_the_waterline():
    st = [L.Station("A", L.ROLLER, z=-2.0), L.Station("B", L.HANG, z=1.0)]
    p = L.pulls(st, top=5.0, z_top=1.0, w_air=W_AIR, w_water=W_WET, waterline=0.0)
    assert p[0][0] == pytest.approx(5.0 - (W_AIR * 1.0 + W_WET * 2.0) * L.G / 1000.0)


def test_two_grips_share_the_drop_and_meet_the_sea_side():
    st = _line(grips=2)
    p = L.pulls(st, top=6.12, z_top=2.99, w_air=W_AIR, w_water=W_WET, back=2.0)
    g = W_AIR * L.G / 1000.0
    t1, t2 = st[2], st[3]
    assert p[0][0] == pytest.approx(2.0)                                  # the back tension at the start
    assert t1.extra["pull_in"][0] == pytest.approx(2.0 + g * (4.5 - 3.06))
    assert t1.held[0] == pytest.approx(t2.held[0])                         # shared evenly
    assert p[3][0] == pytest.approx(6.12 + g * (4.5 - 2.99))              # the last grip's sea side = the sea's pull
    assert p[2][0] + t2.held[0] == pytest.approx(p[3][0])
    assert t1.held[0] > 0.0


def test_the_tightest_bend_over_every_moment_and_its_first_moment():
    st = [L.Station("A", L.SHEAVE, radius=np.array([2.0, 2.0, 0.9, 0.9])),
          L.Station("B", L.CHUTE, radius=np.array([3.0, 0.5, 3.0, 3.0])),
          L.Station("C", L.ROLLER, radius=0.1, checked=False)]
    b = L.tightest(st, mbr=1.2)
    assert (b.station, b.radius, b.moment, b.low) == (1, 0.5, 1, True)
    b = L.tightest(st, mbr=1.2, ok=np.array([True, False, True, True]))   # a moment not drawn does not count
    assert (b.station, b.radius, b.moment) == (0, 0.9, 2)
    lows = L.too_tight(st, mbr=1.2)
    assert [(x.station, x.moment) for x in lows] == [(0, 2), (1, 1)]
    assert "'B': R 0.50 m (MBR 1.20 m), frame 2" in L.bend_words(st, lows[1], 1.2, when=lambda k: f", frame {k + 1}")


def test_a_kink_is_said_as_such_and_a_straight_cable_has_no_tightest():
    st = [L.Station("TENSIONER 1", L.KINK, radius=0.0)]
    assert "a kink at the mouth of 'TENSIONER 1'" in L.tightest_line(st, L.tightest(st, 1.0))
    st = [L.Station("ROLLER", L.ROLLER)]
    assert L.tightest_line(st, L.tightest(st, 1.0)).endswith("(straight all along)")


# ---- the cut-away fitted to a camera (n6) -------------------------------------------------------------------------

BOX = {"origin": (2.4, 0.0), "dir": (-1.0, 0.0), "length": 49.5, "width": 24.0}
CABLE = np.stack([-np.linspace(0.6, 30.6, 40), np.zeros(40), np.linspace(-0.5, -20.0, 40)], 1)


def test_a_side_camera_sees_the_touch_down_only_with_the_fitted_box():
    cam = np.array([-15.6, -40.0, 15.0])
    assert CF.seen(BOX, cam, CABLE, 0.0).mean() < 0.5
    box = CF.fit(BOX, [cam], CABLE, 0.0)
    assert CF.seen(box, cam, CABLE, 0.0).all()
    assert box["width"] > BOX["width"] and box["length"] >= BOX["length"]
    o, u, v = CF.frame(box)
    assert float((o - np.array(BOX["origin"])) @ u) == pytest.approx(0.0)  # never forward under the hull


def test_a_camera_under_water_or_far_off_keeps_or_caps_the_box():
    assert CF.fit(BOX, [np.array([-15.0, 0.0, -5.0])], CABLE, 0.0) == {
        "origin": (2.4, 0.0), "dir": (-1.0, 0.0), "length": 49.5, "width": 24.0, "capped": False}
    low = CF.fit(BOX, [np.array([-15.6, -60.0, 0.05])], CABLE, 0.0)
    assert low["width"] <= 4 * BOX["width"] + 1e-9 and low["capped"]
