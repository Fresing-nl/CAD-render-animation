"""Task 0892b: the steel work boat made with the boat kit – triangles per level, sizes, weight, set-ups, what moves, nothing through her side."""
import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from fresing_render.core import boats as C
from fresing_render.core.boats import bake, ship_frame as F
from fresing_render.core.boats.ship_parts import boat_steel_work as W
from fresing_render.core.hull_read import Hull

NAME = "work_boat_2"
MOST = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}
HEAVY = {"length": 20.0, "load": "work_container", "cranes": [["work_crane", {"stand": q}] for q in ("port", "starboard")]}


def spec(**more):
    sp = C.new("small", design=NAME)
    return C.change(sp, **more) if more else sp


@pytest.fixture(scope="module")
def made():
    return {lv: bake.model(spec(), lv) for lv in MOST}


@pytest.mark.parametrize("level", list(MOST))
def test_triangles_also_with_the_heaviest_set_up(made, level):
    assert bake.triangles(made[level]) <= MOST[level]
    assert bake.triangles(bake.model(spec(**HEAVY), level)) <= MOST[level]


def test_every_point_and_normal_is_a_number(made):
    for m in made.values():
        for p in m.parts:
            assert np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name


def test_the_levels_have_one_size_and_place(made):
    size = lambda m: np.array([f(np.concatenate([p.V for p in m.parts if p.name.startswith(("HULL", "BULWARK", "BOW FENDER", "HOUSE", "TOP PLATE", "ROOF"))]), 0) for f in (np.min, np.max)])        # noqa: E731
    a = size(made["close"])
    for lv, most in (("near", .02), ("light", .08), ("far", .35)):
        assert np.abs(size(made[lv]) - a).max() < most, lv


@pytest.mark.parametrize("more", [{}, {"length": 16.0, "beam": 5.6}, {"length": 20.0}, {"length": 20.0, "beam": 7.2}])
def test_she_floats_at_her_weight(more):
    sp = spec(**more)
    said = C.design(NAME).floats(sp)
    tonnes = said.weight if hasattr(said, "weight") else said["weight"]
    water = Hull(*[np.asarray(q) for q in bake.model(sp, "light").hull]).at(0.0)
    got = water.weight if hasattr(water, "weight") else water["weight"]
    assert (got / 1000 if got > 5000 else got) == pytest.approx(tonnes / 1000 if tonnes > 5000 else tonnes, rel=.10)
    lay = F.FRAME.layout(sp)
    assert not lay.clashes and {"steel_wheelhouse", "work_crane", "ring_props"} <= {p.module.id for p in lay.puts}         # nothing left out because it does not fit


def test_the_hull_is_one_closed_body(made):
    import manifold3d as m3
    V, T = made["close"].hull
    m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    assert m.status() == m3.Error.NoError and m.volume() > 0


@pytest.mark.parametrize("more", [{"hull_tyres": "none"}, {"hull_winches": "none"}, {"cranes": []}, {"length": 18.0}, {"load": "work_container"}, {"hull_people": "none", "house_helm": "no"}])
def test_every_set_up_can_be_made(more, made):
    m = bake.model(spec(**more), "near")
    a, b = (np.concatenate([p.V for p in q.parts]) for q in (m, made["near"]))
    assert len(a) != len(b) or np.abs(a - b).max() > .01
    assert bake.triangles(m) <= MOST["near"]
    assert ("PERSON" in {p.name for p in m.parts}) == ("hull_people" not in more)


def test_what_moves_has_a_node_of_its_own(made):
    for lv in ("close", "near"):
        nodes = {p.node for p in made[lv].parts}
        for n in made[lv].moves:
            assert n in nodes, (lv, n)
        said = set(made[lv].moves)
        for word in ("door", "radar", "tow_hook", "prop", "rudder", "_boom"):
            assert any(word in n for n in said), (lv, word, said)


def test_nothing_from_the_deck_comes_out_through_her_side(made):
    """What lies or hangs inside the bulwark stays inside its plate."""
    b = W.Steel()
    f_ = np.linspace(3, 14, 45)
    for p in made["close"].parts:
        if p.name.startswith(("ROPE", "HOSE", "PIN", "BALL FENDER", "BOAT HOOK", "BUCKET", "DRUM", "CRATE", "POST", "WINCH", "CHAIN", "VENT", "ROLLER")):
            V = p.V[(p.V[:, 2] > .55) & (p.V[:, 0] > b.X(3)) & (p.V[:, 0] < b.X(14))]
            for z0 in np.arange(.55, 2.3, .15):
                Q = V[np.abs(V[:, 2] - z0) < .075]
                if len(Q):
                    side = np.interp(Q[:, 0], b.X(f_), [b.ply(q, max(b.deck(q), min(z0 - .075, b.top(q))))[1] for q in f_])
                    assert (np.abs(Q[:, 1]) - side).max() < .03, (p.name, z0)


def test_a_longer_boat_gets_more_deck_not_a_bigger_house():
    tall = lambda m, n: np.ptp(np.concatenate([p.V for p in m.parts if p.name.startswith(n)]), 0)[:2]              # noqa: E731
    a, b = (bake.model(spec(length=v), "near") for v in (16.0, 20.0))
    assert np.abs(tall(a, "TOP PLATE") - tall(b, "TOP PLATE")).max() < .002 and np.abs(tall(a, "BOW FENDER") - tall(b, "BOW FENDER")).max() < .02
    assert W.Work(20, 5.94, 2.54, 1.96).areas()[0].x1 - W.Work(20, 5.94, 2.54, 1.96).areas()[0].x0 > 3 + W.Work(16.76, 5.94, 2.54, 1.96).areas()[0].x1 - W.Work(16.76, 5.94, 2.54, 1.96).areas()[0].x0


def test_measured_sizes_stay_the_drawings():
    """The numbers of the page's table that a later change must not move."""
    b = W.Steel()
    assert b.deck(7) == pytest.approx(.58, abs=.01) and b.top(5) == pytest.approx(1.42, abs=.01) and b.top(15) == pytest.approx(2.39, abs=.03)
    assert b.side(13, 0) == pytest.approx(2.18, abs=.02) and b.ply(9.5, b.top(9.5))[1] == pytest.approx(2.47, abs=.02)
