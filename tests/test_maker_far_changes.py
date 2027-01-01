"""0820c – Compare changing one building with rebuilding the site."""

SECS = 131      # until a run has recorded it (task 1022)

import json

import bpy
import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.pccheck import estate
from test_maker_far import faces_of, fresh, mods, near, site
from test_maker_far import _registered  # noqa: F401 – autouse fixture

SPLIT_FROM = "test_maker_far"


def state_of(scene):
    _MF, MW, LF = mods()
    img = bpy.data.images.get(LF.FL.MAP_IMAGE) if hasattr(LF.FL, "MAP_IMAGE") else None
    lamp = MW.lamp_object(scene)
    n = len(lamp.data.vertices)
    co = np.empty(n * 3, np.float32)
    lamp.data.vertices.foreach_get("co", co)
    return {"names": sorted(MW.objects(scene)), "faces": faces_of(scene),
            "problems": sorted(repr(p) for p in MW.checked(scene)),
            "lamps": np.array(sorted(map(tuple, co.reshape(-1, 3).round(3)))),
            "map": LF.MAP[scene.name][3].copy() if scene.name in LF.MAP else None}


CHANGES = {
    "eaves": lambda MW, sc: MW.set_room(sc, "b2r1", eaves=5.0),
    "roof": lambda MW, sc: MW.set_room(sc, "b3r1", roof="pitched", pitch=12.0),
    "a door wider": lambda MW, sc: MW.set_opening(sc, "b4o1", width=2.8),
    "a door more": lambda MW, sc: MW.add_opening(sc, "b5wCD", 6.0, "roller"),
    "a door less": lambda MW, sc: MW.remove_opening(sc, "b1o2"),
    "moved": lambda MW, sc: __import__("fresing_render.blender.maker_site", fromlist=["x"]).move(
        sc, next(b.id for b in __import__("fresing_render.blender.maker_site", fromlist=["x"]).buildings(sc)
                 if "b6r1" in b.rooms), 2.0, -1.0, 10.0),
}


@pytest.mark.parametrize("what", list(CHANGES))
def test_one_change_gives_what_a_fresh_build_gives(what):
    MF, MW, LF = mods()
    sc = site()
    MW.checked(sc)
    kept = {n: ob.data.as_pointer() for n, ob in MW.objects(sc).items()}
    CHANGES[what](MW, sc)
    assert MW.TIMES["short"] and MW.TIMES["changed"] == 1, MW.TIMES
    assert {n: ob.data.as_pointer() for n, ob in MW.objects(sc).items()} == kept
    a = state_of(sc)
    ws = W.from_data(W.to_data(MW.get(sc)))
    sc = fresh()
    MW.new_from(sc, ws)
    b = state_of(sc)
    assert a["names"] == b["names"]
    assert near(a["faces"], b["faces"])
    assert a["problems"] == b["problems"]
    assert a["lamps"].shape == b["lamps"].shape and np.abs(a["lamps"] - b["lamps"]).max() < 2e-3
    assert a["map"] is not None and a["map"].shape == b["map"].shape
    assert np.abs(a["map"].astype(float) - b["map"].astype(float)).max() < 1e-4


def test_a_copy_is_what_reading_the_settings_again_gives():
    ws = estate.workshop(3)
    ws.yards = [{"id": "y1", "points": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]], "surface": "concrete", "plane": [0.0, 0.0, 0.0]}]
    a, b = W.duplicate(ws), W.from_data(W.to_data(ws))
    assert json.dumps(W.to_data(a), sort_keys=True) == json.dumps(W.to_data(b), sort_keys=True)
    a.rooms[0].more["looks"] = {}
    a.walls[0].thickness = 9.0
    a.nodes.clear()
    assert ws.rooms[0].more["looks"] and ws.walls[0].thickness != 9.0 and ws.nodes


# ------------------------------------------------------------------------------------------------- apart, together again
