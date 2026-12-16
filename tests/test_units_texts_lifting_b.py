"""Task 0536e (agent B's files): lifting texts in the user's units – own gear, slings round a part, multi-crane lifts,
the lift's path, the crane's reach, rigging sets, shackles on padeyes. Metric with the point choice reads as before;
an Imperial and a decimal-comma case per file; a check row's value and limit in the same unit."""

import types

import pytest

from fresing_render.core import lifting_multi as MM
from fresing_render.core import lifting_own as LO
from fresing_render.core import lifting_path as LP
from fresing_render.core import lifting_reach as LR
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_snap as SN
from fresing_render.core import lifting_wrap as LW
from fresing_render.core import units

METRIC = units.METRIC_CHOICE
from units_feet import FEET as IMPERIAL  # noqa: E402  (task 0705: written for decimal feet)
COMMA = units.Choice(units.METRIC, decimal=",")


@pytest.fixture
def chosen():
    """Sets the screen's choice for the test and puts it back."""
    old = units.current()

    def use(choice):
        units.set_current(choice)
    yield use
    units.set_current(old)


# ---- lifting_own ----------------------------------------------------------------------------------------------------

def _fit():
    return [c.words for c in LO.shackle_fit(0.025, 0.02, 0.0254, 0.019)]


def test_own_metric(chosen):
    chosen(METRIC)
    assert LO.angle_words(37.5) == "37.5° from the plumb (52.5° from the level)"
    assert LO.tonnes(2.5) == "2.5 t" and LO.tonnes(4.75) == "4.75 t" and LO.tonnes(150) == "150 t"
    assert _fit() == ["The Ø25.4 mm shackle pin does not fit the Ø25.0 mm hole.",
                      "The shackle's 19 mm opening does not go over the 20 mm plate."]
    assert LO._mm(0.025) == "25 mm"


def test_own_imperial_and_comma(chosen):
    chosen(IMPERIAL)
    assert LO.tonnes(2.5) == "5512 lb"
    assert _fit()[0] == "The Ø1.000 in shackle pin does not fit the Ø0.984 in hole."
    assert LO.angle_words(37.5) == "37.5° from the plumb (52.5° from the level)"
    chosen(COMMA)
    assert LO.tonnes(2.5) == "2,5 t"
    assert LO.angle_words(37.5) == "37,5° from the plumb (52,5° from the level)"
    assert _fit()[0] == "The Ø25,4 mm shackle pin does not fit the Ø25,0 mm hole."


# ---- lifting_wrap ---------------------------------------------------------------------------------------------------

def _choke():
    return LW.rate_wrap(LW.round_sling(2.0, 3.0), "choke", choke_angle=90, carried=5000)


def test_wrap_metric(chosen):
    chosen(METRIC)
    r = _choke()
    assert r.words == "choke 0.8 × 2 t; choke angle 90° → 87% = 1.39 t"
    assert r.checks[-1][1] == "The sling carries 5.00 t: more than its rating in this hitch (1.39 t)."
    assert LW.rate_wrap(LW.round_sling(2.0, 3.0), "basket", betas=(30.0,)).words == \
        "basket 1.4 × 2 t (legs up to 30°) = 2.80 t"


def test_wrap_imperial_and_comma(chosen):
    chosen(IMPERIAL)
    r = _choke()
    assert r.checks[-1][1] == f"The sling carries 11{units.NBSP}023 lb: more than its rating in this hitch (3069 lb)."
    chosen(COMMA)
    assert _choke().checks[-1][1] == "The sling carries 5,00 t: more than its rating in this hitch (1,39 t)."


# ---- lifting_multi --------------------------------------------------------------------------------------------------

def _apart_row():
    lift = types.SimpleNamespace(limits=types.SimpleNamespace(crane=0.9), apart_m=3.0, apart_by="")
    return MM.Lift.apart_row(lift, types.SimpleNamespace(m=2.5, between="West and East"))


def test_multi_metric(chosen):
    chosen(METRIC)
    assert MM._deg(12.34) == "12.3°"
    assert MM.plumb_shares(10, (0.5, 0.3), [(0, 0), (2, 0)])[1].endswith("(now 0.30 m beside it).")
    row = _apart_row()
    assert (row.value, row.limit) == ("2.50 m", "3.00 m needed")
    assert row.words == "West and East are 2.50 m apart (centre lines) – red: 3.00 m needed."


def test_multi_imperial_row_value_and_limit_in_one_unit(chosen):
    chosen(IMPERIAL)
    row = _apart_row()
    assert (row.value, row.limit) == ("8.2 ft", "9.8 ft needed")
    assert MM.plumb_shares(10, (0.5, 0.3), [(0, 0), (2, 0)])[1].endswith("(now 1.0 ft beside it).")
    chosen(COMMA)
    assert _apart_row().value == "2,50 m" and MM._deg(12.34) == "12,3°"


# ---- lifting_path ---------------------------------------------------------------------------------------------------

def test_path_metric(chosen):
    chosen(METRIC)
    assert LP._t(2500) == "2.50 t" and LP._t(150000) == "150.0 t"
    assert LP._kpa(250000) == "250 kPa"
    assert LP._xy_m(1.234, 2.5) == "(1.23, 2.50) m"
    assert LP._signed_m(0.25) == "+0.25 m"


def test_path_imperial_and_comma(chosen):
    chosen(IMPERIAL)
    assert LP._t(2500) == "5512 lb" and LP._kpa(250000) == "36.3 psi"
    assert LP._xy_m(1.234, -2.5) == "(4.0, −8.2) ft"
    chosen(COMMA)
    assert LP._t(2500) == "2,50 t"
    assert LP._xy_m(1.234, -2.5) == "(1,23; −2,50) m"          # the comma is the decimal sign: "; " between
    assert LP._signed_m(-0.25) == "−0,25 m"


# ---- lifting_reach --------------------------------------------------------------------------------------------------

def test_reach_texts(chosen):
    chosen(METRIC)
    assert LR._shown("counterweight", 20000) == "20 t" and LR._shown("outriggers", 7.2) == "7.2 m"
    chosen(IMPERIAL)
    assert LR._shown("counterweight", 20000) == f"44{units.NBSP}092 lb" and LR._shown("outriggers", 7.2) == "23.6 ft"
    chosen(COMMA)
    assert LR._shown("outriggers", 7.2) == "7,2 m"


# ---- lifting_set ----------------------------------------------------------------------------------------------------

def test_set_rating_words(chosen):
    chosen(METRIC)
    assert LS.rate(LS.template("2 legs"), 30).words == "Rating 4.41 t: 1.4 × 3.15 t (2 legs up to 30°, uniform load method)."
    chosen(IMPERIAL)
    assert LS.rate(LS.template("2 legs"), 30).words.startswith("Rating 9722 lb: 1.4 × 6945 lb (")
    chosen(COMMA)
    assert LS.rate(LS.template("2 legs"), 30).words.startswith("Rating 4,41 t: 1.4 × 3,15 t (")


# ---- lifting_snap ---------------------------------------------------------------------------------------------------

def _snap():
    p = SN.LiftPoint("A", (0, 0, 0), (1, 0, 0), 0.020, 0.030)
    return SN.fit_words(p, SN.Shackle.of_wll(4.75))[0][1]


def test_snap_fit_words(chosen):
    chosen(METRIC)
    assert _snap() == "A: the pin (21 mm) does not go through the hole (20 mm) – a smaller shackle, or a bigger hole."
    chosen(IMPERIAL)
    assert _snap().startswith("A: the pin (0.843 in) does not go through the hole (0.787 in)")
    chosen(COMMA)
    assert _snap().startswith("A: the pin (21 mm)")
