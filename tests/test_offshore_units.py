"""Task 0531 (owner's pick O1): offshore numbers in offshore units – the one units table (core/offshore_units.py) and
the sea state's name with Hs and period (core/sea.py). Pure Python."""

import pytest

from fresing_render.core import offshore_units as U
from fresing_render.core import sea


def test_every_offshore_kind_has_its_unit():
    assert {k: U.unit(k) for k in ("depth", "layback", "length", "bend", "hs", "tp")} == {
        "depth": "m", "layback": "m", "length": "m", "bend": "m", "hs": "m", "tp": "s"}


# Task 0551h (review 0551, 0531 #2): every factor of today's table is 1.0, so a round trip passed with any (or no)
# factor. These are real ones – the tables the units study 0536's helper will bring (metres -> feet, kN -> kip-force,
# kg/m -> lb/ft, a stored mm -> inches).
REAL = {"depth": ("ft", 3.280839895, 0), "layback": ("ft", 3.280839895, 0), "length": ("ft", 3.280839895, 0),
        "bend": ("ft", 3.280839895, 1), "hs": ("ft", 3.280839895, 1), "tp": ("s", 1.0, 0),
        "tension": ("kip", 0.2248089431, 2), "weight": ("lb/ft", 0.6719689751, 1)}


@pytest.fixture()
def real_factors(monkeypatch):
    monkeypatch.setattr(U, "KINDS", dict(REAL))
    return REAL


@pytest.mark.parametrize("kind", sorted(REAL))
def test_shown_and_stored_round_trip(kind, real_factors):
    f = real_factors[kind][1]
    for v in (0.0, 0.5, 15.0, 123.456):
        assert U.shown(kind, v) == pytest.approx(v * f)           # the factor is really applied
        assert U.stored(kind, U.shown(kind, v)) == pytest.approx(v)
        assert U.shown(kind, U.stored(kind, v)) == pytest.approx(v)
    if f != 1.0:
        assert U.shown(kind, 1.0) != 1.0


def test_texts_and_labels_follow_the_unit(real_factors):
    assert U.show("depth", 15.0) == "49 ft"                       # 49.2 ft at 0 decimals
    assert U.show("tension", 100.0) == "22.48 kip"
    assert U.label("Min. bend", "bend") == "Min. bend (ft)"
    assert U.span("hs", 2.5, 4.0) == "8.2–13.12 ft"


def test_texts():
    assert U.show("depth", 15.0) == "15 m"
    assert U.show("bend", 1.2) == "1.2 m"
    assert U.show("bend", 0.5004) == "0.5 m"
    assert U.show("tp", 8.1) == "8 s"
    assert U.show("layback", float("nan")) == "– m"
    assert U.span("hs", 2.5, 4.0) == "2.5–4 m"
    assert U.span("hs", 0.5, 1.25) == "0.5–1.25 m"
    assert U.label("Water depth", "depth") == "Water depth (m)"


def test_the_owners_example():
    assert sea.sea_state_words(5) == "Rough – Hs 2.5–4 m, Tp 8 s"


@pytest.mark.parametrize("code", range(10))
def test_every_sea_state_says_hs_and_its_name(code):
    words = sea.sea_state_words(code)
    name = sea.WMO[code][0]
    assert words.startswith(name + " – Hs ")
    if code > 0:
        assert ", Tp " in words and words.endswith(" s")


def test_the_periods_grow_with_the_sea_state():
    tps = [sea.from_sea_state(c)[1] for c in range(1, 10)]
    assert tps == sorted(tps)


def test_out_of_range_codes_are_held():
    assert sea.sea_state_words(-3) == sea.sea_state_words(0)
    assert sea.sea_state_words(42) == sea.sea_state_words(9)
    assert "over 14 m" in sea.sea_state_words(9)


def test_hs_tp_words():
    assert sea.hs_tp_words(3.24, 8.1) == "Hs 3.2 m, Tp 8 s"
