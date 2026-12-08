"""The Lifting gear window's lifting points in plain Python (task 0546, ``core/gear_points.py``): a round hole's centre,
axis, Ø and plate from its face; the lift points numbered as the canvas lays them out; which node a click goes to;
the swap that puts each end on its picked point; a set read as today's Rigging gear."""
from types import SimpleNamespace

import numpy as np
import pytest

from fresing_render.core import gear_points as GP
from fresing_render.core import lifting_set as LS


def _ring(centre, axis, r, plate, n=24):
    """The points of a round face: two circles ``plate`` apart along ``axis`` round ``centre``."""
    c = np.asarray(centre, float)
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    u = np.cross(a, [0.0, 0.0, 1.0] if abs(a[2]) < 0.9 else [1.0, 0.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    out = []
    for s in (-plate / 2, plate / 2):
        for t in np.linspace(0, 2 * np.pi, n, endpoint=False):
            out.append(c + a * s + r * (np.cos(t) * u + np.sin(t) * v))
    return np.array(out)


def test_a_round_hole_gives_its_middle_axis_diameter_and_plate():
    centre, axis = (1.8, 0.9, 0.27), (0.0, 1.0, 0.0)
    P = _ring(centre, axis, 0.018, 0.012)
    # the axis line passes anywhere along the hole: the middle is still the plate's middle
    c, d, hole, plate = GP.round_hole(P, (1.8, 0.5, 0.27), (0.0, -3.0, 0.0), 36.0)
    assert np.allclose(c, centre, atol=1e-9)
    assert np.allclose(abs(d @ np.array(axis)), 1.0)
    assert hole == pytest.approx(0.036) and plate == pytest.approx(0.012)


def test_a_round_hole_refuses_an_axis_of_no_length():
    with pytest.raises(ValueError, match="Not a round hole"):
        GP.round_hole(_ring((0, 0, 0), (0, 0, 1), 0.01, 0.01), (0, 0, 0), (0, 0, 0), 20)


def test_the_lift_points_are_numbered_left_to_right_and_a_click_goes_to_the_next_free_one():
    g = LS.template("4 legs")
    ids = GP.numbered(g)
    assert len(ids) == 4 and len(set(ids)) == 4
    assert [GP.number_of(g, i) for i in ids] == [1, 2, 3, 4]
    assert GP.number_of(g, "nothing") == 0
    assert GP.target(g, None, {}) == (ids[0], "")
    assert GP.target(g, None, {ids[0]: 0, ids[1]: 1}) == (ids[2], "")
    # the selected lift point takes the click, even one that has a point (it moves)
    assert GP.target(g, ids[3], {i: 0 for i in ids}) == (ids[3], "")
    # every point picked and none selected: refused in words
    nid, why = GP.target(g, "not a lift point", {i: 0 for i in ids})
    assert nid is None and why == GP.full(4) and "4 lift points" in why
    assert GP.target(LS.Graph(), None, {}) == (None, GP.NO_SET)


def test_eye_bolts_are_known_by_their_name_in_three_languages():
    for name in ("EYE BOLT M20", "Ringschraube M16", "oogbout M12", "DIN 580 eyebolt"):
        assert GP.is_eye_bolt(name)
    assert not GP.is_eye_bolt("PADEYE 1")


def test_the_swap_puts_every_end_on_its_picked_point():
    ends = ["e1", "e2", "e3"]
    picked = {"e1": SimpleNamespace(name="B"), "e3": SimpleNamespace(name="A")}
    assert GP.swap_for(ends, picked, None) == {"e1": "B", "e3": "A"}
    assert GP.same_hole((0, 0, 0), (0.001, 0, 0)) and not GP.same_hole((0, 0, 0), (0.01, 0, 0))


@pytest.mark.parametrize("card", ["1 leg", "2 legs", "4 legs", "spreader", "hoist", "frame on 2 legs"])
def test_every_card_reads_as_rigging_gear(card):
    g = LS.template(card)
    sling, shackle, spreader = GP.as_gear(g)
    assert sling.wll and sling.wll > 0 and sling.length > 0
    assert 1 <= sling.legs <= 4 and sling.legs == min(4, len(GP.numbered(g)))
    assert (spreader is not None) == any(n.get("kind") == "spreader" for n in LS.flatten(g).nodes)
    if shackle is not None:
        assert shackle.pin > 0 and shackle.inside_length > shackle.pin
