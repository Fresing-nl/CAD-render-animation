"""Checks of the study's prototypes (not part of the app's suite): ~/venv/bin/python -m pytest tasks/0458_proto -q"""

import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gear_tree as GT  # noqa: E402
import hoist as HO  # noqa: E402
import snap as SN  # noqa: E402


def test_uniform_factors():
    assert GT.factor(1, 0) == 1.0
    assert GT.factor(2, 30) == 1.4 and GT.factor(2, 50) == 1.0
    assert GT.factor(4, 45) == 2.1 and GT.factor(4, 46) == 1.5 and GT.factor(3, 60) == 1.5
    assert GT.factor(4, 61) is None
    assert GT.factor(2, 60, "trig") == pytest.approx(1.0)


def test_four_leg_rating_and_weakest():
    t = GT.build(GT.four_leg_example(10, 2.5, 4.75))
    assert GT.rate(t, 40).rating == pytest.approx(2.1 * 3.15)
    r = GT.rate(GT.build(GT.four_leg_example(10, 2.5, 2.0)), 40)
    assert r.weakest in "ABCD" and r.rating == pytest.approx(2.1 * 2.0)


def test_shortener_in_whole_links():
    d = {"type": "chain", "diameter": 10, "length": 2.5, "shortener": True, "shorten_links": 5}
    assert GT.effective_length(d) == pytest.approx(2.5 - 5 * 0.030)
    assert SN.round_links([2.0, 1.95], 10) == pytest.approx([2.0, 1.97])


def test_old_sling_file_reads_as_a_tree():
    nodes = GT.tree_of({"kind": "sling", "wll": 3.15, "rigging": {"material": "chain", "legs": 2, "length": 3.0}})
    t = GT.build(nodes)
    assert len(GT.legs_of(t)) == 2 and [e.id for e in GT.ends_of(t)] == ["A", "B"]


def test_shackle_pin_on_the_hole_axis_and_side_angle():
    p = SN.LiftPoint("A", np.zeros(3), np.array([0.0, 1.0, 0.0]), 0.024, 0.028)
    s = SN.Shackle.of_wll(4.75)
    sn = SN.snap(p, s, np.array([0.0, 0.0, 2.0]))          # leg straight up, in the plate's plane
    assert sn.side_angle == pytest.approx(0.0) and np.allclose(sn.frame[:3, 0], [0, 1, 0])
    assert np.allclose(sn.crown, [0, 0, s.inside])
    sn = SN.snap(p, s, np.array([0.0, 1.0, 1.0]))          # 45° out of the plane
    assert sn.side_angle == pytest.approx(45.0) and SN.side_factor(45.0) == pytest.approx(0.7)


def test_fit_refuses_a_pin_too_big_and_a_plate_too_thick():
    p = SN.LiftPoint("A", np.zeros(3), np.array([1.0, 0, 0]), 0.020, 0.050)
    words = SN.fit_words(p, SN.Shackle.of_wll(4.75))
    assert [w[0] for w in words] == ["red", "red"]


def test_tandem_shares_by_statics():
    res, out, _ = HO.tandem(2.0, 0.25)
    shares = [np.linalg.norm(F) / HO.G / 1000 for _, F, _ in out]
    assert shares == pytest.approx([0.9, 1.5], rel=2e-3)
    assert res.tilts[0] < 0.1


def test_hoist_hook_and_slack_chain():
    h = HO.Hoist("h", "CH-5", np.array([0, 0, 4.0]), chain_out=1.0)
    assert h.hook()[2] == pytest.approx(4.0 - 0.6 - 1.0)
    assert h.slack_chain() == pytest.approx(2 * (3.0 - 1.0))
