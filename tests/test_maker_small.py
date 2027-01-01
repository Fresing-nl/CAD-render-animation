"""Task 0860c: the small things outside in the scene (``blender/maker_looks_small.py``): their colours, their lamps from dusk,
the switch, a lamp moved in place while a door moves, everything gone with None and with the workshop. Blender as a module.

    ~/venv/bin/python -m pytest -q tests/test_maker_small.py
"""

from __future__ import annotations

SECS = 141      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import lamps as LC  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_wall_fittings as S  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import lamps, maker_looks, maker_looks_small, maker_workshop
    return maker_workshop, maker_looks_small, lamps, maker_looks


@pytest.fixture
def scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW = _mods()[0]
    MW.forget()
    ws = G.make("machine", "S", 3).ws
    S.put(ws, "some")
    MW.new_from(sc, ws)
    return sc


def change(sc, ws, **what):
    MW = _mods()[0]
    was = set(W.part_names(MW.get(sc), detail=MW.detail(sc)))
    MW.rebuild(sc, ws, W.changes(ws, **what), was)


def _colours(ob):
    mi = np.empty(len(ob.data.polygons), np.int32)
    ob.data.polygons.foreach_get("material_index", mi)
    return {ob.data.materials[i].name for i in set(mi.tolist())}


def test_colours_and_the_weather(scene):
    MW, _ML, _BL, looks = _mods()
    ob = MW.objects(scene)["small r1"]
    used = _colours(ob)
    assert len(used) >= 6 and all(bpy.data.materials[n].get("fr_ws_key") for n in used)
    n = len(ob.data.polygons)
    looks.set_weather(scene, "old" if MW.get(scene).weather != "old" else "new")
    assert len(ob.data.polygons) == n and len(_colours(ob)) == len(used)
    assert sum(a != b for a, b in zip(sorted(used), sorted(_colours(ob)))) >= 4


def test_lamps_from_dusk_their_switch_and_none(scene):
    MW, ML, BL, _l = _mods()
    (name, ob), = ML.carriers(scene).items()
    assert name == "small r1" and len(BL.lamps_of(ob)) == len(S.lamps(MW.get(scene))[name])
    assert ob[LC.prop("work")] == LC.DUSK and ob[LC.prop("deck")] == LC.DUSK
    assert ob in ML.web_objects(scene)
    real = [o for o in scene.objects if BL.LIGHT in o]
    assert len(real) == len(BL.lamps_of(ob))
    ws = MW.copy(scene)
    S.put(ws, lamps="off")
    change(scene, ws, room="r1")
    assert ML.carriers(scene)[name] == ob and ob[LC.prop("work")] == LC.OFF
    ws = MW.copy(scene)
    S.put(ws, "none")
    change(scene, ws, room="r1")
    assert not ML.carriers(scene) and "small r1" not in MW.objects(scene)
    assert not [o for o in scene.objects if BL.LIGHT in o or BL.GLOW in o]


def test_a_moved_door_moves_its_lamp_without_a_new_object(scene):
    MW, ML, BL, _l = _mods()
    ob = ML.carriers(scene)["small r1"]
    before = {o.name for o in scene.objects}
    ws = MW.copy(scene)
    o = next(o for o in ws.openings if o.kind == "door")
    o.at += 0.05
    change(scene, ws, opening=o.id)
    assert {o.name for o in scene.objects} == before and ML.carriers(scene)["small r1"] == ob
    want = S.lamps(MW.get(scene))["small r1"]
    mid = np.array(ob.location)
    got = [np.array(p.at) + mid for p in BL.lamps_of(ob)]
    assert np.allclose(got, [q[1] for q in want], atol=1e-4)
    fresh = BL.mesh_of("fresh", BL.lamps_of(ob), "near" if len(got) <= ML.NEAR else "light")       # as made anew
    a, b = (np.array([v.co[:] for v in me.vertices]) for me in (ob.data, fresh))
    assert np.allclose(a, b, atol=1e-4)
    for i, light in ((list(o[BL.LIGHT])[0], o) for o in scene.objects if BL.LIGHT in o and o.type == "LIGHT"):
        assert np.linalg.norm(np.array(light.location) - np.array(BL.lamps_of(ob)[i].at)) < 0.15


def test_the_sign_shows_a_picture_and_all_goes_with_the_workshop(scene, tmp_path):
    from fresing_render.core import brand
    MW, ML, BL, _l = _mods()
    path = str(tmp_path / "logo.png")
    brand.write_png(path, np.ones((20, 60, 4), np.float32))
    ratio = ML.sign_picture(path)
    assert abs(ratio - 3.0) < 1e-6
    ws = MW.copy(scene)
    S.put(ws, sign={"logo": ratio})
    change(scene, ws, room="r1")
    ob = MW.objects(scene)["small r1"]
    assert ML.LOGO in _colours(ob)
    assert next(n for n in bpy.data.materials[ML.LOGO].node_tree.nodes if n.type == "TEX_IMAGE").image.packed_file
    MW.remove(scene)
    assert not ML.carriers(scene) and not [o for o in scene.objects if BL.LIGHT in o or BL.GLOW in o]
