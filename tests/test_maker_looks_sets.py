"""Task 0820b in Blender: a set of looks on the workshop and on one building of an estate, Shuffle, the rails and the solar
panels coming and going with their look, the doors and the Weather row with it (``blender/maker_looks.put_set``,
``shuffle_set``; ``ui_maker_looks``). Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_looks_sets.py
"""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.core import workshop_sets as WS  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    _ML().hook()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


def _ML():
    from fresing_render.blender import maker_looks
    return maker_looks


def _scene(ws):
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    _MW().new_from(bpy.context.scene, ws)
    return bpy.context.scene


def _two():
    """A hall with a roller and a door, and a second building 20 m beside it with a gate."""
    ws = W.rectangle(24.0, 15.0, eaves=6.0, roof="pitched", doors=False)
    ws.rooms[0].steel, ws.rooms[0].columns = "rafters", "walls"
    ws.add_opening("wAB", 6.0, "roller", width=4.0, height=4.2)
    ws.add_opening("wAB", 14.0, "door", width=1.0, height=2.1)
    for k, p in {"P": (44, 0), "Q": (56, 0), "R": (56, 9), "S": (44, 9)}.items():
        ws.add_node(*p, nid=k)
    walls = [ws.add_wall(a, b, 0.3) for a, b in ("PQ", "QR", "RS", "SP")]
    other = next(r for r in ws.rooms if "P" in r.nodes)
    other.eaves, other.roof = 5.0, "pitched"
    ws.add_opening(walls[0].id, 5.0, "gate", width=3.0, height=3.0)
    return ws, ws.rooms[0].id, other.id


def _look(ob):
    """What each face of an object wears: (key, age) per face."""
    mi = np.empty(len(ob.data.polygons), np.int32)
    ob.data.polygons.foreach_get("material_index", mi)
    mats = ob.data.materials
    return [(mats[i]["fr_ws_key"], mats[i]["fr_ws_age"]) if i < len(mats) and mats[i] is not None
            and "fr_ws_key" in mats[i] else None for i in mi.tolist()]


def _state(sc):
    out = {n: (len(ob.data.vertices), tuple(_look(ob))) for n, ob in _MW().objects(sc).items()}
    out.update({"door " + ob["fr_ws_door_key"] if "fr_ws_door_key" in ob else ob.name: tuple(_look(ob))
                for ob in _ML().door_pieces(sc)})
    return out


def _as_wanted(sc):
    """Every face of every part wears what the core says for it."""
    MW = _MW()
    ws = MW.get(sc)
    ctx = WL.Context(ws)
    parts = W.parts(ws, detail=MW.detail(sc))
    obs = MW.objects(sc)
    leaves = {n for n in parts if n.endswith(" leaf")}           # the doors are models of their own
    assert set(obs) == set(parts) - leaves
    for name, part in parts.items():
        if name in leaves:
            continue
        got = _look(obs[name])
        assert len(got) == len(part.K)
        for g, k, m in zip(got, part.K, part.M):
            r = ctx.face(name, k, m)
            assert g == (r.key, r.age or ws.weather), (name, k, m)


@pytest.mark.parametrize("sid", [s.id for s in WS.SETS])
def test_one_click_dresses_the_whole_workshop(sid):
    ws, _one, _other = _two()
    sc = _scene(ws)
    v = _ML().put_set(sc, sid)
    assert _MW().get(sc).weather == v["age"]
    _as_wanted(sc)
    doors = {x for ob in _ML().door_pieces(sc) for x in _look(ob) if x is not None}
    assert {age for _k, age in doors} == {v["age"]}
    leaf = [k for k, _a in doors if k != "hardware"]
    assert leaf and {k.split(":")[1] for k in leaf} == {
        WL.resolve("leaf", f"{v['hinged']} {v['door']}").key.split(":")[1]}


def test_shuffle_and_back_gives_the_same_hall():
    ws, _one, _other = _two()
    sc = _scene(ws)
    ML = _ML()
    ML.put_set(sc, "shipyard", 3)
    first = _state(sc)
    seen = [first]
    for want in (4, 5, 6):
        assert ML.shuffle_set(sc) == want
        _as_wanted(sc)
        seen.append(_state(sc))
    assert all(a != b for i, a in enumerate(seen) for b in seen[i + 1:])
    ML.put_set(sc, "shipyard", 3)
    assert _state(sc) == first


def test_one_building_of_the_estate_and_the_weather_row():
    from fresing_render.blender import ui_maker_looks as UL
    ws, one, other = _two()
    sc = _scene(ws)
    before = _state(sc)
    ML, MW = _ML(), _MW()
    v = ML.put_set(sc, "brickworks", 3, rooms=[other])
    assert v["age"] == "old" and MW.get(sc).weather == "used"
    _as_wanted(sc)
    now = _state(sc)
    mine = {f"wall {w.id}" for w in ws.walls if w.a in "PQRS" and w.b in "PQRS"}
    for name, was in before.items():
        if name.endswith(" " + one) or name.startswith("wall ") and name not in mine:
            assert now[name] == was, name
    ages = {a for ob in ML.door_pieces(sc) for x in _look(ob) if x is not None for a in x[1:]}
    assert ages == {"used", "old"}                          # the gate is the old building's
    # the Weather row is the whole estate's again – also when it is clicked on the word that stands
    UL.set_weather(sc, "used")
    assert not WL.own_ages(MW.get(sc))
    _as_wanted(sc)
    assert {a for ob in ML.door_pieces(sc) for x in _look(ob) if x is not None for a in x[1:]} == {"used"}
    # one more change of the first building does not touch the second one's looks
    kept = _state(sc)
    MW.set_opening(sc, ws.openings[1].id, at=16.0)
    _as_wanted(sc)
    after = _state(sc)
    assert {n: after[n] for n in mine} == {n: kept[n] for n in mine}


def test_rails_and_solar_panels_come_and_go_with_their_look():
    from fresing_render.blender import ui_maker_looks as UL
    ws, one, _other = _two()
    sc = _scene(ws)
    MW = _MW()
    before = _state(sc)
    assert UL.set_choice(sc, "lining", "wAB", "steel_rails") == "rebuilt"
    assert "rails wAB" in MW.objects(sc)
    assert UL.set_choice(sc, "roof", one, "roof_solar") == "rebuilt"
    assert f"solar {one}" in MW.objects(sc)
    _as_wanted(sc)
    assert UL.same_for_every_wall(sc, "wAB")
    assert len([n for n in MW.objects(sc) if n.startswith("rails ")]) == 8
    _as_wanted(sc)
    for w in ws.walls:
        UL.set_choice(sc, "lining", w.id, "")
    UL.set_choice(sc, "roof", one, "")
    assert _state(sc) == before


def test_a_new_floor_reads_the_wear_map():
    from fresing_render.blender import floor_looks as FL
    ws, one, _other = _two()
    sc = _scene(ws)
    for look in ("floor_tiles", "wood_blocks", "concrete_worn", "concrete_stained", "concrete_patched"):
        _MW().set_room(sc, one, floor=look)
        ob = _MW().objects(sc)[f"floor {one}"]
        mat = next(m for m in ob.data.materials if m is not None and str(m.get("fr_ws_key", "")).startswith(look))
        assert any(n.type == "TEX_IMAGE" and n.image and n.image.name.startswith(FL.WEAR_IMAGE)
                   for n in mat.node_tree.nodes), look


def test_the_first_floors_kept_their_nodes():
    """0820b gave ``used_floor`` new settings: without them the concrete is node for node the one before."""
    ML = _ML()
    from fresing_render.blender import floor_looks as FL
    _scene(W.example())
    trees = []
    for more in ({}, {"stains": 1.0, "patches": 1.0, "clouds": 1.0}):
        mat = bpy.data.materials.new("floor test")
        mat.use_nodes = True
        t = ML.T(mat)
        from fresing_render.blender.maker_looks_floors import _NT
        FL.used_floor(_NT(t), (0.3, 0.3, 0.3), fast=False, wear_map=FL.WEAR_IMAGE, **more)
        trees.append([(n.bl_idname, [tuple(s.default_value) if hasattr(s.default_value, "__len__") else s.default_value
                                     for s in n.inputs if hasattr(s, "default_value")]) for n in mat.node_tree.nodes])
    assert trees[0] == trees[1]
