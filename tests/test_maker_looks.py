"""Task 0621a: the workshop's looks in Blender (blender/maker_looks.py) – every look builds, one material per key (a
second build reuses them), the camera-ray gate's two branches, the slots after ``after`` (``material_index`` in range,
``validate`` changes nothing), and a workshop built through 0620a's path wears the looks, not the stand-ins.
Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_looks.py
"""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    _ML().hook()                       # 0620's own tests may have cleared the hooks in this process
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


def _scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    return bpy.context.scene


def _ours():
    return [m for m in bpy.data.materials if m.name.startswith(_ML().PREFIX)]


def _faces(ob):
    me = ob.data
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    return mi


def _kind_of_field():
    """One surface kind per choice field (the kind whose own field it is)."""
    out = {}
    for kind, fld in WL.FIELD.items():
        out.setdefault(fld, kind)
    out["marking"] = None
    return out


# ------------------------------------------------------------------------------------------------ the recipes

def test_the_families_give_every_recipe_once():
    rec = _ML().recipes()
    wanted = {lk.recipe for lk in WL.LOOKS} | {lk.recipe for lk in WL.FIXED.values()} | set(WL.ROOF_RECIPES.values())
    wanted |= {lk.recipe for lk in WL.YARD.values()}                             # task 0630b: yards and aprons
    assert wanted == set(rec), (wanted - set(rec), set(rec) - wanted)


def test_every_look_builds_in_every_place_it_fits():
    _scene()
    ML = _ML()
    by_field = _kind_of_field()
    built = 0
    for lk in WL.LOOKS:
        for fld in lk.fits:
            kind = by_field.get(fld)
            if kind is None:            # a marking (0624): built straight from its look
                res = WL.Resolved("floor", lk, WL.colour_of("", lk), lk.id)
            else:
                res = WL.resolve(kind, lk.id)
                assert not res.note, (lk.id, kind, res.note)
            for age in W.WEATHERS:
                m = ML.material(res, age)
                out = [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"]
                assert out and out[0].inputs["Surface"].is_linked, (lk.id, age)
                assert m["fr_ws_key"] == res.key and m["fr_ws_age"] == age
                built += 1
    # every surface kind's standard too (the fixed looks: frames, columns, lamps, flashings …)
    for kind in W.KIND_IDS:
        for eaves in (2.6, 8.0):
            m = ML.material(WL.resolve(kind, "", eaves=eaves))
            assert m.node_tree.nodes.get("Material Output") or any(
                n.type == "OUTPUT_MATERIAL" for n in m.node_tree.nodes)
    assert built > 60


def test_one_material_per_key_and_a_second_build_reuses_it():
    _scene()
    ML = _ML()
    rgb = WL.colour_of("RAL 5010", WL.LOOK["trapezoid"])
    hexed = "#" + "".join(f"{round(x * 255):02x}" for x in rgb)
    a = ML.material(WL.resolve("wall_out", "trapezoid RAL 5010"))
    b = ML.material(WL.resolve("wall_out", f"trapezoid {hexed}"))      # RAL 5010 written as its colour
    c = ML.material(WL.resolve("reveal", "trapezoid RAL 5010"))      # a reveal follows its wall's look
    assert WL.resolve("wall_out", "trapezoid RAL 5010").key == WL.resolve("wall_out", f"trapezoid {hexed}").key
    assert a is b
    assert c is not a                                                # but it is another key (its own look)
    n = len(bpy.data.materials)
    assert ML.material(WL.resolve("wall_out", "trapezoid RAL 5010")) is a and len(bpy.data.materials) == n
    # the same sheet on a roof is a material of its own
    r = ML.material(WL.resolve("roof_out", "trapezoid RAL 5010"))
    assert r is not a and r["fr_ws_key"].endswith("/roof")
    # weather words name their own materials
    assert ML.material(WL.resolve("wall_out", "trapezoid RAL 5010"), "old") is not a


def test_a_material_once_made_is_kept_as_it_is():
    _scene()
    ML = _ML()
    m = ML.material(WL.resolve("wall_out", "sandwich"))
    m.node_tree.nodes.new("ShaderNodeValue").name = "the user's own node"
    m2 = ML.material(WL.resolve("wall_out", "sandwich"))
    assert m2 is m and m2.node_tree.nodes.get("the user's own node") is not None
    assert m2["fr_ws_version"] == ML.VERSION


def test_the_camera_ray_gate_and_without_it():
    ML = _ML()
    was = ML.GATE
    try:
        for gate in (True, False):
            _scene()
            ML.GATE = gate
            m = ML.material(WL.resolve("wall_out", "sandwich"))
            gnode = m.node_tree.nodes.get("FR gate")
            paths = [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeLightPath"]
            if gate:
                assert gnode is not None and gnode.bl_idname == "ShaderNodeMixShader"
                assert gnode.inputs[0].links[0].from_socket.name == "Is Camera Ray"
                out = next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
                assert out.inputs["Surface"].links[0].from_node == gnode
            else:
                assert gnode is None and not paths
            # glass and the lamps' glow are never gated (they let the same light through either way)
            g = ML.material(WL.resolve("glass", ""))
            assert g.node_tree.nodes.get("FR gate") is None
    finally:
        ML.GATE = was


def test_the_plain_baseline():
    _scene()
    ML = _ML()
    p = ML.material(WL.resolve("wall_out", "sandwich"), plain=True)
    assert p.name == ML.PREFIX + "plain wall_out" and p.node_tree.nodes.get("FR gate") is None
    assert len(p.node_tree.nodes) <= 3
    # the lights stay as in the looks
    glass = ML.material(WL.resolve("glass", ""), plain=True)
    assert len(glass.node_tree.nodes) > 3


# --------------------------------------------------------------------------------------- 0620a's path

def test_a_workshop_built_through_0620s_path_wears_the_looks():
    sc = _scene()
    MW = _MW()
    MW.set_detail(sc, "FULL") if MW.detail(sc) != "full" else None
    MW.new_from(sc, W.example())
    obs = MW.objects(sc)
    assert obs and any(n.startswith("flashings ") for n in obs)
    parts = W.parts(MW.get(sc), detail=MW.detail(sc))
    ctx = WL.Context(MW.get(sc))
    for name, ob in obs.items():
        me = ob.data
        mi = _faces(ob)
        assert mi.size and mi.max() < len(me.materials), name
        before = mi.copy()
        me.validate(clean_customdata=False)
        assert np.array_equal(_faces(ob), before), f"validate clamped the slots of {name}"
        part = parts[name]
        for f, (k, m) in enumerate(zip(part.K, part.M)):
            mat = me.materials[mi[f]]
            assert "fr_ws_key" in mat, f"{name}: face {f} ({k}) wears the stand-in {mat.name}"
            assert mat["fr_ws_key"] == ctx.face(name, k, m).key, (name, k, m)
    # the hall's roof is sheet, the shop's flat roof bitumen; a plinth is concrete
    def keys(name, kind):
        mats = obs[name].data.materials
        return {mats[i]["fr_ws_key"] for i, k in zip(_faces(obs[name]), parts[name].K) if k == kind}
    assert all(k.startswith("trapezoid") for k in keys("roof hall", "roof_out"))
    assert {k.split(":")[0] for k in keys("roof shop", "roof_out")} == {"bitumen"}


def test_a_change_reuses_the_materials_and_adds_no_slot():
    sc = _scene()
    MW, ML = _MW(), _ML()
    MW.new_from(sc, W.example())
    n_mat = len(bpy.data.materials)
    slots = ML.SLOTS_CHANGED[0], MW.SLOTS_CHANGED[0]
    ws = MW.get(sc)
    w = ws.walls[0]
    MW.set_wall(sc, w.id, thickness=w.thickness + 0.05)
    room = ws.rooms[0]
    MW.set_room(sc, room.id, eaves=room.eaves + 0.5)
    assert len(bpy.data.materials) == n_mat
    assert (ML.SLOTS_CHANGED[0], MW.SLOTS_CHANGED[0]) == slots
    assert ML.TIMES["objects"] >= 1


def test_a_new_choice_gets_its_look_and_a_choice_not_ours_keeps_the_stand_in():
    sc = _scene()
    MW = _MW()
    MW.new_from(sc, W.example())
    wid = MW.get(sc).walls[0].id
    MW.set_wall(sc, wid, material="trapezoid RAL 5010")
    ob = MW.objects(sc)[f"wall {wid}"]
    part = W.parts(MW.get(sc), detail=MW.detail(sc), only={f"wall {wid}"})[f"wall {wid}"]
    outs = {ob.data.materials[i]["fr_ws_key"] for i, k in zip(_faces(ob), part.K) if k == "wall_out"}
    assert outs == {WL.resolve("wall_out", "trapezoid RAL 5010").key}
    # a choice that names no look of ours (an own material, later): the stand-in of 0620 stays
    MW.set_wall(sc, wid, material="my_own_cladding")
    ob = MW.objects(sc)[f"wall {wid}"]
    mats = {ob.data.materials[i] for i, k in zip(_faces(ob), part.K) if k == "wall_out"}
    assert len(mats) == 1 and _MW().KIND_TAG in next(iter(mats))


def test_the_weather_restyles_every_part():
    sc = _scene()
    MW, ML = _MW(), _ML()
    MW.new_from(sc, W.example())
    ML.set_weather(sc, "old")
    assert MW.get(sc).weather == "old"
    ages = {ob.data.materials[i]["fr_ws_age"] for ob in MW.objects(sc).values() for i in set(_faces(ob).tolist())}
    assert ages == {"old"}
    with pytest.raises(W.WorkshopError):
        ML.set_weather(sc, "rusty")
    ML.set_weather(sc, "new")
    ages = {ob.data.materials[i]["fr_ws_age"] for ob in MW.objects(sc).values() for i in set(_faces(ob).tolist())}
    assert ages == {"new"}


# ------------------------------------------------------------------------------------- task 0725: the doors' weather

def _door_ages(sc):
    ML = _ML()
    out = set()
    for ob in ML.door_pieces(sc):
        mats = ob.data.materials
        for i in set(_faces(ob).tolist()):
            m = mats[i] if i < len(mats) else None
            if m is not None and "fr_ws_key" in m:
                out.add(m["fr_ws_age"])
    return out


def test_the_weather_reaches_every_door_and_a_door_made_later():
    """0666 B 0621a-1 / -2: New / Used / Old reached the workshop's own parts, never the doors (models of their own) –
    and the weather check did not look at them."""
    from fresing_render.blender import ui_maker_looks as UL
    sc = _scene()
    MW, ML = _MW(), _ML()
    MW.new_from(sc, W.example())
    assert ML.door_pieces(sc), "the example's rollers and doors are made as models"
    assert _door_ages(sc) == {"used"}
    for weather in ("old", "new", "used", "old"):
        UL.set_weather(sc, weather)
        assert _door_ages(sc) == {weather}, weather
        assert f"weather {UL.WEATHER_WORDS[weather][0]}" in UL.check_test(sc)
    # a door made later wears the weather that stands (the hook runs after every build)
    ws = MW.get(sc)
    n = len(ML.door_pieces(sc))
    MW.add_opening(sc, ws.walls[0].id, 3.0, kind="door")
    assert len(ML.door_pieces(sc)) > n
    assert _door_ages(sc) == {"old"}
    # the check fails when a door keeps another weather (as every door did before 0725)
    piece = ML.door_pieces(sc)[0]
    ML.dress(piece, "new")
    with pytest.raises(RuntimeError, match="a door"):
        UL.check_test(sc)


def test_a_door_face_with_an_own_material_keeps_it():
    sc = _scene()
    MW, ML = _MW(), _ML()
    MW.new_from(sc, W.example())
    piece = ML.door_pieces(sc)[0]
    own = bpy.data.materials.new("my door paint")
    piece.data.materials.append(own)
    mi = _faces(piece)
    mi[0] = len(piece.data.materials) - 1
    piece.data.polygons.foreach_set("material_index", mi)
    ML.set_weather(sc, "old")
    assert piece.data.materials[_faces(piece)[0]] == own
