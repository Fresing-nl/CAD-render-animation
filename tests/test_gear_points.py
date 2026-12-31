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


# ---------------------------------------------------------------------------------------------------------------------
# task 0604c: slings round a part – which end a click goes to, the refusals, the letters

def _mixed():
    """A crane hook, a master link, a sling round a part and a chain leg to a lift point (lift points and round parts
    in one set)."""
    g = LS.round_part_set(2, "round_sling")
    leg = [n["id"] for n in g.nodes if n["kind"] == "round_sling"][1]       # B's sling now ends at a lift point
    b = GP.round_parts(g)[1]
    g.remove(b)
    lp = g.add("lift_point", name="1")
    g.link(leg, lp)
    assert {n["kind"] for n in g.ends()} == {"lift_point", "round_part"}
    return g


def test_a_click_goes_to_the_first_round_part_without_a_spot_then_the_next():
    g = LS.round_part_set(2, "round_sling")
    a, b = GP.round_parts(g)
    assert GP.letter_of(g, a) == "A" and GP.letter_of(g, b) == "B" and GP.letter_of(g, "nope") == ""
    assert GP.target(g, None, {}, {}) == (a, "")
    assert GP.target(g, None, {}, {a: 0}) == (b, "")
    nid, why = GP.target(g, None, {}, {a: 0, b: 1})
    assert nid is None and why == GP.full_wraps(2) and "2 slings round a part" in why


def test_a_selected_round_part_takes_the_click_even_when_it_has_its_spot():
    g = LS.round_part_set(2, "round_sling")
    a, b = GP.round_parts(g)
    assert GP.target(g, a, {}, {a: 0, b: 1}) == (a, "")          # a click moves A's spot
    assert GP.target(g, b, {}, {}) == (b, "")


def test_a_set_of_lift_points_is_as_before():
    g = LS.template("2 legs")
    ids = GP.numbered(g)
    assert GP.round_parts(g) == [] and GP.refusal(g) == ""
    assert GP.target(g, None, {}, None) == (ids[0], "")
    assert GP.target(g, None, {ids[0]: 0, ids[1]: 1}, {}) == (None, GP.full(2))


def test_in_a_set_of_both_the_face_says_whose_the_click_is():
    """Task 0656a: the selected node, else a hole goes to the next lift point, any other face to the next sling."""
    g = _mixed()
    assert GP.refusal(g) == ""
    [p], [r] = GP.numbered(g), GP.round_parts(g)
    assert GP.target(g, None, {}, {}, hole=True) == (p, "")
    assert GP.target(g, None, {}, {}, hole=False) == (r, "")
    assert GP.target(g, r, {}, {}, hole=True) == (r, "")           # selected wins
    assert GP.target(g, None, {p: 0}, {}, hole=True) == (r, "")    # its own kind is full: the other
    assert GP.target(g, None, {}, {r: 0}, hole=False) == (p, "")
    nid, why = GP.target(g, None, {p: 0}, {r: 0}, hole=True)
    assert nid is None and why == GP.full_both(1, 1)


def test_a_pins_hole_is_no_pipes_bore():
    assert GP.pin_hole(0.022, 0.016) and GP.pin_hole(0.075, 0.060)
    assert not GP.pin_hole(0.57, 3.0) and not GP.pin_hole(0.10, 2.0 * GP.PIN_PLATE)


def test_round_parts_under_a_spreader_are_allowed():
    """Task 0655b (turned round from 0604c): a round part under a spreader takes its click like any other."""
    g = LS.round_part_set(1, "round_sling")
    hook = next(n["id"] for n in g.nodes if n["kind"] == "crane_hook")
    leg = next(n["id"] for n in g.nodes if n["kind"] == "round_sling")
    sp = g.add("spreader", wll=5.0, mass=200.0, bottom=[[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    g.links = [k for k in g.links if not (k["from"] == hook and k["to"] == leg)]
    g._ver += 1
    g.link(hook, sp)
    g.link(sp, leg, 0)
    assert GP.refusal(g) == ""
    assert not hasattr(GP, "UNDER_SPREADER")
    end = GP.round_parts(g)[0]
    assert GP.target(g, None, {}, {})[0] == end
    assert GP.refusal(LS.template("beam 2 round part")) == ""


def test_the_words_of_a_picked_spot():
    assert GP.picked_words("A", "PIPE", "choke") == "Sling A: round PIPE, choke – Put on the load to see it"
    assert GP.NO_SECTION == "The cut through the part is not closed here – click on its body"
    assert GP.NOT_PART.startswith("Not the load – ")
