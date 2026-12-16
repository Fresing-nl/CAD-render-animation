"""Task 0536e (agent A): the lifting core's texts in the user's units – core/lifting.py, lifting_zones.py,
lifting_hoist.py, lifting_hang.py (lifting_gear.py, lifting_library.py and lifting_setup.py keep names / file words; see
the task's report). Metric with the point choice reads as before; an Imperial and a decimal-comma case per file; a check
row's value and limit in one unit."""

import pytest

from fresing_render.core import lifting as L, lifting_hang as H, lifting_hoist as LH, lifting_zones as Z, units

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


def _chart():
    return L.Chart(radius=[3.0, 8.0, 12.5], capacity=[50_000.0, 20_000.0, 9_000.0])


# ---- core/lifting.py ------------------------------------------------------------------------------------------------

def test_lifting_helpers_metric_read_as_before(chosen):
    chosen(METRIC)
    assert L._t(12_345.0) == "12.35 t"
    assert L._t(12_345_000.0) == "12" + units.NBSP + "345.00 t"        # grouped by a no-break space (was a comma)
    assert L._t(1_234_500.0) == "1234.50 t"                           # four digits stay whole
    assert L._ft(10_000.0 * L.G) == "10.00 t (98.1 kN)"
    assert L._pa(250_330.0) == "250.3 kPa"
    assert L.lookup(_chart(), 7.0).reason == "next longer radius 8 m"
    assert L.lookup(_chart(), 20.0).reason == "outside the chart (its longest radius is 12.5 m)"
    r = L.crane_use(5_000.0, 7.0, _chart())
    assert "at 7.00 m: chart 20.00 t (next longer radius 8 m)" in r.message
    r = L.wll_use(2_000.0 * L.G, 4_750.0, item="shackle", angle=63.0)
    assert "The leg is 63.0° from vertical: above 60° it is not rated." in r.notes
    r = L.forklift(1_000.0, 2_500.0, 0.5, 0.6, 0.4)
    assert "at 600 mm: fork rule" in r.message
    assert L._xy(1.0, -0.4) == "(1.00, −0.40) m"


def test_lifting_imperial_and_comma(chosen):
    chosen(IMPERIAL)
    assert L._t(10_000.0) == "22" + units.NBSP + "046 lb"
    assert L._ft(1000.0 * L.G).endswith("kip)")
    assert L._pa(100_000.0) == "14.5 psi"
    assert L.lookup(_chart(), 7.0).reason.endswith(" ft")
    r = L.forklift(1_000.0, 2_500.0, 0.5, 0.6, 0.4)
    assert " in: fork rule" in r.message
    chosen(COMMA)
    assert L._t(12_345.0) == "12,35 t"
    assert L.lookup(_chart(), 13.0).reason == "outside the chart (its longest radius is 12,5 m)"


def test_a_check_row_reads_value_and_limit_in_one_unit(chosen):
    chosen(IMPERIAL)
    r = L.wll_use(2_000.0 * L.G, 4_750.0, item="shackle")
    assert r.message.startswith("Shackle: ") and " lb (" in r.message and "on a WLL of 10" in r.message
    assert r.message.count(" lb") == 2 and " t " not in r.message
    r = L.crane_use(5_000.0, 7.0, _chart())
    assert " lb at " in r.message and " lb (next longer radius 26.2 ft)" in r.message


# ---- core/lifting_hoist.py ------------------------------------------------------------------------------------------

def _h4(chain_out, choice, chosen):
    chosen(choice)
    return {r.check: r for r in LH.Hoist("CH-1", [0, 0, 5], chain_out=chain_out).checks(100)}


def test_hoist_texts(chosen):
    assert "Chain out 1.20 m of 3 m" in _h4(1.2, METRIC, chosen)["H4"].message
    assert "The hook is asked 0.20 m below its lowest place (lift 3 m)" in _h4(3.2, METRIC, chosen)["H4"].message
    assert " kg)" in _h4(1.2, METRIC, chosen)["H2"].message
    assert LH.clamp_fits("BC-1", 10.0)[0] == ("The flange (10 mm) is narrower than the BC-1 takes (75–230 mm): a "
                                              "smaller clamp.")
    m = _h4(1.2, IMPERIAL, chosen)["H4"].message
    assert "Chain out 3.9 ft of 9.8 ft" in m                       # value and limit both in ft
    assert " lb)" in _h4(1.2, IMPERIAL, chosen)["H2"].message
    assert LH.clamp_fits("BC-1", 900.0)[0].startswith("The flange (35.433 in) is wider than the BC-1 takes (2.953–9.055 in)")
    assert "Chain out 1,20 m of 3 m" in _h4(1.2, COMMA, chosen)["H4"].message
    chosen(COMMA)
    assert LH.clamp_for(50_000.0, 150.0)[1] == ["No built-in beam clamp carries 50,00 t."]


# ---- core/lifting_hang.py -------------------------------------------------------------------------------------------

def _short(choice, chosen):
    chosen(choice)
    return H.single(10000.0, (2, 0, -0.5), [(0, 0, 0), (40, 0, 0)], 3.0, (20, 0, 5)).problems[0]


def test_hang_texts(chosen):
    m = _short(METRIC, chosen)
    assert "mm short)" in m and "." not in m.split("(")[1].split(" mm")[0]
    assert " in short)" in _short(IMPERIAL, chosen)
    chosen(METRIC)
    tilted = H.single(10000.0, (2.5, 0, -0.5), [(0, 0, 0), (4, 0, 0)], 3.0, (2, 0, 5)).notes[0]
    assert tilted.startswith("The load hangs tilted by 10.4°: ")
    chosen(COMMA)
    assert H.single(10000.0, (2.5, 0, -0.5), [(0, 0, 0), (4, 0, 0)], 3.0, (2, 0, 5)).notes[0].startswith(
        "The load hangs tilted by 10,4°: ")


# ---- core/lifting_zones.py ------------------------------------------------------------------------------------------

def test_zones_texts(chosen):
    chosen(METRIC)
    assert Z.voltage_line().startswith("OSHA Table A: up to 50 kV 3.05 m · 50–200 kV 4.60 m")
    assert Z.required_words(4.0).startswith("4.00 m, set for this plan")
    r = Z.reach(_chart(), 9_000.0)
    assert r.words == "The chart carries 9.00 t out to 12.5 m; within your 75 % limit out to 8 m."
    chosen(IMPERIAL)
    assert Z.voltage_line().startswith("OSHA Table A: up to 50 kV 10.0 ft · ")
    r = Z.reach(_chart(), 9_000.0)
    assert r.words.startswith("The chart carries 19" + units.NBSP + "842 lb out to 41.0 ft;")
    chosen(COMMA)
    assert Z.required_words(4.0).startswith("4,00 m, set for this plan")
    assert Z.reach(_chart(), 9_000.0).words.startswith("The chart carries 9,00 t out to 12,5 m;")
