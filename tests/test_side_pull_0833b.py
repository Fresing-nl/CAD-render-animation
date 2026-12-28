"""Task 0833b: a shackle pulled sideways carries less in the plan's C4 row too – by the sum Put on the load uses.
The shares (up to 5° 100 %, to 45° 70 %, to 90° 50 %): Washington State WAC 296-155-33905, and Van Beest's Green Pin table
(45° 70 %, 90° 50 %) read as steps."""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import lifting as L
from fresing_render.core import lifting_hang as H
from fresing_render.core import lifting_path as P
from fresing_render.core import lifting_snap as SN

G = 9.80665


def test_the_rows_words_and_number():
    """3.6 t on two legs at 45°: each pulls 1.8 / cos 45° = 2.546 t. A 3 t shackle pulled 38° sideways carries 2.1 t: 121 %."""
    h = H.single(3600.0, (0, 0, 0), [(-1, 0, 0), (1, 0, 0)], [math.sqrt(2)] * 2, (0, 0, 1), ["A", "B"])
    plain = [x for x in H.checks(h, 3600.0, shackle_wll=3000.0) if x.title.startswith("Shackle")]
    same = [x for x in H.checks(h, 3600.0, shackle_wll=3000.0, sides={"A": (4.9, 1.0, 3000.0)})
            if x.title.startswith("Shackle")]
    assert [(x.title, x.use, x.message, x.status) for x in same] == [(x.title, x.use, x.message, x.status) for x in plain]
    a, b = [x for x in H.checks(h, 3600.0, shackle_wll=3000.0, sides={"A": (38.0, 0.7, 3000.0)})
            if x.title.startswith("Shackle")]
    assert a.use == pytest.approx(1.8 / math.cos(math.radians(45)) / 2.1, rel=1e-4) and a.status == L.RED
    assert "Shackle A, pulled 38° sideways: carries 70 %" in a.message and a.details["side"] in a.message
    assert b.use == plain[1].use and "side" not in b.details


def test_a_bigger_shackle_pulled_sideways_and_one_not_allowed():
    f = 4000 * G
    # 12 t × 70 % = 8.4 t is still more than the set's smallest, 4.75 t: the row stays at that, never milder
    assert L.wll_use(f, 4750.0, side_angle=40.0, share=0.7, own_wll=12000.0).use == pytest.approx(4000 / 4750)
    assert L.wll_use(f, 4750.0, side_angle=40.0, share=0.7, own_wll=6000.0).use == pytest.approx(4000 / 4200)
    no = L.wll_use(f, 4750.0, item="shackle A", side_angle=60.0, share=0.0)      # a maker's own table ends at 45°
    assert no.status == L.RED and "not allow" in no.message


def test_one_sum_for_put_on_and_the_plan():
    rng = np.random.default_rng(833)
    s = SN.Shackle.of_wll(4.75)
    for _ in range(300):
        a, leg = rng.normal(size=3), rng.normal(size=3)
        sn = SN.snap(SN.LiftPoint("A", (0, 0, 0), a, 0.04, 0.02), s, leg)
        by_hand = 90.0 - math.degrees(math.acos(min(1.0, abs(a @ leg) / np.linalg.norm(a) / np.linalg.norm(leg))))
        assert SN.side_pull(a, leg) == (pytest.approx(by_hand, abs=1e-6), sn.share)
        assert sn.share == (1.0 if by_hand <= 5 else 0.7 if by_hand <= 45 else 0.5)


# ---------------------------------------------------------------------------------------------------------------------
# in the app

bpy = pytest.importorskip("bpy")

import test_gear_rating_0833a_app as A  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

registered = T.registered


def _shackles(ld):
    return [p for c in A._plan(ld)[1]["checks"] for p in (c["parts"] or [c]) if p["title"].startswith("Shackle")]


def test_finding_4_the_box_of_3_6_t(registered):
    """3.6 t on two 4.75 t shackles whose pins lie along the legs' lean. By hand, the legs 1.4 m from the hole, 1 m aside:
    asin(1 / 1.4) = 45.6° -> 50 %, 2.375 t left; each leg pulls 1.8 / cos 45.6° = 2.572 t: 108 %. The plan said 54 %, ok.
    (Put on starts the leg at the shackle's bow: 43° -> 70 %, and the sling table's step: 3.6 t on 3.33 t, 108 % too.)"""
    GW, RG = A._m()[2], A._m()[5]
    sc, c, ld = A._box(3.6, A._two_slings(shackle=4.75), ((-1.0, 0.0), (1.0, 0.0)), axis=(1.0, 0.0, 0.0))
    GW.put_on(bpy.context, ld)
    A._hang(sc, c, ld)
    r = RG.result(ld)
    for row, lg in zip(_shackles(ld), r["legs"]):
        side = math.degrees(math.asin(1.0 / 1.4))        # (the pin lies level along the lean: the leg's own angle)
        assert lg["angle"] == pytest.approx(side, abs=0.1) and row["side"] == "pulled 46° sideways: carries 50 %"
        assert row["use"] == pytest.approx(1.8 / math.cos(math.radians(side)) / 2.375, abs=2e-3)
        assert round(row["use"] * 100) == 108 and row["status"] == "red"
    worst = max(x["use"] for x in _shackles(ld))
    assert A._window(ld)[0] >= worst - 1e-3
    assert not RG.stale(sc, ld)
    ld.points[0].axis = (0.0, 1.0, 0.0)                  # another hole: the hang is out of date
    assert RG.stale(sc, ld)


def test_straight_shackles_stay_as_they_were(registered):
    GW, RG = A._m()[2], A._m()[5]
    sc, c, ld = A._box(3.6, A._two_slings(shackle=4.75), ((-1.0, 0.0), (1.0, 0.0)))
    GW.put_on(bpy.context, ld)
    A._hang(sc, c, ld)
    for row, lg in zip(_shackles(ld), RG.result(ld)["legs"]):
        assert "side" not in row and row["use"] == pytest.approx(lg["planned"] / G / 4750.0, rel=1e-4)


def test_the_path_s_row_says_it():
    parts = [{"title": "Shackle A WLL", "status": "red", "use": 1.08, "message": "", "side": "pulled 38° sideways: carries 70 %"}]
    from types import SimpleNamespace
    host = SimpleNamespace(plan=SimpleNamespace(hung=True, rig_stale=False, rig_legs=[], limits=L.DEFAULT_LIMITS,
                                                rig_checks=[dict(parts[0], check="C4", parts=[])]))
    cls = next(v for v in vars(P).values() if isinstance(v, type) and hasattr(v, "_rigging"))
    words = cls._rigging(host)[0].words
    assert words.startswith("Shackle A, pulled 38° sideways: carries 70 % of its WLL – 108 % used, ")


@pytest.mark.parametrize("card", ["2 legs", "4 legs", "spreader", "hoist"])
def test_every_example_set_with_straight_shackles_stays(registered, card):
    """The window's own cards on a box, each hole square to its leg: every row as without the side pull."""
    from fresing_render.core import lifting_set as LS
    GW, RG = A._m()[2], A._m()[5]
    at = ((-0.9, -0.5), (-0.9, 0.5), (0.9, 0.5), (0.9, -0.5)) if card in ("4 legs", "spreader") else ((-0.9, 0.0), (0.9, 0.0))
    square = [(-y, x, 0.0) for x, y in at]
    sc, c, ld = A._box(2.0, LS.template(card), at, axis=square)
    GW.put_on(bpy.context, ld)
    A._hang(sc, c, ld)
    r = RG.result(ld)
    rows = _shackles(ld)
    low = [lg for lg in r["legs"] if not (card == "spreader" and lg["at_hook"])]
    assert len(rows) == len(low) == len(at)
    for row, lg in zip(rows, low):
        if "side" not in row:
            assert row["use"] == pytest.approx(lg["planned"] / G / 4750.0, rel=1e-6)
    if card != "spreader":                               # (a frame's legs need not run to the middle)
        assert not any("side" in x for x in rows)
