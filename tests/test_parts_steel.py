"""Task 0859d: the steel of the parts library – sections, their weights, cut ends, plates and what is typed for them."""
import math

import numpy as np
import pytest

from fresing_render.core.parts import get
from fresing_render.core.parts.shapes import mesh_of, volume

RHO = 7.85e-6                                                            # kg / mm³


def weight(kind, **s):
    """kg per metre of a section."""
    k = get(kind)
    s = k.settle({**k.start, **s, "length": 1000}).s
    return sum(volume(mesh_of(p)) for ps in k.parts(s).values() for _l, p in ps.values()) * RHO


# the weights in the lists (EN 10279, EN 10056-1, EN 10210-2 / 10219-2, EN 10058): what the shapes were NOT made from
@pytest.mark.parametrize("kind, s, kg", [
    ("channel", {"size": 80}, 8.64), ("channel", {"size": 200}, 25.3), ("channel", {"size": 300}, 46.2), ("channel", {"size": 400}, 71.8),
    ("angle", {"a": 50, "t": 5}, 3.77), ("angle", {"a": 100, "t": 10}, 15.0), ("angle", {"a": 200, "t": 20}, 59.9),
    ("tube", {"h": 100, "b": 100, "t": 5}, 14.7), ("tube", {"h": 200, "b": 100, "t": 8}, 34.8), ("round_tube", {"d": 60.3, "t": 4}, 5.55),
    ("round_tube", {"d": 168.3, "t": 6.3}, 25.2), ("flat", {"b": 100, "t": 10}, 7.85)])
def test_a_section_weighs_what_the_lists_say(kind, s, kg):
    assert weight(kind, **s) == pytest.approx(kg, rel=0.025)


@pytest.mark.parametrize("kind, text, want", [
    ("tube", "50 x 50 x 1500", {"h": 50, "b": 50, "length": 1500}), ("tube", "60 x 1500", {"h": 60, "b": 60, "length": 1500}),
    ("tube", "80 x 40 x 4", {"h": 80, "b": 40, "t": 4, "length": 2000}), ("round_tube", "42.4 x 1500", {"d": 42.4, "length": 1500}),
    ("angle", "50 x 50 x 1500", {"a": 50, "length": 1500}), ("angle", "L 50 x 5 x 1,5 m", {"a": 50, "t": 5, "length": 1500}),
    ("flat", "100 x 1500", {"b": 100, "length": 1500}), ("channel", "UPN 200 x 1500", {"size": 200, "length": 1500})])
def test_a_long_number_is_the_length(kind, text, want):
    k = get(kind)
    s = k.read(text, k.start).s
    assert {key: s[key] for key in want} == want


@pytest.mark.parametrize("kind", ["angle", "channel", "flat", "tube"])
def test_a_cut_end_makes_the_upper_side_shorter(kind):
    k = get(kind)
    s = k.settle({**k.start, "length": 1000, "cut1": 45, "cut2": 30}).s
    v = np.concatenate([mesh_of(p).v for ps in k.parts(s).values() for _l, p in ps.values()])
    h = k.height(s)
    low, up = v[v[:, 1] < v[:, 1].min() + 1e-6], v[v[:, 1] > v[:, 1].max() - 1e-6]
    assert np.ptp(low[:, 2]) == pytest.approx(1000, abs=1e-6)
    assert np.ptp(up[:, 2]) == pytest.approx(1000 - h - h * math.tan(math.radians(30)), abs=1e-6)


def test_a_cut_that_leaves_nothing_is_not_made():
    k = get("tube")
    t = k.settle({**k.start, "length": 20, "cut1": 45, "cut2": 45})
    assert t.s["length"] >= 200 and "Length" in t.note


@pytest.mark.parametrize("n", range(1, 5))
def test_a_plate_has_its_holes(n):
    k = get("plate")
    s = k.read(f"400 x 300 x 15, {n} x 2 x M16", k.start).s
    (_look, p), = k.parts(s)[""].values()
    full = s["l"] * s["w"] * s["t"]
    holes = (full - volume(mesh_of(p))) / (math.pi * s["hole"] ** 2 / 4 * s["t"])
    assert (s["nx"], s["ny"]) == (n, 2) and holes == pytest.approx(2 * n, rel=0.05)
