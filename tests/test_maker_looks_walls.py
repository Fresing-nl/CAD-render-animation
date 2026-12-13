"""Task 0621b: the workshop's wall looks (blender/maker_looks_walls.py) – every wall look builds with each brick tone,
a RAL colour and every weather, the real sizes reach the node trees (the trapezoid's pitch, the sandwich module, the
brick's course), inside and outside are materials of their own, a lining's white is held down, and the weathers give
trees that differ. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_looks_walls.py
"""

from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.blender import maker_looks as ML  # noqa: E402
from fresing_render.blender import maker_looks_walls as MW  # noqa: E402

WALL_LOOKS = ("sandwich", "trapezoid", "corrugated", "brick", "concrete_panel", "block", "timber", "liner")


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)
    yield


def _nodes(mat, kind=None):
    return [n for n in mat.node_tree.nodes if kind is None or n.bl_idname == kind]


def test_the_family_owns_the_nine_wall_recipes():
    assert set(MW.RECIPES) == {"sandwich", "trapezoid", "corrugated", "brick", "block", "concrete_panel",
                               "concrete_plinth", "timber", "flashing"}
    assert all(ML.recipes()[rid] is fn for rid, fn in MW.RECIPES.items())


@pytest.mark.parametrize("lid", WALL_LOOKS)
def test_every_wall_look_builds_with_colours_and_weathers(lid):
    lk = WL.LOOK[lid]
    colours = [""] + (list(WL.BRICK_TONES) if lk.recipe == "brick" else ["RAL 3000", "#336699"])
    kinds = [k for k in ("wall_out", "wall_in", "plinth", "dado", "reveal", "wall_top")
             if WL.FIELD[k] in lk.fits]
    for col in colours:
        for kind in kinds:
            res = WL.resolve(kind, f"{lid} {col}".strip())
            assert not res.note, (kind, lid, col, res.note)
            for age in W.WEATHERS:
                m = ML.material(res, age)
                outs = _nodes(m, "ShaderNodeOutputMaterial")
                assert len(outs) == 1 and outs[0].inputs["Surface"].is_linked
                # every link is between nodes of this tree and no socket was left half-made
                assert all(link.is_valid for link in m.node_tree.links)


def test_the_trapezoid_pitch_is_read_from_the_look_table():
    m = ML.material(WL.resolve("wall_out", "trapezoid RAL 7016"))
    pitch = [n for n in _nodes(m, "ShaderNodeValue") if n.label == MW.PITCH_LABEL]
    assert len(pitch) == 1
    assert pitch[0].outputs[0].default_value == pytest.approx(WL.LOOK["trapezoid"].numbers["pitch"])
    assert WL.LOOK["trapezoid"].numbers["pitch"] == pytest.approx(0.207)


def test_the_sandwich_module_and_brick_course_are_in_metres():
    m = ML.material(WL.resolve("wall_out", "sandwich"))
    pp = [n.inputs[1].default_value for n in _nodes(m, "ShaderNodeMath") if n.operation == "PINGPONG"]
    assert pytest.approx(0.5) in pp                                 # half the 1 m module: a joint every metre
    assert pytest.approx(MW.PANEL_LENGTH / 2) in pp
    b = ML.material(WL.resolve("wall_out", "brick red"))
    tex = _nodes(b, "ShaderNodeTexBrick")[0]
    assert tex.inputs["Row Height"].default_value == pytest.approx(0.0625)
    assert tex.inputs["Brick Width"].default_value == pytest.approx(0.222)
    assert tex.inputs["Mortar Size"].default_value == pytest.approx(0.012)


def test_inside_and_outside_are_materials_of_their_own():
    # the standard hall: its concrete plinth outside and its dado inside; a brick wall with a brick lining
    a, b = WL.resolve("plinth", ""), WL.resolve("dado", "")
    assert a.recipe == b.recipe == "concrete_plinth" and a.key != b.key
    c, d = WL.resolve("wall_out", "brick red"), WL.resolve("wall_in", "brick red")
    assert c.key != d.key
    assert ML.material(c) is not ML.material(d)


def test_a_lining_is_no_brighter_than_the_inside_white():
    assert max(MW._inside_colour((1.0, 1.0, 1.0), True)) == pytest.approx(MW.INSIDE_WHITE)
    liner = WL.resolve("wall_in", "")                              # the panel liner, RAL 9010
    assert max(ML.lin(liner.colour)) > MW.INSIDE_WHITE
    assert max(MW._inside_colour(liner.colour, True)) == pytest.approx(MW.INSIDE_WHITE)
    dark = (0.3, 0.3, 0.3)
    assert MW._inside_colour(dark, True) == pytest.approx(ML.lin(dark))
    assert MW._inside_colour((1.0, 1.0, 1.0), False) == pytest.approx((1.0, 1.0, 1.0))


def test_the_dado_has_its_kerb_and_the_weathers_differ():
    def count(m):
        return len(_nodes(m))
    dado = WL.resolve("dado", "")
    plinth = WL.resolve("plinth", "")
    # the kerb: a band of KERB metres at the foot reads v (0.10 / 0.085 are its edges)
    m = ML.material(dado)
    edges = {round(n.inputs["From Min"].default_value, 3) for n in _nodes(m, "ShaderNodeMapRange")}
    assert MW.KERB in edges
    out = ML.material(plinth)
    edges_out = {round(n.inputs["From Min"].default_value, 3) for n in _nodes(out, "ShaderNodeMapRange")}
    assert MW.KERB not in edges_out
    # new, used and old: different trees (an old corrugated wall has its rust, an old plinth its algae)
    for lid, kind in (("corrugated galvanised", "wall_out"), ("", "plinth")):
        r = WL.resolve(kind, lid)
        assert count(ML.material(r, "new")) < count(ML.material(r, "old"))


def test_the_spangle_fades_with_the_distance():
    m = ML.material(WL.resolve("wall_out", "corrugated galvanised"))
    att = [n for n in _nodes(m, "ShaderNodeAttribute") if n.attribute_type == "VIEW_LAYER"]
    assert att, "the galvanised spangle reads the pixel angle (far fade)"
    painted = ML.material(WL.resolve("wall_out", "corrugated RAL 6005"))
    assert not [n for n in _nodes(painted, "ShaderNodeAttribute") if n.attribute_type == "VIEW_LAYER"]


def test_brick_fades_its_tone_before_its_joints():
    assert MW.BRICK_FADE[0] < MW.BRICK_FADE[1]
    m = ML.material(WL.resolve("wall_out", "brick red"))
    assert len([n for n in _nodes(m, "ShaderNodeAttribute") if n.attribute_type == "VIEW_LAYER"]) == 1
    froms = {round(n.inputs["From Min"].default_value, 4) for n in _nodes(m, "ShaderNodeMapRange")}
    assert {MW.BRICK_FADE[0] / 4, MW.BRICK_FADE[1] / 4} <= froms
