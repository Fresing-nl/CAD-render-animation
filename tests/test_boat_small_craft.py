"""Task 0892f: fishing, leisure and inland small craft – triangles per level, weight, sizes, set-ups, what moves, nothing through her skin."""
import functools
import json

import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from fresing_render.core import boats as C
from fresing_render.core.boats import bake, ship_frame as F
from fresing_render.core.boats.ship_parts import _craft
from fresing_render.core.hull_read import Hull

MOST = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}
# design: (shortest, longest, what stands on her, words of what moves, set-ups: the first is the heaviest)
BOATS = {
    "beam_trawler": (24, 31, {"trawler_house", "craft_screws"}, ("boom_p", "boom_s", "radar", "prop", "door"), ({"hull_gear": "hauling"}, {"hull_gear": "stowed", "hull_people": "none"})),
    "fishing_cutter": (23, 30, {"cutter_house", "craft_screws"}, ("landing_boom", "net_drum", "radar"), ({"hull_gear": "landing"}, {"hull_gear": "stowed", "hull_people": "none"})),
    "motor_yacht": (11, 15.5, {"motor_yacht_house", "craft_screws"}, ("door", "prop"), ({"hull_fenders": "out", "house_top": "bimini"}, {"hull_people": "none", "house_helm": "no", "hull_floor": "white"})),
    "sailing_yacht": (10, 14.5, set(), ("boom", "rudder"), ({"hull_wheels": "two"}, {"hull_sails": "furled", "hull_people": "none", "hull_hood": "none"})),
    "harbour_launch": (7, 10, {"launch_house", "craft_screws"}, ("door", "search"), ({}, {"hull_people": "none", "house_helm": "no"})),
    "tour_boat": (14, 27, {"tour_house", "craft_screws"}, ("door", "search"), ({"hull_people": "full"}, {"hull_people": "none", "house_helm": "no"})),
    "houseboat": (12, 25, {"houseboat_house"}, ("door",), ({}, {"hull_people": "none", "hull_shade": "none", "hull_gangway": "none", "house_wall": "painted", "house_roof": "bare"})),
    "river_ferry": (19, 40, {"river_ferry_house"}, ("ramp_aft", "ramp_fore", "door", "radar"), ({"hull_traffic": "full"}, {"hull_traffic": "empty", "hull_ramps": "fore", "hull_people": "none", "house_helm": "no"})),
    "fire_boat": (18, 32, {"fire_boat_house", "craft_screws"}, ("monitor_p", "monitor_top_barrel", "radar", "door"), ({"hull_monitors": "running", "house_monitors": "running"}, {"hull_people": "none", "house_helm": "no"})),
    "sloop": (5.5, 9, set(), ("rudder", "prop"), ({"hull_people": "full", "hull_hood": "up"}, {"hull_people": "none"})),
    "open_boat": (4.4, 7, set(), ("engine", "engine_prop"), ({"hull_people": "two", "hull_helm": "console", "hull_engine": "60", "hull_load": "crates"}, {"hull_people": "none"})),
    "rowing_boat": (3.4, 5.5, set(), ("oar_p", "oar_s"), ({"hull_people": "two"}, {"hull_oars": "in", "hull_finish": "paint"})),
    "sailing_dinghy": (3.4, 5, set(), ("rig", "rudder"), ({}, {"hull_sails": "down", "hull_people": "none"})),
    "kayak": (3.2, 5.2, set(), ("paddle",), ({}, {"hull_people": "none"})),
    "canoe": (4.2, 6, set(), ("paddle_aft", "paddle_fore"), ({}, {"hull_people": "none"})),
    "paddle_board": (2.8, 4.3, set(), ("paddle",), ({}, {"hull_people": "none"})),
    "jet_craft": (2.8, 3.8, set(), ("bars", "jet"), ({}, {"hull_people": "none"})),
}


def spec(name, more):
    sp = C.new("small", design=name)
    return C.change(sp, **more) if more else sp


@functools.lru_cache(maxsize=40)
def _made(name, level, more):
    return bake.model(spec(name, json.loads(more)), level)


def made(name, level="near", **more):
    return _made(name, level, json.dumps(more))


@pytest.mark.parametrize("name", list(BOATS))
def test_triangles_also_with_the_heaviest_set_up(name):
    _a, longest, _s, _m, (heavy, _empty) = BOATS[name]
    for lv, most in MOST.items():
        for m in (made(name, lv), made(name, lv, length=longest, **heavy)):
            assert bake.triangles(m) <= most, (lv, bake.triangles(m))
            for p in m.parts:
                assert np.isfinite(p.V).all() and np.isfinite(p.N).all(), (lv, p.name)


@pytest.mark.parametrize("name", list(BOATS))
def test_she_floats_at_her_weight_at_every_length(name):
    a, c, stands, *_ = BOATS[name]
    for more in ({}, {"length": a}, {"length": (a + c) / 2}, {"length": c}):
        sp = spec(name, more)
        lay = F.FRAME.layout(sp)
        assert not lay.clashes, (more, lay.clashes)
        assert stands <= {p.module.id for p in lay.puts}, more                                          # nothing left out because it does not fit
        tonnes = C.design(name).floats(sp)
        tonnes = tonnes.weight if hasattr(tonnes, "weight") else tonnes["weight"]
        m = bake.model(sp, "light")
        w = Hull(*[np.asarray(q) for q in m.hull]).at(0.0)
        got = w.weight if hasattr(w, "weight") else w["weight"]
        assert (got / 1000 if got > 5 * tonnes else got) == pytest.approx(tonnes, rel=.10), more


@pytest.mark.parametrize("name", list(BOATS))
def test_the_hull_is_one_closed_body(name):
    import manifold3d as m3
    V, T = made(name, "close").hull
    m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
    assert m.status() == m3.Error.NoError and m.volume() > 0


@pytest.mark.parametrize("name", list(BOATS))
def test_what_moves_has_a_node_and_the_set_ups_differ(name):
    *_, words, setups = BOATS[name]
    m = made(name, **setups[0])
    nodes = {p.node for p in m.parts}
    for n, q in m.moves.items():
        assert n in nodes, n
        assert q.on == "body" or q.on in m.moves, n
    for w in words:
        assert any(w in n for n in m.moves), (w, sorted(m.moves))
    empty = made(name, **setups[1])
    assert abs(bake.triangles(empty) - bake.triangles(m)) > 100
    if setups[1].get("hull_people") == "none" and name not in ("beam_trawler", "fishing_cutter"):
        assert "PERSON" not in {p.name for p in empty.parts}


@pytest.mark.parametrize("name", ["sloop", "open_boat", "rowing_boat", "canoe", "kayak", "sailing_dinghy", "tour_boat"])
def test_nobody_and_nothing_sticks_out_through_an_open_boats_skin(name):
    """People, benches and gear under the gunwale stay inside her planking, at her shortest too."""
    from importlib import import_module
    mod = {"sloop": ("boat_open_boats", "SLOOP"), "open_boat": ("boat_open_boats", "OPEN"), "rowing_boat": ("boat_open_boats", "ROW"), "canoe": ("boat_sports", "CANOE"), "kayak": ("boat_sports", "KAYAK"),
           "sailing_dinghy": ("boat_sports", "DINGHY"), "tour_boat": ("boat_river", "TOUR")}[name]
    d = getattr(import_module(f"fresing_render.core.boats.ship_parts.{mod[0]}"), mod[1])
    for more in ({}, {"length": BOATS[name][0]}, BOATS[name][4][0]):
        sp = spec(name, more)
        lay = F.FRAME.layout(sp)
        b = _craft.Lay(d, lay.length if hasattr(lay, "length") else lay.figures()["length"], lay.figures()["beam"])
        for p in made(name, "close", **more).parts:
            if not p.name.startswith(("PERSON", "BENCH", "CUSHION", "BACK REST", "THWART", "TABLE", "PACK", "CRATE", "FUEL TANK", "CONSOLE", "RIB", "SEAT", "FOREDECK", "BAILER", "ROPE", "HOSE", "COIL")) or p.name.startswith("ROPE FENDER"):
                continue
            for x, y, z in p.V[::3]:
                f = b.f(x)
                if not .15 < f < d.size[0] - .1 or z > b.on(1, f)[1] - .02:
                    continue
                assert abs(y) < b.side(f, z) + .012, (more, p.name, round(float(f), 2), round(float(y), 3), round(float(z), 3))
                assert z > b.on(len(d.lines) - 1, f)[1] - .01, (more, p.name, "under her keel", round(float(f), 2), round(float(z), 3))


def test_hands_are_on_the_paddle_and_the_blade_is_in_the_water():
    for name, node in (("canoe", "paddle_fore"), ("canoe", "paddle_aft"), ("kayak", "paddle"), ("paddle_board", "paddle"), ("rowing_boat", "oar_p"), ("rowing_boat", "oar_s")):
        V = np.concatenate([p.V for p in made(name, "close").parts if p.node == node])
        assert -.75 < V[:, 2].min() < -.01, (name, node, V[:, 2].min())


def test_she_shows_the_lights_of_what_she_does():
    lamps = lambda name, **q: {(p.kind, p.function) for p in made(name, "close", **q).lamps}                # noqa: E731
    for name in ("beam_trawler", "river_ferry"):
        got = {k for k, _f in lamps(name)}
        assert {"round_green", "round_white", "side_red", "side_green", "stern"} <= got, name
    assert {"side_red", "side_green", "round_white"} <= {k for k, _f in lamps("open_boat")}
    assert {"masthead", "side_red", "side_green", "stern"} <= {k for k, _f in lamps("motor_yacht")}


def test_a_longer_boat_gets_more_not_bigger_things():
    n = lambda name, L, word: sum(p.name == word for p in made(name, "near", length=L).parts)                 # noqa: E731
    size = lambda name, L, word: np.ptp(np.concatenate([p.V for p in made(name, "near", length=L).parts if p.name.startswith(word)]), 0)       # noqa: E731
    assert n("tour_boat", 27, "TABLE") > n("tour_boat", 14, "TABLE")
    assert n("houseboat", 25, "SOLAR PANEL") > n("houseboat", 12, "SOLAR PANEL")
    assert np.allclose(size("fire_boat", 18, "MONITOR PLATFORM"), size("fire_boat", 32, "MONITOR PLATFORM"), atol=.002)
    assert np.allclose(size("harbour_launch", 7, "TARGA"), size("harbour_launch", 10, "TARGA"), atol=.002)


@pytest.mark.parametrize("name", list(BOATS))
def test_no_piece_runs_away_from_her(name):
    """A size taken for a share of a wall once gave the houseboat a window bar 270 m long."""
    for lv in ("close", "near", "light"):
        m = made(name, lv)
        hull = np.concatenate([p.V for p in m.parts if p.name.startswith("HULL")])
        reach = np.abs(hull[:, 0]).max() * 1.3 + 1.0
        for p in m.parts:
            assert np.abs(p.V[:, 0]).max() < reach and np.abs(p.V[:, 1]).max() < reach, (lv, p.name)


@pytest.mark.parametrize("name", ["sloop", "open_boat", "rowing_boat", "canoe", "sailing_dinghy", "harbour_launch"])
def test_her_stern_has_no_hole(name):
    """A stern that leans in lower down was once cut open by the hollow behind it (the sloop, the rowing boat): seen from behind, her own skin stands before whatever is inside."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    skin = [p for p in made(name, "close").parts if p.name.startswith("HULL")]
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in skin]).tolist(), np.concatenate([p.T + n for p, n in zip(skin, np.cumsum([0, *[len(p.V) for p in skin]]))]).tolist())
    back = min(p.V[:, 0].min() for p in skin)
    seen = 0
    for z in np.arange(.0, .40, .03):
        for y in (0, .04, .15, .3, -.3):
            hit = tree.ray_cast(Vector((back - 1, y, z)), Vector((1, 0, 0)))
            if hit[0] is not None and hit[1].z < .8 and abs(y) < .2 * np.ptp(skin[0].V[:, 1]):
                seen += 1
                assert hit[0].x < back + (.45 if name != "canoe" else 1.2), (y, z, tuple(hit[0]))
    assert seen > 15


@pytest.mark.parametrize("name", ["canoe", "kayak"])
def test_a_paddle_goes_over_her_side(name):
    """Its shaft runs outside her, never through her."""
    m = made(name, "close")
    hull = inside_of([p for p in m.parts if p.name.startswith("HULL")])
    for node in {p.node for p in m.parts if p.node.startswith("paddle")}:
        shaft = np.concatenate([p.V[p.T].mean(1) for p in m.parts if p.node == node and p.name.startswith("OAR")])
        assert not hull(shaft).any(), node


def inside_of(skin):
    """-> inside(points): which lie inside the closed skin (rays to one side, counted)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in skin]).tolist(), np.concatenate([p.T + n for p, n in zip(skin, np.cumsum([0, *[len(p.V) for p in skin]]))]).tolist())

    def inside(P):
        out = []
        for q in P:
            n, d, q = 0, Vector((.013, .017, 1)).normalized(), Vector(q)
            while (h := tree.ray_cast(q, d))[0] is not None:
                n, q = n + 1, h[0] + d * 1e-5
            out.append(n % 2 == 1)
        return np.array(out)
    return inside
