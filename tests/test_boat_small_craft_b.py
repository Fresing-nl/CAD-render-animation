"""Further checks of 0892f small boats, split to keep the groups short."""

SECS = 187      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from test_boat_small_craft import BOATS, made, spec
from fresing_render.core.boats import bake, ship_frame as F
from fresing_render.core.boats.ship_parts import _craft

SPLIT_FROM = "test_boat_small_craft"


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
