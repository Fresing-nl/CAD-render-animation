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


def test_save_restores_hedge_without_growing_leaves_again(tmp_path, monkeypatch):
    from fresing_render.blender import backups
    import numpy as np
    scene = bpy.context.scene
    terrain.make(scene, 40., 40., 2.)
    extras.add(scene, pieces.Barrier(points=((-6., 0.), (5., 0.)), id="hedge"))

    def signature():
        ob, = extras.objects(bpy.context.scene)
        me = ob.data
        def data(items, prop, width=1, dtype="f"):
            out = np.empty(len(items)*width, dtype)
            items.foreach_get(prop, out)
            return out.tobytes()
        return (data(me.vertices, "co", 3), data(me.loops, "vertex_index", 1, "i"),
                data(me.polygons, "loop_start", 1, "i"), data(me.polygons, "material_index", 1, "i"),
                data(me.polygons, "use_smooth", 1, "?"), data(me.uv_layers.active.data, "uv", 2),
                data(me.attributes[extras.BL.TINT].data, "vector", 3), [m.name for m in me.materials])

    wanted = signature()
    calls = []
    original = pieces.shape

    def counted(*args, **kw):
        calls.append(True)
        return original(*args, **kw)

    monkeypatch.setattr(pieces, "shape", counted)
    path = str(tmp_path / "hedge.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert signature() == wanted
    scene['changed'] = True
    copy = backups.write_copy(str(tmp_path / "backup.blend"))
    assert not calls and signature() == wanted
    bpy.ops.wm.open_mainfile(filepath=copy)
    assert calls and signature() == wanted


def test_rows_ready_on_return_from_open(tmp_path, monkeypatch):
    from pathlib import Path
    from fresing_render.blender import build, logic, ops_import, tree
    ops_import.use_cache_root(str(tmp_path / "cache"))
    try:
        machine = Path(__file__).parent / "data" / "test_machine.step"
        assert bpy.ops.fresing.import_step(filepath=str(machine), quality="draft") == {"FINISHED"}
    finally:
        ops_import.use_cache_root(None)
    path = str(tmp_path / "machine.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    part = next(iter(build.iter_parts(scene)))
    assert logic.tree_kept()
    def cold(*args, **kw):
        raise AssertionError("Rebuilt the rows at the first click")

    monkeypatch.setattr(tree, "warm_rows", cold)
    assert tree.row_of(scene, part) is not None


def test_view_plants_first_then_render_detail(tmp_path, monkeypatch):
    from fresing_render.blender import maker_scatter as scatter, place_open
    monkeypatch.setattr(place_open, "interactive", lambda: True)
    scene = bpy.context.scene
    terrain.make(scene, 40., 40., 2.)
    scatter.add_layer(scene, "bush")
    detail = next(me for me in scatter._shape_meshes()
                  if ":DETAILED:" in me[scatter.SHAPE_KEY] and len(me.materials) > 1)
    key = detail[scatter.SHAPE_KEY]
    order = [m.name for m in detail.materials]
    detail.materials[0], detail.materials[1] = detail.materials[1], detail.materials[0]
    path = str(tmp_path / "plants.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)

    def counts():
        return {me[scatter.SHAPE_KEY]: len(me.vertices) for me in scatter._shape_meshes()}

    expected = counts()
    bpy.ops.wm.open_mainfile(filepath=path)
    assert place_open.pending()
    assert all(n for key, n in counts().items() if ":VIEW:" in key)
    assert any(not n for key, n in counts().items() if ":DETAILED:" in key)
    place_open.finish(bpy.context.scene)
    assert counts() == expected
    detail = next(me for me in scatter._shape_meshes() if me[scatter.SHAPE_KEY] == key)
    assert [m.name for m in detail.materials] == order
