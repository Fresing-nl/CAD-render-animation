"""Task 1035e: a great bridge in the scene – its pieces, one joint that opens it, its lamps, taken away again. The bpy module, no graphics card."""

SECS = 8      # until a run has recorded it (task 1022)

import math
import re
from pathlib import Path

import bpy
import numpy as np
import pytest

import bridge_cases as BC
import fresing_render
from fresing_render.core import bridge_build as BB

ROOT = Path(__file__).resolve().parents[1]
MOVES = ("bascule", "bascule_two", "lift", "swing", "draw", "draw_two")


@pytest.fixture(scope="module", autouse=True)
def app():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _scene():
    sc = bpy.data.scenes.new("bridge")
    bpy.context.window.scene = sc if bpy.context.window else sc
    return bpy.context.scene


def _where(ob):
    bpy.context.view_layer.update()
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.empty(3 * len(e.data.vertices), np.float32)
    e.data.vertices.foreach_get("co", co)
    m = np.array(e.matrix_world)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


@pytest.mark.parametrize("name", MOVES)
def test_one_joint_opens_it_as_the_plan_says(name):
    from fresing_render.blender import bridge_pieces as BR
    from fresing_render.blender import joints
    sc = _scene()
    p = BC.plan(name)
    had = len(sc.fresing.joints)
    root = BR.make(sc, p, "far")
    b = BB.build(p, "far")
    have = BR.parts(root)
    assert set(have) == set(b.parts)
    lead = BR.lead(sc, root)
    assert lead.name.endswith(" open") and lead.use_limits and math.degrees(lead.rot_max) == pytest.approx(100.0)
    moving = [q for q in b.motions if q.kind != "STRETCH"]
    assert len(sc.fresing.joints) == had + 1 + len(moving)
    assert all(j.follows == lead.name for j in sc.fresing.joints[had:] if j.name != lead.name)
    for pc in (0.0, 10.0, 47.0, 100.0, 23.0, 0.0):
        assert BR.set_open(sc, root, pc) == pytest.approx(pc, abs=1e-3) and BR.get_open(sc, root) == pytest.approx(pc, abs=1e-3)
        want = BB.posed(b, pc)
        for k, ob in have.items():
            assert np.abs(_where(ob) - want[k]).max() < 0.012, (pc, k)
    BR.set_open(sc, root, 250.0)
    assert BR.get_open(sc, root) == pytest.approx(100.0, abs=1e-3)
    from fresing_render.blender import bridge_looks as LK
    bpy.context.view_layer.update()
    e = have["fixed"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    assert e[LK.OPEN] - LK.SHIFT == pytest.approx(1.0, abs=1e-3)
    objects = {o.name for o in [root, *root.children_recursive]}
    BR.remove(sc, root)
    assert len(sc.fresing.joints) == had and not objects & set(bpy.data.objects.keys())
    assert joints is not None


def test_a_fixed_one_has_no_joint_and_its_meshes_can_be_written_again():
    from fresing_render.blender import bridge_pieces as BR
    sc = _scene()
    had = len(sc.fresing.joints)
    p = BC.plan("box")
    root = BR.make(sc, p, "far")
    assert len(sc.fresing.joints) == had and BR.lead(sc, root) is None and BR.set_open(sc, root, 50) == 0.0
    ob = BR.parts(root)["fixed"]
    few = len(ob.data.polygons)
    t = BR.refresh(root, p, "normal")
    assert len(ob.data.polygons) > 1.4 * few and t == BB.build(p, "normal").triangles
    assert np.abs(_where(ob) - BB.build(p, "normal").parts["fixed"]["co"]).max() < 0.01
    BR.remove(sc, root)


def test_a_refused_one_makes_nothing():
    from fresing_render.blender import bridge_pieces as BR
    sc = _scene()
    n = len(bpy.data.objects)
    p = BC.plan("box", line=[(0, 0, 0), (5, 0, 0)])
    with pytest.raises(RuntimeError, match="m long"):
        BR.make(sc, p)
    assert len(bpy.data.objects) == n


def test_every_material_is_there_once():
    from fresing_render.blender import bridge_looks as LK
    from fresing_render.core.bridge_members import MATS
    a, b = LK.materials(), LK.materials()
    assert a == b and len(a) == len(MATS) and all(m.node_tree.nodes for m in a)
    assert LK.materials("brick") != a


def test_no_python_in_the_drivers():
    """They go on working with scripts off."""
    from fresing_render.blender import bridge_pieces as BR
    sc = _scene()
    root = BR.make(sc, BC.plan("lift"), "far")
    seen = 0
    for ob in root.children_recursive:
        for fc in ob.animation_data.drivers if ob.animation_data else ():
            seen += 1
            assert fc.driver.type != "SCRIPTED" or re.fullmatch(r"[-+*/ ().0-9a-he]*", fc.driver.expression), fc.driver.expression
    assert seen > 8
    BR.remove(sc, root)


def test_three_conditions_for_all_kinds_and_paint_override():
    from fresing_render.blender import bridge_pieces as BR, bridge_looks as LK
    from fresing_render.blender import rail_work_looks as WL
    kinds = set()
    for case in BC.CASES:
        p = BC.plan(case)
        kinds.add(p.kind)
        p.tags["bridge:colour"] = "yellow"
        assert BR.paint_of(p) == LK.PAINTS["yellow"]
        p.edits["paint"] = "green"
        for age in (0., .5, 1.):
            p.edits["age"] = age
            ob = {}
            BR._dress(ob, p)
            assert ob[WL.PAINT] == LK.PAINTS["green"]
            assert ob[WL.AGE] == age and ob[WL.RUST] == pytest.approx(.25 * age)
    assert len(kinds) == 12
