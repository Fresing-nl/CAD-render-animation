"""1046b. Actual building slots, picks on triangulated parts, animated weather and replace."""
import pytest
import numpy as np

bpy = pytest.importorskip("bpy")

import fresing_render
from fresing_render.blender import buildings as BL, wall_details as A
from fresing_render.core import building_gen as G, weather
from mathutils import Vector


@pytest.fixture(scope="module", autouse=True)
def app():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture
def sc():
    bpy.ops.wm.read_homefile(use_empty=True)
    return bpy.context.scene


def test_street(sc):
    homes = [G.make('row', i, 'nl_thirties') for i in range(4)]
    for i, b in enumerate(homes):
        b.at, b.turn = [i*8., 1.], 22.
    obs = BL.street(homes, "light")
    bpy.context.view_layer.update()
    assert not A.street(sc, obs, 1., eye=(900, 0, 0))
    parents = {ob for ob in obs if ob.data.polygons}
    before = {p: len(p.data.vertices) for p in parents}
    for p in parents:
        frame, wall, _ = A.surface(p)
        assert wall.holes and "reveal" in wall.present
        assert (frame.translation-p.matrix_world.translation).length < .005
    for _ in range(2):
        assert bpy.ops.fresing.wall_detail(whole=True, amount=1.) == {"FINISHED"}
        added = [o for o in sc.objects if o.get(A.AUTO)]
        assert len(added) == len(parents)
        assert all(o.parent in parents and o[A.DETAIL] != 'rain' for o in added)
    assert bpy.ops.fresing.wall_detail(whole=True, amount=0.) == {"FINISHED"}
    assert not any(o.get(A.AUTO) for o in sc.objects)
    assert all(len(p.data.vertices) == n for p, n in before.items())


def surface(sc):
    m = A.W.Mesh()
    for x, u, z, v in ((0, 2, 0, 6), (3, 5, 0, 6), (2, 3, 0, 1), (2, 3, 3, 6)):
        m.box(x, u, 0, 1, z, v, ('frame', 'steel grey'))
    ob = bpy.data.objects.new("Part", BL.mesh("Part", m.pack()))
    sc.collection.objects.link(ob)
    ob.location = (1, 2, 3)
    ob.rotation_euler.z = .57
    ob.scale.x = 1.3
    bpy.context.view_layer.update()
    return ob


def test_two_hits_and_wind(sc, tmp_path):
    p = surface(sc)
    def hit(x, z):
        return p, 0, p.matrix_world @ Vector((x, 0, z))
    _, wall, _ = A.surface(p, 0)
    assert wall.width == pytest.approx(6.5)
    assert not wall.clear((3, .2), (3, 5))
    pipe = A.place(sc, "gas", hit(2.5, .2), hit(2.5, 5))
    assert pipe.parent == p
    with pytest.raises(ValueError):
        A.place(sc, "poster", hit(1.7, .8), hit(3.1, 2.5))
    sc[weather.prop("wind")] = 8.
    sc[weather.prop("wind_x")] = .6
    sc[weather.prop("wind_y")] = .8
    for name in ("washing", "span", "ivy"):
        detail = A.place(sc, name, hit(.4, 4), hit(1.8, 4.1))
        keys = detail.data.shape_keys
        assert keys and len(keys.animation_data.drivers) == 2
        sc.frame_set(1)
        value = keys.key_blocks[1].value
        sc.frame_set(12)
        assert value != pytest.approx(keys.key_blocks[1].value)
        sc.frame_set(1)
        assert value == pytest.approx(keys.key_blocks[1].value)
    sc[weather.prop("wind")] = 0.
    sc.update_tag()
    sc.frame_set(13)
    assert keys.key_blocks[1].value == 0.
    file = str(tmp_path / "café.blend")
    bpy.ops.wm.save_as_mainfile(filepath=file)
    bpy.ops.wm.open_mainfile(filepath=file)
    assert sum(bool(o.get(A.DETAIL)) for o in bpy.context.scene.objects) == 4
    assert bpy.data.objects["Ivy"].parent == bpy.data.objects["Part"]


def test_neighbours_and_amount(sc):
    left, right = surface(sc), surface(sc)
    for x, ob in enumerate((left, right)):
        ob.location = (x*6.5, 0, 0)
        ob.rotation_euler.z = 0.
    bpy.context.view_layer.update()
    homes = [left, right]
    assert len(A.street(sc, homes, 1)) == 2
    with pytest.raises(ValueError, match="behind"):
        A.place(sc, "span", (left, 0, Vector((1, 0, 5))), (left, 1, Vector((4, 1, 5))))
    for a, b in ((left, right), (right, left)):
        ends = [(p, 0, p.matrix_world @ Vector((1, 0, 5))) for p in (a, b)]
        cable = A.place(sc, "span", *ends)
        assert cable.parent == a
        bpy.context.view_layer.update()
        xs = [(cable.matrix_world @ v.co).x for v in cable.data.vertices]
        assert min(xs) == pytest.approx(1.3, abs=.05)
        assert max(xs) == pytest.approx(7.8, abs=.05)
    assert not A.street(sc, homes, 1)
    assert len([ob for ob in sc.objects if ob.get(A.DETAIL)]) == 2


def test_clicks_in_view(sc):
    """Fixed viewport in background mode. Use Blender's projection, ray cast and both picks."""
    from types import SimpleNamespace
    from mathutils import Matrix
    from bpy_extras.view3d_utils import location_3d_to_region_2d

    ob = surface(sc)
    centre = ob.matrix_world @ Vector((2.5, 0, 3))
    forward = ob.matrix_world.to_quaternion() @ Vector((0, 1, 0))
    camera = forward.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    camera.translation = centre - 10*forward
    view = camera.inverted()
    projection = Matrix(((1.4, 0, 0, 0), (0, 1.8, 0, 0), (0, 0, -1.002, -.2), (0, 0, -1, 0)))
    rv = SimpleNamespace(view_matrix=view, perspective_matrix=projection @ view, is_perspective=True)
    region = SimpleNamespace(type="WINDOW", x=8, y=18, width=960, height=720)
    area = SimpleNamespace(regions=[region], spaces=SimpleNamespace(active=SimpleNamespace(region_3d=rv)),
                           header_text_set=lambda text: None)
    context = SimpleNamespace(scene=sc, area=area, evaluated_depsgraph_get=bpy.context.evaluated_depsgraph_get)
    op = SimpleNamespace(first=None, kind="gas", month=7, density=.6,
                         report=lambda level, msg: pytest.fail(msg), cancel=lambda ctx: None)
    for z, status in ((.5, "RUNNING_MODAL"), (4.8, "FINISHED")):
        xy = location_3d_to_region_2d(region, rv, ob.matrix_world @ Vector((2.4, 0., z)))
        event = SimpleNamespace(type="LEFTMOUSE", value="PRESS", mouse_x=region.x+xy.x, mouse_y=region.y+xy.y)
        assert A.FRESING_OT_wall_pick.modal(op, context, event) == {status}
    assert [o[A.DETAIL] for o in ob.children] == ["gas"]
