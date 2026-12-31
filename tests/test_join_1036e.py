"""1036e – the approved pieces through the actual render switch and wear controls."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import close_up, condition  # noqa: E402
from fresing_render.core import condition as CO  # noqa: E402


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    yield bpy.context.scene
    close_up.drop()


@pytest.mark.parametrize("kind,args", [
    ("spreader", (np.array([[-1., 0.], [1., 0.]]), 5.0)),
    ("beam_clamp", (0.15, 0.015)),
    ("hoist", (0.4, 2.0)),
    ("crane_hook_block", (10.0,)),
])
def test_gear_reaches_the_picture(scene, kind, args):
    from fresing_render.blender import gear_looks
    from fresing_render.core import lifting_shapes as shapes

    shape = getattr(shapes, kind)(*args)
    off = np.eye(4)
    off[0, 3] = 3
    moved = shape.moved(off)
    if kind == "spreader":
        assert moved.far is not None
    me = gear_looks.mesh(kind, moved, np.eye(4), bpy.data.materials.new("body"))
    ob = bpy.data.objects.new(kind, me)
    scene.collection.objects.link(ob)
    gear_looks.two_levels(ob, scene, moved)
    ob.fresing_detail = "CLOSE"
    bpy.context.view_layer.update()
    assert close_up.marks(me)
    hosts = close_up.hosts(scene)
    assert len(hosts) == 1 and len(hosts[0].things) == 1
    assert np.allclose(hosts[0].things[0].M, off)
    assert close_up.show([(ob, hosts[0].things)]) == 1
    fine = next(iter(close_up.forms().values())).data
    assert "fr_cut" in fine.attributes and "fr_wear" in fine.attributes
    assert any(n.type == "GROUP" and n.node_tree.name == condition.NUMBERS
               for m in fine.materials for n in m.node_tree.nodes)
    ob.name = "FR Spreader"
    assert condition._gear_role(ob) == "GEAR"
    condition.dress(scene, [ob], "GEAR", (CO.of("SLIGHT"), "thing", ob))
    assert ob[CO.EDGE][0] == pytest.approx(CO.amounts("GEAR", "SLIGHT")["edge"])
    condition.dress(scene, [ob], "GEAR", (CO.NEW, "thing", ob))
    assert CO.EDGE not in ob
    close_up.drop()
    assert ob.data == me and not close_up.forms()
