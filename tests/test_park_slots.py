"""Task 0895a: places for vehicles as data (``core/park_slots.py``), and the four examples of ``tests/park_sites.py``."""

import json
import math

import numpy as np
import park_sites as S
import pytest

from fresing_render.core import park_slots as P

SITES = {"truck": S.truck_yard, "park": S.car_park, "garage": S.garage, "ship": S.ship}


@pytest.mark.parametrize("name", SITES)
def test_an_example_is_sound_and_survives_json(name):
    site = SITES[name]()
    assert site.check() == []
    data = json.loads(json.dumps(site.to_data()))
    data["a word of a newer app"] = 1
    data["slots"][0]["colour"] = "red"
    assert P.site_from(data) == site


def test_a_deck_carries_its_places_lanes_and_things():
    site = S.transporter()
    d = site.deck("trailer's upper deck")
    down = {**site.states(), d.id: "down"}
    flat, tilted = site.place("4 above", site.states()), site.place("4 above", down)
    assert flat[2] == pytest.approx(2.45) and flat[4] == 0
    far = d.hinge[0] - flat[0]
    assert tilted[4] == pytest.approx(d.states["down"].tilt)
    assert tilted[2] == pytest.approx(2.45 - far * math.sin(tilted[4])) and tilted[0] == pytest.approx(d.hinge[0] - far * math.cos(tilted[4]))
    top = site.points(site.lane("trailer above"), down)
    assert abs(top[0, 2] - 0.60) < P.JOINS                        # its low end meets the ramps


def test_moved_and_turned_as_a_whole():
    site = S.transporter()
    turned = site.moved(10, -4, math.radians(90), 0.5)
    assert turned.check() == []
    for st in ("road", "down"):
        k = {"trailer's upper deck": st}
        for q in site.slots:
            x, y, z, h, p = site.place(q.id, k)
            got = turned.place(q.id, k)
            assert np.allclose(got, (10 - y, -4 + x, z + 0.5, h + math.pi / 2, p))


def test_two_trucks_in_one_yard():
    both = P.join(P.yard(90, 40), S.transporter(), S.transporter().moved(0, 8))
    assert both.check() == [] and len(both.slots) == 16 and len({q.id for q in both.slots}) == 16


def test_a_vehicle_stands_in_its_place_either_way():
    site, v = S.garage(), P.vehicle("Van", "car", "Van")
    x, y, _z, h, _p = site.place("garage")
    for back in (False, True):
        X, Y, _Z, H, _P = site.stand("garage", v, back)
        assert math.hypot(X + v.middle * math.cos(H) - x, Y + v.middle * math.sin(H) - y) < 1e-9
        assert math.cos(H - h) == pytest.approx(-1.0 if back else 1.0)


def test_what_does_not_fit_is_said():
    q = P.Slot("A", (0, 0, 0), length=4.0, width=1.7, height=1.4, weight=1000)
    assert P.fits(q, P.vehicle("x", "car", "Car")) != ""
    said = P.fits(q, P.vehicle("x", "car", "Car"))
    assert "too long" in said and "too wide" in said and "too high" in said and "kg too heavy" in said
    assert P.fits(P.Slot("A", (0, 0, 0)), P.vehicle("x", "car", "Car")) == ""


def test_rows_of_bays_lie_side_by_side_beside_the_lane():
    for angle in (90, 60, 45):
        for side in ("left", "right"):
            row = P.bays("A", (0, 0), 0.0, 4, math.radians(angle), 5.0, 2.5, side=side)
            for a, b in zip(row, row[1:]):
                d = np.subtract(b.at, a.at)[:2]
                across = abs(-math.sin(a.heading) * d[0] + math.cos(a.heading) * d[1])
                assert across == pytest.approx(2.5)
            up = 1 if side == "left" else -1
            low = min(up * (q.at[1] + s * 2.5 * math.sin(q.heading) + t * 1.25 * math.cos(q.heading)) for q in row for s in (-1, 1) for t in (-1, 1))
            assert low == pytest.approx(0, abs=1e-9)
    kerb = P.bays("K", (0, 0), 0.0, 3, 0.0, 6.0, 2.0)
    assert [q.at[0] for q in kerb] == [3, 9, 15] and all(q.heading == 0 for q in kerb)


def test_what_is_wrong_with_a_site_is_said():
    good = S.transporter()
    s = good.slots[0]
    for bad, word in ((P.replace(s, lane="nowhere"), "lane"), (P.replace(s, on="nowhere"), "deck"), (P.replace(s, needs={"ramps": "sideways"}), "ramps"),
                      (P.replace(s, after=("nobody",)), "nobody"), (P.replace(s, at=(-1.15, 0.5, 2.5)), "middle of its lane"),
                      (P.replace(s, heading=1.0), "does not point")):
        out = P.replace(good, slots=(bad, *good.slots[1:])).check()
        assert out and word in out[0] and out[0].endswith("."), out


@pytest.mark.parametrize("make", [
    lambda: P.Slot("A", (0, 0, float("nan"))), lambda: P.Slot("A", (0, 0, 0), length=-1), lambda: P.Slot("A", (0, 0, 0), enter="sideways"),
    lambda: P.Slot("A", (0, 0, 0), stand="somewhere"), lambda: P.Lane("L", [(0, 0, 0)]), lambda: P.Lane("L", [(0, 0, 0), (0, 0, 1)]),
    lambda: P.Block("B", ((0, 0), (1, 0), (1, 1)), 2, 1), lambda: P.Floor("F", ((0, 0), (1, 0))), lambda: P.Deck("D", {"up": P.At()}),
    lambda: P.Deck("D", now="up"), lambda: P.vehicle("x", "car", "Car", height=-1), lambda: P.bays("A", (0, 0), 0, 2, side="top")])
def test_nonsense_is_refused_in_a_sentence(make):
    with pytest.raises(ValueError) as e:
        make()
    assert str(e.value).endswith(".") and " " in str(e.value)
