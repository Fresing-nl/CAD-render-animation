"""Independent tests of core/lifting_hoist.py (task 0479), worked out by hand from the brief and study numbers.

Hook = support − (headroom + chain out), straight down. Slack end = falls × (lift − chain out).
H1 = hook load / hoist WLL; H2 = (hook load + body + load chain) / support WLL (a beam clamp straight down only);
H3 side pull amber from 3°, red above 6°; H4 0 ≤ chain out ≤ lift else red.
Study: CH-5 (5 t, 2 falls, headroom 0.60 m, lift 3 m, body 38 kg, 10 mm load chain), 2460 kg on a 6 t support:
H1 ≈ 49 %, H2 ≈ 42 %.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import lifting as L
from fresing_render.core import lifting_hang as HG
from fresing_render.core import lifting_hoist as LH

SUP = np.array([1.0, 2.0, 5.0])


def _by(results):
    return {r.check: r for r in results}


def _dir(deg, down=True):
    a = math.radians(deg)
    return np.array([math.sin(a), 0.0, -math.cos(a) if down else math.cos(a)])


def test_hoist_ind_hook_straight_down():
    # CH-5: 5.0 - (0.60 + 1.0) = 3.40, x and y as the support
    h = LH.Hoist("CH-5", SUP, chain_out=1.0, support_wll=6000.0)
    assert np.allclose(h.hook(), [1.0, 2.0, 3.40], atol=1e-9)
    assert np.allclose(h.hook(2.5), [1.0, 2.0, 5.0 - 0.60 - 2.5], atol=1e-9)
    assert np.allclose(h.hook(0.0), [1.0, 2.0, 4.40], atol=1e-9)


def test_hoist_ind_chain_out_for():
    h = LH.Hoist("CH-5", SUP)
    assert h.chain_out_for(3.40) == pytest.approx(1.0, abs=1e-9)
    # above the hoist's own reach: negative, not clamped (H4 says so)
    assert h.chain_out_for(4.9) == pytest.approx(-0.5, abs=1e-9)
    assert h.chain_out_for(0.0) == pytest.approx(4.4, abs=1e-9)


def test_hoist_ind_lever_hoist_hook():
    # LH-6: headroom 0.48, chain out 0.7 -> 5.0 - 1.18 = 3.82
    h = LH.Hoist("LH-6", SUP, chain_out=0.7)
    assert h.hook()[2] == pytest.approx(3.82, abs=1e-9)


def test_hoist_ind_slack_end():
    # 2 falls x (3.0 - 1.0) = 4.0 m; 4 falls (CH-10) x (3 - 0.5) = 10 m; 1 fall (CH-1) x (3 - 3) = 0
    assert LH.Hoist("CH-5", SUP, chain_out=1.0).chains()["slack"] == pytest.approx(4.0, abs=1e-9)
    assert LH.Hoist("CH-10", SUP, chain_out=0.5).chains()["slack"] == pytest.approx(10.0, abs=1e-9)
    assert LH.Hoist("CH-1", SUP, chain_out=3.0).chains()["slack"] == pytest.approx(0.0, abs=1e-9)
    c = LH.Hoist("CH-5", SUP, chain_out=1.0).chains()
    assert c["falls"] == 2
    assert 0.0 <= c["load_phase"] < 0.030 + 1e-12     # within one link (pitch 3 x 10 mm)


def test_hoist_ind_own_mass_ch5():
    # body 38 kg + load chain 2 falls x 3 m x 2.2 kg/m (10 mm, EN 818-7 ~2.2 kg/m) = 38 + 13.2 = 51.2 kg
    h = LH.Hoist("CH-5", SUP)
    assert h.own_mass() == pytest.approx(51.2, rel=0.03)


def test_hoist_ind_study_h1_h2():
    # H1 = 2460 / 5000 = 0.492; H2 = (2460 + 51.2) / 6000 = 0.4185
    h = LH.Hoist("CH-5", SUP, chain_out=1.0, support_wll=6000.0)
    r = _by(h.checks(2460.0))
    assert r["H1"].use == pytest.approx(0.492, abs=1e-6)
    assert r["H2"].use == pytest.approx((2460.0 + 51.2) / 6000.0, abs=0.003)
    assert r["H1"].status == "ok" and r["H2"].status == "ok"
    assert r["H3"].status == "ok" and r["H4"].status == "ok"


def test_hoist_ind_h1_amber_and_red():
    h = LH.Hoist("CH-5", SUP, chain_out=1.0, support_wll=20000.0)
    assert _by(h.checks(4900.0))["H1"].status == "amber"     # 98 %
    assert _by(h.checks(5100.0))["H1"].status == "red"       # 102 %
    assert _by(h.checks(5000.0))["H1"].status != "red"       # exactly the WLL


def test_hoist_ind_h2_red_on_a_weak_support():
    # 2460 + 51.2 = 2511 kg on a 2.5 t padeye: 100.4 % -> red
    h = LH.Hoist("CH-5", SUP, support_wll=2500.0, support_kind="padeye")
    assert _by(h.checks(2460.0))["H2"].status == "red"


def test_hoist_ind_h2_not_checked_without_support_wll():
    h = LH.Hoist("CH-5", SUP, support_kind="fixed")
    assert _by(h.checks(2460.0))["H2"].status == "not_checked"


def test_hoist_ind_h2_takes_the_clamps_wll():
    # hung from a BC-3 clamp (3 t) on a 150 mm flange, no other support WLL: H2 = 2511.2 / 3000 = 0.837
    h = LH.Hoist("CH-5", SUP, chain_out=1.0, clamp="BC-3", flange=150.0)
    r = _by(h.checks(2460.0))["H2"]
    assert r.use == pytest.approx(2511.2 / 3000.0, abs=0.003)


def test_hoist_ind_h2_clamp_that_does_not_fit_the_flange():
    # BC-3 takes flanges 80–320 mm: on a 400 mm flange it cannot go on -> H2 must not say "ok"
    h = LH.Hoist("CH-5", SUP, chain_out=1.0, support_wll=3000.0, clamp="BC-3", flange=400.0)
    r = _by(h.checks(2460.0))["H2"]
    assert r.status != "ok" or any("flange" in n.lower() for n in r.notes)


def test_hoist_ind_beam_clamp_side_pull_said():
    h = LH.Hoist("CH-5", SUP, chain_out=1.0, support_wll=6000.0, support_kind="beam_clamp")
    r = _by(h.checks(2460.0, chain_dir=_dir(4.0)))["H2"]
    assert r.status != "ok" or r.notes


@pytest.mark.parametrize("deg, status", [(0.0, "ok"), (2.0, "ok"), (2.99, "ok"), (3.01, "amber"), (5.99, "amber"),
                                         (6.01, "red"), (20.0, "red")])
def test_hoist_ind_h3_side_pull(deg, status):
    h = LH.Hoist("CH-5", SUP, chain_out=1.0, support_wll=6000.0, support_kind="padeye")
    assert _by(h.checks(2460.0, chain_dir=_dir(deg)))["H3"].status == status
    # the chain's direction may be given either way along it
    assert _by(h.checks(2460.0, chain_dir=_dir(deg, down=False)))["H3"].status == status
    # and not normalised
    assert _by(h.checks(2460.0, chain_dir=7.0 * _dir(deg)))["H3"].status == status


@pytest.mark.parametrize("out, status", [(0.0, "ok"), (1.5, "ok"), (3.0, "ok"), (3.05, "red"), (-0.01, "red")])
def test_hoist_ind_h4_lift_range(out, status):
    h = LH.Hoist("CH-5", SUP, chain_out=out, support_wll=6000.0)
    assert _by(h.checks(1000.0))["H4"].status in ((status,) if status == "red" else ("ok", "amber"))


@pytest.mark.parametrize("load, kind, want", [
    (2460.0, "chain_hoist", "CH-3"),     # CH-2 2 t is too small
    (5000.0, "chain_hoist", "CH-5"),     # exactly the WLL
    (500.0, "chain_hoist", "CH-0.5"),
    (5001.0, "chain_hoist", "CH-10"),
    (2460.0, "lever_hoist", "LH-3"),
    (700.0, "lever_hoist", "LH-0.75"),
    (25000.0, "chain_hoist", None),
    (7000.0, "lever_hoist", None),
])
def test_hoist_ind_hoist_for(load, kind, want):
    assert LH.hoist_for(load, kind=kind) == want


def test_hoist_ind_clamps():
    # the built-in clamps' WLLs span 1–10 t, flanges 75–320 mm
    names = ["BC-1", "BC-2", "BC-3", "BC-5", "BC-10"]
    specs = [LH.clamp(n) for n in names]
    assert min(s[1] for s in specs) == pytest.approx(1.0) and max(s[1] for s in specs) == pytest.approx(10.0)
    assert min(s[2] for s in specs) == 75 and max(s[3] for s in specs) == 320
    # clamp_for: smallest that carries and fits
    cls, why = LH.clamp_for(2500.0, 150.0)
    spec = LH.clamp(cls)
    assert spec[1] * 1000 >= 2500 and spec[2] <= 150 <= spec[3]
    smaller = [s for s in specs if s[1] < spec[1] and s[1] * 1000 >= 2500 and s[2] <= 150 <= s[3]]
    assert not smaller
    assert LH.clamp_for(2000.0, 400.0)[0] is None and LH.clamp_for(2000.0, 400.0)[1]
    assert LH.clamp_for(11000.0, 150.0)[0] is None
    assert LH.clamp_fits("BC-3", 150.0) == []
    assert LH.clamp_fits("BC-3", 60.0)
    assert LH.clamp_fits("BC-3", 330.0)


def test_hoist_ind_unknown_class_refused():
    with pytest.raises((ValueError, KeyError)):
        LH.Hoist("CH-7", SUP).hook()


def test_hoist_ind_tandem_two_hoists_share_by_moments():
    # A 3 m beam of 2000 kg, CoG 1.0 m from the left end, hung plumb from two hoist hooks at its ends (fixed tops):
    # moments about the left end: R_right x 3 = 2000 x 1 -> R_right = 666.7 kg, R_left = 1333.3 kg
    left = LH.Hoist("CH-3", np.array([0.0, 0.0, 6.0]), chain_out=1.0, support_wll=5000.0, support_kind="padeye")
    right = LH.Hoist("CH-2", np.array([3.0, 0.0, 6.0]), chain_out=1.0, support_wll=5000.0, support_kind="padeye")
    hl, hr = left.hook(), right.hook()          # z = 6 - 1.47 = 4.53 and 6 - 1.38 = 4.62
    beam = HG.Body(2000.0, np.array([1.0, 0.0, 3.5]), "beam")
    legs = [HG.Leg("L", HG.fixed(hl), (0, np.array([0.0, 0.0, 4.0])), float(hl[2] - 4.0)),
            HG.Leg("R", HG.fixed(hr), (0, np.array([3.0, 0.0, 4.0])), float(hr[2] - 4.0))]
    hang = HG.solve([beam], legs)         # no leg goes to a hook
    fl = hang.leg("L").force / 9.80665
    fr = hang.leg("R").force / 9.80665
    assert fl + fr == pytest.approx(2000.0, rel=5e-3)
    assert fr == pytest.approx(2000.0 / 3.0, rel=0.02)
    # H1 of each with its share: CH-2 666.7 / 2000 = 0.333; CH-3 1333.3 / 3000 = 0.444
    assert _by(right.checks(fr))["H1"].use == pytest.approx(fr / 2000.0, rel=1e-9)
    assert _by(left.checks(fl))["H1"].use == pytest.approx(fl / 3000.0, rel=1e-9)
