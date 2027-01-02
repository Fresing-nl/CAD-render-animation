"""Task 0892e: offshore supply, coasters, barges, jack-ups – every type in all its sizes, empty and at work: triangles, weight, a closed hull, nothing in the air, what moves, lights,
sizes that stay a person's. (One module per type would be slow to read: a table says what differs.)"""

SECS = 420      # until a run has recorded it (task 1022)
import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from boat_loose import bits, loose
from fresing_render.core import boats as C
from fresing_render.core.boats import bake
from fresing_render.core.hull_read import Hull

MOST = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}
PSV = {"hull_load": "pipes", "hull_crane": "work", "hull_boat": "out"}
# type -> (kind, lengths, [set-ups at work], what moves besides doors)
BOATS = {
    "supply_ship": ("offshore", (71, 80.1, 89.8), [PSV, {"hull_load": "none"}], ("pod", "radar", "crane", "davit", "search")),
    "supply_ship_back": ("offshore", (74, 83.6, 93), [PSV, {"hull_load": "none"}], ("pod", "radar", "crane", "davit")),
    "supply_ship_flared": ("offshore", (54.9, 61, 73), [{"hull_load": "pipes", "hull_crane": "work"}, {"hull_load": "none", "hull_crane": "none"}], ("pod", "radar", "crane")),
    "anchor_handler": ("offshore", (61.3, 66, 74.1), [{"hull_tow": "out", "hull_crane": "work", "hull_boat": "out"}, {"hull_load": "none"}, {"hull_load": "mixed"}], ("prop", "rudder", "radar", "crane", "davit")),
    "standby_ship": ("offshore", (41, 48.2, 60), [{"hull_boat": "both", "hull_crane": "work"}], ("prop", "rudder", "radar", "crane", "davit")),
    "coaster_low": ("cargo", (78, 88.77, 101), [{"hull_hatches": "one", "hull_cargo": "timber"}, {"house_lift": "up", "house_mast": "down", "hull_foremast": "down"}, {"hull_hatches": "none"}], ("prop", "rudder", "gantry", "davit", "radar")),
    "coaster_box": ("cargo", (80, 89.75, 100), [{"hull_hatches": "two", "hull_cargo": "coils"}, {"house_mast": "down", "hull_foremast": "down"}], ("prop", "rudder", "gantry", "davit", "radar")),
    "coaster_wide": ("cargo", (86.6, 98.8, 110.5), [{"hull_hatches": "one", "hull_cargo": "bags"}, {"hull_hatches": "two", "hull_cargo": "grain"}], ("prop", "rudder", "gantry", "davit", "radar")),
    "flat_barge": ("workcraft", (23, 41.4, 63, 86), [{"hull_kind": "ramp", "hull_lie": "down", "hull_cargo": "machines"}, {"hull_kind": "walls", "hull_cargo": "stone"}, {"hull_kind": "ramp"}], ()),
    "jackup_barge": ("offshore", (27, 50, 60), [{"hull_legs": "down", "hull_load": "pile", "hull_turn": -115}], ("leg_1", "leg_4", "crane")),
    "jackup_ship": ("offshore", (60, 61, 81), [{"hull_legs": "down", "hull_deck": "tower", "hull_load": "tower", "hull_turn": -35, "hull_up": 68}], ("leg_1", "leg_4", "crane", "thruster", "lifeboat", "radar")),
}
WORDS = list(BOATS)
SETS = [(n, k) for n in WORDS for k in range(len(BOATS[n][2]) + 1)]


def spec(n, **more):
    sp = C.new(BOATS[n][0], design=n)
    return C.change(sp, **more) if more else sp


def set_up(n, k):
    return BOATS[n][2][k - 1] if k else {}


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
def test_every_size_fits_and_stays_light(n, made):
    for v in BOATS[n][1]:
        assert not C.problems(spec(n, length=v)), v
        for level in ("near", "light", "far"):
            m = made(n, level, length=v)
            assert bake.triangles(m) <= MOST[level], (level, v)
            for p in m.parts:
                assert np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name
    assert bake.triangles(made(n, "close")) <= MOST["close"]


@pytest.mark.parametrize("n, k", [q for q in SETS if q[1]])
def test_every_set_up_fits_and_stays_light(n, k, made):
    more = set_up(n, k)
    assert not C.problems(spec(n, **more)), more
    for level in ("near", "light", "far"):
        assert bake.triangles(made(n, level, **more)) <= MOST[level], level


@pytest.mark.parametrize("n, k", SETS)
def test_nothing_hangs_in_the_air(n, k, made):
    """Every bit is fast to the hull, straight or through others."""
    got = [q for q in loose(made(n, "near", **set_up(n, k)).parts) if q[2] > .06 and "CABIN CEILING" not in q[0]]
    assert not got, got[:6]


@pytest.mark.parametrize("n", WORDS)
def test_she_floats_at_her_weight_and_her_hull_is_closed(n, made):
    import manifold3d as m3
    for v in BOATS[n][1]:
        V, T = made(n, "near", length=v).hull                                     # (far off the wells of a jack-up's legs are not cut)
        m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
        assert m.status() == m3.Error.NoError and m.volume() > 0
        assert Hull(np.asarray(V), np.asarray(T)).at(0.0).weight == pytest.approx(C.design(n).floats(spec(n, length=v)).weight, rel=.10), v


@pytest.mark.parametrize("n", WORDS)
def test_what_moves_has_a_node_and_the_lights_are_there(n, made):
    m = made(n, "near")
    assert set(m.moves) <= {p.node for p in m.parts}
    for word in BOATS[n][3]:
        assert any(word in k for k in m.moves), (word, sorted(m.moves))
    kinds = {q.kind for q in m.lamps}
    assert {"side_red", "side_green", "masthead", "stern"} <= kinds, kinds
    red, green = (next(q for q in m.lamps if q.kind == k) for k in ("side_red", "side_green"))
    assert red.at[1] > green.at[1]                                                                 # red to port


@pytest.mark.parametrize("n", WORDS)
def test_people_are_people_at_every_size(n, made):
    for v in (BOATS[n][1][0], BOATS[n][1][-1]):
        for V in [p.V for p in made(n, "near", length=v).parts if p.name == "DOOR LEAF"]:
            assert 1.5 < np.ptp(V[:, 2]) < 2.1, v


def test_a_longer_ship_gets_more_not_bigger_things(made):
    many = lambda n, v, w: len(bits([p for p in made(n, "near", length=v).parts if p.name == w]))        # noqa: E731  (pieces: triangles are thinned)
    for n, w in (("supply_ship", "RAIL POST"), ("supply_ship_back", "RAIL POST"), ("standby_ship", "RAIL POST")):
        a, b = BOATS[n][1][0], BOATS[n][1][-1]
        assert many(n, b, w) > many(n, a, w), (n, w)


def test_the_supply_ships_deck_is_open_and_low_between_high_sides(made):
    """A box put on her deck stands on planks, below the edge of her side walls, and nothing of the hull hangs over it."""
    from mathutils.bvhtree import BVHTree
    for n, wall in (("supply_ship", 2.8), ("supply_ship_back", 2.8), ("supply_ship_flared", 2.8)):
        V, T = made(n, "near").hull
        t = BVHTree.FromPolygons(np.asarray(V).tolist(), np.asarray(T).tolist())
        L, b = np.ptp(V[:, 0]), V[:, 1].max()
        x = V[:, 0].min() + .3 * L
        deck, side = (t.ray_cast((x, y, 60), (0, 0, -1))[0].z for y in (0, b - .6))
        assert side - deck == pytest.approx(wall, abs=.05), n


def test_the_rescue_craft_hangs_clear_of_her_side(made):
    for n in ("supply_ship", "anchor_handler", "standby_ship"):
        m = made(n, "near", hull_boat="out")
        P = np.concatenate([p.V for p in m.parts if p.name.startswith("RESCUE BOAT") and p.V[:, 1].mean() > 0])
        assert P[:, 1].min() > m.hull[0][:, 1].max() - .15, n


def test_the_legs_of_a_jack_up_reach_the_ground(made):
    """Up: no deeper than her bottom. Down: far under it, the same legs, and she can still be drawn up along them."""
    for n in ("jackup_barge", "jackup_ship"):
        low = {}
        for k in ("up", "down"):
            m = made(n, "near", hull_legs=k)
            low[k] = min(p.V[:, 2].min() for p in m.parts if p.node.startswith("leg_"))
            bottom = np.asarray(m.hull[0])[:, 2].min()
            assert all(m.moves[f"leg_{j}"].how == "slide" for j in range(1, 5))
        assert low["up"] > bottom - 1.5 and low["down"] < bottom - 8, (n, low, bottom)
