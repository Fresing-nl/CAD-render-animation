"""Task 0892b: the boat kit and the crew vessel made with it – triangles per level, sizes, weight, set-ups, crane, people."""
import math

import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from fresing_render.core import boats as C
from fresing_render.core.boats import bake, boat_crew
from fresing_render.core.boats import boat_kit as K
from fresing_render.core.hull_read import Hull

NAME = "ctv_long_foredeck_2"
MOST = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}
CRANES = {n: [["work_crane", {"stand": q, **({"rest": "work"} if n == "work" else {})}] for q in at] for n, at in (("none", ()), ("work", ("port",)), ("both", ("port", "starboard")))}
HEAVY = {"load": "work_container", "cranes": CRANES["both"], "length": 28.0}


def spec(**more):
    sp = C.new("ctv", design=NAME)
    return C.change(sp, **more) if more else sp


@pytest.fixture(scope="module")
def made():
    return {lv: bake.model(spec(), lv) for lv in MOST}


@pytest.mark.parametrize("level", list(MOST))
def test_triangles_also_with_two_cranes_and_a_container(made, level):
    assert bake.triangles(made[level]) <= MOST[level]
    heavy = bake.model(spec(**HEAVY), level)
    assert bake.triangles(heavy) <= MOST[level]


def test_every_point_and_normal_is_a_number(made):
    for m in made.values():
        for p in m.parts:
            assert np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name
            assert np.asarray(p.T).min() >= 0 and np.asarray(p.T).max() < len(p.V), p.name


def test_the_levels_have_one_size_and_place(made):
    size = lambda m: np.array([f(np.concatenate([p.V for p in m.parts if p.name.startswith(("HULL", "BOW FENDER", "HOUSE", "GLASS BAND", "ROOF"))]), 0) for f in (np.min, np.max)])        # noqa: E731
    a = size(made["close"])
    assert np.abs(size(made["near"]) - a).max() < .02
    assert np.abs(size(made["light"]) - a).max() < .08
    assert np.abs(size(made["far"]) - a).max() < .35


@pytest.mark.parametrize("more", [{}, {"length": 20.0, "beam": 8.5}, {"length": 28.0, "beam": 10.8}, {"length": 20.0}])
def test_she_floats_at_her_weight(more):
    sp = spec(**more)
    d = C.design(NAME)
    m = bake.model(sp, "light")
    water = Hull(*[np.asarray(q) for q in m.hull]).at(0.0)
    said = d.floats(sp)
    tonnes = said.weight if hasattr(said, "weight") else said["weight"]
    tonnes = tonnes / 1000 if tonnes > 5000 else tonnes
    got = water.weight if hasattr(water, "weight") else water["weight"]
    got = got / 1000 if got > 5000 else got
    assert got == pytest.approx(tonnes, rel=.10)


def test_the_hull_is_one_closed_body(made):
    import manifold3d as m3
    V, T = made["close"].hull
    m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    assert m.status() == m3.Error.NoError and m.volume() > 0


@pytest.mark.parametrize("more", [{"drive": "jets"}, {"hull_fender": "tubes"}, {"house_seats": "0"}, {"house_mast": "short"}, {"hull_rafts": "two"}, {"cranes": CRANES["work"]}, {"cranes": CRANES["none"]},
                                  {"stands": []}, {"load": "work_container"}, {"depth": 4.4}, {"draught": 1.65}])
def test_every_set_up_can_be_made(more, made):
    m = bake.model(spec(**more), "near")
    a, b = (np.concatenate([p.V for p in q.parts]) for q in (m, made["near"]))
    assert len(a) != len(b) or np.abs(a - b).max() > .01                                             # she is another one
    assert bake.triangles(m) <= MOST["near"]


def test_without_people_nobody_is_there(made):
    names = {p.name for p in bake.model(spec(hull_people="none", house_helm="no"), "near").parts}
    assert "PERSON" in {p.name for p in made["near"].parts} and "PERSON" not in names


def test_what_moves_has_a_node_of_its_own(made):
    for lv in ("close", "near"):
        nodes = {p.node for p in made[lv].parts}
        for n in made[lv].moves:
            assert n in nodes, (lv, n)
        assert any(n.startswith("door") for n in made[lv].moves) and any(n.endswith("_boom") for n in made[lv].moves)


def test_a_longer_boat_gets_more_not_bigger_things():
    count = lambda m, n: sum(len(p.T) for p in m.parts if p.name == n)                              # noqa: E731
    a, b = (bake.model(spec(length=v), "near") for v in (20.0, 28.0))
    assert count(b, "RAIL POST") > count(a, "RAIL POST")
    tall = lambda m: np.ptp(np.concatenate([p.V for p in m.parts if p.name == "DOOR LEAF"])[:, 2])           # noqa: E731
    assert tall(a) == pytest.approx(tall(b), abs=.02)


@pytest.mark.parametrize("pose", [K.Crane.REST, K.Crane.WORK, (10, -35, .4)])
def test_the_crane_hangs_together(pose):
    """Both rams end on their pins and the hook hangs under the tip."""
    with K.at_level("near"):
        parts, moves = K.Crane((0, 0, 0), 1, 0, *pose).build()[:2]
    by = {}
    for p in parts:
        by.setdefault(p.node, []).append(p.V)
    by = {k: np.concatenate(v) for k, v in by.items()}
    near = lambda a, b: np.min(np.linalg.norm(a[:, None] - b[None], axis=2))                          # noqa: E731
    assert near(by["crane_ram1"], by["crane_slew"]) < .08 and near(by["crane_rod1"], by["crane_boom"]) < .08
    assert near(by["crane_ram2"], by["crane_boom"]) < .08 and near(by["crane_rod2"], by["crane_jib"]) < .10
    tip = by["crane_out2"]
    assert by["crane_hook"][:, 2].min() < tip[:, 2].max() and near(by["crane_hook"], tip) < .12


@pytest.mark.parametrize("pose, outfit", [("STANDING", "OFFSHORE"), ("WALKING", "OFFSHORE"), ("POINTING", "WORKSHOP"), ("SITTING", "OFFICE")])
def test_people_stand_on_the_deck_in_one_piece(pose, outfit):
    from manifold3d import Manifold, Mesh64
    cloth, keep = boat_crew.figure(pose, outfit, 1.80, 0, outfit != "OFFICE", True, outfit != "OFFICE", 3)
    what, V, T, _n = cloth[0]
    m = Manifold(Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    assert what == "cloth" and len(m.decompose()) == 1                                             # nothing stacked on anything
    every = np.concatenate([V, *[np.concatenate(s.rings) for s in keep if hasattr(s, "rings")]])
    assert every[:, 2].min() == pytest.approx(0, abs=.02)
    if pose != "SITTING":
        assert 1.74 < every[:, 2].max() < 1.90
    tapes = [q for q in cloth if q[0] == "tape"]
    assert len(tapes) == (0 if outfit == "OFFICE" else 7)


def test_tape_lies_on_the_cloth():
    from fresing_render.core import props_detail as D
    sk = D.skeleton("STANDING")
    f = lambda P: boat_crew._clothes(P, sk, 1, arms=False)                                             # noqa: E731
    V, T, _n = boat_crew._band(f, sk["spine"], .12, .05, 22, .007)
    d = f(V)
    assert d.max() < .02 and d.min() > -.02
    c = V.mean(0)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    assert (np.einsum("ij,ij->i", n, V[T].mean(1) - c) > 0).mean() > .95                               # its outside is outside


def test_the_name_is_painted_in_whole_letters():
    place = lambda x, y: (np.array([x, 0.0, y]), np.array([0.0, -1.0, 0.0]))                            # noqa: E731
    with K.at_level("close"):
        got = K.letters("AB", .4, place)
    assert len(got) == 2
    a, b = (p.V[:, 0] for p in got)
    assert a.max() < b.min() and math.isclose((a.min() + b.max()) / 2, 0, abs_tol=.01)
