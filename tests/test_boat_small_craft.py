"""Task 0892f: fishing, leisure and inland small craft – triangles per level, weight, sizes, set-ups, what moves, nothing through her skin."""

SECS = 201      # until a run has recorded it (task 1022)
import functools
import json

import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from fresing_render.core import boats as C
from fresing_render.core.boats import bake, ship_frame as F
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
