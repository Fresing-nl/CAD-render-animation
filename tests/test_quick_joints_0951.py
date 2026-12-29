"""Joint members follow CAD parents, including when a joint has already moved one of them."""

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, joints  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mesh = bpy.data.meshes.new("Pin")

    def add(name, parent=None, data=None):
        ob = bpy.data.objects.new(name, data)
        ob[build.PROP_KIND] = "part" if data else "assembly"
        ob.parent = parent
        scene.collection.objects.link(ob)
        return ob

    root = add("Machine")
    root[build.PROP_ROOT] = 1
    arm = add("Arm", root)
    pin = add("Pin", add("Elbow", arm), mesh)
    parts = [add(f"Pin {i}", root, mesh) for i in range(40)]
    bpy.context.view_layer.update()
    return scene, arm, pin, parts


def _joint(scene, objs):
    return joints.create(scene, "ROTATE", objs, Vector((0, 0, 0)), Vector((0, 0, 1)))


@pytest.mark.parametrize("adding", [False, True])
def test_one_parent_walk_per_sibling(model, monkeypatch, adding):
    scene, arm, pin, parts = model
    j = _joint(scene, [arm]) if adding else None
    parent = build.logical_parent
    reads = 0

    def counted(ob):
        nonlocal reads
        reads += 1
        return parent(ob)

    monkeypatch.setattr(build, "logical_parent", counted)
    if adding:
        assert joints.add_members(scene, j, [arm, pin, *parts]) == len(parts)
        assert joints.members(j) == [arm, *parts]
    else:
        j = _joint(scene, parts)
        assert joints.members(j) == parts
    # Include validation and attachment as well as filtering. Comparing all pairs costs over 3,000 reads.
    assert reads < 10 * len(parts)


def test_parent_wins_in_either_order_and_repeated_picks_keep_their_places(model):
    scene, arm, pin, (a, b, *_) = model
    j = _joint(scene, [pin, None, a, arm, a])
    assert joints.members(j) == [a, arm, a]
    assert joints._is_cad_ancestor(arm, pin)
    assert not joints._is_cad_ancestor(arm, a)
    assert joints.add_members(scene, j, [arm, a, pin, None, b, b]) == 2
    assert joints.members(j) == [a, arm, a, b, b]


def test_adding_a_parent_and_its_child_together(model):
    scene, arm, pin, parts = model
    j = _joint(scene, parts[:1])
    assert joints.add_members(scene, j, [arm, pin, parts[0]]) == 1
    assert joints.members(j) == [parts[0], arm]
