"""Task 0892d: harbour and towing boats – every type in all its sizes, empty and at work: triangles, weight, a closed hull, nothing in the air, what moves, lights, sizes that stay a person's."""

SECS = 223      # until a run has recorded it (task 1022)
import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from boat_loose import loose
from fresing_render.core import boats as C
from fresing_render.core.boats import bake
from fresing_render.core.hull_read import Hull

MOST = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}
PORT, STARBOARD = ["work_crane", {"stand": "port", "rest": "work"}], ["work_crane", {"stand": "starboard", "rest": "work"}]
# type -> (kind, [(length, tonnes of a real one that size or None)], at work, what moves besides doors)
BOATS = {
    "harbour_tug_pods": ("tug", (18, 23.15, 32.7), {"hull_tow": "out", "hull_people": "tow", "house_mast": "down", "hull_stern": "staple"}, ("pod", "radar")),
    "harbour_tug_old": ("tug", (14, 16, 25), {"hull_tow": "out", "house_lift": "up", "house_look": "steam"}, ("prop", "rudder", "wheelhouse")),
    "harbour_tug_tractor": ("tug", (24, 28, 35), {"hull_tow": "out", "hull_people": "tow", "hull_fender": "tyres"}, ("pod", "radar")),
    "sea_tug": ("tug", (26, 36), {"hull_tow": "out", "hull_people": "tow", "house_mast": "down"}, ("prop", "rudder")),
    "pusher": ("tug", (19.3, 29.5, 40), {"house_lift": "up", "hull_barge": "wires"}, ("prop", "rudder", "wheelhouse")),
    "multicat": ("workcraft", (10.9, 19.05, 27.3), {"cranes": [PORT, STARBOARD], "hull_tow": "out"}, ("prop", "rudder", "crane")),
    "mooring_boat": ("workcraft", (6.7, 8.4, 10.4), {"hull_line": "out"}, ("engine",)),
    "line_boat": ("workcraft", (8.4, 10.5, 12.6), {"hull_line": "out", "house_mast": "down"}, ("prop", "rudder")),
    "cutter_dredger": ("workcraft", (16.5, 23.4, 30), {"hull_dig": 7.0, "hull_spuds": "both", "hull_line": "out"}, ("cutter", "spud")),
    "work_pontoon": ("workcraft", (18, 30, 44), {"hull_spuds": "down", "hull_deck": "stone"}, ("spud",)),
    "bunker_barge": ("workcraft", (42, 63.1, 80), {"hull_hose": "port"}, ("hose_jib",)),
    "floating_crane_small": ("workcraft", (23, 30, 42), {"hull_up": 60.0, "hull_turn": -80.0, "hull_load": "block", "hull_hook": 8.0, "hull_anchors": "out"}, ("crane",)),
}
WORDS = list(BOATS)


def spec(n, **more):
    sp = C.new(BOATS[n][0], design=n)
    return C.change(sp, **more) if more else sp


def alone(n):
    """The settings of ``at work`` that two cranes on a small deck would not allow."""
    return dict(BOATS[n][2])


@pytest.fixture(scope="module")
def made():
    kept = {}

    def get(n, level, **more):
        k = (n, level, repr(sorted(more.items())))
        if k not in kept:
            kept[k] = bake.model(spec(n, **more), level)
        return kept[k]
    return get


@pytest.mark.parametrize("n", WORDS)
def test_every_size_at_rest_and_at_work_fits_and_stays_light(n, made):
    for more in [{"length": v} for v in BOATS[n][1]] + [alone(n)]:
        assert not C.problems(spec(n, **more)), more
        for level in ("near", "light", "far"):
            m = made(n, level, **more)
            assert bake.triangles(m) <= MOST[level], (level, more)
            for p in m.parts:
                assert len(p.T) and np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name
    assert bake.triangles(made(n, "close")) <= MOST["close"]


@pytest.mark.parametrize("n", WORDS)
def test_nothing_hangs_in_the_air(n, made):
    """Every bit is fast to the hull, straight or through others. (A ceiling in a cabin, a glass in its lamp, a finger beside a rail: under 6 cm, nobody sees it.)"""
    for more in ({}, alone(n)):
        got = [q for q in loose(made(n, "near", **more).parts) if q[2] > .06 and "CABIN CEILING" not in q[0]]
        assert not got, (more, got[:6])


@pytest.mark.parametrize("n", WORDS)
def test_she_floats_at_her_weight_and_her_hull_is_closed(n, made):
    import manifold3d as m3
    for v in BOATS[n][1]:
        sp = spec(n, length=v)
        V, T = made(n, "light", length=v).hull
        m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
        assert m.status() == m3.Error.NoError and m.volume() > 0
        assert Hull(np.asarray(V), np.asarray(T)).at(0.0).weight == pytest.approx(C.design(n).floats(sp).weight, rel=.10), v


@pytest.mark.parametrize("n", WORDS)
def test_what_moves_has_a_node_and_the_lights_are_there(n, made):
    m = made(n, "near")
    nodes = {p.node for p in m.parts}
    assert set(m.moves) <= nodes
    for word in BOATS[n][3]:
        assert any(k.startswith(word) or word in k for k in m.moves), (word, sorted(m.moves))
    kinds = {q.kind for q in m.lamps}
    assert {"side_red", "side_green", "masthead", "stern"} <= kinds, kinds
    red, green = (next(q for q in m.lamps if q.kind == k) for k in ("side_red", "side_green"))
    assert red.at[1] > green.at[1]                                                                 # red to port


@pytest.mark.parametrize("n", WORDS)
def test_people_are_people_at_every_size(n, made):
    for v in (BOATS[n][1][0], BOATS[n][1][-1]):
        doors = [p.V for p in made(n, "near", length=v).parts if p.name == "DOOR LEAF"]
        for V in doors:
            assert 1.5 < np.ptp(V[:, 2]) < 2.1, v


@pytest.mark.parametrize("n", [w for w in WORDS if w not in ("mooring_boat",)])
def test_the_house_stands_on_the_deck(n, made):
    """The lowest edge of her house touches the plate under it (the sea tug's stood 2.35 m over her fore deck once)."""
    m = made(n, "near")
    V = np.concatenate([p.V for p in m.parts if p.name in ("HOUSE", "CABIN LEG")])
    deck = np.concatenate([p.V for p in m.parts if p.name in ("HULL DECK", "PLANKS")])
    low = V[:, 2].min()
    assert deck[:, 2].min() - .25 < low < deck[:, 2].max() + .20


def test_a_longer_boat_gets_more_not_bigger_things(made):
    many = lambda n, v, w: sum(len(p.T) for p in made(n, "near", length=v).parts if p.name == w)        # noqa: E731
    for n, w in (("harbour_tug_pods", "FENDER"), ("bunker_barge", "TYRE"), ("work_pontoon", "PLANKS"), ("pusher", "RAIL POST")):
        a, b = BOATS[n][1][0], BOATS[n][1][-1]
        assert many(n, b, w) > many(n, a, w), (n, w)


def test_the_dredger_reaches_the_depth_she_is_asked_for(made):
    for dig in (4.0, 7.0):
        m = made("cutter_dredger", "near", length=23.4, hull_dig=dig)
        low = min(p.V[:, 2].min() for p in m.parts if p.node == "cutter")
        assert -dig - 1.0 < low < -dig + .8
    m = made("cutter_dredger", "near")
    assert min(p.V[:, 2].min() for p in m.parts if p.node == "cutter") > -.6                       # up: over the water, or as good as


def test_the_crane_holds_its_load_where_it_is_asked(made):
    more = dict(BOATS["floating_crane_small"][2])
    m = made("floating_crane_small", "near", **more)
    B = np.concatenate([p.V for p in m.parts if p.name == "BLOCK" and p.node == "crane"])
    c = (B.min(0) + B.max(0)) / 2
    assert c[1] < -7.0                                                                              # over starboard, clear of her side
    hook = np.concatenate([p.V for p in m.parts if p.name == "HOOK BLOCK"])
    assert hook[:, 2].min() == pytest.approx(more["hull_hook"] + 1.25, abs=1.2)


def test_the_wheelhouse_goes_up(made):
    for n, by in (("pusher", 4.6), ("harbour_tug_old", 3.3)):
        z = [max(p.V[:, 2].max() for p in made(n, "near", **({"house_lift": q} if q == "up" else {})).parts if p.name == "PANE") for q in ("down", "up")]
        assert z[1] - z[0] == pytest.approx(by, abs=.05)


def test_short_pusher_light_displacement():
    # 0892d reported 224 t for the short boat against an estimated 140 t light.
    sp = spec("pusher", length=19.3)
    assert C.design("pusher").floats(sp).weight == pytest.approx(140, rel=.10)
