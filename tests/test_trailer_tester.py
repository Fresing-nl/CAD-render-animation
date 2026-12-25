"""What the independent tester of task 0884a found in the trailers put together from modules. Every test here failed when it was written;
the number in each name is the fault's in the tester's report."""
import json
import math

import bpy  # noqa: F401 - first: it brings mathutils
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, spec, trailer_frame as F, truck_frame as TF


def make(design, **choices):
    return V.new(spec.design(design).kind, design=design, **choices)


def lay(sp):
    return F.FRAME.layout(sp)


def link(**choices):
    return V.change(make("trailer_link_box"), body="open", **choices)


TRACTOR = "truck_long_round"


# ------------------------------------------------------------------ what stands inside what
def shapes(sp, *names, at=0.0, level="light"):
    """[(V, T)] of the parts called ``names``, moved ``at`` along x."""
    d = spec.design_of(sp)
    budget = TF.BUDGET if spec.get(sp["kind"]).group == "truck" else F.BUDGET
    return [(np.asarray(q.V, float) + (at, 0, 0), q.T) for p in d.frame.layout(sp).pieces()
            for q in modular.placed(modular.model_of(p, level, False, budget), p).parts if q.name in names and len(q.T)]


def depth(A, B):
    """How deep points on the surfaces of ``A`` lie inside a shape of ``B`` (metres)."""
    rng, most = np.random.default_rng(3), 0.0
    for Va, Ta in A:
        for Vb, Tb in B:
            lo, hi = np.maximum(Va.min(0), Vb.min(0)), np.minimum(Va.max(0), Vb.max(0))
            if (hi - lo).min() < .02:
                continue
            a, b, c = (Va[np.asarray(Ta)[:, i]] for i in range(3))
            by = ((np.minimum(np.minimum(a, b), c) <= hi) & (np.maximum(np.maximum(a, b), c) >= lo)).all(1)
            if not by.any():
                continue
            a, b, c = a[by], b[by], c[by]
            area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
            i = rng.choice(len(area), 12000, p=area / area.sum())
            u = rng.random((12000, 2))
            m = u.sum(1) > 1
            u[m] = 1 - u[m]
            P = a[i] + (b[i] - a[i]) * u[:, :1] + (c[i] - a[i]) * u[:, 1:]
            P = P[((P >= lo - 1e-6) & (P <= hi + 1e-6)).all(1)][:250]          # (a flat end lies exactly on the edge of the box)
            tree = BVHTree.FromPolygons(Vb.tolist(), np.asarray(Tb).tolist())
            for p in P:
                near = tree.find_nearest(p.tolist())[3]
                if near > most and all(_odd(tree, p, d) for d in ((.97, .21, .11), (-.13, .94, .31), (.23, -.17, .95))):
                    most = near
    return most


def _odd(tree, p, d):
    n, o, d = 0, np.array(p), np.array(d) / np.linalg.norm(d)
    for _ in range(80):
        hit = tree.ray_cast(o.tolist(), d.tolist())[0]
        if hit is None:
            break
        n, o = n + 1, np.array(hit) + d * 1e-5
    return n % 2 == 1


def bent(S, x, degrees):
    a = math.radians(degrees)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return [((v - (x, 0, 0)) @ R.T + (x, 0, 0), t) for v, t in S]


def behind_truck(trailer, truck_parts, trailer_parts, degrees, truck=TRACTOR):
    sp = V.change(make(truck), trailer=trailer)
    x = spec.train(sp)[1][1]
    pin = spec.trait(trailer, "hitch")[1][0] + x
    return depth(shapes(sp, *truck_parts), bent(shapes(sp["trailer"], *trailer_parts, at=x), pin, degrees))


# 1
def test_01_the_link_trailers_box_ends_before_its_own_fifth_wheel():
    sp = make("trailer_link_box")
    box = min(v[:, 0].min() for v, _t in shapes(sp, "BOX SIDE", "BOX ROOF"))
    assert box > lay(sp).couplings()["fifth_wheel"][0], "the box stands over the fifth wheel: the second trailer has no room"


def test_01b_the_second_trailer_does_not_stand_in_the_first():
    sp = V.change(make("trailer_link_box"), trailer=make("semi_box_long"))
    x = spec.train(sp)[1][1]
    first = min(v[:, 0].min() for v, _t in shapes(sp, "BOX SIDE"))
    second = max(v[:, 0].max() for v, _t in shapes(sp["trailer"], "BOX SIDE", at=x))
    assert second < first


# 2
@pytest.mark.parametrize("design", ["trailer_centre_box", "trailer_turning_flat", "trailer_dolly"])
def test_02_a_drawbar_trailer_goes_behind_a_truck_with_a_drawbar_coupling(design):
    truck = V.change(make("truck_town"), rear=["drawbar"])
    assert "drawbar" in spec.trait(truck, "couplings")
    V.change(truck, trailer=make(design))


# 3
def test_03_no_trailer_hangs_on_a_truck_without_its_coupling():
    for truck, trailer in ((V.change(make("truck_town"), permit="yes"), make("semi_flat_long")),
                           (V.change(make("truck_town"), permit="yes", rear=["drawbar"]), make("trailer_centre_box"))):
        try:
            sp = V.change(truck, trailer=trailer)
        except ValueError:
            continue
        assert spec.trait(sp["trailer"], "hitch")[0] in spec.trait(sp, "couplings")


# 4
def test_04_the_axles_stand_behind_the_king_pin():
    try:
        sp = V.change(make("semi_box_long"), length=4, overhang=4)
    except ValueError:
        return
    assert min(lay(sp).at.axles) > 0


# 5
def test_05_the_longest_overhang_is_no_crash():
    try:
        V.change(make("semi_container_short"), overhang=6.0)
    except ValueError as e:
        assert str(e)


# 6
@pytest.mark.parametrize("degrees", [35, -35])
def test_06_a_cooling_machine_clears_the_cab_in_a_bend(degrees):
    assert behind_truck(make("semi_reefer_long"), ("CAB",), ("COOLER", "COOLER GRILLE"), degrees) < .03


def test_06b_a_silo_clears_the_tractor_in_a_bend():
    assert behind_truck(make("semi_tank_silo"), ("MUDGUARD", "TYRE", "CHASSIS RAIL"), ("SILO SHELL",), 35) < .03


def test_06c_without_legs_the_side_things_still_clear_the_tractor():
    t = V.change(make("semi_flat_long"), stand="none")
    assert behind_truck(t, ("FUEL TANK", "TYRE"), ("SIDE GUARD", "GUARD POST", "SPARE TYRE"), 35) < .03


def test_06d_a_container_frame_lies_over_the_tractors_rails():
    assert behind_truck(make("semi_container_long"), ("CHASSIS RAIL",), ("BOLSTER",), 0) < .03


# 7
@pytest.mark.parametrize("design, choices, a, b", [
    ("semi_tank_silo", {"under": ["spare_wheel"]}, "SPARE TYRE", "POWDER PIPE"),
    ("semi_tank_silo", {"under": ["spare_wheel"]}, "SPARE TYRE", "FUNNEL VALVE"),
    ("semi_tank_silo", {"ahead": 2.0}, "KING PIN", "SILO SHELL"),
    ("semi_long_pole", {"ahead": .5, "neck_things": ["power_unit"]}, "HYDRAULIC BOX", "BOLSTER"),
    ("semi_heavy_bridge", {"edge": ["stakes"]}, "STAKE", "BRIDGE BEAM"),
    ("semi_tipper_round", {"frame": "container", "body": "bare", "guards": "none"}, "MARKER ARM", "TYRE"),
    ("semi_tank_fuel", {}, "MARKER ARM", "VALVE CABINET"),
])
def test_07_nothing_stands_in_another_part(design, choices, a, b):
    try:
        sp = V.change(make(design), **choices)
    except ValueError:
        return
    assert max(depth(shapes(sp, a), shapes(sp, b)), depth(shapes(sp, b), shapes(sp, a))) < .04


def test_07b_the_air_springs_stand_beside_the_beam():
    sp = make("semi_box_long")
    A, B = shapes(sp, "AIR SPRING", level="near"), shapes(sp, "GIRDER FLANGE", level="near")
    assert depth(B, A[:2]) < .04


# 8
@pytest.mark.parametrize("design, choices", [("semi_box_long", {"load": "c20"}), ("semi_heavy_bridge", {"axles_front": 6})])
def test_08_a_loaded_trailer_rests_on_the_king_pin(design, choices):
    try:
        sp = V.change(make(design), **choices)
    except ValueError:
        return
    assert lay(sp).on_pin >= 0


def test_08b_the_tractor_carries_what_rests_on_it():
    """(An automatic weight is what a trailer may carry; what it does carry is a load, or a weight that was chosen.)"""
    truck = make(TRACTOR)
    try:
        sp = V.change(truck, trailer=make("semi_heavy_bridge", weight=100))
    except ValueError:
        return
    assert lay(sp["trailer"]).on_pin <= TF.FRAME.layout(sp).load + 1


def test_08c_a_dolly_carries_what_rests_on_it():
    try:
        sp = V.change(make("trailer_dolly"), trailer=make("semi_heavy_bridge", weight=100))
    except ValueError:
        return
    assert lay(sp["trailer"]).on_pin <= lay({**sp, "trailer": None}).most


def test_08d_a_long_combination_weighs_at_most_60_tonnes():
    try:
        sp = V.change(make(TRACTOR), trailer=V.change(link(weight=13), trailer=make("semi_box_long", long_set="yes", weight=25)))
    except ValueError:
        return
    row = [v for v, _x in spec.train(sp)]
    assert TF.FRAME.layout(row[0]).empty + sum(lay(v).empty + lay(v).weight for v in row[1:]) <= spec.LONG["weight"]


# 9
def test_09_the_second_trailers_height_is_checked():
    second = V.change(make("semi_box_long"), coupling_z=.95)
    try:
        sp = V.change(link(), trailer=second)
    except ValueError:
        return
    assert abs(spec.trait(sp, "couplings")["fifth_wheel"][2] - spec.trait(second, "hitch")[1][2]) <= .13


# 10
def test_10_the_permit_is_never_switched_on_unsaid():
    sp, said = V.change_said(make("semi_curtain_long"), frame="well")
    assert sp["permit"] == "no" or any("permit" in s.lower() or "wide or long" in s.lower() for s in said), said


def test_10b_the_permit_goes_with_the_frame_that_asked_for_it():
    sp = V.change(V.change(make("semi_curtain_long"), frame="well"), frame="ladder")
    assert sp["permit"] == "no"


# 11
def test_11_a_trailer_that_is_wrong_is_wrong_behind_a_truck_too():
    wrong = {**make("semi_curtain_long"), "frame": "tipper"}
    assert V.problems(wrong)
    assert V.problems({**make(TRACTOR), "trailer": wrong})


# 12
def test_12_a_damaged_text_is_no_crash():
    sp = V.read(json.dumps({**make("semi_curtain_long"), "left": [["tool_box", {"length": "abc"}]]}))
    assert sp is None or V.problems(sp)


def test_12b_two_and_a_half_axles():
    sp = V.read(json.dumps({**make("semi_curtain_long"), "axles": 2.5}))
    assert V.problems(sp) or V.value(sp, "axles") in (2, 3)


# 13
def test_13_no_sentence_says_nothing_instead_of_nothing():
    _sp, said = V.change_said(make("trailer_dolly"), frame="tray")
    assert not [s for s in said if "nothing on it instead of nothing on it" in s]


def test_13b_a_permit_is_advised_only_where_it_helps():
    try:
        V.change(make("semi_curtain_long"), weight=40)
    except ValueError as e:
        if "with a permit" in str(e):
            V.change(make("semi_curtain_long"), weight=40, permit="yes")


def test_13c_three_trailers_are_not_a_matter_of_the_coupling():
    with pytest.raises(ValueError) as e:
        V.change(make(TRACTOR), trailer=V.change(link(), trailer=V.change(link(), trailer=make("semi_box_ribbed"))))
    assert "coupling" not in str(e.value)


def test_13d_several_things_one_grammar():
    with pytest.raises(ValueError) as e:
        V.change(make("trailer_dolly"), under=["air_tanks"])
    assert "tanks needs" not in str(e.value)


def test_13e_axles_without_a_space_at_the_end():
    with pytest.raises(ValueError) as e:
        V.change(make("semi_curtain_long"), axles=21)
    assert str(e.value) == str(e.value).strip()


# 14
def test_14_what_turns_with_the_drawbar_is_the_whole_axle():
    """The drawbar and the front wheels turn 90 degrees; the axle, its springs and its mudguards belong to them."""
    m = F.make(make("trailer_turning_flat"), "near", True)
    still = {p.name for p in m.parts if p.node == "body" and abs(p.V[:, 0]).max() < .75}
    assert not still & {"AXLE", "AIR SPRING", "MUDGUARD", "TRAILING ARM", "SHOCK"}


def test_14b_what_pulls_out_has_shapes():
    sp = make("semi_long_flat")
    nodes = {p.node for p in F.make(sp, "near", True).parts}
    assert {q["node"] for q in lay(sp).moves()} <= nodes


# 15
def test_15_a_choice_on_a_dolly_is_kept_or_refused():
    try:
        sp = V.change(make("trailer_dolly"), edge=["rings"])
    except ValueError:
        return
    assert V.value(sp, "edge") == ["rings"]


def test_15b_reading_back_gives_the_same():
    sp = V.change(V.change(make("semi_curtain_long"), body="open"), design="semi_curtain_boards")
    assert V.read(V.write(sp)) == sp


def test_15c_what_value_hands_out_does_not_change_the_vehicle_for_others():
    sp = make("semi_flat_long", left=[["tool_box", {"length": 1.0}]])
    twin = json.loads(json.dumps(sp))
    before = [q.key for q in lay(sp).pieces()]
    V.value(sp, "left")[0][1]["length"] = .5
    assert [q.key for q in lay(twin).pieces()] == before
