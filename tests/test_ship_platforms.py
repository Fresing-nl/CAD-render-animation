"""The platforms on pontoons (task 0890c): the same things on board at every length, high or sunk to work; every piece in its own room; the hole through the deck open from the sky to the sea."""
import collections

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F, ship_space
from fresing_render.core.vehicles import kit

HAS = {"crane_platform": {"semi_house": 1, "bow_helideck": 1, "boat_row": 2, "post_crane": 1, "rigging": 1, "thrusters": 1},
       "drill_platform": {"semi_house": 1, "bow_helideck": 1, "boat_row": 2, "post_crane": 2, "drill": 1, "burner": 2, "thrusters": 1},
       "living_platform": {"semi_house": 1, "bow_helideck": 1, "boat_row": 2, "post_crane": 2, "platform_gangway": 1, "rigging": 1, "supplies": 1, "thrusters": 1}}
MINE = {"semi_house", "bow_helideck", "boat_row", "post_crane", "rigging", "offshore_crane", "drill", "burner", "platform_gangway", "supplies"}


def _new(design, **kw):
    return B.new("platform", design=design, **kw)


def _lay(design, **kw):
    return F.FRAME.layout(_new(design, **kw))


def _count(L):
    return collections.Counter(p.module.id for p in L.puts)


@pytest.mark.parametrize("design", HAS)
def test_the_same_things_on_board_at_every_length_high_and_at_work(design):
    """What does not fit is left out without a word: a crane that is there when she sails and gone when she works."""
    lo, hi, _usual = F._TYPES[design].length
    for length in np.linspace(lo, hi, 12).round(1):
        two = [_lay(design, length=float(length), afloat=a) for a in ("sails", "works")]
        for L in two:
            assert not L.clashes, (length, [c.text for c in L.clashes])
            n = _count(L)
            assert {k: n[k] for k in HAS[design]} == HAS[design], (length, dict(n))
        assert _count(two[0]) == _count(two[1]), length


def test_the_crane_vessel_has_two_great_cranes_from_130_m():
    for length in (130, 160, 201.6, 225):
        assert _count(_lay("crane_platform", length=length))["offshore_crane"] == 2, length


@pytest.mark.parametrize("design", HAS)
def test_sunk_to_work_she_floats_deeper_and_steady(design):
    high, low = _lay(design), _lay(design, afloat="works")
    assert low.draught > 1.6 * high.draught
    n = low.form.n
    assert high.draught < n.high + 3 < low.draught                      # her pontoons near the surface, then deep under it
    assert low.form.low - low.draught > 4                               # and air between the waves and the box
    for L in (high, low):
        assert L.gm > 1.0


def test_a_draught_chosen_by_hand_goes_when_she_is_sunk_or_raised():
    sp = B.change(_new("crane_platform"), draught=15.0)
    assert F.FRAME.layout(sp).draught == pytest.approx(15.0)
    assert F.FRAME.layout(B.change(sp, afloat="works")).draught == pytest.approx(_lay("crane_platform", afloat="works").draught)


@pytest.mark.parametrize("design,length,own", [("crane_platform", 201.6, {}), ("crane_platform", 137, {"afloat": "works"}), ("drill_platform", 112, {"afloat": "works"}), ("drill_platform", 92, {}), ("living_platform", 106, {"afloat": "works"}), ("living_platform", 92, {}), ("living_platform", 125, {})])
def test_every_piece_stays_in_its_room(design, length, own):
    seen = set()
    for p in _lay(design, length=length, **own).puts:
        if p.module.id not in MINE or (p.module.id, p.turn) in seen:
            continue
        seen.add((p.module.id, p.turn))
        with kit.at_level("near"):
            parts = p.module.make(p.v.at("near", False)).parts
        for q in parts:
            V = q.V if p.module.id != "drill" else q.V[q.V[:, 2] > -.12]   # (its pipe goes down through the hole to the sea)
            if not len(V):
                continue
            out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .12 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
            assert out.max() < .5, (p.module.id, q.name, round(float(out.max()), 2))


@pytest.mark.parametrize("design,own", [("crane_platform", {}), ("crane_platform", {"afloat": "works"}), ("drill_platform", {"afloat": "works"}), ("living_platform", {})])
def test_at_normal_nothing_large_is_thinned(design, own):
    sp = _new(design, **own)
    drawn = 0
    for p in F.FRAME.layout(sp).pieces():
        with kit.at_level("near"):
            n = kit.triangles(p.module.make(p.v.at("near", False)).parts)
        drawn += n
        assert n <= 1.01 * F.may(p, "near"), (p.module.id, n, F.may(p, "near"))
    assert drawn <= F.WHOLE[1]
    kept = kit.triangles(F.make(sp, "near").parts)
    assert abs(kept - drawn) < 200, (kept, drawn)


def test_the_hole_under_the_tower_is_open_down_to_the_sea():
    """Beside the pipe nothing lies between the drill floor and the water: no plate of the deck, none of the box, none of its underside."""
    L = _lay("drill_platform", afloat="works")
    p = next(p for p in L.puts if p.module.id == "drill")
    x0, x1, y0, y1, *_ = p.module.holes(p.v)[0]
    with kit.at_level("near"):
        hull = L.hull_put.module.make(L.hull_put.v.at("near", False))
    tree = BVHTree.FromPolygons(np.concatenate([q.V for q in hull.parts]).tolist(), np.concatenate([q.T + o for q, o in zip(hull.parts, np.cumsum([0] + [len(q.V) for q in hull.parts]))]).tolist())
    for u in (.25, .4, .6, .75):
        for v in (.25, .75):
            at = (p.at[0] + x0 + u * (x1 - x0), p.at[1] + y0 + v * (y1 - y0), p.at[2] + 1.0)
            assert tree.ray_cast(at, (0, 0, -1))[0] is None, (u, v)
    side = tree.ray_cast((p.at[0] + x1 + 3, p.at[1], p.at[2] + 1.0), (0, 0, -1))
    assert side[0] is not None                                          # (beside it there is deck)


def _names(design, **kw):
    sp = _new(design, **kw)
    return {q.name for q in F.make(sp, "near").parts}


def test_the_pipe_and_the_burner_arms_go_out_when_she_works():
    high, low = _lay("drill_platform"), _lay("drill_platform", afloat="works")
    reach = [max(abs(q) for p in L.puts if p.module.id == "burner" for b in p.boxes for q in b[2:4]) for L in (high, low)]
    assert reach[1] > reach[0] + 8
    names = _names("drill_platform"), _names("drill_platform", afloat="works")
    assert names[1] - names[0]


def test_the_bridge_to_a_platform_goes_out_when_she_works_and_can_be_told_to():
    def reach(**kw):
        L = _lay("living_platform", **kw)
        return max(b[3] for p in L.puts if p.module.id == "platform_gangway" for b in p.boxes) - L.beam / 2
    assert reach() < 6 and reach(afloat="works") > 20


def test_the_great_crane_carries_a_module_when_asked():
    sp = _new("crane_platform", length=201.6)
    sp = B.change(sp, cranes=[["offshore_crane", {"stand": "port", "lifted": 60, "carries": "module"}], ["offshore_crane", {"stand": "starboard"}]])
    L = F.FRAME.layout(sp)
    assert not L.clashes and _count(L)["offshore_crane"] == 2


@pytest.mark.parametrize("design", HAS)
def test_ten_by_chance_are_whole(design):
    for seed in range(10):
        sp = B.random_spec(seed, {"kind": "platform", "design": design})
        assert B.problems(sp) == [], seed
