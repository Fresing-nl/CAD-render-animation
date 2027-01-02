"""1018w1. Check what is actually placed, including the transparent and shared halves."""

SECS = 11      # until a run has recorded it (task 1022)

import json

import numpy as np
import pytest

from fresing_render.core import building as B
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_pieces as P
from fresing_render.core.building_pieces import boxes
from fresing_render.core.building_pieces import windows as W


def points(pack, tag):
    return pack.V[np.repeat(pack.tag == P.WHAT[tag], pack.N)]


def test_new_number_is_explicit_and_survives_round_trip():
    original = G.make("row", 15, "nl_thirties")
    old = B.to_data(original)
    new = W.for_number(original)
    saved = B.from_data(json.loads(json.dumps(B.to_data(new))))
    for level in D.LEVELS:

        def keys(b, level=level):
            return [p.key for p in D.draw(b, level).puts]

        assert keys(new) == keys(saved)
        assert keys(original) == keys(B.from_data(old))
    assert keys(original) != keys(new)
    assert B.to_data(original) == old


def test_roller_has_independent_neighbours():
    rooms = [W.interior(n, "main/0/0/1") for n in range(1600)]
    roller = [row for row in rooms if row[0] == 5]
    assert len({r[1] for r in roller}) == 6
    assert len({r[2] for r in roller}) == 8
    assert len({r[3] for r in roller}) == 3


def test_growth_and_again_keep_the_choice_and_manual_edit():
    from fresing_render.core import building_grow as H

    original = G.make("row", 15, "nl_thirties")
    a = H.grow(W.for_number(original))
    b = W.for_number(H.grow(original))
    assert B.to_data(a) == B.to_data(b)
    edited = G.change(b, "openings/W/bars", 2)
    again = G.again(B.from_data(B.to_data(edited)), 44)
    assert again.more["opening_set"] == 1
    assert again.openings["W"].words["bars"] == 2
    for p in D.draw(again, "full").puts:
        if p.key[0] == "window":
            words = json.loads(p.key[4])
            if words.get("bars") == 2:
                assert "division" not in words


@pytest.mark.parametrize("kind, panes", list(enumerate((3, 3, 2, 4, 4, 3, 1, 6, 2), 1)))
def test_lights_have_their_own_panes_at_both_near_levels(kind, panes):
    for lv in (P.FULL, P.CLOSE):
        p = P.opening("window", 1.58, 1.51, lv, {"division": kind, "opens": "casement"})[1]
        glass = points(p.body, "glass")
        assert len(glass) == 4 * panes * (2 if lv == P.CLOSE else 1)
        assert np.isfinite(glass).all()
        assert p.shared.triangles() < 24000 and not p.said


def test_opening_leaf_rotates_the_glass_only_on_the_hinge_side():
    def glass(ajar):
        p = P.opening("window", 1.31, 1.52, P.CLOSE, {"division": 1, "ajar": ajar, "opens": "casement"})[1]
        return points(p.body, "glass").reshape(-1, 4, 3)

    shut, opened = glass(False), glass(True)
    assert np.array_equal(shut[[0, 1, 4, 5]], opened[[0, 1, 4, 5]])
    assert np.ptp(opened[2, :, 1]) > 0.05
    pivot = [0.06, 0.1 + W.SASH + 0.068]
    for g, h in zip(shut[2:4], opened[2:4]):
        assert np.allclose(np.linalg.norm(g[:, :2] - pivot, axis=1), np.linalg.norm(h[:, :2] - pivot, axis=1))


@pytest.mark.parametrize("form,n", [("splayed", 6), ("half cant", 4), ("nose", 3)])
def test_projection_has_one_plan_and_one_room(form, n):
    assert len(boxes.plan(form, 2, 0.6, False)) == n
    assert boxes.plan(form, 2, 0.6, False) == boxes.plan(form, 2, 0.6, True)
    opts = {"box": {"d": 0.6, "form": form, "roof": "pitched"}, "interior": [5, 1, 3, 1, 0]}
    for lv in (P.LIGHT, P.FULL, P.CLOSE):
        p = P.opening("window", 2, 1.5, lv, opts)[1]
        assert not p.said and p.shared.triangles() <= 24000
        assert np.all(np.isfinite(p.shared.V))
        if lv == P.CLOSE:
            assert np.ptp(points(p.body, "plants")[:, 0]) < 0.16


def test_new_doors_keep_threshold_and_glazed_fields():
    for k, n in enumerate((1, 0, 1, 2, 1, 0, 3), 1):
        p = P.opening("door", 1.0, 2.15, P.CLOSE, {"joinery": k, "panel": "panelled"})[1]
        assert len(points(p.body, "glass")) == 8 * n
        assert len(points(p.shared, "hinge"))
        assert np.isclose(points(p.shared, "step")[:, 2].max(), 0.009)
        assert not p.said and p.shared.triangles() < 24000


def test_new_shutters_mount_on_either_jamb():
    shapes = set()
    for word in ("half vent", "brace", "split", "bifold"):
        for side in (-1, 1):
            p = P.single("shutters/" + word, 0.65, 1.6, side, level=P.CLOSE)[1]
            pins = points(p.shared, "hinge")
            assert np.min(pins[:, 0]) < 0 if side > 0 else np.max(pins[:, 0]) > 0.65
            assert not p.said and 0 < p.shared.triangles() < 24000
            shapes.add(p.shared.triangles())
    assert len(shapes) == 4


def test_room_constructions_fit_and_do_not_need_a_colour_to_differ():
    for pos, tag, count in ((0, "blind", 20), (1, "box", 6), (2, "plants", 7)):
        shapes = set()
        for i in range(count):
            values = [5, 0, 1, 1, 0]
            values[pos] = i
            p = P.opening("window", 1.54, 1.42, P.CLOSE, {"interior": values})[1]
            xyz = points(p.body, tag)
            assert np.isfinite(xyz).all() and xyz[:, 1].min() >= 0.19 - 1e-6 and xyz[:, 1].max() <= 0.77 + 1e-6
            shapes.add(xyz.tobytes())
        assert len(shapes) == count


def test_paired_door_slots_face_each_other():
    door = P.opening("door", 1.8, 2.2, P.CLOSE, {"joinery": 3, "leaves": 2})[1]
    glass = points(door.body, "glass")
    assert len(glass) == 16
    assert np.min(glass[:, 0]) > 0.6 and np.max(glass[:, 0]) < 1.2


def test_stable_door_latch_clears_the_upper_leaf():
    door = P.opening("door", 1, 2.2, P.CLOSE, {"joinery": 5})[1]
    assert points(door.shared, "handle")[:, 2].max() < 1.089


def test_guided_roller_keeps_its_foot_outside_the_box():
    raised = P.single("shutters/roller", 1.0, 1.4, 0.0, True, level=P.CLOSE)[1]
    plain = P.single("shutters/roller", 1.0, 1.4, 0.0, level=P.CLOSE)[1]
    assert raised.shared.triangles() > plain.shared.triangles()
    assert points(raised.shared, "shutter")[:, 1].min() < 0


def test_replacement_light_changes_the_partition():
    piece = P.opening("window", 1.58, 1.51, P.CLOSE, {"division": 9}, care="old")[1]
    glass = points(piece.body, "glass")
    # Two double-glazed planes beside the old single bowed sheet.
    assert len(glass[glass[:, 0] > 0.79]) == 8
    assert len(glass[glass[:, 0] < 0.79]) == 120
