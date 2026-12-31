"""Things for quays, ports and yards (task 1015d): every one in every choice against its limits, its size and the ground it stands on."""
from __future__ import annotations

SECS = 192      # until a run has recorded it (task 1022)

import itertools
import json

import bpy  # noqa: F401  (the letters need mathutils, which comes with it)
import numpy as np
import pytest

from fresing_render.core import yard_things as Y

T = Y.things()
# by the brief of 1015d: what a quay, a base and a yard must have (id, choices)
BRIEF = [("bollard", {"kind": k}) for k in ("tee", "kidney", "pillar", "double", "horn")] + [
    ("mooring_rope", {"laid": "coil"}), ("mooring_rope", {"laid": "loops"}), ("anchor", {}), ("chain_heap", {}), ("capstan", {}), ("sea_fastening", {}),
    ("dunnage", {"laid": "heap"}), ("pallet_stack", {"state": "broken"}), ("site_hut", {"floors": 2}), ("bulk_heap", {"walls": "bay"}),
    ("generator", {"kind": "compressor"}), ("shelter", {"kind": "smoking"}), ("shelter", {"kind": "bikes"}), ("waste_skip", {"waste": "metal"})] + [
    (i, {}) for i in ("quay_fender quay_ladder lifebuoy_post shore_power supply_post quay_gangway rail_stop hose_reel fishing_net fish_boxes crab_pots buoy "
                      "lamp_mast office_box sign reel pipe_rack pipe_bundle lifting_basket gas_quad tank_container half_height spreader_beam grillage "
                      "chain_stopper big_bags conveyor hopper grab beam_rack plate_rack steel_coil scaffold concrete_pipes concrete_blocks formwork cable_drum "
                      "ibc drums gas_cage silo tank transformer_box weighbridge truck_wash barrier_arm height_gate picnic_table loading_ramp jersey_barrier "
                      "cone container oil_stain tyre_marks puddle sand_corner weeds cloth strap litter").split()]


def asks(t):
    """The usual one, every choice once, the smallest and the largest."""
    yield Y.ask(t.id)
    for k, vs in t.choices.items():
        for v in vs[1:]:
            yield Y.ask(t.id, **{k: v})
    for size in (t.least, t.most):
        if size:
            yield Y.ask(t.id, size=size)


@pytest.mark.parametrize("tid,choice", BRIEF)
def test_the_briefs_things_are_there(tid, choice):
    assert Y.draw(Y.ask(tid, **choice)).triangles > 1


@pytest.mark.parametrize("tid", sorted(T))
def test_within_its_limits_and_on_the_ground(tid):
    t = T[tid]
    for a in asks(t):
        i = Y.info(a)
        for level in (Y.NEAR, Y.FAR):
            m = Y.draw(a, level)
            assert 0 < m.triangles <= Y.LIMITS[t.group][level], (a, level, m.triangles)
            assert np.isfinite(m.verts).all() and m.loops.max() < len(m.verts) and len(m.loops) == m.sizes.sum()
            assert set(m.looks) <= set(Y.LOOKS), a
            if level == Y.NEAR and tid != "quay_ladder":              # (it hangs down the quay's wall)
                assert -.1 < m.verts[:, 2].min() < .012, (a, "stands off the ground", m.verts[:, 2].min())
        assert i.height >= 0 and len(i.outline) >= 4 and i.on and i.at_wall
        assert json.loads(json.dumps(a)) == a


@pytest.mark.parametrize("tid", sorted(T))
def test_close_up_is_finer_and_within_its_limit(tid):
    a = Y.ask(tid)
    close = Y.draw(a, Y.CLOSE)
    assert Y.draw(a).triangles <= close.triangles <= Y.LIMITS[T[tid].group][Y.CLOSE]


@pytest.mark.parametrize("tid", sorted(t for t in T if not T[t].flat))
def test_far_is_as_large_as_near(tid):
    if tid in ("shore_power", "silo", "spreader_beam", "weeds"):
        return                                                       # its cable on the ground, its ladder's cage, its shackles, single leaves
    for a in asks(T[tid]):
        near, far = (np.ptp(Y.draw(a, k).verts, axis=0) for k in (Y.NEAR, Y.FAR))
        assert (np.abs(near - far) < np.maximum(.35, near * .25)).all(), (a, near.round(2), far.round(2))


@pytest.mark.parametrize("tid", sorted(t for t in T if T[t].least))
def test_a_size_asked_for_is_the_size_drawn(tid):
    """What a thing with a free size covers grows with what was asked."""
    t = T[tid]
    small, large = (np.ptp(np.array(Y.info(Y.ask(tid, size=s)).box), axis=0) for s in (t.least, t.most))
    for k, (lo, hi) in enumerate(zip(t.least, t.most)):
        if hi > lo * 1.2 and (tid, k) != ("quay_ladder", 1):         # (its second size says how far down the wall it goes)
            assert large[k] > small[k], (tid, "xyz"[k], small.round(2), large.round(2))


def test_same_ask_same_thing_and_colour_is_no_new_shape():
    for tid in T:
        a = Y.ask(tid, number=3, wear=.7)
        assert (Y.draw(a).verts == Y.draw(dict(a)).verts).all()
        forms = max(1, T[tid].forms)
        assert Y.shape_key(a) == Y.shape_key(Y.ask(tid, number=3 + forms, wear=.1, colour="red"))


def test_what_is_wrong_is_said():
    with pytest.raises(KeyError):
        Y.ask("spaceship")
    for wrong in ({"kind": "round"}, {"way": "x"}, {"colour": "nocolour"}, {"wear": float("nan")}, {"size": (float("inf"), 1)}):
        with pytest.raises(ValueError):
            Y.ask("bollard", **wrong)
    assert Y.ask("bollard", size=(99, 99, 99))["size"] == list(T["bollard"].most)


def test_a_buoy_is_marked_as_in_europe():
    red, green = (Y.colour_of(Y.ask("buoy", kind=k, number=n)) for k, n in (("can", 3), ("cone", 2)))
    assert red[0] > 3 * red[1] and green[1] > 2 * green[0]
    assert not {"lens_red", "lens_green"} & set(Y.draw(Y.ask("buoy")).looks)          # the light is its own colour


def test_the_word_closest():
    for word, tid in (("mooring ropes", "mooring_rope"), ("crab pot", "crab_pots"), ("traffic cones", "cone"), ("steel coils", "steel_coil"), ("weigh bridge", "weighbridge"), ("bollards", "bollard")):
        assert Y.nearest(word) == tid


def test_no_two_ids_or_labels_alike():
    labels = [t.label.lower() for t in T.values()]
    assert len(set(labels)) == len(labels)
    for a, b in itertools.combinations(sorted(T), 2):
        assert a != b
