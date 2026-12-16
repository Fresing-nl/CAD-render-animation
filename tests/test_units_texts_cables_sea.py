"""Task 0536f: cable, hose, track, drum, sea, vessel-motion and weather texts in the user's units. Metric with the point
choice reads as before (pick: metric texts unchanged); an Imperial and a decimal-comma case per file; sea speeds (the
current, the vessel through the water) in knots with the user's knot symbol (pick 7)."""

import math

import pytest

from fresing_render.core import flex_kinds, paths as P, sea, sea_types, spool as S, tracks as T, units
from fresing_render.core import units_text as ut, vessel_motion as VM, vessel_work as VW, weather

METRIC = units.METRIC_CHOICE
from units_feet import FEET as IMPERIAL  # noqa: E402  (task 0705: written for decimal feet)
COMMA = units.Choice(units.METRIC, decimal=",")
KT = units.Choice(units.METRIC, decimal=".", knot="kt")


@pytest.fixture
def chosen():
    """Sets the screen's choice for the test and puts it back."""
    old = units.current()
    yield units.set_current
    units.set_current(old)


# ---- units_text.old: a text that was in another unit than its kind's Metric standard ---------------------------------

def test_old_keeps_the_old_unit_in_metric_only():
    assert ut.old(10 / 60, "speed", "m_min", 0, choice=METRIC) == "10 m/min"         # a cable's line speed
    assert ut.old(10 / 60, "speed", "m_min", 0, choice=COMMA) == "10 m/min"
    assert ut.old(10 / 60, "speed", "m_min", 0, choice=IMPERIAL) == "0.4 mph"        # his Speed unit
    assert ut.old(2500.0, "distance", "km", 1, choice=METRIC) == "2.5 km"
    assert ut.old(2500.0, "distance", "km", 1, choice=IMPERIAL) == "8202.1 ft"
    own = units.Choice(units.METRIC.copy(units={**units.METRIC_UNITS, "speed": "km_h"}), decimal=".")
    assert ut.old(10 / 60, "speed", "m_min", 0, choice=own) == "0.6 km/h"           # his own unit wins


# ---- sea and sea types (core/sea.py, core/sea_types.py) ------------------------------------------------------------

def test_sea_texts(chosen):
    chosen(METRIC)
    assert sea.warnings(sea_types.spec_of(dict(sea_types.DEFAULTS)), typed_hs=30.0)[0].startswith(
        f"Hs 30.0 m is higher than the highest sea (WMO 9, {sea.HS_MAX:.0f} m)")
    assert sea.steepness_warning(6.0, 4.0).startswith("Hs 6.0 m with Tp 4.0 s")
    assert sea_types.wavelength_words({"tp": 8.0, "sea_depth": 0.0}) == "100 m waves"
    assert sea_types.hs_tp_words("NORTH_SEA").startswith("Hs ") and " m, Tp " in sea_types.hs_tp_words("NORTH_SEA")
    line = sea_types.words({"hs": 2.5, "tp": 8.0})
    assert "Hs 2.5 m, Tp 8 s" in line
    chosen(IMPERIAL)
    assert sea.steepness_warning(6.0, 4.0).startswith("Hs 19.7 ft with Tp 4.0 s")
    assert sea_types.wavelength_words({"tp": 8.0, "sea_depth": 0.0}) == "327.8 ft waves"
    assert "Hs 8.2 ft, Tp 8 s" in sea_types.words({"hs": 2.5, "tp": 8.0})
    chosen(COMMA)
    assert sea.steepness_warning(6.0, 4.0).startswith("Hs 6,0 m with Tp 4.0 s")      # (Tp: seconds, not a kind)


# ---- weather (core/weather.py) ------------------------------------------------------------------------------------

def test_visibility_words(chosen):
    chosen(METRIC)
    assert [weather.visibility_words(m) for m in (200, 2500, 8000, 20000)] == \
        ["fog, 200 m", "mist, 2.5 km", "haze, 8 km", "clear air"]
    chosen(IMPERIAL)
    assert weather.visibility_words(200) == "fog, 656.2 ft"
    chosen(COMMA)
    assert weather.visibility_words(2500) == "mist, 2,5 km"


# ---- the vessel at work and its motion (core/vessel_work.py, core/vessel_motion.py) -----------------------------------

def test_vessel_speeds_in_knots_with_his_symbol(chosen):
    chosen(METRIC)
    assert VW.words(VW.Setting(mode="AHEAD", speed=8.0)) == "Ahead 8 kn"
    assert VW.words(VW.Setting(mode="AHEAD", speed=2.5)) == "Ahead 2.5 kn"
    assert VW.drift_words(0.0, 0.6, 0.0, 0.1) == "a faint trail drifts downstream in the 1.2 kn current"
    assert VW.drift_words(6.0, 0.6, 0.0) == "4.8 kn through the water"
    assert "° to " in VW.drift_words(6.0, 0.0, 0.6) and VW.drift_words(6.0, 0.0, 0.6).endswith(" kn through the water)")
    chosen(IMPERIAL)                                          # knots in both systems (pick 7)
    assert VW.words(VW.Setting(mode="AHEAD", speed=8.0)) == "Ahead 8 kn"
    chosen(KT)
    assert VW.words(VW.Setting(mode="AHEAD", speed=8.0)) == "Ahead 8 kt"
    assert VW.drift_words(6.0, 0.6, 0.0) == "4.8 kt through the water"
    chosen(COMMA)
    assert VW.drift_words(6.0, 0.6, 0.0) == "4,8 kn through the water"


def test_vessel_motion_summary(chosen):
    chosen(METRIC)
    assert VM.summary("CALM", 1.0, 1.25) == "Calm · roll ±1.2°" or VM.summary("CALM", 1.0, 1.25) == "Calm · roll ±1.3°"
    chosen(COMMA)
    assert VM.summary("ROUGH", 1.0, 2.5) == "Rough · roll ±2,5°"


# ---- cables, drums and tracks (core/paths.py, core/spool.py, core/tracks.py, core/flex_kinds.py) --------------------

def test_hose_and_rope_sizes(chosen):
    chosen(METRIC)
    assert flex_kinds.sheave_words(0.0176, 0.1496) == "Ø 17.6 mm rope, sheave D/d 17.0"
    chosen(IMPERIAL)
    assert flex_kinds.sheave_words(0.0176, 0.1496) == "Ø 0.693 in rope, sheave D/d 17.0"
    chosen(COMMA)
    assert flex_kinds.sheave_words(0.0176, 0.1496) == "Ø 17,6 mm rope, sheave D/d 17,0" or \
        flex_kinds.sheave_words(0.0176, 0.1496) == "Ø 17,6 mm rope, sheave D/d 17.0"
    # catalogue sizes keep their names (a name, not a measured value): "DN 12 (1/2 in)", "12 mm"
    assert flex_kinds.HYDRAULIC_SIZES[3].label == "DN 12 (1/2 in)"


def test_drum_checks(chosen):
    def refused(**kw):
        base = dict(kind=S.DRUM, d=0.02, r1=0.2, a_lo=0.0, a_hi=0.5, pitch=0.021, layers=2)
        base.update(kw)
        with pytest.raises(ValueError) as e:
            S._check(S.Spool(**base))
        return str(e.value)
    chosen(METRIC)
    assert "(15.0 mm) is smaller than the rope (20.0 mm)" in refused(pitch=0.015)
    assert "lies 5.0 mm from the axis, less than half the rope (10.0 mm)" in refused(r1=0.005)
    chosen(IMPERIAL)
    assert "(0.591 in) is smaller than the rope (0.787 in)" in refused(pitch=0.015)
    chosen(COMMA)
    assert "(15,0 mm) is smaller than the rope (20,0 mm)" in refused(pitch=0.015)


def test_track_texts(chosen):
    chosen(METRIC)
    assert T._mmu(0.0125) == "12.5 mm"
    chosen(IMPERIAL)
    assert T._mmu(0.0254) == "1.000 in"
    chosen(COMMA)
    assert T._mmu(0.0125) == "12,5 mm"


# ---- the Blender side: messages and panel lines ---------------------------------------------------------------------

def test_hose_and_cable_messages(chosen):
    from fresing_render.blender import flex, kinds, paths, spool, tracks
    chosen(METRIC)
    assert flex._mmu(0.0123) == "12 mm" and flex._mmu(0.0045) == "4.5 mm"
    assert paths._mmu(0.0123) == "12 mm" and spool._mu(4.25) == "4.25 m" and spool._mu(2880.4) == "2880 m"
    assert tracks._mmu(0.0125) == "12 mm" and tracks._mmu(0.0045) == "4.5 mm"

    class Item:
        mbr, diameter, drawn, size_id, cable_kind, kind = 0.2, 0.02, True, "", "NONE", "CABLE"
    words = kinds.mbr_words(Item, "Sheave 1", 0.15, paths._mmu)
    assert words.startswith("bends tighter than its smallest bend (MBR 200 mm) at 'Sheave 1': 150 mm")
    chosen(IMPERIAL)
    assert flex._mmu(0.0254) == "1.000 in" and spool._mu(30.48) == "100.0 ft"
    assert "(MBR 7.874 in)" in kinds.mbr_words(Item, "Sheave 1", 0.15, paths._mmu)
    chosen(COMMA)
    assert spool._mu(4.25) == "4,25 m" and flex._mmu(0.0045) == "4,5 mm"


def test_vessel_motion_words_and_weather(chosen):
    from fresing_render.blender import ops_vessel_motion as ovm, vessel_work as vw
    from mathutils import Vector
    chosen(METRIC)
    assert ovm._where(Vector((1.0, -2.25, 3.0))) == "x 1.0 m, y −2.2 m, z 3.0 m" or \
        ovm._where(Vector((1.0, -2.25, 3.0))) == "x 1.0 m, y −2.3 m, z 3.0 m"
    chosen(IMPERIAL)
    assert ovm._where(Vector((3.048, 0.0, 0.0))) == "x 10.0 ft, y 0.0 ft, z 0.0 ft"
    assert vw is not None
