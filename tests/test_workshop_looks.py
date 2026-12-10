"""P0621 prototype (branch ``prep/0621-workshop-looks``): the workshop maker's looks – which look a face gets.

Written from the prep's design (tasks/0621_prep/DESIGN.md §3): every surface kind of 0618's core has a look, a choice
that does not read falls back to the standard (never an error), faces without a choice follow their wall / roof, one
material per key."""

from __future__ import annotations

import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_looks as WL


def test_every_surface_kind_has_a_look():
    for kind in W.KIND_IDS:
        r = WL.resolve(kind, "")
        assert r.look.recipe, kind
        assert r.key


def test_every_look_names_a_field_and_its_numbers_are_metres():
    fields = set(WL.DEFAULTS) | {"marking"}
    for lk in WL.LOOKS:
        assert lk.fits and set(lk.fits) <= fields, lk.id
        assert all(0 < v < 10 for v in lk.numbers.values() if isinstance(v, float)), lk.id
        assert lk.tip.endswith("."), lk.id


@pytest.mark.parametrize("field", ["wall", "lining", "roof", "floor", "leaf", "glass"])
def test_the_standard_comes_first_in_a_drop_down(field):
    ch = WL.choices(field)
    assert ch, field
    std = WL.parse(WL.default_choice(field))[0]
    if std:
        assert ch[0][0] == std


def test_a_choice_with_a_colour():
    r = WL.resolve("wall_out", "trapezoid RAL 7016")
    assert r.look.id == "trapezoid" and r.key.startswith("trapezoid:") and not r.note
    assert WL.resolve("wall_out", "trapezoid  RAL 7016").key == r.key           # spaces do not matter
    assert WL.resolve("wall_out", "trapezoid #FF0000").colour == (1.0, 0.0, 0.0)
    assert WL.resolve("wall_out", "brick yellow").colour == WL.BRICK_TONES["yellow"]


@pytest.mark.parametrize("choice, words", [("nonsense", "not known"), ("bitumen", "no wall look"),
                                          ("trapezoid RAL 99999", "does not read")])
def test_a_choice_that_does_not_read_falls_back_with_a_note(choice, words):
    r = WL.resolve("wall_out", choice)
    assert words in r.note
    assert r.look.id in ("sandwich", "trapezoid")


def test_faces_follow_their_wall():
    clad = "trapezoid RAL 7016"
    assert WL.resolve("reveal", clad).look.id == "flashing"
    assert WL.resolve("reveal", clad).colour == WL.resolve("wall_out", clad).colour
    assert WL.resolve("plinth", clad).look.id == "concrete_plinth"
    assert WL.resolve("reveal", "brick red").look.id == "brick"
    assert WL.resolve("plinth", "brick red").look.id == "brick"
    assert WL.resolve("dado", "liner").look.id == "concrete_plinth"
    assert WL.resolve("dado", "block").look.id == "block"


def test_faces_follow_their_roof():
    assert WL.resolve("roof_in", "trapezoid").look.id == "roof_liner"
    assert WL.resolve("roof_in", "bitumen").look.id == "deck_liner"
    assert WL.resolve("roof_light", "trapezoid").look.recipe == "rooflight"
    assert WL.resolve("gutter", "trapezoid RAL 7016").colour == WL.resolve("roof_out", "trapezoid RAL 7016").colour


def test_standards_by_size_and_roof():
    assert WL.resolve("wall_out", "", eaves=2.5).look.id == "trapezoid"         # a shed
    assert WL.resolve("wall_out", "", eaves=9.0).look.id == "sandwich"          # a hall
    assert WL.resolve("roof_out", "", roof="flat").look.id == "bitumen"
    assert WL.resolve("leaf", "", opening="roller").look.id == "roller_slats"
    assert WL.resolve("leaf", "", opening="sectional").look.id == "sectional_panels"


def test_the_example_workshop_needs_few_materials():
    ws = W.example()
    parts = W.parts(ws, "full")
    res = WL.materials_of(parts, ws)
    keys = {r.key for r in res.values()}
    assert 15 <= len(keys) <= 30
    # every (part, kind, choice) of every part is resolved
    for name, part in parts.items():
        for k, m in zip(part.K, part.M):
            assert (name, k, m) in res
    # the two rooms' floors are their own choices
    assert {r.look.id for r in res.values() if r.kind == "floor"} == {"concrete", "epoxy"}


# ---------------------------------------------------------------------------------------------------------------------
# the floor's wear map (core/floor_wear.py, DESIGN.md §3.4)

def test_the_wear_map_follows_the_doors_and_walls():
    import numpy as np
    from fresing_render.core import floor_wear as F
    ws = W.example()
    px, (x0, y0), cell = F.wear_map(ws, seed=3)
    h, w, _ = px.shape
    assert px.dtype == np.float32 and 0.0 <= px.min() and px.max() <= 1.0

    def at(x, y):
        return px[int((y - y0) / cell), int((x - x0) / cell)]

    # just inside the hall's big roller door (o1: wall A–B at 9 m) – the most worn place
    assert at(9.0, 1.0)[0] > 0.8
    # the window wall's middle in the shop gets no lane of its own, only dust by the wall
    assert at(39.5, 4.0)[0] < 0.4 and at(39.5, 4.0)[1] > 0.3
    # the middle of the hall's far corner: little traffic, no dust
    assert at(2.5, 19.5)[0] < 0.3
    # the same seed gives the same map, another seed other spills (not other lanes)
    assert np.array_equal(px, F.wear_map(ws, seed=3)[0])
    other = F.wear_map(ws, seed=4)[0]
    assert np.array_equal(px[..., 0], other[..., 0]) and not np.array_equal(px[..., 2], other[..., 2])


def test_a_brick_wall_has_a_brick_plinth():
    """0618 puts no choice on plinth faces: the build looks the wall up (found by the prep's pictures)."""
    ws = W.example()
    for w in ws.walls:
        w.material = "brick red"
    res = WL.materials_of(W.parts(ws, "full"), ws)
    plinths = {r.look.id for (name, k, m), r in res.items() if k == "plinth"}
    assert plinths == {"brick"}
