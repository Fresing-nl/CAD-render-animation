"""Task 0621d: the workshop's opening looks (blender/maker_looks_openings.py) – every door, window, column and lamp look
builds with a RAL colour and every weather, the real sizes reach the node trees (the roller's slat, the sectional's rib
counted from each panel's own lower edge), a leaf's pattern rides with the leaf (drawn on its UVs, never on the object's
coordinates the moving curtain leaves behind), the weathers differ, and the doors that open (0622a) wear their kind's
leaf look, not a steel door's. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_looks_openings.py
"""

from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_doors as D  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.blender import maker_looks as ML  # noqa: E402
from fresing_render.blender import maker_looks_openings as MO  # noqa: E402

LEAF_LOOKS = ("door_steel", "roller_slats", "sectional_panels")
FIXED = ("frame", "hardware", "column", "column_base", "lamp_body", "lamp_glow")


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)
    yield


def _nodes(mat, kind=None):
    return [n for n in mat.node_tree.nodes if kind is None or n.bl_idname == kind]


def _upstream(sock, seen=None):
    """Every node that feeds ``sock`` (walking the links back)."""
    seen = set() if seen is None else seen
    for link in sock.links:
        n = link.from_node
        if n.name not in seen:
            seen.add(n.name)
            for s in n.inputs:
                _upstream(s, seen)
    return seen


def test_the_family_owns_the_eight_opening_recipes():
    assert set(MO.RECIPES) == {"door_steel", "roller", "sectional", "powder", "galvanised", "glass", "glass_opal",
                               "glow"}
    assert all(ML.recipes()[rid] is fn for rid, fn in MO.RECIPES.items())


@pytest.mark.parametrize("lid", LEAF_LOOKS)
def test_every_leaf_look_builds_with_colours_and_weathers(lid):
    for col in ("", "RAL 3000", "RAL 9006", "#336699"):
        res = WL.resolve("leaf", f"{lid} {col}".strip())
        assert not res.note and res.look.id == lid, (lid, col, res.note)
        for age in W.WEATHERS:
            m = ML.material(res, age)
            outs = _nodes(m, "ShaderNodeOutputMaterial")
            assert len(outs) == 1 and outs[0].inputs["Surface"].is_linked
            assert all(link.is_valid for link in m.node_tree.links)
            assert any(n.name == "FR gate" for n in m.node_tree.nodes)          # gated: bounces see plain paint


@pytest.mark.parametrize("kind", FIXED + ("glass",))
def test_frames_columns_hardware_lamps_and_glass_build_in_every_weather(kind):
    for choice in ("", "glass_opal") if kind == "glass" else ("",):
        res = WL.resolve(kind, choice)
        for age in W.WEATHERS:
            m = ML.material(res, age)
            assert _nodes(m, "ShaderNodeOutputMaterial")[0].inputs["Surface"].is_linked
            gated = any(n.name == "FR gate" for n in m.node_tree.nodes)
            assert gated == (res.recipe not in ML.UNGATED), kind


def test_the_roller_slat_pitch_is_read_from_the_look_table():
    m = ML.material(WL.resolve("leaf", "roller_slats"))
    pp = [n.inputs[1].default_value for n in _nodes(m, "ShaderNodeMath") if n.operation == "PINGPONG"]
    assert pytest.approx(WL.LOOK["roller_slats"].numbers["slat"] / 2) in pp
    assert WL.LOOK["roller_slats"].numbers["slat"] == pytest.approx(0.1)


def test_the_sectional_ribs_count_from_each_panels_own_lower_edge():
    m = ML.material(WL.resolve("leaf", "sectional_panels"))
    pp = [n.inputs[1].default_value for n in _nodes(m, "ShaderNodeMath") if n.operation == "PINGPONG"]
    assert pytest.approx(WL.LOOK["sectional_panels"].numbers["rib"] / 2) in pp
    attrs = [n.attribute_name for n in _nodes(m, "ShaderNodeAttribute") if n.attribute_type == "GEOMETRY"]
    assert [a for a in attrs if not a.startswith("fr_ws_")] == [MO.SECTION_LOW]      # (fr_ws_…: a building that is one object)
    # the moving door writes that attribute on its panels' points: each panel's lower edge
    spec = W.opening_spec(W.example(), "o3")
    model = D.model(spec, D.door_of(W.example().opening("o3")))
    panels = next(p for p in model.pieces if p.key == "panels")
    assert set(panels.attrs) == {MO.SECTION_LOW}
    lows = sorted(set(round(x, 6) for x in panels.attrs[MO.SECTION_LOW]))
    assert len(lows) >= 2 and lows[0] == 0.0


@pytest.mark.parametrize("lid", LEAF_LOOKS)
def test_a_leafs_pattern_rides_with_the_leaf(lid):
    """The curtain and the panels are moved by Geometry Nodes: a pattern on the object's coordinates would stay behind.
    Only the weathering's building-wide tone (features metres across) may read them."""
    m = ML.material(WL.resolve("leaf", lid))
    for tc in _nodes(m, "ShaderNodeTexCoord"):
        links = list(tc.outputs["Object"].links)
        for link in links:
            n = link.to_node
            if n.bl_idname == "ShaderNodeMix":           # task 0820c: … or what a drawn door has kept of them
                assert n.data_type == "VECTOR"
                links += list(n.outputs[1].links)
                continue
            assert n.bl_idname == "ShaderNodeTexNoise" and n.inputs["Scale"].default_value <= 0.1, (lid, n.name)


def _numbers(mat):
    return sorted(round(float(s.default_value), 6) for n in mat.node_tree.nodes for s in n.inputs
                  if not s.is_linked and s.type == "VALUE" and hasattr(s, "default_value"))


def test_the_weathers_give_different_trees():
    for lid in LEAF_LOOKS:
        res = WL.resolve("leaf", lid)
        mats = [ML.material(res, age) for age in W.WEATHERS]
        assert len({m.name for m in mats}) == 3
        nums = [_numbers(m) for m in mats]
        assert nums[0] != nums[1] != nums[2] != nums[0], lid               # more dirt and scuffs with every step
    col = WL.resolve("column", "")
    assert _numbers(ML.material(col, "new")) != _numbers(ML.material(col, "old"))


def test_the_far_fade_keeps_the_grooves_from_flickering():
    for lid in ("roller_slats", "sectional_panels"):
        m = ML.material(WL.resolve("leaf", lid))
        assert any(n.bl_idname == "ShaderNodeCameraData" for n in m.node_tree.nodes), lid
    g = ML.material(WL.resolve("hardware", ""))
    assert any(n.bl_idname == "ShaderNodeCameraData" for n in g.node_tree.nodes)     # the spangle fades far away


def test_the_glow_lights_nothing_and_glass_lets_shadow_rays_through():
    glow = ML.material(WL.resolve("lamp_glow", ""))
    assert _nodes(glow, "ShaderNodeEmission")
    owner = next((o for o in (glow, getattr(glow, "cycles", None)) if o is not None and hasattr(o, "emission_sampling")),
                 None)
    assert owner is None or owner.emission_sampling == "NONE"            # 0620's lamps light the room, not the glow
    glass = ML.material(WL.resolve("glass", ""))
    lp = _nodes(glass, "ShaderNodeLightPath")[0]
    assert lp.outputs["Is Shadow Ray"].is_linked
    assert _nodes(glass, "ShaderNodeBsdfTransparent")


# ----------------------------------------------------------------------------------------------------------------------
# the doors that open wear their kind's leaf look (core/workshop_doors.leaf_choice)
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind, look", [("roller", "roller_slats"), ("sectional", "sectional_panels"),
                                         ("door", "door_steel"), ("double", "door_steel"), ("gate", "door_steel")])
def test_a_door_that_opens_wears_its_kinds_leaf_look(kind, look):
    ws = W.example()
    o = next(o for o in ws.openings if o.kind == ("door" if kind == "gate" else kind))
    o.kind = kind
    model = D.model(W.opening_spec(ws, o.id), D.door_of(o))
    leaf = [m for p in model.pieces for k, m in zip(p.part.K, p.part.M) if k == "leaf"]
    assert leaf and all(WL.resolve("leaf", m).look.id == look for m in leaf), (kind, set(leaf))
    # the hook that dresses them (0620's LOOKS: kind and choice only) gives that look
    mat = ML.look("leaf", leaf[0])
    assert mat["fr_ws_key"] == WL.resolve("leaf", leaf[0]).key


def test_a_doors_own_leaf_choice_reaches_its_leaves():
    ws = W.example()
    o = ws.opening("o1")
    o.material = "roller_slats RAL 3000"
    d = D.door_of(o)
    assert d.material == "roller_slats RAL 3000" and D.leaf_choice(d) == o.material
    model = D.model(W.opening_spec(ws, "o1"), d)
    leaf = {m for p in model.pieces for k, m in zip(p.part.K, p.part.M) if k == "leaf"}
    assert leaf == {"roller_slats RAL 3000"}
    assert D.door_of(ws.opening("o2")) == D.Door("door", "left", "swing", 90.0)     # no choice: as before
