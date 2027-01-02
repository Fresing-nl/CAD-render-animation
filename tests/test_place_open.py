"""1054e – run the window's timer by hand between actual Blender file operations."""
import bpy

from fresing_render.blender import maker_extras as extras, maker_terrain as terrain
from fresing_render.core import extra_pieces as pieces
from test_make_place import app  # noqa: F401


def test_open_in_order_render_switch_and_save(tmp_path, monkeypatch):
    from fresing_render.blender import place_open
    monkeypatch.setattr(place_open, "interactive", lambda: True)
    monkeypatch.setattr(place_open, "target", lambda: (0, 0))
    empty, path = (str(tmp_path / name) for name in ("empty.blend", "place.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=empty)
    scene = bpy.context.scene
    terrain.make(scene, 80., 80., 2.)
    for x, name in [(30., "far"), (2., "near")]:
        extras.add(scene, pieces.Barrier(points=((x, 0.), (x, 3.)), id=name))

    def counts():
        return {ob[extras.TAG]: len(ob.data.vertices) for ob in extras.objects(bpy.context.scene)}

    expected = counts()
    assert min(expected.values()) > 0
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert counts() == dict(near=0, far=0)
    place_open.step(0)
    assert counts() == dict(near=expected["near"], far=0)
    assert place_open.finish in bpy.app.handlers.render_init
    place_open.finish(bpy.context.scene)
    assert counts() == expected
    bpy.ops.wm.open_mainfile(filepath=path)
    assert place_open.pending()
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert not place_open.pending() and counts() == expected
    bpy.ops.wm.open_mainfile(filepath=path)
    assert place_open.pending()
    bpy.ops.wm.open_mainfile(filepath=empty)
    assert not place_open.pending() and not counts()
