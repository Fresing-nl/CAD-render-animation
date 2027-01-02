"""1050e. An earlier farm carries one hedge material. Refilling may not add any."""
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import maker_extras as extras, maker_terrain as terrain  # noqa: E402
from fresing_render.core import extra_pieces as pieces  # noqa: E402
from test_make_place import app  # noqa: F401,E402


def test_reopen_single_material_hedge(tmp_path, monkeypatch):
    scene = bpy.context.scene
    terrain.make(scene, 40., 40., 2.)
    st = pieces.Barrier(points=((-6., 0.), (5., 0.)), id="hedge")
    extras.add(scene, st)
    ob, = extras.objects(scene)
    assert len(ob.data.vertices) > 168
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials.new("FR piece hedge"))
    calls = []
    draw = pieces.BK.draw

    def counted(*args, **kw):
        calls.append(1)
        return draw(*args, **kw)

    monkeypatch.setattr(pieces.BK, "draw", counted)
    path = str(tmp_path / "farm.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert not calls
    assert len(ob.data.vertices) == 21 * 8
    coords = [tuple(v.co) for v in ob.data.vertices]
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    ob, = extras.objects(scene)
    assert not calls
    assert [tuple(v.co) for v in ob.data.vertices] == coords
    assert len(ob.data.polygons) == 20 * 8 + 12
    assert [m.name for m in ob.data.materials] == ["FR piece hedge"]
    extras.change(scene, "hedge", height=2.1)
    assert calls and len(ob.data.vertices) > 168


def test_gate_and_garden_keep_the_original_material_faces():
    """Counts from 0.2.750 on the same flat ground, including the small gate and shed."""
    import numpy as np
    ground = pieces.T.Terrain.new(40., 40., 2.)
    line = ((-6., 0.), (5., 0.))
    gate = pieces.Barrier(points=line, gates=((5., 1., "single", True),))
    garden = pieces.Garden(edges=(line,), path=((0., 0.), (0., 2.)), shed=(3., 3., 15., 1.5, 2.))
    for st, counts in ((gate, {"wood": 45, "hedge": 176}),
                       (garden, {"planks": 1, "wood": 6, "hedge": 172, "slabs": 8, "felt": 12})):
        shape = pieces.single_look_hedge(ground, st)
        assert dict(zip(shape.looks, np.bincount(shape.look))) == counts
        assert np.array_equal(shape.smooth, shape.look == shape.looks.index("hedge"))
