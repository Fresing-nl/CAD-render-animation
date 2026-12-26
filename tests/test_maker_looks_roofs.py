"""Task 0621c: the roofs' looks (blender/maker_looks_roofs.py) – every roof look builds with each weather and a RAL
colour, the real sizes in metres reach the node trees (read back), New · Used · Old differ, the roof light stays
ungated and lets the daylight through, the liner is no lighter than its rule, and every recipe stays cheap (no image,
few noises). Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_looks_roofs.py
"""

from __future__ import annotations

import math

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402

ROOF_CHOICES = ("", "trapezoid RAL 3000", "trapezoid RAL 9006", "roof_sandwich", "roof_sandwich RAL 6011",
                "corrugated", "corrugated RAL 5010", "bitumen", "fibre_cement")


def _R():
    from fresing_render.blender import maker_looks_roofs
    return maker_looks_roofs


def _ML():
    from fresing_render.blender import maker_looks
    return maker_looks


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)
    yield


def _nodes(m, kind):
    return [n for n in m.node_tree.nodes if n.bl_idname == kind]


def _resolved():
    """Every roof face's look: the top with each choice, the inside, the roof light, the gutter."""
    out = []
    for ch in ROOF_CHOICES:
        out.append(WL.resolve("roof_out", ch))
        out.append(WL.resolve("roof_in", ch))
        out.append(WL.resolve("gutter", ch))
    out.append(WL.resolve("roof_out", "", roof="flat"))
    out.append(WL.resolve("roof_light", ""))
    return out


def test_the_roofs_own_their_recipes():
    rec = _R().RECIPES
    assert set(rec) == {"roof_trapezoid", "roof_corrugated", "bitumen", "fibre_cement", "roof_liner", "rooflight",
                        "gutter"}
    for res in _resolved():
        assert res.recipe in rec, (res.kind, res.recipe)
        assert not res.note, res.note


def test_every_roof_look_builds_with_each_weather():
    ML = _ML()
    for res in _resolved():
        for age in W.WEATHERS:
            m = ML.material(res, age)
            out = [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"]
            assert out and out[0].inputs["Surface"].is_linked, (res.key, age)
            assert not _nodes(m, "ShaderNodeTexImage"), res.key          # no pictures: code only
            gated = m.node_tree.nodes.get("FR gate") is not None
            assert gated == (res.recipe != "rooflight"), res.key


def test_the_profiles_are_drawn_in_metres():
    """The trapezoid's pitch (35/207 on a roof, 333 mm for roof panels) and the corrugated / fibre-cement waves are
    read back from the node trees."""
    ML = _ML()

    def pingpong_scales(m):
        return {round(n.inputs[1].default_value, 5) for n in _nodes(m, "ShaderNodeMath")
                if n.operation == "PINGPONG" and not n.inputs[1].is_linked}

    def sine_mults(m):
        out = set()
        for n in _nodes(m, "ShaderNodeMath"):
            if n.operation == "SINE" and n.inputs[0].is_linked:
                src = n.inputs[0].links[0].from_node
                if src.bl_idname == "ShaderNodeMath" and src.operation == "MULTIPLY":
                    out.add(round(src.inputs[1].default_value, 4))
        return out

    trap = ML.material(WL.resolve("roof_out", "trapezoid RAL 7016"))
    assert round(0.207 / 2, 5) in pingpong_scales(trap)
    assert round(_R().PURLIN / 2, 5) in pingpong_scales(trap)            # the fixings' rows
    panels = ML.material(WL.resolve("roof_out", "roof_sandwich"))
    assert round(0.333 / 2, 5) in pingpong_scales(panels)
    corr = ML.material(WL.resolve("roof_out", "corrugated"))
    assert round(2 * math.pi / 0.0762, 4) in {round(x, 4) for x in sine_mults(corr)} or any(
        abs(x - 2 * math.pi / 0.0762) < 0.01 for x in sine_mults(corr))
    fc = ML.material(WL.resolve("roof_out", "fibre_cement"))
    assert any(abs(x - 2 * math.pi / 0.177) < 0.01 for x in sine_mults(fc))
    bit = ML.material(WL.resolve("roof_out", "bitumen"))
    assert 0.5 in pingpong_scales(bit)                                   # the laps every 1 m roll


def test_new_used_and_old_differ():
    ML = _ML()
    for ch in ("", "corrugated", "bitumen", "fibre_cement"):
        res = WL.resolve("roof_out", ch, roof="flat" if ch == "bitumen" else "pitched")
        new, old = ML.material(res, "new"), ML.material(res, "old")
        assert new != old
        assert len(old.node_tree.nodes) >= len(new.node_tree.nodes), ch      # moss, rust, repairs come with age


def test_the_roof_light_lets_the_daylight_in():
    m = _ML().material(WL.resolve("roof_light", ""))
    assert m.node_tree.nodes.get("FR gate") is None
    assert _nodes(m, "ShaderNodeBsdfTransparent") and _nodes(m, "ShaderNodeBsdfTranslucent")
    lp = _nodes(m, "ShaderNodeLightPath")
    assert lp and lp[0].outputs["Is Shadow Ray"].is_linked
    assert len(_nodes(m, "ShaderNodeTexNoise")) <= 1                    # ungated: kept cheap


def test_the_liner_is_not_too_white_inside():
    R = _R()
    white = WL.colour_of("RAL 9010", WL.FIXED["roof_liner"])
    assert max(R.liner_colour(white)) <= R.LINER_WHITE + 1e-9
    assert max(R.liner_colour(white)) >= 0.70
    dark = (0.3, 0.32, 0.35)
    assert R.liner_colour(dark) == dark


def test_every_roof_recipe_is_cheap():
    ML = _ML()
    for res in _resolved():
        m = ML.material(res, "old")
        assert len(_nodes(m, "ShaderNodeTexNoise")) <= 4, (res.key, len(_nodes(m, "ShaderNodeTexNoise")))
        assert len(_nodes(m, "ShaderNodeBump")) <= 1, res.key
        assert len(m.node_tree.nodes) < 140, (res.key, len(m.node_tree.nodes))


def test_a_ral_colour_reaches_the_roof():
    ML = _ML()
    a = ML.material(WL.resolve("roof_out", "trapezoid RAL 3000"))
    b = ML.material(WL.resolve("roof_out", "trapezoid RAL 7016"))
    assert a != b
    assert tuple(a.diffuse_color)[:3] != tuple(b.diffuse_color)[:3]
