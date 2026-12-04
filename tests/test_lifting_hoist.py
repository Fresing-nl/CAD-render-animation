"""Task 0479 (Lifting G1): chain and lever hoists, beam clamps, the checks H1–H4, the chains for drawing, and the hang
solver's fixed tops (kept ready for tandem lifts)."""

import math

import numpy as np
import pytest

from fresing_render.core import lifting
from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_hang as HG
from fresing_render.core import lifting_hoist as LH


def by_check(rows):
    return {r.check: r for r in rows}


def test_every_class_has_sane_numbers():
    for cls, (kind, wll, falls, headroom, lift, body, d, pull) in LH.HOISTS.items():
        assert kind in ("chain_hoist", "lever_hoist") and cls.startswith("CH-" if kind == "chain_hoist" else "LH-")
        assert 0.25 <= headroom <= 1.0 and lift in (1.5, 3.0) and falls >= 1 and d in LH.CHAIN_KG_M
        assert wll == float(cls.split("-")[1])
    assert list(LH.HOISTS)[:7] == ["CH-0.5", "CH-1", "CH-2", "CH-3", "CH-5", "CH-10", "CH-20"]
    assert [c for c in LH.HOISTS if c.startswith("LH")] == ["LH-0.75", "LH-1.5", "LH-3", "LH-6"]


def test_the_hook_hangs_plumb_under_the_support():
    h = LH.Hoist("CH-5", [0.25, 0.0, 4.2], chain_out=1.5)
    assert np.allclose(h.hook(), [0.25, 0.0, 4.2 - 0.60 - 1.5])
    assert np.allclose(h.hook(0.0), [0.25, 0.0, 3.6])
    assert h.chain_out_for(2.1) == pytest.approx(1.5)


def test_the_study_ch5_numbers():
    h = LH.Hoist("CH-5", [0.25, 0.0, 4.2], chain_out=1.5, support_wll=6000.0)
    c = by_check(h.checks(2460.0))
    assert c["H1"].use == pytest.approx(0.492, abs=0.001) and c["H1"].status == lifting.OK      # study: 49 %
    assert c["H2"].use == pytest.approx(0.419, abs=0.002) and c["H2"].status == lifting.OK      # study: 42 %
    assert c["H2"].value == pytest.approx(2460.0 + h.own_mass())
    assert c["H3"].status == lifting.OK and c["H4"].status == lifting.OK


def test_h1_and_h2_amber_and_red():
    h = LH.Hoist("CH-2", [0, 0, 4], support_wll=2100.0)
    c = by_check(h.checks(1900.0))                         # 95 % of the hoist
    assert c["H1"].status == lifting.AMBER
    c = by_check(h.checks(2100.0))
    assert c["H1"].status == lifting.RED and c["H2"].status == lifting.RED
    c = by_check(LH.Hoist("CH-2", [0, 0, 4]).checks(1000.0))
    assert "no WLL entered" in c["H2"].message or c["H2"].status == lifting.NOT_CHECKED


@pytest.mark.parametrize("deg,status", [(0.0, lifting.OK), (2.9, lifting.OK), (4.0, lifting.AMBER),
                                        (6.0, lifting.AMBER), (6.5, lifting.RED)])
def test_h3_side_pull_amber_from_3_red_above_6(deg, status):
    h = LH.Hoist("CH-3", [0, 0, 4], support_wll=5000.0, support_kind="padeye")
    d = [math.sin(math.radians(deg)), 0.0, -math.cos(math.radians(deg))]
    c = by_check(h.checks(1000.0, chain_dir=d))
    assert c["H3"].status == status
    assert c["H3"].value == pytest.approx(deg, abs=1e-6)
    assert any("makers say" in n for n in c["H3"].notes)


def test_a_beam_clamp_is_rated_straight_down_only():
    h = LH.Hoist("CH-3", [0, 0, 4], support_wll=5000.0, support_kind="beam_clamp")
    d = [math.sin(math.radians(4)), 0.0, -math.cos(math.radians(4))]
    c = by_check(h.checks(1000.0, chain_dir=d))
    assert c["H2"].status == lifting.AMBER and any("straight down only" in n for n in c["H2"].notes)
    d = [math.sin(math.radians(8)), 0.0, -math.cos(math.radians(8))]
    assert by_check(h.checks(1000.0, chain_dir=d))["H2"].status == lifting.RED
    p = LH.Hoist("CH-3", [0, 0, 4], support_wll=5000.0, support_kind="padeye")
    assert by_check(p.checks(1000.0, chain_dir=d))["H2"].status == lifting.OK


def test_h4_lift_range():
    assert by_check(LH.Hoist("CH-1", [0, 0, 5], chain_out=3.0).checks(100))["H4"].status == lifting.OK
    r = by_check(LH.Hoist("CH-1", [0, 0, 5], chain_out=3.2).checks(100))["H4"]
    assert r.status == lifting.RED and "below its lowest place" in r.message
    r = by_check(LH.Hoist("CH-1", [0, 0, 5], chain_out=-0.1).checks(100))["H4"]
    assert r.status == lifting.RED and "above its highest place" in r.message


def test_chains_for_drawing():
    h = LH.Hoist("CH-5", [0, 0, 4.2], chain_out=1.5)
    c = h.chains()
    assert c["load"] == pytest.approx(1.5) and c["falls"] == 2
    assert c["slack"] == pytest.approx(2 * (3.0 - 1.5))
    assert 0.0 <= c["load_phase"] < h.pitch() and 0.0 <= c["hand_phase"] < LH.HAND_PITCH
    assert c["hand_run"] == pytest.approx(h.hand_ratio() * 1.5)
    a, b = h.chains(0.0), h.chains(0.01)
    assert b["hand_run"] - a["hand_run"] == pytest.approx(h.hand_ratio() * 0.01)
    lever = LH.Hoist("LH-3", [0, 0, 3], chain_out=0.5).chains()
    assert lever["hand_run"] == 0.0 and lever["slack"] == pytest.approx(1.0)


def test_own_mass_counts_the_load_chain():
    h = LH.Hoist("CH-5", [0, 0, 4])
    assert h.chain_mass() == pytest.approx(LH.CHAIN_KG_M[10] * 2 * 3.0)
    assert h.own_mass() == pytest.approx(38.0 + h.chain_mass())


def test_beam_clamps():
    assert LH.clamp_for(2000.0, 150.0)[0] is not None
    cls, why = LH.clamp_for(2000.0, 150.0)
    assert LH.clamp(cls)[1] >= 2.0 and LH.clamp_fits(cls, 150.0) == []
    assert "narrower" in LH.clamp_fits(cls, 10.0)[0] and "wider" in LH.clamp_fits(cls, 900.0)[0]
    cls, why = LH.clamp_for(50_000.0, 150.0)
    assert cls is None and why
    with pytest.raises(ValueError, match="Unknown beam clamp"):
        LH.clamp("BC-99")
    wlls = [r[1] for r in LG.BEAM_CLAMPS]
    assert min(wlls) == 1 and max(wlls) == 10
    assert min(r[2] for r in LG.BEAM_CLAMPS) >= 75 and max(r[3] for r in LG.BEAM_CLAMPS) <= 320


def test_hoist_for():
    assert LH.hoist_for(2460.0) == "CH-3"
    assert LH.hoist_for(2460.0, "lever_hoist") == "LH-3"
    assert LH.hoist_for(25_000.0) is None


def test_unknown_class_and_support():
    with pytest.raises(ValueError):
        LH.Hoist("CH-7", [0, 0, 4])
    with pytest.raises(ValueError, match="Unknown support"):
        LH.Hoist("CH-1", [0, 0, 4], support_kind="rope")


def test_a_hoist_from_a_library_item():
    item = next(i.data for i in LG.catalogue() if i.data.get("class") == "CH-5")
    spec = LH.from_item(item)
    assert spec[0] == "chain_hoist" and spec[1] == pytest.approx(5.0) and spec[2] == 2
    assert spec[1:] == pytest.approx(LH.HOISTS["CH-5"][1:])
    h = LH.Hoist(item["class"], [0, 0, 4], spec=spec)
    assert h.wll == pytest.approx(5000.0) and h.headroom == pytest.approx(0.60)


def test_fixed_tops_share_a_load_by_its_moments():
    """Two hoists' hooks as fixed points (kept ready for tandem): a 2.4 t load with its CoG 0.25 m towards B hangs
    0.90 t on A and 1.50 t on B."""
    a, b = [-1.0, 0.0, 0.0], [1.0, 0.0, 0.0]
    legs = [HG.Leg("A", HG.fixed([-1.0, 0.0, 2.0]), (0, np.array(a)), 2.0),
            HG.Leg("B", HG.fixed([1.0, 0.0, 2.0]), (0, np.array(b)), 2.0)]
    h = HG.solve([HG.Body(2400.0, (0.25, 0.0, -0.3))], legs, hook=(0.0, 0.0, 2.0))
    fa, fb = (h.leg(n).force / lifting.G for n in "AB")
    assert fa == pytest.approx(900.0, rel=0.01) and fb == pytest.approx(1500.0, rel=0.01)
    assert not h.leg("A").at_hook
