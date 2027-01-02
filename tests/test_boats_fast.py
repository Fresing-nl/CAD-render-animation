"""Task 0892c: the fast boats with one hull – pilot, crew, rescue, patrol, survey boat, patrol vessel, large crew vessel: triangles per level, sizes, weight, set-ups."""

SECS = 288      # until a run has recorded it (task 1022)
import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from fresing_render.core import boats as C
from fresing_render.core.boats import bake
from fresing_render.core.hull_read import Hull

BOATS = {"pilot_boat": ("small", 14, 22), "ctv_wheelhouse_forward_2": ("ctv", 15, 24), "rescue_boat": ("small", 14, 22), "patrol_boat": ("small", 14, 28), "survey_boat": ("small", 15, 28),
         "patrol_vessel": ("small", 30, 45), "ctv_large_2": ("ctv", 34, 74)}
WHOLE = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}
SMALL = {"close": 120_000, "near": 45_000, "light": 5_000, "far": 400}
POLE = lambda **more: [["sonar_pole", {"side": "starboard", **more}]]                                 # noqa: E731
SET_UPS = {
    "pilot_boat": [{"hull_bow": "plain"}, {"hull_fender": "collar"}, {"house_mast": "short"}, {"house_roof": "domes"}, {"house_word": "name"}, {"drive": "open_shafts"}],
    "ctv_wheelhouse_forward_2": [{"hull_bow": "plain"}, {"house_roof": "all"}, {"house_seats": "none"}, {"house_word": "none"}],
    "rescue_boat": [{"hull_fender": "strip"}, {"house_word": "none"}, {"house_helm": "no"}],
    "patrol_boat": [{"drive": "jets"}, {"house_word": "none", "hull_stripe": "no"}, {"hull_bow": "slanted"}],
    "survey_boat": [{"stands": []}, {"stands": POLE(rest="work")}, {"cranes": []}, {"house_word": "none"}],
    "patrol_vessel": [{"house_mast": "short"}, {"house_roof": "bare"}, {"house_high": 0.0}, {"stands": []}, {"house_word": "none", "hull_stripe": "no"}],
    "ctv_large_2": [{"load": "none", "cranes": []}, {"load_rows": 1}, {"hull_aft": 45.0}, {"length": 74.0}, {"drive": "open_shafts"}],
}


def spec(name, **more):
    sp = C.new(BOATS[name][0], design=name)
    return C.change(sp, **more) if more else sp


@pytest.fixture(scope="module")
def made():
    kept = {}

    def get(name, level):
        if (name, level) not in kept:
            kept[name, level] = bake.model(spec(name), level)
        return kept[name, level]
    return get


@pytest.mark.parametrize("name", list(BOATS))
@pytest.mark.parametrize("end", (1, 2))
def test_triangles_at_both_ends_of_its_lengths(name, end):
    limit = SMALL if BOATS[name][end] < 13 else WHOLE
    for level, most in limit.items():
        m = bake.model(spec(name, length=float(BOATS[name][end])), level)
        assert bake.triangles(m) <= most, level
        for p in m.parts:
            assert np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name
            assert np.asarray(p.T).min() >= 0 and np.asarray(p.T).max() < len(p.V), p.name


@pytest.mark.parametrize("name", list(BOATS))
def test_nothing_is_in_the_way_of_anything_at_any_length(name):
    """As she comes from the list, from her shortest to her longest: no complaint, and she keeps her house."""
    sp, d = spec(name), C.design(name)
    for L in np.linspace(*BOATS[name][1:], 9):
        lay = d.frame.layout({**sp, "length": round(float(L), 1)})
        assert [c.text for c in lay.clashes] == [], L
        assert any(p.kind == "house" for p in lay.puts), L


@pytest.mark.parametrize("name", list(BOATS))
def test_the_levels_have_one_size_and_place(name, made):
    size = lambda m: np.array([f(np.concatenate([p.V for p in m.parts if p.name.startswith(("HULL", "HOUSE", "GLASS BAND", "ROOF"))]), 0) for f in (np.min, np.max)])        # noqa: E731
    a = size(made(name, "close"))
    assert np.abs(size(made(name, "near")) - a).max() < .06
    assert np.abs(size(made(name, "light")) - a).max() < .20
    assert np.abs(size(made(name, "far")) - a).max() < .60


@pytest.mark.parametrize("name", list(BOATS))
def test_she_floats_at_her_weight_and_her_hull_is_closed(name, made):
    import manifold3d as m3
    V, T = made(name, "close").hull
    m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    assert m.status() == m3.Error.NoError and m.volume() > 0
    water = Hull(*[np.asarray(q) for q in made(name, "light").hull]).at(0.0)
    said = C.design(name).floats(spec(name))
    ton = lambda q: (lambda w: w / 1000 if w > 5000 else w)(q.weight if hasattr(q, "weight") else q["weight"])          # noqa: E731
    assert ton(water) == pytest.approx(ton(said), rel=.10)


@pytest.mark.parametrize("name, more", [(n, q) for n, qs in SET_UPS.items() for q in qs])
def test_every_set_up_can_be_made(name, more, made):
    m = bake.model(spec(name, **more), "near")
    a, b = (np.concatenate([p.V for p in q.parts]) for q in (m, made(name, "near")))
    assert len(a) != len(b) or np.abs(a - b).max() > .01                                             # she is another one
    assert bake.triangles(m) <= WHOLE["near"]


@pytest.mark.parametrize("name", list(BOATS))
def test_what_moves_has_a_node_of_its_own_and_people_can_stay_ashore(name, made):
    for lv in ("close", "near"):
        nodes = {p.node for p in made(name, lv).parts} | {q.on for q in made(name, lv).moves.values()}                # (one that only carries another has no parts)
        assert set(made(name, lv).moves) <= nodes
        assert any(n.startswith("door") for n in made(name, lv).moves)
    assert "PERSON" in {p.name for p in made(name, "near").parts}
    assert "PERSON" not in {p.name for p in bake.model(spec(name, hull_people="none", house_helm="no", **({"stands": []} if name == "patrol_vessel" else {})), "near").parts}


@pytest.mark.parametrize("name", list(BOATS))
def test_the_dark_band_of_the_glass_stays_above_the_white_wall(name, made):
    """A wall that reaches from the deck to the roof once came out half dark, and the console stood through the slanting corner."""
    m = made(name, "close")
    dark = np.concatenate([p.V[p.T].reshape(-1, 3) for p in m.parts if p.name == "HOUSE" and p.mat == "frame"] or [np.zeros((0, 3))])
    if len(dark):
        assert np.ptp(dark[:, 2]) < 2.0
    house = [p for p in m.parts if p.name.startswith("HOUSE") and p.mat != "lining"]
    lo = np.min([p.V.min(0) for p in house], 0)
    hi = np.max([p.V.max(0) for p in house], 0)
    for p in m.parts:
        if p.name.startswith(("CONSOLE", "CHAIR", "SCREEN")) and p.node != "rescue_boat":                    # (not the ones of the boat in her davit)
            assert (p.V.min(0) > lo - .01).all() and (p.V.max(0) < hi + .01).all(), p.name


def test_who_stands_on_the_foam_bow_stands_on_its_grating(made):
    """He stood on the deck below it: up to his shins in the grating."""
    parts = made("ctv_wheelhouse_forward_2", "close").parts
    top = max(p.V[:, 2].max() for p in parts if p.name == "STEP OVER")
    feet = [V[:, 2].min() for p in parts if p.name == "PERSON" for V in [p.V[p.V[:, 0] > 5]] if len(V)]
    assert min(feet) == pytest.approx(top, abs=.03)


@pytest.mark.parametrize("length", [18.0, 22.0, 28.0])
def test_the_survey_boats_crane_stands_behind_her_house_at_every_length(length):
    puts = C.design("survey_boat").frame.layout(spec("survey_boat", length=length)).puts
    at = {p.kind if p.kind in ("house", "crane") else p.module.id: p for p in puts}
    assert at["crane"].at[0] < at["house"].at[0] - at["house"].v.long / 2 + .3


def test_the_sonar_hangs_in_the_water_only_at_work():
    low = lambda q: min(p.V[:, 2].min() for p in bake.model(spec("survey_boat", stands=POLE(rest=q)), "near").parts if p.name == "SONAR HEAD")         # noqa: E731
    keel = C.design("survey_boat").frame.layout(spec("survey_boat")).figures()["draught"]
    assert low("work") < -keel and low("stowed") > .5


def test_the_large_one_has_a_low_deck_and_a_high_fore_part():
    lay = C.design("ctv_large_2").frame.layout(spec("ctv_large_2"))
    main, fore = (next(a for a in lay.form.areas() if a.id == i) for i in ("main", "fore"))
    assert fore.z - main.z == pytest.approx(2.5, abs=.2) and main.x1 < fore.x0
    house = next(p for p in lay.puts if p.kind == "house")
    assert house.at[2] > main.z + 2
