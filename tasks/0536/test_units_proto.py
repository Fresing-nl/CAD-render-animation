"""Task 0536: the prototype's checks and timings. Run: python3 -m pytest -q tasks/0536/test_units_proto.py
(add -s to see the timings)."""
import math
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(__file__))
import units_proto as U  # noqa: E402

M = U.Choice("metric")
I = U.Choice("imperial")


def test_show_metric_as_the_app_writes_today():
    assert U.show(12.5, "length", choice=M) == "12 500.0 mm"
    assert U.show(0.0135, "length", choice=M, decimals=1) == "13.5 mm"
    assert U.show(124.0, "distance", choice=M) == "124.00 m"
    assert U.show(12.5, "mass", stored="t", choice=M) == "12.50 t"
    assert U.show(5000.0, "feed", stored="mm/min", choice=M) == "5000 mm/min"


def test_show_imperial():
    assert U.show(0.0254, "length", choice=I) == "1.000 in"
    assert U.show(124.0, "distance", choice=I) == "406.8 ft"
    assert U.show(12.5, "mass", stored="t", choice=I) == "27 558 lb"
    assert U.show(0.6858, "length", unit="ft_in") == "2′ 3″"
    assert U.show(0.6921, "length", unit="ft_in") == "2′ 3 1/4″"
    assert U.show(5000.0, "feed", stored="mm/min", choice=I) == "196.9 in/min"


@pytest.mark.parametrize("text,kind,choice,want", [
    ("300", "length", M, 0.3), ("300", "length", I, 300 * 0.0254), ("1.5 m", "length", I, 1.5),
    ("2 ft 3 in", "length", M, 0.6858), ("2' 3\"", "length", M, 0.6858), ("2′ 3″", "length", M, 0.6858),
    ("2ft3in", "length", M, 0.6858), ("2 ft 3", "length", M, 0.6858), ("3 1/2 in", "length", M, 3.5 * 0.0254),
    ("1/2 in", "length", I, 0.0127), ("1 m 20 cm", "length", M, 1.2), ("2,5", "distance", M, 2.5),
    ("1 500", "length", M, 1.5), ("1 500 mm", "length", M, 1.5), ("−12.5", "length", M, -0.0125),
    ("12.5 t", "mass", I, 12500.0), ("10 sh tn", "mass", M, 9071.847), ("27 558 lb", "mass", M, 12500.03),
    ("45°", "angle", M, math.pi / 4), ("0.5 rad", "angle", M, 0.5), ("10 kn", "speed", M, 5.1444),
    ("50 kips", "force", M, 222411.0), ("120 kPa", "pressure", I, 120000.0), ("17.4 psi", "pressure", M, 119969.0),
])
def test_read(text, kind, choice, want):
    assert U.read(text, kind, choice=choice) == pytest.approx(want, rel=1e-4)


def test_read_into_a_setting_that_stores_mm():
    assert U.read("2 in", "length", stored="mm", choice=M) == pytest.approx(50.8)


@pytest.mark.parametrize("text,why", [
    ("", "Type a number"), ("abc", "not a number"), ("12 kg", "not a unit of sizes"), ("2,5,3", "not a number"),
])
def test_read_refuses_with_a_plain_reason(text, why):
    with pytest.raises(U.ReadError, match=why):
        U.read(text, "length", choice=M)


def test_round_trip_every_unit():
    for kind, units in U.KINDS.items():
        for key, u in units.items():
            for v in (0.001, 0.75, 12.5, 980.0):
                si = v * u.factor + u.offset if key != "ft_in" else v
                text = U.show(si, kind, unit=key, decimals=6)
                back = U.read(text.replace("ft+in", ""), kind, choice=U.Choice(units={kind: key}))
                tol = (U.IN / 32) if key == "ft_in" else abs(si) * 1e-5 + 1e-9
                assert abs(back - si) <= tol, (kind, key, v, text, back)


def test_system_reads_custom_after_one_change():
    c = U.Choice("imperial")
    assert c.system == "imperial"
    c.units["distance"] = "m"
    assert c.system == "custom"
    assert U.Choice("metric").system == "metric"


def test_speed_is_far_below_a_redraw():
    n = 20000
    t = time.perf_counter()
    for i in range(n):
        U.show(i * 0.001, "length", choice=M)
    show_us = (time.perf_counter() - t) / n * 1e6
    t = time.perf_counter()
    for _ in range(n // 10):
        U.read("2 ft 3 1/4 in", "length", choice=M)
    read_us = (time.perf_counter() - t) / (n // 10) * 1e6
    print(f"\nshow: {show_us:.1f} µs a value, read: {read_us:.1f} µs a text")
    assert show_us < 50 and read_us < 200
